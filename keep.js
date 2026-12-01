/* Lake Houston Web Co: the "Make it mine" bar shown on every demo page.
 *
 * Each demo loads this file with:  <script src="/keep.js" defer data-name="Business Name"></script>
 * so the offer (price, checkout link, wording) changes here once instead of on 4,800 pages.
 *
 * CHECKOUT_URL is the checkout API's /buy address (checkout-api/worker.js on main). It creates a
 * Square payment link for the $29/month plan for this page's folder name (slug) and sends the
 * owner to Square; after payment the API launches the site.
 * Until it's set, the button opens a text message to Todd.
 */
(function () {
  var CHECKOUT_URL = ""; // set to "https://lhwc-checkout.lakehoustonwebco.workers.dev/buy" once Square is in PRODUCTION mode (it is sandbox now)
  if (!CHECKOUT_URL && window.LHWC_TEST_CHECKOUT) CHECKOUT_URL = window.LHWC_TEST_CHECKOUT; // test page only
  var TODD_SMS = "+19793550557";
  var PRICE = "$29/month", PRICE_ES = "$29 al mes";
  var ES_HINTS = ["taquer", "taco", "pupus", "mariscos", "carnicer", "panader", "tortas", "raspas", "refresquer", "tamal", "birria", "cocina", "restaurante", "antojitos"];

  var me = document.currentScript;
  if (document.querySelector(".keepbar")) return; // page already has one (built by the generator)
  var slug = (location.pathname.split("/").filter(Boolean)[0] || "").toLowerCase();
  if (!slug) return;
  var name = (me && me.getAttribute("data-name")) || document.title.split(/ [—|] /)[0];
  var es = ES_HINTS.some(function (h) { return slug.indexOf(h) !== -1; });

  // Showpiece demos (hand-designed) load this file with data-offer="custom": they link to the
  // claim page, which explains the Custom plan and lets the owner text or call Todd.
  var custom = me && me.getAttribute("data-offer") === "custom";

  var href = custom
    ? "/claim/?b=" + encodeURIComponent(slug)
    : CHECKOUT_URL
    ? CHECKOUT_URL + "?slug=" + encodeURIComponent(slug)
    : "sms:" + TODD_SMS + "?&body=" + encodeURIComponent("Hi Todd, I want to keep my website: " + name + " (lakehoustonwebco.com/" + slug + "/)");

  // html{overflow-wrap:anywhere}: long source URLs in the older generated demos pushed pages
  // 470-870px wide on phones (sideways scrolling). Letting them wrap fixes every page at once.
  var css = (custom ? "" : "html{overflow-wrap:anywhere}") +
    ".keepbar{position:relative;z-index:9999;display:flex;align-items:center;justify-content:center;gap:14px;flex-wrap:wrap;" +
    "padding:10px 16px;background:#13262a;color:#fff;font:600 15px/1.35 system-ui,-apple-system,'Segoe UI',Arial,sans-serif;text-align:center}" +
    ".keepbar p{margin:0;color:#fff}.keepbar .kb-es{display:block;font-weight:500;opacity:.85;font-size:13.5px}" +
    ".keepbar .kb-btn{flex:none;background:#22c55e;color:#06210f;text-decoration:none;font-weight:800;padding:10px 18px;border-radius:999px;white-space:nowrap}" +
    ".keepbar .kb-btn:hover{background:#16a34a}" +
    "@media(max-width:560px){.keepbar{font-size:13.5px;gap:8px;padding:8px 12px}.keepbar .kb-btn{padding:9px 16px}}";

  function add() {
    var st = document.createElement("style");
    st.textContent = css;
    document.head.appendChild(st);
    var bar = document.createElement("div");
    bar.className = "keepbar";
    bar.setAttribute("role", "region");
    bar.setAttribute("aria-label", "Keep this website");
    var p = document.createElement("p");
    p.textContent = custom
      ? "This website was designed for " + name + " by Todd at Lake Houston Web Co. Like it? It can be live this week."
      : "This website was made for " + name + ". Keep it for " + PRICE + ", cancel anytime.";
    if (es && !custom) {
      var s = document.createElement("span");
      s.className = "kb-es";
      s.textContent = "Quédesela por " + PRICE_ES + ", cancele cuando quiera.";
      p.appendChild(s);
    }
    var a = document.createElement("a");
    a.className = "kb-btn";
    a.href = href;
    a.textContent = "Make it mine" + (es && !custom ? " · ¡La quiero!" : "");
    bar.appendChild(p);
    bar.appendChild(a);
    document.body.insertBefore(bar, document.body.firstChild);
    // The old banner said "concept preview"; the bar now says it, so hide the duplicate.
    var old = document.querySelector("body > .demo");
    if (old) old.style.display = "none";
  }
  if (document.body) add(); else document.addEventListener("DOMContentLoaded", add);
})();
