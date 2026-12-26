"""천 년 산삼의 대화창 얼굴.

실행: python3 tools/art/face_oldginseng.py [--preview 폴더]
결과: public/assets/face_oldginseng.png(72x72, 두 표정), sheets/faces_ginsengvale.json(표정 순서)
색과 장식은 den_ginsengvale.py의 몸 그림과 같다.
"""
from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np

from faces_boss import BL, DI, FI, IV, LE, PA, RED, RO, ROSE, ST, WHITE, XX, YY, Bust, Mask, area, curve, oval, put
from pix import INK, PAL

Pt = tuple[float, float]

GLOW = PAL["glow"][0]
ROOT = [DI[2], DI[3], DI[5], PA[3], GLOW]
ROOT_FAR = [DI[1], DI[2], DI[3], DI[4]]
WISP = [RO[2], RO[3], RO[4], RO[5]]
STRAW = [DI[1], DI[2], DI[4], DI[5]]
BERRY = [RED[0], RED[1], RED[2], RED[3]]
GREEN, GREEN_FAR = LE[1:], LE[:3]
MOODS = ("normal", "relief")


def polar(p: Pt, deg: float, r: float) -> Pt:
    """deg는 오른쪽이 0, 위가 90"""
    return p[0] + math.cos(math.radians(deg)) * r, p[1] - math.sin(math.radians(deg)) * r


def leaflet(b: Bust, p: Pt, deg: float, ln: float, w: float, far: bool, curl: float) -> None:
    """갈래 하나. 잎맥을 사이에 두고 빛을 받는 쪽과 등진 쪽이 갈린다"""
    ramp = GREEN_FAR if far else GREEN
    mid = polar(p, deg, ln * 0.5)
    tip = polar(mid, deg + curl, ln * 0.5)
    q = polar((0, 0), deg + 90, w)
    m = area((*p, 1), (mid[0] + q[0], mid[1] + q[1]), (*tip, 1), (mid[0] - q[0], mid[1] - q[1]))
    b.sep(m, LE[0])
    rib = curve([p, mid, tip])
    near = np.hypot(XX[..., None] - rib[:, 0], YY[..., None] - rib[:, 1]).argmin(-1)
    # 잎맥의 어느 쪽인가. 위나 왼쪽을 보는 쪽이 밝다
    side = (XX - rib[near, 0]) * q[0] + (YY - rib[near, 1]) * q[1]
    lit = side * (1 if q[0] * 0.5 + q[1] * 0.66 < 0 else -1) > 0
    b.fill(m, ramp[1])
    b.fill(m & lit, ramp[2])
    b.fill(m & (near < len(rib) * 0.22), ramp[0])
    if not far:
        b.line([polar(p, deg, ln * 0.2), mid, polar(mid, deg + curl, ln * 0.28)], ramp[3], m)
    else:
        b.line([polar(p, deg, ln * 0.2), mid, polar(mid, deg + curl, ln * 0.28)], ramp[0], m)


def palmate(b: Bust, p: Pt, deg: float, ln: float, far: bool = False, curl: float = 5, spread: float = 38) -> None:
    """다섯 갈래로 벌어지는 산삼 잎"""
    for i, k in ((-2, 0.62), (2, 0.62), (-1, 0.88), (1, 0.88), (0, 1)):
        leaflet(b, p, deg + i * spread, ln * k, ln * 0.2 * (0.8 + 0.2 * k), far, curl * i)


def berries(b: Bust, x: float, y: float, r: float) -> None:
    """붉은 열매 뭉치"""
    items = [(x + dx * r, y + dy * r) for dx, dy in ((0, -1.7), (-1.5, -0.9), (1.5, -0.9), (-1.7, 0.7), (1.7, 0.7), (-0.8, 1.7), (0.9, 1.7), (0, 0))]
    b.sep(np.any([oval(u, v, r, r) for u, v in items], axis=0), INK)
    for u, v in items:
        berry(b, u, v, r, RED[0])


def berry(b: Bust, x: float, y: float, r: float, edge: str = INK) -> None:
    b.form(oval(x, y, r, r), BERRY[1:], r, 0.04, edge, soft=1)
    b.px(FI[4], (round(x - r * 0.4), round(y - r * 0.4)))


