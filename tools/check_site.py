"""Acceptance checker for the static home page: python3 tools/check_site.py [root]."""
import html
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

TITLE = "Daymio — private period tracking"
SITE_URL = "https://alinastepanova.github.io/daymio-public/"
BUDGET = 1_000_000
REQUIRED_TEXT = [
    "Period tracking that",
    "stays on your phone.",
    "free on iPhone and Android",
    "isn't for sale.",
    "No cloud",
    "No ads, no trackers",
    "No account",
    "Nothing to sell",
    "Daymio is not a medical device or a contraceptive.",
    "A day, a month,",
    "Log a day in seconds",
    "Stays on your phone.",
    "Spot your patterns",
    "Keep a cycle diary",
    "Free on iPhone and Android.",
    "https://apps.apple.com/app/id6814633025",
    "https://play.google.com/store/apps/details?id=com.avs.daymio",
    "privacy/",
    "mailto:alina.stepanova.work@gmail.com",
    "https://www.cam.ac.uk/research/news/menstrual-tracking-app-data-is-a-gold-mine-for-advertisers-that-risks-womens-safety-report",
]

LINK_RELS = {"stylesheet", "icon", "apple-touch-icon", "preload", "preconnect", "dns-prefetch", "prefetch", "modulepreload", "manifest"}
CSS_URL = re.compile(r"url\(\s*['\"]?([^'\")]+?)['\"]?\s*\)")


def srcset_urls(value):
    return [part.split()[0] for part in value.split(",") if part.strip()]


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs = []  # URLs that must be local and exist
        self.stylesheets = []
        self.scripts = []
        self.style_blocks = []
        self.hrefs = []
        self.images = []  # (img attrs, [candidate urls]) per <img>
        self.meta = {}
        self.rels = set()
        self.lang = None
        self.title = ""
        self._in_title = False
        self._in_style = False
        self._picture_sources = None

    def handle_starttag(self, tag, attrs):
        attrs = {name: value or "" for name, value in attrs}
        if tag == "html":
            self.lang = attrs.get("lang")
        elif tag == "title":
            self._in_title = True
        elif tag == "style":
            self._in_style = True
            self.style_blocks.append("")
        elif tag == "meta":
            key = attrs.get("property") or attrs.get("name")
            if key:
                self.meta[key] = attrs.get("content", "")
        elif tag == "link":
            rels = set(attrs.get("rel", "").lower().split())
            self.rels |= rels
            if rels & LINK_RELS and "href" in attrs:
                self.refs.append(attrs["href"])
                if "stylesheet" in rels:
                    self.stylesheets.append(attrs["href"])
        elif tag == "script" and "src" in attrs:
            self.refs.append(attrs["src"])
            self.scripts.append(attrs["src"])
        elif tag == "picture":
            self._picture_sources = []
        elif tag == "source":
            urls = srcset_urls(attrs.get("srcset", "")) + ([attrs["src"]] if "src" in attrs else [])
            self.refs += urls
            if self._picture_sources is not None:
                self._picture_sources += urls
        elif tag == "img":
            urls = srcset_urls(attrs.get("srcset", "")) + ([attrs["src"]] if "src" in attrs else [])
            self.refs += urls
            self.images.append((attrs, (self._picture_sources or []) + urls))
        if "href" in attrs and tag != "link":
            self.hrefs.append(attrs["href"])

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        elif tag == "style":
            self._in_style = False
        elif tag == "picture":
            self._picture_sources = None

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        elif self._in_style:
            self.style_blocks[-1] += data


def is_external(value):
    return value.startswith(("http:", "https:", "//"))


def local_path(base_dir, value):
    return base_dir / urlsplit(value).path


def is_checkable(value):
    return bool(value) and not value.startswith(("data:", "#"))


def check_references(base_dir, refs, source, problems):
    """Return local files found; record external and missing references."""
    found = []
    for value in refs:
        if not is_checkable(value):
            continue
        if is_external(value):
            problems.append(f"external: {value} (in {source})")
            continue
        path = local_path(base_dir, value)
        if path.is_file():
            found.append(path)
        else:
            problems.append(f"missing: {value} (in {source})")
    return found


