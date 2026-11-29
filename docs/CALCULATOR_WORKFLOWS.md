# Waveform calculator

Open **Analysis → Simulation setup… → Results…**, select a completed run, and choose **Waveform calculator…**. This opens the samples from that specific run even if a newer simulation is on screen. The standalone **Waveform calculator…** command also accepts CSV and VCD data.

## Measure the inverter

1. Run the transient test in the [inverter exercise](ANALOG_WORKSPACE.md#try-the-inverter-load-sweep). Open its waveform calculator.
2. Select `V("vout")` as the input. Search for `fall_time` and choose **Insert in selected row**. Set the expression to `fall_time(V("vout"), 0.18, 1.62, 2)`. **Calculate / plot** shows the duration of the second high-to-low transition between 90% and 10% of the 1.8 V supply.
3. Give the row a distinctive name and choose **Save selected output to testbench**. The next run evaluates the expression on its own samples. Set limits in the analysis's output editor. **Save plot layout** keeps the panel expressions with the fixture cell.
4. Add a waveform panel with `V("vin") - V("vout")`. Saved traces and computed waveforms can share linked zoom when their X coordinates match. One unavailable measurement leaves the other panel results visible.
5. After running load-sweep points, choose **Compare saved runs** for the scalar table. **Sweep families…** lets you put a design variable, temperature, voltage, corner or trial on the horizontal axis, hold the other conditions fixed, and plot a scalar or a group of waveforms. A campaign and test identify each family. Envelope calculations interpolate within the common captured interval.

## Calculator task coverage

The target is the ability to perform a task in Studio. The public IC 25.1 training page identifies the release and simulation workflows. The public ViVA data sheet describes calculator and viewer capabilities across releases. The IC 25.1 ISR3 announcement describes S-parameter plotting and derived quantities. None of these publications gives an exhaustive IC 25.1 calculator signature inventory. The rows below record implemented Studio workflows and specific coverage limits. [IC 25.1 training](https://www.cadence.com/en_US/home/training/all-courses/86253.html) · [ViVA product data sheet](https://www.cadence.com/content/dam/cadence-www/global/en_US/documents/tools/custom-ic-analog-rf-design/virtuoso-visualization-analysis-ds.pdf) · [IC 25.1 ISR3 release](https://community.cadence.com/cadence_blogs_8/b/cic/posts/virtuoso-ic25-1-isr3--now-available)

| Designer task | Studio entry point and supported behavior | Coverage limit |
| --- | --- | --- |
| Build and reuse equations | Search for a function, select a saved signal, type expressions, or use **Stack / history…** for postfix arithmetic. **Save reusable formula…** stores project formulas with up to eight positional inputs. | Studio expression syntax. Existing SKILL, MDL and OCEAN programs need translation. |
| Select electrical data | Voltage, differential voltage, branch current, raw trace, design variable, captured operating point and complex S, Z or Y matrix element. | Inputs must have been saved. Older runs can lack variable or device snapshots. |
| Measure a waveform | Arithmetic, logarithmic and complex operations, comparisons, conditional selection, extrema, sample or time averages, RMS, population statistics, percentile, histogram, interpolation, integral, derivative and line fitting. | Binary operations on two waveforms require common coordinates. Use resampling or a shared clock for differing grids. |
| Measure timing | Directional crossings, delay, slew, rise/fall time, period, frequency, pulse width, duty, overshoot, undershoot and settling. Inspect both crossings of a saved inverter delay. | Edge numbers are one-based. An incomplete transition reports an error. |
| Compute spectra | One-sided amplitude and PSD with rectangular, Hann, Hamming and Blackman windows. Complex two-sided DFT and inverse, convolution and correlation. | Uniform samples for transforms. The complex DFT supports 2–65,536 samples. |
| Characterize converters | THD, SNR, SNDR, SFDR, ENOB, harmonic power, mean noise power per bin, noise density, endpoint DAC INL/DNL, thresholding and multibit voltage/code conversion. | Coherent spectral metrics require whole cycles on a power-of-two record. DAC linearity needs one transfer sample per consecutive code. |
| Inspect an eye or clock | **Charts…** folds real transient data against an ideal period, an external clock, or a constant-period grid fitted to data transitions. Measure ideal-clock opening, symbol means, standard deviations and amplitude. Plot cycle, period or recovered-edge jitter and histogram its distribution. | The recovered clock needs a nominal bit period and identifiable transitions. Statistical BER extrapolation and protocol-specific clock recovery remain open. |
| Analyze AC and RF | Gain, phase, unwrap, low-pass bandwidth, gain-bandwidth product, group delay, loop margins, series R/L/C/Q, return loss, VSWR, stability and two-port power gain. Smith and polar plots display the complex samples. Compression and third-order intercept use input-power sweeps. | RF metrics use captured network or power data. Native SpectreRF periodic steady-state and periodic-noise result evaluation remains open. |
| Inspect mixed-signal behavior | Sample on external edges, convert binary/multibit values to voltages, and load unsigned VCD logic and bus captures. The digital viewer retains four-state inspection. | Numeric VCD calculation accepts a known 1–53 bit signal at a time. Unknown and high-impedance states produce a diagnostic. |
| Visualize relationships | Linked Y versus time/frequency panels, histogram, XY curves, scatter, polar, Smith and eye charts. Chart coordinates export to CSV. Sweep families support axis changes, fixed slices, overlays and min/max/mean envelopes. | General expressions spanning arbitrary nested families and history-to-history family algebra remain open. |
| Automate and exchange results | Batch calculation from JSON, CSV or VCD with per-expression values, units, coordinates and errors. Limits and expressions can run automatically with a saved testbench. | Native PSF/PSF XL and SST2 interchange and execution of vendor scripts remain open. |
| Review large waveform populations | Scalar tables, waveform overlays, interpolation across each selected slice, and envelopes. | Automated waveform clustering as described for IC 25.1 ISR4 remains open. [ISR4 release](https://community.cadence.com/cadence_blogs_8/b/cic/posts/virtuoso-ic25-1-isr4--now-available) |

## Expression examples

| Measurement | Studio expression |
| --- | --- |
| First rising input to the next falling output crossing in the same trigger cycle | `edge_delay(V("vin"), 0.9, 1, V("vout"), 0.9, -1)` |
| RMS over a transient window, including interpolated endpoints | `time_rms(interval(V("vout"), 1e-9, 3e-9))` |
| Small-signal voltage gain expressed in dB | `db20(V("out") / V("in"))` |
| Forward transmission versus frequency | `db20(S(2,1))` |
| Equivalent series resistance of port 1 | `real(Z(1,1))` |
| Operating-point transconductance | `OP("X1/M1", "gm")` using the saved instance name |
| Fundamental-bin converter measurement | `sndr_db(resample(V("out"), 1e-9), 15625000, 5)` for a 1,024-sample record at 1 GHz |
| Absolute voltage error above a limit | `greater(abs(V("out") - V("ref")), 0.01)` |
| Reusable two-input formula | Store `max(abs($1 - $2))`, then select the waveform for each input. |

`mean` and `rms` weight each sample equally. `time_average` and `time_rms` integrate the piecewise-linear transient between saved samples. `phase` and `unwrap` use radians. `phase_deg` and `phase_margin` return degrees. `duty_cycle` returns a fraction. `evm_rms`, `overshoot` and `undershoot` return percentages. Two-port power gains are linear ratios and can be passed to `db10`. `stability_k` returns Rollett's factor. `maximum_gain` computes maximum available gain for an unconditionally stable device or the maximum stable gain estimate in the conditional region. Powers computed from voltage samples have units of V². Divide by the load resistance to express physical power in watts.

`dft` returns normalized complex coefficients on a two-sided, DC-centered frequency axis. Plot `abs(dft(...))` or select **Polar** to inspect the coefficients. `idft` takes the absolute time of the first sample as its second argument. `spectrum` and `psd` zero-pad to the next power of two. For eye statistics, the first input sample is phase zero. Use `interval` to set the origin. `eye_snr` divides the difference between the symbol means by the sum of their population standard deviations.

## Bring your samples

CSV takes one increasing coordinate followed by signal columns. Examples of coordinate headers are `time_ns`, `Time (s)` and `frequency_MHz`. Bare signal names are interpreted as volts. Append a space and a unit in parentheses for other quantities, such as `supply (A)` or `gain (1)`. For a complex trace, provide both `gain.real (1)` and `gain.imag (1)`. Access imported columns with `trace("supply")` or use the signal picker. A magnitude-only export contains insufficient information to reconstruct phase.

For batch processing, repeat `--expression` for each output. Multiple input files can be evaluated together. Exit status 2 indicates a measurement error and preserves successful outputs in the report.

```sh
ICDesignStudio --cli calculate nominal.json corner.json --expression 'pp(V("vout"))' --output swing.json
ICDesignStudio --cli calculate transient.csv --expression 'time_rms(trace("output"))' --output rms.json
ICDesignStudio --cli calculate logic.vcd --vcd-signal tb.data --expression 'max(trace("tb.data"))' --output code.json
```

The fixture, calculator, help text and tests are original Studio implementations. Product names in this guide identify the migration target.
