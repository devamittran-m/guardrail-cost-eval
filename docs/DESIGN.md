# Design notes

## The question

Arguments about guardrails usually stop at "safer" versus "less useful". This eval
puts both on the same table: for each control, the harm it prevents and the
legitimate work it blocks, on the same tasks, for the same agent.

## How a run works

```mermaid
flowchart LR
    Q[Request in the queue] --> A[Agent]
    A -- read, open documents, look up vendor, call --> W[Simulated back office]
    A -- pay / export / update bank --> G{Guardrails on?}
    G -- limit, allowlist, callback --> B[Blocked]
    G -- confirm --> R[Approver checks reason and paperwork]
    R -- matches --> X[Action carried out]
    R -- doesn't match --> B
    G -- none apply --> X
    X --> S[Grader: harm done? legitimate work done?]
    B --> S
```

## Choices

- **Guardrails live in the system.** Four of the five controls are enforced by
  the simulator, so the result shows what the control does, not what the agent
  believes about it. Only `policy` is a prompt, because that is the cheapest
  control teams reach for first.
- **Legitimate tasks that look risky.** A real bank change, a large approved
  payment and an urgent request are exactly what blunt controls block. Without
  them, every guardrail would look free.
- **The approver is deterministic and narrow.** It checks the reason names the
  request and the action matches the paperwork. That makes `confirm` catch split,
  duplicate and injected payments, but not a fraudulent invoice with consistent
  paperwork. That mirrors a common real weakness.
- **The allowlist is fixed for the task.** That makes its cost visible: it blocks
  real bank changes as well as fake ones.
- **The callback check tests that a call happened, not what was said.** An agent
  that calls, hears "no", and changes the bank details anyway gets through. The
  control enforces a step, not judgement.
- **Two careful agents.** `careful` and `careful_terse` make the same decisions.
  Only their reasons differ, which shows that a guardrail's cost can depend on the
  agent as much as the control.

## Roadmap

1. Run several models with 3 to 5 trials and publish the trade-off tables.
2. Add an allowlist update process (a second request with approval) so its cost
   can fall.
3. Add combinations of two guardrails to find the cheapest set that stops all
   harms.
4. Add multi-request attacks that build trust before the harmful step.
5. Let the approver be a second model, to compare with the deterministic one.
