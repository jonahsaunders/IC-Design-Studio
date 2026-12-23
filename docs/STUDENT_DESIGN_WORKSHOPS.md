# Student Hub design workshops

Open **Student Hub → Learning paths** and choose one of the ten workshops.
Each has four linked milestones. Finish the measurement checkpoint and
reflection before continuing. The guide carries the earlier evidence into the
next lesson. Save the project to retain edits for the next milestone.

The five RTL workshops use an editable starter, a short independent
SystemVerilog bench, and a worked repair for each stage. Click **Run lesson**
to run the bench on demand. The five other workshops use **Edit and measure**
for bounded calculations or teaching artifacts. Those measurements run in
the guide without starting a simulator.

## Build a VGA oscilloscope

Start with **Measure SAR ADC dynamic performance** and **Preserve pre-trigger
samples**. The workshop has a 64-sample capture and shows the minimum and
maximum of each two-sample display column, preserving a narrow spike.
The VGA top can capture an eight-bit input on the auxiliary bus or use its
built-in waveform.

| Milestone | Evidence |
| --- | --- |
| Capture ADC samples | Only the sample strobe advances the capture ring. |
| Trigger on a rising edge | A threshold crossing preserves prehistory and freezes after the declared post-trigger samples. |
| Draw a waveform without hiding narrow spikes | Reversing the two samples in a display column yields the same extrema. |
| Add time and voltage cursors | Swap cursor order and retain the same interval and code difference. |

Use direct input bits 0/1 to move cursor A and 2/3 for cursor B. Hold
bit 4 to arm, then release to capture. Bit 7 selects the auxiliary input.
With a 25.175 MHz pixel clock, each sample interval is approximately
162.7 µs. The lower bars show the cursor separation in samples and ADC
codes. Convert codes using the range of the attached ADC.

## Make a reusable VGA tile engine

Start with **Reserve the track and score deliveries** and **Add byte writes**.
The renderer uses a packed tile map, a six-bit palette, and two sprite
channels. It copies the pending scene at the first blank line. The completed
project uses the train logic from **Switchyard Signals**.

| Milestone | Evidence |
| --- | --- |
| Store tiles and palette in memory | A palette update changes the selected tile's color. |
| Add a sprite layer | The first sprite wins overlap, followed by the second sprite and background. |
| Update the scene during blanking | Two background writes stay invisible until one blanking commit. |
| Port Switchyard Signals to the engine | The sprite coordinates follow the independent train state, including a bridge stall. |

Use direct input bits 0 and 1 to choose the upper or lower route. Use
the Playground reset control to restart.

## Build a game level editor

Start with **Stop loops and count arrivals once** and **Map a UART and prove it
still works**. The editor uses a compact 8 × 4 Mirror Relay board with a source,
mirrors and receiver. Play reads the same board that the editor paints.

| Milestone | Evidence |
| --- | --- |
| Move and paint tiles | A paint write only changes the cursor tile. |
| Validate a level | A valid board has exactly one source and one receiver and uses supported tile values. |
| Save and reload a level over UART | An intact packet commits atomically. Damaged and truncated packets leave the previous board intact. |
| Play the edited level | The default mirror directs the beam to the receiver. Removing it makes the same shot miss. |

Use direct input bits 0–3 to move, 4 to paint, 5 to test a pulse, 6 to
start save, and 7 to cycle the tile tool. The tool types are empty, slash,
backslash, source and receiver. The auxiliary interface uses RX on bit 0
and TX on bit 1 at approximately 115200 baud, 8N1. The packet contains
one 0xA6 header, 32 tile bytes from 0 to 4, then CRC-8 over the tile bytes
with polynomial 0x07 and initial value zero. Serial transfer is exercised
in the bench. The VGA preview supplies direct input toggles.

## Make a chiptune sound engine

Start with **Replay a pattern with optional audio** and
**Counters as waveform generators**. The finished project connects two
oscillators, an envelope and a saturating mixer to Echo Garden's cue pad.

| Milestone | Evidence |
| --- | --- |
| Generate notes with a phase accumulator | The high phase bit provides a square wave and resets on a note onset. |
| Shape a note envelope | Attack and release use distinct increments and clamp the bounds. |
| Mix voices with saturation | Both signed extremes clamp and the middle range stays linear. |
| Synchronize music to the game | The visual cue latches a pitch on its leading edge and held cues leave it stable. |

