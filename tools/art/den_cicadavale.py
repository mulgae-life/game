"""곁 사냥터 "매미 골": 매미 굼벵이, 매미, 하루살이, 여치와 왕 매미 명창, 북채 노리개.

실행: python3 tools/art/den_cicadavale.py [--preview 폴더]
결과: public/assets/mobs_cicadavale.png/json(48x48, 다섯 칸씩 네 줄)
      public/assets/boss_cicadaking.png/json(128x128, 일곱 칸)
몹의 칸은 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다. 하루살이는 떠 있다.
"""
from __future__ import annotations

import math
import sys
from functools import lru_cache
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

from boss_kit import Big, finish, plug, polar
from mob_kit import WHITE, Pt, Ramp, along, face, paint, spline
from pix import INK, PAL, Cv, off_palette, rgba, save, sheet

P = PAL
IV, HAIR, DIRT, PAPER, LACQ, RED = P["ivory"], P["hair"], P["dirt"], P["paper"], P["lacquer"], P["red"]
FOX, FIRE, ROSE, BRASS, ROCK, LEAF = P["fox"], P["fire"], P["rose"], P["brass"], P["rock"], P["leaf"]
BLUE, STEEL, PURPLE, NIGHT, TEAL, HEAL = P["blue"], P["steel"], P["purple"], P["night"], P["teal"], P["heal"]
WATER, FF, GLOW = P["water"], P["foxfire"], P["glow"][0]

FW = FH = 48
FOOT = 45  # 몹의 발바닥 외곽선이 놓이는 줄
KW = KH = 128
KFOOT = 125  # 왕의 발바닥 외곽선이 놓이는 줄


# ================================================================ 함께 쓰는 붓
def over(a: Big, draw: Callable[[Big], None]) -> None:
    """다 그린 그림 위에 따로 외곽선을 두른 조각을 얹는다"""
    c = Big(a.w, a.h)
    draw(c)
    a.cv.paste(c.outline().cv, 0, 0)


def streak(a: Big, lines: Sequence[Sequence[Pt]], c: str = IV[3]) -> None:
    """외곽선 없는 움직임 선"""
    for ln in lines:
        a.line(ln, c)


def part(a: Big, pts: Sequence[Pt], rr: Sequence[float], ramp: Ramp, bias: float = 0) -> np.ndarray:
    """검은 테를 두른 덩어리"""
    return a.limb(pts, rr, ramp, sep=INK, full=True, bias=bias)


def rings(a: Big, m: np.ndarray, pts: Sequence[Pt], rr: Sequence[float], cuts: Sequence[float], c: str, w: float = 0.03) -> None:
    """몸통을 가로지르는 마디 선. cuts는 길이 방향 위치(0~1)"""
    _, t = along(a, pts, rr)
    for k in cuts:
        paint(a, m & (np.abs(t - k) < w), c)


PANE = [STEEL[3], STEEL[4], WHITE]
THROUGH = [NIGHT[2], NIGHT[3], NIGHT[4], BLUE[3], BLUE[4], STEEL[2], STEEL[3], STEEL[4], WATER[2], WATER[3], WATER[4], LEAF[1], LEAF[2], LEAF[3], TEAL[1], TEAL[2], TEAL[3], IV[1], IV[2]]


@lru_cache(maxsize=None)
def tinted(c: tuple[int, int, int]) -> tuple[int, int, int, int]:
    """날개 너머로 보이는 빛깔. 반투명을 쓸 수 없어 가장 가까운 공용 색을 고른다"""
    sky = rgba(STEEL[4])
    want = [c[i] * 0.58 + sky[i] * 0.42 for i in range(3)]
    return min((rgba(q) for q in THROUGH), key=lambda q: sum((q[i] - want[i]) ** 2 for i in range(3)))


def glass(a: Big, m: np.ndarray, veins: Sequence[Sequence[Pt]], vein: str = TEAL[1], pane: Ramp = PANE, glint: float = 9) -> None:
    """비치는 날개. 뒤에 그린 몸은 옅게 비치고, 맥은 몸 위로도 지난다"""
    solid = a._alpha()
    a._sep(m, INK, True)
    px = np.array(a.cv.im)
    for y, x in np.argwhere(m & solid):
        px[y, x] = tinted(tuple(int(v) for v in px[y, x, :3]))
    a.cv.im.paste(Image.fromarray(px, "RGBA"), (0, 0))
    free = m & ~solid
    # 비스듬히 스치는 빛
    band = np.floor((a.xx + a.yy * 0.8) / glint) % 3
    a._put(free, np.where(band == 0, 2, np.where(band == 1, 1, 0)), pane)
    for v in veins:
        a.line([tuple(q) for q in spline(v, 8)], vein, m)


def music(a: Cv, x: int, y: int, c: str = BRASS[3], two: bool = False) -> None:
    """소리꾼 둘레에 뜨는 콩나물 대가리"""
    rows = ["...kkkkk.", "...kccck.", "...kckck.", "...kckck.", ".kkkckkkk", "kccckccck", "kccckccck", ".kkk.kkk."] if two else ["...kkk.", "...kck.", "...kcck", "...kckk", ".kkkck.", "kcccck.", "kcccck.", ".kkkk.."]
    a.grid(x, y, rows, {"k": INK, "c": c})


def star4(a: Cv, x: int, y: int, c: str = BRASS[3], n: int = 1) -> None:
    a.dots([(x + i, y) for i in range(-n, n + 1)] + [(x, y + i) for i in range(-n, n + 1)], c)


def settle(a: Big, foot: int = FOOT) -> Big:
    """부위 사이의 틈을 메우고, 외곽선을 두르고, 가장 낮은 점을 바닥 줄에 맞춘다"""
    plug(a, 5)
    b = finish(a, a.h - 1)
    low = int(np.nonzero(b._alpha().any(1))[0].max())
    b.cv = b.cv.shift(0, foot - low)
    return b


# ================================================================ 매미 굼벵이
SHELL = [DIRT[0], DIRT[1], LACQ[4], FOX[2], FOX[3]]
SHELL_FAR = [DIRT[0], DIRT[1], LACQ[3]]
MUG = [LACQ[4], FOX[2], FOX[3], GLOW]
HOOK = [DIRT[2], PAPER[1], PAPER[3]]
GRUB = {"k": INK, "w": WHITE, "p": ROSE[2], "m": RED[0], "t": ROSE[1], "d": DIRT[1], "i": NIGHT[1]}
CRAM = [
    ".kk.....kk..",
    "kkkkk.kkkkkk",
    "wwkkk.wwwkkk",
    "wwkk..wwwkk.",
    ".dd....ddd..",
    "p..........p",
    "....kk......",
]
CRAM_HUM = [
    ".kk.....kk..",
    "............",
    "kkkkk.kkkkkk",
    ".kkk...kkkk.",
    ".dd....ddd..",
    "p...kkk....p",
    "....kmk.....",
    "....kkk.....",
]
CRAM_AH = [
    "kk.......kk.",
    "..k.....k...",
    "kkkk..kkkkk.",
    "............",
    "p..kkkkk...p",
    "...kmmmk....",
    "...kmmmk....",
    "...kttmk....",
    "....kkk.....",
]
CRAM_YAH = [
    "kk......kk..",
    ".kkk..kkkk..",
    "wwkk..wwkkk.",
    "wwkk..wwkkk.",
    "............",
    "p.kkkkkkk..p",
    "..kwwwwwk...",
    "..kmmtttk...",
    "...kkkkk....",
]
CRAM_OUCH = [
    "kk......kk..",
    "..kk..kk....",
    "kk......kk..",
    "............",
    "p.kkkkkk...p",
    "..kmmmmk....",
    "..kmttmk....",
    "...kkkk.....",
]


def shell(a: Big, pts: Sequence[Pt], rr: Sequence[float]) -> np.ndarray:
    """등이 굽은 마디 껍질. 끝이 꽁무니다"""
    m = part(a, pts, rr, SHELL, 0.02)
    rings(a, m, pts, rr, (0.3, 0.48, 0.66, 0.83), DIRT[0], 0.026)
    return m


def mud(a: Big, m: np.ndarray, spots: Sequence[tuple[float, float, float]]) -> None:
    """마른 흙 자국"""
    for x, y, r in spots:
        a.ell(x, y, r * 1.3, r, [ROCK[2], ROCK[3]], clip=m)


def sod(a: Big, x: float, y: float, rot: float = 0) -> None:
    """정수리에 이고 나온 흙덩이와 풀 두 가닥"""
    a.pose(rot, (0, 0), (x, y))
    for q in ([(0, -1), (-2, -5), (-6, -6)], [(0, -1), (1, -5), (4, -7)]):
        part(a, q, [0.9, 1.3, 0.5], [LEAF[2], LEAF[3], LEAF[4]])
    part(a, [(-4, 0.6), (0, -0.6), (4, 0.8)], [1.6, 2.4, 1.6], [ROCK[1], ROCK[2], ROCK[3]])
    a.px([(-2, -1), (2, 0)], ROCK[4])
    a.pose()


def satchel(a: Big, x: float, y: float, rot: float = 0) -> None:
    """쪽빛 보자기로 싼 책 보따리. 옆으로 책배가 보인다"""
    a.pose(rot, (0, 0), (x, y))
    for dy, w, c in ((4.4, 8, PURPLE[2]), (0.4, 7, TEAL[1]), (-3.6, 7.6, RED[2])):
        a.puff(a.shape([(-w, dy - 2), (w, dy - 2), (w, dy + 2), (-w, dy + 2)], False), [c], 2, sep=INK, full=True)
        a.line([(-w, dy), (w, dy)], IV[3])
        a.line([(-w, dy + 1), (w, dy + 1)], IV[2])
    for s in (-1, 1):
        part(a, [(0, -6), (s * 3, -9.6), (s * 5.4, -8)], [1, 1.6, 0.8], BLUE[2:])
    m = a.puff(a.shape([(-2.4, -6), (2.4, -6), (2.4, 6.6), (-2.4, 6.6)], False), BLUE[1:4], 3, sep=INK, full=True)
    a.line([(1, -5), (1, 5)], BLUE[1], m)
    a.ell(0, -6, 1.9, 1.7, BLUE[2:], sep=INK, full=True)
    a.pose()


def book(a: Big, x: float, y: float, rot: float, c: Ramp) -> None:
    a.pose(rot, (0, 0), (x, y))
    a.puff(a.shape([(-4, -2.6), (4, -2.6), (4, 2.6), (-4, 2.6)], False), c, 2, sep=INK, full=True)
    a.line([(-3, 2), (3, 2)], IV[3])
    a.pose()


def hooked(a: Big, sh: Pt, el: Pt, wr: Pt, bend: Pt, tip: Pt, far: bool = False) -> None:
    """땅을 파던 앞발. 팔뚝이 굵고 끝은 갈고리다"""
    r = SHELL_FAR if far else SHELL[1:]
    part(a, [wr, bend, tip], [2.2, 1.9, 0.5], HOOK)
    part(a, [sh, el], [2, 2.3], r)
    part(a, [el, wr], [2.6, 2.4], r)


def stub(a: Big, hip: Pt, foot: Pt, far: bool = False) -> None:
    c = SHELL_FAR if far else SHELL[1:4]
    part(a, [hip, foot], [2.4, 1.7], c)
    part(a, [(foot[0] + 0.6, foot[1] + 0.4), (foot[0] - 2.4, foot[1] + 0.6)], [1.4, 1.2], c)


def grub_head(a: Big, x: float, y: float, rows: Sequence[str], rot: float = 0, hat: bool = True) -> None:
    for s in (-1, 1):
        part(a, [(x + s * 4, y - 6), (x + s * 7, y - 9), (x + s * 10, y - 8.4)], [0.8, 0.7, 0.5], [LACQ[2], LACQ[4]])
    a.ell(x, y, 8.8, 7.6, MUG, sep=INK, full=True, bias=0.02)
    face(a, x - 1.4, y + 1.2, rows, GRUB)
    if hat:
        sod(a, x + 0.6, y - 7.4, rot)


