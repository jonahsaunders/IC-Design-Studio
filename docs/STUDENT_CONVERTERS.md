# Build ADCs and DACs in Student Hub

Open **Student Hub → Learning paths** and choose a converter, or browse the
new lessons in **Mixed Signal**. Each path uses one editable schematic across
three milestones. Choose **Step by Step** for the guided edits or **Do It
Yourself** for the same targets. Both modes grade the current design using
captured ngspice waveforms.

Predict the result, run the starter, and locate the disagreement before
changing a part. Use the named edit button in the lesson guide, then rerun the
experiment and open **Results**. Choose a test case and trace to compare the
student design with the protected cases. Save your work before continuing.
The next milestone shows evidence from the previous checkpoint.

## PWM DAC

Start after **Set bandwidth with an RC pole**.

| Milestone | Build and verify |
| --- | --- |
| Turn PWM duty cycle into a voltage | Set a 20 kHz, 0–1.6 V pulse train to 25% duty. Verify a 0.40 V mean within 10 mV and measure its ripple. |
| Choose a PWM reconstruction filter | Size the capacitor for 25%, 50%, and 75% duty. Keep the average within 10 mV and ripple at or below 65 mV peak to peak in each case. |
| Drive a load with the PWM DAC | Compare 100 kΩ and 10 kΩ loads through the buffer. Preserve both averages within 25 mV and meet the 1.3 ms settling limit after the 25% to 75% step. |

Use **pwm**, **filtered**, and **out** to distinguish duty command, ripple,
and load droop. Settling ends after the last excursion outside 1.2 V ±65 mV.
The result includes the effects of both the RC filter and finite buffer output
resistance.

## Resistor-string DAC

Start after **Nets, ground and loading**.

| Milestone | Build and verify |
| --- | --- |
| Select a resistor-string tap | Follow code 2 through the one-hot selector to the physical tap. With the faulty string, predict about 0.372 V from the actual resistor ratio. |
| Repair the string’s DAC step sizes | Sweep all eight codes and locate the oversized step. Repair R4 and verify monotonicity, ±8 mV level error, and at most 0.06 LSB differential nonlinearity. |
| Buffer a loaded resistor-string DAC | Apply the same 10 kΩ load directly to the tap or after the buffer. Preserve the eight level and step-size targets on the buffered output. |

The 1.6 V reference and eight sections set a 200 mV ideal step. Code 7 is
1.40 V. DNL is measured step size divided by the 200 mV step, minus one.
Use the direct-load case to see how the tap’s Thévenin resistance varies with
code.

## Dual-slope ADC

Start after **Set bandwidth with an RC pole**.

| Milestone | Build and verify |
| --- | --- |
| Integrate a known voltage for a fixed time | Integrate 0.40 V for 20 ms and capture 80 mV on the integrator capacitor within 1 mV. |
| Count reference run-down pulses | Match the reference path to the input path. The gated 10 kHz clock should give 40, 100, and 150 pulses for 0.20, 0.50, and 0.75 V within one count. |
| Reject 50 Hz and 60 Hz interference | Compare the fixed 20 ms baseline with a 100 ms input window. Recover a 0.50 V input within 2 mV at both interference frequencies and record the extra time. |

**phase** marks input integration and reference run-down. **ramp** shows
capacitor voltage. **gated** is the actual clock waveform counted by the
measurement. With equal resistance paths, normalized input voltage is the
run-down pulse count divided by the number of clock periods in the input
window, multiplied by the 1.00 V reference.

## 3-bit flash ADC

Start after **Nets, ground and loading**.

| Milestone | Build and verify |
| --- | --- |
| Set seven flash ADC thresholds | Ramp the input from 0 to 1.6 V. Trim the offset in comparator 4 and recover all seven crossing voltages within 5 mV of ideal. |
| Assemble the flash ADC output word | Inspect the three binary pins and repair the middle-bit weight. Check all eight decoded words and preserve the threshold targets. |
| Recover a bad thermometer bit | Compare clean staircases with a directed comparator-4 dropout. Repair the isolated low bit when both neighbors are high and preserve clean conversions in both directions. |

Inspect **th4** and **cmp4** to distinguish ladder voltage from a comparator
decision. In the stepped test, the dropout is confined to samples in which
comparator 5 should also be high. The repair covers this single internal bubble.
The separate [code-density lab](STUDENT_SIGNAL_LABS.md#circuit-design-challenges)
uses uniformly sampled ramp data to characterize missing and near-missing codes.

## Segmented current-steering DAC

Start after **Scale a current mirror**.

| Milestone | Build and verify |
| --- | --- |
| Set a binary current-steering scale | Set the 10 µA unit current into 1 kΩ. Verify all 64 levels, monotonicity, and at most 0.20 LSB DNL. |
| Build the thermometer-coded upper bank | Repair the fourth 8-unit group in a 3+3 segmented bank. Check both banks against the same 64-level reference. |
| Reduce the midscale carry glitch | Drive 31→32 and 32→31 into the same 1 kΩ and 2 pF loads. Align the fourth group’s gate path. Reduce segmented glitch area by at least 75% and settle within 15 ns to ±5 mV. |

Each modeled branch steers its current to the output or the dump. Compare
**bin_out** and **seg_out**, then compare the original-skew and student-alignment
cases. Glitch area integrates excursions outside the intended 0.31–0.32 V
transition envelope. Both directions are checked because a delayed branch
can produce an undershoot in one direction and an overshoot in the other.

## Model and evidence

These lessons use native ngspice with generic teaching fixtures. They model
the PWM source, follower, ADC timing and logic, and DAC current branches with
ideal or behavioral components. Schematic waveforms include actual resistor
loading, RC dynamics, comparator crossings and the modeled switch delays.
The evidence supports decisions within those circuit models. Device sizing,
clock jitter, metastability, noise, and silicon performance require different
models and tests.

To verify the curriculum, worked solutions, and starter-fault checks from source,
point **ICSTUDIO_TEST_NGSPICE** at a native executable and run
`python -m unittest tests.test_student_converters -v`.
