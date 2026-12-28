"""홰치는 마당. 싸움닭, 오골계, 바람개비 닭, 꽹과리와 왕 외다리 닭.

실행: python3 tools/art/den_roostyard.py [--preview 폴더]
결과: public/assets/mobs_roostyard.png(48x48, 5칸 x 6줄), boss_dawncock.png(160x160, 6칸 x 4줄).
몹의 줄: 싸움닭, 그늘에 숨은 오골계, 불빛에 드러난 오골계, 앞줄을 보는 바람개비 닭, 뒷줄을 보는 바람개비 닭, 꽹과리. 왼쪽을 본다.
왕의 줄: 꼿꼿이 섬, 앞으로 기욺, 뒤로 기욺, 벌렁 넘어짐. charm()은 기운의 아이콘 24x24를 돌려준다.
"""
from __future__ import annotations

import math
import sys
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

from boss_kit import Big, finish, plug, polar
from den_yarnyard import blob, flat, inspect, look, over, part, slab, star, streak
from mob_kit import _L, WHITE, Pt, Ramp, along, paint, spline
from pix import INK, PAL, Cv, off_palette, rgba, save, sheet
from tiger_clocktiger import Rig

P = PAL
IV, BRASS, RED, BLUE, ROSE, SKIN = P["ivory"], P["brass"], P["red"], P["blue"], P["rose"], P["skin"]
FOX, HEAL, PUR, TEAL, HAIR, LEAF = P["fox"], P["heal"], P["purple"], P["teal"], P["hair"], P["leaf"]
PAPER, DIRT, LACQ, FF, FIRE = P["paper"], P["dirt"], P["lacquer"], P["foxfire"], P["fire"]
STEEL, NIGHT, ROCK = P["steel"], P["night"], P["rock"]
VOID, GLOW = P["void"], P["glow"][0]

FW = FH = 48
FOOT = 45

LINEN = [IV[1], IV[2], IV[3], WHITE]
BEAK = [BRASS[1], FOX[2], FIRE[3], BRASS[3]]
COMB = [RED[0], RED[1], RED[2], RED[3]]
SHANK = [BRASS[0], BRASS[1], BRASS[2], BRASS[3]]

EYE = {
    "k": INK, "w": WHITE, "r": RED[2], "d": RED[0], "t": ROSE[1], "p": ROSE[2], "y": BRASS[3], "o": BRASS[2],
    "b": BLUE[4], "s": STEEL[1], "v": PUR[3], "n": NIGHT[3], "i": IV[2], "g": BRASS[0], "f": FIRE[4],
}


def sweat(a: Big, x: int, y: int) -> None:
    """진땀 한 방울"""
    a.cv.grid(x, y, ["..k..", ".kbk.", ".kwk.", "kwbbk", "kwbbk", "kbbbk", ".kkk."], {"k": INK, "w": WHITE, "b": BLUE[4]})


# ================================================================ 싸움닭
GAME = [LACQ[0], RED[0], RED[1], RED[2]]
GAME_FAR = [LACQ[0], LACQ[0], RED[0], RED[1]]
HACKLE = [RED[1], RED[2], RED[3], FOX[3]]
SICKLE = [TEAL[0], TEAL[0], TEAL[1], TEAL[2]]
BARE = [SKIN[0], LACQ[4], SKIN[2], SKIN[3]]
BARE_FAR = [LACQ[1], SKIN[0], SKIN[1], SKIN[1]]
MUG = [ROSE[1], ROSE[1], ROSE[2], ROSE[2]]

COCK_FACE = {
    # 왼쪽이 먼 눈. 가까운 눈썹에 흉터가 지나간다
    "glare": ["k.......kk", "kkk..kkkkk", "wkk.wkkwwk", "wkk.wkkwwk", ".w...wwww."],
    "shut": ["..........", "kk......kk", ".kk..kkkk.", "..k.kkkk..", ".........."],
    "fury": ["kk.....kkk", "kkk..kkkkk", "wkkkkkkwwk", "wkkk.wkkwk", "wwk..wwww."],
    "ouch": ["kk....kk.", "..kk.k...", "kk....kk."],
}


def drumstick(a: Rig, hip: Pt, knee: Pt, foot: Pt, far: bool = False, toe: float = 180, fist: bool = False) -> None:
    """근육이 불거진 맨살 허벅지와 비늘 정강이, 발목의 무명 끈. toe는 발가락이 향하는 쪽"""
    sk, sh = (BARE_FAR, SHANK[:3]) if far else (BARE, SHANK)
    part(a, [knee, foot], [1.7, 1.5], sh)
    if fist:
        # 모아 찬 발. 발톱 셋이 앞으로 뻗는다
        for d in (26, 0, -26):
            part(a, [foot, polar(foot, toe + d, 3), polar(foot, toe + d * 0.5, 6)], [1.6, 1.4, 0.6], sh)
    else:
        for d, ln in ((0, 5.4), (-24, 5), (180, 3)):
            t = polar(foot, toe + d, ln)
            part(a, [foot, t], [1.3, 0.8], sh)
    m = part(a, [hip, ((hip[0] + knee[0]) / 2, (hip[1] + knee[1]) / 2), knee], [3.8, 4, 2.1], sk)
    dx, dy = knee[0] - hip[0], knee[1] - hip[1]
    a.line([(hip[0] + dx * 0.35 + 0.6, hip[1] + dy * 0.3), (hip[0] + dx * 0.8 + 0.6, hip[1] + dy * 0.8)], sk[0], m)
    # 끈이 굵으면 깁스로 보이고 긴 정강이가 묻힌다
    k = 0.6
    x, y = knee[0] + (foot[0] - knee[0]) * k, knee[1] + (foot[1] - knee[1]) * k
    part(a, [(x - 0.8, y), (x + 0.8, y)], [1.5, 1.5], [IV[1], IV[2]] if far else LINEN[1:])


def game_head(a: Rig, x: float, y: float, mood: str, wave: float = 0, gape: float = 0, bald: bool = False) -> None:
    """바짝 깎은 볏, 이마의 무명 끈. wave는 끈 끝이 나부끼는 높이"""
    for i, k in enumerate((0, 3.6)):
        part(a, [(x + 4.6, y - 2.6), (x + 9, y - 4 + wave * 0.5 + k * 0.5), (x + 14 - k, y - 2 + wave + k)], [0.9, 1.2, 0.7], LINEN[:3] if i else LINEN)
    # 뾰족한 데를 다 잘라 낸 뭉툭한 볏
    stub = a.shape([(x - 5, y - 2), (x - 4.6, y - 5), (x + 3.6, y - 5), (x + 4.4, y - 2)], False)
    for dx in (-3.4, 0, 3.2):
        stub |= along(a, [(x + dx, y - 4), (x + dx, y - 7)], [1.5, 1.4])[0]
    a.puff(stub, COMB[1:], 3, sep=INK, full=True, bias=0.4)
    blob(a, x, y + 0.4, 6, 6, MUG, bias=0.02)
    if gape:
        slab(a, [(x - 4, y + 1), (x - 11, y - 1 - gape * 0.4), (x - 5, y + 4)], BEAK, 3, False)
        a.poly([(x - 4, y + 2), (x - 9.5, y + 1), (x - 8, y + 2 + gape), (x - 3, y + 5)], RED[0])
        slab(a, [(x - 3, y + 4), (x - 8.6, y + 2.4 + gape), (x - 3, y + 6 + gape * 0.3)], BEAK, 3, False)
    else:
        slab(a, [(x - 3.6, y + 0.4), (x - 7.4, y + 0.8), (x - 10.4, y + 4.6), (x - 6, y + 4.6), (x - 3, y + 5)], BEAK, 3, False)
        a.line([(x - 8, y + 3.2), (x - 3, y + 3.6)], BRASS[0])
    part(a, [(x - 1, y + 6), (x - 0.6, y + 8.4)], [1.6, 1.8], COMB[1:])
    part(a, [(x - 5, y - 4), (x, y - 4.8), (x + 5, y - 3.6)], [1, 1, 1], LINEN[1:])
    look(a, x + 0.2, y + 0.6, COCK_FACE[mood], EYE)
    if mood != "ouch":
        # 가까운 눈썹을 끊고 볼까지 내려온 흉터
        a.stamp(x, y, [(3, -1), (3, 4), (4, 5)], GLOW)


def game_wing(a: Rig, pts: Sequence[Pt], far: bool = False) -> None:
    """접은 날개. 끝에 푸른 깃 셋이 겹친다"""
    (x0, y0), (x1, y1), (x2, y2) = pts
    for i, k in enumerate((2.6, 0.6, -1.4)):
        part(a, [(x1, y1), (x2 + k, y2 - abs(k) * 0.6)], [2, 0.9], SICKLE if i % 2 else SICKLE[1:])
    m = part(a, pts, [3.2, 3.2, 1.4], GAME_FAR if far else GAME, 0.14)
    a.line([(x1 - 2, y1 - 1), (x1 + 2, y1 + 0.6)], FOX[2], m)


def gamecock(f: int) -> Big:
    a = Rig(FW, FH)
    if f in (0, 1):
        b = 2 * f
        for t in ((40, 17 + b * 2), (42, 23 + b * 2), (39, 29 + b * 2)):
            part(a, [(31, 23 + b), ((31 + t[0]) / 2 + 1.6, t[1] - 4), t], [2, 2, 0.8], SICKLE)
        drumstick(a, (23, 25 + b), (19, 30 + b * 0.8), (17, 43), True)
        drumstick(a, (29, 25.6 + b), (33, 30.4 + b * 0.8), (28.4, 43))
        part(a, [(25.6, 20 + b), (29, 22.6 + b)], [5, 4.8], GAME)
        neck = part(a, [(25.6, 21 + b), (22, 15.4 + b * 1.2), (17, 11 + b * 1.4)], [5.2 + f, 3.4 + f, 3.2], HACKLE)
        for p, q in (((21, 13), (24, 20)), ((20, 15), (22, 22)), ((25, 17), (28, 24))):
            a.line([(p[0], p[1] + b), (q[0], q[1] + b)], RED[1], neck)
        game_wing(a, [(29, 19.4 + b), (32, 22 + b), (35.4, 27 + b)])
        game_head(a, 15.4, 12 + b * 1.4, "shut" if f else "glare", 5 * f)
    elif f == 2:
        # 목깃을 우산처럼 펴고 몸을 낮춘다
        for t in ((44, 18), (45, 25), (42, 31)):
            part(a, [(35, 30), (41, t[1] + 2), t], [2.4, 2.2, 0.8], SICKLE)
        drumstick(a, (26, 34), (21.6, 37.4), (17, 43), True)
        drumstick(a, (34, 34), (38, 37.4), (33.6, 43))
        part(a, [(25, 30), (34, 31)], [6, 6.4], GAME)
        game_wing(a, [(33, 27), (38, 29), (43, 36)])
        n = 15
        for i in [*range(0, n, 2), *range(1, n, 2)]:
            d = 360 * i / n + 12
            t = polar((18, 27), d, 14.4 if i % 2 else 13)
            part(a, [(18, 27), polar((18, 27), d, 8), t], [2, 2.8, 0.7], HACKLE if i % 2 else HACKLE[:3])
        game_head(a, 17.6, 28, "fury", -4)
    elif f == 3:
        # 두 발을 앞으로 모아 날아 찬다
        for t in ((46, 33), (44, 39), (38, 42.6)):
            part(a, [(33, 30), ((33 + t[0]) / 2 + 2, t[1] - 4), t], [2.6, 2.2, 0.8], SICKLE)
        for t in ((45, 4), (46.4, 10), (45, 16)):
            part(a, [(33, 21), (39, (21 + t[1]) / 2 - 2), t], [2.8, 2.6, 0.8], GAME_FAR if t[1] == 10 else GAME)
        drumstick(a, (26, 30), (17, 28.6), (9, 28), True, 178, True)
        part(a, [(29, 20), (31, 28)], [6.4, 6.6], GAME)
        drumstick(a, (28, 33), (18.6, 34), (9.6, 35), False, 182, True)
        neck = part(a, [(30, 22), (27.4, 16), (24, 11)], [6.4, 5, 4], HACKLE)
        a.line([(29, 13), (32, 21)], RED[1], neck)
        a.line([(26, 17), (28, 24)], RED[1], neck)
        game_head(a, 23, 11, "fury", -3, 3)
    else:
        # 깃이 빠져 목이 앙상하다
        for t in ((43, 31), (41, 37)):
            part(a, [(33, 31), (39, t[1] - 3), t], [2, 1.8, 0.8], SICKLE)
        drumstick(a, (26, 33), (20, 36), (19, 43), True)
        drumstick(a, (31, 34), (36, 37), (31, 43))
        part(a, [(27, 31), (31, 32)], [5.8, 5.4], GAME)
        game_wing(a, [(32, 30), (37, 27), (41, 21)])
        neck = part(a, [(27, 30), (21, 25), (21, 19), (24, 13)], [3, 2.1, 1.9, 1.9], [SKIN[1], SKIN[2], SKIN[3], GLOW])
        for x, y in ((21, 18), (22, 21), (21, 24), (24, 27), (23, 25)):
            a.px([(x, y)], ROSE[0])
        # 남은 깃 몇 가닥
        for t in ((22, 32), (28, 34), (33, 29)):
            part(a, [(28, 29), t], [1.9, 0.8], HACKLE)
        game_head(a, 23, 11.4, "ouch", 6, 2)
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(3, 13), (6, 16)], [(31, 12), (34, 9)], [(18, 9), (18, 6)]])
    elif f == 3:
        streak(a, [[(2, 22), (5, 24)], [(1, 40), (5, 39)], [(8, 20), (9, 23)]], BRASS[3])
        streak(a, [[(13, 41), (22, 41)], [(17, 43), (28, 43)]])
    elif f == 4:
        for x, y, s in ((9, 14, 1), (36, 10, -1), (8, 30, 1), (13, 22, -1)):
            # 뿌리는 가늘고 끝은 뾰족한 깃. 굵기가 고르면 소시지로 보인다
            over(a, lambda c, x=x, y=y, s=s: (
                c.limb([(x - 3 * s, y + 2.6), (x, y + 0.6), (x + 1.6 * s, y - 1.4), (x + 3 * s, y - 3)], [0.5, 1.7, 1.5, 0.4], HACKLE[1:3]),
                c.line([(x - 2 * s, y + 2), (x + s, y - 1)], FOX[3]),
            ))
        star(a, 5, 8)
    return a


