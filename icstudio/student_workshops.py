"""Ten reusable-hardware learning paths for the Student Hub."""
from . import student_workshop_benches
from .model import example, validate

DOC = 'STUDENT_DESIGN_WORKSHOPS.md'

RTL = {
    'scope': ('Build a VGA oscilloscope', 'vga_scope', ('m-sar-dynamic','system-trace-history'), (
        ('capture','Capture ADC samples','Store two samples on the sampling enable and leave the ring unchanged in idle.',
         'else if(sample_en&&!frozen) begin','else if(!frozen) begin',
         'Gate every ring write and pointer update with the sample strobe.'),
        ('trigger','Trigger on a rising edge','Trigger at an upward threshold crossing after prehistory, then freeze after 31 post-trigger samples.',
         'previous<threshold&&sample>=threshold','previous>=threshold&&sample<threshold',
         'Compare adjacent samples and include equality on the incoming sample.'),
        ('envelope','Draw a waveform without hiding narrow spikes','Keep both extrema in a two-sample column regardless of sample order.',
         'assign high=a>b ? a : b;','assign high=a<b ? a : b;',
         'Keep a maximum and a minimum for each two-sample display bucket.'),
        ('cursors','Add time and voltage cursors','Report the same six sample intervals and 200 code difference when the cursor order is reversed.',
         'assign width_times_sample=(a>b ? {10\'d0,a}-{10\'d0,b} : {10\'d0,b}-{10\'d0,a});',
         'assign width_times_sample=a^b;',
         'Use absolute differences. Convert intervals using the sampling period, and codes using the ADC range.'),
    )),
    'tiles': ('Make a reusable VGA tile engine','vga_tiles',('arcade-switchyard-signals-interlock','system-ram-lanes'), (
        ('map','Store tiles and palette in memory','Render the palette value written for the tile at row 3, column 2.',
         'assign pixel=palette_front[index*6+:6];','assign pixel=palette_front[0+:6];',
         'Use the tile or sprite index to find the six-bit color entry.'),
        ('sprites','Add a sprite layer','Give the first sprite priority over the second and show the background when both leave.',
         'wire [3:0] index=top_hit ? color_front : second_hit ? color_b_front : background;',
         'wire [3:0] index=second_hit ? color_b_front : top_hit ? color_front : background;',
         'Resolve the two sprite hits before using the tile map.'),
        ('blanking','Update the scene during blanking','Keep the front scene stable while either tile is edited and publish both at the blanking boundary.',
         'if(blank&&(pending||commit_request)) begin','if(pending||commit_request) begin',
         'Latch the request and copy the back layer and sprite positions only at the first blank line.'),
        ('port','Port Switchyard Signals to the engine','The two sprites follow the repaired game logic, including red admission and blue stalling at the bridge.',
         'assign b_x=blue_x; assign b_y=blue_y;','assign b_x=red_x; assign b_y=red_y;',
         'Wire each train to its own sprite channel. The prior game module continues to arbitrate the bridge.'),
    )),
    'editor': ('Build a game level editor','vga_level_editor',('arcade-mirror-relay-loops','d-uart-map'), (
        ('paint','Move and paint tiles','Change only the addressed tile when the paint control is asserted.',
         'if(paint&&value<=4) board[address*3+:3]<=value;','if(paint&&value<=4) board[0+:3]<=value;',
         'Use the cursor address to index the packed board.'),
        ('validate','Validate a level','Reject a second source and accept exactly one source and one receiver.',
         'if(valid_room(board)) begin snapshot<=board;', "if(1'b1) begin snapshot<=board;",
         'Validate the whole board before snapshotting a save packet.'),
        ('uart','Save and reload a level over UART','Load an intact packet, reject a damaged or incomplete one, and receive a serialized 8N1 byte.',
         'if(rx_byte==rx_crc && !invalid && valid_room(shadow))','if(!invalid && valid_room(shadow))',
         'Check CRC and validity before committing the staging board. The timeout discards incomplete packets.'),
        ('play','Play the edited level','Route a pulse to the receiver on the default board and miss it after deleting the mirror.',
         "if(next_tile==4) begin hit<=1; live<=0; end","if(next_tile==4) begin hit<=0; live<=0; end",
         'Latch a hit only when the current edited geometry reaches the receiver.'),
    )),
    'audio': ('Make a chiptune sound engine','vga_chiptune',('arcade-echo-garden-replay','d-pwm'), (
        ('phase','Generate notes with a phase accumulator','Accumulate the programmed phase increment and read the square-wave polarity at the midpoint.',
         'assign square=phase[15];','assign square=phase[14];',
         'Use the top phase bit for a square wave and restart phase on a note onset.'),
        ('envelope','Shape a note envelope','Bound attack at 127, release gradually, and clamp the amplitude at zero.',
         "else level<=level<=4 ? 7'd0 : level-7'd4;","else level<=level<=4 ? 7'd0 : level-7'd8;",
         'Use separate attack and release increments and clamp each limit.'),
        ('mix','Mix voices with saturation','Preserve the linear middle range and clamp both out-of-range sums.',
         "assign sample=biased<0 ? 8'd0 : biased>255 ? 8'd255 : biased[7:0];",
         'assign sample=biased[7:0];',
         'Sum with signed headroom, bias to unsigned, and clamp before narrowing.'),
        ('sync','Synchronize music to the game','Change pitch once per visual cue and preserve it while the cue remains high.',
         'if(onset) note<=pad;','if(cue) note<=pad;',
         'Latch the new pitch on the cue edge. The Echo Garden board supplies the pad identity.'),
    )),
    'dma': ('Record sensor data without polling','sensor_dma',('system-cpu-program','ext-decimate'), (
        ('descriptor','Define a DMA transfer','Reject an out-of-bounds descriptor and expose the configured first write.',
         "if(end_address<16 && {1'b0,watermark}<=({1'b0,length_minus_one}+5'd1)) begin",
         "if({1'b0,watermark}<=({1'b0,length_minus_one}+5'd1)) begin",
         'Check the wider address sum before arming the descriptor to avoid wrap beyond the buffer.'),
        ('ring','Move samples into a ring buffer','Wrap a three-entry ring at the configured length and consume old samples in order.',
         "head<=head==last_offset ? 4'd0 : head+1'b1;","head<=head+1'b1;",
         'Compare against the configured final offset before incrementing the write pointer.'),
        ('watermark','Interrupt at a watermark','Assert the IRQ at two samples and drop it when consumption brings occupancy below two.',
         "used>={1'b0,watermark_save};","used>{1'b0,watermark_save};",
         'Use an inclusive threshold for the level interrupt.'),
        ('overrun','Recover from overrun','Record a dropped sample, accept a simultaneous pop and push, and clear the sticky overrun report.',
         'assign sample_ready=active&&!start&&(used<capacity||release_one);',
         'assign sample_ready=active&&!start&&used<capacity;',
         'Permit a write to a full ring if a read frees its oldest location on the same edge.'),
    )),
}

