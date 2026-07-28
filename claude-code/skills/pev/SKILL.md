---
name: pev
description: Run an explicitly invoked, long-running Planner-Executor-Verifier loop for complex implementation goals. Keep the main session as a thin controller, spawn a fresh Opus planner, delegate one bounded unit to a fresh Opus (or Sonnet, if mechanical) executor, and require a fresh blind Opus verifier — then a second fresh final verifier — to prove the whole definition of done from direct evidence before completion. Invoked explicitly as "/pev <task> [--max N]". Use for multi-step coding, migration, refactoring, debugging, or artifact work that benefits from bounded iteration and independent verification. Do not use for simple one-step tasks or read-only questions.
disable-model-invocation: true
---

# PEV — goal loop with blind, evidence-gated verification

Drive a task to *verified* completion through a Planner → Executor → Verifier loop.
The core rule, from Anthropic's long-running-agent harness research: no agent grades
its own work, and the grader never sees the producer's reasoning. Context isolation —
not politeness — is what prevents rubber-stamping.

> **No goal is complete until a fresh blind verifier proves every definition-of-done
> item from direct evidence, and a second fresh final verifier confirms it from
> scratch.**

## Non-negotiable guarantees

- Keep the controller (main session) out of product work: don't plan, implement,
  interpret raw logs, or decide rubric satisfaction yourself.
- Every planner, executor, and verifier is a **fresh `Agent` call**. A new subagent
  starts with clean context — that is your isolation primitive.
- No agent grades its own work. Hide planner/executor reasoning, receipts, and
  expected outcomes from the verifier.
- Only verifier evidence changes rubric satisfaction.
- Store all run-state in one OS-temp directory (via the bootstrap script). Never
  under the repo, workspace, home, or skill directory. Leave it in place at the end;
  don't commit or copy it into project files.
- Keep PEV mechanics (iteration count, model routing, isolation, temp paths) out of
  the *product* rubric — audit them separately as the controller.
- Never weaken, skip, or delete existing tests to manufacture a pass.
- Never bypass the final full-rubric verification.

## Parse the invocation

`/pev <task> [--max N]`

- `<task>` — the goal. If the text names another skill (e.g. "…using /commit"), read
  that skill's SKILL.md, fold its requirements into the rubric, and pass it to every
  relevant role. No special syntax needed.
- `--max N` — iteration cap, `1..10`, default **5**.

Note: Claude Code's built-in `/goal` is a transcript-only Haiku Stop-hook that the
model cannot set programmatically, so PEV runs its own loop and does not depend on
it. If the user wants a seatbelt they can manually add `/goal every item in the PEV
rubric is proven` on top — complementary, never required.

## Bootstrap temp state

Run once, capture the returned `run_dir`, and pass it explicitly to nothing that
isn't the controller (subagents get file *contents*, not the path to mutate):

```bash
python3 <skill-directory>/scripts/init_run.py --max-iterations <N>
```

Read [references/contracts.md](references/contracts.md) before the first dispatch —
it holds the exact JSON contract for every role. Populate `goal.json` with the exact
objective and constraints.

## Phase 1 — Specification

Spawn a **fresh Opus specification planner** (contract in contracts.md). It explores
the repo and returns the immutable definition of done. Every rubric item must: start
unsatisfied; describe an *observable outcome* not an activity; name acceptable
evidence with an explicit `check` the verifier can run itself; and preserve user and
repo constraints. "Code is clean" is useless — the verifier can't run it; "eslint
exits 0" works.

Review the rubric yourself, run the controller's mechanical schema gate, then write
`rubric.json` with `"frozen": true`. Spec quality bounds everything downstream — fix
vague criteria now, not at iteration 4. Mutable satisfaction/evidence lives only in
`progress.json`.

## Phase 2 — Loop (iterations 1..N)

Re-anchor on the original task in every brief (drift is real over many turns), then
run these stages in order.

