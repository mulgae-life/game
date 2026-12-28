"""곁 사냥터 "연 날리는 언덕": 가오리연, 방패연, 얼레, 새끼용과 왕 연 날리는 용, 용 비늘 노리개.

실행: python3 tools/art/den_kitehill.py [--preview 폴더]
결과: public/assets/mobs_kitehill.png/json(48x48, 다섯 칸씩 다섯 줄. 다섯째 줄은 딸꾹질하는 새끼용)
      public/assets/boss_kitedragon.png/json(192x160, 일곱 칸)
몹의 칸은 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다.
"""
from __future__ import annotations

import math
import sys
from contextlib import contextmanager
from pathlib import Path
from typing import Callable, Iterator, Sequence

import numpy as np
from PIL import Image, ImageDraw

from boss_kit import Big, finish, plug, polar
from den_carpfalls import Tube, lay as tube
from den_cloudsea import blob, cloud, drop, mix, over, part, puffs, recolor, slab, star4, streak
from mob_kit import _L, WHITE, Pt, Ramp, face, paint
from pix import INK, PAL, Cv, off_palette, rgba, save, sheet

P = PAL
IV, DIRT, PAPER, RED, BRASS, BLUE = P["ivory"], P["dirt"], P["paper"], P["red"], P["brass"], P["blue"]
TEAL, WATER, STEEL, NIGHT, ROSE, FIRE = P["teal"], P["water"], P["steel"], P["night"], P["rose"], P["fire"]
LACQ, HEAL, FOX, GLOW = P["lacquer"], P["heal"], P["fox"], P["glow"][0]

FW = FH = 48
FOOT = 45  # 몹의 발바닥 외곽선이 놓이는 줄
KW, KH = 192, 160
KFOOT = 157  # 왕의 바닥선. 떠 있는 왕 대신 늘어진 연줄이 닿는다
KING_X = 100

JADE = [WATER[0], TEAL[0], TEAL[1], TEAL[2], TEAL[3]]
JADE_FAR = [WATER[0], TEAL[0], TEAL[1], TEAL[2]]
GOLD = [BRASS[0], BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
BELLY = [BRASS[1], BRASS[1], BRASS[2], BRASS[3], FIRE[4]]  # 옥빛 비늘의 명암을 금빛 배로 옮길 때 쓴다
CORAL = [RED[0], RED[1], RED[2], RED[3], FOX[3]]
SNOW = [NIGHT[4], STEEL[3], STEEL[4], WHITE]
HORN = [DIRT[2], PAPER[1], PAPER[3], GLOW]
ROPE = [DIRT[3], PAPER[2], IV[3], WHITE]
FLUSH = [RED[0], ROSE[0], ROSE[1], ROSE[2], GLOW]
WOOD = [LACQ[0], LACQ[2], LACQ[3], LACQ[4], FOX[2]]
# 색동 한 줄의 차례
DAN = [RED[2], FIRE[3], HEAL[1], BLUE[3], IV[3]]
DAN_DIM = [RED[1], FOX[2], HEAL[0], BLUE[2], IV[2]]


# ================================================================ 함께 쓰는 붓
def dan(a: Big, pts: Sequence[Pt], w: float, step: float = 4, ph: float = 0, end: float | None = None) -> None:
    """색동 띠. 길이를 따라 다섯 빛이 돌고 아랫단은 한 단계 어둡다"""
    rr = [w] * (len(pts) - 1) + [w if end is None else end]
    m = part(a, pts, rr, [IV[3]])
    t = tube(a, pts, rr)
    k = (np.floor((t.run + ph) / step) % len(DAN)).astype(int)
    for i, (lit, dim) in enumerate(zip(DAN, DAN_DIM)):
        paint(a, m & (k == i), lit)
        paint(a, m & (k == i) & (t.u > 0.35), dim)


def cord(a: Big, pts: Sequence[Pt], w: float = 2.2, twist: float = 4.5) -> np.ndarray:
    """꼬아 만든 무명줄"""
    m = part(a, pts, [w] * len(pts), ROPE, bias=0.16)
    t = tube(a, pts, [w] * len(pts))
    paint(a, m & ((t.run + t.u * w * 1.1) % twist < 1), ROPE[0])
    return m


# ================================================================ 가오리연
RAY_C = {"k": INK, "w": WHITE, "r": RED[2], "m": RED[0], "t": ROSE[2], "l": STEEL[3]}
RAY_FACE = {
    # 한쪽 눈썹만 치켜 올린 웃음
    "smug": [
        "kkk........",
        "...k...kkkk",
        ".........k.",
        "kkkkk.kkkkk",
        "kkwwk.kkwwk",
        "kkwwk.kkwwk",
        ".www...www.",
        "...........",
        "k........k.",
        ".kk...kkk..",
        "...kkk.....",
    ],
    "shut": [
        "kkk........",
        "...k...kkkk",
        ".........k.",
        "...........",
        "...........",
        "kkkkk.kkkkk",
        ".k.k...k.k.",
        "...........",
        "k........k.",
        ".kk...kkk..",
        "...kkk.....",
    ],
    "gulp": [
        "kk......kk.",
        "..kk..kk...",
        "...........",
        "kkkkk.kkkkk",
        "kwwkk.kwwkk",
        "kwwkk.kwwkk",
        ".www...www.",
        "...........",
        "...kkkk....",
        "..kmmmmk...",
        "...kkkk....",
    ],
    "dive": [
        "kk.......kk",
        ".kkk...kkk.",
        "kkkkk.kkkkk",
        "kkwwk.kkwwk",
        ".www...www.",
        "...........",
        "kkkkkkkkkk.",
        "kwwkwwkwwk.",
        "kmmmmmmmmk.",
        ".kmttttmk..",
        "..kkkkkk...",
    ],
    "ouch": [
        "kk.......kk",
        ".kkk...kkk.",
        "...kk.kk...",
        ".kkk...kkk.",
        "kk.......kk",
        "...........",
        "..kkkkk....",
        ".kmtttmk...",
        "..kkkkk....",
    ],
}


def ray(a: Big, x: float, y: float, rot: float, mood: str, wide: float = 17, tall: float = 13, bow: float = 0, slim: float = 1) -> None:
    """마름모 연. 날개 끝이 가오리처럼 살짝 들리고, 휜 대나무 활이 양 끝을 잇는다. bow는 배가 부푼 정도"""
    a.pose(rot, (0, 0), (x, y))
    w = wide * slim
    top, bot, lft, rgt = (0, -tall), (0, tall + 1), (-w, -2 - bow), (w, -2 - bow)
    edge = [top, (-w * 0.52, -tall * 0.62), lft, (-w * 0.44, tall * 0.5), bot, (w * 0.44, tall * 0.5), rgt, (w * 0.52, -tall * 0.62)]
    # 날개 끝의 종이 술
    for (tx, ty), s in ((lft, -1), (rgt, 1)):
        for k in (0, 2.6):
            part(a, [(tx * 0.9, ty + 1), (tx + s * 1.4, ty + 3.6 + k * 0.4), (tx + s * (0.4 - k * 0.7), ty + 7 + k * 0.6)], [1, 1, 0.6], [RED[2], RED[3]])
    m = a.poly(edge, IV[3], sep=INK, full=True)
    paint(a, m & a.poly_mask([top, rgt, bot]), IV[2])
    # 활 위쪽은 쪽빛으로 물들인 이마
    arch = [lft, (-w * 0.5, -tall * 0.4 - bow * 0.4), (0, -tall * 0.5), (w * 0.5, -tall * 0.4 - bow * 0.4), rgt]
    cap = m & a.poly_mask([top, *edge[1:3], *arch, *edge[6:]])
    paint(a, cap, BLUE[3])
    paint(a, cap & a.poly_mask([top, rgt, (0, 0)]), BLUE[2])
    a.line([edge[1], top], BLUE[4], m)
    a.line([edge[1], lft], BLUE[4], m)
    # 종이 너머로 비치는 세로살과 활
    a.line([top, bot], PAPER[1], m)
    a.line(arch, FOX[3], m)
    a.pose()
    fx, fy = x + math.sin(math.radians(rot)) * -2.4 - 1, y + 1.6
    face(a, fx, fy, RAY_FACE[mood], RAY_C)
    for d in (-8.4, 7.6) if mood in ("smug", "shut") else ():
        paint(a, m & (np.hypot(a.xx - fx - d, (a.yy - fy - 3)) < 1.7), RED[2])


def wavy(x: float, y: float, deg: float, ln: float, amp: float, ph: float) -> list[Pt]:
    """바람에 물결치는 꼬리 한 가닥. deg는 뻗는 쪽"""
    q = []
    for i in range(7):
        k = i / 6
        q.append(polar(polar((x, y), deg, ln * k), deg + 90, amp * min(1, k * 2) * math.sin(k * 6.6 + ph)))
    return q


def tails(a: Big, x: float, y: float, fan: Sequence[tuple[float, float]], ph: float, amp: float = 2) -> None:
    """색동 꼬리 셋. fan은 가닥마다의 방향과 길이"""
    for i, (deg, ln) in enumerate(fan):
        dan(a, wavy(x, y, deg, ln, amp, ph + i * 0.7), 1.5, 4, i * 7)


def stingkite(f: int) -> Big:
    a = Big(FW, FH)
    if f in (0, 1):
        b = f * -2
        tails(a, 22, 28 + b, [(10, 24), (-8, 24), (-26, 23)], f * 3.1)
        ray(a, 19.4, 16 + b, -14 + f * 7, "shut" if f else "smug")
    elif f == 2:
        # 몸을 뒤로 젖혀 배로 바람을 받는다
        tails(a, 20, 28, [(2, 25), (-18, 25), (-42, 16)], 1.2, 1.4)
        ray(a, 26, 16, 24, "gulp", 17, 13, 4)
    elif f == 3:
        # 날개를 접고 머리부터 비스듬히 내리꽂힌다
        tails(a, 28, 17, [(52, 21), (32, 20), (8, 18)], 0, 1.6)
        ray(a, 18, 24, -118, "dive", 16, 16, 3, 0.92)
    else:
        ray(a, 23, 19, 8, "ouch", 17, 15)
        # 꼬리 셋이 얼굴을 칭칭 감았다. 눈은 가닥 사이로, 꼭지는 가닥 위로 남겨야 연으로 읽힌다
        dan(a, [(25, 31), (36, 28), (42, 20), (36, 13.4), (22, 11.6), (7, 14)], 1.5, 4)
        dan(a, [(25, 31), (14, 33), (8, 28), (14, 25), (26, 25.6), (37, 23), (44, 26)], 1.5, 4, 8)
        dan(a, [(25, 31), (29, 35), (36, 34), (43, 37)], 1.5, 4, 13)
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(2, 12), (6, 13), (9, 12)], [(1, 19), (6, 20), (10, 19)], [(3, 26), (8, 26)]])
    elif f == 3:
        streak(a, [[(20, 4), (25, 8)], [(29, 34), (35, 29)], [(24, 40), (29, 36)]])
        streak(a, [[(2, 37), (5, 38)], [(10, 40), (9, 43)]], BRASS[3])
    elif f == 4:
        star4(a, 6, 6)
        star4(a, 42, 9)
    return a


