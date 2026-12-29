#!/usr/bin/env python3
"""Rebuild content/MANIFEST.json from the files in content/.

Usage:
  python3 scripts/build_manifest.py                   # write the manifest if it changed
  python3 scripts/build_manifest.py --check           # exit 1 if it is out of date
  python3 scripts/build_manifest.py --root <repoDir>

Every content/*.md except README.md needs front matter with `source`, `id`
and `created_at`, and a file name of YYYY-MM-DD_<source>_<slug>.md whose
<source> matches the front matter. Python 3.9+, nothing from pip.
"""
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

NAME = re.compile(r'([0-9]{4}-[0-9]{2}-[0-9]{2})_([a-z0-9]+)_([A-Za-z0-9._-]+)\.md')


def parse_args(argv):
    check, root = False, Path(__file__).resolve().parent.parent
    args = iter(argv)
    for a in args:
        if a == '--check':
            check = True
        elif a == '--root':
            root = next(args, None)
            if root is None:
                raise ValueError('--root needs a path')
            root = Path(os.path.abspath(root))
        else:
            raise ValueError(f'unknown argument: {a}')
    return check, root


# Reads the flat `key: value` lines of a leading --- block; nested keys such as
# `parents:` lists are skipped because the manifest needs none of them.
def front_matter(text):
    m = re.match(r'---\r?\n([\s\S]*?)\r?\n---\r?\n', text)
    if not m:
        return None
    fields = {}
    for line in re.split(r'\r?\n', m.group(1)):
        kv = re.fullmatch(r'([A-Za-z_][A-Za-z0-9_]*):\s*(.*)', line)
        if not kv or kv.group(2) == '':
            continue
        value = re.sub(r'^"(.*)"$', r'\1', kv.group(2))
        fields[kv.group(1)] = re.sub(r"^'(.*)'$", r'\1', value)
    return fields


def build_files(content_dir):
    names = sorted(n for n in os.listdir(content_dir) if n.endswith('.md') and n != 'README.md')
    files, problems = [], []
    for name in names:
        data = (content_dir / name).read_bytes()
        fm = front_matter(data.decode('utf-8', 'replace'))
        name_match = NAME.fullmatch(name)
        if not name_match:
            problems.append(f'{name}: name is not YYYY-MM-DD_<source>_<slug>.md')
        if fm is None:
            problems.append(f'{name}: no front matter')
            continue
        for key in ('source', 'id', 'created_at'):
            if not fm.get(key):
                problems.append(f'{name}: front matter has no {key}')
        if name_match and fm.get('source') and name_match.group(2) != fm['source']:
            problems.append(f"{name}: file name says source {name_match.group(2)}, front matter says {fm['source']}")
        files.append({
            'created_at': fm.get('created_at'),
            'id': fm.get('id'),
            'path': f'content/{name}',
            'sha256': hashlib.sha256(data).hexdigest(),
            'source': fm.get('source'),
        })
    return files, problems


def main():
    check, root = parse_args(sys.argv[1:])
    content_dir = root / 'content'
    manifest_path = content_dir / 'MANIFEST.json'

    files, problems = build_files(content_dir)
    if problems:
        for p in problems:
            print(f'build-manifest: {p}', file=sys.stderr)
        sys.exit(1)

    try:
        current = json.loads(manifest_path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        current = None
    unchanged = isinstance(current, dict) and current.get('files') == files

    if check:
        if unchanged:
            print(f'build-manifest: up to date ({len(files)} files)')
            return
        print('build-manifest: content/MANIFEST.json is out of date; run python3 scripts/build_manifest.py',
              file=sys.stderr)
        sys.exit(1)

    # updated_at moves only when the file list does, so rerunning on an
    # unchanged ledger leaves nothing to commit.
    if unchanged:
        print(f'build-manifest: unchanged ({len(files)} files)')
        return
    now = datetime.now(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')
    manifest = {'version': 1, 'updated_at': now, 'files': files}
    # Written as bytes so Windows keeps the LF line endings the committed file has.
    manifest_path.write_bytes((json.dumps(manifest, indent=2, ensure_ascii=False) + '\n').encode('utf-8'))
    print(f'build-manifest: wrote {len(files)} files to content/MANIFEST.json')


if __name__ == '__main__':
    try:
        main()
    except Exception as err:
        print(f'build-manifest: {err}', file=sys.stderr)
        sys.exit(1)
