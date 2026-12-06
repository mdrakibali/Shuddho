import assert from "node:assert/strict";
import test from "node:test";
import { mergeAttributes } from "@tiptap/core";

test("editor attribute merging cannot inherit executable attributes from a JSON prototype key", () => {
  const input = JSON.parse('{"__proto__":{"onerror":"inert-test-canary","data-inherited-canary":"unexpected"},"title":"বাংলা / English"}');
  const attributes = mergeAttributes({ class: "reviewed-mark" }, input);
  assert.equal(attributes.onerror, undefined);
  assert.equal(attributes["data-inherited-canary"], undefined);
  assert.ok([null, Object.prototype].includes(Object.getPrototypeOf(attributes)));
  assert.equal(attributes.title, "বাংলা / English");
  assert.equal(attributes.class, "reviewed-mark");
  assert.equal(Object.hasOwn(input, "__proto__"), true);
  assert.equal(input.__proto__.onerror, "inert-test-canary");
  assert.equal(Object.prototype.onerror, undefined);
});

test("safe editor attributes retain bilingual text and merged class/style behavior", () => {
  const attributes = mergeAttributes(
    { class: "issue-mark", style: "color: red; font-weight: 400", title: "পুরোনো" },
    { class: "issue-mark reviewed", style: "font-weight: 700", title: "বাংলা / English", "data-issue-id": "review-1" },
  );
  assert.equal(attributes.class, "issue-mark reviewed");
  assert.equal(attributes.style, "color: red; font-weight: 700");
  assert.equal(attributes.title, "বাংলা / English");
  assert.equal(attributes["data-issue-id"], "review-1");
});
