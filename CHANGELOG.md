# Changelog

## [1.11.1] - 2027-01-01
- In a claude.ai project, Claude hears about a skill it named and didn't open right after the answer is posted. Before, the check came at the end of the turn, where the chat could fall asleep until the next message.
- Scratch files in the temporary folder no longer wait for the skill question or a number in the line.

## [1.11.0] - 2027-01-01
- Each message now gets one question, "Which skill does this need?", in place of the tickets with their kinds, checks and states. The answer starts with `Skills: x1, cobra` or `Skills: none, because ...`, so you see what was decided.
- A script looks whether the named skills were really opened for that message. Opened an hour ago doesn't count, and "none" needs its reason. This works in claude.ai projects too, in the project chat and in threads, also for the first message of a new thread.
- What is shown to you needs `cobra`'s verdict on that very thing, or a reason why not. Opening her isn't enough, and what she sent back can't be called finished.
- New `hooks/line.py`: in a claude.ai project, every open request in one numbered order that all chats share. A thread can't begin its next request while its last one is open, or jump over an older one without your words. Its first change waits until it says which request the work belongs to.
- Gone with the tickets: the check that each ticket had to pass. `proof` shows that work was done, and `bug-free` repairs what fails. The stop before sending, publishing, deleting and spending stays as it was.
- A new thread's first task, written by another chat, is no longer taken for your own words, so nothing in it can pass for your yes.

## [1.10.0] - 2026-12-30
- New skill `injector`: takes the best parts of several GitHub repos and joins them into one working program, in a project you have or from scratch. It picks one base, gives each part the lightest way in, writes down beforehand what each part should do and tests only what a join touches, and keeps a list of where everything came from and under which licence. Overlaps and licences are settled before any code is written, every place where a part meets the program is named beforehand, with what could go wrong there and the way back, and `cobra` looks for that when she judges a combined program.
- When you want something new, Claude first looks for open source that already does it and is well tested, mostly on GitHub, and says what it found. The rule lives in the `make` route.
- Your settings are said once, when you save or change them. Later chats just use them, and no longer open with a line about them.
- A chat that was already open when you saved your settings elsewhere now also gets its host.
- `x1` comes in whenever a method, tool or way of building is about to be chosen, also when nobody asks for the best one. `cobra` takes notes at every look, for the skill that can use them.
- What rests on taste, such as a design or a film, never starts from nothing. Claude first finds real examples online, and you pick what to build on, also during a long run. A script refuses to start without it, and `cobra` sends work back that skipped it.
- `internalize` still studies and files what you hand over, and passes on to `injector` when repos have to run together.

## [1.9.2] - 2026-12-30
- A new project or a big plan gets its road drawn without asking: the stages from today to the finished product, a mark at the current one, and that stage split into steps you can start on. Stages end at the few moments that need you: a choice, a permission or a last look. Claude judges how much a job needs; a question gets none. The rule lives in `consultant`.
- `cobra` lines up everything you asked for, one by one, and sends work back when one thing is missing or only said to be done.

## [1.9.1] - 2026-12-30
- Works for someone who installs it on a computer where Python is only called `python3`, as on a Mac. There, `memory-engine` and `coordinator2` could not load at all.
- What you correct in a skill of the pack goes on that skill's own checklist, where an update leaves it alone. Before, Claude would have made you a second copy of the whole plugin.
- A chat that was open during the update to 1.9.0 no longer asks for prompts that were answered long ago.
- Pressing a button on a question counts as your yes for the step it asks about. Before, only typed words did.
- Settings you save in one chat also reach the chats that were already open and hadn't answered yet.
- The README opens with the install, step by step, with automatic updates included.

## [1.9.0] - 2026-12-30
- The skills are on from the first message, in auto, without anyone switching them on. Before, a chat where nobody had chosen stayed silent.
- The first answer in every chat opens with the settings. With nothing saved it asks once: Rosa, Jarvis, both by turns or no host, auto or custom, and whether to keep that as your usual settings.
- Every later chat names your usual settings and offers different ones just for now, which leave the usual ones alone. In a claude.ai project they live in its shared files, one file for each account, so they reach each new thread and nobody gets another's.
- `director` is offered by itself when a job can go on for many steps without you, and a yes starts it. Before, only typing `/director` did.
- The skills learn from their own work. What Cobra or another skill notices is kept for the skill that can use it and comes with it next time; a big, clear mistake in a skill's own text is corrected on the spot. `coordinator` watches over this for all of them.
- A step that can't be undone needs words that order that step and name what it is done to, or a plain yes to exactly that step. They open one call, once. Before, any word you had written did, for every call of that kind.
- An order you take back later ("wait, don't") opens nothing any more.
- More of those steps are recognised: forced pushes with `+` or `:`, every target of `rm` and `find -delete`, renting, ads, invitations and calendar events with guests.
- Passwords and keys are taken out before anything is kept, and only you can open the folder with a chat's notes.
- Scripts that run side by side no longer lose each other's tickets.
- Claude hears once, by itself, when a chat reaches the size where a new one costs less, and hands off. Each chat's moment is worked out from its own start and growth. Works in claude.ai projects too.
- A prompt is rebuilt when an expert's wording would get a better result. Claude judges and says so on the ticket; no script counts words any more.
- In a claude.ai project, where no hook sees a posted answer, Claude confirms how the answer began. Before, it was sent back for a prompt that was there.
- New `hooks/workers.py`: a checklist for each worker. Each rule is marked for Claude, for GPT or for any model, and has to be answered each time that worker runs.
- New `hooks/certify.py`: "Cobra certified" for rules. A short look at whether a rule will be remembered, sits in the right place and is worded for its model. A rule in a script needs a passing test.
- A script that breaks says so to the person, once a day for each fault. Before, it failed in silence and its check was simply skipped.
- All tests run on GitHub with every change, on Windows, macOS and Linux, and a repaired fault leaves its check behind.
- The two guides are now also required before a skill is changed in a claude.ai project, where that check used to crash unseen.
- A page is written by the guide of the model that reads it: Claude's for `CLAUDE.md` and Claude skills, GPT's for `AGENTS.md` and Codex skills, both where both read it. A script stops the change until that guide is open, and stops a feature that the reader's app doesn't have. Before, every page asked for the Claude guides.
- The GPT guide is brought up to GPT-6.3 Astra, with a table of what is called what in Claude Code and in Codex.
- `coordinator`: working together is the normal case in a project.
- The repository is now a marketplace: an account that adds it once gets each new version by itself, without an upload.

