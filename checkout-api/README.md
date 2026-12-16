# Checkout API ("Make it mine" → Square → live site)

Payments go through **Square**: a $29/month subscription plan, paid on Square's own checkout page
(card, Apple Pay, Google Pay).

## How it works
1. The demo's "Make it mine" button opens `…/buy?slug=<slug>`. The Worker creates a Square
   payment link for the $29/month Starter plan and sends the owner to Square.
   `…/buy?slug=<slug>&plan=custom` uses the Custom plan instead: **$1 for the first month, then
   $59/month**. Its checkout order is $1, so Square shows $1 due today and saves the card. See **Plans** below.
2. After paying, Square sends the owner to `lakehoustonwebco.com/welcome/?orderId=…`. The page
   asks `/welcome`, which checks the order with Square and launches the site.
3. Square webhooks back this up: `payment.updated` (completed) launches the site even if the
   owner closed the tab, and `subscription.updated` with status CANCELED puts it back to a demo.
   As a backup, `subscription.created` / `subscription.updated` with status ACTIVE also launches
   the site.

"Launch" edits the live page on **gh-pages** (that branch is what GitHub Pages publishes):
removes noindex and the `/keep.js` bar, and swaps the demo credit for "Website by Lake Houston
Web Co". Checked on all 4,835 live demos. If the site also has a JSON spec on main, it sets
`"launched": true` there too.

## One-time setup (Claude can do all of it once the keys are saved)
1. **Square access token:** developer.squareup.com → Applications → your app → Production →
   Access token. Use the sandbox token first if you want to test with fake cards.
2. `SQUARE_TOKEN=… node square-setup.mjs` creates the $29/month plan and the Custom plan
   (variation "Website Custom ($1 first month)": 1 monthly period at $1, then $59/month),
   and prints the IDs. It reuses a Custom variation only if it really starts with the $1
   month; older variations (free first month, or $59 on day one) are skipped and left alone. Put the $29 id in `wrangler.toml` as
   `SQUARE_PLAN_VARIATION_ID`. Do **not** commit the $59 id. Set it on the Worker:

   ```
   npx wrangler secret put SQUARE_PLAN_VARIATION_CUSTOM
   ```
3. `npx wrangler kv namespace create ORDERS` → paste the id into `wrangler.toml`.
4. `npx wrangler deploy`, then secrets: `npx wrangler secret put SQUARE_TOKEN`,
   `SQUARE_WEBHOOK_SIGNATURE_KEY`, `GITHUB_TOKEN` (fine-grained, Contents read/write on this repo).
5. Square Developer Console → Webhooks → add `https://lhwc-checkout.<subdomain>.workers.dev/square-webhook`
   with events `payment.created`, `payment.updated`, `subscription.created`, `subscription.updated`
   (`payment.created` is optional; the worker handles it the same way as `payment.updated`). Copy its
   signature key into `SQUARE_WEBHOOK_SIGNATURE_KEY` and put the URL in `WEBHOOK_URL`.
6. Put `https://lhwc-checkout.<subdomain>.workers.dev/buy` in `keep.js` (gh-pages) and
   `_tools/offer.py` as `CHECKOUT_URL`, and the Worker URL in `welcome/config.js`.

## Plans

| URL | Charge | Variation env var |
| --- | --- | --- |
| `/buy?slug=<slug>` | $29/month Starter | `SQUARE_PLAN_VARIATION_ID` |
| `/buy?slug=<slug>&plan=custom` | $1 today for the first month, then $59/month (Custom) | `SQUARE_PLAN_VARIATION_CUSTOM` |

The Custom checkout sends a $1 line item because Square requires the checkout price to match the
plan's first phase; a $59 line item would act as a price override.

A free first month was tried first and dropped: in production, Square’s checkout for the free
first phase showed no card fields (only name, email and phone), so no card would be saved for
the $59 charges. The unused "Website Custom (first month free)" variation is left in Square.

`SQUARE_PLAN_VARIATION_CUSTOM` is the Square **plan variation id** for the Custom plan
(not the plan id, and not a price). It is an environment variable or Worker secret. It is
not stored in this repo.

If `SQUARE_PLAN_VARIATION_CUSTOM` is unset or blank, `/buy?plan=custom` redirects to
`https://lakehoustonwebco.com/claim/?b=<slug>` (the text-or-call-Todd page) and does not
create a $29 payment link. Any other `plan` value, including no `plan`, stays on Starter.

`npm test` runs the tests.

Running `square-setup.mjs` from a Claude cloud session: Node needs the proxy turned on:
`NODE_USE_ENV_PROXY=1 NODE_EXTRA_CA_CERTS=/root/.ccr/ca-bundle.crt SQUARE_TOKEN=proxy-injected SQUARE_API=https://connect.squareupsandbox.com node square-setup.mjs`
(the proxy adds the real token).

Status (Nov 29, 2026): sandbox plan created and a test subscription payment link made successfully.
