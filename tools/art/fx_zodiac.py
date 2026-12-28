"""아홉째 지역(연 언덕, 긴 대청마루, 윷판 벌판, 털실 뒷마당)의 효과 애니메이션 → fx13.png

python3 fx_zodiac.py

- 형식과 화풍은 fx_foes.py와 같다. 한 줄에 효과 하나, 반투명 없음.
- 방향이 있는 효과는 왼쪽에서 오른쪽으로 친다.
- 털실은 굵은 가닥과 길이 방향의 밝은 결로 나타낸다. 비스듬한 꼬임을 넣으면 밧줄로 보인다.
"""
from __future__ import annotations

import sys
from math import cos, pi, radians, sin
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fx import FIRE, M, WHITE, Fx, Pt, bez, dense, polar, spindle, ws  # noqa: E402
from fx_deep import bang, place, swish  # noqa: E402
from fx_foes import WIND, frames, helix, lay, n2, puff, rock, shade, strip, tube, turn  # noqa: E402
from fx_pass import loop, over  # noqa: E402
from fx_swamp_shore import drop  # noqa: E402
from fx_vale import fan, shape, spin  # noqa: E402
from pix import INK, PAL as P, off_palette, save  # noqa: E402

BREEZE = [P["blue"][3], P["blue"][4], P["steel"][4], WHITE]
# 색동. 한 빛깔마다 그늘, 바탕, 빛
SAEK = [(P["red"][1], P["red"][2], P["red"][3]), (P["brass"][1], P["brass"][2], P["brass"][3]), (P["teal"][0], P["teal"][1], P["teal"][2]),
        (P["blue"][1], P["blue"][2], P["blue"][3]), (P["ivory"][1], P["ivory"][2], P["ivory"][3])]
COTTON = [P["ivory"][0], P["ivory"][1], P["ivory"][2], P["ivory"][3], WHITE]
CREAM = [P["ivory"][1], P["ivory"][2], P["ivory"][3], WHITE]
CORAL = [P["red"][1], P["red"][2], P["red"][3], P["skin"][3]]
SKY = [P["blue"][1], P["blue"][2], P["blue"][3], P["blue"][4]]
SUNNY = [P["brass"][1], P["brass"][2], P["brass"][3], P["fire"][4]]
WOOD = [P["dirt"][1], P["dirt"][2], P["dirt"][3], P["dirt"][4], P["dirt"][5]]
SMOKE = [P["ivory"][1], P["ivory"][2], P["ivory"][3], WHITE]
DUST = [P["dirt"][3], P["dirt"][4], P["dirt"][5], P["paper"][3]]
JUICE = [P["red"][0], P["red"][1], P["red"][2], P["red"][3], P["skin"][3]]
BEAD = [P["red"][1], P["red"][2], P["red"][2], P["red"][3]]  # 즙 방울. 속이 희면 촛불로 보인다
SKIN = [P["purple"][1], P["purple"][2], P["purple"][3], P["purple"][4], WHITE]
PETAL = [P["rose"][0], P["rose"][1], P["rose"][2], P["glow"][0]]
MIST = [P["leaf"][3], P["leaf"][4], P["heal"][3], WHITE]
TEAR = [P["blue"][2], P["blue"][3], P["foxfire"][2], P["foxfire"][3], WHITE]
SPARK = FIRE[3:]


# ---------- 도구 ----------

def part(p: Sequence[Pt], lo: float, hi: float) -> list[Pt]:
    """길의 lo~hi 토막"""
    n = len(p) - 1
    return list(p[max(0, round(lo * n)) : max(0, round(hi * n)) + 1])


def smooth(knots: Sequence[Pt], n: int = 24) -> list[Pt]:
    """점들을 부드럽게 잇는 길"""
    k = [knots[0], *knots, knots[-1]]
    out: list[Pt] = []
    for a, b, c, d in zip(k, k[1:], k[2:], k[3:]):
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(tuple(0.5 * (2 * b[i] + (c[i] - a[i]) * t + (2 * a[i] - 5 * b[i] + 4 * c[i] - d[i]) * t * t + (3 * b[i] - a[i] - 3 * c[i] + d[i]) * t**3) for i in (0, 1)))
    return out + [knots[-1]]


def wool(f: Fx, pts: Sequence[Pt], w: float, ramp: Sequence[str], taper: float = 0, edge: str | None = INK, over_: np.ndarray | None = None) -> np.ndarray:
    """굵은 털실. 밝은 결 두 줄이 길이를 따라 느리게 감긴다. over_는 자기 가닥 위에 다시 얹을 때 외곽선을 비울 자리"""
    p = dense(pts, 0.5)
    if len(p) < 3:
        return np.zeros(f.X.shape, bool)
    wid = ws(len(p), lambda t: w * min(1, 0.3 + min(t, 1 - t) / taper) if taper else w)
    k = Fx(f.w, f.h)
    on, u, s, lit = strip(k, p, wid)
    shade(k, on, lit, ramp[:3], [-0.1, 0.42])
    sway = 0.26 * np.sin(s / (w * 1.9))
    for c in (-0.42, 0.34):
        k.fill(on & (np.abs(u - c - sway) < 0.62 / w) & (lit > -0.05), ramp[3])
    if over_ is not None:
        keep = f.a.copy()
        lay(f, k, edge)
        back = over_ & ~on
        f.a[back] = keep[back]
    else:
        lay(f, k, edge)
    return on


