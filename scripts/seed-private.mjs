#!/usr/bin/env node
/**
 * Turn raw private writing into cleaned text for seeding VOICE.md. No AI model.
 *
 * Usage:
 *   node scripts/seed-private.mjs [--home <dir>]
 *   node scripts/seed-private.mjs --check-dest <file>   exit 1 unless an import may be written there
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
import { existsSync, realpathSync } from 'node:fs';
import { mkdir, readFile, readdir, rename, writeFile } from 'node:fs/promises';
import { homedir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const NAME = /^(email|doc|paper)-(\d{4})-([A-Za-z0-9_.-]+)\.(txt|tex)$/;
const TITLES = /^(Professor|Prof|Dr|Mr|Ms|Mrs|Mx)$/;
const SIGNOFF = 'Best regards|Best|Regards|Thanks|Thank you|Cheers|Sincerely|Warmly';

export function resolveHome(argv = process.argv.slice(2), env = process.env) {
  const i = argv.indexOf('--home');
  return resolve(i >= 0 ? argv[i + 1] : env.EDDY_PRIVATE || join(homedir(), 'eddy-private'));
}

// Private text may be read or written only where its real path, after links
// are followed, is outside every git working tree and outside Infinitary's own
// folders (temp, evidence, browser downloads), which the app keeps and may
// copy. EDDY_FORBIDDEN replaces the folder pattern so tests can run under one.
export function assertPrivate(path) {
  const real = realpathSync(path);
  for (let dir = real; ; dir = dirname(dir)) {
    if (existsSync(join(dir, '.git'))) throw new Error(`private path is inside a git repo: ${real}`);
    if (dirname(dir) === dir) break;
  }
  if (new RegExp(process.env.EDDY_FORBIDDEN || '[\\\\/]infinitary[\\\\/]', 'i').test(`${real}/`))
    throw new Error(`private path is inside an Infinitary folder: ${real}`);
  return real;
}

// A file about to be written: its nearest existing folder or link is checked.
export function assertDest(path) {
  let existing = resolve(path);
  while (!existsSync(existing)) existing = dirname(existing);
  return assertPrivate(existing);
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

// Names the mail itself reveals: greeting, From/To/Cc display names, the name
// under a sign-off and the sender of a quoted reply. They are then removed
// wherever they appear, including at the start of a sentence.
function mailNames(raw) {
  const found = new Set();
  const add = (s) => (s.match(/\b[A-Z][a-z]+\b/g) || []).forEach((w) => TITLES.test(w) || found.add(w));
  for (const l of raw.split(/\r?\n/)) {
    if (/^(Hi|Hello|Hey|Dear)\b/i.test(l)) add(l.replace(/^\w+/, ''));
    if (/^(From|To|Cc|Bcc):/.test(l)) add(l.replace(/<[^>]*>/g, '').replace(/^\w+:/, ''));
  }
  for (const m of raw.matchAll(new RegExp(`^(?:${SIGNOFF})[,.!]?[ \\t]*\\r?\\n([^\\n]{1,40})`, 'gim'))) add(m[1]);
  for (const m of raw.matchAll(/(?:AM|PM),?\s+([\s\S]{1,80}?)\s+wrote:/g)) add(m[1].replace(/<[^>]*>/g, ''));
  return [...found];
}

// The mail part of an email: its own text, without quoted replies, forwards,
// header lines, greeting and signature.
function mailBody(raw) {
  return raw
    .split(/\r?\n(?:-{2,} ?Original Message ?-{2,}|-{3,} ?Forwarded message ?-{3,}|Begin forwarded message:|On [\s\S]{5,200}?wrote:|From: .+\r?\nSent: )/)[0]
    .split(/\r?\n-- ?\r?\n/)[0]
    .split(new RegExp(`\\r?\\n(?:${SIGNOFF})[,.!]?[ \\t]*(?:[A-Z][a-z]+(?: [A-Z][a-z]+)?)?[ \\t]*(?:\\r?\\n|$)|\\r?\\nSent from my .*`, 'i'))[0]
    .replace(/^(>|From:|To:|Cc:|Bcc:|Subject:|Date:).*$/gm, '')
    .replace(/^(Hi|Hello|Hey|Dear)\b[^\n]*$/gim, '');
}

// What every kind shares: quoted passages, contact details and proper names.
// `names` are removed everywhere (names.txt plus names found in the mail). A
// capitalised word after a lowercase word or comma is treated as a name or
// proper noun and removed; sentence-initial words and all-caps acronyms stay.
function scrub(text, names) {
  let t = text
    .replace(/"[^"\n]{3,}"|“[^”]{3,}”/g, ' ')
    .replace(/[\w.+-]+@[\w-]+(\.[\w-]+)+/g, ' ')
    .replace(/\b(https?:\/\/|www\.)\S+/g, ' ')
    .replace(/\+?\d[\d\s().-]{7,}\d/g, ' ')
    .replace(/\b\d+\s+(?:[A-Z][a-z]+\s+){1,3}(?:St|Street|Ave|Avenue|Rd|Road|Blvd|Dr|Drive|Ln|Lane|Way|Hall|House)\b\.?/g, ' ')
    .replace(/(?<=[a-z,;]\s+)(?!I\b)[A-Z][a-z]+(\s+[A-Z][a-z]+)*/g, ' ');
  for (const n of names) t = t.replace(new RegExp(`\\b${n.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\b`, 'gi'), ' ');
  return t.replace(/[ \t]+/g, ' ').replace(/\n{3,}/g, '\n\n').trim();
}

export function clean(raw, kind, names = []) {
  if (kind === 'email') return scrub(mailBody(raw), [...names, ...mailNames(raw)]);
  return scrub(kind === 'paper' ? stripLatex(raw) : raw, names);
}

export const wordCount = (s) => (s.match(/\S+/g) || []).length;

export async function seed(home) {
  assertDest(home);
  await mkdir(join(home, 'clean'), { recursive: true });
  const rawDir = assertPrivate(join(home, 'raw'));
  const cleanDir = assertPrivate(join(home, 'clean'));
  const names = (await readFile(join(assertPrivate(home), 'names.txt'), 'utf8').catch(() => '')).split(/\r?\n/).filter(Boolean);
  const made = [];
  for (const file of (await readdir(rawDir)).sort()) {
    const m = NAME.exec(file);
    if (!m) continue;
    const out = join(cleanDir, file.replace(/\.(txt|tex)$/, '.md'));
    if (existsSync(out)) continue;
    assertDest(`${out}.part`);
    const text = clean(await readFile(assertPrivate(join(rawDir, file)), 'utf8'), m[1], names);
    // Written beside, then renamed, so an interrupted run never leaves a
    // half-written file that a later run would skip as done.
    await writeFile(`${out}.part`, `---\nkind: ${m[1]}\nyear: ${m[2]}\nwords: ${wordCount(text)}\n---\n\n${text}\n`);
    await rename(`${out}.part`, out);
    made.push(out);
  }
  return made;
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const dest = process.argv.indexOf('--check-dest');
  if (dest >= 0) {
    // Run before each import is written, e.g. before redirecting an answer.
    assertDest(process.argv[dest + 1]);
    process.exit(0);
  }
  const made = await seed(resolveHome());
  console.log(`cleaned ${made.length} new item(s)`);
}
