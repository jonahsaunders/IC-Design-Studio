# Project overview

Choose **Overview** in the desktop header or **Window → Project overview**.
The same commands are searchable with **Ctrl+K**. The window stays open
while you edit. Each project window owns its cell tabs, pinned comparison
and experiment results. Results remain in the normal simulation history.

## Try it on the RC low-pass circuit

1. Open the RC example. In **Changes**, select **Pin current design**.
   For a persistent baseline, save the project and choose **Save version**.
2. In **Experiments**, choose `R1.value`, changes `-10, 10`, the built-in
   simulator and the scalar goal `final(V("vout"))`. Choose Max or Min.
   **Run isolated trials** uses the project's saved analog analysis. Three
   jobs appear in history, including the unmodified baseline.
3. Choose a variant and select **Compare traces**. Set both signal fields
   to `vout` and select **Plot and link**. Left and right clicks place
   cursors. Zoom with the wheel. Drag with the middle button to pan.
   Peak and RMS differences require the same sample grid and comparable
   units. Different grids use nearest samples for cursor inspection only.
4. **Review and apply** previews one undoable change. The result must
   still match the candidate and source revision. Affected physical
   implementations require a separate layout update. Undo restores the
   previous contents at a new revision, so existing evidence stays historical.
5. Save a transient setup, a measurable output specification and a test
   plan in the analog workspace. **Verification → Run selected** prepares
   the pending plan before it starts the queue. **Verify changed** runs
   pending plans affected by edits since the baseline. Without a baseline
   it includes every pending saved plan. Use campaigns beyond 200 cases.

Two targets can share a percentage change. The optional second objective
supports trade-off analysis. A Pareto row has no measured competitor as
good in every selected direction and better in at least one. An incomplete
or failed measurement does not count. These isolated scores cover the
selected analysis. Follow them with corner and extracted verification.
For independent axes use **Multi-axis optimizer**.

## Inspect evidence

- **Changes** follows device identities, hierarchy, testbench links and
  plan entries. A change to global design inputs conservatively includes
  every cell. Scope helps choose work and never carries an old pass forward.
- **Verification** separates the saved plan from additional schematic or
  extracted runs. A pass requires the current design and plan, all expected
  sweep coordinates and trials in one run group, matching input identities
  and passing recorded requirements. Activate a row to inspect the group.
  **Explain result** drafts a question about a measured condition in the
  existing assistant. Review the prompt before using a provider.
- **Waveforms → Inspect RF / logic A** shows the input VSWR and maximum
  two-port power ratio at each sampled frequency, or the voltage margin
  from an enabled clock sample to its configured logic threshold. Activate
  a row to mark the analog plot. Clocked replay cannot measure asynchronous
  setup, hold or metastability.
- **Layout** merges polygons across hierarchy with KLayout and clips an
  occupancy map to the design bounds. Activate a tile to center the editor.
  Optional sheet resistance and capacitance per length give first-order
  estimates for local labeled paths. Route squares are length divided by
  width. The display sums segments and omits contacts, parallel current
  paths and coupling. Process-specific density rules and extracted networks
  require separate checks.
- **Technology** lists models, unavailable entries and parameter rules.
  **Verify files** compares local assets to the project's package lock.
  A file match establishes integrity only.
- **Review** compares exported records, opens team review and saves
  printable HTML or JSON. A decision needs a reviewer and a reason.
  Reproduction compares the current loaded evidence with the saved facts.
  JSON hashes detect changes but cannot authenticate a signer. No decision
  is automatically submitted to a team or manufacturing service.
- **UART review** opens the [SKY 26e handoff](TINY_TAPEOUT_HANDOFF.md).
  Compare a saved review to inspect changes in worst setup and hold
  slack and estimated power for matching top, flow and process revisions.
  Confirm constraints and origin before drawing conclusions. Activate
  a timing stage for a matching GDS port or a group of matching cell
  types. A cell type alone cannot locate a specific logical instance.
- **Learning** uses Student Hub's existing eligibility and completion
  checks, prioritizes unfinished work with met prerequisites and exports
  a path summary without reflections or source files. The summary is
  self-reported progress.

## Reproduce from a source checkout

Use the same saved project, run root and baseline as the review. The run
root contains one directory per project ID. The CLI reads saved jobs
without running a solver. Use an output location outside the project and
its run tree.

```sh
python -m icstudio.studio_api design.icproj --runs runs --out review.json
python -m icstudio.studio_api design.icproj --runs runs --check review.json --out review.html
python -m icstudio.studio_api design.icproj --runs runs --require-pass
python -m icstudio.studio_api amplifier.icproj --runs runs --require-extracted
```

Use `--baseline previous.icproj` on both commands when a comparison is
part of the review. `--require-pass` checks each plan in its saved mode.
`--require-extracted` requires a passing extracted group for every saved
plan. Combining the flags requires both. Missing plans fail either gate.
A mismatch or unreadable archive exits nonzero. Review JSON includes
names, change metadata, comments and digests. Inspect it before sharing.

The Python entry points are `studio_api.snapshot`, `read`, `write`,
`compare` and `reproduce`. Version 1 covers local project evidence.
The [qualification tracker](QUALIFICATION_PROGRESS.md) records exact
fixtures and remaining release and submission gates.
