"""던전·위기토벌 계산 규칙.

기존 HTML(legacy/아주르_프로밀리아_던전_찾기.html)의 계산을 기준으로 하되,
무기 표시 규칙은 사용자 요청에 맞춰 바꿨습니다 (docs/CHANGES_FROM_HTML.md 참고):
- 속성을 고르지 않으면 무기는 나오지 않습니다.
- 속성이 있을 때만 무기가 던전·위기토벌 계산에 들어갑니다.
- 세트는 무기에 적용되지 않으므로, 세트로 목록을 거를 때 속성 무기가 있는 항목은 남깁니다.
"""
from __future__ import annotations

from azur_promilia.models.catalog import Catalog, Item, PieceSpec, Reward


class Rules:
    def __init__(self, catalog: Catalog) -> None:
        self.c = catalog
        self._filter = frozenset(catalog.filter_codes)
        self._acc = [it for it in catalog.items if not it.is_weapon]
        self._wpn = [it for it in catalog.items if it.is_weapon]
        self._reward_by_name = {r.name: r for r in catalog.rewards}

    # ----- 기본 판정 -----
    def set_has(self, set_name: str | None, e: str | None) -> bool:
        return bool(e) and e in self.c.set_effects.get(set_name or "", frozenset())

    @staticmethod
    def _has(it: Item, e: str | None) -> bool:
        return bool(e) and (e in it.main or any(code == e for code, _ in it.growth))

    def acc_cand(self, it: Item, a: str | None, e: str | None) -> bool:
        if it.is_upper_lower:  # 상의·하의는 세트 효과 기준으로 목록에 나옴 (속성과 무관)
            return bool(e) and self.set_has(it.set_name, e)
        return (not a or it.attr == a) and (not e or self._has(it, e) or self.set_has(it.set_name, e))

    def wpn_cand(self, it: Item, a: str | None, e: str | None) -> bool:
        """무기 후보 판정. 속성 최우선이라 효과(e)는 보지 않습니다."""
        return not a or it.attr == a

    def piece_cands(self, spec: PieceSpec, a: str | None, e: str | None) -> list[Item]:
        return [
            it for it in self._acc
            if it.set_name == spec.set_name and it.category == spec.category
            and (spec.attrs is None or it.attr in spec.attrs)
            and self.acc_cand(it, a, e)
        ]

    def stat_cands(self, attr: str, base: str) -> list[Item]:
        return [it for it in self._wpn if it.attr == attr and it.weapon_base == base]

    # ----- 우선순위: 세트 효과(3) > 기본 옵션(2) > 성장 옵션(1) -----
    def prio(self, it: Item, e: str | None) -> int:
        if not e:
            return 0
        if not it.is_weapon:
            if it.is_upper_lower:
                return 3 if self.set_has(it.set_name, e) else 0
            if self.set_has(it.set_name, e):
                return 3
        elif e == "armor":  # 무기에는 아머 파괴 옵션이 없음
            return 0
        if e in it.main:
            return 2
        return 1 if any(code == e for code, _ in it.growth) else 0
    # ----- 무기 후보: 속성 필수, 효과는 후보를 좁히는 조건 -----
    def weapon_cands(self, a: str | None, e: str | None) -> list[Item]:
        if not a:
            return []
        return [it for it in self._wpn if it.attr == a]

    # ----- 무기 던전 (속성 최우선: 효과는 무기 목록에 쓰지 않음) -----
    def attr_weapon_dungeon_names(self, a: str | None) -> list[str]:
        out: list[str] = []
        if not a:
            return out
        for it in self.weapon_cands(a, None):
            for d in self.c.weapon_dungeons.get((it.attr, it.weapon_base), ()):
                if d not in out:
                    out.append(d)
        return out

    # ----- 던전 -----
    def dungeon_score(self, d: str, a: str | None, e: str | None) -> int:
        best = 0
        for spec in self.c.drops.get(d, ()):
            for it in self.piece_cands(spec, a, e):
                best = max(best, self.prio(it, e))
        if a:
            for it in self.weapon_cands(a, None):
                if d in self.c.weapon_dungeons.get((it.attr, it.weapon_base), ()):
                    best = max(best, self.prio(it, e))
        return best

    def dungeons_for(self, a: str | None, e: str | None) -> list[str]:
        if not a and not e:
            return []
        if e and e not in self._filter:
            return []
        out: list[str] = []

        def add(d: str) -> None:
            if d not in out:
                out.append(d)

        for d in self.attr_weapon_dungeon_names(a):
            add(d)
        for d in self.c.dungeon_order:
            if any(self.piece_cands(spec, a, e) for spec in self.c.drops.get(d, ())):
                add(d)
        return out

    def rank_dungeons(self, a: str | None, e: str | None) -> list[str]:
        scored = [(d, i, self.dungeon_score(d, a, e)) for i, d in enumerate(self.dungeons_for(a, e))]
        scored.sort(key=lambda x: (-x[2], x[1]))
        return [d for d, _, _ in scored]

    # ----- 위기토벌 -----
    def reward_stat_hit(self, r: Reward, a: str | None, e: str | None) -> bool:
        if not a:
            return False
        for sa, se in r.stats:
            if sa != a:
                continue
            if any(self.wpn_cand(it, sa, e) for it in self.stat_cands(sa, se)):
                return True
        return False

    def reward_ok(self, r: Reward, a: str | None, e: str | None) -> bool:
        if not a and not e:
            return False
        if e and e not in self._filter:
            return False
        if any(self.piece_cands(spec, a, e) for spec in r.pieces):
            return True
        return self.reward_stat_hit(r, a, e)

    def reward_score(self, r: Reward, a: str | None, e: str | None) -> int:
        best = 0
        for spec in r.pieces:
            for it in self.piece_cands(spec, a, e):
                best = max(best, self.prio(it, e))
        if a:
            for sa, se in r.stats:
                if sa != a:
                    continue
                for it in self.stat_cands(sa, se):
                    if self.wpn_cand(it, sa, e):
                        best = max(best, self.prio(it, e))
        return best

    def rank_rewards(self, a: str | None, e: str | None) -> list[str]:
        scored = []
        for i, r in enumerate(self.c.rewards):
            if self.reward_ok(r, a, e):
                scored.append((r.name, i, self.reward_score(r, a, e)))
        scored.sort(key=lambda x: (-x[2], x[1]))
        return [n for n, _, _ in scored]

    # ----- 세트로 거르기 -----
    def drop_has_set(self, d: str, set_name: str) -> bool:
        return any(s.set_name == set_name for s in self.c.drops.get(d, ()))

    def reward_has_set(self, r: Reward, set_name: str, a: str | None, e: str | None) -> bool:
        return any(p.set_name == set_name for p in r.pieces) or self.reward_stat_hit(r, a, e)

    # ----- 화면에 보일 목록 (세트 필터 포함) -----
    def dungeon_list(self, a: str | None, e: str | None, set_name: str | None = None) -> list[str]:
        if not a and not e and not set_name:
            return []
        base = self.rank_dungeons(a, e) if (a or e) else list(self.c.dungeon_order)
        if set_name:
            weapon_side = set(self.attr_weapon_dungeon_names(a))
            base = [d for d in base if self.drop_has_set(d, set_name) or d in weapon_side]
        return base

    def reward_list(self, a: str | None, e: str | None, set_name: str | None = None) -> list[str]:
        if not a and not e and not set_name:
            return []
        order = self.rank_rewards(a, e) if (a or e) else [r.name for r in self.c.rewards]
        rewards = [self._reward_by_name[n] for n in order]
        if set_name:
            rewards = [r for r in rewards if self.reward_has_set(r, set_name, a, e)]
        return [r.name for r in rewards]
    def _chip_cands(self, spec: PieceSpec, a: str | None, e: str | None) -> list[Item]:
        """칩 판정용 후보. 속성이 정해지면 상의·하의의 세트 효과로는 칩을 켜지 않습니다."""
        return [it for it in self.piece_cands(spec, a, e)
                if not (a and it.is_upper_lower)]
    # ----- 조합 판정 -----
    def available(self, a: str | None, e: str | None) -> bool:
        """속성+효과 조합이 나오는지 판정합니다. 속성 무기가 있으면 효과와 무관하게 나옵니다(속성 최우선).
        속성이 정해지면 상의·하의는 칩 판정에 넣지 않습니다."""
        if a and any(self._has(it, e) for it in self.weapon_cands(a, None)):
            return True
        for d in self.c.dungeon_order:
            if any(self._chip_cands(spec, a, e) for spec in self.c.drops.get(d, ())):
                return True
        return any(any(self._chip_cands(spec, a, e) for spec in r.pieces) for r in self.c.rewards)

    def effective_effect(self, a: str | None, e: str | None) -> str | None:
        """속성과 효과 조합이 나오지 않으면 효과 선택을 해제합니다 (기존 render 동작)."""
        if a and e and not self.available(a, e):
            return None
        return e

    def sets_for(self, a, e):
        """선택한 속성·효과로 목록에 나오는 세트. 속성이 정해지면 상의·하의는 칩 판정에서 제외합니다."""
        if not a and not e:
            return list(self.c.set_names)
        out = []
        for s in self.c.set_names:
            for it in self._acc:
                if it.set_name != s or (a and it.is_upper_lower):
                    continue
                if self.acc_cand(it, a, e):
                    out.append(s)
                    break
        return out