# ================================================================ 오골계
DOWN = [VOID[1], PUR[0], PUR[1], PUR[2]]
WING = [PUR[0], PUR[1], PUR[2], PUR[3]]
DUSK = [NIGHT[0], NIGHT[1]]
SLATE = [NIGHT[2], NIGHT[3], NIGHT[4], NIGHT[4]]
NIB = [STEEL[1], STEEL[2], STEEL[3], STEEL[4]]

SILK_EYES = {
    # 어둠 속의 흰 눈 둘
    "wait": [".www....www.", "wwwww..wwwww", "wkkww..wkkww", "wkkww..wkkww", ".www....www."],
    "shut": ["............", "............", "wwwww..wwwww", ".www....www.", "............"],
    "thin": ["............", "ww........ww", "wwwww..wwwww", ".wkkw..wkkw.", "............"],
    "bite": ["ww........ww", "wwwww..wwwww", "wkkww..wkkww", ".www....www."],
    "round": [".wwww..wwww.", "wwwwwwwwwwww", "wwkkwwwwkkww", "wwkkwwwwkkww", "wwwwwwwwwwww", ".wwww..wwww."],
    # 드러난 뒤
    "bashful": ["...........", "www...wwwww", "w.ww.ww...w", "...........", "..........."],
    "both":[".ww....www.", "wwww..wwwww", "wkkw..wkkww", "wkkw..wkkww", ".ww....www."],
    # 어두운 낯에 먹선을 그으면 묻히므로 희게 긋는다
    "squeeze": ["ww......ww", ".www..www.", "...ww.ww..", ".www..www.", "ww......ww"],
}


def fluff(a: Rig, x: float, y: float, rx: float, ry: float, r: float, n: int, ph: float = 0) -> np.ndarray:
    """솜 뭉치의 윤곽. 타원 둘레에 작은 송이를 돌린다"""
    cx, cy = a.at(x, y)
    c, s = math.cos(a.ang), math.sin(a.ang)
    m = (((a.xx - cx) * c + (a.yy - cy) * s) / rx) ** 2 + (((a.yy - cy) * c - (a.xx - cx) * s) / ry) ** 2 <= 1
    for i in range(n):
        t = 2 * math.pi * (i + ph) / n
        px, py = a.at(x + math.cos(t) * rx * 0.94, y + math.sin(t) * ry * 0.94)
        m |= np.hypot(a.xx - px, a.yy - py) <= r
    return m


def down(a: Rig, m: np.ndarray, ramp: Ramp = DOWN, r: float = 7, bias: float = 0) -> np.ndarray:
    return a.puff(m, ramp, r, sep=INK, full=True, bias=bias)


def curls(a: Rig, m: np.ndarray, pts: Sequence[Pt], ramp: Ramp = DOWN) -> None:
    """솜털 결. 작은 갈고리 모양"""
    for x, y in pts:
        g = np.zeros_like(m)
        for i, j in ((-1, 0), (0, 1), (1, 1), (2, 0)):
            u, v = a.ip(x + i, y + j)
            if 0 <= u < a.w and 0 <= v < a.h:
                g[v, u] = True
        a.tone(g & m, ramp, 1)


def boots(a: Rig, x: float, far: bool = False, y: float = 39.6) -> None:
    """발등까지 덮은 털버선. 발가락 셋이 버선 앞으로 나온다"""
    for i in (1, -2, -5):
        part(a, [(x + i, y + 3), (x + i - 1.4, y + 3.8)], [1.3, 1.1], NIB[1:] if not far else NIB[:3])
    down(a, fluff(a, x + 0.6, y, 4.2, 2.8, 1.7, 8), DOWN[:3] if far else DOWN, 3, 0.05)


def silk_body(a: Rig, x: float, y: float, rx: float = 13, ry: float = 10, tail: float = 0) -> None:
    down(a, fluff(a, x + 12.5, y - 6 + tail, 4.6, 5.6, 2.4, 9), bias=0.02)
    m = down(a, fluff(a, x, y, rx, ry, 2.8, 15), bias=0.02)
    curls(a, m, [(x - 6, y + 5), (x - 1, y + 7), (x + 4, y + 3), (x + 8, y - 2), (x + 8, y + 5), (x - 9, y + 1)])


def silk_head(a: Rig, x: float, y: float, eyes: str, gape: float = 0, crest: float = 0, blush: bool = True) -> None:
    """솜 뭉치 볏, 파란 귓불, 잿빛 푸른 낯"""
    down(a, fluff(a, x + 1, y, 8.4, 7.6, 2.4, 12))
    blob(a, x - 1.4, y + 0.6, 6.8, 5.8, SLATE, bias=0.02)
    # 파란 귓불
    blob(a, x + 6.2, y + 3.8, 2, 2.6, [FF[0], FF[1], FF[2], FF[3]], bias=0.2)
    c = down(a, fluff(a, x + 0.6 - crest * 0.3, y - 7.4 - crest, 7, 3.4, 2.4, 9, 0.3), r=5, bias=0.06)
    curls(a, c, [(x - 3, y - 8 - crest), (x + 2, y - 9 - crest), (x + 4, y - 6 - crest)])
    # 뽕나무 열매 같은 작은 볏
    blob(a, x - 3.6, y - 5, 2.2, 1.6, [ROSE[0], ROSE[1]])
    if gape:
        a.poly([(x - 6, y + 1), (x - 11, y + 1), (x - 9, y + 4 + gape), (x - 4, y + 4)], RED[0], INK, True)
        slab(a, [(x - 4, y), (x - 9, y - 0.4), (x - 12, y + 2), (x - 5, y + 2.6)], BEAK, 3, False)
        slab(a, [(x - 4, y + 3.4), (x - 10, y + 4 + gape), (x - 4, y + 5.6)], BEAK, 3, False)
    else:
        # 어둠에서 튀어나오던 그 노란 부리다. 잿빛이면 낯에 묻힌다
        slab(a, [(x - 4.4, y + 1), (x - 8, y + 1.6), (x - 10.6, y + 4.6), (x - 5, y + 5)], BEAK, 3, False)
    if blush:
        a.stamp(x - 5, y + 5.4, [(6, -1), (7, -1), (6, 0), (7, 0)], ROSE[1])
    if eyes:
        look(a, x - 1.2, y - 1, SILK_EYES[eyes], EYE)


def lamplight(a: Big) -> None:
    """왼쪽 위에서 비쳐 든 등불. 윤곽 안쪽 한 줄만 데운다"""
    s = a._alpha()
    ink = (np.array(a.cv.im) == rgba(INK)).all(-1)
    m = s & ~ink
    rim = m & np.roll(ink, 1, 1) & ~np.roll(s, 2, 1)
    rim |= m & np.roll(ink, 1, 0) & ~np.roll(s, 2, 0)
    dark = np.zeros_like(m)
    px = np.array(a.cv.im)
    for c in (*DOWN, WING[3]):
        dark |= (px == rgba(c)).all(-1)
    lit = rim & dark & (a.xx < 30) & (a.yy < 40)
    a._put(lit, np.zeros(m.shape, int), [FOX[2]])
    a._put(lit & (a.xx < 18), np.zeros(m.shape, int), [FOX[3]])


def silkie_lit(f: int) -> Big:
    """불빛에 드러나 부끄러운 오골계"""
    a = Rig(FW, FH)

    def fan(pts: Sequence[Pt], rr: Sequence[float], tips: Sequence[Pt], trail: Sequence[Pt] = ()) -> None:
        """얼굴을 가린 날개. 끝이 손가락처럼 갈라지고 trail로 뒷깃이 늘어진다"""
        # 몸과 같은 빛깔이거나 뒷깃이 없으면 팔뚝으로 보인다
        (x0, y0), (x1, y1) = pts[-2], pts[-1]
        for i, (tx, ty) in enumerate(trail):
            k = i / max(1, len(trail) - 1)
            m = part(a, [(pts[0][0] * (1 - k) + x1 * k, (pts[0][1] * (1 - k) + y1 * k + y0) / 2), (tx, ty)], [2.8, 1.5], WING[:3])
        for t in tips:
            m = part(a, [((x0 + x1) / 2, (y0 + y1) / 2), ((x1 + t[0]) / 2, (y1 + t[1]) / 2), t], [2, 2.4, 1.2], WING)
            a.line([(x1, y1), ((x1 + t[0] * 2) / 3, (y1 + t[1] * 2) / 3)], WING[1], m)
        m = part(a, pts, rr, WING, 0.04)
        curls(a, m, [(pts[1][0] - 1, pts[1][1]), (pts[1][0] + 3, pts[1][1] - 1)], WING)

    if f in (0, 1):
        b = f * 2
        boots(a, 32, True)
        boots(a, 22)
        silk_body(a, 28, 32.6 + b * 0.4, 12.4 + f * 0.8, 7.6, -b)
        a.push(0, (0, 0), (0, 3.6))
        silk_head(a, 21, 21.6 + b, "bashful" if f else "both", 0, f)
        # 날개로 부리 아래를 가리고 눈만 내놓는다. 부리 윗등과 귓불은 남긴다
        fan([(35, 29), (28, 33), (20, 32.4 + b * 0.4)], [2.8, 3, 2.4], [(10, 33.6 + b * 0.6), (10.6, 30 + b * 0.6), (14, 28 + b * 0.6)], [(33, 38), (28.6, 39.4), (24, 39.6), (19, 39)])
        a.pop()
    elif f == 2:
        # 부끄러움에 볼을 부풀리고 솜털이 바짝 선다
        boots(a, 32, True)
        boots(a, 20)
        silk_body(a, 27, 32, 14.4, 9.4, -2)
        a.push(0, (0, 0), (0, 2.6))
        silk_head(a, 20, 23, "both", 0, 2)
        for x in (15, 25):
            blob(a, x, 28.6, 2.2, 1.8, [ROSE[0], ROSE[1], ROSE[2]], sep=SLATE[0])
        fan([(36, 30), (36, 23), (33, 17)], [3, 3, 2.4], [(33, 9.6), (29.6, 11.4), (28.4, 15.6)], [(43.6, 30), (44.4, 24), (43, 18), (39, 12)])
        a.pop()
    elif f == 3:
        # 눈을 질끈 감고 날개를 휘저으며 달려든다
        boots(a, 38, True, 38.6)
        boots(a, 27, False)
        a.push(-12, (28, 34))
        silk_body(a, 30, 33, 12.6, 8, -3)
        a.pop()
        silk_head(a, 20, 26, "squeeze", 2, 0)
        fan([(34, 32), (25, 35), (16, 34.6)], [3, 3, 2.4], [(8, 31), (6.6, 34.6), (8.6, 38)], [(33, 39.6), (28, 40.6), (22, 40.6), (15.6, 40)])
    else:
        # 두 날개로 얼굴을 다 가렸다
        boots(a, 34, True)
        boots(a, 21)
        silk_body(a, 27, 33, 13.6, 8.6, 2)
        a.push(0, (0, 0), (0, 2.6))
        silk_head(a, 21, 24.6, "", 0, 1, False)
        blob(a, 15, 31, 1.8, 1.4, ROSE[:2])
        fan([(13, 34), (10, 30), (12, 25)], [3, 3.2, 2.6], [(14, 19.6), (16.6, 21), (18.4, 24)])
        fan([(36, 33), (31, 30), (27, 25)], [3, 3, 2.4], [(25, 18.6), (21.6, 20.6), (20.6, 25)], [(30, 38.6), (25.6, 37), (22, 33.6), (20, 29.6)])
        # 깃 사이로 부리 끝만 비어져 나온다
        slab(a, [(16, 25), (12, 25.4), (8.4, 29), (15.4, 29.4)], BEAK, 3, False)
        a.pop()
    plug(a, 3)
    a = finish(a, FOOT)
    lamplight(a)
    if f == 2:
        streak(a, [[(6, 17), (3, 15)], [(8, 11), (6, 8)]])
        streak(a, [[(43, 16), (45, 14)]])
    elif f == 3:
        streak(a, [[(2, 28), (5, 30)], [(3, 42), (6, 41)]], BRASS[3])
        streak(a, [[(38, 14), (44, 11)], [(41, 19), (46, 17)]])
    elif f == 4:
        streak(a, [[(7, 14), (4, 12)], [(12, 10), (11, 7)], [(34, 12), (36, 9)]])
        sweat(a, 38, 8)
    return a


