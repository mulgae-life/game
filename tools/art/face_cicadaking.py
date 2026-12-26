"""매미 명창의 대화창 얼굴.

실행: python3 tools/art/face_cicadaking.py [--preview 폴더]
결과: public/assets/face_cicadaking.png(72x72, normal·joy), sheets/faces_cicadavale.json(표정 순서)
색과 장식은 den_cicadavale.py의 몸 그림과 같다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np

from faces_boss import BL, BR, DI, FOX, HA, IV, LE, RED, ROSE, ST, TE, WA, WHITE, XX, YY, Bust, Mask, area, curve, grow, oval, put
from pix import INK, PAL

Pt = tuple[float, float]
At = Callable[..., tuple[float, ...]]
PU, HEAL = PAL["purple"], PAL["heal"]
HIDE = [WA[0], TE[0], WA[1], TE[1], TE[2]]
SNOUT = [LE[2], LE[3], LE[4], BR[3]]
EYEBALL = [RED[1], RED[2], RED[3], FOX[3]]
LID = [TE[1], TE[2], TE[3]]
SILK = [IV[1], IV[2], IV[3], WHITE]
SILK_FAR = [IV[0], IV[1], IV[2], IV[3]]
VEST = [BL[0], BL[1], BL[2], BL[3]]
HORSE = [HA[0], HA[0], HA[1], HA[2]]
PANE = [ST[3], ST[4], WHITE]
INNER = (XX > 0) & (XX < 71)  # 칸 가장자리에 외곽선이 설 자리를 남긴다


def turn(rot: float, to: Pt) -> At:
    """to를 원점으로 rot도 돌린 자리. 셋째 값(모서리 표시)은 그대로 넘긴다"""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return lambda x, y, *k: (to[0] + c * x - s * y, to[1] + s * x + c * y, *k)


def local(rot: float, to: Pt) -> tuple[np.ndarray, np.ndarray]:
    """turn의 반대. 화소마다 원점에서 잰 자리"""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return (XX - to[0]) * c + (YY - to[1]) * s, -(XX - to[0]) * s + (YY - to[1]) * c


def polar(p: Pt, deg: float, r: float) -> Pt:
    return p[0] + r * math.cos(math.radians(deg)), p[1] - r * math.sin(math.radians(deg))


def rule(b: Bust, p: Sequence[float], q: Sequence[float], c: str, clip: Mask | None = None) -> None:
    """곧은 선. 두 점만 주면 긴 선에 틈이 생겨 사이를 채운다"""
    b.line([(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t) for t in (0, 0.25, 0.5, 0.75, 1)], c, clip)


# ---------------------------------------------------------------- 옷과 날개
def wing(b: Bust, pts: Sequence[Sequence[float]], rib: Sequence[Pt], veins: Sequence[Sequence[Pt]]) -> None:
    """도포 자락처럼 늘어진 비치는 날개. rib은 앞깃의 굵은 맥"""
    m = area(*pts) & INNER
    b.form(m, PANE, 12, 0.02, INK)
    for q in veins:
        b.line(q, TE[1], m)
    b.form(b.strand(rib, [1.5, 1.4, 1]), [TE[0], TE[1], TE[2]], 2, 0.1, clip=m, soft=1)


def robe(b: Bust, dy: float = 0, lift: float = 0) -> None:
    """흰 도포의 두 어깨와 쪽빛 쾌자, 흰 동정. lift는 왼쪽 어깨를 으쓱한 높이"""
    far = area((5, 78, 1), (7, 67 + dy - lift), (14, 59 + dy - lift), (24, 57 + dy), (28, 78, 1))
    b.form(far & INNER, SILK, 9, 0.06, INK)
    near = area((44, 78, 1), (46, 58 + dy), (56, 57 + dy), (64, 63 + dy), (67, 78, 1))
    b.form(near & INNER, SILK, 9, 0.04, INK)
    b.line([(57, 63 + dy), (60, 68 + dy), (60.6, 76)], IV[1], near)
    b.line([(12, 65 + dy - lift), (11, 76)], IV[2], far)
    m = area((25, 78, 1), (24.6, 61 + dy), (27, 53 + dy), (46, 52 + dy), (52, 59 + dy), (54, 78, 1))
    b.form(m, VEST, 10, 0.04, INK)
    b.line([(49, 60 + dy), (50, 76)], VEST[0], m)
    shirt = area((27, 53 + dy, 1), (43, 52 + dy, 1), (34, 74 + dy, 1))
    b.form(shirt, SILK_FAR, 9, 0.12, INK)
    for q in ([(26.4, 57 + dy), (29.4, 63 + dy), (34.6, 74 + dy)], [(43.6, 56 + dy), (40, 63 + dy), (33.4, 74 + dy)]):
        b.form(b.strand(q, [2.2] * 3), SILK, 3, 0.04, INK, clip=m, soft=1)
    # 턱과 갓끈 사이의 좁은 틈에 동정과 쾌자 조각이 점으로 남지 않게 그늘진 깃으로 채운다
    neck = b.fill(oval(35.4, 56 + dy, 12.6, 6.4), IV[2])
    b.fill(neck & (XX > 40), IV[1])


def grip(b: Bust, x: float, y: float, s: int) -> None:
    """부챗살을 감아쥔 검푸른 손. (x, y)는 손등, s는 손가락이 뻗는 쪽"""
    b.form(oval(x, y + 2, 5, 6), HIDE[1:], 5, 0.12, INK, soft=1)
    for i, k in enumerate((8, 8.6, 8)):
        v = y - 2.6 + i * 4
        b.form(b.strand([(x, v), (x + s * k * 0.6, v - 0.6), (x + s * k, v)], [2, 2, 1.7]), HIDE[1:], 3, 0.16, INK, soft=1)


def folded_fan(b: Bust, p: Pt, deg: float, ln: float) -> None:
    """접은 합죽선. p는 손잡이 쪽 끝"""
    q, d = polar(p, deg, ln), polar((0, 0), deg - 90, 1)

    def side(c: Pt, k: float) -> tuple[float, float, int]:
        return c[0] + d[0] * k, c[1] + d[1] * k, 1

    m = area(side(p, -2.4), side(q, -4.6), side(q, 4.6), side(p, 2.4))
    b.sep(m, INK)
    b.fill(m, DI[4])
    v = (XX - p[0]) * d[0] + (YY - p[1]) * d[1]
    b.fill(m & (v < -2.6), DI[5])
    b.fill(m & (v > 2.8), DI[2])
    # 겉대 사이로 접힌 종이가 보인다
    paper = m & (np.hypot(XX - p[0], YY - p[1]) > ln * 0.3) & (v > -2.6) & (v < 2.8)
    b.fill(paper, IV[3])
    for k in (-1, 1.4):
        rule(b, side(p, k * 0.5), side(q, k), IV[1], paper)


def open_fan(b: Bust, p: Pt, deg: float, spread: float, r: float) -> None:
    """활짝 편 합죽선. p는 사북, deg는 부채 가운데가 향하는 쪽"""
    n = 13
    first = deg - spread / 2
    ts = [first + spread * i / (n - 1) for i in range(n)]
    inner = r * 0.42
    ribs = area((*p, 1), *((*polar(p, t, inner + 1), 1) for t in ts)) & INNER
    b.sep(ribs, INK)
    b.fill(ribs, DI[2])
    for t in ts[::2]:
        rule(b, p, polar(p, t, inner + 1), DI[5], ribs)
    m = area(*((*polar(p, t, r - (0 if i % 2 else 1.2)), 1) for i, t in enumerate(ts)), *((*polar(p, t, inner), 1) for t in reversed(ts))) & INNER
    b.sep(m, INK)
    ang = (np.degrees(np.arctan2(p[1] - YY, XX - p[0])) - first + 720) % 360
    fold = (ang / (spread / (n - 1))) % 2 < 1
    lit = ang / spread > 0.42
    b.fill(m, IV[2])
    b.fill(m & fold & ~lit, IV[3])
    b.fill(m & lit, IV[3])
    b.fill(m & fold & lit, WHITE)
    b.fill(b.strand([polar(p, t, r - 1.4) for t in ts], [1.1] * n), BL[2], m)

    def on(t: float, k: float) -> Pt:
        return polar(p, first + spread * t, r * k)

    b.line([on(0.2, 0.58), on(0.4, 0.72), on(0.6, 0.72), on(0.84, 0.58)], LE[2], m)
    for t, k, c in ((0.3, 0.68, BL), (0.56, 0.74, RED), (0.76, 0.64, BL)):
        x, y = (round(v) for v in on(t, k))
        b.grid(x - 2, y - 2, [".ccc.", "ccwcc", "cwywc", "ddwdd", ".ddd."], {"c": c[3], "d": c[2], "w": WHITE, "y": BR[2]})
    for t in (ts[0], ts[-1]):
        b.form(b.strand([p, polar(p, t, r)], [1.2, 1.7]) & INNER, [DI[3], DI[4], DI[5]], 2, 0.1, INK, soft=1)
    b.form(oval(*p, 2, 2), [BR[1], BR[3]], 2, 0.1, INK, soft=1)


# ---------------------------------------------------------------- 머리
def cord(b: Bust, pts: Sequence[Pt]) -> None:
    """호박과 산호 구슬을 꿴 갓끈"""
    s = curve(pts, n=40)
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(s, axis=0).T))])
    spots = [(round(np.interp(t, run, s[:, 0])), round(np.interp(t, run, s[:, 1]))) for t in np.arange(2, run[-1] - 2.4, 4.3)]
    b.fill(b.strand([(x + 0.5, y + 0.5) for x, y in pts], [2.9, 2.9]), INK)
    for i, (x, y) in enumerate(spots):
        c = (BR, RED)[i % 3 == 2]
        b.grid(x - 1, y - 1, [".aa.", "abaa", "aaad", ".dd."], {"a": c[2], "b": WHITE if i % 3 != 2 else FOX[3], "d": c[1]})


def tall_gat(b: Bust, to: Pt, rot: float) -> None:
    """넓은 갓. to는 양태 가운데"""
    at = turn(rot, to)
    u, v = local(rot, to)
    brim = ((u / 31.4) ** 2 + (v / 5.6) ** 2 <= 1) & INNER
    b.sep(brim, INK)
    b.fill(brim, HA[1])
    # 말총을 엮은 결
    b.line([at(23 * math.cos(t), 3.4 * math.sin(t) - 0.8) for t in np.linspace(-0.4, math.pi + 0.4, 14)], HA[0], brim)
    b.fill(brim & ((u / 31.4) ** 2 + ((v + 1.6) / 5.4) ** 2 > 1) & (v > 0), HA[0])
    b.line([at(-31, -0.4), at(-25, -3.4), at(-13, -5)], HA[3], brim)
    b.line([at(-13, -5), at(13, -5), at(25, -3.4), at(31, 0)], HA[2], brim)
    crown = area(at(-12.4, 0, 1), at(-10, -13, 1), at(0, -14.4), at(10, -13, 1), at(12.4, 0, 1), at(0, 2.6))
    b.form(crown, HORSE, 8, -0.02, INK)
    rule(b, at(-8, -11), at(-9.2, -5), HA[3], crown)
    rule(b, at(-7, -11), at(-8.2, -5), HA[3], crown)
    b.line([at(-9, -12.8), at(0, -14), at(9, -12.8)], HA[2], crown)
    b.form(b.strand([at(-13, -2.6), at(0, -0.6), at(13, -2.6)], [2.1] * 3), [PU[1], PU[2], PU[3]], 3, 0.06, clip=crown, soft=1)
    b.line([at(-13, -5), at(0, -3), at(13, -5)], INK, crown)
    # 정수리의 옥 장식
    b.form(oval(*at(0, -15.4), 3, 2.6), TE, 3, 0.14, INK, soft=1)
    x, y = (round(k) for k in at(-0.8, -16.2))
    b.px(HEAL[3], (x, y))


def ball(b: Bust, c: Pt, r: float) -> Mask:
    m = oval(*c, r, r)
    b.form(m, EYEBALL, r, 0.12, INK, soft=2)
    return m


def proud_eye(b: Bust, c: Pt, r: float, slope: float) -> None:
    """눈꺼풀을 내리깐 눈. 눈동자가 눈꺼풀 밑에 반쯤 걸린다"""
    cx, cy = round(c[0]), round(c[1])
    m = ball(b, (cx, cy), r)
    lid = cy - 0.5 + slope * (XX - cx)
    # 눈꺼풀이 드리운 그늘
    b.step(m & (YY >= lid) & (YY < lid + 3), EYEBALL, -1)
    pupil = oval(cx - r * 0.42, cy + 1.6, 2.9, 4) & m
    b.fill(pupil, INK)
    b.px(WHITE, (round(cx - r * 0.42) - 1, cy + 3), (round(cx - r * 0.42) - 1, cy + 2), (round(cx - r * 0.42), cy + 2))
    hood = oval(cx, cy - 0.3, r + 0.8, r + 0.6) & (YY < lid)
    b.sep(hood & ~m, INK)
    b.form(hood, LID, 7, 0.1, soft=2)
    b.fill(m & (YY >= lid) & (YY < lid + 1.4), INK)
    b.line([(cx - r * 0.62, cy - 3), (cx - 1, cy - 4.4), (cx + r * 0.62, cy - 3)], LID[0], hood)


def glad_eye(b: Bust, at: At, c: Pt, r: float) -> None:
    """활짝 웃어 감긴 눈"""
    m = oval(*at(*c), r, r)
    b.form(m, LID, r, 0.14, INK, soft=2)
    x, y = c
    b.fill(b.strand([at(x + u * r, y + v * r)[:2] for u, v in ((-0.68, 0.34), (-0.4, -0.1), (0, -0.28), (0.4, -0.1), (0.68, 0.34))], [0.8, 1.1, 1.2, 1.1, 0.8]), INK, m)
    b.line([at(x - r * 0.4, y + r * 0.6)[:2], at(x, y + r * 0.46)[:2], at(x + r * 0.4, y + r * 0.6)[:2]], LID[0], m)


def snout(b: Bust, at: At) -> None:
    """주름진 코"""
    n = area(*(at(x, y) for x, y in [(-11.4, -1), (-9.4, -9), (-4.4, -12), (0.8, -9), (3, -1), (1, 6), (-4.4, 9), (-9.6, 6)]))
    b.form(n, SNOUT, 7, -0.1, INK, soft=2)
    for k in (-7, -4, -1, 2, 5):
        b.line([at(-12, k - 1.2)[:2], at(-4.4, k + 1)[:2], at(4, k - 1.2)[:2]], LE[2], n)


def head(b: Bust, at: At, mood: str) -> None:
    joy = mood == "joy"
    jaw = 5 if joy else 0
    m = area(*(at(x, y) for x, y in [(-21, -4), (-15, -13), (0, -16), (16, -13), (22, -4), (19, 9), (12, 18 + jaw), (-3, 22 + jaw), (-15, 18 + jaw), (-20, 8)]))
    b.form(m, HIDE, 13, 0.08, INK)
    # 뺨의 풀빛 무늬
    for q in ([(13, 16), (17, 9), (16, 3)], [(-19, 6), (-17, 11), (-13.6, 16)]):
        s = b.strand([at(*p) for p in q], [0.8, 1.6, 0.9])
        b.form(s, [LE[2], LE[3], LE[4]], 2, 0.1, clip=m, soft=1)
    # 이마에서 코로 내려오는 골
    b.line([at(6, -10)[:2], at(8, -3)[:2], at(7, 4)[:2]], WA[0], m)
    if joy:
        o = area(*(at(*p) for p in [(-19.4, 7.4, 1), (-12, 12.4), (-3, 14.4), (8, 12.8), (18.4, 6.4, 1),(14, 15), (7, 21.6), (-3, 24), (-11, 21.6), (-16.6, 15)]))
        b.sep(o, INK)
        b.fill(o, RED[0])
        teeth = area(*(at(*p) for p in [(-19, 6, 1), (-3, 11, 1), (18, 5, 1), (14.4, 12.6), (6, 16), (-3, 17.4), (-10, 16), (-16, 12.4)]))
        b.fill(teeth, WHITE, o)
        b.fill(grow(teeth) & ~teeth & o, INK)
        for x in (-12, -7, -2, 3, 8):
            rule(b, at(x, 8), at(x, 19), IV[2], teeth & o)
        b.form(oval(*at(-2.6, 23), 7, 3.6), [ROSE[1], ROSE[2]], 3, 0.1, clip=o & ~grow(teeth), soft=1)
    else:
        chin = oval(*at(-3.4, 15.4), 10.6, 5.8)
        b.form(chin, SNOUT[:3], 6, 0.16, INK, soft=2)
        b.fill(b.strand([at(*p)[:2] for p in ((-10, 17.4), (-7, 15.6), (-3, 15), (1, 15.4), (4, 17.2))], [0.6, 0.8, 0.9, 0.8, 0.6]), INK)
        b.line([at(-5, 19)[:2], at(-1, 19)[:2]], LE[1], chin)


def beard(b: Bust, at: At, joy: bool) -> None:
    """흰 콧수염과 그 위의 코. 웃으면 수염 끝이 위로 솟는다"""
    ends = ((8, 6.8), (13, 4.8), (15.8, -0.4)) if joy else ((8, 8.6), (13, 13), (15.6, 19.4))
    for s in (-1, 1):
        w = 0.86 if s < 0 else 1
        b.form(b.strand([at(-4 + s, 7.4 if joy else 8.4),*(at(-4 + s * u * w, v) for u, v in ends)], [2, 2.5, 1.9, 0.6]), SILK, 3, 0.1, INK, soft=1)
    snout(b, at)


def note(b: Bust, x: int, y: int, c: str, two: bool = False) -> None:
    rows = ["..cccccc", "..cccccc", "..c....c", "..c....c", ".cc...cc", "ccc..ccc", "ccc..ccc"] if two else ["..cc.", "..ccc", "..c.c", "..c..", ".cc..", "ccc..", "ccc.."]
    b.grid(x, y, rows, {"c": c})


def normal() -> Bust:
    b = Bust()
    at = turn(5, (36, 35.4))
    wing(b, [(50, 60), (58, 48), (66, 50), (74, 59), (78, 78, 1), (54, 78, 1)], [(50, 59), (58, 49), (67, 51), (72, 58)],
         [[(52, 59), (62, 57), (72, 65)], [(62, 49), (62, 57)], [(60, 57), (64, 67), (72, 73)], [(67, 51), (67, 61), (64, 67)]])
    robe(b, 4)
    head(b, at, "normal")
    beard(b, at, False)
    cord(b, [at(-20, 6), at(-16, 21), at(-3, 29), at(12, 23), at(20, 5)])
    proud_eye(b, at(-19.4, -3)[:2], 8.6, 0.12)
    proud_eye(b, at(18.6, -4)[:2], 9.6, -0.06)
    tall_gat(b, at(0, -17.4)[:2], 7)
    folded_fan(b, (11, 76), 99, 31)
    b.form(b.strand([(17.6, 65), (17, 76)], [1.8, 2]), VEST[1:], 3, 0.06, INK, soft=1)
    grip(b, 13.6, 67, -1)
    return b


def joy() -> Bust:
    b = Bust()
    at = turn(-6, (33, 36.4))
    wing(b, [(50, 60), (56, 46), (64, 44), (72, 51), (78, 78, 1), (54, 78, 1)], [(50, 58), (57, 47), (65, 45), (72, 52)],
         [[(52, 58), (62, 54), (72, 60)], [(61, 45), (61, 55)]])
    robe(b, 4, 6)
    head(b, at, "joy")
    cord(b, [at(-20, 6), at(-16, 22), at(-3, 30), at(12, 24), at(20, 5)])
    glad_eye(b, at, (-19.4, -4), 8.6)
    glad_eye(b, at, (18.6, -5), 9.6)
    beard(b, at, True)
    tall_gat(b, at(1, -17.4)[:2], -9)
    open_fan(b, (60, 74), 98, 124, 23)
    grip(b, 64, 71, -1)
    note(b, 4, 3, BR[3], True)
    note(b, 60, 2, RED[3])
    return b


if __name__ == "__main__":
    put("cicadaking", [("normal", normal), ("joy", joy)], book="faces_cicadavale")
