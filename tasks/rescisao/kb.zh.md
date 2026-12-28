# 离职勾选

在 Protheus **Supplemental Termination in Batches**（批量补充离职）页面，按 Excel 名单（A 列 Filial、B 列 Matricula、C 列 Nome，第一行表头）把对应员工勾上。**只勾选，从不取消勾选，从不点 Calculate**：勾完由你自己检查，再决定点不点 Calculate。

![页面（测试数据）](page_rescisao.png)
![结果 Excel（测试数据）](excel_rescisao.png)

## 准备

1. 登录 Protheus（English），打开 Supplemental Termination in Batches，筛选出要处理的员工列表。
2. 表格要按 Registration 升序排列（默认就是）。
3. 工具里选 Excel → 模式选「试运行（只找人，不点）」先跑一遍，看结果没问题再选「勾选（不点 Calculate）」。

窗口固定 1 个：整张表只能由一个窗口从头翻到尾。

## 怎么找人

脚本先翻到名单里最小的工号，然后一屏一屏往下翻（PageDown），在当前屏幕上找名单里的人：

- 网点不一致（表格 Branch 不以 Excel Filial 开头）→ ❌ 跳过-分支不一致，不勾。
- 姓名对不上（两边姓名互不为前缀）→ ❌ 跳过-姓名不一致，不勾。
- 已经勾上 → ✅ 原本已勾。
- 没勾 → 先单击选中这一行，再双击勾选，回读确认 → ✅ 成功；回读不对 → ❌ 失败。
- 翻页间隙里、屏幕范围内但表格里没有、翻到末尾都没看到 → ❌ 未找到。

## 结果状态

| 状态 | 意思 |
|---|---|
| ✅ 成功 · Marcado | 这次勾上的 |
| ✅ 原本已勾 · Já marcado | 本来就勾着，没动 |
| ➖ 试运行-找到 · Simulação - encontrado | 试运行找到了，没点 |
| ❌ 跳过-分支不一致 · Pulado - filial diferente | 网点和 Excel 不一样，没勾 |
| ❌ 跳过-姓名不一致 · Pulado - nome diferente | 姓名和 Excel 不一样，没勾 |
| ❌ 未找到 · Não encontrado | 表格里没有这个工号 |
| ❌ 失败 · Falha | 没勾上，看说明 |

## 自动停下

连续 3 次失败、或表格没有按 Registration 升序排列时自动停下（卡片「中途停了」）。重跑时，成功和原本已勾的人跳过，其他人（试运行、失败、未找到）重新处理。

## 汇总 Excel

原表后面加 3 列：结果 · Resultado、说明 · Detalhe、时间 · Hora（绿 = 勾上 / 灰 = 试运行 / 红 = 要看），另有「总结 · Resumo」统计页。原 Excel 不动。

## 勾完之后

工具不会点 Calculate。请在页面上核对勾选的人数和名单，确认无误后自己点 Calculate；有疑问就不要点，先处理红色的行。