def silkie(f: int) -> Big:
    """그늘에 숨은 오골계. 윤곽과 눈만 보인다"""
    a = Rig(FW, FH)
    boots(a, 33, True)
    boots(a, 21)
    eyes, at, squat = "wait", (18.4, 28), 0.0
    if f == 1:
        eyes, at, squat = "shut", (18.4, 30.4), 2
    elif f == 2:
        eyes, at, squat = "thin", (17, 33), 4
    elif f == 3:
        eyes, at = "bite", (17, 25)
    elif f == 4:
        eyes, at, squat = "round", (20, 24), -2
    wide = {2: 14.6, 4: 12}.get(f, 13)
    silk_body(a, 27, 33.4 + squat * 0.4, wide, 8.4 - squat * 0.3, -squat * 0.6)
    down(a, fluff(a, at[0] + 2, at[1], 8.6, 7.6, 2.4, 12))
    down(a, fluff(a, at[0] + 2, at[1] - 7.4, 7, 3.4, 2.4, 9, 0.3))
    if f == 4:
        # 화들짝 놀라 온몸의 털이 고슴도치처럼 섰다
        for d, ln in ((20, 11), (45, 14), (70, 16), (95, 16.6), (120, 16), (145, 14)):
            part(a, [(22, 20), polar((22, 20), d, ln * 0.6), polar((22, 20), d, ln)], [4, 3, 0.5], DOWN)
        for d in (0, 40, 80):
            part(a, [(39, 28), polar((39, 28), d, 7.6)], [3, 0.5], DOWN)
    s = a._alpha()
    s = s & np.roll(s, 1, 0) | s
    s[FOOT:] = False
    a.fill(s, DUSK[0])
    # 거의 먹빛이되 등과 볏에 어렴풋한 솜 결만 남긴다
    for x, y in ((at[0] + 4, at[1] - 9), (at[0], at[1] - 10), (32, 30), (36, 34), (29, 37), (38, 28), (24, 39)):
        for i, j in ((-1, 0), (0, 1), (1, 1), (2, 0)):
            u, v = math.floor(x) + i, math.floor(y) + j
            if s[v, u]:
                a.cv.px(u, v, NIGHT[2])
    edge = s & ~(np.roll(s, 1, 0) & np.roll(s, -1, 0) & np.roll(s, 1, 1) & np.roll(s, -1, 1))
    lit = edge & (~np.roll(s, 1, 0) | ~np.roll(s, 1, 1))
    a.fill(edge, BLUE[2])
    a.fill(lit, BLUE[3])
    a.fill(lit & ~np.roll(s, 1, 0) & (a.xx < 30), BLUE[4])
    if f == 3:
        # 어둠에서 부리만 튀어나온다
        x, y = at
        a.poly([(x - 4, y + 4), (x - 13, y + 5), (x - 12, y + 10), (x - 3, y + 9)], RED[0], INK, True)
        a.poly([(x - 5, y + 7), (x - 10, y + 8), (x - 5, y + 9)], ROSE[1])
        slab(a, [(x - 3, y + 2), (x - 11, y + 1.6), (x - 15.4, y + 6), (x - 9, y + 5.6), (x - 3, y + 6)], BEAK, 3, False)
        slab(a, [(x - 2, y + 8), (x - 8, y + 9), (x - 13, y + 12.6), (x - 6, y + 13), (x - 2, y + 11)], BEAK, 3, False)
    look(a, at[0] - 0.6, at[1] - (2.6 if f == 3 else 0), SILK_EYES[eyes], EYE)
    a = finish(a, FOOT)
    if f == 3:
        streak(a, [[(2, 22), (5, 24)], [(1, 38), (4, 37)]], BRASS[3])
    elif f == 4:
        star(a, 6, 14)
        star(a, 42, 16)
    return a


# ================================================================ 바람개비 닭
TIN = [STEEL[1], STEEL[2], STEEL[3], STEEL[4]]
RUST = [LACQ[1], LACQ[3], LACQ[4], FOX[2]]
VANE_EYES = {
    "stern": ["kkk....", "wwkkk..", "wwwwkkk", "kkwwwk.", "kkwwk..", ".www..."],
    "shut": [".......", ".......", "kkkkkkk", ".kkkkk.", "......."],
    "up": ["..www..", ".wkkww.", "wwkkwww", "wwwwwww", ".wwwww.", "..www.."],
    "upshut": [".......", ".......", "k.....k", "kkkkkkk", ".kkkkk."],
    "ouch": ["..www..", "wkkwkkw", "wwkkkww", "wwkkkww", "wkkwkkw", "..www.."],
}
SPIN = [
    ["..rr...", "..rrk.b", "yy.rkbb", "yywwwbb", "yyk.g..", "y.kgg..", "...gg.."],
    [".r...bb", "rrr.bb.", "rr.kb..", ".kwwwk.", "..yk.gg", ".yy.ggg", "yy...g."],
]
SPIN_C = {"r": RED[2], "y": FIRE[3], "b": BLUE[3], "g": HEAL[1], "w": WHITE, "k": INK}


def whirl(a: Rig, x: float, y: float, k: int, fast: bool = False) -> None:
    """작은 색동 바람개비. 빠르게 돌면 날개가 둥근 띠로 번진다"""
    cx, cy = a.ip(x, y)
    c = Cv(a.w, a.h)
    if fast:
        yy, xx = np.mgrid[0:a.h, 0:a.w]
        d = np.hypot(xx - cx, yy - cy)
        # 회오리로 휘어 돌고 빛깔 사이가 희게 번진다
        t = (np.degrees(np.arctan2(yy - cy, xx - cx)) + k * 45 + d * 34) % 360
        px = np.zeros((a.h, a.w, 4), np.uint8)
        px[d <= 4.3] = rgba(IV[3])
        for i, col in enumerate((BLUE[3], HEAL[1], FIRE[3], RED[2])):
            px[(d <= 4.3) & (t >= i * 90) & (t < i * 90 + 58)] = rgba(col)
        px[d < 0.8] = rgba(INK)
        c.im = Image.fromarray(px, "RGBA")
    else:
        c.grid(cx - 3, cy - 3, SPIN[k % 2], SPIN_C)
    a.cv.paste(c.outline(), 0, 0)


def perch(a: Rig, k: int, fast: bool = False, top: float = 24, bend: float = 0, front: bool = True, sway: float = 0) -> None:
    """쇠막대와 십자 살, 용마루 기와. bend는 막대가 휜 정도"""
    x = 24
    rod = [(x, 42), (x, 36), (x - bend * 0.3, 30), (x - bend, top)]
    hub = (x, 34.6)
    ends = [(9, 31 + sway), (39, 31 - sway), (13, 39.4 + sway), (35, 39.4 - sway)]
    for e in ends[:2]:
        part(a, [hub, e], [0.8, 0.8], [STEEL[1], STEEL[2]])
    part(a, rod, [1.5] * 4, [STEEL[0], STEEL[2], STEEL[3]], 0.1)
    slab(a, [(13, 46), (15, 42), (19, 40.6), (29, 40.6), (33, 42), (35, 46)], [NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4]], 4, False)
    for e in ends[2:]:
        part(a, [hub, e], [0.9, 0.9], [STEEL[1], STEEL[3]])
    blob(a, *hub, 2.4, 2, TIN)
    for i, e in enumerate(ends):
        whirl(a, *e, k + i, fast)


def tin_cock(a: Rig, mood: str, sq: float = 1, back: bool = False, gape: float = 0) -> None:
    """양철을 오려 접은 닭. 축이 (0, 0)이다. sq는 돌아서 좁아 보이는 폭"""
    def q(pts: Sequence[Pt]) -> list[Pt]:
        return [(x * sq, y) for x, y in pts]

    # 꼬리깃 넷을 오려 부챗살로 폈다
    for i, (tx, ty) in enumerate(((13, -21), (18.4, -17), (20, -11), (18, -4.6))):
        s = TIN if i % 2 == 0 else [TEAL[1], TEAL[2], TEAL[3], STEEL[4]]
        slab(a, q([(5, -9 + i), (tx - 4, ty - 1), (tx, ty), (tx - 0.6, ty + 4), (7, -3 + i)]), s, 3, False)
    comb = [(-13, -18), (-14.6, -22), (-11, -20.6), (-10, -24), (-7, -20.6), (-4.6, -23), (-4, -17)]
    slab(a, q(comb), COMB, 3, False, 0.12)
    # 몸통 판
    body = [(-14, -15), (-10, -18.6), (-4.6, -17.6), (-2, -11), (6, -9), (9, -3), (4, 3), (-4, 4), (-10, 0), (-12, -8)]
    m = slab(a, q(body), TIN, 3.4, False)
    # 접은 자국. 한쪽 면이 어둡다
    fold = a.poly_mask(q([(-9, -8), (9, -3), (4, 4), (-4, 5), (-11, 0)])) & m
    a.tone(fold, TIN, -1)
    a.line(q([(-10, -8), (8, -4)]), STEEL[4], m)
    a.line(q([(-10, -7), (8, -3)]), STEEL[0], m)
    # 푸른 녹이 흘러내렸다
    for pts, w in (([(-7, -13), (-6, -8.6)], 1.2), ([(3, -8), (4, -5)], 1.3), ([(-1, 0), (0, 3)], 1.2)):
        a.fill(a.wedge(q(pts), w) & m, TEAL[2])
        a.fill(a.wedge(q([pts[1], (pts[1][0] + 0.6, pts[1][1] + 1.6)]), 0.7) & m, TEAL[1])
    # 부리와 수염볏
    if gape:
        slab(a, q([(-13, -15), (-21, -14), (-13, -11.6)]), BEAK, 3, False)
        slab(a, q([(-12.6, -11), (-19, -9 + gape), (-12, -8.6)]), BEAK, 3, False)
    else:
        slab(a, q([(-13, -15.4), (-20.6, -11.6), (-12.4, -10.4)]), BEAK, 3, False)
    part(a, q([(-11.4, -9), (-11.6, -5.6)]), [1.6, 2], COMB[1:])
    if back:
        # 이쪽을 보는 등에 과녁처럼 번진 붉은 녹
        x, y = a.at(1.5 * sq, -3.4)
        d = np.hypot(a.xx - x, a.yy - y)
        a._sep(d <= 8.2, INK, True)
        for r, c in ((8.2, STEEL[3]), (7.2, RED[2]), (5, IV[3]), (2.8, RED[2]), (1.2, RED[0])):
            a.fill(d <= r, c)
        a.fill((d <= 7.2) & (d > 5) & (a.xx + a.yy > x + y + 5), RED[1])
    else:
        # 못 자국
        for x, y in ((-1, -6.5), (5, -1), (-6, 0.4)):
            a.px([(x * sq, y)], INK)
            a.px([(x * sq - 1, y - 1)], STEEL[4])
    if mood:
        look(a, -7.6 * sq, -13.6, VANE_EYES[mood], EYE)


def vanecock(f: int) -> Big:
    a = Rig(FW, FH)
    if f in (0, 1):
        perch(a, f, sway=f)
        a.push(-7 * f, (0, 0), (25, 27 + f))
        tin_cock(a, "shut" if f else "stern")
        a.pop()
    elif f == 2:
        # 막대를 축으로 반쯤 돌아 몸이 홀쭉해졌다
        perch(a, 1, sway=2)
        a.push(6, (0, 0), (25, 27))
        tin_cock(a, "stern", 0.56)
        a.pop()
    elif f == 3:
        perch(a, 0, True, bend=-2)
        a.push(-26, (0, 0), (25.6, 28))
        tin_cock(a, "stern", 1.04, gape=3)
        a.pop()
    else:
        # 막대가 휘어 고개를 끄덕거린다
        perch(a, 0, top=22, bend=-9, sway=-1)
        a.push(-27, (0, 0), (32, 26))
        tin_cock(a, "ouch", 0.86, gape=2)
        a.pop()
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(6, 12), (4, 17), (6, 22)], [(42, 10), (45, 15), (43, 21)]])
    elif f == 3:
        streak(a, [[(30, 3), (38, 5), (44, 10)], [(35, 1), (42, 4)]])
        streak(a, [[(1, 24), (4, 25)], [(2, 38), (4, 36)]], BRASS[3])
    elif f == 4:
        star(a, 5, 6)
        star(a, 44, 22)
        streak(a, [[(5, 17), (3, 22)], [(9, 14), (12, 11)]])
    return a


