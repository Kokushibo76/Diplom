from __future__ import annotations

import re
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable


@dataclass
class ExtractionStats:
    processed: int = 0
    skipped: int = 0
    errors: int = 0


def parse_vacancy_folder(folder_name: str) -> tuple[str, str, str] | tuple[None, None, None]:
    match = re.match(r"^(.+?)\s*\((\d+)[_/](\d+)\)$", folder_name.strip())
    if match:
        return match.group(1).strip(), match.group(2), match.group(3)
    return None, None, None


def extract_archive(
    archive_path: Path,
    dest_root: Path,
    on_progress: Callable[[str], None] | None = None,
) -> ExtractionStats:

    def log(msg: str) -> None:
        if on_progress:
            on_progress(msg)

    stats = ExtractionStats()
    dest_root.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(archive_path, "r") as zf:
        for entry in zf.infolist():
            name = entry.filename

            if not name.lower().endswith(".pdf"):
                stats.skipped += 1
                continue

            parts = name.replace("\\", "/").split("/")
            if len(parts) != 2:
                log(f"Skipped (unexpected path): {name}")
                stats.skipped += 1
                continue

            folder_name, pdf_name = parts
            role, dept, section = parse_vacancy_folder(folder_name)

            if role is None:
                dest_dir = dest_root / "unclassified"
                log(f"Folder is not recognized, placing into 'unclassified': {folder_name}")
            else:
                dest_dir = dest_root / dept / section / role

            dest_dir.mkdir(parents=True, exist_ok=True)
            dest_file = dest_dir / pdf_name

            try:
                with zf.open(entry) as src, dest_file.open("wb") as dst:
                    dst.write(src.read())
                stats.processed += 1
                log(f"Extracted: {dest_dir.relative_to(dest_root) / pdf_name}")
            except Exception as e:
                log(f"Extraction error for {pdf_name}: {e}")
                stats.errors += 1

    return stats
