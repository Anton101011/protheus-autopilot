"""生成图标 icon.ico / icon.png 和启动画面 splash.png（方向盘 = 自动驾驶）。python make_icon.py"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
S = 1024


def mark(size):
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for y in range(S):                      # 蓝色竖向渐变圆角方块（和 v8.1 / 家属同一套颜色）
        c = tuple(int(a + (b - a) * y / S) for a, b in zip((37, 99, 235), (15, 23, 42)))
        d.line([(0, y), (S, y)], fill=c + (255,))
    mask = Image.new('L', (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, S - 1, S - 1], radius=220, fill=255)
    im.putalpha(mask)
    d = ImageDraw.Draw(im)
    w, c, r = (255, 255, 255, 255), S // 2, 330
    d.ellipse([c - r, c - r, c + r, c + r], outline=w, width=86)                 # 方向盘外圈
    d.ellipse([c - 92, c - 92, c + 92, c + 92], fill=w)                          # 中心
    d.line([(c - r + 40, c + 20), (c + r - 40, c + 20)], fill=w, width=78)       # 左右辐条
    d.line([(c, c), (c, c + r - 40)], fill=w, width=78)                          # 下辐条
    d.polygon([(c + 210, 150), (c + 330, 150), (c + 250, 300)], fill=(250, 204, 21, 255))   # 黄色闪电角标
    return im.resize((size, size), Image.LANCZOS)


if __name__ == '__main__':
    mark(256).save(HERE / 'icon.png')
    mark(64).save(HERE / 'ui' / 'icon.png')      # 界面左上角的图标（exe 里网页只能读 ui/ 里面的文件）
    mark(256).save(HERE / 'icon.ico', sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    sp = Image.new('RGB', (520, 260), (245, 247, 251))
    sp.paste(mark(120), (36, 70), mark(120))
    d = ImageDraw.Draw(sp)
    f1, f2 = ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc', 30), ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 15)
    d.text((180, 86), 'Protheus 自动驾驶', font=f1, fill=(15, 23, 42))
    d.text((182, 134), 'Autopilot · 请假 · 家属 · 离职 · 调动', font=f2, fill=(100, 116, 139))
    d.text((182, 160), '启动中… · Iniciando… · Starting…', font=f2, fill=(37, 99, 235))
    sp.save(HERE / 'splash.png')
    print('ok')