def vanecock_far(f: int) -> Big:
    """고개를 쳐들고 뒷줄을 노린다. 등의 과녁이 드러난다"""
    a = Rig(FW, FH)
    if f in (0, 1):
        perch(a, f, True, sway=f)
        a.push(46 - 6 * f, (0, 0), (25, 27 + f))
        tin_cock(a, "upshut" if f else "up", back=True)
        a.pop()
    elif f == 2:
        perch(a, 1, True, sway=2)
        a.push(66, (0, 0), (26, 27))
        tin_cock(a, "up", 0.86, back=True)
        a.pop()
    elif f == 3:
        # 까치발을 하듯 몸을 뽑아 위로 쫀다
        perch(a, 0, True, top=20, bend=2)
        a.push(32, (0, 0), (25, 26))
        tin_cock(a, "up", 1.04, back=True, gape=4)
        a.pop()
    else:
        perch(a, 0, True, top=22, bend=-7, sway=-1)
        a.push(68, (0, 0), (27, 25))
        tin_cock(a, "ouch", 0.8, back=True, gape=2)
        a.pop()
    # 꼬리깃이 오른쪽 바람개비 둘을 가리므로 앞에 다시 그린다. 넷이 다 돌아야 앞의 모습과 갈린다
    sway, k = (0, 1, 2, 0, -1)[f], (0, 1, 1, 0, 0)[f]
    whirl(a, 40, 31 - sway, k + 1, True)
    whirl(a, 35, 39.4 - sway, k + 3, True)
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 3:
        streak(a, [[(3, 6), (6, 9)], [(2, 14), (5, 15)], [(11, 2), (12, 5)]], BRASS[3])
    elif f == 4:
        star(a, 8, 12)
        star(a, 42, 34)
    return a


# ================================================================ 꽹과리
GOLD = [BRASS[0], BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
STRAW = [DIRT[1], DIRT[3], DIRT[4], DIRT[5]]
GONG_FACE = {
    "grin": [
        "kkk......kkk.", "kwwk....kwwwk", "kkwk....kkwwk", "kkwk....kkwwk", ".ww......www.", ".............",
        ".kkkkkkkkkkk.", ".kwwwwwwwwwk.", ".kdddddddddk.", ".kddtttttddk.", "..kdtttttdk..", "...kkkkkkk...",
    ],
    "shut": [
        ".............", ".kkk....kkkk.", "k...k..k....k", ".............", ".............", ".............",
        "..kkkkkkkkk..", ".kwwwwwwwwwk.", ".kddtttttddk.", "..kdtttttdk..", "...kkkkkkk...",
    ],
    "keen": [
        "kk........kk.", "kkkk....kkkkk", "wwkk....kkwwk", "kkwk....kkwwk", ".ww......www.", ".............",
        "...kkkkkkkkk.", "..kwwkwwkwwk.", "..kwwkwwkwwk.", "...kkkkkkkk..",
    ],
    "yell": [
        "kk........kk.", ".kkk....kkk..", "...kk..kk....", ".kkk....kkk..", "kk........kk.",
        ".kkkkkkkkkkk.", "kwwwwwwwwwwwk", "kdddddddddddk", "kddtttttttddk", ".kdtttttttdk.", "..kkkkkkkkk..", ".............", ".............",
    ],
    "ouch": [
        ".kkkk...kkkk.", "kwwwwk.kwwwwk", "kwkwwk.kwwkwk", "kwwwwk.kwwwwk", ".kkkk...kkkk.", ".............",
        "k.kk.kk.kk.kk", "kkwkkwkkwkkwk", "kdkddkddkddkd", ".kk.kk.kk.kk.",
    ],
}


def tassel(a: Rig, x: float, y: float, sway: float, ln: float = 10) -> None:
    """붉은 술. 매듭 아래로 실이 벌어진다"""
    for k in (-1.8, 1.8, 0):
        part(a, [(x, y + 2), (x + sway * 0.4 + k * 0.7, y + ln * 0.6), (x + sway + k, y + ln - abs(k) * 0.6)], [1.1, 1.1, 0.8], COMB[1:] if k == 0 else COMB[:3], sep=COMB[0])
    blob(a, x, y, 1.9, 1.7, [BRASS[1], BRASS[2], BRASS[3]])


def beater(a: Rig, x: float, y: float, deg: float, ln: float = 12) -> None:
    """꽹과리채. (x, y)는 쥔 곳, deg는 머리가 향하는 쪽. 손잡이 끝에 오색 띠"""
    tail = polar((x, y), deg + 180, 3.4)
    for i, c in enumerate((BLUE[3], FIRE[3])):
        part(a, [tail, polar(tail, deg + 180 + (i * 50 - 25), 5)], [1.2, 1], [c])
    part(a, [tail, polar((x, y), deg, ln)], [1, 1], [PAPER[1], PAPER[3]], 0.2)
    hx, hy = polar((x, y), deg, ln)
    blob(a, hx, hy, 2.9, 2.6, [LACQ[1], LACQ[2], LACQ[4], FOX[2]], bias=0.1)


def gong_arm(a: Rig, pts: Sequence[Pt], far: bool = False) -> None:
    """흰 소매에 놋쇠 주먹"""
    part(a, pts, [2.6] * (len(pts) - 1) + [2.3], LINEN[:3] if far else LINEN)
    blob(a, *pts[-1], 2.6, 2.5, GOLD[1:4])


def gong(a: Rig, x: float, y: float, mood: str, rx: float, ry: float, loop: float = 0) -> None:
    """놋쇠 판. 오른쪽에 두께가 보이고 가운데가 볼록하다. 위의 두 구멍에 끈을 꿰었다"""
    # 두 가닥이 위에서 한데 묶인 끈. 둥글게 휘면 손잡이나 주전자 귀로 보인다
    top = (x + 2 + loop, y - ry - 4)
    for s in (-6, 8):
        part(a, [(x + s, y - ry + 2), ((x + s + top[0]) / 2, (y - ry + 2 + top[1]) / 2 + 0.8), top], [0.8] * 3, COMB[1:])
    for k in (-1, 1):
        part(a, [top, (top[0] + k * 2.6 + 0.6, top[1] - 2.4), (top[0] + k * 4 + 0.6, top[1] - 0.4), top], [0.8] * 4, COMB[1:])
    blob(a, *top, 1.7, 1.6, [BRASS[1], BRASS[2], BRASS[3]])
    blob(a, x + 2.6, y + 0.4, rx, ry, [BRASS[0], BRASS[0], BRASS[1], BRASS[2]])
    m = blob(a, x, y, rx, ry, GOLD, bias=-0.1)
    # 말아 올린 테두리
    cx, cy = a.at(x, y)
    d = np.hypot((a.xx - cx) / rx, (a.yy - cy) / ry)
    ang = np.arctan2(a.yy - cy, a.xx - cx)
    a.fill(m & (d > 0.8) & (d < 0.9), BRASS[0])
    a.fill(m & (d >= 0.9), BRASS[2])
    a.fill(m & (d >= 0.9) & (ang < -0.7) & (ang > -2.9), FIRE[4])
    a.fill(m & (d >= 0.9) & (ang > 0.2) & (ang < 1.6), BRASS[1])
    # 볼록하게 두드려 올린 가운데
    a.fill(m & (np.abs(d - 0.74) < 0.035) & (ang > -0.4) & (ang < 2.4), BRASS[1])
    a.fill(m & (np.abs(d - 0.74) < 0.035) & (ang < -1.2), FIRE[4])
    # 두들겨 편 자국
    for i in range(10):
        t = i * 0.63 + 0.3
        a.px([(x + math.cos(t) * rx * 0.68, y + math.sin(t) * ry * 0.68)], BRASS[1])
    for s in (-6, 8):
        a.stamp(x + s, y - ry + 2.6, [(0, 0), (1, 0), (0, 1), (1, 1)], INK)
        a.stamp(x + s, y - ry + 2.6, [(0, 0)], RED[2])
    look(a, x - 1, y + 1, GONG_FACE[mood], EYE)


def gong_foot(a: Rig, x: float, y: float = 43, top: float = 38, far: bool = False) -> None:
    part(a, [(x + 0.6, top), (x, y - 1)], [2.5, 2.2], LINEN[:3] if far else LINEN)
    slab(a, [(x - 5, y + 2), (x - 4, y - 0.6), (x + 1, y - 1.4), (x + 3, y + 2)], STRAW[:3] if far else STRAW, 2, False)


def gongpan(f: int) -> Big:
    a = Rig(FW, FH)
    if f in (0, 1):
        b = f * 1.6
        gong_foot(a, 29, far=True)
        gong_foot(a, 19)
        beater(a, 6, 28 + b * 2, 74 + f * 26, 12)
        gong(a, 23.4, 28.6 + b, "shut" if f else "grin", 12.2 + f * 0.6, 11.8 - f * 0.4, f * 2)
        tassel(a, 40.2, 21 + b, 1.4 - f * 2.6, 13)
        tassel(a, 36.6, 18.4 + b, 1.8 - f * 3.6, 13)
        gong_arm(a, [(14, 32 + b), (10, 34 + b), (6, 29 + b * 2)])
    elif f == 2:
        # 채를 귀 뒤로 한껏 당긴다
        gong_foot(a, 32, far=True)
        gong_foot(a, 18)
        beater(a, 41, 12, 62, 10)
        a.push(12, (24, 38))
        gong(a, 23, 28, "keen", 12.2, 11.8, loop=3)
        a.pop()
        gong_arm(a, [(16, 34), (9, 34), (5, 29)], True)
        tassel(a, 41, 26, 1, 13)
        tassel(a, 38.4, 23, 2.4, 13)
        gong_arm(a, [(35, 26), (42, 21), (40, 13)])
    elif f == 3:
        # 제 배를 치며 소리를 내지른다
        gong_foot(a, 33, far=True)
        gong_foot(a, 21)
        gong_arm(a, [(18, 20), (12, 14), (9, 8)], True)
        a.push(-10, (26, 38))
        gong(a, 25.6, 26.4, "yell", 12.8, 12.6, loop=-4)
        a.pop()
        for x, y, s in ((40, 16, 5), (36, 12, 8)):
            m = slab(a, [(x - 1, y - 1), (x, y + 1.4), (x + s, y + 7), (x + s + 2.6, y + 2.6)], COMB, 3, False)
            a.line([(x, y), (x + s, y + 5)], COMB[0], m)
            blob(a, x, y, 1.9, 1.7, [BRASS[1], BRASS[2], BRASS[3]])
        beater(a, 36, 37.4, 176, 10)
        gong_arm(a, [(38, 28), (42, 33), (37, 37)])
    else:
        gong_foot(a, 32, far=True)
        gong_foot(a, 18)
        gong(a, 24, 28, "ouch", 12.2, 11.8, loop=0)
        tassel(a, 39.4, 21, -2, 12)
        tassel(a, 37, 18, 3, 12)
        gong_arm(a, [(14, 24), (9, 20), (10, 13)])
        gong_arm(a, [(33, 17), (38, 13), (36, 7)], True)
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 3:
        for c, r in ((BRASS[3], 17), (WHITE, 21)):
            streak(a, [[polar((25, 26), d, r) for d in range(154, 212, 8)]], c)
        streak(a, [[(44, 24), (46, 27), (46, 31)], [(27, 5), (28, 2)], [(33, 5), (36, 3)]], BRASS[3])
    elif f == 4:
        # 덜덜 떨려 윤곽이 양옆으로 하나씩 더 보인다
        s = a._alpha()
        for c, dx in ((BRASS[3], 3), (IV[3], -3)):
            t = np.zeros_like(s)
            if dx > 0:
                t[:, dx:] = s[:, :-dx]
            else:
                t[:, :dx] = s[:, -dx:]
            line = t & ~(np.roll(t, 1, 1) & np.roll(t, -1, 1))
            line &= ~s & ~np.roll(s, 1, 1) & ~np.roll(s, -1, 1)
            line[:, 0] = line[:, -1] = False
            paint(a, line & (a.yy < 43), c)
    return a


# ================================================================ 왕: 외다리 닭
KW = KH = 160
KFOOT = 157
COLS = [["idle", "breathe", "ready", "strike", "cast", "hurt"]] * 3 + [["idle", "breathe", "hurt"]]

BAY = [LACQ[0], LACQ[1], LACQ[2], LACQ[3], LACQ[4]]
GILT = [BRASS[0], BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
AMBER = [FOX[0], FOX[1], FOX[2], FIRE[3], BRASS[3]]
VANE = [FOX[0], FOX[1], FOX[2], FOX[3]]
VANE_FAR = [LACQ[1], FOX[0], FOX[1], FOX[2]]
JADE = [TEAL[0], TEAL[1], TEAL[2], TEAL[3]]
DEEP = [NIGHT[1], P["water"][1], P["water"][2], P["water"][3]]
CYAN = [FF[0], FF[1], FF[2], FF[3]]
DOWNY = [PAPER[1], PAPER[2], PAPER[3], IV[3], WHITE]
TOWEL = [IV[1], IV[2], IV[3], WHITE]
CREST = [RED[0], RED[1], RED[2], RED[2], RED[3]]
MASK = [RED[0], RED[1], RED[2], RED[3]]
HORN_K = [BRASS[1], FOX[2], FIRE[3], BRASS[3], FIRE[4]]
SCUTE = [BRASS[0], BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
BOARD = [DIRT[1], DIRT[2], DIRT[3], DIRT[4], DIRT[5]]

KING_EYES = {
    # (먼 눈, 가까운 눈). 졸음이 쌓인 눈꺼풀과 거뭇한 눈 밑
    "tired": (
        [".kkkkk.", "klllllk", "kkkkkkk", "kwkkwwk", "kwkkwwk", ".kkwwk.", ".bbbbb.", "..bbb.."],
        ["..kkkkkk..", ".kllllllk.", "kllllllllk", "kkkkkkkkkk", "kwwkkkwwwk", "kwwkkkwwwk", ".kwkkkwwk.", "..kkkkkk..", ".bbbbbbbb.", "..bbbbbb.."],
    ),
    "shut": (
        [".......", ".kkkkk.", "klllllk", "klllllk", "kkkkkkk", ".kkkkk.", ".bbbbb.", "..bbb.."],
        ["..........", "..kkkkkk..", ".kllllllk.", "kllllllllk", "kllllllllk", "kkkkkkkkkk", ".kkkkkkkk.", "..........", ".bbbbbbbb.", "..bbbbbb.."],
    ),
    "keen": (
        ["kk.....", "kkkk...", "kwwkkk.", "kwkkwwk", "kwkkwwk", ".kwwwk.", ".bbbbb.", "..bbb.."],
        [".......kkk", "....kkkkkk", ".kkkkwwwwk", "kwwkkkwwwk", "kwwkkkwwwk", "kwwkkkwwwk", ".kwwwwwwk.", "..kkkkkk..", ".bbbbbbbb.", "..bbbbbb.."],
    ),
    "panic": (
        [".kkkkk.", "kwwwwwk", "kwwwwwk", "kwkkwwk", "kwkkwwk", "kwwwwwk", ".kkkkk.", "..bbb.."],
        ["..kkkkkk..", ".kwwwwwwk.", "kwwwwwwwwk", "kwwwkkwwwk", "kwwwkkwwwk", "kwwwwwwwwk", "kwwwwwwwwk", ".kwwwwwwk.", "..kkkkkk..", "..bbbbbb.."],
    ),
    "strain": (
        ["kk.....", ".kkk...", "...kkk.", "...kkk.", ".kkk...", "kk.....", ".bbbbb."],
        [".......kkk", ".....kkkk.", "..kkkk....", "kkk.......", "..kkkk....", ".....kkkk.", ".......kkk", "..........", ".bbbbbbbb."],
    ),
}
KING_C = {"k": INK, "w": WHITE, "l": ROSE[2], "b": PUR[1]}


def own(a: Rig) -> tuple[np.ndarray, np.ndarray]:
    """겹친 자세를 되돌린 제자리 좌표. 무늬가 몸과 함께 기운다"""
    ox, oy = a.at(0, 0)
    ux, uy = a.at(1, 0)
    c, s = ux - ox, uy - oy
    dx, dy = a.xx - ox, a.yy - oy
    return dx * c + dy * s, -dx * s + dy * c


def scallop(a: Rig, m: np.ndarray, ramp: Ramp, w: float = 9, h: float = 7, bow: float = 0) -> None:
    """겹겹이 덮인 깃. 아래로 둥근 비늘 꼴이며 bow만큼 몸의 굽이를 따라 처진다"""
    x, y = own(a)
    y = y - bow * ((x - 84) / 30) ** 2
    row = np.floor(y / h)
    u = (x + (row % 2) * w / 2) % w - w / 2
    v = y - row * h
    edge = h - 1.2 - (u / (w / 2)) ** 2 * h * 0.62
    a.tone(m & (np.abs(v - edge) < 0.55), ramp, -1)
    a.tone(m & (v < edge - 0.55) & (v > edge - 1.8) & (np.abs(u) < w * 0.26), ramp, 1)


def plume(a: Rig, pts: Sequence[Pt], rr: Sequence[float], ramp: Ramp, barb: float = 0) -> np.ndarray:
    """납작한 깃 하나. 가운데로 밝은 깃대가 지나고 양쪽 깃가지의 밝기가 다르다. 둥글게 칠하면 관으로 보인다.
    barb는 깃가지가 갈라진 간격"""
    s = spline([(*a.at(*p), r) for p, r in zip(pts, rr, strict=True)], 24)
    r = np.maximum(s[:, 2], 0.7)
    # 깃이 백 장 넘게 겹치므로 깃 둘레만 잘라 셈한다
    lo, hi = s[:, :2].min(0) - r.max() - 2, s[:, :2].max(0) + r.max() + 2
    x0, x1 = max(0, int(lo[0])), min(a.w, int(hi[0]) + 1)
    y0, y1 = max(0, int(lo[1])), min(a.h, int(hi[1]) + 1)
    near = (slice(y0, y1), slice(x0, x1))
    dx, dy = a.xx[near][..., None] - s[:, 0], a.yy[near][..., None] - s[:, 1]
    k = np.hypot(dx, dy) / r
    j = np.zeros((a.h, a.w), int)
    j[near] = k.argmin(-1)

    def pick(v: np.ndarray) -> np.ndarray:
        out = np.full((a.h, a.w), 99.0)
        out[near] = np.take_along_axis(v, j[near][..., None], -1)[..., 0]
        return out

    m = pick(k) <= 1
    g = np.gradient(s[:, :2], axis=0)
    g /= np.maximum(np.hypot(g[:, 0], g[:, 1]), 1e-6)[:, None]
    ex, ey = pick(dx), pick(dy)
    side = ex * g[j, 1] - ey * g[j, 0]
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(s[:, :2], axis=0).T))])[j]
    t, u = j / (len(s) - 1), np.abs(side)
    if barb:
        m &= ~((u > r[j] * 0.55) & ((run - u * 0.9) % (barb * 2) < 1.2) & (t > 0.25) & (t < 0.94))
    lum = (ex * _L[0] + ey * _L[1]) / r[j]
    idx = np.where(lum > 0.5, 3, np.where(lum > -0.08, 2, 1))
    if barb:
        idx = np.where(((run - u * 0.9) % barb < 1) & (u > 1.2), idx - 1, idx)
    spine = (u < 0.55) & (t < 0.84) & (r[j] > 2)
    idx = np.where(spine, 3, idx)
    a._sep(m, INK, True)
    a._put(m, np.clip(idx, 0, 3), ramp[-4:])
    low = np.roll(spine & m, 1, 0) & m & ~spine
    a.tone(low, ramp[-4:], -1)
    return m


