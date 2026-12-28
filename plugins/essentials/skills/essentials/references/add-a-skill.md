# Make or change a skill, and add, replace or remove one in the pack

**Whenever a skill's text is written or changed,** also in the middle of other work: `prompt-engineer` writes it by its guide for skills, and `coordinator2` holds it against its page for the model before it is saved. Open both pages at that moment, also when you read them earlier in the chat. The rest of this page is for the pack itself.

**A new skill, a real rework of one, or a port is made with `skill-creator`,** which comes with Codex, so the pack holds no copy of it. It leads: what the skill is for, the draft, and trying it on real requests against the old version. The other two do their part inside its steps. A change of a few lines needs only those two. Its trial runs use helpers, so ask for those once, with the number; without a yes, say that it wasn't tried out. Save it the way step 8 says for the plugin it belongs to.

When the person asks for a skill to join, that is the yes. These steps are the same every time.

1. **Check that it earns a place.** It does a job no skill in the pack does, and most projects will need it. If it overlaps with one, suggest improving that one instead. If only some projects need it, leave it outside the pack; it can still be borrowed for a step.
2. **Get it into shape first,** the way the top of this page says.
3. **Give it one row** under "Who does what", in the group that says how it comes in: its name, its one job in everyday words, and its moment. If a neighbour's row now covers the same ground, reword that row until each job belongs to one skill.
4. **Add its name to the description** at the top of the page, because that is all GPT sees before the page opens.
5. **Copy nothing else.** How it works stays in its own file. If the pack needs a rule about it, the rule goes in that skill.
6. **If it has to act by itself,** connect its script in the pack's hooks. Asking GPT to remember it isn't enough.
7. **Back up the old page** in `~/.claude/skill-backups/essentials/`, make the change, and add a line to `~/.claude/skill-ledger.md`.
8. **Put it in their settings.** The originals in `~/.claude/skills` feed both versions, so edit those. Build Claude's plugin with `python -I ~/.claude/essentials-plugin/build.py`, after adding the skill to its list and raising the version, then the one for Codex with `python -I ~/Projects/my-system/gpt-version/port/port.py`. Ask before you install it, with `codex plugin add essentials@essentials-local`. Then look with `codex plugin list`, tell them what is there now, that changed hooks wait for their trust in Settings > Hooks, and that Claude's own copy is saved from Claude.

**Check:** the skill can be loaded by the name in the table. Take three everyday requests, one meant for the new skill and two for its closest neighbours: the table alone must lead each one to a single skill. Then show the person the page.

To remove a skill, undo steps 3, 4 and 6, and say who does its job now. To replace one, do both in one change.
