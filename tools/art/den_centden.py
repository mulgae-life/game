"""곁 사냥터 지네 굴: 새끼지네, 노래기, 공벌레, 전갈과 왕 천 년 지네, 짚신 노리개.

실행: python3 tools/art/den_centden.py
결과: public/assets/mobs_centden.png/json(48x48, 다섯 칸씩 네 줄)
      public/assets/boss_centking.png/json(144x112, 여섯 칸씩 세 줄. 줄이 내려갈수록 마디가 떨어져 짧다)
몹의 칸은 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다.
"""
from __future__ import annotations

import math
from typing import Callable, Sequence

import numpy as np
from PIL import Image

from boss_kit import GROUND, Big
from boss_kit import check as check_king
from mob_kit import _L, WHITE, Art, Pt, Ramp, check as check_mobs, cloth, done as finish, face, paint, spline
from pix import INK, PAL, Cv, off_palette, save, sheet

P = PAL
IV, HAIR, DIRT, PAPER, LACQ = P["ivory"], P["hair"], P["dirt"], P["paper"], P["lacquer"]
RED, FIRE, FOX, ROSE, BRASS = P["red"], P["fire"], P["fox"], P["rose"], P["brass"]
LEAF, NIGHT, STEEL, BLUE = P["leaf"], P["night"], P["steel"], P["blue"]
TEAL, PURPLE = P["teal"], P["purple"]
GLOW = P["glow"][0]
FOOT = 45  # 몹의 발바닥 외곽선이 놓이는 줄

EYE = {"k": INK, "w": WHITE, "r": ROSE[1], "m": RED[0], "t": ROSE[2]}

Station = tuple[float, float, float, float]


# ---------------------------------------------------------------- 함께 쓰는 것
def done(a: Art) -> Art:
    """외곽선을 두르고 가장 낮은 점을 발바닥 줄에 맞춘다"""
    finish(a)
    low = int(np.nonzero(a._alpha().any(1))[0].max())
    a.cv = a.cv.shift(0, FOOT - low)
    return a


def walk(pts: Sequence[Pt], radii: Sequence[float], gap: float, start: float = 0) -> list[Station]:
    """머리 쪽에서 꼬리 쪽으로 start부터 gap마다 마디 하나. (x, y, 반지름, 꼬리로 향하는 각도)"""
    s = spline([(*p, r) for p, r in zip(pts, radii, strict=True)])
    d = np.gradient(s[:, :2], axis=0)
    out, acc = [], gap - start
    for i in range(len(s)):
        if i:
            acc += math.hypot(*(s[i, :2] - s[i - 1, :2]))
        if acc >= gap:
            acc -= gap
            out.append((float(s[i, 0]), float(s[i, 1]), float(s[i, 2]), math.degrees(math.atan2(d[i, 1], d[i, 0]))))
    return out


def under(s: Station, k: float, along_: float = 0) -> Pt:
    """마디 가운데에서 배 쪽으로 반지름의 k배, 꼬리 쪽으로 along_ px 옮긴 자리"""
    x, y, r, ang = s
    c, n = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    return (x - n * r * k + c * along_, y + c * r * k + n * along_)


def tube(
    a: Art, pts: Sequence[Pt], radii: Sequence[float], gap: float, back: Ramp, belly: Ramp | None = None, edge: str = INK,
    trim: str | None = None, cut: float = 0.35, bow: float = 1.6, bias: float = 0.08, swell: float = 0.0,
) -> tuple[np.ndarray, list[Station]]:
    """머리 쪽에서 꼬리 쪽으로 이어지는 마디 진 몸과 마디 가운데 자리.
    gap은 마디 길이, bow는 마디 골이 꼬리 쪽으로 휜 정도, swell은 마디마다 부푼 정도.
    belly를 주면 배 쪽 색이 달라지고, trim은 골 옆에 두르는 밝은 줄이다"""
    s = spline([(*a.at(*p), r) for p, r in zip(pts, radii, strict=True)])
    acc = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(s[:, :2], axis=0).T))])
    r = s[:, 2] * (1 - swell + swell * np.abs(np.sin(acc / gap * math.pi)))
    dx, dy = a.xx[..., None] - s[:, 0], a.yy[..., None] - s[:, 1]
    k = np.hypot(dx, dy) / r
    j = k.argmin(-1)
    kk = np.take_along_axis(k, j[..., None], -1)[..., 0]
    m = kk <= 1
    d = np.gradient(s[:, :2], axis=0)
    d /= np.hypot(d[:, 0], d[:, 1])[:, None]
    ox = np.take_along_axis(dx, j[..., None], -1)[..., 0] / r[j]
    oy = np.take_along_axis(dy, j[..., None], -1)[..., 0] / r[j]
    v = d[j, 0] * oy - d[j, 1] * ox  # -1이 등, 1이 배
    lum = ox * _L[0] + oy * _L[1] + np.sqrt(np.clip(1 - kk**2, 0, 1)) * _L[2]
    a._sep(m, INK, True)
    idx = a._tidy(m, a._tone(lum, len(back), bias))
    a._put(m, idx, back)
    low = m & (v > cut) if belly else np.zeros_like(m)
    if belly:
        a._put(low, a._tidy(low, a._tone(lum, len(belly), bias + 0.3)), belly)
    w = (acc[j] + bow * v**2) / gap
    seg = np.floor(w).astype(int)
    # 골은 이웃한 두 마디의 번호가 갈리는 자리. 멀리 떨어진 바퀴끼리 만나는 자리는 먹선으로 둔다
    seam, wall = np.zeros_like(m), np.zeros_like(m)
    for ax in (0, 1):
        o, om = np.roll(seg, 1, ax), np.roll(m, 1, ax)
        far = np.abs(np.roll(j, 1, ax) - j) > len(s) * 0.12
        seam |= m & om & (o != seg) & ~far
        wall |= m & om & far
    if trim:
        paint(a, m & ~seam & ~low & np.roll(seam, -1, 1) & (lum > 0.1), trim)
    paint(a, seam, edge)
    paint(a, wall, INK)
    out = []
    for c in np.arange(gap * 0.5, acc[-1], gap):
        n = min(len(s) - 1, int(np.searchsorted(acc, c)))
        out.append((float(s[n, 0]), float(s[n, 1]), float(s[n, 2]), math.degrees(math.atan2(d[n, 1], d[n, 0]))))
    return m, out


def sprite(a: Art, x: int, y: int, rows: Sequence[str], legend: dict[str, str]) -> None:
    a.cv.grid(x, y, rows, legend)


def drops(a: Art, pts: Sequence[tuple[int, int]], c: str = BLUE[3], lit: str = WHITE) -> None:
    for x, y in pts:
        sprite(a, x - 2, y - 3, ["..k..", ".kck.", "klcck", "klcck", ".kkk."], {"k": INK, "c": c, "l": lit})


def dash(a: Art, lines: Sequence[tuple[float, float, float, float]], c: str = IV[2]) -> None:
    for x0, y0, x1, y1 in lines:
        a.line([(x0, y0), (x1, y1)], c)


