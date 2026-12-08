#!/usr/bin/env python3
"""Dictionary gate checker for the membership tier / benefit dictionaries.

Gates (each returns pass/fail, exit code reflects overall):
  tier_count      : distinct tier codes >= 3 (delivered sample asserts == 3)
  benefit_count   : benefit rows >= 8 (delivered sample asserts == 8)
  unit_method_filled : no benefit with unit or redemption_method NULL/empty
  price_tokens    : currency symbol or currency-unit numeral in documents == 0
  dangling_codes  : tier benefit_list codes not resolvable in benefit dictionary == 0
  hour_granularity: unit=hour benefit must state booking_granularity_minutes

Strict export gate: with --strict, a dangling code raises MissingBenefitCode
and blocks export (exit 3).

Usage:
  python tools/check_dictionary.py [--strict]
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DICT_DIR = ROOT / "dictionaries"

TIER_MD = DICT_DIR / "membership_tier_dictionary.md"
BENEFIT_MD = DICT_DIR / "benefit_item_dictionary.md"
TIER_XLSX = DICT_DIR / "membership_tier_dictionary.xlsx"
BENEFIT_XLSX = DICT_DIR / "benefit_item_dictionary.xlsx"

UNIT_ENUM = {"seat", "hour", "session", "desk_month", "course_seat", "report"}
REDEMPTION_ENUM = {"booking_quota", "voucher_code", "staff_assisted", "self_service"}

# price-like tokens: currency symbols, or digits glued to a currency unit word
PRICE_RE = re.compile(r"[¥￥$€£]|\d+(?:\.\d+)?\s*(?:元|美元|人民币|CNY|USD|RMB|EUR|GBP)", re.IGNORECASE)

BENEFIT_REF_RE = re.compile(r"([a-z][a-z0-9_]*)\s*[×x*]\s*(\d+)")


class MissingBenefitCode(Exception):
    """Raised in strict mode when a tier references an unknown benefit code."""


def parse_md_tables(path: Path):
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not (s.startswith("|") and s.endswith("|")):
            continue
        cells = [c.strip() for c in s[1:-1].split("|")]
        if all(re.fullmatch(r":?-{3,}:?", c) for c in cells):
            continue
        rows.append(cells)
    return rows


def load_benefits():
    rows = parse_md_tables(BENEFIT_MD)
    header, data = rows[0], rows[1:]
    idx = {name: header.index(name) for name in ("编码", "名称", "计量单位", "核销方式", "说明")}
    benefits = []
    for r in data:
        benefits.append({
            "code": r[idx["编码"]],
            "name": r[idx["名称"]],
            "unit": r[idx["计量单位"]],
            "redemption_method": r[idx["核销方式"]],
            "note": r[idx["说明"]],
        })
    return benefits


def load_tiers():
    rows = parse_md_tables(TIER_MD)
    header, data = rows[0], rows[1:]
    idx = {name: header.index(name) for name in ("编码", "名称", "包含权益清单")}
    tiers = []
    for r in data:
        tiers.append({
            "code": r[idx["编码"]],
            "name": r[idx["名称"]],
            "benefit_list": r[idx["包含权益清单"]],
        })
    return tiers


def scan_price_tokens(paths):
    """Scan md text and, for xlsx files, every cell string."""
    hits = []
    for p in paths:
        if p.suffix == ".xlsx":
            try:
                from openpyxl import load_workbook
            except ImportError:
                continue  # xlsx scan requires openpyxl; md scan always runs
            ws = load_workbook(p).active
            texts = [str(c) for row in ws.iter_rows(values_only=True) for c in row if c is not None]
        else:
            texts = p.read_text(encoding="utf-8").splitlines()
        for i, line in enumerate(texts, 1):
            for m in PRICE_RE.finditer(line):
                hits.append(f"{p.name}:row{i}:{m.group(0)!r}")
    return hits


def check(tiers, benefits, doc_paths):
    results = {}

    tier_codes = [t["code"] for t in tiers]
    results["tier_count"] = (len(set(tier_codes)), len(set(tier_codes)) >= 3 and len(set(tier_codes)) == 3)

    results["benefit_count"] = (len(benefits), len(benefits) >= 8 and len(benefits) == 8)

    bad_unit = [b["code"] for b in benefits if not b["unit"] or b["unit"] not in UNIT_ENUM]
    bad_red = [b["code"] for b in benefits if not b["redemption_method"] or b["redemption_method"] not in REDEMPTION_ENUM]
    results["unit_method_filled"] = ((len(bad_unit), len(bad_red)), not bad_unit and not bad_red)

    # hour granularity
    no_gran = [b["code"] for b in benefits
               if b["unit"] == "hour" and "booking_granularity_minutes" not in b["note"]]
    results["hour_granularity"] = (no_gran, not no_gran)

    # dangling benefit references from tiers
    benefit_codes = {b["code"] for b in benefits}
    dangling = []
    for t in tiers:
        for code, qty in BENEFIT_REF_RE.findall(t["benefit_list"]):
            if code not in benefit_codes:
                dangling.append(f"{t['code']}->{code}")
    results["dangling_codes"] = (dangling, not dangling)

    price_hits = scan_price_tokens(doc_paths)
    results["price_tokens"] = (price_hits, not price_hits)

    # placeholder naming per order (档位 A / B / C)
    names = {t["name"] for t in tiers}
    results["placeholder_names"] = (sorted(names), names == {"档位 A", "档位 B", "档位 C"})

    return results


def export_gate(tiers, benefits):
    """Strict export: raise MissingBenefitCode on dangling reference."""
    benefit_codes = {b["code"] for b in benefits}
    for t in tiers:
        for code, _qty in BENEFIT_REF_RE.findall(t["benefit_list"]):
            if code not in benefit_codes:
                raise MissingBenefitCode(f"tier {t['code']} references unknown benefit code: {code}")


def main() -> int:
    strict = "--strict" in sys.argv
    tiers = load_tiers()
    benefits = load_benefits()
    docs = [TIER_MD, BENEFIT_MD, TIER_XLSX, BENEFIT_XLSX]
    results = check(tiers, benefits, docs)

    print(f"tier_count={results['tier_count'][0]} (require >=3, sample==3) -> {'PASS' if results['tier_count'][1] else 'FAIL'}")
    print(f"benefit_count={results['benefit_count'][0]} (require >=8, sample==8) -> {'PASS' if results['benefit_count'][1] else 'FAIL'}")
    bad_unit, bad_red = results["unit_method_filled"][0]
    print(f"unit_or_method_missing: unit_bad={bad_unit} redemption_bad={bad_red} (require none) -> {'PASS' if results['unit_method_filled'][1] else 'FAIL'}")
    print(f"hour_granularity_missing={results['hour_granularity'][0]} -> {'PASS' if results['hour_granularity'][1] else 'FAIL'}")
    print(f"dangling_benefit_codes={results['dangling_codes'][0]} -> {'PASS' if results['dangling_codes'][1] else 'FAIL'}")
    print(f"price_token_count={len(results['price_tokens'][0])} {results['price_tokens'][0] or ''} -> {'PASS' if results['price_tokens'][1] else 'FAIL'}")
    print(f"tier_names={results['placeholder_names'][0]} -> {'PASS' if results['placeholder_names'][1] else 'FAIL'}")

    ok = all(v[1] for v in results.values())

    if strict:
        try:
            export_gate(tiers, benefits)
            print("strict export gate: PASS (no MissingBenefitCode)")
        except MissingBenefitCode as e:
            print(f"strict export gate: FAIL ({e})")
            return 3

    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
