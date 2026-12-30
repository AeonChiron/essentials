---
name: proof
description: Shows the person that the work was really done. Use on /proof, before calling any app, website, tool, skill, research, deployment, film or other result with several parts finished, or when they ask "did you really do it?", "prove it", "show me" or "is it all done?". Not for whether it is good (cobra), root causes of bugs (bug-free) or remembering a project (memory-engine). Turns what they asked into observable checks before the work starts, runs each one on the finished thing, proves the checks can catch faults, records what came out, and tells them what is proved, what isn't and what needs their eye.
argument-hint: "[the work to prove]"
---

# Proof

The work: $ARGUMENTS

If that is empty, use what the conversation is about.

The person can't watch the work being done, and has been told "it's finished" about things that weren't. So they don't get your word. They get what a script recorded: you choose the checks and do the work, and the script runs the commands, keeps the evidence and decides what counts as proved.

**Test brilliantly, for almost no tokens.** For every check, find the extremely clever one: the small test that would expose the likeliest serious fault at once. Attack the riskiest part first, let one run answer several questions, let a script judge wherever it can, and print only the verdict and the failures. The savings come from cleverness: everything that matters still gets tested.

Every command is `python -I "${CLAUDE_SKILL_DIR}/scripts/proof.py"` and then the words below. Run it alone for the full list. It runs the commands you give it, so they need the same approval as if you ran them directly: nothing goes in a check that you wouldn't run openly.

## How much proof

The level follows from what could go wrong, not from how long the work took. In doubt between two, take the higher one. If the person asks for more or less proof, that decides.

| Level | The work | What it gets |
|---|---|---|
| **Tiny** | wording, a typo, a colour, a one-line setting: it can't reasonably change how anything works | no plan. After the last edit, look at the real thing or run it once, and say in one sentence what you did and what came out |
| **Normal** | it changes how something works, or it has several parts they will rely on | sections 1, 2 and 4, with one check for each thing they asked for, usually 3 to 10 |
| **Big** | hard to undo, or it reaches far: deleting or moving data, going public, money, sign-in or security, something many other things depend on. Also a long run nobody watched, or work where the same check failed twice | the same as normal, and the second pair of eyes in section 3 |

With normal and big, tell the person the level and the reason in one line.

## 1. Agree on the checks before the work

Take each thing they asked for, also the ones said in passing, and write the check that would show it is missing or broken. Open [kinds.md](references/kinds.md) for this kind of work: it says what counts as evidence and how people get fooled.

- **Test the real thing from start to end, and try to break it.** Use it the way the person will, with real input. A canned answer, a stand-in for the part that matters, or a test written to pass proves nothing.
- **Write outcomes, not vibes:** each check names an observable result someone else could verify without reading your explanation.
- **Split new work from safety nets:** include checks for what the person asked for (capability) and at least one check for nearby existing behavior that must keep working (regression).
- **Climb the grader ladder in order:** use a deterministic command or schema check (`run`) first; use a rubric or visual check (`look`, with the source excerpt or file beside it) only when code cannot judge it; use `you` only for genuine taste or sign-off.

Give `plan` the list as JSON on stdin:

```json
{"title": "Menu page for the café", "kind": "app", "project": "my-cafe",
 "level": "normal", "why": "customers will order with it, and it is easy to put back",
 "asked": "their request, whole",
 "work": ["C:/path/to/the/finished/thing"],
 "checks": [
  {"id": "order", "asked": "People can order on their phone", "check": "Tapping Order on a phone-size screen opens the form with that dish",
   "run": "node checks/order.mjs", "expect": "Latte in the form"},
  {"id": "prices", "asked": "Prices like on the board", "check": "Every price matches the photo of the board", "how": "look"},
  {"id": "feel", "asked": "It should feel warm", "check": "Does the page feel warm to you?", "how": "you"}]}
```

- `run` is best: a command that ends in an error when the work is wrong. Add `expect` when a wrong result could still end well.
- `look` is for what only eyes can judge, with a picture, recording or page that shows it.
- `you` is for taste, and for anything only the person can do. Never answer it for them.
- `work` is the finished thing itself. When it changes, its evidence stops counting. A check that depends on one part can have its own `work`.
- `project` only if `memory-engine` has that project.
- Leave `run` out if the command doesn't exist yet, and give it with the first `run`.

Shift left: run the commands once, before changing anything, and again after each part instead of only at the end. What you are about to fix should fail now, and what already works should pass. A check that was never seen failing may not be able to fail: if it passes too early, run `control ID "command"` against a known-bad input or break a copy to prove the check can catch a fault.

For work that is already finished, make the plan from their request, not from what you built. The page will say those checks were never seen failing unless calibrated with `control`.

## 2. Work, and check each part when it is finished

- `run ID` runs the agreed command. `run ID "command"` gives it one.
- `run --repeat 3 ID` runs the command 3 times against the same work and passes only if all 3 pass (`pass^3`). Use this for prompts, skills, agents, or timing-sensitive code where one lucky pass is not proof.
- `control ID "command"` runs the check against a known-bad case and verifies it **fails**, proving the check isn't a rubber stamp. For changed business logic (money, auth, thresholds), also use diff-scoped mutation testing (`Stryker --incremental` / `mutmut`) or boundary property checks (`Hypothesis` / `fast-check`) as shown in [kinds.md](references/kinds.md).
- `look ID pass|fail "what is seen" FILE` keeps the picture. Open it first, and describe what is in it, not what should be.
- `ask ID "what to judge" FILE`, then ask them. `said ID yes|no "their exact words"` records the answer.
- `change` and `drop` need a reason, and the person sees both. If a check turns out too hard, that is a result to report, not a check to soften.

When a check fails, first make sure the check itself is right. If the check is valid, hand off to `bug-free` to find and fix the root cause, then return here for a fresh run (and promote the proof to **Big** if the same check fails twice).

## 3. A second pair of eyes, when the level is big

Run `brief`, and give a fresh helper only the path of the page it makes, without your explanation. If starting a helper needs the person's yes, ask for it. Without one, those checks stay "not proved" and the page says why. Then:

1. Run what it reports yourself. A finding counts when you can make it happen again.
2. Record each check with `second ID pass|fail "what it ran and saw"`. If it found a point that no check covers, that is a new round: fix it and plan it.

One helper is enough for one round.

## 4. Finish and show it

`finish` runs every command again, makes the page and prints the table. Do this after the last change. Then, in the reply:

1. Say how many are proved, in one sentence.
2. Say each one that isn't, with the reason, before anything else.
3. Give the table, or only its important rows when it is long, as normal text in the chat. `proof.html` beside it holds every detail and picture; open it for them only when they ask, or when they have to judge a picture.

**Write down how it was tested,** when finding that out took work: how to start it, what to use, how to break it, and what a good result looks like. In a project it goes in `checks/how-to-test.md`, and the next check starts from that page.

When you built something whose parts work together out of sight, offer the person a one-page picture of how it works. Before you show it, hold two of its boxes against the real files.

Say "done" only when `finish` ends in `pass` or everything left is theirs to judge. To stop halfway, use `pause "why"`. If a check can't be run here, say what is missing and leave it as not proved.

A project step finished with this skill names the `proof.md` beside the page as its `evidence`.
