# 데이터 스키마

Excel 원본(`data_source/아주르_프로밀리아_장비_DB.xlsx`)을 SQLite(`database/app.db`)로 변환하는 구조를 설명합니다.
스키마 정의는 `database/schema.sql`, 변환과 검증은 `scripts/build_database.py`에 있습니다.

## 실행 방법

프로젝트 폴더에서 다음 명령을 실행합니다.

```powershell
py scripts/build_database.py
```

출력은 두 부분입니다.

- 테이블별 건수: 기대 건수와 다르면 `(기대 N)`으로 표시됩니다.
- 검증 결과: 실패 항목을 모두 보여 줍니다.

검증을 통과하면 `database/app.db`가 새로 만들어집니다. 실패하면 기존 `app.db`는 바뀌지 않고, 실행이 종료 코드 1로 끝납니다.

## 기대 건수

현재 Excel 기준입니다. 원본 구성이 바뀌면 `build_database.py`의 `EXPECTED`와 `export_web_data.py`의 `EXPECTED`를 함께 고칩니다.

| 테이블 | 건수 | 설명 |
|---|---|---|
| effects | 12 | 효과 코드 (필터 8 + 툴팁 전용 4) |
| attributes | 10 | 속성 |
| sets | 10 | 세트 |
| items | 96 | 장비 80 + 무기 16 |
| item_options | 672 | 장비 옵션 (성급별 한 줄) |
| dungeons | 10 | 던전 |
| dungeon_drops | 42 | 던전 드롭 조건 |
| weapon_dungeons | 20 | 무기 던전 매핑 |
| crisis_battles | 10 | 위기토벌 |
| crisis_pieces | 22 | 위기토벌 장비 조각 |
| crisis_weapon_stats | 20 | 위기토벌 무기 스탯 조건 |
| crisis_rewards | 80 | 위기토벌 실제 보상 목록 |

건수 검사는 `EXPECTED`에 있는 테이블만 대상으로 합니다. 나머지 테이블(`item_main_effects`, `item_growth_effects`, `dungeon_drop_attributes`, `crisis_piece_attributes`, `set_effects`)은 건수를 출력하지만 기대값은 없습니다.

## 테이블 관계

```
attributes ─┬─ items (attr)
            ├─ dungeon_drop_attributes
            ├─ crisis_piece_attributes
            ├─ crisis_weapon_stats
            └─ weapon_dungeons

sets ─┬─ set_effects ── effects
      ├─ items (set_id)
      ├─ dungeon_drops
      └─ crisis_pieces

items ─┬─ item_main_effects ── effects
       ├─ item_growth_effects ── effects
       ├─ item_options
       └─ crisis_rewards

dungeons ─┬─ dungeon_drops ── dungeon_drop_attributes
          └─ weapon_dungeons ── effects

crisis_battles ─┬─ crisis_pieces ── crisis_piece_attributes
                ├─ crisis_weapon_stats
                └─ crisis_rewards
```

## Excel 시트와 테이블 대응

| Excel 시트 | 테이블 | 비고 |
|---|---|---|
| 효과코드 | effects | 시트 10행 + `pen`, `ult_energy` 2행 |
| 세트 | sets, set_effects | '세트 효과 분류'를 set_effects로 펼침 |
| 장비 | items, item_main_effects, item_growth_effects | 주요 효과와 성장 효과를 나눔 |
| 장비옵션 | item_options | 장비 이름이 장비 시트와 같은지 확인 |
| 던전드롭 | dungeons, dungeon_drops, dungeon_drop_attributes | 던전 목록은 던전드롭과 무기던전에서 모음 |
| 무기던전 | weapon_dungeons | |
| 위기토벌 | crisis_battles | |
| 위기토벌_장비 | crisis_pieces, crisis_piece_attributes | |
| 위기토벌_무기 | crisis_weapon_stats | |
| 위기토벌_보상 | crisis_rewards | '출처' 열은 모두 '입력'이라 저장하지 않음 |
| 설명 | (없음) | 사람이 읽는 안내 시트라 변환하지 않음 |

## 정규화 규칙

Excel의 표기를 그대로 두면 검색과 검증이 어려워서, 변환할 때 다음 규칙을 적용합니다.

