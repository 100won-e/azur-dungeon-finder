"use strict";
(function () {
  const WHY = {
    3: "세트 효과 장비가 있어 가장 먼저 보여요",
    2: "기본 옵션으로 나오는 장비가 있어요",
    1: "성장 옵션으로만 나오는 장비예요",
    0: "조건에 맞는 장비가 적어요",
  };

  // 속성 색 (임의 지정. 원본 HTML에는 속성 색 정의가 없었습니다)
  const ATTR_COLORS = {
    불: "#e0603e", 물: "#4a9be8", 번개: "#e8c94a", 땅: "#a07a4b", 바람: "#9fd3c7",
    나무: "#6fbf6a", 얼음: "#8fd8f0", 빛: "#f3eac2", 어둠: "#7b6ba8", 무속성: "#8ea2b6",
  };

  const state = { attr: null, eff: null, setName: null, setOnly: false, text: "" };
  let DATA, C, R, S, itemByName;

  const $ = (id) => document.getElementById(id);
  const esc = (v) =>
    String(v).replace(/[&<>"']/g, (ch) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch]));

  async function init() {
    try {
      DATA = await (await fetch("data.json")).json();
      C = AzurRules.buildCatalog(DATA);
      R = AzurRules.createRules(C);
      S = AzurScreen.createScreen(C, R);
      itemByName = new Map(DATA.items.map((it) => [it.name, it]));
      bindEvents();
      render();
    } catch (err) {
      $("dungeons").textContent = "데이터를 읽지 못했어요: " + err.message;
    }
  }

  function bindEvents() {
    document.addEventListener("click", (e) => {
      const tipTarget = e.target.closest("[data-item],[data-set-tip]");
      if (tipTarget) {
        showTip(tipTarget);
        return;
      }
      hideTip();

      const t = e.target.closest("[data-attr],[data-eff],[data-set-pick]");
      if (!t) return;
      if (t.dataset.attr !== undefined) {
        state.attr = state.attr === t.dataset.attr ? null : t.dataset.attr;
      } else if (t.dataset.eff !== undefined) {
        state.eff = state.eff === t.dataset.eff ? null : t.dataset.eff;
      } else if (t.dataset.setPick !== undefined) {
        state.setName = state.setName === t.dataset.setPick ? null : t.dataset.setPick;
      }
      render();
    });

    $("q").addEventListener("input", (e) => {
      state.text = e.target.value;
      render();
    });
    $("setOnly").addEventListener("change", (e) => {
      state.setOnly = e.target.checked;
      render();
    });

    // 마우스 오버 시 툴팁 (모바일은 탭으로 표시)
    document.addEventListener("mouseover", (e) => {
      const t = e.target.closest("[data-item],[data-set-tip]");
      if (t) showTip(t);
    });
    document.addEventListener("mouseout", (e) => {
      const t = e.target.closest("[data-item],[data-set-tip]");
      if (t && !t.contains(e.relatedTarget)) hideTip();
    });
  }

  function render() {
    // 선택한 효과가 속성과 맞지 않으면 자동으로 해제합니다 (effective_effect)
    const eff = R.effectiveEffect(state.attr, state.eff);
    state.eff = eff;
    const s = {
      attr: state.attr,
      eff,
      setName: state.setName,
      setOnly: state.setOnly,
      text: state.text,
    };

    renderAttrChips();
    renderEffChips(eff);
    renderSetChips();
    renderNotice();
    renderSetPanel(eff);
    renderCards(s);
  }

  function renderAttrChips() {
    $("attrChips").innerHTML = C.attributes
      .map((a) => {
        const pressed = state.attr === a;
        const color = ATTR_COLORS[a] || "#8ea2b6";
        return `<button type="button" class="chip attr-chip" data-attr="${esc(a)}" aria-pressed="${pressed}" style="--c:${color}"><span class="attr-dot"></span>${esc(a)}</button>`;
      })
      .join("");
  }

  function renderEffChips(eff) {
    $("effChips").innerHTML = C.filterCodes
      .map((code) => {
        const label = C.effectLabels[code];
        const off = !!state.attr && !R.available(state.attr, code);
        const disabled = off ? ' disabled title="이 속성으로는 나오는 장비가 없어요"' : "";
        return `<button type="button" class="chip" data-eff="${esc(code)}" aria-pressed="${eff === code}"${disabled}>${esc(label)}</button>`;
      })
      .join("");
  }

  function renderSetChips() {
    $("setChips").innerHTML = C.setNames
      .map((n) => `<button type="button" class="chip" data-set-pick="${esc(n)}" aria-pressed="${state.setName === n}">${esc(n)}</button>`)
      .join("");
  }

  function renderNotice() {
    const hidden = state.attr && C.filterCodes.some((c) => !R.available(state.attr, c));
    $("notice").textContent = hidden ? "흐리게 보이는 효과는 이 속성으로 나오지 않아요." : "";
  }

  function renderSetPanel(eff) {
    const sets = state.attr || eff ? R.setsFor(state.attr, eff) : C.setNames;
    const sel = sets.includes(state.setName) ? state.setName : null;

    $("setTabs").innerHTML = sets
      .map((n) => `<button type="button" class="tab" data-set-pick="${esc(n)}" aria-selected="${sel === n}">${esc(n)}</button>`)
      .join("");

    let panel;
    if (!sets.length) {
      panel = '<p class="empty">이 조합으로 나오는 세트가 없어요.</p>';
    } else if (sel) {
      const [b2, b4] = C.setBonus[sel];
      panel = `<div class="set-row"><span>2세트</span><span>${esc(b2)}</span></div>` +
        `<div class="set-row"><span>4세트</span><span>${esc(b4)}</span></div>`;
    } else {
      panel = '<p class="hint">세트를 고르면 2세트·4세트 효과를 볼 수 있어요.</p>';
    }
    $("setPanel").innerHTML = panel;
  }

  function renderCards(s) {
    const hasFilter = !!(s.attr || s.eff || s.setName || s.text.trim());
    const dungeons = S.dungeonCards(s);
    const rewards = S.rewardCards(s);

    $("dungeons").innerHTML = dungeons.length
      ? dungeons.map((c) => cardHtml(c, s)).join("")
      : emptyHtml(hasFilter ? "조건에 맞는 던전이 없어요." : "속성, 효과, 세트 중 하나를 고르면 던전이 나와요.");

    $("rewards").innerHTML = rewards.length
      ? rewards.map((c) => cardHtml(c, s)).join("")
      : emptyHtml(hasFilter ? "조건에 맞는 위기토벌이 없어요." : "속성, 효과, 세트 중 하나를 고르면 위기토벌이 나와요.");
  }

  function emptyHtml(msg) {
    return `<p class="empty">${esc(msg)}</p>`;
  }

  function cardHtml(c, s) {
    const why = s.attr || s.eff ? `<p class="why">${esc(WHY[c.score] ?? WHY[0])}</p>` : "";
    const primary = c.primary.map((r) => rowHtml(r.label, r.names, true, c.badges)).join("");
    const moreCount = c.more.reduce((n, r) => n + r.names.length, 0);
    const more = c.more.length
      ? `<details class="more"><summary>더보기 ${moreCount}개</summary><div class="more-body">${c.more
          .map((r) => rowHtml(r.label, r.names, false, c.badges))
          .join("")}</div></details>`
      : "";
    const sets = c.sets.length
      ? `<div class="set-tags">${c.sets.map((n) => `<span class="tag" data-set-tip="${esc(n)}">${esc(n)}</span>`).join("")}</div>`
      : "";
    return `<article class="card"><h3>${esc(c.title)}</h3>${why}${primary}${more}${sets}</article>`;
  }

  function rowHtml(label, names, hit, badges) {
    const tags = names
      .map((n) => {
        const it = itemByName.get(n);
        const attrTag = it && it.attr
          ? `<span class="tag-attr" style="--c:${ATTR_COLORS[it.attr] || "#8ea2b6"}">${esc(it.attr)}</span>`
          : "";
        return `<span class="tag${hit ? " hit" : ""}" data-item="${esc(n)}">${attrTag}${esc(n)}${esc(badges.get(n) || "")}</span>`;
      })
      .join("");
    return `<div class="row"><div class="row-k">${esc(label)}</div><div class="tags">${tags}</div></div>`;
  }

  // ----- 툴팁 (4단계) -----
  function groupOptions(list) {
    const groups = new Map();
    for (const o of list) {
      if (!groups.has(o.option)) groups.set(o.option, []);
      groups.get(o.option).push(o);
    }
    return [...groups]
      .map(([name, rows]) =>
        `<div class="opt"><div class="opt-n">${esc(name)}</div>` +
        rows.map((r) => `<div class="lv"><span>${esc(r.level)}</span><span>${esc(r.description)}</span></div>`).join("") +
        "</div>")
      .join("");
  }

  function tipHtml(el) {
    if (el.dataset.setTip !== undefined) {
      const name = el.dataset.setTip;
      const [b2, b4] = C.setBonus[name];
      return `<h4>${esc(name)}</h4>` +
        `<div class="lv"><span>2세트</span><span>${esc(b2)}</span></div>` +
        `<div class="lv"><span>4세트</span><span>${esc(b4)}</span></div>`;
    }
    const it = itemByName.get(el.dataset.item);
    if (!it) return "";
    const sub = [it.category, it.set].filter(Boolean).join(" · ");
    const base = it.base_text ? `<div class="base">${esc(it.base_text)}</div>` : "";
    const opts = groupOptions(DATA.item_options[it.name] || []);
    return `<h4>${esc(it.name)}</h4><div class="sub">${esc(sub)}</div>${base}${opts}`;
  }

  function showTip(el) {
    const tip = $("tip");
    tip.innerHTML = tipHtml(el);
    if (!tip.innerHTML) return;
    tip.hidden = false;

    const r = el.getBoundingClientRect();
    const w = tip.offsetWidth;
    const h = tip.offsetHeight;
    const minLeft = window.scrollX + 8;
    const maxLeft = window.scrollX + document.documentElement.clientWidth - w - 8;
    const left = Math.max(minLeft, Math.min(r.left + window.scrollX, maxLeft));
    let top = r.bottom + window.scrollY + 8;
    if (r.bottom + 8 + h > window.innerHeight) top = r.top + window.scrollY - h - 8;

    tip.style.left = left + "px";
    tip.style.top = top + "px";
  }

  function hideTip() {
    $("tip").hidden = true;
  }

  init();
})();