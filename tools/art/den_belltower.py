"""박쥐 종루의 몹 넷(과일박쥐, 종지기 쥐, 목어, 풍경붕어)과 왕 박쥐 대감, 노리개.

실행: python3 tools/art/den_belltower.py [--preview 폴더]
결과: public/assets/mobs_belltower.png/json(48x48, 다섯 칸씩 다섯 줄. 둘째 줄은 바닥에 떨어진 과일박쥐),
      boss_batlord.png/json(144x128. 첫 줄은 새 탈을 쓰고 뜬 모습, 둘째 줄은 짐승 탈을 쓰고 앉은 모습)
모두 왼쪽을 본다. 발바닥 외곽선은 몹 y=45, 왕 y=125. 과일박쥐 첫 줄은 거꾸로 매달렸고 목어와 풍경붕어는 떠 있다.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

from boss_kit import Big, finish, plug, polar
from mob_kit import WHITE, Pt, Ramp, face, paint
from pix import INK, PAL, Cv, off_palette, rgba, save, sheet

P = PAL
DIRT, PAPER, IV, BRASS, ROCK = P["dirt"], P["paper"], P["ivory"], P["brass"], P["rock"]
RED, ROSE, STEEL, TEAL = P["red"], P["rose"], P["steel"], P["teal"]
FOX, LACQ, BLUE, HAIR, FIRE = P["fox"], P["lacquer"], P["blue"], P["hair"], P["fire"]
LEAF, PURPLE = P["leaf"], P["purple"]

FW = FH = 48
FOOT = 45  # 발바닥 외곽선이 놓이는 줄


# ================================================================ 함께 쓰는 붓
def mix(p: Pt, q: Pt, k: float) -> Pt:
    return (p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k)


def over(a: Big, draw: Callable[[Big], object]) -> None:
    """다 그린 그림 위에 따로 외곽선을 두른 조각을 얹는다"""
    c = Big(a.w, a.h)
    draw(c)
    a.cv.paste(c.outline().cv, 0, 0)


def streak(a: Big, lines: Sequence[Sequence[Pt]], c: str = WHITE) -> None:
    for ln in lines:
        a.line(ln, c)


def spark(a: Big, x: int, y: int, c: str = BRASS[3]) -> None:
    a.cv.dots([(x, y - 1), (x - 1, y), (x, y), (x + 1, y), (x, y + 1)], c)


def drop(a: Big, x: int, y: int) -> None:
    """땀방울"""
    a.cv.grid(x, y, [".k..", "kbk.", "kwbk", "kbbk", ".kk."], {"k": INK, "b": BLUE[4], "w": WHITE})


# ================================================================ 과일박쥐
FUR = [FOX[0], FOX[1], FOX[2], FOX[3]]
FUR_FAR = [LACQ[0], FOX[0], FOX[1]]
SKIN = [LACQ[0], LACQ[1], LACQ[2], LACQ[3]]
SKIN_FAR = [LACQ[0], LACQ[0], LACQ[1]]
CREAM = [PAPER[2], PAPER[3], IV[3]]
SCARF = [TEAL[0], TEAL[1], TEAL[2], TEAL[3]]
PERSIM = [RED[1], RED[2], FIRE[1], FIRE[2], FIRE[3]]
CLAW = [HAIR[1], HAIR[2], HAIR[3]]
FEET = [ROSE[0], ROSE[1], ROSE[2]]  # 나무 막대를 쥐어도 묻히지 않는 빛

# 배가 고파 눈꺼풀이 처졌다
BAT = [
    ".kkkk...kkkk.",
    "kddddk.kddddk",
    "kkkkkk.kkkkkk",
    "kwkkwk.kwkkwk",
    "kwkkwk.kwkkwk",
    ".kwwk...kwwk.",
    "..kk.....kk..",
]
BAT_BLINK = [
    ".............",
    "..dd.....dd..",
    ".dddd...dddd.",
    "kddddk.kddddk",
    "kkddkk.kkddkk",
    ".kkkk...kkkk.",
    ".............",
]
BAT_MAD = [
    "kkk.......kkk",
    "kkkkk...kkkkk",
    "kwwkkk.kkkwwk",
    "kwkkwk.kwkkwk",
    "kwkkwk.kwkkwk",
    ".kwwk...kwwk.",
    "..kk.....kk..",
]
BAT_OUCH = [
    ".ddd.....ddd.",
    "kkddd...dddkk",
    "dkkkd...dkkkd",
    "dddkk...kkddd",
    "dkkkd...dkkkd",
    "kkddd...dddkk",
    ".ddd.....ddd.",
]
BAT_SPIN = [
    "..kkkk....kkkk..",
    ".kwwwwk..kwwwwk.",
    "kwwkkwwkkwwkkwwk",
    "kwkwwkwkkwkwwkwk",
    "kwkwkkwkkwkwkkwk",
    "kwwkwwwkkwwkwwwk",
    ".kwwkkk..kwwkkk.",
    "..kkkk....kkkk..",
]
BAT_SPIN2 = [
    "..kkkk....kkkk..",
    ".kkkwwk..kkkwwk.",
    "kwwwkwwkkwwwkwwk",
    "kwkkwkwkkwkkwkwk",
    "kwkwwkwkkwkwwkwk",
    "kwwkkwwkkwwkkwwk",
    ".kwwwwk..kwwwwk.",
    "..kkkk....kkkk..",
]
BAT_C = {"k": INK, "w": WHITE, "d": FOX[3]}


def persimmon(a: Big, x: float, y: float, r: float = 5.2) -> None:
    """홍시. 넓적하고, 마른 꼭지가 네 갈래다"""
    a.ell(x, y, r * 1.24, r, PERSIM, sep=INK, full=True, bias=0.16)
    a.px([(x - r * 0.75, y - r * 0.2), (x - r * 0.75, y - r * 0.2 + 1), (x - r * 0.6, y - r * 0.45)], FIRE[4])
    top = y - r * 0.72
    a.ell(x, top, r * 0.72, r * 0.3, [LEAF[1], LEAF[3]], bias=0.3)
    for dx in (-1, 1):
        a.limb([(x, top), (x + dx * r * 0.62, top + r * 0.42)], [0.8, 0.8], [LEAF[2]])
    a.px([(x, top - 1), (x, top - 2)], DIRT[2])


def bat_ear(a: Big, p: Pt, q: Pt, far: bool = False) -> None:
    a.limb([p, mix(p, q, 0.5), q], [3.2, 2.8, 0.8], FUR_FAR if far else FUR, sep=INK, full=True)
    a.limb([mix(p, q, 0.2), mix(p, q, 0.7)], [1.4, 0.8], [ROSE[0]] if far else [ROSE[0], ROSE[1]])


def bat_head(a: Big, x: float, y: float, eyes: Sequence[str], v: int = 1, mouth: str = "shut", perk: float = 0, puff: float = 0) -> None:
    """여우처럼 뾰족한 얼굴. v가 -1이면 거꾸로 매달린 얼굴이다. perk는 귀가 벌어지는 정도"""
    bat_ear(a, (x - 2, y - v * 5), (x - 5 - perk, y - v * 12.4), True)
    bat_ear(a, (x + 4.4, y - v * 4.4), (x + 8.6 + perk, y - v * 12))
    m = a.ell(x, y, 8.6, 7.4, FUR, sep=INK, full=True, bias=0.05)
    a.limb([(x + 5, y + v * 3), (x + 2, y + v * 6)], [2.4, 2], CREAM, clip=m, bias=0.1)
    if mouth in ("open", "bite"):
        # 아래턱까지 이어져야 이빨이 떠 보이지 않는다
        g = 8.6 if mouth == "bite" else 4
        a.limb([(x - 1, y + v * (3 + g * 0.6)), (x - 8, y + v * (2.6 + g))], [3.4, 1.7], CREAM, sep=INK, full=True)
        a.poly([(x - 1, y + v * 3), (x - 11, y + v * 3), (x - 9, y + v * (1.4 + g)), (x - 2, y + v * (2 + g * 0.8))], RED[0])
        a.limb([(x - 3, y + v * (1.6 + g * 0.86)), (x - 7, y + v * (1.4 + g))], [1.3, 0.9], [ROSE[1], ROSE[2]])
    s = a.limb([(x - 3, y + v * 1.6), (x - 9, y + v * 2.4), (x - 13, y + v * 2)], [4.4, 3 + puff * 0.6, 1.8], FUR, sep=FOX[0], full=mouth != "shut", bias=0.1)
    a.limb([(x - 2, y + v * 4), (x - 9, y + v * 4), (x - 13, y + v * 3)], [2.4, 1.8 + puff, 1], CREAM, clip=s | m, bias=0.15)
    a.ell(x - 14, y + v * 1.4, 1.7, 1.5, [INK, HAIR[0], HAIR[2]], sep=INK, full=True)
    if mouth == "shut":
        a.line([(x - 12, y + v * 4), (x - 8, y + v * 5), (x - 4, y + v * 4.4)], LACQ[1], s | m)
        a.px([(x - 3, y + v * 3.4)], LACQ[1])
    elif mouth == "bite":
        for dx in (-11, -6):
            a.poly([(x + dx - 1, y + v * 5), (x + dx + 1, y + v * 5), (x + dx, y + v * 7.4)], WHITE)
    # 볼에 묻은 홍시
    a.px([(x - 6, y + v * 3), (x - 7, y + v * 2.6), (x - 9, y + v * 3.4)], FIRE[1])
    face(a, x - 1.4, y - v * 1.4, eyes if v > 0 else eyes[::-1], BAT_C)


def scarf(a: Big, x: float, y: float, v: int, sway: float = 0) -> None:
    """목에 두른 옥빛 수건. 끝은 언제나 땅 쪽으로 늘어진다"""
    a.limb([(x - 7, y), (x, y + 1.6 * v), (x + 7, y)], [2, 2.4, 2], SCARF, sep=INK, full=True)
    for d in (0, 3):
        a.limb([(x + 7, y), (x + 9 + d + sway * 0.5, y + 3), (x + 9 + d + sway, y + 7 - d)], [1.4, 1.8, 1.4], SCARF, sep=INK, full=True)


def grip(a: Big, x: float, leg: Pt) -> None:
    """막대를 위에서 움켜쥔 발. 발가락은 자세와 상관없이 y=3~8에 놓인다"""
    keep = a.ang, a.piv, a.off
    lx, ly = a.at(*leg)
    a.pose()
    a.limb([(x, 8), mix((x, 8), (lx, ly), 0.6), (lx, ly)], [1.7, 1.9, 2.8], FUR_FAR, sep=INK, full=True)
    # 발가락이 나란하면 창살로 보인다. 발목에서 부챗살로 벌린다
    for dx in (-3.4, 3.4, 0):
        a.limb([(x + dx * 0.4, 7.6), (x + dx, 5.6), (x + dx * 1.2, 4)], [1.2, 1.2, 1], FEET, sep=INK, full=True)
    a.ell(x, 8, 2.4, 1.6, FEET, bias=-0.1)
    a.ang, a.piv, a.off = keep


def fold_wing(a: Big, s: int, top: Pt, wrist: Pt, far: bool = False) -> None:
    """반쯤 접어 옆구리에 드리운 날개. 거꾸로 매달려 손목이 아래, 손가락 끝이 위로 간다. s는 뻗은 쪽"""
    (x, y), (wx, wy) = top, wrist
    tips = [(wx + s * 2.4, wy - 9), (wx - s * 2, wy - 14), (wx - s * 6, wy - 15)]
    ring = [(x, y), wrist, tips[0], (wx - s * 0.4, wy - 10), tips[1], (wx - s * 4, wy - 11.6), tips[2], (x, y - 8)]
    m = a.puff(a.shape(ring, False), SKIN_FAR if far else SKIN, 5, sep=INK, full=True, bias=0.06)
    for t in tips:
        a.line([wrist, t], FOX[0] if far else LACQ[4], m)
    a.limb([top, wrist], [1.7, 1.5], [FOX[0], FOX[1]] if far else [FOX[1], FOX[2]], sep=LACQ[0], full=True)
    a.limb([wrist, (wx + s * 0.8, wy + 2.4)], [1.1, 0.6], CLAW, sep=INK, full=True)


def bat_hand(a: Big, x: float, y: float) -> None:
    a.ell(x, y, 2, 1.8, CLAW, sep=INK, full=True)


def fan_wing(a: Big, root: Pt, wrist: Pt, tips: Sequence[Pt], tail: Pt, far: bool = False) -> None:
    """편 날개. tips는 손가락 끝, tail은 막이 몸에 붙는 자리"""
    ring = [root, wrist]
    for i, t in enumerate([*tips, tail]):
        if i:
            ring.append(mix(mix(tips[i - 1], t, 0.5), wrist, 0.26))
        ring.append(t)
    m = a.puff(a.shape(ring, False), SKIN_FAR if far else SKIN, 5, sep=INK, full=True, bias=0.06)
    for t in tips:
        a.line([wrist, t], FOX[0] if far else LACQ[4], m)
    a.limb([root, wrist], [2, 1.4], [FOX[0], FOX[1]] if far else [FOX[1], FOX[2]], sep=LACQ[0], full=True)


def bat_trunk(a: Big, x: float, y: float, rx: float = 8.4, ry: float = 8.6) -> None:
    m = a.ell(x, y, rx, ry, FUR, sep=INK, full=True)
    a.ell(x - 2, y, rx * 0.68, ry * 0.8, CREAM, clip=m, bias=0.05)


def fruitbat(f: int) -> Big:
    a = Big(FW, FH)
    v = -1
    if f in (0, 1):
        b = f
        fold_wing(a, 1, (29, 20 + b), (41 + b, 23 + b * 2))
        fold_wing(a, -1, (19, 20 + b), (6 - b, 24 + b * 2), True)
        grip(a, 17, (20, 13))
        grip(a, 31, (29, 13))
        bat_trunk(a, 25, 16 + b * 0.6, 8.4, 7 + b * 0.4)
        bat_head(a, 24 - b, 29 + b, BAT_BLINK if b else BAT, v, "shut", b * 1.6)
        scarf(a, 24.4, 22 + b, v, b * 3)
        # 품에 안은 홍시를 쥔 두 손
        persimmon(a, 16.4 - b, 14.6 + b * 2)
        bat_hand(a, 9.4 - b, 15.6 + b * 2)
        a.limb([(31, 20 + b), (29, 16 + b), (24.4 - b, 15 + b * 2)], [1.9, 1.8, 1.5], FUR, sep=INK, full=True)
        bat_hand(a, 23 - b, 14.4 + b * 2)
    elif f == 2:
        # 몸을 뒤로 흔들며 홍시를 치켜든다
        a.pose(-20, (24, 6))
        fan_wing(a, (19, 21), (11, 25), [(3, 21), (3, 14), (9, 9)], (18, 13), True)
        grip(a, 17, (20, 13))
        grip(a, 31, (28, 13))
        bat_trunk(a, 24, 16.4)
        bat_head(a, 23, 29, BAT_MAD, v, "shut", 1, 1.4)
        scarf(a, 24, 22.4, v)
        a.pose()
        a.limb([(35, 20), (42, 22), (43, 17)], [2.2, 1.9, 1.6], FUR, sep=INK, full=True)
        persimmon(a, 40, 11, 4.8)
        bat_hand(a, 42.6, 16.4)
    elif f == 3:
        # 온몸을 앞으로 흔들어 던진다
        a.pose(24, (24, 6))
        fan_wing(a, (30, 21), (39, 26), [(46, 17), (43, 10), (37, 6)], (30, 12))
        grip(a, 17, (20, 13))
        grip(a, 31, (28, 13))
        bat_trunk(a, 24, 16.4)
        bat_head(a, 27, 28, BAT_MAD, v, "open", 2)
        scarf(a, 24, 22, v, 4)
        a.pose()
        a.limb([(18, 18), (13, 14), (8, 13)], [2.4, 2, 1.7], FUR, sep=INK, full=True)
        for d in (130, 180, 230):
            a.limb([(7, 13), polar((7, 13), d, 3)], [1.3, 0.8], CLAW, sep=INK, full=True)
    else:
        # 제 홍시를 얼굴에 뒤집어쓰고 한 발로 매달렸다
        a.pose(-9, (29, 6))
        fan_wing(a, (30, 20), (39, 18), [(45, 25), (45, 16), (41, 10)], (30, 12))
        fan_wing(a, (18, 21), (9, 26), [(4, 33), (1, 25), (4, 18)], (18, 14), True)
        grip(a, 30, (27, 12))
        a.limb([(20, 12), (15, 9), (11, 11)], [2.4, 1.9, 1.5], FUR_FAR, sep=INK, full=True)
        for d in (130, 180, 230):
            a.limb([(11, 10), polar((11, 10), d, 3.4)], [1.2, 0.9], FEET, sep=INK, full=True)
        bat_trunk(a, 24, 15.6)
        bat_head(a, 24, 28, BAT_OUCH, v, "open", 3)
        scarf(a, 24, 21, v, -2)
        # 이마에서 흘러내리는 홍시
        a.puff(a.shape([(17, 34), (24, 34.6), (31, 33), (32, 37), (29, 37), (28, 41.6), (26, 38), (22, 38), (21, 41), (18, 37)], n=5), PERSIM, 3, sep=INK, full=True, bias=0.1)
        for dx, dy in ((-3, 0), (3, 0), (0, 1.6)):
            a.limb([(24, 35.6), (24 + dx, 35.6 + dy)], [1, 0.7], [LEAF[2], LEAF[3]])
    a.pose()
    plug(a, 3)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(46, 5), (45, 2)], [(42, 3), (41, 1)]])
    elif f == 3:
        over(a, lambda c: persimmon(c, 7, 38, 4.4))
        streak(a, [[(5, 31), (4, 25)], [(2, 31), (1, 27)]])
    elif f == 4:
        over(a, lambda c: [c.ell(x, y, 1.4, 1.2, PERSIM[1:]) for x, y in ((14, 41), (4, 42))])
        spark(a, 43, 30)
        spark(a, 5, 5)
    return a


def ground_wing(a: Big, s: int, x: float, lift: float = 0, far: bool = False) -> None:
    """깔고 앉은 날개. s는 뻗은 쪽"""
    w = (x + s * 14, 30 - lift)
    fan_wing(a, (x + s * 3, 33), w, [(x + s * 20.6, 35 - lift), (x + s * 19, 43.4 - lift * 0.4), (x + s * 11, 43.6)], (x, 43.4), far)
    a.limb([w, (w[0] + s * 0.6, w[1] - 3)], [1.1, 0.6], CLAW, sep=INK, full=True)


def fallen(f: int) -> Big:
    a = Big(FW, FH)
    if f in (0, 1):
        b = f
        ground_wing(a, -1, 23, b * -3, True)
        ground_wing(a, 1, 25, b * -3)
        bat_trunk(a, 24, 35, 9, 9)
        for x, d in ((14, 0), (33, b * 2)):
            s = -1 if x < 24 else 1
            a.limb([(x - s * 5, 41), (x, 42)], [2.8, 2], FUR, sep=INK, full=True)
            for t in (62, 118, 90):
                q = polar((x + s, 42), t - s * 16, 5 - d * 0.4)
                a.limb([(x + s, 42), q], [1.5, 1], FEET, sep=INK, full=True)
        bat_head(a, 24 - b, 20 + b, BAT_SPIN2 if b else BAT_SPIN, 1, "shut", b * 1.6)
        scarf(a, 25, 28 + b * 0.6, 1, b)
    elif f == 2:
        # 날개로 바닥을 짚고 볼에 바람을 잔뜩 넣는다
        fan_wing(a, (19, 32), (8, 28), [(2, 36), (4, 43.4), (12, 43.6)], (20, 41), True)
        fan_wing(a, (32, 32), (42, 26), [(45, 35), (43, 43.4), (36, 43.6)], (30, 41))
        bat_trunk(a, 26, 35, 9.6, 9)
        for x in (18, 33):
            a.limb([(x + (3 if x < 24 else -3), 41), (x, 43)], [2.8, 2], FUR, sep=INK, full=True)
            for dx in (-2.4, 0.4):
                a.limb([(x, 43), (x + dx - 1, 43.4)], [1.2, 0.9], FEET, sep=INK, full=True)
        bat_head(a, 27, 21, BAT_MAD, 1, "shut", -1, 2.4)
        scarf(a, 27, 29.4, 1)
    elif f == 3:
        # 비틀거리며 온몸으로 덤벼 문다
        fan_wing(a, (24, 27), (16, 14), [(13, 3), (22, 4), (29, 9)], (30, 26), True)
        a.limb([(34, 35), (39, 40), (43, 43)], [2.8, 2.2, 1.4], FUR_FAR, sep=INK, full=True)
        a.limb([(30, 36), (31, 41), (28, 43)], [3, 2.2, 1.6], FUR, sep=INK, full=True)
        for x in (43, 28):
            a.limb([(x, 43), (x - 3, 43.4)], [1.3, 0.9], FEET, sep=INK, full=True)
        m = a.limb([(23, 31), (32, 34)], [7.4, 6.6], FUR, sep=INK, full=True)
        a.limb([(20, 34), (30, 38)], [4, 4], CREAM, clip=m)
        fan_wing(a, (30, 28), (38, 17), [(40, 5), (46, 14), (46, 25)], (36, 32))
        # 수건을 먼저 둘러야 부릅뜬 눈과 벌린 입을 가리지 않는다
        scarf(a, 26, 30, 1, 4)
        bat_head(a, 17.4, 25, BAT_MAD, 1, "bite", 1)
    else:
        # 벌렁 넘어져 두 발이 하늘로 갔다
        ground_wing(a, 1, 26, 0)
        ground_wing(a, -1, 22, -5, True)
        bat_trunk(a, 28, 36, 9.4, 8)
        for (x, y), (ex, ey) in (((31, 31), (34, 22)), ((37, 34), (42, 26))):
            a.limb([(x, y), mix((x, y), (ex, ey), 0.5), (ex, ey)], [3.8, 2.4, 1.8], FUR, sep=INK, full=True)
            for dx in (-2.8, 0, 2.8):
                a.limb([(ex + dx * 0.5, ey), (ex + dx, ey - 3.4)], [1.3, 1], FEET, sep=INK, full=True)
        scarf(a, 25, 35, 1)
        bat_head(a, 18.4, 27, BAT_OUCH, 1, "open", 2)
    plug(a, 3)
    a = finish(a, FOOT)
    if f in (0, 1):
        for x, y in (((8, 12), (40, 9), (34, 3)) if f == 0 else ((6, 8), (41, 14), (24, 2))):
            spark(a, x, y)
    elif f == 2:
        streak(a, [[(10, 24), (8, 22)], [(42, 21), (44, 19)], [(8, 18), (6, 18)]])
    elif f == 3:
        streak(a, [[(1, 19), (3, 20)], [(1, 39), (4, 38)]])
    elif f == 4:
        for x, y in ((6, 14), (12, 9), (26, 12)):
            spark(a, x, y)
    return a


# ================================================================ 종지기 쥐
RAT = [ROCK[2], ROCK[3], ROCK[5], IV[2]]
RAT_FAR = [ROCK[1], ROCK[2], ROCK[4]]
VEST = [STEEL[0], STEEL[1], STEEL[2], STEEL[3]]
PINK = [ROSE[0], ROSE[1], ROSE[2]]
TIMBER = [DIRT[0], DIRT[1], DIRT[2], DIRT[3]]
COTTON = [IV[2], WHITE, WHITE]

RATFACE = [
    "..kkk....kkkk..",
    ".kwwwk..kwwwwk.",
    "kwwwwwkkwwwwwwk",
    "kwkkwwkkwkkwwwk",
    "kwkkwwkkwkkwwwk",
    ".kwwwk..kwwwwk.",
    "..kkk....kkkk..",
]
RAT_BLINK = [
    "...............",
    "..ddd.....dddd.",
    ".ddddd...dddddd",
    "kdddddk.kdddddk",
    "dkdddkd.dkdddkd",
    ".dkkkd...dkkkd.",
    "..ddd.....ddd..",
]
RAT_MAD = [
    "kkk........kkk.",
    ".kkkk....kkkkk.",
    "kwwkkk..kkkwwwk",
    "kwkkwk..kwkkwwk",
    "kwkkwk..kwkkwwk",
    ".kkkk....kkkkk.",
]
RAT_OUCH = [
    ".ddd......ddd.",
    "kkddd....dddkk",
    "dkkkd....dkkkd",
    "dddkk....kkddd",
    "dkkkd....dkkkd",
    "kkddd....dddkk",
    ".ddd......ddd.",
]
RAT_C = {"k": INK, "w": WHITE, "d": IV[3]}


def timber(a: Big, p: Pt, q: Pt, r: float = 4.6) -> None:
    """종을 치는 통나무. p가 종에 닿는 앞쪽 끝이다"""
    n = math.hypot(q[0] - p[0], q[1] - p[1])
    ux, uy = (q[0] - p[0]) / n, (q[1] - p[1]) / n
    along_ = (a.xx - a.at(*p)[0]) * ux + (a.yy - a.at(*p)[1]) * uy
    m = a.limb([p, q], [r, r], TIMBER, sep=INK, full=True, clip=(along_ > 0) & (along_ < n), bias=0.08)
    # 나뭇결
    for k, t0, t1 in ((-0.3, 0.3, 0.46), (0.35, 0.5, 0.64), (-0.1, 0.78, 0.92)):
        s, e = mix(p, q, t0), mix(p, q, t1)
        a.line([(s[0] - uy * r * k, s[1] + ux * r * k), (e[0] - uy * r * k, e[1] + ux * r * k)], DIRT[0], m)
    # 쇠테와 매다는 밧줄
    for t in (6, 9):
        paint(a, m & (np.abs(along_ - t) < 0.8), STEEL[2 if t == 6 else 1])
    for t in (0.34, 0.8):
        d = np.abs(along_ - n * t)
        paint(a, m & (d < 2), PAPER[2])
        paint(a, m & (d < 2) & ((a.xx + a.yy) % 3 < 1), PAPER[0])
    # 종에 닿아 닳은 앞면
    deg = math.degrees(math.atan2(uy, ux))
    a.ell(p[0], p[1], r * 0.5, r, [DIRT[3], DIRT[4], DIRT[5]], rot=deg, sep=INK, full=True, bias=0.2)
    a.ell(p[0], p[1], r * 0.24, r * 0.5, [DIRT[2]], rot=deg)


def rat_ear(a: Big, x: float, y: float, far: bool = False, plugged: bool = True) -> None:
    a.ell(x, y, 5, 5, RAT_FAR if far else RAT, sep=INK, full=True)
    a.ell(x - 0.4, y + 0.4, 3.4, 3.4, PINK[:2] if far else PINK, bias=0.1)
    if plugged:
        # 귓속에서 바깥으로 비어져 나온 솜
        s = -1 if far else 1
        for dx, dy, r in ((s * 2.4, 2.6, 2), (s * 4.8, 1.6, 2), (s * 4, 4, 1.9)):
            a.ell(x + dx, y + dy, r, r, COTTON, sep=INK, full=True)
        a.ell(x + s * 3.6, y + 2.6, 2.4, 2, COTTON)
        a.px([(x + s * 3, y + 4), (x + s * 5, y + 3)], IV[2])


def rat_head(a: Big, x: float, y: float, eyes: Sequence[str], mouth: str = "shut", plugged: bool = True, ear: float = 0) -> None:
    rat_ear(a, x - 5, y - 8 + ear, True, plugged)
    m = a.ell(x, y, 9, 7.6, RAT, sep=INK, full=True, bias=0.06)
    rat_ear(a, x + 8, y - 6.4 - ear, False, plugged)
    s = a.limb([(x - 3, y + 2), (x - 9, y + 3)], [5, 2.8], RAT, bias=0.12)
    if mouth == "shut":
        a.poly([(x - 8, y + 6), (x - 5, y + 6), (x - 5, y + 9), (x - 8, y + 9)], WHITE, sep=INK, full=True)
        a.line([(x - 9, y + 5), (x - 3, y + 6), (x + 1, y + 4)], IV[0], s | m)
        a.line([(x - 6.4, y + 7), (x - 6.4, y + 9)], IV[1])
    else:
        a.ell(x - 4.6, y + 6.6, 3.8, 3.2, [RED[0]], sep=INK, full=True)
        a.ell(x - 4, y + 8.2, 2.2, 1.2, [ROSE[2]])
        a.px([(x - 7, y + 4.6), (x - 6, y + 4.6), (x - 7, y + 5.6), (x - 6, y + 5.6)], WHITE)
    a.ell(x - 11.4, y + 2, 1.9, 1.7, PINK, sep=INK, full=True)
    face(a, x - 1.6, y - 1.4, eyes, RAT_C)
    a.px([(x + 5, y + 3.6), (x + 6, y + 3.6), (x + 5, y + 4.6)], ROSE[2])


def rat_leg(a: Big, hip: Pt, foot: Pt, far: bool = False) -> None:
    a.limb([hip, mix(hip, foot, 0.5), foot], [3.4, 2.6, 2], RAT_FAR if far else RAT, sep=INK, full=True)
    a.limb([(foot[0] + 1, foot[1]), (foot[0] - 3, foot[1] + 0.4)], [1.7, 1.4], PINK[:2] if far else PINK, sep=INK, full=True)


def rat_arm(a: Big, pts: Sequence[Pt], far: bool = False) -> None:
    a.limb(pts, [2.3, 2, 1.8][: len(pts)], RAT_FAR if far else RAT, sep=INK, full=True)
    x, y = pts[-1]
    a.ell(x, y, 2.2, 1.9, PINK[:2] if far else PINK, sep=INK, full=True)


def rat_body(a: Big, top: Pt, low: Pt) -> None:
    """잿빛 승복 조끼를 여민 몸"""
    m = a.limb([top, low], [6, 7.4], RAT, sep=INK, full=True)
    y = low[1] + 2.6
    v = a.limb([top, low], [6.4, 7.8], VEST, clip=m & (a.yy < a.at(low[0], y)[1]), bias=0.08)
    # 엇갈려 여민 깃과 고름
    a.line([(top[0] + 1, top[1] - 5), (top[0] - 3, top[1] + 4), (low[0] - 4, low[1] + 1)], IV[3], v)
    a.line([(top[0] - 5, top[1] - 3), (top[0] - 2, top[1] + 2)], IV[2], v)
    a.line([(low[0] - 8, y - 1), (low[0] + 8, y - 1)], STEEL[0], v)


def rat_tail(a: Big, pts: Sequence[Pt]) -> None:
    a.limb(pts, [1.6, 1.4, 1.2, 0.6][: len(pts)], PINK, sep=INK, full=True)


def bellrat(f: int) -> Big:
    a = Big(FW, FH)
    if f in (0, 1):
        b = f
        rat_tail(a, [(29, 41), (36, 43), (42, 40), (43, 32 + b * 3)])
        timber(a, (4, 16 + b * 4), (45, 11 + b))
        rat_leg(a, (21, 39), (18, 43), True)
        # 먼 팔을 통나무까지 올리면 주둥이 밑에 겹쳐 턱처럼 보인다. 앞으로 늘어뜨린다
        rat_arm(a, [(20, 34 + b), (15, 36 + b), (11, 37.4 + b)], True)
        rat_body(a, (26, 32 + b), (26, 36.4 + b * 0.6))
        rat_leg(a, (29, 40), (30, 43))
        rat_head(a, 23, 22 + b * 2, RAT_BLINK if b else RATFACE, ear=b * 1.4)
        rat_arm(a, [(32, 33 + b), (38, 29 + b), (37, 18 + b)])
    elif f == 2:
        # 통나무 뒤끝이 들리도록 한껏 당기고 웅크려 버틴다
        rat_tail(a, [(26, 40), (33, 43), (39, 42), (43, 37)])
        timber(a, (12, 22), (43, 7), 4.6)
        rat_leg(a, (17, 38), (9, 43), True)
        rat_body(a, (25, 34), (23, 37.6))
        rat_leg(a, (27, 39), (32, 43))
        rat_head(a, 19, 28, RAT_MAD, ear=-1)
        rat_arm(a, [(29, 35), (37, 32), (37, 15)])
    elif f == 3:
        rat_tail(a, [(38, 35), (43, 31), (42, 24), (45, 18)])
        rat_leg(a, (36, 36), (43, 43), True)
        rat_body(a, (31, 30), (35, 34))
        rat_leg(a, (31, 38), (25, 43))
        rat_head(a, 28, 15.6, RAT_MAD, "open")
        timber(a, (3.4, 33), (43, 31), 5)
        # 통나무를 끌어안은 두 손
        rat_arm(a, [(24, 29), (18, 28.6), (15, 32)], True)
        rat_arm(a, [(39, 28), (35, 28), (31, 32)])
    else:
        # 통나무에 깔려 솜이 빠졌다
        rat_tail(a, [(36, 40), (41, 36), (39, 29), (44, 25)])
        rat_leg(a, (33, 40), (40, 43))
        a.limb([(24, 38), (33, 39)], [6, 5.4], VEST, sep=INK, full=True)
        rat_arm(a, [(24, 41), (30, 43)])
        rat_head(a, 17, 34, RAT_OUCH, "open", False, 1)
        rat_arm(a, [(16, 42), (10, 42.4), (5, 40)])
        timber(a, (5, 17), (45, 28), 4.8)
    plug(a, 3)
    a = finish(a, FOOT)
    if f == 0:
        drop(a, 5, 25)
    elif f == 1:
        drop(a, 3, 30)
    elif f == 2:
        streak(a, [[(42, 23), (45, 21)], [(42, 28), (45, 26)]])
        drop(a, 3, 19)
    elif f == 3:
        streak(a, [[(1, 23), (3, 25)], [(8, 22), (8, 25)], [(1, 41), (3, 39)], [(8, 42), (8, 39)]], BRASS[3])
    elif f == 4:
        for x, y in ((5, 8), (17, 7)):
            over(a, lambda c, x=x, y=y: [c.ell(x + i, y + j, 1.8, 1.7, [WHITE]) for i, j in ((-2, 0.4), (1.8, 1), (0.4, -1.4), (0, 1.8))])
            a.cv.dots([(x - 1, y + 2), (x, y + 1), (x + 2, y + 1)], IV[2])
        spark(a, 28, 9)
        spark(a, 42, 12)
    return a


# ================================================================ 목어
WOODY = [DIRT[1], DIRT[3], DIRT[4], DIRT[5]]
PAINT = [TEAL[0], TEAL[1], TEAL[2], TEAL[3]]
FIN = [RED[0], RED[1], RED[2], RED[3]]
ROPE = [PAPER[0], PAPER[2], PAPER[3]]


def scales(a: Big, m: np.ndarray, org: Pt, cols: Sequence[tuple[str, str]], edge: str, w: float = 5, h: float = 4) -> None:
    """비늘. cols는 (어두운 빛, 밝은 빛)을 줄마다 돌려 쓴다"""
    ox, oy = a.at(*org)
    c, s = math.cos(a.ang), math.sin(a.ang)
    u, v = (a.xx - ox) * c + (a.yy - oy) * s, -(a.xx - ox) * s + (a.yy - oy) * c
    j = np.floor(v / h).astype(int)
    uu = u / w + (j % 2) * 0.5
    i = np.floor(uu).astype(int)
    fu, fv = uu - i, v / h - j
    kind = (i + j * 2) % len(cols)
    for k, (dim, lit) in enumerate(cols):
        on = m & (kind == k)
        paint(a, on, lit)
        paint(a, on & (fv > 0.5), dim)
    # 비늘 끝은 오른쪽으로 둥글게 겹친다
    paint(a, m & (np.hypot((fu - 0.1) * w, (fv - 0.45) * h) > w * 0.72), edge)


def cord(a: Big, p: Pt, q: Pt) -> None:
    m = a.limb([p, q], [1.2, 1.2], ROPE, sep=INK, full=True)
    paint(a, m & ((a.xx + a.yy * 2) % 5 < 1), PAPER[0])


def red_eye(a: Big, x: float, y: float, r: float, look: Pt = (-1, 0), far: bool = False) -> None:
    """감지 못해 핏발이 선 눈. 눈동자가 테에 붙으면 글자처럼 보이므로 흰자로 둘러싼다"""
    a.ell(x, y + 1, r + 1.2, r + 1, [PURPLE[1], PURPLE[2]], sep=INK, full=True)
    m = a.ell(x, y, r, r, [IV[3], WHITE], sep=INK, full=True, bias=0.4)
    if not far:
        for pts in ([(x + r, y - 1), (x + r - 2, y - 1)], [(x + r - 1, y + 2), (x + r - 2.4, y + 1.4)], [(x - r + 1, y + 2.4), (x - r + 2, y + 1.6)], [(x + 1, y - r), (x + 1, y - r + 1.4)]):
            a.line(pts, RED[2], m)
    px, py = a.ip(x + look[0], y + look[1])
    n = 2 if far else 3
    a.cv.rect(px - 1, py - 1, n, n, INK)
    if not far:
        a.cv.px(px - 1, py - 1, WHITE)


def woodfish(f: int) -> Big:
    a = Big(FW, FH)
    ang = {0: 0, 1: 2, 2: -7, 3: 15, 4: -13}[f]
    b = 1 if f == 1 else 0
    off = {0: (0, 0), 1: (0, 1), 2: (3, 1), 3: (1, 1), 4: (2, 0)}[f]
    # 몸은 칸에 꽉 차서 더 나가지 못한다. 고리를 반대쪽에 두어 줄이 기운 만큼 그네처럼 흔들린다
    ring = {2: (17, 3), 3: (33, 3)}.get(f, (24, 3))
    # 두 줄은 몸이 기울어도 고리에서 갈라져 내려온다
    a.pose(ang, (24, 20), off)
    p1, p2 = a.at(21, 15), a.at(33, 18)
    a.pose()
    cord(a, ring, p1)
    cord(a, ring, p2)
    a.ell(*ring, 2.4, 2.2, BRASS[1:], sep=INK, full=True)
    a.px([ring], INK)
    a.pose(ang, (24, 20), off)
    # 꼬리
    t = {0: -1, 1: 3, 2: -2, 3: -2, 4: -3}[f]
    a.puff(a.shape([(35, 23), (40, 17 + t), (45, 14 + t), (43, 20 + t), (42, 23 + t * 0.5), (44, 28 + t), (45, 33 + t), (39, 29 + t * 0.5)], False), FIN, 4, sep=INK, full=True, bias=0.06)
    for e in ((43, 17 + t), (43, 31 + t)):
        a.line([(38, 23), e], RED[0])
    # 등지느러미
    a.puff(a.shape([(22, 17), (25, 11), (28, 14), (31, 13), (35, 19)], False), FIN, 4, sep=INK, full=True)
    # 아래턱은 몸통에서 이어진다. 위턱과 사이가 벌어져 속이 보인다
    g = {0: 0, 1: 1, 2: -1.6, 3: 3, 4: 2.4}[f]
    a.poly([(17, 19), (3, 21), (4, 31 + g), (17, 33 + g * 0.5)], LACQ[0], sep=INK, full=True)
    m = a.puff(a.shape([(16, 16), (27, 16.4), (36, 20), (40, 23), (36, 27), (28, 31.6), (20, 34), (15, 33)]), PAINT, 9, sep=INK, full=True)
    a.limb([(20, 31.4), (11, 33 + g), (4.6, 31 + g)], [3, 2.2, 1.6], PAINT, sep=INK, full=True)
    a.line([(4, 29.6 + g), (11, 31.4 + g), (15, 30.6 + g * 0.6)], BRASS[2])
    scales(a, m & a.poly_mask([(20, 5), (42, 5), (42, 40), (20, 40)]), (20, 15), ((TEAL[1], TEAL[2]), (TEAL[1], TEAL[3]), (BLUE[2], BLUE[3])), TEAL[0], 5, 4)
    # 단청이 벗겨져 나뭇결이 드러난 배와, 속을 파낸 길쭉한 구멍
    belly = a.shape([(18, 30.4), (28, 28), (38, 24), (40, 34), (26, 40), (16, 40)]) & m
    a.puff(belly, WOODY, 4)
    a.limb([(23, 31), (31, 28)], [1.5, 1.2], [INK], sep=DIRT[1], full=True, clip=m)
    # 아가미 띠
    a.limb([(20, 17), (22, 24), (20, 32)], [1.4, 1.5, 1.2], BRASS[1:], sep=INK, full=True, clip=m)
    if f != 4:
        a.ell(8.4 + b, 27 + g * 0.6, 3.4, 3.4, [LACQ[2], LACQ[4], FOX[3], PAPER[3]], sep=INK, full=True, bias=0.2)
    # 위턱은 용처럼 끝이 들렸다
    a.limb([(17, 18), (9, 21), (3.6, 20)], [5, 3, 2.3], PAINT, sep=INK, full=True, bias=0.12)
    a.line([(3, 22), (9, 23.4), (15, 22.4)], BRASS[2])
    a.px([(3.4, 19)], INK)
    for x in (5.4, 9.6, 13.6):
        a.poly([(x - 1, 23.6), (x + 1, 23.6), (x, 25.6)], WHITE)
    if f == 4:
        for x, y, r in ((9, 14, 3.8), (17, 15.6, 5)):
            a.ell(x, y, r, r, [IV[3], WHITE], sep=INK, full=True)
        a.line([polar((17, 15.6), t * 40, 0.6 + t * 3.6 / 17) for t in range(18)], INK)
        ex, ey = a.ip(9, 14)
        a.cv.dots([(ex - 1, ey - 1), (ex + 1, ey - 1), (ex, ey), (ex - 1, ey + 1), (ex + 1, ey + 1)], INK)
    else:
        look = {0: (-1.4, 0.4), 1: (1.4, 1), 2: (0.6, 1.8), 3: (-1.6, 0)}[f]
        red_eye(a, 8.4, 14.6, 3.6, (look[0] * 0.5, look[1] * 0.5), True)
        red_eye(a, 16.8, 15.6, 4.6, look)
    # 가슴지느러미. 준비 칸에서는 제 배를 북처럼 두드린다
    if f == 2:
        a.limb([(24, 24), (31, 20), (33, 26)], [2, 2.6, 2.2], FIN, sep=INK, full=True)
        a.ell(31.4, 28, 2.8, 2.4, FIN, sep=INK, full=True)
    elif f == 3:
        a.limb([(24, 25), (30, 24), (36, 20)], [2, 2.8, 0.8], FIN, sep=INK, full=True)
    elif f == 4:
        a.limb([(24, 25), (29, 20), (28, 13)], [2, 2.6, 0.8], FIN, sep=INK, full=True)
    else:
        a.limb([(24, 24), (28, 27 - b), (33, 32 - b * 5)], [2, 2.6, 0.8], FIN, sep=INK, full=True)
    a.pose()
    plug(a, 3)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(37, 34), (40, 36)], [(33, 37), (34, 40)], [(27, 38), (26, 41)]], BRASS[3])
    elif f == 3:
        streak(a, [[(40, 3), (45, 5)], [(38, 36), (44, 37)], [(30, 39), (36, 41)]])
    elif f == 4:
        over(a, lambda c: c.ell(5, 36, 3.2, 3.2, WOODY, bias=0.16))
        spark(a, 7, 6)
        spark(a, 35, 6)
    return a


# ================================================================ 풍경붕어
BRONZE = [BRASS[0], BRASS[1], BRASS[2], BRASS[3]]
RUSTY = [TEAL[0], TEAL[1], TEAL[2], TEAL[3]]

# 처마를 잃고 울상이다
CARP = [
    "...k......k...",
    ".kk........kk.",
    "..kkk....kkk..",
    ".kwwwk..kwwwk.",
    "kwwwwwkkwwwwwk",
    "kwkkwwkkwkkwwk",
    "kwkkwwkkwkkwwk",
    ".kwwwk..kwwwk.",
    "..kkk....kkk..",
]
CARP_BLINK = [
    "..............",
    "...k......k...",
    ".kk........kk.",
    "..ddd....ddd..",
    ".ddddd..ddddd.",
    "kdddddkkdddddk",
    "dkdddkddkdddkd",
    ".dkkkd..dkkkd.",
    "..ddd....ddd..",
]
CARP_MAD = [
    "kkk.......kkk",
    ".kkkk...kkkk.",
    "kwwkkk.kkkwwk",
    "kwkkwk.kwkkwk",
    "kwwwwk.kwwwwk",
    ".kkkk...kkkk.",
]
CARP_OUCH = [
    "kkddd...dddkk",
    "dkkkd...dkkkd",
    "dddkk...kkddd",
    "dkkkd...dkkkd",
    "kkddd...dddkk",
    ".ddd.....ddd.",
]
CARP_C = {"k": INK, "w": WHITE, "d": FIRE[4]}


def chime(a: Big, x: float, y: float, k: float = 1.0) -> None:
    """처마 끝에 다는 작은 종. (x, y)는 꼭대기 고리"""
    a.ell(x, y + 0.4, 1.9, 1.9, BRONZE[:3], sep=INK, full=True)
    a.px([(x, y + 0.4)], INK)
    # 종 속이 보여야 고깔이 아니라 종으로 읽힌다
    a.ell(x, y + 10.6 * k, 6.8 * k, 1.9 * k, [INK, LACQ[0]], sep=INK, full=True)
    m = a.puff(a.shape([(x - 3 * k, y + 2 * k), (x + 3 * k, y + 2 * k), (x + 5.4 * k, y + 4.4 * k), (x + 5.8 * k, y + 8 * k), (x + 7 * k, y + 10.4 * k), (x + 3 * k, y + 9.8 * k), (x - 3 * k, y + 9.8 * k), (x - 7 * k, y + 10.4 * k), (x - 5.8 * k, y + 8 * k), (x - 5.4 * k, y + 4.4 * k)], False), RUSTY, 5, sep=INK, full=True, bias=0.08)
    a.line([(x - 6 * k, y + 7.4 * k), (x + 6 * k, y + 7.4 * k)], BRASS[2], m)
    a.line([(x - 4.4 * k, y + 3.6 * k), (x + 4.4 * k, y + 3.6 * k)], BRASS[1], m)


def carp(a: Big, x: float, y: float, eyes: Sequence[str], tail: float = 0, mouth: str = "o", fin: float = 0) -> None:
    """푸른 녹이 앉은 청동 붕어"""
    a.puff(a.shape([(x + 8, y), (x + 13, y - 6 + tail), (x + 18, y - 8 + tail), (x + 16, y + tail * 0.6), (x + 18, y + 7 + tail), (x + 13, y + 5 + tail)], False), BRONZE, 4, sep=INK, full=True)
    a.line([(x + 10, y - 0.4), (x + 16, y - 6 + tail)], BRASS[0])
    a.line([(x + 10, y + 0.6), (x + 16, y + 5 + tail)], BRASS[0])
    a.puff(a.shape([(x + 2, y - 7), (x + 6, y - 11), (x + 10, y - 10), (x + 9, y - 3)], False), BRONZE, 3, sep=INK, full=True)
    m = a.ell(x, y, 11.4, 8.8, BRONZE, sep=INK, full=True, bias=0.05)
    back = m & a.poly_mask([(x + 1, y - 12), (x + 14, y - 12), (x + 14, y + 12), (x + 1, y + 12)])
    scales(a, back, (x + 1, y - 8), ((BRASS[1], BRASS[2]),), BRASS[0], 5, 4)
    # 등에서 흘러내린 녹
    for dx, dy, h in ((3, -7, 3), (6, -6, 5), (9, -4, 2)):
        a.limb([(x + dx, y + dy), (x + dx, y + dy + h)], [1.7, 0.7], RUSTY[1:], clip=m)
    a.limb([(x + 1, y - 7), (x + 2.6, y), (x + 1, y + 7)], [0.7] * 3, [BRASS[0]], clip=m)
    a.limb([(x + 4, y + 3), (x + 8, y + 6 - fin), (x + 10, y + 9 - fin * 2)], [1.6, 2.4, 0.8], RUSTY[1:], sep=INK, full=True)
    # 수염과 입
    a.limb([(x - 10, y + 4), (x - 13, y + 6), (x - 14, y + 9)], [0.8, 0.8, 0.6], BRONZE[1:3], sep=INK, full=True)
    a.line([(x - 2, y + 5), (x, y + 6), (x + 1, y + 8)], BRASS[0])
    if mouth == "o":
        # 뾰로통하게 내민 입
        a.ell(x - 7, y + 5, 2.7, 2, [ROSE[0], ROSE[1], ROSE[2]], sep=BRASS[0], full=True)
        a.line([(x - 8, y + 5), (x - 6, y + 5)], INK)
    elif mouth == "puff":
        for dx, r in ((-10.4, 3.4), (-2.6, 4)):
            a.ell(x + dx, y + 4, r, 3.4, [BRASS[2], BRASS[3], FIRE[4]], sep=BRASS[0], full=True, bias=0.1)
            a.px([(x + dx, y + 5), (x + dx + 1, y + 5)], RED[3])
        a.ell(x - 7, y + 5, 1.5, 1.4, [ROSE[0]], sep=INK, full=True)
    elif mouth == "blow":
        a.ell(x - 9, y + 4.4, 4, 3.8, [BRASS[2], BRASS[3]], sep=INK, full=True)
        a.ell(x - 9.6, y + 4.4, 2.5, 2.4, [RED[0]])
    else:
        a.ell(x - 6.6, y + 5.4, 3.4, 2.4, [RED[0]], sep=INK, full=True)
        a.ell(x - 6, y + 6.6, 2, 1, [ROSE[2]])
    face(a, x - 5, y - 1.4, eyes, CARP_C)


def windfish(f: int) -> Big:
    a = Big(FW, FH)
    if f == 4:
        # 제 종이 머리에 뒤집어씌워졌다
        a.pose(-12, (20, 14))
        chime(a, 20, 2, 1.5)
        a.pose()
        carp(a, 23, 27, CARP_OUCH, 3, "yell", 5)
        # 종은 이마까지만 덮는다
        a.pose(-12, (20, 14))
        chime(a, 19, 2, 1.5)
        a.pose()
        face(a, 18, 26, CARP_OUCH, CARP_C)
    else:
        ang, off = {0: (5, (0, 0)), 1: (-6, (0, 0)), 2: (-30, (-6, 0)), 3: (26, (9, 1))}[f]
        a.pose(ang, (24, 2), off)
        a.limb([(24, 12), (24, 19)], [0.8, 0.8], [STEEL[2], STEEL[3]], sep=INK, full=True)
        chime(a, 24, 2.6)
        # 줄만큼 기울면 얼굴이 뒤집혀 보인다. 붕어는 절반도 안 되게 기울인다
        q = a.at(23, 27.4)
        a.pose(ang * 0.4, q)
        carp(a, *q, (CARP, CARP_BLINK, CARP_MAD, CARP_MAD)[f], (0, 3, -3, 2)[f], ("o", "o", "puff", "blow")[f], (0, 3, 6, 5)[f])
        a.pose()
    plug(a, 3)
    a = finish(a, FOOT)
    if f == 0:
        streak(a, [[(13, 8), (12, 11)]], IV[3])
    elif f == 1:
        streak(a, [[(36, 6), (37, 9)], [(39, 5), (40, 9)]], IV[3])
    elif f == 2:
        streak(a, [[(10, 24), (13, 28)], [(7, 28), (11, 33)], [(23, 38), (27, 39)]])
    elif f == 3:
        # 입에서 뿜은 소용돌이 바람
        for x, y in ((1, 12), (1, 35)):
            a.cv.grid(x, y, [
                "..wwww....",
                ".w....w...",
                "w..ww..w..",
                "w.w..w..w.",
                "w..w.w...w",
                ".w...w....",
                "..www.....",
            ], {"w": WHITE})
    elif f == 4:
        spark(a, 6, 9)
        spark(a, 36, 7)
        spark(a, 41, 15)
    return a


# ================================================================ 박쥐 대감
KW, KH, KFOOT = 144, 128, 125
TAUPE = [ROCK[1], ROCK[2], ROCK[3], ROCK[4], ROCK[5]]
TAUPE_FAR = [ROCK[0], ROCK[1], ROCK[2], ROCK[3]]
MUZZLE = [ROCK[3], ROCK[4], ROCK[5], IV[2]]
WING = [LACQ[0], RED[0], ROSE[0], ROSE[1]]
WING_FAR = [LACQ[0], LACQ[0], RED[0], ROSE[0]]
PLUME = [IV[1], IV[2], IV[3], WHITE]
# 박쥐의 털빛이 따뜻하므로 두루마기의 검은 털은 푸른 기가 돌게 해서 가른다
SHAG = [HAIR[0], STEEL[0], STEEL[1], STEEL[2]]
RIMWOOD = [DIRT[1], DIRT[3], DIRT[4], DIRT[5]]
CORD = [RED[1], RED[2], RED[3]]


class Lord(Big):
    """깃과 털을 수백 가닥 그리므로, 한 가닥마다 닿는 네모만 잘라 셈한다. 결과는 Big과 같다"""

    def limb(self, pts: Sequence[Pt], radii: Sequence[float], ramp: Ramp, sep: str | None = None, bias: float = 0, clip: np.ndarray | None = None, **kw: object) -> np.ndarray:
        q = [self.at(*p) for p in pts]
        # 곡선이 점 바깥으로 부푸는 몫까지 넉넉히 잡는다
        pad = max(radii) + 4 + 0.2 * max(math.hypot(u[0] - v[0], u[1] - v[1]) for u, v in zip(q, q[1:]))
        x0, y0 = max(0, int(min(p[0] for p in q) - pad)), max(0, int(min(p[1] for p in q) - pad))
        x1, y1 = min(self.w, int(max(p[0] for p in q) + pad) + 1), min(self.h, int(max(p[1] for p in q) + pad) + 1)
        full = np.zeros((self.h, self.w), bool)
        if x1 <= x0 or y1 <= y0:
            return full
        part = Big(x1 - x0, y1 - y0)
        part.cv.im = self.cv.im.crop((x0, y0, x1, y1))
        cut = None if clip is None else clip[y0:y1, x0:x1]
        full[y0:y1, x0:x1] = Big.limb(part, [(p[0] - x0, p[1] - y0) for p in q], radii, ramp, sep=sep, bias=bias, clip=cut, **kw)
        self.cv.im.paste(part.cv.im, (x0, y0))
        return full


def membrane(a: Big, root: Pt, elbow: Pt, wrist: Pt, tips: Sequence[Pt], tail: Pt, far: bool = False, bay: float = 0.26) -> None:
    """활짝 편 날개. tips는 손가락 끝, tail은 막이 몸에 붙는 자리, bay는 막 가장자리가 파인 깊이"""
    ring: list[Pt] = [root, elbow, wrist, tips[0]]
    bays = []
    for p, q in zip(tips, [*tips[1:], tail]):
        mid = mix(p, q, 0.5)
        lo = mix(mid, wrist, bay)
        bays.append((p, lo, q))
        ring += [mix(mix(p, lo, 0.5), mid, 0.12), lo, mix(mix(lo, q, 0.5), mid, 0.12), q]
    ramp = WING_FAR if far else WING
    m = a.puff(a.shape(ring, False), ramp, 13, sep=INK, full=True, bias=0.02)
    # 손가락 사이의 막은 한쪽이 접혀 그늘진다
    for p, lo, q in bays:
        a.tone(a.poly_mask([wrist, lo, q]) & m, ramp, -1)
    bone = TAUPE_FAR if far else TAUPE[1:]
    for t in tips:
        a.limb([wrist, mix(wrist, t, 0.55), t], [1.9, 1.5, 0.8], bone, sep=ramp[0], full=True, clip=m)
    a.limb([root, elbow, wrist], [4.6, 3.6, 2.8], bone, sep=INK, full=True)
    d = 1 if wrist[0] > root[0] else -1
    a.limb([wrist, (wrist[0] + d * 1, wrist[1] - 4), (wrist[0] + d * 4, wrist[1] - 7)], [2, 1.6, 0.5], [IV[1], IV[2], IV[3]], sep=INK, full=True)


def cloak(a: Big, s: int, sh: Pt, top: Pt, foot: Pt, inner: Pt, far: bool = False) -> None:
    """망토처럼 접은 날개. top은 어깨 위로 솟은 손목, foot은 바닥에 닿는 끝, inner는 몸 쪽 밑단"""
    ramp = WING_FAR if far else WING
    out = (max(top[0] * s, foot[0] * s) + 3) * s
    ring = [sh, top, (mix(top, (out, 0), 0.8)[0], top[1] + (foot[1] - top[1]) * 0.3), (out, top[1] + (foot[1] - top[1]) * 0.66), foot,
            (mix(foot, inner, 0.3)[0], foot[1] - 5), (mix(foot, inner, 0.55)[0], foot[1]), (mix(foot, inner, 0.78)[0], foot[1] - 5), inner]
    m = a.puff(a.shape(ring, False), ramp, 10, sep=INK, full=True)
    for k in (0.0, 0.3, 0.55, 0.8):
        e = mix(foot, inner, k)
        q = (mix(mix(top, e, 0.5), (out, 0), 0.34 * (1 - k))[0], top[1] + (e[1] - top[1]) * 0.5)
        a.limb([top, q, e], [1.8, 1.5, 0.9], TAUPE_FAR if far else TAUPE[1:], sep=ramp[0], full=True, clip=m)
    a.limb([sh, mix(sh, top, 0.6), top], [4.4, 4, 3], TAUPE_FAR if far else TAUPE[1:], sep=INK, full=True)
    a.limb([top, (top[0] + s, top[1] - 4), (top[0] + s * 4, top[1] - 7)], [2.2, 1.7, 0.5], [IV[1], IV[2], IV[3]], sep=INK, full=True)


def reink(a: Big, m: np.ndarray) -> None:
    """무늬를 겹치며 흐트러진 둘레를 먹선으로 다시 긋는다"""
    a._sep(m, INK, True)


def feather(a: Big, p: Pt, deg: float, ln: float, w: float, clip: np.ndarray | None = None) -> None:
    m = a.limb([p, polar(p, deg, ln * 0.6), polar(p, deg, ln)], [w * 0.8, w, w * 0.4], PLUME, sep=IV[0], full=True, clip=clip, bias=0.06)
    tip = np.hypot(a.xx - a.at(*polar(p, deg, ln))[0], a.yy - a.at(*polar(p, deg, ln))[1]) < w * 0.95
    paint(a, m & tip, BLUE[3])
    a.line([polar(p, deg, ln * 0.35), polar(p, deg, ln * 0.7)], IV[1], m)


def tuft(a: Big, p: Pt, deg: float, ln: float, w: float, clip: np.ndarray | None = None) -> None:
    a.limb([p, polar(p, deg, ln * 0.55), polar(p, deg, ln)], [w, w * 0.8, 0.5], SHAG, sep=HAIR[0], full=True, clip=clip, bias=-0.16)


def coat(a: Big, pts: Sequence[Pt], seam: Sequence[Pt], fan: float = 14, smooth: bool = False) -> np.ndarray:
    """왼쪽 반은 깃, 오른쪽 반은 털로 지은 두루마기. seam은 위에서 아래로 내려가는 앞섶"""
    m = a.shape(pts, smooth)
    a._sep(m, INK, True)
    paint(a, m, HAIR[0])
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    y0, y1, x0, x1 = min(ys), max(ys), min(xs), max(xs)
    sy, sx = [p[1] for p in seam], [p[0] for p in seam]
    row = 0
    y = y1 - 7.0
    while y > y0 - 8:
        mid = float(np.interp(y, sy, sx))
        for i in range(-14, 15):
            x = mid + (i + (0.5 if row % 2 else 0)) * 6.6
            if not x0 - 6 < x < x1 + 6:
                continue
            deg = -90 + (x - mid) / max(1, (x1 - x0) / 2) * fan
            if x < mid - 1:
                feather(a, (x, y), deg, 11, 3.7, m)
            else:
                tuft(a, (x, y - 1), deg + (6 if (i + row) % 2 else -6), 13, 3.8, m)
        row += 1
        y -= 6.4
    reink(a, m)
    return m


def front(a: Big, m: np.ndarray, neck: Pt, seam: Sequence[Pt], belt: float, w: tuple[float, float], swing: float = 0) -> None:
    """앞섶의 금빛 단과 흰 깃, 붉은 허리끈"""
    a.limb(seam, [1.5] * len(seam), BRASS[1:], sep=INK, full=True, clip=m)
    x, y = neck
    a.limb([(x + 13, y - 1), (x + 5, y + 10), (seam[1][0], y + 17)], [2.4, 2.4, 1.8], [IV[1], IV[2], IV[3]], sep=INK, full=True, clip=m)
    a.limb([(x - 13, y - 1), (x - 5, y + 9), (seam[1][0] + 1, y + 17)], [2.4, 2.4, 1.8], [IV[2], IV[3], WHITE], sep=INK, full=True, clip=m)
    a.limb([(w[0], belt), ((w[0] + w[1]) / 2, belt + 2.4), (w[1], belt)], [2.3] * 3, CORD, sep=INK, full=True, clip=m)
    kx = float(np.interp(belt, [p[1] for p in seam], [p[0] for p in seam]))
    for dx, ln in ((-4, 13), (3, 16)):
        q = (kx + dx + swing, belt + ln)
        a.limb([(kx, belt + 2), (kx + dx * 0.8 + swing * 0.4, belt + ln * 0.5), q], [1.2, 1.2, 1.2], CORD, sep=INK, full=True)
        a.limb([q, (q[0] + swing * 0.3, q[1] + 5)], [1.6, 2.3], [BRASS[1], BRASS[2], BRASS[3]], sep=INK, full=True)
    a.ell(kx, belt + 2, 3.2, 2.8, CORD, sep=INK, full=True)


def paw(a: Big, x: float, y: float, degs: Sequence[float], ln: float = 6, claw: float = 2.6, k: float = 1.0) -> None:
    """발톱이 난 손"""
    c = TAUPE[1:]
    for d in degs:
        t = polar((x, y), d, ln)
        a.limb([t, polar(t, d - 6, claw * 0.6), polar(t, d - 14, claw)], [1.5 * k, 1.2 * k, 0.5], [IV[1], IV[2], IV[3]], sep=INK, full=True)
        a.limb([(x, y), t], [2.3 * k, 1.8 * k], c, sep=INK, full=True)
    a.ell(x, y, 4 * k, 3.7 * k, c, sep=INK, full=True)


def arm(a: Big, pts: Sequence[Pt], plumed: bool, r: Sequence[float] = (7, 7.6, 7)) -> None:
    """깃 소매(plumed)나 털 소매"""
    a.limb(pts, r, PLUME if plumed else SHAG, sep=INK, full=True, bias=0 if plumed else -0.16)
    row = [mix(p, q, k) for p, q in zip(pts, pts[1:]) for k in (0.08, 0.34, 0.6, 0.86) if not (q == pts[2] and k > 0.8)]
    # 팔 아래로 늘어진 깃과 털을 두 겹으로 덮는다. 소매 바깥으로도 삐져나온다
    for low in (1, 0):
        for i, p in enumerate(row):
            q = (p[0] + (i % 2) * 1.6 - 0.8, p[1] + low * 3 - (1 - low) * 4)
            if plumed:
                feather(a, q, -90 + (i % 3 - 1) * 7, 9 + low * 1.5, 3)
            else:
                tuft(a, q, -90 + (i % 3 - 1) * 12, 11 + low * 1.5, 3.2)
    n = math.hypot(pts[2][0] - pts[1][0], pts[2][1] - pts[1][1]) or 1
    ux, uy = (pts[2][0] - pts[1][0]) / n, (pts[2][1] - pts[1][1]) / n
    x, y = pts[2]
    a.limb([(x + uy * r[2], y - ux * r[2]), (x - uy * r[2], y + ux * r[2])], [2.2, 2.2], BRASS[1:], sep=INK, full=True)


def stick(a: Big, p: Pt, q: Pt) -> None:
    a.limb([p, q], [1.8, 1.8], [LACQ[2], LACQ[4], FOX[3]], sep=INK, full=True)


def bird_mask(a: Big, x: float, y: float, rot: float = 0, k: float = 1.0) -> None:
    """새 탈. 동그란 눈에 큰 부리, 붉은 볏"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (0, 0), (x, y))

    def at(u: float, v: float) -> Pt:
        return (u * k, v * k)

    for u, v, w in ((13, -23, 3.6), (-7, -24, 3.8), (4, -28, 4.4)):
        m = a.limb([at(1 + u * 0.2, -11), at(u * 0.7, -18), at(u, v)], [2.6 * k, w * k, 1.2 * k], RED, sep=INK, full=True)
        a.line([at(1 + u * 0.3, -12), at(u * 0.8, v * 0.82)], RED[3], m)
    a.ell(0, 0, 15 * k, 16 * k, RIMWOOD, sep=INK, full=True)
    m = a.ell(-0.4 * k, -0.4 * k, 12.8 * k, 13.8 * k, BLUE[1:], sep=DIRT[0], full=True, bias=0.05)
    # 이마에서 볼로 갈라지는 흰 깃 무늬
    for s in (-1, 1):
        a.limb([at(0, -9), at(s * 7, -9), at(s * 11, -2)], [2.2 * k, 2.4 * k, 1 * k], [IV[2], IV[3]], clip=m)
    a.ell(8.4 * k, 6.4 * k, 2.8 * k, 2.6 * k, [RED[2], RED[3]], clip=m)
    for u, r in ((-7, 4.6), (4.6, 5.2)):
        a.ell(u * k, -3.4 * k, r * k, r * k, [IV[3], WHITE], sep=INK, full=True)
        a.ell((u - 0.8) * k, -3 * k, r * 0.42 * k, r * 0.42 * k, [INK])
    a.puff(a.shape([at(-9, 6), at(0, 6), at(-1, 10), at(-8, 12), at(-16, 12)], False), [BRASS[0], BRASS[1], BRASS[2]], 4, sep=INK, full=True)
    a.puff(a.shape([at(-6, -0.6), at(-1, 0.6), at(2.6, 5), at(-3, 7.6), at(-12, 9), at(-20, 11.6), at(-17, 5), at(-11, 1)], False), [BRASS[1], BRASS[2], BRASS[3], FIRE[4]], 5, sep=INK, full=True, bias=0.06)
    a.px([at(-9, 4)], INK)
    a.ang, a.piv, a.off = keep


