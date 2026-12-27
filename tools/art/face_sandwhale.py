"""모래 고래의 대화창 얼굴.

실행: python3 tools/art/face_sandwhale.py [--preview 폴더]
결과: public/assets/face_sandwhale.png(72x72, normal·sea), sheets/faces_dunes.json(표정 순서)
색과 장식은 den_dunes.py의 몸 그림과 같다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np

from faces_boss import BL, BR, DI, IV, N, NI, PA, RED, ROSE, SK, ST, TE, WHITE, XX, YY, Bust, Mask, area, oval, put
from pix import INK, PAL

Pt = Sequence[float]
HIDE = [NI[1], NI[2], NI[3], NI[4]]
BELLY = [IV[0], IV[1], IV[2], IV[3], WHITE]
TONGUE = [ROSE[0], ROSE[1], ROSE[2], SK[3]]
DUNE = [DI[3], PA[1], PA[2], PA[3], PAL["glow"][0]]
INNER = (XX > 0) & (XX < N - 1) & (YY > 0)  # 칸 가장자리에 외곽선이 설 자리를 남긴다


def crest(m: Mask) -> np.ndarray:
    """세로줄마다 맨 위 자리"""
    return np.where(m.any(0), m.argmax(0), N)


# ---------------------------------------------------------------- 등에 얹힌 것
def parasol(b: Bust, x: float, y: float, deg: float, ln: float, r: float) -> None:
    """잊힌 파라솔. (x, y)는 꽂힌 자리, deg는 오른쪽으로 기운 각도"""
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    at = lambda u, v: (x + ca * u - sa * v, y + sa * u + ca * v)  # noqa: E731
    pole = b.strand([at(0, 3), at(0, -ln / 2), at(0, -ln)], [1.5, 1.5, 1.5]) & INNER
    b.sep(pole, INK)
    b.fill(pole, IV[2])
    b.line([at(-0.8, 2), at(-0.8, -ln / 2), at(-0.8, -ln)], WHITE, pole)
    h = r * 0.7
    u, v = ca * (XX - x) + sa * (YY - y), -sa * (XX - x) + ca * (YY - y) + ln
    t = np.clip(v / h, 0, 1)
    wide = r * np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1)) + 0.01
    s = np.arcsin(np.clip(u / wide, -1, 1)) / math.pi * 6 + 3
    k = np.clip(np.floor(s), 0, 5).astype(int)
    m = (v >= 0) & (np.abs(u) <= wide) & (v <= h + 2 * np.sin(np.pi * np.clip(s - k, 0, 1))) & INNER
    b.sep(m, INK)
    lum = 0.92 - s / 6 * 0.95 - t * 0.3 + 0.35 * np.sin(np.pi * (s - k))
    for i in range(6):
        ramp = [IV[1], IV[3], WHITE] if i % 2 else [RED[1], RED[2], RED[3]]
        q = m & (k == i)
        for j, hit in enumerate((lum <= 0.1, (lum > 0.1) & (lum <= 0.62), lum > 0.62)):
            b.fill(q & hit, ramp[j])
    b.fill(m & ((s - k) * wide * 0.5 < 0.8) & (k > 0), RED[0])
    # 기운 헝겊 하나
    p = m & (np.abs(u + r * 0.32) < 2.6) & (np.abs(v - h * 0.6) < 2.4)
    b.sep(p, INK, m)
    b.fill(p, BR[3])
    b.fill(p & ((XX + YY) % 3 == 0), BR[2])
    b.form(oval(*at(0, -ln - 1), 2, 2) & INNER, BR[1:], 2, 0.2, INK, soft=1)


def flatball(b: Bust, x: float, y: float) -> None:
    """바람 빠진 물놀이 공. (x, y)는 바닥 가운데"""
    m = area((x - 7.6, y - 3), (x - 6.4, y - 7.6), (x - 2.8, y - 10), (x + 0.4, y - 7), (x + 4, y - 9), (x + 7, y - 6.4), (x + 7.6, y - 2), (x + 5, y + 1), (x - 5, y + 1)) & INNER
    b.sep(m, INK)
    px, py = x + 0.4, y - 5
    k = ((np.degrees(np.arctan2(YY - py, XX - px)) + 372) % 360 // 60).astype(int)
    for i, ramp in enumerate((BR[1:], IV[1:], BL[1:4], [IV[1], IV[3], WHITE], RED[1:], TE[1:])):
        q = m & (k == i)
        b.fill(q, ramp[1])
        b.fill(q & (YY < py - 1), ramp[2])
        b.fill(q & (YY > py + 3), ramp[0])
    b.line([(px, py - 2), (px, py + 1), (px - 2, py + 2)], INK, m)


def note(b: Bust, x: int, y: int) -> None:
    """바다를 그리기로 한 자리에 붙여 둔 쪽지. 글자 대신 물결줄이 있다"""
    b.grid(x, y, [
        "...vvvvv....",
        "KKKvvvvvKKK.",
        "KyyvvvvvyyK.",
        "KyyyyyyyyyK.",
        "KybbyybbyyK.",
        "KbyybbyybyK.",
        "KyyyyyyyyyK.",
        "KybbyybbyyK.",
        "KbyybbyyoK..",
        "KyyyyyyooK..",
        "KKKKKKKKK...",
    ], {"K": INK, "y": BR[3], "o": BR[2], "b": BL[2], "v": IV[3]})


def sandcap(b: Bust, m: Mask, x0: int, drips: Sequence[tuple[float, float, float]]) -> Mask:
    """등에 얹힌 모래. drips는 흘러내린 자락의 (x, 길이, 폭)"""
    c = crest(m)
    cap = np.zeros((N, N), bool)
    for x in range(x0, N - 1):
        e = min(1, (x - x0 + 1) / 7) ** 0.6
        t = 4.4 + 0.8 * math.sin(x * 0.7) + sum(ln * math.exp(-(((x - at) / w) ** 2)) for at, ln, w in drips)
        cap[max(1, round(c[x] - 2.4 * e)) : round(c[x] + t * e) + 1, x] = True
    b.form(cap & INNER, DUNE, 5, 0.1, INK, soft=2)
    return cap


def grains(b: Bust, m: Mask, spots: Sequence[tuple[int, int]]) -> None:
    """모래의 성긴 낱알. 둘씩 이어 찍어야 잡티로 보이지 않는다"""
    for x, y in spots:
        for i in (0, 1):
            if m[y, x + i]:
                b.px(DUNE[1], (x + i, y))


def heap(b: Bust, x: float, y: float) -> None:
    """꽂힌 자리에 쌓인 모래"""
    b.form(oval(x, y, 6, 2.6) & (YY < y + 1), DUNE[2:], 3, 0.1, soft=1)


# ---------------------------------------------------------------- 머리
def flecks(b: Bust, spots: Sequence[tuple[int, int, int]], clip: Mask) -> None:
    """살갗의 옅은 얼룩. 자리의 색에서 한 단계 밝힌다"""
    for x, y, w in spots:
        q = np.zeros((N, N), bool)
        q[y, x : x + w] = True
        b.step(q, HIDE, 1, clip)


def blowhole(b: Bust, x: float, y: float) -> None:
    for i in (4, -4):
        b.form(oval(x + i, y, 4.6, 3.2), HIDE, 3.4, 0.14, INK, soft=1)
    b.line([(x - 3, y - 1), (x, y), (x + 3, y - 1)], INK)


def brow(b: Bust, pts: Sequence[Pt], r: Sequence[float]) -> None:
    """모래가 쌓인 눈썹"""
    b.form(b.strand(pts, r), DUNE[1:], 3.4, 0.08, INK, soft=1)


def grooves(b: Bust, jaw: Mask, lines: Sequence[Sequence[Pt]]) -> None:
    for p in lines:
        b.line(p, IV[1], jaw)
        b.line([(x, y + 1) for x, y in p], WHITE, jaw & (XX < 22))


def flipper(b: Bust, pts: Sequence[Pt], r: Sequence[float], edge: Sequence[Pt]) -> None:
    """가슴지느러미. edge는 앞날을 따라 든 빛"""
    m = b.strand(pts, r) & INNER
    b.form(m, HIDE, 7, 0.1, INK)
    b.line(edge, ST[3], m)


# ---------------------------------------------------------------- 모래와 소리
def drift(b: Bust, top: Sequence[Pt], curl: Pt | None, ripples: Sequence[Sequence[Pt]]) -> None:
    """앞에 이는 모래 물결. 물마루는 바다처럼 왼쪽으로 말린다"""
    m = area(*((x, y) for x, y in top), (N + 4, N + 8, 1), (-4, N + 8, 1))
    if curl:
        x, y = curl
        m |= b.strand([(x + 15, y + 9), (x + 8, y + 1), (x, y - 4), (x - 5, y - 2), (x - 5, y + 2)], [5, 4.4, 3, 1.8, 0.8])
    m &= INNER
    b.form(m, DUNE, 7, 0.08, INK)
    for p in ripples:
        b.line(p, DUNE[0], m)


def puffs(b: Bust, items: Sequence[tuple[float, float, float]]) -> None:
    for x, y, r in items:
        b.form(oval(x, y, r, r * 0.92) & INNER, DUNE[1:], r, 0.06, INK, soft=1)


def arcs(b: Bust, x: float, y: float, rr: Sequence[float], wide: float) -> None:
    """왼쪽에서 다가오는 소리"""
    for r in rr:
        b.line([(x - r * math.cos(t), y + r * math.sin(t)) for t in np.radians(np.linspace(-wide, wide, 7))], WHITE)


def twinkle(b: Bust, x: int, y: int, r: int) -> None:
    for i in range(-r, r + 1):
        b.px(BR[3], (x + i, y), (x, y + i))
    b.px(WHITE, (x, y))


def normal() -> Bust:
    """지느러미를 귀 뒤에 대고 지그시 듣는다"""
    b = Bust()
    body = area((2, 62), (1.4, 51), (4, 41), (11, 32), (22, 26), (36, 23.4), (50, 24), (62, 28), (70, 37), (74, 52), (74, 84, 1), (2, 84, 1)) & INNER
    c = crest(body)
    parasol(b, 47, float(c[47]), 5, 20, 15.4)
    b.form(body, HIDE, 17, 0.03, INK)
    b.line([(8, 39), (12, 34.6), (17, 31.4)], ST[3], body)
    b.line([(20, 30), (23, 29)], ST[3], body)
    jaw = area((0, 50, 1), (8, 53.6), (16, 54), (24, 50.6, 1), (28, 58), (40, 65), (52, 70), (52, 80, 1), (0, 80, 1)) & body
    b.sep(jaw, INK)
    b.form(jaw, BELLY, 9, -0.04)
    grooves(b, jaw, [[(4, 57), (14, 59), (24, 57.6), (31, 61)], [(18, 63.4), (26, 62), (34, 66)]])
    b.fill(b.strand([(1, 49.6), (8, 53), (16, 53.6), (23.4, 49.6)], [0.9] * 4), INK, body)
    b.fill(b.strand([(21, 47.4), (24, 48.6), (25, 52)], [1, 1.1, 0.9]), INK)
    flecks(b, [(9, 45, 3), (16, 41, 2), (17, 48, 3), (11, 49, 2), (46, 61, 3), (38, 60, 2)], body & ~jaw)
    cap = sandcap(b, body, 40, [(45, 3.4, 2.4), (57, 5, 3), (69, 12, 3)])
    grains(b, cap, [(44, 25), (53, 27), (58, 31), (61, 29)])
    heap(b, 47, float(c[47]) - 1.4)
    flatball(b, 62, 29)
    blowhole(b, 20, 27)
    note(b, 60, 40)
    # 눈
    b.form(oval(38, 45, 10, 9), HIDE[1:], 8, 0.1, INK)
    b.grid(30, 38, [
        "....KKKKKKKKK....",
        "..KKSSSSSSSSSKK..",
        ".KSSSSSSSSSSSSSK.",
        ".KSSSSKKKKKSSSSK.",
        ".KKKKKKKKKKKKKKK.",
        "KKKwKwwKKKKwwwKKK",
        "..KwKwwKKKKwwwK..",
        "..KwKKKKKKKwwvK..",
        "...KwKKKKKwwvK...",
        "....KKKKKwvKK....",
        "......KKKKK......",
    ], {"K": INK, "w": WHITE, "v": IV[2], "S": ST[3]})
    b.fill(oval(39, 57.4, 4.6, 2), ROSE[1])
    brow(b, [(29, 35.4), (37, 32), (47, 35.4)], [1.8, 3, 1.6])
    # 지느러미가 드리운 그늘이 있어야 등에서 떨어져 보인다
    b.step(b.strand([(66, 80), (66, 64), (62, 54), (54, 46)], [10, 9, 7, 5]), HIDE, -1, body)
    flipper(b, [(58, 82), (60, 68), (58, 58), (52, 50)], [8, 7.6, 6.6, 4.6], [(53, 66), (52, 58), (49.6, 50.6), (51, 47.6)])
    drift(b, [(-4, 70), (8, 69), (20, 67), (32, 68), (46, 65.6), (58, 67.6), (76, 65)], (9, 64), [
        [(22, 69), (28, 70)], [(42, 69), (48, 68), (54, 70)], [(60, 70), (66, 69)],
    ])
    arcs(b, 17, 17, (6, 11), 40)
    return b


def sea() -> Bust:
    """파도 소리를 듣고 고개를 번쩍 들었다"""
    b = Bust()
    body = area((2, 35), (2, 27), (7, 21), (16, 17), (30, 17), (46, 21.6), (60, 26), (70, 37), (74, 52), (74, 84, 1), (24, 84, 1), (33, 50), (22, 44), (10, 38)) & INNER
    c = crest(body)
    parasol(b, 53, float(c[53]), 12, 17, 14.4)
    low = area((2, 58), (6, 55), (17, 58), (27, 57), (34, 50), (46, 60), (52, 84, 1), (20, 84, 1), (8, 69)) & INNER
    b.form(body, HIDE, 17, 0.03, INK)
    maw = area((3, 36, 1), (20, 42), (36, 48, 1), (32, 57), (18, 61), (3, 58, 1), (8, 48))
    b.sep(maw, INK)
    b.fill(maw, RED[0])
    b.form(area((9, 60), (11, 53.4), (19, 51.6), (28, 52), (33, 55), (28, 62), (14, 64)), TONGUE, 6, 0.1, INK, clip=maw)
    b.line([(14, 56), (21, 55), (28, 55.4)], ROSE[1], maw)
    b.form(low, BELLY, 10, 0, INK)
    grooves(b, low, [[(8, 61.4), (17, 63.4), (27, 62.4), (36, 57)], [(12, 66), (20, 67), (30, 66.6), (41, 61)]])
    # 윗턱의 수염발
    fringe = area((3, 35, 1), (11, 38.6), (22, 43), (34, 48, 1), (30, 51), (20, 48), (9, 43), (3, 39.6, 1))
    b.sep(fringe, INK)
    b.fill(fringe, IV[3])
    for x in range(5, 34, 3):
        b.line([(x, 30), (x, 40), (x, 52)], IV[1], fringe)
    b.fill(b.strand([(34, 46), (37.4, 47.6), (37, 51)], [1, 1, 0.9]), INK)
    b.line([(7, 27), (11, 23.4), (16, 21.4)], ST[3], body)
    flecks(b, [(9, 32, 3), (17, 29, 2), (22, 37, 3), (50, 56, 3), (54, 61, 2)], body)
    cap = sandcap(b, body, 47, [(63, 5, 3), (69, 13, 3)])
    grains(b, cap, [(57, 28), (62, 31)])
    heap(b, 53, float(c[53]) - 1.4)
    flatball(b, 64, 30)
    # 숨구멍에서 솟은 모래가 양옆으로 떨어진다
    jet = b.strand([(22, 16), (22, 9), (19, 4), (14, 4.4), (12, 9)], [1.6, 2.2, 2.4, 2, 1])
    jet |= b.strand([(22, 16), (22.6, 9), (26, 5), (31, 6.4), (32.6, 11)], [1.6, 2.2, 2.2, 1.8, 0.9])
    b.form(jet & INNER, DUNE[1:], 2.6, 0.08, INK, soft=1)
    puffs(b, [(12, 13.4, 1.2), (33.4, 15, 1.2)])
    blowhole(b, 22, 17)
    note(b, 59, 45)
    b.form(oval(44, 38, 10.6, 10.2), HIDE[1:], 8, 0.1, INK)
    eye = oval(43.4, 38, 8.6, 8.6)
    b.sep(eye, INK)
    b.fill(eye, WHITE)
    b.fill(eye & (np.hypot(XX - 42.6, YY - 37) > 8.8), IV[2])
    iris = oval(40.6, 38, 6.2, 7)
    glow = oval(40.6, 38, 5, 5.8) & eye
    b.fill(iris, INK, eye)
    # 눈동자에 비친 바다
    b.fill(glow & (YY > 39.5 + np.sin(XX * 1.5) * 0.7), BL[2])
    b.fill(glow & (YY > 41.4), BL[3])
    b.grid(36, 33, [".w.", "www", "www", ".w."], {"w": WHITE})
    b.px(WHITE, (43, 37), (44, 37), (43, 38), (44, 38))
    b.fill(oval(47, 51.4, 4.6, 2), ROSE[1])
    brow(b, [(35, 25.4), (43, 22), (52, 26.6)], [1.8, 3, 1.6])
    flipper(b, [(70, 84), (66, 69), (58, 62)], [7, 6, 3.6], [(63, 69), (57, 63), (57, 60)])
    drift(b, [(-4, 72), (10, 70), (22, 68), (34, 69.6), (46, 67), (58, 69), (76, 65)], None, [
        [(42, 70), (48, 70)], [(60, 70), (66, 69)],
    ])
    twinkle(b, 5, 12, 3)
    return b


if __name__ == "__main__":
    put("sandwhale", [("normal", normal), ("sea", sea)], book="faces_dunes")
