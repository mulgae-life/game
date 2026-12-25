"""서당 연습장의 허수아비.

실행: python3 tools/art/mob_straw.py
결과: public/assets/mob_straw.png (48x48 다섯 칸: 서기, 흔들리기, 기울기, 크게 기울기, 맞음)
그린 뒤에는 pack.py를 돌린다.
"""
from __future__ import annotations

import math
from typing import Sequence

from mobs import WHITE, Art, Pt
from mobs_new_a import FH, FW, ROPE, check, paint, rope
from pix import INK, PAL, save, sheet

P = PAL
DIRT, PAPER, IV, BRASS, BLUE, RED = P["dirt"], P["paper"], P["ivory"], P["brass"], P["blue"], P["red"]
POLE = [DIRT[1], DIRT[2], DIRT[3]]
SACK = [PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
STRAW = [DIRT[2], BRASS[1], BRASS[2], BRASS[3]]
CLOTH = [IV[0], IV[1], IV[2], IV[3]]

HURT = [
    ".k........k.",
    "..kk....kk..",
    ".k...oo...k.",
    "r...kkkk...r",
    "...k....k...",
]
CALM = [
    "..k......k..",
    "..k......k..",
    "r....oo....r",
    "...k....k...",
    "....kkkk....",
]
MARK = {"k": INK, "r": RED[3], "o": DIRT[1], "w": WHITE}


def wisps(a: Art, x: float, y: float, ang: float, n: int = 5, long: float = 6) -> None:
    """소매 끝과 옷자락에서 삐져나온 짚"""
    for i in range(n):
        t = math.radians(ang + (i - (n - 1) / 2) * 24)
        r = long - (i % 2) * 1.6
        a.line([(x, y), (x + math.cos(t) * r, y + math.sin(t) * r)], STRAW[1 + (i * 2 + 1) % 3])


def arm(a: Art, side: int) -> None:
    """막대에 꿴 소매. side가 -1이면 왼쪽"""
    tip = 24 + side * 13
    a.limb([(24 + side * 12, 22.6), (24 + side * 17, 22.4)], [1.3, 1.2], POLE, sep=INK)
    wisps(a, tip, 23, 0 if side > 0 else 180)
    m = a.limb([(24 + side * 4, 23), (24 + side * 9, 23.4), (tip, 24)], [3.6, 3.9, 4.3], CLOTH, sep=IV[0], bias=0.1 if side < 0 else -0.05)
    a.line([(24 + side * 7, 27), (24 + side * 12, 21)], CLOTH[1], m)


def hat(a: Art) -> None:
    """갈대로 엮은 삿갓"""
    a.ell(24, 10.6, 13, 2.6, [STRAW[0], STRAW[1], STRAW[2]], sep=INK, bias=-0.1)
    cone = a.poly_mask([(24, 1), (12, 10.2), (17, 11.6), (31, 11.6), (36, 10.2)])
    m = a.ell(23, 9, 14, 10, STRAW, clip=cone, bias=0.05)
    for x in (15, 19.6, 28.4, 33):
        a.line([(24, 1.6), (x, 11.6)], STRAW[1], m)
    a.line([(18, 6.8), (24, 7.8), (30, 6.8)], STRAW[0], m)


def body(a: Art, mood: Sequence[str]) -> None:
    arm(a, 1)
    m = a.limb([(24, 21.4), (24, 26), (24, 31)], [5.4, 6, 7], CLOTH, sep=INK, bias=0.08, clip=a.yy < a.at(24, 33)[1])
    # 해진 옷자락과 기운 자리
    for x, d in ((18, 3), (21, 5), (24, 3.4), (27, 5), (30, 2.6)):
        a.line([(x, 32.4), (x - 0.6, 32.4 + d)], STRAW[1 + int(d) % 3])
    a.line([(24, 20), (21.4, 26), (21, 32)], CLOTH[1], m)
    a.line([(27, 20), (24.4, 24), (22, 27)], BLUE[2], m)
    a.poly([(25, 29), (28, 29), (28, 31.4), (25, 31.4)], BLUE[3])
    rope(a, (18.4, 27), (29.6, 27))
    arm(a, -1)
    a.ell(24, 15, 7.4, 6.6, SACK, sep=INK, bias=0.1)
    a.line([(20, 21.6), (28, 21.6)], ROPE[0])
    a.line([(20, 22.6), (28, 22.6)], ROPE[2])
    a.stamp(18, 15, [(i, j) for j, row in enumerate(mood) for i, c in enumerate(row) if c == "k"], MARK["k"])
    a.stamp(18, 15, [(i, j) for j, row in enumerate(mood) for i, c in enumerate(row) if c == "r"], MARK["r"])
    a.stamp(18, 15, [(i, j) for j, row in enumerate(mood) for i, c in enumerate(row) if c == "o"], MARK["o"])
    hat(a)


def ground(a: Art) -> None:
    """땅에 박은 막대와 흙무더기"""
    a.limb([(24, 31), (24, 42)], [1.7, 1.7], POLE, sep=INK)
    a.ell(24, 42.6, 6.4, 2, [DIRT[1], DIRT[2], DIRT[3]], sep=INK, clip=a.yy <= 43)


LEAN = (0, 2.4, 6, -9, 10)


def straw(f: int) -> Art:
    a = Art(48, 48)
    ground(a)
    a.pose(LEAN[f], (24, 42), (0, 2))
    body(a, HURT if f == 4 else CALM)
    a.pose()
    a.outline()
    if f == 4:
        bits: list[tuple[Pt, Pt]] = [((8, 9), (11, 7)), ((5, 15), (6, 12)), ((41, 6), (44, 8)), ((14, 4), (15, 2)), ((7, 33), (4, 35))]
        for i, (p, q) in enumerate(bits):
            a.line([p, q], STRAW[1 + i % 3])
    return a


def main() -> None:
    im = sheet([[straw(f).cv for f in range(5)]], FW, FH)
    check("straw", im)
    save(im, "mob_straw.png")


if __name__ == "__main__":
    main()