ANALYTICAL = {
    'bitcell-sram': ('Design a 6T SRAM bit cell',('system-ram-collision',), (
        ('sram-hold','Hold a bit','Keep the long-channel cell trip point between 0.38 V and 0.47 V.',
         'Start with a normalized pull-down of 2. The two cross-coupled inverters keep each other in opposite states.',
         'Identify the three transistor pairs in the supplied six-transistor SPICE deck.'),
        ('sram-read','Measure read disturb','Keep read disturb below 195 mV and preserve headroom to the nominal trip point.',
         'Try normalized access strength 1.2. Balance current from the precharged bit line against the pull-down device.',
         'Explain how the result changes when the initial bit-line voltage is reduced.'),
        ('sram-write','Find the write margin','Pull the node at least 70 mV below the inverter switching point.',
         'Start with a pull-up strength of 0.8. Compare the access transistor sinking current against the active pull-up.',
         'Describe the tradeoff when both pass gates are made weaker.'),
        ('sram-size','Compare two cell sizes','Reduce normalized device width while keeping both read and write margins.',
         'Try a 20% pull-down reduction. Compare the two current-balance margins before accepting the improvement.',
         'Explain the difference between this margin proxy and a butterfly static-noise-margin measurement.'),
    )),
    'comparator-trim': ('Trim a comparator at startup',('interview-comparator',), (
        ('trim-measure','Measure comparator offset','Estimate the trip voltage using a capture from opposite input sweep directions.',
         'Read the midpoint at +22 mV. Keep the sign so the correction acts in the opposite direction.',
         'Explain why one direction alone can confuse hysteresis with offset.'),
        ('trim-dac','Add a trim DAC','Cover at least ±45 mV with at most 0.5 mV of quantization error.',
         'A 0.8 mV trim step gives enough signed range and a half-step limit of 0.4 mV.',
         'Calculate how much range one bit would add at the same step size.'),
        ('trim-search','Search for the best trim code','Make enough signed midpoint decisions to center the measured device within 0.55 mV.',
         'Use seven decisions and compare the closest code on either side of the zero crossing.',
         'Describe a fallback if a trim DAC code changes by the wrong sign.'),
        ('trim-validate','Verify on held-out offsets','Check four new signed offsets and report the worst residual.',
         'Run the same code search on every declared offset. For the worked trim step the worst residual is about 0.4 mV.',
         'Explain which error terms are outside a static monotonic trim model.'),
    )),
    'pwm-buck': ('Build a buck converter',('ext-rail-soft-start','d-pwm'), (
        ('buck-cycle','Observe inductor current over a PWM cycle','Balance the change in inductor current and average 1.2 V from a 5 V input.',
         'Use 24% duty. Compare the on-time slope from VIN − VOUT with the off-time slope from −VOUT.',
         'Predict how doubling switching frequency changes ripple for the same duty and inductance.'),
        ('buck-filter','Size the output filter','Limit ideal capacitor ripple to 4 mV while keeping the inductor ripple between 100 and 240 mA.',
         'Start with 10 µH and 22 µF. Convert the triangular current ripple into capacitor ripple at 500 kHz.',
         'Estimate the additional ripple if ESR were 20 mΩ.'),
        ('buck-dcm','Cross into discontinuous conduction','Predict the current where the inductor valley just reaches zero.',
         'The boundary is one half of the current ripple. Use the selected 10 µH value and compare the 80 mA test load.',
         'Explain why the continuous-mode duty formula no longer fixes the output in discontinuous mode.'),
        ('buck-load','Check a load step','Estimate less than 25 mV sag and replace the new load current within 6 µs.',
         'Try 0.10 A/µs. Integrate the triangular current deficit over the ramp and divide the missing charge by C.',
         'Name the contributions an actual loop and ESR would add.'),
    )),
    'generated-clocks': ('Constrain a design with two clocks',('d-uart-timing','ext-release'), (
        ('clocks-generated','Define a generated clock','Declare a 40 ns clock from a 10 ns master with an explicit pin relationship.',
         'Choose divide-by-four and inspect the generated SDC source and generated pin.',
         'Explain how this differs from declaring a second unrelated 40 ns clock.'),
        ('clocks-related','Trace a path between related clocks','Account for arrival, setup and uncertainty before predicting the reported slack.',
         'Subtract 33.7 ns of arrival time and 1.2 ns of setup plus uncertainty from the 40 ns capture edge.',
         'Repeat the arithmetic for a capture edge one master period earlier.'),
        ('clocks-audit','Audit a timing exception','Exclude only the asynchronous entry path while retaining the timed second-stage and functional paths.',
         'Choose the scoped exception to the first synchronizer D pin and compare it with a clock-wide exclusion.',
         'Explain why the path between the synchronizer stages should remain timed.'),
        ('clocks-coverage','Catch a deliberately unconstrained output','Restore min and max delay on the transmit output and retain the earlier clock and input paths.',
         'Constrain tx from the generated clock and inspect both minimum and maximum I/O budgets.',
         'Describe how you would prove that every output has an intentional timing constraint.'),
    )),
    'reproducible-handoff': ('Prepare a reproducible tapeout handoff',('d-uart-route','l-handoff'), (
        ('handoff-freeze','Freeze the pin map and process revision','Lock the selected teaching profile and a four-port pin map.',
         'Select the locked profile and examine the exact names and directions in the pin table.',
         'Explain which later reports become stale if a port name or process revision changes.'),
        ('handoff-evidence','Review verification evidence','Bind geometry, connectivity and timing evidence to the current teaching source identity.',
         'Select current evidence and check all three report classes against the frozen profile.',
         'Explain how a passing synthesis report differs from connectivity evidence on streamed layout.'),
        ('handoff-reopen','Export and reopen the final files','Verify archive checksums and reopen the exact polygon and pin labels from the exported GDS stream.',
         'Reopen the original archive. Inspect its GDS, SDC, pin table, evidence and manifest.',
         'Alter a copy of a stream and show which check rejects it before geometry is read.'),
        ('handoff-reproduce','Reproduce the handoff from a clean checkout','Export the same pinned payload under two independent run labels and compare exact bytes.',
         'Pin export metadata so timestamps and execution labels do not change the reviewed ZIP.',
         'Explain when two semantically identical layouts could still differ at byte level.'),
    )),
}
WORLDS = {'sram':'analog-projects','trim':'analog-projects','buck':'analog-projects',
          'clocks':'testbenches','handoff':'capstone'}
