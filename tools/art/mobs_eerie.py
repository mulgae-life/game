"""으스스한 몹 네 종: 달걀귀신, 접동새, 그림자두꺼비, 늪메기.

실행: python3 tools/art/mobs_eerie.py
결과: public/assets/mob_<id>.png (48x48 다섯 칸. 그림자두꺼비만 48x72 다섯 칸 세 줄)
열: 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다.
"""
from __future__ import annotations

import math
from typing import Callable, Sequence

import numpy as np
from PIL import Image

from mob_kit import WHITE, Art, Pt, bag, check, cloth, done, paint, rim, sleeve
from pix import INK, PAL, save, sheet

P = PAL
IV, STEEL, NIGHT, WATER = P["ivory"], P["steel"], P["night"], P["water"]
VOID, PURPLE, LEAF, RED = P["void"], P["purple"], P["leaf"], P["red"]
BRASS, PAPER, ROSE = P["brass"], P["paper"], P["rose"]


# ---------------------------------------------------------------- 달걀귀신
SHELL = [PAPER[1], PAPER[2], PAPER[3], P["glow"][0], WHITE]
CLAW = {"Y": BRASS[3], "y": BRASS[2], "o": BRASS[1]}
FOOT = 69  # 72칸(그림자두꺼비)에서 발바닥 외곽선이 놓이는 줄
HEN_FOOT = ["...Yy...", ".YYyyoo.", "Yy.Yy.oo"]


