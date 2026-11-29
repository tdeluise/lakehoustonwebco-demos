// Lake Houston Web Co — Square checkout (Cloudflare Worker, no dependencies).
//
// The "Make it mine" button points here once SQUARE_CHECKOUT_URL is set:
//   GET /checkout?slug=<slug>&name=<business>
// That creates a Square payment link for the $29/month subscription plan
// variation, with the slug on the order (metadata, payment note, and
// reference_id when the slug fits), then redirects the buyer to Square.
//
// Square posts events to POST /webhook. The signature is
// HMAC-SHA256(notification URL + raw body, signature key), base64,
// in x-square-hmacsha256-signature. The notification URL must match Square
// byte for byte.
//
// subscription.created, and a payment whose status is COMPLETED, set
// "launched": true on that slug's JSON and add the owner's editor key.
// subscription.updated with status CANCELED or DEACTIVATED sets launched false.
// The GitHub Action on main rebuilds the page.
//
// Secrets, set with `npx wrangler secret put`, never committed:
//   SQUARE_ACCESS_TOKEN
//   SQUARE_WEBHOOK_SIGNATURE_KEY
//   GITHUB_TOKEN

const PRICE_CENTS = 2900;
const SITE_JSON = (slug) => [`_tools/sites/${slug}.json`, `_tools/pro/${slug}.json`];
const KEYS_PATH = "_tools/edit_keys.json";
const SQUARE_HOSTS = ["square.link", "square.site", "squareup.com", "squareupsandbox.com"];

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (request.method === "OPTIONS") {
      return new Response(null, { status: 204, headers: cors(request, env) });
    }
    try {
      if (url.pathname === "/" || url.pathname === "/health") return json({ ok: true });
      if (url.pathname === "/checkout" && request.method === "GET") return await handleCheckout(url, env);
      if (url.pathname === "/api/welcome" && request.method === "GET") return await handleWelcome(url, request, env);
      if (url.pathname === "/webhook" && request.method === "POST") return await handleWebhook(request, env);
      return json({ error: "Not found" }, 404);
    } catch (err) {
      const status = err.status || 500;
      if (status === 500) console.error(err && err.stack ? err.stack : err);
      return json({ error: status === 500 ? "Something went wrong." : err.message }, status);
    }
  },
};

// ---------- Square signature ----------

export async function squareSignature(signatureKey, notificationUrl, rawBody) {
  const mac = await hmacBytes(signatureKey, notificationUrl + rawBody);
  return base64(mac);
}

export async function verifySquareSignature(signatureKey, notificationUrl, rawBody, header) {
  if (!signatureKey || !notificationUrl || !header) return false;
  const expected = await squareSignature(signatureKey, notificationUrl, rawBody);
  return safeEqual(expected, String(header).trim());
}

// ---------- what an event should do ----------

const CANCEL_STATUS = /^(CANCELED|CANCELLED|DEACTIVATED)$/i;

export function launchAction(event) {
  const type = String(event && event.type || "");
  const sub = event && event.data && event.data.object && event.data.object.subscription;
  const pay = event && event.data && event.data.object && event.data.object.payment;
  if (type === "subscription.created") {
    if (sub && CANCEL_STATUS.test(sub.status || "")) return "demo";
    return "launch";
  }
  if (type === "subscription.updated" || type === "subscription.canceled" || type === "subscription.deactivated") {
    const status = (sub && sub.status) || (type === "subscription.canceled" ? "CANCELED" : type === "subscription.deactivated" ? "DEACTIVATED" : "");
    if (CANCEL_STATUS.test(status)) return "demo";
    return "ignore";
  }
  if (type === "payment.updated" || type === "payment.created") {
    if (pay && pay.status === "COMPLETED") return "launch";
    return "ignore";
  }
  return "ignore";
}

export function extractSlug(obj) {
  if (!obj || typeof obj !== "object") return "";
  const meta = obj.metadata;
  if (meta && validSlug(meta.slug)) return meta.slug;
  if (validSlug(obj.reference_id)) return obj.reference_id;
  const note = obj.note || obj.payment_note || "";
  const m = String(note).match(/(?:^|\s)slug:([a-z0-9-]{1,80})\b/);
  if (m && validSlug(m[1])) return m[1];
  return "";
}

function eventObjects(event) {
  const obj = (event && event.data && event.data.object) || {};
  const out = [];
  for (const key of ["subscription", "payment", "order", "invoice"]) {
    if (obj[key] && typeof obj[key] === "object") out.push(obj[key]);
  }
  return out;
}

