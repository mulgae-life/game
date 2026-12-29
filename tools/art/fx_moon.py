"""열한째 지역(줄달음 길, 워낭 언덕, 떡고개 마루, 달 방앗간)의 신 넷과 기운의 효과 애니메이션 → fx17.png

python3 fx_moon.py

- 형식과 화풍은 fx_dawn.py와 같다. 한 줄에 효과 하나, 반투명 없음.
- 방향이 있는 효과는 왼쪽에서 오른쪽으로 친다.
"""
from __future__ import annotations

import sys
from math import cos, pi, radians, sin
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fx import WHITE, Fx, Pt, bez, cloud, dense, holes, polar, spindle, ws  # noqa: E402
from fx_dawn import block  # noqa: E402
from fx_deep import bang, place, swish  # noqa: E402
from fx_foes import WIND, frames, lay, n2, puff, rock, shade, strip, tube, turn  # noqa: E402
from fx_pass import loop, over  # noqa: E402
from fx_vale import shape  # noqa: E402
from fx_zodiac import SPARK, smooth, spark4  # noqa: E402
from pix import INK, PAL as P, off_palette, save  # noqa: E402

DUST = [P["dirt"][3], P["dirt"][4], P["dirt"][5], P["paper"][3]]
MOUSE = [P["rock"][1], P["rock"][2], P["rock"][3], P["rock"][4], P["rock"][5]]
PINK = [P["rose"][0], P["rose"][1], P["rose"][2], P["glow"][0]]
STRAW = [P["dirt"][2], P["paper"][0], P["paper"][2], P["paper"][3]]
SASH = [P["red"][0], P["red"][1], P["red"][2], P["red"][3]]
HORN = [P["rock"][3], P["ivory"][1], P["ivory"][2], P["ivory"][3], WHITE]
OX = [P["dirt"][0], P["lacquer"][2], P["lacquer"][3], P["lacquer"][4]]
SHADE = [P["night"][0], P["night"][1], P["night"][2]]
GRASS = [P["leaf"][1], P["leaf"][2], P["leaf"][3], P["leaf"][4]]
BRASS = [P["brass"][0], P["brass"][1], P["brass"][2], P["brass"][3], P["fire"][4]]
HIDE = [P["lacquer"][0], P["lacquer"][1], P["lacquer"][2], P["lacquer"][3]]
CALM = [P["teal"][1], P["teal"][2], P["teal"][3], WHITE]
TIGER = [P["fox"][0], P["fox"][1], P["fox"][2], P["fox"][3]]
FLUFF = [P["ivory"][1], P["ivory"][2], P["ivory"][3], WHITE]
CLAW = [P["lacquer"][1], P["fox"][1], P["fire"][2], P["fire"][3], P["fire"][4], WHITE]
BEAN = [P["red"][0], P["lacquer"][2], P["lacquer"][3], P["rose"][1]]
WOOD = [P["dirt"][1], P["dirt"][2], P["dirt"][3], P["dirt"][4], P["dirt"][5]]
RICE = [P["ivory"][1], P["ivory"][2], P["ivory"][3], WHITE]
POWDER = [P["blue"][4], P["steel"][4], P["ivory"][3], WHITE]


# ---------- 도구 ----------

def trim(on: np.ndarray) -> np.ndarray:
    """둥근 덩이의 맨 끝에 한 칸만 튀어나온 점을 깎는다"""
    near = sum(np.roll(on, d, a).astype(int) for d in (1, -1) for a in (0, 1))
    return on & (near >= 2)


def ball(f: Fx, x: float, y: float, rx: float, ry: float, ramp: Sequence[str], deg: float = 0, edge: str | None = INK) -> np.ndarray:
    """왼쪽 위에서 빛을 받는 둥근 덩이"""
    k = Fx(f.w, f.h)
    u, v = turn(k, x, y, deg)
    e = np.hypot(u / rx, v / ry)
    on = trim(e < 1)
    lit = -(0.46 * (k.X - x) / rx + 0.62 * (k.Y - y) / ry) + 0.5 * np.sqrt(np.clip(1 - e * e, 0, 1))
    shade(k, on, lit, ramp, [-0.05, 0.4, 0.82, 1.2][: len(ramp) - 1])
    lay(f, k, edge)
    return on


def rope(f: Fx, pts: Sequence[Pt], w: float | Sequence[float], ramp: Sequence[str], edge: str | None = INK) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """둥근 가락. w는 굵기 하나이거나 길을 따라 바뀌는 굵기들"""
    p = dense(pts, 0.5)
    wid = [w] * len(p) if isinstance(w, (int, float)) else list(np.interp(np.linspace(0, 1, len(p)), np.linspace(0, 1, len(w)), w))
    k = Fx(f.w, f.h)
    on, u, s, lit = strip(k, p, wid)
    shade(k, on, lit, ramp, [0.0, 0.42, 0.78, 0.96][: len(ramp) - 1])
    lay(f, k, edge)
    return on, u, s


def dustline(f: Fx, items: Sequence[tuple[float, float, float]], seed: int, ramp: Sequence[str] = DUST) -> None:
    items = [q for q in items if q[2] > 1.1]
    if items:
        puff(f, items, ramp, seed, 1.8)


def blade(f: Fx, x: float, y: float, ln: float, deg: float, bend: float = 0, w: float = 1.7) -> None:
    """풀잎 한 장. (x, y)는 밑동"""
    p = [polar(x, y, ln * t, deg + bend * t) for t in np.linspace(0, 1, 24)]
    k = Fx(f.w, f.h)
    on, u, _, _ = strip(k, p, ws(24, lambda t: w * (0.7 + 0.5 * t if t < 0.4 else 0.9 * (1.4 - t) ** 0.8)))
    k.fill(on, GRASS[2])
    k.fill(on & (u * cos(radians(deg)) < 0), GRASS[3])
    lay(f, k, GRASS[0])


# ---------- 쥐: 뒤꿈치 물기 ----------

def ratbite(f: Fx, x: float, y: float, s: float, gape: float) -> None:
    """달려들어 무는 쥐의 옆머리. (x, y)는 앞니가 맞물리는 자리, gape는 턱이 벌어진 각. 앞모습으로 그리면 앞니가 눈으로 보인다"""
    at = place(x, y - gape * 0.1, s, -gape * 0.35)
    hinge = at(-15, 0)
    low = lambda u, v: place(*hinge, s, gape * 0.65)(u + 15, v)  # noqa: E731
    k = Fx(f.w, f.h)
    if gape > 3:
        k.fill(shape(k, [at(-17, -4), at(0, -3), at(0, 1), low(-1, 5), low(-15, 6)]), P["lacquer"][0])
        c = low(-7, 4)
        k.fill((k.a[..., 3] > 0) & (np.hypot(k.X - c[0], k.Y - c[1]) < 4 * s), PINK[1])
        lay(f, k)
    tooth = [P["paper"][1], P["paper"][3], P["ivory"][3], WHITE, WHITE]
    if gape > 3:
        block(f, [low(-4.4, 5), low(-4, -0.4), low(-1.4, -1), low(-0.8, 5)], tooth)
    k = Fx(f.w, f.h)  # 아래턱
    jaw = shape(k, smooth([low(-20, 0), low(-10, 3), low(-2, 3), low(0.4, 5), low(-3, 8), low(-12, 9), low(-21, 7), low(-20, 0)], 8))
    shade(k, jaw, 0.5 - 0.09 * (k.Y - low(-10, 5)[1]) / s, MOUSE[:4], [0.2, 0.5, 0.8])
    lay(f, k)
    for u in (-3.2, 0.6):  # 길게 뻗은 앞니 둘
        block(f, [at(u - 1.9, -3), at(u + 1.9, -3), at(u + 1.7, 5.4), at(u + 0.2, 7.2), at(u - 1.7, 6)], tooth)
    for v, tilt in ((-1, -34), (1, -10)):  # 뒤로 젖혀진 수염
        a = at(-2, -2 + v)
        p = bez(a, polar(*a, 7 * s, 180 - tilt), polar(*a, 14 * s, 182 - tilt * 1.2), 40)
        g = Fx(f.w, f.h)
        g.fill(tube(g, p, [0.72] * 40) > 0, P["ivory"][3])
        over(f, g)
    k = Fx(f.w, f.h)  # 뾰족한 주둥이까지 이어진 머리
    head = shape(k, smooth([at(-27, 4), at(-27, -6), at(-22, -13.4), at(-13, -14), at(-5, -9.6), at(2, -7), at(4.4, -4), at(2.4, -1), at(-5, 0), at(-13, 1), at(-19, 5), at(-27, 4)], 10))
    c = at(-13, -5)
    shade(k, head, 0.55 - 0.026 * (k.X - c[0]) / s - 0.082 * (k.Y - c[1]) / s, MOUSE, [0.02, 0.3, 0.74, 1.14])
    lay(f, k)
    for v in (-1, -3.4) if s > 0.6 else (-2,):  # 볼에 난 수염 구멍
        f.px(*at(-3 + v * 0.5, v), MOUSE[0])
    band = dense([at(-17.4, -14.4), at(-15, -8), at(-16, -1), at(-18.4, 5)])
    k = Fx(f.w, f.h)
    k.fill(tube(k, band, [1.9 * s] * len(band)) > 0, SASH[2])
    k.fill(tube(k, [(a - 0.8, b - 0.4) for a, b in band], [0.9 * s] * len(band)) > 0, SASH[3])
    k.cut(~(f.a[..., 3] > 0))
    over(f, k)
    ball(f, *at(-22.4, -15), 7 * s, 7.8 * s, MOUSE[1:], -14)
    k = Fx(f.w, f.h)
    u, v = turn(k, *at(-21.8, -14.4), -14)
    k.fill(np.hypot(u / (4.4 * s), v / (5.2 * s)) < 1, PINK[1])
    k.fill(np.hypot((u - s) / (3 * s), (v - 1.4 * s) / (3.4 * s)) < 1, PINK[2])
    over(f, k)
    ball(f, *at(3.4, -5.6), 2.7 * s, 2.3 * s, PINK)
    k = Fx(f.w, f.h)
    c = at(-9, -7.4)
    k.fill(np.hypot(k.X - c[0], k.Y - c[1]) < 2.1 * s, INK)
    over(f, k)
    if s > 0.6:
        f.px(c[0] - 0.6, c[1] - 0.8, WHITE)


