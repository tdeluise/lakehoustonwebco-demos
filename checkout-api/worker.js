// Lake Houston Web Co checkout API (Cloudflare Worker), using Square.
//
// "Make it mine" on a demo  ──►  GET /buy?slug=<slug>
//     Creates a Square payment link for the $29/month Starter plan.
//     GET /buy?slug=<slug>&plan=custom uses the $59/month Custom plan
//     (SQUARE_PLAN_VARIATION_CUSTOM), whose first month is free: the order's
//     line item is $0 so checkout shows $0 due today. If that id is not set,
//     /buy?plan=custom redirects to /claim/ and does not charge the $29 plan.
//     The order id is stored on the Square order and the return link.
//
// Owner pays  ──►  Square redirects to lakehoustonwebco.com/welcome/?orderId=...
//     GET /welcome?orderId=...   -> confirms the order is paid with Square, launches the site,
//                                   remembers subscription -> slug, returns site + editor link
// Square webhooks  ──►  POST /square-webhook   (signature checked)
//     payment.updated (COMPLETED)           -> launch (in case the owner closed the tab)
//     subscription.created/updated ACTIVE  -> launch too. A free first month may
//                                            produce no payment at all, so this
//                                            is what launches a Custom signup.
//     subscription.updated (CANCELED, etc.) -> unlaunch: the page goes back to an unlisted demo
//
// "Launch" edits the live page on the gh-pages branch (GitHub Pages publishes it in ~1 minute):
// removes the noindex line and the /keep.js "Make it mine" bar, and swaps the demo credit for
// "Website by Lake Houston Web Co". If the site also has a JSON spec on main, it sets "launched".
//
// Secrets:  SQUARE_TOKEN, SQUARE_WEBHOOK_SIGNATURE_KEY, GITHUB_TOKEN
// Vars:     SQUARE_API, SQUARE_LOCATION_ID, SQUARE_PLAN_VARIATION_ID,
//           SQUARE_PLAN_VARIATION_CUSTOM (optional $59/mo id), WEBHOOK_URL, SITE_BASE,
//           GITHUB_REPO, LIVE_BRANCH (gh-pages), SOURCE_BRANCH (main), EDITOR_URL, ALLOWED_ORIGINS
// No database: the slug lives on the Square order itself (metadata.slug and reference_id), and
// the order id is put into the return link right after the link is made. Cancellations find
// the site by searching that customer's orders. (Optional KV binding ORDERS is used as a cache
// if present.)
//
// Nothing about the customer goes in the public repo: only the page change itself.