export async function resolveSlug(event, env) {
  for (const obj of eventObjects(event)) {
    const slug = extractSlug(obj);
    if (slug) return slug;
  }
  const ids = [];
  for (const obj of eventObjects(event)) {
    if (obj.order_template_id) ids.push(obj.order_template_id);
    if (obj.order_id) ids.push(obj.order_id);
  }
  for (const id of ids) {
    if (!/^[A-Za-z0-9_-]{1,80}$/.test(id)) continue;
    const found = await square(env, "GET", `/v2/orders/${encodeURIComponent(id)}`);
    const slug = extractSlug(found && found.order);
    if (slug) return slug;
  }
  return "";
}

export function paymentLinkBody({ slug, name, locationId, planVariationId, redirectUrl, idempotencyKey }) {
  const clean = String(name || slug).replace(/[\u0000-\u001f]/g, "").trim().slice(0, 120) || slug;
  const order = {
    location_id: locationId,
    metadata: { slug },
    line_items: [{
      quantity: "1",
      name: `Website subscription for ${clean}`.slice(0, 150),
      base_price_money: { amount: PRICE_CENTS, currency: "USD" },
      note: `slug:${slug}`,
    }],
  };
  // Square reference_id holds 40 characters. Longer slugs stay in metadata and the payment note.
  if (slug.length <= 40) order.reference_id = slug;
  return {
    idempotency_key: idempotencyKey,
    description: `Website for ${clean}`.slice(0, 300),
    order,
    checkout_options: {
      subscription_plan_id: planVariationId,
      redirect_url: redirectUrl,
      ask_for_shipping_address: false,
    },
    payment_note: `slug:${slug}`,
  };
}

export function setLaunchedFlag(text, launched) {
  const flag = launched ? "true" : "false";
  if (/"launched"\s*:/.test(text)) {
    const next = text.replace(/"launched"\s*:\s*(?:true|false)/, `"launched": ${flag}`);
    JSON.parse(next);
    return next;
  }
  const at = text.indexOf("{");
  if (at < 0) throw httpError(500, "Business file is not JSON.");
  const next = text.slice(0, at + 1) + `\n  "launched": ${flag},` + text.slice(at + 1);
  JSON.parse(next);
  return next;
}

export function validSlug(s) {
  return typeof s === "string" && /^[a-z0-9-]{1,80}$/.test(s);
}

// ---------- routes ----------

async function handleWebhook(request, env) {
  const raw = await request.text();
  const header = request.headers.get("x-square-hmacsha256-signature");
  const ok = await verifySquareSignature(env.SQUARE_WEBHOOK_SIGNATURE_KEY, env.SQUARE_NOTIFICATION_URL, raw, header);
  if (!ok) return json({ error: "Invalid signature" }, 403);
  let event;
  try {
    event = JSON.parse(raw);
  } catch {
    return json({ error: "Bad payload" }, 400);
  }
  const action = launchAction(event);
  if (action === "ignore") return json({ ok: true, ignored: true });
  const slug = await resolveSlug(event, env);
  if (!validSlug(slug)) return json({ error: "No business slug on this event." }, 500);
  console.log(action, event.type, slug);
  const store = env.__store || githubStore(env);
  if (action === "launch") {
    await setLaunched(store, slug, true);
    await ensureEditorKey(store, env, slug);
  } else {
    await setLaunched(store, slug, false);
  }
  return json({ ok: true });
}

async function handleCheckout(url, env) {
  const slug = url.searchParams.get("slug") || "";
  const name = cleanName(url.searchParams.get("name") || "", slug);
  if (!validSlug(slug)) return json({ error: "Unknown business." }, 400);
  if (!configured(env)) return smsPage(slug, name);
  const token = await welcomeToken(env.SQUARE_WEBHOOK_SIGNATURE_KEY, slug);
  const day = new Date().toISOString().slice(0, 10).replace(/-/g, "");
  const idem = ("lhwc-" + (await sha256Hex(`${slug}|${env.SQUARE_PLAN_VARIATION_ID}|${day}`))).slice(0, 45);
  const body = paymentLinkBody({
    slug,
    name,
    locationId: env.SQUARE_LOCATION_ID,
    planVariationId: env.SQUARE_PLAN_VARIATION_ID,
    redirectUrl: welcomeRedirect(env, slug, token),
    idempotencyKey: idem,
  });
  const created = await square(env, "POST", "/v2/online-checkout/payment-links", body);
  const link = created && created.payment_link && created.payment_link.url;
  if (!isSquareCheckoutUrl(link)) throw httpError(502, "Square did not return a checkout link.");
  return Response.redirect(link, 302);
}

