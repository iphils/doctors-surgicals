# Doctors Surgicals website

Static catalogue for https://doctorsurgicals.vkpindustries.com, hosted on GitHub Pages.

## Update products and prices

1. Edit `products.xlsx` (one row per product; blank `price` shows "Ask for price").
2. Put photos in `assets/img/products/` and write the file name in the `image` column.
3. Run `uv run tools/build.py`. It checks the sheet and writes `data/products.json`.
4. Commit and push. The site updates in a minute or two.

## Going live with real prices

- `assets/js/config.js`: set the WhatsApp number and phone, and `samplePrices: false`.
- `index.html`: remove the `noindex` line so Google can list the site.

Preview locally: `python3 -m http.server 8000`

The sample photos come from Wikimedia Commons; `credits.html` carries their required credits.
When you replace a photo with your own, remove its credit.

## Custom domain

At GoDaddy, add to vkpindustries.com: type `CNAME`, name `doctorsurgicals`, value `iphils.github.io`.
Once it resolves, set the custom domain under the repo's Settings > Pages and tick "Enforce HTTPS".