# ================================================================ 방패연
SHIELD_C = {"k": INK, "w": WHITE, "y": FIRE[3], "n": BLUE[1]}
SHIELD_EYES = {
    "glare": [
        "nn..........nn",
        "nnnnn....nnnnn",
        ".nnnnn..nnnnn.",
        "kwwwwk..kwwwwk",
        "kkkwwk..kkkwwk",
        "kkkwwk..kkkwwk",
        ".kkkk....kkkk.",
    ],
    "shut": [
        "..............",
        "nnnnn....nnnnn",
        "nnnnnn..nnnnnn",
        "..............",
        "k....k..k....k",
        "kkkkkk..kkkkkk",
        ".kkkk....kkkk.",
    ],
    "firm": [
        "nnn........nnn",
        "nnnnnn..nnnnnn",
        "..nnnnnnnnnn..",
        "kwwnnk..knnwwk",
        "kkkwwk..kkkwwk",
        ".kkkk....kkkk.",
    ],
    "ouch": [
        "nn..........nn",
        ".nnnn....nnnn.",
        "kk..........kk",
        ".kkk......kkk.",
        "...kk....kk...",
        ".kkk......kkk.",
        "kk..........kk",
    ],
}


PALM = [
    ".k.k.k....",
    "kwkwkwk...",
    "kwgwgwkkk.",
    "kwgwgwkwk.",
    "kwwwwwwwk.",
    "kwwwwwwk..",
    "kwwwwwwk..",
    ".kddddk...",
    "..kkkk....",
]


def mitt(a: Big, x: float, y: float, s: int = -1, open_: bool = True) -> None:
    """종이로 오린 손. 손가락 하나만 세우면 욕으로 보이므로 손바닥을 활짝 편다. s는 엄지가 있는 쪽"""
    if not open_:
        blob(a, x, y, 3.2, 3, [IV[1], IV[2], IV[3], WHITE], bias=0.1)
        return
    c = Cv(10, len(PALM)).grid(0, 0, PALM, {"k": INK, "w": WHITE, "d": IV[2], "g": IV[0]})
    im = c.im if s > 0 else c.im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    a.cv.paste(im, math.floor(x + 0.5) - (4 if s > 0 else 5), math.floor(y + 0.5) - 4)


def shield(a: Big, x: float, y: float, rot: float, mood: str, w: float = 14.5, h: float = 16.5, skew: float = 0, crush: float = 0) -> None:
    """네모난 연. 한가운데 둥근 구멍은 뒤가 비친다. crush는 쭈그러진 정도"""
    a.pose(rot, (0, 0), (x, y))
    c = crush
    tl, tr, bl, br = (-w, -h + skew), (w, -h - skew), (-w + c * 0.6, h + skew * 0.6 - c), (w - c, h - skew * 0.6)
    # 윗살이 활처럼 휘어 이마가 불룩하다
    if c:
        edge = [tl, (-w * 0.5, -h - 2 + c * 0.4), (0, -h + c * 0.7), (w * 0.55, -h - 2), tr, (w - c * 1.1, -h * 0.4), (w + 0.6, 0), (w - c, h * 0.5), br, (w * 0.35, h - c), (-w * 0.2, h + 1), bl, (-w + c, h * 0.35), (-w - 0.4, -h * 0.05), (-w + c * 0.8, -h * 0.5)]
    else:
        edge = [tl, (-w * 0.5, -h - 1.4 + skew * 0.5), (0, -h - 2), (w * 0.5, -h - 1.4 - skew * 0.5), tr, br, bl]
    m = a.poly(edge, IV[3], sep=INK, full=True)
    paint(a, m & a.poly_mask([(0, -h - 4), (w + 4, -h - 4), (w + 4, h + 4), (0, h + 4)]), IV[2])
    # 아래 두 귀퉁이의 물들인 종이
    paint(a, m & a.poly_mask([(-w - 2, h * 0.36), (-2, h + 3), (-w - 2, h + 3)]), BLUE[3])
    paint(a, m & a.poly_mask([(w + 2, h * 0.36), (2, h + 3), (w + 2, h + 3)]), HEAL[1])
    # 종이 너머로 비치는 엇살 둘
    hole = (0.0, h * 0.34)
    for p in (tl, tr, bl, br):
        a.line([p, hole], PAPER[1], m)
    a.line([tl, *edge[1:4], tr], FOX[2], m)
    if c:
        # 구겨진 금
        for q in ([(-w, -h * 0.5), (-w * 0.5, -h * 0.3), (-w * 0.7, 0)], [(w, -h * 0.6), (w * 0.62, -h * 0.1), (w, h * 0.1)], [(-w, h * 0.6), (-w * 0.5, h * 0.75), (-w * 0.3, h)], [(w * 0.2, h), (w * 0.5, h * 0.8), (w, h * 0.6)]):
            a.line(q, IV[1], m)
    # 이마의 붉은 반달
    mx, my = a.at(0, -h - 0.6)
    paint(a, m & (np.hypot(a.xx - mx, a.yy - my) < 5.8), RED[2])
    paint(a, m & (np.hypot(a.xx - mx, a.yy - my) < 5.8) & (a.xx > mx + 1.6), RED[1])
    # 구멍 둘레의 대나무 테
    hx, hy = a.at(*hole)
    d = np.hypot((a.xx - hx) * (1 + c * 0.05), (a.yy - hy) * (1 + c * 0.09))
    paint(a, m & (d < 8.2), DIRT[2])
    paint(a, m & (d < 7.6), FOX[3])
    paint(a, m & (d < 7.6) & (a.xx + a.yy > hx + hy + 3), FOX[2])
    px = np.array(a.cv.im)
    px[d < 5.7] = 0
    a.cv.im = Image.fromarray(px, "RGBA")
    a.cv.d = ImageDraw.Draw(a.cv.im)
    a.pose()
    ex, ey = x + math.sin(math.radians(rot)) * h * 0.36 - (0.6 if not c else 0), y - h * 0.36
    face(a, ex, ey, SHIELD_EYES[mood], SHIELD_C)


def fringe(a: Big, p: Pt, q: Pt, sway: float, ln: float = 6) -> None:
    """밑단에 늘어진 색동 술. 둘만 달면 두 다리로 보여 다섯 가닥을 나란히 단다"""
    for i in range(5):
        x, y = mix(p, q, i / 4)
        h = ln * (0.8 if i % 2 else 1.1)
        part(a, [(x, y), (x + sway * 0.3, y + h * 0.6), (x + sway, y + h)], [1.2, 1.2, 0.9], [DAN_DIM[i], DAN[i]], bias=0.2)


def shieldkite(f: int) -> Big:
    a = Big(FW, FH)
    if f in (0, 1):
        b = f * -1.6
        s = 3 if f else -2
        fringe(a, (12, 34 + b), (35, 34 + b), s)
        shield(a, 23.5, 19 + b, 0, "shut" if f else "glare", 14, 15.6)
        # 팔은 연의 앞면에서 나온다. 테두리에서 시작하면 손만 떠 보인다
        for d in (-1, 1):
            part(a, [(23.5 + d * 10.6, 22 + b), (23.5 + d * 14, 24 + b + f * 2), (23.5 + d * 18, 21 + f * 3)], [1.9, 1.9, 1.7], [BLUE[2], BLUE[3]])
        mitt(a, 5, 19 + f * 3, 1)
        mitt(a, 42, 19 + f * 3, -1)
    elif f == 2:
        # 두 팔을 가슴 앞에 모아 버틴다
        fringe(a, (13, 32), (36, 34), 4)
        shield(a, 25.5, 18.6, 5, "firm", 14, 15.6)
        part(a, [(10, 21), (9, 28), (20, 30)], [1.9, 1.9, 1.7], [BLUE[2], BLUE[3]])
        part(a, [(40, 22), (41, 29), (30, 27)], [1.9, 1.9, 1.7], [BLUE[2], BLUE[3]])
        mitt(a, 29, 27, 1, False)
        mitt(a, 21, 30, -1, False)
    elif f == 3:
        # 몸째 밀어붙인다
        fringe(a, (17, 36), (40, 31), 6, 4)
        shield(a, 22, 19, -13, "firm", 15, 17, 1.4)
        # 팔은 둘뿐이다. 둘 다 앞으로 뻗는다
        part(a, [(15, 28), (10, 31), (5, 30)], [1.9, 1.9, 1.8], [BLUE[2], BLUE[3]])
        mitt(a, 5, 29, 1)
        part(a, [(12, 16), (8, 15), (5, 13)], [1.9, 1.9, 1.8], [BLUE[2], BLUE[3]])
        mitt(a, 5, 11, 1)
    else:
        # 구멍으로 바람이 새어 쭈글쭈글하다
        fringe(a, (13, 31), (32, 32), -3, 6)
        shield(a, 24, 19, 7, "ouch", 14, 15.6, 0, 3.4)
        part(a, [(14, 21), (9, 21), (6.4, 26)], [1.8, 1.7, 1.6], [BLUE[2], BLUE[3]])
        part(a, [(34, 24), (39, 24), (41.6, 19)], [1.8, 1.7, 1.6], [BLUE[2], BLUE[3]])
        mitt(a, 6, 27, 1)
        mitt(a, 42, 16, -1)
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 3:
        streak(a, [[(39, 7), (46, 5)], [(40, 14), (46, 13)], [(41, 21), (46, 20)]])
        streak(a, [[(1, 20), (3, 19)], [(1, 36), (4, 34)]], BRASS[3])
    elif f == 2:
        streak(a, [[(4, 14), (6, 16)], [(3, 22), (6, 23)], [(46, 14), (44, 16)]])
    elif f == 4:
        streak(a, [[(21, 24), (17, 26), (10, 38), (5, 39)], [(26, 26), (22, 34), (20, 41), (15, 42)], [(28, 27), (31, 40), (28, 43)]])
        star4(a, 5, 7)
        star4(a, 44, 6)
    return a


# ================================================================ 얼레
THREAD = [STEEL[2], IV[2], IV[3], WHITE]
REEL_C = {"k": INK, "w": WHITE, "m": RED[0], "t": ROSE[1], "l": FOX[3]}
REEL_FACE = {
    "boss": [
        "kkk....kkk",
        "kkkkk.kkkk",
        "wkkww.kkww",
        "wkkww.kkww",
        "..........",
        ".kkkkkk...",
        "k......k..",
    ],
    "shut": [
        "..........",
        "kkkkk.kkkk",
        "..........",
        "kkkkk.kkkk",
        "..........",
        ".kkkkkk...",
        "k......k..",
    ],
    "yell": [
        "kk......kk",
        "wkkk..kkkw",
        "wkkww.wkkw",
        ".www...ww.",
        ".kkkkkk...",
        ".kmmmmk...",
        ".kmttmk...",
        "..kkkk....",
    ],
    "dizzy": [
        "kk......kk",
        ".kkk..kkk.",
        "...k..k...",
        ".kkk..kkk.",
        "kk......kk",
        "..kkkk....",
        ".kmttmk...",
        "..kkkk....",
    ],
}


