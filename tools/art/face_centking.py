"""천 년 지네의 대화창 얼굴.

실행: python3 tools/art/face_centking.py [--preview 폴더]
결과: public/assets/face_centking.png(72x72, 두 표정), sheets/faces_centden.json(표정 순서)
색과 장식은 den_centden.py의 몸 그림과 같다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np

from faces_boss import BL, BR, DI, FOX, HA, IV, LA, PA, RED, ROSE, WHITE, XX, YY, Bust, Mask, area, curve, grow, oval, put
from pix import INK, PAL

Pt = tuple[float, float]
HIDE = [LA[0], RED[0], RED[1], RED[2], RED[3]]
GUTS = FOX
REED = [*PA, PAL["glow"][0]]
SACK = PAL["purple"][1:]
WOOL = [IV[2], IV[3], WHITE]
MOODS = ("normal", "tired")


def turn(cx: float, cy: float, deg: float) -> Callable[..., tuple[float, ...]]:
    """(cx, cy)를 원점으로 deg만큼 돌린 자리"""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return lambda x, y, *k: (cx + c * x - s * y, cy + s * x + c * y, *k)


def feeler(b: Bust, pts: Sequence[Pt], far: bool = False) -> None:
    """마디 줄무늬가 있는 긴 더듬이"""
    m = b.form(b.strand(pts, [2.5, 2.4, 2.1, 1.3]), GUTS[:3], 2.4, 0.0 if far else 0.12, INK, soft=1)
    s = curve(pts)
    acc = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(s, axis=0).T))])
    near = np.hypot(XX[..., None] - s[:, 0], YY[..., None] - s[:, 1]).argmin(-1)
    b.fill(m & (acc[near] % 6.4 < 1.5), RED[0])


def satgat(b: Bust, cx: float, cy: float, rot: float) -> None:
    """삿갓. (cx, cy)는 챙 가운데. 짚 가닥이 꼭지에서 챙으로 퍼진다"""
    at = turn(cx, cy, rot)
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    u = (XX - cx) * c + (YY - cy) * s
    v = -(XX - cx) * s + (YY - cy) * c
    under = (u / 29) ** 2 + ((v - 1) / 4.2) ** 2 <= 1
    b.sep(under, INK)
    b.fill(under, INK)
    m = area(at(-32, 1.6, 1), at(-17, -8), at(-3, -16.6), at(3, -16.6), at(17, -8), at(32, 1.6, 1), at(18, 3.2), at(0, 3.9), at(-18, 3.2))
    b.sep(m, INK)
    # 꼭지에서 잰 방향. -1은 왼쪽 챙 끝, 1은 오른쪽 챙 끝
    ray = u / np.maximum(1.2, (v + 18.4) * 1.66)
    lane = np.floor((ray + 1.2) * 17).astype(int)
    shade = np.random.default_rng(12).uniform(-0.2, 0.2, 64)[np.clip(lane, 0, 63)]
    lit = 0.4 - ray * 0.62 + shade - 0.012 * np.abs(v + 7)
    idx = np.select([lit > 0.86, lit > 0.5, lit > 0.14, lit > -0.24], [4, 3, 2, 1], 0)
    # 짚을 엮은 테 두 줄과 챙 밑단
    ring = np.zeros_like(m)
    for h in (-10, -3.6):
        w = (h + 18.4) * 1.66
        ring |= np.abs(v - (h + 2.2 * (1 - (u / w) ** 2))) < 0.5
    rim = m & ~np.roll(m, -1, 0)
    idx = np.clip(idx - (ring | rim), 0, 4)
    for i, col in enumerate(REED):
        b.fill(m & (idx == i), col)
    x, y = at(0, -16.6)
    b.form(oval(x, y, 4, 3.2), RED[1:], 3, 0.1, INK, soft=1)
    b.px(WHITE, (round(x) - 2, round(y) - 1))


def fang(b: Bust, pts: Sequence[Pt]) -> None:
    """입가의 독니. 끝이 검다"""
    m = b.form(b.strand(pts, [4.6, 4.8, 3.8, 1]), GUTS, 5, 0.06, INK, soft=2)
    x, y = pts[-1]
    tip = m & (np.hypot(XX - x, YY - y) < 5)
    b.fill(tip, HA[1])
    b.fill(tip & ~np.roll(tip, 1, 0), HA[2])


def whisker(b: Bust, pts: Sequence[Pt], r: Sequence[float]) -> None:
    m = b.form(b.strand(pts, r), WOOL, 2.6, 0.02, INK, soft=1)
    b.line([(x, y + 1) for x, y in pts[:-1]], IV[2], m)


def bundle(b: Bust) -> None:
    """등에 진 보랏빛 보따리"""
    b.form(b.strand([(64, 52), (66.6, 46)], [2, 3.2]), SACK, 3, 0.1, INK, soft=1)
    m = area((52, 76, 1), (53, 62), (60, 53), (66, 53), (70, 60), (70.4, 76, 1))
    b.form(m, SACK, 9, 0.02, INK)
    for p in ([(63, 54), (59, 62), (58, 73)], [(64, 54), (66, 62), (66, 73)]):
        b.line(p, SACK[0], m)
        b.line([(x - 1, y) for x, y in p], SACK[3], m)


def torso(b: Bust) -> None:
    """붉은 등딱지 마디와 호박빛 배"""
    m = area((13, 76, 1), (15, 66), (24, 59), (44, 57), (54, 62), (58, 76, 1))
    b.form(m, HIDE, 9, 0.04, INK)
    belly = area((16, 76, 1), (18, 65), (24, 59, 1), (40, 59, 1), (41, 68), (39, 76, 1))
    b.form(belly, GUTS, 10, 0.14, INK, clip=m)
    b.line([(12, 69), (26, 72), (40, 71)], INK, m)
    b.line([(40, 71), (50, 70), (58, 67)], INK, m)


def scarf(b: Bust) -> None:
    """목에 두른 쪽빛 수건"""
    b.form(b.strand([(46, 59), (52, 65), (51, 74)], [3, 4, 4]), BL[1:], 4, -0.06, INK, soft=1)
    m = area((16, 56), (25, 60), (36, 61.6), (49, 56), (54, 58), (50, 64), (40, 69), (30, 69.6), (20, 65), (15, 59))
    b.form(m, BL[1:], 6, 0.06, INK)
    for p in ([(23, 60), (28, 64), (31, 64)], [(47, 59), (42, 63), (37, 65)]):
        b.line(p, BL[1], m)


def hand(b: Bust, wrist: Pt, x: float, y: float) -> None:
    """앞다리와 둥근 손"""
    b.form(b.strand([wrist, ((wrist[0] + x) / 2 + 1, (wrist[1] + y) / 2 + 3), (x, y)], [4, 3.6, 3.2]), GUTS, 4, 0.02, INK, soft=2)
    b.form(oval(x, y, 4.8, 4.2), GUTS, 4, 0.08, INK, soft=2)


def coin(b: Bust, x: int, y: int) -> None:
    """집어 든 엽전 한 닢. (x, y)는 왼쪽 위"""
    b.grid(x, y, [
        "....kkkkkk....",
        "..kkyyyyyykk..",
        ".kyyyyyooooyk.",
        ".kyyoooooooOk.",
        "kyyoodddddooOk",
        "kyyookkkkyooOk",
        "kyoodkkkkyooOk",
        "kyoodkkkkyooOk",
        "kyoodkkkkyooOk",
        "kyooodyyyyoOOk",
        ".kooooooooOOk.",
        ".kOoooooOOOOk.",
        "..kkOOOOOOkk..",
        "....kkkkkk....",
    ], {"k": INK, "y": BR[3], "o": BR[2], "O": BR[1], "d": BR[0]})


def jipsin(b: Bust, x: float, y: float) -> None:
    """벗어 든 짚신 한 짝. 앞코가 위다"""
    at = turn(x, y, -16)
    sole = area(at(-4, -11), at(3, -11.4), at(6, -5), at(5, 3), at(5, 12), at(-4, 12), at(-5.4, 3), at(-7, -4))
    b.form(sole, REED[:4], 5, 0.1, INK, soft=1)
    # 앞코의 총과 발이 들어가는 자리
    mouth = area(at(-3.6, 0), at(0, -4.6), at(3.4, 0), at(2.6, 10), at(-2.6, 10))
    b.fill(mouth, DI[0])
    b.line([at(-4, 1), at(0, -5.4), at(4, 1)], RED[2])
    for k in (-3.6, 0, 3.6):
        b.line([at(k * 0.4, -6.6), at(k, -11)], REED[0], sole)


def drop(b: Bust, x: int, y: int) -> None:
    """땀방울"""
    rows = ["..k..", ".kbk.", ".kbk.", "kwbbk", "kwbbk", "kbbdk", ".kkk."]
    b.grid(x, y, rows, {"k": INK, "w": WHITE, "b": BL[4], "d": BL[3]})


def eyes(b: Bust, tired: bool) -> None:
    leg = {"k": INK, "w": WHITE, "v": IV[2], "E": RED[2], "e": RED[1], "d": RED[0]}
    if tired:
        b.grid(33, 34, [
            ".eeee..........",
            "kkkkkeeee......",
            "kwwwwkkkkeee...",
            "kwkkkwwwwkkkkkk",
            "kwkwkwwwwwwvk..",
            ".kkkkwwwwwvvk..",
            "..kkkwwwvvkk...",
            "....kkkkkk.d...",
            "..d.......d....",
            "...ddddddd.....",
        ], leg)
        b.grid(15, 34, [
            ".....eeee.",
            ".eeeekkkkk",
            "kkkkkwwwwk",
            ".kwkkkwwwk",
            ".kwkwkwwvk",
            "..kkkkwvk.",
            "...kkkkk..",
            ".d......d.",
            "..dddddd..",
        ], leg)
        return
    b.grid(33, 32, [
        "....eeeeeee.....",
        "..eeEEEEEEEee...",
        ".eEEEEEEEEEEEe..",
        "kkkkkkkkkkkkkkk.",
        ".kwwkkkkwwwwwkkk",
        ".kwwkwkkwwwwvk..",
        "..kwkkkkkkkkk..d",
        "...kkkkkddddd.d.",
        ".....ddd........",
    ], leg)
    b.grid(15, 33, [
        "..eeeeee..",
        ".eEEEEEEe.",
        "kkkkkkkkkk",
        ".kwkkkwwwk",
        ".kwkwkwwvk",
        "..kkkkkkk.",
        "...kkddd..",
    ], leg)


def blue(b: Bust) -> Mask:
    """쪽빛 수건이 보이는 자리"""
    return b.on & (b.a[:, :, 2] > b.a[:, :, 0])


def face(mood: str) -> Bust:
    b = Bust()
    tired = mood == "tired"
    bundle(b)
    if tired:
        feeler(b, [(20, 15), (10, 9), (4, 16), (4, 34)], True)
        feeler(b, [(50, 12), (61, 8), (68, 18), (67.6, 40)])
    else:
        feeler(b, [(20, 13), (13, 4.6), (5, 6), (3.6, 17)], True)
        feeler(b, [(46, 13), (54, 4.4), (64, 5), (68.4, 17)])
    torso(b)
    scarf(b)
    # 독니는 턱 뒤에서 나와 턱 밑을 감싼다
    fang(b, [(19, 50) if tired else (16, 46), (12, 54), (16, 61), (25, 62.6)])
    fang(b, [(54, 45), (58.6, 53), (54, 61), (43, 63)])
    # 머리
    head = area((13, 35), (15, 26), (24, 20), (48, 20), (57, 26), (59.4, 37), (56, 48), (48, 57), (34, 61), (22, 57), (15, 47))
    b.form(head, HIDE, 15, 0.08, INK)
    chin = area((17, 48), (24, 43), (42, 43), (50, 48), (46, 55.6), (34, 60), (23, 56.6))
    b.form(chin, GUTS, 9, 0.14, HIDE[1], clip=head)
    b.fill(blue(b) & ~head & (YY < 60.5) & (abs(XX - 35) > 8) & (XX < 58), INK)
    eyes(b, tired)
    mouth_of(b, tired)
    # 수염
    if tired:
        whisker(b, [(31, 45), (42, 45), (52, 51), (54, 66)], [2, 2.6, 2, 0.5])
        whisker(b, [(27, 45), (20, 46), (17, 52), (18, 64)], [2, 2.4, 1.8, 0.5])
    else:
        whisker(b, [(31, 44.4), (43, 42.8), (57, 45.4), (66, 52.6)], [2, 2.7, 2, 0.5])
        whisker(b, [(27, 44.4), (18, 43.2), (9, 44), (3.6, 49.6)], [2, 2.4, 1.8, 0.5])
    b.fill(oval(29, 42, 2.6, 1.8), RED[3])
    b.line([(29, 44), (29, 47)], INK)
    # 삿갓이 드리운 그늘
    hat = (36.6, 19.8, 7) if tired else (35.6, 20, -2)
    b.step(head & (YY < 26), HIDE, -1)
    # 눈썹
    if tired:
        brows = ([(32.6, 27.4), (40, 28.6), (50, 34)], [1.4, 2, 0.8]), ([(26, 27.6), (21, 28.8), (14.6, 34)], [1.4, 1.8, 0.7])
    else:
        brows = ([(33.4, 29.4), (41, 27.2), (50, 30.4)], [1.2, 2, 0.8]), ([(25.6, 31.4), (20.4, 29), (14.4, 31)], [1.2, 1.8, 0.7])
    for p, r in brows:
        b.form(b.strand(p, r), WOOL, 2, 0.1, INK, soft=1)
    satgat(b, *hat)
    if tired:
        drop(b, 51, 31)
        drop(b, 7, 36)
        jipsin(b, 10, 57)
        hand(b, (27, 77), 14, 68)
    else:
        coin(b, 1, 52)
        hand(b, (28, 78), 14, 68)
        b.line([(9, 67), (12, 67.6), (13.4, 69)], GUTS[0])
    return b


def mouth_of(b: Bust, tired: bool) -> None:
    if tired:
        m: Mask = area((23, 49, 1), (30, 47), (39, 48, 1), (40, 53), (33, 57), (25, 55))
        b.sep(m, INK)
        b.fill(m, RED[0])
        b.form(area((26, 53), (31, 51.4), (36, 53), (35, 59), (31, 61.6), (27, 59)), ROSE, 3, 0.14, INK, soft=1)
        b.line([(31, 54), (31, 58)], ROSE[0])
        return
    m = area((19.4, 48, 1), (30, 50.2), (46.6, 46, 1), (42.6, 53), (33, 56), (24, 53.4))
    b.fill(grow(m), INK)
    b.fill(m, RED[0])
    teeth = m & (YY < 52.4 - 0.004 * (XX - 32) ** 2)
    b.fill(teeth, IV[3])
    b.fill(teeth & (XX >= 34) & (XX < 38), BR[2])
    for x in (25, 29, 33, 38, 42):
        b.line([(x, 46), (x, 53)], INK, teeth)


def main() -> None:
    put("centking", [(m, lambda m=m: face(m)) for m in MOODS], book="faces_centden")


if __name__ == "__main__":
    main()
