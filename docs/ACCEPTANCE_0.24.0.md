# 0.24.0 acceptance handoff

**Candidate, not published.** The draft passed all seven hosted gates. It still
needs a signing decision and observations from a real Windows PC and a real
Ubuntu desktop. This page applies only to the files below.

| Identity | Value |
|---|---|
| Source commit | `34b27e73ad8c66250a4bd4dbf89310101e504abb` on `main` |
| Release run | [51813786057](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/51813786057), completed 2026-12-25, attempt 1 |
| Draft | `main-v0.24.0-34b27e73ad8c66250a4bd4dbf89310101e504abb-51813786057-1`, 27 files |
| Receipt | `complete-receipt-1`, **expires 2027-03-25**. Publishing needs it. |

| Package (prefix `IC-Design-Studio-0.24.0-`) | SHA-256 |
|---|---|
| `Windows-x64-Setup.exe` | `de2bd11319817784ed6ec25cb49e9aee9398586d5ec62f0d00e2e56f853ac54a` |
| `Windows-x64-Portable.zip` | `447623751f8c7848862451fe0b86a1a047b6db4cafbfdd6517fd5a64147535b3` |
| `Linux-x86_64.tar.gz`, after joining 3 parts | `281468ba6e31a281c504590029af5e5074a3f88dc650dfc8520dd931733229f8` |

On 2027-01-01 these three packages were downloaded from the draft and hashed
again. All matched. The Linux archive was joined with the published helper.
The packages were not launched in that check.

## 1. Decide on signing first

The Windows Setup and application in this draft are **unsigned**. 0.23.1 was
also unsigned. Signing changes the files, so it needs a new release run and new
observations. Decide before anyone starts testing.

