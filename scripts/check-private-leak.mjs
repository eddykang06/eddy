#!/usr/bin/env node
/**
 * Fail when 8 consecutive words of private text appear in any file content,
 * commit message or tag message git holds: staged now, or in any commit on any
 * branch (merge commits included).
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

// One traversal of every object reachable from any ref (merge commits and
// deleted files included) plus the staged blobs, read through one cat-file.
export function findLeaks(priv, repo) {
  const git = (args, input) => execFileSync('git', args, { cwd: repo, input, maxBuffer: 1 << 30 });
  const paths = new Map();
  for (const l of git(['rev-list', '--all', '--objects']).toString().split('\n')) {
    const [sha, ...p] = l.split(' ');
    if (sha) paths.set(sha, p.join(' '));
  }
  for (const l of git(['ls-files', '-s']).toString().split('\n')) {
    const m = /^(\d+) ([0-9a-f]{40}) \d\t(.+)$/.exec(l);
    if (m && m[1] !== '160000') paths.set(m[2], m[3]);
  }
  const out = git(['cat-file', '--batch'], [...paths.keys()].join('\n') + '\n');
  const hits = [];
  let read = 0;
  for (let at = 0; at < out.length; ) {
    const nl = out.indexOf('\n', at);
    const [sha, type, size] = out.toString('latin1', at, nl).split(' ');
    // A missing or malformed entry would otherwise skip content silently and
    // report a clean result for text that was never read.
    if (!/^\d+$/.test(size ?? '')) throw new Error(`git could not read object ${sha}: ${type}`);
    read++;
    const end = nl + 1 + Number(size);
    if (type !== 'tree' && [...grams(out.toString('utf8', nl + 1, end))].some((g) => priv.has(g))) hits.push(`${paths.get(sha) || type} (${sha.slice(0, 8)})`);
    at = end + 1;
  }
  if (read !== paths.size) throw new Error(`read ${read} of ${paths.size} git objects`);
  return hits;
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
