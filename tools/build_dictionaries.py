#!/usr/bin/env python3
"""Build xlsx dictionaries from the canonical Markdown dictionaries.

Parses the pipe tables in dictionaries/*.md and emits xlsx files with the
same sheet name, header row, and rows. Requires openpyxl.
"""
import re
import sys
from pathlib import Path

try:
    from openpyxl import Workbook
except ImportError:
    print("missing dependency: openpyxl (pip install openpyxl)")
    sys.exit(2)

ROOT = Path(__file__).resolve().parent.parent
DICT_DIR = ROOT / "dictionaries"


def parse_md_tables(path: Path):
    """Return list of rows (list[str]) for the first markdown table in file."""
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not (s.startswith("|") and s.endswith("|")):
            continue
        cells = [c.strip() for c in s[1:-1].split("|")]
        if all(re.fullmatch(r":?-{3,}:?", c) for c in cells):
            continue  # separator row
        rows.append(cells)
    return rows


def write_xlsx(md_path: Path, xlsx_path: Path) -> int:
    rows = parse_md_tables(md_path)
    if len(rows) < 2:
        raise ValueError(f"{md_path.name}: no data rows parsed")
    wb = Workbook()
    ws = wb.active
    ws.title = md_path.stem
    for r in rows:
        ws.append(r)
    wb.save(xlsx_path)
    return len(rows) - 1  # data row count (minus header)


def main() -> int:
    jobs = [
        (DICT_DIR / "membership_tier_dictionary.md", DICT_DIR / "membership_tier_dictionary.xlsx"),
        (DICT_DIR / "benefit_item_dictionary.md", DICT_DIR / "benefit_item_dictionary.xlsx"),
    ]
    for md_path, xlsx_path in jobs:
        n = write_xlsx(md_path, xlsx_path)
        print(f"built {xlsx_path.name}: {n} data rows, header from {md_path.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