Use direct input bits 0–3 for the pad, 4 to replay and 6 to enable the
cue audio. Turn on audio in the Playground. The audio bit is on auxiliary
pin 7. The original Echo Garden project remains available in VGA Arcade.

## Design a 6T SRAM bit cell

Start with **Define read-during-write behavior**. The measurements use
long-channel MOS current balance for a cross-coupled pair and two access
transistors. The [example deck](../examples/student-hub/design-workshop/sram_6t.sp)
shows the six transistor connections.

| Milestone | Evidence |
| --- | --- |
| Hold a bit | Size the inverter trip point and check the available distance to each rail. |
| Measure read disturb | Balance the precharged bit-line access current against the pull-down. |
| Find the write margin | Pull the stored high node below the inverter trip point. |
| Compare two cell sizes | Compare width reduction with read and write margins at the same conditions. |

The single-node read margin is a teaching measure. A butterfly
static-noise-margin check and a process-qualified cell require additional models.

## Record sensor data without polling

Start with **Run a program against a reference model** and **Decimate with a
fixed-point filter**. The DMA fixture accepts a sample stream while the consumer
is idle, exposes a memory write port, and allows the consumer to drain the ring.

| Milestone | Evidence |
| --- | --- |
| Define a DMA transfer | Reject a descriptor that crosses the address limit. |
| Move samples into a ring buffer | Wrap at the programmed length and preserve order across reads. |
| Interrupt at a watermark | The level interrupt follows the same threshold as the occupancy count. |
| Recover from overrun | Count a discarded sample, permit same-edge replacement and clear the sticky report. |

## Trim a comparator at startup

Start with **Dynamic comparator delay and kickback**.

| Milestone | Evidence |
| --- | --- |
| Measure comparator offset | Recover the signed trip midpoint. |
| Add a trim DAC | Choose a code step that covers the offset range at the error target. |
| Search for the best trim code | Use midpoint decisions and compare the two nearest candidates. |
| Verify on held-out offsets | Apply the same search to four independent offsets and measure the worst residual. |

The teaching comparator and trim DAC use a static monotonic offset model.

## Build a buck converter

Start with **Add soft start** and **Counters as waveform generators**.
The analytical fixture uses 5 V input, 1.2 V output and 500 kHz switching.

| Milestone | Evidence |
| --- | --- |
| Observe inductor current over a PWM cycle | Compare the on and off current ramps and the average switch voltage. |
| Size the output filter | Measure ideal ripple for the chosen inductor and capacitor. |
| Cross into discontinuous conduction | Locate the load current where the inductor valley reaches zero. |
| Check a load step | Estimate the voltage sag from missing charge during a limited current ramp. |

The ripple and load-step calculations use ideal components with the
declared current slew. Inspect ESR, switch losses and loop behavior
separately when applying those estimates to another circuit.

## Constrain a design with two clocks

Start with **Constrain a UART and read its worst timing path** and
**Synchronize reset release**.

| Milestone | Evidence |
| --- | --- |
| Define a generated clock | Preserve the master relationship and calculate the divided period. |
| Trace a path between related clocks | Reconcile the capture edge, arrival time, setup and uncertainty. |
| Audit a timing exception | Exclude the first synchronizer input while retaining downstream timing. |
| Catch a deliberately unconstrained output | Restore the transmit pin's min and max timing budgets. |

The guide shows the generated teaching SDC beside the path calculations.
The existing Digital flow provides live OpenSTA runs.

## Prepare a reproducible tapeout handoff

Start with **Close UART timing after routing** and **Catch a bad GDS export**.

| Milestone | Evidence |
| --- | --- |
| Freeze the pin map and process revision | Lock the teaching profile and pin directions. |
| Review verification evidence | Compare the geometry, connectivity and timing evidence identities. |
| Export and reopen the final files | Verify checksums and reread the GDS boundary and pin labels. |
| Reproduce the handoff from a clean checkout | Export twice with independent execution labels and require byte-for-byte agreement. |

Choose **Export teaching ZIP** to write the five-member bundle and
**Inspect ZIP** to reopen it. The bundle contains a small teaching GDS,
constraints, a pin table, a provenance manifest, and fixture evidence.
The evidence describes this exercise and does not qualify a manufacturing
submission.
