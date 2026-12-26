"""버들골 들판의 옛 몹 둘을 인물로 다시 그린 그림: 다람쥐, 장끼.

실행: python3 tools/art/mobs_meadow.py
결과: public/assets/mobs_meadow.png(48x48, 다섯 칸씩 한 줄에 한 종)
칸: 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다.
"""
from __future__ import annotations

import math
from typing import Callable, Sequence

import numpy as np

from boss_kit import Big
from mob_kit import WHITE, Pt, along, bind, done, face, paint
from pix import INK, PAL

P = PAL
DIRT, PAPER, FOX, LACQ, BRASS = P["dirt"], P["paper"], P["fox"], P["lacquer"], P["brass"]
RED, ROSE, IV, TEAL, STEEL = P["red"], P["rose"], P["ivory"], P["teal"], P["steel"]
BLUE, SKIN = P["blue"], P["skin"]

FW = FH = 48


# ================================================================ 다람쥐
FUR = [FOX[0], FOX[1], FOX[2], FOX[3]]
FUR_FAR = [FOX[0], FOX[1]]
CREAM = [PAPER[1], PAPER[3], PAPER[3]]
BRUSH = [DIRT[0], DIRT[1], DIRT[2], DIRT[3]]
CUP = [DIRT[0], DIRT[1], DIRT[2], DIRT[4]]  # 깍정이
NUT = [DIRT[2], DIRT[4], DIRT[5], PAPER[3]]

SQ = {"k": INK, "w": WHITE, "r": ROSE[2], "d": DIRT[0], "m": RED[0], "t": ROSE[1]}
# 한쪽 눈썹을 치켜든 당돌한 얼굴
SQ_FACE = [
    "...........kkk...",
    "kkkk.....kkk.....",
    "...kk............",
    "..kkkk...kkkkk...",
    "..kwkw...kwkww...",
    "..kkkw...kkkww...",
    "..kkkw.d.kkkww...",
    "...kk.dd..kkk....",
    ".rr..k...k...rr..",
    ".rr...kkk....rr..",
    "......kwk........",
    ".......k.........",
]
SQ_PUFF = [
    "kk..........kk...",
    ".kkk......kkk....",
    "..kkkk..kkkkk....",
    "..kwkw..kwkww....",
    "..kkkw..kkkww....",
    "..kkkw..kkkww....",
    "...kk.dd.kkk.....",
    "................",
    "rr.kkkkkkkk..rr..",
    "rr.kwwkwwkk..rr..",
    "...kkkkkkkk......",
]
SQ_YELL = [
    "kk..........kk...",
    ".kkk......kkk....",
    "..kkkk..kkkkk....",
    "..kwkw..kwkww....",
    "..kkkw..kkkww....",
    "...kk.dd.kkk.....",
    "..kkkkkkkkk......",
    ".rkmwwwwmmk..rr..",
    ".rkmmmmmmmk..rr..",
    "...kmtttmk.......",
    "....kkkkk........",
]
SQ_HURT = [
    ".kk......kkk.....",
    "..kkk..kkk.......",
    "....k.k..........",
    "..kkk..kkk.......",
    ".kk......kkk.....",
    "......dd.........",
    "..kkkkkkk........",
    ".kmmwwmmmk...rr..",
    ".kmmmmmmmk...rr..",
    ".kmmtttmmk.......",
    "..kmtttmk........",
    "...kkkkk.........",
]


def cup_marks(a: Big, m: np.ndarray, c: str) -> None:
    """깍정이의 비늘"""
    paint(a, m & ((a.xx + a.yy) % 4 == 0) & ((a.xx - a.yy) % 4 == 0), c)
    paint(a, m & ((a.xx + a.yy) % 4 == 2) & ((a.xx - a.yy) % 4 == 2), c)


