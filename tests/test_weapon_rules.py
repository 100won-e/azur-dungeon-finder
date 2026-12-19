"""무기 표시 규칙 (사용자 요청 기준).

- 속성을 고르지 않으면 무기는 어디에도 나오지 않습니다.
- 속성을 고르면 무기가 나옵니다. 효과와 세트는 무기를 더 좁히는 조건으로만 씁니다.
  세트는 무기에 적용되지 않으므로 세트만 골라도 속성 무기는 목록에서 빠지지 않습니다.
"""
from pathlib import Path

import pytest

from azur_promilia.data.catalog_loader import load_catalog
from azur_promilia.services.rules import Rules
from azur_promilia.services.screen import Screen, ScreenRules

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "database" / "app.db"
FIRE = "불"
SET = "창공의 협주"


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


def _effect_of_weapon(sr, attr):
    """이 속성 무기가 실제로 가진 효과 하나 (테스트 데이터 조건용)."""
    for it in sr.c.items:
        if it.is_weapon and it.attr == attr:
            codes = [c for c in it.main] + [c for c, _ in it.growth]
            for code in codes:
                if code in sr.c.filter_codes:
                    return code
    raise AssertionError(f"{attr} 속성 무기에 필터 효과가 없습니다")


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


@pytest.mark.parametrize("use_attr, use_eff, use_set, expect_weapons, label", [
    (True, False, False, True, "속성만"),
    (False, True, False, False, "효과만"),
    (False, False, True, False, "세트만"),
    (True, True, False, True, "속성+효과"),
    (True, False, True, True, "속성+세트"),
    (False, True, True, False, "효과+세트"),
    (True, True, True, True, "속성+효과+세트"),
])
def test_seven_combinations(sr, use_attr, use_eff, use_set, expect_weapons, label):
    attr = FIRE if use_attr else None
    eff = _effect_of_weapon(sr, FIRE) if use_eff else None
    set_name = SET if use_set else None
    shown = _shown_names(sr, attr, eff, set_name)
    has_weapon = bool(shown & _weapon_names(sr))
    assert has_weapon == expect_weapons, f"{label}: 무기 표시 기대={expect_weapons}, 실제={has_weapon}"
