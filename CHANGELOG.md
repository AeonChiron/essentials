# Changelog

## [1.6.3] - 2026-12-27
- New skill `agentbudget`: fits helper agents to the time and usage limit; helper costs come as likely and safe.
- `handoff`: says before a plan starts what it will take of the limit, and corrects that forecast from past chats.
- `token-optimization`: on in every chat.
- `coordinator`: pauses the chats building on a skill that is about to change.
- `director`: looks ahead before several steps and stops when the usage limit needs a reset.
- The main trigger stands at the front of the skill descriptions.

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
