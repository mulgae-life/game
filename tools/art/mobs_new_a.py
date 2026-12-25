"""몹 다섯 종: 장끼, 눈여우, 도깨비불, 빗자루도깨비, 외다리도깨비.

실행: python3 tools/art/mobs_new_a.py
결과: public/assets/mob_<id>.png (240x48, 48x48 다섯 칸)
칸: 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다.
"""
from __future__ import annotations

import math
from typing import Callable, Sequence

import numpy as np
from PIL import Image

from mobs import WHITE, Art, Pt, fire_ball, spline
from pix import INK, PAL, Cv, off_palette, rgba, save, sheet

P = PAL
FW = FH = 48
FOOT = 45  # 발바닥 외곽선 바로 아래. 게임의 원점(45/48)과 같다

DIRT, ROCK, HAIR, SKIN = P["dirt"], P["rock"], P["hair"], P["skin"]
IV, STEEL, RED, FOX = P["ivory"], P["steel"], P["red"], P["fox"]
FF, BLUE, TEAL, PAPER = P["foxfire"], P["blue"], P["teal"], P["paper"]
LACQ, BRASS, NIGHT, ROSE = P["lacquer"], P["brass"], P["night"], P["rose"]


# ---------------------------------------------------------------- 도구
def paint(a: Art, mask: np.ndarray, c: str) -> None:
    a._put(mask, np.zeros(mask.shape, int), [c])


def along(a: Art, pts: Sequence[Pt], radii: Sequence[float]) -> tuple[np.ndarray, np.ndarray]:
    """limb과 같은 모양의 영역과, 길이 방향 위치(0~1)"""
    s = spline([(*a.at(*p), r) for p, r in zip(pts, radii, strict=True)])
    d = np.hypot(a.xx[..., None] - s[:, 0], a.yy[..., None] - s[:, 1]) / np.maximum(s[:, 2], 0.55)
    return d.min(-1) <= 1, d.argmin(-1) / (len(s) - 1)


def face(a: Art, x: float, y: float, rows: Sequence[str], legend: dict[str, str], shear: float = 0, rim: int = 0) -> None:
    """글자 지도 얼굴을 (x, y)가 가운데가 되게 찍는다.
    shear는 몸이 기운 만큼 줄마다 밀기,
    rim은 뒤에 그린 부위와 섞이지 않게 테를 두를 위쪽 줄 수"""
    cx, cy = a.ip(x, y)
    h = len(rows)
    left, top = cx - max(map(len, rows)) // 2, cy - h // 2
    if rim:
        layer = Cv(a.w, a.h).grid(left, top, rows, legend)
        r = np.array(layer.copy().outline().im)[:, :, 3] > 0
        r &= (np.array(layer.im)[:, :, 3] == 0) & a._alpha() & (a.yy < top + rim)
        paint(a, r, INK)
    for j, row in enumerate(rows):
        a.cv.grid(left + math.floor((h / 2 - j) * shear + 0.5), top + j, [row], legend)


# ---------------------------------------------------------------- 장끼
COPPER = [LACQ[1], LACQ[3], FOX[1], FOX[2]]
NECK = [TEAL[0], TEAL[0], TEAL[1], TEAL[2]]
RUMP = [STEEL[1], STEEL[2], TEAL[3]]
WING = [DIRT[0], DIRT[1], DIRT[2], DIRT[4]]

COCK = [
    ".......r..r......",
    ".....r.Rr.rr....t",
    ".....rrRrrr....tT",
    "....tTTTTTTt..tTt",
    "...tTGGTTTTttTTt.",
    "...drrrrrTTttttt.",
    ".yydrRRrrrTttt...",
    "yYYrRkkyRrrttt...",
    ".yyrRkkyRrrttt...",
    "..odrRRRrrTttt...",
    "....drrrrTTtt....",
    "....drr.TTTtt....",
    ".....r..TTTtt....",
]
COCK_CRY = COCK[:5] + [
    ".yydrrrrrTTttttt.",
    "yYYYrRRrrrTttt...",
    "..mmrkkyRrrttt...",
    "...mrkkyRrrttt...",
    ".yymdRRRrrTttt...",
    "yyo.drrrrTTtt....",
    "....drr.TTTtt....",
    ".....r..TTTtt....",
]
COCK_HURT = COCK_CRY[:6] + [
    "yYYYkRrkrrTttt...",
    "..mmrkkrRrrttt...",
    "...mkrRkRrrttt...",
] + COCK_CRY[9:]
COCK_C = {
    "r": RED[2], "R": RED[3], "d": RED[1], "m": RED[0], "t": TEAL[0], "T": TEAL[1], "G": TEAL[2],
    "y": BRASS[2], "Y": BRASS[3], "o": BRASS[1], "k": INK,
}


def plume(a: Art, pts: Sequence[Pt], r: float, n: float, far: bool = False) -> None:
    """긴 꼬리깃. 어두운 가로줄이 일정한 간격으로 든다"""
    rr = [r, r, r * 0.75, 0.3]
    ramp = [DIRT[0], DIRT[1], DIRT[2]] if far else [DIRT[3], DIRT[4], PAPER[3]]
    m = a.limb(pts, rr, ramp, sep=INK, full=True)
    _, t = along(a, pts, rr)
    if not far:
        paint(a, m & ((t * n) % 1.0 < 0.3) & (t < 0.95), DIRT[1])


def cock_leg(a: Art, hip: Pt, foot: Pt, far: bool = False) -> None:
    c = [DIRT[1], DIRT[2]] if far else [DIRT[3], DIRT[4]]
    x, y = foot
    k = ((hip[0] + x) / 2 + 1.4, (hip[1] + y) / 2)
    a.limb([hip, k], [2.2, 1.2], COPPER[:2] if far else COPPER[1:3], sep=None if far else LACQ[0])
    a.line([k, (x, y)], c[1])
    a.line([(x + 2, y), (x - 3, y)], c[0])
    a.px([(x - 3, y), (x - 1, y)], c[1])


def folded_wing(a: Art, dy: float) -> None:
    m = a.limb([(19, 27 + dy), (25, 29 + dy), (33, 32 + dy)], [3.8, 4.4, 1.2], WING, sep=LACQ[0], full=True, bias=0.1)
    cov = a.poly_mask([(15, 22 + dy), (25, 22 + dy), (22, 35 + dy), (15, 34 + dy)]) & m
    a._put(cov, (a.yy + a.xx * 0.4 < 36.5 + dy).astype(int), [STEEL[2], STEEL[3]])
    a.line([(24, 26 + dy), (22, 32 + dy)], PAPER[3], m)
    for i in range(3):
        a.line([(25 + i * 1.5, 27 + i * 2 + dy), (34, 31 + i * 1.2 + dy)], DIRT[0] if i % 2 == 0 else PAPER[2], m)


