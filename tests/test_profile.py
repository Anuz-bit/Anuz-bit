import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.error import HTTPError
from unittest.mock import patch as mock_patch
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import update_profile as profile

CONFIG = json.loads((ROOT / "profile.json").read_text())
SNAPSHOT = json.loads((ROOT / "tests/snapshot.json").read_text())
ORIGINAL = (ROOT / "README.md").read_text()

def search_item(repo, number=1, author="Anuz-bit"):
    return {"number": number, "user": {"login": author},
            "repository_url": "https://api.github.com/repos/" + repo,
            "pull_request": {} | {"url": "https://api.github.com/repos/" + repo + "/pulls/" + str(number)}}

class ProfileTests(unittest.TestCase):
    def test_reproducible_snapshot(self):
        first = profile.render(CONFIG, SNAPSHOT, ORIGINAL)
        self.assertEqual(profile.render(CONFIG, SNAPSHOT, first), first)
        self.assertIn("sharkdp/bat#4344", first)

    def test_markers_and_custom_content_preserved(self):
        original = "custom\n" + ORIGINAL + "\nend"
        result = profile.render(CONFIG, SNAPSHOT, original)
        self.assertTrue(result.startswith("custom\n"))
        self.assertTrue(result.endswith("\nend"))
        for marker in profile.MARKERS:
            self.assertEqual(result.count(f"<!-- {marker}:START -->"), 1)

    def test_missing_and_duplicate_markers(self):
        for malformed in (ORIGINAL.replace("<!-- OSS:END -->", ""), ORIGINAL + "<!-- OSS:START -->"):
            with self.assertRaises(ValueError):
                profile.render(CONFIG, SNAPSHOT, malformed)

    def test_open_to_merged_transition(self):
        data = copy.deepcopy(SNAPSHOT)
        data["merged"].append(data["open"].pop())
        result = profile.render(CONFIG, data, ORIGINAL)
        self.assertIn("AuthMatrix-Veritas#5", result)
        self.assertNotIn("**Open pull requests**", result)
        self.assertNotIn("`Open`", result)
        self.assertEqual(profile.render(CONFIG, data, result), result)

    def test_empty_activity_renders_honest_fallback(self):
        data = copy.deepcopy(SNAPSHOT)
        data["merged"] = data["open"] = []
        result = profile.render(CONFIG, data, ORIGINAL)
        self.assertIn("No public merged or open upstream pull requests found.", result)
        self.assertNotIn("bat#4344", result)

    def test_unavailable_project_omitted(self):
        data = copy.deepcopy(SNAPSHOT)
        data["projects"]["Anuz-bit/CREDIX"] = {"available": False}
        result = profile.render(CONFIG, data, ORIGINAL)
        self.assertNotIn("CREDIX", result)

    def test_archived_project_label(self):
        data = copy.deepcopy(SNAPSHOT)
        data["projects"]["Anuz-bit/Combinatix"]["archived"] = True
        self.assertIn("C++ library · Archived", profile.render(CONFIG, data, ORIGINAL))

    def test_untrusted_title_is_escaped(self):
        data = copy.deepcopy(SNAPSHOT)
        data["merged"][0]["title"] = "[link](javascript:foo)\n<img src=x>\n<!-- OSS:END -->"
        result = profile.render(CONFIG, data, ORIGINAL)
        self.assertIn(r"\[link\]\(javascript:foo\)", result)
        self.assertIn("&lt;img src=x&gt;", result)
        self.assertEqual(result.count("<!-- OSS:END -->"), 1)

    def test_valid_repo_names(self):
        for invalid in ["https://github.com/a/b", "a/../b", "a/..", "a/b?x=1", "a/b\n"]:
            with self.assertRaises(ValueError):
                profile.repo_name(invalid)

    def test_invalid_repository_url(self):
        with self.assertRaises(ValueError):
            profile.source_repo({"repository_url": "https://evil.example/repos/a/b"})

    def test_collect_filters_private_forks_self_and_wrong_author(self):
        seen = []
        config = copy.deepcopy(CONFIG)
        config["projects"] = [config["projects"][0]]
        def fetch(path, params=None):
            seen.append(path)
            if path == "/search/issues":
                self.assertIn("is:public", params["q"])
                if "is:merged" in params["q"]:
                    return {"items":[search_item("org/public",1), search_item("Anuz-bit/own",2),
                                     search_item("org/private",3), search_item("org/fork",4),
                                     search_item("org/other",5,"someone")]}
                return {"items":[search_item("org/public",6)]}
            if path.endswith("/pulls/1"):
                return {"user":{"login":"Anuz-bit"},"state":"closed","title":"Fix","merged_at":"2026-12-26T00:00:00Z"}
            if path.endswith("/pulls/6"):
                return {"user":{"login":"Anuz-bit"},"state":"open","title":"Draft","created_at":"2026-12-25T00:00:00Z","draft":True,"merged_at":None}
            name = path.removeprefix("/repos/")
            return {"full_name":name, "private":name=="org/private", "visibility":"private" if name=="org/private" else "public",
                    "fork":name=="org/fork", "pushed_at":"2026-12-26T00:00:00Z"}
        data = profile.collect(config, fetch)
        self.assertEqual([p["repo"] for p in data["merged"]], ["org/public"])
        self.assertEqual([p["number"] for p in data["open"]], [6])
        self.assertTrue(data["open"][0]["draft"])
        self.assertNotIn("/repos/Anuz-bit/own", seen)
        self.assertNotIn("/repos/org/private/pulls/3", seen)
        self.assertNotIn("/repos/org/fork/pulls/4", seen)
        self.assertTrue(data["projects"]["Anuz-bit/Combinatix"]["available"])

    def test_incomplete_search_fails_without_publishing(self):
        with self.assertRaises(ValueError):
            profile.collect(CONFIG, lambda *args: {"incomplete_results":True,"items":[]})

    def test_repository_not_found(self):
        def missing(*args):
            raise HTTPError("https://api.github.com/repos/org/repo", 404, "Not found", {}, None)
        self.assertIsNone(profile.public_repo("org/repo", missing))

    def test_rate_limit_error_propagates(self):
        def rate_limit(*args):
            raise HTTPError("https://api.github.com/repos/org/repo", 403, "Rate limit", {}, None)
        with self.assertRaises(HTTPError):
            profile.public_repo("org/repo", rate_limit)

    def test_public_metadata_requires_visibility(self):
        self.assertIsNone(profile.public_repo("org/repo", lambda *a: {"private":False,"visibility":"internal","full_name":"org/repo"}))

    def test_atomic_write(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "README.md"
            p.write_text("before")
            profile.atomic_write(p, "after")
            self.assertEqual(p.read_text(), "after")

    def test_failed_refresh_keeps_readme(self):
        with mock_patch.object(profile, "collect", side_effect=ValueError("failed")), mock_patch.object(sys, "argv", ["update_profile.py"]):
            with self.assertRaises(ValueError):
                profile.main()
        self.assertEqual((ROOT / "README.md").read_text(), ORIGINAL)

    def test_banner_assets_are_valid_xml(self):
        for theme in ("light", "dark"):
            p = ROOT / ".github" / "assets" / "atelier" / f"hero-{theme}.svg"
            root = ElementTree.parse(p).getroot()
            self.assertEqual(root.attrib["viewBox"], "0 0 1080 360")
            self.assertNotIn("<script", p.read_text())
            self.assertIn("prefers-reduced-motion", p.read_text())
            self.assertIn(p.name, ORIGINAL)

    def test_all_assets_referenced_and_valid(self):
        import re
        outputs = profile.assets(CONFIG,SNAPSHOT)
        result = profile.render(CONFIG,SNAPSHOT,ORIGINAL)
        paths = re.findall(r'\.github/assets/atelier/([^"<>]+\.svg)',result)
        self.assertTrue(paths)
        for name in paths:
            self.assertIn(name,outputs)
        for name,source in outputs.items():
            root=ElementTree.fromstring(source)
            self.assertEqual(root.tag,"{http://www.w3.org/2000/svg}svg")
            self.assertNotIn("<script",source)
            self.assertNotIn("foreignObject",source)
            self.assertIn("aria-labelledby",source)
        self.assertIn('width="415"',result)

    def test_all_theme_and_mobile_variants(self):
        outputs = profile.assets(CONFIG,SNAPSHOT)
        for theme in ("light","dark"):
            for stem in ("hero","toolkit",profile.design.pr_stem(SNAPSHOT["merged"][0])):
                self.assertIn(f"{stem}-{theme}.svg",outputs)
                self.assertIn(f"{stem}-mobile-{theme}.svg",outputs)
        self.assertIn("max-width: 820px",profile.render(CONFIG,SNAPSHOT,ORIGINAL))

    def test_status_card_changes_after_merge(self):
        data=copy.deepcopy(SNAPSHOT)
        item=data["open"].pop()
        stem=profile.design.pr_stem(item)
        before=profile.assets(CONFIG,SNAPSHOT)
        data["merged"].append(item)
        after=profile.assets(CONFIG,data)
        self.assertNotEqual(before[stem+"-dark.svg"],after[stem+"-dark.svg"])
        self.assertIn("MERGED",after[stem+"-dark.svg"])
        self.assertIn("MERGED",after[stem+"-mobile-light.svg"])

    def test_obsolete_cleanup_is_scoped(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)
            stem=profile.design.pr_stem(SNAPSHOT["merged"][0])
            old=path/(stem+"-mobile-dark.svg")
            old.touch()
            unrelated=path/"custom-art.svg"
            unrelated.touch()
            self.assertEqual(profile.obsolete_assets(path,{}),[old])
            self.assertEqual(profile.obsolete_assets(path,{old.name:"svg"}),[])

    def test_asset_generation_escapes_api_text(self):
        data=copy.deepcopy(SNAPSHOT)
        data["merged"][0]["title"]='<script>alert("test")</script> & <tag>'
        output=profile.assets(CONFIG,data)
        stem=profile.design.pr_stem(data["merged"][0])
        for name in (stem+"-dark.svg",stem+"-mobile-light.svg"):
            self.assertIn("&lt;script&gt;",output[name])
            self.assertNotIn("<script>",output[name])
            ElementTree.fromstring(output[name])

    def test_assets_are_deterministic(self):
        first=profile.assets(CONFIG,SNAPSHOT)
        second=profile.assets(CONFIG,SNAPSHOT)
        self.assertEqual(first,second)

if __name__ == "__main__":
    unittest.main()