def heelbite() -> list[Fx]:
    n = 11
    fs = frames(72, 48, n)
    gy = 44
    # 쥐 머리: (앞니의 x, y, 크기, 벌린 각)
    keys = [(22, 38, 0.52, 14), (34, 37, 0.74, 34), (45, 36, 0.86, 44), (51, 37, 0.9, 0), (50, 37, 0.88, 0), (51, 37, 0.9, 0), (51, 36, 0.84, 20), (54, 37, 0.72, 12), (59, 38, 0.54, 0), (63, 39, 0.38, 0)]
    # 먼지: (이는 때, x, 크기)
    dust = [(0, 13, 4.2), (1, 20, 5.2), (2, 29, 5.6), (3, 38, 5), (4, 33, 3.6), (7, 45, 3.6)]
    for k, f in enumerate(fs):
        items = []
        for i, (b, x, r) in enumerate(dust):
            t = k - b
            if t < 0:
                continue
            z = r * (0.7, 1, 1.05, 0.96, 0.82, 0.66, 0.5, 0.34, 0.2, 0, 0)[t]
            xx = max(x - 2.1 * t, 7)
            items.append((xx, gy - z * 0.7 - 0.9 * t, z))
            items.append((xx + z * 1.1, gy - z * 0.4 - 0.3 * t, z * 0.6))
        dustline(f, items, 1701)
        if k < len(keys):
            x, y, s, g = keys[k]
            if k in (1, 2):
                for dy in (-20, -11):
                    swish(f, (max(4, x - 46 * s), y + dy * s), (x - 27 * s, y + dy * s), 1.6, 0, WIND[1:])
            if k in (3, 5):  # 맞물린 앞니에서 앞으로 튀는 빛
                bang(f, x - 1, y + 1, 18 if k == 3 else 14, (-4, -36, 24, -68), 3.2, 0, 0.4)
            ratbite(f, x, y, s, g)
    return fs


# ---------- 쥐: 한 바퀴 내달리기 ----------

def strawshoe(f: Fx, x: float, y: float, s: float, deg: float) -> None:
    """짚신 신은 발. (x, y)는 발목"""
    at = place(x, y, s, deg)
    ball(f, *at(2.6, 2), 6.4 * s, 2.9 * s, STRAW, deg)
    k = Fx(f.w, f.h)
    for u in (0.4, 3.4):
        k.fill(tube(k, dense([at(u, 0), at(u + 1, 4)]), [0.6] * 99) > 0, STRAW[0])
    over(f, k)


def runwheel(f: Fx, x: float, y: float, s: float, rot: float, many: int = 6) -> None:
    """바퀴살처럼 도는 다리들. 하나가 지나간 자리마다 바람 결이 남는다"""
    for i in range(many):
        a = rot + 360 / many * i
        p = [polar(x, y, 19.5 * s, a - 44 + 36 * t) for t in np.linspace(0, 1, 30)]
        f.put(tube(f, p, ws(30, spindle(2.1 * s, 0.8))), WIND[1:], [0, 0.3, 0.55, 0.8])
    for i in range(many):
        a = rot + 360 / many * i
        hip, knee, foot = polar(x, y, 2 * s, a), polar(x, y, 11 * s, a + 20), polar(x, y, 17.5 * s, a)
        rope(f, [hip, knee, foot], [3.6 * s, 3 * s, 1.9 * s], MOUSE[1:])
        q = polar(x, y, 15.4 * s, a + 5)
        side = (cos(radians(a - 90)) * 2.6 * s, sin(radians(a - 90)) * 2.6 * s)
        rope(f, [(q[0] - side[0], q[1] - side[1]), (q[0] + side[0], q[1] + side[1])], 1.1 * s, SASH[1:], None)
        strawshoe(f, *foot, 0.98 * s, a - 90)


def laprush() -> list[Fx]:
    n = 12
    fs = frames(144, 72, n)
    gy = 67
    # (x, 크기)
    keys = [(20, 0.5), (32, 0.8), (50, 1), (70, 1.06), (90, 1.06), (107, 1), (119, 0.82), (127, 0.58), (132, 0.36)]
    for k, f in enumerate(fs):
        items = []
        for i in range(9):  # 지나간 길에 남은 흙먼지
            b = i * 0.8 + 0.4
            t = k - b
            if t < 0:
                continue
            r = (4.6 + 2 * ((i * 7) % 3)) * float(np.interp(t, [0, 1, 2.5, 7], [0.6, 1, 0.95, 0]))
            x = 12 + i * 13 - 1.2 * t
            items.append((max(x, r + 3), gy - r * 0.75 - 1.0 * t, r))
        dustline(f, items, 1711)
        if k >= len(keys):
            continue
        x, s = keys[k]
        cy = gy - 21.5 * s
        back = max(5, x - 66 * s)
        for dy, w in ((-22, 1.9), (-13, 2.4)):
            if x - 14 * s - back > 8:
                swish(f, (back + abs(dy + 13) * 1.4, cy + dy * s), (x - 16 * s, cy + dy * s), w * s, 0, WIND[1:])
        wob = [1.3 * sin(k * 2 + i * 1.9) for i in range(9)]
        # 바퀴에서 뒤로 길게 끌리는 먼지구름. 바퀴를 덮으면 털짐승으로 보인다
        tail = [(-14, -4, 9), (-13, -13, 6.4), (-17, 8, 7.4), (-26, 1, 7), (-28, -8, 4.6), (-30, 10, 5.4), (-38, 5, 5), (-40, -2, 3.2), (-48, 10, 3.6)]
        dustline(f, [(x + u * s, cy + (v + wob[i]) * s, r * s) for i, (u, v, r) in enumerate(tail) if x + (u - r) * s > 2], 1720)
        for j, dy in enumerate((-15, -11)):  # 먼지 밖으로 날리는 붉은 머리띠의 두 끝. 다리 위에 얹지 않는다
            p = [(x - (10 + 24 * t) * s, cy + (dy - 4 * t * (1 - j) + (0.6 + 2.6 * t) * sin(t * 6 - k * 1.7 + j)) * s) for t in np.linspace(0, 1, 40)]
            if min(q[0] for q in p) > 4 and min(q[1] for q in p) > 3:
                rope(f, p, [1.2 * s, 1.6 * s, 2.1 * s], SASH)
        runwheel(f, x, cy, s, 34 * k)
        dustline(f, [(x + (1.4 * cos(k * 2)) * s, cy, 6 * s), (x - 5 * s, cy + 3 * s, 4 * s), (x + 4 * s, cy - 3 * s, 3.6 * s)], 1721)  # 몸을 감춘 가운데
    return fs


# ---------- 기운: 앞질러 나가기 ----------

def shoeprint(f: Fx, x: float, y: float, s: float) -> None:
    """바닥에 찍힌 짚신 자국. 앞바닥과 뒤꿈치. 엮은 결을 또렷이 넣으면 솔방울이나 용수철로 보여 옅게 두 줄만 둔다"""
    k = Fx(f.w, f.h)
    u, v = (k.X - x) / s, (k.Y - y) / s
    half = np.interp(u, [-3.6, -2, 1, 5, 8, 9.6], [1.2, 1.9, 2.5, 3.1, 2.7, 1.1], left=0, right=0)
    on = trim((np.abs(v) < half) | (np.hypot((u + 7.6) / 2.6, v / 2.3) < 1))
    k.fill(np.roll(on, 1, 0) & ~on, P["dirt"][5])  # 눌린 자리의 아래 턱만 빛을 받는다
    k.fill(on, P["dirt"][1])
    k.fill(on & (np.abs((u + 0.4 * v - 1) % 4 - 2) < 0.5) & (u > -2), P["dirt"][2])
    k.fill(on & ~np.roll(on, 1, 0), P["dirt"][0])
    over(f, k)


def gale(f: Fx, x0: float, x1: float, y: float, w: float, ramp: Sequence[str], wave: float, ph: float) -> None:
    """앞이 뾰족하고 꼬리가 두 갈래로 물결치는 바람 한 줄기. 머리가 둥글면 불꽃으로 보인다"""
    if x1 - x0 < 5:
        return
    ln = x1 - x0
    v = np.full(f.X.shape, -9.0)
    for a, b, off, q in ((0, 1, 0, 1), (0.1, 0.72, -1.15, 0.5), (0.24, 0.84, 1.15, 0.5)):
        p = [(x0 + ln * (a + (b - a) * t), y + off * w * (1 - 0.5 * t) + wave * (1 - t) * sin(t * 5 + ph)) for t in np.linspace(0, 1, 120)]
        v = np.maximum(v, tube(f, p, ws(120, spindle(w * q, 0.7))))
    f.put(v, ramp, [0, 0.2, 0.42, 0.66])


