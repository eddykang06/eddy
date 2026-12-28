#!/usr/bin/env node
/**
 * Fail when WINDOW consecutive words of private text appear in a tracked file.
 *
 * Usage:
 *   node scripts/check-private-leak.mjs [--home <dir>] [--history]
 *
 * Reads raw/ and clean/ under the private home (see seed-private.mjs) and
 * compares them with every file git tracks, or with all history of every
 * branch under --history. Words are lowercased letters and digits, so case and
 * punctuation do not hide a copy. No private home means nothing to check.
 * Node 18+, nothing from npm.
 */
import { execFileSync } from 'node:child_process';
import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { privateHome } from './seed-private.mjs';

const WINDOW = 8;
const words = (s) => s.toLowerCase().match(/[\p{L}\p{N}]+/gu) || [];

function grams(text) {
  const w = words(text);
  const out = new Set();
  for (let i = 0; i + WINDOW <= w.length; i++) out.add(w.slice(i, i + WINDOW).join(' '));
  return out;
}

export function findLeaks(home, repo, history = false) {
  const priv = new Set();
  for (const dir of ['raw', 'clean']) {
    const d = join(home, dir);
    if (!existsSync(d)) continue;
    for (const f of readdirSync(d)) for (const g of grams(readFileSync(join(d, f), 'utf8'))) priv.add(g);
  }
  const git = (...args) => execFileSync('git', args, { cwd: repo, encoding: 'utf8', maxBuffer: 1 << 30 });
  const sources = history
    ? [['history', git('log', '--all', '-p', '--no-color')]]
    : git('ls-files', '-z').split('\0').filter(Boolean).map((f) => [f, readFileSync(join(repo, f), 'utf8')]);
  return sources.filter(([, text]) => [...grams(text)].some((g) => priv.has(g))).map(([name]) => name);
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const argv = process.argv.slice(2);
  const hits = findLeaks(privateHome(argv), process.cwd(), argv.includes('--history'));
  if (hits.length) {
    console.error(`private text (${WINDOW}+ words in a row) found in: ${hits.join(', ')}`);
    process.exit(1);
  }
  console.log('no private text found in tracked files');
}