HARD = {'sram-size','trim-validate','buck-load','clocks-audit','handoff-reproduce'}
EASY = {'sram-hold','trim-measure','buck-cycle','clocks-generated','handoff-freeze'}


def route_id(key):
    return 'workshop-'+key


def lessons():
    from .student_extension import build_paths

    result = build_paths(ANALYTICAL, (), WORLDS, {}, HARD, prefix='workshop', doc=DOC)
    for key, (title,_,entry,stages) in RTL.items():
        route = route_id(key)
        parents = list(entry)
        for stage, name, goal, fixed, _, method in stages:
            lesson_id = route+'-'+stage
            result.append(dict(
                id=lesson_id,title=name,path='digital',topic=title,summary=goal,minutes=25,
                starter='workshop-rtl-'+key,workspace=route,requires=parents,
                extension_route=route,vga_workshop=key!='dma',skills=['RTL','Verification'],doc='docs/'+DOC,
                steps=[dict(id='measure',kind='check',title='Verify the design',instructions=goal,
                            rule=dict(type='digital',design='workshop_'+key,checkpoint=stage)),
                       dict(id='explain',kind='reflection',title='Record a test observation',
                            instructions='Describe the stimulus, measured result and why the design produced it.')],
                sequence_material=dict(goal=goal,
                    actions=['Inspect the relevant RTL and reproduce the reference test.',
                             method,'Apply sources, then run the same short reference bench.'],
                    solution=method,code=fixed,
                    followup='Change one stimulus or timing assumption and predict the resulting evidence.'),
            ))
            parents = [lesson_id]
    return result


