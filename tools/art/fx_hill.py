"""열한째 지역(줄달음 길, 워낭 언덕, 떡고개 마루, 달 방앗간)의 작은 효과 애니메이션 → fx18.png

python3 fx_hill.py

- 형식과 화풍은 fx_foes.py와 같다. 한 줄에 효과 하나, 반투명 없음.
- 방향이 있는 효과는 왼쪽에서 오른쪽으로 친다.
- 물건은 멀어지거나 부서지며 사라진다. 갑자기 없어지면 칸이 빠진 것처럼 보인다.
- 물건의 빛깔은 그 기술을 쓰는 몹에 맞춘다(den_dashlane.py, den_bellhill.py, den_ricepass.py, den_moonmill.py).
"""
from __future__ import annotations

import sys
from math import cos, pi, radians, sin
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fx import FIRE, GOLD, WHITE, Fx, Pt, bez, dense, holes, polar, spindle, ws  # noqa: E402
from fx_deep import bang, place, swish  # noqa: E402
from fx_foes import frames, lay, n2, puff, rock, rope, shade, star, strip, tube, turn  # noqa: E402
from fx_pass import over  # noqa: E402
from fx_swamp_shore import drop, glint  # noqa: E402
from fx_vale import fan, shape  # noqa: E402
from fx_yard import grain  # noqa: E402
from fx_zodiac import BREEZE, DUST, SPARK, WOOD, smooth  # noqa: E402
from pix import INK, PAL as P, off_palette, save  # noqa: E402

TIN = P["steel"]
SPIT = [P["fire"][1], P["fire"][2], P["fire"][3], P["fire"][4]]  # 불똥
AROMA = [P["paper"][0], P["paper"][2], P["paper"][3], WHITE]
RICE = [P["ivory"][1], P["ivory"][2], P["ivory"][3], WHITE]
STRAW = [P["dirt"][1], P["dirt"][3], P["dirt"][4], P["dirt"][5], P["paper"][3]]
HIDE = [P["fox"][1], P["fox"][2], P["fox"][3], P["glow"][0]]
UMBER = [P["dirt"][0], P["lacquer"][2], P["lacquer"][3], P["lacquer"][4]]
WICKER = [P["dirt"][2], P["dirt"][3], P["dirt"][4], P["paper"][2], P["paper"][3]]
HOOP = [P["fox"][0], P["fox"][1], P["fox"][2], P["fox"][3]]
BELL = [P["brass"][0], P["brass"][1], P["brass"][2], P["brass"][3], P["fire"][4]]
STRAP = [P["lacquer"][0], P["lacquer"][1], P["lacquer"][2], P["lacquer"][3]]
CORDAGE = [P["lacquer"][3], P["paper"][2], P["paper"][3], P["fire"][4]]
STONE = [P["steel"][0], P["steel"][0], P["steel"][1], P["steel"][2], P["steel"][3], P["steel"][4]]
MOON = [P["brass"][1], P["brass"][2], P["brass"][3], P["fire"][4]]
CLAY = [P["dirt"][1], P["skin"][0], P["skin"][1], P["skin"][2], P["skin"][3]]

Paint = Callable[[np.ndarray, np.ndarray, float], np.ndarray]


# ---------- 도구 ----------

def daub(f: Fx, idx: np.ndarray, ramp: Sequence[str], edge: str | None = INK) -> None:
    """색 번호의 장을 찍는다. -1은 빈 곳"""
    k = Fx(f.w, f.h)
    for i, c in enumerate(ramp):
        k.fill(idx == i, c)
    lay(f, k, edge)


def pieces(f: Fx, paint: Paint, ramp: Sequence[str], cores: Sequence[Pt], at: Sequence[tuple[float, float, float, float]]) -> None:
    """물건 하나를 cores에 가까운 쪽끼리 갈라 조각마다 따로 옮긴다. at은 조각마다 (x, y, 각도, 크기)"""
    for i, (x, y, deg, z) in enumerate(at):
        if z <= 0:
            continue
        u, v = turn(f, x, y, deg)
        u, v = u / z + cores[i][0], v / z + cores[i][1]
        far = [np.hypot(u - a, v - b) for a, b in cores]
        idx = paint(u, v, deg)
        idx[np.argmin(far, axis=0) != i] = -1
        daub(f, idx, ramp)


def light(nu: np.ndarray, nv: np.ndarray, deg: float) -> np.ndarray:
    """물건이 돌아도 빛은 늘 왼쪽 위에서 온다"""
    c, s = cos(radians(deg)), sin(radians(deg))
    flat = np.sqrt(np.clip(1 - nu * nu - nv * nv, 0, 1))
    return -(0.5 * (nu * c - nv * s) + 0.68 * (nu * s + nv * c)) + 0.5 * flat


def steps(on: np.ndarray, lit: np.ndarray, th: Sequence[float]) -> np.ndarray:
    idx = np.where(on, 0, -1)
    for i, t in enumerate(th):
        idx[on & (lit > t)] = i + 1
    return idx


def prongs(f: Fx, x: float, y: float, dirs: Sequence[float], r: float, w: float, gap: float, side: float = 26) -> None:
    """맞물린 자리에서 새는 빛. 방향마다 긴 살 하나에 짧은 살 둘이 따른다"""
    fan(f, x, y, [(d + a, r * q) for d in dirs for a, q in ((0, 1), (side, 0.68), (-side, 0.68))], w, SPARK, 0, gap)


def fritter(f: Fx, g: Fx, seed: int, size: float, gone: float) -> None:
    """가루 덩이 g를 삭은 만큼 구멍 내어 얹는다. 덩이를 줄이기만 하면 끝에 점만 남는다"""
    if gone:
        g.cut(holes(g, seed, size) < gone)
        g.clean(7)
    over(f, g)


# ---------- 줄달음 길: 쥐불 ----------

def firecan(f: Fx, x: float, y: float, z: float, deg: float) -> None:
    """구멍 뚫린 깡통. deg는 바닥이 향하는 쪽이고 아가리는 돌리는 손을 본다"""
    k = Fx(f.w, f.h)
    u, v = turn(k, x, y, deg)
    u, v = u / z, v / z
    half = 7.2 - 0.09 * (u + 8)
    on = (np.abs(u) < 7.6) & (np.abs(v) < half)
    idx = steps(on, light(np.zeros_like(v), v / 8, deg), [0.0, 0.3, 0.62])
    k2 = Fx(f.w, f.h)
    for i, c in enumerate((TIN[0], TIN[1], TIN[2], TIN[3])):
        k2.fill(idx == i, c)
    lip = (u < -5) & (u > -8.6) & (np.abs(v) < 8.4)
    k2.fill(lip, TIN[3])
    k2.fill(lip & (u < -6.9), TIN[4])
    for a, b in ((-1.4, -3.4), (-1.4, 3.4), (3.6, 0), (3.8, -4.6), (3.8, 4.6)):
        d = np.hypot(u - a, v - b)
        k2.fill(d < 1.9, P["fire"][2])
        k2.fill(d < 1.0, P["fire"][4])
    lay(f, k2)


def emberwheel() -> list[Fx]:
    fs = frames(96, 88, 12)
    cx, cy, R = 48, 45, 30
    # (깡통의 각, 꼬리의 길이(도), 꼬리의 굵기, 깡통의 크기)
    keys = [(158, 40, 6, 0.8), (214, 100, 8, 1), (276, 170, 9, 1), (340, 236, 10, 1), (404, 292, 10.4, 1), (468, 300, 10.4, 1), (532, 300, 10, 1), (594, 280, 9.4, 1), (650, 230, 8, 0.94), (698, 170, 6.6, 0.76), (738, 118, 5, 0.56), (768, 74, 3.6, 0.38)]
    for k, f in enumerate(fs):
        a, span, w, z = keys[k]
        dx, dy = f.X - cx, f.Y - cy
        r = np.hypot(dx, dy)
        behind = (a - np.degrees(np.arctan2(dy, dx))) % 360
        t = behind / span
        lick = (n2(1801, (behind - a) / 15, r / 9) - 0.5) * 13 * np.clip(t, 0, 1) ** 0.6
        gap = r + lick - (R + 2.6 * t)
        wid = w * np.clip(t * 7 + 0.4, 0, 1) * np.clip(1 - t, 0, 1) ** 0.62
        v = np.where(t < 1, 1 - np.abs(gap) / np.maximum(wid * np.where(gap > 0, 1.12, 0.86), 0.1), -9)
        for j in range(12):  # 바깥으로 갈라지는 불꽃 혀. 없으면 불이 아니라 흐르는 쇳물로 보인다
            s = 20 + 24 * j + 5 * (j % 2)
            if s > span * 0.86:
                break
            q = 1 - s / span
            ln = w * (0.75 + 0.45 * ((k * 2 + j * 5) % 4) / 3) * q**0.4
            side = -1 if j % 3 == 2 else 1
            p = bez(polar(cx, cy, R, a - s + 8), polar(cx, cy, R + side * ln * 0.7, a - s - 4), polar(cx, cy, min(41, R + side * (ln + 2)), a - s - 26), 40)
            v = np.maximum(v, tube(f, p, ws(40, lambda t_: w * 0.62 * q**0.6 * (1 - t_) ** 0.8)))
        f.put(v, FIRE, [0, 0.14, 0.3, 0.46, 0.64, 0.82])
        if k >= 8:  # 꼬리 끝부터 불길이 토막 난다
            f.cut((holes(f, 1804, 7) < 0.16 + 0.1 * (k - 8)) & (t > 0.24))
        f.clean(9)
        for i, born in enumerate((1, 2, 3, 4, 5, 6, 7, 3, 5, 7)):  # 지나온 자리에서 바깥으로 튀는 불똥
            q = k - born
            if not 1 <= q <= 3:  # 불길에 겹치면 불똥이 아니라 씨앗이 박힌 것으로 보인다
                continue
            b = keys[born][0] - 26 - 30 * (i % 3)
            x, y = polar(cx, cy, R + 9 + 3.6 * q, b - 7 * q)
            if 4 < x < 92 and 4 < y < 84:
                drop(f, x, y, (2.4, 2, 1.5)[q - 1], b + 40, SPIT, P["fire"][0], 2.6)
        # 아가리 양쪽에서 모이는 철사 손잡이. 외가닥 막대로 두면 망치로 보인다
        knot = polar(cx, cy, R - 21 * z, a)
        g = Fx(96, 88)
        for s in (-1, 1):
            p = dense([place(*polar(cx, cy, R, a), z, a)(-8, 6.6 * s), knot])
            g.fill(tube(g, p, [0.75] * len(p)) > 0, TIN[3])
        lay(f, g)
        p = dense([knot, polar(cx, cy, 2 + 6 * (1 - z), a)])
        f.fill(tube(f, p, [0.75] * len(p)) > 0, TIN[3])
        firecan(f, *polar(cx, cy, R, a), z, a)
    return fs


