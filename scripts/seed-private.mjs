#!/usr/bin/env node
/**
 * Turn raw private writing into cleaned text for seeding VOICE.md. No AI model.
 *
 *   node scripts/seed-private.mjs [--home <dir>]
 *
 * <home> (default $EDDY_PRIVATE or ~/eddy-private) holds
 *   raw/<kind>-<year>-<id>.txt     kind is email, doc or paper (.tex for papers)
 *   clean/<kind>-<year>-<id>.md    kind, year, word count, cleaned text
 *   names.txt                      optional, one name to remove per line
 *
 * An item that already has a clean file is skipped, so a later run handles
 * only items added since; delete clean/ to redo everything.
 * Node 18+, nothing from npm.
 */
import { existsSync, readlinkSync, realpathSync } from 'node:fs';
import { mkdir, readFile, readdir, writeFile } from 'node:fs/promises';
import { homedir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const NAME = /^(email|doc|paper)-(\d{4})-([A-Za-z0-9_.-]+)\.(txt|tex)$/;
const SIGNOFF = 'Best regards|Best|Regards|Thanks|Thank you|Cheers|Sincerely|Warmly';

export const resolveHome = (argv = process.argv.slice(2), env = process.env) => {
  const i = argv.indexOf('--home');
  return resolve(i >= 0 ? argv[i + 1] : env.EDDY_PRIVATE || join(homedir(), 'eddy-private'));
};

// Every private read and write goes through this: the real path, links
// followed, must be outside git working trees, bare repositories and Infinitary's own folders
// (temp, evidence, downloads), which the app keeps. A path not yet created is
// judged by its nearest existing folder, and a dangling link by its target. A
// link chain that does not resolve within 40 hops is refused.
export function assertPrivate(path) {
  let near = resolve(path);
  for (let hops = 0; !existsSync(near); hops++) {
    if (hops > 40) throw new Error(`private path has a link loop: ${path}`);
    try {
      near = resolve(dirname(near), readlinkSync(near));
    } catch {
      near = dirname(near);
    }
  }
  const real = realpathSync(near);
  for (let d = real; ; d = dirname(d)) {
    const bare = ['HEAD', 'objects', 'refs'].every((n) => existsSync(join(d, n)));
    if (existsSync(join(d, '.git')) || bare) throw new Error(`private path is inside a git repo: ${real}`);
    if (dirname(d) === d) break;
  }
  if (/[\\/]infinitary[\\/]/i.test(`${real}/`))
    throw new Error(`private path is inside an Infinitary folder: ${real}`);
  return path;
}

// Removes the braced argument of author-like commands, nested braces included,
// e.g. \author{Ada \thanks{...}}, which a plain [^}]* match would cut short.
const AUTHOR = /\\(?:author|affil|affiliation|thanks|email|institute|address)\*?\s*(?:\[[^\]]*\]\s*)?\{/;
function dropAuthors(t) {
  for (let m = AUTHOR.exec(t); m; m = AUTHOR.exec(t)) {
    let depth = 1, j = m.index + m[0].length;
    for (; j < t.length && depth; j++) depth += t[j] === '{' ? 1 : t[j] === '}' ? -1 : 0;
    t = `${t.slice(0, m.index)} ${t.slice(j)}`;
  }
  return t;
}

const stripLatex = (t) =>
  dropAuthors(t.split('\\begin{document}').pop().split(/\\bibliography|\\end\{document\}|\\(?:sub)?section\*?\{Acknowledg/i)[0].replace(/(^|[^\\])%.*$/gm, '$1'))
    .replace(/\\begin\{(equation|align|figure|table|tabular|algorithm)\*?\}[\s\S]*?\\end\{\1\*?\}/g, ' ')
    .replace(/\$\$[\s\S]*?\$\$|\$[^$]*\$/g, ' ')
    .replace(/\\(cite\w*|ref|eqref|label|url)\{[^}]*\}/g, ' ')
    .replace(/\\[A-Za-z]+\*?(\[[^\]]*\])?/g, ' ')
    .replace(/[{}~]/g, ' ');