# 뒤에서 앞으로 겹치는 꼬리깃. 몸이 꼿꼿할 때의 자리
SHADE = [NIGHT[0], NIGHT[1], TEAL[0], TEAL[1]]
CASCADE: list[tuple[Sequence[Pt], Sequence[float], Ramp]] = [
    # 사이를 메우는 그늘진 깃
    ([(106, 84), (110, 58), (116, 38), (126, 26), (137, 28)], [4, 6, 6.4, 5, 1], SHADE),
    ([(108, 86), (122, 62), (138, 48), (150, 58), (153, 80)], [4, 6, 7, 6, 1], SHADE),
    ([(108, 90), (124, 74), (140, 66), (149, 82), (149, 106)], [4, 6, 7, 6, 1], SHADE),
    ([(106, 96), (124, 84), (138, 86), (143, 102), (140, 126)], [4, 6, 7, 6, 1], SHADE),
    ([(104, 98), (120, 94), (130, 102), (134, 118), (127, 138)], [4, 6, 6, 5, 1], SHADE),
    # 앞에 드러나는 깃
    ([(106, 84), (113, 52), (124, 30), (139, 20), (151, 29)], [4, 5.8, 6.4, 5.2, 0.8], DEEP),
    ([(108, 86), (120, 56), (135, 41), (149, 46), (154, 66)], [4, 5.8, 6.6, 5.4, 0.8], JADE),
    ([(108, 88), (124, 66), (139, 58), (150, 70), (152, 94)], [4, 5.8, 6.6, 5.4, 0.8], CYAN),
    ([(108, 92), (125, 77), (138, 75), (147, 90), (146, 116)], [4, 5.8, 6.6, 5.4, 0.8], JADE),
    ([(106, 96), (121, 88), (133, 92), (139, 108), (134, 134)], [4, 5.6, 6.2, 5.2, 0.8], DEEP),
    ([(104, 98), (116, 98), (125, 106), (128, 120), (121, 138)], [4, 5.2, 5.6, 4.8, 0.8], JADE),
]
# 뒤로 기울면 꼬리깃이 땅을 짚는다
PROP: list[tuple[Sequence[Pt], Sequence[float], Ramp]] = [
    # 무게에 눌려 활처럼 휘고 끝이 땅에 끌린다
    ([(124, 104), (143, 102), (151, 118), (146, 136), (152, 154)], [4, 6, 7, 6, 1.4], SHADE),
    ([(122, 110), (137, 116), (143, 130), (134, 142), (133, 155)], [4, 6, 7, 6, 1.4], SHADE),
    ([(118, 114), (127, 124), (129, 136), (120, 146), (114, 155)], [4, 6, 6.6, 6, 1.4], SHADE),
    ([(126, 100), (142, 90), (155, 100), (158, 122), (152, 140)], [4, 5.8, 6.4, 5.4, 0.8], DEEP),
    ([(126, 105), (143, 106), (151, 123), (145, 140), (149, 154)], [4, 6, 6.6, 5.6, 1.2], JADE),
    ([(124, 109), (138, 117), (142, 131), (133, 144), (134, 155)], [4, 6, 6.6, 5.6, 1.2], CYAN),
    ([(120, 113), (130, 123), (132, 135), (122, 146), (119, 155)], [4, 5.8, 6.2, 5.2, 1.2], JADE),
    ([(116, 116), (121, 126), (120, 137), (111, 146), (106, 155)], [4, 5.2, 5.6, 4.6, 1.2], DEEP),
]


# 넘어져 땅에 깔린 꼬리깃
SPREAD: list[tuple[Sequence[Pt], Sequence[float], Ramp]] = [
    ([(74, 146), (54, 136), (32, 128), (16, 132), (6, 143)], [4, 6, 7, 6, 1.2], SHADE),
    ([(74, 148), (54, 144), (34, 140), (17, 145), (8, 154)], [4, 6, 7, 6, 1.2], SHADE),
    ([(80, 150), (96, 149), (112, 150), (126, 149), (140, 154)], [4, 5, 5.4, 4.6, 1.2], DEEP),
    ([(74, 146), (56, 133), (36, 124), (18, 126), (6, 136)], [4, 5.6, 6.2, 5.2, 0.8], DEEP),
    ([(74, 147), (54, 139), (34, 133), (16, 138), (4, 149)], [4, 5.8, 6.6, 5.4, 0.8], CYAN),
    ([(74, 149), (56, 145), (38, 142), (22, 146), (11, 155)], [4, 5.8, 6.4, 5.4, 0.8], JADE),
    ([(74, 151), (60, 151), (46, 149), (34, 151), (25, 156)], [4, 5, 5.4, 4.6, 0.8], DEEP),
]


def tail(a: Rig, items: Sequence[tuple[Sequence[Pt], Sequence[float], Ramp]], sway: float = 0, fan: float = 0) -> None:
    """sway는 깃 끝이 흔들린 거리, fan은 부풀어 벌어진 정도. 칸 오른쪽 끝에 닿을 깃은 눌러 담는다"""
    n = len(items)
    todo = []
    for k, (pts, rr, ramp) in enumerate(items):
        lift = fan * (k % 6 - 2.5) / 6
        q = [a.at(x + sway * (i / 4) ** 2, y + lift * i + sway * 0.4 * (i / 4) ** 2 * (1 if k % 2 else -1)) for i, (x, y) in enumerate(pts)]
        todo.append(([(x if x < 144 else 144 + (x - 144) * 0.5, y) for x, y in q], rr, ramp))
    keep, a.stack, ang, a.ang = a.stack, [], a.ang, 0.0
    for q, rr, ramp in todo:
        plume(a, q, rr, ramp, 4)
    a.stack, a.ang = keep, ang