def speckle(a: Art, m: np.ndarray, box: tuple[int, int, int, int], c: str) -> None:
    """가슴과 옆구리의 비늘무늬"""
    x0, y0, x1, y1 = box
    on = ((a.xx + (a.yy // 2) * 2) % 4 == 0) & (a.yy % 2 == 0)
    paint(a, m & on & (a.xx >= x0) & (a.xx <= x1) & (a.yy >= y0) & (a.yy <= y1), c)


def open_wing(a: Art, root: Pt, wrist: Pt, prim: Sequence[Pt], sec: Sequence[Pt], far: bool = False, w: float = 1.9) -> None:
    """편 날개. 손목에서 첫째 칼깃이, 팔을 따라 둘째 칼깃이 나와 부채꼴이 아닌 꺾인 날개가 된다"""
    ramp = [DIRT[0], DIRT[1], DIRT[2]] if far else [DIRT[2], DIRT[3], DIRT[5]]

    def mix(p: Pt, q: Pt, k: float) -> Pt:
        return (p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k)

    n = len(sec)
    quills = [(wrist, t) for t in prim] + [(mix(wrist, root, (i + 0.7) / (n + 0.4)), t) for i, t in enumerate(sec)]
    for p, t in reversed(quills):
        pts = [p, mix(p, t, 0.6), t]
        rr = [w * 0.8, w * 1.1, w * 0.55]
        m = a.limb(pts, rr, ramp, sep=INK, full=True)
        _, k = along(a, pts, rr)
        paint(a, m & (k > 0.86), DIRT[0])
        paint(a, m & (k > 0.62) & (k < 0.73), DIRT[0] if far else DIRT[1])
    for p, t in reversed(quills):
        a.limb([p, mix(p, t, 0.42)], [w, w], LACQ[:3] if far else [LACQ[3], FOX[1], FOX[2]], sep=LACQ[0])
    bone = STEEL[:3] if far else STEEL[1:4]
    m = a.limb([root, mix(root, wrist, 0.55), wrist], [w * 1.7, w * 1.4, w * 0.8], bone, sep=LACQ[0], full=True)
    # 어깨깃의 비늘무늬
    paint(a, m & ((a.xx + (a.yy // 2)) % 3 == 0) & (a.yy % 2 == 0), bone[0])


def ring(a: Art, neck: np.ndarray, pts: Sequence[Pt]) -> None:
    a.limb(pts, [1.2] * len(pts), IV[2:], clip=neck)


def talons(a: Art, x: float, y: float) -> None:
    """앞으로 내민 발톱"""
    for dx, dy in ((-4, -2), (-5, 0.6), (-3, 3)):
        a.line([(x, y), (x + dx, y + dy)], BRASS[2])
        a.px([(x + dx, y + dy)], IV[3])


def pheasant(f: int) -> Art:
    a = Art(48, 48)
    if f in (0, 1):
        b = f
        plume(a, [(28, 33 + b), (35, 34), (41, 31), (45, 24 + b)], 1.9, 7, True)
        plume(a, [(28, 31 + b), (36, 29), (41, 22), (43, 7 + b)], 2.3, 8)
        cock_leg(a, (25, 35), (27, 43), True)
        a.limb([(24, 29 + b), (31, 30.6 + b)], [6, 3], RUMP)
        m = a.limb([(17.6, 28 + b), (22, 31 + b), (28, 32 + b)], [6, 6.6, 3.6], COPPER, sep=LACQ[0])
        speckle(a, m, (11, 26, 20, 38), LACQ[1])
        folded_wing(a, b)
        cock_leg(a, (21, 36), (20, 43))
        nk = a.limb([(16, 23.4 + b), (14.4, 19 + b), (14, 14 + b)], [4.4, 3.4, 3], NECK, bias=0.12)
        ring(a, nk, [(11, 23.4 + b), (14.6, 25.6 + b), (20.4, 24.4 + b)])
        face(a, 12, 12 + b, COCK, COCK_C)
    elif f == 2:
        plume(a, [(30, 34), (37, 34), (42, 30), (45, 23)], 1.9, 7, True)
        plume(a, [(30, 32), (37, 30), (42, 22), (44, 6)], 2.3, 8)
        cock_leg(a, (27, 36), (30, 43), True)
        a.limb([(25, 32), (32, 32)], [6, 3], RUMP)
        m = a.limb([(17, 33), (22, 33), (29, 33)], [5.8, 6.6, 3.6], COPPER, sep=LACQ[0])
        speckle(a, m, (10, 30, 20, 41), LACQ[1])
        cock_leg(a, (21, 38), (17, 43))
        open_wing(a, (20, 32), (24, 21), [(26, 11), (30, 11), (34, 13)], [(37, 18), (37, 23), (34, 28)])
        nk = a.limb([(14.6, 30), (12, 28), (11, 25)], [4.4, 3.5, 3], NECK, bias=0.12)
        ring(a, nk, [(10, 32.6), (14.6, 32), (18, 27)])
        face(a, 9.4, 23, COCK, COCK_C)
    elif f == 3:
        plume(a, [(31, 29), (37, 32), (42, 35), (46, 40)], 1.9, 8, True)
        plume(a, [(31, 27), (37, 29), (42, 31), (46, 35)], 2.1, 7)
        open_wing(a, (19, 23), (20, 11), [(13, 5), (15, 2.4), (19, 1.6), (23, 2.6)], [(26, 6), (27, 11)], True, 1.6)
        cock_leg(a, (24, 31), (15, 39), True)
        talons(a, 15, 39)
        a.limb([(24, 27), (31, 28)], [6, 3], RUMP)
        m = a.limb([(17, 26), (22, 28), (28, 28)], [5.6, 6.2, 3.6], COPPER, sep=LACQ[0])
        speckle(a, m, (11, 22, 20, 35), LACQ[1])
        nk = a.limb([(15.6, 24), (12.6, 22), (11, 19)], [4.4, 3.4, 3], NECK, bias=0.12)
        ring(a, nk, [(10.6, 26), (15, 26), (19, 21)])
        face(a, 9.4, 17, COCK_CRY, COCK_C, rim=6)
        cock_leg(a, (20, 33), (9, 34))
        talons(a, 9, 34)
        open_wing(a, (23, 27), (31, 14), [(33, 2.4), (38, 3.4), (42, 6.6), (45, 11)], [(45, 16), (44, 20.4), (41, 24)])
    else:
        plume(a, [(30, 34), (37, 36), (42, 34), (45, 29)], 1.9, 7, True)
        plume(a, [(30, 32), (37, 31), (42, 26), (44, 14)], 2.2, 8)
        cock_leg(a, (27, 36), (31, 43), True)
        a.limb([(26, 31), (32, 32)], [6, 3], RUMP)
        m = a.limb([(21, 29), (25, 32), (30, 33)], [6, 6.4, 3.6], COPPER, sep=LACQ[0])
        speckle(a, m, (15, 26, 24, 39), LACQ[1])
        cock_leg(a, (24, 37), (21, 43))
        nk = a.limb([(20.4, 25), (20.4, 20), (22, 16)], [4.4, 3.4, 3], NECK, bias=0.12)
        ring(a, nk, [(15.6, 25), (19.6, 27), (25, 25.4)])
        face(a, 20.6, 13.6, COCK_HURT, COCK_C)
        open_wing(a, (24, 30), (30, 20), [(32, 11), (36, 12), (39, 16)], [(40, 21), (38, 26)])
        # 빠진 깃털
        fc = {"a": PAPER[3], "b": DIRT[4], "c": DIRT[2], "d": DIRT[0]}
        a.cv.grid(5, 13, ["..aa", ".abc", "abc.", "dc.."], fc).grid(7, 27, ["aa..", "bba.", ".cbd", "..dd"], fc)
    return a.outline()


# ---------------------------------------------------------------- 눈여우
SNOW = [STEEL[2], STEEL[3], STEEL[4], WHITE]
SNOW_FAR = [STEEL[1], STEEL[2], STEEL[3]]
LITF = 0.22


VIXEN = [
    ".........W...........",
    ".........Ws.....g....",
    "........WWs....gg....",
    "........Wps....gpd...",
    "........Wpps..ggpd...",
    ".......WWpps..gqpd...",
    ".......WWppss.gqpd...",
    ".......WWWpWWWWsgd...",
    "......WWrrWWWWWWsg...",
    ".....WWWrrWWWWWWWsg..",
    ".....WWWWWWkkkWWWsg..",
    "....WWWWWkkbbkrWWWsg.",
    "...WWWWWkWbkWrWWWWsgg",
    "..WWWWWWWWWWWWWWWsg..",
    "kWWWWWWWWWWWWWWWssgg.",
    "kkWWWWWWWWWWWWWssg...",
    "..sssskWWWWWWsssg....",
    ".....kkssssssgg......",
]
VIXEN_HURT = VIXEN[:9] + [
    ".....WWWrrWWWWWWWsg..",
    ".....WWWWWkWWkWWWsg..",
    "....WWWWWWWkkWWWWWsg.",
    "...WWWWWWWkWWkWWWWsgg",
    "..WWWWWWWWWWWWWWWsg..",
    "kWWWWWWWWWWWWWWWssgg.",
    "kkWWWWWWWWWWWWWssg...",
    "..sWmWmmmWWWWsssg....",
    "...mmmmmsssssgg......",
    "...ssssssssgg........",
]
VIXEN_HOWL = [
    "...kk................",
    "..kkWWs..........WW..",
    "...sWWWs.......WWWs..",
    "....WWWWs....WWppWs..",
    "....mWWWWs.WWWppps...",
    ".W..mWWWWWrrWWppss...",
    ".WW.mmWWWWrrWWWps....",
    ".sWmmmWWWkWWWWWs.gggg",
    "..WWmmWWWWkkkWWWgqqd.",
    "..sWmmmWWWWWWkWWspd..",
    "...WWmmWWWWWWWWWsd...",
    "...ssWWWWWWWWWWWg....",
    "....ssWWWWWWWWWsg....",
    "......sssWWWWWWsg....",
    "........gssssssg.....",
]
VIXEN_C = {
    "W": WHITE, "s": STEEL[4], "g": STEEL[3], "d": STEEL[2], "k": INK, "b": FF[1], "r": RED[2],
    "p": ROSE[2], "q": ROSE[1], "m": RED[0],
}


def wf_tail(a: Art, p: Sequence[Pt], k: float = 1.0, far: bool = False) -> None:
    r = [1.6, 3.0, 3.9, 3.3, 0.6]
    a.limb(p, [v * k for v in r], SNOW_FAR + [STEEL[4]] if far else SNOW, sep=INK, full=True, tip=(FF, 0.68), bias=LITF)


def wf_leg(a: Art, p: Sequence[Pt], r: Sequence[float], far: bool = False) -> None:
    a.limb(p, r, SNOW_FAR if far else SNOW, sep=STEEL[1], bias=0 if far else LITF)


def ruff(a: Art, x: float, y: float) -> None:
    """목 아래로 늘어진 가슴털"""
    a.poly([(x - 4, y), (x + 4, y), (x + 4, y + 7), (x + 2, y + 5), (x + 0.6, y + 11), (x - 1, y + 7), (x - 2.6, y + 9), (x - 3, y + 5), (x - 5, y + 6)], STEEL[3])
    a.poly([(x - 4, y), (x + 3, y), (x + 2, y + 4), (x, y + 9), (x - 1, y + 5), (x - 3, y + 7), (x - 3, y + 4), (x - 5, y + 5)], WHITE)


def paw(a: Art, x: float, far: bool = False, y: float = 42.7) -> None:
    a.limb([(x + 1.4, y), (x - 1.4, y)], [1.0, 0.9] if far else [1.2, 1.1], SNOW_FAR[1:] if far else SNOW[1:])
    if not far:
        a.px([(x - 1, y + 0.6)], STEEL[2])


def whitefox(f: int) -> Art:
    a = Art(48, 48)
    if f in (0, 1, 3):
        b = 1 if f == 1 else 0
        if f == 3:
            # 울 때는 꼬리 둘이 활짝 벌어진다
            wf_tail(a, [(33, 40), (40, 39), (43, 32), (42, 24), (45, 13)], 1, True)
            wf_tail(a, [(31, 41), (36, 36), (36, 27), (31, 18), (34, 5)], 1.05)
        else:
            wf_tail(a, [(33, 40), (40, 40), (42.6, 33), (41, 26), (44, 17 + b)], 0.95, True)
            wf_tail(a, [(31, 41), (36, 37), (37, 29), (33, 21), (36, 10 + b)])
        wf_leg(a, [(21, 30), (22, 37), (21, 42.4)], [2.2, 1.3, 1.1], True)
        paw(a, 19.6, True)
        a.limb([(18, 25 + b), (21, 31), (26.4, 37)], [4, 4.6, 5.8], SNOW, sep=STEEL[1], bias=LITF)
        a.ell(27.6, 37.4, 5.8, 5.8, SNOW, sep=STEEL[2], full=True, bias=LITF)
        a.limb([(28, 42.6), (22.6, 42.6)], [1.3, 1.1], SNOW, sep=STEEL[1])
        wf_leg(a, [(17.8, 29 + b), (17, 36), (16.4, 42.2)], [2.7, 1.5, 1.2])
        paw(a, 15.4)
        a.limb([(18, 27 + b), (17.6, 18 + b)], [4, 3], SNOW, bias=LITF)
        ruff(a, 17.4, 20 + b)
        if f == 3:
            face(a, 15, 12, VIXEN_HOWL, VIXEN_C)
        else:
            face(a, 14.4, 12 + b, VIXEN, VIXEN_C)
    elif f == 2:
        wf_tail(a, [(34, 32), (39, 34), (43, 30), (42, 23), (45, 14)], 0.9, True)
        wf_tail(a, [(32, 31), (35, 28), (35, 21), (31, 14), (34, 5)], 0.95)
        wf_leg(a, [(20, 34), (24, 38), (24, 42.4)], [2.0, 1.3, 1.1], True)
        paw(a, 23, True)
        wf_leg(a, [(32, 34), (29, 38), (30, 42.4)], [2.4, 1.3, 1.1], True)
        paw(a, 29, True)
        a.limb([(17, 31), (24, 31.6), (32, 31.6)], [4.4, 3.5, 4.4], SNOW, sep=STEEL[1], bias=LITF)
        wf_leg(a, [(33, 33), (37, 38), (38, 42.4)], [3.6, 1.6, 1.2])
        paw(a, 37)
        wf_leg(a, [(17, 33), (13, 37), (10, 42.2)], [2.4, 1.5, 1.2])
        paw(a, 9)
        ruff(a, 15, 27)
        face(a, 11.4, 22, VIXEN, VIXEN_C)
    else:
        wf_tail(a, [(34, 39), (39, 40), (43, 35), (42, 29), (45, 21)], 0.85, True)
        wf_tail(a, [(32, 37), (36, 34), (37, 27), (35.6, 19), (39, 10)], 0.9)
        wf_leg(a, [(24, 34), (18, 37), (13, 35)], [2.0, 1.4, 1.2], True)
        wf_leg(a, [(33, 36), (37, 39), (36, 42.4)], [2.4, 1.3, 1.1], True)
        paw(a, 35, True)
        a.limb([(22, 28), (27, 32), (32, 35)], [4.4, 4.2, 4.8], SNOW, sep=STEEL[1], bias=LITF)
        wf_leg(a, [(32, 37), (33, 40), (31, 42.4)], [3.8, 1.7, 1.2])
        paw(a, 30)
        wf_leg(a, [(23, 32), (22, 37), (21, 42.2)], [2.4, 1.5, 1.2])
        paw(a, 20)
        a.limb([(22, 28), (22, 21)], [4, 3.2], SNOW, bias=LITF)
        ruff(a, 21.6, 23)
        face(a, 19.4, 15.4, VIXEN_HURT, VIXEN_C)
    a.outline()
    if f == 3:
        fire_ball(a, 5, 30, 12.4)
        fire_ball(a, 9, 42, 7.6)
    return a


# ---------------------------------------------------------------- 도깨비불
BLAZE = [BLUE[2], FF[1], FF[2], FF[3], WHITE]


def blaze(a: Art, strokes: Sequence[tuple[Sequence[Pt], Sequence[float]]], core: Pt, cuts: Sequence[float] = (1.2, 2.8, 4.8, 8.0)) -> np.ndarray:
    """불길 여러 갈래를 합친 뒤 가장자리에서 안으로 갈수록 밝힌다. core에 가까울수록 더 밝다"""
    m = np.zeros((a.h, a.w), bool)
    for pts, rr in strokes:
        m |= along(a, pts, rr)[0]
    # 도형 반올림으로 혼자 튀어나온 점을 없앤다
    q = np.pad(m, 1).astype(int)
    m &= (q[:-2, 1:-1] + q[2:, 1:-1] + q[1:-1, :-2] + q[1:-1, 2:]) > 1
    oy, ox = np.nonzero(~np.pad(m, 1))
    d = np.hypot(a.xx[..., None] + 1 - ox, a.yy[..., None] + 1 - oy).min(-1)
    d = d - np.hypot((a.xx - core[0]) * 0.8, a.yy - core[1]) * 0.12 + 0.7
    a._put(m, a._tidy(m, sum((d > c).astype(int) for c in cuts)), BLAZE)
    return m


def dokbul(f: int) -> Art:
    a = Art(48, 48)
    if f in (0, 1):
        s = 1 if f else -1
        b = f
        blaze(a, [
            ([(24, 25 + b), (24, 25.1 + b)], [9.6, 9.6]),
            ([(24, 24 + b), (22 + s, 14 + b), (26 + s, 8 + b), (24 - s * 2, 2 + b)], [9, 6, 3.4, 0.6]),
            ([(30, 24 + b), (34, 17 + b), (33 + s, 12), (35 + s, 7 + b)], [5, 3.2, 1.8, 0.6]),
            ([(17, 24 + b), (13.5, 18 + b), (14.5 - s, 13), (12.5 - s, 9 + b)], [5, 2.8, 1.6, 0.6]),
        ], (23, 27 + b))
        dok_face(a, 21, 25 + b)
        sparks = [(40, 28 - f * 2), (7, 33 - f * 3)]
    elif f == 2:
        blaze(a, [
            ([(20, 25), (20, 25.1)], [9.4, 9.4]),
            ([(21, 24), (26, 15), (33, 11), (38, 4)], [9, 6, 3.2, 0.6]),
            ([(26, 26), (33, 22), (38, 20), (43, 14)], [6, 3.6, 2, 0.6]),
            ([(24, 30), (32, 30), (38, 28)], [5, 2.6, 0.6]),
            ([(15, 20), (14, 14), (18, 9)], [4, 2.2, 0.6]),
        ], (18, 27))
        dok_face(a, 18, 25)
        sparks = [(42, 34), (3, 13)]
    elif f == 3:
        blaze(a, [
            ([(16, 22), (16, 22.1)], [11.6, 11.6]),
            ([(20, 19), (28, 11), (36, 9), (43, 4)], [10, 6, 3.4, 0.6]),
            ([(24, 24), (33, 20), (39, 19), (45, 14)], [8, 4.4, 2.6, 0.6]),
            ([(22, 29), (31, 29), (38, 27), (44, 25)], [6, 3.6, 2, 0.6]),
            ([(12, 14), (13, 8), (18, 4)], [5, 2.4, 0.6]),
        ], (18, 22), (1.2, 2.8, 4.8, 10.6))
        dok_face(a, 15, 20, "bite")
        sparks = [(41, 36), (4, 8)]
    else:
        blaze(a, [
            ([(27, 26), (27, 26.1)], [8.8, 8.8]),
            ([(26, 24), (22, 16), (17, 12), (15, 5)], [8, 4.6, 2.4, 0.6]),
            ([(31, 23), (32, 15), (28, 10), (29, 5)], [5, 3, 1.8, 0.6]),
            ([(33, 26), (38, 21), (38, 15)], [4, 2.4, 0.6]),
            ([(21, 28), (15, 26), (12, 21)], [4, 2, 0.6]),
        ], (27, 28))
        dok_face(a, 25, 26, "x")
        sparks = [(8, 15), (42, 33), (11, 35)]
    a.outline()
    for x, y in sparks:
        a.cv.grid(x - 2, y - 5, ["...e.", "..eb.", ".ebe.", "ebcbe", "ebbbe", ".eee."], {"e": BLUE[2], "b": FF[2], "c": FF[3]})
    return a


def dok_face(a: Art, x: int, y: int, mood: str = "o") -> None:
    """x, y는 두 눈 사이"""
    if mood == "x":
        a.grid(x - 6, y - 4, [
            ".kk.....kk.",
            "...k...k...",
            "..kk...kk..",
            ".kk.....kk.",
            "...........",
            "....kkkk...",
            "...kmmmmk..",
            "...kmttmk..",
            "....kkkk...",
        ], DOK_C)
    elif mood == "bite":
        a.grid(x - 9, y - 8, [
            "..kk........kkk.",
            "...kkk....kkkk..",
            "....kkk..kkk....",
            "...wkk...wwkk...",
            "...wkkk..wwkkk..",
            "...kkkk..kkkkk..",
            "....kk....kkk...",
            ".............k..",
            ".kkkkkkkkkkkkkk.",
            ".kwwkmmkwwwkmmk.",
            ".kwwmmmmkwkmmmk.",
            ".kmkmmmmmkmmmmk.",
            ".kmmmmmmmmmmmmk.",
            ".kmmttttttttmk..",
            "..kmtttkwkttk...",
            "..kktttwwwkkk...",
            "....kkkkkkk.....",
        ], DOK_C)
    else:
        a.grid(x - 6, y - 5, [
            "kk........kk",
            ".kkk....kkk.",
            "............",
            ".wkk...wkkk.",
            ".kkk...kkkk.",
            ".kkk...kkkk.",
            "............",
            "k.........k.",
            "kkkkkkkkkkk.",
            ".kmmwwmmmk..",
            "..kmttttk...",
            "...kkkkk....",
        ], DOK_C)


DOK_C = {"k": BLUE[0], "w": WHITE, "m": P["purple"][1], "t": ROSE[1]}


# ---------------------------------------------------------------- 빗자루도깨비
TWIG = [DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
ROPE = [PAPER[0], PAPER[2], PAPER[3]]


def bristles(a: Art, base: tuple[Pt, Pt], tips: Sequence[Pt], bend: float = 0) -> None:
    """싸리 가지 다발. base는 묶인 자리의 양 끝"""
    (x0, y0), (x1, y1) = base
    n = len(tips)
    a.poly([base[0], *[((x0 + x1) / 2 + (t[0] - (x0 + x1) / 2) * 0.72, y0 + (t[1] - y0) * 0.72) for t in tips], base[1]], DIRT[1])
    order = [i for i in range(n) if i % 2] + [i for i in range(n) if i % 2 == 0]
    for i in order:
        u = i / (n - 1)
        bx, by = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
        t = tips[i]
        mid = ((bx + t[0]) / 2 + bend * (t[1] - by) * 0.1, (by + t[1]) / 2 + bend)
        c = [DIRT[0], DIRT[1], DIRT[2]] if i % 2 else ([DIRT[2], DIRT[3], DIRT[4]] if u < 0.6 else [DIRT[1], DIRT[2], DIRT[3]])
        a.limb([(bx, by), mid, t], [1.3, 1.25, 0.5], c)


def broom_body(a: Art, knot: bool = True) -> None:
    m = a.limb([(23, 19), (23, 27), (23, 36)], [7.7, 6.9, 4], TWIG[1:], sep=INK, bias=0.12)
    # 허리띠 아래로 모인 가지 결. 얼굴 자리는 비워 표정이 읽히게 한다
    for x, u, c in ((19, 20.6, DIRT[4]), (21, 22, DIRT[1]), (24, 24, DIRT[1]), (27, 25.6, DIRT[0])):
        a.line([(x, 34), (u, 40)], c, m)
    a.line([(29.4, 14), (29.4, 24), (28, 31)], DIRT[1], m)
    a.line([(16.4, 25), (17.6, 32)], DIRT[2], m)
    rope(a, (17, 33), (29, 33))
    if knot:
        a.line([(26, 34), (28, 38)], PAPER[2])
        a.line([(26, 34), (25, 37)], PAPER[1])


def broom_leg(a: Art, hip: Pt, knee: Pt, foot: float) -> None:
    """빗자루 자루가 그대로 이어진 가는 외다리와 짚신"""
    m = a.limb([hip, knee, (foot + 1, 41)], [2.3, 1.9, 1.7], [DIRT[1], DIRT[3], DIRT[4]], bias=0.1)
    paint(a, m & (a.yy >= 38) & (a.yy <= 39) & ((a.xx + a.yy) % 2 == 0), PAPER[3])
    straw_shoe(a, foot)


def rope(a: Art, p: Pt, q: Pt) -> None:
    m = a.limb([p, ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2 + 0.8), q], [1.6, 1.7, 1.6], ROPE, sep=DIRT[0], full=True)
    paint(a, m & ((a.xx + a.yy) % 3 == 0), DIRT[2])


BROOM = [
    "..kkk...kkkk....",
    ".kwwwk.kwwwwk...",
    "kwwwwwkwwwwwwk..",
    "kwkkwwkwkkwwwk..",
    "kwkkwwkwkkwwwk..",
    ".kwwwooowwwwk...",
    "..kkoOOookkk....",
    "....oOoooK......",
    ".k...ooKK....k..",
    ".kkkkkkkkkkkkk..",
    "..kmwwmmwmmmk...",
    "...kmttttmmk....",
    "....kkkkkkk.....",
]
BROOM_HURT = [
    "................",
    "..kk......kk....",
    "...kkk..kkk.....",
    "....kk..kk......",
    "...kkk..kkk.....",
    "..kk......kk....",
    ".....ooo........",
    "....oOOoo.......",
    "....oOoooK......",
    ".....ooKK.......",
    "...kkkkkkkk.....",
    "..kmwwmwwmmk....",
    "..kmmttttmmk....",
    "...kkkkkkkk.....",
]
BROOM_C = {"k": INK, "K": LACQ[0], "w": WHITE, "o": LACQ[4], "O": RED[3], "m": RED[0], "t": ROSE[1]}


def twig_arm(a: Art, p: Sequence[Pt], ang: float) -> None:
    a.limb(p, [1.2] * (len(p) - 1) + [1.0], [DIRT[1], DIRT[3]], sep=INK, full=True)
    x, y = p[-1]
    for d in (-45, 0, 45):
        t = math.radians(ang + d)
        a.line([(x, y), (x + math.cos(t) * 3, y + math.sin(t) * 3)], DIRT[4])


def straw_shoe(a: Art, x: float, y: float = 42.4) -> None:
    a.limb([(x + 2.6, y - 0.2), (x - 3.6, y)], [1.7, 1.5], ROPE, sep=INK)
    a.line([(x + 3, y + 1), (x - 4, y + 1)], PAPER[0])
    a.px([(x - 1, y - 1), (x + 1, y - 1)], DIRT[1])


FAN = [(10, 8.6), (12, 5.6), (14.6, 6.4), (17, 4.4), (20, 4), (23, 5.6), (26, 4), (29, 4.6), (31.6, 6.4), (34, 5.4), (36, 8.6)]


def tilted_face(a: Art) -> None:
    """누운 몸에 맞춰 눈코입 자리만 돌린 얼굴"""
    mouth = [(17.6, 27.4), (20, 29.4), (24, 29.8), (28, 27.6)]
    a.limb(mouth, [0.9, 2.2, 2.4, 0.9], [INK])
    a.limb([(19.4, 28.6), (23.6, 29.2), (26.4, 28.2)], [0.8, 1.4, 0.9], [RED[0]])
    a.px([(20.6, 28.2), (21.6, 28.4), (24.4, 28.4)], WHITE)
    for x, r in ((19.4, 2.9), (26.4, 3.2)):
        a.ell(x, 21.6, r + 0.9, r + 0.9, [INK])
        a.ell(x, 21.6, r, r, [WHITE])
        a.stamp(x - 1, 20.8, [(0, 0), (1, 0), (0, 1), (1, 1)], INK)
    a.ell(21.6, 25.6, 2.2, 1.8, [LACQ[0], LACQ[4], RED[3]], bias=0.2)


def broom(f: int) -> Art:
    a = Art(48, 48)
    if f in (0, 1):
        b = f
        broom_leg(a, (23, 33 + b), (24.4, 37), 22)
        a.pose(0, (23, 43), (0, b - 3))
        bristles(a, ((17, 15), (29, 15)), FAN)
        twig_arm(a, [(29, 28), (35, 31), (38, 26 - b * 2)], -70)
        broom_body(a)
        rope(a, (16, 14), (30, 14))
        face(a, 23, 23, BROOM, BROOM_C)
        twig_arm(a, [(17, 29), (11, 32), (8, 27 - b * 2)], -110)
    elif f == 2:
        broom_leg(a, (25, 34), (21, 38), 24)
        a.pose(13, (24, 38), (0, -1))
        bristles(a, ((17, 15), (29, 15)), [(x - 2 if x < 20 else x - 1, y + 1) for x, y in FAN])
        twig_arm(a, [(29, 28), (36, 26), (38, 21)], -80)
        broom_body(a)
        rope(a, (16, 14), (30, 14))
        face(a, 23, 23, BROOM, BROOM_C, 0.23)
        twig_arm(a, [(17, 29), (10, 28), (7, 22)], -90)
    elif f == 3:
        broom_leg(a, (34, 31), (41, 35), 39)
        a.pose(-65, (23, 37), (12.2, -5))
        bristles(a, ((17, 15), (29, 15)), [(0, 14), (2, 11), (5, 8), (9, 5.4), (13, 5), (17, 4), (21, 5), (25, 4.4), (29, 6), (32, 6), (35, 9)], 1)
        twig_arm(a, [(29, 29), (35, 32), (38, 27)], -40)
        broom_body(a, False)
        rope(a, (16, 14), (30, 14))
        tilted_face(a)
        a.limb([(17, 29), (13.6, 32), (17, 35)], [1.2, 1.2, 1.4], [DIRT[1], DIRT[3]], sep=INK, full=True)
    else:
        broom_leg(a, (24, 34), (28, 38), 23)
        a.pose(17, (24, 38), (-1, -1))
        bristles(a, ((17, 15), (29, 15)), [(x * 0.9 + 1.4, y) for x, y in FAN])
        twig_arm(a, [(29, 28), (35, 28), (37, 33)], 90)
        broom_body(a)
        rope(a, (16, 14), (30, 14))
        face(a, 23, 23, BROOM_HURT, BROOM_C, 0.3)
        twig_arm(a, [(17, 29), (11, 27), (7, 31)], 130)
    a.pose()
    a.outline()
    if f == 3:
        # 쓸려 오른 먼지
        a.cv.grid(12, 37, [
            ".........b.....",
            "...bb.........c",
            "..baabb..bb....",
            ".baaaabcbaab...",
            ".baaabbcbabbc.b",
            "bbabbbccbbbc.bb",
            ".cccccc..ccc.cc",
        ], {"a": PAPER[3], "b": PAPER[2], "c": PAPER[0]})
    return a


# ---------------------------------------------------------------- 외다리도깨비
JEO = [NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4]]
FLESH = [SKIN[0], SKIN[1], SKIN[2], SKIN[3]]
MANE = [HAIR[0], HAIR[1], HAIR[1], HAIR[2]]
PANTS = [ROCK[2], PAPER[0], PAPER[1], PAPER[2]]


def club(a: Art, p: Pt, q: Pt, k: float = 1) -> None:
    """p는 손잡이 끝, q는 굵은 끝, k는 굵기 배율. 옹이가 박힌 나무 방망이"""
    dx, dy = q[0] - p[0], q[1] - p[1]

    def at(t: float, s: float = 0) -> Pt:
        """t는 길이 방향, s는 옆 방향. 둘 다 방망이 길이에 대한 비율"""
        return (p[0] + dx * t - dy * s, p[1] + dy * t + dx * s)

    W = [DIRT[0], DIRT[1], DIRT[2], DIRT[3]]
    m = a.limb([p, at(0.4), at(0.75), q], [1.3, 2.0 * k, 3.6 * k, 3.4 * k], W, sep=INK, full=True)
    for t, s in ((0.55, 0.16), (0.72, -0.2), (0.95, 0.18), (1.06, -0.1)):
        a.ell(*at(t, s), 1.7, 1.7, W[1:])
    a.line([at(0.45), at(0.9)], DIRT[1], m)
    a.px([at(0.7, 0.05), at(0.86, -0.08)], DIRT[0])


GRIN = [
    ".kkkk...kkkkk..",
    "....k...k......",
    ".wkkw...wkkww..",
    ".wkkw...wkkww..",
    "....ooo........",
    "...oOOoo.......",
    "r..oOooou..rr..",
    "..k.uuuu..k....",
    "..kkkkkkkkk....",
    "...kwwkwwk.....",
    "....kkkkk......",
    "...............",
    "...............",
]
SHOUT = [
    "kkk........kkk.",
    ".kkkkk..kkkkk..",
    ".wkkk...kkkww..",
    ".wkkw...wkkww..",
    "....ooo........",
    "...oOOoo.......",
    "...oOooou......",
    ".kkkuuuukkkkk..",
    ".kwwwwwwwwwwk..",
    ".kmmmmmmmmmmk..",
    "..kmmttttmmk...",
    "...kkkkkkkk....",
    "...............",
]
OUCH = [
    "...............",
    ".kk.......kkk..",
    "..kkk...kkk....",
    ".kk.......kkk..",
    "....ooo........",
    "...oOOoo.......",
    "r..oOooou..rr..",
    "....uuuu.......",
    "...kkkkkkkk....",
    "..kwwwkwwwwk...",
    "..kmmttttmmk...",
    "...kkkkkkkk....",
    "...............",
]
GOB_C = {"k": INK, "w": WHITE, "o": ROSE[2], "O": P["glow"][0], "u": ROSE[1], "r": ROSE[2], "m": RED[0], "t": ROSE[1]}


def goblin_head(a: Art, x: float, y: float, rows: Sequence[str] = GRIN, wind: float = 0) -> None:
    """x, y는 얼굴 중심. wind는 머리카락이 쏠리는 정도"""
    w = wind
    tuft = [
        ((x - 4, y - 3), (x - 10 + w, y - 5)), ((x - 3, y - 5), (x - 6 + w, y - 8.6)), ((x + 1, y - 4), (x + 0.6 + w, y - 9.4)),
        ((x + 4, y - 4), (x + 7 + w, y - 9)), ((x + 6, y - 3), (x + 12 + w, y - 6)), ((x + 7, y), (x + 13 + w, y)),
        ((x + 6, y + 3), (x + 12 + w, y + 5.4)), ((x + 5, y + 4), (x + 8 + w * 0.6, y + 9)),
    ]
    for p, q in tuft:
        a.limb([p, ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2 - 0.6), q], [3.2, 2.2, 0.5], MANE)
    a.ell(x + 1.6, y - 0.2, 7.8, 6.6, MANE)
    # 턱수염
    for q in ((x - 5, y + 7.6), (x - 1, y + 9), (x + 3, y + 8)):
        a.limb([(x - 0.6, y + 6), q], [3, 0.5], MANE)
    a.ell(x - 1.2, y + 1.4, 7, 6.2, FLESH, bias=0.2)
    a.ell(x + 6, y + 1.6, 1.8, 2.1, FLESH[:3], sep=HAIR[0], full=True)
    face(a, x - 1, y + 2, rows, GOB_C)
    # 이마로 내려온 앞머리
    for p, q in (((x - 5, y - 5), (x - 7, y - 3.6)), ((x - 2, y - 6), (x - 2.4, y - 3.6)), ((x + 2, y - 6), (x + 1.4, y - 3.6)), ((x + 5, y - 5), (x + 6, y - 2.6))):
        a.limb([p, q], [2, 0.5], MANE)


def fist(a: Art, x: float, y: float) -> None:
    a.ell(x, y, 2.5, 2.3, FLESH, sep=INK, full=True, bias=0.1)
    a.px([(x - 0.6, y + 0.6), (x + 1, y + 0.6)], SKIN[1])


def sleeve(a: Art, p: Sequence[Pt], r: Sequence[float], far: bool = False) -> None:
    m = a.limb(p, r, JEO[:3] if far else JEO, sep=INK, full=True)
    if not far:
        # 팔꿈치에 덧댄 천
        x, y = p[1]
        a._put(m & (abs(a.xx - x) <= 1.2) & (abs(a.yy - y) <= 1.2), (a.xx < x).astype(int), [PAPER[0], PAPER[1]])


def big_leg(a: Art, hip: Pt, knee: Pt, ankle: Pt, tilt: float = 0) -> None:
    """바지를 걷어 올린 굵은 외다리 하나. tilt는 발이 도는 각도"""
    ax, ay = ankle
    ux, uy = knee[0] - hip[0], knee[1] - hip[1]
    n = math.hypot(ux, uy)
    ux, uy = ux / n, uy / n

    def at(s: float, t: float) -> Pt:
        """무릎이 원점. s는 옆, t는 다리 방향"""
        return (knee[0] + ux * t - uy * s, knee[1] + uy * t + ux * s)

    vx, vy = ax - knee[0], ay - knee[1]
    calf = (knee[0] + vx * 0.5 + 0.9, knee[1] + vy * 0.5)
    a.limb([knee, calf, ankle], [4.6, 4.7, 3.3], FLESH, sep=INK, bias=0.08)
    # 정강이 털
    for k, s in ((0.45, -2.6), (0.6, 0.4), (0.8, -1.4), (0.5, 2.4)):
        x, y = knee[0] + vx * k + s, knee[1] + vy * k
        a.px([(x, y), (x + 0.4, y + 1)], SKIN[0])
    c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))

    def toe(dx: float, dy: float) -> Pt:
        return (ax + dx * c - dy * s, ay + dx * s + dy * c)

    a.limb([toe(2, 1.4), toe(-3, 1.6), toe(-7, 2)], [2.6, 2.3, 1.9], FLESH, sep=SKIN[0], bias=0.1)
    a.px([toe(-7.4, 3.2), toe(-5.4, 3.2)], SKIN[0])
    # 무릎 위에서 해진 바짓단
    cut = a.poly_mask([at(-9, 1), at(-5, -0.4), at(-3, 2), at(0, 0.4), at(2.4, 2.4), at(5, 0), at(9, 1), at(9, -30), at(-9, -30)])
    m = a.limb([hip, ((hip[0] + knee[0]) / 2, (hip[1] + knee[1]) / 2), knee], [6.6, 6.4, 6], PANTS, sep=INK, clip=cut)
    a.line([at(-3, -5), at(-3.6, -1)], PANTS[1], m)
    a.line([at(2.6, -3), at(2, 0)], PANTS[1], m)


def torso(a: Art, x: float, y: float, lean: float = 0) -> None:
    """x, y는 허리"""
    # 밑단은 해져서 들쭉날쭉하다
    hem = [(x + 9 - i * 2.2, y + (6.6 if i % 2 else 4.6)) for i in range(9)]
    clip = a.poly_mask([(x - lean - 14, y - 20), (x - lean + 14, y - 20), *hem])
    m = a.limb([(x - lean, y - 8), (x, y)], [6.8, 6.8], JEO, sep=INK, bias=0.12, clip=clip)
    # 깃과 앞섶
    a.line([(x - lean - 5, y - 13), (x - 1, y - 6), (x - 3, y + 1)], IV[2], m)
    a.line([(x - lean + 3, y - 13), (x - 1, y - 6)], IV[1], m)
    # 기운 자리와 해진 단
    a.poly([(x + 1, y - 3), (x + 4, y - 4), (x + 4, y - 1), (x + 1, y)], PAPER[1])
    r = a.limb([(x - 6.4, y + 2), (x, y + 3), (x + 6.4, y + 2)], [1.4, 1.5, 1.4], ROPE, sep=INK, full=True)
    paint(a, r & ((a.xx + a.yy) % 3 == 0), DIRT[2])


def onefoot(f: int) -> Art:
    a = Art(48, 48)
    if f in (0, 1):
        b = f
        club(a, (31, 27 + b), (41.4, 8 + b))
        sleeve(a, [(16, 19 + b), (11, 22 + b), (10.6, 25 + b)], [2.8, 2.6, 2.4], True)
        big_leg(a, (23.4, 25 + b), (23.6, 31 + b), (24, 39.8))
        torso(a, 23, 22 + b)
        goblin_head(a, 21, 10.4 + b)
        fist(a, 10.4, 27 + b)
        sleeve(a, [(28, 18 + b), (33, 22.6 + b), (32, 25 + b)], [3, 3, 2.6])
        fist(a, 31, 25 + b)
    elif f == 2:
        # 무릎을 앞으로 깊이 접어 엉덩이, 무릎, 발이 지그재그가 된다
        club(a, (34, 24), (42, 7))
        thigh = [(31, 31), (24, 30.4), (16.4, 30.4)], [6, 5.4, 4.6]
        a.limb(*thigh, PANTS)
        a.limb([(15.6, 32), (20.6, 35.4), (26, 38.6)], [3.6, 3.7, 2.8], FLESH, sep=INK, full=True)
        a.px([(18, 36), (20, 37), (21, 35), (23, 38)], SKIN[0])
        a.limb([(27, 41.2), (22, 41.4), (17.6, 41.8)], [2.5, 2.3, 1.9], FLESH, sep=SKIN[0], full=True, bias=0.1)
        a.px([(17, 43), (19, 43)], SKIN[0])
        # 무릎을 덮은 바짓단
        a.limb(*thigh, PANTS, sep=INK, clip=a.poly_mask([(8, 33), (13, 31), (15, 33), (18, 31), (20, 34), (23, 32), (26, 36), (44, 40), (44, 20), (8, 20)]))
        torso(a, 29, 26, 3)
        goblin_head(a, 20, 14.4, GRIN, 2)
        sleeve(a, [(32, 21), (37, 25), (36, 24)], [3, 3, 2.6])
        fist(a, 34.6, 23)
        sleeve(a, [(23, 23), (17, 26), (13.6, 25)], [2.8, 2.6, 2.4])
        fist(a, 11, 25)
    elif f == 3:
        big_leg(a, (31, 24), (30, 31), (39.4, 33.6), -30)
        torso(a, 29, 21, 4)
        goblin_head(a, 22, 10.6, SHOUT, 3)
        club(a, (17, 23), (6.6, 36.6), 1.25)
        sleeve(a, [(30, 16), (24, 22), (20, 22)], [3.2, 3, 2.6])
        fist(a, 17, 22)
    else:
        club(a, (35.6, 30), (42, 11))
        sleeve(a, [(18, 19), (13, 19), (10, 16)], [2.8, 2.6, 2.4], True)
        big_leg(a, (26, 27), (27.6, 32), (22.4, 39.8))
        torso(a, 25.6, 23.4, -2)
        goblin_head(a, 25, 10.6, OUCH, -2)
        fist(a, 9, 14)
        sleeve(a, [(31, 19), (33, 23), (33.6, 27)], [3, 2.8, 2.4])
        fist(a, 35.4, 28.4)
    return a.outline()


# ---------------------------------------------------------------- 검사와 저장
MOBS: dict[str, Callable[[int], Art]] = {
    "pheasant": pheasant,
    "whitefox": whitefox,
    "dokbul": dokbul,
    "broom": broom,
    "onefoot": onefoot,
}
# 땅에서 떨어진 프레임과 그림 아래 끝의 허용 범위
AIR = {("pheasant", 3): (34, 44), **{("dokbul", i): (31, 39) for i in range(5)}, ("onefoot", 3): (38, 44)}


def check(name: str, im: Image.Image) -> None:
    assert im.size == (FW * 5, FH), f"{name}: 크기 {im.size}"
    assert not off_palette(im), f"{name}: 공용 색 밖 {off_palette(im)}"
    px = np.array(im)
    assert set(np.unique(px[:, :, 3])) <= {0, 255}, f"{name}: 반투명 픽셀"
    for f in range(5):
        c = px[:, f * FW : (f + 1) * FW]
        body = (c[:, :, 3] > 0) & ~(c == rgba(INK)).all(-1)
        cut = [k for k, e in (("위", body[0]), ("아래", body[-1]), ("왼쪽", body[:, 0]), ("오른쪽", body[:, -1])) if e.any()]
        assert not cut, f"{name} {f}번: {cut} 가장자리에서 잘림"
        low = int(np.nonzero(c[:, :, 3].any(1))[0][-1]) + 1
        lo, hi = AIR.get((name, f), (FOOT, FOOT))
        assert lo <= low <= hi, f"{name} {f}번: 아래 끝 {low}, 기대 {lo}~{hi}"


def main() -> None:
    done = {}
    for name, draw in MOBS.items():
        im = sheet([[draw(f).cv for f in range(5)]], FW, FH)
        check(name, im)
        done[name] = im
    for name, im in done.items():
        save(im, f"mob_{name}.png")


if __name__ == "__main__":
    main()
