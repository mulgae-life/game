"""파리지옥 마님의 대화창 얼굴.

실행: python3 tools/art/face_flytrap.py [--preview 폴더]
결과: public/assets/face_flytrap.png(72x72, normal·burp), sheets/faces_flowerbed.json
색과 장식은 몸 그림(den_flowerbed.py의 파리지옥 마님)을 따른다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np

from faces_boss import BR, FOX, HA, IV, LE, RED, ROSE, ST, TE, WA, WHITE, XX, YY, Bust, Mask, area, curve, grow, hues, oval, put
from pix import INK, PAL

Pt = tuple[float, float]
At = Callable[..., tuple[float, ...]]
HEAL, PUR, FIRE = PAL["heal"], PAL["purple"], PAL["fire"]
GLOW = PAL["glow"][0]

SHELL = [LE[0], HEAL[0], HEAL[1], HEAL[2], HEAL[3]]
FLUSH = [ROSE[0], ROSE[0], ROSE[1], ROSE[2], GLOW]  # 입술 가까이에서 달아오른 빛깔
LIP = RED[1:]
LASH = HEAL[1:]
VINE = HEAL
SILK = [BR[1], BR[2], BR[3], FIRE[4]]
SAP = [HEAL[1], HEAL[2], HEAL[3], WHITE]

LEG = {"K": INK, "w": WHITE, "v": IV[2], "Q": PUR[4], "P": PUR[3], "p": PUR[2], "y": FIRE[3], "o": FOX[2],"a": BR[1], "b": BR[2], "B": BR[3]}
# 무겁게 내리깐 눈. 눈꼬리의 속눈썹이 길다
NEAR = [
    "......pppppppp......",
    "...ppPPPPPPPPPpp....",
    "..pPPQQQQPPPPPPPpp..",
    ".pPPQQQPPPPPPPPPppp.",
    ".pPPPPPPPPPPPPpppppK",
    "KKKKKKKKKKKKKKKKKpKK",
    "KKKKKKKKKKKKKKKKKKK.",
    ".wKyyKKKowwwwwwwKK.K",
    ".wKyKKwKowwwwwwKKKK.",
    "..KyKKKKowwwwwvK....",
    "..wKoyyoKwwwvvK.KK..",
    "...KKKKKKKKKKK......",
]
FAR = [
    ".....ppppppp...",
    "...pPPPPPPPpp..",
    "..pPQQQPPPPPpp.",
    ".pPQQPPPPPPPpp.",
    "KpPPPPPPPPPppp.",
    "KKKKKKKKKKKKKKK",
    ".KKKKKKKKKKKKKK",
    "K.KKyyKKKowwwK.",
    ".KKKyKKwKowwwK.",
    "...KyKKKKowwK..",
    ".KK.KoyyoKvK...",
    ".....KKKKKK....",
]
# 향수병의 놋쇠 꼭지
NOZZLE = ["BBBBBbbbKKK", "bbKBBbbbbba", "...BBbbKKKK", "..BBbbaK...", "..KbbbaaK.."]


def turn(rot: float, piv: Pt, to: Pt, kx: float = 1) -> At:
    """머리에서 잰 자리를 rot도만큼 돌려 칸의 자리로 옮긴다. 셋째 값(모서리 표시)은 그대로 넘긴다"""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def at(x: float, y: float, *k: float) -> tuple[float, ...]:
        dx, dy = (x - piv[0]) * kx, y - piv[1]
        return (to[0] + c * dx - s * dy, to[1] + s * dx + c * dy, *k)

    return at


def polar(p: Pt, deg: float, r: float) -> Pt:
    return p[0] + math.cos(math.radians(deg)) * r, p[1] - math.sin(math.radians(deg)) * r


def thorns(b: Bust, line: Sequence[Pt], items: Sequence[tuple[float, float, float, float]]) -> None:
    """입술에 난 속눈썹 같은 가시. (입술 위의 자리 0~1, 각도, 길이, 휘는 각도)"""
    s = curve(line)
    for t, deg, ln, bend in items:
        p = tuple(s[int(t * (len(s) - 1))])
        q = polar(p, deg, ln * 0.55)
        b.form(b.strand([p, q, polar(q, deg + bend, ln * 0.5)], [1.5, 1.2, 0.4]), LASH, 2, 0.2, INK, soft=1)


def flush(b: Bust, m: Mask, line: Sequence[Pt], reach: float) -> None:
    """입술 가까이의 초록을 같은 밝기의 붉은빛으로 바꾼다. 끝은 꽃잎의 맥처럼 들쭉날쭉하다"""
    s = curve(line)
    d = np.hypot(XX[..., None] - s[:, 0], YY[..., None] - s[:, 1]).min(-1)
    hues(b, m & (d < reach + np.array([0, 0.9, 1.8, 0.9])[XX.astype(int) % 4]), SHELL, FLUSH)


def ribs(b: Bust, m: Mask, hub: Pt, feet: Sequence[Pt], far: float = 0.6) -> None:
    """조개껍데기처럼 부챗살로 난 골"""
    for f in feet:
        p, q = ((f[0] + (hub[0] - f[0]) * t, f[1] + (hub[1] - f[1]) * t) for t in (0.04, far))
        b.step(b.strand([p, q], [0.9, 0.62]) & m, SHELL, -1)


def blossom(b: Bust, x: float, y: float, r: float, ph: float) -> None:
    """파리지옥의 흰 꽃"""
    for i in range(5):
        px, py = polar((x, y), ph + 72 * i, r)
        b.form(oval(px, py, r * 0.74, r * 0.68, -ph - 72 * i), [ST[3], ST[4], WHITE], 3, 0.2, INK, soft=1)
    b.form(oval(x, y, r * 0.5, r * 0.5), BR[1:], 2, 0.2, soft=1)


def cap(b: Bust, at: At) -> None:
    """족두리와 옥 구슬. (0, 0)은 이마에 닿는 앞자락의 가운데"""
    m = area(at(-11, -1), at(-12.4, -8), at(-7, -13), at(0, -13.8), at(7, -13), at(12.4, -8), at(11, -1), at(0, 2.4))
    b.form(m, [HA[0], HA[0], HA[1], HA[2]], 6, 0.08, INK)
    for d, c in ((0, BR[2]), (1, BR[0])):
        b.line([at(-11.6, -2.6 + d), at(-6, -0.6 + d), at(0, d), at(6, -0.6 + d), at(11.6, -2.6 + d)], c, m)
    for x, y, c in ((-7.4, -6, RED), (0, -5.4, TE), (7.4, -6, RED)):
        px, py = (round(v) for v in at(x, y))
        g = oval(px, py, 2.3, 2.3)
        b.fill(oval(px, py, 3.2, 3.2) & m, BR[2])
        b.form(g, c[1:], 2.4, 0.16, clip=m, soft=1)
        b.px(WHITE if c is TE else FIRE[4], (px - 1, py - 1))
    b.form(b.strand([at(0, -13), at(0, -15)], [1.6, 1.2]), BR[1:], 2, 0.1, INK, soft=1)
    p = at(0, -15.4)
    b.form(oval(p[0], p[1], 2.9, 2.9), LIP, 3, 0.16, INK, soft=1)
    b.px(FIRE[4], (round(p[0]) - 1, round(p[1]) - 1))


def dress(b: Bust, dy: float = 0, folded: bool = False) -> None:
    """노랑 저고리와 흰 동정, 자주 고름. folded면 든 팔의 흰 소맷부리와 이어져 보이는 가까운 쪽 동정을 뺀다"""
    m = area((9, 76, 1), (12, 66 + dy), (22, 60 + dy), (38, 57 + dy), (54, 60 + dy), (64, 66 + dy), (68, 76, 1))
    b.form(m, SILK, 9, 0.02, INK)
    b.line([(56, 66 + dy), (54, 74)], SILK[0], m)
    b.line([(19, 67 + dy), (20, 74)], SILK[0], m)
    b.form(area((26, 56, 1), (48, 56, 1), (35, 71, 1), (31, 70, 1)) & m, VINE[:3], 9, -0.3, INK)
    for pts in ([(24, 57), (28, 64), (34, 72)], [(51, 56), (44, 64), (34, 72)])[: 1 if folded else 2]:
        b.form(b.strand(pts, [1.9, 1.9, 1.9]), IV[1:], 2, 0.12, INK, clip=grow(m), soft=1)
    for pts in ([(34, 68), (30, 72), (28, 78)], [(35, 68), (39, 72), (41, 78)]):
        b.form(b.strand(pts, [1.6, 2.6, 3]), PUR[1:4], 3, 0.1, INK, soft=1)
    b.form(oval(34, 67.6, 4, 2.9), PUR[1:4], 3, 0.1, INK, soft=1)


def pup(b: Bust, x: float, y: float, rot: float, gape: float) -> None:
    """마님을 따라 하는 새끼 입. rot은 입이 향하는 각도"""
    b.form(b.strand([(x - 3, 78), (x + 1, y + 9), (x, y)], [2, 1.9, 1.7]), HEAL[:3], 2, 0, INK, soft=1)
    for s in (1, -1):
        g = rot + s * gape
        for d in (4, 18):
            t = polar((x, y), g + s * d, 8)
            b.form(b.strand([t, polar(t, g - s * 24, 4.4)], [0.9, 0.4]), LASH[1:], 1, 0.1, INK, soft=1)
        m = area((x, y, 1), (*polar((x, y), g, 8.4), 1), polar((x, y), g + s * 26, 8.6), polar((x, y), g + s * 60, 6.6), polar((x, y), g + s * 100, 3))
        b.form(m, SHELL[1:], 4, 0.1, INK, soft=1)
        b.fill(b.strand([(x, y), polar((x, y), g, 7.6)], [0.8, 1]) & grow(m), RED[2])


def leaf(b: Bust, p: Pt, deg: float, ln: float, w: float, bend: float = 0) -> None:
    """손가락 노릇을 하는 잎 한 장"""
    q = polar(p, deg, ln * 0.5)
    t = polar(q, deg + bend, ln * 0.5)
    m = b.form(b.strand([p, polar(p, deg, ln * 0.3), polar(q, deg + bend, ln * 0.12), t], [w * 0.6, w * 0.96, w, 0.5]), VINE[:3], w, 0.16, INK, soft=1)
    b.line([p, q, polar(q, deg + bend, ln * 0.36)], VINE[3], m)


def flacon(b: Bust, x: float, y: float) -> None:
    """향수병과 그것을 쥔 먼 손. (x, y)는 병의 가운데"""
    b.form(oval(x + 9.6, y - 8, 4, 3.8), LIP, 4, 0.14, INK, soft=1)
    b.px(FIRE[4], (round(x + 8), round(y - 10)))
    m = b.form(oval(x, y, 7.4, 6.6), [TE[1], TE[2], TE[3], WA[4]], 6, 0.14, INK)
    b.fill(m & (YY > y - 0.6), ROSE[2])
    b.fill(m & (YY > y + 3.4), ROSE[1])
    b.fill(b.strand([(x - 4.4, y - 2), (x - 4.8, y + 2)], [0.9, 0.9]), WHITE, m)
    b.grid(round(x) - 6, round(y) - 11, NOZZLE, LEG)
    leaf(b, (x + 14, y + 7), 172, 13, 2.4, -6)
    leaf(b, (x + 13, y + 1.4), 178, 11, 2.2, -14)


def lower(b: Bust, at: At, line: Sequence[Pt], pts: Sequence[Pt]) -> Mask:
    """아래 입"""
    m = b.form(area(*(at(*p) for p in pts)), SHELL, 10, 0.15, INK)
    ribs(b, m, at(34, 78)[:2], [at(x, y)[:2] for x, y in ((14, 46), (26, 50), (40, 50), (53, 47))], 0.34)
    flush(b, m, [at(*p)[:2] for p in line], 5)
    return m


def crown(b: Bust, at: At, lip: Sequence[Pt], reach: float = 5) -> Mask:
    """위 입. 눈과 족두리가 얹히는 이마이기도 하다"""
    m = area(at(*lip[0], 1), at(3, 30), at(8, 20), at(18, 13.6), at(33, 11.4), at(49, 13), at(61, 20), at(67, 30), at(*lip[-1], 1), *(at(*p) for p in lip[-2:0:-1]))
    b.form(m, SHELL, 12, 0.2, INK)
    ribs(b, m, at(33, -14)[:2], [at(x, y)[:2] for x, y in ((29.4, 44), (60, 38))], 0.36)
    flush(b, m, [at(*p)[:2] for p in lip], reach)
    return m


def lips(b: Bust, at: At, line: Sequence[Pt]) -> None:
    b.form(b.strand([at(*q)[:2] for q in line], [1.4, 2.2, 2.6, 2.2, 1.4]), LIP, 3, 0.1, INK, soft=1)


def normal() -> Bust:
    b = Bust()
    at = turn(0, (35.5, 0), (35, 0), 0.9)
    pup(b, 63, 60, 100, 26)
    dress(b)
    up = [(5, 35), (15, 41), (32, 44), (51, 41.4), (66, 33)]
    low = [(7, 37), (15, 44.4), (32, 48.4), (51, 45), (63, 36.6)]
    lower(b, at, low, [(5, 35), (7, 46), (17, 55), (33, 59.4), (50, 56), (62, 46), (66, 33), (34, 42)])
    lips(b, at, low)
    crown(b, at, up)
    lips(b, at, up)
    u, w = ([at(*p)[:2] for p in q] for q in (up, low))
    thorns(b, w, [(0.01, 222, 9, 26), (0.99, 318, 9, -26)])
    thorns(b, u, [(0.18, 256, 8, 26), (0.34, 262, 8, 20), (0.5, 270, 8, 0), (0.66, 278, 8, -20), (0.82, 284, 8, -26), (0.01, 160, 8, -44), (0.99, 20, 8, 44)])
    b.grid(34, 21, NEAR, LEG)
    b.grid(9, 22, FAR, LEG)
    b.fill(oval(59, 33.4, 0.9, 0.9), INK)
    cap(b, turn(-2, (0, 0), (30, 19.4)))
    blossom(b, 60.4, 17.4, 3.3, 60)
    blossom(b, 53, 11, 4.6, 80)
    flacon(b, 9, 65)
    return b


def startled(b: Bust, x: float, y: float, rx: float, ry: float, look: float, side: int) -> None:
    """깜짝 놀라 동그래진 눈. side는 속눈썹이 뻗는 쪽"""
    b.form(oval(x + side * 0.6, y - 2, rx + 2, ry + 1.6) & (YY < y + 1), PUR[1:4], 5, 0.1, soft=1)
    for d in (8, 32, 56):
        g = d if side > 0 else 180 - d
        p = (x + math.cos(math.radians(g)) * rx, y - math.sin(math.radians(g)) * ry)
        b.line([p, polar(p, g, 4.4)], INK)
    m = b.form(oval(x, y, rx, ry), [IV[2], WHITE], 4, 0.4, INK, soft=1)
    # 콩알만 해진 눈동자
    ex, ey = round(x + look), round(y + 0.6)
    b.grid(ex - 2, ey - 2, [".KKK.", "KwKKK", "KKKKK", "KKKyK", ".KyK."], LEG)


def burp() -> Bust:
    b = Bust()
    at = turn(5, (35.5, 30), (37, 30), 0.88)
    dress(b, 1, True)
    up = [(5, 36), (15, 40), (32, 41), (51, 40), (66, 34)]
    low = [(5, 38), (12, 48.6), (32, 54), (51, 48), (65, 35)]
    lower(b, at, low, [(5, 35), (3, 46), (12, 58), (33, 63), (54, 58), (67, 47), (66, 33), (34, 38)])
    g = area(*(at(*p) for p in up), *(at(*p) for p in low[::-1]))
    b.fill(g, RED[0])
    x, y = at(28, 54)[:2]
    b.form(oval(x, y, 12, 6), ROSE, 5, 0.1, clip=g)
    lips(b, at, low)
    crown(b, at, up, 8)
    lips(b, at, up)
    u, w = ([at(*p)[:2] for p in q] for q in (up, low))
    thorns(b, w, [(0.99, 318, 8, -26)])
    thorns(b, u, [(0.12, 250, 8, 26), (0.27, 260, 8, 20), (0.66, 276, 7, -20), (0.83, 284, 8, -26),(0.01, 160, 7, -44), (0.99, 20, 7, 44)])
    startled(b, 45, 27, 7, 6.6, -3, 1)
    startled(b, 18.4, 27, 5, 6, -1.6, -1)
    cap(b, turn(-14, (0, 0), (33, 18)))
    blossom(b, 62, 18.4, 3.3, 60)
    blossom(b, 55, 11.4, 4.6, 80)
    # 입을 가린 가까운 손
    b.form(b.strand([(60, 86), (61.6, 74), (55, 63)], [8.4, 8.4, 8.4]), SILK, 7, 0.06, INK)
    for d, ln in ((186, 24), (108, 19), (134, 26), (161, 29)):
        leaf(b, (49.6, 57), d, ln, 4.4, 10)
    b.form(b.strand([(47.4, 63), (56.6, 54.6)], [2.3, 2.3]), IV[1:], 2, 0.12, INK, soft=1)
    # 새어 나온 트림
    for x, y, r in ((12, 53, 4.6), (4, 61, 3.4), (12.6, 64, 2.2)):
        b.form(oval(x, y, r, r), SAP, 4, 0.04, INK, soft=1)
        b.px(WHITE, (round(x - r * 0.4), round(y - r * 0.4)))
    return b


if __name__ == "__main__":
    put("flytrap", [("normal", normal), ("burp", burp)], book="faces_flowerbed")
