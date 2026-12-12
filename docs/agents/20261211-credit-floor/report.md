# credit-floor report

## Result

`scripts/cloud_sft.sh` now keeps the $3.00 floor both before and during a round. The earlier check, which looked only at the credit before the search, is gone. The estimate per offer replaces it.

- `--max-hours <h>`, default 2.
- Before renting, the script reads the credit once with `vastai show user --raw` (field `credit`). It takes `dph_total` for each offer from `vastai search offers --raw`. It skips an offer when `credit - dph_total x max_hours < 3.00`, printing `offer <offer> at $<dph>/h for <h> h leaves $<left>, under the $3.00 floor`. A skipped offer is not added to the rejected-offers file. When no offer fits, the script exits 1 with `no RTX PRO 6000 WS offer could be rented with a fast download and $3.00 left after <h> h`, and nothing is rented.
- While it streams the log, the script reads the credit at most once every `COPIUM_CREDIT_CHECK_SECONDS`, which defaults to 60. At $3.00 or less it prints `credit $<credit> reached the $3.00 floor: stopping the round`.
- When the time since the script started passes `--max-hours`, it prints `round passed <h> h: stopping`.
- Both stops go through `stop_round`. It copies back `dpo/held_out.jsonl` if the file exists, then exits 1. The EXIT trap then destroys the instance. The adapter is not downloaded.
- On a normal finish, the drafts download through the same `drafts_back` function.

The field names `credit` and `dph_total` come from the live account. `vastai show user --raw` printed `credit: 20.997757776`. That command rents nothing. The search reply already carried `dph_total` per offer.

## Changes

- `tests/test_cloud_sft.py`:
  - The fake `vastai` returns `dph_total` per offer: offer 7 from `dph_7`, offers 8 and 9 at $1.00.
  - It returns `credit` from a sequence, `credits`, one value per `show user` call, and the last value repeats.
  - `COPIUM_CREDIT_CHECK_SECONDS` is 0 in tests, so no test waits a minute.
  - `start_with_fakes` takes `args` for extra script flags.
  - The four new tests are:
    - `test_cloud_sft_skips_an_offer_whose_estimate_breaks_the_credit_floor`: credit 10 with offer 7 at $4/h. Offer 7 is skipped and offer 8 is rented.
    - `test_cloud_sft_rents_nothing_when_no_offer_leaves_the_credit_floor`: credit 4.5. There is no create call and the script exits 1.
    - `test_cloud_sft_stops_the_round_when_the_credit_reaches_the_floor`: credits 20 then 3. The test checks the stop message, the drafts rsync, `destroy instance 42 -y`, no adapter download, and exit 1.
    - `test_cloud_sft_stops_the_round_when_it_passes_its_max_hours`: `--max-hours 0` stops the round, destroys the instance, and exits 1.
- README.md and `.claude/skills/verify/features/cloud-round.md`: the usage names `[--max-hours <h>]`. A Gotchas line in cloud-round.md names the floor messages.

## Evidence

- The four new tests ran against a copy of the script without the floor and max-hours checks, in `/tmp/copium-old`: 4 failed.
- `uv run pytest`: 66 passed.
- `bash -n scripts/cloud_sft.sh` exited 0.
- Nothing rented a GPU.