def difficulty():
    from .student_extension import path_difficulties

    levels = ('Easy','Medium','Medium','Hard')
    result = path_difficulties(ANALYTICAL,EASY,HARD,prefix='workshop')
    result.update({route_id(key)+'-'+stage[0]: difficulty for key, (_,_,_,stages) in RTL.items()
                   for stage,difficulty in zip(stages,levels,strict=True)})
    return result


def _shared_game(key, root):
    if key=='tiles':
        original = (root.parent/'vga-arcade/switchyard_signals.v').read_text(encoding='utf-8')
        return original.replace('output wire won,tone);',
            'output wire won,tone,output wire [3:0] track_rx,track_ry,track_bx,track_by);\n'
            '  assign track_rx=red_x; assign track_ry=red_y;\n'
            '  assign track_bx=blue_x; assign track_by=blue_y;',1)
    original = (root.parent/'vga-arcade/echo_garden.v').read_text(encoding='utf-8')
    return original.replace('output wire won,tone);',
        'output wire won,tone,output wire [1:0] music_pad);\n  assign music_pad=cue(cue_index);',1)


def config(key, *, completed=0):
    from .getting_started import resource_root

    _,top,_,stages = RTL[key]
    if type(completed) is not int or not 0 <= completed <= 4:
        raise ValueError('Choose an available workshop milestone.')
    root = resource_root()/'examples/student-hub/design-workshop'
    filename = top+'.v'
    text = (root/filename).read_text(encoding='utf-8')
    for _,_,_,original,fault,_ in stages[completed:]:
        if text.count(original)!=1:
            raise ValueError(f'Workshop fixture {filename} needs one exact edit target.')
        text = text.replace(original,fault,1)
    files = [dict(path=filename, role='rtl', text=text)]
    if key!='dma':
        files.append(dict(path='workshop_video.v',role='rtl',
                          text=(root/'workshop_video.v').read_text(encoding='utf-8')))
    if key in ('tiles','audio'):
        files.append(dict(path='arcade_logic.v',role='rtl',text=_shared_game(key,root)))
    files.append(dict(path='workshop_tb.sv',role='testbench',
                      text=student_workshop_benches.source(key,[stage[0] for stage in stages])))
    return dict(version=1,top=top,testbench='workshop_tb',files=files,include_dirs=['.'],
                defines={},waveform='wave.vcd',timeout=30)


def project(key, *, completed=0):
    p = example('empty')
    p['name'] = 'Student workshop · '+RTL[key][0]
    p['cells'][0].update(name=RTL[key][1],digital=config(key,completed=completed))
    return validate(p)
