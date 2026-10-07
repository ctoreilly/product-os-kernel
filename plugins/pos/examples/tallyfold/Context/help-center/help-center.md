# Help center

Status: reviewed 2026-09-30

The help center lives at https://help.tallyfold.example and holds 412 articles at 2026-09-30, organised by module (Counts, Ordering, Recipes and costing, Supplier hub, Group view) plus sections for Getting started, Integrations, and Billing [S1, S2]. Everything is current except the Tallyfold Lite section, which describes the free counting app retired in 2023, and a set of Supplier hub articles still titled "Vendor portal" that describe the pre-2024 version [S2]. The help center is the source of truth for product behaviour; `Context/product/platform-overview.md` summarises it and links here for depth.

## How to find an article

Use the site search first, then the sitemap. Both were tested with `curl -sL` on 2026-09-28 [S1]. We have not built `index.md`, because the search API already returns the title, URL, and module per article and stays current without a refresh.

- **The site search.** The help center's search returns JSON at `https://help.tallyfold.example/api/search?q=<terms>`, with `title`, `url`, `module`, and `updated` per result [S1]. Search for the customer's term and the glossary term, since customers often use an older name (for example "vendor portal" for Supplier hub).
- **The sitemap directly.** If search returns nothing useful, fetch `https://help.tallyfold.example/sitemap.xml` and match on the URL slug. Slugs follow `/<module>/<article-title>`, for example `/ordering/suggested-pars-how-they-are-calculated` [S1].

## How to fetch an article

Use `curl -sL <url>`. Help center links redirect from the short form (`/a/1234`) to the full slug, and without `-L` the fetch returns nothing. Articles render on the server, so the HTML contains the full text. For a cleaner read, append `?format=print`, which drops navigation and returns the article body only [S1].

## Which articles to trust

- **Current by default.** Every article outside the two sets below describes the product as shipped. Each article shows "Updated" with a date at the top; when two articles cover the same topic, trust the newer one [S1].
- **Tallyfold Lite (`/lite/`).** 38 articles about the retired free app. Never use them to describe current behaviour. They stay published because a few customers still search for Lite-era terms such as "count export email" [S2, S3].
- **Vendor portal (`/supplier-hub/vendor-portal-*`).** 11 articles from before the 2024 rename. They describe order confirmation without substitutions and without invoice match. Use the `/supplier-hub/` articles without the `vendor-portal` prefix instead [S2].
- **Group view.** Central order guides and transfers between locations ship in October 2026. Until the release notes go out, articles on those features carry a "Beta" label and describe behaviour that may change [S1, S3].
- **Integrations.** Articles for each POS connector name the POS. Check the "Last verified" line at the bottom, since a POS vendor's change can break a connector between article updates [S1, S3].

## Sources

- [S1] Tallyfold help center, its search API, and its sitemap, read and tested 2026-09-28. https://help.tallyfold.example
- [S2] Help center article inventory, dated 2026-09-30. `docs/help-center-inventory-2026-09-30.csv`
- [S3] The owner, 2026-09-30.