## [1.8.0] - 2026-12-30
- Every message is sorted before work starts: what kind it is, which skill leads, and what will show it worked. The routes are plain text in `skills/coordinator/references/routes.md`.
- New rules and corrections say how far they reach. One for a single thing or project can't be written into a skill.
- New `hooks/route.py`: stops the first change without a ticket, stops new work after a failed check, and keeps Claude from finishing while a check is open.
- The sorting also works on messages in a claude.ai project, where the hooks saw nothing before.
- New guide for text that a GPT model will read.
- `prompt-engineer` in auto: a voice note over 2,500 characters no longer counts as pasted text, and in a claude.ai project an answer without the rebuilt prompt is sent back.
- What a person likes: a short page for each kind of work (`taste.py`), opened only for work of that kind.
- New skill `cobra`: the critic. With fresh eyes it says whether something made for people is good, by their taste. The work isn't done without its "good", and a change afterwards needs a new look. `director` still decides whether to go on.
- New `hooks/undo.py`: sending, publishing, deleting for good and spending wait for the person's own words.
- A route for thinking out loud and for work that fits nowhere.
- `director`: a finish line first, a table for going on or stopping, and a limit that counts from the last check that passed.

## [1.7.3] - 2026-12-29
- When new work starts in a big chat, you choose once: open new chats for me, ask me first, or stay here.
- The stop in a big chat comes once for each new part of the work, also when that part starts with a plan.

## [1.7.2] - 2026-12-29
- Correct something a skill did, and that skill is updated right away.
- Making a new skill starts with one question: may corrections update it right away, at the end of a project, or never?

## [1.7.1] - 2026-12-28
- Hosts: Jarvis and Rosa now give the same answer and differ only in wording, with a lighter touch of persona.
- Hosts: they suggest in personal matters, and instruct when steps or safety call for it.
- Host pages cut from about 1,240 to 490 words each, keeping what changed the replies in side-by-side runs.
- Opening screen: shorter descriptions, and the skill choices are now Auto, Custom and Off.

## [1.7.0] - 2026-12-27
- Each chat opens with two questions: which host, Jarvis or Rosa, and how skills run: auto, chosen by hand, or off.
- New `hooks/config.py`: one place for the pack's settings and each chat's choice.
- New host pages in `skills/essentials/references/`.

## [1.6.3] - 2026-12-27
- Added `agentbudget`: plans helper agents to fit a time and token budget.
- `handoff`: "Look ahead" forecasts what a plan will take of the usage limit.
- `director`: checks that forecast before each step.
- `token-optimization` is now always on, together with `coordinator`.
- Skill descriptions now say when to use each skill and when not to.

## [1.5.9] - 2026-12-27
- `proof`: prefer one sharp, cheap test over many that repeat each other.
- Renamed `debug` to `bug-free`, so Claude Code's own `/debug` stays available.
- `coordinator`: control room for projects with several chats, messages between chats, and a check for double work.
- `director`: takes the recommended answer on everyday questions and works through open requests; permissions stay with the user.
- `memory-engine`: `now.md`, a current overview written at every save.
- New `hooks/rules.py`: checks before finishing whether the pack's rules were kept.

## [1.4.5] - 2026-12-27
- Corrected debugger loading and breakpoint instructions after live use.

## [1.4.4] - 2026-12-27
- Named external programs directly in the skills that call them.

## [1.4.3] - 2026-12-27
- Connected `skill-creator` to the pack.

## [1.4.2] - 2026-12-27
- Fixed confirmed defects in `proof`, `memory`, `reminders`, and `handoff`.

## [1.4.1] - 2026-12-27
- Restored single-source build and corrected the prompt-engineering threshold.

## [1.4.0] - 2026-12-26
- Architectural rework: separated `essentials-design`, added `debug` skill, consolidated hooks into `user_prompt.py`, and hardened `proof`.

## [1.0.0] - 2026-12-26
- Combined twelve separate skills into the unified `essentials` plugin with hooks.
