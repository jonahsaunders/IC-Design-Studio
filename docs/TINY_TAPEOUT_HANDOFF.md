# Tiny Tapeout SKY 26e source handoff

Open **Digital → New UART regression example**, then choose
**Digital → Export Tiny Tapeout Source…**. Check the title, author,
description, and `tt_um_` top module before choosing where to save the ZIP.
The dialog uses the selected RTL cell and includes any unapplied source
edits in that cell. Set your own top module name before publishing the project.

The new desktop and CLI UART examples size the timer from `DIVISOR`.
The default divide-by-four counter uses two bits. The original 32-bit
fixture remains available for the locked multi-platform regressions. Export
always preserves the selected project's RTL, including older timers.

The export targets the Studio `uart_tx` RTL contract on SKY130A using the HD
standard-cell library, a single 1 × 1 tile, and a 10 ns clock target. Use the
example’s one clock and 1 ns input/output constraint file. The exporter
preserves that SDC for inspection and sets LibreLane’s I/O delay budget to
10 percent of the clock period. The generated wrapper changes the pin names
and adapts the active-low shuttle reset to the UART’s synchronous reset.

| Shuttle signal | UART function |
| --- | --- |
| `clk` | 100 MHz design target |
| `rst_n` | Assert low across a rising clock edge to reset |
| `ena` | Enable the UART. A low level resets it on the next rising edge. |
| `ui_in[7:0]` | Parallel byte |
| `uio_in[0]` | Pulse high for one clock to send when idle |
| `uo_out[0]` | Serial TX |
| `uo_out[1]` | Busy |
| Other outputs | Tied low. Bidirectional pins stay in input mode. |

