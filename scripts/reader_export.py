"""Portable illustrations and a script-free Markdown edition for --reader."""
import base64
import hashlib
import re
from html import escape
from itertools import product
from urllib.parse import quote


def require(ok, message):
    if not ok:
        raise ValueError(message)


def text(value):
    # Keep prose literal even when it includes Markdown links, tags or pipes.
    return re.sub(r'([\\*_\[\]~])', r'\\\1', escape(str(value), quote=False)).replace('\n', '<br>')


def code(value):
    fence = chr(96) * (1 + max([0] + [len(x) for x in re.findall(r'\x60+', value)]))
    pad = ' ' if value.startswith(chr(96)) or value.endswith(chr(96)) else ''
    return fence + pad + value + pad + fence


def prose(value):
    chunks = re.split(r'\x60([^\x60\n]+)\x60', str(value))
    return ''.join(code(s) if i % 2 else text(s) for i, s in enumerate(chunks))


def table(rows):
    # GFM only needs pipe escaping inside a table, even for code spans.
    lines = ['| ' + ' | '.join(s.replace('|', r'\|') for s in cells) + ' |' for cells in rows]
    lines.insert(1, '| ' + ' | '.join('---' for _ in rows[0]) + ' |')
    return '\n'.join(lines)


def link(label, url):
    return '[' + text(label) + '](' + quote(url, safe=':/?#&@=+%,-._~!') + ')'