# ---------- 쥐포 굽는 김 ----------

def tongues(f: Fx, rows: Sequence[tuple[float, float, float, float]]) -> None:
    """바닥에서 핥아 오르는 불꽃. (x, 바닥 y, 높이, 휨)"""
    v = np.full(f.X.shape, -9.0)
    for x, y, h, b in rows:
        w = min(2 + h * 0.2, h * 0.36)  # 낮은 불이 구슬로 뭉치지 않게 폭도 함께 줄인다
        p = bez((x, y - w), (x - b * 0.6, y - h * 0.55), (x + b, y - h), 50)
        v = np.maximum(v, tube(f, p, ws(50, lambda t: w * (1 - t) ** 0.72 + 0.2)))
    f.put(v, FIRE[1:], [0, 0.2, 0.42, 0.62, 0.82])


def roastwhiff() -> list[Fx]:
    fs = frames(64, 64, 12)
    # (김의 아래 끝, 위 끝, 굵기)는 바닥에서 잰 높이
    keys = [(8, 16, 2.4), (8, 28, 3.2), (9, 40, 3.8), (10, 49, 4.2), (11, 53, 4.4), (13, 55, 4.4), (15, 56, 4.4), (19, 57, 4), (25, 58, 3.5), (32, 59, 2.9), (39, 59, 2.3), (45, 60, 1.8)]
    lick = [(6, 9, 7, 10, 7, 6), (9, 15, 9, 16, 11, 8), (14, 9, 18, 11, 17, 10), (9, 18, 11, 20, 10, 15), (15, 11, 20, 12, 18, 10), (9, 18, 11, 19, 11, 14), (13, 10, 18, 11, 16, 9), (8, 14, 9, 15, 9, 11), (6, 9, 12, 8, 10, 6),
            (4, 7, 9, 7, 7, 4), (0, 6, 7, 8, 5, 0), (0, 0, 6, 5, 0, 0)]
    for k, f in enumerate(fs):
        lo, hi, w = keys[k]
        for i, (x, late) in enumerate(((13, 9), (32, 1), (51, 9))):
            a, b = 62 - lo, 62 - max(lo + 5, hi - late)
            at = lambda y: x + 3.4 * sin((62 - y) / 4.7 - k * 0.6)  # noqa: E731
            p = [(at(y), y) for y in np.linspace(a, b, 110)]
            if k > 1:  # 끝이 넉넉히 말려야 김으로 보인다. 좁게 말면 뭉쳐서 올챙이로 보인다
                (x0, y0), (x1, y1) = p[-4], p[-1]
                d = float(np.degrees(np.arctan2(y1 - y0, x1 - x0)))
                s = 1 if i != 0 else -1
                q = p[-1]
                for t in np.linspace(0, 1, 60):
                    q = polar(*q, (0.44 - 0.2 * t) * (0.7 if k > 8 else 1), d + s * 400 * t)
                    p.append(q)
            n = len(p)
            f.put(tube(f, p, ws(n, lambda t: w * 0.62 * min(1, 0.3 + t * 3, 0.44 + (1 - t) * 1.5))), AROMA, [0, 0.26, 0.5, 0.74])
        tongues(f, [(8 + 9.6 * i, 62, h, 2.8 * sin(k * 1.9 + i * 2.1)) for i, h in enumerate(lick[k]) if h])
    return fs


# ---------- 쌀가마의 구멍 ----------

def strawsack(f: Fx, x: float, y: float, z: float, deg: float) -> None:
    """옆으로 누운 쌀가마의 한쪽 끝. 구멍은 (8, 6)에 있다"""
    k = Fx(f.w, f.h)
    u, v = turn(k, x, y, deg)
    u, v = u / z, v / z
    on = (np.abs(u) / 16) ** 3 + (np.abs(v) / 11) ** 2.2 < 1
    lit = light(u / 40, v / 11.4, deg) + (n2(1811, u / 5, v / 1.1) - 0.5) * 0.7
    idx = steps(on, lit, [-0.1, 0.22, 0.52, 0.86])
    for i, c in enumerate(STRAW):
        k.fill(idx == i, c)
    lay(f, k)
    for c in (-9.6, 1.0, 11):
        half = 11.4 * (1 - (abs(c) / 17) ** 3) ** 0.46
        p = [place(x, y, z, deg)(c + 2.2 * (1 - (t / half) ** 2), t) for t in np.linspace(-half, half, 60)]
        rope(f, p, 1.7 * z, [P["dirt"][0], P["dirt"][1], P["dirt"][2], P["dirt"][3]])


def pile(f: Fx, x: float, gy: float, w: float, h: float, seed: int) -> None:
    """수북이 쌓인 쌀. 낟알의 결은 옅은 빛깔로만 낸다"""
    if h < 1:
        return
    k = Fx(f.w, f.h)
    d = np.abs(k.X - x) / w
    top = gy - h * (1 - np.clip(d, 0, 1) ** 1.35) + (n2(seed, k.X / 2.4, 0 * k.Y) - 0.5) * 2
    low = gy + 2.4 * np.sqrt(np.clip(1 - d * d, 0, 1))
    on = (d < 1) & (k.Y > top) & (k.Y < low)
    lit = -(k.X - x) / w * 0.5 + 0.6 - (k.Y - top) / (h + 3) * 0.5
    grit = n2(seed + 1, k.X / 1.5, k.Y / 1.2)
    idx = steps(on, lit + (grit - 0.5) * 0.9, [0.0, 0.3, 0.62])
    daub(f, idx, RICE)


def ricespill() -> list[Fx]:
    fs = frames(64, 64, 12)
    gy = 59
    # (가마 x, y, 크기, 기울기, 물줄기의 위 끝, 아래 끝(0~1), 굵기, 더미의 폭, 높이)
    keys = [(18, 14, 0.8, 4, 0, 0.16, 3, 0, 0), (18, 14, 0.9, 12, 0, 0.6, 4.2, 0, 0), (18, 14, 0.9, 18, 0, 1, 5, 12, 4), (18, 14, 0.9, 22, 0, 1, 5.4, 17, 8), (18, 14, 0.9, 19, 0, 1, 5.4, 21, 12), (18, 14, 0.9, 22, 0, 1, 5, 23, 15),
            (18, 14, 0.9, 18, 0, 1, 4, 25, 17), (17, 13, 0.86, 14, 0.3, 1, 3, 26, 17.6), (14, 11, 0.7, 8, 0.72, 1, 2, 26.6, 15), (12, 9, 0.5, 0, 0, 0, 0, 26, 11), (10, 7, 0.32, -6, 0, 0, 0, 23, 7), (0, 0, 0, 0, 0, 0, 0, 18, 4.4)]
    for k, f in enumerate(fs):
        x, y, z, deg, a, b, w, pw, ph = keys[k]
        px = 35
        if z:
            strawsack(f, x, y, z, deg)
            hx, hy = place(x, y, z, deg)(8.4, 4.6)
            g = Fx(64, 64)  # 터진 구멍 둘레로 삐져나온 지푸라기
            for j in range(8):
                s = dense([polar(hx, hy, 3 * z, 45 * j + 12), polar(hx, hy, 6.4 * z, 45 * j + 20)])
                g.fill(tube(g, s, ws(len(s), lambda t: 1.1 - 0.5 * t)) > 0, STRAW[4 if j % 2 else 3])
            lay(f, g)
            f.fill(np.hypot(f.X - hx, f.Y - hy) < 3.6 * z, INK)
        pile(f, px, gy, pw, ph, 1815)
        if b:
            end = gy - ph * 0.86
            path = bez((hx, hy), (px - 2, hy - 1), (px, end), 120)
            path = path[int(a * 119) : int(b * 119) + 1]
            wid = ws(len(path), lambda t: w * (0.62 + 0.38 * min(1, t * 2)) * (1 if a == 0 else min(1, 0.2 + 3 * t)))
            g = Fx(64, 64)
            on, u, s, lit = strip(g, path, wid)
            flow = n2(1818, u * w / 1.5, (s - 8.5 * k) / 2.6)  # 낟알이 비쳐야 물이나 젖으로 보이지 않는다
            shade(g, on, lit * 0.5 + (flow - 0.5) * 2.1, RICE, [-0.36, 0.06, 0.4])
            lay(f, g)
            for i, (px0, py0) in enumerate(path[6 + (k * 5) % 11 :: 11]):  # 물줄기의 가장자리를 우툴두툴하게
                side = 1 if (i + k) % 2 else -1
                if len(path) > 20 and i < len(path) // 11 - 1:
                    grain(f, px0 + side * w * 0.86, py0, 1.9, 60 + 30 * side, 0)
            if b == 1 and a < 0.7:  # 쏟아진 자리에서 튀는 낟알
                for i, d in enumerate((-150, -118, -62, -30)):
                    q = ((k + i) % 3) / 2
                    gx, gy_ = polar(px, end + 1, 7 + 9 * q, d)
                    grain(f, gx, gy_ + 5 * q * q, 2.3, d + 50 * q, 0)
            elif b < 1:
                for i, (dx, dy) in enumerate(((-3, 4), (3, 7))):
                    grain(f, path[-1][0] + dx, path[-1][1] + dy + 2, 2.3, 70 + 60 * i, 0)
        if k >= 9:  # 더미가 허물어지며 굴러가는 낟알
            for i, side in enumerate((-1, 1, -1, 1)):
                grain(f, px + side * min(24, pw + 2 + i * 1.6 + (k - 9)), gy + 0.6 - i % 2, 2.2, 40 * i + 50 * k, 0)
    return fs


# ---------- 쥐덫 ----------

