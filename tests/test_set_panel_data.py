from pathlib import Path

import pytest

from azur_promilia.data.catalog_loader import load_catalog
from azur_promilia.services.rules import Rules

DB = Path(__file__).resolve().parent.parent / "database" / "app.db"


def test_set_bonus_loaded_for_all_sets():
    if not DB.exists():
        pytest.skip("database/app.db가 없습니다.")
    c = load_catalog(DB)
    assert len(c.set_bonus) == 10
    for name, (b2, b4) in c.set_bonus.items():
        assert b2 and b4, f"{name}의 세트 효과 문구가 비어 있습니다"


def test_sets_for_wind_ult_str_is_three_sets():
    if not DB.exists():
        pytest.skip("database/app.db가 없습니다.")
    r = Rules(load_catalog(DB))
    assert set(r.sets_for("바람", "ult_str")) == {"창공의 협주", "돌격의 패기", "별과 달의 소리"}
