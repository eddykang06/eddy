# Intent: the captain's brief for the private seed - one cleaned file per item
# with kind, year and word count, quotes, signatures, addresses and names
# stripped, later runs handling only new items - plus the guarantees that no
# private text reaches git (8-word leak check, private paths, approved header).
# Fixtures are synthetic text shaped like sent mail, a doc and a LaTeX paper.
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEAK = ROOT / 'scripts' / 'check_private_leak.py'
sys.path.insert(0, str(ROOT / 'scripts'))
from seed_private import assert_private, clean, seed  # noqa: E402

EMAIL = """From: Priya Nair <priya@example.org>
Hi Professor Alvarez,

Alvarez suggested the ablation and the gap closes once the sampler uses more steps, so I think the first result was a tuning artifact rather than a real effect. Could we move our meeting to Thursday afternoon?

> Please send the plot "before the group meeting" so we can plan.

Thanks,
Eddy Kang
Harvard College, 12 Oxford Street, Cambridge
eddy@example.edu | +1 (617) 555-0142

On Tue, Mar 4, 2025 at 9:12 AM Alvarez
<alvarez@example.edu> wrote:
> older text from the other side
"""
PAPER = r"""\documentclass{article}
\begin{document}
% a private comment about the reviewer
\author{Ada \thanks{Byron} Lovelace}
We study flow matching for image generation and show that a simple change to the time schedule improves sample quality \cite{lipman2023}. Our analysis $x_t = (1-t)x_0 + t x_1$ explains why it helps.
\section*{Acknowledgments}
We thank Grace Hopper for many helpful comments.
\bibliography{refs}
\end{document}
"""
DOC = 'Hello everyone is how the talk opens.\n\nCheers,\nthen the notes continue with the plan.\nCambridge is where we meet.\n'
EIGHT = 'Gap closes once the sampler uses more steps!'


def link_dir(target, link):
    # A junction on Windows, which unlike a directory symlink needs no admin
    # rights there.
    if os.name == 'nt':
        subprocess.run(['cmd', '/c', 'mklink', '/J', str(link), str(target)], check=True, capture_output=True)
    else:
        os.symlink(target, link, target_is_directory=True)


