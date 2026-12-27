"""빈집의 몹 넷(먼지벌레, 도마뱀붙이, 빈대, 돈벌레)과 바뀐 모습 둘, 왕 대들보 두꺼비, 노리개.

실행: python3 tools/art/den_oldhouse.py [--preview 폴더]
결과: public/assets/mobs_oldhouse.png/json(48x48, 다섯 칸씩 여섯 줄), boss_beamtoad.png/json(160x128, 두 줄)
칸은 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다. 발바닥 외곽선은 y=45.
도마뱀붙이는 게임이 그리는 막대(칸의 y=2~7)를 쥐고 거꾸로 매달린다.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

from boss_kit import Big, finish, plug, polar
from mob_kit import WHITE, Pt, Ramp, along, check, face, paint, spline
from pix import INK, PAL, Cv, off_palette, preview, rgba, save, sheet

P = PAL
DIRT, PAPER, IV, BRASS, ROCK = P["dirt"], P["paper"], P["ivory"], P["brass"], P["rock"]
RED, ROSE, NIGHT, STEEL, TEAL = P["red"], P["rose"], P["night"], P["steel"], P["teal"]
FOX, LACQ, BLUE, HAIR, LEAF, SKIN = P["fox"], P["lacquer"], P["blue"], P["hair"], P["leaf"], P["skin"]

FOOT = 45  # 발바닥 외곽선이 놓이는 줄


# ================================================================ 함께 쓰는 붓
def mix(p: Pt, q: Pt, k: float) -> Pt:
    return (p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k)


def over(a: Big, draw: Callable[[Big], None]) -> None:
    """다 그린 그림 위에 따로 외곽선을 두른 조각을 얹는다"""
    c = Big(a.w, a.h)
    draw(c)
    a.cv.paste(c.outline().cv, 0, 0)


def streak(a: Big, lines: Sequence[Sequence[Pt]], c: str = WHITE) -> None:
    """외곽선 없는 움직임 선. 칸 가장자리 한 줄은 비운다"""
    inside = (a.xx > 0) & (a.xx < a.w - 1) & (a.yy > 0) & (a.yy < a.h - 1)
    for ln in lines:
        a.line(ln, c, inside)


def star(a: Big, *spots: tuple[int, int]) -> None:
    for x, y in spots:
        a.cv.dots([(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)], BRASS[3])
        a.cv.px(x, y, WHITE)


# ================================================================ 먼지벌레
# 갈색을 섞으면 똥 덩이로 보인다. 잿빛만 쓰고 가장자리에 보풀을 세운다
DUST = [ROCK[2], IV[0], IV[1], IV[2], IV[3]]
NAVY = [BLUE[0], BLUE[1], BLUE[2], BLUE[3], BLUE[4]]
WINE = [LACQ[0], RED[0], RED[1], RED[2], RED[3]]
# 눈꺼풀은 먼지보다 어두워야 안경으로 보이지 않는다
DUST_C = {"k": INK, "w": WHITE, "l": ROCK[4], "L": ROCK[3], "r": RED[1], "p": ROSE[2], "b": BLUE[4]}

DOZE = [
    ".kkkk...kkkk.",
    "kllllk.kllllk",
    "klllLk.klllLk",
    "kkkkkk.kkkkkk",
    "kwkkwk.kwkkwk",
    ".kwwk...kwwk.",
    "..kk.....kk..",
]
DOZE_SHUT = [
    ".kkkk...kkkk.",
    "kllllk.kllllk",
    "kllllk.kllllk",
    "klllLk.klllLk",
    "kkllkk.kkllkk",
    ".kkkk...kkkk.",
    ".............",
]
DOZE_UP = [
    ".kkkk...kkkk.",
    "kwwwwk.kwwwwk",
    "kwwwwk.kwwwwk",
    "kwkkwk.kwkkwk",
    "kwkkwk.kwkkwk",
    "kwwwwk.kwwwwk",
    ".kkkk...kkkk.",
]
DOZE_MAD = [
    "kk.........kk",
    "kkkk.....kkkk",
    "kwwkkk.kkkwwk",
    "kwkkwk.kwkkwk",
    "kwkkwk.kwkkwk",
    "kwwwwk.kwwwwk",
    ".kkkk...kkkk.",
]
DOZE_OUCH = [
    "kk.......kk",
    ".kkk...kkk.",
    "...kk.kk...",
    ".kkk...kkk.",
    "kk.......kk",
]


def fluff(a: Big, lobes: Sequence[tuple[float, float, float]], seed: int, turn: float = 0, amp: float = 1.4) -> np.ndarray:
    """보풀이 인 먼지 덩이. lobes는 (x, y, 반지름)이고 turn은 구른 각도"""
    rng = np.random.default_rng(seed)
    m = np.zeros((a.h, a.w), bool)
    for x, y, r in lobes:
        # 삐져나온 실오라기. 뾰족한 털을 촘촘히 두르면 짐승의 털로 보인다
        for i in range(5):
            u = i * 72 + rng.random() * 40 + turn
            p = polar((x, y), u, r - 1)
            if p[1] < FOOT - 8:
                a.limb([p, polar((x, y), u + 6, r + 1.6), polar((x, y), u + 16, r + 2.4)], [0.8, 0.7, 0.6], DUST[2:4], sep=INK, full=True)
    for x, y, r in lobes:
        t = np.arctan2(a.yy - y, a.xx - x) + math.radians(turn)
        n = round(r * 0.75)
        m |= np.hypot(a.xx - x, a.yy - y) <= r - amp * 0.8 + amp * 1.5 * np.abs(np.sin(t * n / 2))
    m &= a.yy < FOOT
    a.puff(m, DUST, 11, sep=INK, full=True, bias=0.02)
    # 엉킨 결. 짧게 꺾으면 돌의 금으로 보인다. 머리카락처럼 동그랗게 감는다
    for x, y, r in lobes:
        for i in range(int(r * 0.55)):
            d, u = r * (0.5 + 0.3 * rng.random()), i * 360 / int(r * 0.55) + rng.random() * 30 + turn
            c, k, n = polar((x, y), u, d), rng.random() * 360 + turn, 1.7 + rng.random()
            w = along(a, [polar(c, k + v, n * (0.5 + v / 500)) for v in range(0, 300, 50)], [0.5] * 6)[0] & m
            a.tone(w, DUST, -1)
            a.tone(np.roll(w, (-1, -1), (0, 1)) & m & ~w, DUST, 1)
    return m


def junk(a: Big, x: float, y: float, r: float, turn: float, kinds: Sequence[tuple[str, float, float]]) -> None:
    """먼지에 박힌 잡동사니. (종류, 각도, 반지름의 비율)"""
    for kind, deg, k in kinds:
        px, py = polar((x, y), deg - turn, r * k)
        if kind == "button":
            # 구멍이 둘이면 눈으로 보여 작은 얼굴이 된다. 구멍 넷에 밝은 테를 두른다
            a.ell(px, py, 3.2, 3.2, [RED[2], RED[3]], sep=INK, full=True, bias=0.2)
            a.ell(px, py, 2.2, 2.2, [RED[1]])
            a.stamp(px, py, [(-1, -1), (1, -1), (-1, 1), (1, 1)], WHITE)
        elif kind == "leaf":
            e = polar((px, py), deg - turn + 30, 5.6)
            a.limb([(px, py), mix((px, py), e, 0.5), e], [0.8, 2, 0.5], [FOX[0], FOX[1], FOX[2]], sep=INK, full=True)
        else:
            q = [polar((x, y), deg - turn + u, r * (k + v)) for u, v in ((-26, 0), (-9, 0.13), (8, -0.06), (26, 0.1))]
            a.limb(q, [0.7] * 4, [BLUE[3]], sep=BLUE[0])


def smooth(a: Big, x: float, y: float) -> None:
    """질끈 감은 눈이 보풀 결에 묻히지 않게 눈자리를 고른다"""
    for u in (-3.6, 3.6):
        a.ell(x + u, y, 3.6, 3.8, [DUST[3], DUST[4]], bias=-0.2)


BEETLE_C = {"k": INK, "w": WHITE, "l": BLUE[4], "p": ROSE[2]}
PUSH = ["ww.ww", "kw.kw", "kw.kw"]
PUSH_SHUT = ["ll.ll", "ll.ll", "kk.kk"]
PUSH_OUCH = ["k....k", ".k..k.", "k....k"]


def roller(
    a: Big, x: float, y: float, c: Ramp, feet: Sequence[Pt], hands: Sequence[Pt], rot: float = 0,
    eyes: Sequence[str] = PUSH, band: Ramp = (BRASS[1], BRASS[2], BRASS[3]), sway: float = 0, head: Pt = (-3.4, -7.4), horns: bool = True,
) -> None:
    """먼지를 미는 작은 딱정벌레. (x, y)는 딱지 가운데. 머리에 동무를 태우면 더듬이가 눌려 안 보인다(horns)"""
    hx, hy = x + head[0], y + head[1]
    leg = [c[1], c[2], c[3]]
    for f in feet:
        a.limb([(x, y + 3), mix((x + 2, y + 2), f, 0.55), f, (f[0] - 1.6, f[1])], [1.4, 1.2, 1.1, 1.2], leg, sep=INK, full=True)
    for i, q in enumerate(hands[:1]):
        a.limb([(x - 2, y - 2 + i), mix((x - 2, y - 2), q, 0.5), q], [1.4, 1.3, 1.3], leg, sep=INK, full=True)
    a.ell(x, y, 5, 6.6, c, rot=rot, sep=INK, full=True, bias=0.12)
    # 딱지를 가르는 금
    p, q = polar((x + 0.6, y), 90 - rot, 6), polar((x + 0.6, y), -90 - rot, 6)
    a.line([p, q], c[0])
    for i, d in enumerate((118, 62) if horns else ()):
        e = polar((hx, hy), d + sway * (1 - i * 0.4), 9)
        a.limb([(hx, hy - 2), mix((hx, hy), e, 0.6), e], [0.6, 0.6, 1.2], [c[2], c[3]], sep=INK)
    a.ell(hx, hy, 4.7, 4.2, c, sep=INK, full=True, bias=0.16)
    a.limb([(hx - 4, hy - 2.4), (hx, hy - 3.2), (hx + 4, hy - 2.6)], [1.1, 1.2, 1.1], band, sep=INK, full=True)
    face(a, hx - 1, hy + 1, eyes, {"k": WHITE} if eyes is PUSH_OUCH else BEETLE_C)
    for q in hands[1:]:
        a.limb([(x - 1, y - 1), mix((x - 1, y), q, 0.5), q], [1.4, 1.3, 1.4], leg, sep=INK, full=True)


def mouth(a: Big, x: float, y: float, kind: str) -> None:
    rows = {
        "flat": ["kkkk"],
        "snore": [".kk.", "krrk", "krrk", ".kk."],
        "oh": [".kkkk.", "krrrrk", "krrrrk", ".kkkk."],
        "teeth": ["kkkkkkkk", "kwwkwwwk", "kwwkwwwk", ".kkkkkk."],
        "yell": [".kkkkkkk.", "kwwwwwwwk", "krrrrrrrk", "krrppprrk", ".krpppkk.", "..kkkkk.."],
        "wave": [".kk..kk.", "k..kk..k"],
    }[kind]
    face(a, x, y, rows, DUST_C)


ONE_JUNK = (("thread", 122, 0.74), ("button", 312, 0.78), ("leaf", 50, 0.82))


def dustbug(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        t = -14 * f
        x, y, r = 17, 32 + f * 0.6, 12.6
        fluff(a, [(x, y, r)], 5, t)
        junk(a, x, y, r, t, ONE_JUNK)
        face(a, x - 2.4, y - 1.4, DOZE_SHUT if f else DOZE, DUST_C)
        mouth(a, x - 3, y + 6, "snore" if f else "flat")
        roller(a, 38.4, 35.4 + f, NAVY, [(36, 43.6), (43, 43.6)], [(30.4, 31), (31, 37 + f)], 14, PUSH_SHUT if f else PUSH, sway=-22 * f)
    elif f == 2:
        # 한껏 물러나 웅크렸다가 민다
        x, y, r = 22, 32, 12.6
        fluff(a, [(x, y, r)], 5, 24)
        junk(a, x, y, r, 24, ONE_JUNK)
        face(a, x - 3, y - 2, DOZE_UP, DUST_C)
        mouth(a, x - 3, y + 5.6, "oh")
        roller(a, 41, 38, NAVY, [(39, 43.6), (45.4, 43.6)], [(34, 33), (34, 39)], 34, PUSH, sway=30, head=(-3.6, -6))
    elif f == 3:
        # 데굴데굴 구르는 덩이에 벌레가 끌려간다
        x, y, r = 15.4, 31.6, 13
        roller(a, 37, 26, NAVY, [(45, 21.4), (45.4, 28)], [(26, 25), (27, 31)], 68, PUSH, sway=-50, head=(-5.4, -4.4))
        fluff(a, [(x, y, r)], 5, 150, 2)
        junk(a, x, y, r, 150, ONE_JUNK)
        face(a, x - 2.6, y - 3, DOZE_MAD, DUST_C)
        mouth(a, x - 2.6, y + 5, "yell")
    else:
        x, y, r = 16.6, 33, 12
        fluff(a, [(x - 2, y + 1, r - 1), (x + 4, y - 2, r - 3)], 5, -30, 2)
        junk(a, x, y, r, -30, ONE_JUNK[:1])
        smooth(a, x - 2, y - 1.4)
        face(a, x - 2, y - 1.4, DOZE_OUCH, DUST_C)
        mouth(a, x - 2, y + 5.4, "wave")
        # 벌러덩 나자빠진 벌레
        a.ell(38, 40.4, 7, 4, NAVY, sep=INK, full=True)
        for q in ([(35, 38), (33, 34), (34, 30.6)], [(39, 38), (40, 33), (38, 29.6)], [(42, 39), (45, 35), (44, 31)]):
            a.limb(q, [1.4, 1.2, 1.3], NAVY[1:4], sep=INK, full=True)
        a.ell(31.4, 39.4, 4.4, 4.2, NAVY, sep=INK, full=True, bias=0.16)
        a.limb([(28, 42), (29, 38), (32, 35.6)], [1, 1.1, 1], BRASS[1:], sep=INK, full=True)
        face(a, 32, 40, PUSH_OUCH, {"k": WHITE})
    plug(a, 3)
    a = finish(a, FOOT)
    if f == 1:
        over(a, lambda c: [c.ell(4.6, 22, 2.6, 2.6, [BLUE[3], BLUE[4], WHITE], bias=0.2)])
    elif f == 2:
        streak(a, [[(5, 41), (3, 41)], [(6, 36), (3, 35)], [(29, 14), (31, 11)], [(23, 14), (23, 11)], [(17, 14), (15, 11)]])
    elif f == 3:
        streak(a, [[(31, 42), (40, 42)], [(33, 37), (45, 37)], [(31, 17), (38, 15)]])
    elif f == 4:
        over(a, lambda c: [c.ell(x, y, r, r * 0.9, DUST[1:]) for x, y, r in ((5, 15, 2.6), (15, 11, 3.4), (27, 13, 2.2))])
        streak(a, [[(10, 17), (9, 14)], [(21, 18), (22, 15)]])
        over(a, lambda c: junk(c, 34, 18, 0, 0, [("button", 0, 0)]))
    return a


def heap(f: int) -> Big:
    """dustbug+1. 두 덩이가 뭉쳐 눈이 넷이 됐다"""
    a = Big(48, 48)
    low = (("thread", 336, 0.66), ("button", 296, 0.8))
    top = (("leaf", 74, 0.78), ("thread", 130, 0.74))
    if f in (0, 1):
        b, t = f * 1.0, -10 * f
        u, v = (17.6, 31, 14), (22, 15.6 + b, 11.6)
        fluff(a, [u, v, (28, 31, 11)], 8, t)
        # 두 덩이가 맞붙은 자리
        a.line([(7, 22 + b), (12, 23.6 + b), (18, 24 + b), (26, 23 + b), (31, 20.6 + b)], DUST[1])
        a.line([(9, 24 + b), (14, 25.4 + b), (20, 25.4 + b)], DUST[0])
        junk(a, *u, t, low)
        junk(a, *v, t, top)
        face(a, 18.6 - f, 14 + b, DOZE_SHUT if f else DOZE, DUST_C)
        mouth(a, 18 - f, 20.6 + b, "flat")
        face(a, 14.6, 31, DOZE_MAD, DUST_C)
        mouth(a, 14, 38.6, "teeth")
        roller(a, 41, 21.4 + b, WINE, [(38, 28), (43.4, 28)], [(32, 16 + b), (32.6, 22 + b)], 10, PUSH, (TEAL[1], TEAL[2], TEAL[3]), sway=-26 * f, head=(-2.8, -6.6))
        roller(a, 41, 38.4, NAVY, [(38, 43.6), (44.6, 43.6)], [(34, 35), (34.4, 40)], 14, PUSH_SHUT if f else PUSH, head=(-2.8, -6), horns=False)
    elif f == 2:
        # 몸을 뒤로 젖혀 부푼다
        u, v = (20, 31, 14), (25, 14.6, 11.4)
        fluff(a, [u, v, (14, 34, 10)], 8, 18, 2)
        a.line([(12, 21), (18, 23.6), (26, 24.4), (34, 22)], DUST[1])
        junk(a, *u, 18, low[1:])
        junk(a, *v, 18, top[:1])
        face(a, 20, 13, DOZE_UP, DUST_C)
        mouth(a, 19, 20, "oh")
        face(a, 15, 30, DOZE_MAD, DUST_C)
        mouth(a, 14, 38, "teeth")
        roller(a, 40.6, 22.4, WINE, [(38, 29), (43, 29)], [(33, 17), (33, 24)], 24, PUSH, (TEAL[1], TEAL[2], TEAL[3]), sway=26, head=(-2.8, -6.4))
        roller(a, 40.6, 38.8, NAVY, [(37, 43.6), (44, 43.6)], [(33, 36), (33, 41)], 30, PUSH_SHUT, head=(-3.6, -5.4), horns=False)
    elif f == 3:
        # 위아래가 뒤집히며 굴러 덮친다
        u, v = (19, 18, 14), (12.6, 34, 11)
        fluff(a, [u, v, (21, 31, 11)], 8, 150, 2.2)
        a.line([(8, 25), (14, 28), (22, 29), (30, 27)], DUST[1])
        junk(a, *u, 150, (("button", 250, 0.8),))
        junk(a, *v, 150, top[1:])
        face(a, 14.6, 13, DOZE_MAD, DUST_C)
        mouth(a, 14.4, 21.4, "yell")
        face(a, 11.6, 34, DOZE_MAD, DUST_C)
        mouth(a, 10.6, 40.6, "teeth")
        # 벌레 둘은 덩이를 붙든 채 끌려간다
        roller(a, 40, 33, NAVY, [(45, 40), (45.6, 34)], [(30, 31), (30, 36)], 60, PUSH, sway=-40, head=(-5, -4.4))
        roller(a, 40, 15, WINE, [(45, 9), (45.6, 16)], [(29, 13), (30, 19)], 70, PUSH, (TEAL[1], TEAL[2], TEAL[3]), sway=-50, head=(-5.4, -3.6))
    else:
        # 덩이가 반쯤 갈라져 서로 탓한다
        u, v = (17, 32.6, 13), (28, 16.6, 11)
        fluff(a, [u], 8, -20, 2.2)
        fluff(a, [v], 9, 20, 2.2)
        junk(a, *u, -20, low[:1])
        junk(a, *v, 0, top[:1])
        smooth(a, 25, 15.6)
        face(a, 25, 15.6, DOZE_OUCH, DUST_C)
        mouth(a, 24.4, 21.6, "wave")
        smooth(a, 14.4, 32)
        face(a, 14.4, 32, DOZE_OUCH, DUST_C)
        mouth(a, 14, 38.6, "wave")
        roller(a, 41, 21.4, WINE, [(38, 28), (45, 28)], [(34, 18), (45.6, 18)], -20, PUSH_OUCH, (TEAL[1], TEAL[2], TEAL[3]), head=(-1.6, -6.4), sway=-16)
        roller(a, 39.6, 39, NAVY, [(34, 43), (45, 43.6)], [(33, 37), (45.4, 38)], 10, PUSH_OUCH, head=(-0.6, -6), horns=False)
    plug(a, 3)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(9, 13), (6, 11)], [(12, 8), (10, 5)], [(5, 19), (2, 18)]])
    elif f == 3:
        streak(a, [[(29, 44), (36, 44)], [(33, 41), (39, 41)]])
    elif f == 4:
        over(a, lambda c: [c.ell(x, y, r, r * 0.9, DUST[1:]) for x, y, r in ((6, 13, 3), (12, 6, 2.2), (3.6, 20, 1.8))])
        streak(a, [[(14, 17), (12, 14)], [(41, 8), (43, 5)]])
    return a


# ================================================================ 도마뱀붙이
HIDE = [STEEL[0], STEEL[1], STEEL[2], STEEL[3], STEEL[4]]
HIDE_FAR = [STEEL[0], STEEL[1], STEEL[2]]
SPOT = FOX[2]
DENIM = [BRASS[0], BRASS[1], BRASS[2], BRASS[3]]
PLASTER = [IV[2], IV[3], WHITE]
PAIL = [ROCK[1], DIRT[2], DIRT[3], DIRT[4]]
NECK = [RED[0], RED[1], RED[2], RED[3]]
GECKO_C = {"k": INK, "w": WHITE, "y": BRASS[3], "o": FOX[2], "l": STEEL[3], "r": RED[1], "p": ROSE[2]}

# 등을 이쪽으로 하고 고개를 젖혀 내려다본다. 눈까지 뒤집으면 아래의 두 눈이 바퀴로 보인다. 왼눈과 오른눈의 차례다
# 눈동자가 위아래 테에 닿으면 눈이 노란 막대 둘로 갈려 보인다
SLIT = ([".kkkkk.", "kyyyyyk", "kwykyyk", "kyykyyk", "koooook", ".kkkkk."],) * 2
SLIT_SHUT = (["......", "......", "k....k", "kk..kk", ".kkkk.", "......"],) * 2
SLIT_MAD = (["kk.....", "kkkkk..", "kwykkkk", "kyykyyk", "koooook", ".kkkkk."], [".....kk", "..kkkkk", "kkkkyyk", "kyykyyk", "koooook", ".kkkkk."])
SLIT_OUCH = (["kk..", ".kk.", "..kk", ".kk.", "kk.."], ["..kk", ".kk.", "kk..", ".kk.", "..kk"])


def pads(a: Big, x: float, y: float, deg: float, ramp: Ramp = HIDE, k: float = 1) -> None:
    """발가락 끝마다 넓적한 빨판이 달린 발. deg는 발가락이 뻗은 쪽"""
    for d in (-62, -21, 21, 62):
        t = polar((x, y), deg + d, 3.7 * k)
        a.limb([(x, y), t], [1, 1], ramp, sep=INK, full=True)
        a.ell(*t, 1.7 * k, 1.6 * k, ramp[1:], sep=INK, full=True, bias=0.3)
    a.ell(x, y, 2.3 * k, 2 * k, ramp, bias=0.2)


def grip(a: Big, x: float, ramp: Ramp = HIDE) -> None:
    """막대(y=2~7)를 위에서 움켜쥔 발. 발가락 넷이 막대 앞으로 내려온다"""
    for d in (-4.4, -1.5, 1.5, 4.4):
        a.limb([(x + d * 0.7, 8), (x + d, 4.6)], [1.1, 1.5], ramp[1:], sep=INK, full=True, bias=0.25)
    a.ell(x, 8.4, 3, 1.8, ramp, bias=0.1)


def trowel(a: Big, x: float, y: float, deg: float, load: bool = False) -> None:
    """흙손. (x, y)는 손잡이. deg는 날이 뻗은 쪽. load면 회반죽을 듬뿍 떴다"""
    n = polar((0, 0), deg, 1)
    s = (-n[1], n[0])
    a.limb([(x - n[0] * 2, y - n[1] * 2), (x + n[0] * 3, y + n[1] * 3)], [1.1, 1.1], [LACQ[2], LACQ[4]], sep=INK, full=True)
    b = (x + n[0] * 4, y + n[1] * 4)
    pts = [(b[0] + s[0] * 3.6, b[1] + s[1] * 3.6), (b[0] + n[0] * 8, b[1] + n[1] * 8), (b[0] - s[0] * 3.6, b[1] - s[1] * 3.6)]
    a.poly(pts, STEEL[3], sep=INK, full=True)
    a.line([pts[2], pts[1]], STEEL[1])
    a.line([pts[0], (b[0] + n[0] * 5, b[1] + n[1] * 5)], WHITE)
    if load:
        c = (b[0] + n[0] * 2.6, b[1] + n[1] * 2.6)
        a.ell(c[0], c[1] - 1.6, 4, 3, PLASTER, sep=INK, full=True, bias=0.1)


def pail(a: Big, x: float, y: float, rot: float = 0, hand: Pt | None = None) -> None:
    """회반죽 통. (x, y)는 통 가운데"""
    if hand:
        for s in (-1, 1):
            a.limb([(x + s * 3.8, y - 3), mix((x + s * 4, y - 6), hand, 0.5), hand], [0.7] * 3, [STEEL[2], STEEL[3]], sep=INK, full=True)
    a.pose(rot, (0, 0), (x, y))
    m = a.puff(a.shape([(-4.8, -3.6), (4.8, -3.6), (3.8, 4.6), (-3.8, 4.6)], False), PAIL, 4, sep=INK, full=True, bias=0.1)
    a.line([(-5, 1.6), (5, 1.6)], STEEL[1], m)
    a.limb([(-4.4, -4), (4.4, -4)], [1.5, 1.5], PLASTER, sep=INK, full=True, bias=0.2)
    a.limb([(2.4, -3), (2.4, 0)], [1.1, 0.9], [IV[3]])
    a.pose()


def gecko_head(a: Big, x: float, y: float, eyes: Sequence[Sequence[str]], lips: str = "grin", tilt: float = 0, dab: bool = False) -> None:
    """세모지고 넓적한 머리. (x, y)는 머리 가운데"""
    a.pose(tilt, (x, y))
    wide = lips == "open"
    skull = a.puff(a.shape([(x - 9, y - 4), (x, y - 4.6), (x + 9, y - 4), (x + 12, y + 0.4), (x + 8, y + 5), (x - 1, y + (9 if wide else 7)), (x - 9, y + (7.4 if wide else 5.4)), (x - 13, y + 0.6)]), HIDE, 7, sep=INK, full=True, bias=0.14)
    if wide:
        m = a.puff(a.shape([(x - 11, y + 1), (x - 2, y + 1.6), (x + 8, y + 1), (x + 4, y + 6), (x - 2, y + 7.6), (x - 8, y + 6)]), [RED[0]], 4, sep=INK, full=True)
        a.ell(x - 2, y + 6.4, 4.6, 2.2, [ROSE[1], ROSE[2]], clip=m, bias=0.3)
        a.line([(x - 8, y + 2), (x + 5, y + 2)], WHITE, m)
    else:
        q = {
            "grin": [(-12, 0.6), (-8, 3.4), (-1, 4.4), (6, 3), (10.4, 0)],
            "wave": [(-10, 3), (-7, 1.6), (-4, 3.4), (-1, 1.8), (2, 3.4), (5, 1.8), (8, 3)],
            "tongue": [(-11, 1.6), (-4, 3.2), (3, 3.2), (9, 1)],
        }[lips]
        u, v = a.xx - x, a.yy - y
        c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
        lx, ly = u * c + v * s, v * c - u * s
        chin = skull & (ly > np.interp(lx, [p[0] for p in q], [p[1] for p in q])) & (ly > 1)
        paint(a, chin, IV[3])
        paint(a, chin & (ly > 5), IV[2])
        a.line([(x + p[0], y + p[1]) for p in q], INK)
    for u, v, r in ((-0.4, -2.6, 1.5), (9.6, 1, 1.2), (3, 0.4, 0.8)):
        px, py = a.at(x + u, y + v)
        paint(a, skull & (np.hypot(a.xx - px, a.yy - py) < r), SPOT)
    a.stamp(x - 4, y + 0.4, [(0, 0), (3, 0)], INK)
    if lips == "tongue":
        a.limb([(x - 5, y + 3), (x - 6, y + 6), (x - 8, y + 7.4)], [1.6, 1.8, 1.5], [ROSE[1], ROSE[2]], sep=INK, full=True)
    # 눈알 둘이 머리 위 양옆으로 볼록 나온다
    for u, part in zip((-8.4, 6.8), eyes):
        a.ell(x + u, y - 4, 4.6, 4.4, HIDE[2:] if eyes is SLIT_OUCH else HIDE[1:], sep=INK, full=True, bias=0.4 if eyes is SLIT_OUCH else 0.2)
        face(a, x + u, y - 4, part, GECKO_C)
    if dab:
        # 뒤집어쓴 회반죽이 이마에서 흘러내린다
        a.limb([(x - 5, y - 10), (x, y - 9.4), (x + 6, y - 10)], [1.6, 2.4, 1.6], PLASTER, sep=INK, full=True, bias=0.1)
        a.limb([(x - 0.6, y - 9), (x - 0.6, y - 3)], [1.7, 1.4], PLASTER, sep=INK, full=True)
    a.pose()


def denim(a: Big, pts: Sequence[Pt], r: Sequence[float]) -> np.ndarray:
    """작업복에 멜빵을 맨 몸통. pts는 허리에서 목으로. 회반죽이 튀어 있다"""
    m = a.limb(pts, r, DENIM, sep=INK, full=True, bias=0.1)
    # 통째로 노라면 피망으로 보인다. 허리띠와 멜빵 두 줄로 옷임을 알린다
    (x0, y0), (x1, y1) = pts[0], pts[-1]
    n = math.hypot(x1 - x0, y1 - y0)
    side = np.abs((a.xx - x0) * (y1 - y0) - (a.yy - y0) * (x1 - x0)) / n
    up = ((a.xx - x0) * (x1 - x0) + (a.yy - y0) * (y1 - y0)) / n
    paint(a, m & (up >= 0.6) & (side > 1.8) & (side <= 3.2), LACQ[2])
    paint(a, m & (up >= -0.6) & (up < 0.6), LACQ[2])
    c = pts[len(pts) // 2]
    # 네모반듯하게 찍으면 십자 표시로 읽힌다
    a.stamp(c[0] - 1, c[1], [(0, 0), (1, 0), (2, 0), (1, 1), (2, 1), (2, 2), (4, -2)], WHITE)
    return m


def muffler(a: Big, pts: Sequence[Pt], end: Sequence[Pt] = ()) -> None:
    """목에 두른 붉은 수건과 늘어진 끝"""
    if end:
        a.limb(end, [1.4, 1.9, 1], NECK, sep=INK, full=True)
    a.limb(pts, [1.6, 1.8, 1.6], NECK, sep=INK, full=True)


def hand(a: Big, pts: Sequence[Pt], far: bool = False) -> None:
    c = HIDE_FAR if far else HIDE
    a.limb(pts, [2.2, 2, 1.7], c, sep=INK, full=True, bias=0.1)
    a.ell(*pts[-1], 2.3, 2.2, c[1:], sep=INK, full=True, bias=0.2)


def tail(a: Big, pts: Sequence[Pt], r: Sequence[float]) -> None:
    """주황 고리가 진 꼬리"""
    m = a.limb(pts, r, HIDE, sep=INK, full=True, bias=0.05)
    s = spline([a.at(*p) for p in pts], 16)
    n = len(s)
    for i in range(int(n * 0.22), n, 13):
        (x0, y0), (x1, y1) = s[max(0, i - 2)], s[min(n - 1, i + 2)]
        d = math.hypot(x1 - x0, y1 - y0) or 1
        u, v = (x1 - x0) / d, (y1 - y0) / d
        paint(a, m & (np.abs((a.xx - s[i][0]) * u + (a.yy - s[i][1]) * v) < 1) & (np.hypot(a.xx - s[i][0], a.yy - s[i][1]) < 4), SPOT)


def shank(a: Big, pts: Sequence[Pt], far: bool = False) -> None:
    """걷어 올린 바지와 맨 정강이"""
    c = HIDE_FAR if far else HIDE
    a.limb(pts, [2.4, 2.2, 1.8], c, sep=INK, full=True, bias=0.1)
    a.limb([pts[0], mix(pts[0], pts[1], 0.7)], [3.2, 2.8], DENIM[:3] if far else DENIM, sep=INK, full=True, bias=0.1)


def gecko(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f * 1.0
        # 돌돌 만 꼬리가 좌우로 흔들린다
        w = -5 if f else 0
        tail(a, [(27, 14), (36, 12 + b), (43 + w * 0.4, 13 + b), (44 + w * 0.6, 18 + b), (40 + w * 0.6, 19 + b), (39.6 + w * 0.5, 16 + b)], [3, 2.4, 2, 1.7, 1.4, 1])
        shank(a, [(27, 16 + b), (31, 13 + b * 0.5), (32, 8)])
        grip(a, 32)
        hand(a, [(27, 20 + b), (34, 21 + b), (40, 26 + b)])
        pail(a, 40.4, 35 + b, 0, (40.4, 26 + b))
        trowel(a, 6, 22 + b - f, 74 if f else 104)
        hand(a, [(19, 20 + b), (11, 20 + b), (6, 23 + b - f)])
        shank(a, [(21, 16 + b), (17, 13 + b * 0.5), (16, 8)])
        grip(a, 16)
        denim(a, [(24, 15 + b), (24, 19 + b), (23, 23 + b)], [5, 5.6, 4.6])
        muffler(a, [(18, 24 + b), (23, 24.6 + b), (28, 23.6 + b)], [(28, 24 + b), (32, 26 + b), (33.6 + f, 31 + b)])
        gecko_head(a, 20.6, 33 + b, SLIT_SHUT if f else SLIT)
    elif f == 2:
        # 무릎을 당겨 웅크리고 회반죽을 듬뿍 뜬다
        tail(a, [(28, 13), (36, 13), (43, 12), (44.6, 7), (42, 4)], [3, 2.4, 2, 1.6, 1.2])
        shank(a, [(29, 14), (36, 14), (32, 8)])
        grip(a, 32)
        pail(a, 5.8, 29, 0, (6.4, 20))
        hand(a, [(21, 16), (12, 16), (6.4, 20)])
        trowel(a, 41, 29, 78, True)
        hand(a, [(30, 16), (38, 20), (41, 29)])
        shank(a, [(21, 14), (12, 13), (16, 8)])
        grip(a, 16)
        denim(a, [(26, 13), (26, 15), (25.6, 17)], [5.4, 6, 5.2])
        muffler(a, [(20, 19), (25.4, 19.8), (31, 18.6)], [(31, 19), (35, 22), (36, 28)])
        gecko_head(a, 23.4, 28, SLIT_MAD)
    elif f == 3:
        # 꼬리로 막대를 감고 온몸을 날려 후려친다
        tail(a, [(29, 18), (35, 15), (36, 9), (32, 4.6), (27, 4.6)], [3.2, 2.6, 2.2, 1.9, 1.6])
        tail(a, [(24.6, 4), (23.6, 8), (27, 10.4)], [1.6, 1.6, 1.2])
        shank(a, [(30, 18), (37, 21), (41, 17)], True)
        pads(a, 42, 16, 50, HIDE_FAR)
        hand(a, [(24, 24), (30, 29), (36, 30)], True)
        pail(a, 39, 37, -14, (36, 30))
        trowel(a, 10, 15, 172, True)
        hand(a, [(22, 19), (16, 16), (10, 15)])
        shank(a, [(30, 20), (36, 25), (41, 26)])
        pads(a, 42.4, 26, -10)
        denim(a, [(30, 18), (26, 20), (23, 22)], [5, 5.6, 4.8])
        muffler(a, [(17, 23), (22, 25), (27, 26)], [(27, 26), (30, 28), (30, 33)])
        gecko_head(a, 14.6, 32, SLIT_MAD, "open", 12)
    else:
        # 한 발이 미끄러지며 통이 엎어져 얼굴에 회반죽을 뒤집어쓴다
        tail(a, [(28, 15), (36, 13), (42, 9), (45, 4)], [3, 2.4, 1.8, 1])
        shank(a, [(28, 15), (33, 12), (31, 8)], True)
        grip(a, 31, HIDE)
        hand(a, [(20, 21), (13, 23), (7, 20)])
        pads(a, 6.4, 19, 130)
        hand(a, [(27, 21), (35, 22), (39, 19)])
        shank(a, [(23, 17), (15, 16), (13, 11)])
        pads(a, 12.6, 9, 100)
        denim(a, [(26, 16), (25, 19), (23, 22)], [5, 5.6, 4.8])
        gecko_head(a, 19.4, 33.6, SLIT_OUCH, "wave", -8, True)
        # 놓친 통에서 쏟아진 회반죽을 뒤집어쓴다
        a.limb([(37, 21.4), (32, 22.4), (26, 24)], [2.6, 2.2, 2], PLASTER, sep=INK, full=True, bias=0.1)
        pail(a, 41, 21.4, -72)
    plug(a, 3)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(8, 14), (6, 12)], [(6, 18), (3, 17)]])
    elif f == 3:
        streak(a, [[(19, 9), (15, 6), (10, 5)], [(44, 23), (46, 22)], [(38, 12), (42, 11)]], WHITE)
    elif f == 4:
        over(a, lambda c: trowel(c, 41.6, 31, 284))
        star(a, (20, 9), (4, 12))
    return a


def fallen(f: int) -> Big:
    """gecko+1. 등을 대고 나자빠져 버둥거린다. 회반죽 통은 뒷발에 끼었다"""
    a = Big(48, 48)

    def foot(pts: Sequence[Pt], deg: float, far: bool = False) -> None:
        shank(a, pts, far)
        pads(a, *pts[-1], deg, HIDE_FAR if far else HIDE)

    if f in (0, 1):
        k = f
        tail(a, [(33, 41), (40, 42.4), (44, 39), (44.6 - k, 34), (41 - k * 3, 32)], [3.4, 2.6, 2, 1.6, 1])
        foot([(33, 36), (39, 32), (42 - k * 2, 25 + k * 2)], 70 + k * 20, True)
        hand(a, [(21, 34), (23 - k, 28), (18 + k * 4, 24 - k)], True)
        pads(a, 18 + k * 4, 22 - k, 100 - k * 30, HIDE_FAR)
        trowel(a, 8 + k, 22 + k * 3, 110 - k * 34)
        hand(a, [(20, 34), (13 + k, 30), (8 + k, 23 + k * 3)])
        denim(a, [(34, 39.4), (28, 38.4), (21, 38)], [5, 6.2, 5.4])
        # 뒷발에 낀 통
        shank(a, [(32, 36), (30 - k, 29), (32 - k * 5, 24)])
        pail(a, 33 - k * 6, 17.4 + k * 0.6, 156 + k * 20)
        muffler(a, [(23, 32), (26, 37), (25, 42)])
        gecko_head(a, 13.4, 37, SLIT_SHUT if f else SLIT, "wave", -10 + k * 4)
    elif f == 2:
        # 몸을 공처럼 말아 반동을 준다
        tail(a, [(36, 41), (42, 42), (45, 37), (43, 32)], [3.4, 2.6, 2, 1.2])
        denim(a, [(35, 36.4), (31, 37.6), (25, 38)], [5.4, 6.4, 5.6])
        shank(a, [(36, 33), (35, 25), (28, 23)], True)
        pail(a, 23, 20.6, 112)
        muffler(a, [(26, 32), (29, 37), (28, 42)])
        gecko_head(a, 16, 37, SLIT_MAD, "grin", 6)
        foot([(35, 35), (36, 29), (33, 26)], 130)
        hand(a, [(30, 38), (36, 38), (39, 35)])
    elif f == 3:
        # 튕기듯 일어나며 통을 뒤집어쓴 발로 걷어찬다
        tail(a, [(37, 31), (41, 38), (45, 43)], [3.6, 2.8, 1.6])
        hand(a, [(30, 34), (35, 39), (33, 43)], True)
        denim(a, [(36, 27), (32, 28), (26, 32)], [5, 6.2, 5.4])
        foot([(36, 23), (40, 16), (43, 12)], 60, True)
        shank(a, [(33, 23), (26, 14), (17, 13)])
        pail(a, 9.4, 12, 84)
        muffler(a, [(20, 27), (25, 32), (26, 38)], [(26, 38), (29, 41), (33, 41)])
        gecko_head(a, 14.6, 33.6, SLIT_MAD, "open", -8)
        hand(a, [(29, 35), (30, 40), (26, 43)])
    else:
        # 대자로 뻗어 혀를 빼문다
        tail(a, [(35, 41), (41, 43), (45, 42)], [3.4, 2.4, 1.2])
        foot([(34, 38), (40, 34), (43, 28)], 60, True)
        hand(a, [(20, 34), (15, 29), (9, 26)])
        pads(a, 8, 25, 140)
        denim(a, [(34, 40), (28, 39.4), (22, 39)], [4.6, 5.6, 5])
        foot([(31, 36), (29, 29), (25, 24)], 120)
        muffler(a, [(24, 34), (27, 38), (26, 42)])
        gecko_head(a, 14, 37, SLIT_OUCH, "tongue", -14, True)
    plug(a, 3)
    a = finish(a, FOOT)
    if f == 0:
        streak(a, [[(4, 26), (3, 23)], [(46, 21), (45, 18)]])
    elif f == 1:
        streak(a, [[(21, 12), (19, 14)], [(44, 19), (46, 22)]])
    elif f == 2:
        streak(a, [[(3, 41), (1, 39)], [(4, 44), (1, 44)], [(44, 25), (46, 22)]])
    elif f == 3:
        streak(a, [[(20, 9), (28, 11), (32, 16)], [(3, 7), (1, 5)], [(2, 22), (0, 24)]])
    elif f == 4:
        over(a, lambda c: pail(c, 37, 12, 28))
        star(a, (8, 13), (17, 17), (27, 12))
    return a


# ================================================================ 빈대
BEAN = [RED[0], ROSE[0], ROSE[1], ROSE[2]]
BEAN_FAR = [LACQ[0], RED[0], ROSE[0]]
QUILT = [TEAL[0], TEAL[1], TEAL[2], TEAL[3]]
PILLOW = [IV[1], IV[2], IV[3], WHITE]
BED_C = {"k": INK, "w": WHITE, "l": ROSE[2], "L": ROSE[1], "r": RED[0], "p": ROSE[2], "b": BLUE[4]}

SNOOZE = [
    ".kkkk...kkkk.",
    "kllllk.kllllk",
    "kllllk.kllllk",
    "kkkkkk.kkkkkk",
    "kwkkwk.kwkkwk",
    ".kkkk...kkkk.",
]
SNOOZE_SHUT = [
    ".............",
    ".............",
    "k....k.k....k",
    "kk..kk.kk..kk",
    ".kkkk...kkkk.",
    ".............",
]
SNOOZE_YAWN = [
    "..kkk.....kkk..",
    ".kk.kk...kk.kk.",
    "kk...kk.kk...kk",
]


def bedroll(a: Big, x: float, y: float, rot: float = 0, r: float = 4.8, ln: float = 7) -> None:
    """둘둘 말아 끈으로 묶은 이불. 앞쪽 끝에 말린 결이 보인다"""
    a.pose(rot, (0, 0), (x, y))
    m = a.limb([(-ln, 0), (ln, 0)], [r, r], QUILT, sep=INK, full=True, bias=0.05)
    for u in (-1.5, 4.5):
        a.line([(u, -r), (u + 1, 0), (u, r)], BRASS[2], m)
    a.ell(-ln, 0, r * 0.86, r, [ROSE[1], IV[3], WHITE], sep=INK, full=True, bias=0.3)
    c = polar((-ln, 0), 20, 0)
    q = [polar(c, t, 0.4 + t / 360 * r * 0.36) for t in range(0, 720, 60)]
    a.line(q, RED[2])
    a.pose()


def cushion(a: Big, x: float, y: float, rot: float = 0, r: float = 3.8, ln: float = 5) -> None:
    """모난 끝에 수를 놓은 베개"""
    a.pose(rot, (0, 0), (x, y))
    a.limb([(-ln, 0), (ln, 0)], [r, r], PILLOW, sep=INK, full=True, bias=0.1)
    a.ell(-ln, 0, r * 0.8, r, [RED[1], RED[2]], sep=INK, full=True, bias=0.3)
    a.ell(-ln, 0, 1.5, 1.7, [BRASS[2], BRASS[3]], bias=0.3)
    a.pose()


def bean(a: Big, x: float, y: float, rx: float, ry: float, rot: float, eyes: Sequence[str], lips: str = "", sway: float = 0) -> None:
    """얼굴이 큼직하게 박힌 납작하고 둥근 몸. 엉덩이 쪽에 마디가 졌다"""
    a.pose(rot, (0, 0), (x, y))
    # 짧고 굵으면 돼지 귀로 보인다. 가늘고 길게 뻗고 끝만 뭉툭하다
    for s, d in ((-1, 122), (1, 66)):
        r = (s * 3.4 - rx * 0.2, -ry + 1)
        a.limb([r, polar(r, d + sway * 0.4, 7), polar(r, d - s * 22 + sway, 11.6)], [0.8, 0.7, 0.7], BEAN[1:], sep=INK, full=True)
        a.ell(*polar(r, d - s * 22 + sway, 12), 1.6, 1.5, BEAN[2:], sep=INK, full=True, bias=0.3)
    m = a.puff(a.shape([(0, -ry), (rx * 0.72, -ry * 0.72), (rx, ry * 0.1), (rx * 0.74, ry * 0.8), (0, ry), (-rx * 0.74, ry * 0.8), (-rx, ry * 0.1), (-rx * 0.72, -ry * 0.72)]), BEAN, 8, sep=INK, full=True, bias=0.14)
    # 엉덩이 쪽으로 겹쳐진 배마디
    for u in (0.44, 0.64, 0.83):
        w = a.wedge([(rx * u - 1.6, -ry), (rx * u + 0.8, -ry * 0.2), (rx * u + 0.4, ry * 0.4), (rx * u - 1.4, ry)], 0.7, 0.7) & m
        paint(a, w, BEAN[0])
        a.tone(np.roll(w, 1, 1) & m & ~w, BEAN, 1)
    fx, fy = a.at(-rx * 0.14, -ry * 0.22)
    lip = a.at(-rx * 0.14, ry * 0.26)
    a.pose()
    for u in (-6.6, 5.6):
        a.stamp(fx + u, fy + 3, [(0, 0), (1, 0)], RED[3])
    if lips == "yawn":
        q = a.ell(lip[0], lip[1], 5, 4.6, [RED[0]], sep=INK, full=True)
        a.ell(lip[0], lip[1] + 3, 3.4, 2, [ROSE[1], ROSE[2]], clip=q, bias=0.3)
        a.stamp(lip[0], lip[1] - 4, [(-3, 0), (-2, 0), (2, 0), (3, 0)], WHITE)
        fy -= 2.6
    elif lips == "kiss":
        # 빨대처럼 쭉 내민 입
        a.limb([(fx - 4, fy + 3.4), (fx - 8, fy + 4.4), (fx - 11.6, fy + 5)], [3.4, 2.2, 2], BEAN[1:], sep=INK, full=True, bias=0.2)
        a.ell(fx - 13, fy + 5, 2, 3.4, [RED[2], RED[3]], sep=ROSE[0], full=True, bias=0.3)
        a.ell(fx - 13.6, fy + 5, 0.9, 1.6, [RED[0]])
    elif lips == "wave":
        face(a, lip[0], lip[1] + 1, [".kk..kk.", "k..kk..k"], BED_C)
    elif lips != "none":
        face(a, lip[0], lip[1] + 0.6, ["kkkk"], BED_C)
    face(a, fx, fy, eyes, BED_C)


def nub(a: Big, pts: Sequence[Pt], far: bool = False, r: float = 1.6) -> None:
    n = len(pts)
    a.limb(pts, [r * 1.1] * (n - 1) + [r], BEAN_FAR if far else BEAN[:3], sep=INK, full=True, bias=0.12)


def bedbug(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f * 1.0
        bedroll(a, 28, 24.6 + b, 0, 4.4, 11.6)
        for x in (17, 32):
            nub(a, [(x, 41), (x, 43.4), (x - 2, 43.6)], r=1.8)
        nub(a, [(34, 32 + b), (40, 33 + b), (42.4, 37 + b)], True)
        bean(a, 26, 34.2 + b * 0.8, 13.4, 8.6 - b * 0.6, 0, SNOOZE_SHUT if f else SNOOZE, "", -20 * f)
        # 베개를 두 팔로 꼭 안았다
        cushion(a, 8.6, 36.4 + b * 0.5, 76, 4, 5.2)
        nub(a, [(18, 39), (13, 39.4), (8.4, 37.6 + b * 0.5)], r=1.6)
    elif f == 2:
        # 기지개를 켜며 늘어지게 하품한다
        bedroll(a, 30, 23, 14, 4.4, 11)
        for x in (20, 33):
            nub(a, [(x, 41), (x, 43.4), (x - 2, 43.6)], r=1.8)
        nub(a, [(35, 28), (41, 22), (40, 13)], True, 1.8)
        bean(a, 27, 32, 11.6, 11.6, 4, SNOOZE_YAWN, "yawn", 24)
        cushion(a, 9, 39, 70, 3.8, 4)
        nub(a, [(18, 37), (14, 38), (9, 36)], r=1.7)
        nub(a, [(18, 28), (12, 23), (12, 14)], r=1.8)
    elif f == 3:
        # 온몸으로 달라붙어 쪽 빤다
        cushion(a, 39, 41, -12, 3.2, 4)
        bedroll(a, 37, 17.6, 24, 4.2, 7)
        for q in ([(24, 22), (17, 15), (9, 16)], [(38, 24), (43, 24), (45.4, 28)], [(37, 34), (41, 36), (45, 34)]):
            nub(a, q, True)
        bean(a, 29.6, 27.6, 12.6, 9.4, -12, SNOOZE_SHUT, "kiss", 40)
        for q in ([(23, 35), (15, 39), (6, 37)], [(29, 36), (25, 42), (18, 43)]):
            nub(a, q, r=1.8)
    else:
        # 부침개처럼 납작해지고 베갯속이 터진다
        # 풀려 버린 이불
        a.limb([(24, 32), (32, 30), (39, 33), (43, 38), (45, 43)], [2, 2.2, 2.2, 2.2, 1.7], QUILT, sep=INK, full=True)
        a.ell(27, 31, 4.4, 4.4, QUILT, sep=INK, full=True)
        a.ell(27, 31, 2.8, 3, [IV[3], WHITE], sep=RED[2], full=True)
        a.stamp(27, 31, [(0, 0), (1, 0)], RED[2])
        for q in ([(12, 38), (7, 34), (4, 30)], [(36, 40), (41, 36), (41, 31)]):
            nub(a, q, True, 1.6)
        bean(a, 23.6, 38, 19, 6.4, 0, DOZE_OUCH, "none", 46)
        for x in (12, 34):
            nub(a, [(x, 42), (x - 2, 43.6)], False, 1.6)
    plug(a, 3)
    a = finish(a, FOOT)
    if f == 0:
        over(a, lambda c: c.ell(9, 27, 1.6, 1.6, [BLUE[4], WHITE], bias=0.3))
    elif f == 1:
        over(a, lambda c: c.ell(7, 25, 3, 3, [BLUE[3], BLUE[4], WHITE], bias=0.2))
    elif f == 2:
        over(a, lambda c: c.cv.dots([(36, 28), (36, 29), (37, 29)], BLUE[4]))
        streak(a, [[(7, 13), (5, 10)], [(12, 10), (12, 7)], [(41, 9), (42, 6)], [(45, 13), (46, 11)]])
    elif f == 3:
        streak(a, [[(8, 25), (6, 22)], [(7, 30), (4, 30)], [(43, 11), (46, 13)], [(39, 10), (43, 7)]])
    elif f == 4:
        over(a, lambda c: cushion(c, 9, 17, -28, 3.4, 4))
        over(a, lambda c: [c.limb([(x, y), (x + 3, y - 1), (x + 5, y + 1)], [0.7, 1.4, 0.6], [IV[3], WHITE]) for x, y in ((19, 11), (13, 26), (29, 18), (34, 11))])
    return a


# ================================================================ 돈벌레
JADE = [TEAL[0], TEAL[1], TEAL[2], TEAL[3]]
JADE_FAR = [NIGHT[1], TEAL[0], TEAL[1]]
POUCH = [RED[0], RED[1], RED[2], RED[3]]
CASH_C = {"k": INK, "w": WHITE, "y": BRASS[3], "r": RED[0], "l": TEAL[3], "p": ROSE[2]}

GREED = [
    ".kkk..kkk.",
    "klllkklllk",
    "kwkwkkwkwk",
    "kwkwkkwkwk",
    ".kkk..kkk.",
]
# 엽전을 셀 때는 눈도 엽전이 된다
GREED_CASH = [
    ".kkk..kkk.",
    "kyyykkyyyk",
    "kykykkykyk",
    "kyyykkyyyk",
    ".kkk..kkk.",
]
GREED_SHUT = [
    "..........",
    ".kkk..kkk.",
    "k...kk...k",
    "..........",
    "..........",
]
GREED_MAD = [
    "kk......kk",
    "kkkk..kkkk",
    "kwwkkkkwwk",
    "kwkwkkwkwk",
    ".kkk..kkk.",
]
GREED_OUCH = [
    ".lll..lll.",
    "lkllllllkl",
    "llkkllkkll",
    "lkllllllkl",
    ".lll..lll.",
]


def cash(a: Big, x: float, y: float, w: float = 2.8) -> None:
    """다리에 찬 엽전"""
    a.ell(x, y, w, 2.8, BRASS[1:], sep=INK, full=True, bias=0.12)
    a.stamp(x - 0.5, y - 0.5, [(0, 0), (1, 0), (0, 1), (1, 1)] if w > 2 else [(0, 0), (0, 1)], INK)


def stilt(a: Big, pts: Sequence[Pt], far: bool = False, coin: float | None = 0.45, w: float = 2.8) -> None:
    """무릎이 높이 솟은 긴 다리. coin은 아랫마디에서 엽전이 걸린 자리"""
    n = len(pts)
    a.limb(pts, [1.2] + [1] * (n - 2) + [0.8], JADE_FAR if far else JADE[1:], sep=INK, full=True, bias=0.1)
    if coin is not None:
        cash(a, *mix(pts[-2], pts[-1], coin), w)


def far_legs(a: Big, feet: Sequence[float], hip: float) -> None:
    """앞쪽 다리 사이로 보이는 먼 쪽 다리"""
    for x in feet:
        a.limb([(x + 1, hip), (x + 1.6, hip + 7), (x, 43.6)], [1.1, 1, 0.9], JADE[:3], sep=INK, full=True)


def whips(a: Big, *items: tuple[Sequence[Pt], float]) -> None:
    """꼬리 끝에서 채찍처럼 휘어 오른 맨 뒷다리. (점, 엽전이 꿰인 자리)"""
    for pts, k in items:
        a.limb(pts, [1.6, 1.3, 1, 0.7], JADE[1:], sep=INK, full=True, bias=0.1)
        s = spline(pts, 12)
        cash(a, *s[int(k * (len(s) - 1))])


def near_leg(a: Big, hip: Pt, knee: Pt, foot: Pt, coin: float) -> None:
    """몸 앞에서 땅을 디딘 다리. 끝에 작은 발이 있다"""
    a.limb([hip, knee, foot], [1.4, 1.3, 1.1], JADE[1:], sep=INK, full=True, bias=0.15)
    a.limb([foot, (foot[0] - 2, foot[1])], [1.1, 1.1], JADE[1:], sep=INK, full=True, bias=0.15)
    cash(a, *mix(knee, foot, coin))


def trunk(a: Big, pts: Sequence[Pt], r: Sequence[float]) -> np.ndarray:
    """세로줄이 진 긴 몸"""
    m = a.limb(pts, r, JADE, sep=INK, full=True, bias=0.05)
    s = spline([a.at(*p) for p in pts], 12)
    for i in range(5, len(s) - 3, 5):
        (x0, y0), (x1, y1) = s[i - 1], s[i + 1]
        n = math.hypot(x1 - x0, y1 - y0) or 1
        u = ((x1 - x0) / n, (y1 - y0) / n)
        a.line([(s[i][0] - u[1] * 5, s[i][1] + u[0] * 5), (s[i][0] + u[1] * 5, s[i][1] - u[0] * 5)], JADE[0], m)
    return m


def purse(a: Big, x: float, y: float, sway: float = 0) -> None:
    """붉은 복주머니"""
    a.puff(a.shape([(x - 2, y - 2), (x + 2, y - 2), (x + 4.6, y + 2.6), (x + 2.6 + sway, y + 6), (x - 2.6 + sway, y + 6), (x - 4.6, y + 2.6)]), POUCH, 4, sep=INK, full=True, bias=0.1)
    a.limb([(x - 2.4, y - 2.8), (x + 2.4, y - 2.8)], [1.5, 1.5], POUCH, sep=INK, full=True, bias=0.2)
    a.line([(x - 2, y - 1), (x + 2, y - 1)], BRASS[3])
    a.stamp(x, y + 2.4, [(0, 0), (-1, 1), (1, 1), (0, 2)], BRASS[3])


def cash_head(a: Big, x: float, y: float, eyes: Sequence[str], lips: str = "grin", sway: float = 0) -> None:
    for i, (d, ln) in enumerate(((152, 13), (108, 15))):
        q = [(x, y - 3), polar((x, y - 2), d - 34 + sway * 0.4, ln * 0.62), polar((x, y - 1), d + 6 + sway, ln)]
        a.limb(q, [0.8, 0.8, 0.7], JADE[1:], sep=INK, full=True)
    a.ell(x, y, 6.6, 6, JADE, sep=INK, full=True, bias=0.14)
    face(a, x - 1.2, y - 1.2, eyes, CASH_C)
    rows = {
        "grin": ["k.......k", "kkkkkkkkk", ".kwywwwk.", "..kkkkk.."],
        "yell": ["kkkkkkkkk", "kwwywwwwk", "krrrrrrrk", ".krppprk.", "..kkkkk.."],
        "wave": [".kk..kk.", "k..kk..k"],
    }[lips]
    face(a, x - 1.6, y + 4 + (lips == "yell"), rows, CASH_C)


def moneybug(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f * 1.0
        w = -4 * f
        whips(a, ([(36, 27 + b), (40, 20 + b), (38 + w * 0.4, 12 + b), (30 + w, 9 + b)], 0.8), ([(39, 28 + b), (44, 22 + b), (45 + w * 0.3, 16 + b), (42.6 + w * 0.4, 11 + b)], 0.62))
        far_legs(a, (16.6, 24, 32, 40), 28 + b)
        trunk(a, [(12, 27 + b), (21, 28.6 + b), (30, 29 + b), (40, 28 + b)], [4.8, 5.2, 4.8, 2.6])
        # 앞쪽 다리는 무릎을 치켜들고 벌려 디딘다. 엽전은 발찌처럼 높낮이를 달리해 찼다
        for i, (x, kx, fx) in enumerate(((17, 11.6, 11.6), (21.6, 19.4, 19.4), (35, 38, 36.4), (38, 44.4, 44))):
            near_leg(a, (x, 30.6 + b), (kx, 30.4 + b), (fx, 43.6), 0.68 if (i + f) % 2 else 0.4)
        purse(a, 28, 31 + b, f * 2)
        cash_head(a, 10, 23.4 + b, GREED_SHUT if f else GREED, "grin", -16 * f)
    elif f == 2:
        # 다리를 물결처럼 떨어 엽전을 짤랑거린다
        whips(a, ([(36, 26), (37, 18), (31, 12), (33, 4)], 0.7), ([(40, 28), (45, 21), (40, 14), (43, 7)], 0.62))
        far_legs(a, (25, 33, 40), 27)
        trunk(a, [(14, 26), (22, 29), (31, 26), (40, 28)], [4.4, 4.8, 4.4, 2.4])
        for x, kx, fx, k in ((23, 25, 20, 0.36), (36, 39, 35, 0.66), (39, 45, 43, 0.3)):
            near_leg(a, (x, 30), (kx, 33), (fx, 43.6), k)
        # 맨 앞의 다리로 엽전을 세어 본다
        stilt(a, [(18, 30), (13, 38), (5, 34)], False, 0.8)
        purse(a, 30, 29, -2)
        cash_head(a, 13, 22, GREED_CASH, "grin", 26)
    elif f == 3:
        # 윗몸을 세우고 앞다리를 우르르 뻗어 간질인다
        whips(a, ([(40, 30), (45, 24), (43, 16), (45, 10)], 0.62))
        far_legs(a, (29, 40), 30)
        trunk(a, [(26, 18), (27, 24), (32, 29), (41, 29.6)], [4.4, 4.8, 4.4, 2.4])
        for x, kx, fx in ((29, 25, 24), (40, 45, 43.6)):
            near_leg(a, (x, 31), (kx, 34), (fx, 43.6), 0.44)
        purse(a, 34, 31, 1)
        cash_head(a, 26, 13.4, GREED_MAD, "yell", -30)
        for q, k in (([(24, 23), (17, 22), (4.4, 15)], 0.6), ([(25, 28), (17, 31), (3.4, 26)], 0.5), ([(28, 33), (19, 40), (5, 37)], 0.6)):
            stilt(a, q, False, k)
    else:
        # 다리가 꼬여 매듭이 되고 엽전이 쏟아진다
        for q in ([(21, 39), (24, 31), (33, 25), (40, 20), (43, 23)], [(39, 39), (36, 31), (27, 25), (19, 21), (16, 24)], [(27, 39), (28, 31), (32, 24), (34, 16), (38, 14)], [(33, 39), (32, 31), (28, 24), (25, 16), (21, 15)]):
            stilt(a, q, False, None)
        # 한데 뒤엉킨 매듭
        a.ell(30, 27, 4.6, 3.8, JADE, sep=INK, full=True, bias=0.05)
        a.line([(27, 25), (30, 28), (34, 27)], JADE[0])
        a.line([(28, 29), (31, 25)], JADE[0])
        trunk(a, [(14, 34), (22, 40), (31, 40), (41, 39.6)], [4.4, 4.6, 4.2, 2.4])
        purse(a, 37, 38, 2)
        cash_head(a, 12.6, 33, GREED_OUCH, "wave", 40)
    plug(a, 3)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(27, 9), (25, 7)], [(27, 14), (24, 14)], [(38, 5), (39, 2)], [(4, 42), (2, 44)], [(2, 32), (1, 30)]], BRASS[3])
    elif f == 3:
        streak(a, [[(3, 11), (5, 9)], [(1, 20), (0, 18)], [(1, 31), (0, 29)], [(2, 41), (0, 42)]])
    elif f == 4:
        over(a, lambda c: [cash(c, x, y, w) for x, y, w in ((7, 14, 2.8), (15, 8, 1.6), (29, 8, 2.8), (43, 10, 1.6), (44, 31, 2.8))])
        streak(a, [[(12, 18), (11, 15)], [(23, 9), (22, 6)], [(36, 9), (37, 6)]], WHITE)
    return a


# ================================================================ 대들보 두꺼비
KW, KH, KFOOT = 160, 128, 125
COLS = (("idle", "breathe", "strike", "cast", "hurt"), ("idle", "breathe", "ready", "hurt", "burst"))
TOAD = [DIRT[1], DIRT[2], DIRT[3], DIRT[4], DIRT[5]]
TOAD_FAR = [DIRT[0], DIRT[1], DIRT[2], DIRT[3]]
WART = [FOX[0], FOX[1], FOX[2], FOX[3]]
PAUNCH = [PAPER[0], PAPER[1], PAPER[2], PAPER[3], IV[3]]
WOOD = [ROCK[0], ROCK[1], ROCK[2], ROCK[3], ROCK[4]]  # 두꺼비와 갈라 보이게 잿빛이 도는 묵은 나무
VEST = [NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4]]
MOSS = [LEAF[1], LEAF[2], LEAF[3], LEAF[4]]
GOO = [BRASS[1], BRASS[2], BRASS[3], P["fire"][4]]


def timber(a: Big, cx: float, cy: float, rot: float = 0) -> None:
    """어깨에 진 대들보. 위에는 부러진 서까래 토막이 얹혔고 양 끝은 뜯겨 나갔다"""
    a.pose(rot, (0, 0), (cx, cy))
    for x, r in ((-50, 6), (-22, 5.4), (27, 5.6), (55, 6)):
        a.limb([(x + 7, -13), (x, -12)], [r, r], WOOD, sep=INK, full=True)
        a.ell(x, -12, r * 0.9, r, [ROCK[4], DIRT[4], DIRT[5]], sep=INK, full=True, bias=0.2)
        a.ell(x, -12, r * 0.5, r * 0.55, [DIRT[3]])
        a.ell(x, -12, r * 0.24, r * 0.26, [DIRT[5]])
    pts = [(-70, -9), (71, -9), (66, -5), (74, -2), (68, 2), (73, 5), (67, 9), (-72, 9), (-67, 5), (-75, 2), (-68, -2), (-74, -5)]
    m = a.puff(a.shape(pts, False), WOOD, 9, sep=INK, full=True, bias=-0.02)
    # 윗면에 걸린 빛
    a.line([(-69, -8), (69, -8)], ROCK[5], m)
    a.line([(-66, -4), (66, -4)], ROCK[1], m)
    rng = np.random.default_rng(26)
    for _ in range(16):
        x, y, n = rng.uniform(-68, 50), rng.uniform(-1, 8), rng.uniform(8, 24)
        w = a.wedge([(x, y), (x + n * 0.5, y + 0.5), (x + n, y)], 0.6, 0.4) & m
        a.tone(w, WOOD, -1)
        a.tone(np.roll(w, 1, 0) & m & ~w, WOOD, 1)
    for x, y in ((-14, 3), (44, 2)):
        a.ell(x, y, 4.4, 2.8, [ROCK[1], ROCK[2]], clip=m)
        a.ell(x, y, 2, 1.2, [ROCK[0]], clip=m)
    # 띠쇠
    for x in (-61, 62):
        b = a.poly([(x - 3, -9.4), (x + 3, -9.4), (x + 3, 9), (x - 3, 9)], STEEL[1], sep=INK, full=True)
        a.line([(x - 2, -9), (x - 2, 9)], STEEL[3], b)
        a.px([(x, -5), (x, 5)], STEEL[4])
    # 이끼
    for x, r in ((-36, 4), (-30, 3), (8, 3.4), (14, 4.4), (20, 3)):
        a.ell(x, -9.4, r, 2.6, MOSS, sep=INK, full=True, bias=0.1)
    a.pose()


def cobweb(a: Big, x: float, y: float, sway: float = 0) -> None:
    """들보 끝에 걸린 거미줄"""
    tips = [(x - 10, y + 1), (x - 6 + sway * 0.5, y + 11), (x + sway, y + 17), (x + 5 + sway * 0.4, y + 9)]
    for t in tips:
        a.line([(x, y - 2), t], IV[2])
    for k in (0.5, 0.86):
        a.line([mix((x, y - 2), t, k) for t in tips], IV[1])


def warts(a: Big, m: np.ndarray, spots: Sequence[tuple[float, float, float]]) -> None:
    """등과 팔에 돋은 황토빛 혹"""
    for x, y, r in spots:
        a.ell(x, y, r, r * 0.9, [WART[0], WART[1], WART[2]], sep=LACQ[1], full=True, bias=0.14, clip=m)


def toad_hand(a: Big, x: float, y: float, deg: float, k: float = 1, spread: float = 24, far: bool = False) -> None:
    """마디 끝이 뭉툭한 네 손가락. deg는 손가락이 뻗은 쪽"""
    c = TOAD_FAR if far else TOAD
    for i in (0, 3, 1, 2):
        d = deg + (i - 1.5) * spread
        t = polar((x, y), d, 11 * k)
        a.limb([(x, y), mix((x, y), t, 0.6), t], [3.4 * k, 2.9 * k, 3.4 * k], c, sep=INK, full=True, bias=0.05)
    a.ell(x, y, 6.4 * k, 6 * k, c, sep=None, bias=0.06)


def toad_arm(a: Big, sh: Pt, el: Pt, hd: Pt, deg: float, k: float = 1, spread: float = 24, far: bool = False) -> None:
    c = TOAD_FAR if far else TOAD
    toad_hand(a, *hd, deg, k, spread, far)
    m = a.limb([el, mix(el, hd, 0.5), hd], [8, 7.4, 5.8], c, sep=INK, full=True, bias=0.04)
    m |= a.limb([sh, mix(sh, el, 0.5), el], [11, 10, 8.4], c, sep=INK, full=True, bias=0.04)
    if not far:
        p, q, r = mix(sh, el, 0.35), mix(sh, el, 0.8), mix(el, hd, 0.4)
        warts(a, m, [(p[0] - 1, p[1] - 3, 2.6), (q[0] + 3, q[1] - 1, 2), (r[0], r[1], 1.8)])


def toad_foot(a: Big, x: float, y: float, s: int) -> None:
    """물갈퀴 진 넓적한 발. 스물여섯 해를 서 있느라 이끼가 끼었다"""
    a.poly([(x + s * 4, y - 3), (x + s * 18, y + 2), (x + s * 14, y + 4.4), (x - s * 10, y + 4.4), (x - s * 8, y)], DIRT[2], sep=INK, full=True)
    for u, v in ((-10, 2.4), (-2, 3), (7, 3), (16, 1.6)):
        a.limb([(x, y - 3), (x + s * u * 0.7, y + 0.6), (x + s * u, y + v)], [4, 2.8, 2.5], TOAD, sep=INK, full=True, bias=0.05)
    a.ell(x, y - 3.6, 9, 5, TOAD, bias=0.05)
    for u, v, r in ((-5, -6, 3.4), (1, -7.4, 4), (7, -5.4, 3.2), (3, -3.6, 2.4)):
        a.ell(x + u, y + v, r, r * 0.72, MOSS, sep=LEAF[0], full=True, bias=0.1)
    # 이끼에서 돋은 새싹
    a.limb([(x + s * 3, y - 10), (x + s * 4, y - 14)], [0.7, 0.7], [LEAF[3]], sep=INK, full=True)
    a.ell(x + s * 5.6, y - 15, 2.2, 1.3, LEAF[3:], sep=INK, full=True)


def thigh(a: Big, x: float, y: float, s: int, rx: float = 17, ry: float = 13) -> None:
    m = a.ell(x, y, rx, ry, TOAD, rot=-s * 24, sep=INK, full=True, bias=0.02)
    warts(a, m, [(x + s * 7, y - 5, 2.8), (x + s * 11, y + 2, 2), (x + s * 2, y - 8, 2)])


def bulge(a: Big, x: float, y: float, s: int, mood: str) -> None:
    """머리 위로 불거진 눈"""
    r = 1.16 if mood == "wide" else 1
    a.ell(x, y, 10 * r, 9.4 * r, TOAD, sep=INK, full=True, bias=0.08)
    ex, ey = x - 1, y + 0.6
    if mood in ("tired", "grit", "wide"):
        m = a.ell(ex, ey, 7 * r, 6.4 * r, [IV[2], WHITE], sep=INK, full=True, bias=0.6)
        i = 2.6 if mood == "wide" else 3.8
        a.ell(ex - 1, ey + 0.8, i, i, [BRASS[1], BRASS[2], BRASS[3]], clip=m, sep=INK, full=True, bias=0.2)
        a.ell(ex - 1, ey + 0.8, i * 0.72, 1.3, [INK], clip=m)
        a.px([(ex - 3, ey - 1)], WHITE)
        if mood != "wide":
            # 무거운 눈꺼풀
            slope = s * (0.5 if mood == "grit" else -0.24)
            v = a.yy - a.at(ex, ey)[1] - (a.xx - a.at(ex, ey)[0]) * -slope
            paint(a, m & (v < -1.6), TOAD[2])
            paint(a, m & (v < -3.4), TOAD[3])
            paint(a, m & (v >= -1.6) & (v < -0.4), INK)
        for u, w in ((-5, 7.8), (0, 8.8), (4.6, 7.6)):
            a.px([(ex + u, ey + w * r)], DIRT[1])
    else:
        a.ell(ex, ey, 7, 6.4, TOAD[2:], sep=DIRT[1], full=True, bias=0.1)
        if mood == "shut":
            a.limb([(ex - 6, ey + 1), (ex, ey + 3.6), (ex + 6, ey + 1)], [0.9, 1, 0.9], [INK])
        elif mood == "bliss":
            a.limb([(ex - 5.6, ey + 2.4), (ex, ey - 2.2), (ex + 5.6, ey + 2.4)], [0.9, 1.1, 0.9], [INK])
        else:
            for v in (-3.4, 3.4):
                a.limb([(ex + s * 4.4, ey + v), (ex - s * 3.4, ey)], [1, 1], [INK])
    # 희끗한 눈썹
    lift = {"wide": -3, "bliss": -2, "tired": 0, "shut": 0}.get(mood, 1)
    drop = {"grit": -3.4, "hurt": 2, "wide": 2}.get(mood, 1.6)
    p = (x - s * 6, y - 8.6 * r + lift + (-drop if drop > 0 else -drop))
    a.limb([p, (x + s * 1, y - 10.4 * r + lift), (x + s * 9, y - 7 * r + lift + max(0, drop))], [1.8, 2.7, 1], IV, sep=INK, full=True, bias=0.15)


def toad_head(a: Big, x: float, y: float, rot: float, mood: str, lips: str = "shut", cheek: float = 0) -> None:
    """넓적한 머리. cheek은 볼이 부푼 정도"""
    a.pose(rot, (x, y))
    wide = lips == "open"
    if wide:
        a.puff(a.shape([(x - 29, y + 2), (x + 29, y + 2), (x + 25, y + 20), (x + 10, y + 32), (x - 12, y + 33), (x - 27, y + 21)]), PAUNCH, 9, sep=INK, full=True)
        m = a.puff(a.shape([(x - 27, y + 3), (x + 26, y + 3), (x + 21, y + 17), (x + 7, y + 26), (x - 12, y + 27), (x - 24, y + 17)]), [LACQ[0], RED[0], RED[1]], 9, sep=INK, full=True, bias=-0.1)
        a.ell(x - 3, y + 23, 15, 7, [ROSE[0], ROSE[1], ROSE[2]], clip=m, sep=RED[0], full=True, bias=0.1)
    skull = a.shape([(x - 32, y + 2), (x - 26, y - 9), (x - 10, y - 13), (x + 10, y - 13), (x + 26, y - 9), (x + 33, y + 2), (x + 28, y + (5 if wide else 13)), (x + 10, y + (4 if wide else 19)), (x - 12, y + (4 if wide else 19)), (x - 29, y + (6 if wide else 13))])
    a.puff(skull, TOAD, 11, sep=INK, full=True, bias=0.05)
    # 등에서 이어지는 짙은 얼룩
    for u, v, rx, ry in ((0, -10, 6, 3), (24, -3, 4, 3), (-24, -3, 3.6, 2.6)):
        px, py = a.at(x + u, y + v)
        a.tone((np.hypot((a.xx - px) / rx, (a.yy - py) / ry) < 1) & skull, TOAD, -1)
    if not wide:
        q = {
            "shut": [(-31, 4), (-22, 7), (-8, 9.4), (6, 9.4), (21, 7), (31, 3)],
            "press": [(-31, 6), (-24, 5), (-18, 8), (-11, 6), (-4, 9), (3, 6.4), (10, 9), (17, 6), (24, 7.6), (31, 4)],
            "smile": [(-32, 2), (-24, 9), (-8, 13), (8, 13), (24, 8), (32, 1)],
        }[lips]
        dx, dy = a.xx - x, a.yy - y
        c, s = math.cos(a.ang), math.sin(a.ang)
        lx, ly = dx * c + dy * s, dy * c - dx * s
        s_ = spline([(u, v) for u, v in q], 12)
        chin = skull & (ly > np.interp(lx, s_[:, 0], s_[:, 1]))
        a.puff(chin, PAUNCH[:4], 6, bias=0.05)
        a.limb([(x + u, y + v) for u, v in q], [1.1] * len(q), [INK], clip=skull)
        for u in (-1, 1):
            e = q[0] if u < 0 else q[-1]
            a.limb([(x + e[0] - u * 1.4, y + e[1] - 3), (x + e[0] - u * 1.6, y + e[1] + 3.6)], [0.9, 0.9], [INK], clip=skull)
    if cheek:
        for u in (-1, 1):
            g = a.ell(x + u * 27, y + 9, 9 + cheek * 5, 8 + cheek * 4, [DIRT[3], DIRT[4], DIRT[5], PAPER[3]], sep=INK, full=True, bias=0.05)
            a.ell(x + u * 28, y + 10, 5 + cheek * 2, 3.4 + cheek, [ROSE[1], ROSE[2]], clip=g, bias=0.3)
    a.stamp(x - 7, y - 2, [(0, 0), (1, 0), (5, 0), (6, 0)], DIRT[0])
    warts(a, skull, [(x + 4, y - 6, 2.4), (x - 1, y - 9, 1.8), (x + 23, y - 1, 2.6), (x + 28, y + 3, 1.8), (x - 25, y - 1, 2.2), (x - 14, y + 1.6, 1.6)])
    a.pose()
    for u, s in ((-16, -1), (14, 1)):
        a.pose(rot, (x, y))
        p = a.at(x + u, y - 13)
        a.pose()
        bulge(a, p[0], p[1], s, mood)


def patch(a: Big, x: float, y: float, c: Ramp, w: float = 4.4, rot: float = 0) -> None:
    """기운 자국"""
    a.pose(rot, (x, y))
    m = a.poly([(x - w, y - w), (x + w, y - w), (x + w, y + w), (x - w, y + w)], c[1], sep=INK, full=True)
    a.line([(x - w, y - w), (x + w, y - w)], c[2], m)
    for u in (-0.6, 0.6):
        a.px([(x + u * w, y - w + 1), (x + u * w, y + w - 1), (x - w + 1, y + u * w), (x + w - 1, y + u * w)], IV[3])
    a.pose()


def lapel(a: Big, pts: Sequence[Pt], edge: Sequence[Pt], loops: Sequence[Pt], s: int) -> np.ndarray:
    """낡은 조끼의 한쪽 자락. edge는 앞섶, loops는 단추 자리, s는 단추가 앞섶에서 물러난 쪽"""
    m = a.puff(a.shape(pts), VEST, 10, sep=INK, full=True, bias=0.08)
    a.limb(edge, [1.3] * len(edge), [IV[2], IV[3]], sep=INK, bias=0.3)
    for x, y in loops:
        a.ell(x + s * 5, y, 2.4, 2.4, BRASS[1:], sep=INK, full=True, bias=0.2)
    return m


def trunk_small(a: Big, dy: float = 0) -> None:
    """홀쭉할 때의 몸통과 조끼"""
    y = dy
    a.puff(a.shape([(80, 56 + y), (106, 60 + y), (117, 82 + y), (119, 104), (104, 119), (80, 121), (56, 119), (41, 104), (43, 82 + y), (54, 60 + y)]), TOAD, 14, sep=INK, full=True)
    m = a.puff(a.shape([(79, 60 + y), (98, 66 + y), (111, 86 + y), (111, 106), (98, 117), (79, 119), (60, 117), (47, 106), (47, 86 + y), (60, 66 + y)]), PAUNCH, 18, sep=INK, full=True, bias=0.05)
    for v in (95, 105):
        a.fold([(52, v - 4 + y), (79, v + 3 + y), (106, v - 4 + y)], m, PAUNCH, 1)
    a.limb([(76.6, 110 + y * 0.5), (79, 111.6 + y * 0.5), (81.4, 110 + y * 0.5)], [0.8] * 3, [DIRT[1]])
    # 배에 밀려 아래로 벌어진 앞섶
    l = lapel(a, [(46, 58 + y), (64, 60 + y), (64, 74 + y), (57, 90 + y), (47, 108), (39, 106), (35, 90 + y), (37, 72 + y)], [(66, 62 + y), (64.4, 75 + y), (57.6, 90 + y), (48.6, 107)], [(62, 78 + y), (54, 93 + y)], -1)
    r = lapel(a, [(114, 58 + y), (95, 60 + y), (95, 74 + y), (102, 90 + y), (112, 108), (121, 106), (125, 90 + y), (123, 72 + y)], [(93, 62 + y), (94.6, 75 + y), (101.4, 90 + y), (110.4, 107)], [(97, 78 + y), (105, 93 + y)], 1)
    a.fold([(46, 66 + y), (43, 84 + y), (43, 104)], l, VEST, 1.1)
    a.fold([(113, 66 + y), (117, 84 + y), (117, 104)], r, VEST, 1.1)
    patch(a, 114, 79 + y, RED, 4, 8)


def trunk_big(a: Big, dy: float = 0, k: float = 1, dent: float = 0) -> None:
    """산만큼 부푼 배. 조끼는 양옆으로 밀려났다. k는 부푼 정도"""
    y = dy
    rx, ry = 51 * k, 36 * k
    cy = 121 - ry + y * 0.3
    a.puff(a.shape([(80, 52 + y), (104, 56 + y), (122, 74 + y), (128, 104), (112, 121), (48, 121), (32, 104), (38, 74 + y), (56, 56 + y)]), TOAD, 14, sep=INK, full=True)
    for s in (-1, 1):
        lapel(a, [(80 + s * 24, 56 + y), (80 + s * 40, 60 + y), (80 + s * 55 * k, 82 + y), (80 + s * 57 * k, 104), (80 + s * 48, 112), (80 + s * 36, 76 + y)], [(80 + s * 57 * k, 104), (80 + s * 48, 112)], [], s)
    m = a.puff(a.shape([(79, cy - ry), (79 + rx * 0.66, cy - ry * 0.76), (79 + rx, cy + dent), (79 + rx * 0.78, cy + ry * 0.74), (79, cy + ry), (79 - rx * 0.78, cy + ry * 0.74), (79 - rx + dent * 1.4, cy - dent), (79 - rx * 0.66, cy - ry * 0.76)]), PAUNCH, 30, sep=INK, full=True, bias=0.04)
    # 팽팽하게 당겨진 윤기와 살이 튼 자국
    a.limb([(79 - rx * 0.62, cy - ry * 0.3), (79 - rx * 0.48, cy - ry * 0.56), (79 - rx * 0.22, cy - ry * 0.74)], [1.4, 2.6, 1.2], [WHITE], clip=m)
    a.limb([(79 - rx * 0.7, cy - ry * 0.02), (79 - rx * 0.69, cy + ry * 0.08)], [1.4, 1.2], [WHITE], clip=m)
    for u, v in ((0.62, 0.36), (0.74, 0.12), (-0.6, 0.5), (0.46, 0.6)):
        a.tone(a.wedge([(79 + rx * u, cy + ry * v - 5), (79 + rx * (u + 0.03), cy + ry * v), (79 + rx * u, cy + ry * v + 5)], 0.8) & m, PAUNCH, -1)
    a.limb([(78, cy + ry * 0.42), (81, cy + ry * 0.42)], [1.6, 1.6], [PAPER[0]], clip=m)
    a.limb([(76, cy + ry * 0.36), (79.6, cy + ry * 0.5), (83, cy + ry * 0.36)], [0.7] * 3, [DIRT[1]], clip=m)


def drops(a: Big, *spots: tuple[int, int]) -> None:
    """땀방울"""
    for x, y in spots:
        a.cv.grid(x, y, ["..k..", ".kbk.", "kbwbk", "kbbbk", ".kkk."], {"k": INK, "b": BLUE[4], "w": WHITE})


def crumbs(a: Big, pts: Sequence[tuple[int, int]]) -> None:
    """들보에서 떨어지는 부스러기"""
    for i, (x, y) in enumerate(pts):
        a.cv.grid(x, y, [[".kk.", "kcdk", "kddk", ".kk."], [".k.", "kck", ".k."]][i % 2], {"k": INK, "c": ROCK[5], "d": ROCK[3]})


def puffs(a: Big, items: Sequence[tuple[float, float, float]], c: Ramp = (IV[1], IV[2], IV[3])) -> None:
    def draw(b: Big) -> None:
        for x, y, r in items:
            b.ell(x, y, r, r * 0.84, c, sep=INK, full=True, bias=0.05)
        px = np.array(b.cv.im)
        px[KFOOT:] = px[:, 0] = px[:, -1] = 0
        b.cv.im = Image.fromarray(px, "RGBA")
    over(a, draw)


def goo(a: Big) -> None:
    """입에서 쏟아져 바닥으로 흐르는 누런 물과 스물여섯 해 동안 삼킨 살림"""
    # 입안에서 시작해 아랫입술을 넘고, 바닥에 닿으면 물결로 퍼진다
    m = a.shape([(101, 56), (100, 63), (92, 72), (80, 77), (66, 79), (57, 86), (50, 97), (46, 108), (48, 115), (24, 116), (15, 112), (17, 100), (24, 86), (36, 74), (50, 66), (70, 65), (88, 61)], n=6)
    # 가장자리가 매끈하면 바나나로 보인다. 덩어리와 방울을 붙여 울퉁불퉁하게 흘린다
    for x, y, r in ((9, 119, 7), (22, 117, 9), (36, 118, 8), (49, 119, 7), (60, 121, 4.6), (43, 70, 5), (30, 80, 4.6), (19, 93, 4.4), (15, 106, 5), (60, 83, 4.4), (52, 94, 4), (49, 105, 4.6)):
        m |= np.hypot(a.xx - x, (a.yy - y) * 1.1) < r
    # 옆으로 새는 가는 줄기
    m |= along(a, [(74, 77), (68, 86), (65, 97), (66, 103)], [3.4, 2.4, 2, 3.2])[0]
    a.puff(m, GOO, 7, sep=INK, full=True, bias=0.1)
    for q, d in (([(92, 65), (62, 71), (39, 88), (30, 112)], -1), ([(70, 69), (46, 75), (30, 92), (22, 112)], 1), ([(62, 76), (48, 86), (41, 100), (38, 114)], 1)):
        a.tone(a.wedge(q, 1.3, 0.8) & m, GOO, d)
    for x, y, r in ((9, 117, 3), (33, 113, 3.4), (49, 117, 2.8), (24, 102, 2.4), (45, 92, 2.2), (37, 79, 2)):
        a.ell(x, y, r, r, [GOO[2], GOO[3], WHITE], sep=GOO[0], full=True, bias=0.1)


def trinkets(a: Big) -> None:
    """흰 고무신, 숟가락, 엽전"""
    a.pose(-34, (0, 0), (33, 91))
    a.puff(a.shape([(-9, 0), (-4, 3.4), (6, 3.4), (8, -1), (6, -4), (-1, -1.4), (-6, -3.4), (-10, -3)]), IV, 4, sep=INK, full=True, bias=0.2)
    a.pose()
    a.limb([(8, 102), (13, 113)], [0.8, 0.8], STEEL[2:], sep=INK, full=True)
    a.ell(6.6, 98.6, 2.8, 4, STEEL[2:], rot=-24, sep=INK, full=True, bias=0.2)
    for x, y in ((16, 80), (9, 88)):
        a.ell(x, y, 2.4, 2.4, GOO[1:], sep=INK, full=True, bias=0.2)
    a.ell(23, 70, 3.8, 3.8, STEEL[1:], sep=INK, full=True, bias=0.1)
    a.stamp(23, 70, [(-1, -1), (0, -1), (-1, 0), (0, 0)], INK)


def kfinish(a: Big) -> Big:
    plug(a, 6)
    return finish(a, KFOOT)


def beamtoad(name: str) -> Big:
    a = Big(KW, KH)
    b = 1.6 if name == "breathe" else 0
    if name in ("idle", "breathe"):
        timber(a, 80, 23 + b)
        cobweb(a, 150, 34 + b, -3 if b else 2)
        # 소매 없는 조끼라 팔을 먼저 그리고 조끼로 어깨를 덮는다
        toad_arm(a, (49, 68 + b), (25, 60 + b), (31, 36 + b), 88, spread=20)
        toad_arm(a, (111, 68 + b), (136, 60 + b), (129, 36 + b), 92, spread=20)
        trunk_small(a, b)
        for s in (-1, 1):
            thigh(a, 80 + s * 39, 107, s, 15, 11.6)
            toad_foot(a, 80 + s * 45, 119, s)
        toad_head(a, 78, 50 + b, 0, "shut" if b else "tired", "press" if b else "shut")
    elif name == "strike":
        # 한 손으로 들보를 받친 채 다른 손바닥으로 내리누른다
        timber(a, 80, 28, -5.4)
        cobweb(a, 149, 32, 7)
        toad_arm(a, (111, 69), (135, 59), (128, 35), 86, spread=20)
        trunk_small(a, 2)
        for s, x in ((-1, 58), (1, 128)):
            thigh(a, 80 + s * 37, 107, s, 15, 11.6)
            toad_foot(a, x, 119, s)
        # 물갈퀴까지 활짝 편 손바닥이 바닥을 짓누른다
        a.poly([(20, 106), (4, 118), (12, 124), (27, 124), (41, 118)], DIRT[2], sep=INK, full=True)
        for t in ((5, 117), (40, 117.6), (13, 121.4), (28, 121.6)):
            a.limb([(20, 109), mix((20, 109), t, 0.6), t], [4.4, 3, 4], TOAD, sep=INK, full=True, bias=0.05)
        a.ell(20, 109, 11, 7.4, TOAD, bias=0.08)
        m = a.limb([(14, 74), (13, 90), (18, 106)], [9, 8, 7.4], TOAD, sep=INK, full=True, bias=0.04)
        a.ell(20, 108, 9, 5, TOAD, bias=0.08)
        # 어깨는 조끼의 진동에서 끊고 턱 밑으로 넣는다. 턱 앞으로 나오면 팔이 코끼리 코로 보인다
        m |= a.limb([(50, 80), (33, 71), (15, 73)], [11, 10.6, 9.4], TOAD, sep=INK, full=True, bias=0.04, clip=a.xx < 45 - (a.yy - 80) * 0.2)
        warts(a, m, [(35, 69, 2.6), (22, 67, 2.2), (13, 86, 2.2)])
        toad_head(a, 72, 54, -9, "grit", "press")
    elif name == "cast":
        timber(a, 82, 24, 2.4)
        cobweb(a, 151, 38, -5)
        toad_arm(a, (50, 68), (26, 57), (32, 34), 92, spread=20)
        toad_arm(a, (112, 68), (138, 61), (131, 38), 92, spread=20)
        trunk_small(a, 3)
        for s in (-1, 1):
            thigh(a, 80 + s * 39, 107, s, 15, 11.6)
            toad_foot(a, 80 + s * 45 + 4, 119, s)
        toad_head(a, 76, 51, -8, "hurt", "open")
        goo(a)
    elif name == "hurt":
        timber(a, 80, 29, 5)
        cobweb(a, 148, 45, -7)
        toad_arm(a, (112, 74), (137, 69), (129, 46), 96, spread=20)
        toad_arm(a, (48, 74), (28, 66), (14, 50), 122, 1, 32)
        trunk_small(a, 6)
        for s in (-1, 1):
            thigh(a, 80 + s * 41, 108, s, 15, 11.6)
            toad_foot(a, 80 + s * 48, 119, s)
        toad_head(a, 82, 60, 9, "hurt", "press", 0.2)
    a = kfinish(a)
    if name == "breathe":
        drops(a, (38, 44))
        crumbs(a, [(56, 38), (108, 42)])
    elif name == "strike":
        streak(a, [[(3, 66), (2, 84)], [(7, 56), (4, 62)], [(29, 84), (29, 95)]])
        puffs(a, [(4, 109, 3.4), (8, 103, 2), (47, 121, 3)])
        crumbs(a, [(60, 42), (100, 36), (40, 48)])
    elif name == "cast":
        over(a, trinkets)
    elif name == "hurt":
        crumbs(a, [(36, 36), (60, 38), (30, 78), (116, 62), (146, 70)])
        star(a, (52, 36), (112, 40))
        drops(a, (20, 74), (124, 74))
    return a


def swollen(name: str) -> Big:
    """둘째 줄. 받은 것을 모두 삼켜 배가 산만큼 부풀었다"""
    a = Big(KW, KH)
    b = 1.6 if name == "breathe" else 0
    if name in ("idle", "breathe"):
        timber(a, 80, 21 + b)
        cobweb(a, 150, 32 + b, -3 if b else 2)
        toad_foot(a, 28, 119, -1)
        toad_foot(a, 132, 119, 1)
        toad_arm(a, (44, 64 + b), (20, 58 + b), (28, 34 + b), 88, spread=20)
        toad_arm(a, (116, 64 + b), (141, 58 + b), (133, 34 + b), 92, spread=20)
        trunk_big(a, b, 1.03 if b else 1)
        toad_head(a, 78, 45 + b, 0, "shut" if b else "grit", "press", 0.2 if b else 0)
    elif name == "ready":
        # 볼까지 차오른 것을 한 손으로 틀어막는다
        timber(a, 80, 23, 2.4)
        cobweb(a, 150, 37, 5)
        toad_foot(a, 27, 119, -1)
        toad_foot(a, 133, 119, 1)
        toad_arm(a, (116, 64), (143, 60), (134, 38), 94, spread=20)
        trunk_big(a, -1, 1.09)
        toad_head(a, 78, 44, 0, "wide", "press", 1.2)
        toad_arm(a, (38, 72), (28, 86), (62, 58), 24, 1.15, 26)
    elif name == "hurt":
        timber(a, 80, 26, -4.4)
        cobweb(a, 149, 31, 7)
        toad_foot(a, 28, 119, -1)
        toad_foot(a, 134, 119, 1)
        toad_arm(a, (116, 66), (142, 56), (133, 30), 88, spread=20)
        trunk_big(a, 3, 1, 9)
        toad_head(a, 84, 49, 8, "hurt", "press", 0.8)
        toad_arm(a, (44, 66), (25, 62), (15, 47), 118, 1, 30)
    else:
        # 바람 빠진 자루처럼 납작하게 퍼졌다
        for s, x in ((-1, 22), (1, 142)):
            toad_foot(a, x, 119, s)
        m = a.puff(a.shape([(24, 112), (40, 98), (74, 92), (112, 93), (138, 102), (147, 116), (136, 124), (80, 125), (28, 124)]), TOAD, 13, sep=INK, full=True)
        warts(a, m, [(126, 102, 3), (134, 108, 2.4), (118, 97, 2.4)])
        v = a.puff(a.shape([(88, 90), (112, 92), (130, 102), (134, 116), (120, 121), (100, 112), (86, 106)]), VEST, 9, sep=INK, full=True, bias=0.08)
        for q in ([(104, 94), (112, 106), (118, 120)], [(94, 92), (98, 102), (104, 112)]):
            a.fold(q, v, VEST, 1.1)
        patch(a, 121, 109, RED, 4, 18)
        # 주름만 남은 뱃가죽
        w = a.puff(a.shape([(44, 118), (62, 108), (90, 108), (116, 113), (134, 120), (126, 126), (60, 126), (42, 125)]), PAUNCH, 8, sep=INK, full=True)
        for x in (84, 94, 104, 114, 124):
            a.fold([(x - 3, 107), (x + 3, 116), (x, 126)], w, PAUNCH, 1.2)
        timber(a, 83, 82, 4)
        cobweb(a, 153, 95, 0)
        # 들보 위로 힘없이 걸친 팔
        a.limb([(104, 104), (112, 92), (112, 78)], [8, 7, 6], TOAD, sep=INK, full=True)
        for u in (-6, -2, 2.4, 6):
            a.limb([(112, 76), (112 + u, 74), (112 + u * 1.3, 81)], [3, 2.6, 2.6], TOAD, sep=INK, full=True, bias=0.05)
        toad_head(a, 50, 105, 3, "bliss", "smile")
        # 빼문 혀가 바닥까지 늘어진다
        t = a.limb([(34, 115), (24, 115), (15, 119)], [4, 4.6, 4.4], [ROSE[0], ROSE[1], ROSE[2]], sep=INK, full=True, bias=0.1)
        a.line([(33, 115), (24, 115), (17, 118)], ROSE[0], t)
    a = kfinish(a)
    if name == "idle":
        drops(a, (118, 44))
    elif name == "breathe":
        drops(a, (118, 48), (34, 52))
        crumbs(a, [(56, 36), (108, 40)])
    elif name == "ready":
        drops(a, (112, 26), (120, 40), (36, 40), (44, 26))
        streak(a, [[(12, 76), (9, 90)], [(148, 80), (151, 94)], [(16, 100), (15, 106)]])
    elif name == "hurt":
        crumbs(a, [(40, 40), (62, 38), (24, 82), (120, 46)])
        star(a, (22, 76), (56, 34), (114, 36))
        streak(a, [[(16, 88), (11, 92)], [(15, 96), (9, 98)]])
    elif name == "burst":
        puffs(a, [(9, 100, 5), (5, 91, 3.4), (13, 88, 2.4)])
        crumbs(a, [(30, 60), (70, 56), (120, 62)])
    return a


# ================================================================ 노리개
def charm() -> Cv:
    """두꺼비 배. 배가 볼록한 옥 두꺼비. 24x24"""
    a = Big(24, 24)
    for s in (-1, 1):
        a.ell(11.5 + s * 7.6, 18, 3.6, 3, TEAL, sep=INK, full=True)
        a.ell(11.5 + s * 5, 5.6, 3, 2.8, TEAL, sep=INK, full=True, bias=0.1)
    a.puff(a.shape([(11.5, 4), (19, 6), (20.4, 14), (17, 20.6), (6, 20.6), (2.6, 14), (4, 6)]), TEAL, 6, sep=INK, full=True, bias=0.05)
    a.ell(11.5, 15.6, 6.4, 5.6, [TEAL[2], TEAL[3], P["heal"][3], WHITE], sep=TEAL[0], full=True, bias=0.05)
    for s in (-1, 1):
        a.ell(11.5 + s * 5, 5.6, 1.4, 1.5, [BRASS[3]], sep=INK, full=True)
    a.line([(5, 9), (8, 10.4), (15, 10.4), (18, 9)], INK)
    a.stamp(9, 13, [(0, 0), (-1, 1), (-1, 2)], WHITE)
    # 붉은 끈
    a.limb([(11.5, 3.4), (11.5, 1.6)], [1.4, 1.2], RED[1:], sep=INK, full=True)
    return a.outline().cv


# ================================================================ 저장
MOBS: dict[str, Callable[[int], Big]] = {
    "dustbug": dustbug, "dustbug+1": heap, "gecko": gecko, "gecko+1": fallen, "bedbug": bedbug, "moneybug": moneybug,
}


# 땅과 발 사이로 허용하는 간격. 매달린 몹은 칸마다 떠 있다
AIR: dict[str, dict[int, tuple[int, int]]] = {"gecko": {f: (1, 10) for f in range(5)}, "bedbug": {3: (0, 3)}}


def inspect_king(name: str, cv: Cv) -> None:
    """반투명, 잘림, 발바닥 높이를 본다"""
    px = np.array(cv.im)
    assert set(np.unique(px[:, :, 3])) <= {0, 255}, f"{name}: 반투명 픽셀"
    edge = np.concatenate([px[0], px[-1], px[:, 0], px[:, -1]])
    cut = (edge[:, 3] > 0) & (edge != rgba(INK)).any(-1)
    assert not cut.any(), f"{name}: 가장자리 잘림 {int(cut.sum())}px"
    low = int(np.nonzero(px[:, :, 3])[0].max())
    assert low == KFOOT, f"{name}: 발바닥 y={low}, 기대 {KFOOT}"


def show(out: Path, small: Image.Image, big: Image.Image, icon: Image.Image) -> None:
    """어두운 바탕과 밝은 바탕, 1배, 검은 윤곽을 한 장에 모은다"""
    dark, light = "#30281f", "#606c3c"
    page = Image.new("RGBA", (1600, 864 + 1024 + 300), rgba(dark))

    def put(im: Image.Image, x: int, y: int, k: int, bg: str) -> None:
        cell = Image.new("RGBA", im.size, rgba(bg))
        cell.alpha_composite(im)
        page.paste(cell.resize((im.width * k, im.height * k), Image.Resampling.NEAREST), (x, y))

    def black(im: Image.Image) -> Image.Image:
        px = np.array(im)
        px[px[:, :, 3] > 0] = rgba(INK)
        return Image.fromarray(px, "RGBA")

    # 게임이 그려 줄 막대를 흉내 낸다
    hung = Image.new("RGBA", small.size, (0, 0, 0, 0))
    row = list(MOBS).index("gecko") * 48
    for i in range(5):
        hung.paste(rgba(DIRT[1]), (i * 48 + 11, row + 2, i * 48 + 37, row + 8))
    hung.alpha_composite(small)
    put(hung, 0, 0, 3, dark)
    put(hung, 730, 0, 3, light)
    put(icon, 1460, 10, 5, dark)
    put(icon, 1460, 140, 5, light)
    put(big, 0, 864, 2, dark)
    put(big, 0, 1376, 2, light)
    put(hung, 0, 1896, 1, dark)
    put(hung, 250, 1896, 1, light)
    put(black(small), 500, 1896, 1, light)
    put(big, 760, 1896, 1, dark)
    out.mkdir(parents=True, exist_ok=True)
    page.convert("RGB").save(out / "oldhouse_all.png")
    preview(hung, out / "mobs_dark.png", 4, dark, (48, 48))
    preview(hung, out / "mobs_light.png", 4, light)
    preview(big, out / "king_dark.png", 2, dark, (KW, KH))


def main() -> None:
    rows = {n: [draw(f).cv for f in range(5)] for n, draw in MOBS.items()}
    small = sheet(list(rows.values()), 48, 48)
    kings = [[beamtoad(n).cv for n in COLS[0]], [swollen(n).cv for n in COLS[1]]]
    big, icon = sheet(kings, KW, KH), charm().im
    if "--preview" in sys.argv:
        show(Path(sys.argv[sys.argv.index("--preview") + 1]), small, big, icon)
    for n, row in rows.items():
        check(n, sheet([row], 48, 48), air=AIR.get(n, (0, 0)))
    for cols, row in zip(COLS, kings):
        for n, cv in zip(cols, row):
            inspect_king(f"beamtoad {n}", cv)
    for n, im in (("boss_beamtoad", big), ("charm", icon)):
        assert not off_palette(im), f"{n}: 팔레트 밖 색 {off_palette(im)}"
    top = int(np.nonzero(np.array(kings[0][0].im)[:, :, 3])[0].min())
    save(small, "mobs_oldhouse.png", {"fw": 48, "fh": 48, "rows": list(MOBS)})
    save(big, "boss_beamtoad.png", {
        "fw": KW, "fh": KH, "ox": 80, "oy": KFOOT + 1, "tall": KFOOT + 1 - top,
        "rows": [{c: i for i, c in enumerate(cols)} for cols in COLS],
    })


if __name__ == "__main__":
    main()
