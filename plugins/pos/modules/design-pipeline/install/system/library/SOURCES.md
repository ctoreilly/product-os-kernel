# Sources: where each layer of the product lives

> Sample. Replace the rows below with your own repositories and paths, then delete this line.

Look up the area and the layer here before opening a repository. A row names the repo and path that owns the layer and how the edge was verified, so it can be rechecked without repeating the search. Build it backwards from the host app, and record nothing from a repo name alone. The brief writer and pass 1 use it to locate code; pass 3 extracts from it, and every lookup it fails to answer becomes a row here.

## Precedence

When two sources disagree about how something looks, the higher one wins.

1. The production skin, if the product loads a stylesheet over every page. Where it has a rule, an area's own styles are not what ships.
2. The area repo, or for a legacy page the embedded app that renders it.
3. The host app: the outer shell, navigation, and the theme native areas render with.
4. The shared component library. On a legacy page, the older base library it was built on, which the embedded app's own styles override.
5. Figma, only for what is not yet built.

Delete the levels your product does not have, and say so here.

## How an area resolves

Write down the route from the product's navigation to the repo that renders each page, so the next lookup can follow it. A typical route: the host app's navigation definition lists the areas; each area is served by a repo that declares it (a module federation name, a route table, a package); that repo's routes say which pages it renders itself and which it hands to a legacy app. Where a URL does not name the repo, take a class name or selector from the page and search for it, for example `gh search code "<selector>" --owner <your org>`, and record the selector used so the edge can be rechecked.

## Shared layers

| Layer | Repo | Path | Owns | Verified by |
|---|---|---|---|---|
| App bar | `<org>/<host-app>` | `src/components/AppBar.tsx` | App bar layout and every control it composes | Read; built as an extracted page |

## Areas

One heading per area of the product, with the repo that serves it, then a table of its pages.

### `<Area>`

| Page | Kind | Repo and path | Skin | Verified by |
|---|---|---|---|---|
| List page | Native | `<org>/<area-repo> src/containers/List/` | none | Route table read |

## Open

Rows marked UNVERIFIED, and edges that depend on a feature flag, so a rebuild knows which generation of a page it is matching.

## How to fill it

Start from the host app. Find the navigation definition that lists the areas, then for each area find the repo that declares it and read its routes. Fill Shared layers first (app bar, navigation, theme, component library, typography, toasts), because every page uses them. Add an area's pages when a run first needs them rather than mapping the whole product up front; pass 3's `SOURCES-LOG.md` lists the lookups this file should have answered, and each becomes a row.
