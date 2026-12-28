"""재주 난전. 흉내원숭이, 원반, 제기, 꼭두각시와 왕 가위바위 원숭이.

실행: python3 tools/art/den_trickfair.py [--preview 폴더]
결과: public/assets/mobs_trickfair.png(48x48, 5칸 x 4줄), boss_rpsmonkey.png(160x144, 6칸 x 4줄).
몹의 칸은 서기, 숨쉬기, 준비, 공격, 맞음. 모두 왼쪽을 본다.
왕의 줄: 바위, 가위, 보, 져서 삐쳤다. charm()은 기운의 아이콘 24x24를 돌려준다.
"""
from __future__ import annotations

import math
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

from boss_kit import Big, finish, plug, polar
from den_yarnyard import blob, look, over, part, slab, star, streak
from mob_kit import WHITE, Pt, Ramp, paint, spline
from pix import INK, PAL, Cv, off_palette, rgba, save, sheet
from tiger_clocktiger import Rig

P = PAL
IV, BRASS, RED, BLUE, ROSE, SKIN = P["ivory"], P["brass"], P["red"], P["blue"], P["rose"], P["skin"]
FOX, HEAL, PUR, TEAL, HAIR = P["fox"], P["heal"], P["purple"], P["teal"], P["hair"]
PAPER, DIRT, LACQ, FIRE, STEEL, NIGHT = P["paper"], P["dirt"], P["lacquer"], P["fire"], P["steel"], P["night"]
GLOW = P["glow"][0]

FW = FH = 48
FOOT = 45

LINEN = [IV[1], IV[2], IV[3], WHITE]
APRICOT = [SKIN[2], SKIN[3], GLOW]
GOLD = [BRASS[0], BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
CORD = [RED[1], RED[2], RED[3]]
# 색동 한 바퀴. (밝은 빛, 그늘)
DAN = [(RED[2], RED[1]), (FIRE[3], FOX[2]), (HEAL[1], HEAL[0]), (BLUE[3], BLUE[2]), (IV[3], IV[2])]

EYE = {
    "k": INK, "w": WHITE, "p": ROSE[2], "r": RED[2], "d": RED[0], "t": ROSE[1], "g": GLOW, "s": SKIN[2], "y": BRASS[3],
    "i": IV[2], "o": BRASS[1],
}


# ================================================================ 함께 쓰는 붓
def flow(a: Rig, pts: Sequence[Pt]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """굽은 띠의 좌표. 길이 방향으로 간 거리, 옆으로 벗어난 거리, 띠의 끝을 지난 거리"""
    s = spline([a.at(*p) for p in pts], 30)
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(s, axis=0).T))])
    dx, dy = a.xx[..., None] - s[:, 0], a.yy[..., None] - s[:, 1]
    j = np.hypot(dx, dy).argmin(-1)
    g = np.gradient(s, axis=0)
    g /= np.maximum(np.hypot(g[:, 0], g[:, 1]), 1e-6)[:, None]
    ex, ey = np.take_along_axis(dx, j[..., None], -1)[..., 0], np.take_along_axis(dy, j[..., None], -1)[..., 0]
    return run[j], ex * g[j, 1] - ey * g[j, 0], ex * g[j, 0] + ey * g[j, 1]


def tape(a: Rig, pts: Sequence[Pt], w: float, ramp: Ramp = LINEN, sep: str | None = INK, clip: np.ndarray | None = None) -> np.ndarray:
    """끝이 반듯하게 잘린 납작한 끈. 굽는 쪽에 따라 명암이 뒤집힌다"""
    run, side, ahead = flow(a, pts)
    m = (np.abs(side) <= w) & (np.abs(ahead) < 1.1)
    if clip is not None:
        m &= clip
    a._sep(m, sep, True)
    n = len(ramp)
    k = np.where(side > w * 0.35, n - 1, np.where(side < -w * 0.45, n - 3, n - 2))
    a._put(m, np.clip(k, 0, n - 1), ramp)
    return m


def rainbow(a: Rig, pts: Sequence[Pt], w: float, step: float = 4, ph: float = 0, sep: str | None = INK, clip: np.ndarray | None = None) -> np.ndarray:
    """색동 띠"""
    run, side, ahead = flow(a, pts)
    m = (np.abs(side) <= w) & (np.abs(ahead) < 1.1)
    if clip is not None:
        m &= clip
    a._sep(m, sep, True)
    k = np.floor((run + ph) / step).astype(int) % len(DAN)
    for i, (lit, dim) in enumerate(DAN):
        a.fill(m & (k == i), lit)
        a.fill(m & (k == i) & (side < -w * 0.4), dim)
    return m


# ================================================================ 흉내원숭이
APE = [DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
APE_EYES = {
    "copy": ["kkk....kkk", ".........."," kwk...kwk", "wkkw..wkkw", "wkkw..wkkw", ".ww....ww."],
    "shut": ["kkk....kkk", "..........", "..........", "k..k..k..k", ".kk....kk.", ".........."],
    "brave": ["kk......kk", ".kkk..kkk.", "wkkw..wkkw", "wkkw..wkkw", ".ww....ww."],
    "ouch": ["kk......kk", ".kk....kk.", "..kk..kk..", ".kk....kk.", "kk......kk"],
}
APE_MOUTH = {
    "grin": ["...ss...", "k......k", "kwwwwwwk", ".kkkkkk."],
    "flat": ["...ss...", "........", ".kkkkk..", "......k."],
    "yell": ["...ss...", ".kkkkkk.", ".kdddk..", ".kdttk..", "..kkk..."],
    "wail": ["...ss...", "..kkkk..", ".kdddk..", "..kttk..", "...kk..."],
}


def ape_head(a: Rig, x: float, y: float, rot: float, eyes: str, mouth: str, flap: float = 0) -> None:
    a.push(rot, (0, 0), (x, y))
    # 두건 매듭이 뒤로 뻗친다
    for d in (0, 4):
        part(a, [(7, -5), (12, -8 + d + flap), (15.6, -7 + d * 1.4 + flap * 1.5)], [1.4, 1.7, 1.2], [BLUE[1], BLUE[2], BLUE[3]])
    for ex, r in ((-11.6, 3.6), (12, 4.6)):
        blob(a, ex, 0, r, r + 0.4, APE)
        a.ell(ex, 0.2, r - 1.7, r - 1.3, [SKIN[2]])
    m = blob(a, 0, 0, 11, 9.4, APE, bias=0.06)
    # 볼털 한 줌이 양옆으로 삐쳐야 사람 아이로 보이지 않는다
    for s in (-1, 1):
        part(a, [(s * 8, 4), (s * 11.6, 7)], [2.4, 0.8], APE)
    a.ell(0, 0, 10.4, 9, APE, bias=0.06)
    # 두 눈두덩과 주둥이가 이어진 살구빛 얼굴이 원숭이의 표지다
    f = np.zeros_like(m)
    for cx, cy, rx, ry in ((-4.6, -0.4, 3.9, 4.2), (3.4, -0.4, 3.9, 4.2), (-1.4, 5.4, 6.6, 4.4)):
        x0, y0 = a.at(cx, cy)
        f |= np.hypot((a.xx - x0) / rx, (a.yy - y0) / ry) <= 1
    a.puff(f & (m | (a.yy > y)), [SKIN[1], *APRICOT], 5, sep=DIRT[1], bias=0.2)
    # 이마에 두른 푸른 두건
    cap = m & a.poly_mask([(-13, -4), (-4, -6), (5, -5.6), (13, -2.6), (13, -13), (-13, -13)])
    a.puff(cap, [BLUE[1], BLUE[2], BLUE[3], BLUE[4]], 5, bias=0.02)
    a.line([(-11, -4), (-4, -6), (5, -5.6), (12, -2.8)], INK, m)
    for p in ((-5, -8), (1, -8.4), (6, -7.4)):
        a.px([p], WHITE)
    look(a, -0.6, -0.4, APE_EYES[eyes], EYE)
    look(a, -1.6, 5.8, APE_MOUTH[mouth], EYE)
    a.pop()


def ape_tail(a: Rig, pts: Sequence[Pt]) -> None:
    part(a, pts, [1.9] * (len(pts) - 1) + [1.7], APE, 0.06)


def ape_hand(a: Rig, x: float, y: float, r: float = 2.4) -> None:
    blob(a, x, y, r, r, [SKIN[1], SKIN[2], SKIN[3]], bias=0.2)


def ape_leg(a: Rig, pts: Sequence[Pt]) -> None:
    part(a, pts, [3, 2.4, 2.2][: len(pts)], APE)
    x, y = pts[-1]
    blob(a, x - 1.6, y, 3.6, 2, [SKIN[1], SKIN[2], SKIN[3]], bias=0.1)


def ape_body(a: Rig, x: float, y: float, rot: float = 0) -> None:
    """오른쪽은 너무 큰 갑옷 조각, 왼쪽은 도포 자락. 가운데에 털배가 드러난다"""
    a.push(rot, (0, 0), (x, y))
    m = blob(a, 0, 0, 7, 7.6, APE)
    a.ell(-1.6, 1.4, 3, 4.6, APRICOT, clip=m)
    # 소매와 같은 빛이면 한 덩이로 뭉쳐 앞치마로 보인다
    robe = slab(a, [(-7, -7), (-1.6, -7), (-3, 2), (-5, 8.4), (-11, 8)], IV, 5, False)
    a.line([(-1.6, -7), (-3, 2), (-5, 8)], TEAL[1], robe)
    plate = slab(a, [(1.6, -7), (7, -6), (8.6, 3), (3, 4.6)], [LACQ[1], LACQ[2], LACQ[3], LACQ[4]], 5, False)
    for k in (-3.4, 0.2):
        a.line([(1, k), (9, k + 0.6)], BRASS[2], plate)
    a.pop()


def pauldron(a: Rig, x: float, y: float, rot: float = 0) -> None:
    """주워 단 어깨 갑옷"""
    m = blob(a, x, y, 4.8, 3.8, [STEEL[1], STEEL[2], STEEL[3], STEEL[4]], rot)
    paint(a, m & (a.yy > y + 1.4), BRASS[2])


def big_sleeve(a: Rig, pts: Sequence[Pt], cuff: Sequence[Pt]) -> None:
    """손보다 훨씬 긴 도포 소매. cuff는 옥빛 끝동"""
    m = slab(a, pts, LINEN, 5, False, 0.08)
    a.limb(cuff, [1.2] * len(cuff), [TEAL[1], TEAL[2]], clip=m)


def mockape(f: int) -> Rig:
    a = Rig(FW, FH)
    if f in (0, 1):
        b = f * 1.6
        ape_tail(a, [(29, 39), (36, 40), (38.6, 34), (39.6, 29), (44, 25 + b), (43 + b * 0.6, 18 + b), (37.6 + b, 16 + b), (34.6 + b, 20 + b)])
        ape_leg(a, [(27, 38), (29, 41), (28, 43)])
        ape_leg(a, [(20, 38), (20, 41), (18, 43)])
        ape_body(a, 24, 35 + b * 0.4)
        # 앞팔은 도포 소매에 빠졌고 뒷팔은 허리에 얹었다
        part(a, [(29, 31.6 + b), (34, 34 + b), (30, 37 + b * 0.5)], [2, 1.9, 1.7], APE)
        ape_hand(a, 29.4, 37 + b * 0.5, 2)
        pauldron(a, 29.4, 30 + b, 12)
        # 고개를 숙일 때 손을 올리면 귀와 겹쳐 사라진다
        h = 28 + b * 1.2
        big_sleeve(a, [(18, 29.6 + b), (9, h - 2), (6, h + 1), (4 - b, h + 12), (12 - b, h + 13), (17, 35 + b)], [(4 - b, h + 11.6), (12 - b, h + 12.6)])
        # 팔뚝에서 늘어진 주름
        a.line([(11, h + 2), (9 - b * 0.5, h + 9)], IV[1])
        a.line([(14.6, h + 3), (13 - b * 0.5, h + 10)], IV[1])
        ape_hand(a, 5.4, h - 1, 2.4)
        ape_head(a, 20, 21 + b, 0, "shut" if f else "copy", "flat" if f else "grin", b)
    elif f == 2:
        # 두 손을 눈가에 대고 앞을 살핀다
        ape_tail(a, [(30, 40), (37, 41), (42, 37), (42, 30), (38, 27), (35, 30)])
        ape_leg(a, [(29, 39), (32, 41), (31, 43)])
        ape_leg(a, [(21, 39), (20, 41), (17, 43)])
        ape_body(a, 25, 36, 4)
        ape_head(a, 20, 23, -6, "copy", "flat", -2)
        part(a, [(31, 32), (34, 28), (27, 24)], [2.1, 2, 1.8], APE)
        pauldron(a, 31, 31, 20)
        big_sleeve(a, [(19, 32), (14, 27), (9, 24), (6, 28), (5, 37), (13, 38), (18, 37)], [(5, 36.4), (13, 37.4)])
        for ex in (13.4, 23.2):
            ring = np.hypot(a.xx - ex, a.yy - 22.6)
            on = (ring < 5) & (ring > 2.7)
            a.fill((ring < 5.9) & (ring >= 5), INK)
            a.fill(on, SKIN[2])
            a.fill(on & (a.yy < 22) & (a.xx < ex + 2), SKIN[3])
            a.fill((ring <= 2.7), WHITE)
            a.cv.rect(round(ex) - 2, 22, 2, 2, INK)
            a.fill((ring <= 2.9) & (ring > 2.2) & (a.yy < 22), INK)
    elif f == 3:
        # 없는 칼을 두 손으로 쥐고 어설프게 휘두른다
        ape_tail(a, [(32, 35), (38, 33), (42, 27), (41, 19), (37, 17)])
        ape_leg(a, [(31, 37), (36, 40), (39, 43)])
        ape_leg(a, [(23, 37), (18, 40), (17, 43)])
        ape_body(a, 27, 34, -14)
        ape_head(a, 24, 19, -10, "brave", "yell", -4)
        part(a, [(31, 30), (22, 32), (11, 32)], [2.1, 2, 1.8], APE)
        pauldron(a, 30, 29, -6)
        big_sleeve(a, [(21, 29), (13, 29), (9, 32), (13, 41), (21, 40), (24, 36)], [(13, 40.4), (21, 39.4)])
        ape_hand(a, 10, 34, 2.6)
        ape_hand(a, 9, 30, 2.6)
    else:
        # 제 소매를 밟고 앞으로 고꾸라졌다
        ape_tail(a, [(38, 40), (42.6, 38), (43.6, 31), (42, 25), (44, 18)])
        for pts in ([(35, 37), (38, 28), (37, 18)], [(30, 36), (31, 27), (28, 16)]):
            part(a, pts, [3.4, 2.8, 2.4], APE)
            blob(a, pts[-1][0] - 0.6, pts[-1][1] - 1.4, 2.6, 3.6, [SKIN[1], SKIN[2], SKIN[3]], -12, bias=0.1)
        # 엎드린 등을 도포가 덮고 어깨 갑옷은 엉덩이로 밀려났다
        m = slab(a, [(20, 32), (28, 30), (37, 32), (41, 38), (41, 45), (20, 45)], LINEN, 7, True, 0.06)
        a.line([(27, 32), (28, 38), (26, 44)], IV[1], m)
        pauldron(a, 38, 40, 24)
        # 제 소매가 두 발목을 한데 묶었다
        tape(a, [(25.6, 24), (32, 25.4), (41.4, 23)], 2.2, LINEN)
        a.limb([(41, 21.6), (41.8, 25)], [1, 1], [TEAL[1], TEAL[2]])
        part(a, [(21, 38), (12, 41), (5, 42)], [2.1, 2, 1.8], APE)
        ape_hand(a, 4.6, 42, 2.2)
        ape_head(a, 15, 34, -14, "ouch", "wail", 4)
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(2, 14), (5, 17)], [(1, 21), (4, 22)], [(11, 9), (12, 12)]])
    elif f == 3:
        streak(a, [[(8, 3), (4, 9), (2, 17), (2, 26)], [(11, 5), (7, 11), (5, 18), (5, 25)]])
        streak(a, [[(2, 38), (5, 36)], [(6, 42), (8, 40)]], BRASS[3])
    elif f == 4:
        star(a, 5, 22)
        star(a, 12, 15)
    return a


