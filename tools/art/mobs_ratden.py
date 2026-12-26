"""쥐굴의 몹 셋: 집쥐, 박쥐, 뱀.

실행: python3 tools/art/mobs_ratden.py
결과: public/assets/mobs_ratden.png(48x48, 다섯 칸씩 한 줄에 한 종), tools/art/sheets/mobs_ratden.json
칸: 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다.
"""
from __future__ import annotations

import math
from typing import Callable, Sequence

import numpy as np

from boss_kit import Big
from mob_kit import WHITE, Pt, Ramp, along, bind, done, face, paint
from pix import INK, PAL

P = PAL
ROCK, HAIR, SKIN, IV, DIRT, PAPER = P["rock"], P["hair"], P["skin"], P["ivory"], P["dirt"], P["paper"]
RED, ROSE, BLUE, BRASS, FOX = P["red"], P["rose"], P["blue"], P["brass"], P["fox"]
LEAF, GRASS, PURPLE = P["leaf"], P["grass"], P["purple"]


def bits(a: Big, pts: Sequence[tuple[int, int, int]], lit: str, dim: str) -> None:
    """튀는 부스러기. (x, y, 크기)"""
    for x, y, s in pts:
        g = [".k.", "kak", ".k."] if s == 0 else [".kk.", "kaak", "kabk", ".kk."]
        a.cv.grid(x, y, g, {"k": INK, "a": lit, "b": dim})


# ---------------------------------------------------------------- 집쥐
FUR = [ROCK[1], ROCK[2], ROCK[3], ROCK[4]]
FUR_FAR = [ROCK[1], ROCK[2]]
MUZZLE = [ROCK[4], ROCK[5], IV[2]]
PINK = [SKIN[0], SKIN[1], SKIN[2]]
VEST = [BLUE[0], BLUE[1], BLUE[2], BLUE[3]]
CRUST = [DIRT[1], FOX[1], DIRT[4], DIRT[5]]

RAT_C = {"k": INK, "w": WHITE, "r": ROSE[2], "m": RED[0], "t": ROSE[1], "f": ROCK[2], "i": IV[2], "p": ROCK[5]}
RAT_SLY = [
    ".ffff...fffff.",
    "ffffff.fffffff",
    "kkkkkk.kkkkkkk",
    "wkkww...wwkkww",
    "wkkww...wwkkw.",
    ".www.....www..",
]
RAT_KEEN = [
    "kk.......kkk",
    ".kkk...kkkk.",
    "wwkkk.kkwwww",
    "wkkw..wwkkww",
    "wkkw..wwkkw.",
    ".ww....www..",
]
RAT_HURT = [
    "kkpp...ppkk",
    "ppkk...kkpp",
    "pppkk.kkppp",
    "ppkk...kkpp",
    "kkpp...ppkk",
]


def skewer(a: Big, butt: Pt, tip: Pt, rag: Pt = (4, 4)) -> None:
    """끝을 뾰족하게 깎은 꼬챙이. 창처럼 헝겊을 묶었다"""
    dx, dy = tip[0] - butt[0], tip[1] - butt[1]
    n = math.hypot(dx, dy)
    ux, uy = dx / n, dy / n
    a.limb([butt, tip], [1.1, 1.1], [DIRT[2], DIRT[4]], sep=INK, full=True)
    a.limb([(tip[0] - ux * 5, tip[1] - uy * 5), tip], [1.3, 0.5], [PAPER[2], PAPER[3]])
    kx, ky = tip[0] - ux * 7.4, tip[1] - uy * 7.4
    a.limb([(kx, ky), (kx + rag[0] * 0.5, ky + rag[1] * 0.35), (kx + rag[0], ky + rag[1])], [1.2, 1.4, 0.7], RED[1:], sep=INK, full=True)
    a.limb([(kx - uy * 1.4, ky + ux * 1.4), (kx + uy * 1.4, ky - ux * 1.4)], [1.1, 1.1], RED[1:3], sep=INK, full=True)


def rat_tail(a: Big, pts: Sequence[Pt]) -> None:
    n = len(pts)
    rr = [1.9 - 1.1 * i / (n - 1) for i in range(n)]
    m = a.limb(pts, rr, PINK, sep=INK, full=True)
    _, t = along(a, pts, rr)
    paint(a, m & ((t * 9) % 1 < 0.22), SKIN[0])


def rat_foot(a: Big, x: float, y: float = 43, far: bool = False) -> None:
    a.limb([(x + 1, y - 0.2), (x - 3.4, y + 0.2)], [1.8, 1.4], PINK[:2] if far else PINK, sep=INK, full=True)


