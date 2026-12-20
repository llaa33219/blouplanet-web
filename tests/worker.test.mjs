import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import worker from "../src/index.js";

const indexHtml = await readFile(new URL("../public/index.html", import.meta.url));
const notFoundHtml = await readFile(new URL("../public/404.html", import.meta.url));

function makeEnv() {
  return {
    ASSETS: {
      async fetch(request) {
        const { pathname } = new URL(request instanceof Request ? request.url : request);
        const file = new URL(`../public${pathname === "/" ? "/index.html" : pathname}`, import.meta.url);
        try {
          const body = await readFile(file);
          return new Response(body, {
            status: 200,
            headers: { "Content-Type": file.pathname.endsWith(".html") ? "text/html; charset=utf-8" : "application/octet-stream" },
          });
        } catch {
          return new Response(null, { status: 404 });
        }
      },
    },
  };
}

test("redirects /models/ to /models with 308", async () => {
  const response = await worker.fetch(new Request("https://example.com/models/"), makeEnv());
  assert.equal(response.status, 308);
  assert.equal(response.headers.get("location"), "/models");
});

test("redirects /models/?a=1 to /models?a=1 preserving the query string", async () => {
  const response = await worker.fetch(new Request("https://example.com/models/?a=1"), makeEnv());
  assert.equal(response.status, 308);
  assert.equal(response.headers.get("location"), "/models?a=1");
});

test("redirects //evil.com/ to the same-origin path /evil.com", async () => {
  const response = await worker.fetch(new Request("https://example.com//evil.com/"), makeEnv());
  assert.equal(response.status, 308);
  assert.equal(response.headers.get("location"), "/evil.com");
});

test("redirects backslash-prefixed trailing slash to a same-origin path", async () => {
  const response = await worker.fetch(new Request("https://example.com/\\evil.com/"), makeEnv());
  assert.equal(response.status, 308);
  assert.match(response.headers.get("location"), /^\/(?![/\\])/);
});

test("serves / from the assets binding with the bytes of public/index.html", async () => {
  const response = await worker.fetch(new Request("https://example.com/"), makeEnv());
  assert.equal(response.status, 200);
  assert.deepEqual(Buffer.from(await response.arrayBuffer()), indexHtml);
});

test("returns 404 with the body of public/404.html for /nope", async () => {
  const response = await worker.fetch(new Request("https://example.com/nope"), makeEnv());
  assert.equal(response.status, 404);
  assert.ok(response.headers.get("content-type")?.startsWith("text/html"));
  assert.deepEqual(Buffer.from(await response.arrayBuffer()), notFoundHtml);
});
