// Intent: the captain's brief for the private seed - one cleaned file per item
// with kind, year and word count; quotes, signatures, addresses and names
// stripped; a later run handles only items added since - and its leak check,
// which fails when 8 consecutive words of private text sit in a tracked file.
// Fixtures are shaped like real sent mail and a LaTeX paper.
import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import { mkdir, mkdtemp, readFile, readdir, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { privateHome, seed } from '../scripts/seed-private.mjs';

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

test('the private home must be outside git repos and Infinitary folders', async (t) => {
  const repo = await mkdtemp(join(tmpdir(), 'eddy-repo-'));
  t.after(() => rm(repo, { recursive: true, force: true }));
  execFileSync('git', ['init', '-q'], { cwd: repo });
  assert.throws(() => privateHome(['--home', join(repo, 'private')]), /git repo/);
  assert.throws(() => privateHome(['--home', 'C:\\Users\\x\\AppData\\Roaming\\Infinitary\\crewmates\\k\\evidence']), /Infinitary folder/);
  assert.equal(privateHome(['--home', resolve('/data/eddy-private')]), resolve('/data/eddy-private'));
});

// Runs the leak check in a repo whose VOICE.md is committed as `committed`
// and then restaged as `staged` (omit to leave the commit as is).
async function leakRun(t, committed, staged) {
  const priv = await home(t);
  await seed(priv);
  const r = await mkdtemp(join(tmpdir(), 'eddy-repo-'));
  t.after(() => rm(r, { recursive: true, force: true }));
  const git = (...a) => execFileSync('git', ['-c', 'user.name=t', '-c', 'user.email=t@t', ...a], { cwd: r });
  git('init', '-q');
  await writeFile(join(r, 'VOICE.md'), committed);
  git('add', '.');
  git('commit', '-q', '-m', 'x');
  if (staged !== undefined) {
    await writeFile(join(r, 'VOICE.md'), staged);
    git('add', '.');
  }
  const run = spawnSync(process.execPath, [LEAK, '--home', priv], { cwd: r, encoding: 'utf8' });
  return { code: run.status, err: run.stderr };
}

test('leak check fails on 8 consecutive words of private text, whatever the case or punctuation', async (t) => {
  const run = await leakRun(t, 'Eddy writes: Gap closes once the sampler uses more steps!');
  assert.equal(run.code, 1);
  assert.match(run.err, /index:VOICE\.md/);
});

test('leak check passes on 7 words of private text', async (t) => {
  assert.equal((await leakRun(t, 'Gap closes once the sampler uses more.')).code, 0);
});

test('leak check fails on text that is only staged, not yet committed', async (t) => {
  const run = await leakRun(t, 'clean', 'Gap closes once the sampler uses more steps.');
  assert.equal(run.code, 1);
  assert.match(run.err, /index:VOICE\.md/);
});

test('leak check fails on text that history holds but the index no longer does', async (t) => {
  const run = await leakRun(t, 'Gap closes once the sampler uses more steps.', 'clean');
  assert.equal(run.code, 1);
  assert.match(run.err, /history/);
});

test('leak check reports SKIPPED when there is no private text, and fails under --require', async (t) => {
  const empty = await mkdtemp(join(tmpdir(), 'eddy-empty-'));
  t.after(() => rm(empty, { recursive: true, force: true }));
  const run = (...args) => spawnSync(process.execPath, [LEAK, '--home', empty, ...args], { cwd: ROOT, encoding: 'utf8' });
  assert.equal(run().status, 0);
  assert.match(run().stderr, /SKIPPED/);
  assert.equal(run('--require').status, 2);
});

// A seeded trait line must carry its item count and years, the form
// AGENTS.md and DISTILL.md require.
const badSeededLines = (text) =>
  text.split('\n').filter((l) => /seeded/i.test(l) && !(/\b\d+ items?\b/.test(l) && /\b20\d\d\b/.test(l)));

test('every seeded trait in VOICE.md names its item count and years', async () => {
  assert.deepEqual(badSeededLines(await readFile(join(ROOT, 'VOICE.md'), 'utf8')), []);
  assert.equal(badSeededLines('- Short sentences. Seeded from 40 items, 2023-2026.\n- Hedges. Seeded.').length, 1);
});
