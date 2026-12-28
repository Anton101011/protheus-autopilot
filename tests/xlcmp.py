"""两个 Excel 逐格比较：值 + 填充色，所有工作表。返回差异清单（空 = 一致）。"""
import openpyxl

VOLATILE = ('生成时间', 'Gerado em', 'Generated')   # 含当前时间的格子不比


def same(a, b):
    wa, wb = openpyxl.load_workbook(a), openpyxl.load_workbook(b)
    out = []
    if wa.sheetnames != wb.sheetnames:
        return [f'sheets {wa.sheetnames} != {wb.sheetnames}']
    for name in wa.sheetnames:
        x, y = wa[name], wb[name]
        for r in range(1, max(x.max_row, y.max_row) + 1):
            for c in range(1, max(x.max_column, y.max_column) + 1):
                p, q = x.cell(r, c), y.cell(r, c)
                if isinstance(p.value, str) and p.value.startswith(VOLATILE):
                    continue
                if p.value != q.value or (p.fill.fgColor.rgb if p.fill.fill_type else None) != (q.fill.fgColor.rgb if q.fill.fill_type else None):
                    out.append(f'{name}!{p.coordinate}: {p.value!r}/{p.fill.fgColor.rgb} != {q.value!r}/{q.fill.fgColor.rgb}')
    return out
