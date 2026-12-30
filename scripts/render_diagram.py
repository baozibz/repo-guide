"""Render local Chinese diagrams with a headless Edge or Chrome (Python 3.9+)."""
import argparse
import json
import os
import re
import shutil
import struct
import subprocess
import sys
from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory

COLORS = ('blue', 'indigo', 'emerald', 'amber', 'rose', 'slate')
CSS = """
* { box-sizing:border-box; margin:0; overflow-wrap:anywhere }
body { background:white; color:#16243b; font:17px/1.6 "Microsoft YaHei UI","PingFang SC","Noto Sans CJK SC",sans-serif }
main { padding:32px 36px 38px; background:linear-gradient(#f5f9ff,white 180px) }
header { border-top:5px solid #2563eb; padding:18px 0 22px }
h1 { font-size:30px; line-height:1.4; letter-spacing:.01em }
header p, footer { color:#52637a; margin-top:8px }
footer { border-top:1px solid #dbe4f0; padding-top:14px; margin-top:22px; font-size:15px }
.blue,body { --ink:#1754bc; --tint:#edf5ff }
.indigo { --ink:#5141bf; --tint:#f1f0ff }
.emerald { --ink:#067259; --tint:#e7faf3 }
.amber { --ink:#995003; --tint:#fff6de }
.rose { --ink:#b2264b; --tint:#fff0f4 }
.slate { --ink:#405069; --tint:#eef2f7 }
.mono,code { font:600 .92em/1.5 Consolas,"SFMono-Regular",monospace; color:var(--ink);
             background:var(--tint); border-radius:5px; padding:2px 5px }
h2,h3,strong { color:var(--ink); font-size:19px }
.grid,.flow,.lanes,.sequence { display:grid; gap:16px }
.grid { grid-template-columns:repeat(auto-fit,minmax(min(360px,100%),1fr)) }
.card,.lane,.step { background:white; border:1px solid #d8e2ee; border-radius:14px; padding:17px 20px }
.card { border-top:4px solid var(--ink) }
.card p { margin-top:6px }
.lane,.step { display:grid; grid-template-columns:26% 1fr; align-items:center; gap:18px }
.lane { border-left:5px solid var(--ink) }
.flow .step { position:relative; background:var(--tint) }
.flow .step + .step:before { position:absolute; content:"↓"; top:-23px; left:13%; color:#536883; font-weight:bold }
.sequence .step { grid-template-columns:22% 1fr 22%; text-align:center }
.sequence span { border-bottom:2px solid var(--ink); position:relative; padding-bottom:5px }
.sequence span:after { content:""; position:absolute; right:0; bottom:-6px; border:5px solid transparent; border-left:9px solid var(--ink); border-right:0 }
table { width:100%; table-layout:fixed; border-spacing:0 6px; text-align:left }
th,td { padding:13px 16px; background:#f5f8fc; border-right:3px solid white }
th { background:var(--tint); color:var(--ink) }
"""


def find_browser():
    for name in ('msedge', 'google-chrome', 'google-chrome-stable', 'chrome', 'chromium', 'chromium-browser'):
        found = shutil.which(name)
        if found:
            return Path(found)
    paths = []
    if sys.platform == 'win32':
        for key in ('ProgramFiles', 'ProgramFiles(x86)', 'LOCALAPPDATA'):
            if os.environ.get(key):
                root = Path(os.environ[key])
                paths.extend([root / 'Microsoft/Edge/Application/msedge.exe',
                              root / 'Google/Chrome/Application/chrome.exe'])
    elif sys.platform == 'darwin':
        for root in (Path('/Applications'), Path.home() / 'Applications'):
            for app in ('Microsoft Edge', 'Google Chrome', 'Chromium'):
                paths.append(root / f'{app}.app/Contents/MacOS/{app}')
    return next((p for p in paths if p.is_file()), None)


