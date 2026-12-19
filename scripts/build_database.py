#!/usr/bin/env python3
"""Excel 원본을 읽어 database/app.db를 만들고, 건수와 참조 무결성을 검증합니다.

실행 (어느 폴더에서든 가능):
    python scripts/build_database.py

- 검증을 통과하면 database/app.db를 새로 만듭니다.
- 하나라도 실패하면 기존 app.db는 그대로 두고 종료 코드 1을 반환합니다.
"""
from __future__ import annotations

import os
import re
import sqlite3
import sys
from collections import defaultdict
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parent.parent
XLSX_PATH = ROOT / "data_source" / "아주르_프로밀리아_장비_DB.xlsx"
SCHEMA_PATH = ROOT / "database" / "schema.sql"
DB_PATH = ROOT / "database" / "app.db"
TMP_PATH = ROOT / "database" / "app.tmp.db"

ATTRIBUTES = ("불", "물", "번개", "땅", "바람", "나무", "얼음", "빛", "어둠", "무속성")
# 검색·강조 필터에서 제외하는 효과 (툴팁 표시만)
NON_FILTER_CODES = {"skill", "basic", "pen", "ult_energy"}
# Excel 효과코드 시트에는 없지만 데이터에 쓰이는 코드 (표시 이름은 임시)
EXTRA_EFFECTS = (("pen", "방어 관통"), ("ult_energy", "궁극 에너지 회복 속도"))
# 같은 의미로 시트마다 다르게 적힌 무기 스탯 이름을 하나로 맞춤
BASE_STAT_ALIAS = {
    "공격": "공격", "에너지": "에너지", "초월": "초월",
    "에너지 회복 증폭": "에너지", "초월 강도": "초월",
}
NO_ATTR_TEXT = "속성 없음"
GROWTH_RE = re.compile(r"^(.+?)@(\d)성$")

# 기대 건수 (현재 Excel 기준). 원본 구성이 바뀌면 여기만 함께 고칩니다.
EXPECTED = {
    "effects": 12, "attributes": 10, "sets": 10, "items": 96,
    "item_options": 672, "dungeons": 10, "dungeon_drops": 42,
    "weapon_dungeons": 20, "crisis_battles": 10, "crisis_pieces": 22,
    "crisis_weapon_stats": 20, "crisis_rewards": 80,
}


def read_sheet(wb, name):
    """시트를 헤더 이름을 키로 한 dict 목록으로 읽습니다. 빈 행과 빈 문자열은 None으로 둡니다."""
    it = wb[name].iter_rows(values_only=True)
    header = [str(h).strip() if h is not None else "" for h in next(it)]
    rows = []
    for raw in it:
        row = {}
        for key, value in zip(header, raw):
            if not key:
                continue
            if isinstance(value, str):
                value = value.strip() or None
            row[key] = value
        if any(v is not None for v in row.values()):
            rows.append(row)
    return rows


def parse_names(text):
    """'물, 땅' 같은 목록을 나눕니다. '속성 없음'과 빈 값은 빈 목록입니다."""
    if not text or text == NO_ATTR_TEXT:
        return []
    return [p.strip() for p in text.split(",") if p.strip()]


def parse_growth(text):
    """'초월 강도@4성, 방어 관통@5성' → [(라벨, 4), (라벨, 5)]. 형식이 아니면 (원문, None)."""
    out = []
    for part in parse_names(text):
        m = GROWTH_RE.match(part)
        out.append((m.group(1).strip(), int(m.group(2))) if m else (part, None))
    return out


