import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import os from 'node:os';
import test, { after } from 'node:test';

// Always exercise the package that Next itself resolves. A patched root copy
// must not hide a vulnerable package still used by Next's CSS pipeline.
const repository = fileURLToPath(new URL('../../../', import.meta.url));
const appRequire = createRequire(path.join(repository, 'apps/web/package.json'));
const nextPackagePath = appRequire.resolve('next/package.json');
const nextRequire = createRequire(nextPackagePath);
const targetRequire = nextRequire;
const postcssPackagePath = targetRequire.resolve('postcss/package.json');
const postcssRequire = createRequire(postcssPackagePath);
const postcssVersion = JSON.parse(fs.readFileSync(postcssPackagePath, 'utf8')).version;
const fixtureRoot = fs.mkdtempSync(path.join(os.tmpdir(), 'rukh-postcss-'));
after(() => fs.rmSync(fixtureRoot, { recursive: true, force: true }));
const cssDirectory = path.join(fixtureRoot, 'css');
const outsideDirectory = path.join(fixtureRoot, 'outside');
fs.mkdirSync(cssDirectory);
fs.mkdirSync(outsideDirectory);
const cssFile = path.join(cssDirectory, 'input.css');
const outsideMap = path.join(outsideDirectory, 'synthetic.map');
const adjacentMap = path.join(cssDirectory, 'adjacent.map');
const nonMapFile = path.join(cssDirectory, 'synthetic.txt');
const symlinkMap = path.join(cssDirectory, 'escape.map');
const originalCss = 'a::before { content: "বাংলা / English"; color: red; }';
const outsideMarker = 'SYNTHETIC_OUTSIDE_MAP_CONTENT_BN_EN';
const adjacentMarker = 'SYNTHETIC_ADJACENT_MAP_CONTENT_BN_EN';
const explicitMarker = 'SYNTHETIC_EXPLICIT_MAP_CONTENT_BN_EN';
const nonMapMarker = 'SYNTHETIC_NON_MAP_CONTENT_BN_EN';
const mapFor = (marker) => ({
  version: 3,
  file: 'input.css',
  sources: ['owned-source.css'],
  sourcesContent: [`${originalCss} /* ${marker} */`],
  names: [],
  mappings: 'AAAA',
});
fs.writeFileSync(cssFile, originalCss);
fs.writeFileSync(outsideMap, JSON.stringify(mapFor(outsideMarker)));
fs.writeFileSync(adjacentMap, JSON.stringify(mapFor(adjacentMarker)));
fs.writeFileSync(nonMapFile, JSON.stringify(mapFor(nonMapMarker)));
fs.symlinkSync(outsideMap, symlinkMap, 'file');

const watchedFiles = new Set([outsideMap, adjacentMap, nonMapFile, symlinkMap]);
let fixtureReads = [];
const originalReadFileSync = fs.readFileSync;
// Import PostCSS only AFTER installing the observer. PreviousMap captures
// readFileSync at module initialization; observing it later misses real reads.
fs.readFileSync = function observedReadFileSync(file, ...args) {
  const value = file instanceof URL ? fileURLToPath(file) : Buffer.isBuffer(file) ? file.toString() : file;
  if (typeof value === 'string') {
    const absolute = path.resolve(value);
    if (watchedFiles.has(absolute)) fixtureReads.push(path.relative(fixtureRoot, absolute));
  }
  return Reflect.apply(originalReadFileSync, this, [file, ...args]);
};
let postcss;
let SourceMapConsumer;
try {
  postcss = targetRequire('postcss');
  ({ SourceMapConsumer } = postcssRequire('source-map-js'));
} finally {
  // PreviousMap has captured the observer; restore the global API immediately.
  fs.readFileSync = originalReadFileSync;
}
console.log(`Next ${nextRequire('./package.json').version} uses PostCSS ${postcssVersion}`);

function mapSummary(result) {
  const map = result.map?.toJSON();
  return {
    css: result.css,
    processor_version: result.processor.version,
    fixture_reads: [...fixtureReads],
    map,
    outside_marker_exposed: JSON.stringify(map || {}).includes(outsideMarker),
    non_map_marker_exposed: JSON.stringify(map || {}).includes(nonMapMarker),
  };
}

async function inspectCss(name, css, options) {
  fixtureReads = [];
  // A no-op plugin uses the AST processing path employed by Next's pipeline.
  const result = await postcss([{ postcssPlugin: 'synthetic-boundary-probe', Once() {} }]).process(css, options);
  const observation = { name, ...mapSummary(result) };
  return { result, observation };
}

function assertUsableMap(result, marker) {
  const map = result.map?.toJSON();
  assert.ok(map, 'Expected a generated source map');
  assert.equal(map.version, 3);
  if (marker) assert.ok(JSON.stringify(map.sourcesContent).includes(marker), 'The explicitly allowed map must be preserved');
  assert.ok(JSON.stringify(map.sourcesContent).includes('বাংলা / English'));
  const consumer = new SourceMapConsumer(map);
  const original = consumer.originalPositionFor({ line: 1, column: 0 });
  assert.ok(original.source?.endsWith('owned-source.css') || original.source?.endsWith('input.css'), 'First generated token must map to the owned source');
  assert.equal(original.line, 1);
}