def check_local_links(base_dir, hrefs, source, problems):
    """Relative <a href> targets must be a file or a directory with an index.html."""
    for value in hrefs:
        if not value or value.startswith(("#", "mailto:", "tel:", "data:")) or is_external(value):
            continue
        link_path = urlsplit(value).path
        if not link_path:
            continue
        path = base_dir / link_path
        if path.is_file() or (path.is_dir() and (path / "index.html").is_file()):
            continue
        problems.append(f"missing: link {value} (in {source})")


def check_head(parser, root, problems):
    if parser.lang != "en":
        problems.append('head: <html lang="en"> is missing')
    if parser.title.strip() != TITLE:
        problems.append(f"head: title is {parser.title.strip()!r}, expected {TITLE!r}")
    meta = parser.meta
    if not meta.get("description", "").strip():
        problems.append("head: meta description is missing or empty")
    for key in ("og:title", "og:description"):
        if not meta.get(key, "").strip():
            problems.append(f"head: {key} is missing or empty")
    if meta.get("og:url") != SITE_URL:
        problems.append(f"head: og:url must be {SITE_URL}")
    image = meta.get("og:image", "")
    if not image.startswith(SITE_URL):
        problems.append(f"head: og:image must be an absolute {SITE_URL}... URL")
    elif not local_path(root, image[len(SITE_URL):]).is_file():
        problems.append(f"head: og:image file missing: {image[len(SITE_URL):]}")
    if meta.get("twitter:card") != "summary_large_image":
        problems.append("head: twitter:card must be summary_large_image")
    for rel in ("icon", "apple-touch-icon"):
        if rel not in parser.rels:
            problems.append(f'head: <link rel="{rel}"> is missing')


def check_images(parser, problems):
    for attrs, _ in parser.images:
        name = attrs.get("src", "<no src>")
        if not attrs.get("alt", "").strip():
            problems.append(f"img: {name} needs a non-empty alt")
        if not (attrs.get("width", "").isdigit() and attrs.get("height", "").isdigit()):
            problems.append(f"img: {name} needs integer width and height")


def check_text(source, problems):
    text = html.unescape(source)
    for item in REQUIRED_TEXT:
        if item not in text:
            problems.append(f"text: missing required text {item!r}")


def file_size(path):
    return path.stat().st_size


def weight(page_path, parser, css_files, css_refs, scripts):
    """Bytes loaded on first view: lazy images are excluded."""
    total = file_size(page_path)
    counted = set(css_files) | set(css_refs) | set(scripts)
    total += sum(file_size(path) for path in counted)
    for attrs, candidates in parser.images:
        if attrs.get("loading") == "lazy":
            continue
        sizes = [
            file_size(path)
            for value in candidates
            if is_checkable(value) and not is_external(value)
            for path in [local_path(page_path.parent, value)]
            if path.is_file()
        ]
        total += max(sizes, default=0)
    return total


def check_page(root, page="index.html"):
    root = Path(root)
    page_path = root / page
    source = page_path.read_text(encoding="utf-8")
    parser = PageParser()
    parser.feed(source)
    problems = []

    ref_files = check_references(page_path.parent, parser.refs, page, problems)
    stylesheet_paths = {local_path(page_path.parent, value) for value in parser.stylesheets}
    css_files = [path for path in ref_files if path in stylesheet_paths]
    css_refs = []
    for block in parser.style_blocks:
        urls = CSS_URL.findall(block)
        css_refs += check_references(page_path.parent, urls, f"<style> in {page}", problems)
    for css_path in css_files:
        urls = CSS_URL.findall(css_path.read_text(encoding="utf-8"))
        css_refs += check_references(css_path.parent, urls, css_path.name, problems)

    for href in parser.hrefs:
        if href == "#" or "REPLACE" in href:
            problems.append(f"placeholder: href={href!r}")

    check_local_links(page_path.parent, parser.hrefs, page, problems)
    check_head(parser, root, problems)
    check_images(parser, problems)
    check_text(source, problems)

    scripts = [local_path(page_path.parent, v) for v in parser.scripts if is_checkable(v) and not is_external(v)]
    scripts = [path for path in scripts if path.is_file()]
    total = weight(page_path, parser, css_files, css_refs, scripts)
    if total > BUDGET:
        problems.append(f"budget: first-view weight {total} bytes exceeds {BUDGET}")
    return problems


def main(argv):
    root = Path(argv[1]) if len(argv) > 1 else Path(__file__).resolve().parent.parent
    problems = check_page(root)
    if not problems:
        print("OK")
        return 0
    for problem in problems:
        print(f"FAIL {problem}")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
