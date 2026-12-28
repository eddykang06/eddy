#!/usr/bin/env node
/**
 * Incremental pull of the eddykang06/eddy living docs and content ledger into a
 * local cache, so the /eddy skill reads files instead of guessing them.
 *
 * Usage:
 *   node scripts/pull-eddy.mjs [--dir <cacheDir>] [--help]
 *
 * Cache:  --dir, else $EDDY_PULL_DIR, else ~/.cache/eddy
 * Remote: raw.githubusercontent.com, falling back to cdn.jsdelivr.net.
 *         $EDDY_PULL_BASE replaces both with one base URL (a fork, or a local
 *         server while testing an unpublished copy).
 *
 * Needs Node 18+ (global fetch) and nothing from npm. No LLM. Exits 1 on any
 * failed fetch or hash mismatch, leaving the cache as it was for that file.
 */
import { createHash } from 'node:crypto';
import { mkdir, readFile, readdir, unlink, writeFile } from 'node:fs/promises';
import { homedir } from 'node:os';
import { join, resolve } from 'node:path';

const OWNER = 'eddykang06';
const REPO = 'eddy';
const BRANCH = 'main';
const ROOT_DOCS = ['ENTRY.md', 'RESEARCH.md', 'TOOLS.md', 'OPINIONS.md', 'VOICE.md'];
const FETCH_TIMEOUT_MS = 30_000;
// Manifest paths become local file paths, so only plain files directly under
// content/ are accepted; anything else could write outside the cache.
const CONTENT_PATH = /^content\/[A-Za-z0-9][A-Za-z0-9._-]*\.md$/;

const USAGE = `Usage: node scripts/pull-eddy.mjs [--dir <cacheDir>] [--help]

Syncs ${ROOT_DOCS.join(', ')} and content/*.md (via content/MANIFEST.json)
from ${OWNER}/${REPO}@${BRANCH} into a local cache.

Options:
  --dir <path>   Cache directory (default: $EDDY_PULL_DIR or ~/.cache/eddy)
  --help         Show this help

Env:
  EDDY_PULL_DIR   Default cache directory
  EDDY_PULL_BASE  Single remote base URL, replacing GitHub and jsDelivr
`;

function parseArgs(argv) {
  const out = { dir: process.env.EDDY_PULL_DIR || null, help: false };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--help' || a === '-h') out.help = true;
    else if (a === '--dir') out.dir = argv[++i];
    else if (a.startsWith('--dir=')) out.dir = a.slice('--dir='.length);
    else throw new Error(`unknown argument: ${a}`);
  }
  if (out.dir === undefined) throw new Error('--dir needs a path');
  return out;
}

function remoteBases() {
  const override = process.env.EDDY_PULL_BASE;
  if (override) return [override.replace(/\/+$/, '')];
  return [
    `https://raw.githubusercontent.com/${OWNER}/${REPO}/${BRANCH}`,
    `https://cdn.jsdelivr.net/gh/${OWNER}/${REPO}@${BRANCH}`,
  ];
}

const sha256 = (buf) => createHash('sha256').update(buf).digest('hex');

async function fetchBytes(relPath) {
  let lastErr;
  for (const base of remoteBases()) {
    const url = `${base}/${relPath}`;
    try {
      const res = await fetch(url, { redirect: 'follow', signal: AbortSignal.timeout(FETCH_TIMEOUT_MS) });
      if (!res.ok) {
        lastErr = new Error(`HTTP ${res.status} for ${url}`);
        continue;
      }
      return Buffer.from(await res.arrayBuffer());
    } catch (err) {
      lastErr = new Error(`${url}: ${err.cause?.code || err.message}`);
    }
  }
  throw lastErr;
}

async function hashOf(path) {
  try {
    return sha256(await readFile(path));
  } catch {
    return null;
  }
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  if (args.help) {
    process.stdout.write(USAGE);
    return;
  }
  const cacheDir = resolve(args.dir || join(homedir(), '.cache', 'eddy'));
  await mkdir(join(cacheDir, 'content'), { recursive: true });

  const manifestBuf = await fetchBytes('content/MANIFEST.json');
  const manifest = JSON.parse(manifestBuf.toString('utf8'));
  const entries = manifest.files || [];
  for (const e of entries) {
    if (!CONTENT_PATH.test(e.path || '')) throw new Error(`manifest path refused: ${JSON.stringify(e.path)}`);
    if (!/^[0-9a-f]{64}$/.test(e.sha256 || '')) throw new Error(`manifest entry ${e.path} has no sha256`);
  }

  const counts = { new: 0, updated: 0, removed: 0 };

  for (const e of entries) {
    const dest = join(cacheDir, e.path);
    const localHash = await hashOf(dest);
    if (localHash === e.sha256) continue;
    const buf = await fetchBytes(e.path);
    const got = sha256(buf);
    if (got !== e.sha256) {
      throw new Error(`hash mismatch for ${e.path}: got ${got}, manifest says ${e.sha256} (the remote may be mid-update; retry shortly)`);
    }
    await writeFile(dest, buf);
    counts[localHash === null ? 'new' : 'updated'] += 1;
  }

  const wanted = new Set(entries.map((e) => e.path));
  for (const name of await readdir(join(cacheDir, 'content'))) {
    if (!name.endsWith('.md') || name === 'README.md') continue;
    if (wanted.has(`content/${name}`)) continue;
    await unlink(join(cacheDir, 'content', name));
    counts.removed += 1;
  }

  await writeFile(join(cacheDir, 'content', 'MANIFEST.json'), manifestBuf);

  // Root docs are not in the manifest: they are fetched every run and written
  // only when their bytes changed.
  for (const doc of ROOT_DOCS) {
    const buf = await fetchBytes(doc);
    const dest = join(cacheDir, doc);
    const localHash = await hashOf(dest);
    if (localHash === sha256(buf)) continue;
    await writeFile(dest, buf);
    counts[localHash === null ? 'new' : 'updated'] += 1;
  }

  console.log(`pulled: ${counts.new} new / ${counts.updated} updated / ${counts.removed} removed -> ${cacheDir}`);
}

main().catch((err) => {
  console.error(`pull-eddy: ${err.message || err}`);
  process.exit(1);
});
