# VGA Arcade in Student Hub

Open **Student Hub → Play VGA Arcade** and choose a game to open a finished
editable copy in the VGA Playground. To build one yourself, choose its
series under **Learning paths** after the final Beacon Run lesson. Each
series shares a project across four milestones. Save your project after
each repair to keep it for the next milestone.

## Controls

Enable **Gamepad** in the Playground and focus the display. Use the arrow
keys for direction, **A** for Action, and **T** for the Gamepad Start button.
The on-screen pad also works. For Twin Lift, **L** and **R** move the second
lift. A second Gamepad PMOD controller can use its up and down buttons.
Echo Garden uses **L** to enable its cue tone while held. Turn on the
Playground audio separately if you want to hear it.

With Gamepad disabled, the games also accept the direct input toggles.

| Bit | Control |
| --- | --- |
| 0 / 1 | Left / right |
| 2 / 3 | Up / down |
| 4 | Action or replay |
| 5 | Restart. Release to play. |
| 6 / 7 | Twin Lift B up / down. Echo Garden audio enable on bit 6. |

The renderer shows a score strip above the playfield and a green frame
when the game is won. The explicit Gamepad stream takes precedence over
direct input while valid frames arrive.

## Switchyard Signals

Use left for the upper exit and right for the lower exit. Route the red
train to the upper station and the blue train to the lower one. The
bridge admits one train at a time. Once admitted, its destination is
latched until it leaves the junction. Make four correct deliveries.

| Milestone | Check |
| --- | --- |
| Draw a track tile map | Both rail rows and station colors match their tile coordinates. |
| Move trains along their tracks | A game tick advances one tile. |
| Latch a route at the switch | A route change after admission leaves that train's exit intact. |
| Reserve the track and score deliveries | Simultaneous requests get one grant, and simultaneous correct arrivals saturate the score once. |

## Mirror Relay

Move the cursor with the arrows and press Action on a mirror to rotate
it. Press Action on an empty tile to fire. The source at the left shoots
east. A splitter in the upper row can send a branch to the upper
receiver while the main pulse reaches the lower receiver. Score a
synchronized pair of arrivals.

| Milestone | Check |
| --- | --- |
| Draw mirrors, emitters and receivers | The source and splitter render at the declared coordinates. |
| Trace a pulse through a mirror | A slash mirror turns an eastbound pulse north. |
| Add a splitter and two receivers | Both paths arrive inside one scoring window. |
| Stop loops and count arrivals once | A revisit or age limit stops the ray, and duplicate arrival leaves the receiver mask unchanged. |

## Tide Gates

Use up or down to select the open sluice. Fill both reservoirs with five
parcels before the tide meter reaches the end. Parcels move along the
channels on each game tick. Both inlet rows are register-backed packed
storage in this fixture.

| Milestone | Check |
| --- | --- |
| Store and draw water on a tile grid | Both source cells contain seven parcels and the rendered level agrees. |
| Update water one tick at a time | The update debits and credits neighboring cells without changing total volume. |
| Drive sluices and honor reservoir capacity | A closed gate blocks flow and a full reservoir cannot receive an eighth parcel. |
| Complete a level before high tide | Both reservoirs must pass the target, all parcels are conserved, and the win freezes the level. |

## Orbital Salvage

Hold a direction to accelerate the tug. Use the opposite direction to
trim velocity. Approach the amber cargo and press Action when both
position and speed match. Tow it to the green base. Deliver three loads.

| Milestone | Check |
| --- | --- |
| Add fixed-point flight controls | Velocity and sub-tile position accumulate separately. |
| Draw the tug, cargo and base | Render the objects at the coarse coordinates taken from fractional state. |
| Match distance and closing speed | Reject a fast overlap and accept a slow aligned pass. |
| Tow cargo home and score once | Clear attachment at delivery and spawn a new cargo target. |

## Lantern Rescue

Move with the arrows. Action toggles the lantern. Point the beam at a
robot to reveal it and walk onto its tile to pick it up. Bring each
robot to the green hatch, which recharges the battery. Turn the beam
off while returning along a known path.

| Milestone | Check |
| --- | --- |
| Draw a dark map with a clear hatch | Walls and the player stay recognizable in the dark. |
| Render a directional lantern beam | Test a forward tile, a tile behind the player, and a blocked tile. |
| Reveal robots inside the beam | Illumination latches a discovery and changes the robot's displayed tile. |
| Budget battery and evacuate robots | The lamp drains away from the hatch; returned cargo recharges and scores once. |

## Color Foundry

Left and right select the color of the order bin. Send each part to
its matching bin. Press Action to mix the pair at the center station.
The amber marker shows the mixing area. A red indicator at the right
marks a jam. Change the bin to clear it. Ship six parts.

| Milestone | Check |
| --- | --- |
| Render a moving conveyor | A known part appears in its intended screen slot. |
| Spawn parts with repeatable sequences | Replaying the same inputs after restart reproduces the sequence. |
| Combine parts and select an order bin | Combining takes the union of pigments and consumes exactly one part. |
| Handle jams and account for every part | After a stall and release, spawned parts equal shipped, merged and still in flight. |

## Twin Lift

Lift A carries cargo from the bottom. Use up and down for lift A and
L/R or the second controller for lift B. Align both lifts at the gray
bridge and press Action to hand off the cargo. Deliver it to the green
dock at the top and return A for the next load. Deliver three loads.

| Milestone | Check |
| --- | --- |
| Synchronize both lift controllers | A serial frame maps both controllers and second-player movement leaves A still. |
| Move lifts independently on their tracks | Both lifts move on the same tick and respect their endpoint bounds. |
| Transfer cargo at the shared bridge | One cargo token changes ownership only at alignment on an action edge. |
| Verify deliveries during simultaneous input | Holding a lift at the dock gives one point and one new cargo can load at the other end. |

## Echo Garden

Watch the four pad flashes from left to right, corresponding to the
left, right, up and down input keys. After the sequence ends, press the
matching pad once for each note when the beat strip turns green. The
feedback strip shows amber for early, green for accepted, red for late,
and magenta for the wrong pad. Action replays the pattern at any time.

| Milestone | Check |
| --- | --- |
| Generate frame-synchronized cues | The cue pad changes at the declared phase boundary. |
| Capture button timing once per press | A held key cannot be counted as several responses. |
| Grade early, on-time and late inputs | Cover both inclusive window endpoints and their adjacent early and late ticks. |
| Replay a pattern with optional audio | Restart score and sequence state while keeping audio independently controlled. |

## Use the short bench and the full preview

**Run lesson** runs a small SystemVerilog bench. It samples VGA outputs at
sync boundaries, checks a serialized Gamepad frame, and drives game ticks
for the four independent scenarios. It emits a separate verdict for
each milestone. **Check this step** saves evidence only for the matching
passing verdict from the unchanged reference bench. **Open VGA Playground**
runs the visible raster with your editable game. Use the preview to check
readability, control timing and how the game feels.
