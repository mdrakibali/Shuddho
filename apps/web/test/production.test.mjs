import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { createHash } from 'node:crypto';
import { once } from 'node:events';
import { readFile } from 'node:fs/promises';
import { createRequire } from 'node:module';
import { createServer } from 'node:net';
import { fileURLToPath } from 'node:url';
import { setTimeout as delay } from 'node:timers/promises';
import test from 'node:test';

const appRoot = fileURLToPath(new URL('../', import.meta.url));
const appRequire = createRequire(new URL('../package.json', import.meta.url));

test('the actual Next production server serves the bilingual editor and error pages', { timeout: 30_000 }, async (t) => {
  assert.ok((await readFile(new URL('../.next/BUILD_ID', import.meta.url), 'utf8')).trim(), 'Run the production build first');
  // App Router does not expose the internal /500 prerender as a public route.
  // Inspect the generated page that failed in the original production build.
  const errorPage = await readFile(new URL('../.next/server/pages/500.html', import.meta.url), 'utf8');
  assert.match(errorPage, /Internal Server Error/);
  assert.match(errorPage, />500</);
  const reservation = createServer();
  reservation.listen(0, '127.0.0.1');
  await once(reservation, 'listening');
  const port = reservation.address().port;
  await new Promise((resolve, reject) => reservation.close((error) => error ? reject(error) : resolve()));

  const child = spawn(process.execPath, [appRequire.resolve('next/dist/bin/next'), 'start', '-H', '127.0.0.1', '-p', String(port)], {
    cwd: appRoot,
    env: { ...process.env, NODE_ENV: 'production', NEXT_TELEMETRY_DISABLED: '1' },
    stdio: ['ignore', 'pipe', 'pipe'],
  });
  let log = '';
  let launchError;
  child.on('error', (error) => { launchError = error; });
  for (const output of [child.stdout, child.stderr]) {
    output.on('data', (chunk) => { log = (log + chunk.toString()).slice(-65_536); });
  }
  let closed = false;
  const exited = new Promise((resolve) => child.once('close', () => { closed = true; resolve(); }));
  t.after(async () => {
    if (!closed) {
      child.kill('SIGTERM');
      const force = setTimeout(() => child.kill('SIGKILL'), 3_000);
      force.unref();
      await exited;
      clearTimeout(force);
    }
  });

  const origin = `http://127.0.0.1:${port}`;
  const deadline = Date.now() + 20_000;
  let home;
  while (Date.now() < deadline) {
    assert.ifError(launchError);
    assert.equal(closed, false, `Next closed before readiness:\n${log}`);
    assert.equal(child.exitCode, null, `Next exited before readiness:\n${log}`);
    try {
      const response = await fetch(origin, { signal: AbortSignal.timeout(1_000), redirect: 'manual' });
      assert.equal(response.status, 200);
      home = await response.text();
      break;
    } catch {
      await delay(100);
    }
  }
  assert.ok(home, `Next did not serve the homepage before the deadline:\n${log}`);
  assert.match(home, /Professional Bangla writing intelligence/);
  assert.match(home, /আমি  আমি ভাত খাই ।বাংলা ভাষা সুন্দর/);
  assert.match(home, /aria-label="Bangla writing editor"/);

  const assets = [...new Set([...home.matchAll(/(?:src|href)="(\/_next\/static\/[^"?]+\.(?:js|css))(?:\?[^\"]*)?"/g)].map((match) => match[1]))];
  assert.ok(assets.some((path) => path.endsWith('.js')), 'Built client JavaScript must be linked');
  assert.ok(assets.some((path) => path.endsWith('.css')), 'Built styles must be linked');
  for (const path of assets) {
    const response = await fetch(origin + path, { signal: AbortSignal.timeout(2_000) });
    assert.equal(response.status, 200, path);
    const bytes = Buffer.from(await response.arrayBuffer());
    assert.ok(bytes.byteLength > 0, path);
    if (path.endsWith('.css')) {
      const css = bytes.toString('utf8');
      assert.match(css, /\.editor\s*\{/, 'The served production stylesheet retains the editor');
      assert.match(css, /Noto Sans Bengali/, 'The served stylesheet retains the Bangla font stack');
      assert.match(css, /max-width:\s*520px/, 'The served stylesheet retains the mobile layout');
      t.diagnostic(`Served CSS ${path}: ${bytes.byteLength} bytes, sha256=${createHash('sha256').update(bytes).digest('hex')}`);
    }
  }
  const missing = await fetch(origin + '/missing-production-smoke-route', { signal: AbortSignal.timeout(2_000), redirect: 'manual' });
  assert.equal(missing.status, 404);
  assert.ok((await missing.text()).includes('This page could not be found'));
  assert.equal(child.exitCode, null, `Next exited while serving requests:\n${log}`);
});
