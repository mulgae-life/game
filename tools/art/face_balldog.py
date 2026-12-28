"""공 무는 개의 대화창 얼굴.

실행: python3 tools/art/face_balldog.py [--preview 폴더]
결과: public/assets/face_balldog.png(72x72, normal·puzzled), sheets/faces_ballalley.json(표정 순서)
색과 장식은 몸 그림(den_ballalley.py의 왕)을 따른다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np

from faces_boss import BL, BR, FI, FOX, HA, IV, LA, NI, RED, ROSE, SK, ST, TE, WHITE, XX, YY, Bust, Mask, area, curve, grow, hues, oval, put
from pix import INK, PAL

Pt = Sequence[float]
At = Callable[..., tuple[float, ...]]

COAT = [PAL["void"][0], NI[0], HA[0], ST[0], ST[1]]
TAN = [FOX[0], LA[3], FOX[1], FOX[2], FOX[3]]
MILK = [IV[0], IV[1], IV[2], IV[3], WHITE]
GILT = [BR[0], BR[1], BR[2], BR[3], FI[4]]
TONGUE = [ROSE[0], ROSE[1], ROSE[2], SK[3]]
SAEK = [[RED[1], RED[2], RED[3]], [BR[1], BR[3], FI[4]], [BL[2], BL[3], BL[4]], [IV[2], WHITE, WHITE], [TE[1], TE[2], TE[3]]]
INNER = (XX > 0) & (XX < 71) & (YY > 0)  # 칸 가장자리에 외곽선이 설 자리를 남긴다

# K 먹선, w 흰자, v 흰자의 그늘, b·B 눈동자의 밝은 아래쪽
EYE = {"K": INK, "w": WHITE, "v": IV[2], "b": FOX[1], "B": FOX[2]}
BRIGHT = [
    "....KKKKKK....",
    "..KKKwwwwwKK..",
    ".KKKKKKKwwwwK.",
    ".KKKKKKKKwwwwK",
    "KKKwwwKKKKwwwK",
    "KKKwwwKKKKwwwK",
    "KKKwwwKKKKwwwK",
    "KKKKKKKKKKwwwK",
    "KKKbbKKwwKwwvK",
    "KKKBBbbwwKwwvK",
    ".KKBBBBbKwwvK.",
    ".KwKKKKKwwwvK.",
    "..KKwwwwvvKK..",
    "....KKKKKK....",
]
BRIGHT_FAR = [
    "...KKKKK..",
    ".KKKwwwwK.",
    ".KKKKKwwwK",
    "KKKKKKKwwK",
    "KKwwKKKwwK",
    "KKwwKKKwwK",
    "KKwwKKKwwK",
    "KKKKKwKwwK",
    "KKbbKwKwvK",
    "KKBBBbKwvK",
    ".KKKKKwwvK",
    ".KKwwwvvK.",
    "...KKKKK..",
]
# 코앞의 냄새에 눈이 몰렸다
GRAVE = [
    "...KKKKKKKK...",
    ".KKwwwwwwwwKK.",
    "KKwwwwwwwwwwwK",
    "KwKKKKwwwwwwwK",
    "KKKKKKKwwwwwwK",
    "KKwwKKKwwwwwvK",
    "KKwwKKKwwwwwvK",
    "KKKKKKKwwwwwvK",
    "KKKbbKKwwwwvK.",
    ".KKBBKwwwwvvK.",
    "..KKwwwwvvKK..",
    "....KKKKKK....",
]
GRAVE_FAR = [
    "..KKKKKK..",
    ".KwwwwwwK.",
    "KwwwwwwwwK",
    "KKKKKwwwwK",
    "KKKKKKwwwK",
    "KwwKKKwwvK",
    "KwwKKKwwvK",
    "KKKKKKwwvK",
    "KKbbKwwvK.",
    ".KBBwwvK..",
    "..KKKKK...",
]


def turn(deg: float, cx: float, cy: float, dx: float = 0, dy: float = 0) -> At:
    """머리를 (cx, cy) 둘레로 기울여 옮기는 자리바꿈. 양수면 주둥이를 든다. 셋째 값은 그대로 넘긴다"""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return lambda x, y, *z: (cx + dx + (x - cx) * c - (y - cy) * s, cy + dy + (x - cx) * s + (y - cy) * c, *z)


def polar(p: Pt, deg: float, r: float) -> tuple[float, float]:
    """위가 90도인 방향으로 r만큼 옮긴 자리"""
    a = math.radians(deg)
    return p[0] + math.cos(a) * r, p[1] - math.sin(a) * r


def jag(m: Mask, amp: float = 1.5) -> Mask:
    """영역의 가장자리를 털끝처럼 들쭉날쭉하게 민다"""
    wob = (np.sin(XX * 1.25 + YY * 0.45) + 0.5 * np.sin(XX * 0.6 - YY * 1.1)) * amp
    up, down = m.copy(), m.copy()
    for i in (1, 2):
        up |= np.roll(m, -i, 0) & (wob > i)
        down &= ~(~np.roll(m, i, 0) & (wob < -i))
    return np.where(wob > 0, up, down)


def hairs(b: Bust, spots: Sequence[tuple[float, float, float]], clip: Mask, d: int = 1) -> None:
    """세 가닥씩 모은 털결. 값은 (x, y, 눕는 쪽)"""
    for x, y, deg in spots:
        for i, ln in enumerate((3, 5, 3)):
            p = polar((x, y), deg - 90, (i - 1) * 2.6)
            b.step(b.strand([p, polar(p, deg, ln)], [0.6, 0.5]), COAT, d, clip)


# ---------------------------------------------------------------- 몸과 목줄
def neck(b: Bust) -> Mask:
    m = area((17, 80, 1), (22, 66), (30, 56), (40, 40), (56, 34), (63, 44), (67, 56), (70, 66), (71, 80, 1)) & INNER
    b.form(m, COAT, 13, 0.04, INK)
    # 흰 가슴과 그 둘레의 누런 털
    bib = area((10, 84), (18, 62), (28, 52), (40, 56), (41, 66), (38, 84))
    b_out = bib
    for _ in range(4):
        b_out = grow(b_out)
    hues(b, jag(b_out) & m, COAT, TAN)
    hues(b, jag(bib) & m, TAN, MILK)
    return m


def collar(b: Bust, pts: Sequence[Pt], clip: Mask, bell: Pt) -> None:
    """색동 목줄과 커다란 방울"""
    m = b.strand(pts, [4.4] * len(pts)) & grow(clip) & INNER
    b.sep(m, INK)
    s = curve(pts, n=40)
    t = np.hypot(XX[..., None] - s[:, 0], YY[..., None] - s[:, 1]).argmin(-1)
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(s, axis=0).T))])[t]
    side = np.hypot(XX + 1.2 - s[t, 0], YY + 1.6 - s[t, 1])
    for i in range(int(run.max() // 7.4) + 1):
        q = m & (run >= i * 7.4) & (run < i * 7.4 + 7.4)
        c = SAEK[i % 5]
        b.fill(q, c[1])
        b.fill(q & (side > 4.2) & (YY > s[t, 1]), c[0])
        b.fill(q & (side > 3.6) & (YY < s[t, 1]) & (XX < s[t, 0] + 2), c[2])
    x, y = bell
    b.form(b.strand([(x + 1, y - 10), (x, y - 6)], [2.6, 2.2]) & INNER, SAEK[0], 3, 0.1, INK, soft=1)
    k = oval(x, y, 8, 7.6) & INNER
    b.form(k, GILT, 8, 0.04, INK)
    for v, c in ((-1, BR[0]), (0, BR[3]), (2, BR[0])):
        b.line([(x - 8, y + v - 0.6), (x, y + v + 0.6), (x + 8, y + v - 0.6)], c, k)
    b.fill(oval(x, y + 4.6, 1.8, 1.4), INK, k)
    b.fill((np.abs(XX - x) < 0.6) & (YY > y + 4), INK, k)
    b.px(WHITE, (round(x) - 4, round(y) - 4), (round(x) - 3, round(y) - 5), (round(x) - 4, round(y) - 5))


# ---------------------------------------------------------------- 머리
def ear(b: Bust, p: Pt, deg: float, ln: float, w: float, far: bool = False) -> None:
    """선 귀. 안쪽의 살빛 둘레에 누런 털이 비친다"""
    t = polar(p, deg, ln)
    mid = polar(p, deg, ln * 0.5)
    m = area(polar(polar(p, deg + 90, w), deg, -5), (*polar(mid, deg + 90, w * 0.86), ), (*t, 1), polar(mid, deg - 90, w * 0.84), polar(polar(p, deg - 90, w), deg, -5)) & INNER
    b.form(m, COAT, 6, -0.05 if far else 0.06, INK)
    q = area(polar(polar(p, deg + 90, w * 0.5), deg, -3), polar(mid, deg + 90, w * 0.46), (*polar(p, deg, ln * 0.82), 1), polar(mid, deg - 90, w * 0.4), polar(polar(p, deg - 90, w * 0.5), deg, -3)) & m
    b.fill(grow(q) & m, FOX[1] if far else FOX[2])
    b.form(q, ROSE[:2] if far else ROSE, 5, 0.1, soft=1)


def skull(b: Bust, h: At) -> Mask:
    m = area(*(h(*q) for q in ((27, 17), (36, 12), (48, 12.4), (57, 19), (61, 30), (60, 38), (62.6, 45), (57, 46), (57.6, 53), (51, 51), (47, 56.4), (41, 52), (30, 48), (20, 40), (18, 30), (20, 22)))) & INNER
    b.form(m, COAT, 17, 0.06, INK)
    # 볼은 누렇고 주둥이로 갈수록 희다
    hues(b, jag(area(*(h(*q) for q in ((70, 40), (56, 39), (48, 36), (38, 40), (28, 35), (8, 35), (8, 70), (70, 70))))) & m, COAT, TAN)
    hues(b, jag(area(*(h(*q) for q in ((47, 50), (43, 43), (36, 40), (28, 34), (8, 34), (8, 70), (44, 70))))) & m, TAN, MILK)
    # 이마에서 콧등으로 내려오는 흰 줄
    hues(b, area(*(h(*q) for q in ((29.6, 6), (35, 6), (34, 18), (34.6, 28), (37, 37), (24, 37), (29.4, 28), (30, 18)))) & m, COAT, MILK)
    return m


def snout(b: Bust, h: At, m: Mask, flare: float = 0) -> None:
    """길쭉한 흰 주둥이와 젖은 코"""
    s = area(*(h(*q) for q in ((3, 35), (6, 29.6), (15, 28), (25, 29), (34, 34), (37, 40), (32, 44.6), (20, 47), (9, 46), (4, 42)))) & INNER
    ring = grow(s) & ~s
    b.form(s, MILK, 11, 0.1, INK)
    # 볼과 만나는 뒤쪽은 먹선 대신 그늘로 잇는다
    x, y = h(24, 41)
    b.fill(ring & m & ((XX > x) | (YY < y)) & (YY < h(35, 42)[1]), IV[2])
    for u, v in ((20, 37), (15, 41), (23, 41.6)):
        i, j = h(u, v)
        b.px(IV[1], (round(i), round(j)))
    b.line([h(7, 36), h(7.4, 41), h(9.6, 45.6)], IV[1], s)
    n = oval(*h(7.4, 31.4), 6.4 + flare, 5 + flare * 0.9, -8) & INNER
    b.form(n, [INK, INK, HA[0], HA[1], HA[2]], 6, 0.04, INK, soft=2)
    x, y = h(5.6, 28.6)
    b.fill(oval(x, y, 2, 1), WHITE, n)


def spots(b: Bust, h: At, m: Mask, near: Pt, far: Pt, tilt: float = 0) -> None:
    """눈썹 노릇을 하는 누런 점 둘"""
    b.form(oval(*h(*far), 4, 3.1, -14 + tilt), TAN[1:], 3.4, 0.14, clip=m, soft=1)
    b.form(oval(*h(*near), 5.8, 3.6, 12 + tilt), TAN[1:], 4, 0.14, clip=m, soft=1)


def stare(b: Bust, p: Pt, rows: Sequence[str]) -> None:
    b.grid(round(p[0] - len(rows[0]) / 2), round(p[1] - len(rows) / 2), rows, EYE)


# ---------------------------------------------------------------- 표정
def normal() -> Bust:
    """혀를 내밀고 활짝 웃는다"""
    b = Bust()
    h = turn(3, 40, 40, 0, 0)
    n = neck(b)
    hairs(b, ((60, 62, -60), (52, 66, -70), (64, 70, -60)), n)
    collar(b, [(18, 64), (28, 69), (42, 68), (56, 60), (66, 46)], n, (39.6, 66))
    ear(b, h(27, 18), 100, 15, 5.4, True)
    ear(b, h(50, 17), 74, 18, 6.6)
    m = skull(b, h)
    # 벌어진 아래턱과 입속
    b.form(b.strand([h(41, 45), h(33, 55), h(22, 59), h(13, 58)], [6, 5.4, 4.6, 3.6]) & INNER, MILK, 5, 0.04, INK)
    gap = area(*(h(*q) for q in ((7, 44), (22, 42), (37, 36), (43, 38.6), (40, 47), (32, 53), (21, 56), (12, 55)))) & INNER
    b.sep(gap, INK)
    b.fill(gap, RED[0])
    tongue = b.strand([h(29, 46), h(22, 50), h(18, 57), h(17.6, 63.4)], [4, 5, 5.6, 5.4]) & INNER
    b.form(tongue, TONGUE, 5, 0.08, INK, soft=2)
    b.line([h(26, 48), h(20, 53), h(17.6, 62)], ROSE[0], tongue)
    snout(b, h, m)
    # 볼 안쪽까지 올라간 입꼬리
    b.line([h(39, 36), h(43, 36), h(45.4, 39)], LA[1])
    spots(b, h, m, (45, 16.4), (24, 17))
    stare(b, h(24.6, 27), BRIGHT_FAR)
    stare(b, h(43, 28.4), BRIGHT)
    hairs(b, ((54, 28, -80), (39, 17, 100)), m)
    return b


def puzzled() -> Bust:
    """고개를 갸웃하고 코를 벌름거린다. 웃음기가 없다"""
    b = Bust()
    h = turn(-15, 42, 40, 4, 3)
    n = neck(b)
    hairs(b, ((60, 62, -60), (52, 66, -70), (64, 70, -60)), n)
    collar(b, [(18, 64), (28, 69), (42, 68), (56, 60), (66, 46)], n, (41, 65.4))
    # 먼 귀는 쫑긋 서고 가까운 귀는 옆으로 눕는다
    ear(b, h(27, 18), 112, 15, 5.4, True)
    ear(b, h(53, 20), 40, 19, 6.6)
    m = skull(b, h)
    snout(b, h, m, 0.8)
    # 굳게 다문 입
    b.line([h(12, 46.6), h(20, 48), h(29, 46.6), h(35, 44), h(38, 45.6), h(39, 48)], INK, m | (YY > 0))
    spots(b, h, m, (43, 14), (25.6, 17), -15)
    stare(b, h(24, 27.6), GRAVE_FAR)
    stare(b, h(43, 28), GRAVE)
    hairs(b, ((57, 34, -80), (47, 20, 100)), m)
    # 벌름거리는 코
    x, y = h(4.4, 33)
    b.fill(oval(x, y, 1.6, 1.1, -20), INK)
    b.line([h(12.6, 26), h(15, 28.6), h(15.4, 32)], IV[2])
    c, free = h(8, 31), INNER & ~grow(b.on)
    for r, t0, t1 in ((11, 88, 146), (15.4, 96, 132)):
        b.line([polar(c, t, r) for t in np.linspace(t0, t1, 5)], WHITE, free)
    return b


def main() -> None:
    put("balldog", [("normal", normal), ("puzzled", puzzled)], book="faces_ballalley")


if __name__ == "__main__":
    main()
