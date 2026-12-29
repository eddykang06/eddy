// Intent: the captain's brief for the private seed - one cleaned file per item
// with kind, year and word count, quotes, signatures, addresses and names
// stripped, later runs handling only new items - plus the guarantees that no
// private text reaches git (8-word leak check, private paths, approved header).
// Fixtures are synthetic text shaped like sent mail, a doc and a LaTeX paper.
import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import { mkdir, mkdtemp, readFile, readdir, rm, symlink, writeFile } from 'node:fs/promises';
import { homedir, tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { assertPrivate, clean, seed } from '../scripts/seed-private.mjs';

// Private fixtures live under the home folder, not tmpdir(), which may sit
// under an Infinitary folder that the real rule forbids.
const priv = (prefix) => mkdtemp(join(homedir(), prefix));
const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const LEAK = join(ROOT, 'scripts', 'check-private-leak.mjs');

const EMAIL = `From: Priya Nair <priya@example.org>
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
`;
const PAPER = `\\documentclass{article}
\\begin{document}
% a private comment about the reviewer
\\author{Ada \\thanks{Byron} Lovelace}
We study flow matching for image generation and show that a simple change to the time schedule improves sample quality \\cite{lipman2023}. Our analysis $x_t = (1-t)x_0 + t x_1$ explains why it helps.
\\section*{Acknowledgments}
We thank Grace Hopper for many helpful comments.
\\bibliography{refs}
\\end{document}
`;
const DOC = 'Hello everyone is how the talk opens.\n\nCheers,\nthen the notes continue with the plan.\n';

async function home(t) {
  const dir = await priv('.eddy-test-private-');
  t.after(() => rm(dir, { recursive: true, force: true }));
  await mkdir(join(dir, 'raw'));
  for (const [f, text] of [['email-2025-a1.txt', EMAIL], ['paper-2024-p1.tex', PAPER], ['doc-2023-d1.txt', DOC]])
    await writeFile(join(dir, 'raw', f), text);
  await writeFile(join(dir, 'names.txt'), 'Cambridge\n');
  return dir;
}

test('cleans one file per item, keeping the author text and dropping quotes, signature, addresses and names', async (t) => {
  const dir = await home(t);
  await seed(dir);
  assert.deepEqual((await readdir(join(dir, 'clean'))).sort(), ['doc-2023-d1.md', 'email-2025-a1.md', 'paper-2024-p1.md']);
  const out = (f) => readFile(join(dir, 'clean', f), 'utf8');
  const mail = await out('email-2025-a1.md');
  assert.match(mail, /^---\nkind: email\nyear: 2025\nwords: \d+\n---/);
  assert.match(mail, /suggested the ablation and the gap closes/);
  for (const gone of ['Alvarez', 'Priya', 'Eddy', 'Oxford', 'Cambridge', '555', 'example', 'group meeting', 'Please send', 'Thanks', 'older text'])
    assert.ok(!mail.includes(gone), `${gone} should be stripped`);
  const paper = await out('paper-2024-p1.md');
  assert.match(paper, /We study flow matching/);
  assert.ok(!/reviewer|lipman|Hopper|Byron|Lovelace|\\|\$/.test(paper));
  assert.match(await out('doc-2023-d1.md'), /Hello everyone is how the talk opens[\s\S]*notes continue/);
});

test('removes a quote that spans lines and a LaTeX author command written with spaces', () => {
  const doc = clean('He said "the first line\nand the second line" and moved on, so we kept going.', 'doc');
  assert.ok(!/first line|second line/.test(doc));
  assert.match(doc, /moved on/);
  const tex = '\\begin{document}\n\\author  [1] {Ada Lovelace}\n\\thanks {Byron}\nWe study flow matching here.\n';
  const paper = clean(tex, 'paper');
  assert.ok(!/Ada|Lovelace|Byron/.test(paper));
  assert.match(paper, /We study flow matching/);
});

test('removes contact details written inside ordinary prose', () => {
  const doc = clean('Write to ada@example.org or call +1 (617) 555-0142 about the plan, see https://example.org/x/y and visit 12 Oxford Street for the notes, then we start.', 'doc');
  for (const gone of ['ada@', 'example', '555', 'https', 'Oxford'])
    assert.ok(!doc.includes(gone), `${gone} should be stripped`);
  assert.match(doc, /about the plan/);
  assert.match(doc, /for the notes, then we start/);
});

test('a name signed on the sign-off line is removed from the body too', async (t) => {
  const dir = await home(t);
  await writeFile(join(dir, 'raw', 'email-2025-d4.txt'), 'I think zorbak made the key point about the sampler here.\n\nThanks, Zorbak\n');
  await seed(dir);
  const mail = await readFile(join(dir, 'clean', 'email-2025-d4.md'), 'utf8');
  assert.match(mail, /made the key point/);
  assert.ok(!/orbak/i.test(mail));
});

test('a names.txt that exists but cannot be read is an error, a missing one is not', async (t) => {
  const dir = await home(t);
  await rm(join(dir, 'names.txt'));
  await seed(dir);
  await rm(join(dir, 'clean'), { recursive: true });
  await mkdir(join(dir, 'names.txt'));
  await assert.rejects(seed(dir), { code: 'EISDIR' });
});

test('drops an Outlook-style quoted block and names under it', async (t) => {
  const dir = await home(t);
  await writeFile(join(dir, 'raw', 'email-2025-c3.txt'), 'Sounds good, I will send the draft tonight with the new plots attached.\n\nFrom: Priya Nair\nSent: Monday\nsecret quoted line\n');
  await seed(dir);
  const mail = await readFile(join(dir, 'clean', 'email-2025-c3.md'), 'utf8');
  assert.match(mail, /send the draft tonight/);
  assert.ok(!/Priya|secret/.test(mail));
});

test('a later run cleans only items added since and leaves earlier output bytes alone', async (t) => {
  const dir = await home(t);
  await seed(dir);
  const old = join(dir, 'clean', 'email-2025-a1.md');
  await writeFile(old, 'edited by hand\n');
  await writeFile(join(dir, 'raw', 'email-2026-b2.txt'), EMAIL.replace('Thursday', 'Monday'));
  assert.deepEqual((await seed(dir)).map((f) => f.split(/[\\/]/).pop()), ['email-2026-b2.md']);
  assert.equal(await readFile(old, 'utf8'), 'edited by hand\n');
});

test('private paths are refused inside git repos and Infinitary folders, links followed', async (t) => {
  const base = await priv('.eddy-test-paths-');
  t.after(() => rm(base, { recursive: true, force: true }));
  const repo = join(base, 'repo');
  await mkdir(join(repo, 'inside'), { recursive: true });
  execFileSync('git', ['init', '-q'], { cwd: repo });
  assert.throws(() => assertPrivate(join(repo, 'inside', 'new', 'file.txt')), /git repo/);
  const dir = await home(t);
  await symlink(join(repo, 'inside'), join(dir, 'clean'), 'junction');
  await assert.rejects(seed(dir), /git repo/);
  assert.deepEqual(await readdir(join(repo, 'inside')), []);
  // A link whose target does not exist yet is judged by that target.
  await mkdir(join(repo, 'inside', 'gone'));
  await rm(join(dir, 'clean'), { recursive: true, force: true });
  await symlink(join(repo, 'inside', 'gone'), join(dir, 'clean'), 'junction');
  await rm(join(repo, 'inside', 'gone'), { recursive: true });
  await assert.rejects(seed(dir), /git repo/);
  assert.deepEqual(await readdir(join(repo, 'inside')), []);
  const bare = join(base, 'bare.git');
  execFileSync('git', ['init', '-q', '--bare', bare]);
  assert.throws(() => assertPrivate(join(bare, 'new', 'file.txt')), /git repo/);
  await mkdir(join(base, 'Infinitary', 'evidence'), { recursive: true });
  assert.throws(() => assertPrivate(join(base, 'Infinitary', 'evidence')), /Infinitary folder/);
});

// Runs the leak check in a fresh repo of synthetic text against a synthetic
// private folder; build(git, put) shapes the repo.
async function leak(t, build) {
  const priv = await home(t);
  await seed(priv);
  const r = await mkdtemp(join(tmpdir(), 'eddy-repo-'));
  t.after(() => rm(r, { recursive: true, force: true }));
  const git = (...a) => execFileSync('git', ['-c', 'user.name=t', '-c', 'user.email=t@t', ...a], { cwd: r, stdio: 'pipe' });
  const put = (name, text) => writeFile(join(r, name), text);
  git('init', '-q', '-b', 'main');
  await build(git, put);
  const run = spawnSync(process.execPath, [LEAK, '--home', priv], { cwd: r, encoding: 'utf8' });
  return { code: run.status, err: run.stderr };
}
const commit = (git, m) => (git('add', '.'), git('commit', '-q', '-m', m));
const EIGHT = 'Gap closes once the sampler uses more steps!';

test('leak check fails on 8 words in a row, committed or only staged, and passes on 7', async (t) => {
  const committed = await leak(t, async (git, put) => (await put('VOICE.md', `Eddy writes: ${EIGHT}`), commit(git, 'x')));
  assert.equal(committed.code, 1);
  assert.match(committed.err, /VOICE\.md/);
  const staged = await leak(t, async (git, put) => {
    await put('VOICE.md', 'clean');
    commit(git, 'x');
    await put('VOICE.md', EIGHT);
    git('add', '.');
  });
  assert.equal(staged.code, 1);
  assert.equal((await leak(t, async (git, put) => (await put('VOICE.md', 'Gap closes once the sampler uses more.'), commit(git, 'x')))).code, 0);
});

test('leak check fails on text added in a merge commit alone and deleted later', async (t) => {
  const run = await leak(t, async (git, put) => {
    await put('a.txt', 'a');
    commit(git, 'a');
    git('checkout', '-q', '-b', 'side');
    await put('b.txt', 'b');
    commit(git, 'b');
    git('checkout', '-q', 'main');
    await put('c.txt', 'c');
    commit(git, 'c');
    git('merge', '-q', '--no-commit', '--no-ff', 'side');
    await put('VOICE.md', EIGHT);
    commit(git, 'merge');
    git('rm', '-q', 'VOICE.md');
    git('commit', '-q', '-m', 'remove');
  });
  assert.equal(run.code, 1);
  assert.match(run.err, /VOICE\.md/);
});

test('leak check fails on private text that appears only in a commit message', async (t) => {
  const r = await leak(t, async (git, put) => {
    await put('README.md', 'public\n');
    git('add', '.');
    git('commit', '-q', '-m', EIGHT);
  });
  assert.equal(r.code, 1);
  assert.match(r.err, /commit \(/);
});

test('leak check exits 2 with no private text unless --skip-if-empty', async (t) => {
  const empty = await priv('.eddy-test-empty-');
  t.after(() => rm(empty, { recursive: true, force: true }));
  const run = (...args) => spawnSync(process.execPath, [LEAK, '--home', empty, ...args], { cwd: ROOT, encoding: 'utf8' });
  assert.equal(run().status, 2);
  assert.equal(run('--skip-if-empty').status, 0);
});

test('leak check reports a staged leak even when a submodule entry is staged before it', async (t) => {
  const r = await leak(t, async (git, put) => {
    await put('README.md', 'public\n');
    commit(git, 'base');
    git('update-index', '--add', '--cacheinfo', '160000,1111111111111111111111111111111111111111,a-sub');
    await put('b.txt', `${EIGHT}\n`);
    git('add', 'b.txt');
  });
  assert.equal(r.code, 1);
  assert.match(r.err, /b\.txt/);
});

// The approved block in VOICE.md (DISTILL.md "Private seed"): between
// <!-- seeded:start --> and <!-- seeded:end -->, one header line with the
// total count and years, then plain trait lines with no quotes.
export function seededProblems(text) {
  const block = /<!-- seeded:start -->\n([\s\S]*?)<!-- seeded:end -->/.exec(text);
  const marks = text.match(/<!-- seeded:(start|end) -->/g) || [];
  const heads = text.match(/^_Seeded from private writing/gm) || [];
  if (!block) return marks.length || heads.length ? ['markers'] : [];
  if (marks.length !== 2 || heads.length > 1) return ['markers'];
  const [header, ...traits] = block[1].split('\n').filter((l) => l.trim());
  const problems = [];
  if (!/^_Seeded from private writing: \d+ items, 20\d\d-20\d\d; approved by Eddy\. Public sample: (none yet|\d+ items, 20\d\d-20\d\d)\._$/.test(header)) problems.push('header');
  // Plain: one sentence of letters and basic punctuation, so no quote, digit,
  // link, address or markup can carry private text into the public repo.
  for (const l of traits) if (l.length > 160 || !/^- (?:[A-Za-z,;.\- ]|(?<=[A-Za-z])'(?=[A-Za-z]))+$/.test(l)) problems.push(`trait: ${l}`);
  return problems;
}

test('VOICE.md carries the approved seeded header and quote-free traits', async () => {
  assert.deepEqual(seededProblems(await readFile(join(ROOT, 'VOICE.md'), 'utf8')), []);
  const header = '_Seeded from private writing: 150 items, 2019-2026; approved by Eddy. Public sample: none yet._';
  const wrap = (body) => `<!-- seeded:start -->\n${body}\n<!-- seeded:end -->`;
  assert.deepEqual(seededProblems(wrap(`${header}\n- Short, direct sentences.`)), []);
  assert.deepEqual(seededProblems(wrap('- Short, direct sentences.')), ['header']);
  assert.deepEqual(seededProblems(`${wrap(`${header}\n- A.`)}\n${wrap(`${header}\n- B.`)}`), ['markers']);
  assert.deepEqual(seededProblems(`${header}\n<!-- seeded:start -->`), ['markers']);
  assert.deepEqual(seededProblems(wrap('')), ['header']);
  assert.equal(seededProblems(wrap(`${header}\n- Opens with "so".`)).length, 1);
  for (const bad of ['Opens with so in 2019.', 'Links to a.edu/x.', 'Uses `code`.', "Says 'so' often.", '**Bold** claim.', `Long ${'word '.repeat(40)}.`])
    assert.equal(seededProblems(wrap(`${header}\n- ${bad}`)).length, 1, bad);
  assert.deepEqual(seededProblems(wrap(`${header}\n- Doesn't hedge; states the result first, then why.`)), []);
  assert.equal(seededProblems(wrap(`${header.replace('none yet', 'x')}`)).length, 1);
});