def reel_head(a: Big, x: float, y: float, mood: str, tilt: float = 0) -> None:
    """위로 솟은 자루가 머리다. 이마에 땀띠를 맸다"""
    a.pose(tilt, (0, 0), (x, y))
    # 땀띠 매듭이 뒤로 날린다
    for d in (0, 3):
        part(a, [(6, -3), (10, -4 + d), (13, -2 + d * 1.5)], [1.2, 1.4, 1.2], [RED[1], RED[2]])
    m = slab(a, [(-6, -5.4), (-4, -7), (4, -7), (6, -5.4), (6.4, 6), (-6.4, 6)], [LACQ[3], LACQ[4], FOX[2], FOX[3]], 5, bias=0.06)
    band = m & a.poly_mask([(-9, -5), (9, -5), (9, -2.6), (-9, -2.6)])
    paint(a, band, RED[2])
    paint(a, band & (a.xx < a.at(-1, 0)[0]), RED[3])
    a.pose()
    face(a, x - 0.6, y + 2.2, REEL_FACE[mood], REEL_C)


def board(a: Big, x: float, y: float, w: float, tilt: float = 0) -> None:
    """실이 흘러내리지 않게 막는 위아래 널"""
    a.pose(tilt, (0, 0), (x, y))
    # 머리와 같은 나무빛이면 한 덩이로 뭉친다. 왕의 얼레처럼 붉은 칠에 놋쇠 징을 박는다
    m = slab(a, [(-w, -1), (w, -1), (w, 1), (-w, 1)], [RED[2]], 2.4)
    a.line([(-w, -1), (w, -1)], RED[3], m)
    a.line([(-w, 1), (w, 1)], RED[1], m)
    a.px([(-w * 0.72, 0), (0, 0), (w * 0.72, 0)], BRASS[3])
    a.pose()


def belly(a: Big, x: float, y: float, rx: float, ry: float, tilt: float = 0) -> None:
    """굵게 감긴 흰 실. 비낀 결 몇 줄로만 감긴 것을 알린다"""
    a.pose(tilt, (0, 0), (x, y))
    m = a.puff(a.shape([(-rx * 0.72, -ry), (rx * 0.72, -ry), (rx, 0), (rx * 0.72, ry), (-rx * 0.72, ry), (-rx, 0)]), THREAD, 7, sep=INK, full=True, bias=0.16)
    # 눕히면 널빤지로, 엇걸면 벽돌로 보인다. 한쪽으로 가파르게 기울여 감긴 실로 읽히게 한다
    for k in np.arange(-ry - 2, ry + 9, 3.6):
        a.line([(-rx - 1, k + 2), (-rx * 0.3, k + 0.6), (rx * 0.4, k - 2), (rx + 1, k - 5)], IV[1], m)
    a.pose()


def twig(a: Big, pts: Sequence[Pt]) -> None:
    """가는 나무 팔과 주먹"""
    part(a, pts, [1.5] * len(pts), [LACQ[3], LACQ[4], FOX[2]])
    blob(a, *pts[-1], 2.4, 2.4, [LACQ[4], FOX[2], FOX[3]])


def whip(a: Big, pts: Sequence[Pt], knot: bool = True) -> None:
    part(a, pts, [0.9] * len(pts), [IV[2], WHITE], bias=0.3)
    if knot:
        blob(a, *pts[-1], 1.7, 1.7, [IV[2], WHITE])


def peg(a: Big, x: float, y0: float, y1: float, dx: float = 0) -> None:
    """아래로 나온 자루가 외다리다. 끝에 짚신을 신었다"""
    part(a, [(x, y0), (x + dx, y1 - 3)], [2.6, 2.6], [LACQ[3], LACQ[4], FOX[2]])
    m = part(a, [(x + dx + 2.4, y1 - 1), (x + dx - 3.4, y1 - 1)], [1.7, 1.7], [PAPER[0], PAPER[2], PAPER[3]])
    a.px([(x + dx - 1, y1 - 2), (x + dx + 1.4, y1 - 2)], RED[2])
    paint(a, m & (a.yy > y1 - 0.8), PAPER[0])


def reelspool(f: int) -> Big:
    a = Big(FW, FH)
    if f in (0, 1):
        b = f * 1.4
        peg(a, 26, 36, 44)
        # 널이 배보다 넓어야 실을 감는 얼레로 읽힌다
        belly(a, 26, 29.8 + b * 0.5, 10.4 + b * 0.7, 6.4 - b * 0.5)
        board(a, 26, 36.4, 13)
        board(a, 26, 23 + b, 13)
        # 허리에 얹은 팔
        twig(a, [(36, 26.4 + b), (43.4, 27.6 + b), (37.4, 31.6 + b)])
        reel_head(a, 25.6, 15.6 + b, "shut" if f else "boss")
        # 배에서 풀려 나온 실 끝을 채찍처럼 쥐었다
        whip(a, [(17, 33), (11, 34), (9, 30 - b)], False)
        whip(a, [(9, 26 - b * 3), (4, 25 - b * 2), (3.6, 32), (8, 36), (5, 41 - b * 2)])
        twig(a, [(16.4, 26.6 + b), (12.4, 29.6 + b * 0.4), (9, 26.6 - b * 3)])
    elif f == 2:
        # 핑그르르 돌며 실을 감는다
        peg(a, 25, 36, 44, -1)
        whip(a, [(38, 32), (45, 28), (44, 22), (36, 20)], False)
        belly(a, 25, 29.4, 12, 6.2, 6)
        board(a, 24.4, 36, 13, 6)
        board(a, 25.8, 22.8, 13, 6)
        reel_head(a, 26.8, 15, "shut", 8)
        # 감기는 실이 배 앞을 가로지른다. 널까지 가리면 얼레가 토막 나 보인다
        whip(a, [(38, 32), (30, 32.6), (15, 31), (5, 28), (4, 20), (12, 17)])
        twig(a, [(14.6, 24.4), (8.6, 22.4), (12.4, 17)])
        twig(a, [(37, 26), (42.4, 21), (39, 15.6)])
    elif f == 3:
        # 실 끝을 휘둘러 친다. 감긴 배가 그만큼 홀쭉하다
        peg(a, 32, 35, 44, -1)
        belly(a, 31.2, 29, 8.4, 6.2, -10)
        board(a, 32.4, 35.4, 12.6, -10)
        board(a, 30, 22.6, 12.6, -10)
        twig(a, [(40, 26), (44.6, 23), (42.6, 17)])
        reel_head(a, 28, 14.8, "yell", -10)
        whip(a, [(13, 20), (9, 10), (4, 12), (5, 20), (13, 27), (13, 35), (5, 37)])
        twig(a, [(20, 26.4), (16, 25), (13, 20)])
    else:
        # 실이 다 풀려 속살만 남았다
        for q in ([(10, 42), (17, 39.6), (26, 42.4), (36, 40), (42, 42)], [(8, 39), (14, 43), (24, 40), (34, 43), (43, 39)]):
            whip(a, q, False)
        peg(a, 26, 36, 44)
        for x in (18, 26, 34):
            part(a, [(x, 24), (x, 36)], [1.3, 1.3], [LACQ[2], LACQ[4]])
        board(a, 26, 36.4, 13)
        board(a, 26, 24, 13, 6)
        reel_head(a, 24.6, 15.8, "dizzy", -9)
        twig(a, [(15, 25), (9, 22), (7, 17)])
        twig(a, [(37, 26), (43, 22), (43, 16)])
        whip(a, [(7, 16), (4, 23), (8, 31), (6, 38)], False)
        whip(a, [(43, 15), (40, 7), (30, 5), (20, 8), (14, 5)])
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(3, 34), (6, 38), (11, 40)], [(44, 32), (42, 36), (38, 39)], [(17, 6), (23, 3), (30, 4)]])
    elif f == 3:
        star4(a, 4, 41, BRASS[3], 1)
        streak(a, [[(1, 30), (3, 32)], [(10, 40), (12, 42)]], BRASS[3])
    elif f == 4:
        star4(a, 5, 6)
        star4(a, 45, 31)
    return a


# ================================================================ 새끼용
CUB = [TEAL[0], TEAL[1], TEAL[2], TEAL[3], P["foxfire"][3]]
CUB_C = {"k": INK, "w": WHITE, "p": ROSE[2], "m": RED[0], "t": ROSE[1], "g": TEAL[0], "b": BLUE[4]}
CUB_FACE = {
    "look": [
        ".kkk...kkkk.",
        "kwkkk.kkwkkk",
        "kkkww.kkkkww",
        "kkkww.kkkkww",
        "kkkww.kkkkww",
        ".www...wwww.",
    ],
    "shut": [
        "............",
        "............",
        "k...k.k....k",
        ".kkk...kkkk.",
        "............",
    ],
    "hold": [
        "kk........kk",
        ".kkkk..kkkk.",
        "kkkww..kkkww",
        "kkkww..kkkww",
        "kkkww..kkkww",
        ".www....www.",
    ],
    # 네모난 먹테를 붙여 두르면 안경으로 보인다. 크고 둥근 흰자에 눈동자를 작게 찍는다
    "round": [
        "..kkk...kkk..",
        ".kwwwk.kwwwk.",
        "kwwwwwkwwwwwk",
        "kwkkwwkwkkwwk",
        "kwkkwwkwkkwwk",
        "kwwwwwkwwwwwk",
        ".kwwwk.kwwwk.",
        "..ggg...ggg..",
    ],
    "ouch": [
        "kk........kk",
        "..kk....kk..",
        "...kk..kk...",
        "..kk....kk..",
        "kk........kk",
    ],
}


def tuft(a: Big, items: Sequence[tuple[Sequence[Pt], float]], ramp: Ramp = SNOW) -> None:
    """끝이 말린 갈기 가닥"""
    for pts, w in items:
        part(a, pts, [w, *[w * 0.92] * (len(pts) - 2), w * 0.35], ramp, bias=0.1)


