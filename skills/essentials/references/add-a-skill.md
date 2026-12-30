# Make or change a skill, and add, replace or remove one in the pack

**Whenever a skill's text is written or changed,** also in the middle of other work: `prompt-engineer` writes it by its guide for skills, and `coordinator2` holds it against its Opus 5.6 page before it is saved. Open both pages at that moment, also when you read them earlier in the chat. If GPT will read it, in Codex, the guide is prompt-engineer's page for GPT instead. A skill for both gets two versions, each by its own guide. The rest of this page is for the pack itself.

**A new skill starts with one question,** before any drafting, also when the rest of the request is clear. Ask it with AskUserQuestion: "When you correct something this skill did, when should the skill itself be updated?" Write the answer in the skill's header, where `coordinator2` reads it:

| They pick | What they are told | In the header, under `metadata:` |
|---|---|---|
| **Right away (recommended)** | each correction improves it on the spot | `updates: each-correction` |
| **At the end of a project** | corrections are collected, and they see them first | `updates: project-end` |
| **Never by itself** | it changes only when they ask for that change | `updates: never` |

If they already said which, write it down without asking.

**A new skill, a real rework of one, or a port is made with `skill-creator`,** which Anthropic keeps up to date, so the pack holds no copy of it. It leads: what the skill is for, the draft, and trying it on real requests against the old version. The other two do their part inside its steps. A change of a few lines needs only those two. Its trial runs use helpers, so ask for those once, with the number; without a yes, say that it wasn't tried out. Save it where `coordinator2` says in its step 5.

The pack comes from a repository, [AeonChiron/essentials](https://github.com/AeonChiron/essentials), and every update replaces what was changed in an installed copy. The steps below are for whoever can change that repository. For anyone else, a new skill is their own skill beside the pack, and a change to one in the pack goes on its checklist, the way step 5 of `coordinator2` says.

When the person asks for a skill to join, that is the yes. These steps are the same every time.

1. **Check that it earns a place.** It does a job no skill in the pack does, and most projects will need it. If it overlaps with one, suggest improving that one instead. If only some projects need it, leave it outside the pack; it can still be borrowed for a step.
2. **Get it into shape first,** the way the top of this page says.
3. **Give it its two lines.** Its moment goes in the table of `coordinator`, and what it does for the person goes in [choose-skills.md](choose-skills.md), under the same group as in `GROUPS` in `hooks/config.py`, where its name joins too. If a neighbour's line now covers the same ground, reword that line until each job belongs to one skill.
4. **Add its name to the description** at the top of the `essentials` page, because that is all Claude sees before the page opens.
5. **Copy nothing else.** How it works stays in its own file. If the pack needs a rule about it, the rule goes in that skill.
6. **If it has to act by itself,** connect its own script under `hooks` at the top of the page. Asking Claude to remember it isn't enough.
7. **Back up the old page** in `~/.claude/skill-backups/essentials/`, make the change, and add a line to `~/.claude/skill-ledger.md`.
8. **Release it** by "Releasing" in the repository's CONTRIBUTING.md: raise the version, let the tests pass, merge, and see in a new chat that the new version loads.

**Check:** the skill can be loaded by the name in the table. Take three everyday requests, one meant for the new skill and two for its closest neighbours: coordinator's table alone must lead each one to a single skill. Then show the person the page.

To remove a skill, undo steps 3, 4 and 6, and say who does its job now. To replace one, do both in one change.