def overtake() -> list[Fx]:
    n = 10
    fs = frames(80, 40, n)
    side = [P["blue"][2], P["blue"][3], P["blue"][4], WHITE]
    gold = [P["brass"][1], P["brass"][3], P["fire"][4], WHITE]
    # 세 줄기의 (꼬리, 머리). 가운데가 뒤에서 나와 둘을 앞지른다
    top = [(6, 22), (8, 34), (12, 42), (18, 48), (26, 53), (35, 57), (45, 61), (54, 64)]
    mid = [None, (4, 18), (5, 42), (8, 66), (16, 75), (30, 76), (45, 76), (58, 76), (67, 76)]
    bot = [(4, 16), (6, 29), (9, 37), (14, 43), (21, 48), (30, 52), (40, 56), (49, 59)]
    prints = [(1, 16, 34.5), (2, 40, 31.5), (3, 64, 34.5)]
    for k, f in enumerate(fs):
        for b, x, y in prints:
            t = k - b
            if t < 0 or t > 6:
                continue
            shoeprint(f, x, y, (1, 1, 1, 1, 0.92, 0.76, 0.55)[t])
            if t < 3:
                z = (2.4, 2.8, 1.8)[t]
                dustline(f, [(max(x - 11 - 1.4 * t, 5), y - 0.4 - t, z), (max(x - 8 - 1.4 * t, 5), y - 2 - t, z * 0.6)], 1731 + b)
        for i, (lane, y, w, ramp) in enumerate(((top, 6, 2.2, side), (bot, 23, 2.2, side), (mid, 14, 3.4, gold))):
            if k < len(lane) and lane[k]:
                gale(f, *lane[k], y, w * (1 if k < 6 else 0.8 if k < 8 else 0.6), ramp, 1.6, 1.3 * k + 2 * i)
        if k in (3, 4):
            spark4(f, (66, 72)[k - 3], 14, (9, 6)[k - 3])
    return fs


# ---------- 소: 뿔로 받아 올리기 ----------

HORNPATH = [(8, 1), (19, 1), (31, -4), (39, -15), (40, -28), (35, -40)]


def hornpair(f: Fx, x: float, y: float, s: float, deg: float) -> None:
    """옆으로 넓게 휜 닳은 뿔 한 쌍과 이마의 더벅머리"""
    for side in (-1, 1):
        at = place(x, y, s, deg, side)
        p = smooth([at(*q) for q in HORNPATH], 12)
        on, u, d = rope(f, p, [7 * s, 6.6 * s, 6 * s, 5 * s, 3.6 * s, 1.4 * s], HORN)
        k = Fx(f.w, f.h)
        full = d.max()
        k.fill(on & (d > full * 0.86), P["rock"][3])  # 닳아서 거뭇한 끝
        k.fill(on & (d > full * 0.86) & (u * side < 0), P["rock"][5])
        for a in (0.1, 0.18, 0.27):
            k.fill(on & (np.abs(d - full * a - 1.2 * u * u) < 0.6), P["ivory"][0])
        over(f, k)
    at = place(x, y, s, deg)
    for side in (-1, 1):  # 귓구멍을 덮고 늘어진 두 귀
        b = place(x, y, s, deg, side)
        rope(f, smooth([b(11, 7), b(20, 9), b(24, 18)], 10), [2.4 * s, 4.4 * s, 1.4 * s], OX)
    k = Fx(f.w, f.h)
    head = shape(k, smooth([at(-9, -5), at(0, -7), at(9, -5), at(12.6, 4), at(11, 14), at(8, 24), at(-8, 24), at(-11, 14), at(-12.6, 4), at(-9, -5)], 8))
    u, v = turn(k, x, y, deg)
    shade(k, head, 0.5 - 0.034 * u / s - 0.03 * v / s, OX, [0.08, 0.42, 0.8])
    lay(f, k)
    k = Fx(f.w, f.h)  # 정수리에서 늘어진 앞머리. 길면 천막으로, 위로 세우면 불꽃으로 보인다. 눈은 그리지 않는다. 뿔보다 먼저 눈에 들어온다
    lock = shape(k, [at(*q) for q in ((-9, -4), (-6, -8), (0, -9.4), (6, -8), (9, -4), (8.6, 1), (6.4, 4.4), (4.4, 1.6), (1.6, 7.6), (-1.4, 2), (-4.6, 5.6), (-6.6, 1), (-9, 2))])
    k.fill(lock, P["lacquer"][1])
    for a, b in (((-3, -8), (-6.6, 1)), ((0.6, -9), (-1.4, 4)), ((3.6, -8), (4, 2))):
        k.fill(lock & (tube(k, dense([at(*a), at(*b)]), [1.1 * s] * 99) > 0), P["lacquer"][2])
    k.fill(lock & ~np.roll(lock, (1, 1), (0, 1)), P["lacquer"][3])
    lay(f, k, P["lacquer"][0])


def turf(f: Fx, x: float, y: float, s: float, rot: float, seed: int) -> None:
    """풀이 붙은 흙덩이"""
    for d in (-24, 4, 30):
        blade(f, *polar(x, y, s * 0.5, rot - 90 + d), s * 1.25, rot - 90 + d, 8, 1.1)
    rock(f, x, y, s, rot, seed, P["dirt"])


def hornbutt() -> list[Fx]:
    n = 12
    fs = frames(104, 72, n)
    cx, gy = 52, 66
    # 머리의 (y, 크기, 기울기)
    keys = [(100, 1, 0), (84, 1, 0), (62, 1.04, -4), (49, 1.06, -8), (47, 1.06, 5), (50, 1.05, 8), (52, 1.03, 4), (58, 1.0, 0), (72, 0.98, 0), (88, 0.95, 0), (99, 0.95, 0)]
    clods = [(-118, 1.12, 4.6), (-62, 1.1, 4.8), (-148, 0.86, 4), (-32, 0.86, 4.2), (-90, 0.95, 3.6), (-134, 1.02, 3.2), (-46, 1.02, 3.2)]
    for k, f in enumerate(fs):
        g = Fx(f.w, f.h)
        if k < len(keys):
            y, s, d = keys[k]
            hornpair(g, cx, y, s, d)
            if k in (2, 3):  # 받아 올리는 힘의 결
                for side in (-1, 1):
                    for dx, h in ((16, 24), (25, 34)):  # 곧게 세우면 창살로 보여 뿔을 따라 휜다
                        top = max(8, gy - 10 - h * (k - 1) * 0.72)
                        p = bez((cx + side * (dx - 6), gy - 6), (cx + side * (dx + 6), (gy + top) / 2 + 4), (cx + side * (dx - 2), top), 80)
                        g.put(tube(g, p, ws(80, spindle(2.2, 0.7))), WIND[1:], [0, 0.3, 0.55, 0.8])
        g.cut(g.Y > gy)
        over(f, g)
        if k == 3:
            bang(f, cx, 20, 17, (-165, -128, -90, -52, -15), 3.6, 0, 0.35)
        if k >= 2:
            t = k - 1.4
            for i, (a, v, r) in enumerate(clods):
                x = cx + 21 * v * cos(radians(a)) * (0.86 + 0.33 * t)
                y = gy - 2 + 24 * v * sin(radians(a)) * (0.42 * t + 0.28) * 1.45 + 1.95 * t * t
                if y < gy + 1:
                    turf(f, x, max(y, 9), r * (1 if k < 8 else 0.8), 40 * t * (1 if i % 2 else -1) + 30 * i, 1750 + i)
        z = (0.55, 0.85, 1.1, 1.1, 1, 0.92, 0.84, 0.8, 0.8, 0.72, 0.55, 0.36)[k]
        w = (0.62, 0.8, 0.96, 1.06, 1.1, 1.12, 1.12, 1.1, 1.08, 1.06, 1.06, 1.06)[k]
        items = [(cx + u * w, gy - r * z * 0.55, r * z) for u, r in ((-38, 4.4), (-29, 6), (-18, 5), (-8, 4), (4, 4.4), (15, 5), (27, 6.2), (37, 4.6))]
        if k >= 10:  # 양옆의 두 무더기만 남아 가라앉는다
            items = [(cx + u * 1.04, gy - 2.4, r * (1, 0.66)[k - 10]) for u, r in ((-37, 3), (-31, 4.4), (-25, 2.6), (24, 2.6), (30, 4.6), (36, 3))]
        dustline(f, items, 1741)
    return fs


# ---------- 소: 뿔로 쓸어 치기 ----------

