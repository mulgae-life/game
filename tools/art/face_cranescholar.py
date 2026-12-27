"""학 선비의 대화창 얼굴.

실행: python3 tools/art/face_cranescholar.py [--preview 폴더]
결과: public/assets/face_cranescholar.png(72x72, normal·joy), sheets/faces_reedbed.json(표정 순서)
색과 장식은 몸 그림(den_reedbed.py의 학 선비)을 따른다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np

from faces_boss import BR, DI, IV, LE, NI, PA, RED, ROSE, ST, WHITE, Bust, Mask, area, curve, oval, put
from pix import INK

Pt = Sequence[float]
At = Callable[..., tuple[float, ...]]

SILK = [IV[1], IV[2], IV[3], WHITE]
TRIM = [INK, NI[0], NI[1], ST[0]]
THROAT = [NI[0], NI[1], ST[0], ST[1]]
HORN = [DI[2], PA[0], PA[1], PA[2]]
CANE = [LE[2], LE[3], LE[4]]
PLUME = [DI[2], PA[1], PA[2], PA[3]]
MOODS = ("normal", "joy")

EYE = {"K": INK, "w": WHITE, "v": IV[2], "s": IV[1], "l": IV[3], "y": BR[2], "o": BR[1], "h": BR[3]}
# 눈을 내리깐 채 상대의 발끝만 본다
CALM = [
    "......sssssss.....",
    "...ssslllllvvss...",
    "..sllwwllllvvvvs..",
    ".sllwwlllllvvvvvs.",
    ".vllllllllvvvvvvvs",
    "KvvvvvvvvvvvvvvvKK",
    "KKKvvvvvvvvvvKKKK.",
    ".KKKKKKKKKKKKKKKK.",
    "..KwKKKKKKwwwKK.KK",
    "...KwKKKKwwvKK....",
    "....KKKKKKKK......",
    "......ssss........",
]
# 눈동자가 커지고 별빛이 들었다
GLAD = [
    "......KKKKKKK.....",
    "...KKKKKKKKKKKK...",
    "..KKKKKKKKKKKKKKK.",
    ".KKKKKwKKKKKwwKKKK",
    ".KwKKKwKKKKKwwwKKK",
    "KwKKKwwwKKKKKwwwKK",
    "KwKwwwwwwwKKKwwwK.",
    "KwKKKwwwKKKKKwwwK.",
    "KwKKKKwKKKwKKwwwK.",
    ".wKoKKwKKwwwowwwv.",
    ".KKoyyyyyywyowwvs.",
    "..sKoyhhhyyoKwvs..",
    "...sKKKKKKKKKKs...",
    "....ssssssssss....",
]


def turn(cx: float, cy: float, deg: float, k: float = 1) -> At:
    """(cx, cy)를 원점으로 k배로 키우고 기울인다. 음수면 부리를 숙인다. 셋째 값은 그대로 넘긴다"""
    c, s = math.cos(math.radians(deg)) * k, math.sin(math.radians(deg)) * k
    return lambda x, y, *z: (cx + x * c - y * s, cy + x * s + y * c, *z)


def polar(p: Pt, deg: float, r: float) -> tuple[float, float]:
    """위가 90도인 방향으로 r만큼 옮긴 자리"""
    a = math.radians(deg)
    return p[0] + math.cos(a) * r, p[1] - math.sin(a) * r


def near(p: Pt) -> tuple[int, int]:
    return round(p[0]), round(p[1])


def lay(b: Bust, top: Bust) -> None:
    """따로 그린 것을 외곽선까지 둘러 얹는다"""
    a = np.array(top.done().im)
    on = a[:, :, 3] > 0
    b.a[on] = a[on]


def gown(b: Bust) -> None:
    """흰 학창의의 어깨와, 목 뒤에서 나와 앞섶 밑으로 들어가는 안쪽 깃"""
    # 왼쪽 어깨를 좁게 둔다. 넓히면 흰 손이 흰 옷에 묻힌다
    body = area((34, 74, 1), (34, 64), (39, 57), (47, 54), (60, 56), (67, 63), (69.4, 74, 1))
    b.form(body, SILK, 11, 0.04)
    b.line([(65, 62), (65.6, 73)], IV[1], body)
    b.form(b.strand([(50, 47), (41, 55), (39, 64), (43, 76)], [3.4, 3.6, 3.6, 3.6]), TRIM, 3.6, 0.04, INK, soft=1)
    b.fill(b.strand([(47, 53), (43.4, 58), (42.6, 64), (47, 74)], [1.3] * 4), WHITE)


def lapel(b: Bust) -> None:
    """목을 감싸고 앞으로 여민 검은 깃과 흰 동정"""
    m = b.strand([(66, 51), (60, 61), (50, 68.6), (38, 77)], [2.6, 3.8, 4.2, 4.2])
    b.form(m, TRIM, 4, 0.08, INK, soft=1)
    w = b.strand([(63.4, 49.6), (57, 58.4), (47, 65.4), (34, 74)], [1, 1.3, 1.3, 1.3])
    b.sep(w, INK)
    b.fill(w, WHITE)


def neck(b: Bust, pts: Sequence[Pt], rr: Sequence[float]) -> Mask:
    """검은 목. 뒤통수에서 등 쪽으로 흰 깃이 내려온다"""
    m = b.strand(pts, rr)
    b.form(m, THROAT, 11, -0.06, INK)
    s = curve(pts)
    n = len(s)
    q = [(float(s[i][0]) + 8.4 - 3 * i / n, float(s[i][1]) - 1) for i in range(0, int(n * 0.62), 6)]
    b.form(b.strand(q, [5.4, 4.4, 0.6]) & m, SILK, 5, -0.04, NI[0], clip=m, soft=1)
    return m


def crest(b: Bust, at: At, up: bool) -> None:
    """뒤통수에서 흘러내린 흰 깃 두 가닥"""
    rows = (((9, 2), (18, 2), (21, 12)), ((8, -6), (17, -8), (22, 1)))
    if up:
        rows = (((9, 1), (15, 0), (20.6, 5)), ((8, -7), (14, -11), (20.6, -8)))
    for p, q, t in rows:
        b.form(b.strand([at(*p), at(*q), at(*t)], [4.4, 3.8, 0.6]), SILK, 4, 0.04, INK, soft=1)


def bill(b: Bust, at: At, jaw: At | None) -> None:
    """길고 곧은 부리. jaw가 있으면 입을 벌린다"""
    lo = jaw or at
    if jaw:
        gap = area(at(-9, 2, 1), at(-30, 4, 1), jaw(-29, 9, 1), jaw(-9, 9, 1))
        b.sep(gap, INK)
        b.fill(gap, RED[0])
        b.form(area(jaw(-8, 2.4), jaw(-14, 2.6), jaw(-23, 5.6), jaw(-16, 10), jaw(-8, 10)), ROSE, 3, 0.1, clip=gap, soft=1)
    b.form(area(lo(-8, 5, 1), lo(-22, 6.6), lo(-33, 8.4, 1), lo(-22, 11), lo(-9, 11.8, 1)), HORN[:3], 4, 0.02, INK, soft=2)
    up = area(at(-8, -6.6), at(-18, -2.8), at(-28, 2.4), at(-37, 8, 1), at(-26, 8), at(-16, 7.4), at(-8, 6.4), at(-5.6, 0))
    b.form(up, HORN, 6, 0.06, INK, soft=2)
    b.line([at(-10, -4), at(-19, -0.6), at(-30, 5)], PA[3], up)
    b.line([at(-12, 1.6), at(-18, 3)], INK, up)
    b.line([at(-11, 2.6), at(-17, 4)], DI[2], up)


def skull(b: Bust, at: At, throat: Mask) -> None:
    head = area(*(at(x, y) for x, y in ((-15, -5), (-10, -13), (0, -16.4), (10, -14), (16, -6), (16.4, 4), (11, 13), (0, 15.4), (-10, 12), (-15, 4))))
    b.form(head, SILK, 15, 0.1, INK)
    # 검은 뺨과 멱. 목과 한 덩어리로 이어지므로 사이에 외곽선을 두지 않는다
    cheek = area(*(at(x, y) for x, y in ((-18, 5), (-8, 8), (1, 10), (8, 8.6), (15, 12), (10, 20), (-6, 20), (-18, 14)))) & head
    b.form(cheek, THROAT, 7, -0.04, NI[0], clip=head)
    b.sep(cheek, NI[0], throat)
    # 붉은 정수리. 머리 윤곽 안에만 칠한다. 불룩하게 얹으면 모자로 보인다
    cap = area(*(at(*p) for p in ((-18, 0), (-16, -18), (0, -22), (12, -20), (11.6, -12.4, 1), (8, -11.6), (5.6, -8.6, 1), (1, -10), (-3, -7.4, 1), (-7, -7.4), (-9.6, -3, 1)))) & head
    b.form(cap, RED, 8, 0.3, RED[0], clip=head)
    # 살갗이 드러난 정수리의 오돌토돌한 결
    for x, y in ((-6, -11.6), (0, -13), (5, -12), (-10, -8)):
        px, py = near(at(x, y))
        b.px(RED[1], (px, py), (px + 1, py))


def plume(b: Bust, root: Pt, deg: float, side: int) -> None:
    """갈대 이삭. deg는 뻗는 쪽, side는 쏠려 처지는 쪽"""
    t = Bust()
    # 줄기를 이으면서 끝으로 갈수록 제 무게로 휜다
    axis = [root]
    for i in range(12):
        axis.append(polar(axis[-1], deg + side * i * 3, 1))
    t.form(t.strand([axis[-2], polar(axis[-1], deg + side * 44, 5), polar(axis[-1], deg + side * 62, 9)], [2, 1.5, 0.4]), PLUME[1:], 2, 0.08, soft=1)
    # 술은 끝에서 뿌리 쪽으로 겹치고, 쏠리는 쪽이 길다. 양쪽이 고르면 깃털이나 이삭빵으로 보인다
    for i in range(12, -1, -3):
        d = deg + side * i * 3
        ln = 6 if i in (0, 12) else 8.4
        for off, z, c in ((-16, 0.7, PLUME[1:]), (34, 1.0, PLUME[:3]), (8, 0.9, PLUME[1:])):
            p = axis[i]
            t.form(t.strand([p, polar(p, d + side * off, ln * z * 0.5), polar(p, d + side * (off + 12), ln * z)], [1.7, 1.6, 0.5]), c, 2, 0.08, DI[2] if off == 34 else PA[0], soft=1)
    lay(b, t)


def reed(b: Bust, foot: Pt, top: Pt, deg: float, side: int, leaf: Sequence[tuple[float, float, float]]) -> None:
    """칼 대신 든 갈대 한 줄기"""
    t = Bust()
    for k, d, ln in leaf:
        p = (foot[0] + (top[0] - foot[0]) * k, foot[1] + (top[1] - foot[1]) * k)
        t.form(t.strand([p, polar(p, d, ln * 0.55), polar(p, d - side * 14, ln)], [1.2, 1.7, 0.4]), CANE, 2, 0.05, INK, soft=1)
    t.form(t.strand([foot, top], [1.7, 1.5]), CANE, 2, 0.1, INK, soft=1)
    lay(b, t)
    plume(b, top, deg, side)


def sleeve(b: Bust, sh: Pt, wr: Pt, low: Pt) -> None:
    """검은 단을 넓게 댄 소매. wr과 low가 소매 입구의 두 끝"""
    m = area((sh[0], sh[1], 1), ((sh[0] + wr[0]) / 2, (sh[1] + wr[1]) / 2 - 1.4), (*wr, 1), (*low, 1), (sh[0] + 6, low[1] + 4, 1))
    b.form(m, SILK, 7, 0.02, INK)
    for dx, y in ((-2, 4), (2.4, 7)):
        b.line([(sh[0] + dx, sh[1] + y), (sh[0] + dx - 2, sh[1] + y + 7), (sh[0] + dx - 2, 73)], IV[1], m)
    b.form(b.strand([wr, low], [2.8, 3]), TRIM, 3, 0.1, INK, soft=1)


def hand(b: Bust, x: float, y: float, fingers: Sequence[float], ln: float = 7) -> None:
    """소매 끝으로 나온 흰 깃 손가락"""
    b.form(b.strand([(x + 9, y + 1.6), (x + 2, y + 0.4)], [3.4, 4.4]), SILK, 4, -0.06, INK, soft=1)
    for i, d in enumerate(fingers):
        p = (x + 2, y - 3 + i * 3)
        b.form(b.strand([p, polar(p, d, ln * 0.6), polar(p, d + 14, ln)], [1.9, 1.9, 1.1]), SILK, 2, 0.02, INK, soft=1)


def face(mood: str) -> Bust:
    b = Bust()
    joy = mood == "joy"
    k = 1.14
    at = turn(45, 25, 8, k) if joy else turn(44, 23.6, -5, k)
    gown(b)
    throat = neck(b, [(48, 36), (55, 48), (52, 60), (45, 71)], [9, 9, 10, 10])
    lapel(b)
    crest(b, at, joy)
    skull(b, at, throat)
    bill(b, at, turn(45, 25, -5, k) if joy else None)
    ex, ey = near(at(3.4, 0))
    b.grid(ex - 9, ey - (8 if joy else 6), GLAD if joy else CALM, EYE)
    if joy:
        # 갈대를 칼처럼 앞으로 겨눈다
        reed(b, (46, 76), (22, 57), 146, 1, ((0.72, 84, 11),))
        hand(b, 26, 67.6, (160, 180, 200))
        sleeve(b, (48, 58), (37, 61.6), (36, 77))
        for x, y, r in ((13, 12, 4), (5, 41, 3)):
            b.line([(x - r, y), (x + r, y)], BR[3])
            b.line([(x, y - r), (x, y + r)], BR[3])
            b.px(WHITE, (x, y))
            b.px(BR[3], (x - 1, y - 1), (x + 1, y - 1), (x - 1, y + 1), (x + 1, y + 1))
    else:
        reed(b, (23, 81), (20, 58), 86, 1, ((0.66, 60, 12), (0.76, 140, 9)))
        hand(b, 21, 69, (160, 180, 200))
        sleeve(b, (45, 58), (33, 62), (31, 77))
    return b


def main() -> None:
    put("cranescholar", [(m, lambda m=m: face(m)) for m in MOODS], book="faces_reedbed")


if __name__ == "__main__":
    main()
