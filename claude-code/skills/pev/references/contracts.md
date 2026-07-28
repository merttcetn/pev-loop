# PEV Contracts

Strict role boundaries. The controller (main session) owns every state file in the
run's OS-temp directory. P, E, and V subagents return compact JSON and never modify
canonical state. Each role is a **fresh `Agent` call** — in Claude Code a new
subagent always starts with its own clean context, so a new dispatch *is* the
isolation primitive. Never continue one role's session as another role, and never
pass one role's output into another role's brief except where stated below.

## Canonical state (controller-owned, in run_dir)

`goal.json`:

```json
{
  "schema_version": 1,
  "status": "active",
  "objective": "Exact user objective",
  "constraints": [],
  "requested_skills": [],
  "max_iterations": 5,
  "created_at": "RFC-3339 timestamp"
}
```

`rubric.json` — frozen after the specification pass:

```json
{
  "schema_version": 1,
  "frozen": true,
  "items": [
    {
      "id": "R1",
      "criterion": "Observable outcome",
      "initially_satisfied": false,
      "evidence_required": ["Direct inspection", "Named verification command"]
    }
  ]
}
```

`progress.json` — verifier-owned claims copied in by the controller:

```json
{
  "schema_version": 1,
  "iteration": 0,
  "status": "bootstrapping",
  "items": [
    {"id": "R1", "satisfied": false, "evidence": [], "last_verified_iteration": null}
  ],
  "last_verdict": null,
  "controller_audit": {
    "iteration_limit_respected": null,
    "fresh_role_contexts": null,
    "state_temp_only": null,
    "authorization_boundaries_preserved": null
  }
}
```

The product verifier owns only `items` and `last_verdict`. The controller fills
`controller_audit` from its own orchestration records. Never add PEV mechanics to
the product rubric.

## Specification Planner (Opus)

Give it the objective, constraints, workspace path, applicable repo instructions,
and any skill the task names. Let it inspect the repo. Require JSON only:

```json
{
  "rubric": [
    {
      "id": "R1",
      "criterion": "Observable, independently testable outcome",
      "initially_satisfied": false,
      "evidence_required": ["Specific evidence, e.g. 'npm test -- test/auth exits 0'"]
    }
  ],
  "risks": ["Material risk"],
  "assumptions": ["Necessary bounded assumption"],
  "questions": []
}
```

Reject criteria that merely say a file was edited, an agent attempted work, or a
command was run — a command's exit proves only what that command actually covers.
Reject product criteria about PEV's own iteration count, model choice, context
isolation, temp directory, or controller bookkeeping. Keep user-visible workspace
constraints (no commit, no push, unchanged tests, preserve unrelated work). If a
missing decision would materially change the product, put it in `questions` and
pause before implementation.

## Iteration Planner (Opus)

Require JSON only:

```json
{
  "status": "TASK_READY",
  "task_packet": {
    "work_unit": "One vertical, reviewable unit",
    "rubric_items_addressed": ["R1"],
    "owned_scope": ["path/or/component"],
    "required_behavior": ["Observable requirement"],
    "constraints": ["Boundary to preserve"],
    "suggested_checks": ["Proportionate check"],
    "executor_is_mechanical": false
  }
}
```

Set `executor_is_mechanical: true` only for renames/boilerplate/doc edits/fixed
command runs — that routes the executor to Sonnet. Allow this alternative only when
no useful implementation step remains:

```json
{"status": "DONE_CANDIDATE", "reason": "Why implementation appears exhausted"}
```

The controller validates structure and policy only; it does not judge technical
correctness. Reject a plan that addresses no unsatisfied rubric item, omits scope /
constraints / verification targets, repeats a failed unit without responding to
verifier evidence, requests test weakening, or exceeds one executor assignment.

## Plan Reviewer (Opus, high-risk work only)

For security, migration, permissions, financial, or irreversible work, insert one
fresh reviewer before execution. Give it the goal, rubric, and task packet — no
planner reasoning. Require JSON only:

