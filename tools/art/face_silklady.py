"""누에 부인의 대화창 얼굴.

실행: python3 tools/art/face_silklady.py [--preview 폴더]
결과: public/assets/face_silklady.png(72x72, normal·sad), sheets/faces_silkhouse.json(표정 순서)
색과 장식은 den_silkhouse.py의 몸 그림과 같다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np

from faces_boss import BR, DI, FF, IV, PA, RED, ROSE, ST, TE, WHITE, XX, YY, Bust, Mask, area, curve, oval, put, tufts
from pix import INK, PAL

Pt = tuple[float, float]
At = Callable[[float, float], Pt]
PU = PAL["purple"]
FUR = [IV[1], IV[2], IV[3], WHITE]
FLEECE = [ST[3], ST[4], WHITE]
JADE = [TE[1], TE[2], TE[3], FF[3]]
SCALE = [PA[1], PA[2], PA[3], IV[3]]
COMB = [PA[1], PA[2], PA[3]]
STEM = [DI[2], DI[3], DI[4]]
INNER = (XX > 0) & (XX < 71) & (YY > 0)  # 칸 가장자리에 외곽선이 설 자리를 남긴다


def turn(rot: float, to: Pt) -> At:
    """to를 원점으로 rot도 돌린 자리"""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return lambda x, y: (to[0] + c * x - s * y, to[1] + s * x + c * y)


# ---------------------------------------------------------------- 더듬이와 날개
def feather(b: Bust, pts: Sequence[Pt], w: float, gap: float = 3.8) -> None:
    """빗살 더듬이. 속을 채우면 양의 뿔로 보여 빗살을 하나씩 떼어 그린다"""
    s = curve(pts, n=24)
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(s, axis=0).T))])
    teeth = []
    for d in np.arange(5, run[-1] - 0.5, gap):
        i = min(int(np.searchsorted(run, d)), len(s) - 2)
        ux, uy = (s[i + 1] - s[i]) / (np.hypot(*(s[i + 1] - s[i])) or 1)
        teeth.append((s[i], ux, uy, w * math.sin(math.pi * (0.16 + 0.76 * d / run[-1])) ** 0.6))
    for v in (-1, 1):
        for q, ux, uy, k in teeth:
            mid = (q[0] + (ux * 0.25 - uy * v * 0.55) * k, q[1] + (uy * 0.25 + ux * v * 0.55) * k)
            tip = (q[0] + (ux * 0.75 - uy * v) * k, q[1] + (uy * 0.75 + ux * v) * k)
            b.form(b.strand([tuple(q), mid, tip], [1.2, 1.1, 0.7]) & INNER, COMB, 2, 0.12, DI[1], soft=1)
    b.form(b.strand(pts, [1.9, 1.7, 1.4, 1]) & INNER, STEM, 2, 0.1, DI[0], soft=1)


def wing(b: Bust, pts: Sequence[Sequence[float]], veins: Sequence[Sequence[Pt]]) -> None:
    """숄처럼 어깨에서 내려온 누에나방의 날개"""
    m = area(*pts) & INNER
    b.form(m, SCALE, 9, 0.04, INK)
    for q in veins:
        b.line(q, PA[0], m)


# ---------------------------------------------------------------- 옷
def collar(b: Bust, puffs: Sequence[tuple[float, float, float]]) -> None:
    """눈처럼 흰 털깃. 뒤에 놓일 뭉치부터 적는다"""
    for x, y, r in puffs:
        b.sep(oval(x, y, r, r) & INNER, INK)
    for x, y, r in puffs:
        m = oval(x, y, r, r) & INNER
        b.form(m, FLEECE, r * 0.9, 0.12, ST[3], soft=2)
        for dx, dy in ((-1.8, 2.4), (1.8, 3)):
            b.line([(x + dx, y + dy), (x + dx * 1.4, y + dy + 2)], ST[3], m)


def bloom(b: Bust, x: int, y: int) -> None:
    b.px(WHITE, (x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))
    b.px(BR[2], (x, y))


def fold(b: Bust, pts: Sequence[Pt], w: float, m: Mask) -> None:
    """비단의 주름. 골은 한 단계 어둡고 그 위 등성이는 한 단계 밝다"""
    b.step(b.strand([(x + 0.4, y - 1.8) for x, y in pts], [0.3, w * 0.8, 0.3]), JADE, 1, m)
    b.step(b.strand(pts, [0.5, w, 0.5]), JADE, -1, m)


def cuff(b: Bust, p: Pt, q: Pt, out: Pt, w: float = 2.7) -> None:
    """붉은 끝동과 흰 거들지. out은 소매 바깥으로 가는 쪽"""
    b.form(b.strand([p, q], [w, w]) & INNER, RED[:3], 3, 0.06, INK, soft=1)
    a, c = (p[0] + out[0], p[1] + out[1]), (q[0] + out[0], q[1] + out[1])
    b.form(b.strand([a, c], [w * 0.62, w * 0.62]) & INNER, FUR[1:], 2, 0.1, INK, soft=1)


def grip(b: Bust, x: float, y: float, s: int, r: float = 5.4) -> None:
    """감아쥔 흰 털 손. (x, y)는 손등, s는 손가락이 뻗는 쪽"""
    b.form(oval(x, y, r, r), FUR, 5, 0.16, INK, soft=1)
    for i, k in enumerate((1.6, 1.68, 1.5)):
        v = y + (i - 1) * r * 0.65
        b.form(b.strand([(x, v + 0.5), (x + s * r * 0.7, v - 0.5), (x + s * r * k, v + 0.3)], [r * 0.31, r * 0.35, r * 0.3]), FUR, 2.6, 0.16, INK, soft=1)


def thread(b: Bust, pts: Sequence[Pt]) -> None:
    """인연의 붉은 실"""
    m = b.strand(pts, [1, 1]) & INNER
    b.sep(m, INK)
    b.fill(m, RED[2])
    b.line(pts, RED[3], m)


# ---------------------------------------------------------------- 머리
def ribbon(b: Bust, to: Pt, rot: float) -> None:
    """붉은 실로 맨 머리 매듭"""
    at = turn(rot, to)
    for s in (-1, 1):
        loop = area(at(0, 0), at(s * 4, -3.6), at(s * 8.4, -4.4), at(s * 9, 0), at(s * 8, 4), at(s * 4, 2.8))
        b.form(loop, RED[1:], 4, 0.1, INK, soft=1)
        b.line([at(s * 3, 0), at(s * 6, 0.4)], RED[0], loop)
    b.form(oval(*at(0, 0), 2.8, 2.9), RED[1:], 3, 0.14, INK, soft=1)


def skull(b: Bust, at: At) -> Mask:
    """흰 털이 보송한 둥근 얼굴. 입은 없다"""
    tufts(b, [(*at(s * x, y), *(np.array(at(s * (x + dx), y + dy)) - at(s * x, y)), 4.4)
              for s in (-1, 1) for x, y, dx, dy in ((18, 2, 9, 4), (16, 8, 9, 6.6))], FUR, INK, 0.1)
    tufts(b, [(*at(-4, -13), -5, -8, 4), (*at(5, -13), 6, -7, 4), (*at(0, -13), -1, -10, 4.2)], FUR, INK, 0.1)
    m = area(at(0, -18.4), at(13, -16), at(21.6, -7), at(22, 4), at(15, 13.6), at(1, 17.2), at(-13, 14), at(-21.4, 5), at(-21.6, -6), at(-13, -15.6))
    b.form(m, FUR, 13, 0.27, INK)
    # 관자놀이의 솜털 결
    for x, y in ((12.6, -11), (15, -7.4), (11.4, -6.4)):
        b.line([at(x, y), at(x + 1, y + 2)], IV[2], m)
    return m


def blush(b: Bust, c: Pt, rx: float, ry: float, clip: Mask) -> None:
    b.fill(oval(*c, rx, ry), ROSE[2], clip)
    x, y = round(c[0]), round(c[1])
    for i in (-2, 1):
        b.line([(x + i + 1, y - 1), (x + i, y + 1)], ROSE[1], oval(*c, rx, ry) & clip)


def smiling_eye(b: Bust, c: Pt, r: float, s: int, clip: Mask) -> None:
    """활짝 웃어 감긴 눈. s는 속눈썹이 뻗는 쪽"""
    x, y = c
    b.fill(b.strand([(x + u * r, y + v * r) for u, v in ((-1, 0.5), (-0.62, -0.12), (0, -0.4), (0.62, -0.12), (1, 0.5))], [0.8, 1.25, 1.4, 1.25, 0.8]), INK, clip)
    for u, v, du, dv in ((1, 0.42, 2.8, -0.8), (0.76, 0, 2.6, -2)):
        b.line([(x + s * u * r, y + v * r), (x + s * (u * r + du), y + v * r + dv)], INK)


def downcast_eye(b: Bust, c: Pt, rx: float, ry: float, s: int, clip: Mask) -> None:
    """내리깐 눈. 눈꺼풀 밑으로 먹빛 눈동자가 반쯤 남는다"""
    x, y = c
    m = oval(x, y, rx, ry) & clip
    lid = y + 0.6 + s * (XX - x) * 0.2 + ((XX - x) / rx) ** 2 * -1.2
    b.fill(m, INK)
    b.fill(oval(x - 1, y + ry * 0.68, rx * 0.5, ry * 0.2), PU[1], m)
    b.fill(oval(x - 1, y + ry * 0.74, rx * 0.34, ry * 0.1), PU[2], m)
    gx, gy = round(x - rx * 0.44), round(y + ry * 0.28)
    b.px(WHITE, (gx, gy), (gx + 1, gy), (gx, gy + 1), (gx + 1, gy + 1))
    # 뒤쪽의 흰자. 시선이 왼쪽 아래로 가 보인다
    b.fill(m & ~oval(x - 1.8, y + 1, rx * 0.92, ry) & (XX > x), WHITE)
    top = m & (YY < lid)
    b.fill(top, IV[3])
    b.fill(top & ~oval(x - 0.6, y + 0.8, rx, ry), IV[1])
    b.fill(top & (YY > lid - 2), IV[2])
    b.fill(oval(x, y, rx + 0.9, ry + 0.9) & (YY >= lid) & (YY < lid + 1.9) & clip, INK)
    for u, dv in ((1, 2.6), (0.72, 3)):
        px, py = x + s * rx * u, y + s * (s * rx * u) * 0.2
        b.line([(px, py), (px + s * 2.6, py + dv)], INK)


def brow(b: Bust, p: Pt, q: Pt) -> None:
    """점눈썹"""
    b.form(b.strand([p, q], [1.7, 1.7]), DI[1:4], 2, 0.1, soft=1)


# ---------------------------------------------------------------- 표정
def normal() -> Bust:
    b = Bust()
    at = turn(-3, (36, 36.6))
    feather(b, [(28, 21), (22, 13), (13, 9.4), (2, 13)], 8)
    feather(b, [(43, 20), (49, 12), (58, 9), (69, 13)], 8)
    wing(b, [(52, 56, 1), (60, 47), (68, 50), (74, 62), (76, 78, 1), (52, 78, 1)], [[(56, 54), (64, 58), (70, 70)], [(60, 50), (68, 56), (74, 66)]])
    collar(b, [(12, 55, 6), (61, 51, 6), (17, 60, 6), (55, 56, 6)])
    face = skull(b, at)
    brow(b, at(-14, -9.6), at(-9, -10.2))
    brow(b, at(4, -10.2), at(9.4, -9.6))
    smiling_eye(b, at(-12.4, -1), 5.6, -1, face)
    smiling_eye(b, at(6.8, -1), 6.6, 1, face)
    blush(b, at(-17, 5.6), 3, 2, face)
    blush(b, at(14.6, 6), 4, 2.4, face)
    ribbon(b, at(-2, -17), -3)
    # 얼굴 앞으로 들어 올린 소매
    m = area((16, 47, 1), (26, 46.4), (38, 48), (50, 50), (60, 57), (66, 68), (68, 80, 1), (24, 80, 1)) & INNER
    b.form(m, JADE, 15, -0.05, INK)
    # 손목에서 부챗살로 퍼지는 주름. 나란히 그으면 수박으로 보인다
    for q, w in (([(21, 50), (40, 53), (56, 60)], 1.7), ([(22, 53), (40, 61), (55, 74)], 2), ([(23, 57), (33, 66), (38, 80)], 1.8)):
        fold(b, q, w, m)
    bloom(b, 47, 61)
    bloom(b, 32, 55)
    bloom(b, 41, 70)
    bloom(b, 59, 69)
    cuff(b, (17.4, 48), (23, 77), (-3.6, 0.7))
    thread(b, [(8, 54), (3, 60), (6, 67), (3, 78)])
    thread(b, [(11, 55), (13, 62), (9.6, 69), (13, 78)])
    # 끝동을 감아쥔 손
    grip(b, 10.4, 50, 1)
    return b


def sad() -> Bust:
    b = Bust()
    at = turn(-6, (35, 36))
    feather(b, [(27, 20), (17, 10), (8, 15), (5, 38)], 6.4)
    feather(b, [(43, 18), (54, 9), (64, 15), (66, 39)], 6.4)
    wing(b, [(52, 58, 1), (62, 52), (68, 58), (74, 78, 1), (52, 78, 1)], [[(60, 56), (66, 64), (69, 77)]])
    body = area((3, 78, 1), (5, 64), (13, 57), (48, 56), (60, 57), (67, 64), (69, 78, 1)) & INNER
    b.form(body, JADE, 9, 0.02, INK)
    for q in ([(17, 62), (12, 68), (11, 78)], [(55, 62), (60, 68), (61, 78)], [(26, 66), (24, 71), (24, 78)]):
        fold(b, q, 1.6, body)
    bloom(b, 7, 66)
    bloom(b, 64, 66)
    collar(b, [(12, 51, 6), (59.4, 49, 6), (18, 55.6, 6), (54, 54.4, 6), (26, 58, 6), (47, 58, 6), (36.5, 59.4, 6.4)])
    face = skull(b, at)
    brow(b, at(-14, -8), at(-9.4, -11))
    brow(b, at(4, -11), at(9.6, -8))
    downcast_eye(b, at(-12, 0.6), 5.6, 7.4, -1, face)
    downcast_eye(b, at(6.4, 0.6), 6.4, 7.8, 1, face)
    blush(b, at(-16.6, 10.4), 2.6, 1.6, face)
    blush(b, at(14, 9.4), 3.6, 2, face)
    ribbon(b, at(-2, -17), -6)
    # 제 실에 엉켜 털깃 위로 느슨하게 감겼다
    thread(b, [(8, 53), (16, 60), (26, 64), (36, 64.6), (47, 62.6), (57, 57), (63, 50)])
    thread(b, [(14, 78), (20, 71), (29, 67), (36, 65)])
    thread(b, [(36, 65), (45, 67), (52, 72), (54, 78)])
    for s in (-1, 1):
        # 고의 빈틈에 외곽선이 차면 눈알로 보여 어두운 붉은색으로 메운다
        pts = [(36, 65), (36 + s * 6, 60.4), (36 + s * 9.6, 61.4), (36 + s * 7, 66), (36, 65)]
        b.form(b.strand(pts, [1.1] * 5), RED[2:], 2, 0.1, INK, soft=1)
        b.fill(area(*pts) & ~b.strand(pts, [1.1] * 5), RED[1])
    b.form(oval(36, 65, 2.4, 2.3), RED[1:], 3, 0.14, INK, soft=1)
    return b


if __name__ == "__main__":
    put("silklady", [("normal", normal), ("sad", sad)], book="faces_silkhouse")
