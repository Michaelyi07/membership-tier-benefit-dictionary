# Membership Level & Benefit Tier Dictionary

Placeholder-named membership tier dictionary (档位 A / B / C) and benefit item dictionary, delivered as Markdown + xlsx, with an automated gate checker and pytest coverage.

Note on the GitHub URL account name: the repository owner name is only the publishing account identifier required by the platform delivery standard (public repository, anonymous retrieval); no real person or company names appear in the content — all data is fictional.

## Contents

```
dictionaries/
  membership_tier_dictionary.md    会员档位字典（Markdown，canonical）
  membership_tier_dictionary.xlsx  会员档位字典（xlsx，generated）
  benefit_item_dictionary.md       权益项字典（Markdown，canonical）
  benefit_item_dictionary.xlsx     权益项字典（xlsx，generated）
tools/
  build_dictionaries.py            parse the Markdown tables -> xlsx
  check_dictionary.py              gate checker (counts / enums / price scan / references)
tests/
  test_check_dictionary.py         pytest suite incl. negative fixtures
evidence/
  verification_log.md              real commands + raw outputs + environment
delivery_brief.md                  order-promise -> deliverable mapping
```

## Fields (per the order text)

- Tier dictionary: 编码、名称、适用对象、包含权益清单（工位、会议室时长、活动名额、学院课程名额、对接服务次数等，数量为虚构值）、升级与降级条件、续约优惠规则说明（不写具体价格）。
- Benefit dictionary: 编码、名称、计量单位、核销方式。
- Tier names are placeholders 「档位 A / B / C」 as required; no client name appears anywhere.

## How to run

```bash
python -m venv .venv && .venv/Scripts/python -m pip install openpyxl pytest
.venv/Scripts/python tools/build_dictionaries.py     # regenerate xlsx from markdown
.venv/Scripts/python tools/check_dictionary.py       # run all gates
.venv/Scripts/python tools/check_dictionary.py --strict   # export gate (MissingBenefitCode)
.venv/Scripts/python -m pytest -v                    # test suite
```

## Acceptance criteria mapping

| AC | How it is met | Where |
|---|---|---|
| 1. ≥3 tiers and ≥8 benefit items | 3 placeholder tiers, 8 benefit rows; asserted by gates and tests | `check_dictionary.py` tier_count/benefit_count; `tests/test_ac1_*` |
| 2. Every benefit specifies unit + redemption method | Closed enums, no empty cells; `unit=hour` rows must state `booking_granularity_minutes` | `check_dictionary.py` unit_method_filled/hour_granularity; `tests/test_ac2_*` |
| 3. No actual prices | Regex price-token scan over both Markdown documents and both xlsx workbooks (currency symbols / currency-unit numerals) = 0 matches | `check_dictionary.py` price_tokens; `tests/test_ac3_*` incl. xlsx-cell negative fixture |

Additional integrity gates: dangling benefit references from tiers = 0 (strict mode raises `MissingBenefitCode` and blocks export); xlsx files are regenerated from the Markdown tables and verified row-by-row in sync.

## Integration notes

- 依赖：无（本单为字典交付，无数据库/框架依赖；按订单统一技术约定，本单不涉及接口桩对接点）。
- Markdown tables are the canonical source; xlsx is generated from them by `tools/build_dictionaries.py`, so the two formats cannot drift.
- All quantities are fictional test values; no real personal or company information.
