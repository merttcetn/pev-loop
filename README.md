<div align="center">

# PEV Loop

### Long-running goals with fresh planners, scoped executors, and blind verification

[![Codex Skill](https://img.shields.io/badge/Codex-Skill-111827?style=flat-square)](./skills/pev/SKILL.md)
[![Architecture](https://img.shields.io/badge/Architecture-PEV-4F46E5?style=flat-square)](#architecture)
[![State](https://img.shields.io/badge/run_state-OS_temp_only-16A34A?style=flat-square)](#ephemeral-state)
[![Invocation](https://img.shields.io/badge/invocation-explicit_only-EA580C?style=flat-square)](#usage)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-Mert_Çetin-0A66C2?style=flat-square&logo=linkedin)](https://www.linkedin.com/in/mertcetin20/)

[Why PEV](#why-pev) · [Architecture](#architecture) · [Install](#installation) · [Use](#usage) · [Safety](#safety-and-limitations)

</div>

---

`pev` is a Codex skill for complex implementation goals that should not be planned, executed, and approved by the same context. It keeps the primary Sol agent as a thin controller and creates a fresh isolated agent for each Planner, Executor, and Verifier role.

The design has one hard completion rule:

> **No goal is complete until a fresh blind verifier proves every definition-of-done item from direct evidence.**

## Why PEV

A conventional long-running agent often accumulates three responsibilities:

1. It decides what to build.
2. It builds it.
3. It decides whether its own work is good enough.

That is efficient, but it lets planning assumptions, implementation rationale, and optimistic self-evaluation share one context. Long transcripts also accumulate source output, test logs, and abandoned approaches.

PEV Loop separates those responsibilities. The controller retains only canonical state and compact receipts. Product reasoning happens in disposable role contexts, while the verifier receives neither the plan nor the executor's explanation.

## Architecture

```mermaid
flowchart LR
    U["$pev objective"] --> C["Thin Sol controller"]
    C --> T[("Private OS temp state")]

    C --> P["Fresh Planner<br/>Sol medium/high"]
    P -. "task packet only" .-> C

    C --> E["Fresh Executor<br/>Sol low/medium/high"]
    E --> W["Product / working tree"]
    E -. "compact receipt only" .-> C

    C --> V["Fresh blind Verifier<br/>Sol high/xhigh"]
    W --> V
    V -. "PASS / NEEDS_WORK + evidence" .-> C

    C -->|"NEEDS_WORK"| P
    C -->|"candidate PASS"| FV["Fresh final Verifier"]
    FV -->|"full-rubric PASS"| D["Goal complete"]

    classDef controller fill:#111827,color:#fff,stroke:#111827
    classDef planner fill:#e0e7ff,color:#312e81,stroke:#818cf8
    classDef executor fill:#dbeafe,color:#1e3a8a,stroke:#60a5fa
    classDef verifier fill:#dcfce7,color:#14532d,stroke:#4ade80
    classDef state fill:#fef3c7,color:#78350f,stroke:#f59e0b

    class C controller
    class P planner
    class E executor
    class V,FV,D verifier
    class T state
```

### Role boundaries

| Role | Reads | May change | Must not do |
|---|---|---|---|
| Controller | Canonical temp state and compact receipts | Temp state and native goal status | Inspect product bodies, implement, or grade |
| Planner | Goal, rubric, progress, repository | Nothing | Implement or declare success |
| Executor | One task packet and owned scope | Product files in scope | Update rubric or grade its work |
| Verifier | Original goal, frozen rubric, current product | Nothing | See P/E reasoning or fix failures |

Every role context is fresh. The Planner and Executor can never award rubric credit. The Controller copies only verifier-backed evidence into progress state.

## How the loop works

1. `$pev` establishes or reuses the matching native Codex goal.
2. A specification planner converts the objective into an immutable, machine-checkable rubric whose items all start unproven.
3. A fresh Planner selects one bounded work unit.
4. A fresh Executor implements that unit with effort matched to its risk.
5. A fresh blind Verifier evaluates the whole product definition of done independently.
6. `NEEDS_WORK` starts a new iteration with a new Planner.
7. A candidate `PASS` triggers another fresh full-rubric verifier before completion.
8. The Controller separately audits iteration, isolation, temp-state, and authorization records.

The default limit is **6 iterations**. Users may select `1..10`; reaching the limit never becomes an automatic success or blocked claim.

Product quality and orchestration integrity are separate gates. PEV's iteration count, model routing, context isolation, and state bookkeeping never become product rubric items, so a Product Verifier cannot be anchored by internal workflow state.

## Ephemeral state

Each invocation initializes a private directory through the operating system's secure temp mechanism:

```text
<os-temp>/codex-pev-<random>/
├── goal.json
├── rubric.json
├── plan.json
├── progress.json
└── verdicts/
    ├── iteration-01.json
    └── iteration-02.json
```

No run-state is written under the repository, workspace, home directory, or skill directory. State files are never staged, committed, pushed, published, or copied into project documentation.

PEV also routes incidental test/build caches and logs to OS temp storage when tools support it. An agent may remove only an exact disposable artifact that its own assignment created and whose provenance is certain.

The temp directory remains available after success, failure, or an iteration-limit stop so the run can be inspected or resumed while the OS retains it. If the OS removes it, PEV reconstructs state and treats every prior completion claim as unproven.

This restriction applies to PEV's orchestration state. Product files explicitly required by the user's goal still belong in the target project.

## Installation

### Skills CLI

Install globally with automatic agent detection:

```bash
npx skills add merttcetn/pev-loop -g
```

Or select Codex explicitly:

```bash
npx skills add merttcetn/pev-loop -g --agent codex
```

### Manual installation

```bash
mkdir -p ~/.codex/skills/pev
rsync -a skills/pev/ ~/.codex/skills/pev/
```

Codex discovers skill changes automatically in current releases. If the skill does not appear, restart the client.

## Usage

Skills are invoked with `$`, not a slash command:

```text
$pev Migrate the API layer to TypeScript, preserve behavior, compile in
strict mode without explicit any types, and keep the full test suite green.
```

Set an iteration limit:

```text
$pev max=8 Replace the legacy cache without changing the public API.
```

Apply another skill independently across planning, execution, and verification:

```text
$pev using=$frontend-design Build the approved dashboard and verify it
against the design requirements.
```

You do not need to enter `/goal` first. When native goal tools are available, PEV establishes and manages the persistent goal programmatically. Without goal support, it runs the same bounded workflow but cannot promise automatic continuation.

## Model policy

PEV targets `gpt-5.6-sol` when available:

| Role | Default reasoning | Typical escalation |
|---|---|---|
| Controller | Active session | Remains orchestration-only |
| Specification Planner | High | Broad migration or critical ambiguity |
| Iteration Planner | Medium | Cross-cutting design or repeated failure |
| Executor | Low or medium | Risky or cross-cutting implementation |
| Verifier | High | xhigh for critical or irreversible work |

Model availability differs by Codex environment. When an override is unavailable, isolation takes priority and the substitution must be disclosed.

## Safety and limitations

- PEV uses more total compute than a single-agent loop: each iteration may run three fresh agents.
- Independent verification reduces self-approval bias; it does not make incomplete tests complete.
- The verifier treats missing, stale, ambiguous, or indirect evidence as `NEEDS_WORK`.
- Existing tests cannot be deleted, skipped, or weakened to manufacture a pass.
- Legitimate test changes are permitted only when the user goal requires them and receive verifier scrutiny.
- PEV does not commit, push, publish, deploy, or perform destructive external actions unless the goal explicitly authorizes them.
- Parallel write-heavy execution is intentionally avoided; each iteration has one Executor.
- Temp state may not survive a reboot or OS cleanup.

## Repository layout

```text
pev-loop/
├── skills/
│   └── pev/
│       ├── SKILL.md
│       ├── agents/openai.yaml
│       ├── references/contracts.md
│       └── scripts/init_run.py
├── tests/
│   └── test_init_run.py
└── README.md
```

## Author

Created by **Mert Çetin**.

- [LinkedIn](https://www.linkedin.com/in/mertcetin20/)
- [GitHub repository](https://github.com/merttcetn/pev-loop)

---

<div align="center">

Built for bounded execution, clean coordinator context, and completion claims that carry evidence.

</div>