async function handleWelcome(url, request, env) {
  const slug = url.searchParams.get("slug") || "";
  const token = url.searchParams.get("t") || "";
  if (!validSlug(slug) || !env.SQUARE_WEBHOOK_SIGNATURE_KEY) return json({ error: "Not available." }, 403, cors(request, env));
  const expected = await welcomeToken(env.SQUARE_WEBHOOK_SIGNATURE_KEY, slug);
  if (!safeEqual(expected, token)) return json({ error: "This welcome link is not valid." }, 403, cors(request, env));
  const store = env.__store || githubStore(env);
  const found = await findSite(store, slug);
  if (!found) return json({ ok: true, pending: true }, 200, cors(request, env));
  let data;
  try {
    data = JSON.parse(found.file.text);
  } catch {
    return json({ ok: true, pending: true }, 200, cors(request, env));
  }
  if (!data.launched) return json({ ok: true, pending: true, name: data.name || "" }, 200, cors(request, env));
  await ensureEditorKey(store, env, slug);
  const key = await editorKey(env.SQUARE_WEBHOOK_SIGNATURE_KEY, slug);
  const editor = (env.EDITOR_URL || "https://lakehoustonwebco.com/editor/").replace(/\/?$/, "/");
  return json({ ok: true, pending: false, name: data.name || "", editor_url: `${editor}#k=${key}` }, 200, cors(request, env));
}

function configured(env) {
  return Boolean(env.SQUARE_ACCESS_TOKEN && env.SQUARE_LOCATION_ID && env.SQUARE_PLAN_VARIATION_ID && env.SQUARE_WEBHOOK_SIGNATURE_KEY);
}

function welcomeRedirect(env, slug, token) {
  const u = new URL(env.WELCOME_URL || "https://lakehoustonwebco.com/welcome/");
  u.searchParams.set("slug", slug);
  u.searchParams.set("t", token);
  return u.toString();
}

function smsPage(slug, name) {
  const body = `I want to keep the website you made for ${name} (${slug}).`;
  const href = `sms:+19793550557?body=${encodeURIComponent(body)}`;
  const safeName = escapeHtml(name);
  const html = `<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Keep this website</title>
<body style="font:1.05rem/1.5 system-ui,sans-serif;margin:2rem;color:#0d2b2f">
<p>Checkout isn't configured yet.</p>
<p><a href="${escapeHtml(href)}">Text Todd about ${safeName}</a></p>
</body></html>`;
  return new Response(html, { status: 200, headers: { "content-type": "text/html; charset=utf-8" } });
}

// ---------- GitHub writes ----------

async function findSite(store, slug) {
  for (const path of SITE_JSON(slug)) {
    const file = await store.get(path);
    if (file) return { path, file };
  }
  return null;
}

async function setLaunched(store, slug, launched) {
  const found = await findSite(store, slug);
  if (!found) throw httpError(500, "No business file for this slug.");
  if (launchedFlag(found.file.text) === launched) return;
  const text = setLaunchedFlag(found.file.text, launched);
  const message = launched ? `Launch ${slug}` : `Return ${slug} to demo`;
  await store.put(found.path, utf8ToBase64(text), found.file.sha, message);
}

function launchedFlag(text) {
  const m = text.match(/"launched"\s*:\s*(true|false)/);
  if (!m) return null;
  return m[1] === "true";
}

async function ensureEditorKey(store, env, slug) {
  const key = await editorKey(env.SQUARE_WEBHOOK_SIGNATURE_KEY, slug);
  const hash = await sha256Hex(key);
  const file = await store.get(KEYS_PATH);
  const map = file ? JSON.parse(file.text) : {};
  if (map[hash] && map[hash].slug === slug) return;
  map[hash] = { slug, label: "Owner", created: new Date().toISOString().slice(0, 10) };
  const ordered = {};
  for (const k of Object.keys(map).sort()) ordered[k] = map[k];
  const text = JSON.stringify(ordered, null, 2) + "\n";
  await store.put(KEYS_PATH, utf8ToBase64(text), file && file.sha, `Editor link for ${slug}`);
}

export async function editorKey(secret, slug) {
  const mac = await hmacBytes(secret, `lhwc-editor-v1:${slug}`);
  return base64url(mac).slice(0, 32);
}

async function welcomeToken(secret, slug) {
  const mac = await hmacBytes(secret, `lhwc-welcome-v1:${slug}`);
  return base64url(mac).slice(0, 32);
}

// ---------- Square HTTP ----------

