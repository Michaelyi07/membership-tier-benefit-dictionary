# Verification Log — Membership Level & Benefit Tier Dictionary

## Environment

- OS: Windows (win32), bash shell
- Python: 3.13.14 (isolated venv, `python -m venv`)
- Dependencies: openpyxl 3.1.5, pytest 9.2.0
- No database / framework required for this ticket (dictionaries only; order dependency: none)

## Commands and raw outputs

### 1. Build xlsx from the canonical Markdown tables

```
$ python tools/build_dictionaries.py
built membership_tier_dictionary.xlsx: 3 data rows, header from membership_tier_dictionary.md
built benefit_item_dictionary.xlsx: 8 data rows, header from benefit_item_dictionary.md
```

### 2. Gate checker (all gates, strict export mode)

```
$ python tools/check_dictionary.py --strict
tier_count=3 (require >=3, sample==3) -> PASS
benefit_count=8 (require >=8, sample==8) -> PASS
unit_or_method_missing: unit_bad=0 redemption_bad=0 (require none) -> PASS
hour_granularity_missing=[] -> PASS
dangling_benefit_codes=[] -> PASS
price_token_count=0  -> PASS
tier_names=['档位 A', '档位 B', '档位 C'] -> PASS
strict export gate: PASS (no MissingBenefitCode)
exit code: 0
```

### 3. pytest suite

```
$ python -m pytest -v
============================= test session starts =============================
platform win32 -- Python 3.13.14, pytest-9.2.0, pluggy-1.7.0
configfile: pytest.ini
testpaths: tests
collected 17 items

tests/test_check_dictionary.py::test_ac1_tier_count_at_least_3 PASSED    [  5%]
tests/test_check_dictionary.py::test_ac1_benefit_count_at_least_8 PASSED [ 11%]
tests/test_check_dictionary.py::test_ac2_unit_and_redemption_filled PASSED [ 17%]
tests/test_check_dictionary.py::test_ac2_negative_missing_unit_fails_gate PASSED [ 23%]
tests/test_check_dictionary.py::test_ac3_no_price_tokens PASSED          [ 29%]
tests/test_check_dictionary.py::test_ac3_scanner_catches_price_tokens PASSED [ 35%]
tests/test_check_dictionary.py::test_ac3_scanner_covers_xlsx_cells PASSED [ 41%]
tests/test_check_dictionary.py::test_no_dangling_benefit_codes PASSED    [ 47%]
tests/test_check_dictionary.py::test_negative_dangling_reference_fails_gate PASSED [ 52%]
tests/test_check_dictionary.py::test_reference_regex_normalizes_separators PASSED [ 58%]
tests/test_check_dictionary.py::test_strict_export_raises_missing_benefit_code PASSED [ 64%]
tests/test_check_dictionary.py::test_strict_export_passes_on_live_data PASSED [ 70%]
tests/test_check_dictionary.py::test_hour_units_have_granularity PASSED  [ 76%]
tests/test_check_dictionary.py::test_negative_hour_without_granularity_fails_gate PASSED [ 82%]
tests/test_check_dictionary.py::test_xlsx_files_exist_and_match_md_rows PASSED [ 88%]
tests/test_check_dictionary.py::test_tier_names_are_placeholders PASSED  [ 94%]
tests/test_check_dictionary.py::test_all_benefit_codes_referenced_by_some_tier PASSED [100%]

============================= 17 passed in 1.43s ==============================
exit code: 0
```

## AC mapping (how each AC is verified)

| AC | Verification | Result |
|---|---|---|
| 1. ≥3 tiers and ≥8 benefit items | `tier_count=3`, `benefit_count=8` (gate output above; pytest `test_ac1_*`) | PASS |
| 2. unit + redemption method for every benefit | `unit_bad=0 redemption_bad=0`, closed enums enforced; pytest `test_ac2_*` incl. negative fixture | PASS |
| 3. no actual prices | `price_token_count=0` over both documents (currency symbols / currency-unit numerals); scanner negative fixture proves the scan is live (`test_ac3_scanner_catches_price_tokens`) | PASS |

Additional gates: dangling benefit references = 0; strict export raises `MissingBenefitCode` on unknown codes (negative test); xlsx verified row-by-row in sync with Markdown (`test_xlsx_files_exist_and_match_md_rows`).
