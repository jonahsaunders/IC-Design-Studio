# Instrument design labs

Open **Student Hub** and search for one of these titles. Use **Run lesson** for the RTL or RC checks, and keep the reference testbenches unchanged. The lesson guide records measurements and offers hints, solutions, and a reflection.

## Build a VGA spectrum analyzer

1. Open **VGA Playground**. The lead tone lights one of four bars. Use input bit **1** to move it, bit **0** to add a harmony, and bit **6** to enable audio.
2. Run the quiet and loud cases in the original bench. Repair the accumulator width in `spectrum_bin`.
3. Check the two-tone and silence records. Preserve the four levels and the frame-valid timing.

The preview reuses the chiptune phase and mixer blocks. The analyzer sums sine and cosine correlations over sixteen samples and displays the sum of their magnitudes. Its four coherent bins are suited to finding peaks in these generated tones. The displayed magnitude depends on phase. [Chiptune and oscilloscope workshops](STUDENT_DESIGN_WORKSHOPS.md) · [VGA controls](VGA_PLAYGROUND.md)

## One press, one move

1. Hold then release input bit **0** in the VGA preview. The orange indicator follows the raw detector; the green indicator follows the qualified state.
2. Set two thresholds in the sampled Schmitt-trigger model. Check that a voltage code between them preserves the previous state.
3. Require four consecutive disagreeing samples for either transition. The reference bench checks a noisy tap, a long hold, a noisy release, and a second press.

The front end uses discrete voltage codes, so the bench isolates threshold and timing behavior. For transistor sizing and a swept hysteresis measurement, see [Build a Schmitt-trigger input](STUDENT_HUB.md#lesson-sc-schmitt).

## Build a one-bit ADC

1. Trace the clocked teaching model from the integrator to the sign comparator and back through the one-bit DAC. Restore negative feedback and inspect the two DC pulse densities.
2. Include the last bit in each 32-sample boxcar. Recover the two additional signed DC inputs to within eight codes.
3. Read the saved 64-point quantization-error FFT in the simulation log. Compare the equal-width groups at bins 1–8 and 24–31.

The loop is an ideal clocked voltage model expressed in RTL. It isolates feedback and noise shaping before transistor-level settling, offset, and jitter. [Fixed-point decimation](STUDENT_HUB.md#lesson-ext-decimate) · [SAR dynamic performance](STUDENT_HUB.md#lesson-m-sar-dynamic)

## Who put the clock in my ADC?

1. Open the close-route layout and run the phase sweep. Inspect the schematic and extracted victim waveforms in **Results**.
2. The grader adds a 0.630 V input bias and quantizes the victim voltage at five fixed apertures using an ideal 4-bit converter with 0.1 V per code. Identify which apertures pick up the clock edge.
3. Move the entire clock route with **Set clock spacing**. Repeat the same sweep and preserve code 6 at all five apertures.

The extracted result uses the layout lab’s declared RC coefficients and an ideal aperture. [Quiet a noisy neighbor](STUDENT_HUB.md#lesson-l-noise)

## Build a filter around a spiral you drew

1. In each coil cell, select its generated spiral and run **EM results → Run openEMS** with **Verified result**, the included synthetic stack, and a 1–3 GHz sweep. Match the frequency grid and simulation scope. Keep the candidate inductance within 25% of the reference at 2 GHz.
2. Predict the required capacitor from the reference reactance at 2 GHz. Open the final step’s schematic and edit **CTUNE**. The two 2 Ω port resistors stay fixed.
3. Choose **Check this step**. The comparison uses each saved complex differential impedance in place of the schematic’s nominal inductor. It reports peak insertion loss and interpolates the bandwidth 3 dB below each peak.

The crossover calculation uses the solver’s fixture-inclusive impedance. Keep the solver settings, coil geometry and both run identities with your comparison. [Spiral layout lesson](STUDENT_HUB.md#lesson-l-spiral) · [openEMS](OPENEMS.md)
