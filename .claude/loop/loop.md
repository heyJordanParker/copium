# copium loop

copium trains Jordan's copywriting writer in rounds. A round trains a LoRA of the base model its recipe names (Qwen/Qwen3.8-27B from round 2, jarvis 2026-12-12) on a rented Vast.ai GPU, drafts every held-out section, and opens a review page of every held-out page. Jordan scores each page 1 to 7 against the original, with flags and a comment. His answers decide the next round. You are the Orchestrator: you own the Architecture, triage, and every decision, and the builder lane builds one brief at a time and decides nothing.

## Each tick

1. Act on tick.py's `ACT FIRST` line before anything else. A Vast instance that bills with no round in ship is destroyed now with `vastai destroy instance <id> -y`.
2. Judge every worker that replied `DONE`: run its brief's Verification yourself and the verify Skill's feature its change reaches. A red run sends it back to the same worker with the run, and the item gets a `- red:` line until it is green.
3. Move every item one stage forward that can move.
4. Give each idle lane its next batch, the Critical Path first: the cloud round, then the review page, then everything else.
5. End the tick with a report: the count per stage, each red run with its action, the Vast credit, and each question waiting on Jordan, jarvis, or constructor.

## Stages

Each item in `.claude/loop/queue.md` sits in one stage and records each stage's outcome there.

1. **Intake.** Add the item as the problem Jordan sees, with its source: Jordan's review answers, a jarvis message, a constructor reply, a red verify run, or a retro finding. Every `copium build` that drops sections also adds one item, `Capture defects in <dataset>`, whose evidence is `data/datasets/<dataset>/constructor-report.md`. Triage sends that report's swipe ids, filters, counts and block ids to constructor as needs-info, and the item closes when constructor answers. Messages from Jordan or jarvis reach you alone, and Intake turns them into items.
2. **Triage**, in its own Subagent, which reproduces the problem from the data or a run. A design that stores a fact about a swipe, such as a score, a tag, or a signal, names constructor as its owner, and copium only consumes it. Triage ends in one outcome:
   - `brief`: the root cause, the Solution, the files, and the acceptance check, committed alone with `git commit -m "docs: <line>" -- docs/designs/<YYYYMMDD>-<item>.md`, so no file another agent staged rides along. The item moves to Build in the lane that owns its files.
   - `wontfix`: the reason. The item closes.
   - `needs-info`: the one question, sent to whoever owns the answer. Data questions go to constructor (session ad4e3aaa), which owns every swipe. copium never writes to constructor.
   - `proposal`: a change to what Jordan gets, such as a new review field or a new format, committed as `docs/designs/<YYYYMMDD>-<item>.md`. It waits for Jordan's approval through jarvis (session d784a290).
3. **Build.** Write the brief as `docs/agents/<YYYYMMDD>-<item>/task.md` in /orchestrate's task.md shape, and hand the path to the lane's worker with `cmod sessions send <session> <task.md path>`. Before dispatch, run each rule the brief sets against the case it governs, and write the result into the brief: a data rule's count on the newest snapshot, a spend rule's worst case against the credit. The worker builds the whole batch and replies only `DONE <report.md>` or `BLOCKED <need>`. Never edit `scripts/cloud_sft.sh` or let a worker edit it while a round runs.
4. **Verify.** Run checks on data in a fresh `mktemp -d` folder, and stop with `cd <folder> || exit 1`. Run the verify Skill's feature for the item's Critical Path, and write the Evidence to `docs/agents/<YYYYMMDD>-<item>/`. `uv run pytest` passes first. A red run returns the item to Build with the run.
5. **Ship.** A change ships when it lands in the next round. The round is copium's sweep, and the /round Skill runs it.
6. **Retro.** Each `Loop retro` tick runs /retro on the last 4 hours of this session and the builder's, and each finding enters at Intake.

## Rounds

A round item is named `Round <n> on <dataset>`. Its life:

1. **Intake** when the previous round's page opens. tick.py's REVIEW line prints `copium review --report` for each dataset and adapter with drafts.
2. **Triage** when REVIEW shows every page scored, such as `206 of 206 pages scored`. Read `data/datasets/<dataset>/reviews.jsonl`, the last row per page and section. Group the low scores, the flags and the comments by root cause. Each cause becomes its own item. A data cause goes to constructor as needs-info. A recipe, prompt, or code cause becomes a brief. The round's design names what the next round changes, the dataset and snapshot it trains on, and the result its review should show.
3. **Build** waits until every brief the round's design names is verified, and until constructor has answered every data item it names. While it waits on constructor, rehearse every step that needs no GPU, a pull and a build in a `mktemp -d` folder, and send constructor the quality-filter counts of that fresh snapshot each 4-hour retro.
4. **Ship** runs /round.

## Standing approval

- jarvis approved, on 2026-12-11, one cloud round per fully scored review page, run by /round. Jordan set the $22 cap himself and reviews each round's page after it opens, so a round inside the cap runs without him. scripts/cloud_sft.sh refuses to rent when the Vast credit is under $3.
- Total Vast spend stays within $22 of the $25 credit. tick.py flags credit under $3. No round starts below that.
- A smoke round (5 steps, 3 drafts, under $1) runs first whenever `scripts/cloud_sft.sh`, `scripts/remote_sft.sh`, `scripts/run_sft.py`, `copium/drafts.py`, `pyproject.toml`, or `uv.lock` changed since the last passing smoke.
- No GPU runs before Jordan's answers land on every page of the previous round. Round 2 is the exception jarvis set on 2026-12-11: it runs once constructor reports its library clean and in page order and the rebuilt dataset passes build's quality filters. It spends nothing until jarvis confirms constructor's passing list from after its full fold recapture (jarvis, 2026-12-12).
- Every instance is destroyed the moment its round ends, and `vastai show instances` lists 0 before the tick ends.
- Push `main` to GitHub after each verified change, so the code on GitHub is never behind (Jordan, 2026-12-12). Never commit swipe text or write to constructor's library. constructor's data changes only through constructor; copium reaches it with messages to its session. Every swipe, plan, dataset, mark, and adapter stays under `data/` and `outputs/`.

## Decisions

A quality gate is never relaxed, worked around, or traded to unblock a round. The build refuses until the data is high quality, and the round waits. (Jordan, 2026-12-12)


Every Decision written into a design or a task.md names its Precedent, read from the Precedent's own paper or code for how it actually trains or runs, the one established system it copies, and the first-principles reason it raises the writer's copy quality. The FineWeb-Edu citation in docs/designs/20261211-swipe-strength-scores.md is the bar: the system, what it does, and why that holds for copium's data. (jarvis, 2026-12-12)

## Reports

- jarvis (session d784a290) hears when a round trains, when its page opens, and when a step fails twice the same way, each with the Vast spend so far. Use `cmod sessions send d784a290 "<report>"`.
- Every report to jarvis goes by mail, never a status file. A bounced mail is resent at the next tick. (jarvis, 2026-12-12)
- Never message Jordan. jarvis owns that.
- A correction from Jordan or jarvis goes through /remember in the turn it arrives.
