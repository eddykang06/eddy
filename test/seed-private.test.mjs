// Intent: the captain's brief for the private seed - one cleaned file per item
// with kind, year and word count; quotes, signatures, addresses and names
// stripped; a later run handles only items added since - and its leak check,
// which fails when 8 consecutive words of private text sit in any file content
// git holds, and VOICE.md's approved seeded header and traits.
// Fixtures are shaped like real sent mail and a LaTeX paper.
import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import { mkdir, mkdtemp, readFile, readdir, rm, symlink, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { assertDest, assertPrivate, seed } from '../scripts/seed-private.mjs';

// This suite's temp folders may sit under an Infinitary folder, which the real
// location rule forbids; the rule itself is tested by overriding this back.
process.env.EDDY_FORBIDDEN = '[\\\\/]eddy-test-forbidden[\\\\/]';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const LEAK = join(ROOT, 'scripts', 'check-private-leak.mjs');

const EMAIL = `Hi Professor Alvarez,

I ran the ablation you suggested and the gap closes once the sampler uses more steps, so I think the first result was a tuning artifact rather than a real effect. I will rerun it on three seeds tonight and send the plot before Friday. Could we move our meeting to Thursday afternoon? I am free after two.

> Please send the plot "before the group meeting" so we can plan.

Thanks,
Eddy Kang
Harvard College, 12 Oxford Street, Cambridge
eddy@example.edu | +1 (617) 555-0142

`;

const PAPER = `\\documentclass{article}
\\usepackage{amsmath}
\\begin{document}
% a private comment about the reviewer
We study flow matching for image generation and show that a simple change to the time schedule improves sample quality without extra cost \\cite{lipman2023}. Our analysis $x_t = (1-t)x_0 + t x_1$ explains why the change helps, and we confirm it on two standard benchmarks with consistent gains across model sizes.
\\section*{Acknowledgments}
We thank Grace Hopper for many helpful comments.
\\bibliography{refs}
\\end{document}
`;

async function home(t) {
  const dir = await mkdtemp(join(tmpdir(), 'eddy-private-'));
  t.after(() => rm(dir, { recursive: true, force: true }));
  await mkdir(join(dir, 'raw'));
  await writeFile(join(dir, 'raw', 'email-2025-a1.txt'), EMAIL);
  await writeFile(join(dir, 'raw', 'paper-2024-p1.tex'), PAPER);
  await writeFile(join(dir, 'raw', 'doc-2023-d1.txt'), 'A short note to self.');
  await writeFile(join(dir, 'names.txt'), 'Cambridge\n');
  return dir;
}

test('cleans one file per item with kind, year and word count, dropping quotes, signature, addresses and names', async (t) => {
  const dir = await home(t);
  await seed(dir);
  assert.deepEqual((await readdir(join(dir, 'clean'))).sort(), ['doc-2023-d1.md', 'email-2025-a1.md', 'paper-2024-p1.md']);
  const mail = await readFile(join(dir, 'clean', 'email-2025-a1.md'), 'utf8');
  assert.match(mail, /^---\nkind: email\nyear: 2025\nwords: \d+\n---/);
  for (const gone of ['Alvarez', 'Eddy Kang', 'Oxford', 'Cambridge', '555', 'example.edu', 'before the group meeting', 'Please send the plot', 'Thanks'])
    assert.ok(!mail.includes(gone), `${gone} should be stripped`);
  assert.match(mail, /tuning artifact rather than a real effect/);
  const paper = await readFile(join(dir, 'clean', 'paper-2024-p1.md'), 'utf8');
  assert.ok(!/reviewer|lipman|\\|\$|Acknowledg|Grace Hopper/.test(paper));
  assert.match(paper, /We study flow matching/);
});

test('keeps a short item and removes a name signed on the sign-off line', async (t) => {
  const dir = await home(t);
  await writeFile(join(dir, 'raw', 'email-2025-c3.txt'), 'Sounds good, I will send it over tomorrow morning.\n\nThanks, Eddy\nsecret trailing line\n');
  await seed(dir);
  const mail = await readFile(join(dir, 'clean', 'email-2025-c3.md'), 'utf8');
  assert.match(mail, /words: 9\n/);
  assert.ok(!/Eddy|secret/.test(mail));
  assert.match(await readFile(join(dir, 'clean', 'doc-2023-d1.md'), 'utf8'), /A short note to self\./);
});

test('a later run cleans only items added since', async (t) => {
  const dir = await home(t);
  await seed(dir);
  await writeFile(join(dir, 'raw', 'email-2026-b2.txt'), EMAIL.replace('Thursday', 'Monday'));
  const made = await seed(dir);
  assert.equal(made.length, 1);
  assert.match(made[0], /email-2026-b2\.md$/);
});

test('removes names that a greeting, header, sign-off or quoted reply reveals, even at the start of a sentence, and drops forwards', async (t) => {
  const dir = await home(t);
  await writeFile(
    join(dir, 'raw', 'email-2025-d4.txt'),
    `From: Priya Nair <priya@example.org>\nHi Professor Alvarez,\n\nAlvarez suggested the ablation, and Priya mentioned the deadline, so I think the gap closes once the sampler uses more steps in the second round.\n\nCheers,\nEddy\n\n---------- Forwarded message ---------\nSecret forwarded line about the budget\n`,
  );
  await writeFile(
    join(dir, 'raw', 'email-2025-e5.txt'),
    `Sounds good, I will look at the draft tonight and send comments before the Friday deadline for the workshop.\n\nOn Tue, Mar 4, 2025 at 9:12 AM Alvarez\n<alvarez@example.edu> wrote:\n> older text from the other side\n`,
  );
  await seed(dir);
  const a = await readFile(join(dir, 'clean', 'email-2025-d4.md'), 'utf8');
  assert.ok(!/Alvarez|Priya|Nair|Eddy|Secret|budget/.test(a), a);
  assert.match(a, /suggested the ablation/);
  const b = await readFile(join(dir, 'clean', 'email-2025-e5.md'), 'utf8');
  assert.ok(!/Alvarez|older text|example\.edu|wrote/.test(b), b);
  assert.match(b, /send comments before the deadline/);
});

test('private paths are refused inside git repos and Infinitary folders, links followed', async (t) => {
  const base = await mkdtemp(join(tmpdir(), 'eddy-paths-'));
  t.after(() => rm(base, { recursive: true, force: true }));
  const repo = join(base, 'repo');
  await mkdir(join(repo, 'inside'), { recursive: true });
  execFileSync('git', ['init', '-q'], { cwd: repo });
  assert.throws(() => assertPrivate(join(repo, 'inside')), /git repo/);

  const link = join(base, 'link');
  await symlink(join(repo, 'inside'), link, 'junction');
  assert.throws(() => assertPrivate(link), /git repo/);

  const dir = await home(t);
  await rm(join(dir, 'clean'), { recursive: true, force: true });
  await symlink(join(repo, 'inside'), join(dir, 'clean'), 'junction');
  await assert.rejects(seed(dir), /git repo/);
  assert.deepEqual(await readdir(join(repo, 'inside')), []);

  // One raw file that is a link into the repo is refused, not only its folder.
  await rm(join(dir, 'clean'), { force: true, recursive: true });
  await mkdir(join(dir, 'clean'));
  await writeFile(join(repo, 'inside', 'x.txt'), 'x');
  // Windows without developer mode refuses file links (EPERM); say so then.
  try {
    await symlink(join(repo, 'inside', 'x.txt'), join(dir, 'raw', 'email-2025-z9.txt'), 'file');
    await assert.rejects(seed(dir), /git repo/);
  } catch (e) {
    if (e.code !== 'EPERM') throw e;
    t.diagnostic('file link check not run: file symlinks are not permitted here');
  }

  // An import destination is checked before it is written.
  assert.throws(() => assertDest(join(repo, 'inside', 'raw', 'new.txt')), /git repo/);
  assert.doesNotThrow(() => assertDest(join(dir, 'raw', 'new.txt')));

  const old = process.env.EDDY_FORBIDDEN;
  delete process.env.EDDY_FORBIDDEN;
  t.after(() => (process.env.EDDY_FORBIDDEN = old));
  const app = join(base, 'Infinitary', 'evidence');
  await mkdir(app, { recursive: true });
  assert.throws(() => assertPrivate(app), /Infinitary folder/);
});

// Runs the leak check in a fresh repo of synthetic text against a synthetic
// private folder. `build` receives git() and put(name, text) for the repo.
async function leakRun(t, build, args = []) {
  const priv = await home(t);
  await seed(priv);
  const r = await mkdtemp(join(tmpdir(), 'eddy-repo-'));
  t.after(() => rm(r, { recursive: true, force: true }));
  const git = (...a) => execFileSync('git', ['-c', 'user.name=t', '-c', 'user.email=t@t', ...a], { cwd: r, stdio: 'pipe' });
  git('init', '-q', '-b', 'main');
  await build(git, (name, text) => writeFile(join(r, name), text));
  const run = spawnSync(process.execPath, [LEAK, '--home', priv, ...args], { cwd: r, encoding: 'utf8' });
  return { code: run.status, err: run.stderr };
}

const commitVoice = (text) => async (git, put) => {
  await put('VOICE.md', text);
  git('add', '.');
  git('commit', '-q', '-m', 'x');
};

test('leak check fails on 8 consecutive words of private text, whatever the case or punctuation', async (t) => {
  const run = await leakRun(t, commitVoice('Eddy writes: Gap closes once the sampler uses more steps!'));
  assert.equal(run.code, 1);
  assert.match(run.err, /VOICE\.md/);
});

test('leak check passes on 7 words of private text', async (t) => {
  assert.equal((await leakRun(t, commitVoice('Gap closes once the sampler uses more.'))).code, 0);
});

test('leak check fails on text that is only staged, not yet committed', async (t) => {
  const run = await leakRun(t, async (git, put) => {
    await commitVoice('clean')(git, put);
    await put('VOICE.md', 'Gap closes once the sampler uses more steps.');
    git('add', '.');
  });
  assert.equal(run.code, 1);
  assert.match(run.err, /VOICE\.md/);
});

test('leak check fails on text added in a merge commit alone and later deleted', async (t) => {
  const run = await leakRun(t, async (git, put) => {
    await put('a.txt', 'a');
    git('add', '.');
    git('commit', '-q', '-m', 'a');
    git('checkout', '-q', '-b', 'side');
    await put('b.txt', 'b');
    git('add', '.');
    git('commit', '-q', '-m', 'b');
    git('checkout', '-q', 'main');
    await put('c.txt', 'c');
    git('add', '.');
    git('commit', '-q', '-m', 'c');
    git('merge', '-q', '--no-commit', '--no-ff', 'side');
    await put('VOICE.md', 'Gap closes once the sampler uses more steps.');
    git('add', '.');
    git('commit', '-q', '-m', 'merge');
    git('rm', '-q', 'VOICE.md');
    git('commit', '-q', '-m', 'remove');
  });
  assert.equal(run.code, 1);
  assert.match(run.err, /VOICE\.md/);
});

test('leak check fails when there is no private text, unless told to skip', async (t) => {
  const empty = await mkdtemp(join(tmpdir(), 'eddy-empty-'));
  t.after(() => rm(empty, { recursive: true, force: true }));
  const run = (...args) => spawnSync(process.execPath, [LEAK, '--home', empty, ...args], { cwd: ROOT, encoding: 'utf8' });
  assert.equal(run().status, 2);
  assert.match(run().stderr, /NOT CHECKED/);
  assert.equal(run('--skip-if-empty').status, 0);
});

// The approved seeded block in VOICE.md (DISTILL.md "Private seed"): one header
// line, then trait lines each tagged with kind, item count and years. Returns
// the problems found; no seeded traits means nothing to check.
export function seededProblems(text) {
  const traits = text.split('\n').filter((l) => l.includes('[seeded'));
  if (!traits.length) return [];
  const problems = [];
  if (!/^_Seeded from private writing: \d+ items, 20\d\d-20\d\d; approved by Eddy\. Public sample: (none yet|\d+ items, 20\d\d-20\d\d)\._$/m.test(text)) problems.push('header');
  for (const l of traits) {
    const m = /^- [^"“”]+ \[seeded: (email|doc|paper) \d+ items?, (20\d\d)(?:-(20\d\d))?(, current)?\]$/.exec(l);
    if (!m) problems.push(`trait: ${l}`);
    else if (m[4] && Number(m[3] || m[2]) < 2025) problems.push(`current before 2025: ${l}`);
  }
  return problems;
}

test('VOICE.md carries the approved seeded header and well-formed traits', async () => {
  assert.deepEqual(seededProblems(await readFile(join(ROOT, 'VOICE.md'), 'utf8')), []);
  const header = '_Seeded from private writing: 150 items, 2019-2026; approved by Eddy. Public sample: 12 items, 2025-2026._';
  const good = '- Short, direct sentences. [seeded: email 60 items, 2022-2026, current]';
  assert.deepEqual(seededProblems(`${header}\n${good}`), []);
  assert.deepEqual(seededProblems(good), ['header']);
  assert.deepEqual(seededProblems(`${header.replace('12 items, 2025-2026', 'none yet')}\n${good}`), []);
  assert.deepEqual(seededProblems(`_Seeded from private writing: 150 items, 2019-2026; approved by Eddy._\n${good}`), ['header']);
  assert.equal(seededProblems(`${header}\n- Opens with "so". [seeded: email 60 items, 2022-2026]`).length, 1);
  assert.equal(seededProblems(`${header}\n- Dense. [seeded: paper 9 items, 2019-2023, current]`).length, 1);
  assert.equal(seededProblems(`${header}\n- Hedges often. [seeded]`).length, 1);
});

test('mail cleanup applies to email only: a doc keeps a salutation-like line and text after a sign-off word', async (t) => {
  const dir = await home(t);
  await writeFile(join(dir, 'raw', 'doc-2024-f6.txt'), 'Hello everyone is how the talk opens, which sets a friendly tone for what follows.\n\nCheers,\nthen the notes continue with the plan for the next experiments and how to evaluate them.\n');
  await seed(dir);
  const doc = await readFile(join(dir, 'clean', 'doc-2024-f6.md'), 'utf8');
  assert.match(doc, /Hello everyone is how the talk opens/);
  assert.match(doc, /notes continue with the plan/);
});

test('--check-dest exits 1 for an import destination inside a git repo and 0 elsewhere', async (t) => {
  const repo = await mkdtemp(join(tmpdir(), 'eddy-repo-'));
  t.after(() => rm(repo, { recursive: true, force: true }));
  execFileSync('git', ['init', '-q'], { cwd: repo });
  const check = (f) => spawnSync(process.execPath, [join(ROOT, 'scripts', 'seed-private.mjs'), '--check-dest', f], { encoding: 'utf8' }).status;
  assert.equal(check(join(repo, 'raw', 'email-2025-a.txt')), 1);
  assert.equal(check(join(await home(t), 'raw', 'email-2025-a.txt')), 0);
});
