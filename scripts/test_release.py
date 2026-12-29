"""Run from the repository root with python3 scripts/test_release.py."""

import functools
import http.client
import http.server
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
import xml.etree.ElementTree as ET

import build_site
from serve import Handler


class ReleaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        directory = tempfile.TemporaryDirectory()
        cls.addClassCleanup(directory.cleanup)
        cls.root = Path(directory.name) / "release"
        subprocess.run([sys.executable, build_site.__file__, "--release", "--out", cls.root], check=True)

    def test_sitemap_excludes_internal_pages(self):
        locations = {tag.text for tag in ET.parse(self.root / "sitemap.xml").iter()
                     if tag.tag.endswith("}loc")}
        self.assertIn(build_site.SITE, locations)
        for item in ("search.html", "404.html"):
            self.assertNotIn(build_site.SITE + item, locations)
            self.assertIn("noindex", (self.root / item).read_text())

    def test_breadcrumbs_and_script_boundary(self):
        site = build_site.Site(self.root, preview=False)
        title = "Example </script> with an angle bracket"
        tag = site.json_ld(path="articles/example.html", title=title, description="Text",
                           url=build_site.SITE + "articles/example.html", image="", og_type="article")
        self.assertEqual(tag.count("</script>"), 1)
        graph = json.loads(tag.split(">", 1)[1].split("</script>")[0])["@graph"]
        nodes = {node["@type"]: node for node in graph}
        self.assertEqual(nodes["Article"]["headline"], title)
        crumbs = nodes["BreadcrumbList"]["itemListElement"]
        self.assertEqual(crumbs[1]["item"], build_site.SITE + "articles/")
        self.assertEqual([crumb["position"] for crumb in crumbs], [1, 2, 3])

    def test_missing_page_and_directory_listing(self):
        server = http.server.ThreadingHTTPServer(
            ("127.0.0.1", 0), functools.partial(Handler, directory=str(self.root)))
        self.addCleanup(server.server_close)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.shutdown)
        body = (self.root / "404.html").read_bytes()
        for method, path in [("GET", "/missing"), ("HEAD", "/missing"), ("GET", "/assets/")]:
            with self.subTest(method=method, path=path):
                conn = http.client.HTTPConnection(*server.server_address, timeout=5)
                self.addCleanup(conn.close)
                conn.request(method, path)
                response = conn.getresponse()
                self.assertEqual(response.status, 404)
                self.assertEqual(int(response.getheader("Content-Length")), len(body))
                self.assertEqual(response.read(), body if method == "GET" else b"")


if __name__ == "__main__":
    unittest.main()
