<p align="center">
  <img src="docs/images/banner.svg" alt="IC Design Studio — From first waveform to physical layout." width="100%">
</p>

<p align="center">
  <strong>Studio Complete · Open-source circuit design in one desktop application</strong><br>
  Draw a circuit, simulate it and follow a change from schematic to layout.<br>
  Explore analog and digital design with guided examples and Student Hub.
</p>

<p align="center">
  <a href="docs/RELEASE_STATUS.md"><img src="https://img.shields.io/badge/version-0.24.1-65d6bd?style=flat-square&amp;labelColor=182331" alt="Version 0.24.1"></a>
  <a href="docs/RELEASE_STATUS.md"><img src="https://img.shields.io/badge/status-engineering_preview-f0bc78?style=flat-square&amp;labelColor=182331" alt="Engineering preview"></a>
  <a href="https://github.com/jonahsaunders/IC-Design-Studio/actions/workflows/build-desktop.yml?query=branch%3Amain"><img src="https://github.com/jonahsaunders/IC-Design-Studio/actions/workflows/build-desktop.yml/badge.svg?branch=main" alt="Main desktop build and verification"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-GPL--3.0--or--later-9bbafa?style=flat-square&amp;labelColor=182331" alt="GPL-3.0-or-later license"></a>
</p>

<p align="center">
  <a href="docs/DOWNLOADS.md#choose-your-download"><img alt="Get Studio Complete for Windows x64" src="https://img.shields.io/badge/Windows_x64-Installer_or_portable-2563eb?style=for-the-badge"></a>
  <a href="docs/DOWNLOADS.md#assemble-the-linux-archive"><img alt="Get Studio Complete for Linux x86_64" src="https://img.shields.io/badge/Linux_x86__64-Archive-137968?style=for-the-badge"></a>
</p>

**0.24.1 engineering preview** · [Watch the 75-second tour](docs/studio-complete.mp4) · [First waveform](docs/GETTING_STARTED.md) · [Capabilities](docs/CAPABILITIES.md) · [Documentation](docs/INDEX.md)

The download guide identifies the published [0.24.1 packages](https://github.com/jonahsaunders/IC-Design-Studio/releases/tag/v0.24.1). The Windows files are not signed. [0.24.1](docs/UPDATE_0.24.1.md) fixes two IHP layout checks. Check [release status](docs/RELEASE_STATUS.md) for the exact commit and validation scope.

<p align="center">
  <a href="docs/GETTING_STARTED.md">
    <picture>
      <source media="(prefers-color-scheme: light)" srcset="docs/images/readme/simulation-light.png">
      <img src="docs/images/readme/simulation-dark.png" alt="The RC example in IC Design Studio: an editable schematic above the completed input and output transient waveforms." width="100%">
    </picture>
  </a>
  <br>
  <sub>A real simulation in the native desktop. The README preview follows your light or dark theme.</sub>
</p>

## Three ways to explore Studio Complete

| Start with | What you can do |
| --- | --- |
| [Your first circuit](docs/GETTING_STARTED.md) | Run an RC low-pass filter offline and see why doubling its resistance slows the rising edge. |
| [Analog design](docs/ENGINEERING_WORKSPACE.md) | Compare two amplifier designs and check the extracted circuit against saved requirements. |
| [Digital implementation](docs/TINY_TAPEOUT_HANDOFF.md) | Simulate a UART and inspect its layout and timing before preparing a source handoff. |

## Start in three steps

1. **Install Studio Complete.** Choose your system in the [download guide](docs/DOWNLOADS.md). Every package contains the full set of included tools.
2. **Run a circuit.** Choose **File → Start here / example gallery → Run my first waveform** in 0.24.0 or later. In 0.23.1, choose **Your first waveform → Open a copy** and press **F5**. No external simulator or PDK is needed.
3. **Compare and save.** Change R1 from 10k to 20k, press **F5** and compare the output curves in **Results → Waveforms**. Save with **Ctrl+S**.

Want a guided course? Open the **Student Hub** tab for [333 lessons across eleven worlds](docs/STUDENT_HUB.md), from a first RC circuit to CMOS standard-cell design challenges and a sensor-acquisition capstone.

<details>
<summary><strong>Run from source</strong> · Python 3.12 · Windows, Linux and experimental macOS</summary>

For these source instructions, use the experimental branch. For a published build, use its matching version tag.

**Windows:** install 64-bit Python 3.12 and Git, then run:

```powershell
git clone --branch experimental --single-branch https://github.com/jonahsaunders/IC-Design-Studio.git
cd IC-Design-Studio
.\launch-windows.bat
```

You can also extract the source to a short path such as `C:\ICStudio` and double-click `launch-windows.bat`. The launcher creates an isolated environment under `%LOCALAPPDATA%\ICStudio`, downloads and verifies the pinned ngspice runtime, and checks dependencies and a real simulation before opening the app.

**Linux / macOS:**

```sh
git clone --branch experimental --single-branch https://github.com/jonahsaunders/IC-Design-Studio.git
cd IC-Design-Studio
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/check_simulation_assets.py
python main.py
```

For SPICE analyses, install ngspice (`sudo apt install ngspice` on Ubuntu, `brew install ngspice` on macOS), then select it in **Tools → Engine diagnostics and paths** or set `ICSTUDIO_NGSPICE`. macOS is a source workflow awaiting qualification.

Python requirements do not install the digital engines, VGA assets or openEMS runtime. Use a complete desktop package for included tools, or follow the [digital source setup](docs/DIGITAL_FLOW.md), [VGA build](docs/VGA_PLAYGROUND.md#source-setup-and-desktop-packaging) and [openEMS guide](docs/OPENEMS.md). [Simulation setup](SIMULATION_SETUP.md) covers analog engine configuration.

</details>

## Explore the workspace

The included digital and physical tools use WSL 2 on Windows. Process-specific checks require matching physical assets. See [0.24.0 release notes](docs/UPDATE_0.24.0.md) for setup and qualification limits.

| Workflow | Start here |
| --- | --- |
| Project overview | [Compare revisions, verify affected plans, explore alternatives and reproduce a review](docs/PROJECT_OVERVIEW.md) |
| Engineering workspace | [Compare a matched amplifier pair, inspect extraction and review a digital handoff](docs/ENGINEERING_WORKSPACE.md) |
| Analog | [Draw a schematic, run SPICE, and inspect a waveform](docs/ANALOG_WORKSPACE.md) |
| AI Assistant | [Explain a circuit or failed run and create a testbench](docs/AI_ASSISTANT.md) |
| Digital | [Simulate RTL and take a block through synthesis and layout](docs/DIGITAL_FLOW.md) |
| Mixed signal | [Connect a SPICE circuit to a Verilog controller](docs/MIXED_SIGNAL_SAR.md) |
| Physical design | [Explore layout, extraction, and verification](docs/FEATURE_TOUR.md#one-cell-both-views) |

## Example library

Open **File → Start here / example gallery** for 13 guided projects. Choose the RC circuit for a first run, or follow the GF180 Banba reference from its schematic through optimization and layout. [Browse the gallery](docs/FEATURE_TOUR.md#example-library) · [Banba project and results](examples/gf180-banba/README.md)

For tool requirements, screenshots, and the full feature reference, see the [feature tour](docs/FEATURE_TOUR.md). For development setup and pull-request checks, see [Contributing](CONTRIBUTING.md).
