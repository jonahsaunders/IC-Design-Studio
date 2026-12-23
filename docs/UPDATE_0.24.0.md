# IC Design Studio 0.24.0 · Studio Complete

**Engineering preview for Windows x64 and Linux x86_64.** One edition includes the schematic editor, waveform viewer, layout tools, Student Hub, analog and digital engines, VGA resources and openEMS. The installer and portable archive provide the same tools. Windows Setup embeds corresponding source. Portable users can download it separately.

[Download guide](DOWNLOADS.md) · [First waveform](GETTING_STARTED.md) · [Supported workflows](CAPABILITIES.md)

## Try the new workflow

- Choose **File → Start here / example gallery → Run my first waveform**. No PDK, WSL or network is needed for this built-in example. At 12 µs, compare the output before and after changing R1 from 10 kΩ to 20 kΩ. Expect about 1.14 V and 0.72 V.
- Open [Project overview](PROJECT_OVERVIEW.md) to pin a baseline, compare linked plots, apply a reversible edit and inspect which test plans require a rerun.
- In [Engineering workspace](ENGINEERING_WORKSPACE.md), compare an amplifier pair, inspect a saved extraction and restore a split view. Physical runs require matching process assets and tools.
- [Review a SKY130A UART](TINY_TAPEOUT_HANDOFF.md) from the desktop, inspect timing and power and compare the design with a saved handoff. Archived prechecks cover the reference design. Submission and external approval remain separate.

- After a SKY130A verification, open a width, spacing or open-net finding in the assistant and [preview a checked repair](AI_ASSISTANT.md). Run verification again to confirm it. Other rules stay for manual editing.
- [Find a net inside a repeated block](NATIVE_VECTORS.md#find-a-net-inside-a-block) by typing a path such as `X1/sense` in Cross-probe hierarchy.
- Inspect both ends of an extracted capacitor and choose which instance of a shared block you mean.

## Repairs in this candidate

- **Rerun lumped post-layout estimates made in the desktop.** The added capacitors were left unconnected when the schematic had drawn wires, so results matched the schematic. Distributed RC and Magic extraction were not affected.
- The flip-flop clock-to-Q lesson has new targets, 200 ps rise and 138 ps fall. Its earlier limits were set before wiring capacitance reached the simulation, and the worked solution no longer met them.
- Long waveforms keep every narrow pulse, zooming restores all samples and axis labels stay distinct.
- Failed ngspice runs start with the cause, such as a missing model, include file or parameter. The full log remains below it.
- Edits to large layouts take about half the time. In a source test, one edit to the 5,500-shape Banba reference went from 273 to 130 ms.
- Save As keeps names such as `amp v1.2` and asks before replacing another file. Saving keeps file permissions and follows links on Linux.
- Wide selections can become a cell, and flattened instances keep their internal net names.
- Escape closes Design workflow while its first check is still running.
- Verification findings are no longer left out when a cell, row or scale cannot be read. Magic limits appear in nanometres, and Studio does not pick one shape when several match.
- Checks report off-grid holes and nets named `gnd` that are separate from net 0. Verilog export connects every bus bit.

## Installation and upgrades

Back up valuable projects before upgrading. Keep the entire application folder together. Install to the existing Windows location or extract a portable copy to a fresh directory. Preserve your projects and settings. On Windows the included implementation tools use a private WSL 2 distribution. Linux targets Ubuntu 24.04. Leave space for the full archive plus extraction, runtime files and results.

The app checks the downloaded parts and reconstructed file. Manual downloads have an ordered manifest, a reassembly helper and SHA-256 checksums when a package spans multiple files. Verify the final file before installing. Check the Windows publisher and signature on the exact download.

## Scope

See [release status](RELEASE_STATUS.md) for the published builds and candidate evidence. The source examples and the tool bundles have different prerequisites. Local mixed-signal lessons can require native Icarus utilities. macOS remains a source experiment. Process coverage is limited to the recorded devices, tools and decks. Chip-level signoff, general RF accuracy, live submission, physical LAN/VPN behavior and silicon correlation require additional evidence.

[Report a reproducible issue](https://github.com/jonahsaunders/IC-Design-Studio/issues/new?template=bug_report.yml) with the About commit, package, OS and display scale. Remove private designs, credentials and personal paths from attachments.