def egg(f: int) -> Art:
    a = Art(48, 48)
    sp = IV[0]
    b = 1 if f == 1 else 0

    def leg(hip: Pt, knee: Pt, foot: Pt, far: bool = False, up: bool = False) -> None:
        """뒤로 꺾이는 닭다리. up이면 발을 들고 발가락을 편다"""
        c = [BRASS[0], BRASS[1]] if far else [BRASS[1], BRASS[2], BRASS[3]]
        a.limb([hip, knee], [1.7, 1.2], c, sep=INK, full=True)
        a.limb([knee, foot], [1.1, 1.0], c, sep=INK, full=True)
        x, y = foot
        if up:
            for dx, dy in ((-5, 0), (-4, 3), (0, 4)):
                a.line([(x - 0.4, y + 0.4), (x + dx, y + dy)], c[-1])
            a.px([foot], c[0])
        else:
            pal = {"Y": BRASS[2], "y": BRASS[1], "o": BRASS[0]} if far else CLAW
            a.grid(x - 4, 42, HEN_FOOT, pal)

    def body(x: float, y: float, rot: float, rx: float = 10.6, ry: float = 14.6, wear: float = 2.6, taper: float = 0.15) -> np.ndarray:
        """저고리를 걸친 달걀. wear는 깃이 만나는 높이, taper는 아래가 굵은 정도. 돌려주는 값은 껍데기 영역"""
        t = math.radians(rot)
        dx, dy = a.xx - x, a.yy - y
        u = dx * math.cos(t) + dy * math.sin(t)
        v = -dx * math.sin(t) + dy * math.cos(t)
        wide = rx * (1 + taper * v / ry)
        k = np.hypot(u / wide, v / ry)
        m = k <= 1
        a._sep(m, INK, True)
        # 빛 자리에서 멀어지는 동심원 명암과 오른쪽 아래의 되비침
        q = np.hypot(dx / rx + 0.36, (dy / ry + 0.4) * 0.92)
        idx = np.select([q < 0.6, q < 0.98, q < 1.26], [3, 2, 1], 0)
        a._put(m, a._tidy(m, idx), SHELL)
        paint(a, m & (np.hypot((dx + 0.42 * rx) / 2.2, (dy + 0.5 * ry) / 2.8) <= 1), WHITE)

        # 저고리: 앞이 트인 깃, 배를 두른 몸판
        c = -2.4
        neck = wear - np.abs(u - c) * 0.62
        coat = (np.hypot(u / (wide + 0.9), v / (ry + 0.6)) <= 1) & (v > neck) & (v < wear + 6.6)
        a._sep(coat, sp, True)
        s = (dx * 0.8 + dy * 0.45) / rx
        tone = np.select([s < -0.05, s < 0.5], [3, 2], 1)
        a._put(coat, tone, IV)
        paint(a, coat & (np.abs(v - neck - 2.4) < 0.55), IV[1])
        paint(a, coat & (v > wear + 5.4), IV[1])
        belt = coat & (v > wear + 3.6) & (v < wear + 5.6)
        a._put(belt, ((u + v) % 3 < 1.5).astype(int), [P["dirt"][2], P["dirt"][4]])
        return m

    def droop(p: Sequence[Pt], r: Sequence[float], far: bool = False) -> None:
        """땅에 끌릴 듯 긴 소매. 손은 끝내 나오지 않는다"""
        sleeve(a, p, r, [P["hair"][1], IV[0], IV[1]] if far else IV, INK, P["hair"][1] if far else sp)

    if f in (0, 1):
        droop([(14.5, 26 + b), (11, 31 + b), (9.6, 40 + b)], [2.4, 3, 3.8], True)
        leg((28, 36), (30, 39), (28, 42), True)
        leg((21, 36), (23, 39.4), (20, 42))
        body(23, 21 + b, -4)
        droop([(30.6, 25.4 + b), (35, 31 + b), (35.6, 41 + b)], [2.6, 3.6, 4.8])
    elif f == 2:
        bag(a, (18, 25), (6, 19), 10, 1.4, [P["hair"][1], IV[0], IV[1], IV[1]], INK, P["hair"][1])
        leg((30, 36), (33, 39), (31, 42), True)
        leg((22, 35), (18, 39), (12, 36), up=True)
        body(25, 20, -10)
        a.limb([(33, 24), (26, 27), (11.4, 21)], [2.5, 2.8, 1.6], IV, sep=INK, full=True)
        bag(a, (26, 27), (11, 21), 10, 2.4, IV, INK, sp)
        a.limb([(33, 24), (26, 27), (11.4, 21)], [2.5, 2.8, 1.6], IV, bias=0.2)
    elif f == 3:
        droop([(28, 24), (34, 17), (41, 9)], [2.4, 3, 3.8], True)
        leg((33, 33), (39, 36), (43, 40), True, True)
        leg((27, 33), (29, 38), (25, 42))
        body(20, 20, -72, 12.6, 16.6, 6, -0.12)
        droop([(30, 28), (36, 26), (44, 23)], [2.6, 3.6, 4.4])
    else:
        bag(a, (19, 25), (8, 17), 11, -1, [P["hair"][1], IV[0], IV[1], IV[1]], INK, P["hair"][1])
        leg((29, 35), (32, 39), (31, 42), True)
        leg((21, 34), (17, 37), (12, 35), up=True)
        m = body(27, 20, 16)
        crack = SHELL[0]
        for p, c in (
            ([(30, 11), (34, 12), (35, 16)], crack),
            ([(31, 15), (28, 17), (27, 20)], crack),
            ([(32, 5), (29, 8), (32, 11), (29, 14), (32, 17)], INK),
        ):
            a.line(p, c, m)
        droop([(34, 26), (39, 21), (42, 12)], [2.6, 3.4, 4])
    done(a)
    if f == 4:
        for x, y in ((20, 3), (34, 2), (15, 8)):
            a.px([(x, y), (x + 1, y)], SHELL[2])
            a.px([(x, y + 1)], SHELL[0])
    return a


# ---------------------------------------------------------------- 접동새
GHOST = [STEEL[1], STEEL[2], IV[2], IV[3]]  # 흰 소복. 그늘만 차갑다
ASH = [STEEL[0], STEEL[1], STEEL[2], STEEL[3]]
CREST = [NIGHT[0], NIGHT[1], NIGHT[1], NIGHT[2]]