def signboard(a: Rig, x: float, y: float, rot: float) -> None:
    """나무 팻말. (x, y)는 쥔 자리. 글자 자리에는 물결줄만 있다"""
    a.push(rot, (0, 0), (x, y))
    a.beam((0, -18), (0, 26), 2.2, 2, BOARD[:4])
    m = a.board([(-19, -45), (18, -46), (19.6, -44), (19, -33), (20, -20), (18, -18), (-18, -17.4), (-20, -19), (-19, -31)], BOARD, 4, 0.12)
    a.seam([(-19, -32), (19, -32.4)], m, BOARD, -2)
    for p, q in (((-15, -42), (-6, -42.4)), ((6, -43), (15, -43)), ((-16, -21), (-8, -20.6)), ((8, -20.6), (15, -21))):
        a.line([p, q], BOARD[2], m)
    for cy, x0, x1 in ((-38, -13, 13), (-32, -13, 13), (-26, -13, 4)):
        pts = [(u, cy + (1.3 if i % 2 else -1.3)) for i, u in enumerate(np.arange(x0, x1 + 1, 3.25))]
        a.line(pts, INK)
    for u in (-16, 16):
        a.stamp(u, -41, [(0, 0)], INK)
        a.stamp(u, -22.6, [(0, 0)], INK)
    a.pop()


def fingers(a: Rig, x: float, y: float, deg: float, ramp: Ramp = VANE, n: int = 3) -> None:
    """팻말 자루를 감아 쥔 깃 손가락. deg는 자루가 선 쪽"""
    for i in range(n):
        k = (i - (n - 1) / 2) * 4
        c = polar((x, y), deg, -k)
        part(a, [polar(c, deg - 90, 4), c, polar(c, deg + 90, 4.4)], [2.3, 2.4, 1.6], ramp, 0.1)


def pinion(a: Rig, root: Pt, elbow: Pt, wrist: Pt, a0: float, a1: float, ln: float, far: bool = False, n: int = 6) -> None:
    """활짝 편 날개. 손목에서 큰 깃이 a0~a1로 벌어지고, 팔을 따라 짧은 깃이 이어진다"""
    big, mid = (VANE_FAR, DEEP) if far else (VANE, JADE)
    arm = BAY[:4] if far else BAY
    turn = 1 if a1 > a0 else -1

    def on(k: float) -> Pt:
        """어깨(0)에서 팔꿈치(1), 손목(2)까지의 자리"""
        (p, q), f = ((root, elbow), k) if k < 1 else ((elbow, wrist), k - 1)
        return (p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f)

    inner = a1 + turn * 30  # 몸 쪽 깃이 향하는 쪽
    # 몸 쪽(0)에서 날개 끝(1)까지 한 부챗살로 돌린다. 긴 칼깃, 청록 띠, 어깨깃의 세 켜
    for ramp, k, w, count, barb in ((big, 1.0, 6, n + 2, 5), (mid, 0.62, 5.6, n + 1, 0), (arm[-4:], 0.38, 5.6, n, 0)):
        for i in range(count - 1, -1, -1):
            u = i / (count - 1)
            p = on(min(1.99, 0.15 + u * 2.3))
            d = inner + (a0 - inner) * u
            e = ln * k * (0.76 + 0.5 * u - 0.1 * max(0.0, u - 0.85) / 0.15)
            plume(a, [p, polar(p, d + turn * 4, e * 0.6), polar(p, d, e)], [3, w, w * 0.34], ramp, barb)
    # 앞전. 손목으로 갈수록 가늘다
    m = part(a, [root, elbow, wrist, polar(wrist, a0, 8)], [4.4, 3.2, 2.4, 1.2], arm, 0.12, sep=arm[0])
    scallop(a, m, arm, 7, 5)


def folded_wing(a: Rig, puff: float = 0) -> None:
    """몸에 붙인 날개. 어깨, 청록 띠, 긴 칼깃의 세 켜"""
    p = puff
    for i, (tx, ty) in enumerate(((126, 100), (125, 106), (120, 110.6), (113, 113))):
        plume(a, [(94 - i * 2, 80 + i * 2), (110 - i, 90 + i * 4), (tx + p, ty)], [4, 5, 1.4], VANE)
    for x, y in ((112, 87), (109, 93), (104, 98), (98, 101), (91, 102)):
        part(a, [(x - 9, y - 8), (x + p * 0.5, y)], [4.4, 4], JADE)
    m = slab(a, [(78, 72), (90, 66 - p), (104, 71), (110, 81), (102, 90), (90, 94), (80, 89)], BAY, 9, True, 0.06)
    scallop(a, m, BAY, 8, 6)


def standing(a: Rig, hip: Pt, toe: float = 0) -> None:
    """몸을 떠받치는 외다리. 발은 언제나 칸 한가운데다. toe는 발끝이 들린 높이이고 음수면 뒤꿈치가 들린다"""
    heel, toe = max(0.0, -toe), max(0.0, toe)
    ay = 148 - heel * 0.8
    k = (hip[0] * 0.5 + 40, (hip[1] + ay) / 2)
    # 뒷발가락
    part(a, [(82, ay + 2), (91, 152 - heel * 1.7), (99, 154.4 - heel * 2.2)], [3.4, 2.8, 2.2], SCUTE[:4])
    part(a, [(98, 154 - heel * 2.2), (103, 156 - heel * 2.2)], [1.8, 0.8], HAIR[1:])
    m = part(a, [hip, k, (80, ay)], [5.4, 4.8, 4.8], SCUTE)
    for i in range(1, 9):
        y = hip[1] + (150 - hip[1]) * i / 9
        x = np.interp(y, [hip[1], k[1], ay], [hip[0], k[0], 80])
        a.line([(x - 5, y - 1), (x, y + 0.6), (x + 5, y - 1)], SCUTE[1], m)
    # 며느리발톱
    sx, sy = hip[0] + (80 - hip[0]) * 0.8, hip[1] + (ay - hip[1]) * 0.8
    part(a, [(sx + 3, sy), (sx + 7.6, sy + 1), (sx + 10, sy - 1.4)], [2.2, 1.6, 0.7], SCUTE[1:4])
    for tx, ty, w in ((88, 154.4, 3.2), (59, 153.6 - toe, 3.4), (72, 154.6 - toe * 0.55, 3.6)):
        t = part(a, [(80, ay + 1), ((80 + tx) / 2, 150.4 - toe * 0.3 - heel * 0.2), (tx, ty)], [4.2, w + 0.4, w], SCUTE)
        for q in (0.45, 0.7):
            x, y = 80 + (tx - 80) * q, 149 + (ty - 149) * q
            a.line([(x, y - 4), (x + 0.6, y + 4)], SCUTE[1], t)
        part(a, [(tx - 2, ty - 0.6), (tx - 5, ty + 0.8), (tx - 6.6, ty + 2.4)], [2.1, 1.6, 0.7], [HAIR[1], HAIR[2], IV[1], IV[2]])


def tucked(a: Rig, twitch: float = 0) -> None:
    """배에 접어 붙인 다리. 발가락을 오그렸다"""
    t = twitch
    for i, (dx, dy) in enumerate(((-9, 3), (-7, 8), (-2, 10))):
        part(a, [(50, 110 - t), (50 + dx * 0.8 - 1, 110 + dy * 0.4 - t), (50 + dx * 0.8 + 1, 110 + dy - t)], [2.8, 2.5, 1.9], SCUTE)
        part(a, [(50 + dx * 0.8 + 1, 110 + dy - t), (52.6 + dx * 0.8, 113 + dy - t)], [1.6, 0.6], [HAIR[1], HAIR[2], IV[1], IV[2]])
    m = part(a, [(72, 114), (60, 111 - t * 0.5), (50, 109 - t)], [4.4, 4, 3.8], SCUTE)
    for x in (55, 59, 63):
        a.line([(x, 104), (x - 1, 116)], SCUTE[1], m)
    f = fluff(a, 71, 109 - t * 0.3, 11, 8, 3, 12, 0.4)
    m = a.puff(f, DOWNY, 8, sep=INK, full=True, bias=0)
    for x, y in ((66, 111), (73, 113), (70, 106)):
        a.line([(x, y), (x - 1, y + 3)], DOWNY[1], m)


def trunk(a: Rig, puff: float = 0) -> np.ndarray:
    """가슴을 내민 몸통과 솜 잠방이"""
    p = puff
    m = slab(a, [(66, 58), (52 - p, 72), (48 - p * 1.6, 88), (54 - p, 104), (70, 116), (94, 118), (112 + p, 106), (118 + p, 90), (110, 72), (92, 58)], BAY, 24)
    scallop(a, m, BAY, 10, 8, -6)
    return m


def drawers(a: Rig, puff: float = 0) -> None:
    """외다리 위를 덮는 솜 잠방이"""
    m = a.puff(fluff(a, 88, 113, 18 + puff, 12 + puff * 0.5, 4, 16), DOWNY, 12, sep=INK, full=True)
    for x, y in ((78, 114), (86, 118), (94, 116), (84, 108), (99, 110), (91, 109)):
        a.line([(x, y), (x + 0.6, y + 4)], DOWNY[1], m)
        a.line([(x + 1, y + 1), (x + 2, y + 4)], DOWNY[4], m)


def saddle(a: Rig) -> None:
    """허리를 덮고 꼬리로 흘러내리는 금빛 깃"""
    for i, (x, y) in enumerate(((122, 84), (124, 92), (121, 99), (115, 78))):
        plume(a, [(98, 66 + i * 3), ((98 + x) / 2 + 3, (66 + y) / 2), (x, y)], [4.4, 4.6, 1], AMBER[:4] if i % 2 else GILT[:4])


def hackle(a: Rig, base: Pt, head: Pt, puff: float = 0, wide: float = 25) -> None:
    """금빛 목깃. 머리에서 어깨로 세 켜가 망토처럼 덮인다. 목이 뻗은 쪽을 따라간다"""
    dx, dy = base[0] - head[0], base[1] - head[1]
    n = math.hypot(dx, dy) or 1
    ux, uy = dx / n, dy / n
    px, py = -uy, ux
    if px < 0:
        px, py = -px, -py
    part(a, [head, ((head[0] + base[0]) / 2, (head[1] + base[1]) / 2), base], [11, 13 + puff, 19 + puff], GILT)
    for tier, (at, w, ln, k) in enumerate(((0.92, wide, 21, 9), (0.62, wide * 0.74, 19, 8), (0.34, wide * 0.52, 17, 7))):
        cx, cy = head[0] + dx * at, head[1] + dy * at
        order = sorted(range(k), key=lambda i: -abs(i - (k - 1) / 2))
        for i in order:
            u = (i - (k - 1) / 2) / ((k - 1) / 2)
            sag = 1 - 0.34 * u * u
            r = (cx + px * u * w * 0.62, cy + py * u * w * 0.62)
            t = (cx + px * u * (w + puff * 1.6) + ux * ln * sag, cy + py * u * (w + puff * 1.6) + uy * ln * sag)
            mid = ((r[0] + t[0]) / 2 + px * u * 2, (r[1] + t[1]) / 2 + py * u * 2)
            plume(a, [r, mid, t], [3, 4, 0.9], AMBER[:4] if (i + tier) % 2 else GILT[:4])


def towel(a: Rig, x: float, y: float, rot: float, swing: float = 0, fly: bool = False) -> None:
    """목에 두른 흰 수건. 끝에 푸른 줄이 둘 있다. (x, y)는 목 앞의 매듭"""
    a.push(rot, (0, 0), (x, y))

    def end(pts: Sequence[Pt]) -> None:
        m = part(a, pts, [4, 5.4, 5.8, 5.4][: len(pts)], TOWEL, 0.08)
        (qx, qy), (ex, ey) = pts[-2], pts[-1]
        n = math.hypot(ex - qx, ey - qy)
        x0, y0 = own(a)
        run = (x0 - ex) * (ex - qx) / n + (y0 - ey) * (ey - qy) / n
        a.fill(m & ((np.abs(run + 0.4) < 0.9) | (np.abs(run - 2.8) < 0.9)), BLUE[3])

    if fly:
        # 어깨 뒤로 나란히 나부낀다. 위로 솟으면 토끼 귀로 보인다
        a.push(-rot, (0, 0), (0, 0))
        end([(12, 2), (23, -4), (33, 1), (44, -4 + swing)])
        end([(10, 7), (20, 5), (29, 13), (39, 10 + swing)])
        a.pop()
    else:
        end([(5, 2), (9 + swing * 0.5, 14), (10 + swing, 25)])
        end([(0, 2), (-1 + swing * 0.6, 12), (-2 + swing * 1.3, 21)])
    # 나부낄 때는 뒤로 감아 올린 쪽을 그리지 않는다. 볏 너머로 흰 혹처럼 솟는다
    m = part(a, *(([(-7, -4), (-2, 1), (8, 3)], [4, 5, 4.6]) if fly else ([(-9, -5), (-4, 1), (6, 3), (15, -1), (16, -10)], [4, 5.4, 5.8, 5.4, 4.6])), TOWEL, 0.06)
    for p, q in (((-5, -2), (4, 3)), ((6, 1), (16, 0)), ((10, 5), (18, 2)), ((-3, 3), (3, 6))):
        a.line([p, q], TOWEL[1], m)
    blob(a, 2, 2, 5, 4.4, TOWEL, bias=0.1)
    a.line([(-1, 1), (3, 4)], TOWEL[1])
    a.pop()


