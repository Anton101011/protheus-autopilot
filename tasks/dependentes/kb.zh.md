# 家属导入

按 Excel 名单（表头 SRA 或 Nome do Colaborador、Filial，可选 Data Admissão）逐人处理 Protheus → **Dependants**：搜姓名 → 选中员工 → F11 导入家属 → Maintenance → Branch 选网点 → 按 Kinship 填 eSoc Dp Tp、Fam.Al. D.C. → Confirm 保存。

![页面（测试数据）](page_dependentes.png)
![结果 Excel（测试数据）](excel_dependentes.png)

## 找人规则

搜索框最多 28 个字符：用姓名前 28 个字符搜；系统 Name 字段 30 个字符，前 30 个字符必须完全一致才算找到。同名多条：先按 Filial（Branch 以 Filial 开头），同网点仍多条再按入职日期 Data Admissão；还分不出 → 失败 · 同网点多条数据。同一 Registration 出现在多个网点（紫 = 调岗旧记录，绿 = 在职）→ **待人工确认 · 调岗员工**，不导入不维护。唯一记录但网点 ≠ Excel Filial → **待人工确认 · 网点不一致**。

## F11 导入

Dependentes Importados → 成功，进维护；Já existem dependentes（已导入过）→ 仍进维护复核；Não existem dependentes → 失败 · 无可导入家属（请 RH 核对导入源）；其他 NÃO Importados → 失败。

## 维护规则

Kinship 只读、以它为准：C - Spouse/Partner → eSoc 01；F - Child → 03；E - Stepchild → 02；P - Father/Mother → 02；O - Aggregated/Others → 02（且 IT Dep. Type = Not Dependent、Fam.Al = Not Dependent）。Fam.Al 只对 F：未满 14 岁 → 2 - Up to 14；满 14 岁（含生日当天）→ 3 - Not Dependent。值已经对的不改；全对就直接 Close，不点 Confirm。

**敏感情况一律待人工确认、脚本不改**：Fam.Al = No Age Limit（需残障证明）、Disab Dep 有值（残障家属）、Kinship 为空或无法识别、DOB 无法识别、页面家属数少于 F11 导入数。

## 卡住会怎样

遇到不认识的弹窗、超时（F11 后没弹窗、Branch 窗口没出现、点 OK 后没进维护页、Confirm 没反应）、填写失败时，脚本只点 Exit page / Cancel / Fechar / Close / OK 把现场关掉（从不点 Confirm / Save，不会存半截数据），把这个人记为「待确认」并跳过，接着做下一个。每批做完后自动把跳过的人重试一次；还不行在 Excel 里显示「跳过 · Pulado」。只有连续 8 次都关不回主列表、或连续 3 次搜索出错才真正停下（卡片「中途停了」）。

## 记录被其他用户占用

Confirm 后提示 The record number … of File SRA is blocked by another User … User name: xxx：别人正在别的模块（例如 PONA040 考勤）打开这个员工。脚本跳过，最后重试；还被占用就请那位同事关掉后再跑这一行。

## 复核

「复核」= 同样规则再跑一遍（F11 会提示已存在，然后逐个家属核对）：全部正确就 Close 不保存，结果「无需处理 · 已维护·核对无误」；有填错的会改正并保存。复核结果单独出 Excel，不覆盖第一轮。

## 结果 Excel 怎么看

最右 10 列中葡双语：结果（绿 成功 / 灰 无需处理 / 黄 待人工确认 / 红 失败 / 紫 跳过）、类型、原因说明、处理说明、F11 导入数、页面家属数、脚本核对数、脚本修改数、系统依据（Registration、Branch）、处理时间。另有「总结 · Resumo」和「说明 · Legenda」。Excel 第 1 列 Matrícula 和系统依据里的 Registration 不一致，多半是调岗 / 找到了旧工号。

## 常见失败怎么处理

未找到员工：核对姓名拼写或员工是否已录入系统。姓名不完全一致：看原因里的系统姓名。网点编码不存在：核对 Filial。无可导入家属：请 RH 补录。调岗员工 / 网点不一致：人工确认用哪条记录后手动处理。家属 CPF 不符合规则（A020STIPIR）或必填项为空（OBRIGAT，例如 Gender）：补齐后人工保存。

## 速度

每人约 20–30 秒。4 个窗口约快 3–4 倍；同时开太多会让服务器变慢、超时变多，建议 3–5 个。