# ---------------------------------------------------------------- 새끼지네
CRIM = [RED[0], RED[1], RED[2], RED[3]]
AMB = [FOX[1], FOX[2], FOX[3]]
SHANK = [FOX[0], FOX[1], FOX[2]]
# 발마다 짝이 안 맞는 신
STRAW = [PAPER[0], PAPER[2], PAPER[3]]
STRAWS = [PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
SHOES = [STRAW, [BLUE[1], BLUE[3], BLUE[4]], [LEAF[1], LEAF[3], LEAF[4]], [IV[1], IV[3], WHITE], [PURPLE[1], PURPLE[3], PURPLE[4]]]

KID = [
    "...kk....kk...",
    ".kk........kk.",
    "..ww.....www..",
    ".wwww...wwwww.",
    ".kkww...kkwww.",
    ".kkww...kkwww.",
    "..ww.....www..",
    "r............r",
    "....kkkk......",
    "...k....k.....",
]
KID_SET = [
    "kk.........kk.",
    "..kkk...kkk...",
    ".wwwk...kwwww.",
    ".kkww...kkwww.",
    ".kkww...kkwww.",
    "..ww.....www..",
    "r.kkkkkkkk...r",
    "..kwkwwkwk....",
    "..kkkkkkkk....",
]
KID_YELL = [
    "kk.........kk.",
    "..kkk...kkk...",
    ".wwwk...kwwww.",
    ".kkww...kkwww.",
    "..ww.....www..",
    "r..kkkkkk....r",
    "..kwwwwwwk....",
    "..kmmmmmmk....",
    "...kmttmk.....",
    "....kkkk......",
]
KID_HURT = [
    ".kk.......kk..",
    "...kk...kk....",
    ".kk.......kk..",
    "..............",
    "r..kkkkkk....r",
    "..kmmmmmmk....",
    "..kmttttmk....",
    "...kttttk.....",
    "....kkkk......",
]


def shoe(a: Art, x: float, y: float, c: Ramp, ang: float = 0) -> None:
    """앞코가 왼쪽인 작은 신. (x, y)는 발목 아래"""
    a.pose(ang, (0, 0), (x, y))
    a.limb([(1.4, 0), (-2, 0.4)], [1.7, 1.4], c, sep=INK, full=True, bias=0.1)
    a.px([(0.6, -0.6), (1.6, -0.6)], INK)
    a.pose()


def shank(a: Art, hip: Pt, knee: Pt, foot: Pt, far: bool = False, r: float = 1.1) -> None:
    a.limb([hip, knee, foot], [r, r, r * 0.9], SHANK[:2] if far else SHANK, sep=INK, full=True)


def kid_feeler(a: Art, root: Pt, mid: Pt, tip: Pt, far: bool = False) -> None:
    a.limb([root, mid, tip], [0.8, 0.9, 1.3], [FOX[0], FOX[1]] if far else [FOX[1], FOX[2]], sep=INK, full=True)


def satchel(a: Art, x: float, y: float, ang: float) -> None:
    """등에 비껴 멘 책보"""
    a.pose(ang, (0, 0), (x, y))
    m = a.poly([(-5, -3), (5, -3), (5, 3), (-5, 3)], TEAL[2], sep=INK, full=True)
    paint(a, m & (a.yy > y + 1), TEAL[1])
    a.line([(-4, -3), (3, -3)], TEAL[3])
    a.line([(-1, -3), (-1, 3)], TEAL[0])
    a.pose()


def kid_head(a: Art, x: float, y: float, rows: Sequence[str], sway: float = 0) -> None:
    kid_feeler(a, (x + 2, y - 5), (x + 4, y - 11), (x + 10 + sway, y - 11 + sway * 0.5), True)
    kid_feeler(a, (x - 3, y - 5), (x - 5, y - 10), (x - 11 + sway, y - 8 + sway * 0.5))
    a.ell(x, y, 8.6, 7.6, CRIM, sep=INK, full=True, bias=0.16)
    face(a, x - 0.6, y + 0.8, rows, EYE)


def centling(f: int) -> Art:
    a = Art(48, 48)
    b = 1 if f == 1 else 0
    path, rr, head, rows = {
        0: ([(16, 20), (18, 27), (25, 32.6), (35, 33.4), (43, 28)], [4.2, 5, 5, 4.4, 2.4], (15.4, 15), KID),
        2: ([(24, 25), (28, 31), (30, 35), (38, 33), (42, 25)], [4.2, 5, 5, 4.4, 2.4], (22, 20.4), KID_SET),
        3: ([(29, 18), (31, 25), (30, 32), (35, 38), (43, 36)], [4.2, 5, 5, 4.4, 2.4], (28, 13), KID_YELL),
        4: ([(27, 22), (23, 29), (28, 35), (35, 34), (40, 38)], [4.2, 5, 5, 4.4, 2.4], (28, 16), KID_HURT),
    }[0 if f < 2 else f]
    path = [(x, y + b * (1 - i / 4)) for i, (x, y) in enumerate(path)]
    st = walk(path, rr, 4.6)
    # 꼬리 수염 두 가닥
    tx, ty, _, ta = st[-1]
    for k in (-26, 18):
        t = math.radians(ta + k)
        a.limb([(tx, ty), (tx + math.cos(t) * 5, ty + math.sin(t) * 5)], [1, 0.6], SHANK, sep=INK, full=True)
    if f < 2:
        for x in (22.6, 30, 37.4):
            shank(a, (x + 1.6, 35), (x + 1, 38), (x - 0.4, 40), True)
    elif f == 3:
        for i, q, w in ((1, (13, 11), 0), (3, (6, 24), 3)):
            shank(a, under(st[i], 0.4), ((q[0] + st[i][0]) / 2, q[1] + 4), q, True)
            shoe(a, q[0] - 1, q[1], SHOES[w], 62)
    elif f == 4:
        shank(a, under(st[1], 0.4), (17, 23), (13, 20), True)
        shank(a, under(st[4], 0.4), (24, 41), (19, 42), True)
    tube(a, path, rr, 4.6, CRIM, AMB, RED[0], None, 0.3, 0.8, 0.16)
    if f < 2:
        satchel(a, 27.6, 24.4 + b * 0.6, 34)
        for x, y, w in ((19, 34, 0), (26.6, 36, 1), (41.6, 33.4, 3)):
            shank(a, (x + 0.6, y), (x + 1.6, 38.6), (x, 41.4))
            shoe(a, x - 0.6, 42, SHOES[w])
        # 맨발 하나. 그 신은 손에 들었다
        shank(a, (34.6, 36), (35.6, 39), (34.6, 41.6), r=1.3)
        a.limb([(34.6, 42), (32.4, 42.8)], [1.3, 1.1], AMB, sep=INK, full=True)
        kid_head(a, head[0], head[1] + b, rows, b)
        shank(a, (18, 26 + b), (14, 30 + b), (10.6, 28 + b), r=1.3)
        shoe(a, 8.4, 25.6 + b, SHOES[2], 30)
    elif f == 2:
        satchel(a, 33, 25.6, 60)
        for x, w, hip in ((21.6, 0, (26, 35)), (29.6, 1, (31, 37)), (37.6, 3, (37, 36))):
            shank(a, hip, (x + 2, 39), (x, 41.4))
            shoe(a, x - 0.6, 42, SHOES[w])
        kid_head(a, *head, rows, 3)
        shank(a, (26, 30), (20, 33), (16.6, 30.4))
        shoe(a, 14.6, 29.6, SHOES[2], 40)
    elif f == 3:
        satchel(a, 38, 23, 84)
        shank(a, under(st[6], 0.5), (38, 41), (36, 42))
        shoe(a, 35, 42.4, SHOES[1])
        for i, q, w in ((2, (6.4, 17), 1), (4, (5.4, 31), 2), (5, (12, 38), 4)):
            shank(a, under(st[i], 0.4), ((q[0] + st[i][0]) / 2, q[1] + 1.6), q)
            shoe(a, q[0] - 1, q[1], SHOES[w], 66)
        kid_head(a, *head, rows, 4)
        dash(a, [(12, 6, 17, 7), (13, 22, 20, 22), (13, 28, 19, 28), (18, 35, 23, 34)], IV[3])
    else:
        satchel(a, 33, 25, 20)
        for i, q in ((3, (15, 34)), (5, (30, 42)), (6, (37, 43))):
            shank(a, under(st[i], 0.5), ((q[0] + st[i][0]) / 2 - 1, (q[1] + st[i][1]) / 2 + 2), q)
        kid_head(a, *head, rows, 5)
        # 신이 모두 벗겨져 날아간다
        for x, y, w, ang in ((6, 12, 0, 40), (7, 28, 1, -50), (43.6, 14, 2, 120), (10, 40, 3, 170)):
            shoe(a, x, y, SHOES[w], ang)
    done(a)
    if f < 2:
        drops(a, [(29, 15 + b)])
    return a


# ---------------------------------------------------------------- 노래기
PLUM = [PURPLE[1], PURPLE[1], PURPLE[2], PURPLE[3]]
WAFT = [LEAF[2], LEAF[4]]

STINK = [
    "...kk....kk...",
    ".kk........kk.",
    ".kkkkk..kkkkk.",
    ".wkkww..wkkww.",
    "..www....www..",
    ".............r",
    "..............",
    "..............",
    "..............",
    "..............",
    "..............",
    "..............",
    "..............",
]
STINK_PUFF = [
    "kk.........kk.",
    "..kk.....kk...",
    "....kk.kk.....",
    "..kk.....kk...",
    "kk...ttt...kk.",
    "rrr..trr..rrr.",
    "rrrr.kkk.rrrr.",
    "rrr..kkk..rrr.",
]
STINK_YELL = [
    "kk.........kk.",
    "..kkk...kkk...",
    ".wwwk...kwwww.",
    ".kkwwtt.kkwww.",
    "..ww.trr.www..",
    "r.kkkkkkkk...r",
    "..kwwwwwwk....",
    "..kmmttmmk....",
    "...kkkkkk.....",
]
STINK_DIZZY = [
    ".wwwww...wwwww..",
    "wwkkkww.wwkkkww.",
    "wkwwwkw.wkwwwkw.",
    "wkwkwkw.wkwkwkw.",
    "wkwkkww.wkwkkww.",
    "wwkwwwwtwwkwwww.",
    ".wwwwwttrwwwww..",
    "...kkkkkkk......",
    "...kmtttmk......",
    "....ktttk.......",
    ".....kkk........",
]


def pouch(a: Art, x: float, y: float, c: Ramp, ang: float = 0, k: float = 1) -> None:
    """향주머니. (x, y)는 매단 끈의 위쪽"""
    a.pose(ang, (0, 0), (x, y))
    a.limb([(0, 0), (0, 3 * k)], [0.6, 0.6], [BRASS[2]], sep=INK, full=True)
    a.ell(0, 6.6 * k, 3.5 * k, 3.2 * k, c, sep=INK, full=True, bias=0.1)
    a.limb([(-2 * k, 3.6 * k), (2 * k, 3.6 * k)], [1, 1], c[1:], sep=INK, full=True)
    a.px([(0, 6.6 * k), (0, 7.6 * k)], BRASS[3])
    a.pose()


POUCHES = [[RED[1], RED[2], RED[3]], [TEAL[1], TEAL[2], TEAL[3]], [BRASS[1], BRASS[2], BRASS[3]]]


def coil(a: Art, cx: float, cy: float, k: float = 1, turn: float = 0) -> None:
    """돌돌 말린 몸. 얼굴 뒤에서 시작해 한 바퀴 남짓 돌아 가운데에서 끝난다. turn은 돌아간 각도"""
    pts, rr = [], []
    for i in range(15):
        u = i / 14
        t = math.radians(172 + turn - u * 470)
        q = (10.6 - 9.4 * u**1.25) * k
        pts.append((cx + math.cos(t) * q, cy - math.sin(t) * q))
        rr.append((6.3 - 2.6 * u) * k)
    for deg in range(200, 345, 18):
        t = math.radians(deg)
        c, n = math.cos(t), -math.sin(t)
        q = 16.6 * k
        a.limb([(cx + c * (q - 3), cy + n * (q - 3)), (cx + c * q, cy + n * q)], [1.1, 1], SHANK, sep=INK, full=True)
    tube(a, pts, rr, 3.9 * k, PLUM, None, PURPLE[0], BRASS[2], bow=0.6, bias=0.16)


def plum_head(a: Art, x: float, y: float, rows: Sequence[str], k: float = 1, sway: float = 0) -> None:
    for dx, s, c in ((3, 1, FOX[:2]), (-3, -1, FOX[1:3])):
        a.limb([(x + dx, y - 5 * k), (x + dx + s * 2, y - 10 * k), (x + dx + s * 5 + sway, y - 11 * k)], [0.8, 0.8, 1.4], c, sep=INK, full=True)
    a.ell(x, y, 8.2 * k, 7.4 * k, [PURPLE[1], PURPLE[2], PURPLE[3], PURPLE[4]], sep=INK, full=True, bias=0.0)
    face(a, x - 0.6, y + 0.4, rows, EYE)


def pinch(a: Art, x: float, y: float, root: Pt) -> None:
    """주먹코를 아래에서 꼭 집은 앞발. (x, y)는 코 가운데.
    코가 붉으면 발가락과 이어져 부리로, 입 자리까지 내려오면 혀로 보인다"""
    a.limb([root, (x + 5, y + 13), (x, y + 9)], [1.5, 1.6, 1.6], SHANK, sep=INK, full=True)
    a.ell(x, y, 3.9, 3.5, ROSE, sep=INK, full=True, bias=0.06)
    a.px([(x - 2, y - 1), (x - 1, y - 2)], WHITE)
    a.ell(x, y + 7.4, 3, 2.2, AMB, sep=INK, full=True)
    for k in (-1, 1):
        a.limb([(x + k * 1.8, y + 6.6), (x + k * 3, y + 2.2)], [1.2, 1.2], AMB, sep=INK, full=True)
    a.px([(x, y + 6), (x, y + 7)], INK)


def waft(a: Art, spots: Sequence[tuple[int, int, int]]) -> None:
    """고약한 냄새"""
    for x, y, i in spots:
        g = [["..gg", ".gG.", "gG..", ".Gg.", "..Gg", "..gG", ".gG.", "gG.."], [".gG", "gG.", ".Gg", ".gG", "gG."]][i]
        sprite(a, x, y, g, {"g": WAFT[0], "G": WAFT[1]})


def millipede(f: int) -> Art:
    a = Art(48, 48)
    b = 1 if f == 1 else 0
    if f in (0, 1):
        coil(a, 28, 27 + b * 0.5, 1)
        for x, y, i, ang in ((42, 21, 1, -10), (36, 14, 0, -4), (28.6, 13, 2, 6)):
            pouch(a, x, y + b, POUCHES[i], ang)
        plum_head(a, 14, 26 + b, STINK)
        pinch(a, 10, 29 + b, (21, 38 + b))
    elif f == 2:
        # 온몸을 부풀려 부르르 떤다
        coil(a, 27, 25, 1.1)
        for x, y, i, ang in ((43, 16, 1, 0), (36, 9, 0, -14), (26, 9, 2, 14)):
            pouch(a, x - 1, y, POUCHES[i], ang)
        plum_head(a, 14, 26, STINK_PUFF, 1.14, 1)
    elif f == 3:
        # 말린 몸이 풀리며 향주머니를 내던진다
        path, rr = [(20, 17), (27, 21), (31, 29), (28, 37), (35, 40), (43, 36), (41, 29)], [5.4, 6, 6, 5.4, 4.6, 3.4, 2]
        for q in walk(path, rr, 4.4)[2:-2]:
            a.limb([under(q, 0.8), under(q, 1.45)], [1, 0.9], SHANK, sep=INK, full=True)
        tube(a, path, rr, 4, PLUM, None, PURPLE[0], BRASS[2], bow=0.6, bias=0.16)
        pouch(a, 37, 25, POUCHES[1], -20)
        pouch(a, 33, 16, POUCHES[2], -30)
        plum_head(a, 20, 15, STINK_YELL, 1, 3)
        a.limb([(24, 26), (17, 28), (12, 24)], [1.6, 1.5, 1.7], SHANK, sep=INK, full=True)
    else:
        coil(a, 27, 27, 1, 40)
        plum_head(a, 15, 27, STINK_DIZZY, 1.08, 4)
        a.limb([(21, 37), (14, 38), (8, 42)], [1.4, 1.3, 1.5], SHANK, sep=INK, full=True)
        pouch(a, 36, 13, POUCHES[0], 150, 0.9)
        pouch(a, 43, 20, POUCHES[1], 110, 0.9)
    done(a)
    if f < 2:
        waft(a, [(2 + b, 7, 0), (18, 4 + b, 1), (43, 5 - b, 0)])
    elif f == 2:
        dash(a, [(2, 13, 4, 10), (6, 8, 8, 6), (41, 6, 43, 8), (45, 10, 46, 12)], IV[3])
    elif f == 3:
        p = Art(48, 48)
        for x, y, r in ((7, 30, 4.6), (12, 36, 4), (4.6, 37, 3.4), (11, 42, 2.6)):
            p.ell(x, y, r, r * 0.9, [LEAF[2], LEAF[3], LEAF[4]], sep=LEAF[1], full=True, bias=0.15)
        pouch(p, 12, 22, POUCHES[0], 60, 1.1)
        p.cv.outline()
        a.cv.paste(p.cv, 0, 0)
    else:
        waft(a, [(4, 6, 1), (22, 4, 1)])
    return a


# ---------------------------------------------------------------- 공벌레
MAIL = [NIGHT[2], STEEL[1], STEEL[2], STEEL[3], STEEL[4]]
GUT = [DIRT[2], DIRT[3], DIRT[4], DIRT[5]]
SKIN = [DIRT[2], DIRT[4], DIRT[5], PAPER[3]]
SLATE = [NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4]]
BUG_C = {**EYE, "h": IV[2], "H": WHITE}

