"""Student Hub lessons that connect design, instruments, and measured evidence."""

from .model import example, validate

DOC = 'docs/STUDENT_INSTRUMENT_LABS.md'
STARTER = 'instrument-'

# The reference RTL and the independent bench are stored separately. Each of
# these small mutations leaves the design runnable so the learner sees a symptom.
RTL = {
    'spectrum': ('vga_spectrum', (
        ('localparam integer ACC_WIDTH = 19;', 'localparam integer ACC_WIDTH = 15;'),
    )),
    'button': ('vga_button', (
        ('FALL = 90;', 'FALL = 160;'),
        ('LAST_SAMPLE = 3;', 'LAST_SAMPLE = 0;'),
    )),
    'delta-sigma': ('delta_sigma', (
        ('integrator + extended_signal - feedback;', 'integrator + extended_signal + feedback;'),
        ('$signed({1\'b0, full_count, 3\'b000})', '$signed({2\'b00, ones, 3\'b000})'),
    )),
}

TITLES = {
    'spectrum': 'Build a VGA spectrum analyzer',
    'button': 'One press, one move',
    'delta-sigma': 'Build a one-bit ADC',
    'clock-in-adc': 'Who put the clock in my ADC?',
    'spiral-filter': 'Build a filter around a spiral you drew',
}

DIFFICULTY = dict(zip(TITLES, ('Medium', 'Easy', 'Hard', 'Hard', 'Hard'), strict=True))


def _lesson(key, world, summary, minutes, requires, skills, tasks, reflection, *, starter=None, **fields):
    check = 'layout_study' if world == 'layout' else 'digital'
    steps = [
        dict(id=stage, kind='check', title=title, instructions=instructions,
             rule=dict(type=check, design='instrument_' + key, checkpoint=stage)
             if check == 'digital' else dict(type=check))
        for stage, title, instructions in tasks
    ]
    steps.append(dict(id='reflect', kind='reflection', title='Record what changed', instructions=reflection))
    return dict(id=STARTER + key, title=TITLES[key], path=world, topic='Instrument design labs',
                workspace=STARTER + key, starter=starter or STARTER + key, summary=summary,
                minutes=minutes, requires=requires, skills=skills, steps=steps, doc=DOC, instrument_lab=key, **fields)


