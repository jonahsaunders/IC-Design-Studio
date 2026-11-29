# Student Hub design sequences

Choose **Student Hub → Learning paths** to open one of the three Digital
sequences. Each path shows its prerequisites and carries the previous
checkpoint into the next guide. In a check step, use **Results** to inspect an
available lesson run and **Check this step** to save the evidence. Complete the
reflection to unlock the next lesson.

## Streaming and clock crossings

Start after **Align data and valid through a pipeline**. A transfer takes
place at a rising edge with both valid and ready asserted. Follow that
contract through a stall, a queue, a shared output and a second clock.

| Lesson | Exercise | Evidence |
| --- | --- | --- |
| Hold stream data under backpressure | Repair the ready expression in a one-entry buffer. | The accepted byte stays stable during a stall and can be replaced on the edge that consumes it. |
| Queue a stream in a four-entry FIFO | Apply the same handshake to separate pointers and an occupancy counter. | Ordered output through a full queue, simultaneous transfer, pointer wrap and reset. |
| Arbitrate two streams fairly | Treat each request as a FIFO's head-valid signal. Repair the round-robin choice and preserve the held grant. | One accepted grant per transfer, alternating priority under contention and a stable grant during a stall. |
| Transfer an event between two clocks | Complete a request/acknowledge toggle bridge. | Eight accepted events produce eight one-cycle destination pulses across two clock ratios. Trace both two-register synchronizers and state the common-reset assumption in the reflection. |

## Register maps and interrupts

Start after **Truth tables and combinational RTL**. The second starter
includes the repaired decoder, and the third includes both earlier modules.
The event bridge from the streaming path is the prerequisite for reasoning
about an interrupt from a different clock domain.

| Lesson | Exercise | Evidence |
| --- | --- | --- |
| Decode a memory-mapped address | Decode word addresses 0x10 and 0x14. | Exhaustive tests for both valid states and all 256 addresses, including misaligned aliases. |
| Implement byte-enabled registers | Use the decoder to drive a 16-bit control word and threshold word. | High- and low-byte updates preserve the other lane. Idle, invalid and zero-strobe writes preserve both words. |
| Build a write-one-to-clear interrupt register | Add a status word at 0x18 and define event priority. | Readback, byte-qualified clears, IRQ assertion and a new hardware event coincident with a software clear. |

## UART from RTL to routed timing

Start after **A verified serial transmitter**. All three lessons share the
same editable UART project. Set up the Digital engines and choose **SKY130
HD** under **Design setup**. Keep the original UART RTL and testbench.
Use the Digital results panes for the implementation and timing reports.

1. **Map a UART and prove it still works.** Run the Icarus simulation and
   mapped synthesis. Select the mapped result, enable **Pin selected upstream
   run**, and run equivalence. Inspect the mapped cell count and the proof
   partitions. The qualification guide describes the same production
   [deliberately altered register test](DIGITAL_PLATFORM_QUALIFICATION.md#uart-and-hierarchical-apb-acceptance).
2. **Constrain a UART and read its worst timing path.** The starter omits
   the output budget. Restore the third line in the constraint source, apply
   sources, and run **Timing** using the mapped result. The checkpoint
   accepts a complete pre-layout report with negative slack so that it can
   serve as the baseline. Record the startpoint, endpoint and slack for
   both worst paths.

   ```tcl
   create_clock -name core_clk -period 10 [get_ports clk]
   set_input_delay 1 -clock core_clk [get_ports {reset send data*}]
   set_output_delay 1 -clock core_clk [get_ports {tx busy}]
   ```

3. **Close UART timing after routing.** Run to GDS. Pin the Finish result
   as upstream for both **Timing** and **Equivalence**. The checkpoint
   compares the current baseline against routed SPEF and requires passing
   extracted timing and physical-netlist equivalence from that Finish run.
   Use the physical view to find the routed path.

See the [Digital flow guide](DIGITAL_FLOW.md#a-block-from-rtl-to-layout) for
tool setup, compatible captured runs and the distinction between block
implementation evidence and tapeout acceptance.

## Measure SAR ADC dynamic performance

In the **Mixed Signal** world, complete **Repair a timing failure** and
**Characterize an ADC with a ramp** first. Run the two cases of the four-bit
SAR sample-and-hold using native ngspice. Each rate uses one transient.
Both records sample 16 times with the tone at bin 3. The sine phase at
each sample index stays fixed while the available tracking time changes.
An ideal four-bit binary search quantizes the extracted held voltages with
a 1.8 V reference. This exercise isolates acquisition and quantization.
DAC settling and RTL comparison timing are covered in **Repair a timing failure**.

Compare the held voltages and the two code records.
Subtract the mean before computing the one-sided spectrum. Compute SNDR
using bin 3 for signal power and every other non-DC bin for residual power.
Convert to ENOB with $$\mathrm{ENOB}=(\mathrm{SNDR}_{\mathrm{dB}}-1.76)/6.02$$.
This short coherent record characterizes the teaching model under the two
captured clock settings.

## Find the PVT corner that limits an amplifier

In **Analog design projects**, finish the two-stage op-amp lesson first.
The starter has two reduced 17 µm square Miller capacitors. Select CC1 and
CC2 in the core and change their model dimensions. The guided solution
starts with 22 µm square dimensions.

Run the PVT comparison. Studio uses the existing SKY130 AC loop bench for
both the reduced-compensation case and your design at three declared
conditions.

| Model corner | Supply | Temperature |
| --- | ---: | ---: |
| Nominal | 1.80 V | 27 °C |
| Slow | 1.62 V | 85 °C |
| Fast | 1.80 V | 85 °C |

Compare the two designs at the weakest baseline condition using the first
falling unity crossing. Explain what happened to phase margin, unity-gain
frequency and the 45° design target. The checkpoint saves all six outcomes,
including cases that miss the target.
