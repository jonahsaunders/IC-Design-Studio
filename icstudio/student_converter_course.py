"""Teaching material and prerequisite chains for five converter build paths."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Stage:
    key: str
    title: str
    difficulty: str
    question: str
    choices: tuple[str, str, str]
    concept: str
    goal: str
    actions: tuple[str, ...]
    solution: str
    transfer: str
    extension: str
    evidence: str


PATHS = {
    'pwm-dac': (
        'Build a PWM DAC', 'Turn duty cycle into a voltage and meet a loaded step-response budget.', 'a-bandwidth', (
            Stage(
                'duty', 'Turn PWM duty cycle into a voltage', 'Easy',
                'A 0–1.6 V pulse is high for one quarter of the period. What DC level should an unloaded filter produce?',
                ('0.40 V', '0.80 V', '1.20 V'),
                'The ideal average is duty × high level plus (1 − duty) × low level. A linear RC filter preserves that DC component.',
                'Set the PWM command for an average of 0.40 V within 10 mV. Save the waveform and the measured ripple.',
                ('Open the schematic and trace VPWM → RFILT → CFILT. Identify pwm before the filter and filtered after it.',
                 'Run the starter at 40% duty. In Results, compare a 50 µs input period with the filtered waveform.',
                 'Choose Set the duty command. Apply your prediction and rerun. Read Steady output and Ripple.'),
                'Set VPWM duty to 0.25. The original 40% command averages about 0.64 V. The repaired command averages 0.40 V.',
                'Keep the 25% command in the shared schematic.',
                'In practice, try 75% duty and compare the mean with 1.20 V using the same filter.',
                'Record one measured mean and ripple. Explain how a voltage can have the correct mean and still vary within each period.'),
            Stage(
                'ripple', 'Choose a PWM reconstruction filter', 'Medium',
                'With the PWM period fixed, what changes when you increase CFILT?',
                ('Ripple drops and command changes take longer to settle.',
                 'Ripple and settling time both drop.', 'DC gain doubles while ripple stays constant.'),
                'The cutoff of a first-order RC filter is 1/(2πRC). Its time constant governs both PWM ripple and recovery after a command change.',
                'Keep the three means within 10 mV of 0.40, 0.80, and 1.20 V. Limit ripple to 65 mV peak to peak in every case.',
                ('Use the earlier 25% measurement as the baseline. Keep RFILT at 10 kΩ.',
                 'Run the three duty cases. Compare the midpoint and quarter-scale ripple at steady state.',
                 'Choose Size the filter capacitor, apply a candidate, and rerun all three duty cases.'),
                'Try 33 nF. With R = 10 kΩ the time constant is 330 µs. At 50% duty, ripple is about 61 mV peak to peak.',
                'Carry the measured worst ripple and your chosen capacitor into the loaded step.',
                'Try a much larger capacitor in practice. Predict the number of PWM periods a step will need to settle.',
                'Record the limiting duty, measured ripple, and chosen time constant. Explain which other requirement a larger capacitor could violate.'),
            Stage(
                'load-step', 'Drive a load with the PWM DAC', 'Medium',
                'The buffer has 5 kΩ output resistance and drives 10 kΩ. How much of its open-circuit level reaches the load?',
                ('Two thirds', 'One third', 'The entire level'),
                'The output resistance and load form a divider. A buffered reconstruction filter still needs a low enough output resistance.',
                'For a 25% to 75% step, meet both level targets within 25 mV, ≤65 mV peak-to-peak ripple, and settling to 1.2 V ±65 mV within 1.3 ms.',
                ('Run both loads. Compare filtered and out for 100 kΩ and 10 kΩ. Identify which node carries the load error.',
                 'Use Set the buffer output resistance to reduce that error while keeping the previous filter.',
                 'Rerun and examine the last excursion outside the tolerance band after the 2 ms command step.'),
                'With 33 nF and ROUT = 100 Ω, the 10 kΩ load takes about 99% of the open-circuit voltage. The filter also settles inside the allotted window.',
                'Use the earlier ripple reading to decide whether a missed target comes from the filter or the load divider.',
                'Estimate the smallest load your chosen output resistance could drive within a 25 mV error at 1.20 V.',
                'Keep the worst loaded mean, ripple, and settling time. Explain which measurement rules out a filter-only repair.'),
        ),
    ),
    'string-dac': (
        'Build a resistor-string DAC', 'Decode a tap, repair static linearity, and isolate the string from its load.', 'f-connect', (
            Stage(
                'tap', 'Select a resistor-string tap', 'Easy',
                'The selected tap has 20 kΩ below it and 86 kΩ total across 1.6 V. What does a high-impedance probe read?',
                ('About 0.372 V', 'About 0.800 V', 'About 1.228 V'),
                'The selected tap is a divider. Its unloaded voltage is VREF × Rbelow/Rtotal. One switch closes for each input code.',
                'Select code 2 and measure tap. Find the selected switch and predict its voltage using the actual resistor values.',
                ('Trace the eight equal-intent sections R1–R8. Identify R4, whose starter value is 16 kΩ.',
                 'Choose Select a code and enter 2. Trace BSEL2 and STAP2 to the tap node.',
                 'Run the experiment. Look at tap and sel2 to confirm the physical switch and divider reading.'),
                'Set VCODE to 2. R1 + R2 = 20 kΩ and the full string is 86 kΩ, so the starter gives about 0.372 V before the small loading error.',
                'Keep the tap voltage as a clue for finding the unequal resistor in the next lesson.',
                'Predict code 5 with the same faulty string. Explain why its error need not have the same sign as code 2.',
                'Record the selected tap, Rbelow, Rtotal, and measured voltage. State your loading assumption.'),
            Stage(
                'linearity', 'Repair the string’s DAC step sizes', 'Medium',
                'One string section is larger than all others. Which measured step will reveal it directly?',
                ('The step across that resistor', 'Every step is enlarged equally', 'Only the lowest code changes'),
                'Every section carries the same current when unloaded. Each code step is proportional to its own resistor; one large section also changes the current for the rest.',
                'Make all eight unloaded levels rise in order, lie within 8 mV of ideal, and have ≤0.06 LSB differential nonlinearity.',
                ('Run the fixed code 0–7 scan. Locate the gap between adjacent output levels in Results.',
                 'Identify the section that spans the large step and choose Repair the string segment.',
                 'Rerun all eight codes. Compare the greatest level error and the worst step-size error.'),
                'Set R4 to 10 kΩ. The ideal step is 1.6 V / 8 = 200 mV and code 7 is 1.40 V.',
                'Use the prior tap reading to separate a wrong divider ratio from a selector problem.',
                'In practice, keep all resistors in ratio but double their values. Predict how a finite buffer input resistance changes the result.',
                'Record the suspect code transition, the largest step-size error before the fix, and the repaired error.'),
            Stage(
                'loading', 'Buffer a loaded resistor-string DAC', 'Medium',
                'Why is a 10 kΩ load attached directly to a center tap particularly disruptive?',
                ('It is comparable to the tap’s Thévenin resistance.',
                 'It changes VREF into a current source.', 'The switches stop receiving a digital code.'),
                'A string tap has source resistance Rbelow in parallel with Rabove. A buffer presents high input resistance to the tap and low output resistance to the load.',
                'Keep every buffered code within 8 mV of ideal into 10 kΩ while measuring the error when that same load connects directly to the string.',
                ('Run the buffered-load and direct-load cases using your repaired string. Compare identical codes.',
                 'Choose Set the buffer output resistance. Use the code-7 voltage and the 10 kΩ load to budget the output divider.',
                 'Rerun and verify monotonicity and step sizes across every loaded code.'),
                'Try ROUT = 10 Ω. The load divider then loses about 0.1% at the buffer output. The direct center tap has about 20 kΩ source resistance.',
                'Compare both loaded sweeps with your earlier unloaded code levels at the same reference.',
                'Try a 1 kΩ load in practice. Calculate how small ROUT would have to be to preserve the output target.',
                'Keep unloaded, direct-load, and buffered readings at the same middle code. Explain what the follower changed in the load path.'),
        ),
    ),
    'dual-slope-adc': (
        'Build a dual-slope ADC', 'Build a voltmeter that digitizes a return-to-zero time and rejects line interference.', 'a-bandwidth', (
            Stage(
                'integrate', 'Integrate a known voltage for a fixed time', 'Medium',
                'An integrator has R = 1 MΩ and C = 100 nF. What ramp height does 0.40 V produce in 20 ms?',
                ('80 mV', '8 mV', '400 mV'),
                'Constant input current charges the integrator capacitor. The ramp height equals VIN × T/(RC) in the teaching circuit.',
                'Set a 20 ms input integration window and measure an 80 mV ramp height within 1 mV at the phase change.',
                ('Open the schematic. Identify BPHASE, BINT, and CINT. Track phase and ramp together.',
                 'Run the 15 ms starter, then choose Set the integration window and apply a 20 ms window.',
                 'Rerun and find the ramp height when phase changes from input integration to reference run-down.'),
                'Enter 20m. The time constant is 0.1 s, so the ramp reaches 0.4 × 0.020 / 0.1 = 0.080 V.',
                'Carry the measured integration window and ramp height into the clock-count measurement.',
                'Predict the ramp height for 0.20 V and the same integration time, then verify it in practice.',
                'Record the two phase nodes or traces you used and explain why you measured at the phase boundary.'),
            Stage(
                'count', 'Count reference run-down pulses', 'Medium',
                'With equal input and reference resistances, a 1.00 V reference, and a 20 ms integration of 0.50 V, how long is run-down?',
                ('10 ms', '20 ms', '40 ms'),
                'The run-down reverses the integrator slope until the capacitor returns to zero. Matching the two resistance paths makes elapsed run-down divided by integration time equal VIN/VREF.',
                'At 0.20, 0.50, and 0.75 V, capture 40, 100, and 150 gated 10 kHz pulses respectively within one count.',
                ('Run the three inputs with the starter reference resistance. Compare phase, ramp, and gated in Results.',
                 'Choose Balance the reference path. Relate the 1.00 V reference current to the earlier 1 MΩ input path.',
                 'Rerun and compare all three counts against the predicted run-down times.'),
                'Set rref to 1meg. For 0.50 V, the return takes 10 ms and a 10 kHz clock contributes 100 pulses.',
                'Use the saved integration window to convert counts back to volts.',
                'Predict what happens to the normalized voltage and to the raw count if both integration and run-down timing are observed with twice the clock rate.',
                'Keep all three clock counts. Explain why reporting only one conversion would be a weak test of the reference slope.'),
            Stage(
                'reject', 'Reject 50 Hz and 60 Hz interference', 'Hard',
                'Which common integration time contains whole periods of both 50 Hz and 60 Hz?',
                ('100 ms', '20 ms', '16.67 ms'),
                'Integrating a sinusoid over complete periods cancels its positive and negative contributions. A longer window also delays each conversion.',
                'Recover 0.50 V within 2 mV with both 50 Hz and 60 Hz ripple. Compare your result against the fixed 20 ms, 60 Hz case.',
                ('Run the interference cases at the prior window and inspect how the end of integration moves.',
                 'Choose Set the integration window and enter a window containing five 50 Hz and six 60 Hz cycles.',
                 'Rerun. Compare inferred voltage and return-to-zero time at both frequencies.'),
                'Enter 100m. The ripple averages to zero in both cases, while the 20 ms window spans 1.2 cycles at 60 Hz. The longer window costs conversion time.',
                'Compare normalized voltage with the previous DC run so a larger count is interpreted using its new time base.',
                'Predict the residual when interference drifts from 60 Hz to 59 Hz. Consider how starting phase affects that residual.',
                'Record the short-window error, both long-window estimates, and the measured conversion time. Explain the tradeoff.'),
        ),
    ),
    'flash-adc': (
        'Build a 3-bit flash ADC', 'Assemble the thresholds, verify the three-bit word, and repair a thermometer-code bubble.', 'f-connect', (
            Stage(
                'thresholds', 'Set seven flash ADC thresholds', 'Medium',
                'An ideal 3-bit flash ADC spans 0–1.60 V. Where should comparator 4 switch?',
                ('0.80 V', '0.40 V', '1.00 V'),
                'A flash converter uses seven parallel comparators for eight bins. The ladder chooses the thresholds and comparator offset moves an actual crossing.',
                'Place all seven measured crossings within 5 mV of the ideal 200 mV spacing. Identify which crossing has an independent offset.',
                ('Trace the reference string and seven comparator inputs. Predict the fourth reference tap.',
                 'Run the input ramp and inspect Thresholds and cmp4. Compare its actual crossing with th4.',
                 'Choose Trim comparator 4 and apply a correction. Rerun the full ramp.'),
                'Set BC4 trim to 0 V. The starter adds 45 mV and moves only the fourth crossing to 0.845 V.',
                'Keep the seven crossing voltages for checking the encoder over the centers of the same bins.',
                'Predict how a positive comparator offset changes the widths of the bins immediately below and above that comparator.',
                'Record the fourth crossing before and after trim. State which adjacent bin became wider and which became narrower.'),
            Stage(
                'encode', 'Assemble the flash ADC output word', 'Medium',
                'The comparators count five asserted thresholds. What should b2 b1 b0 show?',
                ('101', '110', '111'),
                'The comparator bank produces a thermometer pattern after settling. Three binary output bits represent how many thresholds the input has crossed.',
                'Get codes 0 through 7 in order at the eight bin centers while retaining all seven threshold targets.',
                ('Run the ramp and inspect Words by bin center and Bits b2 b1 b0. Compare the word with the individual bits.',
                 'Choose Set the middle-bit weight. Repair the packed readout so it agrees with the three bits.',
                 'Verify all eight codes after the change and identify which codes were wrong in the original packing.'),
                'Set BWORD middle_weight to 2. The three pins represent weights 4, 2, and 1. Code 5 gets its value from 4 + 1.',
                'Use the trimmed thresholds from the previous lesson to confirm that the code fault comes from packing.',
                'Predict the error pattern if b2 and b0 are swapped. Use words 001 and 100 as directed tests.',
                'Save the eight-code table and one waveform showing the individual pins and packed output.'),
            Stage(
                'bubble', 'Recover a bad thermometer bit', 'Hard',
                'Both neighbors of comparator 4 are high, but comparator 4 is low. Which repair matches the intended thermometer pattern?',
                ('Restore the isolated low bit to high.', 'Clear all seven bits.', 'Invert the three output pins.'),
                'An isolated low inside a run of high comparisons is a bubble. A local neighbor check can restore that specific failure without moving a valid transition.',
                'Preserve every clean ascending and descending code and recover the codes with comparator 4 held low inside the high run.',
                ('Run the clean and injected staircases. Inspect cmp3, cmp4, and cmp5 at the failed words.',
                 'Choose Enable the bubble repair. Examine why it requires both neighbors to be high.',
                 'Rerun and verify the repaired score against both the clean and frozen uncorrected cases.'),
                'Set BENC repair to 1. The encoder adds the missing comparator only when cmp3 and cmp5 are high and cmp4 is low.',
                'Use your prior eight clean codes as the reference for a corrected conversion.',
                'Predict whether this single-neighbor rule can repair two adjacent missing comparisons. Sketch a pattern that tests its limit.',
                'Keep an input value with clean, erroneous, and corrected words. Explain how you verified that lower clean codes still pass.'),
        ),
    ),
    'current-steering-dac': (
        'Build a segmented current-steering DAC', 'Match the DC transfer of a binary DAC and improve the midscale transient.', 'a-bias', (
            Stage(
                'binary', 'Set a binary current-steering scale', 'Medium',
                'What unit current gives a 10 mV voltage step into a 1 kΩ load?',
                ('10 µA', '1 µA', '100 µA'),
                'Each branch steers a weighted current to the output or dump. The load turns the selected sum into a voltage.',
                'Make the binary bank meet a 10 mV LSB. Verify all 64 output levels within 2 mV and ≤0.20 LSB step error.',
                ('Identify BUNIT, the binary weights 1–32, the dump node, and the 1 kΩ load.',
                 'Run the code scan. Use the slope and full-scale output to distinguish a scale error from one bad weight.',
                 'Choose Set the unit current and rerun all 64 points.'),
                'Set iu to 10u. The ideal level is code × 10 mV, so code 63 is 0.63 V.',
                'Keep the binary bank as the DC reference for building the segmented bank.',
                'Predict the output span with a 500 Ω load at the same current. Identify one limitation of using ideal current sources.',
                'Record the measured code-63 voltage, smallest step, and current setting. State the load used.'),
            Stage(
                'segment', 'Build the thermometer-coded upper bank', 'Hard',
                'With three binary low bits, how many unit currents should each upper unary group contribute?',
                ('Eight', 'Seven', 'Thirty-two'),
                'The low bank produces 0–7 units. One 8-unit group is selected for each upper-code increment, preserving a 1-unit step at each carry.',
                'Match both banks to the same 64 ideal levels within 2 mV, with monotonic steps and ≤0.20 LSB step-size error.',
                ('Run the same scan for both banks. Inspect which segment of the trace first departs from the binary reference.',
                 'Use the seven-group decoder to identify the fourth unary element at the 31→32 carry.',
                 'Choose Set the fourth unary weight. Rerun both banks and check the neighboring codes as well as full scale.'),
                'Set the fourth unary weight to 8. With the incorrect weight of 7, the 31→32 carry repeats a level and the upper codes stay one unit low.',
                'Use the prior binary code table to confirm any error belongs to the segmentation rather than the reference.',
                'Predict what happens at the 55→56 carry if group seven contributes nine units instead of eight.',
                'Keep the 30–33 output levels and the full-scale result. Explain why a full-scale check alone gives weak localization.'),
            Stage(
                'glitch', 'Reduce the midscale carry glitch', 'Hard',
                'At 31→32, why does a delayed binary MSB cause a large excursion?',
                ('The five lower current branches can switch off before the MSB switches on.',
                 'The nominal difference between codes is 32 LSB.', 'The load changes from 1 kΩ to 2 kΩ during the edge.'),
                'Binary major carries can switch many weights at once. Segmentation reduces the switched upper weight, and matching gate delays further reduces the transient error.',
                'At both midscale carry directions, reduce the segmented glitch area by at least 75% and settle to ±5 mV within 15 ns.',
                ('Run the captured binary and segmented carry experiment. Compare bin_out and seg_out at the same load.',
                 'Choose Align the fourth unary gate. Match RGSEG4 to the other 1 pF gate RC paths.',
                 'Rerun and compare the original-skew and student-alignment cases. Verify final levels and both edge directions.'),
                'Set RGSEG4 to 1k. The original 20 kΩ RC delays the fourth unary branch relative to the low bank. Equal RC delays align the opposing changes.',
                'Use the previous static results as the 0.31–0.32 V envelope for this transient measurement.',
                'Predict how a heavier capacitive load would change the peak, area, and settling time. Compare which metric is most sensitive.',
                'Keep both directions’ glitch areas and settling times. State how the measurement excludes the intended 10 mV transition.'),
        ),
    ),
}


def lesson_id(lab, stage):
    return f'm-converter-{lab}-{stage.key}'


def course():
    lessons = []
    for lab, (topic, _, first, stages) in PATHS.items():
        prerequisite = first
        for stage in stages:
            key = lesson_id(lab, stage)
            lessons.append(dict(
                id=key, lab=lab, converter_route=lab, title=stage.title, path='mixed', topic=topic,
                requires=[prerequisite], minutes={'Easy': 15, 'Medium': 25, 'Hard': 35}[stage.difficulty],
                summary=stage.goal, skills=[topic, 'Transient measurement', 'Converter verification'],
                goal=stage.goal,
                quiz=dict(instructions=stage.question, options=list(stage.choices), answer=0, explanation=stage.concept),
                tasks=[dict(id=stage.key, title=stage.title, instructions=stage.goal)],
                reflection=stage.evidence,
                teaching=dict(concept=stage.concept, worked_example=stage.solution,
                              try_next=stage.extension, interview=stage.question, artifact=stage.evidence),
            ))
            prerequisite = key
    return lessons


def difficulty():
    return {lesson_id(lab, stage): stage.difficulty for lab, (_, _, _, stages) in PATHS.items() for stage in stages}


def stage_for(lesson):
    return next(stage for stage in PATHS[lesson['converter_route']][3]
                if lesson_id(lesson['converter_route'], stage) == lesson['id'])


def hints(lesson):
    stage = stage_for(lesson)
    return {'predict': [
        ('Which principle applies?', stage.concept),
        ('Where should I look in Studio?', stage.actions[0]),
        ('Which reading should I keep?', stage.evidence),
        ('How can I check my prediction?', stage.actions[-1]),
    ]}


def practice(lesson):
    stage = stage_for(lesson)
    return dict(tasks={stage.key: [stage.goal, list(stage.actions), stage.solution]}, questions={})


def review():
    return {lesson_id(lab, stage): {'exercise': stage.extension, 'evidence': stage.evidence}
            for lab, (_, _, _, stages) in PATHS.items() for stage in stages}
