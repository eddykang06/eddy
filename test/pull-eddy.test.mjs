// Intent: the pull contract in README.md "How it works", taken from
// kunchenguid/kun: a pull is incremental by manifest hash, deletes files the
// manifest dropped, and stops instead of guessing when a fetch fails or the
// bytes do not match. Each test serves a copy of this repo's real docs plus the
// fixture ledger items over HTTP, the way raw GitHub would.
import assert from 'node:assert/strict';
import { execFile } from 'node:child_process';
import { existsSync } from 'node:fs';
import { appendFile, cp, mkdtemp, readFile, rm, unlink } from 'node:fs/promises';
import { createServer } from 'node:http';
import { tmpdir } from 'node:os';
import { dirname, join, relative, resolve } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const PULL = join(ROOT, 'scripts', 'pull-eddy.mjs');
const BUILD = join(ROOT, 'scripts', 'build-manifest.mjs');
const DOCS = ['ENTRY.md', 'RESEARCH.md', 'TOOLS.md', 'OPINIONS.md', 'VOICE.md'];
const HOME = 'content/2026-12-27_site_eddykang-com.md';
const RESEARCH = 'content/2026-12-27_site_eddykang-com-research.md';

function node(args, env = {}) {
  return new Promise((done) => {
    execFile(process.execPath, args, { env: { ...process.env, ...env } }, (err, stdout, stderr) => {
      done({ code: err ? err.code : 0, stdout, stderr });
    });
  });
}

// A remote holding this repo's root docs, content/README.md and the two
// fixture items, with a manifest built by the real build script.
async function makeRemote(t) {
  const dir = await mkdtemp(join(tmpdir(), 'eddy-remote-'));
  t.after(() => rm(dir, { recursive: true, force: true }));
  for (const doc of DOCS) await cp(join(ROOT, doc), join(dir, doc));
  await cp(join(ROOT, 'content', 'README.md'), join(dir, 'content', 'README.md'));
  await cp(join(ROOT, 'test', 'fixtures', 'content'), join(dir, 'content'), { recursive: true });
  const built = await node([BUILD, '--root', dir]);
  assert.equal(built.code, 0, built.stderr);
  return dir;
}

async function serve(t, dir) {
  const server = createServer(async (req, res) => {
    const file = resolve(dir, '.' + decodeURIComponent(new URL(req.url, 'http://x').pathname));
    if (relative(dir, file).startsWith('..')) return res.writeHead(403).end();
    try {
      res.writeHead(200).end(await readFile(file));
    } catch {
      res.writeHead(404).end();
    }
  });
  await new Promise((ok) => server.listen(0, '127.0.0.1', ok));
  t.after(() => new Promise((ok) => server.close(ok)));
  return `http://127.0.0.1:${server.address().port}`;
}

async function makeCache(t) {
  const dir = await mkdtemp(join(tmpdir(), 'eddy-cache-'));
  t.after(() => rm(dir, { recursive: true, force: true }));
  return dir;
}

const pull = (base, cache) => node([PULL, '--dir', cache], { EDDY_PULL_BASE: base });

test('a first pull into an empty cache copies every root doc and content file', async (t) => {
  const remote = await makeRemote(t);
  const base = await serve(t, remote);
  const cache = await makeCache(t);

  const r = await pull(base, cache);

  assert.equal(r.code, 0, r.stderr);
  // 5 root docs + 2 fixture items
  assert.match(r.stdout, /^pulled: 7 new \/ 0 updated \/ 0 removed/);
  for (const rel of [...DOCS, HOME, RESEARCH, 'content/MANIFEST.json']) {
    assert.deepEqual(await readFile(join(cache, rel)), await readFile(join(remote, rel)), rel);
  }
});

test('a second pull with nothing changed downloads nothing', async (t) => {
  const remote = await makeRemote(t);
  const base = await serve(t, remote);
  const cache = await makeCache(t);
  assert.equal((await pull(base, cache)).code, 0);

  const r = await pull(base, cache);

  assert.equal(r.code, 0, r.stderr);
  assert.match(r.stdout, /^pulled: 0 new \/ 0 updated \/ 0 removed/);
});

test('a pull updates a changed content file and deletes one the manifest dropped', async (t) => {
  const remote = await makeRemote(t);
  const base = await serve(t, remote);
  const cache = await makeCache(t);
  assert.equal((await pull(base, cache)).code, 0);

  await appendFile(join(remote, HOME), '\nUpdated after the first pull.\n');
  await unlink(join(remote, RESEARCH));
  assert.equal((await node([BUILD, '--root', remote])).code, 0);
  const r = await pull(base, cache);

  assert.equal(r.code, 0, r.stderr);
  assert.match(r.stdout, /^pulled: 0 new \/ 1 updated \/ 1 removed/);
  assert.match(await readFile(join(cache, HOME), 'utf8'), /Updated after the first pull\.\n$/);
  assert.equal(existsSync(join(cache, RESEARCH)), false);
});

test('a file whose bytes differ from the manifest stops the pull and is not written', async (t) => {
  const remote = await makeRemote(t);
  await appendFile(join(remote, HOME), 'changed after the manifest was built\n');
  const base = await serve(t, remote);
  const cache = await makeCache(t);

  const r = await pull(base, cache);

  assert.equal(r.code, 1);
  assert.match(r.stderr, /^pull-eddy: hash mismatch for content\/2026-12-27_site_eddykang-com\.md/);
  assert.equal(existsSync(join(cache, HOME)), false);
});

test('an unreachable remote stops the pull with exit code 1', async (t) => {
  const server = createServer();
  await new Promise((ok) => server.listen(0, '127.0.0.1', ok));
  const port = server.address().port;
  await new Promise((ok) => server.close(ok));
  const cache = await makeCache(t);

  const r = await pull(`http://127.0.0.1:${port}`, cache);

  assert.equal(r.code, 1);
  assert.match(r.stderr, /^pull-eddy: .*content\/MANIFEST\.json/);
  assert.equal(existsSync(join(cache, 'ENTRY.md')), false);
});

// Intent: consumers verify every file against content/MANIFEST.json, so a
// stale committed manifest would break every pull of this repo.
test('the committed content/MANIFEST.json matches content/', async () => {
  const r = await node([BUILD, '--check']);
  assert.equal(r.code, 0, r.stderr);
});
