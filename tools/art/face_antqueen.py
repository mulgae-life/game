"""여왕개미 얼굴 초상.

실행: python3 tools/art/face_antqueen.py [--preview 폴더]
결과: public/assets/face_antqueen.png(72x72, 두 칸), sheets/faces_anthill.json(표정 순서)
생김새와 색은 den_anthill.py의 queen_head를 따른다. 왼쪽을 보고 빛은 왼쪽 위.
"""
from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from faces_boss import BL, BR, FOX, IV, LA, RED, ROSE, TE, WHITE, XX, YY, Bust, Mask, area, oval, put
from pix import INK, PAL

PU = PAL["purple"]
SHELL = LA
AMBER = [*FOX, PAL["fire"][4]]
Pt = Sequence[float]

LEG = {"K": INK, "w": WHITE, "v": IV[2], "p": PU[2], "P": PU[3], "q": PU[1]}
# 반쯤 내려온 눈꺼풀. 눈동자는 왼쪽 아래로 상대를 내려다본다
NEAR = [
    "....KKKKKKK.....",
    "..KKPPPPPPpKK...",
    ".KPPPPPPPpppKK..",
    "KPPPPPPPpppppKK.",
    "KPPKKKKKKKKppqK.",
    "KKKwwKKKwwwKKqKK",
    "KwKwwKKKwwwwwKKK",
    "KwKKKKKKwwwwwK.K",
    "KwKKKKKKwwwwvK..",
    ".KwKKKKwwwwvK...",
    "..KKwwwwwvKK....",
    "....KKKKKK......",
]
FAR = [
    "...KKKKK..",
    ".KKPPPpKK.",
    "KPPPPPPppK",
    "KPPPPPpppK",
    "KPKKKKKKpK",
    "KKwwKKKwKK",
    "KKwwKKKwwK",
    "KKKKKKKwwK",
    "KKKKKKKwvK",
    ".KKKKKwvK.",
    "..KwwvKK..",
    "...KKKK...",
]
# 활처럼 접힌 웃는 눈
NEAR_JOY = [
    "....KKKKKKK.....",
    "..KKPPPPPPpKK...",
    ".KPPPPPPPppppK..",
    "KPPPPKKKKKpppKK.",
    "KPPKKKKKKKKKppKK",
    "KKKK.......KKKK.",
    "KK...........KK.",
]
FAR_JOY = [
    "...KKKKK..",
    ".KKPPPppK.",
    "KPPPPPpppK",
    "KPPKKKKppK",
    "KKKKKKKKKK",
    "KK......KK",
]


def feeler(b: Bust, root: Pt, elbow: Pt, bow: Pt, tip: Pt, far: bool) -> None:
    """마디진 더듬이. 놋쇠 고리로 꺾인 자리를 묶었다"""
    c = SHELL[:4] if far else SHELL[1:]
    b.form(b.strand([root, elbow], [2, 1.4]), c, 3, 0, INK, soft=1)
    m = b.strand([elbow, bow, tip], [1.3, 1.7, 2.5])
    b.form(m, c, 3, 0.08, INK, soft=1)
    b.form(oval(*elbow, 2.5, 2.5), BR, 3, 0.1, INK, soft=1)
    b.px(WHITE, (int(elbow[0] - 1), int(elbow[1] - 1)))


def mandible(b: Bust, pts: Sequence[Pt], tooth: Pt) -> Mask:
    """놋쇠빛 큰턱. tooth는 안쪽에 돋은 돌기 끝의 자리"""
    m = b.strand(pts, [3.8, 4.2, 3.9, 2.9, 0.7]) | b.strand([pts[2], tooth], [2.6, 0.6])
    return b.form(m, AMBER, 4.6, 0.02, INK, soft=1)


def underside(b: Bust, m: Mask, dx: int) -> None:
    """가까운 큰턱의 아래 끝. 밝은 면과 그늘의 경계를 한 줄로 긋는다"""
    low = np.interp(XX - dx, [38, 40, 43], [64, 63, 60])
    m = m & (XX <= 43 + dx) & (XX >= 26 + dx)
    b.fill(m & (YY <= low) & (YY > 61) & (XX > 36 + dx), AMBER[3])
    for i, c in enumerate(AMBER[2::-1]):
        b.fill(m & (YY > low + i), c)


def clothes(b: Bust) -> None:
    coat = area((2, 74, 1), (4, 65), (11, 57), (22, 52), (44, 51), (57, 56), (67, 64), (69.6, 74, 1))
    b.form(coat, TE, 11, 0.02, INK)
    for p in ([(59, 60), (62, 66), (62, 74)], [(9, 66), (11, 74)]):
        b.line(p, TE[0], coat)
        b.line([(x - 1, y) for x, y in p], TE[3], coat)
    # 흰 저고리와 붉은 깃, 그 아래 파란 치마
    v = area((14, 54, 1), (48, 52, 1), (45, 65), (40, 74, 1), (20, 74, 1), (16, 66))
    b.form(v, IV, 8, 0.12, INK)
    b.fill(area((16, 66, 1), (46, 64, 1), (46, 74, 1), (16, 74, 1)), BL[2], v)
    b.line([(24, 71), (24, 73)], BL[1], v)
    b.line([(37, 71), (36, 73)], BL[1], v)
    # 목과 엇갈린 깃. 동정은 희고 깃은 붉다
    b.form(area((19, 50, 1), (47, 50, 1), (43, 62), (28, 68, 1), (21, 60)), SHELL[:3], 6, -0.1, INK, clip=v)
    for red, white in (([(13.6, 55), (17.6, 63), (25, 70)], [(16, 54), (20, 62), (27, 69)]), ([(48, 53), (43.6, 63), (27, 74)], [(45, 53), (41, 62), (24.6, 72)])):
        s = b.strand(red, [1.6, 1.6]) | b.strand(white, [1.6, 1.6])
        b.sep(s, INK, v)
        b.fill(s, RED[2], v)
        b.fill(b.strand(white, [1.6, 1.6]), WHITE, v)
    # 자줏빛 앞섶
    for p in ([(49, 52), (48, 64), (43, 74)], [(13, 56), (15, 66), (19, 74)]):
        b.form(b.strand(p, [2.2, 2.2, 2.2]), PU[:3], 3, 0.1, INK, soft=1)
    # 큰턱 안쪽은 목의 그늘이다. 깃은 큰턱 아래에서만 보인다
    b.form(area((9, 50, 1), (47, 50, 1), (45, 60), (38, 64), (25, 65.4), (14, 64), (9, 59)), SHELL[:3], 6, -0.1, INK)


