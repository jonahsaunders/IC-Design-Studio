# Instrument design labs

Open **Student Hub** and search for one of these titles. **Guided** mode gives the steps for working in Studio. **Challenge** mode gives the target so you can choose your approach. If you enter a lesson in practice mode before finishing its prerequisites, you can run its checks and record your own observations.

For the RTL labs, start with **Run lesson**, then open **Results** for the simulation log and waveform. Keep the original reference testbench. Some checks are expected to fail in the starter. Keep one baseline observation before editing, rerun after applying changes, and use **Check this step** to record passing evidence. The VGA preview is optional for those checks.

If you saved a project from the first draft, keep your design sources and update its reference testbench before running the revised checkpoints. [Spectrum bench](../examples/student-hub/design-workshop/vga_spectrum_tb.sv) · [Button bench](../examples/student-hub/design-workshop/vga_button_tb.sv) · [One-bit ADC bench](../examples/student-hub/design-workshop/delta_sigma_tb.sv)

## Build a VGA spectrum analyzer

1. Open **VGA Playground**. The bars correspond to approximately 384, 768, 1,152 and 1,537 Hz from left to right. Use bit **1** to move the lead, bit **0** to add a harmony, and bit **6** to enable audio.
2. Save the named quiet and loud readings from the log. Calculate the maximum magnitude of a 16-product sum with signed 8-bit samples and coefficients bounded by 127. Repair the accumulator in `spectrum_bin` and rerun the same loud case.
3. Compare all four levels for two tones, silence, and a fresh tone followed by reset. Annotate one `frame_valid` pulse with the number of accepted samples.

The preview reuses the chiptune phase and mixer blocks. The analyzer sums sine and cosine correlations over sixteen samples and displays the sum of their magnitudes. Its four coherent bins are suited to finding peaks in these generated tones. The displayed magnitude depends on phase. [Chiptune and oscilloscope workshops](STUDENT_DESIGN_WORKSHOPS.md) · [VGA controls](VGA_PLAYGROUND.md)

## One press, one move

1. Hold input bit **0** for about half a second in the VGA preview, then release. The orange indicator follows the raw detector. The green indicator follows the qualified state. Count rover moves before and after repair.
2. Probe voltage code 120 once on the way up and once on the way down. Set the thresholds for a rising transition at 160 and a falling transition at 90.
3. Require four consecutive disagreeing samples for either transition. Count from the samples seen by the qualifier, which receives the detector output one sample later. The bench reports qualified counts, a noisy tap, a long hold, a noisy release, and a new press.

The front end uses discrete voltage codes, so the bench isolates threshold and timing behavior. For transistor sizing and a swept hysteresis measurement, see [Build a Schmitt-trigger input](STUDENT_HUB.md#lesson-sc-schmitt).

## Build a one-bit ADC

1. Predict the ones counts for inputs of +64 and −64 when the feedback DAC levels are +128 and −128. Trace the integrator and comparator, then compare the predicted counts with the starter and repaired logs.
2. Predict the output for a 32-bit block with only its last bit high. Use the waveform to check the accepted-bit count and the simulation log to compare that output and the two additional signed DC inputs.
3. Read the 64-point FFT of the raw error in the log and compare the powers of bins 1–8 and 24–31 in squared code units. The error is the DAC level minus the input, before the boxcar.

The loop is an ideal clocked voltage model expressed in RTL. It isolates feedback and noise shaping before transistor-level settling, offset, and jitter. [Fixed-point decimation](STUDENT_HUB.md#lesson-ext-decimate) · [SAR dynamic performance](STUDENT_HUB.md#lesson-m-sar-dynamic)

## Who put the clock in my ADC?

1. Calculate the voltage margin from 0.630 V to the next code boundary for an ideal converter with 0.1 V steps. Run the close-layout phase sweep and compare the schematic and extracted `sense` waveforms in **Results**.
2. Use **Check this step** for the five aperture voltages and codes. Studio adds 0.630 V to each sampled `sense` voltage and quantizes the sum. Identify which apertures cross the 0.700 V boundary.
3. Use **Set clock spacing** and repeat the same sweep. Keep the edge-to-edge gap within the extractor’s 5 µm coupling range. A passing repair shows residual extracted coupling, a positive upper-boundary margin, and code 6 across all five apertures.

The extracted result uses the layout lab’s declared RC coefficients and an ideal aperture. [Quiet a noisy neighbor](STUDENT_HUB.md#lesson-l-noise)

## Build a filter around a spiral you drew

1. In each coil cell, select the generated spiral and choose **EM results → Run openEMS** and **Verified result**. Keep the included teaching stack and a shared sweep with at least 51 points across 1–3 GHz. Match the scope, mesh, boundaries, and convergence settings. If those settings need adjustment, rerun both coils. Keep the candidate inductance within 25% of the reference at 2 GHz.
2. Read the reference reactance from the 2 GHz checkpoint and use it to predict **CTUNE**. Open the final step’s schematic and enter the capacitor. The same capacitor and the same two 2 Ω terminations apply to both coils.
3. Choose **Check this step**. The comparison uses each saved complex differential impedance in place of the nominal inductor. Both peaks must fall between 1.5 and 2.5 GHz, and the sweep must contain both points 3 dB below each peak.

The filter calculation uses the solver’s fixture-inclusive differential impedance. The 2 Ω circuit terminations set the filter response. The solver’s 50 Ω reference ports define how it measures the coil. [Spiral layout lesson](STUDENT_HUB.md#lesson-l-spiral) · [openEMS](OPENEMS.md)

## For instructors

Ask for the editable Studio project, the saved run or checkpoint evidence, and a short explanation. Give students a chance to make a prediction before they edit. Use the automatic checks for the requirements in the middle column and assess the explanation separately.

| Lab | Evidence to review | Ask the student to explain |
| --- | --- | --- |
| VGA spectrum analyzer | Before-and-after loud-bin levels at the same stimulus, four levels for the two-tone case, and a waveform marking the sixteenth accepted sample. The reset test starts from a nonzero reading. | How did the student bound the accumulator width, and why can a tone between measured bins light adjacent bars? |
| One press, one move | One trace with both visits to code 120 and another showing the fourth qualifying press and release samples. Check the count after the noisy release and after pressing again. | What does hysteresis contribute, what does debounce contribute, and why does the release produce zero press events? |
| One-bit ADC | Predictions and observed ones counts at +64 and −64, both DC reconstruction errors, and the ratio of the two FFT band powers. | What happens when the loop feedback has the wrong sign, and why does the boxcar have to filter before it decimates? |
| Clock coupling and ADC codes | The same five aperture times before and after repair, both coupling totals, and the worst voltage margin to the upper code boundary. | Why can a benign clock phase hide the bug, and what does the declared coupling range limit about the conclusion? |
| Spiral band-pass filter | Matched run settings, both 2 GHz impedances, predicted and chosen capacitor, both loss and bandwidth pairs, and the saved run identities. | Which coil meets a low-insertion-loss priority, and how would a tighter bandwidth requirement change the choice? |

Award credit for a reproducible measurement, a causal explanation tied to that measurement, and a prediction for the follow-up case. For the two physical labs, keep the model or fixture assumptions with the evidence. A passing checkpoint gives the measured result. The reflection gives the student’s reasoning for review.