def maiden(f: int) -> Art:
    a = Art(48, 48)
    b = 1 if f == 1 else 0

    def crest(p: Sequence[Pt], r: Sequence[float], sep: str | None = INK) -> None:
        """머리에서 길게 자란 검은 깃 한 가닥. 깃대에 푸른 윤이 돈다"""
        m = a.limb(p, r, CREST, sep=sep, full=True)
        a.line([(x - 0.4, y - q * 0.3) for (x, y), q in zip(p[:-1], r)], NIGHT[3], m)

    def quills(x: float, y: float, tips: Sequence[Pt], far: bool = False) -> None:
        """소매 끝에서 손가락처럼 갈라진 날개깃"""
        c = ASH[:3] if far else ASH
        part = [np.zeros((a.h, a.w), bool)]
        for i, (dx, dy) in enumerate(tips):
            part.append(a.limb([(x, y), (x + dx * 0.6, y + dy * 0.5), (x + dx, y + dy)], [1.6, 1.8, 0.6], c[1:], sep=c[0] if i else INK, full=True))
        edge = np.logical_or.reduce(part)
        a._sep(edge, INK, True)

    def foot(x: float, y: float, dx: float, far: bool = False) -> None:
        """힘없이 늘어진 새 발"""
        c = ROSE[0] if far else ROSE[1]
        a.line([(x, y - 3), (x + dx * 0.4, y + 1.6)], c)
        ex, ey = x + dx * 0.4, y + 2
        for q in (-1.6, 0.2, 2):
            a.line([(ex, ey), (ex + dx * 0.5 + q, ey + 2.6)], c if far else ROSE[2])

    def tail(root: Pt, *tips: Pt) -> None:
        """치마 밑으로 삐져나온 꽁지깃"""
        for t in tips:
            a.limb([root, t], [1.8, 1.4], ASH[:3], sep=INK, full=True)

    def rag(seed: float) -> Callable[[float], float]:
        return lambda u: 1.0 + 1.1 * math.sin(u * 13 + seed) + 0.6 * math.sin(u * 29 + seed * 2)

    def robe(left: Sequence[Pt], right: Sequence[Pt], chest: Sequence[Pt], collar: Sequence[Pt], ph: float) -> None:
        cloth(a, left, right, GHOST, 3.6, ph, rag(ph * 9), INK)
        m = a.poly(chest, GHOST[2], sep=GHOST[0])
        mid = sum(q[0] for q in chest) / len(chest)
        paint(a, m & (a.xx < mid + 1), GHOST[3])
        a.line(collar, GHOST[0], m)

    def head(x: float, y: float, mood: str = "sad") -> None:
        a.ell(x, y, 6.6, 6.2, ASH, sep=INK, full=True, bias=0.12)
        # 얼굴 앞쪽의 흰 깃
        a.ell(x - 2.6, y + 0.8, 3.6, 4, [STEEL[3], STEEL[4]], bias=0.3)
        if mood == "cry":
            # 벌린 부리 속은 울다 맺힌 피처럼 붉다
            a.poly([(x - 4, y), (x - 11, y - 1), (x - 9, y + 7), (x - 3, y + 6)], RED[0], sep=INK, full=True)
            a.limb([(x - 4, y + 4), (x - 8, y + 4)], [1.3, 0.8], [RED[2]])
            a.poly([(x - 3, y - 1), (x - 12, y - 4), (x - 11, y - 2), (x - 4, y + 1)], BRASS[2], sep=INK, full=True)
            a.line([(x - 5, y - 2), (x - 11, y - 4)], BRASS[3])
            a.poly([(x - 3, y + 6), (x - 9, y + 8), (x - 4, y + 8)], BRASS[1], sep=INK, full=True)
            a.stamp(x, y, [(-2, 1), (-1, 2), (-1, 3), (0, 4)], P["foxfire"][1])
            a.stamp(x, y, [(-4, -2), (-3, -3), (-2, -3), (-1, -2), (-1, -1)], INK)
        else:
            a.poly([(x - 5, y), (x - 9, y + 2), (x - 9, y + 4), (x - 5, y + 3)], BRASS[2], sep=INK, full=True)
            a.line([(x - 9, y + 4), (x - 5, y + 3)], BRASS[1])
            a.px([(x - 7, y + 1)], BRASS[3])
        if mood == "sad":
            a.stamp(x, y, [(i, j) for i in range(-4, 1) for j in range(-1, 2)], WHITE)
            a.stamp(x, y, [(-4, -1), (-3, -2), (-2, -2), (-1, -2), (0, -1), (1, 0), (-1, -1)], INK)
            a.stamp(x, y, [(-3, 0), (-2, 0), (-3, 1), (-2, 1)], INK)
            a.stamp(x, y, [(-3, 2), (-2, 2), (-1, 2), (0, 2)], STEEL[1])
            a.stamp(x, y, [(-1, 3), (-1, 4), (-1, 5)], P["foxfire"][1])
        elif mood == "hurt":
            a.stamp(x, y, [(-4, -2), (-3, -1), (-2, 0), (-3, 1), (-4, 2)], INK)

    def fringe(x: float, y: float, sway: float = 0) -> None:
        """얼굴 반을 덮는 앞깃과 정수리에 뻗친 깃"""
        crest([(x + 3, y - 4), (x + 9, y - 6), (x + 14, y - 4.6)], [2, 1.7, 0.5])
        crest([(x - 1, y - 6), (x + 3.4, y - 2), (x + 3.4 + sway * 0.5, y + 5), (x + 2 + sway, y + 11)], [1.4, 2.2, 1.8, 0.6])
        crest([(x - 1, y - 6.4), (x + 5, y - 4), (x + 6, y + 4), (x + 6 + sway, y + 10)], [1.8, 2.8, 2.6, 0.6], NIGHT[0])

    if f in (0, 1):
        tail((30, 27), (37, 34), (34, 35))
        crest([(25, 7 + b), (31, 13 + b), (34, 21 + b), (38, 27)], [4, 4.6, 3.4, 0.6])
        crest([(25, 8 + b), (30, 15 + b), (33, 24 + b), (35, 32)], [4, 4.4, 3, 0.6])
        foot(29.6, 31.4, -1.6, True)
        foot(22.6, 31.4, -1.6)
        robe([(20, 21 + b), (19, 26), (17, 33)], [(28, 21 + b), (31, 26), (34, 33)],
             [(20, 15 + b), (27, 15 + b), (29, 18 + b), (28, 23 + b), (20, 23 + b), (19, 18 + b)], [(24, 15 + b), (21, 19 + b), (20, 22 + b)], 0.1)
        quills(12, 24 + b, [(-4.6, 4), (-2.6, 6), (0, 6.4)])
        sleeve(a, [(21, 18 + b), (17, 22 + b), (12.6, 23.6 + b)], [2.2, 2.6, 3.2], GHOST, INK, GHOST[0], fold=0)
        head(20, 10 + b)
        sleeve(a, [(28, 18 + b), (30, 23 + b), (29.6, 29 + b)], [2.2, 2.6, 3.4], GHOST, INK, GHOST[0], fold=0.8)
        fringe(20, 10 + b)
    elif f == 2:
        crest([(24, 8), (32, 10), (38, 13), (45, 11)], [4, 3.8, 2.4, 0.6])
        crest([(24, 10), (31, 16), (38, 20), (45, 20)], [4, 4.2, 2.8, 0.6])
        foot(38, 30, 3, True)
        foot(33, 31, 3)
        robe([(19, 20), (21, 25), (26, 33)], [(28, 20), (33, 25), (42, 33)],
             [(18, 15), (26, 15), (30, 18), (30, 23), (19, 23), (17, 18)], [(22, 15), (19, 19), (19, 22)], 0.2)
        quills(8, 18.6, [(-5, 4), (-3, 6.4), (0, 6.4)], True)
        sleeve(a, [(20, 18), (14, 19), (8.6, 18)], [2, 2.4, 3], GHOST[:3], INK, GHOST[0], fold=0)
        head(17, 10)
        quills(16.6, 26, [(-5, 4), (-3, 6.4), (0, 6.4)])
        sleeve(a, [(27, 18), (22.6, 22.6), (17, 24.6)], [2.2, 2.8, 3.4], GHOST, INK, GHOST[0], fold=0)
        fringe(17, 10, 4)
    elif f == 3:
        crest([(29, 8), (36, 7), (41, 3), (46, 4)], [4, 2.8, 1.8, 0.6])
        crest([(29, 11), (36, 13), (41, 11), (46, 14)], [4.4, 3.4, 2, 0.6])
        crest([(30, 13), (35, 19), (40, 20), (45, 25)], [4, 3.4, 2, 0.6])
        foot(33, 31, 2, True)
        foot(28, 31, 2)
        robe([(24, 20), (23, 25), (21, 33)], [(32, 20), (34, 25), (38, 33)],
             [(23, 15), (30, 15), (33, 18), (32, 23), (23, 23), (22, 18)], [(27, 15), (24, 19), (23, 22)], 0.3)
        quills(13, 15, [(-8, -8), (-10, -4), (-10, 0)], True)
        sleeve(a, [(25, 18), (19, 17), (13, 14.6)], [2, 2.4, 3], GHOST[:3], INK, GHOST[0], fold=0)
        head(24, 10, "cry")
        quills(14, 24, [(-10, -3), (-12, 1), (-10, 5), (-6, 8)])
        sleeve(a, [(31, 18.6), (24, 23), (15, 24)], [2.2, 3, 3.8], GHOST, INK, GHOST[0], fold=0.8)
        fringe(24, 10, 3)
    else:
        crest([(31, 9), (34, 17), (32, 25), (26, 32)], [4, 4.6, 3, 0.6])
        crest([(31, 8), (38, 14), (38, 22), (34, 30)], [4, 4, 2.6, 0.6])
        foot(26, 31, -3, True)
        foot(20, 31, -3)
        robe([(25, 20), (22, 25), (17, 34)], [(34, 20), (35, 25), (33, 34)],
             [(25, 15), (32, 15), (35, 18), (34, 23), (24, 23), (24, 18)], [(28, 15), (26, 19), (25, 22)], 0.4)
        quills(12, 15, [(-5, -4), (-3, -6.4), (0.4, -6.4)], True)
        sleeve(a, [(26, 18.6), (19, 18.8), (12.6, 15.6)], [2, 2.4, 3], GHOST[:3], INK, GHOST[0], fold=0)
        head(28, 11, "hurt")
        quills(18, 25, [(-7, 2), (-7.4, -1), (-5, -4)])
        sleeve(a, [(33, 18), (27, 23.6), (19, 24.8)], [2.2, 2.8, 3.4], GHOST, INK, GHOST[0], fold=0.8)
        fringe(28, 11, -2)
    return done(a)


