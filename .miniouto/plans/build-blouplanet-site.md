# Plan — BLOUplanet site (Cloudflare Workers + FlatPlanet design)

## Goal
An English-only Cloudflare Workers site with a floating top bar (Home / Models / Software /
Datasets), a hero carrying `images/image1.svg`, an official-channels row, and a "Latest Projects"
section (models + software), with a selectable set of featured projects for the home page and
one page per category.

## Scope (in / out)
In: static site served by a Worker (Workers Static Assets), FlatPlanet CSS/JS vendored
from `/home/luke/flatplanet-design`, three pages (home / models / software), a
data-driven project list with a `featured` flag, English-only copy.
Out: deployment (`wrangler deploy`), custom domain/DNS, CMS or admin UI for the
featured selection, analytics, i18n beyond the Korean copy.

## Constraints
- FlatPlanet five rules: 36px radius ceiling, zero gradients, hard down-right shadows
  only, three speeds, BLP colours only. Own CSS may only use FlatPlanet tokens and
  must not redefine `.fp-*` components.
- No runtime dependency, no framework. The only build step is `scripts/build.mjs` (Node, zero dependency) generating the HTML. Vendor the design system as-is.
- No commit / push / deploy without an explicit instruction. Exception given by the user on
  2026-12-20: publish this project as the public GitHub repository `llaa33219/blouplanet-web`
  under the Apache License 2.0. Nothing wider: no Cloudflare deploy, no other repository.
- Do not touch `/home/luke/flatplanet-design` (read-only source).

## Target files
- `wrangler.jsonc` [new] — Worker + static assets config
- `package.json` [new] — wrangler dev dependency and scripts
- `src/index.js` [new] — Worker entry (assets binding, 404 fallback)
- `public/index.html`, `public/models.html`, `public/software.html` [new]
- `public/assets/css/*` (5 files, vendored), `public/assets/js/flatplanet.js` [new]
- `public/assets/css/site.css` [new] — site-only layout on FlatPlanet tokens
- `public/images/image1.svg` [new] (hero logo), `public/images/logo.png` [new] (favicon: a 64x64
  downscale of the user's `images/logo.png`, 2,245 bytes; `public/images/favicon.svg` is the
  earlier SVG icon, now unused)
- `data/projects.json` [new] — single source of truth for every project
- `scripts/build.mjs` [new] — generates the four HTML pages from the data file
- `scripts/verify-site.py` [new] — link + markup + design-rule checker
- `scripts/verify-elevation.py` [new] — unmodified upstream verifier
- `src/index.js` [new] — Worker: trailing-slash redirect, asset pass-through, 404 page
- `tests/worker.test.mjs` [new] — node:test cases for the Worker
- `.gitignore`, `README.md`, `LICENSE` [new]

## Ordered steps
1. Scaffold Worker config + `package.json`; vendor FlatPlanet assets and the logo
   into `public/`. Verify: files present, `npx wrangler --version` works. — done
2. Write `data/projects.json` (models, software, official links). Verify: every URL
   from the request present. — done
3. Write `scripts/build.mjs`, `public/assets/css/site.css`, the three pages + 404.
   Verify: `python3 scripts/verify-site.py` passes. — done
4. Serve locally (`npx wrangler dev`) and check the real surface in a headless
   browser: screenshots at 1440 / 390, console errors, every link href. — done
5. Fix the Worker open redirect (`//evil.com/` → `Location: //evil.com`) and add
   `tests/worker.test.mjs`. Verify: `npm test`, live curl. — done
6. Home selection by per-project `featured` flag, showcase block removed, URL wrap
   instead of ellipsis, logo blend. Verify: `python3 scripts/verify-site.py`, browser.
   — done (editor f1f931); the verifier reads the category labels from the data file
7. Add a `GitLab` link to every project that has a public GitLab counterpart (16 of 17
   GitHub-linked projects; `sponge-os` has none). Verify: `npm run check`, `npm test`,
   and every new URL answers 200 on gitlab.com. — done (editor 6ae3a9)
