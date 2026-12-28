# Delegation: who does what

Contents: 1. Cut the work into pieces · 2. Choose the owner · 3. Split or keep together · 4. Write the brief · 5. Check and join

## 1. Cut the work into pieces

Cut where the work naturally separates: a piece has its own result, can be checked alone, and needs little from the others while it is being made. If two pieces would keep asking each other questions, they are one piece. If a piece hides several results, cut again.

Settle shared decisions before anything is handed out: names, data shapes, visual style, tone, who owns which files. Most integration trouble is a shared decision that two workers made separately.

## 2. Choose the owner

For each piece, ask what it needs most, then pick the simplest owner who has it.

| What the piece needs | Owner |
|---|---|
| Nothing; the result survives without it | Nobody. Cut it |
| Taste, a relationship, money, a promise, private knowledge, legal responsibility | The person |
| Work a teammate already does well | That teammate, with the time they really have |
| A licence, hands, or experience that a mistake would make expensive | A human specialist |
| The same steps every time, with no judgment | A script or an existing tool |
| Judgment, repeated on a rhythm or a trigger | A scheduled Claude task |
| A long job in a GitHub repo that needs nothing from this PC | A cloud session. It leaves out the repo's hooks and permission rules, so put the limits in the brief |
| A known craft | Claude with the matching skill |
| Back-and-forth, or the full history of this conversation | Claude, here |
| A lot of reading for a short answer, or a fresh pair of eyes | A subagent |
| A large result of its own that the person may want to steer | A separate session |

**Give repeated work a number to reach, a way to measure it, and what must not get worse:** "the page opens in under half a second, and every test still passes". Without those it has no end and nothing shows that it helped.

Look at what is really available (skills, connectors, agents, the person's own strengths) before you assign. Never assign work to a tool until you have confirmed that it exists and runs on their system. When several skills could fit, use the `coordinator` skill, if available, to cast them: one skill for each job.

Protect the person's time. Give them the few pieces only they can do, grouped together, each with your recommendation ready. If the person is waiting on you, or you on them, that wait may be the next bottleneck.

Spend the strongest model and the most effort on diagnosis, design, hard problems and final checks. Routine pieces with a clear check can go to a cheaper model, where the setup allows a choice.

## 3. Split or keep together

More workers is not automatically faster. In a Google Research study of agent systems (Jan 2026, arXiv 2512.08296), a coordinated team did about 81% better than a single agent on work that splits into parallel parts, and every team design did 39 to 70% worse on step-by-step planning work.

- **Split** when pieces are independent, could be done in any order, and never touch the same files.
- **Keep with one worker** when each step depends on the last, or when the design is still moving.
- **Start small.** One worker is the default. Add another only when you can name what it speeds up or protects.

Agents use up the person's usage allowance. Show in the plan any piece you want to give to agents or separate sessions, and roughly how many, so the go-ahead covers it.

## 4. Write the brief

A new worker, human or agent, knows nothing about this conversation. Give each one:

- **Goal and reason:** the result, and what it is for, so they can make good choices where the brief is silent
- **What they own:** the files or area, and what to leave alone
- **What they need to know:** decisions made, facts, examples, where to look
- **Limits:** time, cost, and what needs approval
- **Done when:** the check you will run
- **What to send back:** short and specific

Describe the result, and leave the method to them unless the method was decided. If you can't write "done when", the piece isn't ready to hand over.

## 5. Check and join

One coordinator, normally you, sees every result. In the same study, agents working without a coordinator amplified errors up to 17.2 times, against 4.4 times with one.

- Run the check yourself. A worker saying "done" is not proof.
- For risky pieces, let someone other than the maker do the checking.
- Join pieces as they arrive, and test the whole, since good parts can still fit badly.
- When a result misses, look at the brief first. Fix it and hand it back once, then change the owner or the approach.
