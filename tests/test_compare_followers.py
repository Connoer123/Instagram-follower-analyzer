import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from compare_followers import ExportError, analyze_export, write_results


def relationship(username):
    return {"string_list_data": [{"value": username, "timestamp": 0}]}


def title_relationship(username):
    return {
        "title": username,
        "string_list_data": [{"href": f"https://instagram.com/{username}", "timestamp": 0}],
    }


class AnalyzeExportTests(unittest.TestCase):
    def make_zip(self, files):
        temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(temporary_directory.cleanup)
        zip_path = Path(temporary_directory.name) / "instagram.zip"
        with zipfile.ZipFile(zip_path, "w") as archive:
            for name, data in files.items():
                archive.writestr(name, json.dumps(data))
        return zip_path

    def test_reads_current_export_layout(self):
        zip_path = self.make_zip(
            {
                "connections/followers_and_following/followers_1.json": [
                    relationship("alice"),
                    relationship("bob"),
                ],
                "connections/followers_and_following/following.json": {
                    "relationships_following": [
                        relationship("alice"),
                        relationship("charlie"),
                    ]
                },
            }
        )

        followers, following = analyze_export(zip_path)

        self.assertEqual(followers, {"alice", "bob"})
        self.assertEqual(following, {"alice", "charlie"})
        self.assertEqual(following - followers, {"charlie"})

    def test_combines_multiple_follower_files_and_ignores_root_folder(self):
        zip_path = self.make_zip(
            {
                "instagram-user/connections/followers_and_following/followers_1.json": [
                    relationship("alice")
                ],
                "instagram-user/connections/followers_and_following/followers_2.json": [
                    relationship("bob")
                ],
                "instagram-user/connections/followers_and_following/following.json": {
                    "relationships_following": [relationship("alice")]
                },
            }
        )

        followers, following = analyze_export(zip_path)

        self.assertEqual(followers, {"alice", "bob"})
        self.assertEqual(following, {"alice"})

    def test_reads_username_from_title_in_new_following_format(self):
        zip_path = self.make_zip(
            {
                "connections/followers_and_following/followers_1.json": [
                    relationship("alice")
                ],
                "connections/followers_and_following/following.json": {
                    "relationships_following": [
                        title_relationship("alice"),
                        title_relationship("charlie"),
                    ]
                },
            }
        )

        followers, following = analyze_export(zip_path)

        self.assertEqual(followers, {"alice"})
        self.assertEqual(following, {"alice", "charlie"})

    def test_reports_missing_json_files(self):
        zip_path = self.make_zip({"profile.json": {}})

        with self.assertRaisesRegex(ExportError, "followers_\\*\\.json"):
            analyze_export(zip_path)

    def test_write_results_sorts_and_deduplicates(self):
        with tempfile.TemporaryDirectory() as directory:
            output_path = Path(directory) / "results.txt"
            count = write_results(["Zoe", "alice", "Zoe"], output_path)

            self.assertEqual(count, 2)
            self.assertEqual(output_path.read_text(encoding="utf-8"), "alice\nZoe\n")

    def test_command_line_run_writes_expected_file(self):
        zip_path = self.make_zip(
            {
                "connections/followers_and_following/followers_1.json": [
                    relationship("follows_back")
                ],
                "connections/followers_and_following/following.json": {
                    "relationships_following": [
                        relationship("follows_back"),
                        relationship("does_not_follow_back"),
                    ]
                },
            }
        )
        with tempfile.TemporaryDirectory() as directory:
            output_path = Path(directory) / "results.txt"

            result = subprocess.run(
                [
                    sys.executable,
                    str(Path(__file__).parents[1] / "compare_followers.py"),
                    str(zip_path),
                    "--output",
                    str(output_path),
                ],
                check=False,
                capture_output=True,
                text=True,
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("1 accounts do not follow you back", result.stdout)
            self.assertEqual(
                output_path.read_text(encoding="utf-8"),
                "does_not_follow_back\n",
            )


if __name__ == "__main__":
    unittest.main()