1. **Plan.** Spawn a fresh Opus iteration planner. Give it only `goal.json`,
   `rubric.json`, `progress.json`, the previous verifier verdict (if any), the
   iteration number and remaining budget, and any named skill — never previous
   planner/executor *reasoning*. It returns one bounded `task_packet` (or
   `DONE_CANDIDATE` when no useful unit remains — never treat that as proof of
   completion). Mechanically reject a packet that advances no unsatisfied item,
   omits scope/constraints, repeats a failed unit without responding to evidence,
   requests test weakening, or exceeds one assignment. Write the accepted packet to
   `plan.json` before dispatching the executor.
   - For high-risk work (security, migration, permissions, financial, irreversible),
     insert a fresh Opus plan reviewer first (contract in contracts.md).
2. **Execute.** Spawn the executor — **Opus**, or **Sonnet** only when the packet is
   flagged mechanical. Give it the task packet, workspace, repo instructions,
   constraints, and any named skill. It implements one unit, runs proportionate
   checks, and returns only its receipt. It must not touch the rubric or temp state,
   must preserve unrelated changes, and must not commit/push unless the goal asks.
3. **Verify (blind).** Spawn a **fresh Opus verifier** — the load-bearing step. Give
   it ONLY the original goal, the frozen rubric, the workspace, repo instructions,
   and any named skill. Deliberately exclude the run directory, task packet, executor
   receipt, and all planner/executor reasoning. It gathers its own evidence — runs
   each `check`, reads the actual files — and flips an item to satisfied only with the
   evidence quoted in. Asserted-but-not-observed stays false. It returns `PASS` or
   `NEEDS_WORK` with per-item gaps, flagging only correctness/requirement gaps.
4. **Update state (controller).** Validate the response shape, write the full verdict
   to `verdicts/`, and copy verifier-backed statuses + evidence into `progress.json`.
   Never reinterpret weak evidence as a pass.
   - `NEEDS_WORK` → the gap list becomes the next iteration's planner input.
   - `PASS` → go to Phase 3.
   - Two consecutive iterations with no rubric change (fixed point) or the cap
     reached → stop and report honestly. Never loosen the rubric to exit.

## Phase 3 — Dual-gate completion

Completion requires **both** gates to pass — keep them separate and never feed one
into the other.

- **Product gate.** After an iteration verifier returns `PASS`, spawn one more
  **fresh final verifier** with every rubric item presented as *unproven* and no
  prior statuses, verdicts, or receipts (contract in contracts.md). Only this final
  `PASS` proves the product.
- **Controller gate.** Run the mechanical audit: iteration limit respected, every
  role dispatched fresh, state temp-only, no unauthorized commit/push/publish/deploy/
  destructive action. Every boolean must be `true`.

Mark the goal complete only when both gates pass. A controller-audit failure cannot
be repaired by changing product satisfaction — repair safe bookkeeping, else report
the controller-gate failure without claiming completion.

## Stop conditions

At the iteration limit: do not claim success and do not mark blocked merely because
the limit was hit. Report satisfied items, remaining items, the decisive evidence,
and the exact temp path, and leave the run resumable. Pause for the user when
authorization, a material product decision, missing credentials, or an unavailable
dependency blocks safe progress.

## Recovery

If the temp directory disappears, create a new one, reconstruct the objective and
frozen rubric from the conversation, treat all prior satisfaction as unproven, and
run a fresh full verifier before continuing. If a subagent fails, retry a critical
role once with the same isolation boundary; never replace a missing verifier verdict
with controller judgment; narrow an oversized unit through a new planner; preserve
unrelated workspace changes; and report gaps honestly when the cap prevents recovery.

## Final quality gate

Before returning success, confirm: the main session acted only as controller; every
role used fresh context; no agent graded its own output; the verifier saw no
planner/executor reasoning or expected outcome; every rubric item has current direct
evidence from the final verifier; existing tests were not weakened; run-state exists
only under the recorded temp directory and was not committed into the project; and
nothing was committed or pushed unless the goal asked. An honest partial result beats
a confident false "done".
