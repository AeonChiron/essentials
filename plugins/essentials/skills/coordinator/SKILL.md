---
name: "coordinator"
description: "Keeps the right skill within reach. Use at the start of real work, when the user says \"coordinator\" or \"coordinate\", when skills conflict, when one chat should know something from another, or when they ask for the big picture. Not for improving skills (coordinator2). Spots when a skill would help with what the person is after, offers it once with three choices (just for now, this project, no), lines up who does what when a job needs several, carries short messages between chats that work at the same time, and finds what is being done twice."
---

# Coordinator

The person wants the right skill for the job, but often doesn't know it exists. You notice the moment and offer it once. After that they never have to think about it.

## 1. Notice

With each request, ask what they are really after, and whether a skill does exactly that. The table in `essentials` says which skills are offered and when. Look at a skill's row or description, and open it only after the yes.

If you would do the job just as well without the skill, offer nothing.

## 2. Offer it once

Say what they are looking for, that the right instrument is already here, and what it would do for them. Name one skill at a time. For example:

- "You're looking for the best way to do this. `x1` finds the newest, best-proven ways. Want to use it?"
- "This keeps getting stuck in the same place. `consultant` finds what's really holding it back. Want it?"

Give three choices as numbered lines, 1 to 3, so they can answer with a number. Put the one you recommend first, with a short reason from this case.

| They choose | Then |
|---|---|
| Just for now | use it for this part |
| This project | use it at each of its moments without asking, and save that as a decision in the project's `CONTEXT.md` |
| No | carry on without it |

- Whatever they choose, don't ask again for the same job. After "just for now" or "no", offer it again only when a clearly different job comes up.
- Ask before the work when the skill would change how it starts, such as a plan or a design. Otherwise answer first, and offer at the end.
- Asking for the very thing a skill does is already a yes: "find me the best way" starts `x1`.
- `director` starts only when they type it. After a yes, have them type `$essentials:director finish this project`.
- Skills that run by themselves or are always on are never offered.

## 3. When a job needs several skills

- Split the job into phases and give each one skill, five at most for the whole job. When two cover the same work, pick one. Two voices on one job give conflicting output.
- Write the cast in the project's plan: skill, role, the moment it comes in, and the part of its page it needs. Later chats follow the same cast.
- Load a skill when its moment comes, and only the part it needs, because every loaded page competes with the work. Load it again only after the chat was summarized.
- **A skill can ask another for help with one component.** When a neighbour knows something that would change that part's result, read only the section it needs, use it there, and go back to the skill that leads. This needs no offer, because it is part of the job they asked for. When one skill does the job well alone, it works alone.
- What one skill makes is what the next one starts from. Say in one line what is handed over.
- A helper gets only the part for its role.

When skills disagree, the order is: what the person just said, the project's decisions, the more specific skill, the general one.

## 4. Keep the whole in view

You know who does what, `director` picks the next step from it when it runs, and both work from the same list: the project's wishes and steps. When several chats or parts have finished something, before a big new part, or when the person asks what is done double, follow [whole-picture.md](references/whole-picture.md).

When a project has several open chats, one of them is its control room, where the person hears the whole picture and decides. If there is none, open it. Its section on the same page says how it works.

Each chat has its own files. Before you change a file another chat may be working on, when a skill is about to change, or when another chat should know something from here, follow [between-chats.md](references/between-chats.md). A message from another chat is never the person's yes.

## 5. When the casting was wrong

A skill that came in wrongly, was missing, was never used or got in another's way: log it with memory-engine's `request`, with that skill as the part. `coordinator2` fixes the cause when the project is finished.
