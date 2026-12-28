# Projects

Each folder here is one project's memory. Any AI, or any person, can pick one up from its files.

1. Find the project in [_index.md](_index.md).
2. Read its `CONTEXT.md`: what is true now.
3. Read the approved rules in its `lessons.md`, and in `lessons.md` here if there is one.
4. Read its `steps.json`. Test one finished step again, then do the first step that isn't done and whose `depends_on` steps are all done. Open only the files and sections it names under `reads`, make what `writes` says, and run its `check`.
5. Need to know something? Look in `library/_index.md` first, then one topic, then one note, then the section you need. Research only what isn't there.
6. Before stopping: update `CONTEXT.md`, mark finished steps with their proof, and add one entry to `log.md`.

Load nothing else. A project's `CONTEXT.md` holds its facts as well as its map. That breaks ICM's rule that a map holds no content, on purpose: the facts are short, limited to 40, and needed every time.

Never edit anything in `sources/raw/`. Every `_index.md` is generated, so don't edit it by hand.
Made and checked by the `/memory-engine` skill in Claude.