def beast_mask(a: Big, x: float, y: float, rot: float = 0, k: float = 1.0) -> None:
    """짐승 탈. 갈기와 둥근 귀, 짙은 눈썹, 이를 드러낸 입"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (0, 0), (x, y))

    def at(u: float, v: float) -> Pt:
        return (u * k, v * k)

    for d in range(-40, 230, 27):
        a.limb([at(*polar((0, 0), d, 10)), at(*polar((0, 0), d + 5, 17)), at(*polar((0, 0), d + 12, 22))], [4 * k, 3.4 * k, 0.7], LACQ[1:4], sep=INK, full=True)
    for s in (-1, 1):
        a.ell(s * 11 * k, -13 * k, 5 * k, 5 * k, [LACQ[2], FOX[1], FOX[2]], sep=INK, full=True)
        a.ell(s * 11 * k, -12.6 * k, 2.6 * k, 2.6 * k, [ROSE[0], ROSE[1]])
    a.ell(0, 0, 15 * k, 16 * k, RIMWOOD, sep=INK, full=True)
    m = a.ell(-0.4 * k, -0.4 * k, 12.8 * k, 13.8 * k, [FOX[0], FOX[1], FOX[2], FOX[3]], sep=DIRT[0], full=True, bias=0.05)
    # 부릅뜬 금빛 눈과 치켜 올라간 눈썹
    for u, r, s in ((-7, 4.2, -1), (4.8, 4.8, 1)):
        a.ell(u * k, -3.4 * k, r * k, r * 0.94 * k, [BRASS[3], FIRE[4]], sep=INK, full=True)
        a.ell((u - 0.8) * k, -2.8 * k, r * 0.4 * k, r * 0.4 * k, [INK])
        a.limb([at(u - s * 4.4, -5.6), at(u + s * 0.6, -8.2), at(u + s * 6, -11.6)], [2.2 * k, 2.1 * k, 0.8 * k], [INK, HAIR[0], HAIR[2]], clip=m)
    # 주둥이와 이빨
    a.poly([at(-13, 5), at(9, 5), at(8, 11), at(3, 13), at(-8, 13), at(-12, 10)], RED[0], sep=INK, full=True)
    for u0, u1 in ((-11, -8.4), (-7.4, -4.6), (-3.6, -0.8), (0.2, 3), (4, 6.6)):
        a.poly([at(u0, 6), at(u1, 6), at(u1, 8.6), at(u0, 8.6)], WHITE)
    for u in (-10, 4.4):
        a.poly([at(u - 1.6, 13), at(u + 2, 13), at(u, 7.6)], IV[3], sep=INK, full=True)
    for u in (-6.4, 1.6):
        a.ell(u * k, 3.4 * k, 4.6 * k, 3 * k, [IV[2], IV[3], WHITE], sep=INK, full=True, bias=0.1)
    a.ell(-3 * k, 0.6 * k, 3.4 * k, 2.4 * k, [INK, HAIR[0], HAIR[3]], sep=INK, full=True, bias=-0.1)
    a.ang, a.piv, a.off = keep


def samo(a: Big, x: float, y: float, rot: float = 0) -> None:
    """검은 비단 관. 양옆의 뿔은 없다. 커다란 두 귀가 그 자리를 대신한다"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (0, 0), (x, y))
    c = [INK, HAIR[0], HAIR[1], STEEL[1]]
    a.puff(a.shape([(-7, -4), (-6, -14), (1, -18), (9, -17), (13, -11), (13, -2)], False), c, 6, sep=INK, full=True)
    a.puff(a.shape([(-15, 4), (-14, -4), (-7, -8), (5, -8), (14, -5), (16, 4), (0, 6)], False), c, 6, sep=INK, full=True, bias=0.05)
    a.limb([(-15, 4), (0, 6), (16, 4)], [1.6] * 3, BRASS[1:], sep=INK, full=True)
    a.ell(-3, -1.4, 3, 3, [TEAL[1], TEAL[2], TEAL[3]], sep=BRASS[2], full=True)
    a.ang, a.piv, a.off = keep


