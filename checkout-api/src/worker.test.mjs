// Run from the repo root: node --test checkout-api/src/worker.test.mjs
import test from "node:test";
import assert from "node:assert/strict";
import crypto from "node:crypto";
import worker, {
  verifySquareSignature, squareSignature, launchAction, extractSlug, resolveSlug,
  paymentLinkBody, setLaunchedFlag, editorKey, isSquareCheckoutUrl,
} from "./worker.js";

const SECRET = "test-signature-key";
const NOTE_URL = "https://checkout.example/webhook";

function memoryStore(files) {
  const commits = [];
  let n = 0;
  return {
    files,
    commits,
    async get(p) {
      return p in files ? { text: Buffer.from(files[p].b64, "base64").toString("utf8"), sha: files[p].sha } : null;
    },
    async put(p, b64, sha, message) {
      if (sha && files[p] && files[p].sha !== sha) {
        const err = new Error("conflict");
        err.status = 409;
        throw err;
      }
      files[p] = { b64, sha: `sha${++n}` };
      commits.push({ path: p, message });
      return files[p].sha;
    },
  };
}

function enc(text) {
  return Buffer.from(text, "utf8").toString("base64");
}

function siteFile(obj) {
  return { b64: enc(JSON.stringify(obj, null, 2) + "\n"), sha: "s1" };
}

function envWith(store, fetchImpl, extra = {}) {
  return {
    __store: store,
    __fetch: fetchImpl,
    SQUARE_WEBHOOK_SIGNATURE_KEY: SECRET,
    SQUARE_NOTIFICATION_URL: NOTE_URL,
    SQUARE_ACCESS_TOKEN: "test-token",
    SQUARE_LOCATION_ID: "LOC123",
    SQUARE_PLAN_VARIATION_ID: "PLANVAR123",
    SQUARE_ENV: "sandbox",
    WELCOME_URL: "https://lakehoustonwebco.com/welcome/",
    EDITOR_URL: "https://lakehoustonwebco.com/editor/",
    ALLOWED_ORIGINS: "https://lakehoustonwebco.com",
    ...extra,
  };
}

async function signed(body, key = SECRET, url = NOTE_URL) {
  const raw = typeof body === "string" ? body : JSON.stringify(body);
  const sig = crypto.createHmac("sha256", key).update(url + raw).digest("base64");
  return { raw, sig };
}

test("signature matches HMAC-SHA256 of notification URL plus raw body", async () => {
  const raw = '{"type":"subscription.created"}';
  const expected = crypto.createHmac("sha256", SECRET).update(NOTE_URL + raw).digest("base64");
  assert.equal(await squareSignature(SECRET, NOTE_URL, raw), expected);
  assert.equal(await verifySquareSignature(SECRET, NOTE_URL, raw, expected), true);
  assert.equal(await verifySquareSignature(SECRET, NOTE_URL, raw, expected.slice(0, -1) + "A"), false);
  assert.equal(await verifySquareSignature(SECRET, NOTE_URL + "/", raw, expected), false);
  assert.equal(await verifySquareSignature("", NOTE_URL, raw, expected), false);
});

test("launch and revert decisions", () => {
  assert.equal(launchAction({ type: "subscription.created", data: { object: { subscription: { status: "ACTIVE" } } } }), "launch");
  assert.equal(launchAction({ type: "subscription.updated", data: { object: { subscription: { status: "CANCELED" } } } }), "demo");
  assert.equal(launchAction({ type: "subscription.updated", data: { object: { subscription: { status: "DEACTIVATED" } } } }), "demo");
  assert.equal(launchAction({ type: "subscription.updated", data: { object: { subscription: { status: "ACTIVE" } } } }), "ignore");
  assert.equal(launchAction({ type: "payment.updated", data: { object: { payment: { status: "COMPLETED" } } } }), "launch");
  assert.equal(launchAction({ type: "payment.created", data: { object: { payment: { status: "COMPLETED" } } } }), "launch");
  assert.equal(launchAction({ type: "payment.updated", data: { object: { payment: { status: "FAILED" } } } }), "ignore");
  assert.equal(launchAction({ type: "customer.created" }), "ignore");
});

test("slug comes from metadata, a short reference id, or the payment note", () => {
  assert.equal(extractSlug({ metadata: { slug: "mi-pueblo" } }), "mi-pueblo");
  assert.equal(extractSlug({ reference_id: "short-slug" }), "short-slug");
  assert.equal(extractSlug({ note: "slug:tacos-el-rey" }), "tacos-el-rey");
  assert.equal(extractSlug({ reference_id: "NOT A SLUG" }), "");
  assert.equal(extractSlug({}), "");
});