def lessons():
    return [
        _lesson('spectrum', 'digital',
                'Turn tones from a chiptune circuit into four VGA frequency bars.', 40,
                ['workshop-scope-cursors', 'workshop-audio-mix'], ['Fixed-point RTL', 'VGA', 'Testbenches'], (
            ('single', 'Find one tone', 'Verify that the quiet tone makes bin 1 dominant and that frame_valid pulses once per 16 accepted samples, including when the strobe pauses.'),
            ('overflow', 'Fix a loud tone', 'Recover a dominant bin 3 for the loud tone while keeping the quiet-tone and sample-cadence checks passing.'),
            ('two-tone', 'Resolve two tones and clear the display', 'Find both peaks at bins 2 and 4. Verify that the next silent record and a separate reset each clear all four reported levels.'),
        ), 'Keep the quiet, loud and two-tone bin readings and a frame_valid trace. Explain how a full record can overflow an accumulator even when each product fits.',
                vga_workshop=True),
        _lesson('button', 'digital',
                'Use voltage hysteresis and a stable-sample counter to make a rover move once per press.', 25,
                ['d-pwm'], ['Hysteresis', 'RTL', 'VGA'], (
            ('hysteresis', 'Clean up a slow edge', 'Switch high at voltage code 160 and low at 90. Show that code 120 preserves either state depending on the earlier input.'),
            ('one-move', 'Filter bounce and rearm on release', 'Change the stable level after exactly four consecutive disagreeing samples. Emit a one-clock pulse on qualified presses and zero pulses on release.'),
        ), 'Annotate one press and one release with voltage, raw_level, stable and pressed. Count the accepted samples and explain when the next press can be accepted.',
                vga_workshop=True),
        _lesson('delta-sigma', 'mixed',
                'Close an ideal first-order delta-sigma loop, decimate its bitstream, and inspect the quantization-error FFT.', 50,
                ['ext-decimate', 'm-sar-dynamic'], ['Oversampling', 'Fixed-point RTL', 'FFT'], (
            ('feedback', 'Close the one-bit feedback loop', 'Recover the expected density within one bit in 64 accepted samples for both +64 and −64 input codes. The DAC levels are ±128.'),
            ('decimation', 'Recover new DC inputs', 'Produce one result per 32 accepted bits, include the final bit, and recover two additional signed DC inputs to within 8 codes each.'),
            ('spectrum', 'Measure where the error goes', 'Compare the equal-width error FFT bands 1–8 and 24–31. In this coherent sine case the upper band must contain more than four times the lower-band error power.'),
        ), 'Keep the two DC prediction and measurement pairs and both FFT band powers. Explain which change shapes the error and which step filters before reducing the sample rate.'),
        _lesson('clock-in-adc', 'layout',
                'Trace a wrong ADC code to capacitive coupling from a neighboring clock and repair the route.', 35,
                ['l-noise', 'm-codes'], ['Parasitic coupling', 'Sampling', 'Layout verification'], (
            ('close', 'Catch the phase-dependent code error', 'Show that the close layout changes at least one code near the clock edge, with code 6 before the edge and after the node recovers.'),
            ('space', 'Move the clock and repeat the phase sweep', 'Preserve code 6 at all five apertures while the extractor still models clock-to-sense coupling. Keep the original circuit and aperture times.'),
        ), 'Make a before-and-after table with the five aperture times, held voltages and codes. Use the residual coupling and voltage margin to explain why the repaired route passes.',
                starter='layout-study-noise', layout_lab='clock-in-adc'),
        _lesson('spiral-filter', 'layout',
                'Characterize two generated spirals in openEMS and use their complex impedance in a tuned filter.', 60,
                ['l-spiral', 'a-lc-bode'], ['Layout', 'EM simulation', 'RF filters'], (
            ('reference', 'Characterize the reference spiral', 'Attach a current two-mesh openEMS result with at least 51 points covering 1–3 GHz. The reference must be inductive at 2 GHz.'),
            ('candidate', 'Draw and characterize a second spiral', 'Change the winding and characterize it with the same frequency grid, scope and solver fixture. Keep its 2 GHz inductance within 25% of the reference.'),
            ('compare', 'Tune the filter and compare both coils', 'Use one tuning capacitor for both coils. Place both peaks between 1.5 and 2.5 GHz and keep both −3 dB crossings of each response inside the sweep.'),
        ), 'Keep the predicted capacitor, both coil impedances and both filter peaks, losses and bandwidths. Defend your coil choice for a design that prioritizes low insertion loss.',
                starter='layout-study-spiral-filter', layout_lab='spiral-filter'),
    ]


def difficulty():
    return {STARTER + key: level for key, level in DIFFICULTY.items()}


def teaching():
    authored = {
        'spectrum': (
            'Coherent input tones line up with frequency bins. Each bin accumulates sine and cosine correlations.',
            'The maximum product magnitude is 128 × 127. A 16-product sum is bounded by 260,096, which fits in 19 signed bits. The bars show |I| + |Q| as a phase-dependent relative level.',
            'Try a tone halfway between two measured bins and predict how its energy spreads.',
            'What happens if a new bar value is published before the end of a sample record?',
            'Keep the four bin levels for the single-tone, loud-tone, two-tone and silence cases.',
        ),
        'button': (
            'Hysteresis uses two voltage thresholds. A separate time filter qualifies mechanical contact bounce.',
            'A rise above 160 sets the front end high. It stays high until the voltage falls to 90. Qualify both changes for four samples.',
            'Compare three consecutive samples below 90 against four, including the detector’s one-sample handoff to the qualifier.',
            'What changes when the debounce clock runs twice as fast?',
            'Keep the input voltage, raw state, stable state and press event waveforms.',
        ),
        'delta-sigma': (
            'Negative feedback balances the long-term average of a one-bit DAC against the input.',
            'With a +64 input and ±128 feedback, three quarters ones give the required average. A 32-sample boxcar gives 8-code spacing.',
            'Try a DC input near full scale and predict the pulse density and recovered output.',
            'Why does a decimator need low-pass filtering before it reduces the sample rate?',
            'Keep two recovered codes and the FFT power for both frequency bands.',
        ),
        'clock-in-adc': (
            'A clock edge can inject charge into a nearby high-impedance net. An ADC samples the disturbance according to its aperture timing.',
            'An input of 0.630 V reads code 6 with a 0.1 V step. A positive glitch of at least 70 mV can push a sample into code 7.',
            'Predict which aperture would be most vulnerable if the clock edge moved later.',
            'How can a fixed-clock-phase test miss the failure?',
            'Keep both RC waveforms and the phase sweep of held voltages, ideal codes and voltage margin below the upper code boundary.',
        ),
        'spiral-filter': (
            'A layout-derived impedance includes frequency-dependent loss and reactance. A series capacitor cancels inductive reactance near resonance.',
            'At 2 GHz with a coil reactance of 25 Ω, 1/(2πf X) gives roughly 3.18 pF.',
            'Double both port resistances and predict the change in insertion loss and bandwidth.',
            'How can two coils with similar inductance have different filter insertion loss?',
            'Keep both coil layouts, their verified openEMS results, the common capacitor, and both filter bandwidths and peak losses.',
        ),
    }
    fields = ('concept', 'worked_example', 'try_next', 'interview', 'artifact')
    return {STARTER + key: dict(zip(fields, note, strict=True)) for key, note in authored.items()}


