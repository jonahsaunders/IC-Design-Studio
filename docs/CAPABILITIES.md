# Studio Complete 0.24.0 · What you can try

**Engineering preview.** Windows Setup, Windows portable and Linux deliver one edition. Start with the RC circuit. Additional engines are already included for many workflows and need first-use setup. Physical checks also need the process files named by the project.

| Status | Meaning for this version |
| --- | --- |
| Verified | The exact published package has a linked passing record for this task. |
| Preview | There is a documented, bounded workflow. Candidate desktop checks are still required. |
| Experimental | The workflow is under evaluation. Review the limitations before relying on its output. |
| Planned | This milestone needs further implementation or external acceptance. |

## Pick a task

| Workflow | Status | Requirements and limits |
| --- | --- | --- |
| [Run, edit and compare an RC circuit](GETTING_STARTED.md) | Preview | Built-in solver, offline. R1 changes the output rise time. |
| [Student Hub](STUDENT_HUB.md) | Preview | Learn at your own pace. Advanced lessons show their engine requirements. |
| [Native analog analysis](ANALOG_WORKSPACE.md) | Preview | Bundled ngspice and supported models. Check the selected model and corner. |
| [SKY130A amplifier](ENGINEERING_WORKSPACE.md) | Preview | Four reference benches. Extraction needs the matching physical PDK and verification engines. |
| [RTL simulation and implementation](DIGITAL_FLOW.md) | Preview | Included tools, private WSL 2 on Windows. Check platform, libraries and corners before comparing designs. |
| [SKY130A HD UART source and review](TINY_TAPEOUT_HANDOFF.md) | Preview | One SKY 26e tile. A source export or a passing precheck cannot establish shuttle acceptance. |
| GF180MCU C and D | Experimental | Review [per-variant coverage](PDK_GUIDE.md) and the [Banba example](../examples/gf180-banba/README.md). Results from C cover only C. |
| IHP SG13G2 | Experimental | Check the [model and physical subsets](PDK_GUIDE.md), including the managed compiled models. |
| [Mixed signal](MIXED_SIGNAL_SAR.md), RF and [openEMS](OPENEMS.md) | Experimental | Bounded examples. Local SAR uses native ngspice, iverilog and vvp. |
| Remote collaboration and live submission | Experimental | Review trust, permissions and submitted files. Physical LAN/VPN and end-to-end remote acceptance are pending. |
| General foundry signoff | Planned | Requires design-specific downstream acceptance, including approved deck revisions and all applicable checks. |

## How to assess a result

Check the commit in **Help → About and release status**, the project revision and the engine, model and deck versions. A changed design needs fresh evidence. Missing, stale, skipped and blocked checks cannot establish a pass.

[Release status](RELEASE_STATUS.md) · [Qualification tracker](QUALIFICATION_PROGRESS.md) · [Process acceptance targets](PUBLIC_RELEASE_TARGETS.md)
