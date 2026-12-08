"""Gate tests for the membership dictionaries (AC mapping).

Negative fixtures are defined inline below and are passed explicitly to the
gate functions; the real dictionaries are never mutated.
"""
import importlib
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tools import check_dictionary as cd  # noqa: E402


@pytest.fixture(scope="module")
def live():
    tiers = cd.load_tiers()
    benefits = cd.load_benefits()
    return tiers, benefits


# ---- AC1: no fewer than 3 tiers and 8 benefit items -----------------------
def test_ac1_tier_count_at_least_3(live):
    tiers, _ = live
    assert len({t["code"] for t in tiers}) >= 3


def test_ac1_benefit_count_at_least_8(live):
    _, benefits = live
    assert len(benefits) >= 8


# ---- AC2: unit + redemption method specified for every benefit ------------
def test_ac2_unit_and_redemption_filled(live):
    _, benefits = live
    for b in benefits:
        assert b["unit"] in cd.UNIT_ENUM, f"{b['code']}: unit missing/out of enum"
        assert b["redemption_method"] in cd.REDEMPTION_ENUM, f"{b['code']}: redemption missing/out of enum"


def test_ac2_negative_missing_unit_fails_gate():
    benefits = [{"code": "x", "name": "x", "unit": "", "redemption_method": "", "note": ""}]
    tiers = []
    res = cd.check(tiers, benefits, [])
    assert res["unit_method_filled"][1] is False  # gate red when unit/method empty


# ---- AC3: no actual prices in the documents -------------------------------
def test_ac3_no_price_tokens(live):
    tiers, benefits = live
    res = cd.check(tiers, benefits, [cd.TIER_MD, cd.BENEFIT_MD])
    assert res["price_tokens"][1] is True
    assert res["price_tokens"][0] == []


def test_ac3_scanner_catches_price_tokens(tmp_path):
    p = tmp_path / "bad.md"
    p.write_text("升级费用 199 元/月\n", encoding="utf-8")
    hits = cd.scan_price_tokens([p])
    assert hits, "scanner must flag currency-unit numerals"


def test_ac3_scanner_covers_xlsx_cells(tmp_path):
    openpyxl = pytest.importorskip("openpyxl")
    from openpyxl import Workbook
    p = tmp_path / "bad.xlsx"
    wb = Workbook()
    ws = wb.active
    ws.append(["编码", "名称"])
    ws.append(["x", "续订价 ¥199"])
    wb.save(p)
    hits = cd.scan_price_tokens([p])
    assert hits, "scanner must scan xlsx cell values"


# ---- reference integrity: every tier benefit code resolves ----------------
def test_no_dangling_benefit_codes(live):
    tiers, benefits = live
    res = cd.check(tiers, benefits, [])
    assert res["dangling_codes"][0] == []


def test_negative_dangling_reference_fails_gate():
    tiers = [{"code": "tier_a", "name": "档位 A", "benefit_list": "ghost_benefit×3"}]
    benefits = [{"code": "desk_month", "name": "工位", "unit": "desk_month",
                 "redemption_method": "booking_quota", "note": ""}]
    res = cd.check(tiers, benefits, [])
    assert res["dangling_codes"][1] is False  # check-level gate red on dangling ref


def test_reference_regex_normalizes_separators():
    tiers = [{"code": "t", "name": "档位 A",
              "benefit_list": "ghost_a ×2；ghost_b*3；ghost_c x1；ghost_d×4"}]
    benefits = []
    res = cd.check(tiers, benefits, [])
    dangling = res["dangling_codes"][0]
    assert len(dangling) == 4, f"all four separator variants must be detected: {dangling}"


def test_strict_export_raises_missing_benefit_code():
    tiers = [{"code": "tier_a", "name": "档位 A", "benefit_list": "ghost_benefit×3"}]
    benefits = [{"code": "desk_month", "name": "工位", "unit": "desk_month",
                 "redemption_method": "booking_quota", "note": ""}]
    with pytest.raises(cd.MissingBenefitCode):
        cd.export_gate(tiers, benefits)


def test_strict_export_passes_on_live_data(live):
    tiers, benefits = live
    cd.export_gate(tiers, benefits)  # must not raise


# ---- hour granularity promise ---------------------------------------------
def test_hour_units_have_granularity(live):
    _, benefits = live
    for b in benefits:
        if b["unit"] == "hour":
            assert "booking_granularity_minutes" in b["note"]


def test_negative_hour_without_granularity_fails_gate():
    benefits = [{"code": "m", "name": "会议室时长", "unit": "hour",
                 "redemption_method": "booking_quota", "note": "无粒度说明"}]
    res = cd.check([], benefits, [])
    assert res["hour_granularity"][1] is False


# ---- deliverable artifacts: xlsx really built from the markdown -----------
def test_xlsx_files_exist_and_match_md_rows():
    openpyxl = pytest.importorskip("openpyxl")
    from openpyxl import load_workbook
    for md, xlsx in ((cd.TIER_MD, cd.TIER_XLSX), (cd.BENEFIT_MD, cd.BENEFIT_XLSX)):
        assert xlsx.exists(), f"{xlsx.name} missing — run tools/build_dictionaries.py"
        md_rows = cd.parse_md_tables(md)
        ws = load_workbook(xlsx).active
        xlsx_rows = [[str(c) for c in row] for row in ws.iter_rows(values_only=True)]
        assert xlsx_rows == md_rows, f"{xlsx.name} out of sync with {md.name}"


# ---- placeholder naming per order (档位 A / B / C) -------------------------
def test_tier_names_are_placeholders(live):
    tiers, _ = live
    assert {t["name"] for t in tiers} == {"档位 A", "档位 B", "档位 C"}


def test_all_benefit_codes_referenced_by_some_tier(live):
    """Every dictionary benefit should appear in at least one tier list."""
    tiers, benefits = live
    referenced = set()
    for t in tiers:
        referenced |= {c for c, _ in cd.BENEFIT_REF_RE.findall(t["benefit_list"])}
    assert {b["code"] for b in benefits} <= referenced
