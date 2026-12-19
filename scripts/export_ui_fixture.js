// 기존 HTML의 화면 목록·강조 규칙을 Node.js로 실행해 기대값(JSON)을 만듭니다.
// 사용법: node scripts/export_ui_fixture.js legacy/아주르_프로밀리아_던전_찾기.html tests/fixtures/html_ui_expected.json
// UI 함수(renderDungeons, renderRewards, fillCard, hitAccOf, hitWpnOf)의 조건문을 DOM 없이 옮긴 것입니다.
const fs = require('fs');
const vm = require('vm');

const [htmlPath, outPath] = process.argv.slice(2);
const html = fs.readFileSync(htmlPath, 'utf8');
const m = html.match(/<script id="engine">([\s\S]*?)<\/script>/);
if (!m) { console.error('engine 스크립트를 찾을 수 없습니다.'); process.exit(1); }

const ATTRS = ['불', '물', '번개', '땅', '바람', '나무', '얼음', '빛', '어둠', '무속성'];
const QUERIES = ['불', '해초 좀', '머리', '고양', '무기', '장식', '창공의 협주', '없는검색어', '번개', ' 파쇄'];
const ctx = {};
vm.runInNewContext(m[1] + `globalThis.__api = { available, rankDungeons, rankRewards, DROPS, REWARDS, SET_NAMES, EFFECTS, ACC, WPN, WEAPON_DUNGEON, statCands, wpnCand, wpnHas, accCand, setHas, pool, slotOf };`, ctx);
const { available, rankDungeons, rankRewards, DROPS, REWARDS, SET_NAMES, EFFECTS, ACC, WPN, WEAPON_DUNGEON, statCands, wpnCand, wpnHas, pool, slotOf, accCand, setHas } = ctx.__api;

const KIND_OF = { '귀': '귀걸이', '반': '반지', '상': '상의', '하': '하의' };
const state = { attr: '', eff: '', setSel: '', setOnly: false, q: '' };

