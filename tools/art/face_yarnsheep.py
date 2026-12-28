"""실 뜨는 양의 대화창 얼굴.

실행: python3 tools/art/face_yarnsheep.py [--preview 폴더]
결과: public/assets/face_yarnsheep.png(72x72, normal·bare), sheets/faces_yarnyard.json(표정 순서)
색과 장식은 몸 그림(den_yarnyard.py의 왕)을 따른다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np

from faces_boss import BL, BR, DI, FI, HA, IV, LE, N, PA, RED, RO, ROSE, SK, ST, TE, WHITE, XX, YY, Bust, Mask, Ramp, area, curve, oval, put
from pix import INK, PAL

Pt = Sequence[float]
Clump = tuple[float, float, float, float, float, int]  # x, y, 반폭, 반높이, 기울기, 실 가닥 수

PU = PAL["purple"]
WOOL = [PA[1], PA[2], PA[3], IV[3], WHITE]
SEAM = DI[2]  # 털 덩이 사이의 그늘. 먹선으로 가르면 돌무더기로 보인다
FACE = [RO[2], RO[3], RO[4], RO[5], PA[2]]
SNOUT = [RO[5], PA[2], PA[3], IV[3], WHITE]
BARE = [ROSE[1], ROSE[2], SK[3], PAL["glow"][0]]
HORN = [DI[1], DI[2], DI[3], DI[4], DI[5]]
GILT = [BR[0], BR[1], BR[2], BR[3], FI[4]]
BAMBOO = [LE[2], LE[3], LE[4], PA[3]]
STRIPES: list[Ramp] = [
    [RED[1], RED[2], RED[3]], [BR[2], BR[3], FI[4]], [TE[1], TE[2], TE[3]],
    [IV[2], IV[3], WHITE], [BL[2], BL[3], BL[4]], [PU[2], PU[3], PU[4]],
]
INNER = (XX > 0) & (XX < 71) & (YY > 0) & (YY < 72)  # 칸 가장자리에 외곽선이 설 자리를 남긴다

EYE = {"K": INK, "w": WHITE, "v": IV[2], "f": RO[5], "m": PA[2], "d": RO[2], "t": ROSE[1], "n": DI[1], "p": ROSE[2], "g": BARE[3]}
# 눈꺼풀을 내리깔고 금테 너머로 웃는다
CALM = [
    "....ffffff....",
    "..ffmmmmmmff..",
    ".fmmmmmmmmmmf.",
    "fmmmmmmmmmmmmK",
    "KKKKKKKKKKKKKK",
    "KKwKwwKKKwwKKK",
    "KwwKwKKKKwwwK.",
    ".wwKKKKKKwwv..",
    "..wwKnnKwwv...",
    "...tttttttt...",
]
CALM_FAR = [
    "...ffff...",
    ".fmmmmmf..",
    "fmmmmmmmf.",
    "mmmmmmmmmK",
    "KKKKKKKKKK",
    "KwKwKKKwKK",
    "KwKKKKKwwK",
    ".wKKKKKwv.",
    "..wKnKwv..",
    "...tttt...",
]
# 휘둥그레 뜬 눈에 눈동자만 조그맣다
SHOCK = [
    "...KKKKKK...",
    ".KKwwwwwwKK.",
    ".KwwwwwwwwK.",
    "KwwwwwwwwwwK",
    "KwwKKKwwwwwK",
    "KwKwKKKwwwwK",
    "KwKKKKKwwwvK",
    "KwwKKKwwwwvK",
    ".KwwwwwwwvK.",
    ".KKvwwwvvKK.",
    "...KKKKKK...",
]
SHOCK_FAR = [
    "..KKKKK..",
    ".KwwwwwK.",
    "KwwwwwwwK",
    "KwwwwwwwK",
    "KwKKwwwwK",
    "KKwKKwwwK",
    "KKKKKwwvK",
    "KwKKwwwvK",
    ".KwwwwvK.",
    "..KKKKK..",
]
NOSE = [
    ".tpppppppppt.",
    "tpggpppppgppt",
    "KKKpppppppKKK",
    ".tKKpppppKKt.",
    "...ttpppt....",
    ".....KKK.....",
    "......K......",
]
NOSE_BARE = ["tpgppppt", "KKppppKK", ".tKppKt.", "...KK..."]


class Knit(Bust):
    def form(self, m: Mask, *args, **kw) -> Mask:
        return super().form(m & INNER, *args, **kw)


# ---------------------------------------------------------------- 털실
def frame(x: float, y: float, rx: float, ry: float, rot: float) -> tuple[np.ndarray, np.ndarray]:
    t = math.radians(rot)
    dx, dy = XX - x, YY - y
    return (dx * math.cos(t) + dy * math.sin(t)) / rx, (-dx * math.sin(t) + dy * math.cos(t)) / ry


def yarn(b: Bust, c: Clump, bias: float = 0, ply: float = 6) -> None:
    """굵은 실을 감은 덩이. 가닥이 덩이의 굽이를 따라 양 끝에서 모이고, 가닥마다 꼬임이 비스듬히 보인다"""
    x, y, rx, ry, rot, n = c
    m = oval(x, y, rx, ry, rot) & INNER
    b.form(m, WOOL, min(rx, ry), bias, SEAM, soft=2)
    u, v = frame(x, y, rx, ry, rot)
    k = np.sqrt(np.clip(1 - u**2, 0.03, 1))
    s = (v / k + 1) / 2 * n
    wide = 2 * ry * k / n
    off = (s - np.floor(s)) * wide
    inner = m & (np.floor(s) > 0) & (wide > 2.2)
    b.step(m & (off > wide * 0.72), WOOL, -1)
    b.step(m & (wide > 3.6) & ((u * rx * k + off * 0.8) % ply < 1) & (off > 1.4), WOOL, -1)
    b.step(m & (off >= 1) & (off < 1 + wide * 0.22), WOOL, 1)
    b.fill(inner & (off < 1), PA[0])


def fleece(b: Bust, clumps: Sequence[Clump], bias: float = 0.1) -> None:
    solid = np.zeros((N, N), bool)
    for x, y, rx, ry, rot, _ in clumps:
        solid |= oval(x, y, rx, ry, rot)
    b.sep(solid & INNER, INK)
    for c in clumps:
        # 더미 전체도 한 덩어리로 둥글다. 오른쪽 아래로 갈수록 어둡다
        yarn(b, c, bias - max(0, c[0] - 40) * 0.004 - max(0, c[1] - 30) * 0.003)


def run_of(pts: Sequence[Pt]) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """길을 따라 잰 거리, 길에서 벗어난 폭, 길 앞뒤로 벗어난 거리, 길의 방향"""
    s = curve(pts, n=30)
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(s, axis=0).T))])
    dx, dy = XX[..., None] - s[:, 0], YY[..., None] - s[:, 1]
    j = np.hypot(dx, dy).argmin(-1)
    g = np.gradient(s, axis=0)
    g /= np.maximum(np.hypot(g[:, 0], g[:, 1]), 1e-6)[:, None]
    ex, ey = np.take_along_axis(dx, j[..., None], -1)[..., 0], np.take_along_axis(dy, j[..., None], -1)[..., 0]
    return run[j], ex * g[j, 1] - ey * g[j, 0], ex * g[j, 0] + ey * g[j, 1], g[j, 0], g[j, 1]


def cord(b: Bust, pts: Sequence[Pt], w: float, ramp: Ramp = WOOL, pitch: float = 4, edge: str = INK) -> None:
    """꼬임이 보이는 털실 한 가닥"""
    m = b.form(b.strand(pts, [w, w]), ramp, w, 0.12, edge, soft=1)
    run, side, *_ = run_of(pts)
    b.step(m & ((run + side) % pitch < 1), ramp, -2)


def ribbon(b: Bust, pts: Sequence[Pt], w: float, start: float = 0, pitch: float = 9) -> Mask:
    """색동 목도리. 골지가 길이를 따라 흐르고 끝이 반듯하다"""
    run, side, ahead, gx, gy = run_of(pts)
    m = (np.abs(side) <= w) & (np.abs(ahead) < 1.2) & INNER
    b.sep(m, INK)
    r = np.clip(side / w, -1, 1)
    lum = -(gy * r * 0.55 - gx * r * 0.85)
    tone = np.where(lum > 0.36, 2, np.where(lum < -0.42, 0, 1))
    # 골은 코마다 어긋나는 짧은 그늘로 낸다. 줄로 그으면 판자로 보인다
    rib = (np.abs((side + w) % 4 - 2) < 0.5)
    tone = np.where(rib, np.maximum(tone - 1, 0), tone)
    k = np.floor((run + start) / pitch).astype(int) % len(STRIPES)
    for i, ramp in enumerate(STRIPES):
        for t, c in enumerate(ramp):
            b.fill(m & (k == i) & (tone == t), c)
    b.fill(m & (np.abs((run + start) % pitch) < 0.7), HA[1])
    return m


# ---------------------------------------------------------------- 머리의 장식
def horn(b: Bust, cx: float, cy: float, r: float, w: float, flip: int = 1) -> None:
    """둥글게 말린 뿔. 바퀴가 겹치는 자리에 먹선을 넣는다. flip=-1이면 왼쪽 뿔"""
    t = np.linspace(0, 1, 420)
    a = np.radians(158 - 470 * t)
    q = r * (1 - 0.8 * t)
    px, py, rr = cx + flip * np.cos(a) * q, cy - np.sin(a) * q * 0.96, w * (1 - 0.72 * t)
    dx, dy = XX[..., None] - px, YY[..., None] - py
    d = np.hypot(dx, dy) / rr
    j = d.argmin(-1)
    m = (d.min(-1) <= 1) & INNER
    b.sep(m, INK)
    nx, ny = (np.take_along_axis(e, j[..., None], -1)[..., 0] / rr[j] for e in (dx, dy))
    nz = np.sqrt(np.clip(1 - nx**2 - ny**2, 0, 1))
    lum = -0.5 * nx - 0.66 * ny + 0.56 * nz + 0.02
    tone = sum((lum > c).astype(int) for c in (-0.12, 0.24, 0.56, 0.86))
    at = t[j]
    # 마디. 끝으로 갈수록 촘촘하다
    f = (at**0.8 * 14 + 0.3) % 1
    tone = np.where(f < 0.16, tone - 2, np.where(f < 0.42, tone + 1, tone))
    tone = np.clip(tone, 0, 4)
    ring = (at > 0.2) & (at < 0.27)  # 첫 바퀴에 끼운 금테
    for i in range(5):
        b.fill(m & (tone == i), HORN[i])
        b.fill(m & (tone == i) & ring, GILT[i])
    gap = np.zeros_like(m)
    for ax in (0, 1):
        gap |= (np.abs(at - np.roll(at, 1, ax)) > 0.25) & np.roll(m, 1, ax)
    b.fill(m & gap, INK)


def hank(b: Bust, x: float, y: float, w: float, h: float, ramp: Ramp) -> None:
    """뿔에 건 실타래. (x, y)는 걸린 자리"""
    m = area((x - w * 0.5, y - 1), (x + w * 0.5, y - 1), (x + w, y + h * 0.5), (x + w * 0.86, y + h * 0.9), (x, y + h), (x - w * 0.86, y + h * 0.9), (x - w, y + h * 0.5))
    m = b.form(m, ramp, 5, 0.06, INK, soft=1)
    for k in (-0.55, 0.0, 0.55):
        ln = [(x + k * w * 0.6, y), (x + k * w * 1.1, y + h * 0.5), (x + k * w, y + h - 1)]
        b.line(ln, ramp[0], m)
        b.line([(p - 1, q) for p, q in ln], ramp[-1], m)
    tie = b.strand([(x - w, y + h * 0.36), (x, y + h * 0.42), (x + w, y + h * 0.36)], [1.5, 1.5, 1.5]) & m
    b.form(tie, WOOL[1:4], 1.5, 0.05, INK, clip=m, soft=1)


def ear(b: Bust, pts: Sequence[Pt], w: float) -> None:
    m = b.form(b.strand(pts, [w * 0.62, w, w * 0.4]), FACE, w, 0.04, INK, soft=1)
    q = [(x, y + w * 0.22) for x, y in curve(pts)[6:-5]]
    b.form(b.strand(q, [w * 0.4, w * 0.5, 0.6]), ROSE[1:], 2, 0.1, clip=m, soft=1)


def lens(b: Bust, x: float, y: float, w: float, h: float, tilt: float = 0) -> None:
    """반달 알. (x, y)는 윗선의 가운데, w는 반폭"""
    u, v = frame(x, y, 1, 1, tilt)
    m = (v > -0.5) & ((u / w) ** 2 + (v / h) ** 2 <= 1) & INNER
    b.sep(m, INK)
    b.fill(m, BR[2])
    g = (v > 0.6) & ((u / (w - 1.3)) ** 2 + (v / (h - 1.3)) ** 2 <= 1)
    b.fill(m & (v <= 0.6), BR[3])
    b.fill(m & ~g & (v > h * 0.55), BR[1])
    b.fill(g, ST[4])
    b.fill(g & (np.abs(u + v + w * 0.3) < 1), WHITE)
    b.fill(g & (u + v > w * 0.62), ST[3])


def needle(b: Bust, p: Pt, q: Pt, w: float = 2.2) -> None:
    """커다란 대나무 바늘. q가 뾰족한 끝"""
    ln = math.hypot(q[0] - p[0], q[1] - p[1])
    ux, uy = (q[0] - p[0]) / ln, (q[1] - p[1]) / ln
    m = b.form(b.strand([p, (p[0] + ux * ln * 0.84, p[1] + uy * ln * 0.84), q], [w, w, 0.6]), BAMBOO, w, 0.1, INK, soft=1)
    for k in (0.3, 0.62):
        x, y = p[0] + ux * ln * k, p[1] + uy * ln * k
        b.line([(x - uy * 3, y + ux * 3), (x + uy * 3, y - ux * 3)], LE[1], m)


def drop(b: Bust, x: int, y: int) -> None:
    b.grid(x, y, ["..K..", ".KcK.", ".KcK.", "KcwbK", "KcbbK", ".KKK."], {"K": INK, "c": BL[4], "w": WHITE, "b": BL[3]})


# ---------------------------------------------------------------- 표정
def normal() -> Bust:
    b = Knit()
    # 산더미 같은 털
    fleece(b, [
        (49, 8, 12, 7, -16, 3), (62, 13, 8.4, 10, -30, 3), (65, 30, 6, 10, 10, 3), (45, 52, 8, 7, 30, 2), (57, 47, 13, 12, 60, 4), (61, 60, 10, 13, -30, 4),
        (11, 67, 12, 11, 30, 3), (48, 68, 15, 12, 24, 4), (30, 64, 15, 11, -14, 4),
    ])
    cord(b, [(57, 9), (56, 4), (62, 3), (66, 8), (62, 12)], 1.5, edge=SEAM)
    horn(b, 12, 19, 9.4, 5.4, -1)
    ear(b, [(13, 35), (7, 37), (1, 41)], 3.6)
    ear(b, [(45, 35), (54, 37), (63, 41)], 5)
    head = area((12, 24), (17, 15), (31, 12), (44, 16), (49, 27), (47, 39), (39, 50), (28, 56), (16, 55), (10, 46), (10, 34))
    b.form(head, FACE, 14, 0.06, INK)
    b.fill(oval(41, 41, 4, 2.4), ROSE[1], head)
    b.fill(oval(40.6, 40.6, 3.4, 1.9), ROSE[2], head)
    # 길게 나온 밝은 주둥이
    b.form(b.strand([(24, 26), (22, 36), (21, 44)], [2.6, 5, 8]), SNOUT[1:], 7, 0.1, clip=head)
    muz = b.form(oval(20.6, 47, 13.4, 9.8, -8), SNOUT, 10, 0.1, RO[2])
    b.grid(13, 40, NOSE, EYE)
    b.line([(10, 48), (12, 50.6), (16, 51), (19, 48.6), (22, 51), (28, 51), (32, 46.6)], INK, muz)
    b.line([(31, 45), (33, 46), (33, 48)], RO[2])
    b.px(ROSE[1], (18, 52), (19, 52), (20, 52))
    b.grid(12, 25, CALM_FAR, EYE)
    b.grid(28, 25, CALM, EYE)
    # 콧등에 걸친 반달 금테
    b.line([(38, 37), (44, 35), (49, 33)], INK, head)
    b.line([(38, 36), (44, 34), (49, 32)], BR[3], head)
    lens(b, 14.4, 36, 5, 5.4)
    lens(b, 32.6, 36, 7, 6)
    b.line([(19, 36), (22, 33.6), (26, 36)], INK)
    b.line([(19, 35), (22, 32.6), (26, 35)], BR[3])
    horn(b, 52.6, 24.6, 13, 7.2)
    for c in ((43, 14, 8, 6.4, 40, 2), (17, 16, 8, 6, -34, 2), (31, 11, 12, 8, -8, 3), (27, 18, 7, 4, -12, 2)):
        yarn(b, c, 0.14, ply=5)
    hank(b, 6, 29, 4.6, 24, [BL[1], BL[2], BL[3], BL[4]])
    hank(b, 61, 36, 6.2, 28, RED)
    # 뜨다 만 목도리와 바늘 둘
    ribbon(b, [(28.6, 65), (28.6, 80)], 8, 1, 4)
    needle(b, (0, 75), (47, 55), 1.8)
    needle(b, (58, 75), (11, 57), 1.8)
    return b


def bare() -> Bust:
    """털이 다 풀려 목도리 하나에 파묻혔다"""
    b = Knit()
    b.form(area((6, 78, 1), (9, 64), (22, 58), (48, 58), (62, 64), (66, 78, 1)), BARE, 9, 0.04, INK)
    # 목덜미를 도는 바퀴. 없으면 턱과 목도리 사이로 뒤가 비친다
    back = ribbon(b, [(16, 54), (28, 53), (46, 53), (62, 53)], 8, 30)
    for ramp in STRIPES:
        b.step(back, ramp, -1)
    horn(b, 16, 22, 9.4, 5.4, -1)
    ear(b, [(20, 35), (12, 38.6), (6, 43)], 3.6)
    ear(b, [(46, 35), (55, 39), (64, 46)], 4.4)
    head = area((19, 26), (24, 18), (34, 15), (44, 18), (49, 27), (47, 38), (42, 48), (32, 54), (22, 52), (18, 44), (17, 34))
    b.form(head, FACE, 12, 0.08, INK)
    b.fill(oval(43, 40, 3.4, 2.2), ROSE[2], head)
    muz = b.form(oval(26, 45, 10.4, 7.6, -8), SNOUT, 8, 0.12, RO[2])
    b.grid(20, 40, NOSE_BARE, EYE)
    b.grid(18, 45, [".KK..KKK..", "KddKKdddKK", "KdttttttdK", "KKttKKttdK", "..KK..KKK."], EYE)
    b.grid(18, 22, SHOCK_FAR, EYE)
    b.grid(32, 21, SHOCK, EYE)
    # 미끄러져 비뚤어진 금테
    lens(b, 21, 34, 4, 4.6, 12)
    lens(b, 35.6, 37, 5.4, 5, 12)
    b.line([(25, 34.6), (28, 33.6), (30, 36)], BR[3])
    horn(b, 55, 21, 13.4, 7.2)
    yarn(b, (33, 16, 9, 5, -6, 2), 0.14, ply=5)
    cord(b, [(34, 12), (35, 6), (41, 3), (44, 7)], 1.4)
    # 안쪽이 치켜 올라간 눈썹
    for pts in ([(20, 20), (23, 19), (26, 16.6)], [(34, 16), (38, 17.4), (42, 19.6)]):
        b.fill(b.strand(pts, [0.8, 1.1, 1.1] if pts[0][0] < 30 else [1.1, 1.1, 0.8]), HA[0])
    ribbon(b, [(70, 62), (54, 71), (32, 73), (6, 64)], 6.4, 14)
    ribbon(b, [(66, 50), (52, 60.4), (32, 63), (8, 53)], 6.4, 3)
    drop(b, 2, 4)
    b.grid(25, 2, [".K.", "KcK", "KwK", "KbK", ".K."], {"K": INK, "c": BL[4], "w": WHITE, "b": BL[3]})
    return b


def main() -> None:
    put("yarnsheep", [("normal", normal), ("bare", bare)], book="faces_yarnyard")


if __name__ == "__main__":
    main()
