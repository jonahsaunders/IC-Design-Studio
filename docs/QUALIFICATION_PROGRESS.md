# Chunks 1–12: progress and forecast

## January 2, 2027 — 0.24.1 published

The maintainer published [v0.24.1](https://github.com/jonahsaunders/IC-Design-Studio/releases/tag/v0.24.1) from
`3b1dcc9d2038c2f0bc8be7c0c20f7834738257b7`, unsigned and without consumer observations. All seven hosted gates passed in
[run 53169630562](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/53169630562), attempt 2. The complete IHP
physical check passed on the same application source in
[run 53184054432](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/53184054432). The public Windows and Linux
packages match the release checksums.

- **H1 stays open.** Publication is not consumer acceptance.
- **Build reliability.** A klayout.org outage stopped one SKY130 job. A saved copy of the pinned installer would remove
  that dependency.
- **Gate coverage.** The IHP physical check is still outside the seven release gates. That is how two faults reached
  0.23.1 and 0.24.0.

Chunk 7 remains estimated at 74% with low confidence (55–82%). Chunk 12 remains pending. Other chunk estimates carry forward.

## January 1, 2027 — IHP verification repairs for 0.24.1

The [IHP physical check](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/53157706530) started by the
`v0.24.0` tag failed on the isolated-transistor circuit in all eight orientations. It is not one of the seven release
gates and had not run since October 23. Two application faults were found, both present in 0.23.1 and 0.24.0.

- **Transistor form.** Extraction rewrote standard transistors from `M` to `X` but an `M`-form schematic was left alone.
- **Taps.** The November 7 grouping check compared the IHP extraction with Magic, which reads named taps as wire. Every
  correct circuit with standard transistors and named taps failed, including Studio schematics.

[The repaired run](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/53162408477) at
`d9b55f6b3be3e7cb79583d7de51207581cd6aadc` passed every step: coils, isolation boxes, the isolated transistor in eight
orientations, repeated isolated bodies, varactors, three NPN families, top-metal vias and mixed layouts, with their
deliberate faults detected. Separate local runs covered a tap between two external pins, a series circuit with an
internal node and a PMOS pair with eight well taps. Wrong finger counts are still rejected in each. Local runs used an
older KLayout without the public DRC decks.

This restores documented behavior. It adds no device envelope, density, installed or fabrication acceptance.
**Next check:** the seven gates on the 0.24.1 `main` commit, and this IHP check on the same commit.

Chunk 7 remains estimated at 74% with low confidence (55–82%). Chunk 12 remains pending. Other chunk estimates carry forward.

## January 1, 2027 — 0.24.0 published by maintainer decision

The maintainer chose to publish [v0.24.0](https://github.com/jonahsaunders/IC-Design-Studio/releases/tag/v0.24.0)
from `34b27e73ad8c66250a4bd4dbf89310101e504abb`, unsigned and without consumer observations. The seven hosted gates passed.
[H1](../tasks/H1.md) is **not complete**: the [hands-on checklist](ACCEPTANCE_0.24.0.md) is still open for these files, so
work that needs H1 should not treat publication as acceptance.

Chunk 7 remains estimated at 74% with low confidence (55–82%). Chunk 12 remains pending. Other chunk estimates carry forward.

## January 1, 2027 — 0.24.0 draft passed the hosted gates

[Release run 51813786057](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/51813786057)
passed all seven gates on main `34b27e73ad8c66250a4bd4dbf89310101e504abb` and staged a 27-file draft.
Earlier 0.24.0 attempts stopped before a draft.

- **Checked again.** The Setup, portable and Linux packages were downloaded from the draft. Their SHA-256 values match,
  and the three Linux parts join to the recorded archive. GitHub's digests match the checksum list for all 26 listed files.
  The packages were not launched in this check.
- **Signing.** The Windows files are unsigned. The decision is open.
- **Acceptance form.** In a source rehearsal on a virtual display, reopening the form in the same directory replaced a
  saved result with a blank report. The [handoff](ACCEPTANCE_0.24.0.md) works around this. A repair belongs in a later version
  because it would change the candidate.
- **SKY130A files.** The packaged process has no Magic or Netgen files, so the analog and physical tasks need the prepared
  adapter. A fresh preparation gave the manifest recorded by the release run.
- **Next check.** Decide on signing, then run [H1](../tasks/H1.md) on one consumer Windows PC and one Ubuntu desktop.
  No consumer observation exists yet. The run receipt expires on 2027-03-25.

No device, process or downstream acceptance is added. Chunk 7 remains estimated at 74% with low confidence (55–82%).
Chunk 12 remains pending. Other chunk estimates carry forward.

## December 23, 2026 — Faster repair previews on large layouts

This branch follows the V3 work below and is separate from the candidate. A review now keeps one contact graph
and updates it for the edited copy, instead of building it four to six times. On the 13,426-shape amplifier and one
Linux host, a spacing preview went from 11.1 to 5.8 s and an open-net preview from 15.2 to 6.7 s. Preview, connectivity and
complete findings were byte-identical to the old source on four seeded layouts. Tests compare the shared graph with a new one after joins,
splits, reordering, other rules, hierarchy and refused edits. No check was removed.

Chunk 7 remains estimated at 74% with low confidence (55–82%). Other chunk estimates carry forward.

## December 23, 2026 — V3 source work: repaired layouts checked with real tools

This branch follows the D3 work below and is separate from the candidate.

- **Verified on one Ubuntu host from source.** The desktop repaired a 70 nm spacing error and a 600 nm cut on
  the SKY130A inverter and on the generated two-stage amplifier, which has 13,426 shapes. Magic 8.3.684 and Netgen 1.5.300
  checked the clean, faulty, repaired, undone and redone layout, 20 runs in all. Each gave the expected
  DRC and LVS result. The [result](validation/repair-verification-2026-12-23.json) names the exact streams.
- **Second reader.** KLayout measured the spacing and the broken connection from the saved streams. It found no
  change outside the seeded fault and the previewed repair. The extracted devices match the clean layout.
- **Challenges.** The [checker](REPAIR_VERIFICATION.md) refuses a removed report, a changed input and a clean result in place
  of the fault. Fixture tests cover forged reports, other tools, extra geometry and incomplete repairs.
- **Speed.** A repair preview on the amplifier took about 8 to 14 seconds in the source tests.
- **Not run.** The same author wrote the repair and this check, so an independent worker still has to repeat it. Installed
  Windows and Linux applications, hand-drawn layouts and several simultaneous faults are open.

Chunk 7 remains estimated at 74% with low confidence (55–82%). Other chunk estimates carry forward.

## December 23, 2026 — D3 source work: exact cells in the timing review

This branch follows the D2 work below and is separate from the candidate.

- **Generated fixture.** The review window separates two flip-flops of one type once a routed DEF
  or saved map of the same run is loaded. A renamed block stays a list of possible cells. Edited maps,
  another run's DEF and missing files are refused, and any earlier map is dropped.
- **Review unchanged.** The map never enters the review. The report stays byte-identical, and a map cannot
  unlock a blocked handoff. Rechecking drops the map.
- **Archive.** All nine corners and 350 stages of the recorded 10 ns run open without an exact cell, because
  that archive holds no placements.
- **Separate repair.** Selecting a stage after a pin left the pin marker on the layout. It now clears.
- **Not run.** No real routed UART has been located, there is no second routed design, and the time comparison with
  OpenROAD has not started. All three need the `GDS_logs` artifact described below or a new build.

Chunk 7 remains estimated at 74% with low confidence (55–82%). Other chunk estimates carry forward.

## December 23, 2026 — D2 source work: placements from a routed DEF

This branch follows the A3 work below and is separate from the candidate.

- **Reader.** `icstudio/timing_placements.py` turns a routed DEF into the D1 map. The DEF must sit
  beside byte-identical copies of the reviewed stream, netlist and commit record, or be in the receipt.
  Every mapped cell must appear once in the final stream at its routed position and orientation.
- **Fixture result.** KLayout's own DEF reader agrees on all eight orientations. Two instances of the
  same flip-flop resolve to different places. Other runs, wrong units, edits and missing files are refused.
- **Parser check on public data.** The Efabless `user_proj_example` layout holds 487,167 components.
  The stream confirmed all 1,464 signal cells. Its files were not bound to a run, so this is no
  timing or process evidence.
- **D2 blocker, narrowed.** The pinned build action uploads `runs/wokwi/*` as `GDS_logs`, and LibreLane
  3.0.14 saves `final/def/<top>.def` there. That artifact of run 48894306733 exists, is 11.9 MB and
  expires on March 11, 2027. It has not been opened, because this host cannot reach the artifact
  store. No real UART timing step is located yet.
- **Limit.** Two cells of the same type with swapped names in the DEF pass the geometry check.
  Only the match to the reviewed run guards against that.
- **Separate repair.** The DEF preview placed `FE` and `FW` pins on the wrong side. It now agrees with
  KLayout in every orientation.

To make a map on a computer that has both artifacts, run
`python -m icstudio.timing_placements review.json <studio-uart-review folder> <GDS_logs>/runs/wokwi/final/def/<top>.def map.json`.

Chunk 7 remains estimated at 74% with low confidence (55–82%). Other chunk estimates carry forward.

## December 23, 2026 — A3 source work: recheck one margin after an edit

This branch follows the D1, S2 and R1 work below and is separate from the candidate.

- **Verified on one Linux host.** A matrix point opens its measured net in the live design. After
  a manual edit, Studio runs the same test and condition again and compares the two margins.
  Release ngspice-47 ran the desktop workflow on the inverter example: a wider inverter fixed the
  slowest load, a narrower one was reported as worse, and both survived reopening the project.
- **Refusals.** A changed load, supply, analysis, limit, model, engine, tool or Studio version is
  reported as not comparable. An edit made while the recheck runs is stated.
- **Extracted layouts.** On the SKY130A inverter with pinned Magic 8.3.684, Netgen 1.5.300 and ngspice-46,
  a 70 nm gap was reported as a fixed DRC check. A 6 × 3 µm plate on the output was reported
  as a 3.0 ps lower post-layout delay margin with an unchanged schematic margin.
- **Not run.** A4 still needs an amplifier edit through the full plan by an independent worker.
  A2 needs a saved amplifier run.

Chunk 7 remains estimated at 74% with low confidence (55–82%). Other chunk estimates carry forward.

## December 23, 2026 — Work after the 0.24.0 candidate: D1, S2 and R1

This branch is separate from the candidate, experimental
`0b23272752bf69564e5f6a4368bfcdf5538736b6`. [The physical gate](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/51384061994)
passed all nine stages and the detector desktop test on `8b5e45fd2a873879986cad7ee7a7595c2ca3c5bd`.
Later commits changed tests, two lesson targets, documents and the nightly workflow.
That run is not one of the seven gates on a `main` candidate.

- **D1.** Timing steps resolve to one instance only with a version 1 placement map that names
  the same build and agrees with the reported cell, terminal and final stream. The archived
  `_121_/D` and `_125_/D` steps stay approximate, because that archive has no such map.
- **D2 blocker.** The next input is the routed DEF of the same build, with its checksum in the
  receipt. The artifacts of UART run 48894306733 could not be opened from this host, so
  whether one was kept is unverified. The section above narrows this.
- **S2.** Saved results open one exact net occurrence in the live editor. An edit or undo blocks
  the jump. Two bound files changed, and the
  [retained manifest](validation/occurrence-navigation-retained-source-2026-12-23/chunk4-manifest.json) keeps
  their accepted bytes.
- **R1.** The trial scorer is tested with synthetic records only. No participant, reference
  tool or Cadence result exists.

These are source checks on one Linux host. Chunk 7 remains estimated at 74% with low
confidence (55–82%). Other chunk estimates carry forward.

## December 23, 2026 — First complete Windows discovery on the merged candidate

[Nightly run 51395863013](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/51395863013)
tested experimental `0b23272752bf69564e5f6a4368bfcdf5538736b6`. Ubuntu passed. Windows ran 5,372 tests
with two failures and one error, so `0b232727` cannot qualify. The repairs below are source-tested on Linux
and need a new Windows run.

- **Window close.** A queued toolbar update could run after its window was deleted. It now belongs to the
  window. A regression with a queued resize fails on the old source on Linux as well.
- **Lesson view.** On a slow desktop the queued fit could replace the schematic view that a resumed lesson had
  just restored. Restoring a view now cancels queued fits. The regression delays the fit and fails on
  the old source. The Windows failure itself was not reproduced on Linux.
- **Finding source.** The December 23 finding changes stored `/` in report paths on Windows. Native paths are
  restored.

Chunk 7 remains estimated at 74% with low confidence (55–82%). Other chunk estimates carry forward.

## December 23, 2026 — Candidate gates, deck-finding repairs and repeated nets

**Candidate.** [Draft qualification 51365344451](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/51365344451)
selected experimental `c27ea616ae089fe65d58b3b8af811bb3c7036e0d`, which passed its
[source run](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/51226529275).
The physical `devices` job stopped before any check because klayout.org refused
connections for 135 seconds. That is a download failure, not a design result.
The Ubuntu package job then failed in complete core discovery. 42 engine-backed lesson
checks reported a saved run without a completion record. Their fixtures call the worker
directly and never wrote the record that the desktop run manager writes. The integrity
check was right. The fixtures now record completion after the worker succeeds. The
missing records also hid a lesson fault. `sc-dff-clock` was tuned while the lumped
estimate left its capacitors unconnected. On ngspice-47 its worked solution moved from
172.1 to 187.2 ps rise and from 124.0 to 133.1 ps fall, and no sampled sizing at the 5.8 µm width
limit met both 185 and 128 ps. The targets are now 200 and 138 ps with a similar margin.
The starter still fails at 221 and 165 ps. The
nightly workflow stages the release simulators, so it no longer skips these checks.
`c27ea616` therefore cannot qualify. Later packaging steps did not run on Ubuntu, and
publication needs a new commit on `main` with all seven gates. The work below is not
part of that commit.

**Public 0.23.1.** Its lumped post-layout estimate has the unconnected-capacitor
defect repaired on December 22. The new regression fails on the published source
`66368f8d1842439fbbef262cd4da1c4e6fed35df` and passes on `c27ea616`.

**Tasks V1, S1, A1 and L1, with source work for L2, L3 and A2.** Saved Magic, KLayout
and Netgen rows are no longer dropped when a cell, scale or row cannot be read. Magic
limits in grid units are shown in nanometres and matched to the rule layer. Basic
SKY130A width and spacing findings and single-layer opens reach the reviewed repair,
with preview, apply, undo and reopen checks. Net lookup by instance path is
available to S2. The capacitor inspector shows both endpoints and each recorded instance.
The changed `cross_probe.py` was part of the original GF180 density record, so a
[retained manifest](validation/net-lookup-retained-source-2026-12-23/chunk4-manifest.json)
keeps its accepted bytes.

On Ubuntu 24.04 the pinned Magic 8.3.684, Netgen 1.5.300, ngspice-46 `ebdaf58e` and
SKY130A package ran on inverter copies with seeded faults. A 70 nm gap, a 100 nm line
and a 600 nm cut each failed first. After the previewed repair each copy passed all
seven stages, from preflight to post-layout simulation. In two copies with several
faults, each repair cleared its own finding and left the others reported. A copy with
the whole output route removed was reconnected with clean DRC, but LVS still failed on
its stranded port label, which the preview states. These are source checks of one small
cell on one host. V3 still owns verification by an independent worker, and A2 needs a
saved amplifier run. No process, density or installed acceptance is added. Chunk 7
remains estimated at 74% with low confidence (55–82%). Other chunk estimates carry
forward.

## December 22, 2026 — Source repairs for results, editing and saving

Source review at experimental `06019f1` on Ubuntu 24.04 with Python 3.12 and
ngspice 42. Lumped post-layout estimates now attach parasitic capacitors when a
schematic has drawn wires. Before this repair they were left on floating nets,
so the estimate matched the schematic result. Reports of that estimate made in
the desktop should be rerun. Distributed RC and Magic extraction use other code
and were not affected. Other repairs cover waveform drawing, cell extraction,
instance flattening, off-grid holes, bus Verilog, save names and file access.

The complete core suite also stopped on an outdated fixture stub and 314 lesson
subtests, and four desktop scripts in the installed gate expected earlier
behavior. A non-GUI Qt application left by one test also aborted discovery after
about 775 tests. These tests now check the current behavior. Complete discovery
runs to the end with 5,338 tests, no failures and 78 skips. Project copies and
undo steps are faster, failed ngspice runs state their cause first, and the
Student Hub suite fits its original 30-second limit. Thirteen application files
changed after the original GF180 density record, so the
[retained manifest](validation/desktop-integrity-retained-source-2026-12-22/chunk4-manifest.json)
preserves their accepted bytes and recorded hashes. These are source checks on
one Linux host. Windows, hosted gates and installed packages were not run, and no
process, density or downstream acceptance is added. Chunk 7 remains estimated
at 74% with low confidence (55–82%). Other chunk estimates carry forward.

## December 12, 2026 — Parallel development plan

The [task index](../TASKS.md) splits the next SKY130A work across six independent
starting assignments. At experimental `f5a576757f3a019c4877f77e7a9cc32a943652e3`,
the [source run](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/49017092698)
passed its enabled desktop and contract jobs. The next release check is
[H1](../tasks/H1.md), a complete seven-gate run on a selected corrected SHA
and installed observations for the exact packages. Preserve SKY26e as a
reference while [D4](../tasks/D4.md) checks the intended shuttle profile.

Dates are planning targets subject to owner capacity, tools and external access.
This assignment plan changes no acceptance gate or qualification result.
Chunk 7 remains estimated at 74% with low confidence (55–82%). Chunks 8–12
remain open. The integrator records new evidence as assignments land.

## December 12, 2026 — Studio Complete candidate qualification

[Draft qualification run 48988743659](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48988743659)
selected experimental commit `af8f3b7d9c4a60f72cae6287fa27f7afe6e3c7ef` after
[PR #108](https://github.com/jonahsaunders/IC-Design-Studio/pull/108).
The [source desktop and contract checks](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48987803332)
passed on that merge. The release run found a [current probe mismatch](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48988743659/job/150678381965)
in GF180 bandgap verification and [missing settings](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48988743659/job/150678429359)
in the campaign GUI fixture. [The targeted rerun](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48989161303)
passed the Xschem comparisons and 1,152-case recovery campaign.
The full candidate also stopped at saved-result integrity in the equivalence
and Beacon Run fixtures, outdated Student Hub coverage and an omitted
ECL-2.0 license in the Docker context. [PR #109](https://github.com/jonahsaunders/IC-Design-Studio/pull/109)
tests these paths without granting release permissions. Only a new, complete seven-gate run on a corrected
commit can qualify that candidate. No installation, process or downstream
acceptance follows from a targeted rerun. Chunk 7 remains an engineering
estimate of 74% with low confidence (55–82%). Chunk 12 remains pending.

## December 12, 2026 — Studio Complete 0.24.0 preparation

The [design health and exploration branch](DESIGN_HEALTH.md) adds a separate
engineering review to experimental `af8f3b7d9c4a60f72cae6287fa27f7afe6e3c7ef`.
Local tests exercise independent project identity, four connected input benches,
the process matrix, stale results and failed requirements. Check real solver
outputs and replay the [archived amplifier](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48906192641)
and [UART](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48894306733) evidence.
[Desktop and replay checks](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48990892063)
passed at `b89b3a6a04541c9528d02ad7b9158b2b59ca934d`. Linux ran 16 actual
nominal jobs and measured ten metrics per point. The separate 108-job queue
test intercepted submission. Replay used the archived results. The next
revision adds waveform cursor indexing and optional timing of beta sessions.
The [selected release candidate](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48988743659)
requires repairs and another complete qualification before a draft can be tested.
The first failure in the release run arrived after 86 seconds including queue
time. The first [inverter job](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48988743659/job/150678375430)
passed. [Linux runtime installation](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48990022893/job/150682185320),
[the equivalence fault test](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48990022893/job/150682185678),
[student regressions](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48991232072)
and [targeted Xschem and campaign checks](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48991232129)
passed on revisions of [the repair branch](https://github.com/jonahsaunders/IC-Design-Studio/pull/109).
These jobs did not produce a testable Studio Complete installer.
Next, rerun the seven gates on a corrected frozen candidate, then use
the native observation checklist. Keep SKY 26e origin and shuttle acceptance separate.
Chunk 7 remains estimated at 74% with low confidence (55–82%). Chunk 12 and
downstream acceptance remain pending.

Baseline `7c1541a47e0fa3e5de292cac793a6d82ddfc3587` on experimental.
The [candidate checklist](STUDIO_COMPLETE_RC.md) covers a single desktop
edition. The [release guide](RELEASING.md) describes whole-package validation,
multipart delivery, review and promotion. The RC teaching example at 12 µs
measured 1.14436 V with 10 kΩ and 0.71637 V after saving and reopening the
20 kΩ variant in Windows Python 3.12. The original document digest was unchanged.
These are source measurements. Initial [PR feedback](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48984491053)
identified two desktop acceptance modules still referenced by the original
GF180 density record. The [updated historical manifest](validation/studio-complete-retained-source-2026-12-12/chunk4-manifest.json)
preserves both original files with their recorded hashes and retains the previous snapshot.

At `4064af797ecc6f9304d90c21bbda84fb3fc0e6bf`, the offscreen source
gallery ran the built-in RC worker in [0.27 s on Windows Server](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48984999804/job/150666420072)
and [0.21 s on Ubuntu](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48984999804/job/150666420285).
Timing starts with the gallery action and excludes launch, installation and human interaction.
The [Windows and Ubuntu source checks](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48984999804)
passed after retaining the historical modules. A separate local transport check
reconstructed a synthetic 2,163,544,137-byte file from three pieces with the
original SHA-256. Corrupt and missing pieces were rejected. This checks the
previous Linux archive size, without claiming a new package was built.

The candidate still needs all seven hosted gates,
native Windows and Ubuntu observations, a signing decision, and retained
post-upload digests. No production, physical LAN/VPN or shuttle acceptance
was added. The SKY 26e UART remains the lead handoff. Chunk 7 remains estimated
at 74% with low confidence (55–82%). All other chunk estimates and the process
matrix carry forward unchanged. Chunk 12 is pending.

## December 11, 2026 — Integrated project overview and desktop extraction

The lead handoff remains the one-tile SKY 26e SKY130A HD UART.
The [project overview](PROJECT_OVERVIEW.md) connects the active design,
changes since a saved version, affected test plans, simulation history,
layout windows, process assets and review. Related inventory items include
PRJ-03/07, PDK-02/19, SCH-14, LAY-12, EXP-12, WAV-03/05, RF-05,
STA-06/11 and TAP-17. These links identify the scope of this work.

### Executed physical checks

[Desktop job 150409625941](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48906192641/job/150409625941)
on `c207e53fa455be9bf49455f9d942f14614f18a75` ran the SKY130A
two-stage amplifier through Studio on Ubuntu. The matched M1/M2 edit
at 1.1 µm followed eight nominal simulations and ten comparable readings.
The ordinary desktop queue executed all **108** combinations of four
testbenches, three process corners, three temperatures and three supplies.
Every point passed the required physical stages with RC extraction and
a schematic-to-extracted comparison. The saved project reopened with
the same design digest. Each result retained its recorded file checksum.
The [desktop-rc archive](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48906192641/artifacts/16587711471)
has SHA-256 `465bacbc73da4ae9cfe4a236e14abd928f59d9f3105986a3c3c5c5d651ccfe1f`.

The [machine-readable record](validation/studio-desktop-rc-2026-12-11.json)
lists the unique test axes, exact PDK manifest, simulator and verification
tool versions, and archive identities. The grid covers operating point,
AC, noise and startup at nominal, SS and FF across 0, 27 and 85 °C and
1.62, 1.8 and 1.98 V.

This is a reference circuit in a source checkout. The separate UART
review on that first workflow timed out. Yielding to the Python worker
during UI polling kept the 40-second deadline and the original receipt
checks. A later replay passed with the archived UART build from
[48894306733](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48894306733).
It exercised timing and power comparisons and the distinction between a
port location and possible placements of a standard cell type.

### Current source checks

Source commit `08b4286fe367bce04523437cb2a45e2851c00a5d` builds on
`a9a96653064747a14d9a66b0776bef16003f8895`. The
[Windows and Ubuntu run](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48910532779)
exercises nine overview pages, the real built-in RC experiment, two
linked plots, one reversible edit, coverage and invalidation, two
project windows, merged density, and JSON review round trips.
The tests caught a deferred tab selection, a Qt signal collision when
opening a second window and a history assertion that incorrectly
expected undo to reuse a revision. The UI tests now check the full
restored document except the two history fields.

The Linux native checks use ngspice 42 and Icarus Verilog. They cover
the 50 Ω two-port fixture, controlled SAR converter faults, sampled
threshold margins and altered RF data. This ngspice build writes
`v(s_1_1)` for an S parameter. The reader accepts that form and
`s_1_1` while rejecting missing or ambiguous vectors. The
[preceding integrated run](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48909025597)
passed its Windows, Ubuntu, contract and archived UART jobs. Fourteen
focused tests also passed in a partial Windows source checkout.

The [initial independent replay](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48909556554)
reopened the retained desktop job inputs and outputs, checked all 108
result file hashes, evaluated the extracted group separately and exported
an unsigned review. A separate CLI process reproduced the facts against
the archive with `--require-extracted`. The UI replay step took about
130 seconds including application launch, result inspection, rehashing
and export. This prompted moving large group checks off the event loop.
The overview now checks captured rows in a background worker for more than
eight plan rows. Changes to the active project, queue states, pinned
comparison or waivers invalidate the cached assessment. Small reviews
still run inline.

**Verified results on the current code commit.** The five enabled jobs
passed. Each desktop ran eight overview service tests and the GUI
scenarios, followed by a 145-test regression suite with no failures.
Six were skipped on Windows and three on Ubuntu. Each reopened 2,000
history entries with two waveform loads and passed six scheduler checks.
Ubuntu also passed 12 native RF and mixed-signal tests, the repeated
eight-run matched-pair experiment, the contract suite, the archived
UART checks and the independent extraction replay.

The background evidence check on the retained amplifier took 59.67 s
while the Qt event loop handled 1,368 timer events at a requested 40 ms
interval. The complete GUI replay step, including startup, receipt checks
and export, took 80 s. A fresh CLI process read the run archive and
reproduced the desktop review. The timing sample demonstrates concurrent
event handling on this runner. It gives no bound on worst-case latency.
A separate project-switch regression discards the previous project's
pending review. The archived calculation used the earlier physical job,
so this replay made no fresh extraction or manufacturing claim.

| Current source artifact | Archive SHA-256 |
| --- | --- |
| [desktop-latency-ubuntu-24.04](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48910532779/artifacts/16587893949) | `bc17d9581ece214e2dfeeb32ae076a9abfef987af373ba075d863d8e80b3bd68` |
| [desktop-latency-windows-2022](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48910532779/artifacts/16588318175) | `27d7c939c61e0f476dd8944908a33bcfc4856088da88725c0feffe22dc427718` |
| [desktop-review](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48910532779/artifacts/16588739344) | `c03a54d979560185a898bfbd4319416d324f351cdafcae5ff678fc6dfda3e130` |
| [experimental-contract-logs](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48910532779/artifacts/16588614726) | `e6b97e0b7eb6487e2c02c0b31e5c3848b77b2a52cc37430c67165f2ad8748292` |
| [project-overview-ubuntu-24.04](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48910532779/artifacts/16588835777) | `3342ed98437b8cb8732e07814337833978d959b756284da6d151027b7f8dba28` |
| [project-overview-windows-2022](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48910532779/artifacts/16588202940) | `20e1a17857ad3540d1d52be45ebbdd9957a6131fc5b5ef98c7277e57f7bc65e4` |

### Remaining work and forecast

The new application-wide roadmap is **about 50% implemented, with high
uncertainty**. This engineering estimate reflects the connected desktop
workflows and reproducible case checks. It does not measure commercial
tool parity or the completion of chunks 1–12. The narrower engineering
workspace increment is estimated **90% complete with high uncertainty**
after closing the gap between preparing and executing the desktop
extraction queue. **Chunk 7 remains 74% complete**, low confidence,
**55–82%**. The process matrix and the other chunk estimates carry forward.
Chunk 12 is pending. No target gained external acceptance.

- Run the [installed Windows and Ubuntu checks](RELEASING.md) against
  one clean candidate. Exercise view restoration, a real desktop edit,
  physical queue, saved evidence and the retained GF180 replay on those
  installed payloads.
- Recheck live dispatch and download against an explicitly configured
  UART repository. Submission, shuttle approval and silicon correlation
  need separate authority and external evidence.
- Extend measured coverage beyond the test fixtures. Open items include
  asynchronous mixed-signal coupling, independent RF reference comparisons,
  process-specific layout and extraction signoff, larger project performance,
  and live multi-user and assistant-provider acceptance. The report hashes
  support reproduction. They do not authenticate reviewers.

The next acceptance decision depends on the installed candidate and exact
downstream handoff. An external acceptance date cannot be forecast from
these source checks.

## December 11, 2026 — Engineering workspace and SKY 26e timing review

The lead target remains one Tiny Tapeout SKY 26e tile for the SKY130A HD
UART. Work started from `1820e8e` on `experimental`. The
[engineering workspace](ENGINEERING_WORKSPACE.md) and
[UART review](TINY_TAPEOUT_HANDOFF.md#run-and-inspect-a-build-from-studio)
are accessible from Studio's menus.

**UART evidence (TAP-07–12, TAP-15–17, TAP-19–22).**
[Run 48894306733](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48894306733)
on `57fe76fe4fe7c310694b788a6997529f9494b785` passed RTL simulation, hardening,
mapped simulation and the 15 official prechecks. The [retained review](validation/sky26e-uart-paths-2026-12-11.json)
records the 10 ns constraint, 1 ns I/O budget, 35 GDS cells, all 45
required labels and three SPEFs. The detailed OpenSTA setup and hold paths
agree with the final metrics at nine process and RC combinations. The lowest
setup slack was +5.295155 ns at max SS, 100 °C and 1.60 V. The lowest hold
slack was +0.113200 ns at min FF, −40 °C and 1.95 V. Estimated total power
ranged from 136.61 to 202.77 µW across the nine reports. Those estimates
apply to the report assumptions only.

| Actions archive | SHA-256 |
| --- | --- |
| [studio-uart-summary](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48894306733/artifacts/16580270912) | `d2452713d46cb8b02cf5b695c819fd2a49b67dc89bd1c93bc84c2ad6c862999f` |
| [studio-uart-source](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48894306733/artifacts/16579058074) | `50f93d02cf36c1472b8381082f472355fcf162244c64a20448d8b8ffc36b9cf3` |
| [timing_paths](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48894306733/artifacts/16578313977) | `8152ef997b4326b13cc9e408fe9e9a73dcdc039c2775eba70cea8f667aa9615f` |
| [studio-uart-review](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48894306733/artifacts/16578024146) | `de2317c1d56e915f4470e2cbf20030c23afdac16bf95fd0b91f2e16d5c38e073` |

The verification center reopens the source and receipt, links timing stages
and GDS pins to their views and rechecks the complete handoff before export.
The hosted test reviewed the actual archived build. The separate GitHub CLI
dispatch test used a simulated API and deliberately changed remote inputs.
The user-selected remote dispatch and download still need a live end-to-end
check on a prepared project repository.

**Analog design and review (EXP-09–11, SIM-23/25, WAV-06, PEX-15, UX-01/02).**
[Source run 48899192036](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48899192036)
on `807f98b28ca52915515f98826299679d7d06337e` exercised the engineering
dock, project view restoration, a saved hidden results panel, cross-probing,
the release probe and an incomplete UART artifact. A repeat launch previously
overwrote a newly selected view. Studio now finishes pending restoration
before switching workspaces.

The Ubuntu desktop used ngspice and the SKY130A adapter revision
`9a491f0ebd51a0aa` for four nominal benches before and after changing
the input-pair length to 1.1 µm. It produced ten comparable measurements
without editing the source. Testing the follow-up edit exposed a difference
between the prepared and committed designs. The editor now preserves
the checked geometry and connectivity in one transaction. A simulated
dependency failure at point 108 left the design and queue unchanged.
The successful case prepared 108 physical inputs for the exact committed
revision and then restored the original cells with one undo. This test
intercepted the queue before worker execution. The earlier
[216 schematic-to-extracted comparisons](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48881570488)
remain separate evidence for `c818146`.

The UI also exposes grouped trial distributions and correlations,
two-port stability and delay, clocked mixed-signal crossings, verified
capacitor-pair sums and contextual assistant prompts. The numeric checks
use controlled inputs. They do not establish accuracy against a licensed
reference tool, live model behavior or a measured device.

Both hosted desktop jobs ran the 145-test suite without failures, with
six skips on Windows and three on Ubuntu. Both passed the six scheduler
checks. The seven Ubuntu contract stages passed. The [latency record](DESKTOP_RESPONSIVENESS.md#december-11-engineering-workspace-measurements)
covers source launch, 2,000 history rows, the oldest saved waveform,
25 RC edits and 25 offscreen paints. No installer speed claim follows
from this sample.

| Source evidence | SHA-256 |
| --- | --- |
| [desktop-latency-windows-2022](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48899192036/artifacts/16580919095) | `97bdf964f5b38279d95245169c4e9158766a3e30c0de75a526a43a5730cf16e6` |
| [desktop-latency-ubuntu-24.04](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48899192036/artifacts/16580604869) | `c0e3355f05a775c2c14c9f5e4b6078b666617fa143fd7f45378907a011e4ab47` |
| [experimental-contract-logs](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48899192036/artifacts/16580419930) | `009d5524b7c789540ae521ae700e2ebc57b33c4c4cf4db6aae3006757eb2e994` |

**GF180 density (chunk 4).** [Hosted run 48883449156](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48883449156)
on `2ff6804` completed after the previous snapshot. In both C and D,
counter, UART and APB reproduced 911, 2,123 and 2,119 fill squares,
respectively. All six completed the geometry, connectivity, extracted
timing and equivalence checks and rejected their deliberate faults.
The [replay record and artifact](GF180_BLOCK_FILL.md#december-11-hosted-result)
use the locked hosted Linux runtime `7ee41be3`. The installed replay with
`3f427577` remains open. WSL denied access on the development host.

**Open checks and estimates.** The engineering workspace increment is
estimated **85% complete with high uncertainty**. Chunk 7 remains at
**74%** with low confidence and a **55–82%** range. Other process estimates
carry forward. These are engineering estimates, independent of formal
acceptance. No process has been promoted. Chunk 12 remains pending.

- Run the [installed release checks](RELEASING.md) on the same candidate
  for Windows and Ubuntu. Exercise the desktop's new release probe and
  full extracted amplifier queue, including retained baseline comparisons.
- Repeat the [integrated GF180 replay](GF180_BLOCK_FILL.md#replay-the-integrated-application)
  with the original installed payload and retain the independent native
  deck, macro and installation evidence.
- On the exact SKY 26e project, verify the dispatch, downloaded package
  identity and full handoff. Submission and written shuttle acceptance
  remain separate decisions. There is no supported acceptance date.

## December 11, 2026 — Experimental design iteration and physical evidence

The lead handoff remains the SKY130A HD UART on one Tiny Tapeout SKY 26e
tile. This work started from `cc01333` on `experimental`. The
[desktop workflow](ANALOG_WORKSPACE.md#workspaces-and-design-review)
and [artifact review](TINY_TAPEOUT_HANDOFF.md#review-downloaded-results-in-studio)
are available through Studio.

**Desktop and analog iteration (SIM-23/25, EXP-03/08/09/16, WAV-06, UX-01/02).**
Completed jobs have input and result checksums. Restore checks the project,
settings, revision and waveform data before displaying a trace. The matrix
keeps omitted baseline points visible. Qt and ngspice applied a 42 fF
trial to the 10/20/40 fF paired sweep, checked all four points against the
original group and undid the edit. Windows and Ubuntu reopened 2,000 runs
with two waveform reads and read just one more on selecting the oldest run.
This measures file reads. Wall-clock responsiveness still needs benchmarking.

On `3f33194`, the [Windows and Ubuntu source jobs](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48887522984)
each ran a 100-test suite with no failures. Six tests were skipped on
Windows and three on Linux. Both passed the six scheduler lifecycle checks.
The seven Ubuntu contract groups passed, including physical checks,
device coverage, packaging and runtime release contracts.

**Digital handoff (TAP-01–04, TAP-07–12, TAP-15–17, TAP-19–22).**
The first gate-level attempt exposed a supply connection error in the
testbench. The [first complete timing report](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48882739335)
had negative setup slack. Post-route repairs improved timing but
[63 slew violations remained](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48884950214).
The editable example now sizes its timer from the divider. Icarus compared
it with the original for all 256 bytes and randomized reset/send sequences
at divisors 1, 3, 4 and 9. Existing designs retain their RTL.

[Run 48887015062](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48887015062)
on `7f8766540d672fa6f66fce7cd23d9e23993d1599` passed the RTL and mapped pin
tests, pinned hardening, all 15 official prechecks and Studio's
[final review](validation/sky26e-uart-review-2026-12-11.json).
KLayout read 35 cells, the 161 × 111.52 µm boundary and all 45 required
labels. Three SPEF files covered nine timing combinations at 10 ns and
a 1 ns I/O budget. Worst setup was +5.295 ns and hold was +0.113 ns.
Recorded DRC, LVS, route, antenna, power grid, fanout, capacitance and
slew counts were zero. Studio also refused the earlier evidence when an
unavailable package feed prevented gate-level simulation.

| Retained workflow artifact | SHA-256 of Actions download |
| --- | --- |
| [studio-uart-source](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48887015062/artifacts/16573873292) | `621be66d84fc0922b723930bbfd4b720dc6d11832277a402373dce9130cda741` |
| [studio-uart-review](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48887015062/artifacts/16573474741) | `d1598ab68a547948cd5d288e89743b8379cf57234bb945add54ff8862fed7e67` |
| [studio-uart-summary](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48887015062/artifacts/16573394874) | `74c4fb6b3dae2f0a7bb396d0375e9fbdb1088a46dad87cdc473ec9f923d92d85` |

**Two-stage SKY130A reference (PEX-15).** [Run 48881570488](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48881570488)
on `c818146` passed DRC, LVS and RC extraction before and after changing
the matched input pair from 1 to 1.1 µm. It passed 108 schematic-to-extracted
comparisons per phase across operating point, AC, noise and startup.
The [full archive](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48881570488/artifacts/16575386896)
has SHA-256 `99c5c4c000ec431dc92134e8cc305748f5ec5782b3a84ea0e456c74b95f279bb`.
After upload, [the independent reader](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48887522984/attempts/2)
verified both 108-point matrices, including physical files, waveform hashes
and measurement comparisons. The [saved comparison](validation/sky130-amplifier-review-2026-12-11.json)
records ten metrics in each phase. The largest absolute phase margin
change from schematic to extracted results was 2.05° before the edit and
2.04° after it.

**GF180 density (chunk 4).** The [retained manifest](validation/desktop-review-retained-source-2026-12-11/chunk4-manifest.json)
adds eight original source files, including the five missing on the
integrated branch. The historical check verifies all 370 source hashes
against the October record and lists every discrepancy on failure. The
original runtime archive matched SHA-256 `3f4275776fcb73d658265577dd0f5840171b5711fdb21cd1e675ed80a13c9f38`.
WSL denied access on this host. The separate [hosted replay](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48883449156)
on `2ff6804` uses a different locked runtime (`7ee41be3`).
The hosted six-case diagnostic was still running at this snapshot.
Next, run [the installed replay](GF180_BLOCK_FILL.md#replay-the-integrated-application)
with the original payload, then repeat the independent native-deck, macro
and installation checks. The historical reference gate stays unchanged.

**Forecast and remaining gates.** The scoped iteration and handoff work
is estimated **85% complete with high uncertainty**. Chunk 7 remains an
engineering estimate of **74%** (low confidence, **55–82%**). All other
process estimates carry forward. These estimates are separate from
verified acceptance. Chunk 12 remains pending. Replay the exact candidate
on installed Windows and Ubuntu builds, retain the final package and
reports, and obtain written acceptance for the exact submitted design
and process. No shuttle submission was made. There is no supported
manufacturing acceptance date.

**December 3, 2026 — Experimental branch integration.** The Student Hub labs
(`3703f4f`) and analog iteration and PDK porting (`40ca9d6`) share the
experimental target. Both PR heads passed the Windows and Ubuntu GUI jobs
and the macOS measurement review. Both hosted contract runs failed the GF180
density source binding. They reported `layout_3d.py` on the Student Hub head
and `analysis_plan.py` on the analog head. The existing density evidence
remains tied to its recorded revision. Rerun the locked GF180 density
qualification against the integrated source to establish fresh evidence.
The estimates below carry forward.
[Student Hub CI](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/46899709708) · [Analog CI](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/46900980895)

**December 2, 2026 — Student and instructor review of the instrument labs
(EDU-01, EDU-02, EDU-05, EDU-06, EDU-10).** On draft base `5b0e57b`,
Challenge mode states measurable targets and Guided mode starts from a
prediction and a baseline. The RTL benches report named measurements and
check restart, exact qualification latency and stalled decimation. The
physical checks require residual extracted coupling and matched EM fixture
settings. The instructor guide pairs each measured artifact with a reasoning
question. The three local model and guide checks passed. Interactive desktop
and live openEMS acceptance are still pending. Qualification remains an
estimated 85% with medium uncertainty.

**December 2, 2026 — Student Hub instrument design labs (EDU-01, EDU-02,
EDU-05, EDU-06, EDU-10).** On experimental base `939b0f9`, five lessons
connect VGA tone analysis, input hysteresis and debounce, a one-bit converter,
layout-coupled ADC errors, and an EM-derived spiral filter. Two local numerical
tests cover aperture-dependent codes and the filter response. On PR head
`5b0e57b`, all six instrument checks passed on Ubuntu with native Icarus. Five
passed on Windows, where Icarus was unavailable. The larger contract suite
still reports the pre-existing GF180 density source mismatch for
`layout_3d.py`. Interactive lessons and a live openEMS solve are still pending.
This lesson pass is estimated 85% complete with medium uncertainty. Process
acceptance estimates carry forward.
[Hosted source feedback](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/46897953808)

**December 2, 2026 — Analog iteration and schematic PDK porting.** From
experimental base `939b0f9`, Simulation Setup and the test matrix support
isolated tuning, baseline overlays and undoable application of a trial.
Cartesian and paired sweeps retain per-axis values. A selected schematic
terminal can serve as a two-port loop probe. The GF180MCU-C matched-pair
fixture records and replays process and mismatch trials. The PDK switcher
previews device and corner mappings and can open the resulting project copy.
Coverage includes EXP-03, EXP-05, EXP-09, SIM-09, WAV-06 and PDK-03.

Windows verification passed 106 regression tests and two Qt desktop checks.
With ngspice, the SKY130A two-stage amplifier measured 4.643 MHz unity
crossing and 58.73° phase margin. The 60° requirement correctly failed.
The GF180 fixture completed 204 trials plus three worst-seed replays. Its
128 mismatch-only trials measured 2.583 mV offset sigma against a 2.446 mV
first-order estimate. A SKY130A inverter and its GF180MCU-C port passed
their DC output-level checks. [Recorded statistical results](validation/analog-iteration-2026-12-02.json)

Engineering estimate for this workflow increment is **90% complete, medium
uncertainty**. Remaining qualification includes native macOS keyboard and
VoiceOver checks and representative ports across the other process pairs.
The evidence covers schematic simulation on these fixtures. Overall release
and tapeout estimates retain their previously recorded scope.

**November 29, 2026 — 3D layout viewer second pass (LAY-23).** On experimental
base `7dbe902`, the viewer groups camera presets, exposes keyboard navigation,
and gives the layer stack a hideable inspector. Camera framing persists during
display edits and refreshes of the same region. Fit uses visible geometry.
The viewport reports stale crops and preserves the camera on renderer fallback.

All eight geometry tests passed. The focused desktop check passed on Windows
with native OpenGL and Qt's offscreen software preview. It covers PNG export,
keyboard navigation, a synthetic pinch gesture, layer controls, and a bounded
million-instance crop. This viewer pass is estimated 95% complete with medium
uncertainty pending physical trackpad and VoiceOver checks on macOS. Process
acceptance estimates carry forward.

Integration check for `ace9f91`: the Windows and Ubuntu GUI jobs passed. Both
contract jobs reported that `icstudio/layout_3d.py` changed since GF180 density
acceptance. The retained acceptance applies to its recorded source revision.
[Source feedback run](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/46305324615)

**November 29, 2026 — Project instructions and local agent connection (AID-11, AID-12, AID-13).**
On experimental base `7dbe902`, saved projects can provide an editable
`AGENTS.md` to Studio's assistant, reviewers, and authenticated loopback MCP
clients. External agents can inspect the active cell, trace nets, open the
native schematic edit review, queue saved interactive test plans, and read
the resulting measurements. The connection is tied to the open project.
A changed instruction file requires scheduled reviews to be rearmed.

The Windows source check compiled the edited Python modules and tests. Three
focused tests passed for Markdown validation, MCP protocol messages, and
connection authorization. The initial Ubuntu assistant suite also passed the
live connection, preview, apply and undo, and a built-in simulation. Windows
found a CRLF discrepancy between rendered and sent instructions. The reader
now normalizes Markdown line endings, with local verification and hosted
retests for the editor and bridge. This increment is estimated 90% complete
with medium uncertainty pending the hosted retests and a Codex or Claude
Code session. It does not close a numbered
tapeout qualification gate. [Assistant guide](AI_ASSISTANT.md#connect-codex-or-claude-code)

**November 29, 2026 — Student Hub converter paths (EDU-01, EDU-02, EDU-05, EDU-06, EDU-10).** On experimental base `7dbe902`, five shared schematics add 15 milestones for PWM and resistor-string DACs, dual-slope and flash ADCs, and a 3+3 segmented current-steering DAC. The guides connect each prediction to a waveform, an editable control, a worked repair, and a measured handoff. The Windows source check used the installed ngspice shared library through a local batch adapter. All 15 starter faults were rejected, all 15 repaired stages passed the saved-run grader, and an earlier design could not reuse a repaired run. Existing learning-path and reasoning checks passed. Desktop walkthrough and packaged-executable coverage are pending.

**November 29, 2026 — Experimental branch integration.** The Student Hub, project investigations and simulation setup changes share one test-plan implementation. The merged tracker preserves all three workstreams. An Icarus regression reproduced and fixed an arcade grading mismatch between the template name and the game key printed by the reference bench. All eight games now pass their cumulative repair tests on Windows while unfinished checkpoints still fail. The toggle-count bench uses explicit eight-bit XOR signals for its population count. The fixed-point PI bench compares against its real-valued reference and captures the digital DUT signals for the waveform viewer. The native system-path regression passed with the repaired designs and rejected its starter faults. This is application evidence. The process acceptance estimates below carry forward.

**November 29, 2026 — Second teaching pass for the Student Hub design paths
(EDU-01, EDU-02, EDU-05, EDU-06, EDU-10).** On draft base `252680b`, all
156 new milestones now have separately authored principles, predictions
and evidence prompts. Guided steps expose the test method and keep the
worked repair in Show solution. Analytical lessons retain the opening
readings for comparison in the guide and in the reflection review. The
ADC and PVT results show acquisition error and the 45° target respectively.
The comparator, buck, SRAM and generated-clock fixtures expose the
intermediate quantities needed to explain their verdicts.

Focused Windows source checks cover all authored prompts, the existing
learning paths, worked settings, the ADC aperture, and timing coverage.
The teaching pass is estimated 95% complete with medium uncertainty
pending native desktop interaction. No local simulations were launched.
These checks do not close a numbered qualification gate.

**November 29, 2026 — Ten Student Hub design workshops (EDU-01, EDU-02,
EDU-05, EDU-06, EDU-10).** On draft base `494048f`, 40 milestones add a VGA
scope and tile renderer, a UART level editor, game-synchronized audio, a
sensor DMA, 6T SRAM, comparator trim, buck conversion, related-clock
constraints, and a reproducible teaching handoff. The archive exercise
exports and rereads GDS, pins, constraints and checksummed fixture evidence.

Source checks covered all 20 analytical worked examples, course entry and
progression, archive integrity, and generated constraints. Icarus compiled
all 25 cumulative RTL variants for hardware and bench entry points without
running them. No local simulations were launched. The instructional
implementation is estimated 90% complete, with medium uncertainty pending
runtime benches and native desktop verification. The teaching archive does
not change a numbered qualification gate. See the
[design workshops guide](STUDENT_DESIGN_WORKSHOPS.md).

**November 29, 2026 — Original VGA Arcade games (EDU-01, EDU-02,
EDU-05, EDU-06, UX-02).** On draft base `79a7105`, eight editable VGA games
and 32 Student Hub milestones share a TinyVGA wrapper, a synchronized
Gamepad input path, and small per-game reference benches. A Student Hub
launcher opens a finished project independently of the graded lesson.

Source checks covered course progression, the Playground source handoff,
and all five versions of each game with compile-only Icarus. No local
simulations were launched. The instructional implementation is estimated
90% complete, with medium uncertainty pending execution of the game
benches and a full-input Playground playtest. This update does not close
a numbered qualification gate. See the [VGA Arcade guide](STUDENT_VGA_ARCADE.md).

**November 29, 2026 — Ten system design paths in Student Hub (EDU-01,
EDU-02, EDU-05, EDU-06, EDU-10).** On draft base `b71bbcf`, 40 milestones
add scan test, logic analysis, protected memory, a programmable controller,
switching activity, UART bring-up, fixed-point plant control, clock jitter,
RF image rejection, and package interconnect. Twenty-one milestones use
editable RTL plus a reference bench. Nineteen run bounded measurements
inside the guide and retain settings across lessons in a shared workspace.

Source checks cover path progression, the reference benches, and all
nineteen analytical worked examples. Icarus compiled the starter and
repaired RTL for all 21 milestones without running them. The instructional
implementation is estimated 90% complete, with medium uncertainty pending
RTL runtime checks and native desktop interaction. No local simulator runs
were launched and no numbered qualification gate changed. See the
[system design path guide](STUDENT_SYSTEM_PATHS.md).

**November 29, 2026 — Eight extended Student Hub paths (EDU-01, EDU-02,
EDU-05, EDU-06, EDU-10).** On draft base `d922484`, 32 milestones add
dual-clock FIFO design, RTL verification, sensor interfaces, power-rail
behavior, anti-aliasing and decimation, chip I/O, Kelvin sense routing,
and RF matching. Twenty-three milestones use bounded analytical
fixtures inside the guide. Nine use small RTL fixtures and a reference
bench on demand. The shared experimental workspaces retain settings
between lessons.

Targeted source checks cover path progression and all analytical worked
examples. Icarus elaborated both versions of each RTL fixture without
running a simulation. No local simulator runs were launched
for this update. The instructional implementation is estimated 90%
complete with medium uncertainty until the nine RTL runtime checks and
native desktop interaction are exercised on this candidate. This update
does not close a numbered qualification gate. See the
[extended path guide](STUDENT_EXTENDED_PATHS.md).

**November 29, 2026 — Student Hub design sequences (EDU-01, EDU-02,
EDU-05, EDU-06, EDU-10).** On experimental base `c6a3211`, three Digital
paths add ten lessons covering ready/valid streams and clock crossings,
register peripherals, and UART implementation. Mixed Signal adds a
two-transient SAR sample-and-hold characterization, and Analog design
projects adds a six-case SKY130 amplifier compensation comparison. Each new
simulator sequence runs one case at a time.

Native Icarus rejected the seven RTL starters and the saved-run checker
accepted every worked repair. Source checks covered curriculum progression,
transient deck generation, spectrum calculations and experiment run counts.
The instructional implementation is estimated 90% complete, with medium
uncertainty until the revised ngspice labs and the complete UART desktop
path run against this candidate. This update does not close an existing
qualification gate. See the [design sequence guide](STUDENT_DESIGN_SEQUENCES.md).

**November 29, 2026 — Second Apple HIG pass for project investigations (UX-02, UX-10, EXP-01).**
Starting from PR #98 at `1f667c3`, the workspace now opens directly from the
assistant and identifies the pinned cell and revision. Cell review prioritizes
failures and shows the measured value, limit and saved run together. Window-modal
previews identify the action, recipients and scope. Reviewers and procedures
show progress in the originating investigation. Text scales to 200% and the
workspace remembers the setting. The [guide](AI_ASSISTANT.md#review-a-cell-and-trace-a-finding)
shows the real first-pass Banba startup measurement. Design references include
[Apple’s accessibility guidance](https://developer.apple.com/design/human-interface-guidelines/accessibility),
[sheets](https://developer.apple.com/design/human-interface-guidelines/sheets) and
[progress indicators](https://developer.apple.com/design/human-interface-guidelines/progress-indicators).

Thirty focused Windows source and offscreen Qt tests passed, including keyboard
confirmation and cancellation, excerpt validation, focus and selection after a
refresh, persistent text sizing, and the six-case ngspice procedure. The Qt
render was inspected in light and dark appearance, at a 480-pixel window width
and with 200% text. Engineering estimate for this scoped UI pass is 100% in
source. Native macOS and VoiceOver interaction remain unverified. The next
manual check is to open a failed measurement on macOS, navigate its evidence
with VoiceOver, then cancel and confirm a review sheet from the keyboard.

**November 29, 2026 — Project AI Assistant workflows (UX-02, UX-10, EXP-01).**
On experimental investigation base `a331514`, the desktop now saves named
conversations with evidence, previews multi-device schematic changes with ERC,
reviews cell findings and coverage, creates investigation design branches,
runs named simulation procedures and delegates revision-bound reviews to
independently configured models. The [assistant guide](AI_ASSISTANT.md#keep-an-investigation-with-the-project)
includes the desktop commands and a GF180 Banba characterization walkthrough.

Twenty-seven focused Windows source and offscreen desktop tests passed. The
Banba procedure ran six real ngspice jobs and checked startup peak, endpoint
line sensitivity and temperature drift. The desktop tests reopened a failed
RC requirement, verified a real Git branch against the originating design,
and checked that two background reviews returned to the original conversation.
The dedicated assistant checks passed on hosted Ubuntu and Windows at
`cee1de4`, including authenticated webhook dispatch to two model profiles.
The broader contracts still report the existing GF180 density acceptance
mismatch for `annotations.py`. Procedure results retain each job ID and its
recorded measurements. Notification transport was tested with
a controlled reply. Live provider accounts, delivery to a physical phone
and packaged desktop acceptance remain open. The six requested workflows
are estimated 100% implemented for experimental source.

**November 29, 2026 — AI Assistant investigations (UX-02, UX-10, EXP-01).**
On experimental base `c6a3211`, the assistant links recorded measurements to
their saved traces and devices, follows a net or instance through the pinned
hierarchy, and returns a one-change experiment to the original conversation.
The [user guide](AI_ASSISTANT.md#walk-through-a-startup-failure) walks through
the first-pass GF180 Banba startup check.

Fourteen focused Windows source and offscreen Qt tests passed, including
ngspice 46 startup at 27 and 85 °C, a cursor on the measured peak, a visit to
`XDUT/XSTART`, and a reopened RC baseline/variant overlay. At 27 °C this
runtime measured a 2.72424 V peak against the 0.75 V limit. The ngspice 42
reference records 2.71929 V. The dedicated assistant checks passed on hosted
Ubuntu and Windows at `025328b`. Cases requiring ngspice depend on runner
availability. The repository-wide contracts still report the previously
recorded GF180 density acceptance mismatch for `annotations.py`.
Implementation of these three assistant features is estimated 100% complete
for experimental source. Packaged desktop acceptance remains open.

**November 29, 2026 — Timing, sweep and revision review (EXP-01, SIM-16, WAV-04/08).** The [measurement workflows](CALCULATOR_WORKFLOWS.md#set-up-and-review-a-measurement) extend `721ab5e` with graphical thresholds and retained crossing markers, scalar reductions with point coverage, baseline/candidate comparison and reusable CSV mappings. The desktop regression exercised two schematic picks, a reopened timing definition, eleven real ngspice points across two revisions, one unrun load/temperature condition and a reordered AC export. The focused regression suite passed 135 tests on Windows. These are Studio workflow checks against original examples. Full IC 25.1 feature parity and process qualification require separate evidence. The process estimates below carry forward.

**November 29, 2026 — Calculator workflows for designers moving from ViVA IC 25.1.** The [task coverage table](CALCULATOR_WORKFLOWS.md#calculator-task-coverage) describes 147 registered Studio functions, expression entry, saved-test outputs, waveform families, portable file inputs and the batch runner. Acceptance here is the ability to perform the task. The follow-on from `12a1e58` adds empirical BER, rectangular eye-mask checks and waveform grouping. All 88 focused tests passed. A Windows Qt desktop run opened the calculator from the fixture history, saved an output, compared runs, and displayed a sweep and eye diagram using real ngspice 46 results. Full function coverage across the IC 25.1 release is unverified. The linked table records open workflows. Hosted source feedback on `12a1e58` exposed historical GF180 source hash mismatches. Sixteen original files from the recorded acceptance commit `2fe3c27` matched all sixteen recorded SHA-256 digests. The [snapshot manifest](validation/simulation-retained-source-2026-11-29/chunk4-manifest.json) binds those bytes for historical checks. This update concerns simulation usability. Existing process qualification estimates carry forward.

**November 29, 2026 — Fixture simulation setup (EXP-01, SIM-16, WAV-08).** Based on `c6a3211`, the fixture editor links a DUT to multiple saved analyses, schematic outputs, directional delays and individual PVT or design-variable points. The [inverter exercise](ANALOG_WORKSPACE.md#try-the-inverter-load-sweep) records the conditions. A Windows Qt offscreen desktop run created a fixture, ran ngspice 46, inspected both crossing markers and overlaid a selected 40 fF point with nominal. All 42 focused source and Qt tests passed. The generic 20 fF reference measured 17.686 ps low-to-high and 17.643 ps high-to-low. Observed designer onboarding remains open. This is simulation-workflow evidence; process acceptance estimates for chunks 1–12 carry forward.

**November 25, 2026 — Apple HIG second pass for the Student Hub analog
workbench (EDU-01–08, UX-02).** On draft base `288edda`, contextual View
and Edit commands reflect the active lesson and selection. Guide bookmarks
work with the shared version history, starter-value restoration supports Undo,
and the floating guide recovers its placement when the display layout changes.
Blank practice and screenshare have explicit return paths. The modeless
warm-up separates DC-path checks and estimates, and the annotation panel
includes selectable device readings.

Twenty Linux Qt offscreen desktop scenarios and 29 focused source tests
passed. All eight new lessons ran with ngspice 46. At 200% text size, each
warm-up and results panel stayed within its available width and exposed both
trace summaries and copyable measurements. The second-pass implementation is
estimated 100% complete for experimental engineering. Native acceptance
still needs VoiceOver, Full Keyboard Access, Increase Contrast, Retina
scaling, and two-display guide testing on macOS. The release consistency
check still flags the retained GF180 density acceptance binding for
`annotations.py`. See the [interface audit](STUDENT_HUB_AUDIT.md).

**November 25, 2026 — Student Hub workspace and bias analysis labs
(EDU-01–08, UX-02).** On draft base `764a462`, the Lesson Guide can bookmark
an editor view, save and restore named versions, reset one starter parameter,
and float to another display. The Hub includes independent blank practice
and a screenshare layout. Studio can choose schematic device annotation
fields, and eight labs add a DC-path and numerical-estimate warm-up.

Linux with ngspice 46 exercised the eight labs through the saved-run grader.
The worked examples measured about 363 kΩ output resistance and a 175 mV
body-effect shift. The common-mode loop reduced 120 mV of error to about
6 mV with the differential output preserved. The Qt offscreen probe exercised
the workflow controls and a captured operating-region annotation. The
requested implementation is estimated 100% complete for experimental
engineering. Physical multi-monitor and packaged desktop acceptance are
pending. The full release consistency check reports that `annotations.py`
differs from its retained GF180 production evidence.

**November 25, 2026 — Student Hub study tools and PLL lab (EDU-01–08,
UX-02).** On experimental base `4af9802`, the Hub shows completion XP,
15/30/60-minute plans, local setup readiness, a resume recap, and curriculum
changes. The Lesson Guide includes a persistent Compact view. A new Analog
design projects lesson grades two signed frequency steps in an editable
phase-domain PLL.

Linux source and Qt offscreen checks exercised the new study controls, progress
migration, and the saved-result lesson flow. In ngspice 46, the tuned PLL locked
in about 4.22 ms with 4.32% overshoot in both directions. The starter exceeded
the overshoot limit and failed the lock target. The seven requested additions
are estimated 100% complete for experimental engineering. Native Windows
and packaged acceptance remain pending under the [release gates](RELEASING.md).

**November 24, 2026 — Installed VGA compiler and Student Hub integration
(EDU-01–08, EXP-01, UX-02).** On experimental base `a5364497`, source revision
`53d7f3c9` rebuilt the pinned Verilator WebAssembly compiler and passed all 98
simulator tests, embedded VGA rendering, and grading for all five Beacon Run
milestones. The Windows check installed a frozen Studio shell into a fresh
per-user directory with spaces, then ran the offline packaged probe with
only Windows system directories on PATH. All eight presets passed. The
installed bundle passed compiler and source archive identity checks and
included the Educational Community License text.

The requested VGA integration and Student Hub changes are estimated 100%
complete for experimental engineering. The focused installer isolated the
VGA path from the separate physical and simulation runtimes. Complete
release packages still require the [desktop release gates](RELEASING.md).
The Windows and Ubuntu GUI groups passed. Both contract groups hit the
retained GF180 density acceptance binding for `mixed_signal.py`, already stale on `a5364497`.
See the [VGA source and install run](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/45451754338)
and [source feedback](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/45451754408).

**November 24, 2026 — Beacon Run and VGA distribution sources
(EDU-01–08, UX-02).** On draft base `6394e6b6`, five Digital world
milestones share an editable TinyVGA RTL project. The Verilog exercises cover
sync and blanking, object priority, frame-tick movement, collection, and
collision/win/restart state. Icarus checked one full 800 × 525 frame and
verified that each solution advances the corresponding cumulative test.
The VGA preview receives the same applied RTL without the testbench.

The source adds the full R3_CMC license and explicit PSP/JUNCAP attribution.
Packaging calls for a pinned source build of the Verilator WASM compiler
and verifies the compiler and its source archive before bundling. The
instructional implementation estimate is 100%. Hosted rebuild and installed
acceptance of the replacement compiler are in progress. See the
[Beacon Run guide](STUDENT_BEACON_RUN.md).

**November 24, 2026 — Student Hub bench reuse and cross-world paths
(EDU-01–08, EXP-01, UX-02).** On draft base `82748e91`, the op-amp
challenge reuses each saved source fixture, analysis, and measurement. A single
comparison job runs the reference and the assigned variant, with the DUT
substitution scoped to the second simulation. Results overlays the outputs,
marks the limits, and exports the labeled plot. Windows ngspice 46 passed all
18 checkpoints in each workflow, including six paired challenge checks per
workflow. Offscreen Qt checks covered the comparison, plot export, route picker,
and destination handoff. The three paths carry earned evidence through feedback
and compensation, sensor acquisition, and RTL-to-layout review.

Instructional implementation estimate is 100% for this scope. Hosted desktop
and contract feedback for the follow-up revision is pending. On the previous
draft revision, both desktop groups passed. Both contract groups stopped
at the retained GF180 density acceptance binding for `mixed_signal.py`,
which was already stale on experimental base `a5364497`.
See the [Student Hub paths](STUDENT_HUB.md#cross-world-paths).

**November 24, 2026 — Student Hub op-amp verification suite (EDU-01–08,
EXP-01, UX-02).** On experimental base `a5364497`, the Testbenches world adds
six characterization lessons and a three-variant diagnosis challenge. The
shared teaching model and fixtures run in either the native saved-testbench
editor or the ngspice program editor without a PDK. Windows ngspice 46 passed
all 18 checkpoints in each workflow. The loaded loop crossed unity at 1.46 MHz
with 66.7° phase margin and the input-referred noise measured 2.23 µV RMS from
10 Hz to 100 kHz. All three variants passed the nominal DC screen and reproduced
their assigned signatures. Offscreen Qt checks exercised both editor previews,
worker grading, and saved results for loop, noise, and challenge cases.

Instructional implementation estimate is 100% for this suite. Hosted source
feedback and installed application checks are pending. See the [Student testbenches guide](STUDENT_TESTBENCHES.md#build-an-op-amp-verification-suite).

**November 23, 2026 - Student Hub curriculum audit fixes (EDU-01-08,
EXP-01, UX-02).** On experimental base `22eb975`, all 136 lessons have a
follow-up practice task and concrete evidence prompts. The guide gives a
different example from the exercise solution, and predictions before running
remain optional. Tool requirements and suggested background are shown up
front, with a runnable native engine check. The Windows SAR and capstone pass
through Studio's normal launcher.

Both testbench workflows inspect the saved waveform for transition balance
and settling. The compensation lessons save measured loop comparisons, and
Standard Cells can check DFF timing brackets and independently measure
tri-state contention. These checks cover the Student Hub fixtures and
desktop flows. The formal fabrication and release gates have the same status.

**November 23, 2026 - Fourteen Student Hub engineering labs (EDU-01–08,
EXP-01, UX-02).** Experimental base `3d6165b7` now has 136 distinct lessons
across the eleven worlds. Native runs cover floating voltage, an open-drain
pull-up, two switch loads, the weak-sensor buffer, the window detector,
switched-capacitor gain, and two gm-C tuning settings. The balanced
differential fixture captures the same 0.10 V reading in the saved graphical
bench and SPICE program at 0.90 V common mode. The independent Mode 0 SPI
bench rejects the seeded short write and passes the repaired design.
Windows Icarus runs use a closed input pipe after the installed compiler
crashed with a NUL input handle.

Physical lessons connect three half-adder routes, compare Schmitt thresholds,
and measure released-bus current and driven timing. The MIM route adds
0.2727 fF instead of 1.5687 fF under the teaching coefficients. Moving the
same decoupling capacitor reduces modeled droop from 51.51 to 16.12 mV.
These are teaching models and fixture checks. The Windows desktop walkthroughs
and the illustrated catalog cover each of the fourteen added lessons.
See the [Engineering design labs](STUDENT_ENGINEERING_LABS.md).

**November 23, 2026 - Seven Standard Cells characterization lessons (EDU-01–08,
EXP-01, UX-02).** On experimental base `c817e026`, the Student Hub now lists
122 distinct lessons. The added row-integration check rejects a 1 µm gap
and offset, then verifies both rails and Metal 2/3 spacing at the aligned seam.
Native SKY130/ngspice runs measured 65.70 ps NOR rising delay at 25.4 µm,
2.72 fF effective NAND B capacitance at 73.33 ps fall delay, and mux excursions
of 24.0 mV and 49.2 mV. The four-load buffer achieved 60.41/59.80 ps with
7.5 µm total width. The XOR reached 43.80 fJ per transition with a 137.05 ps
worst arc. The DFF timing sweep found adjacent passing/failing offsets of
50/25 ps for setup and 0/−100 ps for hold at the exercise resolution.
The desktop lesson controls and the selectable D, clock, and Q sweep
waveforms were exercised on Windows. These are teaching-fixture measurements
using the lesson’s estimated metal-to-ground capacitance.
See the [Standard Cells guide](STUDENT_STANDARD_CELLS.md#row-integration-and-characterization).

**November 23, 2026 — Lesson difficulty and design targets (UX-02, EXP-01).**
On experimental base `3124ad8`, every Student Hub lesson has an authored
Easy, Medium, or Hard rating. Map and List share a difficulty filter, and
rating metadata leaves existing earned progress intact. Three Standard
Cells challenges grade footprint, loaded NAND delay, and DFF clock-to-Q
within a driver-width budget. Native ngspice 46 captured both circuit
models for all three starters and revised designs. The starter targets
failed while their logic samples passed. The revisions reached 12.8 µm
inverter width, 70.44 ps NAND fall delay at 40 fF, and 172.13/123.95 ps
DFF rise/fall delays at 40 fF with 5.5 µm combined Q driver width.
See the [Standard Cells guide](STUDENT_STANDARD_CELLS.md#design-challenges).

**November 23, 2026 — Standard Cells layout and testing (UX-02, SCH-19,
EXP-01).** On experimental base `90cefd3`, all six lessons now start
with model-linked SKY130 placement and two intentional routing gaps.
The exercises align both supply rails to a common row height and check
physical signal ports, rail continuity, width and spacing. All six layouts
were exercised through the Windows Qt placement and route controls.
The paired ngspice fixtures check 31 vectors or capture and hold samples
in each model. The layout case uses ground capacitance from the current
metal polygons and declared teaching coefficients. See the
[illustrated Standard Cells guide](STUDENT_STANDARD_CELLS.md).

**November 23, 2026 — Standard Cells lessons (UX-02, SCH-19, EXP-01).** On
experimental base `adc84d63`, the Student Hub adds INV, NAND2, NOR2, AOI21,
MUX2 and DFF lessons. Windows Qt offscreen exercised all six terminal repairs
through Properties, switched to each characterization fixture, and generated
the native SKY130 inverter layout. Its four ports and conductor connectivity
passed the physical checkpoint. Native ngspice 46 checked 26 combinational
input vectors and five rising-edge capture and hold samples. The illustrated
Hub catalog now has 112 distinct lessons. See the
[Standard Cells guide](STUDENT_STANDARD_CELLS.md).

**November 23, 2026 — Illustrated Student Hub catalog (UX-02).** The
[Student Hub guide](STUDENT_HUB.md) now covers all 106 authored lessons across
ten worlds. Windows Qt captured one actual lesson screenshot per row and
ten workflow screenshots. The help reader rendered all lesson entries and
image links. The eight inverter stages use SKY130A illustrations and are
available again for each supported PDK revision. Geometry and numerical
acceptance continue to use the evidence recorded for each individual lesson.

**November 23, 2026 — RF network and external simulation (RF-02, RF-03, RF-09,
SIM-21).** On experimental base `fb8fb58`, Studio queues one- to eight-port
small-signal sweeps, inspects S/Y/Z where defined and exports Touchstone.
Native Windows ngspice 46 matched analytical one-, two- and three-port
fixtures. The experimental ngspice PSS solver matched the driven RC
fundamental and output amplitude. The desktop also queued a captured external
ngspice deck and recovered the divider output from its archived dependency.
The next reference check is harmonic balance on a working Xyce installation.
Periodic AC/noise and general AMS need dedicated workflows and reference runs. See the [advanced simulation guide](ADVANCED_SIMULATION.md).

**November 23, 2026 — Student Hub world map (UX-02).** On experimental base
`fb8fb58`, the curriculum opens as illustrated worlds with topic routes and a
saved Map/List preference. Windows Qt offscreen checks covered keyboard focus,
lesson selection, earned progression, filtering and text scaling. The
installed Icarus compiler crashed on a standalone Verilog file, blocking the
engine-dependent Hub probe in this environment. See the [Student Hub guide](STUDENT_HUB.md).

**November 23, 2026 — Nine Student Hub Layout labs (UX-02).** On the
world-map review branch at `755855d`, the Layout curriculum now covers device
folding, body ties, matching, DAC code levels, connectivity faults, hierarchical
updates, settling, coupling and supply drop. Windows source checks exercised
the repairs and measurements, and Qt offscreen verified the shared amplifier
handoff. The GF180 process DRC/LVS checkpoints were prepared locally. Their
full execution requires Magic/Netgen in the physical runtime, which was
unavailable on this host. See the [Layout lab guide](STUDENT_LAYOUT_LABS.md).

**November 23, 2026 — Layout integration and signoff labs (UX-02).** On
world-map review base `9edb163`, nine new Layout labs cover floorplanning, pin
access, pad mapping, density, antenna, via current, isolation, spiral tuning
and GDS handoff. The shared GF180 macro reduced the measured route from a
14.57 µm metal-1 detour to an 8.5 µm two-layer route. Independent KLayout
readback detected the missing OUT label and verified its correction with the
same mask geometry and hierarchy. Windows source and Qt offscreen checks
exercised the labs and saved-project handoff. The teaching thresholds and
stream comparison provide separate evidence from process DRC, LVS and foundry
acceptance. See the [integration lab guide](STUDENT_LAYOUT_SIGNOFF.md).

**November 23, 2026 — Student Hub signal experiments (UX-02).** On review
base `6c69f3d`, eight editable lessons extend the Analog, Mixed Signal, Analog
design projects and Advanced project worlds. Windows source checks ran the
built-in solver and native ngspice, exercised starter and corrected cases, and
rejected stale or altered waveform evidence. The ramp repair recovered all
eight bins. The temperature monitor passed 15 held-out cases, with 2.23 °C
maximum error in the teaching model. Qt offscreen exercised the lesson form,
results and saved calibration. Next, run the hosted checks for the review
commit. See the [signal experiment guide](STUDENT_SIGNAL_LABS.md).

**November 23, 2026 — Student Hub knowledge-check hints (UX-02).** On
review base `b5a73f4`, all 114 authored knowledge checks, including the eight
CMOS inverter questions shared across process revisions, have four contextual
student questions and answers. Windows Qt offscreen covered keyboard reveal,
question switching and the learning record in Quick check and the Lesson Guide.
Source coverage checked every question against the authored content. Next,
verify the review commit in the hosted desktop workflow. See the
[Student Hub guide](STUDENT_HUB.md#learn-beside-the-real-editor).

**November 23, 2026 — Student Hub Ask AI (UX-02, UX-10).** On review base
`2687541`, Quick check and the Lesson Guide open the existing assistant beside
the selected question or task. Its request preview shows the authored context
and conversation. Windows Qt tests covered first-use setup, keyboard access,
explicit send and follow-ups through a local HTTP fixture. They also verified
the separation of authored context from project state and reflection drafts.
Next, verify the review commit in the hosted desktop workflow. See the
[lesson assistant guide](AI_ASSISTANT.md#ask-about-a-lesson).

**November 23, 2026 — Resisty lesson helper (UX-02).** On review base
`df9af13`, Student Hub labels its assistant entry points Ask Resisty and shows
the original waving resistor in the lesson assistant. Windows Qt offscreen
checks verified the icon, lesson title, provider setup and follow-up requests.
The avatar was checked at compact width in light and dark appearance. Next,
verify the review commit in the hosted desktop workflow. See the
[lesson assistant guide](AI_ASSISTANT.md#ask-about-a-lesson).

**November 23, 2026 — Student Hub learning modes and solutions (UX-02).**
On review base `ff763e0`, all 97 authored lessons have independent and guided
modes, with separate worked references for their checkpoints. The course
contains walkthroughs and solutions for 208 workspace checks. Windows Qt
checks verified the per-lesson preference, reveal controls, answer feedback,
and shared project and learning record. Nominal ngspice runs also verified the
op-amp and TIA examples and the 130 kΩ bias reference choice. Next, verify the
review commit in the hosted desktop workflow. See the [Student Hub guide](STUDENT_HUB.md#learn-beside-the-real-editor).

**November 23, 2026 — Student Hub step images (UX-02).** On review base
`07cb0ca`, Step by Step renders the current circuit, layout or RTL alongside
relevant editor fields, Lesson Guide controls and supported saved results.
Windows Qt offscreen rendered images for all 419 checkpoints across 97 authored
lessons using the SKY130A inverter profile for the shared inverter lessons.
A native ngspice ramp capture verified the saved ADC code-count image. The
hosted desktop run is the next check. See the [Student Hub guide](STUDENT_HUB.md#learn-beside-the-real-editor).

**November 23, 2026 — Student Hub workflow audit (UX-02).** On review base
`75fd687`, the guide now routes students to the relevant editor and run controls,
supports reviewing earlier captures from reflections, and advances successful
practice without awarding credit. Windows Qt traversed 419 checkpoints across
97 authored lessons. The usability, design-lab and inverter desktop probes
passed with native ngspice where used. Hosted desktop checks and the existing
process verification lanes remain the next acceptance evidence. See the
[workflow audit](STUDENT_HUB_AUDIT.md#november-23-2026-workflow-audit).

**November 23, 2026 — Student Hub Apple HIG review (UX-02).** On review base
`0fa0dd0`, the map supports directional keyboard navigation, clearing search
restores the prior lesson, Continue learning reopens eligible unfinished work,
and step images fit the window with explicit zoom. Guide actions follow the
lesson sequence. Windows Qt verified 419 checkpoints at 200% text in a
420-pixel guide and audited light and dark text contrast. Native macOS
accessibility and window checks remain pending. See the
[Apple HIG review](STUDENT_HUB_AUDIT.md#november-23-2026-apple-hig-review).

**November 23, 2026 — Student Hub testbench course (UX-02, EXP-01).** On
review base `c4560be`, the Testbenches world includes nine lessons across a
resistor divider, photodiode TIA, and two-stage op amp. Each lesson uses the
same editable fixture and measurement limits in the saved graphical editor
and an editable ngspice program. All 18 fixture/workflow combinations were
run with native ngspice 46 on Windows. The two workflows agreed at each
required sample. The measured checks include 0.5 V divider bias, about
99.96 kΩ TIA transimpedance at 100 Hz, and about 11,319 V/V op-amp gain at
10 Hz. Windows Qt offscreen exercised map entry, both editors, saved
commands, visual steps, and the two solutions. The nine-lesson implementation
is complete within this scope. Packaged desktop and native macOS acceptance
remain open. See the [testbench course guide](STUDENT_TESTBENCHES.md).

**November 20, 2026 — Measured width and spacing reviews (LAY-12, UX-02).**
Extending the via review at `14368c3`, the assistant can preview and apply
single-shape repairs against Studio's geometry rules. Both Student Hub fixtures
reach 200 nm, pass the exercise checker and restore their original geometry with
Undo. The existing foundry-deck and tapeout acceptance gates still apply.
See the [assistant guide](AI_ASSISTANT.md#investigate-a-layout).

**November 20, 2026 — AI layout review.** The assistant now uses Studio's
geometry and connectivity checks to explain findings and review individual via
moves. The chunk 4 manifest preserves the accepted versions of the three
affected physical-layout files byte for byte. The retained SKY130 catalog
authenticates the same original layout checker. The updated interface adds no
process-signoff qualification. [Retained sources](validation/ai-layout-retained-source-2026-11-20/chunk4-manifest.json)

**November 20, 2026 — Assistant investigations.** The schematic and test-plan
menus now open saved evidence in the assistant. The chunk 4 historical source
snapshot retains the two previously accepted interface files by their original
hashes. The existing production acceptance applies to that recorded source.

## Windows build and public release checks

**November 18, 2026.** The complete experimental tree was merged into main at
`110166600f2e47196bbf2fcc0009384027e501b4`. The local Windows installer built
from that commit has SHA-256
`0322dac8099451b7c25a174e2a21ed3579cb183dd705b0061897e14b3dcc60b0`.
The included runtime passed Windows installation checks for all four
platforms, and the packaged application passed 47 Windows checks. The rebuilt
portable ZIP measured 1,950,019,980 bytes and passed those checks after
extraction. Its corresponding source remains a separate download, and the
installer includes a copy.

Hosted attempts exposed a stale course-size assertion, tests that called the
legacy starter factory and a stale text-encoding exception. The corrected
tests cover the current curriculum, including schematic connectivity before
and after wire migration. The inverter qualification job exhausted its
45-minute outer window while the MOS finger check was still executing. The
75-minute job window preserves the existing individual step limits and all
required evidence. This work changes no process qualification.
[Source promotion](https://github.com/jonahsaunders/IC-Design-Studio/pull/81) ·
[Observed inverter timeout](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/44432231562/job/135252485940)

**November 19, 2026.** Run 44440660825 passed 40 jobs, including the Linux
release payload, the Windows package producer, and all six non-desktop
qualification groups. The Windows installed job passed its frozen digital and
installed application steps. Its archive assembly failed and the job reached
GitHub's six-hour execution limit during final diagnostics. This attempt did
not publish 0.23.1. The next run assembles the sealed Windows packages on a
fresh runner, preserves the original receipt checks, and verifies the separate
corresponding-source ZIP against the byte hash from the installation.
[Hosted Windows job](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/44440660825/job/135355433772)

**November 19, 2026.** Release run 44525971737 at `66368f8d1842439fbbef262cd4da1c4e6fed35df`
passed 41 jobs, including Windows installed acceptance and the complete Linux
release payload. The Windows release runner restored the sealed build, then
failed during download and extraction of the installed checkpoint. The
1,965,117,405-byte ZIP contains 164,163 entries totaling 16,174,233,498 bytes.
The Windows release job now verifies the download before extracting release
evidence locally. The recovery passed the native Windows portable desktop and
VGA probes, reused the accepted Linux payload and verified the final archives.
The accepted Linux archive was 2,163,544,137 bytes. Two download parts
reassemble to the SHA-256 recorded by its original execution check.

GitHub published v0.23.1 at 5:20 p.m. Eastern on November 19 against the
original commit. The publisher verified all 27 staged assets against GitHub's
digests. An independent check of the public tag, inventory, 26 checksummed
downloads and Linux parts manifest passed. Process qualification estimates
are unchanged.
[Public v0.23.1 release](https://github.com/jonahsaunders/IC-Design-Studio/releases/tag/v0.23.1) |
[Windows recovery](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/44611706473) |
[Publication](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/44623414028) |
[Windows release job](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/44525971737/job/135848481686)

## Project PDK switching and collaboration

**November 20, 2026.** The tool-setup and example-drawing pass based on
`50a0c68e` covers UX-21 and SCH-03. Windows desktop checks exercised
download progress, cancellation, retry and checksum rejection. The RC and
CMOS inverter examples produced identical circuit statements and transient
traces before and after routing their local grounds. The historical GF180
and IHP fill checks use the original source bytes preserved in the
[GF180 source manifest](validation/setup-progress-retained-source-2026-11-20/chunk4-manifest.json)
and [IHP source manifest](validation/setup-progress-retained-source-2026-11-20/chunk5-manifest.json).

**November 20, 2026.** The collaboration interface pass based on
`70e181ca` covers COL-17 and COL-19. On Windows, 47 focused tests and
12 live desktop scenarios passed. Three app windows shared a project on
localhost. The toolbar reported the participants, both themes preserved
the selected teammate during polling, and revoking an active invitation
disconnected the viewer who had used it. A shared-folder session also opened
from the toolbar and cleared its status on leave.
[Live workspace](LIVE_COLLABORATION.md#find-your-way-around)

**November 18, 2026.** Source `4e442f050513a26a0e95ad7ff691a80521a1aeed`
adds searchable [PDK switching](PDK_GUIDE.md#switch-the-open-project) and
updates [live and shared-folder collaboration](LIVE_COLLABORATION.md).
The desktop tests covered undo, stale previews, an independent cross-process
copy with explicit model mapping and width and length review, shared-folder
change preview, keyboard navigation during live polling, and conflict recovery
to a separate project.

The Ubuntu test checkout was extracted from the committed source archive
with SHA-256 `7fd4b3eaedade12b1222a5f01e169f112d93d9ef044b03ca4c0b780d3e5db73b`.
Ubuntu passed 67 focused tests and the desktop flows for PDK setup, lifecycle
and live editing. Windows passed 32 focused tests, the lifecycle and live
desktop flows and all 19 Student Hub desktop checks. Both hosts passed release
material validation.

The bundled SKY130A to GF180MCU D check remapped a four-terminal NMOS in a
1.2 V resistor-loaded fixture and solved both operating points with ngspice.
The drain voltages were 0.606 V and 1.094 V, respectively. The source geometry
and connectivity were preserved, and the target schematic used the GF180
device and its chosen geometry defaults. This evidence covers one circuit and
local collaboration. It adds no process qualification or LAN/VPN acceptance.

## Student Hub navigation and practice

**November 20, 2026.** The desktop navigation pass based on `9df2f297`
covers EDU-04 and EDU-16. On Windows, the top-tab menu, progress filters,
worked examples and practice answers passed focused Qt checks. The 19 Student
Hub usability scenarios passed, including both themes and text sizes through
200%. The workspace suite also passed its 26 gallery transitions and 272
ordered transitions. These results cover the student desktop experience.
The historical GF180 fill record now uses archived copies of the workspace
navigation and visual style files. Both match the original acceptance hashes.
[Student Hub walkthrough](STUDENT_HUB.md#learn-beside-the-real-editor) ·
[Historical source manifest](validation/student-hub-navigation-retained-source-2026-11-20/chunk4-manifest.json)

## Student Hub analog interview labs

**November 18, 2026.** Sources `85bffbebac35dfed6318f435739e9a4646a67f43`
and `7593f994600bd7626d2de62f25d8f2e382ef6aab` add ten
[analog interview labs](STUDENT_INTERVIEW_LABS.md). All 12 measured
checkpoints passed through the normal worker and grading path. The 31 jobs
include 128 seeded teaching mismatch trials, transistor-level SKY130
ngspice measurements, measured SAR capacitor trim, and the interconnect
timing diagnosis and repair.

- At 0.70 V common mode the NMOS and PMOS pairs drew 2.66 and 2.62 µA.
  Their usable ranges were 0.62 V through the 1.80 V sweep endpoint and
  0–0.78 V, respectively, under the saved current and gain criteria.
- Raising the output load from 2 pF to 8 pF increased the follower's
  large falling transition from 141 to 384 ns. The rising 2% settling
  time increased from 204 to 308 ns.
- The nominal comparator delay was 0.776 ns at 3 mV overdrive and
  0.507 ns at 40 mV. The sampler's defective MSB step rose from 0.715
  to 0.797 V after repair, changing the estimated 0.76 V code from 8
  to 7. The interconnect repair kept the 39.5 ps schematic result
  and reduced modeled extracted settling from 51.75 to 49.25 ps.

Ubuntu passed all 34 focused tests. Windows passed 29 with five
external-engine skips. Both passed 19 Student Hub desktop checks and
release-material validation. The results show teaching-model and selected
fixture behavior. The PDK mismatch and full layout extraction requirements
are separate from these exercises.
[Measurements, source identities and result hashes](validation/student-interview-labs-2026-11-18.json)

## Student Hub transistor-level bandgap labs

**November 18, 2026.** Source `e8622d40e98ffe05cf8fc6e7253801deeb1e9397`
adds separate transistor-level [Widlar, Brokaw, Kuijk and Banba labs](STUDENT_BANDGAPS.md).
All four use GF180 process models and saved 5 pF testbenches. Each lesson
has a fixed six-temperature accuracy specification, two power-on ramps,
and a layout checkpoint with named ports and linked terminal checks.

The nominal-process schematic temperature spans over −40 to 125 °C were
144.0 mV for Widlar, 9.72 mV for Brokaw, 5.55 mV for Kuijk, and 1.05 mV
for Banba. All 88 schematic power-on cases and 48 paired post-layout cases
passed their saved specifications. The largest paired final-voltage shift
was 13.7 µV on Kuijk. The resistor-fed Widlar includes a wider drift budget. A change
from 50.15 to 50.5 µm in Banba's output resistor rejected the older
layout. Regenerating and extracting the edited design matched all 103
devices and gave 604.787 mV on both views at 27 °C.

The physical stage streams the GF180-B geometry, extracts capacitance and
device geometry with Magic, and checks the physical ports, device models,
terminals, and dimensions before the electrical replay. The scope is
local geometry, linked connectivity, device readback and capacitance.
Full process DRC, wire resistance extraction and whole-die requirements
are separate gates.

Ubuntu passed all 31 focused tests. Windows passed 26 with five
external-engine skips. Both passed 18 Student Hub desktop checks and
release-material validation. On Ubuntu the results dialog opened each
actual extracted result and selected the overlaid traces by keyboard.
[Saved measurements and artifact hashes](validation/student-bandgap-labs-2026-11-18.json)

## Student Hub Miller, cascode bias, and bandgap lessons

**November 18, 2026.** Lesson source
`3e0014310b805712ccfdf9e14de45b0d3af1e9be`, desktop table polish
`c74ac1367ea2e3cfc040e115176846010bdc894c`, and saved-current plot labels
`a212d2fa8166fae018a9ca9e4ba739f6b73b00d2`.

- [Miller compensation](STUDENT_MILLER.md) derives effective input
  capacitance, pole splitting, the compensation zero, and phase margin.
  Independent ngspice circuits with a physical series RC branch matched
  the complex two-node model at eight component settings and 801
  frequencies per setting, with maximum relative error of about 3e−13.
- [Current reference and cascode](STUDENT_BIAS_CASCODE.md) use 1.8 V
  SKY130A transistor models. The lesson worker captured 5.34 and 5.46 µA
  near the nominal clamp, with output resistance rising from 2.21 to
  395 MΩ. The measured 5% flatness knees were 0.85 and 0.25 V, while
  the estimated saturation floors were 0.074 and 0.694 V. All nine
  cascode cases met the exercise limits, with 4.05–6.70 µA output and
  at least 475 mV of stack margin. Changing RSET rejected the old evidence.
- [Widlar, Brokaw, Kuijk, and Banba](STUDENT_BANDGAPS.md) each have their
  own workspace, calculation, adjustable temperature study, and
  reflection. All four nominal summation schematics matched their
  equations within 1 µV. The lessons use first-order ratio equations and
  an explicit junction-curvature model.

Ubuntu passed all 27 focused tests. Windows passed 22 with five external
engine skips. Both hosts passed the 18 Student Hub desktop checks and
release-material checks. Windows also passed the saved-run inspection
check for current units. The desktop checks use Qt offscreen. The [GF180
historical source manifest](validation/student-frequency-retained-source-2026-11-18/chunk4-manifest.json)
retains the original saved-run inspector bytes for the earlier acceptance.

## Student Hub layout, LC filters, and Ahuja compensation

**November 18, 2026.** Source `7b4f7e7d88bebbee360f22340cc4efc451dbbf5b`
adds three lessons and their teaching plots.

- [Why layout choices matter](STUDENT_LAYOUT_DECISIONS.md) checks repaired
  via enclosure, a common centroid, and an intentional open that still
  passes generic geometry DRC. The modeled 0.20, 0.40, and 0.80 µm
  routes measured 12.16, 12.78, and 12.41 GHz against a 12.5 GHz target.
  The comparisons use declared teaching coefficients and distributed RC.
- [LC filters and Bode plots](STUDENT_LC_BODE.md) runs the four actual
  schematic taps through the built-in AC solver. The measured low-pass
  high-frequency tail was −40.10 dB/decade, the high-pass low-frequency
  tail was +40.10 dB/decade, and the notch left phase undefined at its
  null. Tests rejected a mistapped output and stale evidence, reduced
  Q to about 0.673, and retuned the low-pass to approximately 10 kHz.
- [Ahuja compensation](STUDENT_AHUJA.md) compares a direct Miller loop,
  an ideal current-buffered loop, and a bandwidth-limited current buffer.
  At 20 pF, the first two margins were 37.4° and 81.2°. A 10 MHz buffer
  pole gave 16.1°. Independent ngspice controlled-source circuits
  matched the complex model across three loads and two buffer poles.
  The interactive results are small-signal equivalent-circuit evidence.

The clean Ubuntu source replay passed all 24 focused tests. Windows
passed 19 with five external-engine skips. Both hosts passed the 15
Student Hub desktop checks and the release-materials check. The desktop
tests opened all three lessons, ran the real LC and RC jobs, checked the
notch phase gap and cursor, and changed the finite-buffer phase margin
through the Ahuja controls.

## Student Hub TIA and op-amp projects

**November 18, 2026.** Source `0b3b986742a8d908ba02f66ee8ac15477d99dddf`
adds two nine-step SKY130A design projects to Student Hub. Each starts with
a spec and an editable fixture, then records gm/ID sizing, bias-reference
compliance, schematic measurements, layout checks, nominal extracted
measurements, and a design-review reflection.
[TIA and op-amp project guide](STUDENT_ANALOG_PROJECTS.md)

The clean Ubuntu replay used ngspice, Magic, and Netgen with the full
SKY130A process and default capacitance extraction at 1.8 V and 27 °C.
All eight verification benches passed. The TIA
AC and pulse fixtures passed DRC, LVS, and schematic/extracted limits.
Extracted results were 99.96 kΩ at 100 Hz, 985.5 kHz bandwidth, 99.96 mV
output step and 0.58 µs settling. The op amp passed its operating point,
AC, noise and startup fixtures before and after extraction. Extracted
gain was 81.08 dB, unity-gain frequency was 4.45 MHz, and phase margin
was 58.52° into 1 pF. The separate PMOS bias mirror passed its nominal
compliance sweep before and after extraction. With a 130 kΩ programming
resistor, nominal schematic and extracted currents both stayed within
4.81–4.86 µA over a 0.45–0.85 V output clamp. An exploratory 200 kΩ
setting correctly failed the current minimum. The input-pair bias bench
captured about 5.02 µA and 101 µS on M2, or 20.2 V⁻¹ gm/ID.

The learning projects keep the TIA feedback network and bias programming
resistor in the external fixtures. The amplifier fixtures use a fixed
5 µA bias to isolate the core measurements. The PVT plan is provided
for further practice. The checked measurements are nominal and use the
recorded extraction mode.

Ubuntu passed all 22 focused tests. Windows passed 17 with five
external-engine skips. Both hosts passed the 12 Student Hub desktop
checks and the release-materials check. The desktop replay found both
projects by search and checked navigation to their fixtures, layouts,
and extracted-verification step.

## Tiny Tapeout SKY 26e UART source handoff

**November 18, 2026.** Source `59a8c09006addac062106586b36a5f96f0f577a4`
adds the first named tapeout target, a SKY130A HD UART in one Tiny Tapeout
tile. The desktop and CLI export the same source ZIP, including a package
integrity manifest and a pinned hardening, stream precheck, and gate-level
test workflow. The [handoff guide](TINY_TAPEOUT_HANDOFF.md) documents the pinout,
versions, and desktop controls. The [feature inventory](../FEATURES_TO_ADD.md#tapeout-and-handoff)
records the verified source scope by ID.

The bundled UART fixture exported with author `IC Design Studio regression`
and default metadata produced SHA-256
`38038f9c1875461397a33b428cee51404bae05ae960df67489397c8b954bf42c`.
Tiny Tapeout support tools `9d13ff3e3e6202090740110438c6a10c1d62ca0f`, with
their locked Python requirements, accepted that package using
`tt_tool.py --pdk sky130A --check-docs --create-user-config`. They generated
the 161 × 111.52 µm tile template configuration with a `met4` routing limit,
`VPWR` and `VGND`, and the merged 10 ns clock target and 1 ns I/O budget.
Icarus Verilog 12.0 checked three UART frames, reset, enable, and spare
outputs. Disconnecting TX produced a failing simulation and test report.
Changing the direction of `uio_in` was rejected by the official checker.

Windows and a clean Ubuntu source archive produced byte-identical ZIPs.
All 34 source tests passed on Ubuntu. Windows passed 33 with one
external-tool skip. The desktop regression covered the keyboard path,
recovery from missing metadata, and exporting a draft without applying it to
the project. The release-materials check passed on both hosts. The existing
GF180 density evidence retains both previously tested digital entry points
under their original source hashes.

Physical hardening, gate-level simulation, final-stream precheck, and
shuttle acceptance are pending. The local Ubuntu environment lacked the
Docker integration or native LibreLane tools needed by the official
hardening path.

## Recent experimental work

**November 18 feature inventory.** The [feature inventory](../FEATURES_TO_ADD.md)
lists 798 numbered capabilities across 38 areas and links documented Studio
starting points at source `8e8d41af9c7b0e32888ad32251abcae174e2014a`. Use its
IDs to connect implementation, parity checks, and qualification evidence.
Prioritize the named SKY130A/HD UART handoff when selecting entries. Use the
broader inventory for subsequent parity audits.

**November 18 tapeout development priorities.** The [agent instructions](../AGENTS.md#tapeout-first)
set a first SKY130A/HD digital handoff target using the existing UART
fixture on source `d2a7b7c5ce29e8517cc2ca8f804db50ebb52ad25`. The next check
is to identify the named foundry or shuttle profile and replay its actual
preflight from a locked environment. The plan also calls for an analog
reference pass, subsequent per-process and mixed-signal acceptance, and
workflow benchmarks for parity and speed. This entry records priorities.

**November 18 in-app GitHub pull requests.** Source
`2f99e5f11c89a6d3cfe84d44957049cf5ed2cba6` adds a dedicated pull request
window for creation, file diffs, review submission, and remote merge.
The desktop regression opens it from the branches window, creates a pull
request, approves the displayed head, declines a stale merge, refreshes,
and merges the new reviewed head. It checks that the merge confirmation
has no default action and that the working design stays intact. GitHub
HTTPS read-only verification retrieved two changed files and one review
for public `cli/cli` pull request `#15095`. Write-path checks used a GitHub
API fixture. The 21 Qt editing tests, 16 version control and GitHub tests,
and release-materials checks passed on Windows and Ubuntu. The Windows
visual review covered light and dark appearances.
See [GitHub pull requests in Studio](USER_GUIDE.md#github-pull-requests-in-studio).

**November 18 project branches and GitHub.** Source
`4fbb3c22e9aac3cb3f7f4cfbdb55c8b31b3cdcbb` adds local Git branches, reviewed
three-way design merges, and GitHub fetch and publish. The desktop regression
reviewed three versions of an RC resistor value, cancelled a merge without
changing either branch, resolved the conflict, then undid the working edit.
The branch tests cover independent edits, deletion versus edit, stale reviews,
fast-forward and two-parent merges, and rejected non-fast-forward publishes
with two clients and a temporary Git remote. A read-only connection to the
public `git/git` repository verified live GitHub HTTPS from Windows. The
20 Qt editing tests, 10 version and branch tests, and release-materials
checks passed on Windows and Ubuntu. The conflict review was inspected in
light and dark appearances. See
[Branches, merges, and GitHub](USER_GUIDE.md#branches-merges-and-github).

**November 18 local project version history.** Source
`e96d3ec35af962659084e9de7c992233b6b7d447` adds named project versions,
comparisons with the working design or another version, and a restore that
keeps the current design in history before changing the editor. The Windows
and Ubuntu Qt checks created two RC versions through the File menu, reopened
a project with spaces in its path, compared resistor values, verified that a
failed backup left the working design intact, and exercised restore, Undo,
and Redo. The four version-store tests on both hosts cover simultaneous
saves, project identity, snapshot integrity, and revision behavior. The
Windows visual review checked light and dark appearances. See
[Project versions](USER_GUIDE.md#project-versions) for the workflow and the
companion database. This is source-level desktop evidence.

**November 18 desktop roadmap pass.** Source
`96b71b452fc5182df2fbed72f7bdbd1f05b1e425` passed 18 Qt editing tests and 11
Student Hub usability checks each on Windows and Ubuntu. The RC exercise
compared nonadjacent runs after changing component values, undoing and redoing
an edit, then saved and reopened from a path with spaces. Reopening restored the
saved plan and each completed run once, and excluded a cancelled result file.
The recovery, migration, and simulation source suite ran 33 checks per host,
with five external-tool skips on Windows. Windows also passed 10 real-worker
analysis and wiring checks and five native-build identity checks. Ubuntu passed
the Project Hub workflow. Both hosts passed the release-materials check.

Student Hub checks included keyboard search, inverter profile scoping, empty
search results, and 100–200% text in light and dark appearances. The
[roadmap](ROADMAP.md#make-feedback-faster-alongside-feature-work) records the
Windows packaging overlap estimate and the shared native-build requirement.

Ubuntu replayed `sky130_fd_sc_hd__inv_1` at
`ea0575af0ea97a7e2a87fb3e262d8a126df0c205` with SKY130A release
`sky130-fa87f8f4bbcc7255b6f0c0fb506960f531ae2392`, Magic 8.3.684, Netgen
1.5.300, ngspice 47 with KLU, and KLayout 0.30.5. All eight stages passed.
Public DRC reported zero violations, LVS gave one match, and extraction
reported 14 capacitors. The TT transient measured six transitions at 1.8 V
and 5 fF, with mean propagation delay of 32.097 ps before extraction and
36.208 ps after extraction. Linked views loaded the same cell, and GDS export
to a path with spaces preserved the original geometry on every layer and all
eight text labels. The hierarchy and label regression passed on both hosts.

The replay used these SHA-256 asset identities:

- `sky130.lib.spice` `5efa041a988893c1a3580d0ecd57870ea3146b27741c7d42b56baaa336b9549e`
- `sky130A.tech` `5ee53b96094fe144145bf1216627672747366ec9bef9f2f848304a9a0c77427e`
- `sky130A_setup.tcl` `3b2e4eddc57b1d8dc531d95086a2c21b86709907ede11fcac676f37d501787e9`

The physical replay covers one reference cell. This pass used source builds
on Windows and Ubuntu. Fresh installer and macOS VoiceOver testing are pending.
The [retained source manifest](validation/desktop-workflows-retained-source-2026-11-18/chunk4-manifest.json)
preserves the accepted GF180 source bytes. The latest chunk 7 engineering
estimate remains **74%**, with low confidence (55–82%).

**November 18 simulation plan usability and bug fixes.** Candidate
`cf212e0ac1c7590c92e367fc516b9aba8656c81d` respects unchecked setups during a
batch run, runs one highlighted setup on demand, and restores saved program
waveform selections and runtime limits in the inspector. The earlier behavior
was reproduced in native Windows Qt before the fixes. The corrected source
passed 17 Qt editing and simulation tests and 76 workflow, analysis-source,
gallery and migration tests per platform on Windows and Ubuntu (one skip per
unit run). The Windows native analysis and wiring smoke passed 10 checks with
real simulation workers. Release materials and the qualification matrix passed
validation on both hosts. The [retained source manifest](validation/simulation-plan-retained-source-2026-11-18/chunk4-manifest.json)
preserves the accepted GF180 source bytes. These are source and desktop behavior
checks. Full installed and device qualification have their existing evidence
requirements. Chunk 7 stays at **74%**, an engineering estimate with low
confidence (55–82%).

**November 17 experimental repository cleanup.** The baseline is main
`147a5501b79783a508d6057da8273195dfb2878c`. The historical November 7 v4 disposition
report restores to its original compressed SHA-256 from a 19,041-byte delta.
The [restore instructions](SOURCE_DISPOSITION_AUDIT.md#restore-the-fourth-november-7-report)
identify the original run. The [retained source manifest](validation/desktop-cleanup-retained-source-2026-11-17/chunk4-manifest.json)
preserves the exact collaboration-probe and Help sources used by the historical
GF180 gate. These packaging and source checks add no device acceptance.
Chunk 7 remains an engineering estimate of 74% (low confidence, 55–82%).

The [installed run for `e465d79`](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/44148683876)
passed offline Help, RC and Banba smoke checks on both platforms. Both runs
then stopped when the installed MiM electrical checker could not find its
pinned device reference. The follow-up packages the four audited documentation
inputs used by the MiM, metal-resistor and parallel-array checkers. The staged
input regression exercises each checker with its existing hashes.

The corrected candidate `2bbf12de2ea3a14788f6e6bf19100ef50aec9b48` passed
[Windows and Linux source feedback](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/44211182079).
The [baseline build](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/44148730080)
and [corrected build](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/44211194654)
manifests report 194.8 MiB saved for the Windows installer (9.0%),
273.9 MiB for the Windows portable ZIP (11.2%), and 419.2 MiB for the
unpacked Linux application (11.9%). Staged documentation went from 430.4 MiB
to 11.2 MiB, and both packages carry the four pinned references byte for byte.
Both corrected packages passed the installed Help, RC and Banba smoke checks
and the selected SKY130 MiM public geometry and electrical workflow. On
November 18 both installed runs stopped at the IHP CMIM source fingerprint.
The follow-up uses the same recursive fingerprint for the packagers and the
Git-backed IHP CMIM and resistor verifiers. The regression compares the
fingerprints for flat and nested module trees and rejects a changed checker.

The follow-up candidate `78a2cff2bb13f2ebd81142ab7a7618c956d05c40` passed
[source feedback on both platforms](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/44292701108).
Both [desktop packages](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/44292716021)
carry the expected source fingerprint and the four pinned references. The final
Linux archive went from 2,426,769,472 to 2,162,774,695 bytes (10.9% smaller).
The Windows installer went from 2,271,238,834 to 2,066,940,304 bytes (9.0%),
and the portable ZIP from 2,557,910,129 to 2,270,721,926 bytes (11.2%).
The installed Linux job passed all checks, including IHP CMIM and IHP resistors.
Installed Windows verification is in progress.

**November 12 teaching-solver timing and Windows text repair (0.23.1 source):**
this follow-on to main `86a9087` is outside chunks 1–12 and changes no completion
gate, device status or forecast. It repairs the included solver's transient
schedule (a zero-length final step could divide by zero), floating-point pulse
edges, the zero-delay pulse initial condition and the sine delay, and it reads
included guides, saved run logs and exchanged text as UTF-8 on Windows. See the
[0.23.1 notes](UPDATE_0.23.1.md). The exact accepted bytes of `simulation.py`,
`run_manager.py`, `editor_workspace.py`, `build_info.py` and `__init__.py` are
retained in `validation/solver-timing-text-retained-source-2026-11-12/`, chained
to the previous chunk 4 manifest; the historical GF180 gate still authenticates
that source only, and the repaired source has not run it. **Verified locally on
Linux, Python 3.13, without PySide6 or KLayout:** 16 new unit tests and the 36
matrix, closure, public-acceptance and retained-catalog tests pass, and unit
discovery reports the same 1,780 failing or unavailable tests before and after
the change, nearly all for the missing desktop libraries. That local run is not
source feedback or acceptance. **Not yet run:** hosted source feedback, the seven
release gates and any installed check; record them with their exact commit when
they exist. Chunk 7 remains **74%**, low confidence **55–82%**, an engineering
estimate that this repair does not move and not a qualification or acceptance
fraction.

**November 12 final combined document-context repair:** Cell Parameters,
Regenerate active layout cell and Erase layout area now bind the opening
document/session, project, cell and relevant parameter or geometry baseline.
Changed targets, same-ID copied files and same-file reopen are rejected before
unrelated drafts can flush. Regenerate and Erase also recheck after flush so a
new geometry edit cannot be silently replaced or erased. Correct-context edits,
Cancel, undo/redo and Save As continuity remain covered.

The [fresh combined evidence](validation/experimental-document-context-final-2026-11-12.json)
records one affected unit stage: **293 tests, three skips**, including the wrapper
that executes **83 actual Qt cases**. The counts are not additive. All 64 base
cases and helpers remain byte-exact. One exact original-feature control runs 19
added methods and produces 31 expected assertions, with no unexpected errors.
There are 1,637 syntax checks and 2,567 unchanged before/after source identities.
The archive retains exact modified sources, both launchers, the full current
unit/control logs and receipts, and one complete identity map. Private path
prefixes in logs/receipts are normalized with original and normalized hashes.

After restarts made local worktrees and backups unavailable, source was restored
from `f418e3e` and retained conversation, then matched exactly to the prior
reconstructed source hashes. Earlier raw archives, full logs and identity maps
were not recovered; they are not reconstructed or reused as proof. Earlier fixture failures remain non-passes; this
record uses fresh combined validation. A persistent source backup was saved and
read back before these tests. The owner has authorized that backup, publication
of **all three fixes** on a feature branch, and experimental integration only
after hosted checks pass. The first source-upload attempt was denied despite
that approval; publication is now blocked pending repository-specific
authorization. No successful remote upload, branch update or PR is claimed,
and no retry has been attempted. The persistent source backup remains verified.
Hosted checks and integration are pending. Main must stay unchanged.
Full exhaustive source/core qualification, all 14 local stages, fresh hosted
and exact-candidate installed acceptance remain unrun for this candidate.
No scientific qualification is promoted. Chunk 7 remains **74%**, low confidence
**55–82%**, not an acceptance fraction.


**November 12 Cell Parameters target/stale-state guard:** the local follow-on
to `2c3b409` rejects a modeless parameter submission when the active project or
cell changed, its target disappeared, or the opening parameter baseline became
stale. Context is checked before any unrelated property draft can be flushed;
accepted edits use the captured cell ID. Cancel and default workflow callers
remain unchanged, and returning to the original unchanged context still works.
The [focused evidence](validation/experimental-cell-parameters-safety-2026-11-12.json)
retains seven new methods and all 64 actual Qt cases (57 prior), with seven
expected failing original-code assertions across five methods, including two
checks of guard priority. The complete affected unit stage passed: 293 tests, three
skips, 1,637 syntax checks and 2,567 unchanged source identities. The compact
archive retains raw logs, launcher, reproducer and the three exact modified
sources. Existing historical feature UI retention needs no new snapshot.
Full core, all 14 local source stages, fresh hosted and exact-candidate installed
acceptance remain unrun. Green base run `43149239597` does not cover this repair.
Publication has not yet been attempted under the authorized overnight debugging
scope; main is unchanged. Chunk 7 remains **74%**, low confidence **55–82%**, not
an acceptance fraction.


**November 12 Project Settings apply guard:** the local follow-on to
`ca7a398` rejects Apply when a late invalid inspector draft cannot be flushed,
preserving the nonmodal settings dialog and pending name/property/layer-view
state. The active-process check remains first; opening and Cancel behavior
are unchanged. The [focused evidence](validation/experimental-settings-safety-2026-11-12.json)
retains five focused settings cases, all 57 Qt cases through the wrapper,
and two expected failures among five exact original-code controls. All 293
affected unit tests pass with three skips; syntax checks cover 1,637 files
and 2,567 source identities remain unchanged. The one-line guard requires no
new historical snapshot. No full core, all 14 local source stages, new hosted
or installed acceptance is claimed. The green base source run does not cover
this guard; publication approval remains pending at this local snapshot.
Chunk 7 remains **74%**, low confidence **55–82%**, not an acceptance fraction.


**November 12 instance-symbol editor Save guard:** the local follow-on to
`6fae7a1` rejects Save when pending inspector validation fails, keeping the
editor artwork and draft rather than falsely reporting a successful Save.
The [focused evidence](validation/experimental-symbol-save-safety-2026-11-12.json)
retains four new real-editor cases, all 52 actual Qt cases through the wrapper,
and one expected invalid-Save failure among four original-code controls.
Coverage includes mouse artwork, Save/Cancel, undo/reopen and injected commit
failure. All 293 affected unit tests pass with three explicit skips; syntax
checks cover 1,637 files and 2,567 source identities remain unchanged. The
one-line guard needs no new historical retention. No full core, all 14 local
source stages, new hosted or installed acceptance is claimed. Pending PR75
source validation is separate and does not cover this follow-on. Chunk 7
remains **74%**, low confidence **55–82%**, not an acceptance fraction.


**November 12 New custom symbol inspector guard:** the local follow-on to
`6995e9c` stops after accepted input dialogs if pending inspector validation
fails, preserving the draft and preventing an unintended existing-cell editor
request. The [focused evidence](validation/experimental-new-symbol-safety-2026-11-12.json)
retains 48 real Qt cases, two expected original-code invalid-input failures,
and 293 affected unit tests passing with three skips. Syntax checks cover
1,637 files; 2,567 source identities are unchanged. Symbol-editor invocation
and target were checked with the dialog entry intercepted; the actual
symbol-editor UI was not tested. Valid creation already worked. Existing
historical project UI retention remains valid. No full core, all 14 local
source stages, new hosted or installed acceptance is claimed; green base
source and pending main preview runs are separate. Chunk 7 remains **74%**,
low confidence **55–82%**, not a qualification or acceptance fraction.


**November 12 Add Cell inspector guard:** the local follow-on to `2d6678`
aborts Add Cell when inspector validation fails, preserving invalid pending
input and existing cells. Valid Add Cell behavior already worked. The
[focused evidence](validation/experimental-add-cell-safety-2026-11-12.json)
retains 45 real Qt cases, two expected original-code invalid-input failures,
and 293 affected unit tests passing with three skips. Syntax checks cover
1,637 files; 2,567 source identities are unchanged. Identical before/after maps
are stored once with exact original hashes. Existing historical GUI retention
remains valid. Full core, all 14 local source stages and fresh hosted/installed
acceptance were not run for this follow-on; base hosted results are not inherited.
Main is unchanged. Chunk 7 remains **74%**, low confidence **55–82%**, not a
qualification or acceptance fraction.


**November 12 Layers display-control repair:** the local follow-on to `d7fcdc1`
updates All/None/Solo visibility without rebuilding editing state or silently
dropping pending inspector drafts. The [focused evidence](validation/experimental-layer-visibility-safety-2026-11-12.json)
retains 42 real Qt cases, seven expected original-code subtest failures across
two methods, and 293 affected unit tests passing with three skips. Syntax checks
cover 1,637 files; 2,567 source identities are unchanged. Identical before/after
maps are retained once with both exact original hashes. No full-core, all 14-stage
local source, new hosted or installed acceptance is claimed; base hosted results
do not cover this follow-on. Main is unchanged. Chunk 7 remains **74%**, low
confidence **55–82%**, not a qualification or acceptance fraction.


**November 12 finding-navigation draft repair:** the local follow-on to `c7b5e73`
flushes inspector edits before Checks validates revisions or navigates to a
physical finding, avoiding silent draft loss. The [focused validation](validation/experimental-findings-navigation-safety-2026-11-12.json)
retains the final 39-case Qt wrapper, two expected original-code failures, and
293 affected unit tests passing with three skips; 1,637 syntax checks and 2,564
source identities are unchanged. An earlier passing unit run was **rejected**
because a test source changed during execution; its complete evidence remains
separate. Full core, all14 local source stages and new hosted/installed acceptance
were not run for this follow-on. Base source-green results are not inherited;
main is unchanged. Chunk 7 remains **74%**, low confidence **55–82%**, not a
qualification or acceptance fraction.


**November 12 retained-catalog dependency repair:** hosted run
[43125063101](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/43125063101)
failed both contract jobs because the retained SKY130 catalog still read current
`model.py` instead of its exact historical snapshot. The
[focused repair record](validation/experimental-catalog-retention-repair-2026-11-12.json)
preserves that failure and adds the missing snapshot wiring, without changing
application code or weakening hash guards. All 85 baseline dependency hashes
remain exact. The complete affected unit stage passes 293 tests with three
skips; 1,637 syntax checks and 2,561 source identities are unchanged. Full
local source/core lanes were not rerun, and fresh hosted/installed acceptance
is not claimed. The required hosted matrix remains pending after publication;
main is untouched. Chunk 7 remains **74%**, low confidence **55–82%**, not a
qualification or acceptance fraction.


**November 12 selected folder-manifest save/load repair:** the follow-on to
`4050687` saves the exact selected `.icstudio` leaf, preserves an unselected
canonical sibling, validates portable manifest names and recognizes uppercase
extensions during generic loading. The [focused validation](validation/experimental-project-manifest-safety-2026-11-11.json)
retains 35 real Qt cases and 120 affected tests passing with two skips;
1,637 syntax checks and 2,561 source identities are unchanged. Two original-code
methods produce three expected failures. This risk-scaled pass does **not** rerun
full core or all 14 local source stages; prior base validation is not inherited.
The base hosted matrix passed, but fresh hosted and installed acceptance for
this repair remain pending. This follow-on is not yet published or integrated;
main is untouched. Historical accepted source snapshots retain their original
scope. Chunk 7 remains **74%**, low confidence **55–82%**, not an acceptance
fraction or scientific qualification claim.


**November 11 targeted stale-export repair:** the follow-on to `5f4b441`
synchronizes pending analysis/inspector edits for Xschem and structural Verilog
exports. The [focused validation record](validation/experimental-project-export-safety-2026-11-11.json)
retains 30 real Qt cases, two expected original-code failures, and 132 affected
module tests passing with five explicit skips; 1,637 syntax checks and 2,556
source identities are unchanged. This intentionally risk-scaled pass does **not**
rerun full core or the 14-stage local source lane. Previous copy-repair counts
are not carried forward; fresh hosted and installed acceptance remain pending.
Xschem Cancel may synchronize analysis in memory, not save it to disk;
structural-export Cancel does not flush. This export follow-on is not yet
integrated into experimental; main is untouched. Chunk 7 stays **74%**, low
confidence **55–82%**, not a qualification or acceptance fraction.


**November 11 Duplicate Project pending-edit repair:** the local follow-on to
`e1d26f907214b66584ac3003c2684a7371a3c14b` copies pending analysis and digital
edits after destination selection without saving over the original project.
The [validation record](validation/experimental-project-copy-safety-2026-11-11.json)
retains 23 real Qt tests, 48 focused tests and two expected original-code
failures. All 14 source stages pass (1,919 tests, 18 skips; 2,552 bound source
identities), and exhaustive core passes 5,017 tests with 81 skips. Core has no
separate pre-launch identity receipt: the independent post-core map matches
the source lane's checked identity map. The earlier green hosted source run
covers the base, not this follow-on; the older f323 installed run does not
cover this repair. Fresh exact-candidate hosted/installed acceptance remains
separate. Chunk 7 stays approximately **74%**, low confidence **55–82%**;
this is not a scientific qualification or acceptance fraction.


Updated November 11, 2026. Chunk 7 is approximately **74% complete**, with low
confidence (55–82%). This is a subjective engineering estimate, not a measured
fraction or verified full-family acceptance. The change from 72% reflects closure
of the two previously blocked installed workflows on both required platforms.

**November 11 Windows document-test portability:** hosted run
[43114727138](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/43114727138)
executes the real Qt regression but rejects one path-spelling assertion after
successful Save As: Windows exposes both short and canonical names for the
same temporary file. The [reviewed test-only correction](validation/experimental-data-safety-windows-path-2026-11-11.json)
checks actual file identity with `samefile`; all saved-content and failure
assertions remain. The 16-case Qt child passes locally through its guarded
wrapper. Production bytes are unchanged from the retained full source/core
passes; those historical reports are not relabeled as final test-byte runs.
Fresh hosted and exact follow-on installed acceptance remain pending. No main
change or scientific promotion is claimed; the estimate stays 74% (55–82%).

**November 11 experimental data-safety follow-on:** PR #70 is merged into
`experimental` at exact `f323bf8c8e1d436911a0da17621630a515a4ec04`; its source
matrix passes on both operating systems. Its same-attempt desktop run
[43078377334](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/43078377334)
is still running at this snapshot and does not cover this later repair.

The [reviewed document-safety repair](validation/experimental-project-data-safety-2026-11-11.json)
prevents reopening a file from silently replacing edits just saved in the
Save prompt, across all four open entry points. Folder snapshots now include
pending inspector, analysis and digital edits without marking the original
project saved. Sixteen real Qt regressions pass; two selected original-source
controls expose five expected failures. All 14 local source stages pass:
1,919 tests, 18 skips, 1,637 syntax files and 2,548 unchanged source
identities. Forty-eight focused checks also pass. Historical native acceptance
is retained against its exact old source bytes, not reassigned to this repair.
The initial failed source run and incorrect focused invocation are retained.
Exhaustive local core also passes: 5,017 tests, 81 skips in 1,152.906 seconds.
Hosted source and exact follow-on installed acceptance remain pending. No main integration, native research promotion or full qualification is
claimed. Chunk 7 stays 74%, low confidence 55–82%, with all scientific exclusions.

**November 11 final platform fixture:** grouped Windows GUI source checks now
pass. The grouped Windows contracts expose one test-fixture issue: rebuilding
an oversized stat tuple discarded Windows-specific metadata. The [reviewed
fixture-only correction](validation/chunk7-final-platform-fixture-2026-11-11.json)
overrides only size and delegates every other real stat attribute; an explicit
Windows reparse-attribute regression passes. Production protection and the
3-GiB cap are unchanged. Fourteen module tests and 199 affected runtime tests
pass (one existing skip), with 2,540 unchanged source identities. A fresh request
ID triggers the same reviewed build-only policy on this final candidate.
Both grouped Linux jobs remain failed on external Ubuntu DNS/package downloads,
not a skipped or waived gate. Final hosted source, exact installed and full host
proof acceptance remain pending; all scientific exclusions and the 74% estimate
(low confidence 55–82%) remain unchanged.

**November 11 final feedback/delivery candidate:** the Windows replay of
`f9817a2` passes all 194 runtime tests (two existing skips), including both repaired
fixtures, and completes 12 source stages. GitHub then cancels it at the unchanged
15-minute outer job cap; the last two GUI stages are unfinished. Linux passes.
The [reviewed final orchestration](validation/chunk7-final-feedback-delivery-2026-11-11.json)
requires contracts and GUI groups on both operating systems, preserving all 14
ordered stages, every test, source identities, 300-second child limits and
15-minute job limits. A subset report is explicitly not a full-lane pass.

Build-only replay `43030688906` fails source acquisition with the authenticated
diagnostic `Could not resolve archive.ubuntu.com` while downloading ncurses.
Earlier signed downloads succeed; proof packaging and cleanup now pass. The
failure is retained, not waived. A fresh normal attempt changes no DNS, mirror,
signature or timeout policy. Exact original base-archive bytes are now included
in existing lossless proof parts so the unchanged independent verifier can be
replayed. Derived payload bytes cannot substitute for that original base.
All existing 3-GiB/240-MiB/16-part bounds remain fail-closed.

The combined final affected tests pass 231 cases with one skip, with 2,540
unchanged source identities and 1,635 syntax checks. Hosted grouped source,
actual full host-proof readback and final-candidate installed acceptance remain
pending. No native PMOS execution, default promotion or full qualification is
claimed. The estimate stays 74%, low confidence 55–82%, and scientific gaps
remain unchanged. Earlier records below preserve their original scope.

**November 11 hosted follow-on repair:** candidate `00d92f3` passes hosted
Linux source feedback but fails Windows in a mocked Linux provenance-capture
fixture. The actual ordinary-user Windows junction rejection test passes.
Build-only run `43027392046` separately fails host readback on a Docker-produced
private APT lock file; evidence packaging encounters the same unreadable file.
Both failures remain failures, with original logs and the Windows artifact retained.

The [reviewed narrow repair batch](validation/ihp-wsl-hosted-repairs-2026-11-11.json)
keeps the real Linux/path guards, fixes only the mocked host boundary, runs the
collector under the current ordinary host UID:GID, and preserves bounded
incomplete-proof diagnostics without suppressing the original exception.
Fresh technical review repins only the changed builder/packager source bindings.
The combined affected stage passes 194 tests with one skip; all 2,536 source
identities remain unchanged and 1,635 syntax checks pass. A separate offline
empty-source APT check confirms ordinary-user lock readability, not actual
Docker or hosted acquisition acceptance. Fresh hosted source/build replay is
required; no completed host, native or final-tree installed acceptance is claimed.
The previous e6 installed attempt remains separately pinned and running.
The estimate remains 74%, low confidence 55–82%, with all scientific exclusions.

**November 11 parallel integration update:** the narrow ZIP repair is published as
`e6b9e90e4a66306f1b23f56f2ce351c9af1b1577`. Its [hosted source acceptance](validation/chunk7-e6-hosted-source-2026-11-11.json)
passes both platforms and the aggregate on the exact candidate tree. Manual
desktop run [43019469795](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/43019469795)
has passed its five candidate/tool/runtime prerequisites; Linux and Windows
packaging are still running at this update. Its immutable event SHA and
authenticated same-run artifacts preserve that separate acceptance attempt
while this follow-on is published. No installed result for this follow-on is claimed.

The [reviewed research source integration](validation/ihp-wsl-source-integration-2026-11-11.json)
activates only branch/path-scoped, read-only build preparation and adds guarded
Studio project/dispatch/raw-audit infrastructure. All native authorization and
adapter-ready draft flags remain false. No runtime default or physical model is
promoted. The pre-portability snapshot passed all 14 source stages (1,895 tests,
18 skips), 1,635 syntax checks and 2,533 unchanged source identities. Complete
logs and GUI outputs are retained losslessly in hashed parts. A subsequent
test-only Windows junction correction passes 20 Linux module tests and the
181-test affected runtime stage (one skip). Only that test file differs; the
prepatch full lane is not represented as a full final-byte rerun. Actual Windows
junction execution and hosted build/host proof remain pending. The prepared
route requires six authenticated modules and a separately verified host baseline;
actual host proof and native numerical acceptance have not occurred.

A fresh [81-source GF180 definition review](validation/gf180-definition-review-2026-11-11.json)
finds no authoritative resolution of the retained fast-corner endpoint mismatch
or complete Vth0 extraction definition. No inferred tolerance, rounding waiver
or unrelated curve-regression limit is substituted. Four missing bindings and
the broader scientific qualification gates remain open. The estimate stays 74%
(low confidence 55–82%); integration and test counts do not imply qualification.
The historical records below retain their original scope.

**November 11 recovery update:** the reviewed 71-file batch is published as
`62c6930a820ee9c9ccb1040e38d1dd7394d9108e`. Its hosted source run
[42956251984](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/42956251984)
passes Linux but fails Windows on the malformed ZIP-name fixture. A narrow
[reader/fixture reconstruction](validation/chunk7-zip-reconstructed-validation-2026-11-11.json)
now passes all 14 local source stages (1,817 tests, 18 skips) and exhaustive
core (4,915 tests, 81 skips), with 2,492 unchanged source identities. Eighteen
focused tests and independent original-reader negative controls also pass.
The repair rejects normalized backslash/NUL aliases before writing output;
no security guard or source-stage timeout is weakened. Actual hosted Windows
acceptance of this reconstruction remains pending.
The temporary Actions recovery workflow remains retired.

The subsequent cloud workspace no longer contains the unpublished WSL work.
[Authenticated recovery](validation/chunk7-workspace-recovery-2026-11-11.json)
restores the exact compact evidence archive, 58 payloads and 15 changed source
files. It retains the historical 1,871-test source pass, but this archive alone
does not restore 44 earlier source paths or the larger source/core archive.
Further recovery and fresh review of reconstructed files remain separate;
historical tests are not applied to replacement bytes. No WSL preparation or native Windows research run has
started. The completion estimate remains 74%; no qualification gate is waived.
The separately [reviewed build-only reconstruction](validation/ihp-wsl-build-reconstruction-source-v2-2026-11-11.json)
now retains 34 changed/new paths in a compact inert source snapshot. Seventy
focused/CI tests and 1,628 syntax checks pass, with eight build-only suites.
The new draft policy explicitly rejects activation; it does not inherit a lost
historical approval or claim actual Docker/APT/native execution. Build-only
activation and full current-source validation remain separate next steps.
A separately retained three-file activation delta now has independent build-only
review: it changes only the policy review state and repins the request. Its
workflow is not yet active in this candidate; actual host proof and complete
combined-source regression remain pending, with no native authorization.
The earlier milestone descriptions below retain their original historical scope.

**Latest local milestone:** the [versioned PMOS research result](validation/ihp-pmos-measured-v3-2026-11-11.json)
completes all 20 native jobs and 560 points. A source-derived multiplicity check
passes independent review without relaxing tolerances; the original failed check
is retained. The [actual source-app pilot](validation/chunk7-ihp-pmos-source-app-pilot-2026-11-11.json)
then configures the experimental runtime, saves/reopens its project and completes
one managed job. All 112 terminal currents match the 28-point native reference
bit-for-bit. This is Linux-only opt-in research through an explicit SPICE program,
not a managed-default repair, graphical-parameter qualification or calibration.
Median drain/source measurement errors are 1.85%/1.93%; body-current median
relative error is 126.6%, and all large near-zero-current errors remain visible.
Portable evidence reconstruction and readback pass 15 tests and independent
verification of 588 exact payloads. Forty-three integrated reader/CI tests pass.
The final integrated local regression passes as recorded below. Fresh
exact-candidate installed acceptance remains a separate requirement. The four missing bindings and complete applicability,
uncertainty/calibration and physical/process coverage gates remain open.

The [linked IHP tap follow-on](IHP_TAP_LINKED.md) now joins four existing native
layouts to source-model electrical execution: 16 physical fault controls,
24 positive electrical files and 12 altered-device files pass independent
readback. All source/runtime joins and 67 related tests pass. The retained
initial tool-environment and parser-format failures remain separate. This finite
linkage does not establish full-family, operating-envelope or calibration status.

**Final local validation:** the [integrated source/core record](validation/chunk7-next3-source-core-validation-2026-11-11.json)
passes one uninterrupted 14-stage source lane with 1,814 tests and 18 explicit
skips in 430.277 seconds, and an exhaustive core run with 4,912 tests and 81
skips in 1,138.044 test seconds (1,144.409 seconds for the full process).
All 2,492 bound source identities and all 2,527 snapshot entries are unchanged
before and after both runs. The evidence retains every stage log and explicitly
hashes omitted large GUI/engine payloads. The launcher implementation is bound
post-run only, not claimed as a prelaunch hash. Documentation and evidence
packaging after these runs are not additional native acceptance. The newly
combined candidate still requires hosted source and exact installed checks.

**Unpublished numerical follow-on:** the published guard candidate
`eb0018c9c024588358b3f4f12f0af6a0581da937` now passes both hosted source
lanes and their aggregate in [run 42846314228](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/42846314228).
The actual merge tree matches the reviewed candidate exactly. Two manually
started installed workflows accepted that exact candidate. Both Linux installed
jobs pass, including the added corner-safe guard gate. Windows run
[42850869471](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/42850869471)
fails its combined installed-app step after the pw2dn GUI/native producer
checks pass: the independent reference child exits nonzero. This is not the
outer 900-second timeout. Initially, the underlying exception was available
only in the child log within the 1.55 GB artifact, beyond the connector download
limit.
The [terminal desktop record](validation/chunk7-eb0018c9-desktop-terminal-2026-11-11.json)
now confirms run [42850803710](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/42850803710)
completed successfully at 23:40:56 UTC on November 10, with all nine jobs passing,
including both installed platforms, archive execution and evidence uploads.
The [bounded recovery](validation/windows-pw2dn-diagnostic-recovery-2026-11-11.json)
subsequently retrieves all three approved child diagnostics. The confirmed
exception is the native timing/analysis guard, not a current-comparison failure.
A [precise elapsed-clock repair](validation/pw2dn-elapsed-clock-repair-2026-11-11.json)
passes independent review and nine tests without relaxing positive-duration,
timeout, electrical or provenance checks. The actual failed per-invocation
value was not among the three retrieved files, so zero duration is not asserted
as a confirmed historical fact. This candidate removes the temporary recovery
workflow and retains its exact original source as a test fixture. The failed
duplicate remains a failure, not erased by the successful run or repair. The
user-approved temporary diagnostic job downloaded and authenticated the large
archive with read-only Actions access, extracting only the three allowlisted
projections. Full original payloads were not independently replayed locally;
other jobs' permissions were unchanged. The separately reviewed
[bounded failure-summary follow-on](validation/windows-failure-summary-source-2026-11-10.json)
passes 114 focused tests with one skip. All 14 selected source stages also pass
for 2,473 identical input identities, with 1,763 tests and 18 skips: twelve stages
finish before an execution-service interruption, then the last two pass in a
separately retained continuation with complete GUI readback. This is not one
uninterrupted framework run. Earlier no-ignored-failure and obsolete invocation-
anchor failures are preserved; required acceptance guards remain intact. Actual
PowerShell execution remains unverified. The reviewed follow-on remains local; a new exact-candidate acceptance run is
required after publication.

The [PMOS solver investigation](validation/ihp-pmos-solver-follow-on-2026-11-10.json)
identifies selected gate-current convergence failures rather than sampled limiter
flags. The actual compiled model contains cancellation-prone gate RHS assembly.
One controlled KLU diagnostic completes a formerly blocked 28-point gate, but a
separate versioned full production-engine batch still times out at its second
gate. That v2 batch retains 28 complete points, not full acceptance; its auditor
correctly rejects the incomplete selection. All v1 inputs and historical failures
are preserved. Forty-one combined v1/v2 tests and 49 CI-integration tests pass.
All 14 [follow-on source-feedback stages](validation/ihp-pmos-v2-source-feedback-2026-11-10.json)
pass in 430.541 seconds with 1,747 tests and 18 skips, against 2,471 unchanged
source identities. The initially misdirected launcher was interrupted and is
retained separately, not counted as acceptance. A reference-voltage shortcut
was rejected because it changes effective numerical convergence criteria. A
separate [exact-expansion arithmetic investigation](validation/ihp-pmos-compensated-rhs-arithmetic-2026-11-10.json)
passes 17 reference tests with 250 exact-rational randomized rows, then 17
standalone native tests with 500 exact rows and 12 exception-mask probes.
Independent source, hash and generated-code review passes. The initial native
version is preserved separately; its exception-mask and absent-limiter defects
are corrected. These are arithmetic results, not a compiler or circuit fix.
A subsequent
[linked-code review](validation/ihp-pmos-compensated-rhs-guard-correction-2026-11-10.json)
finds an x87 wait before the original mask guard. That historical failure is
preserved. A separate experimental v2 compiler corrects it using an integer-only
non-waiting guard, without changing the strict arithmetic. The exact authenticated
LLVM 15.0.7 and pristine OpenVAF baseline build with all 731 original source
files unchanged. The v2 default-off and experimental builds also succeed.
Pinned-Clang checks pass 19 arithmetic tests and 500 exact-rational rows plus
23 full-helper environment cases. Eight actual linked pending-exception cases
reproduce the old-ON traps and pass for pristine/OFF/corrected-ON. Six toy
compensated row results match the exact oracle and differ from forced fallback;
a separate mixed-reactive check preserves the sampled reactive behavior.

The [actual PSP and paired PMOS research result](validation/ihp-pmos-compensated-pair-2026-11-10.json)
is **negative**: both rebuilt pristine and compensated PSP time out at the
unchanged 90-second limit (90.004 and 90.003 seconds). Both raw files contain
headers only, with no numerical samples. There is no convergence improvement,
KCL result or measured residual comparison to report. Independent review verifies
exactly two native attempts and all input/output identities; the separate earlier
staging failure launched no native process. The PSP pristine and feature-off
modules are byte-identical. The feature-on module preserves all 27 non-RHS
physical functions and metadata; all 13 resistive rows and seven reactive
expressions were reviewed. Those structural and arithmetic results do not prove
a circuit repair. The subsequent
[bounded observation](validation/ihp-pmos-compensated-observation-2026-11-10.json)
confirms actual gate-row helper engagement: all 244 accepted sampled results
match their supplied cached expression exactly. The same current cycle remains,
so helper fallback or helper rounding does not explain those selected gate rows.
A further [matrix capture and independent exact solve](validation/ihp-pmos-mna-capture-2026-11-10.json)
distinguish two contributions:
about 8.208e-15 A from the changing assembled system and 6.003e-15 A from solve
rounding. This is not a solver-only diagnosis. An offline replay reproduces both
native solutions bit-for-bit; exact-residual-oracle refinement removes their
solve error but does not remove the assembly difference. The subsequent [intrinsic-gate observation](validation/ihp-pmos-gp-policy-standalone-2026-11-10.json)
proves the two sampled GP rows reject compensation solely for negative-zero
products, despite nonzero exact targets. A separately built signed-zero-safe
experimental compiler retains the original final-zero fallback and physical
functions. Its module alone, with unchanged production ngspice and default
Sparse, completes all 20 original jobs and 560 points at the original deadlines.
Independent readback passes KCL and prior-reference overlap. The original
multiplicity check still rejects the results; every one of its 140 body-current
offsets matches the model source's deliberately unmultiplied gmin contribution
within 2.02e-27 A. The rejected audit is preserved. A separately reviewed source-backed
scaling contract passes all 560 terminal comparisons and 14 contract/fault tests
with the same tolerances. The isolated source-app pilot also passes through the
existing project-specific custom-runtime path. Neither result changes application
defaults or establishes calibration. Full native refinement is no longer on the immediate critical path. The debugger route remains
stopped after its permission failure. Neither the application compiler nor model
runtime has been replaced.
No model coefficients, tolerances, runtime defaults or family status are
changed. The estimate remains 74%, low confidence 55-82%, not a test-count fraction.

**Reviewed follow-on candidate:** this batch was prepared separately from
`fb4919d8df5ed3ef7571853276617a48c5fc57f5`, preserving that frozen base
throughout local verification. The base's Windows, Linux and aggregate source
checks pass in [run 42825689665](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/42825689665).
The new app integration and evidence were published to the existing PR branch
as `eb0018c9c024588358b3f4f12f0af6a0581da937`. Its hosted source lanes now
and one complete installed workflow pass as recorded above, while the failed
duplicate remains unresolved. Its
inventory has 95 gaps, versus 98 on the prior base.

The isolated complete static replay finishes in 457.890 seconds within the
unchanged 900-second deadline. Independent comparison preserves all 777,005
previous facts and adds exactly 40 dependency-only facts, removing three gaps:
777,045 items and 95 gaps in this reviewed follow-on candidate. Lossless reconstruction
is byte-exact; historical and published reports remain unchanged.

Exact unchanged Magic 8.3.684 and Netgen 1.5.300 build locally against
verified dependencies. The existing IHP resistor baseline passes 30 rotated
layouts and detects all 90 deliberate faults, with implementation unchanged.
The new [raw guard-via run](validation/chunk7-ihp-guard-vias-local-2026-11-10.json)
finds genuine all-four-side 100% corner-width/spacing failures. A distinct
[corner-safe routing profile](validation/chunk7-ihp-guard-corner-safe-local-2026-11-10.json)
then passes 42 native positive layouts and 105 intended fault rejections.
The correction explicitly adds 0.25 um2 Metal2 and changes 56 to 54 Via1 cuts;
other device masks and all 18 unaffected cases remain unchanged. Of the controls,
84 reach LVS rejection; 21 guard shorts fail the extracted-port contract before
LVS. The original failures are retained, not relabelled as native equivalence.
This finite profile is not the default app or an installed acceptance.
The explicit [app option](IHP_GUARD_CORNER_SAFE.md) is now implemented in the
isolated candidate, preserving defaults and rejecting untested dimensions and
terminal-access combinations. Its source GUI evidence covers six model/rotation
cases, 18 controls and two legacy projects; all six saved GUI projects separately
pass local native DRC/LVS. An additive packaged producer and exact-candidate
installed verifier are implemented for Linux and Windows, with six positives and
15 fault controls. The old 60-positive/165-fault installed gate is unchanged.
Actual frozen installed execution of the new option remains pending.

The [IHP PMOS measured-reference lane](validation/ihp-pmos-measured-reference-blocker-2026-11-10.json)
authenticates 140 manufacturer-measured points at the header's 27 C, not the
filename's 300 K label. The existing pinned compiler builds all six unchanged
model modules. The final bounded comparison completes 84 nominal points before
the fourth gate reaches its 90-second native convergence deadline; remaining
nominal points and all interface-control jobs are unexecuted. Full audit correctly
rejects the incomplete batch. Partial residuals are diagnostics without fitted
parameters or acceptance thresholds. A subsequent [controlled official-fix diagnostic](validation/ihp-pmos-official879-diagnostic-2026-11-10.json)
proves the affected retry branch executes and the patch changes observed state,
but both identically built engines still reach the 90-second deadline. It is not
a remedy; the application runtime remains unchanged. Instrument uncertainty and
held-out-data provenance remain missing even if numerical completion is fixed.

The subsequent [app-integrated candidate](validation/chunk7-ihp-guard-integrated-validation-2026-11-10.json)
passes all 14 source-feedback stages in 434.543 seconds with 1,725 tests and 18
explicit skips, including independent readback of the new guard GUI. Full local
core discovery then passes 4,823 tests with 81 explicit skips in 1,220.538 seconds
(1,224.949 seconds including process overhead). All 2,464 source identities are
unchanged before and after both lanes. These are source regressions, not hosted
or installed acceptance. Independent reviews verify cross-platform packaging
contracts and all retained artifact manifests, hashes and split mappings.
The full Ubuntu managed-runtime archive and Docker builder are unavailable
locally, so native Debian prototype tools are not substituted into installed
acceptance. The prior published branch remained unchanged throughout local verification.

All 13 [final source-feedback stages for this evidence batch](validation/chunk7-isolated-follow-on-validation-2026-11-10.json)
pass in 356.794 seconds with 1,690 tests and 18 skips against 2,452 source identities.
This is an exact isolated snapshot before subsequent app-option work, not hosted
or installed acceptance. Native results and verified compact evidence bundles
remain separate. No model, reliability, calibration or full-family gate changes;
Chunk 7 stays 74%, low confidence 55-82%, subjective rather than measured acceptance.

**November 10 subsequent configuration replay:** the current authenticated
inventory has **777,005 items and 98 remaining source gaps**. The
[three-configuration replay](validation/chunk7-xschem-config-complete-inventory-2026-11-10.json)
adds exactly 110 unevaluated GF180 configuration facts and removes only three
gaps, preserving all previous facts, remaining gaps and source identities.
It finishes in 461.464 seconds within the unchanged 900-second limit. The IHP
configuration with Tk callbacks and both menu files remain excluded. Historical
reports and the v1 reconstruction remain unchanged; a separate cumulative
storage delta reproduces the exact complete v2 report.

All thirteen [configuration source-feedback stages](validation/chunk7-xschem-config-source-feedback-2026-11-10.json)
pass locally with 1,639 tests and 17 skips in 377.993 seconds, including actual
pinned source-cache replay. Final storage/CI changes also pass their affected
259-test unit and 739-test device stages plus release checks. Preceding published
candidate `8fec49215fa4332897f44312baead817b69794d3` passes hosted Windows,
Ubuntu and aggregate source feedback in
[run 42822402279](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/42822402279).
These results remain separate from fresh installed acceptance, which is pending.

The [IHP conditional-facts review](validation/ihp-resistor-conditional-facts-2026-11-10.json)
finds official resistor current-density values with an explicit 11-year/105 C
condition, but their INFORMATION classification is not a pass/fail guarantee.
Undefined width/contact-current mapping and absent derating/power laws prevent
adding a safe/unsafe screen. Temperature-coefficient measurement domains are
not recast as operating limits; SKY130 LI2 and sheet-resistance applicability
remain unresolved. No operating, reliability or calibration gate is promoted.
Chunk 7 remains **74%**, low confidence **55-82%**, not verified acceptance.

**November 10 remaining-gate follow-through:** a separate MOS static-screen
repair preserves nonzero decimal gate voltages such as `1e-400 V`, which
previously underflowed to zero and incorrectly selected the 16 V drain
allowance. All 102 source-boundary visits are compared with independent
rational arithmetic; the existing float behavior, authenticated limits and
unknown applicability dimensions remain intact. The
[MOS record](validation/chunk7-mos-exact-number-repair-2026-11-10.json) retains
26 focused passing tests and does not claim electrical or installed acceptance.

Six exact Apache-2.0 KLayout wrapper/stub sources now have a bounded static
reader: 84 declaration facts including 20 literal dependencies, with logger and
license-only files explicitly supplying no device rules. The
[wrapper record](validation/chunk7-klayout-wrapper-inventory-2026-11-10.json)
retains 177 affected passing tests and independent source-identity readback.
The [complete authenticated replay](validation/chunk7-complete-source-inventory-2026-11-10.json)
finishes in 467.259 seconds within the unchanged 900-second deadline. It retains
all 776,811 previous facts, adds exactly 84 reviewed facts and removes precisely
six gaps: **776,895 items and 101 remaining inventory gaps**. Every remaining gap
record and source identity is unchanged. The historical report is preserved.
A small authenticated storage delta reconstructs the exact complete report
byte-for-byte; this is source enumeration, not device qualification.

The [current model-source review](validation/chunk7-missing-model-review-2026-11-10.json)
checks new official and third-party leads but leaves all four exact bindings
unavailable. The third-party coil's missing substrate terminal, fixed coupling
and unresolved licensing/calibration prevent treating it as an equivalent
catalog model. The separate
[official HBT update assessment](validation/chunk7-hbt-update-applicability-2026-11-10.json)
finds that the newest upstream mismatch fix changes mechanisms absent from the
bundled nominal model; no blind model replacement is made. Complete limits,
calibration and physical/installed gates remain open. Estimate stays **74%**,
low confidence **55-82%**. A separate [LI array dynamic record](validation/sky130-li-array-dynamic-2026-11-10.json)
retains 24 passing application/native/analytic transient and noise-density
processes over four historical arrays, 27,282 positive raw samples and six
successfully detected deliberate faults. The corrected ngspice47 runtime and
actual Linux dependencies are authenticated. Independent raw replay passes;
compact evidence retains all raw outputs, exact sources and applicable notices.
This is finite model linkage using historical physical inputs, not fresh
extraction, calibration, reliability limits or installed acceptance. Combined
source feedback remains separate from the preceding published repair's suite.

The [follow-through validation record](validation/chunk7-follow-through-validation-2026-11-10.json)
separates exact source snapshots: the MOS/wrapper batch passes all 4,693 tests
(80 explicit skips) in 1,220.499 seconds. The combined cache/dynamic snapshot
passes all thirteen stages with 1,621 tests and 17 skips in 382.308 seconds.
Final storage-only and portability changes pass their affected required stages
and a second full byte-for-byte report reconstruction. Fresh hosted and
installed acceptance for the newly published candidate remains pending.

**November 10 exact-candidate and VPP repair:** work continues from PR #70
candidate `3dcf4484a109b5a083898815eaaee6f8cd1116d7`. The completed
[desktop run](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/42511675151)
passed eight of nine jobs, including Windows installed acceptance. Linux failed
its host-side physical identity comparison, so subsequent Linux device-class
and installed gates did not run. The authenticated Linux diagnostic archive
retains all five passing physical probe checks and the exact clean frozen
candidate. The host's comparison value and failing Git operation were not
retained; a reproduced status-query timeout shows how general UI identity
lookup can discard a successfully read commit. This is a diagnosed verifier
failure, not a new installed pass or permission to relabel the failed run.

The verifier now requires an explicit full candidate, checks Git HEAD before
and after execution, and retains the clean/frozen-build and executable guards.
Both platform callers pass their selected candidate. Fresh-output and
executable-mutation controls prevent stale or changed evidence from passing;
Git and GUI deadlines are unchanged. Failed comparisons now retain expected
and reported identities. These changes require fresh hosted/installed acceptance.

A separate executable VPP defect is repaired: JSON
`5.5000000000000000001 V` against zero was rounded down to `5.5 V` and falsely
accepted. Exact bounded decimal parsing/output and subtraction now preserve
sub-float boundary violations, very small opposite-plate values and large
common-mode cancellation. The original source/model identity and all unknown
applicability dimensions remain unchanged. This is a correctness repair to a
static plate-voltage screen, not a new model or operating-envelope qualification.

All thirteen local source-feedback stages pass in 369.8 seconds: 1,576 tests
with 17 explicit skips, GUI smoke checks and unchanged source identities.
The exact published repair `77ef33a7894e6c0a21d06925597a3624312e9f0b`
then passes all 4,674 local tests (80 explicit skips) in 1,159.5 seconds.
Fresh hosted Windows feedback exposed a test-fixture path alias mismatch:
Windows TEMP uses a short name while the verifier correctly resolves the long
path. Canonicalizing the fixture root preserves every production guard and
passes all eleven affected tests locally. Corrected candidate
`d119d88f8ea5a31abd8804cf8a4c8dbf5545d918` then passes both hosted
Windows and Ubuntu source-feedback jobs and their aggregate in
[run 42817018280](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/42817018280).
No fresh installed pass is claimed.

The [repair record](validation/chunk7-exact-candidate-vpp-repair-2026-11-10.json)
separates retained historical evidence, current source verification and pending
installed acceptance. Four absent required bindings, complete operating and
reliability envelopes, calibration, 107 remaining inventory gaps and the other
physical/extracted requirements remain open. Chunk 7 stays **74%**, low
confidence **55–82%**; no family or completion gate is promoted.

**November 8 blocker-focused work:** PR #69 was merged into `experimental`
as `62da73a718fa0758bfc42e1738088d06b6ce7319`. Work continues on
`codex/chunk7-blockers-20261108` with three agents. Candidate
`2c6df3053fe60630d68f19208f4ce890a1626795` is published in
[draft PR #70](https://github.com/jonahsaunders/IC-Design-Studio/pull/70). The estimate remains **74%**,
low confidence (55-82%); no full-family completion is claimed.

The [resumed source replay](validation/chunk7-embedded-reference-integration-2026-11-08.json)
closes 27 explicitly reviewed source-inventory gaps with 958 facts. The complete
report contains 776,811 items and **107 remaining inventory gaps**. All 775,853
previous items and remaining gap records are unchanged. Both hosts pass 356
affected tests; complete audits match byte for byte (609.313 seconds on Windows,
276.621 seconds on native Linux, within the unchanged 900-second deadline).
The interrupted November 7 attempts remain separate. The initial scratch
comparison's repository-path join was corrected before accepting the full delta.

The [finite model-source integration](validation/chunk7-model-sources-2026-11-08.json)
passes 87 tests per host, including all eight exact default-package reconstruction
tests. It adds an original three-port reader and an independently checked fixed
IHP center-tapped example: all nine responses at 82 frequencies agree between
the retained circuit in Windows/Linux ngspice and independent MNA. Six unchanged
GPL source files, the complete license and attribution are retained. This does
not supply a parameterized four-terminal catalog binding or measured calibration.

The same integration retains Apache-2.0 SKY130 documents and an executable
`abs(V(c0)-V(c1)) <= 5.5 V` check for nine available exact VPP bindings. Body,
shield, common-mode, temperature and reliability applicability remain unknown.
New alternate-package generation no longer copies the default-only dimensions
and M5 description into every VPP choice; the bundled historical revision and
its exact reconstruction remain unchanged. The missing unsuffixed VPP choice
remains unavailable and is not aliased to `_nhv`.

The installed-case work reproduced a real delivery defect: managed staging
omitted `package.json`, which MOS grouping authentication requires. The original
full pilot passed all 17 capacitor cases and failed at the first MOS grouping
case after native DRC/LVS passed. The integrated fix preserves the existing manifest
and its saved lock; independent staging checks pass on all three affected
packages, and the formerly failing managed MOS case now passes. The corrected source pilot now passes all 35 expected outcomes in 326.593
seconds, with independent raw readback, 70 GUI export checks and 35 offline
source reconstructions. The integrated implementation passes 205 affected
tests per host. Both desktop workflows now require the new installed checks;
fresh frozen Windows/Linux acceptance remains pending. These source-development
observations do not replace installed acceptance.

Four required model bindings, complete operating/reliability envelopes,
calibration and remaining source/physical/installed gates still prevent chunk 7
completion. [Source feedback](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/42509942355)
and [packaged desktop acceptance](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/42509955844)
were launched for this exact candidate. Both source lanes exposed one obsolete
CMIM regression that required the managed manifest to be absent. The
[corrected regression](validation/chunk7-cmim-staging-regression-2026-11-08.json)
checks exact manifest delivery and preserves CMIM independence by deleting only
that manifest and requiring identical results, including the original tamper
controls. The full 229-test IHP group passes on both hosts (90.547 seconds on
Windows, 25.162 seconds on native Linux; unchanged 300-second deadline). Both
original failure artifacts are retained. The superseded desktop run was
cancelled because its full suite includes the same obsolete assertion.
Replacement hosted and packaged acceptance remains pending; no new release
or full-family acceptance is claimed.

**November 7 schematic inventory and header correction:** the
[fifth disposition report](qualification/source-dispositions-2026-11-07-v5.json.gz)
enumerates eight generated schematic views and six versioned literal views,
adding 24,080 facts and reducing unresolved inventory entries to **134**.
All 751,773 previous items remain unchanged; the full report now contains
775,853 items across the same 43,671 source identities.

The parser now preserves valid multiline Xschem headers. Eighteen embedded
Verilog views and one IHP launcher/simulator-property view remain gaps with
accurate explanations; their unsupported content is not marked complete.
All 75 historical orphan-header sources keep exactly the same diagnostics
and declaration lists. Literal placement, dimensions, labels and references
do not establish connectivity, model bindings or device qualification.

The [cross-host integration](validation/chunk7-schematic-integration-2026-11-07.json)
passes 307 affected tests per host (one Windows skip, none on Linux). All 7,106
frozen files over `0e103b5` remain unchanged. Complete reports match byte for
byte after 431.938 seconds on Windows and 274.175 seconds on native Linux,
within the unchanged 900-second limit. Independent raw-field, routing and full
report comparisons pass. The original scratch probe error remains separate
from accepted results. All original qualification gates and the engineering
estimate of 74%, low confidence (55–82%), remain unchanged.

The schematic checkpoint is published as
`31698709c487f36262663861ea2254cab22092b9` in
[draft PR #69](https://github.com/jonahsaunders/IC-Design-Studio/pull/69).
Its [exact-candidate hosted checks](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/42411635964)
passed both platforms and the required PR check. The full artifact-retention
collector was interrupted by the November 7 pause, so no completed local
artifact readback is claimed for this run. PR #69 is now merged.

**November 7 legacy-symbol inventory:** the
[fourth disposition report](SOURCE_DISPOSITION_AUDIT.md#restore-the-fourth-november-7-report)
enumerates eight pinned headerless Xschem symbols and one Qucs component view:
nine previously opaque sources and 145 additional facts. All 751,628 previous
items remain exactly unchanged; the complete report has 43,671 source identities,
751,773 items and **148 explicit inventory gaps**. Pins, bus references and
extra power attributes remain distinct. The Qucs identifiers `C_IHP`, `cmim`
and `cparasitic` do not establish model equivalence or resolve the external
symbol reference.

The [cross-host integration](validation/chunk7-legacy-symbol-integration-2026-11-07.json)
passes 283 affected tests per host (one Windows skip, none on Linux). All 7,101
frozen files over `f62b9ff` remain unchanged. Complete reports match byte for
byte after 498.000 seconds on Windows and 279.747 seconds on native Linux,
within the unchanged 900-second limit. Independent raw-source, routing and
full-report comparisons pass. The original numeric-token finding, reverted
line-ending change and test-harness import-path failure remain separately
retained. No source-completeness, device, operating-range, physical or installed
gate is promoted. The engineering estimate remains 74%, low confidence
(55–82%). This batch is published as
`0e103b56b614b3ec7ef63f76cd964bbecbeddae1` in
[draft PR #69](https://github.com/jonahsaunders/IC-Design-Studio/pull/69).
Its [exact-candidate hosted checks](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/42410356947)
pass both platforms and the required PR check: 1,443 tests per host in all 13
unchanged stages (37 Windows / 17 Linux skips). The local
[retained receipt](validation/chunk7-legacy-symbol-hosted-source-feedback-2026-11-07.json)
verifies all 2,354 source identities against the complete isolated 7,104-file
candidate, exact merge-tree equality, both artifact digests and every extracted
member. The receipt and this status note remain local for the next appropriate
code/evidence push; they are not part of the published schematic checkpoint.

**November 7 checker and physical-layer inventory:** the
[third disposition report](qualification/source-dispositions-2026-11-07-v3.json.gz)
enumerates two CVC checker files and six physical-layer/stack files, closing
eight more previously opaque views with 484 source facts. The full inventory
now retains 43,671 source identities, 751,628 linked items and **157 explicit
gaps**. All 751,144 previous items and all remaining gaps are unchanged.
Independent raw readback preserves the repeated ITF layer, the XS active-device
exclusion and the unevaluated Python lookup; none supplies a missing simulator
model or a qualified operating limit.

The [cross-host integration](validation/chunk7-cvc-physical-integration-2026-11-07.json)
passes 257 affected tests on each host (one Windows skip, none on Linux), with
all 7,096 frozen files unchanged over `96ad7a5`. Complete reports match byte for
byte: 449.500 seconds on Windows and 259.585 seconds on native Linux, within the
unchanged 900-second audit deadline. Normal and optimized-Python tests, exact
path/revision rejection controls and independent raw-field checks pass. The
initial copied-reader temporary-folder errors remain separate from final
acceptance. All completion gates and the 74% estimate (low confidence, 55–82%)
remain unchanged.

This checker/layer batch is published as
`f62b9ff5f034e2bfcd7560c07ea4f3c31a0dcb7b` in
[draft PR #69](https://github.com/jonahsaunders/IC-Design-Studio/pull/69).
Its [exact-candidate hosted checks](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/42408853850)
pass both platforms and the required PR check: 1,417 tests per host in all 13
unchanged stages (37 Windows / 17 Linux skips). The
[retained receipt](validation/chunk7-cvc-physical-hosted-source-feedback-2026-11-07.json)
verifies all 2,352 source identities against the complete isolated 7,099-file
candidate, exact merge-tree equality, both artifact digests and every extracted
member. This post-publication evidence follows with the legacy-symbol batch.

**November 7 IRSIM/XCircuit completion within the source inventory:** the
[second disposition report](qualification/source-dispositions-2026-11-07-v2.json.gz)
enumerates all 22 pinned IRSIM configuration files and all eight XCircuit
library/configuration files. These 30 previously opaque views now contribute
6,540 source-linked facts; 165 other inventory gaps remain. Independent raw
readback verifies 484 IRSIM device declarations, 288 XCircuit objects and 1,146
pin labels, while retaining ten template/pin discrepancies and both literal
numeric-variable reads. No simulator binding or operating limit is inferred.

The [cross-host integration](validation/chunk7-xcircuit-irsim-integration-2026-11-07.json)
passes 217 affected tests per host (one Windows skip, none on Linux), with all
7,089 frozen files unchanged over `b81278c`. Both complete audits produce the
same report bytes: 512.641 seconds on Windows and 262.975 seconds on native
Linux, each within its original 900-second audit limit. Independent comparison
preserves every previous item except 1,115 corrected source-line fields across
23 Tcl files, each checked against its authenticated raw line. Normal and
optimized-Python raw-population and rejection controls also pass. This is source
accounting, not electrical, physical, installed or full-family acceptance.
The engineering estimate remains 74%, low confidence (55–82%).

This batch is published as `96ad7a50f1d06dfdeb5ff078dbe584b3c1a97589`
in [draft PR #69](https://github.com/jonahsaunders/IC-Design-Studio/pull/69).
Its [exact-candidate hosted checks](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/42407324784)
pass both hosts and the required PR check: 1,377 tests each in all 13 unchanged
stages (37 Windows / 17 Linux skips). The
[retained receipt](validation/chunk7-xcircuit-irsim-hosted-source-feedback-2026-11-07.json)
verifies all 2,348 source identities against a complete isolated 7,092-file
candidate, exact merge-tree equality and every downloaded artifact member.
This allows later working-tree development without changing the accepted
candidate. The post-publication tracker/receipt follows with the checker/layer
batch; no installed workflow is restarted.

**November 7 source-completeness follow-through:** checking the
original inventory criterion exposed declarations that earlier source-file
counts did not enumerate. The new versioned GF/IHP inventory adds all 458 GF
SLIB symbols and 1,672 declared pins; independent readback matches every original
blob. Its complete Windows run retains the prior malformed-source diagnostic
and makes no device-qualification claim. Additional readers now enumerate
Liberty JSON, Qucs-S/Digital views, GNUCAP plugin/parameter declarations, and
configuration and extraction inputs. The [full disposition report](SOURCE_DISPOSITION_AUDIT.md)
accounts for 43,671 source identities and 744,604 linked items, with **195
explicit inventory gaps**. Independent readback verifies the entire source/item
linkage, target sets and gap status. Three parallel agents handled the source
audit, independent review and immutable desktop evidence.

The [combined source verification](validation/chunk7-source-dispositions-integration-2026-11-07.json)
passes 166 affected tests per host (one Windows skip, none on Linux), with all
7,081 captured files unchanged over base `18a1d63`. Both complete native Linux
reports match their Windows artifacts byte for byte. The disposition replay
takes 256.558 seconds and retains its expected `GAPS` exit; no inventory or
device gate is promoted. The original missing-reference comparison race is
preserved separately from successful follow-through, and the Windows producer's
unretained terminal result is explicit. The original completion conditions
and 74% engineering estimate remain unchanged.

This checkpoint is published as `b81278c333cba36e02f400229d1e442f1c43abfd`
in [draft PR #69](https://github.com/jonahsaunders/IC-Design-Studio/pull/69).
Its [exact-candidate hosted source checks](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/42404966150)
pass both hosts and the required PR check: 1,326 tests each in all 13 unchanged
stages (37 Windows / 17 Linux skips). The retained
[hosted receipt](validation/chunk7-source-dispositions-hosted-source-feedback-2026-11-07.json)
verifies all 2,345 source bindings, candidate/merge-tree equality, both artifact
ZIP digests and every extracted member. This post-publication tracker/receipt
follow-up accompanies the next appropriate code/evidence push; it does not
restart the installed run.

The [separate Linux installed CMIM readback](validation/chunk7-fa01ffb5-installed-linux-cmim-readback-2026-11-07.json)
passes for immutable `fa01ffb5`: 432 selected raw capacitor files and 14 additional
integrity receipts are verified, with all 7,005 candidate source files unchanged.
The [final Linux installed result](validation/chunk7-fa01ffb5-installed-linux-result-2026-11-07.json)
records Linux success at the 19:29:15 UTC observation. Eight of nine jobs now
pass; Windows installed-app checks remain in progress with no failed step.
Selected release-validation readback binds the CMIM result to its independent
raw evidence. Selected ZIP-member verification does not establish full archive
digests or completion of the nine-job run.

At 19:56:43 UTC, the separate immutable Windows installed-app verification
has passed and checkpoint upload is in progress. Windows release-archive
assembly/execution and the overall nine-job result remain pending; no result
for newer application repairs is inferred.

**November 7 MOS grouping and shared-bottom capacitor repairs:** the ordinary
layout and saved-testbench flows now reject incorrect MOS finger/copy grouping
even when native LVS passes. The [separate grouping proof](MOS_GROUPING_VERIFICATION.md)
binds each physical diffusion group to its model and nets, supports retained
internal-net correspondence, and stops a failed saved bench before PEX and
post-layout simulation. Fourteen primary native cases and eight separate PMOS
cases produce the expected outcomes across GF180 C/D and IHP LV/HV; native LVS
remains separately reported. The [shared-bottom MiM extension](SKY130_MIM_SHARED.md)
removes a blanket rejection of unambiguous connected lower plates. Four native
layouts pass and six contact/reference faults reject; independent readback
verifies 319 native files on both hosts.

The [final combined source checks](validation/chunk7-mos-shared-integration-2026-11-07.json)
pass 575 selected tests per host (12 Windows / 11 Linux explicit skips), with
all 7,065 captured files unchanged and every stage below its 300-second limit.
Independent review passes 13 synthetic MOS geometry/parser controls and 83 MiM
geometry/reader controls. The initial Linux fixture-packaging omission and
earlier development failures remain separate from final acceptance. This source
change is published as `18a1d631fe45d5da9a08b092f7376c59a3940d15` in
[draft PR #69](https://github.com/jonahsaunders/IC-Design-Studio/pull/69).
Its [hosted source feedback](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/42398510807)
passes both hosts and the required PR check. The
[retained receipt](validation/chunk7-mos-shared-hosted-source-feedback-2026-11-07.json)
verifies 1,260 tests per host in all 13 unchanged stages (37 Windows / 17 Linux
skips), all 2,338 source bindings, and a synthetic merge tree identical to the
candidate. Both raw artifact ZIP digests and every extracted member are verified.
It is not part of the immutable `fa01ffb5` installed run.
The [dated separate desktop observation](validation/chunk7-fa01ffb5-installed-pending-2026-11-07-175346Z.json)
at 17:53:46 UTC retains seven successful jobs, Windows installed-app checks
and Linux resistor editor/native-layout checks in progress, with no failed step.
This post-publication tracker/hosted/pending-receipt follow-up accompanies the
source-disposition checkpoint. No full-family status, model-validity limit or installed claim
is promoted. The engineering estimate remains 74% (55–82%, low confidence).

**November 7 parallel-capacitor repair:** ordinary IHP `cap_cmim` multiplicity
previously failed saved-testbench preflight. The [reviewed extension](IHP_CMIM_PARALLEL.md)
now checks the project-bound intrinsic dimensions/counts and the complete native
capacitance graph for flat parallel units. Four native cases pass all eight
stages; three wrong-count/width controls fail LVS. Independent readback verifies
836 files and twelve finite complex AC samples. The
[final source integration](validation/chunk7-cmim-parallel-integration-2026-11-07.json)
passes 255 affected tests per host (one explicit skip each), in 80.963 seconds
on Windows and 33.711 seconds on native Linux. All 7,048 captured files remain
unchanged, and 49 independent controls pass. Initial reader failures and the
superseded pre-UTF-8 snapshot remain separate. The change is published as
`5b20e6c667112964fc7857b65bde2a68ec5e35bf` in draft PR #69.
Its [hosted source feedback](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/42394651926)
passes both hosts and the required PR check: 1,235 tests each in all 13 stages
(37 Windows / 17 Linux skips). The [retained receipt](validation/chunk7-cmim-hosted-source-feedback-2026-11-07.json)
verifies all 2,326 source bindings and a merge tree identical to the candidate.
Both original artifact ZIP digests and all extracted members are verified.
This post-publication receipt accompanies the MOS/shared-bottom repair. The fix
is not included in the immutable `fa01ffb5`
installed run below. Complete device and installed parallel qualification remain
open; the engineering estimate stays 74% (55–82%, low confidence).

**Earlier published inventory candidate:** `590daef062cf002d5b71e382ec5eaa5f63e4c51e`
is in [draft PR #69](https://github.com/jonahsaunders/IC-Design-Studio/pull/69).
Its [required hosted source checks](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/42390973114)
pass on Windows and Linux, along with the required PR check. The
[retained receipt](validation/chunk7-inventory-hosted-source-feedback-2026-11-07.json)
verifies the merge tree equals the candidate tree and all 2,318 bound source
files match. Each host passes 1,223 tests in all 13 stages (37 Windows / 17 Linux
skips), in 666.813 / 333.264 seconds; every child remains below 300 seconds.
Both downloaded artifact sets are retained and independently rehashed.
This post-publication receipt accompanies the parallel-capacitor repair;
the audited inventory code, complete reports and original integration records
were published in `590daef`.

**Previous published source candidate:** `c04c993af82de0a97769b34a61355daa948dc7c0`
is published in [draft PR #69](https://github.com/jonahsaunders/IC-Design-Studio/pull/69).
Its [source checks](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/42384096028)
pass on Windows and Linux, including the new licensed L2n0 reference. The
[retained receipt](validation/chunk7-c04c993-hosted-source-feedback-2026-11-07.json)
verifies the merge tree equals the candidate tree and all 2,310 bound source
files match. Each host passes 1,175 tests in the original 13 bounded stages
(37 Windows / 17 Linux skips), in 661.438 / 317.625 seconds. Every child remains
below 300 seconds. The original dependency-setup failures and both successful
artifact sets are retained together. This receipt accompanies the source-inventory
integration described below.

**Separate full-desktop candidate:** `fa01ffb566ba1fa1903dec58dabd9838a901712d`
predates the reference-only addition and remains immutable during acceptance.
Its [source checks](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/42379665001)
pass on both hosts. The [retained receipt](validation/chunk7-fa01ffb5-hosted-source-feedback-2026-11-07.json)
verifies the merge tree equals the candidate tree and all 2,299 bound source files
match. Each host passes 1,172 tests in 13 stages (37 Windows / 17 Linux skips),
in 553.515 / 312.689 seconds; every child remains below 300 seconds.
The [full desktop rerun](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/42379707594)
is pending. At 17:04 UTC on November 7, candidate verification, both release-tool
jobs, both digital-runtime jobs and both package jobs pass. The
[Linux package receipt](validation/chunk7-fa01ffb5-linux-package-2026-11-07.json)
retains the completed raw log: 4,270 core tests pass in 1161.313 seconds with 49
explicit skips. The [Windows package receipt](validation/chunk7-fa01ffb5-windows-package-2026-11-07.json)
retains 4,270 passing core tests in 2018.076 seconds with 62 skips, completed
installer assembly and the immutable handoff. Windows is running frozen digital
qualification; Linux has passed native MiM layout and is running the selected
MiM geometry/electrical workflow. The [dated pending receipt](validation/chunk7-fa01ffb5-installed-pending-2026-11-07.json)
retains the earlier 16:55 observation and all seven completed raw job logs.
Installed completion and final archive acceptance remain unverified for this candidate.
The earlier source receipt was published separately without restarting this
immutable desktop run. Full chunk completion still requires the
missing bindings and family applicability evidence described below.

**November 7 source-completeness integration:** three
parallel agents extended the [complete SKY130 release inventory](SKY130_RELEASE_INVENTORY.md),
the [GF180/IHP interface inventory](UPSTREAM_SEMANTIC_INVENTORY.md), and
independent parser/source review. SKY130 covers all seven archives and 12,823
files, including external pin-set comparisons for 428 selected HD cells. Its
final audit, 25 focused Windows tests and 25 independent checks pass. The report
retains generated facts, source hashes and notice identities; copied headers,
prose and expressions were replaced with fingerprints. The GF180 parent and
all seven submodule graphs are added alongside the separately selected primitive
revision. GF180/IHP covers 29,520 file entries, 11,707 authenticated sources and
84,756 interface records, with all 641 selected GDS files interpreted. There are
zero parser gaps and one retained old-GF `.endl` mismatch; the report correctly
remains `GAPS`, not complete semantic acceptance.
The [combined verification](validation/chunk7-source-inventory-integration-2026-11-07.json)
passes 88 affected tests per host (one Windows skip, no Linux skips). Both full
reports reproduce byte-for-byte on native Linux; all 7,038 captured files remain
unchanged. SKY130 and GF180/IHP replays take 191.838 and 68.051 seconds. The
[independent provenance review](validation/chunk7-source-inventory-provenance-2026-11-07.json)
verifies 20 notice identities and the generated-content boundary. Original
snapshot bytes and finalized evidence are retained separately. These additions
are published in `590daef`; its separate hosted source feedback passes as
recorded above.
Explicit missing models, malformed-source diagnostics, unknown library
options and unproven runtime mappings remain open. This is source coverage,
not full device acceptance; the estimate remains 74% (55–82%, low confidence).

**November 7 historical-source follow-through:** the
[VPP history review](validation/chunk7-vpp-history-review-2026-11-07.json)
checks three original 2020 snapshots. None supplies the missing unsuffixed model.
The current `_nhv` simulation model has four terminals, while its layout CDL
exposes three and ties the body to C1; these interfaces must not be conflated.
No authoritative equivalence to the missing catalog entry is established.
The required binding remains unavailable, with no model or alias imported.

**November 7 additional source check:** the
[GDSFactory review](validation/chunk7-gdsfactory-source-review-2026-11-07.json)
verifies five pinned Apache-2.0 source files. Its coil models are two-terminal
series R-L approximations, including the function named `inductor3`; the pad
remains an empty placeholder. Its RF material definitions do not supply a full
frequency or temperature envelope. No missing binding is resolved or model
imported. This review is published in `c9a81a0`. The current
matrix check passes consistency for 302 entries and still reports unqualified.

**November 7 new measured source:** the [IHP L2n0 reference](IHP_L2N0_REFERENCE.md)
retains two measured dies and both original/simplified layouts directly from
IHP under Apache-2.0. All eight upstream file identities are verified. The
application parser agrees with independent complex matrix conversion, and both
layouts survive project save/reopen and GDS/OASIS exchange. The one-port export
discrepancy and missing applicability/uncertainty definitions remain explicit;
this is a new reference import, not a new solver run or catalog model binding.
The [separate reference validation](validation/ihp-l2n0-reference-2026-11-07.json)
passes 30 affected tests and both complete audits on each host (one Windows
symlink skip, no Linux skips); all 7,019 captured source files remain unchanged.
This reference-only addition postdates desktop candidate `fa01ffb5` and does
not inherit its pending installed or archive acceptance.
The first hosted reference run `42383838452` fails both source lanes at module
loading: fast feedback installed desktop dependencies but omitted the existing
pinned numerical qualification dependencies. Those failures are retained.
Fast feedback now installs `requirements-qualification.txt` as the full core
suite already does, and reports import errors directly. The 23 affected local
checks pass; the fresh hosted verification at `c04c993` passes on both hosts as
recorded above. No check is skipped to accommodate the missing dependency.
No family is promoted; the estimate remains 74% (55–82%, low confidence).

**November 7 release-archive follow-through:** candidate `19dfbe2` passes both
package jobs and both installed-app test sequences, including the new IHP
capacitor checker gate. Full desktop run `42303725949` nevertheless fails both
release-archive checks. Linux rejects 25 valid case-distinct terminfo filename
pairs; Windows detects a changed solver Python bytecode cache in the installed
tree. These failures remain retained. The published repair uses target-specific path
identity and prevents solver imports from writing bytecode; exact archive hashes,
Windows alias rejection and all existing qualification gates remain required.
The original GF180-tested solver launcher is retained byte-for-byte in a new
historical manifest; changed or missing copies fail the matrix check. The
original production record and its scope remain unchanged.
The [repair and retained failures](validation/chunk7-release-archive-repair-2026-11-07.json)
include independent raw readback of 432 installed-capacitor evidence files per
host. Final local feedback passes all 13 stages and 1,172 tests per host (38
Windows / 16 Linux skips), in 625.077 / 233.106 seconds. All 7,004 snapshot files
remain unchanged during each run. Hosted source feedback passes as recorded
above; fresh installed and release-archive acceptance is pending. This closes neither full-family
qualification nor release acceptance; the estimate remains 74% (55–82%, low).

**November 6 hosted source follow-through:** exact candidate
`19dfbe2af822f1ea60ce1606007aeec2e1b9f388` in [draft PR #69](https://github.com/jonahsaunders/IC-Design-Studio/pull/69)
passes [both hosted source lanes and the required PR check](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/42303681050).
The [retained hosted receipt](validation/chunk7-hosted-source-feedback-2026-11-06.json)
verifies that GitHub's merge tree equals the candidate tree and all 2,295 bound
source files match. Each host ran 1,165 tests in all 13 stages (37 Windows / 17
Linux skips); source execution took 617.110 / 331.177 seconds, respectively,
with every child below its unchanged 300-second deadline. Both downloaded
artifact sets are retained and independently rehashed. This resolves the local
timing uncertainty for hosted source feedback. Exact-candidate
[full desktop acceptance](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/42303725949)
has completed with release-archive failures described above. Both package jobs pass completely (Linux `128196735691`,
Windows `128196735570`), including both full core suites and installer assembly.
The retained logs report 4,267 core tests on each host (49 Linux / 62 Windows
skips), taking 934.224 / 3045.564 seconds, with no historical catalog error.
The difference from the earlier 4,254-test failure includes ten
tests previously blocked by `setUpClass` and three new regression tests.
Both installed-app jobs began at approximately 01:50 UTC on November 7
(`128261874515` Windows, `128261874621` Linux). Their application checks pass,
but their final release assembly fails; neither complete job is accepted.
The source and failure records accompany the November 7 repair; acceptance of
that later candidate is recorded separately.
Chunk 7 remains approximately 74% (55–82%, low confidence), with no family or
matrix promotion.

**November 6: the latest desktop failure is reproduced and repaired in source.**
Exact candidate `b8372151e8664ba66b52005731e906cc1eac6214` failed both hosted
core suites: 4,254 tests per host, one historical catalog authentication error
each, and installed acceptance skipped. The
[source repair](validation/chunk7-retained-platform-source-repair-2026-11-06.json)
retains the original platform module from Git and verifies it against the
unchanged October 15 evidence hash. Current platform staging and retry behavior
remain separately tested. All 121 historical inputs are now bound into fast
feedback; altered or missing snapshots fail even with a valid live-path decoy.

Final local feedback passes all 13 stages and 1,165 tests on each host
(38 Windows / 16 Linux skips). All 6,996 captured source files
remain unchanged during each final run. Windows took 8678.3 seconds;
native Linux took 337.2 seconds, excluding preparation and evidence
copying. Windows recorded an anomalous roughly 8,002-second IHP test duration
despite the unchanged configured 300-second process wait; host clock/suspension
behavior was not diagnosed. These local timings do not prove the hosted runtime
budget. Earlier standalone-launch, Windows stage-timeout and scheduler-overlap
failures remain retained. A two-process rendezvous replaces the synthetic
scheduler's timing assumption; an intentionally serialized executor must fail.
Four bounded contract groups preserve the complete ordered test
selection, every assertion and the original 300-second child deadlines.
The hosted source results above supersede the earlier source-feedback pending
state. Desktop acceptance failed final release assembly as noted above; local
source success does not replace that gate.

The [bounded current-source review](validation/chunk7-public-source-review-2026-11-06.json)
checks current SKY130/GF180 changes and IHP main/dev model inventories. It does
not establish a replacement for the unsuffixed SKY130 VPP binding or the three
IHP bondpad/inductor bindings. The IHP bondpad remains an empty placeholder.
The [license and reuse review](CHUNK7_PUBLIC_SOURCES.md) verifies that all ten
already-retained measured-coil reference files remain byte-identical upstream.
The existing October 21 reproduction keeps its scope; this is not new calibration
coverage. New upstream GPL stackups and CPU/GPU examples are identified with
their compatibility limits for future work. No duplicate reference bundle or
unverified replacement model is added.
The additional pinned SemiMod/DMT importer is explicitly GPL-3.0-or-later, but
processes IHP's existing measurements and supplies no new temperature/reliability
definition. Its license and source hashes are recorded; it was not executed.
IHP's open measurement-data request #1284 supplies no data attachments, and the
latest documentation branch leaves the reviewed process specifications unchanged.
Required operating/reliability applicability, calibration and remaining
physical/extracted classes remain unresolved. Chunk 7 stays **74%**, low
confidence **55–82%**; no device, family or matrix status is promoted.

**November 4: normal source setup and saved-testbench integration accepted.**
The [ordinary workflow record](validation/ihp-cmim-managed-saved-bench-2026-11-04.json)
passes 34 digital and seven physical setup checks, then both eight-stage IHP
saved-testbench cases with automatic model selection and the separate explicit
control. Independent review checks the actual readiness record, source/model
bindings, raw capacitance graph and finite AC results. Readable native Windows
rendering is separately verified using hidden real widgets and normal scrolling;
the earlier offscreen missing-glyph captures retain their limitation. The setup
elapsed time includes host sleep/resume and is not an active-runtime benchmark.

Published `995bbcac` also passes all three [source-feedback jobs](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/41763498512).
[Independent readback](validation/chunk7-995b-hosted-feedback-2026-11-04.json)
verifies 2,248 source bindings, 2,539 archive members and 1,131 tests per host
(37 Windows / 17 Linux skips), including the unchanged formerly failing test.

The older `39b24815` desktop candidate passed both package jobs but failed
installed acceptance on both platforms because its shipped backend omitted the
public IHP checker resource bundles. The [reviewed packaging repair](validation/ihp-backend-packaging-2026-11-04.json)
now stages all 105 source-locked resources and notices, rejects changes during
copying and passes 40 focused tests per host (one Windows skip). Its fresh built
and installed acceptance remains pending. Application backend source is unchanged
by this packaging-only repair; no full-family gate or matrix status is promoted.

Storage follow-through removed 25,203 obsolete setup files (4,983,525,790 logical
bytes) after a fresh complete archive/file audit. The full recovery archive and
current ready setup remain intact. No Windows administrator access was used.

**[Current model-handoff correction](validation/ihp-managed-handoff-boundary-2026-11-03.json).**
The published `2d371303` source exposed an overbroad model requirement in both
[hosted feedback runs](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/41762196988):
a plain resistor-asset transfer unexpectedly required simulation models. The
correction now requires an actual saved testbench, matching the supported IHP
simulation route. The original failing test is unchanged. Without an ambient
runtime payload, Windows passes 58 focused tests (one skip), native Linux passes
40, and independent review passes eight. These suites overlap. Both original
hosted failures remain recorded as failures; the superseded desktop candidate
was cancelled and its local setup deliberately interrupted without Ready or GUI
acceptance. Fresh ordinary setup, GUI and hosted acceptance for this correction
remain pending. At 02:46 UTC, older `39b24815` had passed Windows core and
interface checks and was building its installer; Linux packaging had passed.
No complete-family gate changed; the engineering estimate remains 74%.

**Latest publication observation (2026-11-04 01:26:29 UTC).** The saved-testbench
repair is now published as [`1c34cf41`](https://github.com/jonahsaunders/IC-Design-Studio/commit/1c34cf41026d9a1e3dd55808b1b51be8a4ec88be).
All three [fresh source-feedback jobs](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/41752333923)
pass. The [paired independent artifact audit](validation/chunk7-1c34-hosted-feedback-2026-11-03.json)
verifies all 2,246 source bindings, 2,537 archive members, eleven stages and
1,113 tests per host (37 Windows / 17 Linux skips), including all sixteen new
regressions. Candidate and synthetic merge share the exact Git tree.
The separate `39b24815`
desktop candidate has passed Linux packaging; at 02:34 UTC Windows is in its
full core tests, with no failed steps observed. Installed acceptance is unfinished.
That older candidate does not cover the newer saved-testbench changes.
Ordinary setup and real GUI follow-through are also in progress in the existing
task-private runtime state, to examine automatic IHP model selection without
bypassing readiness. No new normal-GUI or installed pass is claimed. This paragraph
records the observation time above; the published `1c34cf41` changes and the
later source candidate remain distinct.

**[Reviewed local follow-through](validation/ihp-managed-physical-handoff-2026-11-03.json) (pending final acceptance).** A genuine ordinary
setup passed all 34 digital and seven physical checks on the existing runtime.
The normal source GUI then reproduced an unconfigured IHP saved-testbench
simulation failure, while the explicitly configured control passed all eight
stages. The reviewed automatic physical-model handoff passes 155 Windows tests
(one skip) and 93 Linux tests (two skips), without overriding explicit choices
or adding model requirements to DRC/LVS-only checks. Its first final setup
attempt failed on a Windows WSL file-transfer permission error; the exact
captured equivalence request subsequently passed unchanged. The underlying OS
cause remains undetermined. A reviewed, three-attempt transfer retry preserves
mandatory source/target hashes and passes 51 focused tests per host (one Windows
skip). The combined frozen source still requires a fresh normal setup and GUI
pass. No readiness record was fabricated and the failed attempt stays failed.
These source repairs are part of this publication candidate. The separate electrical
saved-testbench and characterization routes still require compatible locally
configured models; this physical handoff does not qualify their automatic use.

Both reviewed changes are published on `experimental`: the multiplicity milestone
as `6e998477` and the desktop profile repair as `39b24815`. The fresh
[desktop run](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/41745895103)
has passed both release-tool checks, the runtime build and clean installation;
Linux packaging has now passed; Windows core tests are still running. [Source feedback](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/41745872768)
passes all three jobs. [Independent retained verification](validation/chunk7-39b2-hosted-feedback-2026-11-03.json)
binds all 2,238 source files to actual synthetic merge `b4e1838`, all 2,529
archive members, and eleven stages/1,097 tests per host (37 Windows and 17 Linux
skips). The actual seeded GUI regression passes on both hosts. The
[timestamped publication observation](validation/chunk7-profile-publication-2026-11-03.json)
records the exact candidate and current stages. No new installed pass is claimed.

**Saved-testbench reference and single-unit capacitance-graph source gate closed.**
The [reviewed application repair](IHP_CMIM_SAVED_BENCH.md) retains the original
simulation netlist and uses a separately source-bound Magic LVS reference.
It also retains the original hierarchical export, which moved a substrate edge,
and selects a same-process flat export only after checking every edge and the
intrinsic device against raw extraction. The managed route authenticates the
same pinned saved contract without requiring an unstaged `package.json` file.
The [source acceptance record](validation/ihp-cmim-saved-bench-2026-11-03.json)
passes the complete eight-stage workflow at both rotations and detects actual
wrong-width and reversed-wire LVS faults. Independent review checks all 450
native files, literal masks/labels, source/model bindings and six raw AC points.
Windows runs 137 focused tests with one expected skip; Linux runs 61 with none.
A real Windows-to-WSL direct source dispatch verifies 163 staged PDK inputs,
142 returned artifacts and three AC points. Its old setup receipt is explicitly
unchanged: this checks transfer/dispatch outside normal GUI readiness and does
not establish normal setup or installed acceptance. All 6,978 native source
files remain unchanged. Compact evidence and independent review are retained.

The bounded graph keeps SUB internal and floating. Actual simulator convergence
warnings and transient operating-point recovery remain explicit; correct linear
AC does not establish a physical DC operating point. General arrays, mixed-device
hierarchy, calibrated accuracy and operating/reliability envelopes remain open.
These newer source changes are outside the running `39b24815` desktop candidate.
Chunk 7 stays **74%**, low confidence **55–82%**; no full-family gate was promoted.

The earlier reviewed batch is published as `71fb991`. It adds reproducible
IHP capacitor enclosure/contact checks (12 boundary cases and six deliberate
faults), an independent reader, and a 76 KB public physical-evidence subset
for the process-control comparison. Fresh native reproduction passes all
14 electrical cases and four altered-input controls; Windows independently
replays the evidence. The [publication observation](validation/chunk7-enclosure-publication-2026-11-03.json)
records the exact source and independent review. Its
[source feedback](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/41696983923)
passes all three jobs. [Retained verification](validation/chunk7-71fb-hosted-feedback-2026-11-03.json)
binds both archives and 2,232 source files to synthetic merge `b41b5e7`; each
host passes eleven stages and 1,087 tests (37 Windows and 17 Linux skips).
At 19:39 UTC both older desktop candidates have passed Linux packaging.
The `04ce9bce` Windows runtime step has passed and GUI checks are running;
`d767f71` Windows is running its full core tests. No new installed acceptance
or complete-family promotion is claimed. The estimate remains 74% because
mandatory family requirements are still unresolved. The older publication
observation keeps its original timestamp and pending states.

**Selected physical multiplicity and linked electrical milestone completed, published as `6e998477`.**
The [reusable workflow](IHP_CMIM_MULTIPLICITY.md) now checks ordinary catalog
m=2 against two explicit units and actual unfiltered extraction. Four physical
positives at two rotations and six meaningful physical/reference faults pass
independent readback. Six electrical runs cover three deterministic capacitor
sections, with 162 route/point observations against independent RC equations.
Windows and Linux reproduce the exact complete electrical report; 50 focused
tests pass on each host (one existing Windows platform skip). A real cross-host
derived-error mismatch was corrected with deterministic arithmetic, preserving
exact report equality and numerical thresholds. Original failures are retained.
Independent review and compact archive readback are complete. The 6,965-file
source snapshots remain unchanged. These finite class/linkage checks do not
close the remaining family applicability, calibration, PEX or installed gates.

Both later desktop candidates passed Linux packaging but failed their Windows
core suite at the same `modelparam:w` inspector lookup: one failure in 4,200
tests at `d767f71`, and one in 4,207 tests at `04ce9bce` (62 skips each).
Their installed acceptance was consequently skipped. Both authentic failure logs
are retained, and neither original run is relabelled as passing.

The [reviewed profile-isolation repair](validation/ihp-cmim-profile-isolation-2026-11-03.json)
gives the capacitor probe an explicit private INI file with fallbacks disabled.
An isolated saved Layout workspace reproduces the old delayed-restore failure;
the repaired probe preserves selection and passes its complete real GUI
edit/save/reopen/export lifecycle. The hosted profiles were not captured, so
this is a reproduced mechanism rather than recovery of their exact contents.
Both hosts ran 66 focused tests with one expected platform skip each; no tests
failed. Native source overlays and original snapshots remain unchanged, and
independent review and compact retention are complete. Existing assertions and
timeouts remain intact. Fresh desktop acceptance of the repaired commit is the
next gate; source success does not establish a packaged or installed pass.
Chunk 7 remains **74%**, low confidence **55–82%**. Four unavailable bindings,
full operating/reliability applicability, calibration and broader physical/PEX
requirements still prevent complete-family qualification.

The [completed desktop acceptance](validation/chunk7-selected-installed-acceptance-2026-11-03.json)
passes all nine jobs at exact candidate `cbf9705`, including both installed
applications and execution of their release archives. Windows passes the repaired
pw2dn source reader; Linux passes the repaired array electrical reader. Both
hosts complete the selected array GUI/native/electrical workflow (30 inputs,
60 DC/AC analyses and 3,870 path samples), pw2dn checks and 19 bundled-default
ESD cases. Local verification binds sixteen selected receipt members and five
candidate source files; the compact archive is fully read back. This is authentic
hosted acceptance with selected local readback, not an independent replay of all
raw data or verification of the complete multi-gigabyte hosted archives.

The earlier published candidate `c76377d` passes eleven-stage hosted source feedback
on both platforms, but [desktop run 41567538709](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/41567538709)
fails the full core suite on both hosts. Its runtime build/clean installation,
early release tools and required Windows compiled-core load pass. The actual
failure is a GUI test creating widgets after an earlier recovery test retained a
core-only Qt application. A narrow local repair isolates the real widget checks
in a bounded child; fast feedback now runs the actual preceding recovery tests.
Independent review reproduces the order, preserves the parent application and
confirms genuine child assertion failures remain failures. The [combined reviewed repairs](validation/chunk7-desktop-source-repair-2026-11-03.json)
now pass all eleven Windows feedback stages (1,062 tests, 38 skips) and
the complete compiled-core Linux suite (4,200 tests, 57 skips). All 6,931
named source files remain unchanged. Full discovery also exposed and reproduced
a real headless Yosys/ABC deadlock; a scoped child-environment fix now passes
actual long-path synthesis and gate simulation with the original 60-second limit.
Exact original source snapshots preserve historical GF180/IHP records, without
transferring their physical qualification to the new application. Original failed
runs remain retained. A fresh hosted desktop run is still required. Neither original hosted failure is rewritten as a pass.

The newer ordinary IHP capacitor reference repair and installed capacitor gate
remain separate from the accepted `cbf9705` candidate. Fresh installed acceptance
of those changes is still required. The four unavailable electrical bindings,
full applicable operating/reliability ranges and remaining physical/extracted
classes remain open. No complete-family status or chunk gate has changed.

The reviewed earlier repairs and milestones are published as `d767f71`.
[Source feedback 41681564655](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/41681564655)
now passes all three jobs. Full ZIP SHA/CRC readback and all 2,224 source bindings
match the actual synthetic merge `3027d4c`, with eleven stages and 1,062 tests
per host (37 Windows and 17 Linux skips). The [hosted source record](validation/chunk7-d767-hosted-feedback-2026-11-03.json)
retains the archives and exact merge identity; it does not cover newer changes.
[Desktop acceptance 41681580250](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/41681580250)
has passed the candidate, release-tool and runtime build/clean-install jobs.
Both package jobs are running; installed acceptance has not passed yet. The
earlier [publication observation](validation/chunk7-source-repair-publication-2026-11-03.json)
retains its original timestamp and pending states.

The next reviewed source batch is published as `04ce9bce` and fixes a real missed
IHP wide-metal spacing violation,
verifies independently wired capacitor layouts and ordinary catalog exports,
and adds a reproducible process-control electrical comparison. Independent
review approves the finite geometry/electrical evidence. The [combined source record](validation/chunk7-spacing-integration-2026-11-03.json)
passes 4,205 compiled Linux tests (57 skips) and all eleven Windows feedback
stages, 1,074 tests (38 skips), against the frozen 6,938-file snapshot. A separate
six-file caller overlay passes 42 native tests, seven actual via cases, n/p HV
positives and deliberate body-open faults, plus real spacing-finding navigation.
Windows also passes the focused caller tests. The Windows outer wrapper retained
its live-checkout-change failure while independent readback verified the unchanged
test clone and all passing stages; this does not relabel that wrapper exit.
Full-suite results and later focused tests retain their distinct source identities.
New installed acceptance remains
required. The four unavailable bindings and mandatory family applicability,
reliability and broader geometry/extraction requirements remain unresolved.
These milestones do not justify a full-family promotion or an estimate increase.

Published candidate `04ce9bce` passes all three [hosted source-feedback jobs](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/41689154257).
[Complete retained readback](validation/chunk7-04ce-hosted-feedback-2026-11-03.json)
verifies both archives, all 2,229 source bindings at synthetic merge `4f0012ba`,
and eleven stages/1,075 tests per host (37 Windows and 17 Linux skips).
Its [desktop acceptance](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/41689153566)
passes the candidate, release tools and runtime build/clean-install stages; both
package jobs are running. The older `d767f71` Linux core suite has also passed
and packaging advanced to the final handoff. No new installed pass is claimed.
The [earlier publication observation](validation/chunk7-metal-spacing-publication-2026-11-03.json)
retains its original timestamp and pending states. The newer enclosure/public
reproduction work has separately reviewed source evidence; it does not inherit
the older candidates' hosted or installed acceptance.

Earlier candidate `51201ee` passes both desktop packaging jobs,
the runtime clean-install gate and hosted source feedback. Its
[desktop acceptance run](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/41228444877)
has finished with two installed failures. Linux passes the frozen app, physical,
MiM, optional/default ESD, pw2dn, IHP resistor and physical-array stages before
the final array electrical reader rejects saved coefficient types. Windows
passes bundled-default ESD but its pw2dn reference reader cannot start Git
after inheriting the isolated simulator environment.

Both defects have [reviewed source repairs](validation/chunk7-installed-repair-2026-11-02.json).
All 328 selected release/regression tests pass per host (13 Windows and one
Linux platform skips), with 6,890 source files unchanged. Astra independently
reviews both patches and replays all 60 retained Linux array cases: 3,870 path
samples, all original type failures reproduced, and eight rejected controls.
The selected-member diagnostic does not verify complete upstream artifact
digests or establish fresh installed acceptance. Original failed jobs remain
failed; the new exact candidate must pass the original complete gates on both
hosts. Full device envelopes, required unavailable models and physical/extracted
coverage remain open. This repair does not promote a family or change the
completion estimate.

## Current tracker

| Chunk | Work | Verified status | Work needed to close the gate / preserve the result | Expected progression |
| --- | --- | --- | --- | --- |
| 1 | Qualification matrix | **Defined; planning gate closed.** All bundled requirements have contracts and statuses. | Keep inventory, source identities and gaps current. Full upstream coverage and device limits remain visible in later work. | Maintenance as supported inputs change. High confidence in the existing planning status. |
| 2 | Toolchain | **Reference gate closed.** [Acceptance](validation/toolchain-2026-10-07.json). | Preserve the exact tested runtime scope; qualify changed distributed runtimes separately. | Mostly regression work unless engines or packaging change. |
| 3 | GF180 geometry | **Reference gate closed.** [Acceptance](validation/gf180-geometry-2026-10-07.json). | Maintain separate C/D geometry, timing and equivalence evidence for the declared production references. | Mostly regression work; new designs do not inherit qualification. |
| 4 | GF180 density | **Reference gate closed.** [Acceptance](validation/gf180-fill-closure-2026-10-09.json). | Preserve the six reference layouts' fill, exclusions and post-fill checks. | Mostly regression work; different floorplans need new evidence. |
| 5 | IHP geometry and fill | **Reference gate closed.** [Acceptance](validation/ihp-fill-closure-2026-10-11.json). | Preserve the declared counter/UART/APB geometry, connectivity and extracted-performance coverage. | Mostly regression work; device and full-chip coverage remain separate. |
| 6 | SKY130 public physical checks | **Approved public-baseline gate closed.** [Acceptance](validation/sky130-public-baseline-2026-10-16.json). | Maintain local DRC, antenna, LVS, density/fill and generic export for the versioned baseline and its exclusions. Full foundry signoff remains excluded. | Stable baseline with regression work. The user-approved narrower boundary applies only to this chunk. |
| 7 | Device families | **In progress.** Current inventory: 289 partial entries, four unavailable bindings and nine utilities. The two source-resolved default bindings and declared array workflow now pass selected installed gates on both hosts at `cbf9705`; newer capacitor acceptance remains pending. | Resolve required model bindings; finish source-backed operating ranges, physical/extracted geometry classes and upstream process-option coverage; verify the applicable installed workflows. | **Current critical path; high uncertainty.** Expect individual families to advance unevenly. More passing samples alone do not close the full gate. |
| 8 | Extraction and corners | **Pending formal qualification.** Coupon, extraction and corner tooling already exists. | Cover required routing layers/vias/device parasitics, coupling/fill and independent RC corners against source-backed references; execute the complete required condition pairs. | More structured once device and corner inputs are settled. **Medium-to-high uncertainty:** GF180/IHP additional independent RC data is an explicit gap. |
| 9 | Analog blocks | **Pending formal qualification.** Amplifier, reference and other example workflows provide a starting point. | Freeze per-process numerical specifications, then qualify mirror, differential pair, amplifier, reference, oscillator, noise/statistics and relevant IHP bipolar/RF cases before and after extraction. | Substantial design-and-verification iteration. **Medium-to-high uncertainty** from corner failures, startup, stability and parasitics. |
| 10 | Larger digital and mixed-signal designs | **Pending formal qualification.** Counter/UART/APB and teaching mixed-signal flows provide groundwork. | Lock a larger controller and per-target mixed-signal demonstrator; cover functionality, clock/reset crossings, actual interfaces, all-mode timing and final physical checks. | Existing flows should help. Planning can overlap chunk 9 once device/RC inputs are usable. **Medium-to-high uncertainty** at scale and at analog/digital boundaries. |
| 11 | Complete test chips | **Pending.** Macro and block results do not establish complete-chip acceptance. | Assemble the actual chip/pad/package configurations; pass final physical, electrical, ESD/latch-up, current-density/voltage-drop and I/O/package checks. | **Likely the next major bottleneck after device qualification. Very high uncertainty** until chip, pad, package and reliability inputs are defined. |
| 12 | Delivery and tapeout | **Pending.** Desktop packaging and export verification exist, with incomplete full-scope acceptance. | Qualify exact Windows/Ubuntu deliverables and reproduce complete handoffs; satisfy the existing gate's written manufacturing acceptance for the exact design and revisions. | Software packaging is relatively predictable after inputs freeze. **Manufacturing acceptance has no defensible date** before a target and its requirements are resolved. |

“Closed” refers to the recorded gate and its exact reference scope. A changed
PDK, tool, design or required condition needs its own evidence. Pending chunks
can have useful code and successful samples without having a completed gate.

## Latest work and retained checkpoints

**November 3 enclosure/contact class completed at finite source scope.** The
[reusable enclosure workflow](IHP_CMIM_ENCLOSURES.md) now runs twelve boundary
cases and six faults from public repository sources. It covers one-sided Metal5
enclosure and the explicit TopVia1 contact alternative at both rotations. Below-
limit cases yield MIM.c or MIM.d, legal cases are clean, and all boundary cases
pass strict LVS. Four contact/topology faults complete extraction and stop at the
specific port guard; two reach failing LVS for the expected property or pin
errors. The complete independent reader passes on Linux and Windows and rejects
missing/substituted faults, extra reference directives and incomplete evidence.
The pilot cannot satisfy the full selection. Astra independently checks all
eighteen fresh contexts, 54 DRC reports and retained source identities. Other
contact/enclosure topologies, parasitics and installed/electrical applicability
remain open; this does not promote a complete family.

**November 3 public reproduction prerequisite closed.** The [process comparison](IHP_CMIM_PROCESS_CONTROL.md)
now defaults to a 75,922-byte repository fixture with twelve unchanged historical
native members and both applicable licenses. The complete separately retained
15 MB archive is optional. Fresh default commands pass fourteen native cases and
four altered setups, with independent numerical readback and Windows replay.
The original electrode mapping and numerical limitations remain unchanged. This
closes the public-input accessibility gap; omitted parent contents, fresh physical
extraction, calibration and installed acceptance remain outside this claim. The
[validation record](validation/ihp-cmim-public-reproduction-2026-11-03.json) binds the
public assets, source delta, tests and recovery archive. The estimate remains
**74%**, low confidence **55–82%**.

**November 3 wide-metal correction and isolated capacitor class.** The original
public decks miss the selected 220 nm Metal5 gap where the source rule requires
240 nm. A [separately versioned native check](IHP_METAL_SPACING_SUPPLEMENT.md)
corrects subset shielding while preserving both complete original decks and all
their findings. Independent native regression covers 44 selected contexts across
M2–M5. Six [independently wired capacitor layouts](IHP_CMIM_ISOLATED_SPACING.md)
retain two extracted devices, four ports and strict LVS; both rotated below-limit
gaps produce the required finding, and legal gaps stay clean. Five physical/reference faults
retain their actual failure causes. Ordinary two-device catalog exports pass at
both rotations, and a wrong-width parameter causes native property/pin errors.
The original false passes remain archived. Other physical classes and fresh
installed acceptance remain open.

**November 3 process-control comparison.** Fourteen native nominal-model cases,
four altered setups and independent raw readback establish the selected physical
electrode mapping and reproduce the [published measurement setups](IHP_CMIM_PROCESS_CONTROL.md).
The model remains voltage-independent: endpoint target differences are −760 and
−240 ppm. The selected temperature target residual is about 0.0587 ppm; area and
perimeter decomposition matches the model coefficients only. Missing target
tolerances, monitor geometry/de-embedding and applicable reliability limits remain
open. The independent reader now rejects injected passives, overrides and extra
control commands even with recomputed hashes. Compact, fully verified archives
retain the native outputs, failures, source bytes and independent reviews. The
estimate stays **74%**, low confidence **55–82%**.

**November 3 shared-electrode capacitor spacing milestone.** Six complete
[imported two-capacitor layouts](IHP_CMIM_SPACING_BOUNDARY.md) now have independent
native readback: 0.58 µm gives the required MIM.b finding, while 0.60/0.62 µm
are clean, at both rotations. Strict LVS passes all six; independent unfiltered
extraction confirms two distinct devices before Netgen combines their parallel
connections. Four physical/reference faults are detected for their actual causes,
and nine independently corrupted records are rejected. The original narrow-bridge
notch failure is preserved. Two compact, fully verified archives retain the
evidence and sources. This closes the selected shared-electrode spacing class;
isolated electrodes, other contacts/arrays, electrical applicability and installed
acceptance remain open. The estimate stays **74%**, low confidence **55–82%**.

**November 2 measured Windows CI repetition.** The completed older Windows
package log shows two 4,133-test suites, with 62 skips each. The first optional
build could not find MSVC; the installer performed the one successful compile
before the second suite. That repeated suite took **47m 46.412s**, within a
**60m 41s** installer step. The revised workflow requires compilation and native
loading before the retained first suite and verifies that binary before packaging.
It removes the second build invocation and repeated suite, not two previously
successful compilations. [Exact retained timing evidence](validation/chunk7-windows-package-timing-2026-11-02.json)
supports the amount of observed repeated work; net savings on the new candidate
remain unmeasured. The timing record accompanies this source-repair update.

**November 2 minimum-width/area source experiment.** Independent review verifies
ten [imported capacitor boundary contexts](IHP_CMIM_MINIMUM_BOUNDARIES.md), two
Magic positives and four exact fault causes. Six public contexts have zero
findings; two below-width contexts flag MIM.a and two below-area contexts flag
MIM.f, all with completed strict LVS. The retained source construction adds a
420 nm Vmim contact because the unmodified generator omits it at these sizes.
MIM.d checks a different contact layer; native enclosure coverage is not claimed.
The original producer assertion failure remains unchanged. Fresh replay and
independent raw readback confirm that missing/shorted contacts correctly stop at
the application's port guard before LVS; the other two faults reach failing LVS.
Three verified archives retain the sources, raw outputs, reviews and failures.
This is bounded geometry evidence, not a default PCell, installed, electrical or
complete-family pass. Four model bindings, full applicable envelopes/classes,
Vmim enclosure coverage and final installed acceptance remain open. Estimate
stays approximately **72%**, low confidence **55–80%**.

**November 2 Windows feedback repair.** Candidate `6521f4b` passes Linux source
feedback but its Windows fixture mocked a short-path spelling inconsistent with
the canonical path passed to the real inventory. Complete hosted archive readback
verified both outcomes and all 2,224 candidate source identities. The test now
checks actual filesystem inventory before supplying canonical mocked rows, while
retaining forbidden-directory pruning. Both Sol and Astra reproduce the original
failure with a real NTFS alias; 35 focused checks and separate pruning-before-
metadata controls pass. No production code, timeout or skip was changed.
The original hosted run remains failed; the corrected candidate now has a separate passing hosted record.

**November 2 installed capacitor gate and Windows CI repair.** The actual GUI
producer now exercises registry/catalog placement, parameter editing,
save/reopen and exports on the retained mask-only fixture. The independent
reader requires the same frozen executable to run two fresh managed native jobs,
normal runtime readiness, exact source/runtime identity, raw physical results
and the complete distribution bytes. Release preparation, assembly and
publication independently recheck the raw evidence and delivered archives.
Astra's 47 distinct focused controls pass, including actual source Qt lifecycle
readback and rejection of that source run as installed acceptance. The
[source integration record](validation/ihp-cmim-installed-source-integration-2026-11-02.json)
now binds 320 selected tests per host (16 Windows and seven Linux skips),
unchanged named source/runtime identities and a verified 735-file recovery
archive. An exact early-release selection passes 333 tests (12 skips) with only
the pinned KLayout reader available; the original seven missing-dependency
errors remain recorded. The two-line dependency fix is independently reconciled
with the original workflow identity. Genuine frozen runs on this new candidate
are still required. The reviewed
Windows CI change builds and loads the native core before the retained full
suite, then verifies source/compiler/DLL identity before packaging; standalone
build checks remain unchanged. This is implementation progress, not a device
promotion or another percentage increase. Current estimate remains **72%**,
low confidence **55–80%**.

**Current blocker closure work.** The ordinary freshly placed IHP `cap_cmim` reference defect is reproduced through both actual native routes on the unchanged published source. The source-bound repair now passes the complete nine-context native selection, all four meaningful physical faults and three malformed-reference controls, preserving simulation bytes and strict comparison. Focused regression passes 153 tests on each host (eight Windows and six Linux skips); all captured source identities remain unchanged. [Acceptance and retained evidence](validation/ihp-cmim-catalog-reference-2026-11-02.json) and [representation details](IHP_CMIM_LVS_REFERENCE.md) distinguish Magic X and public KLayout C views. Independent raw review and restored source/baseline retention pass. Both real Windows managed source handoffs also pass all six native stages, with 203 returned native artifacts verified and all 2,820 selected code files unchanged. The old setup record remains unchanged and correctly reports a changed backend; this is explicit reuse of a verified runtime, not ordinary setup readiness or installed acceptance. The repaired ordinary Magic and public KLayout workflows justify the modest reassessment to approximately **72%**, with unchanged low confidence (55-80%). Four required electrical bindings, full applicable operating envelopes/classes and exact installed acceptance remain open.

**November 2 complete IHP capacitor maximum-area milestone.** The [bounded source acceptance](validation/ihp-cmim-complete-boundary-2026-11-02.json) closes six complete imported rectangular layouts at below/at/above 5,625 µm² and both rotations. Four legal cases pass both public decks and strict LVS; two oversized cases fail exactly MIM.g while LVS passes. All four native faults are detected for their actual causes, including a complete wrong-width device with clean DRC and a property mismatch. Ten rehashed copied-evidence controls and five independently constructed geometry controls reject as expected. Astra independently checks all 1,808 raw files and the finite outcome matrix.

The actual application now shows that Magic does not check MIM.g, directs users to the existing public route, and records public execution only after verifying both deck identities. Both real 7 × 7 µm source-desktop routes pass all six native stages, with current project/result identities and readable coverage text. Final focused regression checks pass 101 tests on each host (one Windows platform skip, no Linux skips); release-document and syntax checks also pass. Initial rounding, wrong-reference and harness failures remain separately retained. The default PCell limits, physical rules and strict readers were not relaxed.

This closes a named physical submilestone, not a whole device family: electrical applicability at these dimensions, other physical classes, operating/reliability limits and final installed acceptance remain open. Chunk 7 stays approximately **70%** (low confidence, 55–80%); no dramatic increase is justified by this bounded result. The next family work is the remaining source-backed geometry classes and applicable envelopes, alongside the running installed candidate.

**November 2 installed-reader repairs.** The Linux producer now stores
physical coefficients as decimal values, matching the unchanged independent
reader; it retains the original numerical checks. The Windows checker restores
its reader environment before repeating immutable Git source verification while
native simulator calls keep their explicit isolated environment. The new
regression uses a private temporary Git repository, so source archives and
Linux file-only snapshots exercise real blob validation without needing checkout
metadata. Deliberately rehashed source changes still fail. All four changed
source/test files are bound to the independent review and both host receipts in
the [repair record](validation/chunk7-installed-repair-2026-11-02.json).
Only selected diagnostic files were downloaded; compact retained evidence avoids
another full multi-gigabyte desktop download. Fresh installed acceptance is
still required, and all original failure records remain unchanged.

**November 2 larger-cache and diagnostic cleanup.** C: free space increased
by **17.84 GB net** across this pass, bringing the last five measured passes
to **60.05 GB**. Docker reported 19.24 GB of regenerable unused build cache
removed; 475 old diagnostic traces and crash dumps occupied another 6.68 GB.
Docker's automatic disk reclamation reduced its virtual-disk allocation by
30.74 GB. These overlapping measurements are recorded separately and must not
be added to infer C: savings. Other filesystem activity affects the measured
net change; the difference is not attributed to a specific cause.

Docker encountered stale temporary socket errors on restart. Two socket-only
parent folders were renamed to retained backups while Docker was stopped;
normal startup then succeeded. All 46 listed container identities, nine listed
image tags/identities and six volume names/drivers match the prior inventory.
The engine still reports 47 containers and ten images, the same as before.
No containers, images or volumes were removed. Source, current runtimes,
qualification evidence and personal files remain preserved. No Windows
administrator access, factory reset or global WSL shutdown was used. Removed
build cache is regenerable; old diagnostic contents were not backed up.
The [cleanup record](validation/storage-cleanup-2026-11-02-v2.json) pins the
verified 32-payload audit archive and the final health/inventory receipt.
Chunk 7 remains approximately **70%** (low confidence, 55–80%). This local
housekeeping update makes no new scientific or hosted acceptance claim;
it adds no device qualification evidence.

**November 2 additional historical-output cleanup.** Removed 65,785
old test-output files and 6,127 empty directories after separate full
archive/original readback and fresh complete-set, identity and activity checks.
Every removed file is recoverable from a 197.78 MB verified archive with
original-path mappings; 20 protected source/archive boundaries remain untouched.
File allocation removed totals 4.77 GB. After retaining the recovery
archive and audit, C: free space increased by **4.30 GB** across this pass;
volume deltas and allocation are separate measurements. The last four passes
total **42.20 GB** of measured net gain. Exact receipts and recovery
pins are in the [November 2 cleanup record](validation/storage-cleanup-2026-11-02-v1.json).
Apparent runtime duplicates already share physical storage and were retained.
Active source/runtime roots, the Linux disk, personal files and prior evidence
are unchanged. No Windows administrator access, virtual-disk modification or
new scientific acceptance is involved. Chunk 7 remains approximately **70%**
(low confidence, 55–80%). The qualification and CI snapshot above remains the
October 31 snapshot; this local housekeeping update makes no newer CI claim.

**October 31 historical-output compaction.** Another **4.10 GB** of
net C: space was recovered in this pass, removing 36,393 files and
4,454 directories. The 27,182 old digital/layout and C7 test-output files
are retained byte-for-byte in two verified recovery archives occupying 91.66 MB,
with exact original-path maps. Six source/candidate boundaries remain untouched;
their four ancestor directories were excluded from the optional nonrecursive
empty-folder pass. File allocation, archive cost and actual volume changes are
recorded separately in the [v5 cleanup record](validation/storage-cleanup-2026-10-31-v5.json).
Two inactive dependency folders were removed after package-ownership and current-use
checks, retaining configuration, version records and all modified/unowned files.
Their package binaries require reinstallation before those old workflows are reused.
Across the last three cleanup passes, the measured net gain totals
**37.91 GB**. The active Linux disk remains preserved: its
233.91 GB host allocation contains about 200.74 GB of guest data. The difference
is not a verified reclaimable-space estimate. No Windows administrator access,
virtual-disk manipulation or scientific acceptance rerun was used. Original
result identities, archives, current sources and runtimes remain intact.
Chunk 7 remains approximately **70%**, with low confidence (55–80%). This
documentation update remains local for the next appropriate project push.

**October 31 further duplicate cleanup.** An additional **7.59 GB** of
net C: space was recovered by removing 65,480 verified duplicate work
archives and historical capacitor, metal, RF and desktop-test copies. Their
file allocation totals 7.64 GB; allocation and volume measurements remain
separate. All 5,645 unmatched regular files retain their verified content,
and 12 protected source/candidate boundaries remain excluded. The four fully
archived RF isolation trees were removed after complete file/directory checks;
the separately recorded empty-folder cleanup uses nonrecursive removal only.
In total, 6,464 directories were removed, including 4,064 confirmed empty folders
in that final pass. Directory and file allocation measurements are separate.
Canonical archives, exact restoration maps and independent reviews are retained
outside the dated workspace in the [additional cleanup record](validation/storage-cleanup-2026-10-31-v4.json).
Across this pass and the preceding broad cleanup, the measured net gain totals
**33.80 GB**. No Windows administrator access, new scientific acceptance or
qualification change is involved. Chunk 7 remains approximately **70%**, with
low confidence (55–80%). This tracker update remains local for the next appropriate push.

**October 31 broader disk cleanup.** Removed 247,588 old generated
files: disposable pip/npm/font caches, four inactive CAD dependency
environments, and archive-backed ESD, RF and restored desktop-checkpoint copies.
Their measured file allocation totals **26.29 GB**; the net increase in C: free
space across the pass is **26.21 GB**, recorded separately because background
activity and retained audit files affect the volume measurement. The
[cleanup record](validation/storage-cleanup-2026-10-31-v3.json) pins the compact
audit archive stored outside the dated workspace, including exact restoration
maps to the preserved canonical scientific archives. All five unmatched
preliminary workspace records remain. Current source/runtime roots and finished
CAD designs were excluded. The four old CAD dependency environments need
reinstallation from their retained package/config records before reuse; exact
dependency binaries were not backed up. No Windows administrator access was
used. This housekeeping changes no scientific result, family status or
qualification gate; chunk 7 remains approximately **70%**, with low confidence
(55–80%). This documentation update remains local for the next appropriate push.

**October 31 complete retained ESD numerical readback.** The
[bounded diagnostic](validation/esd-retained-numerics-2026-10-31.json) now covers
all 19 original conditions on each host: 196 previously executed native roles,
zero normalized healthy comparison error, and all 120 deliberate fault-role
comparisons detected across 720 device instances. Astra independently replays
all 784 selected members against original manifests and execution receipts.
Two fully rehashed numerical corruptions are rejected; the equal/opposite
drain/body-current control preserves current balance and still fails the
healthy comparison. The original helper used the standalone receipt schema;
that tooling failure is retained separately, and the corrected helper uses the
unchanged installed receipt validator. No solver was rerun and no staged-model
copies were created. The compact 2,317,294-byte archive and its explicit prior
metadata dependency are byte-verified; no full restored installed-reader replay
or full hosted-artifact digest verification is claimed. Original failed jobs,
staged-model/runtime qualification and fresh installed acceptance remain separate.

**October 31 hosted Linux storage repair.** The `6450b89` Linux packaging job
failed with `ENOSPC` during historical RF/MiM input reconstruction, before RF
simulation. The failed job's small complete diagnostics archive is retained and
its published digest verified; its decoded job log is retained separately.
The [reviewed repair](validation/ci-hosted-storage-repair-2026-10-31.json) removes
only three fixed, unused SDK directories on disposable GitHub-hosted Linux
workers, before payload/candidate downloads. It rejects local/self-hosted use
and changed or linked paths. Workspace and actual temporary-filesystem bytes
and inodes are checked before RF preparation and release assembly; final
diagnostics are retained after assembly even on failure. No PDK, runtime,
historical isolated source, scientific evidence or qualification gate is removed.
All 310 selected release and feedback tests pass on Windows and native Linux
(13 and one environment-dependent skips); Astra independently reviews the
final implementation. Fresh hosted execution at `51201ee` now passes the
initial storage check, pre-RF capacity check and complete RF stage, resolving
the prior failure at that stage. Later packaging and installed acceptance
remain pending; the operational floors are not complete-job peak guarantees.
The original failed run remains failed.

**October 31 additional obsolete-build cleanup.** The October 7 setup installer
was removed after independent identity and active-use review, returning an
observed **1,744,838,656 bytes (about 1.74 GB)** to C: during deletion. This is
additional to the preceding 5.1 GB cleanup. The portable package, source ZIP,
checksums and scientific evidence remain authenticated and available. Exact
recovery of the deleted historical installer is not established. Two older
runtime archives were inspected but preserved because their remaining use and
recovery were unresolved. After the full retained numerical readback was
archived, 720 newly expanded duplicate files were also removed, releasing
15,482,880 bytes of file allocation. Independent postchecks confirm the
archives, reused files, controls and records are intact; exact member paths
are recorded for restoration. The larger observed volume change includes
unrelated activity and is not attributed entirely to this cleanup. No Windows
administrator access was used.

**October 31 installed failure and source publication.** Commit `461a9b2` is
published on `experimental`; its [hosted source feedback](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/41151108281)
passes on Windows and Linux. The preceding [desktop acceptance run](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/41096461030)
has finished: both packaging jobs pass, and both installed jobs fail with
`Model selection or ordering` in the bundled-default ESD reader. The current
application emits five pinned headers, while the independently constructed
literal reference deliberately emits four. The [reviewed repair](validation/esd-installed-header-repair-2026-10-31.json) binds the
exact list to both package and execution role; it does not accept either list
interchangeably or change numerical requirements. Sixteen authentic saved
Windows/Linux decks reproduce the original reference-only error and pass the
corrected complete parser. Each host's 2,608 staged-model hashes match the pinned
package and archived manifests; the full artifact ZIP digest is explicitly
unverified because only authenticated selected byte ranges were retained.
All 304 selected release and regression tests pass on both hosts (12 Windows
and one Linux environment-dependent skips). The first local wrapper omitted
CI's test import path; both failures are retained and unchanged sources pass
with that existing import configuration. Fresh installed acceptance remains
required; the original failed jobs remain failed. Additional independent
readback of their retained nominal DC at 0 °C and drain AC at 27 °C finds zero
normalized healthy comparison error on both hosts and detects all four selected
DC fault classes. Those diagnostics do not recover the full installed gate.

**October 31 storage cleanup completed for the verified groups.** Five exact
obsolete/partial files and 11,278 byte-identical old extracted-application files
were removed after recovery, active-use and identity checks. C: free space rose
by 2,637,008,896 bytes and 2,520,420,352 bytes within the two deletion intervals.
The overall before-first/after-second snapshot gain was **5,132,324,864 bytes
(about 5.1 GB)**; intervening evidence writes explain why it differs from the
sum of interval gains. The removed files' allocated-byte total was
5,182,347,376. Independent postchecks verified all deleted paths and retained
permanent recovery archives, installer/source archives, scientific evidence,
unmatched files and active runtime/source roots. The old portable archive has
a permanent hardlink without extra archive allocation. No Windows administrator
access or disk compaction was used. Small temporary fixtures with unclear
ownership/recovery were preserved.

**October 31 Windows capacitor source route closed for its finite scope.** The
[reviewed Windows CMIM milestone](IHP_CMIM_WINDOWS_MANAGED_SOURCE.md) now covers
the actual source application's queued managed-Linux backend: one preserved
pilot plus five new jobs, both terminal drives, `cap_typ` and 27 °C. Both healthy
responses pass analytic current and conservation checks; all four deliberate
simulation-fault fixtures are detected. Twelve rehashed copied-evidence controls
are rejected. Astra independently replayed the results and verified the compact
322-object archive. Native solver command/environment details are reconstructed
from pinned source and returned inputs, rather than directly captured receipts.
This closes the selected Windows source-route gap; installed acceptance, other
conditions, extraction and the full family's operating requirements remain open.

**October 31 Windows LV source route closed for its selected fixture.** The
[reviewed LV Windows milestone](IHP_LV_WINDOWS_MANAGED_SOURCE.md) exercises the
saved asymmetric two-finger NMOS native view through the actual source Studio
and managed backend. Its 41-point DC and 31-point AC results match all retained
terminal references with zero normalized error; fifteen rehashed evidence
corruptions are independently rejected. The original representation failures
remain retained, and the prototype repair preserves the extracted geometry
and emitted circuit. Astra verified the 1,859-object archive. As with CMIM,
native process invocation details are reconstructed from pinned source and
returned inputs. This is source-route closure for one fixture, with installed,
PMOS, operating-envelope and full-family qualification still open. These two
new LV documentation files are included with the hosted-storage repair.
The historical source experiment retains its original immutable application
and runtime identities; it does not inherit the newer candidate identity.

**October 30 IHP capacitor requirements and existing-rule boundary.** The
[CMIM source checklist](IHP_CMIM_REQUIREMENTS.md) now ties the existing family
requirements to versioned public process tables, measurement conditions and
physical rules, with the original Apache license and attribution retained.
It distinguishes process-control measurements from operating ratings and
records the bias-independent model's missing voltage-coefficient behavior as
an applicability discrepancy against target-only source data. The
[MIM.g source boundary](IHP_MIM_G_BOUNDARY.md) exercises the existing application
KLayout checker at 5,624.625, 5,625.000 and 5,625.375 µm² and independently
confirms maximum-area findings of 0, 0 and 1. Six native deck runs and nine
corrupted-evidence controls are retained. The original producer remains failed
because it misread quoted category paths; the corrected independent readback
has a separate acceptance record. The bare polygons retain unrelated violations
and do not establish legal complete capacitors or installed acceptance.

**October 30 product follow-through, published October 31 as `461a9b2`.** The analysis
panel now has an opt-in IHP capacitor-only corner action. It preserves the linked
package, pre-existing global corners and other families' nominal sections;
the explicit choices survive undo/redo and reopening a saved project. Astra
reviewed the isolated candidate and both hosts' actual GUI and staged mixed-device
decks. The integrated source-feedback lane now requires its focused tests and
GUI check and hashes the complete selected IHP package. Final combined
[source feedback](validation/ihp-capacitor-ui-feedback-2026-10-30.json) passes all
eleven required stages on both hosts: 985 selected tests each (15 Linux and 37
Windows environment-dependent skips), the complete 60-case IHP
resistor GUI lifecycle and all three saved/staged capacitor choices. Observed
source times are 236.3 seconds on native Linux and 692.0 seconds on Windows;
setup and hosted queueing are excluded. The independently retained archives bind
all 2,205 selected source identities to the 6,860-file pre-publication snapshot.
The first Windows run exceeded the 300-second unit-stage deadline and its full
log also contains directory-junction fixture failures. The complete selection
is now divided into two required stages, with exact expanded-test coverage and
failure/timeout controls. A subsequent restricted-launcher run retained two
junction-creation errors. Actual ordinary-user preflight and the final unchanged
source replay pass with all protections required and no administrator access.
Both earlier failures are retained separately from the successful result. Both
`f633d2c` packaging jobs now pass; their installed bundled-default ESD checks
fail as recorded above. Neither establishes installed acceptance for `461a9b2`.
The first local managed-runtime setup used the changing development checkout;
it is retained as nonaccepting diagnostic evidence. Its replacement passes
genuine all-platform runtime setup from the immutable published-source snapshot
with all 6,850 source files and the backend identity unchanged before and after.
The actual Windows IHP simulation jobs follow this authentic readiness result.

**October 30 selected IHP source linkage passes; Windows follow-through pending.** Two isolated source
experiments address missing physical-to-electrical linkage. The standard LV MOS
adapter preserves the native extractor's per-channel junction areas, perimeters
and terminal order in an explicit saved/reloaded native-SPICE view; the original
catalog's different junction geometry remains a separate diagnostic. The CMIM
experiment uses retained positive 7 µm layouts, explicit project-local capacitor
sections and an independently calculated linear admittance reference. Astra
review caught and corrected input, model-selection and post-save validation gaps
before execution. Both use the exact published `f633d2c` source snapshot and
checksummed local IHP compiled models. The selected
[CMIM source milestone](IHP_CMIM_PROJECT_LOCAL_SOURCE.md) now passes all twelve
contexts and sixty actual processes: two rotations, three explicit capacitor
sections and both terminal drives. Astra independently reproduced the full
readback; all 24 width/disconnect fault instances are detected. The independent
admittance comparison passes with maximum normalized error 0.00920006.
Twenty-four rehashed corruptions of the one-context pilot are rejected by the
same reader. Its [retained record](validation/ihp-cmim-project-local-source-2026-10-30.json)
binds the verified 442-object archive; this does not qualify a shipped global
corner selector, Windows execution or parasitic extraction.
The [LV source experiment](IHP_LV_EXTRACTED_LINKAGE.md) has executed exactly eleven
native processes at the separately frozen input identity. Independent readback
passes: the saved physical view and retained native extraction exactly match
the literal reference's four DC/AC terminal currents for the selected asymmetric
two-finger NMOS coupon. Width, junction-area and perimeter faults are observable;
29 rehashed corruptions of copied evidence are rejected, including stale raw
data after aborted execution. The original catalog's different geometry remains
a separate diagnostic, with its actual current differences retained. Astra has
independently reproduced the complete result. Its
[retained record](validation/ihp-lv-extracted-linkage-source-2026-10-30.json) binds
the verified 1,245-object archive and an archive-only replay using restored
sources. Actual Windows application-to-managed-backend execution is next. The initial
reader correction from the proposed `v-sweep` label to the engine's actual
`v(v-sweep)` label changes no numerical requirement or native result. These
experiments do not change default catalog parameters, full-family statuses or
installed acceptance.

**October 30 combined candidate published: `f633d2c875669634173936e57285860b62ff08c9`.**
All 108 reviewed files are on `experimental`; all 3,019 checked source,
contract, runtime and requirements Git blobs match the tested bytes.
The [publication record](validation/chunk7-combined-publication-2026-10-30.json)
binds this commit to one fresh [desktop acceptance run](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/41096461030)
and the automatic [required source-feedback run](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/41096477635).
[Hosted source feedback](validation/chunk7-combined-hosted-feedback-2026-10-30.json)
passes on both hosts and its required aggregate: all nine stages and 978 tests
per host. Complete archive readback matches all 2,038 source identities and both
60-case IHP GUI inventories. The tested merge `8d4e84f4` has the exact candidate
and base as its independently verified parents. Observed feedback time is 392.0
seconds on Linux and 631.5 seconds on Windows, excluding setup and queueing.
Full desktop acceptance remains running. This post-publication status is
retained locally for the next implementation push so it does not restart acceptance.

The reviewed two-terminal SKY130 pw2dn binding, corrected Linux simulator,
versioned contracts and required Windows/Linux installed checks are now combined
on `experimental`. [Fresh source feedback](validation/chunk7-combined-pw2dn-feedback-2026-10-30.json)
passes all nine stages and 978 tests per host; complete raw inventories and both
60-case IHP editor outputs are retained. All 6,849 candidate source files are
verified. The initial five stale test fixtures and the Windows file-lock failure
remain recorded; their corrections preserve numerical limits and all prior gates.

The corrected simulator passes the [finite ESD and resistor source checks](CORRECTED47_ESD_METAL_SOURCE.md).
Packaging now retains authenticated corresponding sources and notices for its
actual collected libraries. Release consumers compare every accepted simulator
file and bundled library with the final archive. A stale parallel-resistor
desktop selector is fixed. Full frozen/installed acceptance for this exact
candidate is still required. Source inventory is 289 partial entries, four
unavailable bindings and nine utilities; accepted predecessor scope and full
family statuses remain unchanged. Chunk 7 stays **70% (55–80%, low confidence)**.

**October 30 repair published: `52049be725eda34922bc921dfdea6cbf14da0952`.**
All 24 reviewed repair and evidence files are on `experimental`; all 2,945
checked source/contract/requirements Git blobs match the tested bytes. The
[publication record](validation/chunk7-repair-publication-2026-10-30.json)
binds the exact commit to one fresh
[desktop acceptance run](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/41081330733)
and its separate
[required source-feedback run](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/41081347853).
[Hosted source feedback](validation/chunk7-repair-hosted-feedback-2026-10-30.json)
passes on both hosts and its required aggregate: all eight stages and 874 tests
per host. Complete archive readback matches all 1,497 source identities and both
60-case IHP GUI inventories. The tested merge `d1ae506a` has the exact candidate
and base as its verified parents. Observed feedback time is 237.2 seconds on
Linux and 428.8 seconds on Windows, excluding setup/queueing. Desktop acceptance
is still running; candidate and both release-tool checks pass. This status update remains local for the next
appropriate implementation push. No installed or full-family acceptance is
inferred. Chunk 7 remains **70% (55–80%, low confidence)**.

**October 29 desktop blockers and repairs.** The
[completed run readback](validation/chunk7-desktop-followup-2026-10-29.json)
retains the Windows failure and every downloaded diagnostic file. Its RF
branch, bias, transient and automatic-runtime checks passed before the stale
default selector stopped packaging. The repaired selector checks the exact
current package while keeping the historical identity separate. It also
verifies the installed assets. A Project Hub repair keeps an operation busy
until its queued result is applied, preventing premature close or replacement.
All 24 focused checks and the real Hub GUI pass on both hosts. The complete
current-default Windows RF check also passes: nine conditions, eighteen
independent references and 54 faulted instances, with the original runtime
guards intact. Its exact raw results and source bytes are retained.

The installed MiM contract now selects explicit historical and current package
pairs; its new current contract preserves the old scientific requirements. The
parallel-array producer likewise emits the exact current contract. Combined
feedback caught a stale test expectation and a missing historical Hub capture.
Both are repaired; the additive capture preserves the exact originally tested
GF180 bytes without changing historical acceptance or its validator. Independent
review and [combined feedback](validation/chunk7-desktop-repair-feedback-2026-10-29.json)
pass: all eight stages and 874 tests per host, including both complete 60-case
IHP editor inventories. The first Linux snapshot omitted a recently committed
evidence document; the corrected complete snapshot passes without an application
change. The exact tested repair is ready for a fresh desktop acceptance run.

The isolated [two-terminal pw2dn source candidate](SKY130_PW2DN_SOURCE_CANDIDATE.md)
passes independent Windows and Linux raw readback: nine conditions, three
geometries, 45 application runs and eighteen independent references per host.
Original failed captures remain rejected and retained. It is not yet bundled
or accepted as an installed application. The shipped Linux simulator fails the
RF guard; a retained corrected simulator passes native analytical RF and
capacitor checks and its proposed staging tests, but packaging, dependencies
and all installed gates still need acceptance. No family is promoted.

The source feedback completed October 30. Windows timestamps and monotonic
elapsed time cross a long host interruption; the retained total is not a
normal performance benchmark. No test deadline or numerical threshold changed.

The corrected simulator staging boundary also passes eight tests on native
Linux and seven on Windows with one POSIX-only skip; this is proposed packaging
evidence, not installed acceptance. Verified recovery archives retain every
byte of 21 redundant generated fault-control copies. Removing those copies
returned about 34 GB for Linux reuse without Windows administrator access or
disk compaction; primary runs and source snapshots remain preserved.

Chunk 7 remains **70% (55–80%, low confidence)**. This note is local pending
the next reviewed implementation push.

**Published reviewed candidate: `f67b8ff6377c96816392a0a91bcc2063fddd54ab`.**
All 89 reviewed files are on `experimental`; all 2,940 checked source,
qualification and requirements Git blobs match the tested bytes. The
[publication record](validation/chunk7-reviewed-publication-2026-10-29.json)
retains exact identities. [Desktop run 40931627021](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/40931627021)
was dispatched once and its exact candidate read back. Candidate and both
release-tool checks, runtime construction and clean runtime installation pass. Linux packaging passes; Windows stopped at a stale RF default-revision expectation. Fresh installed acceptance was skipped because the Windows package did not finish. The
[hosted source lane](validation/chunk7-reviewed-hosted-feedback-2026-10-29.json)
passes both hosts and its required aggregate: all eight stages and 858 tests
per host, with 33 Windows skips and 14 Linux skips. Independent archive readback
matches all 1,490 source hashes and both complete 60-case IHP GUI inventories.
The actual merge `88a83c04` has the candidate and base as its verified parents.
Observed source times are 547.4 seconds on Windows and 298.6 seconds on Linux,
excluding setup and queueing. The new default ESD and repaired IHP installed
gates remain pending.
This publication/status note is local for the next appropriate implementation
push. Chunk 7 remains **70% (55–80%, low confidence)**; no full family status
or completion gate is advanced.

**October 29 final reviewed source candidate.** The
[final source check](validation/chunk7-reviewed-integration-2026-10-29.json)
passes all eight required stages on Windows and native Linux: 850 unit tests
plus eight package checks per host, with the original five-minute limit for
each stage. Complete Linux discovery separately passes 4,027 tests with 71
environment-dependent skips before the runner-only stage split; all application
and qualification inputs remain unchanged, and the revised runner has twelve
passing regression tests. Both complete 60-case IHP GUI inventories are verified.
The Windows unsplit-stage timeout and earlier failures remain retained.

The candidate repairs the Windows IHP scheduling bottleneck, adds the reviewed
ESD default selection with separate mandatory installed acceptance, and fixes
exact historical-package reconstruction and GUI test isolation. Existing model
equations, numerical criteria, historical records and release gates remain
intact. Fresh exact-candidate desktop acceptance is the next required check.

The [current-package hierarchical-export companion](SKY130_CURRENT_HIERARCHICAL_EXPORT.md)
adds direct execution of the emitted child hierarchy. October 28 already had
broader, stricter electrical acceptance; the new experiment is additional
evidence with explicitly different conditions. Its initial new-gap claim was
corrected, and its colliding tools were kept out of the repository. No family
gate or completion estimate is advanced. Chunk 7 remains **70% (55–80%, low
confidence)**. This source publication note precedes the new desktop run.


**October 29 reviewed candidate integration.** The corrected ESD model now has
an actual bundled Project Hub selection path, preserved predecessor projects,
strict source identities and separate mandatory default acceptance on both
platforms. Its [candidate inventory](SKY130_ESD_DEFAULT.md) is 288 partial / five
unavailable / nine utility entries; this is not acceptance of the new default.
Source execution and independent raw readback pass on Windows and Linux: all
nineteen conditions, 98 native executions and 360 faulted instances per host.
The [complete source evidence](validation/sky130-esd-default-source-2026-10-29.json)
is retained with both upstream license texts and exact model/source identities.

The IHP Windows failure is diagnosed from retained evidence: 198 completed
workers (53 positives and 145 controls) reached the parent deadline without a
device-check mismatch. A reviewed two-worker scheduler retains every one of the
225 checks, serial geometry auditing, both deadlines and cancellation cleanup.
All fourteen scheduling regressions pass on both hosts; 225 actual Linux native
jobs pass in 122.8 seconds in a separate source experiment. That timing excludes
frozen managed-dispatch costs and does not replace installed acceptance.

Initial combined feedback found nine stale historical-package contract errors
and one current-revision expectation. Versioned replacement contracts now pass
141 focused Linux tests and independent Astra review; original contracts, model
equations, numerical criteria and historical acceptance identities remain intact.
The [combined source lane](validation/chunk7-final-integration-2026-10-29.json)
passes all seven stages and 848 tests on each host (34 Windows skips, 14 Linux
skips), including every one of the 60 IHP GUI cases. All 1,490 checked source
hashes agree. Observed source times are 444.7 seconds on Windows and 191.7
seconds on native Linux, excluding environment setup and queues.

Broader discovery found a shared SKY130 package-reconstruction defect and a
GUI test that reused another test's non-GUI application. The
[package repair](validation/chunk7-default-reconstruction-repair-2026-10-29.json)
passes 31 focused tests on each host without altering model or multiplicity
logic; original and current package identities remain separate. The GUI
assertions now run in a bounded independent process and pass with conflicting
Qt state deliberately present. Complete combined discovery is being repeated
after integration; original failures remain retained. Fresh installed
acceptance remains pending.
The engineering estimate remains **70% (55–80%, low confidence)**.

**October 29 desktop follow-through.** The exact `bd6449eb` candidate now passes
all Linux installed acceptance, including the optional ESD and IHP resistor
gates. Windows passes the preceding stages and optional ESD acceptance, then
fails the IHP parent checker at its existing 3,600-second deadline. That failed
result is retained; it is not a Windows acceptance pass. Sol is measuring the
retained worker timings and preparing a bounded scheduling repair; Astra is
independently reviewing the complete Linux checkpoint. Terra is implementing
the corrected ESD default-package path with explicit predecessor preservation;
optional-package results do not qualify that future default. The older
`95ab31dd` desktop run now passes all nine jobs, including both installed
platforms, and retains only its historical scope. See the
[current status record](validation/chunk7-desktop-status-2026-10-29.json).
Chunk 7 remains **70% (55–80%, low confidence)** until these required gates
and the broader family requirements close. This status is local pending the
next reviewed implementation checkpoint.

**Published IHP checkpoint: `bd6449ebaa2fb3f3823a630f29989bae44789cb6`.** The
[final combined source check](validation/chunk7-ihp-integration-2026-10-28.json)
passes all seven stages and 821 tests on each host (34 Windows skips, 14 Linux
skips). All 1,472 checked source and asset hashes match. The complete 60-case
IHP GUI lifecycle, including final post-exit inventories, passes on both hosts.
Observed final source-lane totals are 384.2 seconds on Windows and 190.4 seconds on
native Linux, excluding setup and queues. Three files retain their original LF
line endings, with exact transformation/AST proof and fresh both-host execution. Both raw archives are retained and
independently read back.

The [IHP editor milestone](IHP_RESISTOR_EDITOR.md) now links three resistor
models to editable finite Metal1/Metal2 layouts. All 60 original source GUI
coupons and 165 deliberate faults pass staged native DRC/extraction/LVS and
the independent reader. The original statistical-selector mismatch remains
failed and retained; the exact public LVS-view projection fixes the application
reference without changing models, decks or numerical criteria. Windows replay
also detects and verifies the POSIX native-receipt path correction. The initial
integration failure is retained separately; its exact historical GF180 source
blob is captured without relabelling old acceptance as the changed application.

Both desktop release paths now require fresh IHP frozen acceptance alongside
all existing gates. That gate and the new optional ESD installed gate are still
pending; the 225-job source run does not include managed host-dispatch overhead.
The final per-job timing boundary remains documented until hosted measurements
are available. Original GUI/source identities and later reader identities stay
separate. Chunk 7 remains **70% (55–80%, low confidence)**; no full family or
unavailable binding is promoted. All 45 implementation/evidence files are published on `experimental`; all
1,472 tested Git blobs match. [Desktop run 40730809639](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/40730809639)
was dispatched once and its exact candidate was read back. At 17:14 UTC, candidate/release-tool checks and runtime construction pass; clean native installation is running. No new failure is reported. [Hosted source feedback](validation/chunk7-ihp-hosted-feedback-2026-10-28.json)
now passes on both hosts and its required aggregate: 821 tests per host, 33
Windows skips and 14 Linux skips, all seven stages and all 1,472 matching source
hashes. Both complete 60-case GUI evidence inventories pass independent download
readback. The actual tested merge `3cc5f2f6` has the selected candidate and base
as its parents. Hosted source commands take 395.9 seconds on Windows and 294.5
seconds on Linux, excluding setup and queues. The older `95ab31dd` run has passed both packages
and entered installed acceptance; it cannot qualify the new candidate. This
publication/status note is local for the next implementation push.

**Published follow-through: `a5148eca440e04f4c93d1f9400f80d131e211cd0`.** The reviewed 69-file checkpoint is now on `experimental`; all 1,452 checked source/fixture hashes match its exact Git blobs. [Hosted fast feedback](validation/chunk7-final-hosted-feedback-2026-10-28.json) now passes on both hosts and the required aggregate. All 1,452 hashes match; the actual merge `986278c7` has the selected candidate and current base as parents. Fresh frozen acceptance remains pending. This publication note is local for the next appropriate implementation push.

**October 28 active follow-through.** Astra reviewed the combined integration.
The [new source checkpoint](validation/chunk7-final-integration-2026-10-28.json)
passes all six stages and 795 tests on each host (34 Windows skips, 14 Linux
skips), including 1,452 identical source and fixture hashes. The ten additional
MiM retained-evidence tests also passed separately on both hosts; their explicit
inputs are outside this fast lane. Source feedback takes 219.8 seconds on Windows
and 83.1 seconds on native Linux, excluding setup and queues.

Both hosts now pass the [finite metal-resistor hierarchy electrical class](SKY130_METAL_HIERARCHY_ELECTRICAL.md):
50 contexts and 450 native executions per host, independent source-derived
current checks, all native topology/section controls and 17 rehashed corruption
checks per host. The original failed reader-summary comparison and its separate
arithmetic correction remain recorded; scientific criteria are unchanged.

The [optional ESD desktop workflow](SKY130_ESD_INSTALLED.md) now passes all
19 conditions and 98 native executions per host from actual saved GUI devices,
including independent readback of the application's displayed vectors. Its
installed launcher and platform gates are integrated locally; fresh frozen
acceptance is still required. The [MOS voltage source screen](qualification/sky130-mos-voltage-v1/README.md)
is integrated and passes 20 tests per host: 17 source models, 16 currently bound
models and 40 exact catalog views. This establishes source-defined voltage
relations, not ratings or current-package native operating-range acceptance.
The separately identified [MiM conditioning replay](SKY130_MIM_CONDITIONING.md)
also passes its full 40-case matrix on both hosts. Its self-contained public
fixture, exact Source/GitHub archive inclusion and final integration pass.
The original untouched-model failure remains separate.

The ESD compact archive has been restored and independently read on Linux for
both original host data sets, preserving every original execution identity.
An additional packaging review caught a Linux check using Windows runtime
metadata; the new post-freeze Linux manifest binds the actual reviewed executable,
initializer and support files, with unchanged strict engine checks. Actual Linux
staging and changed-input rejection pass. New frozen acceptance is still required.
The IHP follow-through is integrated locally and awaiting the final combined
source and installed gates. Its independent scientific archive passes all 60
selected Metal1/Metal2 layouts and 165 native controls. The actual Qt editor
passes all 60 finite model/geometry/access/rotation combinations, legacy reopen
and regeneration. A verified 8.35 MB recoverable archive retains the original
source GUI proof and all 463 application Python sources; it is not frozen
application acceptance. Raw narrow-geometry failures remain recorded.

The first managed source worker exposed a statistical `mm_ok` selector present
in the simulation reference but absent from the pinned public resistor LVS
format. Astra reviewed a precise application-side projection that preserves the
original schematic and every geometry/model/body/multiplicity token. Two staged
native pilots now pass, including all six fault controls each. Sol is checking
all 60 actual GUI layouts and 165 controls through the final native reader;
fresh frozen execution remains required. Root is adding the full finite GUI
lifecycle to source feedback and mandatory IHP native acceptance to both desktop
release paths, including complete retained evidence and candidate identities.

All four scoped milestones preserve the existing family gates. The matrix
remains 287 partial entries, six unavailable required bindings and nine utilities.
The estimate remains **70% (55–80%, low confidence)** while required integration
and installed acceptance remain open. The new changes are published at `a5148eca`. Candidate `95ab31dd` has passed runtime preparation and Linux packaging;
Windows source checks have passed and the installer is being built. It cannot qualify the newer local
changes. No repeated full qualification was launched for unchanged sources.

**Published candidate: `95ab31ddf46282cda9aef8a4772de33c86913870`.** The reviewed batch is pushed
to `experimental`; all 1,430 feedback source hashes match this exact Git
commit. [Desktop acceptance run 40696505171](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/40696505171)
was dispatched once with that immutable candidate and is still pending.
Fast PR feedback now passes on both hosts and its required aggregate. This publication/run-status note
is retained locally for the next implementation push; the implementation,
source evidence, workstream table and 70% estimate are already published.

The [hosted source readback](validation/chunk7-parallel-hosted-feedback-2026-10-28.json)
also passes: 722 tests per host, 23 Windows skips and four Linux skips,
six stages each and the required PR aggregate. The actual tested merge
`96ad6f64` has the intended candidate and current base as parents. Both
downloaded archives and all 1,430 source hashes independently match.
Hosted feedback takes 232.953 seconds on Windows and 102.438 seconds on
Linux, excluding setup and queues. These hosted status records remain
local for the next implementation push; desktop acceptance is still open.

**October 28 reviewed integration.** Twenty Sol/Terra assignments ran in waves,
with root review and correction; the [workstream table](CHUNK7_WORKSTREAMS_20261028.md)
separates integrated fixes, bounded research and open gates. The
[final source evidence](validation/chunk7-parallel-integration-2026-10-28.json)
passes all six stages and 722 tests per host (24 Windows skips, four Linux
skips), with 1,430 matching feedback source hashes. Windows takes 211.735
seconds and native Linux 92.935 seconds, excluding setup and queue time.
The new source-Qt ESD revision/selection/export/staging bridge passes on both
hosts. The actual one-case development hierarchy run executes two native AC
analyses; the complete independent auditor rejects four rehashed incomplete or
overclaimed results. Its development result remains explicitly non-accepting.
All 846 captured base sources and seven candidate sources independently match
the frozen 6,631-file snapshot; all 476 current-Qt source identities match too.

The reviewed changes repair Linux handoff names and ambiguous Windows parent
names, preserve 40 existing SPICE libraries plus the new pad placeholder in
source archives, preserve/check five IHP RF LVS selectors, and reject GF180
corner overrides that conflict with the declared process recipe. A selected
IHP square TM2 bondpad action now has written-mask, real Qt and bounded native
DRC evidence; its electrical model and full-chip coverage remain unavailable.
Default twenty-case and two-case-pilot hierarchy runs retain their coverage;
explicit development selection accelerates focused checks without replacing
acceptance. No result reuse or ESD default promotion is claimed.

The first full feedback failure exposed changed files referenced by the
historical chunk 4 gate. Exact original recipe and Xschem Git blobs are now
captured through the existing historical-source mechanism; all eleven matrix
checks pass. The old acceptance and checker are unchanged. This preserves its
old scope and does not qualify the new application's production outputs.
The failed attempts and final raw/native/source evidence are separately retained
in verified archives. New exact-candidate hosted desktop acceptance remains
required; source success is not installed acceptance. The estimate remains
**70% (55–80%, low confidence)** because no full device-family gate closed.

**Pre-integration checkpoint.** Local `experimental` and GitHub were synchronized
at `cbde80ed4ce85df9ad800e0b9b0c70e4d68cfd4a` before this batch. The earlier `53c17aa7` desktop
run 40387247059 has now finished successfully on Windows and Linux, including
the installed and release-archive gates. Linux array readback was already
accepted; the [Windows readback](validation/sky130-metal-parallel-hosted-windows-2026-10-28.json)
now independently passes, with all 863 captured source files matched to exact
Git blobs, 42 native jobs and 60 electrical analyses. Root reviewed and reran
the reader. This historical success does not qualify a changed candidate.

The split-workflow candidate cbde80ed passes all preparation and Windows
packaging. Linux packaging fails at “Seal exact candidate handoff,” which
prevents installed-acceptance jobs from running. The original failure is retained.
The repair preserves legitimate Linux case-distinct runtime names; independent
review also found and corrected ambiguous Windows parent-directory names before
extraction. Final local integration now passes as recorded above; hosted
acceptance remains required. The reviewed source-only ESD bridge and finite
IHP bondpad interface are integrated; no partial family or unknown electrical
model is promoted.
The estimate remains 70% (55–80%, low confidence) until further milestones close.

Verified evidence retention also removed about 8.33 GB of redundant Windows
raw files and 7.24 GB of Linux logical data. Permanent archives, source snapshots
and recovery receipts remain. No Windows administrator access or VHD compaction
was used; Linux deletion is not claimed as physical C: reclamation.

The [follow-up desktop fixture repair](validation/desktop-handoff-fixture-repair-2026-10-26.json)
addresses the Windows temporary-path alias failure found by hosted feedback and
the new desktop portable lane. Both d9 failures and the passing Linux source
artifact are retained. The fixture now stores the canonical workspace path;
a portable alias regression fails before the repair and passes after it.
Production containment checks, source identity checks and all qualification
gates are unchanged. Final local feedback passes 682 tests and all six stages
on both hosts, with identical 1,415 source hashes except the reviewed test delta.
The [hosted repaired feedback](validation/desktop-handoff-hosted-feedback-2026-10-26.json)
now passes on both hosts and the required PR aggregate: 682 tests each (19
Windows skips, four Linux skips), all six stages, and 1,415 exact candidate/merge
source bindings independently verified. Windows feedback takes 229.0 seconds
and Linux 152.3 seconds, excluding setup and queue time. The repaired desktop
run [40409358187](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/40409358187)
passes both portable release-tool jobs, but Linux handoff sealing failed and
its dependent installed-acceptance job was skipped. This latest hosted status/receipt is retained locally for the next
appropriate implementation push; the implementation and 70% estimate are published.
The estimate stays 70% (55–80%, low confidence).

**Published implementation and repair: `cbde80ed4ce85df9ad800e0b9b0c70e4d68cfd4a`.**
The [corrected optional ESD binding](SKY130_ESD_NVT_BINDING.md) uses the official
public symbol correction and unchanged licensed model. Both Windows and Linux
pass all 19 selected contexts and 98 native executions; independent readers
verify all four terminal currents, original execution identities and the
deliberately incorrect circuits. Twelve rehashed evidence mutations reject.
Explicit import/project selection, finite geometry bins, save/reopen and Xschem
exchange pass. The decimal-size choice repair preserves rejection of ambiguous
or unsupported values. The optional package does not change the six unavailable
bindings in the bundled default, saved projects or installed-family input gates.

The [linked capacitor hierarchy electrical milestone](validation/sky130-mim-hierarchy-electrical-2026-10-26.json)
passes twenty contexts/forty AC runs per host, covering both constructions and
orientations, all five passive sections, application/reference/extracted whole
networks and two independent differential excitations. Its explicit version 2
common-mode offset is 2^-16 V. The original larger-offset profile fails six of
twenty contexts due to return-current numerical precision and remains
unqualified; solver/current-sensor diagnostics did not resolve it. Tolerances
are unchanged. The compact archive restores both final captures and reproduces
the independent audits. Broader common-mode limits and full families stay open.

The [current 53c17aa7 Linux desktop result](validation/sky130-metal-parallel-hosted-linux-2026-10-26.json)
passes the complete package job, installed parallel-array gates and executed
release archives. Independent offline readback authenticates 863 captured
source files, 42 native jobs and 60 electrical analyses. That reader checks
receipts and native/raw components; it does not repeat live GUI/engine checks.
The matching Windows run subsequently passed its installed and release-archive
gates; the separate October 28 Windows receipt above records exact-source raw
readback. This does not qualify newer desktop candidates.

The older e3fa0cc Windows job reached GitHub's six-hour limit after its installed
step passed. Archive assembly/upload was interrupted, leaving no Windows raw
artifact. The new workflow separates packaging from fresh installed/release
acceptance, authenticates transferred bytes and original source identity, and
retains diagnostics before expensive stages. All original acceptance gates
remain. Forty-five transfer/source tests per host and workflow checks pass;
the actual split workflow still needs fresh hosted execution. All 80 new tests
pass in the integrated Windows checkout. The [complete integrated feedback](validation/chunk7-esd-hierarchy-integration-2026-10-26.json)
passes all six stages and 681 tests per host (20 Windows skips, four Linux
skips), in 211.4 seconds on Windows and 82.1 seconds on native Linux. All
1,415 source hashes agree. The first Linux copy omitted two committed documents;
that failed attempt is retained, and the complete snapshot passes unchanged code.

**Next closure order:** verify the split desktop
candidate; promote the corrected ESD binding only with an explicit preserved-
revision bridge and fresh affected installed acceptance; then close one family's
remaining physical classes and source-backed operating conditions. Larger
common-mode accuracy, the other missing bindings, upstream option coverage and
complete operating/reliability ranges remain separate engineering work. The
forecast improves for software delivery after the job split proves itself;
there is still no defensible completion date for the full chunk 7 gate.

**Published MiM hierarchy source milestone: `53c17aa78eb510715eaa28ed34e4f576a7fe7b40`.**
The [new imported repeated-cell example](SKY130_MIM_HIERARCHY.md) passes both
capacitor constructions: four native clean layouts, eight native fault jobs,
ten stream controls and fourteen distinct rehashed evidence controls. Both
601-test source lanes and all six stages pass; all 1,402 feedback source hashes
match, and all 837 captured native source bindings are independently verified.
The 19.92 MB archive restores all 1,264 full-run files at their original paths
and reproduces the unchanged independent audit. The original pilot checker
failures and later corrections remain separately identified. Generic producer
geometry helpers are shared without changing their function syntax trees.
This closes one predefined imported class, not a complete capacitor family;
chunk 7 remains approximately 67% (55–75%, low confidence).

The [hosted candidate feedback](validation/sky130-mim-hierarchy-hosted-feedback-2026-10-26.json)
also passes both 601-test lanes, all six stages and the required aggregate.
Windows takes 203.3 seconds with fifteen skips; Linux 120.8 seconds with four
skips, excluding setup/queue time. Both exact downloaded artifacts and all
1,402 candidate source bindings pass readback, including verified merge parents.
The current-candidate [desktop acceptance run](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/40387247059)
was dispatched once at 19:29:47 UTC, with its full immutable `53c17aa7` source
identity verified. This run includes the new required installed-array gate;
its exhaustive results remain pending. The older `e3fa0cc` run remains intact
for its distinct straight-resistor milestone. These hosted/timing updates are
retained locally for the next implementation push.

After verified recovery, byte-checked duplicate MiM native/Windows GUI outputs
were removed: 320,369,719 logical bytes. The earlier repaired-array Windows
GUI duplicates removed another 131,715,550 bytes. Exact cleanup methods and
receipts remain beside the permanent archives. Source fixtures, tools, PDKs,
reports and archives remain; WSL logical cleanup is not reported as physical
C: space reclamation.

**Published repair baseline: `f081d172cb7132ca579c0bd3ff3e187ddbd1e35e`.**
The Windows temporary-path fixture repair is pushed to `experimental`.
[Fresh hosted feedback](validation/sky130-metal-parallel-repair-hosted-feedback-2026-10-26.json)
passes both 582-test, six-stage lanes and the required aggregate: Windows
204.5 seconds with fifteen skips, Linux 131.3 seconds with four skips, excluding
setup/queue time. Both downloaded archives pass complete readback; all 1,398
source hashes match the candidate and the accepted local repair lanes. Actual
synthetic-merge parents match the candidate and current `main`. The original
failed hosted run remains retained separately. The following source/acceptance
records keep their own immutable identities. This hosted-result record accompanies the next implementation batch above;
no status-only rerun is needed.

The [bounded public-source recheck](validation/chunk7-public-source-review-2026-10-26.json)
finds no new exact binding in the inspected maintained SKY130 source paths,
and no local unit/corner error resolving GF180's published fast-corner mismatch.
The exact missing generating fixture/threshold definition and model-versus-spec
reconciliation remain listed. Six real bindings and full device limits remain
open; no approximate model substitutions or relaxed limits are accepted.

**Installed-array source candidate: `7a44a9485f83acb7155393bf16b589cdf482b0b9`.**
The complete installed-array source rehearsal and required desktop hooks are
pushed to `experimental`; all 1,398 feedback and 861 electrical/checker source
bindings match its Git blobs. Its automatic Linux feedback passes all six
stages, but Windows stops on one new direct-helper test fixture. The
[retained failure and repair](validation/sky130-metal-parallel-temp-alias-fix-2026-10-26.json)
reproduces the same receipt mismatch under a real Windows abbreviated path.
The fixture now resolves a deliberate parent-directory alias before calling
helpers, matching the application's existing entry points. All three path
variants and four focused tests pass; production checking and native evidence
are unchanged. The exact original hosted TEMP spelling was not recorded.
The repaired fixture now passes both complete 582-test source lanes and all
six stages, with four Linux skips and sixteen Windows skips. All 1,398
source hashes agree; only the test fixture differs from the published
source candidate. The original hosted failure remains retained separately.
The subsequent `f081d172` candidate and hosted result above complete this source repair.

**Published hierarchy/array implementation: `79a3fd4803ed0652fc5f3db8b06999186f6fdbb2`.**
The imported-hierarchy and editable-array work, final source regression and
67% estimate are pushed to `experimental`. The [hosted merge feedback](validation/sky130-metal-parallel-hosted-feedback-2026-10-26.json)
passes both 550-test, six-stage lanes and the required aggregate. Linux has
four skips and Windows fifteen. Downloaded artifacts pass complete readback;
all 1,386 source hashes match the committed candidate and both accepted local
lanes. The actual synthetic merge parents are verified against the candidate
and `main`. The hosted-result record accompanies the subsequent installed-array
integration below. No installed-array or full-family acceptance is inferred.

After the hosted readback, three additional Windows test-output copies were
verified file-for-file against their retained archives and removed:
382,509,653 logical bytes. Their separate cleanup receipt is retained beside
the permanent source-feedback archive. Source, tools, PDKs and all verified
archives remain; no administrator operation was used.

**Selected desktop candidate: `e3fa0cc60da18cee8359817bb5321923587abc50`.**
The tested capability repair is pushed to `experimental`. All 1,377 source
identities match the committed Git blobs. One replacement
[full desktop run](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/40340500387)
has been dispatched; its result remains pending. The
[automatic merge feedback](validation/chunk7-desktop-repair-hosted-feedback-2026-10-26.json)
passes all five stages on both hosts: 506 tests per host, four Linux and fifteen
Windows skips. Both downloaded artifacts pass complete readback; all 1,377
source identities match the exact candidate Git blobs. The full desktop run
has passed its five prerequisite jobs and both runtime verifications; Windows
runtime verification took 67 minutes 31 seconds. Linux dependency installation
passed in 64 minutes 6 seconds, and its full core stage passed at 16:36:26 UTC
after 18 minutes 41 seconds. Windows core also passed at 17:09:01 UTC
after 42 minutes 37 seconds. Linux installed resistor GUI/native acceptance
passed in 6 minutes 26 seconds, and installed electrical acceptance with
independent readback passed in 7 minutes 20 seconds. The entire Linux desktop
job is successful. Its [retained Linux evidence](validation/sky130-metal-installed-linux-2026-10-26.json)
passes independent raw readback of all 42 native jobs, 90 electrical contexts,
7,829,496 samples and 4,680 controls, with all 851 captured sources authenticated
against `e3fa0cc`. The exact 147.38 MB diagnostic archive and 3.01 MB isolated
source archive are retained. Two earlier local readback setup failures remain
separately recorded; the accepted run used unchanged exact-candidate checkers.
Windows installer construction passed in 56 minutes 7 seconds. Its packaged
digital-engine verification then passed in 66 minutes 52 seconds at 19:21:27
UTC, and actual installed-application acceptance began. Final Windows installed
and release-archive results remain pending. This candidate stays separate
from the newer arrays. This timing checkpoint is retained locally until the
next appropriate implementation push.

**Installed-array workflow passes its complete source rehearsal.** The
[new additive gate](SKY130_METAL_PARALLEL_INSTALLED_ACCEPTANCE.md) now verifies
30 actual LI/M1–M4 arrays, 20 routed count transitions, five late-lock rejections
and 43 queued native/fault/repair requests. All 42 native executions pass their
expected positive or fault outcome. Fresh actual array netlists and extraction
feed all 60 DC/AC runs and 3,870 application/extracted/analytical path samples;
neither input is regenerated. Independent full readback and all 31 rehashed
component corruption controls pass. Both 582-test, six-stage feedback lanes
pass, with 16 Windows and four Linux skips; all 1,398 source hashes agree.
The complete Linux suite passes 3,759 tests with 61 skips. The
[execution record](validation/sky130-metal-parallel-installed-source-2026-10-26.json)
retains every attempt, source/runtime identity and original result. Its
44.96 MB archive covers 800.49 MB of logical evidence; all 3,447 objects pass
independent readback, and restoration of 4,233 actual GUI/electrical files at
their original paths reproduces both unchanged full audits. Both platform
workflows now require this gate alongside every existing gate. Fresh packaged
Windows/Linux array acceptance remains pending. The 67% estimate, all 287
partial device statuses and six unavailable real bindings are unchanged.
After successful archive recovery, four byte-verified duplicate Linux output
directories were removed: 8,466 files totaling 1,040,869,650 logical bytes.
The permanent archive, source fixture, tools, PDKs and Windows outputs remain;
this is not a claim that the Linux disk file shrank on C:.


**October 26 imported resistor hierarchy complete within its declared scope.**
The [new source milestone](SKY130_METAL_RESISTOR_HIERARCHY.md) verifies all five
LI/M1–M4 models with a reused 2 × 5 µm child, independent top terminals and
rotated/mirrored placements. Ten clean layouts pass native DRC/strict LVS;
twenty native connectivity/geometry faults and twenty-five actual exchange
corruptions are detected. Independent raw readback, twelve rehashed evidence
controls and restoration of 1,743 full-run files pass. The 8.14 MB permanent
archive retains all original attempts and the separately identified later
checker. This closes the selected imported repeated-cell class. Parameterized
arrays have their own result below; electrical hierarchy response, full ranges
and installed hierarchy remain open. The full `LI-PHYSICAL-CLASSES` row stays
partial.

**Physical parallel resistor capability and full source selection pass.** The
[new generator](SKY130_METAL_RESISTOR_PARALLEL.md) replaces the former
`mult != 1` rejection with integer counts 1–16 for LI/M1–M4. Single-unit
geometry remains unchanged. Actual source Qt transitions through 3, 16, 2 and
1 pass for all five models, preserving both attached wires, terminal identities,
review/apply, undo/redo and save/reopen. Independent readback verifies all twenty
transitions and five late layer-lock rejections. All 280 clean native layouts,
twenty-five faults and thirty actual-array DC/AC contexts pass the frozen
contract and independent full audit, including GDS and OASIS round trips.
The sixty electrical runs use actual array extraction; 3,870 path samples pass
with maximum normalized error 7.51 × 10⁻⁸ against limit one. Forty exact
serialized comparisons preserve the earlier single-unit implementation.
The two failed pilots remain retained. The [execution record](validation/sky130-metal-parallel-2026-10-26.json)
includes complete recovery of 15,103 full-run files and independent raw audit.
All 9,890 archive objects pass independent readback. The [final combined feedback](validation/sky130-metal-parallel-source-feedback-2026-10-26.json)
passes all six stages on both hosts: 550 tests each, four Linux and sixteen
Windows skips. All 1,386 source identities agree. Complete native-Linux unit
discovery also passes 3,725 tests with 61 skips. Installed array acceptance and
full family limits remain separate requirements. After verified recovery,
six exact disposable Linux output directories were removed, totaling
5,337,865,592 logical bytes; the permanent archives, tools, PDKs and source
fixture remain. No physical C: reclamation or Windows administrator action is
claimed.

**Linux setup delay addressed locally.** The earlier package download took
1 hour 46 minutes 11 seconds. The [dependency change](OPENEMS_BUILD_DEPENDENCIES.md)
installs five build-only openEMS packages only when the restored runtime fails
its existing file/native verification. Seven command control-flow checks pass;
all original preparation, native and release gates remain. A future hosted
candidate must establish the actual behavior and any speedup. The running
`e3fa0cc` candidate uses the earlier workflow.

**October 26 desktop failure review, candidate
`38fccf7242bac4c86117982ce03c78dd07302cf2`.** This was the previous selected
candidate, now superseded by the repair above. The
[full desktop run](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/40216858937)
finished with five prerequisite jobs passing and both package jobs failing the
same core capability test. Each platform ran 3,680 tests; Linux reports one
failure and 37 skips, Windows one failure and 40 skips. The expected capability
list in `test_analog` omitted the newly implemented `metal_resistor` capability.
The selected installed resistor gates were not reached and remain pending.
The [repair](validation/chunk7-desktop-capability-repair-2026-10-26.json)
retains the exact capability assertions and adds this single regression to the
fast lane. Both final source lanes pass 506 tests and all five stages, with
1,377 matching source bindings. Windows has 16 skips; Linux has four. A new
immutable desktop candidate still must pass the complete installed workflow.

The [prior automatic merge feedback](validation/chunk7-metal-installed-hosted-feedback-2026-10-25.json)
passed all five stages on both hosts: 504 tests per host, with four Linux and
fifteen Windows skips. Both retained artifacts pass readback, and all 1,377
source identities match that candidate. This was focused source feedback; it
omitted the capability test that failed full discovery. The complete original
failure logs are retained separately from the repair and any subsequent run.

**October 25 GF180 discrepancy provenance resolved.** The
[upstream reference review](validation/gf180-mos-upstream-discrepancy-2026-10-25.json)
confirms that the two retained fast-corner current overshoots already appear
in the released model-reference workbook; its values agree with independently
re-read historical direct-model results at the workbook's displayed precision.
The latest reviewed upstream MOS model is unchanged. This removes application
export as the origin of that conflict; the literal specification failures and
incomplete threshold definition remain open. No new simulation or relaxed limit
is claimed. The 269 KB source/evidence archive passes complete readback. This
review and its documentation are included in the selected `e3fa0cc` candidate.

**October 25 next milestone in progress, based on `489b0ea`: installed resistor
acceptance.** The new versioned contract fixes 30 actual editor/native inputs
across LI/M1–M4, three geometries and two orientations. Twenty-four M1–M4
inputs must feed the unchanged 90-batch electrical selection from the installed
app’s actual references, fresh extraction and shipped simulator. The 30-case Qt source lifecycle and
independent checker tests pass. Windows installer and Linux frozen-app hooks
now require the new selected GUI/native and electrical aggregate. The fresh
Linux source-native run passes all 30 layouts and 43 queued jobs in 94.737
seconds, including all five width faults/repairs, a DRC fault/repair and the
missing-engine rejection. The first failed driver attempt is retained; the
current inspector-field fix has an actual Qt regression. Independent raw
readback and all 90 electrical batches pass on the actual 24 received M1–M4
inputs: 720 conditions each for DC/AC/transient, 120 noise conditions and
4,680 detected controls, with no tolerance changes. Sixteen copied-evidence
component corruptions reject. Both final source-feedback lanes pass 504 tests
and all three GUI checks (Windows 123.171 seconds, Linux 51.488 seconds).
All 1,377 source/workflow/dependency identities match the reviewed checkout.
The Linux snapshot-only missing-document attempt is preserved separately.
[Source execution record](validation/sky130-metal-installed-source-2026-10-25.json).
The Windows ngspice46 portability check also passes all 90 contexts and
4,680 controls on exact copied GUI/native inputs, with 851 unchanged source
bindings. Its worst selected transient error is 0.97998234 against the fixed
normalized limit of 1; installed execution must pass independently.
The 87.2 MB permanent archive passes full readback of 37,015 logical files
and recovery of 25 selected files from authenticated objects; original failures,
source versions and both platforms’ raw results remain recoverable.
The exact packaged candidate is next. Source pilots
remain development evidence; a selected installed result requires both exact
candidate deliverables and the existing release gates. This work does not yet
raise the 65% estimate or change a device status.

**Previous accepted source candidate: `489b0ea0310aea74a7c298b842362e7851f3f868`.**
The [automatic GitHub merge checks](validation/chunk7-metal-hosted-feedback-2026-10-25.json)
pass on `e0965a0bcc55ebfd9ad84c7fb257eff9a1f686b9`: both 442-test lanes,
release contracts and all three GUI workflows, with four Linux and fifteen
Windows skips. All 1,365 reported source hashes match the exact candidate Git
blobs; the post-commit check also binds the unchanged CRLF contract, for 1,366
identities. Both complete small artifacts and merge-parent evidence are verified
and retained. The published implementation, milestone record and 65% estimate
are on `experimental`; this final hosted receipt/status note stays local for
the next substantive push, avoiding another CI run solely for a result note.
After verified archive readback, exactly seven disposable Linux output folders
were removed (2,168,874,044 logical bytes). Tools, PDKs, reusable source fixture,
receipts and archives remain; no Windows-admin or physical C:/VHD reclaim is
claimed. Chunk 7 remains **65% complete (55–75%, low confidence)**.

**October 25 capability milestone, based on `6a9980b`: native resistor editing
and independently audited four-model electrical linkage.** The editor now
places and regenerates straight LI and M1–M4 resistors through the ordinary
preview/apply workflow, with persistent terminals, undo/redo and saved package
identity. Live connectivity uses the actual resistor marker masks, and
connected edits enforce terminal spacing in flat and hierarchical layouts.
The full editor batch passes 30 coupons, 60 native orientations and 150 detected
physical/reference faults; independent readback verifies every native device
and 360 exported mask comparisons.

A separate M1–M4 contract now joins application export, actual extracted devices
and analytical references across five passive sections and three temperatures.
All 90 native batches pass: 720 selected conditions each for DC, AC and transient,
120 noise conditions and 4,680 detected branch/context faults. Independent raw
readback and twelve rehashed evidence-corruption controls pass. All 24 relevant
editor-generated extractions are byte-identical to the electrically tested
inputs. Multiplicity three means three electrical copies, not a qualified
physical array. The transient pilot failure remains retained; tighter numerical
integration settings repair it without changing the fixed tolerance.

This delivers missing editing capability for five device types and closes a
specific extracted-electrical integration gap for four models. On that basis,
the engineering estimate rises to **65% (55–75%, low confidence)**. This is not
computed from test counts: all 287 device entries remain partial, six required
bindings remain unavailable, and full envelopes, additional physical classes,
calibration/reliability and applicable installed workflows remain open.
Final Windows and Linux source feedback pass 442 tests each (16/four skips),
release contracts and all three GUI probes in 124.828/55.642 seconds. All 1,365
reported source identities match the reviewed checkout. The GF180 historical
identity failure is repaired with exact original Git blobs. A separate Windows
PDK publication failure is fixed with bounded retries and no-overwrite/path
checks; actual lock/junction tests pass. Linux retains its original operation.
The native batches retain their exact pre-repair sources; explicit source deltas
and focused tests bind the final changes without relabelling old execution.
[Execution record](validation/sky130-metal-editor-linked-2026-10-25.json).
The 93.8 MB compact archive passes full readback of 66,920 logical files through
verified local and pinned dependency objects. It retains original failures and
source versions without repeatedly copying toolchains. The source milestone is
pushed and its automatic GitHub merge feedback passes, as recorded above.

**Previous source candidate: `6a9980bc83e7594d86b65034ff5b115b03cc14ef`, pushed
and verified against GitHub.** The [automatic PR feedback](validation/chunk7-mim-alias-hosted-feedback-2026-10-24.json)
passes on actual merge `cdf0b6589aeb0a39ec22765ddc616a1c159abe9c`:
399 tests per host (15 Windows skips, two Linux skips), release contracts and
both GUI checks. All 1,356 reported source hashes match the exact Git blobs;
the separate post-commit native/source binding verifies 1,358 Python, contract,
workflow and dependency identities. Both complete hosted artifact ZIPs and merge
parents are verified and retained. The exact installed desktop result below
remains bound to `65614924`; this source-only qualification update does not
claim a new package build. The implementation, acceptance records and tracker
checkpoint are pushed. This final hosted receipt and status note remain local
for the next appropriate push, avoiding another run for status alone. Chunk 7
remains **60% complete (50–70%, low confidence)**.

**Desktop acceptance passed: `65614924f125200db068d66669af6fe102c71e45`.**
The [selected desktop run](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/40047259255)
completed all seven required jobs on its first attempt in 5:26:20. Windows
installation, 100/150/200% display probes and uninstallation pass; Linux frozen
desktop acceptance passes. Both hosts discover 3,558 core tests with no failures
(35 Linux skips, 40 Windows skips). All platform-specific skips pass on the
other host, but 22 tool-configuration-dependent core tests remain skipped on both;
the separate runtime gates do not retroactively pass those exact tests.

The [installed MiM acceptance](validation/sky130-mim-installed-acceptance-2026-10-24.json)
closes the selected configured workflow on both hosts: four fresh GUI/native
layouts, three current/historical binding states, actual DRC failure and repair,
missing-engine rejection, four clean public-deck layouts and one detected width
fault across 255 categories. Each host passes 60 selected electrical contexts,
480 AC samples, 60 operating points, 180 bias faults, five domain rejections and
40 bias-invariance comparisons. The shipped simulation package and engines are
used with the separately locked physical PDK adapter. Independent receipt review
and full archive readback verify all 7,361 selected inventory files, 470 source/
contract Git-blob identities per host, 600 raw electrical files and ten public
outputs. Complete diagnostic ZIPs are retained; duplicate multi-GB installers
were not downloaded. Four deliberate digital fault verdicts and four
informational pre-layout timing failures remain explicitly classified; required
equivalence and extracted timing pass. Code signing remains unconfigured.

The original `MIM-INSTALLED` recipe is completed for this exact candidate.
Full family qualification and chunk 7 remain open: the completed recipe does
not establish all physical classes, operating envelopes,
calibrated statistics or reliability. The
[actual mismatch-alias execution](validation/sky130-mim-mismatch-aliases-2026-10-24.json)
now completes the selected source-integration gap: 45 native runs on each host,
independent readback of 1,080 device-frequency observations and 20 detected
control conditions per host across all five selected sections. The actual
application aliases set the switches; no manual override substitutes for them.
Four fixed replicas remain an integration sample, with empirical statistical
calibration still open. Sixteen rehashed controls reject altered evidence or
source provenance. The original and new predefined contracts are unchanged.

Both final combined lanes pass 399 tests (15 Windows skips, two Linux skips),
release contracts and both GUI probes in 122.547/47.110 seconds. All 1,356 source
identities match. Earlier Windows temporary-folder/junction/cleanup failures
and the Linux mounted-checkout 300-second timeout remain retained; the same
sources pass using short ordinary-user Windows temporary storage and a verified
Linux-local fixture. No Windows admin, increased timeout, weakened test or
repeated successful native batch was needed. A 20.6 MB archive retains 3,911
logical files through 1,247 distinct objects; complete readback and restored
pilot/full Windows/full Linux audits pass. The application, models and PDK
package revisions remain unchanged. The estimate remains **60% (low confidence,
50–70%)**; six unavailable real bindings, complete operating limits, broader
physical classes and full family qualification still remain.

**Current hosted reference candidate: `c61eeaa3a416800cbd83c03a0409c475d638573a`, pushed and
verified against GitHub.** The guarded rebuild and MiM shape corrections,
local acceptance records and tracker are committed on `experimental`.
The [full reference run](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/40039513837)
passes all ten jobs for that exact candidate in a 24:21 job span, with one dispatch
and no retries or cancellations. Its [automatic PR feedback](validation/chunk7-identity-hosted-feedback-2026-10-23.json)
passes in 2:08 overall: 320 tests per host (two Linux skips, 14 Windows skips),
syntax, release contracts and both GUI probes. All 1,340 source hashes match
the exact candidate Git blobs, and both full artifact ZIPs are verified.
All five toolchain readiness steps have now passed: nominal, ff and fs executed
real hosted builds after version-only mismatches; ss and sf reused the producer.
All five pass the unchanged full native suite: each has 106 nets, 3,261 resistors,
103 devices, four PVT cases and twelve startup ramps. The
[hosted recovery record](validation/reference-toolchain-recovery-2026-10-23.json)
binds all five complete reports, producer and rebuilt tool archives, candidate
sources and independent review. All independent schematic/physical jobs pass;
the known optional raw hierarchical Magic stream still has 288 DRC findings,
while its required canonical-stream checks pass. Blocked optional scopes remain
recorded separately. The 33.3 MB recovery
archive passes readback. This closes the specific toolchain identity blocker;
it does not close chunk 7 or establish foundry signoff.
Verified archive recovery also allowed removal of the disposable Linux source
feedback copy (283.5 MB of logical file data). This status note is local for the
next appropriate push, avoiding another run for documentation alone.

**Resolved investigation: exact toolchain mismatch identified at `51917f7`.**
The [instrumented reference run](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/40037005574)
records the producer's `ImageVersion` as `20261012.334.1` and the failed ss
consumer's as `20261023.334.3`. Candidate, workspace, all seven source inputs,
operating-system marker, system and architecture match. This establishes the
environment-marker difference for this attempt; it does not establish different
runtime contents or retroactively identify the missing field in the old fs
failures. The producer archive and failed consumer's full artifact are retained
and verified. The superseded diagnostic run was cancelled once after capturing
the cause; it is not a complete five-corner acceptance.

The [locally verified repair](validation/reference-toolchain-identity-2026-10-23.json)
preserves strict rejection of the transferred tools and
allows a fresh, locked build on the consumer only for a verified image-version
cache miss. Corrupt archives and all other identity failures remain errors.
Freshly built tools must receive their own manifest and probes before the
unchanged native qualification. Independent review passes 46 Linux tests and
15 actual CLI fixture cases, including corrupt payloads, drift and incomplete
builds. The [combined integration](validation/chunk7-identity-integration-2026-10-23.json)
passes 320 tests per host (15 Windows skips, two Linux skips), release contracts
and both GUI probes in 77.7 seconds on Windows and 37.2 seconds on Linux. All
1,340 source bindings match the tested snapshot. Fixture builders are synthetic;
the separate `c61eeaa` hosted record above verifies the real engines and full
native acceptance. The earlier scheduling change is verified:
all five consumers started when the producer was ready while physical checks
continued. Every physical, five-corner and release gate remains required.

The [automatic PR feedback for `51917f7`](validation/chunk7-scheduling-hosted-feedback-2026-10-23.json)
passes in 2:22 overall, with 294 tests discovered per host (two Linux skips,
14 Windows skips), release contracts and both GUI probes. All 1,340 source
hashes match that exact Git candidate. Separately, the
[MiM shape correction](validation/sky130-mim-physical-scope-2026-10-23.json)
fixes a reproduced bypass for nonrectangular electrodes with square bounding
boxes. Nineteen focused tests pass on each host, and three fresh native layout
cases pass DRC/LVS, public checks and direct extraction checks. Independent
readback and a fresh mixed-case replay from archived sources pass. Four malformed
layout controls reject before engine execution. True square electrodes retain
their existing native path. Verified recovery precedes removal of 637.5 MB of
Linux temporary files and 84.9 MB of Windows duplicates; no administrator access
or Windows virtual-disk shrink is claimed. No device or chunk status has changed.

**Historical pre-build plan, superseded by the October 24 acceptance above.**
The next executable MiM requirement at that checkpoint was exact installed Windows/Linux acceptance:
place/edit/save/reopen, preserved old package bindings, rotated native exports
and the predefined electrical cases through the shipped engines. The existing
frozen physical probe covers an inverter, so a MiM-specific in-app probe must
precede a new package build. Retained desktop artifacts from `e44f7f3` predate
these fixes and cannot qualify this candidate. Their successful full build took
5:36 overall (Windows package job 4:37; Linux 1:16). A comparable future build
may take roughly 4–6 hours, with low confidence and additional risk from queueing,
cache misses or new failures; this is a forecast for that build, not chunk 7.
The [staged Windows preflight](validation/sky130-mim-windows-preflight-2026-10-23.json)
now passes 546 multiplier comparisons and four linked MiM contexts: four actual
operating points, 32 AC samples, ten bias faults and five domain rejections.
Independent review verifies 800 source files against `c61eeaa`, the unchanged
models/runtime and selected historical extraction members. Its scope is tt,
0°, 0/+5 V, with no fresh physical execution or installed acceptance. Verified
archive recovery permits removal of 168 MB of temporary Windows copies.
The separate [Linux runtime preflight](validation/sky130-mim-linux-runtime-preflight-2026-10-23.json)
passes 546 analytical multiplier comparisons on the existing apt ngspice 42.
It supplies no PDK or installed-desktop acceptance and does not require a
runtime replacement for the known unpatched-47 parsing issue.

After the verified toolchain recovery, the built-in MiM editor/native-layout
probe and separate installed-output checker pass
[source bring-up](validation/sky130-mim-installed-probe-source-2026-10-23.json).
Four actual GUI cases cover both capacitor bindings at 0/90 degrees, plus three
current/historical save/reopen states. Seven queued source jobs exercise four
clean native layouts, an actual DRC failure, fresh repair and missing-engine
blocking in 17.3 seconds on Linux. Independent readback verifies all six native
outputs and rejects ten rehashed corruptions; the installed checker correctly
rejects this source/custom-engine report. There is no new package build or
installed acceptance yet. The [public-deck source record](validation/sky130-mim-installed-public-drc-source-2026-10-23.json)
passes four clean exports and one narrow-metal fault through all 255 public
categories. The [electrical source record](validation/sky130-mim-installed-electrical-source-2026-10-23.json)
passes sixty contexts in 469.6 seconds: sixty operating
points, 480 AC samples, 180 bias faults, five domain rejections and forty
zero-bias comparisons. Both use the same four fresh GUI/native inputs.
Independent readback rejects ten public-output and thirteen electrical-output
corruptions, and the compact recovery archives are verified. The new aggregate
checker binds the original GUI jobs, raw inventories and independent electrical
audit; resealed cross-case substitutions and qualification overclaims reject.
These runners are now mandatory in Windows installation and Linux frozen-app
acceptance, before release archive assembly. The original `MIM-INSTALLED`
requirement and complete family gate remain open; no catalog entry is promoted.
The first combined source feedback retains seven failures per host, all from
the old GF180 gate detecting the changed application entry point. A new
historical source snapshot preserves the exact original `__main__.py` Git blob
and acceptance hash without editing the old record or weakening its checker.
The [final combined feedback](validation/chunk7-mim-installed-integration-2026-10-23.json)
passes 384 tests per host (16 Windows skips, two Linux skips), release contracts
and both GUI checks: 102.0 seconds on Windows and 42.8 seconds on Linux. All
1,352 checked source hashes match the retained snapshot. The earlier failure,
all 6,467 source files and final GUI evidence are recoverable from verified
compact archives. No new GF180 execution is claimed by the historical snapshot
correction. A new selected package build is the next acceptance step; no
installed result is inferred from this source feedback.

**Prior hosted follow-up: `1260cec`.**
Its [automatic PR feedback](validation/chunk7-bias-hosted-feedback-2026-10-23.json)
passes on actual merge `4c1267ff` in 2:43 overall. Both hosts discover 293 tests
(two Linux skips, 14 Windows skips), and syntax, release contracts and both
GUI probes pass. Both artifact ZIPs and all 1,340 source hashes are verified.
This follow-up receipt and tracker note are included with the next meaningful
workflow change, avoiding a separate launch for status alone. Implementation
and the preceding qualification records are already pushed. Shared-toolchain
five-corner acceptance remains incomplete because fs failed its identity gate.


**Working snapshot: October 23, 2026; integration based on `d38615c`.**
The hosted reference run retains immutable candidate
[`d38615c`](https://github.com/jonahsaunders/IC-Design-Studio/commit/d38615c77ecb7b09ff4128d591c6d6294ce4d57b).
This integration includes the subsequent signed-bias implementation, toolchain
mismatch diagnostics, hosted receipts and cleanup records. Later source
identities are recorded separately from that hosted candidate.
The [hosted PR feedback](validation/chunk7-focused-integration-2026-10-23.json)
also passes on actual merge commit `a0ea2451`: 260 tests discovered per host
(two Linux skips, 14 Windows skips), release contracts and both GUI probes.
The workflow finishes in 2:24 including queue/setup; source feedback itself
takes 53.4 seconds on Linux and 86.8 seconds on Windows. Both downloaded
artifacts match all 1,336 checked source hashes.
The new [MiM source contract](SKY130_MIM_REQUIREMENTS.md) and
[execution record](validation/sky130-mim-passive-corners-2026-10-23.json)
close a concrete execution gap: both capacitor
constructions now pass the predefined twenty contexts across five genuine
passive sections and two orientations, with four fresh native layouts,
twelve physical faults and 120 electrical faults. All eighteen initial focused
tests pass on both hosts. The complete archived data passes independent readback
on Windows, and archived sources reproduce a fresh selected case on Linux.
Subsequent independent review found incomplete execution-script bindings in
both the capacitor and LI reuse auditors. Both fixes now reject all five
previously accepted script alterations, with pristine evidence still passing.
The capacitor checker passes all 23 final focused tests on both hosts and
the complete Windows/Linux readback; LI passes 21 tests and 21 native controls,
plus five independent review controls. The native results and earlier checker
versions remain preserved separately.
The [subsequent voltage source map](qualification/sky130-mim-bias-source-map-v1.json)
verifies twelve source hashes and four historical native inputs. The later
[signed-bias execution](validation/sky130-mim-bias-boundaries-2026-10-23.json)
passes all sixty selected −5/0/+5 V contexts with sixty actual operating points,
480 AC samples and 180 detected bias faults. Its strengthened independent audit
also verifies five domain rejections and forty zero-bias comparisons. All
twenty-nine rehashed evidence controls are rejected. Four historical physical
inputs retain their identities; no physical layouts were rerun. The mapping
remains an explicitly reviewed construction inference, and the result does
not establish the full operating or reliability envelope.
Archive-restored source reproduces four fresh electrical contexts and both
independent live audits. Verified recovery precedes removal of 3.13 GB of
unique Linux file data and 84.9 MB of Windows source ZIP duplicates. These
figures do not claim a Windows virtual-disk shrink; no administrator access
was used.

The [selected LI development runner](SKY130_LI_DEVELOPMENT_REUSE.md) has demonstrated a real original-execution
cache hit. Its latest guarded fresh run takes 13.9 seconds and reuse takes
9.4 seconds; native execution alone takes 4.5 seconds. This establishes safe
reuse mechanics under the declared runtime profile, not a speedup over the
original tiny unkeyed native case. Final independent review passes; verified
archives preserve the sources, failures and original execution identity.
Default/exhaustive/release callers remain fresh.

The [first shared-toolchain hosted trial](validation/reference-toolchain-reuse-2026-10-23.json)
retains its package-download failure and five skipped consumers. The subsequent
[immutable `d38615c` trial](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/40028442049)
builds both engines once: dependency setup takes 32 seconds, engine builds
234 seconds and packing four seconds. Its archive and seven source inputs
pass readback. Nominal, ss, ff and sf have completed native qualification with
verified selected report members. The fs consumer failed
the strict toolchain identity check before simulation. Its exact mismatched
field is unresolved, and the original failure remains evidence. A local
diagnostic improvement records the differing identity fields without weakening
the gate; it has not repaired or validated that failed hosted consumer. One
retry of only fs failed the same gate; debug logs still do not retain the exact
differing field. No successful corner or toolchain producer was restarted. Full
shared-environment acceptance requires all five corners. Consumer ZIP digests
are API-reported where only selected report members were downloaded.

The [earlier combined local feedback](validation/chunk7-focused-integration-2026-10-23.json)
passes 260 focused tests per host (15 Windows skips, two Linux skips), release
document validation and both GUI probes. It takes 72.9 seconds on Windows and
36.6 seconds on a verified Linux-local source copy, excluding setup. All 1,336
code/workflow/dependency bindings match the tested sources. That implementation,
source contracts and those local-test results are pushed. The
[subsequent local integration](validation/chunk7-bias-integration-2026-10-23.json)
passes 293 tests per host (15 Windows skips, two Linux skips), release-document
validation and both GUI probes. It takes 81.7 seconds on Windows and 39.0 seconds
on native Linux storage, with all 1,340 code/workflow/dependency bindings checked.
The final source snapshot has verified archive recovery; removing its temporary
Linux copy recovers 283.2 MB of logical file data, without a Windows disk-size
claim. **Chunk 7 remains about 60% complete, low confidence
(50–70%).** The 287 partial entries and six unavailable bindings are unchanged.
The selected MiM milestone does not close missing envelopes, physical classes
or installed acceptance. Chunks 8–12 remain conditional on those dependencies.

Verified archive recovery allowed another 280.5 MB of Windows duplicates and
974.4 MB of Linux temporary data to be removed. Separate LI and review-copy
cleanup receipts retain their own totals. These are file sizes, not a claim
that Linux deletions shrink the Windows virtual disk; no administrator access
was used.

**Snapshot: October 23, 2026; integration pushed as `43a04bb`.**
Local `experimental` and GitHub match
[`43a04bb`](https://github.com/jonahsaunders/IC-Design-Studio/commit/43a04bb00af3118fe97d3d177ec73599056027b6).
The [first hosted feedback run](validation/chunk7-integration-feedback-2026-10-23.json)
passes on the actual PR merge commit: 211 focused tests per host (13 Windows
skips, two Linux skips), release-document validation and both GUI probes.
Including setup, Linux finishes in 1:35 and Windows in 2:29. The final aggregate
passes at 4:07, including its 91-second queue wait. Both downloaded artifacts
match all 1,328 current source identity bindings. `main` now requires the
GitHub Actions **PR feedback** check with an up-to-date base; the default
administrator bypass is available. Four unfinished workflows on the superseded
candidate were cancelled. Native shared-toolchain and merge-queue execution
remain unverified by this PR run.

Verified archives retain exact sources, failed attempts, native results and
final audits. Cleanup removes 0.52 GB of temporary Windows files and 4.17 GB
inside Linux; no administrator access or virtual-disk compaction was used.
The new hosted receipt and this sync/cleanup note are local documentation
updates for the next project push, avoiding a second run for status alone.
The implementation, family evidence and earlier tracker snapshot are pushed.

The [IHP standard 3.3 V MOS addition](IHP_HV_MOS_LAYOUTS.md) passes 168 sampled
layout checks and 158 deliberate fault controls using full Magic and public
KLayout checks. Independent readback verifies 5,414 native channels and exported
mask channels. Both hosts pass 56 affected tests and two source editor cases;
378 sampled LV geometries match the parent exactly. The original broad run
retains one faulty PMOS negative-test expectation, corrected with a fresh full
case and a combined audit. The audit binds both exact runners and unchanged
production sources; it does not claim a complete rerun with the new classifier.
Earlier failed pilots and interrupted full suites remain evidence, not passes.
Review fixes strengthen failed-integrity and malformed-parameter detection;
the final checker revalidates all 158 retained fault controls. The verified
archive preserves 68,096 file bindings in 143.1 MB. Restoring it reproduces
the affected PMOS case (16 valid checks and 16 faults) and its nine then-current
tests; the final stricter checker separately passes 13 focused tests per host.

[Fast feedback](CI_FEEDBACK.md) now separates Windows/Linux PR and merge-queue
checks from selected immutable acceptance candidates. Existing release gates
remain. All 11 workflow definitions pass schema/expression validation. The
[final local feedback lane](validation/ci-feedback-integration-2026-10-23.json)
passes 211 tests, release-document checks and both GUI probes per host in
67.3 seconds on Windows and 33.9 seconds on Linux. Linux uses a verified native
filesystem copy: its test stage takes 6.2 seconds versus 262 seconds through
the Windows mount. The earlier mounted run remains invalid because an auditor
changed during execution; that failure and all passing stage logs are retained.
The [shared reference toolchain](REFERENCE_TOOLCHAIN_REUSE.md) reduces ten
per-corner engine builds to two per acceptance run and verifies their artifact
before each fresh corner suite. Transfer/failure-control tests pass locally;
hosted shared-toolchain setup and latency are still unverified. At this local
checkpoint the repository had no protection policy. The later hosted run and
required-check configuration are recorded above.

The [family closure plan](CHUNK7_DEVICE_FAMILY_CLOSURE.md) now has a completed
selected SKY130 LI milestone. Its [source contract](SKY130_LI_REQUIREMENTS.md)
binds 24 source hashes and 12 requirements, and identifies that prior nominal,
ss and ff selections all used typical LI resistor parameters. The selectable
[linked runner](validation/sky130-li-linked-2026-10-23.json) passes ten fresh
cases across five distinct passive sections and two orientations at 2x5 um,
27 C and multiplicity one. Actual native extraction, application export and a
literal reference pass 80 DC/AC/transient/noise comparisons; 60 electrical and
five physical faults are detected. The independent audit rereads 180 raw files
and rejects all five deliberately altered evidence sets. Both hosts pass 17
focused tests, and a fresh archive replay reproduces one selected case.
The immutable source contract keeps its historical pre-execution status; the
new record closes only the selected examples. Full operating definitions,
physical classes and installed acceptance remain open. General result reuse
remains deferred until complete loaded-dependency identity and an explicit
semantic reuse audit are implemented. The current audit verifies fresh results;
more samples or cached success cannot close missing source requirements.

**Chunk 7 remains about 60% complete, low confidence (50–70%).** This is an
engineering estimate, not a percentage of devices qualified. The matrix still
has 287 partial entries, six unavailable real bindings and nine utilities.
The official bond-pad file remains an empty electrical placeholder. Full
operating envelopes, remaining physical classes, extracted behavior and exact
installed acceptance keep the chunk open. No device status or completion gate
was promoted. Chunk 8–12 forecasts remain conditional on these dependencies;
hosted speedups and family closure rates need actual measurements before a
completion-date forecast is credible.

**Snapshot: October 23, 2026; GF180 public current specifications on `da9759c`.**
Final sync: the batch and tracker are pushed as
[`b6c623b`](https://github.com/jonahsaunders/IC-Design-Studio/commit/b6c623b44ba7ad2e30adb5a8c00a1e13807d8db5),
and remote `experimental` matches. Its initial exact-revision snapshot has
seven queued and eight pending workflows; none has completed. The estimate
remains 60%, low confidence. This sync-only note stays local for the next
appropriate project push so it does not restart the active checks. Pending
hosted work is not acceptance.

The [new numerical specification checks](GF180_MOS_SPECIFICATIONS.md) compare
standard 3.3 V devices against pinned public GF180 values at W/L = 10/0.28 um
and 25 C. Both hosts complete ten corner/variant cases and detect all 240
faulty instances each. Independent audits reread 80 native files, 1,585,920
terminal-current samples and 400 model-file bindings per host. Reported currents
match exactly across Windows and Linux; all 47 affected tests pass on each.

Eight cases meet the printed current bounds. The two ff cases retain NMOS
590.277446 versus maximum 590 uA/um and PMOS -290.390199 versus minimum -290
uA/um. Direct public-model defaults reproduce the discrepancy. The work isolates
it from application export; it does not resolve its upstream cause. Limits are
unchanged, and the maximum-gm threshold estimate remains diagnostic because
the retained public source does not supply the complete extraction equation.

Both final native batches and audits were repeated after correcting the recorded
corner on deliberate wrong-corner tests. Initial numerical-pilot failures,
Windows sandbox test errors, exact sources and native evidence are retained.
The source bundle keeps its upstream Apache-2.0 license. This adds independent
acceptance evidence but does not promote any device or change a completion gate.

The verified archives preserve exact sources, public licenses, both complete
native batches and failed attempts. Restoring the archived sources reproduces
both nominal cases, 48 faulty instances and all seven new tests. After verifying
23,337 recoverable files, cleanup removed 1.04 GB from Windows and 1.43 GB inside
Linux. Archives and working sources remain; no administrator access or virtual
disk compaction was used. Final source tests and release-document checks pass.

**Chunk 7 remains about 60% complete, low confidence (50–70%).** The matrix still
has 287 partial entries, six unavailable real bindings and nine utilities.
Complete device envelopes, broader physical/process coverage, unresolved
specification differences and final installed acceptance remain open. The
next useful work is source-defined numerical/operating coverage for the remaining
families and resolution of required bindings; a completion date is not yet reliable.

**Snapshot: October 23, 2026; GF180/IHP shared fingers on `e44f7f3`.**
Final sync: this batch and its tracker are pushed as
[`da9759c`](https://github.com/jonahsaunders/IC-Design-Studio/commit/da9759cd46592ac43b7e8562559f2bc572628e17),
and remote `experimental` matches. Its first exact-revision hosted snapshot has
six running, eight pending and three queued workflows; none has completed.
The estimate remains 60%, low confidence. This sync-only note stays local for
the next appropriate project push so it does not restart the active checks.
Pending CI is not acceptance.

The [shared-finger layouts](MOS_FINGER_LAYOUTS.md) add 1–8 gate fingers per
device and retain separate 1–16-copy multiplicity. All 156 native layout
contexts pass; the qualification runner detects all 222 faults. Independent
readback checks 7,182 channels in both extracted netlists and exported masks,
plus 10,098 evidence bindings. Diffusion-group checks catch wrong physical
grouping that electrical comparisons cannot distinguish. All 216 prior
single-finger configurations remain identical, and six source editor cases
pass on each host.

The final isolated Linux suite passes **3,341 tests** (43 skips). Both hosts
pass all **58 affected tests** (two skips each). The earlier Windows full run
retains one obsolete single-finger expectation among 3,340 tests, with 67
skips; corrected coverage now passes in the affected suite. No final complete
Windows or installed-release pass is claimed. Initial failures remain retained.

The verified 183.9 MB archive and 3.0 MB checkpoint retain exact sources,
native results, initial failures and regressions. Archive restoration reproduces
nine native contexts, 72 faults and all 58 affected tests. Model and PDK assets
are unchanged; no new third-party asset was imported.

The parent hosted snapshot has six successful workflows, nine running, one
pending and one failure during OS dependency setup. The coil workflow now
avoids downloading an older KLayout immediately before the checksum-locked
version. Edited shell steps pass syntax checks; fresh hosted setup and final
installed acceptance remain outstanding.

All 35 evidence/matrix/release tests and release-document checks pass.
Before cleanup, every one of 74,227 non-bytecode files in this batch's temporary
trees was verified recoverable. Removing those copies freed 378.5 MB on Windows
and 4.51 GB inside Linux. Archives, repository, PDKs and engines are retained;
no administrator access or virtual-disk compaction was used.

**Chunk 7 remains about 60% complete, low confidence (50–70%).** There are
still 287 partial entries, six unavailable required bindings and nine utilities.
This closes the bounded GF180/IHP shared-finger implementation gap. Full device
envelopes, unsampled geometry, broader physical/tool-view coverage and final
acceptance keep chunk 7 open. No device status or completion gate was promoted.

**Snapshot: October 23, 2026; GF180/IHP parallel MOS on `16761b2`.**
Final sync: the batch and tracker are pushed as
[`e44f7f3`](https://github.com/jonahsaunders/IC-Design-Studio/commit/e44f7f318e428c764d9faae9ae5a879da483522a),
and remote `experimental` matches. Its first exact-revision hosted snapshot has
six pending and eleven queued workflows; none has completed. The estimate stays
60%, low confidence. This sync-only note remains local for the next appropriate
push so it does not restart the active checks. Pending CI is not acceptance.

The [parallel MOS layouts](MOS_PARALLEL_LAYOUTS.md) add 1–16 separately contacted
units to the standard GF180 C/D 3.3 V and IHP 1.2 V generators. Inverter placement
uses the full array height. All 144 rotated/mirrored device layouts and twelve
inverter contexts pass full native DRC and strict LVS; all 156 faults are detected.
Independent readback verifies 1,134 native transistors and 8,008 evidence bindings.
All 72 prior single-unit characterization sizes retain identical geometry,
terminals, roles and specifications. The legacy GF180 binding regression found
by the full suites is fixed; the original failing test remains unchanged.

The isolated Linux suite passes **3,328 tests** (42 skips). The Windows run of
3,328 tests retains one campaign-directory rename error and 67 skips. A bounded
publication retry now passes an actual Windows reader-lock test, permanent-error
and competing-destination controls. Final affected suites pass **64 tests** on
each host; the complete suites retain their earlier source snapshots and outcomes.
The final custom-emission guard rejects mismatched physical/model multiplicity;
272 positive GF180 cases retain identical geometry on each host. No fresh full
suite or installed-release pass is claimed for the final guards.

All six source editor workflows pass on each host. Restoring the verified source
archive and compatibility delta reproduces nine native contexts, 51 faults and
46 affected tests. Applying the final exact source delta passes the 64 affected
tests again on the reconstructed Linux source. Failed runs retain their own
records. A verified 107.1 MB main archive and final checkpoint retain the exact
sources, native results, editor evidence and replays. The parent `16761b2`
public-layout regression passed its pull-request and release-preparation jobs;
fresh hosted and installed acceptance remains separate.

The final evidence/matrix/release tests and historical GF180 source checks pass.
The earlier GF180 acceptance retains its exact tested campaign source; it does
not certify the newly changed application. The verified 48.8 MB checkpoint
retains final source deltas, regressions and replay. Verified temporary copies
were removed: 458.9 MB from Windows and 2.38 GB inside Linux, without administrator
access or virtual-disk compaction. Repository, tools, PDKs and archives remain.

The latest parent hosted snapshot has ten successful workflows, two running,
two pending and three queued. One job within a pending workflow timed out while
installing Ubuntu dependencies: downloading 46.9 MB took 20 minutes. It did not
reach qualification. Fresh hosted and installed acceptance remains outstanding.

**Chunk 7 remains about 60% complete, low confidence (50–70%).** The matrix still
has 287 partial entries, six unavailable required bindings and nine utilities.
Shared fingers, full operating envelopes, wider physical/process coverage and
final acceptance remain open. No device status or completion gate was promoted.

**Snapshot: October 23, 2026; RF default/public-layout follow-up on `2173746`.**
Final sync: this batch is pushed as
[`16761b2`](https://github.com/jonahsaunders/IC-Design-Studio/commit/16761b2ae4cdabbed9f3ebdeb18a2758dad3860d),
and remote `experimental` matches the local commit. Its first exact-revision
hosted snapshot has ten running, three pending and four queued workflows;
none has completed yet. This sync-only note remains local for the next appropriate
push so it does not restart the active checks. The estimate remains 60% with low
confidence; pending hosted work is not acceptance.

The [new default RF n-well binding](SKY130_RF_DEFAULT.md) resolves one previously
unavailable simulation choice. New SKY130 projects use `b26f7f28e659ddc1`; older
assets, candidates and saved project identities remain recoverable. Public model
originals and their Apache-2.0 license are retained with an explicit derivative
notice. The p-well RF candidate remains separate.

Both hosts pass nine corner/temperature conditions, 54 detected faulty instances,
54 runtime proofs and three incompatible-engine routes. Independent readback
checks 1,512 current samples per host; cross-host values match exactly. All 302
catalog interfaces pass or produce their expected rejection. Both complete
source suites pass **3,322 tests** (Windows 65 skips; Linux 42), with the final
isolated fixture correction separately checked on both hosts. Original failures
and source-change flags are retained and reconciled explicitly in the
[execution record](validation/sky130-rf-default-2026-10-23.json).

The hosted MiM contact-topology regression is repaired locally. All thirteen
public physical routes and both deliberate faults produce expected results;
the original amplifier polarity error remains a required mismatch. Independent
audit checks 854 file/rule bindings and 42 native capacitors without changing
their native extraction bytes. Both complete orientation batches also pass:
128 layouts, 94 physical/reference faults and 48 electrical conditions, with
400 capacitors and 2,400 integrity bindings independently re-read.

A verified archive retains the exact source, native results and initial failures;
restoring it reproduces the RF pilot, public comparator, both fault controls and
eighteen regression tests. Fresh hosted and final installed acceptance are still
required. The latest parent snapshot has nine successful workflows and two
public-layout job failures corresponding to the locally repaired regression;
other workflows remain running/pending. This batch has not claimed a hosted pass.

A verified 38.7 MB checkpoint retains the restored replay and final checks.
All 35 evidence/matrix/release tests, release-document checks and both workflow
checks pass. Verified temporary copies were removed: 3.37 GB from Windows and
8.32 GB inside Linux. Permanent evidence, the working repository, PDKs and engines
remain; no administrator access or virtual-disk compaction was used.

**Chunk 7 remains approximately 60% complete, low confidence (50–70%).** The
matrix now has **287 partial entries, six unavailable real bindings and nine
utilities**. Full operating envelopes, remaining models, wider physical/process
coverage and final acceptance remain open. No completion gate was reduced.

**Snapshot: October 23, 2026; first-MiM follow-up on `1461c4a`.**
The [first-MiM correction](SKY130_FIRST_MIM_LAYOUT.md) fixes two reproduced defects:
rotations exchanged model W/L, and some fractional dimensions placed contact cuts
too near an electrode edge. Both corrections retain original model/package bytes
and the existing geometry bounds.

**Final local results pass:** 64 first-MiM and 64 second-MiM layouts, 47 fault
controls for each family, plus eight mixed-family layouts and four mixed faults.
Independent audits check 416 native capacitors and 2,556 integrity bindings.
Both hosts pass all 24 first-MiM electrical conditions; the second-MiM Linux
regression passes its 24 conditions. Four corrupted-output controls are rejected.
Both source desktops, Windows/native staging and checked receipt, and 40 affected
tests on each host pass. The earlier complete suites retain their own revision;
this batch does not claim a new full-suite or installed-release acceptance.

A verified 146.1 MB archive retains 6.81 GB of logical source/evidence, including
the original failures. Restoring its exact sources and adapter reproduces two
native orientations, all six fault controls and one electrical condition.
The new full first-family and mixed-family checks are required in CI.
All 47 evidence/matrix/release tests and release-document checks pass. A verified
6.1 MB checkpoint retains the restored pilot and final checks. Verified redundant
copies were removed: 925.6 MB from Windows and 6.31 GB inside Linux. The permanent
archives, working repository, PDKs and engines remain; no administrator access or
virtual-disk compaction was used.

**Chunk 7 remains incomplete, approximately 60% by low-confidence engineering
estimate.** The matrix still has 286 partial entries, seven unavailable real
bindings and nine utilities. Complete device envelopes, broader physical/process
coverage and exact final hosted/installed acceptance remain required. No gate or
device status changed. The latest read-only hosted snapshot at `1461c4a` has six
successful, five running, two pending and three queued workflows; it is not final
acceptance. This batch will receive its own revision and hosted checks.

Final sync follow-up: the fixes, retained regression fixtures, main tracker and
public-source review are pushed as
[`2173746`](https://github.com/jonahsaunders/IC-Design-Studio/commit/21737469388cf68e4985ebb653e29b5390fd7375).
Remote `experimental` matches. Its first exact-revision hosted snapshot has seven
running, six pending and three queued workflows; none has reported failure.
Pending work is not acceptance. This sync/CI note remains local until the next
appropriate push so it does not restart the active checks.

**Previous completed batch, October 23, 2026.** Local evidence:
[rectangular SKY130 second-MiM extraction](validation/sky130-mim-orientation-2026-10-23.json),
with exact source hashes and baseline `096c275` on `experimental`. The tracker is
updated during project work, without a scheduled monitor.

The [rectangular-capacitor blocker](SKY130_MIM_ORIENTATION.md) is resolved for the
declared flat-layout adapter: **64 translated rotations/mirrors, 47 detected
physical/reference faults and 24 electrical conditions on each host pass**.
The independent audit verifies 200 extracted capacitors, 128 stream comparisons,
1,200 integrity bindings and raw complex responses. All 21 asymmetric electrical
controls per host detect swapped width/length through series resistance. Four
corruptions are rejected even when changed extraction checksums are rebound.

Both source desktops, Windows staging/receipt and 25 focused tests per host pass.
Both complete source suites pass **3,311 tests** (Windows 65 skips, Linux 58).
An 82.0 MB verified archive retains 3.63 GB of logical evidence. Restoring 6,755
source/input files reproduces two native orientations, all six faults and the
electrical pilot. The full batch and independent audit are now required by CI.

The verified 6.1 MB checkpoint retains final suite logs and replay outputs; a
53.2 MB supplement preserves original nested ZIP fixtures found by the cleanup
precheck. After checking every retained input, temporary copies were removed:
918.4 MB from Windows and 3.15 GB inside Linux. No administrator access or virtual
disk compaction was used. All 35 evidence/matrix checks and release-document
checks pass. The working repository, persistent PDKs and engine runtimes remain
in place.

The last hosted snapshot for the preceding `096c275` repair commit has eight
successful and eight running workflows, with no reported failure; pending work is
not acceptance. Exact new-revision hosted/installed acceptance is still required.
**Chunk 7 remains in progress:** 286 partial catalog entries, seven unavailable
real-device bindings and nine utility entries. The rough 60% estimate remains
low confidence. This batch resolves a concrete rotation defect without changing
the completion gate, promoting a device or proving measured RF accuracy.

Final follow-up: the RF/CI repairs and rectangular-MiM fix are pushed through
[`1461c4a`](https://github.com/jonahsaunders/IC-Design-Studio/commit/1461c4a8ec66a8a133096300d0ba39d7e6d2e11f),
and remote `experimental` matches. Its hosted snapshot has four successful,
eight running and four pending workflows; none has reported failure. This is
not final hosted acceptance.

A [fresh public-source review](validation/chunk7-public-source-review-2026-10-23.json)
confirms the upstream IHP bondpad is still a placeholder and does not establish
replacement bindings for the missing SKY130 ESD/VPP or IHP coil models. Existing
RF candidates retain their separate electrical/isolation limitations. Both
upstream trees and four source files are retained with verified identities.
No alias, device promotion or completion-gate change was made. This final source
review and sync note were held locally and are included with the first-MiM
follow-up. Their original source identities and limited scope are unchanged.

The [preceding CI review](CHUNK7_CI_RECOVERY.md) found **nine successful, four failed
and three cancelled workflows** at `b4e00d9`. This supersedes its earlier pending
snapshot. All three RF runners now reconstruct and verify the original corner
inputs; both hosts pass the full branch, reverse-bias/noise and transient batches,
the application checks and 21 focused tests. An independent inventory audit
verifies 8,730 retained raw files per host. Inputs, equations and thresholds are
unchanged. The initial incompatible Linux engine rejection is retained; the
reviewed RF engine passes the complete rerun.

IHP's global job budget and the affected dependency-download bounds are fixed
without removing any qualification gate. Fresh hosted and final installed
acceptance are still required. The requested rough 60% estimate remains low
confidence; these repairs do not justify increasing it or promoting any of the
286 partial entries. Seven required bindings and the broader device gates remain
open.

A verified 154.1 MB archive retains 1.71 GB of logical evidence. Restoring 1,203 source/input files reproduces all eight RF bias pilot cases and both transient pilot conditions. All original failure logs and the incompatible-engine rejection remain retained. The 35 additional evidence/matrix checks and release-document checks pass. Verified temporary copies were removed: 494.0 MB from Windows and 1.07 GB inside Linux; no administrator access or disk compaction was used.

The [MiM parameter correction](SKY130_MIM_MULTIPLICITY.md) fixes unused VM emission in a
separately versioned default and exact-source local import. **Both hosts pass 54 native
runs and all 1,728 faulty instances**, plus independent raw/deck audits. Both final
pilots, both source desktops, twelve rotated square layouts and six physical faults
pass. **Both complete source suites pass 3,301 tests** (Windows 65 skips, Linux 58). The
old default and upstream assets remain recoverable; saved projects are not silently
migrated.

A verified 90.4 MB archive retains 1.06 GB of logical evidence. Restoring 1,924
source/input files reproduces 18 native runs and all 72 faulty instances with identical
source and engine hashes. The local Git test-harness mistake was repaired with checked
source preservation, and final Linux tests verify that the live Git metadata stays
unchanged. These results close the reviewed parameter defect without promoting any
device or completing chunk 7. Exact new-revision hosted/installed acceptance remains
pending.

Final evidence bookkeeping also passes 32 checks and the release-document/workflow checks. The verified 10.3 MB checkpoint retains the restored replay and full-suite logs. Archived temporary copies were removed: 375.3 MB from Windows and 595.4 MB inside Linux. This used no administrator access or WSL disk compaction.

Historical follow-up for the preceding MiM-parameter batch: those application fixes and the tracker were pushed as
[`b4e00d9`](https://github.com/jonahsaunders/IC-Design-Studio/commit/b4e00d9bb89546feb3d9dfc728d57c2558bcdc18),
and the remote `experimental` branch matches. The exact-revision hosted snapshot
has four successful, three running, four pending and five queued workflows;
none has reported failure. Pending and queued runs are not acceptance results.
This follow-up note is local until the next code push, preserving the active
acceptance runs. The completed batch removes the reviewed MiM parameter defect;
seven unavailable required bindings, complete operating ranges, wider physical
and process-option coverage, and exact final installed acceptance still prevent
chunk-7 closure. At that checkpoint the rectangular MiM rotation issue remained open. The separate
October 23 adapter and its bounded acceptance above now address that defect.

The preceding [second MiM layout batch](SKY130_SECOND_MIM_LAYOUT.md) adds square
SKY130 metal4/cap2m/metal5 capacitors. **28 rotated layouts, 35 detected faults
and 21 extracted electrical comparisons pass.** Both host audits, 32 distinct
targeted tests per host, both source editors and Windows/local-native handoff
pass. The original small-landing failure was fixed. Rectangular rotation still
exchanges native W/L and fails strict comparison; the new recipe rejects it.
Those failures remain visible. This advances one physical recipe without
promoting device statuses or completing chunk 7.

A verified 95.3 MB archive retains 1.90 GB of logical evidence. Restoring 2,363
source/input files reproduces one layout, one electrical comparison and all
five faults. Both hosts pass the additional 32 evidence/matrix checks and the
release-document checks, bringing this batch to 64 distinct targeted tests per
host.
The older GF180 gate retains the exact originally tested source bytes; it is
not reassigned to this changed application.

At the start of this batch, experimental matched GitHub at `3c1b4b8`; hosted
checks were still in progress (latest snapshot: seven passed, seven running,
three pending; no failures reported). An empty exact-revision API response was followed
by a successful query showing all 17 runs, so the empty response is not a test
result. The new capacitor changes require their own hosted acceptance.

Final local follow-up: application and main tracker changes are pushed as
[`cf59069`](https://github.com/jonahsaunders/IC-Design-Studio/commit/cf590699f11b30c6edd7b103416e71c0ddd9a068),
and the remote experimental branch matches. The new revision has four successful,
five running, two pending and six queued workflows, with no failure reported
at this snapshot. This is not final hosted acceptance. Both verified archives
(95.3 MB evidence plus 10.4 MB checkpoint) retain the results and restored-source
replay. Verified temporary copies were removed: 94.9 MB from Windows and
2.04 GB inside Linux, without administrator access or disk compaction. That
follow-up note was retained locally until this code batch.

The latest [SKY130 default-geometry batch](validation/sky130-mos-defaults-2026-10-22.json)
fixes seven newly placed short symbols that failed model selection. Both hosts
pass **14 independent DC/AC cases for all 42 available MOS defaults**, with
588 valid device comparisons and 756 detected faulty instances per host.
Independent raw audits verify 92 files and 177,112 current samples across both
hosts. All 67 distinct affected tests and seven source-editor workflows pass
per host. The original model/package bytes and existing chosen dimensions are
preserved; the [guide](SKY130_MOS_DEFAULTS.md) records the exact source checks.

The 28.3 MB deduplicated archive preserves 5.05 GB of logical evidence, including
the original seven failures. Restoring 1,911 source/input files reproduces the
42-device pilot and all 84 faulty instances. These seven corrected defaults are
separate from the seven unavailable real-device bindings. This batch closes a
placement defect; it does not complete device envelopes, add 16 V physical
generation or promote any device/chunk status. Earlier hosted acceptance retains
its exact revision, and the new application needs its own hosted results.

Final follow-up: both hosts also pass 32 qualification/evidence checks, bringing
this batch to 99 distinct targeted tests per host; release-document checks pass.
The Windows-mounted Linux evidence attempt was interrupted while resolving PDK
paths. Unchanged tests from a verified Linux-local snapshot of `3c1b4b8` pass in
10.1 seconds (32.4 seconds including extraction and verification). This gives
future validation a faster execution path without changing qualification scope.
This follow-up note is retained locally to avoid restarting the active CI runs.

**Six gates are closed within their declared scope, one is active, and five
remain pending. This is not a 50% estimate of the remaining engineering work.**
The later gates include device qualification, complete chips and manufacturing
acceptance, which are substantially broader than the early reference gates.
No process is currently qualified for complete-chip tapeout.

The [qualification matrix](qualification/pdk-matrix.json) governs status. The
[twelve-chunk plan](PDK_QUALIFICATION_PLAN.md#sequence-and-gates) defines the
completion gates. Forecasts below are engineering judgment, not acceptance
evidence or promised dates.

## Evidence behind the current forecast

The acceptance records dated October 7 cover toolchain and GF180 geometry;
October 9 covers GF180 fill; October 11 covers IHP fill; October 16 closes the
explicit SKY130 public baseline. These are record dates, not measurements of
uninterrupted engineering time. Chunk 7 is still open in the October 23 matrix.
This history does not support extrapolating one fixed duration per chunk.

Recent chunk-7 work has produced concrete fixes and reusable verification:

- The [SKY130 MOS default correction](validation/sky130-mos-defaults-2026-10-22.json)
  replaces seven invalid starting dimensions with source-checked values. Each
  host passes 14 independent cases, 67 distinct tests, seven editor workflows,
  and all 756 faulty device instances. Saved/custom dimensions survive exchange.
  The original failures, raw audits and successful restored-source replay are
  retained; complete operating ranges and missing bindings remain open.

- The [SKY130 voltage layouts](validation/sky130-voltage-layouts-2026-10-22.json)
  add eight views covering four models. **128 layouts and 257 fault controls
  pass**, including all 20 native nominal model-bin centers and the corrected
  25 µm body-tap geometry. Both independent audits, eight editor workflows per
  host, 66 tests per host and four Windows/native handoffs plus four faults pass.
  An 81.9 MB archive preserves 3.06 GB of logical evidence; restored-source
  execution reproduces four positives and 31 faults. No device status is promoted.

- The [SKY130 threshold layouts](validation/sky130-threshold-layouts-2026-10-21.json)
  add six ordinary/per-finger views covering three models. **60 rotated layouts
  and 120 deliberate fault controls pass**, including both geometry checkers,
  exact native model/terminal/dimension readback and GDS/OASIS exchange. Both
  source desktops pass all six views; Windows/native handoff passes three valid
  layouts and three implant-fault controls. Each host passes 30 affected tests
  and 32 additional catalog/layout tests. Independent audits and restored-source
  replay pass. This removes a concrete generator/recognition gap, without closing
  the complete physical or operating envelope.

- The [SKY130 MOS voltage-boundary batch](validation/sky130-mos-bias-2026-10-21.json)
  passes all **60 local Linux cases for 33 symbol views / 11 models**, with
  6,300 valid device comparisons and 12,600 detected faulty instances. Final
  Windows/Linux pilots and 15 affected tests on each host pass. Independent
  audits verify the public voltage limits and actual terminal data; restored
  archive replay passes. This closes the declared finite boundary batch, while
  complete operating-envelope and physical qualification remain open.

- IHP isolation keeps its three physical terminals and internal tap/body
  connections. Two repeated cells retain distinct internal bodies.
- The latest isolation work passes **32 layout cases and 86 deliberate fault
  controls**, plus separate legacy tap and contact-boundary regressions.
- Affected source tests, Windows staging/local native execution, independent
  native-output audits and restored-archive replays pass. See the
  [physical record](validation/ihp-isolation-physical-2026-10-21.json) and
  [hierarchy record](validation/ihp-isolation-hierarchy-2026-10-21.json).
- The current default has 287 available catalog entries at `partial`; six real
  bindings remain unavailable. The RF default integration resolves one binding
  without proving complete operating envelopes. See the [device guide](DEVICE_ADAPTER_QUALIFICATION.md).

The wider requirement matrix also shows why later chunks cannot yet be called
nearly finished: chunk 8 has 11 `not_run` and one `partial` target/test rows;
chunk 9 has 30 `not_run`; chunk 10 has 12 `not_run`; chunk 11 has 20 `not_run`;
chunk 12 has eight `partial` and four `needs_definition`. These are **formal
coverage rows, not estimates of code written or equal units of effort**.

The [October 22 hosted acceptance record](validation/chunk7-hosted-acceptance-2026-10-22.json)
verifies **all 17 workflows passing at `e29cfd6`**, including desktop verification
and protected release preparation. Push and pull-request runs are counted
separately. Draft release `420396486` contains 24 assets; downloaded validation
and checksum records match their GitHub digests, and all remote asset digests
match the checksum inventory. Large payload binaries were not independently
downloaded or executed during this review.

The retained frozen tests cover hosted Windows Server 2022 installed scales
1/1.5/2 and portable mode, and Ubuntu 24.04 with an offscreen display. Clean
consumer Windows/Ubuntu manual checks, upgrades, multiple monitors and
accessibility remain separate. The statistical coordinator passes its sampling
and recovery gate with 99/128 numerical design trials passing their specifications;
29 failed design trials remain visible. This is not 128/128 design yield.

The older [release run](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/39640899481)
at `ae5a7a1` failed to create its draft with HTTP 403. The new successful draft
supersedes that open publication blockage. Earlier investigation suggested a
workflow-token/default-branch restriction; current success does not establish
the cause of the historical error. No permissions or credentials were changed.
The voltage-device and starting-dimension application changes still need their
own exact-revision hosted and final installed acceptance. The intermediate
`e8ac8bc` hosted snapshot had six successful, five running and six queued
workflows. The new `3c1b4b8` snapshot has six successful, six running, three
pending and two queued workflows. These unfinished snapshots are not final
hosted or installed acceptance results.

## How progress is likely to unfold

At the user's request, the **rough engineering estimate for chunk 7 is about
67% complete**, with a broad planning range of **55–75% and low confidence**
(October 26, 2026; baseline `e3fa0cc` plus the independently audited imported
hierarchy and editable physical parallel-array milestones). This is a judgment about the
implemented integration and accumulated verification work relative to the
remaining gate, not a measured coverage score or a fraction of time remaining.
Working device interfaces, selected electrical/physical batches and reusable
verification infrastructure are well advanced. Missing required model bindings,
complete source-backed operating ranges, broader physical/process-option
coverage and final installed acceptance still represent substantial work.
The estimate is not derived from test counts or the six earlier closed chunks;
it does not promote any device or change the chunk-7 gate. Revise it as those
remaining requirements become better defined. No overall project percentage or
completion date is implied.

1. **Device completion comes first.** Separate missing model/source information
   from implementation defects and finite test batches. Track each family by
   its remaining gate conditions; repeated sample additions can improve the
   product without moving overall completion proportionally.
2. **Extraction should become more systematic.** Reuse the native execution,
   fault controls, exact-source records and archive replay infrastructure from
   earlier chunks. Missing independent corner data can still hold a target open.
3. **Analog and larger digital work can share infrastructure.** Plan their
   specifications and fixtures together; qualify results only against the
   settled device, RC and process inputs. Mixed-signal and clock/reset coverage
   will require additional work beyond the current small references.
4. **Expect another slowdown at complete chips.** Pads, protection, power,
   package and reliability introduce requirements that block-level DRC/LVS
   cannot establish. This is a major remaining workload, even after chunks
   7–10 pass.
5. **Freeze inputs before final delivery acceptance.** Package and handoff
   reproduction should become more predictable at that point. All technical
   checks remain local. The existing chunk-12 gate separately requires written
   manufacturer/shuttle acceptance of the exact design; no submission is
   authorized by this tracker, and that dependency currently has no date.

I do not assign an overall percentage or calendar finish date while the device
and complete-chip inputs remain unresolved. The useful forecast is that **7 and
11 carry the largest discovery risk; 8–10 should benefit from existing tooling;
12 has a separate manufacturing dependency**. This is a conditional assessment,
not a guarantee that those middle chunks will be quick.

A credible time estimate requires finite remaining device/condition lists,
source-backed limits and RC corners, frozen block specifications, actual
chip/pad/package choices and measured durations for representative batches.
Once those exist, estimate each batch's implementation time, native run time and
likely repair cycles, then revise the forecast after execution. Until then,
an hours-to-finish claim would hide the largest uncertainties.

## Update history

| Date | Change | Effect on forecast |
| --- | --- | --- |
| 2027-01-01 | Repaired two faults that made IHP layout verification reject correct circuits with `M`-form transistors or named taps. Run 53162408477 passes the complete IHP physical check, last passed on October 23. | Restores documented IHP behavior for 0.24.1. Estimates unchanged; installed acceptance stays open. |
| 2027-01-01 | Recorded the first complete 0.24.0 draft, run 51813786057 at `34b27e73`, and re-hashed its three desktop packages. Added the acceptance handoff. | Hosted gates are complete for this candidate. Signing and consumer observations stay open; no device or process claim changes. |
| 2026-12-25 | Repaired two build-machine faults from release run 51697793973 at `bf4f4d0f`, which made no draft: a KLayout download timed out, and Windows `tar` refused to replace an unrelated file because it compares a 16-bit archive ID. Evidence now unpacks into an empty folder before replacing older copies. | Release reliability only; every check is kept and no device or process claim changes. The fault and the repaired steps were run on hosted Windows. |
| 2026-12-24 | Split the installed Windows checks over two machines. Packaging run 51531867295 at `cc4801c9` passed completely, with 6 seconds left of the six-hour limit; release run 51600959190 at `fa4b2378` (same files) was cut off at that limit and made no draft. Both halves are required and joined before release files are built. | Release timing only; every check is kept and no device or process claim changes. Both halves later passed on hosted Windows machines in 3 h 36 min and 3 h 53 min (run 51697793973). |
| 2026-12-24 | Repaired shared Windows settings between desktop tests. The real packaging run 51498086481 at `d84b79e4` passed the screenshot, 3D viewer and digital first-run steps that stopped both 0.24.0 release attempts, then failed the native interface test: an earlier script had left the layout view saved in the registry. That failure was reproduced and every desktop script now uses its own settings. | Test isolation only; no device or process claim changes. The installer has not been built yet, so 0.24.0 has no draft. |
| 2026-10-26 | Completed the new parallel-array source rehearsal: 30 fresh GUI/native arrays, 20 routed edits, 60 received-input electrical runs, 31 rejected corruptions, both 582-test lanes, 3,759-test Linux discovery and exact-path restored independent audits. Added mandatory Windows/Linux installed gates. Linux earlier straight-resistor desktop and retained raw readback also pass. | Closes the selected source integration; fresh packaged array acceptance and full-family gates remain open. Estimate stays 67%, low confidence (55–75%). |
| 2026-10-26 | Completed the selected imported hierarchy class and editable physical parallel arrays for all five LI/M1–M4 models, with independent native/electrical audits, exact single-unit preservation and archive recovery. Both six-stage source lanes and complete 3,725-test Linux discovery pass. Reduced repeated Linux build dependencies while preserving release gates; retained original desktop failure and exact repaired candidate separately. | Concrete hierarchy and physical-array gaps close within their declared scope. Estimate rises to 67%, low confidence (55–75%). Full device envelopes, six bindings and applicable installed acceptance remain open. |
| 2026-10-25 | Delivered native straight LI/M1–M4 editing and separate M1–M4 extracted-electrical integration across five passive sections and three temperatures; independent native, mask, electrical and fault audits pass. Both final 442-test source lanes and all three GUI probes pass; verified compact retention and GitHub delivery/merge feedback are complete. | Missing editor capability and four-model linkage are closed within the declared scope. Estimate rises to 65%, low confidence (55–75%); full family gates and all catalog statuses remain unchanged. |
| 2026-10-24 | Verified all seven desktop jobs and completed the defined MiM installed recipe at `65614924`. Added actual five-section mismatch-alias source acceptance: 45 native runs and 399-test feedback per host, independent audits and verified compact recovery. | Concrete installed and alias milestones completed; all family statuses remain partial. Estimate stays 60%, low confidence (50–70%). |
| 2026-10-23 | Added source-locked GF180 current specifications: ten completed cases and 240 detected faults per host, identical current measurements, independent raw audits and both 47-test passes. Two fast-corner cases retain literal published-bound mismatches, also present with direct public-model defaults. | Stronger independent numerical evidence; full device qualification is still open. Estimate remains 60%, low confidence. |
| 2026-10-23 | Added bounded GF180/IHP shared MOS fingers: 156 valid layouts, 222 detected faults, 7,182 independently read channels, preserved single-finger behavior, final Linux 3,341-test pass and both 58-test affected passes. Verified archive restore and reduced redundant hosted setup downloads. | Closes sampled shared-finger support; full device envelopes, missing bindings and final acceptance remain. Estimate stays 60%, low confidence. |
| 2026-10-23 | Added GF180 C/D and IHP standard MOS parallel layouts: 156 valid native contexts, 156 detected faults, 1,134 independently checked transistors, preserved single-unit behavior, the 3,328-test Linux suite and both final 64-test affected suites. The Windows full-suite campaign lock failure is retained and addressed by a tested retry. | Closes a concrete physical multiplicity gap. Shared fingers, full device envelopes, six unavailable bindings and final acceptance keep chunk 7 open; estimate remains 60%, low confidence. |
| 2026-10-23 | Added the sampled RF n-well default binding; unavailable real models fall from seven to six. Repaired the public MiM contact-topology regression with original fault controls. Both 3,322-test suites, independent audits and archive replay pass. | A concrete model-availability blocker is closed; all 287 available entries remain partial. Broader envelopes and final hosted/installed acceptance remain open. Estimate stays about 60%, low confidence. |
| 2026-10-23 | Closed bounded rectangular second-MiM orientation: 64 layouts, 47 faults, both 24-condition electrical batches, independent audits, both 3,311-test suites and archive replay pass. | Removes the identified rotation defect. Full device, remaining-model and installed-release gates remain open; no increase to the low-confidence 60% estimate. |
| 2026-10-23 | Repaired stale RF corner guards; both hosts pass 360 branch cases, 360 bias/noise cases, 90 transient conditions, application checks and 21 focused tests. Corrected IHP total-job and dependency-download limits. | Removes confirmed qualification regressions. Fresh hosted acceptance is pending; no device promotion or increase to the low-confidence 60% estimate. |
| 2026-10-22 | Pushed `b4e00d9`: source-locked MiM multiplicity correction and saved-revision preservation; 54 native runs per host, both 3,301-test source suites, independent audits and archive replay pass. Recovered the isolated test-harness Git mistake without losing source changes. | One concrete integration defect is closed. All device statuses remain unchanged; exact-revision hosted acceptance is still running. This final sync note is local until the next code push. |
| 2026-10-22 | Verified all 17 workflows and exact-release validation at `e29cfd6`; application commit `1647800` adds four voltage/native MOS generators passing 128 layouts and 257 faults after fixing the 25 µm substrate-tap violation; both-host regressions, source desktops and archived-source replay pass. | The older release-publication blockage is superseded by an observed successful draft. Device envelopes, seven missing bindings and new-source acceptance remain open. |
| 2026-10-21 | Initial tracker created from the matrix and acceptance records at `5095283`; isolated-body fixes and repeated-cell regression recorded. | Six scoped gates closed; chunk 7 remains the active critical path. No later gate promoted. |
| 2026-10-21 | Completed the 60-case SKY130 public MOS bias-boundary batch, both final host pilots, independent raw audits and restored-source replay; added ongoing pilot checks. | The finite boundary coverage for 33 views is now verified. Missing bindings, full envelopes and physical coverage still prevent chunk-7 closure; no overall finish date follows from this batch. |
| 2026-10-21 | Preserved qualification commit `e7c3aa9` locally; 13 existing remote workflows pass and three remain active. Verified archives and replay allow redundant generated runs to be removed. | Push is deferred to preserve ongoing acceptance. No hosted result is claimed for the new pilot configuration. |
| 2026-10-21 | Completed three SKY130 threshold-model generators: 60 layouts, 120 faults, both desktop paths, Windows/native handoff and independent archive replay. Retained 62 distinct affected/catalog tests per host. Changed desktop CI to preserve active acceptance while queuing updates. | Six symbol views gain verified sampled physical support. Seven missing bindings and complete envelopes still block chunk 7; the older draft release also exposed a GitHub 403. |
| 2026-10-21 | Pushed through `e29cfd6`; verified evidence restore before removing this batch's redundant runs. Reviewed the new workflow snapshot and documented the default-branch/workflow-token restriction matching the older release failure. | Local qualification is retained and current hosted checks are progressing. Device blockers and publication authorization remain open; the later documentation note is local pending the next appropriate push. |

During subsequent project work, update the snapshot and affected rows, append a
brief history entry for meaningful changes, and explain whether the remaining
work became smaller, larger or better defined. Keep verified status separate
from confidence and estimates. Preserve prior failures and acceptance scopes.

Cleanup for this batch removed 1,764,806,858 bytes of verified Windows test
copies and 3,788,445,812 bytes inside Linux. The 28.3 MB primary archive and
87.9 MB checkpoint retain the evidence and exact committed source snapshot.
No Windows administrator action or disk compaction was used.