def shadowhorn(f: Fx, cx: float, cy: float, a: float, far: float, w: float, dim: int) -> None:
    """부채의 살처럼 선 뿔의 그림자. a는 뿌리가 기운 각이고 끝은 나아가는 쪽으로 휜다. dim이 크면 지나간 자리에 남은 옅은 그림자다"""
    p = [polar(cx, cy, 12 + (far - 12) * t, a - 14 * sin(pi * t) + 26 * t * t - 90) for t in np.linspace(0, 1, 120)]
    k = Fx(f.w, f.h)
    on, u, s, _ = strip(k, p, ws(120, lambda t: w * (1 - t**1.7) ** 0.8 + 0.9))
    if dim:
        k.fill(on, P["night"][1 + dim])
        k.fill(on & (u > 0.35), P["night"][2 + dim])
        over(f, k)
        return
    k.fill(on, SHADE[0])
    k.fill(on & (u < -0.3), SHADE[2])
    for d in (13, 18, 23.4, 29.4):  # 뿔의 마디. 없으면 낫으로 보인다
        k.fill(on & (np.abs(s - d - 2 * u * u) < 0.8), P["night"][3])
    lay(f, k, P["fox"][2])


def hornsweep() -> list[Fx]:
    n = 11
    fs = frames(136, 72, n)
    cx, gy = 68, 68
    # 뿔의 (기운 각, 끝까지의 길이, 굵기). 뒤따르는 그림자 둘이 벌어졌다가 따라붙어 부채가 접힌다
    keys = [(-84, 34, 4.6), (-78, 52, 7), (-58, 61, 9), (-26, 65, 10), (14, 65, 10), (44, 62, 9), (60, 53, 7), (68, 40, 5), (72, 28, 3.4)]
    lag = [0, 8, 20, 26, 28, 26, 17, 9, 0]
    tufts = [(8, 9), (20, 11), (33, 9), (46, 12), (90, 12), (103, 9), (116, 11), (128, 9)]
    for k, f in enumerate(fs):
        if k < len(keys):
            a, far, w = keys[k]
            g = Fx(f.w, f.h)
            if 2 <= k <= 6:  # 뿔 끝이 그은 바깥 둘레
                lo = max(-80, a - lag[k] * 2.6)
                p = [polar(cx, gy + 5, far - 1.5, lo + (a + 24 - lo) * t - 90) for t in np.linspace(0, 1, 120)]
                g.put(tube(g, p, ws(120, spindle(3, 0.8))), [P["night"][3], P["night"][4], P["steel"][3], P["steel"][4]], [0, 0.25, 0.5, 0.75])
            for j in (2, 1):
                b = a - lag[k] * j
                if lag[k] and b > -92:
                    shadowhorn(g, cx, gy + 5, b, far * (1 - 0.05 * j), w * (1 - 0.24 * j), j)
            shadowhorn(g, cx, gy + 5, a, far, w, 0)
            g.cut(g.Y > gy)
            over(f, g)
            z = (0.6, 0.9, 1, 1, 1, 0.9, 0.8, 0.6, 0.4)[k]  # 뿌리에서 이는 흙먼지
            dustline(f, [(cx + d, gy - r * z * 0.6, r * z) for d, r in ((-10, 4), (-3, 5), (5, 4.6), (12, 3.4))], 1748)
        for i, (x, ln) in enumerate(tufts):  # 뿔이 지나가면 풀이 눕고 잘린다
            when = 1.2 + 4.6 * x / 136
            t = k - when
            for j, d in enumerate((-22, 0, 20)):
                if t < 0:
                    blade(f, x + (j - 1) * 2, gy, ln * (1 if j == 1 else 0.8), -90 + d, d * 0.5)
                elif k < 10:
                    blade(f, x + (j - 1) * 2, gy, 4.4 if k < 9 else 3, -90 + d + 14, 0)
            if t >= 0:
                q = 1 - 0.62 ** (t + 0.4)
                for j in (0, 1):
                    bx = x + (22 + 9 * j + (i * 5) % 7) * q
                    by = gy - 6 - (34 + 13 * ((i + j) % 3)) * q * (1 if j else 0.7) + 1.35 * t * t
                    if 7 < bx < 129 and 8 < by < gy - 3:
                        blade(f, bx, by, 11 * max(0.6, 1 - 0.06 * t), -30 + 62 * t + 90 * i + 50 * j, 34, 1.05)  # 짧고 굵으면 콩으로 보인다
    return fs


# ---------- 소: 워낭 소리가 들린다 ----------

def cowbell(f: Fx, x: float, y: float, s: float, deg: float, clap: float) -> None:
    """네모지게 벌어진 놋 워낭. (x, y)는 매달린 자리. 가죽 띠에 소의 귀에 핀 것과 같은 꽃 한 송이를 꽂았다"""
    at = place(x, y, s, deg)
    rope(f, smooth([at(-6, 9), at(-7.4, 3), at(0, -0.6), at(7.4, 3), at(6, 9)], 8), 2.2 * s, HIDE)
    block(f, [at(-9, 7), at(9, 7), at(13.4, 25), at(-13.4, 25)], BRASS)
    k = Fx(f.w, f.h)
    k.fill(shape(k, [at(5.6, 7.6), at(8.8, 7.6), at(13, 24.8), at(8.6, 24.8)]), BRASS[1])  # 접힌 옆면. 네모난 통으로 보이게 한다
    for u, v in ((-6, 10), (2.6, 10)):
        c = at(u, v)
        k.fill(np.hypot(k.X - c[0], k.Y - c[1]) < 0.9 * s, BRASS[0])
    k.fill(shape(k, [at(-7.6, 12), at(-5.4, 12), at(-7.6, 20), at(-10, 20)]), WHITE if s > 0.9 else BRASS[4])
    over(f, k)
    ball(f, *at(0, 25), 13.4 * s, 3.4 * s, BRASS[2:4], deg)  # 벌어진 아가리와 추
    k = Fx(f.w, f.h)
    u, v = turn(k, *at(0, 25), deg)
    k.fill(np.hypot(u / (11 * s), v / (2.1 * s)) < 1, P["lacquer"][0])
    over(f, k)
    rope(f, [at(clap * 0.6, 25.4), at(clap, 28.4)], 1.2 * s, BRASS[:3])
    ball(f, *at(clap, 29.6), 3 * s, 3 * s, BRASS[:4])
    if s > 0.6:
        blade(f, *at(7, 3), 8 * s, deg - 24, 40, 1.4)
        k = Fx(f.w, f.h)
        for i in range(5):
            c = polar(*at(7.4, 2.4), 2 * s, 72 * i + deg)
            k.fill(np.hypot(k.X - c[0], k.Y - c[1]) < 1.5 * s, PINK[2])
        c = at(7.4, 2.4)
        k.fill(np.hypot(k.X - c[0], k.Y - c[1]) < 0.9 * s, BRASS[3])
        lay(f, k, PINK[0])


def bellheard() -> list[Fx]:
    n = 12
    fs = frames(64, 64, n)
    cx = 32
    # (크기, 흔들린 각, 추의 자리). 더 키우면 듣는 이의 얼굴을 다 가린다
    keys = [(0.46, 0, 0), (0.68, 6, 0), (0.78, 22, -5), (0.78, -21, 5.4), (0.78, -9, 3), (0.78, 9, -2.4), (0.78, -4, 1.4), (0.78, 2, 0), (0.72, 0, 0), (0.56, 0, 0), (0.38, 0, 0)]
    for k, f in enumerate(fs):
        for born in (3, 6):  # 두 고리가 틈을 두고 뒤따른다. 겹치면 톱니처럼 보인다
            t = k - born
            if t < 0 or t > 6:
                continue
            r = 16 + 2.4 * t
            w = (2.3, 2.3, 2, 1.8, 1.6, 1.5, 1.4)[int(t)]
            half = (45, 45, 45, 45, 37, 26, 13)[int(t)]  # 넷으로 갈라져 양 끝이 가늘어지며 잦아든다
            if half == 45:
                loop(f, cx, 31, r, r, w, CALM, [0, 0.25, 0.5, 0.74])
                continue
            for a in (0, 90, 180, 270):
                p = [polar(cx, 31, r, a + 45 + half * q) for q in np.linspace(-1, 1, 90)]
                f.put(tube(f, p, ws(90, lambda q: w * min(1, 0.35 + 3 * min(q, 1 - q)))), CALM, [0, 0.25, 0.5, 0.74])
        if k < len(keys):
            s, d, c = keys[k]
            cowbell(f, cx, 31 - 17 * s, s, d, c)
    return fs


# ---------- 호랑이: 앞발 내리찍기 ----------

def tigerleg(f: Fx, x: float, y: float, top: float, q: float = 1) -> None:
    """top 높이의 구름에서 내려온 둥근 앞발. (x, y)는 발바닥이 닿는 자리, q는 눌린 정도"""
    wide = (2 - q) ** 0.7
    at = lambda u, v: (x + u * wide, y + v * q)  # noqa: E731
    k = Fx(f.w, f.h)
    if y - 13 > top:
        rope(k, [(x, top), at(0, -20), at(0, -13)], [9.4, 9.8, 13], TIGER, None)
    ball(k, *at(0, -11.6), 17 * wide, 10 * q, TIGER, 0, None)
    on = k.a[..., 3] > 0
    for side in (-1, 1):  # 줄무늬는 옆에서 안으로 뾰족해진다
        for i, v in enumerate((-12.6, -20.6, -28, -35.4, -42.8, -50.2, -57.6)):
            e = 15.6 if i == 0 else 10
            p = dense([at(side * e, v), at(side * (e - 7.6), v + 2.4)])
            k.fill(on & (tube(k, p, ws(len(p), lambda t: 2.1 - 1.6 * t)) > 0), P["hair"][0])
    k.cut(k.Y < top - 2)
    lay(f, k)
    for u, v in ((-13, -6), (13, -6), (-4.6, -4.8), (4.6, -4.8)):
        ball(f, *at(u, v), 5.7, 6.2 * q, FLUFF)