def lock(b: Bust, pts: Sequence[Pt], r: Sequence[float], bias: float = 0.06) -> Mask:
    """잔뿌리 눈썹과 콧수염 한 가닥"""
    m = b.form(b.strand(pts, r), WISP, max(2, max(r)), bias, INK, soft=1)
    s = curve(pts)
    b.line([(x + 0.3, y + 0.9) for x, y in s[len(s) // 5: -len(s) // 5: 6]], WISP[0], m)
    return m


def fold(b: Bust, pts: Sequence[Pt], m: Mask, k: float = 0.7) -> None:
    """뿌리 마디의 주름. 명암에서 한 단계만 누른다"""
    b.step(b.strand(pts, [0.4, k, 0.4]), ROOT, -1, m)


def limb(b: Bust, pts: Sequence[Pt], r: Sequence[float], far: bool = False) -> Mask:
    ramp = ROOT_FAR if far else ROOT
    return b.form(b.strand(pts, r), ramp, max(r), 0.02, INK, soft=2)


def beard(b: Bust, x: float, y: float, sway: float) -> None:
    """가슴을 덮고 내려가는 잔뿌리 수염 한 덩이"""
    m = area((x - 15, y, 1), (x + 15, y, 1), (x + 17, y + 9), (x + 15 + sway, y + 24, 1), (x - 14 + sway, y + 24, 1), (x - 17, y + 9))
    b.form(m, WISP, 8, 0.02, INK)
    for i, dx in enumerate((-11, -6.4, -2, 3, 7.6, 11.6)):
        q = [(x + dx, y), (x + dx * 1.14, y + 9), (x + dx * 1.06 + sway, y + 25)]
        b.line(q, WISP[0], m)
        b.line([(u - 1.6, v + (3 if i % 2 else 0)) for u, v in q[:2]], WISP[3], m & (XX < x + 6))


def homi(b: Bust) -> None:
    """가슴 앞에 바짝 끌어안은 호미와 먼 손"""
    b.form(b.strand([(12, 78), (12, 65)], [2.2, 2.2]), [DI[1], DI[3], DI[4]], 3, 0.1, INK, soft=1)
    b.form(b.strand([(12, 65), (12.6, 60), (16.6, 57.6)], [1.3, 1.3, 1.3]), ST[1:4], 2, 0.1, INK, soft=1)
    blade = area((16, 52, 1), (20.6, 61.4, 1), (11, 60.6), (2, 67, 1), (5, 57.6))
    b.form(blade, ST[1:], 5, 0.04, INK, soft=1)
    b.line([(17.6, 56.6), (12, 58.6), (5, 63.6)], ST[1], blade)
    limb(b, [(24, 78), (18, 71)], [5, 4.6], True)
    for y, x in ((73.4, 9.4), (69.9, 8.4), (66.4, 9)):
        limb(b, [(16, y + 0.8), (12, y - 0.2), (x, y + 0.4)], [1.8, 1.8, 1.8], True)


def strap(b: Bust, m: Mask) -> None:
    """망태 끈"""
    k = b.form(b.strand([(56.6, 53), (55, 62), (49, 76)], [2.4] * 3), [DI[2], DI[4], DI[5]], 3, 0.1, INK, m, soft=1)
    b.fill(k & ((YY + XX * 0.5) % 4 < 1), DI[2])


def palm(b: Bust) -> None:
    """후련해서 가슴을 쓸어내리는 가까운 손"""
    limb(b, [(66, 78), (60, 70), (52, 67.6)], [6.4, 5.4, 4.4])
    for q in ([(48, 64), (42, 60.6), (38, 60.8)], [(47, 70), (41, 71), (37, 74)], [(46, 67), (39, 65.6), (34, 67)]):
        limb(b, q, [2.6, 2.2, 1])
    b.form(oval(49.4, 67.4, 5.4, 5), ROOT, 5, 0.06, soft=2)


def drop(b: Bust, x: int, y: int) -> None:
    b.grid(x, y, ["..K..", ".KbK.", ".KbbK", "KwbbK", "KbbcK", ".KKK."], {"K": INK, "b": BL[4], "w": WHITE, "c": BL[3]})


def face(mood: str) -> Bust:
    b = Bust()
    relief = mood == "relief"
    # 등에 멘 망태
    net = area((54, 58), (62, 51), (69, 54), (69.6, 74, 1), (50, 74, 1))
    b.form(net, STRAW, 8, -0.08)
    b.step(net & (((XX + YY) % 6 < 1.2) | ((XX - YY + 60) % 6 < 1.2)), STRAW, -1)

    # 산삼 잎. 뒤에서 앞으로
    top = (38, 14) if relief else (36, 14)
    if relief:  # 잎도 맥이 풀려 처진다
        rays = ((5, 0, 58, 13, True), (-3, 0, 112, 13, True), (5, 1, -14, 26, False), (-6, 1, 186, 25, False))
    else:
        rays = ((4, 0, 62, 13, True), (-4, 0, 118, 13, True), (6, 2, 4, 26, False), (-6, 2, 176, 26, False))
    for dx, dy, deg, ln, far in rays:
        palmate(b, (top[0] + dx, top[1] + dy), deg, ln, far, 5, 34)

    # 머리에서 가슴까지 한 뿌리
    head = area((36, 19), (47, 22), (54.6, 31), (55, 42), (54, 52), (61, 59), (64, 76, 1), (8, 76, 1), (11, 60), (17, 52), (15.6, 42), (16, 31), (24, 22))
    b.form(head, ROOT, 17, 0.0, INK)
    for q in ([(23, 26), (31, 28.4), (40, 26)], [(20, 30), (31, 32.6), (46, 29)], [(47, 48), (51, 47), (55, 48.4)], [(56, 70), (59, 68), (63, 69)]):
        fold(b, q, head, 0.9)
    strap(b, head)
    # 꼭지
    b.form(b.strand([(top[0], top[1] + 4), (top[0] - 0.6, 21), (36.4, 25)], [2.4, 2.4, 3.6]), GREEN, 3, 0.06, INK, soft=1)
    berries(b, top[0], top[1] - 2, 3)

    beard(b, 33, 54, 2 if relief else 0)
    leg = {"K": INK, "w": WHITE, "v": IV[2], "s": DI[5], "l": DI[4], "d": DI[3], "D": DI[2]}
    if relief:
        m = area((19, 51, 1), (32, 50), (46, 51, 1), (43, 59), (33, 63), (23, 60))
        b.sep(m, INK)
        b.fill(m, RED[0])
        b.form(oval(31, 62, 7, 4.6), [ROSE[1], ROSE[2]], 3, 0.1, clip=m)
        lock(b, [(27, 49), (18, 49), (10, 44)], [2.6, 3.4, 0.5])
        lock(b, [(32, 49), (44, 49), (54, 43)], [2.8, 3.8, 0.5])
    else:
        lock(b, [(27, 50), (17, 51.4), (9, 55)], [2.6, 3.2, 0.5])
        lock(b, [(32, 50), (45, 53), (52, 65)], [2.8, 4, 0.5])
    # 눈
    if relief:
        b.grid(37, 36, ["....KKKKK....", "..KKKKKKKKK..", ".KKK.....KKK.", "KK.........KK"], leg)
        b.grid(17, 36, ["...KKKK...", ".KKKKKKKK.", "KKK....KKK", "K........K"], leg)
        for x, y, r in ((47, 44, 3.6), (18.4, 43, 2.2)):
            b.fill(oval(x, y, r, 1.7), ROSE[2], head)
    else:  # 곁눈으로 살핀다. 눈동자가 왼쪽 끝에 몰리고 아래로 흰자가 드러난다
        b.grid(37, 34, ["ddddddddddddd.", "KKKKKKKKKKKKKK", "KKKKKwwwwwwwKK", "KKwKKwwwwwwvK.", "KKwKKwwwwwwvK.", "KKKKKwwwwwvvd.", "wKKKwwwwwvvd..", ".wwwwwvvvvd...", "..ddddddddd..."], leg)
        b.grid(17, 34, [".ddddddddd", "KKKKKKKKKK", "KKKKwwwwwK", "KwKKwwwww.", "KwKKwwwwv.", "KKKKwwwvv.", ".KKwwwvv..", "..wwwvvd..", "...dddd..."], leg)
    # 코
    nose = b.strand([(30.6, 40), (29, 44.4), (26, 47)], [2.6, 4.5, 5])
    b.form(nose, ROOT, 6, 0.1, INK, soft=2)
    b.fill(oval(23.6, 48, 2.4, 1.8), ROSE[2], nose)
    # 눈썹
    if relief:
        lock(b, [(27, 27.6), (18, 25.4), (9, 30), (5, 41)], [1.6, 3.2, 2.6, 0.5])
        lock(b, [(38, 27.6), (48, 25), (58, 30), (62, 43)], [1.6, 3.6, 3, 0.5])
        palm(b)
        limb(b, [(11, 66), (7.4, 69), (4, 69.4)], [1.5, 1.1, 0.4])
        fold(b, [(9, 71), (13, 69.4), (17, 70)], head, 0.9)
        # 눈꼬리에 맺힌 눈물
        drop(b, 51, 36)
        # 뽑혀 나오며 튄 흙덩이와 열매
        berry(b, 5, 53, 2.6)
        for x, y, r in ((66, 40, 2), (4, 63.4, 2.4)):
            b.form(oval(x, y, r, r * 0.9), DI[1:4], 2, 0.05, INK, soft=1)
    else:
        lock(b, [(27, 33), (18, 28.6), (9, 32), (6, 46)], [2, 3.4, 2.8, 0.5])
        lock(b, [(37, 31.4), (47, 26), (58, 30.4), (61, 48)], [1.8, 3.8, 3.2, 0.5])
        b.line([(39, 33), (44, 31.6), (50, 32)], DI[3], head)
        homi(b)
        b.grid(61, 23, ["...K..", "..KbK.", ".KbbK.", "KbwbcK", "KbbbcK", ".KccK.", "..KK.."], {"K": INK, "b": BL[4], "w": WHITE, "c": BL[3]})
    return b


def main() -> None:
    put("oldginseng", [(m, lambda m=m: face(m)) for m in MOODS], book="faces_ginsengvale")


if __name__ == "__main__":
    main()