def practice(lesson):
    guidance = {
        'spectrum': {
            'single': ([
                'Optional preview. Open VGA Playground and switch input bit 1 to move the lead tone between the first two bars.',
                'Run the unedited lesson and open Results. In the quiet-tone case, compare the four levels in the simulation log.',
                'In the waveform, count rising edges with sample_en high and locate frame_valid.',
            ], 'The quiet tone fits in the starter accumulator. Each completed record publishes after the sixteenth accepted sample.'),
            'overflow': ([
                'Keep the original quiet and loud readings. In spectrum_bin, compare the largest signed product with the sum of sixteen products.',
                'Edit the accumulator width, apply sources and rerun. Compare the loud-tone readings at the same stimulus.',
            ], 'Choose ACC_WIDTH = 19. The 260,096 worst-case magnitude bound fits in a 19-bit signed accumulator.'),
            'two-tone': ([
                'Keep the same reference bench. Read the logs for the two-tone, silent and reset cases, and compare the four reported levels.',
                'Optional preview. Enable bit 0 for a second tone. Bit 6 enables audio. The preview uses a different bin pair from the reference test.',
            ], 'The two-tone record has peaks at bins 2 and 4. A complete record of zeros clears all levels, and reset can clear a nonzero result immediately.'),
        },
        'button': {
            'hysteresis': ([
                'Run the starter. In Results, compare raw_level at the two times the sampled voltage equals 120.',
                'Open button_schmitt. Adjust the thresholds, apply sources and rerun. Check both threshold boundaries and the retained state at 120.',
            ], 'Use RISE = 160 and FALL = 90. A voltage between them leaves raw_level unchanged.'),
            'one-move': ([
                'Trace voltage, raw_level, stable and pressed. The qualifier reads the detector’s previous sampled value.',
                'Adjust the qualifier so an interrupted run of disagreeing samples resets the count. Count the stable samples before a press and before a release.',
                'Optional preview. Hold bit 0 for about half a second and then release it. Orange shows the raw level, green shows the qualified level, and the rover advances when pressed pulses.',
            ], 'Set LAST_SAMPLE = 3. The first disagreeing sample increments from zero; the fourth changes stable. Only a qualified rising transition pulses pressed.'),
        },
        'delta-sigma': {
            'feedback': ([
                'Predict how many ones would average to each DC input if every one contributes +128 and every zero contributes −128.',
                'Run the starter and compare the two counts in Results. Follow signal, integrator and bit_out, then repair the feedback sign and rerun.',
            ], 'Use integrator + extended_signal − feedback. The repaired loop produces about 48 and 16 ones out of 64 for +64 and −64.'),
            'decimation': ([
                'Calculate the output of a 32-bit block with a one only in its final position. Compare it with the boxcar reading in Results.',
                'Repair the count used on the output edge. Read both DC reconstructions in the simulation log and check valid in the waveform.',
            ], 'Use full_count, which includes bit_in. The reconstruction is 8 times the ones count minus 128.'),
            'spectrum': ([
                'Open the simulation log and find the 64-point FFT of the one-bit DAC output minus the known input.',
                'Compare bins 1–8 with 24–31 in squared code units. Use the band sums to compute a ratio for this record.',
            ], 'With negative feedback, the upper band should have more than four times the lower-band error power. The FFT here measures the raw loop error before the boxcar.'),
        },
        'clock-in-adc': {
            'close': ([
                'Predict the disturbance required to move a 0.630 V input to the next 0.100 V code boundary.',
                'Open the close layout, run the ADC phase sweep and check the step. Open Results to locate the sense glitch on the extracted waveform.',
                'Keep the five sampled voltages and codes from the checkpoint as your baseline.',
            ], 'The next boundary is 0.700 V, or 70 mV above the input. An aperture soon after the rising clock edge can cross that boundary.'),
            'space': ([
                'Use Set clock spacing to move the complete clock route and its terminals. Choose a spacing that keeps the edge-to-edge gap within the model’s 5 µm coupling range.',
                'Repeat the identical sweep. Compare the residual coupling and minimum voltage margin with the baseline.',
            ], 'Try a 5.0 µm centerline separation. The two 0.4 µm routes are then 4.6 µm apart edge to edge, so the model still includes coupling.'),
        },
        'spiral-filter': {
            'reference': ([
                'Open Workspace and select the reference spiral. Under EM results, choose Run openEMS and Verified result.',
                'Keep the included teaching stack and record the run settings. Check the step when the sweep is attached, then keep R, X and Q at 2 GHz.',
            ], 'Use a 1–3 GHz sweep with at least 51 points. The saved openEMS result reports resistance and reactance used at 2 GHz.'),
            'candidate': ([
                'Use Tune candidate coil. Change one dimension and predict its effect on coil loss before you run.',
                'Characterize the candidate with the same settings. Compare the two 2 GHz impedances before proceeding.',
            ], 'Try widening the winding with the same turn count. If the inductance leaves the allowed range, reduce the size of the change and rerun.'),
            'compare': ([
                'Use the reference 2 GHz reactance to calculate CTUNE. Enter the capacitor in the final step’s schematic. Use the two original 2 Ω terminations.',
                'Check the step for both responses. Save the peak insertion losses and the two bandwidths. Iterate the capacitor if the crossings fall outside the sweep.',
            ], 'At the target frequency f, set C near 1/(2πfX). Studio uses each saved coil impedance in the same series network and measures bandwidth 3 dB below each peak.'),
        },
    }
    key = lesson['instrument_lab']
    tasks = {step['id']: [step['instructions'], *guidance[key][step['id']]]
             for step in lesson['steps'] if step['kind'] == 'check'}
    return dict(tasks=tasks, questions={})


