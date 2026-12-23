# IC Design Studio · Parallel tasks

**Start six agents together.** Give each one a different ID from the first table, the same reviewed `experimental` SHA and a separate checkout. Each ID links to a self-contained assignment with its write scope, starting code, tests, failure cases and handoff.

**Goal for 2027** · Make two SKY130A workflows faster to complete correctly. Follow an amplifier margin back to the responsible net and verify an edit. Find and repair a spacing error or open circuit and verify the result. Keep the UART handoff moving independently.

## First six assignments

| Worker | Start here | Next work on this track |
| --- | --- | --- |
| S · Schematic and hierarchy | [S1 · Resolve repeated nets](tasks/S1.md) | [S2 · Navigate an occurrence](tasks/S2.md) |
| L · Layout and routing | [L1 · Build two controlled faults](tasks/L1.md) | [L2 · Preview](tasks/L2.md) → [L3 · Apply and undo](tasks/L3.md) |
| A · Analog simulation and extraction | [A1 · Identify capacitor endpoints](tasks/A1.md) | [A2 · Inspect](tasks/A2.md) → [A3 · Compare and edit](tasks/A3.md) → [A4 · Verify](tasks/A4.md) |
| V · Physical verification | [V1 · Map DRC and LVS findings](tasks/V1.md) | [V2 · Navigate findings](tasks/V2.md) → [V3 · Recheck repairs](tasks/V3.md) |
| D · Digital and handoff | [D1 · Resolve UART timing stages](tasks/D1.md) | [D2 · Bind placements](tasks/D2.md) → [D3 · Inspect](tasks/D3.md). [D4 · Shuttle profile](tasks/D4.md) can start after D1. |
| R · Integration and benchmarking | [R1 · Score paired trials](tasks/R1.md) | [R2 · Prepare trials](tasks/R2.md) → [R3 · Integrate](tasks/R3.md) |

**In parallel, the project owner starts [H1 · Release qualification](tasks/H1.md) and [H2 · Licensed access](tasks/H2.md).** Neither requires completion of the six coding tasks. Reserve one integrator for shared files and merges. On limited capacity, finish the release and one verified layout repair before expanding scope.

## Copy into each agent session

Replace ID and SHA. For example, the first assignment uses `tasks/S1.md` and branch `task/S1`.

```text
Work on IC Design Studio task ID from experimental at SHA.
Read AGENTS.md, TASKS.md, tasks/PROTOCOL.md and tasks/ID.md.
Use an isolated checkout on task/ID. Check predecessor evidence before coding.
Implement only this brief in its listed paths. Reproduce the original gap, add
the negative test, run the checks and commit locally. Preserve existing gates.
Do not edit shared trackers, merge, publish, dispatch paid jobs or submit designs.
Return the protocol handoff with the result SHA, proof, remaining blockers and
unlocked IDs. If prerequisites are missing, report the exact missing input.
```

## How to schedule

