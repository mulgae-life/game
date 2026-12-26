"""곁 사냥터 "대숲": 죽순, 대벌레, 사마귀, 판다, 왕대와 왕 당랑 검객, 사마귀 낫 노리개.

실행: python3 tools/art/den_bamboo.py [--preview 폴더]
결과: public/assets/mobs_bamboo.png/json(48x48, 다섯 칸씩 한 줄에 한 종), boss_mantisking.png/json(144x128, 일곱 칸과 네 칸)
몹의 칸은 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다. 발바닥 외곽선은 몹 y=45, 왕 y=125.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

from boss_kit import Big, finish, plug, polar
from mob_kit import WHITE, Pt, Ramp, check, face, paint, spline
from pix import INK, PAL, Cv, off_palette, preview, rgba, save, sheet

P = PAL
IV, HAIR, DIRT, PAPER, LACQ = P["ivory"], P["hair"], P["dirt"], P["paper"], P["lacquer"]
RED, FIRE, ROSE, BRASS, STEEL = P["red"], P["fire"], P["rose"], P["brass"], P["steel"]
LEAF, GRASS, HEAL, NIGHT, BLUE, TEAL = P["leaf"], P["grass"], P["heal"], P["night"], P["blue"], P["teal"]
FOOT = 45  # 몹의 발바닥 외곽선이 놓이는 줄

BLADE = [LEAF[1], LEAF[2], LEAF[3], LEAF[4]]  # 댓잎
BLADE_FAR = [LEAF[0], LEAF[1], LEAF[2]]
CREAM = [PAPER[1], PAPER[3], IV[3], WHITE]
CLOTH = [IV[1], IV[2], IV[3], WHITE]
EYE = {
    "k": INK, "w": WHITE, "p": ROSE[2], "r": RED[2], "m": RED[0], "t": ROSE[1], "b": BLUE[3], "B": BLUE[4],
    "y": BRASS[3], "o": BRASS[2], "g": LEAF[1], "G": HEAL[3], "h": HAIR[2],
}


# ================================================================ 함께 쓰는 붓
def mix(p: Pt, q: Pt, k: float) -> Pt:
    return (p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k)


def over(a: Big, draw: Callable[[Big], None]) -> None:
    """다 그린 그림 위에 따로 외곽선을 두른 조각을 얹는다"""
    c = Big(a.w, a.h)
    draw(c)
    a.cv.paste(c.outline().cv, 0, 0)


def dash(a: Big, lines: Sequence[Sequence[Pt]], c: str = IV[3]) -> None:
    """외곽선 없는 움직임 선. 몸을 덮지 않는다"""
    free = ~a._alpha()
    for ln in lines:
        a.line(ln, c, free)


def leaf(a: Big, p: Pt, deg: float, ln: float, w: float = 1.7, ramp: Ramp = BLADE, bend: float = 0) -> None:
    """길쭉한 댓잎. 끝이 뾰족하다"""
    mid = polar(p, deg, ln * 0.42)
    a.limb([p, mid, polar(mid, deg + bend, ln * 0.58)], [0.6, w, 0.4], ramp, sep=INK, full=True)


def sprig(a: Big, p: Pt, q: Pt, leaves: Sequence[tuple[float, float]], r: float = 1.0, w: float = 1.6) -> None:
    """댓가지. leaves는 끝에서 벌어지는 잎의 (각도, 길이)"""
    a.limb([p, q], [r, r * 0.9], [LEAF[1], LEAF[3], LEAF[4]], sep=INK, full=True)
    for d, ln in leaves:
        leaf(a, q, d, ln, w)


def fall(a: Big, spots: Sequence[tuple[float, float, float]], ln: float = 5) -> None:
    """흩날리는 댓잎"""
    for x, y, d in spots:
        over(a, lambda c: c.limb([(x, y), polar((x, y), d, ln * 0.5), polar((x, y), d + 12, ln)], [0.6, 1.4, 0.5], BLADE[1:]))


def drops(a: Big, pts: Sequence[tuple[int, int]], c: Sequence[str] = (WHITE, BLUE[3])) -> None:
    for x, y in pts:
        a.cv.grid(x, y, [".k.", "kwk", "kbk", ".k."], {"k": INK, "w": c[0], "b": c[1]})


# ================================================================ 죽순
HUSK = [DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
FLESH = [DIRT[4], PAPER[3], P["glow"][0], WHITE]
KID_FACE = [
    "kkk....kk",
    "kwk...kwk",
    "kkk...kkk",
    "kkk...kkk",
    "p.......p",
    "..kkkk...",
]
KID_STRAIN = [
    ".........",
    "k.k..k.k.",
    ".k....k..",
    ".........",
    "pp.....pp",
    "..kwwk...",
]
KID_CROUCH = [
    "kk.....kk",
    "..kk.kk..",
    "wkk...kkw",
    "wkk...kkw",
    "p.......p",
    "..kwwwk..",
]
KID_RAM = [
    "k.k..k.k.",
    ".k....k..",
    "k.k..k.k.",
    "p.......p",
    "..kwwwk..",
    "..kkkkk..",
]
KID_WAH = [
    "kkk...kkk",
    "kwwk.kwwk",
    "kwkk.kkwk",
    ".kk...kk.",
    "p..kkk..p",
    "..kmmmk..",
]


def ruler(a: Big, p: Pt, q: Pt) -> None:
    """눈금 막대"""
    m = a.limb([p, q], [1.5, 1.5], [PAPER[1], PAPER[3], IV[3]], sep=INK, full=True)
    n = int(math.hypot(q[0] - p[0], q[1] - p[1]))
    for i in range(2, n, 3):
        x, y = mix(p, q, i / n)
        a.px([(x, y)], RED[2] if i % 2 else INK)
    paint(a, m & (np.hypot(a.xx - a.at(*q)[0], a.yy - a.at(*q)[1]) < 2.2), RED[2])


def husk(a: Big, body: np.ndarray, tip: Pt, low: Pt, foot: float, bias: float = 0, ramp: Ramp = HUSK[1:], edge: str = DIRT[5]) -> None:
    """껍질 한 겹. tip의 뾰족한 끝에서 맞은편 low까지 비스듬히 여민다. 고깔 밖으로는 끝만 비죽 나온다"""
    s = 1 if tip[0] < low[0] else -1
    m = a.poly_mask([tip, mix(tip, low, 0.5), low, (low[0] + s * 6, foot), (tip[0] - s * 8, foot), (tip[0] - s * 1.6, tip[1] + 3)]) & body
    m |= a.poly_mask([tip, (tip[0] + s * 4.6, tip[1] + 2.4), (tip[0] + s * 2, tip[1] + 6), (tip[0] - s * 0.4, tip[1] + 5)])
    a.puff(m, ramp, 3.4, sep=DIRT[0], full=True, bias=bias)
    # 여민 자리의 밝은 테와 세로 결. 결이 없으면 켜켜이 쌓은 반죽으로 보인다
    a.line([(tip[0] + s * 1.4, tip[1] + 1.4), (low[0] - s * 1.6, low[1] + 0.6)], edge, m)
    for k in (0.26, 0.5, 0.74):
        x, y = mix(tip, low, k)
        a.line([(x, y + 3), (x + s * 0.4, y + 7)], ramp[0], m)
    x, y = a.at(*tip)
    paint(a, m & (np.hypot(a.xx - x, a.yy - y) < 4.4), LEAF[3])
    paint(a, m & (np.hypot(a.xx - x, a.yy - y) < 2.4), LEAF[4])


def cone(a: Big, rot: float, at: Pt, k: float, rows: Sequence[str], peel: bool = False, wide: float = 1) -> None:
    """(0, 0)이 밑동 가운데인 고깔 몸. k는 키의 배율, wide는 폭의 배율"""
    a.pose(rot, (0, 0), at)

    def s(*pts: Pt) -> list[Pt]:
        return [(x * wide, y * k) for x, y in pts]

    if peel:
        # 껍질이 바나나처럼 벗겨져 하얀 속이 드러난다
        a.puff(a.shape(s((-7, 0), (-7, -9), (-5, -17), (-1, -23), (3, -23), (5.6, -17), (7, -9), (7, 0))), FLESH, 6, sep=INK, full=True, bias=0.1)
        for y in (-19, -16):
            a.line(s((-3.6, y), (0, y + 1), (4, y)), DIRT[4])
        for d, turn in ((150, 50), (30, -50), (190, 40), (-10, -40)):
            p = ((-5 if turn > 0 else 5), (-4 if abs(turn) > 45 else -2))
            q = polar(p, d, 8)
            a.limb([p, q, polar(q, d + turn, 6)], [2.8, 2.6, 0.6], HUSK[1:], sep=INK, full=True, tip=(BLADE, 0.62))
        a.puff(a.shape(s((-8, 0), (-7, -3), (-3, -1), (0, -3), (3, -1), (7, -3), (8, 0), (0, 1.4))), HUSK[1:], 3, sep=DIRT[0], full=True)
    else:
        for d, ln in ((122, 4.6), (58, 4.6), (90, 6)):
            leaf(a, (0, -25.4 * k), d, ln, 1.7)
        b = a.shape(s((-8, 0), (-9.2, -5), (-7.8, -13), (-4.4, -21), (0, -28), (4.4, -21), (7.8, -13), (9.2, -5), (8, 0), (0, 1.4)))
        a.puff(b, BLADE, 6, sep=INK, full=True, bias=0.1)
        # 위로 갈수록 풀빛이 돈다
        for tip, low, bias, c, edge in (
            ((5, -25), (-4.4, -19.4), 0.1, BLADE, LEAF[4]),
            ((-8.4, -21), (6.4, -14.6), 0.04, HUSK[1:], DIRT[5]),
            ((10.4, -15.6), (-8, -9.6), 0, HUSK[1:], DIRT[5]),
        ):
            husk(a, b, *s(tip, low), 2 * k, bias, c, edge)
    fx = -1.4 if wide >= 1 else -0.4  # 홀쭉한 몸에서는 눈이 껍질에 잘리지 않게 가운데로 민다
    x, y = a.at(fx, -7.6 * k)
    if not peel:
        a.ell(fx, -7.4 * k, 6.4, 5, FLESH, sep=DIRT[0], full=True, bias=0.16)
        husk(a, b, *s((-11.6, -8), (9.4, -1.4)), 3 * k, 0.1)
        # 땅에서 갓 캔 하얀 밑동
        root = b & a.shape(s((-10, -1.6), (0, -0.4), (10, -1.6), (10, 4), (-10, 4)), False)
        a.puff(root, [PAPER[1], PAPER[3], IV[3]], 3, sep=DIRT[0], full=True)
        a.px(s((-5, 0.2), (-1, 0.9), (3, 0.9)), ROSE[1])
    a.pose()
    face(a, x + peel, y - 0.4 - peel * 3, rows, EYE)


def twig(a: Big, pts: Sequence[Pt], r: float = 1.25) -> None:
    """죽순의 짧은 팔다리"""
    a.limb(pts, [r] * (len(pts) - 1) + [r + 0.35], [DIRT[4], PAPER[3], IV[3]], sep=INK, full=True)


def shoot(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = 2 * f
        # 까치발. 숨쉬기에서는 키를 더 늘리려고 용을 쓴다
        for x in (22.6, 30):
            twig(a, [(x, 38), (x, 41.6 - f * 0.4)])
            a.limb([(x, 42), (x - 1.8, 44.2)], [1.1, 0.9], [DIRT[4], PAPER[3], IV[3]], sep=INK, full=True)
        twig(a, [(32, 32 - b), (38.4, 33 - b), (34, 37)])
        cone(a, 0, (26.4, 40.4 - f), 0.68 + 0.09 * f, KID_STRAIN if f else KID_FACE, wide=0.82)
        ruler(a, (12.6, 43.4), (12.6, 17.8))
        twig(a, [(18, 37 - b * 0.5), (15, 37 - b * 0.5), (13, 34 - b)])
    elif f == 2:
        # 무릎을 접고 납작 눌러앉아 힘을 모은다
        for x in (18, 33):
            twig(a, [(x + 1, 40), (x, 43), (x - 3, 43.6)], 1.3)
        ruler(a, (30, 38), (45, 26))
        cone(a, 0, (26, 42.6), 0.62, KID_CROUCH, wide=1.12)
        twig(a, [(17, 38), (13, 39), (11.4, 36)])
        twig(a, [(35, 37), (39, 36.4), (38, 32)])
    elif f == 3:
        for p in ([(34, 33), (39, 36), (43.4, 40)], [(33, 27), (38, 26), (44, 28)]):
            twig(a, p, 1.4)
        ruler(a, (32, 17), (45, 8))
        twig(a, [(31, 24), (33, 20), (35, 16)])
        cone(a, -84, (36, 29), 1.0, KID_RAM)
        twig(a, [(29, 37), (33, 40), (37, 38)])
    else:
        for q in ([(23, 39), (20, 42), (17, 43.6)], [(31, 39), (34, 42), (37, 43)]):
            twig(a, q)
        cone(a, 5, (26, 40.4), 1.04, KID_WAH, True)
        twig(a, [(20, 30), (15, 27), (12, 21)])
        twig(a, [(34, 31), (39, 28), (41, 22)])
    a = finish(a, FOOT)
    if f == 0:
        # 정수리에 맞춰 재어 본 자리
        dash(a, [[(16, 19), (17, 19)], [(19, 19), (20, 19)]], RED[3])
    elif f == 2:
        dash(a, [[(17, 18), (15, 14)], [(26, 17), (26, 12)], [(35, 18), (37, 14)]])
    elif f == 3:
        dash(a, [[(2, 21), (5, 24)], [(1, 30), (4, 30)], [(2, 39), (5, 36)]], BRASS[3])
    elif f == 4:
        over(a, lambda c: ruler(c, (6, 12), (11, 7)))
        over(a, lambda c: ruler(c, (38, 7), (43, 14)))
        drops(a, [(16, 10), (33, 14)])
    return a


# ================================================================ 대벌레
STEM = [LEAF[2], LEAF[4], PAPER[2], PAPER[3]]
STEM_FAR = [LEAF[1], LEAF[3], LEAF[4]]
HOOD = [HAIR[0], HAIR[0], HAIR[1], HAIR[2]]
NIN_FACE = ["ww.www", "wk.wkw", "ww.www"]
NIN_BLINK = ["......", "ww.www", "......"]
NIN_GLARE = ["w...ww", "ww.www", "wk.kww"]
NIN_HURT = [".kk.kk.", "kwwkwwk", "kwkkkwk", "kwwkwwk", ".kk.kk."]


def cane(a: Big, pts: Sequence[Pt], r: float, ramp: Ramp = STEM, nodes: Sequence[float] = (0.5,), end: float | None = None) -> None:
    """마디가 진 가는 줄기. nodes는 마디 자리(0~1)"""
    n = len(pts)
    m = a.limb(pts, [r + ((end if end is not None else r) - r) * i / (n - 1) for i in range(n)], ramp, sep=INK, full=True)
    s = spline([a.at(*p) for p in pts], 24)
    for k in nodes:
        i = min(len(s) - 2, max(1, int(k * (len(s) - 1))))
        (x0, y0), (x1, y1) = s[i - 1], s[i + 1]
        t = math.atan2(y1 - y0, x1 - x0)
        near = np.abs((a.xx - s[i][0]) * math.cos(t) + (a.yy - s[i][1]) * math.sin(t)) < 0.55
        paint(a, m & near & (np.hypot(a.xx - s[i][0], a.yy - s[i][1]) < r + 1.4), ramp[0])


def masked(a: Big, x: float, y: float, rot: float, rows: Sequence[str], slip: bool = False) -> None:
    """검은 복면을 쓴 길쭉한 머리"""
    a.pose(rot, (x, y))
    for q in ([(x + 1, y - 2), (x - 2, y - 7), (x - 6, y - 8.6)], [(x + 3, y - 2), (x + 4, y - 7), (x + 1.4, y - 11)]):
        a.limb(q, [0.8, 0.7, 0.6], [LEAF[3], LEAF[4]], sep=INK, full=True)
    # 매듭 끝
    for q in ([(x + 3, y), (x + 7, y - 1), (x + 10, y + 1.6)], [(x + 3, y + 1), (x + 6, y + 3), (x + 8, y + 6)]):
        a.limb(q, [0.8, 1, 0.7], RED[1:], sep=INK, full=True)
    a.limb([(x + 2, y - 0.6), (x - 2, y), (x - 7, y + 2.4)], [2.9, 3.3, 1.7], STEM, sep=INK, full=True)
    if slip:
        # 복면이 턱까지 흘러내려 맨얼굴이 들켰다
        a.limb([(x + 2.6, y + 2.6), (x - 2, y + 3.8), (x - 6, y + 5)], [1.4, 1.6, 1.2], HOOD, sep=INK, full=True)
        a.px([(x + 2, y + 1), (x + 3, y + 1)], ROSE[2])
    else:
        # 이마와 주둥이 끝은 가지 빛깔로 남긴다
        a.limb([(x + 2.4, y - 0.2), (x - 2, y + 0.6), (x - 5, y + 2)], [2.8, 2.9, 2.1], HOOD, bias=0.1)
    a.pose()
    face(a, x - 2, y - (1.4 if slip else 0.4), rows, EYE)


def stickbug(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        # 외발로 서서 가지처럼 뻗었다
        cane(a, [(26, 22 + b), (34, 23.6 + b), (41, 19 + b)], 0.9, STEM_FAR, (0.5,))
        cane(a, [(26, 16 + b), (33, 15 + b), (37, 10 + b)], 1, STEM_FAR, (0.5,))
        sprig(a, (37, 12 + b), (39, 5 + b), [(150 - b * 8, 6), (60, 5), (16 - b * 8, 7)])
        cane(a, [(27, 31), (35.6, 31 + b * 0.6), (28, 37)], 1.15, STEM, (0.5,))
        cane(a, [(27, 30), (26.4, 37), (26, 43.6)], 1.25, STEM, (0.5,))
        a.limb([(26, 43.8), (22.6, 43.8)], [1.1, 0.8], STEM, sep=INK, full=True)
        cane(a, [(28, 33), (27, 24 + b * 0.5), (24, 14 + b)], 2.3, STEM, (0.2, 0.48, 0.76), 2)
        cane(a, [(26, 22 + b), (18, 24.6 + b), (13, 22 + b)], 0.9, STEM, (0.5,))
        cane(a, [(24, 16 + b), (14, 17.6 + b), (9, 12 + b)], 1.05, STEM, (0.5,))
        sprig(a, (9, 14 + b), (7, 7 + b), [(172 - b * 6, 5), (112, 6), (30 + b * 8, 6)])
        masked(a, 23, 11 + b, 0, NIN_BLINK if f else NIN_FACE)
    elif f == 2:
        # 댓가지 하나를 세워 들고 그 뒤에 숨은 셈 친다
        cane(a, [(35, 35), (43, 34), (40, 43.4)], 1.25, STEM_FAR, (0.5,))
        cane(a, [(33, 27), (40, 25), (43, 19)], 0.95, STEM_FAR, (0.5,))
        cane(a, [(36, 36), (34, 29), (27, 23)], 2.4, STEM, (0.24, 0.5, 0.78), 2.1)
        cane(a, [(34, 36), (24, 35), (26, 43.6)], 1.25, STEM, (0.5,))
        a.limb([(26, 43.8), (22.6, 43.8)], [1.1, 0.8], STEM, sep=INK, full=True)
        masked(a, 25, 20, 0, NIN_GLARE)
        sprig(a, (12, 42), (12, 17), [(158, 7), (92, 9), (28, 6)], 1.1, 1.9)
        leaf(a, (12, 33), 206, 7, 1.6)
        cane(a, [(31, 30), (22, 33.6), (13, 36)], 0.95, STEM, (0.5,))
        cane(a, [(29, 25), (21, 28.6), (13, 27)], 1.05, STEM, (0.5,))
    elif f == 3:
        # 한 줄로 쭉 뻗어 찌른다
        cane(a, [(31, 27), (38, 34), (43.6, 43.4)], 1.3, STEM_FAR, (0.5,))
        cane(a, [(27, 24), (35, 17), (39, 10)], 1, STEM_FAR, (0.5,))
        sprig(a, (38, 13), (42, 7), [(126, 5), (60, 4), (350, 4)])
        cane(a, [(29, 25), (35, 24), (40, 26)], 0.9, STEM_FAR, ())
        cane(a, [(35, 29), (28, 25), (21, 21)], 2.3, STEM, (0.24, 0.5, 0.78), 2)
        cane(a, [(33, 28), (23, 33), (21, 43.4)], 1.3, STEM, (0.5,))
        a.limb([(21, 43.8), (17, 43.8)], [1.1, 0.8], STEM, sep=INK, full=True)
        cane(a, [(28, 26), (22, 30), (16, 31)], 0.9, STEM, (0.5,))
        masked(a, 21, 17, 8, NIN_GLARE)
        cane(a, [(23, 24), (14, 26), (9, 25)], 1.1, STEM, (0.5,))
        a.limb([(17, 24.6), (8, 24.6), (1.6, 24.6)], [1.3, 1.3, 0.5], [LEAF[2], LEAF[4], HEAL[3]], sep=INK, full=True)
        leaf(a, (13, 24), 116, 6, 1.4)
        leaf(a, (12, 26), 236, 6, 1.4)
    else:
        # 허리가 똑 꺾이고 복면이 흘러내린다
        cane(a, [(27, 31), (21, 36), (15, 43.4)], 1.25, STEM, (0.5,))
        cane(a, [(28, 31), (35, 35), (33, 43.4)], 1.25, STEM_FAR, (0.5,))
        cane(a, [(32, 24), (39, 26), (43, 21)], 0.9, STEM_FAR, (0.5,))
        cane(a, [(28, 17), (35, 12), (41, 14)], 1, STEM_FAR, (0.5,))
        cane(a, [(27, 33), (32, 28), (35, 23)], 2.3, STEM, (0.3, 0.7))
        cane(a, [(34, 23), (28, 20), (24, 15)], 2.2, STEM, (0.4, 0.8))
        a.poly([(33, 19), (36, 18.6), (35, 21), (38, 22), (35, 23), (34, 25)], PAPER[3], sep=INK, full=True)
        cane(a, [(26, 20), (17, 21), (10, 26)], 1.05, STEM, (0.5,))
        cane(a, [(29, 29), (21, 28), (17, 31)], 0.9, STEM, (0.5,))
        masked(a, 23, 12, 14, NIN_HURT, True)
    a = finish(a, FOOT)
    if f == 3:
        dash(a, [[(23, 36), (34, 36)], [(28, 40), (36, 40)]])
    elif f == 4:
        fall(a, [(6, 14, 30), (41, 6, 200), (43, 32, 240), (6, 35, 60)])
    return a


# ================================================================ 사마귀
JADE = [HEAL[0], HEAL[1], HEAL[2], HEAL[3]]
JADE_FAR = [P["leaf"][0], HEAL[0], HEAL[1]]
OBI = [HAIR[0], HAIR[1], HAIR[2]]
SAGE_FACE = [
    "kkk......kkk",
    "wwkkk..kkkww",
    "wwwwk..kwwww",
    "wkkwk..kwkkw",
    ".wwk....kww.",
]
SAGE_BLINK = [
    "kkk......kkk",
    "GGkkk..kkkGG",
    "GGGGk..kGGGG",
    "kkkkk..kkkkk",
    ".GGk....kGG.",
]
SAGE_YELL = [
    "kkkk....kkkk",
    "wwwkk..kkwww",
    "wwkkk..kkkww",
    "wwkkk..kkkww",
    ".wwk....kww.",
]
SAGE_HURT = [
    ".wwk....kww.",
    "wkwkk..kkwkw",
    "wwkwk..kwkww",
    "wkwkk..kkwkw",
    ".wwk....kww.",
]


def scythe(a: Big, elbow: Pt, wrist: Pt, tip: Pt, bulge: float = 2, ramp: Ramp = JADE, r: float = 2.3) -> None:
    """톱니가 난 앞다리. 팔뚝 끝에서 낫 날이 꺾여 나온다. bulge는 날이 휘는 쪽과 정도"""
    dx, dy = tip[0] - wrist[0], tip[1] - wrist[1]
    n = math.hypot(dx, dy) or 1
    m = (wrist[0] + dx * 0.45 - dy / n * bulge, wrist[1] + dy * 0.45 + dx / n * bulge)
    a.limb([wrist, m, tip], [r * 0.78, r * 0.72, 0.5], [HEAL[1], HEAL[2], HEAL[3], WHITE], sep=INK, full=True, bias=0.1)
    a.limb([elbow, mix(elbow, wrist, 0.5), wrist], [r * 0.8, r * 1.1, r], ramp, sep=INK, full=True)
    ex, ey = wrist[0] - elbow[0], wrist[1] - elbow[1]
    ln = math.hypot(ex, ey) or 1
    s = 1 if bulge > 0 else -1
    for k in (0.3, 0.58, 0.86):
        x, y = mix(elbow, wrist, k)
        a.px([(x + ey / ln * s * (r - 0.2), y - ex / ln * s * (r - 0.2))], HEAL[3])


def sage_head(a: Big, x: float, y: float, rows: Sequence[str], rot: float = 0, mouth: str = "") -> None:
    """세모난 얼굴. 겹눈이 양 옆으로 툭 불거진다"""
    a.pose(rot, (x, y))
    for q in ([(x - 2, y - 5), (x - 5, y - 9), (x - 9, y - 9)], [(x + 2, y - 5), (x + 4, y - 9), (x + 9, y - 10)]):
        a.limb(q, [0.8, 0.7, 0.6], [HEAL[0], HEAL[1]], sep=INK, full=True)
    a.puff(a.shape([(x - 8, y - 4), (x - 3, y - 6), (x + 3, y - 6), (x + 8, y - 4), (x + 5, y + 3), (x + 1, y + 7.4), (x - 2.4, y + 7.6), (x - 5.6, y + 3)]), JADE, 5, sep=INK, full=True, bias=0.1)
    a.ell(x - 7, y - 1.6, 3.6, 4, JADE, sep=HEAL[0], full=True, bias=0.16)
    a.ell(x + 7, y - 1.6, 3.6, 4, JADE, sep=HEAL[0], full=True, bias=0.02)
    if mouth == "yell":
        a.stamp(x - 2, y + 3.4, [(0, 0), (1, 0), (2, 0), (0, 1), (1, 1), (2, 1), (1, 2)], RED[0])
        a.stamp(x - 2, y + 3.4, [(1, 1)], ROSE[1])
    elif mouth == "wave":
        a.stamp(x - 3, y + 4, [(0, 1), (1, 0), (2, 1), (3, 0), (4, 1)], INK)
    else:
        a.stamp(x - 2, y + 4, [(0, 0), (1, 1), (2, 0)], INK)
    a.pose()
    face(a, x, y - 1.6, rows, EYE)


def gi(a: Big, neck: Pt, waist: Pt, w: float, belt: float = 0) -> None:
    """도복 저고리와 검은 띠. w는 어깨 폭의 절반"""
    (nx, ny), (wx, wy) = neck, waist
    m = a.puff(a.shape([(nx - w, ny + 1), (nx - 2, ny - 1.6), (nx + 3, ny - 1.6), (nx + w, ny + 1), (wx + w * 0.86, wy), (wx + w, wy + 5), (wx, wy + 6), (wx - w, wy + 5), (wx - w * 0.86, wy)]), CLOTH, 5, sep=INK, full=True, bias=0.05)
    # 여민 깃
    a.line([(nx + 3, ny), (wx - w * 0.6, wy - 1)], IV[0], m)
    a.line([(nx - 3, ny), (mix(neck, waist, 0.45)[0] - 0.6, mix(neck, waist, 0.45)[1])], IV[0], m)
    a.limb([(wx - w * 0.8, wy + belt), (wx, wy + 0.8), (wx + w * 0.8, wy - belt)], [1.4, 1.5, 1.4], OBI, sep=INK, full=True)


def knot(a: Big, p: Pt, *ends: Pt) -> None:
    """검은 띠의 매듭과 앞으로 늘어진 두 끝. 다리 사이로 내려오지 않게 바지 위에 얹는다"""
    for q in ends:
        a.limb([p, q], [0.9, 1.3], OBI, sep=INK, full=True)
    a.ell(*p, 1.8, 1.6, OBI, sep=INK, full=True, bias=0.3)


def slops(a: Big, hip: Pt, knee: Pt, ankle: Pt, toe: float = -3.4, far: bool = False) -> None:
    """도복 바지와 초록 맨발"""
    c = [IV[0], IV[1], IV[2]] if far else CLOTH
    x, y = ankle
    a.limb([(x, y), (x + toe * 0.4, y + 1.4), (x + toe, y + 1.8)], [1.3, 1.3, 0.8], JADE_FAR if far else JADE, sep=INK, full=True)
    a.limb([hip, knee, (x, y - 1.6)], [3.2, 3.1, 2.7], c, sep=INK, full=True)


def tailbody(a: Big, pts: Sequence[Pt], r: Sequence[float]) -> None:
    """등 뒤로 뻗은 배와 접은 날개"""
    m = a.limb(pts, r, JADE_FAR, sep=INK, full=True)
    s = spline([a.at(*p) for p in pts], 20)
    for k in (0.42, 0.6, 0.78):
        x, y = s[int(k * (len(s) - 1))]
        paint(a, m & (np.hypot(a.xx - x, a.yy - y + 2) < r[1] + 1) & (np.abs(a.xx - x) < 0.6), JADE_FAR[0])
    a.limb([mix(pts[0], pts[1], 0.1), (pts[1][0], pts[1][1] - 1.4), (mix(pts[1], pts[2], 0.7)[0], mix(pts[1], pts[2], 0.7)[1] - 2)], [1.8, 2.4, 0.6], [LEAF[3], LEAF[4], HEAL[3]], sep=INK, full=True)


def mantis(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        tailbody(a, [(27, 30 + b * 0.5), (35, 33), (42, 28 - b)], [3, 3.6, 1.2])
        slops(a, (29, 35), (31, 38), (32, 42), far=True)
        slops(a, (23.4, 35), (21, 38), (20.6, 42))
        gi(a, (25.6, 21.6 + b), (26, 31 + b * 0.5), 6)
        knot(a, (30, 32 + b * 0.5), (33, 38), (29.4, 37.4))
        # 합장. 두 낫을 모아 세웠다
        a.limb([(30, 24 + b), (24, 30 + b), (17, 29 + b)], [2.4, 2.4, 1.9], CLOTH, sep=INK, full=True)
        scythe(a, (14.6, 30 + b), (15.6, 17.6 + b), (20, 25 + b), 1.6, JADE_FAR, 1.9)
        a.limb([(21, 24 + b), (17, 32 + b), (13, 32 + b)], [2.2, 2.4, 1.9], CLOTH, sep=INK, full=True)
        scythe(a, (12, 32 + b), (9.6, 18 + b), (3, 28 + b), -3, JADE, 2.1)
        sage_head(a, 27, 13 + b, SAGE_BLINK if f else SAGE_FACE)
    elif f == 2:
        # 무릎을 굽히고 두 낫을 머리 위로 엇건다
        tailbody(a, [(27, 34), (36, 37), (43, 32)], [3, 3.6, 1.2])
        slops(a, (31, 37), (37, 38), (36, 42), far=True)
        slops(a, (22, 37), (16, 38), (16, 42))
        gi(a, (26, 26.6), (26.6, 34.4), 6.4)
        knot(a, (26, 35.4), (21.6, 39.6), (30.4, 39.6))
        a.limb([(31, 28), (39, 26), (39, 20)], [2.3, 2.3, 1.9], [IV[0], IV[1], IV[2]], sep=INK, full=True)
        a.limb([(21, 28), (12, 27), (11, 20)], [2.3, 2.3, 1.9], CLOTH, sep=INK, full=True)
        sage_head(a, 25, 19.6, SAGE_YELL)
        scythe(a, (39, 20), (31, 9.4), (13, 4.4), 3, JADE_FAR, 2.1)
        scythe(a, (11, 20), (18, 9.4), (36, 3.6), -3, JADE, 2.2)
    elif f == 3:
        # 앞발을 깊이 내딛고 크게 벤다
        tailbody(a, [(31, 30), (38, 31), (44, 25)], [3, 3.4, 1.1])
        slops(a, (31, 34), (37, 38), (42, 42), far=True)
        slops(a, (26, 34), (18, 36), (17, 42))
        a.limb([(31, 32), (37, 35), (41, 34)], [1.1, 1.2, 1.4], OBI, sep=INK, full=True)
        gi(a, (25, 21.6), (28.6, 30.6), 6.2, -0.6)
        a.limb([(29, 23), (36, 19), (38, 14)], [2.3, 2.2, 1.8], [IV[0], IV[1], IV[2]], sep=INK, full=True)
        scythe(a, (38, 14), (41, 5.6), (28, 3), -2.6, JADE_FAR, 2)
        sage_head(a, 21.6, 14, SAGE_YELL, -8, "yell")
        a.limb([(22, 25), (16, 28), (13, 30)], [2.3, 2.3, 1.9], CLOTH, sep=INK, full=True)
        scythe(a, (12, 30), (5, 35), (17, 42), 3, JADE, 2.4)
    else:
        # 제 낫끼리 걸려 버둥거리고 띠가 풀린다
        tailbody(a, [(31, 32), (38, 36), (44, 32)], [3, 3.4, 1.1])
        slops(a, (31, 35), (34, 38), (31, 42), far=True)
        slops(a, (26, 35), (20, 38), (14, 40), -3)
        gi(a, (30, 23), (29, 32), 6, 0.6)
        a.limb([(24, 33), (18, 34), (16, 30), (11, 33)], [1.2, 1.2, 1.2, 1.2], OBI, sep=INK, full=True)
        sage_head(a, 32, 14, SAGE_HURT, 14, "wave")
        a.limb([(36, 25), (30, 30), (24, 28)], [2.3, 2.3, 1.9], CLOTH, sep=INK, full=True)
        a.limb([(25, 25), (18, 27), (14, 24)], [2.2, 2.2, 1.8], CLOTH, sep=INK, full=True)
        scythe(a, (23, 27), (16, 18), (8, 24), -3, JADE_FAR, 2)
        scythe(a, (13, 24), (8, 14), (19, 14), 3.4, JADE, 2.1)
    a = finish(a, FOOT)
    if f == 2:
        dash(a, [[(4, 12), (7, 14)], [(44, 12), (41, 14)]], BRASS[3])
    elif f == 3:
        for r, c in ((20, WHITE), (18, HEAL[3])):
            q = [(22 - math.cos(math.radians(t)) * r, 24 - math.sin(math.radians(t)) * r * 1.02) for t in range(-26, 62, 6)]
            dash(a, [q], c)
    elif f == 4:
        drops(a, [(18, 5)])
        dash(a, [[(4, 9), (2, 7)], [(3, 14), (1, 14)]], BRASS[3])
    return a


# ================================================================ 판다
FUR = [IV[1], IV[2], IV[3], WHITE]
INKY = [HAIR[0], HAIR[0], HAIR[1], HAIR[2]]
CUP = [TEAL[1], TEAL[2], TEAL[3], WHITE]
# 검은 눈가 하나마다 찍는 눈
CALM = ["www", "wkk"]
CALM_CHEW = [".w.", "w.w"]
CRAZED = ["wkkw", "wwww", "wwww", ".ww."]  # 눈동자가 위로 넘어갔다
SPILL = ["www", "wkw", "www"]


def teacup(a: Big, x: float, y: float, rot: float = 0, tea: bool = True) -> None:
    """(x, y)는 굽 바닥 가운데"""
    a.pose(rot, (x, y))
    a.puff(a.shape([(x - 4, y - 5), (x + 4, y - 5), (x + 2.6, y - 1.4), (x + 1.6, y), (x - 1.6, y), (x - 2.6, y - 1.4)], False), CUP, 3, sep=INK, full=True)
    if tea:
        a.line([(x - 3, y - 5), (x + 3, y - 5)], BRASS[2])
    a.pose()


def steam(a: Big, x: int, y: int) -> None:
    dash(a, [[(x, y), (x + 1, y - 1), (x + 1, y - 2), (x, y - 3), (x, y - 4)]], IV[3])


def ear(a: Big, x: float, y: float) -> None:
    a.ell(x, y, 3.2, 3.2, INKY, sep=INK, full=True, bias=0.12)


def panda_head(a: Big, x: float, y: float, rows: Sequence[str], rot: float = 0, mouth: str = "") -> None:
    a.pose(rot, (x, y))
    ear(a, x - 7.6, y - 7)
    ear(a, x + 7.6, y - 7)
    a.ell(x, y, 10.4, 8.8, FUR, sep=INK, full=True, bias=0.12)
    # 아래로 처진 눈가 무늬
    for s in (-1, 1):
        a.ell(x - 1.6 + s * 4.8, y + 0.2, 3, 3.6, [HAIR[0], HAIR[1]], rot=-s * 28, bias=0.3)
        face(a, x - 1.6 + s * 4.6, y - 0.2, rows, EYE)
    a.stamp(x - 3, y + 2.6, [(0, 0), (1, 0), (2, 0), (1, 1)], INK)
    if mouth == "wow":
        a.stamp(x - 3.6, y + 4.6, [(0, 1), (1, 0), (2, 0), (3, 1), (0, 2), (3, 2), (1, 3), (2, 3)], INK)
        a.stamp(x - 3.6, y + 4.6, [(1, 1), (2, 1), (1, 2), (2, 2)], RED[2])
    elif mouth == "roar":
        a.grid(x - 6, y + 3.6, ["kkkkkkkk", "kwrwwrwk", ".krrrrk.", "..kkkk.."], EYE)
    else:
        a.stamp(x - 4, y + 5, [(0, 0), (1, 1), (2, 0), (3, 1), (4, 0)], INK)
    a.pose()


def sole(a: Big, x: float, y: float, rx: float = 3.8, ry: float = 4.2, rot: float = 0) -> None:
    """앞으로 내민 검은 발바닥"""
    a.ell(x, y, rx, ry, INKY, rot=rot, sep=INK, full=True, bias=0.05)
    a.ell(x - 0.4, y + 0.8, rx * 0.46, ry * 0.4, [ROSE[0], ROSE[1]], rot=rot)
    for i in (-1.6, 0, 1.6):
        a.px([(x + i - 0.4, y - ry * 0.52)], ROSE[1])


def panda(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        a.ell(27, 34 + b * 0.4, 15.4, 10.8, FUR, sep=INK, full=True, bias=0.06)
        # 어깨를 두르는 검은 털
        a.limb([(33, 29 + b), (39, 30 + b), (41, 36)], [3.2, 3.6, 3], INKY, sep=INK, full=True)
        panda_head(a, 30, 20 + b, CALM_CHEW if b else CALM)
        # 오른손에 쥔 댓가지를 입가로 가져간다
        sprig(a, (39, 34 + b), (31, 27 + b), [(196, 5), (140, 4)], 1.1, 1.5)
        a.limb([(41, 29 + b), (42, 34 + b), (37, 33 + b)], [2.8, 3, 2.7], INKY, sep=INK, full=True, bias=0.06)
        a.limb([(21, 27.4 + b), (20, 33 + b), (15, 31.4 + b)], [3.4, 3.4, 2.7], INKY, sep=INK, full=True, bias=0.06)
        teacup(a, 14, 27 + b * 0.5)
        sole(a, 12.6, 40.4)
        sole(a, 30.6, 40.4)
    elif f == 2:
        # 등으로 누워 발을 잡고 흔들거린다. 찻잔은 발끝에 있다
        a.ell(28, 34, 14.7, 10.6, FUR, sep=INK, full=True, bias=0.06)
        a.limb([(20, 31), (16, 25), (17, 20)], [4.4, 4.2, 3.6], INKY, sep=INK, full=True)
        a.limb([(27, 29), (25, 23), (27, 18)], [4.4, 4.2, 3.6], INKY, sep=INK, full=True)
        panda_head(a, 36, 33, CALM, 38)
        a.limb([(33, 40), (24, 36), (18, 27)], [3.4, 3.2, 2.8], INKY, sep=INK, full=True, bias=0.06)
        sole(a, 14.4, 18, 3.6, 4, -20)
        sole(a, 25.6, 15.4, 3.6, 4, 10)
        teacup(a, 27, 11.4, 8)
    elif f == 3:
        # 눈이 뒤집힌 채 공이 되어 굴러 온다
        a.ell(24, 26, 18.7, 17.7, FUR, sep=INK, full=True, bias=0.06)
        a.limb([(37, 12), (42, 22), (40, 33)], [3, 4, 3], INKY, sep=INK, full=True)
        a.limb([(14, 41), (24, 43), (34, 40)], [2.4, 3.6, 2.6], INKY, sep=INK, full=True)
        panda_head(a, 18, 22.6, CRAZED, -12, "roar")
        sole(a, 31, 34, 4, 4.4, 30)
        sole(a, 33, 21, 3.8, 4.2, 70)
        a.limb([(9.6, 35), (13, 38.6), (20, 37.6)], [2.6, 3.2, 3], INKY, sep=INK, full=True, bias=0.06)
    else:
        # 뜨거운 차를 배에 쏟고 뒤집어썼다
        a.ell(28, 34, 15, 10.8, FUR, sep=INK, full=True, bias=0.06)
        t = a.shape([(17, 30), (20, 25), (26, 25), (33, 27), (33, 32), (30, 38), (27.6, 33), (24, 39.6), (21, 33.6), (18, 36)])
        paint(a, t & a._alpha(), DIRT[3])
        a.line([(22, 30), (27, 30)], DIRT[5])
        a.limb([(38, 30), (42.6, 26), (42, 18)], [3.4, 3.2, 3], INKY, sep=INK, full=True)
        panda_head(a, 30, 19, SPILL, 6, "wow")
        a.limb([(20, 29), (13, 26), (10, 18)], [3.4, 3.2, 3], INKY, sep=INK, full=True)
        sole(a, 9.6, 37, 3.8, 4.2, -30)
        sole(a, 35, 40, 3.8, 4.2, 10)
        teacup(a, 32, 5, 172, False)
    a = finish(a, FOOT)
    if f in (0, 1):
        steam(a, 12, 18 - f)
        steam(a, 15, 17 + f)
    elif f == 2:
        dash(a, [[(7, 34), (6, 38), (8, 42)], [(3, 35), (2, 39), (4, 43)]])
    elif f == 3:
        dash(a, [[(39, 5), (45, 5)], [(43, 10), (46, 10)], [(41, 43), (46, 43)]])
    elif f == 4:
        drops(a, [(15, 6), (3, 24), (41, 6)], (BRASS[3], BRASS[2]))
        steam(a, 20, 26)
    return a


# ================================================================ 왕대
CULM = [LEAF[1], LEAF[2], LEAF[3], LEAF[4], HEAL[3]]
CULM_FAR = [LEAF[0], LEAF[1], LEAF[2], LEAF[3]]
PLATE = [LACQ[0], LACQ[1], LACQ[2], LACQ[3], LACQ[4]]
HOLLOW = [PAPER[1], PAPER[3], IV[3]]
WHISKER = [LEAF[2], PAPER[2], PAPER[3]]  # 마른 댓잎 수염
GIANT_FACE = ["kkk........kkk", "kkkkk....kkkkk", "..kkkk..kkkk..", ".wwkkk..kkkww.", ".wwkkk..kkkww.", "..www....www.."]
GIANT_BLINK = ["kkk........kkk", "kkkkk....kkkkk", "..kkkk..kkkk..", "..............", ".kkkkk..kkkkk.", ".............."]
GIANT_MAD = ["kkkk......kkkk", "wkkkkk..kkkkkw", "wwwkkkkkkkkwww", "wwkkww..wwkkww", "wwkkww..wwkkww", ".wwww....wwww."]
GIANT_HURT = ["..kk......kk..", "kkk........kkk", ".wwww....wwww.", ".wkww....wwkw.", ".wwww....wwww.", "..ww......ww.."]


def trunk(a: Big, pts: Sequence[Pt], r: float, plates: Sequence[float]) -> None:
    """굵은 대나무 몸통. pts는 밑에서 위로. plates는 갑옷 띠를 두른 마디(0~1)"""
    s = spline(pts, 30)
    g = np.gradient(s, axis=0)
    u = g / np.hypot(g[:, 0], g[:, 1])[:, None]
    # 양 끝을 반듯하게 자른다
    ends = ((a.xx - s[0, 0]) * u[0, 0] + (a.yy - s[0, 1]) * u[0, 1] >= 0) & ((a.xx - s[-1, 0]) * u[-1, 0] + (a.yy - s[-1, 1]) * u[-1, 1] <= 0.5)
    a.limb(pts, [r] * len(pts), CULM, sep=INK, full=True, clip=ends, bias=0.04)

    def spot(k: float, side: float) -> Pt:
        """높이 0~1에서 옆으로 side만큼 벗어난 자리"""
        i = min(len(s) - 1, max(0, int(k * (len(s) - 1))))
        return (float(s[i, 0] - u[i, 1] * side), float(s[i, 1] + u[i, 0] * side))

    # 속이 빈 잘린 끝
    deg = math.degrees(math.atan2(u[-1, 1], u[-1, 0])) + 90
    x, y = spot(1, 0)
    a.ell(x, y, r, 3, HOLLOW, rot=deg, sep=INK, full=True, bias=0.3)
    a.ell(x + u[-1, 0] * -0.3, y + u[-1, 1] * -0.3, r * 0.62, 1.7, [LEAF[0], LEAF[1]], rot=deg, sep=PAPER[0], full=True)
    for k in plates:
        q = [spot(k - 0.03, -r - 0.4), spot(k - 0.06, 0), spot(k - 0.03, r + 0.4)]
        a.limb(q, [2.2, 2.4, 2.2], PLATE, sep=INK, full=True, bias=0.05)
        for i in (-0.66, 0, 0.66):
            c = a.ip(*spot(k - 0.045, r * i))
            a.cv.px(*c, BRASS[3])
            a.cv.px(c[0] + 1, c[1], BRASS[1])


def giant_face(a: Big, x: float, y: float, rows: Sequence[str], rot: float = 0, mouth: str = "") -> None:
    """굵은 눈썹과 댓잎 수염"""
    a.pose(rot, (x, y))
    if mouth == "roar":
        a.ell(x, y + 7, 3.6, 2.6, [RED[0], RED[1]], sep=INK, full=True)
        a.line([(x - 2, y + 5.6), (x + 2, y + 5.6)], WHITE)
    elif mouth == "wow":
        a.ell(x, y + 9, 3.7, 3.2, [RED[0], RED[1]], sep=INK, full=True)
        a.ell(x + 0.4, y + 11, 2, 1, [ROSE[1]])
    for s in (-1, 1):
        leaf(a, (x + s * 0.2, y + 3.8), 90 - s * 108, 7.6, 1.4, WHISKER, -s * 24)
    a.pose()
    face(a, x, y, rows, EYE, shear=math.sin(math.radians(rot)) * -0.2)


def stump(a: Big, hip: Pt, foot: Pt, far: bool = False) -> None:
    """마디 하나짜리 짧고 굵은 다리"""
    c = CULM_FAR if far else CULM[:4]
    a.limb([hip, foot], [4.2, 4.2], c, sep=INK, full=True)
    x, y = foot
    a.limb([(x + 2, y + 1.6), (x - 3.4, y + 1.8)], [2.6, 2.4], PLATE[1:], sep=INK, full=True)


def beam(a: Big, pts: Sequence[Pt], r: float, far: bool = False, fist: float = 3.6) -> None:
    """대나무 마디로 이은 팔"""
    c = CULM_FAR if far else CULM
    for p, q in zip(pts, pts[1:]):
        cane(a, [p, q], r, c, (0.5,))
    a.ell(*pts[-1], fist, fist, c, sep=INK, full=True, bias=0.06)


def tuft(a: Big, x: float, y: float, rot: float = 0) -> None:
    """잘린 끝에서 돋은 잔가지"""
    a.pose(rot, (x, y))
    a.limb([(x, y), (x + 1, y - 4)], [0.8, 0.7], [LEAF[2], LEAF[4]], sep=INK, full=True)
    leaf(a, (x + 1, y - 3), 158, 7, 1.5)
    leaf(a, (x + 1, y - 3.6), 30, 7.4, 1.5)
    a.pose()


def guard(a: Big, x: float, y: float, rot: float, far: bool = False) -> None:
    """반으로 쪼갠 대나무 어깨받이"""
    a.ell(x, y, 5.4, 4.2, PLATE[:4] if far else PLATE, rot=rot, sep=INK, full=True, bias=0.05)
    a.px([(x, y)], BRASS[3])


def stalk(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        stump(a, (32, 38), (32.6, 41), True)
        stump(a, (18, 38), (17.4, 41))
        trunk(a, [(25, 39),(25, 24 + b * 0.5), (25, 8.4 + b)], 10, (0.08, 0.56))
        tuft(a, 27, 8 + b)
        giant_face(a, 23.6, 15.4 + b, GIANT_BLINK if f else GIANT_FACE)
        guard(a, 39, 23 + b, 24, True)
        guard(a, 11, 23 + b, -24)
        # 팔짱
        beam(a, [(39, 26 + b), (38, 32 + b), (20, 31 + b)], 3, True, 3)
        beam(a, [(11, 26 + b), (12, 32.6 + b), (31, 29.6 + b)], 3.1, False, 3.4)
    elif f == 2:
        # 뒤로 활처럼 휘어 버틴다
        stump(a, (30, 38), (33, 41), True)
        stump(a, (17, 38), (15, 41))
        trunk(a, [(22, 39),(23.6, 27), (35, 13)], 9.6, (0.1, 0.52))
        tuft(a, 36, 11, 34)
        giant_face(a, 28, 17.6, GIANT_MAD, 24)
        guard(a, 38, 31, 60, True)
        beam(a, [(39, 32), (42, 36.4)], 2.8, True, 3.2)
        guard(a, 14, 25, -4)
        beam(a, [(13, 28), (7, 31), (11, 36)], 2.9, False, 3.4)
    elif f == 3:
        # 튕겨 나가 머리로 후려친다
        stump(a, (36, 37), (39, 41), True)
        stump(a, (28, 38), (26, 41))
        beam(a, [(35, 21), (42, 17), (44, 10)], 2.8, True, 3)
        trunk(a, [(33, 39),(31, 24), (14, 17.4)], 9.6, (0.08, 0.5))
        tuft(a, 11, 13, -70)
        giant_face(a, 17.6, 19.6, GIANT_MAD, -22, "roar")
        guard(a, 32, 27, 10)
        beam(a, [(31, 30), (24, 34), (15, 35)], 2.9, False, 3.5)
    else:
        # 쩍 갈라져 뒤뚱거린다
        stump(a, (33, 38), (35, 41), True)
        stump(a, (21, 38), (17, 40))
        beam(a, [(38, 24), (43, 20), (42.4, 12)], 2.8, True, 3)
        trunk(a, [(27, 39),(28, 24), (25, 9)], 9.8, (0.08, 0.54))
        tuft(a, 27, 9, -20)
        crack = [(32, 8), (30.4, 11), (33, 14), (31, 18), (33.6, 22)]
        a.line(crack, INK)
        a.line([(x + 1, y) for x, y in crack], PAPER[3])
        giant_face(a, 23.4, 15.6, GIANT_HURT, 0, "wow")
        guard(a, 37.4, 25, 30, True)
        guard(a, 14, 24, -30)
        beam(a, [(13, 26), (6, 24), (6, 16)], 2.9, False, 3.4)
    a = finish(a, FOOT)
    if f == 2:
        dash(a, [[(14, 6), (18, 4), (23, 3)], [(10, 11), (14, 8), (19, 7)]])
    elif f == 3:
        dash(a, [[(20, 3), (26, 5), (31, 8)], [(25, 1), (31, 3), (36, 7)]])
        dash(a, [[(2, 7), (4, 9)], [(1, 27), (3, 26)]], BRASS[3])
    elif f == 4:
        fall(a, [(36, 4, 200), (12, 5, 320), (44, 30, 230)])
    return a


# ================================================================ 왕 당랑 검객
FW, FH, KFOOT, OX = 144, 128, 125, 76
ROBE = [NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4]]
ROBE_FAR = [NIGHT[0], NIGHT[1], NIGHT[2], NIGHT[3]]
SKIN = [LEAF[0], HEAL[0], HEAL[1], HEAL[2], HEAL[3]]
SKIN_FAR = [LEAF[0], HEAL[0], HEAL[1], HEAL[2]]
STRAW = [DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4], DIRT[5]]
WRAP = [IV[0], IV[1], IV[2], IV[3]]
EDGE = [STEEL[2], STEEL[3], STEEL[4], WHITE]


def sickle(a: Big, p: Pt, deg: float, ln: float, turn: float, w: float = 5.4, far: bool = False) -> None:
    """팔뚝에서 이어지는 낫칼. deg로 나와 turn만큼 휜다. 휘는 안쪽이 날이고 바깥쪽이 칼등이다"""
    n, s = 22, 1 if turn > 0 else -1
    c, back, edge = p, [], []
    for i in range(n + 1):
        t = i / n
        d = deg + turn * t
        k = w * (0.72 + 0.5 * t) * (1 - t**2.4) + 0.2
        back.append(polar(c, d - 90 * s, k * 0.9))
        edge.append(polar(c, d + 90 * s, k))
        c = polar(c, d, ln / n)
    mid = [mix(x, y, 0.56) for x, y in zip(back, edge)]
    whole = a.shape([*back, *edge[::-1]], False)
    a.puff(whole, SKIN_FAR if far else SKIN[1:], w * 0.9, sep=INK, full=True, bias=0.06)
    a.puff(a.shape([*mid, *edge[::-1]], False) & whole, EDGE[:3] if far else EDGE, w * 0.7, bias=0.1)
    a.line(mid[1:-3], HEAL[0], whole)


def foreleg(a: Big, sh: Pt, elbow: Pt, wrist: Pt, deg: float, ln: float, turn: float, far: bool = False, w: float = 5.4) -> None:
    """낫칼을 단 팔. 소매는 팔꿈치까지 오고 팔뚝에 톱니가 났다"""
    skin, robe = (SKIN_FAR, ROBE_FAR) if far else (SKIN, ROBE)
    sickle(a, wrist, deg, ln, turn, w, far)
    ex, ey = wrist[0] - elbow[0], wrist[1] - elbow[1]
    n = math.hypot(ex, ey) or 1
    s = 1 if turn > 0 else -1
    for k in (0.4, 0.62, 0.84):
        x, y = mix(elbow, wrist, k)
        a.limb([(x, y), (x + ey / n * s * 7.4 + ex / n * 2, y - ex / n * s * 7.4 + ey / n * 2)], [1.8, 0.5], [HEAL[2], HEAL[3]], sep=INK, full=True)
    a.limb([elbow, mix(elbow, wrist, 0.5), wrist], [4.2, 5.2, 4.6], skin, sep=INK, full=True)
    # 손목에 감은 헝겊
    q = mix(elbow, wrist, 0.94)
    a.limb([(q[0] - ey / n * 4, q[1] + ex / n * 4), (q[0] + ey / n * 4, q[1] - ex / n * 4)], [2, 2], WRAP if not far else WRAP[:3], sep=INK, full=True)
    m = a.limb([sh, mix(sh, elbow, 0.6), elbow], [7, 6.8, 6], robe, sep=INK, full=True)
    a.fold([mix(sh, elbow, 0.42), (mix(sh, elbow, 0.9)[0] + 1, mix(sh, elbow, 0.9)[1] + 3)], m, robe, 1.5)


def small_hand(a: Big, pts: Sequence[Pt], far: bool = False) -> None:
    """낫이 아닌 가는 팔. 마지막 점이 손이다"""
    skin, robe = (SKIN_FAR, ROBE_FAR) if far else (SKIN, ROBE)
    a.limb(pts[1:], [2.8, 2.6], skin, sep=INK, full=True)
    x, y = pts[-1]
    a.ell(x, y, 3.4, 3, skin, sep=INK, full=True, bias=0.1)
    e = mix(pts[1], pts[2], 0.36)
    a.limb([pts[0], pts[1], e], [5, 5.2, 5], robe, sep=INK, full=True)


def tea(a: Big, x: float, y: float, rot: float = 0, full: bool = True) -> None:
    """왕의 찻잔. (x, y)는 굽 바닥 가운데"""
    a.pose(rot, (x, y))
    m = a.puff(a.shape([(x - 7, y - 9), (x + 7, y - 9), (x + 5.4, y - 3.6), (x + 2.6, y), (x - 2.6, y), (x - 5.4, y - 3.6)], False), CUP, 4, sep=INK, full=True, bias=0.05)
    a.line([(x - 5, y - 5), (x + 5, y - 5)], TEAL[0], m)
    if full:
        a.ell(x, y - 9, 6.6, 1.8, [BRASS[1], BRASS[2]], sep=INK, full=True, bias=0.4)
    a.pose()


def shank(a: Big, hip: Pt, knee: Pt, ankle: Pt, toe: float = -9, far: bool = False, lift: float = 0) -> None:
    """바지, 행전, 짚신"""
    robe, wrap = (ROBE_FAR, WRAP[:3]) if far else (ROBE, WRAP)
    x, y = ankle
    a.limb([(x + 2, y + 3), (x + toe * 0.5, y + 3.6 - lift * 0.5), (x + toe, y + 4 - lift)], [3, 2.8, 1.8], SKIN_FAR if far else SKIN, sep=INK, full=True)
    a.limb([(x + 3, y + 6), (x + toe * 0.96, y + 6 - lift)], [1.5, 1.5], [PAPER[0], PAPER[1], PAPER[2]], sep=INK, full=True)
    m = a.limb([knee, ankle], [5, 3.8], wrap, sep=INK, full=True)
    for k in (0.32, 0.56, 0.8):
        q = mix(knee, ankle, k)
        a.line([(q[0] - 6, q[1] + 1.4), (q[0] + 6, q[1] - 1.4)], wrap[0], m)
    b = a.limb([hip, mix(hip, knee, 0.55), knee], [8, 8.4, 6.6], robe, sep=INK, full=True)
    a.fold([mix(hip, knee, 0.2), mix(hip, knee, 0.9)], b, robe, 1)


def skirt(a: Big, hip: Pt, hem: Sequence[Pt], folds: Sequence[Pt], ramp: Ramp = ROBE) -> None:
    """허리에서 퍼지는 해진 도포 자락. hem은 왼쪽에서 오른쪽으로 이어지는 밑단"""
    x, y = hip
    zig = []
    for i, (p, q) in enumerate(zip(hem, hem[1:])):
        n = max(1, round(math.hypot(q[0] - p[0], q[1] - p[1]) / 7))
        for j in range(n):
            zig += [mix(p, q, j / n), (mix(p, q, (j + 0.5) / n)[0], mix(p, q, (j + 0.5) / n)[1] - (4.4 if (i + j) % 2 else 2.6))]
    m = a.puff(a.shape([(x - 10, y - 3), *zig, hem[-1], (x + 11, y - 3)], False), ramp, 7, sep=INK, full=True)
    for q in folds:
        a.fold([(x + (q[0] - x) * 0.12, y + 2), mix((x, y), q, 0.6), q], m, ramp, 1.3)


def belly(a: Big, pts: Sequence[Pt], r: Sequence[float]) -> None:
    """마디 진 배와 등 위에 접은 날개"""
    m = a.limb(pts, r, [LEAF[1], LEAF[2], LEAF[3], LEAF[4]], sep=INK, full=True)
    s = spline([(*p, w) for p, w in zip(pts, r)], 30)
    for k in (0.3, 0.45, 0.6, 0.74, 0.87):
        i = int(k * (len(s) - 1))
        (x0, y0), (x1, y1) = s[i - 2, :2], s[i + 2, :2]
        t = math.atan2(y1 - y0, x1 - x0)
        x, y, w = s[i]
        a.line([(x + math.sin(t) * w, y - math.cos(t) * w), (x + math.cos(t) * 2, y + math.sin(t) * 2), (x - math.sin(t) * w, y + math.cos(t) * w)], LEAF[1], m)


def broken(a: Big, p: Pt, deg: float, ln: float, kind: int) -> None:
    """이긴 사람의 부러진 칼. kind 0은 날이 위로, 1은 자루가 위로 꽂혔다"""
    n = deg + 90
    if kind == 0:
        q = polar(p, deg, ln)
        pts = [polar(p, n, 2.8), polar(q, n, 2.8), polar(polar(q, deg, -4), n, 0.8), polar(polar(q, deg, 4), n, -0.4), polar(polar(q, deg, -2), n, -2.8), polar(p, n, -2.8)]
        m = a.puff(a.shape(pts, False), EDGE, 3, sep=INK, full=True)
        a.line([p, polar(q, deg, -5)], STEEL[1], m)
    else:
        g, q = polar(p, deg, ln - 13), polar(p, deg, ln)
        a.limb([p, g], [2.4, 2.4], EDGE[:3], sep=INK, full=True)
        m = a.limb([g, q], [2.5, 2.5], RED if kind == 1 else [LACQ[0], LACQ[2], LACQ[3]], sep=INK, full=True)
        for i in range(2, 13, 4):
            c = polar(g, deg, i)
            a.line([polar(c, n, 3), polar(polar(c, deg, 2), n, -3)], PAPER[2], m)
        a.limb([polar(g, n, 4), polar(g, n, -4)], [1.6, 1.6], BRASS, sep=INK, full=True)
        a.ell(*q, 2.7, 2.7, BRASS[1:], sep=INK, full=True)


def trophies(a: Big, x: float, y: float, rot: float = 0, miss: int = -1) -> None:
    """등에 멘 거적 다발에 꽂힌 칼들. miss번째는 빠져 날아갔다"""
    d0 = 38 + rot
    p, q = polar((x, y), d0 + 180, 16), polar((x, y), d0, 13)
    u = polar((0, 0), d0, 1)
    a.ell(*q, 3.6, 9.8, [DIRT[0], DIRT[1]], rot=-d0, sep=INK, full=True)
    for i, (d, ln, kind) in enumerate(((74, 45, 0), (4, 37, 1), (58, 49, 2), (22, 42, 0), (40, 41, 1))):
        if i != miss:
            broken(a, (x, y), d + rot, ln, kind)
    # 입구를 반듯하게 자른 거적 통
    flat = (a.xx - q[0]) * u[0] + (a.yy - q[1]) * u[1] < 0
    m = a.limb([p, polar(q, d0, 6)], [8.4, 10], PAPER, sep=INK, full=True, clip=flat)
    for k in (-0.62, -0.24, 0.18, 0.56):
        a.line([polar(p, d0 - 90, 9 * k), polar(q, d0 - 90, 10 * k)], PAPER[1], m)
    for k in (0.42, 0.84):
        c = mix(p, q, k)
        b = a.limb([polar(c, d0 + 90, 11), polar(c, d0, 1.4), polar(c, d0 - 90, 11)], [1.5] * 3, [RED[0], RED[1], RED[2]], clip=m)
        a._sep(b, DIRT[0], True)


def torso(a: Big, sh: Pt, hip: Pt) -> None:
    """여민 도포와 붉은 허리띠, 목도리"""
    (sx, sy), (hx, hy) = sh, hip
    m = a.puff(a.shape([(sx - 12, sy + 4), (sx - 5, sy - 6), (sx + 7, sy - 6), (sx + 14, sy + 3), (mix(sh, hip, 0.6)[0] + 13, mix(sh, hip, 0.6)[1]), (hx + 11, hy + 2), (hx, hy + 5), (hx - 11, hy + 2), (mix(sh, hip, 0.55)[0] - 12, mix(sh, hip, 0.55)[1])]), ROBE, 8, sep=INK, full=True, bias=0.05)
    a.band([(sx + 5, sy - 5), mix((sx - 2, sy), hip, 0.5), (hx - 9, hy - 5)], 1.6, WRAP[1:], INK, m)
    a.fold([(sx + 8, sy + 6), (hx + 6, hy - 4)], m, ROBE, 1.2)
    a.fold([(sx - 7, sy + 8), (hx - 8, hy - 9)], m, ROBE, 1)
    a.limb([(hx - 11, hy), (hx, hy + 2.4), (hx + 11, hy - 0.6)], [3, 3.2, 3], RED, sep=INK, full=True)


def sash(a: Big, hip: Pt, tails: Sequence[Sequence[Pt]]) -> None:
    """허리띠 매듭과 늘어진 끝"""
    x, y = hip[0] - 5, hip[1] + 2
    for q in tails:
        a.limb([(x, y), *q], [2, *[2.6] * (len(q) - 1), 2.2], RED, sep=INK, full=True)
    a.ell(x, y, 3.4, 3, RED[1:], sep=INK, full=True)


def satgat(a: Big, x: float, y: float, rot: float = 0, w: float = 30, h: float = 17) -> None:
    """낡은 삿갓. (x, y)는 챙 가운데. 오른쪽 챙은 칼에 베여 나갔다"""
    a.pose(rot, (x, y))
    m = a.shape([(x - w, y + 3), (x - w * 0.5, y - h * 0.5), (x - 5, y - h + 1), (x, y - h), (x + 5, y - h + 1), (x + w * 0.5, y - h * 0.5), (x + w, y + 3), (x + w * 0.5, y + 7), (x, y + 8.6), (x - w * 0.5, y + 7)], False)
    m &= ~a.poly_mask([(x + w * 0.58, y + 10), (x + w * 0.66, y - 3), (x + w * 0.8, y + 10)])
    m &= ~a.poly_mask([(x - w * 0.34, y + 11), (x - w * 0.3, y + 5), (x - w * 0.2, y + 11)])
    a.puff(m, STRAW[1:5], 9, sep=INK, full=True, bias=0.06)
    for i in range(-6, 7):
        u = i / 6
        a.line([(x + u * 5, y - h + 3), (x + u * w * 0.97, y + 3 + 5.4 * math.sqrt(1 - u * u * 0.98))], STRAW[1] if i > 1 else STRAW[2], m)
    for k in (0.36, 0.68):
        a.line([(x + math.cos(t) * w * k, y - h + (h + 4) * k + math.sin(t) * 5.4 * k) for t in np.linspace(math.pi, 0, 12)], STRAW[1], m)
    # 챙 끝의 밝은 올
    lip = m & ~np.roll(m, -1, 0)
    paint(a, lip, STRAW[5])
    paint(a, np.roll(lip, -1, 0) & m, STRAW[2])
    a.ell(x, y - h + 0.6, 4, 2.4, STRAW[1:4], sep=INK, full=True)
    a.pose()


def feelers(a: Big, x: float, y: float, rot: float = 0, bent: bool = False) -> None:
    """더듬이 한 쌍. (x, y)는 뿌리 사이"""
    a.pose(rot, (x, y))
    c = [HEAL[0], HEAL[1], HEAL[2]]
    a.limb([(x + 1, y), (x + 8, y - 6), (x + 20, y - 8), (x + 30, y - 2)], [1.4, 1.2, 1, 0.7], c, sep=INK, full=True)
    if bent:
        a.limb([(x - 1, y), (x - 6, y - 9), (x - 11, y - 11)], [1.4, 1.2, 1.1], c, sep=INK, full=True)
        a.limb([(x - 11, y - 11), (x - 14, y - 4), (x - 13, y + 1)], [1.1, 0.9, 0.7], c, sep=INK, full=True)
    else:
        a.limb([(x - 1, y), (x - 7, y - 6), (x - 18, y - 7), (x - 27, y - 1)], [1.4, 1.2, 1, 0.7], c, sep=INK, full=True)
    a.pose()


# 겹눈 하나마다 찍는 글자 지도
KEEN = ["kkkkk....", "kyyykkkk.", "kywyyyykk", "kykkyyyyk", "kykkyyyyk", ".kyyyyyk.", "..kkkkk.."]
FIERCE = ["kkkk.....", "kyykkkk..", "kywyykkkk", "kykkyyykk", "kykkyyyyk", ".kyyyyyk.", "..kkkkk.."]
SHUTEYE = ["k.......k", "kk.....kk", "kkkkkkkkk", ".kkkkkkk.", "k..k.k..k"]
PEEK_L = ["..kkkk..", ".kwwwwk.", "kwwwwwwk", "kwkkwwwk", "kwkkwwwk", ".kwwwwk.", "..kkkk.."]
OUCH_L = ["kk.......", "kkkk.....", "..kkkkk..", "....kkkkk", "..kkkkk..", "kkkk.....", "kk......."]


def lord_head(a: Big, x: float, y: float, eye: str, rot: float = 0, hat: Pt | None = None, hat_rot: float = 0, mouth: str = "") -> None:
    """세모난 사마귀 얼굴. hat은 삿갓 챙의 자리(머리 가운데 기준). 없으면 맨머리다"""
    if hat is None:
        feelers(a, x, y - 11, rot, True)
    a.pose(rot, (x, y))
    m = a.puff(a.shape([(x - 15, y - 8), (x - 6, y - 12), (x + 6, y - 12), (x + 15, y - 8), (x + 11, y + 3), (x + 4, y + 12), (x - 2, y + 16), (x - 7, y + 14), (x - 11, y + 4)]), SKIN[1:], 8, sep=INK, full=True, bias=0.08)
    # 불거진 겹눈
    for s, ramp in ((1, SKIN[1:4]), (-1, SKIN[1:])):
        a.ell(x + s * 12.4, y - 4.4, 6.4, 7.6, ramp, rot=-s * 16, sep=HEAL[0], full=True, bias=0.05)
    # 볼 주름과 턱
    a.line([(x + 5, y + 5), (x + 1, y + 9)], HEAL[0], m)
    if mouth == "yell":
        a.ell(x - 3.6, y + 10, 3.6, 3.4, [RED[0], RED[1]], sep=INK, full=True)
    elif mouth == "wave":
        a.stamp(x - 8, y + 9, [(0, 1), (1, 0), (2, 0), (3, 1), (4, 1), (5, 0), (6, 0), (7, 1), (8, 1)], INK)
    else:
        a.line([(x - 8, y + 9), (x - 4, y + 10), (x + 1, y + 8)], INK)
        # 입에 문 댓잎
        a.limb([(x - 7, y + 10), (x - 12, y + 10.6)], [0.8, 0.8], [LEAF[4]], sep=INK, full=True)
        leaf(a, (x - 11, y + 10.6), 172, 9, 1.8, BLADE, -20)
    # 가는 수염 두 가닥
    for q in ([(x - 5, y + 13), (x - 9, y + 17), (x - 10, y + 23)], [(x + 1, y + 13), (x + 1, y + 18), (x - 1, y + 24)]):
        a.limb(q, [1.4, 1.2, 0.6], [IV[2], IV[3]], sep=INK, full=True)
    l, r = a.at(x - 10, y - 3), a.at(x + 8.6, y - 3)
    a.pose()
    if hat is not None and eye in ("keen", "fierce"):
        # 삿갓 그늘
        hx, hy = a.pose(rot, (x, y)).at(x + hat[0], y + hat[1])
        a.pose()
        shade = m | (np.hypot((a.xx - x) / 20, (a.yy - y + 4) / 10) < 1)
        a.tone(shade & (a.yy < hy + 17), SKIN, -2)
    legend = {**EYE, "y": BRASS[3]}
    if eye == "peek":
        face(a, l[0], l[1], PEEK_L, legend)
        face(a, r[0], r[1], [q[::-1] for q in PEEK_L], legend)
    elif eye == "ouch":
        face(a, l[0], l[1], OUCH_L, legend)
        face(a, r[0], r[1], [q[::-1] for q in OUCH_L], legend)
    elif eye == "shut":
        face(a, l[0], l[1] + 3, SHUTEYE, legend)
        face(a, r[0], r[1] + 3, SHUTEYE, legend)
    else:
        # 한쪽 눈만 번득인다
        face(a, l[0] + 1, l[1] + 3, KEEN if eye == "keen" else FIERCE, legend)
    if hat is not None:
        a.pose(rot, (x, y))
        hx, hy = a.at(x + hat[0], y + hat[1])
        a.pose()
        if hat[1] < -18:
            # 벗겨진 삿갓에는 더듬이가 따라가지 않는다
            for s in (-1, 1):
                a.limb([(x + s * 5, y - 11), (x + s * 14, y - 14), (x + s * 24, y - 9)], [1.4, 1.1, 0.7], [HEAL[0], HEAL[1], HEAL[2]], sep=INK, full=True)
        else:
            feelers(a, *polar((hx, hy), 90 - rot - hat_rot, 16), rot + hat_rot)
        satgat(a, hx, hy, rot + hat_rot)


def scarf(a: Big, x: float, y: float, tail: Sequence[Pt] = ()) -> None:
    """목에 두른 붉은 천"""
    if tail:
        a.limb([(x + 8, y), *tail], [3, *[3.4] * (len(tail) - 1), 2.6], RED, sep=INK, full=True)
    a.limb([(x - 9, y), (x, y + 3.4), (x + 10, y - 1)], [4, 4.6, 4], RED, sep=INK, full=True)


def vapor(a: Big, x: float, y: float) -> None:
    for i in (0, 5):
        dash(a, [[(x + i, y - i * 0.6), (x + i + 2, y - 3 - i * 0.6), (x + i, y - 6 - i * 0.6), (x + i + 2, y - 9 - i * 0.6)]])


def crescent(a: Big, c: Pt, r: float, t0: float, t1: float, w: float, wave: float = 0) -> None:
    """초승달 칼자국. 가운데가 두껍고 양 끝이 가늘다"""
    out, inn = [], []
    for t in np.linspace(0, 1, 40):
        d = t0 + (t1 - t0) * t
        k = w * math.sin(math.pi * t) + 0.4
        j = wave * math.sin(t * 26)
        out.append(polar(c, d, r + j))
        inn.append(polar(c, d, r - k + j))
    m = a.shape([*out, *inn[::-1]], False) & ~a._alpha()
    paint(a, m, HEAL[2])
    a._put(m & np.roll(np.roll(m, -1, 1), -1, 0) & np.roll(m, 1, 1), np.zeros(m.shape, int), [HEAL[3]])
    core = a.shape([*[mix(p, q, 0.2) for p, q in zip(out, inn)], *[mix(p, q, 0.6) for p, q in zip(out, inn)][::-1]], False)
    paint(a, m & core, WHITE)


def shiver(a: Big, b: int) -> None:
    """떨리는 두 칼끝을 따라 그은 잔상"""
    dash(a, [[(6, 50 + b * 2), (12, 48 + b * 2), (19, 49 + b * 2)], [(8, 46 + b * 2), (14, 45 + b * 2)]])
    dash(a, [[(19 - b, 109), (24 - b, 103), (30 - b, 99)], [(17 - b, 104), (21 - b, 100)]])


def king(name: str) -> Big:
    a = Big(FW, FH)
    if name in ("idle", "breathe"):
        b = 1 if name == "breathe" else 0
        sh, hip = (72, 60 + b), (80, 90)
        trophies(a, 90, 62 + b)
        belly(a, [(84, 88), (102, 98), (120, 92 - b), (129, 78 - b * 2)], [8, 9, 6.4, 2])
        shank(a, (86, 92), (94, 104), (92, 117), far=True)
        foreleg(a, (62, 62 + b), (42, 66 + b), (28, 60 + b), 104, 46, 34, True)
        shank(a, (74, 92), (66, 104), (68, 117))
        skirt(a, hip, [(60, 106), (74, 111), (90, 110), (106, 106)], [(68, 104), (82, 108), (97, 105)])
        torso(a, sh, hip)
        sash(a, hip, [[(70, 100), (68, 110 + b)], [(77, 102), (79, 112 + b)]])
        # 뒷짐
        small_hand(a, [(84, 66 + b), (96, 80 + b), (87, 88)])
        scarf(a, 68, 54 + b, [(90, 57 + b), (97, 64 + b * 2)])
        lord_head(a, 63, 40 + b, "keen", 0, (0, -12 + b * 0.6))
        small_hand(a, [(64, 70 + b), (54, 82 + b), (42, 78 + b)])
        tea(a, 39, 76 + b)
        foreleg(a, (76, 66 + b), (66, 84 + b), (52, 93 + b), 208, 48, 26 + b * 2)
    elif name == "ready":
        sh, hip = (74, 80), (86, 100)
        trophies(a, 92, 80, -6)
        belly(a, [(90, 98), (108, 106), (124, 104), (134, 92)], [8, 8.6, 6, 2])
        shank(a, (92, 102), (110, 106), (116, 117), far=True)
        foreleg(a, (64, 84), (48, 92), (36, 86), 150, 32, 66, True)
        shank(a, (80, 102), (60, 102), (52, 117))
        skirt(a, hip, [(74, 112), (88, 118), (102, 116), (116, 112)], [(82, 112), (96, 113), (106, 110)])
        torso(a, sh, hip)
        sash(a, hip, [[(76, 110), (68, 114)], [(84, 112), (80, 119)]])
        scarf(a, 70, 74, [(92, 72), (104, 78)])
        lord_head(a, 60, 62, "fierce", -6, (-1, -11), -4)
        small_hand(a, [(70, 88), (58, 98), (46, 100)])
        tea(a, 42, 99)
        # 칼을 허리 뒤로 거두었다
        foreleg(a, (80, 84), (72, 98), (90, 98), 4, 46, 40)
    elif name == "strike":
        sh, hip = (72, 68), (94, 90)
        trophies(a, 94, 64, -24)
        belly(a, [(98, 88), (114, 92), (128, 84), (136, 70)], [8, 8.4, 6, 2])
        shank(a, (98, 92), (116, 102), (128, 117), far=True)
        small_hand(a, [(80, 62), (94, 50), (98, 36)], True)
        tea(a, 98, 33)
        shank(a, (88, 94), (66, 100), (60, 117), -11)
        skirt(a, hip, [(82, 104), (96, 112), (112, 110), (124, 102)], [(90, 104), (104, 106), (115, 100)])
        torso(a, sh, hip)
        sash(a, hip, [[(96, 104), (108, 112)], [(88, 104), (92, 114)]])
        scarf(a, 66, 62, [(86, 58), (98, 64), (110, 60)])
        foreleg(a, (62, 70), (44, 70), (32, 62), 128, 32, 60, True)
        lord_head(a, 56, 50, "fierce", -10, (1, -12), 0, "yell")
        foreleg(a, (74, 74), (56, 88), (40, 92), 176, 40, 50, w=6)
    elif name == "parry":
        sh, hip = (80, 60), (82, 90)
        trophies(a, 98, 62, -8)
        belly(a, [(86, 88), (104, 98), (122, 94), (132, 80)], [8, 9, 6.4, 2])
        shank(a, (90, 92), (104, 102), (106, 117), far=True)
        shank(a, (76, 92), (62, 102), (54, 117))
        skirt(a, hip, [(62, 104), (76, 111), (92, 111), (110, 107)], [(70, 103), (84, 108), (99, 106)])
        torso(a, sh, hip)
        sash(a, hip, [[(74, 100), (76, 111)], [(81, 102), (87, 112)]])
        # 뒷짐 진 채로 뒤로 젖혀 흘린다
        foreleg(a, (92, 68), (104, 78), (112, 90), 300, 30, 60, True)
        scarf(a, 78, 54, [(98, 56), (108, 64)])
        lord_head(a, 75, 40, "keen", 8, (0, -12))
        small_hand(a, [(76, 70), (66, 78), (58, 66)])
        tea(a, 57, 64, 24)
        foreleg(a, (82, 66), (62, 82), (44, 84), 108, 62, -44, w=6)
    elif name == "cast":
        sh, hip = (72, 58), (80, 90)
        trophies(a, 90, 60)
        belly(a, [(84, 88), (102, 98), (120, 92), (129, 78)], [8, 9, 6.4, 2])
        shank(a, (86, 92), (92, 104), (90, 117), far=True)
        shank(a, (74, 92), (70, 104), (72, 117))
        foreleg(a, (62, 62), (44, 70), (32, 62), 84, 42, 30, True)
        skirt(a, hip, [(60, 107), (74, 112), (90, 111), (106, 107)], [(68, 104), (82, 108), (97, 105)])
        torso(a, sh, hip)
        sash(a, hip, [[(72, 100), (70, 111)], [(78, 102), (79, 113)]])
        small_hand(a, [(84, 66), (96, 80), (87, 88)])
        scarf(a, 69, 53, [(90, 56), (98, 62)])
        # 삿갓을 조금 들어 감은 눈이 보인다
        lord_head(a, 64, 41, "shut", 0, (2, -14), 5)
        small_hand(a, [(64, 68), (56, 80), (44, 76)])
        tea(a, 41, 74)
        # 칼등에 떨어진 댓잎이 그대로 멎어 있다
        foreleg(a, (76, 66), (68, 86), (54, 94), 186, 44, -22)
        leaf(a, (30, 92), 38, 9, 1.8)
    elif name == "hurt":
        sh, hip = (80, 64), (84, 92)
        trophies(a, 98, 66, -10, 0)
        belly(a, [(88, 90), (106, 100), (122, 100), (134, 90)], [8, 9, 6.4, 2])
        shank(a, (92, 94), (104, 104), (102, 117), far=True)
        foreleg(a, (72, 66), (54, 62), (42, 50), 118, 36, 50, True)
        shank(a, (76, 94), (58, 98), (44, 108), -8, lift=5)
        skirt(a, hip, [(62, 102), (76, 112), (94, 112), (110, 106)], [(70, 102), (86, 108), (100, 105)])
        torso(a, sh, hip)
        sash(a, hip, [[(72, 100), (62, 106)], [(80, 104), (78, 114)]])
        small_hand(a, [(90, 70), (106, 72), (114, 60)])
        scarf(a, 78, 59, [(98, 62), (110, 56)])
        lord_head(a, 74, 45, "peek", 10, (4, -21), 8, "yell")
        small_hand(a, [(74, 74), (60, 80), (48, 74)])
        foreleg(a, (88, 72), (100, 88), (114, 88), 346, 26, -60)
    return a


def shaken(name: str) -> Big:
    """둘째 줄. 삿갓이 벗겨져 얼굴이 드러났다"""
    a = Big(FW, FH)
    if name in ("idle", "breathe"):
        b = 1 if name == "breathe" else 0
        sh, hip = (72, 64 + b), (80, 92)
        trophies(a, 90, 66 + b)
        satgat(a, 116, 116, 6, 25, 15)
        belly(a, [(84, 90), (100, 99), (116, 96 + b), (126, 88 + b)], [8, 8.6, 6, 2])
        # 무릎이 맞부딪친다
        shank(a, (88, 94), (82, 106), (92, 117), far=True)
        foreleg(a, (62, 66 + b), (44, 74 + b), (32, 68 + b), 140 + b * 6, 35, 58, True)
        shank(a, (72, 94), (76, 106), (64, 117))
        skirt(a, hip, [(60, 106), (74, 110), (90, 109), (104, 106)], [(68, 104), (82, 107), (96, 104)])
        torso(a, sh, hip)
        sash(a, hip, [[(72, 101), (70, 111 - b)], [(78, 102), (80, 112 - b)]])
        small_hand(a, [(84, 70 + b), (96, 82 + b), (87, 89)])
        scarf(a, 68, 59 + b, [(90, 62 + b), (96, 70 + b * 2)])
        lord_head(a, 63, 40 + b, "peek", 0, None, 0, "wave")
        small_hand(a, [(64, 74 + b), (56, 86 + b), (44, 82 + b)])
        tea(a, 41, 80 + b, -8 + b * 14)
        foreleg(a, (76, 70 + b), (68, 88 + b), (54, 97 + b), 200 + b * 5, 40, 34)
    elif name == "strike":
        sh, hip = (74, 72), (94, 94)
        trophies(a, 96, 70, -24)
        belly(a, [(98, 92), (114, 98), (126, 94), (136, 84)], [8, 8.4, 6, 2])
        shank(a, (98, 96), (116, 104), (126, 117), far=True)
        small_hand(a, [(82, 68), (96, 56), (100, 42)], True)
        tea(a, 100, 39, 16)
        shank(a, (88, 96), (68, 102), (62, 117), -10)
        skirt(a, hip, [(82, 106), (96, 114), (112, 112), (122, 104)], [(90, 106), (104, 108), (114, 102)])
        torso(a, sh, hip)
        sash(a, hip, [[(96, 106), (106, 114)], [(88, 106), (92, 116)]])
        scarf(a, 68, 67, [(88, 64), (100, 70), (112, 66)])
        foreleg(a, (64, 74), (48, 72), (38, 62), 112, 32, 66, True)
        lord_head(a, 58, 50, "ouch", -8, None, 0, "yell")
        foreleg(a, (76, 78), (58, 92), (42, 94), 170, 38, 54, w=6)
    else:
        # 엉덩방아를 찧고 두 낫으로 머리를 감싼다
        sh, hip = (82, 80), (88, 108)
        trophies(a, 100, 80, -6, 4)
        belly(a, [(92, 108), (108, 116), (122, 114), (132, 104)], [8, 8, 6, 2])
        shank(a, (94, 110), (76, 98), (62, 110), -8, True, 5)
        torso(a, sh, hip)
        skirt(a, hip, [(72, 118), (86, 124), (102, 124), (112, 120)], [(80, 116), (94, 120), (104, 117)])
        # 뻗은 발은 발바닥이 앞을 본다
        a.limb([(37, 118), (34, 111), (33, 104)], [3, 2.8, 2], SKIN, sep=INK, full=True)
        a.limb([(33.6, 120), (29.6, 104)], [1.6, 1.6], [PAPER[0], PAPER[1], PAPER[2]], sep=INK, full=True)
        w = a.limb([(60, 114), (39, 118)], [5, 3.8], WRAP, sep=INK, full=True)
        for x in (44, 49, 54):
            a.line([(x, 110), (x - 1, 124)], WRAP[0], w)
        b = a.limb([(84, 112), (72, 107), (60, 113)], [8, 8.4, 6.6], ROBE, sep=INK, full=True)
        a.fold([(80, 110), (64, 114)], b, ROBE, 1)
        small_hand(a, [(92, 86), (106, 98), (112, 112)])
        scarf(a, 80, 75, [(98, 78), (110, 74)])
        lord_head(a, 74, 60, "ouch", 6, None, 0, "yell")
        foreleg(a, (93, 82), (106, 69), (103, 51), 124, 50, 62)
        foreleg(a, (72, 84), (52, 80), (44, 66), 76, 44, -70)
    return a


def sweat(a: Big, pts: Sequence[tuple[int, int]]) -> None:
    """왕의 굵은 땀방울"""
    for x, y in pts:
        a.cv.grid(x, y, ["..k..", ".kBk.", ".kBk.", "kwBbk", "kwbbk", ".kkk."], EYE)


def trim(a: Big, name: str, row: int) -> Big:
    """외곽선을 두른 뒤 몸 밖의 김, 칼자국, 댓잎을 얹는다"""
    plug(a, 14)
    a = finish(a, KFOOT)
    if row == 0:
        if name in ("idle", "breathe"):
            vapor(a, 36, 62 - (name == "breathe"))
        elif name == "ready":
            dash(a, [[(8, 122), (26, 122)], [(14, 118), (24, 118)]])
            over(a, lambda c: c.grid(134, 60, ["...w...", "...w...", "..www..", "wwwwwww", "..www..", "...w...", "...w..."], EYE))
        elif name == "strike":
            vapor(a, 95, 19)
            crescent(a, (66, 63), 60, 84, 236, 13)
        elif name == "parry":
            for d, r0, r1 in ((150, 6, 17), (180, 7, 24), (210, 6, 17), (118, 7, 18), (242, 7, 18)):
                over(a, lambda c: c.limb([polar((35, 46), d, r0), polar((35, 46), d, r1)], [1.7, 0.5], [BRASS[3], FIRE[4]]))
        elif name == "cast":
            for r in (58, 66):
                for t in range(0, 360, 20):
                    q = [(72 + math.cos(math.radians(t + k)) * r, 64 + math.sin(math.radians(t + k)) * r * 0.86) for k in (0, 5, 10)]
                    dash(a, [q], TEAL[3] if r == 58 else TEAL[2])
            fall(a, [(14, 22, 330), (124, 20, 210), (136, 62, 250), (10, 74, 20), (112, 8, 300)], 8)
        elif name == "hurt":
            over(a, lambda c: tea(c, 20, 60, -40, False))
            drops(a, [(10, 42), (22, 40), (6, 52)], (BRASS[3], BRASS[2]))
            over(a, lambda c: broken(c, (118, 16), 30, 18, 1))
    else:
        if name in ("idle", "breathe"):
            shiver(a, int(name == "breathe"))
            sweat(a, [(35, 26 + (name == "breathe") * 2), (86, 32 + (name == "breathe") * 2)])
        elif name == "strike":
            crescent(a, (66, 62), 62, 104, 232, 7, 1.6)
            sweat(a, [(82, 42), (34, 36)])
        else:
            sweat(a, [(34, 48), (24, 82)])
            fall(a, [(16, 70, 40), (126, 70, 230)], 8)
            over(a, lambda c: broken(c, (12, 46), 40, 24, 1))
    return a


# ================================================================ 노리개
def charm() -> Cv:
    """풀빛 자루의 작은 낫. 붉은 술을 달았다"""
    a = Big(24, 24)
    a.limb([(15.4, 10), (13, 15), (9.6, 20.6)], [1.8, 1.8, 2], [HEAL[0], HEAL[1], HEAL[2]], sep=INK, full=True)
    for x, y in ((13, 14), (11, 18)):
        a.px([(x, y), (x + 1, y + 1)], HEAL[3])
    out = [(17.4, 11), (20.6, 7.4), (19.4, 3.6), (14.6, 1.8), (8.6, 2.4), (3, 6.4)]
    inn = [(3, 6.4), (9, 5.4), (13.4, 5.8), (15.6, 7.6), (14, 10)]
    m = a.puff(a.shape([*spline(out, 8), *spline(inn, 8)], False), EDGE, 3, sep=INK, full=True)
    a.line([(18, 9), (18, 5), (14, 3.4), (9, 4)], HEAL[1], m)
    a.limb([(14, 8.6), (17.4, 11.4)], [1.5, 1.5], BRASS[1:], sep=INK, full=True)
    a.limb([(11.4, 14), (8.6, 12), (6, 12)], [0.8, 0.8, 0.8], RED[1:3], sep=INK, full=True)
    a.limb([(5.4, 12.6), (5, 14.4), (4.8, 17)], [1.2, 1.7, 1.6], RED[1:], sep=INK, full=True)
    a.px([(5, 12)], BRASS[3])
    a.outline()
    return a.cv


# ================================================================ 저장
MOBS: dict[str, Callable[[int], Big]] = {"shoot": shoot, "stickbug": stickbug, "mantis": mantis, "panda": panda, "stalk": stalk}
AIR = {"shoot": (0, 8), "mantis": (0, 0), "panda": (0, 0)}
COLS = (("idle", "breathe", "ready", "strike", "parry", "cast", "hurt"), ("idle", "breathe", "strike", "hurt"))


def check_king(name: str, cv: Cv) -> None:
    """반투명, 잘림, 발바닥 높이를 본다"""
    px = np.array(cv.im)
    assert set(np.unique(px[:, :, 3])) <= {0, 255}, f"{name}: 반투명 픽셀"
    edge = np.concatenate([px[0], px[-1], px[:, 0], px[:, -1]])
    cut = (edge[:, 3] > 0) & (edge != rgba(INK)).any(-1)
    assert not cut.any(), f"{name}: 가장자리 잘림 {int(cut.sum())}px"
    low = int(np.nonzero(px[:, :, 3])[0].max())
    assert low == KFOOT, f"{name}: 발바닥 y={low}, 기대 {KFOOT}"


def gallery(to: Path, small: Image.Image, big: Image.Image, icon: Image.Image) -> None:
    """밝은 바탕과 어두운 바탕의 4배 그림, 1배 그림, 검은 윤곽, 노리개를 한 장에 모은다"""
    light, dark = "#606c3c", "#30281f"

    def put(page: Image.Image, im: Image.Image, x: int, y: int, k: int, bg: str) -> None:
        cell = Image.new("RGBA", im.size, rgba(bg))
        cell.alpha_composite(im)
        page.paste(cell.resize((im.width * k, im.height * k), Image.Resampling.NEAREST), (x, y))

    def black(im: Image.Image) -> Image.Image:
        out = Image.new("RGBA", im.size, (0, 0, 0, 0))
        out.paste(Image.new("RGBA", im.size, rgba(INK)), (0, 0), im.getchannel("A"))
        return out

    top, low = big.crop((0, 0, FW * 7, FH)), big.crop((0, FH, FW * 4, FH * 2))
    half = small.height * 4
    page = Image.new("RGBA", (FW * 16, half + FH * 12 + 20), rgba(dark))
    put(page, small, 0, 0, 4, light)
    put(page, small, 970, 0, 4, dark)
    put(page, black(small).crop((0, 0, 192, small.height)), 1940, 0, 1, "#ccc4b4")
    put(page, small.crop((0, 0, 144, small.height)), 2140, 0, 1, light)
    put(page, icon, 1940, 260, 8, light)
    put(page, icon, 2140, 260, 6, dark)
    put(page, icon, 1940, 470, 1, light)
    put(page, black(top).crop((0, 0, FW * 2, FH)), 1940, 510, 1, "#ccc4b4")
    put(page, top.crop((0, 0, FW * 2, FH)), 1940, 645, 1, light)
    put(page, low.crop((0, 0, FW * 2, FH)), 1940, 780, 1, dark)
    y = half + 10
    put(page, top.crop((0, 0, FW * 4, FH)), 0, y, 4, light)
    put(page, top.crop((FW * 4, 0, FW * 7, FH)), 0, y + FH * 4, 4, dark)
    put(page, low, 0, y + FH * 8, 4, light)
    to.mkdir(parents=True, exist_ok=True)
    page.convert("RGB").save(to / "all.png")
    preview(small, to / "mobs.png", 6, light)
    preview(top.crop((0, 0, FW * 4, FH)), to / "king_a.png", 4, light)
    preview(top.crop((FW * 4, 0, FW * 7, FH)), to / "king_b.png", 4, dark)
    preview(low, to / "king_c.png", 4, light)


def main() -> None:
    rows = [[draw(f).cv for f in range(5)] for draw in MOBS.values()]
    kings = [[trim(king(n), n, 0).cv for n in COLS[0]], [trim(shaken(n), n, 1).cv for n in COLS[1]]]
    small, big, icon = sheet(rows, 48, 48), sheet(kings, FW, FH), charm()
    if "--preview" in sys.argv:
        gallery(Path(sys.argv[sys.argv.index("--preview") + 1]), small, big, icon.im)
    for name, row in zip(MOBS, rows):
        check(name, sheet([row], 48, 48), air={3: AIR.get(name, (0, 3))})
    for i, row in enumerate(kings):
        for n, cv in zip(COLS[i], row):
            check_king(f"mantisking {i} {n}", cv)
    for im in (big, icon.im):
        assert not off_palette(im), f"팔레트 밖 색 {off_palette(im)}"
    top = int(np.nonzero(np.array(kings[0][0].im)[:, :, 3])[0].min())
    save(small, "mobs_bamboo.png", {"fw": 48, "fh": 48, "rows": list(MOBS)})
    save(big, "boss_mantisking.png", {
        "fw": FW, "fh": FH, "ox": OX, "oy": KFOOT + 1, "tall": KFOOT + 1 - top,
        "rows": [{c: i for i, c in enumerate(cols)} for cols in COLS],
    })


if __name__ == "__main__":
    main()