def cub_head(a: Big, x: float, y: float, mood: str, tilt: float = 0, cheek: float = 0, mouth: str = "", wave: float = 0) -> None:
    """콩알만 한 뿔, 두 가닥 수염, 뒤로 뻗친 갈기. 머리가 몸만 하다"""
    a.pose(tilt, (0, 0), (x, y))
    # 어른 용처럼 구름 갈기지만 아직 두 줌뿐이다
    # 갈기가 아래까지 내려오면 꼬리와 엉킨다
    tuft(a, [([(8, -6), (14, -11 + wave), (18, -8 + wave * 1.3)], 2.4)])
    cloud(a, [(7, -6.6 + wave * 0.3, 4), (11, 0 + wave * 0.4, 4.4)], SNOW)
    for hx in (-3.4, 4.4):
        part(a, [(hx, -7), (hx + 1.4, -11.6)], [2.1, 1.5], [BRASS[1], BRASS[2], BRASS[3]])
    m = blob(a, 0, 0, 10.8, 8.8, CUB, bias=0.06)
    # 짧고 도톰한 주둥이
    if mouth:
        # 노란 아래턱까지 있어야 혀만 나온 것이 아니라 입을 벌린 것으로 보인다
        gap = 9.6 if mouth == "spit" else 8.2
        part(a, [(-1.6, gap - 1.6), (-8.6, gap)], [3.6, 2.8], [BRASS[2], BRASS[3], FIRE[4]], bias=0.1)
        t = a.puff(a.shape([(-1, 1), (-0.6, gap - 1.4), (-5, gap), (-11, gap - 1), (-12, 1)]), [RED[0]], 3, sep=INK, full=True)
        a.limb([(-3, gap - 1), (-9, gap - 1)], [1.7, 1.4], [ROSE[1], ROSE[2]], clip=t)
        m2 = part(a, [(-4, 1.6), (-9.6, 1)], [3.7, 3.5], CUB, bias=0.12)
    else:
        # 주둥이가 길면 악어로 보인다. 뭉툭하게 끊고 아래턱은 노랗게 둔다
        m2 = part(a, [(-4.4, 4.4), (-8.6, 4.6)], [4.8, 4.6], CUB, bias=0.12)
        cx, cy = a.at(-7, 6.2)
        paint(a, m2 & (a.yy > cy), FIRE[4])
        paint(a, m2 & (np.abs(a.yy - cy + 0.4 - np.abs(a.xx - cx) * -0.12) < 0.6), INK)
    a.px([(-11.4, 0 if mouth else 2), (-8, 0 if mouth else 2)], INK)
    if cheek:
        blob(a, 4 - cheek * 0.2, 5, 2.4 + cheek, 2 + cheek, [ROSE[1], ROSE[2], GLOW], bias=0.1)
    else:
        p = a.at(4.4, 4)
        paint(a, m & (np.hypot(a.xx - p[0], (a.yy - p[1]) * 1.4) < 2.4), ROSE[2])
    a.pose()
    p = (x - 1 + math.sin(math.radians(tilt)) * 2, y - 3)
    face(a, *p, CUB_FACE[mood], CUB_C)


def feelers(a: Big, x: float, y: float, wave: float = 0) -> None:
    """주둥이 옆의 수염 두 가닥"""
    for q in ([(x - 11.4, y + 3), (x - 14.4, y + 3), (x - 16.6, y + 0.6 + wave * 0.5), (x - 17, y - 4 + wave)], [(x - 11.4, y + 6), (x - 14, y + 7), (x - 15.6, y + 9.4 + wave * 0.5), (x - 17.4, y + 12 + wave)]):
        part(a, q, [0.8, 0.8, 0.8, 0.6], [BRASS[3]])


def bib(a: Big, x: float, y: float, w: float = 7, h: float = 6, tilt: float = 0) -> None:
    """설빔으로 두른 색동 턱받이"""
    a.pose(tilt, (0, 0), (x, y))
    m = slab(a, [(-w, 0), (w, 0), (w * 0.9, h * 0.6), (w * 0.4, h), (-w * 0.4, h), (-w * 0.9, h * 0.6)], [IV[3]], 3)
    cx, _ = a.at(0, 0)
    k = np.floor((a.xx - cx + w) / 3).astype(int) % len(DAN)
    for i, c in enumerate(DAN):
        paint(a, m & (k == i), c)
    a.line([(-w, 0), (w, 0)], RED[1], m)
    a.pose()


def cub_body(a: Big, x: float, y: float, rx: float = 7.4, ry: float = 7.6) -> None:
    m = blob(a, x, y, rx, ry, CUB, bias=0.02)
    low = m & (np.hypot((a.xx - x + 3) / (rx * 0.72), (a.yy - y - 1) / (ry * 0.94)) < 1)
    paint(a, low, BRASS[3])
    paint(a, low & (a.xx > x - 0.6), BRASS[2])
    paint(a, low & ((a.yy - math.floor(y)) % 3 == 0), BRASS[1])


def cub_tail(a: Big, x: float, y: float, lift: float) -> None:
    """몸보다 한 단계 어둡게 하고 산호빛 갈퀴를 세워 팔다리와 가른다"""
    q = [(x, y), (x + 6, y + 2.4), (x + 11.6, y + 0.4 - lift * 0.3), (x + 13, y - 5 - lift)]
    for (u, v), d in ((q[1], (0.6, -5.6)), (mix(q[1], q[2], 0.7), (-0.6, -5.4))):
        part(a, [(u, v), (u + d[0], v + d[1])], [2, 0.7], [RED[2], RED[3]])
    part(a, q, [3.6, 2.8, 2.2, 1.4], CUB[:3])
    tuft(a, [([q[3], (x + 10.6, y - 8 - lift), (x + 12, y - 11 - lift)], 2), ([q[3], (x + 15.4, y - 7.4 - lift), (x + 15, y - 11.4 - lift)], 2)])


def paw(a: Big, pts: Sequence[Pt], r: float = 2.1) -> None:
    part(a, pts, [2.2] * (len(pts) - 1) + [r], CUB[1:4], bias=0.1)


def foot(a: Big, x: float, y: float = 42.4) -> None:
    blob(a, x, y, 3.8, 2.4, CUB[1:4], bias=0.1)
    a.px([(x - 3, y + 1), (x - 1, y + 1.4)], IV[3])


def flame(a: Big, x: float, y: float, r: float = 3) -> None:
    over(a, lambda c: [c.limb([(x - r * 0.3, y), (x + r * 0.7, y - 0.8), (x + r * 1.7, y - 2.6)], [r, r * 0.8, 0.5], [FIRE[1], FIRE[2], FIRE[3]], bias=0.2), c.ell(x - r * 0.3, y + 0.3, r * 0.5, r * 0.5, [FIRE[4]])])


def smoke(a: Big, x: float, y: float, r: float) -> None:
    """콧구멍에서 나온 연기 고리. 가운데가 뚫려야 고리로 읽힌다"""
    d = np.hypot((a.xx - x), (a.yy - y) * 1.15)
    paint(a, d <= r + 1, INK)
    paint(a, d <= r, STEEL[4])
    paint(a, (d <= r) & (a.xx + a.yy > x + y + r * 0.6), STEEL[3])
    paint(a, d <= r - 1.7, INK)
    px = np.array(a.cv.im)
    px[d <= r - 2.7] = 0
    a.cv.im = Image.fromarray(px, "RGBA")
    a.cv.d = ImageDraw.Draw(a.cv.im)


def dragonlet(f: int) -> Big:
    a = Big(FW, FH)
    if f in (0, 1):
        b = f * 1.4
        cub_tail(a, 29, 39, b * 2)
        cub_body(a, 25, 36.6 + b * 0.3, 7, 6.8)
        foot(a, 29.4)
        foot(a, 20.4)
        cub_head(a, 23.4, 22 + b, "shut" if f else "look", wave=b * 2)
        bib(a, 23, 30.6 + b, 6.4, 4)
        # 두 주먹을 옆구리에 붙이고 우쭐댄다
        paw(a, [(31, 33.4 + b), (35, 35.4 + b), (31.4, 37.6 + b * 0.5)])
        paw(a, [(18.6, 33.4 + b), (14, 35.6 + b), (17.6, 37.8 + b * 0.5)])
        feelers(a, 23.4, 22 + b, -b * 2)
    elif f == 2:
        # 볼을 잔뜩 부풀리고 숨을 참는다
        cub_tail(a, 30, 39, 3)
        cub_body(a, 26, 36.4, 7.8, 7)
        foot(a, 31)
        foot(a, 21)
        cub_head(a, 26, 21, "hold", 6, 4.4, wave=-3)
        bib(a, 25.6, 30.4, 6.4, 4)
        paw(a, [(33, 33.4), (37.4, 32), (35.6, 28.4)])
        paw(a, [(19, 34), (13.6, 34), (13.6, 30)])
        feelers(a, 26, 21, -2)
    elif f == 3:
        # 온몸을 던졌는데 나온 것은 콩알만 한 불방울이다
        cub_tail(a, 32, 38, 3)
        cub_body(a, 29, 36, 7.4, 7)
        foot(a, 35)
        foot(a, 24)
        cub_head(a, 24, 21.6, "hold", -8, 0, "spit", wave=4)
        bib(a, 27, 31.6, 5.4, 4.2, -14)
        paw(a, [(34, 32.6), (39.4, 30.4), (39.6, 26.4)])
        paw(a, [(23, 34.4), (17.6, 37.4), (13, 36)])
        # 수염이 벌린 입을 가로지르지 않게 둘 다 앞으로 날린다
        part(a, [(13, 20.4), (10.4, 18.6), (9.6, 14)], [0.8, 0.8, 0.6], [BRASS[3]])
        part(a, [(12, 23), (8.4, 23.6), (5.4, 21), (3.6, 21.6)], [0.8, 0.8, 0.8, 0.6], [BRASS[3]])
    else:
        # 뿔을 감싸 쥐고 주저앉았다
        cub_tail(a, 30, 40, -2)
        cub_body(a, 25, 38, 8, 6)
        foot(a, 33, 42.2)
        foot(a, 16, 42.2)
        cub_head(a, 24, 26, "ouch", 5, 0, "wail", wave=3)
        bib(a, 25.6, 35, 5.4, 3.6)
        # 팔이 뿔을 덮으면 무엇을 감쌌는지 모른다. 두 손을 뿔 곁에 댄다
        paw(a, [(33, 34), (39, 26), (37, 18), (33, 14.6)], 2.4)
        paw(a, [(15, 35), (8.6, 27), (11, 18), (17, 14.6)], 2.4)
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(6, 12), (9, 15)], [(4, 22), (8, 22)], [(26, 3), (26, 6)], [(42, 10), (39, 13)]])
    elif f == 3:
        flame(a, 4.4, 30, 2.4)
        streak(a, [[(5, 36), (4, 38)], [(9, 35), (10, 36)]], BRASS[3])
    elif f == 4:
        drop(a, 6, 30)
        drop(a, 38, 28)
        star4(a, 8, 11)
        star4(a, 42, 12)
    return a