test("payment link carries the plan variation, $29, and the slug", () => {
  const short = paymentLinkBody({
    slug: "mi-pueblo",
    name: "Mi Pueblo",
    locationId: "LOC",
    planVariationId: "VAR",
    redirectUrl: "https://lakehoustonwebco.com/welcome/?slug=mi-pueblo&t=abc",
    idempotencyKey: "lhwc-test",
  });
  assert.equal(short.checkout_options.subscription_plan_id, "VAR");
  assert.equal(short.order.line_items[0].base_price_money.amount, 2900);
  assert.equal(short.order.line_items[0].base_price_money.currency, "USD");
  assert.equal(short.order.metadata.slug, "mi-pueblo");
  assert.equal(short.order.reference_id, "mi-pueblo");
  assert.equal(short.payment_note, "slug:mi-pueblo");
  assert.equal(short.checkout_options.ask_for_shipping_address, false);
  const long = "a".repeat(41);
  const big = paymentLinkBody({ slug: long, name: "N", locationId: "L", planVariationId: "V", redirectUrl: "https://x", idempotencyKey: "k" });
  assert.equal(big.order.reference_id, undefined);
  assert.equal(big.order.metadata.slug, long);
  assert.equal(isSquareCheckoutUrl("https://square.link/u/abc"), true);
  assert.equal(isSquareCheckoutUrl("https://evil.example/square.link"), false);
  assert.equal(isSquareCheckoutUrl("http://square.link/u/abc"), false);
});

test("launched flag is inserted and replaced without breaking JSON", () => {
  const original = '{\n  "slug": "mi-pueblo",\n  "name": "Mi Pueblo"\n}\n';
  const on = setLaunchedFlag(original, true);
  assert.equal(JSON.parse(on).launched, true);
  assert.equal(JSON.parse(on).name, "Mi Pueblo");
  const off = setLaunchedFlag(on, false);
  assert.equal(JSON.parse(off).launched, false);
  assert.match(off, /"launched": false/);
});

test("webhook launches from subscription.created via the order template", async () => {
  const slug = "mi-pueblo";
  const store = memoryStore({ [`_tools/sites/${slug}.json`]: siteFile({ slug, name: "Mi Pueblo", phone: "(979) 555-0100" }) });
  const fetches = [];
  const fetchImpl = async (url) => {
    fetches.push(url);
    if (String(url).includes("/v2/orders/ORDER1")) {
      return new Response(JSON.stringify({ order: { metadata: { slug }, reference_id: slug } }), { status: 200 });
    }
    throw new Error("unexpected " + url);
  };
  const event = {
    type: "subscription.created",
    event_id: "evt_1",
    data: { object: { subscription: { id: "sub_1", status: "ACTIVE", order_template_id: "ORDER1" } } },
  };
  const { raw, sig } = await signed(event);
  const res = await worker.fetch(new Request("https://checkout.example/webhook", {
    method: "POST",
    headers: { "x-square-hmacsha256-signature": sig },
    body: raw,
  }), envWith(store, fetchImpl));
  assert.equal(res.status, 200);
  const saved = JSON.parse(Buffer.from(store.files[`_tools/sites/${slug}.json`].b64, "base64").toString("utf8"));
  assert.equal(saved.launched, true);
  assert.equal(saved.name, "Mi Pueblo");
  const keys = JSON.parse(Buffer.from(store.files["_tools/edit_keys.json"].b64, "base64").toString("utf8"));
  const editor = await editorKey(SECRET, slug);
  const hash = crypto.createHash("sha256").update(editor).digest("hex");
  assert.equal(keys[hash].slug, slug);
  assert.equal(Object.values(keys).some((v) => JSON.stringify(v).includes(editor)), false);
  assert.match(store.commits.map((c) => c.message).join("\n"), /Launch mi-pueblo/);
});

test("bad signature is rejected and a cancel returns the site to a demo", async () => {
  const slug = "mi-pueblo";
  const store = memoryStore({
    [`_tools/pro/${slug}.json`]: siteFile({ slug, name: "Mi Pueblo", launched: true }),
  });
  const bad = await worker.fetch(new Request("https://checkout.example/webhook", {
    method: "POST",
    headers: { "x-square-hmacsha256-signature": "aaaa" },
    body: "{}",
  }), envWith(store, async () => { throw new Error("no fetch"); }));
  assert.equal(bad.status, 403);

  const event = {
    type: "subscription.updated",
    data: { object: { subscription: { status: "CANCELED", note: `slug:${slug}` } } },
  };
  const { raw, sig } = await signed(event);
  const res = await worker.fetch(new Request("https://checkout.example/webhook", {
    method: "POST",
    headers: { "x-square-hmacsha256-signature": sig },
    body: raw,
  }), envWith(store, async () => { throw new Error("no fetch"); }));
  assert.equal(res.status, 200);
  const saved = JSON.parse(Buffer.from(store.files[`_tools/pro/${slug}.json`].b64, "base64").toString("utf8"));
  assert.equal(saved.launched, false);
});