const SLUG_RE = /^[a-z0-9][a-z0-9-]{0,99}$/;
const SQUARE_VERSION = "2024-10-17";
const KEEP_TAG_RE = /<script src="\/keep\.js"[^>]*><\/script>\n?/;
const NOINDEX_RE = /<meta name="robots" content="noindex[^"]*">\n?/;
const LIVE_MARK = "<!-- lhwc:launched -->";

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
  const gh = env.__gh || githubApi(env);
  const sq = env.__square || squareApi(env);
  const kv = env.ORDERS || NO_KV;

  if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: corsHeaders(request, env) });
  if (url.pathname === "/" || url.pathname === "/health") {
    return json({
      ok: true,
      square: Boolean(env.SQUARE_LOCATION_ID && env.SQUARE_PLAN_VARIATION_ID),
      custom: Boolean(String(env.SQUARE_PLAN_VARIATION_CUSTOM || "").trim()),
      sandbox: /sandbox/.test(env.SQUARE_API || ""),
    });
  }

  // 1. Owner taps "Make it mine".
  if (url.pathname === "/buy" && request.method === "GET") {
    const slug = (url.searchParams.get("slug") || "").toLowerCase();
    if (!SLUG_RE.test(slug)) throw httpError(400, "Unknown website.");
    const plan = choosePlan(url.searchParams.get("plan"), env);
    // Custom isn't configured: send the owner to the claim page (text or call Todd).
    // Never fall through to the $29 Starter charge.
    if (plan.fallback) return Response.redirect(`${siteBase(env)}claim/?b=${encodeURIComponent(slug)}`, 302);
    const page = await gh.get(`${slug}/index.html`, liveBranch(env));
    if (!page) throw httpError(404, "Unknown website.");
    if (page.text.includes(LIVE_MARK)) return Response.redirect(`${siteBase(env)}${slug}/`, 302);
    const name = businessName(page.text) || slug;
    const r = await sq.post("online-checkout/payment-links", {
      idempotency_key: crypto.randomUUID(),
      description: `Website for ${name}`.slice(0, 255),
      payment_note: `lhwc:${slug}`,
      // The order carries the slug itself (metadata, and reference_id when it fits in 40 chars),
      // so Square's own records say which site was bought even without KV. Tested in sandbox.
      order: {
        location_id: env.SQUARE_LOCATION_ID,
        ...(slug.length <= 40 ? { reference_id: slug } : {}),
        metadata: { slug, plan: plan.name },
        line_items: [{ name: `Website (${plan.name}): ${name}`.slice(0, 255), quantity: "1", base_price_money: { amount: plan.amount, currency: "USD" } }],
      },
      checkout_options: {
        subscription_plan_id: plan.id,
        redirect_url: `${siteBase(env)}welcome/`,
        ask_for_shipping_address: false,
      },
    });
    const link = r.payment_link;
    // Put the order id in the return link so the welcome page can check this exact payment.
    // (Square doesn't reliably append it on its own.)
    try {
      await sq.put(`online-checkout/payment-links/${link.id}`, { payment_link: { version: link.version, checkout_options: {
        subscription_plan_id: plan.id, redirect_url: `${siteBase(env)}welcome/?orderId=${link.order_id}` } } });
    } catch (e) { console.error(e); }
    await kv.put(`order:${link.order_id}`, slug);
    return Response.redirect(link.url, 302);
  }

  // 2. Owner lands on the welcome page after paying.
  if (url.pathname === "/welcome" && request.method === "GET") {
    const orderId = url.searchParams.get("orderId") || "";
    if (!/^[A-Za-z0-9_-]{8,100}$/.test(orderId)) throw httpError(400, "Missing order.");
    const { order } = await sq.get(`orders/${orderId}`);
    const slug = (await kv.get(`order:${orderId}`)) || slugFromOrder(order);
    if (!slug) throw httpError(404, "This payment isn't linked to a website. Text Todd at (979) 355-0557.");
    // A Custom signup starts with a free month, so nothing is charged today and the
    // order may never look "paid". It counts as started once Square has tied the
    // order to a customer who has a live subscription.
    if (!isPaid(order) && !(await freeMonthStarted(sq, order))) {
      throw httpError(402, "Payment isn't finished yet. Refresh in a minute.");
    }
    const site = await launch(gh, env, slug);
    await rememberSubscription(sq, kv, order, slug);
    const editor = site.hasSpec ? await newEditLink(gh, env, slug, `square ${orderId.slice(-10)}`) : null;
    return json({ name: site.name, slug, url: `${siteBase(env)}${slug}/`, editor }, 200, corsHeaders(request, env));
  }

  // 3. Square webhooks.
  if (url.pathname === "/square-webhook" && request.method === "POST") {
    const raw = await request.text();
    await verifySquareSignature(raw, request.headers.get("x-square-hmacsha256-signature") || "",
      env.SQUARE_WEBHOOK_SIGNATURE_KEY, env.WEBHOOK_URL || url.href);
    const ev = JSON.parse(raw);
    const obj = (ev.data && ev.data.object) || {};
    if (ev.type === "payment.updated" || ev.type === "payment.created") {
      const p = obj.payment || {};
      if (p.status !== "COMPLETED" || !p.order_id) return json({ ignored: "not completed" });
      const { order } = await sq.get(`orders/${p.order_id}`);
      const slug = (await kv.get(`order:${p.order_id}`)) || slugFromOrder(order);
      if (!slug) return json({ ignored: "not a website order" });
      const r = await launch(gh, env, slug);
      try { await rememberSubscription(sq, kv, order, slug); } catch (e) { console.error(e); }
      return json({ ok: true, slug, changed: r.changed });
    }
    if (ev.type === "subscription.updated" || ev.type === "subscription.created") {
      const s = obj.subscription || {};
      let slug = await kv.get(`sub:${s.id}`);
      if (!slug && s.customer_id) slug = (await kv.get(`cust:${s.customer_id}`)) || (await slugForCustomer(sq, env, s.customer_id));
      if (!slug) return json({ ignored: "unknown subscription" });
      await kv.put(`sub:${s.id}`, slug);
      if (s.status === "ACTIVE") {
        // Covers a free first month, where Square may take no payment today.
        const r = await launch(gh, env, slug);
        return json({ ok: true, slug, changed: r.changed, status: s.status });
      }
      if (["CANCELED", "DEACTIVATED"].includes(s.status)) {
        const r = await unlaunch(gh, env, slug);
        return json({ ok: true, slug, unlaunched: r.changed });
      }
      return json({ ok: true, slug, status: s.status });
    }
    return json({ ignored: ev.type });
  }

  return json({ error: "Not found" }, 404);
}