class Reader:
    def __init__(self, root, locate):
        self.root, self.locate = root, locate
        self.media = {}
        self.pictures = []
        self.blocks = {}
        self.count = 0

    def expand(self, chapter):
        # Existing projects can associate a screenshot with one unambiguous subheading.
        blocks = chapter['blocks']
        headings = [b['h3'] for b in blocks if isinstance(b, dict) and 'h3' in b]
        after = {}
        for item in chapter.get('figures', []):
            heading = item['heading']
            require(headings.count(heading) == 1, f'配图小节不存在或不唯一 {heading}')
            image = dict(item)
            if 'path' not in image:
                name = image['image']
                require(re.fullmatch(r'[a-zA-Z0-9_-]+', name), '配图名称不合法，其他位置请用 path')
                image['path'] = 'assets/guide/' + name + '.png'
            after.setdefault(heading, []).append({'image': image})
        result = self.blocks[chapter['id']] = []
        for block in blocks:
            entry = {'p': block} if isinstance(block, str) else block
            result.append(entry)
            if isinstance(entry, dict) and 'h3' in entry:
                result.extend(after.get(entry['h3'], []))
        return result

    def image(self, item):
        require(isinstance(item, dict), 'image 需要 path、alt 和 caption')
        path, alt, caption = (item[key] for key in ('path', 'alt', 'caption'))
        require(all(isinstance(v, str) and v.strip() for v in (path, alt, caption)), '图像路径、替代文字和图注不能为空')
        width = item.get('width', 760)
        require(type(width) is int and width > 0, 'width 应为正整数')
        file = self.locate(self.root, path)
        data = file.read_bytes()
        if data.startswith(b'\x89PNG\r\n\x1a\n') and data[12:16] == b'IHDR' and data.endswith(b'IEND\xaeB\x60\x82'):
            mime, ext = 'image/png', 'png'
        elif data.startswith(b'\xff\xd8\xff') and data.endswith(b'\xff\xd9'):
            mime, ext = 'image/jpeg', 'jpg'
        else:
            raise ValueError(f'{path} 需要完整的 PNG 或 JPEG 文件')
        name = 'images/' + hashlib.sha256(data).hexdigest()[:20] + '.' + ext
        self.media[name] = data
        self.count += 1
        title = f'图 {self.count}'
        encoded = base64.b64encode(data).decode('ascii')
        markup = (f'<figure class="shot"><button type="button" aria-label="放大{title}" style="width:{width}px">'
                  f'<img alt="{escape(alt)}" src="data:{mime};base64,{encoded}"></button>'
                  f'<figcaption><b>{title}</b>　{escape(caption)}</figcaption></figure>')
        self.pictures.append(f'![{text(alt)}]({name})\n\n**{title}**　{text(caption)}')
        return markup

    def markdown(self, book, notice):
        data = book.d
        refs = iter(book.refs)

        def source():
            ref = next(refs)
            label = ref['path'] + f"#L{ref['start']}–{ref['end']}"
            locator = link(label, ref['url']) if ref['url'] else code(label)
            return locator + ' · ' + code(ref['needle'])

        def block(key, value):
            if key == 'p':
                return prose(value)
            if key == 'h3':
                return '### ' + prose(value)
            labels = {'tip': '提示', 'aside': '说明', 'warn': '注意', 'verified': '实测'}
            if key in labels:
                return '> **' + labels[key] + '**　' + prose(value)
            if key == 'image':
                return next(pictures)
            if key == 'source':
                return '源码定位　' + source()
            if key == 'code':
                name, snippet = ('示例', value) if isinstance(value, str) else value
                fence = chr(96) * max([3] + [len(x)+1 for x in re.findall(r'\x60+', snippet)])
                return '**' + text(name) + '**\n\n' + fence + '\n' + snippet + '\n' + fence
            if key == 'table':
                return table([[prose(cell) for cell in row] for row in value])
            if key == 'links':
                return ' · '.join(link(name, href) for name, href in value)
            if key == 'flow':
                return '\n'.join(f'{i}. ' + link(n, '#'+target) + '　' + prose(desc)
                                 for i, (n, desc, target) in enumerate(value, 1))
            if key == 'trace':
                return table([['起点', '终点', '触发条件与变化', '定位']] +
                             [[text(a), text(b), prose(note), source()] for a, b, note, _ in value])
            if key == 'panel':
                axes, results = value
                rows = [[text(axis) for axis in axes] + ['观察项', '结果', '说明']]
                for combo, results_for_input in zip(product(*axes.values()), results):
                    for title, result, reason in results_for_input:
                        rows.append([text(option) for option in combo] + [text(title), prose(result), prose(reason)])
                return table(rows)
            if key == 'graph':
                columns, edges = value
                nodes = {k: (label, dest) for col in columns for k, label, dest in col}
                names = {k: f'N{i}' for i, k in enumerate(nodes)}
                diagram = [chr(96)*3 + 'mermaid', 'flowchart LR']
                for k, (label, _) in nodes.items():
                    safe = escape(label).replace('\n', ' ').replace(chr(96), '#96;')
                    diagram.append(f'  {names[k]}["{safe}"]')
                diagram.extend(f'  {names[a]} --> {names[b]}' for a, b in edges)
                diagram.append(chr(96)*3)
                jump = {k: link(label, '#'+dest) for k, (label, dest) in nodes.items()}
                return '\n'.join(diagram) + '\n\n' + '\n'.join('- '+jump[a]+' → '+jump[b] for a,b in edges)
            raise ValueError(f'没有对应的 Markdown 渲染方式 {key}')

        pictures = iter(self.pictures)
        title = ' · '.join(filter(None, [data.get('project'), data['title']]))
        lines = ['# ' + text(title), prose(data['intro']), '版本　' + text(data['version'])]
        if data.get('repository'):
            lines.append(link('项目源码', data['repository']))
        for field in ('audience', 'scope'):
            if data.get(field):
                lines.append(prose(data[field]))
        lines.extend(['本页可以直接阅读。离线阅读请用浏览器打开同目录的 '+code('index.html')+
                      '。拿到 '+code('guide.zip')+' 时先解压。源码和外部资料链接需要联网。',
                      '<a id="book-contents"></a>', '## 阅读目录',
                      '\n'.join(f'{i}. '+link(c['title'], '#'+k) for i,(k,c) in enumerate(book.ids.items(),1))])
        for i, (key, chapter) in enumerate(book.ids.items(), 1):
            lines.extend([f'<a id="{key}"></a>', f'## {i}. '+text(chapter['title'])])
            lines.extend(block(*next(iter(item.items()))) for item in self.blocks[key])
            lines.append('[回到目录](#book-contents)')
        require(next(refs, None) is None and next(pictures, None) is None, '文档版本缺少定位或图片')
        if notice:
            lines.extend(['## 许可与署名', '<pre>'+escape(notice)+'</pre>'])
        lines.append('<!-- generated by repo-guide -->')
        return ('\n\n'.join(lines)+'\n').encode('utf-8')