def cock_head(a: Rig, x: float, y: float, rot: float, mood: str, gape: float = 0, flop: float = 0, wag: float = 0) -> None:
    """붉은 낯에 다섯 갈래 볏, 늘어진 수염볏. gape는 벌린 부리, flop은 볏이 쓰러진 쪽, wag는 수염볏이 흔들린 거리"""
    a.push(rot, (0, 0), (x, y))
    # 볏. 앞에서 뒤로 갈수록 눕는다
    m = a.shape([(-13, -6), (-12, -13), (0, -17), (12, -16), (20, -8), (18, 2), (4, -4)])
    for (bx, by), (tx, ty), w in (((-10, -10), (-14, -16), 3.4), ((-5, -14), (-7, -23), 4), ((3, -15), (4, -27), 4.4), ((11, -13), (15, -25), 4.2), ((17, -8), (24, -17), 3.6)):
        # 끝이 둥근 갈래라야 왕관으로 보이지 않는다
        tx += flop
        m |= along(a, [(bx, by), ((bx + tx) / 2, (by + ty) / 2), (tx, ty)], [w, w * 0.86, w * 0.55])[0]
    a.puff(m, CREST, 5, sep=INK, full=True, bias=0.06)
    for p, q in (((-7 + flop * 0.6, -21), (-6, -13)), ((3 + flop * 0.6, -24), (4, -13)), ((13 + flop * 0.6, -23), (12, -12))):
        a.line([p, q], RED[3], m)
    # 뒷머리의 금빛 깃과 붉은 낯
    m = blob(a, 3, 1, 15, 13.4, GILT, bias=0.02)
    for deg in range(100, -60, -20):
        a.line([polar((3, 1), deg, 10), polar((3, 1), deg - 10, 13.6)], GILT[1], m)
    # 매끈한 둥근 테로만 두면 금관이나 투구로 보인다. 뒤통수의 깃을 세운다
    for i, deg in enumerate((-10, 36, 12)):
        plume(a, [polar((3, 1), deg, 8), polar((3, 1), deg - 4, 14), polar((3, 1), deg - 12, 20)], [3, 3.6, 0.9], AMBER[:4] if i % 2 else GILT[:4])
    face = blob(a, -1.6, 1.6, 12.8, 11.4, MASK, bias=0.1, sep=RED[0])
    for u, v in ((-9, 8), (-4, 11), (3, 10), (8, 6), (6, 11), (9, 1)):
        a.tone(face & (np.hypot(*(np.array(own(a)) - np.array([[[u]], [[v]]]))) < 0.8), MASK, -1)
    # 흰 귓불
    blob(a, 10.6, 7, 3.4, 4.6, [IV[1], IV[2], IV[3], WHITE], bias=0.1)
    # 부리
    if gape:
        g = gape
        a.poly([(-9, 0), (-24, -2 - g * 0.3), (-20, 4 + g * 0.8), (-6, 10 + g * 0.3)], RED[0], INK, True)
        slab(a, [(-9, 5), (-16, 5 + g * 0.5), (-19, 3 + g * 0.6), (-12, 9 + g * 0.5), (-6, 9)], [ROSE[0], ROSE[1], ROSE[2]], 4)
        slab(a, [(-6, -4), (-14, -7 - g * 0.25), (-24, -5 - g * 0.45), (-29, 1 - g * 0.5), (-20, 0 - g * 0.12), (-8, 3)], HORN_K, 6, False, 0.06)
        slab(a, [(-6, 7), (-13, 7 + g * 0.5), (-23, 4 + g * 0.9), (-19, 10 + g), (-10, 13 + g * 0.5), (-4, 11)], HORN_K[:4], 5, False)
    else:
        # 낯과 만나는 자리까지 먹선을 두르면 두 눈 사이에 금이 간다
        a.puff(a.shape([(-9, 4), (-14, 6), (-20, 7), (-17, 11), (-9, 11)], False), HORN_K[:4], 5, sep=RED[0], full=True)
        b = a.puff(a.shape([(-8, -5), (-14, -5), (-23, -1), (-28, 6), (-27, 10), (-20, 6.6), (-8, 6)], False), HORN_K, 7, sep=RED[0], full=True, bias=0.06)
        a.line([(-15, -1), (-13, 0)], INK, b)
    # 수염볏 둘
    for u, v, r in ((-10, 13 + gape * 0.5, 4), (-3, 14 + gape * 0.3, 4.6)):
        w = part(a, [(u + 1, v - 3), (u + wag * 0.5, v + 3), (u + wag, v + 7)], [3, r, r * 0.9], CREST[:4], 0.08)
        a.line([(u + wag * 0.5 - 1, v + 1), (u + wag - 1, v + 6)], CREST[3], w)
    a.pop()
    far, near = KING_EYES[mood]
    a.push(rot * 0.5, (0, 0), (x, y))
    look(a, -9.4, -2.4, far, KING_C)
    look(a, 3, -1.4, near, KING_C)
    a.pop()


Tail = Sequence[tuple[Sequence[Pt], Sequence[float], Ramp]]


@dataclass(frozen=True)
class Pose:
    tilt: float = 0  # 몸통의 축. 왼쪽으로 기울면 음수
    hip: Pt = (82, 112)
    head: Pt = (61, 38)
    turn: float = 0
    mood: str = "tired"
    gape: float = 0
    flop: float = 0
    wag: float = 0
    puff: float = 0
    toe: float = 0
    twitch: float = 0
    tail: Tail | None = None  # 비우면 몸과 함께 기우는 꼬리
    sway: float = 0
    fan: float = 0
    # 팻말을 든 먼 날개: 팔꿈치, 손, 팻말의 기울기
    hold: tuple[Pt, Pt, float] = ((44, 92), (30, 100), -3)
    # 가까운 날개: 팔꿈치, 손목, 깃이 벌어지는 두 각, 길이. 비우면 접는다
    wing: tuple[Pt, Pt, float, float, float] | None = None
    scarf: tuple[float, bool] = (0, False)


def pose(row: int, name: str) -> Pose:
    """줄(꼿꼿이, 앞으로, 뒤로)과 칸으로 자세를 고른다. 왕의 규칙이 기울기를 읽게 하므로 세 줄은 축부터 다르다"""
    if row == 0:
        d = Pose()
        return {
            "idle": d,
            "breathe": replace(d, head=(61, 35), puff=2.6, sway=3, fan=5, mood="shut", wag=1, twitch=2, hold=((43, 90), (29, 96), -7)),
            "ready": replace(d, head=(60, 37), mood="keen", sway=2, fan=8, toe=2, hold=((38, 74), (23, 62), -16), wing=((106, 68), (118, 60), 68, -8, 37), wag=-1, twitch=3),
            "strike": replace(d, tilt=-15, hip=(80, 114), head=(38, 94), turn=-46, mood="keen", flop=-4, wag=-3, hold=((82, 60), (86, 50), 6), wing=((106, 66), (118, 56), 66, -8, 34), scarf=(-4, True), sway=-2),
            "cast": replace(d, tilt=5, head=(66, 36), turn=30, mood="strain", gape=11, puff=2, fan=6, wag=3, hold=((44, 98), (28, 106), -10), sway=2, scarf=(3, False)),
            "hurt": replace(d, tilt=7, head=(70, 38), turn=16, mood="strain", gape=4, flop=6, wag=5, hold=((44, 80), (32, 76), -24), wing=((108, 68), (119, 62), 48, -24, 32), sway=4, scarf=(5, False), toe=3),
        }[name]
    if row == 1:
        # 앞으로 쏠려 날개를 허우적댄다
        d = Pose(tilt=-33, hip=(67, 115), head=(25, 66), turn=-32, mood="panic", hold=((72, 62), (78, 52), 16), wing=((92, 82), (105, 78), 62, -8, 40), scarf=(-5, False), toe=-5, twitch=-3)
        return {
            "idle": d,
            "breathe": replace(d, head=(25, 62), turn=-27, puff=2, wing=((93, 88), (106, 92), 12, -52, 38), hold=((74, 61), (83, 53), 30), sway=3, fan=4, wag=-2, twitch=2),
            "ready": replace(d, head=(33, 57), turn=-6, mood="keen", hold=((66, 58), (66, 50), -4), wing=((88, 74), (98, 63), 100, 26, 44), sway=-3, fan=6, twitch=4),
            "strike": replace(d, tilt=-40, hip=(69, 117), head=(26, 112), turn=-56, mood="keen", flop=-4, wag=-3, hold=((72, 74), (80, 60), 22), wing=((92, 90), (103, 82), 72, 0, 42), scarf=(-4, True), toe=-8),
            "cast": replace(d, head=(34, 60), turn=16, mood="strain", gape=11, puff=2, wag=3, wing=((92, 86), (105, 84), 40, -28, 38), sway=2),
            "hurt": replace(d, tilt=-28, head=(37, 58), turn=10, mood="strain", gape=4, flop=6, wag=5, hold=((74, 62), (86, 55), 42), wing=((94, 92), (104, 100), -10, -66, 38), sway=4, scarf=(4, False)),
        }[name]
    # 뒤로 넘어가 꼬리깃으로 버틴다
    d = Pose(tilt=33, hip=(95, 116), head=(116, 45), turn=30, mood="panic", tail=PROP, hold=((80, 72), (60, 62), -30), wing=((100, 92), (87, 94), 178, 238, 40), scarf=(6, False), toe=9, twitch=4)
    return {
        "idle": d,
        "breathe": replace(d, head=(117, 42), puff=2, hold=((80, 70), (58, 56), -40), wing=((100, 88), (87, 86), 156, 216, 40), sway=2, wag=2, twitch=8),
        "ready": replace(d, head=(114, 43), turn=16, mood="keen", hold=((80, 68), (63, 55), -12), wing=((98, 84), (86, 77), 132, 194, 44), sway=2, fan=5),
        "strike": replace(d, tilt=22, head=(56, 68), turn=-22, mood="keen", flop=6, wag=-3, hold=((62, 104), (42, 114), -34), wing=((116, 74), (126, 64), 88, 14, 36), scarf=(-2, True), toe=3),
        "cast": replace(d, head=(114, 46), turn=50, mood="strain", gape=11, puff=2, wag=4, hold=((80, 78), (59, 72), -20), wing=((100, 94), (89, 100), 190, 250, 38)),
        "hurt": replace(d, tilt=38, hip=(97, 117), head=(122, 52), turn=38, mood="strain", gape=4, flop=4, wag=6, hold=((84, 72), (68, 56), -48), wing=((102, 88), (91, 83), 126, 190, 42), sway=-2, toe=13, twitch=9),
    }[name]


def dawncock(row: int, name: str) -> Big:
    a = Rig(KW, KH)
    d = pose(row, name)
    off = (d.hip[0] - 82, d.hip[1] - 112)

    def lean() -> None:
        a.push(0, (0, 0), off)
        a.push(d.tilt, (82, 112))

    def stand() -> None:
        a.pop()
        a.pop()

    lean()
    root, base = a.at(86, 78), a.at(80, 72)
    front = a.at(62, 76)
    if d.tail is None:
        tail(a, CASCADE, d.sway, d.fan)
    stand()
    if d.tail is not None:
        tail(a, d.tail, d.sway, d.fan)
    # ---- 팻말을 든 먼 날개
    elbow, hand, rot = d.hold
    back = hand[0] > 80  # 팔이 등 뒤로 넘어갔다
    for i in range(3):
        k = 0.3 + i * 0.3
        p = (elbow[0] + (hand[0] - elbow[0]) * k, elbow[1] + (hand[1] - elbow[1]) * k)
        plume(a, [p, polar(p, -80 - i * 8, 9), polar(p, -84 - i * 8, 17)], [3, 3.6, 1.2], VANE_FAR)
    m = part(a, [base if back else front, elbow, hand], [7, 5.8, 4.6], BAY[:4])
    scallop(a, m, BAY[:4], 7, 6)
    signboard(a, *hand, rot)
    fingers(a, *hand, 90 - rot, VANE_FAR)
    # ---- 다리와 몸
    standing(a, d.hip, d.toe)
    lean()
    trunk(a, d.puff)
    saddle(a)
    tucked(a, d.twitch)
    drawers(a, d.puff)
    if d.wing is None:
        folded_wing(a, d.puff)
    stand()
    if d.wing is not None:
        e, w, a0, a1, ln = d.wing
        pinion(a, root, e, w, a0, a1, ln)
    # ---- 목과 머리
    hackle(a, base, d.head, d.puff)
    hx, hy = d.head
    vx, vy = base[0] - hx, base[1] - hy
    n = math.hypot(vx, vy)
    lay = math.degrees(math.atan2(vy, vx)) - 62
    towel(a, hx + vx / n * 15 - vy / n * -3 - 6, hy + vy / n * 17 + 2, lay * 0.8, *d.scarf)
    cock_head(a, hx, hy, d.turn, d.mood, d.gape, d.flop, d.wag)
    plug(a, 5)
    a = finish(a, KFOOT)
    flourish(a, row, name, d)
    return a


