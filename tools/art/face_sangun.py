"""산군의 대화창 얼굴.

실행: python3 tools/art/face_sangun.py [--preview 폴더]
결과: public/assets/face_sangun.png(72x72, normal·warm), sheets/faces_tigeryard.json(표정 순서)
색과 장식은 den_tigeryard.py의 몸 그림과 같다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np

from faces_boss import BL, BR, DI, FF, IV, LA, LE, N, NI, PA, RED, ROSE, ST, WHITE, XX, YY, Bust, Mask, Ramp, area, curve, oval, put
from pix import INK, Cv, rgba

At = Callable[..., tuple[float, ...]]
Pt = Sequence[float]

FUR = [ST[1], NI[4], ST[3], ST[4], WHITE]
MUZZLE = [IV[1], IV[2], IV[3], WHITE]
HAIR = [IV[2], IV[3], WHITE]
SNOW = [BL[4], ST[4], WHITE]
STRAW = [DI[2], DI[4], PA[2], PA[3]]
WOOD = [DI[0], LA[2], DI[2], DI[3]]
MARK = NI[1]  # 먹으로 그은 줄무늬
INNER = (XX > 0) & (XX < N - 1) & (YY > 0)  # 칸 가장자리에 외곽선이 설 자리를 남긴다

# K 먹선, t c l v 홍채의 어두운 쪽에서 밝은 쪽, w 흰자, g 흰자의 그늘, s 눈꺼풀의 주름
EYE = {"K": INK, "t": FF[0], "c": FF[1], "l": FF[2], "v": FF[3], "w": WHITE, "g": ST[3], "s": NI[4]}
# 눈꺼풀이 바깥으로 처져야 노려보지 않고 굽어본다
CALM = [
    "...sssssss......",
    ".ss.......ss....",
    "s...........ss..",
    "KKKKKKK.......s.",
    "KKKKKKKKKKKK....",
    ".KtKKKKtwKKKKKK.",
    ".KcwKKKcwwwwKKKK",
    ".KclKKKlwwggKK..",
    "..KllllvggKK....",
    "...KKKKKKK......",
]
CALM_FAR = [
    "...sssss...",
    ".ss.....ss.",
    "s.........s",
    "....KKKKKKK",
    "KKKKKKKKKKK",
    "KKtKKKtwKK.",
    ".KcwKKcwwK.",
    ".KclKKlwgK.",
    "..KlllvgK..",
    "...KKKKK...",
]
SMILE = [
    "....KKKKKKKK....",
    "..KKKKKKKKKKKK..",
    ".KKKcKKKclwwKKK.",
    "KKKwcKKKclwwwKKK",
    "KK.KKKKKKKKKK.KK",
    "K..............K",
    "................",
    "...s.......s....",
    "....sssssss.....",
]
SMILE_FAR = [
    "...KKKKK...",
    ".KKKKKKKKK.",
    ".KKvcKKcwKK",
    "KKwwcKKcwKK",
    "KK.KKKKKK.K",
    "K..........",
    "...........",
    "..s.....s..",
    "...sssss...",
]


def turn(deg: float, cx: float, cy: float, dx: float = 0, dy: float = 0, size: float = 1) -> At:
    """(cx, cy) 둘레로 돌리고 줄이고 옮기는 자리바꿈. 셋째 값은 그대로 넘긴다"""
    c, s = size * math.cos(math.radians(deg)), size * math.sin(math.radians(deg))
    return lambda x, y, *k: (cx + dx + (x - cx) * c - (y - cy) * s, cy + dy + (x - cx) * s + (y - cy) * c, *k)


def spot(p: Pt) -> tuple[int, int]:
    return math.floor(p[0] + 0.5), math.floor(p[1] + 0.5)


def crumbs(cv: Cv, top: int, most: int) -> None:
    """겹친 가닥의 먹선 사이에 갇힌 부스러기를 먹으로 메운다. 눈에는 닿지 않게 top 줄부터 아래만 본다"""
    a = np.array(cv.im)
    ink = (a == np.array(rgba(INK), np.uint8)).all(-1)
    seen = ink.copy()
    for y, x in zip(*np.nonzero(~ink)):
        if seen[y, x]:
            continue
        seen[y, x] = True
        bit, i = [(y, x)], 0
        while i < len(bit):
            v, u = bit[i]
            i += 1
            for q in ((v - 1, u), (v + 1, u), (v, u - 1), (v, u + 1)):
                if 0 <= q[0] < N and 0 <= q[1] < N and not seen[q]:
                    seen[q] = True
                    bit.append(q)
        if len(bit) <= most and min(v for v, _ in bit) >= top:
            cv.dots([(u, v) for v, u in bit], INK)


class Sage(Bust):
    def done(self) -> Cv:
        self.a[~INNER] = 0
        cv = super().done()
        crumbs(cv, 46, 3)
        return cv

    def stripe(self, pts: Sequence[Pt], w: float, m: Mask) -> None:
        """붓으로 그은 줄무늬. 가장자리에서 굵고 안으로 뾰족하다"""
        self.fill(self.strand(pts, [w, w * 0.9, 0.4]), MARK, m)

    def lock(self, pts: Sequence[Pt], w: Sequence[float], ramp: Ramp, edge: str = INK, bias: float = 0.1) -> Mask:
        """털 한 가닥"""
        return self.form(self.strand(pts, w) & INNER, ramp, max(w), bias, edge, soft=1)


# ---------------------------------------------------------------- 솔가지
def needles(b: Sage, x: float, y: float, r: float, base: float) -> None:
    """부챗살로 벌어진 솔잎 한 움큼"""
    tips = []
    for i, t in enumerate(range(-100, 101, 20)):
        a = math.radians(base + t)
        k = r * (1 if i % 2 else 0.8)
        tips.append((math.cos(a) * k, -math.sin(a) * k))
    m = oval(x, y, r * 0.4, r * 0.4)
    for dx, dy in tips:
        m |= b.strand([(x, y), (x + dx, y + dy)], [1.5, 0.5])
    m &= INNER
    b.sep(m, INK)
    b.fill(m, LE[1])
    for dx, dy in tips:
        b.line([(x + dx * 0.3, y + dy * 0.3), (x + dx, y + dy)], LE[3] if dx + dy < 0 else LE[2], m)


def heap(b: Sage, *spots: tuple[float, float, float]) -> None:
    """소복이 앉은 눈"""
    m = np.zeros((N, N), bool)
    for x, y, r in spots:
        m |= oval(x, y, r, r * 0.8)
    b.form(m & INNER, SNOW, 4, 0.12, INK, soft=1)


def bough(b: Sage) -> None:
    b.lock([(74, 47), (67, 38), (64, 26), (59, 15)], [3.8, 3.4, 2.6, 1.6], WOOD, bias=0.2)
    b.lock([(66, 31), (70, 24), (72, 18)], [1.8, 1.6, 1.4], WOOD, bias=0.02)
    needles(b, 65, 26, 9, 60)
    needles(b, 61, 13, 9.4, 80)
    heap(b, (62.6, 20, 2.8), (67, 19, 3.6))
    heap(b, (57.6, 7.4, 2.8), (62, 5.6, 4.4), (66.6, 7.4, 2.8))


# ---------------------------------------------------------------- 새끼줄에 매단 것들
def rope(b: Sage, pts: Sequence[Pt], w: float) -> None:
    m = b.form(b.strand(pts, [w, w]) & INNER, STRAW, w, 0.05, INK, soft=1)
    s = curve(pts, n=30)
    gone = 0.0
    for p, q in zip(s, s[1:]):
        gone += math.hypot(*(q - p))
        if gone < 5:
            continue
        gone = 0
        ux, uy = (q - p) / math.hypot(*(q - p))
        b.line([(q[0] - uy * w - ux * 2, q[1] + ux * w - uy * 2), tuple(q), (q[0] + uy * w + ux * 2, q[1] - ux * w + uy * 2)], DI[1], m)


def bell(b: Sage, x: float, y: float) -> None:
    b.form(oval(x, y - 6.4, 2, 1.7), BR, 2, 0.1, INK, soft=1)
    b.form(oval(x, y, 6.2, 6), BR, 6, 0.08, INK)
    i, j = spot((x, y))
    b.line([(i - 6, j + 1), (i + 6, j + 1)], BR[0], oval(x, y, 6.2, 6))
    b.fill(oval(i, j + 2.4, 1.6, 1.5), INK)
    b.px(INK, (i, j + 4), (i, j + 5))
    b.px(WHITE, (i - 3, j - 3), (i - 4, j - 2), (i - 3, j - 2))


def shoe(b: Sage, h: At) -> None:
    """짝 없는 꽃신"""
    m = area(*(h(*q) for q in ((-9, -1, 1), (-7, 2.4), (-4, 2), (-1, 0.6), (9, 0, 1), (10.6, 4), (9.6, 8.6, 1), (-4, 9), (-8, 6.6), (-9.4, 2.6)))) & INNER
    b.form(m, RED, 4, 0.14, INK, soft=1)
    # 발이 들어갈 자리가 비어 보여야 운동화가 아니라 꽃신이다
    b.fill(oval(*h(4, 1), 5, 1.8), INK, m)
    b.line([h(-2, 2), h(3, 3.8), h(10, 2.6)], BR[3], m)
    b.line([h(-8, 6.6), h(-3, 8), h(10, 7.6)], IV[3], m)
    x, y = spot(h(-4.4, 4.6))
    b.px(BL[4], (x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))
    b.px(WHITE, (x, y))


def plaque(b: Sage, h: At) -> None:
    """누구 것인지 알 수 없게 된 나무패. 획은 글자가 아니다"""
    m = area(h(-3.6, 1, 1), h(0, -1.6, 1), h(3.6, 1, 1), h(3.6, 16, 1), h(-3.6, 16, 1)) & INNER
    b.form(m, [DI[2], DI[4], DI[5]], 3, 0.15, INK, soft=1)
    b.px(INK, spot(h(0, 1.4)))
    for y in (5, 8, 11):
        b.px(DI[0], *(spot(h(u, v)) for u, v in ((-2, y), (-1, y + 1), (0, y), (1, y + 1))))


def kite(b: Sage, h: At) -> None:
    """찢긴 방패연 조각"""
    m = area(*(h(x, y, 1) for x, y in ((-6, 0), (6, -1), (6.6, 8), (4.4, 10), (5, 13), (1.6, 12), (0, 16), (-2.6, 12), (-6, 14)))) & INNER
    b.sep(m, INK)
    b.fill(m, IV[3])
    b.fill(m & (XX > h(3, 4)[0]), IV[2])
    b.fill(area(h(-9, 6, 1), h(0, 6, 1), h(0, 20, 1), h(-9, 20, 1)), BL[2], m)
    b.fill(area(h(0, 6, 1), h(9, 6, 1), h(9, 20, 1), h(0, 20, 1)), BR[2], m)
    for p, q in (((-6, 0), (6, 11)), ((6, -1), (-6, 11)), ((0, 0), (0, 15)), ((-6, 0), (6, -1))):
        b.line([h(*p), h(*q)], DI[2], m)


def cord(b: Sage, x: float, y0: float, y1: float) -> None:
    m = b.strand([(x, y0), (x, y1)], [0.9, 0.9])
    b.sep(m, INK)
    b.fill(m, RED[2])


def chest(b: Sage, sway: float) -> None:
    """가슴과 어깨, 새끼줄과 매단 것들. sway는 매단 것이 흔들린 만큼"""
    b.form(area((4, 78, 1), (8, 62), (18, 54), (40, 50), (58, 46), (68, 52), (72, 62), (72, 78, 1)) & INNER, FUR, 14, 0.02, INK)
    rope(b, [(60, 50), (59, 56), (52, 60), (38, 63), (22, 62), (10, 54)], 3)
    cord(b, 9 + sway, 57, 60)
    kite(b, turn(4 + sway * 4, 0, 0, 9 + sway, 60))
    cord(b, 50 + sway, 62, 64)
    plaque(b, turn(-4 - sway * 4, 0, 0, 51 + sway, 64))
    cord(b, 62 + sway, 55, 59)
    shoe(b, turn(-6 - sway * 4, 0, 0, 62.4 + sway, 59.6))
    bell(b, 40 + sway, 66)


# ---------------------------------------------------------------- 머리
def ear(b: Sage, x: float, y: float, r: float) -> None:
    b.form(oval(x, y, r, r), [INK, NI[1], NI[2], NI[3]], r, 0.05, INK)
    b.form(oval(x - 0.6, y + 1.6, r * 0.62, r * 0.64), ROSE, r * 0.6, 0, soft=1)


def skull(b: Sage, h: At) -> None:
    ear(b, *h(11, 12), 7)
    ear(b, *h(45, 10.6), 8)
    # 볼의 긴 털. 산기슭처럼 층이 진다
    ruff = np.zeros((N, N), bool)
    for pts, w in (
        ([(44, 34), (57, 35), (63, 42)], 6.4), ([(6, 36), (1, 40), (-1, 46)], 4.4),
        ([(44, 42), (56, 46), (61, 55)], 6.4), ([(8, 43), (3, 49), (1, 55)], 4.4),
        ([(38, 48), (48, 55), (51, 63)], 6), ([(12, 48), (8, 55), (7, 60)], 4.4),
    ):
        ruff |= b.lock([h(*q) for q in pts], [w, w * 0.85, 0.5], FUR, FUR[0], 0.06)
    b.sep(ruff, INK)
    m = b.form(area(*(h(*q) for q in ((4.6, 38), (5.6, 26), (13, 16), (28, 11), (43, 14), (53, 24), (55, 37), (50, 48), (36, 54), (15, 52)))), FUR, 15, 0.1, INK)
    for pts, w in (
        ([(57, 27), (52, 28), (47, 27)], 1.9), ([(58, 37), (51, 37), (45, 40)], 2.2), ([(54, 47), (48, 46), (43, 47)], 1.6),
        ([(3, 36), (7, 36), (11, 38.6)], 1.7), ([(3, 27), (6, 27.6), (8.6, 27)], 1.3),
    ):
        b.stripe([h(*q) for q in pts], w, m)


def peaks(b: Sage, h: At) -> None:
    """이마의 산. 봉우리 셋이 이어진다"""
    z = np.zeros((N, N), bool)
    way = [(9.6, 23.6), (14.6, 17), (18.4, 22), (23.4, 14), (28.4, 22), (33.6, 16), (41, 23.6)]
    for p, q in zip(way, way[1:]):
        z |= b.strand([h(*p), h(*q)], [1.2, 1.2])
    z |= b.strand([h(23.4, 15), h(23.4, 17.4)], [1.6, 1.6]) | b.strand([h(23.2, 19), h(23, 22), h(22.6, 25)], [1.3, 1.1, 0.5])
    b.fill(z, MARK)


def beard(b: Sage, h: At, x: float, y: float, sway: float) -> None:
    """턱에서 늘어진 긴 수염. 머리가 기울어도 아래로 늘어진다"""
    x, y = h(x, y)
    m = b.form(area((x - 9, y - 4), (x - 10, y + 4), (x - 8, y + 12), (x - 4 + sway, y + 20), (x - 1 + sway * 2, y + 30, 1), (x + 4 + sway, y + 19), (x + 8.6, y + 11), (x + 10, y + 3), (x + 9, y - 4)), MUZZLE, 7, 0.12, INK)
    for u, ln in ((-6, 14), (-2.4, 24), (1.8, 24), (5.6, 14)):
        g = Bust()
        g.line([(x + u, y + 3), (x + u * 0.9 + sway * 0.4, y + 3 + ln * 0.5), (x + u * 0.4 + sway * 1.4, y + 3 + ln)], INK)
        b.step(g.on, MUZZLE, -1, m)


def muzzle(b: Sage, h: At, smile: bool) -> None:
    if smile:
        c = area(*(h(*q) for q in ((8, 45, 1), (15, 48), (21, 47), (28, 48.6), (39, 42, 1), (35.6, 52), (28, 57.4), (18.6, 57.4), (10.6, 52.6))))
        b.sep(c, INK)
        b.fill(c, RED[0])
        b.form(oval(*h(22, 56.4), 7.4, 3.6), ROSE, 3, 0.1, clip=c, soft=1)
        for x in (13.6, 31):
            b.fill(b.strand([h(x, 47), h(x, 50), h(x, 53.4)], [2, 1.6, 0.5]), WHITE, c)
    # 콧등에서 이마로 이어지는 밝은 줄기
    b.fill(b.strand([h(22, 25), h(21, 34)], [2.6, 4.4]), WHITE, b.on)
    b.form(oval(*h(13.6, 42.4), 8.8, 6), MUZZLE, 6, 0.14, INK)
    b.form(oval(*h(30, 42.6), 10.6, 6.4), MUZZLE, 6, 0.14, INK)
    b.fill(oval(*h(21, 40), 3.4, 3), IV[3])
    for x, y in ((8, 41.6), (11, 44), (8.4, 45), (31, 41.4), (35, 43.6), (31.6, 45)):
        b.px(IV[0], spot(h(x, y)))
    nose = b.form(area(h(14, 35), h(21, 33.4), h(28, 35), h(25.6, 39), h(21, 42), h(16.6, 39)), ROSE, 5, 0.2, INK, soft=1)
    for x in (17.6, 24.4):
        b.fill(oval(*h(x, 38.2), 1.4, 0.8), INK, nose)
    b.line([h(21, 42), h(21, 46)], INK)
    if not smile:
        b.line([h(*q) for q in ((7, 47), (13, 49), (21, 46.4), (29, 49.4), (38, 47))], INK)


def eyes(b: Sage, h: At, near: Sequence[str], far: Sequence[str], y: float) -> None:
    b.grid(*spot(h(29.6, y)), near, EYE)
    b.grid(*spot(h(4.6, y)), far, EYE)


def normal() -> Bust:
    b = Sage()
    h = turn(0, 0, 0, 5.4, -1, 0.94)
    bough(b)
    chest(b, 0)
    skull(b, h)
    beard(b, h, 21.6, 51, 0)
    muzzle(b, h, False)
    peaks(b, h)
    eyes(b, h, CALM, CALM_FAR, 26)
    # 신선처럼 뻗친 흰 눈썹
    for pts, w in (
        ([(28, 25.4), (37, 23.4), (48, 23), (58, 27.4)], [1.4, 2.3, 1.8, 0.5]), ([(47, 27), (53, 30), (57, 37)], [1.4, 1.3, 0.5]),
        ([(17, 25.4), (11, 23.6), (4, 24.4), (-2, 30)], [1.4, 2.1, 1.6, 0.5]),
    ):
        b.lock([h(*q) for q in pts], w, HAIR, ST[0], 0.15)
    # 길게 늘어진 콧수염
    for pts in (
        [(35, 44), (43, 49), (43, 59), (48, 68)], [(36, 41), (48, 41), (54, 51), (56, 60), (63, 65)],
        [(9, 44), (3, 50), (4, 60), (0, 69)], [(8, 41), (0, 43), (-3, 52), (-4, 61)],
    ):
        b.lock([h(*q) for q in pts], [1.7, 1.6, 1.3, 0.9, 0.5], HAIR, bias=0.15)
    return b


def warm() -> Bust:
    """눈을 가늘게 뜨고 웃는다. 눈썹이 올라가고 콧수염이 둥글게 풀린다"""
    b = Sage()
    h = turn(-4, 30, 40, 2.4, -0.4, 0.94)
    bough(b)
    chest(b, 1)
    skull(b, h)
    beard(b, h, 22, 57.4, 1.4)
    muzzle(b, h, True)
    peaks(b, h)
    eyes(b, h, SMILE, SMILE_FAR, 27)
    for x, y, rx in ((42, 37.4, 4), (7.4, 37.4, 2.6)):
        b.fill(oval(*h(x, y), rx, 1.7), ROSE[2])
    for pts, w in (
        ([(30, 25), (37, 21.6), (47, 21.4), (58, 28)], [1.3, 2.4, 2, 0.5]), ([(48, 25.4), (54, 31), (56, 38)], [1.4, 1.4, 0.5]),
        ([(16, 25), (11, 22), (4, 23), (-1, 31)], [1.3, 2.2, 1.7, 0.5]),
    ):
        b.lock([h(*q) for q in pts], w, HAIR, ST[0], 0.15)
    for pts in (
        [(36, 45), (43, 50), (46, 57), (51, 60), (55, 56)], [(37, 41), (47, 42), (56, 46), (63, 44), (64, 38)],
        [(9, 44), (3, 50), (-1, 57), (-5, 57)], [(8, 41), (0, 43), (-4, 47)],
    ):
        b.lock([h(*q) for q in pts], [1.7, 1.7, 1.5, 1.2, 0.6], HAIR, bias=0.15)
    return b


def main() -> None:
    put("sangun", [("normal", normal), ("warm", warm)], book="faces_tigeryard")


if __name__ == "__main__":
    main()
