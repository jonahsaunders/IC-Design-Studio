# Open PDK setup

## Import an existing PDK project

The [overvoltage walkthrough](OPEN_PROJECTS.md) pins an external SKY130 source,
uses bundled schematic symbols and a separately fetched physical technology,
and records the actual layout/schematic comparison. Successful package discovery
or geometry import is not physical qualification. The DUT and its qualification
testbench are separate inputs.

IC Design Studio has stock adapters for SKY130, GF180MCU and IHP SG13G2, plus a checksummed package interface for custom technologies. An adapter maps electrical models, device terminals and layout layers into the app. Successful registration does not prove that a particular model, corner or physical rule deck is qualified.

## Included process packages

Choose **Tools → Set up an open PDK → Use included PDKs**. GF180MCU C/D, IHP SG13G2 and SKY130A register from the application bundle without downloading anything. Select a revision and choose **New project with this PDK**. The Student Hub also discovers these packages directly.

The bundle contains primitive models, Xschem symbols, KLayout display layers, checksums and licenses. GF180 C/D and IHP additionally include their matching Magic/Netgen physical decks. IHP Verilog-A sources accompany the package; six compiled generic-x64 OSDI libraries ship in the separate Linux/WSL tool runtime. Standard-cell libraries and full foundry collateral are excluded. Native physical generation covers the documented core single-finger MOS/inverter recipes; other indexed device models are not thereby physically qualified.

SKY130 keeps the complete primitive corner include closure. The compatible Xschem importer now permits 64 MB total (still 10 MB per file and 1,000 files), because that closure exceeds the former 30 MB limit. Exact model bytes remain locked in saved imported projects. Catalog-backed simulations also stage their model closure under simple relative filenames to support Windows user/profile paths with spaces.

The current package revisions and model source hashes are in `icstudio/assets/pdks/collection.json` and each package's `UPSTREAM-LOCK.json`.

## Choose the easiest route

| You have… | Use… |
|---|---|
| No PDK and want to learn the interface | The built-in example gallery; no PDK required |
| The release's PDK adapter archive | Extract it, then **Add folder** on its outer collection directory |
| A Ciel installation | **Find installed PDKs**; enabled variant folders are discovered under `PDK_ROOT` or `~/.ciel` |
| An existing open_pdks installation | **Add folder** on the parent directory or a specific variant |
| IHP's tool-ready PDK tree | **Add folder** on `ihp-sg13g2`, then configure OSDI models |
| A raw SKY130/GF180 source checkout | Build it with open_pdks or obtain a prebuilt installation through Ciel first |
| Another process | Supply an explicit technology/package adapter; see Custom PDKs below |

## Register and start a project

1. Choose **Tools → Set up an open PDK**.
2. Choose **Find installed PDKs** or **Add folder**. The assistant inspects a limited set of folders; it does not scan your entire disk. Discovery accepts a variant, a parent of several variants, or a package collection with one archive wrapper directory.
3. Review the checked variants and choose **Check and register**. Model dependencies and asset hashes are checked in the background. One invalid package does not prevent another selected package from being registered; errors remain in the setup report.
4. On **Registered revisions**, select a revision. Read its placeable-symbol count, model corners and physical capability summary.
5. Choose **New project with this PDK**. Open **Devices** to search and place models, select a corner in the Analysis inspector, and save the project.

**Switch current project…** opens the same switcher as the editor.
**Manage / verify revisions** opens verification, relocation and revision-management controls.

![The PDK assistant discovers local packages for review before registration](images/pdk-setup.png)

## Switch the open project

To port a schematic, select the destination kit and choose **Review Changes**.
Studio suggests corresponding ordinary four-terminal core MOS devices across
SKY130A, GF180MCU C/D and IHP SG13G2 when the target catalog exposes them.
Specialty devices remain explicit choices. After a successful port, Studio
remembers the mappings used for that pair of locked PDK revisions.
Each suggestion can be changed before saving.

Map each source model corner to the intended target corner. The port retains
the circuit hierarchy, terminal wiring, testbench definitions, sweep values
and limits. Review supply and bias conditions for the destination process.
Select **Open the ported design after saving** to continue directly in the
new project. Cross-process physical implementation starts with the target
PDK's layout and extraction rules.