def fangarm(f: Fx, x: float, y: float, z: float, side: int, deg: float) -> None:
    """옆에서 닫히는 쇠 턱 한 짝. deg는 벌어진 각. 두 짝의 톱니는 높이가 엇갈려 맞물린다"""
    at = place(x, y, z, side * deg, side)
    arm = [(2, 0), (10, -5), (13.6, -15), (13, -27), (8.4, -36), (2.4, -40)]
    p = smooth([at(*q) for q in arm], 22)
    k = Fx(f.w, f.h)
    for i in range(4):  # 이가 잘면 지퍼로 보인다
        v = -8.4 - 8 * i - (4 if side > 0 else 0)
        base = float(np.interp(-v, [0, 5, 15, 27, 36, 40], [3, 10, 13, 12.4, 8, 3])) - 0.6
        ln = min(base + 2, 12.4)
        k.fill(shape(k, [at(base, v - 3.7), at(base, v + 3.7), at(base - ln, v)]), TIN[3])
        k.fill(shape(k, [at(base, v - 3.7), at(base, v + 0.4), at(base - ln, v)]), WHITE)
    lay(f, k)
    k = Fx(f.w, f.h)
    on, _, _, lit = strip(k, p, [2.7 * z] * len(p))
    shade(k, on, lit, TIN[:5], [-0.3, 0.02, 0.36, 0.76])
    lay(f, k)


def plank(f: Fx, x: float, y: float, z: float) -> None:
    k = Fx(f.w, f.h)
    u, v = (k.X - x) / z, (k.Y - y) / z
    on = (np.abs(u) < 23) & (np.abs(v) < 3.4)
    k.fill(on, WOOD[1])
    k.fill(on & (v < 0.4), WOOD[2])
    k.fill(on & (v < -1.8), WOOD[3])
    k.fill(on & (np.abs(v - 1.4 - 0.7 * np.sin(u / 4)) < 0.5), WOOD[0])
    for side in (-1, 1):
        k.fill(on & (np.hypot(u - side * 19, v + 0.4) < 1.3), TIN[3])
    lay(f, k)


def coil(f: Fx, a: Pt, b: Pt, r: float) -> None:
    """튕겨 나온 용수철. 지그재그 한 가닥으로 그린다. 고리를 겹쳐 그리면 갈비뼈나 깃으로 보인다"""
    ln = float(np.hypot(b[0] - a[0], b[1] - a[1]))
    dx, dy = (b[0] - a[0]) / ln, (b[1] - a[1]) / ln
    n = max(3, round(ln / 3.6))
    at = lambda q, w: (a[0] + dx * q - dy * w, a[1] + dy * q + dx * w)  # noqa: E731
    knots = [at(0, 0)] + [at(ln * (i + 0.5) / n, r * (1 if i % 2 else -1)) for i in range(n)] + [at(ln, 0)]
    k = Fx(f.w, f.h)
    for i, (p, q) in enumerate(zip(knots, knots[1:])):
        s = dense([p, q])
        k.fill(tube(k, s, [1.05] * len(s)) > 0, TIN[4 if i % 2 else 3])
    lay(f, k)


def jawclap() -> list[Fx]:
    fs = frames(72, 56, 11)
    # (벌어진 각, 크기, 튄 높이, 떨림)
    keys = [(26, 0.66, 0, 0), (38, 0.8, 0, 0), (44, 0.84, 1, 0), (20, 0.94, 0, 0), (0, 1, 2, 0), (0, 1, 4, 1.4), (0, 1, 1, -1.4), (2, 1, 1, 0.8), (12, 0.86, 0, 0), (22, 0.62, 0, 0), (30, 0.38, 0, 0)]
    # 튕겨 나온 용수철: (안쪽 끝, 바깥 끝, 반지름)
    coils = {5: ((14, 40), (21, 27), 3.8), 6: ((17, 36), (29, 9), 3.8), 7: ((21, 34), (30, 12), 3.6), 8: ((22, 43), (30, 27), 3.4), 9: ((23, 50), (30, 40), 2.6)}
    for k, f in enumerate(fs):
        op, z, hop, dx = keys[k]
        x, y = 36 + dx, 49 - hop
        if k == 3:
            for s in (-1, 1):  # 닫히며 휩쓴 자리
                p = [polar(36, 49, 40, -90 + s * d) for d in np.linspace(48, 27, 60)]
                f.put(tube(f, p, ws(len(p), spindle(2.4, 0.7))), BREEZE, [0, 0.3, 0.55, 0.8])
        if k == 4:
            prongs(f, 36, 27, (0, 180), 33, 5, 0.5)
        plank(f, x, y + 2.6 * z, z)
        for s in (-1, 1):
            fangarm(f, x, y, z, s, op)
        if k in coils:
            (ax, ay), (bx, by), r = coils[k]
            for s in (-1, 1):
                coil(f, (36 + s * ax, ay), (36 + s * bx, by), r)
        if k == 2:
            for s in (-1, 1):
                glint(f, *place(36, 48, 0.84, s * 44, s)(3, -38), 6, [TIN[3], TIN[4], WHITE])
    return fs


# ---------- 워낭 언덕: 이마 박치기 ----------

def calfhead(f: Fx, x: float, y: float, z: float, side: int, ramp: Sequence[str], daze: bool) -> None:
    """이마를 앞세운 송아지 옆머리. (x, y)는 이마의 맨 앞, side는 보는 쪽"""
    at = place(x, y, z, 24 * side, side)
    k = Fx(f.w, f.h)
    ear = smooth([at(-17, -3), at(-25, -8), at(-29, -3), at(-22, 2), at(-15, 2)], 8)
    k.fill(shape(k, ear), ramp[1])
    k.fill(tube(k, dense([at(-17, -1), at(-25, -3)]), [1.6 * z] * 99) > 0, P["rose"][2])
    lay(f, k)
    k = Fx(f.w, f.h)
    skull = smooth([at(0, 0), at(-2.4, -7), at(-10, -10.4), at(-18, -6), at(-19, 3), at(-14, 9), at(-7, 11), at(-1.4, 7), at(0, 0)], 10)
    on = shape(k, skull)
    c = at(-9.4, 0)
    lit = -(0.5 * (k.X - c[0]) + 0.7 * (k.Y - c[1])) / (11 * z)
    shade(k, on, lit, ramp, [-0.62, 0.0, 0.62])
    blaze = tube(k, bez(at(-2.6, -7), at(-1.6, -1), at(-3, 3), 30), ws(30, lambda t: (2.4 - 1.6 * t) * z)) > 0
    k.fill(on & blaze, WHITE)
    lay(f, k)
    k = Fx(f.w, f.h)
    m = at(-3.6, 11)
    d = np.hypot((k.X - m[0]) / (6.4 * z), (k.Y - m[1]) / (5 * z))
    k.fill(d < 1, P["rose"][1])
    k.fill(np.hypot((k.X - m[0] + 1) / (5.2 * z), (k.Y - m[1] + 1.4) / (3.4 * z)) < 1, P["rose"][2])
    lay(f, k)
    f.fill(np.hypot(f.X - at(-1, 11)[0], f.Y - at(-1, 11)[1]) < 1.1 * z, INK)
    n = at(-9, -10.6)  # 뿔 자리에 감은 붕대
    k = Fx(f.w, f.h)
    d = np.hypot(k.X - n[0], k.Y - n[1])
    k.fill(d < 3.7 * z, P["ivory"][3])
    k.fill((d < 3.7 * z) & ((k.X + k.Y).astype(int) % 3 == 0), P["ivory"][2])
    lay(f, k)
    e = at(-9.6, 1.6)
    if daze:
        for a in (45, 135):
            p = dense([polar(*e, 2.8 * z, a), polar(*e, 2.8 * z, a + 180)])
            f.fill(tube(f, p, [0.8] * len(p)) > 0, INK)
    else:
        for b in (-2, 2):
            p = dense([at(-7.4, 1.6), at(-11.6, 1.6 + b)])
            f.fill(tube(f, p, [0.8] * len(p)) > 0, INK)


def browbump() -> list[Fx]:
    fs = frames(64, 64, 12)
    cx, cy = 32, 32
    # (이마끼리의 거리의 절반, 높이, 크기)
    keys = [(9, 6, 0.86), (5, 1, 0.92), (0, 0, 0.96), (1.4, 0, 0.94), (6, 2, 0.88), (9, 7, 0.82), (12, 14, 0.7), (15, 21, 0.56)]
    big = {2: 9, 3: 15, 4: 13, 5: 8}
    for k, f in enumerate(fs):
        if k == 3:
            bang(f, cx, cy - 2, 29, range(-54, 306, 72), 4.4, 0, 0.5)
        if k in (0, 1):
            for s in (-1, 1):
                for dy in (-14, 14):
                    swish(f, (cx + s * 29, cy + dy + 4), (cx + s * 17, cy + dy + 4), 1.7)
        if k == 2:
            bang(f, cx, cy, 30, range(-90, 270, 45), 5, 0, 0.36)
        if k < len(keys):
            g, dy, z = keys[k]
            for s, ramp in ((1, HIDE), (-1, UMBER)):
                calfhead(f, cx - s * g, cy + dy, z, s, ramp, k > 2)
        # 별 셋은 머리 위를 납작하게 돈다. 뒤로 간 별이 작아야 도는 것으로 보인다
        if k >= 4:
            z = (0.6, 0.86, 1, 1, 1, 0.9, 0.72, 0.5)[k - 4]
            for lead in (0, 120, 240):
                a = 46 * k + lead
                tail = [polar(cx, 13, 22 * min(1, 0.4 + 0.2 * (k - 3)), a - d, 0.34) for d in np.linspace(62, 8, 60)]
                f.put(tube(f, tail, ws(60, lambda t: 1.6 * t * z)), [P["brass"][2], P["brass"][3], WHITE], [0, 0.4, 0.7])
            for a in sorted((46 * k + lead for lead in (0, 120, 240)), key=lambda a: sin(radians(a))):
                x, y = polar(cx, 13, 22 * min(1, 0.4 + 0.2 * (k - 3)), a, 0.34)
                star(f, x, y, (5 + 1.5 * sin(radians(a))) * z)
        if k in big:
            star(f, cx, cy - 2 - 3 * (k - 3) * (k > 3), big[k])
    return fs


# ---------- 소쿠리 ----------

