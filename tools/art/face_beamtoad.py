"""대들보 두꺼비의 대화창 얼굴.

실행: python3 tools/art/face_beamtoad.py [--preview 폴더]
결과: public/assets/face_beamtoad.png(72x72, normal·relief), sheets/faces_oldhouse.json(표정 순서)
색과 장식은 den_oldhouse.py의 몸 그림과 같다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np

from faces_boss import BL, BR, DI, FI, FOX, IV, LA, LE, NI, PA, RED, RO, ROSE, ST, WHITE, XX, YY, Bust, Mask, area, curve, oval, put
from pix import INK

Pt = tuple[float, float]
At = Callable[..., tuple[float, ...]]
TOAD = [DI[1], DI[2], DI[3], DI[4], DI[5]]
TOAD_FAR = [DI[1], DI[2], DI[3], DI[4]]
PAUNCH = [PA[0], PA[1], PA[2], PA[3]]
WOOD = [RO[0], RO[1], RO[2], RO[3], RO[4]]
VEST = [NI[1], NI[2], NI[3], NI[4]]
MOSS = [LE[1], LE[2], LE[3], LE[4]]
WART = [FOX[0], FOX[1], FOX[2]]
GOO = [BR[1], BR[2], BR[3], FI[4]]
INNER = (XX > 0) & (XX < 71) & (YY > 0)  # 칸 가장자리에 외곽선이 설 자리를 남긴다


def turn(rot: float, to: Pt) -> At:
    """to를 원점으로 rot도 돌린 자리. 양수면 왼쪽이 들린다"""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return lambda x, y, *k: (to[0] + c * x - s * y, to[1] + s * x + c * y, *k)


def local(rot: float, to: Pt) -> tuple[np.ndarray, np.ndarray]:
    """turn의 반대. 화소마다 원점에서 잰 자리"""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return (XX - to[0]) * c + (YY - to[1]) * s, -(XX - to[0]) * s + (YY - to[1]) * c


def rule(b: Bust, p: Sequence[float], q: Sequence[float], c: str, clip: Mask | None = None) -> None:
    """곧은 선. 두 점만 주면 긴 선에 틈이 생겨 사이를 채운다"""
    b.line([(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t) for t in (0, 0.25, 0.5, 0.75, 1)], c, clip)


# ---------------------------------------------------------------- 대들보
def stub(b: Bust, at: At, x: float, r: float) -> None:
    """들보 위에 얹힌 부러진 서까래 토막"""
    b.form(b.strand([at(x + 6, -8), at(x, -7.6)], [r, r]) & INNER, WOOD, r, 0, INK, soft=1)
    cx, cy = at(x, -7.6)
    m = oval(cx, cy, r * 0.94, r) & INNER
    b.form(m, [RO[4], DI[4], DI[5]], r, 0.16, INK, soft=1)
    ring = np.hypot(XX - cx, YY - cy)
    b.fill(m & (abs(ring - r * 0.52) < 0.55), DI[3])


def timber(b: Bust, to: Pt, rot: float) -> None:
    """어깨에 진 대들보. 두 끝이 뜯겨 나갔고 띠쇠를 둘렀다. to는 가운데"""
    at = turn(rot, to)
    u, v = local(rot, to)
    for x, r in ((-22, 4.6), (-6, 4), (17, 4.8)):
        stub(b, at, x, r)
    pts = [(-31, -7), (31, -7), (29, -4.4), (34, -2.4), (30.6, 0), (33.6, 3), (30, 7), (-31, 7), (-29.6, 4), (-34, 1.6), (-30.6, -1.6), (-33.6, -4.4)]
    m = area(*(at(x, y, 1) for x, y in pts)) & INNER
    b.form(m, WOOD, 7, -0.02, INK)
    rule(b, at(-30, -6), at(30, -6), RO[5], m)
    rule(b, at(-29, -2.6), at(29, -2.6), WOOD[1], m)
    # 나뭇결. 길이를 달리해 어긋나게 놓는다
    for x, y, n in ((-24, 0, 13), (-6, 1, 17), (14, 0, 11), (-19, 3, 15), (2, 4, 12), (18, 3, 9)):
        rule(b, at(x, y), at(x + n, y), WOOD[0], m)
        rule(b, at(x + 1, y + 1), at(x + n * 0.6, y + 1), WOOD[3], m)
    for x in (-25, 25):
        band = m & (abs(u - x) < 2.6)
        b.sep(band, INK, m)
        b.fill(band, ST[1])
        b.fill(band & (u < x - 1.2), ST[3])
        b.fill(band & (v > 3), ST[0])
        for k in (-4, 3.4):
            px, py = (round(q) for q in at(x + 0.4, k))
            b.px(ST[4], (px, py))
    for x, r in ((-13.6, 2.8), (-9.6, 2.4), (5, 2.6), (9, 3.2), (13, 2.4)):
        b.form(oval(*at(x, -6.8), r, 2.2), MOSS, 2.4, 0.1, INK, soft=1)


# ---------------------------------------------------------------- 몸
def warts(b: Bust, m: Mask, spots: Sequence[tuple[float, float, float]]) -> None:
    """황토빛 혹"""
    for x, y, r in spots:
        w = oval(x, y, r, r * 0.92) & m
        b.fill(oval(x, y, r + 0.9, r * 0.92 + 0.9), LA[1], m)
        b.form(w, WART, r, 0.12, soft=1)
        b.px(FOX[3], (round(x - r * 0.4), round(y - r * 0.5)))


def fist(b: Bust, x: float, y: float, s: int) -> None:
    """들보를 앞에서 움켜쥔 주먹. s는 엄지가 있는 쪽"""
    b.form(oval(x, y + 2, 5.6, 4.6) & INNER, TOAD, 5, 0, INK, soft=1)
    for i in (0, 2, 1):
        k = x + (i - 1) * 3.7
        b.form(b.strand([(k, y + 1.6), (k, y - 3 + abs(i - 1) * 0.9)], [2, 2.3]) & INNER, TOAD[1:], 2.6, 0.08, INK, soft=1)
    b.form(b.strand([(x + s * 5.6, y + 4.6), (x + s * 0.6, y + 3.6)], [2, 2]) & INNER, TOAD[1:], 2.4, 0.08, INK, soft=1)


def arm(b: Bust, pts: Sequence[Pt], r: Sequence[float], spots: Sequence[tuple[float, float, float]]) -> None:
    m = b.strand(pts, r) & INNER
    # 얼굴과 붙어 한 덩이로 보이지 않게 한 단계 어둡게 칠한다
    b.form(m, TOAD_FAR, 5, 0.02, INK)
    warts(b, m, spots)


def torso(b: Bust, d: float) -> None:
    """크림빛 가슴과 낡은 집주인의 조끼"""
    b.form(area((3, 80, 1), (5, 62 + d), (14, 54 + d), (57, 54 + d), (67, 62 + d), (70, 80, 1)) & INNER, TOAD, 9, 0, INK)
    chest = area((17, 80, 1), (18, 54 + d), (52, 54 + d), (54, 80, 1))
    b.form(chest, [*PAUNCH, IV[3]], 13, 0, INK)
    for pts, edge in (
        ([(7, 80, 1), (7, 62 + d), (13, 55 + d), (24, 53 + d, 1), (23, 64 + d), (18, 80, 1)], [(24.6, 53 + d), (23.4, 64 + d), (18.4, 79)]),
        ([(46, 53 + d, 1), (57, 55 + d), (65, 62 + d), (66.4, 80, 1), (52, 80, 1), (47, 64 + d)], [(45.4, 53 + d), (46.6, 64 + d), (51.6, 79)]),
    ):
        m = area(*pts)
        b.form(m, VEST, 8, 0.04, INK)
        b.form(b.strand(edge, [1.2] * 3), [IV[2], IV[3], WHITE], 2, 0.1, INK, soft=1)
    b.line([(12, 60 + d), (11, 66 + d), (11, 79)], VEST[3])
    b.line([(13, 60 + d), (12, 66 + d), (12, 79)], VEST[1])


def button(b: Bust, x: float, y: float) -> None:
    b.form(oval(x, y, 2.4, 2.4), BR[1:], 2.4, 0.12, INK, soft=1)
    b.px(WHITE, (round(x) - 1, round(y) - 1))


def patch(b: Bust, x: int, y: int) -> None:
    """기운 자국"""
    b.grid(x, y, [
        ".KKKKKKKK.",
        "KRwRRRRwRK",
        "KwrrrrrrRK",
        "KrrrrrrrrK",
        "KrrrrrrrrK",
        "KrrrrrrrwK",
        "KRwrrrrwrK",
        ".KKKKKKKK.",
    ], {"K": INK, "R": RED[2], "r": RED[1], "w": IV[3]})


# ---------------------------------------------------------------- 얼굴
SKULL = ((-27, 2), (-23.6, -9), (-10, -13), (8, -13.6), (22, -10.4), (28, 0), (26, 10), (13, 16.4), (-8, 17.4), (-22, 12))


def bulge(b: Bust, x: float, y: float, rx: float, ry: float) -> None:
    """머리 위로 불거진 눈두덩"""
    b.form(oval(x, y, rx, ry), TOAD, 8, 0.08, INK)


def strain_eye(b: Bust, x: float, y: float, rx: float, ry: float, slope: float) -> None:
    """무거운 눈꺼풀 밑에서 버티는 눈. slope가 양수면 오른쪽이 처진다"""
    m = oval(x, y, rx, ry)
    b.sep(m, INK)
    b.fill(m, WHITE)
    b.fill(m & (XX > x + rx * 0.55), IV[2])
    r = ry * 0.66
    ix, iy = x - rx * 0.3, y + 1
    iris = oval(ix, iy, r, r) & m
    b.sep(iris, INK, m)
    b.form(iris, BR[1:], r, 0.16, soft=1)
    b.fill(oval(ix, iy + 0.2, r * 0.76, r * 0.42) & m, INK)
    b.px(WHITE, (round(ix - r * 0.5), round(iy - 0.6)), (round(ix - r * 0.5) + 1, round(iy - 0.6)))
    v = YY - (y - ry * 0.24) - (XX - x) * slope
    # 눈동자 앞쪽과 위쪽에 남은 조각은 점으로 흩어져 보여 메운다
    b.fill(m & ~iris & (XX < ix) & (v < ry), INK)
    b.fill(iris & (abs(XX - ix) < r * 0.76) & (YY < iy - 1.2), INK)
    b.fill(m & (v < 0), TOAD[2])
    b.fill(m & (v < -2.4), TOAD[3])
    b.fill(m & (v >= 0) & (v < 1.2), INK)
    # 눈 밑의 그늘
    b.line([(x - rx * 0.7, y + ry + 1), (x, y + ry + 2.2), (x + rx * 0.7, y + ry + 1)], TOAD[0])


def bliss_eye(b: Bust, at: At, x: float, y: float, r: float) -> None:
    """시원해서 감긴 눈"""
    q = [at(x + u * r, y + v * r) for u, v in ((-0.84, 0.36), (-0.5, -0.12), (0, -0.32), (0.5, -0.12), (0.84, 0.36))]
    b.fill(b.strand(q, [0.8, 1.1, 1.2, 1.1, 0.8]), INK)
    # 눈두덩의 주름과 웃어서 밀려 올라온 아래 눈꺼풀
    b.line([at(x + u * r, y + v * r) for u, v in ((-0.5, -0.66), (0, -0.82), (0.5, -0.66))], TOAD[1])
    b.line([at(x + u * r, y + v * r) for u, v in ((-0.5, 0.62), (0, 0.42), (0.5, 0.62))], TOAD[1])


def brow(b: Bust, pts: Sequence[Sequence[float]], r: Sequence[float]) -> None:
    b.form(b.strand(pts, r), IV, 3, 0.1, INK, soft=1)


def cheek(b: Bust, x: float, y: float, rx: float, ry: float) -> Mask:
    """머금어 부푼 볼"""
    m = oval(x, y, rx, ry)
    b.form(m, [DI[3], DI[4], DI[5], PA[3]], rx, 0, INK)
    b.form(oval(x - 0.6, y + 1.6, rx * 0.56, ry * 0.42), [ROSE[1], ROSE[2]], 3, 0.3, soft=1)
    return m


def drop(b: Bust, x: int, y: int) -> None:
    b.grid(x, y, ["..K..", ".KbK.", "KbBbK", "KwBbK", "KbbbK", ".KKK."], {"K": INK, "b": BL[3], "B": BL[4], "w": WHITE})


def normal() -> Bust:
    b = Bust()
    at = turn(0, (34.6, 41))
    timber(b, (36, 14.6), 0)
    arm(b, [(14, 60), (6.6, 54), (4.4, 42), (6.6, 25)], [6, 5.2, 3.8, 2.6], [(5, 52, 2)])
    arm(b, [(56, 60), (65, 54), (67, 42), (65, 25)], [6, 5.4, 4, 2.8], [(66, 52, 2.2), (66, 32, 1.5)])
    torso(b, 3)
    fist(b, 7.6, 18, 1)
    fist(b, 64, 18, -1)
    # 목살과 머리
    b.form(area((14, 50), (34, 48), (56, 50), (51, 58), (34, 62), (18, 58.6)), PAUNCH, 7, -0.1, INK)
    skull = area(*(at(*p) for p in SKULL))
    b.form(skull, TOAD, 13, 0.05, INK)
    lip = [(-28, 7), (-16, 7), (-11, 5), (-5.4, 8.4), (0, 5.6), (5.4, 8.6), (11, 6), (28, 6)]
    s = curve([at(*p) for p in lip])
    # 물결진 경계를 따라 명암을 넣으면 이빨로 보인다. 곧은 턱을 칠한 뒤 윗입술을 되돌린다
    upper = skull & (YY <= np.interp(XX, s[:, 0], s[:, 1]))
    keep = b.a.copy()
    b.form(skull & (YY > 43), PAUNCH, 8, 0.05)
    b.a[upper] = keep[upper]
    b.fill(b.strand([at(*p) for p in lip], [0.95] * len(lip)), INK, skull)
    b.fill(oval(*at(-9, -2.4), 1.5, 1), TOAD[0])
    b.fill(oval(*at(-1.4, -2.4), 1.5, 1), TOAD[0])
    cheek(b, 14, 46.4, 7.2, 6.8)
    cheek(b, 54, 46.6, 9.4, 8.4)
    bulge(b, 19.4, 27.4, 9.2, 8.8)
    bulge(b, 46, 27, 11, 10.2)
    warts(b, skull, [(32.6, 31.6, 2.6), (35.6, 35.4, 1.9), (57.4, 37.4, 2.4), (11.4, 38.4, 1.8)])
    strain_eye(b, 18.4, 28.2, 7, 6.4, 0.3)
    strain_eye(b, 45, 28, 8.8, 7.6, -0.3)
    brow(b, [(11.4, 17.4), (18, 16.4), (25.6, 22)], [1.4, 2.8, 2])
    brow(b, [(38, 22), (46, 15), (55, 17)], [2, 3.2, 1.3])
    button(b, 17, 67)
    patch(b, 52, 63)
    drop(b, 57, 25)
    return b


def palm(b: Bust, x: float, y: float) -> None:
    """가슴을 쓸어내리는 손. 끝이 뭉툭한 네 손가락"""
    for dx, dy in ((11.4, 5), (4, -8), (14.4, 0.6), (11.4, -4.6)):
        b.form(b.strand([(x, y), (x + dx * 0.6, y + dy * 0.6), (x + dx, y + dy)], [2.4, 1.7, 2.6]), TOAD[1:], 2.6, 0.08, INK, soft=1)
    b.form(oval(x, y, 5.6, 5.2), TOAD[1:], 6, 0.02)


def puff(b: Bust, spots: Sequence[tuple[float, float, float]]) -> None:
    """후련하게 내뱉은 숨"""
    for x, y, r in spots:
        b.form(oval(x, y, r, r * 0.84), IV[1:], r, 0.06, INK, soft=1)


def relief() -> Bust:
    b = Bust()
    at = turn(9, (35, 42))
    timber(b, (36, 14.6), 5)
    arm(b, [(56, 62), (65, 56), (67, 44), (65, 28)], [6, 5.4, 4, 2.8], [(66, 54, 2.2), (67, 34, 1.6)])
    torso(b, 5)
    fist(b, 64, 21, -1)
    # 떡 벌어진 아래턱과 입안
    jaw = area(*(at(*p) for p in ((-26, 3), (0, 0), (26, 3), (23, 13), (11, 20.4), (-10, 21), (-22, 14))))
    b.form(jaw, PAUNCH, 7, 0, INK)
    maw = area(*(at(*p) for p in ((-24, 3, 1), (0, 0), (23, 3, 1), (18.6, 11), (8, 16.6), (-9, 17), (-19, 11.4))))
    b.sep(maw, INK)
    b.fill(maw, RED[0])
    b.fill(maw & (local(9, (35, 42))[1] < 8), LA[0])
    b.form(oval(*at(-4, 15), 11, 5.6, 9), ROSE, 5, 0.1, RED[0], clip=maw, soft=1)
    rule(b, at(-6, 12), at(-5, 17), ROSE[0], maw)
    skull = area(*(at(*p) for p in ((-27, 1), (-23.6, -9), (-10, -13), (8, -13.6), (22, -10.4), (28, -1), (26.4, 5, 1), (12, 4.4), (-4, 5), (-18, 4.6), (-26, 5.4, 1))))
    b.form(skull, TOAD, 12, 0.05, INK)
    b.fill(oval(*at(-9, -2.4), 1.5, 1), TOAD[0])
    b.fill(oval(*at(-1.4, -2.4), 1.5, 1), TOAD[0])
    b.form(oval(*at(-21, 0), 4, 2.6), [ROSE[1], ROSE[2]], 3, 0.3, clip=skull, soft=1)
    b.form(oval(*at(20, 0.6), 5, 2.8), [ROSE[1], ROSE[2]], 3, 0.3, clip=skull, soft=1)
    bulge(b, *at(-14.6, -14), 9.2, 8.8)
    bulge(b, *at(11.6, -14), 11, 10.2)
    bliss_eye(b, at, -15.4, -13.4, 7)
    bliss_eye(b, at, 10.6, -13.2, 8.6)
    warts(b, skull, [(*at(-1.6, -9), 2.6), (*at(1.6, -5.4), 1.9), (*at(24, -4), 2.4), (*at(-24, -4), 1.8)])
    brow(b, [at(-24, -21.4), at(-17, -25), at(-8.6, -22.4)], [1.4, 2.8, 1.8])
    brow(b, [at(4, -23.6), at(12, -26.6), at(22.4, -21)], [1.8, 3.2, 1.3])
    # 입가에 남은 누런 물
    goo = oval(*at(12.6, 13), 6.6, 3.4, -24) & maw
    goo |= b.strand([at(12.6, 14), at(13, 17.6), (45, 62), (45, 66)], [2.4, 2, 1.5, 2.5])
    b.form(goo, GOO, 3.4, 0.08, INK, soft=1)
    b.px(WHITE, (44, 65))
    arm(b, [(1, 75), (8, 71), (17, 68)], [6, 5.4, 4.6], [])
    palm(b, 16, 67)
    patch(b, 54, 65)
    puff(b, [(5.4, 46, 4), (5, 37, 2.8), (8, 30.6, 1.8)])
    return b


if __name__ == "__main__":
    put("beamtoad", [("normal", normal), ("relief", relief)], book="faces_oldhouse")
