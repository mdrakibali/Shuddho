import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import test from 'node:test';

const appRequire = createRequire(new URL('../package.json', import.meta.url));
const nextRequire = createRequire(appRequire.resolve('next/package.json'));

test('the Next error-page renderer accepts the app React elements in both languages', async () => {
  const { jsx } = appRequire('react/jsx-runtime');
  const renderer = nextRequire('next/dist/server/ReactDOMServerPages');
  const stream = await renderer.renderToReadableStream(jsx('p', { children: 'বাংলা / English' }));
  assert.equal(await new Response(stream).text(), '<p>বাংলা / English</p>');
});
