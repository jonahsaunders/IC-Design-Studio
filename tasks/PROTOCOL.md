# Working on one Studio task

[Task index](../TASKS.md) · [Repository instructions](../AGENTS.md) · [Development setup](../CONTRIBUTING.md) · [Source checks](../docs/CI_FEEDBACK.md)

## Before editing

1. The coordinator assigns one ID to one worker and gives it the base SHA and any prerequisite handoffs. The assignment list belongs in the coordinating session or project board. Check open PRs for the ID. A local branch alone cannot reserve work across machines.
2. Use a fresh clone or a separate worktree for each simultaneous assignment. Use the same reviewed base for siblings. For a downstream task use a commit that contains every required change and obtain any required operator evidence. A planned date never clears a dependency.
3. Read the task's write list. Other paths are read-only for that assignment. New tests and fixtures have unique names. Use a private build directory, Qt settings, temporary files and output paths. Do not run two desktop drivers against the same interactive session or share a writable PDK installation.
4. Reproduce the gap before editing. If the selected base already solves it, add only a missing regression or return the existing proof. Ask the coordinator to allocate any new path or cross-cutting fix first. Keep the original tests, acceptance requirements and timeouts intact.

For example, from a clean parent checkout after fetching the assigned base, create one worktree for S1. Substitute the actual reviewed commit for SHA and change both instances of S1 for another task.

```sh
git fetch origin experimental
git worktree add -b task/S1 ../icstudio-S1 SHA
cd ../icstudio-S1
git rev-parse HEAD
```

If the branch or folder exists, check its owner. Never reset another worker's checkout. Work only on the assigned branch. Keep commits local unless publishing is authorized. For an authorized PR use `[S1] Resolve repeated nets` as the title pattern and target `experimental` unless the coordinator designated an integration branch.

## Interfaces between owners

Keep existing data structures and public entry points compatible. Agree the exact callable and one positive and negative example in the producer's handoff. These are requirements for the new work.

| Producer → consumer | Data the consumer needs | Missing or ambiguous input |
| --- | --- | --- |
| S1 → S2, A2 | Saved project and root, ordered instance IDs, array member indices, cell and local net. Return matching native IDs and resolution state. | Keep alternatives separate. Clear any previous exact selection. |
| A1 → A2 → A3 | Verified extraction digest, subcircuit and endpoint pair, fF, available mapping evidence. Carry the selected run, bench, condition and design through navigation. | Show the limitation. Never infer a path from a repeated name or infer causation from capacitance rank. |
| L1 → L2, V2 | Independent clean, spacing and open copies plus expected fault locations in test data. | Keep the original immutable. Exclude answer keys from production and blind trials. |
| V1 → V2, L2 → L3 | Report source, design hash, rule or mismatch, cell, object candidates, net and box with units when present. A repair preview also carries the reviewed source identity and geometry delta. | Keep the original report visible. Reject stale edits and require selection where several objects qualify. |
| D1 → D2 → D3 | Build identity, full instance path, terminal, master, coordinates, units and independent stream check. D4 owns profile changes. | Keep candidate boxes labeled as approximate. Location data cannot approve an export. |
| R1 → R2 → R4, R5, R7 | Anonymized attempts, exact builds, trial protocol, comparable conditions and per-job results. | Mark absent evidence or access as blocked. Never synthesize participant outcomes. |

## Benchmark contract

Use two separate jobs. For the amplifier, start from a saved test plan and finish with a verified, reopened change to the worst margin. For layout, start with an unseen spacing error or open and finish with a repaired, reopened design and fresh DRC and LVS. Time through the required rechecks. Measure installation and setup separately.

- Freeze versions, hardware, input hashes, corner sets, tolerances, cache state, allowed help and timeout before testing. Use equivalent authorized inputs. Separate interface-only comparisons when processes differ.
- For each attempt retain release, job, anonymous participant, matched design pair and variant, tool and version, package or build digest, order, conditions, seconds, outcome, assistance, quality checks and evidence reference. Keep private material off GitHub. Use synthetic data only for scorer tests.
- Pair by release, job, participant and matched design pair. Require one Studio and one reference attempt per pair. Use six participants familiar with both tools and two pairs per participant for each job. Alternate tool order. Record failures, requests for help and timeouts in the denominator.
- Require all engineering checks, detection of every seeded fault, no false pass and no lost edit. For parity require at least 11 of 12 unassisted completions, at least as many as the comparator and a median paired Studio/reference elapsed-time ratio of at most 1.10. Use pairs where both succeeded unaided. Report pair count and spread.
- For a 25% lead require the same correctness and completion gates and a ratio at or below 0.75 for each claimed job on two releases with fresh designs and independent evaluators. These are proposed small-pilot thresholds. Restrict claims to the measured scope.

## Handoff and integration

Run the checks on the task page from the repository root with Python 3.12 and the documented dependencies. Run relevant focused source feedback before integration. Follow the CI guide for native Windows junction checks and Linux storage in WSL. For a new driver, include its actual invocation and required inputs. CLI help only confirms argument handling. Never treat a queue, replay or fixture as an installed or real-engine pass.

Return this compact record in the task response or authorized PR. Do not have every worker edit the same checklist.

```text
Task ID / owner / branch / base SHA / result SHA
Ready for review, blocked or verified / prerequisites and their SHAs
Changed paths / interface example for the next owner
Commands / inputs / versions / expected and observed results
Negative control / failures / skips / artifact hashes or private locator
Affected qualification chunk / estimate and uncertainty / tracker note
Remaining blocker / next executable check / tasks this unlocks
```

The coordinator uses one integration checkout. Verify the patch is within scope, merge prerequisites before consumers, run focused regressions after each merge and run the combined source suite on the integrated SHA. Resource conflicts and shared-file changes are serialized by the coordinator. Keep feature branches out of a frozen release candidate. Requalify changed builds.

The integrator consolidates worker notes into [qualification progress](../docs/QUALIFICATION_PROGRESS.md) when evidence, priorities, blockers or forecasts change. Preserve the scope of each result and current uncertainty. Never overwrite another worker's evidence or increment estimates just because tasks closed. For status use one record per ID in the coordinator's session or board with owner, branch, base, state, evidence and next check.
