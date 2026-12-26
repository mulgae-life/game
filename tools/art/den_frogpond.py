"""개구리 웅덩이의 몹 넷(올챙이, 청개구리, 참개구리, 물방개)과 왕 황소개구리.

실행: python3 tools/art/den_frogpond.py
결과: public/assets/mobs_frogpond.png(48x48, 다섯 칸씩 네 줄), public/assets/boss_bullfrog.png(144x112, 여섯 칸씩 두 줄)
몹 칸: 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다.
"""
from __future__ import annotations

import math
from typing import Callable, Sequence

import numpy as np

from boss_kit import GROUND, Big, check, polar
from mob_kit import WHITE, Pt, Ramp, along, done, paint, spline
from pix import INK, PAL, Cv, off_palette, rgba, save, sheet

P = PAL
LEAF, GRASS, HEAL, DIRT, PAPER = P["leaf"], P["grass"], P["heal"], P["dirt"], P["paper"]
IV, BRASS, RED, ROSE, FOX = P["ivory"], P["brass"], P["red"], P["rose"], P["fox"]
WATER, TEAL, NIGHT, STEEL, FF = P["water"], P["teal"], P["night"], P["steel"], P["foxfire"]
CREAM = [PAPER[0], PAPER[2], PAPER[3]]
FOOT = 44  # 발바닥 외곽선 바로 위


def drops(a: Big, pts: Sequence[tuple[int, int, int]]) -> None:
    """튀는 물방울. (x, y, 크기)"""
    for x, y, r in pts:
        if r == 1:
            a.cv.grid(x - 1, y - 2, [".k.", "kck", "kbk", ".k."], {"k": INK, "c": WATER[4], "b": WATER[3]})
        else:
            a.cv.grid(x - 2, y - 3, ["..k..", ".kck.", "kwcbk", "kcbbk", ".kkk."], {"k": INK, "w": WHITE, "c": WATER[4], "b": WATER[3]})


def wince(a: Big, x: float, y: float, s: int, c: str = INK, wide: bool = False) -> None:
    """질끈 감은 눈. s가 1이면 왼쪽 눈(>), -1이면 오른쪽 눈(<)"""
    p = [(s * (1 - abs(j)), j) for j in range(-2, 3)]
    a.stamp(x, y, p + [(i - s, j) for i, j in p if wide], c)


# ---------------------------------------------------------------- 올챙이
TAD = [LEAF[0], LEAF[1], LEAF[2], LEAF[3]]
SPROUT = [LEAF[2], LEAF[3], LEAF[4]]


def droplet(a: Big, pts: Sequence[Pt], shine: Sequence[Pt]) -> np.ndarray:
    """속이 비치는 큰 물방울. 가장자리만 빛을 받고 속은 맑다"""
    m = a.shape(pts)
    a._sep(m, INK, True)
    paint(a, m, WATER[3])
    p = np.pad(m, 2)

    def inside(dx: int, dy: int) -> np.ndarray:
        return m & ~np.roll(p, (dy, dx), (0, 1))[2:-2, 2:-2]

    paint(a, inside(-1, -1) | inside(-2, -1) | inside(-1, -2), WATER[2])
    paint(a, inside(1, 1), WATER[4])
    a.limb(shine, [1.2] * len(shine), [WHITE], clip=m)
    return m


def tad_leg(a: Big, hip: Pt, knee: Pt, foot: Pt, kick: float = 0) -> None:
    """막 돋은 뒷다리. 몸보다 새파랗다"""
    a.limb([hip, knee, foot], [1.8, 1.7, 1.2], SPROUT, sep=INK, full=True)
    for d in (-3.4, -1.4, 0.8):
        a.limb([foot, (foot[0] + d + kick, foot[1] + (0.6 if not kick else d * 0.8))], [0.9, 0.8], SPROUT[1:])


def tad(a: Big, x: float, y: float, mood: str, tail: Sequence[Pt]) -> None:
    n = len(tail)
    fin = a.limb(tail, [3.8, 3.8, 2.8, 0.5][-n:], [LEAF[3], LEAF[4]], sep=WATER[1], full=True)
    a.limb(tail, [3, 1.8, 1, 0.4][-n:], TAD[:3], clip=fin)
    a.ell(x, y, 9, 7.6, TAD, sep=WATER[1], full=True, bias=0.06)
    a.ell(x - 1, y + 5.6, 8, 3.4, CREAM, clip=np.hypot((a.xx - x) / 9, (a.yy - y) / 7.6) < 0.96)
    lg = {"k": INK, "w": WHITE, "r": ROSE[2], "m": RED[0], "t": ROSE[1]}
    art = {
        "calm": [".www...www.", "wwkkw.wwkkw", "wkkkw.wkkkw", "wkwkw.wkwkw", ".www...www.", "rr.......rr", "..k.....k..", "...kkkkk..."],
        "puff": ["kk.......kk", ".wkk...kkw.", "wkkkw.wkkkw", "wkwkw.wkwkw", ".www...www.", "rrr.....rrr", "rrr.kkk.rrr"],
        "spit": ["k.......kk.", "wkk...kkww.", "kkkw.wkkkw.", "kwkw.wkwkw.", "www...www..", ".kkkk...rr.", "kmmmk......", "kmmmk......", ".kkk......."],
    }
    if mood == "hurt":
        for s in (-1, 1):
            wince(a, x - 1 + s * 4, y - 2, -s, PAPER[3], True)
        a.grid(x - 4, y + 3, [".kkkk.", "kmttmk", ".kkkk."], lg)
        return
    art = art[mood]
    a.grid(x - 7 + (1 if mood != "spit" else -1), y - 4, art, lg)