8. Add GitLab to the official channels: `public/assets/icons/gitlab.svg` [new], one channel
   entry in `data/projects.json`, and a 5-column `.bp-channels` grid. Verify: `npm run
   check`, `npm test`, browser screenshots at 1440 / 1280 / 1200 / 1100 / 1024 / 390.
   — done (editor eb5368)
9. Update `README.md` for the GitLab channel and the per-project `GitLab` links.
   Verify: `npm run check` still passes (README is not generated). — done (editor eb5368)
10. Paint the GitLab channel tile GitLab orange: `public/assets/css/brands.css` [new]
   with `--bp-brand-gitlab: #fc6d26`, that one token added to the channel `bg`/`fg`
   whitelist in `scripts/build.mjs` and `scripts/verify-site.py`, the GitLab channel
   `bg` switched to it in `data/projects.json`, and `brands.css` linked last in the
   generated `<head>`. Verify: `npm run check`, `npm test`, a screenshot at 1440 showing
   the orange tile. — done (editor 8a7ac0); the parent sampled the tile at `#FC6D26`
11. White foreground on the GitLab tile, by the user's instruction: the channel `fg` in
   `data/projects.json` goes from `--fp-dark-ultra-deep` to `--fp-white`, and the README
   brand bullet follows. Verify: `npm run build`, `npm run check`, `npm test`, and a
   screenshot at 1440 showing white text on the orange tile. — done by the parent
12. Stop the channel URL breaking mid-segment between 1025px and 1240px: `scripts/build.mjs`
   adds a `<wbr>` after every `.` as well as after every `/` in the `bp-channel__url` span.
   Verify: `npm run build`, `npm run check`, `npm test`, screenshots at 1025 / 1050 / 1100 /
   1150 / 1220 / 1240 / 1260 / 390 with every URL line ending at a `/` or a `.`.
   — done (editor 4eea2d)

## Decisions
- Workers Static Assets (no bundler) over a framework: the design system is plain
  CSS/JS and the site is three pages.
- Project list is a data file with a per-project `featured` flag, not hardcoded markup,
  so the home lists can be curated by editing one field per project. A separate showcase
  block was built first and then removed: it duplicated projects on the home page.
- Pages are generated at build time by `scripts/build.mjs` (no client-side rendering):
  the pages are complete without JavaScript.
- `is-current` on the top bar is written by the generator per page.
- Own CSS uses `bp-` prefixed classes and FlatPlanet tokens only.
- The Worker 308 redirect collapses leading `/` and `\` so a protocol-relative path
  can never become a `Location` to another origin.
- The hero logo gets `mix-blend-mode: lighten` so its opaque black ground disappears
  into the inverse hero surface (a black box inside the dark card otherwise).
- The site is English only (`lang="en"`). It was first built in Korean because the copy in
  the request was Korean; the user then required English. The Pretendard webfont link was
  dropped with the Korean text.
- Each Official Channels entry is a FlatPlanet main button (`fp-btn`: no border, hard shadow)
  filled with a platform colour from the BLP palette, with the platform logo inlined as SVG
  painted in the foreground colour: GitHub `--fp-dark`, Hugging Face `--fp-yellow`, Bluesky
  `--fp-blue-logo-sky`, X `--fp-dark-ultra-deep`. Icons are simple-icons 16.41.0 (CC0-1.0) in
  `public/assets/icons/`. The URL wraps after a `/` (`<wbr>` + `overflow-wrap: break-word`).
- GitLab joins the official channels right after GitHub, because the project links list
  GitLab directly after GitHub.
- GitLab tile colour: the user rejected BLP White on 2026-12-31 and asked for the GitLab
  orange. The BLP palette has no orange token (`--fp-bg-orange` and `--fp-paper-orange`
  are near-white tints), `public/assets/css/site.css` may not contain hex, and
  `public/assets/css/tokens.css` is vendored byte-identical from
  `/home/luke/flatplanet-design`. So the orange lives in a new site-owned stylesheet,
  `public/assets/css/brands.css`, holding only third-party brand colours, linked last in
  the generated `<head>`. `data/projects.json` keeps naming tokens: the GitLab channel
  `bg` is `--bp-brand-gitlab` (`#fc6d26`) and its `fg` is `--fp-white`, both by the
  user's explicit instruction on 2026-12-31 (orange tile, white text). The three GitLab
  brand oranges are `#e24329`, `#fc6d26`, `#fca326` (read from the GitLab logo file and
  `design.gitlab.com`); the tile uses the middle one. Contrast of `#fefeff` on `#fc6d26`
  is 2.83:1, below WCAG AA 4.5:1 for normal text — reported to the user, who chose the
  brand look over the ratio.
  `scripts/build.mjs` and `scripts/verify-site.py` accept `--bp-brand-gitlab` in the
  channel `bg` whitelist; the hex ban in `verify-site.py` keeps its scope to `site.css`
  (that rule is about FlatPlanet surfaces, not third-party brand marks).