Use [the working agreement](tasks/PROTOCOL.md) for worktrees, interfaces, benchmark rules and the [handoff format](tasks/PROTOCOL.md#handoff-and-integration). Track live ownership in the coordinating session or PRs. Keep this file as the routing map. Each task can start once **all** listed predecessors have usable results in its base or handoff. These stretch targets assume a full-time developer with AI assistance, about eight hours of IC design review a week, two native test hosts and access to a licensed partner. Reassess on 15 January. Dates do not establish completion.

- **First 90 days** · Start 14 December 2026. Aim to qualify the corrected candidate by 15 January, connect both editors in February and compare with open tools by 12 March.
- **Commercial comparison** · Aim for a licensed trial by 11 June, a first measured 25% lead by 10 September and replication by 10 December. Use six participants, two designs per task and the [quality and timing criteria](tasks/PROTOCOL.md#benchmark-contract).
- **Shuttle** · Preserve SKY26e as historical evidence. Verify the [current schedule](https://tinytapeout.com/chips/) before committing to any slot. The submission owner controls live actions.

## Implementation after the first six

| Task | Assignment | Requires | Target |
| --- | --- | --- | --- |
| [S2](tasks/S2.md) | Navigate an exact occurrence in the editor | [S1](tasks/S1.md) | 5 Feb 2027 |
| [L2](tasks/L2.md) | Preview a scoped layout repair | [L1](tasks/L1.md), [V1](tasks/V1.md) | 5 Feb 2027 |
| [A2](tasks/A2.md) | Show both capacitor endpoints in saved layout | [S1](tasks/S1.md), [A1](tasks/A1.md) | 5 Feb 2027 |
| [V2](tasks/V2.md) | Navigate from a real finding to the right revision | [V1](tasks/V1.md), [L1](tasks/L1.md) | 5 Feb 2027 |
| [D2](tasks/D2.md) | Retain a placement map from the routed build | [D1](tasks/D1.md) | 5 Feb 2027 |
| [R2](tasks/R2.md) | Prepare blind trials and capture baselines | [R1](tasks/R1.md) | 5 Feb 2027 |
| [L3](tasks/L3.md) | Apply, undo and recheck a layout repair | [L2](tasks/L2.md), [V2](tasks/V2.md) | 19 Feb 2027 |
| [A3](tasks/A3.md) | Follow the worst margin through a reversible edit | [A2](tasks/A2.md), [S2](tasks/S2.md) | 19 Feb 2027 |
| [D3](tasks/D3.md) | Navigate a UART stage to an exact placement | [D2](tasks/D2.md) | 19 Feb 2027 |
| [A4](tasks/A4.md) | Verify all 108 amplifier cases and a second design | [A3](tasks/A3.md) | 26 Feb 2027 |
| [V3](tasks/V3.md) | Verify repaired geometry with independent tools | [L3](tasks/L3.md) | 26 Feb 2027 |
| [D4](tasks/D4.md) | Prepare a current SKY shuttle profile | [D1](tasks/D1.md) | 2 Apr 2027 |

## Operator decisions and external inputs

| Task | Assignment | Requires | Target |
| --- | --- | --- | --- |
| [H1](tasks/H1.md) | Qualify the corrected desktop candidate | Release operator | 18 Dec 2026 review, 15 Jan 2027 candidate |
| [H2](tasks/H2.md) | Arrange an independent licensed comparison | Partner coordinator | Start 14 Dec 2026, confirm by 2 Apr 2027 |
| [H3](tasks/H3.md) | Verify and review the exact UART submission | [D4](tasks/D4.md), [H1](tasks/H1.md) | May or September 2027, provisional |

## Integration and comparison

| Task | Assignment | Requires | Target |
| --- | --- | --- | --- |
| [R3](tasks/R3.md) | Integrate and test the two desktop workflows | [R2](tasks/R2.md), [A4](tasks/A4.md), [V3](tasks/V3.md), [H1](tasks/H1.md) | 5 Mar 2027 |
| [R4](tasks/R4.md) | Run the open-source pilot | [R3](tasks/R3.md) | 12 Mar 2027 |
| [R5](tasks/R5.md) | Measure licensed Cadence parity | [R4](tasks/R4.md), [H2](tasks/H2.md) | 11 Jun 2027 |
| [R6](tasks/R6.md) | Remove the largest measured delay | [R4](tasks/R4.md) | 10 Sep 2027 |
| [R7](tasks/R7.md) | Replicate the lead across two releases | [R5](tasks/R5.md), [R6](tasks/R6.md) | 22 Oct and 10 Dec 2027 |

## Conditional expansion

| Task | Assignment | Requires | Target |
| --- | --- | --- | --- |
| [E1](tasks/E1.md) | Extend to a complete small analog block | [R4](tasks/R4.md) | First half of 2028 |
| [E2](tasks/E2.md) | Expand digital scale and mixed-signal coverage | [E1](tasks/E1.md), [D3](tasks/D3.md) | Second half of 2028 |

## Shared ownership

Only the integrator reconciles [qualification progress](docs/QUALIFICATION_PROGRESS.md), [feature inventory](FEATURES_TO_ADD.md), [process coverage](docs/qualification/pdk-matrix.json), release/version files, CI workflows and this task map. A worker who needs a shared change returns its exact rationale and proposed patch for separate assignment. Preserve [repository priorities](AGENTS.md) and [release requirements](docs/PUBLIC_RELEASE_TARGETS.md). Keep actual results separate from forecasts.
