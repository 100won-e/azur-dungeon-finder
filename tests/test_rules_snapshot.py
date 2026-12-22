"""현재 Python 규칙 스냅샷(tests/fixtures/rules_expected.json)과 계산 결과가 같은지 확인합니다.

이 기준은 원본 HTML이 아니라 현재 규칙의 결과입니다.
규칙을 의도적으로 바꾼 뒤에는 scripts/export_rules_snapshot.py로 기준을 다시 만들고,
차이가 의도한 것인지 확인하세요.
"""
import json
import sqlite3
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
def snapshot():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))["cases"]


def _split(key):
    a, e, s = key.split("|")
    return a or None, e or None, s or None


def test_rules_snapshot_matches(rules, snapshot):
    mismatches = []
    for key, exp in snapshot.items():
        a, e, s = _split(key)
        eff = rules.effective_effect(a, e)
        got = {
            "eff": eff or "",
            "available": rules.available(a, e) if (a and e) else None,
            "dungeons": rules.dungeon_list(a, eff, s),
            "rewards": rules.reward_list(a, eff, s),
        }
        if got != exp:
            mismatches.append((key, exp, got))
    if mismatches:
        lines = [f"{len(mismatches)}개 조합이 스냅샷과 다릅니다. 처음 3개:"]
        for key, exp, got in mismatches[:3]:
            lines.append(f"  조합 {key!r}")
            for field in ("eff", "available", "dungeons", "rewards"):
                if exp.get(field) != got.get(field):
                    lines.append(f"    {field}: 스냅샷={exp.get(field)}")
                    lines.append(f"    {field}: 현재={got.get(field)}")
        pytest.fail("\n".join(lines))


def test_catalog_counts(rules):
    c = rules.c
    assert len(c.items) == 96
    assert len(c.rewards) == 10
    assert len(c.dungeon_order) == 10
    assert len(c.set_names) == 10


def test_database_is_read_only():
    if not DB_PATH.exists():
        pytest.skip("database/app.db가 없습니다.")
    conn = sqlite3.connect(DB_PATH.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        with pytest.raises(sqlite3.OperationalError):
            conn.execute("INSERT INTO attributes(name, sort_order) VALUES ('테스트', 99)")
    finally:
        conn.close()


def test_upper_lower_does_not_enable_attr_chip(rules):
    """속성이 정해지면 상의·하의의 세트 효과로는 칩이 켜지지 않습니다 (확정 규칙 2번).
    나무 장비에는 armor 효과가 없고, armor 세트는 상의·하의에만 있다는 DB 확인 결과를 근거로 합니다."""
    assert rules.available("나무", "armor") is False
