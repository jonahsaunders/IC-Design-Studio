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
            ('single', 'Find one tone', 'Open VGA Playground and watch the first bar. Turn on input bit 1 to move the lead tone. '
             'Run the reference bench. The quiet input should produce one dominant bin and one frame-valid pulse per 16 accepted samples.'),
            ('overflow', 'Fix a loud tone', 'Open RTL and find ACC_WIDTH in spectrum_bin. Work out a width for the sum of '
             '16 signed products, then enter 19. Rerun and inspect the loud bin-3 case in the Results log.'),
            ('two-tone', 'Resolve two tones and clear the display', 'Inspect the independent two-tone and silence cases. '
             'Check that bins 2 and 4 are dominant, that the next silent record clears the bins, and that reset clears the published result. '
             'In VGA Playground, turn on input bit 0 to add a second tone. Input bit 6 enables the audio output.'),
        ), 'Record the bin readings for the quiet tone, loud tone and two-tone case. Explain the effect of the narrow accumulator.',
                vga_workshop=True),
        _lesson('button', 'digital',
                'Use voltage hysteresis and a stable-sample counter to make a rover move once per press.', 25,
                ['d-pwm'], ['Hysteresis', 'RTL', 'VGA'], (
            ('hysteresis', 'Clean up a slow edge', 'Open RTL. Keep the rising threshold at code 160 and set the falling threshold to 90. '
             'Verify that code 120 preserves a high state and code 130 leaves an initially low state low. The bench uses voltage codes.'),
            ('one-move', 'Filter bounce and rearm on release', 'Hold input bit 0 in VGA Playground to see the raw detector and the rover. '
             'Set LAST_SAMPLE so the stable level changes on the fourth consecutive disagreeing sample. '
             'Run the bench to check a noisy tap, a long hold, a noisy release, and a new press.'),
        ), 'Record the rising and falling thresholds and the press count for each stimulus. Explain when the next press can be accepted.',
                vga_workshop=True),
        _lesson('delta-sigma', 'mixed',
                'Close an ideal first-order delta-sigma loop, decimate its bitstream, and inspect the quantization-error FFT.', 50,
                ['ext-decimate', 'm-sar-dynamic'], ['Oversampling', 'Fixed-point RTL', 'FFT'], (
            ('feedback', 'Close the one-bit feedback loop', 'Open RTL and trace the integrator, sign comparator and ±128 feedback DAC. '
             'Subtract the DAC output from the input. Run the reference bench and find the bit densities for the two DC inputs in the waveform.'),
            ('decimation', 'Recover hidden DC inputs', 'Finish the 32-sample boxcar by counting the final bit before translating ones to a signed output. '
             'Check output cadence, all ones, and two held-out signed DC inputs within 8 codes. Open Results to read both measured outputs.'),
            ('spectrum', 'Measure where the error goes', 'Run the coherent sine case. The reference bench subtracts the ideal input from the '
             'one-bit DAC levels, computes a 64-point FFT, and prints every positive-frequency bin. Compare equal-width bands at bins 1–8 and 24–31.'),
        ), 'Record both DC estimates and both FFT band powers. Explain how signed feedback and decimation affect the result.'),
        _lesson('clock-in-adc', 'layout',
                'Trace a wrong ADC code to capacitive coupling from a neighboring clock and repair the route.', 35,
                ['l-noise', 'm-codes'], ['Parasitic coupling', 'Sampling', 'Layout verification'], (
            ('close', 'Catch the phase-dependent code error', 'Open the close-route layout, then run the ADC phase sweep. '
             'The checker samples the extracted sense trace at fixed apertures, adds the 0.630 V input bias, and reads an ideal 4-bit code. '
             'The baseline should fail near the edge and pass at the last aperture.'),
            ('space', 'Move the clock and repeat the phase sweep', 'Use Set clock spacing to move the complete clock route and its terminals. '
             'Try 6–8 µm centerline separation. Run the same sweep and keep the original code at every aperture. '
             'Open Results to compare the extracted sense trace with the schematic trace.'),
        ), 'Record the aperture times, held voltages, codes before and after routing, and the assumptions in this RC teaching model.',
                starter='layout-study-noise', layout_lab='clock-in-adc'),
        _lesson('spiral-filter', 'layout',
                'Characterize two generated spirals in openEMS and use their complex impedance in a tuned filter.', 60,
                ['l-spiral', 'a-lc-bode'], ['Layout', 'EM simulation', 'RF filters'], (
            ('reference', 'Characterize the reference spiral', 'Open workspace, select the reference inductor and open EM results → Run openEMS. '
             'Use Verified result and the same 1–3 GHz sweep for both coils. Keep the declared teaching stack. Check this step after the result is attached.'),
            ('candidate', 'Draw and characterize a second spiral', 'Open the candidate layout and use Tune candidate coil. '
             'Try making the winding wider while keeping the turn count. Run the same verified sweep and keep the 2 GHz inductance within 25% of the reference.'),
            ('compare', 'Tune the filter and compare both coils', 'Open workspace to edit CTUNE in the series filter. '
             'Estimate C = 1/(2πf X) from a coil’s 2 GHz reactance X. Use the same capacitor with both coils. '
             'Check this step to calculate both peak insertion losses and 3 dB bandwidths from the saved sweeps.'),
        ), 'Record which coil gives the lower peak loss and which gives the narrower bandwidth. Explain any difference from your prediction.',
                starter='layout-study-spiral-filter', layout_lab='spiral-filter'),
    ]


