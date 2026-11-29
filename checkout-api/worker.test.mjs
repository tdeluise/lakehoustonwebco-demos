import test from "node:test";
import assert from "node:assert/strict";
import worker, { verifyStripeSignature } from "./worker.js";

const SECRET = "whsec_test";
function fakeStore(files) {
  const writes = [];
  return {
    files, writes,
    async get(p) { return p in files ? { text: files[p], sha: "sha-" + p } : null; },
    async put(p, b64, sha, msg) { files[p] = Buffer.from(b64, "base64").toString("utf8"); writes.push({ p, msg }); return "new"; },
  };
}
function fakeStripe(sessions = {}) {
  const posts = [];
  return { posts, async get(p) { const id = p.split("/").pop(); if (!sessions[id]) { const e = new Error("nf"); e.status = 404; throw e; } return sessions[id]; },
    async post(p, f) { posts.push({ p, f }); return {}; } };
}
async function signed(body, secret = SECRET, t = Math.floor(Date.now() / 1000)) {
  const key = await crypto.subtle.importKey("raw", new TextEncoder().encode(secret), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const mac = Buffer.from(await crypto.subtle.sign("HMAC", key, new TextEncoder().encode(`${t}.${body}`))).toString("hex");
  return `t=${t},v1=${mac}`;
}
const env = (store, stripe) => ({ STRIPE_WEBHOOK_SECRET: SECRET, __store: store, __stripe: stripe, SITE_BASE: "https://lakehoustonwebco.com/",
  ALLOWED_ORIGINS: "https://lakehoustonwebco.com" });
const hook = async (e, ev, sig) => { const body = JSON.stringify(ev);
  return worker.fetch(new Request("https://x/stripe-webhook", { method: "POST", body, headers: { "stripe-signature": sig ?? await signed(body) } }), e); };

test("payment launches a pro site and tags the subscription", async () => {
  const store = fakeStore({ "_tools/pro/tacos-bryan.json": '{\n "slug": "tacos-bryan",\n "name": "Tacos"\n}' });
  const stripe = fakeStripe();
  const r = await hook(env(store, stripe), { type: "checkout.session.completed",
    data: { object: { client_reference_id: "tacos-bryan", payment_status: "paid", subscription: "sub_1" } } });
  assert.equal(r.status, 200);
  assert.equal(JSON.parse(store.files["_tools/pro/tacos-bryan.json"]).launched, true);
  assert.ok(store.files["_tools/pro/tacos-bryan.json"].startsWith('{\n "slug"'), "keeps 1-space indent");
  assert.deepEqual(stripe.posts[0], { p: "subscriptions/sub_1", f: { "metadata[slug]": "tacos-bryan" } });
});

test("cancel unlaunches", async () => {
  const store = fakeStore({ "_tools/sites/cuts.json": '{\n  "slug": "cuts",\n  "name": "Cuts",\n  "launched": true\n}\n' });
  await hook(env(store, fakeStripe()), { type: "customer.subscription.deleted", data: { object: { metadata: { slug: "cuts" } } } });
  assert.equal(JSON.parse(store.files["_tools/sites/cuts.json"]).launched, undefined);
});

test("bad signature is rejected and nothing is written", async () => {
  const store = fakeStore({ "_tools/pro/a.json": '{"slug":"a","name":"A"}' });
  const r = await hook(env(store, fakeStripe()), { type: "checkout.session.completed",
    data: { object: { client_reference_id: "a", payment_status: "paid" } } }, "t=1,v1=00");
  assert.equal(r.status, 400);
  assert.equal(store.writes.length, 0);
});

test("unpaid session and junk slugs are ignored", async () => {
  const store = fakeStore({});
  for (const o of [{ client_reference_id: "a", payment_status: "unpaid" }, { client_reference_id: "../x", payment_status: "paid" }]) {
    const r = await hook(env(store, fakeStripe()), { type: "checkout.session.completed", data: { object: o } });
    assert.equal(r.status, 200);
  }
  assert.equal(store.writes.length, 0);
});

test("welcome page returns site and a working editor link for data-file sites", async () => {
  const store = fakeStore({ "_tools/sites/cuts.json": '{\n  "slug": "cuts",\n  "name": "Cuts"\n}\n' });
  const sid = "cs_test_abcdefghijkl";
  const stripe = fakeStripe({ [sid]: { client_reference_id: "cuts", payment_status: "paid" } });
  const r = await worker.fetch(new Request(`https://x/welcome?session_id=${sid}`, { headers: { origin: "https://lakehoustonwebco.com" } }), env(store, stripe));
  const j = await r.json();
  assert.equal(r.status, 200);
  assert.equal(j.url, "https://lakehoustonwebco.com/cuts/");
  assert.match(j.editor, /editor\/#k=/);
  const keys = JSON.parse(store.files["_tools/edit_keys.json"]);
  assert.equal(Object.values(keys)[0].slug, "cuts");
  assert.equal(r.headers.get("access-control-allow-origin"), "https://lakehoustonwebco.com");
  // A second visit replaces the link instead of piling up keys.
  await worker.fetch(new Request(`https://x/welcome?session_id=${sid}`), env(store, stripe));
  assert.equal(Object.keys(JSON.parse(store.files["_tools/edit_keys.json"])).length, 1);
});

test("welcome refuses unpaid sessions", async () => {
  const sid = "cs_test_unpaid12345";
  const r = await worker.fetch(new Request(`https://x/welcome?session_id=${sid}`),
    env(fakeStore({}), fakeStripe({ [sid]: { client_reference_id: "cuts", payment_status: "unpaid" } })));
  assert.equal(r.status, 402);
});

test("old signatures are rejected", async () => {
  const body = "{}";
  await assert.rejects(verifyStripeSignature(body, await signed(body, SECRET, 1000), SECRET), /too old/);
});
