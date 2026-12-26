"""두더지 영감의 대화창 얼굴.

실행: python3 tools/art/face_moleking.py [--preview 폴더]
결과: public/assets/face_moleking.png(72x72, normal·dizzy), sheets/faces_molehill.json
색과 장식은 몸 그림(den_molehill.py의 두더지 영감)을 따른다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from faces_boss import BL, BR, DI, FI, HA, IV, LA, PA, RED, RO, ROSE, ST, TE, WHITE, XX, YY, Bust, area, oval, put
from pix import INK, PAL

Pt = tuple[float, float]
FUR = RO[1:]
MUZ = [*RO[2:], PA[3]]
PINK = [*ROSE, PAL["glow"][0]]
WOOL = [IV[1], IV[2], IV[3], WHITE]


# 안경알 속에서 도는 눈. (가까운 알인가: 그림, 알 가운데에서 잰 자리)
SWIRL = {
    True: (["...KKKK.....", "..K....K....", ".K......K...", "K....K..K...", "K...K...K...K", "K..K....K...K", "K...K.KK...K", ".K...K....K", "..K......K", "...K....K", "....KKKK"], -6, -5),
    False: (["..KKKK..", ".K....K.", "K...K..K", "K..K...K", "K..K..K.", "K...KK..", ".K......", "..KKK..."], -4, -4),
}


def pipe(b: Bust, a: Pt, e: Pt) -> None:
    """곰방대. a는 물부리, e는 대통"""
    def on(t: float) -> Pt:
        return a[0] + (e[0] - a[0]) * t, a[1] + (e[1] - a[1]) * t

    b.form(b.strand([a, e], [1.5, 1.5]), LA[1:4], 2, 0.1, INK, soft=1)
    b.form(b.strand([a, on(0.2)], [1.5, 1.5]), BR[1:], 2, 0.1, INK, soft=1)
    b.form(b.strand([(e[0], e[1] + 1.6), (e[0] - 0.4, e[1] - 4)], [3, 3.6]), BR, 3, 0.1, INK, soft=1)
    b.fill(oval(e[0] - 0.4, e[1] - 6, 2.6, 1.2), FI[1])
    b.fill(oval(e[0] - 1, e[1] - 6.4, 1.2, 0.8), FI[3])


def paw(b: Bust) -> None:
    """곰방대를 쥔 앞발. 둥근 손등에서 나온 손가락이 설대를 앞에서 덮는다"""
    back = oval(20.4, 71, 9.6, 8.4)
    # (마디, 손끝, 발톱 끝)
    toes = [((19.4, 65), (17.8, 59.4), (15.4, 54.6)), ((15, 67), (13.2, 62), (10.4, 57.6))]
    # 설대 밑을 받친 엄지는 발톱이 가려진다
    fingers = [b.strand([k, t], [2.7, 2.4]) for k, t in [((24, 67), (25, 64.4)), *(q[:2] for q in toes)]]
    for _, t, n in toes:
        b.form(b.strand([t, n], [2, 0.8]), IV[1:], 2, 0.1, INK, soft=1)
    hand = back | np.any(fingers, axis=0)
    b.sep(hand, INK)
    b.form(back, PINK, 8, 0.05)
    for m in fingers:
        b.sep(m, PINK[0], hand)
        b.form(m, PINK, 3, 0, soft=1)
    # 손가락 뿌리를 덮는 손등
    b.form(oval(19.6, 72, 8, 6.4), PINK, 7, -0.06)


def lens(b: Bust, c: Pt, r: float, mood: str, near: bool) -> None:
    """돋보기알 하나. 눈이 커다랗게 비친다"""
    rim = b.form(oval(*c, r + 2, r + 2), BR[1:], 3, 0.1, INK, soft=1)
    b.fill(oval(*c, r, r), INK, rim)
    g = b.fill(oval(*c, r - 1, r - 1), ST[4])
    b.fill(g & (XX - c[0] + YY - c[1] < r * 0.55), WHITE)
    if mood == "dizzy":
        rows, ox, oy = SWIRL[near]
        b.grid(round(c[0]) + ox, round(c[1]) + oy, rows, {"K": INK})
        return
    x, y = c
    if near:  # 반쯤 감고 재는 눈
        b.fill(oval(x - 3, y + 1.6, 3.4, 3.8), INK, g)
        b.px(WHITE, (round(x) - 5, round(y)), (round(x) - 4, round(y)))
        cut = y - 1.4 + 0.12 * (XX - x)
    else:  # 크게 뜬 눈
        b.fill(oval(x - 2, y + 0.6, 2.8, 3.4), INK, g)
        b.px(WHITE, (round(x) - 3, round(y) - 1))
        cut = y - 3.4 - 0.1 * (XX - x)
    b.fill(g & (YY < cut), FUR[2])
    b.fill(g & (YY < cut - 2.6), FUR[3])
    b.fill(g & (np.abs(YY - cut) <= 0.6), INK)


def whisker(b: Bust, pts: Sequence[Pt], r: Sequence[float]) -> None:
    m = b.form(b.strand(pts, r), WOOL, 3, 0.08, INK, soft=1)
    b.line([(x, y + 1) for x, y in pts], IV[1], m)


def mole(mood: str) -> Bust:
    b = Bust()
    dizzy = mood == "dizzy"
    # 흰 저고리 어깨와 파란 조끼
    body = area((3, 74, 1), (6, 66), (16, 59), (36, 56), (56, 58), (67, 64), (70, 74, 1))
    b.form(body, IV, 9, 0.08, INK)
    vest = area((13, 74, 1), (15, 64), (22, 57, 1), (52, 55, 1), (59, 62), (61, 74, 1))
    b.form(vest, BL[:4], 10, 0.0, INK, clip=body)
    v = area((22, 54, 1), (52, 54, 1), (44, 63), (35, 74, 1), (28, 64))
    b.form(v, IV, 8, 0.05, clip=body)
    for q in ([(22, 56), (27, 65), (34, 74)], [(53, 55), (45, 64), (36, 74)]):
        b.form(b.strand(q, [2, 2, 2]), PA[1:], 2, 0.05, INK, clip=body, soft=1)
    # 굴을 파다 묻은 흙
    for q, y in ((area((51, 66), (55, 63.4), (58, 66), (57, 70), (52, 70)), 67), (area((63, 68), (67, 67), (68, 71), (64, 72)), 70)):
        m = b.fill(q, DI[2], body)
        b.fill(m & (YY > y), DI[1])

    # 상투
    top = [HA[0], HA[1], HA[2], HA[3]]
    if dizzy:
        for p in ([(42, 14), (34, 6), (24, 5)], [(50, 15), (62, 13), (69, 20)], [(43, 14), (40, 5), (34, 1.6)], [(49, 14), (58, 5), (67, 5)], [(46, 14), (48, 5), (54, 1.6)]):
            b.form(b.strand(p, [3.6, 3, 0.4]), top, 3, 0.15, INK, soft=1)
    else:
        k = b.form(b.strand([(46, 14), (46, 7.4), (47, 5)], [4.6, 6, 3.6]), top, 5, 0.1, INK)
        for dx in (-2, 2):
            b.line([(46.5 + dx * 0.5, 2), (46 + dx * 1.4, 8), (46 + dx, 13)], HA[0], k)
        b.form(oval(47, 2.6, 1.7, 1.7), TE[1:], 2, 0.1, INK, soft=1)

    # 머리
    head = area((66, 38), (62, 24), (52, 15), (40, 13), (28, 17), (20, 26), (18, 40), (24, 54), (38, 59), (54, 57), (63, 49))
    b.form(head, FUR, 15, 0.02, INK)
    rng = np.random.default_rng(5)
    for _ in range(16):
        x, y = int(rng.integers(48, 63)), int(rng.integers(30, 54))
        b.step(b.strand([(x, y), (x - 1, y + 3)], [0.5, 0.5]), FUR, 1 if y % 2 else -1, head)
    # 말총 망건
    band = area((21, 23, 1), (30, 15), (42, 11.6), (54, 14.6), (65, 27, 1), (63.6, 31, 1), (53, 20.4), (42, 17), (31, 20), (21, 28, 1)) & head
    b.form(band, HA[:3], 3, 0.05, INK, clip=head)
    b.step(band & ((XX + YY) % 4 == 0) & (YY % 2 == 0), HA, 1)
    if not dizzy:
        # 상투를 묶은 붉은 끈
        b.form(b.strand([(40.6, 12.6), (51.4, 12.8)], [1.5, 1.5]), RED[1:], 2, 0.05, INK, soft=1)

    # 안경다리
    b.form(b.strand([(52, 31), (64, 34)], [1.4, 1.4]), BR[1:3], 2, 0.1, INK, clip=head, soft=1)
    # 주둥이
    muz = b.strand([(40, 44), (27, 45), (14, 42)], [12.4, 11, 6.6])
    b.form(muz, MUZ, 11, 0.12, FUR[0])
    for x in (18, 22):
        b.line([(x, 36), (x + 1, 39), (x, 42)], MUZ[1], muz)

    # 벌린 입
    if dizzy:
        m = area((17, 51, 1), (30, 52), (42, 51, 1), (40, 60), (31, 65), (21, 61))
        b.fill(m, RED[0])
        b.sep(m, INK)
        b.form(oval(30, 63, 7, 4.4), [RED[2], ROSE[1], ROSE[2]], 4, 0.1, clip=m)
        b.fill(area((22, 51, 1), (29, 51, 1), (29, 56, 1), (22, 56, 1)), IV[3], m)
        b.line([(25, 51), (25, 56)], IV[1], m)
    else:
        b.line([(34, 55), (40, 55), (44, 51), (45, 48)], FUR[0])
        pipe(b, (33, 55), (6, 64))
        paw(b)
    # 콧수염
    if dizzy:
        whisker(b, [(15, 47), (8, 51), (2, 48)], [2.2, 3, 0.5])
        whisker(b, [(16, 47), (32, 50), (47, 57)], [2.6, 4.2, 0.5])
    else:
        whisker(b, [(15, 47), (9, 48), (4, 50.6)], [2.2, 2.8, 0.5])
        whisker(b, [(16, 47), (30, 50), (39, 62)], [2.6, 4.2, 0.5])
    # 코
    b.form(oval(10, 40, 6.7, 5.7), PINK, 6, 0.05, INK)
    b.px(INK, (7, 42), (7, 43), (11, 42), (11, 43))

    # 안경
    far, near = ((22, 28), (43, 33)) if dizzy else ((21, 30), (42, 32))
    b.form(b.strand([(far[0] + 6, far[1] - 1), (31, 27), (near[0] - 7, near[1] - 1)], [1.4] * 3), BR[1:], 2, 0.1, INK, soft=1)
    lens(b, far, 6.6, mood, False)
    lens(b, near, 8.6, mood, True)
    # 눈썹
    if dizzy:
        whisker(b, [(14, 20), (20, 17), (27, 15)], [1.2, 2.6, 0.6])
        whisker(b, [(36, 17), (45, 18), (56, 24)], [1.2, 3, 0.6])
    else:
        whisker(b, [(13, 21), (20, 17.6), (28, 19)], [1.2, 2.6, 0.8])
        whisker(b, [(33, 21), (43, 18), (55, 25)], [1.4, 3, 0.6])

    # 머리 앞에 뜬 별, 담배 연기
    if dizzy:
        for x, y in ((3, 22), (9, 8)):
            b.grid(x, y, ["...K...", "..KyK..", ".KyyyK.", "KyywyyK", ".KyyyK.", "..KyK..", "...K..."], {"K": INK, "y": BR[3], "w": WHITE})
    else:
        for x, y, r in ((4, 29, 1.6), (6, 22, 2.6), (4, 13, 3.4)):
            b.form(oval(x, y, r, r), IV[1:], 3, 0.1, INK, soft=1)
    return b


if __name__ == "__main__":
    put("moleking", [(m, lambda m=m: mole(m)) for m in ("normal", "dizzy")], book="faces_molehill")
