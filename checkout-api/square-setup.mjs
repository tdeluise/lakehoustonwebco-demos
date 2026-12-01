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

// Separate $59/month Custom plan. Reuses a plan named "Website Custom" if it already exists.
let custom = (found.objects || []).find((o) => o.subscription_plan_data && o.subscription_plan_data.name === "Website Custom");
let customVar = custom && (found.related_objects || []).find((o) => o.type === "SUBSCRIPTION_PLAN_VARIATION"
  && o.subscription_plan_variation_data.subscription_plan_id === custom.id);
if (!custom) {
  const r = await call("POST", "catalog/object", { idempotency_key: crypto.randomUUID(),
    object: { type: "SUBSCRIPTION_PLAN", id: "#custom", subscription_plan_data: { name: "Website Custom", all_items: true } } });
  custom = r.catalog_object;
}
if (!customVar) {
  const r = await call("POST", "catalog/object", { idempotency_key: crypto.randomUUID(), object: {
    type: "SUBSCRIPTION_PLAN_VARIATION", id: "#customvar",
    subscription_plan_variation_data: { name: "Website $59/month", subscription_plan_id: custom.id,
      phases: [{ cadence: "MONTHLY", ordinal: 0, pricing: { type: "STATIC", price: { amount: 5900, currency: "USD" } } }] } } });
  customVar = r.catalog_object;
}
console.log(`Plan: Website Custom  SQUARE_PLAN_VARIATION_CUSTOM=${customVar.id}`);
console.log("Set that id on the Worker with: npx wrangler secret put SQUARE_PLAN_VARIATION_CUSTOM");
console.log("Do not commit the id.");