CHIEF = [
    "kkk.....kkkk.",
    "..kkk..kkk...",
    ".wwkk..kkwww.",
    ".kkww...kkww.",
    "..ww.....ww..",
    "..HHh..Hhh...",
    "HHHHhHHHhhhh.",
    "HH...kk..hhh.",
    "H..........h.",
]
CHIEF_HURT = [
    "kk.......kk..",
    "..kk...kk....",
    "kk.......kk..",
    ".............",
    ".HHHkkkkhhh..",
    "HHHkmmmmkhhh.",
    "HH.kmttmk.hh.",
    "....kkkk.....",
]


def tassel(a: Art, pts: Sequence[Pt]) -> None:
    """투구의 붉은 술"""
    a.limb(pts, [1.2, 2.3, 2.2, 0.8][: len(pts)], [RED[0], RED[1], RED[2], RED[3]], sep=INK, full=True, bias=0.1)


def helm(a: Art, x: float, y: float, rot: float = 0, tail: Sequence[Pt] = ((0, -8.6), (4, -12), (9, -10), (12, -5))) -> None:
    """놋쇠 테를 두른 투구. (x, y)는 챙 가운데"""
    a.pose(rot, (0, 0), (x, y))
    tassel(a, tail)
    a.limb([(0, -6), (0, -9.6)], [1.1, 0.8], BRASS[1:], sep=INK, full=True)
    m = a.ell(0, 0, 8.4, 7.4, MAIL[1:], sep=INK, full=True, clip=a.poly_mask([(-10, -9), (10, -9), (10, 0.4), (-10, 0.4)]))
    a.line([(0, -7), (0, 0)], BRASS[2], m)
    a.line([(1, -7), (1, 0)], BRASS[1], m)
    a.limb([(-8.6, 0.6), (8.6, 0.6)], [1.3, 1.3], BRASS[1:], sep=INK, full=True)
    a.pose()


def lames(a: Art, rows: Sequence[tuple[float, float, float, float]], rot: float = 0) -> None:
    """겹겹이 덮은 등딱지. (가운데 x, y, 가로, 세로)를 아래 단부터 쌓는다"""
    for x, y, rx, ry in rows:
        m = a.ell(x, y, rx, ry, MAIL, rot=rot, sep=INK, full=True, bias=-0.02)
        below = m & ~np.roll(m, -1, 0)
        paint(a, below, BRASS[1])
        paint(a, below & (a.xx < x + rx * 0.3), BRASS[2])


def bug_leg(a: Art, pts: Sequence[Pt], far: bool = False, r: float = 1.6) -> None:
    a.limb(pts, [r] * len(pts), SLATE[:2] if far else SLATE, sep=INK, full=True)


def ball(a: Art, x: float, y: float, r: float, turn: float) -> None:
    """완전히 말린 공. 갑옷 단이 한 점에서 부챗살처럼 퍼진다"""
    m = a.ell(x, y, r, r, MAIL, sep=INK, full=True)
    t = math.radians(turn)
    hx, hy = x + math.cos(t) * r * 0.55, y + math.sin(t) * r * 0.55
    dx, dy = a.xx - hx, a.yy - hy
    d = np.hypot(dx, dy)
    # 경첩에서 멀어질수록 살짝 휘는 단
    th = np.degrees(np.arctan2(dy, dx)) - turn + d * 1.4
    w = (th % 360) / 30
    near = np.abs(w - np.round(w)) * 30 * math.pi / 180 * d
    seam = m & (near < 0.75) & (d > 3)
    paint(a, seam, INK)
    lit = m & ~seam & (np.roll(seam, 1, 0) | np.roll(seam, 1, 1))
    paint(a, lit, BRASS[1])
    paint(a, lit & ((a.xx - x) + (a.yy - y) < 2), BRASS[2])
    a.ell(hx, hy, 3.6, 3.6, BRASS[1:], sep=INK, full=True, clip=m)


