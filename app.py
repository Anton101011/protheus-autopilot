"""Protheus 自动驾驶 · Autopilot — 桌面窗口（pywebview + WebView2）里是 ui/index.html；四个任务可以同时跑；看板、历史、AI 助手。
python app.py                         打开窗口
python app.py --selftest OUT a.xlsx…  exe 自检：认流程 → 读表 → 生成脚本 → 空结果写回 → 知识库检索 → 界面文件齐全"""
import sys
import threading
import time
from pathlib import Path

ROOT = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent))


def selftest(outdir, files):
    import tasks
    from engine import ai, cdp
    out, lines = Path(outdir), []
    out.mkdir(parents=True, exist_ok=True)
    for f in files:
        t = tasks.detect(f)
        d = t.read(f)
        if t.ID == 'transfer':
            from tasks.transfer import core as tc
            st = {'people': d, 'groups_of': {p['reg']: 1 for p in d}, 'status': {}, 'src': str(f)}
            (out / 'transfer_run.js').write_text(tc.run_script(1, d[:20]) + tc.verify_script(d, st['groups_of']), encoding='utf-8')
            tc.write_excel(st, out / 'transfer_状态.xlsx')
        else:
            for m in t.MODES:
                (out / f'{t.ID}_{m}.js').write_text(t.script(d, m, 'pt', '_w1') + t.cmd(m, [x['row'] for x in d]), encoding='utf-8')
            t.writeback(f, ['{"results": {}}'], t.MODES[0], 'pt', out / f'{t.ID}_resultado.xlsx')
        lines.append(f'{t.ID}={len(d)}')
    hit = ai.Brain().secs[ai.Brain().idx.rank('No Age Limit', 1)[0]]['title'].split(' · ')[-1].replace(' ', '_')
    ui = 'ok' if all((ROOT / 'ui' / f).exists() for f in ('index.html', 'app.css', 'app.js', 'i18n.js', 'views.js', 'vendor/echarts.min.js')) else 'missing'
    (out / 'selftest.txt').write_text(f"OK {' '.join(lines)} browsers={sorted(cdp.find_browsers())} kb={hit} ui={ui}", encoding='utf-8')


def main():
    import webview
    from engine.api import Api
    api = Api()
    titles = {'zh': 'Protheus 自动驾驶', 'pt': 'Protheus Piloto Automático', 'en': 'Protheus Autopilot'}
    win = webview.create_window(titles[api.cfg['lang']], url=str(ROOT / 'ui' / 'index.html'), js_api=api, width=1360, height=880,
                                min_size=(1120, 720), background_color='#F6F7FB')
    api.window = win

    def ticker():
        while True:
            api.tick()
            time.sleep(1)
    threading.Thread(target=ticker, daemon=True).start()

    def shown():
        try:
            import pyi_splash     # exe 启动画面：窗口出来就关掉
            pyi_splash.close()
        except ImportError:
            pass
    win.events.shown += shown
    win.events.closing += api.close          # 关软件 = 全部暂停、存进度、写一次汇总
    webview.start(gui='edgechromium', private_mode=False, storage_path=str(api.appdir / 'webview'))


if __name__ == '__main__':
    if len(sys.argv) >= 3 and sys.argv[1] == '--selftest':
        selftest(sys.argv[2], sys.argv[3:])
    else:
        main()
