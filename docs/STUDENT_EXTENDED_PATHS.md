# Extended Student Hub learning paths

Open **Student Hub → Learning paths** to choose a sequence. Each path has
four milestones. Complete a checkpoint and its reflection to earn the
prerequisite for the next lesson. The path view carries the last checkpoint’s
reading forward. The analytical exercises reuse one editable project per path.

**RTL exercises** use an editable SystemVerilog starter and a reference
testbench. Use **Open RTL**, apply the edit, and run **Run lesson** on
demand. The reference bench checks both a healthy case and the relevant
fault or boundary. Use **Results** to inspect the saved signals.

**Analytical exercises** open in **Edit and measure**. Change the setting,
choose **Apply and measure**, and inspect the values and targets. Calculations
run inside Studio. This workflow does not start ngspice, Icarus, or an
external extraction tool. Save the lesson project before continuing so the
chosen settings remain available in the next checkpoint.

## Move a stream between clock domains

Start with **Transfer an event between two clocks**.

| Milestone | Evidence |
| --- | --- |
| Synchronize reset release | Async assertion and two-clock release. |
| Cross a Gray-coded pointer | One bit changes at each increment, including wrap; the inverse transform recovers the pointer. |
| Build a dual-clock FIFO | Four entries, full and empty behavior, and 24 ordered bytes through wrap under two different clock ratios. |
| Recover from a reset during traffic | Either reset request starts a common flush epoch. Two new bytes arrive after release; queued bytes from the old epoch do not. |

The exercise assumes an asynchronous shared flush request and synchronized
release in both domains. RTL simulation verifies transactions under selected
clocks and reset histories. Timing constraints, synchronizer placement and
metastability analysis remain implementation work.

## Write tests that catch real bugs

Start with **Hold stream data under backpressure**.

| Milestone | Evidence |
| --- | --- |
| Build a reference scoreboard | Distinguish wrong, missing and unexpected bytes from healthy transfers. |
| Add protocol assertions | Detect changed payload or withdrawn valid while stalled. |
| Find an untested corner with coverage | Target the previously missing full-queue push/pop bin. |
| Catch a deliberate RTL mutation | Apply the reference contract to healthy traces and to dropped-transfer, illegal-state, off-by-one and wrong-byte traces. |

These are functional coverage and mutation-trace exercises. The selected
bins and traces define the tested scope. The FIFO path applies the reference
queue to an actual dual-clock design.

## Design an analog sensor interface

Start with **Design a buffer for a weak sensor**.

| Milestone | Evidence |
| --- | --- |
| Read a resistive bridge | Balance a 1 kΩ bridge and retain at least 30 mV differential at full scale. |
| Choose instrumentation-amplifier gain | Use the measured bridge range to choose gain and preserve output headroom. |
| Remove a DC offset with a servo | Attenuate drift while preserving the 15 Hz measurement band. |
| Build a ratiometric measurement | Preserve the output code as excitation varies from 2.7 V to 3.3 V. |

The fixture uses ideal divider, gain, first-order servo and quantizer models.

## Start and protect a power rail

Start with **Your first measured circuit**.

| Milestone | Evidence |
| --- | --- |
| Budget startup inrush | Establish a ramp that meets the supply-current budget. |
| Add soft start | Match the chosen inrush budget with a programmed ramp. |
| Set a current limit | Support a 130 mA load and keep the modeled overload below 200 mA. |
| Recover from an overload | Pick a retry delay that avoids the modeled 12 ms fault and allows a timely recharge. |

The fixture models charge, current clamp and retry timing. It uses an ideal
soft-start ramp and assumes the output needs recharge after the fault.

## Sample and filter a noisy signal

Start with **Measure SAR ADC dynamic performance**.

| Milestone | Evidence |
| --- | --- |
| Demonstrate aliasing with two tones | Identify the sampled 700 Hz image of a 3.3 kHz interferer at 4 kS/s. |
| Size an anti-alias filter | Pass a 250 Hz measurement tone and attenuate the out-of-band interferer using one pole. |
| Compare oversampling with averaging | Measure RMS noise for different block sizes on the same deterministic noise record. |
| Decimate with a fixed-point filter | Carry the four-sample choice into RTL and verify signed range, bubble handling, output cadence and rounding. |

The first three exercises use small calculated datasets. The final
exercise uses the Digital workspace and has a separate RTL project.

## Design a reliable chip interface

Start with **Turn an open-drain output into a usable signal** and **Transfer
an event between two clocks**.

| Milestone | Evidence |
| --- | --- |
| Translate between two voltage domains | Compare model output levels with the 1.8 V receiver’s thresholds. |
| Handle a powered-off receiver | Compare clamp current and receiver state with isolation enabled. |
| Synchronize an external interrupt | Reject one sampled glitch and keep one event per qualified request. |
| Verify the interface through a power cycle | Keep the receiver quiet while off and delay reset release until its rail is stable. |

The interface model exposes its thresholds, power timing and sampled
qualifier. Device qualification needs process-specific cell models and
electrical checks.

## Carry a precision measurement through layout

Start with **Repair a minimum-width violation** and **Enclose a via on
both metals**.

| Milestone | Evidence |
| --- | --- |
| Add Kelvin sense connections | Compare a source-side pickup with a load-side pickup at 12 mA. |
| Extract force and sense routes | Calculate the force and sense resistance from coupon dimensions and sheet resistance. |
| Measure error from a shared return | Measure a 9 mV shift from a 10 mA change on a shared return. |
| Repair the layout and rerun the bench | Route the sense return separately in the coupon model and measure the remaining bias-current error. |

The teaching coupon uses sheet resistance and declared route dimensions.
It omits contact, via and field-coupling effects. The Layout world contains
separate exercises for editing geometry and checking extracted designs.

## Match and measure an RF input

Start with **LC filters and Bode plots**.

| Milestone | Evidence |
| --- | --- |
| Read reflection on a Smith chart | Locate the normalized 25 Ω load with a 50 Ω reference. |
| Match a load with two reactances | Tune series inductance and shunt capacitance at 100 MHz. |
| Measure bandwidth and loss | Compare the contiguous 10 dB return-loss band with 100 MHz insertion loss. |
| Remove a fixture’s effect from a two-port measurement | Recover DUT magnitude and phase from the cascaded response at three frequencies. |

This path uses a lumped linear network and independently characterized
matched fixture sections. General mismatched fixture removal requires
the full two-port networks.