def paw(a: Big, x: float, y: float, far: bool = False) -> None:
    a.ell(x, y, 2, 1.9, PINK[:2] if far else PINK, sep=INK, full=True, bias=0.1)


def rat_arm(a: Big, pts: Sequence[Pt], far: bool = False) -> None:
    a.limb(pts, [2.2, 2, 1.7][: len(pts)], FUR_FAR if far else FUR, sep=INK, full=True)
    paw(a, *pts[-1], far)


def rat_leg(a: Big, hip: Pt, knee: Pt, foot: float, far: bool = False) -> None:
    a.limb([hip, knee, (foot + 1, 42)], [3.4, 2.6, 1.6], FUR_FAR if far else FUR, sep=INK, full=True)
    rat_foot(a, foot, far=far)


def crust(a: Big, x: float, y: float, rot: float = 0) -> None:
    """허리춤에 꽂은 누룽지"""
    a.pose(rot, (0, 0), (x, y))
    m = a.puff(a.shape([(-2.6, -4), (0.4, -5), (3, -3.4), (3.4, 1), (2, 3), (-2, 3), (-3.4, 0)], False), CRUST, 4, sep=INK, full=True, bias=0.1)
    # 밥알과 눌은 자국
    for p in ((-1, -2), (1, 1)):
        a.line([p, (p[0] + 1, p[1])], WHITE, m)
    a.px([(1, -3), (-2, 1), (2, -1)], FOX[1])
    a.pose()


def rat_body(a: Big, neck: Pt, hump: Pt, hip: Pt) -> None:
    """굽은 등과 처진 배, 앞섶이 벌어진 기운 조끼"""
    pts = [neck, hump, hip]
    rr = [5, 7.2, 7]
    a.limb(pts, rr, FUR, sep=INK, full=True)
    m, t = along(a, pts, [r + 0.7 for r in rr])
    m &= t < 0.82
    a._sep(m, INK, True)
    a.limb(pts, [r + 0.7 for r in rr], VEST, clip=m, bias=0.06)
    ax, ay = hip[0] - neck[0], hip[1] - neck[1]
    n = math.hypot(ax, ay)
    side = (a.xx - neck[0]) * (ay / n) - (a.yy - neck[1]) * (ax / n)
    # 벌어진 앞섶으로 배털이 보인다
    paint(a, m & (side < -1.6), ROCK[4])
    paint(a, m & (side < -1.6) & (t > 0.55), ROCK[3])
    paint(a, m & (side >= -1.6) & (side < -0.4), INK)
    paint(a, m & (t > 0.72) & (side >= -0.4), BLUE[0])


def patch(a: Big, x: float, y: float) -> None:
    a.grid(x, y, ["i.i.i", "ooooo", "iooyi", "ooooo", "i.i.i"], {"i": PAPER[3], "o": FOX[1], "y": FOX[2]})


def rat_ear(a: Big, x: float, y: float, r: float, far: bool = False) -> None:
    a.ell(x, y, r, r, FUR_FAR if far else FUR, sep=INK, full=True)
    a.ell(x - 0.5, y + 0.5, r - 1.5, r - 1.4, PINK[:2] if far else PINK, bias=-0.1)


def tooth(a: Big, x: float, y: float, n: int) -> None:
    """유난히 긴 앞니 하나"""
    a.grid(x, y, ["kkkkk"] + ["kwwik"] * n + [".kkk."], RAT_C)


def rat_head(a: Big, x: float, y: float, mood: str = "sly") -> None:
    rat_ear(a, x - 5, y - 7.4, 3.6, True)
    m = a.ell(x, y, 8, 7, FUR, sep=INK, full=True, bias=0.04)
    rat_ear(a, x + 6, y - 6.4, 5)
    if mood == "bite":
        # 쩍 벌린 입
        a.limb([(x, y + 6), (x - 4, y + 12), (x - 9, y + 13)], [3.4, 2.6, 1.7], MUZZLE, sep=INK, full=True)
        a.poly([(x + 3, y + 2), (x - 11, y + 2), (x - 10, y + 11), (x - 4, y + 11), (x + 1, y + 7)], RED[0], sep=INK, full=True)
        a.limb([(x - 1, y + 8), (x - 6, y + 10)], [1.8, 1.3], [ROSE[1], ROSE[2]])
    a.limb([(x, y + 2), (x - 5, y + 2.6), (x - 11, y + 2)], [5, 4, 2.2], MUZZLE, sep=None, bias=-0.06)
    a.ell(x - 13, y + 0.8, 1.9, 1.7, [ROSE[0], ROSE[1], ROSE[2]], sep=INK, full=True)
    if mood == "bite":
        tooth(a, x - 12, y + 4, 5)
        face(a, x - 1, y - 2, RAT_KEEN, RAT_C)
    elif mood == "hurt":
        a.grid(x - 9, y + 4, ["kkkkkkkk", "kmmmmmmk", ".kmttmk.", "..kkkk.."], RAT_C)
        tooth(a, x - 10, y + 4, 3)
        face(a, x - 1, y - 2, RAT_HURT, RAT_C)
    else:
        a.line([(x - 11, y + 5), (x - 4, y + 6), (x + 1, y + 5), (x + 3, y + 3)], INK)
        tooth(a, x - 11, y + 5, 4)
        face(a, x - 1, y - 2, RAT_SLY if mood == "sly" else RAT_KEEN, RAT_C)
    # 볼의 수염 자리
    a.px([(x - 4, y + 3), (x - 2, y + 4), (x - 6, y + 4)], ROCK[2])


