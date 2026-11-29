# Square checkout

Owners keep the demo for **$29/month** and can cancel anytime. This Worker creates the Square checkout link, checks that Square really sent the webhook, and flips `"launched": true` on that business's JSON. The Build sites Action on `main` then republishes the page without the demo label, the offer bar, or `noindex`.

```
Buyer taps "Make it mine"
        │
        ▼
GET /checkout?slug=<slug>  ──►  Square CreatePaymentLink
        │                         subscription plan variation, $29
        │                         order.metadata.slug = <slug>
        ▼
Square hosted checkout  ──►  redirect to /welcome/?slug=&t=
        │
        ▼
Square webhook POST /webhook
        │  verifies x-square-hmacsha256-signature
        ▼
commits _tools/sites/<slug>.json  (or _tools/pro/<slug>.json)
"launched": true, plus the owner's editor key fingerprint
        │
        ▼
GitHub Action rebuilds the page on main
```

If the subscription is later **canceled** or **deactivated**, the same webhook sets `"launched": false` and the page goes back to a demo.

Until `config/square.json` has `SQUARE_CHECKOUT_URL`, every demo button is an `sms:` link to (979) 355-0557 instead of this Worker.

## What Todd sets up in Square

Do this in the **production** Square account (the one that already takes payments), not the sandbox, when you are ready to charge cards. You can repeat the same steps against the sandbox first; set `SQUARE_ENV` to `sandbox` on the Worker while you do.

