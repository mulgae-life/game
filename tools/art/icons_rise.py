"""셋째 승급의 새 기술 넷과 천우신조에 걸린 표시의 아이콘(icons5.png).

실행: python3 tools/art/icons_rise.py [--preview 폴더]
"""
from __future__ import annotations

import math
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

import numpy as np

from icons_new import put, small, taper
from pix import INK, PAL, Cv, atlas, off_palette, preview, rgba, save
from ui import badge, bar, framed, layer, ramp_legend

P = PAL
WHITE = "#ffffff"
LEAF, HEAL, FIRE, BRASS, RED, IV, TEAL = P["leaf"], P["heal"], P["fire"], P["brass"], P["red"], P["ivory"], P["teal"]
Pt = tuple[float, float]


# ---------- 전사: 파죽지세 ----------

def culm(c: Cv, foot: Pt, head: Pt, nodes: Sequence[float], half: float = 2) -> None:
    """대나무 한 토막. 양 끝은 칼이 지나간 기울기로 비스듬하다. nodes는 마디의 자리(px)"""
    def at(t: float, s: float, n: float) -> str | None:
        if abs(s) > half or not 0 <= t <= n:
            return None
        for q in nodes:
            if abs(t - q) < 0.5:
                return LEAF[0]
            if abs(t - q - 1) < 0.5:
                return HEAL[3]
        return LEAF[4] if s < -half * 0.55 else HEAL[2] if s < -half * 0.05 else LEAF[3] if s < half * 0.5 else LEAF[2]

    bar(c, foot, head, at)


def rout() -> Cv:
    c = badge(P["lacquer"])
    # 칼이 지나간 줄. 왼쪽 아래에서 오른쪽 위로 오른다
    cut = lambda x: 15.6 - 0.42 * x  # noqa: E731
    for x, nodes in ((4, (4,)), (11, (2, 8)), (18, (5, 11))):
        b = Cv(24, 24)
        culm(b, (x, 24), (x, cut(x) + 2.4), nodes)
        # 벤 자리에서 아래로 쪼개진 결
        top = round(cut(x) + 2.4)
        b.rect(x - 2, top, 5, 1, P["paper"][3])
        layer(c, b)
        c.rect(x, top, 1, 5, INK).rect(x + 1, top + 1, 1, 3, P["paper"][3]).rect(x - 1, top + 1, 1, 2, P["paper"][3])
    # 위 토막은 뒤로 갈수록 덜 넘어갔다. 한칼에 차례로 베인 것이 보이게 한다
    for foot, head, nodes in (((5.4, 9.8), (9.4, -1), (5,)), ((13.4, 7.2), (15.2, -2), (4,)), ((20, 4.4), (20.4, -3), (3,))):
        b = Cv(24, 24)
        culm(b, foot, head, nodes)
        layer(c, b)
    s = Cv(24, 24)
    taper(s, (1, 15.6), (24.6, 5.2), 1.35, [WHITE, WHITE, FIRE[4]], 0.76)
    layer(c, s)
    # 튀는 대 조각
    for x, y in ((2, 7), (14, 18), (8, 19), (21, 17)):
        c.rect(x, y, 2, 1, HEAL[3]).px(x, y + 1, HEAL[2])
    return framed(c)


# ---------- 도적: 신출귀몰 ----------

SHADE = [
    "44........4.",
    "444......44.",
    "4444444443.4",
    "43333333333.",
    "433333333.3.",
    "3yy333yy33..",
    "3yyk3kyy3.3.",
    "33333333.3..",
    ".333333.3.3.",
    "3.3333.3.2..",
    ".333.3.2..2.",
    "3.3.2.2..2..",
    ".2.2...2....",
    "2...2.......",
]


def phantom() -> Cv:
    c = badge(P["blue"])
    c.rect(1, 1, 22, 22, P["night"][0]).rect(1, 1, 22, 1, P["blue"][1]).rect(1, 1, 1, 22, P["blue"][1])
    # 네 갈래 칼자국. 바람개비처럼 비껴 놓고 한쪽을 굵게 해야 상자 테로 보이지 않는다
    for i in range(4):
        d = math.radians(28 + 90 * i)
        x, y, u, v = 11.5 + 9 * math.cos(d), 11.5 + 9 * math.sin(d), -math.sin(d), math.cos(d)
        s = Cv(24, 24)
        taper(s, (x - 7 * u, y - 7 * v), (x + 8.5 * u, y + 8.5 * v), 1.25, [WHITE, WHITE, P["blue"][4]], 0.72)
        layer(c, s)
    # 오른쪽 아래부터 흩어지는 그림자. 두 눈만 또렷하다
    t = Cv(24, 24)
    put(t, 6, 5, SHADE, {"4": P["blue"][3], "3": P["blue"][2], "2": P["blue"][1], "y": BRASS[3], "k": INK})
    layer(c, t)
    return framed(c)


# ---------- 주술사: 화룡점정 ----------

DRAGON = [
    "....................y.",
    "................y..yy.",
    "................yy.yo.",
    ".................yyyo.",
    ".................yyo..",
    "................yyo...",
    "...........GGGGyyo.R..",
    ".........GGGGGGGyoRR..",
    "..GG....GGkkkkkkgrRRr.",
    ".GkGG.GGGkwwwwwwkqrRrR",
    "GGGGGGGGgkwwwwwwkgqRrR",
    "ggggggggggkwwwwkggqrRr",
    "gwggwggwggGkkkkGgdqrRr",
    ".wkkwkkwkkgggggggdqqRr",
    "..mmmmmmmmkggggggdqrr.",
    "..mmmmmmmmkgggggddqrr.",
    ".wkkwkkwkkggggggdqqr..",
    "GGGGGGGGggggggddqrr...",
    ".gggggggggggddd.qr....",
    "..ddddddddd....q......",
]


