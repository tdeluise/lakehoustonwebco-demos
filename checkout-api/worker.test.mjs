import test from "node:test";
import assert from "node:assert/strict";
import worker, { launchedHtml, demoHtml, businessName, verifySquareSignature, isPaid, choosePlan, freeMonthStarted } from "./worker.js";

const SIG_KEY = "sigkey", HOOK_URL = "https://checkout.example/square-webhook";
const DEMO = `<!doctype html><html><head>
<meta charset="utf-8">
<meta name="robots" content="noindex, nofollow">
<title>Tacos Bryan — Bryan, TX</title>
</head><body><div class="demo">Website concept preview, prepared for Tacos Bryan</div>
<p>Demo site prepared by Lake Houston Web Co. Not an official site.</p>
<script src="/keep.js" defer data-name="Tacos Bryan"></script>
</body></html>`;

function fakeGh(files) {
  const writes = [];
  return { files, writes,
    async get(p, br) { const k = br + ":" + p; return k in files ? { text: files[k], sha: "s" } : null; },
    async put(p, b64, sha, msg, br) { files[br + ":" + p] = Buffer.from(b64, "base64").toString("utf8"); writes.push({ p, br, msg }); } };
}
function fakeKv() { const m = new Map(); return { m, async get(k) { return m.has(k) ? m.get(k) : null; }, async put(k, v) { m.set(k, v); } }; }
function fakeSquare({ orders = {}, subs = [] } = {}) {
  const posts = [];
  return { posts,
    async get(p) { const id = p.split("/").pop(); if (!orders[id]) { const e = new Error("nf"); e.status = 404; throw e; } return { order: orders[id] }; },
    async post(p, b) { posts.push({ p, b }); if (p === "online-checkout/payment-links") return { payment_link: { id: "LINK1", version: 1, url: "https://square.link/u/abc", order_id: "ORDER123456" } };
      if (p === "subscriptions/search") return { subscriptions: subs };
      if (p === "orders/search") return { orders: Object.values(orders) }; return {}; },
    async put(p, b) { posts.push({ p, b, put: true }); return {}; } };
}
const env = (gh, kv, sq) => ({ __gh: gh, __square: sq, ORDERS: kv, SQUARE_WEBHOOK_SIGNATURE_KEY: SIG_KEY, WEBHOOK_URL: HOOK_URL,
  SQUARE_LOCATION_ID: "LOC", SQUARE_PLAN_VARIATION_ID: "PLANVAR", ALLOWED_ORIGINS: "https://lakehoustonwebco.com" });
