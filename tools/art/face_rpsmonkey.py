"""가위바위 원숭이의 대화창 얼굴.

실행: python3 tools/art/face_rpsmonkey.py [--preview 폴더]
결과: public/assets/face_rpsmonkey.png(72x72, normal·hare), sheets/faces_trickfair.json(표정 순서)
색과 장식은 몸 그림(den_trickfair.py의 왕)을 따른다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np

from faces_boss import BL, BR, DI, FI, FOX, HA, IV, PA, RED, ROSE, SK, TE, WHITE, XX, YY, Bust, Mask, area, curve, hues, oval, put
from pix import INK, PAL

Pt = Sequence[float]

GLOW = PAL["glow"][0]
HEAL = PAL["heal"]
FUR = [FOX[0], BR[1], BR[2], BR[3], FI[4]]
MASK = [RED[0], RED[1], RED[2], RED[3]]
MUZZLE = [RED[2], RED[3], SK[2], SK[3], GLOW]
VEST = [RED[0], RED[1], RED[2], RED[3]]
FELT = [HA[0], HA[1], HA[2], HA[3]]
LINEN = [IV[1], IV[2], IV[3], WHITE]
TIMBER = [DI[1], DI[3], DI[5], PA[3], GLOW]
NAIL = [RED[0], RED[1], RED[2], RED[3], SK[2]]
HAND = [SK[0], SK[1], SK[2], SK[3], GLOW]
# 색동 한 바퀴. (밝은 빛, 그늘)
DAN = [(RED[2], RED[1]), (FI[3], FOX[2]), (HEAL[1], HEAL[0]), (BL[3], BL[2]), (IV[3], IV[2])]
INNER = (XX > 0) & (XX < 71) & (YY > 0) & (YY < 72)  # 칸 가장자리에 외곽선이 설 자리를 남긴다

EYE = {"K": INK, "w": WHITE, "v": IV[2], "l": RED[3], "m": RED[2], "d": RED[0], "o": BR[1], "y": BR[2], "p": ROSE[2], "t": ROSE[1], "g": GLOW}
# 눈꺼풀을 내리깔고 곁눈질한다. 한쪽만 더 감아야 깐족댄다
TEASE = [
    "......KKKKKK....",
    "...KKKKKKKKKKK..",
    ".KKKmmmmmmmmKKKK",
    "KKmmmllllmmmmmK.",
    "KKKKKKKKKKKKKKK.",
    "KwKKKKKwwwwwwwK.",
    "KwKwwKKwwwwwwvK.",
    ".KKwwKKwwwwwvK..",
    ".KKKKKKwwwwvK...",
    "..KKKKwwvvKK....",
    "....KKKKKK......",
]
TEASE_FAR = [
    "...KKKKK...",
    ".KKKKKKKKK.",
    "KKwKKKKwwKK",
    "KwwKwwKKwwK",
    "KwKKwwKKwwK",
    "KwKKKKKKwwK",
    "KwwKKKKKwvK",
    ".KwKKKKwwvK",
    ".KwwwwwwvK.",
    "..KKwwvKK..",
    "....KKK....",
]
# 웃음기 없이 가만히 앞을 본다. 윗눈꺼풀이 반듯하고 눈동자에 빛이 크게 맺힌다
STILL = [
    "....KKKKKKK....",
    "..KKKKKKKKKKK..",
    ".KKwKKKKKwwwKK.",
    ".KwKKwwKKKwwwKK",
    "KwwKKwwKKKwwwwK",
    "KwwKKKKKKKwwwwK",
    "KwwKKKKKKKwwwvK",
    "KwwKKKooKKwwwvK",
    ".KwwKooyKwwwvK.",
    ".KvwwwwwwwwvvK.",
    "..KKvvvvvvvKK..",
    "....KKKKKKK....",
]
STILL_FAR = [
    "...KKKKK...",
    ".KKKKKKKKK.",
    ".KwKKKKKwKK",
    "KwKKwwKKwwK",
    "KwKKwwKKwwK",
    "KwKKKKKKwwK",
    "KwKKKKKKwvK",
    "KwKKooKKwvK",
    ".KwKoyKwvK.",
    ".KvwwwwvvK.",
    "..KKvvvKK..",
    "....KKK....",
]


class Face(Bust):
    def form(self, m: Mask, *args, **kw) -> Mask:
        return super().form(m & INNER, *args, **kw)

    def ink(self, m: Mask, c: str) -> Mask:
        """먹선을 두르고 한 빛으로 칠한다"""
        self.sep(m & INNER, INK)
        return self.fill(m & INNER, c)


def track(pts: Sequence[Pt]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """길을 따라 잰 거리, 길에서 옆으로 벗어난 폭, 길 앞뒤로 벗어난 거리"""
    s = curve(pts, n=30)
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(s, axis=0).T))])
    dx, dy = XX[..., None] - s[:, 0], YY[..., None] - s[:, 1]
    j = np.hypot(dx, dy).argmin(-1)
    g = np.gradient(s, axis=0)
    g /= np.maximum(np.hypot(g[:, 0], g[:, 1]), 1e-6)[:, None]
    ex, ey = np.take_along_axis(dx, j[..., None], -1)[..., 0], np.take_along_axis(dy, j[..., None], -1)[..., 0]
    return run[j], ex * g[j, 1] - ey * g[j, 0], ex * g[j, 0] + ey * g[j, 1]


def rainbow(b: Bust, pts: Sequence[Pt], w: float, step: float, clip: Mask, ph: float = 0) -> None:
    run, side, ahead = track(pts)
    m = (np.abs(side) <= w) & (np.abs(ahead) < 1.2) & clip & INNER
    b.sep(m, INK)
    k = np.floor((run + ph) / step).astype(int) % len(DAN)
    for i, (lit, dim) in enumerate(DAN):
        b.fill(m & (k == i), lit)
        b.fill(m & (k == i) & (side < -w * 0.3), dim)


def streamer(b: Bust, pts: Sequence[Pt], w: float, ph: float = 0) -> None:
    """상모의 긴 종이띠. 뒤집히는 자리마다 가늘어지고 뒷면은 어둡다"""
    run, side, ahead = track(pts)
    turn = (run + ph) / 11
    thin = w * (0.46 + 0.54 * np.abs(np.cos(turn)))
    m = (np.abs(side) <= thin) & (np.abs(ahead) < 1.2) & INNER
    b.sep(m, INK)
    back = np.cos(turn) < 0
    low = side < -thin * 0.3
    for on, c in ((~back & ~low, WHITE), (~back & low, IV[3]), (back & ~low, IV[2]), (back & low, IV[1])):
        b.fill(m & on, c)


# ---------------------------------------------------------------- 옷과 벙거지
def coat(b: Face, dy: float = 0) -> None:
    """붉은 더그레에 엇걸어 맨 두 띠. 깃 사이로 금빛 가슴털"""
    b.form(b.strand([(36, 48), (38, 74)], [15, 16]), FUR, 12, -0.16, INK)
    m = b.form(area((3, 78, 1), (7, 65 + dy), (18, 60 + dy), (34, 59 + dy), (52, 58 + dy), (64, 62 + dy), (69, 78, 1)), VEST, 11, 0.04, INK)
    chest = m & area((20, 56, 1), (50, 56, 1), (36, 76, 1), (32, 76, 1))
    b.form(chest, FUR[:4], 8, 0.08)
    for x, y in ((31, 65), (36, 64), (34, 69), (39, 67)):
        b.line([(x, y + dy), (x + 1, y + 3 + dy)], FUR[1], chest)
    for pts in ([(17, 57 + dy), (24, 65 + dy), (35, 77)], [(53, 57 + dy), (44, 66 + dy), (33, 77)]):
        run, side, _ = track(pts)
        c = (np.abs(side) <= 2.4) & m
        b.sep(c, INK)
        b.fill(c, WHITE)
        b.fill(c & (side < -0.8), IV[2])
    for pts, ramp in (([(6, 62 + dy), (16, 70 + dy), (26, 80)], BL[1:]), ([(66, 60 + dy), (54, 69 + dy), (40, 80)], TE)):
        run, side, _ = track(pts)
        c = (np.abs(side) <= 3.6) & m
        b.sep(c, INK)
        b.fill(c, ramp[2])
        b.fill(c & (side > 1.2), ramp[3])
        b.fill(c & (side < -1.6), ramp[1])


def hat(b: Face, cx: float, cy: float, rot: float, rx: float = 30, tall: float = 13) -> tuple[float, float]:
    """벙거지. (cx, cy)는 챙 가운데. 상모 끈이 매이는 자리를 돌려준다"""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def at(x: float, y: float, *k: int) -> tuple[float, ...]:
        return cx + c * x - s * y, cy + s * x + c * y, *k

    u, v = (XX - cx) * c + (YY - cy) * s, -(XX - cx) * s + (YY - cy) * c
    brim = b.form((u / rx) ** 2 + (v / 6) ** 2 <= 1, FELT[:3], 5, -0.02, INK)
    lip = (u / (rx - 1.4)) ** 2 + ((v + 0.6) / 4.8) ** 2 > 1
    b.fill(brim & lip & (v > 0.6), RED[2])
    b.fill(brim & lip & (v > 0.6) & (u > rx * 0.4), RED[1])
    b.fill(brim & lip & (v < 0) & (u < -6), FELT[3])
    k = tall / 13
    m = b.form(area(at(-17, 0.6, 1), at(-16, -7 * k), at(-9, -12.4 * k), at(2, -13.6 * k), at(12, -11 * k), at(17, -5 * k), at(17.4, 0.6, 1), at(0, 4)), FELT, 10, 0.04, INK)
    rainbow(b, [at(-19, -3), at(0, 0.6), at(19, -3)], 2.6, 5, m, 1)
    knob = at(1, -tall - 0.6)
    b.form(oval(*knob, 5, 2.8, rot), [BR[1], BR[2], BR[3], FI[4]], 3, 0.12, INK, soft=1)
    return knob


# ---------------------------------------------------------------- 머리
def ear(b: Face, x: float, y: float, r: float) -> None:
    m = b.form(oval(x, y, r, r * 1.12), FUR, r * 0.8, 0.04, INK)
    s = 1 if x > 36 else -1
    # 귓속을 콩팥 모양으로 파고 구멍을 어둡게 낸다. 동그라미 하나로 칠하면 귀마개로 보인다
    hole = oval(x + s * r * 0.08, y + r * 0.06, r * 0.56, r * 0.76, -8 * s) & ~oval(x - s * r * 0.62, y + r * 0.2, r * 0.42, r * 0.36)
    i = b.form(hole, [RED[1], RED[2], RED[3]], r * 0.6, -0.02, FUR[0], clip=m)
    b.fill(oval(x + s * r * 0.02, y + r * 0.22, r * 0.2, r * 0.3), RED[0], i)


def skull(b: Face, dx: float, dy: float) -> Mask:
    """금빛 털 속에 하트 모양으로 파인 붉은 얼굴"""
    def at(*pts: Pt) -> list[tuple[float, ...]]:
        return [(q[0] + dx, q[1] + dy, *q[2:]) for q in pts]

    # 볼털은 머리와 한 덩어리이고 끝만 삐친다. 가닥마다 먹선을 두르면 사자 갈기로 보인다
    b.form(area(*at(
        (9, 30), (13, 22), (26, 15), (42, 16), (53, 23), (58, 33), (59, 39), (64.6, 43, 1), (58.6, 45), (62, 52, 1), (54.6, 52), (55, 60, 1), (47, 57), (43, 64, 1), (36, 60), (24, 61),
        (13, 55), (8, 46), (3, 45, 1), (8, 39))), FUR, 13, 0.06, INK)
    # 결은 볼털이 삐친 쪽으로 눕는다
    for p in ([(49, 26), (54, 30), (56, 35)], [(52, 36), (55, 41), (60, 43)], [(49, 43), (53, 48), (58, 51)], [(46, 48), (49, 53), (53, 57)], [(41, 53), (42, 58)], [(53, 25), (57, 30)]):
        b.line(at(*p), FUR[1])
        b.line([(x - 1, y + 1) for x, y in at(*p)], FUR[4], (YY < 48 + dy) & (XX < 60))
    f = oval(20 + dx, 32 + dy, 10, 11) | oval(38 + dx, 32 + dy, 12, 11.4) | oval(26 + dx, 46 + dy, 20, 14)
    b.form(f, MASK, 14, 0.16, FUR[0])
    b.form(area(*at((27, 27), (30, 30), (29, 39), (24, 39), (25, 31))), MASK[1:], 4, 0.2, clip=f)
    return f


def muzzle(b: Face, dx: float, dy: float) -> Mask:
    m = b.form(oval(23 + dx, 49 + dy, 19.6, 12.4, -4), MUZZLE, 11, 0.02, RED[0])
    for x, k in ((14, 1), (22, -1)):
        x, y = round(x + dx), round(43 + dy)
        b.px(INK, (x, y), (x + 1, y), (x + k, y + 1), (x + k + 1, y + 1), (x, y - 1) if k < 0 else (x + 1, y - 1))
    return m


def brow(b: Face, pts: Sequence[Pt], w: float = 2.6) -> None:
    b.form(b.strand(pts, [w * 0.6, w, w * 0.8, 0.5]), FUR[1:], w, 0.12, INK, soft=1)


# ---------------------------------------------------------------- 소품과 손
def finger(b: Face, pts: Sequence[Pt], r: float) -> None:
    """탈의 나무 손가락. 끝에 붉은 칠"""
    m = b.form(b.strand(pts, [r, r * 0.9]), TIMBER, r, 0.08, INK, soft=2)
    run, _, _ = track(pts)
    n = float(np.hypot(*(np.array(pts[-1]) - np.array(pts[0]))))
    hues(b, m & (run > n - r * 0.9), TIMBER, NAIL)
    b.fill(m & (np.abs(run - n + r * 0.9) < 0.6), INK)
    b.fill(m & (np.abs(run - n * 0.42) < 0.6), DI[1])


def paw(b: Face, x: float, y: float, rot: float, thumb: int, flop: float = 0) -> None:
    """토끼 귀처럼 세운 맨손. (x, y)는 손목, flop은 손끝이 꺾인 정도, thumb은 엄지가 달린 쪽"""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def at(u: float, v: float) -> tuple[float, float]:
        return x + c * u - s * v, y + s * u + c * v

    lanes = [(-4.8, 17.6), (-1.6, 20.6), (1.6, 20.4), (4.8, 17)]
    path = [[at(u * 0.8, -4), at(u, -ln * 0.6), at(u * 1.12 + flop, -ln + abs(flop) * 0.6)] for u, ln in lanes]
    # 손가락마다 둥글게 부풀리면 통나무로 보인다. 손을 한 면으로 부풀리고 사이만 가른다
    m = np.zeros_like(INNER)
    for p in path:
        m |= b.strand(p, [2.3, 2.2, 1.9])
    b.form(m, HAND[1:], 7, 0.12, INK, soft=2)
    for i in range(3):
        cut = [((p[0] + q[0]) / 2, (p[1] + q[1]) / 2) for p, q in zip(path[i], path[i + 1])]
        end = (cut[2][0] * 1.1 - cut[1][0] * 0.1, cut[2][1] * 1.1 - cut[1][1] * 0.1)
        b.line([cut[1], cut[2]], SK[0], m)
        b.px(INK, (round(end[0]), round(end[1])))
    # 접어 붙인 엄지
    b.form(b.strand([at(5.4 * thumb, -3), at(2.6 * thumb, -7), at(-1 * thumb, -8.6)], [2.4, 2.1, 1.5]), HAND[1:], 2.4, 0.12, SK[0], soft=1)
    b.form(b.strand([at(-5, 0.6), at(0, -0.6), at(5, 0.6)], [3.4, 3.8, 3.4]), FUR, 3.4, 0.1, INK, soft=1)


def normal() -> Bust:
    b = Face()
    streamer(b, [(37, 4), (50, 2.6), (62, 7), (67, 16), (64, 28)], 2.6, 2)
    coat(b)
    ear(b, 8, 32, 6)
    skull(b, 0, 0)
    ear(b, 59, 32, 8)
    # 가위로 벌린 나무 손 탈
    finger(b, [(63, 70), (66.6, 45)], 3.8)
    finger(b, [(58, 71), (49.6, 48)], 3.8)
    # 밑동과 접은 손가락이 보여야 두 손가락이 한 손으로 읽힌다
    b.form(area((50, 78, 1), (50.6, 68), (55, 64.6), (64, 64), (69.4, 67), (70, 78, 1)), TIMBER, 7, 0.06, INK)
    b.form(b.strand([(69, 71), (60, 71.4), (53, 70)], [4, 3.6, 3]), TIMBER, 3.6, 0.1, INK, soft=1)
    b.grid(51, 68, ["rrrr", "rrrrr", "drrrr", ".ddd"], {"r": RED[2], "d": RED[1]})
    muz = muzzle(b, 0, 0)
    # 한쪽 입꼬리만 볼까지 올라간다
    b.line([(7, 49), (9, 52), (16, 54), (27, 54), (36, 51), (41, 45)], INK)
    b.line([(39, 43), (42, 44), (43, 47)], INK)
    b.line([(12, 55), (17, 56)], RED[3], muz)
    t = b.form(area((14, 54, 1), (24, 54.4, 1), (24.4, 60), (19.4, 64), (14.4, 60)), [ROSE[1], ROSE[2], GLOW], 4, 0.06, INK, soft=1)
    b.line([(19, 55), (19, 60)], ROSE[1], t)
    b.line([(13, 54), (25, 54)], INK)
    b.grid(12, 28, TEASE_FAR, EYE)
    b.grid(30, 28, TEASE, EYE)
    hat(b, 34, 15.4, -5, tall=11.4)
    # 눈썹은 챙 앞으로 치켜 올린다. 챙에 가리면 표정이 죽는다
    brow(b, [(26, 28), (20, 26), (14, 26), (10, 28.6)], 2.2)
    brow(b, [(29, 27.4), (35, 22.6), (43, 21), (50, 26)], 2.7)
    return b


def hare() -> Bust:
    b = Face()
    # 두 팔을 머리 뒤로 올려 손을 세웠다
    for pts in ([(62, 80), (67, 56), (57, 26)], [(6, 80), (4, 56), (14, 26)]):
        arm = b.form(b.strand(pts, [6, 5.4, 4.6]), FUR, 5.4, 0, INK)
        run, side, _ = track(pts)
        lane = np.floor((side + 6) / 3)
        b.step(arm & ((run + lane * 4.6) % 8 < 3) & (np.abs((side + 6) % 3 - 1) < 0.6), FUR, -1)
    paw(b, 14.6, 23, -7, 1)
    paw(b, 55, 23, 9, -1, 4)
    # 볼털과 팔 사이로 뒤가 비치면 흩어진 점이 된다
    b.fill(area((48, 74, 1), (50, 54, 1), (62, 54, 1), (62, 74, 1)), RED[0])
    coat(b, 4)
    ear(b, 8, 40, 5)
    skull(b, 1, 7)
    ear(b, 59, 39, 7)
    muz = muzzle(b, 1, 7)
    # 웃음기 없이 다문 입
    b.line([(17, 61), (22, 60), (28, 60), (34, 62)], INK, muz)
    b.line([(22, 64), (28, 64)], RED[3], muz)
    b.grid(13, 35, STILL_FAR, EYE)
    b.grid(31, 34, STILL, EYE)
    hat(b, 35, 25, 0, 27, 10)
    brow(b, [(27, 31.6), (22, 32.4), (16, 34), (12, 37)], 2)
    brow(b, [(31, 31), (38, 31), (45, 33), (50, 37)], 2.2)
    return b


def main() -> None:
    put("rpsmonkey", [("normal", normal), ("hare", hare)], book="faces_trickfair")


if __name__ == "__main__":
    main()
