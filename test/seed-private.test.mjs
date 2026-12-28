// Intent: the captain's brief for the private seed - one cleaned file per item
// with kind, year and word count; quotes, signatures, addresses and names
// stripped; a later run handles only items added since - and its leak check,
// which fails when 8 consecutive words of private text sit in a tracked file.
// Fixtures are shaped like real sent mail and a LaTeX paper.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdir, mkdtemp, readFile, readdir, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { seed } from '../scripts/seed-private.mjs';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const LEAK = join(ROOT, 'scripts', 'check-private-leak.mjs');

const EMAIL = `Hi Professor Alvarez,

I ran the ablation you suggested and the gap closes once the sampler uses more steps, so I think the first result was a tuning artifact rather than a real effect. I will rerun it on three seeds tonight and send the plot before Friday. Could we move our meeting to Thursday afternoon? I am free after two.

Thanks,
Eddy Kang
Harvard College, 12 Oxford Street, Cambridge
eddy@example.edu | +1 (617) 555-0142

On Tue, Mar 4, 2025 at 9:12 AM Alvarez wrote:
> Please send the plot "before the group meeting" so we can plan.
`;

const PAPER = `\\documentclass{article}
\\usepackage{amsmath}
\\begin{document}
% a private comment about the reviewer
We study flow matching for image generation and show that a simple change to the time schedule improves sample quality without extra cost \\cite{lipman2023}. Our analysis $x_t = (1-t)x_0 + t x_1$ explains why the change helps, and we confirm it on two standard benchmarks with consistent gains across model sizes.
\\bibliography{refs}
\\end{document}
`;

async function home(t) {
  const dir = await mkdtemp(join(tmpdir(), 'eddy-private-'));
  t.after(() => rm(dir, { recursive: true, force: true }));
  await mkdir(join(dir, 'raw'));
  await writeFile(join(dir, 'raw', 'email-2025-a1.txt'), EMAIL);
  await writeFile(join(dir, 'raw', 'paper-2024-p1.tex'), PAPER);
  await writeFile(join(dir, 'raw', 'doc-2023-d1.txt'), 'too short to keep');
  return dir;
}

test('cleans one file per item with kind, year and word count, dropping quotes, signature, addresses and names', async (t) => {
  const dir = await home(t);
  await seed(dir);
  assert.deepEqual((await readdir(join(dir, 'clean'))).sort(), ['email-2025-a1.md', 'paper-2024-p1.md']);
  const mail = await readFile(join(dir, 'clean', 'email-2025-a1.md'), 'utf8');
  assert.match(mail, /^---\nkind: email\nyear: 2025\nwords: \d+\n---/);
  for (const gone of ['Alvarez', 'Eddy Kang', 'Oxford', '555', 'example.edu', 'before the group meeting', 'Thanks'])
    assert.ok(!mail.includes(gone), `${gone} should be stripped`);
  assert.match(mail, /tuning artifact rather than a real effect/);
  const paper = await readFile(join(dir, 'clean', 'paper-2024-p1.md'), 'utf8');
  assert.ok(!/reviewer|lipman|\\|\$/.test(paper));
  assert.match(paper, /We study flow matching/);
});

test('a later run cleans only items added since', async (t) => {
  const dir = await home(t);
  await seed(dir);
  await writeFile(join(dir, 'raw', 'email-2026-b2.txt'), EMAIL.replace('Thursday', 'Monday'));
  const made = await seed(dir);
  assert.equal(made.length, 1);
  assert.match(made[0], /email-2026-b2\.md$/);
});

async function leakExit(t, trackedText) {
  const priv = await home(t);
  await seed(priv);
  const r = await mkdtemp(join(tmpdir(), 'eddy-repo-'));
  t.after(() => rm(r, { recursive: true, force: true }));
  const git = (...a) => execFileSync('git', ['-c', 'user.name=t', '-c', 'user.email=t@t', ...a], { cwd: r });
  git('init', '-q');
  await writeFile(join(r, 'VOICE.md'), trackedText);
  git('add', '.');
  git('commit', '-q', '-m', 'x');
  try {
    execFileSync(process.execPath, [LEAK, '--home', priv], { cwd: r, stdio: 'pipe' });
    return 0;
  } catch (e) {
    return e.status;
  }
}

test('leak check fails on 8 consecutive words of private text, whatever the case or punctuation', async (t) => {
  assert.equal(await leakExit(t, 'Eddy writes: The gap closes once the sampler uses more steps!'), 1);
});

test('leak check passes on 7 words of private text', async (t) => {
  assert.equal(await leakExit(t, 'Gap closes once the sampler uses more.'), 0);
});
