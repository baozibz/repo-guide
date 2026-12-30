'''Exercise both build modes through the public command line.'''
import json
import subprocess
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

if __package__:
    from . import render_diagram as diagram
else:
    import render_diagram as diagram

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / 'references' / 'example.json'


class BuildTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.out = self.root / 'out'
        self.outline = self.root / 'guide.json'

    def write_guide(self, *chapters):
        data = {
            'title': '示例', 'intro': '核对输出', 'version': '1',
            'chapters': [{'id': f'ch{i}', 'title': f'第 {i} 章', 'blocks': blocks}
                         for i, blocks in enumerate(chapters, 1)],
        }
        self.outline.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')

    def build(self, *flags, reader=True, expected=0):
        cmd = [sys.executable, '-B', '-X', 'utf8', ROOT / 'scripts' / 'build.py',
               self.outline, self.root, self.out]
        if reader:
            cmd.append('--reader')
        result = subprocess.run([*cmd, *flags], capture_output=True, encoding='utf-8')
        self.assertEqual(result.returncode, expected, result.stderr or result.stdout)
        return result.stderr

    def test_example_round_trip(self):
        self.outline = EXAMPLE
        self.root = ROOT
        self.build('--check')
        self.assertFalse(self.out.exists())
        self.build()
        self.build('--verify')

    def test_reject_flattened_table(self):
        self.write_guide([{'table': [['列1'], ['列2'], ['值1'], ['值2']]}])
        for reader in (True, False):
            with self.subTest(reader=reader):
                error = self.build('--check', reader=reader, expected=2)
                self.assertIn('至少需要 2 列', error)

    def test_reject_invalid_table_structure(self):
        for rows, reason in [
            (['列名', ['甲', '乙']], '至少需要 2 列'),
            ([['甲', '乙']], '至少需要 2 列'),
            ([['甲', '乙'], ['值']], '含 2 项'),
            ([['甲', ''], ['值', '']], '表头'),
            ([['甲', '  '], ['值', '']], '表头'),
            ([['甲', 2], ['值', '']], '表头'),
        ]:
            with self.subTest(rows=rows):
                self.write_guide([{'table': rows}])
                self.assertIn(reason, self.build('--check', expected=2))

    def test_html_and_markdown_tables(self):
        self.write_guide([{'table': [['甲', '乙'], ['一', '']]},
                          {'table': [['甲', '乙', '丙'], ['一', '二', '三']]}])
        self.build()
        html = (self.out / 'index.html').read_text(encoding='utf-8')
        md = (self.out / 'README.md').read_text(encoding='utf-8')
        self.assertEqual(html.count('<table>'), 2)
        self.assertIn('<tr><th>甲</th><th>乙</th></tr>', html)
        self.assertIn('<tr><td>一</td><td></td></tr>', html)
        self.assertIn('<tr><td>一</td><td>二</td><td>三</td></tr>', html)
        self.assertIn('| 甲 | 乙 |\n| --- | --- |\n| 一 |  |', md)
        self.assertIn('| 甲 | 乙 | 丙 |\n| --- | --- | --- |\n| 一 | 二 | 三 |', md)

    def test_source_runs(self):
        (self.root / 'a.py').write_text('value = 1', encoding='utf-8')
        source = [{'source': ['a.py', 1, 1, 'value']}]
        self.write_guide(source * 3 + ['解释'] + source * 3,
                         source * 4 + [{'h3': '下一节'}] + source * 5)
        warnings = self.build()
        self.assertEqual(warnings.count('连续出现'), 2)
        self.assertIn('ch2 连续出现 4 条 source', warnings)
        self.assertIn('ch2 连续出现 5 条 source', warnings)

    def test_width_and_length_thresholds(self):
        row = list('甲乙丙丁戊己')
        self.write_guide([{'table': [row[:5], row[:5]]}, {'table': [row, row]},
                          '`' + '字' * 280 + '`', {'p': '`' + '字' * 281 + '`'}])
        warnings = self.build()
        self.assertEqual(warnings.count('列宽表'), 1)
        self.assertIn('ch1 存在 6 列宽表', warnings)
        self.assertEqual(warnings.count('较长段落'), 1)
        self.assertIn('ch1 存在较长段落（281 字）', warnings)
        self.build('--verify')

    def test_multiple_repositories_without_blob(self):
        blocks = []
        for repo in ('client', 'server'):
            (self.root / repo).mkdir()
            path = f'{repo}/main.py'
            (self.root / path).write_text(f'import {repo}', encoding='utf-8')
            blocks.append({'source': [path, 1, 1, repo]})
        self.write_guide(blocks)
        self.build()
        self.build('--verify')
        md = (self.out / 'README.md').read_text(encoding='utf-8')
        for repo in ('client', 'server'):
            self.assertIn(f'{repo}/main.py', md)

    def test_verify_rejects_modified_html(self):
        self.write_guide(['正文'])
        self.build()
        (self.out / 'index.html').write_text('已修改', encoding='utf-8')
        self.assertIn('index.html 与大纲或生成器不同步', self.build('--verify', expected=2))

    def test_legacy_round_trip(self):
        self.write_guide([{'table': [['条件', '输出'], ['输入', '结果']]}, '字' * 281])
        self.assertIn('较长段落', self.build(reader=False))
        self.assertFalse((self.out / 'README.md').exists())
        self.build('--verify', reader=False)


class DiagramTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.spec = self.root / '图.json'
        self.out = self.root / 'out'
        self.item = {'name': '示例', 'title': '甲 < 乙', 'items': [['接单', '复核 & 交付', 'emerald']]}
        self.spec.write_text(json.dumps(self.item), encoding='utf-8')
        self.args = ['--spec', str(self.spec), '--out', str(self.out)]

    def test_templates_and_fragments(self):
        batch = [dict(self.item, name=kind, type=kind) for kind in ('cards', 'lanes', 'flow')]
        batch.extend([
            {'name': 'seq', 'type': 'sequence', 'items': [['甲', '交付', '乙']]},
            {'name': 'compare', 'type': 'matrix', 'items': [['角色', '职责'], ['甲', '复核']]},
            {'name': 'raw.png', 'html': ['<p>中文</p>', '<code>ok</code>']},
        ])
        pages = dict(diagram.pages(batch, 960))
        self.assertEqual(len(pages), 6)
        self.assertIn('甲 &lt; 乙', pages['cards.png'])
        self.assertIn('复核 &amp; 交付', pages['lanes.png'])
        self.assertIn('class="flow"', pages['flow.png'])
        self.assertIn('<span>交付</span>', pages['seq.png'])
        self.assertIn('<td>复核</td>', pages['compare.png'])
        self.assertIn('<p>中文</p><code>ok</code>', pages['raw.png'])
        self.assertIn('width:960px', pages['raw.png'])

    def test_invalid_batch(self):
        for bad in ([], {}, dict(self.item, name='../x'), dict(self.item, type='unknown'),
                    dict(self.item, items=[['a', 'b', 'green']]), dict(self.item, html=['x']),
                    dict(self.item, type='matrix', items=[['a', 'b'], ['c']]),
                    [self.item, dict(self.item, name='示例.png')]):
            with self.subTest(spec=bad), self.assertRaises(ValueError):
                diagram.pages(bad, 1120)

    def test_missing_browser(self):
        with patch.object(diagram, 'find_browser', return_value=None), redirect_stderr(StringIO()) as err:
            self.assertEqual(diagram.main(self.args), 2)
        self.assertIn('请安装 Microsoft Edge 或 Google Chrome', err.getvalue())
        self.assertFalse(self.out.exists())

    def test_check_writes_nothing(self):
        with patch.object(diagram, 'find_browser', return_value=Path('edge')), \
                patch.object(diagram.subprocess, 'run') as run, redirect_stdout(StringIO()):
            self.assertEqual(diagram.main(self.args + ['--check']), 0)
            run.assert_not_called()
        self.assertEqual(list(self.root.iterdir()), [self.spec])

    @unittest.skipUnless(diagram.find_browser(), '需要 Edge 或 Chrome')
    def test_real_png(self):
        cmd = [sys.executable, '-B', '-X', 'utf8', diagram.__file__, *self.args]
        result = subprocess.run(cmd, capture_output=True, encoding='utf-8')
        self.assertEqual(result.returncode, 0, result.stderr)
        data = (self.out / '示例.png').read_bytes()
        self.assertEqual(data[:8], b'\x89PNG\r\n\x1a\n')
        self.assertEqual(int.from_bytes(data[16:20], 'big'), 2240)
        self.assertGreater(int.from_bytes(data[20:24], 'big'), 300)


if __name__ == '__main__':
    unittest.main()
