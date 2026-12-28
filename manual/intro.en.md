# Protheus Autopilot · User manual

One tool for 4 jobs: **Leave**, **Dependants**, **Termination in Batches** and **Transfers**. Choose an Excel file: the tool recognises the flow from the header, opens the browser itself, injects the script, splits the work between windows, skips whatever gets stuck and writes a summary Excel at the end. The original Excel is never changed.

![Main window](ui_en_running.png)

## Install and first start

1. Copy the `ProtheusAutopilot` folder to the Desktop and open **Protheus 自动驾驶** (or `ProtheusAutopilot.exe`).
2. Windows may say "Windows protected your PC" (the program is not digitally signed): click "More info" → "Run anyway".
3. Chrome or Edge must be installed. The tool uses its own browser profile and does not touch your everyday browser.
4. Switch 中 / Pt / En at the bottom left; windows that are running are not affected. The menu on the left switches task, and several tasks can run at once; the dot in the menu is the state (blue = running, orange = waiting for you, red = stuck, green = done).

![When finished](ui_en_done.png)

## How the flow is recognised

| Flow | Excel header | Protheus page |
|---|---|---|
| Leave | sheet "Lançamentos": Lote, Matrícula, Colaborador, Código Ausência, Data Afastamento, Dias, Data Fim, CID, Status | Leave File |
| Dependants | SRA (or Nome do Colaborador), Filial, optional Data Admissão | Dependants |
| Termination in Batches | column A Filial, B Matricula, C Nome | Supplemental Termination in Batches |
| Transfers | Matricula, CPF, Nome, Filial PARA, Centro de custo PARA | Transfers |

If no flow matches, a message lists the headers each flow expects.

## Step by step (Leave / Dependants / Termination)

1. **Choose Excel**. The top shows the flow, the count and the Excel rows; under "Range" you can do only part of it (From row / to / Max / Only rows).
2. Choose the **Action** (mode) and the number of **Windows**, click **Open browser**. The first time, log in in each window: **pick English as the language at login** and open the flow's page. If the browser opens a blank page, type your company's Protheus address; the tool remembers it.
3. When the card says **Ready**, click **▶ Start**. Or click "▶ Start" straight away: closed windows open and start as soon as they are ready.
4. The summary Excel is saved every 3 minutes and at the end: `<name>_resultado.xlsx` (check mode: `<name>_复核_resultado.xlsx`). You can also click **Build summary Excel** at any time.

### Modes

| Flow | Mode | What it does |
|---|---|---|
| Dependants | Enter (import + maintain) | F11 imports the dependants, then maintains them by the rules |
| Dependants | Check (read-only) | runs again with the same rules; if all is right, nothing is saved |
| Leave | Enter | adds the leave records |
| Leave | Check (read-only) | only compares the system with the Excel |
| Termination in Batches | Tick (no Calculate) | ticks only; never unticks, never clicks Calculate |
| Termination in Batches | Dry run (find only) | only finds people and checks branch and name, clicks nothing |

### Windows share the work

2–6 windows (Termination always uses 1, because the whole table is paged by one window). All rows go into one shared queue; each window takes 5 people at a time (rows of the same employee stay together) and whoever finishes first takes the next batch. If a window is closed, its unfinished people go back to the queue.

### Card status

| Status | Meaning | What to do |
|---|---|---|
| Not started | browser not open yet | Open or ▶ Start |
| Opening… | starting the browser | wait |
| Log in | browser open, not on the right page | log in in English and open the page |
| Ready | right page, script injected | Start |
| Running | working | you can Hide (minimise) it, it keeps going |
| Paused | you paused, or the browser was closed | Resume; if closed, Open browser first |
| Stalled | no progress for 3 minutes | Show the window and fix it; it continues by itself |
| Stopped | the script stopped by itself | read the event log, then Resume |
| Done | the queue is empty | read the summary Excel |
| Result pasted | result from manual mode | Build summary Excel |

Card buttons: **Start**, **Pause**, **Resume**, **Open**, **Hide** / **Show**. Menu ⋯: Copy script (manual fallback), Paste result, Event log.

### Disconnects, reloads, closing the tool

