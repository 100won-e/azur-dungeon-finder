/* 아주르 프로밀리아 던전 찾기 계산 규칙 (rules.py 이식).
 * 브라우저: <script src="rules.js"> 로 읽으면 window.AzurRules 가 생깁니다.
 * Node.js: require("../docs/rules.js") 로 읽습니다.
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) {
    module.exports = factory();
  } else {
    root.AzurRules = factory();
  }
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  const weaponKey = (attr, base) => attr + "|" + base;

  // data.json(export_web_data.py 결과)을 계산용 구조로 바꿉니다.
  function buildCatalog(data) {
    const filterCodes = data.effects.filter((e) => e.is_filter).map((e) => e.code);

    const effectLabels = {};
    for (const e of data.effects) effectLabels[e.code] = e.label;

    const setEffects = {};
    const setBonus = {};
    for (const s of data.sets) {
      setEffects[s.name] = new Set(s.set_effects);
      setBonus[s.name] = [s.bonus_2, s.bonus_4];
    }

    const items = data.items.map((it) => ({
      id: it.id,
      name: it.name,
      category: it.category,
      setName: it.set ?? null,
      attr: it.attr ?? null,
      weaponBase: it.weapon_base ?? null,
      baseText: it.base_text ?? null,
      main: it.main.slice(),
      growth: it.growth.map((g) => [g.effect, g.min_star]),
      isWeapon: it.category === "무기",
      isUpperLower: it.category === "상의" || it.category === "하의",
    }));

    const drops = {};
    for (const d of data.dungeons) {
      drops[d.name] = d.drops.map((p) => ({
        setName: p.set,
        category: p.category,
        attrs: p.attrs ?? null,
      }));
    }

    const weaponDungeons = {};
    for (const w of data.weapon_links) {
      weaponDungeons[weaponKey(w.attr, w.weapon_base)] = w.dungeons.slice();
    }

    const rewards = data.rewards.map((r) => ({
      name: r.name,
      pieces: r.pieces.map((p) => ({
        setName: p.set,
        category: p.category,
        attrs: p.attrs ?? null,
      })),
      stats: r.stats.map((s) => [s.attr, s.weapon_base]),
    }));

    return {
      items,
      effectLabels,
      filterCodes,
      setNames: data.sets.map((s) => s.name),
      setEffects,
      setBonus,
      attributes: data.attributes.slice(),
      dungeonOrder: data.dungeons.map((d) => d.name),
      drops,
      weaponDungeons,
      rewards,
    };
  }

  function createRules(catalog) {
    const filterSet = new Set(catalog.filterCodes);
    const acc = catalog.items.filter((it) => !it.isWeapon);
    const wpn = catalog.items.filter((it) => it.isWeapon);
    const rewardByName = new Map(catalog.rewards.map((r) => [r.name, r]));

    const dropsOf = (d) => catalog.drops[d] || [];
    const weaponDungeonsOf = (attr, base) => catalog.weaponDungeons[weaponKey(attr, base)] || [];

    // ----- 기본 판정 -----
    function setHas(setName, e) {
      return !!e && !!setName && !!catalog.setEffects[setName] && catalog.setEffects[setName].has(e);
    }

    function has(it, e) {
      return !!e && (it.main.includes(e) || it.growth.some((g) => g[0] === e));
    }

    function accCand(it, a, e) {
      if (it.isUpperLower) return !!e && setHas(it.setName, e);
      return (!a || it.attr === a) && (!e || has(it, e) || setHas(it.setName, e));
    }

    // 무기 후보: 속성만 봅니다. 효과는 무기 목록에 쓰지 않습니다.
    function wpnCand(it, a) {
      return !a || it.attr === a;
    }

    function pieceCands(spec, a, e) {
      return acc.filter(
        (it) =>
          it.setName === spec.setName &&
          it.category === spec.category &&
          (spec.attrs === null || spec.attrs.includes(it.attr)) &&
          accCand(it, a, e)
      );
    }

    function statCands(attr, base) {
      return wpn.filter((it) => it.attr === attr && it.weaponBase === base);
    }

    // 우선순위: 세트 효과(3) > 기본 옵션(2) > 성장 옵션(1)
    function prio(it, e) {
      if (!e) return 0;
      if (!it.isWeapon) {
        if (it.isUpperLower) return setHas(it.setName, e) ? 3 : 0;
        if (setHas(it.setName, e)) return 3;
      } else if (e === "armor") {
        return 0;
      }
      if (it.main.includes(e)) return 2;
      return it.growth.some((g) => g[0] === e) ? 1 : 0;
    }

    function weaponCands(a) {
      if (!a) return [];
      return wpn.filter((it) => it.attr === a);
    }

    function attrWeaponDungeonNames(a) {
      const out = [];
      if (!a) return out;
      for (const it of weaponCands(a)) {
        for (const d of weaponDungeonsOf(it.attr, it.weaponBase)) {
          if (!out.includes(d)) out.push(d);
        }
      }
      return out;
    }

    // ----- 던전 -----
    function dungeonScore(d, a, e) {
      let best = 0;
      for (const spec of dropsOf(d)) {
        for (const it of pieceCands(spec, a, e)) best = Math.max(best, prio(it, e));
      }
      if (a) {
        for (const it of weaponCands(a)) {
          if (weaponDungeonsOf(it.attr, it.weaponBase).includes(d)) {
            best = Math.max(best, prio(it, e));
          }
        }
      }
      return best;
    }

    function dungeonsFor(a, e) {
      if (!a && !e) return [];
      if (e && !filterSet.has(e)) return [];
      const out = [];
      const add = (d) => {
        if (!out.includes(d)) out.push(d);
      };
      for (const d of attrWeaponDungeonNames(a)) add(d);
      for (const d of catalog.dungeonOrder) {
        if (dropsOf(d).some((spec) => pieceCands(spec, a, e).length > 0)) add(d);
      }
      return out;
    }

    function rankDungeons(a, e) {
      return dungeonsFor(a, e)
        .map((d, i) => ({ d, i, s: dungeonScore(d, a, e) }))
        .sort((x, y) => y.s - x.s || x.i - y.i)
        .map((x) => x.d);
    }

    // ----- 위기토벌 -----
    function statHit(r, a, e) {
      if (!a) return false;
      for (const [sa, se] of r.stats) {
        if (sa !== a) continue;
        if (statCands(sa, se).some((it) => wpnCand(it, sa))) return true;
      }
      return false;
    }

    function rewardOk(r, a, e) {
      if (!a && !e) return false;
      if (e && !filterSet.has(e)) return false;
      if (r.pieces.some((spec) => pieceCands(spec, a, e).length > 0)) return true;
      return statHit(r, a, e);
    }

    function rewardScore(r, a, e) {
      let best = 0;
      for (const spec of r.pieces) {
        for (const it of pieceCands(spec, a, e)) best = Math.max(best, prio(it, e));
      }
      if (a) {
        for (const [sa, se] of r.stats) {
          if (sa !== a) continue;
          for (const it of statCands(sa, se)) {
            if (wpnCand(it, sa)) best = Math.max(best, prio(it, e));
          }
        }
      }
      return best;
    }

    function rankRewards(a, e) {
      const scored = [];
      catalog.rewards.forEach((r, i) => {
        if (rewardOk(r, a, e)) scored.push({ n: r.name, i, s: rewardScore(r, a, e) });
      });
      return scored.sort((x, y) => y.s - x.s || x.i - y.i).map((x) => x.n);
    }

    // ----- 세트로 거르기 -----
    function dropHasSet(d, setName) {
      return dropsOf(d).some((s) => s.setName === setName);
    }

    function rewardHasSet(r, setName, a, e) {
      return r.pieces.some((p) => p.setName === setName) || statHit(r, a, e);
    }

    // ----- 화면에 보일 목록 -----
    function dungeonList(a, e, setName) {
      if (!a && !e && !setName) return [];
      let base = a || e ? rankDungeons(a, e) : catalog.dungeonOrder.slice();
      if (setName) {
        const weaponSide = new Set(attrWeaponDungeonNames(a));
        base = base.filter((d) => dropHasSet(d, setName) || weaponSide.has(d));
      }
      return base;
    }

    function rewardList(a, e, setName) {
      if (!a && !e && !setName) return [];
      const order = a || e ? rankRewards(a, e) : catalog.rewards.map((r) => r.name);
      let rewards = order.map((n) => rewardByName.get(n));
      if (setName) rewards = rewards.filter((r) => rewardHasSet(r, setName, a, e));
      return rewards.map((r) => r.name);
    }

    // ----- 칩 판정 -----
    // 속성이 정해지면 상의·하의의 세트 효과로는 칩을 켜지 않습니다.
    function chipCands(spec, a, e) {
      return pieceCands(spec, a, e).filter((it) => !(a && it.isUpperLower));
    }

    function available(a, e) {
      if (a && weaponCands(a).some((it) => has(it, e))) return true;
      for (const d of catalog.dungeonOrder) {
        if (dropsOf(d).some((spec) => chipCands(spec, a, e).length > 0)) return true;
      }
      return catalog.rewards.some((r) =>
        r.pieces.some((spec) => chipCands(spec, a, e).length > 0)
      );
    }

    function effectiveEffect(a, e) {
      if (a && e && !available(a, e)) return null;
      return e || null;
    }

    function setsFor(a, e) {
      if (!a && !e) return catalog.setNames.slice();
      const out = [];
      for (const s of catalog.setNames) {
        for (const it of acc) {
          if (it.setName !== s || (a && it.isUpperLower)) continue;
          if (accCand(it, a, e)) {
            out.push(s);
            break;
          }
        }
      }
      return out;
    }

    return {
    setHas,
    rewardHasSet,
    rewardScore,
    accCand,
    wpnCand,
    prio,
    available,
    effectiveEffect,
    dungeonScore,
    dungeonsFor,
    rankDungeons,
    rankRewards,
    dungeonList,
    rewardList,
    setsFor,
	};
  }

  return { buildCatalog, createRules };
});