"""Small inspectable teaching GDS and reproducible handoff archive."""
from hashlib import sha256
from io import BytesIO
import json
import struct
from zipfile import ZIP_STORED, BadZipFile, ZipFile, ZipInfo


PROFILE = 'teaching-sky130A-r1'
PINS = ('CLK', 'RESET_N', 'RX', 'TX')
BOUNDARY = ((0,0), (12000,0), (12000,8000), (0,8000), (0,0))
LOCATIONS = tuple((1500+3000*i,4000) for i in range(len(PINS)))
PINS_CSV = b'name,direction\nCLK,input\nRESET_N,input\nRX,input\nTX,output\n'
STREAM = 'layout.gds'
SDC = 'constraints.sdc'
EXPECTED = {STREAM, SDC, 'pins.csv', 'evidence.json', 'manifest.json'}


def _json(value):
    return (json.dumps(value, sort_keys=True, indent=2)+'\n').encode('utf-8')


def _record(kind, format_, payload=b''):
    if len(payload)%2:
        payload+=b'\0'
    return struct.pack('>HBB',len(payload)+4,kind,format_)+payload


def _int2(*values):
    return struct.pack('>'+'h'*len(values), *values)


def _int4(*values):
    return struct.pack('>'+'i'*len(values), *values)


def _real8(value):
    exponent = 64
    while value<1/16:
        value*=16
        exponent-=1
    return bytes([exponent])+int(value*(1<<56)).to_bytes(7,'big')


def gds():
    date = _int2(2026,11,29,0,0,0)*2
    records = [_record(0,2,_int2(600)), _record(1,2,date), _record(2,6,b'WORKSHOP'),
               _record(3,5,_real8(.001)+_real8(1e-9)), _record(5,2,date),
               _record(6,6,b'UART_HANDOFF'), _record(8,0), _record(13,2,_int2(1)),
               _record(14,2,_int2(0)),
               _record(16,3,_int4(*(coordinate for vertex in BOUNDARY for coordinate in vertex))), _record(17,0)]
    for pin, location in zip(PINS, LOCATIONS, strict=True):
        records.extend([_record(12,0), _record(13,2,_int2(1)), _record(22,2,_int2(5)),
                        _record(16,3,_int4(*location)),
                        _record(25,6,pin.encode('ascii')), _record(17,0)])
    records.extend([_record(7,0), _record(4,0)])
    return b''.join(records)


def clocks_sdc(settings):
    lines = ['create_clock -name master -period 10 [get_ports clk]',
             'create_generated_clock -name slow -source [get_ports clk] '
             f'-divide_by {int(settings["divide"])} [get_pins u_div/Q]',
             'set_input_delay 1.0 -clock master [get_ports tx_data*]']
    if settings['exception']==1:
        lines.append('set_false_path -to [get_clocks slow]')
    if settings['exception']==2:
        lines.append('set_false_path -from [get_ports async_request] -to [get_pins u_sync0/D]')
    if settings['output_delay']:
        lines.extend(['set_output_delay -max 2.0 -clock slow [get_ports tx]',
                      'set_output_delay -min 0.5 -clock slow [get_ports tx]'])
    return '\n'.join(lines)+'\n'


def _encode(files):
    stream=BytesIO()
    with ZipFile(stream,'w',compression=ZIP_STORED) as archive:
        for name, data in sorted(files.items()):
            archive.writestr(ZipInfo(name,date_time=(2026,11,29,0,0,0)),data)
    return stream.getvalue()


def bundle(settings, *, run_label='student'):
    sdc = b'create_clock -name core -period 10 [get_ports CLK]\nset_output_delay 1 -clock core [get_ports TX]\n'
    files = {STREAM:gds(), SDC:sdc, 'pins.csv':PINS_CSV}
    identity = sha256(files[STREAM]+files[SDC]+files['pins.csv']).hexdigest()
    checks = ['geometry','connectivity','timing'] if settings['fresh'] else ['geometry','timing']
    files['evidence.json'] = _json(dict(source=identity if settings['fresh'] else 'previous',
                                       checks=checks, scope='teaching fixture'))
    files['manifest.json'] = _json(dict(
        profile=PROFILE if settings['locked'] else 'draft', source=identity,
        export='reproducible' if settings['stable'] else run_label,
        sha256={name:sha256(data).hexdigest() for name,data in files.items()},
    ))
    return _encode(files)


def _members(data):
    if len(data)>262144:
        raise ValueError('The teaching handoff ZIP is too large.')
    try:
        with ZipFile(BytesIO(data)) as archive:
            members = archive.infolist()
            if (len(members)!=len(EXPECTED) or {f.filename for f in members}!=EXPECTED
                    or any(f.file_size>65536 or f.flag_bits&1 for f in members)):
                raise ValueError('Unexpected teaching handoff members.')
            return {member.filename:archive.read(member) for member in members}
    except (BadZipFile, OSError, RuntimeError) as exc:
        raise ValueError('Invalid teaching handoff ZIP.') from exc


def with_altered_stream(data):
    files = _members(data)
    files[STREAM]=files[STREAM][:-1]
    return _encode(files)


def _geometry(data):
    offset, vertices = 0, []
    text, locations = [], []
    item = None
    while offset<len(data):
        if len(data)-offset<4:
            raise ValueError('Incomplete GDS record.')
        size, kind, format_ = struct.unpack_from('>HBB',data,offset)
        if size<4 or size%2 or offset+size>len(data):
            raise ValueError('Invalid GDS record.')
        payload=data[offset+4:offset+size]
        if kind in (8,12):
            item = kind
        elif kind==16 and item==8:
            if len(payload)!=40 or format_!=3:
                raise ValueError('Incorrect boundary coordinate record.')
            vertices=list(struct.iter_unpack('>ii',payload))
        elif kind==16 and item==12:
            if len(payload)!=8 or format_!=3:
                raise ValueError('Incorrect pin coordinate record.')
            locations.append(struct.unpack('>ii',payload))
        elif kind==25 and item==12:
            text.append(payload.rstrip(b'\0').decode('ascii'))
        elif kind==17:
            item=None
        offset+=size
    if (tuple(vertices)!=BOUNDARY or tuple(text)!=PINS or tuple(locations)!=LOCATIONS
            or data[-4:]!=_record(4,0)):
        raise ValueError('Reopened geometry or GDS pin text differs from the fixture.')
    return len(vertices)


def inspect(data):
    files = _members(data)
    try:
        manifest = json.loads(files.pop('manifest.json'))
        evidence = json.loads(files['evidence.json'])
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError('Invalid handoff metadata.') from exc
    if not isinstance(manifest,dict) or not isinstance(evidence,dict):
        raise ValueError('Invalid handoff metadata.')
    actual = {name:sha256(contents).hexdigest() for name, contents in files.items()}
    identity = sha256(files[STREAM]+files[SDC]+files['pins.csv']).hexdigest()
    if (manifest.get('sha256')!=actual or manifest.get('source')!=identity
            or manifest.get('profile')!=PROFILE or files['pins.csv']!=PINS_CSV
            or evidence.get('source')!=identity
            or evidence.get('checks')!=['geometry','connectivity','timing']):
        raise ValueError('The pin map, source, process profile or verification evidence does not match.')
    return dict(vertices=_geometry(files[STREAM]), members=len(files)+1, sha256=sha256(data).hexdigest())