1. Open [Square Developer](https://developer.squareup.com/apps) → **+** (or your existing app) → name it `Lake Houston Web Co`.

2. On the app, set these **permissions**. A personal access token only has the permissions you turn on here:

   | Permission | Why |
   | --- | --- |
   | `ORDERS_READ` | Read the order template on `subscription.created` to recover the slug |
   | `ORDERS_WRITE` | Create the payment-link order |
   | `PAYMENTS_READ` | Read the completed payment |
   | `PAYMENTS_WRITE` | Create the Checkout payment link |
   | `SUBSCRIPTIONS_READ` | Read the subscription on cancel/deactivate |
   | `SUBSCRIPTIONS_WRITE` | Square creates the subscription from checkout |
   | `ITEMS_READ` | Read the plan variation |
   | `ITEMS_WRITE` | Create the $29/month plan variation once |
   | `CUSTOMERS_READ` | Checkout looks up the buyer |
   | `CUSTOMERS_WRITE` | Checkout saves the card on the customer |
   | `MERCHANT_PROFILE_READ` | Confirm the location id |

3. **Credentials → Production → Show** the access token. That is `SQUARE_ACCESS_TOKEN`. Copy it once into `wrangler secret`. Do not commit it, and do not paste it into the repo.

4. Copy the **Location ID** (Square Dashboard → Account & settings → Locations, or `GET /v2/locations`). That is `SQUARE_LOCATION_ID`.

5. Create one subscription plan and one monthly variation. The Checkout API only accepts a variation with a single paid phase (a free trial phase before it is allowed; this offer has no trial). The field Square calls `subscription_plan_id` on a payment link must be the **variation** id, not the plan id.

   Or run `SQUARE_ACCESS_TOKEN=... node square-setup.mjs` from this folder. It prints the location id and the variation id, and it reuses a plan already named Website. Add `SQUARE_API=https://connect.squareupsandbox.com` to try the sandbox first.

   Dashboard: Items & services → Subscriptions → create plan `Website`, variation `Keep your website`, cadence Monthly, price **$29.00**.

   Or with the API (`Square-Version: 2026-11-18`). Replace the access token, then put the plan id from the first response into the second:

   ```bash
   curl https://connect.squareup.com/v2/catalog/object -X POST \
     -H "Square-Version: 2026-11-18" \
     -H "Authorization: Bearer $SQUARE_ACCESS_TOKEN" \
     -H "Content-Type: application/json" \
     -d '{"idempotency_key":"lhwc-plan-1","object":{"type":"SUBSCRIPTION_PLAN","id":"#plan","present_at_all_locations":true,"subscription_plan_data":{"name":"Website"}}}'
   ```

   ```bash
   curl https://connect.squareup.com/v2/catalog/object -X POST \
     -H "Square-Version: 2026-11-18" \
     -H "Authorization: Bearer $SQUARE_ACCESS_TOKEN" \
     -H "Content-Type: application/json" \
     -d '{"idempotency_key":"lhwc-variation-1","object":{"type":"SUBSCRIPTION_PLAN_VARIATION","id":"#variation","subscription_plan_variation_data":{"name":"Keep your website","subscription_plan_id":"PLAN_ID_FROM_STEP_ABOVE","phases":[{"cadence":"MONTHLY","pricing":{"type":"STATIC","price_money":{"amount":2900,"currency":"USD"}}}]}}}'
   ```

   The variation object's `id` (not `#variation`) is `SQUARE_PLAN_VARIATION_ID`.

6. Deploy this Worker (next section) and copy the `*.workers.dev` URL.

7. Developer Dashboard → the app → **Webhooks** → Production → Add subscription.

   - Notification URL: `https://lhwc-checkout.<your-subdomain>.workers.dev/webhook`
     Square signs this exact string. No extra slash, no `http`.
   - Events: `subscription.created`, `subscription.updated`, `payment.created`, `payment.updated`.
   - Copy the **Signature key**. That is `SQUARE_WEBHOOK_SIGNATURE_KEY` (not the access token).

8. In Cloudflare, set the non-secret variables to the same values:

   - `SQUARE_LOCATION_ID`
   - `SQUARE_PLAN_VARIATION_ID`
   - `SQUARE_NOTIFICATION_URL` = the webhook URL from step 7, character for character

9. Put the public checkout URL in `config/square.json` and rebuild the demos so the buttons leave the text-message fallback:

   ```json
   { "SQUARE_CHECKOUT_URL": "https://lhwc-checkout.<your-subdomain>.workers.dev/checkout" }
   ```

   ```bash
   python3 _tools/build_demos.py .
   python3 _tools/insert_offer.py .
   ```

   Each button becomes `/checkout?slug=<slug>&name=<name>`. The Worker creates a fresh Square link with that slug on the order.

10. In `welcome/config.js`, set `window.CHECKOUT_API` to the same workers.dev origin (no path) and push. After Square charges the card it sends the buyer to `/welcome/`, which asks this Worker for the private editor link.

## Deploy the Worker

From a computer, with a [Cloudflare API token](https://dash.cloudflare.com/profile/api-tokens) that can edit Workers scripts (`Account` / `Workers Scripts` / Edit), or after `npx wrangler login`:

```bash
cd checkout-api
npx wrangler secret put SQUARE_ACCESS_TOKEN
npx wrangler secret put SQUARE_WEBHOOK_SIGNATURE_KEY
npx wrangler secret put GITHUB_TOKEN
npx wrangler deploy
```

`CLOUDFLARE_API_TOKEN` is only for that deploy. It is not a Worker secret and it does not go in the repo.

### GitHub token

github.com → Settings → Developer settings → Personal access tokens → **Fine-grained tokens**.

- Repository access: **Only** `tdeluise/lakehoustonwebco-demos`
- Permissions: **Contents → Read and write**. Nothing else.
- Expiration: 1 year. Calendar a reminder to renew it.

That token is `GITHUB_TOKEN`. The Worker uses it to commit on **`main`** (see `GITHUB_BRANCH` in `wrangler.toml`), which is what makes the live site update. Do not put the token in git.

Repo → Settings → Actions → General → Workflow permissions → **Read and write**, so the Build sites Action can commit the rebuilt HTML. Same setting the phone editor already needs.

## How the slug is passed

Square does not put custom fields on the `subscription.created` body. This Worker sends them on the payment link instead:

- `order.metadata.slug` — always the full slug
- `order.reference_id` — the slug when it is 40 characters or shorter (Square's limit)
- `payment_note` — `slug:<slug>`, which Square copies onto the Payment

On `subscription.created` the Worker reads `order_template_id`, fetches that order, and reads `metadata.slug`. On a completed payment it reads `payment.note`. On cancel it uses the same note or order lookup. A slug Square didn't send is not guessed.

## Editor link

The owner's key is `HMAC(signature key, "lhwc-editor-v1:<slug>")`, trimmed to a URL-safe string. Only the SHA-256 of that key is committed, in `_tools/edit_keys.json`, same as `python3 _tools/new_edit_link.py`. The welcome page shows the link after the webhook has set `launched`. The phone editor can save changes for businesses that have a `_tools/sites/<slug>.json` file. A pro-only page still gets a link; if the editor says the site has no editable data yet, the page was built from `_tools/pro/` and needs a sites file before edits will save.

## Local tests

```bash
node --test checkout-api/src/worker.test.mjs
python3 _tools/offer.py
python3 _tools/apply_launch.py --self-test
```

No Square or GitHub credentials are required for those.