- Progress is saved per row (in the browser, and in the tool every 5 s). After a reload or a timeout back to the login page: log in, open the page; the tool injects again and resumes without redoing anything.
- Closing the tool = pause all: each window finishes its current row and stops, the browsers stay open and the summary Excel is written. When reopened, the tool reconnects to the open browsers.
- Summary open in Excel: while running it only warns and retries; at the end it asks you to close Excel and Retry.
- The PC must not sleep. A minimised or covered window is fine (focus is emulated).

## Safety rules (all flows)

- **Sensitive data is never changed automatically; it is marked for manual check**: disability / No Age Limit, empty or unknown kinship, transferred employee, branch mismatch.
- When recovering from a stall it only clicks Exit page / Cancel / Fechar / Close / OK, **never Confirm, Save or Calculate**.
- Unknown popup: it does not click; it closes the screen or stops and leaves it to you.
- It uses the browser you logged in to yourself; user name and password never pass through the tool. The Protheus address is not in the code repository.

## Transfers (by group, you only do the filter)

Transfers do not use the queue; they go group by group: in each group **you only do the filter**; injecting, ticking, filling, submitting, popup rules, checking and writing Excel are automatic, then you get the next group's filter. You can open 1–3 windows with different groups. **Transfer of Processes is always manual**: when the card says "Fill Transfer of Processes", fill it and click Confirm. Closing the browser by mistake or pausing loses nothing: the group goes back to the queue, and people already submitted and checked ✅ are never submitted again. See the "Transfers" chapter.

![Transfers: waiting for your filter](ui_en_transfer.png)

## AI assistant

Click the **robot icon** at the bottom right; in "Settings → AI service" choose the provider (Anthropic Claude, OpenAI, DeepSeek, Qwen, Kimi, Zhipu, Gemini or any OpenAI-compatible address), the key and the model. The key is encrypted by Windows and stays on this PC.

- The AI **reads the current page**: the open task, progress, each window's state, the dashboard numbers. When you ask about "row 288", a registration or a name, that row's data and result go along.
- **Masked before sending**: names, CPF, CID and 6-digit registrations become codes like P#1, CPF#1, CID#1, R#1; when the answer comes back the real names are put back on this PC.
- **Numbers are computed by the program**; the AI only explains, and each sentence cites its source: [K#] = a part of this manual, [D#] = page / dashboard data. Click "Sources" to read the original.
- Questions unrelated to the tool are refused without calling the AI.
- The AI never advises changing sensitive data or skipping the manual check. On the dashboard an answer can go onto the dashboard with "Add to dashboard" and be saved with the snapshot.

![AI assistant](ui_en_ai.png)

## Dashboard, history, export and snapshots

Every time the summary Excel is written, each row's result goes into the local history (`%APPDATA%\ProtheusAutopilot\history.db`, nothing is uploaded).

- **Dashboard**: pick the period (today / 7 days / 30 days / all) and the task; see total processed, success rate, manual check, failures, average time per record and 4 charts: records per day, result mix, top 10 reasons, by task. Each chart can be saved as PNG; "Excel (data)" exports the runs; "PDF" uses print → save as PDF. In the assistant ask for a "Summary of this period" and the AI writes it from the chosen period's numbers.
- **Snapshot**: saves the current dashboard (numbers + filters + AI conclusion); open it later in "History → Snapshots", the numbers do not change.
- **History**: runs by period / task; click one to see each person's result and export it; "Search registration / name" shows one person across all runs; "AI answers" keeps the questions and answers.

![Dashboard](ui_en_dashboard.png)

## Prompts

On the "Prompts" page each module (general, the four tasks, dashboard / history) can have an extra prompt, added after the base rules (manual and page data only, cite sources, never suggest changing sensitive data; those cannot be changed). Try it with "Try it", and if you like it "Save as new version"; older versions come back with "Use", and "Default" goes back to the shipped version.

## Fallback: paste in the console

If company policy does not let the tool control the browser: card ⋯ → Copy script → F12 → Console → paste and Enter; at the end run `copy(__a.json())` in the console, back on the card ⋯ → Paste result, then build the summary Excel.