| Choice | What follows |
|---|---|
| Unsigned engineering preview | Keep this draft. Write the decision in the Windows report under **Publisher**. |
| Signed | Set up the certificate as described in [Releasing](RELEASING.md#public-release-preparation), run **Prepare desktop release** again and replace this page. |

## 2. Before testing

> **Fill in the acceptance form last, in one sitting.** It opens blank every
> time. Starting it again in the same folder replaces the saved report, and a
> report passes only with all 14 results. Several tasks ask you to restart the
> app, so test in the normal app, keep notes, then copy them into the form.

- **Windows:** a physical Windows 10 or 11 x64 PC. Allow one restart if Windows
  asks to enable WSL 2.
- **Ubuntu:** a physical x86_64 PC running Ubuntu 24.04 with its normal desktop.
  WSL, virtual machines and hosted runners do not count.
- A second monitor at a different scale, working speakers and a screen reader
  (Narrator or Orca).
- An account or PC with no Python or chip-design tools for the clean install.
  Use a separate account with 0.23.1 installed for the upgrade.
- **SKY130A physical files for tasks 5 and 7.** The app includes the SKY130A
  simulation models but not the Magic and Netgen files. Prepare them once on
  any computer with Python 3.12 and a checkout of the candidate commit, then
  copy the last folder to each test PC:

```sh
python -m pip install -r requirements-build.txt
python scripts/fetch_sky130_reference.py --physical-only --output build/qualification-pdk
python scripts/prepare_sky130_qualification.py --input build/qualification-pdk/sky130A --output build/physical-adapter/sky130A
```

The second script should report `manifest_sha256`
`531c0a4263b839b693d171ad223d01f1484130113f0fcb9010bf99b4c2da9417`, the set
used by the release run. In Studio open **File → Project Hub… → PDKs → Add PDK…
→ Add folder…**, select the folder, then choose **Check and register**.

### Get the files

Sign in to GitHub and open the draft under
[Releases](https://github.com/jonahsaunders/IC-Design-Studio/releases). Only
people with write access can see it. Download with a browser so Windows shows
the warning a user would see.

```powershell
Get-FileHash .\IC-Design-Studio-0.24.0-Windows-x64-Setup.exe -Algorithm SHA256
```

On Ubuntu download the three `Linux-x86_64.tar.gz.part…` files, the matching
`.parts.json` and `reassemble_evidence.py` into one folder:

```sh
python3 reassemble_evidence.py reassemble IC-Design-Studio-0.24.0-Linux-x86_64.tar.gz.parts.json --output restored
sha256sum restored/IC-Design-Studio-0.24.0-Linux-x86_64.tar.gz
mkdir -p "$HOME/Studio 0.24 test"
tar -xzf restored/IC-Design-Studio-0.24.0-Linux-x86_64.tar.gz -C "$HOME/Studio 0.24 test"
```

## 3. The 14 tasks

Do all of them on **both** systems. Record Passed only for what you saw work.
Write down the first error and keep going. A crash, lost edit, wrong
connectivity, false pass or unreachable main action stops the release.

| # | Form name | Do this | Passes when |
|---|---|---|---|
| 1 | Install | Install on the clean account. Use a folder with spaces. Open **Help → About and release status**. | It launches and About shows `34b27e73…`. |
| 2 | Publisher | Compare the package hash. On Windows copy the exact warning text. | The hash matches. Windows notes include the warning and the signing decision. |
| 3 | First design | Place components, run, save, close and reopen. | The circuit and its waveform return. |
| 4 | Waveform compare | Go offline. Choose **File → Start here / example gallery → Run my first waveform**. Read `vout` at 12 µs, set R1 to `20k` and run again. Save and reopen. | About 1.14 V, then 0.72 V. Both runs stay in the history. |
| 5 | Analog | Follow [Compare M1 and M2](ENGINEERING_WORKSPACE.md#compare-m1-and-m2) and run the full extracted plan. Reopen it, then edit the circuit. The plan has 108 conditions and can take hours. | Results reopen unchanged and the later edit invalidates the old pass. |
| 6 | Digital | Run the UART example, implement it on SKY130 HD and inspect layout, setup and hold. Try a handoff with evidence missing. | The flow completes and the incomplete handoff is blocked. |
| 7 | Physical | Copy the inverter, run the baseline, add a spacing error, find it from the report, undo and run again. | The error is found in the right place and clears. |
| 8 | Student | Finish a Student Hub lesson, quit and relaunch. | Progress and the circuit are still there. |
| 9 | Scaling | Check 100%, 150% and 200% with the keyboard only. | Text, focus and controls stay usable. |
| 10 | Mixed monitors | Drag main and floating windows between monitors. Resize every edge and corner. | Windows stay sharp, usable and correctly sized. |
| 11 | Monitor recovery | Save a layout on monitor 2, unplug it and restart. Reconnect and repeat. | Every title bar can be reached. |
| 12 | Interruption | Cancel a long simulation, run another, then end the app during work and reopen it. | The second run finishes and the last saved design returns. |
| 13 | Upgrade accessibility | In 0.23.1 save a project and change a setting. Install 0.24.0 over it on Windows, or extract it to a new folder on Ubuntu. Use the screen reader on the main controls. | Projects and settings remain and controls are announced. |
| 14 | Offline VGA | Go offline. Open all eight presets. Check sound, keyboard and Gamepad controls, pause, reload, save and reopen. | All eight work and sound is audible. |

Run the portable ZIP separately and note any problem. The Windows report must
identify the Setup file.

## 4. Record the results

Use a new folder each time. On Windows:

```powershell
& "$env:LOCALAPPDATA\Programs\ICDesignStudio\ICDesignStudio.exe" --desktop-acceptance "$HOME\Documents\acceptance-0.24.0-windows"
```

Use the installed path instead if you chose another one. On Ubuntu:

```sh
"$HOME/Studio 0.24 test/ICDesignStudio/ICDesignStudio" --desktop-acceptance "$HOME/acceptance-0.24.0-ubuntu"
```

1. Wait for the automatic checks. The form then opens.
2. Choose **Identify the downloaded installer or archive…** and select the Setup
   EXE, or the joined `.tar.gz` on Ubuntu.
3. Choose **Consumer Windows** or **Consumer Ubuntu**. Enter the OS build, PC,
   monitors and scales.
4. Enter all 14 results with notes. Select **Save acceptance evidence**.
5. Check that the message says `Overall status: passed`. Otherwise it shows the
   first thing missing. Copy the folder somewhere safe before opening the form
   again.

## 5. Publish

Run this on a computer with Python 3.12 and GitHub CLI signed in as a
maintainer. **It publishes 0.24.0.** It first checks both reports, the receipt
and every uploaded file, and stops if anything differs.

```sh
git checkout --detach 34b27e73ad8c66250a4bd4dbf89310101e504abb
python scripts/studio_complete.py promote --repository jonahsaunders/IC-Design-Studio --run 51813786057 --commit 34b27e73ad8c66250a4bd4dbf89310101e504abb --windows WINDOWS_FOLDER/desktop-acceptance.json --ubuntu UBUNTU_FOLDER/desktop-acceptance.json
```

Then follow [After promotion](STUDIO_COMPLETE_RC.md#after-promotion). If a task
fails and the app needs a change, fix it, run **Prepare desktop release** on the
new commit and start again with the new files.
