# Formats

`check` tests all of these.

## CONTEXT.md

Under `## Profile`, at most 40 lines, one fact on each:

`- [goal] Open a cafe by June: "I want to open by June" (said, as of 2026-12-23)`

- type: goal, time, bottleneck, preference, decision, constraint, fact
- source: `said` (the person's own words, with the quote in the line, from a message they typed. What a chat's starting message, a summary or another Claude says is `assumed` until they confirm it), `observed` (you checked), `assumed` (your inference)

Under `## History`, a replaced fact keeps its line and gains an end date: `- [goal] Open a cafe by June (said, as of 2026-12-23), superseded 2027-01-10`.

In the header, `updated:` is today, and `status:` is `active`, `paused` or `finished`. It is finished only when the person agrees.

## steps.json

One step is one session's work, with one result and one check that can fail:

`{"id": "s5", "title": "...", "owner": "...", "depends_on": ["s4"], "defer_until": null, "reads": ["01_brief/brief.md#Limits"], "writes": "05_work/menu.md", "check": "...", "done": false, "done_on": null}`

- `reads`: only what this step needs, as `path#Section heading`. A path alone is fine for a short file, or for a folder, picture or code file to open. Paths start in the project folder; `~/` works for a file elsewhere, such as one section of a skill.
- `writes`: the one file or folder it makes. `check`: the one test that can fail.
- `thread`: only when the project has threads; the name of the page in `threads/` it belongs to.
- Leave out goals, limits, preferences, decisions and approved lessons. `brief` adds them.

To finish it, set `done`, `done_on` and `evidence`: the path of the file that proves it, starting from the Projects folder (`my-cafe/checks/s5.md`). No proof, not done. From 2026-12-26, a finished step also needs a `check`, a proof of its own, and evidence other than the result itself. The `proof` skill writes such a file. For a result that lives elsewhere, write a short file in `checks/` whose first line is `pass` or `fail: <why>`. Don't reword or remove a step to make it pass. `recheck` writes `rechecked_on` by itself.

## threads/

One page for each aspect of the project, made with `thread`. `status` is `open` or `finished`, and `chat:` holds the id of its chat, if it has one. What was decided about that aspect alone is under `## Decided`, not in `CONTEXT.md`. Up to about 1,500 tokens, because it is read at every start.

## lessons.md

```
## [2026-12-23] proposed | Try the page on a phone before calling it done
- Happened: the menu covered the order button on a phone
- Cause: the check only used a wide screen
- Check: the step's proof includes a phone screenshot
- When: always
```

`When` is `always` or the situation it applies to. After the person answers, change `proposed` to `approved` or `rejected` and add `- Answer: yes (said, as of 2026-12-23)`.

## requests.md

Written by `request` and `settle`, one section for each part of the project. A status is `open`, `done`, `not met` or `dropped`. `done` names a file, starting from the Projects folder or with `~/`: either a check whose first line is `pass`, or any other file with the words in it that show the change. A project can't be finished while a request is open or not met.

## library/

Make folders with `topic`. Every folder says what it covers, holds at most 12 notes, and gets its `_index.md` from the script. Notes follow `templates/note.md`: `description` is the question, `status` is `settled` or `open`, `as_of` is the date it was true. Add `review_by` when it can go out of date (AI tools and prices: about a month). A settled note names its proof under `## Sources`.

Quotes under `## In their words` are matched word for word against the saved original: `"exact words" (file-name)`, with a time or page after the name if the original has them.

## sources/raw/

Subfolders are fine. Every file name is used once. A saved page starts with `Source: <address> (saved 2026-12-23, passages)`. The first `check` takes a fingerprint, and later ones fail if the file has changed.

## log.md

Only add to the end. One entry a session, three lines at most, pointing to files instead of repeating them:

`## [2026-12-23] session | First tasting done`

Types: session, decision, setback, win, change, failure.
