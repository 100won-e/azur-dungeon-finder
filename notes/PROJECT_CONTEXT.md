# 프로젝트 맥락

## 목적
HTML 던전 찾기를 PySide6 데스크톱 앱으로 재구성하고 단일 EXE로 배포한다.

## 데이터 흐름
data_source/아주르_프로밀리아_장비_DB.xlsx → scripts/build_database.py → database/app.db(생성물) → 앱(읽기 전용)

## 규칙
- Excel이 원본이다. app.db는 직접 수정하지 않는다.
- 효과 필터 제외: pen, ult_energy, skill, basic (툴팁 표시만)
- 재구현하지 않을 함수: rowEl, dungeonRow, hitAcc, hitWpn, effects
- 무기 스탯 표기는 '초월'과 '초월 강도', '에너지'와 '에너지 회복 증폭'이 같은 의미다.
- 던전 드롭의 '속성 없음'과 빈 값은 같은 의미다.

## 현재 단계
1단계(조사·대조) 완료. 다음: 스키마 확정 → 변환기 작성.

## 참고 자료
legacy/아주르_프로밀리아_던전_찾기.html (비교용, 읽기 전용)

## 작업 방식
변경과 관련된 파일만 연다. 전체 데이터는 출력하지 않는다.