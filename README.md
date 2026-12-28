# Protheus 自动驾驶 v2 · Protheus Autopilot v2

[中文](#中文) · [Português](#português) · [English](#english)

![](docs/acceptance/img/ui_zh_running.png)

![](docs/acceptance/img/ui_zh_dashboard.png)

## 中文

一个工具做 TOTVS Protheus 的四个批量流程：**请假录入**（Leave File）、**家属导入**（Dependants）、**离职勾选**（Supplemental Termination in Batches）、**批量调动**（Transfers）。选一个 Excel，工具按表头自动认出流程。

- **请假 / 家属**：开 2～6 个浏览器窗口，共用一个队列自动分活（每次领 5 人，先做完的先领），断线、刷新后接着做，不重做。
- **离职**：只勾选，不取消已勾的人，**永远不点 Calculate**；有试运行（只查不点）。
- **调动**：每组 20 人，**每组只有过滤由你做**；之后注入、勾选、填写、提交、弹窗规则、核查、写回 Excel 全自动，再给你下一组的过滤器。可以开 1～3 个窗口。**Transfer of Processes 一直人工**。
- **左侧菜单切换任务，几个任务可以同时跑**；看板（指标 + 4 张图，按时间段 / 任务筛选）、历史记录（每次运行、每个人的结果、搜索）、快照，导出 Excel / PNG / PDF。
- **安全**：敏感异常（残障 / No Age Limit、Kinship 为空、调岗、分支不符）只标「待人工确认」，不改。恢复现场时只点 Exit / Cancel / Close / OK，不点 Confirm / Save。用你自己登录的浏览器，账号密码不经过工具。
- 结果写回 Excel（中葡双语），每 3 分钟自动保存。界面和手册都有中文、葡语、英语三种语言。
- **AI 助手**（右下角，可选）：读当前页面；发出前把姓名、CPF、CID、工号打码；数字由程序算，回答标出处；无关问题不调用 AI。提示词按模块可改、有版本。key 用 Windows 加密存在本机。

**使用**：下载 [Releases](../../releases) 里的 `ProtheusAutopilot.exe`，双击运行，点左下角 **手册**。不需要安装 Python。电脑要有 Edge WebView2（Windows 10/11 自带）。

## Português

Uma ferramenta para quatro processos em lote do TOTVS Protheus: **Afastamentos** (Leave File), **Dependentes** (Dependants), **Rescisões em lote** (Supplemental Termination in Batches) e **Transferências** (Transfers). Escolha a planilha: o fluxo é reconhecido pelo cabeçalho.

- **Afastamentos / Dependentes**: 2 a 6 janelas do navegador dividem uma fila (5 pessoas por vez; quem termina primeiro pega o próximo lote). Depois de queda ou recarga, continua sem refazer.
- **Rescisões**: só marca, nunca desmarca e **nunca clica em Calculate**; há modo de teste (só procura).
- **Transferências**: grupos de 20; **em cada grupo você só faz o filtro**; injetar, marcar, preencher, enviar, regras de pop-up, conferência e gravação no Excel são automáticos, depois vem o filtro do próximo grupo. 1 a 3 janelas. **Transfer of Processes é sempre manual**.
- **Menu à esquerda troca de tarefa, várias rodam ao mesmo tempo**; painel (indicadores + 4 gráficos, por período / tarefa), histórico (execuções, resultado por pessoa, busca), snapshots, exportação Excel / PNG / PDF.
- **Segurança**: casos sensíveis (deficiência / No Age Limit, Kinship vazio, transferido, filial diferente) ficam em "Verificação manual", sem alteração. Na recuperação só clica Exit / Cancel / Close / OK, nunca Confirm / Save. Usa o seu próprio navegador logado.
- Resultado gravado na planilha (zh + pt), salvo a cada 3 minutos. Tela e manual em chinês, português e inglês.
- **Assistente de IA** (canto inferior direito, opcional): lê a tela atual; nomes, CPF, CID e matrículas são mascarados antes do envio; números calculados pelo programa, respostas com fontes; perguntas fora do assunto não chamam a IA. Prompts por módulo, com versões.

**Uso**: baixe `ProtheusAutopilot.exe` em [Releases](../../releases), abra com dois cliques e clique em **Manual** (canto inferior esquerdo). Não precisa de Python; precisa do Edge WebView2 (já vem no Windows 10/11).

## English

One tool for four TOTVS Protheus batch flows: **Leave File**, **Dependants**, **Supplemental Termination in Batches** and **Transfers**. Pick the Excel file; the flow is recognised from its header.

- **Leave / Dependants**: 2–6 browser windows share one queue (5 people at a time; whoever finishes first takes the next batch). After a disconnect or reload it resumes without redoing anything.
- **Termination**: ticks only, never unticks, **never clicks Calculate**; dry-run mode finds people without clicking.
- **Transfers**: groups of 20; **in each group you only do the filter**; injecting, ticking, filling, submitting, popup rules, checking and writing Excel are automatic, then you get the next group's filter. 1–3 windows. **Transfer of Processes stays manual**.
- **The left menu switches task, several run at once**; dashboard (KPIs + 4 charts by period / task), history (runs, per-person results, search), snapshots, export to Excel / PNG / PDF.
- **Safety**: sensitive cases (disability / No Age Limit, empty Kinship, transferred, branch mismatch) are marked "manual check" and left unchanged. Recovery only clicks Exit / Cancel / Close / OK, never Confirm / Save. It uses your own logged-in browser.
- Results go back into the Excel (zh + pt), saved every 3 minutes. UI and manual in Chinese, Portuguese and English.
- **AI assistant** (bottom right, optional): reads the current page; names, CPF, CID and registrations are masked before sending; numbers are computed by the program and answers cite sources; off-topic questions never reach the AI. Per-module prompts with versions.

**Use**: download `ProtheusAutopilot.exe` from [Releases](../../releases), double-click it, then click **Manual** (bottom left). No Python needed; needs Edge WebView2 (built into Windows 10/11).

## 开发 · Desenvolvimento · Development

```
pip install -r requirements.txt pyinstaller pytest pillow
python -m pytest -q             # 回归测试 · testes · tests (needs Chrome + node)
python -m tests.shots           # 验收截图 · capturas · screenshots → docs/acceptance/
python build_exe.py             # → dist/ProtheusAutopilot.exe
```

验收报告 · Relatório de aceite · Acceptance report: [docs/acceptance/REPORT.md](docs/acceptance/REPORT.md)

截图和测试只用假数据。真实的 Excel、登录网址（`default_url.txt`）和结果都不进仓库，`tools/guard.py` 在提交前检查。
Screenshots and tests use fake data only; real spreadsheets, the login URL and results never enter the repository (`tools/guard.py` checks before each commit).

v1 (Tk interface, console-script transfers): [protheus-autopilot](https://github.com/Anton101011/protheus-autopilot). Merges [protheus-afastamento](https://github.com/Anton101011/protheus-afastamento) and [protheus-transfer](https://github.com/Anton101011/protheus-transfer), plus the dependants and termination tools.
