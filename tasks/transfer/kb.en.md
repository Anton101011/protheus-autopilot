# Transfers

Automates Protheus batch transfers (Personnel Management → **Transfers**, GPEA180) from an Excel list, mode "By group": groups of 20. **In each group you only do the filter**; once the selection page is open the tool injects the script, ticks, fills, submits, handles popups by the rules, goes back to the main page to check registration by registration, writes the result to Excel (Chinese/Portuguese summary) and hands you the next group's filter. **Transfer of Processes is always manual**. You can open 1–3 windows, one group each.

![Transfers](ui_en_transfer.png)

![Result Excel (test data)](excel_transfer.png)

## Preparation

The list needs the columns Matricula, CPF, Nome…, Filial PARA, Centro de custo PARA. Click "Choose Excel" (or copy the whole table with its header and click "Paste Excel table (with header)"). The program checks registration (6 digits), CPF (11 digits), branch / CC filled and duplicates; if something is wrong it lists it and asks whether to continue, and those people's groups get ⚠. Each group's files go to Desktop\Transfer_<list name>\.

## Each group, step by step

1. Choose the list and the number of windows (1–3) and click "Start". Each window takes a group; its filter is already copied and the card shows "Waiting for your filter".
2. In that window's Protheus Transfers, paste the filter and open the selection page. Only when it recognises the page and the people match does the tool inject the script: ticks → Confirm → checks the count → fills Branch / CC / Dep. / Process → if someone errors, Cancel, exclude and start again → Confirm → popups → report → Exit. Lost the clipboard? "Copy filter again".
3. **Transfer of Processes: the card shows "Fill Transfer of Processes".** Fill Period To / Payment Nr. To and click Confirm; the tool carries on.
4. After submitting, the card shows "Back to the main page to check": go back to the Transfers main page (search by Registration); the tool is "Checking", writes Excel and gives that window the next group.
5. Don't want this group: "Skip group". Closed the browser by mistake: the group goes back to the queue; click "Open browser" and log in again. "Pause" stops at any time, "Resume" carries on.

To exclude people, fill "Exclude registrations" before starting. People already checked ✅ are never submitted again. Manual way: the table's "⋯" menu has "Copy filter", "Copy script" and "Paste console result".

## Confirm or Cancel: what to click on each screen

| Screen / popup | Normal | When to click the other |
|---|---|---|
| Selection (Transfers) | Confirm (the script clicks) → Transfer Data | Wrong count or wrong ticks → the script stops; click Cancel and redo the filter |
| Transfer Data | All filled, no error → Confirm | Someone errors → Esc + Cancel (the system clears the ticks); exclude that person and tick again |
| Confirm transfer? (irreversible) | Yes | Wrong list or data → No (your decision; the script never clicks No by itself) |
| Dismissed. Continue? | Default: the script STOPS and asks. Dismissed people need no transfer | Transfer anyway: Yes, then "Done, continue". Do not transfer: No, then "Skip group" (then redo the group without that person) |
| pending approval… Continue? | Yes (data pending approval is not transferred) | |
| NCC fornecedores… atualizar? | Sim | |
| Preparing files… Wait | Wait for it to go away. Do NOT click Cancel | |
| Transfer of Processes | Fill Period To / Payment Nr. To → Confirm (always manual) | |
| Print dialog | OK | |
| Printing Manager | Look at the report → Exit | |
| Unknown popup | The script stops. Take a screenshot, decide; if it will come back, add a rule | |

## Settings: popup rules and steps

"Settings → Transfers". Popup rules: keyword (regular expression, case-insensitive) → action. Actions: yes (Yes/Sim), no (No/Não), continue (Continue/Continuar), ok, confirm, cancel, stop (stop and ask) or the exact button text. Popups with no rule always stop and the card shows "Popup stopped": handle it on the page and click "Done, continue".

Steps: each one is "automatic" or "wait for me". With "wait for me" the card tells you what to click and continues when it sees the next screen (or click "Done, continue"). Rules can be exported / imported (JSON via the clipboard) so the whole team uses the same set. Changed settings apply from the next group.

## How the check result is decided

On the Transfers main page the script searches each registration (the search box must search by Registration / Matrícula: click ||| on its left).

| Result | How it is decided |
|---|---|
| ✅ Transferred | There is a record in Filial PARA and the cost centre matches. Usually: new branch green dot, origin pink dot (br_pink) |
| ➖ Dismissed, no transfer needed | Only the origin record exists and it is dismissed (red dot, br_vermelho). Counts as done |
| ❌ Not transferred | Only the origin record exists, active (br_verde) or on leave / holiday (br_amarelo). Still needs the transfer |
| ⚠ Cost centre mismatch | There is a record in the new branch but the CC differs from the Excel |
| ❓ Not found / to check | The registration was not found, or the legend is unknown. Check by hand |

## Check and write back to Excel

Each group is checked and written by itself after submitting; no script to copy. To check again: click groups in the table (Ctrl for several) → "Check selected", or "Check all", "Re-check pending", "Only these registrations". People already ✅ / ➖ are skipped. "Build summary Excel" at any time; if Excel has the file open the tool says so and retries later. A result run by hand in the console: `copy(__v.json())` → "Paste console result".

## Redo

"Make redo groups…": choose the categories (default: both ❌), add or exclude registrations and confirm. New groups (e.g. G15, G16) appear in the list marked "redo", with filter and script. ✅ people never go in. "Re-check pending (⚠/❓)": checks only those people again before you decide.

## When the script stops

| Message | What to do |
|---|---|
| The search is set to "…" | Click ||| left of the search box and choose Registration / Matrícula |
| Nobody was ticked | Check the filter and that you are on the selection page |
| Count does not match | Read [go]: who is missing / extra. Cancel and redo |
| Filter lost | Filter again and click "Done, continue" |
| Unknown popup / stop rule | Handle it on the page and click "Done, continue" |
| Fill error | The script excludes that person and starts again (up to 5 rounds) |

Do not take a screenshot between copying and pasting: it replaces the clipboard.

## Generated Excel

Summary (first sheet): per group total, ✅, ➖, ❌, ⚠/❓, not checked, % done = (✅ + ➖) ÷ total; list of pending people; rules. Columns added to the list: group, execution (submit time or excluded), check result (green = transferred, grey = dismissed, red = not transferred, yellow = to check), evidence (branch and legend found), check time.