def hiccup(f: int) -> Big:
    a = Big(FW, FH)

    def muzzle(x: float, y: float) -> None:
        # 두 앞발이 주둥이를 덮었다. 발가락이 보여야 팔이 엉킨 것으로 읽히지 않는다
        for q in ([(x + 6.6, y + 12), (x + 1.6, y + 11.4), (x - 2.6, y + 7.4)], [(x - 6, y + 13), (x - 11, y + 11.4), (x - 11, y + 7.4)]):
            part(a, q, [1.9, 1.8, 1.7], CUB[1:4])
        for px_ in (x - 3, x - 10.4):
            blob(a, px_, y + 6.6, 3.7, 3.3, CUB[2:], bias=0.2)
            for k in (-1, 1):
                a.line([(px_ + k * 1.2, y + 3.8), (px_ + k * 1.2, y + 5.4)], TEAL[0])

    if f in (0, 1):
        b = -4 * f
        cub_tail(a, 29, 39 + b, 5 * f)
        cub_body(a, 25, 36.6 + b, 7, 6.8)
        foot(a, 29.4 + f, 42.4 + b + f)
        foot(a, 20.4 - f, 42.4 + b + f)
        cub_head(a, 23.4, 22 + b, "round", 0, 0, wave=-5 * f)
        bib(a, 23, 30.6 + b, 6.4, 4)
        muzzle(23.4, 22 + b)
    elif f == 2:
        # 어깨를 움츠리고 참는다
        cub_tail(a, 29, 39, -2)
        cub_body(a, 25, 37.6, 8.2, 6)
        foot(a, 31)
        foot(a, 19)
        cub_head(a, 23.4, 26, "ouch", 0, 0, wave=3)
        bib(a, 23, 34.6, 6.4, 3.4)
        muzzle(23.4, 25.4)
    elif f == 3:
        # 때리려던 앞발이 딸꾹질에 풀려 버렸다
        cub_tail(a, 30, 38, 5)
        cub_body(a, 27, 36, 7.2, 7)
        foot(a, 33)
        foot(a, 21)
        cub_head(a, 25.4, 20.6, "round", 12, 0, "wail", wave=-4)
        bib(a, 27.4, 30.6, 5.6, 4, 8)
        paw(a, [(33.4, 33), (39, 33.4), (42, 29.4)])
        paw(a, [(20, 34), (13.6, 35.4), (10, 31.6)])
    else:
        # 뒤로 발라당 넘어가서도 멈추지 않는다
        cub_tail(a, 32, 38, -2)
        cub_body(a, 30, 37, 8.4, 6.8)
        foot(a, 36, 30)
        foot(a, 27, 29)
        cub_head(a, 18, 32, "ouch", -24, 0, wave=2)
        bib(a, 26, 32, 4.6, 5, -70)
        muzzle(19, 31)
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 1:
        smoke(a, 7, 6, 4.4)
        smoke(a, 5, 16, 3.4)
        streak(a, [[(17, 43), (17, 45)], [(25, 42), (25, 45)], [(33, 43), (33, 45)]])
    elif f == 0:
        smoke(a, 6, 17, 3.4)
    elif f == 2:
        streak(a, [[(4, 16), (7, 18)], [(3, 25), (6, 25)], [(41, 14), (38, 17)], [(24, 6), (24, 9)]])
    elif f == 3:
        smoke(a, 6, 15, 4.4)
        smoke(a, 10, 5, 3.4)
        streak(a, [[(3, 27), (5, 26)], [(5, 35), (7, 36)]], BRASS[3])
    else:
        smoke(a, 7, 14, 4.4)
        smoke(a, 17, 7, 3.4)
        star4(a, 40, 12)
    return a


MOBS: dict[str, Callable[[int], Big]] = {
    "stingkite": stingkite, "shieldkite": shieldkite, "reelspool": reelspool, "dragonlet": dragonlet, "dragonlet+1": hiccup,
}
# 발바닥 외곽선이 놓일 수 있는 줄의 위아래 끝
AIR = {"stingkite": (30, 41), "shieldkite": (33, 42), "dragonlet+1": (40, 45)}


# ================================================================ 왕의 붓
@contextmanager
def upside(a: Big) -> Iterator[None]:
    """거꾸로 매달린 몸은 뒤집어 그린 뒤 세운다. 그동안 빛도 뒤집어야 세웠을 때 위에서 온다"""
    _L[1] *= -1
    try:
        yield
    finally:
        _L[1] *= -1
        a.cv.im = a.cv.im.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        a.cv.d = ImageDraw.Draw(a.cv.im)


def mane(a: Big, puffy: Sequence[tuple[float, float, float]], wisps: Sequence[tuple[Sequence[Pt], float]], s: int = 1) -> None:
    """구름 같은 갈기. 뒤로 날리는 가닥을 먼저 깔고, 둥근 덩이마다 굵은 소용돌이를 넣어 구름무늬로 읽히게 한다.
    s는 소용돌이가 감기는 쪽"""
    tuft(a, wisps)
    solid = np.zeros((a.h, a.w), bool)
    for x, y, r in puffy:
        cx, cy = a.at(x, y)
        solid |= np.hypot(a.xx - cx, a.yy - cy) <= r
    a._sep(solid, INK, True)
    for x, y, r in puffy:
        m = a.ell(x, y, r, r, SNOW, sep=NIGHT[3], full=True, bias=0.16, clip=solid)
        # 바깥에서 가운데로 한 바퀴 반 감긴다
        q = [polar((x + 0.4, y + 0.6), -30 + s * t * 32, (r * 0.74) * (1 - t / 19)) for t in range(16)]
        a.line(q, NIGHT[4], m)


def antler(a: Big, x: float, y: float, far: bool = False, k: float = 1) -> None:
    """가지 셋 달린 사슴뿔"""
    c = HORN[:3] if far else HORN
    for q, w in (
        ([(4, -9), (-1, -14), (-3, -21)], 2.2),
        ([(11, -17), (18, -19), (24, -25)], 2.2),
        ([(0, 0), (4, -9), (11, -17), (12, -27)], 3.4),
    ):
        part(a, [(x + u * k, y + v * k) for u, v in q], [w, *[w * 0.8] * (len(q) - 2), 0.9], c, bias=0.06)


def eyeball(a: Big, x: float, y: float, r: float, kind: str, s: int, skin: Ramp) -> None:
    """눈. s는 바깥쪽이라 왼쪽 눈이 -1"""
    if kind in ("shut", "glad"):
        # 먹 테까지 두르면 안경을 쓴 것으로 보인다
        m = a.ell(x, y, r, r * 0.86, [skin[3], skin[4]], sep=skin[1], full=True, bias=0.2)
        d = 1 if kind == "shut" else -1
        for k in (0, 1):
            a.line([(x - r + 1, y + k), (x - r * 0.4, y + d * 2 + k), (x + r * 0.4, y + d * 2 + k), (x + r - 1, y + k)], INK, m)
        return
    if kind == "ouch":
        a.ell(x, y, r, r, [IV[2], IV[3]], sep=INK, full=True, bias=0.3)
        for k in (0, 1):
            a.line([(x + s * (r - 2), y - r * 0.6 + k), (x - s * (r - 2.6), y + k), (x + s * (r - 2), y + r * 0.6 + k)], INK)
        return
    m = a.ell(x, y, r, r * 0.96, [IV[2], WHITE, WHITE], sep=INK, full=True, bias=0.4)
    u, v, k = {"calm": (-2, 1.2, 0.5), "keen": (-2.2, 0.6, 0.5), "aside": (r * 0.42, -1.4, 0.42)}[kind]
    c = (x + u, y + v)
    a.ell(*c, r * k, r * k * 1.1, [INK], clip=m)
    a.px([(c[0] - 1, c[1] - 1), (c[0], c[1] - 1)], WHITE)
    lid, tilt = {"calm": (0.42, -0.08), "keen": (0.3, 0.4), "aside": (0.72, -0.2)}[kind]
    cut = y - r * lid - (a.xx - x) * tilt * s
    paint(a, m & (a.yy < cut), skin[3])
    paint(a, m & (a.yy < cut - 1.6), skin[2])
    paint(a, m & (np.abs(a.yy - cut) < 0.8), INK)