PADS = [(0, 5, 9, 7), (-8, 9, 5.6, 5), (8, 9, 5.6, 5)]
TOES = [(-19, -2.6, 4.8, 6.4), (-7, -11.4, 4.9, 6.8), (7, -11.4, 4.9, 6.8), (19, -2.6, 4.8, 6.4)]


def pawprint(f: Fx, x: float, y: float, s: float, deep: float) -> None:
    """바닥에 눌린 발바닥 자국. deep이 줄면 흙이 메워진다"""
    k = Fx(f.w, f.h)
    on = np.zeros(k.X.shape, bool)
    for u, v, a, b in PADS + TOES:
        g = deep if deep < 1 else 1
        on |= np.hypot((k.X - x - u * s) / (a * s * g), (k.Y - y - v * s * 0.6) / (b * s * 0.62 * g)) < 1
    on = trim(on)
    k.fill(on, P["dirt"][1])
    k.fill(on & ~np.roll(on, (2, 1), (0, 1)), P["dirt"][0])  # 왼쪽 위 벽은 그늘, 오른쪽 아래 벽은 빛
    k.fill(on & ~np.roll(on, (-1, -1), (0, 1)), P["dirt"][3])
    lay(f, k, P["dirt"][4])


def pawdrop() -> list[Fx]:
    n = 12
    fs = frames(88, 72, n)
    cx, gy = 44, 59
    # 앞발의 (y, 눌림). 팔이 끊긴 자리를 보이지 않으려고 구름에서 나왔다가 구름으로 돌아간다
    keys = {0: (24, 1), 1: (40, 1), 2: (gy + 7, 0.8), 3: (gy + 7, 0.92), 4: (gy + 4, 1), 5: (46, 1), 6: (32, 1), 7: (21, 1)}
    puffs = [(-17, 2, 5.4), (17, 2.4, 5.2), (-9, -1.4, 6.6), (9, -1, 6.8), (0, -0.4, 6.4), (-24, 4, 3.4), (24, 4.2, 3.6)]
    for k, f in enumerate(fs):
        if k >= 2:
            pawprint(f, cx, gy, 0.96, (1, 1, 1, 1, 1, 1, 1, 0.86, 0.68, 0.5)[k - 2])
        if 2 <= k <= 8:  # 둘레로 밀려나는 흙먼지
            t = k - 2
            z = (0.9, 1.1, 1, 0.85, 0.66, 0.46, 0.28)[t]
            r = 26 + 9 * (1 - 0.6 ** (t + 0.4))
            back = [(cx + r * cos(radians(a)), gy + 3 + r * 0.26 * sin(radians(a)) - 1.1 * t, q * z) for a, q in ((200, 5.4), (222, 4.4), (318, 4.4), (340, 5.6))]
            dustline(f, back, 1761)
        if k == 2:
            bang(f, cx, gy + 2, 41, (-172, -156, -24, -8), 4.4, 0, 0.55)
        if k in keys:
            y, q = keys[k]
            if k == 1:
                for dx, h in ((-22, 0), (22, 2)):
                    swish(f, (cx + dx * 0.9, 18 + h), (cx + dx, y - 3), 1.9, 0, WIND[1:])
            tigerleg(f, cx, y, 12, q)
        if k <= 9:
            z = (0.8, 1, 1.06, 1, 1, 1, 1, 0.94, 0.7, 0.44)[k]
            g = Fx(f.w, f.h)
            puff(g, [(cx + u * z * 1.06, 11 + v * z, r * z) for u, v, r in puffs], POWDER, 1769, 1.6)
            lay(f, g, P["blue"][3])
        if 2 <= k <= 8:
            front = [(cx + r * cos(radians(a)), gy + 3 + r * 0.26 * sin(radians(a)) - 1.1 * t, q * z) for a, q in ((168, 5.8), (146, 4.2), (34, 4.2), (12, 5.8))]
            dustline(f, front, 1766)
    return fs


# ---------- 호랑이: 떡을 노리고 덮치기 ----------

def prowler(f: Fx, x: float, y: float, s: float, reach: float) -> None:
    """위에서 덮쳐 오는 범의 그림자. (x, y)는 머리의 가운데, reach는 앞발을 뻗은 정도"""
    at = place(x, y, s)
    k = Fx(f.w, f.h)
    k.fill(np.hypot((k.X - x) / (25 * s), (k.Y - y + 9 * s) / (15 * s)) < 1, SHADE[1])
    paws = []
    for side in (-1, 1):
        e = (side * (24 + 13 * reach), 4 + 9 * reach)
        p = smooth([at(side * 14, -8), at(side * (24 + 6 * reach), -7), at(*e)], 14)
        k.fill(tube(k, p, ws(len(p), lambda t: 8 * s)) > 0, SHADE[1])
        c = at(*e)
        k.fill(np.hypot((k.X - c[0]) / (10.4 * s), (k.Y - c[1]) / (7.8 * s)) < 1, SHADE[1])
        paws.append((side, e))
    on = k.a[..., 3] > 0
    stripe = [((-20, -16), (-12, -9)), ((20, -16), (12, -9)), ((-9, -24), (-6, -15)), ((9, -24), (6, -15)), ((0, -25), (0, -17))]
    for side, e in paws:
        stripe += [((side * (abs(e[0]) - 9 - 5), e[1] - 17), (side * (abs(e[0]) - 6), e[1] - 9)), ((side * (abs(e[0]) + 7), e[1] - 10), (side * (abs(e[0]) - 1), e[1] - 5))]
    for a, b in stripe:
        p = dense([at(*a), at(*b)])
        k.fill(on & (tube(k, p, ws(len(p), spindle(2.5 * s, 0.4))) > 0), TIGER[1])
    lay(f, k, SHADE[0])
    for side, e in paws:
        for d in (-7.2, -2.4, 2.4, 7.2):  # 앞발마다 발톱 넷
            a, b = at(e[0] + d, e[1] + 5 - abs(d) * 0.2), at(e[0] + d * 1.3 - side * 1.6, e[1] + 14 - abs(d) * 0.3)
            p = dense([a, b])
            g = Fx(f.w, f.h)
            g.fill(tube(g, p, ws(len(p), lambda t: (1.9 - 1.3 * t) * s)) > 0, WHITE)
            lay(f, g, SHADE[0])
    k = Fx(f.w, f.h)
    for side in (-1, 1):
        c = at(side * 12, -12)
        k.fill(np.hypot(k.X - c[0], k.Y - c[1]) < 6 * s, SHADE[2])
        k.fill(np.hypot(k.X - c[0], k.Y - c[1]) < 3 * s, TIGER[1])
    k.fill(np.hypot((k.X - x) / (15 * s), (k.Y - y) / (12.6 * s)) < 1, SHADE[1])
    on = k.a[..., 3] > 0
    for a, b, w in (((0, -13), (0, -6), 2), ((-5, -12), (-3.4, -6.4), 1.7), ((5, -12), (3.4, -6.4), 1.7), ((-15, 1), (-9, 2.4), 1.8), ((15, 1), (9, 2.4), 1.8), ((-13.6, 6), (-8, 6), 1.7), ((13.6, 6), (8, 6), 1.7)):
        p = dense([at(*a), at(*b)])
        k.fill(on & (tube(k, p, ws(len(p), lambda t, w=w: w * s * (1.1 - 0.7 * t))) > 0), TIGER[2])
    lay(f, k, SHADE[0])
    for side in (-1, 1):
        g = Fx(f.w, f.h)
        g.fill(shape(g, [at(side * 2.4, -0.6), at(side * 5, -3.6), at(side * 10, -4.6), at(side * 8.6, 0), at(side * 5, 1.4)]), P["fire"][3])
        c = at(side * 6.4, -1.8)
        g.fill(np.hypot(g.X - c[0], g.Y - c[1]) < 1.2 * s, WHITE)
        lay(f, g, SHADE[0])
    g = Fx(f.w, f.h)
    for a, b in ((-1, -4), (1, 4)):
        p = bez(at(0, 5), at(b * 0.7, 8.6), at(b * 1.5, 6), 20)
        g.fill(tube(g, p, [0.8] * 20) > 0, TIGER[2])
    over(f, g)


def rake(f: Fx, side: int, lo: float, hi: float, w: float) -> None:
    """앞발 하나가 그은 발톱 자국 넷. side가 1이면 왼쪽 위에서 오른쪽 아래로"""
    for i in range(4):
        d = (i - 1.5) * 17
        a = (60 - side * (33 - 0.1 * d) + side * d * 0.82, 21 - d * 0.12 + abs(d) * 0.24)
        b = (60 + side * 27 + side * d * 0.82, 88 - abs(d) * 0.42 - d * 0.1)
        m = ((a[0] + b[0]) / 2 + side * 9, (a[1] + b[1]) / 2 - 6)
        p = bez(a, m, b, 160)
        p = p[int(lo * 159): max(int(hi * 159), int(lo * 159) + 2)]
        p = [q for q in p if 6 < q[0] < 114]
        if len(p) > 6:
            f.put(tube(f, p, ws(len(p), spindle(w, 0.6))), CLAW, [0, 0.16, 0.32, 0.46, 0.6, 0.76])


