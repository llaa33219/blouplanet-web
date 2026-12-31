# BLOUplanet Web

A static BLOUplanet site built with the FlatPlanet design system and Cloudflare Workers Static Assets.

## Run locally

```sh
npm install
npm run dev
```

`npm run dev` generates the HTML from `data/projects.json` and then starts `wrangler dev`.
To use another port, run `npx wrangler dev --port 8787`.

## Edit content

- Every official channel, category and project lives in `data/projects.json`.
- Each official channel sets its button colour with `bg` and `fg` palette tokens, and names an icon SVG under `public/assets/icons/` that the build inlines into the page.
- Third-party brand colours that are not in the FlatPlanet palette live in `public/assets/css/brands.css`, which the build links last. GitLab uses `--bp-brand-gitlab` (`#fc6d26`) with a `--fp-white` foreground.
- The official channels are GitHub, GitLab, Hugging Face, Bluesky and X.
- A project lists a `GitLab` link next to its `GitHub` link only where the project also exists on GitLab under the same name; `sponge-os` has no GitLab counterpart.
- Only projects with `featured` set to `true` appear in Latest Projects on the home page; `false` or missing shows them on the Models / Software / Datasets pages only. 10 of 19 are `true` right now.
- Project links must start with `https://`, and `category` must be an `id` listed in `categories`.
- Rebuild and check after editing.

```sh
npm run build
npm run check
npm test
```

The HTML under `public/` is generated output; do not edit it by hand.

## Deploy

```sh
npm run deploy
```

This deploys the static files in `public/` together with the Worker in `src/index.js`. Run `wrangler login` first to sign in to your Cloudflare account.

## License

Released under the Apache License 2.0. See [LICENSE](./LICENSE).

The platform icons in `public/assets/icons/` come from simple-icons 16.41.0 (CC0-1.0).