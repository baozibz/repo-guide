"""Offline source guide renderer. Python 3.9+, standard library only."""
import argparse
import json
import re
import sys
import delivery
from reader_export import Reader
from pathlib import Path
from html import escape as esc
from urllib.parse import quote
from itertools import product
from unicodedata import east_asian_width

HERE = Path(__file__).resolve().parent
ICONS = [
    'M3 4h7l2 2 2-2h7v15h-7l-2 2-2-2H3z M12 6v15',
    'M7 5H3v5h5V5H7M21 15h-5v5h5zM8 7.5h10v7M3 18h8M8 15l3 3-3 3',
    'M8 6l-6 6 6 6M16 6l6 6-6 6M14 3l-4 18',
]


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def txt(value):
    require(isinstance(value, str) and value.strip(), '需要非空文本')
    return esc(value)


def inline(value):
    return re.sub(r'\x60([^\x60\n]+)\x60', r'<code>\1</code>', txt(value))


def url(value):
    require(isinstance(value, str) and re.fullmatch(r'https://[A-Za-z0-9.-]+(?::\d+)?(?:/[^\s\\]*)?', value),
            '外链请使用无凭据的 HTTPS 地址')
    return esc(value)


def external(href, label):
    return f'<a href="{url(href)}" target="_blank" rel="noreferrer">{txt(label)} ↗</a>'


def shape(value, n):
    require(isinstance(value, list) and len(value) == n, f'此处需要含 {n} 项的数组')
    return value


def containing(root, path):
    require(isinstance(path, str) and '\\' not in path and not Path(path).anchor and '..' not in path.split('/'),
            '需要使用 / 分隔的仓库相对路径')
    f = (root / path).resolve()
    require(f.is_relative_to(root) and f.is_file(), f'仓库内找不到文件 {path}')
    return f


def graph(value, ids):
    cols, edges = shape(value, 2)
    require(cols and all(cols) and edges, '关系图需要非空的列和边')
    widths, points, nodes, paths = [], {}, [], []
    for col in cols:
        names = [shape(item, 3)[1] for item in col]
        wide = max(sum(2 if east_asian_width(ch) in 'WFA' else 1 for ch in name) for name in names)
        widths.append(max(144, wide * 8 + 32))
    w, h = sum(widths) + len(cols)*52, 84*max(map(len, cols))
    x = 26
    for col, width in zip(cols, widths):
        for i, (key, label, target) in enumerate(col):
            require(key not in points and target in ids, f'图节点重复或目标不存在 {key} → {target}')
            y = (i+.5)*h/len(col)
            points[key] = x, y, width
            nodes.append(f'<a href="#c-{target}"><rect x="{x}" y="{y-24}" width="{width}" height="48" rx="9"/>'
                         f'<text x="{x+width/2}" y="{y+5}" text-anchor="middle">{txt(label)}</text></a>')
        x += width+52
    for edge in edges:
        l, r = shape(edge, 2)
        require(l in points and r in points, f'边引用不存在的节点 {edge}')
        x, y, width = points[l]
        x += width
        u, t, _ = points[r]
        require(x < u, '关系图按从左到右排列，回路请用表格注释')
        paths.append(f'<path d="M{x} {y} C{x+25} {y} {u-28} {t} {u-8} {t}" fill="none" stroke="currentColor" stroke-width="1.6"/>'
                     f'<path d="M{u} {t}l-9 -4.5v9z" fill="currentColor"/>')
    return (f'<div class="scroll diagram"><svg aria-label="关系图，可点击节点" width="100%" viewBox="0 0 {w} {h}" '
            f'style="min-width:{w*.82}px;max-width:{w}px">{"".join(paths+nodes)}</svg></div>')


def pre(content, name='示例'):
    return ('<div class="sample"><div class="bar"><span>'+txt(name)+'</span>'
            '<button type="button" class="copy">复制</button></div><pre><code>'+content+'</code></pre></div>')


