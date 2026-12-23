# Check that a layout repair really works

This check adds one known fault to a clean layout, repairs it through the
desktop preview and runs Magic DRC and Netgen LVS at every step. It then reads
the saved files again with KLayout, without trusting the recorded verdicts.

You need a source checkout with its Python packages, Magic 8.3.684, Netgen
1.5.300 and a prepared SKY130A folder that contains `package.json`. The
[SKY130 reference](SKY130_REFERENCE.md) explains how to prepare that folder.

```sh
python tests/gui_repair_verification.py run --package PDK --magic MAGIC --netgen NETGEN --output NEW_FOLDER
python tests/gui_repair_verification.py check NEW_FOLDER
```

The first command takes about four minutes for all cases. Add
`--case inverter-spacing` to run one case in about 15 seconds. The second
command needs no Magic or Netgen and works on another computer.

| Case | Fault | Before repair | After repair |
| --- | --- | --- | --- |
| `inverter-spacing` | A metal 1 shape 70 nm from a wire | DRC fails, LVS passes | Both pass |
| `inverter-open` | A 600 nm cut in the output wire | DRC passes, LVS fails | Both pass |
| `amplifier-spacing` | A metal 2 shape 70 nm from a wire | DRC fails, LVS passes | Both pass |
| `amplifier-open` | A 600 nm cut in the output wire | DRC passes, LVS fails | Both pass |

Undo must bring back the exact faulty drawing and result, and redo the exact
repair. The check also stops if the tools, rules or schematic differ between
steps, if other geometry, labels or devices changed, or if a file is missing or
was edited. At the end it damages copies of the evidence to confirm that it
notices.

`result.json` holds the outcome. The first recorded run is
[repair-verification-2026-12-23.json](validation/repair-verification-2026-12-23.json).

## What a pass does not cover

- The installed application. This drives the desktop from source.
- Density, antenna, simulation or fabrication rules.
- Layouts drawn by hand, or several faults at once.
