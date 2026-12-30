# Which layer is a lesson in, and what must it hold?

Open this for every lesson, before deciding where it goes.

| Layer | True for | Where it lives | Ledger |
|---|---|---|---|
| **Everywhere** | any project that uses the skill | the skill's main page: the step where it matters, or its section of rules that always hold | `G` |
| **One kind of work**, called by its name ("AI films", "landing pages") | every project of that kind | its own file in the skill, `references/for-<kind>.md`, or the fitting page if the skill is a library. The main page gets one line saying when to open it | `G:<kind>` |
| **What someone likes** in one kind of work | that person, whichever skill runs | their taste page: `memory-engine`'s `taste.py add KIND`, never a skill, because other people use the skill too | `T` |
| **Only this project** | nothing else | the project's own memory, through `memory-engine`, never a skill | `P` |

## How to tell

1. Take out the project's names, times, numbers and chosen looks. If nothing useful is left, it is only this project.
2. Otherwise picture two very different projects that use the skill, such as a film and a website. True in both: everywhere. True in one: that kind of work.
3. Split a lesson that has parts in several layers. "The pause before 'Your age' went from 2.25 to 0.61 seconds, and then it was too short" gives three: a small request gets a small change (everywhere), a small pause change is 0.3 to 0.6 seconds (AI films), and this pause stays at 1.26 (only this film).
4. In doubt between two, take the narrower one. It moves up when it is needed in a second project or a second kind of work.

## What every lesson holds

- **They said:** their words with the time, and how many times they had to say it.
- **They meant:** the gist in one sentence. They often say they don't phrase things best, so look at what they accepted afterwards as well as at their words.
- **Why it happened:** what in the skill's text, or missing from it, led Claude there.
- **What stops it:** something that fails when the mistake happens, such as a check with a number, a step moved to where it matters, or a script. "Be careful with pauses" stops nothing.
- **Tried on the old mistake:** run the check on the work that went wrong, and write down what it shows. It must catch the mistake and stay quiet on work they liked. If it can't be run, say so.
- **Layer and worth.**

## What it is worth

- **High:** said three times or more, or it cost money or a whole round of work.
- **Medium:** said twice, or a standing order ("always", "never").
- **Low:** only noticed by you, and small. It is `held`. A big, clear mistake is repaired on the spot, whoever noticed it. What the person said themselves, even once, goes in on the spot.
