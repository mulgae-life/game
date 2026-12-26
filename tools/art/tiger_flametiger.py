"""호랑이 삼 형제 가운데 불타는 호랑이. 백 일 치 마늘을 하루에 다 먹고 몸에 불이 났다.

실행: python3 tools/art/tiger_flametiger.py
결과: public/assets/boss_flametiger.png/json(176x144, 6x3칸). charm()은 노리개 24x24를 돌려준다.
줄: 0 불이 약하다, 1 불길이 커졌다, 2 불이 다 꺼졌다(세 칸). 왼쪽을 본다. 발바닥 외곽선은 y=141.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace
from typing import Sequence

import numpy as np

from boss_kit import Big, polar
from mob_kit import WHITE, Pt, Ramp, spline
from pix import INK, PAL, Cv, off_palette, rgba, save, sheet

P = PAL
W, H = 176, 144
DX, DY = 6, 16  # 아래 자세의 좌표는 160x128 칸에서 잡았다. 불길이 닿을 자리만큼 옮긴다
FLOOR = H - 3  # 발바닥 외곽선
NAMES = ["idle", "breathe", "ready", "strike", "cast", "hurt"]
FIRE, FOX, LAC, HAIR, IV, PA, ROSE, RED, BRASS, ROCK = (
    P[k] for k in ("fire", "fox", "lacquer", "hair", "ivory", "paper", "rose", "red", "brass", "rock")
)
Tongue = tuple[list[Pt], float]


@dataclass(frozen=True)
class Heat:
    """불의 세기에 따라 바뀌는 것"""

    fur: Ramp
    far: Ramp
    pale: Ramp  # 주둥이와 볼
    char: str  # 줄무늬의 숯
    ember: Ramp  # 줄무늬 속불. 바깥에서 안으로
    glow: float  # 속불 굵기
    flame: Ramp  # 불길. 바깥에서 안으로
    reach: float  # 갈기 길이
    paw: Ramp
    belly: Ramp
    line: str  # 겹친 살의 경계


LOW = Heat(
    fur=[FOX[0], FOX[0], FOX[1], FOX[2], FOX[3]], far=[LAC[0], LAC[1], FOX[0], FOX[0]],
    pale=[PA[0], PA[2], PA[3], IV[3]], char=HAIR[0], ember=[FIRE[1], FIRE[2]], glow=0.27,
    flame=[FIRE[1], FIRE[2], FIRE[3], FIRE[4]], reach=1.0, paw=[FOX[0], FOX[1], FOX[2], FOX[3]],
    belly=[PA[0], PA[2], PA[3]], line=FOX[0],
)
HIGH = Heat(
    fur=[LAC[0], LAC[0], LAC[1], LAC[2], LAC[3]], far=[HAIR[0], LAC[0], LAC[1], LAC[2]],
    pale=[PA[0], PA[1], PA[2], PA[3]], char=INK, ember=[FIRE[1], FIRE[2], FIRE[4]], glow=0.4,
    flame=[FIRE[1], FIRE[2], FIRE[3], FIRE[4]], reach=1.9, paw=[INK, HAIR[0], HAIR[1], HAIR[2]],
    belly=[FIRE[0], FIRE[1], FIRE[2]], line=INK,
)
# 불이 꺼져 빛깔이 바랬다
OUT = Heat(
    fur=[LAC[0], FOX[0], LAC[3], LAC[4], P["dirt"][4]], far=[HAIR[0], LAC[0], LAC[1], FOX[0]],
    pale=[ROCK[3], ROCK[4], IV[2], PA[3]], char=HAIR[0], ember=[], glow=0,
    flame=[], reach=0, paw=[ROCK[0], ROCK[1], ROCK[2], ROCK[3]], belly=[PA[0], PA[1], PA[2]], line=LAC[0],
)


@dataclass(frozen=True)
class Leg:
    pts: tuple[tuple[float, float, float], ...]  # 어깨에서 발목까지 (x, y, 굵기)
    paw: Pt
    claw: float | None = None  # 앞발을 편 방향. None이면 땅을 딛는다


@dataclass(frozen=True)
class Tiger:
    head: Pt
    spine: tuple[tuple[float, float, float], ...]
    nf: Leg
    ff: Leg
    nh: Leg
    fh: Leg
    haunch: tuple[float, float, float]
    tail: tuple[tuple[float, float, float], ...]
    tilt: float = 0
    eyes: str = "glare"
    mouth: str = "hold"
    ears: float = 0  # 귀가 뒤로 눕는 정도
    wind: float = 0  # 불길이 눕는 각도. 양수면 오른쪽
    fan: float = 1.0  # 불길의 크기
    sway: int = 0  # 불길의 흔들림
    belly: bool = False  # 몸을 펴서 배가 보인다


# ================================================================ 불길
def tongue(x: float, y: float, deg: float, ln: float, w: float, curl: float) -> Tongue:
    """불의 혀 하나. 나아가는 방향이 S자로 굽는다"""
    pts, n = [(x, y)], 10
    for i in range(n):
        s = (i + 0.5) / n
        x, y = polar((x, y), deg + curl * math.sin(math.pi * 1.7 * s), ln / n)
        pts.append((x, y))
    return pts, w


def plug(m: np.ndarray, size: int) -> np.ndarray:
    """불길 사이에 갇힌 작은 구멍을 메운다. 두면 뒤의 외곽선만 비쳐 검은 얼룩이 된다"""
    out, seen = m.copy(), m.copy()
    for y, x in zip(*np.nonzero(~m)):
        if seen[y, x]:
            continue
        seen[y, x] = True
        hole = [(y, x)]
        for cy, cx in hole:
            for ny, nx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                if 0 <= ny < m.shape[0] and 0 <= nx < m.shape[1] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    hole.append((ny, nx))
        if len(hole) <= size:
            out[tuple(np.array(hole).T)] = True
    return out


def blaze(a: Big, tongues: Sequence[Tongue], ramp: Ramp, sep: str | None = INK) -> np.ndarray:
    """불의 혀를 한 덩어리로 묶는다. 안쪽 층일수록 짧고 가늘고 밝다"""
    whole = np.zeros((a.h, a.w), bool)
    for k, c in enumerate(ramp):
        reach, thick = (1, 0.82, 0.62, 0.4)[k], (1, 0.7, 0.44, 0.24)[k]
        m = np.zeros((a.h, a.w), bool)
        for t, w in tongues:
            pts = spline([a.at(*p) for p in t], 6)
            for (x, y), u in zip(pts, np.linspace(0, 1 / reach, len(pts))):
                if u > 1:
                    break
                r = max(0.6, w * thick * (1 - u) ** 0.62 * (0.72 + 0.4 * math.sin(math.pi * min(1, u * 1.7))))
                x0, x1, y0, y1 = max(0, int(x - r)), int(x + r) + 2, max(0, int(y - r)), min(FLOOR, int(y + r) + 2)
                m[y0:y1, x0:x1] |= np.hypot(a.xx[y0:y1, x0:x1] - x, a.yy[y0:y1, x0:x1] - y) <= r
        if k == 0:
            m = whole = plug(m, 60)
            a._sep(m, sep, True)
        a._put(m, np.zeros(m.shape, int), [c])
    return whole


def smoke(a: Big, x: float, y: float, r: float) -> None:
    """피어오르는 연기 뭉치"""
    for dx, dy, k in ((-0.7, 0.3, 0.7), (0.8, 0.25, 0.75), (0.1, -0.45, 0.85), (0, 0.35, 0.8)):
        a.ell(x + dx * r, y + dy * r, r * k, r * k, [ROCK[3], ROCK[4], IV[2], IV[3]], bias=0.05)


def spark(a: Cv, x: int, y: int, big: bool, ramp: Ramp) -> None:
    if big:
        a.grid(x - 1, y - 2, [".o.", "oyo", "oyo", ".o."], {"o": ramp[1], "y": ramp[2]})
    else:
        a.px(x, y, ramp[2])
        a.px(x, y + 1, ramp[1])


# ================================================================ 몸
def stripe(a: Big, pts: Sequence[Pt], w: float, m: np.ndarray, h: Heat, lit: bool = True) -> None:
    """숯이 된 줄무늬. 가운데가 갈라져 속불이 비친다"""
    zero = np.zeros(m.shape, int)
    a._put(a.wedge(pts, w, 0.5) & m, zero, [h.char])
    if not lit:
        return
    s = spline(pts, 12)
    lo, hi = int(len(s) * 0.14), int(len(s) * (0.6 if h is LOW else 0.78))
    cut = [tuple(s[i]) for i in np.linspace(lo, hi, 4).astype(int)]
    for i, c in enumerate(h.ember):
        g = w * h.glow * (1 - i * 0.4)
        a._put(a.wedge(cut[: 4 - i], g, 0.2) & m, zero, [c])


def paw(a: Big, x: float, y: float, h: Heat, far: bool) -> None:
    """두툼한 발. y는 발바닥"""
    r = h.paw[:3] if far else h.paw
    k = 0.86 if far else 1
    floor = a.yy < FLOOR
    a.ell(x + 1.5, y - 5 * k, 9.5 * k, 6.2 * k, r, sep=INK, full=True, clip=floor, bias=0.05)
    for dx in (4.5, -1.8, -8):
        a.ell(x + dx * k, y - 2.8 * k, 3.9 * k, 3.6 * k, r, sep=h.paw[0], full=True, clip=floor, bias=0.12)
    for dx in (2.6, -3.6, -9.8):
        cx, cy = a.ip(x + dx * k, y - 1.6)
        a.cv.dots([(cx, cy), (cx - 1, cy), (cx - 1, cy + 1)], IV[2] if far else WHITE)


def swipe(a: Big, x: float, y: float, deg: float, h: Heat) -> None:
    """할퀴는 앞발. 발톱을 모두 세운다"""
    for t in (-54, -18, 18, 54):
        b = polar((x, y), deg + t, 9)
        a.limb([b, polar(b, deg + t * 0.6, 5), polar(b, deg + t * 0.2 - 14, 9.5)], [2.3, 1.7, 0.5], [IV[1], IV[2], IV[3], WHITE], sep=INK, full=True, bias=0.2)
    for t in (-54, -18, 18, 54):
        a.ell(*polar((x, y), deg + t, 7.6), 4.4, 4.4, h.paw, sep=INK, full=True, bias=0.1)
    a.ell(x, y, 8.4, 8, h.paw, bias=0.05)


def leg(a: Big, g: Leg, h: Heat, far: bool, d: Tiger, tucked: bool = False) -> None:
    """tucked면 발목 뒤쪽이 뒤이어 그릴 엉덩이에 가린다"""
    ramp = h.far if far else h.fur
    m = a.limb([p[:2] for p in g.pts], [p[2] for p in g.pts], ramp, sep=INK, full=True, bias=-0.05, clip=a.yy < FLOOR)
    if not far:
        rim(a, m, h)
    s = spline(g.pts, 20)
    for q, side in ((0.34, 1), (0.56, -1), (0.78, 1)):
        i = int(q * (len(s) - 1))
        (x, y, r), (x2, y2, _) = s[i], s[min(len(s) - 1, i + 4)]
        n = math.hypot(x2 - x, y2 - y) or 1
        nx, ny = -(y2 - y) / n * side, (x2 - x) / n * side
        stripe(a, [(x + nx * (r + 1), y + ny * (r + 1)), (x + nx * r * 0.3, y + ny * r * 0.3 + 1.4), (x - nx * r * 0.45, y - ny * r * 0.45 + 1)], 1.5 if far else 2.4 + r * 0.07, m, h, not far)
    # 발목의 불길. 발보다 먼저 그려 발등에서 솟게 한다
    x, y = g.paw
    k = d.fan * (0.85 if far else 1) * (1 if h is LOW else 1.4)
    sw = d.sway * 6
    if g.claw is None:
        ts = [tongue(x + dx, y - 6, 90 + lean - d.wind * 0.6 + sw, ln * k, w, c) for dx, lean, ln, w, c in ((-6, 34, 9, 3.6, 30), (1, 6, 12, 4, -30), (8, -26, 16, 4.6, 34))[: 2 if tucked else 3]]
    else:
        bx, by = polar((x, y), g.claw + 180, 6)
        ts = [tongue(*polar((bx, by), g.claw + 90, o), g.claw + 180 + lean + sw, ln * k, 5, c) for o, lean, ln, c in ((6, -44, 15, 26), (0, -14, 21, -26), (-6, 8, 12, 20))]
    if d.fan > 0.25:
        blaze(a, ts, h.flame[:3] if far else h.flame)
    if g.claw is None:
        paw(a, x, y, h, far)
    else:
        swipe(a, x, y, g.claw, h)


def on_spine(d: Tiger, u: float, v: float) -> tuple[float, float, float]:
    """등뼈를 따라가는 자리. u 0(목)~1(엉덩이), v -1(등)~1(배). 셋째는 등을 뚫고 나가는 방향"""
    s = spline(d.spine, 40)
    i = min(len(s) - 1, max(0, round(u * (len(s) - 1))))
    p, q = s[max(0, i - 8)], s[min(len(s) - 1, i + 8)]
    n = math.hypot(q[0] - p[0], q[1] - p[1])
    tx, ty = (q[0] - p[0]) / n, (q[1] - p[1]) / n
    x, y, r = s[i]
    return x - ty * v * r, y + tx * v * r, math.degrees(math.atan2(tx, ty))


def rim(a: Big, m: np.ndarray, h: Heat) -> None:
    """제 불길이 등과 어깨 위쪽을 비춘다. 어두운 몸의 윤곽을 살린다"""
    if h is HIGH:
        up = np.zeros_like(m)
        up[2:] = m[:-2]
        a._put(m & ~up, np.zeros(m.shape, int), [LAC[4]])


def trunk(a: Big, d: Tiger, h: Heat) -> None:
    m = a.limb([p[:2] for p in d.spine], [p[2] for p in d.spine], h.fur, sep=INK, full=True, bias=-0.06)
    rim(a, m, h)
    if d.belly:
        under = [on_spine(d, u, 0.98)[:2] for u in (0.15, 0.4, 0.65, 0.85)]
        a.limb(under, [6, 5.5, 4.5, 3], h.belly, clip=m, bias=-0.1)
    for i, u in enumerate((0.36, 0.5, 0.64, 0.78, 0.92)):
        if h is HIGH and i < (1 if d.belly else 2 if d.fan >= 1 else 3):
            continue  # 갈기와 등불 사이로 토막만 비친다
        x0, y0, _ = on_spine(d, u, -1.05)
        x1, y1, _ = on_spine(d, u - 0.05, -0.4)
        x2, y2, _ = on_spine(d, u + 0.01, 0.3 if i % 2 else 0)
        stripe(a, [(x0, y0), (x1, y1), (x2, y2)], 3.6 if i % 2 else 3, m, h)
    for u in (0.42, 0.58):
        x0, y0, _ = on_spine(d, u + 0.05, 1.0)
        x1, y1, _ = on_spine(d, u + 0.01, 0.45)
        stripe(a, [(x0, y0), ((x0 + x1) / 2 + 1, (y0 + y1) / 2), (x1, y1)], 3, m, h)


def rump(a: Big, d: Tiger, h: Heat) -> None:
    """무릎으로 갈수록 가늘어지는 넓적다리"""
    x, y, r = d.haunch
    kx, ky, _ = d.nh.pts[1]
    q = [(x, y, r), ((x * 1.1 + kx) / 2.1, (y * 1.1 + ky) / 2.1, r * 0.84), (kx + 2, ky - 2, r * 0.58)]
    m = a.limb([p[:2] for p in q], [p[2] for p in q], h.fur, sep=h.line, full=True, bias=-0.02)
    rim(a, m, h)
    for t, ln, w in ((84, 0.7, 3.6), (52, 0.95, 4), (18, 0.95, 4), (-16, 0.85, 3.6), (-48, 0.7, 3)):
        c, s = math.cos(math.radians(t)), math.sin(math.radians(t))
        p0 = (x + c * r * 1.05, y - s * r * 1.05)
        p1 = (x + c * r * 0.6 - s * 2.5, y - s * r * 0.6 - c * 2.5)
        p2 = (x + c * r * 0.1 - 2, y - s * r * 0.1 + 2)
        stripe(a, [p0, p1, (p1[0] + (p2[0] - p1[0]) * ln, p1[1] + (p2[1] - p1[1]) * ln)], w, m, h)
    for k in (0.62, 0.86):
        px, py = x + (kx - x) * k - r * (1 - k * 0.45), y + (ky - y) * k - r * 0.25
        stripe(a, [(px - 2, py - 1), (px + 4, py + 1.5), (px + 8, py + 4)], 3, m, h)


def tail(a: Big, d: Tiger, h: Heat) -> None:
    pts = [p[:2] for p in d.tail]
    m = a.limb(pts, [p[2] for p in d.tail], h.fur, sep=INK, full=True)
    s = spline(d.tail, 20)
    for q in (0.24, 0.46, 0.68, 0.88):
        i = int(q * (len(s) - 1))
        (x, y, r), (x2, y2, _) = s[i], s[min(len(s) - 1, i + 3)]
        n = math.hypot(x2 - x, y2 - y) or 1
        nx, ny = -(y2 - y) / n * (r + 1), (x2 - x) / n * (r + 1)
        a._put(a.wedge([(x + nx, y + ny), (x - nx, y - ny)], 1.6, 1.4) & m, np.zeros(m.shape, int), [h.char])
        if h is HIGH:
            a._put(a.wedge([(x + nx, y + ny), (x - nx, y - ny)], 0.4, 0.4) & m, np.zeros(m.shape, int), [FIRE[2]])
    x, y = s[-8][:2]
    k = (1 if h is LOW else 1.5) * d.fan
    if d.fan > 0.25:
        to = 90 - d.wind + d.sway * 5
        blaze(a, [
            tongue(x - 1, y, to + 40, 13 * k, 4.6 * k**0.5, -46), tongue(x + 1, y + 1, to - 24, 20 * k, 5.4 * k**0.5, 40),
            tongue(x, y + 2, to + 6, 32 * k, 8.4 * k**0.7, 34),
        ], h.flame)


def ruff(d: Tiger, h: Heat) -> list[Tongue]:
    """머리를 두른 불갈기. 뒤로 갈수록 길다"""
    x, y = d.head
    k = h.reach * d.fan
    out = []
    items = ((206, 7), (178, 10), (152, 12), (128, 14), (104, 18), (80, 23), (56, 27), (32, 27), (8, 23), (-16, 17), (-38, 11))
    for i, (t, ln) in enumerate(items):
        t = t - d.tilt
        r = polar((0, 0), t, 1)
        root = (x + 2 + r[0] * 20, y + r[1] * 16)
        # 불은 위로 솟으므로 옆과 아래의 혀도 위로 휜다
        to = t + (90 - t) * 0.36 - d.wind
        ln = ln * (1 + 0.26 * math.sin(i * 2.4 + d.sway * 1.9)) * k
        ln = min(ln, root[1] - 16)  # 칸 위로 넘지 않게
        out.append(tongue(*root, to, 8 + ln, (7 if h is LOW else 9) * min(1, 0.5 + d.fan / 2), (30 if t > 100 else -30) * (1 if i % 3 else 0.5) + d.sway * 5))
    return out


def ridge(d: Tiger, h: Heat) -> list[Tongue]:
    """등줄기의 불길"""
    out = []
    n = 4 if h is LOW else 7
    for i in range(n):
        u = 0.3 + 0.66 * i / (n - 1)
        x, y, deg = on_spine(d, u, -0.8)
        ln = (9 + 3 * math.sin(i * 2.1 + d.sway * 1.7)) if h is LOW else (31 - 14 * abs(u - 0.3) + 8 * math.sin(i * 2.4 + d.sway * 1.7))
        out.append(tongue(x, y, 90 + (deg - 90) * 0.4 - 14 - d.wind, ln * d.fan + 4, 4 if h is LOW else 8, -30 if i % 3 else -14))
    return out


# ================================================================ 마늘
BULB = [
    "....g....", "...gG....", "...wG....", "..wwwv...", ".wwpwvv..", "wwwpwpvv.", "wwpwwpvvv", "wwpwwpvvv", "wwpwwpvvv", ".wwpwpvv.", "..wwvvv..", "...rrr...",
]
BULB_C = {"g": P["leaf"][2], "G": P["leaf"][3], "w": IV[3], "p": P["purple"][3], "v": IV[2], "r": PA[0]}


def garlic(a: Big, x: float, y: float) -> None:
    """마늘 한 통. x, y는 꼭지"""
    bx, by = a.ip(x - 4, y)
    m = np.zeros((a.h, a.w), bool)
    for j, row in enumerate(BULB):
        for i, ch in enumerate(row):
            if ch != "." and 0 <= by + j < a.h and 0 <= bx + i < a.w:
                m[by + j, bx + i] = True
    a._sep(m, INK, True)
    a.cv.grid(bx, by, BULB, BULB_C)


def necklace(a: Big, d: Tiger, h: Heat) -> None:
    """목에 두른 마늘 한 접. 먹다 남은 몇 통이 달랑거린다"""
    x, y = d.head
    sw = d.sway * 0.8 + d.wind * 0.05
    pts = [(x + 26, y + 2), (x + 30, y + 12), (x + 25, y + 22), (x + 13, y + 27), (x, y + 27)]
    m = a.limb(pts, [2.1] * 5, [PA[0], PA[1], PA[2]], sep=INK, full=True)
    s = spline(pts, 12)
    for i in range(3, len(s) - 2, 5):
        a._put(a.wedge([(s[i][0] - 1.5, s[i][1] - 1.5), (s[i][0] + 1.5, s[i][1] + 1.5)], 0.4, 0.4) & m, np.zeros(m.shape, int), [PA[0]])
    for px, py in ((x + 7, y + 26), (x + 30, y + 13), (x + 20, y + 23)):
        if py + len(BULB) < FLOOR - 4:
            garlic(a, px + sw, py)


# ================================================================ 머리
# 옛 민화의 호랑이처럼 동그란 눈에 눈동자가 가운데로 몰렸다. (가까운 눈, 먼 눈)
EYES = {
    "glare": (
        ["..........kkk", ".......kkkkkk", "....kkkkkkkk.", ".kkkkkkkkkyk.", "kkkkwwkkyyyyk", "kkykwkkkyyyyk", ".kyykkkkyyyok", ".kyyykkyyyyok", "..kyyyyyyyok.", "...kooooook..", "....kkkkkk..."],
        ["kk......", "kkkk....", "kkkkkkk.", "kykkkkkk", "kwwkkykk", "kwkkkyyk", "kkkkkyyk", "kykkyyok", ".kyyyok.", "..kkkk.."],
    ),
    # 속까지 달아올라 눈동자가 바늘만 해졌다
    "blaze": (
        ["..........kkk", ".......kkkkkk", "....kkkkkkkk.", ".kkkkkkkkfok.", "kkkkfffffffok", "kkofffkkfffok", ".koffwkkffrok", ".kofffkkffrok", "..koffffforr.", "...krooorrk..", "....kkkkkk..."],
        ["kk......", "kkkk....", "kkkkkkk.", "kfkkkkkk", "kffffokk", "kfkkffok", "kfkkffrk", "kofffork", ".kooork.", "..kkkk.."],
    ),
    "shut": (
        ["............", "kkk.........", "kkkkkk......", "...kkkkkkk..", ".....kkkkkk.", "...kkkkkkk..", "kkkkkk......", "kkk.....tt..", "........tlt.", "........ttt."],
        ["........", ".....kkk", "...kkkkk", ".kkkkk..", "kkkk....", ".kkkkk..", "...kkkkk", ".....kkk"],
    ),
    # 눈썹이 처지고 눈길을 딴 데로 돌린다
    "sheepish": (
        ["kkkk.........", "kkkkkkk......", "...kkkkkkk...", ".......kkkkk.", "...kkkkkkk...", ".kkkkkkkkkkk.", "kkyyyyykwkykk", "kyyyyyykkkyyk", ".kyyyyykkkok.", "..koyyyyook..", "...kkkkkkk..."],
        ["......kk", "....kkkk", ".kkkkk..", "kkk.....", "..kkkk..", ".kkkkkk.", "kkykwkkk", "kyykkkyk", ".kyyyok.", "..kkkk.."],
    ),
    "sigh": (
        ["kkkk.........", "kkkkkkk......", "...kkkkkkk...", ".......kkkkk.", ".............", ".............", "kk.........kk", ".kkk.....kkk.", "..kkkkkkkkk..", "....kkkkk....", "............."],
        ["......kk", "....kkkk", ".kkkkk..", "kkk.....", "........", "........", "kk....kk", ".kkkkkk.", "..kkkk..", "........"],
    ),
}
EYE_C = {"k": INK, "y": BRASS[3], "o": BRASS[2], "w": WHITE, "t": P["blue"][3], "l": P["blue"][4], "f": FIRE[4], "r": FIRE[1]}
MOUTH = {
    # 다문 이 사이로 뱃속의 불빛이 샌다
    "hold": [
        "...........k............", "kk........kkk........kk.", "kkkk...kkkkkkkkk...kkkk.", ".kkkkkkkkkkkkkkkkkkkkk..", "..kwwkoooooooooookwwk...", "..kwwkyyyyyyyyyyykwwk...",
        "..kwwkkokoookokkkkwwk...", "...kwk.kkkkkkkkk.kwk....", "....k.............k.....",
    ],
    "roar": [
        "...........k............", "..kkkkkkkkkkkkkkkkkkk...", ".kkwwkwwkwwkwwkwwkwwkk..", ".krwwkkkrkkrkkrkkkwwrk..", ".krwwkrrrrrrrrrrrkwwrk..", ".krrwkrooooooooorkwrrk..", ".krrkrooyyyyyyyoorkrrk..",
        ".krrroyyyyyyyyyyyorrrk..", "..krrooyyffffyyyoorrk...", "..krkwkooyyyyyookwkrk...", "...kkwwkrooooorkwwkk....", "....kwwkwwkwwkwkwwk.....", ".....kkkkkkkkkkkkk......",
    ],
    "snarl": [
        "...........k............", "kk........kkk........kk.", "kkkkkkkkkkkkkkkkkkkkkkk.", ".kkwwkkwkkwkwkkwkkwwkk..", "..kwwkoooooooooookwwk...", "..kwwkoyyyyyyyyyokwwk...", "..kwkroyyfffffyyorkwk...",
        "...kkrooyyfffyyoorkk....", "...kwkkooooooooookwk....", "....kwwkkwkkwkkwkkwk....", ".....kkkkkkkkkkkkkk.....",
    ],
    # 볼 가득 불을 머금었다
    "puff": ["...........k............", "...........k............", "........kkkkkkk.........", ".......kkoyyyokk........", "........kkoookk.........", ".........kkkkk.........."],
    "ow": [
        "...........k............", "......kkkkkkkkkkk.......", ".....kwwkrrrrrkwwk......", ".....kwkrrrrrrrkwk......", "....krrrrttttrrrrrk.....", "....krrrttpptttrrrk.....", ".....krrttpptttrrk......", "......kkttppttkkk.......",
        "........ktppttk.........", "........kttpttk.........", ".........kttkk..........", "..........kk............",
    ],
    # 삐뚤빼뚤한 입에서 송곳니 하나가 비어져 나왔다
    "wobble": [
        "...........k............", "..k........k.........kk.", "..kkk.kkk.kkk.kkk..kkk..", "....kkk.kkk.kkk.kkkk....", "....kwwk................", "....kwwk................", ".....kk.................",
    ],
}
MOUTH_C = {"k": INK, "w": WHITE, "r": FIRE[0], "o": FIRE[2], "y": FIRE[3], "f": FIRE[4], "t": RED[2], "p": ROSE[2]}


# 이마의 글자. 선으로 그으면 칸마다 획이 뭉개져 한 점씩 찍는다
KING = {
    False: ["..kkkkkkkkk..", ".kkkkkkkkk...", ".....kkk.....", ".....kkk.....", "..kkkkkkkkk..", ".....kkk.....", ".....kkk.....", "..kkkkkkkkkkk", "kkkkkkkkkkk.."],
    True: [".kkkkkkkkk.", ".kyyyyyyyk.", "..kkkykkk..", "..kyyyyyk..", "..kkkykkk..", "kkkkkykkkkk", "kyyyyyyyyyk", ".kkkkkkkkk."],
}


def ear(a: Big, x: float, y: float, deg: float, r: float, h: Heat, far: bool) -> None:
    """둥근 귀. 테두리가 타서 검다"""
    c = polar((x, y), deg, r * 0.6)
    a.ell(*c, r, r, [h.char, h.char, HAIR[1]] if far else [h.char, HAIR[1], HAIR[2]], sep=INK, full=True)
    a.ell(*polar(c, deg + 180, r * 0.18), r * 0.66, r * 0.68, [FIRE[0], FIRE[1], FIRE[2]] if h is HIGH else [RED[0], ROSE[0], ROSE[1]])


def head(a: Big, d: Tiger, h: Heat) -> None:
    x, y = d.head
    zero = np.zeros((a.h, a.w), int)
    a.pose(-d.tilt, (x, y))
    ear(a, x - 15, y - 15, 118 + d.ears * 0.4, 7.4, h, True)
    ear(a, x + 17, y - 15, 58 - d.ears, 8.6, h, False)
    # 볼털
    for r, c, t, w in (
        ((x + 17, y - 1), (x + 25, y - 1), (x + 33, y - 5), 6.5),
        ((x + 16, y + 6), (x + 25, y + 9), (x + 33, y + 8), 6.5),
        ((x + 12, y + 13), (x + 20, y + 19), (x + 26, y + 22), 6),
        ((x - 19, y + 2), (x - 25, y + 5), (x - 30, y + 3), 4.6),
        ((x - 17, y + 9), (x - 22, y + 14), (x - 27, y + 15), 4.6),
    ):
        a.limb([r, c, t], [w, w * 0.8, 0.5], h.pale, sep=INK, full=True)
    skull = a.ell(x, y, 26, 21.5, h.fur, bias=0.02)
    a.ell(x + 15, y + 10, 11.5, 10, h.pale, clip=skull, bias=0.12)
    for p, w in (
        ([(x + 27, y - 7), (x + 21, y - 4), (x + 15, y - 5)], 3), ([(x + 28, y + 2), (x + 22, y + 4), (x + 15, y + 3)], 3),
        ([(x + 26, y + 11), (x + 20, y + 11), (x + 15, y + 9)], 2.8), ([(x + 20, y - 17), (x + 16, y - 12), (x + 12, y - 11)], 2.8),
        ([(x - 27, y - 5), (x - 23, y - 3), (x - 20, y - 4)], 2.4),
    ):
        stripe(a, p, w, skull, h)
    # 눈 둘레의 흰 털
    a.ell(x - 17, y - 5, 6.4, 7, h.pale[1:], clip=skull, bias=0.1)
    a.ell(x + 6, y - 6, 9, 8, h.pale[1:], clip=skull, bias=0.1)
    # 턱과 주둥이
    mx, my = x - 9, y + 10
    drop = {"roar": 7, "ow": 6, "snarl": 4}.get(d.mouth, 0)
    a.ell(mx + 1, my + 6 + drop, 11 + drop * 0.2, 7, h.pale, sep=INK, bias=-0.1)
    a.ell(mx - 6, my, 10, 8, h.pale, bias=0.18)
    a.ell(mx + 7, my, 11, 8.6, h.pale, bias=0.18)
    if d.mouth == "puff":
        # 머금은 불에 볼이 달아오른다
        hot = [FOX[2], FOX[3], PA[3], IV[3]] if h is LOW else FIRE[1:]
        a.ell(mx - 9, my + 3, 11, 9.5, hot, sep=INK, full=True, bias=0.1)
        a.ell(mx + 12, my + 3, 13, 11, hot, sep=INK, full=True, bias=0.1)
    # 콧등과 코
    a.limb([(x - 8, y - 9), (x - 10, y + 2)], [4.4, 5], h.fur, bias=0.12)
    a.ell(mx - 1.5, my - 7, 6.4, 4.2, [RED[0], ROSE[0], ROSE[1], ROSE[2]], sep=INK, full=True, bias=0.05)
    a.stamp(mx - 1.5, my - 6, [(-4, 0), (-3, 0), (2, 0), (3, 0)], INK)
    a.grid(x - 12, y - 20, KING[h is HIGH], {"k": h.char, "y": FIRE[3]})
    a.grid(mx - 13, my - 3, MOUTH[d.mouth], MOUTH_C)
    for dx, dy in ((-12, -1), (-10, 1), (10, -2), (13, -1), (12, 1)):
        a.px([(mx + dx, my + dy - 1)], HAIR[1])
    near, far = EYES["blaze" if h is HIGH and d.eyes == "glare" else d.eyes]
    a.grid(x + 1, y - 12, near, EYE_C)
    a.grid(x - 22, y - 11, far, EYE_C)
    a.pose()


# ================================================================ 칸
def tiger(d: Tiger, h: Heat, name: str) -> Big:
    a = Big(W, H)
    leg(a, d.fh, h, True, d, tucked=True)
    tail(a, d, h)
    leg(a, d.ff, h, True, d)
    blaze(a, ridge(d, h), h.flame)
    trunk(a, d, h)
    leg(a, d.nh, h, False, d)
    rump(a, d, h)
    lifted = d.nf.claw is not None
    if not lifted:
        leg(a, d.nf, h, False, d)
    blaze(a, ruff(d, h), h.flame)
    necklace(a, d, h)
    head(a, d, h)
    if lifted:
        leg(a, d.nf, h, False, d)
    x, y = d.head
    if name == "cast":
        # 입에서 뿜는 불
        k = 1 if h is LOW else 1.3
        mx, my = x - 12, y + 18
        ts = [tongue(mx, my, 196 + t, ln * (1 if h is LOW else 1.26), w * k, c) for t, ln, w, c in ((-24, 30, 6, -24), (-12, 42, 8, 26), (2, 46, 10, -20), (14, 40, 8, 24), (26, 28, 6, -26))]
        blaze(a, ts, h.flame)
    if name == "ready":
        # 오므린 입에서 불이 샌다
        k = 1 if h is LOW else 1.4
        blaze(a, [tongue(x - 13, y + 16, 178, 25 * k, 4 * k**0.5, 26), tongue(x - 14, y + 17, 204, 13 * k, 3 * k**0.5, 24)], h.flame)
    if name == "strike":
        # 할퀸 자국. 가운데가 굵고 두 끝이 가는 초승달 셋
        px, py = d.nf.paw
        for i in range(3):
            up, mid, low = (px - 11 + 7 * i, py - 50 + 6 * i), (px - 18 + 7 * i, py - 35 + 3 * i), (px - 15 + 7 * i, py - 20)
            bend = (px - 16.6 + 7 * i, py - 43 + 4.6 * i)
            for w, c in ((2.1, h.flame[1]), (1.1, h.flame[3])):
                m = a.wedge([mid, bend, up], w, 0.3) | a.wedge([mid, low], w, 0.3)
                if w > 2:
                    a._sep(m, INK, True)
                a._put(m, np.zeros(m.shape, int), [c])
    if name == "hurt":
        smoke(a, x + 24, y - 30, 7)
        smoke(a, x + 36, y - 42, 5)
        smoke(a, d.tail[-1][0] - 1, d.tail[-1][1] - 14, 6)
    a.outline()
    # 첫 줄의 서 있는 칸은 pack.py가 몸의 네모를 재므로 불티를 띄우지 않는다
    if h is HIGH or name not in ("idle", "breathe"):
        embers(a, h, NAMES.index(name))
    return a


def embers(a: Big, h: Heat, f: int) -> None:
    """불길 위로 튀는 불티"""
    rng = np.random.default_rng(40 + f)
    solid = np.array(a.cv.im)[:, :, 3] > 0
    for i in range(7 if h is LOW else 14):
        x = int(rng.integers(12, W - 10))
        col = np.nonzero(solid[:, x])[0]
        y = (int(col[0]) if len(col) else 90) - int(rng.integers(5, 20))
        if y > 5 and not solid[y - 3 : y + 3, x - 2 : x + 3].any():
            spark(a.cv, x, y, h is HIGH and i % 3 == 0, h.flame)


IDLE = Tiger(
    head=(46, 73),
    spine=((62, 82, 18), (78, 79, 22), (98, 88, 18), (116, 84, 19)),
    nf=Leg(((76, 88, 14), (84, 106, 9.5), (68, 116, 7)), (58, 124)),
    ff=Leg(((58, 96, 11), (48, 108, 8), (38, 117, 5.5)), (30, 124)),
    nh=Leg(((114, 100, 12), (106, 111, 9), (117, 116, 6.5)), (111, 124)),
    fh=Leg(((106, 96, 11), (94, 110, 8), (98, 117, 5.5)), (88, 124)),
    haunch=(119, 93, 18),
    tail=((132, 86, 4.4), (145, 84, 4), (149, 72, 3.8), (144, 62, 3.6), (143, 54, 3.2)),
)


def poses(h: Heat) -> list[Tiger]:
    up = h is HIGH
    idle = IDLE if not up else replace(
        IDLE, head=(46, 76), mouth="snarl",
        spine=((60, 80, 18), (78, 71, 23), (98, 77, 20), (116, 80, 20)),
        nf=Leg(((76, 82, 15), (84, 102, 10), (70, 115, 7)), (60, 124)),
        fh=Leg(((106, 92, 11), (94, 108, 8), (98, 117, 5.5)), (88, 124)),
        haunch=(119, 89, 20), tail=((133, 82, 4.4), (146, 82, 4), (150, 72, 3.8), (146, 63, 3.6), (144, 56, 3.2)),
    )
    s = idle.spine
    breathe = replace(idle, head=(idle.head[0], idle.head[1] + 1.4), spine=(s[0], (s[1][0], s[1][1] - 1, s[1][2] + 1), (s[2][0], s[2][1], s[2][2] + 1), s[3]), sway=1)
    ready = Tiger(
        head=(51, 85), mouth="puff",
        spine=((66, 94, 17), (82, 88, 20), (102, 80, 19), (118, 72, 19)),
        nf=Leg(((80, 98, 13), (88, 111, 9), (74, 118, 7)), (64, 124)),
        ff=Leg(((58, 104, 10), (42, 112, 8), (30, 118, 5.5)), (22, 124)),
        nh=Leg(((118, 92, 13), (110, 108, 10), (121, 115, 6.5)), (115, 124)),
        fh=Leg(((106, 90, 11), (96, 106, 8), (102, 116, 5.5)), (92, 124)),
        haunch=(121, 83, 18), tail=((134, 72, 4.4), (145, 66, 4), (146, 54, 3.8), (140, 46, 3.6), (140, 40, 3.2)),
        fan=1.2, sway=-1,
    )
    strike = Tiger(
        head=(58, 54), mouth="roar",
        spine=((66, 68, 18), (82, 76, 21), (100, 88, 18), (116, 94, 18)),
        nf=Leg(((78, 82, 14), (58, 93, 10), (37, 92, 8)), (25, 90), 182),
        ff=Leg(((66, 88, 11), (60, 106, 8), (62, 117, 5.5)), (54, 124)),
        nh=Leg(((114, 104, 12), (116, 113, 9), (131, 117, 6.5)), (126, 124)),
        fh=Leg(((106, 100, 11), (98, 112, 8), (104, 118, 5.5)), (96, 124)),
        haunch=(119, 100, 17), tail=((132, 98, 4.4), (145, 98, 4), (151, 88, 3.8), (147, 78, 3.6), (146, 70, 3.2)),
        wind=24, fan=1.1, sway=1, belly=True,
    )
    cast = Tiger(
        head=(74, 60), mouth="roar",
        spine=((82, 76, 18), (94, 80, 21), (108, 88, 18), (120, 90, 18)),
        nf=Leg(((90, 90, 14), (92, 108, 9.5), (78, 117, 7)), (68, 124)),
        ff=Leg(((78, 94, 11), (66, 108, 8), (56, 117, 5.5)), (48, 124)),
        nh=Leg(((120, 102, 12), (114, 112, 9), (126, 117, 6.5)), (120, 124)),
        fh=Leg(((112, 98, 11), (102, 112, 8), (106, 118, 5.5)), (97, 124)),
        haunch=(124, 96, 17), tail=((136, 90, 4.4), (148, 88, 4), (152, 77, 3.8), (147, 68, 3.6), (147, 60, 3.2)),
        wind=16, fan=1.15,
    )
    hurt = Tiger(
        head=(62, 66), tilt=14, mouth="ow", eyes="shut", ears=40,
        spine=((74, 80, 17), (88, 82, 20), (104, 86, 18), (120, 84, 19)),
        nf=Leg(((86, 92, 13), (84, 108, 9.5), (68, 116, 7)), (58, 124)),
        ff=Leg(((70, 96, 10), (54, 100, 8), (40, 98, 6)), (30, 96), 170),
        nh=Leg(((118, 100, 12), (110, 111, 9), (121, 116, 6.5)), (115, 124)),
        fh=Leg(((110, 96, 11), (98, 110, 8), (102, 117, 5.5)), (92, 124)),
        haunch=(123, 93, 18), tail=((135, 88, 4.4), (147, 90, 4), (152, 80, 3.8), (148, 70, 3.6), (150, 62, 3.2)),
        wind=30, fan=0.4 if h is LOW else 0.55,
    )
    # 할퀼 때는 몸이 통째로 앞으로 나간다
    return [move(d, DX - 8 * (d is strike), DY) for d in (idle, breathe, ready, strike, cast, hurt)]


def move(d: Tiger, dx: float, dy: float) -> Tiger:
    go = lambda p: (p[0] + dx, p[1] + dy, *p[2:])
    limb = lambda g: replace(g, pts=tuple(map(go, g.pts)), paw=go(g.paw))
    return replace(
        d, head=go(d.head), spine=tuple(map(go, d.spine)), haunch=go(d.haunch), tail=tuple(map(go, d.tail)),
        nf=limb(d.nf), ff=limb(d.ff), nh=limb(d.nh), fh=limb(d.fh),
    )


# ================================================================ 불이 꺼진 뒤
OUT_NAMES = ["idle", "breathe", "hurt"]
SOOT = [HAIR[0], HAIR[1], HAIR[2], HAIR[3]]


def lock(a: Big, x: float, y: float, deg: float, ln: float, w: float, ramp: Ramp = SOOT, drag: float = 0) -> None:
    """젖은 듯 처진 털 한 가닥. deg로 나와 곧 아래로 떨어진다. drag는 끝이 오른쪽으로 밀린 정도"""
    down = -90 if deg <= 90 else 270
    pts, n = [(x, y)], 6
    for i in range(n):
        t = deg + (down - deg) * ((i + 0.5) / n) ** 0.55
        p = polar(pts[-1], t, ln / n)
        pts.append((p[0] + drag * i / n, p[1]))
    a.limb(pts, [w * k for k in (0.8, 1, 1, 0.92, 0.76, 0.54, 0.2)], ramp, sep=INK, full=True, clip=a.yy < FLOOR)


def wisp(a: Big, x: float, y: float, h: float, s: int) -> None:
    """가느다랗게 꼬불거리다 흩어지는 연기"""
    pts = [(x + s * math.sin(i * 1.15) * (0.8 + i * 0.5), y - h * 0.72 * i / 8) for i in range(9)]
    a.limb(pts, [0.6, 1.2, 1.7, 2, 1.9, 1.6, 1.3, 0.9, 0.5], [ROCK[4], ROCK[5], IV[2]], sep=INK, full=True)
    smoke(a, x - s * 3, y - h * 0.98, 2.8)


def doused(d: Tiger, name: str) -> Big:
    """갈기와 꼬리의 불이 사그라져 처지고 연기만 난다"""
    a, h = Big(W, H), OUT
    hurt, k = name == "hurt", d.sway
    drag = 1.6 if hurt else 0
    x, y = d.head
    if hurt:
        smoke(a, x + 14, y - 35, 7)
        smoke(a, x + 27, y - 47, 5)
        smoke(a, x - 4, y - 46, 4)
    else:
        wisp(a, x + 3, y - 20, 27 + k * 3, 1 - 2 * k)
        wisp(a, x + 38, y - 6, 24 - k * 2, 2 * k - 1)
    tx, ty, _ = d.tail[-1]
    wisp(a, tx - 1, ty - 3, 25 + k * 3, 1 - 2 * k)
    leg(a, d.fh, h, True, d, tucked=True)
    tail(a, d, h)
    # 꼬리 끝에 엉겨 붙은 털
    for t, ln, w in ((60, 12, 3.4), (-20, 11, 3.6), (18, 13, 3.8)):
        lock(a, tx - 2, ty, t, ln, w)
    leg(a, d.ff, h, True, d)
    trunk(a, d, h)
    leg(a, d.nh, h, False, d)
    rump(a, d, h)
    # 등줄기의 불이 있던 자리
    for i, u in enumerate((0.96, 0.82, 0.68, 0.54, 0.4)):
        px, py, _ = on_spine(d, u, -0.92)
        lock(a, px, py, 32 + 9 * (i % 2), 17 + 4 * (i % 2) + k, 4, drag=drag * 0.6)
    lifted = d.nf.claw is not None
    if not lifted:
        leg(a, d.nf, h, False, d)
    for t, ln, w in ((-34, 15, 5), (-12, 22, 5.4), (128, 15, 5), (152, 21, 5), (178, 19, 4.6), (12, 29, 5.8), (34, 36, 6), (56, 40, 6)):
        r = polar((0, 0), t - d.tilt, 1)
        lock(a, x + 2 + r[0] * 19, y + r[1] * 15, t - d.tilt, ln + k, w, drag=drag)
    necklace(a, d, h)
    head(a, d, h)
    a.pose(-d.tilt, (x, y))
    # 볼과 콧잔등의 검댕
    solid = np.array(a.cv.im)[:, :, 3] > 0
    for sx, sy, rx, ry in ((16, 11, 5, 3.2), (-21, 10, 3.4, 2.6), (3, 17, 3, 1.8), (-9, -3, 2.6, 1.8)):
        m = a.ell(x + sx, y + sy, rx, ry, [ROCK[2]], rot=-24, clip=solid)
        a.ell(x + sx + 0.6, y + sy + 0.6, rx * 0.6, ry * 0.6, [ROCK[1]], rot=-24, clip=m)
    # 정수리에서 이마로 달라붙은 앞머리
    for dx, dy, t, ln, w in ((5, -20, -50, 9, 2.8), (-7, -19, 200, 9, 2.8), (13, -18, 10, 17, 3.2), (-12, -18, 170, 11, 2.8), (-2, -21, 262, 16, 3.2)):
        lock(a, x + dx, y + dy, t, ln, w, drag=drag * 0.5)
    a.pose()
    if lifted:
        leg(a, d.nf, h, False, d)
    a.outline()
    if not hurt:
        # 식은땀
        a.cv.grid(int(x) - 33, int(y) - 14 + k * 2, ["..k..", ".kbk.", "kbbbk", "kbwbk", ".kkk."], {"k": INK, "b": P["blue"][3], "w": P["blue"][4]})
    else:
        rng = np.random.default_rng(7)
        for _ in range(16):
            a.cv.px(int(rng.integers(8, 110)), int(rng.integers(20, 84)), ROCK[4])
    return a


def out_poses() -> list[Tiger]:
    idle = Tiger(
        head=(46, 88), tilt=4, eyes="sheepish", mouth="wobble", ears=48,
        spine=((62, 96, 16), (80, 93, 19), (98, 97, 17), (114, 98, 17)),
        nf=Leg(((76, 100, 12), (82, 113, 9), (66, 119, 7)), (54, 124)),
        ff=Leg(((56, 104, 10), (42, 114, 7.5), (28, 119, 5.5)), (20, 124)),
        nh=Leg(((112, 106, 12), (102, 115, 9), (112, 119, 6.5)), (104, 124)),
        fh=Leg(((104, 104, 11), (92, 114, 8), (94, 119, 5.5)), (84, 124)),
        haunch=(117, 103, 16),
        tail=((129, 106, 4.4), (138, 113, 4), (147, 118, 3.8), (155, 116, 3.4), (158, 110, 3)),
        fan=0.2,
    )
    s = idle.spine
    breathe = replace(idle, head=(46, 90), eyes="sigh", spine=(s[0], (80, 94, 18.4), (98, 98, 16.6), s[3]), sway=1)
    hurt = replace(
        idle, head=(60, 80), tilt=16, eyes="shut", mouth="ow",
        spine=((74, 92, 16), (88, 92, 19), (102, 96, 17), (116, 97, 17)),
        nf=Leg(((86, 100, 12), (86, 113, 9), (70, 119, 7)), (60, 124)),
        ff=Leg(((68, 100, 10), (50, 104, 8), (36, 101, 6)), (27, 98), 168),
        fh=replace(idle.fh, paw=(88, 124)), haunch=(119, 102, 16),
        tail=((131, 104, 4.4), (142, 106, 4), (150, 100, 3.8), (153, 91, 3.4), (152, 84, 3)),
    )
    return [move(d, DX, DY) for d in (idle, breathe, hurt)]


def build() -> list[list[Big]]:
    return [[tiger(d, h, n) for d, n in zip(poses(h), NAMES)] for h in (LOW, HIGH)] + [[doused(d, n) for d, n in zip(out_poses(), OUT_NAMES)]]


CLOVES = [
    ".......wiv.......", "......RrrrQ......", "......wwivd......", ".....wwpivvd.....", "....wwgpigvvd....", "...wwgwpivgvvd...", "..wwpgwpivgpvvd..", ".wwpgwwpiivgpvvd.", "wwwpgwwpiivgpvvdd",
    "wwipgwiipivgpvvdd", "wwipgwiipivgpvddd", "wiipgiiiivvgpvddd", "iiivgiiivvvgvvddd", ".iivgiivvvdgvddd.", "..vvdgvvvddgddd..", "....ddgdddgdd....", "......bbbbb......",
]


def charm() -> Cv:
    """노리개 백일 마늘. 꼭지에 아직 불이 붙어 있다"""
    a = Big(24, 24)
    blaze(a, [tongue(11.4, 6.6, 100, 6.2, 3, -34), tongue(12.4, 6.6, 66, 4.4, 2, 30)], FIRE[1:])
    a.limb([(14, 8), (17.4, 7.4), (19.4, 10)], [0.7, 0.8, 1.1], RED[1:])
    legend = {"w": WHITE, "i": IV[3], "v": IV[2], "d": IV[1], "g": IV[0], "p": P["purple"][3], "R": RED[3], "r": RED[2], "Q": RED[1], "b": PA[0]}
    a.cv.grid(3, 6, CLOVES, legend)
    a.outline()
    return a.cv


def main() -> None:
    frames = build()
    for r, row in enumerate(frames):
        for n, a in zip(NAMES, row):
            px = np.array(a.cv.im)
            assert set(np.unique(px[:, :, 3])) <= {0, 255}, f"{r}줄 {n}: 반투명 픽셀"
            edge = np.concatenate([px[0], px[-1], px[:, 0], px[:, -1]])
            assert not ((edge[:, 3] > 0) & (edge != rgba(INK)).any(-1)).any(), f"{r}줄 {n}: 가장자리 잘림"
            low = int(np.nonzero(px[:, :, 3])[0].max())
            assert low == FLOOR, f"{r}줄 {n}: 발바닥 y={low}, 기대 {FLOOR}"
    im = sheet([[a.cv for a in row] for row in frames], W, H)
    assert not off_palette(im), f"팔레트 밖 색 {off_palette(im)}"
    assert not off_palette(charm().im), "노리개의 팔레트 밖 색"
    top = int(np.nonzero(np.array(frames[0][0].cv.im)[:, :, 3])[0].min())
    save(im, "boss_flametiger.png", {
        "fw": W, "fh": H, "ox": 88, "oy": FLOOR + 1, "tall": FLOOR + 1 - top,
        "rows": [{n: i for i, n in enumerate(names)} for names in (NAMES, NAMES, OUT_NAMES)],
    })


if __name__ == "__main__":
    main()
