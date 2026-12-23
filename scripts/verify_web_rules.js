"use strict";
// 웹 계산 로직(docs/rules.js)을 Python 스냅샷(tests/fixtures/rules_expected.json)과 비교합니다.
// 실행: node scripts/verify_web_rules.js

const fs = require("fs");
const path = require("path");
const rules = require("../docs/rules.js");

const root = path.resolve(__dirname, "..");
const data = JSON.parse(fs.readFileSync(path.join(root, "docs", "data.json"), "utf8"));
const raw = JSON.parse(
  fs.readFileSync(path.join(root, "tests", "fixtures", "rules_expected.json"), "utf8")
);
const expected = raw.cases ?? raw;

const catalog = rules.buildCatalog(data);
const R = rules.createRules(catalog);

const attrs = ["", ...catalog.attributes];
const effs = ["", ...catalog.filterCodes];
const sets = ["", ...catalog.setNames];

const FIELDS = ["eff", "available", "dungeons", "rewards"];
const mismatches = [];
const badKeys = new Set();
let total = 0;

for (const a0 of attrs) {
  for (const e0 of effs) {
    for (const s0 of sets) {
      const key = [a0, e0, s0].join("|");
      total++;

      const a = a0 || null;
      const eRaw = e0 || null;
      const s = s0 || null;

      const effective = R.effectiveEffect(a, eRaw);
      const actual = {
        eff: effective ?? "",
        available: a && eRaw ? R.available(a, eRaw) : null,
        dungeons: R.dungeonList(a, effective, s),
        rewards: R.rewardList(a, effective, s),
      };

      const exp = expected[key];
      if (exp === undefined) {
        mismatches.push({ key, field: "(키 없음)" });
        badKeys.add(key);
        continue;
      }

      for (const f of FIELDS) {
        const ev = f === "eff" ? exp[f] ?? "" : exp[f];
        if (JSON.stringify(ev) !== JSON.stringify(actual[f])) {
          mismatches.push({ key, field: f, expected: ev, actual: actual[f] });
          badKeys.add(key);
        }
      }
    }
  }
}

const expectedCount = Object.keys(expected).length;
console.log(`검사 키: ${total}개 / 스냅샷 키: ${expectedCount}개`);

if (mismatches.length === 0 && total === expectedCount) {
  console.log("통과: 모든 키와 필드가 스냅샷과 같습니다.");
  process.exit(0);
}

console.log(`불일치 키: ${badKeys.size}개, 불일치 항목: ${mismatches.length}개`);
for (const m of mismatches.slice(0, 5)) {
  console.log("---");
  console.log("키:", m.key, "필드:", m.field);
  if ("expected" in m) {
    console.log("  기대:", JSON.stringify(m.expected));
    console.log("  실제:", JSON.stringify(m.actual));
  }
}
process.exit(1);