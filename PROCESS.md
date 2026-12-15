# Feature development

Track the current phase, requirements and acceptance results in [PROGRESS.md](PROGRESS.md). Follow the [architecture](ARCHITECTURE.md) and consult [SCHEMA.md](SCHEMA.md) for data formats. Keep development records in project documents only.

## Making a request

Describe the situation, problem and desired outcome. Screenshots, priorities, constraints and acceptance criteria are optional. You do not need to assign an ID or design a solution.

- **Discussion** — “I ran into this problem. What are my options?” Discuss without scheduling.
- **Registration** — “Add that idea to the backlog for later.” Assign an ID and observable acceptance criteria.
- **Development** — “Implement F-004 and keep the existing entry point.” Work by ID. A direct implementation request can be registered and implemented in the same turn.
- **Progress** — “Read PROGRESS.md and tell me what I can try, what is blocked and what comes next.”
- **Acceptance or feedback** — “I accept F-004” or “F-004 still fails when…”. Keep the same ID for unmet criteria and record reproduction steps and expected results.

## Maintaining progress

1. Read the progress table first. Use the next unused F-number. Keep IDs stable across phases. Put unscheduled requests in the backlog and leave unknown priorities blank.
2. Record the user goal, acceptance criteria and next step. Use the planned phase. Flag scope decisions that need user input separately.
3. Update the same entry at implementation start, when blocked, after verification and upon receiving acceptance feedback. Update the date, verified scope, remaining work and blockers. Compare code and records before resuming across sessions.
4. Provide reproducible test results and user trial steps at handoff. Use temporary copies for write tests. Identify pending manual checks even after automated tests pass.
5. Mark work complete after user acceptance. If the user specified automated tests as the acceptance standard, mark it complete when those tests pass without asking again.

| Status | Meaning |
| --- | --- |
| Unscheduled | Registered and awaiting scheduling |
| In development | Implementation or repair underway |
| Blocked | State the cause and what would allow work to resume |
| Awaiting acceptance | Ready to try with remaining checks identified |
| Complete | Meets the agreed acceptance standard |

Maintain only the progress table for routine work. For complex features, add design, decisions and test notes under the same ID below the table. Avoid duplicate task lists.