def dragon_head(
    a: Big, x: float, y: float, rot: float, eye: str, mouth: str = "smile", wave: float = 0, flush: bool = False, hang: bool = False,
    feel: tuple[Sequence[Pt], Sequence[Pt]] | None = None,
) -> None:
    """(x, y)는 머리통 가운데. wave는 갈기와 수염이 날린 정도, hang이면 거꾸로 매달려 수염이 정수리 쪽으로 쏠린다"""
    a.pose(rot, (0, 0), (x, y))
    w = wave
    antler(a, -6, -13, True, 0.9)
    # 뒤통수의 구름 갈기
    if hang:
        mane(a, [(26, 4, 7), (17, -20, 7.4), (28, -10, 8.6), (17, -5, 9), (19, 10, 7)], [
            ([(24, -14), (28, -26), (25, -38)], 4), ([(16, -20), (15, -30), (19, -40)], 3.6), ([(30, -6), (37, -16), (36, -28)], 3.6),
        ], -1)
    else:
        mane(a, [(19, -17 + w * 0.3, 7), (34, -6 + w * 0.7, 7.4), (33, 9 + w * 0.6, 7), (23, 23 + w * 0.4, 6.6), (24, -8 + w * 0.4, 8.6), (22, 9 + w * 0.3, 9.6)], [
            ([(20, -18 + w * 0.3), (32, -24 + w * 0.8), (41, -20 + w * 1.4)], 4),
            ([(32, -8 + w * 0.7), (44, -12 + w), (51, -5 + w * 1.6)], 4.4),
            ([(32, 9 + w * 0.6), (43, 11 + w), (50, 7 + w * 1.6)], 4),
            ([(22, 22 + w * 0.4), (31, 31 + w * 0.7), (40, 30 + w * 1.2)], 3.8),
        ])
    # 귀
    m = part(a, [(10, -10), (19, -14 - w * 0.3), (27, -11 - w * 0.6)], [4, 4.6, 1.2], JADE)
    a.line([(13, -10.6), (22, -12 - w * 0.4)], ROSE[1], m)
    antler(a, 5, -14)
    wide = mouth in ("roar", "wail")
    # 턱과 턱수염
    chin = (-16, 26) if mouth == "roar" else (-14, 20) if mouth == "wail" else (-18, 13)
    # 거꾸로 매달리면 턱수염은 얼굴 뒤로 넘어가 보이지 않는다
    for (u, v), ln, lean in () if hang else (((-2, 1), 13, -4), ((-7, 0), 17, -7), ((-12, -2), 12, -9)):
        q = (chin[0] + u + 6, chin[1] + v)
        tuft(a, [([q, (q[0] + lean * 0.4 + w * 0.2, q[1] + ln * 0.55), (q[0] + lean * 0.4 + w * 0.7, q[1] + ln)], 3.4)])
    if wide:
        gap = 9 if mouth == "roar" else 5
        jaw = [(4, 8), (-6, 15 + gap), (-20, 17 + gap), (-30, 14 + gap * 0.9)]
        part(a, jaw, [8, 7, 6.4, 4.6], GOLD, bias=0.06)
        t = a.puff(a.shape([(8, 4), (4, 12), (-6, 12 + gap), (-20, 13 + gap), (-31, 10 + gap), (-33, 4), (-10, 2)]), [RED[0], RED[0], RED[1]], 6, sep=INK, full=True)
        a.limb([(0, 11 + gap * 0.4), (-12, 12 + gap), (-24, 10 + gap)], [4, 4.6, 3], [ROSE[0], ROSE[1], ROSE[2]], clip=t)
        for u in (-28, -19) if mouth == "roar" else ():
            a.poly([(u - 2.4, 14 + gap), (u + 2.4, 14 + gap), (u, 7 + gap)], WHITE, sep=INK, full=True)
    # 콧등이 한 번 꺼졌다가 코끝에서 다시 솟는다
    skull = [(-39, 1), (-39, -6), (-34, -10.4), (-27, -9), (-21, -7.4), (-14, -12), (-2, -18), (12, -14), (20, -2), (17, 9), (6, 14)]
    skull += [(-8, 7), (-22, 5), (-34, 8)] if wide else [(-10, 14), (-24, 13), (-35, 9)]
    m = a.puff(a.shape(skull), JADE, 12, sep=INK, full=True, bias=0.05)
    if not wide:
        # 아래턱은 배와 같은 금빛
        low = m & a.shape([(-42, 5), (-28, 6), (-10, 6), (4, 3), (10, 8), (8, 20), (-42, 20)], True)
        recolor(a, low, JADE, BELLY)
        if mouth != "blow":
            line = [(-38, 3), (-30, 5.6), (-14, 7), (-2, 5.6), (6, 2), (10.4, -3)] if mouth == "smile" else [(-36, 6), (-26, 5), (-12, 5.6), (2, 4), (8, 1)]
            a.line(line, INK, m)
            a.line([(u, v + 1) for u, v in line[:-1]], INK, m)
            if mouth == "smile":
                # 한껏 올라간 입꼬리
                a.line([(8.4, -4.6), (11, -4), (13, -2)], INK, m)
            for u, h in ((-25, 5.6), (-7, 5)):
                a.poly([(u - 2.4, 6), (u + 2.4, 6), (u, 6 + h)], WHITE, sep=INK, full=True)
    else:
        for u, h in ((-30, 7), (-20, 5), (-9, 6)):
            a.poly([(u - 2.6, 6), (u + 2.6, 6), (u - 0.4, 6 + h)], WHITE, sep=INK, full=True)
        a.line([(-34, 6.6), (-20, 4), (-8, 6), (6, 10)], GOLD[2], m)
    # 콧등의 주름과 도드라진 콧방울 둘
    for u in (-24, -20.6):
        a.line([(u, -7), (u + 1.6, -3.4)], JADE[1], m)
    for u, v, r in ((-38, -3.6, 2.6), (-30.4, -3.4, 4)):
        n = a.ell(u, v, r, r * 0.9, JADE[2:], sep=JADE[1], full=True, bias=0.16)
        a.ell(u - 0.4, v + 0.6, r * 0.46, r * 0.4, [INK], clip=n)
    if flush:
        # 콧등부터 볼까지 한 덩이로 달아오른다. 토막토막 물들이면 때가 묻은 것으로 보인다
        (x0, y0), (x1, y1) = a.at(-36, -2), a.at(8, 1)
        k = np.clip(((a.xx - x0) * (x1 - x0) + (a.yy - y0) * (y1 - y0)) / ((x1 - x0) ** 2 + (y1 - y0) ** 2), 0, 1)
        far_off = np.hypot(a.xx - x0 - k * (x1 - x0), a.yy - y0 - k * (y1 - y0))
        recolor(a, a._alpha() & (far_off < 8.4 + 1.2 * np.sin(a.xx * 0.7)), JADE, FLUSH)
    elif mouth != "blow":
        px, py = a.at(12.4, 4.6)
        recolor(a, m & (np.hypot(a.xx - px, (a.yy - py) * 1.25) < 4.4), [*JADE, *GOLD], [ROSE[1]] * 3 + [ROSE[2]] * 2 + [ROSE[1]] * 2 + [ROSE[2]] * 3)
    if mouth == "blow":
        # 볼이 터질 듯하다
        for q, r in (((-20, 7), 7), ((-4, 9), 12)):
            blob(a, *q, r, r * 0.92, [ROSE[0], ROSE[1], ROSE[2], GLOW], bias=0.12)
        # 동그랗게 오므려 내민 입술
        blob(a, -36, 8, 5, 4.6, [ROSE[0], ROSE[1], ROSE[2]], bias=0.1)
        a.ell(-38.4, 8, 2, 2.2, [RED[0]], sep=INK, full=True)
    # 메기수염
    for q in feel or (
        [(-36, 4), (-44, 6 + w * 0.3), (-47, 18 + w * 0.5), (-41, 30 + w)],
        [(-27, 6), (-31, 15), (-24, 27 + w * 0.3), (-31, 38 + w * 0.6)],
    ):
        part(a, q, [2, 1.8, 1.5, 0.7], [BRASS[1], BRASS[2], BRASS[3]], bias=0.1)
    far, near = a.at(-15, -5.4), a.at(0, -5)
    if eye == "keen":
        brows = ((-10, -9), (-17, -13.4), (-25, -16 - w * 0.1)), ((-6, -9), (3, -14), (14, -17 - w * 0.2))
    else:
        # 안쪽이 높고 바깥 끝이 길게 처져야 너그러운 어른으로 보인다
        brows = ((-11.6, -14), (-18, -15), (-26, -8 - w * 0.3)), ((-5, -14.6), (4, -16.4), (15, -9 - w * 0.4))
    bf, bn = ([a.at(*q) for q in b] for b in brows)
    a.pose()
    eyeball(a, *far, 5.2, eye, -1, JADE)
    eyeball(a, *near, 6.6, eye, 1, JADE)
    # 북슬북슬한 흰 눈썹
    for q in (bf, bn):
        part(a, q, [2, 3, 0.8], SNOW, bias=0.16)


def claw_hand(a: Big, x: float, y: float, deg: float, spread: float, far: bool = False, ln: float = 9) -> None:
    c = JADE_FAR if far else JADE
    for d in (-1.5, 1.5, -0.5, 0.5):
        k = deg + d * spread
        q = polar((x, y), k, ln)
        part(a, [q, polar(q, k + d * 6, 6)], [2.1, 0.5], [IV[1], IV[2], IV[3], WHITE])
        part(a, [(x, y), q], [3.4, 3], c, bias=0.1)


def limb_of(a: Big, pts: Sequence[Pt], deg: float, spread: float = 24, far: bool = False, wisp: float = 1, k: float = 1, hand: bool = True) -> None:
    """앞발과 뒷발. 팔꿈치에 흰 갈기가 한 줌 붙는다"""
    c = JADE_FAR if far else JADE
    ex, ey = pts[1]
    if wisp:
        for d, ln in ((28, 11), (-8, 13)):
            t = wisp * 35 + d
            tuft(a, [([(ex, ey), polar((ex, ey), t, ln * 0.6), polar((ex, ey), t + 24, ln)], 3)], SNOW[:3] if far else SNOW)
    if hand:
        claw_hand(a, *pts[-1], deg, spread, far, 9.6 * k)
    rr = [9.4 * k, 7 * k, 5 * k]
    m = part(a, pts, rr, c, bias=0.02 if not far else -0.1)
    if not far:
        t = tube(a, pts, rr)
        plates(a, t, m & (t.run > 8) & (np.abs(t.u) < 0.8), 8, 7)


def grip(a: Big, x: float, y: float, deg: float) -> None:
    """자루를 감아쥔 손가락. deg는 자루가 뻗은 쪽이고, 손가락은 자루를 가로질러 감는다"""
    blob(a, x, y + 2, 7.4, 6, JADE)
    for i in (-1.5, -0.5, 0.5, 1.5):
        p = polar((x, y), deg, i * 4)
        q0, q1 = polar(p, deg + 90, 4.6), polar(p, deg - 90, 3.6)
        part(a, [q1, polar(q1, deg - 90, 4.4)], [1.6, 0.5], [IV[1], IV[2], IV[3]])
        part(a, [q0, p, q1], [2.4, 2.7, 2.3], JADE, bias=0.14)


def big_reel(a: Big, x: float, y: float, deg: float, k: float = 1) -> None:
    """커다란 얼레. deg는 자루가 뻗은 쪽"""
    a.pose(-deg - 90, (0, 0), (x, y))
    r = lambda pts: [(u * k, v * k) for u, v in pts]
    # 자루. 아래쪽이 손잡이다
    part(a, r([(0, -17), (0, 36)]), [2.6 * k, 2.6 * k], WOOD)
    blob(a, *r([(0, -18)])[0], 3.4 * k, 3 * k, BRASS)
    # 앞뒤 기둥 사이에 실이 굵게 감겼다
    m = a.puff(a.shape(r([(-11, -10), (11, -10), (13.6, 0), (11, 10), (-11, 10), (-13.6, 0)])), THREAD, 8 * k, sep=INK, full=True, bias=0.12)
    for v in (-7, -3, 1, 5):
        a.line(r([(-14, v + 1), (0, v + 1.6), (14, v - 1.4)]), IV[1], m)
    for v in (-11.4, 11.4):
        b = slab(a, r([(-15, v - 2.4), (15, v - 2.4), (15, v + 2.4), (-15, v + 2.4)]), [LACQ[1], RED[1], RED[2], RED[3]], 3, bias=0.06)
        for u in (-9, 0, 9):
            a.ell(u * k, v * k, 1.5 * k, 1.4 * k, [BRASS[3]], clip=b)
    a.pose()


def plates(a: Big, t: Tube, m: np.ndarray, ln: float = 9, wide: float = 8.4) -> None:
    """꼬리 쪽으로 겹친 비늘. 둥근 끝에 그늘을 긋고 그 앞을 한 단계 밝혀 한 장씩 도드라지게 한다"""
    w = np.arcsin(t.u) * np.maximum(t.r, 6) / wide
    row = np.floor(w)
    y = (w - row) * 2 - 1
    x = (t.run / ln + 0.5 * (row % 2) + 0.42 * y**2) % 1.0
    a.tone(m & (x >= 1 - 2.2 / ln) & (x < 1 - 1.1 / ln) & (np.abs(y) < 0.6) & (t.u < 0), JADE, 1)
    a.tone(m & (x >= 1 - 1.15 / ln), JADE, -1)


def dragon_body(a: Big, spine: Sequence[Pt], radii: Sequence[float], fin: tuple[float, float] = (0.12, 0.92)) -> Tube:
    """긴 몸. 등에 산호빛 갈퀴, 배에 금빛 마디. fin은 갈퀴가 돋는 구간"""
    t = tube(a, spine, radii)
    n = 26
    arc = np.r_[0, np.cumsum(np.hypot(*np.diff(t.s[:, :2], axis=0).T))]
    for i in range(n, -1, -1):
        k = fin[0] + (fin[1] - fin[0]) * i / n
        x, y = t.spot(k, -0.8)
        j = min(len(t.s) - 1, int(k * (len(t.s) - 1)))
        rad = float(t.s[j][2])
        h = t.heading(k) + 90
        # 등 쪽으로 오목하게 굽은 자리에서는 갈퀴가 서로 뭉치므로 눕혀 줄인다
        lo, hi = max(0, j - 8), min(len(t.s) - 1, j + 8)
        turn = (t.heading(hi / len(t.s)) - t.heading(lo / len(t.s)) + 180) % 360 - 180
        room = 1 - max(0.0, math.radians(turn) / max(1.0, arc[hi] - arc[lo])) * rad * 2.2
        big = (1.0 if i % 2 == 0 else 0.7) * min(1.0, room + 0.08)
        if big < 0.42:
            continue
        part(a, [(x, y), polar((x, y), h - 22, rad * 0.3 + 3.4 * big), polar((x, y), h - 46, rad * 0.4 + 6.4 * big)], [2.8, 2.4, 0.6], CORAL, bias=0.05)
    m = a.limb(spine, radii, JADE, sep=INK, full=True, bias=0.04)
    low = m & (t.u > 0.36)
    plates(a, t, m & ~low)
    recolor(a, low, JADE, BELLY)
    paint(a, low & (t.run % 7 < 1), GOLD[1])
    paint(a, low & (t.run % 7 >= 1) & (t.run % 7 < 2) & (t.u < 0.8), GOLD[4])
    paint(a, m & (np.abs(t.u - 0.36) < 0.75 / np.maximum(t.r, 4)), JADE[0])
    return t


