# SUBMIT: P1 Failed delivery triage

## How to run
```
pip install -r requirements.txt && python app.py
```
Then open **http://127.0.0.1:5000/**. Filter by hub with the dropdown or a URL such as `http://127.0.0.1:5000/?hub=BLR-KORA`.

## Assumptions I made
Full list with row IDs in `ASSUMPTIONS.md`. Key calls:
- "At most 3 retries" means max 3 failed attempts in total. `SF1004` and `SF1007` (3 failures) and `SF2001` (4 failures) return to seller.
- The latest attempt decides: `SF1010` (unreachable then refused) returns to seller; `SF1017` (refused, refused, damaged) escalates.
- Delivered shipments are not listed. `SF1015` was refused then delivered, so it is done.
- `SF2002` has an attempt after DELIVERED and escalates as contradictory.
- `SF2006` `LOST_IN_TRANSIT` is unknown and escalates.
- `SF1001`'s duplicate row counts once; `SF2004`'s outcome text is normalised; `SF2005`'s blank hub becomes `UNKNOWN`.
- Hub is taken from the latest attempt (`SF1004`, `SF1010`, `SF1025`). Payment mode changes and COD amount 0 are flagged as data notes, not used in decisions.

## One thing the AI got wrong and how I caught it
No wrong decision surfaced in the PRD acceptance checks. I checked `SF1001` (one deduplicated attempt), `SF2004` (normalised outcome), `SF2002` (attempt after delivery escalates), and `SF1017` (latest attempt is DAMAGED), along with the expected totals.

## One bug I hit and how I fixed it
No app bug surfaced while running the acceptance checks. Sorting each shipment's attempts by `attempted_at` ensures scattered rows such as `SF1017` use the actual latest attempt, DAMAGED.

## What I would do with more time
- Make the retry limit and decision order configurable instead of constants.
- Add unit tests for every acceptance.
- Add expandable per-shipment attempt history and a CSV export of tomorrow's retry list per hub.
- Send repeated address issues (`SF1021`) to an address-check queue instead of a blind retry.