def cakepounce() -> list[Fx]:
    n = 12
    fs = frames(120, 96, n)
    # 그림자: (y, 크기, 뻗은 정도)
    cat = {0: (20, 0.42, 0), 1: (29, 0.74, 0.4), 2: (42, 1.08, 0.9), 3: (44, 1.12, 1), 4: (35, 0.94, 0.7), 5: (27, 0.7, 0.4), 6: (20, 0.46, 0.1), 7: (15, 0.28, 0)}
    one = {3: (0, 0.66, 4), 4: (0, 1, 4.2), 5: (0, 1, 3.2), 6: (0.05, 1, 2.6), 7: (0.2, 1, 2.3), 8: (0.4, 1, 2.1), 9: (0.6, 1, 1.9), 10: (0.76, 1, 1.7)}
    two = {4: (0, 0.66, 4), 5: (0, 1, 4.4), 6: (0, 1, 3.8), 7: (0.05, 1, 3.2), 8: (0.2, 1, 2.8), 9: (0.4, 1, 2.5), 10: (0.58, 1, 2.2), 11: (0.74, 1, 1.9)}
    for k, f in enumerate(fs):
        if k in cat:
            y, s, r = cat[k]
            if k in (1, 2):
                for dx, h in ((-48, 0), (-40, 7), (40, 5), (48, 0)):
                    swish(f, (60 + dx * s * 0.92, 5), (60 + dx * s, y - 4 - h), 1.7, 0, WIND[1:])
            prowler(f, 60, y, s, r)
        if k in one:
            rake(f, 1, *one[k])
        if k in two:
            rake(f, -1, *two[k])
        if k == 5:
            spark4(f, 60, 54, 13)
    return fs


# ---------- 호랑이: 떡을 꿀꺽 ----------

def beancake(f: Fx, x: float, y: float, s: float, deg: float) -> None:
    """팥고물을 두른 시루떡 한 모"""
    at = place(x, y, s, deg)
    k = Fx(f.w, f.h)
    top = shape(k, [at(-7, -4), at(1, -7.6), at(8, -4), at(0, -0.6)])
    left = shape(k, [at(-7, -4), at(0, -0.6), at(0, 6.6), at(-7, 3)])
    right = shape(k, [at(0, -0.6), at(8, -4), at(8, 3), at(0, 6.6)])
    k.fill(left, P["ivory"][3])
    k.fill(right, P["ivory"][2])
    k.fill(top, BEAN[2])
    v = turn(k, x, y, deg)[1] / s
    u = turn(k, x, y, deg)[0] / s
    low = np.where(u < 0, 3 + (u + 7) * 0.51, 6.6 - u * 0.45)
    k.fill((left | right) & (v > low - 2.4), BEAN[1])
    g = n2(1770, u / 1.3, v / 1.3)
    k.fill(top & (g > 0.6), BEAN[3])
    k.fill(top & (g < 0.3), BEAN[0])
    lay(f, k)


def beanbit(f: Fx, x: float, y: float, r: float) -> None:
    ball(f, x, y, r, r * 0.9, BEAN)


def tigermuzzle(f: Fx, x: float, y: float, s: float, gape: float, cheek: float) -> None:
    """허연 볼수염과 턱수염이 난 늙은 범의 입. gape는 벌린 정도(0~1), cheek은 볼이 부푼 정도"""
    at = place(x, y, s)
    g = 15 * gape
    k = Fx(f.w, f.h)  # 뒤에 비치는 주황 볼과 줄무늬
    for side in (-1, 1):
        ball(k, *at(side * (13 + 2 * cheek), 1 + g * 0.3), (10 + 3.4 * cheek) * s, (11 + g * 0.3 + 1.6 * cheek) * s, TIGER, 0, None)
    ball(k, *at(0, -8), 14.6 * s, 11 * s, TIGER, 0, None)
    on = k.a[..., 3] > 0
    for u, w in ((0, 2), (-4.4, 1.5), (4.4, 1.5)):  # 이마의 줄무늬
        p = dense([at(u, -19.6), at(u * 0.7, -14.6 + abs(u) * 0.2)])
        k.fill(on & (tube(k, p, ws(len(p), lambda t, w=w: w * s * (1 - 0.7 * t))) > 0), P["hair"][0])
    for side in (-1, 1):
        for v, ln in ((-4, 7), (2.4, 8), (8.6, 7)):
            e = 24 + 5 * cheek
            p = dense([at(side * e, v + g * 0.3), at(side * (e - ln), v + 1 + g * 0.3)])
            k.fill(on & (tube(k, p, ws(len(p), lambda t: (2.1 - 1.5 * t) * s)) > 0), P["hair"][0])
    lay(f, k)
    for side in (-1, 1):  # 눈. 없으면 주둥이만 떠다닌다. 벌릴 때는 휘둥그렇고 씹을 때는 웃는다
        c = at(side * 8.4, -10)
        k = Fx(f.w, f.h)
        if gape > 0.5:
            k.fill(np.hypot(k.X - c[0], k.Y - c[1]) < 2.8 * s, P["fire"][4])
            lay(f, k)
            f.fill(np.hypot(f.X - c[0] + 0.8, f.Y - c[1] - 0.2) < 1.3 * s, INK)
        else:
            p = bez((c[0] - 3.4 * s, c[1] + 1.4 * s), (c[0], c[1] - 3.6 * s), (c[0] + 3.4 * s, c[1] + 1.4 * s), 30)
            k.fill(tube(k, p, [0.85] * 30) > 0, INK)
            over(f, k)
    k = Fx(f.w, f.h)  # 턱과 수염
    ball(k, *at(0, 6 + g), 10.5 * s, 5.6 * s, FLUFF, 0, None)
    for u, ln in ((-6, 5), (-2, 8), (2.4, 8), (6, 5)):
        rope(k, [at(u, 8 + g), at(u * 0.8, 9 + g + ln)], [2.8 * s, 0.8 * s], FLUFF, None)
    lay(f, k)
    if gape > 0.12:
        k = Fx(f.w, f.h)
        c = at(0, 3 + g * 0.5)
        hole = np.hypot((k.X - c[0]) / (10 * s), (k.Y - c[1]) / ((3 + g * 0.62) * s)) < 1
        k.fill(hole, P["lacquer"][0])
        t = at(0, 4 + g)
        k.fill(hole & (np.hypot((k.X - t[0]) / (7 * s), (k.Y - t[1]) / (5 * s)) < 1), PINK[1])
        k.fill(hole & (np.hypot((k.X - t[0] + s) / (4.6 * s), (k.Y - t[1] + 1.4 * s) / (2.6 * s)) < 1), PINK[2])
        lay(f, k)
        for side in (-1, 1):
            block(f, [at(side * 7.4, 0), at(side * 3.6, 0), at(side * 5.2, 7.4)], [P["ivory"][1], P["ivory"][2], P["ivory"][3], WHITE, WHITE])
    k = Fx(f.w, f.h)
    for side in (1, -1):
        ball(k, *at(side * 6.2, -1.4), (7.8 + 1.4 * cheek) * s, (6 + cheek) * s, FLUFF, 0, None)
    lay(f, k)
    k = Fx(f.w, f.h)
    for u, v in ((-8.6, -1), (-6, 1.4), (8.6, -1), (6, 1.4)):
        k.px(*at(u, v), P["ivory"][0])
    over(f, k)
    block(f, [at(-4.4, -7), at(4.4, -7), at(3, -3.6), at(0, -1.6), at(-3, -3.6)], [PINK[0], PINK[1], PINK[2], PINK[3], PINK[3]])


def cakegulp() -> list[Fx]:
    n = 12
    fs = frames(64, 56, n)
    cx, cy = 34, 22
    # 입: (크기, 벌림, 볼)
    keys = [(0.5, 0.3, 0), (0.8, 0.8, 0), (0.92, 1, 0), (0.94, 1, 0), (0.9, 0, 1), (0.88, 0.1, 1.2), (0.9, 0, 1), (0.9, 0, 0.6), (0.9, 0, 0.1), (0.76, 0, 0), (0.54, 0, 0), (0.34, 0, 0)]
    cake = {0: (9, 14, 0.76, -20), 1: (13, 13, 0.92, 10), 2: (23, 21, 0.96, 40), 3: (34, 31, 0.8, 70)}
    bits = [(150, 31, 2.4), (30, 31, 2.5), (124, 27, 2), (92, 22, 1.8), (58, 27, 2.2)]
    for k, f in enumerate(fs):
        s, g, c = keys[k]
        tigermuzzle(f, cx, cy + 8 * (1 - s), s, g, c)
        if k in cake:
            x, y, z, d = cake[k]
            if k in (0, 1, 2):
                swish(f, (max(3, x - 20), y - 5), (x - 7, y - 2), 1.8, -2, WIND[1:])
            beancake(f, x, y, z, d)
        if k == 4:
            for a in (-152, -132, -48, -28):
                x0, y0 = polar(cx, cy + 4, 23, a)
                x1, y1 = polar(cx, cy + 4, 29, a)
                swish(f, (x0, y0), (min(61, x1), y1), 2.2, 0, SPARK)
        if k in (4, 5):  # 입가로 튄 팥고물. 얼굴에 얹으면 점으로 보여 곧바로 밖으로 나간다
            t = k - 4
            for a, v, r in bits:
                q = 1 - 0.18 ** (t + 1)
                x, y = cx + v * q * cos(radians(a)), cy + 7 + v * q * sin(radians(a)) * 0.9 + 1.15 * t * t
                if y < 52 and 4 < x < 60:
                    beanbit(f, x, y, r)
    return fs


