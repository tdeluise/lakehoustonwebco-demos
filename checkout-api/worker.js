// Lake Houston Web Co checkout API (Cloudflare Worker).
//
// The demo's "Make it mine" button is a Stripe Payment Link for $29/month with
// ?client_reference_id=<slug>. After the owner pays:
//
//   Stripe ──webhook──► POST /stripe-webhook
//       checkout.session.completed   -> tag the subscription with the slug, set
//                                       "launched": true in that site's JSON (GitHub commit)
//       customer.subscription.deleted -> set "launched": false (back to an unlisted demo)
//   GitHub Action rebuilds the page   -> live in about 1-2 minutes
//
//   Owner's browser ──► lakehoustonwebco.com/welcome/?session_id=cs_...
//       GET /welcome?session_id=...   -> checks the payment with Stripe, makes sure the site
//                                       is launched, and returns a fresh private editor link
//
// Secrets (npx wrangler secret put ...):
//   STRIPE_KEY             restricted key: Checkout Sessions read, Subscriptions write
//   STRIPE_WEBHOOK_SECRET  whsec_... from the webhook endpoint
//   GITHUB_TOKEN           fine-grained, Contents read/write on this repo only
// Vars (wrangler.toml): GITHUB_REPO, GITHUB_BRANCH, ALLOWED_ORIGINS, SITE_BASE, EDITOR_URL
//
// Nothing about the customer (email, card, Stripe ids) is written to the public repo:
// only "launched": true/false on the site, and a SHA-256 of the editor key.

const SLUG_RE = /^[a-z0-9][a-z0-9-]{0,99}$/;
const KEYS_PATH = "_tools/edit_keys.json";

export default {
  async fetch(request, env) {
    try {
      return await route(request, env);
    } catch (err) {
      const status = err.status || 500;
      if (status === 500) console.error(err && err.stack ? err.stack : err);
      return json({ error: status === 500 ? "Something went wrong. Text Todd at (979) 355-0557." : err.message }, status,
        corsHeaders(request, env));
    }
  },
};

async function route(request, env) {
  const url = new URL(request.url);
  const store = env.__store || githubStore(env);
  const stripe = env.__stripe || stripeApi(env);

  if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: corsHeaders(request, env) });

  if (url.pathname === "/stripe-webhook" && request.method === "POST") {
    const raw = await request.text();
    await verifyStripeSignature(raw, request.headers.get("stripe-signature") || "", env.STRIPE_WEBHOOK_SECRET);
    const event = JSON.parse(raw);
    const obj = event.data && event.data.object || {};

    if (event.type === "checkout.session.completed") {
      const slug = obj.client_reference_id;
      if (!slug || !SLUG_RE.test(slug)) return json({ ignored: "no slug" });
      if (obj.payment_status !== "paid" && obj.payment_status !== "no_payment_required") return json({ ignored: "not paid" });
      if (obj.subscription) await stripe.post(`subscriptions/${obj.subscription}`, { "metadata[slug]": slug });
      const r = await setLaunched(store, slug, true);
      return json({ ok: true, slug, ...r });
    }
    if (event.type === "customer.subscription.deleted") {
      const slug = obj.metadata && obj.metadata.slug;
      if (!slug || !SLUG_RE.test(slug)) return json({ ignored: "no slug" });
      const r = await setLaunched(store, slug, false);
      return json({ ok: true, slug, ...r });
    }
    return json({ ignored: event.type });
  }

  if (url.pathname === "/welcome" && request.method === "GET") {
    const sid = url.searchParams.get("session_id") || "";
    if (!/^cs_[A-Za-z0-9_]{10,200}$/.test(sid)) throw httpError(400, "Missing or bad session_id.");
    const s = await stripe.get(`checkout/sessions/${sid}`);
    const slug = s.client_reference_id;
    if (!slug || !SLUG_RE.test(slug)) throw httpError(404, "This payment isn't linked to a website. Text Todd at (979) 355-0557.");
    if (s.payment_status !== "paid" && s.payment_status !== "no_payment_required") throw httpError(402, "Payment isn't finished yet.");
    const site = await setLaunched(store, slug, true); // in case the webhook hasn't arrived yet
    let editor = null;
    if (site.kind === "sites") editor = await newEditLink(store, slug, `stripe ${sid.slice(-10)}`, env);
    const base = env.SITE_BASE || "https://lakehoustonwebco.com/";
    return json({ name: site.name, slug, url: `${base}${slug}/`, editor }, 200, corsHeaders(request, env));
  }

  return json({ error: "Not found" }, 404);
}

