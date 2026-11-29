// One-time Square setup: finds the location and creates the $29/month "Website" plan.
// Safe to re-run: it reuses a plan already named "Website".
//
//   SQUARE_ACCESS_TOKEN=... node square-setup.mjs
//   SQUARE_ACCESS_TOKEN=... SQUARE_API=https://connect.squareupsandbox.com node square-setup.mjs
//
// Prints SQUARE_LOCATION_ID and SQUARE_PLAN_VARIATION_ID. Put those in the Worker
// variables. The token itself stays out of the repo.
const token = process.env.SQUARE_ACCESS_TOKEN || process.env.SQUARE_TOKEN;
if (!token) {
  console.error("Set SQUARE_ACCESS_TOKEN first.");
  process.exit(1);
}
const API = (process.env.SQUARE_API || "https://connect.squareup.com") + "/v2/";
const H = {
  authorization: `Bearer ${token}`,
  "square-version": "2026-11-18",
  "content-type": "application/json",
};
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
  const r = await call("POST", "catalog/object", {
    idempotency_key: crypto.randomUUID(),
    object: { type: "SUBSCRIPTION_PLAN", id: "#plan", present_at_all_locations: true, subscription_plan_data: { name: "Website" } },
  });
  plan = r.catalog_object;
}
if (!variation) {
  const r = await call("POST", "catalog/object", {
    idempotency_key: crypto.randomUUID(),
    object: {
      type: "SUBSCRIPTION_PLAN_VARIATION",
      id: "#var",
      subscription_plan_variation_data: {
        name: "Website $29/month",
        subscription_plan_id: plan.id,
        phases: [{ cadence: "MONTHLY", ordinal: 0, pricing: { type: "STATIC", price_money: { amount: 2900, currency: "USD" } } }],
      },
    },
  });
  variation = r.catalog_object;
}
console.log(`Plan: Website  SQUARE_PLAN_VARIATION_ID=${variation.id}`);