def saekdong(f: Fx, x: float, ln: float, wave: Callable[[float], float], half: float, step: float = 4) -> None:
    """납작한 색동 띠. x는 앞 끝이고 왼쪽으로 ln만큼 끌린다. 세로줄로 찍고 뒤 끝을 제비꼬리로 갈라야 벌레로 보이지 않는다"""
    k = Fx(f.w, f.h)
    for i in range(int(round(ln))):
        t = i / ln
        y, slope = wave(t), (wave(t + 0.04) - wave(t - 0.04)) / (0.08 * ln)
        h = half * (0.6 + 0.4 * min(1, t * 3)) * (1 + 0.35 * abs(slope))
        notch = max(0, i - (ln - half * 1.5)) * 0.9
        lo, mid, hi = SAEK[int(i // step) % len(SAEK)]
        for j in range(int(np.ceil(y - h)), int(np.floor(y + h)) + 1):
            if abs(j - y) < notch:
                continue
            k.px(x - i, j, hi if j < y - h + 1.2 else lo if slope > 0.22 or j > y + h - 1 else mid)
    lay(f, k)


def spark4(f: Fx, x: float, y: float, r: float, ramp: Sequence[str] = SPARK) -> None:
    fan(f, x, y, [(a, r) for a in (0, 90, 180, 270)], max(1.5, r * 0.32), ramp, r * 0.3)


# ---------- 연 언덕: 바람과 색동 꼬리 ----------

def kitegust() -> list[Fx]:
    n = 11
    fs = frames(104, 64, n)

    def way(y: float, up: float, r: float, x1: float) -> list[Pt]:
        """왼쪽에서 휘어 들어와 끝이 돌돌 말리는 바람 길"""
        a = bez((3, y + 4), (30, y + up), (x1, y - r), 70)
        b = [polar(x1, y, r * (1 - 0.62 * t), -90 + 400 * t) for t in np.linspace(0, 1, 60)]
        return dense(a + b[1:], 0.7)

    ways = [(way(17, 16, 8, 80), 4.6), (way(36, -14, 10, 88), 6.4), (way(53, -16, 7, 74), 4.4)]
    grow = [(0, 0.3), (0, 0.56), (0, 0.82), (0, 1), (0.06, 1), (0.14, 1), (0.26, 1), (0.42, 1), (0.58, 1), (0.72, 1), (0.84, 1)]
    size = [0.8, 1, 1, 1, 1, 0.96, 0.86, 0.74, 0.6, 0.46, 0.34]
    # (나오는 때, 처음 자리, 빠르기, 물결의 때, 길이, 폭)
    tails = [(0, 20, 25, 10, 0.5, 0.4, 28, 3.3), (1, 12, 49, 9.4, -0.6, 1.9, 25, 3), (2, 16, 8, 8.6, 0.3, 3.4, 25, 3)]
    for k, f in enumerate(fs):
        lo, hi = grow[k]
        for i, (p, w) in enumerate(ways):
            late = 0.1 * i if k < 3 else 0
            seg = part(p, lo, max(0.12, hi - late))
            ww = ws(len(seg), spindle(w * size[k], 0.62))
            on, u, s, lit = strip(f, seg, ww)
            f.put(tube(f, seg, ww), BREEZE, [0, 0.22, 0.42, 0.66])
            if size[k] > 0.7:  # 굵은 결 안의 가는 골
                thick = np.clip(1 - np.abs(s / max(s.max(), 1) - 0.55) / 0.42, 0, 1)
                f.fill(on & (np.abs(u - 0.3) < 0.13) & (thick > 0.25), BREEZE[1])
        for i_, (born, x, y, vx, vy, ph, ln, w) in enumerate(tails):
            t = k - born
            if t < 0:
                continue
            z = 1 if k < 8 else (0.86, 0.66, 0.42)[k - 8]
            hx = min(x + vx * t, 99 - i_)
            cy = y + vy * t
            saekdong(f, hx, min(ln * z, hx - 2), lambda a: cy + 3.4 * z * min(1, hx / 24) * min(1, 0.3 + a * 1.4) * sin(ph + a * 5.4 - k * 1.5), w * (0.4 + 0.6 * z), max(2, 4 * z))  # noqa: B023
    return fs


# ---------- 끊긴 연줄과 연 그림자 ----------

SHADOW = [P["night"][0], P["night"][1], P["night"][2], P["night"][3], P["night"][4]]


def kite(f: Fx, x: float, y: float, s: float, deg: float, flat: float = 1, wave: float = 0) -> None:
    """방패연의 그림자. 살대와 가운데 구멍이 비친다. flat은 눕혀 보이는 정도"""
    u, v = turn(f, x, y, deg)
    u, v = u / s, v / (s * 1.22 * flat)
    v = v + 0.1 * (u * u - 0.4)  # 바람을 받아 휜 등
    rag = 0.05 * np.sin(u * 9 + wave)
    hole = np.hypot(u, v * 1.22) < 0.44  # 맞는 이의 얼굴이 이 구멍으로 보인다
    on = (np.abs(u) < 1 - 0.06 * np.abs(v)) & (v > -1) & (v < 1 + rag) & ~hole
    k = Fx(f.w, f.h)
    k.fill(on, SHADOW[1])
    k.fill(on & (u + v < -0.3), SHADOW[2])
    t = 0.75 / s
    bone = (np.abs(u) < t) | (np.abs(u - v) < t * 1.3) | (np.abs(u + v) < t * 1.3) | (np.abs(v) < t) | (v < -1 + t * 2.4)
    k.fill(on & bone, SHADOW[3])
    k.fill(on & (np.abs(np.hypot(u, v * 1.22) - 0.44) < t * 1.6), SHADOW[4])
    moon = (np.hypot(u, (v + 0.98) * 1.1) < 0.3) & (v > -0.96)
    k.fill(on & moon, SHADOW[4])
    k.fill(on & ((u < -1 + t * 1.8) | (v < -1 + t * 1.3)), SHADOW[4])
    lay(f, k, SHADOW[4])  # 먹선은 밤 배경에 묻힌다


def linesnap() -> list[Fx]:
    n = 12
    fs = frames(112, 96, n)
    a, b, m = (5, 90), (106, 8), (56, 49)
    cord = CREAM

    def tail(f: Fx, x: float, y: float, s: float, deg: float, ph: float) -> None:
        """연에 매달려 끌려가는 끊긴 줄. 두 가닥이면 다리로 보인다"""
        x0, y0 = place(x, y, s, deg)(0, 1.05)
        q = [(x0 + 3.4 * t * sin(t * 7 + ph) + t * t * 9 * (1 if deg > 0 else -1), y0 - 2 + t * min(17, s)) for t in np.linspace(0, 1, 30)]
        q = [(px, py) for px, py in q if py < 92]
        if len(q) > 5:
            wool(f, q, 1.15, cord, 0.2)

    # 연: (x, y, 크기, 기울기, 눕힘)
    keys = {3: (86, 15, 8, 30, 0.8), 4: (77, 23, 14.5, 26, 0.9), 5: (66, 35, 22, 19, 1), 6: (54, 47, 26, 7, 0.96), 7: (52, 52, 26, -3, 0.84), 8: (51, 43, 23.5, -10, 0.95), 9: (45, 34, 19, -20, 0.9), 10: (34, 23, 12, -30, 0.86), 11: (24, 13, 6.4, -40, 0.84)}
    for k, f in enumerate(fs):
        if k == 0:
            wool(f, dense([a, b]), 1.7, cord, 0.08)
        if k == 1:  # 팽팽하게 떨리다가 가운데 올이 풀린다
            wool(f, smooth([a, (38, 60), (56, 52), (74, 37), b]), 1.5, cord, 0.08)
            for d in (-9, 9):
                p = [(m[0] + 0.62 * d + t, m[1] + 0.8 * d - t * 0.81) for t in (-17, 17)]
                swish(f, p[0], p[1], 1.6, 0, BREEZE)
            for q, d in ((-3, 215), (3, 35)):
                f.put(tube(f, bez((m[0] + q, m[1] - q), polar(*m, 7, d - 20), polar(*m, 9, d - 60), 30), ws(30, lambda t: 1.3 * (1 - t) + 0.3)), CREAM[1:], [0, 0.3, 0.6])
            spark4(f, *m, 8)
        if 2 <= k <= 5:  # 두 토막이 튕겨 돌돌 말린다
            z = (1, 0.72, 0.46, 0.26)[k - 2]
            for (ex, ey), side in ((a, 1), (b, -1))[: 2 if k < 4 else 1]:  # 위 토막은 연이 물고 내려온다. 남기면 연 뒤로 토막토막 비어져 나온다
                tx, ty = ex + (m[0] - ex) * z, ey + (m[1] - ey) * z
                r = (5, 7, 6, 4)[k - 2]
                base = [(ex, ey), (ex + (tx - ex) * 0.5 - side * 5 * (1 - z), ey + (ty - ey) * 0.5 - side * 6 * (1 - z))]
                loop_ = [polar(tx, ty - side * r, r * (1 - 0.5 * t), side * 90 - side * 330 * t) for t in np.linspace(0, 1, 9)]
                wool(f, smooth([*base, *loop_], 10), 1.6 if k < 5 else 1.3, cord, 0.08)
        if k == 2:
            bang(f, *m, 27, range(0, 360, 30), 4.2, 7, 0.2)
        if k in keys:
            x, y, s, d, q = keys[k]
            if k in (4, 5):
                for dx, dy in ((4, -s * 1.5), (s * 0.8, -s * 1.1), (s * 1.35, -s * 0.5)):
                    if y + dy > 3 and x + dx < 104:
                        swish(f, (min(x + dx + 5, 108), max(3, y + dy - 11)), (x + dx, y + dy + 4), 1.8, 0, BREEZE)
            tail(f, x, y, s, d, k * 1.3)
            kite(f, x, y, s, d, q, k)
        if k in (6, 7, 8, 9):  # 연이 덮치며 깔고 앉은 바람이 양옆으로 말려 나온다
            r = (0, 5, 9, 12)[k - 6]
            for side in (-1, 1):
                x = 56 + side * (35 + r)
                p = smooth([(x - side * 11, 90), (x + side * 1, 88 - r * 0.3), (x + side * 6, 79 - r * 0.6), (x + side * 1.5, 73 - r * 0.7), (x - side * 2, 78 - r * 0.6)], 14)
                f.put(tube(f, p, ws(len(p), spindle((4.4, 4, 2.8, 1.7)[k - 6], 0.4))), BREEZE, [0, 0.22, 0.45, 0.7])
    return fs


# ---------- 얼레가 감는 실 ----------

def reelbody(f: Fx, x: float, y: float, s: float, deg: float, full: float) -> None:
    """네모난 나무 얼레. full은 감긴 실의 두께"""
    at = place(x, y, s, deg)
    k = Fx(f.w, f.h)
    k.fill(shape(k, [at(-0.16, -1.5), at(0.16, -1.5), at(0.16, 1.55), at(-0.16, 1.55)]), WOOD[2])
    lay(f, k)
    for u0 in (-0.78, 0.5):
        k = Fx(f.w, f.h)
        k.fill(shape(k, [at(u0, -0.9), at(u0 + 0.28, -0.9), at(u0 + 0.28, 0.9), at(u0, 0.9)]), WOOD[3])
        lay(f, k)
    if full > 0:
        k = Fx(f.w, f.h)
        w = 0.62 + 0.5 * full
        on = shape(k, [at(-w, -0.56), at(-w * 0.8, -0.66), at(w * 0.8, -0.66), at(w, -0.56), at(w, 0.56), at(w * 0.8, 0.66), at(-w * 0.8, 0.66), at(-w, 0.56)])
        u, v = turn(k, x, y, deg)
        k.fill(on, COTTON[2])
        k.fill(on & (v % 2.6 < 1), COTTON[1])
        k.fill(on & (v % 2.6 >= 1) & (np.abs(u) < w * s * 0.55), WHITE)
        lay(f, k)
    for v0 in (-1, 0.72):
        k = Fx(f.w, f.h)
        on = shape(k, [at(-1.02, v0), at(1.02, v0), at(1.02, v0 + 0.3), at(-1.02, v0 + 0.3)])
        k.fill(on, WOOD[2])
        k.fill(on & ~np.roll(on, (1, 1), (0, 1)), WOOD[4])
        lay(f, k)


def reelwind() -> list[Fx]:
    n = 12
    fs = frames(64, 64, n)
    c = 32
    # (바깥 반지름, 안쪽 반지름, 감긴 각, 얼레의 크기, 얼레에 감긴 두께)
    keys = [(30, 20, 60, 4.6, 0), (30, 12, 110, 5.2, 0), (30, 5, 160, 5.8, 0.1), (30, 5, 190, 6.2, 0.25), (29, 5, 205, 6.6, 0.45), (25.5, 6, 205, 7, 0.65), (20.5, 6, 190, 7.4, 0.85), (15, 7, 160, 7.8, 1)]
    for k, f in enumerate(fs):
        if k < len(keys):
            r1, r0, span, s, full = keys[k]
            for i in range(3):
                for j in (0, 1):  # 두 올씩 나란히 감긴다. 굵기가 일정해야 뿔이 아니라 실로 보인다
                    a0 = 40 + 70 * k + 120 * i - 15 * j
                    p = [polar(c, c, r1 - 1.6 * j - (r1 - r0) * t**1.6, a0 + span * t) for t in np.linspace(0, 1 - 0.05 * j, 120)]
                    wool(f, p, 1.25, CREAM, 0.12, P["ivory"][0])  # 먹선을 두르면 얼룩말 무늬가 된다
            reelbody(f, c, c, s, 40 + 95 * k, full)
        elif k == 8:
            fan(f, c, c, [(a, 25) for a in range(-60, 300, 30) if a % 90], 3, SPARK, 0, 0.6)
            reelbody(f, c, c, 9, 0, 1)
        else:
            z = (8, 6.4, 4.8)[k - 9]
            reelbody(f, c, c - (0, 3, 7)[k - 9], z, (10, 22, 34)[k - 9], 1)
            x, y = c, c - (0, 3, 7)[k - 9]
            ln = (15, 11, 7)[k - 9]
            p = [(x + z * 0.9 + t * ln * 0.75, y + 4 * sin(t * 5 + k) * (1 - 0.3 * t) + t * ln * 0.6) for t in np.linspace(0, 1, 30)]
            wool(f, p, 1.2, CREAM)
    return fs


# ---------- 딸꾹질 ----------

def fireball(f: Fx, x: float, y: float, r: float, deg: float, tail: float) -> None:
    """동글동글한 불방울. 꼬리는 한 갈래로 휘어야 손발로 보이지 않는다"""
    p = bez((x, y), polar(x, y, r * tail * 0.6, deg + 180), polar(x, y, r * tail, deg + 214), 40)
    f.put(tube(f, p, ws(40, lambda t: r * 0.8 * (1 - t) + 0.4)), FIRE[1:4], [0, 0.25, 0.6])
    e = 1 - np.hypot(f.X - x, f.Y - y) / r
    f.put(e, FIRE[1:], [0, 0.12, 0.3])
    c = polar(x, y, r * 0.18, deg)
    f.put(1 - np.hypot(f.X - c[0], f.Y - c[1]) / (r * 0.62), [P["fire"][4], WHITE], [0, 0.42])


def smokering(f: Fx, x: float, y: float, rx: float, ry: float, w: float, gaps: Sequence[tuple[float, float]] = ((0, 360),), ramp: Sequence[str] = SMOKE) -> None:
    """몽글몽글한 연기 고리. 매끈하면 쇠고리로 보인다"""
    blobs = []
    for a0, a1 in gaps:
        m = max(2, round((a1 - a0) / 360 * 9))
        for i in range(m):
            a = a0 + (a1 - a0) * i / (m if a1 - a0 >= 360 else max(1, m - 1))
            blobs.append((x + rx * cos(radians(a)), y + ry * sin(radians(a)), w * (1.12 if i % 2 else 0.9)))
    puff(f, blobs, ramp, 1911, 1.4)


def hiccup() -> list[Fx]:
    n = 9
    fs = frames(48, 40, n)
    cx = 27  # 꺼지는 자리가 칸의 가운데에 가까워야 맞는 이의 몸에서 꺼진다
    path = [(8, 29, 3.4, -58), (13, 14, 4.6, -50), (21, 10, 5.4, 6), (28, 18, 6, 58)]
    for k, f in enumerate(fs):
        if k < 4:
            x, y, r, d = path[k]
            if k == 0:  # 퐁 튀어나온 자리의 짧은 결
                for a in (-100, -20):
                    p0, p1 = polar(6, 31, 8, a), polar(6, 31, 13, a)
                    swish(f, p0, p1, 1.4, 0, SPARK)
            fireball(f, x, y, r, d, (1.6, 2.2, 2.1, 1.9)[k])
        if k == 4:
            fan(f, cx, 21, [(a, 13 if i % 2 else 9) for i, a in enumerate(range(0, 360, 36))], 3.6, FIRE[2:], 6)
        if k == 5:
            smokering(f, cx, 21, 8.4, 6.6, 4.4)
            smokering(f, cx, 21, 5.6, 4.2, 2, ramp=[P["fire"][1], P["fire"][2], P["fire"][3], P["fire"][4]])
        if k == 6:
            smokering(f, cx, 18, 11.4, 7.8, 3.6)
        if k == 7:
            smokering(f, cx, 14.5, 13, 7.6, 3.2, ((-60, 120), (150, 270)))
        if k == 8:
            smokering(f, cx, 11, 13.6, 6, 2.5, ((-30, 90), (150, 230)))
    return fs


# ---------- 비단 ----------

SILKS = [(P["red"][0], P["red"][1], P["red"][2], P["red"][3], P["glow"][0]), (P["blue"][0], P["blue"][1], P["blue"][2], P["blue"][3], P["blue"][4]),
         (P["brass"][0], P["brass"][1], P["brass"][2], P["brass"][3], P["fire"][4]), (P["water"][0], P["teal"][0], P["teal"][1], P["teal"][2], P["teal"][3])]


def silkband(f: Fx, pts: Sequence[Pt], prog: Sequence[float], half: Callable[[float], float], front: bool, length: float, turnlit: Callable[[float, float], float]) -> None:
    """세로로 선 비단 띠. 길 위의 점마다 세로줄을 찍고 무늬는 비단을 따라 이어진다"""
    k = Fx(f.w, f.h)
    done = np.zeros(k.X.shape)
    q_ = np.linspace(0, len(pts) - 1, len(pts) * 4)  # 세로줄이 한 칸도 건너뛰지 않게 촘촘히 잇는다
    base_ = np.arange(len(pts))
    xs, ys, ts = (np.interp(q_, base_, a) for a in ([p[0] for p in pts], [p[1] for p in pts], prog))
    for x, y, t in zip(xs, ys, ts):
        s = t * length
        h = half(t)
        if h < 0.6:
            continue
        i = int(round(x)) + M
        for j in range(int(np.ceil(y - h)), int(np.floor(y + h)) + 1):
            if not (0 <= j + M < k.X.shape[0] and 0 <= i < k.X.shape[1]):
                continue
            v = (j - y) / h
            d = 1 - abs(v)
            if d < done[j + M, i]:
                continue
            done[j + M, i] = max(d, 1e-3)
            sec = int(s // 34) % 4
            r = SILKS[sec]
            q, g = s % 34, j - y
            lit = turnlit(x, y)
            base = 1 if not front else (1 if lit < 0.3 else 2)
            c = r[base]
            if abs(g) > h - 1.4:
                c = r[3] if front else r[2]
            elif sec == 0:  # 모란 점
                m = np.hypot((q % 11) - 5.5, g)
                c = r[4] if m < 1.1 else r[3] if m < 2.7 else c
            elif sec == 1:  # 구름 줄
                m = g - 1.6 * sin(q * 0.75)
                c = r[4] if abs(m) < 0.75 else c
            elif sec == 2:  # 격자
                c = r[4] if (q + g) % 6 < 1 or (q - g) % 6 < 1 else c
            else:  # 세모 물결
                m = abs((q % 8) - 4) - 2
                c = r[4] if abs(g - m) < 0.8 else c
            if not front and c == r[4]:
                c = r[2]
            k.px(i - M, j, c)
    lay(f, k)


def silkwind() -> list[Fx]:
    n = 12
    fs = frames(80, 72, n)
    cx = 40
    # (감긴 앞 끝, 풀린 뒤 끝, 가로 반지름, 위 끝, 아래 끝, 폭)
    keys = [(0.2, 0, 33, 17, 58, 4), (0.45, 0, 34, 15, 59, 5), (0.74, 0, 34, 13, 60, 5.4), (1, 0, 33, 12, 60, 5.4), (1, 0, 26, 13, 59, 5.6), (1, 0, 20, 15, 58, 6), (1, 0, 23, 14, 59, 5.8), (1, 0, 19, 15, 58, 6),
            (1, 0.08, 30, 12, 60, 5.2), (1, 0.36, 34, 11, 58, 4.8), (1, 0.62, 34, 11, 56, 4.2), (1, 0.82, 33, 11, 52, 3.4)]
    for k, f in enumerate(fs):
        hi, lo, rx, y1, y0, h = keys[k]
        a0 = 0.5 * pi + 0.35 * k if k < 8 else 0.5 * pi + 2.6 + 0.2 * (k - 8)
        half = lambda t: h * min(1, 0.25 + (hi - t) * 9, 0.25 + (t - lo) * 9)  # noqa: B023, E731
        for front, pts, prog in helix(cx, y0, y1, rx, 5.4 if k < 9 else 6, 2.4, a0, lo, hi):
            silkband(f, pts, prog, half, front, 300, lambda x, y: 1 - abs((x - cx) / rx + 0.25) ** 2)  # noqa: B023
        if k in (5, 7):  # 조이는 순간. 바깥에서 허리를 누르는 휜 결이라야 밖으로 쏘는 빛으로 읽히지 않는다
            for side in (-1, 1):
                for r_, w_ in ((8, 2.4), (13, 1.6)):
                    p = [(cx + side * (rx + r_ - 5 * sin(pi * t)), 22 + 29 * t) for t in np.linspace(0, 1, 60)]
                    f.put(tube(f, p, ws(60, spindle(w_, 0.5))), SPARK, [0, 0.35, 0.65])
    return fs


# ---------- 딸기 즙 왕관 ----------

def snakeberry(f: Fx, x: float, y: float, r: float, deg: float, flat: float = 1) -> None:
    u, v = turn(f, x, y, deg)
    e = np.hypot(u / (r / flat**0.5), v / (r * flat))
    k = Fx(f.w, f.h)
    on = e < 1
    lit = -(u * 0.45 + v * 0.7) / r + 0.5 * np.sqrt(np.clip(1 - e * e, 0, 1))
    shade(k, on, lit, JUICE[1:4], [0.05, 0.75])
    for a, q in ((20, 0.6), (95, 0.62), (165, 0.6), (235, 0.5), (305, 0.55), (60, 0.15)):
        px, py = polar(x, y, r * q, a + deg)
        k.fill(np.hypot(k.X - px, k.Y - py) < 0.8, P["brass"][3])
    lay(f, k)
    for a in (-196, 16, -146, -34, -90):
        leaf(f, *polar(x, y, r * 0.82 * flat, deg - 90), r * (0.95 if a != -90 else 0.6), a + deg, 1, 0.3)


def leaf(f: Fx, x: float, y: float, ln: float, deg: float, face: float = 1, wd: float = 0.42) -> None:
    """톱니 잎. (x, y)는 잎자루 쪽 끝"""
    k = Fx(f.w, f.h)
    n = 5
    up, dn = [], []
    for i in range(n + 1):
        t = i / n
        h = ln * wd * sin(pi * min(t * 0.92 + 0.08, 1)) ** 0.8 * abs(face)
        up += [(x + ln * t, y - h * 0.72), (x + ln * min(1, t + 0.1), y - h)] if i < n else [(x + ln, y)]
        dn += [(x + ln * t, y + h * 0.72), (x + ln * min(1, t + 0.1), y + h)] if i < n else []
    on = shape(k, spin(up + dn[::-1], (x, y), deg))
    u, v = turn(k, x, y, deg)
    r = [P["leaf"][1], P["leaf"][2], P["leaf"][3], P["leaf"][4]] if face > 0 else [P["leaf"][2], P["leaf"][3], P["leaf"][4], P["heal"][3]]
    k.fill(on, r[1])
    k.fill(on & (v < 0), r[2])
    if ln > 6:
        k.fill(on & (np.abs(v) < 0.55), r[3])
    lay(f, k, P["leaf"][0])


def crownwall(f: Fx, cx: float, gy: float, rx: float, high: float, flare: float, front: bool) -> None:
    """튀어 오른 즙의 왕관. 뿔마다 끝에 방울이 맺힌다"""
    many = 8
    k = Fx(f.w, f.h)
    a_ = np.linspace(0, 180, 420) if front else np.linspace(180, 360, 420)
    ry = rx * 0.3
    tips = []
    for a in a_:
        c = ((a / 360 * many + 0.5) % 1) - 0.5
        spike = max(0, 1 - abs(c) * 2.6) ** 1.5
        h = high * (0.36 + 0.64 * spike)
        for t in np.linspace(0, 1, int(h * 2) + 6):
            o = rx + flare * t**1.7
            x = cx + o * cos(radians(a))
            y = gy + (ry + flare * 0.3 * t**1.7) * sin(radians(a)) - h * t
            lit = 0.52 - 0.45 * cos(radians(a)) * (1 if front else -1) - 0.45 * (1 - t) + 0.4 * spike * (t > 0.4)
            tone = (0 if lit < 0.12 else 1 if lit < 0.5 else 2 if lit < 1.12 else 3) if front else (0 if lit < 0.5 else 1)
            k.px(x, y, JUICE[tone + (1 if front else 0)] if tone < 4 else JUICE[4])
    for i in range(many):
        a = i * 360 / many
        if (0 <= a <= 180) == front:
            o = rx + flare
            tips.append((cx + o * cos(radians(a)), gy + (ry + flare * 0.3) * sin(radians(a)) - high, a))
    lay(f, k, JUICE[0])
    for x, y, a in tips:
        r = 2.6 if front else 2.0
        drop(f, x, y - 1, r, -90 + 22 * cos(radians(a)), BEAD, JUICE[0], 1.6)


def berryburst() -> list[Fx]:
    n = 11
    fs = frames(64, 56, n)
    cx, gy = 32, 46
    # 뜬 방울: (각도, 빠르기, 크기)
    fly = [(-160, 21, 2.4), (-134, 27, 2.8), (-112, 30, 2.2), (-72, 31, 2.6), (-48, 27, 2.8), (-22, 21, 2.3)]
    leaves = [(20, 24, -150, 9, 1), (44, 23, -30, 9, -1), (32, 14, -95, 10, 1), (12, 34, 170, 8, -1), (52, 34, 12, 8, 1)]
    crown = {2: (13, 12, 3), 3: (15, 23, 6), 4: (16.5, 27, 8.5), 5: (17.5, 23, 10), 6: (18.5, 13, 9.5)}
    for k, f in enumerate(fs):
        if k == 0:
            for dx in (-7, 7):
                swish(f, (cx + dx, 3), (cx + dx, 13), 1.6, 0, WIND[1:])
            snakeberry(f, cx, 19, 8, 8)
            continue
        if k > 7:  # 고인 즙이 통째로 줄면 방석으로 보인다. 작은 웅덩이 셋으로 갈라져 스민다
            for dx, dy, r in ((-15, 0.6, 7.5), (2, 2.2, 9), (17, 0, 5.6)):
                r *= (1, 0.72, 0.44)[k - 8]
                g = Fx(f.w, f.h)
                e = np.hypot((f.X - cx - dx) / r, (f.Y - gy - dy) / (r * 0.27 + 0.4))
                g.fill(e < 1, JUICE[1])
                g.fill(e < 0.78, JUICE[2])
                lay(f, g, JUICE[0])
        elif k >= 2:  # 바닥에 고이는 즙
            r = (0, 0, 16, 20, 23, 25, 26, 25)[k]
            flat = 0.27 if k < 7 else 0.2  # 두껍게 남으면 핏자국으로 보인다
            e = np.hypot((f.X - cx) / r, (f.Y - gy) / (r * flat)) + 0.24 * (n2(1931, f.X / 5, f.Y / 2) - 0.5)
            g = Fx(f.w, f.h)
            g.fill(e < 1, JUICE[1])
            g.fill(e < 0.84, JUICE[2])
            g.fill((e < 0.8) & (e > 0.6) & (f.Y < gy) & (f.X < cx + 4), JUICE[3])
            lay(f, g, JUICE[0])
        if k == 1:
            bang(f, cx, gy - 5, 24, (-170, -145, -118, -90, -62, -35, -10), 4, 0, 0.4)
            snakeberry(f, cx, gy - 5, 9.5, 0, 0.6)
        if k in crown:
            r, h, fl = crown[k]
            crownwall(f, cx, gy, r, h, fl, False)
            crownwall(f, cx, gy, r, h, fl, True)
        if 5 <= k <= 9:  # 뿔 끝에서 떨어져 나온 방울
            t = 0.8 + (k - 5) * 0.62
            for a, v, r in fly:
                x, y = cx + v * cos(radians(a)) * (0.7 + 0.24 * t), gy - 6 + v * sin(radians(a)) * 1.35 * t + 9.6 * t * t
                if y < gy + 1:
                    drop(f, min(max(x, 5), 59), max(y, 6), r * (1 if k < 9 else 0.8), 90 if t > 1.3 else a, BEAD, JUICE[0], 1.8)
        if k >= 2:
            for i, (x, y, a, ln, face) in enumerate(leaves):
                t = k - 2
                go = 1 - 0.55**(t + 0.6)
                px = 32 + (x - 32) * go * 1.15 + 2.4 * sin(t * 1.0 + i * 2)
                py = 30 + (y - 30) * go + 0.42 * max(0, t - 2) ** 1.7
                z = 1 if k < 8 else (0.9, 0.72, 0.5)[k - 8]
                if py < 50:
                    leaf(f, px - ln / 2 * cos(radians(a + 40 * t)), py - ln / 2 * sin(radians(a + 40 * t)), ln * z, a + 40 * t, face * (0.62 + 0.38 * cos(t * 1.1 + i)), 0.46)
    return fs


# ---------- 주사위 ----------

PIPS = {1: [(0, 0)], 2: [(-0.46, -0.46), (0.46, 0.46)], 3: [(-0.5, -0.5), (0, 0), (0.5, 0.5)], 4: [(-0.45, -0.45), (0.45, -0.45), (-0.45, 0.45), (0.45, 0.45)],
        5: [(-0.5, -0.5), (0.5, -0.5), (-0.5, 0.5), (0.5, 0.5), (0, 0)], 6: [(-0.45, -0.56), (0.45, -0.56), (-0.45, 0), (0.45, 0), (-0.45, 0.56), (0.45, 0.56)]}


def die(f: Fx, x: float, y: float, s: float, tip: float, yaw: float, roll: float, glow: int = 0) -> None:
    """상아 주사위. tip은 윗면이 보이게 숙인 각, yaw는 돌아앉은 각, roll은 화면에서 구른 각. glow면 점이 빛난다"""
    a, b, c = radians(yaw), radians(-tip), radians(roll)
    ry = np.array([[cos(a), 0, sin(a)], [0, 1, 0], [-sin(a), 0, cos(a)]])
    rx = np.array([[1, 0, 0], [0, cos(b), -sin(b)], [0, sin(b), cos(b)]])
    rz = np.array([[cos(c), -sin(c), 0], [sin(c), cos(c), 0], [0, 0, 1]])
    r = rz @ rx @ ry
    ax = np.eye(3)
    k = Fx(f.w, f.h)
    pips = []
    for i, (hi, lo) in enumerate(((3, 4), (6, 5), (1, 2))):
        for sign, num in ((1, hi), (-1, lo)):
            nrm = r @ (ax[i] * sign)
            if nrm[2] <= 0.03:
                continue
            p, q = ax[(i + 1) % 3], ax[(i + 2) % 3]
            at = lambda u, v: tuple((np.array([x, y, 0]) + s * (r @ (ax[i] * sign + p * u + q * v)))[:2])  # noqa: B023, E731
            lit = float(nrm @ np.array([-0.4, -0.72, 0.56]))
            face = shape(k, [at(-1, -1), at(1, -1), at(1, 1), at(-1, 1)])
            k.fill(face, WHITE if lit > 0.72 else P["ivory"][3] if lit > 0.42 else P["ivory"][2] if lit > 0.05 else P["ivory"][1])
            for u, v in PIPS[num]:
                w = 0.4 if num == 1 else 0.25 if num < 6 else 0.22
                dot = shape(k, [at(u + w * cos(t), v + w * sin(t)) for t in np.linspace(0, 2 * pi, 12, endpoint=False)])
                pips.append((dot, (P["red"][2] if num == 1 else INK) if not glow else (P["fire"][2], P["fire"][3])[glow - 1]))
    for dot, c_ in pips:
        k.fill(dot, c_)
    lay(f, k)


def diceroll() -> list[Fx]:
    n = 12
    fs = frames(72, 56, n)
    gy = 45
    # (x, y, 크기, 숙임, 돌아앉음, 구름)
    keys = [(14, 14, 7.4, 34, 40, -30), (18, 31, 8, 34, 40, 28), (21, 37, 8.6, 30, 42, 80), (29, 20, 8.6, 34, 48, 138), (38, 22, 8.6, 34, 46, 205), (43, 37, 8.8, 28, 44, 268), (46, 30, 8.8, 34, 45, 322), (47, 37, 9, 34, 45, 360), (47, 37, 9, 34, 45, 360), (47, 37, 9, 34, 45, 360), (57, 39, 6.2, 34, 45, 420), (65, 41, 3.8, 34, 45, 480)]
    for k, f in enumerate(fs):
        x, y, s, a, b, c = keys[k]
        if k in (1, 3, 4, 6):  # 지나온 길의 결
            px, py = keys[k - 1][:2]
            for d in (-4.5, 4.5):
                dx, dy = x - px, y - py
                m = np.hypot(dx, dy)
                nx, ny = -dy / m * d, dx / m * d
                swish(f, (px + nx - dx * 0.1, py + ny - dy * 0.1), (x + nx - dx * 0.45, y + ny - dy * 0.45), 1.6, 0, WIND[1:])
        for t0, x0 in ((2, 22), (5, 44)):  # 튕긴 자리
            t = k - t0
            if t == 0:
                bang(f, x0, gy + 3, 17, (-172, -150, -30, -8), 3.6, 0, 0.45)
            if 0 <= t < 3:
                loop(f, x0, gy + 4, 11 + 4.5 * t, 3 + 0.9 * t, 2 - 0.4 * t, WIND[1:], [0, 0.3, 0.55, 0.8])
        if k in (8, 9):  # 멈춘 주사위의 점이 번쩍인다
            fan(f, x, y, [(d, 23 - 2 * (k - 8)) for d in (-150, -115, -65, -30, 0, 180)], 3 - (k - 8), SPARK, 0, 0.6)
        die(f, x, y, s, a, b, c, {7: 1, 8: 2, 9: 1}.get(k, 0))
        if k in (8, 9, 10):  # 빛난 점이 떠올라 고리로 꺼진다
            t = k - 8
            for i, (dx, dy) in enumerate(((-29, -9), (-19, -22), (0, -28))):
                px, py = x + dx * (0.9 + 0.12 * t) - (6 if t == 2 else 0), y + dy - 2.4 * t
                r = (2.8, 3.3, 2.6)[t]
                e = np.hypot(f.X - px, f.Y - py)
                if t < 2:
                    f.fill(e < r + 0.9, P["fire"][2])
                    f.fill(e < r, P["fire"][3 + (t == 0)])
                else:
                    f.fill((e < r) & (e > r - 1.3), P["fire"][3])
    return fs


# ---------- 허물 두루마리 ----------

def skinroll(f: Fx, x: float, y0: float, y1: float, r: float, side: int) -> None:
    """둘둘 말린 허물. 위아래 끝에 말린 결이 보인다"""
    k = Fx(f.w, f.h)
    q = (k.X - x) / r
    bulge = r * 0.42 * np.sqrt(np.clip(1 - q * q, 0, 1))
    on = (np.abs(q) < 1) & (k.Y > y0 - bulge) & (k.Y < y1 + bulge)
    lit = 0.75 - np.abs(q + 0.35)
    shade(k, on, lit, SKIN[:4], [0.0, 0.32, 0.62])
    seam = np.abs((k.Y + 0.24 * (k.X - x) ** 2) % 5) < 1  # 말린 쪽은 비늘이 둥근 줄로 겹쳐 보인다
    k.fill(on & seam & (lit > 0.1), SKIN[0 if side < 0 else 1])
    top = np.hypot(q, (k.Y - y0) / (r * 0.42))
    k.fill(top < 1, SKIN[3])
    k.fill((top < 0.72) & (top > 0.42), SKIN[1])
    k.fill(top < 0.2, SKIN[0])
    lay(f, k)


def skinscroll() -> list[Fx]:
    n = 12
    fs = frames(96, 72, n)
    y0, y1 = 41, 64
    # (왼쪽 두루마리, 오른쪽 두루마리, 왼 굵기, 오른 굵기)
    keys = [(17, 17, 0, 7), (12, 28, 4, 7.4), (10, 50, 4, 6.6), (9, 72, 4, 5.6), (8, 86, 4, 4.6), (8, 87, 4, 4.4), (8, 87, 4, 4.4), (8, 87, 4, 4.4), (12, 82, 4.6, 4.8), (22, 72, 5.6, 5.8), (34, 60, 5.4, 5.4), (44, 51, 3.6, 3.6)]
    # 떠오르는 점무늬: (나오는 때, x, 크기, 흔들림)
    dots = [(2.6, 22, 4.6, 0), (3.4, 61, 6, 2), (3.8, 76, 4.8, 4), (4.8, 15, 5.4, 1), (5.2, 84, 5.2, 3), (6, 57, 4.6, 5), (6.4, 29, 4, 2.4)]  # 맞는 이의 얼굴 자리는 비운다
    for k, f in enumerate(fs):
        a, b, ra, rb = keys[k]
        z = 1 if k < 9 else (0.95, 0.8, 0.5)[k - 9]
        c = (y0 + y1) / 2
        ya, yb = c - (c - y0) * z, c + (y1 - c) * z
        if b - a > 6:
            g = Fx(f.w, f.h)
            wave = 1.6 * np.sin(f.X / 9 + k * 1.4) * np.clip(np.minimum(f.X - a, b - f.X) / 10, 0, 1)
            Y = f.Y - wave
            on = (f.X > a) & (f.X < b) & (Y > ya) & (Y < yb)
            u, v = f.X - 8, (Y - c)
            # 벗은 허물은 속이 비쳐 희끄무레하다. 겹쳐 난 비늘을 한 장씩 가른다
            dv = np.floor(v / 4)
            du = (u + 3 * (dv % 2) + 3) % 6 - 3
            seam = np.abs(v - dv * 4 - (3.3 - 0.33 * du * du)) < 0.62
            glint_ = np.cos(f.X / 9 + k * 1.4) > 0.5
            g.fill(on, P["steel"][4])
            g.fill(on & glint_, WHITE)
            g.fill(on & seam, SKIN[2])
            spot = np.hypot((u + 2) % 20 - 10, v)  # 등을 따라 늘어선 둥근 점무늬. 여기서 점이 떠오른다
            g.fill(on & (spot < 7.4), SKIN[1])
            g.fill(on & (spot < 6), SKIN[2])
            g.fill(on & (spot < 6) & seam, SKIN[1])
            g.fill(on & (spot < 3.2), P["foxfire"][1])
            g.fill(on & (spot < 2), P["foxfire"][3])
            hem = np.minimum(Y - ya, yb - Y)
            tear_ = 1.8 * n2(2041, u / 2.2, np.sign(v) * 9)
            g.fill(on & (hem < 4) & (hem > 3), SKIN[1])
            g.fill(on & (f.X > b - rb - 2.5), SKIN[1])
            g.cut(hem < tear_)  # 해진 가장자리
            lay(f, g)
        if ra:
            skinroll(f, a, ya, yb, ra, 1)
        skinroll(f, b, ya, yb, rb, -1)
        if k in (1, 2, 3):  # 좌르르 펼치는 결
            for y in (y0 + 3, y1 - 3):
                swish(f, (b + rb + 1, y - 4), (min(b + rb + 13, 93), y), 1.6, 0, WIND[1:])
        for born, x, r, ph in dots:
            t = k - born
            if t < 0 or t > 5.4:
                continue
            y = 44 - 7.6 * t
            px = x + 2.4 * sin(t + ph)
            q = r * min(1, 0.45 + t * 0.4) * (1 if t < 3.6 else 0.8 if t < 4.6 else 0.6)
            y = max(y, q + 3)
            e = np.hypot(f.X - px, f.Y - y)
            g = Fx(f.w, f.h)
            if t < 4.2:  # 금빛이면 엽전, 둥글게 음영을 주면 구슬로 읽힌다. 허물의 무늬 그대로 납작하게 둔다
                g.fill(e < q, SKIN[3])
                g.fill(e < q - 1.3, SKIN[1])
                g.fill(e < q * 0.58, P["foxfire"][2])
                g.fill(e < q * 0.36, WHITE)
            else:
                g.fill((e < q) & (e > q - 1.6), SKIN[3])
            lay(f, g, SKIN[0])
    return fs


# ---------- 맞았다는 도장 ----------

def seal(f: Fx, x: float, y: float, z: float) -> None:
    """놋고리와 색실 술을 단 붉은 도장. (x, y)는 찍는 면의 가운데"""
    k = Fx(f.w, f.h)
    X, Y = (k.X - x) / z, (k.Y - y) / z
    lit = 0.72 - np.abs(X / 12 + 0.36)
    for hw, top, bot, ramp in ((12, -5, 0, [P["lacquer"][0], P["lacquer"][1], P["red"][1], P["red"][2]]), (10, -17, -5, [P["red"][0], P["red"][1], P["red"][2], P["red"][3]])):
        q = X / hw
        bow = 2.4 * np.sqrt(np.clip(1 - q * q, 0, 1))
        on = (np.abs(q) < 1) & (Y > top - bow * 0.8) & (Y < bot + bow)
        shade(k, on, lit, ramp, [0.05, 0.34, 0.62])
    q = np.hypot(X / 10, (Y + 17) / 3)
    k.fill(q < 1, P["red"][3])
    lay(f, k)
    k = Fx(f.w, f.h)
    p = [(x + z * 4.4 * cos(a), y + z * (-21.4 + 4.2 * sin(a))) for a in np.linspace(0, 2 * pi, 60)]
    on, u, s, li = strip(k, p, [1.7 * z] * 60)
    shade(k, on, li, [P["brass"][0], P["brass"][1], P["brass"][2], P["brass"][3]], [0.0, 0.4, 0.75])
    lay(f, k)
    if z > 0.5:
        p = smooth([(x + 3.6 * z, y - 23 * z), (x + 9 * z, y - 23.6 * z), (x + 12.4 * z, y - 18 * z)], 12)
        wool(f, p, 1.1 * z, SKY)
        k = Fx(f.w, f.h)
        on = shape(k, [(x + 11.4 * z, y - 18 * z), (x + 13.6 * z, y - 18 * z), (x + 15.4 * z, y - 10 * z), (x + 10.4 * z, y - 10 * z)])
        k.fill(on, SKY[2])
        k.fill(on & (np.round(k.X) % 2 == 0), SKY[1])
        lay(f, k)


def rightmark(f: Fx, x: float, y: float, wear: float) -> None:
    """맞았다는 동그라미. 제 꼬리를 문 뱀이 둥근 테를 이룬다. wear만큼 테가 가늘어지며 끊긴다"""
    ink = [P["red"][1], P["red"][2], P["red"][3]]
    r, w = 16 + 9 * wear, 1 - wear * 0.66
    p = [polar(x, y, r, a) for a in np.linspace(-52, 268, 260)]
    k = Fx(f.w, f.h)
    on, u, s, _ = strip(k, p, ws(260, lambda t: w * (4.4 * min(1, 0.24 + 2.2 * t) ** 0.8)))
    k.fill(on, ink[1])
    k.fill(on & (np.abs(u) > 0.7), ink[0])
    if w > 0.6:  # 새겨 낸 비늘 결
        k.fill(on & (np.abs(u) < 0.62) & ((s + np.abs(u) * 5) % 7 < 2.4), ink[2])
        hx, hy = polar(x, y, r, 279)
        a, b = turn(k, hx, hy, 14)
        head = np.hypot(a / 7.2, b / (5.6 - 0.13 * a)) < 1
        k.fill(head, ink[0])
        k.fill(np.hypot(a / 6, b / (4.4 - 0.13 * a)) < 1, ink[1])
        k.fill(np.hypot(a - 1.2, b + 1.4) < 1.5, WHITE)
        k.px(*spin([(hx + 1.6, hy - 1.4)], (hx, hy), 14)[0], ink[0])
    if wear:
        a = np.degrees(np.arctan2(f.Y - y, f.X - x))
        k.cut((a + 20) % 72 < 72 * wear * 0.6)
    over(f, k)


def rightseal() -> list[Fx]:
    n = 10
    fs = frames(56, 56, n)
    cx, cy = 28, 32
    rings = {3: ((23, 2.4),), 4: ((25.4, 1.8),), 6: ((24, 2.2),), 7: ((25.8, 1.5),)}
    for k, f in enumerate(fs):
        if k < 2:
            y = (30, 38)[k]
            for dx in (-16, -20, 16, 20):
                swish(f, (cx + dx, y - (24 if abs(dx) == 16 else 18)), (cx + dx, y - 7), 1.6, 0, WIND[1:])
            seal(f, cx, y, (0.82, 0.96)[k])
            continue
        if k == 2:
            bang(f, cx, 40, 25, (-176, -152, -28, -4, 20, 160), 4.4, 0, 0.4)
            seal(f, cx, 46, 1.12)
            continue
        for r, w in rings.get(k, ()):
            loop(f, cx, 28 + (r < 25), r, r, w, [P["red"][1], P["red"][2], P["red"][3], P["glow"][0]], [0, 0.25, 0.5, 0.75])
        rightmark(f, cx, cy - 2, (0, 0, 0, 0, 0, 0.45, 0.8)[k - 3])
        if k in (3, 4):  # 도장은 멀어지며 비켜난다
            seal(f, (35, 43)[k - 3], (32, 18)[k - 3], (0.78, 0.42)[k - 3])
    return fs


# ---------- 윷 ----------

def yut(f: Fx, x: float, y: float, ln: float, w: float, deg: float, flat: bool, q: float = 1) -> None:
    """윷가락. flat이면 흰 배에 불로 지진 무늬가 보이고 아니면 둥근 등이 보인다. q는 이쪽으로 누워 짧아 보이는 정도"""
    u, v = turn(f, x, y, deg)
    half = ln * max(q, 0.4)
    k = Fx(f.w, f.h)
    on = (np.abs(u) < half) & (np.abs(v) < w * (1 - 0.34 * np.clip(np.abs(u) / half, 0, 1) ** 2.2))  # 배가 부르고 끝이 갸름하다
    side = -1 if cos(radians(deg)) >= 0 else 1  # 화면에서 위를 보는 쪽
    v = v * -side
    if flat:
        k.fill(on, P["paper"][3])
        k.fill(on & (v < -w * 0.35), WHITE)
        k.fill(on & (v > w * 0.52), WOOD[1])  # 살짝 보이는 나무껍질
        for c in (-0.56, 0, 0.56):
            a, b = u - c * half, v + w * 0.12
            m = w * 0.55
            k.fill(on & (np.minimum(np.abs(a - b), np.abs(a + b)) < 0.8) & (np.abs(a) < m) & (np.abs(b) < m), P["lacquer"][0])
    else:
        lit = -v / w
        shade(k, on, lit, [WOOD[0], WOOD[1], WOOD[2], WOOD[3]], [-0.5, 0.0, 0.5])
        k.fill(on & (np.abs(v + w * 0.1 + np.sin(u / 4)) < 0.5) & (np.abs(u) < half * 0.7), WOOD[0])
        k.fill(on & (np.abs(u) > half - 1.6), P["paper"][2])  # 잘린 마구리
    lay(f, k)


def yutthrow() -> list[Fx]:
    n = 12
    fs = frames(104, 96, n)
    # 가락마다 (꼭대기 x, 꼭대기 y, 떨어진 x, 떨어진 y, 처음 각, 도는 속도, 누운 각, 젖혀졌는가)
    # 도는 속도가 비슷하면 넷이 나란히 서서 글자 모양이 된다
    sticks = [(20, 29, 19, 81, -104, -50, -14, True), (42, 20, 41, 89, -94, 100, 4, False), (64, 21, 62, 79, -86, -20, -56, True), (84, 30, 85, 88, -76, 62, 12, True)]
    for k, f in enumerate(fs):
        if k == 1:
            bang(f, 52, 88, 26, (-172, -150, -30, -8), 4, 0, 0.35)
        if k in (1, 2, 3):  # 솟는 결. 저마다 휘어 갈라져야 창살로 보이지 않는다
            for i, (tx, ty, *_r) in enumerate(sticks):
                y0, y1 = ((84, 66), (82, 54), (66, 42))[k - 1]
                b = (tx - 52) * (0.25, 0.75, 1)[k - 1]
                p = bez((52 + (tx - 52) * 0.22, y0), (52 + b * 0.45, (y0 + y1) / 2 - 3), (52 + b * 0.9, y1), 60)
                f.put(tube(f, p, ws(60, spindle((2.4, 2.6, 1.9)[k - 1], 0.7))), WIND[1:], [0, 0.3, 0.55, 0.8])
        for i, (tx, ty, lx, ly, a0, sp, a1, fl) in enumerate(sticks):
            if k == 0:
                yut(f, 40 + 8 * i, 77 - (0, 2, 2, 0)[i], 15.5, 3.8, (-99, -93, -87, -81)[i], fl)
                continue
            hit = 7 + (0, 1, 0, 1)[i]
            if k < hit:
                t = k / hit
                x = 52 + (tx - 52) * min(1, 0.34 + t * 1.5) + (lx - tx) * max(0, t - 0.5) * 2 * 0.9
                up = 1 - (1 - min(1, t / 0.5)) ** 2 if t < 0.5 else 1 - ((t - 0.5) / 0.5) ** 2 * 0.9
                y = 76 + (ty - 76) * up
                d = a0 + sp * max(0, k - 1.6)
                if t > 0.6:  # 떨어지는 결
                    for dx in (-5, 5):
                        swish(f, (x + dx, max(2, y - 26)), (x + dx, y - 14), 1.6, 0, WIND[1:])
                yut(f, x, y, 15.5, 3.8, d, fl if (k + i) % 3 else not fl, 1 if k < 3 else (0.84, 1, 0.68, 0.94)[(k + i) % 4])
                continue
            t = k - hit
            if t == 0:
                bang(f, lx, ly + 2, 14, (-170, -145, -35, -10), 3, 0, 0.4)
            y = ly - 3 - (0, 5, 0, 0, 0)[min(t, 4)]
            z = 1 if k < 10 else (0.72, 0.42)[k - 10]
            yut(f, lx, y, 15.5 * z, 3.8 * z, a1 + (0, 5, 0, 0, 0)[min(t, 4)], fl)
            if 0 < t < 4:
                r = (0, 3.2, 2.8, 2)[t]
                for s in (-1, 1):
                    px = min(max(lx + s * (11 + 2 * t), 5), 99)
                    puff(f, [(px, ly + 3 - t, r), (px - s * r, ly + 4 - t, r * 0.7)], DUST, 1951 + i + s, 1.6)
    return fs


# ---------- 말굽 ----------

def shoeline(x: float, y: float, rx: float, ry: float) -> list[Pt]:
    """편자의 길. 앞이 위, 트인 쪽이 아래이고 뒤꿈치가 안으로 오므라든다"""
    out = []
    for a in np.linspace(124, 416, 260):
        c, s = cos(radians(a)), sin(radians(a))
        out.append((x + rx * c * (1 - 0.1 * max(0, s)), y + ry * s * (1.22 if s > 0 else 1)))
    return out


def ironshoe(f: Fx, x: float, y: float, rx: float, ry: float, w: float, thick: float) -> None:
    """커다란 쇠 편자. 발을 통째로 그리면 맞는 이를 다 가리므로 속이 빈 편자로 내리찍는다"""
    u = shoeline(x, y, rx, ry)
    q = max(0.5, (ry / rx) ** 0.5)
    k = Fx(f.w, f.h)
    side = np.zeros(k.X.shape, bool)
    for d in np.linspace(0, thick, max(2, int(thick * 2))):
        side |= tube(k, [(a, b + d) for a, b in u], [w * q] * 260) > 0
    k.fill(side, P["steel"][0])
    k.fill(side & (k.X < x - rx * 0.4), P["steel"][1])
    on, v, s, lit = strip(k, u, [w * q] * 260)
    shade(k, on, lit, [P["steel"][1], P["steel"][2], P["steel"][3], P["steel"][4]], [-0.15, 0.3, 0.75])
    for i in (28, 60, 92, 168, 200, 232):  # 못 구멍
        k.fill(np.hypot(k.X - u[i][0], (k.Y - u[i][1]) / q) < max(0.8, w * 0.3), P["night"][0])
    lay(f, k)


def strawbit(f: Fx, x: float, y: float, ln: float, deg: float) -> None:
    k = Fx(f.w, f.h)
    a, b = polar(x, y, ln / 2, deg), polar(x, y, ln / 2, deg + 180)
    v = tube(k, dense([a, b]), [1.05] * 99)
    k.fill(v > 0, P["brass"][2])
    k.fill((v > 0) & (turn(k, x, y, deg)[1] * (1 if cos(radians(deg)) > 0 else -1) < 0), P["brass"][3])
    lay(f, k, P["brass"][0])


def matbit(f: Fx, x: float, y: float, s: float, deg: float, q: float) -> None:
    """뜯긴 멍석 조각. 날줄 사이로 짚이 엮였다"""
    at = place(x, y, s, deg)
    k = Fx(f.w, f.h)
    for v0, u1, u2 in ((-0.62, -1.1, 1.5), (-0.2, -1.5, 1.1), (0.22, -1, 1.6), (0.64, -1.4, 1.2)):  # 낱낱이 삐져나온 짚 가닥
        k = Fx(f.w, f.h)
        a, b = at(u1, v0 * q), at(u2, v0 * q)
        v = tube(k, dense([a, b]), [max(1.0, 0.24 * s * q)] * 99)
        k.fill(v > 0, P["dirt"][4])
        k.fill(v > 0.45, P["paper"][3])
        lay(f, k, P["dirt"][1])
    for u0 in (-0.6, 0.55):  # 묶은 날줄
        f.fill(tube(f, dense([at(u0, -0.8 * q), at(u0, 0.82 * q)]), [0.75] * 99) > 0, P["dirt"][1])


def hoofstamp() -> list[Fx]:
    n = 12
    fs = frames(96, 72, n)
    cx, gy = 48, 58

    def mark(f: Fx, grow: float, fade: int) -> None:
        """땅에 눌린 편자 자국"""
        u = shoeline(cx, gy, 25 * grow, 7.4 * grow)
        g = Fx(f.w, f.h)
        e = np.hypot((f.X - cx) / (36 * grow), (f.Y - gy) / (11.4 * grow)) + 0.2 * (n2(1961, f.X / 6, f.Y / 2.4) - 0.5)
        if fade < 2:  # 흙은 자국의 둘레에만 둔다. 안쪽까지 메우면 맞는 이가 함지에 들어앉은 듯 보인다
            g.fill(e < 1, P["dirt"][2])
            g.fill(e < 0.9, P["dirt"][3])
            g.fill((e < 0.9) & (f.Y < gy - 6 * grow), P["dirt"][4])
            g.cut(np.hypot((f.X - cx) / 24, (f.Y - gy - 3) / 11) < 1)
        yy = lambda p, d: [(a, b + d) for a, b in p]  # noqa: E731
        w = (4, 4, 3.2, 2.2)[fade]
        g.fill(tube(g, yy(u, 1.4), [w + 0.7] * 260) > 0, P["dirt"][5 if fade < 2 else 4])
        g.fill(tube(g, u, [w] * 260) > 0, P["dirt"][0])
        g.fill(tube(g, yy(u, 1.4), [w - 1.6] * 260) > 0, P["dirt"][1])
        for i in (28, 60, 92, 168, 200, 232):
            if fade < 3:
                g.fill(np.hypot(g.X - u[i][0], g.Y - u[i][1]) < 1.1, INK)
        if fade == 3:  # 편자의 토막마다 끊기며 메워진다
            a = np.degrees(np.arctan2((f.Y - gy) * 25 / 7.4, f.X - cx))
            g.cut((a + 90 + 22) % 60 > 44)
        over(f, g)

    # 튀는 것: (각도, 빠르기, 크기, 갈래)
    fly = [(-158, 40, 4, "clod"), (-140, 46, 9, "straw"), (-126, 49, 6, "mat"), (-112, 46, 10, "straw"), (-124, 42, 3.4, "clod"), (-78, 47, 9, "straw"), (-66, 45, 4.4, "clod"), (-52, 50, 6.4, "mat"), (-38, 46, 10, "straw"), (-24, 41, 3.8, "clod")]
    for k, f in enumerate(fs):
        # 편자: (y, 가로, 세로, 굵기, 두께). 세워 보이다가 누우며 떨어지고, 찍은 뒤에는 도로 일어서며 멀어진다
        shoe = [(20, 14, 13, 4.2, 1), (34, 21, 12.5, 5.2, 2.6), (gy - 3, 25, 8, 5.2, 4), (gy - 3, 25, 8, 5.2, 3.4), (gy - 17, 21, 10, 4.8, 2.6), (22, 14, 10, 3.6, 1.4), (12, 7.4, 6.4, 2.2, 0.6)]
        if k >= 2:
            mark(f, 1 if k > 2 else 0.94, 0 if k < 9 else (1, 2, 3)[k - 9])
        if k < 2:
            y, r = shoe[k][:2]
            for dx in (-7, -3, 3, 7):
                swish(f, (cx + dx * 1.2 + (r if dx > 0 else -r), max(2, y - 20 - 4 * k)), (cx + dx * 1.2 + (r if dx > 0 else -r), y - (2 if abs(dx) > 5 else 8)), 1.9, 0, WIND[1:])
        if k == 2:
            bang(f, cx, gy, 45, (-176, -164, -148, -32, -16, -4), 5, 0, 0.42)
        if 3 <= k <= 10:
            t = (k - 2) * 0.36
            for i, (a, v, s, kind) in enumerate(fly):
                x = cx + v * cos(radians(a)) * (0.5 + 0.42 * t)
                y = gy - 6 + v * sin(radians(a)) * 1.35 * t + 21 * t * t
                y = min(y, gy + 4 + (i % 3) * 3)
                x, y = min(max(x, 12), 84), min(max(y, 10), 62)
                z = 1 if k < 9 else (0.8, 0.55)[k - 9]
                d = i * 47 + k * (38 if i % 2 else -44) * (y < gy + 3)
                if kind == "clod":
                    rock(f, x, y, s * z, d, 1970 + i, P["dirt"])
                elif kind == "straw":
                    strawbit(f, x, y, s * z, d)
                else:
                    matbit(f, x, y, s * z, d * 0.5, 0.55 + 0.45 * abs(cos(k * 0.8 + i)))
        if 2 <= k <= 8:  # 양옆으로 밀려나는 흙먼지
            t = k - 2
            r = (5, 7, 7, 6, 5, 3.8, 2.4)[t]
            for s in (-1, 1):
                x = cx + s * (30 + 1.7 * t)
                puff(f, [(x, gy + 3 - t * 0.7, r), (x - s * r, gy + 5 - t * 0.5, r * 0.75), (min(max(x + s * r * 0.9, 5), 91), gy + 5 - t * 0.4, r * 0.6)], DUST, 1985 + s, 2)
        if k < 7:
            y, rx, ry, w, thick = shoe[k]
            ironshoe(f, cx, y, rx, ry, w, thick)
    return fs


# ---------- 뒷발질 ----------

def kickleg(f: Fx, x: float, y: float, ln: float, z: float, deg: float) -> None:
    """옆으로 뻗은 말의 뒷발. (x, y)는 편자가 닿는 면의 가운데이고 다리는 왼쪽으로 가늘어진다"""
    at = place(x, y, z, deg)
    coat = [P["lacquer"][0], P["lacquer"][2], P["lacquer"][3], P["lacquer"][4]]
    # 다리 끝을 막으면 연필이나 통나무로 보인다. 무릎 위는 외곽선 없이 빠르기의 결로 풀린다
    k = Fx(f.w, f.h)
    x0 = -14 - ln * 0.5
    p = smooth([at(-8, 0), at(-14, -0.4), at(x0, 0)], 30)
    v = tube(k, p, ws(len(p), lambda t: z * (2.9 + 1.4 * t * t + 1.7 * np.exp(-(((t - 0.34) / 0.16) ** 2)))))  # 발목 마디가 불거져야 짐승의 다리로 읽힌다
    for dy, far in ((-3.2, 0.34), (-1.2, 0.5), (1.0, 0.36), (3.2, 0.52)):
        q = dense([at(x0 + 5, dy * 0.8), at(x0 - ln * far, dy * 1.2)], 0.5)
        v = np.maximum(v, tube(k, q, ws(len(q), lambda t: z * 1.5 * (1 - t) ** 0.7 + 0.2)))
    u, side = turn(k, x, y, deg)
    shade(k, v > 0, -side / (4 * z), coat, [-0.6, -0.05, 0.4])
    before = f.a.copy()
    lay(f, k)
    bare = ~(v > 0) & (u < x0 * z)
    f.a[bare] = before[bare]
    for dy, a in ((-3.4, 168), (0, 180), (3.4, 192)):  # 발목의 덥수룩한 털
        k = Fx(f.w, f.h)
        p = bez(at(-6.4, dy * 0.8), at(-10, dy * 1.5), at(-14.6, dy * 1.9), 30)
        k.put(tube(k, p, ws(30, lambda t: z * 2.7 * (1 - t) + 0.4)), [P["ivory"][1], P["ivory"][2], P["ivory"][3], WHITE], [0, 0.2, 0.45, 0.72])
        lay(f, k)
    k = Fx(f.w, f.h)
    hoof = shape(k, [at(-9.4, -4.2), at(-2, -7), at(-2, 7), at(-9.4, 4.2)])
    k.fill(hoof, P["hair"][1])
    k.fill(hoof & (side < -1.5 * z), P["hair"][3])
    # 발바닥을 조금 틀어 보여야 편자가 보인다. 옆에서만 보면 붓이나 마개로 읽힌다
    a, b = (u + 1.6 * z) / (4.2 * z), side / (7.4 * z)
    e = np.hypot(a, b)
    k.fill(e < 1, P["steel"][2])
    k.fill((e < 1) & (b < 0.1), P["steel"][4])
    k.fill(np.hypot(a / 0.56, b / 0.68) < 1, P["hair"][0])
    k.fill((e < 1) & (np.abs(a) < 0.34) & (b < -0.4), P["hair"][0])  # 편자의 트인 뒤꿈치
    lay(f, k)


def bigstar(f: Fx, x: float, y: float, r: float, rot: float, tips: int = 8, dent: float = 0.46, ramp: Sequence[str] = (P["fire"][1], P["fire"][2], P["fire"][3], P["fire"][4], WHITE), edge: str | None = P["fire"][0]) -> None:
    """속이 겹겹이 밝아지는 별 모양 충격"""
    k = Fx(f.w, f.h)
    for c, z in zip(ramp, (1, 0.86, 0.68, 0.48, 0.3)):
        pts = []
        for i in range(tips * 2):
            q = r * z * ((1 if i % 4 == 0 else 0.78) if i % 2 == 0 else dent)
            pts.append(polar(x, y, q, rot + i * 180 / tips))
        k.fill(shape(k, pts), c)
    lay(f, k, edge)


def hindkick() -> list[Fx]:
    n = 9
    fs = frames(72, 48, n)
    # (윗발 x, 아랫발 x, 다리 길이, 크기)
    keys = [(19, 17, 3, 0.8), (33, 28, 12, 0.95), (50, 46, 25, 1.05), (51, 50, 25, 1.05), (49, 49, 24, 1.04), (42, 41, 18, 1), (31, 29, 11, 0.86), (20, 18, 5, 0.64)]
    star = {2: (14, 0), 3: (18.5, 12), 4: (17.5, 24), 5: (14, 36), 6: (9, 48)}
    for k, f in enumerate(fs):
        if k >= 5:  # 별 조각이 튀어 나가며 작아진다
            t = k - 5
            for i, a in enumerate((-62, -20, 22, 64, 100, -100)):
                d = 14 + 9 * (1 - 0.6**t)
                x, y = polar(50, 24, d, a, 0.86)
                r = (4.6, 5.6, 5.2, 4.2)[t]
                bigstar(f, min(max(x, r + 1), 70 - r), min(max(y, r + 1), 46 - r), r, a + 30 * t, 4, 0.42, (P["fire"][2], P["fire"][3], P["fire"][4], WHITE))
        if k < len(keys):
            x0, x1, ln, z = keys[k]
            if k in (1, 2):
                for y in (4, 24, 44):
                    swish(f, (3, y), (x1 - 8 + (4 if y != 24 else 0), y), 1.7, 0, WIND[1:])
            kickleg(f, x0, 15, min(ln, x0 / z - 19), z, 4)
            kickleg(f, x1, 33, min(ln, x1 / z - 19), z, -4)
        if k in star:  # 별이 굽을 덮어야 부딪힌 것으로 읽힌다
            r, rot = star[k]
            bigstar(f, 52, 24, r, rot)
    return fs


# ---------- 말미잘의 촉수 ----------

def tentacle(f: Fx, p: Sequence[Pt], w: float, back: bool) -> None:
    """밑동이 벌어지고 끝에 둥근 망울이 달린 촉수"""
    p = dense(p, 0.5)
    if len(p) < 6:
        return
    k = Fx(f.w, f.h)
    on, u, s, lit = strip(k, p, ws(len(p), lambda t: w * (1.05 - 0.6 * t + 0.5 * max(0, 1 - t * 6))))
    r = [P["purple"][1], P["rose"][0], P["rose"][1], P["rose"][2]] if back else PETAL
    shade(k, on, lit, r, [-0.12, 0.3, 0.86])
    x, y = (round(c) for c in p[-1])  # 화소의 가운데에 맞춰야 작은 망울이 네모가 되지 않는다
    q = max(2.3, w * 0.8)
    e = np.hypot(k.X - x, k.Y - y)
    k.fill(e < q, P["purple"][2] if back else P["purple"][3])
    k.fill(np.hypot(k.X - x + q * 0.25, k.Y - y + q * 0.3) < q * 0.66, P["purple"][3] if back else P["purple"][4])
    if not back:
        k.fill(np.hypot(k.X - x + q * 0.4, k.Y - y + q * 0.45) < 0.8, WHITE)
    k.cut(k.Y > 61)
    lay(f, k)


def tendrils() -> list[Fx]:
    n = 11
    fs = frames(72, 64, n)
    gy = 60
    # (뿌리 x, 뻗는 자리들, 굵기, 뒤인가)
    arms = [(26, [(18, 48), (13, 32), (14, 17), (25, 10)], 3.2, True), (47, [(55, 47), (58, 34), (54, 22), (45, 20)], 3, True), (54, [(63, 45), (66, 28), (62, 13), (51, 9)], 3.1, True),
            (9, [(5, 45), (7, 33), (15, 27), (24, 32)], 3.5, False), (63, [(67, 50), (64, 40), (56, 36), (47, 41)], 3.4, False),
            (18, [(11, 51), (14, 43), (23, 42), (28, 49)], 3.2, False), (56, [(60, 56), (56, 50), (49, 50), (45, 55)], 3, False)]
    reach = [0.24, 0.5, 0.78, 1, 1, 1, 1, 1, 0.74, 0.46, 0.2]
    for k, f in enumerate(fs):
        go = reach[k]
        for i, (x, way, w, back) in enumerate(arms):
            sway = 1.5 * sin(k * 1.7 + i * 1.3)
            jab = 2.4 if k in (4, 6) and (i + k // 2) % 2 == 0 else 0  # 쏘는 순간 끝이 안으로 튄다
            side = 1 if x < 36 else -1
            knots = [(x, gy)] + [(px + sway * j / 4 + side * jab * (j == 3), py + (1 - go) * 0) for j, (px, py) in enumerate(way)]
            p = part(smooth(knots, 16), 0, min(1, go + 0.05 * ((i * 2) % 3 - 1) * (go < 1)))
            tentacle(f, p, w * (0.7 + 0.3 * go), back)
            if k in (4, 6) and jab:
                ex, ey = p[-1]
                fan(f, ex + side * 4, ey, [(a, 8 if a % 90 else 9) for a in range(0, 360, 45)], 2.2, SPARK, 2)
    return fs


# ---------- 털실 그물 ----------

def yarnball(f: Fx, x: float, y: float, r: float, rot: float, ramp: Sequence[str]) -> None:
    """털실 뭉치. 감긴 결이 두 갈래로 엇갈린다"""
    k = Fx(f.w, f.h)
    e = np.hypot(k.X - x, k.Y - y) / r
    on = e < 1
    lit = -((k.X - x) * 0.5 + (k.Y - y) * 0.75) / r + 0.55 * np.sqrt(np.clip(1 - e * e, 0, 1))
    shade(k, on, lit, ramp[:3], [-0.1, 0.5])
    u, v = turn(k, x, y, rot)
    cut = u * 0.7 + v * 0.7 > 0
    a = np.where(cut, v + u * u / (r * 2.4), u + v * v / (r * 2.4))
    k.fill(on & (a % 3.4 < 1), ramp[0])
    k.fill(on & (a % 3.4 > 1) & (a % 3.4 < 2.1) & (lit > 0.35), ramp[3])
    lay(f, k)


def net(f: Fx, cx: float, cy: float, rx: float, ry: float, sag: float, w: float, tilt: float = 0) -> None:
    """굵은 털실 그물. 두 빛깔 가닥이 엇갈려 위아래로 넘나들고 둘레를 굵은 가닥이 두른다"""
    def at(p: float, q: float) -> Pt:
        r2 = min(p * p + q * q, 1)
        bow = 1 + 0.14 * (1 - r2)
        x, y = p * rx * bow, q * ry * bow - sag * (1 - r2) + 2 * sin(p * 5 + q * 3)
        c, s = cos(radians(tilt)), sin(radians(tilt))
        return cx + x * c - y * s, cy + x * s + y * c

    marks = (-0.66, -0.22, 0.22, 0.66)
    c45 = 2**-0.5
    lines: dict[tuple[int, int], tuple[list[Pt], float]] = {}
    for way in (0, 1):
        for i, d in enumerate(marks):
            h = (1 - d * d) ** 0.5
            t = np.linspace(-h, h, 70)
            lines[way, i] = ([at((d + s) * c45, (d - s) * c45) if way == 0 else at((s - d) * c45, (s + d) * c45) for s in t], h)
    ramps = (CREAM, SKY)
    masks = {}
    rim = [at(0.93 * cos(a), 0.93 * sin(a)) for a in np.linspace(0, 2 * pi, 160)]
    wool(f, rim, w * 0.8, CREAM)
    for (way, i), (p, _) in lines.items():
        masks[way, i] = wool(f, p, w, ramps[way])
    for i, d in enumerate(marks):  # 한 칸 걸러 첫째 가닥을 위로 올린다
        p, h = lines[0, i]
        for j, e in enumerate(marks):
            # 첫째 가닥 위에서 둘째 가닥과 만나는 자리
            if (i + j) % 2 == 0 and abs(e) < h:
                a = (h - e) / (2 * h)
                g = 4.4 / max(rx, ry) / h
                wool(f, part(p, max(0, a - g), min(1, a + g)), w, ramps[0], over_=masks[0, i])
    # 가닥 끝마다 추 삼아 단 털 방울. 굵은 테를 두르면 파이로 보인다
    for (way, i), (p, _) in lines.items():
        for q, (x, y) in enumerate((p[0], p[-1])):
            yarnball(f, x, y, w * 1.45, 40 * i + 90 * way, (CORAL, SUNNY)[(i + way + q) % 2])


def yarncast() -> list[Fx]:
    n = 12
    fs = frames(112, 80, n)
    # (가운데 x, y, 가로, 세로, 배부른 정도, 굵기, 기울기)
    keys = {2: (38, 36, 17, 13, 2, 1.9, -14), 3: (52, 34, 35, 21, 5, 2.2, -8), 4: (56, 38, 46, 28, 6, 2.4, 0), 5: (56, 42, 47, 30, 8, 2.4, 0), 6: (56, 45, 35, 28, 7, 2.3, 0), 7: (56, 47, 25, 25, 4, 2.2, 0), 8: (56, 46, 28, 26, 5, 2.2, 0), 9: (56, 62, 33, 12, 6, 2.0, 0)}
    for k, f in enumerate(fs):
        if k < 2:
            x, y, r = ((13, 58, 8), (25, 43, 9.4))[k]
            p = [(x - r * 0.6 - t * (3 + 8 * k), y + r * 0.6 + 3 * sin(t * 6) + 7 * t * k) for t in np.linspace(0, 1, 40)]
            wool(f, p, 2, SKY)
            swish(f, (x - r, y + r + 8), (x + r * 0.7, y + r + 1), 1.8, 0, BREEZE)
            yarnball(f, x, y, r, 60 * k, CREAM)
            if k:
                for i, a in enumerate((-70, -30, 10)):
                    q = bez(polar(x, y, r - 1, a), polar(x, y, r + 7, a - 14), polar(x, y, r + 13, a + 10), 30)
                    wool(f, q, 2, (CREAM, SKY, CREAM)[i])
        elif k in keys:
            if k == 7:  # 꽉 조이는 결
                for side in (-1, 1):
                    for r_, w_ in ((35, 2.6), (41, 1.7)):
                        p = [(56 + side * (r_ - 5 * sin(pi * t)), 32 + 30 * t) for t in np.linspace(0, 1, 60)]
                        f.put(tube(f, p, ws(60, spindle(w_, 0.5))), SPARK, [0, 0.35, 0.65])
            cx, cy, rx, ry, sag, w, tilt = keys[k]
            if k in (2, 3):
                for d in (-1, 1):
                    swish(f, (4, cy + 14 + 10 * d), (cx - rx - 4, cy + 5 + 9 * d), 1.8, 0, BREEZE)
            net(f, cx, cy, rx, ry, sag, w, tilt)
        else:  # 매듭이 풀려 가닥으로 흘러내린다
            t = k - 10
            rows = [((24, 66), (38, 58), (48, 68), (62, 61), CREAM), ((50, 61), (62, 67), (74, 58), (87, 66), SKY), ((38, 73), (52, 69), (64, 75), (80, 71), CREAM), ((28, 74), (34, 70), (42, 75), (50, 73), SKY)]
            for i, (x, y) in enumerate(((21, 72), (90, 71), (56, 58), (70, 74))):
                yarnball(f, x + (x - 56) * 0.12 * t, y, 3.3 - t, 50 * i, (CORAL, SUNNY)[i % 2])
            for i, (a, b, c, d, r) in enumerate(rows):
                p = smooth([a, b, c, d], 16)
                cut = (0, 1) if t == 0 else (0.26, 0.76)
                wool(f, part(p, *cut), 2.4 - 0.6 * t, r, 0.12)
    return fs


# ---------- 두 가닥이 만난 나비매듭 ----------

def threadlink() -> list[Fx]:
    n = 11
    fs = frames(72, 40, n)
    cx, cy = 36, 19
    left = smooth([(5, 21), (14, 29), (25, 27), (35, 20)], 20)
    right = smooth([(67, 19), (58, 28), (47, 27), (37, 20)], 20)

    def bow(f: Fx, z: float, sway: float, pull: float = 1) -> None:
        """왼 고리는 하늘빛, 오른 고리는 노랑. 고리마다 온 쪽의 실이다"""
        for side, r in ((-1, SKY), (1, SUNNY)):
            wool(f, smooth([(cx, cy), (cx + side * 4 * z, cy + 8 * z), (cx + side * (9 + sway) * z, cy + 16 * z)], 14), 2.2 * z, r)
        for side, r in ((-1, SKY), (1, SUNNY)):
            p = [(cx, cy), (cx + side * 7 * z, cy - 10.4 * z), (cx + side * 16 * z, cy - 12.4 * z + sway * 0.4), (cx + side * 19 * z, cy - 4.4 * z), (cx + side * 10.4 * z, cy + 0.6 * z), (cx, cy)]
            wool(f, smooth(p, 14), 2.6 * z, r)
        for r, a in ((SUNNY, 1), (SKY, -1)):
            wool(f, [(cx - 2.4 * z, cy + a * 2 * z), (cx + 2.4 * z, cy + a * 1.2 * z)], 2.7 * z, r)

    for k, f in enumerate(fs):
        if k < 3:
            t = (0.42, 0.76, 1)[k]
            wool(f, part(left, 0, t), 2.5, SKY)
            wool(f, part(right, 0, t), 2.5, SUNNY)
            if k == 2:
                wool(f, smooth([(35, 19), (41, 12), (37, 7), (31, 11)], 12), 2.5, SKY)
                wool(f, smooth([(37, 19), (31, 26), (36, 31), (41, 26)], 12), 2.5, SUNNY)
            continue
        if k < 9:
            lo = 0 if k < 7 else (0.3, 0.6)[k - 7]  # 묶인 뒤 남은 가닥은 매듭으로 끌려 들어간다
            wool(f, part(left, lo, 0.94), 2.4, SKY)
            wool(f, part(right, lo, 0.94), 2.4, SUNNY)
        if k == 4:
            bang(f, cx, cy, 18, range(-90, 270, 45), 3.4, 0, 0.45)
        z = (0.62, 1, 1.08, 1, 1, 0.98, 0.7, 0.4)[k - 3]
        bow(f, z, (0, 0, 1.4, -1, 1, 0, 0, 0)[k - 3])
        if k in (5, 6, 7):
            for i, (x, y) in enumerate(((14, 6), (58, 6), (52, 34))):
                if (i + k) % 3 != 2:
                    spark4(f, x, y, 4.5)
    return fs


# ---------- 양파 안개 ----------

def onionmist() -> list[Fx]:
    n = 11
    fs = frames(72, 64, n)
    cx, cy = 36, 34
    # (고리의 반지름, 안개 머리의 크기, 굵기, 꼬리가 도는 각)
    keys = [(6, 5.4, 4.2, 50), (15, 6.4, 4.4, 62), (22, 7.2, 4.6, 66), (25.4, 7.6, 4.6, 66), (26.4, 7.6, 4.5, 64), (26.8, 7.4, 4.3, 62), (27, 7.2, 4.1, 58), (27.2, 6.8, 3.7, 54), (27.4, 6.4, 3.3, 48), (27.8, 5.6, 2.6, 40), (28.2, 4.6, 1.9, 32)]
    # (나오는 때, 쪽, 옆으로 튀는 세기). 좌우가 함께 나오면 번득이는 두 눈으로 보인다
    tears = [(1.7, -1, 1), (2.6, 1, 0.9), (3.6, -1, 0.7), (4.4, 1, 1.05), (5.4, -1, 1.05), (6.3, 1, 0.75)]
    for k, f in enumerate(fs):
        r, s, w, span = keys[k]
        # 뭉게구름으로 채우면 돌이나 푸성귀로 보인다. 머리가 말린 김 다섯 가닥이 고리를 이루어 돈다
        for i in range(5):
            a = 72 * i + 13 * k - 20
            tail = [polar(cx, cy, r * (1 + 0.1 * (1 - t)), a - span * (1 - t), 0.86) for t in np.linspace(0, 1, 40)]
            hx, hy = polar(cx, cy, r - s * 0.62, a, 0.86)
            d0 = np.degrees(np.arctan2(tail[-1][1] - hy, tail[-1][0] - hx))
            q0 = np.hypot(tail[-1][0] - hx, tail[-1][1] - hy)
            head = [polar(hx, hy, q0 * (1 - 0.68 * t), d0 + 400 * t) for t in np.linspace(0, 1, 60)]
            p = dense([(min(max(x, w + 1), 70 - w), min(max(y, w + 1), 62 - w)) for x, y in tail + head[1:]], 0.6)
            wid = ws(len(p), lambda t: w * (min(1, 0.12 + t * 1.9) if t < 0.55 else 1 - 0.62 * (t - 0.55) / 0.45))
            g = Fx(f.w, f.h)
            g.put(tube(g, p, wid), MIST, [0, 0.16, 0.44, 0.84])
            lay(f, g, P["leaf"][2])
        for born, side, far in tears:  # 얼굴께에서 옆으로 튀어 떨어진다. 고리 둘레에 흩으면 이슬로 보인다
            t = k - born
            x, y = cx + side * (11 + 5.4 * far * t), 27 - 5.6 * t + 2.7 * t * t
            if t < 0 or y > 57:
                continue
            drop(f, min(max(x, 5), 67), y, 3.1 if t < 3 else 2.4, np.degrees(np.arctan2(5.4 * t - 5.6, side * 5.4 * far)), TEAR, P["blue"][1], 2.2)
    return fs


EFFECTS: list[tuple[str, Callable[[], list[Fx]], int, tuple[int, int]]] = [
    ("kitegust", kitegust, 14, (104, 64)), ("linesnap", linesnap, 13, (112, 96)), ("reelwind", reelwind, 14, (64, 64)), ("hiccup", hiccup, 12, (48, 40)),
    ("silkwind", silkwind, 13, (80, 72)), ("berryburst", berryburst, 14, (64, 56)), ("diceroll", diceroll, 13, (72, 56)), ("skinscroll", skinscroll, 13, (96, 72)),
    ("rightseal", rightseal, 13, (56, 56)), ("yutthrow", yutthrow, 12, (104, 96)), ("hoofstamp", hoofstamp, 14, (96, 72)), ("hindkick", hindkick, 14, (72, 48)),
    ("tendrils", tendrils, 13, (72, 64)), ("yarncast", yarncast, 13, (112, 80)), ("threadlink", threadlink, 12, (72, 40)), ("onionmist", onionmist, 13, (72, 64)),
]


# ---------- 묶기 ----------

def build() -> tuple[Image.Image, dict[str, dict[str, int]]]:
    strips, meta, y = [], {}, 0
    for name, fn, fps, (w, h) in EFFECTS:
        fs = fn()
        assert name not in meta, f"이름이 겹침: {name}"
        assert 8 <= len(fs) <= 12, f"프레임 수가 다름: {name} {len(fs)}"
        row = Image.new("RGBA", (w * len(fs), h), (0, 0, 0, 0))
        for i, f in enumerate(fs):
            im, lost = f.out()
            assert im.size == (w, h), f"크기가 다름: {name} {im.size}"
            assert lost == 0, f"프레임 밖으로 잘림: {name} {i}번 {lost}px"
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
    save(im, "fx13.png", meta)
    print(f"fx13.png {im.width}x{im.height}, 효과 {len(meta)}개")


if __name__ == "__main__":
    main()