def pillbug(f: int) -> Art:
    a = Art(48, 48)
    b = 1 if f == 1 else 0
    if f in (0, 1):
        bug_leg(a, [(24, 38), (24, 42), (21, 43)], True, 1.9)
        bug_leg(a, [(33, 38), (34, 42), (31, 43)], False, 1.9)
        lames(a, [(29, 38 + b * 0.3, 9, 4.6), (30.6, 34.6 + b * 0.4, 11.4, 5), (31.4, 30.6 + b * 0.6, 12.8, 5.4), (31, 26.6 + b * 0.8, 12.6, 5.4), (29.6, 22.8 + b, 11, 5), (27, 19.6 + b, 8, 4.4)])
        m = a.ell(19.6, 33 + b * 0.6, 8, 8.4, GUT, rot=-8, sep=INK, full=True)
        for y0 in (31, 35, 39):
            a.line([(11, y0 + b), (19, y0 + 1.4 + b), (28, y0 - 1 + b)], DIRT[1], m)
        bug_leg(a, [(18, 40), (18, 42), (15, 43)], False, 1.9)
        a.ell(17, 23 + b, 8.2, 7.4, SKIN, sep=INK, full=True, bias=0.16)
        face(a, 15.6, 25.4 + b, CHIEF, BUG_C)
        helm(a, 17.4, 15.6 + b, 4)
        # 양쪽 허리에 얹은 앞발
        bug_leg(a, [(26, 31 + b), (30, 35.4 + b), (24.6, 37.6 + b)])
        bug_leg(a, [(13, 33 + b), (8, 35.6 + b), (12.4, 38.4 + b)])
    elif f == 2:
        tassel(a, [(30, 19), (34, 13), (40, 14), (43, 20)])
        ball(a, 24, 29, 14.6, 60)
        a.limb([(19, 19), (22, 17.4)], [0.9, 0.9], [WHITE])
        # 틈으로 내다보는 눈
        a.ell(14.6, 28, 5.4, 3, [INK], rot=-8)
        a.grid(11, 27, ["ww..ww.", "wk..wkw", ".w...w."], {"w": WHITE, "k": INK})
    elif f == 3:
        tassel(a, [(24, 14), (31, 9), (37, 11), (41, 9)])
        ball(a, 18, 28, 14.6, 40)
        a.limb([(11, 19), (14, 17)], [0.9, 0.9], [WHITE])
        dash(a, [(35, 20, 44, 20), (36, 27, 46, 27), (35, 34, 42, 34)])
    else:
        # 벌렁 자빠져 다리를 버둥거린다
        for q in ([(28, 28), (27, 21), (31, 17)], [(36, 29), (39, 22), (43, 21)]):
            bug_leg(a, q, True, 1.4)
        lames(a, [(36, 35, 9, 7), (31, 36, 10, 7.6), (25, 36, 10, 7.8)])
        m = a.ell(29, 32, 13, 6, GUT, sep=INK, full=True)
        for x0 in (22, 27, 32, 37):
            a.line([(x0, 25), (x0 + 1.4, 32), (x0, 39)], DIRT[1], m)
        for q in ([(24, 30), (20, 23), (23, 17)], [(32, 30), (34, 23), (37, 15)], [(39, 32), (44, 29), (44, 34)]):
            bug_leg(a, q, False, 1.4)
        a.ell(13, 33, 8, 7.2, SKIN, sep=INK, full=True, bias=0.16)
        face(a, 12, 34, CHIEF_HURT, BUG_C)
        helm(a, 11, 18, -28)
    done(a)
    c = {"k": INK, "a": DIRT[5], "b": DIRT[3]}
    if f == 3:
        sprite(a, 34, 39, [".kkk..", "kaabk.", "kabbbk", ".kkkk."], c)
        sprite(a, 41, 36, [".kk.", "kabk", ".kk."], c)
        for x0, y0, x1, y1 in ((1, 14, 3, 16), (1, 27, 2, 27), (1, 41, 3, 39)):
            a.line([(x0, y0), (x1, y1)], BRASS[3])
    elif f == 2:
        sprite(a, 3, 40, [".kk.", "kabk", ".kk."], c)
        sprite(a, 41, 40, [".kk.", "kabk", ".kk."], c)
    return a


# ---------------------------------------------------------------- 전갈
AMBER = [FOX[0], FOX[1], FOX[2], FOX[3]]
AMBER_FAR = [FOX[0], FOX[1], FOX[2]]
GOWN = [IV[0], IV[1], IV[2], IV[3]]
PIN = [STEEL[2], STEEL[3], WHITE]
DOC_C = {**EYE, "h": HAIR[1]}

DOC = [
    "...........kk..",
    "kkkk....kkkk...",
    "...............",
    "kkkkk..kkkkkk..",
    ".kkww...kkwww..",
    "..ww.....ww....",
    "...............",
    ".k........k....",
    "..kkkkkkkk.....",
    "....hhh........",
    "....hhh........",
    ".....h.........",
]
DOC_AIM = [
    "kk.........kkk.",
    "..kkk...kkk....",
    "..kww..........",
    ".wkkw..kkkkkk..",
    ".wkkw..........",
    "..ww...........",
    ".kkkkkkkkkk....",
    ".kwkwwkwwkk....",
    "..kkkkkkkk.....",
    "....hhh........",
    ".....h.........",
]
DOC_YELL = [
    "kk.........kk..",
    "..kkk...kkk....",
    ".wwwk...kwwww..",
    ".kkww...kkwww..",
    "..ww.....www...",
    "..kkkkkkkk.....",
    ".kwwwwwwwwk....",
    ".kmmmttmmmk....",
    "..kkkkkkkk.....",
    "....hhh........",
    ".....h.........",
]
DOC_HURT = [
    "kk........kk...",
    "..kk....kk.....",
    "kk........kk...",
    "...............",
    "r..kkkkkk...r..",
    "..kmmmmmmk.....",
    "..kmttttmk.....",
    "...kkttkk......",
    "....kttk.......",
    ".....kk........",
]


def sting(a: Art, pts: Sequence[Pt], tip: Pt, r: float = 3.6) -> None:
    """구슬을 꿴 듯한 꼬리와 긴 침. 뿌리에서 끝으로"""
    s = walk(pts, [r] * (len(pts) - 1) + [r * 0.86], r * 1.5)
    a.limb([pts[-1], tip], [1.5, 0.5], PIN, sep=INK, full=True)
    for x, y, q, _ in s:
        a.ell(x, y, q, q, AMBER, sep=INK, full=True, bias=0.06)
    x, y = pts[-1]
    a.ell(x, y, r * 1.12, r * 1.05, AMBER, sep=INK, full=True, bias=0.12)


def claw(a: Art, x: float, y: float, ang: float, far: bool = False, open_: float = 1) -> None:
    """집게발. (x, y)는 손목, ang은 집게가 향하는 쪽(왼쪽이 0)"""
    c = AMBER_FAR if far else AMBER
    a.pose(ang, (0, 0), (x, y))
    a.limb([(-3, 1.6), (-6.4, 2.6 * open_), (-9, 0.8 * open_)], [2, 1.7, 0.6], c, sep=INK, full=True)
    a.ell(-2.6, 0, 3.4, 3.2, c, sep=INK, full=True, bias=0.1)
    a.limb([(-3, -1.6), (-6.4, -2.8 * open_), (-9.4, -0.8 * open_)], [2, 1.8, 0.6], c, sep=INK, full=True)
    a.pose()


def needle_case(a: Art, x: float, y: float, ang: float) -> None:
    """침이 꽂힌 대나무 침통"""
    a.pose(ang, (0, 0), (x, y))
    for dx, h in ((-1.4, 7.4), (0.4, 9), (1.8, 7)):
        a.line([(dx, -3), (dx * 1.5, -h)], STEEL[4])
    a.limb([(0, -2.6), (0, 4)], [2.3, 2.3], [LEAF[2], LEAF[3], LEAF[4]], sep=INK, full=True)
    a.line([(-2, 1), (2, 1)], LEAF[1])
    a.pose()


def doc_head(a: Art, x: float, y: float, rows: Sequence[str], rot: float = 0, slip: float = 0) -> None:
    """망건을 두르고 정수리 껍데기가 상투처럼 솟은 머리. slip은 망건이 틀어진 각도"""
    a.pose(rot, (0, 0), (x, y))
    a.limb([(1.4, -7), (2, -10.4)], [1.8, 2.2], AMBER, sep=INK, full=True)
    m = a.ell(0, 0, 8.6, 7.8, AMBER, sep=INK, full=True, bias=0.16)
    a.pose(rot + slip, (0, 0), (x, y))
    band = m & a.poly_mask([(-10, -6.4), (10, -6.4), (10, -3.6), (-10, -3.6)])
    paint(a, band, HAIR[0])
    paint(a, band & ((a.xx + a.yy) % 2 == 0), HAIR[2])
    a.ell(-4.6, -5, 1.4, 1.4, [TEAL[2], TEAL[3]], sep=INK, full=True)
    a.pose()
    face(a, x - 0.8, y + 2.8, rows, DOC_C)


def gown(a: Art, hx: float, y: float, x: float, k: float = 0) -> np.ndarray:
    """의원 두루마기. hx는 목, x는 밑단 가운데, k는 밑단이 날리는 정도"""
    m = cloth(
        a,
        [(hx - 4, y), (hx - 6.4, y + 6), (x - 9, 42)],
        [(hx + 5, y), (hx + 8, y + 6), (x + 10 + k, 42)],
        GOWN, 4, 0.1, lambda u: 0.6 + 0.8 * math.sin(u * 9), sep=INK,
    )
    a.limb([(hx - 3, y), (hx + 0.6, y + 6), (hx + 1, y + 9)], [1.1, 1.1, 1], [HAIR[0], HAIR[1]], clip=m)
    a.limb([(hx + 4, y), (hx + 0.6, y + 6)], [1.1, 1.1], [HAIR[0], HAIR[1]], clip=m)
    return m


def doc_feet(a: Art, xs: Sequence[float]) -> None:
    for x in xs:
        a.limb([(x + 2, 42), (x - 2.6, 42.6)], [1.7, 1.4], AMBER, sep=INK, full=True)


