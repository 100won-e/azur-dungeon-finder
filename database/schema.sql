-- 아주르 프로밀리아 던전 찾기: SQLite 스키마
-- 생성 방법: python scripts/build_database.py (Excel 원본에서 항상 재생성)
-- 앱은 이 DB를 읽기 전용으로 사용한다. 직접 수정하지 않는다.
-- 각 테이블의 의미는 docs/DATA_SCHEMA.md 참고.

PRAGMA foreign_keys = ON;

-- 효과 코드 (Excel 효과코드 시트 + 데이터에서 쓰이는 pen, ult_energy)
CREATE TABLE effects (
    code        TEXT PRIMARY KEY,
    label       TEXT NOT NULL UNIQUE,
    is_filter   INTEGER NOT NULL CHECK (is_filter IN (0, 1)),  -- 1: 검색·강조 필터에 쓰임
    sort_order  INTEGER NOT NULL
);

-- 속성 (불, 물, 번개, 땅, 바람, 나무, 얼음, 빛, 어둠, 무속성)
CREATE TABLE attributes (
    name        TEXT PRIMARY KEY,
    sort_order  INTEGER NOT NULL
);

-- 세트 (10개)
CREATE TABLE sets (
    id          INTEGER PRIMARY KEY,
    name        TEXT NOT NULL UNIQUE,
    bonus_2     TEXT NOT NULL,      -- 2세트 효과 문구
    bonus_4     TEXT NOT NULL,      -- 4세트 효과 문구
    sort_order  INTEGER NOT NULL
);

-- 세트가 주는 효과 분류 (추천 계산용)
CREATE TABLE set_effects (
    set_id       INTEGER NOT NULL REFERENCES sets(id),
    effect_code  TEXT NOT NULL REFERENCES effects(code),
    PRIMARY KEY (set_id, effect_code)
);

-- 장비·무기 기본 정보 (Excel 장비 시트, ID 그대로 사용)
CREATE TABLE items (
    id           INTEGER PRIMARY KEY,
    name         TEXT NOT NULL UNIQUE,
    category     TEXT NOT NULL CHECK (category IN ('귀걸이', '반지', '상의', '하의', '무기')),
    set_id       INTEGER REFERENCES sets(id),          -- 무기는 NULL
    weapon_type  TEXT,                                  -- 무기 종류 (무기만)
    attr         TEXT REFERENCES attributes(name),      -- 상의·하의는 NULL
    base_text    TEXT,                                  -- 기본 속성 원문 (툴팁 표시용)
    weapon_base  TEXT CHECK (weapon_base IN ('공격', '에너지', '초월')),  -- 무기만
    CHECK ((category = '무기') = (set_id IS NULL)),
    CHECK ((category = '무기') = (weapon_type IS NOT NULL)),
    CHECK ((category = '무기') = (weapon_base IS NOT NULL)),
    CHECK ((category IN ('상의', '하의')) = (attr IS NULL))
);
CREATE INDEX idx_items_set_category ON items(set_id, category);

-- 장비·무기의 주요 효과 (기본 적용)
CREATE TABLE item_main_effects (
    item_id      INTEGER NOT NULL REFERENCES items(id),
    effect_code  TEXT NOT NULL REFERENCES effects(code),
    PRIMARY KEY (item_id, effect_code)
);

-- 장비·무기의 성장 효과 (min_star성부터 열림)
CREATE TABLE item_growth_effects (
    item_id      INTEGER NOT NULL REFERENCES items(id),
    seq          INTEGER NOT NULL,        -- 원본 표기 순서
    effect_code  TEXT NOT NULL REFERENCES effects(code),
    min_star     INTEGER NOT NULL CHECK (min_star BETWEEN 1 AND 6),
    PRIMARY KEY (item_id, seq)
);
CREATE INDEX idx_growth_effect ON item_growth_effects(effect_code);