def wicker(f: Fx, x: float, y: float, z: float, deg: float, mouth: float, flat: float = 1) -> None:
    """엎은 소쿠리. (x, y)는 테의 한가운데. mouth는 아래에서 들여다보이는 아가리의 높이"""
    u, v = turn(f, x, y, deg)
    u, v = u / z, v / z / flat
    half = 22 * np.clip(1 - np.clip(-v / 21, 0, 1) ** 2.6, 0, 1) ** 0.5
    on = (v <= 1) & (v > -21) & (np.abs(u) < half)
    q = u / np.maximum(half, 1)
    # 가로대와 세로대가 번갈아 앞에 나온다. 칸마다 밝기가 갈려야 떡이나 빵이 아니라 엮은 소쿠리로 보인다
    band = (v - 2.6 * (1 - q * q)) / 4
    col = np.arcsin(np.clip(q, -1, 1)) * 5 / 1.57
    flatwise = (np.floor(band) + np.floor(col)) % 2 == 0
    seam = np.where(flatwise, band % 1 < 0.25, np.abs(col % 1 - 0.5) > 0.38)
    lit = light(q * 0.9, v / 24, deg)
    idx = steps(on, lit + np.where(flatwise, 0.3, -0.3), [-0.2, 0.16, 0.5, 0.86])
    idx[on & seam] = 0
    daub(f, idx, [P["dirt"][1], *WICKER[1:]])  # 대 사이의 틈이 1배에서도 보일 만큼 짙어야 빵으로 보이지 않는다
    at = place(x, y, z, deg)
    if mouth:
        k = Fx(f.w, f.h)
        k.fill(np.hypot(u / 21.6, v * flat / mouth) < 1, P["dirt"][0])
        lay(f, k)
    k = Fx(f.w, f.h)
    arc = np.linspace(0, 360 if mouth else 180, 200)
    p = [at(22 * cos(radians(a)), (mouth or 3.4) * sin(radians(a))) for a in arc]
    rim = tube(k, p, [2.5 * z] * 200) > 0
    k.fill(rim, HOOP[1])
    k.fill(tube(k, [(a, b - 0.8 * z) for a, b in p], [1.7 * z] * 200) > 0, HOOP[2])
    k.fill(rim & (np.floor(u / 4.4) % 2 == 0) & (k.Y < y + 40) & (tube(k, [(a, b - z) for a, b in p], [1.1 * z] * 200) > 0), HOOP[3])
    k.fill(rim & (np.abs((u / 4.4) % 1) < 0.2), HOOP[0])
    lay(f, k)


def weave(f: Fx, x: float, y: float, rx: float, w: float, gone: float) -> None:
    """바닥에 번지는 대나무 결. 사방으로 뻗는 대쪽 사이를 가는 대가 위아래로 엇갈려 지난다. 띠를 통째로 채우면 소쿠리 밑에서 상추처럼 보인다"""
    n = 18  # 짝수라야 이음매에서도 엇갈린다
    for i in range(n):
        if gone > 0.7 and (i % 2 or (gone == 1 and i % 4)):  # 사라질 때는 하나 걸러 먼저 없어진다
            continue
        a = 2 * pi * (i + 0.5) / n
        ends = [(x + (rx + d * w) * cos(a), y + (rx + d * w) * 0.34 * sin(a)) for d in (-1.7 * (1 - gone), 1.9)]
        k = Fx(f.w, f.h)
        p = dense(ends)
        k.fill(tube(k, p, ws(len(p), lambda t: (1.35 - 0.5 * t) * (1 - 0.3 * gone))) > 0, P["paper"][3 if i % 2 else 2])
        lay(f, k, P["dirt"][0])
        if gone < 0.4:
            arc = [(x + rx * cos(a + b), y + rx * 0.34 * sin(a + b)) for b in np.linspace(-pi / n, pi / n, 24)]
            k = Fx(f.w, f.h)
            k.fill(tube(k, arc, [1.15] * 24) > 0, P["leaf"][4])
            if i % 2:  # 하나 걸러 대쪽 밑으로 들어간다
                k.cut(tube(k, p, [2.2] * len(p)) > 0)
            over(f, k)


def basketdrop() -> list[Fx]:
    fs = frames(72, 56, 11)
    # (x, y, 크기, 기울기, 아가리, 눌림)
    # 머리만 덮는다. 바닥까지 내리면 맞는 몸이 다 가린다
    keys = [(23, 16, 0.6, -34, 6, 1), (30, 22, 0.8, -20, 7, 1), (36, 28, 0.94, 0, 0, 0.8), (36, 28, 0.94, 0, 0, 0.94), (36, 27, 0.94, 5, 0, 1.04), (36, 28, 0.94, -5, 0, 1), (36, 28, 0.94, 3, 0, 1), (37, 27, 0.92, 0, 0, 1), (43, 22, 0.76, 16, 6, 1), (49, 16, 0.56, 28, 5, 1), (54, 11, 0.36, 40, 4, 1)]
    for k, f in enumerate(fs):
        if k >= 2:
            t = k - 2
            weave(f, 36, 42, (15, 20, 23.5, 25.6, 26.8, 27.6, 28.4, 29.2, 30)[t], (3.4, 3.6, 3.6, 3.4, 3.2, 3, 2.8, 2.6, 2.2)[t], (0, 0, 0, 0, 0.1, 0.24, 0.5, 0.8, 1)[t])
        x, y, z, d, m, q = keys[k]
        if k == 1:
            for dx in (-17, -7, 7):
                swish(f, (x + dx - 5, 2), (x + dx, y - 15 + abs(dx) * 0.4), 1.7)
        if k == 2:
            prongs(f, 36, 27, (0, 180), 33, 4.4, 0.7, 20)
        wicker(f, x, y, z, d, m, q)
    return fs


# ---------- 워낭 ----------

def cowbell(f: Fx, x: float, y: float, z: float, deg: float, tongue: float) -> None:
    """네모지게 벌어진 쇠방울. (x, y)는 끈이 걸린 자리, tongue은 추가 치우친 정도"""
    at = place(x, y, z, deg)
    k = Fx(f.w, f.h)
    p = smooth([at(-5, 8), at(-6, 1), at(0, -3), at(6, 1), at(5, 8)], 14)
    on, _, _, lit = strip(k, p, [2.2 * z] * len(p))
    shade(k, on, lit, STRAP, [-0.1, 0.3, 0.7])
    lay(f, k)
    k = Fx(f.w, f.h)  # 추
    b = at(tongue, 29)
    k.fill(tube(k, dense([at(tongue * 0.3, 18), b]), [1.4 * z] * 99) > 0, P["rose"][0])
    d = np.hypot(k.X - b[0], k.Y - b[1])
    k.fill(d < 4.2 * z, P["rose"][1])
    k.fill(np.hypot(k.X - b[0] + z, k.Y - b[1] + z) < 2.7 * z, P["rose"][2])
    lay(f, k)
    k = Fx(f.w, f.h)
    k.fill(shape(k, [at(7, 7), at(10.6, 8.6), at(16.6, 24), at(12, 26)]), BELL[1])  # 옆면
    k.fill(shape(k, [at(12, 22.6), at(16, 21), at(17.8, 25.4), at(12.8, 28)]), BELL[2])
    front = [at(-7, 7), at(7, 7), at(12, 26), at(-12, 26)]
    k.fill(shape(k, front), BELL[3])
    k.fill(shape(k, [at(3.4, 7), at(7, 7), at(12, 26), at(6, 26)]), BELL[2])
    k.fill(shape(k, [at(-5.4, 10), at(-3, 10), at(-6, 22), at(-9, 22)]), BELL[4])
    k.fill(shape(k, [at(-12.6, 23), at(12.4, 23), at(13.6, 28), at(-13.8, 28)]), BELL[3])
    k.fill(shape(k, [at(-12.8, 25.8), at(13, 25.8), at(13.6, 28), at(-13.8, 28)]), BELL[1])
    k.fill(shape(k, [at(-7.6, 5.6), at(7.6, 5.6), at(10.8, 8), at(-7.4, 8.4)]), BELL[4])
    lay(f, k)
    k = Fx(f.w, f.h)
    seam = dense([at(-12.6, 22.8), at(12.4, 22.8)])
    k.fill(tube(k, seam, [0.7] * len(seam)) > 0, BELL[1])
    over(f, k)


def bracket(f: Fx, x: float, y: float, r: float, side: int, w: float, gone: float) -> None:
    """네모진 소리결. 방울의 모난 윤곽이 그대로 퍼진다"""
    pts = [(0.5, -0.7), (0.92, -0.36), (0.92, 0.36), (0.5, 0.7)]
    q = [(x + side * r * a, y + r * b) for a, b in pts]
    for (a, b) in zip(q, q[1:]):  # 사라질 때는 모서리에서 갈라진다
        c = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        a, b = (tuple(m + (e - m) * (1 - gone) for e, m in zip(z, c)) for z in (a, b))
        p = dense([a, b])
        f.put(tube(f, p, [w] * len(p)), GOLD[1:], [0, 0.2, 0.4, 0.6, 0.8])


def bellclap() -> list[Fx]:
    fs = frames(80, 64, 12)
    # (흔들린 각, 추의 치우침, 크기)
    keys = [(6, 0, 0.66), (-24, 5, 0.8), (-32, 6, 0.8), (0, 0, 0.8), (30, -6, 0.8), (32, -6, 0.8), (2, 0, 0.8), (-28, 6, 0.8), (-16, 3, 0.8), (12, -3, 0.7), (-6, 2, 0.54), (4, 0, 0.36)]
    born = [(1, 1), (2, 1), (4, -1), (5, -1), (7, 1), (8, 1)]
    for k, f in enumerate(fs):
        d, tongue, z = keys[k]
        for b, side in born:
            t = k - b
            if 0 <= t <= 4:
                bracket(f, 40, 33, (22, 28, 33, 37, 39.6)[t], side, (2.8, 2.7, 2.3, 1.9, 1.5)[t], (0, 0, 0.1, 0.32, 0.56)[t])
        x, y = 40, 18 + 16 * (0.8 - z)
        cowbell(f, x, y, z, d, tongue)
        if k in (1, 4, 7):  # 추가 벽을 치는 자리
            side = 1 if d < 0 else -1
            bang(f, *place(x, y, z, d)(side * 14, 27), 10, [90 - side * 90 + a for a in (0, 50, -50)], 3, 0, 0.2)
    return fs


# ---------- 천자문의 책장 ----------

def leafpage(f: Fx, x: float, y: float, z: float, deg: float, face: float, curl: float) -> None:
    """책에서 빠진 한 장. (x, y)는 꿰맨 쪽의 가운데, deg는 뻗는 쪽. 먹으로 찍은 점줄이 있다"""
    u, v = turn(f, x, y, deg)
    u, v = u / z, v / z - curl * np.clip(turn(f, x, y, deg)[0] / z / 25, 0, 1) ** 2 * 6
    v = v / face
    on = (u > 0) & (u < 25) & (np.abs(v) < 8.4)
    lit = 0.5 - curl * (u / 25 - 0.4) * 0.8 - v / 40
    idx = steps(on, lit, [0.1, 0.4, 0.66])
    for c in (-4.4, 0, 4.4):  # 글자로 읽히지 않게 토막 난 줄만 긋는다. 네모난 점은 창문으로 보인다
        idx[on & (np.abs(v - c) < 0.75) & (u > 7) & (u < 22.5) & ((u + c * 2) % 6 < 4.4)] = 5
    idx[on & (u < 3)] = 4
    daub(f, idx, [P["paper"][2], P["paper"][3], P["ivory"][3], WHITE, P["blue"][2], P["steel"][1]])