def lord_eye(a: Big, x: float, y: float, r: float, kind: str, s: int) -> None:
    """s는 바깥쪽. 왼쪽 눈은 -1"""
    if kind == "shut":
        a.ell(x, y, r, r * 0.86, MUZZLE[1:3], sep=ROCK[1], full=True)
        a.line([(x - r, y), (x - r * 0.4, y + 2), (x + r * 0.4, y + 2), (x + r, y)], INK)
        a.line([(x - r, y + 1), (x - r * 0.4, y + 3), (x + r * 0.4, y + 3), (x + r, y + 1)], INK)
        return
    if kind == "ouch":
        a.ell(x, y, r, r, MUZZLE[1:3], sep=ROCK[1], full=True)
        for d in (0, 1):
            a.line([(x + s * 4, y - 4 + d), (x - s * 3, y + d), (x + s * 4, y + 4 + d)], INK)
        return
    a.ell(x, y, r, r, [FIRE[4], WHITE] if kind != "spin" else [WHITE], sep=INK, full=True, bias=0.4)
    if kind == "spin":
        a.line([polar((x, y), t * 40, 0.6 + t * (r - 1.4) / 17) for t in range(18)], INK)
        return
    look = {"sly": (-1.4, 0.8), "mean": (-1.6, 0.4), "wide": (-1, 0), "side": (1.8, 1)}[kind]
    p = 0.32 if kind == "wide" else 0.46
    m = a.ell(x, y, r, r, [FIRE[4], WHITE], bias=0.4)
    a.ell(x + look[0], y + look[1], r * p, r * p + 0.4, [INK], clip=m)
    a.px([(x + look[0] - 1, y + look[1] - 1)], WHITE)
    if kind in ("sly", "mean"):
        # 반쯤 내려온 눈꺼풀. 화가 나면 안쪽으로 기운다
        cut = y - r * 0.36 + (a.xx - x) * (0 if kind == "sly" else -0.42 * s)
        paint(a, m & (a.yy < cut), ROCK[2])
        paint(a, m & (np.abs(a.yy - cut) < 0.8), INK)


