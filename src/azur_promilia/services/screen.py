"""화면 목록과 강조 규칙.

기존 HTML의 renderDungeons, renderRewards, fillCard, hitAccOf, hitWpnOf 동작을 옮겼습니다.
검색 문자열(text)은 입력창 원문이고, 필터에는 앞뒤 공백을 뺀 값을 씁니다.
카드 제목 강조(title_hit)에는 원문을 씁니다. 기존 HTML과 같은 규칙입니다.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from azur_promilia.models.catalog import Item, PieceSpec, Reward
from azur_promilia.services.rules import Rules

SUFFIX = {"귀걸이": "머리", "반지": "팔", "상의": "상의", "하의": "하의"}


@dataclass(frozen=True)
class Screen:
    attr: str | None = None
    eff: str | None = None          # 적용 후 효과 (effective_effect 결과)
    set_name: str | None = None
    set_only: bool = False          # 세트 효과만 강조
    text: str = ""                  # 검색창 원문


@dataclass(frozen=True)
class Card:
    title: str
    primary: tuple[tuple[str, tuple[str, ...]], ...]   # 조건에 맞는 장비 (먼저 보임)
    more: tuple[tuple[str, tuple[str, ...]], ...]      # 나머지 (더보기)
    sets: tuple[str, ...] = ()                         # 위기토벌 세트 태그
    badges: tuple[tuple[str, str], ...] = ()           # (장비 이름, 배지 문구)
    score: int = 0                                     # 추천 점수 (추천 이유 문구용)


Spec = tuple[str, list[Item], Callable[[Item], bool]]


def _fill(specs: list[Spec], q: str, title_hit: bool) -> tuple | None:
    primary: list[tuple[str, tuple[str, ...]]] = []
    more: list[tuple[str, tuple[str, ...]]] = []
    for label, items, hit in specs:
        visible = [it for it in items if not q or title_hit or q in it.name]
        if not visible:
            continue
        hits = tuple(it.name for it in visible if hit(it))
        rest = tuple(it.name for it in visible if not hit(it))
        if hits:
            primary.append((label, hits))
        if rest:
            more.append((label, rest))
    if not primary and not more:
        return None
    return tuple(primary), tuple(more)


class ScreenRules:
    def __init__(self, rules: Rules) -> None:
        self.r = rules
        self.c = rules.c
        self._acc = rules._acc
        self._wpn = rules._wpn
        self._reward_by_name = {r.name: r for r in self.c.rewards}

    # ----- 강조 판정 (hitAccOf / hitWpnOf) -----
    def hit_acc(self, it: Item, s: Screen) -> bool:
        if s.set_name and it.set_name != s.set_name:
            return False
        if not s.set_name and not (s.attr or s.eff):
            return False
        if not s.attr and not s.eff:
            return True
        if not self.r.acc_cand(it, s.attr, s.eff):
            return False
        return (not s.set_only) or (bool(s.eff) and self.r.set_has(it.set_name, s.eff))

    @staticmethod
    def _hit_wpn(cond: bool, s: Screen) -> bool:
        if s.set_only:
            return False
        return bool(s.attr) and cond

    # ----- 항목 조회 -----
    def _piece_items(self, p: PieceSpec, use_attrs: bool) -> list[Item]:
        return [
            it for it in self._acc
            if it.set_name == p.set_name and it.category == p.category
            and (not use_attrs or p.attrs is None or it.attr in p.attrs)
        ]

    @staticmethod
    def _drop_text(p: PieceSpec) -> str:
        return f"{p.set_name} {SUFFIX[p.category]}"

    @staticmethod
    def _piece_text(p: PieceSpec) -> str:
        suffix = "머리" if p.category == "귀걸이" else "팔"
        bracket = f" [{', '.join(p.attrs)}]" if p.attrs else ""
        return f"{p.set_name} {suffix} 장식{bracket}"

    def badge(self, it: Item, eff: str | None) -> str:
        """장비 옆 표시 문구 (기존 accBadge / wpnBadge)."""
        if not eff:
            return ""
        p = self.r.prio(it, eff)
        if p == 3:
            return " · 세트"
        if p == 2:
            return " · 기본"
        if p == 1:
            stars = [star for code, star in it.growth if code == eff]
            return f" · {min(stars)}성~" if stars else ""
        return ""

    # ----- 던전 -----
    def dungeon_base(self, s: Screen) -> list[str]:
        q = s.text.strip()
        if s.attr or s.eff or s.set_name:
            base = self.r.dungeon_list(s.attr, s.eff, s.set_name)
        else:
            base = list(self.c.dungeon_order) if s.text else []
        if q:
            base = [
                d for d in base
                if q in d or any(
                    q in self._drop_text(p) or any(q in it.name for it in self._piece_items(p, False))
                    for p in self.c.drops.get(d, ())
                )
            ]
        return base

    def dungeon_cards(self, s: Screen) -> list[Card]:
        q = s.text.strip()
        cards: list[Card] = []
        for d in self.dungeon_base(s):
            title_hit = bool(s.text) and s.text in d
            specs: list[Spec] = []
            badges: dict[str, str] = {}
            for (ka, ke), ds in self.c.weapon_dungeons:
                if d not in ds or not s.attr or ka != s.attr:
                    continue
                items = [it for it in self._wpn if it.attr == ka and self.r._has(it, ke)]
                for it in items:
                    badges.setdefault(it.name, self.badge(it, s.eff or ke))
                specs.append((
                    f"무기 · {ka}", items,
                    lambda it, ka=ka, ke=ke: self._hit_wpn(
                        (not s.attr or it.attr == s.attr) and (not s.eff or self.r._has(it, s.eff)), s),
                ))
            for p in self.c.drops.get(d, ()):
                items = self._piece_items(p, True)
                for it in items:
                    badges.setdefault(it.name, self.badge(it, s.eff))
                specs.append((f"{p.category} · {p.set_name}", items, lambda it: self.hit_acc(it, s)))
            fill = _fill(specs, q, title_hit)
            if fill is None:
                continue
            score = self.r.dungeon_score(d, s.attr, s.eff) if (s.attr or s.eff) else 0
            cards.append(Card(d, fill[0], fill[1], badges=tuple(badges.items()), score=score))
        return cards

    # ----- 위기토벌 -----
    def _reward_matches(self, r: Reward, q: str) -> bool:
        if q in r.name:
            return True
        for p in r.pieces:
            if q in self._piece_text(p) or any(q in it.name for it in self._piece_items(p, False)):
                return True
        for sa, _ in r.stats:
            if any(it.attr == sa and q in it.name for it in self._wpn):
                return True
        return False

    def reward_base(self, s: Screen) -> list[Reward]:
        q = s.text.strip()
        if s.attr or s.eff:
            order = self.r.rank_rewards(s.attr, s.eff)
        else:
            order = [r.name for r in self.c.rewards]
        rewards = [self._reward_by_name[n] for n in order]
        if s.set_name:
            rewards = [r for r in rewards if self.r.reward_has_set(r, s.set_name, s.attr, s.eff)]
        if not s.attr and not s.eff and not s.set_name and not q:
            rewards = []
        if q:
            rewards = [r for r in rewards if self._reward_matches(r, q)]
        return rewards

    def reward_cards(self, s: Screen) -> list[Card]:
        q = s.text.strip()
        rewards = self.reward_base(s)

        cards: list[Card] = []
        for r in rewards:
            title_hit = bool(s.text) and s.text in r.name
            specs: list[Spec] = []
            badges: dict[str, str] = {}
            for p in r.pieces:
                items = self._piece_items(p, True)
                for it in items:
                    badges.setdefault(it.name, self.badge(it, s.eff))
                specs.append((f"{p.category} · {p.set_name}", items, lambda it: self.hit_acc(it, s)))
            for sa, se in r.stats:
                if not s.attr or sa != s.attr:
                    continue
                items = self.r.stat_cands(sa, se)
                for it in items:
                    badges.setdefault(it.name, self.badge(it, s.eff))
                specs.append((
                    f"무기 · {sa}", items,
                    lambda it, sa=sa: self._hit_wpn(
                        (not s.attr or it.attr == s.attr) and self.r.wpn_cand(it, sa, s.eff), s),
                ))
            fill = _fill(specs, q, title_hit)
            if fill is None:
                continue
            sets = tuple(dict.fromkeys(p.set_name for p in r.pieces))
            score = self.r.reward_score(r, s.attr, s.eff) if (s.attr or s.eff) else 0
            cards.append(Card(r.name, fill[0], fill[1], sets, tuple(badges.items()), score))
        return cards