test("completed payment launches; a failed payment does not", async () => {
  const slug = "tacos-el-rey";
  const store = memoryStore({ [`_tools/sites/${slug}.json`]: siteFile({ slug, name: "Tacos El Rey" }) });
  async function post(event) {
    const { raw, sig } = await signed(event);
    return worker.fetch(new Request("https://checkout.example/webhook", {
      method: "POST",
      headers: { "x-square-hmacsha256-signature": sig },
      body: raw,
    }), envWith(store, async () => { throw new Error("no fetch"); }));
  }
  const failed = await post({ type: "payment.updated", data: { object: { payment: { status: "FAILED", note: `slug:${slug}` } } } });
  assert.equal(failed.status, 200);
  assert.equal((await failed.json()).ignored, true);
  assert.equal(store.commits.length, 0);
  const ok = await post({ type: "payment.updated", data: { object: { payment: { status: "COMPLETED", note: `slug:${slug}` } } } });
  assert.equal(ok.status, 200);
  const saved = JSON.parse(Buffer.from(store.files[`_tools/sites/${slug}.json`].b64, "base64").toString("utf8"));
  assert.equal(saved.launched, true);
});

test("checkout redirects to Square and falls back to sms when unconfigured", async () => {
  let posted = null;
  const fetchImpl = async (url, init) => {
    posted = JSON.parse(init.body);
    return new Response(JSON.stringify({ payment_link: { url: "https://square.link/u/abc" } }), { status: 200 });
  };
  const res = await worker.fetch(new Request("https://checkout.example/checkout?slug=mi-pueblo&name=Mi%20Pueblo"), envWith(memoryStore({}), fetchImpl));
  assert.equal(res.status, 302);
  assert.equal(res.headers.get("location"), "https://square.link/u/abc");
  assert.equal(posted.order.metadata.slug, "mi-pueblo");
  assert.equal(posted.checkout_options.subscription_plan_id, "PLANVAR123");
  assert.match(posted.checkout_options.redirect_url, /^https:\/\/lakehoustonwebco\.com\/welcome\/\?slug=mi-pueblo&t=/);

  const sms = await worker.fetch(
    new Request("https://checkout.example/checkout?slug=mi-pueblo&name=Mi%20Pueblo"),
    envWith(memoryStore({}), fetchImpl, { SQUARE_ACCESS_TOKEN: "" }),
  );
  assert.equal(sms.status, 200);
  const html = await sms.text();
  assert.match(html, /sms:\+19793550557\?body=/);
  assert.match(html, /mi-pueblo/);
});

test("welcome page shows the editor link only with the payer token", async () => {
  const slug = "mi-pueblo";
  const store = memoryStore({ [`_tools/sites/${slug}.json`]: siteFile({ slug, name: "Mi Pueblo", launched: true }) });
  const env = envWith(store, async () => { throw new Error("no fetch"); });
  const key = await editorKey(SECRET, slug);
  const tokenMac = crypto.createHmac("sha256", SECRET).update(`lhwc-welcome-v1:${slug}`).digest();
  const token = tokenMac.toString("base64").replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/g, "").slice(0, 32);
  const denied = await worker.fetch(new Request(`https://checkout.example/api/welcome?slug=${slug}&t=nope`), env);
  assert.equal(denied.status, 403);
  const ok = await worker.fetch(new Request(`https://checkout.example/api/welcome?slug=${slug}&t=${token}`, {
    headers: { origin: "https://lakehoustonwebco.com" },
  }), env);
  assert.equal(ok.status, 200);
  assert.equal(ok.headers.get("access-control-allow-origin"), "https://lakehoustonwebco.com");
  const body = await ok.json();
  assert.equal(body.pending, false);
  assert.equal(body.editor_url, `https://lakehoustonwebco.com/editor/#k=${key}`);
  assert.match(key, /^[A-Za-z0-9_-]{20,100}$/);
});

test("resolveSlug reads the order when the event itself has no slug", async () => {
  const env = envWith(memoryStore({}), async () => new Response(JSON.stringify({
    order: { metadata: { slug: "la-panaderia" } },
  }), { status: 200 }));
  const slug = await resolveSlug({
    type: "subscription.created",
    data: { object: { subscription: { order_template_id: "ORD9" } } },
  }, env);
  assert.equal(slug, "la-panaderia");
});
