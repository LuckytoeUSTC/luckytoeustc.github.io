"""Publication plans must preserve exact bytes and unrelated repository paths."""

from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tools import publication_manifest as manifest


class PublicationManifestTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        for directory in manifest.SOURCE_DIRS:
            (self.root / directory).mkdir()
        for name in manifest.ROOT_FILES:
            (self.root / name).write_bytes((name + "\n").encode("ascii"))
        self.write("data/state.json", b'{"items": {}}\n')
        self.write("web/app.js", b'"use strict";\n')
        self.write("web/index.html", b'<script src="./app.js"></script>\n')
        self.write("dist/app.js", b'"use strict";\n')
        self.write("dist/index.html", b'<script src="./app.js?v=version"></script>\n')
        self.write("dist/data/feed.json", b'{"items": []}\n')

    def write(self, path, content):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)

    def remote(self, **options):
        return {"sha": "a" * 40, "truncated": False, "recursive": True,
                "tree": manifest.prepare_index(self.root, **options)["files"]}

    def row(self, path, content=b"old\n", kind="blob", mode="100644"):
        return {"path": path, "type": kind, "mode": mode, "sha": manifest.git_blob_sha(content)}

    def test_git_object_hash_matches_known_blob_fixtures(self):
        self.assertEqual(manifest.git_blob_sha(b""), "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391")
        self.assertEqual(manifest.git_blob_sha(b"hello\n"), "ce013625030ba8dba906f756967f9e9ca394464a")

    def test_legacy_full_output_and_index_identify_exact_bytes(self):
        raw = b"first\r\nsecond\r\n"
        self.write("README.md", raw)
        full = manifest.prepare(self.root)
        index = manifest.prepare_index(self.root)
        by_path = {entry["path"]: entry for entry in index["files"]}
        self.assertEqual(full["summary"]["files"], len(index["files"]))
        for entry in full["tree_elements"]:
            self.assertEqual(set(entry), {"path", "mode", "type", "content"})
            content = entry["content"].encode("ascii")
            self.assertEqual(by_path[entry["path"]]["sha"], manifest.git_blob_sha(content))
            self.assertEqual(by_path[entry["path"]]["bytes"], len(content))
        stored = next(entry["content"] for entry in full["tree_elements"] if entry["path"] == "bizhi-project/README.md")
        self.assertEqual(stored.encode("ascii"), raw)
        self.assertNotIn("content", json.dumps(index))

    def test_custom_output_is_used_for_assets_hashes_and_content(self):
        raw = b'{"custom": true}\n'
        self.write("release/reader/index.html", b"custom build\n")
        self.write("release/reader/data/feed.json", raw)
        index = manifest.prepare_index(self.root, output="release/reader")
        self.assertEqual(index["summary"]["feed_sha256"], hashlib.sha256(raw).hexdigest())
        target = next(entry for entry in index["files"] if entry["path"] == "bizhi/data/feed.json")
        result = manifest.read_content(self.root, target["path"], target["sha"], output="release/reader")
        self.assertEqual(result["content"].encode("ascii"), raw)
        plan = manifest.prepare_plan(self.root, self.remote(output="release/reader"), output="release/reader")
        self.assertTrue(plan["summary"]["noop"])

    def test_plan_deduplicates_changed_source_and_public_blobs(self):
        remote = self.remote()
        raw = b"const changed = true;\n"
        self.write("web/app.js", raw)
        self.write("dist/app.js", raw)
        plan = manifest.prepare_plan(self.root, remote)
        self.assertEqual(plan["summary"]["changed_files"], 2)
        self.assertEqual(plan["summary"]["upload_blobs"], 1)
        self.assertEqual(plan["summary"]["upload_bytes"], len(raw))
        self.assertEqual(set(plan["blobs"][0]["paths"]), {"bizhi-project/web/app.js", "bizhi/app.js"})
        self.assertEqual({entry["sha"] for entry in plan["tree_elements"]}, {manifest.git_blob_sha(raw)})
        self.assertNotIn("content", json.dumps(plan))

    def test_existing_repository_blob_and_mode_only_change_need_no_upload(self):
        remote = self.remote()
        reusable = b"reused bytes\n"
        remote["tree"].append(self.row("unrelated/home.txt", reusable))
        self.write("README.md", reusable)
        app = next(entry for entry in remote["tree"] if entry["path"] == "bizhi-project/web/app.js")
        app["mode"] = "100755"
        plan = manifest.prepare_plan(self.root, remote)
        self.assertEqual(plan["summary"]["changed_files"], 2)
        self.assertEqual(plan["blobs"], [])
        self.assertNotIn("unrelated/home.txt", [entry["path"] for entry in plan["tree_elements"]])

    def test_unchanged_plan_is_noop_and_does_not_remove_obsolete_candidates(self):
        remote = self.remote()
        remote["tree"].extend([self.row("index.html"), self.row("bizhi/old.js")])
        plan = manifest.prepare_plan(self.root, remote)
        self.assertTrue(plan["summary"]["noop"])
        self.assertEqual(plan["tree_elements"], [])
        self.assertEqual(plan["blobs"], [])
        self.assertEqual([entry["path"] for entry in plan["obsolete_candidates"]], ["bizhi/old.js"])

    def test_explicit_delete_is_limited_to_existing_obsolete_owned_blobs(self):
        remote = self.remote()
        remote["tree"].extend([self.row("index.html"), self.row("bizhi/old.js"), self.row("bizhi/old", kind="tree", mode="040000")])
        plan = manifest.prepare_plan(self.root, remote, delete_paths=["bizhi/old.js"])
        self.assertEqual(plan["summary"]["deleted_files"], 1)
        self.assertEqual(plan["tree_elements"], [{**self.row("bizhi/old.js"), "sha": None}])
        self.assertEqual(plan["obsolete_candidates"], [])
        for target in ("index.html", "bizhi/../index.html", "bizhi//old.js", "/bizhi/old.js", "bizhi/missing.js", "bizhi/old", "bizhi/app.js"):
            with self.subTest(target=target), self.assertRaises(ValueError):
                manifest.prepare_plan(self.root, remote, delete_paths=[target])

    def test_plan_rejects_incomplete_or_malformed_base_trees(self):
        baseline = self.remote()
        cases = []
        for key, value in (("truncated", True), ("truncated", None), ("recursive", False), ("recursive", None), ("sha", "bad"), ("tree", {})):
            candidate = deepcopy(baseline)
            candidate[key] = value
            cases.append(candidate)
        duplicate = deepcopy(baseline)
        duplicate["tree"].append(deepcopy(duplicate["tree"][0]))
        cases.append(duplicate)
        invalid_type = deepcopy(baseline)
        invalid_type["tree"][0]["type"] = []
        cases.append(invalid_type)
        for candidate in cases:
            with self.subTest(candidate=candidate), self.assertRaises(ValueError):
                manifest.prepare_plan(self.root, candidate)

    def test_plan_does_not_replace_a_remote_directory_or_blob_parent(self):
        for conflict in (self.row("bizhi/app.js", kind="tree", mode="040000"), self.row("bizhi-project/web")):
            remote = self.remote()
            remote["tree"] = [entry for entry in remote["tree"] if entry["path"] != conflict["path"]]
            remote["tree"].append(conflict)
            with self.subTest(conflict=conflict), self.assertRaises(ValueError):
                manifest.prepare_plan(self.root, remote)

    def test_chunked_content_round_trips_and_rejects_changed_bytes(self):
        raw = b"alpha\r\nbeta\nlast"
        self.write("README.md", raw)
        expected = manifest.git_blob_sha(raw)
        offset, chunks = 0, []
        while True:
            result = manifest.read_content(self.root, "bizhi-project/README.md", expected, offset=offset, limit=5)
            chunks.append(result["content"])
            offset = result["next_offset"]
            if result["eof"]:
                break
        self.assertEqual("".join(chunks).encode("ascii"), raw)
        end = manifest.read_content(self.root, "bizhi-project/README.md", expected, offset=len(raw), limit=5)
        self.assertTrue(end["eof"])
        self.assertEqual(end["content"], "")
        self.write("README.md", raw + b"!")
        with self.assertRaisesRegex(ValueError, "changed after planning"):
            manifest.read_content(self.root, "bizhi-project/README.md", expected, offset=5, limit=5)

    def test_content_range_and_allowlist_validation(self):
        raw = (self.root / "README.md").read_bytes()
        expected = manifest.git_blob_sha(raw)
        for options in ({"offset": -1}, {"offset": len(raw) + 1}, {"limit": 0}, {"limit": -1}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                manifest.read_content(self.root, "bizhi-project/README.md", expected, **options)
        self.write("private.json", b"{}")
        for target in ("bizhi-project/private.json", "bizhi-project/../README.md", "bizhi/data/../../README.md", "index.html"):
            with self.subTest(target=target), self.assertRaises(ValueError):
                manifest.read_content(self.root, target, expected)

    def test_symlink_files_and_directories_are_rejected(self):
        for kind in ("file", "directory"):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as other:
                outside = Path(other)
                (outside / "app.js").write_bytes(b"external\n")
                link = self.root / "web/link.js" if kind == "file" else self.root / "web/link"
                link.symlink_to(outside / "app.js" if kind == "file" else outside, target_is_directory=kind == "directory")
                try:
                    with self.assertRaisesRegex(ValueError, "Symlinks"):
                        manifest.prepare_index(self.root)
                    target = "bizhi-project/web/link.js" if kind == "file" else "bizhi-project/web/link/app.js"
                    with self.assertRaisesRegex(ValueError, "Symlinks"):
                        manifest.read_content(self.root, target, manifest.git_blob_sha(b"external\n"))
                finally:
                    link.unlink()

    def test_receipt_only_has_no_cleanup_candidates_and_needs_no_build(self):
        remote = self.remote()
        remote["tree"].append(self.row("bizhi/old.js"))
        plan = manifest.prepare_plan(self.root, remote, receipt_only=True, output="not-built")
        self.assertTrue(plan["summary"]["noop"])
        self.assertEqual(plan["obsolete_candidates"], [])
        index = manifest.prepare_index(self.root, receipt_only=True, output="not-built")
        self.assertEqual([entry["path"] for entry in index["files"]], ["bizhi-project/data/state.json"])
        self.assertIsNone(index["summary"]["feed_sha256"])
        with self.assertRaises(ValueError):
            manifest.prepare_plan(self.root, remote, receipt_only=True, delete_paths=["bizhi/old.js"])
        with self.assertRaises(ValueError):
            manifest.read_content(self.root, "bizhi/app.js", manifest.git_blob_sha(b'"use strict";\n'), receipt_only=True)

    def test_output_cannot_escape_or_overlap_project_sources(self):
        for output in ("..", ".", "web", "tools/build", "browser-adapters/build", "README.md"):
            with self.subTest(output=output), self.assertRaises(ValueError):
                manifest.prepare_index(self.root, output=output)

    def test_cli_modes_preserve_default_full_and_reject_misrouted_arguments(self):
        command = [sys.executable, "-B", str(Path(manifest.__file__)), "--root", str(self.root)]
        full = subprocess.run(command, capture_output=True, text=True, check=True)
        self.assertIn("content", json.loads(full.stdout)["tree_elements"][0])
        index = subprocess.run([*command, "--mode", "index"], capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(index.stdout)["mode"], "index")
        for arguments in (["--mode", "plan"], ["--mode", "content", "--path", "bizhi/app.js"], ["--mode", "index", "--delete-path", "bizhi/old.js"]):
            failed = subprocess.run([*command, *arguments], capture_output=True, text=True, check=False)
            self.assertNotEqual(failed.returncode, 0)
            self.assertIn("Publication manifest rejected", failed.stderr)

    def test_cli_plan_and_content_share_custom_output_and_expected_bytes(self):
        output = "preview/site"
        self.write(output + "/index.html", b"published preview\n")
        remote = self.remote(output=output)
        snapshot = self.root / "remote-tree.json"
        snapshot.write_text(json.dumps(remote), encoding="ascii")
        self.write(output + "/index.html", b"updated preview\n")
        command = [sys.executable, "-B", str(Path(manifest.__file__)), "--root", str(self.root), "--output", output]
        planned = subprocess.run([*command, "--mode", "plan", "--base-tree", str(snapshot)], capture_output=True, text=True, check=True)
        plan = json.loads(planned.stdout)
        self.assertEqual([entry["path"] for entry in plan["tree_elements"]], ["bizhi/index.html"])
        blob = plan["blobs"][0]
        fetched = subprocess.run([*command, "--mode", "content", "--path", blob["paths"][0], "--expect-sha", blob["sha"], "--offset", "0", "--limit", "7"], capture_output=True, text=True, check=True)
        result = json.loads(fetched.stdout)
        self.assertEqual(result["content"], "updated")
        self.assertEqual(result["next_offset"], 7)
        self.assertFalse(result["eof"])


if __name__ == "__main__":
    unittest.main()
