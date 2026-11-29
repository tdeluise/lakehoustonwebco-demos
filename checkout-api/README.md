# Checkout API ("Make it mine" → Square → live site)

Payments go through **Square**: a $29/month subscription plan, paid on Square's own checkout page
(card, Apple Pay, Google Pay).

## How it works
1. The demo's "Make it mine" button opens `…/buy?slug=<slug>`. The Worker creates a Square
   payment link for the $29/month plan, remembers which order belongs to which site (KV), and
   sends the owner to Square.
2. After paying, Square sends the owner to `lakehoustonwebco.com/welcome/?orderId=…`. The page
   asks `/welcome`, which checks the order with Square and launches the site.
3. Square webhooks back this up: `payment.updated` (completed) launches the site even if the
   owner closed the tab, and `subscription.updated` with status CANCELED puts it back to a demo.

"Launch" edits the live page on **gh-pages** (that branch is what GitHub Pages publishes):
removes noindex and the `/keep.js` bar, and swaps the demo credit for "Website by Lake Houston
Web Co". Checked on all 4,835 live demos. If the site also has a JSON spec on main, it sets
`"launched": true` there too.

## One-time setup (Claude can do all of it once the keys are saved)
1. **Square access token:** developer.squareup.com → Applications → your app → Production →
   Access token. Use the sandbox token first if you want to test with fake cards.
2. `SQUARE_TOKEN=… node square-setup.mjs` creates the $29/month plan and prints the IDs
   to put in `wrangler.toml`.
3. `npx wrangler kv namespace create ORDERS` → paste the id into `wrangler.toml`.
4. `npx wrangler deploy`, then secrets: `npx wrangler secret put SQUARE_TOKEN`,
   `SQUARE_WEBHOOK_SIGNATURE_KEY`, `GITHUB_TOKEN` (fine-grained, Contents read/write on this repo).
5. Square Developer Console → Webhooks → add `https://lhwc-checkout.<subdomain>.workers.dev/square-webhook`
   with events `payment.updated`, `subscription.created`, `subscription.updated`. Copy its
   signature key into `SQUARE_WEBHOOK_SIGNATURE_KEY` and put the URL in `WEBHOOK_URL`.
6. Put `https://lhwc-checkout.<subdomain>.workers.dev/buy` in `keep.js` (gh-pages) and
   `_tools/offer.py` as `CHECKOUT_URL`, and the Worker URL in `welcome/config.js`.

`npm test` runs the tests.

Running `square-setup.mjs` from a Claude cloud session: Node needs the proxy turned on:
`NODE_USE_ENV_PROXY=1 NODE_EXTRA_CA_CERTS=/root/.ccr/ca-bundle.crt SQUARE_TOKEN=proxy-injected SQUARE_API=https://connect.squareupsandbox.com node square-setup.mjs`
(the proxy adds the real token).

Status (Nov 29, 2026): sandbox plan created and a test subscription payment link made successfully.
