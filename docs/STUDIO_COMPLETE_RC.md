# Studio Complete release candidate

The goal is a reproducible desktop release on Windows x64 and native Ubuntu 24.04. Keep one edition. Freeze new features during qualification. Preserve every engine, example, license, source archive and verification record.

## Stabilization sequence

| Stage | Exit condition |
| --- | --- |
| 1 · Package | Select a clean commit, pass the focused checks, validate version, notes, installer and complete resource inventory. |
| 2 · Install and upgrade | Launch on clean accounts, test WSL setup and restart, repair setup, preserve personal projects and settings through a 0.23.1 upgrade. |
| 3 · Workflows | Run the five tasks below on both systems, retain failures, and add a regression for each fix. |
| 4 · Candidate | Prepare the reviewed main commit, complete all seven hosted gates, verify draft digests and keep the run receipt. |
| 5 · Beta | Invite students and analog and digital designers after receiving permission to share the draft. Record where each person needs help. |
| 6 · Publication | Match native reports to the exact candidate, review signing and open issues, promote the verified draft and independently check the public downloads. |

Treat the stages as an order of work. A failed gate stays open. Rebuilds, code changes and signing changes require fresh observations for the changed bytes.

## Five acceptance tasks

1. **First waveform.** Start a timer at launch. Choose Run my first waveform with external networking off. Aim for a visible trace within two minutes. Record elapsed time, inspect vout at 12 µs, change R1 to 20k, run again, compare history, undo, save and reopen. The expected results are in [Getting started](GETTING_STARTED.md).
2. **Analog.** Follow [Compare M1 and M2](ENGINEERING_WORKSPACE.md#compare-m1-and-m2). Run the extracted 108-point reference plan with matching physical inputs. Reopen it, reproduce the stored results and verify that a later edit invalidates the decision. Preserve failures and the separate schematic status.
3. **Digital.** Run the UART regression and implement the SKY130 HD block. Inspect setup, hold and layout. Use the [handoff guide](TINY_TAPEOUT_HANDOFF.md) to compare the package with its recorded source. Test that incomplete evidence blocks a verified handoff. Perform live dispatch only in an authorized project.
4. **Physical.** Save a copy of the pinned inverter. Run the baseline checks. Introduce a spacing violation on one layer, locate it from the report, undo and rerun with the same deck. Keep before, failing and repaired results. Recheck the retained GF180 case separately.
5. **Learn.** Complete a Student Hub lesson, restart and confirm that the saved circuit and progress survive. Test missing prerequisites and recovery.

A crash, lost edit, incorrect connectivity, misleading pass or inaccessible primary action stops promotion. Keep advanced limitations visible in [the capability table](CAPABILITIES.md). Do not broaden a process claim without new evidence.

## Operator record

Use [native acceptance](NATIVE_DESKTOP_ACCEPTANCE.md) to store an exact package hash and observations. Include the machine, system version, scales, monitor transitions, offline VGA, accessibility, recovery, upgrade and installer publisher behavior. Check the portable archive separately. Test physical collaboration on two clients before advertising that scope. Keep private reports and designs out of public issue attachments.

## Beta brief

Give each tester the installation guide and one task. Observe the first attempt without coaching. Capture elapsed time, the first confusing step, any error text and whether they could recover. Ask which result they would trust and why. Record explicit consent before retaining screenshots. For a public [bug report](https://github.com/jonahsaunders/IC-Design-Studio/issues/new?template=bug_report.yml), use a shareable example and redact user paths and credentials.

## After promotion

Confirm the canonical tag and commit, asset inventory and digests. Fetch the public packages through the download dialog and directly, reassemble any parts, verify SHA-256 and reopen the RC project. Update the download guide and release status with the actual filenames, run, platform records and signing decision. A packaging regression warrants a new patch version. Preserve the previous working release and its original evidence.