def blot(f: Fx, x: float, y: float, r: float, deg: float) -> None:
    """먹방울. 새까맣게 칠하면 어두운 굴에서 묻히므로 책의 표지와 같은 쪽빛이 돈다"""
    drop(f, x, y, r, deg, [P["blue"][0], P["blue"][1], P["blue"][2]], INK, 2.4)


def pagefan() -> list[Fx]:
    fs = frames(88, 56, 12)
    ox, oy = 9, 34
    n = 5
    for k, f in enumerate(fs):
        go = (0.2, 0.66, 1)[min(k, 2)]
        rows = []
        for i in range(n):
            a = (-62 + 31 * i) * go
            t = k - 2 - i * 0.7  # 위쪽 장부터 잇달아 떨어져 나간다
            q = min(1, max(0, t) / 4.2)
            if t < 7.5:
                rows.append((q, t, i, a))
        # 먹점은 책장 밑으로 지나간다. 위에 얹히면 책장에 뚫린 구멍으로 보인다
        for born, x, y, vx, vy, r in ((3, 42, 8, 5, 0, 1.9), (3, 40, 31, 5.4, -0.4, 2), (4, 47, 20, 5, -0.8, 2), (5, 48, 49, 5, -0.6, 1.9), (5, 58, 7, 5, 0.4, 1.8), (6, 60, 26, 4.6, 0.6, 2), (7, 62, 38, 4.6, 0.4, 1.9)):
            t = k - born
            if 0 <= t <= 3:
                blot(f, x + vx * t, y + vy * t + 0.1 * t * t, r * (0.9, 1, 0.84, 0.6)[t], float(np.degrees(np.arctan2(vy + 0.2 * t, vx))))
        for q, t, i, a in sorted(rows, key=lambda o: (-o[0], -o[2])):
            # 부채의 살이 뻗은 쪽 그대로 날아가야 흩어져도 부채꼴이 남는다
            far = 3 + 58 * q
            x, y = ox + far * cos(radians(a * 0.62)) * (1 if q else 1), oy + (far * 0.44 + 3) * sin(radians(a)) * (0.4 + 0.6 * min(1, q * 2 + 0.2))
            z = 0.9 - 0.38 * max(0, q - 0.45) / 0.55 if t < 4.2 else 0.52 - 0.1 * (t - 4.2)
            d = a * (1 - 0.72 * q) + (12 * sin(t * 1.5 + i * 1.3) if q else 0)
            face = 1 if not q else 0.74 + 0.24 * cos(t * 1.7 + i)
            curl = 0.25 if not q else 0.8 * sin(t * 1.4 + i * 2)
            y = min(max(y, 10 * z + 2 + max(0, -25 * z * sin(radians(d)))), 53 - 9 * z - max(0, 25 * z * sin(radians(d))))
            leafpage(f, min(x, 85 - 25 * z), y, z, d, face, curl)
        if k in (1, 2):  # 부채를 펼친 결
            r = 31 if k == 2 else 27
            p = [(ox + r * cos(radians(d)), oy + r * 0.86 * sin(radians(d))) for d in np.linspace(-70, 58 if k == 2 else 20, 90)]
            f.put(tube(f, p, ws(len(p), spindle(2, 0.7))), BREEZE, [0, 0.3, 0.55, 0.8])
    return fs


# ---------- 떡고개 마루: 호랑나비의 가루 ----------

# 몸이 보이게 두 날개의 사이를 넉넉히 비운다
UPPER = [(6, 0), (7, -12), (14, -24), (25, -31), (34, -31), (36, -23), (32, -11), (22, -1), (11, 3)]
LOWER = [(6, 3), (14, 2), (24, 4), (30, 11), (29, 18), (24, 21), (27, 30), (24, 34), (19, 29), (16, 21), (10, 14)]


def stripedust() -> list[Fx]:
    fs = frames(80, 72, 12)
    cx, cy = 40, 34
    gold = [P["brass"][1], P["brass"][2], P["brass"][3], P["fire"][4]]
    soot = [INK, P["hair"][0], P["hair"][1]]
    # (펼친 폭, 크기, 삭은 정도, 가라앉은 높이)
    keys = [(0.5, 0.56, 0, 0), (0.72, 0.8, 0, 0), (0.98, 0.98, 0, 0), (1, 1, 0, 0), (0.72, 1, 0, 0), (1, 1, 0, 0), (1.01, 1, 0.24, 0), (1.02, 1, 0.36, 0.4), (1.03, 1, 0.46, 0.9), (1.04, 0.99, 0.55, 1.4), (1.05, 0.98, 0.63, 2), (1.06, 0.97, 0.7, 2.6)]
    for k, f in enumerate(fs):
        wide, z, gone, sink = keys[k]
        g = Fx(80, 72)
        for s in (-1, 1):
            for wing, seed in ((LOWER, 1851), (UPPER, 1852)):
                line = smooth([(cx + s * a * wide * z, cy + b * z + sink) for a, b in wing] + [(cx + s * wing[0][0] * wide * z, cy + wing[0][1] * z + sink)], 8)
                on = shape(g, line)
                rim = tube(g, line, [3.4 * z] * len(line)) > 0
                u, v = (g.X - cx) * s / (wide * z), (g.Y - cy - sink) / z
                ang, r = np.degrees(np.arctan2(v, u)), np.hypot(u, v)
                wob = (n2(seed, u / 7, v / 7) - 0.5) * 7
                # 줄무늬는 넉넉히 굵어야 범 무늬로 읽힌다
                band = ((ang + wob + (9 if wing is UPPER else 0)) % 21 < 7) & (r > 13)
                lit = 0.5 - v / 60 + (n2(seed + 5, g.X / 1.6, g.Y / 1.6) - 0.5) * 1.2
                for ramp, m in ((gold, on & ~band), (soot, on & (band | (rim & (r > 15))))):
                    g.fill(m, ramp[0])
                    for c, t in zip(ramp[1:], (0.1, 0.44, 0.8)):
                        g.fill(m & (lit > t), c)
        # 가장자리가 부슬부슬해야 진짜 날개가 아니라 가루로 보인다
        k2 = Fx(80, 72)
        lay(k2, g, P["brass"][1])
        solid = k2.a[..., 3] > 0
        skin = solid & ~(np.roll(solid, 2, 0) & np.roll(solid, -2, 0) & np.roll(solid, 2, 1) & np.roll(solid, -2, 1))
        k2.cut(skin & (holes(k2, 1861, 2.2) < 0.4))
        k2.clean(4)
        if gone:  # 두 날개가 똑같이 삭아야 끝까지 나비로 읽힌다
            h = holes(k2, 1863, 5)
            h = np.where(k2.X < cx, np.roll(h[:, ::-1], 1, axis=1), h)
            k2.cut(h < gone)
            k2.clean(6)
        over(f, k2)
    return fs


# ---------- 가래떡 ----------

def dough(f: Fx, pts: Sequence[Pt], wid: Sequence[float], cut: tuple[float, float] | None = None) -> None:
    """희고 말랑한 떡. cut은 칼로 썬 양 끝의 x로, 그 밖으로 나간 둥근 끝을 자른다"""
    k = Fx(f.w, f.h)
    on, u, s, lit = strip(k, pts, wid)
    shade(k, on, lit, RICE, [-0.24, 0.12, 0.7])
    if cut:
        k.cut((k.X < cut[0]) | (k.X > cut[1]))
    elif max(wid) > 3:  # 잡아 늘인 결. 굵고 짧은 토막에 넣으면 통나무로 보인다
        k.fill(on & (np.abs(u - 0.3) < 0.13) & (n2(1881, s / 8, 0 * s) > 0.5), RICE[1])
        k.fill(on & (np.abs(u + 0.12) < 0.11) & (n2(1882, s / 7, 0 * s) > 0.6), RICE[1])
    lay(f, k)


def cutface(f: Fx, x: float, y: float, r: float, side: int) -> None:
    """칼로 썬 단면. 둥근 덩이로 끝나면 뼈나 아령으로 보인다"""
    k = Fx(f.w, f.h)
    k.fill(np.hypot((k.X - x) / (r * 0.42), (k.Y - y) / r) < 1, RICE[2] if side < 0 else RICE[1])
    k.fill(np.hypot((k.X - x + 0.4) / (r * 0.24), (k.Y - y + 0.5) / (r * 0.66)) < 1, RICE[3] if side < 0 else RICE[2])
    k2 = Fx(f.w, f.h)  # 몸통에 닿은 쪽은 옅게, 바깥쪽은 몸통과 같은 먹선으로 두른다
    lay(k2, k, INK)
    k2.cut((k2.X - x) * side < 0)
    over(f, k2)
    k2 = Fx(f.w, f.h)
    lay(k2, k, RICE[0])
    k2.cut((k2.X - x) * side >= 0)
    over(f, k2)