class SeedTest(unittest.TestCase):
    # Private fixtures live under the home folder, not the system temp folder,
    # which may sit under an Infinitary folder that the real rule forbids.
    def priv(self, prefix):
        d = Path(tempfile.mkdtemp(prefix=prefix, dir=Path.home()))
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        return d

    def home(self):
        d = self.priv('.eddy-test-private-')
        (d / 'raw').mkdir()
        for f, text in [('email-2025-a1.txt', EMAIL), ('paper-2024-p1.tex', PAPER), ('doc-2023-d1.txt', DOC)]:
            (d / 'raw' / f).write_text(text)
        (d / 'names.txt').write_text('Cambridge\n')
        return d

    def test_cleans_one_file_per_item_keeping_author_text_and_dropping_quotes_signature_addresses_names(self):
        d = self.home()
        seed(d)
        self.assertEqual(sorted(os.listdir(d / 'clean')), ['doc-2023-d1.md', 'email-2025-a1.md', 'paper-2024-p1.md'])
        out = lambda f: (d / 'clean' / f).read_text()
        mail = out('email-2025-a1.md')
        self.assertRegex(mail, r'^---\nkind: email\nyear: 2025\nwords: \d+\n---')
        self.assertIn('suggested the ablation and the gap closes', mail)
        for gone in ['Alvarez', 'Priya', 'Eddy', 'Oxford', 'Cambridge', '555', 'example', 'group meeting',
                     'Please send', 'Thanks', 'older text']:
            self.assertNotIn(gone, mail)
        paper = out('paper-2024-p1.md')
        self.assertIn('We study flow matching', paper)
        self.assertNotRegex(paper, r'reviewer|lipman|Hopper|Byron|Lovelace|\\|\$')
        doc = out('doc-2023-d1.md')
        self.assertRegex(doc, r'Hello everyone is how the talk opens[\s\S]*notes continue')
        # Only names.txt catches a name that opens a sentence in a doc.
        self.assertNotIn('Cambridge', doc)

    def test_removes_a_quote_that_spans_lines_and_a_latex_author_command_written_with_spaces(self):
        doc = clean('He said "the first line\nand the second line" and moved on, so we kept going.', 'doc')
        self.assertNotRegex(doc, 'first line|second line')
        self.assertIn('moved on', doc)
        paper = clean('\\begin{document}\n\\author  [1] {Ada Lovelace}\n\\thanks {Byron}\nWe study flow matching here.\n',
                      'paper')
        self.assertNotRegex(paper, 'Ada|Lovelace|Byron')
        self.assertIn('We study flow matching', paper)

    def test_removes_contact_details_written_inside_ordinary_prose(self):
        doc = clean('Write to ada@example.org or call +1 (617) 555-0142 about the plan, see https://example.org/x/y '
                    'and visit 12 Oxford Street for the notes, then we start.', 'doc')
        for gone in ['ada@', 'example', '555', 'https', 'Oxford']:
            self.assertNotIn(gone, doc)
        self.assertIn('about the plan', doc)
        self.assertIn('for the notes, then we start', doc)

    def test_a_name_signed_on_the_sign_off_line_is_removed_from_the_body_too(self):
        d = self.home()
        (d / 'raw' / 'email-2025-d4.txt').write_text('I think zorbak made the key point about the sampler here.\n\nThanks, Zorbak\n')
        seed(d)
        mail = (d / 'clean' / 'email-2025-d4.md').read_text()
        self.assertIn('made the key point', mail)
        self.assertNotRegex(mail, '(?i)orbak')

    # Intent: DISTILL.md's promise that names.txt names and names found in mail
    # headers are removed, held for names that start or end with a non-ASCII
    # letter, such as José, Zoë or Émile.
    def test_removes_names_that_start_or_end_with_a_non_ascii_letter(self):
        doc = clean('José agreed with the plan, and we met with Zoë after Émile left.', 'doc', ['José', 'Zoë', 'Émile'])
        self.assertEqual(doc, 'agreed with the plan, and we met with after left.')
        mail = clean('To: Émile Roux <emile@example.org>\nCc: José Ortiz <jose@example.org>\n\nHi Émile,\n\n'
                     'José reran the baseline and the gap closes once the sampler uses more steps. '
                     'Émile can check the plots tonight.\n\nThanks,\nZoë\n', 'email')
        self.assertEqual(mail, 'reran the baseline and the gap closes once the sampler uses more steps. '
                               'can check the plots tonight.')

    # Intent: names.txt saved on Windows, where PowerShell 5's Out-File
    # -Encoding utf8 starts the file with a byte order mark, still removes its
    # first name.
    def test_the_first_names_txt_name_is_removed_when_the_file_starts_with_a_byte_order_mark(self):
        d = self.home()
        (d / 'names.txt').write_bytes(b'\xef\xbb\xbfCambridge\r\nSomerville\r\n')
        (d / 'raw' / 'doc-2023-d2.txt').write_text('Cambridge is where we meet, and Somerville is where we eat.\n')
        seed(d)
        self.assertEqual((d / 'clean' / 'doc-2023-d2.md').read_text(),
                         '---\nkind: doc\nyear: 2023\nwords: 9\n---\n\nis where we meet, and is where we eat.\n')

    # Intent: a bug fix. The signature under a sign-off that names the sender on
    # the same line is cut when the name has a non-ASCII letter, as for Thanks, Zoe.
    def test_cuts_the_signature_after_a_same_line_sign_off_with_a_non_ascii_name(self):
        for signoff in ['Thanks, Zoë', 'Best, Émile Roux']:
            with self.subTest(signoff):
                mail = clean(f'The plots look right to me.\n\n{signoff}\nPhD student, Lab of Machine Learning\n', 'email')
                self.assertEqual(mail, 'The plots look right to me.')

    def test_a_names_txt_that_exists_but_cannot_be_read_is_an_error_a_missing_one_is_not(self):
        d = self.home()
        (d / 'names.txt').unlink()
        seed(d)
        shutil.rmtree(d / 'clean')
        (d / 'names.txt').mkdir()
        # IsADirectoryError on Linux and macOS, PermissionError on Windows.
        with self.assertRaises(OSError) as raised:
            seed(d)
        self.assertNotIsInstance(raised.exception, FileNotFoundError)

    def test_drops_an_outlook_style_quoted_block_and_names_under_it(self):
        d = self.home()
        (d / 'raw' / 'email-2025-c3.txt').write_text(
            'Sounds good, I will send the draft tonight with the new plots attached.\n\nFrom: Priya Nair\nSent: Monday\nsecret quoted line\n')
        seed(d)
        mail = (d / 'clean' / 'email-2025-c3.md').read_text()
        self.assertIn('send the draft tonight', mail)
        self.assertNotRegex(mail, 'Priya|secret')

    def test_a_later_run_cleans_only_items_added_since_and_leaves_earlier_output_bytes_alone(self):
        d = self.home()
        seed(d)
        old = d / 'clean' / 'email-2025-a1.md'
        old.write_text('edited by hand\n')
        (d / 'raw' / 'email-2026-b2.txt').write_text(EMAIL.replace('Thursday', 'Monday'))
        self.assertEqual([os.path.basename(f) for f in seed(d)], ['email-2026-b2.md'])
        self.assertEqual(old.read_text(), 'edited by hand\n')

    def test_private_paths_are_refused_inside_git_repos_and_infinitary_folders_links_followed(self):
        base = self.priv('.eddy-test-paths-')
        repo = base / 'repo'
        (repo / 'inside').mkdir(parents=True)
        subprocess.run(['git', 'init', '-q'], cwd=repo, check=True)
        with self.assertRaisesRegex(ValueError, 'git repo'):
            assert_private(repo / 'inside' / 'new' / 'file.txt')
        d = self.home()
        link_dir(repo / 'inside', d / 'clean')
        with self.assertRaisesRegex(ValueError, 'git repo'):
            seed(d)
        self.assertEqual(os.listdir(repo / 'inside'), [])
        # A link whose target does not exist yet is judged by that target.
        (repo / 'inside' / 'gone').mkdir()
        os.unlink(d / 'clean')
        link_dir(repo / 'inside' / 'gone', d / 'clean')
        (repo / 'inside' / 'gone').rmdir()
        with self.assertRaisesRegex(ValueError, 'git repo'):
            seed(d)
        self.assertEqual(os.listdir(repo / 'inside'), [])
        bare = base / 'bare.git'
        subprocess.run(['git', 'init', '-q', '--bare', str(bare)], check=True)
        with self.assertRaisesRegex(ValueError, 'git repo'):
            assert_private(bare / 'new' / 'file.txt')
        (base / 'Infinitary' / 'evidence').mkdir(parents=True)
        with self.assertRaisesRegex(ValueError, 'Infinitary folder'):
            assert_private(base / 'Infinitary' / 'evidence')

    # Runs the leak check in a fresh repo of synthetic text against a synthetic
    # private folder; build(git, put) shapes the repo.
    def leak(self, build):
        private = self.home()
        seed(private)
        repo = Path(tempfile.mkdtemp(prefix='eddy-repo-'))
        self.addCleanup(shutil.rmtree, repo, ignore_errors=True)

        def git(*args):
            subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', *args], cwd=repo, check=True,
                           capture_output=True)

        def put(name, text):
            (repo / name).write_text(text)

        git('init', '-q', '-b', 'main')
        build(git, put)
        run = subprocess.run([sys.executable, str(LEAK), '--home', str(private)], cwd=repo, capture_output=True,
                             text=True)
        return run.returncode, run.stderr

    def test_leak_check_fails_on_8_words_in_a_row_committed_or_only_staged_and_passes_on_7(self):
        def committed(git, put):
            put('VOICE.md', f'Eddy writes: {EIGHT}')
            commit(git, 'x')
        code, err = self.leak(committed)
        self.assertEqual(code, 1)
        self.assertIn('VOICE.md', err)

        def staged(git, put):
            put('VOICE.md', 'clean')
            commit(git, 'x')
            put('VOICE.md', EIGHT)
            git('add', '.')
        self.assertEqual(self.leak(staged)[0], 1)

        def seven(git, put):
            put('VOICE.md', 'Gap closes once the sampler uses more.')
            commit(git, 'x')
        self.assertEqual(self.leak(seven)[0], 0)

    def test_leak_check_fails_on_text_added_in_a_merge_commit_alone_and_deleted_later(self):
        def build(git, put):
            put('a.txt', 'a')
            commit(git, 'a')
            git('checkout', '-q', '-b', 'side')
            put('b.txt', 'b')
            commit(git, 'b')
            git('checkout', '-q', 'main')
            put('c.txt', 'c')
            commit(git, 'c')
            git('merge', '-q', '--no-commit', '--no-ff', 'side')
            put('VOICE.md', EIGHT)
            commit(git, 'merge')
            git('rm', '-q', 'VOICE.md')
            git('commit', '-q', '-m', 'remove')
        code, err = self.leak(build)
        self.assertEqual(code, 1)
        self.assertIn('VOICE.md', err)

    def test_leak_check_fails_on_private_text_that_appears_only_in_a_commit_message(self):
        def build(git, put):
            put('README.md', 'public\n')
            git('add', '.')
            git('commit', '-q', '-m', EIGHT)
        code, err = self.leak(build)
        self.assertEqual(code, 1)
        self.assertIn('commit (', err)

    def test_leak_check_exits_2_with_no_private_text_unless_skip_if_empty(self):
        empty = self.priv('.eddy-test-empty-')
        run = lambda *args: subprocess.run([sys.executable, str(LEAK), '--home', str(empty), *args], cwd=ROOT,
                                           capture_output=True).returncode
        self.assertEqual(run(), 2)
        self.assertEqual(run('--skip-if-empty'), 0)

    def test_leak_check_reports_a_staged_leak_even_when_a_submodule_entry_is_staged_before_it(self):
        def build(git, put):
            put('README.md', 'public\n')
            commit(git, 'base')
            git('update-index', '--add', '--cacheinfo', '160000,1111111111111111111111111111111111111111,a-sub')
            put('b.txt', f'{EIGHT}\n')
            git('add', 'b.txt')
        code, err = self.leak(build)
        self.assertEqual(code, 1)
        self.assertIn('b.txt', err)


