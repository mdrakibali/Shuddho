import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import { createHash } from 'node:crypto';
import test from 'node:test';

// Uses Next's real default plugin pipeline and real CSS minimizer without
// building the application, writing .next, or changing installed modules.
const probeDirectory = path.resolve(fileURLToPath(new URL('.', import.meta.url)));
const repository = fileURLToPath(new URL('../../../', import.meta.url));
const appDirectory = path.join(repository, 'apps/web');
const appRequire = createRequire(path.join(appDirectory, 'package.json'));
const nextPackagePath = appRequire.resolve('next/package.json');
const nextRequire = createRequire(nextPackagePath);
const postcssPackagePath = nextRequire.resolve('postcss/package.json');
const postcssRequire = createRequire(postcssPackagePath);
const postcss = nextRequire('postcss');
const { SourceMapConsumer } = postcssRequire('source-map-js');
const { lazyPostCSS } = nextRequire('next/dist/build/webpack/config/blocks/css');
nextRequire('next/dist/compiled/webpack/webpack').init();
const { CssMinimizerPlugin } = nextRequire('next/dist/build/webpack/plugins/css-minimizer-plugin');
const postcssVersion = postcssRequire('./package.json').version;
console.log(`Actual Next CSS pipeline: Next ${nextRequire('./package.json').version}, PostCSS ${postcssVersion}`);

function assertMapUsable(map, expectedSource) {
  assert.ok(map, 'Expected map from the real CSS minimizer');
  assert.equal(map.version, 3);
  assert.ok(map.sources.some(source => source.endsWith(expectedSource)), 'Expected original source identity');
  const consumer = new SourceMapConsumer(map);
  let usableMappings = 0;
  consumer.eachMapping(mapping => {
    if (mapping.originalLine != null && mapping.source?.endsWith(expectedSource)) usableMappings += 1;
  });
  assert.ok(usableMappings > 0, 'Expected at least one usable original mapping');
  return usableMappings;
}

async function actualPipeline(name, css, from, previousMap) {
  const pipeline = await lazyPostCSS(appDirectory, undefined, false, false);
  assert.strictEqual(pipeline.postcss, postcss, 'Pipeline must use the Next-rooted PostCSS instance');
  const options = { from, to: from, map: { inline: false, annotation: false } };
  if (previousMap) options.map.prev = previousMap;
  const processed = await pipeline.postcssWithPlugins.process(css, options);
  assert.equal(processed.processor.version, postcssVersion);
  const previous = processed.map?.toJSON();
  const minimizer = new CssMinimizerPlugin({ postcssOptions: { map: { inline: false, annotation: false } } });
  const minimized = await minimizer.optimizeAsset(path.basename(from), {
    source: () => processed.css,
    sourceAndMap: () => ({ source: processed.css, map: previous }),
  });
  const output = minimized.sourceAndMap();
  const result = {
    name,
    processor_version: processed.processor.version,
    input_sha256: createHash('sha256').update(css).digest('hex'),
    input_bytes: Buffer.byteLength(css),
    processed_css: processed.css,
    minimized_css: String(output.source),
    minimized_map: output.map,
    warnings: processed.warnings().map(warning => warning.toString()),
  };
  return result;
}

test('real Next default plugins and CSS minimizer preserve the actual global stylesheet', { timeout: 10_000 }, async () => {
  const sourcePath = path.join(appDirectory, 'app/globals.css');
  const css = fs.readFileSync(sourcePath, 'utf8');
  const output = await actualPipeline('actual globals.css', css, sourcePath);
  assert.ok(output.minimized_css.length > 0);
  assert.ok(output.minimized_css.length < css.length, 'Real minifier should reduce this existing stylesheet');
  const root = postcss.parse(output.minimized_css, { from: undefined, map: false });
  const selectors = new Set();
  root.walkRules(rule => rule.selectors.forEach(selector => selectors.add(selector.trim())));
  for (const selector of ['.editor', '.hero', '.workspace', '.toolbar', ':root']) {
    assert.ok(selectors.has(selector), `Missing selector ${selector}`);
  }
  const properties = new Set();
  const fonts = [];
  root.walkDecls(decl => {
    properties.add(decl.prop);
    if (decl.prop === 'font-family') fonts.push(decl.value);
  });
  for (const property of ['--bg', '--accent', '--radius']) assert.ok(properties.has(property), property);
  assert.ok(fonts.some(value => value.includes('Noto Sans Bengali')));
  const mediaQueries = [];
  root.walkAtRules('media', node => mediaQueries.push(node.params.replaceAll(/\s/g, '')));
  for (const width of [1100, 760, 520]) assert.ok(mediaQueries.some(query => query.includes(`max-width:${width}px`)));
  assertMapUsable(output.minimized_map, 'globals.css');
});

test('real Next pipeline preserves an explicit Bangla/English previous map', { timeout: 10_000 }, async () => {
  const css = '.synthetic::before { content: "বাংলা / English"; user-select: none; display: flex; }';
  const from = path.join(probeDirectory, 'synthetic-bilingual.css');
  const prev = {
    version: 3,
    file: 'synthetic-bilingual.css',
    sources: ['owned-bilingual-source.css'],
    sourcesContent: [css],
    names: [],
    mappings: 'AAAA',
  };
  const output = await actualPipeline('bilingual explicit map', css, from, prev);
  assert.match(output.minimized_css, /বাংলা \/ English/);
  assert.match(output.minimized_css, /display:flex/);
  assert.ok(JSON.stringify(output.minimized_map.sourcesContent).includes('বাংলা / English'));
  assertMapUsable(output.minimized_map, 'owned-bilingual-source.css');
});