def load(conn, wb, errors):
    def err(msg):
        errors.append(msg)

    def ins(sql, params, what):
        try:
            return conn.execute(sql, params).lastrowid
        except sqlite3.IntegrityError as e:
            err(f"{what}: {e}")
            return None

    def find(table, key, what):
        if key in table:
            return table[key]
        err(f"{what}: 알 수 없는 값 '{key}'")
        return None

    # 1. 효과 코드
    effects = []
    for r in read_sheet(wb, "효과코드"):
        code = r["코드"]
        effects.append((code, r["효과명"], 0 if code in NON_FILTER_CODES else 1, len(effects) + 1))
    for code, label in EXTRA_EFFECTS:
        effects.append((code, label, 0, len(effects) + 1))
    conn.executemany("INSERT INTO effects(code, label, is_filter, sort_order) VALUES (?,?,?,?)", effects)
    code_by_key = {}
    for code, label, _, _ in effects:
        code_by_key[code] = code
        code_by_key[label] = code

    def effect_code_of(label, what):
        return find(code_by_key, label, what)

    # 2. 속성
    conn.executemany(
        "INSERT INTO attributes(name, sort_order) VALUES (?,?)",
        [(a, i) for i, a in enumerate(ATTRIBUTES, 1)],
    )

    # 3. 세트
    set_id = {}
    for r in read_sheet(wb, "세트"):
        name = r["세트"]
        order = len(set_id) + 1
        sid = ins(
            "INSERT INTO sets(id, name, bonus_2, bonus_4, sort_order) VALUES (?,?,?,?,?)",
            (order, name, r["2세트 효과"], r["4세트 효과"], order), f"세트 '{name}'",
        )
        if sid is None:
            continue
        set_id[name] = sid
        for label in parse_names(r.get("세트 효과 분류")):
            code = effect_code_of(label, f"세트 '{name}' 효과 분류")
            if code:
                ins("INSERT INTO set_effects(set_id, effect_code) VALUES (?,?)", (sid, code), f"세트 '{name}'")

    # 4. 장비·무기
    item_name = {}
    for r in read_sheet(wb, "장비"):
        iid, name, cat = int(r["ID"]), r["이름"], r["분류"]
        what = f"장비 '{name}'"
        sid = find(set_id, r["세트"], what) if r.get("세트") else None
        weapon_base = None
        if cat == "무기":
            weapon_base = find(BASE_STAT_ALIAS, r.get("무기 기본효과"), what)
        if ins(
            "INSERT INTO items(id, name, category, set_id, weapon_type, attr, base_text, weapon_base)"
            " VALUES (?,?,?,?,?,?,?,?)",
            (iid, name, cat, sid, r.get("무기 종류"), r.get("속성"), r.get("기본 속성"), weapon_base),
            what,
        ) is None:
            continue
        item_name[iid] = name
        for label in parse_names(r.get("주요 효과")):
            code = effect_code_of(label, f"{what} 주요 효과")
            if code:
                ins("INSERT INTO item_main_effects(item_id, effect_code) VALUES (?,?)", (iid, code), what)
        for seq, (label, star) in enumerate(parse_growth(r.get("성장 효과(성급)")), 1):
            code = effect_code_of(label, f"{what} 성장 효과")
            if star is None:
                err(f"{what}: 성장 효과 형식 오류 '{label}' (예: 초월 강도@4성)")
            elif code:
                ins(
                    "INSERT INTO item_growth_effects(item_id, seq, effect_code, min_star) VALUES (?,?,?,?)",
                    (iid, seq, code, star), what,
                )

    # 5. 장비 옵션
    for r in read_sheet(wb, "장비옵션"):
        iid, name = int(r["장비 ID"]), r["장비"]
        what = f"장비옵션 '{name}' {r['옵션명']}"
        if item_name.get(iid) != name:
            err(f"{what}: 장비 ID {iid}의 이름이 장비 시트와 다릅니다")
            continue
        level = r["성급"]
        m = re.fullmatch(r"(\d)성", level)
        star = 0 if level == "기본" else int(m.group(1)) if m else None
        if star is None:
            err(f"{what}: 알 수 없는 성급 '{level}'")
            continue
        ins(
            "INSERT INTO item_options(item_id, option_name, star, description) VALUES (?,?,?,?)",
            (iid, r["옵션명"], star, r["내용"]), what,
        )

    # 6. 던전 (던전드롭 → 무기던전 순서로 등록)
    dungeon_id = {}

    def add_dungeon(name):
        if name in dungeon_id:
            return
        order = len(dungeon_id) + 1
        did = ins("INSERT INTO dungeons(id, name, sort_order) VALUES (?,?,?)",
                  (order, name, order), f"던전 '{name}'")
        if did is not None:
            dungeon_id[name] = did

    for r in read_sheet(wb, "던전드롭"):
        add_dungeon(r["던전"])
    for r in read_sheet(wb, "무기던전"):
        add_dungeon(r["던전"])

    # 7. 던전 드롭
    for r in read_sheet(wb, "던전드롭"):
        what = f"던전드롭 '{r['던전']}' {r['세트']} {r['부위']}"
        did = find(dungeon_id, r["던전"], what)
        sid = find(set_id, r["세트"], what)
        if did is None or sid is None:
            continue
        drop_id = ins("INSERT INTO dungeon_drops(dungeon_id, set_id, category) VALUES (?,?,?)",
                      (did, sid, r["부위"]), what)
        if drop_id is None:
            continue
        for attr in parse_names(r.get("속성 조건")):
            ins("INSERT INTO dungeon_drop_attributes(drop_id, attr) VALUES (?,?)", (drop_id, attr), what)

    # 8. 무기 던전
    for r in read_sheet(wb, "무기던전"):
        what = f"무기던전 '{r['던전']}' {r['속성']} {r['기본 효과']}"
        base = find(BASE_STAT_ALIAS, r["기본 효과"], what)
        did = find(dungeon_id, r["던전"], what)
        if base and did is not None:
            ins("INSERT INTO weapon_dungeons(attr, weapon_base, dungeon_id) VALUES (?,?,?)",
                (r["속성"], base, did), what)

    # 9. 위기토벌
    battle_id = {}
    for r in read_sheet(wb, "위기토벌"):
        name = r["위기토벌"]
        order = len(battle_id) + 1
        bid = ins("INSERT INTO crisis_battles(id, name, sort_order) VALUES (?,?,?)",
                  (order, name, order), f"위기토벌 '{name}'")
        if bid is not None:
            battle_id[name] = bid

    for r in read_sheet(wb, "위기토벌_장비"):
        what = f"위기토벌_장비 '{r['위기토벌']}' 순번 {r['순번']}"
        bid = find(battle_id, r["위기토벌"], what)
        sid = find(set_id, r["세트"], what)
        if bid is None or sid is None:
            continue
        pid = ins("INSERT INTO crisis_pieces(battle_id, seq, set_id, category) VALUES (?,?,?,?)",
                  (bid, int(r["순번"]), sid, r["부위"]), what)
        if pid is None:
            continue
        for attr in parse_names(r.get("속성 조건")):
            ins("INSERT INTO crisis_piece_attributes(piece_id, attr) VALUES (?,?)", (pid, attr), what)

    for r in read_sheet(wb, "위기토벌_무기"):
        what = f"위기토벌_무기 '{r['위기토벌']}' 순번 {r['순번']}"
        bid = find(battle_id, r["위기토벌"], what)
        base = find(BASE_STAT_ALIAS, r["무기 기본효과"], what)
        if bid is None or base is None:
            continue
        ins("INSERT INTO crisis_weapon_stats(battle_id, seq, attr, weapon_base) VALUES (?,?,?,?)",
            (bid, int(r["순번"]), r["무기 속성"], base), what)

    # 10. 위기토벌 실제 보상 목록
    id_by_name = {name: iid for iid, name in item_name.items()}
    for r in read_sheet(wb, "위기토벌_보상"):
        what = f"위기토벌_보상 '{r['위기토벌']}' {r['장비']}"
        bid = find(battle_id, r["위기토벌"], what)
        iid = find(id_by_name, r["장비"], what)
        if bid is None or iid is None:
            continue
        ins("INSERT INTO crisis_rewards(battle_id, item_id) VALUES (?,?)", (bid, iid), what)