1. **효과 라벨과 코드**: 셀에는 한글 라벨 또는 코드(`pen`, `ult_energy`)가 섞여 있습니다. 둘 다 같은 `effects.code`로 바꿉니다. 정의되지 않은 값은 오류로 처리합니다.
2. **무기 스탯 이름**: 장비 시트는 `에너지`, `초월`을 쓰고, 위기토벌 무기 시트는 `에너지 회복 증폭`, `초월 강도`를 씁니다. 모두 `에너지`, `초월`로 맞춥니다.
3. **속성 없음**: 던전 드롭과 위기토벌 조각에서 `속성 없음`이나 빈 값은 "속성 제한 없음"으로 봅니다. `dungeon_drop_attributes`와 `crisis_piece_attributes`에 행을 만들지 않습니다.
4. **성급**: `기본`은 `star = 0`, `N성`은 `star = N`으로 저장합니다.
5. **성장 효과**: `효과@N성` 형식을 `min_star = N`으로 나누고, 원본 순서는 `seq`에 남깁니다.
6. **상의·하의**: 속성이 없으므로 `items.attr`은 NULL입니다. 세트는 있습니다.
7. **무기**: 세트가 없으므로 `items.set_id`는 NULL이고, `weapon_type`, `weapon_base`가 있습니다.

## 효과 필터 설정

`effects.is_filter`는 검색과 강조 필터에 쓸지 정합니다. 현재 값은 다음과 같습니다.

- 필터 대상 (1): 치명타 피해, 치명타 확률, 초월 강도, 초월 치명타 확률, 아머 파괴 효율, 에너지 회복 증폭, 치료 보너스, 쿨타임 감소
- 툴팁 전용 (0): 액티브·궁극 스킬 피해(`skill`), 일반·강공 피해(`basic`), 방어 관통(`pen`), 궁극 에너지 회복 속도(`ult_energy`)

`pen`과 `ult_energy`의 표시 이름은 Excel에 없어서 임시로 넣었습니다. 나중에 Excel 효과코드 시트에 추가하면 `EXTRA_EFFECTS`에서 제거합니다.

## 검증 항목

`build_database.py`는 다음을 확인합니다.

1. **입력 검사**: 시트와 열이 있는지, 효과 라벨과 속성, 세트, 장비 이름이 정의된 값인지, 성급과 성장 효과 형식이 맞는지
2. **DB 제약**: 분류별 필수 값(예: 상의에는 속성이 없고 귀걸이에는 있음), 중복 키, 성급 범위
3. **건수**: `EXPECTED`와 실제 건수 비교
4. **외래키**: `PRAGMA foreign_key_check`로 참조가 끊어진 행이 없는지
5. **무결성**: `PRAGMA integrity_check`
6. **위기토벌 보상 규칙**: 각 위기토벌의 `crisis_rewards`가 조각 조건과 무기 스탯 조건으로 계산한 후보와 같은지. 어긋나면 어떤 장비가 빠지거나 더 들어갔는지 이름으로 보여 줍니다.

장비옵션 시트의 이름이 장비 시트와 다르면 해당 행을 실패로 처리합니다. 조용히 건너뛰지 않습니다.

## 웹용 데이터 (docs/data.json)

`scripts/export_web_data.py`가 `database/app.db`를 읽어 만듭니다. 같은 로더(`load_catalog`)를 써서 데스크톱 앱과 로딩 규칙이 같습니다.

건수 검사는 데스크톱 기대 건수와 같습니다(items 96, dungeons 10, rewards 10, sets 10, effects 12, attributes 10, item_options 672). 하나라도 다르면 파일을 쓰지 않고 종료 코드 1로 끝납니다.

| 키 | 내용 |
|---|---|
| attributes | 속성 이름 배열 (표시 순서) |
| effects | code, label, is_filter |
| sets | name, bonus_2, bonus_4, set_effects |
| items | id, name, category, set, attr, weapon_base, base_text, main, growth (effect, min_star) |
| item_options | 장비 이름 → [{option, level, description}] |
| dungeons | name, drops (set, category, attrs) |
| weapon_links | attr, weapon_base, dungeons |
| rewards | name, pieces (set, category, attrs), stats (attr, weapon_base) |

`attrs`가 `null`이면 속성 제한이 없다는 뜻입니다.

## 변경 절차

1. Excel 원본을 수정하고 저장합니다.
2. `py scripts/build_database.py`를 실행합니다.
3. 건수가 바뀌었다면 의도한 변경인지 확인하고 `EXPECTED`를 고칩니다.
4. 실패 항목이 나오면 Excel을 고쳐서 다시 실행합니다. 스키마나 스크립트를 고치는 것은 Excel 구조 자체가 바뀐 경우에만 합니다.
5. 웹 데이터를 다시 만듭니다: `py scripts/export_web_data.py`, 이어서 `node scripts/verify_web_rules.js`로 규칙을 확인합니다.

`database/app.db`는 직접 수정하지 않습니다. 필요하면 언제든 다시 만들 수 있습니다.