def panel(kind, value):
    """Render a static lookup table with progressive input controls, never executable model code."""
    axes, rows = shape(value, 2)
    require(isinstance(axes, dict) and 1 <= len(axes) <= 4, '选择器需要 1 至 4 个维度')
    menus = []
    for name, choices in axes.items():
        require(isinstance(choices, list) and choices and len(set(choices)) == len(choices), '选项需非空且不重复')
        menus.append('<label>'+txt(name)+'<select>'+''.join('<option>'+txt(x)+'</option>' for x in choices)+'</select></label>')
    size = 1
    for values in axes.values():
        size *= len(values)
    require(len(rows) == size, f'选择器需要 {size} 行，当前 {len(rows)} 行')
    items = []
    for combo, row in zip(product(*axes.values()), rows):
        require(isinstance(row, list) and row, '每个组合需提供至少一项结论')
        text = ''
        for card in row:
            label, result, detail = shape(card, 3)
            text += f'<div><small>{txt(label)}</small><strong>{inline(result)}</strong><p>{inline(detail)}</p></div>'
        items.append('<div class="answers"><small class="when">'+txt(' · '.join(combo))+'</small>'+text+'</div>')
    return '<div class="panel"><div class="menus">'+''.join(menus)+'</div><div aria-live="polite">'+''.join(items)+'</div></div>'


