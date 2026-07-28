# PEV Contracts

Use these contracts as strict role boundaries. Keep the controller's copies in the run's OS temp directory. Do not let P, E, or V agents modify canonical state.

## Canonical state

`goal.json`:

```json
{
  "schema_version": 1,
  "status": "active",
  "objective": "Exact user objective",
  "constraints": [],
  "requested_skills": [],
  "max_iterations": 6,
  "created_at": "RFC-3339 timestamp"
}
```

`rubric.json` is frozen after the specification pass:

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

`progress.json` contains verifier-owned claims copied by the controller:

```json
{
  "schema_version": 1,
  "iteration": 0,
  "status": "bootstrapping",
  "items": [
    {
      "id": "R1",
      "satisfied": false,
      "evidence": [],
      "last_verified_iteration": null
    }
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

The product verifier owns only `items` and `last_verdict`. The controller fills `controller_audit` from machine-checkable orchestration records. Do not add PEV mechanics to the product rubric.

## Specification Planner

Give the initial fresh planner the objective, constraints, workspace path, applicable repository instructions, and requested skills. Require JSON only:

```json
{
  "rubric": [
    {
      "id": "R1",
      "criterion": "Observable, independently testable outcome",
      "initially_satisfied": false,
      "evidence_required": ["Specific evidence"]
    }
  ],
  "risks": ["Material risk"],
  "assumptions": ["Necessary bounded assumption"],
  "questions": []
}
```

Reject criteria that merely say a file was edited, an agent attempted work, or a command was run. A command's successful exit proves only the behavior that command actually covers.

Reject product criteria about PEV's own iteration count, model choice, context isolation, temp directory, state-file completion, or controller bookkeeping. The controller audits those mechanics separately. Retain user-visible workspace constraints such as no commit, no push, unchanged tests, and preservation of unrelated work.

If a missing decision would materially change the product, require it in `questions` and pause before implementation.

## Iteration Planner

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
    "executor_effort": "low"
  }
}
```

Allow this alternative only when no useful implementation step remains:

```json
{
  "status": "DONE_CANDIDATE",
  "reason": "Why implementation appears exhausted"
}
```

The controller validates structure and policy only. It must not decide whether the plan is technically correct. Use an optional fresh plan reviewer for high-risk work.

## Plan Reviewer

Require JSON only:

```json
{
  "verdict": "APPROVE",
  "violations": [],
  "required_changes": []
}
```

Use `REJECT` when the task packet is unsafe, does not advance the rubric, weakens validation, exceeds one work unit, or omits a material constraint.

## Executor

The executor owns only its task packet. Require this compact final response:

```json
{
  "status": "implemented",
  "owned_scope": ["path/or/component"],
  "changed_paths": ["path/file"],
  "checks_run": [
    {
      "command": "exact command",
      "exit_code": 0
    }
  ],
  "remaining_risks": [],
  "blocked_by": []
}
```

This receipt is routing metadata, not verification evidence. Never show it to the verifier and never use it to mark a rubric item satisfied.

Require `changed_paths` to include incidental generated artifacts. Route caches, logs, coverage output, and other disposable command output to OS temp storage when possible. Before returning, remove only exact disposable paths created by the assignment whose provenance is certain.

## Blind Verifier

Give the verifier the original goal, frozen rubric definitions, product/workspace, repository instructions, and user-required checks. Explicitly say that it must form its own testing strategy. Do not provide the controller's run directory or any internal state file. If verification needs scratch space, create a separate OS temp directory for that verifier.

Require JSON only:

```json
{
  "verdict": "NEEDS_WORK",
  "rubric": [
    {
      "id": "R1",
      "satisfied": false,
      "evidence": [
        {
          "kind": "test|inspection|runtime|external",
          "source": "command, path, URL, or artifact",
          "result": "What the evidence directly proves"
        }
      ],
      "gaps": ["Specific missing or contradictory evidence"]
    }
  ],
  "test_integrity": {
    "preserved": true,
    "concerns": []
  },
  "next_requirements": ["Outcome still required"]
}
```

Use `PASS` only when every rubric item is satisfied with direct evidence and test integrity is preserved. Missing, indirect, stale, or ambiguous evidence means `NEEDS_WORK`.

## Final Verifier

Create a separate fresh verifier after an iteration verifier returns `PASS`. Do not give it `progress.json`, prior verdicts, plan packets, executor receipts, or satisfaction claims.

Give it:

- the exact original goal;
- the frozen rubric with every item presented as unproven;
- the current product/workspace;
- applicable repository instructions and user-required checks; and
- requested skills loaded independently.

Require the blind verifier contract. Only this final `PASS` permits successful completion.

## Controller Audit

After the final Product Verifier returns `PASS`, evaluate these mechanical fields without product reasoning:

```json
{
  "iteration_limit_respected": true,
  "fresh_role_contexts": true,
  "state_temp_only": true,
  "authorization_boundaries_preserved": true,
  "evidence": [
    "Exact dispatch ids, state paths, counters, and external-action records"
  ],
  "violations": []
}
```

Require every boolean to be `true`. A controller-audit failure cannot be repaired by changing product rubric satisfaction. Repair only safe, exact bookkeeping or disposable artifacts with known provenance; otherwise stop without claiming completion.

## Reasoning and model policy

Use `gpt-5.6-sol` when the runtime exposes it:

| Role | Default effort | Escalate when |
|---|---|---|
| Controller | Active session | Never for product reasoning |
| Specification planner | High | Critical ambiguity or broad migration |
| Iteration planner | Medium | Cross-cutting design or repeated failure |
| Executor | Low or medium | Cross-cutting or high-risk implementation |
| Verifier | High | Use xhigh for critical or irreversible work |

If a requested model or effort override is unavailable, use the strongest compatible isolated role available and disclose the substitution. Never sacrifice context isolation to obtain a preferred model.
