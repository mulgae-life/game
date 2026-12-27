"""곁 사냥터 "지워진 들판": 깨진 메뚜기, 깨진 장끼, 깨진 청개구리, 깨진 늑대와 왕 깨진 외엄니, 늦은 엄니 노리개.

실행: python3 tools/art/den_blankfield.py [--preview 폴더]
결과: public/assets/mobs_blankfield.png/json(48x48, 다섯 칸씩 네 줄)
      public/assets/boss_xtusk.png/json(160x128, 여덟 칸 한 줄)
몹의 칸은 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다.
성한 몹(mobs_wild, mobs_meadow, den_frogpond, den_wolfden)과 외엄니(boss_beasts)의 붓을 가져다 쓴다.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

from boss_beasts import BOAR, BOAR_FAR, BOAR_LIT, GREY, RIDGE, Beast, arrow, boar_leg, moss
from boss_kit import Big, finish, plug, polar
from den_crocriver import blob, over, part, slab, star, streak
from den_frogpond import HAND, tree_head, tree_limb
from den_graveyard import Quick
from den_wolfden import ASH, ASH_FAR, HANG, hind, wolf_arm, wolf_head
from mob_kit import WHITE, Pt, Ramp, along, face, paint, spline
from mobs_meadow import MANTLE, NECK, collar, cock_torso, shank
from mobs_wild import HOP, HOPPER_C, feeler, small_arm, spring_leg
from pix import INK, PAL, Cv, off_palette, rgba, save, sheet

P = PAL
IV, HAIR, DIRT, PAPER, ROCK, LEAF = P["ivory"], P["hair"], P["dirt"], P["paper"], P["rock"], P["leaf"]
RED, ROSE, BRASS, SKIN, LACQ = P["red"], P["rose"], P["brass"], P["skin"], P["lacquer"]
STEEL, BLUE, NIGHT, TEAL, VOID, HEAL = P["steel"], P["blue"], P["night"], P["teal"], P["void"], P["heal"]
FOOT = 45  # 몹의 발바닥 외곽선이 놓이는 줄

LG = {
    "k": INK, "w": WHITE, "i": IV[3], "I": IV[2], "y": BRASS[3], "Y": BRASS[2], "r": RED[2], "R": RED[1], "m": RED[0], "t": ROSE[1],
    "b": BLUE[3], "B": BLUE[2], "n": BLUE[1], "s": STEEL[3], "S": STEEL[2], "d": STEEL[1], "p": ROSE[2], "g": LEAF[4], "G": LEAF[2], "c": VOID[3],
}


# ---------------------------------------------------------------- 깨뜨리는 붓
def cutout(a: Big, m: np.ndarray, dx: int = 0, dy: int = 0) -> Quick:
    """그림에서 m만 오려 옮기고 저마다 외곽선을 두른다"""
    px = np.array(a.cv.im)
    px[~m] = 0
    b = Quick(a.w, a.h)
    b.cv.paste(Image.fromarray(px, "RGBA"), dx, dy)
    px = np.array(b.cv.im)
    px[FOOT if a.h == 48 else a.h - 3 :] = px[0] = px[:, 0] = px[:, -1] = 0
    b.cv.im = Image.fromarray(px, "RGBA")
    b.cv = b.cv.copy()
    return b.outline()


def shatter(a: Big, pieces: Sequence[tuple[np.ndarray, int, int]]) -> Quick:
    """(영역, 옮김 x, 옮김 y)마다 따로 오려 겹친다. 뒤에 적은 것이 위로 온다"""
    out = Quick(a.w, a.h)
    for m, dx, dy in pieces:
        out.cv.paste(cutout(a, m, dx, dy).cv, 0, 0)
    return out


def slices(a: Big, cuts: Sequence[int], moves: Sequence[tuple[int, int]]) -> Quick:
    """가로로 잘라 토막마다 어긋나게 놓는다. 아래 토막부터 깐다"""
    ys = [0, *cuts, a.h]
    return shatter(a, [((a.yy >= ys[i]) & (a.yy < ys[i + 1]), *moves[i]) for i in reversed(range(len(moves)))])


def punch(a: Big, x: int, y: int, w: int, h: int) -> None:
    """네모나게 빠진 자리. 테두리 없이 뚫어 뒤가 비친다"""
    a.cv.im.paste((0, 0, 0, 0), (x, y, x + w, y + h))


def bits(a: Big, spots: Sequence[tuple[int, int, int, Ramp]]) -> None:
    """떨어져 나온 네모 조각. (x, y, 한 변, 어두운색·밝은색)"""
    for x, y, n, (lo, hi) in spots:
        a.cv.rect(x, y, n + 2, n + 2, INK).rect(x + 1, y + 1, n, n, hi)
        a.cv.rect(x + 1, y + n, n, 1, lo).rect(x + n, y + 1, 1, n, lo)


# ---------------------------------------------------------------- 깨진 메뚜기
# 겹눈과 투구 같은 이마는 성한 메뚜기 그대로다. 입만 언제나 웃는다
X_GRIN = [
    "....WGGGGG....",
    "..WWGGGGGGg...",
    ".WWGGGGGGGGg..",
    ".WGkkkkkkGGgg.",
    "WGkRRrrrrkGgg.",
    "WGkRwwrrrkGggd",
    "WGkRwrrrmkGggd",
    "WGkrrrrmmkGgd.",
    "WGGkkkkkkGggk.",
    "kGGGGGGGGGgkd.",
    ".kkkkkkkkkkgd.",
    ".Gkwwwwwmkgd..",
    "..GkttttkGd...",
    "...GkkkkGd....",
]
X_HUM = [
    "....WGGGGG....",
    "..WWGGGGGGg...",
    ".WWGGGGGGGGg..",
    ".WGGGGGGGGGgg.",
    "WGGWWGGGGGGgg.",
    "WGGWGGGGGGGggd",
    "WkGGGGGGGkGggd",
    "WGkkGGGkkGGgd.",
    "WGGGkkkGGGggk.",
    "kGGGGGGGGGgkd.",
    ".kkkkkkkkkkgd.",
    ".Gkwwwwwmkgd..",
    "..GkttttkGd...",
    "...GkkkkGd....",
]
BAG = [
    "...kkkk...",
    "..kyYYYk..",
    ".kkkkkkkk.",
    "kbbbbbbBBk",
    "kbwbbbbBBk",
    "kbbbbbbBnk",
    "kbkkkkkkBk",
    "kbkyyyykBk",
    "kbkrrrRkBk",
    "kBkrrrRknk",
    "kBkrrRRknk",
    "kBkkkkkknk",
    "knnnnnnnnk",
    ".kkkkkkkk.",
]


def bag(a: Big, x: int, y: int, wave: float = 0) -> None:
    """제자리를 못 찾은 책가방. 양옆의 멜빵이 빈 어깨를 감은 모양 그대로 떠 있다"""
    for s, i in ((-1, 0), (1, 9)):
        over(a, lambda c, s=s, i=i: c.limb([(x + i, y + 5), (x + i + s * 1.6 + wave, y + 8), (x + i + s * 1.4 - wave, y + 13), (x + i - s, y + 15)], [0.7] * 4, [BLUE[1], BLUE[2]]))
    a.cv.grid(x, y, BAG, LG)


def hop_belly(a: Big, neck: Pt, waist: Pt, end: Pt) -> None:
    """마디 진 배와 허리에 맨 붉은 띠. 날개는 급히 베끼느라 빠졌다"""
    pts, rr = [neck, waist, end], [4.6, 5.2, 2]
    m = a.limb(pts, rr, [PAPER[0], PAPER[2], PAPER[3]], sep=INK, full=True)
    _, t = along(a, pts, rr)
    paint(a, m & ((t * 9) % 1.0 < 0.24) & (t > 0.5), PAPER[0])
    paint(a, m & (t > 0.57) & (t < 0.72), RED[2])


def hop_stand(a: Big, x: float, y: float, drop: float = 0) -> None:
    """성한 메뚜기처럼 무릎을 높이 세운 몸. (x, y)는 얼굴 가운데, drop은 엉덩이와 무릎이 내려앉은 정도"""
    # 무릎과 손이 머리 토막의 이음매에 걸리면 끄트머리만 허공에 남는다. 이음매 아래로 둔다
    spring_leg(a, (28, 33 + drop * 0.6), (39, 26 + drop), (37.4, 42.2), (34, 42.8), True, 3.2)
    small_arm(a, [(x + 1.4, y + 10), (x - 4.6, y + 14), (x - 7.6, y + 10.6)], True)
    hop_belly(a, (x + 4, y + 8), (x + 7, y + 17 - drop * 0.6), (25, 40))
    a.limb([(x + 2.4, y + 6), (x + 9, y + 8)], [4.6, 4.4], HOP, sep=INK, full=True)
    spring_leg(a, (25, 34 + drop * 0.6), (36.4, 23.4 + drop * 1.2), (31, 42.2), (25, 42.8), r=4.2)
    face(a, x, y, X_HUM if drop == 1 else X_GRIN, HOPPER_C)
    small_arm(a, [(x + 6, y + 10), (x + 2, y + 15.4), (x - 4, y + 14)])


def xhopper(f: int) -> Big:
    a = Quick(48, 48)
    if f in (0, 1):
        b = f
        feeler(a, [(18, 9 + b), (22, 6 + b), (26, 7 + b), (29, 11 + b * 3)])
        hop_stand(a, 14, 13 + b, b)
        feeler(a, [(14, 6 + b), (16, 3.4 + b), (22, 3 + b), (27, 5 + b * 3)])
        a = slices(a, (21 + b, 33), ((-4 - b, -1), (0, 0), (4, 1)))
        bag(a, 34 - b, 4 - b * 3, b * 1.6)
    elif f == 2:
        # 토막이 저마다 다른 때에 웅크려 사이가 벌어진다
        feeler(a, [(18, 15), (22, 12), (26, 12), (29, 16)])
        hop_stand(a, 14, 19, 5)
        feeler(a, [(14, 12), (16, 9), (22, 8), (27, 10)])
        a = slices(a, (27, 37), ((-6, -6), (4, -3), (-1, 1)))
        bag(a, 33, 1, -2)
        streak(a, [[(1, 25), (6, 25)], [(1, 28), (4, 28)], [(40, 39), (46, 39)], [(38, 42), (43, 42)]])
    elif f == 3:
        # 머리가 먼저 부딪고 배와 다리가 차례로 뒤따른다
        legs = Quick(48, 48)
        spring_leg(legs, (31, 31), (39, 31), (36, 41), (32, 42.6), True, 3)
        hop_belly(legs, (30, 25), (34, 30), (40, 34))
        spring_leg(legs, (31, 32), (41, 23), (43, 37), (44, 41), False, 3.8)
        mid = Quick(48, 48)
        small_arm(mid, [(22, 24), (16, 30), (10, 31)], True)
        mid.limb([(23.6, 21), (27, 23)], [4.6, 5], HOP, sep=INK, full=True)
        small_arm(mid, [(25, 26), (19, 33), (13, 36)])
        head = Quick(48, 48)
        feeler(head, [(14, 10), (20, 5), (27, 5), (33, 9)])
        face(head, 10, 17, X_GRIN, HOPPER_C)
        feeler(head, [(9, 10), (13, 5), (20, 2), (28, 3)])
        full = np.ones((48, 48), bool)
        a.cv.paste(cutout(legs, full).cv, 0, 0)
        a.cv.paste(cutout(mid, full).cv, 0, 0)
        a.cv.paste(cutout(head, full).cv, 0, 0)
        bag(a, 34, 2, 1)
        streak(a, [[(1, 5), (4, 8)], [(1, 29), (4, 26)]], BRASS[3])
        streak(a, [[(28, 45), (36, 45)], [(18, 41), (24, 41)]])
    else:
        # 배가 네모나게 깨져 나갔는데 얼굴은 웃는다
        feeler(a, [(24, 13), (28, 9), (32, 10), (34, 14)])
        a.limb([(21, 41), (15, 42.8)], [1.6, 1.2], [DIRT[1], DIRT[2]], sep=INK, full=True)
        small_arm(a, [(17, 25), (9, 25), (5, 21)], True)
        a.limb([(24, 24), (25, 32), (27, 36)], [6, 9.4, 7], [PAPER[0], PAPER[2], PAPER[3]], sep=INK, full=True)
        a.limb([(20, 22), (27, 22.6)], [4.4, 4.6], HOP, sep=INK, full=True)
        spring_leg(a, (33, 36), (42.4, 24), (39, 42.2), (33, 42.8), r=4)
        face(a, 19, 15, X_GRIN, HOPPER_C)
        feeler(a, [(19, 8), (17, 4.6), (12, 4), (8, 7)])
        a = slices(a, (22,), ((-4, -1), (0, 1)))
        # 머쓱하게 머리를 긁는다
        over(a, lambda c: small_arm(c, [(30, 25), (32, 18), (26, 13)]))
        punch(a, 19, 28, 9, 8)
        bits(a, [(10, 29, 4, (PAPER[0], PAPER[3])), (3, 32, 4, (PAPER[1], PAPER[3])), (12, 37, 2, (PAPER[0], PAPER[2])), (1, 27, 2, (PAPER[0], PAPER[2])), (5, 41, 2, (PAPER[1], PAPER[3]))])
        bag(a, 34, 1, -1)
    return a


# ---------------------------------------------------------------- 깨진 장끼
TIN = [STEEL[1], STEEL[2], STEEL[3], STEEL[4]]
FELT = [HAIR[0], HAIR[1], HAIR[2], HAIR[3]]
BEAK = [BRASS[1], BRASS[2], BRASS[3]]
CHEEK = [RED[1], RED[2], RED[3], RED[3]]

# 지난 일을 그리는 눈과, 되감기 바쁜 눈
C_EYES = {
    # 눈 둘레까지 먹선을 두르면 색안경으로 보인다
    "dream": [".kkk..kkkk.", ".wkk..wwkk.", ".wkk..wwkk.", ".www..wwww.", "..........."],
    "bliss": ["...........", "...........", "..kk...kkk.", ".k..k.k...k", "..........."],
    "keen": ["kk.......kk", ".kkk..kkkk.", ".kkw..kkww.", ".kkw..kkww.", "..........."],
    "shock": [".kkk..kkkk.", "kwwwkkwwwwk", "kwkwkkwwkwk", "kwwwkkwwwwk", ".kkk..kkkk."],
}


def film(a: Big, pts: Sequence[Pt], w: float = 3.2, run: float = 0) -> np.ndarray:
    """구멍이 줄줄이 난 활동사진 띠. run은 감긴 만큼 무늬가 흘러간 길이"""
    s = spline([a.at(*p) for p in pts], 40)
    dx, dy = a.xx[..., None] - s[:, 0], a.yy[..., None] - s[:, 1]
    d = np.hypot(dx, dy)
    j = d.argmin(-1)
    tan = np.gradient(s, axis=0)
    tan /= np.maximum(np.hypot(tan[:, 0], tan[:, 1]), 1e-6)[:, None]
    go = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(s, axis=0).T))])
    v = np.take_along_axis(dx, j[..., None], -1)[..., 0] * tan[j, 1] - np.take_along_axis(dy, j[..., None], -1)[..., 0] * tan[j, 0]
    u = go[j] + run
    m = d.min(-1) <= w
    a._sep(m, INK, True)
    paint(a, m, HAIR[1])
    paint(a, m & (np.abs(v) > w - 1.1) & (u % 3.4 < 1.7), WHITE)
    pic = m & (np.abs(v) <= w - 2)
    paint(a, pic, PAPER[3])
    paint(a, pic & (v > 0.5), PAPER[1])
    paint(a, pic & (u % 6.8 < 1.6), HAIR[1])
    return m


def reel(a: Big, x: float, y: float, r: float, turn: float, wound: float = 0) -> None:
    """필름 통. wound는 되감긴 필름의 두께"""
    if wound:
        m = blob(a, x, y, r + wound, r + wound, [HAIR[0], HAIR[1]], bias=0.1)
        k = np.hypot(a.xx - x, a.yy - y)
        paint(a, m & (np.floor(k - r) == 1), HAIR[2])
        a.px([polar((x, y), t, r + wound - 0.6) for t in range(0, 360, 20)], WHITE)
    blob(a, x, y, r, r, TIN, bias=0.05)
    k = round(r * 0.6)
    for i, j in ((k, 0), (0, k), (-k, 0), (0, -k)) if turn % 90 < 45 else ((k - 1, k - 1), (1 - k, k - 1), (1 - k, 1 - k), (k - 1, 1 - k)):
        a.stamp(x + i, y + j, [(p, q) for p in (-1, 0, 1) for q in (-1, 0, 1) if not (p and q)] + ([(1, 1)] if r > 6.5 else []), HAIR[0])


def crank(a: Big, x: float, y: float, turn: float, ln: float = 4) -> Pt:
    """통 한가운데의 손잡이. 쥐는 자리를 돌려준다"""
    q = polar((x, y), turn, ln)
    part(a, [(x, y), q], [1.1, 1.1], BEAK, 0.1)
    return q


def bowler(a: Big, x: float, y: float, rot: float = 0) -> None:
    """동그란 중절모. (x, y)는 챙 가운데"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (x, y))
    m = blob(a, x + 0.4, y - 3.4, 6.4, 5.8, FELT[1:], bias=0.16)
    band = m & (a.yy > a.at(x, y - 3.4)[1])
    paint(a, band, RED[1])
    part(a, [(x - 9, y - 1), (x - 4, y + 0.8), (x + 5, y + 0.8), (x + 9.6, y - 1)], [0.9, 1.3, 1.3, 0.9], FELT[1:], 0.25)
    a.ang, a.piv, a.off = keep


