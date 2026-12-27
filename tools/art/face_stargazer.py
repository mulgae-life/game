"""별 세는 기린의 대화창 얼굴.

실행: python3 tools/art/face_stargazer.py [--preview 폴더]
결과: public/assets/face_stargazer.png(72x72, normal·wonder), sheets/faces_cloudsea.json(표정 순서)
색과 장식은 몸 그림(den_cloudsea.py의 별 세는 기린)을 따른다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np

from faces_boss import BL, BR, DI, FF, FI, HA, IV, LA, PA, RED, ROSE, WHITE, XX, YY, Bust, Mask, Ramp, area, hues, oval, put
from pix import INK

Pt = Sequence[float]
At = Callable[..., tuple[float, ...]]

COAT = [DI[3], DI[4], DI[5], PA[3]]
SPOT = [LA[0], LA[1], LA[2], LA[3]]  # COAT와 단계가 짝을 이룬다
COAT_FAR = [DI[2], DI[3], DI[4]]
MUZZLE = [PA[1], PA[3], IV[3], WHITE]
HOOF = [HA[0], HA[1], HA[2], HA[3]]
MAP = [BL[0], BL[1], BL[2]]
EDGE = [PA[1], PA[2], PA[3]]
INNER = (XX > 0) & (XX < 71) & (YY > 0) & (YY < 72)  # 칸 가장자리에 외곽선이 설 자리를 남긴다

EYE = {"K": INK, "w": WHITE, "v": IV[2], "n": BL[1], "b": BL[4]}
# 하늘을 세느라 눈동자가 위에 붙었다
SKY = [
    "....KKKKKKK....",
    "..KKKKKKKKKKK..",
    ".KKKwwKKKKwwKK.",
    ".KKKwwKKKKwwwKK",
    "KwKKKKKKKKwwwwK",
    "KwKKKKKKwKwwwwK",
    "KwKnKKKKKnwwwwK",
    "KwwKnbbnKwwwwvK",
    "KwwwKKKKwwwwwvK",
    "KwwwwwwwwwwwvvK",
    ".KwwwwwwwwwvvK.",
    ".KKvwwwwwvvvKK.",
    "..KKKvvvvvKKK..",
    "....KKKKKKK....",
]
SKY_FAR = [
    "...KKKKKK..",
    ".KKKKKKKKK.",
    ".KKwwKKKwKK",
    "KKKwwKKKwwK",
    "KwKKKKKKwwK",
    "KwKnKKwKwwK",
    "KwwKnbKwwwK",
    "KwwwKKwwwvK",
    "KwwwwwwwvvK",
    ".KwwwwwvvK.",
    "..KKvvvKK..",
    "....KKK....",
]


def turn(deg: float, cx: float, cy: float, dx: float = 0, dy: float = 0) -> At:
    """머리를 (cx, cy) 둘레로 기울여 옮기는 자리바꿈. 양수면 주둥이를 든다. 셋째 값은 그대로 넘긴다"""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return lambda x, y, *k: (cx + dx + (x - cx) * c - (y - cy) * s, cy + dy + (x - cx) * s + (y - cy) * c, *k)


def polar(p: Pt, deg: float, r: float) -> tuple[float, float]:
    """위가 90도인 방향으로 r만큼 옮긴 자리"""
    a = math.radians(deg)
    return p[0] + math.cos(a) * r, p[1] - math.sin(a) * r


def near(p: Pt) -> tuple[int, int]:
    return round(p[0]), round(p[1])


# ---------------------------------------------------------------- 무늬와 별자리
def patch(b: Bust, m: Mask, cells: Sequence[Pt], gap: float) -> None:
    """그물무늬. 가까운 두 중심까지의 거리 차이가 gap보다 작은 자리를 바탕빛으로 남긴다"""
    d = np.sort(np.stack([np.hypot(XX - x, YY - y) for x, y in cells]), 0)
    hues(b, m & (d[1] - d[0] > gap), COAT, SPOT)


def stars(b: Bust, pts: Sequence[Pt], m: Mask, big: Sequence[int] = ()) -> None:
    """무늬 한가운데의 별을 차례로 잇는다. big에 든 별은 빛살이 길다"""
    q = [near(p) for p in pts]
    for s, t in zip(q, q[1:]):
        b.line([s, t], FI[4], m)
    for i, (x, y) in enumerate(q):
        r = 2 if i in big else 1
        for k in range(-r, r + 1):
            for p in ((x + k, y), (x, y + k)):
                if 0 <= p[0] < 72 and 0 <= p[1] < 72 and m[p[1], p[0]]:
                    b.px(WHITE if abs(k) < r else FI[4], p)


# ---------------------------------------------------------------- 목과 지도
def strip(b: Bust, pts: Sequence[Pt], w: float, dots: Sequence[Pt], lit: bool) -> None:
    """남빛 별 지도 한 자락. 양옆에 종이 테를 두른다. lit이면 그려 둔 별이 켜진다"""
    b.form(b.strand(pts, [w + 1.4] * 4) & INNER, EDGE, 3, 0.1, INK, soft=1)
    m = b.strand(pts, [w] * 4) & INNER
    b.form(m, MAP, w, 0.08, soft=2)
    q = [near(p) for p in dots]
    for i, (s, t) in enumerate(zip(q, q[1:])):
        if i % 3 != 2:
            b.line([s, t], BL[4] if lit else BL[3], m)
    for x, y in q:
        if lit:
            b.px(FI[4], (x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))
        b.px(WHITE, (x, y))


def body(b: Bust, lit: bool = False) -> None:
    """가슴과 목, 등줄기의 갈기, 목도리처럼 감은 지도"""
    chest = area((22, 78, 1), (28, 66), (40, 58), (58, 58), (68, 66), (69.6, 78, 1)) & INNER
    b.form(chest, COAT, 12, 0.04, INK)
    patch(b, chest, [(27, 74), (36, 70), (44, 76), (54, 74), (64, 74)], 3)
    b.form(b.strand([(60, 26), (66, 38), (68, 50), (68.4, 62)], [3, 3.4, 3, 2.6]) & INNER, SPOT[1:], 4, 0.06, INK, soft=1)
    neck = b.strand([(51, 34), (55, 46), (56, 58), (54, 70)], [10, 11, 11.6, 13])
    b.form(neck, COAT, 11, 0.04, INK)
    patch(b, neck, [(48, 52), (59, 45), (62, 56), (53, 60), (66, 36), (48, 40)], 3)
    strip(b, [(36, 64), (45, 70.6), (59, 70.4), (71, 64)], 4.4, [(37, 66), (43, 69), (50, 72), (57, 69), (64, 70)], lit)
    strip(b, [(40, 54), (47, 60.4), (59, 60.4), (68, 54)], 4.2, [(41, 56), (47, 59), (53, 62), (59, 59), (66, 58)], lit)


# ---------------------------------------------------------------- 머리
def horn(b: Bust, h: At, root: Pt, tip: Pt, ramp: Ramp) -> None:
    b.form(b.strand([h(*root), h(*tip)], [3.8, 2.9]), ramp, 3.4, 0.04, INK, soft=1)
    b.form(oval(*h(tip[0], tip[1] - 2), 4.6, 4.2) & INNER, HOOF, 4.4, 0.08, INK, soft=1)


def crescent(b: Bust, x: float, y: float, r: float, tilt: float) -> None:
    """두 뿔 사이에 걸린 초승달"""
    m = np.hypot(XX - x, YY - y) <= r
    cx, cy = polar((x, y), 20 + tilt, r * 0.56)
    m &= (np.hypot(XX - cx, YY - cy) > r * 0.84) & INNER
    b.sep(m, INK)
    b.fill(m, FI[4])
    b.fill(m & (np.hypot(XX - x - 1.4, YY - y - 1) < r - 0.8), WHITE)
    b.fill(m & (YY > y + r * 0.6), BR[3])


def ear(b: Bust, pts: Sequence[Pt], w: Sequence[float], ramp: Ramp, inner: bool) -> None:
    b.form(b.strand(pts, w) & INNER, ramp, max(w), 0.06, INK, soft=1)
    if inner:
        q = [(x + dx, y + 0.8) for (x, y), dx in zip(pts, (2, 0, -3))]
        b.form(b.strand(q, [w[0] * 0.4, w[1] * 0.5, 0.5]) & INNER, ROSE[:2], 2, 0.1, soft=1)


def skull(b: Bust, h: At, lip: float = 0) -> Mask:
    """머리통과 긴 주둥이. lip은 입을 벌리느라 윗입술이 들린 높이"""
    m = area(*(h(*q) for q in ((24, 27), (30, 20), (40, 16), (51, 18), (60, 25), (62, 35), (57, 46), (45, 52), (32, 55.6 - lip * 0.6), (20, 59 - lip), (9.4, 57.6 - lip), (3.6, 50.4 - lip * 0.4), (6, 43.6), (12, 39.6), (19, 36))))
    b.form(m, COAT, 15, 0.08, INK)
    muz = area(*(h(*q) for q in ((17, 34), (25.6, 42), (28.6, 50), (25, 62), (0, 64), (0, 36)))) & m
    b.fill(muz, COAT[2])
    patch(b, m & ~muz, [h(*q) for q in ((53, 24), (57, 38), (46, 45), (35, 49), (37, 17), (47, 12), (32, 38), (24, 42))], 3)
    b.form(muz, MUZZLE, 9, 0.12, soft=3)
    return m


def nostril(b: Bust, h: At, up: float = 0) -> None:
    for x, y in ((7, 48.6 - up), (15, 49.4 - up)):
        i, j = near(h(x, y))
        b.px(LA[1], (i, j), (i + 1, j), (i + 2, j + 1), (i + 1, j + 1))


def lens(b: Bust, p: Pt, r: float) -> None:
    """물빛 알을 비스듬히 갈라 유리로 읽히게 한다"""
    d = np.hypot(XX - p[0], YY - p[1])
    b.sep(d <= r, INK)
    b.form(d <= r, BR[1:], r, 0.1, soft=1)
    g = d <= r - 1.7
    b.fill(g, FF[2])
    u = XX + YY - p[0] - p[1]
    b.fill(g & (u < -1), FF[3])
    b.fill(g & (u > r * 0.9), FF[1])
    b.fill(g & (np.abs(u + 3.4) < 0.8), WHITE)


def glasses(b: Bust, far: Pt, close: Pt, hook: Sequence[Pt] | None) -> None:
    """코끝에 걸친 동그란 안경"""
    if hook:
        b.line(hook, BR[0])
        b.line([(x, y - 1) for x, y in hook], BR[2])
    lens(b, far, 5)
    b.line([(far[0] + 4, far[1] - 1.6), ((far[0] + close[0]) / 2, (far[1] + close[1]) / 2 - 3), (close[0] - 4, close[1] - 1.6)], INK)
    lens(b, close, 5.8)


def galaxy(b: Bust, p: Pt, r: float, big: Pt, small: Sequence[Pt]) -> None:
    """눈동자에 밤하늘이 통째로 들어찼다"""
    m = oval(*p, r, r * 1.04)
    b.sep(m, INK)
    b.fill(m, WHITE)
    # 테가 고르게 희면 물안경으로 보여 윗눈꺼풀을 두껍게 얹는다
    b.fill(m & ~oval(p[0] + 0.6, p[1] + 2, r + 0.6, r * 1.04), INK)
    b.fill(m & (YY > p[1] + r * 0.7), IV[2])
    pupil = oval(p[0] - 0.9, p[1] - 0.1, r - 1.7, r * 1.04 - 1.6)
    b.fill(pupil, BL[0])
    b.fill(pupil & (YY > p[1] + r * 0.25), BL[1])
    b.fill(pupil & (YY > p[1] + r * 0.6), BL[2])
    x, y = near((p[0] + big[0], p[1] + big[1]))
    q = [near((p[0] + i, p[1] + j)) for i, j in small]
    for s, t in zip([(x, y), *q], q):
        b.line([s, t], BL[3], pupil)
    for i, j in q:
        b.px(WHITE, (i, j))
        b.px(FI[4], (i + 1, j), (i, j + 1), (i - 1, j), (i, j - 1))
    for k in range(-3, 4):
        b.px(WHITE, (x + k, y), (x, y + k))
    b.px(WHITE, (x - 1, y - 1), (x + 1, y - 1), (x - 1, y + 1), (x + 1, y + 1))


# ---------------------------------------------------------------- 손에 든 것
def scope(b: Bust, x: float, y: float, deg: float) -> None:
    """세 도막으로 뽑는 놋쇠 망원경. x, y는 눈을 대는 끝, deg는 보는 쪽"""
    n = polar((0, 0), deg + 90, 1)

    def seg(d0: float, d1: float, w0: float, w1: float, ramp: Ramp) -> None:
        p, q = polar((x, y), deg, d0), polar((x, y), deg, d1)
        m = area(*((e[0] + n[0] * s, e[1] + n[1] * s, 1) for e, s in ((p, w0), (q, w1), (q, -w1), (p, -w0))))
        b.form(m & INNER, ramp, max(w0, w1), 0.06, INK, soft=1)

    seg(0, 11, 3.8, 4, RED)
    seg(9, 20, 5, 5.6, BR)
    for d, w in ((9, 5.6), (19, 6.6)):
        seg(d - 1.2, d + 1.2, w, w, BR[1:])
    e = oval(*polar((x, y), deg, 21), 2.6, 5.6, -deg) & INNER
    b.form(e, FF[1:], 4, 0.05, INK, soft=1)


def hoof(b: Bust, p: Pt, deg: float, spread: float, ln: float = 9) -> None:
    """갈라진 발굽. 벌리면 손가락처럼 쓴다"""
    for d in (spread, -spread):
        b.form(b.strand([p, polar(p, deg + d, ln * 0.6), polar(p, deg + d, ln)], [4.6, 4.6, 3.4]) & INNER, HOOF, 4.6, 0.06, INK, soft=1)


def twinkle(b: Bust, x: int, y: int, r: int) -> None:
    for k in range(-r, r + 1):
        b.px(FI[4] if abs(k) < r else BR[3], (x + k, y), (x, y + k))
    b.px(WHITE, (x, y))


# ---------------------------------------------------------------- 표정
def normal() -> Bust:
    b = Bust()
    h = turn(5, 42, 34, 0, 0.6)
    body(b)
    ear(b, [h(31, 21), h(24, 16), h(18, 15)], [3, 4, 0.8], COAT_FAR, False)
    horn(b, h, (34, 20), (32, 9.4), COAT)
    horn(b, h, (51, 20), (54, 9.4), COAT)
    crescent(b, *h(43.4, 8.8), 7.2, 0)
    m = skull(b, h)
    ear(b, [h(57, 26), h(64, 21), h(70, 22)], [3, 4.6, 1], COAT, True)
    stars(b, [h(*q) for q in ((40, 19.6), (53, 24), (55.6, 37), (46, 45))], m, (2,))
    nostril(b, h)
    b.line([h(*q) for q in ((7, 53.4), (12, 55), (20, 54.4), (27, 51), (29, 48))], LA[1], m)
    x, y = near(h(20, 23))
    b.grid(x, y, SKY_FAR, EYE)
    x, y = near(h(35, 23))
    b.grid(x, y, SKY, EYE)
    glasses(b, h(9, 41), h(20.6, 42), [h(26, 41), h(38, 39.6), h(50, 34)])
    scope(b, 31, 72.4, 160)
    hoof(b, (42, 74), 172, 18, 9)
    twinkle(b, 6, 8, 3)
    twinkle(b, 13, 20, 2)
    twinkle(b, 4, 27, 1)
    return b


def wonder() -> Bust:
    b = Bust()
    h = turn(7, 44, 36, 1, 1)
    body(b, True)
    ear(b, [h(31, 21), h(25, 13), h(19, 9)], [3, 4, 0.8], COAT_FAR, False)
    horn(b, h, (34, 20), (32, 9.4), COAT)
    horn(b, h, (51, 20), (54, 9.4), COAT)
    crescent(b, *h(43.4, 8.8), 7.2, 8)
    # 턱이 떨어졌다
    b.form(area(*(h(*q) for q in ((38, 48), (36, 60), (29, 69), (18, 72.6), (9, 70), (7, 64), (10, 56)))), MUZZLE, 7, -0.02, INK)
    gap = area(*(h(*q) for q in ((9, 50), (34, 46), (33, 57), (27, 65), (17, 68), (10, 65))))
    b.fill(gap, RED[0])
    b.sep(gap, INK)
    b.form(area(*(h(*q) for q in ((12, 66), (17, 61), (25, 58), (32, 60), (26, 68), (16, 70)))), ROSE, 4, 0.1, clip=gap, soft=1)
    m = skull(b, h, 4)
    ear(b, [h(57, 26), h(61.6, 18), h(63.6, 9)], [3, 4.4, 0.8], COAT, True)
    stars(b, [h(*q) for q in ((47, 19), (56, 25), (57, 38), (46, 45))], m, (0, 2))
    galaxy(b, h(26, 28), 7, (-1.6, -1.4), [(3, 1.6), (-1, 3.6)])
    galaxy(b, h(42, 30), 9, (-2, -2), [(4, -3.4), (4.4, 2), (-1.6, 5)])
    # 놀라서 안경이 튀어 올랐다
    glasses(b, h(6.6, 37), h(18, 39.6), None)
    nostril(b, h, 1.6)
    twinkle(b, 7, 8, 3)
    twinkle(b, 15, 18, 2)
    twinkle(b, 4, 22, 2)
    return b


def main() -> None:
    put("stargazer", [("normal", normal), ("wonder", wonder)], book="faces_cloudsea")


if __name__ == "__main__":
    main()