def commit(git, message):
    git('add', '.')
    git('commit', '-q', '-m', message)


# The approved block in VOICE.md (DISTILL.md "Private seed"): between
# <!-- seeded:start --> and <!-- seeded:end -->, one header line with the
# total count and years, then plain trait lines with no quotes.
def seeded_problems(text):
    block = re.search(r'<!-- seeded:start -->\n([\s\S]*?)<!-- seeded:end -->', text)
    marks = re.findall(r'<!-- seeded:(?:start|end) -->', text)
    heads = re.findall(r'^_Seeded from private writing', text, re.M)
    if not block:
        return ['markers'] if marks or heads else []
    if len(marks) != 2 or len(heads) > 1:
        return ['markers']
    lines = [line for line in block.group(1).split('\n') if line.strip()]
    header, traits = (lines[0] if lines else ''), lines[1:]
    problems = []
    if not re.fullmatch(r'_Seeded from private writing: [0-9]+ items, 20[0-9]{2}-20[0-9]{2}; approved by Eddy\. '
                        r'Public sample: (none yet|[0-9]+ items, 20[0-9]{2}-20[0-9]{2})\._', header):
        problems.append('header')
    # Plain: one sentence of letters and basic punctuation, so no quote, digit,
    # link, address or markup can carry private text into the public repo.
    for line in traits:
        if len(line) > 160 or not re.fullmatch(r"- (?:[A-Za-z,;.\- ]|(?<=[A-Za-z])'(?=[A-Za-z]))+", line):
            problems.append(f'trait: {line}')
    return problems


