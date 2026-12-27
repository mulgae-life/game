"""눈 벌판 매머드의 대화창 얼굴.

실행: python3 tools/art/face_mammoth.py [--preview 폴더]
결과: public/assets/face_mammoth.png(72x72, normal·warm), sheets/faces_snowfield.json(표정 순서)
색과 장식은 den_snowfield.py의 몸 그림과 같다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
import random
from collections.abc import Callable, Sequence

import numpy as np

from faces_boss import BL, BR, DI, FF, FI, FOX, IV, LA, NI, PA, RED, ROSE, SK, ST, WHITE, XX, YY, Bust, Mask, Ramp, area, curve, oval, put
from pix import INK, rgba

At = Callable[..., tuple[float, ...]]
Pt = Sequence[float]

SHAG = [LA[0], DI[0], DI[1], SK[0], SK[1]]
TUSK = [PA[1], PA[3], IV[3], WHITE]
TUSK_FAR = [PA[0], PA[1], PA[2], PA[3]]
DRIFT = [NI[4], BL[4], ST[4], WHITE]
ICE = [BL[3], BL[4], FF[3], WHITE]
INNER = (XX > 0) & (XX < 71) & (YY > 0)  # 칸 가장자리에 외곽선이 설 자리를 남긴다

# K 먹선, w 흰자, v 흰자의 그늘, G·g 눈동자, s·S 눈꺼풀, d 눈꺼풀의 주름
EYE = {"K": INK, "w": WHITE, "i": IV[3], "v": IV[2], "G": BR[2], "g": BR[1], "y": BR[3], "s": SK[2], "S": SK[1], "d": SK[0]}
# 눈꺼풀의 바깥쪽이 처져야 노려보지 않고 졸려 보인다
DROWSY = [
    "....dddddddd....",
    "..ddssssssSSdd..",
    ".dsssssssssSSSd.",
    "dssssssssssSSSSd",
    "dsssssssssSSSSSd",
    "dSssssssSSSSSSSd",
    "KKKSSSSSSSSSSSSd",
    "KwKKKKKSSSSSSSSd",
    "KwGKKKKKKKKSSSSd",
    "KwGKwwKKKGKKKKSK",
    "KwGKwKKKKGiiiKKK",
    ".KwGKKKKGyiivvK.",
    ".dKwGGGGyiivKKd.",
    "..dKKiiiivKKdd..",
    "...ddKKKKKdd....",
]
DROWSY_FAR = [
    "...dddddd...",
    ".ddsssssSdd.",
    "dssssssSSSSd",
    "dssssssSSSSd",
    "dSssssSSSSSd",
    "dSSSSSSSSSKK",
    "dSSSSSKKKKvK",
    "KSKKKKKKGivK",
    "KKGKwKKKGivK",
    "KwGKKKKKGivK",
    ".KKGGGGGiKK.",
    ".ddKKKKKKdd.",
]


def turn(deg: float, cx: float, cy: float, dx: float = 0, dy: float = 0) -> At:
    """머리를 (cx, cy) 둘레로 돌리고 옮기는 자리바꿈. 셋째 값은 그대로 넘긴다"""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return lambda x, y, *k: (cx + dx + (x - cx) * c - (y - cy) * s, cy + dy + (x - cx) * s + (y - cy) * c, *k)


def at_all(h: At, *pts: Pt) -> list[tuple[float, ...]]:
    return [h(*p) for p in pts]


# ---------------------------------------------------------------- 털과 얼음
def shag(b: Bust, m: Mask, ramp: Ramp, r: float, seed: int, ln: float, w: float, gap: tuple[float, float], bias: float = 0) -> None:
    """긴 털로 덮인 덩어리. 둥글게 부풀려 정한 명암을 따라 털 뭉치를 아래에서 위로 겹쳐 얹는다"""
    b.form(m, ramp, r, bias, INK)
    tone = np.zeros(m.shape, int)
    for i, c in enumerate(ramp):
        tone[(b.a == np.array(rgba(c), np.uint8)).all(-1)] = i
    rng = random.Random(seed)
    ys, xs = np.nonzero(m)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    for j in reversed(range(int((y1 - y0) / gap[1]) + 1)):
        for i in range(int((x1 - x0) / gap[0]) + 2):
            u = x0 + (i + (j % 2) * 0.5 - 0.25) * gap[0] + rng.uniform(-0.8, 0.8)
            v = y0 + j * gap[1] + rng.uniform(-1.4, 1.4)
            lean, k = (u - (x0 + x1) / 2) / (x1 - x0) * 5 + rng.uniform(-1.2, 1.2), rng.uniform(0.9, 1.2)
            x, y = round(u), round(v)
            if not (0 <= x < 72 and 0 <= y < 72 and m[y, x]):
                continue
            t = int(tone[y, x])
            lock = b.strand([(u, v), (u + lean * 0.3, v + ln * k * 0.55), (u + lean, v + ln * k)], [w, w * 0.95, 0.5]) & m
            # 뭉치의 선이 덩어리 밖으로 나가면 둘레의 먹선을 지운다
            b.sep(lock, ramp[max(0, t - 1)], m)
            b.form(lock, [ramp[t], ramp[min(len(ramp) - 1, t + 1)]], w, -0.28, soft=1)


def icicle(b: Bust, x: float, y: float, ln: float, w: float = 1.8) -> None:
    m = b.strand([(x, y), (x, y + ln * 0.5), (x, y + ln)], [w, w * 0.8, 0.5]) & INNER
    b.form(m, ICE, w, 0.1, INK, soft=1)
    b.line([(x - w * 0.4, y), (x - w * 0.4, y + ln * 0.5)], WHITE, m)


def drop(b: Bust, x: int, y: int) -> None:
    b.grid(x, y, ["..K..", ".KBK.", "KBBbK", "KwBbK", "KBbbK", ".KKK."], {"K": INK, "b": BL[3], "B": BL[4], "w": WHITE})


# ---------------------------------------------------------------- 등과 눈사람
def snowman(b: Bust, x: float, y: float, glad: bool) -> None:
    """등에 탄 눈사람. (x, y)는 머리 가운데"""
    b.form(oval(x, y + 11, 7, 6.6) & INNER, DRIFT, 7, 0.06, INK, soft=1)
    i, j = round(x), round(y)
    b.px(INK, (i - 2, j + 9), (i - 2, j + 12))
    b.form(oval(x, y, 6.6, 6) & INNER, DRIFT, 7, 0.34, INK, soft=1)
    # 양동이의 테가 챙처럼 넓으면 갓이나 중절모로 보인다
    pail = area((x - 4.6, y - 4.6, 1), (x - 2.6, y - 11.4, 1), (x + 4.4, y - 10.4, 1), (x + 5.8, y - 3.6, 1)) & INNER
    b.form(pail, ST[1:4], 4, 0.05, INK, soft=1)
    b.line([(x - 1, y - 9), (x - 2, y - 5)], ST[4], pail)
    rim = b.strand([(x - 4.6, y - 5), (x + 5.4, y - 5)], [1, 1]) & INNER
    b.form(rim, ST[2:], 1.2, 0.1, INK, soft=1)
    if glad:
        b.px(INK, (i - 4, j), (i - 3, j - 1), (i - 2, j), (i + 1, j), (i + 2, j - 1), (i + 3, j))
    else:
        b.px(INK, (i - 3, j - 1), (i - 3, j), (i + 2, j - 1), (i + 2, j))
    b.px(FOX[1], (i - 1, j + 2), (i - 2, j + 2), (i - 3, j + 2))
    b.px(FI[2], (i - 1, j + 1), (i - 2, j + 1), (i - 3, j + 1), (i - 4, j + 1), (i - 5, j + 1))
    b.px(INK, (i - 1, j + 4), (i, j + 4), (i + 1, j + 4), (i + 2, j + 3))


def back(b: Bust, glad: bool) -> None:
    m = area((22, 80, 1), (26, 58), (38, 46), (50, 34), (62, 29), (71, 31, 1), (71, 80, 1)) & INNER
    shag(b, m, SHAG[:4], 16, 4, 19, 3.6, (7, 10), 0.04)
    s = area((44, 36), (52, 28), (62, 25), (76, 27, 1), (76, 44, 1), (70, 47), (67.4, 40), (64, 44), (61, 38), (52, 43)) & INNER
    b.form(s, DRIFT, 5, 0.2, INK, soft=1)
    snowman(b, 62.6, 13.4, glad)


# ---------------------------------------------------------------- 머리
def ear(b: Bust, h: At, e: float = 0) -> None:
    m = area(*at_all(h, (48, 27), (55, 25 - e), (60.6, 29 - e), (62, 39), (58, 49), (52, 50), (48, 42))) & INNER
    shag(b, m, SHAG[1:], 7, 3, 9, 2.8, (6, 7), -0.05)
    b.form(area(*at_all(h, (50, 30), (54, 28.6 - e), (57.6, 32 - e), (57.4, 40), (53, 45), (50, 42))) & INNER, SK[:3], 5, -0.02, SHAG[0], soft=1)


def tusk(b: Bust, pts: Sequence[Pt], rr: Sequence[float], far: bool, marks: Sequence[int] = ()) -> None:
    m = b.strand(pts, rr) & INNER
    b.form(m, TUSK_FAR if far else TUSK, max(rr), 0.02, INK, soft=1)
    s = curve(pts)
    for i in marks:
        # 자란 결. 바깥쪽에서 가운데까지만 긋는다
        (x0, y0), (x1, y1) = s[i - 2], s[i + 2]
        n = math.hypot(x1 - x0, y1 - y0)
        nx, ny = -(y1 - y0) / n, (x1 - x0) / n
        x, y = s[i]
        b.line([(x, y), (x + nx * 3, y + ny * 3), (x + nx * 6, y + ny * 6)], PA[1], m)


def root(b: Bust, x: float, y: float, ln: float = 11) -> None:
    """상아 뿌리를 덮은 털"""
    for u in (-5.4, 5.4, 0):
        b.form(b.strand([(x + u, y - ln + 4), (x + u * 1.1, y - 1), (x + u * 1.2, y + 4)], [3, 3.2, 0.6]), SHAG[1:4], 3.2, 0, SHAG[0], soft=1)


def trunk(b: Bust, pts: Sequence[Pt], rr: Sequence[float], tip: bool) -> None:
    m = b.strand(pts, rr) & INNER
    b.form(m, SHAG, max(rr) + 1, -0.02, INK, soft=2)
    s = curve(pts)
    radius = np.interp(np.linspace(0, len(rr) - 1, len(s)), range(len(rr)), rr)
    acc = 0.0
    for i in range(6, len(s) - 4):
        acc += math.hypot(*(s[i] - s[i - 1]))
        if acc < 5:
            continue
        acc = 0
        d = s[i + 1] - s[i - 1]
        ux, uy = d / math.hypot(*d)
        x, y, r = *s[i], radius[i]
        # 코를 가로지르는 주름
        q = [(x - uy * r, y + ux * r), (x + ux * 1.4, y + uy * 1.4), (x + uy * r * 0.7, y - ux * r * 0.7)]
        b.step(b.strand(q, [0.8, 0.7, 0.5]) & m, SHAG, -1)
    if tip:
        d = s[-1] - s[-6]
        x, y = s[-1] + d / math.hypot(*d) * 1.6
        deg = math.degrees(math.atan2(d[1], d[0]))
        b.form(oval(x, y, 2.9, 4.2, deg) & INNER, ROSE, 4, 0, INK, soft=1)
        b.fill(oval(x + d[0] * 0.3, y + d[1] * 0.3, 1.2, 2, deg), INK)


def dome(b: Bust, h: At) -> None:
    m = area(*at_all(h, (31, 4), (41, 6), (49, 13), (53, 26), (52, 40), (45, 51), (30, 53), (17, 47), (11.6, 34), (12, 18), (20, 8))) & INNER
    shag(b, m, SHAG, 15, 5, 12, 3.2, (7, 8))
    # 털이 짧은 낯
    b.form(area(*at_all(h, (11, 24), (26, 20), (42, 21), (49, 30), (46, 41), (28, 47), (13, 41))), SK[:3], 9, -0.06, clip=m)


def fringe(b: Bust, h: At, tips: Sequence[Pt]) -> None:
    """눈을 덮은 앞머리. 정수리에서 갈라져 내려온다. tips는 뒤에서 앞으로 놓은 털끝"""
    for x, y in tips:
        ramp = SHAG[2:] if x < 29 else SHAG[1:4]
        q = at_all(h, (31 + (x - 31) * 0.3, 6), (31 + (x - 31) * 0.94, 6 + (y - 6) * 0.42), (x, y))
        b.form(b.strand(q, [3.4, 4.2, 0.7]) & INNER, ramp, 4, -0.05, INK if x < 16 or x > 44 else SHAG[0], soft=1)


def cap(b: Bust, h: At, melt: bool) -> None:
    """정수리에 얹힌 눈"""
    low = ((44, 11), (42, 9), (39, 14), (35, 9), (31, 11), (27, 8), (22, 13)) if not melt else ((44, 9), (41, 8), (39, 12), (36, 8), (30, 7), (27, 9))
    top = ((20, 8), (25, 3.4), (32, 1.4), (40, 3)) if not melt else ((26, 5), (31, 2.4), (37, 2), (42, 4))
    b.form(area(*at_all(h, *top, *low)) & INNER, DRIFT, 5, 0.12, INK, soft=1)


def smile_eye(b: Bust, h: At, x: float, y: float, r: float) -> None:
    q = at_all(h, (x - r, y + 2.4), (x - r * 0.6, y - 1), (x, y - 2.4), (x + r * 0.6, y - 1), (x + r, y + 2.4))
    b.fill(b.strand(q, [0.8, 1.2, 1.3, 1.2, 0.8]), INK)


# ---------------------------------------------------------------- 표정
def normal() -> Bust:
    b = Bust()
    h = turn(0, 34, 36)
    back(b, False)
    tusk(b, [(14, 44), (9, 54), (4, 50), (2.6, 41), (5, 33)], [3.4, 3.4, 3, 2.2, 0.6], True)
    b.form(area((18, 46), (42, 46), (44, 56), (36, 65), (22, 62)), SHAG, 7, -0.05, INK)
    ear(b, h)
    dome(b, h)
    b.grid(31, 22, DROWSY, EYE)
    trunk(b, [(26, 33), (21, 44), (20, 56), (17, 65), (6, 65)], [4.6, 7.4, 7, 5.4, 4], True)
    b.grid(10, 23, DROWSY_FAR, EYE)
    tusk(b, [(42, 47), (37, 55), (26, 58.6), (15, 55), (9.4, 46), (12, 36)], [4.6, 4.6, 4.2, 3.6, 2.7, 0.7], False, (14, 22, 30))
    root(b, 43, 47, 9)
    fringe(b, h, [(10.4, 28), (14, 23), (51, 36), (47, 27), (18.4, 25), (42, 23), (23.4, 30), (36, 24), (29.4, 29)])
    cap(b, h, False)
    icicle(b, 9.4, 27, 9)
    icicle(b, 50, 33, 11, 2)
    icicle(b, 26, 28, 6, 1.5)
    return b


def warm() -> Bust:
    b = Bust()
    h = turn(4, 34, 40, 3, 2)
    back(b, True)
    tusk(b, [(18, 46), (10, 56), (4, 52), (2.6, 44), (4, 37)], [3.4, 3.4, 3, 2.2, 0.6], True)
    ear(b, h, 1)
    dome(b, h)
    # 상아에 가리지 않게 상아 위아래로 입 속과 턱이 넘친다
    jaw = area((15, 44), (46, 41), (52, 46), (49, 59), (41, 69), (29, 71), (19, 66), (15, 56))
    b.form(jaw, SHAG, 7, -0.05, INK)
    maw = area((17, 44, 1), (40, 42, 1), (48, 47), (46, 57), (39, 65.6), (29, 67.6), (21, 63), (17.6, 54))
    b.sep(maw, INK)
    b.fill(maw, RED[0])
    b.form(oval(31, 61, 11.6, 11), ROSE, 7, 0.1, INK, clip=maw, soft=1)
    b.line([(32, 51), (31, 56), (31, 66)], ROSE[0], maw)
    smile_eye(b, h, 17, 30, 4.6)
    smile_eye(b, h, 38, 30, 6.4)
    b.form(oval(*h(42, 34.4), 3.8, 2), [ROSE[1], ROSE[2]], 3, 0.1, soft=1)
    fringe(b, h, [(8.4, 21), (12, 19), (51, 34), (47, 25), (18.4, 23), (42, 21), (23.4, 26), (37, 22), (30, 26)])
    trunk(b, [(28, 37), (19, 41), (10, 36), (7.4, 25), (9, 15), (8, 8)], [6.4, 7.6, 6.6, 5.4, 4.4, 3.8], True)
    tusk(b, [(46, 50), (41, 58), (29, 61.4), (17, 58), (10.6, 50), (12, 41)], [4.6, 4.6, 4.2, 3.6, 2.7, 0.7], False, (14, 22, 30))
    root(b, 47, 50, 10)
    cap(b, h, True)
    # 고드름은 짧아지고 끝마다 물방울이 떨어진다
    icicle(b, 53.4, 33, 5, 1.8)
    drop(b, 51, 42)
    drop(b, 53, 52)
    icicle(b, 30, 26, 3, 1.4)
    drop(b, 28, 32)
    drop(b, 52, 2)
    return b


if __name__ == "__main__":
    put("mammoth", [("normal", normal), ("warm", warm)], book="faces_snowfield")