def tail_plume(a: Big, x: float, y: float, deg: float, wave: float = 0) -> None:
    """꼬리 끝의 구름 술"""
    for d, ln in ((44, 15), (-44, 14), (20, 20), (-18, 19), (0, 23)):
        p = polar((x, y), deg + d, ln * 0.6)
        tuft(a, [([(x, y), p, polar(p, deg + d * 0.3 + wave * 4 + 26, ln * 0.5)], 3.8)])


def belt(a: Big, t: Tube, at: float, n: int = 2, bow: bool = True) -> Pt:
    """허리에 묶은 줄. 몸의 굽이를 따라 불룩하게 넘어간다. 매듭 자리를 돌려준다"""
    for i in range(n):
        k = at + (i - (n - 1) / 2) * 0.021
        q = []
        for u in (-1.02, -0.6, 0, 0.6, 1.02):
            j = k + 0.016 * (1 - u * u)
            q.append(t.spot(j, u))
        cord(a, q, 2)
    x, y = t.spot(at + 0.014, 0.62)
    if bow:
        for s in (-1, 1):
            cord(a, [(x, y), (x + s * 8, y - 5), (x + s * 11, y + 1), (x + s * 5, y + 3), (x, y)], 1.7)
        blob(a, x, y, 3.6, 3.4, ROPE, bias=0.1)
    return x, y


# ================================================================ 왕
KING_COLS = ("idle", "breathe", "ready", "strike", "cast", "hurt", "tangled")
BODY_R = [14, 16.6, 17.4, 16.6, 14.4, 11.6, 9.4, 7.4, 4.4]


def kitedragon(name: str) -> Big:
    a = Big(KW, KH)
    if name in ("idle", "breathe"):
        b = 3 if name == "breathe" else 0
        spine = [(70, 54 + b), (90, 63 + b), (103, 82 + b), (122, 95 + b), (143, 86 + b), (148, 64 + b), (157, 45 + b), (173, 45 + b * 0.4), (178, 62 - b)]
        tail_plume(a, 178, 64 - b, 268, -b)
        limb_of(a, [(150, 80 + b), (164, 99 + b), (159, 114 - b * 0.4)], 255, 20, True, 0.2, 0.9)
        limb_of(a, [(88, 78 + b), (72, 97 + b), (57, 108 + b)], 200, far=True, wisp=-1.8, hand=False)
        t = dragon_body(a, spine, BODY_R)
        # 뒷짐 진 앞발
        limb_of(a, [(149, 86 + b), (142, 108 + b), (153, 124 - b * 0.4)], 250, 22, False, -4.6, 0.95)
        kx, ky = belt(a, t, 0.41)
        ox, oy = 32, 105 + b
        s = b * 2.4
        cord(a, [(kx, ky + 3), (kx + 2 - s * 0.4, 134), (kx - 12 - s, 150), (kx - 32 - s, 155), (62 - s, 152), (42 - s * 0.6, 140), (ox + 1, oy + 10)], 1.9)
        big_reel(a, ox, oy, 8)
        grip(a, 58, 101 + b, 8)
        # 손이 허리의 줄과 겹치면 뭉치므로 그 앞 옆구리를 짚는다
        limb_of(a, [(96, 78 + b), (112, 57 + b), (117, 75 + b)], 285, 17, False, 2, 0.92)
        dragon_head(a, 56, 45 + b, 0, "shut" if b else "calm", wave=b * 2)
    elif name == "ready":
        # 얼레를 힘껏 당겨 제 허리를 조인다. 줄이 팽팽하다
        spine = [(80, 48), (97, 60), (102, 82), (116, 100), (139, 98), (150, 78), (148, 56), (159, 41), (171, 50)]
        tail_plume(a, 171, 53, 272, 1)
        limb_of(a, [(148, 92), (164, 108), (160, 124)], 255, 20, True, 0.2, 0.9)
        limb_of(a, [(90, 72), (62, 80), (38, 108)], 200, far=True, wisp=1.4, hand=False)
        t = dragon_body(a, spine, [14, 16.6, 17, 15, 14.4, 12, 9.6, 7.4, 4.6])
        limb_of(a, [(144, 98), (140, 122), (150, 138)], 250, 22, False, -4.6, 0.95)
        kx, ky = belt(a, t, 0.42, 3)
        cord(a, [(kx, ky + 2), (34, 133)], 1.8)
        big_reel(a, 28, 124, 42, 1.0)
        limb_of(a, [(100, 78), (84, 106), (53, 106)], 200, hand=False, wisp=-1.2, k=0.95)
        grip(a, 47, 107, 42)
        dragon_head(a, 66, 40, 8, "keen", wave=-4)
    elif name == "strike":
        spine = [(66, 84), (84, 74), (102, 56), (124, 46), (145, 56), (152, 78), (164, 94), (180, 86), (180, 66)]
        tail_plume(a, 180, 66, 100, 2)
        limb_of(a, [(148, 62), (168, 58), (176, 42)], 60, 24, True, 3, 0.9)
        limb_of(a, [(78, 76), (52, 58), (28, 62)], 195, 26, True, 2.4)
        t = dragon_body(a, spine, BODY_R)
        limb_of(a, [(146, 66), (138, 92), (152, 108)], 300, 26, False, -3.4, 0.95)
        kx, ky = belt(a, t, 0.4)
        cord(a, [(kx, ky + 2), (kx + 5, 94), (kx - 6, 116), (kx + 2, 138), (142, 143), (160, 134)], 1.9)
        big_reel(a, 164, 130, -62, 0.9)
        # 수염이 벌린 입과 송곳니를 가로지르지 않게 코끝 앞으로 뺀다
        dragon_head(a, 50, 88, -16, "keen", "roar", wave=-8, feel=(
            [(-36, 1), (-44, -2), (-47, -11), (-41, -19)], [(-37, 4), (-42, 11), (-40, 21), (-46, 30)],
        ))
        limb_of(a, [(88, 86), (86, 118), (56, 136)], 200, 27, False, -0.4, 1.1)
    elif name == "cast":
        spine = [(84, 58), (102, 66), (112, 84), (128, 97), (147, 88), (152, 66), (160, 47), (174, 46), (179, 62)]
        tail_plume(a, 179, 64, 262, -2)
        limb_of(a, [(152, 82), (168, 100), (166, 116)], 262, 20, True, 0.2, 0.9)
        limb_of(a, [(98, 78), (80, 97), (62, 106)], 200, far=True, wisp=-1.8, hand=False)
        t = dragon_body(a, spine, BODY_R)
        limb_of(a, [(150, 88), (143, 112), (153, 127)], 255, 22, False, -4.6, 0.95)
        kx, ky = belt(a, t, 0.4)
        cord(a, [(kx, ky + 3), (kx + 4, 134), (kx - 8, 150), (96, 155), (68, 152), (48, 140), (39, 116)], 1.9)
        big_reel(a, 38, 107, 4)
        grip(a, 64, 104, 4)
        # 한 발은 허리에 얹고 배를 내밀어 숨을 몬다
        limb_of(a, [(105, 81), (118, 59), (121, 75)], 270, 17, False, 2, 0.92)
        dragon_head(a, 72, 48, 2, "glad", "blow", wave=6, feel=(
            [(-32, 3), (-40, -4), (-37, -16), (-46, -24)], [(-24, 13), (-29, 22), (-22, 31), (-28, 40)],
        ))
    elif name == "hurt":
        spine = [(90, 62), (108, 70), (115, 90), (130, 104), (149, 95), (153, 74), (149, 54), (159, 41), (170, 50)]
        tail_plume(a, 170, 53, 276, -4)
        limb_of(a, [(152, 90), (168, 108), (171, 124)], 290, 26, True, 0.2, 0.9)
        limb_of(a, [(98, 80), (70, 102), (42, 84)], 140, 30, True, -3)
        t = dragon_body(a, spine, BODY_R)
        limb_of(a, [(152, 96), (150, 120), (134, 132)], 200, 28, False, -1.6, 0.95)
        kx, ky = belt(a, t, 0.4)
        cord(a, [(kx, ky + 3), (kx - 2, 134), (kx - 16, 152), (82, 155), (60, 150), (46, 139)], 1.9)
        big_reel(a, 36, 133, 62, 0.95)
        dragon_head(a, 80, 54, 14, "ouch", "wail", wave=-6)
        limb_of(a, [(111, 88), (99, 113), (75, 119)], 180, 30, False, -1.6, 0.95)
    else:
        a = hung()
    plug(a, 8)
    a = finish(a, KFOOT)
    king_air(a, name)
    return a


def hung() -> Big:
    """제 줄에 칭칭 감겨 구름에 거꾸로 매달렸다. 뒤집힌 좌표로 그린다(y가 위로 커진다)"""
    a = Big(KW, KH)
    with upside(a):
        # 네 발을 한데 묶여야 매달린 것으로 보인다. 발이 아래로 늘어지면 등이 노란 짐승이 선 꼴이 된다
        spine = [(68, 62), (80, 70), (95, 75), (114, 73), (133, 74), (149, 72), (161, 62), (169, 48), (171, 34)]
        kx, ky = 114, 112
        cord(a, [(kx, ky), (kx + 1, 134), (kx, 150)], 2.2)
        # 등줄기에서 풀려 나온 줄 끝에 얼레가 대롱거린다
        cord(a, [(132, 66), (134, 52), (130, 42)], 1.9)
        big_reel(a, 130, 29, 78, 0.78)
        tail_plume(a, 171, 34, 96, 0)
        # 먼 쪽의 두 발까지 그리면 발톱이 빗살처럼 뭉친다. 줄 뒤에 감춘다
        limb_of(a, [(102, 80), (97, 101), (110, 113)], 262, far=True, wisp=0, k=0.84, hand=False)
        limb_of(a, [(130, 80), (138, 102), (120, 113)], 278, far=True, wisp=0, k=0.84, hand=False)
        t = dragon_body(a, spine, BODY_R, (0.1, 0.94))
        for k, n in ((0.3, 2), (0.45, 2), (0.6, 2)):
            belt(a, t, k, n, False)
        limb_of(a, [(88, 80), (80, 101), (105, 118)], 226, 27, False, 5.2, 0.92)
        limb_of(a, [(142, 80), (152, 102), (124, 118)], 314, 27, False, 5.2, 0.92)
        for i in range(3):
            cord(a, [(kx - 12, ky - 4 + i * 3.6), (kx, ky - 2.6 + i * 3.6), (kx + 13, ky - 4 + i * 3.6)], 1.9)
        # 매듭은 발목을 감은 줄 앞에 두면 뭉치므로 다리 사이 빈 곳으로 늘어뜨린다
        by = ky - 9
        for s in (-1, 1):
            cord(a, [(kx, by), (kx + s * 8, by + 1), (kx + s * 13, by - 6), (kx + s * 6, by - 8), (kx, by)], 1.7)
        blob(a, kx, by, 3.6, 3.4, ROPE, bias=0.1)
        dragon_head(a, 53, 46, 0, "aside", "firm", flush=True, hang=True, feel=(
            [(-36, 4), (-44, 0), (-45, -12), (-40, -22)], [(-27, 7), (-40, 12), (-45, 4), (-47, -8)],
        ))
    return a