def lord_head(a: Big, x: float, y: float, rot: float = 0, eye: str = "sly", mouth: str = "grin", ear: float = 0, hat: tuple[float, float, float] = (2, -18, 0)) -> None:
    """(x, y)는 머리 가운데. ear는 귀가 벌어지는 정도"""
    a.pose(rot, (x, y))
    for s in (-1, 1):
        c = TAUPE_FAR if s < 0 else TAUPE[:4]
        a.puff(a.shape([(x + s * 9, y - 11), (x + s * (14 + ear), y - 24), (x + s * (23 + ear), y - 33), (x + s * (28 + ear), y - 24), (x + s * (27 + ear * 0.6), y - 12), (x + s * 19, y - 1)]), c, 6, sep=INK, full=True)
        i = a.puff(a.shape([(x + s * 13, y - 11), (x + s * (17 + ear), y - 21), (x + s * (23 + ear), y - 28), (x + s * (25 + ear), y - 21), (x + s * (23 + ear * 0.6), y - 11), (x + s * 18, y - 5)]), ROSE, 6, sep=ROCK[0], full=True, bias=-0.1)
        for t in (-22, -16):
            a.line([(x + s * 17, y - 9), (x + s * (23 + ear), y + t)], ROSE[0], i)
    # 볼에 난 털
    for s in (-1, 1):
        for dy, ln in ((3, 7), (8, 6)):
            a.limb([(x + s * 15, y + dy), (x + s * (17 + ln * 0.6), y + dy + 3), (x + s * (17 + ln), y + dy + 3)], [4, 2.6, 0.5], TAUPE_FAR if s < 0 else TAUPE[:4], sep=INK, full=True)
    m = a.ell(x, y, 20, 17, TAUPE, sep=INK, full=True, bias=0.05)
    a.ell(x + 2, y - 9, 11, 5, TAUPE[2:], clip=m, bias=0.1)
    # 주둥이
    z = a.ell(x - 5, y + 8, 12.4, 8, MUZZLE, sep=ROCK[2], bias=0.08)
    if mouth == "grin":
        # 탈 옆으로 새어 나오도록 입꼬리를 오른쪽으로 길게 올린다
        a.poly([(x - 14, y + 9), (x - 4, y + 10.6), (x + 8, y + 8), (x + 15, y + 3), (x + 12, y + 9.4), (x + 6, y + 13.4), (x - 4, y + 15), (x - 11, y + 13)], RED[0], sep=INK, full=True)
        a.poly([(x - 12, y + 10), (x - 4, y + 11.4), (x + 8, y + 9), (x + 13, y + 5.4), (x + 8, y + 11), (x - 4, y + 13)], WHITE)
        for u, v in ((-10, 11), (6, 9.6)):
            a.poly([(x + u - 1.4, y + v), (x + u + 2, y + v), (x + u + 0.4, y + v + 5.6)], WHITE, sep=RED[0], full=True)
    elif mouth == "roar":
        a.ell(x - 5, y + 12, 9, 7, [RED[0]], sep=INK, full=True)
        a.ell(x - 4, y + 15.6, 5.4, 2.8, [ROSE[1], ROSE[2]])
        for u in (-10.4, -1):
            a.poly([(x + u - 1.6, y + 6.4), (x + u + 2, y + 6.4), (x + u, y + 12)], WHITE)
    elif mouth == "wail":
        a.poly([(x - 14, y + 13), (x - 10, y + 9), (x - 5, y + 11), (x, y + 8.6), (x + 5, y + 12), (x, y + 16), (x - 9, y + 16.6)], RED[0], sep=INK, full=True)
        a.ell(x - 4, y + 14.6, 4, 1.7, [ROSE[2]])
    else:
        # 혀를 빼문 입
        a.ell(x - 5, y + 11.4, 6, 3.6, [RED[0]], sep=INK, full=True)
        a.limb([(x - 7, y + 12), (x - 8.4, y + 17), (x - 7.4, y + 20)], [2.8, 2.8, 2.4], [ROSE[1], ROSE[2]], sep=INK, full=True)
    a.puff(a.shape([(x - 13, y + 1), (x - 8, y - 1.6), (x - 3, y + 1), (x - 4.6, y + 5), (x - 8, y + 6.4), (x - 11.4, y + 5)]), ROSE, 4, sep=INK, full=True, bias=0.06)
    for u in (-10, -6):
        a.px([(x + u, y + 3), (x + u, y + 4)], INK)
    l, h = a.at(x - 12, y - 4), a.at(x + 8, y - 4)
    a.pose()
    lord_eye(a, *l, 4.8, eye, -1)
    lord_eye(a, *h, 6, eye, 1)
    a.pose(rot, (x, y))
    hx, hy = a.at(x + hat[0], y + hat[1])
    a.pose()
    samo(a, hx, hy, rot + hat[2])