1. In the editor's Project sidebar, choose **Switch project PDK…**. It is also available under **Tools → Technology**, in the command palette, and under **More** in the Student Hub. Use **Add PDK…** to register another local kit.
2. Search by process or revision and press Return or choose **Review Changes**. Studio checks the target's declared model files in the background. Review which saved settings or views are affected.
3. For a process-bound schematic, choose the target model for each listed source model. The picker requires the same device kind and named terminals. Review model defaults and dimensions. If the old MOS dimensions fall outside the target range, you can explicitly choose the target width and length defaults and review those values.
4. Choose **Switch PDK** for a compatible local edit. Undo restores the previous project state. Choose **Save Project Copy…** when moving a process-bound design across process families, or when switching an active shared workspace or Student Hub lesson. The separate project is available from **Projects**.

A cross-process copy carries the schematic hierarchy, connectivity and testbench definitions. Physical geometry, routing records, extracted views and custom simulation runtime settings stay with the source. Review supply levels, PVT settings and measured targets at the new process before rebuilding layout and rerunning verification. A same-family revision can keep geometry when its layer mappings remain compatible. Native designs with external SPICE or Xschem dependencies require a fresh source import against the target kit for independent review of its includes and model names.

The switcher follows Apple's guidance for labelled search, keyboard navigation, clear feedback and reversible changes. [Search fields](https://developer.apple.com/design/human-interface-guidelines/search-fields) · [Keyboards](https://developer.apple.com/design/human-interface-guidelines/keyboards/) · [Feedback](https://developer.apple.com/design/human-interface-guidelines/feedback)

## Obtain a tool-ready installation