def scrap_kite(a: Big, x: float, y: float, rot: float) -> None:
    """뿔에 걸린 꼬마 연"""

    def draw(c: Big) -> None:
        dan(c, [(x + 4, y + 11), (x + 14, y + 16), (x + 24, y + 11), (x + 34, y + 17)], 2, 5)
        c.pose(rot, (0, 0), (x, y))
        m = c.poly([(-11, -12), (11, -12), (11, 12), (-11, 12)], IV[3], sep=INK, full=True)
        paint(c, m & c.poly_mask([(0, -14), (14, -14), (14, 14), (0, 14)]), IV[2])
        paint(c, m & c.poly_mask([(-14, 5), (14, 5), (14, 14), (-14, 14)]), BLUE[3])
        for q in ([(-11, -12), (11, 12)], [(11, -12), (-11, 12)]):
            c.line(q, PAPER[0], m)
        # 흰 바탕 한가운데의 붉은 원은 다른 뜻으로 읽힌다. 방패연처럼 이마의 반달과 뚫린 구멍으로 그린다
        px, py = c.at(0, -13)
        moon = m & (np.hypot(c.xx - px, c.yy - py) < 6)
        paint(c, moon, RED[2])
        paint(c, moon & (c.xx > px + 1.6), RED[1])
        px, py = c.at(0, 1)
        d = np.hypot(c.xx - px, c.yy - py)
        paint(c, m & (d < 5.6), FOX[3])
        paint(c, m & (d < 5.6) & (c.xx + c.yy > px + py + 2), FOX[2])
        c.pose()
        hole = np.array(c.cv.im)
        hole[d < 3.7] = 0
        c.cv.im = Image.fromarray(hole, "RGBA")
        c.cv.d = ImageDraw.Draw(c.cv.im)

    over(a, draw)


def gust(a: Big, pts: Sequence[Pt], w: float = 1.6) -> None:
    over(a, lambda c: c.limb(pts, [0.6, *[w] * (len(pts) - 2), 0.6], [STEEL[4], WHITE]))


def king_air(a: Big, name: str) -> None:
    """몸 밖의 것과 움직임"""
    if name == "idle":
        puffs(a, [(22, 20, 5.8), (170, 140, 5.8)])
    elif name == "breathe":
        puffs(a, [(19, 20, 5.8), (173, 140, 5.8)])
    elif name == "ready":
        streak(a, [[(60, 128), (66, 131)], [(74, 122), (79, 126)], [(90, 137), (84, 134)], [(20, 100), (16, 96)], [(12, 112), (7, 111)]])
        streak(a, [[(30, 20), (35, 24)], [(26, 34), (32, 35)]], BRASS[3])
    elif name == "strike":
        gust(a, [(30, 30), (54, 22), (80, 20), (100, 26)])
        gust(a, [(16, 44), (34, 38), (50, 36)], 1.2)
        streak(a, [[(5, 140), (11, 143)], [(20, 148), (26, 146)]], BRASS[3])
    elif name == "cast":
        gust(a, [(30, 54), (20, 50), (10, 54), (6, 64), (13, 69), (18, 63)], 1.8)
        gust(a, [(30, 60), (22, 66), (20, 78), (10, 84), (5, 78)], 1.6)
        gust(a, [(30, 50), (24, 38), (12, 32), (5, 38), (10, 43)], 1.6)
    elif name == "hurt":
        scrap_kite(a, 99, 18, -18)
        for x, y, k in ((50, 18, 2), (30, 60, 1), (150, 20, 2)):
            star4(a, x, y, BRASS[3], k)
    else:
        puffs(a, [(115, 11, 8.8)])
        # 대롱대롱 흔들린다
        streak(a, [[(30, 78), (26, 84), (24, 90)], [(20, 80), (17, 86)], [(183, 88), (186, 95), (186, 102)]])


# ================================================================ 노리개
def charm() -> Cv:
    """용의 비늘 한 장에 구름무늬. 24x24"""
    a = Big(24, 24)
    a.pose(26, (0, 0), (11.8, 12.2))
    # 뾰족한 뿌리에서 둥근 끝으로 퍼지는 꼴. 뿌리가 뭉툭하면 알로 보인다
    m = a.puff(a.shape([(0, -12), (4, -7.4), (7, -2.4), (8.4, 3), (6.2, 7.4), (0, 9.4), (-6.2, 7.8), (-9, 3), (-7.6, -2.4), (-4, -7.4)]), JADE, 7, bias=0.12)
    # 뿌리에서 퍼지는 결
    for u in (-3.4, 0, 3.4):
        a.line([(u * 0.3, -11), (u, -4)], JADE[1], m)
    # 둥근 끝을 따라 도는 금빛 테 두 줄과 그 안의 그늘 한 줄
    x, y = a.at(0, 1)
    low = a.yy - y + (a.xx - x) * -0.44 > -1
    left = m
    for lit, dim in ((BRASS[3], BRASS[1]), (FIRE[4], BRASS[2]), (JADE[1], JADE[0])):
        q = np.pad(left, 1)
        core = left & q[:-2, 1:-1] & q[2:, 1:-1] & q[1:-1, :-2] & q[1:-1, 2:]
        paint(a, left & ~core & low, dim)
        paint(a, left & ~core & low & (a.xx < x + 1), lit)
        left = core
    a.pose()
    # 소용돌이가 둘이면 두 눈으로 보인다. 하나만 감고 꼬리를 길게 흘린다
    a.cv.grid(5, 8, [
        "...wwwww.....",
        "..wwlllww....",
        ".wwlwwwlww...",
        ".wwlwllwlwww.",
        ".wwlwwlwlwwww",
        "..wwlllwwwww.",
        "wwwwwwwwwws..",
        ".sswwwwsss...",
        "...ssss......",
    ], {"w": WHITE, "l": NIGHT[4], "s": STEEL[3]})
    return a.outline().cv


# ================================================================ 저장
def zoom(im: Image.Image, k: int, bg: str) -> Image.Image:
    cell = Image.new("RGBA", im.size, rgba(bg))
    cell.alpha_composite(im)
    return cell.resize((im.width * k, im.height * k), Image.Resampling.NEAREST)


def inspect(name: str, cv: Cv, low: tuple[int, int]) -> None:
    """반투명, 잘림, 아래 끝의 높이를 본다"""
    px = np.array(cv.im)
    assert set(np.unique(px[:, :, 3])) <= {0, 255}, f"{name}: 반투명 픽셀"
    edge = np.concatenate([px[0], px[-1], px[:, 0], px[:, -1]])
    cut = (edge[:, 3] > 0) & (edge != rgba(INK)).any(-1)
    assert not cut.any(), f"{name}: 가장자리 잘림 {int(cut.sum())}px"
    y = int(np.nonzero((px == rgba(INK)).all(-1))[0].max())
    assert low[0] <= y <= low[1], f"{name}: 아래 끝 y={y}, 기대 {low}"


def gallery(to: Path, small: Image.Image, big: Image.Image, icon: Image.Image) -> None:
    """확대한 그림과 1배 그림, 검은 윤곽, 노리개를 밝은 바탕과 어두운 바탕에 모은다"""
    light, dark = "#606c3c", "#30281f"
    to.mkdir(parents=True, exist_ok=True)
    black = Image.new("RGBA", small.size, (0, 0, 0, 0))
    black.paste(Image.new("RGBA", small.size, rgba(INK)), (0, 0), small.getchannel("A"))
    W = 2240
    page = Image.new("RGBA", (W, small.height * 4 + KH * 6 + 12), rgba(dark))
    page.paste(zoom(small, 4, light), (0, 0))
    page.paste(zoom(small, 4, dark), (970, 0))
    x, y = 1940, 4
    for im, bg in ((small, light), (small, dark), (black, light)):
        page.paste(zoom(im, 1, bg), (x, y))
        y += small.height + 4
    for i, (k, bg) in enumerate(((6, light), (1, light), (1, dark))):
        page.paste(zoom(icon, k, bg), (x + (0, 150, 180)[i], y))
    y = small.height * 4 + 4
    page.paste(zoom(big.crop((0, 0, KW * 4, KH)), 2, light), (0, y))
    page.paste(zoom(big.crop((KW * 4, 0, big.width, KH)), 2, dark), (0, y + KH * 2))
    page.paste(zoom(big, 1, light), (0, y + KH * 4 + 4))
    page.paste(zoom(big, 1, dark), (0, y + KH * 5 + 6))
    page.convert("RGB").save(to / "all.png")
    for i in range(0, 5, 2):
        zoom(small.crop((0, i * FH, small.width, min(5, i + 2) * FH)), 7, (light, dark, light)[i // 2]).convert("RGB").save(to / f"mobs{i // 2}.png")
    for i in range(0, 7, 2):
        zoom(big.crop((i * KW, 0, min(7, i + 2) * KW, KH)), 5, (light, dark)[i // 2 % 2]).convert("RGB").save(to / f"king{i // 2}.png")
    zoom(icon, 16, light).convert("RGB").save(to / "charm.png")


def main() -> None:
    mobs = {n: [d(f).cv for f in range(5)] for n, d in MOBS.items()}
    lord = [kitedragon(n).cv for n in KING_COLS]
    small, big, icon = sheet(list(mobs.values()), FW, FH), sheet([lord], KW, KH), charm().im
    # 검사에 걸린 칸도 눈으로 보아야 하므로 미리보기를 먼저 뽑는다
    if "--preview" in sys.argv:
        gallery(Path(sys.argv[sys.argv.index("--preview") + 1]), small, big, icon)
    for n, row in mobs.items():
        for f, cv in enumerate(row):
            inspect(f"{n} {f}", cv, AIR.get(n, (FOOT, FOOT)))
    for n, cv in zip(KING_COLS, lord):
        inspect(f"kitedragon {n}", cv, (KFOOT - 14, KFOOT))
    for im in (small, big, icon):
        assert not off_palette(im), f"팔레트 밖 색 {off_palette(im)}"
    top = int(np.nonzero(np.array(lord[0].im)[:, :, 3])[0].min())
    save(small, "mobs_kitehill.png", {"fw": FW, "fh": FH, "rows": list(mobs)})
    save(big, "boss_kitedragon.png", {
        "fw": KW, "fh": KH, "ox": KING_X, "oy": KFOOT + 1, "tall": KFOOT + 1 - top, "rows": [{c: i for i, c in enumerate(KING_COLS)}],
    })


if __name__ == "__main__":
    main()
