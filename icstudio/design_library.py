"""Local project templates. A saved template is a design input, never a run receipt."""
import json
from pathlib import Path

from . import model

FORMAT = 'icstudio.block.v1'
LIMIT = 64 * 1024 * 1024


def manifest(project):
    pdk = project['pdk']
    lock = pdk.get('package_lock', {})
    return dict(name=project['name'], source=model.design_digest(project),
                process=lock.get('id', pdk['name']), revision=lock.get('revision', pdk['revision']),
                interfaces=[dict(name=c['name'], ports=c['ports'], top=c['id']==project['top'])
                            for c in project['cells']],
                models=sorted({d['model_ref']['device'] for c in project['cells']
                               for d in c['devices'] if d.get('model_ref')}),
                plans=[p['name'] for p in project.get('test_plans', [])])


def independent(project):
    copy = model.clone(project)
    now = model.now()
    copy.update(id=model.uid(), revision=0, created=now, modified=now, waivers=[])
    return model.validate(copy)


def save(path, project, active_path=None):
    path = Path(path)
    if path.suffix.lower() != '.icblock' or active_path and path.resolve() == Path(active_path).resolve():
        raise ValueError('Choose a separate .icblock file.')
    source = model.clone(project)
    source['waivers'] = []
    model.validate(source)
    block = dict(format=FORMAT, manifest=manifest(source), project=source)
    encoded = json.dumps(dict(block=block, sha256=model.digest(block)), ensure_ascii=False,
                         indent=2, allow_nan=False) + '\n'
    if len(encoded.encode('utf-8')) > LIMIT:
        raise ValueError('The template exceeds 64 MiB. Use a native project instead.')
    model.atomic_write(path, encoded)
    return block['manifest']


def read(path):
    path = Path(path)
    if path.suffix.lower() != '.icblock' or path.stat().st_size > LIMIT:
        raise ValueError('Choose a .icblock template up to 64 MiB.')
    packet = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(packet, dict) or not isinstance(packet.get('block'), dict):
        raise ValueError('Missing template record.')
    block = packet['block']
    if block.get('format') != FORMAT or packet.get('sha256') != model.digest(block):
        raise ValueError('Unsupported or changed template. Check the source file.')
    project = block.get('project')
    if not isinstance(project, dict) or project.get('waivers'):
        raise ValueError('Templates must contain a design without waivers.')
    model.validate(project)
    if block.get('manifest') != manifest(project):
        raise ValueError('Interface or model list differs from the template.')
    return block['manifest'], independent(project)
