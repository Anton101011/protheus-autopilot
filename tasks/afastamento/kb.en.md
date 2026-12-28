# Leave

Enters into Protheus → Personnel Management → **Leave File** the sick notes / leaves of the "Lançamentos" sheet whose Status = PRONTO.

![Page (test data)](page_afastamento.png)
![Result Excel (test data)](excel_afastamento.png)

## What happens for each record

Search the registration → green row (purple / pink br_pink is an old record from a transfer, not used) → Maintenance → page through all records to avoid duplicates → new row → Absence Code → Leave Dt. (closed period warning → Yes) → Days No. (checks the system end date = Excel Data Fim) → CID (empty = not filled; F3 → ICD → first row → OK) → Confirm → Success record changed → Close.

## English UI

The script uses the English column and button names (Registration, Name, Maintenance, Confirm). Log in to Protheus choosing English, otherwise the card stays on "Log in".

## Result status

| Status | Meaning |
|---|---|
| ✅ Done | added and saved |
| ➖ Already there | the system already has the same code and start date; nothing added (no duplicates) |
| ⚠ Overlap | the dates overlap an existing record; the system refuses it; check with HR whether it is a duplicate note |
| ❌ Failed | not saved; read the detail |

Check mode: ✅ Recorded, ❌ Missing, ⚠ Mismatch (days / end date / CID differ from the Excel), ❓ Not found.

## Overlap: what to do

Message Different entry for the same date or leave interval is not allowed → ⚠ Overlap, nothing added. Usually another note already covers the period: check with HR whether it is a duplicate; if it must be entered, adjust the existing record by hand first.

## CID not found

The CID is searched with F3 → ICD (with a dot, e.g. A08.3) and compared without the dot; if the ICD search finds nothing, the window is closed and the code typed straight into the cell. U-codes (U10.9, U07.2) are not in the ICD table → failed; confirm the code with HR.

## Leave after dismissal

Message Unable to register leave with date later than employee dismissal → the system refuses leave after the dismissal date; failed; confirm with HR.

## Popups

Closed period → Yes; Success record changed → Close; There are changes not saved → Exit page (never Save); unknown popup → the maintenance page is closed without saving, the row is marked failed and the next one starts. It only stops (card "Stopped") when 4 tries cannot get back to the main page: click Show, close the maintenance page without saving, then Resume.

## Reruns and retries

Done / Already there / Overlap rows are never redone. Transient failures (Confirm without answer, wrong read-back) get one automatic retry at the end of each batch; failures that always repeat (CID, system message, row selection) do not.

## Summary Excel

Sheets "Revisão manual" (reason + suggested action), "Resultado resumo" per batch, result columns at the end of "Lançamentos" (green = fine, red = check, yellow = mismatch / overlap) and "Execução" with the detail. The original Excel does not change.
