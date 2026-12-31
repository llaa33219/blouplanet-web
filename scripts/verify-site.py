#!/usr/bin/env python3
"""Static checks for the BLOUplanet generated site."""
import glob
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUBLIC = ROOT / "public"
FP_ASSETS = Path("/home/luke/flatplanet-design/assets")
failures = []


def fail(message):
    failures.append(message)


def load_verifier():
    spec = importlib.util.spec_from_file_location("verify_elevation", ROOT / "scripts" / "verify-elevation.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs = []
        self.srcs = []
        self.h1_count = 0
        self.current_nav = []
        self.text_parts = []
        self._in_nav = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "href" in attrs:
            self.hrefs.append(attrs["href"])
        if "src" in attrs:
            self.srcs.append(attrs["src"])
        if tag == "h1":
            self.h1_count += 1
        if tag == "nav":
            self._in_nav = True
        if self._in_nav and tag == "a":
            self.current_nav.append((attrs.get("href"), "is-current" in attrs.get("class", "").split(), attrs.get("aria-current")))

    def handle_endtag(self, tag):
        if tag == "nav":
            self._in_nav = False

    def handle_data(self, data):
        self.text_parts.append(data)


def run():
    data_path = ROOT / "data" / "projects.json"
    try:
        data = json.loads(data_path.read_text(encoding="utf-8"))
    except Exception as exc:
        fail(f"cannot read data/projects.json: {exc}")
        return

    channels = data.get("channels", [])
    projects = data.get("projects", [])
    categories = data.get("categories", [])
    if "intro" in data.get("site", {}):
        fail("data/projects.json site must not contain intro")
    if "description" in data.get("site", {}):
        fail("data/projects.json site must not contain description")
    for channel in channels:
        if not channel.get("icon"):
            fail(f"channel {channel['title']} must have a non-empty icon")
    channel_tokens = {"--fp-dark", "--fp-dark-ultra-deep", "--fp-white", "--fp-yellow", "--fp-blue-logo-sky", "--bp-brand-gitlab"}
    for channel in channels:
        for key in ("bg", "fg"):
            if channel.get(key) not in channel_tokens:
                fail(f"channel {channel['title']} {key} must be a palette token in {sorted(channel_tokens)}")
    for category in categories:
        if "kicker" in category:
            fail(f"category {category['id']} must not have a kicker")
    if "showcase" in data:
        fail("data/projects.json must not contain showcase")
    for project in projects:
        if "featured" in project and not isinstance(project["featured"], bool):
            fail(f"project {project['id']} featured must be true or false")
    featured_projects = [p for p in projects if p.get("featured") is True]
    non_featured_projects = [p for p in projects if p.get("featured") is not True]

    expected_hrefs = [channel["url"] for channel in channels]
    expected_hrefs.extend(link["url"] for project in featured_projects for link in project.get("links", []))
    expected_hrefs.extend(["/"] + [f"/{c['id']}" for c in categories])
    data_urls = {channel["url"] for channel in channels}
    data_urls.update(link["url"] for project in projects for link in project.get("links", []))
    for href in expected_hrefs:
        if href.startswith("https://") and href not in data_urls:
            fail(f"href missing from data/projects.json: {href}")

    home_path = PUBLIC / "index.html"
    if not home_path.exists():
        fail("public/index.html is missing (run node scripts/build.mjs)")
        return

    page_paths = [home_path] + [PUBLIC / f"{c['id']}.html" for c in categories] + [PUBLIC / "404.html"]
    pages = {}
    for path in page_paths:
        if not path.exists():
            fail(f"missing generated page: {path.relative_to(ROOT)}")
            continue
        parser = PageParser()
        raw = path.read_text(encoding="utf-8")
        parser.feed(raw)
        pages[path.name] = (raw, parser)

        if '<meta name="description"' in raw:
            fail(f"{path.name}: must not contain meta description")
        if parser.h1_count != 1:
            fail(f"{path.name}: expected exactly one <h1>, found {parser.h1_count}")
        if '<html lang="en">' not in raw:
            fail(f"{path.name}: missing lang=\"en\"")
        if re.search(r"[\u3131-\u318e\uac00-\ud7a3]", raw):
            fail(f"{path.name}: contains Korean text; the site is English only")
        if '<link rel="icon" type="image/png" href="/images/logo.png">' not in raw:
            fail(f"{path.name}: missing favicon link")
        if "fp-kicker" in raw:
            fail(f"{path.name}: must not contain fp-kicker")

        for ref in parser.hrefs + parser.srcs:
            if not ref.startswith("/"):
                continue
            rel = ref.split("#", 1)[0].split("?", 1)[0]
            if rel == "/":
                target = PUBLIC / "index.html"
            elif rel.endswith(".html"):
                target = PUBLIC / rel.lstrip("/")
            else:
                candidate_html = PUBLIC / f"{rel.lstrip('/')}.html"
                candidate_file = PUBLIC / rel.lstrip("/")
                target = candidate_html if candidate_html.exists() else candidate_file
            if not target.is_file():
                fail(f"{path.name}: unresolved root-relative reference {ref} -> {target.relative_to(ROOT)}")

    if "index.html" in pages:
        home_raw, home_parser = pages["index.html"]
        for href in expected_hrefs:
            if href not in home_parser.hrefs:
                fail(f"home page missing href: {href}")
        if "bp-hero__intro" in home_raw:
            fail("home page must not contain bp-hero__intro")
        for channel in channels:
            if channel["title"] not in home_raw:
                fail(f"home page missing channel title: {channel['title']}")
            expected_tag = (
                f'<a class="fp-btn bp-channel" href="{channel["url"]}" '
                f'style="--fp-btn-bg: var({channel["bg"]}); --fp-btn-fg: var({channel["fg"]});">'
            )
            if expected_tag not in home_raw:
                fail(f"home page missing channel button: {expected_tag}")
            if f'<span class="bp-channel__title">{channel["title"]}</span>' not in home_raw:
                fail(f"home page missing channel title: {channel['title']}")
        if home_raw.count('<svg class="bp-channel__icon"') != len(channels):
            fail("home page channel icon count mismatch")
        if 'class="fp-list__item bp-channel"' in home_raw or '<img class="bp-channel__icon"' in home_raw:
            fail("home page still contains the old channel tile markup")
        home_titles = set(re.findall(r'<div class="fp-list__title">([^<]+)</div>', home_raw))
        for project in featured_projects:
            if project["name"] not in home_titles:
                fail(f"home page missing featured project name: {project['name']}")
            for link in project.get("links", []):
                if link["url"] not in home_parser.hrefs:
                    fail(f"home page missing featured project href: {link['url']}")
        for project in non_featured_projects:
            if project["name"] in home_titles:
                fail(f"home page must not contain non-featured project name: {project['name']}")
            for link in project.get("links", []):
                if link["url"] in home_parser.hrefs:
                    fail(f"home page must not contain non-featured project href: {link['url']}")
        if "bp-showcase" in home_raw:
            fail("home page must not contain bp-showcase")

        nav_targets = ["/"] + [f"/{c['id']}" for c in categories]
        if [n[0] for n in home_parser.current_nav] != nav_targets:
            fail("home nav links do not match the categories in data/projects.json")
        if sum(1 for _, cur, aria in home_parser.current_nav if cur) != 1 or home_parser.current_nav[0][1:] != (True, "page"):
            fail("home nav must mark only Home with is-current and aria-current=\"page\"")

    for category in categories:
        page_name = f"{category['id']}.html"
        if page_name not in pages:
            continue
        raw, parser = pages[page_name]
        if f"<title>{category['label']} — BLOUplanet</title>" not in raw:
            fail(f"{page_name}: wrong <title>")
        for project in [p for p in projects if p["category"] == category["id"]]:
            if project["name"] not in raw:
                fail(f"{page_name}: missing project name {project['name']}")
            for link in project.get("links", []):
                if link["url"] not in parser.hrefs:
                    fail(f"{page_name}: missing href {link['url']}")
        current = [n for n in parser.current_nav if n[1]]
        if len(current) != 1 or current[0][0] != f"/{category['id']}" or current[0][2] != "page":
            fail(f"{page_name}: current nav item must be /{category['id']}")

    if "404.html" in pages:
        raw, _ = pages["404.html"]
        if "Page not found" not in raw or '<title>Page not found — BLOUplanet</title>' not in raw:
            fail("404.html missing message or title")

    if not FP_ASSETS.is_dir():
        print(f"NOTE: {FP_ASSETS} not found; skipping byte-identical vendored file check")
    else:
        vendored = [
            "css/tokens.css",
            "css/base.css",
            "css/elevation.css",
            "css/components.css",
            "css/components-2.css",
            "js/flatplanet.js",
        ]
        for rel in vendored:
            local_file = PUBLIC / "assets" / rel
            upstream_file = FP_ASSETS / rel
            if not local_file.exists() or local_file.read_bytes() != upstream_file.read_bytes():
                fail(f"vendored file differs from upstream: {rel}")

    site_css_path = PUBLIC / "assets" / "css" / "site.css"
    if not site_css_path.exists():
        fail("public/assets/css/site.css is missing")
    else:
        site_css = re.sub(r"/\*.*?\*/", "", site_css_path.read_text(encoding="utf-8"), flags=re.S)
        for selector in re.findall(r"([^{}]+)\{", site_css):
            if re.search(r"\.fp-[a-zA-Z0-9_-]+", selector):
                fail(f"site.css must not write a .fp-* selector: {selector.strip()}")
        if re.search(r"#[0-9a-fA-F]{3,8}\b|\brgba?\(", site_css):
            fail("site.css must not use hex or rgb()/rgba() colours")
        if "gradient(" in site_css:
            fail("site.css must not use gradients")
        for match in re.finditer(r"box-shadow\s*:\s*([^;]+);", site_css):
            value = match.group(1).strip()
            if value == "none":
                continue
            parts = value.split()
            if len(parts) != 4 or parts[0] != parts[1] or not parts[0].endswith("px") or float(parts[0][:-2]) <= 0 or parts[3] != "var(--fp-shadow-color-sub)":
                fail(f"site.css box-shadow must be Npx Npx 0 var(--fp-shadow-color-sub): {value}")
        for match in re.finditer(r"border-radius\s*:\s*([^;]+);", site_css):
            value = match.group(1).strip()
            if not (value.startswith("var(--fp-radius") or value in ("0", "50%")):
                fail(f"site.css invalid border-radius: {value}")
            for num in re.findall(r"(\d+(?:\.\d+)?)px", value):
                if float(num) > 36:
                    fail(f"site.css radius exceeds 36px: {value}")
        for match in re.finditer(r"(?:transition|animation)[^:]*:\s*([^;]+);", site_css):
            value = match.group(1)
            for token in re.findall(r"var\((--fp-duration-[a-z]+)\)|(\d+(?:\.\d+)?m?s)", value):
                dur = token[0] or token[1]
                if dur not in ("--fp-duration-fast", "--fp-duration-default", "--fp-duration-slow"):
                    fail(f"site.css disallowed duration: {dur}")

    try:
        verifier = load_verifier()
        verifier.CSS = sorted(glob.glob(str(PUBLIC / "assets" / "css" / "*.css")))
        verifier.main()
    except SystemExit as exc:
        if exc.code != 0:
            fail(f"FlatPlanet elevation verifier failed (exit {exc.code})")

    for script in ["src/index.js", "scripts/build.mjs"]:
        proc = subprocess.run(["node", "--check", str(ROOT / script)], capture_output=True, text=True)
        if proc.returncode != 0:
            fail(f"node --check {script} failed: {proc.stderr.strip()}")

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        (tmp_path / "scripts").mkdir()
        (tmp_path / "data").mkdir()
        (tmp_path / "scripts" / "build.mjs").write_bytes((ROOT / "scripts" / "build.mjs").read_bytes())
        icons_dir = tmp_path / "public" / "assets" / "icons"
        icons_dir.mkdir(parents=True)
        for channel in channels:
            (icons_dir / Path(channel["icon"]).name).write_bytes((PUBLIC / "assets" / "icons" / Path(channel["icon"]).name).read_bytes())

        def build_variant(name, models_featured, software_featured):
            variant = json.loads(json.dumps(data))
            featured_by_category = {"models": models_featured, "software": software_featured}
            for project in variant["projects"]:
                project["featured"] = featured_by_category.get(project["category"], False)
            (tmp_path / "data" / "projects.json").write_text(json.dumps(variant, ensure_ascii=False), encoding="utf-8")
            proc = subprocess.run(["node", str(tmp_path / "scripts" / "build.mjs")], capture_output=True, text=True)
            if proc.returncode != 0:
                fail(f"temp build ({name}) failed: {proc.stderr.strip()}")
                return None, {}
            tmp_public = tmp_path / "public"
            return (tmp_public / "index.html").read_text(encoding="utf-8"), {
                category["id"]: (tmp_public / f"{category['id']}.html").read_text(encoding="utf-8")
                for category in categories
            }

        label_by_id = {c["id"]: c["label"] for c in categories}
        models_label = label_by_id.get("models")
        software_label = label_by_id.get("software")

        none_home, category_pages = build_variant("all-false", False, False)
        if none_home is not None:
            if 'id="projects-title"' in none_home or 'role="separator"' in none_home:
                fail("all-false: home must omit the Latest Projects section and divider")
            for project in [p for p in projects if p["category"] == "models"]:
                if project["name"] not in category_pages.get("models", ""):
                    fail(f"all-false: models.html missing project name {project['name']}")
        models_only, _ = build_variant("models-true-software-false", True, False)
        if models_only is not None:
            if f">{models_label}</h3>" not in models_only or f">{software_label}</h3>" in models_only:
                fail("models-only: home must show the models heading and omit the software heading")
            for project in [p for p in projects if p["category"] == "software"]:
                if project["name"] in models_only:
                    fail(f"models-only: home must not contain software project {project['name']}")

        software_only, _ = build_variant("models-false-software-true", False, True)
        if software_only is not None:
            if f">{software_label}</h3>" not in software_only or f">{models_label}</h3>" in software_only:
                fail("software-only: home must show the software heading and omit the models heading")
            for project in [p for p in projects if p["category"] == "models"]:
                if project["name"] in software_only:
                    fail(f"software-only: home must not contain model project {project['name']}")

run()
if failures:
    print(f"verify-site: FAILED ({len(failures)} issues)")
    for item in failures:
        print(f"  ✗ {item}")
    sys.exit(1)
print("verify-site: all checks passed")