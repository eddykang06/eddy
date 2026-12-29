#!/usr/bin/env python3
"""Fail when 8 consecutive words of private text appear in any file content,
commit message or tag message git holds: staged now, or in any commit on any
branch (merge commits included).

  python3 scripts/check_private_leak.py [--home <dir>] [--skip-if-empty]

Compares against raw/ and clean/ under the private home (see
seed_private.py), lowercased letters and digits only, so case and
punctuation do not hide a copy. Run it after `git add`. With no private text
it exits 2, since nothing was compared; --skip-if-empty exits 0 instead, for
a public-only run. Python 3.9+, nothing from pip.
"""
import os
import re
import subprocess
import sys

from seed_private import assert_private, resolve_home

WINDOW = 8


def grams(text):
    # [^\W_] is a letter or digit in any script.
    words = re.findall(r'[^\W_]+', text.lower())
    return {' '.join(words[i:i + WINDOW]) for i in range(len(words) - WINDOW + 1)}


def private_grams(home):
    priv = set()
    for name in ('raw', 'clean'):
        d = os.path.join(home, name)
        if not os.path.exists(d):
            continue
        for f in os.listdir(assert_private(d)):
            with open(assert_private(os.path.join(d, f)), 'rb') as fh:
                priv |= grams(fh.read().decode('utf-8', 'replace'))
    return priv


# One traversal of every object reachable from any ref (merge commits and
# deleted files included) plus the staged blobs, read through one cat-file.
def find_leaks(priv, repo):
    def git(*args, input=None):
        return subprocess.run(['git', *args], cwd=repo, input=input, stdout=subprocess.PIPE, check=True).stdout

    paths = {}
    for line in git('rev-list', '--all', '--objects').decode('utf-8', 'replace').split('\n'):
        sha, _, path = line.partition(' ')
        if sha:
            paths[sha] = path
    for line in git('ls-files', '-s').decode('utf-8', 'replace').split('\n'):
        m = re.fullmatch(r'([0-9]+) ([0-9a-f]{40}) [0-9]\t(.+)', line)
        if m and m.group(1) != '160000':
            paths[m.group(2)] = m.group(3)
    out = git('cat-file', '--batch', input=('\n'.join(paths) + '\n').encode())
    hits, read, at = [], 0, 0
    while at < len(out):
        nl = out.index(b'\n', at)
        sha, kind, size = (out[at:nl].decode('latin-1').split(' ') + ['', ''])[:3]
        # A missing or malformed entry would otherwise skip content silently and
        # report a clean result for text that was never read.
        if not re.fullmatch(r'[0-9]+', size):
            raise RuntimeError(f'git could not read object {sha}: {kind}')
        read += 1
        end = nl + 1 + int(size)
        if kind != 'tree' and not grams(out[nl + 1:end].decode('utf-8', 'replace')).isdisjoint(priv):
            hits.append(f'{paths.get(sha) or kind} ({sha[:8]})')
        at = end + 1
    if read != len(paths):
        raise RuntimeError(f'read {read} of {len(paths)} git objects')
    return hits


if __name__ == '__main__':
    argv = sys.argv[1:]
    priv = private_grams(resolve_home(argv))
    if not priv:
        print('NOT CHECKED: no private text found, so nothing was compared', file=sys.stderr)
        sys.exit(0 if '--skip-if-empty' in argv else 2)
    hits = find_leaks(priv, os.getcwd())
    if hits:
        print(f"private text ({WINDOW}+ words in a row) found in: {', '.join(hits)}", file=sys.stderr)
        sys.exit(1)
    print('no private text found in any file content git holds')
