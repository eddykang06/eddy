#!/usr/bin/env python3
"""Incremental pull of the eddykang06/eddy living docs and content ledger into a
local cache, so the /eddy skill reads files instead of guessing them.

Usage:
  python3 scripts/pull_eddy.py [--dir <cacheDir>] [--help]

Cache:  --dir, else $EDDY_PULL_DIR, else ~/.cache/eddy
Remote: raw.githubusercontent.com, falling back to cdn.jsdelivr.net.
        $EDDY_PULL_BASE replaces both with one base URL (a fork, or a local
        server while testing an unpublished copy).

Needs Python 3.9+ and nothing from pip. No LLM. Exits 1 on any failed fetch or
hash mismatch, leaving the cache as it was for that file.
"""
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

OWNER, REPO, BRANCH = 'eddykang06', 'eddy', 'main'
ROOT_DOCS = ['ENTRY.md', 'RESEARCH.md', 'TOOLS.md', 'OPINIONS.md', 'VOICE.md']
FETCH_TIMEOUT_S = 30
# Manifest paths become local file paths, so only plain files directly under
# content/ are accepted; anything else could write outside the cache.
CONTENT_PATH = re.compile(r'content/[A-Za-z0-9][A-Za-z0-9._-]*\.md')
SHA256 = re.compile(r'[0-9a-f]{64}')

USAGE = f"""Usage: python3 scripts/pull_eddy.py [--dir <cacheDir>] [--help]

Syncs {', '.join(ROOT_DOCS)} and content/*.md (via content/MANIFEST.json)
from {OWNER}/{REPO}@{BRANCH} into a local cache.

Options:
  --dir <path>   Cache directory (default: $EDDY_PULL_DIR or ~/.cache/eddy)
  --help         Show this help

Env:
  EDDY_PULL_DIR   Default cache directory
  EDDY_PULL_BASE  Single remote base URL, replacing GitHub and jsDelivr
"""


def parse_args(argv):
    cache_dir, show_help = os.environ.get('EDDY_PULL_DIR') or None, False
    args = iter(argv)
    for a in args:
        if a in ('--help', '-h'):
            show_help = True
        elif a == '--dir':
            cache_dir = next(args, None)
            if cache_dir is None:
                raise ValueError('--dir needs a path')
        elif a.startswith('--dir='):
            cache_dir = a[len('--dir='):]
        else:
            raise ValueError(f'unknown argument: {a}')
    return cache_dir, show_help


def remote_bases():
    override = os.environ.get('EDDY_PULL_BASE')
    if override:
        return [override.rstrip('/')]
    return [
        f'https://raw.githubusercontent.com/{OWNER}/{REPO}/{BRANCH}',
        f'https://cdn.jsdelivr.net/gh/{OWNER}/{REPO}@{BRANCH}',
    ]


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def fetch_bytes(rel_path):
    for base in remote_bases():
        url = f'{base}/{rel_path}'
        try:
            with urllib.request.urlopen(url, timeout=FETCH_TIMEOUT_S) as res:
                return res.read()
        except urllib.error.HTTPError as err:
            last_err = f'HTTP {err.code} for {url}'
        except Exception as err:
            last_err = f"{url}: {getattr(err, 'reason', err)}"
    raise RuntimeError(last_err)


def hash_of(path):
    try:
        return sha256(path.read_bytes())
    except OSError:
        return None


def main():
    cache_dir, show_help = parse_args(sys.argv[1:])
    if show_help:
        sys.stdout.write(USAGE)
        return
    cache = Path(os.path.abspath(cache_dir or Path.home() / '.cache' / 'eddy'))
    (cache / 'content').mkdir(parents=True, exist_ok=True)

    manifest_bytes = fetch_bytes('content/MANIFEST.json')
    entries = json.loads(manifest_bytes.decode('utf-8')).get('files') or []
    for e in entries:
        path, digest = e.get('path'), e.get('sha256')
        if not (isinstance(path, str) and CONTENT_PATH.fullmatch(path)):
            raise ValueError(f'manifest path refused: {json.dumps(path)}')
        if not (isinstance(digest, str) and SHA256.fullmatch(digest)):
            raise ValueError(f'manifest entry {path} has no sha256')

    counts = {'new': 0, 'updated': 0, 'removed': 0}

    for e in entries:
        dest = cache / e['path']
        local_hash = hash_of(dest)
        if local_hash == e['sha256']:
            continue
        data = fetch_bytes(e['path'])
        got = sha256(data)
        if got != e['sha256']:
            raise ValueError(f"hash mismatch for {e['path']}: got {got}, manifest says {e['sha256']} "
                             '(the remote may be mid-update; retry shortly)')
        dest.write_bytes(data)
        counts['new' if local_hash is None else 'updated'] += 1

    wanted = {e['path'] for e in entries}
    for f in (cache / 'content').iterdir():
        if not f.name.endswith('.md') or f.name == 'README.md' or f'content/{f.name}' in wanted:
            continue
        f.unlink()
        counts['removed'] += 1

    (cache / 'content' / 'MANIFEST.json').write_bytes(manifest_bytes)

    # Root docs are not in the manifest: they are fetched every run and written
    # only when their bytes changed.
    for doc in ROOT_DOCS:
        data = fetch_bytes(doc)
        dest = cache / doc
        local_hash = hash_of(dest)
        if local_hash == sha256(data):
            continue
        dest.write_bytes(data)
        counts['new' if local_hash is None else 'updated'] += 1

    print(f"pulled: {counts['new']} new / {counts['updated']} updated / {counts['removed']} removed -> {cache}")


if __name__ == '__main__':
    try:
        main()
    except Exception as err:
        print(f'pull-eddy: {err}', file=sys.stderr)
        sys.exit(1)
