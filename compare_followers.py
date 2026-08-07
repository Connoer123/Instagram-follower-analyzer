"""Compare the follower and following lists in an Instagram JSON export."""

from __future__ import annotations

import argparse
import json
import sys
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any, Iterable


FOLLOWING_FILENAME = "following.json"
FOLLOWERS_PREFIX = "followers_"


class ExportError(Exception):
    """Raised when an Instagram export cannot be read."""


def _is_follower_file(name: str) -> bool:
    filename = PurePosixPath(name).name.lower()
    return filename.startswith(FOLLOWERS_PREFIX) and filename.endswith(".json")


def _is_following_file(name: str) -> bool:
    return PurePosixPath(name).name.lower() == FOLLOWING_FILENAME


def _load_json(archive: zipfile.ZipFile, member: str) -> Any:
    try:
        with archive.open(member) as file:
            return json.load(file)
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ExportError(f"{member} is not valid JSON.") from exc


def _relationship_entries(data: Any, relationship_key: str | None = None) -> list[Any]:
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        if relationship_key and isinstance(data.get(relationship_key), list):
            return data[relationship_key]
        # Be tolerant of Meta changing the wrapper key while retaining the
        # relationship-entry structure.
        list_values = [value for value in data.values() if isinstance(value, list)]
        if len(list_values) == 1:
            return list_values[0]
    return []


def _extract_usernames(entries: Iterable[Any]) -> set[str]:
    usernames: set[str] = set()
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        string_data = entry.get("string_list_data")
        if not isinstance(string_data, list):
            continue
        found_value = False
        for item in string_data:
            if not isinstance(item, dict):
                continue
            value = item.get("value")
            if isinstance(value, str) and value.strip():
                usernames.add(value.strip())
                found_value = True
        # Newer Instagram following exports store the username in ``title``
        # and omit ``value`` from string_list_data.
        if not found_value:
            title = entry.get("title")
            if isinstance(title, str) and title.strip():
                usernames.add(title.strip())
    return usernames


def analyze_export(zip_path: Path) -> tuple[set[str], set[str]]:
    """Return ``(followers, following)`` from an Instagram export ZIP."""
    if not zip_path.is_file():
        raise ExportError(f"ZIP file not found: {zip_path}")

    try:
        with zipfile.ZipFile(zip_path) as archive:
            json_members = [
                name for name in archive.namelist() if name.lower().endswith(".json")
            ]
            follower_members = sorted(name for name in json_members if _is_follower_file(name))
            following_members = sorted(name for name in json_members if _is_following_file(name))

            if not follower_members or not following_members:
                missing = []
                if not follower_members:
                    missing.append("followers_*.json")
                if not following_members:
                    missing.append("following.json")
                raise ExportError(
                    "Could not find "
                    + " and ".join(missing)
                    + ". Request the Instagram export in JSON format and include "
                    + "Followers and following."
                )

            followers: set[str] = set()
            for member in follower_members:
                followers.update(_extract_usernames(_relationship_entries(_load_json(archive, member))))

            following: set[str] = set()
            for member in following_members:
                following.update(
                    _extract_usernames(
                        _relationship_entries(
                            _load_json(archive, member), "relationships_following"
                        )
                    )
                )
    except zipfile.BadZipFile as exc:
        raise ExportError(f"Not a valid ZIP file: {zip_path}") from exc

    return followers, following


def write_results(usernames: Iterable[str], output_path: Path) -> int:
    sorted_usernames = sorted(set(usernames), key=str.casefold)
    output_path.write_text(
        "".join(f"{username}\n" for username in sorted_usernames), encoding="utf-8"
    )
    return len(sorted_usernames)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Find Instagram accounts you follow that do not follow you back."
    )
    parser.add_argument("zip_path", nargs="?", type=Path, help="Instagram export ZIP file")
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path("not_following_back.txt"),
        help="result file (default: not_following_back.txt)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    zip_path = args.zip_path
    if zip_path is None:
        entered_path = input("Enter the path to your Instagram ZIP file: ").strip()
        zip_path = Path(entered_path.strip('"\''))

    try:
        followers, following = analyze_export(zip_path.expanduser())
        count = write_results(following - followers, args.output)
    except (ExportError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(f"Done! {count} accounts do not follow you back.")
    print(f"Results: {args.output.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
