"""검색·계산에 쓰는 데이터 모델. app.db를 한 번 읽어 메모리에 둡니다 (읽기 전용)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping


@dataclass(frozen=True)
class Item:
    id: int
    name: str
    category: str                      # 귀걸이 · 반지 · 상의 · 하의 · 무기
    set_name: str | None               # 무기는 None
    attr: str | None                   # 상의·하의는 None
    weapon_base: str | None            # 무기만: 공격 · 에너지 · 초월
    main: tuple[str, ...]              # 주요 효과 코드
    growth: tuple[tuple[str, int], ...]  # (효과 코드, 열리는 성급)
    base_text: str | None = None         # 기본 속성 문구 (예: 공격력 15%, 불 속성 피해 18%)

    @property
    def is_weapon(self) -> bool:
        return self.category == "무기"

    @property
    def is_upper_lower(self) -> bool:
        return self.category in ("상의", "하의")


@dataclass(frozen=True)
class PieceSpec:
    """던전 드롭 또는 위기토벌 장비 조각 한 줄: 세트·부위·속성 조건."""
    set_name: str
    category: str                      # 귀걸이 · 반지 · 상의 · 하의
    attrs: tuple[str, ...] | None      # None이면 속성 제한 없음


@dataclass(frozen=True)
class Reward:
    """위기토벌 한 곳의 보상 조건."""
    name: str
    pieces: tuple[PieceSpec, ...]
    stats: tuple[tuple[str, str], ...]  # (무기 속성, 무기 기본효과)


@dataclass(frozen=True)
class Catalog:
    items: tuple[Item, ...]
    effect_labels: Mapping[str, str]
    filter_codes: tuple[str, ...]      # 검색·강조에 쓰는 효과 (표시 순서)
    set_names: tuple[str, ...]
    set_effects: Mapping[str, frozenset[str]]
    dungeon_order: tuple[str, ...]
    drops: Mapping[str, tuple[PieceSpec, ...]]
    weapon_dungeons: dict[tuple[str, str], tuple[str, ...]]  # (속성, 기본 효과) -> 던전들
    rewards: tuple[Reward, ...]
    item_options: dict[str, tuple[tuple[str, str, str], ...]] = field(default_factory=dict)
    set_bonus: Mapping[str, tuple[str, str]] = field(default_factory=dict)  # 세트 이름 -> (2세트, 4세트)