def nymph(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        hooked(a, (17, 34 + b), (12, 38 + b), (7, 35 + b), (5, 30 + b), (8.4, 27.4 + b), True)
        stub(a, (32, 39), (35, 43.4), True)
        satchel(a, 36, 17.4 + b, 20)
        q = [(20, 28 + b), (28, 24.6 + b), (35, 31 + b * 0.6), (34, 40)]
        m = shell(a, q, [6, 7.6, 7, 3.4])
        mud(a, m, ((36, 38, 2.4), (29, 32, 1.6)))
        # 가슴에 비껴 맨 끈
        a.limb([(33, 18.6 + b), (26, 25 + b), (24, 34 + b)], [0.9] * 3, [BLUE[2], BLUE[3]], sep=INK, full=True, clip=m)
        stub(a, (26, 38), (23, 43.4))
        grub_head(a, 17, 25 + b, CRAM_HUM if b else CRAM)
        hooked(a, (22, 34 + b), (19, 39.4 + b), (13, 38.6 + b), (9.6, 35 + b), (12.4, 31.4 + b))
    elif f == 2:
        # 등을 한껏 말고 갈고리를 치켜든 채 목청을 가다듬는다
        hooked(a, (21, 30), (15, 25), (14, 16), (10.6, 10), (4.6, 12), True)
        stub(a, (33, 39), (37, 43.4), True)
        satchel(a, 36.6, 19, 32)
        q = [(22, 30), (30, 25), (37, 32), (34, 40.6)]
        m = shell(a, q, [6, 8, 7.4, 3.4])
        mud(a, m, ((38, 38, 2.4), (31, 33, 1.6)))
        a.limb([(37, 19), (29, 26), (26, 36)], [0.9] * 3, [BLUE[2], BLUE[3]], sep=INK, full=True, clip=m)
        stub(a, (27, 38.6), (23, 43.4))
        grub_head(a, 20, 28.6, CRAM_AH)
        hooked(a, (24, 36.6), (16, 39), (9, 34), (5, 28), (8, 22))
    elif f == 3:
        # 뒷발로 땅을 차며 갈고리로 긁어내린다
        stub(a, (36, 33), (42, 39.4), True)
        satchel(a, 35, 13, -6)
        q = [(20, 23), (29, 23), (36, 28), (39, 34)]
        m = shell(a, q, [6, 7.4, 6.6, 3])
        mud(a, m, ((38, 32, 2), (29, 28, 1.6)))
        a.limb([(32, 16), (26, 21), (25, 30)], [0.9] * 3, [BLUE[2], BLUE[3]], sep=INK, full=True, clip=m)
        stub(a, (32, 34), (33, 43.4))
        hooked(a, (17, 26), (11, 23), (8, 16), (5, 10.6), (2.4, 15), True)
        grub_head(a, 19, 20, CRAM_YAH, -8)
        hooked(a, (23, 30), (18, 34.6), (12, 34), (6.4, 34.6), (4, 41))
    else:
        # 껍질이 등에서 터져 여린 속살이 비치고 책이 쏟아진다
        hooked(a, (19, 32), (13, 31), (8, 26), (5, 21), (8.4, 18), True)
        stub(a, (30, 39), (24, 43.4), True)
        q = [(23, 30), (30, 26), (36, 32), (34, 40)]
        m = shell(a, q, [6, 7.8, 7, 3.4])
        mud(a, m, ((37, 38, 2.4),))
        split = a.shape([(27, 17), (31, 22), (34, 21), (36, 26), (41, 27), (38, 30), (33, 28), (30, 26), (28, 22)], False)
        a.puff(split & m, [HEAL[1], HEAL[2], HEAL[3]], 3, sep=INK, full=True)
        stub(a, (35, 39), (40, 42))
        grub_head(a, 20, 27, CRAM_OUCH, 0, False)
        hooked(a, (24, 35), (18, 38.6), (11, 38), (5.6, 36), (3, 40))
    a = settle(a)
    if f == 2:
        music(a.cv, 38, 1)
    elif f == 3:
        clear = ~a._alpha()
        for r in (8.4, 11.6):
            a.line([polar((14, 26), t, r) for t in range(140, 226, 9)], WHITE, clear)
        streak(a, [[(43, 22), (46, 22)], [(42, 28), (46, 28)]])
        over(a, lambda c: [c.ell(x, y, r, r, [ROCK[2], ROCK[3], ROCK[4]]) for x, y, r in ((11, 43, 1.8), (14, 41.6, 1.6))])
    elif f == 4:
        over(a, lambda c: sod(c, 13, 12, -30))
        over(a, lambda c: book(c, 41, 13, 28, [RED[1], RED[2]]))
        over(a, lambda c: book(c, 29, 6.6, -18, [TEAL[1], TEAL[2]]))
        star4(a.cv, 21, 11)
    return a


# ================================================================ 매미
# 풀빛으로 칠하면 개구리로 보인다. 검푸른 몸에 무늬만 풀빛이다
HIDE = [WATER[0], TEAL[0], WATER[1], TEAL[1], TEAL[2]]
HIDE_FAR = [WATER[0], TEAL[0], WATER[1]]
BELLY = [FOX[1], FOX[2], FOX[3], GLOW]
SNOUT = [LEAF[2], LEAF[3], LEAF[4], BRASS[3]]
# 노란 눈은 우물 개구리와 겹친다. 매미답게 붉은 겹눈으로 한다
EYEBALL = [RED[2], RED[3], FOX[3]]
# 감은 눈의 먹선이 묻히지 않게 눈꺼풀은 몸보다 밝다
LID = [TEAL[1], TEAL[2], TEAL[3]]


def bulge(a: Big, x: float, y: float, mood: str, s: int, r: float = 4) -> None:
    """머리 끝에 툭 튀어나온 눈. s는 왼쪽이 -1, 오른쪽이 1"""
    m = a.ell(x, y, r, r, EYEBALL, sep=INK, full=True, bias=0.2)
    cx, cy = a.ip(x, y)
    if mood in ("half", "shut", "tight", "fierce"):
        lid = {"half": cy - 0.5, "fierce": cy - 0.5 - s * (a.xx - cx) * 0.5}.get(mood, a.yy + 1)
        a.ell(x, y, r, r, LID, clip=m & (a.yy < lid), bias=0.16)
        if mood in ("half", "fierce"):
            paint(a, m & (a.yy >= lid) & (a.yy < lid + 1), INK)
    if mood == "shut":
        a.cv.dots([(cx - 2, cy), (cx - 1, cy + 1), (cx, cy + 1), (cx + 1, cy + 1), (cx + 2, cy)], INK)
    elif mood == "tight":
        a.cv.dots([(cx + s * (abs(j) - 1), cy + j) for j in (-2, -1, 0, 1, 2)], INK)
    elif mood == "wide":
        a.cv.rect(cx - 1, cy - 1, 2, 3, INK).px(cx - 1, cy - 1, WHITE)
    else:
        a.cv.rect(cx - 2, cy + 1, 2, 2, INK)


def cicada_head(a: Big, x: float, y: float, mood: str, rot: float = 0, gape: float = 0) -> None:
    """옆으로 넓은 머리. 눈이 양 끝에 튀어나오고 가운데에 주름진 코가 있다"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (0, 0), (x, y))
    for s in (-1, 1):
        part(a, [(s * 2, -5), (s * 3.4, -8.6)], [0.7, 0.5], [TEAL[1], TEAL[2]])
    a.ell(0, 0, 10.4, 6.6, HIDE, sep=INK, full=True, bias=0.06)
    # 이마의 홑눈 셋
    a.px([(-2, -4), (0, -5), (2, -4)], BRASS[3])
    if gape:
        a.ell(-1.6, 6.4, 3 * gape, 3 * gape, [RED[0]], sep=INK, full=True)
        a.ell(-1.6, 7.4, 1.8 * gape, 1.4 * gape, [ROSE[1]])
    n = a.ell(-1.4, 2.2, 3.2, 4, SNOUT, sep=INK, full=True, bias=0.1)
    for k in (-0.8, 1.2, 3.2):
        a.line([(-5, 2 + k - 0.6), (-1.4, 2 + k), (2.4, 2 + k - 0.6)], LEAF[2], n)
    for s in (-1, 1):
        a.px([(s * 5.4 - 0.6, 3.4), (s * 6.4 - 0.6, 3.4)], ROSE[2])
        bulge(a, s * 9.4 - 0.4, -1.8, mood, s)
    a.ang, a.piv, a.off = keep


def towel(a: Big, x: float, y: float, end: Sequence[Pt]) -> None:
    """목에 감은 흰 수건"""
    part(a, end, [1.6, 1.9, 2], [IV[1], IV[2], IV[3], WHITE])
    part(a, [(x - 5.4, y - 0.6), (x, y + 1.2), (x + 5.4, y - 0.8)], [1.9, 2.3, 1.9], [IV[1], IV[2], IV[3], WHITE])
    a.px([(x - 2, y + 1), (x + 2, y + 1)], IV[1])


def morning_glory(a: Big, mouth: Pt, deg: float, ln: float = 9, r: float = 6.4, ramp: Ramp = (BLUE[1], BLUE[2], BLUE[3], BLUE[4])) -> Pt:
    """입에 댄 나팔꽃. deg는 꽃이 벌어진 쪽. 꽃 가운데 자리를 돌려준다"""
    c, s = math.cos(math.radians(deg)), -math.sin(math.radians(deg))

    def on(u: float, v: float) -> Pt:
        return (mouth[0] + c * u - s * v, mouth[1] + s * u + c * v)

    a.puff(a.shape([on(0, -1), on(ln * 0.55, -1.5), on(ln * 0.85, -r * 0.55), on(ln, -r * 0.8), on(ln, r * 0.8), on(ln * 0.85, r * 0.55), on(ln * 0.55, 1.5), on(0, 1)], False), [PURPLE[2], PURPLE[3], PURPLE[4], WHITE], 4, sep=INK, full=True)
    x, y = on(ln, 0)
    a.ell(x, y, r * 0.52, r, ramp, rot=-deg, sep=INK, full=True, bias=0.1)
    # 흰 별 줄과 환한 목구멍
    for t in (90, 30, -30, -90, 150, 210):
        v, u = math.sin(math.radians(t)) * r * 0.86, math.cos(math.radians(t)) * r * 0.4
        a.line([(x, y), (x + c * u - s * v, y + s * u + c * v)], PURPLE[4])
    a.ell(x, y, r * 0.26, r * 0.42, [WHITE], rot=-deg)
    a.px([(x, y)], BRASS[3])
    part(a, [on(0.4, 0), on(2, 0)], [1.5, 1.5], [LEAF[2], LEAF[3]])
    return x, y


def bonnet(a: Big, x: float, y: float, rot: float) -> None:
    """고깔처럼 뒤집어쓴 나팔꽃. (x, y)는 꽃 가장자리 가운데"""
    a.pose(rot, (0, 0), (x, y))
    part(a, [(0, -8), (1, -10), (4, -10)], [1.1, 0.9, 0.7], [LEAF[2], LEAF[3]])
    m = a.puff(a.shape([(-8, 0), (-3, -4), (-1.4, -8.4), (1.4, -8.4), (3, -4), (8, 0), (4, 1.6), (0, 0.4), (-4, 1.6)], False), [BLUE[1], BLUE[2], BLUE[3], BLUE[4]], 4, sep=INK, full=True, bias=0.05)
    for u in (-4.6, 0, 4.6):
        a.line([(u * 0.2, -7), (u, 0)], PURPLE[4], m)
    a.pose()


def twig(a: Big, pts: Sequence[Pt], far: bool = False, r: float = 1.6) -> None:
    """가는 팔다리와 두 갈래 손끝"""
    part(a, pts, [r + 0.3] + [r] * (len(pts) - 2) + [r * 0.8], HIDE_FAR if far else HIDE[1:])
    a.ell(*pts[-1], 1.8, 1.7, HIDE_FAR if far else HIDE[1:], sep=INK, full=True, bias=0.1)


def boot(a: Big, hip: Pt, knee: Pt, foot: Pt, far: bool = False) -> None:
    """미투리를 신은 다리"""
    part(a, [hip, knee, foot], [2.2, 1.8, 1.5], HIDE_FAR if far else HIDE[1:])
    part(a, [(foot[0] + 1.4, foot[1] + 0.8), (foot[0] - 3, foot[1] + 0.8)], [1.5, 1.4], PAPER[:3] if far else PAPER[1:])


def drum_belly(a: Big, x: float, y: float, rx: float, ry: float, rot: float = 0) -> None:
    """소리가 울리는 주름진 배"""
    a.ell(x, y, rx, ry, HIDE, rot=rot, sep=INK, full=True, bias=0.05)
    m = a.ell(x - rx * 0.24, y + 0.4, rx * 0.72, ry * 0.86, BELLY, rot=rot, sep=LEAF[0], full=True, bias=0.08)
    for k in (-0.5, -0.1, 0.3, 0.68):
        a.line([(x - rx, y + ry * k - 0.6), (x - rx * 0.25, y + ry * k + 0.8), (x + rx * 0.6, y + ry * k - 0.6)], FOX[1], m)


def cicada_wing(a: Big, root: Pt, tip: Pt, w: float, side: float = 1) -> None:
    """어깨에서 늘어진 긴 날개. side는 불룩한 쪽"""
    (x0, y0), (x1, y1) = root, tip
    n = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / n, (y1 - y0) / n

    def on(t: float, v: float) -> Pt:
        return (x0 + ux * n * t - uy * w * v * side, y0 + uy * n * t + ux * w * v * side)

    m = a.shape([on(0, -0.2), on(0.28, -0.66), on(0.62, -0.64), on(0.9, -0.34), on(1.04, 0.04), on(0.86, 0.3), on(0.5, 0.42), on(0.12, 0.3)])
    glass(a, m, [[on(0.02, 0.1), on(0.5, 0.1), on(1.04, 0.04)], [on(0.14, 0), on(0.4, -0.36), on(0.92, -0.3)], [on(0.42, -0.34), on(0.52, 0.1)], [on(0.68, -0.34), on(0.74, 0.08)], [on(0.3, 0.1), on(0.42, 0.42)], [on(0.62, 0.1), on(0.7, 0.4)]], TEAL[1])


def cicada(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        boot(a, (31, 36), (33, 40), (33, 43), True)
        boot(a, (25, 37), (23, 40), (23, 43))
        cicada_wing(a, (25, 20 + b), (15, 43), 9, -1)
        drum_belly(a, 28, 29.6 + b, 6.6 + b * 0.5, 9)
        cicada_wing(a, (33, 19 + b), (44, 42.6), 13)
        towel(a, 28, 19 + b, [(31, 20 + b), (33, 24 + b), (33, 30 + b)])
        cicada_head(a, 29, 11 + b, "shut" if b else "half")
        morning_glory(a, (24.6, 18.6 + b), 186, 15, 7)
        twig(a, [(23, 25 + b), (17, 29 + b), (15.4, 22 + b)])
    elif f == 2:
        # 배를 북처럼 부풀리며 숨을 들이켠다
        boot(a, (30, 37), (33, 40), (33, 43), True)
        boot(a, (22, 38), (19, 40), (19, 43))
        cicada_wing(a, (34, 20), (44, 42), 13)
        drum_belly(a, 25.6, 30, 11.4, 10)
        towel(a, 28, 19, [(31, 20), (35, 22), (37, 27)])
        cicada_head(a, 30, 11.6, "shut", 14, 0.7)
        morning_glory(a, (13, 27), 140, 10, 6)
        twig(a, [(20, 23), (15, 25.6), (12.4, 26)])
        twig(a, [(34, 24), (39, 28), (35, 33)])
    elif f == 3:
        # 몸을 내밀며 소리를 뿜는다. 배가 홀쭉해지고 날개가 뒤로 날린다
        boot(a, (34, 35), (39, 38), (42, 42), True)
        boot(a, (30, 36), (28, 40), (25, 43))
        cicada_wing(a, (35, 23), (44, 3), 11)
        cicada_wing(a, (35, 24), (44, 40), 11)
        drum_belly(a, 34, 28, 5.6, 9, -20)
        towel(a, 32, 19.6, [(35, 20), (40, 18), (43, 21)])
        cicada_head(a, 30, 12, "tight", -10)
        morning_glory(a, (24.6, 19.6), 182, 15, 9.4)
        twig(a, [(29, 25), (22, 29), (17.6, 24)])
    else:
        # 나팔꽃이 머리에 거꾸로 씌워져 딸꾹질한다
        boot(a, (28, 37), (34, 38), (38, 35), True)
        boot(a, (24, 38), (26, 41), (25, 43))
        cicada_wing(a, (21, 23), (5, 35), 10, -1)
        drum_belly(a, 26, 30.6, 7.4, 8.4, 10)
        cicada_wing(a, (32, 22), (44, 37), 11)
        towel(a, 27, 21, [(30, 22), (35, 20), (37, 24)])
        cicada_head(a, 27, 15, "wide", 12, 0.9)
        twig(a, [(21, 26), (15, 24), (11, 18)])
        twig(a, [(32, 26), (38, 24), (41, 18)])
    a = settle(a)
    if f == 2:
        for q in ([(3, 12), (9, 15)], [(2, 18), (7, 19)], [(9, 8), (13, 12)]):
            streak(a, [q], WHITE)
    elif f == 3:
        clear = ~a._alpha()
        for r, c in ((5, WHITE), (8.4, PURPLE[4]), (11.8, BLUE[4])):
            a.line([polar((13, 19), t, r) for t in np.linspace(132, 228, 8)], c, clear)
    elif f == 4:
        over(a, lambda c: bonnet(c, 28.4, 10.8, 12))
        star4(a.cv, 6, 12)
        star4(a.cv, 43, 11)
    return a


# ================================================================ 하루살이
MITE = [FOX[2], FOX[3], BRASS[3], FIRE[4]]
MITE_FAR = [FOX[1], FOX[2], FOX[3]]
FETE = {"k": INK, "w": WHITE, "p": ROSE[2], "m": RED[0], "t": ROSE[1], "y": BRASS[3], "b": BLUE[2]}
WHEE = [
    ".kkk....kkk.",
    "kwwwk..kwwwk",
    "kwbkk..kwbkk",
    "kkkkk..kkkkk",
    ".kkk....kkk.",
    "p..kkkkk...p",
    "...kmmmk....",
    "....ktk.....",
]
WHEE_SHUT = [
    "............",
    "..k......k..",
    ".k.k....k.k.",
    "k...k..k...k",
    "............",
    "p..kkkkk...p",
    "...kmmmk....",
    "....ktk.....",
]
FUSE = [
    "k..........k",
    ".kkk....kkk.",
    "kwwwk..kwwwk",
    "kbkwk..kbkwk",
    ".kkk....kkk.",
    "p.kkkkkkk..p",
    "..kwwwwwk...",
    "...kkkkk....",
]
BANG = [
    "............",
    "kk......kk..",
    "..kk..kk....",
    "kk......kk..",
    "p.kkkkkk...p",
    "..kmmmmk....",
    "..kmttmk....",
    "...kkkk.....",
]
SOOT = [
    ".kkk....kkk.",
    "kwwwk..kwwwk",
    "kwkwk..kwkwk",
    "kwwwk..kwwwk",
    ".kkk....kkk.",
    "............",
    "...kwkwk....",
    "....w.w.....",
]


def cone(a: Big, x: float, y: float, rot: float = 0, h: float = 11) -> None:
    """반짝이 고깔모자. (x, y)는 챙 가운데"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (0, 0), (x, y))
    m = a.puff(a.shape([(-6, 0), (0, -h), (6, 0), (0, 1.6)], False), [PURPLE[1], PURPLE[2], PURPLE[3], PURPLE[4]], 5, sep=INK, full=True)
    for k in (-1.6, -6.6):
        a.limb([(-7, k + 2), (7, k - 2)], [1.1, 1.1], [BRASS[2], BRASS[3]], clip=m)
    a.px([(-1, -5), (1, -1)], WHITE)
    a.ell(0, -h, 2.2, 2.2, [RED[1], RED[2], RED[3]], sep=INK, full=True, bias=0.1)
    a.ang, a.piv, a.off = keep


def cracker(a: Big, x: float, y: float, deg: float, lit: bool = False) -> None:
    """붉은 종이 폭죽. deg는 심지가 난 쪽"""
    p, q = polar((x, y), deg + 180, 3.6), polar((x, y), deg, 3.6)
    e, z = polar(q, deg, 2.6), polar(q, deg + 24, 5)
    part(a, [q, e, z], [0.6, 0.6, 0.6], [IV[2], IV[3]])
    part(a, [p, q], [2.6, 2.6], [RED[0], RED[1], RED[2], RED[3]])
    c, s = math.cos(math.radians(deg + 90)), -math.sin(math.radians(deg + 90))
    for u in (-3.2, 3.2):
        o = polar((x, y), deg, u)
        a.line([(o[0] - c * 2.2, o[1] - s * 2.2), (o[0] + c * 2.2, o[1] + s * 2.2)], BRASS[3])
    if lit:
        spark(a, *z)


def spark(a: Big, x: float, y: float, k: float = 1) -> None:
    for t in range(0, 360, 45):
        a.line([(x, y), polar((x, y), t, (3.4 if t % 90 == 0 else 2.2) * k)], FIRE[3])
    a.ell(x, y, 1.3 * k, 1.3 * k, [WHITE])


def filaments(a: Big, root: Pt, tips: Sequence[tuple[Pt, Pt]]) -> None:
    """꼬리털 셋"""
    for mid, tip in tips:
        part(a, [root, mid, tip], [0.9, 0.8, 0.5], [FOX[1], FOX[3]])


def sail(a: Big, root: Pt, deg: float, ln: float, w: float) -> None:
    """등 위에 곧게 세운 세모 날개"""
    def on(u: float, v: float) -> Pt:
        c, s = math.cos(math.radians(deg)), -math.sin(math.radians(deg))
        return (root[0] + c * u * ln - s * v * w, root[1] + s * u * ln + c * v * w)

    m = a.shape([on(0, 0), on(0.5, -0.5), on(0.96, -0.36), on(1, 0.1), on(0.8, 0.6), on(0.36, 0.56)])
    glass(a, m, [[on(0, 0), on(0.96, -0.1)], [on(0.1, 0), on(0.84, 0.4)], [on(0.44, -0.4), on(0.46, 0.5)], [on(0.72, -0.4), on(0.7, 0.5)]], FF[1], [FF[2], FF[3], WHITE], 6)


def wisp(a: Big, pts: Sequence[Pt], far: bool = False) -> None:
    part(a, pts, [1.3] * (len(pts) - 1) + [1.1], MITE_FAR if far else MITE)


def slim(a: Big, pts: Sequence[Pt], rr: Sequence[float]) -> None:
    """가늘고 마디 진 꽁무니"""
    m = part(a, pts, rr, MITE, 0.05)
    rings(a, m, pts, rr, (0.36, 0.54, 0.72, 0.88), FOX[1], 0.03)


def mite_head(a: Big, x: float, y: float, rows: Sequence[str], hat: float = 6, sooty: bool = False) -> None:
    a.ell(x, y, 8, 7, [HAIR[0], HAIR[1], HAIR[2], HAIR[3]] if sooty else MITE, sep=INK, full=True, bias=0.16)
    face(a, x - 0.6, y + 0.8, rows, FETE)
    if not sooty:
        cone(a, x + 1.6, y - 6, hat)


def mayfly(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        filaments(a, (36, 26), (((40, 22 - b), (43.6, 11 - b)), ((41, 25), (45, 18 - b * 2)), ((41, 28), (45, 27 - b * 2))))
        sail(a, (25, 24), 58 + b * 6, 21, 9)
        wisp(a, [(25, 30), (28, 33), (26, 34.6)], True)
        slim(a, [(21, 27), (28, 30), (36, 26)], [4, 3, 1.5])
        wisp(a, [(22, 30), (20, 33), (22, 35)])
        wisp(a, [(20, 28), (25, 32), (31, 32)], True)
        cracker(a, 33, 31, 70)
        mite_head(a, 17, 20.6 + b, WHEE_SHUT if b else WHEE)
        wisp(a, [(16, 28), (11, 31), (8, 27)])
        cracker(a, 7, 26 - b, 104)
    elif f == 2:
        # 심지에 불을 붙이고 들떠서 몸을 만다
        filaments(a, (36, 28), (((40, 22), (41, 11)), ((42, 25), (45, 17)), ((42, 29), (45, 26))))
        sail(a, (28, 25), 44, 19, 8)
        wisp(a, [(27, 31), (24, 34), (27, 34.6)], True)
        slim(a, [(23, 28), (28, 32), (36, 28)], [4, 3.4, 1.6])
        wisp(a, [(24, 31), (20, 34), (23, 35)])
        mite_head(a, 21, 20.6, FUSE, 12)
        wisp(a, [(20, 28), (15, 32), (10, 30)])
        wisp(a, [(24, 28), (18, 32), (13, 32)], True)
        cracker(a, 14, 30, 122)
        cracker(a, 7, 30, 96)
    elif f == 3:
        # 두 팔과 다리를 활짝 벌리고 통째로 터진다
        filaments(a, (33, 26), (((38, 21), (43, 13)), ((40, 25), (45, 23)), ((39, 28), (44, 31))))
        sail(a, (26, 21), 50, 18, 8)
        wisp(a, [(26, 27), (31, 30), (34, 34)], True)
        slim(a, [(22, 25), (28, 27), (34, 26)], [4.4, 3.2, 1.6])
        wisp(a, [(21, 28), (18, 32), (13, 34)])
        mite_head(a, 19, 19.6, BANG, -10)
        wisp(a, [(16, 25), (10, 27), (4, 24)])
        wisp(a, [(25, 23), (32, 21), (38, 23)])
    else:
        # 제 폭죽에 그을려 눈만 껌뻑인다
        filaments(a, (34, 31), (((39, 30), (41, 25)), ((40, 32), (44, 31)), ((38, 33.6), (42, 35))))
        sail(a, (27, 25), 34, 17, 8)
        slim(a, [(22, 28), (28, 31), (34, 31)], [4, 3.2, 1.6])
        wisp(a, [(24, 31), (24, 34), (21, 35)])
        wisp(a, [(26, 30), (32, 26), (33, 22)], True)
        mite_head(a, 19, 21, SOOT, 0, True)
        # 곤두선 그을린 머리털
        for t in (56, 80, 104, 128):
            part(a, [polar((19, 21), t, 6), polar((19, 21), t, 11)], [1, 0.5], [HAIR[0], HAIR[1]])
        wisp(a, [(17, 28), (11, 29), (8, 24)])
    a = settle(a, FOOT - 8)
    if f == 0:
        star4(a.cv, 6, 12)
    elif f == 1:
        star4(a.cv, 8, 10, ROSE[2])
        a.cv.px(5, 15, BRASS[3])
    elif f == 2:
        spark(a, 10, 21, 1.1)
        spark(a, 4.6, 21.4, 1)
    elif f == 3:
        # 몸 뒤에서 터지는 불꽃. 몸빛이 노래서 붉은 불을 깔아야 묻히지 않는다
        back = Big(48, 48)
        for c, k in ((FIRE[1], 1.0), (FIRE[2], 0.8)):
            q = [(k * (0.99 if i % 2 == 0 else 0.7), i * 360 / 28 + 3) for i in range(28)]
            back.poly([(23.5 + math.cos(math.radians(t)) * 22 * r, 19 + math.sin(math.radians(t)) * 17 * r) for r, t in q], c)
        back.outline()
        back.cv.paste(a.cv, 0, 0)
        a.cv = back.cv
        for x, y, c in ((3, 4, RED[2]), (11, 1, BLUE[3]), (41, 4, HEAL[2]), (44, 34, RED[2]), (2, 32, PURPLE[3]), (45, 9, BLUE[3]), (1, 13, HEAL[2]), (7, 36, BRASS[3])):
            a.cv.rect(x, y, 2, 2, c)
    elif f == 4:
        over(a, lambda c: cone(c, 9, 12, -34, 10))
        # 머리에서 오르는 연기. 겹친 두 덩이라야 돌멩이로 보이지 않는다
        over(a, lambda c: [c.ell(x, y, r, r, [IV[0], IV[1], IV[2]], bias=0.1) for x, y, r in ((29, 9, 2), (31.4, 7, 2.6), (36, 3.4, 1.7), (38, 4, 1.3))])
    return a


# ================================================================ 여치
JADE = [LEAF[1], HEAL[1], HEAL[2], HEAL[3]]
JADE_FAR = [HEAL[0], LEAF[2], HEAL[1]]
COAT = [BRASS[0], BRASS[1], BRASS[2], BRASS[3]]
COAT_FAR = COAT[:3]
FIDDLE = {"k": INK, "w": WHITE, "p": ROSE[2], "m": RED[0], "t": ROSE[1], "g": HEAL[1]}
RAPT = [
    ".kk....kk..",
    "k.........k",
    "kkkk..kkkk.",
    "wwkk..wwkk.",
    "kwkk..kwkk.",
    ".kk....kk..",
    "p.........p",
    "..kkk......",
]
RAPT_SHUT = [
    ".kk....kk..",
    "...........",
    "...........",
    "k..k..k..k.",
    ".kk....kk..",
    "p.........p",
    "..kkk......",
]
SQUINT = [
    "......kkkk.",
    "kkk........",
    "......kkkk.",
    "kkkk..kwwkk",
    "......kwkkk",
    "p......kkk.",
    "...kk......",
    "..k........",
]
SAW = [
    "k........k.",
    "kkk....kkk.",
    ".wkk..wkkk.",
    ".wkk..wkkk.",
    "...........",
    ".kkkkkkk..p",
    ".kwwwwwk...",
    "..kkkkk....",
]
SNAP = [
    "kk.....kk..",
    "..kk.kk....",
    "kk.....kk..",
    "...........",
    "p.kkkk....p",
    "..kmmk.....",
    "..kttk.....",
    "...kk......",
]


def feeler(a: Big, pts: Sequence[Pt], far: bool = False) -> None:
    """몸보다 긴 더듬이"""
    part(a, pts, [0.9] + [0.7] * (len(pts) - 2) + [0.5], [HEAL[1]] if far else [HEAL[1], HEAL[2]])


def fiddle(a: Big, x: float, y: float, ang: float, snap: bool = False) -> None:
    """해금. (x, y)는 울림통 가운데"""
    a.pose(ang, (0, 0), (x, y))
    for j in (-13, -17):
        part(a, [(1, j), (5, j - 0.4)], [0.8, 1], [IV[2], IV[3]])
    part(a, [(0, 0), (0, -11), (-0.4, -18), (-3.4, -20.4)], [1.3, 1.3, 1.3, 1.2], [LACQ[0], LACQ[1], LACQ[2]])
    a.ell(0, 0.4, 4, 4.2, [LACQ[1], LACQ[2], LACQ[3], LACQ[4]], sep=INK, full=True, bias=0.05)
    a.ell(-0.8, 0.6, 2, 2.4, [PAPER[2], PAPER[3]], bias=0.2)
    if snap:
        for q in ([(-2, -14), (-6, -12), (-4, -8), (-8, -6)], [(-2, -2), (-5, -4), (-3, -7)]):
            a.line([tuple(v) for v in spline(q, 6)], WHITE)
    else:
        a.line([(-2, -16), (-2, -3)], WHITE)
    a.pose()


def bow(a: Big, p: Pt, q: Pt) -> None:
    """활. p가 끝, q가 손잡이. 활대가 살짝 휜다"""
    n = math.hypot(q[0] - p[0], q[1] - p[1])
    ux, uy = (q[0] - p[0]) / n, (q[1] - p[1]) / n
    mid = ((p[0] + q[0]) / 2 + uy * 2.2, (p[1] + q[1]) / 2 - ux * 2.2)
    part(a, [p, q], [1.1, 1.1], [IV[3]])
    part(a, [p, mid, q], [0.8, 0.8, 0.9], [LACQ[3], LACQ[4]])
    a.line([p, q], WHITE)


def gourd(a: Big, x: float, y: float, rot: float = 0) -> None:
    """걸터앉은 늙은 호박"""
    a.pose(rot, (0, 0), (x, y))
    part(a, [(6, -5), (8, -8)], [1.3, 1], [LEAF[2], LEAF[3]])
    for dx, r in ((-6.6, 4.4), (6.6, 4.4), (-3.4, 5), (3.4, 5), (0, 5)):
        a.ell(dx, 0, r, 5.8, [LACQ[4], FOX[1], FOX[2], FOX[3]], sep=FOX[0] if dx not in (-6.6, 6.6) else INK, full=True, bias=0.02)
    a.pose()


def leafwing(a: Big, root: Pt, tip: Pt, w: float) -> None:
    """나뭇잎처럼 접은 날개"""
    (x0, y0), (x1, y1) = root, tip
    n = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / n, (y1 - y0) / n

    def on(t: float, v: float) -> Pt:
        return (x0 + ux * n * t + uy * w * v, y0 + uy * n * t - ux * w * v)

    m = a.shape([on(0, 0), on(0.3, 0.7), on(0.7, 0.62), on(1, 0), on(0.66, -0.4), on(0.26, -0.44)])
    a.puff(m, [LEAF[1], LEAF[2], LEAF[3], LEAF[4]], 5, sep=INK, full=True)
    a.line([on(0.05, 0), on(0.95, 0)], LEAF[4], m)
    for t in (0.26, 0.46, 0.66):
        a.line([on(t, 0), on(t + 0.14, 0.6)], LEAF[1], m)


def shank(a: Big, hip: Pt, knee: Pt, foot: Pt, far: bool = False) -> None:
    """굵은 허벅지와 가는 정강이, 코가 들린 신"""
    c = JADE_FAR if far else JADE
    part(a, [knee, foot], [1.4, 1.1], c)
    part(a, [(foot[0] + 1, foot[1] + 0.6), (foot[0] - 2, foot[1] + 0.8), (foot[0] - 3.8, foot[1] - 0.8)], [1.5, 1.4, 0.8], BLUE[1:4] if far else BLUE[2:])
    part(a, [hip, ((hip[0] * 2 + knee[0]) / 3, (hip[1] * 2 + knee[1]) / 3), knee], [3.2, 3.4, 1.6], c, 0.05)


def cuffed(a: Big, sh: Pt, el: Pt, hd: Pt, far: bool = False) -> None:
    """누런 악사 옷의 소매와 손"""
    c = JADE_FAR if far else JADE
    part(a, [el, hd], [1.4, 1.2], c)
    part(a, [sh, el], [2.3, 2.9], COAT_FAR if far else COAT)
    a.ell(*hd, 1.8, 1.8, c, sep=INK, full=True, bias=0.1)


def tabard(a: Big, neck: Pt, hip: Pt) -> None:
    """누런 웃옷과 쪽빛 띠"""
    (nx, ny), (hx, hy) = neck, hip
    m = part(a, [(nx, ny), ((nx + hx) / 2, (ny + hy) / 2), (hx, hy)], [4, 5, 5.4], COAT, 0.04)
    a.line([(nx - 3, ny - 1), (nx, ny + 4), (nx + 0.6, ny + 7)], WHITE, m)
    a.limb([(hx - 6, hy - 1.6), (hx, hy), (hx + 6, hy - 1.8)], [1.3] * 3, [BLUE[2], BLUE[3]], sep=INK, full=True, clip=m)


def long_head(a: Big, x: float, y: float, rows: Sequence[str], rot: float = 0) -> None:
    """이마가 뒤로 넘어가고 턱이 뾰족한 긴 얼굴"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (0, 0), (x, y))
    m = a.shape([(-3, -7.4), (4, -8.6), (8.4, -4), (7.6, 1.6), (2, 6.4), (-4, 8.6), (-7.4, 6.4), (-7.6, -1)])
    a.puff(m, JADE, 6, sep=INK, full=True, bias=0.12)
    face(a, -0.6, 0.4, rows, FIDDLE)
    # 귀 옆에 꽂은 붉은 꽃
    for t in range(0, 360, 72):
        q = polar((7.4, -5.4), t + 18, 2)
        a.ell(*q, 1.5, 1.5, [RED[1], RED[2], RED[3]], sep=None, bias=0.1)
    a.px([(7.4, -5.4)], BRASS[3])
    a.ang, a.piv, a.off = keep


def katydid(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        # 두 더듬이가 나란하면 외곽선끼리 붙어 검은 띠가 된다. 뒤의 것은 위로 벌린다
        feeler(a, [(26, 9 + b), (31, 4.4 + b), (38, 4 + b), (45, 9 + b * 2)], True)
        leafwing(a, (31, 20 + b), (44, 39), 8)
        gourd(a, 30, 39)
        shank(a, (28, 33), (18, 33.6), (17, 43), True)
        tabard(a, (27, 22 + b), (29, 31))
        shank(a, (30, 33), (18, 28.6), (10, 36))
        fiddle(a, 13, 25, -4)
        cuffed(a, (24, 22 + b), (20, 21 + b), (13.6, 14 + b), True)
        long_head(a, 23.6, 13 + b, RAPT_SHUT if b else RAPT)
        feeler(a, [(21, 6 + b), (24, 3.6 + b), (32, 5.4 + b), (37.6, 13 + b * 2), (38.6, 24 + b * 2)])
        bow(a, (3 + b * 3, 20.6), (24 + b * 3, 23))
        cuffed(a, (31, 23 + b), (33, 29 + b), (25 + b * 3, 23.6))
    elif f == 2:
        # 한쪽 눈을 감고 활이 곧은지 겨누어 본다
        feeler(a, [(29, 9), (34, 4), (40, 3.4), (45, 7)], True)
        leafwing(a, (33, 21), (44, 38), 8)
        gourd(a, 31, 39)
        shank(a, (29, 33), (19, 33.6), (18, 43), True)
        tabard(a, (30, 23), (30, 31))
        fiddle(a, 21, 27.6, 34)
        shank(a, (31, 33), (19, 30.6), (11, 37))
        cuffed(a, (26, 23), (22, 28), (16, 24), True)
        long_head(a, 27, 14, SQUINT, 6)
        feeler(a, [(25, 6.6), (28, 4), (35, 5.6), (40, 13), (41, 24)])
        bow(a, (3, 7), (19, 21))
        cuffed(a, (34, 24), (31, 30), (20, 22.4))
    elif f == 3:
        # 엉덩이를 떼고 활을 도끼처럼 내리긋는다
        feeler(a, [(23, 8), (30, 3.6), (38, 3), (45, 7)], True)
        leafwing(a, (31, 20), (43, 30), 8)
        gourd(a, 34, 39)
        shank(a, (31, 32), (38, 27), (40, 33), True)
        tabard(a, (25, 21), (30, 30))
        shank(a, (29, 32), (17, 31), (15, 43))
        fiddle(a, 15, 27.6, -20)
        cuffed(a, (21, 22), (16, 22), (9, 18), True)
        long_head(a, 20.6, 12.6, SAW, -8)
        feeler(a, [(18, 5.6), (22, 3.6), (30, 5.4), (37, 11.6), (41, 21)])
        bow(a, (4, 38), (21, 25))
        cuffed(a, (29, 22), (31, 28), (22, 25))
    else:
        # 줄이 끊어지고 더듬이가 엉킨 채 호박에서 미끄러진다
        gourd(a, 34, 39, 14)
        leafwing(a, (28, 24), (42, 29), 8)
        shank(a, (25, 38), (16, 33), (9, 37), True)
        tabard(a, (22, 26), (26, 37))
        shank(a, (27, 40), (17, 39), (8, 43))
        fiddle(a, 9, 27, -16, True)
        cuffed(a, (18, 27), (13, 27), (8, 21), True)
        long_head(a, 21, 17.6, SNAP, 12)
        feeler(a, [(20, 9.6), (23, 5), (30, 4.6), (31, 9), (26, 10), (26, 4.6), (34, 4), (41, 8)])
        cuffed(a, (27, 27), (34, 25), (38, 18))
        bow(a, (31, 12), (44, 19))
    a = settle(a)
    if f == 2:
        star4(a.cv, 4, 4, WHITE, 2)
    elif f == 3:
        clear = ~a._alpha()
        for r, c in ((7, WHITE), (10.6, BRASS[3])):
            a.line([polar((12, 27), t, r) for t in np.linspace(140, 226, 9)], c, clear)
        music(a.cv, 1, 2)
    elif f == 4:
        star4(a.cv, 6, 8)
        star4(a.cv, 42, 11, WHITE)
    return a


MOBS: dict[str, Callable[[int], Big]] = {"nymph": nymph, "cicada": cicada, "mayfly": mayfly, "katydid": katydid}
AIR = {"mayfly": (8, 14)}


# ================================================================ 매미 명창
SILK = [IV[1], IV[2], IV[3], WHITE]
SILK_FAR = [IV[0], IV[1], IV[2], IV[3]]
VEST = [BLUE[0], BLUE[1], BLUE[2], BLUE[3]]
HORSE = [HAIR[0], HAIR[0], HAIR[1], HAIR[2]]
BAMBOO = [DIRT[2], DIRT[3], DIRT[4], DIRT[5]]
BARK = [DIRT[0], DIRT[1], LACQ[4], FOX[2], FOX[3]]


def shifted(p: Pt, q: Pt, k: float = 1) -> Pt:
    return (p[0] + q[0] * k, p[1] + q[1] * k)


def great_wing(a: Big, root: Pt, tip: Pt, w: float) -> None:
    """도포 자락처럼 늘어진 큰 날개. w가 음수면 왼쪽으로 불룩하다"""
    (x0, y0), (x1, y1) = root, tip
    n = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / n, (y1 - y0) / n

    def on(t: float, v: float) -> Pt:
        return (x0 + ux * n * t + uy * w * v, y0 + uy * n * t - ux * w * v)

    m = a.shape([on(0, 0.1), on(0.14, 0.5), on(0.4, 0.72), on(0.7, 0.62), on(0.92, 0.32), on(1.02, -0.04), on(0.86, -0.26), on(0.5, -0.36), on(0.12, -0.26)])
    cells = [
        [on(0, 0), on(0.3, 0.02), on(0.7, -0.02), on(1.02, -0.04)],
        [on(0.04, 0.14), on(0.24, 0.36), on(0.56, 0.42), on(0.95, 0.2)],
        [on(0.26, 0.36), on(0.34, 0.02)], [on(0.46, 0.42), on(0.52, 0.0)], [on(0.64, 0.42), on(0.7, 0.0)], [on(0.8, 0.34), on(0.84, 0.0)],
        [on(0.36, 0.4), on(0.44, 0.7)], [on(0.56, 0.42), on(0.64, 0.66)], [on(0.74, 0.38), on(0.84, 0.48)],
        [on(0.24, 0.0), on(0.36, -0.32)], [on(0.46, 0), on(0.58, -0.34)], [on(0.66, 0), on(0.78, -0.3)],
    ]
    glass(a, m, cells, TEAL[1], PANE, 13)
    # 앞깃의 굵은 맥
    a.limb([on(0.02, 0.2), on(0.16, 0.5), on(0.4, 0.69), on(0.7, 0.59)], [1.5, 1.3, 1.1, 0.7], [TEAL[0], TEAL[1]], clip=m)


def wide_sleeve(a: Big, sh: Pt, el: Pt, wr: Pt, drop: Pt, far: bool = False, r: float = 7) -> None:
    """넓은 도포 소매. drop은 소매 입구가 늘어진 방향과 길이"""
    c = SILK_FAR if far else SILK
    ux, uy = wr[0] - sh[0], wr[1] - sh[1]
    n = math.hypot(ux, uy) or 1
    # 겨드랑이는 소매가 늘어진 쪽에 있다
    s = 1 if (-uy * drop[0] + ux * drop[1]) > 0 else -1
    nx, ny = -uy / n * s, ux / n * s
    m = a.shape([shifted(sh, (nx, ny), -r * 0.8), shifted(el, (nx, ny), -r * 0.62), wr, shifted(wr, drop), shifted(el, (nx * r * 0.9 + drop[0] * 0.5, ny * r * 0.9 + drop[1] * 0.5)), shifted(sh, (nx, ny), r)])
    a.puff(m, c, 8, sep=INK, full=True, bias=0.02)
    low = shifted(wr, drop)
    a.fold([shifted(el, (nx, ny), r * 0.1), shifted(shifted(el, (nx, ny), r * 0.5), drop, 0.4), shifted(low, (el[0] - wr[0], el[1] - wr[1]), 0.24)], m, c, 1.2)
    a.fold([shifted(sh, (nx, ny), r * 0.1), shifted(el, (nx, ny), r * 1.1)], m, c, 1.2)
    # 쪽빛 끝동
    a.limb([shifted(wr, drop, 0.03), shifted(wr, drop, 0.97)], [1.7, 1.7], VEST[1:], sep=INK, full=True)


def palm(a: Big, x: float, y: float, fingers: Sequence[float], far: bool = False, r: float = 3.4) -> None:
    """세 갈래 손. fingers는 손가락이 향하는 각도"""
    c = HIDE_FAR if far else HIDE[1:]
    for t in fingers:
        part(a, [(x, y), polar((x, y), t, r * 1.3), polar((x, y), t, r * 2.1)], [1.8, 1.5, 0.9], c)
    a.ell(x, y, r, r * 0.94, c, sep=INK, full=True, bias=0.06)


def folded_fan(a: Big, p: Pt, deg: float, ln: float = 28) -> None:
    """접은 합죽선. p는 손잡이 쪽 끝. 선추가 달렸다"""
    part(a, [p, shifted(p, (-1.4, 5)), shifted(p, (-0.6, 9))], [0.7, 0.7, 0.7], RED[1:3])
    part(a, [shifted(p, (-0.6, 9)), shifted(p, (0.2, 15))], [1.5, 2.1], RED[1:])
    q = polar(p, deg, ln)
    d = polar((0, 0), deg + 90, 1)
    m = a.shape([shifted(p, d, -1.8), shifted(p, d, 1.8), shifted(q, d, 3.8), shifted(q, d, -3.8)], False)
    a._sep(m, INK, True)
    paint(a, m, DIRT[4])
    # 겉대 사이로 접힌 종이가 보인다
    side = (a.xx - a.at(*p)[0]) * d[0] + (a.yy - a.at(*p)[1]) * d[1]
    far = np.hypot(a.xx - a.at(*p)[0], a.yy - a.at(*p)[1]) > ln * 0.3
    paint(a, m & far & (np.abs(side) < 2.4), IV[3])
    paint(a, m & far & (np.abs(side) < 0.6), IV[1])
    paint(a, m & (side > 2.4), DIRT[2])
    a.ell(*polar(p, deg, 1.6), 1.3, 1.3, [BRASS[3]])


def open_fan(a: Big, p: Pt, deg: float, spread: float, r: float, flower: bool = True) -> None:
    """활짝 편 합죽선. p는 사북, deg는 부채 가운데가 향하는 쪽"""
    part(a, [p, shifted(p, (1, 6)), shifted(p, (2.4, 10))], [0.7, 0.7, 0.7], RED[1:3])
    part(a, [shifted(p, (2.4, 10)), shifted(p, (4, 16))], [1.5, 2.1], RED[1:])
    n = 13
    ts = [deg - spread / 2 + spread * i / (n - 1) for i in range(n)]
    inner = r * 0.4
    # 살은 종이 아래에서 드러난다
    a.poly([p, *[polar(p, t, inner + 2) for t in ts]], DIRT[2], sep=INK, full=True)
    for t in ts:
        a.line([p, polar(p, t, inner + 2)], DIRT[5])
    m = a.shape([*[polar(p, t, r - (0 if i % 2 else 1.2)) for i, t in enumerate(ts)], *[polar(p, t, inner) for t in reversed(ts)]], False)
    a._sep(m, INK, True)
    x0, y0 = a.at(*p)
    tilt = math.degrees(a.ang)
    ang = (np.degrees(np.arctan2(y0 - a.yy, a.xx - x0)) + tilt - (deg - spread / 2) + 720) % 360
    step = ang / (spread / (n - 1))
    lit = 1 - ang / spread
    a._put(m, np.where(step % 2 < 1, 1, 2) + (lit < 0.42), [IV[2], WHITE, IV[3], IV[2]])
    a.limb([polar(p, t, r - 1.6) for t in ts], [0.9] * n, [BLUE[2]], clip=m)
    if flower:
        for t0, t1, k0, k1 in ((0.12, 0.44, 0.6, 0.74), (0.44, 0.86, 0.74, 0.58)):
            a.line([polar(p, deg - spread / 2 + spread * (t0 + (t1 - t0) * u), r * (k0 + (k1 - k0) * u)) for u in (0, 0.33, 0.66, 1)], LEAF[2], m)
        for t, k, c in ((0.24, 0.7, BLUE), (0.52, 0.72, RED), (0.78, 0.66, BLUE)):
            q = polar(p, deg - spread / 2 + spread * t, r * k)
            a.ell(*q, 3.2, 3.2, [c[2], c[3]], clip=m)
            a.px([q, shifted(q, (1, 0)), shifted(q, (0, 1)), shifted(q, (-1, 0)), shifted(q, (0, -1))], WHITE)
        for t, k in ((0.36, 0.62), (0.66, 0.8), (0.9, 0.74)):
            a.ell(*polar(p, deg - spread / 2 + spread * t, r * k), 1.9, 1.3, [LEAF[2], LEAF[3]], clip=m)
    for t in (ts[0], ts[-1]):
        part(a, [p, polar(p, t, r)], [1.2, 1.5], BAMBOO[1:])
    a.ell(*p, 1.8, 1.8, [BRASS[1], BRASS[3]], sep=INK, full=True)


def king_eye(a: Big, x: float, y: float, mood: str, s: int, r: float = 8.4) -> None:
    """툭 튀어나온 눈. 눈꺼풀을 내리깔면 거드름을 피우는 얼굴이 된다"""
    m = a.ell(x, y, r, r, [RED[1], *EYEBALL], sep=INK, full=True, bias=0.16)
    cx, cy = a.ip(x, y)
    if mood in ("shut", "joy", "tight"):
        a.ell(x, y, r, r, LID, clip=m, bias=0.16)
        if mood == "tight":
            for k in (0, 1):
                a.cv.dots([(cx + s * (abs(j) - 2) + k, cy + j) for j in range(-4, 5)], INK)
        else:
            d = -1 if mood == "joy" else 1
            for i in range(-5, 6):
                j = round((1 - (i / 5) ** 2) * 3) * d
                a.cv.dots([(cx + i, cy + j), (cx + i, cy + j + 1)], INK)
        return
    if mood == "wide":
        a.cv.rect(cx - 3, cy - 3, 5, 7, INK).rect(cx - 3, cy - 3, 2, 2, WHITE)
        return
    lid = {"half": np.full(a.xx.shape, float(cy)),"glare": cy - 3 - s * (a.xx - cx) * 0.34, "fierce": cy - 2 - s * (a.xx - cx) * 0.6}[mood]
    a.cv.rect(cx - 5, cy + (1 if mood == "half" else -1), 4, 5 if mood != "half" else 4, INK)
    a.cv.px(cx - 5, cy + (1 if mood == "half" else -1), WHITE)
    a.ell(x, y, r, r, LID, clip=m & (a.yy < lid), bias=0.1)
    paint(a, m & (a.yy >= lid) & (a.yy < lid + 1.6), INK)


def tall_gat(a: Big, x: float, y: float, rot: float = 0, cord: Sequence[Pt] | None = None) -> None:
    """넓은 갓. (x, y)는 양태 가운데. cord는 턱 아래로 늘어진 갓끈"""
    keep = a.ang, a.piv, a.off
    if cord:
        seen: list[tuple[int, int]] = []
        for q in spline(cord, 40):
            p = a.ip(*q)
            if not seen or abs(p[0] - seen[-1][0]) + abs(p[1] - seen[-1][1]) >= 4:
                seen.append(p)
        for u, v in seen:
            a.cv.rect(u - 1, v - 1, 5, 5, INK)
        for i, (u, v) in enumerate(seen):
            c = (BRASS, RED)[i % 3 == 2]
            a.cv.rect(u, v, 3, 3, c[2])
            a.cv.px(u, v, c[3]).px(u + 2, v + 2, c[1])
    x, y = a.at(x, y)
    a.pose(rot + math.degrees(keep[0]), (0, 0), (x, y))
    m = a.ell(0, 0, 32, 6, HORSE, sep=INK, full=True, bias=-0.14)
    for i in range(-30, 31, 4):
        a.line([(i, 2.6), (i * 0.4, -2.6)], HAIR[1] if i % 8 else HAIR[2], m)
    a.line([(-31, 0), (-24, -4), (-12, -5.4)], HAIR[3], m)
    a.line([(-12, -5.4), (12, -5.4), (24, -4), (31, 0)], HAIR[2], m)
    c = a.shape([(-11, 0), (-9, -18), (9, -18), (11, 0), (0, 2)], False)
    a.puff(c, HORSE, 7, sep=INK, full=True, bias=-0.04)
    a.line([(-6, -16), (-7.6, -6)], HAIR[3])
    a.line([(-8, -18), (8, -18)], HAIR[2])
    a.limb([(-12, -3), (0, -1.6), (12, -3)], [1.9] * 3, [PURPLE[1], PURPLE[2], PURPLE[3]], clip=c)
    # 정수리의 옥 장식
    a.ell(0, -20, 2.8, 2.4, TEAL, sep=INK, full=True, bias=0.1)
    a.ang, a.piv, a.off = keep


def king_head(a: Big, x: float, y: float, mood: str, mouth: str = "firm", rot: float = 0, hat: tuple[float, float, float] | None = (0, 0, 0)) -> None:
    """넓적한 매미 머리. 주름진 코 밑에 흰 수염을 길렀다"""
    keep = a.ang, a.piv, a.off
    base = a.at(x, y)
    a.pose(rot + math.degrees(keep[0]), (0, 0), base)
    jaw = {"sing": 6, "grin": 2, "ouch": 2}.get(mouth, 0)
    m = a.shape([(-20, -4), (-14, -12), (0, -14.6), (14, -12), (20, -4), (17, 7), (11, 15 + jaw), (-2, 19 + jaw), (-13, 15 + jaw), (-18, 6)])
    a.puff(m, HIDE, 10, sep=INK, full=True, bias=0.06)
    # 뺨의 풀빛 무늬
    for q in ([(12, 13), (15, 8), (14, 3)], [(-17, 6), (-15, 10), (-12, 14)]):
        a.limb(q, [0.9, 1.3, 0.8], [LEAF[3], LEAF[4]], clip=m)
    if mouth == "sing":
        a.ell(-3, 15.4, 8, 7.6, [RED[0]], sep=INK, full=True)
        a.ell(-3, 20, 5.6, 2.8, [ROSE[1], ROSE[2]])
        # 목젖
        part(a, [(-3, 8), (-3, 13)], [1, 1.5], [ROSE[1], ROSE[2]])
    elif mouth == "grin":
        q = a.shape([(-15, 7), (-3, 11), (10, 6.6), (6, 15), (-3, 18.4), (-11, 15)])
        a._sep(q, INK, True)
        paint(a, q, RED[0])
        a.limb([(-15, 8.4), (-3, 12.4), (10, 8)], [1.7] * 3, [WHITE], clip=q)
        a.ell(-3, 17.6, 5, 2.6, [ROSE[1], ROSE[2]], clip=q)
    elif mouth == "ouch":
        q = a.ell(-3, 14, 7.4, 4.6, [RED[0]], sep=INK, full=True)
        a.limb([(-9, 10.6), (-3, 10), (3, 10.6)], [1.4] * 3, [WHITE], clip=q)
        a.ell(-3, 17, 4, 1.8, [ROSE[1]], clip=q)
    else:
        # 밝은 턱에 꾹 다문 입
        a.ell(-3, 13.4, 9.4, 5, SNOUT[:3], sep=INK, full=True, bias=0.2)
        a.limb([(-8, 15.4), (-3, 13.4), (2, 15.4)], [0.8, 1, 0.8], [INK])
        a.line([(-4, 17), (-2, 17)], LEAF[1])
    # 콧수염. 노래하거나 웃으면 위로 솟는다
    ends = ((8, 6), (13, 7), (16, 3.6)) if mouth in ("sing", "grin") else ((7, 7.6), (11, 11), (13, 15))
    for s in (-1, 1):
        a.limb([(-3 + s, 7.4), *[(-3 + s * u, v) for u, v in ends]], [1.7, 2, 1.5, 0.6], SILK, sep=INK, full=True)
    n = a.shape([(-9, -1), (-7, -8), (-3.4, -10), (0.4, -8), (2, -1), (0, 5), (-3.6, 7.8), (-7.4, 5)])
    a.puff(n, SNOUT, 5, sep=INK, full=True, bias=0.1)
    for k in (-6, -3, 0, 3):
        a.line([(-10, k - 1), (-3.4, k + 0.6), (3, k - 1)], LEAF[2], n)
    for s in (-1, 1):
        king_eye(a, s * 18.6 - 0.6, -4, mood, s)
    if hat:
        dx, dy, r = hat
        tall_gat(a, 1 + dx, -14 + dy, r, [(-19, 6 + dy * 0.4), (-15, 22), (-2, 31), (11, 23), (17, 6)] if mood != "tight" else None)
    a.ang, a.piv, a.off = keep


def shoe(a: Big, hip: Pt, knee: Pt, foot: Pt) -> None:
    """흰 바지와 검은 갖신"""
    m = part(a, [hip, knee, shifted(foot, (0, -5))], [7.4, 7, 4.4], SILK)
    a.fold([knee, shifted(foot, (-1, -6))], m, SILK, 1.1)
    a.puff(a.shape([shifted(foot, (5, -4)), shifted(foot, (-3, -4)), shifted(foot, (-11, 0)), shifted(foot, (-12, 3)), shifted(foot, (6, 3)), shifted(foot, (7, 0))]), [HAIR[0], HAIR[1], HAIR[2]], 4, sep=INK, full=True)
    a.line([shifted(foot, (-11, 3)), shifted(foot, (6, 3))], IV[3])


def gown(a: Big, sway: float = 0, puffed: float = 0) -> None:
    """쪽빛 쾌자와 흰 동정, 붉은 술띠. sway는 자락이 쏠리는 쪽"""
    s, p = sway, puffed
    m = a.shape([(40, 60), (58, 56), (76, 60), (80 + p, 74), (78, 84), (84 + s, 100), (88 + s, 113), (70 + s, 115), (62 + s, 108), (57 + s * 0.7, 94), (52 + s, 108), (46 + s, 115), (28 + s, 112), (33 + s, 98), (38, 84), (36 - p, 72)], True)
    a.puff(m, VEST, 12, sep=INK, full=True, bias=-0.04)
    for q in ([(46, 88), (42 + s * 0.6, 100), (38 + s, 112)], [(52, 88), (49 + s * 0.6, 100), (46 + s, 113)], [(66, 88), (70 + s * 0.6, 100), (74 + s, 113)], [(73, 87), (78 + s * 0.6, 99), (82 + s, 112)]):
        a.fold(q, m, VEST, 1.4)
    # 자락 끝의 금박
    for q in ([(27 + s, 109), (38 + s, 112), (50 + s, 111)], [(65 + s, 111), (76 + s, 112), (88 + s, 110)]):
        a.limb(q, [1.2] * 3, [BRASS[1], BRASS[2]], clip=m)
    # 저고리 깃과 동정
    c = a.shape([(48, 57), (68, 57), (60, 80), (55, 80)], False)
    a.puff(c & m, SILK, 6, sep=INK, full=True)
    a.limb([(68, 58), (62, 68), (58, 75)], [1.7] * 3, [RED[1], RED[2]], clip=c & m)
    a.limb([(47, 58), (53, 68), (60, 80)], [1.7] * 3, SILK[1:], sep=IV[0], clip=c & m)
    a.limb([(37, 82), (57, 85), (79, 82)], [2.4] * 3, [RED[0], RED[1], RED[2]], sep=INK, full=True, clip=m)
    for q in ([(56, 85), (53 + s * 0.4, 94), (51 + s, 100)], [(57, 85), (59 + s * 0.4, 96), (60 + s, 104)]):
        a.limb(q, [1.2] * 3, RED[1:], sep=INK, full=True)
        e = q[-1]
        part(a, [e, shifted(e, (s * 0.2, 8))], [1.9, 2.7], RED[1:])
        a.ell(*e, 2.2, 1.8, BRASS[1:], sep=INK, full=True)
    part(a, [(53, 84.6), (56.6, 85), (60, 84.6)], [2, 2.6, 2], RED[1:])


# ---------------------------------------------------------------- 굼벵이 고수
DRUMMER = {"k": INK, "w": WHITE, "p": ROSE[2], "m": RED[0], "t": ROSE[1]}
BEAT = [
    ".kk.....kk.",
    "...........",
    "kkkk...kkkk",
    "wwkk...wwkk",
    "wwkk...wwkk",
    "p.........p",
    "....kkk....",
]
BEAT_SHUT = [
    ".kk.....kk.",
    "...........",
    "...........",
    "kkkk...kkkk",
    ".kk.....kk.",
    "p.........p",
    "....kkk....",
]
CHEER = [
    ".kk.....kk.",
    "k..k...k..k",
    "k..k...k..k",
    "...........",
    "p.kkkkkkk.p",
    "..kmmmmmk..",
    "...kmttk...",
    "....kkk....",
]
AGHAST = [
    "kkk.....kkk",
    "kwwk...kwwk",
    "kwkk...kwkk",
    "kwwk...kwwk",
    ".kk.....kk.",
    "...kkkkk...",
    "...kwkwk...",
    "...kkkkk...",
]


def soribuk(a: Big, x: float, y: float, r: float = 11, hit: bool = False) -> None:
    """소리북. 가죽 둘레에 놋쇠 못을 박았다"""
    part(a, [(x + 5, y), (x + 8, y)], [r * 0.98, r * 0.92], [LACQ[0], LACQ[1], LACQ[2], LACQ[3]])
    a.ell(x, y, r - 0.2, r - 0.2, [LACQ[1], LACQ[2], LACQ[3], LACQ[4]], sep=INK, full=True)
    for i in range(12):
        a.px([polar((x, y), i * 30, r - 1.8)], BRASS[3])
    m = a.ell(x, y, r - 2.6, r - 2.6, [PAPER[1], PAPER[2], PAPER[3]], sep=LACQ[0], full=True, bias=0.2)
    # 가죽 가운데의 삼태극
    for t, c in ((90, RED[2]), (210, BLUE[2]), (330, BRASS[2])):
        part_m = m & (np.hypot(a.xx - a.at(x, y)[0], a.yy - a.at(x, y)[1]) < 4.4)
        q = polar((x, y), t, 2.2)
        a.ell(*q, 2.4, 2.4, [c], clip=part_m)
    if hit:
        for t in (150, 180, 210):
            a.line([polar((x, y), t, r + 3), polar((x, y), t, r + 6)], WHITE)


def drummer(a: Big, mood: str, dy: float = 0, stick: float = 120, up: float = 0, hide: bool = False, stick_up: bool = True) -> None:
    """발치에서 북을 안은 작은 굼벵이. stick은 북채가 향하는 각도, up은 팔을 든 높이.
    내려친 북채는 북보다 앞에 있으므로 stick_up을 끄고 drum_hands가 그린다"""
    x, y = 110, 94 + dy
    if hide:
        y += 7
    # 굽은 등
    q = [(112, 101 + dy), (118, 104 + dy), (119, 112), (114, 119)]
    m = part(a, q, [6, 7, 7, 4.7], BARK, 0.02)
    rings(a, m, q, [6, 7, 7, 4.7],(0.35, 0.6, 0.82), DIRT[0], 0.03)
    for s in (0, 1):
        part(a, [(112 + s * 6, 119), (105 + s * 6, 121)], [3, 2.4], BARK[1:])
    if stick_up and not hide:
        beater(a, (118, 94 - up), stick)
    for s in (-1, 1):
        part(a, [(x + s * 4, y - 7), (x + s * 7, y - 11), (x + s * 9, y - 10)], [0.9, 0.8, 0.5], [LACQ[2], LACQ[4]])
    a.ell(x, y, 9.6, 8.6, MUG, sep=INK, full=True, bias=0.02)
    face(a, x - 1, y + 1.4, {"beat": BEAT, "shut": BEAT_SHUT, "cheer": CHEER, "aghast": AGHAST}[mood], DRUMMER)
    # 붉은 머리띠와 새싹
    a.limb([(x - 9, y - 4), (x, y - 6), (x + 9, y - 4)], [1.5] * 3, RED[1:], sep=INK, full=True, clip=(np.hypot((a.xx - x) / 9.8, (a.yy - y) / 8.8) <= 1))
    for q in ([(x, y - 8), (x - 2, y - 12), (x - 6, y - 13)], [(x, y - 8), (x + 1, y - 12), (x + 5, y - 14)]):
        part(a, q, [0.9, 1.5, 0.6], [LEAF[2], LEAF[3], LEAF[4]])


def beater(a: Big, hand: Pt, deg: float) -> None:
    """굼벵이가 쥔 북채"""
    tip = polar(hand, deg, 15)
    part(a, [polar(hand, deg + 180, 3), tip], [1, 1.2], [DIRT[3], DIRT[5]])
    a.ell(*tip, 2.4, 2.2, [DIRT[3], DIRT[4], DIRT[5]], sep=INK, full=True)


def drum_hands(a: Big, dy: float = 0, up: float = 0, hide: bool = False, down: bool = False) -> None:
    """북 앞으로 나온 두 손. 북을 그린 다음에 얹는다. down이면 북채로 가죽을 친다"""
    if hide:
        for x in (97, 107):
            part(a, [(x, 104), (x, 107)], [1.8, 1.4], BARK[1:])
        return
    if down:
        # 왼손은 북 가장자리를 짚고, 북채가 가죽 한가운데를 때린다
        part(a, [(104, 103 + dy), (96, 104 + dy), (91, 110)], [2.4, 2.2, 1.6], BARK[1:])
        part(a, [(117, 105 + dy), (121, 107), (117, 103)], [2.8, 2.6, 2], BARK[1:])
        beater(a, (117, 103), 197)
        a.ell(117, 103, 2.4, 2.4, BARK[2:], sep=INK, full=True, bias=0.1)
        return
    part(a, [(116, 105 + dy), (121, 101 - up), (118, 94 - up)], [2.8, 2.6, 2], BARK[1:])
    a.ell(118, 94 - up, 2.3, 2.3, BARK[2:], sep=INK, full=True, bias=0.1)
    part(a, [(106, 103 + dy), (100, 104 + dy), (96, 108)], [2.6, 2.3, 1.6], BARK[1:])


def king(name: str) -> Big:
    a = Big(KW, KH)
    piv = (60, 118)
    b = 1 if name == "breathe" else 0
    if name in ("idle", "breathe"):
        great_wing(a, (44, 64 + b), (22, 119), -26)
        shoe(a, (66, 104), (68, 110), (70, 121))
        shoe(a, (48, 104), (46, 110), (45, 121))
        a.pose(0, piv, (0, b))
        # 날개를 소매 위에 겹치면 비친 주름과 맥이 뒤엉킨다. 등 뒤로 늘어뜨린다
        great_wing(a, (74, 60), (110, 114 - b), 34)
        gown(a, 0, b * 1.6)
        wide_sleeve(a, (74, 66), (88, 77), (78, 87), (5, 16))
        wide_sleeve(a, (44, 67), (25, 77), (31, 87), (-2, 19))
        folded_fan(a, (40, 95), 115, 38)
        palm(a, 37, 87, (165, 195), r=3.6)
        king_head(a, 57, 38, "shut" if b else "half", "firm", 5)
        a.pose()
        # 숨쉬는 칸에서 북을 친다
        drummer(a, "shut" if b else "beat", b, 80, 3, stick_up=not b)
        soribuk(a, 100, 113)
        drum_hands(a, b, 3, down=bool(b))
    elif name == "ready":
        great_wing(a, (46, 64), (30, 119), -24)
        shoe(a, (70, 104), (76, 110), (80, 121))
        shoe(a, (50, 104), (46, 110), (42, 121))
        a.pose(5, piv, (4, 1))
        great_wing(a, (74, 60), (112, 108), 34)
        gown(a, 3)
        wide_sleeve(a, (74, 66), (88, 74), (90, 88), (-9, 14), True)
        wide_sleeve(a, (44, 67), (34, 80), (32, 88), (8, 18))
        king_head(a, 57, 39, "glare", "firm", 2)
        a.pose()
        open_fan(a, (31, 93), 122, 164, 31)
        palm(a, 32, 92, (60, 95))
        drummer(a, "beat", 0, 96, 5)
        soribuk(a, 100, 113)
        drum_hands(a, 0, 5)
    elif name == "strike":
        great_wing(a, (52, 60), (74, 14), -22)
        shoe(a, (74, 102), (84, 108), (90, 121))
        shoe(a, (50, 102), (38, 108), (34, 121))
        a.pose(-17, piv, (2, 2))
        great_wing(a, (76, 60), (118, 100), 30)
        gown(a, 8)
        wide_sleeve(a, (74, 66), (90, 62), (99, 72), (0, 17), True)
        king_head(a, 56, 38, "fierce", "ouch", 6)
        wide_sleeve(a, (47, 69), (37, 69), (31, 76), (10, 17))
        a.pose()
        folded_fan(a, (30, 91), 221, 36)
        palm(a, 26, 95, (150, 185, 330), r=4)
        drummer(a, "cheer", stick_up=False)
        soribuk(a, 100, 113, 11)
        drum_hands(a, down=True)
    elif name == "cast":
        great_wing(a, (46, 64), (10, 108), -28)
        shoe(a, (68, 104), (74, 110), (78, 121))
        shoe(a, (50, 104), (46, 110), (42, 121))
        a.pose(8, piv, (2, 0))
        gown(a, 0, 3)
        great_wing(a, (76, 62), (118, 94), 30)
        king_head(a, 59, 37, "tight", "sing", 18, (2, 0, 4))
        palm(a, 97, 62, (20, 50, 80))
        wide_sleeve(a, (74, 68), (88, 68), (95, 64), (1, 19))
        a.pose()
        open_fan(a, (21, 72), 128, 150, 20, False)
        palm(a, 22, 72, (70, 110))
        a.pose(8, piv, (2, 0))
        wide_sleeve(a, (44, 68), (30, 74), (18, 78), (6, 18))
        a.pose()
        drummer(a, "cheer", 0, 60, 8)
        soribuk(a, 100, 113)
        drum_hands(a, 0, 8)
    elif name == "hurt":
        great_wing(a, (46, 64), (14, 100), -26)
        shoe(a, (66, 104), (70, 110), (72, 121))
        shoe(a, (50, 104), (36, 108), (27, 113))
        a.pose(12, piv, (4, 0))
        gown(a, -4)
        great_wing(a, (76, 62), (108, 104), 28)
        palm(a, 96, 54, (30, 70, 110))
        wide_sleeve(a, (74, 68), (90, 68), (94, 58), (7, 15))
        king_head(a, 57, 40, "tight", "ouch", 6, (9, -3, 24))
        palm(a, 22, 60, (80, 120, 160))
        wide_sleeve(a, (44, 68), (30, 74), (22, 64), (-4, 17))
        a.pose()
        drummer(a, "aghast", 0, hide=True)
        soribuk(a, 100, 113)
        drum_hands(a, hide=True)
    else:
        # 어깨춤. 한 발을 들고 두 팔을 너울거린다
        great_wing(a, (46, 64), (16, 112), -28)
        shoe(a, (66, 104), (68, 110), (70, 121))
        shoe(a, (50, 104), (40, 104), (38, 114))
        a.pose(-6, piv, (2, 0))
        gown(a, 5, 2)
        great_wing(a, (76, 62), (112, 110), 28)
        wide_sleeve(a, (76, 66), (92, 56), (104, 62), (-3, 19))
        a.pose()
        open_fan(a, (103, 52), 62, 150, 20, False)
        palm(a, 102, 53, (60, 100))
        a.pose(-6, piv, (2, 0))
        palm(a, 14, 74, (220, 250, 280), r=3)
        wide_sleeve(a, (44, 66), (28, 58), (16, 66), (3, 20))
        king_head(a, 57, 39, "joy", "grin", -5)
        a.pose()
        drummer(a, "cheer", stick_up=False)
        soribuk(a, 100, 113, 11)
        drum_hands(a, down=True)
    plug(a, 14)
    a = finish(a, KFOOT)
    flourish(a, name)
    return a


def flourish(a: Big, name: str) -> None:
    """몸 밖의 소리와 바람"""
    clear = ~a._alpha() & (a.xx > 0)
    if name == "ready":
        for t in (150, 122, 94):
            a.line([polar((31, 93), t, 36), polar((31, 93), t, 41)], BRASS[3], clear)
    elif name == "strike":
        for r, t0, t1 in ((62, 146, 184), (56, 150, 182), (50, 154, 180)):
            a.line([polar((64, 98), t, r) for t in np.linspace(t0, t1, 14)], WHITE, clear)
        for t in (100, 140, 180):
            a.line([polar((5, 114), t, 4), polar((5, 114), t, 8)], BRASS[3], clear)
    elif name == "cast":
        # 입에서 퍼지는 소리
        for r, c in ((17, WHITE), (24, PURPLE[4]), (31, BLUE[4]), (38, HEAL[2])):
            q = [polar((61, 50), t, r) for t in np.linspace(146, 206, 16)]
            a.line(q, c, clear)
            a.line([shifted(p, (1, 0)) for p in q], c, clear)
        music(a.cv, 4, 6, BRASS[3], True)
        music(a.cv, 112, 30, RED[3])
    elif name == "hurt":
        over(a, lambda c: folded_fan(c, (24, 40), 152, 20))
        for x, y in ((44, 14), (16, 52), (118, 52)):
            star4(a.cv, x, y, BRASS[3], 2)
    elif name == "trance":
        music(a.cv, 6, 30, BRASS[3], True)
        music(a.cv, 118, 18, RED[3])
        music(a.cv, 16, 10, HEAL[2])
        over(a, lambda c: [c.ell(x, y, 2.4, 1.6, r, rot=t) for x, y, r, t in ((4, 52, BLUE[2:4], 30), (92, 20, [PURPLE[3], PURPLE[4]], -30), (121, 70, BLUE[2:4], 60), (30, 24, [PURPLE[3], PURPLE[4]], 10))])


KING_COLS = ("idle", "breathe", "ready", "strike", "cast", "hurt", "trance")


# ================================================================ 노리개
def charm() -> Cv:
    """매듭 술이 달린 북채. 24x24"""
    a = Big(24, 24)
    # 손잡이 끝에서 늘어진 끈과 매듭, 술
    a.limb([(17, 4), (20, 6), (19, 10)], [0.6] * 3, [RED[2]])
    # 술 가닥은 끝이 벌어져야 폭죽으로 보이지 않는다
    for q, c in (([(19, 14), (18, 17), (15, 20)], RED[2]), ([(19, 14), (19, 21)], RED[3]), ([(19, 14), (20, 17), (22, 20)], RED[1])):
        a.limb(q, [0.8] * len(q), [c])
    a.line([(19, 14), (17, 17), (17, 21)], RED[1])
    a.line([(19, 14), (21, 17), (21, 21)], RED[2])
    for p in ((17, 10), (21, 10), (18, 9), (20, 9), (18, 11), (20, 11), (19, 8), (19, 12), (19, 9), (19, 11), (18, 10), (20, 10)):
        a.px([p], RED[3] if p[0] < 19 else RED[2])
    a.px([(19, 10)], BRASS[3])
    a.line([(18, 14), (20, 14)], BRASS[3])
    # 채. 왼쪽 아래가 둥근 머리다
    part(a, [(5, 17), (16, 4.6)], [1.7, 1.6], [DIRT[1], DIRT[2], DIRT[4], DIRT[5]])
    part(a, [(4.4, 18), (6.4, 15.6)], [2.8, 2.5], [DIRT[2], DIRT[3], DIRT[4], DIRT[5]])
    part(a, [(12.6, 8.4), (16, 4.6)], [2, 2], [TEAL[0], TEAL[1], TEAL[2]])
    return a.outline().cv

# ================================================================ 저장
def inspect(name: str, cv: Cv, low: tuple[int, int]) -> None:
    """반투명, 잘림, 발바닥 높이를 본다"""
    px = np.array(cv.im)
    assert set(np.unique(px[:, :, 3])) <= {0, 255}, f"{name}: 반투명 픽셀"
    edge = np.concatenate([px[0], px[-1], px[:, 0], px[:, -1]])
    cut = (edge[:, 3] > 0) & (edge != rgba(INK)).any(-1)
    assert not cut.any(), f"{name}: 가장자리 잘림 {int(cut.sum())}px"
    y = int(np.nonzero(px[:, :, 3])[0].max())
    assert low[0] <= y <= low[1], f"{name}: 아래 끝 y={y}, 기대 {low}"


def main() -> None:
    mobs = {n: [draw(f).cv for f in range(5)] for n, draw in MOBS.items()}
    for n, row in mobs.items():
        lo, hi = AIR.get(n, (0, 0))
        for f, cv in enumerate(row):
            inspect(f"{n} {f}", cv, (FOOT - hi, FOOT - lo))
    lord = [king(n).cv for n in KING_COLS]
    for n, cv in zip(KING_COLS, lord):
        inspect(f"cicadaking {n}", cv, (KFOOT, KFOOT))
    small, big, icon = sheet(list(mobs.values()), FW, FH), sheet([lord], KW, KH), charm().im
    for im in (small, big, icon):
        assert not off_palette(im), f"팔레트 밖 색 {off_palette(im)}"
    top = int(np.nonzero(np.array(lord[0].im)[:, :, 3])[0].min())
    save(small, "mobs_cicadavale.png", {"fw": FW, "fh": FH, "rows": list(mobs)})
    save(big, "boss_cicadaking.png", {
        "fw": KW, "fh": KH, "ox": 58, "oy": KFOOT + 1, "tall": KFOOT + 1 - top, "rows": [{c: i for i, c in enumerate(KING_COLS)}],
    })
    if "--preview" in sys.argv:
        gallery(Path(sys.argv[sys.argv.index("--preview") + 1]), small, big, icon)


def gallery(to: Path, small: Image.Image, big: Image.Image, icon: Image.Image) -> None:
    """4배와 1배 그림, 검은 윤곽, 노리개를 밝은 바탕과 어두운 바탕에 모은다"""
    light, dark = "#606c3c", "#30281f"
    page = Image.new("RGBA", (KW * 16, 192 * 4 + KH * 8 + 150), rgba(dark))

    def put(im: Image.Image, x: int, y: int, k: int, bg: str, on: Image.Image = page) -> None:
        cell = Image.new("RGBA", im.size, rgba(bg))
        cell.alpha_composite(im)
        on.paste(cell.resize((im.width * k, im.height * k), Image.Resampling.NEAREST), (x, y))

    def black(im: Image.Image) -> Image.Image:
        out = Image.new("RGBA", im.size, (0, 0, 0, 0))
        out.paste(Image.new("RGBA", im.size, rgba(INK)), (0, 0), im.getchannel("A"))
        return out

    def king_at(i: int) -> Image.Image:
        return big.crop((i * KW, 0, (i + 1) * KW, KH))

    put(small, 0, 0, 4, light)
    put(small, 970, 0, 4, dark)
    for i, (k, bg) in enumerate(((3, light), (3, dark), (1, light))):
        put(icon, 1950, i * 90, k, bg)
    y = 768
    for i in range(len(KING_COLS)):
        put(king_at(i), i % 4 * KW * 4, y + i // 4 * KH * 4, 4, light if (i + i // 4) % 2 == 0 else dark)
    put(icon, 3 * KW * 4 + 120, y + KH * 4 + 110, 12, light)
    y += KH * 8 + 10
    put(big, 0, y, 1, light)
    put(small.crop((0, 0, 240, 96)), 910, y, 1, light)
    put(small.crop((0, 96, 240, 192)), 1160, y, 1, dark)
    for n in range(4):
        put(black(small).crop((0, n * FH, 144, (n + 1) * FH)), 1420 + n % 2 * 150, y + n // 2 * 50, 1, light)
    put(black(big).crop((0, 0, KW * 2, KH)), 1730, y, 1, light)
    to.mkdir(parents=True, exist_ok=True)
    page.convert("RGB").save(to / "all.png")
    for file, im, k in (("mobs.png", small, 6), ("king.png", big.crop((0, 0, KW * 4, KH)), 4), ("king2.png", big.crop((KW * 4, 0, KW * 7, KH)), 4)):
        one = Image.new("RGBA", (im.width * k, im.height * k))
        put(im, 0, 0, k, dark if file != "mobs.png" else light, one)
        one.convert("RGB").save(to / file)


if __name__ == "__main__":
    main()
