"""뿔장군의 대화창 얼굴.

실행: python3 tools/art/face_hornking.py [--preview 폴더]
결과: public/assets/face_hornking.png(72x72, normal·flip), sheets/faces_pinepass.json
색과 장식은 몸 그림(den_pinepass.py의 뿔장군)을 따른다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np

from faces_boss import BL, BR, DI, FOX, HA, IV, LA, RED, ROSE, TE, WHITE, XX, YY, Bust, Mask, area, oval, put, tufts
from pix import INK

Turn = Callable[..., tuple[float, ...]]
Pt = Sequence[float]
HULL = [INK, HA[0], HA[1], HA[2]]  # 윤나는 검은 갑옷
PLATE = LA  # 얼굴과 가슴의 붉은 밤색
BRISTLE = FOX
WRAP = [IV[1], IV[2], IV[3], WHITE]
PRIZES = (BL[1:4], BR[1:], TE[:3], [IV[1], IV[3], WHITE])
MOODS = ("normal", "flip")


def turn(deg: float, cx: float, cy: float, dx: float = 0, dy: float = 0) -> Turn:
    """머리를 (cx, cy) 둘레로 돌리고 옮기는 자리바꿈. 셋째 값은 그대로 넘긴다"""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return lambda x, y, *k: (cx + dx + (x - cx) * c - (y - cy) * s, cy + dy + (x - cx) * s + (y - cy) * c, *k)


def polar(p: Pt, deg: float, r: float) -> tuple[float, float]:
    """deg는 오른쪽이 0, 위가 90"""
    return p[0] + math.cos(math.radians(deg)) * r, p[1] - math.sin(math.radians(deg)) * r


def gloss(b: Bust, pts: Sequence[Pt], r: float, clip: Mask) -> None:
    """옻칠한 듯 또렷한 빛"""
    b.fill(b.strand(pts, [0.4, r, r, 0.4]), IV[3], clip)


def union(b: Bust, parts: Sequence[tuple[Sequence[Pt], Sequence[float]]]) -> Mask:
    return np.any([b.strand(q, r) for q, r in parts], axis=0)


def crest(b: Bust) -> None:
    """어깨 딱지에 솟은 작은 뿔"""
    m = union(b, (
        (((61, 54), (61, 40)), (5, 4)),
        (((61, 41), (55.6, 36), (53, 26)), (4, 3, 0.5)),
        (((61, 41), (66, 34), (66.6, 21)), (4, 3, 0.5)),
    ))
    b.form(m, HULL, 5, 0.04, INK, soft=2)
    gloss(b, [(55, 32), (57.4, 37), (60, 39)], 0.7, m)


def puffs(b: Bust, items: Sequence[tuple[float, float, float]]) -> None:
    """뿜은 콧김"""
    for x, y, r in items:
        m = oval(x, y, r, r * 0.86)
        b.sep(m, INK)
        b.fill(m, IV[2])
        b.fill(oval(x - 0.7, y - 0.8, r - 0.4, r * 0.86 - 0.4), WHITE, m)


def feeler(b: Bust, p: Pt, deg: float) -> None:
    """빗살이 셋인 더듬이"""
    e = polar(p, deg, 5)
    b.form(b.strand([p, e], [1.5, 1.3]), PLATE[1:4], 2, 0.1, INK, soft=1)
    for d in (-56, 56, 0):
        b.form(b.strand([e, polar(e, deg + d, 5)], [1.2, 1.7]), PLATE[1:], 2, 0.06, INK, soft=1)


def horn(b: Bust, h: Turn, sway: float) -> None:
    """끝이 두 번 갈라진 큰 뿔과 이길 때마다 묶은 띠"""
    def on(*q: Pt) -> list[tuple[float, ...]]:
        return [h(*p) for p in q]

    m = union(b, (
        (on((33, 38), (29.4, 30), (25, 21), (23.6, 13)), (9.4, 8, 6, 4.6)),
        (on((23.6, 14), (17, 10.6), (10, 11), (2.4, 5.4)), (4, 3.6, 3, 0.6)),
        (on((13.6, 11), (11, 6.4), (12.4, 1.6)), (3, 2.2, 0.6)),
        (on((23.6, 14), (30, 10.4), (38, 10), (46, 4)), (4, 3.6, 3, 0.6)),
        (on((34, 10), (36, 5.6), (34, 1.4)), (3, 2.2, 0.6)),
    ))
    b.form(m, HULL, 5, 0.04, INK, soft=2)
    gloss(b, on((26, 32), (23.4, 24), (21, 15), (14, 10), (8, 9.4)), 1.1, m)
    gloss(b, on((26, 11.4), (31, 8.8), (40, 7.6)), 0.8, m)
    for i, (x, y, deg, w) in enumerate(((31, 33.6, 24, 9.4), (28.4, 28, 22, 8.2), (26.2, 22.4, 18, 6.8), (24.8, 17, 10, 5.8))):
        p, q = polar((x, y), deg + 180, w), polar((x, y), deg, w)
        ln = 9 + (i % 2) * 2
        tail = on(q, (q[0] + ln * 0.3, q[1] - 0.6), (q[0] + ln * 0.7, q[1] + 0.6 + sway * 0.4), (q[0] + ln, q[1] - 1.4 + sway))
        b.form(b.strand(tail, [0.8, 1.2, 1.6, 1.8]), PRIZES[i], 2, 0.06, INK, soft=1)
        b.form(b.strand(on(p, (x, y + 0.8), q), [1.2, 1.4, 1.2]), PRIZES[i], 2, 0.1, INK, soft=1)


def bristle(b: Bust, pts: Sequence[Pt], r: Sequence[float], hairs: Sequence[tuple[Pt, Pt]] = ()) -> None:
    """주황 털 눈썹과 콧수염 한쪽"""
    m = b.form(b.strand(pts, r), BRISTLE, max(r), 0.12, INK, soft=1)
    for p, q in hairs:
        b.line([p, q], FOX[1], m)


def firm_eyes(b: Bust, y: int) -> None:
    """상대를 깔보는 반쯤 감은 눈"""
    leg = {"K": INK, "w": WHITE, "v": IV[2], "l": LA[4], "m": LA[3]}
    b.grid(31, y, [
        "..lllllllmm..",
        ".lllllmmmmmm.",
        "KKKKKKKKKKKKK",
        "KKKKKKKwwwwwK",
        ".KwwKKKwwwwwK",
        ".KwKKKKwwwvK.",
        ".KKKKKwwwvvK.",
        "..KKKwwvvvK..",
        "...KKKKKKK...",
    ], leg)
    b.grid(14, y, [
        "..llllmm..",
        ".lllmmmmm.",
        "KKKKKKKKKK",
        "KKKKKwwwwK",
        "KwwKKKwwwK",
        "KwKKKKwwvK",
        "KKKKKwwvK.",
        ".KKKwvvK..",
        "..KKKKK...",
    ], leg)


def drop(b: Bust, x: int, y: int) -> None:
    b.grid(x, y, ["..K..", ".KbK.", ".KbbK", "KwbbK", "KbbcK", ".KKK."], {"K": INK, "b": BL[4], "w": WHITE, "c": BL[3]})


def normal() -> Bust:
    b = Bust()
    crest(b)
    # 어깨 딱지와 가슴
    b.form(area((36, 74, 1), (42, 60), (66, 60, 1), (67, 74, 1)), PLATE[:4], 8, 0.04, INK)
    # 딱지의 가장자리를 두른 주황 털
    tufts(b, [(x, 64, -1.6, 6.4, 1.9) for x in (66, 60.6, 55.2, 49.8)], BRISTLE, INK, 0.1)
    back = area((36, 70, 1), (42, 58), (54, 49), (64, 50), (69, 58), (69.6, 66, 1), (60, 63), (50, 65))
    b.form(back, HULL, 8, 0.14, INK)
    gloss(b, [(59, 52), (63.6, 53.6), (66, 57), (66.6, 60)], 1.1, back)
    b.line([(69, 60), (68, 64), (60, 62), (52, 63.6)], LA[2], back)
    far = area((3, 74, 1), (4, 67), (11, 63), (22, 64), (24, 74, 1))
    b.form(far, HULL, 7, 0.02, INK)
    feeler(b, (13, 46), 158)
    feeler(b, (55, 48), 22)
    helm = area((12, 44), (17, 35), (28, 31), (40, 31), (51, 35), (57, 45), (56, 57), (48, 67), (35, 71), (20, 69), (12, 62), (10, 52))
    b.form(helm, HULL, 12, 0.12, INK)
    gloss(b, [(44, 33.6), (50, 36.6), (54, 43), (54.4, 49)], 1.1, helm)
    b.line([(55, 57), (51, 63), (46, 67)], LA[2], helm)
    face = area((12, 47), (19, 40), (31, 39), (44, 40), (50, 48), (49, 59), (42, 67), (32, 70), (19, 68), (12, 60))
    b.form(face, PLATE, 10, 0.08, INK)
    horn(b, turn(0, 34, 48), 0)
    # 앙다문 입
    b.line([(20, 66), (24, 64.4), (30, 64.6), (35, 66.6)], INK)
    b.line([(22, 67), (25, 66.4), (30, 66.4), (33, 67)], PLATE[4], face)
    firm_eyes(b, 43)
    # 눈썹. 가운데가 내려가 성나 보인다
    bristle(b, [(24, 43), (17, 39), (10, 38)], [2.4, 3, 0.8], [((20, 38), (20, 43)), ((15, 37), (16, 41))])
    bristle(b, [(30, 43), (39, 38.4), (48.6, 37)], [2.4, 3.4, 0.8], [((35, 38), (35, 43)), ((41, 36), (42, 41))])
    # 끝을 말아 올린 콧수염
    bristle(b, [(24, 57), (17, 60), (9, 59.4), (3.6, 53)], [2.6, 3.4, 2.4, 0.5], [((19, 57), (15, 62)), ((13, 57), (10, 61))])
    bristle(b, [(28, 57), (37, 61), (47, 60), (53.6, 52)], [2.8, 3.8, 2.8, 0.5], [((34, 57), (37, 63)), ((40, 57), (43, 62))])
    # 코
    b.form(oval(25, 54, 5.4, 4), PLATE[1:], 5, 0.12, INK, soft=2)
    b.px(INK, (22, 56), (23, 56), (27, 56), (28, 56))
    puffs(b, ((3.6, 63.6, 2.2), (8, 66.4, 3.2), (14, 67, 4)))
    return b


def flipped() -> Bust:
    b = Bust()
    h = turn(-125, 34, 48, 4, -18)

    def on(*q: Pt) -> list[tuple[float, ...]]:
        return [h(*p) for p in q]

    # 등으로 누운 몸. 배가 하늘을 본다
    belly = area((40, 74, 1), (46, 50), (58, 40), (69.6, 40, 1), (69.6, 74, 1))
    b.form(belly, PLATE[:4], 9, 0.1, INK)
    sash = b.form(area((64, 38, 1), (69.6, 37, 1), (69.6, 62, 1), (63, 62, 1)), RED, 4, 0.08, INK, soft=1)
    b.step(sash & ((YY * 2 + XX) % 10 < 2), RED, -1)
    shell = area((28, 74, 1), (34, 62), (46, 54), (58, 53), (69.6, 56, 1), (69.6, 74, 1))
    b.form(shell, HULL, 9, 0.08, INK)
    gloss(b, [(35, 67), (41, 61.4), (50, 58), (60, 58)], 1.1, shell)
    # 겉날개가 갈라진 금과 아래에서 되비치는 붉은 기운
    b.line([(61, 55), (57.4, 64), (57, 74)], HA[3], shell)
    b.line([(68, 59), (68.4, 66), (67.6, 72)], LA[2], shell)
    # 머쓱해서 뒤통수를 긁는 팔
    b.form(b.strand([(66, 44), (68, 30), (64, 17)], [4, 4, 4]) & (XX < 71), HULL, 5, 0.06, INK)
    b.form(b.strand([(65, 20), (60, 9)], [4.4, 4]), PLATE[:4], 5, 0.06, INK)
    w = b.form(b.strand([(64.4, 18), (62.4, 13)], [4.6, 4.4]), WRAP, 5, 0.05, INK)
    b.fill(w & ((XX - YY) % 4 == 0), IV[0])

    feeler(b, h(13, 48), -76)
    feeler(b, h(54, 44), 160)
    helm = area(*on((12, 42), (17, 33), (28, 29), (40, 29), (51, 33), (57, 43), (56, 56), (49, 67), (36, 72), (20, 71), (12, 63), (10, 50)))
    b.form(helm, HULL, 12, 0.06, INK)
    gloss(b, on((43, 31.6), (50, 35), (54, 42), (54.4, 49)), 1.1, helm)
    face = area(*on((12, 45), (19, 38), (31, 37), (44, 38), (50, 46), (49, 58), (42, 68), (32, 71), (19, 70), (12, 60)))
    b.form(face, PLATE, 9, 0.12, INK)
    k = 0.74  # 칸 왼쪽에서 잘리지 않게 뿔을 줄인다
    horn(b, lambda x, y: h(33 + (x - 33) * k, 34 + (y - 38) * k), 4)
    # 어색하게 드러낸 이
    grin = b.strand(on((16, 64.6), (21, 66.6), (28, 66.8), (37, 64)), [1, 2.6, 2.8, 1])
    b.sep(grin, INK)
    b.fill(grin, WHITE)
    for x in (20, 24, 28, 32):
        b.line(on((x, 62), (x, 70)), IV[1], grin)
    for x, y, r in ((20, 47, 5.6), (38, 46, 6.6)):
        p = h(x, y)
        m = oval(p[0], p[1], r, r)
        b.sep(m, INK)
        b.form(m, [IV[2], WHITE], r, 0.3)
        b.fill(oval(p[0] - r * 0.4, p[1] - 0.4, r * 0.42, r * 0.48), INK, m)
        b.px(WHITE, (round(p[0] - r * 0.4) - 1, round(p[1] - 0.4) - 1))
        # 어색하게 웃느라 볼이 밀어 올린 아래 눈꺼풀
        lid = [h(x - r, y + r * 0.86), h(x, y + r * 0.5), h(x + r, y + r * 0.86)]
        cheek = area(*[(*q, 1) for q in lid], h(x + r, y + r * 1.4, 1), h(x - r, y + r * 1.4, 1))
        b.fill(cheek, PLATE[4], m)
        b.line(lid, INK, m)
    for x in (14, 46):
        p = h(x, 54)
        b.fill(oval(p[0], p[1], 3, 2.2), ROSE[1])
        b.fill(oval(p[0], p[1], 1.8, 1.2), ROSE[2])
    # 눈썹과 콧수염의 끝이 맞닿으면 눈을 두른 고리로 보인다
    bristle(b, on((25, 36.4), (19, 37), (14, 40)), [2, 2.4, 0.8], (on((20, 34), (19, 40)),))
    bristle(b, on((31, 35.6), (39, 36), (46, 39)), [2, 2.7, 0.8], (on((36, 33), (36, 39)), on((41, 33), (40, 40))))
    bristle(b, on((24, 57), (17, 60), (9, 60), (4, 56)), [2.4, 3, 2, 0.5], (on((18, 57), (15, 63)),))
    bristle(b, on((28, 57), (36, 61), (45, 61), (52, 56)), [2.6, 3.2, 2.2, 0.5], (on((34, 57), (37, 64)), on((40, 58), (43, 64))))
    p = h(25, 54)
    b.form(oval(*p, 5, 4.4), PLATE[1:], 5, 0.12, INK, soft=2)
    # 긁적이는 손가락
    for q in ([(59, 7), (53, 3.4), (47.6, 6.4)], [(59, 9), (53, 8.4), (49, 12.4)], [(60, 12), (56, 13), (53.4, 17)]):
        b.form(b.strand(q, [2.2, 2, 0.6]), [DI[1], BR[0], BR[1], BR[2]], 2, 0.08, INK, soft=1)
    b.form(oval(60, 9, 4.6, 4.6), PLATE[1:], 5, 0.06, INK, soft=1)
    drop(b, 3, 5)
    drop(b, 2, 21)
    return b


FACES = {"normal": normal, "flip": flipped}


def main() -> None:
    put("hornking", [(m, FACES[m]) for m in MOODS], book="faces_pinepass")


if __name__ == "__main__":
    main()
