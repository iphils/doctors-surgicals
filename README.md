# Doctors Surgicals website

Static catalogue for https://doctorsurgicals.vkpindustries.com, hosted on GitHub Pages.

## Update products and prices

1. Edit `products.xlsx` (one row per product; blank `price` shows "Ask for price").
2. Put photos in `assets/img/products/` and write the file name in the `image` column.
3. Run `uv run tools/build.py`. It checks the sheet and writes `data/products.json`.
4. Commit and push. The site updates in a minute or two.

The build also writes the static product list and structured data in `index.html`, plus `llms.txt`,
`agents.txt`, `robots.txt` and `sitemap.xml`. Don't edit those by hand.

## Going live with real prices

Set `samplePrices: false` in `assets/js/config.js` and run the build. That removes the preview banner and
the `noindex` tag, and adds prices to the structured data and `llms.txt`.

Preview locally: `python3 -m http.server 8000`

The sample photos come from Wikimedia Commons; `credits.html` carries their required credits.
When you replace a photo with your own, remove its credit.

## Custom domain

`CNAME` in this repo sets the address. The matching GoDaddy record on vkpindustries.com is
type `CNAME`, name `doctorsurgicals`, value `iphils.github.io`. Keep both.
