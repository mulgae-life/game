"""곁 사냥터 "벌레 먹은 쌀독": 쌀바구미, 바퀴, 귀뚜라미, 좀벌레, 새끼바퀴와 바퀴 대왕, 바퀴 더듬이 노리개.

실행: python3 tools/art/den_granary.py [--preview 폴더]
결과: public/assets/mobs_granary.png/json(48x48, 다섯 칸씩 한 줄에 한 종), public/assets/boss_roachking.png/json(여섯 칸)
몹의 칸은 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

from boss_kit import GROUND, Big, build, finish, polar
from mob_kit import WHITE, Pt, Ramp, along, check, face, paint, spline
from pix import INK, PAL, Cv, preview, save, sheet

P = PAL
IV, HAIR, DIRT, PAPER, LACQ = P["ivory"], P["hair"], P["dirt"], P["paper"], P["lacquer"]
RED, FIRE, FOX, ROSE, BRASS = P["red"], P["fire"], P["fox"], P["rose"], P["brass"]
STEEL, ROCK, BLUE, PURPLE, TEAL = P["steel"], P["rock"], P["blue"], P["purple"], P["teal"]
GLOW = P["glow"][0]
FOOT = 45  # 몹의 발바닥 외곽선이 놓이는 줄

RICE = [PAPER[2], IV[3], WHITE]
SHELL = [LACQ[0], LACQ[1], LACQ[2], LACQ[3], LACQ[4]]  # 윤이 나는 밤색 딱지
AMBER = [FOX[0], FOX[1], FOX[2], FOX[3]]  # 바퀴의 살빛
AMBER_FAR = [LACQ[1], FOX[0], FOX[1]]
BELLY = [FOX[1], FOX[2], FOX[3], GLOW]
CHINA = [STEEL[2], IV[2], IV[3], WHITE]  # 사발


# ---------------------------------------------------------------- 함께 쓰는 것
def crumbs(a: Big, pts: Sequence[tuple[int, int]], c: str = IV[3], d: str = PAPER[2]) -> None:
    """튀어 오른 낟알 부스러기. 외곽선까지 스스로 그린다"""
    for x, y in pts:
        a.cv.grid(x, y, [".kk.", "kwwk", "kwdk", ".kk."], {"k": INK, "w": c, "d": d})


def dash(a: Big, pts: Sequence[tuple[float, float, float, float]], c: str = IV[3]) -> None:
    """빠르기를 보이는 짧은 줄"""
    for x0, y0, x1, y1 in pts:
        a.limb([(x0, y0), (x1, y1)], [0.6, 0.6], [c])


def toe(a: Big, hip: Pt, foot: Pt, c: Ramp, r: float = 1.3, step: float = 3) -> None:
    """가는 다리와 앞을 보는 발"""
    x, y = foot
    a.limb([foot, (x - step, y + 0.2)], [r, r * 0.9], c, sep=INK, full=True)
    a.limb([hip, foot], [r * 1.2, r], c, sep=INK, full=True)


# ---------------------------------------------------------------- 쌀바구미
BEAN = [LACQ[0], LACQ[0], LACQ[1], LACQ[2]]  # 얼굴과 갈리도록 딱지만 검붉다
BEAN_FAR = [HAIR[0], DIRT[0], DIRT[1]]
MUG = [DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
WOOD = [PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
TOT = {"k": INK, "w": WHITE, "r": ROSE[1], "p": ROSE[2], "m": RED[0], "e": DIRT[5]}
TOT_FACE = [".www..wwww.", "wwwwwwwwwww", "wkkkwwkkkww", "wkwkwwkwkww", ".kkk..kkkw.", "p........pp"]
TOT_BLINK = ["...........", ".eee..eeee.", "keee..eeeek", "kkkk..kkkkk", ".kk....kkk.", "p........pp"]
TOT_MAD = ["kk.......kk", "wkkk...kkkw", "wwkkkwkkkww", "wkkkwwkkkww", ".wkw..wkww.", "p........pp"]
TOT_HURT = ["k..k...k..k", ".kk.....kk.", "k..k...k..k", "...........", "p...kk...pp", "...kmmk...."]


def measure(a: Big, x: float, y: float, rot: float = 0) -> None:
    """모자처럼 뒤집어쓴 됫박. (x, y)는 아래 테두리의 가운데"""
    a.pose(rot, (0, 0), (x, y))
    a.poly([(-7, -1), (-6, -7), (7, -7), (8, -1)], WOOD[2], sep=INK, full=True)
    a.poly([(-6, -7), (-3, -9), (10, -9), (7, -7)], WOOD[3], sep=None)
    a.poly([(7, -7), (10, -9), (11, -3), (8, -1)], WOOD[0], sep=None)
    a.line([(-6, -7), (7, -7), (8, -1)], INK)
    a.line([(7, -7), (10, -9)], INK)
    # 나뭇결과 테두리
    a.line([(-5, -5), (0, -5)], WOOD[1])
    a.line([(2, -4), (6, -4)], WOOD[1])
    a.line([(-7, -1), (8, -1)], DIRT[2])
    a.line([(-7, -2), (7, -2)], WOOD[1])
    a.pose()


def flung_measure(a: Big, x: float, y: float, rot: float) -> None:
    """벗겨져 날아가며 빈 속을 보이는 됫박"""
    a.pose(rot, (0, 0), (x, y))
    a.poly([(-7, -5), (-4, -8), (10, -8), (10, 1), (7, 4), (-7, 4)], WOOD[0], sep=INK, full=True)
    a.poly([(-7, -5), (7, -5), (7, 4), (-7, 4)], WOOD[3])
    a.poly([(-5, -3), (5, -3), (5, 2), (-5, 2)], DIRT[0])
    a.poly([(-5, 1), (-3, 0), (5, 0), (5, 2), (-5, 2)], WOOD[0])
    a.line([(7, -5), (10, -8)], INK)
    a.line([(-7, -5), (7, -5), (7, 4)], DIRT[2])
    a.pose()


def snout(a: Big, pts: Sequence[Pt]) -> None:
    rr = np.linspace(2.2, 1.0, len(pts)).tolist()
    a.limb(pts, rr, [DIRT[2], DIRT[3], DIRT[4]], sep=INK, full=True, bias=0.1)


def skewered(a: Big, x: float, y: float, rot: float) -> None:
    """코에 꿰인 쌀알. 뾰족한 쪽에 씨눈 자리가 있다"""
    a.ell(x, y, 4.3, 2.4, RICE, rot=rot, sep=INK, full=True, bias=0.05)
    u, v = polar((x, y), -rot, 3)
    a.stamp(u, v, [(0, 0), (1, 0)], PAPER[1])


def back(a: Big, x: float, y: float, rx: float, ry: float, rot: float) -> None:
    """골이 진 딱지와 주황 점 넷"""
    m = a.ell(x, y, rx, ry, BEAN, rot=rot, sep=INK, full=True, bias=0.05)
    a.pose(rot, (0, 0), (x, y))
    for k in (-0.42, 0.02, 0.46):
        a.line([(-rx * 0.8, ry * k), (0, ry * (k - 0.1)), (rx * 0.94, ry * k * 0.6)], HAIR[0], m)
    for i, j in ((-rx * 0.3, -ry * 0.62), (rx * 0.42, -ry * 0.44), (-rx * 0.24, ry * 0.22), (rx * 0.46, ry * 0.2)):
        a.ell(i, j, 1.8, 1.5, [FOX[1], FOX[2]], clip=m)
    a.pose()


def weevil(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        back(a, 35.4, 34.6 + b * 0.6, 9.6, 7.6, 8)
        toe(a, (30, 40), (28.6, 43.4), MUG[:3])
        toe(a, (39, 40), (40, 43.4), MUG[:3])
        a.ell(26, 34 + b, 8, 6.8, MUG, sep=INK, full=True, bias=0.06)
        toe(a, (23, 39 + b), (21.6, 43.4), MUG[:3])
        snout(a, [(19, 37 + b), (11, 36.4 + b), (2.4, 38 + b)])
        skewered(a, 13, 36.6 + b, 80)
        skewered(a, 7, 37.2 + b, 80)
        face(a, 24.4, 34.6 + b, TOT_BLINK if b else TOT_FACE, TOT)
        measure(a, 26.4, 30.6 + b, -4)
    elif f == 2:
        # 코를 치켜들고 뒷발로 땅을 긁는다
        back(a, 36, 36, 9, 7, 14)
        toe(a, (30, 41), (29, 43.4), MUG[:3])
        toe(a, (40, 40), (42, 43.4), MUG[:3], step=-2)
        a.ell(26.6, 36.6, 8, 6.4, MUG, sep=INK, full=True, bias=0.06)
        toe(a, (23, 41), (21, 43.4), MUG[:3])
        snout(a, [(20, 39), (13, 35), (8.4, 24)])
        skewered(a, 13.6, 35, 32)
        skewered(a, 10.8, 29.8, 26)
        face(a, 25, 37.4, TOT_MAD, TOT)
        measure(a, 27.4, 33.4, 9)
    elif f == 3:
        # 몸을 날려 코로 찌른다
        toe(a, (36, 35), (42, 40), BEAN_FAR, step=-3)
        back(a, 33.4, 31, 10, 6.8, -10)
        toe(a, (38, 33), (44.6, 34.6), MUG[:3], step=-2)
        toe(a, (29, 37), (32, 42), MUG[:3], step=-2)
        a.ell(23.4, 33.4, 8, 6.6, MUG, sep=INK, full=True, bias=0.06)
        toe(a, (21, 38), (20, 43.4), MUG[:3])
        snout(a, [(16.6, 36), (9, 35.4), (1.6, 35)])
        skewered(a, 13, 36, 80)
        skewered(a, 7.4, 35.4, 80)
        face(a, 22, 34, TOT_MAD, TOT)
        measure(a, 26, 29.6, 16)
    else:
        # 코가 두 번 꺾이고 됫박과 쌀알이 날아간다
        back(a, 33, 36, 9.4, 7.4, 20)
        toe(a, (30, 41), (27, 43.4), MUG[:3])
        toe(a, (37, 41), (40, 43.4), MUG[:3], step=-2)
        a.ell(24.6, 32.4, 8, 7, MUG, sep=INK, full=True, bias=0.06)
        toe(a, (21, 38), (16, 40), MUG[:3])
        for q, r in (([(5.6, 32), (3, 27.6)], 1.1), ([(11.4, 29), (5.6, 32)], 1.4), ([(18, 35), (11.4, 29)], 1.8)):
            a.limb(q, [r, r], [DIRT[2], DIRT[3], DIRT[4]], sep=INK, full=True, bias=0.1)
        skewered(a, 6.6, 20, 20)
        face(a, 23, 32.4, TOT_HURT, TOT)
        flung_measure(a, 28, 15, 20)
    a = finish(a, FOOT)
    if f == 3:
        dash(a, [(39, 23, 45, 22), (41, 26, 46, 25.6)])
    elif f == 4:
        crumbs(a, [(16, 21), (7, 39)])
    return a


# ---------------------------------------------------------------- 바퀴
SLICK = {
    "k": INK, "w": WHITE, "l": LACQ[2], "h": FOX[3], "m": RED[0], "t": ROSE[1], "g": BRASS[3], "p": LACQ[4],
}
SLICK_FACE = [
    "......kkkk.",
    "kkkk.k....k",
    "llll..llll.",
    "kkkk.kkkkkk",
    "wkk...wkkw.",
    "...........",
    "k.......k..",
    ".kkwwgwkk..",
    "...kkkk....",
]
SLICK_WINK = [
    "......kkkk.",
    "kkkk.k....k",
    "llll.......",
    "kkkk..kkkk.",
    "wkk..kk..kk",
    "...........",
    "k.......k..",
    ".kkwwgwkk..",
    "...kkkk....",
]
SLICK_SCHEME = [
    "kk......kkk",
    ".kkk..kkkk.",
    "kkkkkkkkkkk",
    ".wkk..wkkw.",
    "...........",
    "k........k.",
    "kkwwwgwwkk.",
    ".kwwwwwwk..",
    "..kkkkkk...",
]
SLICK_CRY = [
    "kk......kk.",
    "..kk..kk...",
    "wwkk..kkww.",
    "wkkw..wkkw.",
    ".ww....ww..",
    "kkkkkkkkk..",
    "kwwwgwwwk..",
    "kmmttmmmk..",
    ".kkkkkkk...",
]
SCARF = [TEAL[0], TEAL[1], TEAL[2]]


def whip(a: Big, pts: Sequence[Pt], far: bool = False) -> None:
    """기름을 발라 빗어 넘긴 긴 더듬이"""
    rr = np.linspace(1.3, 0.6, len(pts)).tolist()
    a.limb(pts, rr, [LACQ[2], LACQ[3]] if far else [LACQ[2], LACQ[4], FOX[3]], sep=INK, full=True)


def roach_head(a: Big, x: float, y: float, rows: Sequence[str]) -> None:
    m = a.ell(x, y, 8, 7.4, AMBER, sep=INK, full=True, bias=0.1)
    # 정수리에 빗어 붙인 딱지
    cap = m & (a.yy < y - 3 + (a.xx - x) * 0.34)
    a._put(cap, np.clip(((y - a.yy) + (x - a.xx) * 0.5 - 1).astype(int) // 2, 0, 4), SHELL)
    a.line([(x - 4, y - 5.6), (x, y - 6.4)], GLOW, cap)
    face(a, x - 1.4, y + 1.6, rows, SLICK)


def limb_arm(a: Big, pts: Sequence[Pt], far: bool = False, thumb: Pt | None = None) -> None:
    c = AMBER_FAR if far else AMBER
    a.limb(pts, [1.7, 1.5, 1.3][: len(pts)], c, sep=INK, full=True)
    x, y = pts[-1]
    if thumb:
        a.limb([(x, y), (x + thumb[0], y + thumb[1])], [1.2, 1.0], c, sep=INK, full=True)
    a.ell(x, y, 2.3, 2.2, c, sep=INK, full=True, bias=0.1)


def torso(a: Big, pts: Sequence[Pt], r: Sequence[float]) -> None:
    """마디 진 배"""
    m = a.limb(pts, r, BELLY, sep=INK, full=True)
    _, t = along(a, pts, r)
    paint(a, m & ((t * 5.2 + 0.2) % 1 < 0.22), FOX[1])


def coat(a: Big, pts: Sequence[Pt], shine: Sequence[Pt] | None = None, veins: Sequence[Sequence[Pt]] = ()) -> np.ndarray:
    m = a.puff(a.shape(pts, n=8), SHELL, 6, sep=INK, full=True, bias=0.02)
    for v in veins:
        a.line(v, LACQ[1], m)
    if shine:
        a.limb(shine, [0.6, 1.1, 0.6], [FOX[3], GLOW], clip=m, bias=0.3)
    return m


def wares(a: Big, x: float, y: float, kind: str) -> None:
    """외투 안쪽에 매달아 파는 물건"""
    lg = {"k": INK, "b": BRASS[2], "y": BRASS[3], "r": RED[2], "w": IV[3], "s": STEEL[3], "S": STEEL[2], "t": TEAL[2], "T": TEAL[1]}
    art = {
        "comb": [".kkkkk.", "kyyyybk", "kybbbbk", "kykbkyk", "kykbkyk", ".k.k.k."],
        "coin": [".kkkk.", "kyyybk", "kykkbk", "kykkbk", "kbbbbk", ".kkkk."],
        "spoon": [".kkk.", "kwssk", "kssSk", ".ksk.", ".ksk.", ".ksk.", ".ksk.", "..k.."],
        "thread": ["kkkkk", "kwwwk", ".ttt.", "kTTTk", ".ttt.", "kwwwk", "kkkkk"],
    }[kind]
    a.grid(x, y, art, lg)


def roach(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        whip(a, [(18, 10 + b), (18, 7 + b), (24, 6 + b), (33, 8 + b), (41, 14 + b * 2)], True)
        toe(a, (20, 37), (18.6, 43.2), AMBER_FAR, 1.4, 4)
        toe(a, (27, 37), (28, 43.2), AMBER, 1.5, 4)
        coat(a, [(20, 20 + b), (15, 23 + b), (12.6, 30 + b), (13, 38), (16, 41), (20, 38), (22, 28)])
        torso(a, [(22, 22 + b), (21.6, 29 + b), (23, 37)], [5, 6.2, 5])
        coat(a, [(25, 19 + b), (31, 20 + b), (36, 26 + b), (39, 34), (38, 41), (34, 42.6), (29, 39), (27, 30), (24, 23 + b)],
             [(32, 24 + b), (34.6, 29 + b), (35.6, 35)], [[(28, 22 + b), (32, 32), (34, 42)]])
        limb_arm(a, [(17, 24 + b), (9.6, 24 + b), (10.4 - b, 15 + b)], True)
        a.limb([(17, 21 + b), (23, 23 + b), (29, 20.6 + b)], [1.9, 2.1, 1.9], SCARF, sep=INK, full=True)
        roach_head(a, 21, 14 + b, SLICK_WINK if b else SLICK_FACE)
        # 손끝에서 뒤로 넘어가는 더듬이
        whip(a, [(16, 9 + b), (11, 10.6 + b), (9.6, 7.4 + b), (15, 4.6 + b * 0.6), (27, 4.4 + b), (38, 7.4 + b), (45, 15 + b)])
        limb_arm(a, [(31, 24 + b), (35, 30 + b), (28.4, 32 + b)])
    elif f == 2:
        # 외투 깃을 여미고 몸을 웅크린다
        whip(a, [(20, 16), (21, 10), (28, 8), (37, 11), (43, 17)], True)
        toe(a, (21, 39), (17, 43.2), AMBER_FAR, 1.4, 4)
        toe(a, (32, 39), (32, 43.2), AMBER, 1.5, 4)
        coat(a, [(20, 26), (31, 25), (38, 30), (42, 37), (41, 42), (35, 42), (28, 40.6), (20, 41.6), (15, 41), (14, 34)],
             [(33, 29), (37, 33), (38.6, 37)], [[(24, 28), (25, 41)], [(31, 28), (35, 42)]])
        a.limb([(15.4, 27.6), (22, 30), (29, 26.6)], [1.9, 2.1, 1.9], SCARF, sep=INK, full=True)
        roach_head(a, 21, 21.6, SLICK_SCHEME)
        whip(a, [(16, 16), (12, 12), (15, 7.6), (25, 6.4), (36, 7), (44, 11)])
        limb_arm(a, [(15.6, 34), (15, 37), (20.4, 34)], True)
        limb_arm(a, [(33, 32), (32, 38), (25, 34.6)])
    elif f == 3:
        # 외투를 활짝 펼치고 배로 날아든다. 안감에 팔 물건이 주렁주렁하다
        whip(a, [(17, 10), (21, 4), (30, 3), (38, 6)], True)
        toe(a, (32, 34), (39, 39), AMBER_FAR, 1.4, -3)
        lining = [RED[0], RED[1], RED[2]]
        for pts, edge in (
            ([(23, 21), (16, 13), (8, 8), (3, 10), (2, 18), (5, 27), (10, 33), (19, 33)], [(16, 12), (8, 7), (2.6, 10), (2, 19), (5, 28), (10, 34)]),
            ([(26, 20), (33, 12), (41, 9), (45.6, 13), (45, 23), (42, 32), (36, 37), (28, 34)], [(33, 11), (41, 8), (45.6, 13), (45, 24), (42, 33), (36, 38)]),
        ):
            m = a.puff(a.shape(pts, n=8), lining, 7, sep=INK, full=True, bias=-0.1)
            a.limb(edge, [1.3] * len(edge), SHELL[2:], sep=None, clip=(a.xx > 0) & (a.xx < 47))
            paint(a, m & (np.floor(a.xx + a.yy) % 6 == 0) & (np.floor(a.yy) % 3 == 0), RED[3])
        wares(a, 5, 12, "coin")
        wares(a, 6, 21, "comb")
        wares(a, 37, 13, "spoon")
        wares(a, 36, 23, "thread")
        torso(a, [(21, 23), (22, 30), (27, 38)], [5.4, 7, 5])
        toe(a, (28, 39), (33, 43.2), AMBER, 1.5, -3)
        a.limb([(16, 21), (21, 23), (27, 20.6)], [1.9, 2.1, 1.9], SCARF, sep=INK, full=True)
        roach_head(a, 20, 15, SLICK_CRY)
        whip(a, [(15, 9.6), (15, 4), (22, 1.8), (32, 1.6)])
        limb_arm(a, [(17, 25), (11, 28), (6, 32)], True)
        limb_arm(a, [(27, 25), (32, 29), (35, 33)])
    else:
        # 뒤집혀 버둥거리면서도 엄지를 든다
        whip(a, [(11, 34), (6, 30), (3, 33), (2, 40)], True)
        coat(a, [(12, 36), (18, 33), (30, 32), (41, 33), (45.6, 38), (41, 42.6), (32, 44), (20, 44), (13, 42)], None, [[(16, 41), (30, 41.6), (43, 38)]])
        for hip, knee, ft in (((34, 33), (38, 26), (34, 21)), ((38, 34), (43, 28), (43.6, 22))):
            a.limb([hip, knee, ft], [1.7, 1.5, 1.3], AMBER, sep=INK, full=True)
            a.limb([ft, (ft[0] - 3, ft[1] - 1.4)], [1.4, 1.2], AMBER, sep=INK, full=True)
        torso(a, [(18, 33), (27, 31.4), (38, 34)], [5, 7, 4.4])
        a.limb([(17, 29), (18.6, 34), (18, 40)], [1.8, 2, 1.8], SCARF, sep=INK, full=True)
        face_ = ["k.k....kkk.", ".k....k...k", "k.k........", "...........", "k........k.", "kkkkkkkkkk.", ".kwwwgwwk..", "..kkkkkk..."]
        a.ell(11.6, 36.4, 7.8, 7.2, AMBER, sep=INK, full=True, bias=0.1)
        paint(a, (np.hypot((a.xx - 11.6) / 7.8, (a.yy - 36.4) / 7.2) <= 1) & (a.yy > 40.4), LACQ[2])
        face(a, 11.6, 35.4, face_, SLICK)
        limb_arm(a, [(22, 28), (21, 20), (18, 14)], False, (-0.6, -5))
        whip(a, [(15, 42), (9, 43.4), (3, 42)])
    a = finish(a, FOOT)
    if f == 4:
        crumbs(a, [(27, 14), (6, 22)], FOX[3], LACQ[4])
    return a


# ---------------------------------------------------------------- 귀뚜라미
CHIRP = [ROCK[1], ROCK[2], ROCK[3], ROCK[4]]
CHIRP_FAR = [ROCK[0], ROCK[1], ROCK[2]]
BROW = [ROCK[2], ROCK[3], ROCK[4], ROCK[5]]
GOWN = [PURPLE[0], PURPLE[1], PURPLE[2], PURPLE[3]]
TUNE = {"k": INK, "w": WHITE, "l": ROCK[1], "p": ROSE[1], "m": RED[0], "t": ROSE[2], "c": PAPER[2], "d": PAPER[1]}
TUNE_FACE = [
    ".kk....kkk.",
    "kwwk..kwwwk",
    "kkkk..kkkww",
    "kwkk..kwkww",
    ".kk....www.",
    "cccccccccp.",
    ".cckkkkccc.",
    "..cccccc...",
]
TUNE_BLISS = [
    "...........",
    ".kk....kkk.",
    "k..k..k...k",
    "...........",
    "...........",
    "cccccccccp.",
    ".ckcckcccc.",
    "..ckkccc...",
]
TUNE_DEEP = [
    "kk......kkk",
    "..kk..kk...",
    "...........",
    "kkkk..kkkkk",
    ".kk....kkk.",
    "cccccccccp.",
    ".cckkkkccc.",
    "..kcccckc..",
]
TUNE_ROAR = [
    "kk.......kk",
    ".kkk...kkk.",
    "wkkw..wkkww",
    "wkkw..wkkww",
    ".cccccccc..",
    "ckkkkkkkcc.",
    "ckwwwwwkcc.",
    ".kmttmkcc..",
    "..kkkkcc...",
]
TUNE_SOOT = [
    "kk....k..k.",
    "..kk...kk..",
    "kk....k..k.",
    "...........",
    ".cccccccc..",
    "ccckkkcccc.",
    ".ckmmmkcc..",
    "..ckkkcc...",
]


def lamp(a: Big, x: float, y: float, rot: float = 0, lean: float = 0, lit: bool = True) -> None:
    """머리에 얹은 등잔. 등잔 밑이 곧 제 자리다"""
    a.pose(rot, (0, 0), (x, y))
    if lit:
        for c, k in ((FIRE[1], 1.0), (FIRE[2], 0.8), (FIRE[3], 0.55), (FIRE[4], 0.3)):
            a.limb([(-2, -2), (-2 + lean * 0.4 * k, -2 - 3.4 * k), (-2 + lean * k, -2 - 6.4 * k)], [2.6 * k, 2.2 * k, 0.4], [c])
    m = a.puff(a.shape([(-7, -2.4), (7, -2.4), (4.6, 1.6), (-4.6, 1.6)], False), [STEEL[1], STEEL[2], STEEL[3], STEEL[4]], 4, sep=INK, full=True, bias=0.05)
    a.line([(-7, -2.4), (7, -2.4)], WHITE, m)
    a.line([(-3, -3), (-1, -3)], INK)
    a.pose()


def note(a: Big, pts: Sequence[Pt], far: bool = False) -> None:
    """음표처럼 휘고 끝에 머리가 달린 더듬이"""
    a.limb(pts, [0.8] * len(pts), [ROCK[2]] if far else [ROCK[3], ROCK[4]], sep=INK, full=True)
    x, y = pts[-1]
    a.ell(x - 1, y + 0.4, 2.3, 1.7, [ROCK[2], ROCK[3]] if far else [ROCK[3], ROCK[4]], rot=-20, sep=INK, full=True)


def haegeum(a: Big, x: float, y: float, ang: float, snap: bool = False) -> None:
    """해금. (x, y)는 울림통 가운데, 줄은 두 가닥이다"""
    a.pose(ang, (0, 0), (x, y))
    for j in (-16, -20):
        a.limb([(1, j), (-4.4, j)], [0.8, 0.9], [BRASS[2], BRASS[3]], sep=INK, full=True)
    a.limb([(0, 0), (0, -12), (0.4, -21), (3.4, -23.6)], [1.4, 1.4, 1.4, 1.3], [LACQ[2], LACQ[3], LACQ[4]], sep=INK, full=True)
    a.ell(0, 0, 4.2, 4, [DIRT[2], DIRT[3], DIRT[4], DIRT[5]], sep=INK, full=True, bias=0.05)
    a.ell(-0.6, 0.2, 2.2, 2.2, [PAPER[2], PAPER[3]], bias=0.2)
    if snap:
        a.limb([(-3, -16), (-7, -13), (-4, -9), (-7, -6)], [0.5] * 4, [IV[3]])
    else:
        a.line([(-2, -16), (-2, -3)], IV[3])
    a.pose()


def bow(a: Big, p: Pt, q: Pt) -> None:
    """말총 활. p가 끝, q가 손잡이"""
    n = math.hypot(q[0] - p[0], q[1] - p[1])
    ux, uy = (q[0] - p[0]) / n, (q[1] - p[1]) / n
    # 활대와 말총은 맞붙인다. 사이가 뜨면 줄 세 가닥으로 보인다
    a.limb([(p[0] - uy * 0.5, p[1] + ux * 0.5), (q[0] - uy * 0.5, q[1] + ux * 0.5)], [1.6, 1.6], [INK])
    a.line([(p[0], p[1]), (q[0], q[1])], LACQ[4])
    a.line([(p[0] - uy, p[1] + ux), (q[0] - uy, q[1] + ux)], WHITE)


def kicker(a: Big, hip: Pt, knee: Pt, foot: Pt, far: bool = False) -> None:
    """굵은 뒷다리. 정강이에 가시가 났다"""
    c = CHIRP_FAR if far else CHIRP
    dx, dy = foot[0] - knee[0], foot[1] - knee[1]
    n = math.hypot(dx, dy)
    for t in (0.4,):
        x, y = knee[0] + dx * t, knee[1] + dy * t
        a.limb([(x, y), (x - dy / n * 2.6 + dx / n, y + dx / n * 2.6 + dy / n)], [0.7, 0.4], c[-2:], sep=INK, full=True)
    a.limb([foot, (foot[0] - 3, foot[1] + 0.2)], [1.2, 1.0], c, sep=INK, full=True)
    a.limb([knee, foot], [1.5, 1.2], c, sep=INK, full=True)
    q = [hip, ((hip[0] * 3 + knee[0]) / 4 + 0.6, (hip[1] * 3 + knee[1]) / 4), knee]
    a.limb(q, [3.4, 3.8, 1.7], c, sep=INK, full=True, bias=0.05)


def chirp_head(a: Big, x: float, y: float, rows: Sequence[str]) -> None:
    a.ell(x, y, 8.4, 7.6, BROW, sep=INK, full=True, bias=0.12)
    face(a, x - 1.2, y + 1.6, rows, TUNE)


def paw(a: Big, pts: Sequence[Pt], far: bool = False) -> None:
    c = CHIRP_FAR if far else CHIRP
    a.limb(pts, [1.6, 1.4, 1.2][: len(pts)], c[1:], sep=INK, full=True)
    (x0, y0), (x1, y1) = pts[0], pts[1]
    a.limb([pts[0], pts[1]], [2.4, 2.8], GOWN[:3] if far else GOWN[1:], sep=INK, full=True)
    # 흰 끝동
    n = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / n, (y1 - y0) / n
    cx, cy = x1 + ux * 1.6, y1 + uy * 1.6
    a.limb([(cx - uy * 2, cy + ux * 2), (cx + uy * 2, cy - ux * 2)], [0.9, 0.9], [IV[2], IV[3]], sep=INK, full=True)
    a.ell(*pts[-1], 1.9, 1.8, c[1:], sep=INK, full=True, bias=0.1)


def gown(a: Big, pts: Sequence[Pt], r: Sequence[float], tail: Sequence[Pt]) -> None:
    """마디 진 꽁무니와 악사의 자줏빛 옷"""
    a.limb(tail, [4.6, 3.6, 1.4], CHIRP, sep=INK, full=True)
    a.limb(pts, r, GOWN, sep=INK, full=True, bias=0.04)
    (x0, y0), (x1, y1) = pts[0], pts[1]
    a.limb([(x0 - 4, y0 - 1), (x0 - 1, y0 + 4), (x1 - 2, y1 + 2)], [1.1, 1.1, 1.1], [IV[2], IV[3]], sep=PURPLE[0])
    a.limb([(x1 - r[1] + 1, y1 + 1), (x1, y1 + 3), (x1 + r[1] - 1, y1 + 0.6)], [1.2] * 3, [RED[2], RED[3]], sep=PURPLE[0], full=True)


def cricket(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        note(a, [(31, 16 + b), (35, 9 + b), (40, 7 + b), (43, 11 + b)], True)
        gown(a, [(27, 28 + b), (28, 34 + b * 0.5), (29, 39)], [4.8, 6, 5.4], [(30, 40), (34, 41.4), (38, 41.6)])
        kicker(a, (35, 39), (40.4, 20 + b), (45, 43.2))
        a.limb([(25, 42.6), (18.6, 43)], [1.8, 1.6], CHIRP, sep=INK, full=True)
        haegeum(a, 11.6, 39.4, 0)
        paw(a, [(23, 29 + b), (17, 28.4 + b), (12.4, 26 + b)], True)
        chirp_head(a, 26, 20.6 + b, TUNE_BLISS if b else TUNE_FACE)
        lamp(a, 27, 12.6 + b, 0, 1.4 if b else -0.6)
        note(a, [(19, 16 + b), (15, 9 + b), (8, 7 + b), (6, 12 + b)])
        bow(a, (3 + b * 4, 32), (22 + b * 4, 33.6))
        paw(a, [(30, 29 + b), (33, 33.4 + b), (24 + b * 3, 34)])
    elif f == 2:
        # 숨을 고르며 활을 끝까지 당긴다
        note(a, [(34, 17), (38, 10), (42, 9), (44, 13)], True)
        gown(a, [(29, 28), (29, 35), (29, 39)], [4.8, 6, 5.4], [(30, 40), (34, 41.4), (38, 41.6)])
        kicker(a, (36, 39.4), (41, 22), (45, 43.2))
        a.limb([(26, 42.6), (19.6, 43)], [1.8, 1.6], CHIRP, sep=INK, full=True)
        haegeum(a, 12, 39.4, 4)
        paw(a, [(25, 30), (19, 29), (14, 26.4)], True)
        chirp_head(a, 28.6, 21.6, TUNE_DEEP)
        lamp(a, 30.4, 13.8, 5, 3)
        note(a, [(22, 16), (18, 10), (12, 9), (9, 13)])
        bow(a, (9, 33.6), (41, 31.6))
        paw(a, [(32, 30), (38, 35.6), (43, 32)])
    elif f == 3:
        # 앞으로 쏠리며 활을 긁어 소리를 쏜다
        note(a, [(31, 14), (36, 8), (41, 7), (43, 11)], True)
        gown(a, [(27, 27), (31, 33), (33, 37.6)], [4.8, 6, 5.2], [(35, 38), (38, 39), (40, 38)])
        kicker(a, (37, 38), (41.6, 20), (45, 43.2))
        a.limb([(30, 41), (25, 43)], [2.2, 1.6], CHIRP, sep=INK, full=True)
        haegeum(a, 20.6, 39.4, -10)
        paw(a, [(24, 29), (20, 30), (17.6, 26.6)], True)
        chirp_head(a, 26, 18.6, TUNE_ROAR)
        lamp(a, 28.6, 10.8, 8, 3)
        note(a, [(20, 13), (17, 7), (11, 5), (9, 9)])
        bow(a, (11, 36), (31, 31.6))
        paw(a, [(31, 27.6), (37, 29), (32, 32)])
    else:
        # 등잔이 엎어져 불이 꺼지고 그을음을 뒤집어쓴다
        note(a, [(31, 18), (36, 13), (40, 17), (44, 14)], True)
        kicker(a, (32, 39.4), (43, 35), (44, 22), True)
        gown(a, [(27, 29), (29, 34), (31, 39)], [4.8, 6, 5.4], [(34, 40), (39, 41.4), (43, 38)])
        a.limb([(28, 41.6), (22, 42.4), (18, 38)], [2.4, 1.8, 1.3], CHIRP, sep=INK, full=True)
        haegeum(a, 13, 39.4, -14, True)
        paw(a, [(23, 30), (16, 29.4), (13, 24)], True)
        chirp_head(a, 27.6, 21, TUNE_SOOT)
        for x, y, r in ((21.6, 17, 1.6), (33, 24, 1.7), (31, 16, 1.5)):
            a.ell(x, y, r, r, [HAIR[0], HAIR[1]])
        lamp(a, 34.4, 12, 26, lit=False)
        note(a, [(21, 15), (16, 12), (12, 15), (8, 12)])
        paw(a, [(32, 30), (38, 28.6), (40, 22)])
    a = finish(a, FOOT)
    if f == 3:
        # 날아가는 소리
        for r, c in ((7, BRASS[3]), (11.6, BRASS[2])):
            q = [polar((17, 27.6), t, r) for t in range(134, 222, 8)]
            a.limb(q, [1.6] * len(q), [INK])
            a.limb(q, [0.6] * len(q), [c])
        a.cv.grid(0, 37, ["...kkk..", "...kykk.", "...kyyyk", "...kykyk", "...kykk.", ".kkkyk..", "kyyyyk..", "kyyyyk..", ".kkkk..."], {"k": INK, "y": BRASS[3]})
    elif f == 4:
        for x, y, r in ((36.6, 5.4, 1.6), (41.4, 3.6, 1.2)):
            a.ell(x, y, r + 1, r + 1, [INK])
            a.ell(x, y, r, r, [ROCK[4], ROCK[5]])
    return a


# ---------------------------------------------------------------- 좀벌레
SCALE = [STEEL[1], STEEL[2], STEEL[3], STEEL[4], WHITE]
SCALE_FAR = [STEEL[0], STEEL[1], STEEL[2]]
ROBE = [IV[0], IV[1], IV[2], IV[3]]
YUGEON = P["night"][:4]  # 갈색이 돌면 가죽 모자로 보인다
BOOK = {"k": INK, "w": WHITE, "g": BRASS[2], "G": BRASS[1], "p": ROSE[2], "m": RED[0], "t": ROSE[1], "s": STEEL[1]}
READ = [
    "..gggg.ggggg.",
    ".gwwwgkgwwwwg",
    ".gwkkg.gwkkwg",
    ".gwkkg.gwkkwg",
    "..gggg.ggggg.",
    "p.........pp.",
    "...kkk.......",
]
READ_BLINK = [
    "..gggg.ggggg.",
    ".gwwwgkgwwwwg",
    ".gkkkg.gkkkkg",
    ".gwwwg.gwwwwg",
    "..gggg.ggggg.",
    "p.........pp.",
    "....kk.......",
]
READ_KEEN = [
    "k.gggg.gggggk",
    ".kkwwgkgwwkkg",
    ".gwkkg.gkkwwg",
    ".gwkkg.gwkkwg",
    "..gggg.ggggg.",
]
READ_BITE = [
    "k.gggg.gggggk",
    ".kkwwgkgwwkkg",
    ".gwkkg.gkkwwg",
    ".gwkkg.gwkkwg",
    ".kggggkggggg.",
    "kwkwwkwk.....",
    "kmmmmmmmk....",
    "kmmtttmmk....",
    "kwkwwkwk.....",
    ".kkkkkk......",
]
READ_HURT = [
    ".k.k....k..k.",
    "..k......kk..",
    ".k.k....k..k.",
    ".............",
    "p..kkkk...pp.",
    "..kmttmk.....",
    "...kkkk......",
]


def scales(a: Big, pts: Sequence[Pt], r: Sequence[float], n: float = 9) -> None:
    """은빛 비늘이 겹친 몸"""
    m = a.limb(pts, r, SCALE, sep=INK, full=True, bias=-0.06)
    _, t = along(a, pts, r)
    k = (t * n) % 1
    a.tone(m & (k < 0.2), SCALE, -2)


def bristle(a: Big, root: Pt, tips: Sequence[Pt]) -> None:
    """꼬리 끝의 긴 털 세 가닥"""
    for t in tips:
        a.limb([root, ((root[0] + t[0]) / 2, (root[1] + t[1]) / 2 + 0.8), t], [1, 0.8, 0.5], [STEEL[2], STEEL[3]], sep=INK, full=True)


def nibble(a: Big, m: np.ndarray, pts: Sequence[tuple[float, float, float]]) -> np.ndarray:
    """갉아 먹은 자리를 뺀 영역"""
    for x, y, r in pts:
        m = m & (np.hypot(a.xx - a.at(x, y)[0], a.yy - a.at(x, y)[1]) > r)
    return m


def yugeon(a: Big, x: float, y: float, rot: float = 0) -> None:
    """갉아 먹힌 검은 유건. (x, y)는 이마 가운데"""
    a.pose(rot, (x, y))
    m = a.shape([(x - 7.4, y + 1), (x - 6.4, y - 4), (x - 2, y - 8.4), (x + 3, y - 7), (x + 7.4, y - 4.6), (x + 9.4, y + 3), (x + 13, y + 9), (x + 8, y + 7), (x + 6, y + 1)], False)
    m = nibble(a, m, [(x + 7, y - 6, 3), (x + 10.6, y - 2, 1.8), (x + 12.4, y + 9.4, 2)])
    a.puff(m, YUGEON, 5, sep=INK, full=True, bias=0.05)
    a.line([(x - 2, y - 8), (x + 1, y - 3), (x + 6, y + 1)], YUGEON[0], m)
    a.line([(x - 7.4, y + 1), (x + 6, y + 1)], YUGEON[3], m)
    a.pose()


def fish_head(a: Big, x: float, y: float, rows: Sequence[str], rot: float = 0, dy: float = 1.4, hat: bool = True) -> None:
    a.ell(x, y, 8, 7.4, SCALE[1:], sep=INK, full=True, bias=0.1)
    face(a, x - 1.2, y + dy, rows, BOOK)
    if hat:
        yugeon(a, x, y - 3.8, rot)


def tome(a: Big, x: float, y: float, rot: float = 0) -> None:
    """안고 다니는 헌 책. 모서리를 갉아 먹었다"""
    a.pose(rot, (0, 0), (x, y))
    m = a.poly_mask([(-5, -6), (4, -6), (4, 6), (-5, 6)])
    m = nibble(a, m, [(-5.4, 6.4, 2.6), (4.4, -6.4, 2)])
    a._sep(m, INK, True)
    a._put(m, np.where(a.xx < a.at(-3.4, 0)[0], 2, 1), [BLUE[1], BLUE[2], BLUE[3]])
    a.line([(3, -6), (3, 6)], IV[3], m)
    a.line([(4, -6), (4, 6)], IV[2], m)
    a.poly([(-2, -4), (0, -4), (0, 2), (-2, 2)], PAPER[3])
    a.line([(-1, -3), (-1, 0)], INK)
    a.pose()


def pages(a: Big, x: float, y: float, rot: float = 0, k: float = 1) -> None:
    """펼친 책. (x, y)는 책등 가운데"""
    a.pose(rot, (0, 0), (x, y))
    for s in (-1, 1):
        m = a.poly_mask([(0, -4 * k), (s * 5 * k, -6 * k), (s * 9 * k, -4.4 * k), (s * 9 * k, 5 * k), (s * 5 * k, 3.6 * k), (0, 5.4 * k)])
        m = nibble(a, m, [(s * 9.4 * k, (4.6 if s < 0 else -4.6) * k, 2.4 * k)])
        a._sep(m, INK, True)
        paint(a, m, PAPER[3] if s < 0 else PAPER[2])
        for j in (-2, 0, 2):
            a.line([(s * 2 * k, j * k), (s * 7 * k, (j - 1) * k)], PAPER[0], m)
    a.line([(0, -4 * k), (0, 5 * k)], INK)
    a.pose()


def hand(a: Big, pts: Sequence[Pt], far: bool = False) -> None:
    """통 좁은 소매와 은빛 손"""
    a.limb(pts, [2.4, 2.6, 2.2][: len(pts)], ROBE[:3] if far else ROBE, sep=INK, full=True)
    x, y = pts[-1]
    a.ell(x, y, 1.8, 1.7, SCALE_FAR if far else SCALE[1:4], sep=INK, full=True)


def robe(a: Big, pts: Sequence[Pt], r: Sequence[float], bites: Sequence[tuple[float, float, float]], end: float = 0.8) -> None:
    """밑단이 여기저기 갉힌 도포"""
    m, t = along(a, pts, r)
    m = nibble(a, m & (t < end), bites)
    a._sep(m, INK, True)
    a.limb(pts, r, ROBE, clip=m, bias=0.05)
    q = spline([(*p, 1) for p in pts], 12)
    a.line([(float(x) + 2, float(y)) for x, y, _ in q[4:]], ROBE[1], m)


def feelers(a: Big, x: float, y: float, sweep: float = 0) -> None:
    """앞뒤로 길게 갈라진 더듬이. (x, y)는 이마 가운데"""
    for s in (1, -1):
        tip = (x + s * 14 + sweep, y + 1 - s * 2)
        a.limb([(x + s * 4, y + 3), (x + s * 9 + sweep * 0.5, y - 3), tip], [0.9, 0.8, 0.5], [STEEL[2], STEEL[3]], sep=INK, full=True)


def silverfish(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        bristle(a, (39, 40), [(46, 31 - b), (46.4, 37), (46, 43)])
        body = [(21, 21 + b), (22, 29 + b), (26, 37), (33, 41), (41, 40)]
        rr = [5, 7, 6.6, 3.6, 1.2]
        for x in (20, 25, 30):
            toe(a, (x + 2, 40), (x, 43.4), SCALE_FAR[1:], 1.1, 2)
        scales(a, body, rr)
        robe(a, body, [r + 0.6 for r in rr], [(20, 37, 2.6), (31, 34, 2.4), (25, 41, 3)], 0.5)
        feelers(a, 21, 8 + b, b)
        fish_head(a, 21, 16 + b, READ_BLINK if b else READ)
        hand(a, [(17, 26 + b), (8.4, 28.6 + b), (8.4, 33 + b)], True)
        tome(a, 15, 31 + b, -8)
        hand(a, [(27, 27 + b), (29, 34 + b), (20.4, 36.4 + b)])
    elif f == 2:
        # 책을 펴 들고 몸을 움츠린다. 안경만 번뜩인다
        bristle(a, (42, 36), [(46, 26), (47, 32), (46.6, 39)])
        body = [(25, 27), (28, 33), (29, 39), (36, 41.6), (43, 37)]
        rr = [5, 7.4, 5.4, 3.4, 1.2]
        for x in (22, 27, 33):
            toe(a, (x + 2, 40), (x, 43.4), SCALE_FAR[1:], 1.1, 2)
        scales(a, body, rr)
        robe(a, body, [r + 0.6 for r in rr], [(36, 38, 2.6), (24, 42, 3)], 0.5)
        feelers(a, 25, 14, 0)
        fish_head(a, 25, 21.6, READ_KEEN, 0, 0)
        hand(a, [(22, 31), (11, 38), (8, 36)], True)
        pages(a, 17, 33, -4, 1.1)
        hand(a, [(31, 31), (32, 38), (26, 38)])
    elif f == 3:
        # 책장을 갉던 이로 덤벼든다
        bristle(a, (43, 34), [(46.6, 24), (47, 30), (46.6, 38)])
        body = [(20, 25), (28, 28), (34, 35), (39, 38), (44, 33)]
        rr = [5.4, 7, 6, 3.6, 1.2]
        for x in (27, 32, 37):
            toe(a, (x + 3, 37), (x, 43.4), SCALE_FAR[1:], 1.1, 2)
        scales(a, body, rr)
        robe(a, body, [r + 0.6 for r in rr], [(30, 37, 2.6), (39, 31, 2.6)], 0.5)
        feelers(a, 18, 9, 4)
        fish_head(a, 18, 17, READ_BITE, -4, 3.4)
        hand(a, [(20, 29), (11, 33), (3.6, 33)], True)
        pages(a, 9, 30, 10, 0.8)
        hand(a, [(26, 30), (20, 38), (14.4, 35)])
    else:
        bristle(a, (40, 41), [(46, 34), (47, 39), (46, 43.4)])
        body = [(28, 21), (24, 29), (27, 36), (34, 40.6), (42, 41)]
        rr = [5, 7, 6.4, 3.6, 1.2]
        for x in (22, 27, 32):
            toe(a, (x + 2, 40), (x, 43.4), SCALE_FAR[1:], 1.1, 2)
        scales(a, body, rr)
        robe(a, body, [r + 0.6 for r in rr], [(20, 36, 2.6), (32, 34, 2.4)], 0.5)
        hand(a, [(21, 26), (14, 26), (10, 21)], True)
        feelers(a, 28, 9, 0)
        fish_head(a, 28, 17, READ_HURT, hat=False)
        yugeon(a, 33, 9.4, 26)
        # 한쪽 귀에 걸려 덜렁거리는 안경
        a.grid(11, 15, ["..ggg.....", ".g...g....", ".g...g.ggg", "..gggkg..g", "......g..g", ".......gg."], BOOK)
        hand(a, [(31, 26), (37, 28), (42, 24)])
        tome(a, 9, 36, 38)
    a = finish(a, FOOT)
    lg = {"k": INK, "w": PAPER[3], "d": PAPER[1]}
    bits = {3: [(1, 12), (3, 22), (0, 36)], 4: [(3, 26), (15, 3), (41, 12)]}.get(f, [])
    for i, (x, y) in enumerate(bits):
        a.cv.grid(x, y, [[".kkk.", "kwwwk", "kwdk.", ".kk.."], ["kkkk.", "kwdwk", ".kwwk", "..kk."], [".kk..", "kwwkk", "kdwwk", ".kkk."]][i], lg)
    return a


# ---------------------------------------------------------------- 새끼바퀴
PUPY = {"k": INK, "w": WHITE, "p": ROSE[1], "m": RED[0], "t": ROSE[2]}
PUPY_FACE = [".www..wwww.", "wwwwwwwwwww", "wkkkwwkkkww", "wkwkwwkwkww", ".kkk..kkkw.", "p...kk...pp"]
PUPY_BLINK = ["...........", "...........", "kkkk..kkkkk", ".kk....kkk.", "...........", "p...kk...pp"]
PUPY_GRIT = ["kk.......kk", "wkkk...kkkw", "wwkkk.kkkww", ".wkw..wkww.", "p.kwkwkwk.p", "...kkkkk..."]
PUPY_YELL = ["kk.......kk", "wkkk...kkkw", "wwkkwwkkkww", "wkkkwwkkkww", ".www..wwww.", ".kkkkkkkk..", ".kwwwwwwk..", "..kmttmk...", "...kkkk...."]


def shard(a: Big, x: float, y: float, rot: float = 0, k: float = 1) -> None:
    """투구처럼 엎어 쓴 깨진 사발. (x, y)는 아래 테두리의 가운데"""
    a.pose(rot, (0, 0), (x, y))
    # 굽은 몸통보다 먼저 깔아 둥근 등 위로 테만 솟게 한다
    a.poly([(-4 * k, -5 * k), (-4 * k, -9 * k), (4 * k, -9 * k), (4 * k, -5 * k)], IV[2], sep=INK, full=True)
    a.line([(-4 * k, -9 * k), (4 * k, -9 * k)], WHITE)
    rim_ = [(10, 1.4), (5.6, 1.4), (3.4, -1.6), (1.4, 1.4), (-10, 1.4)]
    dome = [(10 * math.cos(math.radians(t)), 1.4 - 7.8 * math.sin(math.radians(t)) ** 0.8) for t in range(172, 0, -12)]
    cut = a.poly_mask([(i * k, j * k) for i, j in [*dome, *rim_]])
    a._sep(cut, INK, True)
    m = a.ell(-0.6 * k, 0.6 * k, 11.4 * k, 9.8 * k, CHINA, clip=cut, bias=0.16)
    # 테를 두른 푸른 줄과 꽃무늬, 금
    a.line([(-10 * k, -0.4 * k), (10 * k, -0.4 * k)], BLUE[3], m)
    for i in (-5.4, 0.6, 6.6):
        a.stamp(i * k, -4 * k, [(0, -1), (-1, 0), (1, 0), (0, 1)], BLUE[2])
    a.line([(3.4 * k, -1.6 * k), (4.4 * k, -4 * k), (3 * k, -6 * k), (4 * k, -8 * k)], STEEL[1], m)
    a.pose()


def tyke(a: Big, x: float, y: float) -> None:
    """얼굴과 배가 한 덩어리인 작은 몸"""
    a.ell(x, y, 8.6, 6.6, SHELL, sep=INK, full=True, bias=0.06)
    a.ell(x - 1.4, y + 1.4, 6.8, 5, AMBER, bias=0.14)


def roachling(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        whip(a, [(29, 32 + b), (34, 27.6 + b), (39, 28.6 + b), (41, 33 + b)], True)
        for x in (18, 25, 32):
            toe(a, (x + 1, 41), (x, 43.6), AMBER[:3], 0.9, 2)
        tyke(a, 24.6, 36.6 + b)
        whip(a, [(17, 33 + b), (13, 27.6 + b), (8, 28.6 + b), (6, 33 + b)])
        shard(a, 25, 32.6 + b, 3, 0.9)
        face(a, 23, 37 + b, PUPY_BLINK if b else PUPY_FACE, PUPY)
    elif f == 2:
        # 사발을 눌러쓰고 잔뜩 웅크려 부들거린다
        whip(a, [(31, 36), (36, 31), (42, 33)], True)
        for x in (16, 25, 34):
            toe(a, (x + 1, 42), (x, 43.6), AMBER[:3], 0.9, 2)
        tyke(a, 26, 38)
        whip(a, [(19, 35), (14, 31), (9, 34)])
        shard(a, 27, 34.4, 8, 0.9)
        face(a, 24.4, 38.4, PUPY_GRIT, PUPY)
    elif f == 3:
        # 사발째 들이받으러 뛰어오른다
        whip(a, [(27, 24), (33, 20), (40, 23)], True)
        for p, q in (((25, 36), (32, 41)), ((29, 33), (38, 36))):
            toe(a, p, q, AMBER[:3], 1.0, -2.4)
        tyke(a, 21, 30)
        for p, q in (((14, 33), (7, 34)), ((16, 36), (11, 41))):
            toe(a, p, q, AMBER[:3], 1.0, 2)
        whip(a, [(14, 25), (9, 19), (3, 22)])
        shard(a, 22.6, 24.6, -12, 0.9)
        face(a, 19.4, 31, PUPY_YELL, PUPY)
    else:
        # 엎어져 사발을 팽이 삼아 돈다
        whip(a, [(17, 34.6), (11, 38), (6, 34)])
        whip(a, [(31, 34.6), (37, 38), (42, 34)], True)
        shard(a, 24, 37, 180, 0.9)
        for p, q in (((18, 28.6), (12, 24)), ((22, 26.6), (19, 21)), ((27, 26.6), (30, 21)), ((31, 28.6), (37, 24))):
            toe(a, p, q, AMBER[:3], 1.0, 1.8 if q[0] < 24 else -1.8)
        a.ell(24, 32, 8.6, 6.6, SHELL, sep=INK, full=True, bias=0.06)
        a.ell(23.4, 31.6, 7.4, 5.4, AMBER, bias=0.14)
        face(a, 24, 32, ["...kkkkk...", "...kttmk...", "...kmmmk...", "....kkk....", "kk.......kk", "..kk...kk..", "....k.k....", "..kk...kk..", "kk.......kk"], PUPY)
    a = finish(a, FOOT)
    if f == 3:
        dash(a, [(36, 28, 43, 29), (36, 32, 41, 33)])
    elif f == 4:
        for q in ([(9, 41), (12, 44)], [(39, 41), (36, 44)]):
            a.limb(q, [0.6, 0.6], [IV[3]])
    return a


# ================================================================ 바퀴 대왕
FW, FH, OX = 128, 112, 68
JAR = [ROCK[0], ROCK[1], ROCK[2], ROCK[3], ROCK[4]]
STRAW = [DIRT[1], DIRT[2], DIRT[4], DIRT[5]]
LINING = [LACQ[0], LACQ[0], LACQ[1]]  # 더 어두우면 굴 바탕에서 구멍처럼 뚫려 보인다
PAUNCH = [FOX[1], FOX[2], FOX[3], GLOW]

# 콩알만 한 새끼. 사발 조각을 썼다
BABY = {"k": INK, "w": WHITE, "s": LACQ[3], "S": LACQ[2], "a": FOX[2], "b": IV[3], "B": IV[2], "u": BLUE[3], "m": RED[0], "h": LACQ[4]}
BABY_FLY = [
    "h....kkkkk....h",
    ".h.kkbbbbbkk.h.",
    ".kkbbbubububkk.",
    "..kbububububBk.",
    "..kkkbkkbkkkBk.",
    ".kawwaawwaasSk.",
    ".kakwaakwaasSk.",
    ".kaakkkkaaaSkk.",
    "kkkakmmkaasSkhk",
    "khkkaaaaasSkkhk",
    ".k.khkkkkhkk.k.",
    "....k....k.....",
]
BABY_PEEK = [
    "..kkkkkk..",
    ".kbubbubk.",
    "kbbububbBk",
    "kkkkkkkkkk",
    "kawwaawwsk",
    "kakwaakwsk",
    ".kaaaaask.",
    "..kkkkkk..",
]


def babies(a: Big, pts: Sequence[tuple[int, int, bool]]) -> None:
    """튀어나오는 새끼. 셋째 값은 좌우를 뒤집을지"""
    for x, y, turn in pts:
        a.cv.grid(x, y, [row[::-1] for row in BABY_FLY] if turn else BABY_FLY, BABY)


def blinkers(a: Big, pts: Sequence[tuple[float, float, int]], hole: bool = True) -> None:
    """어둠 속에서 반짝이는 새끼들의 눈. 셋째 값이 0이면 감은 눈"""
    for x, y, on in pts:
        if hole:
            a.ell(x, y, 5, 3.4, [INK])
        if on:
            a.stamp(x, y, [(-3, -1), (-2, -1), (-3, 0), (-2, 0), (1, -1), (2, -1), (1, 0), (2, 0)], BRASS[3])
            a.stamp(x, y, [(-3, 0), (1, 0)], INK)
        else:
            a.stamp(x, y, [(-3, 0), (-2, 0), (1, 0), (2, 0)], BRASS[2])


def rice_heap(a: Big, pts: Sequence[Pt], seed: int) -> None:
    """쏟아진 쌀더미"""
    m = a.shape(pts, n=8) & (a.yy < GROUND)
    a.puff(m, [PAPER[1], PAPER[3], IV[3], WHITE], 7, sep=INK, full=True, bias=0.06)
    rng = np.random.default_rng(seed)
    ys, xs = np.nonzero(m)
    for i in rng.choice(len(ys), min(len(ys), 46), replace=False):
        x, y = int(xs[i]), int(ys[i])
        g = np.zeros_like(m)
        g[y, x : x + 2] = True
        paint(a, g & m, PAPER[2] if i % 3 else WHITE)


def jar(a: Big, wreck: bool = False) -> None:
    """뉘어 놓은 깨진 쌀독. 아가리가 왼쪽을 보고 쌀을 쏟는다"""
    clip = a.yy < GROUND
    m = a.shape([(33, 79), (41, 77), (49, 70), (62, 66), (80, 66), (98, 69), (110, 75), (117, 84), (118, 96), (113, 106), (100, 111), (60, 111), (46, 109), (40, 101), (33, 98)]) & clip
    a.puff(m, JAR, 17, sep=INK, full=True, bias=0.14)
    # 손가락으로 훑은 옹기 무늬와 유약의 윤기
    for x0 in (50, 66, 82):
        a.line([(x0, 92), (x0 + 4, 88), (x0 + 8, 92), (x0 + 12, 96), (x0 + 16, 92)], ROCK[4], m)
    for x0, y0, x1, y1 in ((44, 103, 104, 103), (44, 81, 108, 81)):
        a.line([(x0, y0), (x1, y1)], ROCK[1], m)
    a.limb([(100, 74), (107, 78), (111, 84)], [0.8, 1.7, 0.8], [ROCK[5], IV[3]], clip=m, bias=0.3)
    # 옆구리의 깨진 구멍
    h = a.poly_mask([(88, 88), (94, 84), (97, 87), (103, 84), (108, 90), (106, 96), (109, 100), (102, 103), (98, 100), (91, 103), (89, 97), (85, 94)])
    a._sep(h, ROCK[5], True)
    paint(a, h & m, INK)
    blinkers(a, [(96, 91, 1), (101, 97, 0 if wreck else 1)], False)
    a.line([(88, 88), (83, 85), (80, 87), (76, 83)], INK, m)
    a.line([(103, 84), (105, 79), (102, 75)], INK, m)
    if wreck:
        a.line([(76, 83), (73, 88), (68, 86), (64, 92)], INK, m)
        a.line([(68, 86), (66, 80)], INK, m)
    # 아가리. 목은 그늘지고 테두리는 두툼하다
    a.tone(m & (a.xx < 45), JAR, -1)
    a.ell(26.6, 86, 14.6, 21.4, [ROCK[3], ROCK[4], ROCK[5], PAPER[3]], sep=INK, full=True, clip=clip, bias=0.02)
    t = a.ell(25.4, 86, 10, 16.4, [INK], clip=clip)
    # 안쪽 벽이 오른편에 초승달로 비친다
    a._put(t & (np.hypot((a.xx - 22) / 10, (a.yy - 86) / 16.4) > 1),np.zeros(t.shape, int), [ROCK[1]])
    blinkers(a, [(26, 78, 1), (24, 85, 0 if wreck else 1)], False)
    # 왼편 아래 테두리를 가리지 않아야 문이 아니라 둥근 아가리로 읽힌다
    rice_heap(a, [(2, 110), (8, 107), (15, 105.6), (19, 101), (19.4, 95), (24, 92.6), (30, 93), (34, 97), (35, 103), (40, 107), (46, 110), (24, 111)], 7)


def straw_mat(a: Big, m: np.ndarray, neck: Pt, gap: float = 13, strands: float = 34) -> None:
    """목에서 부챗살로 늘어지는 거적. 짚 가닥과 가로로 엮은 새끼"""
    a.puff(m, STRAW, 9, sep=INK, full=True, bias=0.02)
    dx, dy = a.xx - neck[0], a.yy - neck[1]
    ang, rad = np.arctan2(dy, dx), np.hypot(dx, dy)
    k = np.floor(ang * strands)
    a.tone(m & (k % 3 == 0), STRAW, -1)
    a.tone(m & (k % 7 == 1), STRAW, 1)
    # 새끼는 두 줄씩 지나가며 짚 가닥을 하나 걸러 누른다
    row = rad % gap
    paint(a, m & (row < 1.1), DIRT[0])
    paint(a, m & (row >= 1.1) & (row < 2.1) & (k % 2 == 0), PAPER[3])


def fringe(a: Big, edge: Sequence[Pt], out: Pt, seed: int, ln: float = 6) -> None:
    """거적 끝에서 삐져나온 짚"""
    rng = np.random.default_rng(seed)
    s = spline(edge, 20)
    n = int(sum(math.hypot(*(q - p)) for p, q in zip(s, s[1:])) / 3)
    for i in range(n + 1):
        x, y = s[int(i / n * (len(s) - 1))]
        g = ln * (0.6 + 0.6 * rng.random())
        w = rng.random() * 2 - 1
        a.limb([(x, y), (x + out[0] * g + w, y + out[1] * g + abs(w) * 0.4)], [1.3, 0.6], [STRAW[1 + i % 3]], sep=INK, full=True, clip=a.yy < GROUND)


def bowl_crown(a: Big, x: float, y: float, rot: float = 0, more: bool = False) -> None:
    """이가 빠져 저절로 왕관 꼴이 된 사발. (x, y)는 굽의 가운데"""
    a.pose(rot, (0, 0), (x, y))
    # 안쪽 벽
    a.poly([(-14, -10), (-12, -13), (-7, -12), (-2, -14), (4, -12), (9, -14), (14, -10)], IV[1], sep=INK, full=True)
    top = [(-16, -15), (-12, -11.4), (-9, -13.6), (-6, -13), (-2.4, -8.4), (0.4, -13.6), (4.6, -13), (7.4, -10), (10, -14.6), (13, -11.6), (16, -15)]
    m = a.shape([(-6, -2), (-11.6, -4.4), (-15, -9), *top, (15, -9), (11.6, -4.4), (6, -2)], False)
    a._sep(m, INK, True)
    a.ell(0, -8, 18, 13, CHINA, clip=m, bias=0.16)
    a.puff(a.shape([(-6, -2.4), (6, -2.4), (5, 1), (-5, 1)], False), CHINA[:3], 3, sep=INK, full=True)
    # 푸른 꽃무늬와 굽 둘레의 줄
    a.line([(-9.6, -4), (0, -3), (9.6, -4)], BLUE[3], m)
    for i in (-8, 0, 8):
        a.stamp(i, -6.6 + abs(i) * -0.05, [(0, -1), (-1, 0), (1, 0), (0, 1)], BLUE[2])
        a.stamp(i, -6.6 + abs(i) * -0.05, [(0, 0)], BRASS[3])
    a.line([(-3, -8.6), (-4.4, -6), (-3, -4), (-5, -2)], STEEL[0], m)
    if more:
        a.line([(-11, -10), (-8, -7), (-10, -5)], STEEL[0], m)
        a.line([(12, -10), (10, -7), (11, -5)], STEEL[0], m)
    # 금을 물린 놋쇠 꺾쇠
    a.line([(-6, -4.6), (-1.6, -4.6)], BRASS[1], m)
    a.stamp(-6, -4.6, [(0, 0), (4, 0)], BRASS[3])
    a.pose()


def king_whip(a: Big, pts: Sequence[Pt], far: bool = False) -> None:
    """기름이 자르르한 대왕의 더듬이"""
    rr = np.linspace(2.4, 0.9, len(pts)).tolist()
    m = a.limb(pts, rr, SHELL[:3] if far else SHELL[1:], sep=INK, full=True, bias=0.05)
    _, t = along(a, pts, rr)
    a.tone(m & ((t * 14) % 1 < 0.16), SHELL, -1)


def spines(a: Big, p: Pt, q: Pt, side: float, ts: Sequence[float], ln: float = 6) -> None:
    """정강이와 팔뚝에 돋은 가시털"""
    dx, dy = q[0] - p[0], q[1] - p[1]
    n = math.hypot(dx, dy) or 1
    for t in ts:
        x, y = p[0] + dx * t, p[1] + dy * t
        a.limb([(x, y), (x + side * dy / n * ln + dx / n * 2.4, y - side * dx / n * ln + dy / n * 2.4)], [1.5, 0.5], SHELL[1:4], sep=INK, full=True)


def king_leg(a: Big, hip: Pt, knee: Pt, ankle: Pt, far: bool = False, up: float = 0) -> None:
    """마디마다 밤색 딱지를 두른 짧은 다리와 큰 발"""
    c, f = (SHELL[:3], AMBER_FAR) if far else (SHELL, AMBER)
    clip = a.yy < GROUND
    x, y = ankle
    for t in (24, -4, -30):
        a.limb([(x, y), polar((x, y), 180 + t - up, 9.6)], [3, 1.9], f, sep=INK, full=True, clip=clip)
    a.ell(x + 0.6, y, 4.2, 3.6, f, clip=clip)
    spines(a, knee, ankle, 1, (0.25, 0.55))
    a.limb([knee, ankle], [3.8, 2.8], c, sep=INK, full=True)
    a.limb([hip, knee], [8, 5], c, sep=INK, full=True)


def king_arm(a: Big, pts: Sequence[Pt], fingers: float, far: bool = False, fist: bool = False, side: float = 1) -> None:
    c, f = (SHELL[:3], AMBER_FAR) if far else (SHELL, AMBER)
    p, q, (x, y) = pts
    spines(a, q, (x, y), side, (0.2, 0.55), 5.4)
    for t in (-44, 0, 44):
        a.limb([polar((x, y), fingers + t, 2), polar((x, y), fingers + t, 6.4 if fist else 9)], [2.4, 1.8], f, sep=INK, full=True)
    a.ell(x, y, 4.8, 4.6, f, bias=0.05)
    a.limb([q, ((q[0] + x * 3) / 4, (q[1] + y * 3) / 4)], [4.4, 3.4], c, sep=INK, full=True)
    a.limb([p, q], [5.6, 4.4], c, sep=INK, full=True)


def paddle(a: Big, x: float, y: float, deg: float) -> None:
    """홀처럼 든 나무 주걱. (x, y)는 쥔 곳. 밥풀이 붙어 있다"""
    a.limb([polar((x, y), deg + 180, 11), polar((x, y), deg, 14)], [1.9, 1.8], WOOD, sep=INK, full=True)
    p, q = polar((x, y), deg, 17), polar((x, y), deg, 27)
    m = a.limb([p, q], [4.4, 6.4], WOOD, sep=INK, full=True, bias=0.05)
    a.line([polar(p, deg, 0), polar(q, deg, 3)], WOOD[1], m)
    for d, s in ((24, 3), (29, -2), (20, -2)):
        u, v = polar((x, y), deg, d)
        a.stamp(u + s, v, [(0, 0), (1, 0)], WHITE)


def king_belly(a: Big, x: float, y: float, rx: float, ry: float) -> np.ndarray:
    """산더미 같은 배. 등은 밤색 딱지, 앞은 마디 진 호박빛"""
    m = a.ell(x, y, rx, ry, SHELL, sep=INK, full=True, bias=-0.05)
    a.limb([(x + rx * 0.6, y - ry * 0.6), (x + rx * 0.84, y - ry * 0.2)], [1, 1.4], [FOX[3]], clip=m)
    b = a.ell(x - rx * 0.15, y + ry * 0.08, rx * 0.83, ry * 0.93, PAUNCH, sep=LACQ[0], full=True, clip=m, bias=0.04)
    for k in (-0.42, 0.0, 0.4, 0.74):
        w = math.sqrt(max(0, 1 - k * k)) * rx * 0.86
        a.fold([(x - rx * 0.15 - w, y + ry * (k - 0.12)), (x - rx * 0.2, y + ry * (k + 0.1)), (x - rx * 0.15 + w, y + ry * (k - 0.14))], b, PAUNCH, 1.0)
    a.stamp(x - rx * 0.28, y + ry * 0.24, [(0, 0), (1, 1), (2, 0), (1, 0)], FOX[0])
    return b


def mantle(a: Big, x: float, y: float, w: float = 0) -> None:
    """어깨를 덮은 거적 깃. (x, y)는 목 아래 가운데, w는 어깨가 들썩인 정도"""
    keep = a.ang, a.piv, a.off
    edge = [(x - 27, y + 7 - w), (x - 15, y + 12), (x, y + 13), (x + 16, y + 11), (x + 29, y + 5 - w)]
    fringe(a, edge, (0, 1), 31, 5)
    m = a.shape([(x - 16, y - 8), (x + 16, y - 9), (x + 27, y - 4 - w), (x + 31, y + 5 - w), (x + 17, y + 11), (x, y + 14), (x - 15, y + 12), (x - 29, y + 8 - w), (x - 26, y - 1 - w)])
    straw_mat(a, m, (x, y - 24), 13, 22)
    a.ang, a.piv, a.off = keep


def neck_rope(a: Big, pts: Sequence[Pt], tassel: Pt, sway: float = 0) -> None:
    """거적을 여민 새끼줄과 엽전"""
    m = a.limb(pts, [2.2] * len(pts), [DIRT[3], DIRT[5], PAPER[3]], sep=INK, full=True)
    paint(a, m & (np.floor(a.xx + a.yy) % 5 < 1.5), DIRT[2])
    x, y = tassel
    a.limb([(x, y), (x + sway, y + 8), (x + sway * 1.6, y + 15)], [1.5, 2.2, 3], RED[1:], sep=INK, full=True)
    a.ell(x + sway * 0.3, y + 3, 4.4, 4.4, BRASS[1:], sep=INK, full=True)
    cx, cy = a.ip(x + sway * 0.3, y + 3)
    a.cv.rect(cx - 1, cy - 1, 3, 3, INK)


# 큰 눈. 왼쪽이 먼 눈
KING_EYES = {
    "smug": (["kkkkkkk.", "lllllll.", "kkkkkkkk", "wkkkwww.", ".kkkww.."], [".kkkkkkkk", ".llllllll", "kkkkkkkkk", "wwkkkwwww", ".wkkkwww."]),
    "blink": (["........", "lllllll.", "llllllll", "kkkkkkkk", ".kk.kk.."], [".........", ".llllllll", "lllllllll", "kkkkkkkkk", "..kk..kk."]),
    "keen": (["kk......", "kkkk....", "wwkkkkk.", "wkkkwkkk", "wkkkwww.", ".www...."], [".......kk", ".....kkkk", ".kkkkkkww", "kkkkkkwww", ".wwkkkwww", "..wwwww.."]),
    "tight": (["kk......", ".kkkk...", "...kkkk.", ".kkkk...", "kk......"], [".......kk", "....kkkk.", "..kkkk...", "....kkkk.", ".......kk"]),
}


def king_head(a: Big, x: float, y: float, eyes: str, mouth: str, tilt: float = 0) -> None:
    """볼이 늘어진 큰 얼굴과 카이저 콧수염처럼 말린 입수염"""
    a.pose(tilt, (x, y + 12))
    m = a.shape([(x - 17, y - 2), (x - 14, y - 11), (x - 4, y - 15), (x + 8, y - 14.6), (x + 17, y - 8), (x + 20, y + 3), (x + 17, y + 13), (x + 6, y + 17), (x - 8, y + 17), (x - 18, y + 13), (x - 20, y + 5)])
    a.puff(m, AMBER, 10, sep=INK, full=True, bias=0.06)
    # 빗어 붙인 정수리와 뒤통수의 딱지
    cx, cy = a.at(x, y)
    cap = a.shape([(x - 18, y - 5), (x - 8, y - 9), (x + 3, y - 7), (x + 12, y - 1), (x + 14, y + 8), (x + 16, y + 18), (x + 26, y + 10), (x + 24, y - 14), (x + 4, y - 22), (x - 18, y - 18)]) & m
    a._sep(cap, LACQ[0], True)
    a.puff(cap, SHELL, 7, sep=LACQ[0], bias=0.04)
    a.limb([(x - 9, y - 11), (x - 2, y - 12.4), (x + 5, y - 11)], [0.7, 1.1, 0.7], [FOX[3], GLOW], clip=cap, bias=0.3)
    lg = {"k": INK, "w": WHITE, "l": LACQ[2]}
    for (ex, ey), rows, w in zip(((x - 9.4, y - 2), (x + 4.4, y - 2)), KING_EYES[eyes], (8, 9)):
        bx, by = a.ip(ex, ey)
        a.cv.grid(bx - w // 2, by - len(rows) // 2, rows, lg)
    # 볼의 홍조
    for bx, by in ((x - 16, y + 5), (x + 10.6, y + 5.4)):
        a.stamp(bx, by, [(0, 0), (1, 0), (2, 0), (0, 1), (1, 1), (2, 1)], LACQ[4])
    if mouth == "grin":
        g = a.shape([(x - 15, y + 7), (x - 4, y + 8.6), (x + 8, y + 7), (x + 6, y + 13), (x - 3, y + 15.6), (x - 12, y + 13)]) & m
        a._sep(g, INK, True)
        paint(a, g, RED[0])
        paint(a, g & (a.yy < a.at(x, y + 11)[1]), WHITE)
        paint(a, g & (a.yy < a.at(x, y + 11)[1]) & (np.floor(a.xx - x) % 4 == 0), IV[1])
        a.stamp(x - 7, y + 8.4, [(0, 0), (1, 0), (0, 1), (1, 1), (0, 2), (1, 2)], BRASS[2])
        a.ell(x - 3, y + 15, 5, 2.4, [ROSE[1]], clip=g)
    elif mouth in ("roar", "yelp"):
        w, h, my = (13.6, 9, y + 14) if mouth == "roar" else (8, 6, y + 11)
        g = a.ell(x - 4, my, w, h, [RED[0]], sep=INK, full=True)
        # 윗니는 기울어진 입을 따라 난다
        c_, s_ = math.cos(a.ang), math.sin(a.ang)
        mx, mz = a.at(x - 4, my)
        v = -(a.xx - mx) * s_ + (a.yy - mz) * c_
        u = (a.xx - mx) * c_ + (a.yy - mz) * s_
        top = g & (v < -h * (0.3 if mouth == "roar" else 0.45))
        paint(a, top, WHITE)
        paint(a, top & (np.floor(u) % 4 == 0), IV[1])
        paint(a, top & (np.floor(u) >= -6) & (np.floor(u) <= -5), BRASS[2])
        a.ell(x - 4, my + h * 0.7, w * 0.66, h * 0.5, [ROSE[1], ROSE[2]], clip=g)
    else:
        g = a.shape([(x - 14, y + 9), (x - 3, y + 8), (x + 8, y + 9), (x + 7, y + 13.6), (x - 3, y + 12.6), (x - 13, y + 13.6)]) & m
        a._sep(g, INK, True)
        paint(a, g, WHITE)
        paint(a, g & (np.floor(a.xx - x) % 4 == 0), IV[1])
        paint(a, g & (np.floor(a.yy) == math.floor(a.at(x, y + 11)[1])), INK)
    # 말아 올린 입수염
    lift = 2
    for s_, k in ((-1, 0.86), (1, 1)):
        px = x - 4
        a.limb([(px + s_, y + 5.6 - lift * 0.4), (px + s_ * 8 * k, y + 7.6 - lift), (px + s_ * 15 * k, y + 5.6 - lift), (px + s_ * 16.6 * k, y + 1 - lift)], [2.2, 2.2, 1.6, 0.8], HAIR[:3], sep=INK, full=True)
    a.pose()


def seated_cape(a: Big, neck: Pt, flare: float = 0, b: float = 0) -> None:
    """앉은 등 뒤로 늘어져 독 뒤편을 덮는 거적 망토"""
    nx, ny = neck
    f = flare
    fringe(a, [(82, 82 + b), (92, 87 + b), (106 + f, 83 + b)], (0.1, 1), 11)
    m = a.shape([(nx - 8, ny - 4), (nx - 20, ny), (38 - f, 58 + b), (32 - f * 1.6, 70 + b), (40, 74 + b), (56, 76), (82, 82 + b), (93, 88 + b), (107 + f, 84 + b), (108 + f, 72 + b), (101 + f * 0.3, 56 + b), (nx + 25, ny), (nx + 12, ny - 4)])
    straw_mat(a, m, (nx, ny - 14))


POSE = {
    # 몸 가운데, 머리 가운데, 배의 크기, 눈, 입, 고개
    "idle": ((67, 63), (61, 30), (30, 24), "smug", "grin", 0),
    "breathe": ((67, 64), (61, 31), (30.6, 23.6), "blink", "grin", 0),
    "ready": ((68, 62), (66, 29), (32, 25.6), "keen", "grin", 6),
    "cast": ((67, 64), (60, 34), (28, 23), "tight", "grit", -3),
    "hurt": ((71, 64), (70, 32), (30, 24), "tight", "yelp", 11),
}


def roachking(name: str) -> Big:
    if name == "strike":
        return pounce()
    a = Big(FW, FH)
    b = 1 if name == "breathe" else 0
    (x, y), (hx, hy), (rx, ry), eyes, mouth, tilt = POSE[name]
    jar(a, name == "hurt")
    seated_cape(a, (x, 47 + b), {"cast": 6, "ready": 2, "hurt": 3}.get(name, 0), b * 0.6)
    blinkers(a, [(101, 70, 0 if b else 1), (95, 80, 1)])
    root = (hx + 9, hy - 13)
    king_whip(a, [root, *{
        "idle": [(92, 8), (108, 12), (119, 30)],
        "breathe": [(92, 9), (108, 14), (118, 33)],
        "ready": [(96, 6), (112, 8), (123, 22)],
        "cast": [(86, 10), (96, 20), (108, 9), (120, 18)],
        "hurt": [(98, 14), (107, 25), (121, 18)],
    }[name]], True)
    if name == "hurt":
        king_leg(a, (x - 16, 82), (38, 78), (23, 68), True, up=46)
    else:
        king_leg(a, (x - 17, 82), (43, 88), (44, 103), True)
    # 먼 팔
    if name in ("idle", "breathe"):
        paddle(a, 24, 62 + b, 98)
        king_arm(a, [(x - 23, 54 + b), (35, 67 + b), (25, 61 + b)], 170, True, True)
    elif name == "hurt":
        paddle(a, 22, 34, 112)
        king_arm(a, [(x - 23, 55), (37, 54), (26, 44)], 118, True)
    elif name == "cast":
        king_arm(a, [(x - 24, 56), (32, 65), (36, 50)], 80, True, True)
    king_belly(a, x, y, rx, ry)
    if name == "hurt":
        king_leg(a, (x + 4, 86), (56, 93), (43, 87), up=36)
    else:
        king_leg(a, (x + 8, 85), (66, 92), (67, 104))
    # 가까운 팔과 겨드랑이에서 내다보는 새끼
    if name != "cast":
        a.cv.grid(int(x) + 20, 60 + b, BABY_PEEK, BABY)
    if name in ("idle", "breathe"):
        king_arm(a, [(x + 26, 54 + b), (107, 67 + b), (x + 23, 76 + b)], 190, side=-1)
    elif name == "ready":
        king_arm(a, [(x + 27, 54), (109, 65), (x + 20, 70)], 190, side=-1)
    elif name == "cast":
        king_arm(a, [(x + 26, 56), (105, 67), (100, 51)], 98, False, True)
    else:
        king_arm(a, [(x + 25, 56), (107, 58), (114, 43)], 72)
    mantle(a, x, 50 + b, 3 if name in ("cast", "hurt") else 0)
    neck_rope(a, [(x - 20, 48 + b), (x - 8, 53 + b), (x + 8, 53 + b), (x + 22, 47 + b)], (x + 2, 52 + b), {"hurt": 6, "cast": -4}.get(name, 0))
    if name == "ready":
        # 주걱을 채 삼아 배를 북처럼 두드린다
        paddle(a, 23, 75, 14)
        king_arm(a, [(x - 25, 54), (29, 58), (23, 74)], 200, True, True, side=-1)
    king_head(a, hx, hy, eyes, mouth, tilt)
    if name == "hurt":
        bowl_crown(a, hx + 14, hy - 12, 24, True)
    else:
        bowl_crown(a, hx + (4 if name == "ready" else 3), hy - 12.4, {"ready": 6, "cast": -9}.get(name, 3))
    king_whip(a, [(hx - 11, hy - 11), *{
        "idle": [(38, 5), (22, 6), (8, 24)],
        "breathe": [(38, 6), (22, 8), (9, 27)],
        "ready": [(42, 5), (26, 5), (11, 16)],
        "cast": [(41, 10), (32, 22), (19, 11), (8, 21)],
        "hurt": [(47, 9), (38, 22), (44, 32), (34, 38)],
    }[name]])
    a = finish(a, GROUND)
    if name == "ready":
        burst(a, 57, 71)
        # 배를 타고 번지는 울림
        for r in (10, 15):
            q = [polar((57, 71), t, r) for t in range(-62, 9, 10)]
            a.limb(q, [0.6] * len(q), [FOX[0]])
            q = [polar((57, 71), t, r + 1) for t in range(-62, 9, 10)]
            a.limb(q, [0.6] * len(q), [GLOW])
    elif name == "cast":
        babies(a, [(3, 38, False), (13, 66, False), (110, 34, True), (111, 64, True), (3, 88, False)])
        for q in ([(24, 50), (21, 54), (24, 58), (21, 62)], [(110, 50), (113, 54), (110, 58), (113, 62)]):
            a.limb(q, [1.7] * len(q), [INK])
            a.limb(q, [0.6] * len(q), [WHITE])
    elif name == "hurt":
        crumbs(a, [(6, 88), (14, 82), (3, 76), (20, 90)])
        for u, v, g in ((108, 4, [".kkk..", "kwbbk.", "kbubbk", ".kkbbk", "...kk."]), (56, 3, [".kkk.", "kwubk", "kbbk.", ".kk.."])):
            a.cv.grid(u, v, g, BABY)
    return a


def burst(a: Big, x: int, y: int) -> None:
    """배를 친 자리의 불꽃"""
    a.cv.grid(x - 5, y - 5, [
        ".....k.....",
        ".kk.kyk.kk.",
        ".kykkykkyk.",
        "..kywwwyk..",
        ".kkwwwwwkk.",
        "kyywwwwwyyk",
        ".kkwwwwwkk.",
        "..kywwwyk..",
        ".kykkykkyk.",
        ".kk.kyk.kk.",
        ".....k.....",
    ], {"k": INK, "y": BRASS[3], "w": WHITE})


def pounce() -> Big:
    """망토를 펼쳐 통째로 덮친다. 안감에서 새끼들의 눈이 반짝인다"""
    a = Big(FW, FH)
    jar(a)
    king_whip(a, [(48, 22), (66, 5), (86, 6), (106, 16)], True)
    # 물결처럼 앞으로 말리는 망토
    fringe(a, [(100, 76), (90, 90), (76, 86)], (0.3, 1), 22, 7)
    fringe(a, [(64, 90), (50, 94), (40, 88)], (0.1, 1), 24, 7)
    fringe(a, [(28, 92), (14, 98), (3, 90)], (-0.2, 1), 23, 7)
    m = a.shape([(3, 24), (6, 12), (16, 9), (26, 17), (42, 22), (62, 20), (80, 9), (94, 5), (103, 12), (107, 32), (106, 56), (100, 78), (90, 92), (78, 86), (64, 92), (50, 96), (38, 89), (28, 94), (14, 100), (4, 92), (8, 76), (4, 58), (8, 40)])
    straw_mat(a, m, (54, -20))
    inner = a.shape([(9, 24), (15, 16), (26, 24), (42, 29), (62, 27), (82, 16), (94, 12), (99, 30), (98, 54), (92, 74), (86, 84), (78, 79), (64, 84), (50, 88), (38, 81), (28, 86), (14, 92), (10, 88), (14, 75), (10, 58), (14, 40)])
    a.puff(inner, LINING, 10, sep=INK, full=True, bias=-0.1)
    blinkers(a, [(19, 48, 1), (16, 62, 1), (22, 76, 1), (88, 32, 1), (91, 46, 1), (86, 58, 0), (85, 70, 1), (78, 27, 1)], False)
    king_arm(a, [(30, 54), (20, 42), (12, 24)], 104, True, True)
    king_leg(a, (38, 80), (24, 88), (18, 103), True)
    king_belly(a, 50, 66, 28, 22)
    king_leg(a, (60, 84), (62, 94), (54, 104))
    king_arm(a, [(73, 54), (88, 40), (94, 18)], 84, False, True)
    mantle(a, 50, 53, 5)
    neck_rope(a, [(30, 51), (42, 56), (58, 55), (72, 49)], (52, 55), 6)
    king_head(a, 42, 36, "keen", "roar", -9)
    bowl_crown(a, 43, 23, -12)
    king_whip(a, [(30, 27), (25, 11), (16, 3), (4, 5)])
    a = finish(a, GROUND)
    return a


COLS = ("idle", "breathe", "ready", "strike", "cast", "hurt")


# ---------------------------------------------------------------- 노리개
def charm() -> Cv:
    """바퀴 더듬이. 기름 발라 빗은 한 쌍을 붉은 끈으로 묶었다. 24x24"""
    a = Big(24, 24)
    for s_ in (1, -1):
        x = 11.5
        pts = [(x + s_ * 1.4, 15), (x + s_ * 2.2, 8.6), (x + s_ * 5.6, 3.4), (x + s_ * 9, 5.4), (x + s_ * 8, 9.4), (x + s_ * 6, 8.8)]
        rr = [1.3, 1.2, 1.0, 0.8, 0.6, 0.6]
        m = a.limb(pts, rr, [LACQ[2], LACQ[3], LACQ[4], FOX[3]] if s_ < 0 else [LACQ[1], LACQ[2], LACQ[3], LACQ[4]], sep=INK, full=True, bias=0.1)
        _, t = along(a, pts, rr)
        paint(a, m & ((t * 9 + 0.5) % 1 < 0.2), LACQ[0])
    for q in ([(11, 16.6), (8, 19), (7, 21)], [(12, 16.6), (15, 19), (16, 21)]):
        a.limb(q, [1, 1.1, 1.3], RED[1:], sep=INK, full=True)
    for s_ in (-1, 1):
        a.ell(11.5 + s_ * 3.6, 15, 3, 2.1, RED[1:], rot=s_ * -18, sep=INK, full=True)
    a.ell(11.5, 15.4, 1.9, 1.9, [BRASS[1], BRASS[2], BRASS[3]], sep=INK, full=True)
    return a.outline().cv


# ---------------------------------------------------------------- 저장
MOBS: dict[str, Callable[[int], Big]] = {
    "weevil": weevil, "roach": roach, "cricket": cricket, "silverfish": silverfish, "roachling": roachling,
}


def show(out: Path, rows: Sequence[Sequence[Cv]], kings: Sequence[Cv]) -> None:
    """풀밭과 굴 바탕에 4배로, 맨 아래에는 1배로 모아 본다"""
    mobs, king = sheet(rows, 48, 48), sheet([kings[:3], kings[3:]], FW, FH)
    w, h = max(mobs.width + 32, king.width), mobs.height + king.height
    one = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    one.alpha_composite(mobs, (0, 0))
    one.alpha_composite(charm().im, (mobs.width + 4, 4))
    one.alpha_composite(king, (0, mobs.height))
    for name, bg in (("grass", "#606c3c"), ("cave", "#30281f")):
        preview(one, out / f"granary_{name}.png", 4, bg)
        preview(one, out / f"granary_{name}_1x.png", 1, bg)


def main() -> None:
    kings = [roachking(n) for n in COLS]
    rows = []
    for name, draw in MOBS.items():
        row = [draw(f).cv for f in range(5)]
        check(name, sheet([row], 48, 48), air={3: (0, 6)})
        rows.append(row)
    save(sheet(rows, 48, 48), "mobs_granary.png", {"fw": 48, "fh": 48, "rows": list(MOBS)})
    build("boss_roachking", kings, COLS, FW, FH, OX)
    if "--preview" in sys.argv:
        show(Path(sys.argv[sys.argv.index("--preview") + 1]), rows, [a.cv for a in kings])


if __name__ == "__main__":
    main()
