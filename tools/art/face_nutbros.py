"""알밤 삼 형제의 대화창 얼굴.

실행: python3 tools/art/face_nutbros.py [--preview 폴더]
결과: public/assets/face_nutbros.png(72x72, normal·cry), sheets/faces_chestnut.json
색과 장식은 몸 그림(den_chestnut.py의 알밤 삼 형제)을 따른다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence

from faces_boss import BL, BR, DI, FOX, HA, IV, LA, PA, RED, ROSE, TE, WHITE, XX, YY, Bust, Mask, area, grow, hues, oval, put
from pix import INK, PAL

Pt = tuple[float, float]
At = Callable[..., tuple[float, ...]]
GLOW = PAL["glow"][0]
NUT = LA
PALE = [*PA, GLOW]  # 알밤의 밑동. NUT와 단계가 하나씩 맞는다
FUZZ = [PA[1], PA[2], PA[3], IV[3]]
HUB = (36.0, 37.0)  # 밤송이의 가운데

LEG = {"K": INK, "w": WHITE, "v": IV[2], "L": NUT[3], "o": NUT[4], "l": NUT[2], "b": BL[4], "B": BL[3], "i": IV[3]}
# 첫째: 반쯤 내리깐 눈
CALM = [
    "...KKKKKK...",
    ".KKooLLLLKK.",
    "KLoLLLLLLllK",
    "KKKKKKKKKKKK",
    "KwwKKKKwwwwK",
    "KwKwwKKKwwwK",
    ".KKwKKKKwwK.",
    "..KKKKKwvK..",
    "...KKKKKK...",
]
CALM_FAR = [
    "..KKKKKK..",
    ".KooLLLLK.",
    "KLoLLLLllK",
    "KKKKKKKKKK",
    "KwKKKKwwwK",
    "KKwwKKKwwK",
    ".KwKKKKwK.",
    "..KKKKKK..",
]
# 둘째와 막내: 동그랗게 뜬 눈
WIDE = [
    "...KKKKK...",
    ".KKwwwwwKK.",
    ".KwwwwwwwK.",
    "KwwKKKwwwwK",
    "KwKwwKKwwwK",
    "KwKwKKKwwwK",
    "KwKKKKKwwwK",
    "KwKKKKKwwvK",
    ".KwKKKwwvK.",
    ".KKwwwvvKK.",
    "...KKKKK...",
]
WIDE_FAR = [
    "..KKKKK..",
    ".KwwwwwK.",
    "KwwwwwwwK",
    "KwKKKwwwK",
    "KKwwKKwwK",
    "KKwKKKwwK",
    "KKKKKKwwK",
    "KwKKKwwvK",
    ".KwwwvvK.",
    "..KKKKK..",
]
# 둘째: 질끈 감은 눈
TIGHT = [
    "KK......",
    "KKKK....",
    "..KKKK..",
    "....KKKK",
    "....KKKK",
    "..KKKK..",
    "KKKK....",
    "KK......",
]
DROP = ["...K...", "..KbK..", "..KbK..", ".KwbbK.", "KwwbbBK", "KwbbbBK", ".KbBBK.", "..KKK.."]
# 첫째: 눈물이 그렁그렁한 눈
WELL = [
    "...KKKKKKK...",
    ".KKwwwwwwwKK.",
    "KwwKKKKKwwwwK",
    "KwKKKKKKKwwwK",
    "KwKwwwKKKKwwK",
    "KKKwwwKKKKwwK",
    "KKKwwKKKKKwwK",
    "KKKKKKKwKKwwK",
    "KwKKKKKKKwwwK",
    "KBbbKKKbbbbwK",
    ".KBbbbbbwbbK.",
    ".KKBbbbbbBKK.",
    "...KKKKKKK...",
]
WELL_FAR = [
    "..KKKKKK..",
    ".KwwwwwwK.",
    "KwKKKKKwwK",
    "KKKKKKKKwK",
    "KKwwwKKKwK",
    "KKwwwKKKwK",
    "KKwwKKwKwK",
    "KKKKKKKKwK",
    "KbKKKKKbwK",
    "KBbbKbbbbK",
    ".KBbbbwbK.",
    "..KKKKKK..",
]


def turn(rot: float, piv: Pt) -> At:
    """piv를 축으로 rot도만큼 돌린다. 셋째 값(모서리 표시)은 그대로 넘긴다"""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def at(x: float, y: float, *k: float) -> tuple[float, ...]:
        dx, dy = x - piv[0], y - piv[1]
        return (piv[0] + c * dx - s * dy, piv[1] + s * dx + c * dy, *k)

    return at


# ---------------------------------------------------------------- 밤송이
def thorn(b: Bust, p: Pt, deg: float, ln: float, w: float, lum: float) -> None:
    """가시 하나. 빛을 받는 옆면이 한 단계 밝다"""
    u, v = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    k = min(2, max(0, int((lum + 0.75) * 1.9)))
    tip = (p[0] + u * ln, p[1] + v * ln)
    q, r = (p[0] - v * w, p[1] + u * w), (p[0] + v * w, p[1] - u * w)
    if (r[0] - q[0]) * 0.52 + (r[1] - q[1]) * 0.7 < 0:
        q, r = r, q
    m = area((*q, 1), (*tip, 1), (*r, 1))
    b.sep(m, DI[0])
    b.fill(m, BR[k])
    b.fill(area((*q, 1), (*tip, 1), (*p, 1)), BR[k + 1], m)


def husk(b: Bust, droop: float) -> None:
    """뒤에 두른 밤송이. droop만큼 가시가 아래로 처진다"""
    b.fill(oval(*HUB, 28, 28), DI[1])
    for ring, r, ln, n in ((0, 26, 8.6, 30), (1, 24, 6.4, 30)):
        for i in range(n):
            t = 360 * (i + 0.5 * ring) / n + 90
            u, v = math.cos(math.radians(t)), math.sin(math.radians(t))
            if v > 0.8:
                continue
            thorn(b, (HUB[0] + u * r, HUB[1] + v * r), t + droop * u, ln * (1 if i % 2 else 0.86), 2.7, -0.52 * u - 0.7 * v - 0.25 * ring)
    b.form(oval(*HUB, 24, 24), FUZZ, 6, 0.05, INK)
    b.fill(oval(HUB[0], HUB[1] + 1, 20.5, 21), LA[0])


def lip(b: Bust, y: float) -> None:
    """앞으로 넘어온 밤송이 가장자리"""
    m = area((4, y - 2, 1), (20, y), (38, y + 0.6), (56, y), (68, y - 2, 1), (68, 74, 1), (4, 74, 1))
    b.form(m, FUZZ, 4, 0.05, INK)
    b.fill(m & (YY > y + 2.4), DI[1])
    for i in range(11):
        x = 9 + i * 5.4
        thorn(b, (x, y + 3 - abs(x - 36) * 0.02), 90 - (x - 36) * 1.7, 6.4, 2.6, 0.3 - (x - 20) * 0.014)


# ---------------------------------------------------------------- 알밤
SHAPE = [(0.0, -1.0), (0.15, -0.945), (0.46, -0.85), (0.79, -0.69), (0.96, -0.46), (1.0, -0.24), (0.88, -0.07), (0.44, 0.0)]


def nut(b: Bust, at: At, x: float, y: float, w: float, h: float, chin: float | None = None) -> Mask:
    """알밤 하나. (x, y)는 밑동의 가운데, w는 반폭. chin부터 아래는 베이지색이다"""
    top = y - h
    for s in (-1, 1, 0):
        b.form(b.strand([at(x, top + 3), at(x + s * 2, top - 1.6), at(x + s * 4.2, top - (4 if s else 5))], [1.2, 0.8, 0.5]), PALE[1:4], 2, 0.1, INK, soft=1)
    pts = [(x + u * w, y + v * h) for u, v in SHAPE] + [(x - u * w, y + v * h) for u, v in SHAPE[:0:-1]]
    m = area(*(at(*p) for p in pts))
    # 뒤에 선 형제에게 드리운 그늘
    b.step(area(*(at(px + 5, py + 2) for px, py in pts)), NUT, -1)
    b.form(m, NUT, w * 0.6, 0.02 if chin is None else 0.13, INK)
    # 꼭지에서 내려오는 결
    for u in (-0.55, 0.05, 0.6):
        b.line([at(x + u * 2.4, top + 3), at(x + u * w * 0.5, top + h * 0.11), at(x + u * w * 0.86, top + h * 0.2)], NUT[1], m)
    if chin is not None:
        low = area(at(x - w * 1.2, chin - 2, 1), at(x - w * 0.5, chin + 1), at(x, chin - 2), at(x + w * 0.5, chin + 1), at(x + w * 1.2, chin - 2, 1),
                   at(x + w * 1.2, y + 9, 1), at(x - w * 1.2, y + 9, 1)) & m
        hues(b, low, NUT, PALE)
        b.fill(grow(low) & m & ~low, NUT[1])
    return m


def gleam(b: Bust, m: Mask, pts: Sequence[Pt], r: float) -> None:
    """매끈한 껍질에 맺힌 빛"""
    b.fill(b.strand(pts, [0.5, r, 0.5]), FOX[3], m)
    b.fill(b.strand(pts[:2], [0.3, r * 0.6]), GLOW, m)


def tie(b: Bust, at: At, m: Mask, x: float, y: float, w: float, r: float, ramp: Sequence[str]) -> None:
    """머리에 두른 띠"""
    t = b.strand([at(x - w - 2, y - 2.4), at(x - w * 0.5, y), at(x, y + 0.8), at(x + w * 0.5, y), at(x + w + 2, y - 2.4)], [r] * 5)
    b.form(t, ramp, r + 0.6, 0.04, INK, clip=m, soft=1)


def stamp(b: Bust, c: Sequence[float], rows: Sequence[str], legend: dict[str, str] = LEG) -> None:
    """가운데를 맞춰 찍는다"""
    b.grid(round(c[0] - len(rows[0]) / 2), round(c[1] - len(rows) / 2), rows, legend)


def stroke(b: Bust, pts: Sequence[Sequence[float]], r: Sequence[float]) -> None:
    b.fill(b.strand(pts, r), INK)


def blush(b: Bust, c: Sequence[float], m: Mask) -> None:
    b.fill(oval(c[0], c[1], 2.6, 1.4), ROSE[1], m)


def limb(b: Bust, pts: Sequence[Pt], r: float = 3, hand: float = 3.8) -> None:
    b.form(b.strand(pts, [r] * len(pts)), NUT[1:], r, 0, INK, soft=1)
    b.form(oval(*pts[-1], hand, hand * 0.94), NUT[1:], hand, 0.1, INK, soft=1)


def stream(b: Bust, pts: Sequence[Sequence[float]], r: Sequence[float]) -> None:
    """줄줄 흐르는 눈물"""
    t = b.strand(pts, r)
    b.sep(t, BL[1])
    b.fill(t, BL[4])
    b.line([(p[0] - 1, p[1]) for p in pts], WHITE, t)
    b.line([(p[0] + 1.4, p[1]) for p in pts], BL[3], t)


# ---------------------------------------------------------------- 표정
def normal() -> Bust:
    b = Bust()
    husk(b, 0)
    # 첫째: 가장 크고 의젓하다
    at = turn(0, (38, 66))
    m = nut(b, at, 38, 76, 20.5, 69)
    gleam(b, m, [(27, 19), (29, 14), (33, 11)], 1.4)
    tie(b, at, m, 38, 18, 16, 2.4, HA)
    b.form(oval(34, 18.6, 2.6, 2.6), TE[1:], 3, 0.1, INK, soft=1)
    stamp(b, (31, 31), CALM_FAR)
    stamp(b, (46, 31), CALM)
    stroke(b, [(26, 25), (35, 25.6)], [1.2, 1.2])
    stroke(b, [(41, 25.6), (52, 24.8)], [1.2, 1.2])
    b.grid(35, 38, ["..KKKKK..", ".KKKKKKK.", "KK.....KK"], LEG)
    blush(b, (52, 38), m)
    # 막내: 콧물을 훌쩍인다
    at = turn(0, (57, 72))
    m = nut(b, at, 57.4, 73, 12.6, 44, 58)
    gleam(b, m, [(50, 41), (52, 37), (54.4, 34.4)], 1.1)
    wet = {**LEG, "v": BL[4]}
    stamp(b, (52, 48), WIDE_FAR, wet)
    stamp(b, (63, 48), WIDE_FAR, wet)
    stroke(b, [(48, 42), (53, 39.8)], [0.8, 0.8])
    stroke(b, [(61, 39.8), (66, 42)], [0.8, 0.8])
    blush(b, (67, 55), m)
    b.grid(53, 59, [".KK.KKK.", "K..K...K"], LEG)
    b.grid(56, 52, ["bB.", "bB.", "bbB", "wbB", ".B."], LEG)
    # 둘째: 붉은 머리띠를 맨 싸움꾼
    at = turn(0, (18, 72))
    m = nut(b, at, 18, 73, 16, 47, 60)
    gleam(b, m, [(9, 41), (11, 36), (14.6, 32)], 1.2)
    tie(b, at, m, 18, 38.6, 14, 1.9, RED)
    stamp(b, (11, 49), WIDE_FAR)
    stamp(b, (23, 49), WIDE)
    stroke(b, [(6, 43), (15, 45.4)], [1, 1.4])
    stroke(b, [(19, 45.4), (30, 42.4)], [1.4, 1])
    blush(b, (30, 57), m)
    g = area((8, 57, 1), (26, 57, 1), (24, 63.6, 1), (10, 63.6, 1))
    b.sep(g, INK)
    b.fill(g, WHITE)
    b.fill(g & ((XX % 4 == 1) | (YY == 60)), IV[1])
    # 첫째의 볼을 미는 둘째의 주먹
    limb(b, [(30, 66), (36, 58), (35, 49)], 2.8, 4)
    lip(b, 66)
    for x in (12, 44, 54, 65):
        limb(b, [(x, 66)], 2, 3.4)
    return b


def cry() -> Bust:
    b = Bust()
    husk(b, 34)
    # 첫째: 참다가 그렁그렁해졌다
    at = turn(3, (38, 66))
    m = nut(b, at, 37, 77, 20.5, 69)
    gleam(b, m, [at(26, 19), at(28, 14), at(32, 11)], 1.4)
    tie(b, at, m, 37, 17.6, 16, 2.2, HA)
    b.form(oval(*at(32, 18), 2.6, 2.6), TE[1:], 3, 0.1, INK, soft=1)
    stamp(b, (31, 32), WELL_FAR)
    stamp(b, (45, 32), WELL)
    stroke(b, [(27, 25.4), (30, 24), (33.4, 22)], [0.8, 1.2, 1.1])
    stroke(b, [(41, 22), (46, 24), (51, 25.6)], [1.1, 1.2, 0.9])
    stroke(b, [(33.4, 45), (35.4, 43.4), (37.6, 45), (39.8, 43.4), (42, 45)], [0.7] * 5)
    stamp(b, (39.4, 54), DROP)
    # 막내: 목 놓아 운다
    at = turn(-4, (58, 72))
    m = nut(b, at, 57.6, 74, 12.6, 41, 60)
    gleam(b, m, [at(50, 45), at(52, 41), at(54.4, 38)], 1.1)
    for x, s in ((52, -1), (63, 1)):
        stream(b, [at(x + s, 50), at(x + s * 3, 56), at(x + s * 3.6, 70)], [1.5, 1.7, 2])
        stroke(b, [at(x - 4, 51), at(x, 48.4), at(x + 4, 51)], [0.9, 1.2, 0.9])
        stroke(b, [at(x - 3 * s, 42.6), at(x + 3 * s, 45)], [0.9, 0.8])
    mouth = area(at(53, 57, 1), at(57.4, 55), at(62, 57, 1), at(62.6, 62), at(57.4, 66), at(52.4, 62))
    b.sep(mouth, INK)
    b.fill(mouth, RED[0])
    b.form(oval(*at(57, 63.4), 4, 3), [ROSE[1], ROSE[2]], 3, 0.1, clip=mouth)
    bubble = oval(56, 55, 2.6, 2.6)
    b.sep(bubble, INK)
    b.fill(bubble, BL[4])
    b.px(WHITE, (55, 54), (55, 53), (54, 54))
    b.px(BL[3], (57, 57), (58, 56))
    # 둘째: 이를 악물고 운다
    at = turn(4, (18, 72))
    m = nut(b, at, 17.6, 74, 15.8, 46, 62)
    gleam(b, m, [at(9, 42.6), at(11, 37.6), at(14.6, 33.6)], 1.2)
    tie(b, at, m, 17.6, 38.6, 14, 1.9, RED)
    for x, s in ((12, -1), (24, 1)):
        stream(b, [(x + s * 4, 54), (x + s * 5, 59), (x + s * 5.4, 70)], [1.3, 1.8, 2])
        stamp(b, (x, 50.6), TIGHT if s < 0 else [r[::-1] for r in TIGHT])
    g = area((11, 60, 1), (14, 58.4), (18, 60), (22, 58.4), (25, 60, 1), (24.4, 65, 1), (18, 63.6), (11.6, 65, 1))
    b.sep(g, INK)
    b.fill(g, WHITE)
    b.fill(g & (XX % 4 == 0), IV[1])
    lip(b, 67)
    for x in (7, 29, 39, 50, 66):
        limb(b, [(x, 67)], 2, 3.4)
    return b


if __name__ == "__main__":
    put("nutbros", [("normal", normal), ("cry", cry)], book="faces_chestnut")