- The channel row goes from 4 to 5 columns so the fifth tile does not wrap onto a row of
  its own at 1025px and wider. The 2-column (<=1024px) and 1-column (<=560px) breakpoints
  stay as they are; the last row is then short by one tile, which is normal grid flow.
- `public/assets/icons/gitlab.svg` is the simple-icons 16.41.0 GitLab mark, byte-identical
  to the other icons in shape (one `viewBox`, one `<path>`), so `scripts/build.mjs` can
  inline it without any change to the generator. The mark is painted in the channel
  foreground colour, so on the orange tile it reads as a dark tanuki.
- The small overline labels (`fp-kicker`) are gone from every page at the user request; only
  the large headings remain.
- The intro copy was removed at the user's request: not in the hero, not in the data file,
  and no `<meta name="description">`.
- The second category is labelled "Software"; its `id` and URL stay `software`. I suggested
  "Open Source" for a while; the user decided on Software.
- Project descriptions are the user's own wording, in English. The first versions were the GitHub
  "About" texts; the user replaced the CWEM-KAN, MicroMixer and four Software descriptions
  (MicroMixer-1 to 5, Modelslist, sponge os, py-Vwayland, evogym-labs) on 2026-12-18. The English
  of the MicroMixer-1 to 5 lines is my translation of the user's Korean sentences.

## Verification commands
- `npm run build` twice — identical `sha256sum public/*.html`
- `python3 scripts/verify-site.py` — links, data completeness, design-rule scan
- `npm test` — Worker tests
- `npx wrangler dev --port 8796` (8787 is taken by a server this session did not start) +
  headless browser check of every page

## Definition of done
- [x] The home page renders with the floating top bar, hero logo, official channel buttons,
      divider, and Latest Projects section.
- [x] Models page lists all 7 model projects with every link from the request.
- [x] Software page (`/software`) lists all 10 projects.
- [x] Featured selection is controlled from `data/projects.json` (`featured` flag): 10 of 19
      are `true` (CWEM-KAN, WSKAN, MicroMixer-4; Modelslist, miniouto, outo-models, outo-llms,
      py-Vwayland; small-qa-en-10k, small-qa-en-1k). The home page shows only featured
      projects; each category page shows all.
- [x] Local Worker serves the four pages with no console errors and the verifier
      exits 0; the 404 page logs only its own 404 status.
- [x] Datasets page (`/datasets`) lists small-qa-en-10k and small-qa-en-1k with their
      Hugging Face links. Both are `featured`, so the home page shows them under a Datasets
      heading too; neither appears on the Models or Software pages.
- [x] The four-item navigation fits a 320px viewport (301px wide at 560px and narrower,
      441px above); verified at 10 widths on all four pages.
- [x] No Korean text in any generated page; every page is `lang="en"`.
- [x] No intro copy and no meta description anywhere.
- [x] Channel buttons: the four logos left of the name, the platform fill, no border and the
      main-button press. Verified in the browser at 1440 / 1280 / 390 and at 12 widths, with
      the painted icon pixels and the hover and active states checked.
- [x] No `fp-kicker` overline on any page.

## Blocked-stop condition
Stop and report if `npx wrangler dev` cannot start in this environment (no network
for the workerd binary) — the static files stay usable via any static server.