const NO_KV = { async get() { return null; }, async put() {} };

// Newest website order for this customer that carries a slug.
async function slugForCustomer(sq, env, customerId) {
  const r = await sq.post("orders/search", { location_ids: [env.SQUARE_LOCATION_ID], limit: 50,
    query: { filter: { customer_filter: { customer_ids: [customerId] } }, sort: { sort_field: "CREATED_AT", sort_order: "DESC" } } });
  for (const o of r.orders || []) { const sl = slugFromOrder(o); if (sl) return sl; }
  return null;
}

export function slugFromOrder(order) {
  const s = order && ((order.metadata && order.metadata.slug) || order.reference_id);
  return s && SLUG_RE.test(s) ? s : null;
}

// Custom plan orders are $0 today (first month free). Square marks the checkout
// done by attaching the customer and creating the subscription.
export async function freeMonthStarted(sq, order) {
  if (!order || order.metadata?.plan !== "Custom" || !order.customer_id) return false;
  if (order.state === "CANCELED") return false;
  const r = await sq.post("subscriptions/search", { query: { filter: { customer_ids: [order.customer_id] } } });
  return (r.subscriptions || []).some((x) => ["ACTIVE", "PENDING"].includes(x.status));
}

export function isPaid(order) {
  if (!order) return false;
  if (order.state === "COMPLETED") return true;
  const due = order.net_amount_due_money && order.net_amount_due_money.amount;
  return Array.isArray(order.tenders) && order.tenders.length > 0 && due === 0;
}

async function rememberSubscription(sq, kv, order, slug) {
  const cust = order && order.customer_id;
  if (!cust) return;
  await kv.put(`cust:${cust}`, slug);
  const r = await sq.post("subscriptions/search", { query: { filter: { customer_ids: [cust] } } });
  for (const s of r.subscriptions || []) await kv.put(`sub:${s.id}`, slug);
}

// ---------- launching (edits the live page on gh-pages) ----------

export function launchedHtml(h) {
  if (h.includes(LIVE_MARK)) return h;
  let out = h.replace(NOINDEX_RE, "").replace(KEEP_TAG_RE, "");
  out = out.replace(/Demo site prepared by Lake Houston Web Co\.?( Not an official site\.)?/g,
    'Website by <a href="https://lakehoustonwebco.com/" style="color:inherit">Lake Houston Web Co</a>.');
  out = out.replace(/<div class="demo">[^<]*<\/div>\n?/, "");
  out = out.replace(/<small>\(Demo form: nothing was sent\.\)<\/small>/, "");
  return out.replace("</head>", `${LIVE_MARK}\n</head>`);
}

