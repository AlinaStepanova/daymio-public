import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_site import REQUIRED_TEXT, SITE_URL, TITLE, check_page


def good_page(extra_body="", extra_head="", omit_text=None):
    text = [item for item in REQUIRED_TEXT if item != omit_text]
    links = " ".join(
        f'<a href="{item}">x</a>' if item.startswith(("http", "mailto", "privacy")) else f"<p>{item}</p>"
        for item in text
    )
    return f"""<!doctype html>
<html lang="en"><head>
<title>{TITLE}</title>
<meta name="description" content="Private period tracking.">
<meta property="og:title" content="Daymio">
<meta property="og:description" content="Private.">
<meta property="og:url" content="{SITE_URL}">
<meta property="og:image" content="{SITE_URL}assets/og.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="assets/icon.png">
<link rel="apple-touch-icon" href="assets/icon.png">
<link rel="stylesheet" href="style.css?v=2">
{extra_head}
</head><body>{links}{extra_body}</body></html>"""


def write_site(root, page=None, css="body{margin:0}", files=None):
    root = Path(root)
    (root / "assets").mkdir(exist_ok=True)
    (root / "index.html").write_text(page if page is not None else good_page())
    (root / "style.css").write_text(css)
    (root / "privacy").mkdir(exist_ok=True)
    (root / "privacy" / "index.html").write_text("<!doctype html>")
    for name in ("assets/og.png", "assets/icon.png"):
        (root / name).write_bytes(b"x")
    for name, size in (files or {}).items():
        (root / name).write_bytes(b"x" * size)


class CheckPageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)

    def problems(self, **kwargs):
        write_site(self.root, **kwargs)
        return check_page(self.root)

    def test_good_page_passes(self):
        self.assertEqual(self.problems(), [])

    def test_external_resource_fails(self):
        page = good_page(
            extra_body='<img src="https://x.test/a.png" alt="a" width="1" height="1">',
            extra_head='<link rel="stylesheet" href="//cdn.test/a.css">',
        )
        css = "@font-face{src:url(https://fonts.test/a.woff2)}"
        found = [p for p in self.problems(page=page, css=css) if "external" in p]
        self.assertEqual(len(found), 3, found)

    def test_missing_local_file_fails(self):
        page = good_page(extra_body='<img src="assets/none.webp?v=2" alt="a" width="1" height="1">')
        found = [p for p in self.problems(page=page) if "missing" in p]
        self.assertEqual(len(found), 1, found)
        self.assertIn("assets/none.webp", found[0])

    def test_query_string_ignored_when_resolving(self):
        page = good_page(extra_body='<img src="assets/icon.png?v=2" alt="a" width="1" height="1">')
        self.assertEqual(self.problems(page=page), [])

    def test_img_needs_alt_and_size(self):
        no_alt = good_page(extra_body='<img src="assets/icon.png" width="1" height="1">')
        no_size = good_page(extra_body='<img src="assets/icon.png" alt="a">')
        self.assertEqual(len(self.problems(page=no_alt)), 1)
        self.assertEqual(len(self.problems(page=no_size)), 1)

    def test_head_rules(self):
        base = good_page()
        cases = {
            "title": base.replace(TITLE, "Other"),
            "lang": base.replace(' lang="en"', ""),
            "description": base.replace('name="description"', 'name="desc"'),
            "og:image": base.replace(f'content="{SITE_URL}assets/og.png"', 'content="assets/og.png"'),
            "og:image file": base.replace("assets/og.png", "assets/gone.png"),
            "twitter": base.replace("summary_large_image", "summary"),
            "icon": base.replace('rel="icon"', 'rel="shortcut"'),
            "apple": base.replace('rel="apple-touch-icon"', 'rel="touch"'),
        }
        for name, page in cases.items():
            with self.subTest(name):
                self.assertEqual(len(self.problems(page=page)), 1, name)

    def test_placeholder_link_fails(self):
        for href in ("#", "https://x.test/REPLACE_ME"):
            with self.subTest(href):
                page = good_page(extra_body=f'<a href="{href}">x</a>')
                found = [p for p in self.problems(page=page) if "placeholder" in p]
                self.assertEqual(len(found), 1, found)

    def test_fragment_link_is_fine(self):
        page = good_page(extra_body='<a href="#get">x</a>')
        self.assertEqual(self.problems(page=page), [])

    def test_head_resource_hints_must_exist(self):
        for rel in ("preconnect", "dns-prefetch", "prefetch", "modulepreload", "manifest"):
            with self.subTest(rel):
                page = good_page(extra_head=f'<link rel="{rel}" href="assets/none.js">')
                found = [p for p in self.problems(page=page) if "missing" in p]
                self.assertEqual(len(found), 1, found)

    def test_local_link_must_resolve(self):
        page = good_page(extra_body='<a href="whats-new/">x</a>')
        found = [p for p in self.problems(page=page) if "missing" in p]
        self.assertEqual(len(found), 1, found)
        self.assertIn("whats-new/", found[0])

    def test_local_link_to_directory_with_index_passes(self):
        self.assertEqual(self.problems(page=good_page(extra_body='<a href="privacy/">x</a>')), [])

    def test_required_text_missing_fails(self):
        item = "No cloud"
        found = self.problems(page=good_page(omit_text=item))
        self.assertEqual(len(found), 1, found)
        self.assertIn(item, found[0])

    def test_entities_are_unescaped(self):
        page = good_page(omit_text="isn't for sale.", extra_body="<p>isn&#39;t for sale.</p>")
        self.assertEqual(self.problems(page=page), [])

    def test_weight_budget(self):
        css = "@font-face{src:url(big.woff2)}"
        found = self.problems(css=css, files={"big.woff2": 1_100_000})
        self.assertTrue(any("budget" in p for p in found), found)

    def test_lazy_image_not_counted(self):
        page = good_page(
            extra_body='<img src="big.woff2" alt="a" width="1" height="1" loading="lazy">'
        )
        self.assertEqual(self.problems(page=page, files={"big.woff2": 1_100_000}), [])

    def test_picture_counts_largest_source(self):
        page = good_page(
            extra_body='<picture><source srcset="a.webp" type="image/webp">'
            '<img src="b.png" alt="a" width="1" height="1"></picture>'
        )
        found = self.problems(page=page, files={"a.webp": 1_100_000, "b.png": 10})
        self.assertTrue(any("budget" in p for p in found), found)


if __name__ == "__main__":
    unittest.main()
