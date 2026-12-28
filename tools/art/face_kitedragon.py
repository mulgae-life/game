"""연 날리는 용의 대화창 얼굴.

실행: python3 tools/art/face_kitedragon.py [--preview 폴더]
결과: public/assets/face_kitedragon.png(72x72, normal·abash), sheets/faces_kitehill.json(표정 순서)
색과 장식은 den_kitehill.py의 몸 그림과 같다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np

from faces_boss import BL, BR, DI, FI, FOX, IV, LA, N, NI, PA, RED, ROSE, ST, TE, WA, WHITE, XX, YY, Bust, Mask, Ramp, area, curve, hues, oval, put
from pix import INK, PAL

At = Callable[..., tuple[float, ...]]
Pt = Sequence[float]

GLOW = PAL["glow"][0]
JADE = [WA[0], TE[0], TE[1], TE[2], TE[3]]
BELLY = [BR[1], BR[2], BR[3], FI[4]]
FLUSH = [RED[0], ROSE[0], ROSE[1], ROSE[2], GLOW]
CORAL = [RED[0], RED[1], RED[2], RED[3], FOX[3]]
SNOW = [NI[4], ST[3], ST[4], WHITE]
HORN = [DI[2], PA[1], PA[3], GLOW]
ROPE = [DI[3], PA[2], IV[3], WHITE]
WOOD = [LA[0], LA[2], LA[3], LA[4], FOX[2]]
THREAD = [ST[2], IV[2], IV[3], WHITE]
CLAW = [IV[1], IV[2], IV[3], WHITE]
INNER = (XX > 0) & (XX < N - 1) & (YY > 0)  # 칸 가장자리에 외곽선이 설 자리를 남긴다

# K 먹선, w 흰자, g 흰자의 그늘, d j l 눈꺼풀의 어두운 쪽에서 밝은 쪽
EYE = {"K": INK, "w": WHITE, "g": IV[2], "d": JADE[2], "j": JADE[3], "l": JADE[4]}
EYE_RED = {**EYE, "d": FLUSH[2], "j": FLUSH[3], "l": FLUSH[4]}
# 윗눈꺼풀이 반쯤 내려오고 바깥으로 처져야 얕보지 않고 점잖게 굽어본다
CALM = [
    "....ddddddd.....",
    "..ddllllljjdd...",
    ".dlllljjjjjjjd..",
    "djjjjjjjjjjjjjd.",
    "KKKKKKKKKjjjjjd.",
    "KKKKKKKKKKKKKK..",
    "KwKwwKKKwwKKKKKK",
    "KwKwKKKKwwwwwwK.",
    "KwKKKKKKwwwwwwK.",
    "KwKKKKKKwwwwwgK.",
    "KwKKKKwKwwwwwgK.",
    ".KwKKKKwwwwwgK..",
    "..KwwwwwwwggK...",
    "...KKKKKKKKK....",
]
CALM_FAR = [
    "...ddddd....",
    ".ddllljjdd..",
    "dlljjjjjjjd.",
    "djjjjKKKKKK.",
    "KKKKKKKKKKKK",
    "KKKKKKwwwwK.",
    "KKwwKKwwwwK.",
    "KKwKKKwwwwK.",
    "KKKKKKwwwgK.",
    ".KKKKwwwwgK.",
    ".KwKKwwwgK..",
    "..KKKKKKK...",
]
# 헛기침하면서 누가 봤는지 한쪽 눈으로 살핀다
PEEK = [
    "....KKKKKKK.....",
    "..KKddjjjddKK...",
    ".KdjjjjjjjjjdK..",
    ".KKKKKKKKjjjjdK.",
    "KwwwwwwwKKKKKKK.",
    "KwKKKwwwwwwwwKK.",
    "KKwKKKwwwwwwwwK.",
    "KKKKKKwwwwwwwgK.",
    "KKKKKKwwwwwwwgK.",
    ".KKKKwwwwwwwgK..",
    ".KwwwwwwwwwggK..",
    "..KKwwwwwggKK...",
    "....KKKKKKK.....",
]
SHUT_FAR = [
    "...ddddd...",
    ".ddllljjdd.",
    "djjjjjjjjjd",
    "KjjjjjjjjjK",
    "KKjjjjjjjKK",
    "KKKKjjjKKKK",
    ".KKKKKKKKK.",
    "...KKKKK...",
]


def turn(deg: float, cx: float, cy: float, dx: float = 0, dy: float = 0) -> At:
    """(cx, cy) 둘레로 돌리고 옮기는 자리바꿈. 셋째 값은 그대로 넘긴다"""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return lambda x, y, *k: (cx + dx + (x - cx) * c - (y - cy) * s, cy + dy + (x - cx) * s + (y - cy) * c, *k)


def spot(p: Pt) -> tuple[int, int]:
    return math.floor(p[0] + 0.5), math.floor(p[1] + 0.5)


def lock(b: Bust, pts: Sequence[Pt], w: Sequence[float], ramp: Ramp, bias: float = 0.1, edge: str = INK) -> Mask:
    """굵기가 변하는 가닥 하나"""
    return b.form(b.strand(pts, w) & INNER, ramp, max(w), bias, edge, soft=1)


# ---------------------------------------------------------------- 갈기와 몸
def cloud(b: Bust, *puffs: tuple[float, float, float]) -> None:
    """둥근 덩이마다 소용돌이가 감긴 구름 갈기"""
    solid = np.zeros((N, N), bool)
    for x, y, r in puffs:
        solid |= oval(x, y, r, r)
    solid &= INNER
    b.sep(solid, INK)
    for x, y, r in puffs:
        m = b.form(oval(x, y, r, r) & solid, SNOW, r, 0.16, NI[3], soft=1)
        # 소용돌이의 줄 사이가 두 도트는 떨어져야 뭉개지지 않는다
        q, turns = [], 1.5 if r > 6.4 else 1.1
        for t in np.linspace(0, 1, 16):
            a, k = math.radians(-40 + t * turns * 360), r * 0.7 * (1 - t) + 0.8 * t
            q.append((x + 0.4 + math.cos(a) * k, y + 0.4 - math.sin(a) * k))
        b.line(q, NI[4], m)


def scales(b: Bust, m: Mask, spots: Sequence[Pt]) -> None:
    """드문드문 비치는 비늘. 온몸에 채우면 명암이 묻힌다"""
    for x, y in spots:
        x, y = spot((x, y))
        b.line([(x - 2, y - 1), (x - 1, y + 1), (x + 1, y + 1), (x + 2, y - 1)], JADE[1], m)
        for p in ((x - 1, y), (x, y)):
            if m[min(N - 1, p[1]), min(N - 1, p[0])]:
                b.px(JADE[4], p)


def torso(b: Bust) -> None:
    """목에서 가슴으로 내려오는 굵은 몸. 앞은 금빛 배다"""
    for y in (55, 62, 69, 76):
        b.form(area((58, y - 4, 1), (64, y - 4.6), (70.6, y - 9, 1), (69, y - 1), (65, y + 4), (58, y + 5, 1)) & INNER, CORAL, 4, 0.08, INK, soft=1)
    m = area((32, 80, 1), (33, 62), (36, 50), (48, 42), (57, 44), (61, 56), (62.6, 80, 1)) & INNER
    b.form(m, JADE, 13, 0.02, INK)
    front = area((28, 80, 1), (30, 60), (34, 44), (47, 44), (45, 56), (46, 66), (49, 80, 1)) & m
    b.form(front, BELLY, 9, -0.04, JADE[0])
    for y in (56, 61, 66, 71):
        b.line([(31, y - 1), (38, y + 1), (47, y - 2)], BR[0], front)
        b.line([(32, y), (37, y + 2)], BELLY[3], front)
    scales(b, m & ~front, [(51, 64), (58, 66), (54, 70)])


def back_mane(b: Bust, sway: float) -> None:
    lock(b, [(54, 19), (61, 11 - sway), (69, 13 - sway)], [4, 3.6, 0.6], SNOW)
    cloud(b, (66, 24, 4.4), (67, 38.6, 4), (65, 51, 4))


# ---------------------------------------------------------------- 머리
def antlers(b: Bust, h: At) -> None:
    """가지 셋 달린 사슴뿔 한 쌍"""
    for ramp, ways in (
        (HORN[:3], (([(27, 12), (31, 7), (31, 3)], [2, 1.7, 0.9]), ([(23, 8), (18, 8), (15, 5)], [1.8, 1.5, 0.8]), ([(30, 20), (27, 12), (22, 7), (22, 2)], [2.8, 2.4, 1.9, 0.9]))),
        (HORN, (([(41, 12), (38, 7), (39, 2)], [2.2, 1.8, 0.9]), ([(48, 7), (55, 7), (60, 3)], [2.2, 1.8, 0.8]), ([(38, 21), (41, 12), (48, 7), (50, 1)], [3.2, 2.8, 2.2, 0.9]))),
    ):
        for pts, w in ways:
            lock(b, [h(*q) for q in pts], w, ramp, 0.08)


def ear(b: Bust, h: At, droop: float) -> None:
    m = lock(b, [h(47, 24), h(56, 19 + droop * 0.5), h(65, 21 + droop)], [4, 4.8, 0.8], JADE, 0.06)
    b.fill(b.strand([h(52, 23), h(57, 21.4 + droop * 0.5), h(61, 22 + droop * 0.9)], [0.8, 1.6, 0.5]), ROSE[1], m)


def goatee(b: Bust, x: float, y: float, sway: float) -> None:
    for u, ln, lean in ((6, 9, 1), (-5, 9, -2), (0.6, 13, -1)):
        lock(b, [(x + u, y), (x + u + lean * 0.4 + sway * 0.4, y + ln * 0.55), (x + u + lean + sway, y + ln)], [3.4, 2.8, 0.5], SNOW)


HEAD = [(4.6, 35), (4.2, 28), (8.6, 23.4), (15, 23.4), (20, 25), (26, 20.6), (34, 17), (44, 17.6), (52, 24), (54, 34), (50.6, 43), (43, 48), (30, 49), (16, 48.4), (7, 44)]
MOUTH = [(5, 39), (12, 42), (22, 42.4), (33, 41.6), (41, 38.6), (46, 34)]
WAVER = [(5, 41), (12, 41.6), (22, 40.6), (28, 42), (34, 40.6), (40, 42), (47, 40.6)]


def head(b: Bust, h: At, mouth: Sequence[Pt]) -> Mask:
    m = b.form(area(*(h(*q) for q in HEAD)) & INNER, JADE, 14, 0.07, INK)
    # 아래턱은 배와 같은 금빛. 좁은 띠라 덩어리로 부풀리면 단계가 톱니처럼 갈라져 줄로 나눠 칠한다
    low = area(*(h(*q) for q in mouth), h(47.6, 41, 1), h(44, 60, 1), h(0, 60, 1), h(0, 42)) & m
    b.fill(low, BR[2])
    b.fill(b.strand([h(x, y + 2.4) for x, y in mouth], [1.3, 1.3]), BR[3], low)
    b.fill(low & ~np.roll(m, -3, 0), BR[1])
    b.line([h(*q) for q in mouth], INK, INNER)
    b.line([h(x, y + 1) for x, y in mouth[:-1]], INK, INNER)
    return m


def nostrils(b: Bust, h: At, ramp: Ramp) -> None:
    for x, y, r in ((6.6, 32, 2.7), (14, 32.4, 4.2)):
        p = h(x, y)
        n = b.form(oval(*p, r, r * 0.92) & INNER, ramp[2:], r, 0.16, ramp[2], soft=1)
        b.fill(oval(p[0] - 0.3, p[1] + 0.6, r * 0.5, r * 0.44), INK, n)


def fang(b: Bust, h: At, x: float, y: float, ln: float, w: float) -> None:
    m = area(h(x - w, y, 1), h(x + w, y, 1), h(x, y + ln, 1))
    b.sep(m, INK)
    b.fill(m, WHITE)
    b.fill(m & (XX > h(x, y)[0] + w * 0.4), IV[2])


def feelers(b: Bust, far: Sequence[Pt], near: Sequence[Pt]) -> None:
    """메기수염"""
    for q in (far, near):
        lock(b, q, [2, 1.9, 1.6, 0.8], BR[1:], 0.1)


def brows(b: Bust, far: Sequence[Pt], near: Sequence[Pt]) -> None:
    lock(b, far, [1.8, 2.7, 0.7], SNOW, 0.18)
    lock(b, near, [2.2, 3.3, 0.7], SNOW, 0.18)


# ---------------------------------------------------------------- 손과 얼레와 줄
def reel(b: Bust, x: float, y: float) -> None:
    """옆으로 뉘어 쥔 커다란 얼레. (x, y)는 실타래 가운데"""
    b.form(b.strand([(x + 8, y), (x + 30, y)], [2.4, 2.4]) & INNER, WOOD, 2.4, 0.1, INK, soft=1)
    b.form(oval(x - 14, y, 3, 3) & INNER, BR, 3, 0.1, INK, soft=1)
    m = b.form(area((x - 9, y - 7.6, 1), (x, y - 9.4), (x + 9, y - 7.6, 1), (x + 9, y + 20, 1), (x - 9, y + 20, 1)) & INNER, THREAD, 8, 0.14, INK)
    for u in (-5, -1, 3):
        b.line([(x + u, y - 10), (x + u + 0.6, y + 2), (x + u, y + 16)], IV[1], m)
    for u in (-9.6, 9.6):
        p = b.form(area((x + u - 2.4, y - 11, 1), (x + u + 2.4, y - 11, 1), (x + u + 2.4, y + 20, 1), (x + u - 2.4, y + 20, 1)) & INNER, [LA[1], *RED[1:]], 3, 0.06, INK, soft=1)
        for v in (-7, 0, 7):
            i, j = spot((x + u, y + v))
            b.fill(oval(i, j, 1.1, 1.1), BR[3], p)


def fist(b: Bust, x: float, y: float, arm: Sequence[Pt], thumb: bool = False) -> None:
    """감아쥔 손. (x, y)는 손 가운데. 입을 가린 손은 thumb로 엄지를 앞에 얹어야 주먹으로 읽힌다"""
    m = b.form(b.strand([*arm, (x + 2, y + 1)], [7.4, 6.4, 5]) & INNER, JADE, 6, 0.04, INK, soft=1)
    scales(b, m, [((arm[-1][0] + x) / 2 + 4, (arm[-1][1] + y) / 2 + 2)])
    for i, up in ((1.5, 0.4), (0.5, 1.6), (-0.5, 1.4), (-1.5, 0)):
        u = x + i * 4
        if not thumb:
            lock(b, [(u, y + 4), (u - 0.6, y + 9)], [1.6, 0.5], CLAW)
        lock(b, [(u + 0.8, y - 4 - up), (u, y + (2 if thumb else 4))], [2.5, 2.2], JADE, 0.14)
    if thumb:
        lock(b, [(x - 2, y + 4), (x - 8, y + 4)], [1.9, 0.6], CLAW)
        lock(b, [(x + 8, y + 7), (x + 4, y + 5), (x - 2, y + 3.8)], [3.4, 3, 2.4], JADE, 0.12)


def rope(b: Bust, pts: Sequence[Pt], w: float = 2.2) -> None:
    """꼬인 무명줄"""
    m = b.form(b.strand(pts, [w, w]) & INNER, ROPE, w, 0.16, INK, soft=1)
    s = curve(pts, n=30)
    gone = 0.0
    for p, q in zip(s, s[1:]):
        gone += math.hypot(*(q - p))
        if gone < 4:
            continue
        gone = 0
        ux, uy = (q - p) / math.hypot(*(q - p))
        b.line([(q[0] - uy * w - ux * 1.4, q[1] + ux * w - uy * 1.4), (q[0] + uy * w + ux * 1.4, q[1] - ux * w + uy * 1.4)], DI[4], m)


def puff(b: Bust, *spots: tuple[float, float, float]) -> None:
    """밑이 평평한 작은 구름"""
    m = np.zeros((N, N), bool)
    for x, y, r in spots:
        m |= oval(x, y, r, r)
    b.form(m & INNER & (YY <= spots[0][1] + spots[0][2] - 1), SNOW, 4, 0.12, INK, soft=1)


def sweat(b: Bust, x: int, y: int) -> None:
    b.grid(x, y, ["..b..", "..b..", ".wbB.", "wbbbB", "wbbbB", ".bBB."], {"w": WHITE, "b": BL[4], "B": BL[3]})


# ---------------------------------------------------------------- 표정
def normal() -> Bust:
    b = Bust()
    h = turn(0, 0, 0)
    puff(b, (7, 11, 4.4), (3.4, 12.6, 2.6), (11.4, 12.6, 2.4))
    back_mane(b, 0)
    torso(b)
    cloud(b, (59, 20, 5.4), (50, 53, 6), (59, 32, 7.4), (58, 46, 7.4))
    antlers(b, h)
    ear(b, h, 0)
    reel(b, 15, 67)
    fist(b, 34, 67, [(58, 82), (47, 76)])
    goatee(b, 24, 47, -1)
    m = head(b, h, MOUTH)
    scales(b, m, [(48, 28), (51, 32)])
    b.line([(44, 33), (46, 33), (48, 35)], INK)
    b.fill(oval(49, 39, 3, 2.4), ROSE[1], m)
    b.fill(oval(48.4, 38.4, 1.6, 1), ROSE[2], m)
    nostrils(b, h, JADE)
    for x, y, ln, w in ((15.6, 42.6, 5, 2), (32, 42.4, 6.4, 2.6)):
        fang(b, h, x, y, ln, w)
    b.grid(29, 22, CALM, EYE)
    b.grid(16, 23, CALM_FAR, EYE)
    brows(b, [(26.4, 20.4), (20.4, 19), (14, 25)], [(32, 20), (41, 17.6), (50, 26)])
    feelers(b, [(6, 40), (2.4, 42), (2, 48), (4.4, 54)], [(13, 41), (11, 46), (14, 51), (11.4, 57)])
    return b


def abash() -> Bust:
    b = Bust()
    h = turn(-5, 40, 40, 2, 2)
    back_mane(b, -2)
    torso(b)
    for v in (59, 67):
        rope(b, [(30, v - 6), (35, v + 1), (46, v + 3), (57, v + 1), (62, v - 3)])
    cloud(b, (60, 20, 5.4), (60, 32, 7.4), (59, 46, 7.4))
    # 뿔에도 줄이 두 바퀴 걸렸다
    rope(b, [(76, 4), (62, 10), (44, 13)], 1.5)
    antlers(b, h)
    for x, y in ((42, 11), (45.6, 8.4)):
        rope(b, [h(x - 2, y - 3), h(x + 2, y + 3)], 1.4)
    ear(b, h, 6)
    goatee(b, 30, 49, 1)
    m = head(b, h, WAVER)
    # 콧등부터 볼까지 한 덩이로 달아오른다. 토막토막 물들이면 때가 묻은 것으로 보인다
    p, q = h(6, 32), h(46, 36)
    k = np.clip(((XX - p[0]) * (q[0] - p[0]) + (YY - p[1]) * (q[1] - p[1])) / ((q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2), 0, 1)
    hot = m & (np.hypot(XX - p[0] - k * (q[0] - p[0]), YY - p[1] - k * (q[1] - p[1])) < 8 + 1.2 * np.sin(XX * 0.7))
    hues(b, hot | m & (XX < 22), JADE, FLUSH)
    nostrils(b, h, FLUSH)
    b.grid(*spot(h(29, 23)), PEEK, EYE_RED)
    b.grid(*spot(h(18, 24)), SHUT_FAR, EYE_RED)
    brows(b, [h(*q) for q in ((26.4, 17), (20, 18), (13, 23.6))], [h(*q) for q in ((32, 16.6), (41, 16.6), (51, 26.6))])
    # 헛기침 바람에 수염이 치켜 올라갔다
    feelers(b, [(8, 42), (3, 40), (2.6, 33), (6, 28)], [(18, 43), (25, 47), (26, 54), (22, 59)])
    fist(b, 14, 52, [(38, 82), (25, 68)], thumb=True)
    puff(b, (9, 66, 3.6), (5, 67, 2.4))
    sweat(b, 7, 12)
    return b


if __name__ == "__main__":
    put("kitedragon", [("normal", normal), ("abash", abash)], book="faces_kitehill")
