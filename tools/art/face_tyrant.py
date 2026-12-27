"""술래 폭군 도마뱀의 대화창 얼굴.

실행: python3 tools/art/face_tyrant.py [--preview 폴더]
결과: public/assets/face_tyrant.png(72x72, normal·joy), sheets/faces_dinovale.json(표정 순서)
색과 장식은 den_dinovale.py의 몸 그림과 같다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np

from faces_boss import BL, BR, DI, FI, FOX, IV, PA, RED, ROSE, SK, ST, WA, WHITE, XX, YY, Bust, Mask, area, oval, put
from pix import INK

Pt = Sequence[float]
At = Callable[..., tuple[float, ...]]
HIDE = [WA[0], WA[1], WA[2], WA[3], WA[4]]
HIDE_FAR = [WA[0], WA[1], WA[2]]
PLATE = [PA[0], PA[1], PA[2], PA[3], IV[3]]
CLOTH = [RED[0], RED[1], RED[2], RED[3]]
TUFT = [FOX[0], FOX[1], FOX[2], FOX[3]]
PAPER = [IV[1], IV[2], IV[3], WHITE]
CLAW = [IV[1], IV[2], IV[3], WHITE]
INNER = (XX > 0) & (XX < 71) & (YY > 0)  # 칸 가장자리에 외곽선이 설 자리를 남긴다


def turn(rot: float, to: Pt) -> At:
    """to를 원점으로 rot도 돌린 자리. 양수면 왼쪽이 들린다"""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return lambda x, y, *k: (to[0] + c * x - s * y, to[1] + s * x + c * y, *k)


def at_all(h: At, pts: Sequence[Pt]) -> list[tuple[float, ...]]:
    return [h(*p) for p in pts]


# ---------------------------------------------------------------- 몸
def plume(b: Bust, p: Pt, tip: Pt, w: float) -> None:
    """등줄기를 따라 난 짧은 깃"""
    dx, dy = tip[0] - p[0], tip[1] - p[1]
    m = b.strand([p, (p[0] + dx * 0.55 + dy * 0.1, p[1] + dy * 0.55 - dx * 0.1), tip], [w, w * 0.9, 0.5]) & INNER
    b.form(m, TUFT, w, 0.04, INK, soft=1)


def body(b: Bust) -> None:
    """목덜미와 흰 가슴"""
    for p, tip in (((62, 46), (70, 40)), ((66, 55), (74, 50))):
        plume(b, p, tip, 3.2)
    m = area((24, 80, 1), (28, 64), (37, 49), (56, 38), (64, 44), (69, 56), (70.4, 80, 1)) & INNER
    b.form(m, HIDE, 13, -0.02, INK)
    b.form(area((20, 80, 1), (26, 62), (35, 46), (50, 48), (48, 60), (52, 80, 1)) & m, PLATE, 9, -0.04, HIDE[0])


def scarf(b: Bust) -> None:
    """목에 두른 붉은 조각보"""
    m = area((38, 61), (44, 58.2), (54, 53), (63, 45.6), (68, 50), (71, 60), (71, 71), (60, 69), (48, 68), (37, 67)) & INNER
    b.form(m, CLOTH, 7, 0.1, INK)
    for q in ([(41, 62), (52, 60), (62, 54)], [(43, 65), (52, 64.6), (60, 62)]):
        b.line(q, CLOTH[1], m)
    for pts, c, dark in (([(52, 56, 1), (59, 53, 1), (61, 60, 1), (54, 62.6, 1)], BR[2], BR[1]), ([(62, 62, 1), (68, 60, 1), (69, 67, 1), (63, 68, 1)], BL[3], BL[2])):
        q = area(*pts) & m
        b.sep(q, RED[0], m)
        b.fill(q, c)
        x1, y1 = pts[2][:2]
        b.fill(q & (XX + YY > x1 + y1 - 4), dark)


def knot(b: Bust, x: float, y: float) -> None:
    for q in ([(x, y), (x - 3, y + 6), (x - 7, y + 12)], [(x + 1, y), (x + 3, y + 7), (x + 3, y + 14)]):
        b.form(b.strand(q, [2, 3.4, 3.8]) & INNER, CLOTH, 4, 0.08, INK, soft=1)
    b.form(oval(x, y, 4.6, 4.4), CLOTH, 4.4, 0.1, INK, soft=1)
    b.line([(x, y - 2), (x + 1, y), (x, y + 2)], RED[0])


# ---------------------------------------------------------------- 부채
def fan(b: Bust, c: Pt, r: float, deg: float, ln: float) -> None:
    """손바닥을 그린 둥근 부채. deg는 가운데에서 손 쪽"""
    ux, uy = math.cos(math.radians(deg)), -math.sin(math.radians(deg))
    stick = b.strand([(c[0] + ux * (r - 2), c[1] + uy * (r - 2)), (c[0] + ux * ln, c[1] + uy * ln)], [1.4, 1.4]) & INNER
    b.form(stick, [DI[1], DI[3], DI[4]], 1.6, 0.2, INK, soft=1)
    m = oval(c[0], c[1], r, r) & INNER
    d = np.hypot(XX - c[0], YY - c[1])
    b.sep(m, INK)
    b.fill(m, RED[2])
    b.fill(m & (XX + YY > c[0] + c[1] + r * 0.5), RED[1])
    b.fill(m & (XX + YY < c[0] + c[1] - r * 0.95), RED[3])
    face = oval(c[0], c[1], r - 2.4, r - 2.4) & m
    b.fill(face, WHITE)
    b.fill(face & (XX + YY > c[0] + c[1] + r * 0.42), IV[3])
    b.fill(face & (XX + YY > c[0] + c[1] + r * 0.95), IV[2])
    k = r / 14

    def at(x: float, y: float) -> tuple[float, float]:
        """손가락이 위로 선 손바닥 자리를 자루 방향에 맞춰 돌린다"""
        return (c[0] + (-uy * x + ux * y) * k, c[1] + (ux * x + uy * y) * k)

    ink = face & (d < r - 2.6)
    b.fill(oval(*at(0.8, 4), 5.2 * k, 4.8 * k), ROSE[1], ink)
    for bx, dx, dy in ((-3, -5.4, -5.4), (0.6, 0.6, -8.4), (4.4, 6.8, -5.4)):
        b.fill(b.strand([at(bx, 2), at(dx, dy)], [1.6 * k, 1.6 * k]), ROSE[1], ink)
    b.fill(b.strand([at(-2, 5), at(-8.4, 2.6)], [1.6 * k, 1.5 * k]), ROSE[1], ink)
    b.fill(oval(*at(1, 4.4), 2.6 * k, 2.2 * k), ROSE[2], ink)


def hand(b: Bust, p: Pt, arm: Sequence[Pt], far: bool = False) -> None:
    """자루를 감아쥔 짧은 팔과 두 손가락"""
    c = HIDE_FAR if far else HIDE[1:]
    b.form(b.strand([*arm, p], [5.6, 4.8, 3.6]) & INNER, c, 5, 0.04, INK, soft=1)
    b.form(oval(*p, 4.6, 4.2) & INNER, c, 4, 0.1, INK, soft=1)
    for d in (2.4, -1.8):
        q, t = (p[0] - 1, p[1] + d), (p[0] - 4.4, p[1] + d + 0.6)
        b.form(b.strand([t, (t[0] - 2.6, t[1] + 1.4)], [1.5, 0.8]) & INNER, CLAW[1:], 1.6, 0.2, INK, soft=1)
        b.form(b.strand([q, t], [2, 1.8]) & INNER, c, 2, 0.14, INK, soft=1)


# ---------------------------------------------------------------- 머리
def crest(b: Bust, h: At) -> None:
    for p, tip, w in (((14, -13), (24, -22), 3.8), ((8, -22), (15, -33), 3.8), ((4, -23), (7.4, -33.4), 3.2)):
        plume(b, h(*p), h(*tip), w)


def fang(b: Bust, h: At, x: float, y: float, ln: float, w: float = 2.7) -> None:
    """ln이 음수면 아래턱에서 솟은 이"""
    m = area(h(x - w, y, 1), h(x + w, y, 1), h(x + w * 0.1, y + ln, 1))
    b.sep(m, INK)
    b.fill(m, IV[3])
    cx = h(x, y)[0]
    b.fill(m & (XX > cx + w * 0.3), IV[2])
    b.fill(m & (XX < cx - w * 0.2), WHITE)


def lower(b: Bust, h: At) -> Mask:
    """아래턱. 밑은 흰 배와 이어진 밝은 살이다"""
    m = area(*at_all(h, [(12, 0), (12, 9), (4, 16), (-12, 17.6), (-30, 17), (-41, 13), (-44, 7.4), (-38, 3), (-12, 3)])) & INNER
    b.form(m, HIDE, 8, 0, INK)
    p = area(*at_all(h, [(-44, 11), (-30, 12.6), (-12, 12.6), (0, 11), (6, 10), (4, 22), (-20, 24), (-46, 20)])) & m
    b.form(p, PLATE, 6, 0.04, HIDE[1])
    return m


def upper(b: Bust, h: At, jowl: Sequence[Pt] = ((16.4, 0), (10, 8), (1, 9), (-10, 4.6))) -> Mask:
    """산만 한 두개골과 뭉툭한 주둥이. jowl은 볼에서 입꼬리로 이어지는 살"""
    m = area(*at_all(h, [(-45, -6), (-43, -14), (-37, -18), (-29, -16.6), (-20, -19), (-12, -25), (0, -27), (10, -22), (16, -12), *jowl, (-24, 4.4), (-38, 6), (-44.6, 3)])) & INNER
    b.form(m, HIDE, 13, 0.06, INK)
    # 목덜미로 넘어가는 줄무늬
    for x, y in ((14, -13), (16, -7), (15.6, -1)):
        b.fill(b.strand([h(x + 2, y - 1.6), h(x - 3, y), h(x - 7, y + 0.6)], [1.6, 1.1, 0.5]), HIDE[1], m)
    for x, y in ((3, -9), (0, -4), (7, -5)):
        b.line([h(x - 2, y - 1), h(x, y), h(x + 2, y - 1)], HIDE[2], m)
    return m


def snout(b: Bust, h: At, m: Mask) -> None:
    """콧등의 혹과 콧구멍, 십자로 붙인 반창고"""
    b.form(b.strand(at_all(h, [(-40, -12), (-34, -14.6), (-28, -12)]), [4, 4.4, 2.4]), HIDE, 5, 0.18, clip=m, soft=1)
    # 두 콧구멍 사이에 밝은 살이 비쳐야 한 줄로 뭉치지 않는다
    for x, y in ((-41.4, -8.6), (-35, -10.6)):
        p = h(x, y)
        b.fill(oval(p[0] - 0.4, p[1] - 1.4, 2.8, 2.2), HIDE[3], m)
        b.fill(oval(p[0], p[1], 2, 1.5, -30), HIDE[0], m)
    for q in ([(-32, -7), (-22, 0)], [(-23, -7.6), (-31, 1)]):
        b.form(b.strand(at_all(h, q), [2, 2]), [SK[1], SK[2], SK[3]], 2, 0.2, INK, soft=1)
    x, y = (round(v) for v in h(-27, -3.4))
    b.px(SK[1], (x, y), (x - 1, y), (x, y + 1))


def blush(b: Bust, p: Pt, rx: float, ry: float, m: Mask) -> None:
    b.fill(oval(*p, rx, ry), ROSE[1], m)
    b.fill(oval(p[0] - 0.8, p[1] - 0.6, rx * 0.6, ry * 0.5), ROSE[2], m)


def brow(b: Bust, pts: Sequence[Pt], r: Sequence[float]) -> None:
    b.form(b.strand(pts, r) & INNER, TUFT, 3, 0.1, INK, soft=1)


def ball(b: Bust, p: Pt, r: float) -> Mask:
    m = oval(*p, r, r)
    b.sep(m, INK)
    b.fill(m, WHITE)
    b.fill(m & (np.hypot(XX - p[0] + 1, YY - p[1] + 1.4) > r), ST[3])
    return m


def glare(b: Bust, p: Pt, r: float) -> None:
    """부릅뜬 눈"""
    m = ball(b, p, r)
    x, y = p[0] - r * 0.34, p[1] + r * 0.06
    b.fill(oval(x, y, r * 0.42, r * 0.46), INK, m)
    i, j = round(x), round(y)
    b.px(WHITE, (i - 1, j - 2), (i - 2, j - 2), (i - 2, j - 1), (i - 1, j - 1))


def thrilled(b: Bust, p: Pt, r: float) -> None:
    """눈동자가 가득 커져 반짝이고, 웃느라 볼이 밑에서 밀어 올린 눈"""
    m = ball(b, p, r)
    x, y = p[0] - r * 0.2, p[1] - r * 0.22
    b.fill(oval(x, y, r * 0.62, r * 0.66), INK, m)
    i, j = round(x), round(y)
    k = 3 if r > 8 else 2
    b.fill(oval(i - k + 0.5, j - k + 0.5, k * 0.75, k * 0.75), WHITE)
    b.px(WHITE, (i + 2, j + 1), (i + 3, j + 1), (i + 2, j + 2))
    x, y = p
    low = [(x - r - 1, y + r * 0.86), (x - r * 0.5, y + r * 0.34), (x + r * 0.4, y + r * 0.3), (x + r + 1, y + r * 0.78)]
    down = area(*((*q, 1) if i in (0, 3) else q for i, q in enumerate(low)), (x + r + 1, y + r + 2, 1), (x - r - 1, y + r + 2, 1))
    b.form(down & oval(x, y, r + 1.2, r + 1.2), HIDE[2:], 4, 0.2, soft=1)
    b.fill(b.strand(low, [0.7, 1, 1, 0.7]), INK, oval(x, y, r + 1, r + 1))


def spark(b: Bust, x: int, y: int, s: int) -> None:
    for i in range(-s, s + 1):
        b.px(BR[3] if abs(i) > 1 else FI[4], (x + i, y), (x, y + i))
    b.px(WHITE, (x, y))


# ---------------------------------------------------------------- 표정
def normal() -> Bust:
    b = Bust()
    h = turn(0, (47, 36))
    body(b)
    scarf(b)
    crest(b, h)
    lower(b, h)
    m = upper(b, h)
    snout(b, h, m)
    blush(b, h(3.4, -1.4), 4.4, 2.6, m)
    b.fill(b.strand(at_all(h, [(-44, 4.6), (-32, 6.4), (-18, 5), (-6, 6.4), (4, 4.6), (10, -2)]), [1.2] * 6), INK, INNER)
    # 이 하나가 빠졌다
    for x, y, ln in ((-39, 5.6, 7.4), (-31, 6.4, 8.4), (-23, 5.8, 6.6), (-8, 6, 7.6), (0, 6, 5.6)):
        fang(b, h, x, y, ln)
    glare(b, h(-27, -17.6), 7.6)
    glare(b, h(-9.6, -17.6), 9.6)
    brow(b, at_all(h, [(-21, -24), (-28, -27), (-36, -28.6)]), [2.4, 2.4, 1.2])
    brow(b, at_all(h, [(-18, -25), (-9, -28), (0, -29.6)]), [2.8, 3, 1.4])
    knot(b, 40, 62)
    fan(b, (12, 61), 10.4, -8, 20)
    hand(b, (29, 65), [(41, 75), (35, 73)])
    return b


def joy() -> Bust:
    b = Bust()
    h = turn(10, (47, 38))
    j = turn(-15, (47, 33.6))
    body(b)
    scarf(b)
    crest(b, h)
    # 입속을 먼저 칠하고 위아래 턱과 이를 얹는다
    low = lower(b, j)
    maw = area(h(8, -2), h(-10, 0), h(-40, 3), j(-40, 5), j(-12, 6), j(6, 5))
    b.sep(maw & ~low, INK)
    b.fill(maw & ~low, RED[0])
    t = b.strand(at_all(j, [(0, 4), (-14, 4), (-29, 6)]), [4.4, 5, 3.4])
    b.form(t, ROSE, 5, 0.1, INK, soft=1)
    for x, ln in ((-38.6, -6.6), (-30, -6), (-18.6, -5)):
        fang(b, j, x, 8, ln, 2.4)
    m = upper(b, h, ((17, -2), (12, 3), (4, 1), (-8, 2.6)))
    snout(b, h, m)
    # 입꼬리가 귀밑까지 올라간다
    b.fill(b.strand(at_all(h, [(-2, 2.4), (6, 2), (11, -2), (12.6, -7)]), [1, 1.2, 1.2, 0.7]), INK)
    blush(b, h(3, -4), 5, 2.8, m)
    for x, y, ln in ((-39, 5, 7), (-31, 5, 8), (-23, 4.4, 6), (-8, 3, 6), (-0.4, 2.4, 4)):
        fang(b, h, x, y, ln)
    thrilled(b, h(-26.4, -16), 7.4)
    thrilled(b, h(-9.6, -15.6), 9.2)
    brow(b, [(28, 7), (21.6, 3.6), (15, 6.6)], [1.4, 2.2, 1.4])
    brow(b, [(33, 7.4), (40.4, 3.4), (49, 7.4)], [1.6, 2.6, 1.6])
    knot(b, 41, 65)
    fan(b, (12, 64), 9.4, -20, 20)
    hand(b, (30, 70), [(42, 80), (36, 77)])
    for x, y, s in ((5, 7, 4), (66, 5, 3)):
        spark(b, x, y, s)
    return b


if __name__ == "__main__":
    put("tyrant", [("normal", normal), ("joy", joy)], book="faces_dinovale")
