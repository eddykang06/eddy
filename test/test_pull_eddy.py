# Intent: the pull contract in README.md "How it works", taken from
# kunchenguid/kun: a pull is incremental by manifest hash, deletes files the
# manifest dropped, and stops instead of guessing when a fetch fails or the
# bytes do not match. Each test serves a copy of this repo's real docs plus the
# fixture ledger items over HTTP, the way raw GitHub would.
import functools
import http.server
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PULL = ROOT / 'scripts' / 'pull_eddy.py'
BUILD = ROOT / 'scripts' / 'build_manifest.py'
DOCS = ['ENTRY.md', 'RESEARCH.md', 'TOOLS.md', 'OPINIONS.md', 'VOICE.md']
HOME = 'content/2026-12-27_site_eddykang-com.md'
RESEARCH = 'content/2026-12-27_site_eddykang-com-research.md'


def python(*args, env=None):
    return subprocess.run([sys.executable, *map(str, args)], env={**os.environ, **(env or {})},
                          capture_output=True, text=True)


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class PullTest(unittest.TestCase):
    def tempdir(self, prefix):
        d = Path(tempfile.mkdtemp(prefix=prefix))
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        return d

    # A remote holding this repo's root docs, content/README.md and the two
    # fixture items, with a manifest built by the real build script.
    def make_remote(self):
        remote = self.tempdir('eddy-remote-')
        for doc in DOCS:
            shutil.copy(ROOT / doc, remote / doc)
        shutil.copytree(ROOT / 'test' / 'fixtures' / 'content', remote / 'content')
        shutil.copy(ROOT / 'content' / 'README.md', remote / 'content' / 'README.md')
        built = python(BUILD, '--root', remote)
        self.assertEqual(built.returncode, 0, built.stderr)
        return remote

    def serve(self, directory):
        server = http.server.ThreadingHTTPServer(
            ('127.0.0.1', 0), functools.partial(QuietHandler, directory=str(directory)))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return f'http://127.0.0.1:{server.server_address[1]}'

    def pull(self, base, cache):
        return python(PULL, '--dir', cache, env={'EDDY_PULL_BASE': base})

    def test_first_pull_into_an_empty_cache_copies_every_root_doc_and_content_file(self):
        remote = self.make_remote()
        base = self.serve(remote)
        cache = self.tempdir('eddy-cache-')

        r = self.pull(base, cache)

        self.assertEqual(r.returncode, 0, r.stderr)
        # 5 root docs + 2 fixture items
        self.assertRegex(r.stdout, r'^pulled: 7 new / 0 updated / 0 removed')
        for rel in [*DOCS, HOME, RESEARCH, 'content/MANIFEST.json']:
            self.assertEqual((cache / rel).read_bytes(), (remote / rel).read_bytes(), rel)

    def test_second_pull_with_nothing_changed_downloads_nothing(self):
        base = self.serve(self.make_remote())
        cache = self.tempdir('eddy-cache-')
        self.assertEqual(self.pull(base, cache).returncode, 0)

        r = self.pull(base, cache)

        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertRegex(r.stdout, r'^pulled: 0 new / 0 updated / 0 removed')

    def test_pull_updates_a_changed_content_file_and_deletes_one_the_manifest_dropped(self):
        remote = self.make_remote()
        base = self.serve(remote)
        cache = self.tempdir('eddy-cache-')
        self.assertEqual(self.pull(base, cache).returncode, 0)

        with open(remote / HOME, 'a') as f:
            f.write('\nUpdated after the first pull.\n')
        (remote / RESEARCH).unlink()
        self.assertEqual(python(BUILD, '--root', remote).returncode, 0)
        r = self.pull(base, cache)

        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertRegex(r.stdout, r'^pulled: 0 new / 1 updated / 1 removed')
        self.assertTrue((cache / HOME).read_text().endswith('Updated after the first pull.\n'))
        self.assertFalse((cache / RESEARCH).exists())

    def test_file_whose_bytes_differ_from_the_manifest_stops_the_pull_and_is_not_written(self):
        remote = self.make_remote()
        with open(remote / HOME, 'a') as f:
            f.write('changed after the manifest was built\n')
        base = self.serve(remote)
        cache = self.tempdir('eddy-cache-')

        r = self.pull(base, cache)

        self.assertEqual(r.returncode, 1)
        self.assertRegex(r.stderr, r'^pull-eddy: hash mismatch for content/2026-12-27_site_eddykang-com\.md')
        self.assertFalse((cache / HOME).exists())

    def test_unreachable_remote_stops_the_pull_with_exit_code_1(self):
        with socket.socket() as s:
            s.bind(('127.0.0.1', 0))
            port = s.getsockname()[1]
        cache = self.tempdir('eddy-cache-')

        r = self.pull(f'http://127.0.0.1:{port}', cache)

        self.assertEqual(r.returncode, 1)
        self.assertRegex(r.stderr, r'^pull-eddy: .*content/MANIFEST\.json')
        self.assertFalse((cache / 'ENTRY.md').exists())

    # Intent: the cache location skills/eddy/SKILL.md documents, $EDDY_PULL_DIR
    # or else ~/.cache/eddy, when no --dir is given.
    def test_without_dir_the_cache_is_eddy_pull_dir_or_else_home_cache_eddy(self):
        base = self.serve(self.make_remote())
        chosen = self.tempdir('eddy-cache-')
        home = self.tempdir('eddy-home-')
        env = {k: v for k, v in os.environ.items() if k != 'EDDY_PULL_DIR'}
        env.update(EDDY_PULL_BASE=base, HOME=str(home), USERPROFILE=str(home))

        def run(extra):
            return subprocess.run([sys.executable, str(PULL)], env={**env, **extra}, capture_output=True, text=True)

        r = run({'EDDY_PULL_DIR': str(chosen)})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((chosen / 'ENTRY.md').exists())
        self.assertFalse((home / '.cache').exists())

        r = run({})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((home / '.cache' / 'eddy' / 'ENTRY.md').exists())


class ManifestTest(unittest.TestCase):
    # Intent: consumers verify every file against content/MANIFEST.json, so a
    # stale committed manifest would break every pull of this repo.
    def test_committed_manifest_matches_content(self):
        r = python(BUILD, '--check')
        self.assertEqual(r.returncode, 0, r.stderr)

    # Intent: the Python port writes the manifest exactly as the committed one
    # is laid out, so a rebuild changes only the lines whose content changed.
    def test_rebuild_writes_the_committed_manifest_byte_for_byte_apart_from_updated_at(self):
        root = Path(tempfile.mkdtemp(prefix='eddy-root-'))
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        shutil.copytree(ROOT / 'content', root / 'content', ignore=shutil.ignore_patterns('MANIFEST.json'))

        r = python(BUILD, '--root', root)

        self.assertEqual(r.returncode, 0, r.stderr)
        committed = (ROOT / 'content' / 'MANIFEST.json').read_bytes().split(b'\n')
        rebuilt = (root / 'content' / 'MANIFEST.json').read_bytes().split(b'\n')
        self.assertRegex(rebuilt[2], rb'^  "updated_at": "\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z",$')
        self.assertEqual(rebuilt[:2] + rebuilt[3:], committed[:2] + committed[3:])


if __name__ == '__main__':
    unittest.main()
