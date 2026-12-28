"""윷 던지는 말의 대화창 얼굴.

실행: python3 tools/art/face_yuthorse.py [--preview 폴더]
결과: public/assets/face_yuthorse.png(72x72, normal·glee), sheets/faces_yutfield.json(표정 순서)
색과 장식은 몸 그림(den_yutfield.py의 윷 던지는 말)을 따른다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np

from faces_boss import BL, BR, DI, FI, FOX, HA, IV, LA, PA, RED, ROSE, SK, TE, WHITE, XX, YY, Bust, Mask, Ramp, area, curve, grow, hues, oval, put
from pix import INK, PAL

Pt = Sequence[float]
At = Callable[..., tuple[float, ...]]

COAT = [IV[0], IV[1], IV[2], IV[3], WHITE]
COAT_FAR = [HA[2], IV[0], IV[1], IV[2]]
MUK = [INK, HA[0], HA[0], HA[1], HA[2]]  # 먹 얼룩. COAT와 단계가 짝을 이룬다
MANE = [INK, HA[0], HA[1], HA[2]]
SNOUT = [SK[1], SK[2], SK[3], PAL["glow"][0]]
CORD = [RED[1], RED[2], RED[3]]
BIRCH = [DI[0], DI[1], DI[2], DI[3]]
FLAT = [PA[2], PA[3], IV[3]]
SAEK = [[RED[1], RED[2], RED[3]], [BR[1], BR[2], BR[3]], [BL[2], BL[3], BL[4]], [IV[1], IV[3], WHITE], [TE[1], TE[2], TE[3]]]
INNER = (XX > 0) & (XX < 71) & (YY > 0)  # 칸 가장자리에 외곽선이 설 자리를 남긴다

# K 먹선, w 흰자, v 흰자의 그늘, b·B 눈동자, E·e·i 눈꺼풀
EYE = {"K": INK, "w": WHITE, "v": IV[2], "b": FOX[1], "B": FOX[2], "E": IV[3], "e": IV[2], "i": IV[1]}
SMUG = [
    "....KKKKKKKK....",
    "..KKEEEEEEEEKK..",
    ".KEEEEEEEEEEeeK.",
    "KEEEEEEEEEEeeeiK",
    "KeeeeeeeeeeeiiiK",
    "KKKKKKKKKKKKKKKK",
    "KwbKKKKwwwwwwwKK",
    "KwbKwKKwwwwwwvK.",
    ".KbbKKKwwwwwvK..",
    ".KwBBbwwwwwvK...",
    "..KKwwwwvvKK....",
    "....KKKKKK......",
]
SMUG_FAR = [
    "...KKKKK...",
    ".KKEEEEeKK.",
    "KEEEEEEEeiK",
    "KeeeeeeeiiK",
    "KKKKKKKKKKK",
    "KbKKKwwwwK.",
    "KbKwKwwwvK.",
    "KBbKKwwvK..",
    ".KBBwwvK...",
    "..KKKKK....",
]
# 눈동자가 윗눈꺼풀에 붙어야 물안경으로 보이지 않는다
JOY = [
    ".....KKKKKKK....",
    "...KKKKKKKKKKK..",
    "..KKKKKKKKKwwKK.",
    ".KKKKwwwKKKKwwKK",
    ".KwKKwwwKKKKwwwK",
    "KwbKKwwwKKKKbwwK",
    "KwbKKKKKKKKKbwwK",
    "KwbbKKKKKwwKbwwK",
    "KwbbKKKKKwwbbwvK",
    "KwBBbbKKbbbBBwvK",
    "KwwBBBBBBBBBwwvK",
    ".KwwBBBBBBBwwvK.",
    ".KKwwwwwwwwvvKK.",
    "..KKKwwwvvvKK...",
    "....KKKKKKK.....",
]
JOY_FAR = [
    "...KKKKK...",
    ".KKKKKKKKK.",
    ".KKKKKKwwKK",
    "KKKwwKKKwwK",
    "KbKwwKKKwwK",
    "KbKKKKKKbwK",
    "KbbKKKwKbwK",
    "KBbKKKKbbvK",
    "KBBbbbbBwvK",
    "KwBBBBBwvvK",
    ".KwwwwwvvK.",
    "..KKwvvKK..",
    "....KKK....",
]
# 콧김. 위가 볼록볼록해야 돌멩이로 보이지 않는다
PUFF = [
    "......wwww......",
    ".....wwwwwwww...",
    ".www.wwwwwwwww..",
    "wwwwwvwwwwwwwwww",
    "wwwwwwvwwwwvvwww",
    "wwwwwwwwwwvwwwwv",
    "EwwwwvwwwwwwwwEv",
    ".vEEv.vEwwEvvvv.",
    "........vvv.....",
]
PUFF_BIT = [".ww", "www", "wwv"]


def turn(deg: float, cx: float, cy: float, dx: float = 0, dy: float = 0, k: float = 0.93) -> At:
    """머리를 (cx, cy) 둘레로 k배 하고 기울여 옮기는 자리바꿈. 양수면 주둥이를 든다. 셋째 값은 그대로 넘긴다"""
    c, s = math.cos(math.radians(deg)) * k, math.sin(math.radians(deg)) * k
    return lambda x, y, *z: (cx + dx + (x - cx) * c - (y - cy) * s, cy + dy + (x - cx) * s + (y - cy) * c, *z)


def polar(p: Pt, deg: float, r: float) -> tuple[float, float]:
    """위가 90도인 방향으로 r만큼 옮긴 자리"""
    a = math.radians(deg)
    return p[0] + math.cos(a) * r, p[1] - math.sin(a) * r


def near(p: Pt) -> tuple[int, int]:
    return round(p[0]), round(p[1])


# ---------------------------------------------------------------- 갈기와 댕기
def tuft(b: Bust, pts: Sequence[Pt], w: float, bias: float = 0.1) -> None:
    b.form(b.strand(pts, [w, w, w * 0.8, 0.4]) & INNER, MANE, w, bias, INK, soft=1)


def ribbon(b: Bust, p: Pt, deg: float, c: int, ln: float) -> None:
    """넓적한 댕기 자락. 끝이 제비초리로 갈라진다"""
    for off, k in ((-24, 0.86), (12, 1)):
        d, e = deg + off, ln * k
        mid, tip, cut = polar(p, d, e * 0.5), polar(p, d, e), polar(p, d, e - 3.4)
        m = area((*polar(p, d + 90, 1.6), 1), polar(mid, d + 90, 3.2), (*polar(tip, d + 90, 4.2), 1), (*cut, 1), (*polar(tip, d - 90, 4.2), 1), polar(mid, d - 90, 3.2), (*polar(p, d - 90, 1.6), 1))
        b.form(m & INNER, SAEK[c], 4, 0.12, INK, soft=1)
        b.line([p, polar(p, d, e * 0.6)], SAEK[c][0], m & INNER)


def braid(b: Bust, pts: Sequence[Pt], k: int, w: float = 5.4, tail: float = 15) -> None:
    """색동 댕기를 넣어 땋은 갈기 한 가닥. k는 첫 빛깔"""
    acc, last, knots = 0.0, None, []
    for p in curve(pts, n=40):
        if last is not None:
            acc += math.hypot(*(p - last))
        last = p
        if not knots or acc >= 4.7:
            acc = 0.0
            knots.append(p)
    n = len(knots)
    (x0, y0), (x1, y1) = knots[-2], knots[-1]
    ribbon(b, (x1, y1), math.degrees(math.atan2(-(y1 - y0), x1 - x0)), k % 5, tail)
    # 머리 가닥과 댕기 가닥이 좌우로 엇갈려 눕는다. 한 줄로 꿰면 구슬 목걸이로 보인다
    for i in range(n - 1, -1, -1):
        x, y = knots[i]
        x2, y2 = knots[i + 1] if i < n - 1 else (2 * x - knots[i - 1][0], 2 * y - knots[i - 1][1])
        d = math.degrees(math.atan2(y2 - y, x2 - x))
        r = w * (1 - 0.25 * i / max(1, n - 1))
        s = 1 if i % 2 else -1
        q = polar((x, y), -d - 90 * s, r * 0.42)
        b.form(oval(*q, r * 1.1, r * 0.7, d - s * 42) & INNER, SAEK[(k + i // 2) % 5] if i % 2 else MANE[1:], r * 0.8, 0.12, INK, soft=1)
    b.form(oval(x1, y1, 4, 3.4) & INNER, SAEK[k % 5], 3.4, 0.12, INK, soft=1)


# ---------------------------------------------------------------- 목에 두른 것과 던진 윷
def jingle(b: Bust, x: float, y: float, r: float = 5.4) -> None:
    """말방울. (x, y)는 방울 가운데"""
    m = oval(x, y, r, r) & INNER
    b.form(m, BR, r, 0.1, INK, soft=1)
    b.line([(x - r, y), (x + r, y)], BR[0], m)
    i, j = near((x, y))
    b.px(INK, (i - 1, j + 2), (i, j + 2), (i + 1, j + 2), (i, j + 3), (i, j + 4))
    b.px(WHITE, (i - 2, j - 3), (i - 1, j - 3), (i - 2, j - 2))


def rope(b: Bust, pts: Sequence[Pt], clip: Mask, w: float = 3.2) -> None:
    """붉은 줄. 꼬인 골을 비스듬히 긋는다"""
    m = b.strand(pts, [w] * len(pts)) & clip & INNER
    b.form(m, CORD, w, 0.05, INK, soft=1)
    s = curve(pts, n=40)
    acc = 0.0
    for p, q in zip(s, s[1:]):
        acc += math.hypot(*(q - p))
        if acc >= 5:
            acc = 0.0
            u = (q - p) / math.hypot(*(q - p))
            v = np.array([-u[1], u[0]])
            b.line([q - v * w + u * 2, q + v * w - u * 2], RED[1], m)


def stick(b: Bust, x: float, y: float, deg: float, ln: float = 22) -> None:
    """젖혀진 윷가락. (x, y)는 가운데"""
    p, q = polar((x, y), deg, ln / 2 - 3), polar((x, y), deg + 180, ln / 2 - 3)
    b.form(b.strand([(p[0] + 1.2, p[1] + 0.8), (q[0] + 1.2, q[1] + 0.8)], [3.6, 3.6]) & INNER, BIRCH, 4, 0, INK, soft=1)
    m = b.strand([(p[0] - 0.4, p[1] - 0.2), (q[0] - 0.4, q[1] - 0.2)], [3.2, 3.2]) & INNER
    b.form(m, FLAT, 3, 0.25, soft=1)
    # 불에 지진 가위표 셋
    for v in (-0.52, 0, 0.52):
        i, j = near(polar((x - 0.4, y - 0.2), deg, v * ln / 2))
        b.px(LA[1], (i - 1, j - 1), (i + 1, j + 1), (i, j), (i - 1, j + 1), (i + 1, j - 1))


def body(b: Bust) -> Mask:
    """목과 가슴"""
    m = area((22, 80, 1), (25, 66), (29, 54), (36, 40), (50, 26), (60, 30), (65, 44), (68, 60), (70, 80, 1)) & INNER
    return b.form(m, COAT, 15, 0.02, INK)


# ---------------------------------------------------------------- 머리
def ear(b: Bust, base: Pt, deg: float, ln: float, far: bool) -> None:
    t = polar(base, deg, ln)
    b.form(b.strand([base, polar(base, deg, ln * 0.5), t], [4.8, 5.4, 0.6]) & INNER, COAT_FAR if far else MUK[1:], 5, 0.05, INK, soft=1)
    b.form(b.strand([polar(base, deg, 3), polar(base, deg, ln * 0.5), polar(base, deg, ln * 0.78)], [1.8, 2.7, 0.5]) & INNER, ROSE, 2.6, 0.05, soft=1)


def skull(b: Bust, h: At, lip: float = 0) -> Mask:
    """머리통. lip은 입을 벌리느라 윗입술이 들린 높이"""
    m = area(*(h(*q) for q in ((29, 18), (40, 13), (52, 17), (58, 28), (57, 40), (50, 49), (39, 52.6 - lip * 0.4), (28, 54.6 - lip), (18, 59 - lip * 1.2), (8, 56.6 - lip), (3.4, 48.6), (5, 39), (12, 32), (20, 27.6)))) & INNER
    b.form(m, COAT, 15, 0.13, INK)
    # 이마에서 볼로 흐른 먹 얼룩
    spot = area(*(h(*q) for q in ((44, 8), (46, 17), (50.6, 24), (50, 33), (54, 41), (64, 42), (64, 10)))) & m
    hues(b, spot, COAT, MUK)
    # 살빛 콧등
    s = oval(*h(9, 46.6), 14.6, 14) & m
    b.form(s, SNOUT, 11, 0.12)
    b.fill(grow(s) & ~s & m, IV[2])
    return m


def nostrils(b: Bust, h: At, m: Mask, k: float = 1) -> None:
    for x, y, r in ((17.4, 42.4, 3.4), (6.8, 42.8, 2)):
        b.fill(oval(*h(x, y), r * k, 2.8 * k, -20), INK, m)
        b.line([h(x - r, y - 3.6 * k), h(x, y - 4.6 * k), h(x + r, y - 3.8 * k)], SK[1], m)


def brow(b: Bust, h: At, close: Sequence[Pt], far: Sequence[Pt]) -> None:
    """붓으로 그은 눈썹"""
    b.form(b.strand([h(*q) for q in far], [0.9, 1.8, 0.7]), MANE[1:3], 2, 0, soft=0)
    b.form(b.strand([h(*q) for q in close], [1.2, 2.3, 0.8]), MANE[1:3], 2, 0, soft=0)


def forelock(b: Bust, h: At, items: Sequence[tuple[float, Sequence[Pt]]]) -> None:
    """두 귀 사이에서 흘러내린 앞머리"""
    # 가닥 사이로 뒤쪽 귀가 비치지 않게 속을 채운다
    b.form(b.strand([h(42, 15), h(33, 14.6), h(24, 15.4), h(19, 17.6)], [4, 4, 3.6, 2.4]), MANE[1:3], 4, -0.1)
    for w, q in items:
        tuft(b, [h(*p) for p in q], w)


def teeth(b: Bust, pts: Sequence[Pt], ln: float, wide: float) -> None:
    """말의 큼직한 앞니. pts는 잇몸의 자리를 앞에서 뒤로"""
    for i, (x, y) in enumerate(pts):
        w = wide * (1 - 0.07 * i)
        t = area((x - w / 2, y, 1), (x + w / 2, y, 1), (x + w / 2, y + ln, 1), (x - w / 2, y + ln, 1)) & INNER
        b.sep(t, INK)
        b.fill(t, WHITE)
        b.fill(t & (XX > x + w / 2 - 1.2), IV[2])


def twinkle(b: Bust, x: int, y: int, r: int) -> None:
    for k in range(-r, r + 1):
        b.px(FI[4] if abs(k) < r else BR[3], (x + k, y), (x, y + k))
    b.px(WHITE, (x, y))


# ---------------------------------------------------------------- 표정
def normal() -> Bust:
    """반쯤 감은 눈으로 내려다보며 코웃음을 친다"""
    b = Bust()
    h = turn(2, 4, 48, 0, 0)
    m = body(b)
    rope(b, [(20, 52), (28, 59), (41, 62.4), (56, 59), (68, 48)], m, 2.8)
    tuft(b, [(50, 21.4), (57, 18.4), (62, 21), (64, 27)], 5.8)
    braid(b, [(63, 28), (67, 38), (66, 46), (66, 55)], 0, 4.8, 13)
    braid(b, [(56, 28), (61, 38), (58, 48), (56, 57)], 2, 6, 14)
    jingle(b, 31, 67)
    jingle(b, 44, 67)
    ear(b, h(28, 18), 104, 17, True)
    k = skull(b, h)
    nostrils(b, h, k)
    # 한쪽만 올린 입꼬리
    b.line([h(*q) for q in ((7, 53), (16, 54.4), (27, 51), (37, 46.4), (41, 40))], INK, k)
    b.line([h(*q) for q in ((37.6, 38.6), (41, 40), (43, 43.6))], INK, k)
    b.line([h(*q) for q in ((25, 54), (30, 52), (37, 48.4))], IV[1], k)
    b.grid(*near(h(16.4, 21)), SMUG_FAR, EYE)
    b.grid(*near(h(30, 23)), SMUG, EYE)
    brow(b, h, [(31, 21.4), (40, 19), (48, 22.6)], [(16, 20), (21, 17.6), (27, 19)])
    ear(b, h(48, 17), 76, 18, False)
    forelock(b, h, [(3.6, [(42, 14), (32, 10), (22, 11), (15, 17)]), (3.6, [(45, 14), (38, 11), (31, 13), (27.6, 20)]), (3.2, [(47, 15), (43, 13), (39, 14), (36, 17.6)])])
    b.px(INK, (24, 23), (26, 24))  # 눈썹과 눈꺼풀 사이에 끼어 티로 보이는 흰 점
    b.grid(6, 62, PUFF, EYE)
    b.grid(1, 61, PUFF_BIT, EYE)
    return b


def glee() -> Bust:
    """윷이 나와 고개를 들고 이를 다 드러내며 웃는다"""
    b = Bust()
    h = turn(9, 40, 34, 0, 3)
    m = body(b)
    rope(b, [(20, 60), (32, 68), (46, 69), (60, 63), (68, 52)], m)
    # 고개를 번쩍 드는 바람에 댕기 하나가 위로 날린다
    tuft(b, [(49, 23), (54, 20), (58, 21), (60, 26)], 5)
    braid(b, [(55, 30), (61, 29), (65, 24), (65, 17)], 0, 5, 12)
    braid(b, [(57, 33), (63, 40), (62, 48), (63, 56)], 2, 6, 13)
    hues(b, (YY > 25) & (YY < 34) & (XX > 60), SAEK[0], MANE[1:])  # 가닥 사이로 한두 점만 남은 붉은 댕기
    jingle(b, 47, 67)
    ear(b, h(28, 18), 112, 17, True)
    # 아래턱과 입속
    b.form(area(*(h(*q) for q in ((42, 46), (41, 60), (32, 69), (20, 72), (12, 68), (12, 58)))) & INNER, COAT, 7, 0, INK)
    gap = area(*(h(*q) for q in ((9, 48), (40, 42), (39, 54), (32, 64), (21, 67), (13, 64)))) & INNER
    b.sep(gap, INK)
    b.fill(gap, RED[0])
    b.form(oval(*h(30, 61), 9, 5, -8), ROSE, 4, 0.1, clip=gap, soft=1)
    teeth(b, [h(16, 62), h(21.4, 62)], 5, 5)
    k = skull(b, h, 7)
    teeth(b, [h(x, 50 - (x - 11) * 0.12) for x in (11, 16.6, 22, 27, 31.6)], 6, 5)
    nostrils(b, h, k, 1.15)
    b.grid(*near(h(15, 18)), JOY_FAR, EYE)
    b.grid(*near(h(29, 20)), JOY, EYE)
    ear(b, h(48, 17), 72, 18, False)
    forelock(b, h, [(3.4, [(44, 14), (34, 10), (25, 10), (18, 14)]), (3.4, [(47, 15), (40, 11), (34, 13), (30, 18)])])
    stick(b, 8, 15, 60, 22)
    twinkle(b, 20, 5, 2)
    return b


def main() -> None:
    put("yuthorse", [("normal", normal), ("glee", glee)], book="faces_yutfield")


if __name__ == "__main__":
    main()