# ---------- 토끼: 커다란 떡메 ----------

def maul(f: Fx, x: float, y: float, s: float, deg: float, q: float = 1) -> None:
    """커다란 떡메. (x, y)는 떡을 치는 면의 가운데, 자루는 왼쪽으로 뻗는다"""
    base = place(x, y, s, deg)
    at = lambda u, v: base(u * (2 - q) ** 0.4, v * q)  # noqa: E731
    on, _, d = rope(f, [at(-12, -17), at(-46, -17)], [3.4 * s, 3 * s], WOOD)
    k = Fx(f.w, f.h)
    k.fill(on & (np.abs(d - d.max() * 0.93) < 2 * s), SASH[2])
    over(f, k)
    k = Fx(f.w, f.h)  # 통나무 머리. 위아래 면이 둥글다
    u, v = turn(k, x, y, deg)
    u, v = u / s / (2 - q) ** 0.4, v / s / q
    bow = 4.4 * np.sqrt(np.clip(1 - (u / 17) ** 2, 0, 1))
    body = (np.abs(u) < 17) & (v < bow - 3) & (v > -33 - bow * 0.2)
    lit = -u / 17 * 0.62 + 0.5 * np.sqrt(np.clip(1 - (u / 17) ** 2, 0, 1)) + 0.05
    shade(k, body, lit, WOOD, [-0.2, 0.18, 0.55, 0.86])
    grain = body & (np.abs((u + 1.4 * np.sin(v / 6)) % 6.4 - 3.2) < 0.5) & (v % 15 > 4)
    k.fill(grain, WOOD[1])
    band = body & (np.abs(v + 17 - bow * 0.8) < 4.6)
    shade(k, band, lit, RICE, [-0.1, 0.24, 0.62])
    k.fill(band & (np.abs(v + 17 - bow * 0.8) > 3.7), RICE[0])
    lid = np.hypot(u / 17, (v + 33) / 5) < 1  # 나이테가 보이는 윗면
    e = np.hypot(u / 17, (v + 33) / 5)
    k.fill(lid, P["paper"][1])
    k.fill(lid & (e < 0.88), P["paper"][3])
    k.fill(lid & (np.abs(e - 0.56) < 0.1), P["paper"][1])
    k.fill(lid & (e < 0.2), P["paper"][1])
    k.fill(body & ~lid & (v > bow - 6.4) & (n2(1780, u / 3, v / 9) > 0.45), RICE[2])  # 밑에 묻은 떡
    lay(f, k)


def flourcrown(f: Fx, cx: float, gy: float, r: float, h: float, z: float, front: bool, k: int) -> None:
    """왕관처럼 둘러 솟은 떡가루. 밑동이 한 벽으로 이어져야 한다. 기둥을 따로 세우면 볼링 핀으로 보인다"""
    many = 8
    items = []
    for a in np.arange(4, 180, 13) if front else np.arange(184, 360, 13):
        c = abs(((a / 360 * many + 0.5) % 1) - 0.5) * 2  # 뿔의 가운데에서 0, 골에서 1
        hh = h * (0.2 + 0.8 * (1 - c) ** 1.4) * (1 - 0.62 * abs(sin(radians(a))) ** 3)  # 가운데가 높으면 맞는 이의 몸을 다 가린다. 양옆이 높은 왕관으로 둔다
        ca, sa = cos(radians(a)), sin(radians(a))
        m = max(2, int(hh / 4.4) + 1)
        for j in range(m):
            t = j / max(m - 1, 1)
            x = cx + (r + 9 * (hh * t / 32) ** 1.6) * ca
            size = z * (5 - 2.2 * t + (1.6 if j == m - 1 and c < 0.35 else 0))
            items.append((x, gy + r * 0.27 * sa - hh * t - size * 0.3, size))
    if k == 11:  # 고리째 두면 점만 남는다. 몇 무더기로 모여 가라앉는다
        items = [(cx + r * cos(radians(a)) + d, gy + r * 0.27 * sin(radians(a)) - m * 0.4, m) for a in ((22, 78, 140) if front else (200, 262, 322)) for d, m in ((-4, 2.2), (0, 3.2), (4.4, 2.4))]
    g = Fx(f.w, f.h)
    # 덩이마다 골을 내면 해골이나 구슬 목걸이로 보인다. 벽 전체를 한 덩이로 뭉쳐 밝히고 가장자리만 부슬부슬하게 한다
    X, Y = g.X + (n2(1791, g.X / 2.6, g.Y / 2.6) - 0.5) * 3, g.Y + (n2(1792, g.X / 2.6, g.Y / 2.6) - 0.5) * 3
    v = np.zeros(g.X.shape)
    for x, y, m in items:
        if m > 1:
            v += np.clip(1 - ((X - x) ** 2 + (Y - y) ** 2) / (1.6 * m) ** 2, 0, None) ** 2
    on = trim(v > 0.4)
    gy_, gx_ = np.gradient(np.sqrt(np.clip(v - 0.4, 0, 1.4)))
    lit = 0.5 * gx_ + 0.8 * gy_ + (n2(1793, g.X / 3, g.Y / 3) - 0.5) * 0.12
    tone = RICE if front else [P["rock"][5], *RICE[:3]]
    for c, m in ((tone[2], on), (tone[3], on & (lit > 0.03)), (tone[1], on & (lit < -0.1)), (tone[0], on & (lit < -0.24))):
        g.fill(m, c)
    if k >= 8:  # 고리째 줄이지 않고 군데군데 삭아 흩어진다
        g.cut(holes(g, 1795, 6) < (0.16, 0.32, 0.44, 0)[k - 8])
        g.clean(9)
    lay(f, g, P["ivory"][0])


def bigmallet() -> list[Fx]:
    n = 12
    fs = frames(104, 96, n)
    cx, gy = 56, 80
    # 떡메: (x, y, 크기, 기울기, 눌림)
    keys = {0: (36, 46, 0.5, -52, 1), 1: (46, 50, 0.8, -30, 1), 2: (cx, gy + 2, 1.06, 6, 0.86), 3: (cx, gy + 1, 1.04, 6, 0.95), 4: (cx - 1, gy - 8, 1, 2, 1), 5: (51, 58, 0.8, -12, 1), 6: (44, 46, 0.58, -26, 1), 7: (40, 40, 0.38, -38, 1)}
    # 가루의 왕관: (반지름, 높이, 덩이 크기)
    crown = {3: (26, 16, 0.84), 4: (29, 32, 0.92), 5: (31, 44, 0.94), 6: (33, 47, 0.9), 7: (34, 40, 0.84), 8: (35, 29, 0.76), 9: (35, 18, 0.66), 10: (36, 8, 0.58), 11: (36, 3, 0.5)}
    rings = {2: (28, 3.6), 3: (36, 4), 4: (42, 3.4), 5: (45, 2.6), 6: (47, 1.8), 7: (48, 1.2)}
    for k, f in enumerate(fs):
        c0 = 52
        if k in rings:
            r, w = rings[k]
            loop(f, c0, gy, r, r * 0.27, w, [P["blue"][3], P["blue"][4], P["steel"][4], WHITE], [0, 0.2, 0.44, 0.68])
        if k in crown:
            flourcrown(f, c0, gy, *crown[k], False, k)
        if k == 2:
            bang(f, cx, gy - 4, 44, (-176, -152, -128, -52, -28, -4), 5, 0, 0.5)
        if k in keys:
            x, y, s, d, q = keys[k]
            if k == 1:
                for dx in (-6, 6, 18):
                    swish(f, (x + 18 + dx, 8 + abs(dx)), (x + 20 + dx, 30), 2.2, 2, WIND[1:])
            maul(f, x, y, s, d, q)
        if 2 <= k <= 8:  # 눌려 납작해진 떡
            ball(f, cx, gy + 4, (22, 23, 20, 18, 16, 11, 6)[k - 2], (4.4, 4.8, 5.6, 6, 5.6, 4, 2.6)[k - 2], RICE)
        if k in crown:
            flourcrown(f, c0, gy, *crown[k], True, k)
    return fs


# ---------- 토끼: 떡가루 ----------

