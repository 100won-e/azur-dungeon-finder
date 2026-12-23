# 아주르 프로밀리아 던전 찾기

기존 HTML 던전 찾기를 두 가지 형태로 재구성한 프로젝트입니다.

- 데스크톱 앱: PySide6 기반, 단일 EXE로 배포
- 웹 버전: HTML/JavaScript, GitHub Pages로 공개

**웹 버전 바로가기:** https://100won-e.github.io/azur-dungeon-finder/

데이터 원본은 `data_source/`의 Excel이며, 앱과 웹은 여기서 만든 데이터를 읽습니다.

## 미리보기

| 데스크톱 앱 | 웹 버전 |
|---|---|
| ![데스크톱 앱 미리보기](notes/gui_preview_desktop_fire_critdmg.png) | ![웹 버전 미리보기](notes/gui_preview_web_fire_critdmg.png) |

## 데이터 만들기

Excel을 고친 뒤에는 아래 순서로 실행합니다.

```powershell
py scripts/build_database.py      # database/app.db 생성 (데스크톱용)
py scripts/export_web_data.py     # docs/data.json 생성 (웹용)
node scripts/verify_web_rules.js  # 웹 계산 규칙 검증
```

`database/app.db`와 `docs/data.json`은 생성물이라 직접 고치지 않습니다.

## 데스크톱 앱 실행

```powershell
py -m pip install -r requirements.txt
py -m azur_promilia
```

테스트:

```powershell
py -m pytest tests -q
```

## 웹 버전 실행 (로컬)

```powershell
cd docs
py -m http.server 8000
```

브라우저에서 `http://localhost:8000`을 엽니다. `file://`로 열면 데이터를 읽지 못하니 반드시 서버를 거쳐야 합니다.

## 폴더 구성

| 경로 | 내용 |
|---|---|
| `data_source/` | Excel 원본 |
| `database/` | 스키마와 생성된 SQLite (`app.db`) |
| `src/azur_promilia/` | 데스크톱 앱 코드 |
| `docs/` | 웹 버전 (GitHub Pages 공개 폴더) |
| `scripts/` | 데이터 변환과 검증 스크립트 |
| `tests/` | 테스트와 규칙 기대값 |
| `notes/` | 설계 문서와 미리보기 이미지 (웹 페이지에는 올리지 않음) |
| `legacy/` | 기존 HTML (비교용, 웹 페이지에는 올리지 않음) |