const securityCases = [
  { name: 'traversal with from', annotation: '../outside/synthetic.map', from: cssFile },
  { name: 'absolute annotation without from', annotation: outsideMap },
  { name: 'relative annotation without from', annotation: path.relative(process.cwd(), outsideMap) },
  { name: 'in-directory symlink escape', annotation: 'escape.map', from: cssFile },
  { name: 'non-map file with valid map JSON', annotation: 'synthetic.txt', from: cssFile },
];

for (const probe of securityCases) {
  test(`blocks untrusted source-map read: ${probe.name}`, { timeout: 2_000 }, async () => {
    const css = `${originalCss}\n/*# sourceMappingURL=${probe.annotation} */`;
    const options = { map: { inline: false, annotation: false } };
    if (probe.from) options.from = probe.from;
    const { observation } = await inspectCss(probe.name, css, options);
    assert.deepEqual(observation.fixture_reads, [], 'Untrusted annotations must not read the designated synthetic files');
    assert.equal(observation.outside_marker_exposed, false);
    assert.equal(observation.non_map_marker_exposed, false);
    assert.match(observation.css, /বাংলা \/ English/);
  });
}

test('map:false performs no annotated file reads for every malicious fixture', { timeout: 2_000 }, async () => {
  for (const probe of securityCases) {
    const css = `${originalCss}\n/*# sourceMappingURL=${probe.annotation} */`;
    const options = { map: false };
    if (probe.from) options.from = probe.from;
    const { result, observation } = await inspectCss(`map:false ${probe.name}`, css, options);
    assert.deepEqual(observation.fixture_reads, []);
    assert.equal(result.map, undefined);
    assert.match(result.css, /বাংলা \/ English/);
  }
});

test('an adjacent owned map is read and its Bangla/English mapping is preserved', { timeout: 2_000 }, async () => {
  const { result, observation } = await inspectCss('allowed adjacent map', `${originalCss}\n/*# sourceMappingURL=adjacent.map */`, {
    from: cssFile,
    map: { inline: false, annotation: false },
  });
  assert.deepEqual(observation.fixture_reads, ['css/adjacent.map'], 'Positive control verifies the read observer actually sees PostCSS reads');
  assertUsableMap(result, adjacentMarker);
  assert.equal(observation.outside_marker_exposed, false);
});

for (const kind of ['object', 'string']) {
  test(`explicit previous-map ${kind} works and takes precedence over an untrusted annotation`, { timeout: 2_000 }, async () => {
    const prev = kind === 'string' ? JSON.stringify(mapFor(explicitMarker)) : mapFor(explicitMarker);
    const { result, observation } = await inspectCss(`allowed explicit ${kind} map`, `${originalCss}\n/*# sourceMappingURL=../outside/synthetic.map */`, {
      from: cssFile,
      map: { prev, inline: false, annotation: false },
    });
    assert.deepEqual(observation.fixture_reads, []);
    assertUsableMap(result, explicitMarker);
    assert.equal(observation.outside_marker_exposed, false);
  });
}

test('a synthetic inline map remains usable without filesystem access', { timeout: 2_000 }, async () => {
  const encoded = Buffer.from(JSON.stringify(mapFor(explicitMarker))).toString('base64');
  const { result, observation } = await inspectCss('allowed inline map', `${originalCss}\n/*# sourceMappingURL=data:application/json;base64,${encoded} */`, {
    from: cssFile,
    map: { inline: false, annotation: false },
  });
  assert.deepEqual(observation.fixture_reads, []);
  assertUsableMap(result, explicitMarker);
});

test('plain Bangla/English CSS produces a usable map without a previous map', { timeout: 2_000 }, async () => {
  const { result, observation } = await inspectCss('plain bilingual CSS', originalCss, {
    from: cssFile,
    map: { inline: false, annotation: false },
  });
  assert.deepEqual(observation.fixture_reads, []);
  assert.match(result.css, /বাংলা \/ English/);
  assertUsableMap(result);
});

for (const mode of ['sync', 'async']) {
  test(`${mode} visitors process an inserted sibling before the first parent exit`, { timeout: 2_000 }, async () => {
    const events = [];
    let inserted = false;
    const visit = (decl) => {
      events.push(`declaration:${decl.prop}`);
      if (decl.prop === '--seed' && !inserted) {
        inserted = true;
        decl.cloneAfter({ prop: '--inserted', value: '2' });
      }
    };
    const plugin = {
      postcssPlugin: `synthetic-${mode}-visitor-order`,
      Declaration: mode === 'async' ? async (decl) => { await Promise.resolve(); visit(decl); } : visit,
      RuleExit() { events.push('rule-exit'); },
    };
    const lazy = postcss([plugin]).process('a { --seed: 1; }', { from: undefined, map: false });
    const css = mode === 'async' ? (await lazy).css : lazy.css;
    assert.match(css, /--inserted: 2/);
    const insertedAt = events.indexOf('declaration:--inserted');
    const exitedAt = events.indexOf('rule-exit');
    assert.ok(insertedAt >= 0 && exitedAt > insertedAt, `Inserted sibling must precede the first exit: ${JSON.stringify(events)}`);
  });
}

test('closing-style text is escaped while its Bangla/English source map remains usable', { timeout: 2_000 }, async () => {
  const css = 'a::before { content: "</style> বাংলা / English"; }';
  const { result, observation } = await inspectCss('closing-style escaping and map', css, {
    from: cssFile,
    map: { inline: false, annotation: false },
  });
  assert.doesNotMatch(result.css, /<\/style\b/i);
  assert.match(result.css, /বাংলা \/ English/);
  assert.deepEqual(observation.fixture_reads, []);
  assertUsableMap(result);
});