def doughlash() -> list[Fx]:
    fs = frames(128, 56, 12)
    # (지나는 점, 뿌리의 굵기, 끝의 굵기, 끝이 말린 각도)
    # 뿌리는 뭉툭하고 끝은 실처럼 가늘어야 채찍으로 읽힌다
    # 뿌리는 바닥에 퍼져 있다가 일어선다. 곧추서면 물주전자의 주둥이로 보인다
    keys = [([(8, 48), (18, 47), (25, 40), (20, 34)], 6, 2.4, -160), ([(8, 48), (17, 45), (16, 29), (23, 13), (38, 10), (45, 18)], 6, 1.5, 260), ([(8, 48), (19, 43), (27, 26), (44, 11), (66, 9), (80, 17)], 6, 1.4, 200), ([(8, 48), (24, 42), (44, 26), (68, 12), (92, 10), (106, 16)], 6, 1.3, 120),
            ([(8, 48), (28, 45), (58, 36), (90, 28), (112, 26)], 6, 1.2, 0), ([(8, 48), (22, 42), (38, 27), (62, 40), (88, 22), (110, 30)], 6, 1.3, -160), ([(8, 48), (26, 47), (40, 42), (58, 26), (80, 42), (102, 30)], 6, 1.4, 200),
            ([(8, 48), (22, 42), (34, 33), (52, 45), (70, 32), (88, 40)], 6, 1.5, -220), ([(8, 48), (22, 43), (32, 39), (46, 46), (58, 38), (69, 43)], 6, 1.7, -240), ([(8, 48), (21, 45), (30, 41), (40, 47), (48, 44)], 5.6, 1.9, -260), ([(8, 49), (18, 47), (27, 46)], 4.6, 1.9, -200), ([(9, 50), (16, 50)], 3, 1.8, 0)]
    for k, f in enumerate(fs):
        pts, w0, w1, roll = keys[k]
        p = dense(smooth(pts, 24), 0.8)
        if k in (2, 3, 4):  # 끝이 휩쓸고 온 길
            a, b = keys[k - 1][0][-1], pts[-1]
            for j, (dx, dy) in enumerate(((0, -8), (-9, 7))):
                q = bez((a[0] + dx - 8, max(4, a[1] + dy)), ((a[0] + b[0]) / 2, max(3, min(a[1], b[1]) + dy - 3)), (b[0] + dx + 2, max(4, b[1] + dy)), 90)
                f.put(tube(f, q, ws(90, spindle(2.4 - 0.4 * j, 0.7))), BREEZE, [0, 0.3, 0.55, 0.8])
        if roll:
            (x0, y0), q = p[-5], p[-1]
            d = float(np.degrees(np.arctan2(q[1] - y0, q[0] - x0)))
            for t in np.linspace(0, 1, 44):
                q = polar(*q, 0.42 - 0.2 * t, d + roll * t)
                p.append(q)
        if k == 4:
            prongs(f, 115, 26, (-75, 75), 23, 4.4, 0.3, 32)
        if 4 <= k <= 9:  # 끝에서 털린 떡가루
            t = k - 4
            r = (3.4, 5, 5.4, 5.4, 5.2, 5)[t]
            g = Fx(128, 56)
            for dx, dy in ((-4, -12), (2, 13), (-20, 10), (-19, -11)):
                x, y = 113 + dx - 0.6 * t, 27 + dy * (1 + 0.1 * t)
                puff(g, [(x, y, r), (x - r * 1.1, y + 1, r * 0.7), (x + r * 0.8, y + 1.4, r * 0.6)], RICE, 1871 + dx, 1.4)
            fritter(f, g, 1876, 4, (0, 0, 0.2, 0.42, 0.56, 0.68)[t])
        n = len(p)
        wid = ws(n, lambda t: w1 + (w0 * 0.9 - w1) * (1 - t) ** 1.25)
        if k == 4:  # 후려친 끝이 올올이 갈라진다
            for a, ln in ((-34, 9), (30, 8)):
                q = bez(p[-1], polar(*p[-1], ln * 0.6, a * 0.5), polar(*p[-1], ln, a), 30)
                dough(f, q, ws(30, lambda t: 1.7 - 0.6 * t))
        dough(f, p, wid)
    return fs


def doughsnap() -> list[Fx]:
    fs = frames(88, 48, 11)
    cx, cy = 44, 24
    keys = [(13, 9, 9), (21, 8.8, 6.6), (28, 8.4, 4), (34, 8, 1.7)]
    for k, f in enumerate(fs):
        if k < 4:
            d, r, m = keys[k]
            sag = (0, 0.4, 1.4, 0)[k]
            p = [(cx + d * t, cy + sag * (1 - t * t) + (0.9 * sin(t * 9) if k == 3 else 0)) for t in np.linspace(-1, 1, 160)]
            wid = ws(160, lambda t: m + (r - m) * min(1, abs(2 * t - 1) * 1.25) ** 1.7)
            dough(f, p, wid, (cx - d - r * 0.62, cx + d + r * 0.62))
            for s in (-1, 1):
                cutface(f, cx + s * (d + r * 0.62), cy, r, s)
            if k in (2, 3):  # 양쪽에서 잡아당기는 힘
                for s in (-1, 1):
                    for dy in (-13, 13):
                        swish(f, (cx + s * 12, cy + dy * 0.8), (cx + s * (22 + 3 * k), cy + dy), 1.7)
            if k == 3:
                for s in (-1, 1):
                    swish(f, (cx + s * 3, cy - s * 7), (cx + s * 3, cy - s * 13), 1.8, 0, SPARK)
            continue
        t = k - 4
        # (단면 쪽 끝의 x, y, 굵기, 꼬리의 길이, 처진 정도, 끝에 맺힌 덩이)
        d, y, r, tail, sag, bead = ((34, 24, 8, 28, 0, 0), (34, 24, 8.2, 22, 14, 3.4), (33.6, 24, 8.6, 16, 10, 4.8), (34, 25, 8.4, 11, 6, 5.8), (35, 28, 7.4, 8, 6, 5.4), (36.4, 33, 5.8, 6, 10, 4.6), (38, 37, 4.4, 4, 0, 3.6))[t]
        if k == 4:
            bang(f, cx, cy, 20, (-90, 90, -58, 58, -122, 122), 4.6, 0, 0.24)
        for s in (-1, 1):
            a0 = 0 if s < 0 else 180
            p = [(cx + s * d, y)]
            for q in np.linspace(0, 1, 70):  # 끊긴 끝은 덩이가 맺혀 아래로 처진다. 뾰족하게 말아 올리면 엄니로 보인다
                p.append(polar(*p[-1], tail / 70, a0 - s * sag * q * 1.4))
            if bead:
                neck = bead * (0.56, 0.62, 0.78, 0.9, 0.9, 0.9)[t - 1]
                wid = [r] + ws(70, lambda q: float(np.interp(q, [0, 0.62, 0.9, 1], [r, neck, bead, bead])))
            else:
                wid = [r] + ws(70, lambda q: 0.6 + (r - 0.6) * (1 - max(0, q - 0.1) / 0.9) ** 1.5)
            edge = cx + s * (d + r * 0.5)
            dough(f, p, wid, (edge, 99) if s < 0 else (-9, edge))
            cutface(f, edge, y, r, s)
        if 0 < t < 5:  # 끊긴 자리에서 튄 떡 조각
            for i, (vx, vy) in enumerate(((-1.6, -4.4), (1.8, -3.4), (0.5, -5.2))):
                x, y2 = cx + vx * t * 1.6, cy + vy * t + 1.35 * t * t
                g = Fx(88, 48)
                e = np.hypot(g.X - x, g.Y - y2)
                g.fill(e < (2.6, 2.6, 2.4, 1.9)[t - 1], RICE[2])
                g.fill(np.hypot(g.X - x + 0.7, g.Y - y2 + 0.8) < 1.4, WHITE)
                lay(f, g)
    return fs


# ---------- 동아줄 ----------

def tuft(f: Fx, x: float, y: float, deg: float, ln: float, wide: float, seed: int, n: int = 6) -> None:
    """풀린 올. 굵기와 길이가 저마다 달라야 술이 아니라 끊긴 줄로 보인다"""
    g = np.random.default_rng(seed)
    k = Fx(f.w, f.h)
    for i in range(n):
        q = i / (n - 1) * 2 - 1
        a, l = deg + q * wide, ln * g.uniform(0.66, 1.08)
        e = polar(x, y, l, a + q * 30)
        s = polar(x, y, 3.4 * q, deg + 90)
        p = bez(s, polar(*s, l * 0.55, deg + q * wide * 0.4), e, 30)
        k.fill(tube(k, p, ws(30, lambda t: 1.6 - 0.8 * t)) > 0, CORDAGE[(1, 2, 3, 2, 1, 0)[i % 6]])
    lay(f, k)


def ropecut() -> list[Fx]:
    fs = frames(56, 88, 12)
    cx, mid = 28, 42
    ice = [P["blue"][4], P["steel"][4], WHITE, WHITE]
    # 줄이 내려온 구름: (y, 크기)
    sky = [(9, 0.8), (9, 1), (9, 1), (9, 1), (9, 1), (9, 1), (9, 1), (9, 1), (8, 0.9), (7.4, 0.74), (6.8, 0.54), (6.2, 0.34)]
    for k, f in enumerate(fs):
        dx = (0, 0, 1, -1, 0, 0, 0, 0, 0, 0, 0, 0)[k]
        if k < 4:
            low = (58, 73, 73, 74)[k]
            thin = (0, 0, 0.4, 0.74)[k]
            p = [(cx + dx * sin(t * pi) + (3 * sin(t * 3) if k == 0 else 0), 10 + (low - 10) * t) for t in np.linspace(0, 1, 170)]
            wid = [5 * (1 - thin * np.exp(-(((y - mid) / 7) ** 2))) for _, y in p]
            tuft(f, *p[-1], 90, 8, 24, 1890)
            rope(f, p, wid, CORDAGE)
            if k >= 2:  # 짧은 올이 하나씩 터져 곤두선다. 길게 휘면 선인장이나 새장으로 보인다
                for i, (s, dy, a, ln) in enumerate(((1, -7, 30, 6), (-1, 6, -34, 6), (-1, -8, 38, 5.4), (1, 8, -26, 5.4), (1, -13, 24, 5), (-1, 13, -22, 5), (-1, -14, 30, 4.4), (1, 14, -32, 4.4))[: (0, 0, 4, 8)[k]]):
                    b = (cx + s * 3.6, mid + dy)
                    q = dense([b, polar(*b, ln + 1.6, a if s > 0 else 180 - a)])  # 끊길 자리 쪽으로 눕는다
                    e = Fx(56, 88)
                    e.fill(tube(e, q, ws(len(q), lambda t: 1.3 - 0.7 * t)) > 0, CORDAGE[2 + i % 2])
                    lay(f, e, CORDAGE[0])
            if k in (1, 3):
                for s in (-1, 1):
                    swish(f, (cx + s * 12, mid + 12), (cx + s * 12, mid + 28), 1.7)
        else:
            t = k - 4
            # 위 토막은 튕겨 올라 흔들리고 아래 토막은 떨어져 사린다
            end = (33, 26, 30, 27, 25, 20, 14, 9)[t]
            sway = (0, 9, -8, 6, -4, 2, 0, 0)[t]
            z = sky[k][1]
            p = [(cx + sway * q * q, 8 + (end - 8) * q) for q in np.linspace(0, 1, 100)]
            if k < 11:
                tuft(f, *p[-1], 90 - sway * 3, 9 * z, 36 if t else 60, 1891)
                rope(f, p, 5 * z, CORDAGE)
            if t < 3:
                top, bot = ((51, 75), (59, 78), (68, 79))[t]
                bend = (0, 5, 11)[t]
                p = [(cx + bend * sin(q * pi * 1.6), top + (bot - top) * q) for q in np.linspace(0, 1, 120)]
                tuft(f, *p[-1], 90 - 4 * bend, 7, 24, 1890)
                tuft(f, *p[0], -90, 9, 36 if t else 60, 1892)
                rope(f, p, 5, CORDAGE)
            else:
                s = (1, 1, 0.94, 0.74, 0.5)[t - 3]
                tuft(f, cx + 13 * s, 76, -24, 9 * s, 30, 1893, 5)
                for ry, r in ((78, 15), (74.6, 11), (71.6, 6.4)):
                    q = [polar(cx, 80 - (80 - ry) * s, r * s, a, 0.34) for a in np.linspace(0, 360, 160)]
                    rope(f, q[80:] + q[:81], 3.5 * s, CORDAGE)
            if t == 0:
                bang(f, cx, mid, 25, (0, 180, -28, 28, 152, 208), 4.6, 0, 0.26)
            if t < 6:  # 지푸라기 부스러기
                for i, (vx, vy) in enumerate(((-3.4, -3), (3.6, -2.4), (-2.6, 0.4), (2.8, 1), (1.4, -4.6))):
                    q = t + 0.6
                    x, y = cx + vx * q * 1.25 + (3 if vx > 0 else -3), mid + vy * q + 1.15 * q * q
                    if 5 < x < 51 and y < 80:
                        g = Fx(56, 88)
                        a = i * 50 + t * 44
                        s = bez(polar(x, y, 3.4, a), polar(x, y, 2.6, a + 90), polar(x, y, 3.4, a + 180), 30)
                        g.fill(tube(g, s, ws(30, lambda t: 0.95 - 0.3 * t)) > 0, CORDAGE[1 + i % 3])
                        lay(f, g)
        y, z = sky[k]
        puff(f, [(cx, y, 6 * z), (cx - 9 * z, y + 0.6, 5 * z), (cx + 9 * z, y + 0.6, 5 * z), (cx - 17 * z, y + 1.6, 3.4 * z), (cx + 17 * z, y + 1.6, 3.4 * z)], ice, 1895, 1)
    return fs


