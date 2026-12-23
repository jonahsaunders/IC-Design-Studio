# Engineering workspace

Open **Window → Engineering workspace…**. In the **Design** tab, use
**Split views** to see the schematic, physical layout and results together.
Use **Float results** to move the waveform viewer to a second monitor.
Choose **Window → Save project workspace** to remember the arrangement.
Restore it with **Window → Restore project workspace**. Floating docks that
would be completely off-screen return to the main window.

**Find cell, device or net…** searches the entire project. Combine a cell
name with a device or net name to narrow the list. The first 200 matches
appear. The cell name distinguishes repeated names in different cells.
Choosing a device selects it and highlights its tagged layout geometry.
Choosing a net highlights its local name in both views. Select a cell to
fit both views. The command palette also lists these actions.

## Compare M1 and M2

This exercise uses the SKY130A two-stage amplifier, its four saved benches
and the configured ngspice executable. Physical verification also needs
the checksummed process package and the physical tools for that package.

1. In **Design**, choose **New two-stage OTA**, select the SKY130 reference
   technology and save the project. Select **Show DUT** and **Generate layout**.
   On an existing design, inspect the layout before replacing geometry.
2. Select **Two-stage op-amp PVT requirements**. In **M1 / M2**, enter
   `1.1u` for the shared length. **Simulate both** prepares an isolated
   copy. It checks device constraints, protected layers, attached routes
   and connectivity before launching the simulations.
3. Inspect the ten measurements from operating point, AC, noise and
   startup. Each bench runs once per design at nominal process, 1.8 V
   and 27 °C. The delta is trial minus baseline. Select a metric and
   choose **Inspect waveforms** to compare common traces. **Ask about
   change** prepares a question with the two measured values for review.
   Opening the question sends no request.
4. Check failed limits before **Apply and verify…**. Confirm only when
   ready to run the plan. The reference has 4 benches × 3 process
   corners × 3 temperatures × 3 supplies, or 108 cases. With generated
   layout the plan compares schematic and extracted results. Without it
   the plan runs schematic simulations. An incomplete trial, changed
   design, changed layer locks, or preparation error blocks the edit.
   You can cancel during preparation without changing the circuit.
   The edit is a single undo step. Undoing an edit leaves recorded runs
   intact. Full verification can take hours.
5. Use **Review results** and select a baseline group. **Margin heatmap**
   compares headroom within each requirement. **Worst point** jumps to
   a failure first, then an unresolved point, then the smallest available
   passing margin. **Compare inputs…** explains a changed condition.
   A missing comparison stays visible.

To fix a failing point by hand, select it in the results matrix.
**Show net in open design** opens the net that the requirement measures.
Edit the schematic or layout, then choose **Recheck with open design**.
Studio runs that one test and condition again and shows both margins with
the list of design changes. It reports **Not comparable** if the load, a
source, the analysis, the limit, the models, the tools or the Studio version
also changed. The matrix keeps its saved points. One recheck covers one
condition, so run the full plan before relying on the edit.

For a separate single-parameter experiment, open a measured case in
the results matrix. Drag the adjustment slider from −50% to +50% of the
captured value or type a value. **Simulate after adjustment** waits for a
450 ms pause. Review the result before applying. For a retained full
experiment, use [Review amplifier evidence](ANALOG_WORKSPACE.md#review-a-full-two-stage-amplifier-experiment).

## Work on the layout

**Layout → Refresh links** inventories the current cell. Activate a device
or choose a net to locate the corresponding geometry. **Review changes…**
opens the schematic-driven update review. Use **Check connectivity** after
a change and inspect local geometry findings before extraction.

**Arrange units…** uses two equal-sized lists of pre-existing, electrically
matching unit devices. For four units, enter `A1,A2` and `B1,B2` using the
actual instance names. Common centroid orders the devices A1, B1, B2, A2.
Interdigitation orders them A1, B1, A2, B2. The common-centroid pattern
requires an even count per group. Choose an on-grid pitch in µm and
inspect the ordering before applying. Arrange units before routing.
**Route pair…** opens the constrained routing tool. These operations still
require physical verification.

## Inspect evidence

| Starting point | What to inspect |
| --- | --- |
| Saved physical run → Verification and deltas → Parasitics… | The saved extraction hash is checked before reading literal positive capacitors. The 250 largest sums are grouped by subcircuit and unordered node pair in fF. An exact top-level name can highlight a layout net. Overlay the waveforms to investigate a change. Capacitance ranking alone cannot identify the cause. |
| Statistical verification results → Distributions and failure clusters… | Inspect finite completed samples, equal-width bins, paired Pearson correlations and requirements failing together. Tests, operating conditions and seeds stay separate. Check the campaign report for missing results and joint yield. |
| Evidence → RF / mixed signal… | A complete two-port sweep shows S21 gain, K, absolute determinant, µ and adjacent-point group delay. Phase steps must stay below 180°. A clocked mixed-signal run shows captured digital changes and interpolated analog threshold crossings. Activate a row to place a marker. |
| Evidence → Ask about result | Review the selected run and draft question in the assistant before sending. Confirm suggestions with an isolated trial. |
| Evidence → Review UART… | Open the source ZIP and downloaded physical results. Inspect the critical path, corner estimates, stream and checks, then create a review archive. See [Run and inspect a build](TINY_TAPEOUT_HANDOFF.md#run-and-inspect-a-build-from-studio). |

## Reproduce the desktop checks

With the source dependencies installed, run the following from the
repository root. Use a disposable settings directory for UI tests.

```sh
python -m unittest tests.test_engineering tests.test_tapeout_review
python tests/gui_engineering_workspace.py
python tests/gui_verification_center.py
python tests/gui_run_lifecycle015.py --output build/experimental-history
```

On Ubuntu, pass a prepared SKY130A adapter directory to
`tests/gui_engineering_workspace.py` to run the eight actual simulations
using `/usr/bin/ngspice`. The queue interception in the subsequent test
checks all 108 inputs, a deliberate last-point failure and undo. Full
DRC, LVS and extraction have a [separate workflow](ANALOG_WORKSPACE.md#review-a-full-two-stage-amplifier-experiment).
