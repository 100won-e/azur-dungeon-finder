/* 화면 목록과 강조 규칙 (screen.py 이식). 브라우저와 Node.js에서 함께 씁니다. */
(function (root, factory) {
  if (typeof module === "object" && module.exports) {
    module.exports = factory();
  } else {
    root.AzurScreen = factory();
  }
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  const SUFFIX = { 귀걸이: "머리", 반지: "팔", 상의: "상의", 하의: "하의" };

  function createScreen(catalog, R) {
    const acc = catalog.items.filter((it) => !it.isWeapon);
    const wpn = catalog.items.filter((it) => it.isWeapon);
    const rewardByName = new Map(catalog.rewards.map((r) => [r.name, r]));

    const dropsOf = (d) => catalog.drops[d] || [];
    const wdOf = (it) => catalog.weaponDungeons[it.attr + "|" + it.weaponBase] || [];

    function pieceItems(p, useAttrs) {
      return acc.filter(
        (it) =>
          it.setName === p.setName &&
          it.category === p.category &&
          (!useAttrs || p.attrs === null || p.attrs.includes(it.attr))
      );
    }

    function dropText(p) {
      return `${p.setName} ${SUFFIX[p.category]}`;
    }

    function pieceText(p) {
      const suffix = p.category === "귀걸이" ? "머리" : "팔";
      const bracket = p.attrs && p.attrs.length ? ` [${p.attrs.join(", ")}]` : "";
      return `${p.setName} ${suffix} 장식${bracket}`;
    }

    // 강조 판정 (hitAccOf)
    function hitAcc(it, s) {
      if (s.setName && it.setName !== s.setName) return false;
      if (!s.setName && !(s.attr || s.eff)) return false;
      if (!s.attr && !s.eff) return true;
      if (!R.accCand(it, s.attr, s.eff)) return false;
      return !s.setOnly || (!!s.eff && R.setHas(it.setName, s.eff));
    }

    // 강조 판정 (hitWpnOf): 세트 효과만 강조일 때는 무기를 강조하지 않습니다.
    function hitWpn(cond, s) {
      return !s.setOnly && !!s.attr && cond;
    }

    // 장비 옆 배지 (accBadge / wpnBadge)
    function badge(it, eff) {
      if (!eff) return "";
      const p = R.prio(it, eff);
      if (p === 3) return " · 세트";
      if (p === 2) return " · 기본";
      if (p === 1) {
        const stars = it.growth.filter((g) => g[0] === eff).map((g) => g[1]);
        return stars.length ? ` · ${Math.min(...stars)}성~` : "";
      }
      return "";
    }

    // 강조된 장비는 primary, 나머지는 more로 나눕니다.
    function fill(specs, q, titleHit) {
      const primary = [];
      const more = [];
      for (const [label, items, hit] of specs) {
        const visible = items.filter((it) => !q || titleHit || it.name.includes(q));
        if (!visible.length) continue;
        const hits = visible.filter((it) => hit(it)).map((it) => it.name);
        const rest = visible.filter((it) => !hit(it)).map((it) => it.name);
        if (hits.length) primary.push({ label, names: hits });
        if (rest.length) more.push({ label, names: rest });
      }
      return primary.length || more.length ? { primary, more } : null;
    }

    // ----- 던전 -----
    function dungeonBase(s) {
      const q = s.text.trim();
      let base;
      if (s.attr || s.eff || s.setName) {
        base = R.dungeonList(s.attr, s.eff, s.setName);
      } else {
        base = s.text ? catalog.dungeonOrder.slice() : [];
      }
      if (q) {
        base = base.filter(
          (d) =>
            d.includes(q) ||
            dropsOf(d).some(
              (p) =>
                dropText(p).includes(q) ||
                pieceItems(p, false).some((it) => it.name.includes(q))
            )
        );
      }
      return base;
    }

    function dungeonCards(s) {
      const q = s.text.trim();
      const cards = [];
      for (const d of dungeonBase(s)) {
        const titleHit = !!s.text && d.includes(s.text);
        const specs = [];
        const badges = new Map();

        const wpnItems = s.attr
          ? wpn.filter((it) => it.attr === s.attr && wdOf(it).includes(d))
          : [];
        if (wpnItems.length) {
          specs.push([`무기 · ${s.attr}`, wpnItems, () => hitWpn(true, s)]);
        }

        for (const p of dropsOf(d)) {
          const items = pieceItems(p, true);
          for (const it of items) {
            if (!badges.has(it.name)) badges.set(it.name, badge(it, s.eff));
          }
          specs.push([`${p.category} · ${p.setName}`, items, (it) => hitAcc(it, s)]);
        }

        const f = fill(specs, q, titleHit);
        if (!f) continue;
        const score = s.attr || s.eff ? R.dungeonScore(d, s.attr, s.eff) : 0;
        cards.push({ title: d, primary: f.primary, more: f.more, sets: [], badges, score });
      }
      return cards;
    }

    // ----- 위기토벌 -----
    function rewardMatches(r, q) {
      if (r.name.includes(q)) return true;
      for (const p of r.pieces) {
        if (pieceText(p).includes(q)) return true;
        if (pieceItems(p, false).some((it) => it.name.includes(q))) return true;
      }
      return r.stats.some(([sa]) => wpn.some((it) => it.attr === sa && it.name.includes(q)));
    }

    function rewardBase(s) {
      const q = s.text.trim();
      const order =
        s.attr || s.eff
          ? R.rankRewards(s.attr, s.eff)
          : catalog.rewards.map((r) => r.name);
      let rewards = order.map((n) => rewardByName.get(n));
      if (s.setName) {
        rewards = rewards.filter((r) => R.rewardHasSet(r, s.setName, s.attr, s.eff));
      }
      if (!s.attr && !s.eff && !s.setName && !q) rewards = [];
      if (q) rewards = rewards.filter((r) => rewardMatches(r, q));
      return rewards;
    }

    function rewardCards(s) {
      const q = s.text.trim();
      const cards = [];
      for (const r of rewardBase(s)) {
        const titleHit = !!s.text && r.name.includes(s.text);
        const specs = [];
        const badges = new Map();

        for (const p of r.pieces) {
          const items = pieceItems(p, true);
          for (const it of items) {
            if (!badges.has(it.name)) badges.set(it.name, badge(it, s.eff));
          }
          specs.push([`${p.category} · ${p.setName}`, items, (it) => hitAcc(it, s)]);
        }

        for (const [sa, se] of r.stats) {
          if (!s.attr || sa !== s.attr) continue;
          const items = wpn.filter((it) => it.attr === sa && it.weaponBase === se);
          specs.push([
            `무기 · ${sa}`,
            items,
            (it) => hitWpn((!s.attr || it.attr === s.attr) && R.wpnCand(it, sa), s),
          ]);
        }

        const f = fill(specs, q, titleHit);
        if (!f) continue;
        const sets = [...new Set(r.pieces.map((p) => p.setName))];
        const score = s.attr || s.eff ? R.rewardScore(r, s.attr, s.eff) : 0;
        cards.push({ title: r.name, primary: f.primary, more: f.more, sets, badges, score });
      }
      return cards;
    }

    return { dungeonCards, rewardCards };
  }

  return { createScreen };
});