async function sign(body) {
  const k = await crypto.subtle.importKey("raw", new TextEncoder().encode(SIG_KEY), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return Buffer.from(await crypto.subtle.sign("HMAC", k, new TextEncoder().encode(HOOK_URL + body))).toString("base64");
}
const hook = async (e, ev, sig) => { const body = JSON.stringify(ev);
  return worker.fetch(new Request(HOOK_URL, { method: "POST", body, headers: { "x-square-hmacsha256-signature": sig ?? await sign(body) } }), e); };

test("launch and unlaunch HTML round-trip", () => {
  const live = launchedHtml(DEMO);
  assert.ok(!live.includes("noindex") && !live.includes("keep.js") && !live.includes('class="demo"'));
  assert.ok(live.includes("Website by <a"));
  assert.equal(launchedHtml(live), live, "idempotent");
  const back = demoHtml(live, "Tacos Bryan");
  assert.ok(back.includes("noindex") && back.includes('/keep.js" defer data-name="Tacos Bryan"') && back.includes("Demo site prepared"));
  assert.equal(businessName(DEMO), "Tacos Bryan");
});

test("/buy creates a $29 subscription link and remembers the order", async () => {
  const gh = fakeGh({ "gh-pages:tacos-bryan/index.html": DEMO }), kv = fakeKv(), sq = fakeSquare();
  const r = await worker.fetch(new Request("https://x/buy?slug=tacos-bryan"), env(gh, kv, sq));
  assert.equal(r.status, 302);
  assert.equal(r.headers.get("location"), "https://square.link/u/abc");
  const body = sq.posts[0].b;
  assert.equal(body.checkout_options.subscription_plan_id, "PLANVAR");
  assert.equal(body.order.line_items[0].base_price_money.amount, 2900);
  assert.equal(body.order.metadata.slug, "tacos-bryan");
  assert.equal(body.order.reference_id, "tacos-bryan");
  const upd = sq.posts.find((x) => x.put);
  assert.equal(upd.p, "online-checkout/payment-links/LINK1");
  assert.equal(upd.b.payment_link.checkout_options.redirect_url, "https://lakehoustonwebco.com/welcome/?orderId=ORDER123456");
});

test("choosePlan: starter by default, custom only with an id", () => {
  assert.deepEqual(choosePlan("", { SQUARE_PLAN_VARIATION_ID: "PLANVAR" }), { id: "PLANVAR", amount: 2900, name: "Starter" });
  assert.deepEqual(choosePlan("starter", { SQUARE_PLAN_VARIATION_ID: "PLANVAR", SQUARE_PLAN_VARIATION_CUSTOM: "CUST" }), { id: "PLANVAR", amount: 2900, name: "Starter" });
  assert.deepEqual(choosePlan("custom", { SQUARE_PLAN_VARIATION_CUSTOM: "  " }), { fallback: true });
  assert.deepEqual(choosePlan("Custom", { SQUARE_PLAN_VARIATION_CUSTOM: "CUSTVAR" }), { id: "CUSTVAR", amount: 0, name: "Custom" });
});

test("/buy?plan=custom without SQUARE_PLAN_VARIATION_CUSTOM redirects to /claim/ and does not charge", async () => {
  const sq = fakeSquare();
  const r = await worker.fetch(new Request("https://x/buy?slug=tacos-bryan&plan=custom"), env(fakeGh({}), fakeKv(), sq));
  assert.equal(r.status, 302);
  assert.equal(r.headers.get("location"), "https://lakehoustonwebco.com/claim/?b=tacos-bryan");
  assert.equal(sq.posts.length, 0);
});

test("/buy?plan=custom uses the Custom variation with $0 due today (free first month)", async () => {
  const gh = fakeGh({ "gh-pages:tacos-bryan/index.html": DEMO }), sq = fakeSquare();
  const e = env(gh, fakeKv(), sq);
  e.SQUARE_PLAN_VARIATION_CUSTOM = "CUSTVAR";
  const r = await worker.fetch(new Request("https://x/buy?slug=tacos-bryan&plan=custom"), e);
  assert.equal(r.status, 302);
  assert.equal(r.headers.get("location"), "https://square.link/u/abc");
  const body = sq.posts[0].b;
  assert.equal(body.checkout_options.subscription_plan_id, "CUSTVAR");
  assert.equal(body.order.line_items[0].base_price_money.amount, 0);
  assert.equal(body.order.metadata.plan, "Custom");
  const upd = sq.posts.find((x) => x.put);
  assert.equal(upd.b.payment_link.checkout_options.subscription_plan_id, "CUSTVAR");
});

test("/buy rejects unknown sites", async () => {
  const r = await worker.fetch(new Request("https://x/buy?slug=nope"), env(fakeGh({}), fakeKv(), fakeSquare()));
  assert.equal(r.status, 404);
  const r2 = await worker.fetch(new Request("https://x/buy?slug=../etc"), env(fakeGh({}), fakeKv(), fakeSquare()));
  assert.equal(r2.status, 400);
});

test("welcome: paid order launches the site, links the subscription, returns editor link", async () => {
  const gh = fakeGh({ "gh-pages:tacos-bryan/index.html": DEMO, "main:_tools/sites/tacos-bryan.json": '{\n  "slug": "tacos-bryan"\n}\n' });
  const kv = fakeKv(); kv.m.set("order:ORDER123456", "tacos-bryan");
  const sq = fakeSquare({ orders: { ORDER123456: { state: "COMPLETED", customer_id: "CUST1" } }, subs: [{ id: "SUB1" }] });
  const r = await worker.fetch(new Request("https://x/welcome?orderId=ORDER123456", { headers: { origin: "https://lakehoustonwebco.com" } }), env(gh, kv, sq));
  const j = await r.json();
  assert.equal(r.status, 200, JSON.stringify(j));
  assert.equal(j.name, "Tacos Bryan");
  assert.match(j.editor, /#k=/);
  assert.ok(!gh.files["gh-pages:tacos-bryan/index.html"].includes("noindex"));
  assert.equal(JSON.parse(gh.files["main:_tools/sites/tacos-bryan.json"]).launched, true);
  assert.equal(kv.m.get("sub:SUB1"), "tacos-bryan");
});

test("welcome refuses unpaid orders and unknown orders", async () => {
  const kv = fakeKv(); kv.m.set("order:ORDER999999", "tacos-bryan");
  const sq = fakeSquare({ orders: { ORDER999999: { state: "OPEN", tenders: [] } } });
  const r = await worker.fetch(new Request("https://x/welcome?orderId=ORDER999999"), env(fakeGh({}), kv, sq));
  assert.equal(r.status, 402);
  const r2 = await worker.fetch(new Request("https://x/welcome?orderId=UNKNOWN0001"), env(fakeGh({}), fakeKv(), sq));
  assert.equal(r2.status, 404);
});

test("webhook: completed payment launches; canceled subscription unlaunches", async () => {
  const gh = fakeGh({ "gh-pages:tacos-bryan/index.html": DEMO });
  const kv = fakeKv(); kv.m.set("order:ORDER123456", "tacos-bryan");
  const sq = fakeSquare({ orders: { ORDER123456: { state: "COMPLETED", customer_id: "CUST1" } }, subs: [{ id: "SUB1" }] });
  let r = await hook(env(gh, kv, sq), { type: "payment.updated", data: { object: { payment: { status: "COMPLETED", order_id: "ORDER123456" } } } });
  assert.equal(r.status, 200);
  assert.ok(gh.files["gh-pages:tacos-bryan/index.html"].includes("lhwc:launched"));
  r = await hook(env(gh, kv, sq), { type: "subscription.updated", data: { object: { subscription: { id: "SUB1", status: "CANCELED" } } } });
  assert.equal((await r.json()).unlaunched, true);
  assert.ok(gh.files["gh-pages:tacos-bryan/index.html"].includes("noindex"));
});

test("webhook with a bad signature changes nothing", async () => {
  const gh = fakeGh({ "gh-pages:tacos-bryan/index.html": DEMO });
  const kv = fakeKv(); kv.m.set("order:ORDER123456", "tacos-bryan");
  const r = await hook(env(gh, kv, fakeSquare()), { type: "payment.updated", data: { object: { payment: { status: "COMPLETED", order_id: "ORDER123456" } } } }, "bogus");
  assert.equal(r.status, 401);
  assert.equal(gh.writes.length, 0);
});

test("isPaid", () => {
  assert.equal(isPaid({ state: "COMPLETED" }), true);
  assert.equal(isPaid({ state: "OPEN", tenders: [{}], net_amount_due_money: { amount: 0 } }), true);
  assert.equal(isPaid({ state: "OPEN", tenders: [] }), false);
});

test("works with no KV at all: welcome and cancellation use Square's own records", async () => {
  const gh = fakeGh({ "gh-pages:tacos-bryan/index.html": DEMO });
  const sq = fakeSquare({ orders: { ORDER123456: { state: "COMPLETED", customer_id: "CUST9", metadata: { slug: "tacos-bryan" } } } });
  const e = env(gh, undefined, sq);
  let r = await worker.fetch(new Request("https://x/welcome?orderId=ORDER123456"), e);
  assert.equal(r.status, 200);
  assert.ok(gh.files["gh-pages:tacos-bryan/index.html"].includes("lhwc:launched"));
  r = await hook(e, { type: "subscription.updated", data: { object: { subscription: { id: "SUB9", customer_id: "CUST9", status: "CANCELED" } } } });
  assert.equal((await r.json()).unlaunched, true);
});

test("webhook finds the site from Square's order metadata when KV has nothing", async () => {
  const gh = fakeGh({ "gh-pages:tacos-bryan/index.html": DEMO });
  const sq = fakeSquare({ orders: { ORDER777777: { state: "COMPLETED", metadata: { slug: "tacos-bryan" } } } });
  const r = await hook(env(gh, fakeKv(), sq), { type: "payment.updated", data: { object: { payment: { status: "COMPLETED", order_id: "ORDER777777" } } } });
  assert.equal(r.status, 200);
  assert.ok(gh.files["gh-pages:tacos-bryan/index.html"].includes("lhwc:launched"));
});

test("payments for other things (no slug anywhere) are ignored", async () => {
  const gh = fakeGh({});
  const sq = fakeSquare({ orders: { ORDER888888: { state: "COMPLETED" } } });
  const r = await hook(env(gh, fakeKv(), sq), { type: "payment.updated", data: { object: { payment: { status: "COMPLETED", order_id: "ORDER888888" } } } });
  assert.equal((await r.json()).ignored, "not a website order");
  assert.equal(gh.writes.length, 0);
});

const CUSTOM_ORDER = { state: "OPEN", customer_id: "CUSTC", metadata: { slug: "tacos-bryan", plan: "Custom" } };

test("webhook: subscription ACTIVE launches (free first month has no payment); cancel still unlaunches", async () => {
  const gh = fakeGh({ "gh-pages:tacos-bryan/index.html": DEMO });
  const sq = fakeSquare({ orders: { ORDERC00001: { ...CUSTOM_ORDER } } });
  const e = env(gh, fakeKv(), sq);
  let r = await hook(e, { type: "subscription.created", data: { object: { subscription: { id: "SUBC", customer_id: "CUSTC", status: "ACTIVE" } } } });
  assert.equal((await r.json()).changed, true);
  assert.ok(gh.files["gh-pages:tacos-bryan/index.html"].includes("lhwc:launched"));
  r = await hook(e, { type: "subscription.updated", data: { object: { subscription: { id: "SUBC", customer_id: "CUSTC", status: "CANCELED" } } } });
  assert.equal((await r.json()).unlaunched, true);
  assert.ok(gh.files["gh-pages:tacos-bryan/index.html"].includes("noindex"));
});

test("webhook: subscription PENDING or unknown customer launches nothing", async () => {
  const gh = fakeGh({ "gh-pages:tacos-bryan/index.html": DEMO });
  const sq = fakeSquare({ orders: { ORDERC00001: { ...CUSTOM_ORDER } } });
  let r = await hook(env(gh, fakeKv(), sq), { type: "subscription.created", data: { object: { subscription: { id: "SUBP", customer_id: "CUSTC", status: "PENDING" } } } });
  assert.equal((await r.json()).status, "PENDING");
  // (the fake returns every order for any customer, so use a Square with no orders here)
  r = await hook(env(gh, fakeKv(), fakeSquare()), { type: "subscription.created", data: { object: { subscription: { id: "SUBX", customer_id: "NOBODY", status: "ACTIVE" } } } });
  assert.equal((await r.json()).ignored, "unknown subscription");
  assert.equal(gh.writes.length, 0);
});

test("welcome: Custom order with $0 paid launches once the customer has a live subscription", async () => {
  const gh = fakeGh({ "gh-pages:tacos-bryan/index.html": DEMO });
  const kv = fakeKv(); kv.m.set("order:ORDERC00001", "tacos-bryan");
  const sq = fakeSquare({ orders: { ORDERC00001: { ...CUSTOM_ORDER } }, subs: [{ id: "SUBC", status: "ACTIVE" }] });
  const r = await worker.fetch(new Request("https://x/welcome?orderId=ORDERC00001"), env(gh, kv, sq));
  assert.equal(r.status, 200, await r.clone().text());
  assert.ok(gh.files["gh-pages:tacos-bryan/index.html"].includes("lhwc:launched"));
});

test("welcome: Custom order nobody checked out (no customer / no subscription) does not launch", async () => {
  const gh = fakeGh({ "gh-pages:tacos-bryan/index.html": DEMO });
  const kv = fakeKv(); kv.m.set("order:ORDERC00002", "tacos-bryan"); kv.m.set("order:ORDERC00003", "tacos-bryan");
  let sq = fakeSquare({ orders: { ORDERC00002: { state: "DRAFT", metadata: { slug: "tacos-bryan", plan: "Custom" } } }, subs: [{ id: "S", status: "ACTIVE" }] });
  assert.equal((await worker.fetch(new Request("https://x/welcome?orderId=ORDERC00002"), env(gh, kv, sq))).status, 402);
  sq = fakeSquare({ orders: { ORDERC00003: { ...CUSTOM_ORDER } }, subs: [] });
  assert.equal((await worker.fetch(new Request("https://x/welcome?orderId=ORDERC00003"), env(gh, kv, sq))).status, 402);
  assert.equal(gh.writes.length, 0);
});

test("welcome: unpaid Starter order is still refused even if the customer has a subscription", async () => {
  const kv = fakeKv(); kv.m.set("order:ORDERS00001", "tacos-bryan");
  const sq = fakeSquare({ orders: { ORDERS00001: { state: "OPEN", customer_id: "CUSTS", metadata: { slug: "tacos-bryan", plan: "Starter" } } }, subs: [{ id: "S", status: "ACTIVE" }] });
  const r = await worker.fetch(new Request("https://x/welcome?orderId=ORDERS00001"), env(fakeGh({}), kv, sq));
  assert.equal(r.status, 402);
});
