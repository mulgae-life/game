"""등용문 잉어의 대화창 얼굴.

실행: python3 tools/art/face_carpking.py [--preview 폴더]
결과: public/assets/face_carpking.png(72x72, normal·relief), sheets/faces_carpfalls.json(표정 순서)
색과 장식은 den_carpfalls.py의 몸 그림과 같다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np

from faces_boss import BL, DI, FF, FOX, IV, LA, PA, RED, ROSE, TE, WA, WHITE, XX, YY, Bust, Mask, area, curve, hues, oval, put, scales
from pix import INK, PAL

Pt = Sequence[float]
At = Callable[..., tuple[float, ...]]
KOI = [RED[0], RED[1], RED[2], RED[3], FOX[3]]
MILK = [IV[1], IV[2], IV[3], WHITE, WHITE]
FINS = [RED[1], RED[2], RED[3], FOX[3]]
BAND = [IV[1], IV[2], IV[3], WHITE]
CLOTH = [TE[0], TE[1], TE[2], TE[3]]
LIP = [ROSE[0], ROSE[1], ROSE[2], PAL["glow"][0]]
FOAM = [WA[4], FF[3], WHITE]
INNER = (XX > 0) & (XX < 71) & (YY > 0)  # 칸 가장자리에 외곽선이 설 자리를 남긴다


def turn(rot: float, to: Pt) -> At:
    """to를 원점으로 rot도 돌린 자리. 양수면 왼쪽이 들린다"""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return lambda x, y, *k: (to[0] + c * x - s * y, to[1] + s * x + c * y, *k)


def at_all(h: At, pts: Sequence[Pt]) -> list[tuple[float, ...]]:
    return [h(*p) for p in pts]


# ---------------------------------------------------------------- 등 뒤의 것
def ribbon(b: Bust, pts: Sequence[Pt]) -> None:
    """머리띠의 납작한 끝자락. 끝으로 갈수록 넓어지고 제비 꼬리로 갈라진다"""
    s = curve(pts)
    g = np.gradient(s, axis=0)
    g = g / np.linalg.norm(g, axis=1, keepdims=True)
    n = np.stack([-g[:, 1], g[:, 0]], 1) * np.linspace(2, 4.6, len(s))[:, None]
    e = s[-1] - g[-1] * 4.4
    m = area(*((*p, 1) for p in s + n), (*e, 1), *((*p, 1) for p in (s - n)[::-1])) & INNER
    b.form(m, BAND, 4, 0.04, INK, soft=1)
    b.line([tuple(p) for p in s[4:-7:4]], BAND[0], m)


def cheek_fin(b: Bust, root: Pt, deg: float, ln: float, wide: float) -> None:
    """뺨 뒤에 귀처럼 펼친 지느러미. 살마다 끝이 뾰족하다"""
    n = 4
    tip, rays = [], []
    for i in range(n):
        d = math.radians(deg - wide / 2 + wide * i / (n - 1))
        p = (root[0] + ln * math.cos(d), root[1] + ln * math.sin(d))
        rays.append(p)
        tip.append((*p, 1))
        if i < n - 1:
            d += math.radians(wide / (n - 1) / 2)
            tip.append((root[0] + ln * 0.78 * math.cos(d), root[1] + ln * 0.78 * math.sin(d)))
    m = area((*root, 1), *tip) & INNER
    b.sep(m, INK)
    far = np.hypot(XX - root[0], YY - root[1]) / ln
    b.fill(m, FINS[1])
    b.fill(m & (far > 0.62), FINS[2])
    b.fill(m & (far > 0.86), FINS[3])
    for p in rays[1:-1]:
        b.line([root, ((root[0] + p[0]) / 2, (root[1] + p[1]) / 2), p], FINS[0], m)


def book(b: Bust, h: At, w: float, t: float, c: Sequence[str]) -> None:
    """옆으로 누인 책. 책장은 왼쪽이 트이고 오른쪽 책등에서 막힌다"""
    m = area(h(-w, -t, 1), h(w, -t, 1), h(w, t, 1), h(-w, t, 1)) & INNER
    b.sep(m, INK)
    b.fill(m, c[1])
    leaf = area(h(-w, -t + 1.4, 1), h(w - 3, -t + 1.4, 1), h(w - 3, t - 1.2, 1), h(-w, t - 1.2, 1)) & m
    b.fill(leaf, PA[3])
    b.line([h(-w, 0.2), h(0, 0.2), h(w - 3, 0.2)], PA[1], leaf)
    b.line([h(-w, -t), h(0, -t), h(w, -t)], c[2], m)


def bundle(b: Bust, x: float, y: float) -> None:
    """젖은 책 보따리"""
    book(b, turn(5, (x + 1, y - 11)), 10, 2.4, LA[1:4])
    book(b, turn(3, (x - 1, y - 16)), 8.6, 2.4, TE[1:4])
    m = area((x - 9, y - 6.6), (x, y - 8.6), (x + 8, y - 6.6), (x + 12.4, y + 2), (x + 11, y + 14, 1), (x - 12, y + 14, 1), (x - 13, y + 3)) & INNER
    b.form(m, CLOTH, 11, 0.1, INK)
    for p in ([(x - 2, y - 2), (x - 7, y + 4), (x - 8, y + 13)], [(x + 2, y - 2), (x + 6, y + 4), (x + 8, y + 13)], [(x, y), (x, y + 6), (x - 1, y + 13)]):
        b.line(p, CLOTH[0], m)
        b.line([(u - 1, v) for u, v in p], CLOTH[3], m & (YY < y + 7))
    for s in (1, -1):
        b.form(b.strand([(x, y - 3), (x + s * 5, y - 6.4), (x + s * 9, y - 2)], [1.8, 2.8, 0.8]) & INNER, CLOTH, 3, 0.1, INK, soft=1)
    b.form(oval(x, y - 3, 3, 2.8), CLOTH, 3, 0.14, INK, soft=1)


def torso(b: Bust) -> None:
    """비늘 돋은 목덜미, 흰 앞가슴, 보따리 끈"""
    m = area((17, 80, 1), (21, 58), (34, 48), (46, 48), (52, 56), (54, 66), (54, 80, 1))
    b.form(m, KOI, 13, 0, INK)
    scales(b, m, KOI, 8, 5)
    chest = area((12, 80, 1), (18, 54), (36, 50), (37, 62), (33, 80, 1)) & m
    b.form(chest, MILK[:4], 10, 0.08)
    s = b.strand([(52, 50), (46, 60), (36, 78)], [2.8, 2.8, 2.8]) & m
    b.form(s, CLOTH, 3, 0.1, INK, soft=1)


# ---------------------------------------------------------------- 머리
def ribbons(b: Bust, h: At, tails: Sequence[Sequence[Pt]]) -> None:
    for pts in tails:
        ribbon(b, at_all(h, pts))


def skull(b: Bust, h: At, jaw: float = 0) -> Mask:
    """붉은 이마와 흰 볼, 아가미 덮개. jaw는 턱이 내려온 만큼"""
    m = area(*at_all(h, [(-28, 5), (-26, -5), (-15, -17), (1, -23.6), (14, -20), (21.6, -7), (20.6, 9), (12, 20 + jaw * 0.5), (-5, 22 + jaw), (-21, 17 + jaw)]))
    b.form(m, KOI, 15, 0.04, INK)
    low = area(*at_all(h, [(-36, 1), (-22, 1), (-8, 2), (4, 3.4), (9.6, -1), (13, 9), (7, 34), (-36, 34)])) & m
    hues(b, low, KOI, MILK)
    g = at_all(h, [(9.4, -12), (14.6, -1), (13, 11), (4, 22 + jaw)])
    b.fill(b.strand([(x + 1.6, y) for x, y in g], [1.2] * 4) & m, ROSE[1])
    b.line(g, RED[0], m)
    b.line([(x - 1, y) for x, y in g], RED[0], m)
    # 덮개 뒤로 흐르는 비늘
    back = area(*at_all(h, [(15, -13, 1), (21, -2), (19, 11), (9, 24), (34, 24), (34, -13)])) & m
    b.step(back, KOI, 1)
    scales(b, back, KOI, 6, 4)
    return m


def snout(b: Bust, h: At, m: Mask) -> None:
    """콧등의 밝은 살과 콧구멍"""
    b.form(area(*at_all(h, [(-27, 1), (-24, -5), (-17, -8), (-19, -1), (-22, 3)])), [RED[3], FOX[3], PAL["glow"][0]], 4, 0.1, clip=m, soft=1)
    x, y = (round(v) for v in h(-23, 0))
    b.px(RED[0], (x, y), (x + 1, y), (x + 1, y + 1))


def headband(b: Bust, h: At, m: Mask, pts: Sequence[Pt], dot: Pt) -> None:
    """이마를 질끈 맨 머리띠와 붉은 점"""
    s = b.strand(at_all(h, pts), [3.4, 4.2, 4.4, 3.6]) & m
    b.form(s, BAND, 4.4, 0.06, INK, soft=1)
    for a, c in (((-3, 1.6), (12, 0.4)), ((3, -1.6), (13, -2))):
        x, y = pts[2]
        b.line([h(x + a[0], y + a[1]), h(x + (a[0] + c[0]) / 2, y + (a[1] + c[1]) / 2 - 0.4), h(x + c[0], y + c[1])], BAND[0], s)
    b.form(oval(*h(*dot), 3.3, 3.3), RED[1:], 3, 0.1, clip=s, soft=1)


def knot(b: Bust, h: At, x: float, y: float) -> None:
    b.form(oval(*h(x, y), 4, 4.6, 10) & INNER, BAND, 4, 0.04, INK, soft=1)
    b.line([h(x - 1, y - 2), h(x, y), h(x - 1, y + 2)], BAND[0])


def plaster(b: Bust, h: At, x: float, y: float) -> None:
    """볼에 붙인 반창고"""
    m = b.strand([h(x - 3.6, y + 1.6), h(x + 3.6, y - 1.6)], [2.4, 2.4])
    b.form(m, PA[1:], 2.4, 0.1, INK, soft=1)
    i, j = (round(v) for v in h(x, y))
    b.px(DI[3], (i - 1, j), (i + 1, j - 1), (i, j + 1))


def whisker(b: Bust, pts: Sequence[Pt]) -> None:
    m = b.strand(pts, [1.8, 1.7, 1.6, 1]) & INNER
    b.form(m, FOX[1:], 1.8, 0.1, INK, soft=1)


# ---------------------------------------------------------------- 눈과 입
def resolve(b: Bust, p: Pt, r: float, slope: float) -> None:
    """치켜뜬 눈. 안쪽으로 내리꽂힌 눈꺼풀 바로 밑에서 위를 노려본다"""
    x, y = p
    m = oval(x, y, r, r)
    b.sep(m, INK)
    b.fill(m, WHITE)
    b.fill(m & (np.hypot(XX - x + 1.2, YY - y + 1.4) > r), IV[2])
    ix, iy = x - r * 0.3, y - r * 0.3
    b.fill(oval(ix, iy, r * 0.48, r * 0.52) & m, INK)
    cut = y - r * 0.58 + (XX - x) * slope
    b.fill(m & (YY < cut), KOI[2])
    b.fill(m & (YY < cut - 2), KOI[3])
    b.fill(m & (np.abs(YY - cut) < 0.9), INK)
    i, j = round(ix - r * 0.2), round(iy - 0.4)
    b.px(WHITE, (i, j), (i - 1, j), (i, j + 1), (i - 1, j + 1))


def glee(b: Bust, h: At, x: float, y: float, r: float) -> None:
    """웃느라 감긴 눈"""
    m = oval(*h(x, y), r, r * 0.9)
    b.form(m, KOI[2:], r, 0.02, INK)
    q = [h(x + u * r, y + v * r) for u, v in ((-0.8, 0.36), (-0.5, -0.12), (0, -0.32), (0.5, -0.12), (0.8, 0.36))]
    b.fill(b.strand(q, [0.9, 1.2, 1.3, 1.2, 0.9]), INK)


def grit(b: Bust, h: At) -> None:
    """악문 이"""
    b.form(area(*at_all(h, [(-29, 8), (-24, 3), (-14, 3.4), (-5, 6), (-2, 12), (-7, 18.6), (-18, 20), (-27, 16.4)])), LIP, 6, 0.06, INK)
    t = area(*at_all(h, [(-26, 7.6, 1), (-15, 7), (-6.6, 9, 1), (-7.6, 14.6), (-16, 16), (-25, 14.6, 1)]))
    b.sep(t, INK)
    b.fill(t, WHITE)
    b.fill(t & (XX > h(-10.4, 10)[0]), IV[3])
    for x in (-22, -17.6, -13.2, -9):
        b.line([h(x, 6), h(x, 11), h(x, 17)], IV[0], t)
    b.line([h(-27, 11.4), h(-16, 11.6), h(-6, 12)], INK, t)


def guffaw(b: Bust, h: At) -> None:
    """활짝 벌려 웃는 입"""
    b.form(area(*at_all(h, [(-29, 5), (-22, 1.4), (-12, 2), (-3, 1.4), (2.4, 5.4), (0, 16), (-7, 24), (-16, 25), (-25, 18)])), LIP, 6, 0.06, INK)
    t = area(*at_all(h, [(-26.4, 6.4, 1), (-20, 6), (-12, 7.6), (-1.4, 6.4, 1), (-3, 15), (-9, 21), (-16, 21.6), (-23, 16)]))
    b.sep(t, INK)
    b.fill(t, RED[0])
    b.form(oval(*h(-12, 20), 8, 5), ROSE, 5, 0.1, LA[0], clip=t, soft=1)
    row = area(*at_all(h, [(-27, 5, 1), (-20, 5), (-12, 6.6), (0, 5, 1), (-2, 10, 1), (-12, 11.6), (-20, 10.4), (-25, 10, 1)])) & t
    b.sep(row, INK, t)
    b.fill(row, WHITE)
    for x in (-21.6, -17, -12, -7):
        b.line([h(x, 5), h(x, 8), h(x, 12)], IV[1], row)


# ---------------------------------------------------------------- 손과 물
def fist(b: Bust, x: float, y: float) -> None:
    """불끈 쥔 지느러미 손"""
    b.form(b.strand([(x + 8, y + 17), (x + 3, y + 9), (x + 1, y + 4)], [7, 6.4, 6]) & INNER, KOI[:4], 6, 0.04, INK)
    b.form(oval(x + 1, y, 8.4, 6) & INNER, KOI[1:], 6, 0.1, INK, soft=1)
    # 손가락 넷을 말아 쥐어 마디가 위로 볼록하다
    for i in (3, 0, 2, 1):
        k = x - 5.6 + i * 4.2
        b.form(oval(k, y - 1.6 - (i in (1, 2)) * 1.2, 2.7, 4) & INNER, KOI[2:], 2.8, 0.02, INK, soft=1)
    b.form(b.strand([(x + 8, y + 3.4), (x - 1, y + 4)], [2.4, 2.4]) & INNER, KOI[2:], 2.6, 0.04, INK, soft=1)


def drop(b: Bust, x: int, y: int) -> None:
    b.grid(x, y, ["..K..", ".KbK.", "KbBbK", "KwBbK", "KbbbK", ".KKK."], {"K": INK, "b": BL[3], "B": BL[4], "w": WHITE})


def foam(b: Bust, items: Sequence[tuple[float, float, float]]) -> None:
    for x, y, r in items:
        b.form(oval(x, y, r, r * 0.92) & INNER, FOAM, r, 0.02, INK, soft=1)


def normal() -> Bust:
    b = Bust()
    h = turn(8, (37, 30.6))
    bundle(b, 57.6, 64)
    ribbons(b, h, ([(17, -11), (24, -11), (30, -7), (32, -2)], [(17, -12), (22, -19), (31, -23)]))
    torso(b)
    cheek_fin(b, h(12, 4), 16, 19, 60)
    m = skull(b, h)
    snout(b, h, m)
    headband(b, h, m, [(-27, -8), (-13, -14.4), (4, -17.4), (20, -13)], (-9, -15.6))
    knot(b, h, 19, -12)
    resolve(b, h(-14, -4), 6.8, 0.44)
    resolve(b, h(3.4, -3), 8.6, -0.4)
    grit(b, h)
    plaster(b, h, 6.6, 14)
    whisker(b, at_all(h, [(-5, 18), (-3, 25), (5, 28), (9, 22)]))
    fist(b, 13, 63)
    whisker(b, at_all(h, [(-24, 16), (-29, 22), (-34.6, 19), (-33, 10)]))
    return b


def relief() -> Bust:
    b = Bust()
    h = turn(14, (38, 31))
    bundle(b, 57.6, 64)
    ribbons(b, h, ([(17, -7), (23, -7), (28, -3), (29, 2)], [(17, -8), (22, -15), (30, -17)]))
    torso(b)
    cheek_fin(b, h(12, 4), 24, 18, 60)
    m = skull(b, h, 3)
    snout(b, h, m)
    headband(b, h, m, [(-25, -14), (-12, -17), (4, -16.4), (20, -9)], (-6, -17))
    knot(b, h, 19, -8)
    glee(b, h, -13, -4.8, 6.6)
    glee(b, h, 3.4, -3, 8.6)
    guffaw(b, h)
    plaster(b, h, 8.6, 12.6)
    whisker(b, at_all(h, [(0, 21), (3, 27), (10, 27), (12, 20)]))
    whisker(b, at_all(h, [(-25, 15), (-30, 20), (-35, 15), (-32, 7)]))
    # 함께 떨어져 물거품에 둥둥 뜬 책
    foam(b, [(5, 67, 3.6), (25, 66, 4)])
    book(b, turn(-14, (14, 64)), 10, 3.4, BL[2:5])
    foam(b, [(38, 71, 4), (68, 69, 3), (7, 73, 6.6), (58, 73, 6), (18, 73, 5.4), (47, 74, 7), (29, 73, 7), (66, 74, 5)])
    drop(b, 62, 5)
    drop(b, 4, 11)
    return b


if __name__ == "__main__":
    put("carpking", [("normal", normal), ("relief", relief)], book="faces_carpfalls")
