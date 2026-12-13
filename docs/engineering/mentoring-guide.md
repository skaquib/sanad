# Mentoring guide (for senior engineers)

The role mentors 1–3 junior or mid-level engineers. This is how we do it.

## Weekly rhythm

| What | How often | Purpose |
| --- | --- | --- |
| 1:1 (30 min) | weekly | Their agenda first: blockers, growth, how they're doing. Then feedback both ways. |
| Pairing session (60–90 min) | 1–2× per week | Work on *their* ticket with *them* at the keyboard. You ask questions, they type. |
| Review walk-through | as needed | For a big PR, review it together on a call instead of 40 comments. |
| Design practice | monthly | They write a short RFC for a small feature; you review it like a real one. |

## Growth plan (agree it, write it down, revisit quarterly)

Pick 2–3 goals, each with a concrete, observable result:

| Area | Example goal | Evidence it's achieved |
| --- | --- | --- |
| Backend depth | Own the next DB migration end to end | Migration merged with an expand/contract plan, no incidents |
| Frontend | Ship a screen fully accessible in AR + EN | axe clean; passes keyboard-only demo |
| Operations | Join the on-call rotation as shadow, then primary | Handled a page with the runbook; wrote the postmortem |
| Communication | Present a design in the weekly review | RFC accepted with feedback addressed |

## How to give feedback (SBI)

**Situation, Behaviour, Impact**, then a question:
"In yesterday's PR (S), the migration dropped the column in the same release (B). During the
rollout, old pods would have crashed reading it (I). How could we split that change?"

Praise in public, correct in private. Be specific in both.

## Delegation ladder

Give work slightly above their current level, then step back gradually:

1. I do it, you watch (pairing).
2. You do it, I watch (pairing, roles swapped).
3. You do it, I review the plan before you start.
4. You do it, I review the PR.
5. You do it, and you review someone else's.

## Signs a mentee is stuck (and what to do)

- Same ticket "almost done" for 3+ days → pair today; split the ticket.
- No questions at all → ask open questions in 1:1s; make it safe to not know.
- Avoids certain areas (CSS, SQL, infra) → assign a small, well-scoped ticket there with pairing.

## Onboarding a new engineer

See `onboarding.md`. Goal: **first PR merged in week 1**, first on-call shadow by week 6.
