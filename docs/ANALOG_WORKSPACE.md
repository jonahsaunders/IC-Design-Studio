# Analog design workspace

Open **Analysis → Analog design workspace**. Analysis is its single menu home.
The workspace connects setup, results, layout updates, and retained
verification evidence without replacing the circuit you are editing.

**Close** returns to the editor and closes the workspace's auxiliary dialogs;
setup drafts remain available when reopened and running jobs continue. Use
**View → Reset workspace** (Ctrl/Command+Shift+0), also available in Window, to
restore the initial schematic arrangement. This resets panels, not project data.
The separate **Design → Design workflow** panel is closed initially. Its visible
**Close** button, the **Workflow** toolbar toggle, or Escape while focused dismiss
it. Named workspace arrangements remain available in Window.

**Optimize** adds [bounded circuit search and a gm/Id explorer](ANALOG_OPTIMIZER.md),
including PVT requirements, saved candidate review, and undoable application.
The [GUI audit](ANALOG_GUI_AUDIT.md) records improvements against Apple's Human
Interface Guidelines and the platform/accessibility checks still outstanding.

![Analog setup with design variables and measurement limits](images/analog-workspace/setup.png)

## Workspaces and design review

For a complete paired edit, see [Compare M1 and M2](ENGINEERING_WORKSPACE.md#compare-m1-and-m2).
Open **Window → Engineering workspace…** for project search, coordinated views,
layout updates and measured results.

The workspace selector keeps the same open project. **Learn** opens Student
Hub. **Design** and **Professional** remember their panel arrangements
separately. Professional starts with simulation tools and **Design review**.
Use **Window → Shortcuts and schematic labels…** to edit a command, restore
its original key, or change the label size from 100% to 175%. Studio flags
conflicting keys before saving.

**Window → Design review…** shows the selected devices or drawing bounds,
the saved revision, and the selected result's requirements, values and
margins. A stale label means the circuit changed after that run. Double-click
a requirement to inspect it. **Device readings** controls schematic labels
for drain current, gm, gm/Id, saturation headroom and region. The optional
Id/W value uses the resolved drawn width of a single MOS. Ambiguous width,
multiplicity, stale data and a missing bias point leave it unavailable.

Choose a saved verification plan. **Run full plan** uses the saved settings.
**Verify layout** compares schematic and extracted results for each saved
analog testbench, leaving the plan's default view unchanged. Use a campaign
above the interactive limit of 200 cases.

**Sensitivity…** runs separate −5% and +5% trials for each of one to eight
selected nonzero parameters. The ranking uses measured change in the selected
requirement's margin. Inspect a trial before applying it. Zero values need an
explicit absolute trial. Unavailable measurements have no margin ranking.

**Apply and verify** keeps the prior sweep points, adds the tested value or
complete paired point, and updates matching plan overrides. The previous
group becomes the baseline. Reverification starts with failed and unresolved
conditions, then runs the rest of the plan. A single unplanned trial replays
its original analysis. Undo restores the design and the plan together.

The **Compare with** choice persists per project and plan. A partial rerun
keeps baseline-only rows and marks missing points **NOT RUN**. A delta needs
the same definition, units and operating condition. **Compare inputs…** shows
the two captured device parameters, model choices, settings and process
identities. The CSV includes baseline status, run ID, margin and delta.

When a project reopens, the run explorer reads lightweight history entries
and opens the two latest usable waveforms. Select an older run to load it.
New completion records include SHA-256 checksums of the input and result.
Studio checks saved settings, revision and waveform structure and reports a
damaged run in its log. Interrupted jobs remain visible.

## Run a fixture from its schematic

Open **Analysis → Simulation setup…** from a DUT or its fixture. The schematic context menu also opens setup for a selected circuit instance. **Create testbench from cell…** brings the DUT ports into an editable fixture. In **Stimulus & Load**, choose the ground, supply, input source, and output load. A portless basic circuit uses the fixture editor's standalone snapshot. **Use this schematic as fixture…** adopts an existing source-and-load schematic with one DUT instance.

The **Analyses** page groups the saved analyses that share that fixture. Add an analysis for each independent set of settings and outputs. The checkbox controls the nominal batch. **Netlist and Run** (F5 inside setup) queues each enabled analysis through ngspice. An older saved bench appears as one enabled analysis. In **Design variables**, edit project values, discover referenced names with **Copy from schematic**, or use **Bind fixture load to variable…** to parameterize an R, L, or C value.

Under **Select outputs on schematic…**, click a wire to measure voltage, or select the positive and negative wires in order for differential voltage. Click a fixture voltage-source terminal to select its branch current, positive into the source's + terminal. Each named output has capture and plot controls, an expression, units and optional limits. A scalar expression checks its value. A waveform checks all saved samples against its bounds and reports the final value along with its extrema.

Under **Measurements**, choose **Add inverter delays…** to define separate low-to-high and high-to-low output delays. Select input and output nets and a threshold such as `VDD/2`. The trigger and target thresholds, measurement window, and trigger edge number are editable per direction. The **delay** measurement in earlier projects still reports the average of paired inverting transitions.

#The [waveform calculator guide](CALCULATOR_WORKFLOWS.md) covers saved formulas, timing and spectral measurements, eye and RF plots, sweep families and batch processing.

## Try the inverter load sweep

1. Open the [inverter delay project](../examples/inverter_delay.icproj) with ngspice configured. Open **Simulation setup…** and choose **Netlist and Run**. The enabled transient uses a 1.8 V supply, a 20 fF load and the second matching input edge.
2. Open **Results…**. Select **tPLH** or **tPHL** and choose **Inspect waveform** to see both interpolated crossing times. **Re-evaluate…** tries new thresholds on the saved samples.
3. Open **Analysis → Analog design workspace → Results matrix**, select **Inverter load sweep**, and choose **Run preview…**. The three rows use 10, 20 and 40 fF. Select the 40 fF row, inspect **View netlist**, then choose **Run selected**. To build a plan from your own setup, choose **Create PVT / sweep plan…** and enter the variable and its sweep values.
4. In the fixture results, refresh, choose the nominal run as the overlay reference, and select the 40 fF run. **Overlay with reference** plots both. Select a delay measurement to see its crossing markers. A reference run with ngspice 46 gave **17.686 ps tPLH** and **17.643 ps tPHL** at 20 fF. These numbers belong to the included generic MOS models.
5. To compare a Spectre run, match the device models, stimulus, load, temperature, measurement window and thresholds. Export the two voltage traces as CSV with the header `time_s,vin,vout`, times in seconds and voltages in volts. In the inspector choose the delay and **Compare reference CSV…**. Studio measures both files using the same crossing definition, overlays the waveforms, and reports the signed difference in seconds.

## Setup and PVT results

**Simulation setup → Results** keeps the selected fixture, run and measurement
in the same window as the analysis settings. In **Results matrix**, select a
measurement cell to see its saved schematic and waveform below the matrix.
Use the arrow keys to move between cells. For a delay, the vertical markers
identify the two interpolated crossings.

Choose a parameter, enter a trial value and press Return or **Run This Case**.
The trial uses the captured condition, including its PVT and statistical
realization. The result shows the measured delta and overlays common traces.
**Apply Tested Value** commits the parameter to the matching working revision
as one undoable edit. A new trial can be run against an older baseline.

In **Edit test plan**, choose the first sweep variable and enter its values.
**Add sweep variable** adds another axis. **All combinations** runs the
Cartesian product. **Pair values by position** couples the first values, then
the second values, and so on. For example, two loads paired with two compensation
capacitors give two conditions. An independent sweep gives four. **Run preview**
shows the expanded values before any jobs start. The result matrix, history,
statistical summaries and CSV export retain the individual coordinates.

### Measure a single feedback loop

Open the closed-loop fixture and choose **Analysis → Advanced simulation →
Place loop probe…**. Select the terminal where the feedback branch returns.
For the linked SKY130 two-stage op-amp, use the operating-point fixture and
the **XDUT / INN** terminal. Enter the frequency range and minimum phase margin.
**Run Loop Probe** runs it once. **Save to Test Setups** makes it available
when building a PVT plan. **Inspect loop gain and margins…** shows gain or
phase, crossing markers and the measured margins.

Studio splits the selected terminal in a simulation copy. Its two series
voltage sources are shorts at DC and its shunt current source is open at DC.
Three AC solves provide a baseline and two independent perturbations. The
return ratio is computed from the two-port admittance matrix. A singular
probe is reported as an error. A missing unity crossing leaves the minimum
phase margin unresolved. Select a single feedback loop with a well-defined
breakpoint. Differential and interacting multiloop stability need separate
analysis.

### Measure GF180 matched-pair offset

With a GF180MCU-C project active, open **Analysis → Advanced simulation →
GF180 matched-pair statistics…**. This runs a fixed pair of 3.3 V NMOS
devices at 27 °C. Choose process only, mismatch only, or combined variation.
The circuit measures the differential input voltage that balances the two
drain currents. Each row retains its simulator seed, deck and DC capture.
Open **Inspect matched-pair trials…** to see the largest absolute offset first,
inspect its current crossing, or replay its seed with the captured model and
simulator build. The model-based first-order spread and observed sample
standard deviation are shown in millivolts.

Run `python scripts/qualify_matched_pair.py --ngspice PATH --output report.json`
to check the symmetric process-only control, compare spread with the GF180
area-scaling estimate and replay each mode's largest observed offset.

1. In **Setup**, enter project variables as `name = value`, then save expressions
   and limits for a cell or saved testbench. For example, `load = 10k` can drive a
   resistor value `{load}`. Measurement expressions use the existing waveform
   calculator, such as `final(V("vout"))` with minimum, maximum, and unit fields.
2. Save an analysis or testbench. In **Results matrix**, create a plan and select
   its tests, corners, temperatures, and optional DC supply sweep.
3. Optional plan variable overrides refer to existing project variables. They
   apply to the run snapshots; the edited project keeps its values. Corner
   overrides and the selected supply sweep take precedence over those defaults.
4. Run the plan. Double-click a result to open its saved circuit, probes, and
   diagnostics. Baseline deltas require the same requirement definition and
   condition. Retry includes completed jobs whose requirements failed, as well
   as engine failures and cancelled jobs.

Setup edits use the normal commit and undo history. A concurrent change to
variables or requirements blocks saving a stale editor. Switching requirement
owners retains drafts inside the window, including after closing/reopening it.
**Reload setup** asks before discarding drafts. Save edits before starting runs.

## Debugging a saved run

The saved-run inspector displays the captured revision and variables, a hierarchy
selector, a schematic, voltage/current probes, and a device operating-point table.
Repeated instances of the same master have separate paths. Selecting a device
locates its instance and an available pin waveform. The waveform cursor annotates
saved time-domain voltages on that instance. Opening old evidence does not replace
the active document.

![Saved circuit and waveform inspector](images/analog-workspace/saved-run.png)

Native graphical ngspice operating-point analyses now request primitive MOS
vectors through hierarchy. Current, gm, and `abs(vds) - abs(vdsat)` bias margin
are shown when captured. The teaching solver retains its explicitly labelled
square-law region classification. A missing model vector remains unavailable;
the application does not manufacture a region or infer hidden subcircuit devices.

A catalog binding may declare `operating_point_device`, for example
`xcore.mdevice`, identifying one relative MOS path inside its locked subcircuit.
That exact path is requested and mapped back to the schematic instance. This
contract also supports explicit native device metadata. It is not an automatic
mapping of arbitrary PDK models or a sum of multi-device subcircuit currents.
Ngspice naming and saved-vector behavior follow its
[official manual](https://ngspice.sourceforge.io/docs/ngspice-manual.pdf).
Real-engine qualification must use the particular model and simulator version.

The Diagnostics tab retains the original engine log and suggests targeted checks
for floating nodes, small timesteps, convergence failures, and missing models.
These suggestions do not change solver options or the circuit.

## Device generation and schematic-driven layout

**Layout and constraints** shows the active cell's placement inventory and saved
constraints. Select a device to show linked views or place/regenerate it. **Review
schematic changes** uses the existing hierarchy-aware ECO review, including
parameter variants and route preservation checks. **Show unrouted connections**
displays the terminal groups that still need routing.

Teaching MOS arrays now offer:

- 1–64 fingers, with exact total schematic W and L on the technology grid.
- Automatic or explicit contact rows and shared or isolated finger diffusion.
- Optional poly-only edge dummies and a contacted bulk guard ring.
- Stable shape roles and pin identities during regeneration, preserving a
  translated placement. Changed parameters are flagged by the existing audit.

These shapes remain illustrative teaching geometry. Poly-only dummies add no
electrical transistor. Process devices continue to use the existing supported
recipes: SKY130 1–8 fingers per unit with 1–16 parallel units, and the bounded
single-finger GF180 recipe. Their finger count comes from the schematic model
parameters. Supported SKY130 contacted guards and explicitly tied MOS dummies
have [separate process recipes](ANALOG_REFERENCE_WORKFLOW.md#generate-bounded-process-devices);
generic teaching guards/dummies do not acquire process qualification from them.

Common-centroid placement accepts two or more groups with an even number of
explicit units per group, including unequal ratios such as 2:4:4. Every unit pair
is reflected through the common center. An even column count produces multiple
rows; leaving it blank produces one row. Duplicate members, overlapping
footprints, and off-grid placement are rejected atomically. This is a centroid
placement tool, not a gradient optimizer. Existing routes retain their positions;
check connections after arranging devices.

## Physical verification and extracted comparisons

Choose a saved testbench in **Verification runs** and launch the existing physical
flow. Open its saved run to inspect DRC/LVS stages, locations, retained errors, and
schematic/extracted measurement deltas in one panel. Location markers operate on
the saved layout, so a newer working revision cannot misdirect them.

The same saved testbench scalar specifications are evaluated on both simulation
implementations. Failed and missing values remain visible; mismatched units do
not produce a numerical delta. Both implementations and their overlay use
checksum-verified waveform files. The existing distributed-RC comparison also
opens in this inspector using its embedded before/after waveforms.

Magic, Netgen, ngspice and the matching process assets are still required for the
process flow. Choose the included Linux/private WSL verification runtime or
configured custom tools through **Tools → Physical tools setup…**; matching
physical PDK assets are still required. See [runtime scope](REFERENCE_COMPATIBILITY_REPAIRS.md#linux-and-windows-physical-verification).
The teaching simulator supports local analog experiments out of the box.
Saved testbenches select process capacitance,
process distributed RC or supported calibrated interconnect RC. The selected
model, conditions and checked provenance are retained in each run. See
[extraction settings and limits](ANALOG_CLOSURE.md#saved-extraction-models).

## Validation

`tests/test_analog_workspace.py` covers instance isolation, captured-vector
mapping, safe model paths, variable overrides, comparison identity/units,
generator identity and sizing, and atomic multi-group centroid placement.
`tests/gui_analog_workspace.py --out build/analog-workspace` exercises setup
save/undo, queued PVT jobs, matrix navigation, stale-editor rejection, failed
requirement retries, and saved-layout marker navigation in the real Qt desktop.


## Guided experiments and linked diagnostics

**Setup → Guided design setup** creates editable amplifier, differential-pair
and current-mirror fixtures and measurement plans. The optimizer now supports
adaptive sensitivity-first search, up to three objectives, and a reusable
isolated-device gm/Id library. See [the optimizer guide](ANALOG_OPTIMIZER.md).

Activate a failed requirement to inspect its captured derived waveform and
highlight devices connected to a referenced net in the saved hierarchy.
Sensitivity rows open the saved parameter-probe circuit. MOS annotations and
tables include captured gm/Id alongside current, gm and bias margin. These links
show relevant evidence; they do not assert which device caused a failure.

![Failed requirement linked to the saved circuit](images/analog-workspace/failure-navigation.png)

## Review a full two-stage amplifier experiment

For the SKY130 reference, **Experimental design verification** can build the
pinned tools, generate the two-stage layout, run DRC, LVS and RC extraction,
and compare four benches at 27 operating conditions before and after resizing
the matched input pair. The artifact retains the design, physical reports,
extracted circuits, waveforms and summary. To check a retained archive,
set the `amplifier_run` workflow input to the run ID from the Actions URL.

Extract `experimental-two-stage-rc`. Choose **Review amplifier evidence…**
in Design review, or run the reader against the folder containing
`report.json` and `summary.json`.

```sh
python -m icstudio.amplifier_review path/to/experimental-two-stage-rc
```

The reader requires all 108 distinct points in each phase, verifies archived
file hashes and compares recorded measurements to the saved results. It shows
the largest absolute schematic-to-extracted change for each metric and
identifies a matching active design when possible. Reviewing an archive
does not rerun a simulator or establish foundry acceptance.
