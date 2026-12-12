# Your first circuit

Open **File → Start here / example gallery**. In Studio Complete 0.24.0 choose **Run my first waveform**. You can also select **Your first waveform → Open a copy** and press **F5**. This circuit uses the built-in solver. No PDK, network or WSL setup is needed. The gallery includes a 75-second offline tour.

## Read the result

The Results window opens after the run. Select **Waveforms**, enable the output trace and use the plot's marker controls to inspect time and voltage. **Markers…** lets you edit exact coordinates and threshold comparisons. Use **Fit plot** if you lose the trace while zooming.

Press **Ctrl+S** and choose a project filename. Opening from the gallery gives your copy a new project identity so its saved results stay separate from other copies.

## Double the resistance

1. In Waveforms, place a marker at 12 µs on **vout**. The 1.8 V input rises at 2 µs. The 10 kΩ resistor and 1 nF capacitor have a 10 µs time constant. The output should be near **1.14 V**.
2. Select **R1**, change its value to **20k**, apply and press **F5**. The same marker should now read about **0.72 V**. A larger resistance slows charging.
3. Compare both traces in [Project overview](PROJECT_OVERVIEW.md). Check that the earlier run retains its original values. Save, close and reopen the file. Confirm that R1 is still 20k.

For a larger example, [import a hierarchical SKY130 design](OPEN_PROJECTS.md) and inspect its layout and LVS findings.

## Make the workspace comfortable

| Action | Control |
|---|---|
| Find a command | **Ctrl+K** |
| Run the configured analysis | **F5** |
| Save / save a copy | **Ctrl+S** / **Ctrl+Shift+S** |
| Fit the design | Canvas **Fit** control |
| Change grid or snapping | Canvas status controls |
| Arrange panels | **Window** menu or **Workspace** button |
| Recover the default arrangement | **Window → Reset workspace** |
| Choose another guided circuit | **File → Start here / example gallery** |
| Follow lessons with saved progression | **Student Hub** tab · [six paths, capstone and PDK inverter courses](STUDENT_HUB.md) |

The Inspector contains **Properties** and **Analysis**. Results are grouped into **Simulation**, **Waveforms**, **Physical** and **Checks**. The schematic, layout and linked views share the same active cell.

## Try a native simulation

Open **Native divider and studies** from the gallery. The two 1 kΩ resistors divide a 1 V source, so the saved operating-point analysis should report **0.5 V at out**.

This example requires ngspice. Follow [simulation setup](../SIMULATION_SETUP.md) for the runtime provided by your package or source launcher. For a custom native installation, select the executable in **Tools → Engine diagnostics and paths…** or set `ICSTUDIO_NGSPICE`. The built-in solver remains available for teaching examples; a Python dependency installation alone does not install external engines.

Press **F5**, then inspect its run and waveforms. Open **Analysis → Variation cases** to explore parameter studies. For this native circuit, the resistor parameter target is `R1.native.value`. [Native analysis details](UPDATE_0.20.md) explain sensitivity, bounded search and specifications.

To share a clean circuit or layout image, use **Screenshot** beside **Fit**.
The 3D layout window has its own **Screenshot…** button.
[View screenshots](VIEW_SCREENSHOTS.md) explains framing and image resolution.

## Start your own process design

Choose **File → New project** to open the [Project Hub](PROJECT_HUB.md). Pick a PDK revision, name your project and choose an empty circuit or a template. The included SKY130 A, GF180 C/D and IHP SG13G2 packages appear immediately as **Available offline**; **Install PDK & create project** registers the selected package and starts your design.

The hub's **PDKs** page lists installed revisions, folders and model counts. Use **Add PDK → Find installed PDKs** or **Add folder**, then **Check and register** for an existing local installation, including IHP. Close setup with **Done** to refresh the hub. Open **Devices** in the workspace to place models. The [PDK guide](PDK_GUIDE.md) explains process-specific prerequisites.

Do not link an existing generic layout to a different process just to change the process name. Existing devices and mask layers need a valid mapping; use a new empty project for the first process exercise.

## Bring an Xschem project

Choose **File → Import and migrate Xschem project** and select the top `.sch` file. The review includes dependencies, hierarchy and unsupported constructs. Standard symbols and the included GF180 simulation assets resolve automatically where their references match; custom libraries may still need a folder added. Save the native project to a new filename and run a short reference analysis before editing further.

Migration preserves source material in a recovery archive. It supports an explicit subset rather than arbitrary Tcl-driven symbol behavior. The [migration guide](UPDATE_0.19.md) explains the review states and the [exchange guide](UPDATE_0.20.md) explains returning a native project to Xschem.

## If something gets in the way

| Symptom | Next action |
|---|---|
| ngspice unavailable | Select the native executable in Engine diagnostics; on Windows extract the whole portable package |
| Run failed | Select the failed row in Simulation Explorer and read its log |
| PDK not found | Add the variant or its parent folder; use a tool-ready installation with `libs.tech` |
| Several variants found | Check only the ones you want, then register them together |
| Model file changed | Restore the locked files or register a new revision; use the revision migration workflow |
| IHP model unavailable | Use **Tools → Physical tools setup** for the bundled revision; configure matching custom OSDI libraries in **Simulation runtime** for other revisions |
| Missing panels | Reset the workspace through the Window menu |

Use the short [examples](../examples/README.md) to separate a setup issue from a larger design issue. Include the version, platform and a small reproducer when reporting a bug.

For a complete course, use [Student Hub](STUDENT_HUB.md). For RTL, follow the
[digital workspace](DIGITAL_WORKSPACE.md) and its included-tool setup. The
[mixed-signal SAR example](MIXED_SIGNAL_SAR.md) has a separate local
ngspice/Icarus setup. For shared editing or checkpoint review, open
**Tools → Collaboration** and follow [the collaboration guide](LIVE_COLLABORATION.md).