class Book:
    def __init__(self, data, root, embed, reader=False):
        self.reader = Reader(root, containing) if reader else None
        if reader:
            delivery.validate_revision(data)
        self.d = data
        self.root = root
        self.embed = embed
        self.ids = {}
        self.files = {}
        self.refs = []
        self.edges = []
        self.warnings = []
        self.block_types = set()
        self.cache = {}
        self.location = '文档'

    def jump(self, key, label):
        require(key in self.ids, f'未知章节 {key}，可选 {", ".join(self.ids)}')
        return f'<a href="#c-{key}">{txt(label)}</a>'

    def source(self, value):
        path, a, b, needle = shape(value, 4)
        txt(needle)
        if path not in self.cache:
            self.cache[path] = containing(self.root, path).read_text(encoding='utf-8-sig').splitlines()
        lines = self.cache[path]
        require(type(a) is int and type(b) is int and 1 <= a <= b <= len(lines), f'{path} 行号应在 1–{len(lines)} 之间')
        selected = lines[a-1:b]
        require(needle in '\n'.join(selected), f'{path} L{a}–{b} 未匹配 {needle!r}，请核实版本或修正行号')
        number = len(self.refs)+1
        href = ''
        if self.d.get('blob'):
            href = self.d['blob'].rstrip('/')+'/'+quote(path)+f'#L{a}-L{b}'
        self.refs.append(dict(chapter=self.current, path=path, start=a, end=b, needle=needle,
                              offline=f'index.html#ref-{number}', url=href))
        self.files[path] = True
        label = '测试' if re.search(r'(^|/)(tests?|__tests__)/|\.(spec|test)\.', path) else (
            '说明' if path.endswith('.md') else '配置' if path.endswith(('.yml','.yaml','.json','.toml')) else '源码')
        short = '/'.join(path.split('/')[-3:])
        tag = f'<b>{label}</b><span>{esc(short)} <em>L{a}–{b}</em></span>'
        target = external(href, '项目源码' if self.reader else '上游文件') if href else ''
        sid = f'id="ref-{number}" class="src"'
        if not self.embed:
            return f'<div {sid}><div class="where" title="{esc(path)}">{tag}{target}</div><div class="needle">{esc(path)} · {txt(needle)}</div></div>'
        picked = ''.join(f'<span data-line="{n}" class="{"hit" if needle in line else ""}">{esc(line) or " "}</span>'
                         for n, line in enumerate(selected, a))
        return (f'<details {sid}><summary>{tag}</summary><div class="filepath">{esc(path)} {target}</div>'
                +pre(picked, needle)+'</details>')

    def block(self, key, value):
        self.block_types.add(key)
        if key == 'p':
            paragraph = inline(value)
            length = len(value.replace('`', ''))
            if length > 280:
                self.warnings.append(f'{self.current} 存在较长段落（{length} 字），建议拆成短段并先给结论')
            return '<p>'+paragraph+'</p>'
        if key == 'h3':
            self.headings += 1
            anchor = f's-{self.current}-{self.headings}'
            self.outline.append(f'<a href="#{anchor}">{txt(value)}</a>')
            return f'<h3 id="{anchor}">{inline(value)} <a class="anchor" href="#{anchor}" aria-label="小节链接">#</a></h3>'
        if key in ('aside','tip','warn','verified'):
            title = dict(aside='说明',tip='提示',warn='注意',verified='实测')[key]
            return f'<aside class="{key}"><strong>{title}</strong><p>{inline(value)}</p></aside>'
        if key == 'code':
            name, content = ('示例', value) if isinstance(value, str) else shape(value, 2)
            return pre(txt(content), name)
        if key == 'flow':
            require(isinstance(value,list) and len(value)>=2,'流程至少需要两步')
            cards = []
            for i, step in enumerate(value,1):
                label, desc, dest = shape(step,3)
                cards.append(f'<div><small>{i:02}</small>{self.jump(dest,label)}<p>{inline(desc)}</p></div>')
            return '<figure class="flow">'+''.join(cards)+'</figure>'
        if key == 'graph':
            return graph(value,self.ids)
        if key == 'panel':
            return panel(key,value)
        if key == 'trace':
            require(isinstance(value,list) and value, 'trace 至少有一步')
            steps=[]
            for step in value:
                origin,dest,guard,locator=shape(step,4)
                evidence=self.source(locator)
                self.edges.append(dict(chapter=self.current,origin=origin,target=dest,
                                       condition=guard,reference=len(self.refs),basis='static'))
                steps.append('<li><strong>'+txt(origin)+' <span>→</span> '+txt(dest)+'</strong><p>'
                             +inline(guard)+'</p>'+evidence+'</li>')
            return '<ol class="trace">'+''.join(steps)+'</ol>'
        if key == 'table':
            require(isinstance(value, list) and len(value) >= 2 and isinstance(value[0], list) and len(value[0]) >= 2,
                    '表格至少需要 2 列，且包含表头和至少一行数据（请勿将多列表格拍扁成单列数组）')
            require(all(isinstance(cell, str) and cell.strip() for cell in value[0]), '表头单元格必须是非空文本')
            cols = len(value[0])
            if cols >= 6:
                self.warnings.append(f'{self.current} 存在 {cols} 列宽表，建议拆表或精简列数以改善窄屏阅读')
            rows = []
            for i,row in enumerate(value):
                t = 'td' if i else 'th'
                shape(row, cols)
                cells = ''.join(f'<{t}>{inline(str(cell)) if cell!="" else ""}</{t}>' for cell in row)
                rows.append('<tr>'+cells+'</tr>')
            return '<div class="scroll"><table><thead>'+rows[0]+'</thead><tbody>'+''.join(rows[1:])+'</tbody></table></div>'
        if key == 'links':
            anchors = []
            for item in value:
                l, h = shape(item,2)
                anchors.append(self.jump(h[1:],l) if h.startswith('#') else external(h,l))
            return '<div class="links">'+''.join(anchors)+'</div>'
        if key == 'image':
            require(self.reader, '图片块请配合 --reader 构建')
            return self.reader.image(value)
        if key == 'source':
            return self.source(value)
        raise ValueError(f'不支持的块 {key}，请检查 references/format.md')


    def render(self, notice):
        d = self.d
        title, intro, version = [txt(d[k]) for k in ('title','intro','version')]
        chapters = d['chapters']
        require(isinstance(chapters,list) and chapters, 'chapters 至少包含一章')
        groups = []
        for n,c in enumerate(chapters,1):
            self.location = f'第 {n} 章'
            key = c['id']
            require(re.fullmatch('[a-z][a-z0-9-]*',key) and key not in self.ids, f'章节 id 重复或无效 {key}')
            txt(c['title'])
            require(isinstance(c['blocks'],list) and c['blocks'], 'blocks 不能为空')
            self.ids[key] = c
            group = c.get('group','阅读目录')
            if not groups or groups[-1][0] != group:
                groups.append((group,[]))
            groups[-1][1].append(f'<a href="#c-{key}"><span>{n:02}</span>{txt(c["title"])}</a>')
        nav = ''.join('<div class="part"><strong>'+txt(g)+'</strong>'+''.join(rows)+'</div>' for g,rows in groups)
        pages = []
        for i,c in enumerate(chapters):
            self.current = key = c['id']
            self.outline, blocks, self.headings = [], [], 0
            self.location = f'章节 {key}'
            if self.reader:
                require(key != 'book-contents', 'book-contents 为目录保留，请更换章节 ID')
            items = self.reader.expand(c) if self.reader else c['blocks']
            run = 0
            for j,block in enumerate(items,1):
                self.location = f'章节 {key} 第 {j} 块'
                if isinstance(block,str):
                    block={'p':block}
                require(isinstance(block,dict) and len(block)==1,'每个块只能有一个键')
                kind, value = next(iter(block.items()))
                blocks.append(self.block(kind, value))
                if kind == 'source':
                    run += 1
                if kind != 'source' or j == len(items):
                    if run >= 4:
                        self.warnings.append(f'{key} 连续出现 {run} 条 source 定位，建议合并相近行号或穿插人话解释，避免打断阅读')
                    run = 0
            if not self.headings and len(blocks)>8:
                self.warnings.append(f'{key} 内容较长，建议用 h3 分节')
            top = f'<a href="#c-{key}">{txt(c["title"])}</a>'
            outline = '<aside class="toc"><strong>本章目录</strong>'+top+''.join(self.outline)+'<a href="#contents">全部章节 ↗</a></aside>'
            group = txt(c.get('group','阅读目录'))
            prev = chapters[i-1] if i else None
            nxt = chapters[i+1] if i+1<len(chapters) else None
            prevlink = self.jump(prev['id'],'← '+prev['title']) if prev else '<a href="#preface">← 前言</a>'
            nextlink = self.jump(nxt['id'],nxt['title']+' →') if nxt else '<a href="#contents">全部章节 →</a>'
            pager = f'<div class="pager"><div><small>上一章</small>{prevlink}</div><div><small>下一章</small>{nextlink}</div></div>'
            pages.append(f'<section id="c-{key}" class="chapter"><article><div class="eyebrow">{group}　 /　 {i+1:02} · {len(chapters):02}</div>'
                         f'<h2>{txt(c["title"])}</h2>'+''.join(blocks)+pager+'</article>'+outline+'</section>')
        self.location='首页'
        picks=d.get('picks')
        if picks is None:
            indices=sorted({0,len(chapters)//2,len(chapters)-1})
            picks=[]
            for idx in indices:
                c=chapters[idx]
                first=next((x if isinstance(x,str) else x['p'] for x in c['blocks'] if isinstance(x,str) or 'p' in x),None)
                desc=c.get('summary') or first or f'阅读第 {idx+1} 章'
                picks.append([c['title'],desc if len(desc)<=58 else desc[:56]+'…',c['id']])
        require(isinstance(picks,list) and 1<=len(picks)<=3,'picks 需 1 至 3 张导读卡')
        cards=[]
        for i,item in enumerate(picks):
            name, desc, dest = shape(item,3)
            require(dest in self.ids, f'导读卡目标 {dest} 不存在')
            cards.append(f'<a href="#c-{dest}"><svg aria-hidden="true" viewBox="0 0 24 24"><path d="{ICONS[i]}"/></svg>'
                         f'<strong>{txt(name)} <span>↗</span></strong><p>{inline(desc)}</p></a>')
        if not self.refs:
            self.warnings.append('没有 source 定位，若为源码解读请补充真实证据')
        if not self.block_types.intersection({'flow','graph','trace'}):
            self.warnings.append('缺少流程图或关系图，建议用 flow 展示关键路径')
        if not self.block_types.intersection({'table','code','panel'}):
            self.warnings.append('建议添加可核对的示例、输入输出或状态表')
        if len(chapters)>6 and len(groups)==1:
            self.warnings.append('建议设置 group，便于按部分阅读')
        for k in d:
            if k not in ('title','version','intro','project','picks','repository','revision','blob','chapters','audience','scope'):
                self.warnings.append(f'字段 {k} 未参与排版，仍会进入 guide.json')
        project = txt(d['project']) if d.get('project') else ''
        repo=external(d['repository'],'项目源码') if d.get('repository') else ''
        meta=f'{len(chapters)} 章'
        if self.refs:
            meta+=f'　·　{len(self.files)} 份文件　·　{len(self.refs)} 处定位'
        notice_html='<details class="notice"><summary>源码许可</summary><pre>'+esc(notice)+'</pre></details>' if notice else ''
        routes=''.join('<li>'+self.jump(key, name)+'<p>'+inline(desc)+'</p></li>' for name,desc,key in picks)
        audience=inline(d.get('audience','希望从具体用法追到实现的读者。遇到不熟悉的符号，可以从顶部搜索它的原名。'))
        scope=inline(d['scope']) if d.get('scope') else '本文定位对应以上版本。对照其他版本时，请重新核实符号和行号。'
        parts=dict(title=title,brand=project or '源码指南',intro=inline(d['intro']),version=version,
                   routes=routes,audience=audience,scope=scope,first=txt(chapters[0]['title']),
                   hero=('<span>'+project+'</span>' if project else '')+title,
                   repo=repo,meta=meta,nav=nav,cards=''.join(cards),pages=''.join(pages),
                   start=chapters[0]['id'],notice=notice_html)
        parts['css']=(HERE/'theme.css').read_text(encoding='utf-8-sig')
        parts['js']=(HERE/'reader.js').read_text(encoding='utf-8-sig')
        template=(HERE/'page.html').read_text(encoding='utf-8-sig')
        parts['fallback'] = parts['lightbox'] = ''
        if self.reader:
            parts['fallback'] = ('<noscript><style>#find,#mode,#menu,#side,.menus,.copy,.pager,.toc{display:none!important}'
                                 '#layout,#reader,.chapter,.answers{display:block!important}'
                                 '.shot button{cursor:default}</style></noscript>')
            if self.reader.count:
                parts['css'] += '\n' + (HERE/'images.css').read_text(encoding='utf-8-sig')
                parts['js'] += '\n' + (HERE/'images.js').read_text(encoding='utf-8-sig')
                parts['lightbox'] = ('<dialog id="picture" aria-label="查看配图"><form method="dialog">'
                                     '<span>点图切换原始大小</span><button>关闭</button></form>'
                                     '<div><img alt=""></div></dialog>')
        return re.sub(r'@@(\w+)@@',lambda m:parts[m[1]],template)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('outline',type=Path)
    p.add_argument('root',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--embed',action='store_true',help='Include reviewed source ranges in the HTML')
    p.add_argument('--notice',type=Path,help='UTF-8 attribution or license text')
    p.add_argument('--reader', action='store_true', help='Export readable Markdown and local figures alongside HTML')
    mode = p.add_mutually_exclusive_group()
    mode.add_argument('--check',action='store_true',help='Check inputs without writing output')
    mode.add_argument('--verify',action='store_true',help='Verify existing files and the archive without writing')
    a=p.parse_args()
    book=None
    try:
        data=json.loads(a.outline.read_text(encoding='utf-8-sig'))
        require(isinstance(data,dict),'顶层需要 JSON 对象')
        require(a.root.is_dir(),'源码根目录不存在')
        book=Book(data,a.root.resolve(),a.embed,a.reader)
        notice=a.notice.read_text(encoding='utf-8-sig') if a.notice else ''
        page=book.render(notice)
        public, contents = delivery.outputs(book, page, notice)
        for msg in book.warnings:
            print('提示：'+msg,file=sys.stderr)
        if not a.check:
            book.location = '校验成品' if a.verify else '写入成品'
            delivery.deliver(a.out, public, contents, a.verify)
        print('OK',len(book.ids),'chapters,',len(book.refs),'references,',len(book.warnings),'suggestions',
              'checked' if a.check else 'verified' if a.verify else 'built')
    except (ValueError, TypeError, KeyError, IndexError, AttributeError, OSError) as err:
        p.error(f'{book.location if book else "输入"}：{err}')


if __name__=='__main__':
    main()