def difficulty():
    return {STARTER + key: level for key, level in DIFFICULTY.items()}


def teaching():
    authored = {
        'spectrum': (
            'Coherent input tones line up with frequency bins. Each bin accumulates sine and cosine correlations.',
            'A sum of 16 signed 16-bit products needs more bits than one product. The raster displays |I| + |Q| as a relative level.',
            'Try a tone halfway between two measured bins and predict how its energy spreads.',
            'What happens if a new bar value is published before the end of a sample record?',
            'Keep the four bin levels for the single-tone, loud-tone, two-tone and silence cases.',
        ),
        'button': (
            'Hysteresis uses two voltage thresholds. A separate time filter qualifies mechanical contact bounce.',
            'A rise above 160 sets the front end high. It stays high until the voltage falls to 90. Qualify both changes for four samples.',
            'Try a brief excursion below 90 during a hold. Predict how many excursions are needed to clear the stable state.',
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
            'Keep both RC waveforms and the phase sweep of held voltages and ideal codes.',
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
            'single': 'Take sixteen samples with sample_en high on their acceptance edges. Inspect frame_valid and the four logged levels.',
            'overflow': 'Set ACC_WIDTH to 19 bits, apply sources and confirm bin 3 remains dominant for the loud case.',
            'two-tone': 'Keep the repaired accumulator. Check bins 2 and 4, then verify every bin reads zero for a silent record.',
        },
        'button': {
            'hysteresis': 'Set RISE to 160 and FALL to 90. Probe raw_level on both sides of the thresholds.',
            'one-move': 'Set LAST_SAMPLE to 3 so the fourth disagreeing sample changes stable and a rising change emits pressed.',
        },
        'delta-sigma': {
            'feedback': 'Use integrator + extended_signal - feedback. The positive and negative DC cases should produce about 48 and 16 ones.',
            'decimation': 'Use full_count, which includes bit_in, and convert each one to 8 signed output codes with a -128 offset.',
            'spectrum': 'Keep negative feedback, then compare the error power sums from the two equal-width FFT bands in the simulation log.',
        },
        'clock-in-adc': {
            'close': 'Keep the initial spacing for the baseline. Compare the code immediately after the edge with the first and last apertures.',
            'space': 'Increase the centerline separation, leaving the terminals attached. Check that all five extracted codes equal 6.',
        },
        'spiral-filter': {
            'reference': 'Attach a Verified result over 1–3 GHz with at least 51 samples.',
            'candidate': 'Change the width or spacing and run the same verified sweep. Compare L and Q at 2 GHz against the reference.',
            'compare': 'Use the 2 GHz reactance to choose CTUNE. Verify that both response peaks and the 3 dB crossings fit the sweep.',
        },
    }
    key = lesson['instrument_lab']
    tasks = {step['id']: [step['title'], [step['instructions'], 'Compare the results with the target and save the evidence.'],
                          guidance[key][step['id']]]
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
