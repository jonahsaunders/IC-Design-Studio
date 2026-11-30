# Student Hub

Open the **Student Hub** tab beside **Design** in IC Design Studio. The Hub has **328 distinct lessons across eleven worlds**, including eight CMOS inverter stages that repeat for each supported PDK revision. Choose **Map** to explore the worlds or **List** to browse them. Both views share your progress, search, and lesson prerequisites. Filter by difficulty, progress, or the tools available on this computer.

![Student Hub in Map view with eleven worlds, including Standard Cells and Testbenches](images/student-hub/world-map.jpg)

[Browse the lessons](#learning-paths) · [Work through a lesson](#learn-beside-the-real-editor) · [Get unstuck](#help-and-solutions) · [Set up simulation engines](#engines-and-models)

## Learning paths

Jump to a world to see every lesson in it. Select an image to open the full-size screenshot. The pictures show Studio's real schematics, layout views, RTL editors, and lesson controls at representative checkpoints.

[Foundations](#foundations) · [Analog](#analog) · [Digital](#digital) · [Mixed Signal](#mixed-signal) · [Layout](#layout) · [Portfolio & interviews](#portfolio--interviews) · [Analog design projects](#analog-design-projects) · [Testbenches](#testbenches) · [Standard Cells](#standard-cells) · [CMOS inverter](#cmos-inverter--pdk-to-lvs) · [Advanced project](#advanced-project)

### Foundations

| Screenshot | Lesson |
| --- | --- |
| [![Schematic for 01 · Your first measured circuit](images/student-hub/f-first.jpg)](images/student-hub/f-first.jpg) | **01 · Your first measured circuit**. *Easy*. Inspect a source, resistor and capacitor; predict the time constant and verify a transient. |
| [![Schematic for 02 · Nets, ground and loading](images/student-hub/f-connect.jpg)](images/student-hub/f-connect.jpg) | **02 · Nets, ground and loading**. *Easy*. Complete a divider by placing and connecting the lower resistor, then verify its output. |
| [![Schematic for 03 · Change, compare and undo](images/student-hub/f-edit.jpg)](images/student-hub/f-edit.jpg) | **03 · Change, compare and undo**. *Easy*. Make a deliberate parameter change and prove its effect using a new result. |
| [![Schematic for 04 · Reusable cells and hierarchy](images/student-hub/f-hierarchy.jpg)](images/student-hub/f-hierarchy.jpg) | **04 · Reusable cells and hierarchy**. *Easy*. Inspect a two-resistor cell instantiated in a testbench. |
| [![Schematic for 05 · Requirements and debugging](images/student-hub/f-debug.jpg)](images/student-hub/f-debug.jpg) | **05 · Requirements and debugging**. *Easy*. Distinguish a successful simulator run from meeting a design requirement. |
| [![Layout for 06 · Layout, checks and reproducibility](images/student-hub/f-portfolio.jpg)](images/student-hub/f-portfolio.jpg) | **06 · Layout, checks and reproducibility**. *Medium*. Inspect geometry, understand evidence limits, and preserve a reproducible learning record. |

#### Engineering design labs

| Screenshot | Lesson |
| --- | --- |
| [![Measure a voltage that isn’t referenced to ground](images/student-hub/f-floating-voltage.jpg)](images/student-hub/f-floating-voltage.jpg) | **Measure a voltage that isn’t referenced to ground**. *Easy*. Use a differential meter to measure the 0.30 V across a resistor whose terminals sit at 1.20 V and 0.90 V. |
| [![Turn an open-drain output into a usable signal](images/student-hub/f-open-drain.jpg)](images/student-hub/f-open-drain.jpg) | **Turn an open-drain output into a usable signal**. *Medium*. Select a pull-up that charges a 100 pF bus fast enough while keeping the low level and sink current in range. |

### Analog

| Screenshot | Lesson |
| --- | --- |
| [![Schematic for 01 · Design around source and load](images/student-hub/a-load.jpg)](images/student-hub/a-load.jpg) | **01 · Design around source and load**. *Easy*. Model loading explicitly before adding gain. |
| [![Schematic for 02 · Set bandwidth with an RC pole](images/student-hub/a-bandwidth.jpg)](images/student-hub/a-bandwidth.jpg) | **02 · Set bandwidth with an RC pole**. *Easy*. Choose capacitance for a target bandwidth and verify the AC response. |
| [![Schematic for 03 · Scale a current mirror](images/student-hub/a-bias.jpg)](images/student-hub/a-bias.jpg) | **03 · Scale a current mirror**. *Medium*. Use geometry ratios to set bias current and inspect the operating point. |
| [![Schematic for 04 · Steer a differential pair](images/student-hub/a-differential.jpg)](images/student-hub/a-differential.jpg) | **04 · Steer a differential pair**. *Medium*. Apply a small differential input and follow the change in branch voltages. |
| [![Schematic for 05 · A five-transistor amplifier](images/student-hub/a-amplifier.jpg)](images/student-hub/a-amplifier.jpg) | **05 · A five-transistor amplifier**. *Medium*. Combine bias, differential input and active load, then measure small-signal gain. |
| [![Layout for 06 · Matching and physical tradeoffs](images/student-hub/a-layout.jpg)](images/student-hub/a-layout.jpg) | **06 · Matching and physical tradeoffs**. *Medium*. Inspect common-centroid geometry and plan a credible analog implementation. |
| [![Schematic for 07 · Understand gm/ID and choose a bias](images/student-hub/a-gmid-bias.jpg)](images/student-hub/a-gmid-bias.jpg) | **07 · Understand gm/ID and choose a bias**. *Medium*. Measure transconductance efficiency and connect gate bias to current, gain and headroom. |
| [![Schematic for 08 · Turn a gm target into device width](images/student-hub/a-gmid-size.jpg)](images/student-hub/a-gmid-size.jpg) | **08 · Turn a gm target into device width**. *Medium*. Work from a transconductance requirement to bias current and width, then verify the operating point. |
| [![Schematic for 09 · Budget voltage headroom](images/student-hub/a-gmid-headroom.jpg)](images/student-hub/a-gmid-headroom.jpg) | **09 · Budget voltage headroom**. *Medium*. Repair a bias point that loses saturation and explain output swing constraints. |
| [![Schematic for 10 · Trade transistor area for current at fixed gm](images/student-hub/a-gmid-tradeoff.jpg)](images/student-hub/a-gmid-tradeoff.jpg) | **10 · Trade transistor area for current at fixed gm**. *Hard*. Meet the same gm target at lower current and identify what the simple model cannot tell you. |
| [![Schematic for LC filters and Bode plots](images/student-hub/a-lc-bode.jpg)](images/student-hub/a-lc-bode.jpg) | **LC filters and Bode plots**. *Medium*. Hand-sketch, simulate and tune low-pass, high-pass, band-pass and notch responses on one editable RLC bench. [Guide](STUDENT_LC_BODE.md). |
| [![Schematic for Trade gain for linearity](images/student-hub/a-degeneration.jpg)](images/student-hub/a-degeneration.jpg) | **Trade gain for linearity**. *Medium*. Add source degeneration to a MOS stage, restore its bias and compare measured gain and distortion. [Guide](STUDENT_SIGNAL_LABS.md). |
| [![Schematic for Measure PSRR and CMRR](images/student-hub/a-rejection.jpg)](images/student-hub/a-rejection.jpg) | **Measure PSRR and CMRR**. *Hard*. Use separate differential, common-mode and supply excitations to find and fix two disturbance paths. [Guide](STUDENT_SIGNAL_LABS.md). |
| [![Schematic for Drive a difficult load](images/student-hub/a-drive.jpg)](images/student-hub/a-drive.jpg) | **Drive a difficult load**. *Hard*. Compare a simple source follower and a feedback buffer under identical capacitive loads. [Guide](STUDENT_SIGNAL_LABS.md). |

#### Engineering design labs

| Screenshot | Lesson |
| --- | --- |
| [![Keep a transistor switch fully on](images/student-hub/a-switch-drive.jpg)](images/student-hub/a-switch-drive.jpg) | **Keep a transistor switch fully on**. *Easy*. Choose gate drive and switch width for a low-side NMOS at two loads. Check on-state drop and off-state isolation. |
| [![Design a buffer for a weak sensor](images/student-hub/a-weak-sensor.jpg)](images/student-hub/a-weak-sensor.jpg) | **Design a buffer for a weak sensor**. *Medium*. Choose the input and output resistances of a buffer model between a 1 MΩ sensor and a capacitive load. |

### Digital

| Screenshot | Lesson |
| --- | --- |
| [![RTL source for 01 · Truth tables and combinational RTL](images/student-hub/d-logic.jpg)](images/student-hub/d-logic.jpg) | **01 · Truth tables and combinational RTL**. *Easy*. Enumerate the complete truth table for XOR and a two-input mux. [Guide](DIGITAL_WORKSPACE.md). |
| [![RTL source for 02 · Clock, reset and enable](images/student-hub/d-counter.jpg)](images/student-hub/d-counter.jpg) | **02 · Clock, reset and enable**. *Easy*. Verify reset, hold, increment and four-bit wraparound. [Guide](DIGITAL_WORKSPACE.md). |
| [![RTL source for 03 · State and one-cycle handshakes](images/student-hub/d-pulse.jpg)](images/student-hub/d-pulse.jpg) | **03 · State and one-cycle handshakes**. *Easy*. Turn a held request into a single clock-wide pulse. [Guide](DIGITAL_WORKSPACE.md). |
| [![RTL source for 04 · Counters as waveform generators](images/student-hub/d-pwm.jpg)](images/student-hub/d-pwm.jpg) | **04 · Counters as waveform generators**. *Medium*. Sweep duty settings and count actual high cycles in each eight-clock frame. [Guide](DIGITAL_WORKSPACE.md). |
| [![RTL source for 05 · Fixed-point arithmetic and valid data](images/student-hub/d-average.jpg)](images/student-hub/d-average.jpg) | **05 · Fixed-point arithmetic and valid data**. *Medium*. Accumulate four samples without overflow and round the result. [Guide](DIGITAL_WORKSPACE.md). |
| [![RTL source for 06 · A verified serial transmitter](images/student-hub/d-serial.jpg)](images/student-hub/d-serial.jpg) | **06 · A verified serial transmitter**. *Medium*. Frame bytes with start/stop bits, capture the payload and handle reset. [Guide](DIGITAL_WORKSPACE.md). |
| [![RTL source for 07 · Repair unintended combinational memory](images/student-hub/d-latch.jpg)](images/student-hub/d-latch.jpg) | **07 · Repair unintended combinational memory**. *Medium*. Fix an incomplete combinational assignment and prove the output depends only on current inputs. |
| [![RTL source for 08 · Repair arithmetic overflow](images/student-hub/d-saturation.jpg)](images/student-hub/d-saturation.jpg) | **08 · Repair arithmetic overflow**. *Medium*. Define an arithmetic contract and repair a four-bit saturating accumulator. |
| [![RTL source for 09 · Align data and valid through a pipeline](images/student-hub/d-pipeline.jpg)](images/student-hub/d-pipeline.jpg) | **09 · Align data and valid through a pipeline**. *Hard*. Repair a one-cycle validity mismatch and reason about bubbles, reset and timing. |

#### Engineering design labs

| Screenshot | Lesson |
| --- | --- |
| [![Build an SPI register peripheral](images/student-hub/d-spi-register.jpg)](images/student-hub/d-spi-register.jpg) | **Build an SPI register peripheral**. *Medium*. Read and write four registers in Mode 0. Discard short, long and invalid-address writes, and release MISO when deselected. |

The ten [Digital design sequence lessons](STUDENT_DESIGN_SEQUENCES.md) extend
these exercises through streaming, register interfaces and implementation.

### Mixed Signal

| Screenshot | Lesson |
| --- | --- |
| [![Schematic for 01 · Cross the analog/digital boundary](images/student-hub/m-bridge.jpg)](images/student-hub/m-bridge.jpg) | **01 · Cross the analog/digital boundary**. *Easy*. Follow the clocked bridge from comparator voltage to RTL decisions and back to DAC voltages. [Guide](MIXED_SIGNAL_SAR.md). |
| [![Schematic for 02 · Acquire, then hold](images/student-hub/m-hold.jpg)](images/student-hub/m-hold.jpg) | **02 · Acquire, then hold**. *Easy*. Change the input during conversion and verify the held sample is used. [Guide](MIXED_SIGNAL_SAR.md). |
| [![Schematic for 03 · Quantization and code transitions](images/student-hub/m-codes.jpg)](images/student-hub/m-codes.jpg) | **03 · Quantization and code transitions**. *Medium*. Predict a new output code and verify an edited stimulus. [Guide](MIXED_SIGNAL_SAR.md). |
| [![Schematic for 04 · Repair a timing failure](images/student-hub/m-settling.jpg)](images/student-hub/m-settling.jpg) | **04 · Repair a timing failure**. *Hard*. A deliberately fast clock produces a wrong conversion; restore enough settling time. [Guide](MIXED_SIGNAL_SAR.md). |
| [![Schematic for 05 · Repair a DAC weight](images/student-hub/m-weight.jpg)](images/student-hub/m-weight.jpg) | **05 · Repair a DAC weight**. *Medium*. Use a numerical requirement to locate and repair a wrong resistor. [Guide](MIXED_SIGNAL_SAR.md). |
| [![Schematic for 06 · Repeated conversions](images/student-hub/m-repeat.jpg)](images/student-hub/m-repeat.jpg) | **06 · Repeated conversions**. *Medium*. Verify two acquisitions in one analog history and inspect the start/busy/done contract. [Guide](MIXED_SIGNAL_SAR.md). |
| [![Schematic for Characterize an ADC with a ramp](images/student-hub/m-ramp.jpg)](images/student-hub/m-ramp.jpg) | **Characterize an ADC with a ramp**. *Hard*. Sample an actual flash ADC ramp response, measure DNL and INL and recover a collapsed code bin. [Guide](STUDENT_SIGNAL_LABS.md). |


**Measure SAR ADC dynamic performance** follows the static ramp and timing
labs with a two-rate comparison of sampled voltages, SNDR and ENOB. [Guide](STUDENT_DESIGN_SEQUENCES.md#measure-sar-adc-dynamic-performance)

The [converter build paths](STUDENT_CONVERTERS.md) add three milestones each
for a PWM DAC, resistor-string DAC, dual-slope ADC, flash ADC and segmented
current-steering DAC. Each path continues in one editable schematic.

### Layout

| Screenshot | Lesson |
| --- | --- |
| [![Layout for 01 · Repair a minimum-width violation](images/student-hub/l-width.jpg)](images/student-hub/l-width.jpg) | **01 · Repair a minimum-width violation**. *Easy*. Learn layout units and repair a metal route using measured geometry. |
| [![Layout for 02 · Separate neighboring routes](images/student-hub/l-spacing.jpg)](images/student-hub/l-spacing.jpg) | **02 · Separate neighboring routes**. *Easy*. Measure edge-to-edge spacing and repair a pair of adjacent nets. |
| [![Layout for 03 · Enclose a via on both metals](images/student-hub/l-via.jpg)](images/student-hub/l-via.jpg) | **03 · Enclose a via on both metals**. *Easy*. Repair a via landing and distinguish geometric overlap from connectivity verification. |
| [![Layout for 04 · Build a common-centroid pattern](images/student-hub/l-centroid.jpg)](images/student-hub/l-centroid.jpg) | **04 · Build a common-centroid pattern**. *Medium*. Rearrange equal unit tiles to cancel a first-order spatial gradient. |
| [![Layout for Why layout choices matter](images/student-hub/l-layout-decisions.jpg)](images/student-hub/l-layout-decisions.jpg) | **Why layout choices matter**. *Hard*. Fix via enclosure and matching, find a geometry-clean open, then improve the actual bandwidth of an RC route. [Guide](STUDENT_LAYOUT_DECISIONS.md). |
| [![Layout for Fold a MOSFET](images/student-hub/l-fold.jpg)](images/student-hub/l-fold.jpg) | **Fold a MOSFET**. *Medium*. Compare one and four fingers at fixed total width using real GF180 geometry and process verification. [Guide](STUDENT_LAYOUT_LABS.md). |
| [![Layout for Fix a floating body](images/student-hub/l-body.jpg)](images/student-hub/l-body.jpg) | **Fix a floating body**. *Medium*. Connect a real GF180 body tap to the source rail and verify the extracted four-terminal device. [Guide](STUDENT_LAYOUT_LABS.md). |
| [![Layout for Match a differential pair](images/student-hub/l-match.jpg)](images/student-hub/l-match.jpg) | **Match a differential pair**. *Medium*. Arrange matched active tiles and edge dummies, then match the input and output interconnect on two sides of an amplifier. [Guide](STUDENT_LAYOUT_LABS.md). |
| [![Layout for Lay out a capacitor DAC](images/student-hub/l-dac.jpg)](images/student-hub/l-dac.jpg) | **Lay out a capacitor DAC**. *Medium*. Compare the extracted weights of a three-bit unit-capacitor array before and after reducing routing coupling. [Guide](STUDENT_LAYOUT_LABS.md). |
| [![Layout for Find a DRC-clean LVS failure](images/student-hub/l-lvs.jpg)](images/student-hub/l-lvs.jpg) | **Find a DRC-clean LVS failure**. *Hard*. Repair an open, a short and swapped physical ports in three copies of the differential amplifier layout. [Guide](STUDENT_LAYOUT_LABS.md). |
| [![Layout for Change a shared cell safely](images/student-hub/l-eco.jpg)](images/student-hub/l-eco.jpg) | **Change a shared cell safely**. *Hard*. Resize a GF180 transistor in one child master, regenerate its footprint and verify both placed parent instances. [Guide](STUDENT_LAYOUT_LABS.md). |
| [![Layout for Recover amplifier settling time](images/student-hub/l-settle.jpg)](images/student-hub/l-settle.jpg) | **Recover amplifier settling time**. *Hard*. Compare transient responses from the same matched amplifier schematic and RC-estimated layout, then recover the settling margin. [Guide](STUDENT_LAYOUT_LABS.md). |
| [![Layout for Quiet a noisy neighbor](images/student-hub/l-noise.jpg)](images/student-hub/l-noise.jpg) | **Quiet a noisy neighbor**. *Medium*. Compare the same clock edge across close, spaced, other-layer and grounded-shield routing configurations. [Guide](STUDENT_LAYOUT_LABS.md). |
| [![Layout for Repair a weak supply route](images/student-hub/l-supply.jpg)](images/student-hub/l-supply.jpg) | **Repair a weak supply route**. *Hard*. Measure supply drop at a fixed load and widen a resistive route until the delivered voltage meets its requirement. [Guide](STUDENT_LAYOUT_LABS.md). |
| [![Layout for Plan a block before routing](images/student-hub/l-floorplan.jpg)](images/student-hub/l-floorplan.jpg) | **Plan a block before routing**. *Medium*. Floorplan a two-device GF180 macro and compare footprint and pin distances before routing. [Guide](STUDENT_LAYOUT_SIGNOFF.md). |
| [![Layout for Fix a pin-access bottleneck](images/student-hub/l-access.jpg)](images/student-hub/l-access.jpg) | **Fix a pin-access bottleneck**. *Medium*. Route a congested internal connection without expanding the compact macro or exceeding its via budget. [Guide](STUDENT_LAYOUT_SIGNOFF.md). |
| [![Layout for Build a pad ring](images/student-hub/l-pad-ring.jpg)](images/student-hub/l-pad-ring.jpg) | **Build a pad ring**. *Medium*. Assign perimeter supply and signal pads and trace each landing to the correct core-side terminal. [Guide](STUDENT_LAYOUT_SIGNOFF.md). |
| [![Layout for Repair a metal-density violation](images/student-hub/l-density.jpg)](images/student-hub/l-density.jpg) | **Repair a metal-density violation**. *Medium*. Fill an underdense window and manage estimated capacitive loading on a nearby sensitive line. [Guide](STUDENT_LAYOUT_SIGNOFF.md). |
| [![Layout for Fix an antenna violation](images/student-hub/l-antenna.jpg)](images/student-hub/l-antenna.jpg) | **Fix an antenna violation**. *Hard*. Trace a gate-connected route and compare a layer jump with a protection diode on a staged area-ratio coupon. [Guide](STUDENT_LAYOUT_SIGNOFF.md). |
| [![Layout for Find the via current bottleneck](images/student-hub/l-via-current.jpg)](images/student-hub/l-via-current.jpg) | **Find the via current bottleneck**. *Medium*. Diagnose an overloaded transition that already meets the teaching voltage-drop target. [Guide](STUDENT_LAYOUT_SIGNOFF.md). |
| [![Layout for Place taps and guard rings](images/student-hub/l-isolation.jpg)](images/student-hub/l-isolation.jpg) | **Place taps and guard rings**. *Hard*. Close a guard around an analog region, place contacts and verify its separate quiet return. [Guide](STUDENT_LAYOUT_SIGNOFF.md). |
| [![Layout for Tune an on-chip spiral](images/student-hub/l-spiral.jpg)](images/student-hub/l-spiral.jpg) | **Tune an on-chip spiral**. *Hard*. Compare two generated coils at identical material assumptions and improve Q while preserving inductance and resonance margin. [Guide](STUDENT_LAYOUT_SIGNOFF.md). |
| [![Layout for Catch a bad GDS export](images/student-hub/l-handoff.jpg)](images/student-hub/l-handoff.jpg) | **Catch a bad GDS export**. *Hard*. Export and independently reopen the routed macro, diagnose a missing pin label and verify a corrected stream. [Guide](STUDENT_LAYOUT_SIGNOFF.md). |

#### Engineering design labs

| Screenshot | Lesson |
| --- | --- |
| [![Route the sensitive plate of a MIM capacitor](images/student-hub/l-mim-plate.jpg)](images/student-hub/l-mim-plate.jpg) | **Route the sensitive plate of a MIM capacitor**. *Medium*. Reroute the top-plate access on a model-linked SKY130 MIM capacitor while preserving both terminal assignments and active plate area. |
| [![Place decoupling where it reduces droop](images/student-hub/l-decoupling.jpg)](images/student-hub/l-decoupling.jpg) | **Place decoupling where it reduces droop**. *Medium*. Move the same capacitor closer to the pulsed load and use the resistance of both drawn branches to measure the effect on supply droop. |

### Portfolio & interviews

| Screenshot | Lesson |
| --- | --- |
| [![Schematic for 01 · Write an engineering design brief](images/student-hub/p-spec.jpg)](images/student-hub/p-spec.jpg) | **01 · Write an engineering design brief**. *Easy*. Turn an open-ended circuit task into requirements, assumptions and a verification plan. |
| [![Schematic for 02 · Present a reproducible design story](images/student-hub/p-review.jpg)](images/student-hub/p-review.jpg) | **02 · Present a reproducible design story**. *Medium*. Build a portfolio case study and practice explaining a failure, repair and remaining limitations. |


### Analog design projects

| Screenshot | Lesson |
| --- | --- |
| [![Schematic for Design a two-stage op amp](images/student-hub/project-opamp.jpg)](images/student-hub/project-opamp.jpg) | **Design a two-stage op amp**. *Hard*. Design a SKY130 Miller op amp for at least 40 dB gain, 100 kHz unity-gain frequency, and 45° phase margin into 1 pF. Verify bias, noise, power, startup and the extracted core. [Guide](STUDENT_ANALOG_PROJECTS.md). |
| [![Schematic for Design a photodiode TIA](images/student-hub/project-tia.jpg)](images/student-hub/project-tia.jpg) | **Design a photodiode TIA**. *Hard*. Design a photodiode receiver for 100 kΩ nominal transimpedance, at least 200 kHz bandwidth, and at most 2 dB AC peaking. Verify the transistor core after extraction. [Guide](STUDENT_ANALOG_PROJECTS.md). |
| [![Schematic for Miller compensation and the nulling resistor](images/student-hub/project-miller.jpg)](images/student-hub/project-miller.jpg) | **Miller compensation and the nulling resistor**. *Medium*. Derive the Miller effect, see why the capacitor stabilizes the loop, and calculate how a series resistor moves the zero. [Guide](STUDENT_MILLER.md). |
| [![Schematic for Ahuja compensation for op amps](images/student-hub/project-ahuja.jpg)](images/student-hub/project-ahuja.jpg) | **Ahuja compensation for op amps**. *Hard*. Compare direct Miller and current-buffered compensation, then see how load and buffer bandwidth change the loop. [Guide](STUDENT_AHUJA.md). |
| [![Schematic for Build a current reference and bias a mirror](images/student-hub/project-bias-reference.jpg)](images/student-hub/project-bias-reference.jpg) | **Build a current reference and bias a mirror**. *Medium*. Set a 5 µA operating point, size from measured current density, and verify the mirror at a specified load. [Guide](STUDENT_BIAS_CASCODE.md). |
| [![Schematic for Cascode mirrors across process and temperature](images/student-hub/project-cascode.jpg)](images/student-hub/project-cascode.jpg) | **Cascode mirrors across process and temperature**. *Medium*. Measure the cascode’s output resistance and headroom cost, then inspect current density and saturation in nine SKY130 cases. [Guide](STUDENT_BIAS_CASCODE.md). |
| [![Schematic for Widlar bandgap reference](images/student-hub/project-bandgap-widlar.jpg)](images/student-hub/project-bandgap-widlar.jpg) | **Widlar bandgap reference**. *Hard*. Weight a PTAT voltage to cancel the falling base–emitter voltage. Trim an editable GF180 circuit, then compare measured startup before and after layout. [Guide](STUDENT_BANDGAPS.md). |
| [![Schematic for Brokaw bandgap reference](images/student-hub/project-bandgap-brokaw.jpg)](images/student-hub/project-bandgap-brokaw.jpg) | **Brokaw bandgap reference**. *Hard*. Use equal collector currents and unequal emitter areas to make a PTAT term. Trim an editable GF180 circuit, then compare measured startup before and after layout. [Guide](STUDENT_BANDGAPS.md). |
| [![Schematic for Kuijk bandgap reference](images/student-hub/project-bandgap-kuijk.jpg)](images/student-hub/project-bandgap-kuijk.jpg) | **Kuijk bandgap reference**. *Hard*. Use voltage feedback to enforce a diode voltage relation and set the density ratio. Trim an editable GF180 circuit, then compare measured startup before and after layout. [Guide](STUDENT_BANDGAPS.md). |
| [![Layout for Banba bandgap reference](images/student-hub/project-bandgap-banba.jpg)](images/student-hub/project-bandgap-banba.jpg) | **Banba bandgap reference**. *Hard*. Sum CTAT and PTAT currents and scale the resulting voltage below one volt. Trim an editable GF180 circuit, then compare measured startup before and after layout. [Guide](STUDENT_BANDGAPS.md). |
| [![Schematic for Differential pairs and common-mode range](images/student-hub/interview-differential.jpg)](images/student-hub/interview-differential.jpg) | **Differential pairs and common-mode range**. *Medium*. Separate current steering from common-mode headroom in a SKY130 differential pair. [Guide](STUDENT_INTERVIEW_LABS.md). |
| [![Schematic for Choosing PMOS or NMOS input pairs](images/student-hub/interview-input-pairs.jpg)](images/student-hub/interview-input-pairs.jpg) | **Choosing PMOS or NMOS input pairs**. *Medium*. Compare complementary input stages by tracing real common-mode and drain headroom, then choose a polarity for a source. [Guide](STUDENT_INTERVIEW_LABS.md). |
| [![Schematic for Gain, output swing, and transistor headroom](images/student-hub/interview-gain.jpg)](images/student-hub/interview-gain.jpg) | **Gain, output swing, and transistor headroom**. *Medium*. Use three SKY130 drain sweeps to measure why gain collapses when the output transistor runs out of headroom. [Guide](STUDENT_INTERVIEW_LABS.md). |
| [![Schematic for Slew rate and precision settling](images/student-hub/interview-slew.jpg)](images/student-hub/interview-slew.jpg) | **Slew rate and precision settling**. *Hard*. Use one SKY130 follower to separate linear settling, current-limited motion, and DC tracking error. [Guide](STUDENT_INTERVIEW_LABS.md). |
| [![Schematic for Transistor and resistor noise budgets](images/student-hub/interview-noise.jpg)](images/student-hub/interview-noise.jpg) | **Transistor and resistor noise budgets**. *Hard*. Measure how source resistance and device noise combine in a real amplifier over a declared bandwidth. [Guide](STUDENT_INTERVIEW_LABS.md). |
| [![Schematic for Offset, device area, and mismatch yield](images/student-hub/interview-mismatch.jpg)](images/student-hub/interview-mismatch.jpg) | **Offset, device area, and mismatch yield**. *Hard*. Separate a systematic load error from sampled threshold mismatch before choosing a yield improvement. [Guide](STUDENT_INTERVIEW_LABS.md). |
| [![Schematic for Dynamic comparator delay and kickback](images/student-hub/interview-comparator.jpg)](images/student-hub/interview-comparator.jpg) | **Dynamic comparator delay and kickback**. *Hard*. Trace reset, current steering, and regeneration in a transistor-level clocked comparator. [Guide](STUDENT_INTERVIEW_LABS.md). |
| [![Schematic for Sampling, capacitor DACs, and SAR code errors](images/student-hub/interview-sar.jpg)](images/student-hub/interview-sar.jpg) | **Sampling, capacitor DACs, and SAR code errors**. *Hard*. Measure acquisition error and a real switch pedestal, then repair an incorrect SAR MSB capacitor. [Guide](STUDENT_INTERVIEW_LABS.md). |
| [![Schematic for LDO dropout, load transients, and stability](images/student-hub/interview-ldo.jpg)](images/student-hub/interview-ldo.jpg) | **LDO dropout, load transients, and stability**. *Hard*. Use a SKY130 PMOS pass transistor and error amplifier to distinguish headroom limits from a ringing loop. [Guide](STUDENT_INTERVIEW_LABS.md). |
| [![Layout for Debug a post-layout settling failure](images/student-hub/interview-post-layout-debug.jpg)](images/student-hub/interview-post-layout-debug.jpg) | **Debug a post-layout settling failure**. *Hard*. Find a layout parasitic that pushes a passing schematic past its settling deadline, then repair and rerun. [Guide](STUDENT_INTERVIEW_LABS.md). |
| [![Schematic for Build a chopper amplifier](images/student-hub/project-chopper.jpg)](images/student-hub/project-chopper.jpg) | **Build a chopper amplifier**. *Hard*. Align input and output commutation and design the output filter for low offset, ripple and settling. [Guide](STUDENT_SIGNAL_LABS.md). |
| [![Schematic for Design a relaxation oscillator](images/student-hub/project-relaxation.jpg)](images/student-hub/project-relaxation.jpg) | **Design a relaxation oscillator**. *Medium*. Tune a Schmitt-trigger RC oscillator and verify startup, duty cycle and frequency at three rail and temperature conditions. [Guide](STUDENT_SIGNAL_LABS.md). |
| [![Measured frequency step for Tune a simple PLL](images/student-hub/project-pll.jpg)](images/student-hub/project-pll.jpg) | **Tune a simple PLL**. *Medium*. Tune an editable phase-locked loop in ngspice and verify lock time, overshoot, and phase drift for upward and downward reference steps. [Guide](STUDENT_SIGNAL_LABS.md#tune-a-simple-pll). |
| [![Schematic for Build a programmable-gain amplifier](images/student-hub/project-pga.jpg)](images/student-hub/project-pga.jpg) | **Build a programmable-gain amplifier**. *Medium*. Size a switched feedback ladder for three gain codes and verify static gain, bandwidth and switching recovery. [Guide](STUDENT_SIGNAL_LABS.md). |

#### Engineering design labs

| Screenshot | Lesson |
| --- | --- |
| [![Build a two-threshold window detector](images/student-hub/project-window-detector.jpg)](images/student-hub/project-window-detector.jpg) | **Build a two-threshold window detector**. *Medium*. Configure two comparator references and detect when a signal enters a specified voltage band on either sweep direction. |
| [![Build a switched-capacitor gain stage](images/student-hub/project-swcap-gain.jpg)](images/student-hub/project-swcap-gain.jpg) | **Build a switched-capacitor gain stage**. *Hard*. Set the sample-to-feedback capacitor ratio in a two-phase gain stage. Verify charge transfer, settling and hold. |
| [![Design a tunable gm-C filter](images/student-hub/project-tunable-gmc.jpg)](images/student-hub/project-tunable-gmc.jpg) | **Design a tunable gm-C filter**. *Hard*. Size one capacitor for two transconductance settings in an OTA-C low-pass. Measure both pole frequencies and passband gain. |

**Find the PVT corner that limits an amplifier** extends the two-stage
SKY130 project with a compensated versus reduced-compensation loop-margin
study at the same process, voltage and temperature points.
[Guide](STUDENT_DESIGN_SEQUENCES.md#find-the-pvt-corner-that-limits-an-amplifier)

### Testbenches

| Screenshot | Lesson |
| --- | --- |
| [![Schematic for Build a divider bias bench](images/student-hub/tb-divider-bias.jpg)](images/student-hub/tb-divider-bias.jpg) | **Build a divider bias bench**. *Easy*. An operating point solves the steady voltages and currents of the fixture. Put the resistor divider in its own cell and apply 1 V from the parent fixture. [Guide](STUDENT_TESTBENCHES.md). |
| [![Schematic for Sweep the divider input](images/student-hub/tb-divider-sweep.jpg)](images/student-hub/tb-divider-sweep.jpg) | **Sweep the divider input**. *Easy*. A DC sweep solves a series of operating points. Each point reuses the same fixture with a different value on the selected independent source. [Guide](STUDENT_TESTBENCHES.md). |
| [![Schematic for Measure a loaded divider step](images/student-hub/tb-divider-transient.jpg)](images/student-hub/tb-divider-transient.jpg) | **Measure a loaded divider step**. *Easy*. A capacitor on the output makes the response time-dependent. The capacitor sees the two 1 kΩ resistors in parallel, so its 2 nF load gives a time constant of 1 µs. [Guide](STUDENT_TESTBENCHES.md). |
| [![Schematic for Set the TIA bias and photocurrent](images/student-hub/tb-tia-bias.jpg)](images/student-hub/tb-tia-bias.jpg) | **Set the TIA bias and photocurrent**. *Medium*. The feedback resistor converts current into voltage. With the input held near a 0.9 V reference, 1 µA through 100 kΩ moves the output down by about 0.1 V for this current direction. [Guide](STUDENT_TESTBENCHES.md). |
| [![Schematic for Measure TIA transimpedance](images/student-hub/tb-tia-ac.jpg)](images/student-hub/tb-tia-ac.jpg) | **Measure TIA transimpedance**. *Medium*. An AC analysis linearizes around the bias point. For a 1 µA AC input, an output magnitude of 0.1 V corresponds to 100 kΩ of transimpedance. [Guide](STUDENT_TESTBENCHES.md). |
| [![Schematic for Test a photodiode current step](images/student-hub/tb-tia-step.jpg)](images/student-hub/tb-tia-step.jpg) | **Test a photodiode current step**. *Medium*. The pulse fixture models a change in light as a current step. Observing both the settling waveform and the final output checks the feedback network under a time-domain stimulus. [Guide](STUDENT_TESTBENCHES.md). |
| [![Schematic for Bias a two-stage amplifier as a follower](images/student-hub/tb-opamp-bias.jpg)](images/student-hub/tb-opamp-bias.jpg) | **Bias a two-stage amplifier as a follower**. *Medium*. A practical amplifier bench supplies power, common-mode input, a bias current and a load. Unity feedback gives a useful operating-point check before more involved tests. [Guide](STUDENT_TESTBENCHES.md). |
| [![Schematic for Build the amplifier AC loop bench](images/student-hub/tb-opamp-ac.jpg)](images/student-hub/tb-opamp-ac.jpg) | **Build the amplifier AC loop bench**. *Hard*. The large inductor keeps the feedback path closed at DC. The capacitor holds the feedback node near AC ground, letting the 1 V small-signal stimulus expose the amplifier’s gain. [Guide](STUDENT_TESTBENCHES.md). |
| [![Schematic for Check follower step response under load](images/student-hub/tb-opamp-step.jpg)](images/student-hub/tb-opamp-step.jpg) | **Check follower step response under load**. *Medium*. The unity-gain step fixture checks whether the feedback loop can move the output with its load connected. A late output sample is a check on the final level, alongside the full waveform. [Guide](STUDENT_TESTBENCHES.md). |

#### Engineering design labs

| Screenshot | Lesson |
| --- | --- |
| [![Build a balanced differential stimulus](images/student-hub/tb-balanced-stimulus.jpg)](images/student-hub/tb-balanced-stimulus.jpg) | **Build a balanced differential stimulus**. *Medium*. Use two complementary sources so the differential voltage changes sign at a fixed common mode. |

### Standard Cells

Place model-linked devices, finish the supply and output routes, and compare schematic and layout-loaded results. See the [standard-cell guide](STUDENT_STANDARD_CELLS.md).

| Screenshot | Lesson |
| --- | --- |
| [![Routed CMOS inverter layout](images/student-hub/sc-inv.jpg)](images/student-hub/sc-inv.jpg) | **Lay out and test a CMOS inverter**. *Easy*. Place the device pair, close the rail and output gaps, and compare loaded waveforms. |
| [![Routed NAND2 layout with shared tracks](images/student-hub/sc-nand2.jpg)](images/student-hub/sc-nand2.jpg) | **Lay out and test a two-input NAND**. *Medium*. Trace the NMOS stack and test all four vectors after routing. |
| [![Routed NOR2 layout with the PMOS stack](images/student-hub/sc-nor2.jpg)](images/student-hub/sc-nor2.jpg) | **Lay out and test a two-input NOR**. *Medium*. Trace P_STACK and test the four loaded pull-up and pull-down cases. |
| [![Routed AOI21 layout with the C-controlled branch](images/student-hub/sc-aoi21.jpg)](images/student-hub/sc-aoi21.jpg) | **Lay out and test an AND-OR-invert cell**. *Medium*. Finish the rail and output routes, then verify all eight vectors. |
| [![Routed transmission-gate multiplexer layout](images/student-hub/sc-mux2.jpg)](images/student-hub/sc-mux2.jpg) | **Lay out and test a transmission-gate multiplexer**. *Medium*. Inspect S and S_B routing and measure both input paths. |
| [![Routed D flip-flop layout with separate tracks for data and clock](images/student-hub/sc-dff.jpg)](images/student-hub/sc-dff.jpg) | **Lay out and test a rising-edge D flip-flop**. *Hard*. Close the Q path and compare capture and hold in both models. |

#### Design challenges

| Screenshot | Lesson |
| --- | --- |
| [![Compact inverter routed within its width target](images/student-hub/sc-inv-compact.jpg)](images/student-hub/sc-inv-compact.jpg) | **Fit an inverter into a 12.8 µm cell**. *Easy*. Reduce horizontal pitch while keeping the rail alignment and logic function. |
| [![Loaded NAND layout with widened series NMOS devices](images/student-hub/sc-nand-drive.jpg)](images/student-hub/sc-nand-drive.jpg) | **Drive 40 fF with a faster NAND**. *Medium*. Size the stack to meet a 100 ps falling-delay target. |
| [![Routed flip-flop with a resized Q driver](images/student-hub/sc-dff-clock.jpg)](images/student-hub/sc-dff-clock.jpg) | **Meet the flip-flop clock-to-Q budget**. *Hard*. Tune both clock-to-Q edges while respecting the combined driver width cap. |

#### Row integration

| Screenshot | Lesson |
| --- | --- |
| [![Inverter and NAND with aligned power rails](images/student-hub/sc-abutment.jpg)](images/student-hub/sc-abutment.jpg) | **Make two cells fit side by side**. *Easy*. Align the placed children and check both shared rails and seam spacing. |

#### Characterization

| Screenshot | Lesson |
| --- | --- |
| [![NOR layout with the series PMOS pair](images/student-hub/sc-nor-rise.jpg)](images/student-hub/sc-nor-rise.jpg) | **Speed up a NOR’s rising edge**. *Easy*. Reduce the loaded rising delay by 25% without growing the cell. |
| [![NAND layout sized for input B](images/student-hub/sc-nand-input.jpg)](images/student-hub/sc-nand-input.jpg) | **Make a NAND easier to drive**. *Medium*. Reduce the effective input capacitance and keep the pull-down fast. |
| [![Transmission-gate mux layout with its output stage](images/student-hub/sc-mux-glitch.jpg)](images/student-hub/sc-mux-glitch.jpg) | **Keep a mux output steady during switching**. *Medium*. Limit the worst glitch at either equal-input level. |
| [![Layout of a two-stage buffer](images/student-hub/sc-buffer-fo4.jpg)](images/student-hub/sc-buffer-fo4.jpg) | **Build a buffer for four loads**. *Medium*. Drive four inverter inputs within timing and transistor-width budgets. |
| [![Transmission-gate XOR layout](images/student-hub/sc-xor-energy.jpg)](images/student-hub/sc-xor-energy.jpg) | **Build a lower-energy XOR**. *Hard*. Improve energy per transition and verify four independent timing arcs. |
| [![Master-slave flip-flop layout for setup and hold](images/student-hub/sc-dff-aperture.jpg)](images/student-hub/sc-dff-aperture.jpg) | **Find a flip-flop’s setup and hold limits**. *Hard*. Bracket each limit by sweeping the data edge around the clock. |

#### Engineering design labs

| Screenshot | Lesson |
| --- | --- |
| [![Lay out a half-adder with shared logic](images/student-hub/sc-half-adder.jpg)](images/student-hub/sc-half-adder.jpg) | **Lay out a half-adder with shared logic**. *Hard*. Use one shared NAND term for the half-adder carry and the two intermediate sum gates. Route both outputs and meet both timing limits in a narrower row. |
| [![Build a Schmitt-trigger input](images/student-hub/sc-schmitt.jpg)](images/student-hub/sc-schmitt.jpg) | **Build a Schmitt-trigger input**. *Medium*. Size the feedback devices in a six-transistor CMOS Schmitt inverter so a slow input sees two distinct switching thresholds. |
| [![Build a tri-state bus driver](images/student-hub/sc-tristate.jpg)](images/student-hub/sc-tristate.jpg) | **Build a tri-state bus driver**. *Hard*. Lay out a noninverting tri-state buffer. Verify driven high and low, released-bus leakage, and a break-before-make handoff to a second driver. |

### CMOS inverter · PDK to LVS

| Screenshot | Lesson |
| --- | --- |
| [![Schematic for Choose a process and read its limits](images/student-hub/inverter-process.jpg)](images/student-hub/inverter-process.jpg) | **Choose a process and read its limits**. *Easy*. A process design kit connects a circuit to a manufacturing process. [Guide](STUDENT_INVERTER.md). |
| [![Schematic for Build the CMOS inverter and its testbench](images/student-hub/inverter-schematic.jpg)](images/student-hub/inverter-schematic.jpg) | **Build the CMOS inverter and its testbench**. *Easy*. An inverter is a complementary pull-up and pull-down network. [Guide](STUDENT_INVERTER.md). |
| [![Schematic for Measure the DC transfer curve](images/student-hub/inverter-dc.jpg)](images/student-hub/inverter-dc.jpg) | **Measure the DC transfer curve**. *Medium*. The voltage transfer characteristic relates a static input to the settled output. [Guide](STUDENT_INVERTER.md). |
| [![Schematic for Measure switching and propagation delay](images/student-hub/inverter-transient.jpg)](images/student-hub/inverter-transient.jpg) | **Measure switching and propagation delay**. *Medium*. tPHL is the delay from a rising input crossing 50% VDD to a falling output crossing 50%; tPLH uses the opposite edges. [Guide](STUDENT_INVERTER.md). |
| [![Layout for Turn the schematic into process geometry](images/student-hub/inverter-layout.jpg)](images/student-hub/inverter-layout.jpg) | **Turn the schematic into process geometry**. *Medium*. Start with the well and active regions, then identify gate crossings, source/drain implants, contacts and metal routes. [Guide](STUDENT_INVERTER.md). |
| [![Layout for Find and repair a real DRC violation](images/student-hub/inverter-drc.jpg)](images/student-hub/inverter-drc.jpg) | **Find and repair a real DRC violation**. *Hard*. A design rule check compares mask geometry with process constraints: minimum width, spacing, enclosure, overlap, allowed grids and more. [Guide](STUDENT_INVERTER.md). |
| [![Layout for Extract and compare the circuit with LVS](images/student-hub/inverter-lvs.jpg)](images/student-hub/inverter-lvs.jpg) | **Extract and compare the circuit with LVS**. *Hard*. LVS starts with extraction: the tool recognizes transistors and connections from physical layers. [Guide](STUDENT_INVERTER.md). |
| [![Layout for Review the inverter as a design deliverable](images/student-hub/inverter-handoff.jpg)](images/student-hub/inverter-handoff.jpg) | **Review the inverter as a design deliverable**. *Hard*. A design review connects requirements to evidence. [Guide](STUDENT_INVERTER.md). |


### Advanced project

| Screenshot | Lesson |
| --- | --- |
| [![Schematic for 01 · Size the sensor input filter](images/student-hub/c-filter.jpg)](images/student-hub/c-filter.jpg) | **01 · Size the sensor input filter**. *Medium*. Repair the acquisition bandwidth in the shared sensor-acquisition project. |
| [![Schematic for 02 · Integrate repeated SAR conversion](images/student-hub/c-sar.jpg)](images/student-hub/c-sar.jpg) | **02 · Integrate repeated SAR conversion**. *Hard*. Repair decision polarity and verify eight conversion transactions. |
| [![Schematic for 03 · Add averaging and threshold detection](images/student-hub/c-average.jpg)](images/student-hub/c-average.jpg) | **03 · Add averaging and threshold detection**. *Medium*. Repair fixed-point scaling and verify data-valid and alarm timing. |
| [![Schematic for 04 · Qualify and present the system](images/student-hub/c-qualify.jpg)](images/student-hub/c-qualify.jpg) | **04 · Qualify and present the system**. *Hard*. Run the complete acceptance campaign and deliver a reproducible engineering record. |
| [![Schematic for Build a calibrated temperature monitor](images/student-hub/c-temperature.jpg)](images/student-hub/c-temperature.jpg) | **Build a calibrated temperature monitor**. *Hard*. Set sensor span, convert against a shared reference, program two-point integer calibration and validate held-out temperatures and supplies. [Guide](STUDENT_SIGNAL_LABS.md). |


The inverter illustrations use SKY130A. Choose a supported revision in Studio to repeat the same eight stages with that process's models and rules. The four sensor-acquisition milestones share an editable project. The calibrated temperature monitor is a separate project in the same world.

## Learn beside the real editor

1. **Find a lesson.** Select a world in **Map**, choose **List**, or use **Search all lessons**. The status filter shows which lessons are ready or complete. **Continue learning** resumes eligible unfinished work.
2. **Pick your learning mode.** **Do It Yourself** gives you the design goal. **Step by Step** gives you the edits and measurements in order. The Hub remembers your choice per lesson.
3. **Open the project.** **Start lesson** creates a saved workspace. **Resume lesson** reopens your edits. The Lesson Guide stays beside the schematic, layout, or RTL editor.
4. **Run and check your work.** Use **Run lesson** and **Results** for measured tasks. **Check this step** evaluates your edits and the saved evidence. **Next step** advances the guide.
5. **Record what you found.** Reflection drafts save as you type. **Record reflection** adds the note to your learning record. **Save work** keeps the design edits.

<details><summary>List view and Lesson Guide</summary>

![Student Hub list with learning paths, lesson titles, and a selected lesson preview](images/student-hub/lesson-list.jpg)

![The guided RC lesson beside its editable schematic](images/student-hub/lesson-guide.jpg)

</details>

Use **All difficulties** to filter lessons by level. Use **Ctrl+F** on Windows and Linux or **Cmd+F** on macOS to search. Tab into the map, use arrow keys to move between worlds, and press Return or Space to open a world. Press Esc in the search field to return to your previous selection. **Student Hub menu → Text size** scales the Hub and the Lesson Guide up to 200%.

- **Plan a short session** suggests a whole lesson or its next few unearned checkpoints within 15, 30, or 60 minutes. Suggestions use the catalog’s estimated effort and consider prerequisites and local tool setup.
- **Runs on this machine** uses the selected toolchains and PDK revision to find lessons whose required tools are present. **Needs setup** shows the other lessons and lists their blockers in the preview. Open **Setup** to address the first blocker. Running the lesson verifies that the detected tools work.
- The **resume recap** shows your most recent lesson, its last earned checkpoint, its latest saved result when available, and the next step. **Continue learning** opens the next eligible checkpoint.
- **Curriculum changes** lists added, updated, and removed lessons since your first visit or your last acknowledgment. Use **Mark as seen** after reviewing the list.
- Choose **Compact guide** at the top of the dock for a narrower, task-focused view. Switch to **Full guide** to bring back the teaching, hints, and follow-up tabs. Studio remembers the view you choose.

### Bookmark, branch, and present your work

- Choose **Bookmark Current View** in **Lesson Tools** or **View → Lesson Guide** to save the checkpoint, selection, canvas view, and available waveform cursors. Reopen the lesson or use **Go to Bookmark** to return.
- **Save Version** captures a named snapshot with an optional note in Studio’s project history. **Browse Versions** previews changes before you restore. Use **Undo** to return to the previous design.
- Select one schematic component and choose **Edit → Restore Starter Value**. Pick the changed value or parameter to reset. The command is also available from **Lesson Tools**.
- Choose **Unlock Guide Position**, then **Float Guide**. Drag the floating window or use **View → Lesson Guide → Move Guide to Display**. **Dock Guide** returns it to the editor.
- **Start Blank Practice** creates a separate project with its own notes, and **Resume Blank Practice** opens it again. Use Design’s analysis and save commands. **Open Graded Lesson** returns to your graded project.
- **View → Screenshare Layout** enlarges Student Hub, schematic, and waveform text and hides the navigation and inspector panels. Toggle it again to restore the editor layout.

### Analyze before running

The [eight device and circuit labs](STUDENT_SIGNAL_LABS.md#device-and-circuit-labs)
include **Analyze before running** on measured checkpoints. Use **Check Path**,
then **Save Prediction**. **Compare Results** becomes available when the current
design has a captured result. The output-resistance,
body-effect, and load-comparison labs also let you predict a device region and
explicitly choose **Show Region on Schematic** after comparing.

Use **View → Device Annotations** to choose which values appear and whether to
annotate only the selected devices. Choose design values such as dimensions,
model and component value, or saved simulation values such as drain current,
transconductance, output resistance, region and available capacitances.
The modeless **Readings** tab provides selectable text for the same values.
Native operating-region estimates use captured device data and are labeled.

[See schematic device annotations in Screenshare layout](images/student-hub/analog-workbench.jpg).

### Help and solutions

The preview and guide list the required tools and suggested background. Open
**Learn** for a worked example with different design values. Use
**Try another case** for a follow-up exercise and the evidence to bring to a
peer or instructor. These exercises are available in both modes.

- **Quick check** lets you try a prediction from the lesson preview. **Hints** includes four common student questions for each knowledge check. Select one to reveal its advice.
- **Show step images** opens the visual walkthrough for the current guided checkpoint. Switch images to see the schematic, an edit close-up, matching controls, or a saved result when one is available. Use **Fit to window**, **Actual size**, or **200%**.
- **Show solution** opens a worked solution in either learning mode. Use its checkpoint selector to switch between example edits, expected measurements, answers, and a reflection example.
- **Ask Resisty** opens the AI helper with a suggested question. Connect a provider through **Set Up**, review the context with **Full request**, then use **Send**.

<details><summary>Hints, step images, a worked solution, and Resisty</summary>

![Four expandable student questions in the Lesson Guide's Hints tab](images/student-hub/lesson-hints.jpg)

![Student Hub's step image viewer with an RC schematic and zoom controls](images/student-hub/step-images.jpg)

![A worked solution with a checkpoint selector](images/student-hub/worked-solution.jpg)

![Resisty's question panel with an editable question about the lesson](images/student-hub/resisty.jpg)

</details>

### Two native testbench workflows

The [Testbenches lessons](STUDENT_TESTBENCHES.md) teach operating points, DC sweeps, AC gain, transient response, and noise. Choose **Graphical testbench** to configure the fixture, probes, and measurements in Studio's saved-testbench editor. Choose **SPICE program** to write the native ngspice analysis and measurement commands. Both use the same editable circuit and pass criteria. **Results** lets you compare the saved measurement, waveform, and log from either workflow.

[Build an Op-Amp Verification Suite](STUDENT_TESTBENCHES.md#build-an-op-amp-verification-suite) adds six characterization lessons and a fault-diagnosis challenge to the Testbenches world. The project uses one shared workspace, a working reference amplifier, and editable fixtures for each measurement.

<details><summary>Graphical testbench, SPICE program, and saved results</summary>

![Studio's native testbench editor configured for the divider operating point](images/student-hub/graphical-testbench.jpg)

![The editable ngspice program for the same divider circuit](images/student-hub/spice-program.jpg)

![Saved op-amp AC testbench results with a run picker and gain waveform](images/student-hub/testbench-results.jpg)

</details>

<a name="cross-world-paths"></a>

### Learning paths and evidence handoffs

Choose **Learning paths** in the Student Hub to follow a sequence of
lessons that build toward a shared engineering goal. The path shows
earned checkpoint evidence, and **Continue path** opens the next unfinished
milestone. Lesson prerequisites appear in its overview.

| Path | Worlds in order | What carries forward |
| --- | --- | --- |
| Feedback and compensation | Analog → Testbenches → Analog Projects | Tuned filter frequency, Q, and phase inform the loaded loop study. The measured crossing, phase margin, and follower step inform the Miller comparison. |
| Sensor signal to bits | Testbenches → Mixed Signal → Digital | Measured TIA settling becomes a pre-settling budget in SAR comparison periods. The observed SAR code becomes the payload for the SPI framing exercise. |
| RTL to layout evidence | Digital → Standard Cells → Career | The verified mux truth table guides the layout-loaded checks. The observed voltage change and verified samples support the design review. |
| [Streaming and clock crossings](STUDENT_DESIGN_SEQUENCES.md#streaming-and-clock-crossings) | Digital | The handshake carries from a single stored byte to FIFO ordering, arbitration and an acknowledged cross-clock event. |
| [Register maps and interrupts](STUDENT_DESIGN_SEQUENCES.md#register-maps-and-interrupts) | Digital | The verified decoder enters the byte-enabled bank, which is reused in the interrupt peripheral. |
| [UART from RTL to routed timing](STUDENT_DESIGN_SEQUENCES.md#uart-from-rtl-to-routed-timing) | Digital | A shared UART project carries behavioral, mapped and timing evidence into routed closure. |

Eight [extended learning paths](STUDENT_EXTENDED_PATHS.md) add the dual-clock
FIFO, RTL verification, sensor interface, power sequencing, sampling and
decimation, chip I/O, Kelvin routes and RF matching. Each has four milestones.
The numerical exercises run within the guide. The RTL exercises run on demand.

Ten [system design paths](STUDENT_SYSTEM_PATHS.md) add scan test, logic
analyzers, memory, a programmable controller, switching activity, chip
bring-up, fixed-point plant control, clock jitter, RF image rejection and
package interconnects.

The destination guide shows the previous checkpoint's reading and the task that
uses it. On its reflection step, **Add handoff to reflection** brings the
reading into the draft so you can explain it alongside your own observations.

### Predict, measure and explain in the design paths

The newer design paths ask for a prediction before each edit. Look for the
quantities under **Evidence to keep**, then compare your prediction with a saved
run or the measured values in the guide. **Learn** explains the mechanism.
**Show solution** contains the worked repair. **Try another case** changes one
condition so you can test whether your explanation still holds.

Analytical lessons show the opening and current readings side by side. From
the reflection step, **Review measurements** reopens them without editing the
design. Use the stated model or captured test conditions when deciding what
the result establishes. For example, compare the voltage at the sampling
aperture with the held voltage before using the digitized record to discuss SNDR.

### Build instruments and reusable circuits

The [design workshops](STUDENT_DESIGN_WORKSHOPS.md) add ten four-milestone
paths. Reuse the VGA games in a tile renderer, UART level editor and sound
engine. Build an oscilloscope or a DMA recorder, then explore SRAM,
comparator calibration, buck conversion, related-clock constraints and a
reproducible teaching handoff.

### Play and build VGA Arcade games

Choose **Play VGA Arcade** for a finished game, or choose its four-lesson
path in **Learning paths**. The eight games use the same 640 × 480 video
wrapper and separate game projects. Lessons check a few pixels and game
ticks without simulating a complete raster.
[Game controls and milestones](STUDENT_VGA_ARCADE.md)

### Beacon Run in the VGA Playground

The Digital world includes five [Beacon Run lessons](STUDENT_BEACON_RUN.md).
Build a test card, draw the board, add frame-based movement, collect beacons,
and finish the game in one RTL project. Each lesson checks the cumulative
behavior with the same regression bench.

Use **View → Lesson guide** to reopen the guide while working. **Cancel lesson runs** stops runs from that lesson project. Use **Student Hub menu → Locate lesson project** if you move a saved file, or **Reload progress** to read edits saved by another window. See the [Student Hub workflow audit](STUDENT_HUB_AUDIT.md) for the desktop checks.


## gm/ID: from requirement to verified bias

Analog 7–10 teach `gm = ∂ID/∂VGS`, efficiency in V⁻¹, current density,
width estimation and voltage headroom. Each starter has a bias or sizing problem;
the numerical checkpoint reads the captured operating point and rejects stale
results. **Results** opens the saved analog run inspector with device values.

For the included generic NMOS at L=1 µm, VGS=.65 V and VDS=1 V, a 10 µm
reference width gives ID=20.4 µA and gm/ID≈10 V⁻¹. A 200 µS gm target therefore
requires ID=20 µA and W≈9.804 µm. The final exercise reaches approximately the
same gm at half the current and twice the width, then asks what capacitance,
noise and process evidence is missing. These are teaching-model operating-point
results; a hand estimate of bandwidth is not a measured amplifier specification.

For process-model work, continue through **Analysis → Analog design workspace →
Optimize → gm/Id explorer → Device characterization library**. Characterize the
chosen length, drain/body bias, temperature and corner; size within measured
data, rerun the proposed device and verify circuit performance. See the
[analog optimizer](ANALOG_OPTIMIZER.md). The methodology reference is
[Jespers and Murmann's book and companion material](https://github.com/bmurmann/Book-on-gm-ID-design).

![Concepts and a worked sizing example beside the editor](images/student-gmid-guide.png)

## Layout: repair, measure and explain

Use the rectangle inspector's **Geometry (µm)** fields; stored coordinates use
integer nanometres. The four exercises require 0.20 µm route thickness,
0.20 µm edge spacing, at least 0.075 µm via enclosure on both metals, and equal
centroids for four separated, equal-size tiles. The checker preserves the
original shapes/layers/nets and applies a fixed generic deck, so deleting an
offending shape or relaxing editable PDK rules does not pass.

The matching exercise uses labeled metal tiles to teach placement arithmetic.
It does not extract resistor or transistor devices. Each review distinguishes
geometric DRC, extracted connectivity, LVS and parasitic verification. Actual
process rules depend on the selected PDK; consult, for example, the
[SKY130 process design rules](https://skywater-pdk.readthedocs.io/en/main/rules.html)
and the application's [PDK guide](PDK_GUIDE.md).

## Digital: learn from failing implementations

The three additional RTL starters intentionally omit a combinational assignment,
wrap an accumulator that should saturate, or misalign validity with pipeline
data. Run the broken starter, repair the RTL, then rerun the unchanged reference
bench. The benches check input histories, arithmetic boundaries, invalid-cycle
hold, bubbles and reset as appropriate to each interface. Passing compilation
alone does not earn the simulation checkpoint.

The pipeline lesson explains edge timing, latency versus throughput, setup/hold
verification and why clock-domain crossings need a separate design. Its interface
has no backpressure. The [UART sequence](STUDENT_DESIGN_SEQUENCES.md#uart-from-rtl-to-routed-timing)
then teaches synthesis and static timing. The conceptual reference is
[Yosys's explanation of synthesis and sequential logic](https://yosyshq.readthedocs.io/projects/yosys/en/0.39/CHAPTER_Basics.html).

## Prepare a portfolio and a design conversation

The portfolio path guides students through a requirement with units and operating
conditions, assumptions, an alternative design, a test matrix and a 90-second
project explanation. Every lesson supplies a related interview prompt and an
artifact to keep. The two portfolio milestones share a saved current-mirror
case study, while the final review can cite any completed design lesson.

**Student Hub menu → Export portfolio report** writes standalone HTML that opens in a browser
and can be printed. It includes lesson status, portfolio outcomes, student drafts
and captured evidence. **Export learning record** still provides the JSON project
snapshots. Both save the active lesson first and respect Save cancellation.
Review drafts and local file paths before sharing. The HTML references evidence;
it does not embed raw simulation files. Neither export certifies engineering
correctness of reflections or guarantees employment.

## Engines and models

Foundations and the introductory Analog labs use the included teaching solver and generic devices.
The Testbenches world, process-specific analog labs, and measured signal experiments use ngspice. For the native graphical and text exercises, see the [testbench guide](STUDENT_TESTBENCHES.md).
Digital lessons use Icarus and embedded reference testbenches through the
selected **Included tools** or **Custom tools** digital toolchain. **Run lesson**
opens digital setup when Included tools are not ready and resumes after
successful setup. **Student Hub menu → Engine setup… → Digital tools setup…** opens the same
setup panel. In Custom mode, the Hub's Icarus fields override the shared custom
paths when provided; in Included mode they do not override the managed runtime.

Mixed Signal and the capstone run the native ngspice/Icarus closed loop described
in the [SAR walkthrough](MIXED_SIGNAL_SAR.md). **Student Hub menu → Engine setup…** selects
those native `ngspice`, `iverilog` and `vvp` executables. **Check native mixed-signal engines**
reports all missing prerequisites together. Blank Icarus fields search PATH;
blank ngspice uses Studio's native discovery, including its bundled executable
and `ICSTUDIO_NGSPICE`. Earlier mixed-signal selections are used as defaults.
Paths copied with surrounding quotes are accepted. Choose **Test native
engines** in **Engine setup** to run a small ngspice operating-point analysis,
compile a short Verilog design, and confirm that vvp can execute it.

On Ubuntu, `sudo apt install ngspice iverilog` supplies the native tools. On
Windows, select native Windows executables; the source launcher provisions
ngspice only, and Icarus needs a separate native installation. The setup panel
links to the [native installation guide](MIXED_SIGNAL_SAR.md#local-engine-setup)
and does not download native Icarus. WSL executable paths and a Ready managed
digital runtime do not satisfy Mixed Signal or capstone prerequisites. Tool
availability and successful process startup alone are not numerical qualification.

The generic analog lessons introduce concepts with simplified devices. The transistor-level analog projects use bundled process models, and process-specific physical verification uses the matching locked decks.
Generic MOS results exclude body effect, subthreshold behavior and device
capacitances. The SAR comparator and switch are behavioral. The course does not
establish foundry DRC/LVS, transistor-level ADC accuracy, ENOB/SNDR or silicon
performance. Later physical work needs a selected, qualified process and its
actual decks and models.

## Advanced project: sensor acquisition system

The signal chain is an RC input filter, sample/hold, four-bit SAR, four-sample
block averager, and threshold alarm. The starter intentionally contains three
faults: an excessive filter capacitor, inverted SAR comparator interpretation,
and an incorrect averaging shift. Each milestone repairs one block and measures
its own requirements before the final system campaign.

![Four milestones in the advanced sensor-acquisition project](images/student-capstone.png)

| Requirement | Target |
| --- | --- |
| Reference / clock | 1.8 V / 1 µs |
| Input filter | 1 kΩ and 100 pF; 100 ns time constant |
| Nominal input sequence | 0.2, 0.4, 0.6, 0.8, 1.0, 1.2, 1.4, 1.6 V |
| Raw codes | 1, 3, 5, 7, 8, 10, 12, 14 |
| Completion edges | 7, 15, 23, 31, 39, 47, 55, 63 |
| Acquisition error | Less than 2 mV at the first comparison of each conversion |
| Averaging | Non-overlapping blocks of four; `(sum + 2) >> 2`, halves rounded upward |
| Averaged codes | 4 and 11 |
| Average-valid edges | 32 and 64; SAR completion is consumed on the next clock |
| Alarm | Assert when the averaged code is at least 10; nominal outputs 0 then 1 |

**Run qualification** captures four copies of the reviewed design: nominal,
below-range input, above-range input, and input changes after acquisition.
The open project is unchanged. All code, cadence, averaging, alarm, sample-count,
decision-count and acquisition requirements must pass for all four cases.
The checker uses fixed independent reference requirements; it does not infer
expected codes from the edited DAC or RTL.

The original correct reference design can be generated and independently tested
with `python scripts/verify_student_capstone.py --out build/student-capstone`.
It is separate from the intentionally faulty teaching starter. The script also
injects filter, comparator-decision, averaging and alarm faults to demonstrate
that the acceptance requirements detect them.

## Progress and evidence

Completing an Easy, Medium, or Hard lesson awards 100, 150, or 200 XP respectively. XP is awarded once per completed lesson, including each completed inverter lesson for a distinct PDK revision. Previously completed lessons earn credit when you open the Hub. Rechecking an earlier lesson preserves the XP already earned.

Progress is stored in the application's local data directory under `student-hub`.
Project files remain normal `.icproj` documents. **Save As** followed by **Save
work** updates the lesson's resume location. If a lesson file goes missing or is
replaced by another project, the Hub reports the problem instead of resetting it.
Corrupt or concurrently changed progress is not silently overwritten.

An earned checkpoint includes its project identity/design hash and, for a run,
the captured job/result hashes, engine/environment identity and run location.
Digital and mixed-signal artifacts are revalidated using the existing job reader.
Results from earlier edits, another project, interrupted jobs or a changed
reference testbench cannot earn a numerical checkpoint. Even Undo produces a
new project revision; rerun before earning a new simulation checkpoint.

Earned steps are historical achievements, not claims about all future edits.
Updating a checkpoint lesson or its grading revision requires rechecking that lesson;
unrelated application releases preserve progression. Dependent progression also
checks its prerequisites. Teaching notes are stored separately in `study-guide.json`,
so improving an explanation does not invalidate existing checkpoint credit.
**Export learning record** writes JSON
with progress, reflections, saved project snapshots and evidence references. Save
edits before exporting. The guide and record identify inspections, design
verification, simulations, knowledge checks and the reflections instructors
review. For a reflection, cite the test conditions and observation, explain
why it occurred, and identify a limitation when relevant. Raw run directories
are referenced by path. Include
them separately when sharing a complete reproducible simulation package.

## Feature map and further work

| Feature | Guided entry | Further workflow |
| --- | --- | --- |
| Schematic, properties, nets and ground | Foundations 1–3 | [Getting started](GETTING_STARTED.md) |
| Hierarchy, cells and reusable blocks | Foundations 4 | [Getting started](GETTING_STARTED.md) |
| Analysis, traces and comparison | Foundations 1–5; Analog 1–5 | [Analog workspace](ANALOG_WORKSPACE.md) |
| Bias, gm/ID, specifications and closure | Analog 3–5 and 7–10 | [Analog closure](ANALOG_CLOSURE.md) |
| Optimization and variation studies | Analog 5 reflection | [Analog optimizer](ANALOG_OPTIMIZER.md) |
| Layout, matching and physical evidence | Foundations 6; Analog 6; Layout 1–4 | [Layout scale and collaboration](LAYOUT_SCALE_AND_COLLABORATION.md), [PDK guide](PDK_GUIDE.md) |
| RTL, testbenches and digital waveforms | Digital 1–9 | [Digital workspace](DIGITAL_WORKSPACE.md) |
| Synthesis, timing and implementation | UART from RTL to routed timing | [Digital flow](DIGITAL_FLOW.md) |
| Bridge timing, DACs and SAR conversion | Mixed Signal 1–6 | [Mixed-signal SAR](MIXED_SIGNAL_SAR.md) |
| Captured runs, cancellation and handoff | Every measured lesson; capstone 4 | [Project Hub](PROJECT_HUB.md) |

These links expose the broader application without treating unperformed
optimization, physical verification or implementation as completed course work.

## Developer verification

```sh
python -m unittest discover -s tests -p 'test_student*.py' -v
python scripts/verify_student_capstone.py --out build/student-capstone
QT_QPA_PLATFORM=offscreen python tests/gui_student_hub.py
QT_QPA_PLATFORM=offscreen python tests/gui_student_design_labs.py
```

Run from the repository root in its Python environment, with a fresh output
directory for each captured campaign. In PowerShell, set
`$env:QT_QPA_PLATFORM = 'offscreen'` before the GUI command instead of using the
POSIX assignment prefix. The capstone script also accepts `--ngspice`,
`--iverilog` and `--vvp` paths for an explicitly selected native toolchain.

The unit suite exercises the curriculum starters, prerequisite cycles, persistence,
concurrent writes, stale/corrupt evidence, the foundational circuits,
nine real RTL reference benches, layout repair and bypass rejection, escaped HTML
portfolio exports, six mixed-signal lessons and capstone fault
detection. Engine tests require installed tools or `ICSTUDIO_TEST_NGSPICE`,
`ICSTUDIO_TEST_IVERILOG` and `ICSTUDIO_TEST_VVP`. The desktop check additionally
tests save cancellation, practice without credit, shared capstone work, export,
autosaved notes and cancellation. CI uploads raw evidence directories.

## Retained execution evidence

The [design-path expansion checks](validation/student-design-paths/checks.json)
record 1,225 unit tests (54 optional skips), 16 focused tests with native Icarus
and ngspice (no skips), and three Windows offscreen GUI workflows. The new
layout repairs were performed through the real inspector; this remains generic
geometry evidence rather than foundry or packaged-desktop qualification.

The following records describe the earlier 28-lesson course on Linux.

The [capstone campaign](validation/student-hub/capstone.json) passed all four
acceptance cases and detected all four deliberately injected faults. The
[desktop record](validation/student-hub/desktop.json) records the exercised
learning workflow. [Test commands and outcomes](validation/student-hub/checks.json)
include the full suite (1,216 tests, 51 skipped), 10 focused progression/engine
tests, and the six final progression regressions, including update-stable credit
and packaged-build identity handling. The [release consistency check](validation/student-hub/release-check.json)
also passed.

Numerical and desktop evidence was executed on Linux with Qt offscreen,
Python 3.12, ngspice 42 and Icarus 12. The existing
[host runtime record](validation/mixed-signal-sar/host-runtime.json) identifies the
same underlying binaries and workspace-specific scratch-file adapter. The frozen
identity check emulates the packaged source layout; this record does not claim a
complete packaged or native Windows run. Raw captures are retained by the CI
workflow; compact reports and screenshots are committed here.