## Working set
- [x] Read FlatPlanet docs, tokens, component CSS, verifier rules
- [x] Render and inspect `images/image1.svg`
- [x] S1 scaffold + vendor
- [x] S2 data file
- [x] S3 pages + site CSS/JS
- [x] S4 verify on the real surface
- [x] S5 Worker open-redirect fix + tests
- [x] S6 featured flag (editor f1f931)
- [x] S7 final verification: `npm run check`, `npm test`, live Worker routes, headless
      Chromium at 1440 / 1280 / 390, independent comparison against the request
- [x] S8 English only (editor 7a9f96): copy, `lang="en"`, README, verifier rejects Korean
      text in a generated page; re-checked on the Worker at 8796 and in the browser
- [x] S9 channel logos, no intro (editors 8b8926, 0e145a)
- [x] S11 channel buttons in platform colours, overlines removed (editor 1dac61)
- [x] S12 favicon switched to `logo.png`, done by the parent (two known strings: the icon link
      in `scripts/build.mjs` and its check in `scripts/verify-site.py`)
- [x] S13 favicon reduced to 64x64 (37,526 -> 2,245 bytes), done by the parent
- [x] S10 home selection of 8 projects, done by the parent: the delegated editor run 421489
      failed with a provider rate limit (HTTP 429) before touching any file
- [x] S14 Datasets page (`/datasets`) with small-qa-en-10k and small-qa-en-1k, and a four-item
      navigation that fits 320px (editor d95a20)
- [x] S15 both datasets set `featured` so Latest Projects shows them too, done by the parent
      (two `featured` values in `data/projects.json` and one README sentence)
- [x] S17 per-project GitLab links (editor 6ae3a9): 16 `GitLab` entries in
      `data/projects.json`, regenerated pages; verified by the parent
- [x] S18 GitLab official channel + 5-column grid + README (editor eb5368); verified by the
      parent with headless Firefox at 1440 / 1280 / 1200 / 1100 / 1024 / 390
- [x] S19 GitLab orange tile (editor 8a7ac0): `public/assets/css/brands.css` [new] with
      `--bp-brand-gitlab: #fc6d26`, linked last in the generated `<head>`; the token added
      to the channel `bg` whitelist in `scripts/build.mjs` and `scripts/verify-site.py`;
      the parent sampled the rendered tile at `#FC6D26` at 1440 and 1100, other four tiles
      unchanged (`#00193D`, `#FFEA00`, `#00AFFF`, `#000309`)
- [x] S20 white foreground on the GitLab tile, by the user's instruction (parent): channel
      `fg` `--fp-dark-ultra-deep` -> `--fp-white`, README brand bullet follows; the parent
      confirmed white text on the orange tile at 1440

## Pending (feedback round)
- The English of the five MicroMixer descriptions, the four Software descriptions and the two
  dataset descriptions is my translation of the user's Korean wording; the user may want
  different phrasing.
- [x] S16 publish, authorized by the user on 2026-12-20: `LICENSE` (Apache-2.0), README License
  section, commit `da76c46`, public GitHub repository `llaa33219/blouplanet-web`. Done; GitHub
  reports the license as Apache-2.0. Not deployed to Cloudflare.
- Inter loads from Google Fonts; not self-hosted.
- Checked in headless Chromium only; Firefox and Safari were not checked.
- [x] The mid-segment channel URL break between 1025px and 1240px is fixed (editor 4eea2d):
  `scripts/build.mjs` now adds a `<wbr>` after every `.` as well as after every `/`, so the
  longest unbreakable unit drops from 21 characters (`llaa33219.bsky.social`) to 11
  (`huggingface`). The parent re-checked 1025 / 1050 / 1100 / 1150 / 1220 / 1240 / 1260 /
  1440 / 390 px: every URL line now ends at a `/` or a `.`. At 1025-1050px the Bluesky URL
  takes four lines and the Hugging Face title wraps to two; that is the tile's height
  growing, not a break inside a segment.
- No `wrangler dev` server is listening on 127.0.0.1:8787 any more (checked 2026-12-31,
  connection refused). The static files stay usable via any static server.
- The favicon is 64x64 and 2.2 KB, still with the opaque near-black background of the source, so
  a tab in light mode shows a dark square. A transparent background would need a source with
  transparency; the source PNG is fully opaque.
