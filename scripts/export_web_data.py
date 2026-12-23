"""database/app.db를 웹용 docs/data.json으로 내보냅니다.

데스크톱 앱과 같은 load_catalog를 써서 로딩 규칙을 한 곳에 둡니다.
건수 검증에 실패하면 파일을 쓰지 않고 종료합니다.
"""

from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from azur_promilia.data.catalog_loader import load_catalog  # noqa: E402

DB_PATH = ROOT / "database" / "app.db"
OUT_PATH = ROOT / "docs" / "data.json"

EXPECTED = {
    "items": 96,
    "dungeons": 10,
    "rewards": 10,
    "sets": 10,
    "effects": 12,
    "attributes": 10,
    "item_options": 672,
}


def _piece(p) -> dict:
    return {
        "set": p.set_name,
        "category": p.category,
        "attrs": list(p.attrs) if p.attrs is not None else None,
    }


def build(catalog, attributes: list[str]) -> dict:
    return {
        "attributes": attributes,
        "effects": [
            {"code": code, "label": label, "is_filter": code in catalog.filter_codes}
            for code, label in catalog.effect_labels.items()
        ],
        "sets": [
            {
                "name": name,
                "bonus_2": catalog.set_bonus[name][0],
                "bonus_4": catalog.set_bonus[name][1],
                "set_effects": sorted(catalog.set_effects.get(name, ())),
            }
            for name in catalog.set_names
        ],
        "items": [
            {
                "id": it.id,
                "name": it.name,
                "category": it.category,
                "set": it.set_name,
                "attr": it.attr,
                "weapon_base": it.weapon_base,
                "base_text": it.base_text,
                "main": list(it.main),
                "growth": [{"effect": c, "min_star": s} for c, s in it.growth],
            }
            for it in catalog.items
        ],
        "item_options": {
            name: [{"option": o, "level": lv, "description": d} for o, lv, d in opts]
            for name, opts in catalog.item_options.items()
        },
        "dungeons": [
            {"name": name, "drops": [_piece(p) for p in catalog.drops.get(name, ())]}
            for name in catalog.dungeon_order
        ],
        "weapon_links": [
            {"attr": attr, "weapon_base": base, "dungeons": list(names)}
            for (attr, base), names in catalog.weapon_dungeons.items()
        ],
        "rewards": [
            {
                "name": r.name,
                "pieces": [_piece(p) for p in r.pieces],
                "stats": [{"attr": a, "weapon_base": b} for a, b in r.stats],
            }
            for r in catalog.rewards
        ],
    }


def main() -> int:
    catalog = load_catalog(DB_PATH)

    conn = sqlite3.connect(f"{DB_PATH.as_uri()}?mode=ro", uri=True)
    try:
        attributes = [r[0] for r in conn.execute(
            "SELECT name FROM attributes ORDER BY sort_order")]
        db_option_rows = conn.execute("SELECT COUNT(*) FROM item_options").fetchone()[0]
    finally:
        conn.close()

    data = build(catalog, attributes)

    counts = {
        "items": len(data["items"]),
        "dungeons": len(data["dungeons"]),
        "rewards": len(data["rewards"]),
        "sets": len(data["sets"]),
        "effects": len(data["effects"]),
        "attributes": len(data["attributes"]),
        "item_options": sum(len(v) for v in data["item_options"].values()),
    }

    ok = True
    for key, expected in EXPECTED.items():
        if counts[key] != expected:
            print(f"건수 불일치: {key} 기대 {expected} / 실제 {counts[key]}")
            ok = False
    if counts["item_options"] != db_option_rows:
        print(f"item_options 누락: 로더 {counts['item_options']} / DB {db_option_rows}")
        ok = False

    if not ok:
        print("검증 실패. 파일을 쓰지 않았습니다.")
        return 1

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print("건수 검증 통과:", ", ".join(f"{k} {v}" for k, v in counts.items()))
    print(f"저장: {OUT_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())