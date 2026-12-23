# 프로젝트 맥락

## 목적
HTML 던전 찾기를 두 가지 형태로 제공한다.
- 데스크톱 앱 (PySide6, 단일 EXE)
- 웹 버전 (HTML/JavaScript, GitHub Pages 공개)

## 데이터 흐름
data_source/아주르_프로밀리아_장비_DB.xlsx
→ scripts/build_database.py → database/app.db (생성물) → 데스크톱 앱 (읽기 전용)
→ scripts/export_web_data.py → docs/data.json (생성물) → 웹 (docs/index.html, rules.js, screen.js, app.js)

## 규칙
- Excel이 원본이다. database/app.db와 docs/data.json은 직접 수정하지 않는다.
- 효과 필터 제외: pen, ult_energy, skill, basic (툴팁 표시만)
- 재구현하지 않을 함수: rowEl, dungeonRow, hitAcc, hitWpn, effects
- 무기 스탯 표기: '초월'과 '초월 강도', '에너지'와 '에너지 회복 증폭'은 같은 의미다.
- 던전 드롭의 '속성 없음'과 빈 값은 같은 의미다.
- 계산 규칙의 기준은 Python(rules.py)이다. 웹 rules.js는 이를 옮긴 것이며, scripts/verify_web_rules.js가 1089개 키로 같은지 확인한다.
- docs/ 폴더는 GitHub Pages로 공개된다. 설계 문서와 미리보기 이미지는 notes/에 둔다. 저장소 자체는 Public이라 notes/도 GitHub에서 보인다.

## 현재 단계
- 데스크톱: 규칙 스냅샷 1089개 통과, 테스트 11개 통과. 화면 스냅샷 스크립트는 미작성.
- 웹: 데이터 내보내기, 계산 로직(1089개 키 통과), 화면·툴팁 완료.
- 공개: Settings → Pages (Branch main, /docs)로 배포 완료. 공개 주소 확인됨.
- 패치 절차는 notes/PATCH_GUIDE.md 참고.

## 데이터를 바꿨을 때 실행 순서
1. py scripts/build_database.py
2. py scripts/export_web_data.py
3. node scripts/verify_web_rules.js
4. py -m pytest tests -q
5. 커밋 후 푸시

## 참고 자료
legacy/아주르_프로밀리아_던전_찾기.html (비교용, 읽기 전용, 웹 페이지에는 올리지 않음)

## 작업 방식
변경과 관련된 파일만 연다. 전체 데이터는 출력하지 않는다.