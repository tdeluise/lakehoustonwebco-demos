# Checkout API ("Make it mine" → live site)

## One-time setup (Claude can do steps 2–5 once the keys are saved to the cloud environment)

1. **Stripe:** create a product "Website" with a **$29/month** price, then a **Payment Link** for it.
   - After payment → "Don't show confirmation page" → redirect to
     `https://lakehoustonwebco.com/welcome/?session_id={CHECKOUT_SESSION_ID}`
   - Turn on Apple Pay / Google Pay (Settings → Payment methods).
2. Put the Payment Link URL in `keep.js` (gh-pages) and `_tools/offer.py` as `CHECKOUT_URL`.
3. **Deploy:** `cd checkout-api && npx wrangler deploy`, then set secrets:
   `npx wrangler secret put STRIPE_KEY` · `STRIPE_WEBHOOK_SECRET` · `GITHUB_TOKEN`
4. **Stripe webhook:** endpoint `https://lhwc-checkout.<subdomain>.workers.dev/stripe-webhook`,
   events `checkout.session.completed` and `customer.subscription.deleted`. Copy its signing
   secret into `STRIPE_WEBHOOK_SECRET`.
5. Put the Worker URL in `welcome/config.js` (both branches).

## Important: which branch is live
GitHub Pages publishes the **`gh-pages`** branch. This Worker writes `"launched": true` to
`_tools/sites|pro/<slug>.json` on `GITHUB_BRANCH`. Until the build Action publishes to
gh-pages, a launch also needs the page on gh-pages updated (remove the noindex line and the
`/keep.js` script tag for that slug). See the open question in the plan file.
