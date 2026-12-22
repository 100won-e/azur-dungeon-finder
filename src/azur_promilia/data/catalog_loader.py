"""app.db를 읽기 전용으로 열어 Catalog를 만듭니다."""
from __future__ import annotations

import sqlite3
from collections import defaultdict
from pathlib import Path

from azur_promilia.models.catalog import Catalog, Item, PieceSpec, Reward


def load_catalog(db_path: str | Path) -> Catalog:
    path = Path(db_path).resolve()
    conn = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
    try:
        return _load(conn)
    finally:
        conn.close()


def _load(conn: sqlite3.Connection) -> Catalog:
    def q(sql: str):
        return conn.execute(sql).fetchall()

    labels: dict[str, str] = {}
    filter_codes: list[str] = []
    for code, label, is_filter in q("SELECT code, label, is_filter FROM effects ORDER BY sort_order"):
        labels[code] = label
        if is_filter:
            filter_codes.append(code)

    set_names = tuple(r[0] for r in q("SELECT name FROM sets ORDER BY sort_order"))
    set_effects: dict[str, set[str]] = defaultdict(set)
    for sname, code in q("SELECT s.name, se.effect_code FROM set_effects se JOIN sets s ON s.id = se.set_id"):
        set_effects[sname].add(code)

    main: dict[int, list[str]] = defaultdict(list)
    for iid, code in q("SELECT item_id, effect_code FROM item_main_effects ORDER BY item_id, effect_code"):
        main[iid].append(code)
    growth: dict[int, list[tuple[str, int]]] = defaultdict(list)
    for iid, code, star in q("SELECT item_id, effect_code, min_star FROM item_growth_effects ORDER BY item_id, seq"):
        growth[iid].append((code, star))

    items = tuple(
        Item(id=iid, name=name, category=cat, set_name=sname, attr=attr, weapon_base=wbase,
             main=tuple(main[iid]), growth=tuple(growth[iid]), base_text=btext)
        for iid, name, cat, sname, attr, wbase, btext in q(
            "SELECT i.id, i.name, i.category, s.name, i.attr, i.weapon_base, i.base_text "
            "FROM items i LEFT JOIN sets s ON s.id = i.set_id ORDER BY i.id")
    )

    dungeon_order = tuple(r[0] for r in q("SELECT name FROM dungeons ORDER BY sort_order"))
    drop_attrs: dict[int, list[str]] = defaultdict(list)
    for drop_id, attr in q("SELECT drop_id, attr FROM dungeon_drop_attributes ORDER BY drop_id, rowid"):
        drop_attrs[drop_id].append(attr)
    drops: dict[str, list[PieceSpec]] = defaultdict(list)
    for drop_id, dname, sname, cat in q(
            "SELECT d.id, dg.name, s.name, d.category FROM dungeon_drops d "
            "JOIN dungeons dg ON dg.id = d.dungeon_id JOIN sets s ON s.id = d.set_id ORDER BY d.id"):
        drops[dname].append(PieceSpec(sname, cat, tuple(drop_attrs[drop_id]) or None))

    wd: dict[tuple[str, str], list[str]] = defaultdict(list)
    for attr, code, dname in q(
            "SELECT w.attr, w.weapon_base, d.name FROM weapon_dungeons w "
            "JOIN dungeons d ON d.id = w.dungeon_id ORDER BY w.rowid"):
        wd[(attr, code)].append(dname)

    option_rows: dict[int, list[tuple[str, str, str]]] = defaultdict(list)
    for iid, oname, star, desc in q(
            "SELECT item_id, option_name, star, description FROM item_options ORDER BY item_id, rowid"):
        level = "기본" if star == 0 else f"{star}성"
        option_rows[iid].append((oname, level, desc))
    item_options = {it.name: tuple(option_rows.get(it.id, ())) for it in items}
    
    battle_names = [r[0] for r in q("SELECT name FROM crisis_battles ORDER BY sort_order")]
    piece_attrs: dict[int, list[str]] = defaultdict(list)
    for pid, attr in q("SELECT piece_id, attr FROM crisis_piece_attributes ORDER BY piece_id, rowid"):
        piece_attrs[pid].append(attr)
    pieces: dict[str, list[PieceSpec]] = defaultdict(list)
    for pid, bname, sname, cat in q(
            "SELECT p.id, b.name, s.name, p.category FROM crisis_pieces p "
            "JOIN crisis_battles b ON b.id = p.battle_id JOIN sets s ON s.id = p.set_id "
            "ORDER BY b.sort_order, p.seq"):
        pieces[bname].append(PieceSpec(sname, cat, tuple(piece_attrs[pid]) or None))
    stats: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for bname, attr, wbase in q(
            "SELECT b.name, s.attr, s.weapon_base FROM crisis_weapon_stats s "
            "JOIN crisis_battles b ON b.id = s.battle_id ORDER BY b.sort_order, s.seq"):
        stats[bname].append((attr, wbase))

    set_bonus = {n: (b2, b4) for n, b2, b4 in q(
        "SELECT name, bonus_2, bonus_4 FROM sets ORDER BY sort_order")}

    return Catalog(
        items=items,
        effect_labels=labels,
        filter_codes=tuple(filter_codes),
        set_names=set_names,
        set_effects={k: frozenset(v) for k, v in set_effects.items()},
        dungeon_order=dungeon_order,
        drops={d: tuple(drops.get(d, ())) for d in dungeon_order},
        weapon_dungeons={k: tuple(v) for k, v in wd.items()},
        item_options=item_options,
        set_bonus=set_bonus,
        rewards=tuple(Reward(n, tuple(pieces.get(n, ())), tuple(stats.get(n, ()))) for n in battle_names),
    )
