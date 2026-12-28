#!/usr/bin/env node
/**
 * Turn raw private writing into cleaned text for seeding VOICE.md. No AI model.
 *
 * Usage:
 *   node scripts/seed-private.mjs [--home <dir>]
 *
 * <home> (default $EDDY_PRIVATE or ~/eddy-private, never inside a repo) holds
 *   raw/<kind>-<year>-<id>.txt     kind is email, doc or paper (.tex for papers)
 *   clean/<kind>-<year>-<id>.md    written here: kind, year, word count, cleaned text
 *
 * An item that already has a clean file is skipped, so a later run handles only
 * items added since. Optional names.txt (one name per line) lists people and
 * places to remove on top of the automatic rules.
 * Node 18+, nothing from npm.
 */
import { existsSync } from 'node:fs';
import { mkdir, readFile, readdir, rename, writeFile } from 'node:fs/promises';
import { homedir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const NAME = /^(email|doc|paper)-(\d{4})-([A-Za-z0-9_.-]+)\.(txt|tex)$/;

// The private home must sit outside every git working tree and outside
// Infinitary's own folders (temp, evidence, browser downloads), which the app
// keeps and may copy.
export function resolveHome(argv = process.argv.slice(2), env = process.env) {
  const i = argv.indexOf('--home');
  return resolve(i >= 0 ? argv[i + 1] : env.EDDY_PRIVATE || join(homedir(), 'eddy-private'));
}

// Where cleaned text is written, so only the writer enforces the location.
export function privateHome(argv, env) {
  const home = resolveHome(argv, env);
  for (let dir = home; ; dir = dirname(dir)) {
    if (existsSync(join(dir, '.git'))) throw new Error(`private home is inside a git repo: ${home}`);
    if (dirname(dir) === dir) break;
  }
  if (/[\\/]infinitary[\\/]/i.test(`${home}/`)) throw new Error(`private home is inside an Infinitary folder: ${home}`);
  return home;
}

function stripLatex(text) {
  const body = text.split('\\begin{document}').pop().split(/\\bibliography|\\end\{document\}/)[0];
  return body
    .split(/\\(?:sub)?section\*?\{Acknowledg/i)[0]
    .replace(/(^|[^\\])%.*$/gm, '$1')
    .replace(/\\begin\{(equation|align|eqnarray|figure|table|tabular|algorithm)\*?\}[\s\S]*?\\end\{\1\*?\}/g, ' ')
    .replace(/\$\$[\s\S]*?\$\$|\$[^$]*\$/g, ' ')
    .replace(/\\(cite\w*|ref|eqref|label|url)\{[^}]*\}/g, ' ')
    .replace(/\\[A-Za-z]+\*?(\[[^\]]*\])?/g, ' ')
    .replace(/[{}~]/g, ' ');
}

// Quoted replies and forwards, signatures, contact details, and proper names.
// `names` are extra names to remove (the private home's names.txt).
// A capitalised word after a lowercase word or comma is treated as a name or
// proper noun and removed; sentence-initial words and all-caps acronyms stay.
export function clean(raw, kind, names = []) {
  let t = kind === 'paper' ? stripLatex(raw) : raw;
  t = t
    .split(/\r?\n(?:-{2,} ?Original Message ?-{2,}|On .{5,200}wrote:|From: .+\r?\nSent: )/)[0]
    .split(/\r?\n-- ?\r?\n/)[0]
    .split(/\r?\n(?:Best|Best regards|Regards|Thanks|Thank you|Cheers|Sincerely|Warmly)[,.!]?[ \t]*(?:[A-Z][a-z]+(?: [A-Z][a-z]+)?)?[ \t]*(?:\r?\n|$)|\r?\nSent from my .*/i)[0];
  t = t
    .replace(/^(>|From:|To:|Cc:|Bcc:|Subject:|Date:).*$/gm, '')
    .replace(/^(Hi|Hello|Hey|Dear)\b[^\n]*$/gim, '')
    .replace(/"[^"\n]{3,}"|“[^”]{3,}”/g, ' ')
    .replace(/[\w.+-]+@[\w-]+(\.[\w-]+)+/g, ' ')
    .replace(/\b(https?:\/\/|www\.)\S+/g, ' ')
    .replace(/\+?\d[\d\s().-]{7,}\d/g, ' ')
    .replace(/\b\d+\s+(?:[A-Z][a-z]+\s+){1,3}(?:St|Street|Ave|Avenue|Rd|Road|Blvd|Dr|Drive|Ln|Lane|Way|Hall|House)\b\.?/g, ' ')
    .replace(/(?<=[a-z,;]\s+)(?!I\b)[A-Z][a-z]+(\s+[A-Z][a-z]+)*/g, ' ');
  for (const n of names) t = t.replace(new RegExp(`\\b${n.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\b`, 'gi'), ' ');
  return t.replace(/[ \t]+/g, ' ').replace(/\n{3,}/g, '\n\n').trim();
}

export const wordCount = (s) => (s.match(/\S+/g) || []).length;

export async function seed(home) {
  const rawDir = join(home, 'raw');
  const cleanDir = join(home, 'clean');
  await mkdir(cleanDir, { recursive: true });
  const names = (await readFile(join(home, 'names.txt'), 'utf8').catch(() => '')).split(/\r?\n/).filter(Boolean);
  const made = [];
  for (const file of (await readdir(rawDir)).sort()) {
    const m = NAME.exec(file);
    if (!m) continue;
    const out = join(cleanDir, file.replace(/\.(txt|tex)$/, '.md'));
    if (existsSync(out)) continue;
    const text = clean(await readFile(join(rawDir, file), 'utf8'), m[1], names);
    // Written beside, then renamed, so an interrupted run never leaves a
    // half-written file that a later run would skip as done.
    await writeFile(`${out}.part`, `---\nkind: ${m[1]}\nyear: ${m[2]}\nwords: ${wordCount(text)}\n---\n\n${text}\n`);
    await rename(`${out}.part`, out);
    made.push(out);
  }
  return made;
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const made = await seed(privateHome());
  console.log(`cleaned ${made.length} new item(s)`);
}