// Mail only: its own text, without quoted replies, forwards, headers,
// greeting and signature, and the names those reveal (removed everywhere).
function mail(raw) {
  const names = new Set();
  const add = (s) => (s.match(/\b[A-Z][a-z]+\b/g) || []).forEach((w) => /^(Professor|Prof|Dr|Mr|Ms|Mrs|Mx)$/.test(w) || names.add(w));
  for (const l of raw.split(/\r?\n/)) {
    if (/^(Hi|Hello|Hey|Dear)\b/i.test(l)) add(l.replace(/^\w+/, ''));
    if (/^(From|To|Cc|Bcc):/.test(l)) add(l.replace(/<[^>]*>/g, '').replace(/^\w+:/, ''));
  }
  for (const m of raw.matchAll(new RegExp(`^(?:${SIGNOFF})[,.!]?[ \\t]+([^\\n]{1,40})$`, 'gim'))) add(m[1]);
  for (const m of raw.matchAll(new RegExp(`^(?:${SIGNOFF})[,.!]?[ \\t]*\\r?\\n([^\\n]{1,40})`, 'gim'))) add(m[1]);
  for (const m of raw.matchAll(/(?:AM|PM),?\s+([\s\S]{1,80}?)\s+wrote:/g)) add(m[1].replace(/<[^>]*>/g, ''));
  const text = raw
    .split(/\r?\n(?:-{2,} ?Original Message ?-{2,}|-{3,} ?Forwarded message ?-{3,}|Begin forwarded message:|On [\s\S]{5,200}?wrote:|From: .+\r?\nSent: )/)[0]
    .split(/\r?\n-- ?\r?\n/)[0]
    .split(new RegExp(`\\r?\\n(?:${SIGNOFF})[,.!]?[ \\t]*(?:[A-Z][a-z]+(?: [A-Z][a-z]+)?)?[ \\t]*(?:\\r?\\n|$)|\\r?\\nSent from my .*`, 'i'))[0]
    .replace(/^(>|From:|To:|Cc:|Bcc:|Subject:|Date:).*$/gm, '')
    .replace(/^(Hi|Hello|Hey|Dear)\b[^\n]*$/gim, '');
  return { text, names: [...names] };
}

// Every kind: quoted passages (which may span lines), contact details and proper names. A capitalised
// word after a lowercase word or comma is taken for a name and removed;
// sentence-initial words and all-caps acronyms stay.
function scrub(text, names) {
  let t = text
    .replace(/"[^"]{3,1500}"|“[^”]{3,1500}”/g, ' ')
    .replace(/[\w.+-]+@[\w-]+(\.[\w-]+)+/g, ' ')
    .replace(/\b(https?:\/\/|www\.)\S+/g, ' ')
    .replace(/\+?\d[\d\s().-]{7,}\d/g, ' ')
    .replace(/\b\d+\s+(?:[A-Z][a-z]+\s+){1,3}(?:St|Street|Ave|Avenue|Rd|Road|Blvd|Dr|Drive|Ln|Lane|Way|Hall|House)\b\.?/g, ' ')
    .replace(/(?<=[a-z,;]\s+)(?!I\b)[A-Z][a-z]+(\s+[A-Z][a-z]+)*/g, ' ');
  for (const n of names) t = t.replace(new RegExp(`\\b${n.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\b`, 'gi'), ' ');
  return t.replace(/[ \t]+/g, ' ').replace(/\n{3,}/g, '\n\n').trim();
}

export function clean(raw, kind, names = []) {
  if (kind === 'email') {
    const m = mail(raw);
    return scrub(m.text, [...names, ...m.names]);
  }
  return scrub(kind === 'paper' ? stripLatex(raw) : raw, names);
}

export async function seed(home) {
  assertPrivate(home);
  await mkdir(assertPrivate(join(home, 'clean')), { recursive: true });
  const names = (await readFile(assertPrivate(join(home, 'names.txt')), 'utf8').catch((e) => {
    if (e.code !== 'ENOENT') throw e;
    return '';
  })).split(/\r?\n/).filter(Boolean);
  const made = [];
  for (const file of (await readdir(assertPrivate(join(home, 'raw')))).sort()) {
    const m = NAME.exec(file);
    const out = join(home, 'clean', file.replace(/\.(txt|tex)$/, '.md'));
    if (!m || existsSync(out)) continue;
    const text = clean(await readFile(assertPrivate(join(home, 'raw', file)), 'utf8'), m[1], names);
    await writeFile(assertPrivate(out), `---\nkind: ${m[1]}\nyear: ${m[2]}\nwords: ${(text.match(/\S+/g) || []).length}\n---\n\n${text}\n`, { flag: 'wx' });
    made.push(out);
  }
  return made;
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  console.log(`cleaned ${(await seed(resolveHome())).length} new item(s)`);
}
