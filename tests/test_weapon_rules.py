"""무기 표시 규칙 (사용자 요청 기준, 최종).

- 속성을 고르지 않으면 무기는 어디에도 나오지 않습니다.
- 속성을 고르면 그 속성의 무기가 모두 나옵니다.
- 효과와 세트는 무기 목록에 영향을 주지 않습니다.
"""
from pathlib import Path

import pytest

from azur_promilia.data.catalog_loader import load_catalog
from azur_promilia.services.rules import Rules
from azur_promilia.services.screen import Screen, ScreenRules

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "database" / "app.db"
FIRE = "불"


@pytest.fixture(scope="module")
def sr():
    if not DB_PATH.exists():
        pytest.skip("database/app.db가 없습니다.")
    return ScreenRules(Rules(load_catalog(DB_PATH)))


def _shown_names(sr, attr, eff, set_name):
    eff = sr.r.effective_effect(attr, eff)
    s = Screen(attr=attr, eff=eff, set_name=set_name, text="")
    names = set()
    for card in sr.dungeon_cards(s) + sr.reward_cards(s):
        for _, ns in card.primary + card.more:
            names.update(ns)
    return names


def _weapon_names(sr, attr=None):
    return {it.name for it in sr.c.items if it.is_weapon and (attr is None or it.attr == attr)}


def test_no_attribute_never_shows_weapons(sr):
    weapons = _weapon_names(sr)
    for eff in [None, *sr.c.filter_codes]:
        for set_name in [None, *sr.c.set_names]:
            shown = _shown_names(sr, None, eff, set_name)
            assert not (shown & weapons), f"속성 없이 무기 표시: eff={eff}, set={set_name}"


def test_attribute_shows_only_that_attribute_weapons(sr):
    fire_weapons = _weapon_names(sr, FIRE)
    other_weapons = _weapon_names(sr) - fire_weapons
    for eff in [None, *sr.c.filter_codes]:
        for set_name in [None, *sr.c.set_names]:
            shown = _shown_names(sr, FIRE, eff, set_name)
            assert not (shown & other_weapons), f"다른 속성 무기 표시: eff={eff}, set={set_name}"


def test_attribute_weapons_ignore_effect_and_set(sr):
    """속성이 같으면 효과와 세트를 바꿔도 같은 무기가 나와야 합니다."""
    fire_weapons = _weapon_names(sr, FIRE)
    assert fire_weapons, "불 속성 무기가 데이터에 없습니다"
    for eff in [None, *sr.c.filter_codes]:
        for set_name in [None, *sr.c.set_names]:
            shown = _shown_names(sr, FIRE, eff, set_name) & _weapon_names(sr)
            assert shown == fire_weapons, (
                f"효과/세트에 따라 무기가 달라짐: eff={eff}, set={set_name}, "
                f"빠진 무기={fire_weapons - shown}, 추가된 무기={shown - fire_weapons}"
            )


def test_weapon_score_counts_matching_effect(sr):
    # 추천 점수는 선택한 효과가 맞는 무기를 반영해야 합니다.
    assert sr.r.dungeon_score("상록의 비호", "나무", "energy") > 0
