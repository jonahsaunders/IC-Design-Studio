# Student Hub projects

Open **View → Student Hub** for eleven worlds. The
[illustrated course guide](../../docs/STUDENT_HUB.md) lists 328 distinct
lessons, including the advanced sensor-acquisition project and the eight-stage
[PDK inverter course](../../docs/STUDENT_INVERTER.md) available for each
supported revision.
`inverter-course.json` contains its teaching material and checkpoints;
`icstudio.student_inverter` binds separate course instances to exact PDK content.

The five [converter build paths](../../docs/STUDENT_CONVERTERS.md) each use
one editable ngspice schematic across three measured milestones.

`curriculum.json` contains the ordered lessons, prerequisite graph, instructions
and checkpoint requirements. `study-guide.json` adds concepts, worked examples,
experiments, interview prompts and portfolio outcomes for every lesson without
changing the grading identity of existing lessons. `icstudio.student_projects` creates independent
editable lesson documents. The four capstone milestones deliberately share one
saved project, with three faults for the student to repair.

Foundations and Analog lessons use the included teaching solver. Digital lessons
use Icarus through the selected Included or Custom digital toolchain; Run lesson
opens setup when needed. Mixed Signal and the capstone require native local
ngspice and Icarus separately. Configure and check those native tools through
**Student Hub menu → Engine setup…** in the Hub. Inverter physical checkpoints can use
the included Magic/Netgen runtime. See
[engine setup](../../docs/STUDENT_HUB.md#engines-and-models).

`sensor-reference.icproj` is the **correct reference**, not the faulty teaching
starter. It embeds the SAR and sensor-controller RTL and the native analog
circuit. Run it with **Analysis → Mixed signal → Mixed-signal experiment**.
The [qualification script](../../scripts/verify_student_capstone.py) verifies
nominal conversion, rails, sample retention, averaging and alarm behavior and
detects four deliberately introduced faults.

`sensor_controller.sv` is the original synthesizable averaging/alarm wrapper.
It receives completed conversions from the [SAR controller](../sar-adc/sar_controller.sv).
Editing this source file does not change a project that already embeds its own
copy; edit saved-project RTL through the Digital workspace.

The new design labs include four measured gm/ID exercises, four bounded layout
repairs and three deliberately broken RTL projects with independent testbenches.
Use **Student Hub menu → Export portfolio report** for readable HTML; the JSON learning
record remains the export that embeds saved project snapshots.
