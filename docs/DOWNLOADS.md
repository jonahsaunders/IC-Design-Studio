# Get Studio Complete

Choose one download for your system. The Windows installer, Windows portable ZIP and Linux archive include the same tools. Setup installs a local copy of the engine runtime. Keep the full application directory together.

**0.24.0 is the latest release.** The [release notes](UPDATE_0.24.0.md) and [capability table](CAPABILITIES.md) describe it. [Release status](RELEASE_STATUS.md) lists what was checked. See [upgrading](#upgrade-and-recover) before replacing an older installation.

Studio Complete 0.24.1 is a candidate and is not published yet.

## Choose your download

> **Before you install 0.24.0**
>
> - The Windows files are **not signed**. Windows may warn about an unknown
>   publisher. [Verify the download](#verify-a-download) first.
> - This build passed the automated release checks but was **not tested by hand
>   on ordinary PCs**. Back up your projects before upgrading.

> **Known issue in 0.23.1 and 0.24.0 · IHP layout verification.** **Verify IHP
> layout with public geometry decks** can reject a correct layout. It happens when
> the schematic file writes standard transistors in the `M` form, or when the
> circuit has both standard transistors and named `ptap1` or `ntap1` taps. The
> faults cannot make a wrong layout pass. Both are repaired in the
> [0.24.1 candidate](UPDATE_0.24.1.md#fixed).

**Using 0.23.1?** Upgrade and rerun any lumped post-layout estimate. On a
schematic with drawn wires, 0.23.1 left the added parasitic capacitors
unconnected, so its result matched the schematic. Distributed RC and Magic
extraction were not affected.

[Release v0.24.0](https://github.com/jonahsaunders/IC-Design-Studio/releases/tag/v0.24.0) was
published on **2027-01-01** from commit `34b27e73ad8c66250a4bd4dbf89310101e504abb`. Earlier packages
remain on the [releases page](https://github.com/jonahsaunders/IC-Design-Studio/releases).

For a successful [desktop build](https://github.com/jonahsaunders/IC-Design-Studio/actions/workflows/build-desktop.yml?query=branch%3Amain),
open its **release-Windows** or **release-Linux** artifact and extract it to find
the package and matching validation record with asset hashes. The completed
release supplies the final checksum file. Actions artifacts require
GitHub sign-in and may expire. If an artifact is unavailable, use a retained
matching draft asset or prepare a new build; do not substitute another commit.

| 0.24.0 asset | What to do |
|---|---|
| [Windows x64 installer](https://github.com/jonahsaunders/IC-Design-Studio/releases/download/v0.24.0/IC-Design-Studio-0.24.0-Windows-x64-Setup.exe) | Run the installer, then launch Studio |
| [Windows x64 portable ZIP](https://github.com/jonahsaunders/IC-Design-Studio/releases/download/v0.24.0/IC-Design-Studio-0.24.0-Windows-x64-Portable.zip) | Extract everything, then open `ICDesignStudio/ICDesignStudio.exe` |
| Linux x86_64 archive ([part 1](https://github.com/jonahsaunders/IC-Design-Studio/releases/download/v0.24.0/IC-Design-Studio-0.24.0-Linux-x86_64.tar.gz.part001), [part 2](https://github.com/jonahsaunders/IC-Design-Studio/releases/download/v0.24.0/IC-Design-Studio-0.24.0-Linux-x86_64.tar.gz.part002), [part 3](https://github.com/jonahsaunders/IC-Design-Studio/releases/download/v0.24.0/IC-Design-Studio-0.24.0-Linux-x86_64.tar.gz.part003)) | Download all three files, then [join and verify them](#assemble-the-linux-archive) |
| [Windows source](https://github.com/jonahsaunders/IC-Design-Studio/releases/download/v0.24.0/IC-Design-Studio-0.24.0-Source-Windows.zip) / [Linux source](https://github.com/jonahsaunders/IC-Design-Studio/releases/download/v0.24.0/IC-Design-Studio-0.24.0-Source-Linux.zip) | Developer source for the matching release |
| `Validation-*.json` / `*Evidence*.zip` | Build identity and evidence recorded for that asset |
| `*.parts.json` and numbered parts | Split files. [Reassemble and verify them](RELEASING.md#large-evidence-archives) |
| [SHA256SUMS-0.24.0.txt](https://github.com/jonahsaunders/IC-Design-Studio/releases/download/v0.24.0/SHA256SUMS-0.24.0.txt) | Checksums for the matching downloads |

Keep `_internal` and all its contents beside the executable. Copying a lone
executable, or choosing **Code → Download ZIP**, does not install the desktop
runtimes. Check **Help → About and release status** for the exact source commit.

## Assemble the Linux archive

Save all three parts in the same directory. From that directory, join the parts,
verify the assembled archive against the release checksum, and extract it:

```sh
cat IC-Design-Studio-0.24.0-Linux-x86_64.tar.gz.part001 \
  IC-Design-Studio-0.24.0-Linux-x86_64.tar.gz.part002 \
  IC-Design-Studio-0.24.0-Linux-x86_64.tar.gz.part003 \
  > IC-Design-Studio-0.24.0-Linux-x86_64.tar.gz &&
  printf '%s  %s\n' '281468ba6e31a281c504590029af5e5074a3f88dc650dfc8520dd931733229f8' \
    'IC-Design-Studio-0.24.0-Linux-x86_64.tar.gz' | sha256sum -c - &&
  tar -xzf IC-Design-Studio-0.24.0-Linux-x86_64.tar.gz
```

Open the extracted `ICDesignStudio` directory and run `./ICDesignStudio`.

## Multipart downloads for 0.24.0

A large installer, portable ZIP or Linux archive can span several downloads. Choose the format you need and download its numbered parts, matching `.parts.json` file and `reassemble_evidence.py` from the same release. With Python 3.11 or later run the following from that directory, replacing the placeholder with the exact manifest filename.

```sh
python reassemble_evidence.py reassemble PACKAGE.parts.json --output restored
```

The helper checks the byte counts, order and SHA-256 for every part and the complete package. It leaves existing files untouched. The 0.24.0 desktop downloader performs these checks automatically for its own published version. Leave room for the parts, the reconstructed file and the installed application. The included tools setup shows runtime file size and free space on its destination drive when available. WSL and filesystem overhead need extra room.

## Upgrade and recover

Save and back up projects first. Close Studio and rerun Setup in the same location, or extract a portable copy into a fresh folder. Never mix two versions of `_internal`. Open a copy of an existing project, check engine paths and open the latest run. Retain the earlier installation and backups until you have verified your work. If setup was interrupted, open the tool setup details, check free space, then retry. Preserve logs if recovery fails.

## First launch

1. Open **File → Start here / example gallery**. In Studio Complete 0.24.0
   choose **Run my first waveform**. In 0.23.1 choose **Your first waveform →
   Open a copy** and press **F5**. The RC circuit uses the built-in solver.
2. For digital work, let **Included tools (recommended)** setup complete.
   In 0.24.0, **Get the desktop package** opens a download
   window with transferred bytes, percentage and estimated time left. Cancel
   keeps the previous destination file. The window checks and joins numbered
   parts automatically on both systems.
   First-run setup has its own progress bar. It counts setup steps, shows bytes
   during package checks and unpacking, and counts completed verification runs.
   Time estimates appear once enough work has completed. Windows manages its
   private Linux import and does not report a duration for that step.
3. Open **Digital → New digital counter example**, then press **F5**. If setup
   is still needed, Run opens it and continues after success. Editing the design
   during setup requires a fresh Run request.

On **Windows x64**, the managed digital/physical flow uses Studio's private
WSL 2 distribution. If requested, choose **Enable Windows Linux support**, accept
the Windows administrator prompt, restart Windows and reopen Studio. Windows
components may need internet access; the engine payload itself is included.
Existing WSL distributions are preserved.

On **Linux x64**, the private native runtime targets Ubuntu 24.04 with
**glibc 2.39+**. See [Linux setup](LINUX_SETUP.md). macOS has no qualified desktop
package; [source launch](../README.md#start-in-three-steps) remains experimental.

Native SPICE uses bundled ngspice. Process physical verification uses
**Tools → Physical tools setup…** plus matching locked physical PDK assets/decks.
The included analog simulation subsets are not complete foundry PDKs.

**Student Hub Digital lessons use the selected Included or Custom digital tools.**
Run lesson opens first-run setup when needed and resumes after successful setup.
SAR experiments, Mixed Signal lessons and the capstone require separate native
local `ngspice`, `iverilog` and `vvp` executables. Their setup panels check all
prerequisites and link to the [native installation guide](MIXED_SIGNAL_SAR.md#local-engine-setup);
they do not download native Icarus. See [lesson engines](STUDENT_HUB.md#engines-and-models).

## If setup needs attention

| What Studio reports | Next step |
|---|---|
| Source checkout has no included tools | Use a complete desktop or explicitly select Custom tools |
| Included archive or tools are missing | Reinstall or extract the entire portable archive |
| Windows Linux support is unavailable | Enable it, restart if requested, then retry |
| Setup did not complete | Expand details, correct the reported problem and retry; retain setup logs |
| Custom tool cannot be found | Select Included tools for the managed flow, or correct the custom path |
| A lesson/SAR engine is missing | Configure its separate native executable paths |

Saved custom paths do not disable included digital tools. Choose **Custom tools**
explicitly to use your installation; switching modes preserves those paths and
existing project platform selections. The [digital guide](DIGITAL_FLOW.md) covers
platform locks and headless setup.

The Windows app and installer in 0.24.0 are not signed, so Windows may show an
unknown publisher. Verify the package checksum before proceeding. See
[release follow-ups](RELEASE_FOLLOWUPS.md) for the consumer and
physical-network checks that remain open.

## Verify a download

Use the checksum file supplied with the exact build. On Linux, a complete set
can be checked with `sha256sum -c SHA256SUMS-0.24.0.txt`. On Windows:

```powershell
Get-FileHash .\IC-Design-Studio-0.24.0-Windows-x64-Setup.exe -Algorithm SHA256
```

Compare the result with the matching checksum entry. If you downloaded only a
subset, verify those specific entries; missing optional evidence files do not
mean the application bytes were checked.

## Archived dev25 download snapshot · 2026-09-30

As checked through authenticated GitHub metadata on **2026-09-30**, the two
latest completed draft preparations listed below were **unpublished drafts**,
with 23 assets each. A draft is visible to maintainers; its existence does not
establish a public download or consumer acceptance. This is a dated snapshot,
not the identity or acceptance record of 0.23.0.

| Candidate | Packaged source | Completed preparation |
|---|---|---|
| [Main draft](https://github.com/jonahsaunders/IC-Design-Studio/releases/tag/untagged-acb598aac62045d768f7) | `168976360c18a0c5fa038bf9e8b89e85c6d781a8` | [Run 36509225273](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/36509225273), successful |
| [Experimental draft](https://github.com/jonahsaunders/IC-Design-Studio/releases/tag/untagged-675c8eb70526765cc344) | `c33cee4dbbab1cdafb03f11a7aa1d11b08230c57` | [Run 36559252677](https://github.com/jonahsaunders/IC-Design-Studio/actions/runs/36559252677), successful |

Both use version **0.22.0.dev25**. Later experimental source, including the merged
README update at `34c4a9a7d94c8bcc234ef579186676c866053d9c`, is different.
Use the full commit, not the version alone, to identify a package. See
[release status](RELEASE_STATUS.md) for the dated evidence and remaining gates.
That metadata review did not independently download or re-hash package bytes.