def claw_foot(a: Big, ankle: Pt, foot: Pt, spread: Sequence[Pt], r: float = 3.2) -> None:
    a.limb([ankle, mix(ankle, foot, 0.6), foot], [r * 1.2, r, r * 0.9], TAUPE_FAR, sep=INK, full=True)
    x, y = foot
    for dx, dy in spread:
        n = math.hypot(dx, dy) or 1
        t = (x + dx, y + dy)
        a.limb([t, (t[0] + dx / n * 3, t[1] + dy / n * 3 + 0.4)], [1.6, 0.5], [IV[1], IV[2], IV[3]], sep=INK, full=True)
        a.limb([(x, y), t], [r * 0.72, r * 0.6], TAUPE[1:4], sep=INK, full=True)


def gust(a: Big, pts: Sequence[Pt], w: float = 1.4) -> None:
    """바람 한 줄기"""
    over(a, lambda c: c.limb(pts, [0.6, *[w] * (len(pts) - 2), 0.7], [IV[2], IV[3], WHITE], bias=0.3))


def lap(a: Big, x: float, y: float = 112) -> None:
    """책상다리로 앉은 두 무릎. 왼쪽은 깃, 오른쪽은 털이고 가운데로 두 발이 나온다"""
    for s in (1, -1):
        claw_foot(a, (x + s * 24, 117), (x + s * 13, 118), ((-6, 1.6), (-3, 3.4), (3, 3.4)) if s > 0 else ((6, 1.6), (3, 3.4), (-3, 3.4)))
    for s in (-1, 1):
        cx = x + s * 31
        m = a.ell(cx, y, 21, 10.6, PLUME if s < 0 else SHAG, rot=s * 10, sep=INK, full=True, bias=0 if s < 0 else -0.16)
        for r in range(2, -1, -1):
            for i in range(-3, 4):
                p = (cx + i * 6.6 + (r % 2) * 3.3, y - 13 + r * 6 + s * i * 1.1)
                d = -90 + s * 16 + i * 5
                if s < 0:
                    feather(a, p, d, 9.6, 3.5, m)
                else:
                    tuft(a, p, d + (r % 2) * 10 - 5, 11.6, 3.6, m)
        reink(a, m)


