// One-time Square setup: finds your location and creates the "$29/month Website" subscription plan.
//   SQUARE_TOKEN=... node square-setup.mjs            (production)
//   SQUARE_TOKEN=... SQUARE_API=https://connect.squareupsandbox.com node square-setup.mjs
// Prints SQUARE_LOCATION_ID and SQUARE_PLAN_VARIATION_ID for wrangler.toml. Safe to re-run:
// it reuses an existing plan called "Website" instead of making a second one.
const API = (process.env.SQUARE_API || "https://connect.squareup.com") + "/v2/";
const H = { authorization: `Bearer ${process.env.SQUARE_TOKEN}`, "square-version": "2024-10-17", "content-type": "application/json" };
const call = async (method, path, body) => {
  const r = await fetch(API + path, { method, headers: H, body: body && JSON.stringify(body) });
  const j = await r.json();
  if (!r.ok) throw new Error(`${method} ${path}: ${JSON.stringify(j.errors || j)}`);
  return j;
};
const { locations } = await call("GET", "locations");
const loc = locations.find((l) => l.status === "ACTIVE") || locations[0];
console.log(`Location: ${loc.name}  SQUARE_LOCATION_ID=${loc.id}`);

const found = await call("POST", "catalog/search", { object_types: ["SUBSCRIPTION_PLAN"], include_related_objects: true });
let plan = (found.objects || []).find((o) => o.subscription_plan_data && o.subscription_plan_data.name === "Website");
let variation = plan && (found.related_objects || []).find((o) => o.type === "SUBSCRIPTION_PLAN_VARIATION"
  && o.subscription_plan_variation_data.subscription_plan_id === plan.id);
if (!plan) {
  const r = await call("POST", "catalog/object", { idempotency_key: crypto.randomUUID(),
    object: { type: "SUBSCRIPTION_PLAN", id: "#plan", subscription_plan_data: { name: "Website", all_items: true } } });
  plan = r.catalog_object;
}
if (!variation) {
  const r = await call("POST", "catalog/object", { idempotency_key: crypto.randomUUID(), object: {
    type: "SUBSCRIPTION_PLAN_VARIATION", id: "#var",
    subscription_plan_variation_data: { name: "Website $29/month", subscription_plan_id: plan.id,
      phases: [{ cadence: "MONTHLY", ordinal: 0, pricing: { type: "STATIC", price: { amount: 2900, currency: "USD" } } }] } } });
  variation = r.catalog_object;
}
console.log(`Plan: Website  SQUARE_PLAN_VARIATION_ID=${variation.id}`);

// Separate Custom plan: $1 for the FIRST MONTH, then $59/month (matches /claim/).
// The first month is $1 rather than free because Square's checkout for a free first
// phase showed no card fields, so no card would be saved for the $59 charges.
// Phase 1: 1 monthly period at $1. Phase 2: $59/month, ongoing.
// Reuses a plan named "Website Custom" if it already exists, but only reuses a variation
// that actually has the $1 first month. Older variations (a free first month, or $59 on
// day one) are never reused; a new "Website Custom ($1 first month)" variation is created
// next to them instead. Phases can't be edited after creation, which is why this is a
// separate variation.
const CUSTOM_VAR_NAME = "Website Custom ($1 first month)";
const hasDollarFirstMonth = (v) => {
  const ph = [...((v.subscription_plan_variation_data && v.subscription_plan_variation_data.phases) || [])]
    .sort((a, b) => a.ordinal - b.ordinal);
  if (ph.length !== 2) return false;
  const [first, second] = ph;
  const price = (p) => p.pricing && p.pricing.type === "STATIC" && p.pricing.price ? Number(p.pricing.price.amount) : null;
  return first.cadence === "MONTHLY" && Number(first.periods) === 1 && price(first) === 100
    && second.cadence === "MONTHLY" && !second.periods && price(second) === 5900;
};
let custom = (found.objects || []).find((o) => o.subscription_plan_data && o.subscription_plan_data.name === "Website Custom");
if (!custom) {
  const r = await call("POST", "catalog/object", { idempotency_key: crypto.randomUUID(),
    object: { type: "SUBSCRIPTION_PLAN", id: "#custom", subscription_plan_data: { name: "Website Custom", all_items: true } } });
  custom = r.catalog_object;
}
// All variations in the catalog, filtered below to this plan, so an older
// "$59 on day one" variation is seen and skipped rather than reused.
const varObjects = [];
for (let cursor; ;) {
  const page = await call("POST", "catalog/search", { object_types: ["SUBSCRIPTION_PLAN_VARIATION"], ...(cursor ? { cursor } : {}) });
  varObjects.push(...(page.objects || []));
  cursor = page.cursor;
  if (!cursor) break;
}
const customVars = varObjects.filter((o) => !o.is_deleted
  && o.subscription_plan_variation_data && o.subscription_plan_variation_data.subscription_plan_id === custom.id);
let customVar = customVars.find(hasDollarFirstMonth);
for (const v of customVars.filter((v) => !hasDollarFirstMonth(v))) {
  console.log(`Note: ignoring "${v.subscription_plan_variation_data.name}" (${v.id}); it does not start with a $1 first month.`);
}
if (!customVar) {
  const r = await call("POST", "catalog/object", { idempotency_key: crypto.randomUUID(), object: {
    type: "SUBSCRIPTION_PLAN_VARIATION", id: "#customvar",
    subscription_plan_variation_data: { name: CUSTOM_VAR_NAME, subscription_plan_id: custom.id,
      phases: [
        { cadence: "MONTHLY", ordinal: 0, periods: 1, pricing: { type: "STATIC", price: { amount: 0, currency: "USD" } } },
        { cadence: "MONTHLY", ordinal: 1, pricing: { type: "STATIC", price: { amount: 5900, currency: "USD" } } },
      ] } } });
  customVar = r.catalog_object;
}
console.log(`Plan: Website Custom ($1 first month, then $59/month)  SQUARE_PLAN_VARIATION_CUSTOM=${customVar.id}`);
console.log("Set that id on the Worker with: npx wrangler secret put SQUARE_PLAN_VARIATION_CUSTOM");
console.log("Do not commit the id.");
