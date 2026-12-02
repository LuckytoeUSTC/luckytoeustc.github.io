"""Published asset URLs must identify the bytes from the same build."""

import hashlib
from html.parser import HTMLParser
from pathlib import Path
import tempfile
import unittest
from urllib.parse import parse_qs, urlsplit

from bizhiproof.cli import build_site, initialize


class AssetLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = {}

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        value = attributes.get("src") if tag == "script" else attributes.get("href") if tag == "link" else None
        if value:
            url = urlsplit(value)
            self.urls[url.path] = parse_qs(url.query)


class BuildAssetTests(unittest.TestCase):
    def test_asset_versions_match_copied_bytes_and_change_independently(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            initialize(root)
            web = root / "web"
            web.mkdir()
            template = (Path(__file__).resolve().parents[1] / "web/index.html").read_text(encoding="utf-8")
            (web / "index.html").write_text(template, encoding="utf-8")
            contents = {"app.js": b'"use strict";\n', "styles.css": b"body { color: #eee; }\n"}
            for name, content in contents.items():
                (web / name).write_bytes(content)

            def build_versions():
                build_site(root)
                links = AssetLinks()
                links.feed((root / "dist/index.html").read_text(encoding="utf-8"))
                versions = {}
                for name in contents:
                    asset = (root / "dist" / name).read_bytes()
                    self.assertEqual(asset, contents[name])
                    versions[name] = links.urls["./" + name]["v"][0]
                    self.assertEqual(versions[name], hashlib.sha256(asset).hexdigest())
                return versions

            original = build_versions()
            contents["app.js"] += b"const updated = true;\n"
            (web / "app.js").write_bytes(contents["app.js"])
            script_update = build_versions()
            self.assertNotEqual(script_update["app.js"], original["app.js"])
            self.assertEqual(script_update["styles.css"], original["styles.css"])
            contents["styles.css"] += b"body { background: #111; }\n"
            (web / "styles.css").write_bytes(contents["styles.css"])
            style_update = build_versions()
            self.assertEqual(style_update["app.js"], script_update["app.js"])
            self.assertNotEqual(style_update["styles.css"], script_update["styles.css"])
            self.assertEqual((web / "index.html").read_text(encoding="utf-8"), template)
            self.assertEqual(
                sorted(path.relative_to(root / "dist").as_posix() for path in (root / "dist").rglob("*") if path.is_file()),
                ["app.js", "data/feed.json", "index.html", "styles.css"],
            )


if __name__ == "__main__":
    unittest.main()