# ================================================================ 원반
DISC_FACE = {
    "smug": [".kkkk...kkkk.", "............." , "kwwkk...kwwkk", "kwwkk...kwwkk", ".www.....www.", "...k.....k...", "....kkkkkk..."],
    "wink": [".kkkk........", ".........kkkk", "kwwkk........", "kwwkk...kkkkk", ".www.........", "...k.....k...", "....kkkkkk..."],
    "wind": ["kk........kk", ".kkkk..kkkk.", "kwwkk..kwwkk", "kwwkk..kwwkk", ".kkk....kkk.", "............", "..kwwwwwk...", "...kkkkk...."],
    "dash": ["kkk......kkk", "..kkk..kkk..", ".kkww..kkww.", ".kkww..kkww.", "............", "..kwwwwwwk..", "...kkkkkk..."],
    "dizzy": ["k...k..k...k", ".k.k....k.k.", "..k......k..", ".k.k....k.k.", "k...k..k...k", "....kkkk....", "....ktpk...."],
}
DISC = [(1.0, BRASS[3], BRASS[1]), (0.9, RED[2], RED[1]), (0.79, IV[3], IV[2]), (0.7, HEAL[1], HEAL[0]), (0.6, BLUE[3], BLUE[2])]


def disc(a: Rig, x: float, y: float, rot: float, rx: float, ry: float, mood: str, thick: float = 2.6) -> None:
    """옆에서 비스듬히 본 납작한 접시"""
    a.push(rot, (0, 0), (x, y))
    a.ell(0, thick, rx - 1, ry, [BRASS[0], BRASS[1]], sep=INK, full=True, bias=-0.1)
    m = blob(a, 0, 0, rx, ry, [BRASS[2]])
    x0, y0 = a.at(0, 0)
    dx, dy = a.xx - x0, a.yy - y0
    c, s = math.cos(a.ang), math.sin(a.ang)
    u, v = (dx * c + dy * s) / rx, (-dx * s + dy * c) / ry
    d = np.hypot(u, v)
    dim = u * 0.8 + v * 0.7 > 0.34
    for k, lit, low in DISC:
        a.fill(m & (d <= k), lit)
        a.fill(m & (d <= k) & dim, low)
    core = m & (d <= 0.49)
    a.puff(core, GOLD[1:], 6, bias=0.34)
    a.fill(core & (d > 0.44) & dim, BRASS[0])
    # 테두리에 걸린 빛
    a.fill(m & (d > 0.9) & (np.abs(np.arctan2(v, u) + 2.3) < 0.36), WHITE)
    a.pop()


def tie(a: Rig, pts: Sequence[Pt]) -> None:
    """가장자리에 달린 짧은 끈. 끝의 술이 주먹 노릇을 한다"""
    part(a, pts, [1.2] * len(pts), CORD, 0.1)
    x, y = pts[-1]
    (px, py) = pts[-2]
    n = math.hypot(x - px, y - py) or 1
    ux, uy = (x - px) / n, (y - py) / n
    part(a, [(x, y), (x + ux * 3.4, y + uy * 3.4)], [1.6, 2.6], [BRASS[2], BRASS[3], FIRE[4]])
    blob(a, x, y, 1.9, 1.9, CORD, bias=0.3)


def discus(f: int) -> Rig:
    a = Rig(FW, FH)
    if f in (0, 1):
        r = 9 if f else -13
        y = 20
        l, q = turn2((-16, 6), r, (23.5, y)), turn2((16, 6), r, (23.5, y))
        tie(a, [l, (l[0] - 2, l[1] + 4), (l[0] + 4, l[1] + 4.6)])
        tie(a, [q, (q[0] + 2, q[1] + 4), (q[0] - 4, q[1] + 4.6)])
        disc(a, 23.5, y, r, 20, 9.6, "smug")
        look(a, 23, y - 0.4, DISC_FACE["wink" if f else "smug"], EYE)
    elif f == 2:
        tie(a, [(15, 30), (9, 31), (5, 27)])
        tie(a, [(37, 34), (42, 31), (42, 25)])
        disc(a, 25, 20, 40, 19, 11, "wind")
        look(a, 24, 19.6,DISC_FACE["wind"], EYE)
    elif f == 3:
        tie(a, [(28, 28), (35, 32), (41, 31)])
        tie(a, [(34, 24), (40, 27), (44, 25)])
        disc(a, 21.5, 23, -7, 20, 8.6, "dash", 2.4)
        look(a, 19.6, 23, DISC_FACE["dash"], EYE)
    else:
        tie(a, [(10, 39), (5, 38), (3, 33)])
        tie(a, [(38, 38), (43, 36), (43, 30)])
        disc(a, 23.5, 34, 5, 20, 8.6, "dizzy", 2.2)
        look(a, 23, 33.6, DISC_FACE["dizzy"], EYE)
    plug(a, 2)
    a = finish(a, FOOT)
    if f in (0, 1):
        streak(a, [[(4, 9 + 2 * f), (9, 6 + f)], [(39, 36 - 4 * f), (43, 33 - 4 * f)]] if not f else [[(38, 9), (43, 12)], [(4, 33), (8, 36)]])
    elif f == 2:
        streak(a, [[(38, 6), (43, 10), (45, 16)], [(3, 37), (8, 41), (14, 42)]])
    elif f == 3:
        streak(a, [[(30, 11), (40, 9)], [(38, 14), (46, 13)], [(43, 19), (46, 19)], [(24, 36), (34, 35)]])
        streak(a, [[(2, 14), (4, 16)], [(2, 35), (4, 33)]], BRASS[3])
    else:
        streak(a, [[(9, 23), (15, 20), (24, 19), (33, 20), (38, 22)]])
        star(a, 14, 14)
        star(a, 32, 12)
        star(a, 23, 9, WHITE)
    return a


def turn2(p: Pt, deg: float, off: Pt) -> Pt:
    t = math.radians(deg)
    return off[0] + p[0] * math.cos(t) - p[1] * math.sin(t), off[1] + p[0] * math.sin(t) + p[1] * math.cos(t)