```json
{"verdict": "APPROVE", "violations": [], "required_changes": []}
```

Use `REJECT` when the packet is unsafe, does not advance the rubric, weakens
validation, exceeds one work unit, or omits a material constraint.

## Executor (Opus; Sonnet if `executor_is_mechanical`)

Owns only its task packet's files. Tell it other work may exist and it must preserve
unrelated changes. Give it the task packet, workspace path, applicable repo
instructions, original constraints, and any named skill. Do NOT give it verifier
authority or let it touch the rubric or temp state. Require this receipt:

```json
{
  "status": "implemented",
  "owned_scope": ["path/or/component"],
  "changed_paths": ["path/file"],
  "checks_run": [{"command": "exact command", "exit_code": 0}],
  "remaining_risks": [],
  "blocked_by": []
}
```

This receipt is routing metadata, not verification evidence — never show it to the
verifier, never use it to mark a rubric item satisfied. Never modify, weaken, or
delete a test to obtain a pass; if a test is genuinely wrong, report it in
`blocked_by` and stop that unit. Route caches/logs/coverage to OS temp when
possible; otherwise remove only exact disposable paths of certain provenance. Do not
commit or push unless the goal explicitly requests it.

## Blind Verifier (fresh Opus)

The load-bearing role. Give it ONLY: the exact original goal, the frozen rubric,
the workspace/artifact, applicable repo instructions, user-mandated checks, and any
named skill. Do NOT give it the run directory, task packet, planner output, executor
receipt, implementation summary, expected result, or previous verdict rationale — a
verifier that reads the producer's framing inherits it and rationalizes the result.
It must form its own testing strategy. Require JSON only:

```json
{
  "verdict": "NEEDS_WORK",
  "rubric": [
    {
      "id": "R1",
      "satisfied": false,
      "evidence": [
        {"kind": "test|inspection|runtime|external", "source": "command/path/URL", "result": "What this directly proves"}
      ],
      "gaps": ["Specific missing or contradictory evidence"]
    }
  ],
  "test_integrity": {"preserved": true, "concerns": []},
  "next_requirements": ["Outcome still required"]
}
```

Use `PASS` only when every item is satisfied with direct evidence and test integrity
holds. Missing, indirect, stale, or ambiguous evidence means `NEEDS_WORK`. Flag only
correctness and requirement gaps — "no gaps" is an acceptable answer; a reviewer told
to always find something invents scope creep.

## Final Verifier (fresh Opus, after an iteration verifier returns PASS)

A separate fresh verifier. Do NOT give it `progress.json`, prior verdicts, plan
packets, executor receipts, or any satisfaction claim. Give it the exact original
goal, the frozen rubric with every item presented as unproven, the current
workspace, repo instructions, user-required checks, and any named skill. Require the
same Blind Verifier contract. Only this final `PASS` permits successful completion.

## Controller Audit (main session, after final PASS)

Evaluate these mechanical fields from your own orchestration records, without product
reasoning:

```json
{
  "iteration_limit_respected": true,
  "fresh_role_contexts": true,
  "state_temp_only": true,
  "authorization_boundaries_preserved": true,
  "evidence": ["Dispatch summary, state paths, counters, external-action records"],
  "violations": []
}
```

Every boolean must be `true`. A controller-audit failure cannot be repaired by
changing product rubric satisfaction. Repair only safe, exact bookkeeping; otherwise
stop without claiming completion.

## Model policy (Claude Code)

| Role | Model |
|---|---|
| Controller | the main session (routes, integrates, audits — never does product work) |
| Specification planner | `opus` |
| Iteration planner | `opus` |
| Plan reviewer (high-risk only) | `opus` |
| Executor | `opus`; `sonnet` only when `executor_is_mechanical` |
| Verifier / Final verifier | `opus`, always fresh |

Always set `model` explicitly on every `Agent` call — never omit-and-inherit, which
silently clones the main-tier model and burns budget. Never use Haiku for any role.
Never sacrifice context isolation to obtain a preferred model.
