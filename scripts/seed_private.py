#!/usr/bin/env python3
"""Turn raw private writing into cleaned text for seeding VOICE.md. No AI model.

  python3 scripts/seed_private.py [--home <dir>]

<home> (default $EDDY_PRIVATE or ~/eddy-private) holds
  raw/<kind>-<year>-<id>.txt     kind is email, doc or paper (.tex for papers)
  clean/<kind>-<year>-<id>.md    kind, year, word count, cleaned text
  names.txt                      optional, one name to remove per line

An item that already has a clean file is skipped, so a later run handles
only items added since; delete clean/ to redo everything.
Python 3.9+, nothing from pip.
"""
import os
import re
import sys
from pathlib import Path

NAME = re.compile(r'(email|doc|paper)-([0-9]{4})-([A-Za-z0-9_.-]+)\.(txt|tex)')
SIGNOFF = 'Best regards|Best|Regards|Thanks|Thank you|Cheers|Sincerely|Warmly'
TITLES = {'Professor', 'Prof', 'Dr', 'Mr', 'Ms', 'Mrs', 'Mx'}
# re.A, on patterns without \s, keeps \w, \b and case-insensitive matching
# ASCII-only as in the earlier JavaScript version of this script, whose \s was
# Unicode, so new clean files match the ones it wrote. Names are the exception:
# found, removed and matched after a sign-off in any script, so José or Émile
# goes whole and the signature under Thanks, Zoë is cut.
A = re.A


def resolve_home(argv=None, env=None):
    argv = sys.argv[1:] if argv is None else argv
    env = os.environ if env is None else env
    if '--home' in argv:
        return os.path.abspath(argv[argv.index('--home') + 1])
    return os.path.abspath(env.get('EDDY_PRIVATE') or Path.home() / 'eddy-private')


# Every private read and write goes through this: the real path, links
# followed, must be outside git working trees, bare repositories and
# Infinitary's own folders (temp, evidence, downloads), which the app keeps. A
# path not yet created is judged by its nearest existing folder, and a dangling
# link by its target. A link chain that does not resolve within 40 hops is
# refused.
def assert_private(path):
    near, hops = os.path.abspath(path), 0
    while not os.path.exists(near):
        if hops > 40:
            raise ValueError(f'private path has a link loop: {path}')
        try:
            near = os.path.abspath(os.path.join(os.path.dirname(near), os.readlink(near)))
        except OSError:
            near = os.path.dirname(near)
        hops += 1
    real = d = os.path.realpath(near)
    while True:
        bare = all(os.path.exists(os.path.join(d, n)) for n in ('HEAD', 'objects', 'refs'))
        if os.path.exists(os.path.join(d, '.git')) or bare:
            raise ValueError(f'private path is inside a git repo: {real}')
        if os.path.dirname(d) == d:
            break
        d = os.path.dirname(d)
    if re.search(r'[\\/]infinitary[\\/]', real + '/', re.I):
        raise ValueError(f'private path is inside an Infinitary folder: {real}')
    return path


# Removes the braced argument of author-like commands, nested braces included,
# e.g. \author{Ada \thanks{...}}, which a plain [^}]* match would cut short.
AUTHOR = re.compile(r'\\(?:author|affil|affiliation|thanks|email|institute|address)\*?\s*(?:\[[^\]]*\]\s*)?\{')


def drop_authors(t):
    while m := AUTHOR.search(t):
        depth, j = 1, m.end()
        while j < len(t) and depth:
            if t[j] == '{':
                depth += 1
            elif t[j] == '}':
                depth -= 1
            j += 1
        t = f'{t[:m.start()]} {t[j:]}'
    return t


def before(text, pattern, flags=0):
    """The text up to the first match of pattern, or all of it."""
    m = re.search(pattern, text, flags)
    return text[:m.start()] if m else text


def strip_latex(t):
    t = t.split('\\begin{document}')[-1]
    t = before(t, r'\\bibliography|\\end\{document\}|\\(?:sub)?section\*?\{Acknowledg', re.I | A)
    t = drop_authors(re.sub(r'(^|[^\\])%[^\r\n]*', r'\1', t, flags=re.M))
    t = re.sub(r'\\begin\{(equation|align|figure|table|tabular|algorithm)\*?\}[\s\S]*?\\end\{\1\*?\}', ' ', t)
    t = re.sub(r'\$\$[\s\S]*?\$\$|\$[^$]*\$', ' ', t)
    t = re.sub(r'\\(cite\w*|ref|eqref|label|url)\{[^}]*\}', ' ', t, flags=A)
    t = re.sub(r'\\[A-Za-z]+\*?(\[[^\]]*\])?', ' ', t)
    return re.sub(r'[{}~]', ' ', t)