def xcock_head(a: Big, x: float, y: float, eyes: str, sway: float = 0, gape: float = 0, reach: float = 0) -> None:
    for (rx, ry), (mx, my), (tx, ty) in (((4, -2), (9, -3), (12, -7)), ((6, 1), (11, 1), (14, -2))):
        part(a, [(x + rx, y + ry), (x + mx, y + my + sway * 0.5), (x + tx, y + ty + sway)], [2.3, 1.9, 0.5], NECK, 0.1)
    blob(a, x, y, 7.8, 7, NECK, bias=0.12)
    a.ell(x + 1.4, y + 3.6, 3.2, 4.2, CHEEK)
    a.ell(x - 5, y + 3.4, 2.4, 3.8, CHEEK)
    a.ell(x - 1.4, y + 1.4, 6.6, 4.4, CHEEK, bias=0.1)
    rows = C_EYES[eyes]
    a.grid(x - 6.6, y - 1.4, rows, LG)
    if gape:
        part(a, [(x - 4, y + 5.8), (x - 8, y + 6.4 + gape), (x - 11 - reach, y + 6 + gape)], [1.7, 1.5, 0.6], BEAK, 0.05)
        a.poly([(x - 5, y + 4), (x - 10 - reach, y + 4), (x - 9 - reach, y + 5 + gape), (x - 5, y + 6)], RED[0])
        part(a, [(x - 4, y + 3.4), (x - 8, y + 3), (x - 12 - reach, y + 4)], [1.9, 1.7, 0.6], BEAK, 0.15)
    else:
        part(a, [(x - 5, y + 4), (x - 8, y + 4), (x - 11.6, y + 5.6)], [2, 1.7, 0.6], BEAK, 0.15)
        a.line([(x - 9, y + 6), (x - 5, y + 5)], BRASS[0])
    bowler(a, x + 0.4, y - 4.4, -6 + sway)


def xwing(a: Big, pts: Sequence[Pt], rr: Sequence[float], far: bool = False) -> None:
    part(a, pts, rr, MANTLE[:3] if far else MANTLE)
    x, y = pts[-1]
    blob(a, x, y, 2, 1.9, [PAPER[0], PAPER[1], PAPER[2]], bias=0.1)