def helmet(a: Big, x: float, y: float, rot: float = 0) -> None:
    """도토리깍정이 투구. (x, y)는 테 가운데"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (0, 0), (x, y))
    a.limb([(1, -5), (2.6, -7.6)], [1.2, 1.3], [DIRT[1], DIRT[3]], sep=INK, full=True)
    m = a.ell(0, 0, 8, 6, CUP, sep=INK, full=True, clip=a.poly_mask([(-12, -10), (12, -10), (12, 1), (-12, 1)]))
    cup_marks(a, m, DIRT[0])
    a.limb([(-8, 0.8), (0, 0.2), (8, 0.8)], [1.1] * 3, [DIRT[3], DIRT[5]], sep=INK, full=True)
    a.ang, a.piv, a.off = keep


def acorn(a: Big, x: float, y: float, rot: float = 0, s: float = 1) -> None:
    """제 머리만 한 도토리. rot이 0이면 깍정이가 위로 온다"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (0, 0), (x, y))
    a.limb([(0, 8 * s), (0, 9.6 * s)], [1.4, 0.6], [DIRT[1], DIRT[2]], sep=INK, full=True)
    a.ell(0, 1.4 * s, 7.2 * s, 7.6 * s, NUT, sep=INK, full=True, bias=-0.05)
    a.limb([(0, -6 * s), (0.8, -8.6 * s)], [1.2, 1.3], [DIRT[1], DIRT[3]], sep=INK, full=True)
    m = a.ell(0, -2.4 * s, 8.2 * s, 5 * s, CUP, sep=INK, full=True, clip=a.poly_mask([(-12, -14), (12, -14), (12, -1 * s), (-12, -1 * s)]))
    cup_marks(a, m, DIRT[0])
    a.ang, a.piv, a.off = keep


def curl_tail(a: Big, pts: Sequence[Pt], rr: Sequence[float]) -> None:
    """말린 꼬리. 가운데로 짙은 줄이 지난다"""
    m = a.limb(pts, rr, BRUSH, sep=INK, full=True, fur=(0.1, 9))
    core, t = along(a, pts, [r * 0.3 for r in rr])
    paint(a, m & core & (t > 0.1) & (t < 0.92), DIRT[0])


def sq_foot(a: Big, x: float, y: float = 42.2, far: bool = False) -> None:
    a.limb([(x + 1.6, y), (x - 2.2, y + 0.2)], [1.8, 1.7], FUR_FAR if far else FUR[:3], sep=INK, full=True)


def sq_arm(a: Big, pts: Sequence[Pt], far: bool = False) -> None:
    a.limb(pts, [1.9] * len(pts), FUR_FAR if far else FUR[:3], sep=INK, full=True)
    a.ell(*pts[-1], 1.8, 1.7, CREAM[:2] if far else CREAM)


def sq_body(a: Big, neck: Pt, hip: Pt, belly: Pt, stripe: float = 1.6, rump: float = 6.8) -> None:
    """등에 줄이 지나는 통통한 몸. belly는 배 가운데, stripe는 등축에서 줄까지의 거리"""
    pts = [neck, hip]
    m = a.limb(pts, [5.6, rump], FUR, sep=INK, full=True)
    a.ell(*belly, 4.2, 5.6, CREAM, clip=m)
    # 비스듬한 몸에서도 끊기지 않게 등축에서 떨어진 거리로 줄을 가른다
    dx, dy = hip[0] - neck[0], hip[1] - neck[1]
    n = math.hypot(dx, dy)
    far = ((a.xx - neck[0]) * dy - (a.yy - neck[1]) * dx) / n
    for lo, hi, c in ((stripe, stripe + 1.2, DIRT[0]), (stripe + 1.2, stripe + 2.6, PAPER[3]), (stripe + 2.6, stripe + 3.8, DIRT[0])):
        paint(a, m & (far >= lo) & (far < hi), c)


