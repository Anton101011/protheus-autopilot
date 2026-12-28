# Transfers

Automates Protheus batch transfers (Personnel Management → **Transfers**, GPEA180) from an Excel list: splits it into groups of 20, generates the filter and a script that ticks, fills and confirms, checks person by person whether the transfer worked and writes the result back to Excel (with a Chinese/Portuguese summary). As in v2 it is **not fully automatic**: you filter and start each group, and **Transfer of Processes is always manual**.

![Transfers](ui_en_transfer.png)

![Result Excel (test data)](excel_transfer.png)

## Preparation

The list needs the columns Matricula, CPF, Nome…, Filial PARA, Centro de custo PARA. Click "Choose Excel" (or copy the whole table with its header and click "Paste Excel table (with header)"). The program checks registration (6 digits), CPF (11 digits), branch / CC filled and duplicates; if something is wrong it lists it and asks whether to continue, and those people's groups get ⚠. Each group's files go to Desktop\Transfer_<list name>\.

## Each group, step by step

1. Select the group → "Copy filter" → in Protheus Transfers paste it into the filter expression and open the selection page.
2. "Copy full script" → F12 → Console → Ctrl+V → Enter; or click "⚡ Inject into browser" to run it straight in the tool's browser (the first click opens the browser so you can log in). The script: ticks → Confirm → checks the count → fills Branch / CC / Dep. / Process → if someone errors, Cancel, exclude and start again → Confirm → popups → report → Exit.
3. **Transfer of Processes: the script STOPS and waits.** Fill Period To / Payment Nr. To and click Confirm; the script carries on by itself.
4. At the end: `copy(__run.json())` in the console → "Paste result → write Excel".

To exclude someone from the group, fill "Exclude registrations" before copying the script.

## Confirm or Cancel: what to click on each screen

| Screen / popup | Normal | When to click the other |
|---|---|---|
| Selection (Transfers) | Confirm (the script clicks) → Transfer Data | Wrong count or wrong ticks → the script stops; click Cancel and redo the filter |
| Transfer Data | All filled, no error → Confirm | Someone errors → Esc + Cancel (the system clears the ticks); exclude that person and tick again |
| Confirm transfer? (irreversible) | Yes | Wrong list or data → No (your decision; the script never clicks No by itself) |
| Dismissed. Continue? | Default: the script STOPS and asks. Dismissed people need no transfer | Transfer anyway: Yes and run `__y.resume()`. Do not transfer: No and run `__run.stop()` (then redo the group without that person) |
| pending approval… Continue? | Yes (data pending approval is not transferred) | |
| NCC fornecedores… atualizar? | Sim | |
| Preparing files… Wait | Wait for it to go away. Do NOT click Cancel | |
| Transfer of Processes | Fill Period To / Payment Nr. To → Confirm (always manual) | |
| Print dialog | OK | |
| Printing Manager | Look at the report → Exit | |
| Unknown popup | The script stops. Take a screenshot, decide; if it will come back, add a rule | |

## Settings: popup rules and steps

"Settings" tab on the right. Popup rules: keyword (regular expression, case-insensitive) → action. Actions: yes (Yes/Sim), no (No/Não), continue (Continue/Continuar), ok, confirm, cancel, stop (stop and ask) or the exact button text. Popups with no rule always stop.

Steps: each one is "automatic" or "wait for me". With "wait for me" the script tells you what to click and continues when it sees the next screen (or run `__run.next()`). Rules can be exported / imported (JSON) so the whole team uses the same set. Changed the settings? Copy the script again. When the script stops on a popup: handle it on the page and run `__y.resume()`.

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

Go back to the Transfers main page. "Copy check script" (selected groups, all, or only the typed registrations; tick "⚡ Inject into browser" to run it directly) → console → Ctrl+V → Enter → `await __v.start({ limit: 3 })` to try; then `await __v.start()`. People already ✅ / ➖ are skipped (`redo: true` re-checks all). At the end: `copy(__v.json())` → "Paste result → write Excel".

## Redo

"Make redo groups…": choose the categories (default: both ❌), add or exclude registrations and confirm. New groups (e.g. G15, G16) appear in the list marked "redo", with filter and script. ✅ people never go in. "Re-check pending (⚠/❓)": checks only those people again before you decide.

## When the script stops

| Message | What to do |
|---|---|
| The search is set to "…" | Click ||| left of the search box and choose Registration / Matrícula |
| Nobody was ticked | Check the filter and that you are on the selection page |
| Count does not match | Read [go]: who is missing / extra. Cancel and redo |
| Filter lost | Filter again and run the command shown (with skip) |
| Unknown popup / stop rule | Handle it on the page and run `__y.resume()` |
| Fill error | The script excludes that person and starts again (up to 5 rounds) |

Do not take a screenshot between copying and pasting: it replaces the clipboard.

## Generated Excel

Summary (first sheet): per group total, ✅, ➖, ❌, ⚠/❓, not checked, % done = (✅ + ➖) ÷ total; list of pending people; rules. Columns added to the list: group, execution (submit time or excluded), check result (green = transferred, grey = dismissed, red = not transferred, yellow = to check), evidence (branch and legend found), check time.
