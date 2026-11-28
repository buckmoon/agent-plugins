"""sheet-runbook のスキルのファイルが、そろっていて食い違っていないかを確かめる。

layout.json が実際のスプレッドシートに通るかは、Google の API が要るのでここでは確かめない。
"""
import json
import os
import re
import unittest

SKILL_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'skills', 'sheet-runbook')
STATUSES = ['未対応', '作業中', '完了']


def read(name):
    with open(os.path.join(SKILL_DIR, name), encoding='utf-8') as f:
        return f.read()


def section(text, heading):
    m = re.search(rf'^### {heading}\n(.*?)(?=^#{{2,3}} )', text, re.S | re.M)
    if m is None:
        raise AssertionError(f'SKILL.md に「### {heading}」の節がない')
    return m.group(1)


def table_column(text, index):
    """Markdown の表から、見出しと区切りの行を除いた index 列目の値を返す。"""
    rows = [line for line in text.splitlines() if line.startswith('|')]
    return [line.split('|')[index + 1].strip() for line in rows[2:]]


def strings(cells):
    return [c.get('userEnteredValue', {}).get('stringValue') for c in cells]


class SkillFilesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.skill = read('SKILL.md')
        cls.requests = json.loads(read('layout.json'))['requests']

    def updates(self, sheet_id):
        return [r['updateCells'] for r in self.requests if r.get('updateCells', {}).get('start', {}).get('sheetId') == sheet_id]

    def test_frontmatter(self):
        m = re.match(r'^---\n(.*?)\n---\n', self.skill, re.S)
        self.assertIsNotNone(m, 'SKILL.md の先頭に frontmatter がない')
        fields = dict(line.split(': ', 1) for line in m.group(1).splitlines() if ': ' in line)
        self.assertEqual(fields.get('name'), 'sheet-runbook')
        self.assertTrue(fields.get('description'))
        self.assertLessEqual(len(m.group(1)), 1024, 'frontmatter が 1024 文字を超えている')

    def test_referenced_files_exist(self):
        for name in sorted(set(re.findall(r'`([\w.-]+\.(?:md|json))`', self.skill))):
            self.assertTrue(os.path.exists(os.path.join(SKILL_DIR, name)), f'SKILL.md が挙げる {name} がない')

    def test_tab_names(self):
        titles = [self.requests[0]['updateSheetProperties']['properties']['title']]
        titles += [r['addSheet']['properties']['title'] for r in self.requests if 'addSheet' in r]
        self.assertEqual(titles, ['概要', '全体の流れ', '手順'])
        for title in titles:
            section(self.skill, title)

    def test_overview_items_match(self):
        rows = self.updates(0)[0]['rows']
        items = [strings(r['values'])[0] for r in rows[2:]]
        self.assertEqual(items, table_column(section(self.skill, '概要'), 0))

    def test_flow_headers_match(self):
        rows = self.updates(1)[0]['rows']
        self.assertEqual(strings(rows[2]['values']), table_column(section(self.skill, '全体の流れ'), 1))

    def test_step_headers_match(self):
        rows = self.updates(2)[0]['rows']
        self.assertEqual(strings(rows[0]['values']), table_column(section(self.skill, '手順'), 1))

    def test_progress_formula_matches(self):
        formula = self.updates(1)[0]['rows'][0]['values'][8]['userEnteredValue']['formulaValue']
        self.assertIn(f'`{formula}`', self.skill)

    def test_status_dropdown(self):
        rule = next(r['setDataValidation'] for r in self.requests if 'setDataValidation' in r)
        values = [v['userEnteredValue'] for v in rule['rule']['condition']['values']]
        self.assertEqual(values, STATUSES)
        self.assertEqual(rule['range']['startColumnIndex'], 7, 'プルダウンが H 列にない')
        self.assertIn('・'.join(STATUSES), self.skill)

    def test_fields_masks_have_no_parentheses(self):
        # かっこ書き（userEnteredFormat(a,b)）は API では通るが、通らない道具がある
        for found in re.findall(r'"fields": "([^"]*)"', read('layout.json')):
            self.assertNotIn('(', found)

    def test_ranges_point_to_known_sheets(self):
        known = {0, 1, 2}
        for found in re.findall(r'"sheetId": (\d+)', read('layout.json')):
            self.assertIn(int(found), known)


if __name__ == '__main__':
    unittest.main()
