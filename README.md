<p align="center">
  <img src="docs/images/banner.svg" alt="IC Design Studio — From first waveform to physical layout." width="100%">
</p>

<p align="center">
  <strong>An open desktop workspace for circuit design.</strong><br>
  Draw schematics. Optimize analog circuits. Simulate RTL and mixed-signal systems. Build layouts.<br>
  Keep your cells, sources, models, testbenches, layouts, and results in one project.
</p>

<p align="center">
  <a href="docs/RELEASE_STATUS.md"><img src="https://img.shields.io/badge/version-0.23.1-65d6bd?style=flat-square&amp;labelColor=182331" alt="Version 0.23.1"></a>
  <a href="docs/RELEASE_STATUS.md"><img src="https://img.shields.io/badge/status-engineering_preview-f0bc78?style=flat-square&amp;labelColor=182331" alt="Engineering preview"></a>
  <a href="https://github.com/jonahsaunders/IC-Design-Studio/actions/workflows/build-desktop.yml?query=branch%3Amain"><img src="https://github.com/jonahsaunders/IC-Design-Studio/actions/workflows/build-desktop.yml/badge.svg?branch=main" alt="Main desktop build and verification"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-GPL--3.0--or--later-9bbafa?style=flat-square&amp;labelColor=182331" alt="GPL-3.0-or-later license"></a>
</p>

