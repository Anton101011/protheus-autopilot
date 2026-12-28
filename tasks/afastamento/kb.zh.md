# 请假录入

把 Excel「Lançamentos」页里 Status = PRONTO 的病假条（atestados / afastamentos）录进 Protheus → Personnel Management → **Leave File**。

![页面（测试数据）](page_afastamento.png)
![结果 Excel（测试数据）](excel_afastamento.png)

## 每条怎么做

搜工号 → 选绿色行（紫色 / 粉色 br_pink 是调动前的旧记录，不选）→ Maintenance → 翻完所有记录防重复 → 新增一行 → Absence Code → Leave Dt.（关账提示点 Yes）→ Days No.（核对系统算出的结束日 = Excel Data Fim）→ CID（空就不填；F3 → ICD 搜索 → 第一行 → OK）→ Confirm → Success record changed 点 Close。

## 为什么要英文界面

脚本按英文界面的列名和按钮工作（Registration、Name、Maintenance、Confirm）。登录 Protheus 时语言要选 English，否则卡片会一直显示「等登录」。

## 结果状态

| 状态 | 意思 |
|---|---|
| ✅ 成功 | 新增并保存成功 |
| ➖ 已存在 | 系统已有同代码、同开始日的记录，没新增（防重复） |
| ⚠ 日期重叠 | 和已有记录日期区间重叠，系统不让录，跳过；要人工确认是不是重复病假条 |
| ❌ 失败 | 没保存，看说明 |

复核模式：✅ 已录、❌ 没录、⚠ 不一致（天数 / 结束日 / CID 和 Excel 不同）、❓ 查不到。

## 日期重叠怎么办

系统提示 Different entry for the same date or leave interval is not allowed → 记为 ⚠ 日期重叠，没新增。一般是同一段时间已有另一张病假条：和 RH 确认是不是重复；如果确实要录，先手动调整已有记录。

## CID 找不到

CID 用 F3 → ICD 搜索（带点，例如 A08.3），比对时忽略点；ICD 里搜不到就关掉窗口直接在格子里输入。U10.9、U07.2 这类 U 码系统 ICD 表里没有 → 记失败，要人工和 RH 确认用哪个代码。

## 离职后的请假

提示 Unable to register leave with date later than employee dismissal → 系统不让录离职日之后的请假，记失败，和 RH 确认是否不录。

## 弹窗怎么处理

关账期 closed period → Yes；Success record changed → Close；There are changes not saved → Exit page（绝不点 Save）；不认识的弹窗 → 不保存关掉维护页，这条记失败，继续下一条。试 4 次都回不到主页面才停下（卡片「中途停了」），这时点「显示」，手动不保存关掉维护页，再点「续跑」。

## 重跑和失败重试

已成功 / 已存在 / 日期重叠的不会重做。偶发失败（Confirm 没反应、回读不对）在每批最后自动再试一次；CID、弹窗提示、选行这类每次都一样的失败不重试。

## 汇总 Excel

「Revisão manual」人工审查页（原因 + 建议）、「Resultado resumo」按批次统计、「Lançamentos」末尾加结果列（绿 = 好、红 = 要看、黄 = 不一致 / 重叠）、「Execução」每条明细。原 Excel 不动。
