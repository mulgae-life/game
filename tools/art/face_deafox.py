"""귀 닫은 소의 대화창 얼굴.

실행: python3 tools/art/face_deafox.py [--preview 폴더]
결과: public/assets/face_deafox.png(72x72, normal·prick), sheets/faces_bellhill.json(표정 순서)
색과 장식은 몸 그림(den_bellhill.py의 왕)을 따른다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np

from faces_boss import BR, DI, FI, FOX, HA, IV, LA, LE, N, PA, RED, RO, ROSE, SK, WHITE, XX, YY, Bust, Mask, area, curve, grow, hues, oval, put
from pix import INK, PAL

Pt = Sequence[float]
At = Callable[..., tuple[float, ...]]

GLOW = PAL["glow"][0]
HIDE = [LA[1], FOX[0], FOX[1], LA[4], FOX[2]]
SOCK = [FOX[0], FOX[1], FOX[2], FOX[3], PA[3]]
EAR = [LA[0], LA[1], FOX[0], LA[3]]
FUZZ = [FOX[0], FOX[1], FOX[2], FOX[3]]
PALE = [PA[0], PA[1], PA[2], PA[3], IV[3]]
SNOUT = [SK[0], SK[1], SK[2], SK[3], GLOW]
HORN = [RO[2], RO[3], RO[4], RO[5], IV[3]]
HORN_TIP = [HA[0], HA[1], HA[2], HA[3], RO[4]]
GREY = [IV[0], IV[1], IV[2], IV[3], WHITE]
PETAL = [ROSE[0], ROSE[1], ROSE[2], GLOW]
STEM = [LE[1], LE[2], LE[3], LE[4]]
BELT = [LA[0], LA[1], LA[2], LA[3]]
GILT = [BR[0], BR[1], BR[2], BR[3], FI[4]]
INNER = (XX > 0) & (XX < N - 1) & (YY > 0)  # 칸 가장자리에 외곽선이 설 자리를 남긴다

# K 먹선, w 흰자, v 흰자의 그늘, b·B 눈동자의 밝은 아래쪽, L·l·m 눈꺼풀
EYE = {"K": INK, "w": WHITE, "v": IV[2], "b": FOX[1], "B": FOX[2], "L": FOX[3], "l": FOX[2], "m": LA[4]}
SLEEPY = [
    "....KKKKKKK....",
    "..KKLLLLLLLKK..",
    ".KLLLLLLLLLLLK.",
    "KLLLLLLLLLLLLlK",
    "KLLLLLLLLLLlllK",
    "KlllllllllllmmK",
    "KKKKKKKKKKKKKKK",
    "KwKKKKKKwwwwwKK",
    "KwbKKwwKwwwwvK.",
    ".KBbKKKKwwwvK..",
    "..KKBbKwwvKK...",
    "....KKKKKK.....",
]
SLEEPY_FAR = [
    "...KKKKK....",
    ".KKLLLLLKK..",
    "KLLLLLLLLlK.",
    "KLLLLLLLllK.",
    "KlllllllmmK.",
    "KKKKKKKKKKKK",
    "KKKKKwwwwwK.",
    "KbKKwKwwwvK.",
    "KBbKKKwwvK..",
    ".KKBbKwKK...",
    "...KKKK.....",
]
OPEN = [
    "....KKKKKKK....",
    "..KKwwwwwwwKK..",
    ".KwKKKKKwwwwwK.",
    ".KKKKKKKKwwwwK.",
    "KwKwwwKKKwwwwwK",
    "KKKwwwKKKKwwwwK",
    "KKKwwwKKKKwwwwK",
    "KKKKKKKKKKwwwvK",
    "KKKKKKKwwKwwwvK",
    "KKbbKKKwwKwwwvK",
    "KwKBBbbbKwwwvvK",
    ".KwKBBBKwwwwvK.",
    ".KKwwwwwwwwvKK.",
    "..KKvvvvvvKK...",
    "....KKKKKK.....",
]
OPEN_FAR = [
    "...KKKKKK...",
    ".KKwwwwwwKK.",
    ".KKKKKKwwwK.",
    "KKKKKKKKwwwK",
    "KKwwwKKKwwwK",
    "KKwwwKKKwwwK",
    "KKwwwKKKwwwK",
    "KKKKKKKKwwvK",
    "KKKKKwwKwwvK",
    "KbbKKwwKwwvK",
    "KKBBbbKwwvvK",
    ".KKBBKwwwvK.",
    ".KKwwwwwvKK.",
    "...KKKKKK...",
]


class Ox(Bust):
    def form(self, m: Mask, *args, **kw) -> Mask:
        return super().form(m & INNER, *args, **kw)


def turn(deg: float, cx: float, cy: float, dx: float = 0, dy: float = 0) -> At:
    """(cx, cy) 둘레로 기울여 옮기는 자리바꿈. 셋째 값은 그대로 넘긴다"""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return lambda x, y, *k: (cx + dx + (x - cx) * c - (y - cy) * s, cy + dy + (x - cx) * s + (y - cy) * c, *k)


def many(h: At, pts: Sequence[Pt]) -> list[tuple[float, ...]]:
    return [h(*p) for p in pts]


def near(p: Pt) -> tuple[int, int]:
    return round(p[0]), round(p[1])


# ---------------------------------------------------------------- 목과 워낭
def neck(b: Bust) -> None:
    m = b.form(area((26, 80, 1), (34, 58), (44, 30), (56, 20), (66, 24), (70, 38), (71, 56), (71, 80, 1)), HIDE, 14, 0.06, INK)
    belt = [(58, 21), (66, 32), (67, 45), (61, 56), (50, 61), (36, 62)]
    k = b.form(b.strand(belt, [4] * 6) & grow(m), BELT, 4, 0.1, INK, soft=1)
    s = curve(belt, n=40)
    for i in range(14, len(s) - 60, 22):
        x, y = near(s[i])
        b.fill((np.abs(XX - x) <= 1) & (np.abs(YY - y) <= 1), BR[1], k)
        b.px(BR[3], (x, y), (x - 1, y - 1), (x, y - 1), (x - 1, y))


def bell(b: Bust, x: float, y: float) -> None:
    """목줄에 걸린 커다란 놋 워낭. 어깨만 보이고 아래는 칸에서 잘린다. (x, y)는 앞 모서리의 왼쪽 위"""
    b.form(b.strand([(x + 3, y + 3), (x + 3, y - 3), (x + 13, y - 3), (x + 13, y + 3)], [1.9] * 4), BELT[1:], 2, 0.1, INK, soft=1)
    side = area((x + 13, y + 2, 1), (x + 18, y, 1), (x + 23, y + 26, 1), (x + 17, y + 26, 1))
    b.form(side, GILT[:3], 5, 0.02, INK)
    m = b.form(area((x, y + 2, 1), (x + 13, y + 2, 1), (x + 17, y + 26, 1), (x - 5, y + 26, 1)), GILT, 7, 0.06, INK)
    t = area((x, y + 2, 1), (x + 5, y - 1, 1), (x + 18, y - 1, 1), (x + 13, y + 2.6, 1)) & INNER
    b.sep(t, INK)
    b.fill(t, FI[4])
    # 새긴 풀잎 무늬
    for q in ([(x + 6, y + 6), (x + 6, y + 20)], [(x + 2, y + 8), (x + 6, y + 12)], [(x + 10, y + 8), (x + 6, y + 12)]):
        b.line(q, BR[1], m)
    b.line([(x, y + 6), (x - 1.6, y + 14)], WHITE, m)


# ---------------------------------------------------------------- 뿔, 귀, 꽃
def horn(b: Bust, pts: Sequence[Pt], r: Sequence[float], far: bool = False) -> None:
    """닳은 큰 뿔. 밑동에 나이테가 지고 끝이 뭉툭하다"""
    m = b.form(b.strand(pts, r), HORN[:4] if far else HORN, 6, 0.08, INK, soft=2)
    s = curve(pts, n=30)
    t = np.hypot(XX[..., None] - s[:, 0], YY[..., None] - s[:, 1]).argmin(-1) / (len(s) - 1)
    hues(b, m & (t > 0.76), HORN, HORN_TIP)
    for k in (0.14, 0.26, 0.38, 0.52, 0.64):
        b.step(m & (np.abs(t - k) < 0.018), HORN, -1)


def droop(b: Bust, pts: Sequence[Pt], fold: Sequence[Pt], far: bool) -> None:
    """축 늘어져 귓구멍을 덮은 귀. 가장자리에 옅은 솜털이 돈다"""
    m = b.form(area(*pts), EAR, 8, -0.02 if far else 0.12, INK)
    b.step(b.strand(fold, [1.3, 1.6, 0.6]), EAR, -1, m)
    b.step(b.strand([(x - 2.4, y + 1) for x, y in fold], [0.8, 1, 0.5]), EAR, 1, m)
    if not far:
        wob = np.sin(XX * 1.3 + YY * 1.7) * 0.7
        inner = area(*pts)
        for _ in range(2):
            inner &= ~grow(~inner)
        hues(b, m & ~inner & (YY > fold[0][1] + 5 + wob * 2), EAR, FUZZ)


def prick_ear(b: Bust, h: At) -> None:
    """쫑긋 선 귀. 분홍 속이 이쪽을 본다"""
    m = b.form(area(*many(h, ((45, 24), (40.4, 17), (40.6, 8), (45, 1.8), (49.8, -3, 1), (55, 3.4), (57.8, 12), (56, 20), (50, 26)))), EAR[1:], 6, 0.14, INK)
    q = area(*many(h, ((47, 23), (43.4, 16), (43.8, 9), (46.8, 4.4), (49.7, 1.2, 1), (53, 5.8), (54.6, 13), (53, 21)))) & m
    b.fill(grow(q) & m, FOX[3])
    b.form(q, ROSE + [GLOW], 4, -0.16, soft=2)
    # 귀뿌리의 허연 솜털
    for u, v, w in ((46.4, 17, 1.3), (48.8, 15, 1.5), (51.4, 17, 1.3)):
        b.form(b.strand(many(h, ((u, 24), (u - 0.4, 19), (u + 0.8, v))), [w, w * 0.8, 0.4]) & m, PALE[1:], 2, 0.1, PA[0], soft=0)


def flower(b: Bust, x: float, y: float) -> None:
    """귀에 꽂은 분홍 꽃 한 줄기"""
    for pts, r in (([(x + 2, y + 1), (x + 8, y + 3), (x + 13, y + 1)], [1, 2.6, 0.4]), ([(x + 1, y + 2), (x + 4, y + 8), (x + 9, y + 12)], [1, 2.3, 0.4])):
        m = b.form(b.strand(pts, r), STEM, 2.4, 0.1, INK, soft=1)
        b.line(pts, STEM[0], m)
    ring = [(x + math.cos(math.radians(t)) * 4.2, y - math.sin(math.radians(t)) * 4.2) for t in (306, 234, 18, 162, 90)]
    for u, v in ring:
        b.sep(oval(u, v, 3.5, 3.5) & INNER, INK)
        b.fill(oval(u, v, 3.5, 3.5) & INNER, ROSE[1])
    for u, v in ring:
        b.form(oval(u, v, 3.4, 3.4), PETAL, 3.4, 0.16, ROSE[0], soft=1)
    b.form(oval(x, y, 2.6, 2.6), BR[2:] + [FI[4]], 2.6, 0.1, LA[2], soft=1)


# ---------------------------------------------------------------- 머리
def skull(b: Bust, h: At) -> Mask:
    m = b.form(area(*many(h, ((16, 17), (32, 13), (47, 17), (52, 27), (51.4, 38), (47, 48), (40, 56), (24, 58), (12, 51), (10.6, 38), (11.4, 26)))), HIDE, 15, 0.1, INK)
    # 눈가의 옅은 털. 몸 그림의 무늬 그대로다
    wob = np.sin(XX * 1.5 + YY * 0.9) * 0.05
    for u, v, rx, ry in ((41.6, 31, 10.4, 9.4), (19.6, 31, 8.4, 9)):
        x, y = h(u, v)
        hues(b, m & (np.hypot((XX - x) / rx, (YY - y) / ry) + wob < 1), HIDE, SOCK)
    # 콧등의 빛
    b.step(b.strand(many(h, ((30, 24), (28.6, 31), (27, 38))), [1.6, 2.2, 1.2]), HIDE, 1, m)
    return m


def muzzle(b: Bust, h: At, m: Mask) -> None:
    s = b.form(area(*many(h, ((2.4, 49), (6, 42), (15, 38.6), (29, 38.6), (39, 42), (43.4, 50), (41, 58), (32, 62.6), (18, 62.6), (6.6, 58)))), PALE, 10, 0.12, INK)
    # 콧등과 만나는 위쪽은 먹선 대신 짙은 털빛으로 잇는다
    y = h(20, 43)[1]
    b.fill(grow(s) & ~s & m & (YY < y), FOX[0])
    n = area(*many(h, ((5, 47), (11, 41.6), (28, 41.6), (36, 45.4), (36, 51.6), (28, 56), (14, 56), (6, 53)))) & s
    b.sep(n, SK[0], s)
    b.form(n, SNOUT, 8, 0.2, soft=6)
    for u, v, rx, rot in ((11.4, 48.6, 3.9, -24), (29.6, 48.6, 4.3, 24)):
        q = oval(*h(u, v), rx, 3, rot) & n
        b.fill(np.roll(grow(q), 1, 0) & n & ~grow(q), GLOW)
        b.fill(q, INK)
        b.fill(q & np.roll(~q, -1, 0) & (XX > h(u, v)[0] - 2), SK[0])
    # 젖은 코의 빛
    b.line(many(h, ((15, 43.6), (18, 43), (20, 43))), WHITE, n)
    b.px(WHITE, near(h(23.6, 43.2)))
    b.line(many(h, ((20.4, 56), (20.2, 62))), PA[0], s)
    for u, v in ((7, 56), (10, 59), (13.6, 57.6), (33, 58), (36.6, 55), (29, 60)):
        b.px(PA[0], near(h(u, v)))


def beard(b: Bust, h: At, x: float, y: float) -> None:
    """한 덩어리로 늘어진 허연 턱수염"""
    m = area(*many(h, ((x - 8, y - 2), (x + 8, y - 2), (x + 7.4, y + 4), (x + 3, y + 10), (x - 1, y + 14, 1), (x - 5, y + 9), (x - 8, y + 4))))
    b.form(m, GREY[:4], 6, 0.12, INK)
    for u in (-4.4, -0.4, 3.6):
        b.line(many(h, ((x + u, y), (x + u * 0.8, y + 5), (x + u * 0.3 - 0.6, y + 11))), IV[0], m)


def grass(b: Bust, blades: Sequence[Sequence[Pt]]) -> None:
    for i, q in enumerate(blades):
        m = b.form(b.strand(q, [1.4, 1.5, 0.4]), STEM, 1.6, 0.14, INK, soft=0)
        b.line([(x, y - 0.6) for x, y in q], STEM[3 if i % 2 else 2], m)


def mane(b: Bust, h: At) -> None:
    """두 뿔 사이의 허연 곱슬머리. 뿌리는 한 뭉치고 끝만 갈라진다"""
    locks = (
        (((22, 11), (15, 12), (11.6, 20.6)), 2.9), (((41, 11), (48, 11.6), (51.6, 19)), 2.7), (((24, 10), (18, 13), (15.6, 22)), 2.9), (((39, 10), (45, 13), (46.4, 20.6)), 2.7),
        (((26.6, 9), (22.6, 14), (22.6, 21)), 2.7), (((36.4, 9), (40.6, 14), (40.4, 21)), 2.7), (((29, 8.6), (27, 16), (27.6, 25)), 2.5), (((34, 8.6), (36, 16), (34.6, 24)), 2.5),
        (((31.6, 8.4), (32, 17), (30.4, 30)), 2.6),
    )
    for q, w in locks:
        b.form(b.strand(many(h, q), [w, w * 0.9, 0.5]), GREY[:4], w, 0.1, INK, soft=1)
    for q, w in locks:
        b.form(b.strand(many(h, q), [w, w * 0.85, 0.5]), GREY[:4], w, 0.1, IV[0], soft=1)
    # 정수리의 빛. 넓게 덮으면 흰 모자로 보인다
    b.form(area(*many(h, ((24, 9.6), (28, 6.8), (35, 6.8), (39.4, 9.6), (35.6, 11), (31.6, 9.4), (27.6, 11)))), GREY[1:], 4, -0.06)


def brows(b: Bust, h: At, close: Sequence[Pt], far: Sequence[Pt]) -> None:
    for q in (far, close):
        b.form(b.strand(many(h, q), [1.2, 2.3, 2.1, 0.7]), GREY[1:], 2.6, 0.2, INK, soft=1)


# ---------------------------------------------------------------- 표정
def normal() -> Bust:
    """반쯤 감은 눈으로 한쪽 볼에 풀을 몰아 씹는다"""
    b = Ox()
    h = turn(0, 32, 40)
    neck(b)
    bell(b, 51, 58)
    horn(b, [(19, 17), (10, 16), (5, 11), (4.4, 4.6)], [5.4, 5, 3.8, 2.6], True)
    horn(b, [(44, 17), (56, 15.6), (64, 11), (66.4, 4.6)], [6, 5.6, 4.2, 2.7])
    droop(b, [(13, 22), (7, 24), (3, 32), (2.4, 42), (5.4, 48), (9, 46), (12, 38), (14, 29)], [(11, 25), (7.6, 33), (6.4, 43)], True)
    # 한쪽으로 밀린 아래턱
    b.form(area((10, 58), (24, 60), (41, 57), (42, 64), (34, 70), (20, 71), (11, 66)), PALE, 7, -0.04, INK)
    beard(b, h, 25, 65)
    m = skull(b, h)
    # 풀을 몰아넣어 불룩한 볼
    ch = b.form(oval(45, 48, 8.6, 8.6), HIDE, 8, 0.34, LA[1])
    b.line([(48, 43), (51, 47), (50.4, 52)], FOX[1], ch)
    muzzle(b, h, m)
    b.line([(41, 58), (45, 57), (47.6, 54)], INK)
    grass(b, [[(12, 60), (7, 60), (2.4, 56)], [(13, 61), (7, 64), (2.4, 66)], [(15, 62), (12, 67), (8, 71)]])
    mane(b, h)
    b.grid(34, 26, SLEEPY, EYE)
    b.grid(14, 26, SLEEPY_FAR, EYE)
    brows(b, h, [(33, 24.6), (38, 21), (45, 20.8), (52, 25.6)], [(27, 24.6), (22, 21.4), (17, 21.6), (11.6, 26)])
    droop(b, [(49, 21), (56, 21), (62, 28), (64.6, 38), (63, 50), (59.4, 55), (55, 49), (51.6, 40), (49.4, 30)], [(53, 24), (58, 35), (59, 47)], False)
    flower(b, 53.6, 21)
    return b


def prick() -> Bust:
    """한쪽 귀가 쫑긋 서고 눈이 다 뜨였다. 씹기를 멈췄다"""
    b = Ox()
    h = turn(4, 32, 60, 0, 2)
    neck(b)
    bell(b, 51, 58)
    horn(b, [h(19, 17), h(10, 16), (5.6, 10), (5.4, 4)], [5.4, 5, 3.8, 2.6], True)
    horn(b, [h(44, 17), (58, 19), (65.6, 13), (67.4, 5)], [6, 5.6, 4, 2.6])
    droop(b, many(h, ((13, 22), (7, 24), (3, 32), (1.6, 42), (4.4, 48), (8.4, 46), (12, 38), (14, 29))), many(h, ((11, 25), (7.6, 33), (6, 43))), True)
    b.form(area(*many(h, ((11, 58), (24, 60), (38, 57), (38, 63), (31, 68), (18, 68), (11, 64)))), PALE, 7, -0.04, INK)
    beard(b, h, 24, 63)
    m = skull(b, h)
    muzzle(b, h, m)
    # 물고만 있는 풀이 축 처졌다
    grass(b, [[(8, 59), (4.6, 61), (2.2, 66)], [(10, 61), (6.4, 65), (4, 71.6)], [(12.6, 62.4), (11.4, 67), (9.4, 74)]])
    mane(b, h)
    x, y = near(h(41.6, 31.6))
    b.grid(x - 7, y - 7, OPEN, EYE)
    x, y = near(h(19.6, 31.6))
    b.grid(x - 6, y - 7, OPEN_FAR, EYE)
    brows(b, h, [(33, 22.4), (38, 17.6), (45, 17.4), (52, 22)], [(27, 22.4), (22, 18), (17, 18), (11.6, 22)])
    prick_ear(b, h)
    flower(b, *near(h(57, 24.6)))
    return b


def main() -> None:
    put("deafox", [("normal", normal), ("prick", prick)], book="faces_bellhill")


if __name__ == "__main__":
    main()
