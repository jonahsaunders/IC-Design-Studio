# Release status

## 0.24.1 Studio Complete

[Release v0.24.1](https://github.com/jonahsaunders/IC-Design-Studio/releases/tag/v0.24.1) was
published on **2027-01-02 at 12:52 UTC** from commit `3b1dcc9d2038c2f0bc8be7c0c20f7834738257b7`
with 27 files. It [repairs two IHP verification faults](UPDATE_0.24.1.md#fixed). [Download and setup guide](DOWNLOADS.md)

| Requirement | State at publication |
|---|---|
| Seven hosted gates | Passed in [run 53169630562](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/53169630562). Attempt 1 could not download KLayout for one SKY130 job. Attempt 2 reran that job and the steps after it. |
| IHP physical check | Passed every step on the same application source in [run 53184054432](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/53184054432). Two earlier attempts on the release commit ran out of time in one step with every reported case passing. |
| Package bytes | Setup, portable ZIP and joined Linux archive downloaded from the public links and re-hashed on 2027-01-02. All match the release checksums. |
| Windows signing | Setup and application are **unsigned**. |
| Consumer Windows and Ubuntu | **Not run.** The maintainer published without these observations. This does not count as acceptance. |
| Physical LAN/VPN | Not run. |

## 0.24.0 Studio Complete

> **Known issue in 0.23.1 and 0.24.0 · IHP layout verification.** **Verify IHP
> layout with public geometry decks** can reject a correct layout. It happens when
> the schematic file writes standard transistors in the `M` form, or when the
> circuit has both standard transistors and named `ptap1` or `ntap1` taps. The
> faults cannot make a wrong layout pass. Both are repaired in
> [0.24.1](UPDATE_0.24.1.md#fixed).

[Release v0.24.0](https://github.com/jonahsaunders/IC-Design-Studio/releases/tag/v0.24.0) was
published on **2027-01-01 at 15:19 UTC** from main commit
`34b27e73ad8c66250a4bd4dbf89310101e504abb` with 27 files.
[Release run 51813786057](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/51813786057)
completed on **2026-12-25** and passed all seven required gates. [Download and setup guide](DOWNLOADS.md)

| Requirement | State at publication |
|---|---|
| Seven hosted gates | Passed for the commit above |
| Package bytes | Setup, portable ZIP and joined Linux archive downloaded from the public links and re-hashed on 2027-01-01. All match the release checksums. |
| Windows signing | Setup and application are **unsigned**. The maintainer accepted an unsigned engineering preview on 2027-01-01. |
| Consumer Windows and Ubuntu | **Not run.** The maintainer chose on 2027-01-01 to publish without these observations. This does not count as acceptance. |
| Physical LAN/VPN | Not run. |

The [hands-on checklist](ACCEPTANCE_0.24.0.md) still applies to these exact files,
and any result should be recorded against them. See the
[release notes](UPDATE_0.24.0.md) and [capabilities](CAPABILITIES.md) for scope.

## 0.23.1 desktop engineering preview

> **Known issue in 0.23.1 · rerun lumped post-layout estimates.** On a schematic
> with drawn wires, a lumped estimate leaves the added parasitic capacitors
> unconnected, so its result matches the schematic. Do not rely on these
> estimates in 0.23.1. Distributed RC and Magic extraction use separate code and
> are not affected. The repair is in [0.24.0](UPDATE_0.24.0.md#repairs-in-this-candidate).

[Release v0.23.1](https://github.com/jonahsaunders/IC-Design-Studio/releases/tag/v0.23.1) was
published on **2026-11-19** from commit
`66368f8d1842439fbbef262cd4da1c4e6fed35df`. It includes a Windows x64
installer and portable ZIP, a two-part Linux x86_64 archive, corresponding
source, validation evidence and checksums. [Download and setup guide](DOWNLOADS.md)

The [qualification progress record](QUALIFICATION_PROGRESS.md#windows-build-and-public-release-checks)
documents the hosted checks, Windows recovery and archive verification.
[Publication run 44623414028](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/44623414028)
records the successful upload. See the [release notes](UPDATE_0.23.1.md) for
changes and [release follow-ups](RELEASE_FOLLOWUPS.md) for remaining consumer
acceptance.

## 0.23.0 desktop engineering preview

The source at this release was **0.23.0**. Its [release notes](UPDATE_0.23.0.md)
describe the editing, engine setup, help and display-sizing repairs.
[Release v0.23.0](https://github.com/jonahsaunders/IC-Design-Studio/releases/tag/v0.23.0)
was published on **2026-10-03 at 17:58 UTC** from main commit
`6c9cf950737c5d0e793d47ef8e9ddcb7caa72b83`. Authenticated GitHub metadata
checked on **2026-10-04** identifies it as a public, non-prerelease with **23
assets**: Windows x64 Setup and Portable downloads, a Linux x86_64 archive,
corresponding source, validation/evidence records, split physical evidence and
checksums. The linked release lists the original filenames.

[Release preparation run 37135864594](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/37135864594)
completed successfully for that exact commit. All seven required gates passed:
desktop/package, interoperability, pinned physical, digital, VGA, statistical
campaigns and reference compatibility. The release's validation records identify
the tested version, installer/archive hashes and hosted execution scope. This
metadata check did not independently download, re-hash or run the package bytes.
Later source or documentation changes do not change the published package's
identity. Earlier dev25 results retain their recorded sources and assets.

Ordinary branch previews remain unpublished drafts. An explicit public release
request on `main` stages the complete qualified assets in an attempt-specific
draft, then promotes it to the canonical `v0.23.0` release only after uploads
succeed. Public mode creates a regular GitHub release; **engineering preview**
still describes the application's supported scope. A draft or absent tag for
another candidate does not establish a public Windows/Linux download.
See [public release preparation](RELEASING.md#public-release-preparation).

The Windows package remains unsigned. Hosted checks do not establish all
consumer Windows/Ubuntu, mixed-monitor, accessibility or physical LAN/VPN
observations. These remain separately tracked in
[release follow-ups](RELEASE_FOLLOWUPS.md); broader process signoff and macOS
desktop qualification are not claimed.

## Archived source and package snapshot · 2026-09-30

The source at this checkpoint was **0.22.0.dev25**. It included the [Student Hub](STUDENT_HUB.md),
[bounded SAR simulation](MIXED_SIGNAL_SAR.md), [digital workspace](DIGITAL_WORKSPACE.md),
and [reliable design workflow](RELIABLE_DESIGN_WORKFLOWS.md) changes. A shared
version number does not mean two source commits or desktop packages are identical.

Authenticated GitHub metadata checked on 2026-09-30 records these two latest
completed draft preparations, each with 23 assets and no publication timestamp:

| Draft | Exact source commit | Preparation result |
|---|---|---|
| [Main preview](https://github.com/jonahsaunders/IC-Design-Studio/releases/tag/untagged-acb598aac62045d768f7) | `168976360c18a0c5fa038bf9e8b89e85c6d781a8` | [36509225273](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/36509225273), completed successfully |
| [Experimental preview](https://github.com/jonahsaunders/IC-Design-Studio/releases/tag/untagged-675c8eb70526765cc344) | `c33cee4dbbab1cdafb03f11a7aa1d11b08230c57` | [36559252677](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/36559252677), completed successfully |

Both remain **draft prereleases**. Their assets include application/source
packages, platform validation, qualification evidence and checksums; physical
evidence is split into four parts with a manifest and reassembly helper. This
metadata review did not download/re-hash assets or execute consumer acceptance.
The later merged README source at `34c4a9a7d94c8bcc234ef579186676c866053d9c`
is not either packaged source. See [downloads](DOWNLOADS.md).

The current [draft workflow](../.github/workflows/release-preview.yml) requires
**seven** same-commit jobs: desktop/package, interoperability, physical, digital,
VGA, statistical campaigns and reference compatibility. Successful historical
six-gate drafts retain their original scope; new candidates use the current gates.
GitHub issues #8, #9, #10 and #31 were still open in the 2026-09-30 check.
Consumer Windows/Ubuntu, signing-policy and physical LAN/VPN observations remain
separate from hosted success; see [acceptance tracking](RELEASE_FOLLOWUPS.md).

## Archived dev25 checkpoint · reviewed 2026-09-21

The following sections preserve dated results and their original source identities.
Their test totals and release-state statements describe those checkpoints, not
the current branch or a fresh review of every historical asset.

The earlier [reliable-workflow source update](RELIABLE_DESIGN_WORKFLOWS.md)
adds receipt-verified recovery, faster layout editing, evidence-driven workflow
states, a smaller physically checked Banba fill candidate and shared reference
qualification. These changes require new package qualification; they do not
change the historical draft or close the consumer acceptance gates below.

As reviewed on 2026-09-21, [PR #34](https://github.com/jonahsaunders/IC-Design-Studio/pull/34)
and the Windows evidence fixes in [PR #35](https://github.com/jonahsaunders/IC-Design-Studio/pull/35)
are merged into `experimental` at `a2df5e81654e7509f82aa9dceaf099cc476f4d6a`.
[PR #32](https://github.com/jonahsaunders/IC-Design-Studio/pull/32) merged that tree
into `main` at `a88cfe1cfe20254638b7bd97ec9128e843578282`.

The [dev25 draft](https://github.com/jonahsaunders/IC-Design-Studio/releases/tag/untagged-a3463df6d52385cb7532)
targets the latter commit and contains 16 application, source, validation,
evidence and checksum assets. Its [release run](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/35550664971)
passed all six required workflows: desktop/package, external interoperability,
pinned physical, digital, VGA and statistical campaigns. Hosted Windows Server
2022 installed-app checks and Windows/Linux archive execution passed. This is
an unpublished draft, not consumer Windows/Linux or physical-network acceptance.

The [review record](validation/dev25/release-acceptance-review.json) retains
the exact commits, source tree, jobs and GitHub-reported asset digests. Use the
[acceptance handoff](DEV25_ACCEPTANCE_HANDOFF.md) for the remaining physical
checks and signing decision. Package bytes were not independently re-hashed in
this source follow-up. Version numbers alone are insufficient: new performance
changes on `experimental` are not covered by the existing draft's package results
and require their own hosted qualification before packaging or promotion.

The local numerical qualification below was published in commit
`4ce77713a26b34e1e46ff7cde9788c6aa4be5b2a`. Its first hosted run exposed a
menu-placement regression and a path filter that omitted the required VGA gate.
Live action checks also exposed a callback routed to an unsupported generic
template. The follow-up puts the process-specific reference commands in their
existing Examples/Generate submenus, dispatches reference creation to its actual
factory with the active-run guard, and runs VGA on every push and PR. The
[integration follow-up record](validation/dev25/ci-integration-followup.json)
identifies the changed files and focused checks; the original numerical evidence
remains tied to its original source. The successful hosted release run above
covers the subsequently merged implementation, including the Windows fixes.

The [retained local core run](validation/dev25/core-tests.json) completed 984 tests
with 35 skipped and no failures. Separate actual-ngspice RC and saved-bias checks
and [offscreen Qt reference checks](validation/dev25/gui-reference.json) retain
their own evidence. These checks cover the recorded source and host.

The [local statistical workload](validation/dev25/statistical-campaign.json)
completed 1,152 actual ngspice cases, verified analytical results and recovered
from abrupt coordinator termination. A [final-source smoke](validation/dev25/statistical-campaign-final-source.json)
rechecked 36 cases after additional input guards. These are one-host source
checks; the [local worker probe](validation/dev25/campaign-worker-probe-same-host.json)
explicitly reports same-host scope. The required hosted statistical gate passed
in release run 35550664971; physical two-host acceptance remains open.

The [bounded SKY130 device qualification](validation/dev25/sky130-devices.json)
passed 14 cases with actual engines, including ten DRC/LVS-clean coupons and four
detected faults. [Offscreen Qt device dialogs](validation/dev25/gui-sky130-devices.json)
passed their four checks. These records identify their tested geometries and
model limitations; they do not qualify arbitrary layouts or package execution.

The historical [desktop scale measurements](validation/dev25/desktop-scale.json)
recorded about 1.7 seconds per synthetic 500-device/10,000-shape edit without a
latency budget. The experimental [responsiveness follow-up](DESKTOP_RESPONSIVENESS.md)
retains a new same-host comparison and enforces a 1,500 ms ceiling on every
edit/undo/redo sample. Its source-only offscreen results do not qualify the
existing draft, consumer displays or an immediate-response target.

The initial process-RC run is [superseded diagnostic evidence](validation/dev25/process-rc-evidence/retention.json):
AC/admittance checks exposed capacitance redistribution defects in pinned Magic
8.3.600. The [bounded correction](ANALOG_REFERENCE_WORKFLOW.md) preserves the
actual resistance graph while conserving the original capacitance matrix.
The [corrected process-RC qualification](validation/dev25/process-rc.json) passed
all 76 cases with unchanged implementation, including real AC coupon-matrix
checks, complete saved-bench physical flows and deliberate fault/evidence
rejections. Its transistor-condition and pinned-deck scope remains explicit.
The [two-stage amplifier](validation/dev25/two-stage-opamp.json) passed all
216 schematic/extracted case pairs across 27 PVT combinations, four fixtures
and two geometries. Both geometries passed full DRC and unique LVS. The matched
input-pair length update preserved device IDs and saved requirements; executed
implementation hashes remained unchanged. The
[aggregate source record](validation/analog-reference-qualification.json)
retains these identities and the bounded scope of each local result.

Consumer Windows/Linux, physical LAN/VPN and the signing policy remain tracked
in [release acceptance](RELEASE_FOLLOWUPS.md): issues #8–#10 and #31. Their
historical dev24 wording does not establish dev25 acceptance. Native speaker
quality, mixed-monitor behavior and accessibility need recorded observations
from the exact packages. Use [native acceptance](NATIVE_DESKTOP_ACCEPTANCE.md).

## Preceding integrated-analog baseline

All five required PR workflows for the earlier `experimental` head
`46658f81b378743f39bbc10d4c83c5b8ceb583d1` completed successfully:
[Windows/Linux desktop](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/35522448103),
[external interoperability](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/35522447935),
[pinned physical](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/35522447887),
[digital](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/35522447931)
and [VGA](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/35522447971).
The [desktop push run](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/35522444768)
also passed. These runs precede the dev25 changes, corrected RC profile and new
statistical gate. They do not qualify the later dev25 implementation or packages.

## Historical dev24 package checkpoint

The [dev24 draft](https://github.com/jonahsaunders/IC-Design-Studio/releases/tag/untagged-e3e5d7e577374e15b9ff)
targets `0f83dead7a25090ad97e3e07648d86248bd4e661` and has 14 assets. Its
[draft preparation run](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/35465920816)
passed all five required workflows. The draft remains unpublished. That commit
fixed the Qt characterization plot-selector collision and added exact-package
VGA checks; it precedes the integrated analog-workflow changes and dev25.

The sections below retain historical version-specific evidence and limitations.

# Experimental dev23: inductor design and EM exchange

The [dev23 update](UPDATE_0.22_DEV23.md) adds five spiral shapes, target-L search,
background preview, actionable validation, declared DC resistance and opt-in RL
simulation, plus saved EM exchange and results. It targets `experimental`.
The PDK profile extension adds a generic material/mapping editor, revision-bound
reusable profiles and matched solver GDS/XML exchange. Support requires supplied
physical data; no foundry-specific electrical qualification is inferred.
The [openEMS integration](OPENEMS.md) includes the solver and Python in desktop packages, with simple controls and
an explicit measurement fixture. Its [validation record](validation/openems.json)
separates synthetic process tests from actual field-solver execution.
See the [creator guide](INDUCTOR_CREATOR.md) and
[dev23 validation record](validation/experimental-dev23.json).
Desktop package and physical/interoperability claims require the new commit's
hosted checks; prior dev22 packages do not contain this upgrade. Native execution
checks do not establish process-calibrated RF accuracy.

# Experimental dev22: inductor creator

The [dev22 update](UPDATE_0.22_DEV22.md) adds **Tools → Inductor creator…** to
`experimental`. See the [creator guide](INDUCTOR_CREATOR.md) for its saved recipe,
connectivity behavior and DC-estimate limits. Local evidence is recorded in
[the dev22 validation record](validation/experimental-dev22.json). Exact-commit
desktop, physical and interoperability Actions results gate each versioned draft.
Earlier dev20/dev21 packages do not contain this feature.

# Experimental dev21 source update

The [dev21 workflow and recovery update](UPDATE_0.22_DEV21.md) targets `experimental`.
Its versioned packages must pass checks for their own source commit. The dev20
draft below does not contain these changes. Local and hosted validation for this
update is recorded in [the dev21 validation record](validation/experimental-dev21.json).
Native consumer and mixed-monitor acceptance remains pending; use the
[native acceptance tool](NATIVE_DESKTOP_ACCEPTANCE.md) to record actual observations.

# Release status — 0.22.0.dev20 candidate

Dev20 resolves the detector's resistor extraction mismatch and internal pin-alias
findings with a verified upstream technology backport and strict full-circuit
LVS. The new optional DC startup setting supplies first-point voltage guesses,
allowing HSA to complete without relaxing timeouts or accuracy. The generated
native testbench includes both DUT views, supplies and embedded models.

## Confirmed dev20 hosted checkpoint

The experimental branch was merged through [PR #13](https://github.com/jonahsaunders/IC-Design-Studio/pull/13)
on September 12, 2026. Main commit `6b1e30f3d13c1dcb8d662523fd6cf4919f1b2a0d`
contains the completed via/Autovia and README changes from PRs #16 and #17.
[Release run 34703715977](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/34703715977)
passed both desktop/package targets, interoperability and physical qualification,
including the imported-detector Autovia test. Draft `v0.22.0.dev20` has all 12
expected assets uploaded; it has not been published.

The separate [main physical run 34703715839](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/34703715839)
was cancelled during the final Autovia GUI step near its 30-minute job limit.
The release workflow's physical job on the same commit passed in 29 minutes
37 seconds. This is evidence of little aggregate timing margin, not proof of an
application crash. Physical CI now separates inverter, analog, detector and
desktop work while retaining the `sky130` aggregate check and release evidence
artifact. Individual circuit timeouts, numerical tolerances and fault gates are
unchanged. New source commits still need their own hosted results.

Clean consumer Windows 10/11, native Ubuntu display/upgrade/accessibility,
physical LAN/VPN and signing decisions remain outstanding. See issues
[#8](https://github.com/jonahsaunders/IC-Design-Studio/issues/8),
[#9](https://github.com/jonahsaunders/IC-Design-Studio/issues/9),
[#10](https://github.com/jonahsaunders/IC-Design-Studio/issues/10) and
[release follow-ups](RELEASE_FOLLOWUPS.md).

## Executed dev20 evidence

The [validation record](validation/0.22.0.dev20.json) records the actual checks,
source hashes and engine evidence. See [the reproduction guide](OPEN_PROJECTS.md)
for commands, the extraction correction and the runnable testbench.

| Check | Result |
|---|---|
| Core regressions | 611 tests; 3 environment skips |
| Detector strict LVS | Full physical circuit matches uniquely; top pins equivalent; no property errors |
| Negative controls | Enable open, child substrate miswire and 14.10→13.94 µm length fault all detected |
| HSA detector sweeps | All 16 codes compared with the independent source reference, 301 points each |
| Native desktop bench | Saved/reopened project runs in HSA through the app engine; code 0 agrees with the reference |
| Desktop editing | Attachment, move/undo, both-view persistence, DC startup undo/reopen and the F5 analysis action checked in offscreen Qt |
| Layout exchange | 38 cells; exact region, text and hierarchy/array comparisons |

The HSA startup point and full sweep each retain the existing 120-second
qualification limit. Solver and LVS tolerances remain unchanged. Local Linux
execution needed the same temporary-file path shim and offscreen Qt platform
as dev19. Package and platform claims require the exact commit's Windows/Linux
Actions results; no signed release is implied.

Two upstream HVI parent/child warnings remain in Magic's source-to-GDS conversion.
This LVS result uses fresh extraction of the original native Magic cells; exact
GDS/native/GDS roundtrip does not certify the earlier conversion step. Transient
hysteresis, full PVT and extracted simulation remain outside this detector's
nominal DC gate.


The previous dev19 update added [real open-project import qualification](OPEN_PROJECTS.md), reviewed
layout attachment, native array expansion, layout text preservation and
[restart recovery for submitted review actions](REVIEW_RECOVERY.md). New imported
layers remain visible when reloading saved layer preferences. Unowned shape moves
avoid reconstructing unrelated footprint groups.

## Earlier dev19 source evidence

The [local validation record](validation/0.22.0.dev19.json) records Linux/Python
3.12 source execution, exact source/deck hashes and its environment limits.

| Executed check | Result |
|---|---|
| Core regression | 607 tests, 3 environment skips; the skipped Magic exchange also passed separately with the pinned engine |
| Pinned physical inverter | All 4 nominal and deliberate-fault cases passed |
| Analog qualification | All 45 simulation, extraction and deliberate-fault cases passed |
| Bundled PDK simulation | GF180 startup, SKY130 inverter and native catalog paths with spaces passed |
| Review recovery desktop | 5 scenarios passed, including real lost HTTP acknowledgement, panel reconstruction and exactly-once retry |
| Imported detector desktop | Reviewed attachment, exact undo/redo, move/undo, save/reopen, child navigation and visible layer restoration passed |
| 3D software viewer | 5 desktop scenarios passed with the offscreen renderer |
| Detector schematic | Native/reference and exported/reimported hierarchy matched through pinned Netgen |
| Detector nominal DC | All 16 codes passed; switching thresholds 3.30–5.46 V matched the reference on the same 10 mV step |
| Detector layout exchange | 38 cells and 1,368 cell/layer comparisons passed exact geometry, text and hierarchy checks |
| Detector full physical consistency | Historical dev19 failure; resolved by the dev20 extraction correction above |
| Detector app-default HSA | Historical dev19 timeout; resolved for the dev20 bench using DC startup hints |

These results were produced from the dev19 working tree based on `c3e3503`.
The sandbox needed a temporary-file path shim for ngspice and an offscreen Qt
platform. They do not qualify packaged binaries, native displays or physical
networks. The Windows/Linux and external-tool workflows must pass on this PR's
exact commit. A release has not been published.

For the 10,000-shape workload on this host, median commit time changed from
40.59 to 34.77 ms and complete edit/check/recovery time from 259.17 to 236.67 ms.
The baseline used three samples and dev19 five; these are small local samples,
not a cross-machine performance guarantee. The evidence retains stage medians;
recovery snapshot copying and broader workloads remain open.

Physical LAN/VPN/firewall acceptance, consumer-machine installation/upgrade,
accessibility, signing and macOS qualification remain tracked in
[release follow-ups](RELEASE_FOLLOWUPS.md). General offline design editing and
unsent review draft recovery also remain roadmap items.

## Earlier candidate updates

Dev18 adds [guided encrypted network hosting](LIVE_COLLABORATION.md#host-a-session-on-your-network),
automatic host certificates, invitation-scoped trust, connection checks and
saved HTTPS workspace restart. Schematic annotations support direct selection,
dragging, text editing, duplication, deletion and personal undo in shared sessions.
Source and packaged desktop acceptance exercise two editors over real HTTPS on
an isolated loopback test interface, including wrong-certificate and hostname
rejection. Physical LAN/VPN devices and firewall configurations require separate
acceptance. Use dev18 desktops for certificate-bearing invitations; database 3,
document protocol 2 and recovery journal 2 remain unchanged. Consult this commit's
Windows/Linux Actions results for package qualification.

Dev17 adds [button-driven local hosting](LIVE_COLLABORATION.md#start-a-local-server-with-a-button),
automatic host key handling, persistent server identity and automatic restart
when resuming saved local workspaces. Source and installed Windows/Linux checks
exercise two editors, startup failures, credential isolation and undo after
restart. This adds no database or document protocol migration.

Dev16 adds [automatic workflows and threaded review](WORKFLOW_REVIEW_0.22.md),
with an explicit testbench context, visual ECO inspection and server-enforced
reviewer permissions. The server database upgrades to version 3; document
protocol 2 and shared-folder version 2 remain unchanged. Each platform must pass
its exact-commit checks before its packages are considered qualified.

Dev15 adds [schematic and layout collaboration](SCHEMATIC_COLLABORATION.md),
protocol/database version 2, atomic hierarchy edits, electrical conflict detection,
schematic presence and checkpoint comparisons. Windows/Linux CI includes a new
two-editor desktop acceptance run and installed schematic editing/review probes.

Dev14 implements the six [engineering workflow areas](PROFESSIONAL_WORKFLOWS.md):
precise editing, document/recovery services, parameterized physical variants,
analog qualification, verification test plans, and revision-based team review.
The Windows/Linux workflows include actual simulation, new desktop acceptance
scenarios, failed-storage recovery and installed application checks. The physical
gate adds 45 analog reference and deliberate-fault cases to the pinned inverter.
Consult the exact commit’s Actions results before preparing release artifacts;
this source update does not publish a release or claim commercial/foundry signoff.

## Historical release evidence

The current source adds release payload verification, native hierarchy/bus
qualification and a pinned physical gate. A build is a release candidate until
its exact commit and downloadable files pass the workflows and are recorded in
the attached validation manifests. No published release is implied by this file.

## Release-gate baseline before the dev12 feature update

The exported Xschem hierarchy now resolves child schematics and preserves literal
quotes in scalar-bus simulation commands. [Interoperability run 34527794472](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/34527794472)
and [physical run 34527794460](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/34527794460)
passed. [Desktop run 34524685553](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/34524685553)
previously passed both packaged desktop targets for the release-payload changes.
These runs establish the release-gate baseline, not qualification of later dev12
feature commits. Consult the dev12 PR and draft release for their exact checks.

Dev12 adds [capacity, hierarchy ECO and concurrent editing](LAYOUT_SCALE_AND_COLLABORATION.md).
Local checks include 502 full-suite tests (two external-tool skips), seven focused
capacity/ECO tests including the subsequently added GDS/OASIS and route-retarget
cases, and three desktop scenarios with two editor windows. The million-instance
synthetic overview took approximately 0.72 seconds in the local offscreen test.
Consumer machines and network-filesystem semantics are not covered by that run.

## Confirmed hosted baseline: dev10

On September 10, 2026, [desktop run 34515234695](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/34515234695)
and [interoperability run 34515234864](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/34515234864)
completed successfully for PR #3, whose head was
`3bea7edc5b6d3760a72d9ff05c46a3f0ef75961d`, merged into `main` at `993adc3`.

| Executed gate | Result |
|---|---|
| Ubuntu 24.04 core suite | 484 tests; 1 skipped (Magic runs in the separate interoperability job) |
| Windows Server 2022 core suite | 484 tests; 3 skipped (Xschem, Magic, POSIX process-group check) |
| Linux desktop and frozen application | Passed |
| Windows installer and installed application | Passed, including 100/150/200% scale, shortcut, file association and uninstall |
| Independent GF180 six-case comparison | Passed on Linux |
| External interoperability suite | 43 tests passed, including real Xschem and Magic |

These are hosted results, superseding the earlier blanket statement that Windows
installer execution was pending. The [original dev10 local record](validation/0.22.0.dev10.json)
remains unchanged: its `not_executed` entries describe that earlier local run.
The separately assembled embedded-Python portable ZIP was a different artifact
and is not qualified by the CI installer's success.

## Remaining release acceptance

The dev12 workflows qualify their own outputs. Consult the specific PR or draft
release records for completion; the dev10 results cannot substitute for them.
Clean Windows 10/11 consumer-machine tests, native Linux display review, upgrades,
accessibility and signing still need their own evidence. macOS is not qualified.
See [release notes](RELEASE_0.22.md), [downloads](DOWNLOADS.md), and
[reproducible qualification](QUALIFICATION_0.22.md).