# ================================================================ 제기
JEGI_FACE = {
    # 앞머리 술에 닿지 않게 두 눈을 가운데로 모은다
    "joy": [".kk....kk.", "kwkk..kwkk", "kwkk..kwkk", "kkkk..kkkk", ".kk....kk.", "p.kkkkkk.p", "..kddddk..", "...kttk...", "....kk...."],
    "shut": ["..........", "..........", ".kk....kk.", "k..k..k..k", "..........", "p..k..k..p", "....kk...."],
    "tuck": ["kk........kk", ".kk......kk.", "kkkk....kkkk", "kkwk....kkwk", ".kk......kk.", "pp..kkkk..pp", "....kwwk....", "....kkkk...."],
    "dive": ["kk........kk", ".kkk....kkk.", "kkwk....kkwk", "kkkk....kkkk", "pp........pp", ".kkkkkkkkkk.", ".kwwwwwwwwk.", "..kdddddtk..", "...kkkkkk..."],
    "tangle": ["............", "............", "k..k....k..k", ".kk......kk.", ".kk......kk.", "k..k....k..k", "pp..kkkk..pp", "...kdttk....", "....kkk....."],
}
HANJI = [IV[1], IV[2], IV[3], WHITE]
DYED: list[Ramp] = [
    [RED[0], RED[1], RED[2], RED[3]], [FOX[1], FOX[2], FIRE[3], FIRE[4]], [HEAL[0], HEAL[0], HEAL[1], HEAL[2]], [BLUE[1], BLUE[2], BLUE[3], BLUE[4]],
]
Strand = tuple[Sequence[Pt], int]  # 지나는 자리, 물들인 빛(-1이면 흰 한지)


def tuft(a: Rig, strands: Sequence[Strand], w: float = 1.5) -> None:
    """한지 술. 가닥 사이를 먹선으로 가르면 막대 다발로 보이므로 겉에만 먹선을 두르고 속은 그늘빛으로 가른다"""
    lanes = [flow(a, pts) for pts, _ in strands]
    masks = [(np.abs(s) <= w * np.clip(0.55 + r / 9, 0, 1)) & (np.abs(e) < 1.1) for r, s, e in lanes]
    a._sep(np.any(masks, axis=0), INK, True)
    for (_, dye), m, (_, s, _) in zip(strands, masks, lanes):
        ramp = HANJI if dye < 0 else DYED[dye]
        a._sep(m, ramp[0] if dye >= 0 else IV[1], False)
        a._put(m, np.where(s > w * 0.3, 3, np.where(s < -w * 0.4, 1, 2)), ramp)


def spray(base: Pt, fan: Sequence[tuple[float, float, float]], dyes: Sequence[int]) -> list[Strand]:
    """밑동에서 부챗살로 솟아 제 무게로 휘는 가닥들. fan은 (방향, 길이, 처짐). 바깥 가닥부터 늘어놓아 가운데가 앞에 온다"""
    out: list[tuple[float, Strand]] = []
    mid = sum(g for g, _, _ in fan) / len(fan)
    for i, (g, ln, d) in enumerate(fan):
        c = math.cos(math.radians(g))
        p, q = polar(base, g, ln * 0.6), polar(base, g, ln)
        out.append((-abs(g - mid), ([base, (p[0], p[1] - d * 0.35), (q[0] + c * d * 0.2, q[1] + d)], dyes[i % len(dyes)])))
    return [s for _, s in sorted(out, key=lambda t: t[0])]


def yeopjeon(a: Rig, x: float, y: float, r: float = 5, rot: float = 0) -> None:
    """네모난 구멍이 난 엽전. 앞을 보게 세워야 돈으로 읽힌다"""
    a.push(rot, (0, 0), (x, y))
    m = blob(a, 0, 0, r, r, GOLD, bias=0.02)
    x0, y0 = a.at(0, 0)
    a.fill(m & (np.abs(np.hypot(a.xx - x0, a.yy - y0) - r + 1.9) < 0.5) & (a.xx + a.yy > x0 + y0), BRASS[1])
    a.poly([(-1.5, -1.5), (1.5, -1.5), (1.5, 1.5), (-1.5, 1.5)], INK)
    a.pop()


def jegi(f: int) -> Rig:
    a = Rig(FW, FH)

    dyes = [0, -1, -1, 1, -1, -1, 2, -1, -1, 3, -1, -1]

    def fan(lo: float, hi: float, n: int, ln: float, droop: float, wave: float = 0) -> list[tuple[float, float, float]]:
        """고르게 벌어진 술. 옆으로 누운 가닥일수록 많이 처지고 길이는 들쭉날쭉하다"""
        out = []
        for i in range(n):
            g = lo + (hi - lo) * i / (n - 1)
            side = abs(math.cos(math.radians(g)))
            out.append((g, ln - (i * 5 % 3) * 1.1 + wave * (i % 2), droop * side**1.6))
        return out

    def bangs(x: float, y: float, w: float) -> None:
        """이마로 흘러내린 짧은 술. 얼굴이 술 속에 파묻혀 보인다"""
        tuft(a, [([(x, y), (x + s * w * 0.6, y + 0.6), (x + s * w, y + 4.6), (x + s * (w + 1.6), y + 9)], c) for s, c in ((-1, 0), (1, 1))], 1.4)
        tuft(a, [([(x, y - 1), (x + s * w * 0.5, y), (x + s * w * 0.8, y + 2.6)], -1) for s in (-1, 1)], 1.3)

    def bud(x: float, y: float, rx: float, ry: float, face_: str) -> None:
        blob(a, x, y, rx, ry, LINEN, bias=0.16)
        look(a, x - 0.6, y + 0.4, JEGI_FACE[face_], EYE)

    if f in (0, 1):
        b = f * 2
        tuft(a, spray((23.5, 34 + f), fan(5, 175, 21, 22 - b * 0.6, 2.4 + b * 2.4, b * 0.6), dyes), 1.6)
        yeopjeon(a, 28.6, 39.4, 4.8, 10)
        yeopjeon(a, 18.6, 39.4, 4.8, -10)
        bud(23.5, 29 + f, 8.6, 7.4, "shut" if f else "joy")
        bangs(23.5, 20.6 + f, 7)
    elif f == 2:
        # 술을 뒤로 모아 묶고 납작 웅크린다. 곧게 세우면 요리사 모자로 보인다
        root = (24.0, 29.0)
        tuft(a, [([(root[0] + (50 - g) * 0.1, root[1] - (g - 50) * 0.04), polar(root, 52 + (g - 50) * 0.42, 9), polar(root, 50 + (g - 50) * 0.8, 16), (polar(root, g, ln)[0], polar(root, g, ln)[1] + dr)], c) for g, ln, dr, c in (
            (2, 21, 4, 0), (100, 20, 1, 3), (14, 23, 3, -1), (90, 23, 0, -1), (26, 21, 2, 2), (78, 21, 0, 1), (36, 24, 1, -1), (66, 24, 0, -1), (46, 21, 0, 3), (56, 24, 0, 0))], 1.7)
        yeopjeon(a, 29.6, 39.6, 4.8, 24)
        yeopjeon(a, 15.6, 39.6, 4.8, -24)
        bud(22, 34, 10, 6.8, "tuck")
        part(a, [(23, 22), (27, 23), (30.4, 26.6)], [1.4, 1.7, 1.4], CORD, 0.1)
    elif f == 3:
        # 술을 활짝 펴고 엽전부터 내리꽂힌다
        a.push(28, (0, 0), (23.4, 25))
        tuft(a, spray((0, 0), fan(-34, 214, 31, 21.4, -1), dyes), 1.6)
        yeopjeon(a, 4.8, 12, 4.8, 10)
        yeopjeon(a, -4.8, 12, 4.8, -10)
        a.pop()
        bud(23.4, 24, 8.6, 7.6, "dive")
    else:
        # 술이 엉켜 얼굴을 덮었다
        yeopjeon(a, 33, 39.4, 4.8, 40)
        yeopjeon(a, 13.6, 39.4, 4.8, -40)
        # 정수리에서 사방으로 흘러내린 술. 앞머리처럼 두 눈만 남기고 덮는다
        top = (23.5, 19)
        tuft(a, [([top, (23.5 + s * w * 0.7, 19 - h), (23.5 + s * w, 24), (23.5 + s * (w + k), y)], c) for s, w, h, k, y, c in (
            (-1, 17, 5, 1, 34, -1), (1, 17, 5, 1, 33, 0), (-1, 15, 4, 0, 38, 3), (1, 15, 4, 0, 38, -1), (-1, 13, 3, 0, 36, -1), (1, 13, 3, 1, 36, 1),
            (-1, 11, 3, -1, 39, 2), (1, 11, 2, -1, 39, -1), (-1, 9, 2, 0, 34, -1), (1, 9, 2, 0, 34, 3))], 1.6)
        bud(23.5, 31.6, 8.6, 7.6, "tangle")
        tuft(a, [([top, (23.5 + d * 0.8, 21), (23.5 + d, 25), (23.5 + d * 1.1, y)], c) for d, y, c in ((-9, 32, -1), (9, 32, -1), (-5.6, 29, 0), (6, 28, -1), (-2, 30, -1), (2, 28, 1))], 1.5)
        # 두 가닥은 꼬여서 하늘로 뻗쳤다
        tuft(a, [([top, (20, 12), (13, 10), (11, 14), (14, 15)], 1), ([top, (26, 11), (32, 7), (37, 10)], -1)], 1.5)
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(5, 30), (9, 32)], [(4, 38), (8, 38)], [(43, 30), (39, 32)], [(44, 38), (40, 38)]])
    elif f == 3:
        streak(a, [[(37, 3), (33, 7)], [(45, 14), (43, 17)]])
        streak(a, [[(2, 42), (5, 40)], [(3, 34), (6, 35)]], BRASS[3])
    elif f == 4:
        star(a, 5, 8)
        star(a, 43, 6)
    return a


# ================================================================ 꼭두각시
WOOD = [DIRT[2], DIRT[3], DIRT[5], PAPER[3]]
KNOB = [LACQ[1], LACQ[3], FOX[2]]
CHALK = [IV[2], IV[3], WHITE, WHITE]
DOLL_FACE = {
    "blank": ["...rr....", "kkk...kkk", ".........", "kkk...kkk", "kwk...kwk", "kkk...kkk", "rr.....rr", "rrk...krr", "..kkkkk..", "..krrrk..", "..k...k.."],
    "shut": ["...rr....", "kkk...kkk", ".........", ".........", "kkk...kkk", ".........", "rr.....rr", "rrk...krr", "..kkkkk..", "..k...k..", "..k...k.."],
    "open": ["...rr....", "kkk...kkk", ".........", "kkk...kkk", "kwk...kwk", "kkk...kkk", "rr.....rr", "rrkkkkkrr", "..kdddk..", "..kdtdk..", "..kkkkk.."],
    "ouch": ["...rr....", ".........", "k..k.k..k", ".kk...kk.", ".kk...kk.", "k..k.k..k", "rr.....rr", "rr.kkk.rr", "..ktttk..", "...kkk...", "........."],
}


