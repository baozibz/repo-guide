'''Exercise both build modes through the public command line.'''
import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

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


if __name__ == '__main__':
    unittest.main()
