"""Student Hub lesson descriptions for the digital, ADC and amplifier sequences."""
from . import student_digital_sequence

DOC = 'STUDENT_DESIGN_SEQUENCES.md'

# id, fixture, parent lessons, title, check, guided actions, and worked solution.
RTL = (
    ('d-stream-buffer', 'stream_buffer', ('d-pipeline',), 'Hold stream data under backpressure',
     'Preserve an accepted byte while the receiver stalls. Allow dequeue and replacement on the same edge.',
     ('Run the starter with the original testbench and inspect the stall failure.',
      'Edit the input-ready expression so a full register can only be replaced if the receiver is ready.',
      'Apply sources, run the lesson, and inspect in_ready, out_valid and out_data.'),
     'Make in_ready equal to !out_valid || out_ready. The register updates only when it can accept a new item.',
     'Predict the valid, ready and data signals if the upstream source pauses just as the receiver resumes.'),
    ('d-stream-fifo', 'stream_fifo', ('d-stream-buffer',), 'Queue a stream in a four-entry FIFO',
     'Keep FIFO order through wraparound, full stalls and a simultaneous push and pop.',
     ('Use the valid/ready rule from the buffer to identify push and pop.',
      'Follow the read and write pointers and repair the occupancy update.',
      'Run the original bench and find the cycle that replaces the head of a full queue.'),
     'Hold count when push and pop agree. Increment for push only and decrement for pop only. The pointers advance independently.',
     'Try to predict the read pointer and occupancy after another four transfers through a full queue.'),
    ('d-stream-arbiter', 'stream_arbiter', ('d-stream-fifo',), 'Arbitrate two streams fairly',
     'Alternate accepted grants during contention and preserve a held selection through downstream stalls.',
     ('Treat each request as the valid bit of a FIFO output.',
      'Repair the two-request grant using the last accepted requester. Leave the stall lock in place.',
      'Inspect a stalled grant and three consecutive accepted grants in the reference waveform.'),
     "Use grant = last ? 2'b01 : 2'b10 when both request. Update last only when a grant is accepted.",
     'Consider an always-valid upstream FIFO and a bursty one. Identify the next accepted grant when the burst arrives during a stall.'),
    ('d-event-cdc', 'event_cdc', ('d-stream-arbiter',), 'Transfer an event between two clocks',
     'Deliver each accepted request exactly once at two clock ratios and keep the destination pulse one cycle wide.',
     ('Trace request through req_meta and req_sync, and ack through ack_meta and ack_sync.',
      'Restore the destination acknowledgement after consuming a new request.',
      'Verify the event count and inspect the two synchronizer stages in each direction.'),
     'When req_sync differs from ack, raise event_pulse for one destination cycle and set ack to req_sync. The source becomes ready after the acknowledgement returns.',
     'Explain how both domains would reestablish the toggle state if only one of them could reset.'),
    ('d-address-decode', 'address_decode', ('d-logic',), 'Decode a memory-mapped address',
     'Select exactly one register at 0x10 or 0x14. Flag every other valid address, including misaligned aliases.',
     ('Read the two addresses and the idle/error contract.',
      'Find why 0x11 aliases to 0x10 and repair the case expression.',
      'Run the exhaustive bench covering all 256 addresses with valid low and high.'),
     'Decode the full address in case (addr). Keep select clear on idle and on all unmapped addresses.',
     'Add a hypothetical third word address to the map and list the adjacent misaligned addresses that should still fault.'),
    ('d-byte-registers', 'byte_registers', ('d-address-decode',), 'Implement byte-enabled registers',
     'Update only selected byte lanes and preserve register contents on idle or erroneous writes.',
     ('Open the decoder carried into this starter and identify the one-hot select.',
      'Repair the high-byte write enable on the threshold register.',
      'Use the regression waveform to compare the high-byte-only and low-byte-only writes.'),
     'Use strb[1] for threshold[15:8] and strb[0] for threshold[7:0]. The prior decoder continues to reject unaligned writes.',
     'Work out the contents after a zero-strobe write followed by low-byte and high-byte writes in the opposite order.'),
    ('d-interrupt-status', 'interrupt_status', ('d-byte-registers', 'd-event-cdc'), 'Build a write-one-to-clear interrupt register',
     'Keep events pending until software clears them. Preserve a new event when it arrives on the same edge as a clear.',
     ('Trace the existing register bank and the new status word at 0x18.',
      'Use byte enable zero for clears and make a same-cycle hardware event take priority.',
      'Inspect the regression case where a clear and a new event affect the same pending bit.'),
     'Use (pending & ~clear) | events after reset. This clears a written-one bit while allowing a simultaneous hardware event to set it again.',
     'Describe how the event bridge could drive one pending bit and what software should do before returning from the interrupt.'),
)

