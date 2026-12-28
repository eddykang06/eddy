#!/usr/bin/env node
/**
 * Fail when WINDOW consecutive words of private text appear in the git index
 * (what the next commit would hold) or anywhere in the history of any branch.
 *
 * Usage:
 *   node scripts/check-private-leak.mjs [--home <dir>] [--require]
 *
 * Reads raw/ and clean/ under the private home (see seed-private.mjs). Words
 * are lowercased letters and digits, so case and punctuation do not hide a
 * copy. With no private text the scan is reported as SKIPPED and exits 0, or
 * exits 2 under --require, so a skip is never mistaken for a pass.
 * Node 18+, nothing from npm.
 */
import { execFileSync } from 'node:child_process';
import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { resolveHome } from './seed-private.mjs';

const WINDOW = 8;
const words = (s) => s.toLowerCase().match(/[\p{L}\p{N}]+/gu) || [];

function grams(text) {
  const w = words(text);
  const out = new Set();
  for (let i = 0; i + WINDOW <= w.length; i++) out.add(w.slice(i, i + WINDOW).join(' '));
  return out;
}

export function privateGrams(home) {
  const priv = new Set();
  for (const dir of ['raw', 'clean']) {
    const d = join(home, dir);
    if (!existsSync(d)) continue;
    for (const f of readdirSync(d)) for (const g of grams(readFileSync(join(d, f), 'utf8'))) priv.add(g);
  }
  return priv;
}

export function findLeaks(priv, repo) {
  const git = (...args) => execFileSync('git', args, { cwd: repo, encoding: 'utf8', maxBuffer: 1 << 30 });
  const staged = git('ls-files', '-z').split('\0').filter(Boolean).map((f) => [`index:${f}`, git('show', `:${f}`)]);
  const history = [['history', git('log', '--all', '-p', '--no-color')]];
  return [...staged, ...history].filter(([, text]) => [...grams(text)].some((g) => priv.has(g))).map(([name]) => name);
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const argv = process.argv.slice(2);
  const priv = privateGrams(resolveHome(argv));
  if (!priv.size) {
    console.error('SKIPPED: no private text found, so nothing was compared');
    process.exit(argv.includes('--require') ? 2 : 0);
  }
  const hits = findLeaks(priv, process.cwd());
  if (hits.length) {
    console.error(`private text (${WINDOW}+ words in a row) found in: ${hits.join(', ')}`);
    process.exit(1);
  }
  console.log('no private text found in the index or history');
}