# ---------------------------------------------------------------- 그림자두꺼비
MURK = [VOID[0], VOID[1], VOID[2], PURPLE[1]]
MURK_FAR = [VOID[0], VOID[1], VOID[2]]


def shade(f: int, s: int) -> Art:
    """s는 부푼 단계 0~2. 머리는 조금, 배와 턱은 크게 부푼다"""
    a = Art(48, 72)
    base = FOOT - 1
    b = 1 if f == 1 else 0
    tall = [25, 43, 63][s] - b - {2: [3, 4, 6][s], 4: [1, 2, 3][s]}.get(f, 0)
    cx = {3: 24, 4: 26}.get(f, 25)
    lean = {2: -1, 3: -5, 4: 2}.get(f, -2 - s)
    bw, bh = [11, 16, 20.4][s] + (1 if f == 2 else 0), [8, 14, 21.6][s] - b * 0.5
    hw, hh = [9.4, 11.6, 13][s], [6.4, 7.4, 8.4][s]
    hx, hy = cx + lean, base - tall + hh + [2.6, 3.4, 4.2][s]
    tw, th = [8, 12.6, 17][s] * (1.08 if f == 2 else 1), [4.4, 8.4, 13.6][s]
    ty = hy + hh * 0.5 + th * 0.62
    lit, dim = NIGHT[4], NIGHT[2]

    def hind(side: int) -> None:
        """접어 앉은 뒷다리"""
        r = [4, 5.4, 6.6][s]
        x = min(cx + side * bw * 0.86, 45.4 - r * 0.86)
        c = MURK if side > 0 else MURK_FAR
        m = a.ell(x, base - r + 0.4, r * 0.86, r, c, sep=INK, full=True)
        m |= a.limb([(x + 1, base - 1), (max(2.4, x - r * 1.2), base - 0.6)], [1.6, 1.2], c, sep=INK, full=True)
        rim(a, m, lit if side > 0 else dim, low=base - 1)

    def wisp(x: float, y: float, h: float, bend: float, w: float) -> None:
        """등에서 피어오르는 어둠 한 가닥"""
        x = min(x, 44.4 - w - bend)
        m = a.limb([(x, y), (x + bend, y - h * 0.5), (x + bend * 0.2, y - h)], [w, w * 0.75, 0.5], MURK[1:], sep=INK, full=True)
        rim(a, m, NIGHT[3])

    def fore(x: float, y: float, fx: float, far: bool = False) -> None:
        r = [2, 2.7, 3.4][s]
        c = MURK_FAR if far else MURK
        fy = base - r * 0.7 + 0.2
        m = a.limb([(x, y), (x + (1 if not far else -1) * r * 0.6, (y + fy) / 2), (fx, fy)], [r, r * 0.9, r * 0.7], c, sep=INK, full=True)
        for d in (-1.5, -0.3, 0.9):
            m |= a.limb([(fx, fy), (fx + d * r, base - 0.4)], [0.9, 0.8], c[-2:], sep=INK if s else None)
        rim(a, m, dim if far else lit, low=base - [4, 1, 1][s])

    ph = [0, 1.2, 2.4, 3.4, 5][f]
    for i in range(2 + s):
        u = i / (1 + s)
        wisp(cx + bw * (0.5 + 0.42 * u), base - bh * (1.9 - 1.1 * u), [8, 13, 17][s] * (0.8 + 0.2 * math.sin(ph + i * 2)), 2 + math.sin(ph * 2 + i), 1.8 + s * 0.6)
    hind(-1)
    hind(1)
    m = a.ell(cx, base - bh, bw, bh, MURK, sep=INK, full=True)
    rim(a, m, lit, dim)
    fore(cx - bw * 0.5, base - bh * 0.8, cx - bw * 0.66, True)
    # 턱주머니
    m = a.ell(hx - 0.6, ty, tw, th, MURK, sep=INK, full=True, bias=0.14)
    if s:
        rim(a, m, NIGHT[3], VOID[2])
        # 팽팽하게 부푼 살의 윤
        a.line([(hx - tw * 0.72, ty + 1), (hx - tw * 0.62, ty - th * 0.3), (hx - tw * 0.44, ty - th * 0.5)], NIGHT[4], m)
    # 머리와 그 위로 솟은 눈두덩
    er = [3.2, 4, 5][s]
    eyes = [(hx - hw * 0.58, hy - hh * 0.74), (hx + hw * 0.5, hy - hh * 0.74)]
    m = np.zeros((a.h, a.w), bool)
    for x, y in eyes:
        m |= a.ell(x, y, er, er, MURK, sep=INK)
    m |= a.ell(hx, hy, hw, hh, MURK, sep=INK)
    rim(a, m, lit)
    # 입
    wide = hw * 0.84
    if f == 3:
        jaw = a.ell(hx - 1, hy + hh * 0.7, wide, hh * 0.7, [VOID[0]], sep=lit, full=True)
        paint(a, jaw & (a.yy > hy + hh * 1.1), PURPLE[1])
        a.limb([(hx, hy + hh * 1.05), (hx - hw * 0.8, hy + hh * 0.9), (4 + s * 0.6, hy + hh + 3 + s * 2)], [1 + s * 0.4, 1.6 + s * 0.6, 2.2 + s * 0.6], [PURPLE[1], PURPLE[2], PURPLE[3]], sep=INK, full=True)
    else:
        sag = {4: -1.6}.get(f, 1.4) * (1 + s * 0.4)
        my = hy + hh * 0.42
        a.line([(hx - wide, my - 1), (hx - wide * 0.5, my + sag), (hx + wide * 0.5, my + sag), (hx + wide, my - 1)], VOID[0])
        a.line([(hx - wide * 0.5, my + sag + 1), (hx + wide * 0.5, my + sag + 1)], dim)
    # 혹
    warts = [(cx + bw * u, base - bh + bh * v) for u, v in ((0.62, -0.62), (0.8, -0.2), (0.52, -0.28))]
    warts += [(hx + hw * u, hy + hh * v) for u, v in ((0.05, -0.6), (0.74, -0.12))]
    for i, (x, y) in enumerate(warts):
        wr = 0.8 + s * 0.35 + (i % 2) * 0.3
        a.ell(x, y, wr, wr, [PURPLE[1], PURPLE[2]], bias=-0.3)
    # 눈
    for i, (x, y) in enumerate(eyes):
        if f == 4:
            d = [1, 2, 2][s]
            q = 1 if i == 0 else -1
            for t in range(-d, d + 1):
                a.stamp(x, y, [(q * (d - abs(t)) - q, t)], WHITE)
            continue
        w = [1.7, 2.3, 3][s] + (0.5 if f == 3 else 0)
        # 자랄수록 눈꺼풀이 안쪽으로 내려와 사나워진다
        q = 1 if i == 0 else -1
        lid = a.yy > y + (a.xx - x) * q * [0, 0.35, 0.6][s] - [9, 1.4, 1][s]
        a.ell(x - 0.4, y, w, w, [WHITE], clip=lid)
        a.stamp(x, y, [(-1, 0), (0, 0)] if s else [(-1, 0)], INK)
    fore(cx + bw * 0.62, base - bh * 0.8, cx + bw * 0.44)
    return done(a)


