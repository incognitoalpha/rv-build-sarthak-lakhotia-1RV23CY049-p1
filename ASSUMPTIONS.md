# Assumptions

## 4. Assumptions (my calls, with row IDs)

### Reading the file
- **A1. Exact duplicate rows count once.** `SF1001` appears twice with identical values (2026-12-01 13:05, CUSTOMER_UNREACHABLE). One attempt.
- **A2. Sort by time.** Sort each shipment's attempts by `attempted_at` before deciding (e.g. `SF2001`'s rows and `SF1004`'s rows are scattered).
- **A3. Normalise outcome text** (trim, upper-case, spaces → `_`). `SF2004` has ` customer unreachable` → `CUSTOMER_UNREACHABLE`.

### Retry limit
- **A4. "Retried at most 3 times" = max 3 failed attempts in total.** On the 3rd retryable failure the parcel goes back to the seller. `SF1004` (unreachable, unreachable, address issue) and `SF1007` (address, unreachable, address) → **Return to seller**.
- **A5. Over the limit also returns.** `SF2001` has 4 unreachable attempts (12-01 to 12-04) → **Return to seller**, reason says limit exceeded.
- **A6. Retryable failures are only `CUSTOMER_UNREACHABLE` and `ADDRESS_ISSUE`.** `SF1021` (2 address issues), `SF1008` (2 unreachable), `SF1025` (address, unreachable) → **Retry tomorrow**. When all failures are address issues and there is more than one (`SF1021`), reason adds "confirm address with customer".

### Which attempt decides
- **A7. The latest attempt decides.** `SF1010` (unreachable → refused) → **Return to seller**. `SF1017` (refused, refused, damaged) → **Escalate to support**.
- **A8. Delivered = done, not listed.** `SF1002`, `SF1006`, `SF1012`, `SF1015`, `SF1016`, `SF1019`, `SF1020`, `SF1022`, `SF1023`, `SF2003`. `SF1015` was refused on 12-02 but delivered on 12-03, so delivery wins. Show only a delivered count.
- **A9. Any attempt after DELIVERED → Escalate.** `SF2002` is DELIVERED 12-02 18:05 then CUSTOMER_UNREACHABLE 12-03 09:20. Contradictory, needs a human.

### Unknown values
- **A10. Unknown outcome → Escalate.** `SF2006` `LOST_IN_TRANSIT`.
- **A11. Blank hub → `UNKNOWN`.** `SF2005` (DAMAGED, no hub) → **Escalate**, listed under hub `UNKNOWN` in the filter.

### Hub and payment
- **A12. Hub = hub of the latest attempt.** `SF1004` PNQ-HADP → BLR-WHFD, `SF1010` BLR-WHFD → PNQ-HADP, `SF1025` BLR-WHFD → PNQ-HADP.
- **A13. Payment issues are flagged, not used in decisions.** Payment mode changes: `SF1004`, `SF1007`, `SF1008`, `SF1025`. COD with `cod_amount` 0: `SF1001`, `SF1003`, `SF1005`, `SF1018`, `SF1028`. Show in a "Data notes" column.

