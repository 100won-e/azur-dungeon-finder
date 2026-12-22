"""현재 Python 규칙 기준으로 tests/fixtures/rules_expected.json을 다시 만듭니다.

주의: 이 파일은 원본 HTML 결과가 아니라 현재 규칙의 스냅샷입니다.
규칙을 바꾼 뒤 결과가 달라지면 테스트가 알려 주는 용도입니다.

실행 (프로젝트 루트에서): py scripts\\export_rules_snapshot.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from azur_promilia.data.catalog_loader import load_catalog  # noqa: E402
from azur_promilia.services.rules import Rules  # noqa: E402

ATTRS = ("불", "물", "번개", "땅", "바람", "나무", "얼음", "빛", "어둠", "무속성")
OUT = ROOT / "tests" / "fixtures" / "rules_expected.json"


def main() -> None:
    catalog = load_catalog(ROOT / "database" / "app.db")
    rules = Rules(catalog)
    cases = {}
    for a in ("", *ATTRS):
        for e in ("", *catalog.filter_codes):
            for s in ("", *catalog.set_names):
                attr, eff_in, set_name = a or None, e or None, s or None
                eff = rules.effective_effect(attr, eff_in)
                cases[f"{a}|{e}|{s}"] = {
                    "eff": eff or "",
                    "available": rules.available(attr, eff_in) if (attr and eff_in) else None,
                    "dungeons": rules.dungeon_list(attr, eff, set_name),
                    "rewards": rules.reward_list(attr, eff, set_name),
                }
    data = {"source": "현재 Python 규칙 스냅샷 (원본 HTML 아님, 회귀 기준선)", "cases": cases}
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"케이스 {len(cases)}개 저장: {OUT}")


if __name__ == "__main__":
    main()