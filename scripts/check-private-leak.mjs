#!/usr/bin/env node
/**
 * Fail when WINDOW consecutive words of private text appear in any file
 * content git holds: staged, committed on any branch (merge-only history
 * included), or left unreachable.
 *
 * Usage:
 *   node scripts/check-private-leak.mjs [--home <dir>] [--skip-if-empty]
 *
 * Reads raw/ and clean/ under the private home (see seed-private.mjs). Words
 * are lowercased letters and digits, so case and punctuation do not hide a
 * copy. It reads every blob in the object database, so run it after `git add`:
 * staged bytes become blobs then. Without private text it exits 2, because a
 * check that compared nothing is not a pass; --skip-if-empty makes that exit 0
 * for a machine that holds no private folder.
 * Node 18+, nothing from npm.
 */
import { execFileSync } from 'node:child_process';
import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { assertPrivate, resolveHome } from './seed-private.mjs';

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
  if (!existsSync(home)) return priv;
  assertPrivate(home);
  for (const dir of ['raw', 'clean']) {
    const d = join(home, dir);
    if (!existsSync(d)) continue;
    assertPrivate(d);
    for (const f of readdirSync(d)) for (const g of grams(readFileSync(assertPrivate(join(d, f)), 'utf8'))) priv.add(g);
  }
  return priv;
}

// Every blob in the object database, with a path where one is known.
export function findLeaks(priv, repo) {
  const git = (args, input) => execFileSync('git', args, { cwd: repo, input, maxBuffer: 1 << 30 });
  const paths = new Map();
  const note = (sha, path) => path && !paths.has(sha) && paths.set(sha, path);
  for (const l of git(['rev-list', '--all', '--objects']).toString().split('\n')) note(l.slice(0, 40), l.slice(41));
  for (const l of git(['ls-files', '-s']).toString().split('\n')) note(l.split(/\s+/)[1], l.split('\t')[1]);
  const blobs = git(['cat-file', '--batch-all-objects', '--batch-check=%(objecttype) %(objectname)'])
    .toString().split('\n').filter((l) => l.startsWith('blob ')).map((l) => l.slice(5));
  if (!blobs.length) return [];
  const out = git(['cat-file', '--batch'], `${blobs.join('\n')}\n`);
  const hits = [];
  for (let pos = 0; pos < out.length; ) {
    const eol = out.indexOf(10, pos);
    const [sha, , size] = out.toString('utf8', pos, eol).split(' ');
    const body = out.toString('utf8', eol + 1, eol + 1 + Number(size));
    if ([...grams(body)].some((g) => priv.has(g))) hits.push(`${paths.get(sha) || 'unreachable blob'} (${sha.slice(0, 8)})`);
    pos = eol + 1 + Number(size) + 1;
  }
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