def flourish(a: Big, row: int, name: str, d: Pose) -> None:
    """칸마다의 움직임 선과 흩어진 것"""
    hx, hy = d.head
    t = math.radians(d.turn)
    c, s = math.cos(t), math.sin(t)
    tip = (hx - 28 * c - 6 * s, hy - 28 * s + 6 * c)  # 부리 끝
    if name == "cast":
        # 울려 했는데 먼지 한 점만 나온다
        x, y = max(10, tip[0] - 9 * c), max(10, tip[1] - 11 * s - (22 if row == 1 else 6))
        over(a, lambda q: (q.ell(x, y, 4, 3.4, [IV[1], IV[2], IV[3]]), q.ell(x + 5, y - 2, 2.8, 2.4, [IV[2], IV[3]])))
        for u, v in ((-4, 7), (6, 6), (1, -7)):
            if x + u > 1 and y + v > 1:
                a.cv.px(int(x + u), int(y + v), IV[3])
    elif name == "strike":
        x, y = tip
        rays = [[polar((x, y), g, 6), polar((x, y), g, 12)] for g in (150, 185, 220, 262)]
        streak(a, rays, BRASS[3])
        streak(a, [[polar((hx + 6, hy + 4), g, 44) for g in range(96, 140, 7)]] if row != 1 else [[(4, 60), (7, 50), (12, 41)], [(14, 66), (16, 59), (20, 52)]])
    elif name == "hurt":
        bits = {
            0: ((30, 10, GILT), (114, 9, AMBER), (12, 128, JADE), (134, 14, None), (8, 20, None)),
            1: ((10, 22, GILT), (152, 84, AMBER), (12, 112, JADE), (26, 14, None), (8, 78, None)),
            2: ((66, 12, GILT), (146, 12, AMBER), (16, 104, JADE), (92, 14, None), (150, 36, None)),
        }[row]
        for i, (u, v, r) in enumerate(bits):
            g = 1 if i % 2 else -1
            if r is None:
                star(a, u, v, n=2)
            else:
                over(a, lambda q, u=u, v=v, g=g, r=r: plume(q, [(u - 6, v + 4 * g), (u, v), (u + 6, v - 4 * g)], [1.2, 3.2, 0.8], r[:4]))
    elif row and name in ("idle", "breathe"):
        # 진땀과 휘청이는 자취
        g = 6 if name == "breathe" else 0
        for u, v in (((10, 22 + g), (30, 12 + g // 2)) if row == 1 else ((144, 10 + g), (90, 8 + g // 2))):
            sweat(a, u, v)
        if row == 1:
            streak(a, [[(138, 62 + g * 5), (143, 57 + g * 5), (145, 50 + g * 5)], [(143, 70 + g * 5), (149, 65 + g * 5)]])
            streak(a, [[(6, 104), (4, 112), (6, 120)], [(12, 108), (11, 115)]])
        else:
            streak(a, [[(36, 112 - g * 3), (32, 107 - g * 3), (31, 100 - g * 3)], [(43, 119 - g * 3), (38, 116 - g * 3)]])
    elif name == "ready":
        wing = {0: [[(146, 8), (150, 13)], [(152, 20), (155, 27)]], 1: [[(132, 20), (137, 25)], [(140, 32), (144, 39)]], 2: [[(46, 92), (42, 88)], [(42, 80), (38, 74)]]}[row]
        streak(a, wing)


def fallen(name: str) -> Big:
    """벌렁 넘어져 한 다리가 하늘로 솟았다. 창피해서 팻말로 얼굴을 가린다"""
    a = Rig(KW, KH)
    b, ouch = name == "breathe", name == "hurt"
    p = 2.4 * b
    tail(a, SPREAD, -2 * b - 3 * ouch, 5 * b)
    # 하늘로 솟은 외다리
    ax, ay = (44 + 5 * b - 4 * ouch, 74 - 3 * ouch)
    m = part(a, [(48, 122), (41, 98), (ax, ay)], [5.4, 4.8, 4.6], SCUTE)
    for i in range(1, 8):
        y = 118 + (ay - 118) * i / 8
        x = np.interp(y, [ay, 98, 122], [ax, 41, 48])
        a.line([(x - 5, y + 1), (x, y - 0.6), (x + 5, y + 1)], SCUTE[1], m)
    part(a, [(ax + 3, ay + 8), (ax + 7.6, ay + 8), (ax + 10, ay + 11)], [2.2, 1.6, 0.7], SCUTE[1:4])
    spread = 8 if ouch else -3 * b
    for deg, ln, w in ((20 - spread, 19, 2.9), (150 + spread, 23, 3.3), (62 - spread * 0.4, 22, 3.3), (106 + spread * 0.3, 24, 3.5)):
        t = polar((ax, ay), deg, ln)
        q = part(a, [(ax, ay), polar((ax, ay), deg, ln * 0.5), t], [4, w + 0.4, w], SCUTE)
        for k in (0.45, 0.7):
            c = polar((ax, ay), deg, ln * k)
            a.line([polar(c, deg + 90, 4), polar(c, deg - 90, 4)], SCUTE[1], q)
        part(a, [polar(t, deg, 1.6), polar(t, deg - 14, 4.4), polar(t, deg - 26, 6.6)], [2.1, 1.6, 0.7], [HAIR[1], HAIR[2], IV[1], IV[2]])
    a.push(0, (0, 0), (-28, 5))
    a.push(98, (82, 112))
    root, base = a.at(80, 78), a.at(80, 72)
    trunk(a, p)
    tucked(a, 3 * b + 5 * ouch)
    drawers(a, p)
    folded_wing(a, p)
    a.pop()
    a.pop()
    # ---- 머리와 수건
    head = (123, 129)
    hackle(a, base, head, p * 0.6, 21)
    towel(a, 108, 134, -78, 0)
    # 목 뒤로 돌아 나온 수건 끝이 눈알로 보여 목깃으로 덮는다
    for i, (u, v) in enumerate(((94, 106), (90, 112), (89, 119))):
        plume(a, [(110, 119 + i * 2), ((110 + u) / 2, (118 + v) / 2 + 1), (u, v)], [4, 4.6, 1], AMBER[:4] if i % 2 else GILT[:4])
    cock_head(a, *head, 62 if not ouch else 48, "strain" if ouch else "shut", 4 * ouch, 3 * b, 2)
    # ---- 팻말을 쥔 날개
    elbow, hand, rot = ((82, 92), (99, 88), 78) if ouch else ((80, 96 - b), (97, 104 - 2 * b), 104 - 3 * b)
    signboard(a, *hand, rot)
    for i in range(4):
        k = (root[0] + (elbow[0] - root[0]) * i / 4, root[1] + (elbow[1] - root[1]) * i / 4)
        plume(a, [k, polar(k, 200, 10), polar(k, 206, 18)], [3.4, 4.2, 2], VANE)
    m = part(a, [root, elbow, hand], [7.6, 6, 4.6], BAY, 0.06)
    scallop(a, m, BAY, 7, 6)
    fingers(a, *hand, 90 - rot, VANE)
    plug(a, 5)
    a = finish(a, KFOOT)
    if ouch:
        star(a, 146, 74, n=2)
        star(a, 78, 74)
        streak(a, [[(18, 52), (14, 47)], [(28, 45), (26, 39)], [(60, 48), (64, 43)]])
    elif b:
        streak(a, [[(24, 48), (20, 44)], [(66, 52), (70, 48)]])
    return a


def charm() -> Cv:
    """붉은 닭 볏 위로 떠오르는 해. 24x24"""
    a = Rig(24, 24)
    for g in (12, 51, 90, 129, 168):
        part(a, [polar((12, 9), g, 5.6), polar((12, 9), g, 8)], [0.9, 0.7], [FIRE[2], FIRE[3]])
    blob(a, 12, 9, 5.6, 5.6, [FIRE[2], FIRE[3], BRASS[3], FIRE[4]], bias=0.14)
    # 위로 갈수록 밝히면 불길로 보인다. 갈래마다 둥근 끝에만 빛을 한 점 준다
    red = [RED[1], RED[2]]
    m = a.shape([(2, 17), (22, 17), (21, 21), (17, 22.6), (12, 21.4), (7, 22.6), (3, 21)])
    for x, y in ((3.6, 15.4), (7.8, 12.6), (12, 11.4), (16.2, 12.6), (20.4, 15.4)):
        m |= along(a, [((x * 3 + 12) / 4, 19), (x, y)], [1.5, 1.5])[0]
    a.puff(m, red, 3, sep=INK, full=True, bias=0.3)
    for x, y in ((3, 15), (7, 12), (11, 11), (16, 12), (20, 15)):
        a.stamp(x, y, [(0, 0), (0, 1)], RED[3])
    for x in (6, 10, 14, 18):
        a.line([(x, 16.4), (x, 18)], RED[0], m)
    return finish(a, 23).cv


# ================================================================ 저장
MOBS: dict[str, Callable[[int], Big]] = {
    "gamecock": gamecock, "silkie": silkie, "silkie+1": silkie_lit, "vanecock": vanecock, "vanecock+1": vanecock_far, "gongpan": gongpan,
}


def gallery(to: Path, small: Image.Image, big: Image.Image, icon: Image.Image) -> None:
    """밝은 바탕과 어두운 바탕, 1배, 검은 윤곽을 한 장에 모은다"""
    light, dark = "#606c3c", "#30281f"

    def black(im: Image.Image) -> Image.Image:
        px = np.array(im)
        px[px[:, :, 3] > 0] = rgba(INK)
        return Image.fromarray(px, "RGBA")

    to.mkdir(parents=True, exist_ok=True)
    page = Image.new("RGBA", (big.width * 2, small.height * 4 + big.height * 3 + 20), rgba(dark))
    page.paste(flat(small, 4, light), (0, 0))
    x = small.width * 4 + 10
    page.paste(flat(small, 3, dark), (x, 0))
    y = small.height * 3 + 6
    page.paste(flat(small, 1, light), (x, y))
    page.paste(flat(black(small), 1, light), (x + small.width + 10, y))
    page.paste(flat(icon, 8, light), (x + small.width * 2 + 20, y))
    page.paste(flat(icon, 1, dark), (x + small.width * 2 + 230, y))
    y = small.height * 4 + 10
    page.paste(flat(big, 2, dark), (0, y))
    page.paste(flat(big, 1, light), (0, y + big.height * 2 + 10))
    page.paste(flat(black(big), 1, light), (big.width, y + big.height * 2 + 10))
    page.convert("RGB").save(to / "all.png")
    for i in range(0, 6, 2):
        flat(small.crop((0, i * FH, small.width, (i + 2) * FH)), 6, dark if i == 2 else light).convert("RGB").save(to / f"mobs_{i}.png")
    for r, cols in enumerate(COLS):
        for s in range(0, len(cols), 3):
            flat(big.crop((s * KW, r * KH, (s + 3) * KW, r * KH + KH)), 4, dark if r % 2 else light).convert("RGB").save(to / f"king_{r}_{s}.png")


def main() -> None:
    mobs = {n: [draw(f).cv for f in range(5)] for n, draw in MOBS.items()}
    kings = [[(fallen(n) if r == 3 else dawncock(r, n)).cv for n in cols] for r, cols in enumerate(COLS)]
    small, big, icon = sheet(list(mobs.values()), FW, FH), sheet(kings, KW, KH), charm().im
    if "--preview" in sys.argv:
        gallery(Path(sys.argv[sys.argv.index("--preview") + 1]), small, big, icon)
    for n, row in mobs.items():
        for f, cv in enumerate(row):
            # 날아 차는 공격 칸만 잠깐 뜬다
            inspect(f"{n} {f}", cv, FOOT, 4 if f == 3 else 0)
    for r, cols in enumerate(COLS):
        for n, cv in zip(cols, kings[r]):
            inspect(f"dawncock {r} {n}", cv, KFOOT)
    for im in (small, big, icon):
        assert not off_palette(im), f"팔레트 밖 색 {off_palette(im)}"
    top = int(np.nonzero(np.array(kings[0][0].im)[:, :, 3])[0].min())
    save(small, "mobs_roostyard.png", {"fw": FW, "fh": FH, "rows": list(mobs)})
    save(big, "boss_dawncock.png", {
        "fw": KW, "fh": KH, "ox": 80, "oy": KFOOT + 1, "tall": KFOOT + 1 - top,
        "rows": [{c: i for i, c in enumerate(cols)} for cols in COLS],
    })


if __name__ == "__main__":
    main()