[Download the desktop app](docs/DOWNLOADS.md) · [Examples](docs/FEATURE_TOUR.md#example-library) · [Simulation testbenches](#create-a-simulation-testbench) · [Feature tour](docs/FEATURE_TOUR.md) · [Documentation](docs/INDEX.md) · [Contribute](CONTRIBUTING.md)

<p align="center">
  <a href="docs/GETTING_STARTED.md">
    <picture>
      <source media="(prefers-color-scheme: light)" srcset="docs/images/readme/simulation-light.png">
      <img src="docs/images/readme/simulation-dark.png" alt="The RC example in IC Design Studio: an editable schematic above the completed input and output transient waveforms." width="100%">
    </picture>
  </a>
  <br>
  <sub>A real simulation in the native desktop. The README preview follows your light or dark theme.</sub>
</p>

> **Engineering preview · 0.23.1.** See the [release notes](docs/UPDATE_0.23.1.md) and [download guide](docs/DOWNLOADS.md) for the Windows installer, portable archive and Linux package. Use [release status](docs/RELEASE_STATUS.md) to match a published asset to its exact source and validation evidence.

## Start in three steps

1. **Launch Studio.** Choose a complete Windows/Linux desktop package from the [download guide](docs/DOWNLOADS.md), or use the source instructions below.
2. **Open a working circuit.** Choose **File → Start here / example gallery → Your first waveform → Open a copy**. The RC example needs no external simulator or PDK.
3. **Make your first change.** Press **F5**, inspect **Results → Waveforms**, change a component value, and run again. Save your project with **Ctrl+S**.

Want a guided course? Open the **Student Hub** tab for [313 lessons across eleven worlds](docs/STUDENT_HUB.md), from a first RC circuit to CMOS standard-cell design challenges and a sensor-acquisition capstone.

<details>
<summary><strong>Run from source</strong> · Python 3.12 · Windows, Linux and experimental macOS</summary>

**Windows:** install 64-bit Python 3.12 and Git, then run:

```powershell
git clone --branch main --single-branch https://github.com/jonahsaunders/IC-Design-Studio.git
cd IC-Design-Studio
.\launch-windows.bat
```

You can also extract the source to a short path such as `C:\ICStudio` and double-click `launch-windows.bat`. The launcher creates an isolated environment under `%LOCALAPPDATA%\ICStudio`, downloads and verifies the pinned ngspice runtime, and checks dependencies and a real simulation before opening the app.

**Linux / macOS:**

```sh
git clone --branch main --single-branch https://github.com/jonahsaunders/IC-Design-Studio.git
cd IC-Design-Studio
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/check_simulation_assets.py
python main.py
```

For SPICE analyses, install ngspice (`sudo apt install ngspice` on Ubuntu, `brew install ngspice` on macOS), then select it in **Tools → Engine diagnostics and paths** or set `ICSTUDIO_NGSPICE`. macOS is a source workflow awaiting qualification.

Python requirements do not install the digital engines, VGA assets or openEMS runtime. Use a complete desktop package for included tools, or follow the [digital source setup](docs/DIGITAL_FLOW.md), [VGA build](docs/VGA_PLAYGROUND.md#source-setup-and-desktop-packaging) and [openEMS guide](docs/OPENEMS.md). [Simulation setup](SIMULATION_SETUP.md) covers analog engine configuration.

</details>

## Explore the workspace

| Workflow | Start here |
| --- | --- |
| Analog | [Draw a schematic, run SPICE, and inspect a waveform](docs/ANALOG_WORKSPACE.md) |
| AI Assistant | [Explain a circuit or failed run and create a testbench](docs/AI_ASSISTANT.md) |
| Digital | [Simulate RTL and take a block through synthesis and layout](docs/DIGITAL_FLOW.md) |
| Mixed signal | [Connect a SPICE circuit to a Verilog controller](docs/MIXED_SIGNAL_SAR.md) |
| Physical design | [Explore layout, extraction, and verification](docs/FEATURE_TOUR.md#one-cell-both-views) |

## Create a simulation testbench

If you normally start in Virtuoso ADE, open **Analysis → Simulation setup…** in Studio. A **fixture** is a schematic that connects your device under test (DUT) to power, stimulus, and a load. A **saved analysis** tells Studio what to simulate, which signals to capture, and what counts as a pass. Several analyses can share a fixture. Use separate fixtures when a measurement needs different wiring, as in the op-amp example below.

The examples below use the `experimental` branch and require ngspice. Configure its executable under **Tools → Engine diagnostics and paths**. The divider and inverter use generic components. The op-amp uses the bundled SKY130A simulation models. [Simulation setup and engine installation](SIMULATION_SETUP.md)

![The fixture editor showing an RC schematic beside its transient duration and time step. The neighboring tabs configure stimulus, load, probes, and limits.](docs/screenshots/ai-fixture-editor.png)

### Build a DC testbench from a divider cell

1. Open the [reusable divider project](examples/reusable-divider.icproj). In the cell selector choose **divider**, then **Analysis → Simulation setup… → Create testbench from cell…**. Name it `tb_divider_dc` and choose **Operating Point**.
2. In **Stimulus & Load**, set `in` to **dc** at **1.8 V**, `vss` to **ground**, and `out` to **observe**. This measures the unloaded divider. In **Probes & Limits**, check `out`. Choose **Add Measurement**, name it `output_voltage`, select `out`, and enter `0.59` and `0.61` in the minimum and maximum voltage fields as practice limits.
3. Choose **Update Preview → Use Fixture**. In **Analyses**, leave the operating-point test enabled and choose **Netlist and Run** (**F5** inside Simulation setup). Open **Results…** and select `output_voltage`. The expected value is **0.600 V** because the 20 kΩ upper resistor and 10 kΩ lower resistor give `1.8 × 10 / (20 + 10)`. Save the project to keep the fixture and its limits.
4. Try a deliberate failure. Create a second fixture named `tb_divider_loaded` from **divider** with the same input, ground, probe, and limits, but set `out` to **resistor** with value `10k`. The load is in parallel with the lower resistor, so expect **0.360 V** and a failed lower limit. Both results now have a circuit-level explanation.

If your schematic already contains one DUT instance and its sources and loads, open that schematic and choose **Use this schematic as fixture…**. To reuse its wiring for another analysis, select the fixture and choose **Add analysis…**.

### Measure inverter delay and sweep the load

1. Open the [inverter delay project](examples/inverter_delay.icproj). In **Simulation setup…**, select `tb_inverter` and run the enabled `inverter_transient` analysis. The fixture drives `vin` from 0 to 1.8 V with a 4 ns period, puts a **20 fF** capacitor on `vout`, and runs for 16 ns at 27 °C.
2. Under **Results…**, select **tPLH → Inspect waveform**. The first marker is the second falling input crossing of 0.9 V. The second marker is the following rising output crossing of 0.9 V. Their time difference is the low-to-high output delay. **tPHL** uses the opposite edges. The recorded ngspice 46 run measured **17.686 ps tPLH** and **17.643 ps tPHL** with the supplied models. To create these measurements on your own transient bench, save both probes and use **Edit analysis… → Measurements → Add inverter delays…**.
3. Open **Analysis → Analog design workspace → Results matrix → Inverter load sweep → Run preview…**. The plan varies `CL` over **10, 20, and 40 fF**. Select the 40 fF row, inspect **View netlist**, then **Run selected**. Refresh the fixture results, choose the nominal run as the reference, and select **Overlay with reference** on the 40 fF run. Compare tPLH and tPHL separately to see which output edge changes more. On a new fixture, use **Design variables → Bind fixture load to variable…** and **Create PVT / sweep plan…** to build the same experiment. [Inverter walkthrough](docs/ANALOG_WORKSPACE.md#try-the-inverter-load-sweep)

### Verify a SKY130 op-amp across process, voltage, and temperature

Open the [two-stage op-amp project](examples/sky130_two_stage_opamp.icproj) and select `two_stage_opamp`. Its four saved fixtures share the same amplifier, with a 5 µA external bias reference and 1 pF output load. In **Simulation setup…**, use the fixture selector to inspect each setup before running it.

| Saved test | What to measure | Saved requirement |
| --- | --- | --- |
| `opamp_op` | Output bias and power drawn from the supply | Output 0.85–0.95 V and static power ≤180 µW |
| `opamp_ac` | Loop gain with DC feedback preserved, unity crossing, and phase margin | Gain ≥40 dB at 1 Hz and phase margin ≥45° |
| `opamp_noise` | Integrated input- and output-referred noise from 10 Hz to 10 MHz | Each ≤200 µV RMS |
| `opamp_startup` | Apply a 20 µs supply ramp and measure when the output stays inside 0.85–0.95 V | Settling time ≤100 µs |

In **Analysis → Analog design workspace → Results matrix**, choose **Two-stage op-amp PVT requirements**. The plan combines three model corners (nominal, slow, fast), three supplies (1.62, 1.80, 1.98 V), and three temperatures (0, 27, 85 °C). That gives **27 conditions per fixture**. Run the plan, then double-click a result to inspect the circuit, waveform, and measurement behind its verdict.

For a post-layout comparison, link the matching full SKY130A process, configure Magic and Netgen, and generate the reference layout using **Layout → Generate → Generate two-stage op-amp layout…**. In **Analog design workspace → Verification runs**, select the saved testbench, choose **Process distributed RC** under **Edit fixture / extraction… → Physical extraction**, and run the physical flow. Compare the same specification on the schematic and extracted circuit. The archived initial geometry measured **55.763–58.393° extracted phase margin** across the 27 conditions, against the 45° minimum. [Physical setup, extraction method, and reference results](docs/ANALOG_REFERENCE_WORKFLOW.md)

### Find a familiar Cadence testbench task

| Task in Virtuoso ADE or ViVA | How to do it in Studio |
| --- | --- |
| Pick schematic outputs and define pass/fail expressions | Use **Select outputs on schematic…** to pick a wire for voltage, two wires for differential voltage, or a fixture voltage-source terminal for branch current. Set units and limits. A scalar such as `final(V("vout"))` checks the final value. Bounds on `V("vout")` check every saved sample. [Output setup](docs/ANALOG_WORKSPACE.md#run-a-fixture-from-its-schematic) |
| Calculate and reuse a waveform measurement | From a completed inverter run open **Waveform calculator…**. Evaluate `fall_time(V("vout"), 0.18, 1.62, 2)` for the second 90%-to-10% fall, then **Save output to testbench** to evaluate it on later runs. [Calculator walkthrough](docs/CALCULATOR_WORKFLOWS.md#measure-the-inverter) |
| Run Monte Carlo and inspect yield across corners | In **Verification test plans → Edit plan → Statistical verification…**, select the parameter, distribution, trial count, and seed. **Create resumable campaign…** preserves each trial across the selected conditions. **Statistical results…** shows per-condition and joint outcomes. Use a validated process design kit (PDK) mismatch model for process-specific predictions. [Statistical model choices and worked example](docs/ANALOG_REFERENCE_WORKFLOW.md#run-repeatable-statistical-campaigns) |
| Compare a Studio delay with a Spectre reference | Match models, stimulus, load, temperature, and crossing definitions. Export Spectre samples as CSV with header `time_s,vin,vout`, in seconds and volts. On the Studio delay waveform choose **Compare reference CSV…** to overlay both traces and measure both delays using the same thresholds. [Comparison procedure](docs/ANALOG_WORKSPACE.md#try-the-inverter-load-sweep) |

For RF and mixed-signal benches, see the [RF and external-simulator guide](docs/ADVANCED_SIMULATION.md) and the [clocked SAR ADC example](docs/MIXED_SIGNAL_SAR.md). The current RF example demonstrates driven periodic steady state. Native periodic-noise setup and direct PSF/PSF XL import remain open. The external runner accepts an engine-authored deck if you have the corresponding simulator and license. [Calculator and interchange coverage](docs/CALCULATOR_WORKFLOWS.md#calculator-task-coverage)

## Example library

Open **File → Start here / example gallery** for 13 guided projects. Choose the RC circuit for a first run, or follow the GF180 Banba reference from its schematic through optimization and layout. [Browse the gallery](docs/FEATURE_TOUR.md#example-library) · [Banba project and results](examples/gf180-banba/README.md)

For tool requirements, screenshots, and the full feature reference, see the [feature tour](docs/FEATURE_TOUR.md). For development setup and pull-request checks, see [Contributing](CONTRIBUTING.md).