def check_crisis_rules(conn, errors):
    """위기토벌 보상 목록이 조각·무기 스탯 규칙으로 계산한 후보와 같은지 확인합니다."""
    names = dict(conn.execute("SELECT id, name FROM crisis_battles").fetchall())
    actual = defaultdict(set)
    for bid, iid in conn.execute("SELECT battle_id, item_id FROM crisis_rewards"):
        actual[bid].add(iid)

    rule = defaultdict(set)
    for pid, bid, sid, cat in conn.execute("SELECT id, battle_id, set_id, category FROM crisis_pieces"):
        attrs = {a for (a,) in conn.execute(
            "SELECT attr FROM crisis_piece_attributes WHERE piece_id = ?", (pid,))}
        for iid, iattr in conn.execute(
                "SELECT id, attr FROM items WHERE set_id = ? AND category = ?", (sid, cat)):
            if not attrs or iattr in attrs:
                rule[bid].add(iid)
    for bid, attr, base in conn.execute("SELECT battle_id, attr, weapon_base FROM crisis_weapon_stats"):
        for (iid,) in conn.execute(
                "SELECT id FROM items WHERE category = '무기' AND attr = ? AND weapon_base = ?",
                (attr, base)):
            rule[bid].add(iid)

    item_names = dict(conn.execute("SELECT id, name FROM items").fetchall())
    for bid in sorted(set(actual) | set(rule) | set(names)):
        only_actual = actual[bid] - rule[bid]
        only_rule = rule[bid] - actual[bid]
        if only_actual or only_rule:
            fmt = lambda s: ", ".join(sorted(item_names[i] for i in s)) or "없음"
            errors.append(
                f"위기토벌 '{names.get(bid, bid)}' 보상 불일치: "
                f"보상 목록에만 [{fmt(only_actual)}], 규칙 후보에만 [{fmt(only_rule)}]"
            )


