"""꽃뿔 사슴의 대화창 얼굴.

실행: python3 tools/art/face_flowerstag.py [--preview 폴더]
결과: public/assets/face_flowerstag.png(72x72, normal·bare), sheets/faces_deerwood.json
색과 장식은 몸 그림(den_deerwood.py의 꽃뿔 사슴)을 따른다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np

from faces_boss import BL, BR, DI, FI, FOX, HA, IV, LA, LE, N, PA, RED, RO, ROSE, ST, TE, WHITE, XX, YY, Bust, Ramp, area, curve, grow, oval, put
from pix import INK

Pt = tuple[float, float]
FUR = [DI[0], DI[1], DI[2], DI[3], DI[4]]
FUR_FAR = [RO[0], DI[0], DI[1], DI[2]]
BARK = [DI[1], DI[2], DI[3], DI[4], DI[5]]
BARK_FAR = [DI[0], DI[1], DI[2], DI[3]]
MANE = [IV[0], IV[1], IV[2], IV[3], WHITE]
SNOW = [IV[1], IV[2], IV[3], WHITE]
LEAF = [LE[1], LE[2], LE[3], LE[4]]

# 뿔의 가지. 정수리에서 뒤로 갈수록 먼저 그린다. (점들, 굵기)
Bough = tuple[Sequence[Pt], Sequence[float]]
FAR: Sequence[Bough] = (
    ([(19, 14), (12, 16), (7, 13), (5, 8)], (2.2, 2, 1.6, 0.7)),
    ([(12, 15), (10, 9), (11, 4)], (1.7, 1.4, 0.6)),
    ([(19, 11), (24, 7), (25, 2)], (1.8, 1.4, 0.6)),
    ([(28, 26), (23, 18), (18, 11), (17, 2)], (3.8, 3.3, 2.5, 0.8)),
)
NEAR: Sequence[Bough] = (
    ([(48, 14), (55, 14), (61, 11), (66, 5)], (2.5, 2.2, 1.8, 0.7)),
    ([(56, 13), (57, 7), (60, 2)], (1.9, 1.5, 0.6)),
    ([(47, 10), (41, 7), (39, 2)], (2, 1.6, 0.6)),
    ([(43, 26), (46, 17), (49, 10), (49, 2)], (4.4, 3.8, 2.8, 0.8)),
)
# (x, y, 반지름, 종류, 돌린 각도). 뒤에서 앞으로
FLOWERS = (
    (25.4, 6.8, 4.8, "gold", 10), (41.4, 6.8, 5.2, "red", 30), (8.8, 8.4, 5.2, "red", 0), (57.6, 6.8, 5, "gold", 25), (64.6, 11.4, 5, "white", 0),
    (33.4, 7.6, 5, "white", 0), (17.2, 8, 5.4, "white", 20), (49.6, 7.8, 5.8, "white", 0),
    (6.2, 17.4, 4.6, "gold", 0), (29, 14, 4.8, "red", 40), (57.4, 16.4, 5.4, "red", 12), (15, 17, 5, "gold", 40), (39, 14.6, 4.6, "gold", 20),
)
SPRIGS = ((8, 13, 190), (12, 7, 220), (53, 7, 310), (62, 8, 305), (66, 16, 70), (9, 22, 110), (52, 19, 80), (37, 7, 270), (28, 7, 240))


def lock(b: Bust, pts: Sequence[Pt], r: Sequence[float], edge: str = INK, bias: float = 0.08, ramp: Ramp = SNOW) -> None:
    """흰 털 한 가닥. 가운데에 결을 한 줄 넣는다"""
    m = b.form(b.strand(pts, r), ramp, max(2, max(r)), bias, edge, soft=1)
    s = curve(pts)
    b.line([(x + 0.6, y + 0.4) for x, y in s[len(s) // 5: -len(s) // 4: 6]], IV[1], m)


def leaf(b: Bust, x: float, y: float, deg: float) -> None:
    """꽃 사이로 비어져 나온 잎"""
    c, s = 6.6 * math.cos(math.radians(deg)), 6.6 * math.sin(math.radians(deg))
    mid = (x + c * 0.5 - s * 0.12, y + s * 0.5 + c * 0.12)
    m = b.form(b.strand([(x, y), mid, (x + c, y + s)], [1.6, 2.6, 0.4]), LEAF, 3, 0.05, INK, soft=1)
    b.line([(x, y), mid, (x + c * 0.8, y + s * 0.8)], LEAF[0], m)


def flower(b: Bust, x: float, y: float, r: float, kind: str, rot: float) -> None:
    """활짝 핀 꽃 한 송이"""
    n = 5
    ramp, edge = {
        "red": ([RED[1], RED[2], RED[3]], RED[0]),
        "white": ([IV[2], IV[3], WHITE], IV[1]),
        "gold": ([BR[2], BR[3], BR[3]], BR[1]),
    }[kind]
    petals = []
    for i in range(n):
        d = math.radians(rot - 90 + i * 360 / n)
        c, s = math.cos(d), math.sin(d)
        if kind == "gold":  # 끝이 뾰족한 별꽃
            q = [(0.1, -0.34), (0.62, -0.36), (1.14, 0), (0.62, 0.36), (0.1, 0.34)]
            petals.append(area(*((x + (u * c - v * s) * r, y + (u * s + v * c) * r, *([1] if u > 1 else [])) for u, v in q)))
        else:
            petals.append(oval(x + c * r * 0.52, y + s * r * 0.52, r * 0.54, r * 0.52))
    whole = np.any(petals, axis=0)
    b.fill(grow(whole), INK)
    b.fill(whole, ramp[1])
    for m in petals:
        b.sep(m, edge, whole)
        b.form(m, ramp, r * 0.6, 0.08, soft=1)
    cx, cy = math.floor(x + 0.5), math.floor(y + 0.5)
    if kind == "white":
        for i in range(n):
            d = math.radians(rot - 90 + i * 360 / n)
            b.line([(x + math.cos(d) * 1.6, y + math.sin(d) * 1.6), (x + math.cos(d) * r * 0.6, y + math.sin(d) * r * 0.6)], ROSE[2], whole)
    core = {"red": (BR[3], BR[2], BR[1]), "white": (BR[3], BR[2], ROSE[1]), "gold": (FI[2], FI[2], FI[1])}[kind]
    b.grid(cx - 1, cy - 1, [".yy", "ywo", "oo."] if kind == "red" else [".y.", "ywo", ".o."], {"y": core[0], "w": WHITE if kind == "red" else core[0], "o": core[1]})
    b.px(core[2], (cx + 1, cy + 1))


def antlers(b: Bust, full: bool, dy: float) -> None:
    """나무처럼 자란 뿔. full이면 꽃이 만발하고 아니면 마른 잎 한 장만 남는다"""
    for boughs, ramp in ((FAR, BARK_FAR), (NEAR, BARK)):
        for pts, r in boughs:
            # 끝은 칸 위쪽에 두고 밑동만 머리를 따라 내린다
            q = [(x, y + dy * min(1, y / 20)) for x, y in pts]
            m = b.form(b.strand(q, r), ramp, max(r) * 1.1, 0.04, INK, soft=1)
            if max(r) > 3:
                s = curve(q)
                for off in (-1, 1.4):
                    b.line([(x + off, y) for x, y in s[4: len(s) * 3 // 5: 5]], ramp[0], m)
    if not full:
        q = [(6, 11.4), (4, 15), (4.4, 19), (8.4, 23)]
        m = b.form(b.strand(q, [1, 2.4, 2.6, 0.4]), FOX, 3, 0.05, INK, soft=1)
        b.line(q[:3], FOX[0], m)
        return
    for x, y, d in SPRIGS:
        leaf(b, x, y, d)
    for x, y, r, kind, rot in FLOWERS:
        flower(b, x, y, r, kind, rot)


def petal(b: Bust, x: int, y: int, kind: str, turn: int = 0) -> None:
    a, c, d = {"r": (RED[3], RED[2], RED[1]), "w": (WHITE, IV[3], IV[2]), "y": (BR[3], BR[2], BR[1])}[kind]
    g = [[".aac", "aacd", "ccd."], ["aa..", "aacc", ".ccd"], [".aa.", "aacc", "accd", ".dd."]][turn % 3]
    leg = {"a": a, "c": c, "d": d}
    m = np.zeros((N, N), bool)
    for j, row in enumerate(g):
        for i, ch in enumerate(row):
            if ch != "." and 0 <= x + i < N and 0 <= y + j < N:
                m[y + j, x + i] = True
    b.sep(m, INK)
    b.grid(x, y, g, leg)


def back(b: Bust) -> None:
    """이끼 덮인 등"""
    body = area((46, 74, 1), (50, 56), (60, 54), (67, 57), (69.6, 64), (69.6, 74, 1))
    b.form(body, FUR, 9, 0, INK)
    moss = area((48, 60), (54, 54), (62, 53), (68, 56), (70, 63), (69, 67, 1), (67, 63, 1), (65, 70, 1), (62, 64, 1), (59, 67, 1), (56, 63, 1), (50, 66, 1))
    b.form(moss, LE, 6, 0.08, INK, clip=XX < 71, soft=1)
    for x, y in ((61, 57), (66, 59), (63, 61)):
        b.px(LE[4], (x, y), (x + 1, y), (x, y + 1))


def chick(b: Bust, x: int, y: int) -> None:
    """등의 둥지에 사는 새"""
    leg = {"k": INK, "y": TE[2], "Y": TE[3], "d": TE[1], "o": FI[2], "O": FI[1], "p": ROSE[2], "w": IV[3], "v": IV[2]}
    b.grid(x, y, [
        "....k.k....",
        "...kYkYk...",
        "..kYYyyyk..",
        ".kYYyyyyyk.",
        ".kYykyyyydk",
        "kokykyyyydk",
        "kOkyyyyyydk",
        ".kkppyyyddk",
        "..kwwyyyddk",
        "..kwwwvyddk",
        "...kwvvddk.",
    ], leg)


def bust(b: Bust) -> None:
    """도포 자락처럼 겹겹이 늘어진 목털과 붉은 술띠, 시를 적은 두루마리"""
    b.form(area((14, 74, 1), (22, 50), (36, 40), (50, 36), (56, 46), (58, 60), (59, 74, 1)), MANE[:3], 16, 0, INK)
    for x, y, ex, ey, w in ((54, 55, 58, 78, 3.4), (18, 56, 13, 78, 3.6), (50, 56, 52, 80, 3.8), (24, 56, 21, 80, 4), (46, 58, 46, 82, 4.2), (30, 58, 29, 82, 4.2), (38, 58, 38, 84, 4.4)):
        lock(b, [(x, y), ((x + ex) / 2 + 0.6, (y + ey) / 2), (ex, ey)], [w, w, 1.4], IV[0], -0.06, MANE)
    # 술띠
    m = b.form(b.strand([(17, 59), (26, 65), (38, 67), (49, 64), (58, 56)], [2.1] * 5), RED[1:], 3, 0.08, INK, soft=1)
    b.fill(m & ((XX - YY * 0.5) % 6 < 1.1), RED[1])
    # 두루마리
    roll = b.form(b.strand([(31, 67.6), (48, 65.6)], [3.6, 3.6]), [PA[0], PA[2], PA[3], WHITE], 4, 0.02, INK, soft=1)
    for x, y in ((33, 67), (36, 67), (44, 66), (47, 65)):
        b.line([(x, y - 1), (x, y + 1)], HA[2], roll)
    for x, y in ((29.6, 68), (50, 65.2)):
        b.form(oval(x, y, 1.9, 3.2), LA[1:], 2, 0.1, INK, soft=1)
    knot = b.strand([(39.6, 63), (40.4, 73)], [1.4, 1.4])
    b.sep(knot, INK)
    b.fill(knot, RED[2])
    b.line([(39, 63), (40, 73)], RED[3], knot)


def brush(b: Bust, dy: float) -> None:
    """귀 뒤에 꽂은 붓"""
    q, tip = (60, 21 + dy), (69, 11.6 + dy)
    b.form(b.strand([(48, 30 + dy), q], [1.6, 1.6]), [LA[2], LA[4], FOX[3]], 2, 0.1, INK, soft=1)
    b.form(b.strand([q, (63.6, 18 + dy), tip], [2, 3, 0.5]), SNOW, 3, 0.12, INK, soft=1)
    b.fill(b.strand([(66.6, 14.8 + dy), tip], [1.6, 0.5]), HA[0])


def face(mood: str) -> Bust:
    b = Bust()
    full = mood == "normal"
    # 꽃을 잃은 쪽은 고개를 움츠려 뿔이 더 드러난다
    dy = 2 if full else 4

    def h(x: float, y: float, *k: int) -> tuple[float, ...]:
        return (x, y + dy, *k)

    back(b)
    antlers(b, full, dy)
    if full:
        chick(b, 60, 44)
    else:
        # 등에 살던 새가 떨어진 꽃 하나를 이고 와 머리에 앉았다
        chick(b, 28, 14)
        flower(b, 33.6, 12, 3.8, "red", 12)
    bust(b)
    brush(b, dy)
    # 귀
    sag = 0 if full else 3
    b.form(area(h(10, 32), h(6, 28), h(1.6, 30 + sag, 1), h(6, 35), h(12, 37)), FUR_FAR, 4, 0.05, INK, soft=1)
    ear = b.form(area(h(46, 30), h(55, 25 + sag * 0.3), h(63, 28 + sag * 0.8), h(69.4, 36 + sag * 1.4, 1), h(60, 37.4 + sag), h(48, 38)), FUR, 6, 0.08, INK)
    b.form(area(h(51, 32), h(57, 28.6 + sag * 0.4), h(62, 31 + sag * 0.8), h(66, 35 + sag * 1.3, 1), h(58, 35 + sag * 0.8)), ROSE, 4, 0, clip=ear, soft=1)

    # 턱수염
    for x, y, ex, ey, w in ((34, 48, 33, 59, 2.8), (12, 49, 9, 63, 2.8), (28.6, 50, 26, 67, 3.4), (16, 51, 14, 70, 3.4), (22.4, 51, 20, 76, 4)):
        lock(b, [h(x, y), h((x + ex) / 2 + 0.6, (y + ey) / 2), h(ex, ey)], [w, w, 0.5], INK, 0.03, MANE)

    # 머리
    head = area(h(28, 21), h(42, 21), h(51, 29), h(52, 40), h(45, 49), h(33, 53), h(20, 53), h(11.6, 51), h(8, 46), h(9, 37), h(14, 29), h(20, 23))
    b.form(head, FUR, 15, 0.08, INK)
    # 콧등의 밝은 줄과 크림빛 주둥이
    b.form(area(h(26, 25), h(31, 28), h(28, 36), h(20, 41), h(11, 41), h(13, 37), h(21, 33)), [DI[3], DI[4], DI[5]], 5, 0.02, clip=head)
    muz = area(h(7, 44), h(13, 41.6), h(22, 42), h(31, 42), h(36, 46), h(32, 52), h(21, 54), h(10, 52))
    b.form(muz, [PA[1], PA[2], PA[3]], 7, 0.02, clip=head)
    # 이마의 흰 점
    for x, y in ((45, 31), (47, 36), (43, 27)):
        b.fill(oval(*h(x, y), 1.2, 1.1), DI[5], head)
    # 코
    b.form(oval(*h(8.6, 40.4), 5.4, 4.4), [INK, HA[0], HA[1], HA[2]], 5, 0.02, INK)
    b.px(ST[4], (6, 38 + dy), (7, 38 + dy), (6, 39 + dy))
    b.px(INK, (7, 42 + dy), (8, 42 + dy))

    leg = {"K": INK, "w": WHITE, "v": IV[2], "d": DI[1], "f": DI[4], "F": DI[5], "b": HA[2]}
    if full:
        # 지그시 감은 눈
        b.grid(31, 32, ["...fffffff...", ".ffFFFFFfffd.", "KfFFFFFfffddK", "KKfffffffddKK", ".KKKdddddKKK.", "..KKKKKKKKK..", "..K..K..K..K."], leg)
        b.grid(14, 32, ["..ffff..", ".fFFFfd.", "KfFFffdK", "KKfffdKK", ".KKKKKK.", ".K.K..K."], leg)
        # 나직이 읊는 입
        b.line([h(9, 46), h(12, 48), h(18, 48.6), h(27, 47.4), h(32, 45)], INK)
        m = area(h(12, 49, 1), h(18, 49), h(25, 48.4, 1), h(22, 51.6), h(16, 52))
        b.sep(m, INK)
        b.fill(m, RED[0])
        b.fill(area(h(15, 51), h(19, 50.4), h(22, 51), h(18, 53)), ROSE[1], m)
    else:
        # 곁눈으로 딴 데를 보는 눈
        b.grid(30, 34, ["...KKKKKKKK...", ".KKwwwwwwwwKK.", "KwwwwwwwwwwwwK", "KwKKKKwwwwwwvK", "KwKwKKKwwwwwvK", "dwKKKKKwwwwwvd", ".dwKKKwwwwvvd.", "..dwwwwwvvvd..", "...dddddddd..."], leg)
        b.grid(14, 34, ["..KKKK..", ".KwwwwK.", "KwwwwwwK", "KKKKwwwK", "KwKKKwvK", "KKKKKwvd", "dKKKwwvd", ".dwwwvd.", "..dddd.."], leg)
        for x, w in ((33, 8), (13, 6)):
            m = oval(x + w / 2, 47, w / 2, 1.8) & (YY < 50)
            b.fill(m, ROSE[2], b.on)
            b.fill(m & ((XX + YY) % 3 < 1), ROSE[1])
        b.line([h(12, 48.6), h(14, 47.2), h(17, 49), h(20, 47.2), h(23, 49), h(26, 47)], INK)
    # 볼털
    for pts, w in (([(49, 33), (54, 41), (57, 51)], 3), ([(47, 38), (49, 46), (50.6, 55.6)], 3.2), ([(43, 43), (43.4, 49), (43, 56)], 3.2)):
        lock(b, [h(x, y) for x, y in pts], [w * 0.8, w, 0.5], INK, 0.12, MANE)
    # 늘어진 흰 눈썹
    if full:
        lock(b, [h(23, 27), h(17, 24), h(11, 26.4), h(7, 35)], [1.4, 2.4, 2.3, 0.5])
        lock(b, [h(29, 27), h(38, 23.4), h(48, 25.4), h(54, 36)], [1.4, 2.8, 2.9, 0.5])
    else:
        # 안쪽 끝이 들려 난처한 눈썹
        lock(b, [h(22, 22.6), h(15, 24.6), h(9.4, 29), h(5.6, 36)], [1.2, 2.2, 2, 0.5])
        lock(b, [h(33, 22.6), h(41, 24.4), h(49.6, 29), h(55, 38)], [1.2, 2.5, 2.5, 0.5])

    if full:
        petal(b, 3, 57, "r", 0)
        petal(b, 5, 65, "y", 1)
    else:
        b.grid(3, 25, ["..k..", ".kbk.", "kwbbk", "kwbbk", "kbbbk", ".kkk."], {"k": INK, "w": WHITE, "b": BL[3]})
        petal(b, 60, 58, "r", 0)
        petal(b, 47, 57, "y", 1)
    return b


def main() -> None:
    put("flowerstag", [(m, lambda m=m: face(m)) for m in ("normal", "bare")], book="faces_deerwood")


if __name__ == "__main__":
    main()