# ---------- 분필 ----------

def chalk(f: Fx, x: float, y: float, ln: float, deg: float, z: float = 1) -> None:
    """(x, y)가 앞 끝인 분필 토막"""
    k = Fx(f.w, f.h)
    u, v = turn(k, x, y, deg)
    u, v = u / z, v / z
    on = (u < 0) & (u > -ln) & (np.abs(v) < 3.6 - np.clip(u + 1.4, 0, 2) * 0.7)
    lit = light(np.zeros_like(v), v / 3.7, deg)
    idx = steps(on, lit, [-0.1, 0.24, 0.5])
    idx[on & (u < -ln + 1.8)] = 1  # 부러진 단면
    for i, c in enumerate(RICE):
        k.fill(idx == i, c)
    lay(f, k)


def chalkdart() -> list[Fx]:
    fs = frames(80, 40, 10)
    cy = 20
    tips = [19, 32, 45]
    # 부서진 토막: (처음 x, 빠르기 x, y, 길이, 도는 빠르기)
    bits = [(42, 0.8, -4, 6, 70), (33, -2.4, -3.4, 7, -60), (25, -3.4, -1.4, 5, 50)]
    for k, f in enumerate(fs):
        # 칠판에 그은 것 같은 자취. 곧은 바람 결로 두면 화살과 갈리지 않는다
        if 0 < k < 7:
            x0, x1 = (0, 3, 3, 3, 5, 9, 13)[k], (0, 17, 30, 42, 42, 40, 38)[k]
            grit = n2(1901, f.X / 3.4, f.Y / 1.3)
            m = (f.X > x0) & (f.X < x1) & (np.abs(f.Y - cy) < 2.6) & (grit > (0, 0.24, 0.26, 0.34, 0.44, 0.54, 0.62)[k])
            f.fill(m, P["ivory"][2])
            f.fill(m & (np.abs(f.Y - cy + 0.6) < 1.4), WHITE)
            f.clean(4)
        if k >= 2:  # 가루는 부딪힌 자리에서 오른쪽으로 부채처럼 핀다
            t = k - 2
            far = (5, 11, 15.6, 18, 19.6, 20.6, 21.4, 22)[t]
            r = (4, 6, 7, 7, 6.8, 6.4, 6, 5.6)[t]
            blobs = []
            for a in (-84, 84, -42, 42, 0):
                x, y = polar(46, cy, far * (0.82 if abs(a) > 60 else 1.2 if a == 0 else 1), a)
                blobs.append((min(x, 76 - r), min(max(y, r + 3), 36 - r), r * (0.8 if abs(a) > 60 else 1)))
            blobs.append((46 + far * 0.4, cy, r))
            g = Fx(80, 40)
            puff(g, blobs, RICE, 1903, 2)
            fritter(f, g, 1905, 5, (0, 0, 0, 0.12, 0.26, 0.38, 0.48, 0.57)[t])
        if k == 2:
            prongs(f, 46, cy, (-90, 90), 17, 4.2, 0.3)
        if k < 3:
            chalk(f, tips[k], cy, 17, 0)
        else:
            t = k - 2
            for x, vx, vy, ln, w in bits:
                y = min(cy + vy * t * 1.1 + 0.95 * t * t, 34.5)
                z = (1, 1, 1, 1, 0.94, 0.86, 0.76)[t - 1]
                a = w * t if y < 34 else (12 if w > 0 else -8)
                x, y = x + vx * min(t, 5), max(5, y)
                chalk(f, *polar(x, y, ln * z / 2, a), ln, a, z)
    return fs


# ---------- 달 방앗간: 돌절구 ----------

def mortar(u: np.ndarray, v: np.ndarray, deg: float) -> np.ndarray:
    """돌절구의 색 번호. 바닥의 한가운데가 (0, 0)"""
    half = np.interp(v, [-30, -26, -25, -14, -7, -4, -3, 0], [19, 19.4, 17.6, 16.4, 11, 10, 12.4, 13])
    on = (v < 0) & (v > -30) & (np.abs(u) < half)
    lit = light(np.clip(u / half, -1, 1) * 0.94, np.where(v > -14, 0.35, -0.1), deg)
    lit = lit + (n2(1911, u / 2.4, v / 2.4) - 0.5) * 0.36
    idx = steps(on, lit, [-0.34, 0.0, 0.42, 0.8])
    idx[on & (n2(1912, u / 1.3, v / 1.1) > 0.84)] = 4  # 정 자국
    moss = n2(1913, u / 4.6 + 3, v / 3.6)
    idx[on & (moss > 0.86)] = 5
    idx[on & (moss > 0.92)] = 6
    idx[on & (np.abs(v + 25.4) < 0.7)] = 0
    well = np.hypot(u / 19.4, (v + 30) / 5) < 1
    idx[well] = 3
    idx[np.hypot(u / 16, (v + 30) / 3.6) < 1] = 0
    return idx


GRANITE = [TIN[0], TIN[1], TIN[2], TIN[3], TIN[4], P["leaf"][2], P["leaf"][3]]


def fissures(f: Fx, x: float, y: float, grow: float, thin: float) -> None:
    """바닥의 금. 굵기가 줄어드는 가지라야 거미줄로 보이지 않는다"""
    ways = [[(0, 0), (9, 1), (15, -1.6), (24, 1), (31, 0)], [(0, 0), (-9, -1), (-17, 1.6), (-25, 0), (-35, 1.4)], [(6, 1), (12, 4), (21, 5)], [(-10, 0), (-16, 4), (-25, 5.4)], [(-4, 0), (-2, 5)]]
    g = Fx(f.w, f.h)
    for i, w in enumerate(ways):
        p = dense([(x + a, y + b) for a, b in w])
        p = p[: max(2, int(len(p) * grow))]
        wid = ws(len(p), lambda t: (2.4 if i < 2 else 1.6) * thin * (1 - 0.8 * t))
        g.fill(tube(g, [(a, b + 1) for a, b in p], wid) > 0, P["rock"][4])
        g.fill(tube(g, p, wid) > 0, INK)
    over(f, g)


def stonetip() -> list[Fx]:
    fs = frames(96, 64, 12)
    gy, px = 55, 39
    # (기울기, 들린 높이)
    keys = [(-8, 0), (10, 0), (42, 0), (78, 1), (70, 2.4), (78, 1), (78, 1)]
    cores = [(-9, -24), (9, -25), (0, -15), (-8, -7), (9, -9)]
    for k, f in enumerate(fs):
        if k >= 3:
            t = k - 3
            fissures(f, 54, gy + 1.6, (0.5, 0.86, 1, 1, 1, 1, 1, 1, 1)[t], (1, 1, 1, 1, 1, 0.9, 0.76, 0.6, 0.44)[t])
        if k == 3:
            fan(f, 56, gy, [(-170, 40), (-154, 30), (-10, 34), (-26, 28)], 5, SPARK, 0, 0.5)
        if k < len(keys):
            deg, up = keys[k]
            sx = px if deg > 0 else px - 26  # 넘어가는 쪽의 발끝을 딛고 돈다
            at = place(sx, gy - up, 1, deg)
            x, y = at(-13 if deg > 0 else 13, 0)
            u, v = turn(f, x, y, deg)
            daub(f, mortar(u, v, deg), GRANITE)
            if k == 2:
                for r in (45, 40):
                    p = [polar(px, gy, r, d) for d in np.linspace(-122, -92, 50)]
                    f.put(tube(f, p, ws(50, spindle(2.2, 0.7))), BREEZE, [0, 0.3, 0.55, 0.8])
        else:  # 금 간 절구가 토막토막 갈라져 주저앉는다
            t = k - len(keys)
            z = (1, 0.92, 0.76, 0.56, 0.34)[t]
            base = place(px, gy - 1, 1, 78)
            at_ = []
            for i, c in enumerate(cores):
                x, y = base(c[0] - 13, c[1])
                out = (2, 6, 9, 11, 12)[t]
                x2 = x + (x - 56) / 14 * out * 0.7
                y2 = min(gy - 5 * z, y + (1, 9, 20, 26, 30)[t])
                at_.append((min(max(x2, 13), 83), y2, 78 + (i * 37 % 60 - 30) * t * 0.5, z))
            pieces(f, mortar, GRANITE, cores, at_)
        if 3 <= k <= 10:  # 아가리에서 울컥 쏟아져 퍼진 반죽
            t = k - 3
            w, h = ((7, 9), (10, 9), (12, 7.4), (13, 6.4), (13, 5.4), (12, 4.4), (10, 3.4), (7, 2.4))[t]
            for x, a, b in ((78, w * 0.8, h), (79 + w * 0.55, w * 0.62, h * 0.6)):  # 띠로 이으면 뼈다귀로 보인다. 바닥에 퍼진 덩이 둘로 둔다
                g = Fx(96, 64)
                d, v = (g.X - x) / a, (g.Y - gy - 1.6) / np.where(g.Y < gy + 1.6, b, 1.8)
                on = np.hypot(d, v) < 1
                shade(g, on, light(d * 0.9, np.where(v < 0, v, 0.3) * 0.9, 0), RICE, [-0.1, 0.16, 0.66])
                lay(f, g)
        if 3 <= k <= 9:
            t = k - 3
            for i, (x0, a, v, s) in enumerate(((36, -140, 7, 3.4), (40, -118, 9.6, 4), (34, -158, 6.4, 3), (76, -72, 9.4, 3.6), (80, -50, 7.4, 4), (48, -98, 13, 3))):
                q = t + 0.9
                x, y = x0 + v * cos(radians(a)) * q * 0.8, gy - 8 + v * sin(radians(a)) * q * 0.92 + 1.5 * q * q
                y = min(y, gy + 2)
                if 7 < x < 89 and y > 6:
                    rock(f, x, y, s * (1 if t < 5 else 0.7), 50 * i + 40 * t, 1920 + i, STONE)
        if 3 <= k <= 9:
            t = k - 3
            r = (4.6, 6, 6, 5.2, 4.2, 3, 2)[t]
            # 오른쪽에는 반죽이 있어 먼지를 겹치지 않는다. 겹치면 뼈다귀로 보인다
            x = 27 - 1.2 * t
            puff(f, [(x, gy + 1 - t * 0.6, r), (x - r * 0.9, gy + 3 - t * 0.4, r * 0.66), (x + r, gy + 3 - t * 0.3, r * 0.7)], [P["rock"][3], P["rock"][4], P["rock"][5], P["ivory"][2]], 1930, 1.6)
    return fs