def verify(conn, errors):
    """건수, 외래키, 무결성, 위기토벌 규칙 검증 후 테이블별 건수를 반환합니다."""
    tables = [r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
    counts = {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in tables}

    for table, expected in EXPECTED.items():
        if counts.get(table) != expected:
            errors.append(f"건수 불일치 {table}: {counts.get(table)}건 (기대 {expected}건)")

    fk_rows = conn.execute("PRAGMA foreign_key_check").fetchall()
    if fk_rows:
        errors.append(f"외래키 위반 {len(fk_rows)}건 (예: {fk_rows[0]})")

    integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
    if integrity != "ok":
        errors.append(f"SQLite 무결성 검사 실패: {integrity}")

    check_crisis_rules(conn, errors)
    return counts


def print_report(counts, errors):
    print("\n[테이블별 건수]")
    for table, n in counts.items():
        mark = ""
        if table in EXPECTED:
            mark = "  OK" if n == EXPECTED[table] else f"  (기대 {EXPECTED[table]})"
        print(f"  {table:<22}{n:>6}{mark}")

    print("\n[검증 결과]")
    if not errors:
        print("  모든 검사를 통과했습니다.")
        print("  - 건수 일치, 외래키 위반 없음, 무결성 검사 통과")
        print("  - 위기토벌 보상이 규칙 후보와 일치")
        return
    print(f"  실패 {len(errors)}건")
    for msg in errors[:30]:
        print(f"  - {msg}")
    if len(errors) > 30:
        print(f"  ... 외 {len(errors) - 30}건")


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if not XLSX_PATH.exists():
        print(f"원본 Excel을 찾을 수 없습니다: {XLSX_PATH}")
        return 1

    wb = openpyxl.load_workbook(XLSX_PATH, data_only=True)
    errors: list[str] = []
    if TMP_PATH.exists():
        TMP_PATH.unlink()

    conn = sqlite3.connect(TMP_PATH)
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        try:
            load(conn, wb, errors)
        except KeyError as e:
            errors.append(f"시트 또는 열을 찾을 수 없습니다: {e}")
        conn.commit()
        counts = verify(conn, errors)
    finally:
        conn.close()

    print_report(counts, errors)
    if errors:
        TMP_PATH.unlink(missing_ok=True)
        print("\n기존 database/app.db는 변경하지 않았습니다.")
        return 1

    os.replace(TMP_PATH, DB_PATH)
    print(f"\n생성 완료: {DB_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
