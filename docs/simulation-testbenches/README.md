# Creating simulation testbenches in IC Design Studio

If you use Virtuoso ADE, start in Studio at **Analysis → Simulation setup…**. A **fixture** wires power, stimulus, and a load to your device under test (DUT). Each **saved analysis** defines what to simulate, which signals to keep, and what counts as a pass. Several analyses can share a fixture. A new fixture is useful when the measurement needs different wiring.

| What you want to do | Worked example |
| --- | --- |
| Create a bench from a cell and see a pass turn into a failure | [DC divider](#build-a-dc-divider-testbench) |
| Measure an edge delay, sweep a load, and compare with Spectre | [CMOS inverter](#measure-inverter-delay-and-sweep-the-load) |
| Check gain, noise, startup, and post-layout performance across corners | [SKY130 op-amp](#verify-a-sky130-op-amp-across-27-conditions) |
| Model component variation and interpret the pass fraction | [Monte Carlo resistor study](#run-a-monte-carlo-resistor-study) |

These steps use the `experimental` branch. Configure ngspice under **Tools → Engine diagnostics and paths**. The divider and inverter use generic devices. The op-amp uses the bundled SKY130A models. Post-layout simulation also needs the matching physical process files, Magic, and Netgen. [Engine setup](../../SIMULATION_SETUP.md)

![The Studio fixture editor shows an RC circuit with the Analysis, Stimulus & Load, and Probes & Limits tabs.](../screenshots/ai-fixture-editor.png)

*The fixture editor previews the circuit on the left. This RC example shows the transient duration and time step. The divider below uses Operating Point.*

## Build a DC divider testbench

The [reusable divider project](../../examples/reusable-divider.icproj) has a `divider` cell with three ports. Its upper resistor is 20 kΩ and its lower resistor is 10 kΩ. Start with an unloaded output, then attach a load to see why a working circuit can fail a voltage requirement.

1. Open the project and select **divider** in the cell selector. Choose **Analysis → Simulation setup… → Create testbench from cell…**. Name it `tb_divider_dc` and choose **Operating Point**.
2. In **Stimulus & Load**, set `in` to **dc** at **1.8 V**, `vss` to **ground**, and `out` to **observe**.
3. In **Probes & Limits**, check `out`. Choose **Add Measurement**, name it `output_voltage`, select `out`, and enter `0.59` and `0.61` as the minimum and maximum in volts. These are practice limits for this bench.
4. Choose **Update Preview → Use Fixture**. In **Analyses**, enable the operating-point test and choose **Netlist and Run** (**F5** inside setup). Open **Results…** and read `output_voltage`. Expect **0.600 V**, since `1.8 × 10 / (20 + 10) = 0.600`.
5. From the same DUT, create `tb_divider_loaded`. Keep the input, ground, probe, and limits. Change the `out` connection to **resistor** and enter `10k`. Run it. The load and lower resistor are now in parallel, giving 5 kΩ to ground. Expect **0.360 V** and a failed lower limit. Save the project to keep both setups.

![Two fixture schematics. The unloaded 20 kΩ and 10 kΩ divider gives 0.600 V. Adding 10 kΩ from out to ground lowers it to 0.360 V.](images/divider-load.svg)

*The only change between these two benches is the connection at `out`. Keeping the same voltage limits makes the effect of the load visible in Results.*

If you already drew a schematic with one DUT instance and its sources and loads, open it and choose **Use this schematic as fixture…**. Use **Add analysis…** to reuse that wiring for another analysis.

## Measure inverter delay and sweep the load

Open the [inverter delay project](../../examples/inverter_delay.icproj). In **Simulation setup…**, select `tb_inverter` and run the enabled `inverter_transient` analysis. The fixture has a 1.8 V supply, a 0–1.8 V input pulse with a 4 ns period, and a 20 fF capacitor on `vout`. It runs for 16 ns at 27 °C.

1. Open **Results…**, select **tPLH**, and choose **Inspect waveform**. Find the second falling input crossing of 0.9 V and the following rising output crossing of 0.9 V. Subtract the trigger time from the target time.
2. Select **tPHL** and repeat for a rising input and falling output. The ngspice 46 reference measured **17.686 ps tPLH** and **17.643 ps tPHL** with the supplied generic MOS models. To define these on your own bench, save both probes and choose **Edit analysis… → Measurements → Add inverter delays…**.

![Timing diagrams for tPLH and tPHL. Blue input and green output cross the 0.9 V threshold in opposite directions. The arrows span the two crossings.](images/inverter-delay.svg)

*These sketches identify the trigger and target edges. Read the actual interval from the two markers on the simulated waveform.*

3. Open **Analysis → Analog design workspace → Results matrix**. Select **Inverter load sweep → Run preview…**. The plan varies `CL` over **10, 20, and 40 fF**. Select the 40 fF row, inspect **View netlist**, and choose **Run selected**.
4. Refresh the fixture results. Choose the nominal 20 fF run as the overlay reference, select the 40 fF run, and choose **Overlay with reference**. Compare each delay at the two loads. For your own fixture, use **Design variables → Bind fixture load to variable…** and **Create PVT / sweep plan…**. [Inverter walkthrough](../ANALOG_WORKSPACE.md#try-the-inverter-load-sweep)

**Compare with Spectre.** Match the device models, stimulus, load, temperature, measurement window, and thresholds. Export the Spectre samples as a CSV with header `time_s,vin,vout`, time in seconds, and voltages in volts. In the Studio delay inspector choose **Compare reference CSV…**. Studio applies the same crossing rule to both traces and reports the signed delay difference. [Reference comparison procedure](../ANALOG_WORKSPACE.md#try-the-inverter-load-sweep)

## Verify a SKY130 op-amp across 27 conditions

Open the [two-stage op-amp project](../../examples/sky130_two_stage_opamp.icproj), select `two_stage_opamp`, and open **Simulation setup…**. Use the fixture selector to switch between four benches. They share a 5 µA external bias reference and a 1 pF output load. Each fixture supplies the connections and stimulus its measurement needs.

| Saved test | What it checks | Saved requirement |
| --- | --- | --- |
| `opamp_op` | Output bias and static supply power | 0.85–0.95 V at the output and ≤180 µW |
| `opamp_ac` | Loop gain with DC feedback preserved, unity crossing, and phase margin | ≥40 dB gain at 1 Hz and ≥45° phase margin |
| `opamp_noise` | Integrated input- and output-referred noise from 10 Hz to 10 MHz | Each ≤200 µV RMS |
| `opamp_startup` | Settling inside 0.85–0.95 V after a 20 µs supply ramp | Settling time ≤100 µs |

**Set up the loop measurement.** Open the AC fixture's **Diagnostics** tab. The saved return net is `out`, the injection net is `inp`, and the convention is `T = return / injection`. A missing unity crossing fails the margin measurement. [AC fixture and feedback wiring](../ANALOG_REFERENCE_WORKFLOW.md#keep-the-electrical-checks-with-the-fixture)

![Op-amp AC Diagnostics showing the loop return-ratio convention and the out and inp nets.](../validation/dev25/images/opamp_ac-diagnostics.png)

**Set up startup separately.** In `opamp_startup`, **Diagnostics** identifies the supply to ramp, the output to watch, its initial voltage, and the settling band. Check that the output *stays* inside the band after entering it. A trace that crosses 0.85 V and then overshoots 0.95 V still needs time to settle.

![Startup Diagnostics showing the 20 µs VDD ramp, an initial output of 0 V, and a settled range of 0.85 to 0.95 V.](../validation/dev25/images/opamp_startup-diagnostics.png)

**Run the corners.** Open **Analysis → Analog design workspace → Results matrix** and choose **Two-stage op-amp PVT requirements**. The plan combines three process corners (nominal, slow, fast), three supplies (1.62, 1.80, 1.98 V), and three temperatures (0, 27, 85 °C). Run it, then double-click a result to inspect the saved waveform and measurement for that condition.

**Repeat after layout.** Link the matching full SKY130A process and configure Magic and Netgen. With the DUT selected, choose **Layout → Generate → Generate two-stage op-amp layout…**. In **Analog design workspace → Verification runs**, select the saved testbench, choose **Process distributed RC** under **Edit fixture / extraction… → Physical extraction**, and run the physical flow. Compare the schematic and extracted results against the same requirements. [Physical setup and extraction method](../ANALOG_REFERENCE_WORKFLOW.md)

![Extracted phase margin for all 27 conditions of the initial layout. The lowest value is 55.763° at the fast corner, 1.98 V, and 85 °C.](images/opamp-phase-margin.svg)

*Read across a row to change supply voltage and down a column to change temperature. In the archived initial layout, the worst case still clears the 45° minimum by 10.763°. The figure uses the extracted measurements rounded to three decimals. [Recorded schematic and extracted measurements](../validation/dev25/two-stage-opamp.json)*

## Run a Monte Carlo resistor study

This example uses **two equal 10 kΩ resistors**. The quantity of interest is the divider ratio, `final(V("out")) / final(V("vdd"))`, with limits **0.48–0.52** around its nominal value of 0.50. The screenshots come from the repository's correlated-divider campaign. [Reproduce the campaign](../CAMPAIGN_WORKER_ACCEPTANCE.md#real-local-workload)

1. In **Verification test plans → Edit plan → Statistical verification…**, select **Correlated component tolerances**. For the reference setup use 128 trials, seed `20260920`, and a relative normal sigma of `0.06` for each resistor. Put both resistors in the same shared factor, with loadings `0.7` and `0.4`.

![Statistical setup for 128 trials with the resistor values, 6% relative sigma, repeatable seed, and shared-factor loadings.](../validation/dev25/images/statistical-editor.png)

2. Choose **Create resumable campaign…** and run it. Each trial keeps its sampled resistor values across three temperatures and three supplies. This produces **1,152 operating-point cases** for **128 distinct resistor pairs**.
3. Open **Statistical results…** and read **All tests and PVT conditions**. In the reference run, 99 resistor pairs passed all nine conditions and 29 failed at least one. The joint pass fraction was **77.34%**. Use a validated PDK mismatch model when you need process-specific predictions. [Sampling options](../ANALOG_REFERENCE_WORKFLOW.md#run-repeatable-statistical-campaigns)

![Statistical results showing 99 passing, 29 failing, and zero unresolved trials, with a joint pass fraction of 77.34%.](../validation/dev25/images/statistical-results.png)

## Find a familiar Cadence testbench task

| Task in Virtuoso ADE or ViVA | Where to do it in Studio |
| --- | --- |
| Pick a schematic output and set a limit | In **Select outputs on schematic…**, pick one wire for voltage, two for differential voltage, or a voltage-source terminal for branch current. A limit on `final(V("vout"))` checks the final value. A limit on `V("vout")` checks every saved sample. [Output setup](../ANALOG_WORKSPACE.md#run-a-fixture-from-its-schematic) |
| Save a waveform calculator measurement | In a completed inverter run, open **Waveform calculator…** and evaluate `fall_time(V("vout"), 0.18, 1.62, 2)` for the second 90%-to-10% fall. Choose **Save output to testbench** to reuse it. [Calculator walkthrough](../CALCULATOR_WORKFLOWS.md#measure-the-inverter) |
| Run several tests and review failed corners | Use **Results matrix** to open the individual test and condition, or use **Verification runs** to compare the schematic and extracted results. [Analog workspace](../ANALOG_WORKSPACE.md#setup-and-pvt-results) |
| Compare against an external simulator | For inverter delays, use **Compare reference CSV…** as above. The external runner also accepts an engine-authored deck for an installed simulator. Native PSF/PSF XL import and native periodic-noise setup remain open. [RF and external simulators](../ADVANCED_SIMULATION.md) · [Result-format coverage](../CALCULATOR_WORKFLOWS.md#calculator-task-coverage) |

For an analog-plus-RTL fixture, the [clocked SAR ADC walkthrough](../MIXED_SIGNAL_SAR.md) shows how a SPICE circuit and Verilog controller exchange signals.
