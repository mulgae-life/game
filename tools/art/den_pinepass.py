"""곁 사냥터 "솔바위 고개": 송충이, 솔방울, 청설모, 딱따구리와 뿔장군, 투구뿔 노리개.

실행: python3 tools/art/den_pinepass.py [--preview 폴더]
결과: public/assets/mobs_pinepass.png/json(48x48, 다섯 칸씩 한 줄에 한 종),
      public/assets/boss_hornking.png/json(첫 줄은 선 모습 여섯 칸, 둘째 줄은 뒤집힌 모습 세 칸)
몹의 칸은 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

from boss_kit import Big, finish, polar
from den_chestnut import local
from den_deerwood import Wide
from mob_kit import WHITE, Pt, Ramp, along, check, face, paint, spline
from pix import INK, PAL, Cv, off_palette, preview, rgba, save, sheet

P = PAL
IV, HAIR, DIRT, PAPER, LACQ, ROCK = P["ivory"], P["hair"], P["dirt"], P["paper"], P["lacquer"], P["rock"]
RED, FOX, ROSE, BRASS, STEEL, FIRE = P["red"], P["fox"], P["rose"], P["brass"], P["steel"], P["fire"]
BLUE, TEAL, LEAF, NIGHT, PURPLE = P["blue"], P["teal"], P["leaf"], P["night"], P["purple"]
GLOW = P["glow"][0]
FOOT = 45  # 몹의 발바닥 외곽선이 놓이는 줄
LINEN = [IV[1], IV[2], IV[3], WHITE]


# ---------------------------------------------------------------- 함께 쓰는 것
def mix(p: Pt, q: Pt, k: float) -> Pt:
    return (p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k)


def over(a: Big, draw: Callable[[Big], None]) -> None:
    """외곽선을 두른 그림 위에 따로 외곽선을 가진 것을 얹는다"""
    b = type(a)(a.w, a.h)
    draw(b)
    a.cv.paste(b.outline().cv, 0, 0)


def dash(a: Big, lines: Sequence[tuple[float, float, float, float]], c: str = IV[3], r: float = 0.6) -> None:
    for x0, y0, x1, y1 in lines:
        a.limb([(x0, y0), (x1, y1)], [r, r], [c])


def star(a: Big, x: int, y: int) -> None:
    a.cv.grid(x - 2, y - 2, ["..k..", ".kyk.", "kywyk", ".kyk.", "..k.."], {"k": INK, "y": BRASS[3], "w": WHITE})


def cone(a: Big, x: float, y: float, r: float = 2.4) -> None:
    """작은 솔방울"""
    a.ell(x, y, r, r * 1.16, [DIRT[0], DIRT[1], DIRT[3], DIRT[4]], sep=INK, full=True, bias=0.1)
    a.px([(x, y - 1), (x - 1, y + 1), (x + 1, y + 1)], DIRT[0])


# ---------------------------------------------------------------- 송충이
SOOT = [HAIR[0], HAIR[1], HAIR[1], HAIR[2], HAIR[3]]
AMBER = [FOX[0], FOX[1], FOX[2], FOX[3]]
SKIN = [ROSE[1], ROSE[2], P["skin"][3], GLOW]
CAT = {"k": INK, "w": WHITE, "l": PURPLE[2], "p": RED[3], "m": RED[0], "t": ROSE[1], "c": GLOW}
CAT_FACE = [
    ".........",
    ".llll.lll",
    "kkkkk.kkk",
    ".kkww.kkw",
    ".kkw..kk.",
    ".........",
    "k.....k.p",
    ".kkkkk..p",
]
CAT_BLINK = [
    ".........",
    ".........",
    ".........",
    ".llll.lll",
    "kkkkk.kkk",
    ".........",
    "k.....k.p",
    ".kkkkk..p",
]
CAT_MAD = [
    "kk.....kk",
    "lkkk.kkkl",
    ".kww.kww.",
    ".kw...kw.",
    ".........",
    ".kkkkkkk.",
    ".wkwkwkw.",
    ".kkkkkkk.",
]
CAT_SPIT = [
    "kk.....kk",
    ".kkk.kkk.",
    ".kww.kww.",
    ".........",
    "..kkkkk..",
    ".kmmmmmk.",
    ".kmtttmk.",
    "..kkkkk..",
]
CAT_HURT = [
    "k..k.k..k",
    ".kk...kk.",
    "k..k.k..k",
    ".........",
    "..kkkk...",
    ".kmmmmk..",
    ".kmttmk..",
    "..kkkk...",
]
SHOES = [
    [BLUE[1], BLUE[2], BLUE[3]], [RED[0], RED[2], RED[3]], [BRASS[0], BRASS[1], BRASS[2]],
    [IV[1], IV[3], WHITE], [TEAL[0], TEAL[1], TEAL[2]], [PURPLE[1], PURPLE[2], PURPLE[3]],
]


def shoe(a: Big, hip: Pt, at: Pt, c: Ramp, toe: float = -3) -> None:
    a.limb([hip, at], [1.3, 1.2], SOOT[1:], sep=INK, full=True)
    a.limb([at, (at[0] + toe, at[1] + 0.3)], [1.5, 1.4], c, sep=INK, full=True, bias=0.2)


def coat(a: Big, segs: Sequence[tuple[float, float, float]], up: Sequence[float], ln: float, fan: float = 46, bald: bool = False) -> None:
    """마디마다 주황과 검정이 갈리는 털옷. 꼬리에서 머리 쪽으로 겹친다. up은 마디마다 털이 서는 쪽"""
    for i, ((x, y, r), deg) in enumerate(zip(segs, up)):
        ramp = AMBER if i % 2 else SOOT
        dark = FOX[0] if i % 2 else INK
        if bald:
            a.ell(x, y, r * 0.86, r * 0.86, SKIN, sep=ROSE[0], full=True)
            continue
        a.ell(x, y, r, r, ramp, sep=dark, full=True, bias=0.05)
        for d in (-fan, fan, -fan * 0.5, fan * 0.5, 0):
            k = ln * (1 - abs(d) / fan * 0.3)
            a.limb([polar((x, y), deg + d, r * 0.45), polar((x, y), deg + d, r + k * 0.4), polar((x, y), deg + d - 9, r + k)], [2.3, 1.9, 0.5], ramp, sep=dark, full=True, bias=0.1)


def crest(a: Big, x: float, y: float, rot: float = 0, flat: bool = False) -> None:
    """이마 위로 말아 올린 앞머리와 뒤로 뻗친 털. flat이면 힘없이 처진다.
    끝이 뭉툭한 가닥을 두면 벌의 더듬이로 보인다"""
    a.pose(rot, (x, y))
    if flat:
        tufts = ((-8, -4, 0), (-6, -9, 1), (9, -3, 1), (7, -8, 0))
        curls = [((2, -5), (-5, -10), (-10, -6), (-10, -1))]
    else:
        tufts = ((11, -4, 0), (11, -9, 1), (7.4, -13, 0), (2, -14, 1))
        curls = [((4, -5), (0, -10), (-6, -11), (-9, -7)), ((4, -6), (0, -14), (-7, -16), (-12, -12))]
    for u, v, c in tufts:
        a.limb([(x + u * 0.2, y - 3), (x + u * 0.65, y + v * 0.7), (x + u, y + v)], [2.8, 2.2, 0.5], AMBER if c else SOOT, sep=INK, full=True, bias=0.12)
    for i, q in enumerate(reversed(curls)):
        a.limb([(x + u, y + v) for u, v in q], [2.8, 2.6, 2, 0.5], SOOT if (i + len(curls)) % 2 else AMBER, sep=INK, full=True, bias=0.15)
    a.pose()


def dandy_head(a: Big, x: float, y: float, rows: Sequence[str], rot: float = 0, flat: bool = False, pick: Pt | None = (-8, -2)) -> None:
    crest(a, x, y, rot, flat)
    a.ell(x, y, 6.6, 6.2, [FOX[1], FOX[2], FOX[3], GLOW], sep=INK, full=True, bias=0.2)
    if pick:
        # 이쑤시개처럼 문 솔잎 두 가닥
        m = (x - 4, y + 4)
        a.limb([m, (m[0] + pick[0], m[1] + pick[1])], [0.6, 0.5], [LEAF[4]], sep=INK, full=True)
        a.limb([m, (m[0] + pick[0] + 1, m[1] + pick[1] + 3)], [0.6, 0.5], [LEAF[3]], sep=INK, full=True)
    face(a, x - 1, y + 0.4, rows, CAT)


def collar(a: Big, x: float, y: float, rot: float = 0) -> None:
    """목을 두른 흰 털깃과 놋쇠 단추"""
    a.pose(rot, (x, y))
    for u, v, r in ((5, -4, 2.7), (4.4, 0, 2.9), (1.6, 3.4, 2.9), (-2.4, 5, 2.6)):
        a.ell(x + u, y + v, r, r, LINEN, sep=IV[0], full=True, bias=0.1)
    a.ell(x - 1, y + 7.4, 1.4, 1.4, BRASS[1:], sep=INK, full=True)
    a.pose()


def glove(a: Big, pts: Sequence[Pt]) -> None:
    a.limb(pts, [1.3] * len(pts), SOOT[1:], sep=INK, full=True)
    a.ell(*pts[-1], 1.8, 1.7, LINEN, sep=INK, full=True)


def pinecat(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        segs = [(38.6, 37.6, 3), (35, 35.6 + b, 4.2), (30.4, 34 + b, 5), (25, 32.6 + b, 5.4), (20, 31 + b, 5.2)]
        for i, x in enumerate((40.6, 35.4, 30, 24.4, 19)):
            shoe(a, (x, 38), (x - 0.4, 43), SHOES[i], -2)
        coat(a, segs, (24, 50, 62, 70, 78), 8 - b)
        collar(a, 16.4, 27 + b)
        dandy_head(a, 13, 24 + b, CAT_BLINK if b else CAT_FACE, pick=(-8, -2 + b))
        glove(a, [(20, 34 + b), (14.6, 37.4 + b), (12.4, 34 + b)])
    elif f == 2:
        # 등을 활처럼 굽히고 털을 모조리 세운다
        segs = [(37, 38, 3), (35, 31.6, 4.2), (31, 26.4, 5), (26, 26.6, 5.4), (20.6, 31, 5.2)]
        for i, (x, hip) in enumerate(((41, 40), (36, 34), (30.6, 33), (25, 34), (19, 37))):
            shoe(a, (x - 1, hip), (x - 0.4, 43), SHOES[i])
        coat(a, segs, (8, 34, 64, 92, 112), 8.6, 42)
        collar(a, 17, 33, -10)
        dandy_head(a, 14, 32, CAT_MAD, pick=(-9, -4))
    elif f == 3:
        # 윗몸을 벌떡 세우고 털을 앞으로 쏜다
        segs = [(41, 38.6, 3.4), (37, 37.6, 4.6), (32.4, 34.8, 5.2), (28.4, 29.6, 5.4), (25.4, 23.6, 5.2)]
        for i, x in enumerate((43, 38, 32)):
            shoe(a, (x, 40), (x - 0.4, 43), SHOES[i])
        coat(a, segs, (64, 72, 50, 30, 20), 6.4)
        shoe(a, (24, 32), (19, 36), SHOES[3], -2.4)
        shoe(a, (22, 28), (16.6, 30), SHOES[4], -2.4)
        collar(a, 21.6, 20)
        dandy_head(a, 18.4, 16, CAT_SPIT, pick=None)
        glove(a, [(25, 24), (32, 19), (37, 14)])
    else:
        # 털이 홀랑 빠진 분홍 맨몸
        segs = [(42, 36, 3.8), (37, 38, 4.8), (31, 37.4, 5.4), (25.4, 35, 5.8), (22, 30, 5.6)]
        shoe(a, (40, 40), (42, 43), SHOES[0], 3)
        shoe(a, (32, 40), (31, 43), SHOES[2])
        coat(a, segs, (0,) * 5, 0, bald=True)
        for i, j, k in ((36, 33, 2), (30, 32, -2), (43, 32, 2)):
            a.limb([(i, j), (i + k, j - 4)], [0.6, 0.5], [HAIR[1]])
        dandy_head(a, 19, 24, CAT_HURT, 0, True, None)
        # 부끄러워 가슴을 가린다
        glove(a, [(27, 30), (24, 35), (18, 34)])
        glove(a, [(17, 31), (16, 36), (24, 37.6)])
    a = finish(a, FOOT)
    if f == 3:
        def darts(c: Big) -> None:
            for i, (x, y, d) in enumerate(((2, 20, 184), (5, 28, 194), (2, 12, 176), (10, 33, 206), (7, 7, 166), (3, 36, 200))):
                q = polar((x, y), d + 180, 5)
                c.limb([(x, y), q], [0.5, 0.9], [AMBER[2] if i % 2 else HAIR[2]])
        over(a, darts)
    elif f == 4:
        def loose(c: Big) -> None:
            for i, (x, y, d) in enumerate(((36, 12, 70), (42, 18, 30), (44, 26, 60), (32, 20, 110), (6, 14, 130), (39, 6, 20))):
                c.limb([(x, y), polar((x, y), d, 4)], [1.3, 0.5], [AMBER[2] if i % 2 else HAIR[2]])
            c.limb([(8, 40), (5, 39)], [1.5, 1.4], SHOES[3])
            c.limb([(4, 26), (3, 23)], [1.5, 1.4], SHOES[1])
        over(a, loose)
    return a


# ---------------------------------------------------------------- 솔방울
SCALE = [DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
CONE = {"k": INK, "w": WHITE, "p": RED[3], "P": RED[2], "m": RED[0], "t": ROSE[1], "g": GLOW, "b": DIRT[0]}
CONE_FACE = [
    "bbb.......bbb",
    ".bbbb...bbbb.",
    "..kwwk.kwwk..",
    "..kkwk.kkwk..",
    ".pp.......pp.",
    "ppgp.kkk.pgpp",
    "pppp.k.k.pppp",
    ".pp..kkk..pp.",
]
CONE_BLINK = [
    "bbb.......bbb",
    ".bbbb...bbbb.",
    ".............",
    "..kkkk.kkkk..",
    "ppp.......ppp",
    "ppgp.....pgpp",
    "pppp.kkk.pppp",
    "ppp.......ppp",
]
CONE_MAD = [
    "bb.........bb",
    "bbbb.....bbbb",
    "..bbbb.bbbb..",
    "..kwwk.kwwk..",
    "PP.kwk.kwk.PP",
    "PgPkkkkkkkPgP",
    "PPPkwkwkwkPPP",
    ".PPkkkkkkkPP.",
]
CONE_DIZZY = [
    ".kkkk..kkkk.",
    "k....kk....k",
    "k.kk.kk.kk.k",
    "k.k..kk.k..k",
    "k..kkk..kkkk",
    ".kk.....k...",
    "...kkkkk....",
    "...kmttk....",
    "....kkk.....",
]


def wick(a: Big, x: float, y: float, lean: float = 0, ln: float = 8) -> None:
    """정수리에 심지처럼 솟은 솔잎"""
    for d, c in ((28, LEAF[1:4]), (-26, LEAF[1:4]), (0, LEAF[2:])):
        a.limb([(x, y), polar((x, y), 90 + d + lean, ln * (1 if d == 0 else 0.86))], [1.0, 0.6], c, sep=INK, full=True, bias=0.2)
    a.ell(x, y, 2, 1.4, [LACQ[1], LACQ[3]], sep=INK, full=True)


def scale(a: Big, x: float, y: float, deg: float, ln: float, w: float, lum: float) -> None:
    """비늘 하나. 속은 어둡고 뾰족한 끝에 밝은 테가 둘렸다"""
    t = polar((x, y), deg, ln)
    u, v = polar((0, 0), deg, 1)
    k = 0 if lum > 0.1 else 1 if lum > -0.12 else 2

    def s(f: float, q: float) -> Pt:
        return (x + u * ln * f - v * w * q, y + v * ln * f + u * w * q)

    a.poly([s(0, -0.5), s(0.62, -1), t, s(0.62, 1), s(0, 0.5)], LACQ[2] if k == 0 else LACQ[1], sep=INK, full=True)
    a.line([s(0.1, 0), s(0.6, 0)], LACQ[0])
    for q in (-1, 1):
        a.line([s(0.62, q), t], (DIRT[5], DIRT[4], DIRT[3])[k])
        a.px([s(0.45, q)], (DIRT[3], DIRT[2], DIRT[2])[k])


def scales(a: Big, cx: float, cy: float, rx: float, ry: float, ln: float, open_: float, rot: float = 0, gone: Sequence[int] = ()) -> None:
    """층층이 겹친 비늘. 아래층이 위층 앞에 온다. open_은 바깥으로 벌어진 정도"""
    a.pose(rot, (cx, cy))
    a.ell(cx, cy, rx, ry, SCALE[:3], sep=INK, full=True)
    n = 0
    for v, items in ((-0.72, (-0.36, 0.36)), (-0.38, (-0.86, 0.86, 0)), (-0.02, (-1, 1, -0.45, 0.45)), (0.36, (-1, 1, 0)), (0.72, (-0.9, 0.9, -0.4, 0.4)), (1.0, (-0.6, 0.6, 0))):
        for u in items:
            n += 1
            if n in gone:
                continue
            x, y = cx + u * rx * 0.66, cy + v * ry * 0.82 + 2
            scale(a, x, y, 90 - u * (30 + open_ * 46), ln * (0.9 + 0.24 * abs(u)), 3.6, 0.22 - u * 0.24 - max(0, v) * 0.2)
    a.pose()


def stub(a: Big, hip: Pt, at: Pt, step: float = -3) -> None:
    a.limb([hip, at], [1.2, 1.2], [LACQ[0], LACQ[1], LACQ[2]], sep=INK, full=True)
    a.limb([at, (at[0] + step, at[1] + 0.2)], [1.5, 1.5], [LACQ[1], LACQ[3], LACQ[4]], sep=INK, full=True)


def fist(a: Big, pts: Sequence[Pt]) -> None:
    a.limb(pts, [1.2] * len(pts), [LACQ[0], LACQ[1], LACQ[2]], sep=INK, full=True)
    a.ell(*pts[-1], 2, 1.9, [LACQ[1], LACQ[3], LACQ[4]], sep=INK, full=True, bias=0.1)


def pinecone(f: int) -> Big:
    a = Big(48, 48)
    cream = [PAPER[1], PAPER[2], PAPER[3], GLOW]
    if f in (0, 1):
        b = f
        stub(a, (21, 40), (20, 43.2))
        # 발끝을 까딱인다
        stub(a, (28, 40), (29, 43.2 - (0 if b else 1.4)), -3)
        wick(a, 25, 21 + b, 10 - b * 12, 6)
        scales(a, 25, 32 + b * 0.6, 10, 9.4 - b * 0.4, 7.6, 0.62)
        a.ell(23, 35 + b, 7, 5, cream, sep=INK, full=True, bias=0.1)
        face(a, 22.4, 34.4 + b, CONE_BLINK if b else CONE_FACE, CONE)
        fist(a, [(34, 34 + b), (38.6, 36 + b), (35, 39)])
        fist(a, [(14, 35 + b), (10, 37 + b), (13.4, 40)])
    elif f == 2:
        stub(a, (20, 40), (17, 43.2))
        stub(a, (30, 40), (31, 43.2))
        wick(a, 25, 20, 0, 9)
        scales(a, 25, 31.4, 11.4, 10, 10, 1.0)
        a.ell(23.4, 33.4, 8, 6, [ROSE[1], ROSE[2], P["skin"][3], GLOW], sep=INK, full=True, bias=0.0)
        face(a, 23, 33, CONE_MAD, CONE)
        fist(a, [(14, 38), (12, 40.6)])
        fist(a, [(35, 38), (38, 40.6)])
    elif f == 3:
        # 앞구르기. 얼굴이 거꾸로 돌고 비늘은 바람개비처럼 뒤로 눕는다
        cx, cy = 18.6, 31
        stub(a, (22, 20), (26, 16), 2.4)
        stub(a, (28, 24), (33, 21), 2)
        wick(a, 9, 40, 118, 6)
        a.ell(cx, cy, 11, 11, SCALE[:3], sep=INK, full=True)
        for r, n, ln in ((8.4, 10, 7), (6, 8, 6.4)):
            for i in range(n):
                t = 360 * i / n + r * 5
                scale(a, *polar((cx, cy), t, r), t - 52, ln, 3.4, math.cos(math.radians(t - 130)) * 0.3)
        a.ell(cx - 1, cy, 7.4, 6, cream, sep=INK, full=True, bias=0.1)
        face(a, cx - 1, cy, CONE_MAD[::-1], CONE)
    else:
        # 비늘이 우수수 떨어져 심만 남았다
        stub(a, (21, 40), (16, 42), -3)
        stub(a, (27, 40), (30, 43.2), 3)
        wick(a, 26, 21, -24, 7)
        scales(a, 25, 32, 8, 9.4, 6, 0.4, 8, (1, 4, 5, 6, 8, 9, 11, 13))
        a.ell(23.4, 32, 6.6, 6.2, cream, sep=INK, full=True, bias=0.1)
        face(a, 23, 32, CONE_DIZZY, CONE)
        fist(a, [(16, 34), (11, 30), (9, 25)])
        fist(a, [(32, 34), (37, 31), (39, 26)])
    a = finish(a, FOOT)
    if f == 2:
        # 심지에 불이 붙은 듯 김이 오른다
        a.cv.grid(22, 5, ["..k.k..", ".kykyk.", "kyowoyk", ".kowok.", "kyowoyk", ".kykyk.", "..k.k.."], {"k": INK, "y": FIRE[3], "o": FIRE[2], "w": FIRE[4]})
        dash(a, [(9, 20, 6, 17), (40, 20, 43, 17), (5, 30, 2, 30), (44, 30, 46, 30)])
    elif f == 3:
        dash(a, [(34, 32, 43, 32), (33, 37, 45, 37), (35, 42, 41, 42), (36, 27, 41, 27)])
        dash(a, [(4, 24, 2, 21), (3, 42, 1, 43)], BRASS[3])
    elif f == 4:
        def loose(c: Big) -> None:
            for x, y, d in ((8, 14, 130), (41, 15, 40), (17, 11, 100), (35, 9, 70), (41, 36, 20), (6, 36, 190)):
                scale(c, x, y, d, 5, 2, 0.2)
        over(a, loose)
    return a


# ---------------------------------------------------------------- 청설모
ASH = [HAIR[0], STEEL[0], STEEL[1], STEEL[2]]
ASH_FAR = [HAIR[0], NIGHT[1], STEEL[0]]
BELLY = [IV[1], IV[2], IV[3], WHITE]
WOOD = [LACQ[1], LACQ[3], LACQ[4]]
SHOT = {"k": INK, "w": WHITE, "y": BRASS[3], "n": HAIR[0], "e": IV[2], "i": IV[3], "r": ROSE[1], "m": RED[0], "R": RED[2], "s": STEEL[1], "S": STEEL[3]}
SHOT_FACE = [
    "...........",
    "kkkk...kkkk",
    ".kwwk..sSSs",
    ".kkwk.kSSSk",
    ".kkwk..kkk.",
    "iikk.iiii..",
    "nniiiiiiii.",
    "nniiiikiii.",
    ".ikkkkiii..",
]
SHOT_BLINK = [
    "...........",
    "kkkk...kkkk",
    ".SSSs..sSSs",
    "kSSSk.kSSSk",
    ".kkk...kkk.",
    "ii...iiii..",
    "nniiiiiiii.",
    "nniiiiiiii.",
    ".ikkkkiii..",
]
SHOT_AIM = [
    "kkkkk......",
    ".kwwwkkSSs.",
    ".kkkwkSkkSs",
    ".kkkwkSkkS.",
    "..kkk.kSSs.",
    "ii...iiii..",
    "nniiiiiiii.",
    "nnkkkkkkii.",
    ".ikwkwkii..",
]
SHOT_YELL = [
    "kkkk...kkkk",
    ".kwwk..sSSs",
    ".kkwk.kSSSk",
    ".kkkk..kkk.",
    "ii...iiii..",
    "nniiiiiiii.",
    "nnkkkkkiii.",
    ".ikmrrkii..",
    "..kkkkk....",
]
SHOT_HURT = [
    "...........",
    ".ww.....ww.",
    "...ww.ww...",
    ".ww.....ww.",
    "..kkkiiii..",
    ".kRRRkiiii.",
    "kRwRRRkiii.",
    "kRRRRRkkki.",
    ".kRRRkmrk..",
    "..kkk.kk...",
]


def brushtail(a: Big, pts: Sequence[Pt], r: Sequence[float], wild: bool = False) -> None:
    """몸보다 큰 꼬리. 가장자리 털이 들쭉날쭉하고 끝이 희끗하다"""
    s = spline([(*p, q) for p, q in zip(pts, r, strict=True)], 12)
    step = 4 if wild else 5
    for i in range(3, len(s) - 2, step):
        (x0, y0), (x1, y1) = s[i - 2, :2], s[i + 2, :2]
        n = math.hypot(x1 - x0, y1 - y0) or 1
        tx, ty = (x1 - x0) / n, (y1 - y0) / n
        x, y, q = s[i]
        for k in (-1, 1):
            ln = 3.4 if wild else 2
            root = (x - ty * k * q * 0.7, y + tx * k * q * 0.7)
            tip = (x - ty * k * (q + ln) + tx * 2.4, y + tx * k * (q + ln) + ty * 2.4)
            a.limb([root, tip], [2.2, 0.5], ASH[:3] if k > 0 else ASH, bias=0.05)
    m = a.limb(pts, r, ASH, bias=-0.02)
    # 털결과 가운데 밝은 심
    for i in range(6, len(s) - 4, 9):
        x, y, q = s[i]
        a.line([(x - 2.6, y + 2), (x, y - 1), (x + 2, y + 1)], STEEL[0], m)


def tuft_ear(a: Big, x: float, y: float, deg: float, far: bool = False, ln: float = 6) -> None:
    """귀 끝에 붓처럼 선 긴 털"""
    c = ASH_FAR if far else ASH
    t = polar((x, y), deg, ln)
    for d, k in ((-22, 1.0), (4, 1.3)):
        a.limb([polar((x, y), deg, ln * 0.6), t, polar(t, deg + d, 3.8 * k)], [1.8, 1.6, 0.5], [HAIR[0], HAIR[1]] if far else [HAIR[0], HAIR[1], HAIR[2]], bias=0.1)
    a.limb([(x, y), t], [2.9, 2.1], c, sep=INK, full=True)
    if not far:
        a.limb([(x, y - 0.4), polar((x, y), deg, ln * 0.8)], [1.1, 0.6], [ROSE[0], ROSE[1]])


def marksman(a: Big, x: float, y: float, rows: Sequence[str], ears: tuple[float, float] = (108, 66), ln: float = 3.2) -> None:
    tuft_ear(a, x + 4.6, y - 5, ears[1], True, ln)
    a.ell(x, y, 7.8, 7, ASH, sep=INK, full=True, bias=0.1)
    a.ell(x - 3.6, y + 3.6, 5.2, 3.4, BELLY, bias=0.2)
    tuft_ear(a, x - 3.4, y - 5.4, ears[0], False, ln)
    face(a, x - 2.6, y + 1.2, rows, SHOT)


def kerchief(a: Big, x: float, y: float, sway: float = 0) -> None:
    """풀빛 목수건"""
    a.limb([(x + 4, y), (x + 8, y + 2 - sway), (x + 11, y + 1 - sway * 2)], [1.4, 1.6, 0.8], LEAF[1:4], sep=INK, full=True)
    a.limb([(x - 5.4, y), (x, y + 1.6), (x + 5, y)], [1.7, 2, 1.7], LEAF[2:], sep=INK, full=True, bias=0.05)


def satchel(a: Big, x: float, y: float, rot: float = 0) -> None:
    """솔방울이 삐져나온 자루"""
    a.pose(rot, (x, y))
    cone(a, x - 2, y - 5.4)
    cone(a, x + 2.6, y - 5)
    m = a.puff(a.shape([(x - 5, y - 3.6), (x + 5, y - 3.6), (x + 6, y + 2), (x + 3, y + 5), (x - 3, y + 5), (x - 6, y + 2)]), [PAPER[0], PAPER[1], PAPER[2], PAPER[3]], 4, sep=INK, full=True)
    a.line([(x - 5, y - 2), (x, y - 1), (x + 5, y - 2)], LACQ[3], m)
    a.px([(x - 1, y + 2), (x + 1, y + 2), (x, y + 1), (x, y + 3)], PAPER[0])
    a.pose()


def sq_leg(a: Big, hip: Pt, at: Pt, far: bool = False, toe: float = -4) -> None:
    c = ASH_FAR if far else ASH
    a.limb([hip, mix(hip, at, 0.6), at], [3.4, 2.4, 1.6], c, sep=INK, full=True)
    a.limb([at, (at[0] + toe, at[1] + 0.4)], [1.6, 1.4], c, sep=INK, full=True)


def sq_arm(a: Big, pts: Sequence[Pt], far: bool = False) -> None:
    c = ASH_FAR if far else ASH
    a.limb(pts, [2.1, 1.9, 1.7][: len(pts)], c, sep=INK, full=True)
    a.ell(*pts[-1], 2.1, 2, c, sep=INK, full=True, bias=0.12)


def sling(a: Big, x: float, y: float, rot: float = 0) -> tuple[Pt, Pt]:
    """새총. (x, y)는 쥔 손. 두 가지 끝의 자리를 돌려준다"""
    a.pose(rot, (x, y))
    tips = ((x - 3.6, y - 10), (x + 3.6, y - 10))
    a.limb([(x, y + 4), (x, y - 4)], [1.3, 1.3], WOOD, sep=INK, full=True)
    for t in tips:
        a.limb([(x, y - 4), (t[0], y - 6), t], [1.4, 1.3, 1.3], WOOD, sep=INK, full=True, bias=0.1)
    out = a.at(*tips[0]), a.at(*tips[1])
    a.pose()
    return out


def cord(a: Big, pts: Sequence[Pt], c: str = RED[2]) -> None:
    a.limb(pts, [0.6] * len(pts), [c], sep=INK, full=True)


def treesquirrel(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        brushtail(a, [(30, 39), (37, 38), (38.6, 28 + b), (35, 20 + b), (36, 12 + b), (42, 10 + b)], [3, 5, 5.8, 5.8, 4.8, 1.8])
        sq_leg(a, (22, 37), (19, 43), True)
        a.limb([(23, 25 + b), (25, 36)], [5.2, 6.4], ASH, sep=INK, full=True)
        a.limb([(21, 26 + b), (22.4, 36)], [3.4, 4.6], BELLY, bias=0.1)
        sq_leg(a, (28, 37), (27, 43))
        # 자루 끈
        a.line([(20, 24 + b), (25, 29 + b), (31, 34 + b)], LACQ[3])
        satchel(a, 33, 36 + b)
        kerchief(a, 21, 24.6 + b, b)
        marksman(a, 20, 16.8 + b,SHOT_BLINK if b else SHOT_FACE)
        l, r = sling(a, 8.6, 27 + b, -8)
        # 느슨하게 늘어진 고무줄
        a.line([l, (5, 21 + b), (6.6, 23 + b), (9, 21 + b), r], RED[3])
        sq_arm(a, [(18, 27 + b), (14, 31 + b), (9, 28 + b)])
    elif f == 2:
        # 고무줄을 볼까지 당겨 겨눈다
        brushtail(a, [(32, 39), (38, 38), (39, 28), (36, 20), (36, 12), (42, 8)], [3, 5, 5.8, 6, 5, 1.8])
        sq_leg(a, (22, 37), (16, 43), True)
        a.limb([(24, 26), (27, 36)], [5.2, 6.4], ASH, sep=INK, full=True)
        a.limb([(22, 27), (24.4, 36)], [3.4, 4.4], BELLY, bias=0.1)
        sq_leg(a, (31, 37), (32, 43))
        satchel(a, 36, 38)
        kerchief(a, 22, 25.4)
        marksman(a, 22, 17.2, SHOT_AIM, (112, 66))
        l, r = sling(a, 6, 28, 0)
        sq_arm(a, [(20, 29), (13, 30), (6.4, 28)])
        cord(a, [l, (18, 26)])
        cord(a, [r, (18, 26)], RED[3])
        cone(a, 18, 25.6, 2.2)
        sq_arm(a, [(28, 29), (30, 33), (21, 27.4)])
    elif f == 3:
        # 쏘고 난 반동
        brushtail(a, [(33, 38), (38, 36), (39.4, 26), (36, 18), (38, 9), (42, 11)], [3, 4.6, 5, 5.2, 4, 1.8], True)
        sq_leg(a, (24, 36), (15, 42.6), True)
        a.limb([(22, 25), (28, 35)], [5.2, 6.2], ASH, sep=INK, full=True)
        a.limb([(20, 26.4), (25.4, 35)], [3.4, 4.2], BELLY, bias=0.1)
        sq_leg(a, (32, 36), (36, 43))
        satchel(a, 38, 34, 24)
        kerchief(a, 20, 24, 2)
        marksman(a, 18.6, 16.4,SHOT_YELL, (74, 40))
        l, r = sling(a, 7.4, 29, -26)
        cord(a, [l, (1.6, 23), r])
        sq_arm(a, [(17, 27), (12, 30), (7.6, 29)])
        sq_arm(a, [(27, 27), (33, 25), (36, 20)])
    else:
        # 고무줄이 되튀어 제 코를 때렸다
        brushtail(a, [(30, 40), (37, 39), (39.6, 32), (37, 24), (40, 16), (42, 21)], [3, 4.2, 4.6, 4.4, 3.2, 1.6], True)
        sq_leg(a, (22, 38), (13, 40), True, -3)
        a.limb([(24, 27), (27, 37)], [5.2, 6.4], ASH, sep=INK, full=True)
        a.limb([(22, 28), (24.4, 37)], [3.4, 4.6], BELLY, bias=0.1)
        sq_leg(a, (29, 38), (26, 43))
        kerchief(a, 22, 26)
        marksman(a, 22, 18, SHOT_HURT, (152, 24))
        sq_arm(a, [(19, 30), (13, 32), (8, 28)])
        sq_arm(a, [(29, 30), (34, 28), (36, 22)])
    a = finish(a, FOOT)
    if f == 3:
        over(a, lambda c: cone(c, 4, 13, 2.8))
        dash(a, [(9, 8, 13, 5), (10, 12, 13, 11), (2, 6, 4, 4)])
    elif f == 4:
        def loose(c: Big) -> None:
            # 놓친 새총은 코와 섞이지 않게 머리 위로 날린다
            l, r = sling(c, 8, 14, -8)
            cord(c, [l, (7.6, 10), r])
            cone(c, 41, 7)
            cone(c, 34, 4)
        over(a, loose)
        star(a, 9, 22)
    return a


# ---------------------------------------------------------------- 딱따구리
JET = [NIGHT[0], NIGHT[1], NIGHT[2], NIGHT[3]]
JET_FAR = [NIGHT[0], NIGHT[1], NIGHT[2]]
BUFF = [PAPER[1], PAPER[3], IV[3], WHITE]
HEMP = [TEAL[0], TEAL[1], TEAL[2], TEAL[3]]
BEAK = [STEEL[1], STEEL[2], STEEL[3], STEEL[4]]
CREST = [RED[0], RED[1], RED[2], RED[3]]
LEGS = [BRASS[0], BRASS[1], BRASS[2]]
MASON = {"k": INK, "w": WHITE, "y": BRASS[3], "g": IV[2]}
MASON_EYE = ["kkkkk", "wkkwk", "wkkwk", ".www."]
MASON_BLINK = [".....", "wwwww", "kkkkk", ".www."]
MASON_AIM = ["kk...", "wkkkk", "wykkw", ".www."]
MASON_HURT = ["kkkkk", "kwwwk", "kwkwk", "kwwwk", "kkkkk"]


# 주름상자처럼 접힌 부리
BELLOWS = [
    "....k..k..k..",
    "...kwkkwkkwk.",
    "..kwsdwsdwsdk",
    "kkwssdwsdwsdk",
    "kwsssdwsdwsdk",
    ".kkssdwsdwsdk",
    "...ksdksdksdk",
    "....kk.kk.kk.",
]


def plumes(a: Big, x: float, y: float, tips: Sequence[Pt], w: float = 2.6) -> None:
    """붉은 머리깃"""
    for t in tips:
        a.limb([(x, y), mix((x, y), t, 0.55), t], [w, w * 0.8, 0.5], CREST, sep=RED[0], full=True, bias=0.08)


def mason_head(
    a: Big, x: float, y: float, eye: Sequence[str], rot: float = 0, tips: Sequence[Pt] = ((11.4, -2), (13, -6), (10, -9), (4, -10)),
    beak: Sequence[Pt] = ((-6, 1), (-17, 2.4)), knot: float = 0,
) -> None:
    a.pose(rot, (x, y))
    # 입수건의 매듭
    for q in ([(x + 5, y + 3), (x + 10, y + 2 + knot)], [(x + 5, y + 3.6), (x + 9.6, y + 6.4 + knot)]):
        a.limb(q, [1.1, 1.6], HEMP[:3], sep=INK, full=True)
    a.ell(x, y, 6.4, 6.2, JET, sep=INK, full=True)
    a.ell(x - 1.6, y + 0.8, 4.8, 3.6, BUFF, bias=0.3)
    plumes(a, x - 1, y - 4, [(x + u, y + v) for u, v in tips])
    b = [(x + u, y + v) for u, v in beak]
    if b:
        a.limb(b, [2.5, 0.6], BEAK, sep=INK, full=True, bias=0.08)
        a.line([mix(b[0], b[1], 0.2), mix(b[0], b[1], 0.86)], STEEL[1])
    else:
        a.grid(x - 18, y - 3, BELLOWS, {"k": INK, "w": STEEL[4], "s": STEEL[3], "d": STEEL[1]})
    # 부리 밑을 감싼 입수건
    m = a.puff(a.shape([(x - 7, y + 3.4), (x - 2, y + 4), (x + 6, y + 1), (x + 5.4, y + 5), (x + 1, y + 7.8), (x - 4, y + 7.6), (x - 7, y + 5.6)]), HEMP, 4, sep=INK, full=True, bias=0.05)
    a.px([(x - 4, y + 6), (x, y + 6), (x + 3, y + 4)], WHITE)
    a.pose()
    face(a, *a.at(x - 2.4, y - 0.8), eye, MASON)


def pied_wing(a: Big, pts: Sequence[Pt], r: Sequence[float], far: bool = False) -> None:
    """흰 점이 줄지은 검은 날개 팔. 끝이 손이다"""
    c = JET_FAR if far else JET
    m = a.limb(pts, r, c, sep=INK, full=True)
    s = spline([(*p, q) for p, q in zip(pts, r)], 14)
    if not far:
        for i in range(5, len(s) - 9, 6):
            x, y, q = s[i]
            for k in (-0.5, 0.45):
                paint(a, m & (np.hypot(a.xx - x - q * k, a.yy - y - k) < 0.9), WHITE)
    a.ell(*pts[-1], 2.1, 2, c, sep=INK, full=True, bias=0.2)


def hammer(a: Big, hand: Pt, deg: float, ln: float = 9, back: float = 4) -> None:
    """돌 깨는 망치. deg는 머리 쪽"""
    top = polar(hand, deg, ln)
    a.limb([polar(hand, deg + 180, back), top], [1.2, 1.2], WOOD, sep=INK, full=True)
    u, v = polar((0, 0), deg + 90, 1)
    a.limb([(top[0] + u * 3, top[1] + v * 3), (top[0] - u * 3, top[1] - v * 3)], [2.7, 2.7], STEEL[1:], sep=INK, full=True)


def chisel(a: Big, hand: Pt, deg: float, ln: float = 9, back: float = 5) -> None:
    """정. deg는 날 쪽"""
    a.limb([polar(hand, deg + 180, back), polar(hand, deg, ln - 4), polar(hand, deg, ln)], [1.5, 1.3, 0.6], STEEL[1:], sep=INK, full=True)
    e = polar(hand, deg + 180, back)
    u, v = polar((0, 0), deg + 90, 1.6)
    a.limb([(e[0] + u, e[1] + v), (e[0] - u, e[1] - v)], [1.1, 1.1], BRASS[1:], sep=INK, full=True)


def shank(a: Big, hip: Pt, at: Pt, toe: float = -4) -> None:
    """행전을 두른 다리와 갈라진 발"""
    a.limb([at, (at[0] + toe, at[1] + 0.4)], [1.2, 0.9], LEGS, sep=INK, full=True)
    a.limb([at, (at[0] - toe * 0.6, at[1] + 0.4)], [1.1, 0.8], LEGS, sep=INK, full=True)
    a.limb([hip, at], [1.3, 1.2], LEGS, sep=INK, full=True)
    a.limb([hip, mix(hip, at, 0.62)], [2.3, 1.8], [IV[0], IV[1], IV[2], IV[3]], sep=INK, full=True)


def mason_body(a: Big, neck: Pt, hip: Pt, tail: Sequence[Pt]) -> None:
    for t in tail:
        a.limb([hip, mix(hip, t, 0.6), t], [3, 2.2, 0.7], JET, sep=INK, full=True)
    a.limb([neck, hip], [5.6, 6.6], JET, sep=INK, full=True)
    d = mix(neck, hip, 0.1)
    a.limb([(d[0] - 2, d[1]), (hip[0] - 2.6, hip[1] - 0.6)], [4.2, 5], BUFF, bias=0.05)
    # 아랫배의 붉은 깃
    a.limb([(hip[0] - 2.6, hip[1] + 2.6), (hip[0], hip[1] + 4)], [3.6, 2.8], CREST, sep=RED[0])


def woodpecker(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        mason_body(a, (25, 23 + b), (26, 33), [(37, 42), (34, 43)])
        shank(a, (22.6, 37), (21, 43))
        shank(a, (29, 37), (29, 43))
        hammer(a, (37, 29 + b), -84, 9 - b)
        pied_wing(a, [(30, 23 + b), (36, 25 + b), (37, 29 + b)], [3.4, 2.8, 1.8])
        mason_head(a, 24, 14.6 + b, MASON_BLINK if b else MASON_EYE, knot=b)
        chisel(a, (13.4, 32 + b), 112, 5, 8)
        pied_wing(a, [(20, 25 + b), (17.4, 31 + b), (13.8, 32 + b)], [2.8, 2.4, 1.8])
    elif f == 2:
        # 정을 대고 망치를 치켜든다
        mason_body(a, (27, 25), (30, 34), [(41, 41), (38, 43)])
        shank(a, (25, 38), (21, 43))
        shank(a, (33, 38), (35, 43))
        hammer(a, (37, 13), 50, 8)
        pied_wing(a, [(32, 25), (39, 21), (37, 13)], [3.4, 2.8, 1.8])
        mason_head(a, 25, 17, MASON_AIM, -8)
        chisel(a, (13, 29), 184, 9, 7)
        pied_wing(a, [(22, 27), (18, 32), (13.6, 29.4)], [2.8, 2.4, 1.8])
    elif f == 3:
        # 몸째 내질러 부리로 따다닥 쫀다
        hammer(a, (41, 18), 30, 4, 7)
        mason_body(a, (24, 26), (33, 31), [(45, 27), (45, 31)])
        shank(a, (30, 36), (24, 43))
        shank(a, (35, 35), (40, 43))
        pied_wing(a, [(28, 23), (35, 18), (40, 18)], [3.2, 2.6, 1.8])
        # 너무 빨라 셋으로 보이는 부리
        for d, c in ((14, STEEL[2]), (-14, STEEL[2])):
            a.limb([(14, 24), polar((14, 24), 180 + d, 11)], [1.5, 0.5], [c], sep=INK, full=True)
        mason_head(a, 19, 22, MASON_AIM, -4, ((13, -5), (15, -9), (11, -11), (6, -11)),((-6, 1.4), (-17.4, 2.6)), -2)
        pied_wing(a, [(24, 30), (18, 35), (13, 37)], [2.8, 2.4, 1.8])
        chisel(a, (13, 37), 150, 4, 6)
    else:
        # 부리가 주름상자처럼 구겨졌다
        mason_body(a, (27, 26), (29, 35), [(41, 38), (41, 42)])
        shank(a, (25, 39), (17, 41))
        shank(a, (32, 39), (33, 43))
        pied_wing(a, [(32, 26), (39, 24), (42, 17)], [3.2, 2.6, 1.8])
        mason_head(a, 26, 18, MASON_HURT, 6, ((12, -3), (11, -10), (5, -14), (-3, -13), (-8, -9)), (), -2)
        pied_wing(a, [(22, 28), (15, 31), (10, 27)], [2.8, 2.4, 1.8])
    a = finish(a, FOOT)
    if f == 2:
        a.cv.grid(1, 26, ["..w..", "..w..", "wwwww", "..w..", "..w.."], {"w": WHITE})
    elif f == 3:
        for x, y in ((3, 14), (7, 34), (2, 38), (9, 11)):
            a.cv.grid(x - 1, y - 1, [".kk.", "kcck", "kcdk", ".kk."], {"k": INK, "c": ROCK[5], "d": ROCK[3]})
    elif f == 4:
        def loose(c: Big) -> None:
            # 머리의 잿빛이 부리와 섞이지 않게 떨어뜨려 둔다
            hammer(c, (6, 40), 90, 1, 3)
            chisel(c, (41, 6), 30, 4, 4)
        over(a, loose)
        star(a, 9, 8)
    return a


# ================================================================ 뿔장군
KW, KH, KFOOT = 160, 128, 125
LEFT = 16  # 뿔이 뻗을 자리로 왼쪽에 비워 둔 폭. 아래의 좌표는 모두 이만큼 오른쪽에 찍힌다
COLS = (("idle", "breathe", "ready", "strike", "cast", "hurt"), ("idle", "breathe", "hurt"))
HULL = [INK, HAIR[0], HAIR[0], HAIR[1], HAIR[2]]  # 윤나는 검은 갑옷
HULL_FAR = [INK, INK, HAIR[0], HAIR[1]]
PLATE = [LACQ[0], LACQ[1], LACQ[2], LACQ[3], LACQ[4]]  # 배와 팔뚝의 붉은 밤색
PLATE_FAR = [LACQ[0], LACQ[1], LACQ[2]]
BRISTLE = [FOX[0], FOX[1], FOX[2], FOX[3]]  # 장수풍뎅이의 주황 털
SAND = [DIRT[2], DIRT[3], DIRT[4], DIRT[5], PAPER[3]]
SATBA = [RED[0], RED[1], RED[2], RED[3]]
PRIZES = ([BLUE[1], BLUE[2], BLUE[3]], [BRASS[0], BRASS[2], BRASS[3]], [TEAL[0], TEAL[1], TEAL[2]], [IV[1], IV[3], WHITE])


class Ring(Wide):
    """왼쪽에 LEFT만큼 자리를 비운 큰 칸. 원점이 옮겨진 채로 자세를 바꾼다"""

    def __init__(self, w: int = KW, h: int = KH):
        super().__init__(w, h)
        self.pose()

    def pose(self, ang: float = 0, piv: Pt = (0, 0), off: Pt = (0, 0)) -> "Ring":
        super().pose(ang, piv, (off[0] + LEFT, off[1]))
        return self

    def spot(self, x: float, y: float) -> Pt:
        """지금 자세의 (x, y)를 자세를 푼 좌표로 옮긴다"""
        p = self.at(x, y)
        return (p[0] - LEFT, p[1])


def ringside(a: Ring) -> Ring:
    """외곽선까지 두른 칸. finish가 돌려주는 칸은 원점이 옮겨져 있지 않다"""
    b = Ring()
    b.cv = finish(a, KFOOT).cv
    return b


BURST = ["...k...", "..kyk..", ".kkykk.", "kyywyyk", ".kkykk.", "..kyk..", "...k..."]


def burst(a: Big, x: int, y: int) -> None:
    a.grid(x - 3, y - 3, BURST, {"k": INK, "y": BRASS[3], "w": WHITE})


def gloss(a: Big, pts: Sequence[Pt], r: float, m: np.ndarray | None = None) -> None:
    """딱지에 맺힌 길쭉한 빛"""
    n = len(pts)
    a.limb(pts, [0.5, *[r] * (n - 2), 0.5], [IV[1], IV[3]], clip=m, bias=0.45)


def sand(a: Big, spots: Sequence[tuple[float, float, float]]) -> None:
    """모래 먼지. 외곽선까지 스스로 그린다"""
    def draw(c: Big) -> None:
        for x, y, r in spots:
            c.ell(x, y, r, r * 0.84, SAND, sep=INK, full=True, bias=0.05)
        px = np.array(c.cv.im)
        px[KFOOT:] = px[:, 0] = px[:, -1] = 0
        c.cv.im = Image.fromarray(px, "RGBA")
    over(a, draw)


def grains(a: Big, pts: Sequence[tuple[int, int]]) -> None:
    for i, (x, y) in enumerate(pts):
        a.grid(x, y, [[".kk.", "kcck", "kcdk", ".kk."], [".k.", "kck", ".k."]][i % 2], {"k": INK, "c": DIRT[5], "d": DIRT[3]})


# ---------------------------------------------------------------- 머리와 뿔
HORN = (  # (지나는 점, 굵기). 한 덩어리로 합쳐 칠한다
    (((-3, -8), (-13, -20), (-19, -32), (-20, -41)), (8, 6, 4.8, 4.6)),
    (((-20, -41), (-26, -46), (-32, -46)), (4.4, 4, 3.4)), (((-20, -41), (-15, -47), (-9, -48)), (4.4, 4, 3.4)),
    (((-31, -46), (-37, -46), (-43, -50)), (3.4, 2.7, 0.6)), (((-28, -47), (-30, -52), (-27, -58)), (3.2, 2.4, 0.6)),
    (((-12, -48), (-11, -53), (-14, -59)), (3.2, 2.4, 0.6)), (((-10, -48), (-4, -49), (2, -54)), (3.4, 2.7, 0.6)),
)
CREST_HORN = (
    (((86, 38), (82, 28)), (5.4, 3)), (((82, 28), (75, 25), (70, 17)), (3, 2.6, 0.6)), (((82, 28), (89, 23), (91, 13)), (3, 2.6, 0.6)),
)


def merged(a: Big, parts: Sequence[tuple[Sequence[Pt], Sequence[float]]], x: float = 0, y: float = 0, c: Ramp = HULL) -> np.ndarray:
    """갈래를 한 덩어리로 합쳐 칠한다. 따로 칠하면 이음매가 나뭇가지처럼 보인다"""
    m = np.zeros((a.h, a.w), bool)
    for q, r in parts:
        m |= along(a, [(x + u, y + v) for u, v in q], r)[0]
    return a.puff(m, c, 6, sep=INK, full=True, bias=0.06)


def prize(a: Big, x: float, y: float, deg: float, w: float, c: Ramp, sway: float, ln: float) -> None:
    """뿔에 묶은 우승 띠. deg는 뿔이 뻗은 쪽"""
    u, v = polar((0, 0), deg + 90, 1)
    p, q = (x + u * w, y + v * w), (x - u * w, y - v * w)
    # 끝이 바람에 흐른다. 위아래 띠와 겹치지 않게 한 가닥만 둔다
    e = polar(q, deg - 104 + sway, ln)
    n = polar((0, 0), deg, 2)
    a.limb([q, (mix(q, e, 0.35)[0] + n[0], mix(q, e, 0.35)[1] + n[1]), (mix(q, e, 0.7)[0] - n[0] * 0.6, mix(q, e, 0.7)[1] - n[1] * 0.6), e], [1.2, 1.6, 1.9, 2.2], c, sep=INK, full=True)
    a.limb([p, (x, y), q], [1.9, 2.1, 1.9], c, sep=INK, full=True, bias=0.1)


def horn(a: Big, x: float, y: float, sway: float = 0, ribbons: Sequence[int] = (0, 1, 2, 3)) -> None:
    """끝이 두 번 갈라진 큰 뿔. (x, y)는 머리 가운데"""
    def on(q: Sequence[Pt]) -> list[Pt]:
        return [(x + u, y + v) for u, v in q]

    m = merged(a, HORN, x, y)
    gloss(a, on(((-9, -17), (-16, -28), (-20.4, -38), (-26, -45.6), (-37, -46.6))), 1.0, m)
    gloss(a, on(((-18, -46), (-13, -49), (-5, -49.6))), 0.9, m)
    for i, (u, v, deg, w) in enumerate(((-6.6, -13, 130, 6.4), (-12.6, -21, 124, 5.4), (-17, -29, 114, 4.6), (-19.6, -37, 98, 4.4))):
        if i in ribbons:
            prize(a, x + u, y + v, deg, w, PRIZES[i], sway * (0.6 + i * 0.2), 12 + (i % 2) * 3)


def lash(a: Big, x: float, y: float, s: int, slant: float) -> None:
    """주황 털 눈썹. s는 바깥쪽. slant가 크면 안쪽이 내려가 성나 보인다"""
    p, q = (x - s * 5, y + slant), (x + s * 4, y - slant)
    # 치켜세우면 부엉이의 귀깃으로, 길게 내리면 콧수염과 이어져 물안경으로 보인다
    a.limb([p, mix(p, q, 0.5), q, (q[0] + s * 3, q[1] + 0.6)], [2.2, 3, 2.4, 0.6], BRISTLE, sep=INK, full=True, bias=0.15)
    for k in (0.35, 0.75):
        g = mix(p, q, k)
        a.line([(g[0], g[1] - 1), (g[0] + s * 1.6, g[1] + 2)], FOX[0])


def eye(a: Big, x: float, y: float, s: int, mood: str) -> None:
    if mood in ("firm", "grit", "meek"):
        m = a.ell(x, y, 5, 4.8, [IV[2], WHITE], sep=INK, full=True, bias=0.7)
        px, py, pr = {"firm": (-2, 1, 2.3), "grit": (-1.6, 0.8, 1.6), "meek": (2, -1.4, 2.2)}[mood]
        a.ell(x + px, y + py, pr, pr + 0.4, [INK], clip=m)
        a.px([(x + px - 1, y + py - 1)], WHITE)
        if mood == "firm":
            # 상대를 깔보는 반쯤 감은 눈꺼풀
            _, v = local(a, x, y)
            paint(a, m & (v < -2), LACQ[4])
            paint(a, m & (v >= -2) & (v < -1), INK)
    elif mood == "shut":
        a.ell(x, y, 5, 4.6, [LACQ[2], LACQ[3], LACQ[4]], sep=LACQ[0], full=True, bias=-0.1)
        a.limb([(x - 4.8, y + 1.6), (x, y + 3.6), (x + 4.8, y + 1.6)], [1, 1.1, 1], [INK])
    else:
        a.ell(x, y, 5, 5, [IV[2], WHITE], sep=INK, full=True, bias=0.7)
        for v in (-3, 3):
            a.limb([(x + s * 3.6, y + v), (x - s * 2.6, y)], [0.9, 0.9], [INK])


def general_head(
    a: Big, x: float, y: float, rot: float, mood: str, lips: str = "shut", sway: float = 0, ribbons: Sequence[int] = (0, 1, 2, 3), blush: bool = False,
) -> None:
    a.pose(rot, (x, y))
    # 빗살이 셋인 더듬이
    for bx, by, s in ((x - 14, y + 4, 180), (x + 14, y - 5, 30)):
        e = polar((bx, by), s, 7)
        a.limb([(bx, by), e], [1.3, 1.2], PLATE[1:4], sep=INK, full=True)
        for d in (-40, 0, 40):
            a.limb([e, polar(e, s + d, 4.6)], [1.1, 1.4], PLATE[2:], sep=INK, full=True)
    a.puff(a.shape([(x - 17, y - 4), (x - 11, y - 12), (x, y - 15), (x + 12, y - 12), (x + 18, y - 3), (x + 16, y + 9), (x + 7, y + 17), (x - 9, y + 17), (x - 17, y + 8)]), HULL, 9, sep=INK, full=True, bias=0.05)
    a.puff(a.shape([(x - 17, y - 2), (x - 9, y - 7), (x + 8, y - 7), (x + 13, y - 1), (x + 12, y + 9), (x + 6, y + 17), (x - 9, y + 17), (x - 16, y + 8)]), PLATE[:4], 7, sep=INK, full=True, bias=0.05)
    gloss(a, [(x + 5, y - 12), (x + 12, y - 9), (x + 15, y - 3)], 1.0)
    horn(a, x, y, sway, ribbons)
    # 다문 입이나 벌린 입
    if lips == "open":
        # 콧수염에 가리지 않게 턱까지 크게 벌린다
        m = a.ell(x - 3, y + 15.6, 9, 7.4, [RED[0]], sep=INK, full=True)
        a.ell(x - 2, y + 21.4, 5.6, 3, [ROSE[1], ROSE[2]], clip=m, bias=-0.1)
        a.limb([(x - 10, y + 13), (x + 4, y + 13)], [2, 2], [IV[3], WHITE], clip=m)
    elif lips == "grit":
        m = a.limb([(x - 8, y + 13), (x - 3, y + 13.6), (x + 3, y + 13)], [3.2, 3.4, 3], [IV[2], WHITE], sep=INK, full=True, bias=0.5)
        for u in (-7, -3, 1):
            a.line([(x + u, y + 9), (x + u, y + 18)], INK, m)
        a.line([(x - 12, y + 13.4), (x + 6, y + 13.4)], INK, m)
    elif lips == "wavy":
        a.limb([(x - 8, y + 14), (x - 5, y + 12.6), (x - 3, y + 14.4), (x, y + 12.6), (x + 3, y + 14)], [0.9] * 5, [INK])
    else:
        a.limb([(x - 6, y + 15), (x - 3, y + 14), (x + 1, y + 15)], [1, 1.1, 1], [INK])
    slant = {"firm": 2, "grit": 3, "shut": 0.6, "hurt": -1.6, "meek": -2.4}[mood]
    for u, s in ((-10, -1), (4, 1)):
        eye(a, x + u, y, s, mood)
        lash(a, x + u, y - (6.4 if mood != "meek" else 8), s, slant)
    if blush:
        for u in (-13, 9):
            a.limb([(x + u - 1.6, y + 7), (x + u + 1.6, y + 7)], [1.6, 1.6], [ROSE[1], ROSE[2]])
    # 끝을 말아 올린 콧수염
    d = 3 if mood == "meek" else 0
    for s in (-1, 1):
        r = (x - 3 + s * 1.6, y + 8.4)
        a.limb([r, (r[0] + s * 5, y + 10.8), (r[0] + s * 11, y + 11 + d), (r[0] + s * 16, y + 8.4 + d * 2.4)], [2.4, 2.7, 1.9, 0.5], BRISTLE, sep=INK, full=True, bias=0.15)
    a.ell(x - 3, y + 6, 4, 2.7, PLATE[2:], sep=INK, full=True, bias=0.2)
    a.px([(x - 5, y + 7), (x - 1, y + 7)], INK)
    a.pose()


# ---------------------------------------------------------------- 몸
def claws(a: Big, x: float, y: float, degs: Sequence[float], ln: float, far: bool = False) -> None:
    for d in degs:
        a.limb([(x, y), polar((x, y), d, ln * 0.6), polar((x, y), d + 8, ln)], [2.4, 2, 0.6], PLATE_FAR if far else [DIRT[1], BRASS[0], BRASS[1], BRASS[2]], sep=INK, full=True)


def king_foot(a: Big, x: float, y: float, far: bool) -> None:
    """땅을 짚은 넓적한 발. 앞에 발톱 셋"""
    nail = PLATE_FAR if far else [BRASS[0], BRASS[1], BRASS[2]]
    for u, v in ((-12, 1.6), (-10, 3.6), (-5, 4)):
        a.limb([(x + u + 5, y + v - 1), (x + u - 1.6, y + v)], [2.2, 0.8], nail, sep=INK, full=True)
    a.ell(x - 1.4, y + 1.4, 8.4, 4.6, PLATE_FAR if far else PLATE, sep=INK, full=True, bias=0.05)


def king_leg(a: Big, hip: Pt, knee: Pt, ankle: Pt, far: bool = False, degs: Sequence[float] = (), k: float = 1) -> None:
    """degs가 있으면 발끝을 들고 발톱을 편다"""
    hull, plate = (HULL_FAR, PLATE_FAR) if far else (HULL, PLATE)
    if degs:
        claws(a, *ankle, degs, 9 * k, far)
    else:
        king_foot(a, *ankle, far)
    a.limb([knee, mix(knee, ankle, 0.5), ankle], [6 * k, 5 * k, 4.2 * k], plate, sep=INK, full=True)
    for t in (0.5, 0.8):
        p = mix(knee, ankle, t)
        a.limb([p, (p[0] + 6 * k, p[1] - 2)], [1.7, 0.5], plate, sep=INK, full=True)
    m = a.limb([hip, mix(hip, knee, 0.5), knee], [10 * k, 10 * k, 7 * k], hull, sep=INK, full=True, bias=0.05)
    if not far:
        g = mix(hip, knee, 0.5)
        gloss(a, [(g[0] - 5 * k, g[1] - 5 * k), (g[0], g[1] - 6.4 * k), (g[0] + 5 * k, g[1] - 5 * k)], 1.0, m)


def king_arm(a: Big, sh: Pt, el: Pt, hd: Pt, far: bool = False, open_: Sequence[float] = (), k: float = 1) -> None:
    """갑옷 두른 위팔과 붕대를 감은 아래팔. open_이 있으면 손가락을 편다"""
    hull, plate = (HULL_FAR, PLATE_FAR) if far else (HULL, PLATE)
    a.limb([el, mix(el, hd, 0.5), hd], [6.4 * k, 6.6 * k, 4.6 * k], plate, sep=INK, full=True)
    w0, w1 = mix(el, hd, 0.62), mix(el, hd, 0.86)
    m = a.limb([w0, w1], [6 * k, 5.4 * k], [IV[0], IV[1], IV[2]] if far else [IV[1], IV[2], IV[3], WHITE], sep=INK, full=True)
    ux, uy = hd[0] - el[0], hd[1] - el[1]
    n = math.hypot(ux, uy) or 1
    t = ((a.xx - w0[0]) * ux + (a.yy - w0[1]) * uy) / n + 0.3 * ((a.xx - w0[0]) * uy - (a.yy - w0[1]) * ux) / n
    paint(a, m & ((t + 60) % 4 < 1), IV[0])
    if open_:
        claws(a, *hd, open_, 10 * k, far)
        a.ell(*hd, 5 * k, 4.8 * k, plate, sep=INK, full=True, bias=0.1)
    else:
        a.ell(*hd, 6.6 * k, 6.2 * k, plate, sep=INK, full=True, bias=0.1)
        if k > 0.7:
            # 쥔 손가락
            side = -1 if hd[0] <= el[0] else 1
            for v in (-2.6, 0.2, 3):
                a.line([(hd[0] + side * 6 * k, hd[1] + v * k), (hd[0] + side * 1.6 * k, hd[1] + v * k)], INK)
    a.limb([sh, mix(sh, el, 0.55), el], [8.6 * k, 8.4 * k, 6.6 * k], hull, sep=INK, full=True, bias=0.05)
    if not far:
        g = mix(sh, el, 0.6)
        gloss(a, [(g[0] - 3 * k, g[1] - 5 * k), (g[0] + 1, g[1] - 5.4 * k), (g[0] + 4 * k, g[1] - 3 * k)], 0.9)


def wing_case(a: Big) -> None:
    """등을 덮은 겉날개. 망토처럼 허리 뒤로 늘어진다"""
    m = a.puff(a.shape([(74, 44), (92, 41), (108, 50), (118, 68), (121, 88), (117, 106), (104, 112), (88, 96)]), HULL, 14, sep=INK, full=True, bias=0.06)
    a.limb([(94, 44), (105, 64), (109, 88), (106, 110)], [0.6] * 4, [HAIR[3]], clip=m)
    gloss(a, [(107, 54), (113, 66), (116, 80), (115.6, 90)], 1.5, m)
    # 아래에서 되비치는 붉은 기운
    a.limb([(119, 92), (115, 104), (106, 110)], [1, 1.2, 0.8], [LACQ[1], LACQ[2]], clip=m)


def belly(a: Big) -> None:
    """마디 진 배와 붉은 샅바"""
    m = a.puff(a.shape([(46, 58), (62, 50), (88, 52), (101, 68), (103, 90), (92, 107), (64, 109), (47, 100), (40, 80)]), PLATE, 14, sep=INK, full=True, bias=0.04)
    for y, d in ((70, 5), (81, 6)):
        a.fold([(38, y), (66, y + d), (104, y - 1)], m, PLATE, 1.1)
    # 허리에 두른 샅바. 꼬아 감은 결이 비스듬하다
    w = a.limb([(41, 91), (56, 97), (74, 99), (92, 97), (104, 90)], [5.4, 5.8, 6, 5.8, 5.2], SATBA, sep=INK, full=True, clip=m, bias=0.05)
    for x in range(44, 106, 8):
        a.tone(a.wedge([(x + 3, 88), (x - 2, 107)], 0.7, 0.6) & w, SATBA, -1)
    # 앞으로 늘어진 자락
    f = a.puff(a.shape([(58, 100), (76, 101), (75, 113), (70, 119), (62, 118), (57, 111)], False), SATBA, 5, sep=INK, full=True)
    a.fold([(65, 101), (64, 118)], f, SATBA, 0.9)


def knot(a: Big, x: float, y: float, sway: float = 0) -> None:
    """허벅지 옆에 묶은 샅바의 고"""
    for q in ([(x, y), (x + 5, y + 7), (x + 3 + sway, y + 15)], [(x, y), (x - 3, y + 8), (x - 6 + sway, y + 13)]):
        a.limb(q, [2, 2.6, 2.8], SATBA, sep=INK, full=True)
    for s in (-1, 1):
        a.ell(x + s * 4.4, y - 1, 4.2, 3, SATBA, rot=s * 24, sep=INK, full=True, bias=0.1)
    a.ell(x, y, 2.8, 2.8, SATBA, sep=INK, full=True, bias=0.15)


def yoke(a: Big) -> None:
    """어깨를 덮은 앞가슴 딱지와 그 위의 작은 뿔"""
    merged(a, CREST_HORN)
    m = a.puff(a.shape([(38, 60), (40, 45), (54, 35), (76, 31), (98, 35), (111, 48), (110, 62), (100, 68), (88, 62), (70, 58), (54, 62), (45, 68)]), HULL, 12, sep=INK, full=True, bias=0.06)
    gloss(a, [(60, 38), (72, 35), (86, 35.4), (96, 39)], 1.8, m)
    gloss(a, [(101, 43), (104, 47), (105.4, 51)], 1.4, m)
    # 가장자리를 두른 주황 털
    for i in range(9):
        t = i / 8
        x, y = 47 + t * 56, 65 - math.sin(t * math.pi) * 6
        a.limb([(x, y - 1), (x - 1, y + 5)], [2.2, 0.6], BRISTLE, sep=FOX[0], full=True)
    a.limb([(45, 63), (56, 59.4), (71, 57), (88, 59.6), (102, 64)], [1.3] * 5, HULL[1:4], sep=INK)


def breath(a: Big, x: int, y: int, k: int = 1) -> None:
    """콧김"""
    def draw(c: Big) -> None:
        for u, v, r in ((0, 0, 3.4), (-6, 1.4, 2.6), (-10.4, 0, 1.6)) if k else ((0, 0, 2.2), (-4, 1, 1.4)):
            c.ell(x + u, y + v, r, r * 0.86, [IV[2], IV[3], WHITE], sep=INK, full=True, bias=0.2)
    over(a, draw)


def hornking(name: str) -> Big:
    a = Ring()
    b = 1.6 if name == "breathe" else 0
    piv = (72.0, 104.0)
    rot, off = {"ready": (-15, (12, 5)), "strike": (-26, (-4, 0)), "cast": (-13, (10, 6)), "hurt": (15, (3, 1))}.get(name, (0, (0, b)))

    def body() -> None:
        a.pose(rot, piv, off)
        belly(a)
        a.pose()

    def at(x: float, y: float) -> Pt:
        a.pose(rot, piv, off)
        p = a.spot(x, y)
        a.pose()
        return p

    a.pose(rot, piv, off)
    wing_case(a)
    a.pose()
    if name in ("idle", "breathe"):
        king_leg(a, (54, 102), (31, 105), (32, 119.6), True, k=0.94)
        king_arm(a, (50, 70 + b), (25, 80 + b), (28, 97 + b * 0.5), True)
        body()
        king_leg(a, (90, 103), (112, 105), (114, 119.6), k=0.94)
        knot(a, 91, 96 + b)
        # 가운데 두 팔은 팔짱을 꼈다
        king_arm(a, (56, 72 + b), (54, 86 + b), (72, 80 + b), k=0.55)
        king_arm(a, (92, 72 + b), (93, 87 + b), (72, 85 + b), k=0.6)
        a.pose(0, piv, off)
        yoke(a)
        a.pose()
        king_arm(a, (103, 57 + b), (131, 70 + b), (113, 89 + b))
        general_head(a, 47, 60 + b, 0, "shut" if b else "firm", sway=-8 if b else 0)
    elif name == "ready":
        # 뿔을 눕혀 겨누고 뒷발로 모래를 긁는다
        king_leg(a, (64, 109), (44, 108), (44, 119.6), True)
        king_arm(a, at(50, 66), (38, 100), (27, 116), True)
        body()
        king_leg(a, (100, 108), (116, 103), (128, 116), degs=(200, 230, 170))
        knot(a, 104, 97, 4)
        king_arm(a, at(56, 74), (66, 98), (56, 105), k=0.55)
        king_arm(a, at(92, 76), (92, 98), (79, 104), k=0.6)
        a.pose(rot, piv, off)
        yoke(a)
        a.pose()
        king_arm(a, at(103, 58), (122, 56), (123, 76))
        general_head(a, 60, 82, -46, "grit", "grit", -20)
    elif name == "strike":
        # 앞발을 크게 내딛고 머리를 젖히며 뿔로 떠 넘긴다
        king_leg(a, (52, 104), (28, 100), (20, 119.6), True)
        king_arm(a, at(50, 66), (14, 82), (4, 96), True, (150, 190, 230))
        body()
        king_leg(a, (84, 105), (108, 104), (130, 119.6))
        knot(a, 88, 94, 8)
        king_arm(a, at(56, 74), (36, 94), (22, 94), k=0.55, open_=(150, 200))
        king_arm(a, at(92, 76), (74, 98), (60, 100), k=0.6)
        a.pose(rot, piv, off)
        yoke(a)
        a.pose()
        king_arm(a, at(103, 58), (116, 42), (134, 52))
        general_head(a, 36, 62, 4, "grit", "open", -30)
    elif name == "cast":
        king_leg(a, (64, 108), (46, 106), (60, 119.6), True)
        body()
        king_leg(a, (98, 108), (116, 106), (114, 119.6))
        knot(a, 102, 97, -3)
        king_arm(a, at(92, 76), (96, 96), (84, 102), k=0.6)
        a.pose(rot, piv, off)
        yoke(a)
        a.pose()
        king_arm(a, at(50, 62), (28, 86), (40, 115), True)
        general_head(a, 60, 70, -6, "grit", "open", 20)
        king_arm(a, at(104, 58), (108, 88), (84, 115), k=1.06)
    else:
        king_leg(a, (56, 104), (36, 98), (24, 107), True, (150, 175, 200))
        king_arm(a, at(50, 62), (40, 52), (27, 62), True, (110, 150, 190))
        body()
        king_leg(a, (88, 106), (104, 107), (100, 119.6))
        knot(a, 94, 98, 5)
        king_arm(a, at(56, 74), (48, 84), (38, 78), k=0.55, open_=(120, 180))
        king_arm(a, at(92, 74), (94, 88), (82, 82), k=0.6, open_=(120, 160))
        a.pose(rot, piv, off)
        yoke(a)
        a.pose()
        king_arm(a, at(103, 58), (130, 52), (132, 34), open_=(50, 90, 130))
        general_head(a, 62, 58, 20, "hurt", "open", 30, (1, 3))
    a = ringside(a)
    commotion(a, name)
    return a


def wave(a: Big, x: float, s: int, k: float = 1) -> None:
    """도르르 말리는 모래 물결. s는 말리는 쪽"""
    def on(q: Sequence[Pt]) -> list[Pt]:
        return [(x + s * u * k, 127 - v * k) for u, v in q]

    def draw(c: Big) -> None:
        m = c.puff(c.shape(on([(-26, -2), (-18, 12), (-8, 24), (4, 32), (15, 32), (21, 25), (18, 19), (12, 22), (8, 18), (9, 9), (16, -2)])), SAND, 8, sep=INK, full=True)
        for q in ([(-14, 4), (-4, 18), (8, 27), (16, 27)], [(-4, 2), (2, 12), (8, 20)]):
            c.fold(on(q), m, SAND, 1)
        px = np.array(c.cv.im)
        px[KFOOT:] = px[:, 0] = px[:, -1] = 0
        c.cv.im = Image.fromarray(px, "RGBA")
    over(a, draw)


def commotion(a: Big, name: str) -> None:
    """외곽선을 두른 뒤에 얹는 모래와 자국"""
    if name == "idle":
        breath(a, 15, 72, 0)
    elif name == "breathe":
        breath(a, 15, 74)
    elif name == "ready":
        sand(a, [(136, 116, 5), (139, 108, 3.4), (128, 121, 4.4), (120, 122, 3)])
        grains(a, [(136, 96), (128, 101), (140, 88), (132, 90)])
        breath(a, 28, 92)
    elif name == "strike":
        # 아래에서 위로 떠 올린 자국
        for r, t0, t1, w in ((72, 196, 142, 2.6), (62, 192, 156, 1.4)):
            q = [polar((60, 56), t, r) for t in np.linspace(t0, t1, 7)]
            a.limb(q, [0.4, w * 0.5, w * 0.9, w, w * 0.8, w * 0.5, 0.4], [STEEL[4], WHITE], bias=0.3)
        sand(a, [(0, 121, 4.4), (-7, 123, 2.6), (139, 121, 3.4)])
        grains(a, [(4, 70), (-6, 62), (-8, 108), (2, 112)])
    elif name == "cast":
        wave(a, 9, -1, 1.1)
        sand(a, [(28, 121, 4), (54, 122, 3), (72, 121, 4), (98, 121, 4)])
        wave(a, 128, 1, 0.66)
        grains(a, [(-10, 80), (2, 78), (14, 82), (136, 92), (128, 96), (-6, 68), (139, 84)])
    elif name == "hurt":
        def loose(c: Big) -> None:
            prize(c, 20, 26, 60, 3, PRIZES[0], 20, 10)
            prize(c, 116, 16, 120, 3, PRIZES[2], -20, 10)
        over(a, loose)
        for x, y in ((38, 30), (106, 26)):
            burst(a, x, y)


def flipped(name: str) -> Big:
    """등으로 누워 여섯 다리를 버둥거린다"""
    a = Ring()
    b = 1 if name == "breathe" else 0
    hurt = name == "hurt"
    rot = 7 if hurt else -2 if b else 2
    slip = (-4 if hurt else 0, 0)  # 기울면 등딱지가 칸 오른쪽 끝에 닿는다
    a.pose(rot, (92, 124), slip)
    # 그릇처럼 엎어진 등딱지
    m = a.puff(a.shape([(56, 92), (70, 88), (104, 86), (134, 88), (140, 98), (131, 114), (112, 123), (92, 124), (71, 118), (58, 106)]), HULL, 13, sep=INK, full=True, bias=0.06)
    a.limb([(78, 90), (82, 108), (94, 123)], [0.6] * 3, [HAIR[3]], clip=m)
    gloss(a, [(63, 104), (71, 112), (82, 118), (92, 119)], 1.5, m)
    a.limb([(134, 104), (124, 114), (108, 121)], [1, 1.3, 0.8], [LACQ[1], LACQ[2]], clip=m)
    a.pose()

    def at(x: float, y: float) -> Pt:
        a.pose(rot, (92, 124), slip)
        p = a.spot(x, y)
        a.pose()
        return p

    # 뒤쪽 세 다리
    far = {0: ((68, 62, 56, 50), (96, 58, 104, 42), (120, 66, 131, 54)), 1: ((66, 64, 68, 46), (96, 56, 86, 42), (120, 64, 120, 46)), 2: ((62, 60, 48, 54), (92, 54, 82, 38), (123, 62, 136, 58))}[2 if hurt else b]
    for i, (ex, ey, hx, hy) in enumerate(far):
        root = at((72, 95, 115)[i], 92)
        if i < 2:
            king_arm(a, root, (ex, ey), (hx, hy), True, (60, 100, 140), k=(0.95, 0.6)[i])
        else:
            king_leg(a, root, (ex, ey), (hx, hy), True, (60, 95, 130), k=0.86)
    # 하늘을 보는 배와 샅바
    a.pose(rot, (92, 124), slip)
    m = a.puff(a.shape([(60, 96), (66, 86), (80, 79), (100, 77), (122, 82), (132, 92), (128, 101), (100, 104), (70, 104)]), PLATE, 10, sep=INK, full=True, bias=0.08)
    for x in (80, 90):
        a.fold([(x, 76), (x + 3, 90), (x, 106)], m, PLATE, 1.1)
    w = a.limb([(104, 74), (108, 90), (104, 106)], [6, 6.4, 6], SATBA, sep=INK, full=True, clip=m, bias=0.08)
    for y in (78, 85, 92, 99):
        a.tone(a.wedge([(98, y + 3), (114, y - 2)], 0.7, 0.6) & w, SATBA, -1)
    a.puff(a.shape([(110, 80), (124, 84), (131, 90), (124, 97), (111, 98)], False), SATBA, 5, sep=INK, full=True)
    # 어깨 딱지의 앞깃
    q = a.puff(a.shape([(56, 100), (58, 86), (67, 79), (76, 80), (74, 92), (74, 106), (63, 110)]), HULL, 8, sep=INK, full=True, bias=0.08)
    gloss(a, [(62, 92), (64, 86), (69, 82)], 1.2, q)
    a.pose()
    # 앞쪽 세 다리
    near = {0: ((84, 70, 90, 56), (102, 78, 97, 66), (126, 76, 122, 58)), 1: ((80, 72, 74, 58), (103, 78, 110, 66), (127, 78, 133, 62)), 2: ((82, 66, 72, 48), (105, 74, 114, 60), (129, 74, 128, 56))}[2 if hurt else b]
    for i, (ex, ey, hx, hy) in enumerate(near):
        root = at((78, 99, 120)[i], 96)
        if i < 2:
            king_arm(a, root, (ex, ey), (hx, hy), False, (55, 95, 135), k=(1, 0.6)[i])
        else:
            king_leg(a, root, (ex, ey), (hx, hy), False, (55, 90, 125), k=0.86)
    general_head(a, 58 + slip[0], 93 + b, -84 + (6 if hurt else b * 3), "hurt" if hurt else "shut" if b else "meek", "open" if hurt else "wavy", 0, blush=True)
    a = ringside(a)
    if hurt:
        sand(a, [(136, 121, 4), (62, 122, 3)])
        grains(a, [(20, 70), (30, 62), (140, 112)])
        for x, y in ((24, 50), (112, 32)):
            burst(a, x, y)
    else:
        for i, (x, y) in enumerate(((30, 72), (22, 80))):
            a.grid(x - (i if b else 0),y - (2 if b else 0), [".k..", "kbk.", "kbbk", "kBbk", ".kk."], {"k": INK, "b": BLUE[4], "B": WHITE})
        # 흔들리는 자국
        for q in ([(142, 104), (141, 112), (137, 118)], ):
            a.limb(q, [0.8] * 3, [IV[2]])
    return a


# ================================================================ 노리개
def charm() -> Cv:
    """투구뿔. 붉은 띠를 묶은 작은 뿔. 24x24"""
    a = Big(24, 24)
    # 어두운 바탕의 작은 칸에서도 보이게 왕의 뿔보다 한 단계 밝다
    m = merged(a, [
        (((12, 17.6), (10.8, 14), (11, 9)), (3.4, 3, 2.2)),
        (((11, 9), (6.6, 8), (2.4, 5)), (2.2, 1.6, 0.6)), (((8, 8), (6.8, 4.6), (8, 1.6)), (1.7, 1.2, 0.6)),
        (((11, 9), (15.6, 8), (20.6, 5)), (2.2, 1.6, 0.6)), (((14, 8), (15.4, 4.6), (14.2, 1.6)), (1.7, 1.2, 0.6)),
    ], c=HAIR)
    a.line([(9.4, 18), (9, 13), (10, 9), (7, 7)], IV[3], m)
    a.poly([(7, 19), (16, 19), (16, 21), (7, 21)], BRASS[2], sep=INK, full=True)
    a.line([(7, 19), (14, 19)], BRASS[3])
    a.line([(8, 21), (16, 21)], BRASS[1])
    # 옆으로 흘러내린 붉은 띠
    for q in ([(14, 14), (18, 12.6), (21, 14.6)], [(14, 14.6), (17, 17), (20.4, 18.4)]):
        a.limb(q, [1, 1.3, 1.3], RED[1:], sep=INK, full=True)
    a.limb([(8, 14.4), (13.6, 13.6)], [1.5, 1.5], RED[1:], sep=INK, full=True, bias=0.1)
    a.ell(14, 13.8, 1.7, 1.7, RED[1:], sep=INK, full=True, bias=0.3)
    return a.outline().cv


# ================================================================ 저장
MOBS: dict[str, Callable[[int], Big]] = {
    "pinecat": pinecat, "pinecone": pinecone, "treesquirrel": treesquirrel, "woodpecker": woodpecker,
}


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
    """밝은 바탕과 어두운 바탕, 1배, 검은 윤곽을 한 장에 모은다"""
    light, dark = "#606c3c", "#30281f"
    page = Image.new("RGBA", (KW * 12, 192 * 4 + KH * 12 + KH * 2 + 20), rgba(dark))

    def put(im: Image.Image, x: int, y: int, k: int, bg: str) -> None:
        cell = Image.new("RGBA", im.size, rgba(bg))
        cell.alpha_composite(im)
        page.paste(cell.resize((im.width * k, im.height * k), Image.Resampling.NEAREST), (x, y))

    def black(im: Image.Image) -> Image.Image:
        px = np.array(im)
        px[px[:, :, 3] > 0] = rgba(INK)
        return Image.fromarray(px, "RGBA")

    half = [big.crop((KW * 3 * i, KH * j, KW * 3 * (i + 1), KH * (j + 1))) for i, j in ((0, 0), (1, 0), (0, 1))]
    put(small.crop((0, 0, 192, 192)), 0, 0, 4, light)
    put(small.crop((192, 0, 240, 192)), 768, 0, 4, light)
    put(small.crop((0, 0, 144, 192)), 970, 0, 4, dark)
    put(icon, 1550, 0, 7, light)
    put(icon, 1550, 176, 7, dark)
    put(icon, 1550, 352, 1, light)
    for i, im in enumerate(half):
        put(im, 0, 768 + i * KH * 4, 4, dark if i == 1 else light)
    y = 768 + KH * 12 + 10
    put(half[0], 0, y, 1, light)
    put(half[1], 0, y + KH, 1, dark)
    put(half[2], KW * 3 + 5, y, 1, dark)
    put(black(big).crop((0, 0, KW * 3, KH)), KW * 3 + 5, y + KH, 1, light)
    for i, (im, bg) in enumerate(((small, light), (small, dark), (black(small), light))):
        put(im, KW * 6 + 10 + i * 245, y, 1, bg)
    out.mkdir(parents=True, exist_ok=True)
    page.convert("RGB").save(out / "all.png")
    for i, im in enumerate(half):
        preview(im, out / f"king_{i}.png", 4, dark if i == 1 else light)
    for name, bg in (("grass", light), ("cave", dark)):
        preview(small, out / f"mobs_{name}.png", 6, bg)
    preview(icon, out / "charm.png", 14, light)


def main() -> None:
    small = sheet([[draw(f).cv for f in range(5)] for draw in MOBS.values()], 48, 48)
    kings = [[hornking(n).cv for n in COLS[0]], [flipped(n).cv for n in COLS[1]]]
    big, icon = sheet(kings, KW, KH), charm().im
    if "--preview" in sys.argv:
        show(Path(sys.argv[sys.argv.index("--preview") + 1]), small, big, icon)
    check("mobs_pinepass", small)
    for cols, row in zip(COLS, kings):
        for n, cv in zip(cols, row):
            inspect_king(f"hornking {n}", cv)
    for n, im in (("boss_hornking", big), ("charm", icon)):
        assert not off_palette(im), f"{n}: 팔레트 밖 색 {off_palette(im)}"
    top = int(np.nonzero(np.array(kings[0][0].im)[:, :, 3])[0].min())
    save(small, "mobs_pinepass.png", {"fw": 48, "fh": 48, "rows": list(MOBS)})
    save(big, "boss_hornking.png", {
        "fw": KW, "fh": KH, "ox": 76 + LEFT, "oy": KFOOT + 1, "tall": KFOOT + 1 - top,
        "rows": [{c: i for i, c in enumerate(cols)} for cols in COLS],
    })


if __name__ == "__main__":
    main()