def tadpole(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        tad_leg(a, (29, 37), (32, 40), (30, 43.2))
        tad_leg(a, (18, 37), (14.6, 40), (17, 43.2))
        w = b * 0.8
        droplet(a, [(26, 8 + b * 2), (30, 13 + b * 2), (38 + w, 22 + b), (38.6 + w, 32), (32, 39), (23, 40.4), (13, 38), (7.4 - w, 30), (9.4 - w, 20 + b), (18, 13 + b * 2)],
                [(12, 24 + b), (13.4, 20.4 + b), (17, 17 + b)])
        tad(a, 20, 28 + b * 0.6, "calm", [(27, 31), (33, 32.4), (35, 25 + b), (28, 14 + b * 1.6)])
    elif f == 2:
        tad_leg(a, (33, 39), (38, 38), (37, 43.2))
        tad_leg(a, (14, 39), (8.4, 38), (10.6, 43.2))
        droplet(a, [(29, 15), (32, 20), (41, 27), (42.4, 34), (36, 40), (24, 41.4), (12, 40.4), (5.4, 34.6), (7.6, 27), (18, 21)],
                [(10, 31), (12, 27.4), (17, 25)])
        tad(a, 20, 32.4, "puff", [(28, 35), (35, 37), (38.6, 31), (31, 20.4)])
    elif f == 3:
        tad_leg(a, (33, 34), (37, 36), (41, 38), 2.4)
        tad_leg(a, (26, 37), (30, 40), (34, 42), 2.4)
        droplet(a, [(43, 13), (43, 19), (41, 28), (35, 35), (26, 38), (17, 35.4), (13.6, 28), (16, 20), (24, 15), (35, 14.4)],
                [(19, 24), (21.4, 20.4), (26, 18)])
        tad(a, 23.6, 26.6, "spit", [(30, 29), (35, 29), (38.6, 23), (41.6, 15.4)])
        # 뿜는 물줄기
        a.limb([(15.6, 29.6), (9, 29.4), (3.4, 32)], [1.8, 2.6, 3], [WATER[2], WATER[3], WATER[4]], sep=INK, full=True)
        a.line([(14, 29), (8, 28.4), (4, 30)], WHITE)
    else:
        tad_leg(a, (33, 37), (38.6, 39.6), (43, 36.6), 1.6)
        tad_leg(a, (22, 38), (20, 41), (22, 43.2))
        droplet(a, [(15, 11), (21, 15), (30, 16), (39, 18), (42, 26), (38, 30), (40, 36), (31, 40), (20, 39.6), (14, 34), (17, 27), (13, 19)],
                [(18, 20), (20, 18.4), (24, 18.6)])
        tad(a, 27.4, 28.6, "hurt", [(33, 31), (38, 29), (39.4, 22), (44, 17)])
    done(a)
    if f == 3:
        drops(a, [(4, 24, 1), (9, 36, 1)])
    if f == 4:
        drops(a, [(8, 20, 2), (6, 31, 1), (43, 11, 1)])
    return a


# ---------------------------------------------------------------- 청개구리
TREE = [LEAF[2], LEAF[3], LEAF[4], HEAL[3]]
TREE_FAR = [LEAF[1], LEAF[2], LEAF[3]]
PAD = [FOX[1], FOX[2], FOX[3]]
VEST = [IV[1], IV[2], IV[3]]


def tree_limb(a: Big, pts: Sequence[Pt], r: Sequence[float], tips: Sequence[Pt], far: bool = False) -> None:
    """팔다리와 동그란 빨판 발가락. tips는 발목에서 발가락 끝까지"""
    c = TREE_FAR if far else TREE
    pad = PAD[:2] if far else PAD
    x, y = pts[-1]
    for dx, dy in tips:
        a.limb([(x, y), (x + dx * 0.8, y + dy * 0.8)], [0.9, 0.8], pad[-2:], sep=INK, full=True)
    a.limb(pts, r, c, sep=INK, full=True)
    for dx, dy in tips:
        a.ell(x + dx, y + dy, 1.5, 1.4, pad, sep=INK if not far else None, bias=0.2)


def tree_head(a: Big, x: float, y: float, mood: str) -> None:
    """거꾸로 매달린 얼굴. 턱이 위, 눈이 아래다"""
    for ex in (-5.6, 5):
        a.ell(x + ex, y + 4.6, 3.9, 3.9, TREE, sep=INK, full=True)
    m = a.ell(x, y, 9.4, 6.4, TREE, sep=INK, full=True, bias=0.06)
    for ex in (-5.6, 5):
        a.ell(x + ex, y + 4.6, 3.4, 3.4, TREE)
    a.ell(x - 0.6, y - 4, 8, 3.6, CREAM, clip=m, bias=0.1)
    lg = {"k": INK, "w": WHITE, "y": BRASS[3], "r": ROSE[2], "m": RED[0], "t": ROSE[1], "g": LEAF[2]}
    mouth = {
        "sly": [".....kkkkk..", "..kkk.....kk", "kk.........."],
        "grit": ["..kkkkkkkk..", ".kwkwwkwwkk.", "k.kkkkkkkk.k"],
        "yell": ["...kkkkkk...", "..kmttttmk..", ".kmmmmmmmmk.", ".kkkkkkkkkk."],
        "hurt": ["..kk..kk..k.", ".k..kk..kk.."],
    }[mood]
    a.grid(x - 6.4, y - 3 - (1 if mood == "yell" else 0), mouth, lg)
    a.px([(x - 1.6, y + 2), (x + 0.6, y + 2)], LEAF[1])
    if mood == "hurt":
        for ex in (-5.6, 5):
            a.ell(x + ex, y + 4.6, 2.9, 2.9, [HEAL[2], HEAL[3]], bias=0.2)
            wince(a, x + ex, y + 4.6, 1 if ex < 0 else -1)
        return
    # 눈꺼풀도 거꾸로라 아래에서 덮는다
    for ex in (-5.6, 5):
        a.grid(x + ex - 2, y + 2.6, [".www.", "wkkww", "wkkww", "kkkkk", ".ggg."] if mood == "sly" else [".www.", "wkkww", "wkkww", "wwwkk", "kkk.."] if ex > 0 else [".www.", "wkkww", "wkkww", "kkwww", "..kkk"], lg)
    a.px([(x - 8, y + 1), (x + 8, y + 1), (x + 7, y + 1)], ROSE[1])


def tree_body(a: Big, neck: Pt, mid: Pt, hip: Pt) -> None:
    """뒤집어 입어 솔기와 꿰맨 실이 밖으로 나온 조끼"""
    pts = [neck, mid, hip]
    a.limb(pts, [6, 6.6, 5.8], TREE, sep=INK, full=True)
    rr = [6.6, 7.4, 6.8]
    m, t = along(a, pts, rr)
    m &= t < 0.8
    a._sep(m, INK, True)
    a.limb(pts, rr, VEST, clip=m, bias=0.05)
    ax, ay = hip[0] - neck[0], hip[1] - neck[1]
    n = math.hypot(ax, ay)
    # 배 쪽(왼쪽)이 음수인 가로 자리
    side = -((a.xx - neck[0]) * (ay / n) - (a.yy - neck[1]) * (ax / n))
    paint(a, m & (side < -4.4), PAPER[3])
    paint(a, m & (side >= -4.4) & (side < -3.4), INK)
    paint(a, m & (side >= -2.4) & (side < -1.4) & ((t * 20) % 2 < 1), RED[2])
    paint(a, m & (t > 0.68) & (side >= -3.4), RED[1])
    paint(a, m & (t > 0.68) & (side >= -3.4) & (np.floor(side) % 2 == 0), RED[3])


HAND = [(-4, 0.4), (-1, 1), (2.6, 0.6)]


def treefrog(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        s = b * 0.8
        tree_limb(a, [(24, 14 + b), (17, 12 + b), (13, 8 + b), (15, 5 + b)], [3.6, 2.8, 1.8, 1.5], [(-3.6, -0.6), (-1.6, -2.6), (1.6, -2.4)], True)
        tree_limb(a, [(18, 25 + b), (12.4 - s, 32), (13, 41.6)], [2.4, 2.2, 1.7], HAND, True)
        tree_limb(a, [(26, 14 + b), (33 + s, 16 + b), (36 + s, 9 + b), (33, 4.4 + b)], [4.4, 3.4, 2.2, 1.6], [(-2.6, -1.4), (0.6, -2.4), (3.4, -0.6)])
        tree_body(a, (21.6, 28 + b), (22.6, 21.4 + b), (24.6, 12.6 + b))
        tree_head(a, 21.6, 33 + b, "sly")
        tree_limb(a, [(28, 26.6 + b), (34 + s, 32), (32, 41.6)], [2, 2.2, 1.7], HAND)
    elif f == 2:
        tree_limb(a, [(24, 20), (14, 21), (11, 14), (16, 12)], [4, 3.2, 2, 1.5], [(-3, -2), (-0.4, -2.8), (2.6, -1.6)], True)
        tree_limb(a, [(18, 30), (9, 34), (12, 41.6)], [2.4, 2.2, 1.7], HAND, True)
        tree_limb(a, [(27, 20), (37, 24), (37, 15), (31, 11.6)], [4.4, 3.6, 2.2, 1.6], [(-3, -1.4), (-0.6, -2.8), (2.4, -2)])
        tree_body(a, (21.6, 32), (23.4, 26), (25.4, 18.4))
        tree_head(a, 21.6, 35, "grit")
        tree_limb(a, [(28.6, 31), (37.4, 34.6), (33, 41.6)], [2, 2.2, 1.7], HAND)
    elif f == 3:
        tree_limb(a, [(25, 16), (18, 23), (11, 24), (5, 22)], [4, 3, 2, 1.5], [(-1, -3), (-2.4, -0.6), (-1.4, 2)], True)
        tree_limb(a, [(29, 26), (25, 34), (25, 41.6)], [2.4, 2.2, 1.7], HAND, True)
        tree_body(a, (32, 29), (31, 23), (26, 16))
        tree_limb(a, [(27, 14), (18, 9), (11, 10), (4.6, 9)], [4.6, 3.4, 2.2, 1.7], [(-0.6, -3.4), (-2.6, -0.8), (-1.6, 2.4)])
        tree_head(a, 32.4, 33, "yell")
        tree_limb(a, [(38, 28), (42.4, 33), (40, 41.6)], [2, 2.2, 1.7], HAND)
    else:
        tree_limb(a, [(28, 15), (20, 13), (14, 16), (10, 12)], [3.8, 2.8, 1.8, 1.5], [(-2.6, 0.6), (-2, -2), (0.8, -2.8)], True)
        tree_limb(a, [(19, 27), (11, 27), (6, 22)], [2.4, 2.2, 1.7], [(-3, 0.6), (-2, -2.4), (1, -3)], True)
        tree_limb(a, [(31, 15), (39, 18), (43, 12), (41, 6)], [4.4, 3.2, 2.2, 1.6], [(-2.6, -1.6), (0, -2.8), (2.4, -1.4)])
        tree_body(a, (23, 29), (26, 23), (30, 15))
        a.pose(12, (22, 34))
        tree_head(a, 21.6, 34, "hurt")
        a.pose()
        # 입꼬리에서 빠져나와 땅 쪽으로 늘어진 혀
        a.limb([(16, 29), (11, 28.6), (9, 32), (9.4, 36)], [1.1, 1.4, 1.6, 1.8], [ROSE[1], ROSE[2]], sep=INK, full=True)
        tree_limb(a, [(30, 28), (38, 32), (37, 42)], [2, 2.2, 1.7], HAND)
    return done(a)


# ---------------------------------------------------------------- 참개구리
BOG = [GRASS[2], GRASS[4], GRASS[5], PAPER[2]]
BOG_FAR = [GRASS[1], GRASS[2], GRASS[4]]
LOTUS = [TEAL[0], TEAL[1], TEAL[2], TEAL[3]]


def bog_spots(a: Big, m: np.ndarray, pts: Sequence[tuple[float, float, float]]) -> None:
    for x, y, r in pts:
        a.ell(x, y, r, r * 0.8, [LEAF[0], LEAF[1]], clip=m, bias=-0.1)


def lotus_hat(a: Big, x: float, y: float, rot: float = 0, sag: float = 0) -> None:
    """연잎 삿갓. 물결진 테두리와 잎맥, 꼭대기의 줄기 토막"""
    a.pose(rot, (x, y))
    a.limb([(x + 1, y - 5), (x + 1.6, y - 7.6)], [1.3, 1.1], [LEAF[2], LEAF[4]], sep=INK, full=True)
    edge = [(-18, 2.4 + sag), (-14, -1), (-8, -4.2), (0, -5.6), (8, -4.4), (14, -1), (18, 2.4 + sag), (14.4, 4 + sag), (11, 2.6 + sag * 0.5), (6, 5 + sag), (1, 3), (-5, 5.4 + sag), (-9.6, 2.8 + sag * 0.5), (-14, 5 + sag)]
    m = a.shape([(x + i, y + j) for i, j in edge], n=8)
    a.puff(m, LOTUS, 6, sep=INK, full=True, bias=0.02)
    for dx, dy in ((-14, 3), (-5, 4), (5, 4), (14, 3)):
        a.line([(x + 1 + dx * 0.16, y - 4), (x + dx * 0.9, y + dy * 0.8)], TEAL[0] if dx > 0 else TEAL[1], m)
    a.line([(x - 13, y), (x - 8, y - 3), (x - 3, y - 5)], TEAL[3], m)
    a.pose()


def bog_leg(a: Big, hip: Pt, knee: Pt, ankle: Pt, far: bool = False, toe: float = -1, fly: Pt | None = None) -> None:
    c = BOG_FAR if far else BOG
    m = a.limb([hip, knee], [4.6, 3.4], c, sep=INK, full=True)
    bog_spots(a, m, [((hip[0] + knee[0]) / 2 + 1, (hip[1] + knee[1]) / 2, 1.4)])
    a.limb([knee, ankle], [2.8, 1.8], c, sep=INK, full=True)
    x, y = ankle
    for d in ((-4, 0.4), (-2, 1), (0.6, 1)) if fly is None else (fly, (fly[0] + fly[1] * 0.7, fly[1] - fly[0] * 0.7), (fly[0] - fly[1] * 0.7, fly[1] + fly[0] * 0.7)):
        a.limb([(x, y), (x + d[0] * (1 if toe < 0 else -1), y + d[1])], [1.4, 0.9], c[-2:], sep=INK if fly else None, full=True)


def bog_arm(a: Big, pts: Sequence[Pt], far: bool = False, reach: Pt | None = None) -> None:
    c = BOG_FAR if far else BOG
    if reach:
        x, y = pts[-1]
        for k in (-0.8, 0, 0.8):
            a.limb([(x, y), (x + reach[0] - reach[1] * k, y + reach[1] + reach[0] * k)], [1.1, 0.9], c[-2:], sep=INK, full=True)
    a.limb(pts, [2.8, 2.6, 2.2][: len(pts)], c, sep=INK, full=True)


def bog_head(a: Big, x: float, y: float, mood: str) -> None:
    for ex in (-6.4, 5.6):
        a.ell(x + ex, y - 4.4, 4, 3.8, BOG, sep=INK, full=True)
    m = a.ell(x, y, 12.4, 6.8, BOG, sep=INK, full=True)
    for ex in (-6.4, 5.6):
        a.ell(x + ex, y - 4.2, 3.4, 3.4, BOG)
    bog_spots(a, m, [(x + 10, y - 1.6, 1.6)])
    a.ell(x - 1, y + 5, 10.6, 4, CREAM, clip=m, bias=0.05)
    lg = {"k": INK, "w": WHITE, "y": BRASS[3], "m": RED[0], "t": RED[2], "r": ROSE[1]}
    if mood == "hurt":
        for ex in (-6.4, 5.6):
            a.ell(x + ex, y - 3.8, 2.9, 2.9, [PAPER[2]])
            wince(a, x + ex, y - 3.8, 1 if ex < 0 else -1)
        a.grid(x - 7, y + 1, ["..kk..kk..kk.", "kk..kk..kk..k"], lg)
        return
    if mood == "roar":
        j = a.ell(x - 2, y + 3.6, 9, 5.4, [RED[0]], sep=INK, full=True)
        a.ell(x - 2, y + 6.8, 5.6, 3, [RED[2], RED[3]], clip=j)
        a.line([(x - 9, y + 0.6), (x + 5, y + 0.6)], CREAM[2], j)
    else:
        a.line([(x - 11, y + 0.6), (x - 7, y + 2), (x - 1, y + 1.6), (x + 5, y + 2), (x + 10, y - 0.4)], INK, m)
        a.px([(x - 11, y + 1.6), (x + 10, y + 0.6)], INK)
    a.px([(x - 3, y - 2), (x - 0.6, y - 2)], LEAF[0])
    a.grid(x - 9, y - 6, ["kk....", "wkkk..", "wkkwkk", "wkkww.", ".www.."], lg)
    a.grid(x + 3, y - 6, ["....kk", "..kkkw", "kkkkww", ".wkkww", "..www."], lg)


def bog_torso(a: Big, x: float, y: float, r: float = 10) -> None:
    m = a.ell(x, y, r, r * 0.92, BOG, sep=INK, full=True)
    a.ell(x - 2.4, y + 1, r * 0.78, r * 0.84, CREAM, clip=m, bias=0.05)
    bog_spots(a, m, [(x + r * 0.78, y - 2, 1.6), (x + r * 0.7, y + 3, 1.3)])
    # 허리에 질끈 맨 붉은 띠
    a.limb([(x - r + 1, y + 5), (x - 2, y + 7.6), (x + r - 1, y + 4.6)], [1.4, 1.6, 1.4], RED[1:], sep=INK, full=True)


def frog(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        bog_leg(a, (17, 37), (11, 39), (13, 42.6), True)
        bog_leg(a, (31, 37), (36.6, 38.6), (34, 42.6))
        bog_torso(a, 24, 31.4 + b * 0.6)
        a.limb([(30, 35 + b), (36, 33 + b * 2), (39, 35 + b * 2)], [1.6, 1.8, 1.2], RED[1:], sep=INK, full=True)
        # 팔짱 낀 팔
        bog_arm(a, [(15, 26 + b), (12.4, 31.4 + b), (20, 32.6 + b)], True)
        bog_arm(a, [(33, 26 + b), (35, 31 + b), (26, 33 + b)])
        a.limb([(27, 33 + b), (17, 30.6 + b)], [2.3, 1.9], BOG, sep=INK, full=True)
        bog_head(a, 22.6, 21 + b, "calm")
        lotus_hat(a, 23, 9.6 + b, -4)
    elif f == 2:
        bog_leg(a, (33, 37), (42, 32), (39, 42.6), True)
        m = a.limb([(17, 37), (26, 35.6), (35, 38.4)], [6, 7, 5.4], BOG, sep=INK, full=True)
        a.limb([(14, 41.6), (30, 42)], [2.6, 2], CREAM, clip=m)
        bog_spots(a, m, [(27, 31.4, 1.6), (32, 34, 1.5)])
        a.limb([(30, 30.4), (31.4, 36), (30, 42)], [1.3, 1.5, 1.3], RED[1:], sep=INK, full=True, clip=m)
        bog_leg(a, (34, 38), (41, 35), (34, 42.6))
        bog_arm(a, [(21, 38), (24, 40.6), (19, 42)])
        a.limb([(19, 42.6), (15, 43)], [1.5, 1], BOG[1:])
        bog_arm(a, [(10, 38), (6, 40.6), (5, 42.4)], True)
        bog_head(a, 16, 34.6, "calm")
        lotus_hat(a, 20, 23.6, 5)
    elif f == 3:
        lotus_hat(a, 28, 9.6, 10)
        bog_leg(a, (32, 27), (38, 26), (43, 30), True, fly=(2.4, 1))
        bog_arm(a, [(16, 24), (5.6, 21), (5, 13)], True, (-0.8, -3.2))
        m = a.limb([(17, 23), (24, 24), (32, 28)], [7, 8, 5.6], BOG, sep=INK, full=True)
        a.limb([(14, 27), (22, 30), (31, 32)], [4, 5, 3], CREAM, clip=m)
        a.limb([(30, 19), (28, 26), (25, 33)], [1.4, 1.6, 1.4], RED[1:], sep=INK, full=True, clip=m)
        bog_leg(a, (30, 30), (33.6, 36), (40, 40), fly=(2.6, 0.8))
        bog_head(a, 18.4, 21.4, "roar")
        bog_arm(a, [(26, 28), (18, 34), (8.4, 34.4)], False, (-3.2, 0.6))
    else:
        lotus_hat(a, 27, 9, 20)
        bog_leg(a, (20, 37), (13, 37), (10, 41), True, fly=(-3, -1))
        bog_leg(a, (33, 37), (38.6, 38.4), (35, 42.6))
        bog_torso(a, 27, 31)
        bog_arm(a, [(18, 27), (11, 27), (7, 22)], True, (-2, -2.4))
        a.pose(10, (28, 24))
        bog_head(a, 26, 22, "hurt")
        a.pose()
        bog_arm(a, [(35, 27), (41, 27.4), (42, 20)], False, (0.2, -3))
    return done(a)


# ---------------------------------------------------------------- 물방개
SHELL = [NIGHT[0], NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4]]
HUSK = [P["lacquer"][0], P["lacquer"][2], P["lacquer"][3], P["lacquer"][4]]


def oar(a: Big, hip: Pt, knee: Pt, tip: Pt, far: bool = False) -> None:
    """노처럼 넓적한 뒷다리. 날 둘레에 헤엄털이 빽빽하다"""
    c = HUSK[:3] if far else HUSK
    dx, dy = tip[0] - knee[0], tip[1] - knee[1]
    blade = [(knee[0] + dx * t, knee[1] + dy * t) for t in (0.3, 0.6, 1)]
    rr = [2.2, 4.6, 2.4]
    hair = a.limb(blade, rr, [BRASS[1], BRASS[2]] if far else [BRASS[2], BRASS[3]], sep=INK, full=True)
    _, t = along(a, blade, rr)
    paint(a, hair & ((t * 7) % 1 < 0.3), BRASS[0])
    a.limb([knee, *blade[:2], (knee[0] + dx * 0.94, knee[1] + dy * 0.94)], [1.5, 1.6, 2.7, 0.8], c)
    a.limb([hip, knee], [2.6, 2], c, sep=INK, full=True)


def bug_leg(a: Big, pts: Sequence[Pt], far: bool = False) -> None:
    a.limb(pts, [1.7, 1.5, 1.1][: len(pts)], HUSK[:2] if far else HUSK[1:], sep=INK, full=True)


def bug_shell(a: Big, pts: Sequence[Pt], seam: Sequence[Pt], shine: Sequence[Pt]) -> None:
    """반들거리는 딱지. 테두리에 누런 줄이 돈다"""
    m = a.shape(pts)
    a.puff(m, SHELL, 11, sep=INK, full=True, bias=-0.12)
    p = np.pad(m, 3)
    low = m & ~(np.roll(p, (-3, 0), (0, 1)) & np.roll(p, (-2, -2), (0, 1)))[3:-3, 3:-3]
    edge = m & ~np.roll(p, (-1, 0), (0, 1))[3:-3, 3:-3]
    paint(a, low, BRASS[2])
    paint(a, edge, BRASS[1])
    a.line(seam, NIGHT[0], m)
    a.limb(shine, [0.8, 1.5, 0.8], [WHITE], clip=m)


def goggles(a: Big, x: float, y: float, mood: str) -> None:
    """놋쇠 테 물안경"""
    for dx, r in ((5.4, 3.4), (-2.4, 4)):
        a.ell(x + dx, y, r + 0.7, r + 0.9, [BRASS[1], BRASS[2], BRASS[3]], sep=INK, full=True, bias=0.1)
        a.ell(x + dx, y, r - 0.7, r - 0.5, [FF[2], FF[3]], bias=-0.2)
        if mood == "hurt":
            wince(a, x + dx, y, 1 if dx < 0 else -1)
        else:
            a.stamp(x + dx, y, [(-1, 0), (0, 0), (-1, 1), (0, 1)], INK)
            a.stamp(x + dx, y, [(-1, 0)], WHITE)
            if mood == "keen":
                a.stamp(x + dx, y, [(-2, -2), (-1, -1), (0, -1), (1, -1)] if dx < 0 else [(-1, -1), (0, -1), (1, -2)], INK)


def bug_head(a: Big, x: float, y: float, mood: str) -> None:
    a.ell(x, y, 8, 7, SHELL[1:], sep=INK, full=True, bias=0.04)
    a.ell(x - 1.4, y + 4, 5.4, 3, HUSK, clip=np.hypot((a.xx - a.at(x, y)[0]) / 8, (a.yy - a.at(x, y)[1]) / 7) < 0.98, bias=0.12)
    a.limb([(x + 7, y - 4), (x + 4, y - 3)], [1.5, 1.5], RED[1:], sep=None)
    goggles(a, x - 1.6, y - 1.2, mood)
    if mood == "hurt":
        a.grid(x - 4, y + 4, [".kkk.", "kmmmk", ".kkk."], {"k": INK, "m": RED[2]})
    else:
        a.grid(x - 5, y + 4, ["k....k", ".kkkk."], {"k": INK})


def reed(a: Big, x: float, y: float) -> None:
    """숨 쉬는 갈대 대롱"""
    a.limb([(x, y), (x - 3, y - 3), (x - 3.4, y - 14)], [1, 1, 1], [LEAF[3], PAPER[2]], sep=INK, full=True)


DOME = [(12, 13.6), (13, 6), (19, 0.6), (27, 0.4), (34, 5), (37.4, 14), (34, 17.6), (22, 18.4), (14, 17.4)]


def bug_body(a: Big, y: float) -> None:
    """y는 딱지 꼭대기"""
    a.limb([(17, y + 16.6), (25, y + 17.6), (32, y + 17.4)], [4, 4.6, 3], HUSK, sep=INK, full=True)
    bug_shell(a, [(i, y + j) for i, j in DOME], [(18, y + 0.6), (20, y + 7), (28, y + 12), (39, y + 15.6)],
              [(21, y + 4), (25.6, y + 3), (29.4, y + 5)])


def diver(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        oar(a, (30, 35), (34, 30 + b), (43, 18 + b * 2), True)
        bug_leg(a, [(17, 37), (13, 39), (10, 43)], True)
        bug_leg(a, [(25, 38), (28, 40), (26, 43)], True)
        bug_body(a, 19 + b)
        bug_leg(a, [(19, 38 + b), (17, 41), (18, 43)])
        oar(a, (27, 37.6 + b), (31, 37.6 + b), (43.4, 40.6))
        bug_head(a, 12.6, 28 + b, "calm")
        reed(a, 7.6, 33 + b)
    elif f == 2:
        oar(a, (30, 33), (36, 26), (41, 11), True)
        bug_leg(a, [(17, 38), (12, 40), (8, 43)], True)
        a.pose(-8, (24, 40))
        bug_body(a, 21)
        a.pose()
        bug_leg(a, [(19, 40), (15, 41), (14, 43)])
        oar(a, (27, 37.6), (34, 34), (32, 14))
        bug_head(a, 12.4, 33.4, "keen")
        reed(a, 7.4, 38)
    elif f == 3:
        # 노를 젓고 나서 몸을 말아 구른다
        for y, x0, x1 in ((20, 36, 43), (27, 38, 45), (34, 37, 43)):
            a.limb([(x0, y), (x1, y)], [0.6, 0.6], [WATER[4]])
        m = a.ell(19, 28.6, 15, 15, SHELL, sep=INK, full=True, bias=-0.12)
        d = np.hypot(a.xx - 19, a.yy - 28.6)
        paint(a, m & (d > 12.8) & (a.yy > 20), BRASS[2])
        paint(a, m & (d > 12.8) & (a.yy > 34), BRASS[1])
        for k in (30, 100):
            q = spline([polar((19, 28.6), k + i * 24, 12.6 - i * 2.4) for i in range(5)], 10)
            a.line([tuple(v) for v in q], NIGHT[0], m)
        a.limb([(10, 21), (14, 17), (19, 16)], [0.8, 1.6, 0.9], [WHITE], clip=m)
        oar(a, (24, 31), (29, 35), (15, 38.4))
        a.pose(-24, (12, 28))
        goggles(a, 11, 27, "keen")
        a.pose()
    else:
        a.pose(22, (30, 38))
        oar(a, (30, 31), (31, 24), (33, 9), True)
        bug_leg(a, [(17, 37), (12, 40), (9, 36)], True)
        bug_body(a, 20)
        bug_leg(a, [(19, 38), (16, 42), (11, 43)])
        bug_head(a, 12.6, 29, "hurt")
        a.pose()
        oar(a, (27, 38), (29, 40), (41, 40.6))
    done(a)
    if f == 3:
        drops(a, [(41, 41, 1), (37, 13, 1)])
    if f == 4:
        drops(a, [(5, 22, 1), (8, 38, 1)])
    return a


# ---------------------------------------------------------------- 황소개구리
FW, FH, OX = 144, 112, 86
HIDE = [LEAF[0], LEAF[1], LEAF[2], LEAF[3], LEAF[4]]
HIDE_FAR = HIDE[:4]
PAUNCH = [PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
SAC = [BRASS[1], BRASS[2], BRASS[3], P["fire"][4]]  # 목 밑의 노란 울음주머니
HORN = [DIRT[1], DIRT[3], PAPER[2], PAPER[3]]
TONGUE = [RED[1], ROSE[1], ROSE[2]]


def mat(a: Big, cx: float, w: float) -> None:
    """짚으로 엮은 멍석. 테두리를 새끼로 감쳤다"""
    clip = a.yy < GROUND
    m = a.ell(cx, 100, w, 8.4, [DIRT[3], DIRT[4], DIRT[5]], sep=INK, full=True, clip=clip, bias=0.1)
    d = np.hypot((a.xx - cx) / w, (a.yy - 100) / 8.4)
    ang = np.degrees(np.arctan2((a.yy - 100) / 8.4, (a.xx - cx) / w))
    weave = ((np.floor(a.xx / 3) + np.floor(a.yy / 2)) % 2 == 0) & (d < 0.84)
    a.tone(m & weave, [DIRT[3], DIRT[4], DIRT[5]], -1)
    paint(a, m & (d >= 0.9), DIRT[2])
    paint(a, m & (d >= 0.9) & (ang % 12 < 6), DIRT[4])


def mottle(a: Big, m: np.ndarray, pts: Sequence[tuple[float, float, float]]) -> None:
    """등과 다리의 짙은 얼룩. 명암 위에 한 단계만 눌러 둥근 맛을 살린다"""
    for x, y, r in pts:
        x0, y0 = a.at(x, y)
        a.tone(m & (np.hypot((a.xx - x0) / r, (a.yy - y0) / (r * 0.72)) <= 1), HIDE, -1)


def warts(a: Big, m: np.ndarray, pts: Sequence[Pt]) -> None:
    for x, y in pts:
        a.ell(x, y, 1.8, 1.6, HIDE[2:], sep=HIDE[0], clip=m, bias=0.15)


def web_foot(a: Big, x: float, y: float, k: float = 1, far: bool = False, up: float = 0) -> None:
    """물갈퀴 발. k는 크기, up은 발끝이 들린 각도"""
    keep = a.ang, a.piv, a.off
    a.pose(up, (x + 4, y))
    c = HIDE_FAR if far else HIDE
    clip = a.yy < GROUND
    tips = [(x - 17 * k, y + 2.2), (x - 10 * k, y + 3), (x - 2.6 * k, y + 3)]
    root = (x + 3 * k, y - 3)
    web = a.poly_mask([(x + 7 * k, y - 5), tips[0], tips[1], tips[2], (x + 7 * k, y + 4)]) & clip
    a._sep(web, INK, True)
    paint(a, web, c[1])
    a.limb([(x + 7 * k, y - 3), (x + 5 * k, y + 1)], [4, 3], c, clip=clip)
    for tx, ty in tips:
        a.limb([root, ((root[0] + tx) / 2 - 1, (root[1] + ty) / 2 - 0.8), (tx, ty)], [2, 1.5, 1.5], c[1:], clip=clip, bias=0.15)
        a.ell(tx, ty, 2.7, 2.2, c[1:], sep=c[0], clip=clip, bias=0.1)
    a.ang, a.piv, a.off = keep


def haunch(a: Big, x: float, y: float, rx: float, ry: float, far: bool = False) -> None:
    c = HIDE_FAR if far else HIDE
    m = a.ell(x, y, rx, ry, c, sep=INK, full=True, bias=-0.06)
    mottle(a, m, [(x + rx * 0.3, y - ry * 0.3, 4.6), (x - rx * 0.2, y + ry * 0.35, 3.6), (x + rx * 0.62, y + ry * 0.3, 3)])


def bull_arm(a: Big, pts: Sequence[Pt], fingers: float, far: bool = False, r: Sequence[float] = (7.6, 6.6, 5)) -> None:
    """굵은 팔. fingers는 손가락이 향하는 각도"""
    c = HIDE_FAR if far else HIDE
    m = a.limb(pts, r, c, sep=INK, full=True, bias=-0.04)
    mottle(a, m, [((pts[0][0] + pts[1][0]) / 2, (pts[0][1] + pts[1][1]) / 2, 3.8), (pts[1][0] + 2, pts[1][1] + 1, 2.6)])
    x, y = pts[-1]
    for t in (-48, -16, 16, 48):
        a.limb([polar((x, y), fingers + t, 3), polar((x, y), fingers + t, 9)], [2, 1.7], c[1:], sep=INK, full=True)
        a.ell(*polar((x, y), fingers + t, 9), 1.5, 1.5, c[2:])
    a.ell(x, y, 5.2, 4.8, c)


def bell(a: Big, x: float, y: float, rot: float = 0) -> None:
    """목에 건 워낭"""
    a.pose(rot, (x, y - 6))
    m = a.shape([(x - 3, y - 5), (x + 3, y - 5), (x + 5, y + 2), (x + 6.4, y + 5), (x - 6.4, y + 5), (x - 5, y + 2)], False)
    a.puff(m, BRASS, 5, sep=INK, full=True)
    a.line([(x - 5, y + 2), (x + 5, y + 2)], BRASS[0], m)
    a.ell(x, y + 7, 1.8, 1.8, [BRASS[0], BRASS[1]], sep=INK, full=True)
    a.pose()


def collar(a: Big, pts: Sequence[Pt], tilt: float = 0) -> None:
    """붉은 꼰 줄. tilt는 머리가 기운 만큼 따라 도는 각도"""
    mid = pts[len(pts) // 2]
    a.pose(tilt, (mid[0], mid[1] - 12))
    m = a.limb(pts, [2.2] * len(pts), RED[1:], sep=INK, full=True)
    _, t = along(a, pts, [2.2] * len(pts))
    paint(a, m & ((t * 11 + a.yy * 0.12) % 1 < 0.28), RED[0])
    a.pose()


# 눈 하나. 왼쪽이 먼 눈. 가로로 누운 눈동자
BULL_EYES = {
    "lazy": ([".........", "kkkkkkkkk", "yyykkkkyo", ".yykkkyo.", "..yyyyo.."], ["..........", "kkkkkkkkkk", "oyykkkkkyy", ".oyykkkyy.", "..oyyyyy.."]),
    "keen": (["kk.......", "kkkkk....", "yyykkkkk.", "wykkkkykk", ".yykkyyo.", "..yyyyo.."], [".......kk.", "....kkkkkk", ".kkkkkkkyy", "kkwykkkkyo", ".oyykkyyo.", "..oyyyyo.."]),
    "wide": (["..yyyyy..", ".yyyyyyy.", "yywkkkkyo", "yykkkkkyo", "yykkkkkyo", ".yyyyyyo.", "..yyyoo.."], ["..yyyyy...", ".yyyyyyyy.", "yyywkkkkyo", "yyykkkkkyo", "yyykkkkkyo", ".yyyyyyyo.", "..yyyyoo.."]),
    "shut": ([".........", "..kkkkk..", ".kk...kk.", "kk.....kk", "........."], ["..........", "..kkkkkk..", ".kk....kk.", "kk......kk", ".........."]),
    "ouch": (["kk.......", ".kkkk....", "...kkkkk.", ".kkkk....", "kk......."], [".......kk.", "....kkkk..", ".kkkkk....", "....kkkk..", ".......kk."]),
}


def bull_head(a: Big, x: float, y: float, eyes: str, mouth: str, k: float = 1, tilt: float = 0, ring: float = 0) -> None:
    """쇠뿔 같은 돌기와 코뚜레를 단 넓적한 머리. k는 볼이 부푼 정도, ring은 코뚜레가 흔들리는 폭"""
    a.pose(tilt, (x, y + 10))
    ex = ((x - 17, y - 13), (x + 14, y - 13.6))
    # 뿔
    for s, (hx, hy) in ((-1, (x - 25, y - 11)), (1, (x + 24, y - 12))):
        pts = [(hx, hy), (hx + s * 7, hy - 3), (hx + s * 9.6, hy - 9), (hx + s * 6, hy - 15)]
        m = a.limb(pts, [5, 4.2, 2.8, 0.6], HORN, sep=INK, full=True)
        _, t = along(a, pts, [5, 4.2, 2.8, 0.6])
        paint(a, m & (t > 0.12) & (t < 0.36) & ((t * 25) % 2 < 0.9), DIRT[1])
        a.ell(hx - s * 0.6, hy + 1.6, 5.4, 4.6, HIDE_FAR if s < 0 else HIDE, sep=INK, full=True)
    for i, (px, py) in enumerate(ex):
        a.ell(px, py, 9.4, 9, HIDE, sep=INK, full=True, bias=0.04)
    # 위턱이 아래턱을 덮는 두툼한 머리
    jw = 31 * k
    q = 5 if mouth == "roll" else 0  # 숨을 머금어 둥글게 부푼 볼
    jaw = a.shape([(x - jw, y + 1), (x - jw + 1, y + 9 + q * 0.4), (x - 20 - q, y + 17), (x, y + 19.6), (x + 20 + q, y + 17), (x + jw - 2, y + 9 + q * 0.4), (x + jw - 1, y + 1), (x, y - 4)])
    a.puff(jaw, SAC, 10, sep=INK, full=True, bias=-0.04)
    m = a.shape([(x - jw, y + 5), (x - jw - 0.4, y - 2 - q * 0.6), (x - 25 - q * 1.2, y - 10), (x - 12, y - 14), (x, y - 13), (x + 12, y - 14.6), (x + 25 + q * 1.2, y - 10), (x + jw, y - 2 - q * 0.6), (x + jw, y + 5), (x + 18, y + 8), (x - 2, y + 7), (x - 18, y + 8)])
    a.puff(m, HIDE, 11, sep=INK, full=True, bias=-0.02)
    for px, py in ex:
        a.ell(px, py + 0.6, 8.6, 8, HIDE, bias=0.04)
    mottle(a, m, [(x + 22, y - 3, 4.4), (x + 14, y + 3, 3), (x - 24, y - 1, 3.4), (x, y - 9, 3)])
    warts(a, m, [(x + 26, y + 1), (x + 19, y - 1), (x - 27, y + 3), (x + 1, y - 10)])
    lg = {"k": INK, "y": BRASS[3], "o": BRASS[2], "w": WHITE}
    # 입
    lip = [(x - jw + 1, y + 6), (x - 20, y + 9.4), (x - 2, y + 8), (x + 18, y + 9.4), (x + jw - 1, y + 5)]
    if mouth in ("shut", "roll"):
        s = [tuple(v) for v in spline(lip, 10)]
        a.line([(u, v + 1) for u, v in s], INK)
        a.line([(u, v) for u, v in s], INK)
        a.line([(u, v - 1) for u, v in s[8:-8]], HIDE[4])
        if mouth == "roll":
            # 입술 사이로 말린 혀
            a.ell(x - 12, y + 11, 7.6, 6.4, TONGUE, sep=INK, full=True, bias=0.1)
            q = [polar((x - 12, y + 11), 200 - i * 36, 5.4 - i * 0.46) for i in range(11)]
            a.line([tuple(v) for v in spline(q, 6)], RED[1])
    else:
        w, h, dy = {"open": (22, 9, 13), "gape": (27, 14, 14), "yelp": (13, 6, 13), "grit": (22, 5, 11.6)}[mouth]
        g = a.ell(x - 5, y + dy, w, h, [RED[0]], sep=INK, full=True)
        a.ell(x - 5, y + dy - h * 0.7, w * 0.8, h * 0.4, [RED[1]], clip=g)
        if mouth == "grit":
            paint(a, g, IV[3])
            paint(a, g & (np.floor(a.xx - x) % 6 == 0), IV[1])
            paint(a, g & (np.floor(a.yy) == math.floor(y + dy)), INK)
        else:
            a.ell(x - 5, y + dy + h * 0.72, w * 0.72, h * 0.5, TONGUE, clip=g, bias=0.1)
    # 콧구멍과 코뚜레
    nx, ny = x - 5, y - 3
    a.stamp(nx - 4, ny, [(0, 0), (-1, 0), (0, 1)], INK)
    a.stamp(nx + 4, ny, [(0, 0), (1, 0), (0, 1)], INK)
    q = [(nx - 4, ny + 1), (nx - 5.4 + ring, ny + 6), (nx + ring * 1.4, ny + 9.4), (nx + 5.4 + ring, ny + 6), (nx + 4, ny + 1)]
    a.limb(q, [1.3] * 5, BRASS[1:], sep=INK, full=True, bias=0.1)
    # 눈과 흰 눈썹
    for (px, py), rows, w in zip(ex, BULL_EYES[eyes], (9, 10)):
        bx, by = a.ip(px, py)
        a.cv.grid(bx - w // 2 - 1, by - len(rows) // 2 + 1, rows, lg)
    up = {"lazy": 0, "keen": 1.6, "wide": -2.4, "shut": -1, "ouch": 1}[eyes]
    for s, (px, py) in zip((1, -1), ex):
        a.limb([(px + s * 6, py - 5 + up), (px, py - 7), (px - s * 6, py - 5.6), (px - s * 9, py - 2 - up * 0.4)], [1.4, 2, 1.8, 0.6], IV[1:], sep=INK, full=True)
    a.pose()


def paunch(a: Big, cx: float, y: float, rx: float, ry: float) -> np.ndarray:
    """산만 한 배. 앞은 크림색, 등 쪽은 풀빛"""
    m = a.ell(cx, y, rx, ry, HIDE, sep=INK, full=True, bias=-0.08)
    mottle(a, m, [(cx + rx * 0.78, y - ry * 0.4, 5), (cx + rx * 0.86, y, 4), (cx + rx * 0.62, y - ry * 0.68, 3.6)])
    b = a.ell(cx - rx * 0.16, y + ry * 0.1, rx * 0.8, ry * 0.92, PAUNCH, clip=m, bias=0.02)
    return b


def creases(a: Big, m: np.ndarray, cx: float, y: float, rx: float, ry: float) -> None:
    """접힌 뱃살과 배꼽"""
    for t, w in ((0.16, 0.5), (0.46, 0.58)):
        a.fold([(cx - rx * w - 4, y + ry * t - 3), (cx - 6, y + ry * t + 2), (cx + rx * w - 10, y + ry * t - 2)], m, PAUNCH, 1.1)
    a.stamp(cx - 9, y + ry * 0.32, [(0, 0), (1, 1), (2, 0), (1, 0)], DIRT[2])


def sat(f: str) -> Big:
    """첫 줄. 멍석에 앉은 모습"""
    a = Big(FW, FH)
    b = 1 if f == "breathe" else 0
    dx = {"strike": 9, "hurt": 3, "ready": 5}.get(f, 0)
    cx = OX + dx
    mat(a, OX, 53)
    hx, hy = cx - 6, 33 + b
    if f == "ready":
        hy = 36
    if f == "strike":
        hx, hy = cx - 14, 40
    if f == "cast":
        hy = 29
    haunch(a, cx - 33, 86, 12, 14, True)
    web_foot(a, cx - 38, 101, 1, True, up=26 if f == "hurt" else 0)
    rx, ry = 37 + b, 32 - b * 0.4
    m = paunch(a, cx, 72, rx, ry)
    creases(a, m, cx, 72, rx, ry)
    haunch(a, cx + 28, 87, 17, 15)
    web_foot(a, cx + 16, 102.6, 1.15)
    if f == "ready":
        bull_arm(a, [(cx - 27, 60), (cx - 38, 70), (cx - 30, 80)], 250, True)
    elif f == "strike":
        bull_arm(a, [(cx - 30, 64), (cx - 42, 78), (cx - 46, 92)], 235, True)
    elif f == "cast":
        bull_arm(a, [(cx - 28, 60), (cx - 42, 70), (cx - 34, 82)], 290, True)
    elif f == "hurt":
        bull_arm(a, [(cx - 27, 58), (cx - 42, 54), (cx - 50, 42)], 110, True)
    else:
        bull_arm(a, [(cx - 27, 58 + b), (cx - 38, 69 + b), (cx - 32, 79)], 260, True)
    collar(a, [(hx - 24, hy + 13), (hx - 14, hy + 20), (hx - 2, hy + 21.4), (hx + 14, hy + 19.6), (hx + 26, hy + 11)], {"hurt": 11, "strike": -6}.get(f, 0))
    if f != "cast":
        bell(a, hx - 4, hy + 29, {"hurt": 24, "strike": -18}.get(f, 0))
    if f in ("idle", "breathe"):
        bull_head(a, hx, hy, "lazy", "shut")
    elif f == "ready":
        bull_head(a, hx, hy, "keen", "roll", 1.18)
    elif f == "strike":
        bull_head(a, hx, hy, "keen", "open", tilt=-6, ring=-1)
        # 길게 뻗은 혀. 끝이 뭉툭하고 끈적하다
        pts = [(hx - 4, hy + 15), (hx - 24, hy + 18), (hx - 50, hy + 12), (7.6, hy + 17)]
        t = a.limb(pts, [5.6, 4.6, 4.2, 6.4], TONGUE, sep=INK, full=True, bias=0.08)
        a.line([(hx - 6, hy + 16), (hx - 24, hy + 19), (hx - 48, hy + 13)], RED[1], t)
        a.limb([(5, hy + 13), (9, hy + 12.4)], [0.8, 0.8], [WHITE], clip=t)
    elif f == "cast":
        bull_head(a, hx, hy, "shut", "shut")
        s = a.ell(hx - 7, hy + 34, 25, 21, SAC, sep=INK, full=True, bias=0.02)
        a.limb([(hx - 24, hy + 30), (hx - 20, hy + 23), (hx - 13, hy + 18.4)], [1, 2, 1.1], [WHITE], clip=s)
        for q in ([(hx + 2, hy + 50), (hx + 9, hy + 45), (hx + 13, hy + 38)], [(hx - 26, hy + 40), (hx - 21, hy + 46), (hx - 14, hy + 50)]):
            a.line(q, BRASS[1], s)
        # 우렁찬 울음이 번지는 물결
        for i, r in enumerate((31, 38)):
            q = [(hx - 7 + math.cos(math.radians(t)) * r, hy + 34 + math.sin(math.radians(t)) * r * 0.84) for t in range(158, 203, 8)]
            a.limb(q, [0.6, *[1.3] * (len(q) - 2), 0.6], [BRASS[3 - i]], sep=INK, full=True)
    else:
        bull_head(a, hx + 4, hy + 2, "ouch", "yelp", tilt=11, ring=3)
    ax = cx + 27
    if f == "strike":
        bull_arm(a, [(ax, 60), (ax + 10, 72), (ax - 2, 84)], 230)
    elif f == "cast":
        bull_arm(a, [(ax, 58), (ax + 12, 70), (ax + 2, 82)], 250)
    elif f == "hurt":
        bull_arm(a, [(ax, 60), (ax + 13, 66), (ax + 13, 80)], 280)
    else:
        bull_arm(a, [(ax, 58 + b), (ax + 11, 71 + b), (ax - 3, 80 + b * 0.5)], 200)
    a.outline()
    if f == "hurt":
        drops(a, [(30, 24, 2), (26, 62, 1), (136, 30, 1)])
    return a


def sole(a: Big, m: np.ndarray, x: float, y: float, rot: float, k: float = 1) -> None:
    """뱃속에서 밀어낸 발바닥 자국. 볼록하게 솟아 왼쪽 위가 밝고 오른쪽 아래에 그늘이 진다"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (x, y))
    parts = [(x, y - 3 * k, 4.4 * k, 4 * k), (x + 0.8 * k, y + 1.4 * k, 3 * k, 4 * k), (x + 0.6 * k, y + 5.4 * k, 3.2 * k, 3 * k)]
    toes = [(x + dx * k, y + dy * k, 1.5 * k, 1.6 * k) for dx, dy in ((-4.6, -7.6), (-1.6, -9.2), (1.6, -9), (4.6, -7))]
    for col, d in ((DIRT[2], 1.3), (PAPER[3], 0)):
        for u, v, p, q in parts + toes:
            x0, y0 = a.at(u, v)
            t = math.radians(rot)
            dx, dy = a.xx - x0 - d, a.yy - y0 - d
            p, q = p + d * 0.4, q + d * 0.4
            paint(a, m & (np.hypot((dx * math.cos(t) + dy * math.sin(t)) / p, (-dx * math.sin(t) + dy * math.cos(t)) / q) <= 1), col)
    a.ang, a.piv, a.off = keep


def straw(a: Big, pts: Sequence[tuple[int, int, int, int]]) -> None:
    """튀어 오른 멍석 지푸라기"""
    for x, y, dx, dy in pts:
        a.limb([(x, y), (x + dx, y + dy)], [0.9, 0.7], [DIRT[4], DIRT[5]], sep=INK, full=True)


def full(f: str) -> Big:
    """둘째 줄. 누군가를 삼켜 배가 터질 듯하다"""
    a = Big(FW, FH)
    if f == "strike":
        # 배로 깔아뭉갠 순간. 팔다리가 들린다
        mat(a, OX - 6, 55)
        bull_arm(a, [(40, 84), (26, 80), (16, 69)], 130, True)
        a.limb([(106, 72), (118, 60)], [9, 5.6], HIDE_FAR, sep=INK, full=True)
        web_foot(a, 117, 56, 0.9, True, up=104)
        m = a.ell(76, 82, 51, 25.4, HIDE, sep=INK, full=True, bias=-0.06)
        mottle(a, m, [(104, 68, 6), (114, 76, 5), (92, 62, 5), (100, 80, 4)])
        warts(a, m, [(98, 65), (110, 71), (88, 63)])
        c = a.ell(70, 95, 45, 14, PAUNCH, clip=m, sep=HIDE[0], bias=0.1)
        sole(a, c, 82, 96, -70, 0.9)
        sole(a, c, 56, 97, -110, 0.9)
        m = a.ell(113, 86, 16, 12, HIDE, sep=INK, full=True)
        mottle(a, m, [(117, 82, 4), (107, 88, 3)])
        a.limb([(122, 84), (130, 74)], [7, 5], HIDE, sep=INK, full=True)
        web_foot(a, 129, 71, 0.95, up=112)
        collar(a, [(24, 72), (34, 80), (48, 82), (64, 78), (75, 70)])
        bell(a, 47, 89, -8)
        bull_head(a, 49, 58, "keen", "grit", 1.06, -5)
        bull_arm(a, [(86, 74), (98, 62), (104, 44)], 80)
        straw(a, [(14, 100, -6, -4), (17, 91, -5, -8), (136, 98, 4, -5), (7, 87, -3, -4), (132, 91, 5, -3)])
        return a.outline()
    b = 1 if f == "breathe" else 0
    if f == "spit":
        cx = OX + 6
        mat(a, OX, 53)
        haunch(a, cx - 32, 87, 12, 13, True)
        web_foot(a, cx - 38, 101, 1, True)
        m = paunch(a, cx, 75, 35, 29.6)
        for t, w in ((0.0, 0.5), (0.26, 0.6), (0.5, 0.62), (0.72, 0.5)):
            a.fold([(cx - 35 * w - 6, 75 + 29 * t - 4), (cx - 8, 75 + 29 * t + 3), (cx + 35 * w - 12, 75 + 29 * t - 3)], m, PAUNCH, 1.3)
        haunch(a, cx + 27, 88, 17, 14.6)
        web_foot(a, cx + 16, 102.6, 1.15)
        bull_arm(a, [(cx - 27, 62), (cx - 40, 76), (cx - 27, 85)], 10, True)
        hx, hy = cx - 14, 35
        collar(a, [(hx - 20, hy + 22), (hx - 8, hy + 28), (hx + 8, hy + 28), (hx + 22, hy + 21), (hx + 27, hy + 8)])
        bell(a, hx + 8, hy + 37, -20)
        bull_head(a, hx, hy, "wide", "gape", 1.04, -10, -2)
        # 입에서 튀어나온 침 덩이와 늘어진 침
        for x0, y0, x1, y1 in ((-20, 21, -21, 37), (-10, 26, -10, 35)):
            a.limb([(hx + x0, hy + y0), (hx + x0 - 1, (hy * 2 + y0 + y1) / 2), (hx + x1, hy + y1)], [1, 1, 1], [WATER[3], WATER[4]], sep=INK, full=True)
            a.ell(hx + x1, hy + y1, 1.8, 2.2, [WATER[2], WATER[3], WATER[4]], sep=INK, full=True)
        for x0, y0, w, h in ((-31, 13, 8, 6.6), (-47, 2, 5, 5.6), (-46, 22, 5.6, 4.6), (-59, 13, 3.4, 3.6)):
            t = a.ell(hx + x0, hy + y0, w, h, [WATER[1], WATER[2], WATER[3], WATER[4]], sep=INK, full=True, bias=0.1)
            a.limb([(hx + x0 - w * 0.5, hy + y0 - h * 0.1), (hx + x0 - w * 0.1, hy + y0 - h * 0.55)], [w * 0.13, w * 0.13], [WHITE], clip=t)
        bull_arm(a, [(cx + 26, 62), (cx + 38, 74), (cx + 18, 82)], 185)
        a.outline()
        drops(a, [(18, 24, 2), (30, 18, 1), (6, 34, 1), (12, 64, 2), (40, 72, 1), (26, 72, 2)])
        return a
    cx = OX
    mat(a, OX, 54)
    hx, hy = cx - 4, 28 + b
    web_foot(a, cx - 40, 101, 0.95, True)
    if f == "hurt":
        a.pose(4, (cx, 104))
    rx, ry = 46 + b, 38.4 - b * 0.4
    y = 107 - ry - 0.4
    if f != "hurt":
        bull_arm(a, [(cx - 30, 50 + b), (cx - 47, 56 + b), (cx - 48 - b, 71)], 285, True, (7, 6.4, 5))
    else:
        bull_arm(a, [(cx - 30, 50), (cx - 49, 46), (cx - 56, 32)], 110, True, (7, 6.4, 5))
    m = paunch(a, cx, y, rx, ry)
    a.limb([(cx - 31, y - 9), (cx - 27, y - 17), (cx - 20, y - 23)], [0.9, 1.8, 1], [IV[3], WHITE], clip=m)
    p = {"idle": [(cx - 14, 76, -14), (cx + 9, 86, 24)], "breathe": [(cx - 16, 72, -20), (cx + 10, 82, 14)], "hurt": [(cx - 22, 76, -38), (cx + 10, 78, 34)]}[f]
    for u, v, t in p:
        sole(a, m, u, v, t, 1.35 if f == "hurt" else 1.05)
    a.pose()
    hk = a.ell(cx + 37, 94, 14, 11, HIDE, sep=INK, full=True)
    mottle(a, hk, [(cx + 41, 90, 4), (cx + 33, 97, 3)])
    web_foot(a, cx + 27, 102.6, 1.1, up=0 if f != "hurt" else 8)
    collar(a, [(hx - 27, hy + 13), (hx - 15, hy + 20.6), (hx - 2, hy + 22), (hx + 15, hy + 20), (hx + 28, hy + 11)], 10 if f == "hurt" else 0)
    bell(a, hx - 6, hy + 28, 30 if f == "hurt" else 8)
    if f == "hurt":
        bull_head(a, hx + 5, hy + 5, "ouch", "yelp", 1.06, 10, 3)
        bull_arm(a, [(cx + 32, 52), (cx + 45, 48), (cx + 45, 34)], 88, r=(7, 6.4, 5))
    else:
        bull_head(a, hx, hy, "lazy", "shut", 1.08)
        bull_arm(a, [(cx + 32, 52 + b), (cx + 47 + b, 62 + b), (cx + 36 + b, 74)], 200, r=(7, 6.6, 5))
    a.outline()
    if f == "hurt":
        drops(a, [(16, 52, 2), (22, 20, 1), (138, 14, 1)])
    return a


COLS = (("idle", "breathe", "ready", "strike", "cast", "hurt"), ("idle", "breathe", "strike", "hurt", "spit"))
BULL = [[lambda f=f, fn=fn: fn(f) for f in row] for fn, row in zip((sat, full), COLS)]


# ---------------------------------------------------------------- 노리개
def charm() -> Cv:
    """울음주머니. 볼이 터지게 우는 개구리를 새기고 붉은 매듭과 술을 달았다"""
    a = Big(24, 24)
    a.cv.grid(9, 1, [".RRr.", "R...d", "R...d", ".Rrd.", "..r..", "..r.."], {"r": RED[2], "R": RED[3], "d": RED[1]})
    a.ell(11.5, 10.4, 9, 3.6, HIDE[2:], sep=INK, full=True, bias=0.1)
    for x in (5.5, 17.5):
        a.ell(x, 7.5, 3.4, 3.4, HIDE[2:], bias=0.1)
        a.cv.grid(int(x) - 1, 6, [".ww.", "wkkw", "wkkw", ".ww."], {"w": WHITE, "k": INK})
    m = a.ell(11.5, 15.6, 7.4, 4.6, SAC, sep=INK, full=True, bias=0.04)
    a.limb([(7, 15), (8.4, 13.4)], [0.8, 0.9], [WHITE], clip=m)
    a.cv.grid(9, 20, ["RRrrdd", "R.Rr.d", "R.Rr.d"], {"r": RED[2], "R": RED[3], "d": RED[1]})
    a.outline()
    return a.cv


# ---------------------------------------------------------------- 묶기
MOBS: dict[str, Callable[[int], Big]] = {"tadpole": tadpole, "treefrog": treefrog, "frog": frog, "diver": diver}


def main() -> None:
    rows = [[fn(f) for f in range(5)] for fn in MOBS.values()]
    for name, row in zip(MOBS, rows):
        for i, a in enumerate(row):
            px = np.array(a.cv.im)
            rim = np.concatenate([px[0], px[-1], px[:, 0], px[:, -1]])
            assert not ((rim[:, 3] > 0) & (rim[:, :3] != rgba(INK)[:3]).any(-1)).any(), f"{name} {i}: 가장자리 잘림"
            low = int(np.nonzero(px[:, :, 3])[0].max())
            assert low == FOOT + 1 or i == 3, f"{name} {i}: 발바닥 y={low}"
    im = sheet([[a.cv for a in row] for row in rows], 48, 48)
    assert not off_palette(im), off_palette(im)
    save(im, "mobs_frogpond.png", {"fw": 48, "fh": 48, "rows": list(MOBS)})

    rows = [[fn() for fn in row] for row in BULL]
    for i, row in enumerate(rows):
        check(f"bullfrog {i}", row)
    im = sheet([[a.cv for a in row] for row in rows], FW, FH)
    assert not off_palette(im), off_palette(im)
    top = int(np.nonzero(np.array(rows[0][0].cv.im)[:, :, 3])[0].min())
    save(im, "boss_bullfrog.png", {
        "fw": FW, "fh": FH, "ox": OX, "oy": GROUND + 1, "tall": GROUND + 1 - top,
        "rows": [{c: i for i, c in enumerate(cols)} for cols in COLS],
    })


if __name__ == "__main__":
    main()