def flourcloud() -> list[Fx]:
    n = 12
    fs = frames(128, 64, n)
    cx, base = 64, 56
    # 별: (x, y, 크기, 돋는 때). 가루 띠를 따라 안에서 밖으로 돋는다. 여기저기 흩으면 어지럽다
    stars = [(52, 17, 7, 2), (84, 12, 9, 3), (33, 22, 9, 4), (103, 24, 8, 5), (18, 35, 8, 6), (113, 42, 9, 7)]
    jig = np.random.default_rng(1804).random((21, 3, 4))
    for k, f in enumerate(fs):
        go = 1 - 0.55 ** (k + 0.45)
        items = []
        # 은하수처럼 머리 위로 휘어 양옆으로 넓게 펴진다. 몸을 가리지 않고, 뭉게구름으로도 보이지 않는다
        for i in range(21):
            t = i / 10 - 1
            for m in range(3):
                a, b, c, d = jig[i, m]
                life = 5.2 + 5.6 * abs(t) + 2 * (d - 0.5)  # 가운데부터 성글어진다
                r = (5.8, 4.2, 3.2)[m] * (1 - 0.4 * abs(t)) * (0.75 + 0.5 * a) * float(np.clip((life - k) / 2.4, 0, 1)) * (0.8 + 0.2 * go)
                an = radians(80 * t * go)
                off = (3, 13, 18)[m] * (b - 0.5) * (0.5 + 0.5 * go)
                x = cx + (52 + off) * sin(an) + (2, 6, 9)[m] * (c - 0.5)
                y = base + 2 * (1 - go) - (45 + off * 0.4) * cos(an) + 0.25 * max(0, k - 5) ** 1.5  # 낮게 걸면 맞는 이의 콧수염으로 보인다
                if r > 2:
                    items.append((x, y, r))
        if items:  # puff로 칠하면 덩이마다 골이 져 밧줄처럼 보인다. 전체를 한 덩이로 밝힌다
            cloud(f, items, POWDER, 1802, len(items), 1.6)
        for x, y, r, born in stars:  # 가루가 별로 반짝인다
            t = k - born
            if 0 <= t < 6:
                spark4(f, x, y, r * (0.5, 0.9, 1, 0.66, 1, 0.55)[t], SPARK)
    return fs


# ---------- 토끼: 찰떡 ----------

def dough(f: Fx, blobs: Sequence[tuple[float, float, float, float]], necks: Sequence[tuple[Pt, Pt, float, float]] = ()) -> None:
    """말랑한 찰떡. 가까운 덩이끼리 서로 붙는다. blobs는 (x, y, 가로, 세로)"""
    v = np.zeros(f.X.shape)
    for x, y, a, b in blobs:
        v += np.clip(1 - ((f.X - x) / (a * 1.65)) ** 2 - ((f.Y - y) / (b * 1.65)) ** 2, 0, None) ** 2
    for (ax, ay), (bx, by), wa, wb in necks:
        d = np.array([bx - ax, by - ay])
        t = np.clip(((f.X - ax) * d[0] + (f.Y - ay) * d[1]) / max(1e-6, float(d @ d)), 0, 1)
        w = (wa + (wb - wa) * t - 0.6 * min(wa, wb) * np.sin(pi * t)) * 1.65
        v += np.clip(1 - ((f.X - ax - d[0] * t) ** 2 + (f.Y - ay - d[1] * t) ** 2) / w**2, 0, None) ** 2
    on = trim(v > 0.4)
    h = np.sqrt(np.clip(v - 0.4, 0, 0.7))
    gy, gx = np.gradient(h)
    lit = 0.55 * gx + 0.8 * gy
    k = Fx(f.w, f.h)
    k.fill(on, RICE[2])
    k.fill(on & (lit > 0.045), WHITE)
    k.fill(on & (lit < -0.05), RICE[1])
    k.fill(on & (lit < -0.16), RICE[0])
    lay(f, k)


def ricecakeup() -> list[Fx]:
    n = 12
    fs = frames(72, 72, n)
    cx, gy = 36, 62
    # 떡: (y, 가로, 세로)
    cake = {5: (gy - 6, 17, 6), 6: (gy - 12, 11.6, 12.4), 7: (gy - 7.4, 15, 8), 8: (gy - 8, 14.4, 8.6), 9: (gy - 8, 14.4, 8.4), 10: (gy - 6, 10.4, 6), 11: (gy - 4, 6.4, 3.8)}
    for k, f in enumerate(fs):
        if k == 0:
            dough(f, [(cx, 11, 7, 5)])
        elif k == 1:
            dough(f, [(cx, 11, 12, 5.6), (cx, 18, 8, 7)])
        elif k == 2:
            dough(f, [(cx, 11, 12, 5), (cx, 32, 9, 9)], [((cx, 12), (cx, 30), 8, 7)])
        elif k == 3:
            dough(f, [(cx, 10, 11, 4.6), (cx, 42, 10.4, 10.4)], [((cx, 12), (cx, 38), 6.4, 6)])
        elif k == 4:  # 목이 끊어져 위는 말려 오르고 아래는 떨어진다
            dough(f, [(cx, 10, 10, 4.4), (cx, 17, 3.2, 5)])
            dough(f, [(cx, 51, 10.6, 11), (cx, 39, 2.4, 4)])
        elif k in (5, 6):
            dough(f, [(cx, 9, (8, 4.6)[k - 5], (3.8, 2.6)[k - 5])])
        if k in cake:
            y, a, b = cake[k]
            if k in (5, 7, 8):
                r, w = {5: (23, 2.6), 7: (27, 2.2), 8: (30, 1.4)}[k]
                loop(f, cx, gy, r, r * 0.21, w, [P["fire"][2], P["fire"][3], P["fire"][4], WHITE], [0, 0.25, 0.5, 0.72])
            dough(f, [(cx, y, a, b)])
            if k >= 7:  # 손가락으로 누른 자국 같은 분홍 꽃 도장
                z = a / 15
                g = Fx(f.w, f.h)
                for i in range(5):
                    px, py = polar(cx, y - b * 0.3, 3.8 * z, -90 + 72 * i, 0.6)
                    g.fill(np.hypot(g.X - px, (g.Y - py) / 0.7) < 1.9 * z, PINK[2])
                g.fill(np.hypot(g.X - cx, g.Y - y + b * 0.3) < 1.1 * z, PINK[1])
                over(f, g)
        if k >= 7:
            t = k - 7
            for i, (dx, h) in enumerate(((-13, 25), (0, 33), (13, 24))):
                h *= (0.5, 0.85, 1, 0.9, 0.6)[t]
                y0 = gy - 19 - 4.6 * max(0, t - 1) + 4 * (t == 4)
                w = (2.2, 2.7, 2.8, 2.4, 1.9)[t]
                # 굽이치는 김. 곧으면 칼날로, 끝을 말면 물음표로 보인다
                p = dense([(cx + dx + 3.4 * sin(q * 7.4 + i * 2 + t * 0.9) * (0.45 + 0.55 * q), y0 - h * q) for q in np.linspace(0, 1, 60)], 0.6)
                f.put(tube(f, p, ws(len(p), spindle(w, 0.4))), WIND[1:], [0, 0.24, 0.48, 0.72])
        if k in (7, 8):
            spark4(f, 58, 44, (7, 5)[k - 7])
            spark4(f, 14, 48, (4.6, 7)[k - 7])
    return fs


EFFECTS: list[tuple[str, Callable[[], list[Fx]], int, tuple[int, int]]] = [
    ("heelbite", heelbite, 14, (72, 48)), ("laprush", laprush, 15, (144, 72)), ("overtake", overtake, 14, (80, 40)),
    ("hornbutt", hornbutt, 13, (104, 72)), ("hornsweep", hornsweep, 13, (136, 72)), ("bellheard", bellheard, 12, (64, 64)),
    ("pawdrop", pawdrop, 13, (88, 72)), ("cakepounce", cakepounce, 13, (120, 96)), ("cakegulp", cakegulp, 12, (64, 56)),
    ("bigmallet", bigmallet, 13, (104, 96)), ("flourcloud", flourcloud, 12, (128, 64)), ("ricecakeup", ricecakeup, 12, (72, 72)),
]


# ---------- 묶기 ----------

def build(only: Sequence[str] = ()) -> tuple[Image.Image, dict[str, dict[str, int]]]:
    strips, meta, y = [], {}, 0
    for name, fn, fps, (w, h) in EFFECTS:
        if only and name not in only:
            continue
        fs = fn()
        assert name not in meta, f"이름이 겹침: {name}"
        assert 8 <= len(fs) <= 12, f"프레임 수가 다름: {name} {len(fs)}"
        row = Image.new("RGBA", (w * len(fs), h), (0, 0, 0, 0))
        for i, f in enumerate(fs):
            im, lost = f.out()
            assert im.size == (w, h), f"크기가 다름: {name} {im.size}"
            assert lost == 0 or only, f"프레임 밖으로 잘림: {name} {i}번 {lost}px"
            if lost:
                print(f"프레임 밖으로 잘림: {name} {i}번 {lost}px")
            assert im.getbbox(), f"빈 프레임: {name} {i}"
            row.paste(im, (i * w, 0))
        strips.append(row)
        meta[name] = {"x": 0, "y": y, "w": w, "h": h, "frames": len(fs), "fps": fps}
        y += h
    im = Image.new("RGBA", (max(r.width for r in strips), y), (0, 0, 0, 0))
    for r, m in zip(strips, meta.values()):
        im.paste(r, (0, m["y"]))
    return im, meta


def main() -> None:
    im, meta = build()
    bad = off_palette(im)
    assert not bad, f"공용 색이 아님: {bad}"
    alpha = {a for a, n in enumerate(im.getchannel("A").histogram()) if n}
    assert alpha <= {0, 255}, f"반투명 픽셀: {alpha}"
    assert im.width <= 2048 and im.height <= 2048, f"휴대폰 텍스처 한도를 넘음: {im.size}"
    save(im, "fx17.png", meta)
    print(f"fx17.png {im.width}x{im.height}, 효과 {len(meta)}개")


if __name__ == "__main__":
    main()