The desktop dialog follows Apple’s guidance on keyboard access and feedback
with named fields, focus on the author field, inline messages for recoverable
errors, and a completion message that names the next verification step.
[Apple accessibility](https://developer.apple.com/design/human-interface-guidelines/accessibility) ·
[Apple feedback](https://developer.apple.com/design/human-interface-guidelines/feedback)

## Export and check from the command line

```text
python -m icstudio --cli digital tapeout examples/digital-uart.icproj --author "Your Name" --output "UART source.zip"
python -m icstudio --cli digital verify-tapeout "UART source.zip"
```

Use `--title`, `--description`, and `--top-module` to set the public
metadata, and `--cell` for a specific RTL cell. The ZIP includes the source,
pinout, configuration, UART test, and a GitHub Actions workflow. The manifest
records the input configuration hash, target profile, downstream status at
export, and SHA-256 checksums of the packaged files. The verification command
checks the file inventory and checksums against that manifest.

Extract the ZIP to an empty directory and run `make -C test` with Icarus
Verilog. The test exercises reset, enable, the unused outputs, and the
start, data, and stop bits for three UART frames. It retains a waveform and
a test report for inspection.

## Produce and review the physical artifacts

Put the extracted files at the root of your Tiny Tapeout project repository,
including `.github/workflows/gds.yaml`. Preserve the source’s license and
authorship. In GitHub Actions, run **Tiny Tapeout SKY 26e**. It hardens the
design, then uses the resulting submission artifact for stream precheck and
gate-level simulation. Review the reports, including timing at the 10 ns
target, before submitting through Tiny Tapeout.
[Tiny Tapeout submission requirements](https://tinytapeout.com/specs/) ·
[Local hardening guide](https://tinytapeout.com/guides/local-hardening/)

| Input | Pinned reference |
| --- | --- |
| Shuttle definition | [SKY 26e at `9ae0815`](https://github.com/TinyTapeout/tinytapeout-sky-26e/tree/9ae0815308c185f9c32799e5235346c230c95748) |
| Support tools, tile template, and configuration generator | [`9d13ff3`](https://github.com/TinyTapeout/tt-support-tools/tree/9d13ff3e3e6202090740110438c6a10c1d62ca0f) |
| Project hardening, precheck, and gate-level actions | [`395eedb`](https://github.com/TinyTapeout/tt-gds-action/tree/395eedb3eeec3c2f4961c3b04ff2cf87f5525636) |
| Project hardening | [LibreLane 3.0.14 with SKY130 revision `8afc834`](https://github.com/librelane/librelane/blob/3.0.14/librelane/pdk_hashes.yaml) |
| Stream precheck | [SKY130 revision `0536d02`](https://github.com/TinyTapeout/tt-gds-action/blob/395eedb3eeec3c2f4961c3b04ff2cf87f5525636/precheck/action.yml) |

The [qualification log](QUALIFICATION_PROGRESS.md) records the checks run on
Studio’s UART fixture. Physical hardening, timing closure, gate-level
simulation, stream precheck, and shuttle acceptance require their own
evidence for the exact submission.

## Review downloaded results in Studio

Keep the original source ZIP. The generated workflow runs the RTL pin test,
hardens the tile and tests the actual mapped netlist with supply nets. The
collection job packages source identity, raw physical outputs, job conclusions
and JUnit results in `studio-uart-review`. An unsuccessful hardening job can
leave only the upstream build log.

Extract the artifact into its own folder. With the same digital cell open,
choose **Digital → Review Tiny Tapeout results…** and select the source ZIP
and the extracted folder. The comparison includes unapplied edits in the
active RTL editor. The headless equivalent writes a JSON review and returns
a nonzero exit status for a blocked review.

```sh
python -m icstudio --cli digital review-tapeout examples/digital-uart.icproj "UART source.zip" studio-uart-review --output review.json
```

Review the linked Actions run, repository, commit and attempt. The manifest
and file hashes detect changes. They cannot authenticate an untrusted
artifact. Studio checks that the current export matches the hardened source
and that the pinned PDK, mapped top, LEF and three SPEF files agree. KLayout
reads the 161 × 111.52 µm GDS, checks hierarchy and looks for 45 required
labels. The review requires passing UART and official precheck XML, setup
and hold at each of three process and three RC corners, and clean reported
slew, capacitance and fanout at every corner. It also checks antenna, power
grid, routing, DRC and LVS counts. A new export can change the workflow or
design, so rebuild the evidence if Studio reports a stale package.

**Reviewed** means the listed local checks passed for that exact artifact.
The review performs no submission. Shuttle acceptance remains a separate
decision. The repository workflow **Experimental UART SKY 26e** exercises
the same build from `examples/digital-uart.icproj` and retains the source
ZIP, evidence and review independently.

## Run and inspect a build from Studio

1. Export a fresh source ZIP. Commit its extracted contents to the root of
   your own project repository. The workflow must be available for manual
   dispatch in Actions. Sign in to GitHub CLI with access to the project.
2. Choose **Digital → Run Tiny Tapeout hardening…**, select that ZIP, enter
   the repository and branch, and choose a parent folder for downloaded
   evidence. Check the confirmation carefully. Dispatch uses Actions
   minutes. Studio does not publish project files or submit to the shuttle.
3. Studio checks the current design, remote manifest, workflow, metadata,
   RTL, test files and constraints at the selected head. It refuses changed
   inputs. Closing ends local polling. A dispatched run continues on GitHub.
   If several matching runs appear, review the intended artifact manually.
4. Inspect **Summary** for the first blocker. Choose **Setup** or **Hold**
   to locate the lowest reported slack. **Corners** shows the stage delays,
   cumulative arrival and estimated power for the selected condition.
   **Stream** maps instance bounds and pin labels. Selecting a pin zooms
   to its position. **Checks** lists the tests that passed. **Details**
   preserves the full report and any errors.
5. **Create handoff ZIP…** rechecks the design and evidence. Choose a new
   filename outside the downloaded folder. The archive contains the source
   ZIP, the evidence, the local review and a checksum inventory. A changed
   input or missing check blocks export. The external decision stays pending.

To see where a timing stage sits, open **Corners**, select a corner and
activate a stage. **Location** says what is known about each one:

- **Exact pin** is a labelled pin of the top layout.
- **Exact cell** is one proven cell. It needs a placement map.
- **3 possible** counts every placed cell of the same type.
- **Not found** means the layout has no matching cell or pin.

To get exact cells, download `GDS_logs` from the same Actions run and extract
it. Choose **Load placements…** and select
`runs/wokwi/final/def/<top>.def`. Studio uses it only if the final layout,
netlist and commit record beside it are identical to the reviewed files and
every cell appears at its routed position. **Save placement map…** keeps the
result for later. The map only helps you look. It never changes a check,
the review status or the handoff ZIP.

New builds retain max-delay, min-delay and power reports for each of the
nine RC and process combinations. The reader compares the reported path
slacks to the corresponding metrics. A verified earlier workflow can still
be read without fabricating path data. Inspect the
[recorded UART paths](validation/sky26e-uart-paths-2026-12-11.json)
from [run 48894306733](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/48894306733).
The power values are estimates from OpenSTA for this run. They cannot
establish measured silicon power or power-grid integrity.