def doll_head(a: Rig, x: float, y: float, rot: float, mood: str, cap: bool = True) -> None:
    a.push(rot, (0, 0), (x, y))
    m = blob(a, 0, 0, 7.4, 7.4, CHALK, bias=0.1)
    a.fill(m & (a.yy > a.at(0, 6)[1]), IV[2])
    look(a, -0.8, 1, DOLL_FACE[mood], EYE)
    if cap:
        doll_cap(a, 0, -4.4)
    a.pop()


def doll_cap(a: Rig, x: float, y: float) -> None:
    """흰 고깔에 색종이 꽃을 달았다"""
    m = slab(a, [(x - 7, y + 0.6), (x + 0.6, y - 10.6), (x + 2, y - 10.6), (x + 7.4, y + 0.6), (x, y + 2)], LINEN, 6, False, 0.1)
    a.line([(x + 1.4, y - 10), (x + 1.4, y + 1)], IV[1], m)
    for (u, v), r, c in zip(((-3.6, -1), (4, -1), (1.4, -11)), (1.7, 1.7, 1.9), (RED[2:], BLUE[2:4], BRASS[2:])):
        blob(a, x + u, y + v, r, r, c, bias=0.2)


def joint(a: Rig, x: float, y: float, r: float = 1.9) -> None:
    blob(a, x, y, r, r, KNOB, bias=0.2)


def doll_arm(a: Rig, s: Pt, e: Pt, h: Pt, ph: float = 0) -> None:
    """위팔은 색동 소매, 아래팔은 나무. 팔꿈치와 손목에 둥근 마디가 드러난다"""
    part(a, [e, h], [1.6, 1.6], WOOD)
    rainbow(a, [s, e], 2.7, 2.4, ph)
    joint(a, *e)
    blob(a, *h, 2.5, 2.3, WOOD, bias=0.2)


def doll_leg(a: Rig, h: Pt, k: Pt, f_: Pt) -> None:
    part(a, [h, k], [2.2, 1.9], WOOD)
    part(a, [k, f_], [1.7, 1.7], WOOD)
    joint(a, *k)
    part(a, [(f_[0] + 1, f_[1]), (f_[0] - 3, f_[1] + 0.4)], [1.9, 1.7], [RED[1], RED[2], RED[3]])


def doll_coat(a: Rig, x: float, y: float, rot: float) -> None:
    """풀빛 저고리와 붉은 고름"""
    a.push(rot, (0, 0), (x, y))
    part(a, [(0, -7), (0, -3)], [1.8, 1.8], WOOD)
    slab(a, [(-5, 2), (5, 2), (6, 7), (-6, 7)], [BLUE[1], BLUE[2], BLUE[3]], 4, False)
    m = slab(a, [(-6, -5), (6, -5), (7.4, 3.4), (-7.4, 3.4)], [HEAL[0], HEAL[1], HEAL[1], HEAL[2]], 5, False)
    a.line([(-3, -5), (0.4, -1), (3, -5)], WHITE, m)
    a.line([(-2, -5), (1.2, -1)], WHITE, m)
    a.line([(0.4, -1), (-1, 5)], RED[2])
    a.line([(1.4, -1), (2.4, 4)], RED[2])
    a.px([(0.4, -1), (1.4, -1)], RED[3])
    a.pop()


def stringdoll(f: int) -> Rig:
    a = Rig(FW, FH)
    strings: list[Sequence[Pt]]
    if f in (0, 1):
        b = f * 1.4
        up = f * 3
        doll_leg(a, (26.6, 34), (28, 38.6), (27, 43))
        doll_arm(a, (29.4, 27 + b), (36, 30 + b), (41, 25 + up), 5)
        doll_coat(a, 23.5, 30 + b * 0.5, 0)
        doll_leg(a, (20.4, 34.4), (12, 33.4 + up * 0.7), (14, 40 + up * 0.5))
        doll_arm(a, (17.6, 27 + b), (10.4, 28 + b), (5.4, 22 - up))
        doll_head(a, 22.6, 18.6 + b, -4 + f * 10, "shut" if f else "blank")
        strings = [[(5.4, 20 - up), (9, 0)], [(41, 23 + up), (38, 0)], [(12, 31.6 + up * 0.7), (14, 0)], [(24 + f * 2.4, 3 + b), (24, 0)]]
    elif f == 2:
        # 줄이 확 당겨져 두 팔이 만세를 부른다
        doll_leg(a, (27, 35), (30, 39), (29, 43))
        doll_arm(a, (29.6, 28), (37.6, 24), (39.6, 13.6), 5)
        doll_coat(a, 24, 31, 3)
        doll_leg(a, (21, 35.6), (13, 33), (9.6, 39))
        doll_arm(a, (18, 28), (10, 24), (7.4, 13.6))
        doll_head(a, 24, 20, 6, "open")
        strings = [[(7.4, 11), (9, 0)], [(39.6, 11), (38, 0)], [(13, 31), (15, 0)], [(27, 4), (26, 0)]]
    elif f == 3:
        # 마디가 하나씩 더 풀려 나오듯 팔이 길게 늘어난다
        doll_leg(a, (33, 35), (38, 38), (40, 43))
        doll_arm(a, (37, 27), (43, 24), (42, 15), 5)
        doll_coat(a, 31, 30, -12)
        doll_leg(a, (27, 35.6), (20, 37), (17, 43))
        part(a, [(20, 28), (7, 27.6)], [1.7, 1.8], WOOD)
        rainbow(a, [(26, 27), (18.6, 28)], 2.7, 2.4, 0)
        for x in (18.6, 13.4, 9):
            joint(a, x, 27.8)
        blob(a, 5, 27.6, 3.6, 3.4, WOOD, bias=0.2)
        a.line([(2, 27), (4, 27)], DIRT[1])
        a.line([(2, 29), (4, 29)], DIRT[1])
        doll_head(a, 27, 17.6, -14, "open")
        strings = [[(5, 24), (10, 0)], [(42, 13), (40, 0)], [(20, 35), (17, 0)], [(26, 2), (26, 0)]]
    else:
        # 줄이 느슨해져 아무렇게나 접혔다
        doll_leg(a, (29, 38), (38, 35.6), (43, 43))
        doll_arm(a, (29, 32), (36, 26), (43, 29), 5)
        doll_coat(a, 24, 34, 8)
        doll_leg(a, (20, 39), (12, 41.6), (6, 37))
        doll_arm(a, (18, 32), (9, 32), (11, 24))
        doll_head(a, 22, 25, -24, "ouch", False)
        a.push(-46, (0, 0), (17, 21))
        doll_cap(a, 0, -1)
        a.pop()
        strings = [[(11, 22), (4, 16), (8, 8), (5, 0)], [(43, 27), (45, 18), (39, 10), (41, 0)], [(38, 33), (32, 24), (36, 12), (32, 0)], [(24, 17), (28, 12), (22, 6), (24, 0)]]
    plug(a, 2)
    a = finish(a, FOOT)
    # 줄은 외곽선 없이 칸 위 끝까지 뻗는다. 팔다리 앞을 가리지 않게 빈 자리에만 긋는다
    clear = ~a._alpha()
    for ln in strings:
        q = spline(ln, 20)
        a.line([(float(x), float(y)) for x, y in q], PAPER[3], clear)
    if f == 2:
        streak(a, [[(2, 8), (4, 11)], [(45, 8), (43, 11)], [(3, 28), (6, 29)], [(44, 30), (41, 31)]])
    elif f == 3:
        streak(a, [[(9, 21), (15, 21)], [(10, 34), (15, 34)]])
        streak(a, [[(1, 20), (3, 22)], [(1, 35), (3, 33)]], BRASS[3])
    elif f == 4:
        star(a, 13, 13)
        star(a, 44, 22 - 14)
    return a


