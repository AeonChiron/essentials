# What counts as proof, for each kind of work

Open the part you need. In every kind: use the finished thing the way the person will, after the last change.

## App, website or tool

| Prove | With |
|---|---|
| a feature works | a script that does what a person does and reads the result: open, click, type, then look at what changed. Save a picture after the action, not before |
| it is saved | close it, open it again, and read it back |
| it holds up | an empty input, a wrong one, a very long one, twice in a row |
| boundary and edge inputs hold | property-based tests (`Hypothesis` / `fast-check`) or bounded symbolic checks (`CrossHair`) on pure logic, parsers, and state rules |
| tests actually catch bugs on changed logic | diff-scoped mutation testing (`Stryker --incremental` / `mutmut`) on changed critical lines, or a `control` run on a broken input that fails the check |
| what worked still works | the old tests, run before and after |
| it looks right | pictures at phone and computer size, opened |
| it is online | the real address, opened from outside, with something only the new version has |

These tools are separate downloads. Hypothesis, CrossHair and mutmut are Python packages: `python -m pip install hypothesis crosshair-tool mutmut`. fast-check and Stryker go inside the project they test: `npm i -D fast-check @stryker-mutator/core`. Where one can't be installed, prove the same point with `control` on a broken input.

**How you get fooled:** the code was read but not run; 100% coverage with weak assertions that pass even when `>=` is flipped to `>`; the server still shows the old version; a test replaces the very part that breaks; the picture shows a loading or error page; it works only with your sample data.

## Skill, prompt or rule

| Prove | With |
|---|---|
| output shape and hard rules | deterministic checks first (JSON/schema, regex, forbidden tokens, length/line budget) before any LLM rubric |
| the grader isn't rubber-stamping | run the same check on one known-good example (must pass) and one known-bad example via `control` (must fail) |
| it does its job | the same real request with the old and the new version, side by side |
| behavior holds across runs | 3 fresh runs on real requests (`--repeat 3`)—all 3 pass, not just the best 1 of 3 |
| it opens when it should | three everyday requests that should open it, and two that belong to its neighbours |
| its scripts hold | a test that does what a careless person would do, and checks that it is caught |
| nothing else broke | the skill's own tests, links and loading |

**How you get fooled:** reading the text and finding it good; asking the model if the rule helps; cherry-picking one lucky pass out of three; one easy request; a chat that already knows what the skill says.

## Research, or taking in repos

| Prove | With |
|---|---|
| a source says this | save the page or file, then search the saved copy for the exact words |
| claims match the source | paste the exact source excerpt beside the claim when grading faithfulness, instead of checking from memory |
| code does this | the file and version, and a search or run that shows it |
| it is current | the date on the source, and the official page for prices, limits and versions |
| the answer covers the question | each part of the question, and the line that answers it |

**How you get fooled:** a search summary taken for the page; the README taken for the code; five articles that all copy one; a number without what it was measured on.

## Deploy, CI or live service

| Prove | With |
|---|---|
| CI is green on the pushed commit | actual CI run status and logs for that exact commit SHA |
| live service handles a real request | a real request against the deployed endpoint showing the new behavior |
| no silent runtime errors | inspect live/service logs immediately after the request for unhandled exceptions or warnings |

**How you get fooled:** tests passed locally on dirty state while CI failed; the deploy succeeded but served stale config or cached assets; HTTP 200 returned while background jobs errored in logs.

## Film, sound or pictures

| Prove | With |
|---|---|
| length, size, sound level | `ffprobe` or `ffmpeg`, on the exported file |
| a change is in the cut | a picture from the exact time, taken from the exported file, next to the old one |
| nothing else moved | the same times before and after in the parts nobody asked to change |
| faces, hands, words | the picture at full size, opened; for speech, the words written out from the sound |
| timing and feeling | the person's eye. Give them the exact seconds to watch |

**How you get fooled:** checking the project file and not the export; one good frame from a shot that goes wrong later; an old export with the same name.

## Idea, plan or decision

| Prove | With |
|---|---|
| everything they said is in it | each point in their own words, and a search that finds it in the saved file |
| nothing was invented | each fact with where it came from |
| the plan can be done | the riskiest step, tried small |
| they agree | their answer, in their words |

**How you get fooled:** a tidy summary that dropped two points; a guess written as their decision.