def label(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('标题和单元格应为非空字符串')
    return escape(value)


def template(kind, items):
    if not isinstance(items, list) or not items:
        raise ValueError('items 或 html 应为非空列表')
    if kind == 'html':
        if not all(isinstance(item, str) and item.strip() for item in items):
            raise ValueError('html 片段应为非空字符串')
        return ''.join(items)
    rows = []
    for i, row in enumerate(items):
        if not isinstance(row, list) or not row:
            raise ValueError('每行应为非空数组')
        color = COLORS[i % len(COLORS)]
        if kind == 'matrix':
            if len(items) < 2 or len(row) < 2 or len(row) != len(items[0]):
                raise ValueError('矩阵需要表头、数据行和至少两列，各行应等长')
            cells = []
            for j, value in enumerate(row):
                tag = 'td' if i and j else 'th'
                cells.append(f'<{tag}>{label(value)}</{tag}>')
            rows.append(f'<tr class="{color}">{"".join(cells)}</tr>')
        elif kind == 'sequence':
            if len(row) != 3:
                raise ValueError('时序每行需要发送方、消息、接收方')
            src, message, dst = map(label, row)
            rows.append(f'<div class="step {color}"><strong>{src}</strong><span>{message}</span>'
                        f'<strong>{dst}</strong></div>')
        else:
            if len(row) not in (2, 3) or (len(row) == 3 and row[2] not in COLORS):
                raise ValueError('每行需要标题、说明和可选的主题色')
            cls = {'cards': 'card', 'lanes': 'lane', 'flow': 'step'}[kind]
            color = row[2] if len(row) == 3 else color
            rows.append(f'<div class="{cls} {color}"><h2>{label(row[0])}</h2><p>{label(row[1])}</p></div>')
    body = ''.join(rows)
    if kind == 'matrix':
        return f'<table>{body}</table>'
    return f'<section class="{"grid" if kind == "cards" else kind}">{body}</section>'


def pages(spec, width):
    batch = spec if isinstance(spec, list) else [spec]
    if not batch:
        raise ValueError('至少需要一张图')
    result = {}
    for item in batch:
        if not isinstance(item, dict) or set(item) - {'name', 'title', 'subtitle', 'footer', 'type', 'items', 'html'}:
            raise ValueError('图应为对象，请检查字段名')
        name = item.get('name')
        if not isinstance(name, str) or not re.fullmatch(r'[\w-]+(?:\.png)?', name):
            raise ValueError('name 仅支持文字、数字、下划线、短横线和可选 .png 后缀')
        name = name.removesuffix('.png') + '.png'
        if name.casefold() in result:
            raise ValueError(f'文件名重复：{name}')
        kind = item.get('type', 'html' if 'html' in item else 'cards')
        if kind not in ('cards', 'lanes', 'flow', 'sequence', 'matrix', 'html'):
            raise ValueError(f'未知模板：{kind}')
        key = 'html' if kind == 'html' else 'items'
        if ('items' if key == 'html' else 'html') in item:
            raise ValueError('模板 items 与自定义 html 不能混用')
        body = template(kind, item.get(key))
        title = f'<h1>{label(item["title"])}</h1>' if 'title' in item else ''
        sub = f'<p>{label(item["subtitle"])}</p>' if 'subtitle' in item else ''
        header = f'<header>{title}{sub}</header>' if title or sub else ''
        footer = f'<footer>{label(item["footer"])}</footer>' if 'footer' in item else ''
        # Measure after layout. The nonce allows only our measuring script in local fragments.
        nonce = os.urandom(16).hex()
        result[name.casefold()] = (name, f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src data:; script-src 'nonce-{nonce}'; base-uri 'none'">
<style>{CSS}main {{width:{width}px}}</style>
<body><main>{header}{body}{footer}</main>
<script nonce="{nonce}">
const box = document.querySelector('main');
document.body.dataset.size = box.scrollWidth + 'x' + box.scrollHeight;
</script></body></html>""")
    return result.values()


def render(browser, html, target, width, scale):
    with TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        page = root / 'diagram.html'
        page.write_text(html, encoding='utf-8')
        shot = root / 'diagram.png'
        args = [str(browser), '--headless=new', '--disable-gpu', '--hide-scrollbars',
                '--no-first-run', '--no-default-browser-check', '--disable-background-networking',
                '--disable-extensions', f'--user-data-dir={root / "profile"}',
                f'--force-device-scale-factor={scale}']

        def run(action, height):
            process = subprocess.run([*args, f'--window-size={width},{height}', action, page.as_uri()],
                                     capture_output=True, timeout=60)
            if process.returncode:
                raise ValueError(f'{target.name} 浏览器退出码 {process.returncode}')
            return process.stdout

        dom = run('--dump-dom', 800)
        size = re.search(rb'<body data-size="(\d+)x(\d+)"', dom)
        if not size:
            raise ValueError(f'{target.name} 无法测量内容，请检查 HTML 片段')
        if int(size[1]) > width:
            raise ValueError(f'{target.name} 内容超宽，请调整 --width 或布局')
        height = int(size[2]) + 12
        run(f'--screenshot={shot}', height)
        data = shot.read_bytes()
        if (not data.startswith(b'\x89PNG\r\n\x1a\n') or len(data) < 24 or
                struct.unpack('>II', data[16:24]) != (width * scale, height * scale)):
            raise ValueError(f'{target.name} 截图尺寸异常，请检查浏览器或调整宽度与倍率')
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--spec', type=Path, required=True, help='单图对象或批量数组 JSON')
    parser.add_argument('--out', type=Path, help='PNG 输出目录')
    parser.add_argument('--check', action='store_true', help='只检查配置及浏览器路径')
    parser.add_argument('--scale', type=int, default=2, help='整数倍率，默认 2')
    parser.add_argument('--width', type=int, default=1120, help='画布宽度（CSS 像素），默认 1120')
    args = parser.parse_args(argv)
    if not args.out and not args.check:
        parser.error('渲染时请指定 --out')
    if args.width <= 0 or args.scale <= 0:
        parser.error('--width 和 --scale 必须为正整数')
    try:
        batch = pages(json.loads(args.spec.read_text(encoding='utf-8-sig')), args.width)
        browser = find_browser()
        if not browser:
            raise ValueError('未找到 Edge 或 Chrome。请安装 Microsoft Edge 或 Google Chrome，'
                             '或将浏览器可执行文件所在目录加入 PATH。')
        if args.check:
            print(f'已校验 {len(batch)} 张图，浏览器 {browser}')
            return 0
        for name, html in batch:
            render(browser, html, args.out / name, args.width, args.scale)
            print(f'已生成 {name}')
    except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
        print(f'绘图失败：{exc}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
