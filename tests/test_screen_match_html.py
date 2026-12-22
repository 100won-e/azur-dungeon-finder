"""검색어와 세트 강조가 기존 HTML 화면과 같은 카드를 보여주는지 확인합니다.

기대값: tests/fixtures/screen_expected.json (scripts/export_ui_fixture.js로 생성)
"""
import json
from pathlib import Path

import pytest

from azur_promilia.data.catalog_loader import load_catalog
from azur_promilia.services.rules import Rules
from azur_promilia.services.screen import Screen, ScreenRules

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "database" / "app.db"
FIXTURE = Path(__file__).resolve().parent / "fixtures" / "screen_expected.json"


@pytest.fixture(scope="module")
def screens():
    if not DB_PATH.exists():
        pytest.skip("database/app.db가 없습니다. 먼저 scripts/build_database.py를 실행하세요.")
    return ScreenRules(Rules(load_catalog(DB_PATH)))


@pytest.fixture(scope="module")
def expected():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))["cases"]


def _card_dict(card):
    return {
        "title": card.title,
        "primary": [[label, list(names)] for label, names in card.primary],
        "more": [[label, list(names)] for label, names in card.more],
        "sets": list(card.sets),
    }


def _run(sr: ScreenRules, key: str) -> dict:
    a, e, s, only, q = key.split("|", 4)
    eff = sr.r.effective_effect(a or None, e or None)
    screen = Screen(attr=a or None, eff=eff, set_name=s or None, set_only=(only == "1"), text=q)
    return {
        "eff": eff or "",
        "dungeons": [_card_dict(c) for c in sr.dungeon_cards(screen)],
        "rewards": [_card_dict(c) for c in sr.reward_cards(screen)],
    }


def test_all_html_screen_cases_match(screens, expected):
    """속성 없는 조합만 원본 HTML 화면과 비교합니다.
    속성이 있는 조합은 규칙 변경으로 HTML과 달라지므로 test_rules_snapshot.py와 test_weapon_rules.py에서 확인합니다."""
    mismatches = []
    for key, exp in expected.items():
        if key.split("|")[0]:
            continue
        got = _run(screens, key)
        if got != exp:
            mismatches.append((key, exp, got))
    if mismatches:
        lines = [f"{len(mismatches)}개 조합이 HTML과 다릅니다. 처음 3개:"]
        for key, exp, got in mismatches[:3]:
            lines.append(f"  조합 {key!r}")
            for field in sorted(set(exp) | set(got)):
                if exp.get(field) != got.get(field):
                    lines.append(f"    {field}: HTML={exp.get(field)}")
                    lines.append(f"    {field}: Python={got.get(field)}")
        pytest.fail("\n".join(lines))