# Mail only: its own text, without quoted replies, forwards, headers,
# greeting and signature, and the names those reveal (removed everywhere).
def mail(raw):
    names = []

    def add(s):
        for w in re.findall(r'\b[^\W\d_]+\b', s):
            if w[0].isupper() and w[1:].islower() and w not in TITLES and w not in names:
                names.append(w)

    for line in re.split(r'\r?\n', raw):
        if re.match(r'(Hi|Hello|Hey|Dear)\b', line, re.I | A):
            add(re.sub(r'^\w+', '', line, flags=A))
        if re.match(r'(From|To|Cc|Bcc):', line):
            add(re.sub(r'^\w+:', '', re.sub(r'<[^>]*>', '', line), flags=A))
    for m in re.finditer(rf'^(?:{SIGNOFF})[,.!]?[ \t]+([^\n]{{1,40}})$', raw, re.I | re.M | A):
        add(m.group(1))
    for m in re.finditer(rf'^(?:{SIGNOFF})[,.!]?[ \t]*\r?\n([^\n]{{1,40}})', raw, re.I | re.M | A):
        add(m.group(1))
    for m in re.finditer(r'(?:AM|PM),?\s+([\s\S]{1,80}?)\s+wrote:', raw):
        add(re.sub(r'<[^>]*>', '', m.group(1)))
    text = before(raw, r'\r?\n(?:-{2,} ?Original Message ?-{2,}|-{3,} ?Forwarded message ?-{3,}'
                       r'|Begin forwarded message:|On [\s\S]{5,200}?wrote:|From: .+\r?\nSent: )')
    text = before(text, r'\r?\n-- ?\r?\n')
    word = r'(?u:[^\W\d_]){2,}'
    text = before(text, rf'\r?\n(?:{SIGNOFF})[,.!]?[ \t]*(?:{word}(?: {word})?)?[ \t]*(?:\r?\n|\Z)'
                        r'|\r?\nSent from my ', re.I | A)
    text = re.sub(r'^(>|From:|To:|Cc:|Bcc:|Subject:|Date:)[^\r\n]*', '', text, flags=re.M)
    text = re.sub(r'^(Hi|Hello|Hey|Dear)\b[^\n]*$', '', text, flags=re.I | re.M | A)
    return text, names


# Every kind: quoted passages (which may span lines), contact details and
# proper names. A capitalised word after a lowercase word or comma is taken
# for a name and removed; sentence-initial words and all-caps acronyms stay.
# Non-ASCII letters count as part of such a word, so Zoë goes whole instead of
# leaving an ë that the names list can no longer match.
def scrub(text, names):
    t = re.sub(r'"[^"]{3,1500}"|“[^”]{3,1500}”', ' ', text)
    t = re.sub(r'[\w.+-]+@[\w-]+(\.[\w-]+)+', ' ', t, flags=A)
    t = re.sub(r'\b(https?://|www\.)\S+', ' ', t)
    t = re.sub(r'\+?[0-9][0-9\s().-]{7,}[0-9]', ' ', t)
    t = re.sub(r'\b[0-9]+\s+(?:[A-Z][a-z]+\s+){1,3}(?:St|Street|Ave|Avenue|Rd|Road|Blvd|Dr|Drive|Ln|Lane|Way|Hall|House)\b\.?',
               ' ', t)
    cap = r'[A-Z][a-z](?:[a-z]|[^\x00-\x7f\W\d_])*'
    t = re.sub(rf'([a-z,;]\s+){cap}(\s+{cap})*', r'\1 ', t)
    for n in names:
        t = re.sub(rf'\b{re.escape(n)}\b', ' ', t, flags=re.I)
    t = re.sub(r'\n{3,}', '\n\n', re.sub(r'[ \t]+', ' ', t))
    # Also drops a byte order mark, which str.strip() keeps and the
    # JavaScript version dropped.
    return re.sub(r'^[\s\ufeff]+|[\s\ufeff]+\Z', '', t)


def clean(raw, kind, names=()):
    if kind == 'email':
        text, found = mail(raw)
        return scrub(text, [*names, *found])
    return scrub(strip_latex(raw) if kind == 'paper' else raw, names)


def read_text(path):
    # Bytes, not text mode, so CRLF line endings reach the patterns unchanged.
    # utf-8-sig drops the byte order mark that Windows PowerShell 5 writes for
    # -Encoding utf8, which would otherwise stick to the first name or header.
    return Path(assert_private(path)).read_bytes().decode('utf-8-sig', 'replace')


def seed(home):
    assert_private(home)
    os.makedirs(assert_private(os.path.join(home, 'clean')), exist_ok=True)
    try:
        names = [n for n in re.split(r'\r?\n', read_text(os.path.join(home, 'names.txt'))) if n]
    except FileNotFoundError:
        names = []
    made = []
    for file in sorted(os.listdir(assert_private(os.path.join(home, 'raw')))):
        m = NAME.fullmatch(file)
        if not m:
            continue
        out = os.path.join(home, 'clean', re.sub(r'\.(txt|tex)$', '.md', file))
        if os.path.exists(out):
            continue
        text = clean(read_text(os.path.join(home, 'raw', file)), m.group(1), names)
        body = f'---\nkind: {m.group(1)}\nyear: {m.group(2)}\nwords: {len(text.split())}\n---\n\n{text}\n'
        with open(assert_private(out), 'xb') as f:
            f.write(body.encode('utf-8'))
        made.append(out)
    return made


if __name__ == '__main__':
    print(f'cleaned {len(seed(resolve_home()))} new item(s)')