def scorpion(f: int) -> Art:
    a = Art(48, 48)
    b = 1 if f == 1 else 0
    if f in (0, 1):
        sting(a, [(31, 37), (39, 34), (42, 26 + b), (40, 16 + b), (33, 9 + b)], (20, 4.6 + b), 3.4)
        claw(a, 25, 29 + b, 180, True)
        doc_feet(a, (20, 29))
        m = gown(a, 20, 26 + b, 24)
        a.limb([(12, 34.4 + b), (20, 36 + b), (30, 34 + b)], [1.2] * 3, TEAL[1:], clip=m)
        a.limb([(20, 36), (19, 40)], [1, 1.2], TEAL[1:], sep=IV[0], full=True)
        doc_head(a, 17.4, 20 + b, DOC)
        a.limb([(24, 29 + b), (25, 34 + b), (17, 34 + b)], [2.4, 2.8, 2.6], GOWN, sep=INK, full=True)
        claw(a, 14, 35 + b, 8)
        needle_case(a, 6.4, 32.6 + b, -10)
    elif f == 2:
        # 한쪽 눈을 감고 침 끝을 겨눈다
        sting(a, [(32, 39), (40, 36), (43, 28), (41, 18), (36, 10)], (26, 2), 3.4)
        doc_feet(a, (21, 31))
        m = gown(a, 23, 29, 26)
        a.limb([(14, 36), (22, 38), (33, 36)], [1.2] * 3, TEAL[1:], clip=m)
        doc_head(a, 21, 24, DOC_AIM, 4)
        a.limb([(27, 32), (24, 37), (16, 35)], [2.4, 2.8, 2.6], GOWN, sep=INK, full=True)
        claw(a, 14, 34, 40)
    elif f == 3:
        doc_feet(a, (22, 36))
        m = gown(a, 27, 26, 30)
        a.limb([(18, 35), (27, 36), (37, 34)], [1.2] * 3, TEAL[1:], clip=m)
        claw(a, 20, 33, -10, True)
        doc_head(a, 26, 21, DOC_YELL, -10)
        a.limb([(32, 29), (37, 30), (39, 25)], [2.4, 2.8, 2.6], GOWN, sep=INK, full=True)
        claw(a, 39, 25, 100)
        sting(a, [(37, 38), (43, 30), (42, 18), (34, 8), (22, 6), (12, 13)], (3.4, 32), 3.3)
    else:
        doc_feet(a, (20, 33))
        m = gown(a, 25, 27, 27)
        a.limb([(16, 35), (25, 37), (35, 35)], [1.2] * 3, TEAL[1:], clip=m)
        claw(a, 18, 32, 30, True)
        doc_head(a, 24, 23, DOC_HURT, 8, 14)
        a.limb([(30, 30), (35, 32), (35, 27)], [2.4, 2.8, 2.6], GOWN, sep=INK, full=True)
        claw(a, 34, 27, 110)
        # 제 침에 제가 찔린다
        sting(a, [(35, 39), (41, 34), (43, 24), (39.4, 12), (32, 5)], (23, 15), 3)
        needle_case(a, 9.4, 20.6, -60)
    done(a)
    if f == 2:
        sprite(a, 19, 1, ["..w..", "..w..", "wwyww", "..w..", "..w.."], {"w": WHITE, "y": BRASS[3]})
    elif f == 3:
        for x0, y0, x1, y1 in ((1, 38, 2, 37), (3, 39, 3, 42), (7, 37, 9, 39), (8, 32, 10, 31)):
            a.line([(x0, y0), (x1, y1)], BRASS[3])
    return a


# ================================================================ 천 년 지네
KW, KH = 144, 112
HIDE = [LACQ[0], RED[0], RED[1], RED[2], RED[3]]
HOT = [RED[0], RED[1], RED[2], RED[3], FOX[3]]  # 셋째 줄. 화가 나서 달아올랐다
GUTS = [FOX[0], FOX[1], FOX[2], FOX[3]]
REED = [PAPER[0], PAPER[1], PAPER[2], PAPER[3], GLOW]
TWINE = [PAPER[0], PAPER[2], PAPER[3]]
COLS = ("idle", "breathe", "ready", "strike", "cast", "hurt")

KING_C = {**EYE, "h": IV[2], "H": IV[3], "e": RED[1], "E": RED[2], "y": BRASS[3], "Y": BRASS[2], "f": FIRE[3]}
EYES = {
    "sly": [
        "..HHHHH.......HHHHHH..",
        ".HHhhhHHh...HHHhhhhHH.",
        ".h....hh.....hh.....h.",
        "..kkkkkk.....kkkkkkk..",
        ".kEEEEEEk...kEEEEEEEk.",
        ".kkkkkkkk...kkkkkkkkk.",
        ".kwkkwwwk...kwwkkwwwk.",
        "..kkkwwk.....kwkkwwk..",
        "....kk........kkkkk...",
        "rr..................rr",
    ],
    "sharp": [
        "HHH...............HHHH",
        ".HHHHh..........HHHHh.",
        "..hHHHHh......HHHHhh..",
        "....hHHHk...kHHHhk....",
        "..kkkkkhk...khkkkkkkk.",
        ".kwwkkkkk...kkkkkwwwk.",
        ".kwwkkwwk...kwkkwwwwk.",
        "..kwwwwk.....kwwwwwk..",
        "...kkkk.......kkkkk...",
        "rr..................rr",
    ],
    "glad": [
        "..HHHHH.......HHHHHH..",
        ".HHhhhHHh...HHHhhhhHH.",
        ".h....hh.....hh.....h.",
        "......................",
        "...kkkk.......kkkkk...",
        "..kkkkkk.....kkkkkkk..",
        ".kk....kk...kk.....kk.",
        ".k......k...k.......k.",
        "......................",
        "rrr................rrr",
    ],
    "sore": [
        ".....HHH.....HHHH.....",
        "..HHHHhh.....hhHHHHH..",
        ".HHhh...........hhHHH.",
        ".kk...............kkk.",
        "..kkkk.........kkkk...",
        "....kkkk.....kkkk.....",
        "..kkkk.........kkkk...",
        ".kk...............kkk.",
        "......................",
        "rr..................rr",
    ],
    "strain": [
        "....HHHH.....HHHHH....",
        ".HHHHhh.......hhHHHHH.",
        "HHhh.............hhHHH",
        "..kkkkk......kkkkkk...",
        ".kwwwwwk....kwwwwwwk..",
        ".kwkkwwk....kwwkkwwk..",
        ".kwkkwwk....kwwkkwwk..",
        "..kwwwk......kwwwwk...",
        "...kkk........kkkk....",
        "rr..................rr",
    ],
    "rage": [
        "HHH...............HHHH",
        "HHHHHh..........HHHHHH",
        "..hHHHHh......HHHHHh..",
        "....hHHHk...kHHHhk....",
        ".kkkkkkhk...khkkkkkkk.",
        ".kfffkkkk...kkkkfffwk.",
        ".kfwkkffk...kffkkwffk.",
        "..kffffk.....kfffffk..",
        "...kkkk.......kkkkk...",
        "......................",
    ],
}
MOUTHS = {
    "grin": ["k..............k", ".kkkkkkkkkkkkkk.", "..kwwkwwkyykwk..", "...kkkkkkkkkk..."],
    "set": [".kkkkkkkkkkkkkk.", "kwwkwwkwwkyykwwk", "kwwkwwkwwkyykwwk", ".kkkkkkkkkkkkkk."],
    "bite": [
        ".kkkkkkkkkkkkkk.",
        "kwwkwwkwwkyykwwk",
        "kmkkmkkmmkkmkkmk",
        "kmmmmmmmmmmmmmmk",
        "kmmmttttttttmmmk",
        ".kmttttttttttmk.",
        "..kwwkwwkwwkwk..",
        "...kkkkkkkkkk...",
    ],
    "laugh": [
        "kkkkkkkkkkkkkkkk",
        "kwwkwwkwwkyykwwk",
        ".kkkkkkkkkkkkkk.",
        ".kmmmttttttmmmk.",
        "..kmttttttttmk..",
        "...kkkkkkkkkk...",
    ],
    "wail": [
        "....kkkkkkk.....",
        "..kkmmmmmmmkk...",
        ".kmmmmmmmmmmmk..",
        ".kmmttttttttmk..",
        "..kttttttttkk...",
        "...kkkkkkkk.....",
    ],
}


