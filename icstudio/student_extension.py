"""Eight integrated design paths, with shared analytical workspaces and RTL labs."""
from . import student_path_experiments as experiments

DOC = 'STUDENT_EXTENDED_PATHS.md'

# Each stage specifies its fixture, title, objective, guided solution and follow-up.
PATHS = {
    'async-stream': ('Move a stream between clock domains', ('d-event-cdc',), (
        ('release', 'Synchronize reset release',
         'Make reset assert immediately and release only after two destination clock edges.',
         'Open reset_release and trace release_pipe. Drive reset_n from release_pipe[1].',
         'Describe which parts of this behavior are visible in an RTL waveform and which depend on implementation.'),
        ('gray', 'Cross a Gray-coded pointer',
         'Keep every adjacent pointer transition, including wraparound, to one changed bit.',
         'Replace the straight binary assignment with binary ^ (binary >> 1). Verify all eight values and the inverse transform.',
         'Explain why this encoding still needs destination synchronizer stages and physical constraints.'),
        ('async_fifo', 'Build a dual-clock FIFO',
         'Accept exactly four writes before full and drain 24 ordered bytes across unrelated clocks and pointer wrap.',
         'Compare wgray against opposite_rd. The two high Gray bits encode the one-depth separation in this four-entry design.',
         'Identify the read-clock latency before a written byte becomes visible and explain why fullness can deassert conservatively.'),
        ('reset_epoch', 'Recover from a reset during traffic',
         'Flush in-flight bytes when either side requests reset, then deliver only bytes from the new epoch.',
         'Combine both active-low reset requests into arst_n. Each domain still uses its own reset-release pipeline.',
         'Write a different system-level contract for preserving in-flight data across a reset. State what would have to retain power and state.'),
    )),
    'verification': ('Write tests that catch real bugs', ('d-stream-buffer',), (
        ('scoreboard', 'Build a reference scoreboard',
         'Distinguish a wrong value, a missing value and an unexpected value from a correct transfer.',
         'Compare observed and expected bytes whenever a valid result exists. Also check that valid agrees with whether an item is expected.',
         'Try an identical pair of zero bytes with valid low and a result expected. Explain why value comparison alone misses the error.'),
        ('assertions', 'Add protocol assertions',
         'Catch a changed data word and a withdrawn valid bit while the receiver is stalled.',
         'Under previous_valid && !previous_ready, flag either !current_valid or a data change.',
         'Extend the idea to a ready/valid channel with packet boundary markers. State what else must remain stable.'),
        ('coverage', 'Find an untested corner with coverage',
         'Detect that a push and pop in the same cycle while full needs its own functional coverage bin.',
         'Decode the full-replace bin as full && push && pop. Compare the seen mask before and after the targeted vector.',
         'List two additional coverage bins for a real FIFO and write the transactions that would hit them.'),
        ('mutation', 'Catch a deliberate RTL mutation',
         'Distinguish correct transactions from recorded traces of a drop, an illegal state, an off-by-one and a wrong byte.',
         'Compare after_count with before_count + push - pop. Keep the popped-data check and inspect how the bench combines the state check.',
         'Propose a mutation the current cases miss. Write a concrete trace that exposes it.'),
    )),
    'precision-sensor': ('Design an analog sensor interface', ('a-weak-sensor',), (
        ('bridge-zero', 'Read a resistive bridge',
         'Balance the bridge at zero stimulus and preserve at least 30 mV at full scale.',
         'Use 1 kΩ for the reference leg. Compare the two divider ratios with a 1.00 kΩ and then a 1.04 kΩ sensor.',
         'Estimate sensitivity in mV/Ω near the balance point.'),
        ('bridge-gain', 'Choose instrumentation-amplifier gain',
         'Map the measured bridge range into a 1.8 V stage while preserving output headroom.',
         'Start at 23 V/V with the output centered at 0.9 V. Use the bridge result to check the full-scale excursion.',
         'Reduce the available output swing by 100 mV and recalculate the largest gain.'),
        ('bridge-servo', 'Remove a DC offset with a servo',
         'Suppress 0.05 Hz drift while passing a 15 Hz measurement signal.',
         'Start with a 1 Hz corner. Compare the measured fractions of the 0.05 Hz drift and 15 Hz signal.',
         'Explain the settling-time cost of moving the corner lower.'),
        ('bridge-ratio', 'Build a ratiometric measurement',
         'Keep the full-scale ADC code stable as the excitation changes from 2.7 V to 3.3 V.',
         'Select reference tracking. The ADC reference scales with excitation, as does the balanced bridge’s output.',
         'Name an error term that does not scale with excitation and would remain after the ratio cancels supply variation.'),
    )),
    'rail-protection': ('Start and protect a power rail', ('f-first',), (
        ('rail-budget', 'Budget startup inrush',
         'Charge 47 µF to 1.8 V with a 40 mA load while staying within a 100 mA source budget.',
         'Use I = C × ΔV/Δt + Iload and start with a 3 ms ramp.',
         'Recalculate with twice the output capacitance.'),
        ('rail-soft-start', 'Add soft start',
         'Program the regulator to stay near the prior ramp budget while preserving the inrush limit.',
         'Set soft start to the ramp that passed the inrush budget. Observe the current and elapsed time together.',
         'Recalculate for a load that draws 55 mA before the rail reaches its final voltage.'),
        ('rail-limit', 'Set a current limit',
         'Support a 130 mA load without allowing an overload to draw more than 200 mA.',
         'Start at a 160 mA clamp and compare the healthy and overload cases.',
         'Describe what the output voltage can do after the regulator enters current limit.'),
        ('rail-recovery', 'Recover from an overload',
         'Wait out a 12 ms fault and restore the rail by 30 ms from fault onset.',
         'Start with a 15 ms retry delay. Include the current-limited recharge time and the programmed soft-start time.',
         'Propose a longer-lived short-circuit test that distinguishes repeated retry from latched shutdown.'),
    )),
    'sample-chain': ('Sample and filter a noisy signal', ('m-sar-dynamic',), (
        ('adc-alias', 'Demonstrate aliasing with two tones',
         'Predict and identify the sampled image of a 3.3 kHz interferer at 4 kS/s.',
         'Enter 700 Hz and compare it with the largest non-signal spectral bin in the 80-sample record.',
         'Predict what a 3.75 kHz interferer would do to the 250 Hz tone.'),
        ('adc-antialias', 'Size an anti-alias filter',
         'Preserve at least 90% of the 250 Hz signal while passing at most 25% of the 3.3 kHz interferer.',
         'Start at an 800 Hz first-order corner. Evaluate both frequencies using the same pole.',
         'Determine whether a single pole could meet both targets if the useful signal moved to 700 Hz.'),
        ('adc-oversample', 'Compare oversampling with averaging',
         'Reduce sampled noise RMS by 40% while using at most four input samples per output.',
         'Average four consecutive samples. Compare the measured RMS with the nominal square-root rule for independent noise.',
         'Explain when mains interference or correlated noise breaks the square-root prediction.'),
        ('decimate', 'Decimate with a fixed-point filter',
         'Implement the four-sample average at one valid output per block, with no signed overflow.',
         'Use a signed ten-bit running sum. Arithmetic shift right by two, with the specified floor convention for negative fractional averages.',
         'Modify the proposed arithmetic to round to nearest, then list tie cases an independent bench needs to cover.'),
    )),
    'chip-io': ('Design a reliable chip interface', ('f-open-drain', 'd-event-cdc'), (
        ('io-translate', 'Translate between two voltage domains',
         'Meet the 1.8 V receiver’s high and low noise margins when driven by a 1.2 V source.',
         'Enable the translated output stage and compare VOH and VOL with the receiver thresholds.',
         'Evaluate the minimum receiver high margin if the translated output loses another 150 mV.'),
        ('io-isolate', 'Handle a powered-off receiver',
         'Keep modeled clamp current below 5 µA and hold the receiver-side output low when its supply is off.',
         'Enable power-off isolation. Check both clamp current and the quiet output state.',
         'Explain what device or cell information would be needed to trust the current value in silicon.'),
        ('io-interrupt', 'Synchronize an external interrupt',
         'Reject a single sampled glitch and emit one event for each of two sustained requests.',
         'Keep the two sampled synchronizer stages and require two or three consecutive high samples.',
         'Use the clock-domain crossing lesson to explain why a sampled filter cannot guarantee capture of every short asynchronous pulse.'),
        ('io-cycle', 'Verify the interface through a power cycle',
         'Hold reset until the rail settles and make the first valid event available by 19 ms.',
         'Wait about 5 ms after the modeled rail rise, using the isolation and qualification settings from earlier milestones.',
         'Describe the expected state of the interrupt if the external input stays high throughout the restart.'),
    )),
    'kelvin-layout': ('Carry a precision measurement through layout', ('l-width', 'l-via'), (
        ('kelvin-pickup', 'Add Kelvin sense connections',
         'Move both sense pickups to the load so the measured voltage excludes the force-route drop.',
         'Choose load-side sensing. The 12 mA stays on the force path while the high-impedance sense inputs observe the load.',
         'Explain why the same pickup strategy helps measure small shunt resistances.'),
        ('kelvin-extract', 'Extract force and sense routes',
         'Use the supplied geometry and sheet resistance to recover the total series resistance of the force path.',
         'Use 0.04 Ω per square and two 600 µm × 3 µm force routes. Enter the two-route total of 16 Ω.',
         'Calculate the corresponding sense-route resistance for a 200 µm × 2 µm route.'),
        ('kelvin-return', 'Measure error from a shared return',
         'Predict the voltage error that appears when the neighboring circuit draws 10 mA through the shared metal.',
         'Use 90 µm / 4 µm × 0.04 Ω per square and multiply by the switched current. Enter 9 mV.',
         'Predict the error if two neighbors turn on simultaneously.'),
        ('kelvin-repair', 'Repair the layout and rerun the bench',
         'Keep measurement error below 0.05 mV in the same force-current and switched-return case.',
         'Choose a dedicated sense return. The modeled sense-input bias draws 2 µA through its 200 µm × 2 µm route.',
         'Explain what contact, via and coupling terms a process-qualified extraction would have to include.'),
    )),
    'rf-measure': ('Match and measure an RF input', ('a-lc-bode',), (
        ('rf-reflection', 'Read reflection on a Smith chart',
         'Locate a 25 Ω load on a 50 Ω chart and predict the sign and magnitude of reflection.',
         'Normalize the load to 0.5. On the real axis use Γ = (z − 1)/(z + 1), which is approximately −0.333.',
         'Find the location and reflected power for a 100 Ω load.'),
        ('rf-match', 'Match a load with two reactances',
         'Transform 25 Ω to approximately 50 Ω at 100 MHz.',
         'Try 39.8 nH in series with the load and 31.8 pF from the input to ground. Read the residual reflection.',
         'Sketch the two Smith chart moves, using impedance for the series step and admittance for the shunt step.'),
        ('rf-loss', 'Measure bandwidth and loss',
         'Preserve a 20 MHz return-loss window around the match and stay within 0.5 dB insertion loss at 100 MHz.',
         'Try inductor Q = 20. Inspect the contiguous return-loss band and the insertion loss with the same matching elements.',
         'Compare the series loss with the reflected power to explain why low reflection does not guarantee low insertion loss.'),
        ('rf-deembed', 'Remove a fixture’s effect from a two-port measurement',
         'Recover the DUT magnitude and phase at 70, 100 and 130 MHz from a cascaded matched fixture.',
         'Enter the independently characterized 1.2 dB loss and 1.5 ns delay of each fixture side, then divide out both sides.',
         'Explain why this simplified correction needs full two-port treatment if the fixture itself reflects appreciably.'),
    )),
}