# ---------- 초승달 ----------

def lune(f: Fx, x: float, y: float, r: float, deg: float, wane: float) -> None:
    """초승달. deg는 두 뿔이 향하는 쪽, wane이 클수록 가늘다"""
    k = Fx(f.w, f.h)
    u, v = turn(k, x, y, deg)
    u, v = u / r, v / r
    d = np.hypot(u, v)
    on = (d < 1) & (np.hypot(u - 0.62 + 0.36 * wane, v) > 0.82 + 0.06 * wane)
    lit = light(np.clip(u, -1, 1) * 0.8, np.clip(v, -1, 1) * 0.8, deg)
    shade(k, on, lit, MOON, [-0.3, 0.12, 0.66])
    for a, b, q in ((-0.7, 0.24, 0.13), (-0.56, 0.6, 0.09), (-0.62, -0.4, 0.1)):  # 달의 자국
        k.fill(on & (np.hypot(u - a, v - b) < q), MOON[0])
        k.fill(on & (np.hypot(u - a - 0.04, v - b - 0.04) < q * 0.55), MOON[1])
    lay(f, k)


def moonnip() -> list[Fx]:
    fs = frames(64, 64, 11)
    c, tilt = 32, -32
    # (사이의 절반, 크기, 엇갈린 폭, 가늘어진 정도, 도는 각)
    keys = [(20, 9, 0, 0.4, 40), (17.5, 13, 2, 0, 16), (18, 14, 3, 0, 4), (7, 15, 4, 0, 0), (5.6, 15, 4.2, 0, 0), (13, 14.6, 3, 0, 5), (5.6, 15, 4.2, 0, 0), (10, 14, 3, 0.15, -8), (15.6, 12.4, 2, 0.5, -26), (19.6, 10, 1, 0.9, -48), (23, 7, 0, 1.2, -72)]
    for k, f in enumerate(fs):
        d, r, off, wane, roll = keys[k]
        if k in (3, 6):
            prongs(f, c, c, (tilt + 90, tilt - 90), 30, 5, 0.42)
        if k == 2:
            for s in (-1, 1):
                m = polar(c, c, 5, tilt + (0 if s > 0 else 180))
                for side in (-1, 1):
                    a = polar(*m, 12, tilt + 90 * side)
                    swish(f, polar(*a, 8, tilt + (0 if s > 0 else 180)), a, 1.7)
        for s in (-1, 1):
            face = tilt + (180 if s > 0 else 0)
            x, y = polar(c, c, d, tilt + (0 if s > 0 else 180))
            x, y = polar(x, y, off * s, tilt + 90)
            lune(f, x, y, r, face + roll, wane)
        for born, a in ((3, tilt + 72), (3, tilt - 108), (6, tilt + 108), (6, tilt - 72)):
            t = k - born
            if 1 <= t <= 4:  # 물린 자리에서 튄 노란 빛
                x, y = polar(c, c, (17, 22, 25, 27)[t - 1], a)
                x, y = min(max(x, 7), 57), min(max(y, 7), 57)
                if t < 3:
                    star(f, x, y, (5.6, 5)[t - 1])
                else:
                    glint(f, x, y, (5.4, 3.8)[t - 3], [P["brass"][2], P["brass"][3], P["fire"][4]])
    return fs


# ---------- 토기 ----------

def claypot(u: np.ndarray, v: np.ndarray, deg: float) -> np.ndarray:
    """빗살무늬 토기의 색 번호. 몸통의 한가운데가 (0, 0)"""
    half = np.interp(v, [-11, -8, -2, 5, 12, 16], [13, 13.4, 14, 11, 4.6, 0.6])
    on = (v > -11) & (v < 16) & (np.abs(u) < half)
    lit = light(np.clip(u / np.maximum(half, 1), -1, 1) * 0.92, np.clip(v / 22, -1, 1), deg)
    idx = steps(on, lit, [-0.3, 0.02, 0.4, 0.8])
    row = np.floor((v + 7) / 4.6)
    comb = on & (v > -6) & (((u + np.where(row % 2 == 0, 1, -1) * v) % 4) < 1.15)
    idx[comb] = np.maximum(0, idx[comb] - 2)
    idx[on & (np.abs(v + 6.6) < 0.7)] = 0
    for s in (-1, 1):  # 토끼 귀처럼 솟은 손잡이
        e = np.hypot((u - s * 7) / 4.6, (v + 17) / 8.4)
        ear = (e < 1) & (e > 0.42) & (v < -9)
        idx[ear] = steps(ear, light((u - s * 7) / 7, (v + 17) / 12, deg), [-0.3, 0.02, 0.4, 0.8])[ear]
    lip = np.hypot(u / 13, (v + 11) / 3) < 1
    idx[lip] = 3
    idx[np.hypot(u / 10.6, (v + 11) / 1.8) < 1] = 0
    return idx


def potcrack() -> list[Fx]:
    fs = frames(72, 64, 11)
    cx, cy = 36, 33
    cores = [(-7, -17), (7, -17), (-8, -5), (3, -7), (10, -2), (-4, 4), (5, 5), (0, 12)]
    # 조각마다 (빠르기 x, y, 도는 빠르기)
    fly = [(-4.4, -5.4, -34), (4.2, -5.8, 38), (-6.4, -2, 30), (1.2, -6.6, -26), (6.6, -2.4, 34), (-4.4, 0.8, -40), (4.6, 0.6, 36), (0.4, -2.6, 48)]
    for k, f in enumerate(fs):
        if k < 2:
            x, y, d, z = ((17, 24, -52, 0.62), (26, 28, -24, 0.86))[k]
            if k:
                for a, b in (((3, 14), (12, 21)), ((6, 26), (13, 31))):
                    swish(f, a, b, 1.8)
            u, v = turn(f, x, y, d)
            daub(f, claypot(u / z, v / z, d), CLAY)
        elif k < 4:
            if k == 3:
                bang(f, cx, cy, 30, range(-72, 288, 36), 5.4, 0, 0.3)
            gap = 0.03 if k == 2 else 0.2  # 틈으로 빛이 샌다
            if k == 2:
                bang(f, cx + 17, cy, 13, (-60, -20, 20, 60), 4, 0, 0.2)
            pieces(f, claypot, CLAY, cores, [(cx + a * (1 + gap), cy + b * (1 + gap), 4 if k == 2 else 0, 1) for a, b in cores])
        else:
            t = k - 3
            z = (1, 1, 1, 0.96, 0.84, 0.68, 0.5)[t - 1]
            at_ = []
            for (a, b), (vx, vy, w) in zip(cores, fly):
                x = cx + a * 1.2 + vx * (1 - 0.86**t) / 0.14
                y = cy + b * 1.2 + vy * t * 0.8 + 1.5 * t * t
                at_.append((min(max(x, 10), 62), max(11, min(y, 55 + 3 * (1 - z))), w * min(t, 5), z))
            if t < 4:  # 깨지며 이는 흙먼지
                r = (6, 6.4, 4)[t - 1]
                puff(f, [(cx + s * (9 + 5 * t), cy + 10 + 4 * t, r) for s in (-1, 1)] + [(cx + s * (3 + 3 * t), cy + 13 + 3 * t, r * 0.8) for s in (-1, 1)], DUST, 1941, 1.8)
            pieces(f, claypot, CLAY, cores, at_)
    return fs


EFFECTS: list[tuple[str, Callable[[], list[Fx]], int, tuple[int, int]]] = [
    ("emberwheel", emberwheel, 14, (96, 88)), ("roastwhiff", roastwhiff, 12, (64, 64)), ("ricespill", ricespill, 12, (64, 64)), ("jawclap", jawclap, 14, (72, 56)),
    ("browbump", browbump, 13, (64, 64)), ("basketdrop", basketdrop, 13, (72, 56)), ("bellclap", bellclap, 13, (80, 64)), ("pagefan", pagefan, 13, (88, 56)),
    ("stripedust", stripedust, 12, (80, 72)), ("doughlash", doughlash, 15, (128, 56)), ("doughsnap", doughsnap, 13, (88, 48)), ("ropecut", ropecut, 13, (56, 88)),
    ("chalkdart", chalkdart, 14, (80, 40)), ("stonetip", stonetip, 13, (96, 64)), ("moonnip", moonnip, 13, (64, 64)), ("potcrack", potcrack, 14, (72, 64)),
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
    save(im, "fx18.png", meta)
    print(f"fx18.png {im.width}x{im.height}, 효과 {len(meta)}개")


if __name__ == "__main__":
    main()