UART = (
    ('d-uart-map', 'd-serial', 'Map a UART and prove it still works',
     'Capture a passing UART regression, a SKY130 HD mapped netlist and a passing RTL-to-mapped equivalence result.',
     ('Open RTL and run Simulate on the original UART testbench.',
      'Choose SKY130 HD under Design setup, run Mapped synthesis and then run Equivalence.',
      'Read the mapped cell count and the equivalence partition report before checking the milestone.'),
     'Use the built-in UART without RTL or testbench changes. Select SKY130 HD, run mapped synthesis and use that netlist for the equivalence check.',
     'Open the deliberately altered mapped-register example linked in the guide and describe what a counterexample shows.'),
    ('d-uart-timing', 'd-uart-map', 'Constrain a UART and read its worst timing path',
     'Restore the missing output delay and capture a complete pre-layout setup and hold report.',
     ('Open the constraint source and find the clock, input budgets and missing output budget.',
      'Restore the 1 ns output delay for tx and busy. Apply sources and run Timing using mapped synthesis.',
      'Record the launch and capture points and slack from the worst setup and hold paths.'),
     'Use set_output_delay 1 -clock core_clk [get_ports {tx busy}]. Preserve the 10 ns clock and 1 ns input delays. Pre-layout hold may be negative.',
     'Explain which category of paths disappears or becomes incomplete when the output delay is omitted.'),
    ('d-uart-route', 'd-uart-timing', 'Close UART timing after routing',
     'Finish the working UART, capture passing extracted timing and check physical-netlist equivalence with the same clock and I/O budgets.',
     ('In the same project, rerun the pre-layout timing baseline if your inputs changed.',
      'Choose Run to GDS. Use the finished implementation for the extracted Timing and Equivalence runs.',
      'Compare the same library corner before and after routing. Inspect setup, hold, path pins and the routed SPEF evidence.'),
     'Preserve the timing lesson’s SDC. Run to GDS, use the finished implementation as upstream, then review extracted setup and hold and the physical equivalence PASS.',
     'Explain why a pre-layout hold result can change after placement, clock-tree synthesis and routing.'),
)

ADC = (
    'Measure SAR ADC dynamic performance', 'Compare coherent 16-sample sine records at two acquisition rates.',
    ('Open the SAR sample-and-hold and trace the input, track clock and held voltage.',
     'Run the nominal and fast cases. Each records sixteen samples across three sine periods and evaluates them with the same ideal four-bit SAR decisions.',
     'Open Results and compare the held voltages, SAR codes, bin powers, SNDR and ENOB.'),
    'Use bin 3 as the fundamental, discard the mean, and include all other positive-frequency bins in the residual. Convert SNDR to ENOB using (SNDR - 1.76)/6.02.',
    'Try the same frequency bin at a smaller input amplitude. Explain how signal power changes relative to quantization error.',
)

PVT = (
    'Find the PVT corner that limits an amplifier', 'Find the lowest measured phase margin and compare a compensation change over the same process, supply and temperature cases.',
    ('Open the SKY130 amplifier core and inspect the two reduced compensation capacitors CC1 and CC2.',
     'Change one or both compensation capacitor sizes and run the PVT comparison.',
     'Compare nominal and the worst measured condition in both copies. Open the AC evidence and use the first falling unity crossing.',
     'Record whether any case crosses the 45° requirement and what restoring compensation does to unity-gain frequency.'),
    'Try 22 µm square for CC1 and CC2 as a starting point. Compare both designs at the same condition and keep failures visible.',
    'Repeat one condition with a different load capacitance and describe the effect on the phase margin and crossing.',
)


def _lesson(key, starter, parent, title, goal, actions, solution, followup, *,
            world='digital', rule, workspace=None):
    return dict(
        id=key, path=world, workspace=workspace or key, starter=starter, title=title,
        topic={'digital': 'Digital design paths', 'mixed': 'Converter characterization',
               'analog-projects': 'PVT verification'}[world],
        summary=goal, requires=list(parent), minutes=35, skills=[title], doc='docs/'+DOC,
        steps=[
            dict(id='measure', kind='check', title='Verify and record evidence',
                 instructions=goal, rule=rule),
            dict(id='explain', kind='reflection', title='Explain the measured result',
                 instructions='Record the test conditions, one observed result, and which mechanism produced it.'),
        ],
        sequence_material=dict(goal=goal, actions=actions, solution=solution, followup=followup),
    )


def lessons():
    units = [
        _lesson(key, kind, parents, title, goal, actions, solution, followup,
                rule=dict(type='digital', design=kind))
        for key, kind, parents, title, goal, actions, solution, followup in RTL
    ]
    units.extend(
        _lesson(key, 'uart-implementation', (parent,), title, goal, actions, solution, followup,
                rule=dict(type='uart_implementation', stage=key.removeprefix('d-uart-')),
                workspace='uart-implementation')
        for key, parent, title, goal, actions, solution, followup in UART
    )
    units.extend((
        _lesson('m-sar-dynamic', 'sar-dynamic', ('m-ramp', 'm-settling'), *ADC,
                world='mixed', rule=dict(type='sequence_experiment', experiment='adc')),
        _lesson('project-opamp-pvt', 'opamp-pvt', ('project-opamp',), *PVT,
                world='analog-projects', rule=dict(type='sequence_experiment', experiment='pvt')),
    ))
    return units


def uart_project():
    from .digital_design import config
    from .digital_examples import uart_project as reference
    from .model import validate

    p = reference()
    p['name'] = 'Student lab · UART implementation'
    for source in config(p)['files']:
        if source['role'] == 'constraint':
            source['text'] = '\n'.join(line for line in source['text'].splitlines()
                                       if not line.startswith('set_output_delay')) + '\n'
    return validate(p)


def create_digital(kind):
    return student_digital_sequence.project(kind)
