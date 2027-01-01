# Native Windows and Ubuntu acceptance

Use the exact candidate installer/portable archive whose source commit passed
the current seven gates: desktop, interoperability, physical, digital, VGA,
statistical campaigns and reference compatibility. [Release status](RELEASE_STATUS.md)
identifies dated draft checkpoints; the [dev25 handoff](DEV25_ACCEPTANCE_HANDOFF.md)
preserves an older package's digests. Use the selected candidate's own hashes.
Launch without a preinstalled
Python or EDA toolchain. Keep the complete application directory together.

From the extracted/installed application directory, run
`.\ICDesignStudio.exe --desktop-acceptance acceptance-0.24.0` in PowerShell, or
`./ICDesignStudio --desktop-acceptance acceptance-0.24.0` on Ubuntu. Use a fresh
output directory for each OS/build/display configuration. Select the downloaded
installer or archive in the acceptance window so its SHA-256 is retained.

For an observed beta session, select the package, choose a task and start the
optional timer before the first attempt. Stop it at success or the first
blocker. Each attempt keeps the package digest and elapsed seconds. Record
assistance, interruption, data loss and recovery in Notes. Save the report
after each task. The timer never fills in the result. Capture the two window
screenshots only with consent. The checkbox resets after each save.
The automated probes also record images and may capture a screen on failure.
Use a clean desktop and obtain permission before starting the probes. Keep all
private data local and share a redacted reproduction separately.

**Record everything in one sitting.** The form opens blank each time. Starting it
again in the same directory replaces the saved report. Do tasks that restart the
app in a normal Studio window, keep notes and enter all results at the end. The
[0.24.0 handoff](ACCEPTANCE_0.24.0.md) gives the order and the SKY130A files
needed for the analog and physical tasks.

The automated part exercises the actual Qt platform. Then use the open app to
observe the following tasks. Record OS edition/build, display setup and failures
in the notes. Screenshots and a saved project make failures reproducible.

| Observation | Required behavior |
|---|---|
| Fresh install and paths with spaces | Launch and run the bundled example without preinstalled Python/EDA tools. |
| Publisher | Check the package hash. Windows requires a note describing the publisher or the unsigned-preview decision. |
| First design workflow | Find components, place a circuit, get a waveform, save, close and reopen. |
| 100%, 150%, 200% scaling | Controls, labels, focus indicators and symbol previews remain usable. Restart between OS scale configurations where required. |
| Mixed display scaling | Move the main and floating windows between differently scaled monitors; resize all edges and four corners. |
| Monitor removal and restoration | Save an arrangement on the second monitor, disconnect it, restart, and reach each title bar and resize handle. Reconnect and repeat. |
| Offline VGA Playground | With external network access unavailable, render all eight presets; check real audio output, keyboard/Gamepad controls, pause/resume, reload and save/reopen. |
| Interrupted work | Cancel a long simulation, run another, restart after interruption, and inspect the last durable design and unsent review draft. |
| Upgrade and accessibility | Upgrade from the prior candidate, preserve projects/settings, and use keyboard navigation and a screen reader on principal controls. |

Run the [five Studio Complete journeys](STUDIO_COMPLETE_RC.md#five-acceptance-tasks) on both platforms. Select the reconstructed Windows Setup EXE or Linux tar archive. Test the portable archive in its own session. Record any signing or installation warning. Click **Save acceptance evidence**. The JSON distinguishes the automatic result
from each operator observation. Overall success requires an identified package,
a frozen build with an exact clean source commit, passing automatic checks and
all observations marked passed. `Not run`, `Blocked`, source-only execution and
missing package identity cannot become a passing package acceptance result.

Select **Consumer Windows** or **Consumer Ubuntu** and record the machine,
OS edition/build, monitors and scale factors. The current form assigns stable
identities to every required observation. Hosted runners, omitted or duplicate
observations, unknown commits and source checkouts cannot satisfy this gate.
After both physical-machine sessions, check the observations against the release
commit and independently hash the actual packages:

```sh
python scripts/check_consumer_acceptance.py --commit FULL_SOURCE_COMMIT \
  --windows windows/desktop-acceptance.json --windows-package ICDesignStudio-Setup.exe \
  --ubuntu ubuntu/desktop-acceptance.json --ubuntu-package ICDesignStudio-linux.tar.gz
```

Exit code zero requires both platforms to pass for these exact bytes. This
check does not create missing human observations or change the separate signing
and physical-network acceptance requirements.

Automated hosted runs cannot supply physical Windows/Ubuntu or mixed-monitor
observations. The corresponding [Windows](https://github.com/jonahsaunders/IC-Design-Studio/issues/8)
and [Ubuntu](https://github.com/jonahsaunders/IC-Design-Studio/issues/9) acceptance
issues are historical references. Only matching observations qualify a candidate. A hosted Windows Server
probe and Linux offscreen/Xvfb execution remain distinct evidence.
