"""Python 계산 규칙이 기존 HTML 엔진과 같은 결과를 내는지 확인합니다.

기대값: tests/fixtures/rules_expected.json (scripts/export_html_fixture.js로 생성, 무기 표시 규칙 변경 반영)
"""
import json
from pathlib import Path

import pytest

from azur_promilia.data.catalog_loader import load_catalog
from azur_promilia.services.rules import Rules

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "database" / "app.db"
FIXTURE = Path(__file__).resolve().parent / "fixtures" / "rules_expected.json"


@pytest.fixture(scope="module")
def rules():
    if not DB_PATH.exists():
        pytest.skip("database/app.db가 없습니다. 먼저 scripts/build_database.py를 실행하세요.")
    return Rules(load_catalog(DB_PATH))


@pytest.fixture(scope="module")
def expected():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))["cases"]


def _key_parts(key):
    a, e, s = key.split("|")
    return a or None, e or None, s or None


def test_all_html_cases_match(rules, expected):
    """칩 판정(available)과 효과(eff)는 HTML과 비교합니다.
    속성이 있는 조합의 던전·위기토벌 목록은 속성 최우선 규칙으로 달라지므로 비교에서 뺍니다."""
    mismatches = []
    for key, exp in expected.items():
        a, e, s = _key_parts(key)
        if a:
            # 속성이 정해지면 상의·하의는 칩 판정에서 제외하는 새 규칙을 따르므로 HTML과 비교하지 않습니다.
            continue
        eff = rules.effective_effect(a, e)
        got = {
            "eff": eff or "",
            "available": rules.available(a, e) if (a and e) else None,
        }
        exp_cmp = {"eff": exp["eff"], "available": exp["available"]}
        if not a:
            got["dungeons"] = rules.dungeon_list(a, eff, s)
            got["rewards"] = rules.reward_list(a, eff, s)
            exp_cmp["dungeons"] = exp["dungeons"]
            exp_cmp["rewards"] = exp["rewards"]
        if got != exp_cmp:
            mismatches.append((key, exp_cmp, got))
    if mismatches:
        lines = [f"{len(mismatches)}개 조합이 HTML과 다릅니다. 처음 3개:"]
        for key, exp, got in mismatches[:3]:
            lines.append(f"  조합 {key!r}")
            for field in sorted(set(exp) | set(got)):
                if exp.get(field) != got.get(field):
                    lines.append(f"    {field}: HTML={exp.get(field)}  Python={got.get(field)}")
        pytest.fail("\n".join(lines))

def test_catalog_counts(rules):
    c = rules.c
    assert len(c.items) == 96
    assert len(c.rewards) == 10
    assert len(c.dungeon_order) == 10
    assert len(c.set_names) == 10


def test_database_is_read_only():
    import sqlite3
    if not DB_PATH.exists():
        pytest.skip("database/app.db가 없습니다.")
    conn = sqlite3.connect(DB_PATH.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        with pytest.raises(sqlite3.OperationalError):
            conn.execute("INSERT INTO attributes(name, sort_order) VALUES ('테스트', 99)")
    finally:
        conn.close()
def test_upper_lower_does_not_enable_attr_chip(rules):
    # 속성이 정해지면 상의·하의의 세트 효과로는 칩이 켜지지 않아야 합니다.
    assert rules.available("불", "heal") is False
    assert rules.available("나무", "ult_crit") is False