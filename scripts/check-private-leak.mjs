#!/usr/bin/env node
/**
 * Fail when 8 consecutive words of private text appear in any file content git
 * holds: staged now, or in any commit on any branch (merge commits included).
 *
 *   node scripts/check-private-leak.mjs [--home <dir>] [--skip-if-empty]
 *
 * Compares against raw/ and clean/ under the private home (see
 * seed-private.mjs), lowercased letters and digits only, so case and
 * punctuation do not hide a copy. Run it after `git add`. With no private text
 * it exits 2, since nothing was compared; --skip-if-empty exits 0 instead, for
 * a public-only run. Node 18+, nothing from npm.
 */
import { execFileSync } from 'node:child_process';
import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { assertPrivate, resolveHome } from './seed-private.mjs';

const WINDOW = 8;

function grams(text) {
  const w = text.toLowerCase().match(/[\p{L}\p{N}]+/gu) || [];
  const out = new Set();
  for (let i = 0; i + WINDOW <= w.length; i++) out.add(w.slice(i, i + WINDOW).join(' '));
  return out;
}

export function privateGrams(home) {
  const priv = new Set();
  for (const dir of ['raw', 'clean']) {
    const d = join(home, dir);
    if (!existsSync(d)) continue;
    for (const f of readdirSync(assertPrivate(d))) for (const g of grams(readFileSync(assertPrivate(join(d, f)), 'utf8'))) priv.add(g);
  }
  return priv;
}

// Each commit's whole tree, not its diff, so a merge-only addition shows.
export function findLeaks(priv, repo) {
  const git = (...a) => execFileSync('git', a, { cwd: repo, encoding: 'utf8', maxBuffer: 1 << 30 });
  const blobs = new Map();
  const lines = [...git('ls-files', '-s').split('\n'), ...git('rev-list', '--all').split('\n').filter(Boolean).flatMap((c) => git('ls-tree', '-r', c).split('\n'))];
  for (const l of lines) {
    const m = /^\d+ (?:blob )?([0-9a-f]{40})(?: \d)?\t(.+)$/.exec(l);
    if (m) blobs.set(m[1], m[2]);
  }
  return [...blobs].filter(([sha]) => [...grams(git('cat-file', 'blob', sha))].some((g) => priv.has(g))).map(([sha, path]) => `${path} (${sha.slice(0, 8)})`);
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const argv = process.argv.slice(2);
  const priv = privateGrams(resolveHome(argv));
  if (!priv.size) {
    console.error('NOT CHECKED: no private text found, so nothing was compared');
    process.exit(argv.includes('--skip-if-empty') ? 0 : 2);
  }
  const hits = findLeaks(priv, process.cwd());
  if (hits.length) {
    console.error(`private text (${WINDOW}+ words in a row) found in: ${hits.join(', ')}`);
    process.exit(1);
  }
  console.log('no private text found in any file content git holds');
}