DANGLE = ((-4.4, 3), (0, 5), (4, 3))
FLAT = ((-7, 1), (-3, 2.4), (3, 2.4))


def birdlike(name: str) -> Big:
    """새의 잔치에 가는 모습. 날개를 펴고 떠서 새 탈을 썼다"""
    a = Lord(KW, KH)
    if name in ("idle", "breathe"):
        b = 1 if name == "breathe" else 0
        w = b * 7
        membrane(a, (62, 64 + b), (44, 56 + w), (27, 32 + w), [(4, 40 + w * 1.3), (4, 64 + w), (14, 83 + w * 0.6), (33, 95)], (62, 92), True)
        membrane(a, (88, 64 + b), (106, 56 + w), (120, 32 + w), [(140, 40 + w * 1.3), (140, 64 + w), (131, 83 + w * 0.6), (114, 95)], (90, 92))
        # 등 뒤로 감춘 짐승 탈
        stick(a, (98, 86 + b), (111, 80 + b))
        beast_mask(a, 119, 76 + b, 26 + b * 4, 0.72)
        claw_foot(a, (66, 100), (64 - b, 106), DANGLE)
        claw_foot(a, (84, 100), (86 + b, 106), DANGLE)
        seam = [(74, 56 + b), (73, 76 + b), (76, 102)]
        m = coat(a, [(60, 60 + b), (74, 56 + b), (90, 60 + b), (97, 78 + b), (105, 97), (92, 101), (76, 103), (58, 101), (44, 97), (52, 78 + b)], seam)
        front(a, m, (74, 57 + b), seam, 81 + b, (50, 100), b * 2)
        arm(a, [(89, 66 + b), (101, 76 + b), (97, 86 + b)], False)
        paw(a, 96, 90 + b, (200, 240, 280), 5)
        lord_head(a, 76, 40 + b * 2, 0, "shut" if b else "sly", ear=b * 2)
        stick(a, (62, 54 + b * 2), (52, 78 + b))
        bird_mask(a, 63, 41 + b * 2, b * -3)
        arm(a, [(60, 68 + b), (46, 84 + b), (50, 76 + b)], True, (6.6, 7, 6))
        paw(a, 53, 71 + b, (20, 60, 100), 4.6, 2)
    elif name == "strike":
        # 날아들며 탈의 부리로 쫀다
        a.pose()
        membrane(a, (64, 58), (54, 38), (50, 20), [(26, 6), (18, 22), (18, 40), (30, 54)], (60, 72), True)
        membrane(a, (94, 60), (110, 42), (112, 22), [(126, 5), (138, 20), (140, 42), (132, 62)], (108, 80))
        claw_foot(a, (110, 94), (120, 100), ((5, -2), (5, 3), (1, 5)))
        claw_foot(a, (102, 100), (108, 108), ((5, 0), (4, 4), (-1, 5)))
        seam = [(72, 58), (80, 78), (98, 104)]
        m = coat(a, [(60, 64), (72, 56), (88, 58), (104, 72), (122, 90), (117, 100), (100, 107), (82, 104), (70, 90), (60, 78)], seam, 14)
        front(a, m, (72, 59), seam, 82, (58, 112), 7)
        arm(a, [(92, 64), (108, 68), (116, 58)], False)
        paw(a, 118, 53, (30, 70, 110), 6)
        lord_head(a, 66, 46, -8, "mean", "roar", 3)
        stick(a, (30, 80), (43, 96))
        arm(a, [(62, 72), (58, 88), (47, 90)], True, (6.6, 7, 6))
        paw(a, 41, 92, (100, 140, 180), 4.6, 2)
        bird_mask(a, 30, 73, -14, 1.12)
    elif name == "cast":
        # 두 날개를 한껏 쳐들었다가 바람을 일으킨다
        membrane(a, (60, 62), (42, 44), (30, 18), [(10, 3), (3, 24), (6, 46), (24, 66)], (58, 90), True)
        membrane(a, (90, 62), (108, 44), (118, 18), [(134, 3), (141, 24), (138, 46), (122, 66)], (92, 90))
        claw_foot(a, (66, 100), (58, 106), ((-5, 0), (-4, 4), (1, 5)))
        claw_foot(a, (86, 100), (94, 106), ((5, 0), (4, 4), (-1, 5)))
        seam = [(74, 58), (73, 78), (76, 104)]
        m = coat(a, [(60, 62), (74, 58), (90, 62), (99, 80), (112, 94), (94, 101), (76, 104), (56, 101), (37, 94), (51, 80)], seam, 24)
        front(a, m, (74, 59), seam, 83, (48, 102), -4)
        lord_head(a, 77, 43, 0, "mean", "grin", 5)
        stick(a, (64, 58), (54, 80))
        bird_mask(a, 63, 43, -8)
        arm(a, [(60, 70), (46, 84), (50, 78)], True, (6.6, 7, 6))
        paw(a, 53, 73, (20, 60, 100), 4.6, 2)
        arm(a, [(90, 68), (106, 78), (118, 72)], False)
        paw(a, 122, 70, (-20, 20, 60), 6)
    else:
        membrane(a, (60, 66), (40, 70), (20, 58), [(5, 64), (6, 80), (17, 94), (34, 101)], (58, 96), True, 0.36)
        membrane(a, (92, 64), (112, 52), (124, 28), [(139, 16), (141, 40), (136, 60), (120, 74)], (94, 90), False, 0.36)
        claw_foot(a, (64, 98), (46, 102), ((-5, -4), (-6, 1), (-3, 5)))
        claw_foot(a, (90, 98), (98, 106), ((5, 0), (4, 4), (-1, 5)))
        seam = [(76, 60), (72, 80), (76, 104)]
        m = coat(a, [(62, 64), (76, 59), (92, 63), (100, 80), (108, 97), (94, 102), (76, 104), (58, 102), (46, 96), (52, 80)], seam)
        front(a, m, (76, 61), seam, 85, (50, 102), -5)
        arm(a, [(92, 70), (107, 74), (114, 88)], False)
        paw(a, 116, 93, (230, 270, 310), 6)
        lord_head(a, 80, 42, 10, "ouch", "wail", 4, (5, -20, 16))
        arm(a, [(62, 72), (48, 74), (40, 60)], True, (6.6, 7, 6))
        paw(a, 38, 55, (60, 100, 140), 6)
    plug(a, 10)
    a = finish(a, KFOOT)
    if name == "strike":
        streak(a, [[(2, 96), (8, 90)], [(8, 104), (13, 97)], [(20, 106), (22, 99)]], BRASS[3])
        streak(a, [[(48, 112), (62, 108)], [(60, 118), (78, 113)]], IV[3])
    elif name == "cast":
        gust(a, [(34, 86), (18, 84), (7, 92), (12, 101), (20, 97), (16, 92)])
        gust(a, [(48, 112), (32, 107), (20, 111), (23, 119), (31, 117), (28, 113)])
        gust(a, [(104, 110), (120, 104), (134, 108), (132, 117), (123, 115), (126, 110)])
        gust(a, [(118, 90), (130, 86), (138, 92)])
        for x, y, d in ((50, 118, 20), (12, 76, 60), (106, 118, 160)):
            over(a, lambda c, x=x, y=y, d=d: feather(c, (x, y), d, 8, 2.4))
    elif name == "hurt":
        over(a, lambda c: (stick(c, (26, 38), (36, 48)), bird_mask(c, 20, 30, -34, 0.86)))
        streak(a, [[(40, 24), (44, 20)], [(42, 32), (47, 31)]])
        for x, y, d in ((14, 108, 40), (120, 110, 130)):
            over(a, lambda c, x=x, y=y, d=d: feather(c, (x, y), d, 9, 2.6))
    return a


