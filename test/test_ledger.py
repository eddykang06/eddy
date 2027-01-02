# Intent: the daily refresh (DISTILL.md) keeps content/ and the living docs
# consistent: each ledger item is dated by its own created_at, ids are unique
# per source so re-ingesting replaces rather than duplicates, TOOLS.md lists
# only repos the ledger holds (a renamed repo leaves no stale entry), names
# each repo's newest release the ledger holds, and
# VOICE.md's date lines move together, its source window reaches the newest
# public item and its seeded header's public sample counts the public items,
# and each OPINIONS.md opinion ends with a short Evidence line.
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def items():
    for path in sorted((ROOT / 'content').glob('2*.md')):
        head = path.read_text(encoding='utf-8').split('---\n')[1]
        meta = dict(re.findall(r'^(\w+): "?(.*?)"?$', head, re.M))
        yield path, meta


def voice():
    return (ROOT / 'VOICE.md').read_text(encoding='utf-8')


class LedgerTest(unittest.TestCase):
    def test_every_item_has_required_front_matter_and_is_named_by_its_created_at_date_and_source(self):
        for path, meta in items():
            with self.subTest(path.name):
                for key in ('source', 'id', 'created_at'):
                    self.assertIn(key, meta)
                self.assertTrue(path.name.startswith(meta['created_at'][:10] + '_' + meta['source'] + '_'))

    def test_an_id_appears_once_per_source(self):
        keys = [(m['source'], m['id']) for _, m in items()]
        self.assertEqual(len(keys), len(set(keys)))

    def test_tools_md_links_only_repos_with_a_github_item_in_the_ledger(self):
        held = {m['id'] for _, m in items() if m['source'] == 'github'}
        held.add('eddykang06/eddy')
        linked = set(re.findall(r'github\.com/(eddykang06/[\w.-]+)', (ROOT / 'TOOLS.md').read_text()))
        self.assertEqual(linked - held, set())

    def test_tools_md_names_the_newest_release_each_repo_has_in_the_ledger(self):
        newest = {}
        for _, m in items():
            if m.get('type') == 'release':
                repo, tag = re.search(r'github\.com/(eddykang06/[\w.-]+)/releases/tag/([\w.-]+)', m['url']).groups()
                if repo not in newest or m['created_at'] > newest[repo][0]:
                    newest[repo] = (m['created_at'], tag)
        tools = (ROOT / 'TOOLS.md').read_text(encoding='utf-8')
        for repo, (_, tag) in newest.items():
            with self.subTest(repo):
                section = tools.split('## ' + repo.split('/')[1] + '\n')[1].split('\n## ')[0]
                self.assertIn('Latest release ' + tag + '.', section)

    def test_voice_md_source_window_reaches_the_newest_public_item(self):
        newest = max(m['created_at'][:10] for _, m in items() if m['source'] != 'eddy')
        window = re.search(r'Latest source window: [\d-]+ to ([\d-]+)', (ROOT / 'VOICE.md').read_text())
        self.assertGreaterEqual(window.group(1), newest)

    def test_voice_md_last_updated_is_the_day_its_source_window_ends(self):
        updated = re.search(r'Last updated: ([\d-]+)', voice()).group(1)
        window = re.search(r'Latest source window: [\d-]+ to ([\d-]+)', voice()).group(1)
        self.assertEqual(updated, window)

    def test_voice_md_public_sample_counts_the_public_items_and_their_years(self):
        years = [m['created_at'][:4] for _, m in items() if m['source'] != 'eddy']
        sample = re.search(r'Public sample: (\d+) items, (\d{4})-(\d{4})\._', voice())
        self.assertEqual(sample.groups(), (str(len(years)), min(years), max(years)))

    def test_opinions_md_evidence_points_only_at_ledger_items_that_exist(self):
        text = (ROOT / 'OPINIONS.md').read_text()
        cited = set(re.findall(r'content/(2[\w.-]+\.md)', text))
        self.assertEqual({p.name for p, _ in items()} & cited, cited)
        self.assertIn('2026-12-30_eddy_discrimination-and-generation.md', cited)

    # Intent: the eddy source feeds OPINIONS.md (DISTILL.md, Sources), so each
    # statement Eddy writes for this repo, such as the habits he approved, is
    # distilled into at least one opinion.
    def test_every_statement_eddy_writes_for_this_repo_is_cited_by_a_living_doc(self):
        cited = set(re.findall(r'content/(2[\w.-]+\.md)', (ROOT / 'OPINIONS.md').read_text() + voice()))
        statements = {p.name for p, m in items() if m['source'] == 'eddy'}
        self.assertIn('2027-01-02_eddy_engineering-habits.md', statements)
        self.assertEqual(statements - cited, set())

    # Intent: the captain asked that the rule against semicolons and em dashes
    # sit in VOICE.md as a writing-style trait, not among OPINIONS.md's
    # opinions (DISTILL.md steps 3 and 4), so writing-style items land in VOICE.md.
    def test_the_semicolon_and_em_dash_statement_is_a_voice_trait_not_an_opinion(self):
        item = '2026-12-30_eddy_no-semicolons-or-em-dashes.md'
        self.assertIn(item, re.findall(r'content/(2[\w.-]+\.md)', voice()))
        self.assertNotIn(item, re.findall(r'content/(2[\w.-]+\.md)', (ROOT / 'OPINIONS.md').read_text()))

    # Intent: DISTILL.md step 3 states Eddy's views in general terms, naming
    # none of his projects, so the prose of OPINIONS.md and ENTRY.md (outside
    # Evidence lines and comments) names no repo the ledger holds.
    def test_opinions_and_entry_prose_name_none_of_eddys_repos(self):
        repos = {m['id'].split('/')[1].lower() for _, m in items() if m['source'] == 'github' and '/' in m['id']}
        self.assertIn('jot', repos)
        for doc in ('OPINIONS.md', 'ENTRY.md'):
            text = re.sub(r'<!--.*?-->', '', (ROOT / doc).read_text(encoding='utf-8'), flags=re.S)
            prose = '\n'.join(l for l in text.splitlines() if not l.startswith('Evidence: ')).lower()
            for repo in sorted(repos):
                for name in {repo, re.sub(r'[-_.]', ' ', repo)}:
                    with self.subTest(doc=doc, name=name):
                        self.assertNotRegex(prose, r'(?<![\w/.-])' + re.escape(name) + r'(?![\w-])')

    # Intent: DISTILL.md step 3 says each opinion ends with an Evidence line of
    # one to three links or content/ paths, not every mention.
    def test_each_opinion_ends_with_an_evidence_line_of_one_to_three_links_or_paths(self):
        chunks = re.split(r'^(?=#{2,3} )', (ROOT / 'OPINIONS.md').read_text(), flags=re.M)
        sections = [c for c in chunks if c.startswith('### ')]
        self.assertGreater(len(sections), 0)
        for section in sections:
            with self.subTest(section.splitlines()[0]):
                last = section.rstrip().splitlines()[-1]
                self.assertTrue(last.startswith('Evidence: '), last)
                cited = last[len('Evidence: '):].split(', ')
                self.assertTrue(1 <= len(cited) <= 3, cited)
                for item in cited:
                    self.assertTrue(item.startswith(('content/', 'https://')), item)


if __name__ == '__main__':
    unittest.main()
