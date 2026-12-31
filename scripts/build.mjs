import { readFileSync, writeFileSync, mkdirSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const outDir = join(root, "public");

function fail(message) {
  throw new Error(`build.mjs: ${message}`);
}

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, (ch) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  })[ch]);
}

function channelUrlText(url) {
  try {
    return new URL(url).host + new URL(url).pathname.replace(/\/$/, "");
  } catch {
    return url.replace(/^https:\/\//, "");
  }
}

const CHANNEL_COLOR_TOKENS = new Set([
  "--fp-dark",
  "--fp-dark-ultra-deep",
  "--fp-white",
  "--fp-yellow",
  "--fp-blue-logo-sky",
  "--bp-brand-gitlab",
]);

function renderChannelIcon(iconPath) {
  let svg;
  try {
    svg = readFileSync(join(outDir, iconPath), "utf8");
  } catch {
    fail(`channel icon not found: ${iconPath}`);
  }
  const viewBox = /viewBox="([^"]+)"/.exec(svg)?.[1];
  const paths = [...svg.matchAll(/<path d="([^"]+)"\/>/g)].map((match) => match[1]);
  if (!viewBox || !paths.length || paths.some((d) => /[<>&"]/.test(d))) {
    fail(`channel icon is not a single-viewBox path svg: ${iconPath}`);
  }
  return `<svg class="bp-channel__icon" viewBox="${viewBox}" aria-hidden="true" focusable="false">${paths.map((d) => `<path fill="currentColor" d="${d}"/>`).join("")}</svg>`;
}

let data;
try {
  data = JSON.parse(readFileSync(join(root, "data", "projects.json"), "utf8"));
} catch (error) {
  fail(`cannot read data/projects.json: ${error.message}`);
}

const categories = Array.isArray(data.categories) ? data.categories : [];
const categoryIds = new Set(categories.map((category) => category.id));
const projects = Array.isArray(data.projects) ? data.projects : [];
const projectById = new Map();

for (const project of projects) {
  if (projectById.has(project.id)) fail(`duplicate project id: ${project.id}`);
  if (!categoryIds.has(project.category)) {
    fail(`project "${project.id}" has unknown category "${project.category}"`);
  }
  if (project.featured !== undefined && typeof project.featured !== "boolean") {
    fail(`project "${project.id}" featured must be true or false`);
  }
  for (const link of project.links ?? []) {
    if (!link.url.startsWith("https://")) {
      fail(`project "${project.id}" link URL must start with https://: ${link.url}`);
    }
  }
  projectById.set(project.id, project);
}

for (const channel of data.channels ?? []) {
  if (!channel.url.startsWith("https://")) {
    fail(`channel "${channel.title}" link URL must start with https://: ${channel.url}`);
  }
  if (typeof channel.icon !== "string" || !channel.icon.startsWith("/assets/icons/") || !channel.icon.endsWith(".svg")) {
    fail(`channel "${channel.title}" icon must be a .svg path starting with /assets/icons/: ${channel.icon}`);
  }
  for (const key of ["bg", "fg"]) {
    if (!CHANNEL_COLOR_TOKENS.has(channel[key])) {
      fail(`channel "${channel.title}" ${key} must be one of: ${[...CHANNEL_COLOR_TOKENS].join(", ")}; got: ${channel[key]}`);
    }
  }
}

function renderNav(currentId) {
  const items = [
    { id: "home", href: "/", label: "Home" },
    ...categories.map((category) => ({
      id: category.id,
      href: `/${category.id}`,
      label: category.label,
    })),
  ];
  const links = items.map((item) => {
    const current = item.id === currentId;
    const cls = current ? "fp-btn fp-btn--sub bp-topbar__link is-current" : "fp-btn fp-btn--sub bp-topbar__link";
    const aria = current ? ' aria-current="page"' : "";
    return `  <a class="${cls}" href="${escapeHtml(item.href)}"${aria}>${escapeHtml(item.label)}</a>`;
  });
  return `<nav class="fp-island-nav bp-topbar" aria-label="Primary navigation">\n${links.join("\n")}\n</nav>`;
}

function renderLinks(links) {
  return `<div class="bp-project__links">\n${links.map((link) =>
    `          <a class="fp-btn fp-btn--sub fp-btn--sm" href="${escapeHtml(link.url)}">${escapeHtml(link.label)}</a>`
  ).join("\n")}\n        </div>`;
}

function renderProject(project) {
  const meta = project.description && project.description !== "(none)"
    ? `\n          <div class="fp-list__meta">${escapeHtml(project.description)}</div>`
    : "";
  return `      <div class="fp-list__item bp-project">
        <div class="fp-list__content">
          <div class="fp-list__title">${escapeHtml(project.name)}</div>${meta}
        </div>
        ${renderLinks(project.links)}
      </div>`;
}

function renderProjectList(items) {
  return `<div class="fp-list bp-projects">\n${items.map(renderProject).join("\n")}\n    </div>`;
}

function renderHead(title) {
  const siteName = data.site.name;
  const fullTitle = title ? `${escapeHtml(title)} — ${escapeHtml(siteName)}` : escapeHtml(siteName);
  return `  <head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>${fullTitle}</title>
    <link rel="icon" type="image/png" href="/images/logo.png">
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap" rel="stylesheet">
    <link rel="stylesheet" href="/assets/css/tokens.css">
    <link rel="stylesheet" href="/assets/css/base.css">
    <link rel="stylesheet" href="/assets/css/elevation.css">
    <link rel="stylesheet" href="/assets/css/components.css">
    <link rel="stylesheet" href="/assets/css/components-2.css">
    <link rel="stylesheet" href="/assets/css/site.css">
    <link rel="stylesheet" href="/assets/css/brands.css">
  </head>`;
}

function renderPage({ currentId, title, main }) {
  return `<!doctype html>
<html lang="en">
${renderHead(title)}
  <body>
${renderNav(currentId)}
    <main class="fp-container fp-container--wide bp-main">
${main}
    </main>
    <script src="/assets/js/flatplanet.js" defer></script>
  </body>
</html>
`;
}

function renderHome() {
  const channels = data.channels.map((channel) => `      <a class="fp-btn bp-channel" href="${escapeHtml(channel.url)}" style="--fp-btn-bg: var(${channel.bg}); --fp-btn-fg: var(${channel.fg});">
        ${renderChannelIcon(channel.icon)}
        <span class="bp-channel__text">
          <span class="bp-channel__title">${escapeHtml(channel.title)}</span>
          <span class="bp-channel__url">${escapeHtml(channelUrlText(channel.url)).replaceAll("/", "/<wbr>").replaceAll(".", ".<wbr>")}</span>
        </span>
      </a>`).join("\n");

  const categorySections = categories.map((category) => {
    const items = projects.filter((project) => project.category === category.id && project.featured);
    if (!items.length) return "";
    return `    <h3 class="bp-subhead">${escapeHtml(category.label)}</h3>\n    ${renderProjectList(items)}`;
  }).filter(Boolean).join("\n");
  const projectsSection = categorySections
    ? `    <div class="fp-divider fp-divider--plain" role="separator"></div>
    <section class="fp-section" aria-labelledby="projects-title">
      <div class="fp-section__head"><h2 class="fp-section__title" id="projects-title">Latest Projects</h2></div>
${categorySections}
    </section>`
    : "";

  return renderPage({
    currentId: "home",
    title: "",
    main: `    <section class="bp-hero">
      <h1 class="bp-hero__brand"><img class="bp-hero__logo" src="${escapeHtml(data.site.logo.src)}" alt="${escapeHtml(data.site.logo.alt)}" width="4895" height="1415"></h1>
    </section>
    <section class="fp-section" aria-labelledby="channels-title">
      <div class="fp-section__head"><h2 class="fp-section__title" id="channels-title">Official Channels</h2></div>
      <div class="bp-channels">
${channels}
      </div>
    </section>${projectsSection ? `\n${projectsSection}` : ""}`,
  });
}

function renderCategory(category) {
  const items = projects.filter((project) => project.category === category.id);
  return renderPage({
    currentId: category.id,
    title: category.label,
    main: `    <section class="fp-section" aria-labelledby="category-title">
      <div class="fp-section__head"><h1 class="fp-section__title" id="category-title">${escapeHtml(category.label)}</h1></div>
      ${renderProjectList(items)}
    </section>`,
  });
}

function renderNotFound() {
  return renderPage({
    currentId: "",
    title: "Page not found",
    main: `    <section class="fp-section">
      <div class="fp-panel bp-not-found">
        <h1 class="fp-section__title">Page not found</h1>
        <a class="fp-btn fp-btn--sub" href="/">Back to home</a>
      </div>
    </section>`,
  });
}

mkdirSync(outDir, { recursive: true });
writeFileSync(join(outDir, "index.html"), renderHome());
for (const category of categories) {
  writeFileSync(join(outDir, `${category.id}.html`), renderCategory(category));
}
writeFileSync(join(outDir, "404.html"), renderNotFound());
console.log(`Built index.html, ${categories.map((c) => `${c.id}.html`).join(", ")}, 404.html`);