def beastlike(name: str) -> Big:
    """짐승의 잔치에 가는 모습. 날개를 접고 앉아 짐승 탈을 썼다"""
    a = Lord(KW, KH)
    if name in ("idle", "breathe"):
        b = 1 if name == "breathe" else 0
        # 등 뒤에 꽂아 감춘 새 탈. 숨쉴 때마다 어깨 너머로 고개를 내민다
        stick(a, (114, 74 - b * 6), (106, 96))
        bird_mask(a, 122, 60 - b * 7, 26 - b * 10, 0.76)
        cloak(a, -1, (58, 72 + b), (36 - b * 2, 57 + b * 4), (12, 123), (52, 122), True)
        cloak(a, 1, (92, 72 + b), (113 + b * 2, 57 + b * 4), (135, 123), (96, 122))
        seam = [(75, 68 + b), (73, 90 + b), (75, 122)]
        m = coat(a, [(58, 72 + b), (75, 67 + b), (93, 72 + b), (102, 92 + b), (119, 107), (126, 117), (121, 123), (28, 123), (23, 117), (30, 107), (48, 92 + b)], seam, 30)
        lap(a, 75, 112 + b * 0.6)
        front(a, m, (75, 69 + b), seam, 93 + b, (44, 106), b * 1.6)
        arm(a, [(92, 78 + b), (109, 88 + b), (111, 96 + b)], False)
        paw(a, 111, 101 + b, (230, 265, 300), 5)
        lord_head(a, 77, 51 + b * 2, 0, "shut" if b else "sly", ear=b * 2)
        stick(a, (63, 66 + b * 2), (53, 90 + b))
        # 갈기가 제 눈을 가리지 않게 새 탈보다 앞으로 뺀다
        beast_mask(a, 59, 54 + b * 2, b * -5)
        arm(a, [(59, 80 + b), (45, 97 + b), (50, 89 + b)], True, (6.6, 7, 6))
        paw(a, 54, 84 + b, (20, 60, 100), 4.6, 2)
    elif name == "strike":
        # 벌떡 덤벼 털 소매의 발톱으로 할퀸다
        cloak(a, 1, (98, 70), (122, 50), (137, 118), (108, 120))
        cloak(a, -1, (66, 66), (54, 40), (44, 112), (64, 112), True)
        claw_foot(a, (110, 108), (122, 119), FLAT, 3.8)
        seam = [(72, 64), (78, 88), (84, 118)]
        m = coat(a, [(58, 70), (72, 62), (94, 66), (110, 86), (122, 108), (112, 117), (84, 119), (54, 117), (50, 100), (54, 84)], seam, 18)
        front(a, m, (72, 66), seam, 92, (50, 116), 6)
        claw_foot(a, (56, 112), (44, 119), FLAT, 3.8)
        arm(a, [(62, 80), (56, 98), (68, 96)], True, (6.6, 7, 6))
        paw(a, 73, 95, (-30, 10, 50), 4.6, 2)
        lord_head(a, 70, 44, -8, "mean", "grin", 3)
        beast_mask(a, 49, 47, -10, 1.04)
        # 앞으로 크게 뻗은 털 소매
        arm(a, [(90, 72), (66, 80), (42, 78)], False, (8, 8.4, 8))
        paw(a, 32, 79, (128, 158, 188, 218), 11, 9, 1.5)
    elif name == "cast":
        # 한 발로 땅을 구른다
        cloak(a, -1, (60, 62), (34, 44), (13, 98), (50, 104), True)
        cloak(a, 1, (92, 62), (116, 44), (133, 98), (100, 104))
        for hip, knee, foot, r in (((88, 98), (98, 108), (100, 119), 3.8), ((60, 98), (42, 104), (40, 119), 4.4)):
            a.limb([hip, knee, (foot[0], foot[1] - 7)], [8, 7, 5], [IV[0], IV[1], IV[2], IV[3]], sep=INK, full=True)
            claw_foot(a, (foot[0], foot[1] - 5), foot, ((-8, 1), (-3, 2.4), (4, 2.4)), r)
        seam = [(75, 58), (73, 80), (76, 106)]
        m = coat(a, [(60, 62), (75, 57), (92, 62), (100, 80), (112, 98), (96, 105), (76, 108), (52, 105), (36, 98), (50, 80)], seam, 22)
        front(a, m, (75, 59), seam, 83, (48, 102), -5)
        lord_head(a, 78, 43, 0, "mean", "grin", 5)
        beast_mask(a, 59, 46, 6)
        arm(a, [(60, 68), (42, 66), (30, 54)], True, (6.6, 7, 6))
        paw(a, 27, 49, (70, 105, 140), 6)
        arm(a, [(92, 68), (110, 66), (122, 54)], False)
        paw(a, 125, 49, (40, 75, 110), 6)
    elif name == "hurt":
        cloak(a, -1, (62, 74), (38, 66), (14, 121), (52, 122), True)
        cloak(a, 1, (98, 72), (122, 58), (137, 121), (100, 122))
        claw_foot(a, (52, 112), (32, 106), ((-4, -5), (-6, 0), (-4, 5)), 3.8)
        seam = [(82, 68), (77, 90), (76, 122)]
        m = coat(a, [(65, 72), (82, 67), (99, 72), (107, 92), (124, 108), (128, 118), (122, 123), (44, 123), (40, 112), (54, 94)], seam, 26)
        front(a, m, (82, 69), seam, 94, (50, 110), -5)
        claw_foot(a, (96, 119), (90, 119), FLAT)
        arm(a, [(99, 78), (114, 78), (121, 64)], False)
        paw(a, 123, 59, (50, 85, 120), 6)
        lord_head(a, 86, 48, 10, "ouch", "wail", 4, (5, -20, 16))
        arm(a, [(66, 80), (50, 84), (42, 74)], True, (6.6, 7, 6))
        paw(a, 39, 69, (70, 105, 140), 6)
    else:
        # 두 탈의 막대가 붉은 끈에 엉켜 제 머리를 맴돈다
        cloak(a, -1, (58, 80), (34, 78), (10, 123), (52, 122), True)
        cloak(a, 1, (94, 80), (116, 78), (136, 123), (96, 122))
        seam = [(76, 76), (73, 96), (75, 122)]
        m = coat(a, [(59, 80), (76, 75), (94, 80), (103, 98), (120, 109), (127, 118), (121, 123), (28, 123), (22, 118), (30, 109), (48, 98)], seam, 30)
        lap(a, 75)
        front(a, m, (76, 77), seam, 101, (44, 108))
        lord_head(a, 76, 60, -7, "spin", "tongue", 0, (5, -20, 14))
        stick(a, (36, 52), (86, 98))
        stick(a, (112, 50), (66, 98))
        a.limb([(70, 90), (76, 86), (82, 90), (76, 94), (69, 89), (74, 97), (84, 92)], [1.4] * 7, CORD, sep=INK, full=True)
        bird_mask(a, 25, 42, -40, 0.92)
        beast_mask(a, 121, 40, 34, 0.86)
        arm(a, [(60, 86), (48, 104), (60, 102)], True, (6.6, 7, 6))
        paw(a, 65, 99, (0, 40, 80), 4.6, 2)
        arm(a, [(93, 86), (106, 104), (93, 103)], False, (6.6, 7, 6))
        paw(a, 87, 99, (100, 140, 180), 4.6, 2)
    plug(a, 10)
    a = finish(a, KFOOT)
    if name == "strike":
        for q in ([(16, 40), (8, 50), (5, 62)], [(24, 44), (17, 52), (14, 60)], [(5, 98), (9, 108), (18, 115)], [(14, 100), (18, 106), (25, 111)]):
            a.limb(q, [0.7, 1.2, 0.5], [WHITE])
    elif name == "cast":
        for x, r in ((22, 5), (13, 3), (56, 4), (64, 2.4), (118, 3.6), (127, 2.4)):
            over(a, lambda c, x=x, r=r: c.ell(x, KFOOT - 1 - r * 0.8, r, r * 0.8, [DIRT[3], DIRT[4], DIRT[5]]))
        streak(a, [[(5, 112), (2, 104)], [(12, 108), (11, 100)], [(130, 116), (136, 108)]], BRASS[3])
    elif name == "hurt":
        over(a, lambda c: (stick(c, (27, 48), (36, 60)), beast_mask(c, 20, 36, -30, 0.82)))
        streak(a, [[(42, 30), (46, 26)], [(44, 40), (49, 39)]])
    elif name == "dizzy":
        streak(a, [[(44, 22), (58, 14), (72, 11)], [(100, 16), (92, 12), (84, 11)], [(8, 66), (12, 74), (20, 80)], [(136, 64), (132, 72)]], IV[3])
        spark(a, 58, 24)
        spark(a, 94, 20)
    return a