def xpheasant(f: int) -> Big:
    a = Quick(48, 48)
    if f in (0, 1):
        b = f
        t = 120 if b else 30
        film(a, [(36, 34), (43, 28), (42, 20 + b), (36, 15 - b), (39, 8 - b), (45, 4 + b * 3)], 3.2, b * 2)
        shank(a, (25, 37), (25, 43), True)
        shank(a, (18, 38), (17, 43))
        cock_torso(a, [(17, 27 + b), (19, 31 + b), (24, 35)], [7, 7.6, 5])
        part(a, [(19, 24 + b), (18, 18 + b)], [4, 4.2], NECK)
        collar(a, [(12.4, 23.6 + b), (17.6, 26 + b), (24.4, 23.4 + b)])
        reel(a, 34, 35, 7.4, t)
        q = crank(a, 34, 35, t)
        xcock_head(a, 17, 15 + b, "bliss" if b else "dream", b * 2)
        xwing(a, [(25, 26 + b), (28, 33), (q[0] - 1, q[1])], [3, 2.6, 1.9])
        a = finish(a, FOOT)
    elif f == 2:
        # 풀려 있던 필름이 도로 통에 감긴다
        film(a, [(36, 27), (41, 22), (45, 21)], 3, 1)
        shank(a, (25, 39), (26, 43), True)
        shank(a, (17, 39), (15, 43))
        cock_torso(a, [(16, 31), (19, 34), (24, 37)], [7.2, 7.4, 5])
        part(a, [(18, 27), (17, 22)], [4, 4.2], NECK)
        collar(a, [(11.4, 27), (17, 29.4), (24, 27)])
        reel(a, 35, 33, 6, 60, 4)
        q = crank(a, 35, 33, 240)
        xcock_head(a, 16, 19, "keen", 2)
        xwing(a, [(24, 30), (27, 38), (q[0], q[1])], [3, 2.6, 1.9])
        a = finish(a, FOOT)
        for r, t0, t1 in ((13, 20, 60), (13, 290, 330), (13, 150, 176)):
            streak(a, [[polar((35, 33), t, r - 1) for t in np.linspace(t0, t1, 6)]])
    elif f == 3:
        # 부리로 쪼고, 풀려나온 필름이 머리 위를 넘어 채찍처럼 휘날린다
        film(a, [(38, 32), (44, 24), (41, 13), (32, 6), (21, 4), (10, 6), (3, 13)], 3.1, 3)
        shank(a, (30, 36), (37, 43), True)
        shank(a, (24, 36), (19, 43))
        cock_torso(a, [(22, 29), (26, 31), (30, 34)], [6.4, 6.8, 4.6])
        part(a, [(21, 27), (18, 24)], [4.2, 4.2], NECK)
        reel(a, 38, 34, 6.6, 75)
        xcock_head(a, 18, 24, "keen", 5, 3, 1)
        collar(a, [(20, 34), (24, 32), (27, 27)])
        xwing(a, [(28, 28), (34, 26), (39, 27)], [2.9, 2.4, 1.9])
        a = finish(a, FOOT)
        streak(a, [[(1, 24), (3, 26)], [(1, 34), (4, 32)]], BRASS[3])
        streak(a, [[(1, 20), (3, 17)], [(24, 45), (31, 45)]])
    else:
        # 앞은 밀려났는데 뒤는 아직 한 걸음 전에 서 있다
        film(a, [(33, 34), (39, 28), (38, 20), (32, 16), (34, 10), (41, 8)], 3.2, 2)
        shank(a, (25, 37), (26, 43), True)
        shank(a, (17, 38), (15, 43))
        cock_torso(a, [(17, 27), (19, 31), (25, 35)], [7, 7.8, 6.6])
        part(a, [(19, 24), (18, 18)], [4, 4.2], NECK)
        collar(a, [(12.4, 23.6), (17.6, 26), (24.4, 23.4)])
        reel(a, 33, 35, 7, 10)
        crank(a, 33, 35, 320)
        front = a.xx < 22 + (a.yy > 45)
        rear = shatter(a, [(~front & (a.yy > 5), 5, 0)])
        c = Quick(48, 48)
        shank(c, (17, 38), (13, 43))
        cock_torso(c, [(17, 27), (19, 31), (25, 35)], [7, 7.8, 6.6])
        part(c, [(19, 24), (18, 18)], [4, 4.2], NECK)
        collar(c, [(12.4, 23.6), (17.6, 26), (24.4, 23.4)])
        xwing(c, [(14, 27), (9, 32), (6, 28)], [2.6, 2.3, 1.8])
        half = shatter(c, [(front, -2, 0)])
        h = Quick(48, 48)
        xcock_head(h, 16, 15, "shock", 5, 2)
        a = rear
        a.cv.paste(half.cv, 0, 0)
        a.cv.paste(finish(h, FOOT).cv, 0, 0)
        star(a, (1, 2))
    return a


