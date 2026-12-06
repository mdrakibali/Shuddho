import assert from "node:assert/strict";
import test from "node:test";
import { createServer, type RequestListener } from "node:http";
import { once } from "node:events";
import { setImmediate as nextTurn } from "node:timers/promises";
import type { AddressInfo } from "node:net";
import { fetchWithTimeout, FetchTimeoutError } from "./fetchWithTimeout";

async function withServer(handler: RequestListener, run: (url: string) => Promise<void>) {
  const server = createServer(handler);
  server.listen(0, "127.0.0.1");
  await once(server, "listening");
  const { port } = server.address() as AddressInfo;
  try {
    await run(`http://127.0.0.1:${port}`);
  } finally {
    server.closeAllConnections();
    await new Promise<void>((resolve) => server.close(() => resolve()));
  }
}

test("deadline continues after headers even while body bytes arrive", { timeout: 1000 }, async (context) => {
  context.mock.timers.enable({ apis: ["setTimeout"] });
  let requestSignal: AbortSignal | undefined;
  let deliverHeaders!: () => void;
  let body!: ReadableStreamDefaultController<Uint8Array>;
  let observeBodyRead!: () => void;
  const bodyRead = new Promise<void>((resolve) => { observeBodyRead = resolve; });
  let fetchCalls = 0;

  context.mock.method(globalThis, "fetch", (_url: RequestInfo | URL, options?: RequestInit) => {
    fetchCalls += 1;
    const signal = options?.signal;
    assert.ok(signal);
    requestSignal = signal;
    return new Promise<Response>((resolve, reject) => {
      const stream = new ReadableStream<Uint8Array>({
        start(controller) { body = controller; },
        pull() { observeBodyRead(); },
      }, { highWaterMark: 0 });
      const response = new Response(stream, { headers: { "content-type": "application/json" } });
      deliverHeaders = () => resolve(response);
      signal.addEventListener("abort", () => {
        const error = new DOMException("The operation was aborted.", "AbortError");
        body.error(error);
        reject(error);
      }, { once: true });
    });
  });

  const result: { settled: boolean; error?: unknown } = { settled: false };
  const completion = fetchWithTimeout("https://example.test/stream", {}, 100).then(
    () => { result.settled = true; },
    (error: unknown) => { result.settled = true; result.error = error; },
  );
  context.after(async () => {
    body.error(new DOMException("Test cleanup", "AbortError"));
    await completion;
  });

  assert.equal(fetchCalls, 1);
  context.mock.timers.tick(40);
  assert.equal(requestSignal?.aborted, false);
  deliverHeaders();
  await Promise.race([bodyRead, completion]);
  assert.equal(result.settled, false, "headers alone must not complete the request");

  body.enqueue(new Uint8Array([32]));
  await nextTurn();
  assert.equal(body.desiredSize, 0, "the first body chunk must be consumed");
  context.mock.timers.tick(20);
  body.enqueue(new Uint8Array([32]));
  await nextTurn();
  assert.equal(body.desiredSize, 0, "the second body chunk must be consumed");
  context.mock.timers.tick(39);
  assert.equal(requestSignal?.aborted, false);
  assert.equal(result.settled, false);

  context.mock.timers.tick(1);
  assert.equal(requestSignal?.aborted, true);
  await completion;
  assert.ok(result.error instanceof FetchTimeoutError);
  assert.equal(result.error.timeoutMs, 100);
});

test("deadline can expire before response headers arrive", { timeout: 1000 }, async (context) => {
  context.mock.timers.enable({ apis: ["setTimeout"] });
  let requestSignal: AbortSignal | undefined;
  let rejectFetch!: (error: Error) => void;
  let fetchCalls = 0;
  context.mock.method(globalThis, "fetch", (_url: RequestInfo | URL, options?: RequestInit) => {
    fetchCalls += 1;
    const signal = options?.signal;
    assert.ok(signal);
    requestSignal = signal;
    return new Promise<Response>((_resolve, reject) => {
      rejectFetch = reject;
      signal.addEventListener("abort", () => reject(new DOMException("The operation was aborted.", "AbortError")), { once: true });
    });
  });
  const result: { settled: boolean; error?: unknown } = { settled: false };
  const completion = fetchWithTimeout("https://example.test/headers", {}, 100).then(
    () => { result.settled = true; },
    (error: unknown) => { result.settled = true; result.error = error; },
  );
  context.after(async () => {
    rejectFetch(new DOMException("Test cleanup", "AbortError"));
    await completion;
  });
  assert.equal(fetchCalls, 1);
  context.mock.timers.tick(99);
  assert.equal(requestSignal?.aborted, false);
  assert.equal(result.settled, false);
  context.mock.timers.tick(1);
  assert.equal(requestSignal?.aborted, true);
  await completion;
  assert.ok(result.error instanceof FetchTimeoutError);
  assert.equal(result.error.timeoutMs, 100);
});

test("upstream cancellation remains connected while reading the body", async () => {
  const controller = new AbortController();
  await withServer((_request, response) => {
    response.writeHead(200, { "content-type": "application/json" });
    response.flushHeaders();
    const timer = setTimeout(() => controller.abort(), 20);
    response.on("close", () => clearTimeout(timer));
  }, async (url) => {
    await assert.rejects(
      () => fetchWithTimeout(url, { signal: controller.signal }, 1000),
      (error: unknown) => error instanceof Error && error.name === "AbortError",
    );
  });
});

test("successful response stays readable and keeps its metadata", async () => {
  await withServer((_request, response) => {
    response.writeHead(200, { "content-type": "application/json", "x-check": "complete" });
    response.end(JSON.stringify({ text: "বাংলা 🙂" }));
  }, async (url) => {
    const response = await fetchWithTimeout(url, {}, 1000);
    assert.equal(response.bodyUsed, false);
    assert.equal(response.url, `${url}/`);
    assert.equal(response.headers.get("x-check"), "complete");
    assert.deepEqual(await response.json(), { text: "বাংলা 🙂" });
  });
});
