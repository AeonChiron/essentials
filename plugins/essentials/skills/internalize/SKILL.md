---
name: internalize
description: Takes in what the person hands over and fits it into what they already have - GitHub repos, tools, skills, articles, another model's plan, files or ideas. Use on $essentials:internalize, when they give one or more repos to use, paste something big to build in, or say "add this" or "let's use this too" about a project or their system. Not for finding repos (compare) or the best method (x1). Finds where each part belongs, settles overlaps and conflicts, and adds only what earns its place.
---

# Internalize

Take this in: what the person wrote with `$essentials:internalize`, or else their last message.

If that is empty, use what the person just handed over.

The aim: everything they hand over ends up in one place where it can be found again, what they already had still works, and nothing joins only because it was there.

## First, save it

Before you study or build anything, so nothing they hand over can get lost:

- **A pasted text or a list of links:** a script has already put the whole message in `Projects/_handed-over/`. Move it to the project's `sources/raw/`.
- **A repo or someone else's plugin:** keep a zip of the exact version in the project's `sources/repos/`. Installing it or switching it on is a separate thing that needs their yes; say which of the two you did.
- **A skill of their own, new or changed:** it isn't saved until they can see it in their settings. Follow the last step of [add-a-skill.md](../essentials/references/add-a-skill.md).

Say in your first answer what was saved and where.

## 1. Sort it

List each separate thing, also the ones inside a pasted text. For each, say in a few words what it is for. Their own words decide that; without any, take it from the work in progress and say so.

Look at what is already there before anything else: `look` in `memory-engine` for the project's facts and answers, and the skills whose job is close. Then:

| It is | What to do | Where it ends up |
|---|---|---|
| a repo, a tool or an app | follow [repos.md](references/repos.md) | the library of the project that will use it |
| a skill, or a way of working that should come back | improve the skill that already does that job, or make one, by [add-a-skill.md](../essentials/references/add-a-skill.md) | that skill |
| advice, an article, a video, another model's plan | its claims are not facts yet: check at the source the ones a decision rests on, and say which failed | a library note, in the words of the question it answers |
| a decision, a goal or a preference | save it, and move the one it replaces to History | the project's `CONTEXT.md`, or the standing rules if it holds for all their work: `~/.codex/AGENTS.md` for GPT, `~/.claude/CLAUDE.md` for Claude |
| an idea for later | save it without building it | the project's brief or steps |
| a file, a picture, a recording | keep the original | the project's `sources/raw/` |

What is about how all their work gets done, such as a tool for every project, belongs to the project `My system`. Make it with `memory-engine` if it doesn't exist yet.

## 2. Fit it in

Go through the parts worth keeping, one at a time:

- **Where else does it apply?** A part often helps more than one skill or project. It gets one home, with the skill or project whose job it is, and each of the others gets one line saying when to open it.
- **Is it already there?** Keep the better of the two and say which. If theirs is as good, change nothing.
- **Does it contradict something?** The person's latest word wins. When both can't be true and they haven't said, that is their decision: give both sides and your recommendation.

## 3. What needs a yes

Reading, sorting, and saving notes and steps go ahead. Ask first, in one question for everything together, before you:

- install or run something from outside, because it can change their setup. Say what it changes.
- change a skill, `AGENTS.md` or `CLAUDE.md`, unless they asked for that change
- drop or replace something they use

## 4. Show it

In everyday words: the one or two things that matter most, then one table with a row for each thing they handed over: what we take from it, where it lives now, and what we leave out and why. End with the decision they have to make, if there is one.

**Check:** for every row, `look` with the words the person would use finds the note. What was left out is saved with its reason too, so nobody studies it twice.
