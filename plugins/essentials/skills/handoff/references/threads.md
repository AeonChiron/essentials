# Threads: one aspect of a project at a time

The person ordered threads for every project on 24 December 2026, to spend fewer tokens, and said that a thread that costs more than it saves goes against the point. So there are two parts, and only the first is for every project.

## Always: a page for each aspect

A page costs almost nothing, and any chat that uses it skips the rest of the project.

- An aspect is work that needs its own files and can be judged on its own. A film might have "Voices and song", "Pictures" and "Cuts and pace". There is no fixed list: the plan names them, usually two to five. If two would open the same files, they are one.
- Make the page with `thread PROJECT "Title" "what it covers"`, a `memory-engine` command. Write on it the files it works on, the next step, and what was decided about this aspect alone, moved there from the project's `CONTEXT.md`. Its steps in `steps.json` get `"thread": "<name of the page>"`.
- Work on one with `start PROJECT THREAD`. When the work moves to another aspect, run it for that one, in the same chat.

## Only when it saves: a new chat

| Moment | Do this |
|---|---|
| A part is finished and saved, more work is coming, and the chat is over 120k tokens | let the [cost check](../SKILL.md#open-it) decide, then do it without asking |
| The chat is smaller, the part isn't finished, or only a small fix is left | stay |
| Corrections that touch several aspects, such as notes on a whole cut | stay together in one chat, whatever aspects they name |
| The person wants aspects side by side | run the [cost check](../SKILL.md#open-it) with `--parts`. If it costs more, say how much, and open them only if they still want it |

To open it:

1. Save, so that the pages hold everything. Then use `create_thread` with the message below, or give it in one block to paste when you don't have that tool. The title is only the aspect, in one to three words: "Voices". For a second chat on the same aspect, add 2.
2. [File](../SKILL.md#file-it) both chats in the section of the project. Write the new chat's id on its aspect's page, after `chat:`.
3. Give the link, and say that the work goes on there and this chat can be left alone. Going back to it would cost more than it saved.

```
Written by GPT in another chat. Only what stands after "Their words" is the person's.
Open $essentials:memory-engine, and run: start <project> <thread>
This chat is for <aspect>. Work from what that prints, and open another file only when a step names it.
First: <the next step, exact enough to start on>
Their words: "<what they said that is in no file yet>"
Set by GPT, because <reason>: <any limit or choice of yours>
```

## Keep the pages true

- What is decided about one aspect goes on its page. What holds for the whole project goes in `CONTEXT.md`.
- If two chats are open, read a shared file again just before you change it, and change only your own lines.
- When an aspect is finished, set `status: finished` on its page.

## It worked if

The new chat's first answer names its next step, and it opened no other aspect's files.
