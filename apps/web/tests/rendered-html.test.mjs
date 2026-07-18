import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";

async function render() {
  const workerUrl = new URL("../dist/server/index.js", import.meta.url);
  workerUrl.searchParams.set("test", `${process.pid}-${Date.now()}`);
  const { default: worker } = await import(workerUrl.href);

  return worker.fetch(
    new Request("http://localhost/", {
      headers: { accept: "text/html" },
    }),
    {
      ASSETS: {
        fetch: async () => new Response("Not found", { status: 404 }),
      },
    },
    {
      waitUntil() {},
      passThroughOnException() {},
    },
  );
}

test("server-renders the diabetes education experience", async () => {
  const response = await render();
  assert.equal(response.status, 200);
  assert.match(response.headers.get("content-type") ?? "", /^text\/html\b/i);

  const html = await response.text();
  assert.match(html, /<title>糖护问答｜可信的糖尿病健康科普<\/title>/i);
  assert.match(html, /先核对来源，再回答问题/);
  assert.match(html, /本轮求证来源/);
  assert.match(html, /不能替代医生诊断与处方/);
  assert.match(html, /500,000\+/);
  assert.doesNotMatch(html, /codex-preview|Your site is taking shape|react-loading-skeleton/);
});

test("keeps the product shell accessible and free of starter dependencies", async () => {
  const [page, layout, chat, packageJson] = await Promise.all([
    readFile(new URL("../app/page.tsx", import.meta.url), "utf8"),
    readFile(new URL("../app/layout.tsx", import.meta.url), "utf8"),
    readFile(new URL("../app/components/ChatExperience.tsx", import.meta.url), "utf8"),
    readFile(new URL("../package.json", import.meta.url), "utf8"),
  ]);

  assert.match(page, /<ChatExperience \/>/);
  assert.doesNotMatch(page, /SkeletonPreview|_sites-preview/);
  assert.match(layout, /lang="zh-CN"/);
  assert.match(layout, /\/og\.png/);
  assert.match(chat, /aria-label="输入健康问题"/);
  assert.match(chat, /target="_blank" rel="noreferrer"/);
  assert.doesNotMatch(packageJson, /react-loading-skeleton/);
});