export function demoHtml(h, name) {
  if (!h.includes(LIVE_MARK)) return h;
  let out = h.replace(`${LIVE_MARK}\n`, "").replace(LIVE_MARK, "");
  if (!NOINDEX_RE.test(out)) out = out.replace(/(<meta charset="[^"]*">\n?)/i, `$1<meta name="robots" content="noindex, nofollow">\n`);
  out = out.replace(/Website by <a href="https:\/\/lakehoustonwebco\.com\/" style="color:inherit">Lake Houston Web Co<\/a>\./g,
    "Demo site prepared by Lake Houston Web Co.");
  if (!KEEP_TAG_RE.test(out)) {
    const i = out.lastIndexOf("</body>");
    out = out.slice(0, i) + `<script src="/keep.js" defer data-name="${escAttr(name)}"></script>\n` + out.slice(i);
  }
  return out;
}

export async function launch(gh, env, slug) { return flip(gh, env, slug, true); }
export async function unlaunch(gh, env, slug) { return flip(gh, env, slug, false); }

async function flip(gh, env, slug, on) {
  const path = `${slug}/index.html`;
  let changed = false, name = slug, hasSpec = false;
  for (let attempt = 0; attempt < 3; attempt++) {
    const f = await gh.get(path, liveBranch(env));
    if (!f) throw httpError(404, `No website called ${slug}.`);
    name = businessName(f.text) || slug;
    const next = on ? launchedHtml(f.text) : demoHtml(f.text, name);
    if (next === f.text) break;
    try {
      await gh.put(path, utf8ToBase64(next), f.sha, `${on ? "Launch" : "Unlaunch"} ${slug} (${on ? "subscription started" : "subscription ended"})`, liveBranch(env));
      changed = true;
      break;
    } catch (err) { if (err.status !== 409) throw err; }
  }
  // Keep the generator's data file in step, if this site has one.
  for (const kind of ["sites", "pro"]) {
    const sp = `_tools/${kind}/${slug}.json`;
    const f = await gh.get(sp, sourceBranch(env));
    if (!f) continue;
    hasSpec = kind === "sites"; // the phone editor only edits _tools/sites/ files
    const d = JSON.parse(f.text);
    if (Boolean(d.launched) !== on) {
      if (on) d.launched = true; else delete d.launched;
      const indent = /^\{\r?\n {2}"/.test(f.text) ? 2 : 1;
      await gh.put(sp, utf8ToBase64(JSON.stringify(d, null, indent) + (f.text.endsWith("\n") ? "\n" : "")), f.sha,
        `${on ? "Launch" : "Unlaunch"} ${slug}`, sourceBranch(env));
    }
    break;
  }
  return { name, changed, hasSpec };
}

export function businessName(h) {
  const m = /<script src="\/keep\.js"[^>]*data-name="([^"]*)"/.exec(h) || /<title>([^<]*)<\/title>/.exec(h);
  return m ? unescapeHtml(m[1]).split(/ [—|] /)[0].trim() : "";
}

// Same format as _tools/new_edit_link.py: only the key's SHA-256 is stored.
export async function newEditLink(gh, env, slug, label) {
  const key = randomKey();
  const hash = await sha256Hex(key);
  for (let attempt = 0; attempt < 3; attempt++) {
    const f = await gh.get("_tools/edit_keys.json", sourceBranch(env));
    const keys = f ? JSON.parse(f.text) : {};
    for (const [h, v] of Object.entries(keys)) if (v.slug === slug && v.label === label) delete keys[h];
    keys[hash] = { slug, label, created: new Date().toISOString().slice(0, 10) };
    const sorted = Object.fromEntries(Object.entries(keys).sort(([a], [b]) => (a < b ? -1 : 1)));
    try {
      await gh.put("_tools/edit_keys.json", utf8ToBase64(JSON.stringify(sorted, null, 2) + "\n"), f && f.sha,
        `Edit link for ${slug} (checkout)`, sourceBranch(env));
      return `${env.EDITOR_URL || "https://lakehoustonwebco.com/editor/"}#k=${key}`;
    } catch (err) { if (err.status !== 409) throw err; }
  }
  throw httpError(503, "Busy, try again in a minute.");
}

// ---------- Square ----------

