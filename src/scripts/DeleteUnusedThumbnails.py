from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Iterable, Iterator, Set

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif", ".tif", ".tiff"}
DEFAULT_COVER_FIELD = "coverImageFileName"

# Copilot file
def iter_values_for_key(node: Any, key_name: str) -> Iterator[Any]:
    if isinstance(node, dict):
        for key, value in node.items():
            if key == key_name:
                yield value
            yield from iter_values_for_key(value, key_name)
    elif isinstance(node, list):
        for value in node:
            yield from iter_values_for_key(value, key_name)


def extract_used_thumbnail_names(db_payload: Any, json_field: str, exts: Set[str]) -> Set[str]:
    names: Set[str] = set()
    for raw_value in iter_values_for_key(db_payload, json_field):
        if not isinstance(raw_value, str):
            continue

        value = raw_value.strip()
        if not value:
            continue

        image_path = Path(value)
        if image_path.suffix.lower() in exts:
            names.add(image_path.name.lower())

    return names


def iter_unused_thumbnails(
    thumbnail_root: Path,
    used_thumbnail_names: Set[str],
    exts: Set[str],
) -> Iterable[Path]:
    for thumb_path in thumbnail_root.rglob("*"):
        if not thumb_path.is_file() or thumb_path.suffix.lower() not in exts:
            continue
        if thumb_path.name.lower() not in used_thumbnail_names:
            yield thumb_path


def parse_extensions(raw_value: str) -> Set[str]:
    exts = set()
    for part in raw_value.split(","):
        ext = part.strip().lower()
        if not ext:
            continue
        if not ext.startswith("."):
            ext = f".{ext}"
        exts.add(ext)
    return exts or IMAGE_EXTENSIONS


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Delete images in a thumbnail directory that are not referenced by "
            "a Doujinsee root database JSON file."
        )
    )
    parser.add_argument("db_file", type=Path, help="Path to doujinsee.dds JSON database")
    parser.add_argument("thumbnail_dir", type=Path, help="Directory containing thumbnail images")
    parser.add_argument(
        "--field",
        default=DEFAULT_COVER_FIELD,
        help=f"JSON field that stores thumbnail paths (default: {DEFAULT_COVER_FIELD})",
    )
    parser.add_argument(
        "--exts",
        default=",".join(sorted(IMAGE_EXTENSIONS)),
        help="Comma-separated image extensions to consider (default: common image types)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show files that would be deleted without deleting them",
    )

    args = parser.parse_args()

    db_file = args.db_file.resolve()
    thumbnail_dir = args.thumbnail_dir.resolve()
    extensions = parse_extensions(args.exts)
    json_field = args.field

    if not db_file.exists() or not db_file.is_file():
        raise SystemExit(f"Database file does not exist or is not a file: {db_file}")
    if not thumbnail_dir.exists() or not thumbnail_dir.is_dir():
        raise SystemExit(f"Thumbnail directory does not exist or is not a directory: {thumbnail_dir}")

    try:
        with open(db_file, mode="r", encoding="utf8") as db_fp:
            db_payload = json.load(db_fp)
    except json.JSONDecodeError as exc:
        raise SystemExit(f"Invalid JSON in database file: {db_file} ({exc})")

    used_thumbnail_names = extract_used_thumbnail_names(db_payload, json_field, extensions)
    print(f"Found {len(used_thumbnail_names)} thumbnail reference(s) in {db_file.name} using field '{json_field}'.")

    unused = sorted(iter_unused_thumbnails(thumbnail_dir, used_thumbnail_names, extensions))

    if not unused:
        print("No unused thumbnail images found.")
        return 0

    print(f"Found {len(unused)} unused thumbnail image(s):")
    # for file_path in unused:
    #     rel = file_path.relative_to(thumbnail_dir)
    #     print(f" - {rel.as_posix()}")

    if args.dry_run:
        print("Dry-run enabled, no files were deleted.")
        return 0

    deleted_count = 0
    for file_path in unused:
        file_path.unlink()
        deleted_count += 1

    print(f"Deleted {deleted_count} unused thumbnail image(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