function matchesQ(s) { return !!state.q && s.includes(state.q); }
function hitAccOf(n, a, e) {
  if (state.setSel && ACC[n].set !== state.setSel) return false;
  if (!state.setSel && !(a || e)) return false;
  if (!a && !e) return true;
  if (!accCand(n, a, e)) return false;
  return !state.setOnly || (!!e && setHas(ACC[n].set, e));
}
function hitWpnOf(cond) {
  if (state.setSel || state.setOnly) return false;
  return !!(state.attr || state.eff) && cond;
}
function fillCard(specs, q, titleHit) {
  const primary = [], more = [];
  specs.forEach(sp => {
    const names = sp.names.filter(n => !q || titleHit || n.includes(q));
    if (!names.length) return;
    const hits = names.filter(n => sp.hit(n));
    const rest = names.filter(n => !sp.hit(n));
    if (hits.length) primary.push([sp.label, hits]);
    if (rest.length) more.push([sp.label, rest]);
  });
  if (!primary.length && !more.length) return null;
  return { primary, more };
}
function dungeonList(a, e, set) {
  if (!a && !e && !set) return state.q ? Object.keys(DROPS) : [];
  let base = (a || e) ? rankDungeons(a, e) : Object.keys(DROPS);
  if (set) base = base.filter(d => (DROPS[d] || []).some(([n]) => SET_NAMES.find(s => n.startsWith(s)) === set));
  return base;
}
function dungeonCards() {
  const a = state.attr || null, e = state.eff || null, set = state.setSel || '';
  const q = state.q.trim();
  let list = dungeonList(a, e, set);
  if (q) list = list.filter(d => d.includes(q) || (DROPS[d] || []).some(([n]) => SET_NAMES.some(s => n.startsWith(s) && (pool(s, slotOf(n)).some(x => x.includes(q)) || n.includes(q)))));
  const cards = [];
  list.forEach(d => {
    const titleHit = matchesQ(d);
    const specs = [];
    Object.keys(WEAPON_DUNGEON).forEach(k => {
      const [ka, ke] = k.split('|');
      if (!WEAPON_DUNGEON[k].includes(d)) return;
      const names = Object.keys(WPN).filter(n => WPN[n].attr === ka && wpnHas(n, ke));
      specs.push({ label: '무기 · ' + ka, names, hit: n => hitWpnOf((!a || WPN[n].attr === a) && (!e || wpnHas(n, e))) });
    });
    (DROPS[d] || []).forEach(([name, attrs]) => {
      const sname = SET_NAMES.find(s => name.startsWith(s));
      const names = pool(sname, slotOf(name)).filter(n => !attrs || attrs.includes(ACC[n].attr));
      specs.push({ label: KIND_OF[slotOf(name)] + ' · ' + sname, names, hit: n => hitAccOf(n, a, e) });
    });
    const fill = fillCard(specs, q, titleHit);
    if (!fill) return;
    cards.push({ title: d, primary: fill.primary, more: fill.more, sets: [] });
  });
  return cards;
}
function rewardCards() {
  const a = state.attr || null, e = state.eff || null, set = state.setSel || '';
  const q = state.q.trim();
  const order = (a || e) ? rankRewards(a, e) : REWARDS.map(r => r.name);
  let list = order.map(name => REWARDS.find(x => x.name === name));
  if (set) list = list.filter(r => r.pieces.some(p => SET_NAMES.find(s => p.startsWith(s)) === set));
  if (!a && !e && !set && !q) list = [];
  if (q) list = list.filter(r => r.name.includes(q) || r.pieces.some(p => SET_NAMES.some(s => p.startsWith(s) && (pool(s, slotOf(p)).some(x => x.includes(q)) || p.includes(q)))) || r.stats.some(st => Object.keys(WPN).some(n => WPN[n].attr === st.split('|')[0] && n.includes(q))));
  const cards = [];
  list.forEach(r => {
    const titleHit = matchesQ(r.name);
    const specs = [];
    r.pieces.forEach(p => {
      const sname = SET_NAMES.find(s => p.startsWith(s));
      const slot = slotOf(p);
      const b = p.match(/\[(.*)\]/);
      const br = b ? b[1].split(',').map(x => x.trim()) : null;
      const names = pool(sname, slot).filter(n => !br || br.includes(ACC[n].attr));
      specs.push({ label: KIND_OF[slot] + ' · ' + sname, names, hit: n => hitAccOf(n, a, e) });
    });
    r.stats.forEach(st => {
      const [sa, se] = st.split('|');
      const names = statCands(sa, se);
      specs.push({ label: '무기 · ' + sa, names, hit: n => hitWpnOf((!a || WPN[n].attr === a) && wpnCand(n, sa, e)) });
    });
    const fill = fillCard(specs, q, titleHit);
    if (!fill) return;
    const sets = [...new Set(r.pieces.map(p => SET_NAMES.find(s => p.startsWith(s))))];
    cards.push({ title: r.name, primary: fill.primary, more: fill.more, sets });
  });
  return cards;
}

// 검색 조합 생성: 전체 격자(검색어 없음, 세트 강조 켜기/끄기) + 검색어별 일부 격자
const attrs = ['', ...ATTRS];
const effs = ['', ...EFFECTS.map(x => x.key)];
const sets = ['', ...SET_NAMES];
const combos = [];
for (const a of attrs) for (const e of effs) for (const s of sets) combos.push([a, e, s]);
const cases = [];
combos.forEach(([a, e, s], i) => {
  cases.push([a, e, s, false, '']);
  if (i % 2 === 0) cases.push([a, e, s, true, '']);
});
QUERIES.forEach((q, qi) => combos.forEach(([a, e, s], j) => {
  if ((j + qi * 3) % 10 === 0) cases.push([a, e, s, j % 2 === 0, q]);
}));

const out = {};
for (const [a, e, s, only, q] of cases) {
  state.attr = a; state.eff = e; state.setSel = s; state.setOnly = only; state.q = q;
  if (state.attr && state.eff && !available(state.attr, state.eff)) state.eff = '';
  out[`${a}|${e}|${s}|${only ? 1 : 0}|${q}`] = {
    eff: state.eff,
    dungeons: dungeonCards(),
    rewards: rewardCards(),
  };
}
fs.writeFileSync(outPath, JSON.stringify({ source: htmlPath.split(/[\\/]/).pop(), cases: out }));
console.log(`케이스 ${Object.keys(out).length}개 저장: ${outPath}`);