def dragoneye() -> Cv:
    c = badge(P["purple"])
    t = Cv(24, 24)
    put(t, 1, 3, DRAGON, {"G": TEAL[3], "g": TEAL[2], "d": TEAL[1], "y": BRASS[3], "o": BRASS[2], "R": RED[3], "r": RED[2], "q": RED[1],
                          "w": WHITE, "k": INK, "m": RED[0]})
    layer(c, t)
    # 붓끝이 눈동자에 닿는다
    b = Cv(24, 24)
    tip = (13.2, 12.6)

    def at(u: float, s: float, n: float) -> str | None:
        k = n - u  # 붓끝에서 잰 거리
        if k > 9:
            return (FIRE[4] if s < 0 else BRASS[2]) if k < 11 and abs(s) < 2 else None if abs(s) > 1.1 or k < 11 else P["fox"][2] if s < 0 else P["lacquer"][3]
        w = 2.2 * min(1, (k + 0.6) / 5)
        if k < -0.6 or abs(s) > w:
            return None
        return INK if k < 3.2 else IV[3] if s < 0.2 else IV[2]

    bar(b, (4.4, -2), tip, at)
    layer(c, b)
    # 점이 찍히는 순간의 빛
    c.rect(13, 12, 2, 3, INK)
    for x, y in ((18, 10), (19, 9), (9, 14), (8, 15), (18, 15), (19, 16)):
        c.px(x, y, FIRE[4])
    return framed(c)


# ---------- 도사: 천우신조 ----------

def favor() -> Cv:
    c = badge(TEAL)
    # 부적 뒤로 뻗는 빛
    for q in ((1.5, 9), (1.5, 19), (22, 9), (22, 19)):
        taper(c, (11.5, 14), q, 1.3, [FIRE[3], BRASS[2]], 0.5)
    t = Cv(24, 24)
    t.rect(6, 8, 12, 14, FIRE[3]).rect(6, 8, 12, 1, FIRE[4]).rect(6, 8, 1, 14, FIRE[4]).rect(17, 9, 1, 13, BRASS[2]).rect(7, 21, 11, 1, BRASS[2])
    layer(c, t)
    # 글자 대신 부적의 도장과 번개 획
    put(c, 8, 11, [
        "rrrrrrrr",
        "r......r",
        "r.rrrr.r",
        "...rr...",
        ".rrrrrr.",
        "....rr..",
        "..rrr...",
        "...rr...",
        "..rr....",
    ], {"r": RED[1]})
    b = Cv(24, 24)
    b.poly([(13, 1), (8, 6), (11, 6), (9, 10), (15, 5), (12, 5), (17, 1)], FIRE[4])
    b.line([(14, 1), (10, 5)], WHITE).line([(12, 6), (10, 8)], WHITE)
    layer(c, b)
    # 내리친 자리에서 튀는 불똥
    c.dots([(6, 6), (5, 5), (14, 8), (16, 7), (5, 8)], WHITE)
    return framed(c)


SKILLS: dict[str, Callable[[], Cv]] = {"sk_rout": rout, "sk_phantom": phantom, "sk_dragoneye": dragoneye, "sk_favor": favor}
TINY = {
    # 기운 부적과 그 위로 떨어지는 번개. 붉은 테를 두른 s_sealed와 갈리게 한다
    "s_favor": ([
        ".......44.",
        "33333.44..",
        "3rrr2.44..",
        "33r32.4444",
        "3rrr2...44",
        "3r332..44.",
        "3rrr2..4..",
        "33r32.44..",
        "3rrr2.4...",
        "22222.....",
    ], ramp_legend(FIRE, **{"w": WHITE, "4": FIRE[4], "3": FIRE[3], "2": BRASS[1], "r": RED[1]})),
}


# ---------- 내보내기 ----------

def check(name: str, c: Cv, size: int) -> None:
    assert (c.w, c.h) == (size, size), f"{name}: 크기 {c.w}x{c.h}"
    assert not (bad := off_palette(c.im)), f"{name}: 공용 색이 아니다 {bad}"
    px = np.array(c.im)
    assert set(np.unique(px[:, :, 3])) <= {0, 255}, f"{name}: 반투명 픽셀"
    edge = np.concatenate([px[0], px[-1], px[:, 0], px[:, -1]])
    assert not ((edge[:, 3] > 0) & (edge != rgba(INK)).any(-1)).any(), f"{name}: 가장자리에서 잘렸다"
    if name.startswith("sk_"):
        assert (edge[:, 3] == 255).all(), f"{name}: 틀이 비었다"


def main() -> None:
    items = {n: draw() for n, draw in SKILLS.items()}
    tiny = {n: small(rows, lg) for n, (rows, lg) in TINY.items()}
    for n, c in items.items():
        check(n, c, 24)
    for n, c in tiny.items():
        check(n, c, 12)
    im, pos = atlas({**items, **tiny}, 124)
    if "--preview" in sys.argv:
        out = Path(sys.argv[sys.argv.index("--preview") + 1])
        for bg in ("#4c5c2c", "#2c2420", "#d8c090"):
            preview(im, out / f"icons5_{bg[1:]}.png", 8, bg)
    save(im, "icons5.png", pos)


if __name__ == "__main__":
    main()
