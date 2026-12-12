# Design health and exploration

Use **Window → Design library** to start an example or reopen this guide's steps.
The steps open existing editors and checks. They do not award credit or certify a circuit.

## Scope and verification

These changes cover parts of the [feature inventory](../FEATURES_TO_ADD.md). The identifiers describe the intended task and its limits.

| Task | References | Remaining check |
| --- | --- | --- |
| Find objects and jump to issues | PRJ-08, UX-14, UX-21 | Check very large hierarchies on consumer systems |
| Compare measured candidates and review edits | EXP-09, EXP-11, EXP-12, EXP-16, EXP-17 | Repeat full extracted qualification after a change |
| Inspect waveforms and recover panels | WAV-05, WAV-06, UX-12 | Repeat with differently scaled displays |
| Reuse projects and follow guided designs | LIB-06, EDU-01, EDU-02 | Validate external dependencies and licensing for each template |
| Observe desktop tasks and workflow timing | AUT-24, UX-19, TAP-21 | Retain results for exact installed Windows and Ubuntu packages |

## Three reference designs

- **SKY130 inverter** opens an editable gallery schematic. The independent physical reference uses the fixed HD cell and a trusted local sky130A tree. Put ngspice, Magic and Netgen on PATH, make KLayout available, and select an empty output folder. Inspect report.json for preflight, layout import, schematic simulation, DRC, extraction, LVS and post-layout simulation. Inspect the resulting project in a separate copy. Edited gallery schematics need their own checks.
- **Two-stage amplifier** starts with the selected SKY130A package. Run the baseline and compare the four benches before applying a new length or bias. Generate and inspect linked layout. Run the complete schematic and extracted matrices, including the 108 extracted cases of the reference plan. Recheck after every edit.
- **SKY 26e UART** opens the dedicated digital project. Run RTL tests, inspect the hardening requirements, export the matching source and review evidence for that exact submission. Confirm source, GDS, timing and workflow origin. Shuttle acceptance is an independent decision.

For matched devices, open **Matched layout** and inspect the common-centroid example before editing constraints or moving units. Use the engineering workspace to review placement or related nets. Save the panel layout for the project and restore it when switching displays.

## Review a design

Open **Window → Design health**. Select **Check active cell** to run local checks on an isolated snapshot. A DUT with benches uses the connected fixtures for electrical checks. Geometry and matching checks use the active cell. Stop between checks, filter by rule, plan or device and open a finding to locate it. A failed checker leaves a blocker. Process entries show the status recorded in the bundled qualification matrix. Partial coverage remains partial.

Use **Save health report** for printable HTML or a JSON record with its digest. The report includes names and findings. Review it before sharing. Save a project version and use **Review together** to compare a teammate's work. A digest detects accidental changes. Verify origin independently.

## Compare bias and length

Open **Explore amplifier** with the two-stage reference and its saved four-bench plan. Enter values such as `1u, 1.1u` and `4u, 5u`. Up to twelve alternatives run alongside a baseline. Each point preserves the four test definitions and applies one external IREF to all fixtures. Only matched M1/M2 length changes regenerate linked geometry. Existing locks and route constraints still apply.

The screen uses nominal 1.8 V and 27 °C. It ranks complete points meeting all limits by lower static power or higher unity frequency. Review the full metric deltas. A Pareto point has no other feasible point with equal or better results in both objectives and a strict improvement in one. Review sends a trial to the existing comparison view. Applying it is a separate, undoable step. The external current source excludes bias-generator area, power and startup. Do not infer extracted, statistical or corner performance from this screen.

## Compare waveforms

Use **Waveforms → Find peak difference** with matching units and sample grids. Both cursors move to the first largest absolute difference, excluding gaps. Nonmonotonic sweeps use direct lookup to preserve acquisition order. For a repeatable synthetic workload, run `python scripts/benchmark_studio_interactions.py`. Times exclude rendering and simulation.

## Reuse a design

Save a project as a local `.icblock` template. Inspect its interfaces, model names, process revision, plan names and source digest before opening it. Each copy starts with a new project ID and no inherited waivers or run credit. The template contains the full design and can contain proprietary source and local paths. Only open trusted files. Verify the external process files before running a copy.