def project(key, *, repaired=False):
    from .getting_started import resource_root

    top, mutations = RTL[key]
    root = resource_root() / 'examples/student-hub/design-workshop'
    filename = top + '.v'
    source = (root / filename).read_text(encoding='utf-8')
    if not repaired:
        for reference, fault in mutations:
            if source.count(reference) != 1:
                raise ValueError('An instrument starter needs one exact edit target in ' + filename)
            source = source.replace(reference, fault, 1)
    files = [dict(path=filename, role='rtl', text=source)]
    if top.startswith('vga_'):
        files.append(dict(path='workshop_video.v', role='rtl',
                          text=(root / 'workshop_video.v').read_text(encoding='utf-8')))
    if key == 'spectrum':
        # Use the same phase generator and saturated mixer as the chiptune lab.
        chiptune = (root / 'vga_chiptune.v').read_text(encoding='utf-8')
        for name, next_module in (('tune_phase', 'tune_envelope'), ('tune_mixer', 'tune_sync')):
            module_start = 'module ' + name + '('
            start = chiptune.index(module_start)
            end = chiptune.index('module ' + next_module + '(', start + len(module_start))
            files.append(dict(path=name + '.v', role='rtl',
                              text='// SPDX-License-Identifier: GPL-3.0-or-later\n' + chiptune[start:end]))
    testbench = top + '_tb.sv'
    files.append(dict(path=testbench, role='testbench', text=(root / testbench).read_text(encoding='utf-8')))
    p = example('empty')
    p['name'] = 'Student lab · ' + TITLES[key]
    p['cells'][0].update(name=top, digital=dict(
        version=1, top=top, testbench='instrument_tb', files=files, include_dirs=['.'],
        defines={}, waveform='wave.vcd', timeout=30,
    ))
    return validate(p)