class VoiceTest(unittest.TestCase):
    def test_voice_md_carries_the_approved_seeded_header_and_quote_free_traits(self):
        self.assertEqual(seeded_problems((ROOT / 'VOICE.md').read_text(encoding='utf-8')), [])
        header = '_Seeded from private writing: 150 items, 2019-2026; approved by Eddy. Public sample: none yet._'
        wrap = lambda body: f'<!-- seeded:start -->\n{body}\n<!-- seeded:end -->'
        self.assertEqual(seeded_problems(wrap(f'{header}\n- Short, direct sentences.')), [])
        self.assertEqual(seeded_problems(wrap('- Short, direct sentences.')), ['header'])
        twice = wrap(f'{header}\n- A.') + '\n' + wrap(f'{header}\n- B.')
        self.assertEqual(seeded_problems(twice), ['markers'])
        self.assertEqual(seeded_problems(f'{header}\n<!-- seeded:start -->'), ['markers'])
        self.assertEqual(seeded_problems(wrap('')), ['header'])
        self.assertEqual(len(seeded_problems(wrap(f'{header}\n- Opens with "so".'))), 1)
        for bad in ['Opens with so in 2019.', 'Links to a.edu/x.', 'Uses `code`.', "Says 'so' often.", '**Bold** claim.',
                    f"Long {'word ' * 40}."]:
            self.assertEqual(len(seeded_problems(wrap(f'{header}\n- {bad}'))), 1, bad)
        self.assertEqual(seeded_problems(wrap(f"{header}\n- Doesn't hedge; states the result first, then why.")), [])
        self.assertEqual(len(seeded_problems(wrap(header.replace('none yet', 'x')))), 1)


if __name__ == '__main__':
    unittest.main()