# ---------------------------------------------------------------- 깨진 청개구리
BELLY = [PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
GUARD = [NIGHT[1], NIGHT[2], NIGHT[3]]  # 계산원의 토시
CHIPS = [(LEAF[2], LEAF[4]), (BLUE[2], BLUE[4]), (DIRT[2], DIRT[4]), (RED[1], RED[3]), (TEAL[1], TEAL[3]), (BRASS[1], BRASS[3])]


DIAL = [
    "kkkkkkkkkkkkkkk",
    "kyyyyyyyyyyyyYk",
    "kykkkkkkkkkkkYk",
    "kykgggyyyrrrkYk",
    "kykgggyyyrrrkYk",
    "kykwwwwwwwwwkYk",
    "kykwwwwwwwwwkYk",
    "kykkkkkkkkkkkYk",
    "kYYYYYYYYYYYYYk",
    "kkkkkkkkkkkkkkk",
]


def gauge(a: Big, x: int, y: int, needles: Sequence[Pt] = ((9, 1),)) -> None:
    """배에 박힌 눈금판. 바늘이 붉은 끝을 지나 판 밖까지 넘어갔다. (x, y)는 가운데, needles는 축에서 바늘 끝까지.
    둥근 판은 외눈으로 보이므로 네모나게 만든다"""
    a.cv.grid(x - 7, y - 5, DIAL, LG)
    for dx, dy in needles:
        for j, c in ((-1, INK), (1, INK), (0, RED[2])):
            a.cv.line([(x, y + 2 + j), (x + dx, y + 2 + dy + j)], c)
        a.cv.px(x + dx + 1, y + 2 + dy, INK)
    a.cv.rect(x - 1, y + 1, 3, 3, INK).px(x, y + 2, BRASS[3])


def cuff(a: Big, p: Pt, q: Pt, r: float = 2.7) -> None:
    part(a, [p, q], [r, r * 0.86], GUARD, 0.12)


def bow(a: Big, x: float, y: float, h: float = 2.4) -> None:
    for s in (-1, 1):
        a.poly([(x, y), (x + s * 4, y - h), (x + s * 4, y + h)], RED[2], sep=INK, full=True)
    a.px([(x - 3, y - 1), (x + 3, y - 1)], RED[3])
    a.ell(x, y, 1.2, 1.3, [RED[1]], sep=INK, full=True)


def ball(a: Big, x: float, y: float, rx: float, ry: float) -> None:
    """부푼 배. 등은 초록이고 앞은 크림빛이다"""
    m = blob(a, x, y, rx, ry, [LEAF[2], LEAF[3], LEAF[4], HEAL[3]], bias=0.05)
    a.ell(x - rx * 0.2, y + 0.4, rx * 0.84, ry * 0.9, BELLY, clip=m, sep=LEAF[2], full=True, bias=0.1)


def xfrog(f: int) -> Big:
    a = Quick(48, 48)
    if f in (0, 1):
        b = f
        e = b * 1.2
        tree_limb(a, [(19, 12), (13, 10), (9, 7 + b), (10, 4 + b * 2)], [3.2, 2.5, 1.8, 1.5], [(-3.6, 0.4), (-1.6, -2.4), (1.6, -2.2)], True)
        tree_limb(a, [(17, 31 + b), (11 - e, 34), (11, 41.6)], [2.2, 2, 1.7], HAND, True)
        cuff(a, (10.6 - e * 0.6, 35), (11, 39))
        tree_limb(a, [(28, 11), (36, 11), (39, 7 + b), (37, 4 + b * 2)], [3.8, 3, 2, 1.6], [(-2.6, -1), (0.6, -2.4), (3.4, 0)])
        ball(a, 23, 19 + b * 0.4, 12.6 + e, 10.8 + e * 0.6)
        gauge(a, 20, 18, ((11, b * 2),))
        tree_head(a, 21.6, 34.6 + b, "sly")
        # 웃는 입을 가리지 않게 배 쪽으로 올려 맨다
        bow(a, 23, 27.4 + b, 1.6)
        tree_limb(a, [(28, 31 + b), (34 + e, 34), (33, 41.6)], [2, 2, 1.7], HAND)
        cuff(a, (34 + e * 0.6, 35), (33, 39.4))
        a = finish(a, FOOT)
        # 입꼬리에서 비어져 나온 조각
        bits(a, [(12 - b * 2, 30 + b, 4, CHIPS[5])])
        if b:
            bits(a, [(4, 38, 2, CHIPS[3])])
    elif f == 2:
        # 배가 곱절로 부풀고 바늘이 떨린다
        tree_limb(a, [(17, 9), (10, 7), (6, 5)], [3, 2.2, 1.6], [(-3, 1.4), (-2.4, -1.6), (0.6, -2.4)], True)
        tree_limb(a, [(17, 34), (10, 37), (10, 41.6)], [2.2, 2, 1.7], HAND, True)
        tree_limb(a, [(31, 9), (38, 7), (42, 5)], [3.4, 2.4, 1.7], [(-1, -2.4), (2, -1.6), (2.6, 1.6)])
        ball(a, 24, 19, 16.4, 13.6)
        gauge(a, 21, 18, ((11, -3), (11, 3)))
        tree_head(a, 22, 36, "grit")
        tree_limb(a, [(29, 35), (36, 37), (35, 41.6)], [2, 2, 1.7], HAND)
        cuff(a, (36, 37), (35, 40))
        a = finish(a, FOOT)
        streak(a, [[(2, 12), (5, 14)], [(1, 20), (4, 20)], [(2, 28), (5, 26)], [(46, 13), (43, 15)], [(46, 21), (43, 21)], [(46, 29), (43, 27)]])
    elif f == 3:
        # 삼켰던 네모 조각을 와르르 쏟는다
        tree_limb(a, [(30, 10), (24, 7), (20, 4)], [3.2, 2.4, 1.6], [(-3, 1), (-1.6, -2), (1.4, -2.2)], True)
        tree_limb(a, [(29, 32), (23, 36), (23, 41.6)], [2.2, 2, 1.7], HAND, True)
        tree_limb(a, [(37, 11), (42, 8), (44, 5)], [3.6, 2.4, 1.6], [(-2.4, -1), (0, -2.4), (1.4, 1)])
        ball(a, 35, 17, 10.4, 9)
        gauge(a, 33, 16, ((-5, -3),))
        tree_head(a, 32, 33.6, "yell")
        # 뒤집힌 얼굴이라 입이 위로 열린다
        m = blob(a, 28.6, 29.4, 5.4, 3.8, [RED[0]])
        a.ell(30.6, 30.6, 2.4, 1.6, [ROSE[1]], clip=m)
        tree_limb(a, [(39, 30), (43, 34), (41, 41.6)], [2, 2, 1.7], HAND)
        cuff(a, (43, 34), (41.4, 39))
        a = finish(a, FOOT)
        k = 0
        for x, y, n in ((24, 26, 3), (20, 21, 4), (21, 27, 3), (14, 20, 3), (14, 26, 5), (8, 22, 3), (8, 28, 4), (3, 27, 3), (3, 33, 4), (9, 35, 4), (15, 34, 3), (1, 40, 3), (6, 41, 2), (10, 41, 2), (14, 40, 3), (18, 39, 2)):
            bits(a, [(x, y, n, CHIPS[k % 6])])
            k += 1
    else:
        # 눈금판이 용수철째 튀어나온다
        tree_limb(a, [(26, 13), (20, 11), (16, 7), (18, 4)], [3.2, 2.5, 1.8, 1.5], [(-3.4, 0.4), (-1.6, -2.4), (1.6, -2.2)], True)
        tree_limb(a, [(24, 31), (17, 32), (14, 28)], [2.2, 2, 1.7], [(-3, 0.6), (-2, -2.4), (1, -3)], True)
        tree_limb(a, [(35, 12), (41, 12), (44, 8), (42, 4)], [3.8, 2.8, 2, 1.6], [(-2.6, -1), (0.4, -2.2), (2, 0.6)])
        ball(a, 31, 20, 10.4, 9.6)
        a.ell(28, 20, 5, 5, [HAIR[0], HAIR[1]], sep=LEAF[1], full=True)
        a.pose(8, (29, 34))
        tree_head(a, 29, 34.6, "hurt")
        # 풀빛 눈꺼풀에 풀빛 살이라 눈이 묻힌다. 흰자를 드러내고 눈동자를 어긋낸다
        for ex, dot in ((-5.6, ("wkkww", "wkkww", "wwwww")), (5, ("wwwww", "wwkkw", "wwkkw"))):
            a.grid(29 + ex - 2, 34.6 + 2.6, [".www.", *dot, ".www."], LG)
        a.pose()
        bow(a, 30, 29.6)
        tree_limb(a, [(37, 31), (43, 34), (42, 41.6)], [2, 2, 1.7], HAND)
        a = finish(a, FOOT)
        for i in range(5):
            over(a, lambda c, i=i: c.limb([(24.6 - i * 2.6, 17 - i * 0.4), (26 - i * 2.6, 22.6 - i * 0.4)], [0.8, 0.8], [STEEL[2], STEEL[4]]))
        gauge(a, 9, 19, ((-2, -5),))
        bits(a, [(14, 38, 3, CHIPS[1]), (7, 40, 3, CHIPS[3]), (3, 35, 2, CHIPS[5])])
        star(a, (2, 4))
    return a


# ---------------------------------------------------------------- 깨진 늑대
APRON = [BLUE[0], BLUE[1], BLUE[2], BLUE[3]]
COATING = [STEEL[1], STEEL[2], STEEL[3]]  # 털빛과 같은 물감


def draft(a: Big, m: np.ndarray, tail_x: float) -> None:
    """m 안을 칠하기 전의 연필 밑그림으로 되돌린다. 그늘이던 자리에는 빗금만 남는다.
    좁은 몸통까지 빗금을 넣으면 얼룩이 되므로 넓은 꼬리(tail_x 오른쪽)에만 굵게 넣는다"""
    px = np.array(a.cv.im)
    on = m & (px[:, :, 3] > 0)
    ink = (px == np.array(rgba(INK))).all(-1)
    lum = px[:, :, :3].astype(int).sum(-1)
    x, y = a.xx.astype(int), a.yy.astype(int)
    paint(a, on & ~ink, WHITE)
    paint(a, on & ~ink & (lum < 200) & ((x + y) % 3 == 0), STEEL[3])
    paint(a, on & ~ink & (lum < 420) & (a.xx > tail_x) & ((x + y) % 4 == 0), STEEL[3])
    paint(a, on & ink, STEEL[1])


def wet_edge(a: Big, at: Sequence[Pt], seed: int) -> np.ndarray:
    """붓질이 멎은 자리. 붓털 자국만큼 들쭉날쭉하다. at은 (y, x) 경계"""
    ys = [p[0] for p in at]
    xs = [p[1] for p in at]
    rng = np.random.default_rng(seed)
    jag = np.repeat(rng.integers(-2, 4, a.h // 2 + 1), 2)[: a.h]
    line = np.interp(np.arange(a.h), ys, xs) + jag
    return a.xx > line[:, None]


def big_brush(a: Big, p: Pt, deg: float, ln: float = 20) -> None:
    """p에서 deg 쪽으로 뻗은 큰 붓. 붓끝에 털빛 물감이 묻었다"""
    q = polar(p, deg, ln)
    part(a, [p, q], [1.2, 1.4], [LACQ[1], LACQ[3], LACQ[4]], 0.15)
    part(a, [q, polar(q, deg, 3)], [2, 2.4], BEAK, 0.1)
    t = polar(q, deg, 11)
    m = part(a, [polar(q, deg, 4), polar(q, deg, 7), t], [2.8, 3.4, 0.8], [IV[1], IV[2], IV[3]], 0.1)
    ux, uy = math.cos(math.radians(deg)), -math.sin(math.radians(deg))
    c = a.at(*polar(q, deg, 6))
    wet = m & ((a.xx - c[0]) * ux + (a.yy - c[1]) * uy > np.floor((a.xx + a.yy) % 2))
    a.limb([polar(q, deg, 4), polar(q, deg, 7), t], [2.8, 3.4, 0.8], COATING, clip=wet, bias=0.2)


SPLASH = [(0, 0), (1, 0), (-1, 1), (0, 1), (1, 1), (2, 1), (0, 2), (1, 2), (1, 3), (3, 0)]


def apron(a: Big, x: float, y: float, h: float, strap: Sequence[Pt], lean: float = 0) -> np.ndarray:
    """목에 건 앞치마. 좁은 가슴받이, 허리끈, 넓은 치마, 주머니를 갖춰야 자루로 보이지 않는다.
    (x, y)는 가슴받이 위 가운데, h는 길이, lean은 밑단이 쏠리는 쪽"""
    s = part(a, strap, [1] * len(strap), [BLUE[1], BLUE[2]], 0.1)

    def at(u: float, v: float) -> Pt:
        return x + u + lean * v, y + h * v

    m = slab(a, [at(-4.4, 0), at(4.4, 0), at(4.8, 0.34), at(7.8, 0.44), at(8, 0.94), at(6, 1), at(-6, 1), at(-7.6, 0.94), at(-7, 0.44), at(-4.6, 0.34)], APRON, 4, False, 0.14)
    a.line([at(-7, 0.42), at(7.6, 0.42)], BLUE[0], m)
    a.line([at(-7, 0.35), at(7.6, 0.35)], BLUE[4], m)
    a.line([at(-3, 0.66), at(-3, 0.9), at(3, 0.9), at(3, 0.66), at(-3, 0.66)], BLUE[0], m)
    # 물감 얼룩
    a.stamp(*at(-2, 0.07), SPLASH, RED[2])
    a.stamp(*at(4.6, 0.52), SPLASH, BRASS[3])
    a.stamp(*at(-6, 0.74), SPLASH[:8], IV[3])
    a.px([at(1.4, 0.18), at(2.4, 0.18)], IV[3])
    m = m | s
    return m | np.roll(m, 1, 0) | np.roll(m, -1, 0) | np.roll(m, 1, 1) | np.roll(m, -1, 1)


def sketch_marks(a: Big, balls: Sequence[tuple[float, float, float]]) -> None:
    """흰 털옷이 아니라 밑그림으로 보이게 한다. 관절마다 잡아 둔 동그라미를 남기고 외곽선의 필압을 고르지 않게 한다"""
    px = np.array(a.cv.im)
    white, edge = (px == np.array(rgba(WHITE))).all(-1), (px == np.array(rgba(STEEL[1]))).all(-1)
    for x, y, r in balls:
        d = np.hypot(a.xx - x, a.yy - y)
        paint(a, white & (np.abs(d - r) < 0.5), STEEL[3])
        paint(a, white & ((np.abs(a.xx - x) < 0.5) & (np.abs(a.yy - y) < 1.6) | (np.abs(a.yy - y) < 0.5) & (np.abs(a.xx - x) < 1.6)), STEEL[2])
    paint(a, edge & (a.xx > 0) & (a.xx < a.w - 1) & ((a.xx * 0.7 + a.yy) % 9 < 2.4), STEEL[2])


def pencil_part(a: Big, pts: Sequence[Pt], rr: Sequence[float]) -> None:
    b = Quick(a.w, a.h)
    b.limb(pts, rr, [STEEL[3], WHITE, WHITE], bias=0.1)
    b.cv.outline(STEEL[1])
    a.cv.paste(b.cv, 0, 0)


W_PROUD = [
    "kk.....kkk",
    ".kkk.kkkk.",
    ".wkkk.wwkk",
    ".wkkk.wwkk",
    "..kk...kk.",
]
W_BLINK = [
    "kk.....kkk",
    ".kkk.kkkk.",
    "..........",
    "k..k.k...k",
    ".kk...kkk.",
]
W_KEEN = [
    "kk......kk",
    ".kkkk.kkk.",
    ".wkkkkkkww",
    ".wkk..kkww",
    "..k....kk.",
]


def xwolf(f: int) -> Big:
    a = Quick(48, 48)
    if f in (0, 1):
        b = f
        hind(a, (20, 32), (15, 37), (16, 43), ASH_FAR, 3.8)
        wolf_arm(a, [(15, 25 + b), (8.4, 28 + b), (6.6, 34 + b)], HANG, True)
        part(a, [(20, 24 + b), (24, 33)], [7.4, 6.6], ASH)
        part(a, [(29, 36), (36, 40), (41, 38), (44.6, 33 - b), (44, 28 - b * 3)], [2.4, 3.2, 3.2, 2.4, 0.6], ASH)
        hind(a, (28, 33), (32.6, 38), (29, 43), ASH, 4.4)
        ap = apron(a, 17.6, 25 + b, 15 - b, [(13.6, 25 + b), (18, 22 + b)])
        wolf_head(a, 17, 16.6 + b, W_BLINK if b else W_PROUD, smile=1.4, lick=True)
        a = finish(a, FOOT)
        draft(a, wet_edge(a, [(0, 23), (22, 24), (34, 26), (39, 24), (47, 23)], 3) & ~ap, 34)
        # 아직 밑그림인 손으로 제 몸을 칠할 붓을 말아 쥐었다
        over(a, lambda c: big_brush(c, (36, 37 - b), 82 - b * 9, 15))
        pencil_part(a, [(27, 26 + b), (32.6, 32 + b), (38, 28 - b)], [3, 2.6, 2.4])
        pencil_part(a, [(37, 27.6 - b), (38.2, 27 - b)], [2.9, 2.9])
        sketch_marks(a, [(28.6, 36.4, 4.6)])
    elif f == 2:
        # 붓을 번쩍 치켜든다
        hind(a, (21, 36), (15, 39), (15, 43), ASH_FAR, 3.8)
        wolf_arm(a, [(16, 31), (9, 33), (7, 38)], HANG, True)
        part(a, [(20, 30), (25, 36)], [7.4, 6.8], ASH)
        part(a, [(29, 37), (36, 40), (42, 37), (44, 30), (42, 25)], [2.4, 3.4, 3.4, 2.4, 0.6], ASH)
        hind(a, (29, 36), (33.6, 40), (30, 43), ASH, 4.6)
        ap = apron(a, 18.4, 29.4, 13.6, [(14.4, 30), (18, 28)])
        wolf_head(a, 17, 22.4, W_KEEN, smile=1.4, teeth=True)
        a = finish(a, FOOT)
        draft(a, wet_edge(a, [(0, 23), (28, 24), (38, 27), (47, 24)], 5) & ~ap, 35)
        over(a, lambda c: big_brush(c, (38.6, 21), 122, 12))
        pencil_part(a, [(27, 28), (36, 28), (37, 18)], [3, 2.6, 2.4])
        pencil_part(a, [(36.6, 17), (37.4, 16)], [2.9, 2.9])
        sketch_marks(a, [(30, 37.6, 4)])
        streak(a, [[(17, 3), (20, 1)], [(14, 7), (15, 5)], [(43, 6), (45, 9)]])
    elif f == 3:
        part(a, [(37, 29), (42, 26), (45, 19), (43, 11)], [2.6, 3.4, 2.8, 0.7], ASH)
        hind(a, (34, 32), (40, 35), (45, 34), ASH_FAR, 3.6, -1)
        part(a, [(25, 24), (30, 27), (35, 31)], [7, 7.2, 5.6], ASH)
        hind(a, (34, 34), (36, 39), (42, 43), ASH, 4.4, -1)
        ap = apron(a, 24, 27, 14, [(20, 27), (23, 21)], 2)
        wolf_head(a, 27, 14, W_KEEN, 2, 4, gape=9, ln=9)
        wolf_arm(a, [(27, 29), (19, 34), (10, 35)], [(-4.4, -1.6), (-4.6, 1), (-2, 3.8)])
        a = finish(a, FOOT)
        draft(a, wet_edge(a, [(0, 30), (22, 30), (34, 32), (47, 31)], 7) & ~ap, 38)
        sketch_marks(a, [(34, 34, 4)])
        # 할퀸 자리마다 굵은 붓 자국이 남는다. 주둥이를 가리지 않게 뒤에 깐다
        back = Quick(48, 48)
        for x in (0, 4.6, 9.2):
            over(back, lambda c, x=x: c.limb([(10 + x, 2.4), (5 + x * 0.9, 8), (2.8 + x * 0.6, 17), (3.6 + x * 0.6, 28)], [0.6, 1.4, 1.5, 0.6], [STEEL[2], STEEL[3], STEEL[4]], bias=0.1))
        a.under(back)
        streak(a, [[(20, 45), (30, 45)]])
    else:
        # 칠이 후두두 벗겨져 얼굴만 남았다
        hind(a, (22, 34), (17, 38), (15, 43), ASH_FAR, 3.8, 3)
        wolf_arm(a, [(18, 27), (10, 27), (6, 21)], [(-3.6, -2), (-3, -3.6), (1, -4)], True)
        part(a, [(22, 26), (25, 34)], [7.4, 6.8], ASH)
        part(a, [(29, 35), (36, 39), (42, 36), (45, 29)], [2.4, 3.4, 3, 0.7], ASH)
        hind(a, (29, 34), (34, 38), (31, 43), ASH, 4.4)
        ap = apron(a, 20.4, 27.6, 14.4, [(16.4, 28), (20, 25)])
        wolf_arm(a, [(30, 27), (37, 26), (40, 20)], [(-1.6, -4.2), (1.6, -4.2), (3.6, -2)])
        wolf_head(a, 21, 17, W_OUCH, 8, 5, ln=7.6, legend=LG)
        a = finish(a, FOOT)
        draft(a, (wet_edge(a, [(0, 22), (12, 25), (22, 24), (26, 8), (28, 0), (47, 0)], 9)) & ~ap, 35)
        sketch_marks(a, [(30.4, 36.6, 4)])
        for x, y, r in ((3, 32, 20), (8, 38, -30), (36, 8, 40), (43, 12, 10)):
            over(a, lambda c, x=x, y=y, r=r: c.limb([polar((x, y), r, 2), polar((x, y), r + 180, 2)], [1.4, 0.8], [STEEL[1], STEEL[2], STEEL[3]], bias=0.1))
    return a


# 네모 테를 두르면 안경으로 보인다
W_OUCH = [
    "kksss.sskk",
    "skkss.skks",
    "sskks.kkss",
    "skkss.skks",
    "kksss.sskk",
]


MOBS: dict[str, Callable[[int], Big]] = {"xhopper": xhopper, "xpheasant": xpheasant, "xfrog": xfrog, "xwolf": xwolf}


# ================================================================ 깨진 외엄니
KW, KH, KING_X = 160, 128, 82
KFOOT = KH - 3
KING_COLS = ["idle", "breathe", "ready", "strike", "cast", "hurt", "stuck", "hang"]
# 몸을 다섯 줄로 가르는 높이. 이음매가 눈과 귀 끝, 꼬리 밑동을 비켜 가게 칸마다 고른다
CUTS = {
    "idle": (57, 73, 91, 105), "breathe": (57, 74, 93, 107), "ready": (58, 73, 87, 104), "strike": (50, 72, 88, 103),
    "hurt": (54, 66, 90, 106), "stuck": (47, 72, 88, 103), "hang": (44, 59, 76, 91),
}
SHADE = NIGHT[2]


class Copy(Beast):
    """성한 외엄니의 좌표(112x96)로 그리면 base만큼 옮겨 큰 칸에 놓는다"""

    def __init__(self, base: Pt = (18, 35)):
        super().__init__(KW, KH)
        self.base = base

    def at(self, x: float, y: float) -> Pt:
        p = super().at(x, y)
        return p[0] + self.base[0], p[1] + self.base[1]


X_NEAR = [
    "...kkkkkk...",
    ".kkwwwwwwkk.",
    ".kwwwwwwwwk.",
    "kwyyyywwwwwk",
    "kwykkywwwwwk",
    "kwykkywwwwwk",
    "kwyyyywwwwIk",
    ".kwwwwwwwIk.",
    ".kkwwwwIIkk.",
    "...kkkkkk...",
]
X_FAR = [
    "...kkkk...",
    ".kkwwwwkk.",
    ".kwwyyyyk.",
    "kwwwykkywk",
    "kwwwykkywk",
    "kwwwyyyywk",
    "kwwwwwwwwk",
    ".kwwwwwwk.",
    ".kkwwwwkk.",
    "...kkkk...",
]
X_FSTOP = [r if "y" not in r else "kwwwkkwwwk" if r.count("k") > 3 else r.replace("y", "w") for r in X_FAR]
X_LID = [
    "............",
    "............",
    "............",
    "............",
    "............",
    "k..........k",
    "kk........kk",
    ".kkk....kkk.",
    "...kkkkkk...",
    "............",
]
X_CROSS = [
    "............",
    "..kk....kk..",
    "..kkk..kkk..",
    "....kkkk....",
    ".....kk.....",
    "....kkkk....",
    "..kkk..kkk..",
    "..kk....kk..",
    "............",
]
X_STOP = [
    "...kkkkkk...",
    ".kkwwwwwwkk.",
    ".kwwwwwwwwk.",
    "kwwwwwwwwwwk",
    "kwwwwkkwwwwk",
    "kwwwwkkwwwwk",
    "kwwwwwwwwwIk",
    ".kwwwwwwwIk.",
    ".kkwwwwIIkk.",
    "...kkkkkk...",
]


def xhead(a: Copy, gape: float = 0, eye: str = "o", ear: float = 0) -> None:
    """성한 외엄니의 머리를 뒤집힌 줄 모르고 베꼈다. 긴 엄니는 먼 쪽에, 부러진 엄니는 가까운 쪽에 있다.
    두 눈은 서로 다른 데를 본다. gape는 턱이 벌어진 각도, ear는 귀가 눕는 정도"""
    ca, sa = math.cos(math.radians(gape)), math.sin(math.radians(gape))

    def jaw(x: float, y: float) -> Pt:
        dx, dy = x - 37, y - 62
        return 37 + ca * dx + sa * dy, 62 - sa * dx + ca * dy

    a.mass([("l", [(32, 41), (30 + ear * 0.6, 34), (31 + ear, 27 + ear * 0.3)], [4.4, 3.8, 0.8], 0)], BOAR_FAR, sep=INK, full=True)
    # 콧등 너머로 솟은 먼 눈
    a.mass([("e", 17, 48, 7, 7, 0, 0)], BOAR_FAR, sep=INK, full=True)
    if eye in ("-", "x"):
        a.ell(16.6, 47, 5, 4, [DIRT[4], DIRT[5]], bias=0.3)
        a.grid(12, 40 if eye == "-" else 42, [r[1:-1] for r in X_LID] if eye == "-" else [r[1:-1] for r in X_CROSS], LG)
    else:
        a.grid(11.6, 42.2, X_FAR if eye == "o" else X_FSTOP, LG)
    # 먼 쪽의 긴 엄니. 코앞으로 크게 휘어 오른다
    t = [jaw(18, 67), jaw(4, 71), jaw(-5.6, 62), jaw(-6, 48), jaw(-0.6, 38)]
    a.mass([("l", t, [3.6, 4.6, 4.2, 3, 0.7], 0)], IV, sep=INK, full=True, bias=0.12)
    a.mass([("l", [(39, 63), jaw(26, 69), jaw(12, 69.4)], [9, 4.8, 3.2], 0)], BOAR[:3], sep=INK, full=True, bias=-0.1)
    if gape:
        a.poly([(38, 58), (10, 65), jaw(9.6, 67), jaw(18, 68), jaw(30, 67)], RED[0], sep=INK, full=True)
    if gape > 12:
        a.mass([("l", [jaw(31, 64), jaw(22, 64.6), jaw(14, 63.4)], [2.4, 2.4, 1.6], 0)], [RED[1], RED[2], ROSE[1]])
    a.spikes([(50, 45, 9, 5, 4), (51, 51, 8, 9, 4), (47, 59, 7, 10, 4)], DIRT[1], DIRT[0])
    head = a.mass(
        [
            ("e", 37, 50, 15, 15, 0, 2),
            ("l", [(33, 53), (21, 59.5), (9, 63.5)], [12, 8.2, 6.4], 2),
            ("e", 38, 60, 11, 10, 0, 4),
            ("e", 28, 47.5, 8, 5, -24, 9),
        ],
        BOAR_LIT, sep=DIRT[0], full=True, coat=(lambda x, y: -8 if x < 24 else 34, 7, 1.4, 4.2, 0.22, 11), bias=-0.12,
    )
    a.mass([("e", 5.8, 63.5, 3.6, 7, -16, 0)], [SKIN[0], SKIN[1], SKIN[2]], sep=INK, full=True)
    a.stamp(5, 61, [(0, 0), (1, 0), (0, 1), (1, 1), (0, 2)], INK)
    a.stamp(6, 66, [(0, 0), (1, 0), (1, 1)], INK)
    for x, y, n in ((11, 57.6, 4), (14, 56.6, 5)):
        a.line([(x, y), (x + 1, y + n)], DIRT[1], head)
    if gape > 12:
        # 아랫니까지 그리면 이음매에 잘려 흰 패로 보인다
        for x in (12, 17):
            a.poly([(x, 69), (x + 2.6, 68.4), (x + 1.2, 71.6)], IV[3])
    a.line([(11, 69.6), (22, 68), (30, 64), (33, 60)] if gape < 13 else [(11, 69.6), (22, 68), (30, 67), (34, 70)], INK)
    back = [(52, 52, 6, 7, 3), (50, 57, 6, 9, 3.2), (46, 62, 5, 10, 3.2), (41, 66, 3, 10, 3.2), (35, 68, 1, 9, 3)]
    a.spikes(back, GREY[1], GREY[0], sep=DIRT[0])
    a.spikes([(x - 3, y - 1.6, dx * 0.9, dy * 0.8, w * 0.9) for x, y, dx, dy, w in back], GREY[2], GREY[1])
    # 가까운 쪽의 부러진 엄니
    snap = [jaw(*p) for p in ((15, 66), (17, 62.6), (19, 66), (21.4, 61.6), (23.4, 65.6), (25.6, 63.4), (27, 65), (36, 60), (36, 76), (14, 78))]
    a.mass([("l", [jaw(31, 66.4), jaw(24.6, 69), jaw(21.4, 61)], [3.4, 4, 4.4], 0)], IV, sep=INK, full=True, bias=0.12, clip=a.poly_mask(snap))
    # 부러진 단면의 누런 속
    a.px([jaw(*p) for p in ((17.4, 65), (18.4, 67), (20.6, 65), (21.6, 64), (22.6, 66.4), (24.4, 66.4), (25.6, 65.4))], PAPER[1])
    a.mass([("l", [(46, 42), (48 + ear * 0.6, 35 + ear * 0.2), (53 + ear, 27 + ear * 0.6)], [4.8, 4.8, 0.7], 0)], BOAR, sep=INK, full=True, bias=-0.05)
    a.mass([("l", [(46.4, 41), (48.4 + ear * 0.6, 35.6 + ear * 0.2), (51.4 + ear, 31 + ear * 0.6)], [2, 2.2, 0.6], 0)], [SKIN[0], SKIN[1]])
    if eye in ("-", "x"):
        # 갈색 얼굴에 먹선만 그으면 안 보인다. 밝은 눈꺼풀을 먼저 깐다
        a.ell(30, 50.4, 6.4, 5, [DIRT[4], DIRT[5]], bias=0.3)
        a.grid(24, 43 if eye == "-" else 46, X_LID if eye == "-" else X_CROSS, LG)
    else:
        a.grid(24, 45, X_NEAR if eye == "o" else X_STOP, LG)
    up = 0 if eye == "o" else 2
    a.spikes([(29, 45 - up, -8, 1.4 - up, 2), (34, 43.6 - up, -8, 1.4 - up, 2.4), (39, 44 - up, -6, 1 - up, 2.4)], GREY[2], GREY[1], sep=DIRT[0])


def xbody(a: Copy, wind: float = 0, tail: float = 0, seed: int = 21) -> np.ndarray:
    """성한 외엄니의 몸통. 털빛, 이끼, 박힌 화살까지 그대로 베꼈다"""
    a.limb([(97, 45), (103, 43 - tail), (106 + tail * 0.4, 48 - tail * 2), (105, 56 - tail * 3)], [2.2, 1.7, 1.5, 1], BOAR[:2], sep=INK, full=True)
    a.spikes([(105, 55 - tail * 3, 1.6, 8 if tail < 3 else -8, 2.4)], HAIR[3], HAIR[2])
    body = a.mass(
        [("e", 57, 42, 24, 26, -8, 4), ("e", 48, 55, 18, 20, 0, 6), ("e", 70, 50, 24, 21, 0, 0), ("e", 87, 54, 15, 20, 8, 5)],
        BOAR_LIT, sep=INK, full=True, coat=(lambda x, y: 62 - 0.35 * (x - 50), 9, 1.7, 5, 0.3, seed), bias=-0.12, blend=0.16,
    )
    a.spikes([(x, 67.5, 5, 6, 2.6) for x in (56, 62, 68, 74)], DIRT[1], DIRT[0])
    mane(a, RIDGE, wind)
    a.spikes([(60, 38, 7, 8, 3), (65, 46, 6, 9, 3), (64, 55, 5, 9, 3)], DIRT[2], DIRT[1])
    moss(a, body, [(79, 90, 9), (83, 102, 10)], 2)
    arrow(a, 74, 28, -54 + 14 * wind, 21, True)
    return body


def mane(a: Copy, ridge: Sequence[tuple[float, float, float]], wind: float = 0) -> None:
    def lean(x: float, n: float) -> Pt:
        return (x - 48) * 0.28 + wind * n * 0.8, -n * (1 - 0.3 * wind)

    a.spikes([(x + 3, y + 1, lean(x, n)[0] + 1, lean(x, n)[1], 3) for x, y, n in ridge[1:-1]], HAIR[2], HAIR[1])
    a.mass([("l", [(x, y + 5) for x, y, _ in ridge[::2]] + [(ridge[-1][0], ridge[-1][1] + 5)], [2.4, 4, 4.6, 4, 2.4], 0)], HAIR[1:], bias=-0.1)
    a.spikes([(x + 1, y + 7, 5, 6 + n * 0.3, 3) for x, y, n in ridge[2:]], HAIR[2], HAIR[1])
    a.spikes([(x, y + 3, lean(x, n)[0] - 1 + wind * 2, lean(x, n)[1], 3) for x, y, n in ridge], HAIR[3], HAIR[2])


def limbs(a: Copy, near: bool, front: tuple[Sequence[Pt], float] | None, hind_: tuple[Sequence[Pt], float]) -> None:
    boar_leg(a, hind_[0], [14, 5.4, 3.8] if near else [9, 4.6, 3.4], not near, hind_[1])
    if front:
        boar_leg(a, front[0], [11, 6, 4.2] if near else [8, 5, 3.6], not near, front[1])


def sweep(px: np.ndarray, least: int) -> None:
    """잘린 자리에서 떨어져 나온 부스러기를 지운다"""
    left = px[:, :, 3] > 0
    for y0, x0 in np.argwhere(left):
        if not left[y0, x0]:
            continue
        left[y0, x0] = False
        blob_ = [(int(y0), int(x0))]
        for y, x in blob_:
            for q in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= q[0] < left.shape[0] and 0 <= q[1] < left.shape[1] and left[q]:
                    left[q] = False
                    blob_.append(q)
        if len(blob_) < least:
            for q in blob_:
                px[q] = 0


def tear(a: Beast, cuts: Sequence[int], moves: Sequence[int]) -> Beast:
    """몸을 가로줄로 갈라 저마다 밀고, 이음매마다 먹선을 넣는다"""
    px = np.array(a.cv.im)
    out = np.zeros_like(px)
    ys = [0, *cuts, a.h]
    for i, dx in enumerate(moves):
        band = np.zeros_like(px)
        band[ys[i] : ys[i + 1]] = px[ys[i] : ys[i + 1]]
        band = np.roll(band, dx, 1)
        if dx > 0:
            band[:, :dx] = 0
        elif dx < 0:
            band[:, dx:] = 0
        if i:
            seam = band[ys[i]]
            seam[seam[:, 3] > 0] = rgba(INK)
        out |= band
    out[KFOOT:] = out[0] = out[:, 0] = out[:, -1] = 0
    sweep(out, 16)
    b = Quick(a.w, a.h)
    b.cv.paste(Image.fromarray(out, "RGBA"), 0, 0)
    plug(b, 2)
    return b.outline()


def lag(a: Beast, m: np.ndarray, dx: int, dy: int = 0) -> None:
    """반 박자 늦은 제 그림자. 바둑판 점으로만 찍어 몸 뒤에 깐다"""
    s = np.zeros_like(m)
    h, w = m.shape
    s[max(0, dy) : h + min(0, dy), max(0, dx) : w + min(0, dx)] = m[max(0, -dy) : h - max(0, dy), max(0, -dx) : w - max(0, dx)]
    s[KFOOT + 1 :] = s[0] = s[:, 0] = s[:, -1] = False
    s &= ~a._alpha() & ((a.xx + a.yy) % 2 == 0)
    paint(a, s, SHADE)


def spinner(a: Beast, x: float, y: float, head: int | None, r: float = 10) -> None:
    """둥글게 도는 점 여덟. head가 앞선 점이고 None이면 멎었다"""
    fade = [WHITE, WHITE, STEEL[4], STEEL[3], STEEL[3], STEEL[2], STEEL[2], STEEL[1]]
    for i in range(8):
        k = 0 if head is None else (head - i) % 8
        c = BRASS[3] if head is None else fade[k]
        n = 2.3 if head is None or k < 3 else 1.6
        over(a, lambda b, i=i, c=c, n=n: b.ell(*polar((x, y), 90 - i * 45, r), n, n, [c]))


GLASS = [
    "kkkkkkkkkkkkkkk",
    "kyyyyyyyyyyyYYk",
    "kkkkkkkkkkkkkkk",
    "..kswwsssssdk..",
    "..kswwsssssdk..",
    "..koooooooodk..",
    "..kwoooooookk..",
    "...kwoooook....",
    "....kwoook.....",
    ".....kwok......",
    ".....ksok......",
    "....kssosk.....",
    "...kwssossk....",
    "..kwsssossdk...",
    "..kwssooosdk...",
    "..kwsooooodk...",
    "..koooooooodk..",
    "kkkkkkkkkkkkkkk",
    "kyyyyyyyyyyyYYk",
    "kkkkkkkkkkkkkkk",
]


def wall(a: Beast, x0: int, y0: int, x1: int) -> None:
    """네모난 벽 조각. 왼쪽 위 귀퉁이는 네모 칸째로 빠졌다"""
    b = Beast(KW, KH)
    b.cv.rect(x0, y0, x1 - x0, KFOOT - y0, ROCK[1])
    ramp = [ROCK[2], ROCK[3], ROCK[4], ROCK[5]]
    for j, y in enumerate(range(y0, KFOOT, 12)):
        for x in range(x0 - (j % 2) * 9, x1, 18):
            l, r = max(x, x0), min(x + 17, x1)
            h = min(11, KFOOT - y)
            if r - l < 3:
                continue
            c = 1 + (x * 7 + j * 5) % 3 % 2
            b.cv.rect(l, y, r - l, h, ramp[c]).rect(l, y, r - l, 1, ramp[c + 1]).rect(l, y, 1, h, ramp[c + 1])
            b.cv.rect(l, y + h - 1, r - l, 1, ramp[c - 1]).rect(r - 1, y, 1, h, ramp[c - 1])
            b.cv.rect(l + 4 + (j * 5 + x) % 5, y + 5, 3, 1, ramp[c - 1])
    for i, j, w, h in ((0, 0, 14, 7), (0, 7, 7, 7), (x1 - x0 - 7, 0, 7, 7), (0, KFOOT - y0 - 40, 6, 7)):
        punch(b, x0 + i, y0 + j, w, h)
    b.outline()
    a.cv.paste(b.cv, 0, 0)


def kick(a: Beast) -> None:
    """헛도는 뒷다리. 지나간 다리를 바둑판 점으로 남기고 도는 줄을 긋는다"""
    for foot, ang in (((122, 116), 0), ((146, 98), -70)):
        g = Copy((0, 0))
        x, y = foot
        boar_leg(g, [(110, 86), ((110 + x) / 2 + 4, (86 + y) / 2), foot], [10, 5.4, 3.8], False, ang)
        lag(a, g._alpha(), 0)
    for t0, t1, r in ((-78, -54, 40), (-20, 4, 44), (24, 40, 42)):
        streak(a, [[polar((108, 84), t, r) for t in np.linspace(t0, t1, 9)]])


def roller(x: float, y: float, turn: float) -> Copy:
    """몸을 공처럼 말아 구르는 모습"""
    a = Copy((0, 0))
    a.pose(turn, (x, y))
    rim_ = [polar((x, y), t, 24) for t in range(-30, 176, 17)]
    a.spikes([(px, py, (px - x) * 0.42 + (py - y) * -0.2, (py - y) * 0.42 + (px - x) * 0.2, 4) for px, py in rim_], HAIR[3], HAIR[2], sep=INK)
    body = a.mass([("e", x, y, 27, 26, 0, 0)], BOAR_LIT, sep=INK, full=True, coat=(lambda u, v: math.degrees(math.atan2(v - y, u - x)) + 90, 9, 1.7, 5, 0.3, 21), bias=-0.1)
    a.limb([polar((x, y), t, 22.6) for t in range(0, 171, 17)], [2, *([3.4] * 9), 2], HAIR[1:], bias=-0.05)
    for t in (-62, -40, -18):
        hx, hy = polar((x, y), t, 22)
        boar_leg(a, [polar((x, y), t + 4, 9), (hx, hy)], [6, 4.4], False, -t - 60)
    # 배에 파묻은 머리
    a.mass([("e", x - 9, y + 5, 14, 13, 0, 2), ("l", [(x - 11, y + 8), (x - 14, y + 16), (x - 11, y + 21)], [10, 7, 6], 3)], BOAR_LIT, sep=DIRT[0], full=True,
           coat=(70, 7, 1.4, 4.2, 0.22, 11), bias=-0.05)
    a.mass([("e", x - 9, y + 23, 6.4, 3.6, -8, 0)], SKIN[:3], sep=INK, full=True)
    a.stamp(x - 12, y + 23, [(0, 0), (1, 0)], INK)
    a.stamp(x - 8, y + 23, [(0, 0), (1, 0)], INK)
    a.mass([("l", [(x - 20, y + 17), (x - 27, y + 15), (x - 30, y + 6), (x - 26, y - 2)], [3, 3.6, 2.8, 0.7], 0)], IV, sep=INK, full=True, bias=0.12)
    a.mass([("l", [(x - 2, y - 5), (x + 3, y - 10), (x + 9, y - 12)], [4.4, 4.4, 0.7], 0)], BOAR, sep=INK, full=True)
    ex, ey = a.at(x - 13, y + 1)
    a.pose()
    a.grid(ex - 6, ey - 5, X_NEAR, LG)
    return a


GAPS: dict[str, tuple[int, ...]] = {
    # 셋째와 넷째 줄 사이가 4px를 넘으면 엄니 끝이 떨어져 떠 있는 토막이 된다
    "idle": (4, -5, 0, 4, -1), "breathe": (-4, 4, -2, 2, -1), "ready": (6, -4, 1, 5, -1), "strike": (4, -4, 0, 3, -2),
    "hurt": (9, -7, 2, -2, 5), "stuck": (4, -4, 4, -3, 2), "hang": (5, -4, 0, 4, 0),
}


def xtusk_body(name: str) -> Beast:
    """이음매가 어긋난 몸까지. 그림자와 머리 위의 것은 나중에 얹는다"""
    if name == "cast":
        out = Quick(KW, KH)
        out.cv.im.paste((0, 0, 0, 0), (0, 0, KW, KH))
        for i, (x, turn) in enumerate(((124, 150), (82, 70), (38, 0))):
            # 이음매가 눈을 지나면 눈이 둘로 갈린다
            b = tear(roller(x, 96, turn), ((84, 100), (92, 107), (84, 104))[i], ((-3, 3, -2), (3, -3, 2), (2, -2, 2))[i])
            if i < 2:
                gap = (b.yy % 3 == 0) if i else ((b.xx + b.yy) % 2 == 0)
                paint(b, gap, None)
            out.cv.paste(b.cv, 0, 0)
        return out
    if name in ("idle", "breathe"):
        b = 2 if name == "breathe" else 0
        a = Copy()
        limbs(a, False, ([(41, 62 + b), (38, 74), (35, 84)], 0), ([(81, 62 + b), (82, 74), (77, 84)], 0))
        a.pose(0, (70, 56), (0, b))
        xbody(a, 0, b * 1.4)
        a.pose()
        limbs(a, True, ([(51, 60 + b), (51, 73), (48, 84)], 0), ([(88, 60 + b), (95, 74), (91, 84)], 0))
        a.pose(-4 if b else 0, (46, 50), (0, b * 1.6))
        xhead(a, 0, "-" if b else "o", b * 2.4)
    elif name == "ready":
        a = Copy((20, 35))
        # 긁는 발과 뒷다리 사이를 비워야 튀는 흙이 보인다
        limbs(a, False, ([(44, 63), (39, 74), (37, 84)], 0), ([(84, 62), (88, 74), (86, 84)], 0))
        a.pose(-4, (70, 56), (2, 1))
        xbody(a, 0.2, 2)
        a.pose()
        limbs(a, True, ([(55, 61), (52, 74), (60, 82)], -34), ([(91, 60), (100, 74), (98, 84)], 0))
        a.pose(-10, (46, 50), (8, 5))
        xhead(a, 0, "o", 5)
    elif name == "strike":
        # 머리는 벌써 저만치 가 있고 몸은 엿가락처럼 늘어나 뒤따른다
        a = Copy((43, 35))
        limbs(a, False, ([(16, 56), (4, 68), (-8, 74)], 34), ([(84, 60), (92, 72), (88, 84)], 0))
        a.limb([(97, 45), (103, 40), (107, 34)], [2.2, 1.7, 1.2], BOAR[:2], sep=INK, full=True)
        a.spikes([(107, 35, 4, -7, 2.4)], HAIR[3], HAIR[2])
        body = a.mass([("e", 88, 52, 16, 21, 8, 4), ("e", 76, 48, 18, 19, 0, 3), ("l", [(76, 46), (50, 44), (26, 46), (6, 52)], [18, 11, 11, 17], 2)],
                      BOAR_LIT, sep=INK, full=True, coat=(4, 15, 1.7, 5, 0.34, 21), bias=-0.12, blend=0.16)
        mane(a, ((2, 36, 8), (12, 33, 9), (22, 33, 9), (32, 33, 9), (42, 33, 9), (52, 32, 9), (62, 29, 9), (72, 27, 8)), 1)
        moss(a, body, [(80, 92, 9), (86, 102, 9)], 2)
        arrow(a, 78, 28, -34, 19, True)
        limbs(a, True, ([(26, 54), (24, 70), (16, 80)], 20), ([(91, 58), (100, 72), (104, 83)], -14))
        a.pose(-6, (46, 50), (-33, -10))
        xhead(a, 9, "o", 10)
    elif name == "hurt":
        a = Copy((20, 35))
        limbs(a, False, ([(44, 60), (35, 69), (27, 72)], 25), ([(83, 62), (86, 74), (82, 84)], 0))
        a.pose(6, (70, 56), (3, 0))
        xbody(a, 0, 5)
        a.pose()
        limbs(a, True, ([(54, 58), (55, 72), (53, 84)], 0), ([(89, 60), (98, 74), (95, 84)], 0))
        a.pose(16, (46, 50), (8, -2))
        xhead(a, 16, "x", 6)
    elif name == "stuck":
        a = Copy((22, 25))
        limbs(a, False, None, ([(84, 56), (100, 62), (110, 54)], -100))
        a.pose(-6, (70, 56))
        xbody(a, 0, 7)
        a.mass([("e", 90, 54, 17, 19, 0, 4)], BOAR_LIT, sep=DIRT[1], coat=(62, 9, 1.7, 5, 0.3, 21), bias=-0.05)
        a.pose()
        limbs(a, True, None, ([(88, 60), (101, 74), (111, 84)], -40))
    else:
        # 달리던 그대로 허공에 굳었다
        a = Copy((22, 21))
        limbs(a, False, ([(42, 60), (30, 68), (22, 64)], 50), ([(82, 58), (94, 68), (102, 66)], -70))
        a.pose(-3, (70, 56))
        xbody(a, 0.7, 6)
        a.pose()
        limbs(a, True, ([(50, 58), (38, 72), (26, 76)], 34), ([(88, 57), (98, 70), (108, 75)], -50))
        a.pose(-6, (46, 50), (-2, -2))
        xhead(a, 0, "s", 8)
    a.pose()
    return tear(a, CUTS[name], GAPS[name])


def xtusk() -> list[Beast]:
    frames = {n: xtusk_body(n) for n in KING_COLS}
    shape = {n: f._alpha() for n, f in frames.items()}
    # 그림자는 언제나 한 칸 전의 모습이다
    for n, before, dx, dy in (("idle", "idle", 15, 0), ("breathe", "idle", 17, 0), ("ready", "breathe", 15, 0), ("strike", "ready", 20, 0), ("hurt", "idle", 20, 0), ("hang", "idle", 14, 0)):
        lag(frames[n], shape[before], dx, dy)
    for n, holes in {
        "idle": ((92, 60, 11, 10), (112, 75, 9, 9)), "breathe": ((86, 62, 11, 10), (104, 77, 9, 9)), "ready": ((95, 61, 11, 10), (115, 76, 9, 9)),
        "strike": ((86, 74, 11, 9), (118, 76, 9, 9)), "hurt": ((90, 59, 12, 11), (112, 75, 11, 10)), "stuck": ((100, 58, 11, 10), (116, 74, 9, 9)),
        "hang": ((92, 46, 11, 10), (112, 61, 9, 9)),
    }.items():
        for h in holes:
            punch(frames[n], *h)
    spinner(frames["idle"], 36, 34, 1)
    spinner(frames["breathe"], 36, 37, 4)
    spinner(frames["ready"], 38, 36, None)
    # 앞발로 긁어 튄 흙
    over(frames["ready"], lambda b: b.ell(80, 125, 9, 4, [DIRT[2], DIRT[3], DIRT[4]], clip=b.yy < KFOOT))
    for x, y, n in ((89, 117, 3), (95, 112, 3), (94, 120, 2)):
        over(frames["ready"], lambda b, x=x, y=y, n=n: b.cv.rect(x, y, n, n, DIRT[3]).rect(x, y, n - 1, 1, DIRT[5]))
    bits(frames["hurt"], [(6, 60, 5, (DIRT[1], DIRT[3])), (14, 48, 3, (IV[1], IV[3])), (60, 30, 4, (HAIR[1], HAIR[3])), (128, 44, 3, (LEAF[2], LEAF[4]))])
    a = frames["stuck"]
    kick(a)
    wall(a, 12, 32, 76)
    bits(a, [(84, 118, 5, (ROCK[2], ROCK[4])), (94, 121, 2, (ROCK[2], ROCK[4])), (79, 111, 3, (ROCK[3], ROCK[5]))])
    a = frames["hang"]
    a.cv.grid(36, 22, GLASS, {**LG, "o": BRASS[3], "Y": BRASS[1], "y": BRASS[2], "s": STEEL[4], "d": STEEL[3]})
    return [frames[n] for n in KING_COLS]


# ================================================================ 노리개
def charm() -> Cv:
    """늦은 엄니. 놋쇠를 씌운 엄니 하나를 푸르스름한 잔상 둘이 뒤따른다. 24x24"""
    def tusk(dx: int, ramp: Ramp) -> Quick:
        a = Quick(24, 24)
        part(a, [(9 + dx, 18), (5 + dx, 15.4), (3.6 + dx, 10), (5 + dx, 5), (8.4 + dx, 1.6)], [3, 3.1, 2.5, 1.7, 0.4], ramp, 0.14)
        return a

    out = Quick(24, 24)
    for dx, ramp, gap in ((12, STEEL[1:4], lambda a: (a.xx + a.yy) % 2 == 0), (6, STEEL[2:], lambda a: a.yy % 3 == 0)):
        a = tusk(dx, ramp)
        paint(a, gap(a), None)
        out.cv.paste(a.cv, 0, 0)
    a = tusk(0, IV)
    m = part(a, [(8, 19), (10.6, 18.4)], [3.4, 3], BRASS, 0.1)
    paint(a, m & (a.xx == 9), BRASS[0])
    out.cv.paste(a.outline().cv, 0, 0)
    return out.cv


# ================================================================ 저장
def inspect(name: str, cv: Cv, low: tuple[int, int]) -> None:
    """반투명, 잘림, 발바닥 높이를 본다"""
    px = np.array(cv.im)
    assert set(np.unique(px[:, :, 3])) <= {0, 255}, f"{name}: 반투명 픽셀"
    edge = np.concatenate([px[0], px[-1], px[:, 0], px[:, -1]])
    # 밑그림의 외곽선은 먹이 아니라 연필이다
    cut = (edge[:, 3] > 0) & (edge != rgba(INK)).any(-1) & (edge != rgba(STEEL[1])).any(-1)
    assert not cut.any(), f"{name}: 가장자리 잘림 {int(cut.sum())}px"
    y = int(np.nonzero(px[:, :, 3])[0].max())
    assert low[0] <= y <= low[1], f"{name}: 아래 끝 y={y}, 기대 {low}"


def gallery(to: Path, small: Image.Image, big: Image.Image, icon: Image.Image) -> None:
    """확대한 그림과 1배 그림, 검은 윤곽, 노리개를 밝은 바탕과 어두운 바탕에 모은다"""
    light, dark = "#606c3c", "#30281f"
    to.mkdir(parents=True, exist_ok=True)

    def zoom(im: Image.Image, k: int, bg: str) -> Image.Image:
        cell = Image.new("RGBA", im.size, rgba(bg))
        cell.alpha_composite(im)
        return cell.resize((im.width * k, im.height * k), Image.Resampling.NEAREST)

    def black(im: Image.Image) -> Image.Image:
        out = Image.new("RGBA", im.size, (0, 0, 0, 0))
        out.paste(Image.new("RGBA", im.size, rgba(INK)), (0, 0), im.getchannel("A"))
        return out

    page = Image.new("RGBA", (KW * 12, small.height * 4 + KH * 6 + KH + 110), rgba(dark))
    page.paste(zoom(small, 4, light), (0, 0))
    page.paste(zoom(small, 4, dark), (960, 0))
    y = small.height * 4
    for i in range(2):
        page.paste(zoom(big.crop((i * 4 * KW, 0, (i + 1) * 4 * KW, KH)), 3, (light, dark)[i]), (0, y + i * KH * 3))
    y += KH * 6 + 4
    page.paste(zoom(big, 1, light), (0, y))
    page.paste(zoom(small, 1, light).crop((0, 0, 240, 96)), (0, y + KH + 4))
    page.paste(zoom(small, 1, light).crop((0, 96, 240, 192)), (244, y + KH + 4))
    page.paste(zoom(small, 1, dark).crop((0, 0, 240, 96)), (488, y + KH + 4))
    page.paste(zoom(small, 1, dark).crop((0, 96, 240, 192)), (732, y + KH + 4))
    page.paste(zoom(black(big).crop((0, 0, KW * 2, KH)), 1, light), (1290, y))
    page.paste(zoom(black(small).crop((0, 0, 48, 192)), 1, light), (1620, y))
    for i, (k, bg) in enumerate(((5, light), (4, dark), (1, light))):
        page.paste(zoom(icon, k, bg), (1680 + (0, 125, 225)[i], y))
    page.convert("RGB").save(to / "all.png")
    zoom(small, 6, light).convert("RGB").save(to / "mobs.png")
    zoom(small, 6, dark).convert("RGB").save(to / "mobs_dark.png")
    for i in range(4):
        zoom(big.crop((i * 2 * KW, 0, (i + 1) * 2 * KW, KH)), 4, (light, dark)[i % 2]).convert("RGB").save(to / f"king{i}.png")


def main() -> None:
    mobs = {n: [draw(f).cv for f in range(5)] for n, draw in MOBS.items()}
    lord = [a.cv for a in xtusk()]
    small, big, icon = sheet(list(mobs.values()), 48, 48), sheet([lord], KW, KH), charm().im
    # 검사에 걸린 칸도 눈으로 보아야 하므로 미리보기를 먼저 뽑는다
    if "--preview" in sys.argv:
        gallery(Path(sys.argv[sys.argv.index("--preview") + 1]), small, big, icon)
    for n, row in mobs.items():
        for f, cv in enumerate(row):
            inspect(f"{n} {f}", cv, (FOOT, FOOT))
    for n, cv in zip(KING_COLS, lord):
        inspect(f"xtusk {n}", cv, (KFOOT, KFOOT))
    for im in (small, big, icon):
        assert not off_palette(im), f"팔레트 밖 색 {off_palette(im)}"
    top = int(np.nonzero(np.array(lord[0].im)[:, :, 3])[0].min())
    save(small, "mobs_blankfield.png", {"fw": 48, "fh": 48, "rows": list(mobs)})
    save(big, "boss_xtusk.png", {
        "fw": KW, "fh": KH, "ox": KING_X, "oy": KFOOT + 1, "tall": KFOOT + 1 - top, "rows": [{c: i for i, c in enumerate(KING_COLS)}],
    })


if __name__ == "__main__":
    main()