# ================================================================ 왕: 가위바위 원숭이
KW, KH = 160, 144
KFOOT = 141
KING_X = 92
FUR = [FOX[0], BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
MASK = [RED[0], RED[1], RED[2], RED[3]]
MUZZLE = [RED[2], RED[3], SKIN[2], SKIN[3]]
VEST = [RED[0], RED[1], RED[2], RED[3]]
TIMBER = [DIRT[1], DIRT[3], DIRT[5], PAPER[3], GLOW]
PANTS = [IV[0], IV[1], IV[2], IV[3], WHITE]
SOLE = [SKIN[0], SKIN[1], SKIN[2], SKIN[3]]

LOOK = {
    # (먼 눈, 가까운 눈)
    "tease": (["kkkkkk..", "wwwwwkk.", "wkkwwwkk", "wkkwwwk.", ".wwwww.."], ["..kkkkkkk", ".kkwwwwww", "kkwkkwwww", ".kwkkwwww", "..wwwwww."]),
    "shut": (["........", "gggggggg", "kggggggk", "kkggggkk", ".kkkkkk."], [".........", "ggggggggg", "kgggggggk", "kkgggggkk", ".kkkkkkk."]),
    "keen": (["kk......", "kkkkkk..", "wkkwkkkk", "wkkwwwk.", ".wwwww.."], [".......kk", "...kkkkkk", "kkkkwkkww", ".kwwkkwww", "..wwwwww."]),
    "glee": ([".kkkkkk.", "kkggggkk", "kggggggk", "gggggggg", "........"], [".kkkkkkk.", "kkgggggkk", "kgggggggk", "ggggggggg", "........."]),
    "ouch": (["kkgggggg", "gkkkkggg", "ggggkkkk", "gkkkkggg", "kkgggggg"], ["ggggggkkk", "gggkkkkgg", "kkkkggggg", "gggkkkkgg", "ggggggkkk"]),
}
GRIN = {
    # 혀를 살짝 내민 깐족대는 웃음
    "tongue": ["k................k", "kk..............kk", ".kkkkkkkkkkkkkkkk.", "...kpptppk........", "...kpptppk........", "...kpptppk........", "....kpppk.........", ".....kkk.........."],
    "smirk": ["k.................", "kk..............kk", ".kkkk.......kkkk..", "....kkkkkkkk......"],
    "yell": [
        ".kkkkkkkkkkkkkkkkkk.", "kwwwkwwwwwwwwwwkwwwk", "kwwwkwwwwwwwwwwkwwwk", "kdwkddddddddddddkwdk", "kddddddddddddddddddk", ".kddddttttttttddddk.",
        ".kdddtppppppppttddk.", "..kddtpppppppptddk..", "...kkdwwwwwwwwdkk...", ".....kkkkkkkkkk.....",
    ],
    "laugh": [
        "k..................k", "kkkkkkkkkkkkkkkkkkkk", ".kwwwwwwwwwwwwwwwwk.", ".kwwwwwwwwwwwwwwwwk.", ".kddddddddddddddddk.", "..kddddttttttddddk..", "...kddtppppptdddk...", "....kkkkkkkkkkkk....",
    ],
    "wail": ["......kkkkkkk.....", "...kkkddddddkkk...", "..kddddddddddddk..", "..kdddttttttdddk..", "...kddppppppddk...", "....kkkkkkkkkk...."],
}


@dataclass(frozen=True)
class Pose:
    """왕의 자세. 엉덩이와 두 발, 탈은 칸의 좌표이고 머리는 몸통의 좌표다"""

    hip: Pt
    tilt: float
    head: Pt
    nod: float
    knees: tuple[Pt, Pt]
    feet: tuple[Pt, Pt]
    hand: Pt
    turn: float
    elbow: Pt
    free: tuple[Pt, Pt]
    eyes: str = "tease"
    mouth: str = "tongue"
    behind: bool = False  # 탈을 등 뒤로 뺐다


def grain(a: Rig, m: np.ndarray, lines: Sequence[Sequence[Pt]]) -> None:
    """나뭇결"""
    for ln in lines:
        g = a.wedge(ln, 0.5, 0.5) & m
        a.tone(g, TIMBER, -1)


def finger(a: Rig, pts: Sequence[Pt], r: float) -> None:
    """나무 손가락. 마디마다 홈이 있고 끝에 붉은 칠을 했다"""
    rr = [r, r, r * 0.88]
    m = part(a, pts, rr, TIMBER, 0.05)
    run, _, _ = flow(a, pts)
    ln = math.hypot(pts[-1][0] - pts[0][0], pts[-1][1] - pts[0][1])
    k = run / ln
    a.fill(m & (np.abs(k - 0.5) * ln < 0.7), DIRT[1])
    tip = m & (k > 0.84)
    a.swap(tip, TIMBER, [RED[0], RED[1], RED[2], RED[3], SKIN[2]])
    a.fill(m & (np.abs(k - 0.83) * ln < 0.6), INK)


def roll(a: Rig, x: float, y0: float, y1: float, r: float) -> None:
    """말아 쥔 손가락 하나"""
    m = part(a, [(x, y0), (x, y1)], [r, r * 0.94], TIMBER, 0.05)
    a.line([(x - r, (y0 + y1) / 2 - 0.4), (x + r, (y0 + y1) / 2 - 0.4)], DIRT[1], m)


def cuff(a: Rig, w: float, y: float) -> None:
    """탈의 손목. 색동을 두른 나무 테"""
    m = slab(a, [(-w, y - 5), (w, y - 5), (w + 2.4, y + 5), (-w - 2.4, y + 5)], TIMBER, 6, False)
    rainbow(a, [(-w - 3, y + 0.6), (0, y + 1.8), (w + 3, y + 0.6)], 2.8, 4.6, 0, clip=m)


def taegeuk(a: Rig, x: float, y: float, r: float) -> None:
    """손바닥에 그린 삼태극"""
    x0, y0 = a.at(x, y)
    dx, dy = a.xx - x0, a.yy - y0
    d = np.hypot(dx, dy)
    t = np.arctan2(dy, dx) - a.ang + d / r * 1.9
    k = np.floor(t / (2 * math.pi) * 3).astype(int) % 3
    a.fill(d <= r + 1, INK)
    for i, c in enumerate((RED[2], BLUE[3], BRASS[3])):
        a.fill((d <= r) & (k == i), c)


def giant(a: Rig, x: float, y: float, rot: float, kind: str) -> None:
    """커다란 나무 손 탈. 손가락이 위를 보고 (x, y)가 손바닥 한가운데다.
    kind는 rock, scissors, paper"""
    a.push(rot, (0, 0), (x, y))
    cuff(a, 11, 20)
    if kind == "paper":
        finger(a, [(-11, -8), (-17, -20), (-21, -30)], 4.8)
        finger(a, [(12, 5), (22, -1), (28, -12)], 5.6)
        finger(a, [(11.6, -9), (15.6, -23), (18, -35)], 5.2)
        finger(a, [(-3.6, -11), (-6, -26), (-7.6, -39)], 5.2)
        finger(a, [(4, -11), (5, -28), (5.6, -42)], 5.4)
        m = slab(a, [(-16, -11), (-6, -14), (6, -14), (16, -11), (18, 2), (13, 16), (0, 18), (-13, 16), (-17, 4)], TIMBER, 11)
        grain(a, m, [[(-13, -6), (-11, 6), (-7, 14)], [(12, -7), (12, 4), (8, 14)]])
        taegeuk(a, 0, 1.6, 7.6)
    elif kind == "scissors":
        finger(a, [(-4, -8), (-11, -25), (-17, -41)], 5.8)
        finger(a, [(9, -8), (17, -24), (24, -39)], 5.8)
        m = slab(a, [(-16, -8), (-4, -13), (8, -13), (16, -9), (18, 2), (13, 16), (0, 18), (-13, 16), (-17, 4)], TIMBER, 11)
        grain(a, m, [[(-13, 6), (-10, 12), (-7, 16)], [(13, -4), (13, 6), (9, 14)]])
        roll(a, -13, -5, 5, 5.2)
        roll(a, -3, -4, 6, 5.4)
        part(a, [(16, 5), (8, 6), (-3, 3), (-11, 1)], [6, 5.6, 5, 4.4], TIMBER, 0.08)
        nail = a.wedge([(-13, -1), (-9, -1.4)], 2, 2)
        a.fill(nail & a._alpha(), RED[2])
    else:
        m = slab(a, [(-20, -4), (20, -6), (21, 4), (14, 17), (0, 19), (-14, 17), (-21, 4)], TIMBER, 11)
        grain(a, m, [[(-14, 10), (-9, 16)], [(16, 6), (10, 15)]])
        for i, u in enumerate((-16.4, -5.6, 5.6, 16.4)):
            # 마디 홈이 가운데 있으면 짧게 편 손가락으로 보인다. 홈을 올리고 말려 든 끝마디는 그늘에 묻는다.
            # 끝마디까지 붉게 칠하면 잇몸으로 보인다
            y = -14 + (1.6 if i in (0, 3) else 0)
            m = part(a, [(u, y), (u, 3)], [6.4, 6], TIMBER, 0.05)
            a.line([(u - 7, y + 1.6), (u + 7, y + 1.6)], DIRT[1], m)
            a.tone(m & a.poly_mask([(u - 9, 0), (u + 9, 0), (u + 9, 14), (u - 9, 14)]), TIMBER, -2)
            a.line([(u - 7, 0), (u + 7, 0)], INK, m)
        part(a, [(20, 8), (12, 11), (0, 10), (-9, 8)], [6.8, 6.6, 6, 5.2], TIMBER, 0.08)
        a.fill(a.wedge([(-12, 6), (-7, 5.4)], 2.4, 2.4) & a._alpha(), RED[2])
        a.line([(3, 5), (4, 9), (3, 14)], DIRT[1])
    a.pop()


def limb_fur(a: Rig, pts: Sequence[Pt], rr: Sequence[float]) -> np.ndarray:
    """금빛 털이 난 팔. 결은 팔의 길이를 따라 눕는다"""
    m = part(a, pts, rr, FUR, 0.02)
    run, side, _ = flow(a, pts)
    r = max(rr)
    lane = np.floor((side + r) / 3.4)
    g = m & (((run + lane * 4.6) % 9) < 3) & (np.abs((side + r) % 3.4) < 1)
    a.tone(g, FUR, -1)
    return m


def fist(a: Rig, x: float, y: float, r: float = 6.6, rot: float = 0) -> None:
    """맨손. 살빛 손등에 손가락 마디 셋"""
    a.push(rot, (0, 0), (x, y))
    m = blob(a, 0, 0, r, r * 0.92, SOLE, bias=0.06)
    for k in (-0.44, 0.02, 0.46):
        a.line([(-r, r * k), (-r * 0.36, r * k)], SKIN[0], m)
    a.pop()


def foot(a: Rig, x: float, y: float) -> None:
    """엄지가 벌어진 원숭이 발"""
    part(a, [(x + 6, y - 2.6), (x + 1, y - 7), (x - 3, y - 8)], [3.4, 3, 2.6], SOLE, 0.1)
    m = slab(a, [(x + 9, y - 7), (x + 10, y), (x - 12, y), (x - 14, y - 4), (x - 8, y - 7)], SOLE, 5, True, 0.08)
    for k in (-10, -6.4, -2.8):
        a.line([(x + k, y - 4), (x + k - 0.6, y)], SKIN[0], m)


def shank(a: Rig, hip: Pt, knee: Pt, sole: Pt, far: bool) -> None:
    """흰 바지에 푸른 행전을 찼다"""
    foot(a, *sole)
    ramp = PANTS[:4] if far else PANTS
    ank = (sole[0] + 3, sole[1] - 9)
    m = part(a, [knee, ank], [8.4, 5.4], [BLUE[1], BLUE[2], BLUE[3]] if far else [BLUE[1], BLUE[2], BLUE[3], BLUE[4]])
    run, _, _ = flow(a, [knee, ank])
    a.tone(m & (run % 5 < 1.2), BLUE, -1)
    t = part(a, [hip, ((hip[0] + knee[0]) / 2, (hip[1] + knee[1]) / 2 - 2), knee], [12, 12.6, 9.6], ramp, 0.04)
    a.fold([hip, ((hip[0] + knee[0]) / 2, (hip[1] + knee[1]) / 2 + 3), (knee[0], knee[1] + 3)], t, ramp, 1.2)


def hat(a: Rig, x: float, y: float, rot: float = 0) -> Pt:
    """상모를 단 벙거지. 끈이 매이는 자리를 돌려준다"""
    a.push(rot, (0, 0), (x, y))
    a.ell(0, 0, 25, 6, [HAIR[0], HAIR[1], HAIR[2]], sep=INK, full=True)
    a.line([(-23, 1.6), (-12, 4), (0, 5), (12, 4), (23, 1.6)], RED[2])
    m = slab(a, [(-14, 0), (-13, -8), (-7, -12.6), (5, -13), (12, -8.6), (14, 0), (0, 3)], [HAIR[0], HAIR[1], HAIR[2], HAIR[3]], 8, True, 0.06)
    rainbow(a, [(-15, -2), (0, 1), (15, -2)], 2, 4, 0, clip=m)
    # 꼭대기의 물렛돌. 이 위에서 끈이 돈다
    blob(a, -1, -14, 3.6, 2.4, GOLD[1:], bias=0.2)
    part(a, [(-1, -15.4), (-2.4, -18.4)], [1.4, 1.4], GOLD[1:])
    tip = a.at(-2.4, -19)
    a.pop()
    return tip


def streamer(a: Rig, pts: Sequence[Pt], w: float = 2.7, ph: float = 0, sep: str | None = None) -> None:
    """상모의 긴 끈. 납작한 종이띠라 돌면서 앞뒤가 번갈아 보이고, 뒤집히는 자리마다 가늘어진다"""
    run, side, ahead = flow(a, pts)
    turn = (run + ph) / 11
    thin = w * (0.42 + 0.58 * np.abs(np.cos(turn)))
    m = (np.abs(side) <= thin) & (np.abs(ahead) < 1.1)
    a._sep(m, sep, True)
    back = np.cos(turn) < 0
    k = np.where(back, 1, 3)
    k = np.where(side < -thin * 0.36, np.where(back, 0, 2), k)
    a._put(m, k, [IV[1], IV[2], IV[3], WHITE])


def king_head(a: Rig, x: float, y: float, rot: float, eyes: str, mouth: str, cap: float = 0, loose: Pt = (0, 0)) -> Pt:
    """왕의 머리. loose는 벙거지가 벗겨져 뜬 거리. 상모 끈이 매이는 자리를 돌려준다"""
    a.push(rot, (0, 0), (x, y))
    for ex, ey, r in ((-20, -1, 6.4), (23, 0, 8.6)):
        blob(a, ex, ey, r, r + 1, FUR)
        a.ell(ex - 0.4, ey + 0.6, r - 2.8, r - 1.8, [RED[2], RED[3]], sep=FUR[0])
    # 볼털이 양옆으로 삐친 넓적한 머리
    pts = [
        (-15, -17), (0, -21), (15, -17), (22, -7), (21, 1), (27, 7), (21, 8), (24, 14), (17, 14), (17, 20), (8, 21), (-4, 22),
        (-14, 19), (-15, 14), (-22, 14), (-19, 8), (-23, 4), (-19, 0), (-20, -8),
    ]
    m = slab(a, pts, FUR, 12, False, 0.08)
    for ln in ([(17, 0), (20, 6)], [(14, 8), (19, 11)], [(11, 14), (14, 18)], [(-17, 5), (-19, 9)], [(-14, 12), (-17, 13)]):
        a.tone(a.wedge(ln, 0.9) & m, FUR, -1)
    # 붉은 얼굴은 하트 모양으로 파인다
    f = np.zeros_like(m)
    for cx, cy, rx, ry in ((-9.6, -5, 9, 9), (5.6, -5, 10, 9.4), (-3, 6, 15, 11)):
        x0, y0 = a.at(cx, cy)
        f |= np.hypot((a.xx - x0) / rx, (a.yy - y0) / ry) <= 1
    a.puff(f, MASK, 10, sep=RED[0], full=True, bias=0.18)
    # 크게 벌린 입은 턱이 머리 아래로 빠진다
    wide = mouth in ("yell", "laugh")
    a.ell(-5, 13 if wide else 10.4, 15.6, 12.4 if wide else 9.6, MUZZLE, sep=RED[0], full=True, bias=0.12)
    for u in (-8.6, -3.4):
        look(a, u, 4.4, ["kk", ".k"] if u < -5 else ["kk", "k."], EYE)
    a.tone(a.wedge([(-6, -3), (-6, 0)], 1.4) & f, MASK, 1)
    # 머리 꼭대기의 짧은 털. 벙거지가 벗겨지면 드러난다
    if loose != (0, 0):
        for q in ([(-6, -18), (-9, -23), (-7, -27)], [(0, -19), (0, -25), (4, -29)], [(6, -18), (10, -22), (14, -24)]):
            part(a, q, [3, 2.2, 0.8], FUR, 0.1)
    # 눈썹은 금빛 털 뭉치다
    lift = {"keen": 2, "ouch": 3, "shut": -1}.get(eyes, 0)
    near = 3 if eyes == "tease" else 0
    a.limb([(-4, -9 + lift), (-10, -12 + lift * 0.2), (-17, -10.6)], [1.6, 2, 0.8], FUR[1:], sep=INK, full=True)
    a.limb([(1, -9 + lift - near * 0.6), (8, -12.6 + lift * 0.2 - near), (15.6, -10.4 - near * 0.6)], [1.7, 2.2, 0.8], FUR[1:], sep=INK, full=True)
    far, close = LOOK[eyes]
    look(a, -11, -4.4, far, EYE)
    look(a, 5, -4.4, close, EYE)
    look(a, -5, 15 if wide else 10.8 + (len(GRIN[mouth]) - 4) * 0.4, GRIN[mouth], EYE)
    tip = hat(a, 0.6 + loose[0], -17.4 + loose[1], cap)
    a.pop()
    return tip


def torso(a: Rig, p: Pose, puff_: float = 0) -> None:
    """(0, 0)이 엉덩이 가운데. 어깨가 넓은 역삼각형에 붉은 더그레"""
    k = puff_
    # 허리 뒤에 꽂은 접시와 부채
    for x, y, r in ((21, -13, 9), (27, -4, 8)):
        m = blob(a, x, y, r, r, [NIGHT[4], STEEL[3], STEEL[4], WHITE], bias=0.1)
        x0, y0 = a.at(x, y)
        d = np.hypot(a.xx - x0, a.yy - y0)
        a.fill(m & (np.abs(d - r + 2.4) < 0.6), BLUE[2])
        a.fill(m & (d < 2.4), BLUE[3])
    fan(a, (17, 0), (4, -44), 21)
    # 자락은 앞뒤로 갈라진다
    for q in ([(-17, -4), (-4, -4), (-5, 12), (-13, 17), (-24, 13)], [(3, -4), (17, -4), (24, 12), (13, 17), (4, 12)]):
        m = slab(a, q, VEST, 8, False)
        a.fold([(q[0][0] * 0.5 + q[1][0] * 0.5, -2), (q[3][0], 16)], m, VEST, 1.2)
        a.line([(p_[0], p_[1] - 1.4) for p_ in q[2:]], BRASS[2], m)
    b = slab(a, [
        (-8, -48 - k), (8, -48 - k), (22, -45 - k), (28, -36 - k * 0.6), (23, -20), (17, -5), (18, 1), (-18, 1), (-17, -5), (-23, -20), (-28, -36 - k * 0.6), (-22, -45 - k),
    ], VEST, 15, True, 0.08)
    # 흰 적삼 깃 사이의 금빛 가슴털
    chest = b & a.poly_mask([(-9, -52), (9, -52), (0, -28 - k * 0.5)])
    a.fill(chest, FUR[2])
    a.fill(chest & a.poly_mask([(-9, -52), (0, -52), (0, -28)]), FUR[3])
    tape(a, [(-10, -50 - k), (-5, -38), (1, -27)], 1.9, LINEN, clip=b)
    tape(a, [(10, -50 - k), (6, -39), (-1, -27)], 1.9, LINEN, clip=b)
    # 어깨에서 허리로 엇걸어 맨 두 띠
    sash(a, [(-21, -46 - k), (-6, -26), (14, -7)], 3, [BLUE[1], BLUE[2], BLUE[3], BLUE[4]], b)
    # 누런 띠는 금빛 팔과 한 덩이로 뭉친다
    sash(a, [(22, -46 - k), (6, -26), (-15, -7)], 3, [TEAL[0], TEAL[1], TEAL[2], TEAL[3]], b)
    rainbow(a, [(-20, -5), (0, -1.6), (20, -5)], 4, 5.4, 2, clip=b | (a.yy < 0))


def sash(a: Rig, pts: Sequence[Pt], w: float, ramp: Ramp, clip: np.ndarray) -> None:
    tape(a, pts, w, ramp, clip=clip)


def fan(a: Rig, at: Pt, spread: tuple[float, float], r: float) -> None:
    """허리에 꽂은 접부채"""
    n = 7
    d0, d1 = spread
    x, y = at
    m = slab(a, [at, *[polar(at, d0 + (d1 - d0) * i / n, r) for i in range(n + 1)]], [IV[2], IV[3], WHITE], 6, False, 0.1)
    for i in range(1, n):
        a.line([at, polar(at, d0 + (d1 - d0) * i / n, r)], IV[1], m)
    x0, y0 = a.at(x, y)
    d = np.hypot(a.xx - x0, a.yy - y0)
    a.fill(m & (np.abs(d - r * 0.74) < 1.6), RED[2])
    a.fill(m & (d < r * 0.4), LACQ[3])


def king_tail(a: Rig, pts: Sequence[Pt]) -> None:
    limb_fur(a, pts, [4.4, *[4] * (len(pts) - 2), 3.4])


POSES: dict[tuple[int, str], Pose] = {}
KINDS = ("rock", "scissors", "paper")


def fill_poses() -> None:
    # 바위: 잔뜩 웅크리고 주먹을 앞에 세운다
    rock = dict(hip=(98, 119), tilt=-10, head=(-8, -52), nod=6, knees=((72, 113), (128, 112)), feet=((68, 140), (132, 140)))
    POSES[0, "idle"] = Pose(**rock, hand=(33, 96), turn=-4, elbow=(58, 121), free=((136, 90), (130, 108)))
    POSES[0, "breathe"] = Pose(**{**rock, "hip": (98, 121), "nod": 2}, hand=(33, 101), turn=2, elbow=(58, 125), free=((137, 93), (130, 109)), eyes="shut", mouth="smirk")
    POSES[0, "ready"] = Pose(
        hip=(92, 118), tilt=8, head=(-14, -50), nod=-6, knees=((68, 114), (118, 112)), feet=((60, 140), (122, 140)),
        hand=(128, 46), turn=22, elbow=(125, 77), free=((50, 90), (36, 82)), eyes="keen", mouth="smirk", behind=True)
    POSES[0, "strike"] = Pose(
        hip=(106, 108), tilt=-32, head=(-8, -56), nod=12, knees=((86, 114), (128, 112)), feet=((82, 140), (138, 140)),
        hand=(32, 116), turn=-168, elbow=(46, 74), free=((114, 60), (130, 48)), eyes="keen", mouth="yell")
    POSES[0, "cast"] = Pose(**{**rock, "hip": (96, 118), "tilt": 2, "nod": -8}, hand=(32, 104), turn=-10, elbow=(58, 124), free=((134, 86), (146, 72)), eyes="glee", mouth="laugh")
    POSES[0, "hurt"] = Pose(
        hip=(100, 118), tilt=14, head=(-2, -52), nod=8, knees=((76, 116), (126, 114)), feet=((66, 140), (132, 140)),
        hand=(34, 104), turn=-26, elbow=(62, 118), free=((138, 88), (148, 72)), eyes="ouch", mouth="wail")
    # 가위: 몸을 비스듬히 내밀고 두 손가락을 찌를 듯 겨눈다
    cut = dict(hip=(108, 106), tilt=-19, head=(-4, -60), nod=10, knees=((90, 116), (122, 114)), feet=((78, 140), (132, 140)))
    POSES[1, "idle"] = Pose(**cut, hand=(44, 76), turn=-41, elbow=(71, 101), free=((134, 82), (124, 100)))
    POSES[1, "breathe"] = Pose(**{**cut, "nod": 5}, hand=(42, 80), turn=-32, elbow=(69, 106), free=((135, 86), (124, 102)), eyes="shut", mouth="smirk")
    POSES[1, "ready"] = Pose(
        hip=(92, 110), tilt=6, head=(-14, -56), nod=-6, knees=((72, 114), (116, 114)), feet=((62, 140), (118, 140)),
        hand=(127, 52), turn=2, elbow=(127, 80), free=((52, 82), (36, 78)), eyes="keen", mouth="smirk", behind=True)
    POSES[1, "strike"] = Pose(
        hip=(110, 106), tilt=-32, head=(-4, -60), nod=14, knees=((88, 112), (132, 112)), feet=((82, 140), (142, 140)),
        hand=(48, 104), turn=-94, elbow=(72, 92), free=((118, 58), (134, 50)), eyes="keen", mouth="yell")
    POSES[1, "cast"] = Pose(**{**cut, "hip": (102, 106), "tilt": -8, "nod": -4}, hand=(34, 88), turn=-24, elbow=(62, 108), free=((138, 76), (148, 62)), eyes="glee", mouth="laugh")
    POSES[1, "hurt"] = Pose(
        hip=(104, 108), tilt=10, head=(-2, -58), nod=8, knees=((84, 116), (124, 114)), feet=((74, 140), (130, 140)),
        hand=(47, 94), turn=-56, elbow=(72, 108), free=((142, 80), (150, 66)), eyes="ouch", mouth="wail")
    # 보: 가슴을 펴고 손바닥을 높이 든다
    lay = dict(hip=(98, 104), tilt=6, head=(-2, -60), nod=-6, knees=((86, 116), (112, 116)), feet=((82, 140), (114, 140)))
    POSES[2, "idle"] = Pose(**lay, hand=(34, 58), turn=-8, elbow=(56, 90), free=((136, 76), (124, 96)))
    POSES[2, "breathe"] = Pose(**{**lay, "hip": (98, 103), "nod": -9}, hand=(33, 62), turn=-14, elbow=(56, 94), free=((137, 78), (124, 96)), eyes="shut", mouth="smirk")
    POSES[2, "ready"] = Pose(
        hip=(90, 104), tilt=10, head=(-14, -58), nod=-10, knees=((74, 116), (110, 116)), feet=((66, 140), (114, 140)),
        hand=(126, 50), turn=10, elbow=(124, 78), free=((52, 76), (36, 72)), eyes="keen", mouth="smirk", behind=True)
    POSES[2, "strike"] = Pose(
        hip=(108, 104), tilt=-30, head=(-6, -60), nod=12, knees=((86, 114), (130, 112)), feet=((82, 140), (140, 140)),
        hand=(47, 108), turn=-80, elbow=(70, 86), free=((116, 56), (132, 46)), eyes="keen", mouth="yell")
    POSES[2, "cast"] = Pose(**{**lay, "tilt": 0, "nod": -10}, hand=(32, 80), turn=-14, elbow=(58, 102), free=((138, 72), (150, 60)), eyes="glee", mouth="laugh")
    POSES[2, "hurt"] = Pose(
        hip=(102, 106), tilt=16, head=(-2, -58), nod=8, knees=((86, 116), (118, 116)), feet=((78, 140), (124, 140)),
        hand=(38, 84), turn=-28, elbow=(66, 100), free=((144, 76), (150, 60)), eyes="ouch", mouth="wail")


fill_poses()


def rpsmonkey(row: int, name: str) -> Rig:
    a = Rig(KW, KH)
    p = POSES[row, name]
    kind = KINDS[row]
    br = 1.6 if name == "breathe" else 0
    hx, hy = p.hip

    def body(q: Pt) -> Pt:
        return turn2(q, p.tilt, p.hip)

    fs, ns = body((-24, -39)), body((25, -38))

    def big_arm() -> None:
        c = turn2((0, 24), p.turn, p.hand)
        # 등 뒤로 뺀 팔은 짧게 겹쳐 보이므로 곧게 긋는다. 굽히면 팔꿈치만 혹처럼 삐져나온다
        mid = ((ns[0] + c[0]) / 2, (ns[1] + c[1]) / 2) if p.behind else p.elbow
        limb_fur(a, [ns if p.behind else fs, mid, c], [8.4, 7.6, 7])
        giant(a, *p.hand, p.turn, kind)

    def head(b: Rig) -> Pt:
        b.push(p.tilt, (0, 0), p.hip)
        tip = king_head(b, *p.head, p.nod, p.eyes, p.mouth, 14 if name == "hurt" else 0, (9, -4) if name == "hurt" else (0, 0))
        b.pop()
        return tip

    if name == "cast":
        # 끈이 온몸을 두르는 큰 원을 그린다. 원은 머리에서 시작하므로 끈이 매이는 자리를 먼저 잰다
        x, y = head(Rig(KW, KH))
        cx, cy = 82.0, 72.0
        t0, r0 = math.degrees(math.atan2(cy - y, x - cx)), math.hypot(x - cx, y - cy)
        streamer(a, [polar((cx, cy), t0 - k * 21, r0 + (65 - r0) * min(1, k / 3)) for k in range(16)], 3.4)
    sway = {"breathe": 5, "ready": -4, "strike": 8, "cast": -6, "hurt": 6}.get(name, 0)
    king_tail(a, [(hx + 10, hy + 4), (hx + 28, hy + 12), (hx + 42, hy + 2), (min(151, hx + 48), hy - 16 + sway), (min(147, hx + 38 + sway * 0.4), hy - 24 + sway), (hx + 34, hy - 14 + sway)])
    if p.behind:
        big_arm()
    shank(a, (hx + 9, hy), p.knees[1], p.feet[1], True)
    shank(a, (hx - 8, hy), p.knees[0], p.feet[0], False)
    a.push(p.tilt, (0, 0), p.hip)
    torso(a, p, br)
    a.pop()
    if p.behind:
        limb_fur(a, [fs, *p.free], [8.4, 7.4, 6.4])
        fist(a, *p.free[1])
    else:
        limb_fur(a, [ns, *p.free], [8.4, 7.4, 6.4])
        fist(a, *p.free[1])
        big_arm()
    x, y = head(a)
    plug(a, 5)
    a = finish(a, KFOOT)
    tails: dict[str, list[Pt]] = {
        "idle": [(x, y), (x + 14, y - 4), (x + 34, y - 2), (x + 48, y + 12), (x + 44, y + 28), (x + 52, y + 42), (x + 48, y + 54)],
        "breathe": [(x, y), (x + 12, y - 5), (x + 30, y - 6), (x + 45, y + 4), (x + 47, y + 20), (x + 38, y + 34), (x + 44, y + 48)],
        "ready": [(x, y), (x - 12, y - 4), (x - 32, y + 1), (x - 46, y + 15), (x - 42, y + 31), (x - 54, y + 42)],
        "strike": [(x, y), (x + 14, y - 9), (x + 36, y - 8), (x + 56, y + 3), (x + 74, y + 2), (x + 88, y - 9)],
        "hurt": [(x, y), (x - 8, y - 5), (x - 20, y - 2), (x - 29, y + 9), (x - 40, y + 8), (x - 47, y - 2), (x - 58, y + 1)],
    }
    if name in tails:
        q = [(min(154, max(5, u)), max(5, v)) for u, v in tails[name]]
        over(a, lambda c: streamer(c, q))
    if name == "strike":
        streak(a, [[(24, 40), (13, 54), (7, 70)], [(32, 42), (22, 54), (15, 70)], [(40, 46), (32, 55)]])
        if row == 0:
            streak(a, [[(4, 134), (9, 130)], [(2, 126), (6, 125)], [(66, 128), (70, 132)], [(64, 136), (71, 138)]], BRASS[3])
        else:
            streak(a, [[(3, 78), (7, 82)], [(10, 74), (12, 79)], [(4, 134), (8, 130)]], BRASS[3])
    elif name == "hurt":
        star(a, 12, 66 - row * 12, n=2)
        star(a, 24, 50 - row * 12)
        star(a, 50, 60 - row * 18)
    return a


COLS = [["idle", "breathe", "ready", "strike", "cast", "hurt"]] * 3 + [["idle", "breathe", "hurt"]]


def dropped(a: Rig, dy: float = 0) -> None:
    """내던진 탈. 손등을 위로 하고 엎어졌다. 빈 손목 구멍이 보여야 벗어 놓은 탈로 읽힌다"""
    for pts, r in (
        ([(40, 116), (24, 114), (13, 125)], 5), ([(38, 120), (18, 119), (8, 131)], 5.2), ([(40, 125), (22, 125), (13, 135)], 5.2), ([(46, 130), (32, 131), (25, 136)], 5),
    ):
        finger(a, [(x, y + dy) for x, y in pts], r)
    m = slab(a, [(30, 120 + dy), (36, 110 + dy), (50, 106 + dy), (62, 110 + dy), (66, 120 + dy), (65, 136), (52, 140), (36, 137)], TIMBER, 12)
    grain(a, m, [[(38, 116), (50, 111), (60, 114)], [(38, 122), (50, 117), (62, 120)], [(40, 130), (52, 126), (63, 128)]])
    part(a, [(50, 133), (42, 137), (33, 137)], [5.6, 5.2, 4.6], TIMBER, 0.05)
    # 손목의 색동 테와 속이 빈 구멍
    blob(a, 68, 124 + dy * 0.5, 7.4, 13, TIMBER)
    g = np.hypot((a.xx - 68) / 6.4, (a.yy - 124 - dy * 0.5) / 12)
    k = np.floor((np.arctan2(a.yy - 124, a.xx - 68) / math.pi + 1) * 5).astype(int) % len(DAN)
    for i, (lit, dim) in enumerate(DAN):
        a.fill((g <= 1) & (k == i), dim if i % 2 else lit)
    a.fill((g <= 0.68), INK)
    a.fill((g <= 0.58), DIRT[0])


def back_head(a: Rig, x: float, y: float, rot: float) -> Pt:
    """뒤통수. 부은 볼과 삐죽 나온 입만 왼쪽으로 조금 보인다"""
    a.push(rot, (0, 0), (x, y))
    blob(a, -19, 8, 8, 7, MUZZLE, bias=0.1)
    a.line([(-26, 9), (-22, 8.4)], INK)
    for ex, r in ((-20, 6.6), (21, 7.6)):
        blob(a, ex, -2, r, r + 1, FUR)
    m = slab(a, [(-14, -18), (0, -21), (14, -18), (21, -8), (21, 2), (26, 8), (20, 9), (22, 15), (14, 16), (12, 21), (2, 23), (-9, 21), (-12, 16), (-19, 15), (-17, 9), (-23, 7), (-20, 1), (-20, -8)], FUR, 13, False, 0.08)
    # 정수리에서 퍼지는 가마
    for g in range(0, 360, 45):
        q = [polar((1, -1), g + i * 24, 3 + i * 3.4) for i in range(4)]
        a.tone(a.wedge(q, 0.9, 0.5) & m, FUR, -1)
    a.tone(a.wedge([(0, -2), (2, -1), (1, 1)], 0.8) & m, FUR, -2)
    tip = hat(a, 0, -17, 0)
    a.pop()
    return tip


def sulk(name: str) -> Rig:
    """져서 삐쳤다. 탈을 내던지고 돌아앉았다"""
    a = Rig(KW, KH)
    b = 2 if name == "breathe" else 0
    hurt = name == "hurt"
    king_tail(a, [(112, 132), (132, 135), (147, 130), (151, 119 - b * 2), (144, 111 - b * 2), (137, 115 - b)] if not hurt else [(112, 132), (132, 134), (142, 122), (138, 108), (146, 96), (152, 88)])
    # ---- 한쪽 무릎을 세우고 앉았다. 흰 무릎만 옆으로 나오면 자루로 보이므로 행전과 발까지 보인다
    shank(a, (112, 128), (133, 119), (138, 140), True)
    # ---- 등
    top = 80 + b
    if not hurt:
        limb_fur(a, [(80, top + 8), (69, 104 + b), (74, 121)], [8.4, 7.2, 6.4])
    # 바닥에 깔린 더그레 자락. 둘로 가르면 바지 입고 선 것으로 보인다
    m = slab(a, [(80, 117), (121, 117), (126, 129), (133, 140), (68, 140), (75, 129)], VEST, 10, False)
    for u, v in ((88, 78), (100, 97), (113, 123)):
        a.fold([(u, 120), ((u + v) / 2, 130), (v, 140)], m, VEST, 1.4)
    a.line([(69, 138), (132, 138)], BRASS[2], m)
    m = blob(a, 125, 110, 9, 9, [NIGHT[4], STEEL[3], STEEL[4], WHITE], bias=0.1)
    d = np.hypot(a.xx - 125, a.yy - 110)
    a.fill(m & (np.abs(d - 6.6) < 0.6), BLUE[2])
    a.fill(m & (d < 2.4), BLUE[3])
    back = slab(a, [(90, top - 2), (112, top - 2), (124, top + 5), (128, top + 16), (124, 112), (119, 122), (82, 122), (77, 112), (73, top + 16), (78, top + 5)], VEST, 16, True, 0.06)
    a.line([(101, top), (101, 120)], RED[0], back)
    sash(a, [(80, top + 2), (100, top + 20), (119, 119)], 3, [BLUE[1], BLUE[2], BLUE[3], BLUE[4]], back)
    sash(a, [(122, top + 2), (100, top + 20), (82, 119)], 3, [TEAL[0], TEAL[1], TEAL[2], TEAL[3]], back)
    rainbow(a, [(78, 117), (100, 121), (123, 117)], 4, 5.4, 2, clip=back)
    dropped(a, -3 if hurt else 0)
    if hurt:
        # 화들짝 놀라 두 팔을 쳐들고 돌아본다
        limb_fur(a, [(80, top + 8), (66, 78), (60, 62)], [8.4, 7.2, 6.4])
        fist(a, 60, 60, rot=60)
        limb_fur(a, [(122, top + 8), (138, 82), (144, 66)], [8.4, 7.2, 6.4])
        fist(a, 144, 64, rot=120)
        x, y = king_head(a, 100, 58, 8, "ouch", "wail", 14, (8, -5))
        ribbon = [(x, y), (x - 8, y - 5), (x - 20, y - 2), (x - 29, y + 9), (x - 40, y + 8), (x - 47, y - 2), (x - 58, y + 1)]
    else:
        x, y = back_head(a, 98, 59 + b * 1.4, -5 + b * 1.5)
        # 상모 끈은 힘없이 앞으로 늘어진다. 등으로 내리면 긁는 손이 끈을 잡아당기는 것으로 보인다
        ribbon = [(x, y), (x - 14, y - 3), (x - 32, y + 7), (x - 37, y + 28), (x - 30, y + 48), (x - 36, y + 66), (x - 31, y + 80)]
    if hurt:
        plug(a, 5)
        a = finish(a, KFOOT)
        over(a, lambda c: streamer(c, ribbon))
        star(a, 72, 44, n=2)
        star(a, 40, 62)
        streak(a, [[(20, 100), (17, 95)], [(32, 98), (31, 92)], [(46, 96), (47, 90)]])
        return a
    streamer(a, ribbon, sep=INK)
    # 뒤통수를 긁는 손. 끈보다 앞에 와야 손이 보인다
    hx, hy = 109 - b * 1.5, 63 + b * 2.4
    limb_fur(a, [(122, top + 9), (142, 88 + b), (134, 70 + b * 1.4), (hx + 8, hy)], [8.4, 7.4, 6.8, 6])
    m = blob(a, hx + 1, hy, 6.4, 6, SOLE, bias=0.06)
    for i, k in enumerate((-5, -1.6, 1.8)):
        part(a, [(hx - 2, hy + k), (hx - 6, hy + k + 0.6), (hx - 7.4, hy + k + 3)], [1.9, 1.8, 1.4], SOLE, 0.1)
    plug(a, 5)
    a = finish(a, KFOOT)
    streak(a, [[(149, 72), (152, 68)], [(151, 79), (155, 77)]] if b else [[(146, 64), (148, 59)], [(151, 70), (155, 67)]])
    if b:
        # 삐쳐서 뿜는 콧김
        for px_, py_, r in ((49, 74, 4), (40, 71, 2.4)):
            over(a, lambda c, q=(px_, py_, r): c.ell(q[0], q[1], q[2], q[2] * 0.8, LINEN[1:]))
    return a


# ================================================================ 기운의 아이콘
def charm() -> Cv:
    """활짝 편 작은 나무 손 탈에 색동 끈. 24x24"""
    a = Rig(24, 24)
    # 손목에서 한 가닥만 길게 흘린다. 두 가닥을 벌리면 다리로 보인다
    rainbow(a, [(11, 19), (14, 21.2), (18.6, 20.8), (21, 18), (20.6, 15.4)], 1.2, 2.4)
    a.push(-6, (0, 0), (10.6, 11.4))
    tip = [RED[1], RED[2], RED[3]]
    for p, q in (((-3.6, -1), (-6.6, -5.4)), ((4.6, 2.4), (8, -1.4)), ((-1.2, -2), (-2.4, -8)), ((3.6, -1), (5.4, -7)), ((1.2, -2), (1.6, -9))):
        part(a, [p, q], [1.5, 1.4], TIMBER[1:4], 0.1)
        a.fill(np.hypot(a.xx - a.at(*q)[0], a.yy - a.at(*q)[1]) < 1.5, tip[1])
        a.px([(q[0] - 0.6, q[1] - 0.6)], tip[2])
    slab(a, [(-4.8, -1.6), (4.8, -1.6), (5.4, 2), (3.4, 6), (-3.4, 6), (-5.2, 2)], TIMBER[1:4], 4, True, 0.1)
    look(a, 0.4, 2, [".rrr.", "yrrrb", "yyrbb", "yybbb", ".ybb."], {"r": RED[2], "y": BRASS[3], "b": BLUE[3]})
    rainbow(a, [(-4, 7.6), (0, 8.2), (4, 7.6)], 1.5, 2)
    a.pop()
    return finish(a, 23).cv


# ================================================================ 저장
MOBS: dict[str, Callable[[int], Big]] = {"mockape": mockape, "discus": discus, "jegi": jegi, "stringdoll": stringdoll}


def flat(im: Image.Image, k: int, bg: str) -> Image.Image:
    cell = Image.new("RGBA", im.size, rgba(bg))
    cell.alpha_composite(im)
    return cell.resize((im.width * k, im.height * k), Image.Resampling.NEAREST)


def gallery(to: Path, small: Image.Image, big: Image.Image, icon: Image.Image) -> None:
    """밝은 바탕과 어두운 바탕, 1배, 검은 윤곽을 한 장에 모은다"""
    light, dark = "#606c3c", "#30281f"

    def black(im: Image.Image) -> Image.Image:
        px = np.array(im)
        px[px[:, :, 3] > 0] = rgba(INK)
        return Image.fromarray(px, "RGBA")

    to.mkdir(parents=True, exist_ok=True)
    page = Image.new("RGBA", (big.width * 2 + 20, small.height * 4 + big.height * 3 + 20), rgba(dark))
    page.paste(flat(small, 4, light), (0, 0))
    page.paste(flat(small, 3, dark), (small.width * 4 + 10, 0))
    x, y = small.width * 4 + 10, small.height * 3 + 10
    page.paste(flat(small, 1, light), (x, y))
    page.paste(flat(black(small), 1, light), (x + small.width + 10, y))
    x += small.width * 2 + 20
    page.paste(flat(icon, 8, light), (x, y))
    page.paste(flat(icon, 1, dark), (x + 200, y))
    page.paste(flat(icon, 1, light), (x + 200, y + 30))
    y = small.height * 4 + 10
    page.paste(flat(big, 2, dark), (0, y))
    page.paste(flat(big, 1, light), (0, y + big.height * 2 + 10))
    page.paste(flat(black(big), 1, light), (big.width, y + big.height * 2 + 10))
    page.convert("RGB").save(to / "all.png")
    for i in range(0, 4, 2):
        flat(small.crop((0, i * FH, small.width, (i + 2) * FH)), 7, light if i else dark).convert("RGB").save(to / f"mobs_{i}.png")
    for r, cols in enumerate(COLS):
        for s in range(0, len(cols), 3):
            flat(big.crop((s * KW, r * KH, (s + 3) * KW, r * KH + KH)), 4, dark if r % 2 else light).convert("RGB").save(to / f"king_{r}_{s}.png")


def inspect(name: str, cv: Cv, foot_: int, hang: tuple[int, int] = (0, 0), strings: bool = False) -> None:
    """반투명, 잘림, 바닥 높이를 본다. hang은 땅에서 뜨는 높이, strings는 위 끝까지 뻗는 줄이 있다는 뜻"""
    px = np.array(cv.im)
    assert set(np.unique(px[:, :, 3])) <= {0, 255}, f"{name}: 반투명 픽셀"
    edge = np.concatenate([px[0], px[-1], px[:, 0], px[:, -1]])
    cut = (edge[:, 3] > 0) & (edge != rgba(INK)).any(-1)
    if strings:
        cut &= (edge != rgba(PAPER[3])).any(-1)
    assert not cut.any(), f"{name}: 가장자리 잘림 {int(cut.sum())}px"
    y = int(np.nonzero((px == rgba(INK)).all(-1))[0].max())
    assert hang[0] <= foot_ - y <= hang[1], f"{name}: 아래 끝 y={y}, 바닥 {foot_}"


def main() -> None:
    mobs = {n: [draw(f).cv for f in range(5)] for n, draw in MOBS.items()}
    kings = [[(sulk(n) if r == 3 else rpsmonkey(r, n)).cv for n in cols] for r, cols in enumerate(COLS)]
    small, big, icon = sheet(list(mobs.values()), FW, FH), sheet(kings, KW, KH), charm().im
    # 검사에 걸린 칸도 눈으로 보아야 하므로 미리보기를 먼저 뽑는다
    if "--preview" in sys.argv:
        gallery(Path(sys.argv[sys.argv.index("--preview") + 1]), small, big, icon)
    for n, row in mobs.items():
        for f, cv in enumerate(row):
            hang = (8, 14) if n == "discus" and f < 4 else (0, 4) if f == 3 else (0, 0)
            inspect(f"{n} {f}", cv, FOOT, hang, n == "stringdoll")
    for r, cols in enumerate(COLS):
        for n, cv in zip(cols, kings[r]):
            inspect(f"rpsmonkey {r} {n}", cv, KFOOT)
    for im in (small, big, icon):
        assert not off_palette(im), f"팔레트 밖 색 {off_palette(im)}"
    top = int(np.nonzero(np.array(kings[0][0].im)[:, :, 3])[0].min())
    save(small, "mobs_trickfair.png", {"fw": FW, "fh": FH, "rows": list(mobs)})
    save(big, "boss_rpsmonkey.png", {
        "fw": KW, "fh": KH, "ox": KING_X, "oy": KFOOT + 1, "tall": KFOOT + 1 - top,
        "rows": [{c: i for i, c in enumerate(cols)} for cols in COLS],
    })


if __name__ == "__main__":
    main()