KING_COLS = (("idle", "breathe", "strike", "cast", "hurt"), ("idle", "breathe", "strike", "cast", "hurt", "dizzy"))


# ================================================================ 노리개
def charm() -> Cv:
    """두 얼굴 부채. 한쪽은 깃, 한쪽은 털인 둥근 부채. 24x24"""
    a = Big(24, 24)
    c = (12, 11)
    # 왼쪽은 끝이 푸른 흰 깃, 오른쪽은 끝이 뾰족한 검은 털. 둘레까지 달라야 두 얼굴로 읽힌다
    for d in (218, 190, 162, 134, 106):
        t = polar(c, d, 9)
        m = a.limb([c, polar(c, d, 6), t], [1.4, 2.7, 1.7], [IV[2], IV[3], WHITE], sep=IV[0], full=True)
        paint(a, m & (np.hypot(a.xx - c[0], a.yy - c[1]) > 8), BLUE[3])
    for d in (-38, -10, 18, 46, 74):
        a.limb([c, polar(c, d, 5.6), polar(c, d, 10.4)], [1.4, 3, 0.5], SHAG[1:], sep=HAIR[0], full=True)
    a.limb([(12, 2), (12, 12)], [0.8, 0.8], BRASS[1:3])
    a.limb([(12, 13), (12, 21.4)], [1.5, 1.5], [LACQ[2], LACQ[4], FOX[3]], sep=INK, full=True)
    a.ell(12, 12.4, 3, 2.6, BRASS[1:], sep=INK, full=True)
    a.limb([(13, 20.6), (16.6, 18.6), (18, 21.4)], [0.9, 0.9, 1.6], RED[1:], sep=INK, full=True)
    return a.outline().cv


# ================================================================ 저장
MOBS: dict[str, Callable[[int], Big]] = {
    "fruitbat": fruitbat, "fruitbat+1": fallen, "bellrat": bellrat, "woodfish": woodfish, "windfish": windfish,
}
# 줄마다 그림의 맨 아래 줄이 놓이는 범위
LOW = {"fruitbat": (36, 44), "fruitbat+1": (45, 45), "bellrat": (45, 45), "woodfish": (31, 41), "windfish": (31, 41)}


def inspect(name: str, cv: Cv, low: tuple[int, int]) -> None:
    """반투명, 잘림, 발바닥 높이를 본다"""
    px = np.array(cv.im)
    assert set(np.unique(px[:, :, 3])) <= {0, 255}, f"{name}: 반투명 픽셀"
    edge = np.concatenate([px[0], px[-1], px[:, 0], px[:, -1]])
    cut = (edge[:, 3] > 0) & (edge != rgba(INK)).any(-1)
    assert not cut.any(), f"{name}: 가장자리 잘림 {int(cut.sum())}px"
    y = int(np.nonzero(px[:, :, 3])[0].max())
    assert low[0] <= y <= low[1], f"{name}: 아래 끝 y={y}, 기대 {low}"


def gallery(to: Path, small: Image.Image, big: Image.Image, icon: Image.Image) -> None:
    """밝은 바탕과 어두운 바탕, 1배, 검은 윤곽을 한 장에 모은다"""
    light, dark = "#606c3c", "#30281f"

    def on(im: Image.Image, k: int, bg: str) -> Image.Image:
        cell = Image.new("RGBA", im.size, rgba(bg))
        cell.alpha_composite(im)
        return cell.resize((im.width * k, im.height * k), Image.Resampling.NEAREST)

    def black(im: Image.Image) -> Image.Image:
        px = np.array(im)
        px[px[:, :, 3] > 0] = rgba(INK)
        return Image.fromarray(px, "RGBA")

    # 게임이 그려 줄 막대를 흉내 내어 발이 제대로 쥐는지 본다
    hung = small.copy()
    for f in range(5):
        bar = Cv(FW, FH)
        bar.rect(11, 2, 26, 6, INK).rect(12, 3, 24, 4, DIRT[2]).rect(12, 3, 24, 1, DIRT[4]).rect(14, 0, 1, 2, PAPER[1]).rect(33, 0, 1, 2, PAPER[1])
        bar.paste(small.crop((f * FW, 0, (f + 1) * FW, FH)), 0, 0)
        hung.paste(bar.im, (f * FW, 0))
    to.mkdir(parents=True, exist_ok=True)
    rows = [big.crop((0, 0, KW * 5, KH)), big.crop((0, KH, KW * 6, KH * 2))]
    page = Image.new("RGBA", (KW * 18, small.height * 4 + KH * 6 + KH * 2 + 30), rgba(dark))
    page.paste(on(small, 4, light), (0, 0))
    page.paste(on(hung, 4, dark), (970, 0))
    for i, (k, bg) in enumerate(((10, light), (10, dark), (1, light), (1, dark))):
        page.paste(on(icon, k, bg), (1960 + (i % 2) * 260, 0 if i < 2 else 260))
    y = small.height * 4 + 10
    page.paste(on(rows[0], 3, light), (0, y))
    page.paste(on(rows[1], 3, dark), (0, y + KH * 3))
    y += KH * 6 + 10
    page.paste(on(big, 1, light), (0, y))
    page.paste(on(black(big), 1, light), (KW * 6 + 10, y))
    for i, im in enumerate((small, small, black(small))):
        page.paste(on(im, 1, dark if i == 1 else light), (KW * 12 + 20 + i * 245, y))
    page.convert("RGB").save(to / "all.png")
    for name, im, k, bg in (
        ("mobs_light", small, 7, light), ("mobs_dark", hung, 5, dark), ("charm", icon, 14, light),
        ("king_a", rows[0].crop((0, 0, KW * 3, KH)), 4, light), ("king_b", rows[0].crop((KW * 3, 0, KW * 5, KH)), 4, dark),
        ("king_c", rows[1].crop((0, 0, KW * 3, KH)), 4, dark), ("king_d", rows[1].crop((KW * 3, 0, KW * 6, KH)), 4, light),
    ):
        on(im, k, bg).convert("RGB").save(to / f"{name}.png")


def main() -> None:
    mobs = {n: [draw(f).cv for f in range(5)] for n, draw in MOBS.items()}
    kings = [[draw(n).cv for n in cols] for draw, cols in zip((birdlike, beastlike), KING_COLS)]
    small, big, icon = sheet(list(mobs.values()), FW, FH), sheet(kings, KW, KH), charm().im
    if "--preview" in sys.argv:
        gallery(Path(sys.argv[sys.argv.index("--preview") + 1]), small, big, icon)
    for n, row in mobs.items():
        for f, cv in enumerate(row):
            inspect(f"{n} {f}", cv, LOW[n])
    # 첫 줄은 땅에서 떠 있다
    for cols, row, low in zip(KING_COLS, kings, ((106, 121), (KFOOT, KFOOT))):
        for n, cv in zip(cols, row):
            inspect(f"batlord {n}", cv, low)
    for im in (small, big, icon):
        assert not off_palette(im), f"팔레트 밖 색 {off_palette(im)}"
    top = int(np.nonzero(np.array(kings[0][0].im)[:, :, 3])[0].min())
    save(small, "mobs_belltower.png", {"fw": FW, "fh": FH, "rows": list(mobs)})
    save(big, "boss_batlord.png", {
        "fw": KW, "fh": KH, "ox": 74, "oy": KFOOT + 1, "tall": KFOOT + 1 - top,
        "rows": [{c: i for i, c in enumerate(cols)} for cols in KING_COLS],
    })


if __name__ == "__main__":
    main()
