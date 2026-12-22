import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import build


class ParseTest(unittest.TestCase):
    def test_adblock(self):
        text = (
            "! comment\n"
            '||Example.com^$doc,reason="AI slop"\n'
            "||slash.org/^$doc\n"
            "||medium.com/@Some.User^$doc\n"
            "example.net##.ad\n"
        )
        self.assertEqual(
            build.parse(text, "adblock"),
            {("example.com", ""), ("slash.org", ""), ("medium.com", "/@Some.User")},
        )

    def test_hosts(self):
        text = "# note\n0.0.0.0 www.example.com\n127.0.0.1 a.example.org # x\n0.0.0.0 0.0.0.0\n"
        self.assertEqual(
            build.parse(text, "hosts"), {("example.com", ""), ("a.example.org", "")}
        )

    def test_ublacklist_section(self):
        text = (
            "# ---------- Slop (AI)\n*://*.a.com/*\n*://*.b.com/blog/*\n"
            "# ---------- Other\n*://*.c.com/*\n"
        )
        self.assertEqual(
            build.parse(text, "ublacklist", "Slop"), {("a.com", ""), ("b.com", "/blog")}
        )

    def test_domains(self):
        text = "# note\n*.a.com\nb.com\nc.com/blog\n"
        self.assertEqual(
            build.parse(text, "domains"),
            {("a.com", ""), ("*.a.com", ""), ("b.com", ""), ("c.com", "/blog")},
        )

    def test_every_platform_line_is_valid(self):
        lines = (build.ROOT / "platforms.txt").read_text(encoding="utf-8").splitlines()
        for line in lines:
            if line and not line.startswith("#"):
                with self.subTest(line=line):
                    self.assertTrue(build.parse(line, "domains"))

    def test_rejects_unsafe_entries(self):
        for host, path in [
            ("com", ""),
            ("192.168.0.1", ""),
            ("a.com,boost=10", ""),
            ("a.com\n$discard", ""),
            ("*.com", ""),
            ("a.com", "/x$boost=10"),
            ("a.com", "/x,site=b.com"),
            ("a.com", "/*"),
        ]:
            with self.subTest(host=host, path=path):
                self.assertIsNone(build.normalize(host, path))

    def test_international_domain(self):
        self.assertEqual(build.normalize("bücher.de", ""), ("xn--bcher-kva.de", ""))


class RenderTest(unittest.TestCase):
    def test_rules(self):
        entries = {
            ("b.com", ""),
            ("b.com", "/blog"),
            ("dev.to", "/user"),
            ("a.com", "/blog"),
        }
        text, count = build.render({"name": "Test"}, entries)
        self.assertEqual(count, 3)
        self.assertEqual(
            text,
            "! name: Test\n\n"
            "/blog^$discard,site=a.com\n"
            "$discard,site=b.com\n"
            "/user^$discard,site=dev.to\n",
        )

    def test_subdomain_rule(self):
        self.assertEqual(build.to_rule("*.a.com", ""), ".a.com/$discard")

    def test_rule_limit(self):
        entries = {(f"s{i}.com", "") for i in range(build.MAX_RULES + 1)}
        with self.assertRaises(ValueError):
            build.render({}, entries)


class CollectTest(unittest.TestCase):
    SOURCE = {"name": "s", "url": "https://x", "format": "hosts", "min_entries": 2}

    def test_shrunken_source_fails(self):
        with self.assertRaises(ValueError):
            build.collect([self.SOURCE], lambda url: "0.0.0.0 a.com\n")

    def test_merges_sources(self):
        source = {**self.SOURCE, "min_entries": 1}
        bodies = iter(["0.0.0.0 a.com\n", "0.0.0.0 a.com\n0.0.0.0 b.com\n"])
        self.assertEqual(
            build.collect([source, source], lambda url: next(bodies)),
            {("a.com", ""), ("b.com", "")},
        )

    def test_local_file(self):
        source = {"name": "s", "file": "platforms.txt", "format": "domains", "min_entries": 1}
        self.assertIn(("medium.com", ""), build.collect([source]))

    def test_https_only(self):
        with self.assertRaises(ValueError):
            build.fetch("http://example.com/list.txt")


if __name__ == "__main__":
    unittest.main()