async function square(env, method, path, body) {
  const base = env.SQUARE_ENV === "sandbox"
    ? "https://connect.squareupsandbox.com"
    : (env.SQUARE_API_BASE || "https://connect.squareup.com");
  const doFetch = env.__fetch || fetch;
  const res = await doFetch(base + path, {
    method,
    headers: {
      authorization: `Bearer ${env.SQUARE_ACCESS_TOKEN || ""}`,
      "content-type": "application/json",
      "square-version": env.SQUARE_VERSION || "2026-11-18",
    },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const text = await res.text();
  if (!res.ok) throw httpError(502, "Square could not complete that request.");
  return text ? JSON.parse(text) : {};
}

export function isSquareCheckoutUrl(url) {
  try {
    const u = new URL(url);
    if (u.protocol !== "https:") return false;
    return SQUARE_HOSTS.some((h) => u.hostname === h || u.hostname.endsWith("." + h));
  } catch {
    return false;
  }
}

// ---------- GitHub contents store ----------

function githubStore(env) {
  const repo = env.GITHUB_REPO;
  const branch = env.GITHUB_BRANCH || "main";
  if (!env.GITHUB_TOKEN || !repo) throw httpError(500, "GitHub is not configured.");
  const api = (path) => `https://api.github.com/repos/${repo}/contents/${path.split("/").map(encodeURIComponent).join("/")}`;
  const headers = {
    authorization: `Bearer ${env.GITHUB_TOKEN}`,
    accept: "application/vnd.github+json",
    "user-agent": "lhwc-checkout",
    "x-github-api-version": "2022-11-28",
  };
  const doFetch = env.__fetch || fetch;
  return {
    async get(path) {
      const r = await doFetch(`${api(path)}?ref=${encodeURIComponent(branch)}`, { headers });
      if (r.status === 404) return null;
      if (!r.ok) throw httpError(502, "Could not read the business file.");
      const j = await r.json();
      return { text: base64ToUtf8(j.content), sha: j.sha };
    },
    async put(path, contentBase64, sha, message) {
      const payload = { message, content: contentBase64, branch };
      if (sha) payload.sha = sha;
      const r = await doFetch(api(path), {
        method: "PUT",
        headers: { ...headers, "content-type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!r.ok) throw httpError(502, "Could not save the business file.");
      return (await r.json()).content.sha;
    },
  };
}

// ---------- helpers ----------

function cleanName(name, slug) {
  const s = String(name || "").replace(/[\u0000-\u001f]/g, "").replace(/\s+/g, " ").trim().slice(0, 120);
  return s || slug;
}

function cors(request, env) {
  const origin = (request && request.headers && request.headers.get("origin")) || "";
  const allowed = String(env.ALLOWED_ORIGINS || "https://lakehoustonwebco.com,https://www.lakehoustonwebco.com")
    .split(",").map((s) => s.trim()).filter(Boolean);
  const h = {
    "access-control-allow-methods": "GET, POST, OPTIONS",
    "access-control-allow-headers": "content-type",
    "access-control-max-age": "86400",
    vary: "origin",
  };
  if (origin && allowed.includes(origin)) h["access-control-allow-origin"] = origin;
  return h;
}

function json(obj, status = 200, extra = {}) {
  return new Response(JSON.stringify(obj), {
    status,
    headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store", ...extra },
  });
}

function httpError(status, message) {
  const e = new Error(message);
  e.status = status;
  return e;
}

function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

async function hmacBytes(key, data) {
  const cryptoKey = await crypto.subtle.importKey(
    "raw",
    new TextEncoder().encode(key),
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign"],
  );
  return new Uint8Array(await crypto.subtle.sign("HMAC", cryptoKey, new TextEncoder().encode(data)));
}

function safeEqual(a, b) {
  const ba = new TextEncoder().encode(String(a));
  const bb = new TextEncoder().encode(String(b));
  const len = Math.max(ba.length, bb.length);
  let diff = ba.length ^ bb.length;
  for (let i = 0; i < len; i++) diff |= (ba[i] || 0) ^ (bb[i] || 0);
  return diff === 0;
}

async function sha256Hex(s) {
  const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s));
  return [...new Uint8Array(buf)].map((x) => x.toString(16).padStart(2, "0")).join("");
}

function base64(bytes) {
  let bin = "";
  for (const b of bytes) bin += String.fromCharCode(b);
  return btoa(bin);
}

function base64url(bytes) {
  return base64(bytes).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/g, "");
}

function utf8ToBase64(s) {
  return base64(new TextEncoder().encode(s));
}

function base64ToUtf8(b64) {
  const bin = atob(String(b64).replace(/\s/g, ""));
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  return new TextDecoder().decode(bytes);
}