def jipsin(a: Big, x: float, y: float, ang: float = 0, far: bool = False) -> None:
    """왕의 짚신. 앞코가 왼쪽이고 (x, y)는 발목 아래"""
    a.pose(ang, (0, 0), (x, y))
    c = [PAPER[0], PAPER[1]] if far else [PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
    m = a.limb([(2.4, 0), (-1, 0.4), (-3.4, 0.4)], [2.2, 2, 1.9], c, sep=INK, full=True, bias=0.06)
    a.px([(2, -1), (3, -1), (1, -1)], INK)
    a.line([(-1, -2), (-2, 2)], RED[1] if far else RED[2], m)
    a.line([(-3, -2), (-4, 2)], PAPER[0], m)
    a.pose()


STEP = 9.0  # 짚신 한 짝이 차지하는 폭


def gait(a: Big, path: Sequence[tuple[float, float, float]], x0: float, x1: float, far: bool, hop: Sequence[float] = (0, 0)) -> None:
    """x0에서 x1까지 땅을 딛는 다리와 짚신 한 줄. hop은 번갈아 드는 높이.
    마디마다 달면 굽은 데서 다리가 한 점에 엉키므로, 발을 고르게 놓고 그 위의 배에 잇는다"""
    s = spline(path)
    c = [FOX[0], FOX[0]] if far else GUTS[:3]
    for i in range(max(2, int((x1 - x0) / STEP) + 1)):
        fx = x0 + i * STEP
        hx = fx + 2
        near = np.abs(s[:, 0] - hx)
        j = np.nonzero(near <= max(0.8, near.min()))[0]
        j = j[s[j, 1].argmax()]
        hy = s[j, 1] + s[j, 2] * 0.55
        # 솟은 등 밑이 먼 다리로 메워지면 굽이가 보이지 않는다
        if far and hy < 88:
            continue
        lift = hop[i % 2]
        fy = GROUND - 3.4 - lift
        a.limb([(hx, hy), (hx + 1.6, (hy + fy) / 2 - lift * 0.4), (fx, fy - 1)], [1.9, 1.6, 1.4], c, sep=INK, full=True)
        jipsin(a, fx - 0.4, fy + 0.6, lift * 4, far)


def bundle(a: Big, s: Station, w: float, h: float, c: Ramp, up: float = 0, seed: int = 0, rot: float | None = None) -> None:
    """등에 진 보따리. s의 등 위에 얹고 끈으로 몸에 동여맨다"""
    bx, by = under(s, -0.86)
    ang = s[3] if rot is None else rot
    a.pose(ang, (0, 0), (bx, by - up))
    m = a.puff(a.shape([(-w, -1), (-w * 0.94, -h * 0.62), (-w * 0.4, -h), (w * 0.4, -h), (w * 0.94, -h * 0.62), (w, -1), (w * 0.5, 2), (-w * 0.5, 2)]), c, 7, sep=INK, full=True, bias=0.02)
    for q in ([(0, -h), (-w * 0.5, -h * 0.5), (-w * 0.6, 1)], [(0, -h), (w * 0.3, -h * 0.5), (w * 0.2, 1)], [(0, -h), (w * 0.7, -h * 0.6), (w * 0.86, -1)]):
        a.fold(q, m, c, 1.0)
    # 드문드문 놓인 무늬
    for i in range(5):
        x, y = -w * 0.7 + i * w * 0.36, -h * (0.3 + 0.34 * ((i + seed) % 2))
        a.px([(x, y), (x + 1, y)], c[-1])
    # 매듭 귀 두 쪽
    for k in (-1, 1):
        a.limb([(k, -h - 0.6), (k * 4.6, -h - 4.6), (k * 6.6, -h - 3)], [1.6, 2.2, 0.8], c[1:], sep=INK, full=True)
    a.ell(0, -h - 0.4, 2.2, 1.9, c[1:], sep=INK, full=True)
    a.pose()


def mat(a: Big, s: Station, ln: float, r: float, up: float = 0) -> None:
    """돌돌 만 멍석. 끝에 소용돌이가 보인다"""
    bx, by = under(s, -0.95)
    a.pose(s[3], (0, 0), (bx, by - up))
    m = a.limb([(-ln, -r), (ln, -r)], [r, r], REED[:4], sep=INK, full=True)
    for x in range(int(-ln), int(ln) + 1, 3):
        a.line([(x, -r * 2), (x, 0)], REED[1], m)
    for x in (-ln * 0.45, ln * 0.55):
        a.line([(x, -r * 2), (x, 0)], RED[1], m)
        a.line([(x + 1, -r * 2), (x + 1, 0)], RED[2], m)
    e = a.ell(-ln, -r, r * 0.8, r, REED[1:], sep=INK, full=True)
    a.ell(-ln, -r, r * 0.4, r * 0.55, [REED[0]], clip=e)
    a.ell(-ln, -r, r * 0.16, r * 0.24, [REED[3]], clip=e)
    a.pose()


def lantern(a: Big, tail: Station, sway: float = 0) -> None:
    """꼬리 끝에 매단 청사초롱. 밤길을 걷는 장사꾼의 등불이다. sway는 흔들린 폭"""
    x, y = tail[0], tail[1]
    a.limb([(x - 3, y + 3), (x + 1, y - 7), (x + 11, y - 9)], [1.2, 1.1, 1], DIRT[1:4], sep=INK, full=True)
    x, y = x + 9 + sway, y + 5
    a.line([(x - sway, y - 13), (x, y - 7)], BRASS[2])
    m = a.puff(a.shape([(x - 4, y - 6), (x + 4, y - 6), (x + 5, y), (x + 4, y + 6), (x - 4, y + 6), (x - 5, y)]), [FIRE[2], FIRE[3], FIRE[4]], 5, sep=INK, full=True, bias=0.24)
    top, low = m & (a.yy < y - 2), m & (a.yy > y + 3)
    paint(a, top, RED[2])
    paint(a, top & (a.xx < x - 1), RED[3])
    paint(a, low, BLUE[2])
    paint(a, low & (a.xx < x - 1), BLUE[3])
    for dy in (-7, 7):
        a.limb([(x - 2.4, y + dy), (x + 2.4, y + dy)], [1, 1], BRASS[1:], sep=INK, full=True)
    a.limb([(x, y + 9), (x - sway * 0.4, y + 12)], [0.8, 0.8], [RED[1], RED[2]], sep=INK, full=True)


def lash(a: Big, s: Station, c: Ramp = TWINE) -> None:
    """짐을 몸에 동여맨 끈"""
    a.limb([under(s, -0.95), under(s, 0, -1.6), under(s, 0.94)], [1, 1, 1], c, sep=INK, full=True)


def feeler(a: Big, pts: Sequence[Pt], far: bool = False) -> None:
    """마디 줄무늬가 있는 긴 더듬이"""
    rr = [1.8, 1.6, 1.5, 1.2, 0.8][: len(pts)]
    m = a.limb(pts, rr, [FOX[0], FOX[1]] if far else GUTS[:3], sep=INK, full=True)
    s = spline([(*a.at(*p), r) for p, r in zip(pts, rr)])
    acc = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(s[:, :2], axis=0).T))])
    j = np.hypot(a.xx[..., None] - s[:, 0], a.yy[..., None] - s[:, 1]).argmin(-1)
    paint(a, m & (acc[j] % 5 < 1.3), RED[0] if far else RED[1])


def satgat(a: Big, x: float, y: float, rot: float = 0, torn: bool = False) -> None:
    """삿갓. (x, y)는 챙 가운데"""
    a.pose(rot, (0, 0), (x, y))
    a.ell(0, 1, 24, 5, [DIRT[0], DIRT[1]], sep=INK, full=True)
    edge = [(-25, 2), (-13, -8), (-2, -17), (2, -17), (13, -8), (25, 2), (14, 4.4), (0, 5.2), (-14, 4.4)]
    if torn:
        edge = [(-25, 2), (-13, -8), (-2, -17), (2, -17), (13, -8), (25, 2), (19, 3), (15, -3), (11, 4.4), (0, 5), (-5, 0.6), (-9, 4.8), (-17, 4)]
    m = a.puff(a.shape(edge, False), REED, 11, sep=INK, full=True, bias=0.0)
    for i, e in enumerate((-21, -15, -9, -3, 3, 9, 15, 21)):
        a.tone(a.wedge([(0, -17), (e * 0.55, -7), (e, 5)], 0.3, 0.5) & m, REED, -1)
    for q in ([(-13, -5), (0, -2), (13, -5)], [(-7, -10.6), (0, -9), (7, -10.6)]):
        a.tone(a.wedge(q, 0.4, 0.4) & m, REED, -1)
    a.line([(-24, 2), (-14, 4)], REED[4], m)
    a.ell(0, -17, 2.6, 2, [RED[1], RED[2], RED[3]], sep=INK, full=True)
    if torn:
        for q in ([(15, -3), (17, 1)], [(-5, 0), (-6, 5)], [(11, 0), (12, 6)]):
            a.line(q, REED[3])
    a.pose()


def fang2(a: Big, pts: Sequence[Pt], r: float = 3.4) -> None:
    """입가의 독니. 끝이 검다"""
    m = a.limb(pts, [r, r * 0.95, r * 0.7, 0.6], GUTS, sep=INK, full=True, bias=0.08)
    ex, ey = a.at(*pts[-1])
    paint(a, m & (np.hypot(a.xx - ex, a.yy - ey) < 3.4), HAIR[1])


def whisker(a: Big, pts: Sequence[Pt]) -> None:
    a.limb(pts, [1.5, 1.2, 1, 0.5][: len(pts)], [IV[2], IV[3], WHITE], sep=INK, full=True)


def king_head(a: Big, x: float, y: float, mood: str, mouth: str, hide: Ramp, rot: float = 0, jaw: float = 0, sway: float = 0, hat: tuple[float, float, float] = (0, -13, 0), torn: bool = False) -> None:
    """머리. (x, y)는 가운데, jaw는 독니가 벌어진 정도, sway는 수염이 날리는 정도, hat은 삿갓의 (dx, dy, 기운 각도)"""
    a.pose(rot, (0, 0), (x, y))
    for px, k in ((-12, -1), (11, 1)):
        fang2(a, [(px, 5), (px + k * (3.4 + jaw), 11), (px + k * (0.6 + jaw), 17 + jaw * 0.4), (px - k * (6 - jaw * 0.8), 19 + jaw * 0.3)])
    m = a.puff(a.shape([(-9, -12), (0, -14), (9, -12), (15, -4), (15, 4), (10, 11), (0, 14), (-10, 11), (-16, 4), (-16, -4)]), hide, 12, sep=INK, full=True, bias=0.06)
    a.ell(-1.4, 9, 10.4, 5.4, GUTS[1:], clip=m, bias=0.14)
    face(a, -1.6, -0.6, EYES[mood], {**KING_C, "e": hide[1], "E": hide[2]})
    rows = MOUTHS[mouth]
    ax, ay = a.ip(-1.6, 6.6)
    a.cv.grid(ax - 8, ay, rows, KING_C)
    # 가는 수염. 코밑에서 갈라져 길게 늘어진다
    for k, q in ((1, [(1, 5), (8, 5), (15, 9 + sway * 0.4), (18 + sway, 19 - abs(sway) * 0.8)]), (-1, [(-4, 5), (-11, 5), (-19, 9 - sway * 0.2), (-22 + sway, 19 - abs(sway) * 0.4)])):
        whisker(a, q)
    a.pose()
    satgat(a, x + hat[0], y + hat[1], rot + hat[2], torn)