# ---------------------------------------------------------------- 늪메기
SLICK = [STEEL[0], NIGHT[3], STEEL[2], STEEL[3]]
CREAM = [PAPER[0], PAPER[2], PAPER[3]]


def drowned(f: int) -> Art:
    a = Art(48, 48)
    b = 1 if f == 1 else 0
    dry = a.yy < 41.5

    def pool() -> None:
        a.ell(23.5, 40, 20.4, 4.4, [WATER[1], WATER[2]], bias=0.12)
        a.line([(7, 39), (13, 38)], WATER[3])
        a.line([(36, 38), (40, 39)], WATER[3])
        a.line([(10, 42), (15, 43)], WATER[3])

    def ring(x: float, w: float) -> None:
        """몸이 물을 가르는 자리의 물결"""
        a.line([(x - w - 2, 40), (x - w, 41), (x - w * 0.5, 42), (x + w * 0.5, 42), (x + w, 41), (x + w + 2, 40)], WATER[4])
        a.line([(x - w * 0.5, 43), (x + w * 0.7, 43)], WATER[3])

    def whisker(p: Sequence[Pt], far: bool = False, big: float = 1) -> None:
        """팔 노릇을 하는 긴 수염"""
        r = np.linspace(2, 0.7, len(p)) * big
        c = [NIGHT[2], NIGHT[3]] if far else [NIGHT[2], NIGHT[4], STEEL[3]]
        a.limb(p, list(r), c, sep=INK, full=True, tip=([ROSE[0], ROSE[1], ROSE[2]][: len(c)], 0.72))

    def fin(p: Sequence[Pt], root: Pt) -> None:
        m = a.poly(p, NIGHT[3], sep=INK, full=True)
        for q in p[1:]:
            a.line([root, q], STEEL[0], m)

    def trunk(p: Sequence[Pt], r: Sequence[float]) -> None:
        m = a.limb(p, r, SLICK, sep=INK, full=True, clip=dry)
        a.limb([(x - q * 0.34, y) for (x, y), q in zip(p, r)], [q * 0.62 for q in r], CREAM, clip=m, bias=0.1)
        for i, (dx, y) in enumerate(((6, 27), (8, 31), (5, 34), (8, 37))):
            a.stamp(p[1][0] + dx, y, [(0, 0), (1, 0)][: 1 + i % 2], NIGHT[2])

    def head(x: float, y: float, mood: str = "calm") -> None:
        """위아래로 눌린 넓적한 머리"""
        m = a.ell(x, y, 14, 7.6, SLICK, sep=INK, full=True, bias=0.08)
        if mood == "calm":
            a.ell(x - 1, y + 5, 12, 3.6, CREAM, clip=m)
            a.line([(x - 13, y + 1), (x - 8, y + 3), (x, y + 4), (x + 8, y + 3), (x + 12, y + 1)], INK, m)
            a.line([(x - 12, y), (x - 8, y + 2), (x, y + 3), (x + 8, y + 2), (x + 11, y)], ROSE[1], m)
            for dx in (-5, 2):
                a.limb([(x + dx, y + 7), (x + dx - 1, y + 10), (x + dx + 0.4, y + 13)], [0.9, 0.8, 0.5], [NIGHT[3]])
        else:
            h = 5.4 if mood == "roar" else 3
            a.ell(x - 1, y + 5.4, 12.4, h + 1.4, [ROSE[0], ROSE[1], ROSE[2]], sep=INK, full=True)
            g = a.ell(x - 1, y + 5.4, 10.6, h - 0.4, [RED[0]])
            a.ell(x - 1, y + 5.4 + h, 7, h * 0.7, [RED[2]], clip=g)
        for dx in (-7, 5):
            if mood == "hurt":
                a.stamp(x + dx, y - 3, [(-1, -1), (0, 0), (1, 1), (1, -1), (-1, 1)], INK)
            else:
                a.ell(x + dx, y - 3, 2.4, 2.4, [BRASS[2], BRASS[3]], sep=INK, full=True)
                a.stamp(x + dx, y - 3, [(-1, 0), (0, 0), (-1, 1), (0, 1)], INK)
                if mood == "calm":
                    # 반쯤 감긴 눈꺼풀
                    a.stamp(x + dx, y - 3, [(i, j) for i in range(-2, 3) for j in (-2, -1)], STEEL[1])
                    a.stamp(x + dx, y - 3, [(i, 0) for i in range(-2, 3)], INK)
        a.px([(x - 3, y - 1), (x, y - 1)], STEEL[0])

    def weed(p: Sequence[Pt], leaves: Sequence[Pt]) -> None:
        """머리에 걸린 물풀"""
        a.limb(p, [1.1] * len(p), [LEAF[2], LEAF[3]], sep=INK, full=True)
        # 이마로 늘어진 젖은 줄기
        (x, y), (x1, y1) = p[0], p[1]
        a.limb([(x1, y1), (x + 4, y + 2), (x + 4.4, y + 5)], [1, 1, 0.6], [LEAF[1], LEAF[3]], sep=INK, full=True)
        for x, y in leaves:
            a.px([(x, y), (x - 1, y + 1)], LEAF[3])
            a.px([(x - 1, y)], LEAF[4])

    pool()
    if f in (0, 1):
        whisker([(12, 20 + b), (5, 21 + b), (3.4, 28 + b), (6, 35), (10, 37)], True)
        fin([(31, 22 + b), (41, 21 + b), (42, 28 + b), (38, 33 + b)], (32, 30 + b))
        trunk([(26, 42), (25.6, 32 + b), (23, 20 + b)], [12.6, 12.2, 8.6])
        head(22, 15 + b)
        whisker([(33, 18 + b), (40, 21 + b), (41, 30 + b), (36, 36), (30, 34)])
        ring(26, 11)
        weed([(17, 7 + b), (24, 6 + b), (32, 9 + b), (35, 16 + b)], [(20, 5 + b), (28, 6 + b)])
    elif f == 2:
        whisker([(12, 30), (5, 28), (4, 34), (8, 38)], True)
        fin([(32, 30), (42, 27), (43, 33), (39, 38)], (32, 38))
        trunk([(26, 42), (25.6, 36), (24, 30)], [12.6, 12.2, 8.6])
        head(22, 25)
        whisker([(33, 28), (41, 24), (43, 15), (37, 9), (32, 13)])
        ring(26, 11)
        weed([(17, 17), (24, 16), (32, 19), (35, 26)], [(20, 15), (28, 16)])
    elif f == 3:
        whisker([(14, 19), (8, 14), (6, 8), (3, 4)], True)
        fin([(34, 24), (43, 20), (45, 28), (41, 34)], (34, 32))
        trunk([(29, 42), (28, 33), (25, 22)], [12.6, 12.2, 8.6])
        head(24, 16, "roar")
        whisker([(35, 21), (30, 30), (16, 33), (6, 29), (2.6, 23)], big=1.2)
        ring(29, 11)
        weed([(19, 8), (26, 7), (34, 10), (38, 16)], [(22, 6), (30, 7)])
    else:
        whisker([(18, 20), (11, 17), (9, 9), (4, 7)], True)
        fin([(34, 24), (43, 25), (43, 32), (39, 36)], (33, 32))
        trunk([(25, 42), (27, 33), (28, 22)], [12.6, 12.2, 8.6])
        a.pose(8, (28, 16), (0, 0))
        head(28, 16, "hurt")
        a.pose()
        whisker([(39, 21), (44, 24), (44, 31), (40, 34)])
        ring(26, 11)
        weed([(24, 7), (31, 7), (38, 11), (41, 18)], [(27, 6), (35, 8)])
        a.px([(8, 33), (5, 29), (12, 30)], WATER[4])
    return done(a)


# ---------------------------------------------------------------- 묶기와 검사
MOBS: dict[str, tuple[int, list[Callable[[int], Art]]]] = {
    "egg": (48, [egg]),
    "maiden": (48, [maiden]),
    "shade": (72, [lambda f, s=s: shade(f, s) for s in range(3)]),
    "drowned": (48, [drowned]),
}
# 떠 있는 몹의 땅과 발 사이 간격
FLOAT = {"maiden": (8, 14)}


def build(name: str) -> Image.Image:
    fh, rows = MOBS[name]
    return sheet([[fn(f).cv for f in range(5)] for fn in rows], 48, fh)


def main() -> None:
    made = {name: build(name) for name in MOBS}
    for name, im in made.items():
        check(name, im, MOBS[name][0], FLOAT.get(name, (0, 0)))
    for name, im in made.items():
        save(im, f"mob_{name}.png")


if __name__ == "__main__":
    main()