RTL_KEYS = {'release', 'gray', 'async_fifo', 'reset_epoch', 'scoreboard', 'assertions',
            'coverage', 'mutation', 'decimate'}
ANALYTIC_WORLDS = {'bridge': 'analog-projects', 'rail': 'analog-projects', 'adc': 'mixed',
                  'io': 'mixed', 'kelvin': 'layout', 'rf': 'analog'}
PREREQUISITES = {'async_fifo': ('ext-scoreboard',), 'mutation': ('d-stream-fifo',),
                 'decimate': ('d-average',)}
EASY = {'gray', 'bridge-zero', 'rail-budget', 'adc-alias', 'rf-reflection', 'kelvin-pickup'}
HARD = {'async_fifo', 'reset_epoch', 'mutation', 'bridge-ratio', 'rail-recovery', 'decimate',
        'io-cycle', 'kelvin-repair', 'rf-deembed'}


def lessons():
    return build_paths(PATHS, RTL_KEYS, ANALYTIC_WORLDS, PREREQUISITES, HARD,
                       prefix='ext', doc=DOC)


def build_paths(paths, rtl_keys, worlds, extra, hard, *, prefix, doc):
    result = []
    for path, (topic, entry, stages) in paths.items():
        prerequisites = entry
        for key, title, objective, solution, followup in stages:
            ident = prefix+'-'+key.replace('_', '-')
            if key in rtl_keys:
                design = prefix+'_'+key
                rule = dict(type='digital', design=design)
                world, workspace, starter = 'digital', ident, prefix+'-rtl-'+key
                actions = ('Run the starter and inspect the first failed reference assertion.',
                           'Edit the RTL or verification monitor. Keep the reference bench unchanged.',
                           'Apply sources and rerun the test. Inspect the relevant signals in Results.')
            else:
                design = key.split('-',1)[0]
                rule = dict(type='path_experiment', experiment=key)
                world = worlds[design]
                workspace = starter = 'ext-path-'+design
                actions = ('Open Edit and measure to inspect the teaching fixture.',
                           'Change the available setting and apply it.',
                           'Review the measured rows and revise any setting that misses a target.')
            result.append(dict(id=ident, title=title, topic=topic, path=world, starter=starter,
                               workspace=workspace, extension_route=path, summary=objective,
                               requires=[*prerequisites, *extra.get(key, ())],
                               minutes=20 if key not in hard else 35, skills=[topic], doc='docs/'+doc,
                               steps=[
                                   dict(id='measure', title='Verify and record evidence', kind='check',
                                        instructions=objective, rule=rule),
                                   dict(id='explain', title='Explain the measured result', kind='reflection',
                                        instructions='Record an input or test scenario, the evidence it produced, and why.'),
                               ], sequence_material=dict(goal=objective, actions=actions, solution=solution,
                                                         followup=followup)))
            prerequisites = (ident,)
    return result


def difficulty():
    return path_difficulties(PATHS, EASY, HARD, prefix='ext')


def path_difficulties(paths, easy, hard, *, prefix):
    return {prefix+'-'+key.replace('_', '-'): 'Easy' if key in easy else 'Hard' if key in hard else 'Medium'
            for _, _, stages in paths.values() for key, *_ in stages}


def project(group):
    from .model import example, validate

    keys = [key for key in experiments.SETTINGS if key.startswith(group+'-')]
    project = example('empty')
    project['name'] = 'Student teaching model · '+{
        'bridge': 'Sensor interface', 'rail': 'Power rail', 'adc': 'Sample chain',
        'io': 'Chip interface', 'kelvin': 'Kelvin routing', 'rf': 'RF match',
        'bringup': 'UART bring-up', 'control': 'Heater controller', 'jitter': 'Clock jitter',
        'receiver': 'RF receiver', 'package': 'Package interconnect',
        'sram': 'Six-transistor SRAM', 'trim': 'Comparator trim', 'buck': 'Buck converter',
        'clocks': 'Related-clock constraints', 'handoff': 'Handoff review',
    }[group]
    project['student_path_study'] = dict(group=group, settings=experiments.settings_for(keys))
    return validate(project)