-- 장비 옵션 (성급별 한 줄). star 0 = 기본
CREATE TABLE item_options (
    item_id      INTEGER NOT NULL REFERENCES items(id),
    option_name  TEXT NOT NULL,
    star         INTEGER NOT NULL CHECK (star BETWEEN 0 AND 6),
    description  TEXT NOT NULL,
    PRIMARY KEY (item_id, option_name, star)
);

-- 던전
CREATE TABLE dungeons (
    id          INTEGER PRIMARY KEY,
    name        TEXT NOT NULL UNIQUE,
    sort_order  INTEGER NOT NULL
);

-- 던전별 장비 드롭 (한 행 = 던전·세트·부위 한 조건)
CREATE TABLE dungeon_drops (
    id           INTEGER PRIMARY KEY,
    dungeon_id   INTEGER NOT NULL REFERENCES dungeons(id),
    set_id       INTEGER NOT NULL REFERENCES sets(id),
    category     TEXT NOT NULL CHECK (category IN ('귀걸이', '반지', '상의', '하의'))
);

-- 드롭 조건의 속성 목록 (행이 없으면 속성 제한 없음)
CREATE TABLE dungeon_drop_attributes (
    drop_id  INTEGER NOT NULL REFERENCES dungeon_drops(id),
    attr     TEXT NOT NULL REFERENCES attributes(name),
    PRIMARY KEY (drop_id, attr)
);

-- 무기 속성·효과 조합으로 나오는 던전
CREATE TABLE weapon_dungeons (
    attr         TEXT NOT NULL REFERENCES attributes(name),
    weapon_base  TEXT NOT NULL CHECK (weapon_base IN ('공격', '에너지', '초월')),
    dungeon_id   INTEGER NOT NULL REFERENCES dungeons(id),
    PRIMARY KEY (attr, weapon_base, dungeon_id)
);

-- 위기토벌 (6단계, 10곳)
CREATE TABLE crisis_battles (
    id          INTEGER PRIMARY KEY,
    name        TEXT NOT NULL UNIQUE,
    sort_order  INTEGER NOT NULL
);

-- 위기토벌 장비 조각 (순번별)
CREATE TABLE crisis_pieces (
    id           INTEGER PRIMARY KEY,
    battle_id    INTEGER NOT NULL REFERENCES crisis_battles(id),
    seq          INTEGER NOT NULL,
    set_id       INTEGER NOT NULL REFERENCES sets(id),
    category     TEXT NOT NULL CHECK (category IN ('귀걸이', '반지')),
    UNIQUE (battle_id, seq)
);

-- 위기토벌 장비 조각의 속성 조건 (행이 없으면 제한 없음)
CREATE TABLE crisis_piece_attributes (
    piece_id  INTEGER NOT NULL REFERENCES crisis_pieces(id),
    attr      TEXT NOT NULL REFERENCES attributes(name),
    PRIMARY KEY (piece_id, attr)
);

-- 위기토벌 무기 스탯 조건 (순번별)
CREATE TABLE crisis_weapon_stats (
    id           INTEGER PRIMARY KEY,
    battle_id    INTEGER NOT NULL REFERENCES crisis_battles(id),
    seq          INTEGER NOT NULL,
    attr         TEXT NOT NULL REFERENCES attributes(name),
    weapon_base  TEXT NOT NULL CHECK (weapon_base IN ('공격', '에너지', '초월')),
    UNIQUE (battle_id, seq)
);

-- 위기토벌에서 실제 나오는 장비·무기 목록 (Excel 위기토벌_보상 기준)
-- 규칙(조각·무기 스탯)으로 계산한 후보와 같은지 빌드 시 검증한다.
CREATE TABLE crisis_rewards (
    battle_id  INTEGER NOT NULL REFERENCES crisis_battles(id),
    item_id    INTEGER NOT NULL REFERENCES items(id),
    PRIMARY KEY (battle_id, item_id)
);
