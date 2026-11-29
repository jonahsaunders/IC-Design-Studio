# Student Hub system design paths

Open **Student Hub → Learning paths** to find these ten paths. Each starts
with a prerequisite and has four milestones. Complete the measurement
checkpoint and reflection to advance. The next guide shows the earlier
evidence.

The RTL labs open editable SystemVerilog fixtures. **Run lesson** runs the
independent reference testbench when you choose it. Later stages include
the relevant repaired circuit from the earlier example. The other lessons
use **Edit and measure** with small calculations or teaching captures.
These calculations run inside the guide. Save the project to keep the
settings for the next milestone in that path.

## Scan test and fault diagnosis

Start with **Clock, reset and enable**.

| Milestone | Evidence |
| --- | --- |
| Make a scan flip-flop | Functional capture and scan shift select the intended input. |
| Stitch a scan chain | A four-bit word shifts in and out in the declared order. |
| Generate stuck-at test patterns | Exhaustive patterns observe both stuck-at values on the internal node of a three-input cone. |
| Locate a fault from a failing scan response | A bitwise comparison points to the injected failing scan position. |

This is a small fault model. Scan position identifies where a mismatch
was observed. Physical diagnosis can require more patterns and observations.

## Build an on-chip logic analyzer

Start with the stream FIFO and SPI register lessons.

| Milestone | Evidence |
| --- | --- |
| Capture into a ring buffer | Eight samples stay in chronological order after the pointer wraps. |
| Trigger on a protocol event | A masked trigger ignores an unrelated payload and latches on the intended event. |
| Preserve pre-trigger samples | An eight-sample record keeps four earlier samples, the trigger sample and three later samples. |
| Decode a failed transaction | The captured ready/valid history identifies the withdrawn word and leaves the completed transactions unflagged. |

## Build and protect a memory

Start with **Implement byte-enabled registers**.

| Milestone | Evidence |
| --- | --- |
| Define read-during-write behavior | A same-address collision returns the old word, followed by the new word on the next read. |
| Add byte writes | The untouched byte and neighboring word retain their content. |
| Detect and correct a bit error | All 13 single faults are corrected and all 78 double faults are flagged for the reference word. |
| Test the memory from inside the chip | A two-background destructive test checks healthy storage and reports the first failing address. |

The decoder demonstrates single-error correction and double-error
detection. The memory self-test uses an explicit fault input so its diagnosis
can be checked against the intended location.

## Build a tiny programmable controller

Start with the pipelining and byte-enabled register lessons.

| Milestone | Evidence |
| --- | --- |
| Define six instructions | LDI, ADDI, XORI, JNZ, OUT and HALT have a consistent encoding. An invalid opcode traps without advancing PC. |
| Build a datapath | The arithmetic bench checks sign extension and the retained accumulator. |
| Add branches and memory-mapped I/O | JNZ takes and falls through in the right cases. OUT raises a one-cycle strobe with an address and data. |
| Run a program against a reference model | The bench checks instruction state and reads back 7 at both 0x10 and 0x14 through the earlier byte-enabled register design. |

## Reduce switching in a digital block

Start with the clock-enable and ready/valid lessons.

| Milestone | Evidence |
| --- | --- |
| Measure baseline toggle activity | A bitwise transition counter agrees with all 256 reference input comparisons. |
| Isolate idle datapath inputs | The operand stays at zero on idle cycles and produces the expected active result. |
| Add a clock enable | The output register holds across idle cycles and resumes correctly. |
| Verify unchanged behavior and compare activity | An unchanged reference result accompanies a reduction in operand toggles for the same 32-cycle stimulus. |

Toggle counts describe switching at selected RTL signals. Silicon power
also depends on implementation, capacitance, clock distribution and workload.

## Bring up a chip

Start with **A verified serial transmitter**.

| Milestone | Evidence |
| --- | --- |
| Check rails and reset in order | Reset releases after the core rail, I/O rail and clock are stable. |
| Verify the clock and ID register | An 8 MHz reference, read-only ID and UART bit rate establish a usable digital baseline. |
| Run internal and external loopback | Both loopback boundaries return the four sent bytes after routing the pad. |
| Triage a captured failure | A teaching capture narrows the issue toward the external receive path after the core checks pass. |

These are reproducible bench-style records from the teaching fixture.
The final diagnosis distinguishes the listed candidates and asks for a
follow-up measurement to isolate the physical cause.

## Control a plant with fixed-point RTL

Start with **Fixed-point arithmetic and valid data** and
**LC filters and Bode plots**.

| Milestone | Evidence |
| --- | --- |
| Model a heater or motor | Fit a first-order heater model to three recorded step samples. |
| Tune a sampled PI controller | Meet tracking, disturbance-recovery and overshoot limits at a 10 ms sample interval. |
| Add saturation and anti-windup | Compare recovery with and without conditional integration during actuator saturation. |
| Compare fixed-point and floating-point responses | A Q10 RTL PI kernel follows a real-valued reference on saturated, signed and recovery inputs. |

The final experiment compares the controller's command. The earlier
discrete-time model shows the resulting plant response.

## Track clock jitter through a signal chain

Start with **Measure SAR ADC dynamic performance**.

| Milestone | Evidence |
| --- | --- |
| Separate period jitter from long-term drift | Extract the mean clock error from timestamps with a periodic component. |
| Measure jitter from edge timestamps | Calculate RMS period jitter from mean-removed adjacent-edge spacing. |
| Sample the same tone with jitter | Measure jitter-only SNR for a low and a high coherent tone using the same time-offset sequence. |
| Allocate a clock-jitter budget | Combine the clock and ADC aperture terms and meet 53 dB at 20 MHz. |

## Find the image in an RF receiver

Start with **Match a load with two reactances**.

| Milestone | Evidence |
| --- | --- |
| Mix a tone to an intermediate frequency | Translate 110 MHz to 10 MHz with a low-side LO. |
| Identify the image frequency | Locate the input on the opposite side of the LO that maps to the same real IF. |
| Reject the image with quadrature mixing | Map the wanted and image tones to opposite signed IFs and retain the wanted band. |
| Measure rejection with I/Q mismatch | Find a gain and phase mismatch pair that preserves 36 dB rejection. |

## Debug the package and board connection

Start with **Quiet a noisy neighbor**.

| Milestone | Evidence |
| --- | --- |
| Model a bond wire and pad | Estimate inductance and the resonance of a bond-and-pad model. |
| Measure ringing on a fast edge | Read the calculated overshoot and rise time of an unterminated edge. |
| Tune source termination | Reduce overshoot and meet both edge speed and 2% settling requirements. |
| Diagnose a poor return path | Use the same edge-current assumption to compare shared return inductance and bounce. |

The package calculations use lumped series inductance, source resistance
and pad capacitance. The return calculation uses the declared current
step and does not model a distributed package.
