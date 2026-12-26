"""여우굴의 몹 셋: 여우, 불씨여우, 눈여우.

실행: python3 tools/art/mobs_foxden.py
결과: public/assets/mobs_foxden.png(48x48, 다섯 칸씩 한 줄에 한 종), tools/art/sheets/mobs_foxden.json
칸: 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다.
"""
from __future__ import annotations

import math
from typing import Callable, Sequence

import numpy as np

from boss_kit import Big
from mob_kit import WHITE, Pt, Ramp, along, bind, done, face, paint
from pix import INK, PAL, Cv

P = PAL
FOX, FIRE, FF, RED, HAIR = P["fox"], P["fire"], P["foxfire"], P["red"], P["hair"]
IV, STEEL, BLUE, TEAL, ROSE = P["ivory"], P["steel"], P["blue"], P["teal"], P["rose"]
LEAF, PAPER, DIRT, BRASS, LACQ, WATER = P["leaf"], P["paper"], P["dirt"], P["brass"], P["lacquer"], P["water"]

FW = FH = 48


# ---------------------------------------------------------------- 셋이 함께 쓰는 것
def mug(a: Big, x: float, y: float, rows: Sequence[str], legend: dict[str, str]) -> None:
    """글자 지도 얼굴을 (x, y)가 가운데가 되게 찍고, 뒤의 몸과 섞이지 않게 테를 두른다"""
    cx, cy = a.ip(x, y)
    layer = Cv(a.w, a.h).grid(cx - max(map(len, rows)) // 2, cy - len(rows) // 2, rows, legend)
    a._sep(np.array(layer.im)[:, :, 3] > 0, INK, True)
    a.cv.paste(layer, 0, 0)


def ear(a: Big, l: Pt, tip: Pt, r: Pt, ramp: Ramp, inner: str, dark: str | None = None, far: bool = False) -> None:
    """뾰족한 귀. 앞쪽 변에 빛이 들고 끝이 검다"""
    m = a.poly([l, tip, r], ramp[0 if far else 1], sep=INK, full=True)
    cx, cy = (l[0] + r[0]) / 2, (l[1] + r[1]) / 2
    a.line([l, tip], ramp[1 if far else 2], m)
    a.poly([(l[0] + (cx - l[0]) * 0.75, cy), (tip[0] * 0.62 + cx * 0.38, tip[1] * 0.62 + cy * 0.38), (r[0] + (cx - r[0]) * 0.5, cy)], inner)
    if dark:
        d = np.hypot(a.xx - a.at(*tip)[0], a.yy - a.at(*tip)[1])
        paint(a, m & (d < 3.2), dark)


def blaze(a: Big, strokes: Sequence[tuple[Sequence[Pt], Sequence[float]]], core: Pt, cuts: Sequence[float] = (1.1, 2.4, 3.9, 6.0)) -> np.ndarray:
    """불길 여러 갈래를 합친 뒤 가장자리에서 안으로 갈수록 밝힌다"""
    m = np.zeros((a.h, a.w), bool)
    for pts, rr in strokes:
        m |= along(a, pts, rr)[0]
    q = np.pad(m, 1).astype(int)
    m &= (q[:-2, 1:-1] + q[2:, 1:-1] + q[1:-1, :-2] + q[1:-1, 2:]) > 1
    oy, ox = np.nonzero(~np.pad(m, 1))
    d = np.hypot(a.xx[..., None] + 1 - ox, a.yy[..., None] + 1 - oy).min(-1)
    cx, cy = a.at(*core)
    d = d - np.hypot(a.xx - cx, a.yy - cy) * 0.1 + 0.6
    a._sep(m, INK, True)
    a._put(m, a._tidy(m, sum((d > c).astype(int) for c in cuts)), FIRE)
    return m


def over(a: Big, draw: Callable[[Big], None]) -> None:
    """따로 외곽선을 두른 것을 맨 위에 얹는다"""
    b = Big(a.w, a.h)
    draw(b)
    a.cv.paste(b.outline().cv, 0, 0)


def bits(a: Big, items: Sequence[tuple[int, int, Sequence[str]]], legend: dict[str, str]) -> None:
    """외곽선을 두른 뒤에 얹는 작은 조각들"""
    for x, y, g in items:
        a.cv.grid(x, y, g, legend)


# ---------------------------------------------------------------- 여우
SOCK = [HAIR[0], HAIR[1], HAIR[2]]
COAT = [TEAL[0], TEAL[1], TEAL[2], TEAL[3]]
WTIP = [IV[1], IV[2], IV[3]]

SMUG = [
    "........OOOOooo.......",
    "......OOOOoooooood....",
    ".....OOOoooooookkkkd..",
    "....OOOoooooookooooDd.",
    "....Okkkooooooooooood.",
    "....kooookooookkkkkodD",
    "....kkkkkoooookkkkkkod",
    "....wkkwooooookwkkwood",
    "...Wwkkwooooooowkkwodd",
    "..WWWWWWoooooWWWWWWWdd",
    "kkWWWWWWWoooWWWWWWWWWs",
    "kkkWWWWWWWWWWWkWWrrWs.",
    ".kWWWWWWWWWWWkWWWrrs..",
    "..WWkkkkkkkkkWWWWWs...",
    "....WWWWWWWWWWWss.....",
    "......sssssssss.......",
]
CHANT = SMUG[:2] + [
    ".....OOOoooooooooood..",
    "....OOOooooookkkkoodd.",
    "....OokkkooookoooooodD",
    "....oooooooooooooooodD",
    "....ooooooooooooooooDd",
    "....kooookoookooookood",
    "...Wokkkkoooookkkkoodd",
    "..WWWWWWWooooWWWWWWWdd",
    "kkWWWWWWWoooWWWWWWWWWs",
    "kkkWWWWWWWWWWWWWWrrWs.",
    ".kWWWkkkkWWWWWWWWrrs..",
    "..WWWkmmkWWWWWWWWs....",
    "....WWkkWWWWWWWss.....",
    "......sssssssss.......",
]
CLAW = [
    "........OOOOooo.......",
    "......OOOOoooooood....",
    ".....OOOoooooooooodd..",
    "....kkOoooooooookkkdd.",
    "....okkkoooookkkkoood.",
    "....wokkkooookkkoooodD",
    "....wkkwkooookwkkwoood",
    "....wkkwooooookkkwoodd",
    "..WWWwwWoooooWwwwWWWdd",
    "kkWWWWWWWoooWWWWWWWWWs",
    "kkkWWWWWWWWWWWWWWrrWs.",
    ".kkkkkkkkkkkkWWWWrrs..",
    "..kwkmmmmwkmkWWWWs....",
    "..kmmmttttmkWWWWs.....",
    "...kkkttttkWWWss......",
    ".....skkkksss.........",
]
YELP = [
    "........OOOOooo.......",
    "......OOOOoooooood....",
    ".....OOOoooooooooodd..",
    "....OOOooooooookkood..",
    "....okkooooookkoooood.",
    "....kooooooooookoooodD",
    "....kkoooooooooookkood",
    "....ookkooooooookkood.",
    "...Wkkoooooooooookkodd",
    "..WWWWWWoooooWWWWWWWdd",
    "kkWWWWWkkkkkWWWWWWWWWs",
    "kkkWWWkmmmmmkWWWWrrWs.",
    ".kWWWkmmmmmmmkWWWrrs..",
    "..WWkmmtttttmmkWWs....",
    "...WkmtttttttmkWs.....",
    "....kkkkkkkkkkks......",
]
FOX_C = {
    "O": FOX[3], "o": FOX[2], "d": FOX[1], "D": FOX[0], "W": IV[3], "s": IV[2], "w": WHITE, "k": INK,
    "r": ROSE[2], "m": RED[0], "t": ROSE[1],
}
SPARK = ["..k..", ".kyk.", "kywyk", ".kyk.", "..k.."]
SPARK_S = [".k.", "kyk", ".k."]
SPARK_C = {"k": INK, "y": BRASS[3], "w": WHITE}


# 둔갑 주문을 욀 때의 손. 깍지를 끼고 두 손가락만 세웠다
SEAL = [
    "..cl...",
    "..hdc..",
    "..hdkh.",
    "..hdkd.",
    ".lhhhh.",
    "lhkhkhd",
    "hhkhkdd",
    "hdkdkdd",
    ".ddddd.",
]
SEAL_C = {"c": IV[3], "l": HAIR[3], "h": HAIR[2], "d": HAIR[1], "k": HAIR[0]}


def brush_tail(a: Big, pts: Sequence[Pt], r: float, puffed: bool = False) -> None:
    """끝이 흰 외꼬리. 놀라면 털이 곤두선다"""
    rr = [r * 0.4, r * 0.8, r, r * 0.86, 0.8]
    a.limb(pts, rr, FOX, sep=INK, full=True, tip=(WTIP, 0.7), fur=(0.2, 15) if puffed else (0.08, 7))


LEAFLET = [
    "...........kk",
    "...kkkkk..kdk",
    ".kkllllgkkdk.",
    "kllllgdgggk..",
    "kllggdggggk..",
    "klgddgggdk...",
    "kgdgggddk....",
    "kdkkkkkk.....",
    ".k...........",
]
LEAFLET_C = {"k": INK, "l": LEAF[4], "g": LEAF[3], "d": LEAF[1]}


def dress_leaf(a: Big, x: float, y: float, flip: bool = False) -> None:
    """둔갑할 때 머리에 얹는 나뭇잎"""
    face(a, x, y, [r.ljust(13, ".")[::-1] for r in LEAFLET] if flip else LEAFLET, LEAFLET_C)


def fox_foot(a: Big, hip: Pt, x: float, y: float = 43, far: bool = False) -> None:
    c = SOCK[:2] if far else SOCK
    a.limb([hip, (x + 1, y - 0.6)], [2.2, 1.8], c, sep=INK, full=True)
    a.limb([(x + 1, y), (x - 2.6, y + 0.2)], [1.8, 1.6], c, sep=INK, full=True)


def coat(a: Big, pts: Sequence[Pt], folds: Sequence[Sequence[Pt]]) -> np.ndarray:
    m = a.puff(a.shape(pts, n=8), COAT, 7, sep=INK, full=True, bias=0.02)
    for f in folds:
        a.fold(f, m, COAT, 1.0)
    return m


def coat_sleeve(a: Big, pts: Sequence[Pt], cuff: Sequence[Pt], folds: Sequence[Sequence[Pt]] = (), far: bool = False) -> None:
    """손을 다 덮고도 남아 늘어지는 소매. cuff는 끝동이 놓이는 선"""
    c = COAT[:3] if far else COAT
    m = a.puff(a.shape(pts, n=8), c, 6, sep=INK, full=True, bias=0.06)
    for f in folds:
        a.fold(f, m, c, 0.9)
    a.limb(cuff, [1.4] * len(cuff), IV[1:3] if far else IV[2:], clip=m)


def collar(a: Big, x: float, y: float, sway: float = 0) -> None:
    """비스듬히 여민 흰 동정과, 한쪽 가슴에서 고를 지은 붉은 고름"""
    a.limb([(x - 3, y - 3), (x - 1, y + 1)], [1.0, 0.9], IV[1:3], sep=INK, full=True)
    a.limb([(x + 6, y - 4), (x + 2, y + 1), (x - 3, y + 4)], [1.1, 1.1, 1.0], IV[2:], sep=INK, full=True)
    kx, ky = x - 3, y + 4.6
    a.limb([(kx, ky), (kx + 1.4 + sway * 0.6, ky + 2.4), (kx + 1.6 + sway, ky + 4.6)], [0.7, 0.8, 0.9], RED[1:3], sep=INK, full=True)
    a.limb([(kx, ky), (kx - 1.6 + sway * 0.6, ky + 1.6), (kx - 2 + sway, ky + 3)], [0.7, 0.8, 0.8], RED[2:4], sep=INK, full=True)


def fox_paw(a: Big, x: float, y: float, claws: Sequence[Pt] = ()) -> None:
    for dx, dy in claws:
        a.limb([(x, y), (x + dx, y + dy)], [1.2, 0.5], [IV[3], WHITE], sep=INK, full=True)
    a.ell(x, y, 2.4, 2.3, SOCK, sep=INK, full=True, bias=0.1)


def fox_head(a: Big, x: float, y: float, rows: Sequence[str], droop: float = 0) -> None:
    """droop은 귀가 뒤로 눕는 정도"""
    ear(a, (x - 6, y - 5), (x - 9 - droop, y - 15 + droop * 1.2), (x, y - 7), FOX, ROSE[0], HAIR[0], True)
    ear(a, (x + 1, y - 6.4), (x + 9 + droop, y - 15.4 + droop * 1.2), (x + 9, y - 4), FOX, ROSE[1], HAIR[0])
    mug(a, x, y, rows, FOX_C)


def slash(a: Big, arcs: Sequence[Sequence[Pt]]) -> None:
    """손톱이 지나간 자국"""
    def draw(b: Big) -> None:
        for p in arcs:
            b.limb(p, [0.4, 1.3, 0.4], [IV[3], WHITE])
    over(a, draw)


def fox(f: int) -> Big:
    a = Big(FW, FH)
    if f in (0, 1):
        b = f
        brush_tail(a, [(25, 37), (34, 40), (41, 34), (39 + b * 0.6, 25 + b), (43 + b, 13 + b)], 5)
        fox_foot(a, (23, 36), 24.6, far=True)
        fox_foot(a, (16.6, 36), 14.4)
        # 잘난 척 내민 팔의 소매가 땅 쪽으로 축 늘어진다
        coat_sleeve(a, [(15, 26 + b), (9, 24 + b), (4.6, 25 + b), (2, 29 + b), (1.6, 34 + b), (2.4, 37.6 + b), (6.6, 37.6 + b), (8, 34 + b), (10, 31 + b), (15, 32 + b)], [(1.6, 37.2 + b), (7, 37.2 + b)], [[(8, 27 + b), (5, 31 + b), (4.4, 35 + b)]], True)
        coat(a, [(14, 25 + b), (26, 25 + b), (28, 32 + b), (28.6, 36.6), (22, 37.8), (16, 37.4), (10.4, 36.6), (10.6, 32 + b)], [[(21, 32 + b), (21.6, 38)]])
        collar(a, 18, 28 + b)
        # 허리에 얹은 손
        coat_sleeve(a, [(24, 26 + b), (29, 26.4 + b), (34.6, 30 + b), (34.4, 33.6 + b), (29, 38 + b), (24.4, 37.6 + b), (23, 33.6 + b), (27.6, 31.4 + b), (24.6, 29.6 + b)], [(23.4, 33.4 + b), (24.8, 37.8 + b)], [[(31, 30.6 + b), (27, 35 + b)]])
        fox_head(a, 17, 19 + b, SMUG)
        dress_leaf(a, 16, 10 + b)
    elif f == 2:
        # 두 손을 모으고 꼬리까지 힘을 준다
        brush_tail(a, [(28, 39), (35, 40.4), (40.6, 34), (39, 25), (35, 16)], 5)
        fox_foot(a, (26, 40), 27, far=True)
        fox_foot(a, (17, 40), 13.6)
        coat(a, [(14, 29), (28, 29), (31.4, 35), (32.4, 41), (24, 42), (17, 41.6), (11.4, 41), (12.4, 35)], [[(25, 36), (27, 42)]])
        fox_head(a, 19, 22, CHANT)
        # 맞댄 두 손. 소매는 팔꿈치까지 흘러내렸다
        coat_sleeve(a, [(14, 32), (9, 34), (4, 38), (5, 42), (9, 42.6), (12, 39), (16, 36)], [(4.6, 38), (6.4, 42.4)], (), True)
        coat_sleeve(a, [(27, 31), (32, 33), (31, 38), (26, 42.4), (19, 43), (13.6, 41.6), (12, 37), (20, 35)], [(12.4, 37), (14, 42)], [[(27, 35), (19, 39)]])
        mug(a, 11, 36, SEAL, SEAL_C)
        dress_leaf(a, 18, 13)
    elif f == 3:
        brush_tail(a, [(33, 33), (38, 33), (41, 26), (39, 18), (43, 9)], 4.8)
        fox_foot(a, (34, 36), 40, 42.4, far=True)
        fox_foot(a, (26, 37), 21)
        coat_sleeve(a, [(33, 27), (38, 27), (42, 31), (42.6, 37), (39, 39), (37, 34), (32, 32)], [(38.6, 38.4), (43, 36.6)], (), True)
        coat(a, [(20, 26), (32, 25), (37, 31), (38.6, 37), (32, 39), (26, 39.6), (21, 38.6), (18.4, 32)], [[(26, 32), (27, 39)], [(31, 31), (34, 38)]])
        fox_head(a, 22, 18, CLAW, 2)
        dress_leaf(a, 22, 9)
        coat_sleeve(a, [(29, 27), (32, 31), (30, 36), (25, 41), (18, 43), (15, 38), (13, 34), (20, 31)], [(13.4, 33.6), (15.6, 39.6)], [[(28, 32), (18, 37)]])
        fox_paw(a, 12, 36, [(-4.6, -3.4), (-5.6, 0), (-4, 3.6)])
    else:
        # 놀란 꼬리가 몸집만큼 부푼다
        brush_tail(a, [(30, 38), (35, 37), (37, 28), (36.6, 18), (39, 6)], 8.4, True)
        fox_foot(a, (28, 38), 30, far=True)
        fox_foot(a, (20, 38), 14, 41.4)
        coat_sleeve(a, [(18, 29), (12, 27), (7, 23), (2.6, 25), (4, 30), (9, 33), (17, 34)], [(3, 24.6), (4.4, 30)], (), True)
        coat(a, [(18, 28), (30, 27), (33, 33), (33.6, 40), (27, 41), (20, 40.4), (15.6, 39), (16, 33)], [[(28, 34), (29, 41)]])
        collar(a, 23, 31, -2)
        fox_head(a, 22, 20, YELP, 4)
        coat_sleeve(a, [(29, 28), (35, 29), (40, 25), (45, 28), (43, 33), (37, 36), (29, 34)], [(40.6, 25.4), (44.6, 28)], [[(33, 32), (40, 29)]])
        dress_leaf(a, 8, 8, True)
    done(a)
    if f == 2:
        bits(a, [(1, 20, SPARK), (4, 11, SPARK_S), (30, 5, SPARK), (44, 11, SPARK_S)], SPARK_C)
    elif f == 3:
        slash(a, [[(7, 23), (3, 27), (2, 33)], [(11, 27), (8, 29), (6.6, 33)], [(10, 43), (5.6, 42.6), (2, 39)]])
    return a


# ---------------------------------------------------------------- 불씨여우
CHAR = [HAIR[0], RED[0], RED[1], RED[2]]
CHAR_FAR = [HAIR[0], RED[0], RED[1]]
SOOT = [HAIR[0], HAIR[1], HAIR[2]]
BRITCHES = [DIRT[0], DIRT[2], DIRT[3], DIRT[4]]

GRIN = [
    "........cccrrr........",
    "......cccrrrrrrd......",
    "....rrrrrrrrrrrrrrd...",
    "....BBBBBxBBBBBbbb....",
    "....BxBBBBBBxxBBbb....",
    "....kkbbbbbbbbkkkbd...",
    "....rkkkrrrrkkkrrrdD..",
    "....ykkykrrkyykkyrrdD.",
    "....ykkyrrrryykkyrrdDD",
    "...eeyyerrrrryyyeerdD.",
    "kkeeeeeeerreeeeeeeedD.",
    "kkkeeeeeeeeeeeeeeeEd..",
    ".kkeeeeeeeeeeekeeeE...",
    "..ekwwkwwkwwkwkeeE....",
    "...ekwwkwwkwwkeEE.....",
    "....eekkkkkkkeEE......",
    "......EEEEEEE.........",
]
BLAZING = GRIN[:9] + [
    "kkeeeeeeerreeeeeeeedD.",
    "kkkeeeeeeeeeeeeeeeEd..",
    ".kkwwkwwkwwkwwkeeeE...",
    "..kmmmmmmmmmmmkeeE....",
    "..kmmttttttmmkeeE.....",
    "...kkwkwwkwkkeEE......",
    ".....EkkkkkEE.........",
]
SCORCH = [
    "........cccrrr........",
    "......cccrrrrrrd......",
    "....rrrrrrrrrrrrrrd...",
    "....BBBBBxBBBBBbbb....",
    "....BxBBBBBBxxBBbb....",
    "....bbbbbbbbbbbbbbd...",
    "....rryyrrrrryyyrrdD..",
    "....ywwkyrrrywwwyrrdD.",
    "....ywkwyrrrywkwyrrdDD",
    "...eywwwyrrrywwwyerdD.",
    "kkeeeyyeeerreyyyeeedD.",
    "kkkeekkkkkkkkeeeeeEd..",
    ".kkekmmmmmmmmkeeeeE...",
    "..eekmmmmmmmmkeeeE....",
    "...ekmttttttmkeEE.....",
    "....ekkttttkkeEE......",
    "......EkkkkEE.........",
]
FIREFOX_C = {
    "c": RED[3], "r": RED[2], "d": RED[1], "D": RED[0], "e": FOX[3], "E": FOX[2], "y": FIRE[4], "w": WHITE, "k": INK,
    "b": IV[2], "B": IV[3], "x": HAIR[2], "m": RED[0], "t": RED[3],
}


def char_limb(a: Big, pts: Sequence[Pt], rr: Sequence[float], far: bool = False) -> None:
    """팔다리. 끝으로 갈수록 그을었다"""
    a.limb(pts, rr, CHAR_FAR if far else CHAR, sep=INK, full=True, bias=0.08, tip=(SOOT, 0.6))


def char_foot(a: Big, knee: Pt, x: float, y: float = 43, far: bool = False) -> None:
    c = SOOT[:2] if far else SOOT
    a.limb([knee, (x + 1.4, y - 0.6)], [1.9, 1.6], c, sep=INK, full=True)
    a.limb([(x + 1.4, y), (x - 2.8, y + 0.2)], [1.8, 1.6], c, sep=INK, full=True)


def britches(a: Big, waist: tuple[Pt, Pt], near: Pt, far: Pt) -> None:
    """밑단이 타서 너덜너덜한 잠방이"""
    (x0, y0), (x1, y1) = waist
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    for (x, y), c in ((far, BRITCHES[:3]), (near, BRITCHES)):
        # 불에 탄 밑단
        for dx in (-3, 0, 3):
            a.limb([(x + dx, y), (x + dx * 1.1, y + 3)], [1.6, 0.6], SOOT[:2], sep=INK, full=True)
    a.limb([(cx - 1, cy + 1), far], [4.6, 3.6], BRITCHES[:3], sep=INK, full=True)
    a.limb([(cx + 1, cy + 1), near], [5.2, 3.9], BRITCHES, sep=INK, full=True)
    a.limb([(x0, y0), (x1, y1)], [1.2, 1.2], [PAPER[0], PAPER[2]], sep=INK, full=True)


def firefox_head(a: Big, x: float, y: float, rows: Sequence[str], droop: float = 0, wind: float = 0, k: float = 1) -> None:
    """wind는 머리띠 자락이 날리는 정도, k는 자락의 길이"""
    a.limb([(x + 7, y - 5), (x + 7 + 4 * k, y - 2 - wind * 0.6), (x + 7 + 5.6 * k, y + 3 - wind)], [0.9, 1.0, 1.3], IV[1:3], sep=INK, full=True)
    a.limb([(x + 7, y - 5), (x + 7 + 5 * k, y - 6 - wind), (x + 7 + 9 * k, y - 4.4 - wind * 1.6)], [0.9, 1.0, 1.4], IV[2:], sep=INK, full=True)
    ear(a, (x - 7, y - 4), (x - 8.4 - droop, y - 14 + droop * 1.2), (x, y - 7), [RED[0], RED[1]], FIRE[1], HAIR[0], True)
    ear(a, (x + 0.6, y - 6.4), (x + 6 + droop, y - 15.4 + droop * 1.2), (x + 8, y - 4), CHAR[1:], FIRE[2], HAIR[0])
    mug(a, x, y, rows, FIREFOX_C)


def ember(a: Big, x: float, y: float, r: float, trail: Pt) -> None:
    """불덩이. trail은 꼬리가 끌리는 쪽"""
    tx, ty = trail
    n = math.hypot(tx, ty)
    ux, uy = tx / n, ty / n
    k = [([(x, y), (x + 0.1, y)], [r, r])]
    for s, ln in ((-0.8, 0.72), (0, 1), (0.8, 0.66)):
        px, py = x - uy * r * s, y + ux * r * s
        k.append(([(px, py), (px + tx * ln * 0.5 - uy * s, py + ty * ln * 0.5 + ux * s), (px + tx * ln, py + ty * ln)], [r * 0.6, r * 0.4, 0.6]))
    blaze(a, k, (x, y))


def firefox(f: int) -> Big:
    a = Big(FW, FH)

    def torch(pts: Sequence[Pt], fire: Sequence[tuple[Sequence[Pt], Sequence[float]]], core: Pt) -> None:
        """검은 심지 같은 꼬리와 그 끝의 불"""
        a.limb(pts, [1.8, 3, 3.4, 2.6][: len(pts)], CHAR, sep=INK, full=True, tip=(SOOT, 0.55), fur=(0.1, 6))
        if fire:
            blaze(a, fire, core)

    if f in (0, 1):
        b = f
        torch([(28, 36), (35, 38), (39, 32), (38, 25)], [
            ([(38, 20), (38, 20.1)], [6, 6]),
            ([(38, 18), (40 + b, 12), (37, 7), (39 - b, 2 + b)], [5.4, 4.4, 2.6, 0.6]),
            ([(35, 20), (32, 15 + b), (33, 10 + b)], [3.4, 2, 0.6]),
            ([(41, 20), (44, 16 + b), (44, 10 - b)], [3, 1.8, 0.6]),
        ], (38, 21))
        char_foot(a, (16, 38), 11, far=True)
        char_limb(a, [(16, 31 + b), (10, 34 + b), (5, 32 + b)], [2.4, 2, 2.1], True)
        m = a.limb([(20, 30 + b), (24, 35 + b)], [6, 5.4], CHAR, sep=INK, full=True)
        a.limb([(17, 31 + b), (20, 37 + b)], [3, 3.4], [FOX[1], FOX[2], FOX[3]], clip=m)
        britches(a, ((17.6, 37 + b * 0.6), (28.6, 35.6 + b * 0.6)), (29, 40), (17, 40))
        char_foot(a, (30, 40), 29.6)
        firefox_head(a, 16, 23 + b, GRIN)
        char_limb(a, [(26, 30 + b), (32, 32 + b), (29, 36 + b)], [2.5, 2.1, 2.2])
    elif f == 2:
        # 불을 떼어 낸 꼬리는 연기만 난다
        torch([(28, 37), (36, 40), (41, 35), (40, 27)], [], (0, 0))
        char_foot(a, (15, 39), 9, far=True)
        m = a.limb([(21, 32), (25, 37)], [6, 5.4], CHAR, sep=INK, full=True)
        a.limb([(18, 33), (21, 38)], [3, 3.4], [FOX[1], FOX[2], FOX[3]], clip=m)
        britches(a, ((18, 38.6), (29.6, 37.6)), (31, 41), (17, 41))
        char_foot(a, (32, 41), 32)
        char_limb(a, [(14, 34), (8, 37), (9, 40)], [2.3, 2, 2.1], True)
        firefox_head(a, 16, 25.4, GRIN, 1)
        char_limb(a, [(27, 33), (35, 28), (32, 18)], [2.6, 2.2, 2.4])
        ember(a, 31, 11, 5.4, (3, -9))
    elif f == 3:
        torch([(34, 33), (39, 34), (43, 29), (43, 22)], [
            ([(43, 18), (43, 18.1)], [2.6, 2.6]),
            ([(43, 17), (44, 13), (43, 9)], [2.2, 1.4, 0.6]),
        ], (43, 18))
        char_foot(a, (37, 37), 41, 42.4, far=True)
        char_limb(a, [(33, 28), (38, 26), (41, 30)], [2.4, 2, 2.1], True)
        m = a.limb([(26, 28), (32, 33)], [6, 5.4], CHAR, sep=INK, full=True)
        a.limb([(23, 30), (28, 36)], [3, 3.4], [FOX[1], FOX[2], FOX[3]], clip=m)
        britches(a, ((25, 36), (36, 32.6)), (27, 40), (36, 37))
        char_foot(a, (26, 40), 22)
        firefox_head(a, 25, 20, BLAZING, 2, -1, 0.7)
        char_limb(a, [(29, 30), (23, 34), (16, 34)], [2.6, 2.2, 2.4])
        ember(a, 8, 33, 5.6, (9, -7))
    else:
        # 제 꼬리의 불이 엉덩이에 붙어 펄쩍 뛴다
        char_foot(a, (20, 37), 12, 40, far=True)
        m = a.limb([(21, 28), (26, 33)], [6, 5.4], CHAR, sep=INK, full=True)
        a.limb([(18, 29), (22, 35)], [3, 3.4], [FOX[1], FOX[2], FOX[3]], clip=m)
        britches(a, ((19, 35), (30.6, 33.4)), (29, 38), (20, 37))
        char_foot(a, (30, 38), 27, 43)
        torch([(31, 34), (38, 38), (43, 33), (39, 29)], [
            ([(36, 28), (36, 28.1)], [5, 5]),
            ([(36, 26), (40, 20), (38, 14), (41, 8)], [4.4, 3.4, 2, 0.6]),
            ([(33, 27), (32, 21), (34, 17)], [3, 1.8, 0.6]),
            ([(39, 28), (44, 24), (44, 18)], [3, 1.8, 0.6]),
        ], (36, 29))
        firefox_head(a, 19, 20, SCORCH, 4, -1, 0.7)
        char_limb(a, [(17, 29), (10, 30), (5, 25)], [2.4, 2, 2.2], True)
        char_limb(a, [(27, 29), (31, 33), (34, 36)], [2.5, 2.1, 2.2])
    done(a)
    spark = {"k": FIRE[0], "a": FIRE[2], "b": FIRE[3]}
    puff = {"k": INK, "a": IV[2], "b": IV[1]}
    if f in (0, 1):
        bits(a, [(30, 6 - f * 2, ["a"]), (45, 5 + f, ["b"]), (42, 2, ["a"])], spark)
    elif f == 2:
        bits(a, [(39, 18, [".kkk.", "kaabk", "kabbk", ".kkk."]), (43, 12, [".kk.", "kaak", "kabk", ".kk."]), (40, 7, [".k.", "kak", ".k."])], puff)
    elif f == 3:
        bits(a, [(22, 41, ["a"]), (17, 24, ["b"]), (3, 24, ["a"]), (13, 42, ["b"]), (4, 42, ["a"])], spark)
    else:
        tear = {"k": INK, "c": WATER[4], "w": WHITE}
        bits(a, [(4, 13, ["..k", ".kc", "kck", ".k."]), (31, 2, [".k.", "kck", "kwk", ".k."])], tear)
    return a


# ---------------------------------------------------------------- 눈여우
SNOW = [STEEL[2], STEEL[3], STEEL[4], WHITE]
VEIL = [BLUE[2], BLUE[3], BLUE[4], STEEL[4]]
SKIRT = [LACQ[1], ROSE[0], ROSE[1], ROSE[2]]
OILED = [PAPER[0], PAPER[1], PAPER[2], PAPER[3]]

PRIM_TOP = [
    "......wwwwww.......",
    "....wwwwwwwwwwv....",
    "....wwrwwwwwwwwv...",
    "....wrRwwwwwwwwws..",
]
PRIM_JAW = [
    ".wwwwwwvwwwwwwwwvss",
    "kkwwwwwvwwwwwppwss.",
    "kkwwwwwwwwwwwwwvs..",
]
PRIM = PRIM_TOP + [
    "....wwwwwwwwwkkws..",
    "....kwwwwwwkkwwwks.",
    "....kkkwwwwkkkkkks.",
    "....bkwwwwwwbkkwsss",
    "...wbkwwwwwwbkwwvs.",
    *PRIM_JAW,
    ".wwwkkkwwwwwwvss...",
    "...wwwwwwwwvsss....",
    ".....vssssss.......",
]
KEEN = PRIM_TOP + [
    "....wwwwwwwwwwkkws.",
    "....kkwwwwwkkkwwws.",
    "....kkkkwwkkkkkkks.",
    "....bkwwwwwbkkwwsss",
    "...wwkwwwwwwbkwwvs.",
    *PRIM_JAW,
    ".wwwwkkkkwwwwvss...",
    "...wwwwwwwwvsss....",
    ".....vssssss.......",
]
HISS = KEEN[:-3] + [
    ".kkkkkkkwwwwwvss...",
    "...kmmmkwwwvsss....",
    "....kkkssss........",
]
FLUSTER = PRIM_TOP + [
    "....wwwwwwwwwwwwws.",
    "....kkwwwwwwwkkwws.",
    "....wwkkwwwkkwwwvs.",
    "....kkwwwwwwwkkwsss",
    "...wwwwwwwwwwwwwvs.",
    ".wwppwwwwwwwpppwvss",
    "kkwppwwwwwwwpppwss.",
    "kkwwwkkwkkwwwwwvs..",
    ".wwwkwwkwwkwwvss...",
    "...wwwwwwwwvsss....",
    ".....vssssss.......",
]
SNOW_C = {"w": WHITE, "v": STEEL[4], "s": STEEL[3], "k": INK, "r": RED[3], "R": RED[2], "b": FF[1], "p": ROSE[2], "m": RED[1]}


def snow_tail(a: Big, pts: Sequence[Pt], r: float, far: bool = False) -> None:
    """끝이 푸른 꼬리"""
    a.limb(pts, [r * 0.45, r * 0.9, r, 0.6], SNOW[:3] if far else SNOW, sep=INK, full=True, bias=0.1, tip=(FF[1:3] if far else FF[1:], 0.62))


def parasol(a: Big, x: float, y: float, ang: float, w: float = 15.6, h: float = 9) -> None:
    """펴 든 종이우산을 옆에서 본 모습. (x, y)는 갓 밑 가운데"""
    keep = a.ang, a.piv, a.off
    a.pose(ang, (0, 0), (x, y))
    dome = [(-w, 1.4), (-w * 0.78, -h * 0.5), (-w * 0.36, -h * 0.92), (0, -h), (w * 0.36, -h * 0.92), (w * 0.78, -h * 0.5), (w, 1.4)]
    scallop = [(w * 0.62, -0.6), (w * 0.34, 1.6), (0, 0), (-w * 0.34, 1.6), (-w * 0.62, -0.6)]
    a.limb([(0, -h), (0, -h - 1.4)], [1.2, 0.9], LACQ[1:3], sep=INK, full=True)
    m = a.puff(a.shape([*dome, *scallop], n=6), OILED, 7, sep=INK, full=True, bias=0.1)
    for k in (-0.62, -0.34, 0, 0.34, 0.62):
        a.line([(k * w * 0.2, -h), (k * w * 0.86, -h * 0.55), (k * w, 1)], DIRT[2], m)
    rim = m & ~np.roll(m, -1, 0)
    paint(a, rim, RED[1])
    a.ang, a.piv, a.off = keep


def shaft(a: Big, p: Pt, q: Pt) -> None:
    a.limb([p, q], [0.9, 0.9], [LACQ[1], LACQ[3]], sep=INK, full=True)


def closed(a: Big, grip: Pt, tip: Pt) -> None:
    """접은 우산"""
    (x0, y0), (x1, y1) = grip, tip

    def on(t: float) -> Pt:
        return (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t)

    shaft(a, grip, on(0.34))
    shaft(a, on(0.9), tip)
    m = a.limb([on(0.26), on(0.4), on(0.9)], [1.6, 3, 1.2], OILED, sep=INK, full=True)
    a.line([on(0.28), on(0.88)], DIRT[2], m)
    a.limb([on(0.62), on(0.66)], [2.6, 2.4], RED[1:3], clip=m)


def wheel(a: Big, x: float, y: float, rx: float, ry: float, turn: float) -> None:
    """앞으로 펴서 돌리는 우산. 살이 바람개비처럼 휜다"""
    m = a.ell(x, y, rx, ry, OILED, sep=INK, full=True, bias=0.2)
    d = np.hypot((a.xx - x) / rx, (a.yy - y) / ry)
    for i in range(8):
        # 바깥으로 갈수록 돌림의 반대쪽으로 처진다
        q = [(math.radians(turn + i * 45 + t * 46), t * 0.92) for t in (0.15, 0.4, 0.7, 1)]
        a.line([(x + math.cos(g) * rx * r, y + math.sin(g) * ry * r) for g, r in q], DIRT[2], m)
    paint(a, m & (d > 0.82), RED[1])
    paint(a, m & (d > 0.82) & (a.xx + a.yy * 0.5 < x + y * 0.5 - 2), RED[2])
    a.ell(x, y, 1.8, 2, LACQ[1:4], sep=INK, full=True)


def lady_skirt(a: Big, x0: float, x1: float, y: float, h0: float, h1: float) -> None:
    """(x0, x1, y)는 허리, h0과 h1은 밑단의 양끝"""
    m = a.puff(a.shape([(x0, y), (x1, y), (h1 - 1, 40), (h1, 43.6), ((h0 + h1) / 2, 44.4), (h0, 43.6), (h0 + 1, 40)], n=6) & (a.yy < 45), SKIRT, 7, sep=INK, full=True, bias=0.05)
    for t in (0.3, 0.6):
        a.fold([(x0 + (x1 - x0) * t, y + 2), (h0 + (h1 - h0) * t, 44)], m, SKIRT, 1.0)


def hood(a: Big, x: float, y: float) -> None:
    """장옷을 쓴 머리. 귀가 옷감을 뾰족하게 밀어 올린다"""
    m = a.shape([(x - 6, y - 5), (x - 5, y - 12.6), (x - 0.6, y - 9.4), (x + 4, y - 9.6), (x + 10, y - 13.6), (x + 11.6, y - 5), (x + 12, y + 3), (x + 10, y + 9), (x, y + 10), (x - 5, y + 6)], n=6)
    a.puff(m, VEIL, 7, sep=INK, full=True, bias=0.08)
    a.fold([(x + 9.6, y - 9), (x + 10, y), (x + 7, y + 8)], m, VEIL, 1.0)
    # 얼굴을 두른 흰 깃
    a.limb([(x - 5, y - 6), (x + 2, y - 8), (x + 7.4, y - 3), (x + 7, y + 6)], [1.2] * 4, IV[2:], clip=m)


def veil(a: Big, pts: Sequence[Pt], folds: Sequence[Sequence[Pt]], trim: bool = False) -> None:
    """어깨부터 뒤로 흘러내리는 장옷 자락. trim이면 첫 변에 흰 깃이 보인다"""
    m = a.puff(a.shape(pts, n=6) & (a.yy < 45), VEIL, 7, sep=INK, full=True, bias=0.05)
    for f in folds:
        a.fold(f, m, VEIL, 1.0)
    if trim:
        a.limb(pts[:4], [1.6] * 4, IV[2:], clip=m)


def ties(a: Big, x: float, y: float, sway: float = 0) -> None:
    """장옷의 붉은 고름"""
    a.limb([(x, y), (x + 0.6 + sway * 0.6, y + 3), (x + 0.8 + sway, y + 6.6)], [0.9, 1.0, 1.1], RED[1:3], sep=INK, full=True)
    a.limb([(x - 0.4, y), (x - 1.2 + sway * 0.6, y + 2.4), (x - 1.4 + sway, y + 4.4)], [0.9, 0.9, 1.0], RED[2:])


def snow_paw(a: Big, x: float, y: float) -> None:
    a.ell(x, y, 2.1, 1.9, SNOW[1:], sep=INK, full=True, bias=0.1)


def whitefox(f: int) -> Big:
    a = Big(FW, FH)
    if f in (0, 1):
        b = f
        parasol(a, 29, 11.4 + b, 9)
        snow_tail(a, [(28, 40), (36, 42), (42.6, 38), (44.6, 31 + b)], 3.2, True)
        snow_tail(a, [(28, 39), (36, 38), (41.6, 32), (43, 22 + b)], 3.6)
        snow_tail(a, [(28, 37), (34, 34), (37, 28), (36.6, 18 + b)], 3.6)
        lady_skirt(a, 14, 26, 31 + b, 10, 27)
        # 여민 앞자락
        veil(a, [(11, 31 + b), (17, 31 + b), (16, 37 + b), (13.6, 43), (8.6, 43), (9, 37 + b)], [])
        hood(a, 18, 21.6 + b)
        veil(a, [(14, 30 + b), (20, 30 + b), (28, 25 + b), (32, 33 + b), (34, 43.4), (28, 45), (23, 43), (20, 38 + b), (15, 34 + b)], [[(27, 31 + b), (30, 44)], [(23, 33 + b), (25, 43)]])
        shaft(a, (28.6, 37 + b), (31.4, 13 + b))
        mug(a, 14.6, 22 + b, PRIM, SNOW_C)
        ties(a, 16, 36 + b)
        snow_paw(a, 15.6, 34 + b)
        snow_paw(a, 28.6, 34 + b)
    elif f == 2:
        # 우산을 접어 칼처럼 비껴 쥔다
        snow_tail(a, [(31, 40), (37, 42), (43, 38), (45, 31)], 3.2, True)
        snow_tail(a, [(31, 39), (38, 37), (42, 31), (44, 21)], 3.6)
        snow_tail(a, [(30, 37), (36, 33), (39, 26), (38, 16)], 3.6)
        lady_skirt(a, 17, 29, 32, 11, 31)
        hood(a, 22, 21)
        veil(a, [(15, 28), (22, 29), (32, 25), (36, 33), (38, 43.4), (32, 45), (27, 42), (23, 36), (16, 34)], [[(30, 30), (34, 44)], [(26, 32), (29, 43)]])
        mug(a, 18.6, 21.6, KEEN, SNOW_C)
        closed(a, (33, 30), (3, 40))
        snow_paw(a, 29, 32)
        snow_paw(a, 23, 34)
    elif f == 3:
        snow_tail(a, [(33, 40), (39, 41), (43.6, 37), (44.6, 30)], 3.2, True)
        snow_tail(a, [(33, 38), (39, 35), (43, 28), (44.4, 18)], 3.4)
        snow_tail(a, [(33, 34), (39, 28), (43, 21), (43.8, 11)], 3.4)
        lady_skirt(a, 22, 33, 30, 17, 36)
        hood(a, 28.8, 18)
        veil(a, [(21, 25), (28, 26), (35, 22), (37.4, 30), (39, 42), (34, 44), (30, 41), (27, 33), (22, 31)], [[(33, 27), (36, 43)], [(30, 30), (32, 41)]])
        shaft(a, (28, 32), (11, 30.6))
        wheel(a, 9.4, 30, 7.2, 14, 10)
        mug(a, 26, 18.6, HISS, SNOW_C)
        snow_paw(a, 25, 31.6)
    else:
        # 장옷이 뒤로 벗겨져 날아간다
        veil(a, [(34, 25), (32, 17), (33, 9), (37, 4), (41, 6), (45, 4), (46, 12), (44, 18), (45.6, 25), (41, 28), (37, 27)], [[(37, 23), (40, 14), (40, 7)], [(41, 26), (43, 16)]], True)
        a.limb([(34, 14), (38, 15), (39, 19)], [0.9, 1.0, 1.2], RED[2:], sep=INK, full=True)
        snow_tail(a, [(29, 41), (36, 42.4), (42, 41), (45, 37)], 2.6, True)
        snow_tail(a, [(29, 39), (36, 39), (42, 36), (44.6, 29)], 3)
        snow_tail(a, [(28, 37), (33, 36), (37, 32), (39.4, 26)], 3)
        lady_skirt(a, 17, 28, 32, 11, 31)
        # 흰 저고리
        a.limb([(22, 28), (22.4, 32)], [5, 5.2], IV[1:], sep=INK, full=True, bias=0.05)
        # 날아가는 옷자락을 붙잡으려 뻗은 손
        a.limb([(27, 29), (33, 28), (36, 24)], [2.5, 2.3, 2], IV[1:], sep=INK, full=True)
        snow_paw(a, 36.6, 22)
        ear(a, (13, 15), (12.4, 6), (20, 12), [STEEL[2], STEEL[3], WHITE], ROSE[1], None, True)
        ear(a, (20, 12), (28, 6), (30, 17), [STEEL[2], STEEL[4], WHITE], ROSE[2])
        mug(a, 21, 19.6, FLUSTER, SNOW_C)
        a.limb([(17, 31), (11, 33), (7.6, 30)], [2.4, 2.2, 1.9], IV[1:], sep=INK, full=True)
        snow_paw(a, 6.6, 28.4)
        ties(a, 22, 31, -1)
    done(a)
    if f == 3:
        rain = {"k": INK, "w": WHITE, "c": FF[3], "b": FF[2]}
        long = ["...kk", "..kwk", ".kcck", "kbck.", "kkk.."]
        short = [".kk", "kck", "kk."]
        bits(a, [(0, 9, long), (1, 3, short), (6, 5, long), (12, 0, long), (12, 8, long), (7, 12, short), (17, 5, short), (0, 17, short)], rain)
    return a


# ---------------------------------------------------------------- 저장
MOBS: dict[str, Callable[[int], Big]] = {"fox": fox, "firefox": firefox, "whitefox": whitefox}


if __name__ == "__main__":
    bind("mobs_foxden", MOBS)