def rat(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        rat_tail(a, [(33, 38), (39, 42), (44, 37), (41.4, 31 + b), (44, 26 + b)])
        rat_leg(a, (24, 37), (21, 40), 18, True)
        rat_body(a, (24, 24 + b), (29.6, 28 + b), (28, 36))
        rat_leg(a, (30, 37), (31, 41), 28)
        crust(a, 34.4, 34.4 + b, 16)
        patch(a, 29, 25 + b)
        # 팔과 턱 사이에 끼어 얼룩으로 남는 조끼 끝을 털로 덮는다
        a.px([(i, 25 + b) for i in range(23, 27)], ROCK[4])
        rat_head(a, 22, 17 + b)
        skewer(a, (6.6, 43.4), (3.4, 3), (4, 4))
        rat_arm(a, [(26, 28 + b), (18, 33 + b), (7, 30 + b)])
    elif f == 2:
        # 꼬챙이를 어깨 위로 당겨 던질 자세를 잡는다
        rat_tail(a, [(35, 39), (41, 42), (45, 37), (42, 32)])
        rat_leg(a, (24, 38), (17, 40), 13, True)
        rat_body(a, (26, 29), (32, 31.4), (31, 37))
        rat_leg(a, (33, 39), (36, 41), 34)
        crust(a, 38, 37, 14)
        patch(a, 32, 30)
        rat_head(a, 21, 24, "keen")
        rat_arm(a, [(23, 33), (15, 36), (8, 39)], True)
        skewer(a, (45, 6), (4, 11), (3, 4))
        rat_arm(a, [(33, 29), (40, 21), (34, 8)])
    elif f == 3:
        # 꼬챙이는 뒤로 던져 버리고 앞니로 달려든다
        skewer(a, (45.4, 13), (27, 2.6), (-2, 4))
        rat_tail(a, [(38, 31), (43, 33), (45.4, 28), (43, 23)])
        rat_leg(a, (35, 32), (41, 35), 43, True)
        rat_body(a, (22, 26), (30, 26), (35, 31))
        rat_leg(a, (33, 34), (36, 39), 32)
        crust(a, 40, 27, 40)
        patch(a, 30, 25)
        rat_arm(a, [(20, 31), (13, 35.4), (4.6, 36)], True)
        rat_head(a, 17, 19, "bite")
        rat_arm(a, [(27, 28), (25, 36), (17, 41)])
    else:
        rat_tail(a, [(34, 39), (40, 42), (45, 39), (44.6, 32), (41, 30)])
        rat_leg(a, (25, 38), (19, 39), 15, True)
        rat_body(a, (27, 26), (31, 31), (29, 37))
        rat_leg(a, (31, 38), (34, 41), 32)
        patch(a, 30, 28)
        rat_arm(a, [(24, 29), (15, 32), (9, 28)], True)
        rat_head(a, 24, 19, "hurt")
        rat_arm(a, [(32, 28), (40, 27), (43, 21)])
    done(a)
    if f == 4:
        # 두 동강 난 꼬챙이와 누룽지 부스러기
        for p, q in (((3, 17), (9, 11)), ((36, 3), (43, 6))):
            bit = Big(48, 48)
            bit.limb([p, q], [1.1, 1.1], [DIRT[2], DIRT[4]])
            a.cv.paste(bit.outline().cv, 0, 0)
        bits(a, [(2, 36, 1), (41, 12, 0), (6, 22, 0)], DIRT[5], FOX[1])
    return a


# ---------------------------------------------------------------- 박쥐
DOWN = [HAIR[1], HAIR[2], HAIR[3], ROCK[4]]
CAPE = [PURPLE[1], PURPLE[2], PURPLE[3]]
CAPE_FAR = [PURPLE[0], PURPLE[1], PURPLE[1], PURPLE[2]]

BAT_C = {"k": INK, "y": BRASS[3], "w": WHITE, "l": HAIR[3], "L": ROCK[4], "n": ROSE[1], "N": ROSE[2], "m": RED[0], "t": ROSE[1]}
BAT_DOZE = [
    "lllllL.LllllLL",
    "kkkkkk.kkkkkkk",
    "ykkyy...ykkyyy",
    "ykkyy...ykkyyy",
    ".yyy.....yyyy.",
    "....nNn.......",
    ".k..nkn..k....",
    "..kkkkkkkk....",
    "..kwk..kwk....",
    "...k....k.....",
]
BAT_WAKE = [
    "kk.........kk.",
    ".kkk.....kkk..",
    "kyykk...kkyyyk",
    "kykyk...kykyyk",
    ".kkk.....kkkk.",
    "....nNn.......",
    "....nkn.......",
    ".kkkkkkkkkk...",
    "..kwkmmkwk....",
    "...kkkkkk.....",
]
BAT_BITE = [
    "kk........kk.",
    ".kkk....kkk..",
    "kykkk..kkykyk",
    ".kyk....kyyk.",
    "...nNNn.......",
    ".kkkkkkkkkk...",
    ".kwkmmmmkwk...",
    ".kwkmmmmkwk...",
    ".kkmmttmmkk...",
    "..kmttttmk....",
    "...kkkkkk.....",
]
# 거꾸로 매달린 얼굴
BAT_HURT = [
    "...kkkkkkk...",
    "..kttttttk...",
    "..kmwmmwmk...",
    "...kkkkkkk...",
    ".....nNn.....",
    ".............",
    "yy.........yy",
    ".yyy.....yyy.",
    "...yy...yy...",
    ".yyy.....yyy.",
    "yy.........yy",
]


def bat_ear(a: Big, root: Pt, tip: Pt, w: float, far: bool = False) -> None:
    c = DOWN[:2] if far else DOWN
    mid = ((root[0] + tip[0]) / 2, (root[1] + tip[1]) / 2)
    a.limb([root, mid, tip], [w, w * 0.8, 0.5], c, sep=INK, full=True)
    a.limb([root, mid, (mid[0] * 0.4 + tip[0] * 0.6, mid[1] * 0.4 + tip[1] * 0.6)], [w * 0.5, w * 0.42, 0.4], [ROSE[0]] if far else [ROSE[0], ROSE[1]])


def membrane(a: Big, root: Pt, wrist: Pt, tips: Sequence[Pt], end: Pt, c: Ramp) -> None:
    """손목에서 갈라진 손가락뼈와 그 사이의 막. 밑단이 뼈마다 뾰족하다"""
    seq = [*tips, end]
    edge: list[Pt] = [root, wrist]
    cx, cy = (root[0] + wrist[0]) / 2, (root[1] + wrist[1]) / 2 + 2
    for p, q in zip(seq, seq[1:]):
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        edge += [p, (mx + (cx - mx) * 0.24, my + (cy - my) * 0.24)]
    edge.append(end)
    m = a.puff(a.shape(edge, False), c, 5, sep=INK, full=True, bias=0.05)
    for p, q in zip(seq, seq[1:]):
        # 뼈 아래로 접힌 그늘
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        a.tone(a.shape([wrist, p, mid], False) & m, c, 1)
    for p in tips:
        a.line([wrist, p], c[0], m)
    a.limb([root, wrist], [1.7, 1.3], DOWN[1:], sep=INK, full=True)
    a.limb([wrist, (wrist[0] - 0.4, wrist[1] - 2.4)], [0.9, 0.4], [IV[2], IV[3]], sep=INK, full=True)


def bat_feet(a: Big, x: float, y: float, d: float = 1) -> None:
    for dx in (-2.4, 2.4):
        a.limb([(x + dx, y), (x + dx - 0.4, y + 2.4 * d)], [1.2, 1], [HAIR[2], HAIR[3]], sep=INK, full=True)


def bat_head(a: Big, x: float, y: float, rows: Sequence[str]) -> None:
    bat_ear(a, (x - 4.6, y - 3), (x - 9, y - 12), 3.6, True)
    bat_ear(a, (x + 5, y - 3.4), (x + 9.4, y - 13), 4)
    a.ell(x, y, 8.4, 6.8, DOWN, sep=INK, full=True, bias=0.1)
    a.ell(x - 1.6, y + 3, 5, 3.4, [HAIR[3], ROCK[4], ROCK[5]], bias=0.1)
    face(a, x - 0.4, y + 1.4, rows, BAT_C)


def bow(a: Big, x: float, y: float) -> None:
    """목에 맨 붉은 고름"""
    a.limb([(x, y), (x - 1, y + 3), (x - 0.4, y + 6)], [0.9, 1, 1], [RED[1], RED[2]], sep=INK, full=True)
    a.limb([(x + 1, y), (x + 2.6, y + 2.4), (x + 3, y + 4.4)], [0.9, 1, 1], [RED[1], RED[2]], sep=INK, full=True)
    a.ell(x + 0.4, y, 1.8, 1.5, [RED[2], RED[3]], sep=INK, full=True)


def swirl(a: Big, arcs: Sequence[tuple[float, float, float, float, float, float]]) -> None:
    """맴도는 자국. (가운데 x, y, 반지름 x, y, 처음 각도, 끝 각도)"""
    for cx, cy, rx, ry, t0, t1 in arcs:
        lay = Big(48, 48)
        lay.line([(cx + rx * math.cos(math.radians(t)), cy - ry * math.sin(math.radians(t))) for t in np.linspace(t0, t1, 9)], IV[3])
        a.cv.paste(lay.outline().cv, 0, 0)


def bat(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        w = b * 0.8
        bat_feet(a, 24.6, 33)
        # 먼 날개가 안쪽, 가까운 날개가 그 위로 여며진다
        a.puff(a.shape([(15, 16 + b), (9.6 - w, 21 + b), (8 - w, 28 + b), (6.6, 34.4), (11, 32), (15, 33), (24, 31), (26, 18 + b)], False), CAPE_FAR, 5, sep=INK, full=True)
        m = a.puff(a.shape([(14, 21 + b), (22, 17 + b), (32, 17 + b), (36 + w, 22 + b), (38.4 + w, 29 + b), (39, 35.6), (33, 32), (28, 35.6), (22, 32), (15.6, 35.6), (12.6 - w * 0.5, 30 + b)], False), CAPE, 6, sep=INK, full=True, bias=-0.12)
        for q in ((38, 34), (28, 35), (16, 34)):
            a.line([(31, 18 + b), ((31 + q[0]) / 2 + 1, 26 + b), q], PURPLE[1], m)
        # 세운 깃
        a.limb([(33, 21 + b), (35, 16 + b), (34.6, 12 + b)], [2.4, 2, 0.6], CAPE, sep=INK, full=True)
        a.limb([(13, 21 + b), (10.8, 17 + b), (10.8, 13 + b)], [2.2, 1.8, 0.6], CAPE_FAR, sep=INK, full=True)
        bat_head(a, 22.6, 15.4 + b, BAT_DOZE)
        bow(a, 21, 24 + b)
    elif f == 2:
        membrane(a, (27, 21), (35, 10), [(45, 12), (45.4, 23), (39, 32)], (27, 31), CAPE_FAR)
        membrane(a, (19, 21), (11, 10), [(2, 12), (1.6, 23), (8, 32)], (20, 31), CAPE)
        bat_feet(a, 23, 33)
        a.limb([(23, 23), (23, 30)], [5.6, 4.6], DOWN, sep=INK, full=True)
        bat_head(a, 22.6, 15.4, BAT_WAKE)
        bow(a, 22, 24)
    elif f == 3:
        membrane(a, (22, 20), (25, 6), [(37, 1.8), (43, 8)], (34, 22), CAPE_FAR)
        for y in (29.6, 32):
            a.limb([(34, y), (39, y + 1.4)], [1.2, 1], [HAIR[2], HAIR[3]], sep=INK, full=True)
        a.limb([(20, 25), (27, 28.6), (33, 30)], [5.4, 5, 3.6], DOWN, sep=INK, full=True)
        membrane(a, (24, 24), (32, 13), [(45, 11), (46, 20), (42, 29)], (30, 29), CAPE)
        bat_head(a, 13.6, 23, BAT_BITE)
        bow(a, 22, 28)
    else:
        # 뒤집혀 망토가 귀 쪽으로 쏟아진다
        membrane(a, (28, 13), (37, 9), [(45, 14), (45, 24), (40, 33)], (30, 22), CAPE_FAR)
        for dx in (-2.6, 2.6):
            a.limb([(24 + dx * 0.7, 9), (24 + dx * 1.6, 5.6)], [1.2, 1], [HAIR[2], HAIR[3]], sep=INK, full=True)
        a.limb([(24, 11.4), (23.4, 16)], [4.4, 5.6], DOWN, sep=INK, full=True)
        membrane(a, (19, 13), (10, 8), [(2.4, 15), (3, 25), (8, 34)], (18, 22), CAPE)
        bat_ear(a, (18.6, 26), (14, 34.4), 3.6, True)
        bat_ear(a, (28, 26), (33, 34.8), 4)
        a.ell(23, 22.4, 8.4, 6.8, DOWN, sep=INK, full=True, bias=0.36)
        a.ell(21.6, 19.4, 5, 3.2, [HAIR[3], ROCK[4], ROCK[5]], bias=0.1)
        face(a, 23, 22, BAT_HURT, BAT_C)
        bow(a, 29, 14)
    done(a)
    if f == 4:
        swirl(a, [(24, 7, 13, 5, 160, 105), (24, 7, 13, 5, 70, 15)])
    return a


# ---------------------------------------------------------------- 뱀
SCALE = [LEAF[1], LEAF[2], LEAF[3], LEAF[4]]
SCALE_FAR = [LEAF[0], LEAF[1], LEAF[2]]
STRIPE = [LEAF[0], LEAF[0], LEAF[1], LEAF[2]]
BELLY = [PAPER[0], PAPER[2], PAPER[3]]
SLOUGH = [IV[1], IV[2], IV[3]]
STRAW = [GRASS[2], GRASS[4], GRASS[5], PAPER[2]]
GOURD = [DIRT[1], FOX[1], FOX[2], FOX[3]]

SNK_C = {"k": INK, "y": BRASS[3], "Y": BRASS[2], "w": WHITE, "r": ROSE[2], "m": RED[0], "t": ROSE[1], "g": LEAF[1], "G": LEAF[4]}
SNK_SLY = [
    "kkkkkk.kkkkkkk",
    "ykkyy...ykkyyy",
    "ykkyy...ykkyyy",
    ".yyy.....yyyy.",
]
SNK_KEEN = [
    "kkk.......kkk",
    ".kkkkk.kkkkkk",
    ".yykyk.kyykyy",
    ".kkkkk.kkkkkk",
]
SNK_BITE = [
    "kk.........kk",
    ".kkk.....kkk.",
    "yykkk..kkkyyy",
    "ykkyk..kykkyy",
    ".kkk....kkkk.",
]
SNK_HURT = [
    "kkGG.....GGkk",
    "GGkk.....kkGG",
    "GGGkk...kkGGG",
    "GGkk.....kkGG",
    "kkGG.....GGkk",
]


def coil(a: Big, cx: float, cy: float, rx: float, ry: float, r: float, n: float, front: bool) -> None:
    rng = np.linspace(0, math.pi, 7) if front else np.linspace(math.pi, 2 * math.pi, 7)
    pts = [(cx + rx * math.cos(t), cy + ry * math.sin(t)) for t in rng]
    a.limb(pts, [r] * 7, SCALE if front else SCALE_FAR, sep=INK, full=True, bands=(STRIPE, n, 0.4))


def coils(a: Big, dx: float = 0, dy: float = 0) -> None:
    """똬리 두 겹"""
    coil(a, 22 + dx, 38.4, 13, 2.2, 4.2, 5, False)
    coil(a, 22 + dx, 38.4, 13, 2.2, 4.2, 6, True)
    coil(a, 24 + dx, 32 + dy, 8.4, 1.8, 3.7, 4, False)
    coil(a, 24 + dx, 32 + dy, 8.4, 1.8, 3.7, 5, True)


def snake_neck(a: Big, pts: Sequence[Pt], rr: Sequence[float], under: float = 0.35) -> None:
    """목. 왼쪽 아래로 배 비늘이 보인다"""
    m = a.limb(pts, rr, SCALE, sep=INK, full=True, bands=(STRIPE, 7, 0.4))
    core, t = along(a, [(x - r * 0.62, y + r * 0.3) for (x, y), r in zip(pts, rr)], [r * 0.5 for r in rr])
    paint(a, m & core, PAPER[2])
    paint(a, m & core & ((t * 11) % 1 < 0.3), PAPER[0])


def gourd(a: Big, x: float, y: float, rot: float = 0, cork: bool = True) -> None:
    """만병통치약이 든 호리병"""
    a.pose(rot, (0, 0), (x, y))
    a.limb([(0, -5), (0, -7.6)], [1.1, 1.1], [DIRT[0], DIRT[1]] if cork else GOURD[:2], sep=INK, full=True)
    a.ell(0, 3, 4.5, 4, GOURD, sep=INK, full=True)
    a.ell(0, -3, 2.9, 2.7, GOURD, sep=INK, full=True)
    a.limb([(-2.4, 0), (2.4, 0)], [0.8, 0.8], RED[1:3])
    a.pose()


def straw_hat(a: Big, x: float, y: float, rot: float = 0) -> None:
    """풀잎을 엮은 납작한 모자"""
    a.pose(rot, (0, 0), (x, y))
    a.limb([(3, -3), (7, -5.2), (11, -5.4)], [1.4, 1.5, 0.4], [LEAF[2], LEAF[4]], sep=INK, full=True)
    m = a.shape([(-15, 1.6), (-9, -1.6), (0, -2.6), (9, -1.6), (15, 1.6), (12, 2), (10, 3.4), (6, 2.6), (3, 4), (-1, 2.8), (-5, 4), (-8, 2.6), (-12, 3.2)], n=5)
    a.puff(m, STRAW, 4, sep=INK, full=True, bias=0.1)
    for i in (-12, -8, -4, 0, 4, 8, 12):
        a.line([(i, 4), (i * 0.5, -1)], STRAW[0] if i > 0 else STRAW[1], m)
    c = a.shape([(-7, 0), (-5.4, -3.6), (0, -4.6), (5.4, -3.6), (7, 0), (0, 1)], False)
    a.puff(c, STRAW, 4, sep=STRAW[0], full=True, bias=0.1)
    a.line([(-7, 0), (-3, 1), (3, 1), (7, 0)], RED[1], m | c)
    a.pose()


def husk(a: Big, x: float, y: float, rot: float = 0) -> None:
    """허물의 머리 쪽 끝. 눈구멍이 뻥 뚫렸다"""
    a.pose(rot, (0, 0), (x, y))
    a.puff(a.shape([(-5, 0.4), (-3, -2.6), (1.4, -3.4), (4.2, -1.4), (4, 2), (0.6, 3), (-3.6, 2.8)], False), SLOUGH, 3.4, sep=INK, full=True, bias=0.16)
    a.pose()
    for ex in (-1.6, 1.8):
        a.stamp(*_turn(ex, -0.6, rot, x, y), [(0, 0), (0, 1)], INK)


def _turn(px: float, py: float, rot: float, x: float, y: float) -> Pt:
    t = math.radians(rot)
    return x + px * math.cos(t) - py * math.sin(t), y + px * math.sin(t) + py * math.cos(t)


def slough(a: Big, wrap: Sequence[Pt], drop: Sequence[Pt], rot: float = 0) -> None:
    """목도리로 두른 허물. 자락 끝에 벗은 머리가 달려 있다"""
    n = len(drop)
    for pts, rr in ((drop, [2.4] * n), (wrap, [2.6, 3, 2.6])):
        m = a.limb(pts, rr, SLOUGH, sep=INK, full=True, bias=0.1)
        # 어긋나게 찍은 비늘 자국
        paint(a, m & (a.yy % 2 == 0) & ((a.xx + a.yy) % 4 < 2), IV[1])
    husk(a, *drop[-1], rot)


def snake_head(a: Big, x: float, y: float, mood: str = "sly") -> None:
    if mood == "bite":
        a.limb([(x + 3, y + 5), (x - 3, y + 11), (x - 8, y + 12)], [3, 2.8, 1.9], [PAPER[0], PAPER[2], PAPER[3]], sep=INK, full=True)
        a.poly([(x + 4, y + 2), (x - 11, y + 1), (x - 9, y + 10), (x - 2, y + 10)], RED[0], sep=INK, full=True)
        a.limb([(x, y + 8), (x - 6, y + 10)], [1.4, 0.9], [ROSE[1], ROSE[2]])
    a.ell(x, y, 8.6, 6.4, SCALE, sep=INK, full=True, bias=0.3 if mood == "hurt" else 0.1)
    m = a.limb([(x, y + 1), (x - 6, y + 1.6), (x - 10, y + 1.4)], [5.6, 4.4, 2.8], SCALE, bias=0.3 if mood == "hurt" else 0.1)
    if mood == "bite":
        for fx, n in ((-10, 5), (-3, 4)):
            a.grid(x + fx, y + 4, ["kwwk"] * (n - 1) + [".kwk", "..k."], SNK_C)
        face(a, x - 1, y - 1.4, SNK_BITE, SNK_C)
    else:
        a.ell(x - 4, y + 5, 8.4, 2.4, BELLY[1:], clip=(np.hypot((a.xx - x) / 8.6, (a.yy - y) / 6.4) < 1) | m)
        a.line([(x - 12, y + 2.4), (x - 7, y + 3.4), (x, y + 3.4), (x + 4, y + 2), (x + 5, y)], INK)
        face(a, x - 1, y - (0.6 if mood == "sly" else 1.6), {"sly": SNK_SLY, "keen": SNK_KEEN, "hurt": SNK_HURT}[mood], SNK_C)
        a.px([(x + 5, y + 3), (x + 6, y + 3)], ROSE[1])
        if mood == "hurt":
            a.ell(x - 5, y + 4, 4, 2.2, [RED[0]], sep=INK, full=True)
            a.limb([(x - 6, y + 4), (x - 8.6, y + 6), (x - 8.4, y + 10)], [1.3, 1.6, 1.6], [ROSE[1], ROSE[2]], sep=INK, full=True)
    a.px([(x - 11, y)], INK)


def tongue(a: Big, x: int, y: int) -> None:
    a.cv.dots([(x, y), (x - 1, y), (x - 2, y), (x - 3, y - 1), (x - 3, y + 1)], RED[2])


def snake(f: int) -> Big:
    a = Big(48, 48)

    def tail(pts: Sequence[Pt]) -> None:
        a.limb(pts, [3.6, 3, 2, 1.3], SCALE, sep=INK, full=True, bands=(STRIPE, 5, 0.4))

    if f in (0, 1):
        b = f
        gourd(a, 41, 20 + b)
        tail([(32, 40), (40, 40), (43.6, 35), (42, 28.6 + b)])
        a.limb([(42.4, 30 + b), (38, 27 + b), (37, 23 + b), (39.4, 20.4 + b)], [1.6, 1.4, 1.3, 0.8], SCALE, sep=INK, full=True)
        coils(a, 0, b * 0.5)
        snake_neck(a, [(28, 32 + b * 0.5), (31, 26 + b), (28, 20 + b), (23, 16 + b)], [3.8, 3.7, 3.5, 3.2])
        slough(a, [(21, 22 + b), (27, 25 + b), (33, 22 + b)], [(23, 24 + b), (22.6, 28 + b), (22, 32 + b)], -78)
        snake_head(a, 19, 14.6 + b)
        straw_hat(a, 20, 7 + b, 3)
    elif f == 2:
        # 목을 뒤로 한껏 당긴다
        gourd(a, 8, 27, -8)
        coils(a, 3)
        a.limb([(14, 36), (6, 34), (4, 29), (7.4, 27.4)], [1.8, 1.6, 1.4, 0.8], SCALE, sep=INK, full=True)
        snake_neck(a, [(28, 32), (37, 30), (41, 24), (34, 18)], [3.8, 3.7, 3.5, 3.2])
        slough(a, [(31, 26), (37, 28), (43, 25)], [(33, 27), (31.6, 30), (30, 33)], -70)
        snake_head(a, 29, 18, "keen")
        straw_hat(a, 30.6, 9.6, -5)
    elif f == 3:
        gourd(a, 42, 22, 14)
        tail([(34, 40), (41, 40.4), (44.6, 36), (43, 30)])
        coils(a, 2)
        snake_neck(a, [(31, 32), (36.4, 27), (33, 20), (25, 19), (15, 21)], [3.8, 3.7, 3.5, 3.4, 3.4])
        slough(a, [(24, 15.4), (25.4, 19), (24, 23)], [(26, 14.6), (31, 11.6), (38, 11)], 6)
        snake_head(a, 13, 20, "bite")
        straw_hat(a, 17, 10, 10)
    else:
        tail([(32, 40), (40, 40), (44, 34), (41, 29)])
        coils(a)
        snake_neck(a, [(26, 32), (20, 28), (24, 24), (29, 21)], [3.8, 3.7, 3.5, 3.2])
        slough(a, [(20, 24), (24, 27), (29, 27)], [(21, 27), (14, 28), (8, 22)], 48)
        snake_head(a, 26, 20, "hurt")
        straw_hat(a, 20, 10, -13)
        gourd(a, 38.6, 9.6, 125, False)
    done(a)
    if f in (0, 1):
        tongue(a, 5, 18 + f)
    elif f == 4:
        drip = {"k": INK, "a": BRASS[3], "b": BRASS[2]}
        for x, y in ((41, 16), (39, 22)):
            a.cv.grid(x, y, ["..k..", ".kak.", "kaabk", ".kkk."], drip)
    return a


# ---------------------------------------------------------------- 저장
MOBS: dict[str, Callable[[int], Big]] = {"rat": rat, "bat": bat, "snake": snake}


if __name__ == "__main__":
    bind("mobs_ratden", MOBS, air={"bat": (8, 14)})