def sq_head(a: Big, x: float, y: float, rows: Sequence[str], rot: float = 0, puff: float = 0, pop: float = 0) -> None:
    """볼이 터질 듯한 머리. puff는 볼이 더 부푼 정도, pop은 투구가 튀어 오른 높이"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (0, 0), (x, y))
    # 투구 옆으로 삐져나온 귀
    for ex, s, c in ((-6.6, -1, FUR_FAR), (8, 1, FUR[:3])):
        a.limb([(ex, -5), (ex + s * 3, -9.6)], [2.4, 1.2], c, sep=INK, full=True)
        a.line([(ex + s * 1.2, -6.4), (ex + s * 2.2, -8.2)], ROSE[1])
    a.ell(0.6, -0.6, 9, 8, FUR, sep=INK, full=True)
    a.ell(-6 - puff, 3.6, 5 + puff, 4.4 + puff * 0.6, FUR, sep=INK, full=True, bias=0.1)
    a.ell(7 + puff * 0.8, 3.8, 5.6 + puff, 4.8 + puff * 0.6, FUR, sep=INK, full=True, bias=0.1)
    a.ell(0.4, 0.4, 8.2, 7.2, FUR, bias=0.1)
    # 관자놀이의 줄무늬
    a.line([(7, -2), (9, -2)], DIRT[0])
    a.line([(7, -1), (9, -1)], PAPER[3])
    a.line([(7, 0), (10, 0)], DIRT[0])
    # 흰 볼과 주둥이
    a.ell(-6 - puff, 4.4, 4 + puff, 3 + puff * 0.6, CREAM)
    a.ell(6.6 + puff * 0.8, 4.6, 4.4 + puff, 3.4 + puff * 0.6, CREAM)
    a.ell(-0.6, 4.2, 4.6, 3.4, CREAM)
    a.pose(0, (0, 0), a.off)
    face(a, 0, 1.6, rows, SQ)
    a.ang, a.piv, a.off = keep
    t = math.radians(rot)
    helmet(a, x + 0.8 + math.sin(t) * 6.4, y - 6.4 * math.cos(t) - pop, rot - 3 + pop * 3)


SEED = [".kkk.", "kddbk", "kbbbk", "kNnnk", "kNnnk", ".knk.", "..k.."]
SEED_SIDE = ["..kkkk..", ".knnkbk.", "knNnkbdk", ".knnkbk.", "..kkkk.."]
SEED_C = {"k": INK, "d": DIRT[3], "b": DIRT[1], "N": PAPER[3], "n": DIRT[4]}


def squirrel(f: int) -> Big:
    a = Big(FW, FH)
    if f in (0, 1):
        b = f
        curl_tail(a, [(26, 40), (33, 41), (39, 36), (38, 28 + b), (37, 21 + b), (40.4, 16.4 + b), (44.4, 19 + b), (42.4, 23 + b)], [2.2, 3.4, 5, 5, 4.4, 3.2, 2, 0.8])
        sq_foot(a, 25, far=True)
        sq_arm(a, [(13.4, 34 + b), (7.6, 35 + b), (11, 38.4 + b)], True)
        sq_body(a, (20.6, 33 + b), (21.4, 36), (15.4, 37), 3, 7.8)
        sq_foot(a, 15)
        # 허리춤에 댄 주먹. 등줄을 가리지 않게 앞으로 뺀다
        sq_arm(a, [(22.6, 33 + b), (24.4, 36 + b), (20.4, 38.6 + b)])
        sq_head(a, 17.6, 25 + b, SQ_FACE, 0, b * 0.5)
    elif f == 2:
        # 발돋움하며 도토리를 번쩍 든다
        curl_tail(a, [(27, 40), (34, 41), (40.6, 37), (40, 29), (41, 23), (45, 23)], [2.2, 3.4, 5, 4.4, 3, 1.2])
        sq_foot(a, 28, far=True)
        sq_arm(a, [(13, 33), (7, 24), (9.4, 13)], True)
        sq_arm(a, [(28, 33), (34.4, 24), (32, 13)])
        sq_body(a, (21, 35), (22, 37.6), (17.6, 37.8))
        sq_foot(a, 15)
        sq_head(a, 20, 28.6, SQ_PUFF, 0, 0.8)
        acorn(a, 21, 10.4, 4, 0.95)
        for x in (12, 30):
            a.ell(x, 11.4, 2, 1.8, CREAM, sep=INK, full=True)
    elif f == 3:
        # 도토리를 안고 몸째 내리꽂는다
        curl_tail(a, [(35, 15), (39, 13), (39.6, 7), (43.4, 4), (45, 7)], [2.2, 3.6, 3.6, 2.6, 1.2])
        a.limb([(35, 19), (40, 18), (44, 20)], [2.6, 1.9, 1.7], FUR_FAR, sep=INK, full=True)
        sq_body(a, (27, 25), (34, 20), (30, 29))
        a.limb([(35, 23), (39, 26), (43.6, 27)], [2.8, 2, 1.8], FUR[:3], sep=INK, full=True)
        sq_arm(a, [(20, 26), (8, 27), (5, 32)], True)
        acorn(a, 12, 35.4, 14, 0.95)
        a.ell(4.6, 34.4, 1.9, 1.8, CREAM, sep=INK, full=True)
        sq_head(a, 21, 19, SQ_YELL, -10)
        sq_arm(a, [(28, 28), (26, 34), (19, 35)])
    else:
        curl_tail(a, [(30, 41), (36.6, 41), (41.4, 36), (40.6, 29), (44, 24)], [2.2, 3.4, 4.4, 4, 1.6])
        sq_foot(a, 32, far=True)
        sq_arm(a, [(21, 34), (15, 36), (11, 33.4)], True)
        sq_body(a, (26, 34), (27, 37), (22.6, 37))
        sq_foot(a, 21, 41.4)
        sq_arm(a, [(32, 34), (38, 33), (40, 29)])
        sq_head(a, 26, 25, SQ_HURT, 8, 0, 3)
    done(a)
    if f == 4:
        a.cv.grid(10, 26, SEED_SIDE, SEED_C).grid(9, 14, SEED, SEED_C).grid(1, 20, SEED_SIDE, SEED_C)
        a.cv.grid(1, 6, SEED_SIDE, SEED_C).grid(3, 29, SEED, SEED_C).grid(7, 40, SEED_SIDE, SEED_C)
    elif f == 3:
        # 찍힌 자리에서 튀는 흙
        clod = {"k": INK, "a": PAPER[2], "b": DIRT[3]}
        a.cv.grid(0, 39, ["..kk.", ".kabk", "kabk.", ".kk.."], clod).grid(20, 40, [".kk..", "kabk.", ".kabk", "..kk."], clod)
        a.cv.grid(1, 32, [".k.", "kak", ".k."], clod)
    return a


# ================================================================ 장끼
COPPER = [LACQ[1], LACQ[3], FOX[1], FOX[2]]
NECK = [TEAL[0], TEAL[1], TEAL[1], TEAL[2]]
MANTLE = [STEEL[0], STEEL[1], STEEL[2], STEEL[3]]
QUILL = [DIRT[1], DIRT[3], DIRT[4]]
QUILL_FAR = [DIRT[0], DIRT[1], DIRT[2]]
TRAIN = [DIRT[2], DIRT[4], DIRT[5]]
SHANK = [BRASS[0], BRASS[1], BRASS[2]]

CK = {"w": WHITE, "k": INK, "b": BLUE[3]}
# 붉은 볼 위의 눈. 부리는 따로 그린다
CK_EYES = {
    "smug": [".........kk.", "kkk....kk..k", "............", "............", "kkkk..kkkkkk", ".wkk...wkkw.", ".wkk...wkkw."],
    "bliss": [".........kk.", "kkk....kk..k", "............", "............", "............", "k..k..k....k", ".kk....kkkk."],
    "gasp": ["...k....k...", ".kk......kkk", "............", ".kkk...kkkk.", "kk.kk.kk..kk", "k...k.k....k"],
    "cry": ["kk......kkk.", ".kkk..kkkk..", "..kkkkkk....", ".wwkk.wwkkw.", ".wwkk.wwkkw.", "..ww...www.."],
    "shame": ["..kk...kk...", "kk.......kk.", ".www..wwww..", "wwwww.wwwwww", "wkkww.wkkwww", "wkkww.wkkwww", ".www...wwww.", "......bb...."],
}


def shank(a: Big, hip: Pt, foot: Pt, far: bool = False) -> None:
    c = SHANK[:2] if far else SHANK
    x, y = foot
    a.limb([(x, y), (x - 4, y + 0.4)], [1.1, 0.9], c, sep=INK, full=True)
    a.limb([(x, y), (x + 2, y + 0.4)], [1.0, 0.9], c)
    a.limb([hip, foot], [1.4, 1.1], c, sep=INK, full=True)


def train(a: Big, pts: Sequence[Pt], r: float, n: float = 8, far: bool = False) -> None:
    """도포 자락처럼 끌리는 꼬리깃. 짙은 가로줄이 일정한 간격으로 든다"""
    rr = [r * 0.8] + [r] * (len(pts) - 2) + [0.5]
    m = a.limb(pts, rr, QUILL_FAR if far else TRAIN, sep=INK, full=True)
    _, t = along(a, pts, rr)
    paint(a, m & ((t * n) % 1.0 < 0.3) & (t < 0.93), DIRT[0] if far else DIRT[1])


def feather(a: Big, p: Pt, q: Pt, r: float = 1.9, far: bool = False) -> None:
    """칼깃 하나. 끝이 짙다."""
    pts = [p, (p[0] * 0.4 + q[0] * 0.6, p[1] * 0.4 + q[1] * 0.6), q]
    rr = [r * 0.8, r * 1.1, r * 0.6]
    m = a.limb(pts, rr, QUILL_FAR if far else QUILL, sep=INK, full=True)
    _, t = along(a, pts, rr)
    paint(a, m & (t > 0.84), DIRT[0])
    paint(a, m & (t > 0.6) & (t < 0.72), DIRT[0] if far else DIRT[1])


def cock_head(a: Big, x: float, y: float, mood: str, sway: float = 0) -> None:
    """초록 머리와 붉은 볼, 뒤로 솟은 귀깃. sway는 귀깃이 쏠리는 정도"""
    for (rx, ry), (mx, my), (tx, ty) in (((3, -4), (7.6, -6), (9.4, -10)), ((6, -1), (11, -2.6), (14, -7))):
        a.limb([(x + rx, y + ry), (x + mx, y + my + sway * 0.5), (x + tx, y + ty + sway)], [2.3, 1.9, 0.5], NECK, sep=INK, full=True, bias=0.1)
    # 정수리의 붉은 볏
    for dx, dy in ((3.6, -8.8), (0, -9.8), (-3.6, -9)):
        a.limb([(x + dx * 0.7, y - 5), (x + dx, y + dy)], [2, 1.2], [RED[1], RED[2], RED[3]], sep=INK, full=True, bias=0.1)
    a.ell(x, y, 8.4, 7.4, NECK, sep=INK, full=True, bias=0.12)
    a.line([(x - 4, y - 5), (x + 1, y - 6)], TEAL[3])
    # 하트처럼 늘어진 붉은 볼
    red = [RED[1], RED[2], RED[3], RED[3]]
    a.ell(x + 1.4, y + 3.8, 3.4, 4.6, red)
    a.ell(x - 5.4, y + 3.6, 2.6, 4, red)
    a.ell(x - 1.4, y + 1, 7, 4.8, red, bias=0.1)
    a.grid(x - 7, y - 4, CK_EYES[mood], CK)
    beak = [BRASS[1], BRASS[2], BRASS[3]]
    if mood in ("smug", "bliss"):
        a.limb([(x - 5.4, y + 4.4), (x - 8, y + 4), (x - 12, y + 2.6)], [1.8, 1.8, 0.6], beak, sep=INK, full=True)
        a.line([(x - 10, y + 4), (x - 5, y + 5)], BRASS[0])
    elif mood == "gasp":
        a.limb([(x - 4, y + 4.4), (x - 8, y + 5), (x - 11, y + 3.4)], [1.6, 1.4, 0.6], beak, sep=INK, full=True)
        a.limb([(x - 5, y + 2), (x - 8, y - 1), (x - 9.6, y - 5)], [1.9, 1.7, 0.6], beak, sep=INK, full=True)
        a.px([(x - 8, y + 2), (x - 9, y + 2), (x - 9, y + 1)], RED[0])
    elif mood == "cry":
        a.ell(x - 6, y + 4, 3.4, 3.4, [RED[0]], sep=INK, full=True)
        a.limb([(x - 4, y + 6.6), (x - 8, y + 8.6), (x - 11, y + 8.4)], [1.6, 1.5, 0.6], beak, sep=INK, full=True)
        a.limb([(x - 5, y + 2.6), (x - 9, y + 1), (x - 13, y + 1)], [1.9, 1.9, 0.6], beak, sep=INK, full=True)
        a.limb([(x - 5, y + 5), (x - 8, y + 5)], [1.1, 0.8], [ROSE[1], ROSE[2]])
    else:
        a.limb([(x - 4, y + 4.6), (x - 7, y + 5), (x - 10, y + 6.6)], [2, 1.8, 0.6], beak, sep=INK, full=True)
        a.line([(x - 8, y + 6), (x - 6, y + 5), (x - 3, y + 6)], BRASS[0])


def cock_torso(a: Big, pts: Sequence[Pt], rr: Sequence[float]) -> np.ndarray:
    """구릿빛 가슴. 비늘무늬를 드문드문 넣는다"""
    m = a.limb(pts, rr, COPPER, sep=INK, full=True)
    paint(a, m & ((a.xx + (a.yy // 2) * 2) % 4 == 0) & (a.yy % 2 == 0), LACQ[2])
    return m


def collar(a: Big, pts: Sequence[Pt]) -> None:
    """동정처럼 흰 목띠"""
    a.limb(pts, [1.6] * len(pts), IV[1:], sep=INK, full=True)


def arm_wing(a: Big, pts: Sequence[Pt], rr: Sequence[float], far: bool = False) -> None:
    a.limb(pts, rr, MANTLE[:3] if far else MANTLE, sep=INK, full=True)


def fingers(a: Big, root: Pt, tips: Sequence[Pt]) -> None:
    """손가락처럼 벌어진 날개 끝깃"""
    for t in tips:
        a.limb([root, t], [1.5, 1.2], TRAIN, sep=INK, full=True)


PLUME = [".....kkk", "...kkwwk", "..kwwbak", ".kwwbaak", ".kwbaak.", ".kbaak..", "kbkkk...", "kk......"]
PLUME_C = {"k": INK, "w": PAPER[3], "a": DIRT[4], "b": DIRT[2]}


def wind(a: Big, f: int) -> None:
    """들이쉬는 숨(2)과 날개가 일으킨 바람(3)"""
    gusts: dict[int, list[list[Pt]]] = {
        2: [[(3, 3), (8, 3), (12, 6)], [(1, 9), (6, 8), (11, 10)], [(3, 15), (7, 13), (11, 13)]],
        3: [[(1, 31), (1, 37), (4, 42)], [(25, 44), (28, 42), (30, 38)]],
    }
    for pts in gusts.get(f, []):
        a.line(pts, STEEL[4])


def pheasant(f: int) -> Big:
    a = Big(FW, FH)
    if f in (0, 1):
        b = f
        train(a, [(26, 33 + b), (33, 35), (38, 40.6), (46, 43)], 2, 8, True)
        train(a, [(27, 31 + b), (35, 31 + b), (40.6, 24 + b), (42.6, 14 + b), (45, 4 + b)], 2.6, 11)
        shank(a, (25, 37), (26, 43), True)
        shank(a, (19.6, 38), (18.6, 43))
        cock_torso(a, [(18, 27 + b), (20, 31 + b), (24, 35)], [7.4, 8, 5])
        a.limb([(20, 23 + b), (19.4, 17 + b)], [4.2, 4.4], NECK, sep=INK, full=True)
        collar(a, [(13.4, 22.6 + b), (18.6, 25 + b), (25.4, 22.4 + b)])
        cock_head(a, 19, 13.4 + b, "bliss" if b else "smug", b)
        # 소매처럼 드리운 칼깃과 가슴에 얹은 손
        for x, y in ((35, 38.4), (31.6, 40.4), (28, 40), (24.6, 38)):
            feather(a, (x - 3, 31 + b), (x, y + b), 2)
        fingers(a, (20, 31 + b), [(16.4, 27 + b), (14.4, 29.8 + b), (15.6, 32.8 + b)])
        arm_wing(a, [(28, 25 + b), (32, 31 + b)], [3.2, 2.8])
        arm_wing(a, [(32, 31.4 + b), (26, 33 + b), (19.4, 30.6 + b)], [2.7, 2.3, 1.9])
    elif f == 2:
        # 가슴이 터지도록 숨을 들이쉰다
        train(a, [(28, 34), (35, 36), (40, 41), (46, 43)], 2, 8, True)
        train(a, [(29, 32), (37, 30), (41.4, 22), (43, 13), (45, 5)], 2.6, 11)
        shank(a, (27, 37), (30, 43), True)
        shank(a, (21, 38), (18, 43))
        cock_torso(a, [(18, 28), (22, 31), (26, 35)], [9.8, 9, 5])
        a.limb([(24, 22), (25, 17)], [4.4, 4.4], NECK, sep=INK, full=True)
        collar(a, [(17, 20), (22, 23.4), (29, 22)])
        cock_head(a, 26, 13.4, "gasp", 2)
        for q in ((45, 21), (45, 26), (42, 30.4), (37, 33)):
            feather(a, (36, 24), q, 2)
        arm_wing(a, [(29, 25), (37, 23)], [3.4, 2.4])
    elif f == 3:
        # 울음과 함께 날개를 후려친다
        train(a, [(32, 30), (38, 31), (43, 28), (45.6, 21)], 2, 8, True)
        train(a, [(32, 28), (38, 26), (43, 20), (45, 10)], 2.4, 8)
        for q in ((29, 2.4), (34, 2.4), (38.6, 5), (41, 9.6)):
            feather(a, (31, 14), q, 1.9, True)
        arm_wing(a, [(26, 23), (31, 14)], [2.8, 2.2], True)
        shank(a, (30, 34), (37, 43), True)
        shank(a, (24, 35), (21, 43))
        cock_torso(a, [(20, 26), (25, 28), (31, 31)], [6.6, 7, 4.4])
        a.limb([(19, 24), (17, 18)], [4.4, 4.4], NECK, sep=INK, full=True)
        collar(a, [(13.4, 25), (19, 26.4), (24, 21)])
        cock_head(a, 17, 13, "cry", 3)
        for q in ((20, 42), (14.4, 42.4), (9, 40.4), (5.4, 36), (4.6, 30.4)):
            feather(a, (17, 30), q, 2.5)
        arm_wing(a, [(27, 26), (16, 31)], [3.4, 2.3])
    else:
        # 깃이 빠져 드러난 맨살을 가린다
        train(a, [(30, 34), (37, 34), (41, 29), (40.4, 23), (44.6, 20)], 2, 8)
        shank(a, (29, 37), (30, 43), True)
        shank(a, (25, 38), (24, 43))
        m = cock_torso(a, [(23, 26), (25, 30), (27, 34.4)], [6, 7.4, 6])
        bare = m & (a.yy > 29 + np.abs(a.xx % 4 - 2) * 0.8)
        a.ell(25, 33, 10, 9, [SKIN[2], SKIN[3], SKIN[3]], clip=bare)
        # 깃이 뽑힌 자리
        paint(a, bare & ((a.xx + (a.yy // 2) * 2) % 4 == 0) & (a.yy % 2 == 0), SKIN[1])
        a.limb([(24, 23), (24.6, 16)], [4.2, 4.2], NECK, sep=INK, full=True)
        collar(a, [(18.6, 22.6), (23, 25), (29, 22.4)])
        cock_head(a, 25, 13, "shame", 5)
        for q in ((26, 39.4), (28, 37)):
            feather(a, (21, 36), q, 1.4, True)
        arm_wing(a, [(18, 25), (13, 31), (20, 36.4)], [2.4, 2.2, 1.9], True)
        fingers(a, (30, 37), [(22, 36.4), (22.4, 39.4)])
        arm_wing(a, [(31, 26), (37, 32), (30, 37)], [3, 2.6, 2])
    wind(a, f)
    done(a)
    if f == 3:
        a.cv.grid(0, 2, PLUME, PLUME_C).grid(40, 0, PLUME, PLUME_C)
    elif f == 4:
        a.cv.grid(3, 4, PLUME, PLUME_C).grid(0, 20, PLUME, PLUME_C).grid(6, 37, PLUME, PLUME_C).grid(40, 1, PLUME, PLUME_C)
    return a


# ================================================================ 저장
MOBS: dict[str, Callable[[int], Big]] = {"squirrel": squirrel, "pheasant": pheasant}


if __name__ == "__main__":
    bind("mobs_meadow", MOBS)