// Flip "launched" on whichever spec holds this slug. Returns {kind, name, changed}.
export async function setLaunched(store, slug, on) {
  for (const kind of ["sites", "pro"]) {
    const path = `_tools/${kind}/${slug}.json`;
    const f = await store.get(path);
    if (!f) continue;
    const d = JSON.parse(f.text);
    if (Boolean(d.launched) === on) return { kind, name: d.name, changed: false };
    if (on) d.launched = true; else delete d.launched;
    const indent = /^\{\r?\n {2}"/.test(f.text) ? 2 : 1; // keep each file's own style
    const tail = f.text.endsWith("\n") ? "\n" : "";
    await store.put(path, utf8ToBase64(JSON.stringify(d, null, indent) + tail), f.sha,
      `${on ? "Launch" : "Unlaunch"} ${slug} (${on ? "subscription started" : "subscription ended"})`);
    return { kind, name: d.name, changed: true };
  }
  throw httpError(404, `No site called ${slug}.`);
}

// Same format as _tools/new_edit_link.py: only the key's SHA-256 is stored. Any earlier
// link made by this checkout for the same session is replaced, so only the newest works.
export async function newEditLink(store, slug, label, env) {
  const key = randomKey();
  const hash = await sha256Hex(key);
  for (let attempt = 0; attempt < 3; attempt++) {
    const f = await store.get(KEYS_PATH);
    const keys = f ? JSON.parse(f.text) : {};
    for (const [h, v] of Object.entries(keys)) if (v.slug === slug && v.label === label) delete keys[h];
    keys[hash] = { slug, label, created: new Date().toISOString().slice(0, 10) };
    const sorted = Object.fromEntries(Object.entries(keys).sort(([a], [b]) => (a < b ? -1 : 1)));
    try {
      await store.put(KEYS_PATH, utf8ToBase64(JSON.stringify(sorted, null, 2) + "\n"), f && f.sha, `Edit link for ${slug} (checkout)`);
      return `${env.EDITOR_URL || "https://lakehoustonwebco.com/editor/"}#k=${key}`;
    } catch (err) {
      if (err.status !== 409) throw err; // someone else wrote the file; read again and retry
    }
  }
  throw httpError(503, "Busy, try again in a minute.");
}

// ---------- Stripe ----------

export async function verifyStripeSignature(payload, header, secret, toleranceSec = 300, now = Date.now()) {
  if (!secret) throw httpError(500, "STRIPE_WEBHOOK_SECRET is not set");
  const parts = Object.fromEntries(header.split(",").map((p) => p.split("=")).filter((p) => p.length === 2 && p[0] === "t"));
  const sigs = header.split(",").filter((p) => p.startsWith("v1=")).map((p) => p.slice(3));
  const t = Number(parts.t);
  if (!t || !sigs.length) throw httpError(400, "Bad signature header");
  if (Math.abs(now / 1000 - t) > toleranceSec) throw httpError(400, "Signature too old");
  const key = await crypto.subtle.importKey("raw", new TextEncoder().encode(secret), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const mac = new Uint8Array(await crypto.subtle.sign("HMAC", key, new TextEncoder().encode(`${t}.${payload}`)));
  const expected = [...mac].map((b) => b.toString(16).padStart(2, "0")).join("");
  if (!sigs.some((s) => timingSafeEqual(s, expected))) throw httpError(400, "Bad signature");
}

function timingSafeEqual(a, b) {
  if (a.length !== b.length) return false;
  let r = 0;
  for (let i = 0; i < a.length; i++) r |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return r === 0;
}

function stripeApi(env) {
  const headers = () => {
    if (!env.STRIPE_KEY) throw new Error("STRIPE_KEY is not set");
    return { authorization: `Bearer ${env.STRIPE_KEY}` };
  };
  return {
    async get(path) {
      const r = await fetch(`https://api.stripe.com/v1/${path}`, { headers: headers() });
      if (r.status === 404) throw httpError(404, "Payment not found.");
      if (!r.ok) throw new Error(`Stripe GET ${path}: ${r.status} ${await r.text()}`);
      return r.json();
    },
    async post(path, form) {
      const r = await fetch(`https://api.stripe.com/v1/${path}`, {
        method: "POST", headers: { ...headers(), "content-type": "application/x-www-form-urlencoded" }, body: new URLSearchParams(form),
      });
      if (!r.ok) throw new Error(`Stripe POST ${path}: ${r.status} ${await r.text()}`);
      return r.json();
    },
  };
}

// ---------- GitHub ----------

function githubStore(env) {
  const repo = env.GITHUB_REPO;
  const branch = env.GITHUB_BRANCH || "main";
  const api = (path) => `https://api.github.com/repos/${repo}/contents/${path.split("/").map(encodeURIComponent).join("/")}`;
  const headers = () => {
    if (!env.GITHUB_TOKEN || !repo) throw new Error("GITHUB_TOKEN and GITHUB_REPO must be set");
    return { authorization: `Bearer ${env.GITHUB_TOKEN}`, accept: "application/vnd.github+json",
      "user-agent": "lhwc-checkout-worker", "x-github-api-version": "2022-11-28" };
  };
  return {
    async get(path) {
      const r = await fetch(`${api(path)}?ref=${encodeURIComponent(branch)}`, { headers: headers() });
      if (r.status === 404) return null;
      if (!r.ok) throw new Error(`GitHub GET ${path}: ${r.status} ${await r.text()}`);
      const j = await r.json();
      return { text: base64ToUtf8(j.content), sha: j.sha };
    },
    async put(path, contentBase64, sha, message) {
      const body = { message, content: contentBase64, branch };
      if (sha) body.sha = sha;
      const r = await fetch(api(path), { method: "PUT", headers: { ...headers(), "content-type": "application/json" }, body: JSON.stringify(body) });
      if (r.status === 409 || r.status === 422) throw httpError(409, "Changed somewhere else, try again.");
      if (!r.ok) throw new Error(`GitHub PUT ${path}: ${r.status} ${await r.text()}`);
      return (await r.json()).content.sha;
    },
  };
}

// ---------- helpers ----------

function corsHeaders(request, env) {
  const origin = request.headers.get("origin") || "";
  const allowed = String(env.ALLOWED_ORIGINS || "").split(",").map((s) => s.trim()).filter(Boolean);
  return allowed.includes(origin)
    ? { "access-control-allow-origin": origin, "access-control-allow-methods": "GET, OPTIONS", vary: "origin" }
    : {};
}

function json(obj, status = 200, extra = {}) {
  return new Response(JSON.stringify(obj), { status, headers: { "content-type": "application/json", ...extra } });
}

function httpError(status, message) {
  const err = new Error(message);
  err.status = status;
  return err;
}

async function sha256Hex(s) {
  const d = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s));
  return [...new Uint8Array(d)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

function randomKey() {
  const b = crypto.getRandomValues(new Uint8Array(24));
  return btoa(String.fromCharCode(...b)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

function utf8ToBase64(s) {
  const bytes = new TextEncoder().encode(s);
  let bin = "";
  for (let i = 0; i < bytes.length; i += 0x8000) bin += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  return btoa(bin);
}

function base64ToUtf8(b64) {
  const bin = atob(b64.replace(/\n/g, ""));
  return new TextDecoder().decode(Uint8Array.from(bin, (c) => c.charCodeAt(0)));
}