The official [Ciel README](https://github.com/fossi-foundation/ciel) documents its Linux/macOS package manager and supported families. It can download and enable pinned builds. [open_pdks](https://github.com/fossi-foundation/open-pdks) builds SKY130 and GF180MCU tool installations from source. Follow [IHP's installation instructions](https://ihp-open-pdk-docs.readthedocs.io/en/latest/install/installation.html) for SG13G2.

Ciel uses `PDK_ROOT` when set and otherwise defaults to `~/.ciel`. The assistant also checks the legacy `~/.volare` location and common system PDK directories. Enable the desired version in Ciel first, or add its specific installation folder. Deep version archives are not searched automatically.

On native Windows, the included simulation packages are the simplest local route.
Ciel's documented host requirements are Linux/macOS. Studio separately provides
a private Linux/WSL runtime for supported physical-verification jobs through
**Tools → Physical tools setup…**; see the [runtime scope](REFERENCE_COMPATIBILITY_REPAIRS.md#linux-and-windows-physical-verification).
That runtime does not install arbitrary Ciel PDKs or replace the matching locked
physical decks. Custom simulators and compiled model libraries must match the
host that executes them.

## What each adapter expects

| Family | Recognized model entry point | Layers and symbols | Runtime |
|---|---|---|---|
| SKY130 | `libs.tech/ngspice/sky130.lib.spice` | KLayout `.lyp` and Xschem primitive symbols | ngspice |
| GF180MCU | `libs.tech/ngspice/sm141064.ngspice`, plus design parameters when present | KLayout `.lyp` and Xschem primitive symbols | ngspice |
| IHP SG13G2 | `libs.tech/ngspice/models/corner*.lib` | KLayout `.lyp` and Xschem device symbols | OSDI-capable ngspice and compatible compiled models |

GF180 corners combine MOS, bipolar, diode, resistor and capacitor sections consistently. Available corners are the common supported choices across the loaded libraries. For IHP, groups without a corresponding slow/fast section retain their nominal section; these aliases do not imply that every device group varies together.

Symbols that depend on unsupported dynamic expressions, scripts or missing model definitions stay indexed with an explanation. Open-source availability alone does not establish an automatic mapping for every symbol.

## IHP OSDI models

For bundled IHP, use **Tools → Physical tools setup** (or **Set up physical tools** in the Student Hub). Supported circuit analyses and imported/native programs automatically use matching models in the included Linux/WSL runtime when no custom OSDI libraries are selected. The runtime verifies source compatibility and binary hashes before execution. This avoids a separate native Windows compiler setup. Different IHP model revisions or custom simulators can use explicitly configured native OSDI libraries as described below.

OSDI libraries contain native compiled model code. The compiler, host architecture, simulator interface and model revision must agree. The bundled Windows ngspice executable alone does not establish IHP compatibility.

With a compatible OpenVAF executable, compile the included IHP Verilog-A sources:

```sh
python scripts/compile_ihp_osdi.py --pdk-root /path/to/ihp-sg13g2 --openvaf /path/to/openvaf --output /path/to/new-osdi-output
```

Use a fresh output directory. In **Tools → Set up an open PDK → OSDI runtime**, choose **Load folder** and select the output directory. The project records hashes and host information. Run a small circuit using the actual device family to validate the simulator/model combination. A file hash match is not an execution test.

The script builds six model libraries and records compiler, source dependency and output hashes. Use `--generic-cpu` with the pinned OpenVAF Reloaded compiler when building redistributable binaries. New upstream model layouts may need an adapter update; use the upstream instructions for those revisions.

To reproduce the teaching PDK subsets, check out the exact IHP and open_pdks commits declared in `scripts/build_student_pdks.py`, then run it with `--ihp CHECKOUT --open-pdks CHECKOUT --output FRESH_DIRECTORY`. It preserves distinct GF180 C/D process options, licenses and source provenance, and normalizes text line endings before computing revision locks. `scripts/build_digital_runtime.py` builds pinned Magic/Netgen and the six IHP models into the included runtime. Native binaries are build artifacts and are not committed to the repository.

## Historical companion adapter collection

The optional `IC-Design-Studio-0.21.0-PDK-Adapters.zip` includes these pinned subsets, reindexed with the current adapter:

This is a separate historical download. Its `gf180mcuC` inventory below is not
the bundled `gf180mcuD` inventory in `icstudio/assets/pdks/collection.json`.

| Variant | Placeable / indexed symbols | Scope |
|---|---|---|
| `sky130A` | 71 / 74 | Primitive models, symbols, layers and physical assets present in the source snapshot |
| `gf180mcuC` | 20 / 22 | Primitive models, symbols and layers |
| `ihp-sg13g2` | 35 / 45 | Models, symbols, layers, Verilog-A sources and their notices |

These are **not full foundry PDK installations**. The collection excludes standard-cell libraries and process collateral not needed by its locked adapters. `collection.json` identifies exact revisions and manifest hashes. Each package retains upstream provenance and license files. No target-platform OSDI binaries are included.

## Preserve a reproducible revision

Folder registration indexes files in place. Managed package installation copies the locked assets into the application's data directory. Licenses, available provenance and IHP compilation sources are retained in managed copies. A package exported from a local registration no longer retains a dependency on its original developer folder after installation.

Keep old revisions while projects still depend on them. Use **Manage / verify revisions → Verify** to check hashes; use **Locate** when an unchanged installation moved. Use the existing PDK revision migration workflow to review actual content changes.

## Custom PDKs and contribution path

Start with [the educational package](../examples/pdk-educational/package.json). A package contains `schema: 1`, a unique `id`, a `revision`, a `technology` object and a `files` mapping from relative paths to SHA-256 hashes. Include model files and all transitive dependencies. Model catalog entries declare pin order, netlist prefix, parameter units and explicit model bindings. Layout layers declare GDS layer/datatype pairs.

Add all applicable notices and source requirements to the package's locked assets. An adapter contribution should include a small device circuit, a known result for a stated corner, and tests for missing or changed dependencies. Physical recipes and verification must declare their scope separately; importing a layer map supplies no process design rules.

Implementation references: [stock import adapters](../icstudio/pdk_import.py), [model catalog](../icstudio/catalog.py), [package registry](../icstudio/pdks.py), [physical adapters](../icstudio/process_adapters.py). The script [prepare_pdk_collection.py](../scripts/prepare_pdk_collection.py) builds portable packages from already installed supported variants.