// Square signs HMAC-SHA256(signature key, notification URL + raw body), base64.
export async function verifySquareSignature(body, header, key, notificationUrl) {
  if (!key) throw httpError(500, "SQUARE_WEBHOOK_SIGNATURE_KEY is not set");
  const k = await crypto.subtle.importKey("raw", new TextEncoder().encode(key), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const mac = new Uint8Array(await crypto.subtle.sign("HMAC", k, new TextEncoder().encode(notificationUrl + body)));
  const expected = btoa(String.fromCharCode(...mac));
  if (!header || !timingSafeEqual(header, expected)) throw httpError(401, "Bad signature");
}

function squareApi(env) {
  const base = (env.SQUARE_API || "https://connect.squareup.com") + "/v2/";
  const headers = () => {
    if (!env.SQUARE_TOKEN) throw new Error("SQUARE_TOKEN is not set");
    return { authorization: `Bearer ${env.SQUARE_TOKEN}`, "square-version": SQUARE_VERSION, "content-type": "application/json" };
  };
  const call = async (method, path, body) => {
    const r = await fetch(base + path, { method, headers: headers(), body: body ? JSON.stringify(body) : undefined });
    const j = await r.json().catch(() => ({}));
    if (r.status === 404) throw httpError(404, "Order not found.");
    if (!r.ok) throw new Error(`Square ${method} ${path}: ${r.status} ${JSON.stringify(j.errors || j)}`);
    return j;
  };
  return { get: (p) => call("GET", p), post: (p, b) => call("POST", p, b), put: (p, b) => call("PUT", p, b) };
}

// ---------- GitHub ----------

function githubApi(env) {
  const repo = env.GITHUB_REPO;
  const api = (path) => `https://api.github.com/repos/${repo}/contents/${path.split("/").map(encodeURIComponent).join("/")}`;
  const headers = () => {
    if (!env.GITHUB_TOKEN || !repo) throw new Error("GITHUB_TOKEN and GITHUB_REPO must be set");
    return { authorization: `Bearer ${env.GITHUB_TOKEN}`, accept: "application/vnd.github+json",
      "user-agent": "lhwc-checkout-worker", "x-github-api-version": "2022-11-28" };
  };
  return {
    async get(path, branch) {
      const r = await fetch(`${api(path)}?ref=${encodeURIComponent(branch)}`, { headers: headers() });
      if (r.status === 404) return null;
      if (!r.ok) throw new Error(`GitHub GET ${path}: ${r.status} ${await r.text()}`);
      const j = await r.json();
      return { text: base64ToUtf8(j.content), sha: j.sha };
    },
    async put(path, contentBase64, sha, message, branch) {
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

const liveBranch = (env) => env.LIVE_BRANCH || "gh-pages";
const sourceBranch = (env) => env.SOURCE_BRANCH || "main";
const siteBase = (env) => env.SITE_BASE || "https://lakehoustonwebco.com/";

// Starter is $29/mo (SQUARE_PLAN_VARIATION_ID). Custom is $59/mo after a free
// first month (SQUARE_PLAN_VARIATION_CUSTOM), so its checkout amount is $0. A missing custom id is a claim-page fallback,
// not a $29 charge.
export function choosePlan(planParam, env) {
  if (String(planParam || "").toLowerCase() === "custom") {
    const id = String(env.SQUARE_PLAN_VARIATION_CUSTOM || "").trim();
    if (!id) return { fallback: true };
    // Due today is $0: the Custom variation starts with a free first month, then
    // $59/month. The checkout price must equal the plan's first phase, or Square
    // treats it as a price override and would charge today.
    return { id, amount: 0, name: "Custom" };
  }
  return { id: env.SQUARE_PLAN_VARIATION_ID, amount: 2900, name: "Starter" };
}

function corsHeaders(request, env) {
  const origin = request.headers.get("origin") || "";
  const allowed = String(env.ALLOWED_ORIGINS || "").split(",").map((s) => s.trim()).filter(Boolean);
  return allowed.includes(origin) ? { "access-control-allow-origin": origin, "access-control-allow-methods": "GET, OPTIONS", vary: "origin" } : {};
}

function json(obj, status = 200, extra = {}) {
  return new Response(JSON.stringify(obj), { status, headers: { "content-type": "application/json", ...extra } });
}

function httpError(status, message) { const e = new Error(message); e.status = status; return e; }

function timingSafeEqual(a, b) {
  if (a.length !== b.length) return false;
  let r = 0;
  for (let i = 0; i < a.length; i++) r |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return r === 0;
}

function unescapeHtml(s) {
  return s.replace(/&#x27;|&#39;/g, "'").replace(/&quot;/g, '"').replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&amp;/g, "&");
}
function escAttr(s) { return String(s).replace(/&/g, "&amp;").replace(/"/g, "&quot;").replace(/</g, "&lt;"); }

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