def arm(a: Big, pts: Sequence[Pt], far: bool = False, r: float = 2.3) -> None:
    """윗몸의 앞다리. 끝은 둥근 손이다"""
    c = GUTS[:2] if far else GUTS
    a.limb(pts, [r * 1.1, r, r * 0.9][: len(pts)], c, sep=INK, full=True)
    a.ell(*pts[-1], r + 0.9, r + 0.7, c, sep=INK, full=True, bias=0.1)


def staff(a: Big, top: Pt, low: Pt) -> None:
    """작대기. 끝에 쇠를 박고 엽전 꾸러미를 매달았다"""
    a.limb([top, low], [1.5, 1.4], DIRT[1:4], sep=INK, full=True)
    n = math.hypot(low[0] - top[0], low[1] - top[1])
    ux, uy = (low[0] - top[0]) / n, (low[1] - top[1]) / n
    a.limb([(low[0] - ux * 5, low[1] - uy * 5), low], [1.8, 1.2], STEEL[1:4], sep=INK, full=True)
    a.ell(top[0], top[1], 2.4, 2.2, DIRT[1:4], sep=INK, full=True)


def coins(a: Big, x: float, y: float, n: int = 4, dx: float = 0.4) -> None:
    """꿰어 늘어뜨린 엽전"""
    a.line([(x, y - 3), (x + dx * n, y + n * 3.6)], RED[2])
    for i in range(n):
        a.ell(x + dx * i, y + i * 3.6, 3, 2.5, BRASS[1:], sep=INK, full=True)
        a.px([(x + dx * i, y + i * 3.6)], INK)


def abacus(a: Big, x: int, y: int) -> None:
    """주판. (x, y)는 왼쪽 위"""
    rows = [
        "kkkkkkkkkkkkkkkkkkk",
        "kLLLLLLLLLLLLLLLLLk",
        "kLyyDDDDyyDyyDDDDMk",
        "kLYYDyyDYYDYYDyyDMk",
        "kLDDDYYDDDDDDDYYDMk",
        "kLLLLLLLLLLLLLLLLMk",
        "kLyyDDDDyyDDDDyyDMk",
        "kLYYDyyDYYDyyDYYDMk",
        "kLDDDYYDDDDYYDDDDMk",
        "kLyyDyyDDDDyyDyyDMk",
        "kLYYDYYDyyDYYDYYDMk",
        "kLDDDDDDYYDDDDDDDMk",
        "kMMMMMMMMMMMMMMMMMk",
        "kkkkkkkkkkkkkkkkkkk",
    ]
    sprite(a, x, y, rows, {"k": INK, "L": DIRT[4], "M": DIRT[2], "D": DIRT[0], "y": BRASS[3], "Y": BRASS[1]})


def scarf(a: Big, s: Station, sway: float = 0) -> None:
    """목에 두른 쪽빛 수건. 흰 천은 수염과 한 덩어리로 보인다"""
    x, y, r, _ = s
    a.limb([(x + 3, y + 1), (x + 8 + sway, y + 6), (x + 10 + sway * 2, y + 13 - abs(sway))], [2.4, 2.8, 2.2], BLUE[1:4], sep=INK, full=True)
    a.limb([(x - r, y - 1), (x - 2, y + 3), (x + r, y - 1)], [2.6, 3.2, 2.6], BLUE[1:4], sep=INK, full=True, bias=0.1)


def puffs(a: Big, spots: Sequence[tuple[float, float, float]], c: Ramp = REED[:4]) -> None:
    """세 덩이가 뭉친 구름. (x, 밑면 y, 크기). 따로 그려 얹어 몸의 외곽선과 섞이지 않게 한다"""
    for x, y, r in spots:
        b = Big(a.w, a.h)
        flat = b.yy <= y
        for dx, dy, k in ((-1.2, -0.45, 0.72), (1.25, -0.4, 0.66), (0, -0.85, 1)):
            b.ell(x + dx * r, y + dy * r, r * k, r * k, c, sep=c[0], full=True, bias=0.14, clip=flat)
        b.outline()
        a.cv.paste(b.cv, 0, 0)


def pebbles(a: Big, spots: Sequence[tuple[int, int]]) -> None:
    for x, y in spots:
        sprite(a, x, y, [".kk.", "kabk", ".kk."], {"k": INK, "a": PAPER[3], "b": PAPER[1]})


# 윗몸이 지나는 자리. 목에서 땅에 닿는 데까지
UPPER = {
    "idle": [(38, 50, 9.6), (36, 61, 10.6), (40, 74, 11), (50, 86, 10.6)],
    "ready": [(56, 52, 9.6), (57, 63, 10.6), (49, 74, 11), (52, 87, 10.8)],
    "strike": [(35, 72, 9.6), (45, 60, 10.6), (56, 65, 11), (60, 82, 10.6)],
    "cast": [(41, 48, 9.6), (37, 60, 10.6), (41, 73, 11), (51, 86, 10.6)],
    "hurt": [(50, 53, 9.6), (44, 63, 10.6), (43, 75, 11), (52, 87, 10.6)],
}
# 아랫몸. 줄마다 남은 마디만큼 짧다
LOWER = [
    [(63, 88, 10.2), (75, 79, 9.8), (86, 71, 9.4), (98, 76, 9), (107, 87, 8.6), (117, 88, 7.6), (124, 79, 6), (125, 69, 4)],
    [(63, 88, 10.2), (75, 80, 9.6), (87, 79, 9), (96, 90, 8.6)],
    [(61, 91, 10), (72, 94, 9)],
]
HEADS = {  # (x, y, 기울기)
    "idle": (35, 38, 0), "breathe": (35, 39, 0), "ready": (52, 39, 8), "strike": (27, 78, -16), "cast": (38, 36, -5), "hurt": (52, 41, 18),
}
MOODS = [
    {"idle": ("sly", "grin"), "ready": ("sharp", "set"), "strike": ("sharp", "bite"), "cast": ("glad", "laugh"), "hurt": ("sore", "wail")},
    {"idle": ("strain", "grin"), "ready": ("sharp", "set"), "strike": ("sharp", "bite"), "cast": ("strain", "laugh"), "hurt": ("sore", "wail")},
    {"idle": ("rage", "set"), "ready": ("rage", "set"), "strike": ("rage", "bite"), "cast": ("rage", "laugh"), "hurt": ("sore", "wail")},
]
# 더듬이가 휘는 길. 머리 가운데에서 잰 (먼 쪽, 가까운 쪽)
FEELERS = {
    "idle": ([(9, -18), (22, -30), (42, -31), (58, -20)], [(-9, -18), (-16, -30), (-26, -30), (-31, -19)]),
    "ready": ([(7, -18), (17, -34), (30, -37), (44, -36)], [(-8, -18), (-15, -27), (-28, -30), (-42, -27)]),
    "strike": ([(9, -18), (24, -30), (42, -42), (62, -45)], [(-3, -19), (4, -36), (20, -50), (38, -58)]),
    "cast": ([(9, -18), (26, -28), (44, -26), (56, -32)], [(-9, -18), (-17, -31), (-27, -27), (-34, -31)]),
    # 삿갓이 벗겨져 맨머리에서 돋은 자리가 드러난다
    "hurt": ([(8, -10), (17, -24), (30, -24), (36, -16), (47, -24)], [(-9, -9), (-20, -14), (-27, -7), (-38, -14)]),
}


def bandage(a: Big, end: Station) -> None:
    """떨어져 나간 자리를 동여맨 무명천. end는 몸의 끝"""
    x, y, r, ang = end
    c, n = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    u, v = (a.xx - x) * c + (a.yy - y) * n, -(a.xx - x) * n + (a.yy - y) * c
    m = a.limb([(x - c * 5, y - n * 5), (x + c * 2, y + n * 2)], [r + 1.2, r + 0.6], [IV[1], IV[2], IV[3], WHITE], sep=INK, full=True, bias=0.1, clip=(u > -6 + v * 0.14) & (u < 4.4 - v * 0.1))
    for k, t in ((-2.6, 0.2), (1.2, -0.12)):
        paint(a, m & (np.abs(u - k - v * t) < 0.55), IV[0])
    kx, ky = under(end, -1.04, -1)
    for k in (-1, 1):
        a.limb([(kx, ky), (kx + 3 * k, ky - 3), (kx + 5 * k, ky - 1.4)], [1.1, 1.6, 0.9], IV[1:], sep=INK, full=True)


