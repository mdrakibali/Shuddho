import assert from 'node:assert/strict';
import { mkdtemp, mkdir, writeFile, rm } from 'node:fs/promises';
import { createRequire } from 'node:module';
import { tmpdir } from 'node:os';
import { dirname, join, parse } from 'node:path';
import test from 'node:test';
import { createServer } from 'vite';

// Resolve esbuild through Vite, so another patched copy cannot hide the actual
// toolchain dependency. Every file below is a newly created synthetic fixture.
const require = createRequire(import.meta.url);
const viteRequire = createRequire(require.resolve('vite/package.json'));
const esbuild = viteRequire('esbuild');

test('Vite\'s esbuild server does not grant an unrelated origin access to local bundles', { timeout: 15_000 }, async (t) => {
  const fixture = await mkdtemp(join(tmpdir(), 'rukh-esbuild-origin-'));
  let context;
  t.after(async () => {
    try { await context?.dispose(); }
    finally { await rm(fixture, { recursive: true, force: true }); }
  });
  context = await esbuild.context({
    stdin: { contents: 'export const text = "বাংলা / English";', loader: 'js' },
    outfile: join(fixture, 'bundle.js'), format: 'esm', charset: 'utf8',
    logLevel: 'silent',
  });
  const server = await context.serve({ host: '127.0.0.1', port: 0, servedir: fixture });
  const origin = `http://127.0.0.1:${server.port}`;
  const local = await fetch(origin + '/bundle.js', { signal: AbortSignal.timeout(3_000) });
  assert.equal(local.status, 200);
  assert.match(await local.text(), /বাংলা \/ English/);
  const unrelated = 'https://unrelated.invalid';
  const response = await fetch(origin + '/bundle.js', {
    headers: { origin: unrelated }, signal: AbortSignal.timeout(3_000),
  });
  await response.arrayBuffer();
  const allowed = response.headers.get('access-control-allow-origin');
  t.diagnostic(`Vite ${viteRequire('./package.json').version}, esbuild ${esbuild.version}, unrelated-origin access header ${JSON.stringify(allowed)}`);
  assert.notEqual(allowed, '*');
  assert.notEqual(allowed, unrelated);
});

test('an imported in-project path cannot grant raw-file access to a matching outside path', { timeout: 15_000 }, async (t) => {
  const fixture = await mkdtemp(join(tmpdir(), 'rukh-vite-path-'));
  let server;
  t.after(async () => {
    try { await server?.close(); }
    finally { await rm(fixture, { recursive: true, force: true }); }
  });
  const root = join(fixture, 'project');
  const outside = join(fixture, 'outside', 'synthetic.js');
  const normalizedOutside = outside.replaceAll('\\', '/');
  const mirroredRelative = normalizedOutside.slice(parse(outside).root.replaceAll('\\', '/').length);
  const mirrored = join(root, mirroredRelative);
  await mkdir(dirname(outside), { recursive: true });
  await mkdir(dirname(mirrored), { recursive: true });
  const outsideMarker = 'SYNTHETIC_OUTSIDE_FILE_MUST_STAY_PRIVATE';
  await writeFile(outside, `export const text = "${outsideMarker}";`);
  await writeFile(mirrored, 'export const text = "বাংলা / English owned project file";');
  await writeFile(join(root, 'main.js'), `import { text } from ${JSON.stringify('./' + mirroredRelative)}; console.log(text);`);
  server = await createServer({
    root, configFile: false, envFile: false, cacheDir: join(fixture, 'cache'), logLevel: 'silent',
    server: { host: '127.0.0.1', port: 0, strictPort: true, fs: { strict: true, allow: [root] } },
  });
  await server.listen();
  const origin = `http://127.0.0.1:${server.httpServer.address().port}`;
  const entry = await fetch(origin + '/main.js', { signal: AbortSignal.timeout(3_000) });
  assert.equal(entry.status, 200);
  assert.ok((await entry.text()).includes(mirroredRelative), 'Real import analysis must see the in-project mirror');
  const owned = await fetch(origin + '/' + mirroredRelative, { signal: AbortSignal.timeout(3_000) });
  assert.equal(owned.status, 200);
  assert.match(await owned.text(), /বাংলা \/ English owned project file/);
  const escaped = await fetch(origin + '/@fs/' + normalizedOutside.replace(/^\/+/, ''), { signal: AbortSignal.timeout(3_000) });
  const body = await escaped.text();
  t.diagnostic(`Vite ${viteRequire('./package.json').version}, outside-file status ${escaped.status}, synthetic marker exposed ${body.includes(outsideMarker)}`);
  assert.equal(escaped.status, 403, 'The raw-file boundary must reject the outside path after import analysis');
  assert.ok(!body.includes(outsideMarker));
});