def head(b: Bust) -> Mask:
    # 쪽처럼 말린 뒤통수 껍데기와 옥비녀
    knob = oval(56, 44, 9.4, 9.4)
    b.form(knob, SHELL[:4], 8, 0.04, INK)
    curl = oval(56, 46, 5.4, 5.8)
    b.form(curl, SHELL[:4], 5, 0.06, SHELL[0], clip=knob)
    b.form(b.strand([(46, 39), (66, 49)], [1.7, 1.7]), TE[1:], 2, 0.1, INK, soft=1)
    b.form(oval(66, 49, 3.8, 3.8), [*TE[1:], WHITE], 3.6, 0, INK, soft=1)
    # 정수리가 둘로 갈라지고 턱으로 갈수록 좁아지는 머리
    m = area((24, 20), (29, 16.4), (39, 14.4), (49, 19), (53.6, 30), (51, 42), (43, 52), (33, 57.4), (22, 56), (14, 50), (8.6, 40), (6.6, 30), (9, 21), (16, 16.6))
    b.form(m, SHELL, 24, 0.02, INK, soft=8)
    b.line([(24, 21), (24.6, 26)], SHELL[0], m)
    # 번들거리는 껍데기
    b.fill(b.strand([(33, 19.4), (39, 18.4), (43, 20)], [0.6, 1.3, 0.5]), PAL["fox"][3], m)
    b.fill(b.strand([(11.6, 24), (14.6, 20.4)], [0.5, 1.1]), PAL["fox"][3], m)
    # 이마의 놋쇠 장식
    b.form(area((24, 20.4), (28, 24), (24.4, 28.4), (20.4, 24)), BR, 3.4, 0.1, INK, soft=1)
    b.px(WHITE, (23, 23))
    return m


def queen(mood: str) -> Bust:
    b = Bust()
    joy = mood == "proud"
    if joy:
        feeler(b, (17, 20), (15, 8), (8, 4), (3.6, 9), True)
        feeler(b, (39, 18), (44, 7), (53, 3.6), (62, 9), False)
    else:
        feeler(b, (17, 20), (14, 9), (7, 10), (3.6, 18), True)
        feeler(b, (39, 18), (46, 6), (35, 3.6), (25, 9), False)
    clothes(b)
    m = head(b)
    # 입 둘레의 밝은 볼살
    b.form(area((13, 44), (20, 42), (30, 42), (37, 45), (35, 53), (27, 57), (17, 53)), SHELL[2:], 7, 0.12, clip=m)
    if joy:
        b.grid(28, 30, NEAR_JOY, LEG)
        b.grid(9, 31, FAR_JOY, LEG)
        mouth = area((16, 44, 1), (25, 46), (36, 43, 1), (34, 50), (27, 55), (19, 52))
        b.sep(mouth, INK)
        b.fill(mouth, RED[0])
        b.form(oval(26, 53, 6, 3), ROSE[1:], 3, 0.1, clip=mouth)
        b.fill(area((16, 43, 1), (25, 45), (36, 42, 1), (34, 47), (25, 49), (18, 47)), WHITE, mouth)
    else:
        b.grid(28, 28, NEAR, LEG)
        b.grid(9, 29, FAR, LEG)
        # 안쪽이 들린 눈썹과 고단한 눈 밑
        b.fill(b.strand([(30, 24.4), (36, 24), (43, 27)], [0.6, 1.1, 0.5]), SHELL[0], m)
        b.fill(b.strand([(18, 25.6), (14, 25), (10, 27)], [0.5, 1, 0.5]), SHELL[0], m)
        b.line([(31, 41), (36, 41.6), (41, 39.6)], SHELL[0], m)
        b.line([(12, 42), (16, 42)], SHELL[0], m)
        b.line([(17, 46), (20, 48.4), (26, 49), (32, 47.6), (35, 45)], INK)
        b.line([(22, 52), (28, 52)], SHELL[2], m)
    # 연지
    for x, y, rx in ((44, 42, 3.4), (10.4, 41, 1.6)):
        b.fill(oval(x, y, rx, 1.8), RED[2], m)
        b.px(RED[3], (int(x) - 1, int(y) - 1), (int(x), int(y) - 1))
    # 볼에서 뻗어 입 앞에서 마주치는 큰턱
    o = 2.4 if joy else 0
    mandible(b, [(13, 46), (8.6 - o, 53), (9 - o, 60), (15 - o, 64.6), (22 - o, 64)], (16 - o, 56.6))
    near = mandible(b, [(39, 46), (44 + o, 53), (43 + o, 60), (36.6 + o, 64.8), (28 + o, 64)], (36 + o, 56.6))
    underside(b, near, round(o))
    return b


if __name__ == "__main__":
    put("antqueen", [(m, lambda m=m: queen(m)) for m in ("normal", "proud")], book="faces_anthill")