def centking(row: int, f: int) -> Big:
    a = Big(KW, KH)
    act = COLS[f]
    b = 1 if act == "breathe" else 0
    key = "idle" if b else act
    hide = HOT if row == 2 else HIDE
    up = [(x, y + b * (1 - i / 4), r) for i, (x, y, r) in enumerate(UPPER[key])]
    low = list(LOWER[row])
    if act == "ready":
        # 마디를 바싹 당겨 등을 높이 세운다
        low = [(x + 1.5, y - (8 if y < 82 else 0), r) for x, y, r in low]
    elif act == "strike":
        low = [(x + 7 * (1 - i / 7), y + (3 if y < 82 else 0), r) for i, (x, y, r) in enumerate(low)]
    elif act == "cast":
        low = [(x, y - (3 if i % 2 else 0), r) for i, (x, y, r) in enumerate(low)]
    elif act == "hurt":
        low = [(x + (1 if y > 82 else 3), y - (2 if y < 82 else 0), r) for x, y, r in low]
    elif b:
        low = [(x, y + (0.8 if y < 82 else 0), r) for x, y, r in low]
    path = [*up, *low]
    pts, rr = [(x, y) for x, y, _ in path], [r for _, _, r in path]
    gap = 9.4
    st = walk(pts, rr, gap, gap / 2)
    hx, hy, rot = HEADS[act]
    end = walk(pts, rr, 1)[-1]
    pack = st[min(len(st) - 1, 5)]
    x0 = st[3 if act == "strike" or row == 2 else 4][0] - 1
    x1 = 121 if row == 0 else end[0] - 5

    # 먼 다리와 먼 더듬이
    gait(a, path, x0 + STEP / 2, x1 - STEP / 2, True, (2, 8) if act == "cast" else (2, 2))
    a.pose(rot, (0, 0), (hx, hy))
    far, near = FEELERS[key]
    feeler(a, [(q[0] + (b if i else 0), q[1] + (b if i > 1 else 0)) for i, q in enumerate(far)], True)
    a.pose()
    far_arms(a, st, act)
    if row == 0:
        lantern(a, end, {"breathe": 1, "ready": -1, "strike": 2, "cast": -2, "hurt": -1}.get(act, 0))
    tube(a, pts, rr, gap, hide, GUTS, INK, None, 0.34, 2.4, 0.04, 0.1)

    # 짐
    loose = act == "hurt"
    if row == 0:
        lash(a, st[12])
        lash(a, st[9])
        lash(a, pack)
        bundle(a, st[12], 6.4, 8.6, [TEAL[0], TEAL[1], TEAL[2], TEAL[3]], 3 if loose else 0, 1)
        mat(a, st[9], 9, 4.6, 5 if loose else 0)
        bundle(a, pack, 10, 15, PURPLE[1:5], 5 if loose else 0, rot=pack[3] * 0.4)
    elif row == 1:
        lash(a, pack)
        bundle(a, pack, 10, 15, PURPLE[1:5], 5 if loose else 0, rot=pack[3] * 0.4)
    # 가까운 다리
    gait(a, path, x0, x1, False, (9, 0) if act == "cast" else (0, 0))
    if row:
        bandage(a, end)

    scarf(a, st[0], {"ready": 1, "strike": 3, "hurt": 2}.get(act, 0))
    near_arms(a, st, act)
    mood, mouth = MOODS[row][key]
    a.pose(rot, (0, 0), (hx, hy))
    feeler(a, [(q[0] - (b if i else 0), q[1] + (b if i > 1 else 0)) for i, q in enumerate(near)])
    king_head(a, hx, hy, mood, mouth, hide, rot, {"strike": 3, "ready": 2}.get(act, 0), {"strike": 4, "ready": 1, "hurt": 3, "cast": -1}.get(act, 0),
              {"hurt": (-1, -20, -36)}.get(act, (0, -13, 0)), row == 2)
    extras(a, row, act)
    out = Big(KW, KH)
    px = np.array(a.cv.im)
    px[GROUND:] = px[0] = px[:, 0] = px[:, -1] = 0
    out.cv.im.paste(Image.fromarray(px, "RGBA"))
    out.outline()
    effects(out, row, act)
    return out


def far_arms(a: Big, st: Sequence[Station], act: str) -> None:
    (x, y), (x1, y1) = under(st[1], 0.7), under(st[2], 0.7)
    if act == "ready":
        arm(a, [(x, y), (x - 12, y - 1), (x - 18, y - 11)], True)
        arm(a, [(x1, y1), (x1 - 12, y1 - 4), (x1 - 19, y1 - 11)], True)
    elif act == "cast":
        arm(a, [(x, y), (x - 12, y - 1), (x - 22, y - 10)], True)
    elif act == "hurt":
        arm(a, [(x, y), (x - 13, y - 2), (x - 20, y - 12)], True)
        arm(a, [(x1, y1), (x1 - 12, y1 + 1), (x1 - 20, y1 - 6)], True)
    else:
        arm(a, [(x, y), (x - 8, y + 5), (x - 10, y - 3)], True)


def near_arms(a: Big, st: Sequence[Station], act: str) -> None:
    b = 1 if act == "breathe" else 0
    (x, y), (x1, y1) = under(st[1], 0.3), under(st[2], 0.4)
    if act in ("idle", "breathe"):
        staff(a, (12, 57 + b), (12, 107))
        coins(a, 8, 78 + b, 3, 0)
        abacus(a, 14, 76 + b)
        arm(a, [(x1, y1), (x1 - 3, y1 + 9), (28, 90 + b)])
        arm(a, [(x, y), (22, 73 + b), (13, 67 + b)])
    elif act == "ready":
        # 작대기의 쇠 박은 끝으로 겨눈다
        staff(a, (37, 81), (9, 52))
        arm(a, [(x1, y1), (x1 - 10, y1 + 9), (36, 80)])
        arm(a, [(x, y), (x - 14, y + 11), (28, 72)])
    elif act == "strike":
        arm(a, [(x + 6, y + 4), (x + 13, y + 20), (x + 8, y + 32)])
    elif act == "cast":
        staff(a, (6, 48), (24, 84))
        coins(a, 9, 56, 3)
        arm(a, [(x, y), (22, 74), (14, 65)])
        arm(a, [(x1, y1), (x1 - 12, y1 + 6), (x1 - 19, y1 + 1)])
    else:
        arm(a, [(x, y), (x - 13, y + 9), (x - 23, y + 3)])
        arm(a, [(x1, y1), (x1 - 12, y1 + 8), (x1 - 22, y1 + 5)])


def extras(a: Big, row: int, act: str) -> None:
    if act == "hurt":
        # 짚신이 벗겨져 날아간다
        jipsin(a, 14, 26, -40)
        jipsin(a, 10, 90, 160)
        jipsin(a, 92 if row else 116, 56 if row else 38, 60)
        coins(a, 20, 58, 1)
        coins(a, 78, 48, 1)


def effects(a: Big, row: int, act: str) -> None:
    if act == "cast":
        x1 = (128, 106, 84)[row]
        puffs(a, [(x, GROUND - 1, 4 + (i * 5) % 3) for i, x in enumerate(range(33, x1, 23))])
        puffs(a, [(12, GROUND - 1, 5), (22, 98, 3)])
        pebbles(a, [(4, 90), (30, 91), (x1 - 4, 96), (x1 + 2, 84)][: 4 if row else 3])
    elif act == "strike":
        puffs(a, [(8, GROUND - 1, 4), (38, GROUND - 1, 4)])
        pebbles(a, [(2, 95), (20, 103), (46, 97)])
        for q in ((4, 62, 9, 66), (2, 70, 7, 72)):
            a.line([q[:2], q[2:]], IV[3])
    if act in ("idle", "breathe") and row:
        b = 1 if act == "breathe" else 0
        if row == 1:
            drops(a, [(59, 38 + b * 2)])
        else:
            # 정수리에서 오르는 김
            for x, y, r in ((62, 37 - b, 3.4), (69, 29 - b * 2, 2.4), (64, 23 - b * 2, 1.6)):
                s = Big(KW, KH)
                s.ell(x, y, r, r, [IV[2], IV[3], WHITE], bias=0.2)
                s.outline()
                a.cv.paste(s.cv, 0, 0)


def kings() -> list[list[Big]]:
    return [[centking(r, f) for f in range(6)] for r in range(3)]


# ---------------------------------------------------------------- 노리개
def charm() -> Cv:
    """짚신 마흔 켤레. 붉은 끈에 줄줄이 꿴 작은 짚신 꾸러미. 24x24"""
    a = Art(24, 24)
    # 위에서 본 신. 뒤꿈치가 위, 앞코가 아래
    shoe_ = [
        "..kkkkk..",
        ".kdddcck.",
        "kddkkkcbk",
        "kdkoookbk",
        "kdkoookbk",
        "kddkokcbk",
        "krrdkcrrk",
        "kddrrrcbk",
        "kdcdcdcbk",
        "kddcdccbk",
        "kdcdcdcbk",
        ".kddccbk.",
        "..kkkkk..",
    ]
    c = {"k": INK, "o": DIRT[0], "r": RED[2], "d": STRAWS[3], "c": STRAWS[2], "b": STRAWS[1]}
    back = {**c, "r": RED[1], "d": STRAWS[1], "c": STRAWS[1], "b": STRAWS[0]}
    a.line([(9, 9), (9, 3), (10, 1), (13, 1), (14, 3), (14, 9)], RED[2])
    a.cv.outline()
    for x in (0, 15):
        sprite(a, x, 6, shoe_, back)
    for x in (3, 12):
        sprite(a, x, 10, shoe_, c)
    # 뒤꿈치를 꿰어 묶은 매듭
    sprite(a, 7, 8, [".kkkkkkkk.", "krrRRrrddk", "kddrRRdddk", ".kkkkkkkk."], {"k": INK, "r": RED[2], "R": RED[3], "d": RED[1]})
    return a.cv


MOBS: dict[str, Callable[[int], Art]] = {"centling": centling, "millipede": millipede, "pillbug": pillbug, "scorpion": scorpion}


def main() -> None:
    im = sheet([[draw(f).cv for f in range(5)] for draw in MOBS.values()], 48, 48)
    check_mobs("mobs_centden", im)
    rows = kings()
    for r, row in enumerate(rows):
        check_king(f"centking {r}줄", row)
    king = sheet([[a.cv for a in row] for row in rows], KW, KH)
    for name, pic in (("centking", king), ("charm", charm().im)):
        assert not off_palette(pic), f"{name}: 공용 색 밖 {off_palette(pic)}"
    top = int(np.nonzero(np.array(rows[0][0].cv.im)[:, :, 3])[0].min())
    save(im, "mobs_centden.png", {"fw": 48, "fh": 48, "rows": list(MOBS)})
    save(king, "boss_centking.png", {
        "fw": KW, "fh": KH, "ox": 60, "oy": GROUND + 1, "tall": GROUND + 1 - top,
        "rows": [{c: i for i, c in enumerate(COLS)} for _ in rows],
    })


if __name__ == "__main__":
    main()
