#!/usr/bin/env node
/**
 * Rebuild content/MANIFEST.json from the files in content/.
 *
 * Usage:
 *   node scripts/build-manifest.mjs           # write the manifest if it changed
 *   node scripts/build-manifest.mjs --check   # exit 1 if it is out of date
 *   node scripts/build-manifest.mjs --root <repoDir>
 *
 * Every content/*.md except README.md needs front matter with `source`, `id`
 * and `created_at`, and a file name of YYYY-MM-DD_<source>_<slug>.md whose
 * <source> matches the front matter. Node 18+, nothing from npm.
 */
import { createHash } from 'node:crypto';
import { readFile, readdir, writeFile } from 'node:fs/promises';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const NAME = /^(\d{4}-\d{2}-\d{2})_([a-z0-9]+)_([A-Za-z0-9._-]+)\.md$/;

function parseArgs(argv) {
  const out = { check: false, root: resolve(dirname(fileURLToPath(import.meta.url)), '..') };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--check') out.check = true;
    else if (a === '--root') out.root = resolve(argv[++i]);
    else throw new Error(`unknown argument: ${a}`);
  }
  return out;
}

// Reads the flat `key: value` lines of a leading --- block; nested keys such as
// `parents:` lists are skipped because the manifest needs none of them.
function frontMatter(text) {
  const m = /^---\r?\n([\s\S]*?)\r?\n---\r?\n/.exec(text);
  if (!m) return null;
  const fields = {};
  for (const line of m[1].split(/\r?\n/)) {
    const kv = /^([A-Za-z_][A-Za-z0-9_]*):\s*(.*)$/.exec(line);
    if (!kv || kv[2] === '') continue;
    fields[kv[1]] = kv[2].replace(/^"(.*)"$/, '$1').replace(/^'(.*)'$/, '$1');
  }
  return fields;
}

async function buildFiles(contentDir) {
  const names = (await readdir(contentDir)).filter((n) => n.endsWith('.md') && n !== 'README.md').sort();
  const files = [];
  const problems = [];
  for (const name of names) {
    const buf = await readFile(join(contentDir, name));
    const fm = frontMatter(buf.toString('utf8'));
    const nameMatch = NAME.exec(name);
    if (!nameMatch) problems.push(`${name}: name is not YYYY-MM-DD_<source>_<slug>.md`);
    if (!fm) {
      problems.push(`${name}: no front matter`);
      continue;
    }
    for (const key of ['source', 'id', 'created_at']) {
      if (!fm[key]) problems.push(`${name}: front matter has no ${key}`);
    }
    if (nameMatch && fm.source && nameMatch[2] !== fm.source) {
      problems.push(`${name}: file name says source ${nameMatch[2]}, front matter says ${fm.source}`);
    }
    files.push({
      created_at: fm.created_at,
      id: fm.id,
      path: `content/${name}`,
      sha256: createHash('sha256').update(buf).digest('hex'),
      source: fm.source,
    });
  }
  return { files, problems };
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  const contentDir = join(args.root, 'content');
  const manifestPath = join(contentDir, 'MANIFEST.json');

  const { files, problems } = await buildFiles(contentDir);
  if (problems.length) {
    for (const p of problems) console.error(`build-manifest: ${p}`);
    process.exit(1);
  }

  let current = null;
  try {
    current = JSON.parse(await readFile(manifestPath, 'utf8'));
  } catch {
    current = null;
  }
  const unchanged = current && JSON.stringify(current.files) === JSON.stringify(files);

  if (args.check) {
    if (unchanged) {
      console.log(`build-manifest: up to date (${files.length} files)`);
      return;
    }
    console.error('build-manifest: content/MANIFEST.json is out of date; run node scripts/build-manifest.mjs');
    process.exit(1);
  }

  // updated_at moves only when the file list does, so rerunning on an
  // unchanged ledger leaves nothing to commit.
  if (unchanged) {
    console.log(`build-manifest: unchanged (${files.length} files)`);
    return;
  }
  const manifest = { version: 1, updated_at: new Date().toISOString(), files };
  await writeFile(manifestPath, JSON.stringify(manifest, null, 2) + '\n');
  console.log(`build-manifest: wrote ${files.length} files to content/MANIFEST.json`);
}

main().catch((err) => {
  console.error(`build-manifest: ${err.message || err}`);
  process.exit(1);
});
