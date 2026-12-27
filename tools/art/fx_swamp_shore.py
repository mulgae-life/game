"""이무기 늪 둘레 사냥터의 효과 애니메이션. 모기 늪, 악어 강, 갯벌의 열하나 → fx_swamp.py가 fx10.png로 묶는다

- 형식과 화풍은 fx_foes.py와 같다. 한 줄에 효과 하나, 반투명 없음.
- 방향이 있는 효과는 왼쪽에서 오른쪽으로 친다.
- 물건(대롱, 잔, 종이, 엿, 깃발, 턱, 칫솔, 펄, 가위, 끈, 붓)에만 INK 외곽선을 두른다. 빛, 김, 거품은 외곽선이 없다.
- 붉은 것은 피가 아니라 석류즙이다. 장부에는 글자 대신 줄과 점만 있다.
"""
from __future__ import annotations

import sys
from math import cos, pi, radians, sin
from pathlib import Path
from typing import Callable, Sequence

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fx import FIRE, WHITE, Fx, Pt, bez, dense, polar, spindle, ws  # noqa: E402
from fx_foes import FOAM, WATER, WIND, coin, frames, lay, n2, puff, shade, strip, tube, turn  # noqa: E402
from fx_haunt_shrine import ooze, shake_ring  # noqa: E402
from fx_pass import over  # noqa: E402
from fx_vale import fan, shape, spin  # noqa: E402
from pix import INK, PAL as P  # noqa: E402

SILVER = [P["steel"][1], P["steel"][2], P["steel"][3], P["steel"][4], WHITE]
JUICE = [P["red"][0], P["red"][1], P["red"][2], P["red"][3], P["rose"][2]]
ROSY = [P["red"][1], P["rose"][1], P["rose"][2], P["glow"][0], WHITE]
VAPOR = [P["purple"][1], P["purple"][2], P["purple"][3], P["purple"][4]]
TAFFY = [P["brass"][1], P["brass"][2], P["fox"][3], P["glow"][0]]
HIDE = [P["leaf"][0], P["leaf"][1], P["leaf"][2], P["leaf"][3], P["leaf"][4]]
BELLY = [P["dirt"][2], P["dirt"][4], P["dirt"][5], P["paper"][3]]
STEAM = [P["skin"][3], P["glow"][0], WHITE, WHITE]
SLEEP = [P["blue"][2], P["blue"][3], P["blue"][4], P["steel"][4]]
SILT = [P["rock"][1], P["rock"][2], P["ivory"][0], P["ivory"][1], P["ivory"][2]]
CORD = [P["blue"][1], P["blue"][2], P["blue"][3], P["blue"][4]]
INKY = [INK, P["night"][0], P["night"][1], P["night"][2], P["night"][3]]


# ---------- 도구 ----------

def drop(f: Fx, x: float, y: float, r: float, deg: float, ramp: Sequence[str], edge: str | None = INK, tail: float = 2.2, bend: float = 0) -> None:
    """방울. deg는 나아가는 쪽이고 꼬리는 그 뒤로 가늘어진다. bend만큼 꼬리가 휜다"""
    p = bez((x, y), polar(x, y, r * tail * 0.5, deg + 180), polar(x, y, r * tail, deg + 180 + bend), 40)
    k = Fx(f.w, f.h)
    v = tube(k, p, ws(40, lambda t: r * (1 - t) ** 0.8 + 0.3))
    k.put(v, ramp, [0, 0.16, 0.36, 0.56, 0.74][: len(ramp)])
    lay(f, k, edge)
    if r > 2:
        f.px(x - r * 0.36, y - r * 0.4, WHITE)


def glint(f: Fx, x: float, y: float, r: float, ramp: Sequence[str] = (P["foxfire"][2], P["foxfire"][3], WHITE)) -> None:
    """네 갈래로 반짝이는 빛"""
    fan(f, x, y, [(a, r if a % 180 else r * 0.8) for a in (0, 90, 180, 270)], max(1.3, r * 0.24), ramp, r * 0.2)


def streaks(f: Fx, rows: Sequence[tuple[float, float, float, float]], ramp: Sequence[str] = WIND[1:]) -> None:
    """가로로 스치는 바람 결. (시작 x, 끝 x, y, 굵기)"""
    for x0, x1, y, w in rows:
        if x1 - x0 > 3:
            p = dense([(x0, y), (x1, y)])
            f.put(tube(f, p, ws(len(p), spindle(w, 0.75))), ramp, [0, 0.3, 0.55, 0.8])


# ---------- 은 대롱 ----------

def straw(f: Fx, tip: Pt, s: float, fill: float, beads: Sequence[float] = ()) -> None:
    """비스듬히 꽂는 은 대롱. 위 끝의 유리 단지에 fill만큼 석류즙이 찬다. beads는 끝에서 잰 방울의 자리(0~1)"""
    deg = 225
    ln = 25 * s
    end = polar(*tip, ln, deg)
    p = dense([tip, end])
    k = Fx(f.w, f.h)
    # 대롱은 방울이 지나는 자리마다 볼록해진다
    swell = lambda t: sum(np.exp(-(((t - b) / 0.075) ** 2)) for b in beads)  # noqa: E731
    on, u, d, _ = strip(k, p, ws(len(p), lambda t: (0.7 + 2.2 * min(1, t * 5) + 1.0 * swell(t)) * max(s, 0.6)))
    k.fill(on, SILVER[2])
    k.fill(on & (u > 0.2), SILVER[4])  # 끝에서 위로 그어서 u가 큰 쪽이 빛을 받는 왼쪽 위다
    k.fill(on & (u < -0.4), SILVER[1])
    lay(f, k)
    for b in beads:  # 은에 비쳐 보이는 석류즙 방울
        x, y = polar(*tip, ln * b, deg)
        r = np.hypot(f.X - x, f.Y - y)
        f.fill(r < 2.5, JUICE[1])
        f.fill((r < 2.5) & (f.X + f.Y < x + y + 1.2), JUICE[2])
        f.px(x - 0.8, y - 0.8, JUICE[4])
    R = 8.2 * s
    cx, cy = polar(*end, R * 0.86, deg)
    k = Fx(f.w, f.h)
    r = np.hypot(k.X - cx, k.Y - cy)
    rim = (r < R) & (r > R - 1.7)
    k.fill(rim, SILVER[3])
    k.fill(rim & (k.X + k.Y > cx + cy + R * 0.4), SILVER[1])
    if fill > 0:
        level = cy + R * (1 - 2 * fill)
        juice = (r < R - 1) & (k.Y > level)
        k.fill(juice, JUICE[2])
        k.fill(juice & (k.X + k.Y > cx + cy + R * 0.55), JUICE[1])
        k.fill(juice & (k.Y < level + 1.3), JUICE[4])
        k.fill(juice & (np.hypot(k.X - cx + R * 0.2, k.Y - cy - R * 0.1) < R * 0.36), JUICE[3])
    lay(f, k)
    for a in np.linspace(195, 250, 12):
        f.px(*polar(cx, cy, R * 0.62, a), WHITE)
    a = polar(*end, 0.6 * s, deg)  # 목을 조인 금테
    q = dense([(a[0] - 2.8 * s, a[1] + 2.8 * s), (a[0] + 2.8 * s, a[1] - 2.8 * s)])
    k = Fx(f.w, f.h)
    band = tube(k, q, [1.4 * max(s, 0.7)] * len(q)) > 0
    k.fill(band, P["brass"][2])
    k.fill(band & (k.X + k.Y < a[0] + a[1] - 0.6), P["brass"][3])
    lay(f, k)


def redsip() -> list[Fx]:
    n = 11
    fs = frames(56, 56, n)
    # (대롱 끝, 크기, 찬 정도)
    keys = [((31, 31), 1, 0), ((38, 38), 1, 0), ((39, 39), 1, 0.06), ((38, 38), 1, 0.2), ((39, 39), 1, 0.38), ((38, 38), 1, 0.56), ((39, 39), 1, 0.74), ((38, 38), 1, 0.9), ((33, 33), 0.96, 0.96), ((25, 25), 0.76, 0.96), ((17, 17), 0.52, 0.96)]
    for k, f in enumerate(fs):
        tip, s, fill = keys[k]
        if k == 0:  # 내리꽂히는 바람
            for off, ln in ((-9, 14), (9, 14)):
                a = polar(*polar(*tip, off, 135), 3, 225)
                p = dense([polar(*a, ln, 225), a])
                f.put(tube(f, p, ws(len(p), spindle(1.7, 0.7))), WIND[1:], [0, 0.3, 0.55, 0.8])
        if k == 1:
            fan(f, 39, 39, [(a, r) for a, r in ((-60, 13), (-15, 14), (30, 13), (75, 13), (120, 14), (165, 12))], 3.4, FIRE[3:], 3)
        if 2 <= k <= 7:  # 방울이 두 줄로 휘어 들어와 대롱 끝에 모인다. 대롱을 축으로 마주 보게 놓아야 흩어져 보이지 않는다
            line = bez((50, 15), (52, 35), (42, 39), 60)
            for j in range(3):
                i = int(60 * (0.02 + 0.33 * j + 0.11 * (k % 3)))
                (x, y), (x1, y1) = line[i], line[min(i + 2, 59)]
                a = float(np.degrees(np.arctan2(y1 - y, x1 - x)))
                r = 2.6 - 0.8 * i / 60
                drop(f, x, y, r, a, JUICE, INK, 2.1)
                drop(f, y, x, r, 90 - a, JUICE, INK, 2.1)
        beads = [b for b in ((k % 2) * 0.15 + 0.14 + 0.3 * j for j in range(3)) if b < 0.92] if 2 <= k <= 7 else []
        straw(f, tip, s, fill, beads)
        if k == 8:
            drop(f, 39, 42, 3.2, 90, JUICE)
        if k == 9:
            drop(f, 39, 49, 2.8, 90, JUICE, INK, 1.8)
        if k == 10:  # 놓친 방울이 떨어져 납작해졌다
            g = Fx(56, 56)
            for c, rx, ry, dy in ((JUICE[1], 7.0, 2.3, 0), (JUICE[2], 5.4, 1.5, -0.5), (JUICE[4], 2.4, 0.7, -0.8)):
                g.fill(np.hypot((g.X - 39 + (rx < 3) * 1.6) / rx, (g.Y - 51 - dy) / ry) < 1, c)
            lay(f, g)
    return fs


# ---------- 붉은 잔 ----------

def cup(f: Fx, x: float, y: float, s: float, deg: float, glow: bool = False) -> None:
    """굽이 달린 붉은 유리잔. (x, y)는 몸통 한가운데. glow면 통째로 빛이 되었다"""
    u, v = (q / s for q in turn(f, x, y, deg))
    k = Fx(f.w, f.h)
    t = np.clip((v + 6) / 11, 0, 1)
    half = 7.4 * np.sqrt(np.clip(1 - t**2.4, 0, 1)) + 0.4
    bowl = (v >= -6) & (v < 5) & (np.abs(u) < half)
    foot = ((v >= 5) & (v < 7) & (np.abs(u) < 1.6)) | ((v >= 7) & (v < 9) & (np.abs(u) < 4.2))
    mouth = np.hypot(u / 7.6, (v + 6) / 2.3)
    if glow:
        on = bowl | foot | (mouth < 1)
        k.fill(on, ROSY[2])
        k.fill(on & (np.hypot(u, v) < 6.4), ROSY[3])
        k.fill(on & (np.hypot(u, v) < 4), WHITE)
        lay(f, k, ROSY[1])
        return
    lit = -u / 7.4 * 0.75 - v / 9 * 0.3
    shade(k, bowl, lit, [P["red"][0], P["red"][1], P["red"][2], P["red"][3]], [-0.42, 0.05, 0.56])
    k.fill(foot, P["brass"][1])
    k.fill(foot & (u < 0.4), P["brass"][3])
    k.fill(mouth < 1, P["brass"][2])
    k.fill((mouth < 1) & (u + v < -5.4), P["brass"][3])
    k.fill(np.hypot(u / 6.1, (v + 5.8) / 1.25) < 1, P["red"][1])
    k.fill((np.hypot(u / 6.1, (v + 5.8) / 1.25) < 1) & (u < -0.5), P["rose"][2])
    k.fill(bowl & (np.abs(u + 4.4) < 0.75) & (v > -2.4) & (v < 1.6), WHITE)
    lay(f, k)


def wispline(f: Fx, x: float, y: float, h: float, ph: float, w: float = 1.7) -> None:
    """잔에서 스멀스멀 오르는 수상한 자줏빛 김"""
    p = [(x + 2.6 * sin(t * 6 + ph) * (0.3 + t), y - h * t) for t in np.linspace(0, 1, 60)]
    f.put(tube(f, p, ws(60, spindle(w, 0.4))), VAPOR, [0, 0.24, 0.5, 0.75])


def redcups() -> list[Fx]:
    n = 12
    fs = frames(64, 64, n)
    cx, cy = 32, 36
    spots = [(13, 25, -8), (32, 15, 0), (51, 25, 8)]  # 잔이 떠오르는 자리와 기울기
    rise = (30, 20, 10, 3, 0, 0)
    size = (0.55, 0.8, 0.95, 1.05, 1.05, 1.05)
    for k in range(6):
        f = fs[k]
        for i, (x, y, d) in enumerate(spots):
            late = 5 if i == 1 and k < 3 else 0
            px = cx + (x - cx) * (0.7, 0.85, 0.96, 1, 1, 1)[k]
            py = min(y + rise[k] + late, 54) + (k + i) % 2
            if 1 <= k <= 4:
                wispline(f, px + 1, py - 10 * size[k], min(9, py - 13), k * 1.7 + i * 2)
            cup(f, px, py, size[k], d + (k % 2 * 8 - 4), k == 5)
    # 잔 하나가 방울 셋이 되고, 아홉 방울이 고르게 벌어져 몸을 감아 돌며 스며든다
    for k, q in ((6, 0.0), (7, 0.4), (8, 0.72), (9, 1.0)):
        f = fs[k]
        if k >= 8:  # 방울이 닿는 가슴께가 발그레하게 빛난다
            r = (0, 6, 9)[k - 7]
            f.put(tube(f, [(cx, cy)], [r]), ROSY[1:], [0, 0.22, 0.46, 0.7])
        for i, (x, y, _) in enumerate(spots):
            for j in range(3):
                b = -90 + (j - 1) * 120 + (0 if i == 1 else 30 if i == 2 else -30)  # 잔을 떠날 때 벌어지는 쪽
                sx, sy = polar(x, y, 6.5, b)
                a0, r0 = float(np.degrees(np.arctan2(sy - cy, sx - cx))), float(np.hypot(sx - cx, sy - cy))
                goal = -90 + (i - 1) * 40 + (j - 1) * 120
                a = a0 + (((goal - a0 + 180) % 360) - 180) * min(1, q * 2.5) + 120 * q
                r = r0 * (1 - q) + (22 if q < 0.5 else 18 if q < 0.9 else 13) * q
                px, py = polar(cx, cy, r, a)
                drop(f, min(max(px, 9), 54), min(max(py, 9), 54), (3.6, 3.4, 2.9, 2.0)[k - 6], a + 125, [P["red"][1], P["red"][2], P["red"][3], P["rose"][2], P["glow"][0]], P["red"][0], (1.6, 2.6, 3.0, 2.6)[k - 6], 34)
    # 스며든 빛이 몸을 따라 오르고, 마지막까지 남는 것은 자줏빛 김이다
    for k in (10, 11):
        f, t = fs[k], k - 10
        for i, (x, y, h) in enumerate(((20, 44, 20), (33, 36, 24), (45, 45, 19))):
            wispline(f, x, y - t * 9, h - t * 5, k * 1.3 + i * 2, 2.2 - 0.3 * t)
        for x, y, r in ((13, 30, 5), (51, 27, 6), (31, 52, 5)) if t == 0 else ((14, 20, 4), (50, 16, 4)):
            glint(f, x, y, r, ROSY[1:])
    return fs


# ---------- 장부 종이 ----------

def page(f: Fx, x: float, y: float, s: float, deg: float, flat: float, seed: int) -> None:
    """장부에서 뜯긴 큰 종이. 붉은 줄을 친 칸에 먹점이 찍혔다. flat은 기울어 보이는 정도"""
    w, h = 12.5 * s, 16 * s
    u, v = turn(f, x, y, deg)
    wave = np.sin(u / w * 3.4 + seed)
    v = v / max(flat, 0.3) + 2.2 * s * wave
    on = (np.abs(u) < w / 2) & (np.abs(v) < h / 2)
    on &= ~((u > w / 2 - 3 * s) & (v < -h / 2 + 3 * s) & (u - v > w / 2 + h / 2 - 3 * s))  # 접힌 귀
    k = Fx(f.w, f.h)
    k.fill(on, P["paper"][3])
    k.fill(on & (wave > 0.4), P["paper"][2])
    k.fill(on & (wave < -0.3), P["ivory"][3])
    if s > 0.6 and flat > 0.4:
        col = np.floor((u + w / 2 - 1.8) / 4.2)
        inside = on & (np.abs(u) < w / 2 - 1.6) & (np.abs(v) < h / 2 - 1.8)
        gap = (u + w / 2 - 1.8) % 4.2
        k.fill(inside & (gap < 1), P["rose"][1])
        k.fill(inside & (gap > 2) & (gap < 3.2) & (((v + col * 1.7 + 40) % 4.4) < 2.4) & (v < h / 2 - 3.4 - (col * 3 + seed) % 5), P["hair"][1])
    lay(f, k)


def tome(f: Fx, x: float, y: float, deg: float) -> None:
    """옆구리에 끼던 두꺼운 장부. 남색 표지에 붉은 실로 맸다"""
    u, v = turn(f, x, y, deg)
    k = Fx(f.w, f.h)
    k.fill((np.abs(u) < 12) & (np.abs(v) < 7), P["paper"][3])
    k.fill((np.abs(u) < 12) & (np.abs(v) < 7) & (np.floor(v + 20) % 2 == 0), P["paper"][1])
    for side in (-1, 1):
        lid = (np.abs(u) < 13.5) & (side * v > 4.4) & (side * v < 8)
        k.fill(lid, P["blue"][1 if side < 0 else 0])
        k.fill(lid & (v < -6.6), P["blue"][3])
    back = (u < -9.5) & (u > -13.5) & (np.abs(v) < 8)
    k.fill(back, P["blue"][1])
    k.fill(back & (np.floor(v + 20) % 4 == 0), P["red"][2])
    lay(f, k)


def lid(f: Fx, x: float, y: float, deg: float, s: float, flat: float) -> None:
    """떨어져 나간 표지"""
    u, v = turn(f, x, y, deg)
    v = v / flat
    k = Fx(f.w, f.h)
    on = (np.abs(u) < 8 * s) & (np.abs(v) < 10 * s)
    k.fill(on, P["blue"][1])
    k.fill(on & (u + v < -4 * s), P["blue"][2])
    k.fill(on & (np.abs(u - 2.6 * s) < 2 * s) & (np.abs(v + 2.5 * s) < 4.6 * s), P["paper"][3])
    k.fill(on & (u < -6 * s) & (np.floor(v + 20) % 4 < 1.4), P["red"][2])
    lay(f, k)


def paperfall() -> list[Fx]:
    n = 12
    fs = frames(88, 72, n)
    cx, gy = 44, 58
    tome(fs[0], 40, 24, -28)
    for x, y in ((31, 8), (47, 5), (56, 10)):
        p = dense([(x, y - 3), (x, y + 6)])
        fs[0].put(tube(fs[0], p, ws(len(p), spindle(1.5, 0.7))), WIND[1:], [0, 0.3, 0.55, 0.8])
    fan(fs[1], cx, gy, [(a, r) for a, r in ((-170, 27), (-145, 25), (-118, 27), (-90, 31), (-62, 27), (-35, 25), (-10, 27))], 5, FIRE[3:], 0, 0.4)
    tome(fs[1], cx, gy, 4)
    # (튀는 각도, 닿는 거리, 크기, 처음 기울기, 도는 속도)
    sheets = [(-158, 38, 1.0, -30, -26), (-132, 45, 0.95, 40, 30), (-108, 41, 1.05, -12, -22), (-83, 49, 0.95, 20, 34), (-58, 43, 1.05, 60, -28), (-35, 45, 1.0, -40, 24), (-14, 36, 0.95, 15, 30), (-97, 20, 1.0, 80, 26), (-62, 19, 0.9, -60, -30)]
    for k in range(2, n):
        f = fs[k]
        t = k - 1
        for j, (x, vx) in enumerate(((36, -1), (52, 1))):  # 두 표지는 양옆으로 넘어져 미끄러진다
            if k < 9:
                go = 1 - 0.55**t
                lid(f, cx + vx * (8 + 22 * go), gy + 2 - (9, 11, 7, 2, 1, 1, 1)[t - 1] * 1.0, vx * (20 + 55 * go), 0.95 - 0.09 * max(0, k - 5), 0.9 - 0.42 * go)
        for i, (a, r, s, d, sp) in enumerate(sheets):
            go = 1 - 0.5 ** (t * 0.95)
            x, y = polar(cx, gy - 6, r * go, a)
            down = max(0, t - 2.5)
            x += (x - cx) * 0.035 * down + 3.4 * sin(t * 1.1 + i * 2) * min(1, t / 3)
            y += 0.42 * down**1.75
            last = 9 + (i * 5 % 9) // 3  # 저마다 다른 때에 멀어진다. 한꺼번에 작아지면 부스러기만 남는다
            if k > last:
                continue
            q = s * (1, 1, 0.84, 0.62)[max(0, k - last + 3)]
            face = 0.42 + 0.58 * abs(cos(t * 0.8 + i * 1.3))
            m = 9.4 * q + 2
            page(f, min(max(x, m), 86 - m), min(max(y, m), 70 - m), q, d + sp * t * 0.62, face, i)
    # 튀는 엽전: (옆 빠르기, 위 빠르기, 크기)
    for i, (vx, vy, r) in enumerate(((-6.4, -9.5, 4.6), (-3.0, -12.5, 4.2), (1.2, -10.5, 4.6), (4.2, -12.0, 4.4), (7.0, -8.6, 4.2))):
        for k in range(2, n - 1):
            t = k - 1
            x, y = cx + vx * t * 0.92, gy - 2 + vy * t + 1.95 * t * t
            if y > gy + 5:  # 바닥에서 한 번 더 튄다
                y = gy + 5 - abs(sin(t * 1.25 + i)) * 7 * max(0, 1 - (k - 6) * 0.22)
            q = r * (1 if k < 9 else 0.75)
            coin(fs[k], min(max(x, 7), 80), max(y, 7), q, cos(t * 1.15 + i), i * 20)
    return fs


# ---------- 엿 ----------

def taffy_mass(f: Fx, blobs: Sequence[tuple[float, float, float]], bands: Sequence[tuple[Sequence[Pt], Callable[[float], float]]]) -> None:
    """한 덩이로 이어진 엿. 늘어난 가닥에는 켜켜이 접은 결이 길게 흐른다"""
    k = Fx(f.w, f.h)
    ooze(k, blobs, [], TAFFY[:4], None, None)
    for p, wid in bands:
        on, u, _, lit = strip(k, p, ws(len(p), wid))
        shade(k, on, lit, TAFFY[:4], [-0.2, 0.12, 0.62])
        k.fill(on & (np.abs(u - 0.32) < 0.13), TAFFY[1])
        k.fill(on & (np.abs(u + 0.34) < 0.15), WHITE)
    lay(f, k)
    for x, y, r in blobs:
        if r > 3:
            for a in np.linspace(-165, -105, 12):
                f.px(*polar(x, y, r * 0.52, a, 0.85), WHITE)


def taffy() -> list[Fx]:
    n = 11
    fs = frames(64, 48, n)
    bx, by = 41, 21
    neck = lambda w0, w1, wm: (lambda t: wm + (w0 - wm) * max(0, 1 - t * 3.2) ** 1.6 + (w1 - wm) * max(0, 1 - (1 - t) * 3.2) ** 1.6)  # noqa: E731
    stuck = [(bx, by, 7.6), (bx + 5, by + 6, 5.4), (bx + 6, by - 6, 4.8), (bx - 2, by + 8, 4.6), (bx - 1, by - 7, 4.2)]
    # 날아오는 덩이
    for k, (x, y) in enumerate(((13, 18), (27, 16))):
        streaks(fs[k], [(max(3, x - 20), x - 6, y - 8, 1.6), (max(3, x - 16), x - 5, y + 9, 1.6)])
        taffy_mass(fs[k], [(x, y, 6.6), (x + 4, y + 1, 5.6)], [(bez((x, y), (x - 7, y - 1), (max(4, x - 15), y + 2)), lambda t: 4.4 * (1 - t) + 1)])
    f = fs[2]
    fan(f, bx, by, [(a, r) for a, r in ((-80, 17), (-40, 18), (0, 16), (40, 18), (82, 22), (122, 21), (-122, 18))], 4.0, FIRE[3:], 0, 0.45)
    taffy_mass(f, [(bx, by, 8), (bx + 6, by + 6, 4), (bx + 7, by - 5, 4), (bx - 2, by + 9, 4), (bx - 3, by - 8, 3.6), (bx - 8, by, 5)], [])
    # 잡아당기는 쪽의 자리: (x, y, 크기, 가운데 굵기, 처짐)
    pull = [(24, 21, 6.2, 5.0, 1), (16, 22, 5.8, 3.5, 4), (10, 22, 5.4, 2.5, 8), (7, 21, 5.0, 1.9, 12)]
    for j, (x, y, r, wm, sag) in enumerate(pull):
        f = fs[3 + j]
        mid = (x + bx) / 2
        side = [(bez((x, y - 1), (mid, y + sag * 1.9 - 2), (bx, by)), neck(r * 0.8, 6.4, wm))]
        side += [(bez((x + 1, y - 3), (mid, y - 7 + sag * 0.6), (bx - 1, by - 7)), neck(2.4, 3.6, max(1.1, wm * 0.5))),
                 (bez((x + 1, y + 3), (mid - 2, y + 8 + sag * 2.1), (bx - 2, by + 9)), neck(2.4, 3.6, max(1.0, wm * 0.44)))]
        hang = [(mid + 2, y + sag * 1.1 + 5.6 + j, 1.9)] if j >= 2 else []
        taffy_mass(f, [(x, y, r), (x - 1, y + 3, r * 0.6), *stuck, *hang], side)
    # 당기던 끝을 놓쳐 가닥이 출렁 되감기고, 덩이째 처져 흘러내려 바닥에 퍼진다.
    # 가닥 끝은 둥글게 맺는다. 뾰족하면 발톱, 아래로 길게 하나만 늘이면 코끼리 코로 보인다
    whip = {7: (21, 1.0, [((bx - 3, 16), (27, 6), (17, 13), 2.7), ((bx - 4, 25), (27, 25), (23, 36), 2.5)], [(37, 34), (45, 36)]),
            8: (27, 0.9, [((bx - 3, 24), (33, 17), (28, 24), 2.6)], [(33, 38), (39, 43), (45, 40), (50, 36)])}
    for k, (cy, q, ends, drips) in whip.items():
        blobs = [(x, cy + (y - by) * (0.95 if k == 7 else 0.7), r * q) for x, y, r in stuck]
        bands = []
        for a, m, b, r in ends:
            bands.append((bez(a, m, b), lambda t_: 1.5 + 2.4 * max(0, 1 - t_ * 1.8) ** 1.4))
            blobs.append((*b, r))
        for x, y in drips:
            bands.append((dense([(x + (bx + 1 - x) * 0.2, cy + 3), (x, y)]), lambda t_: 1.5 + 1.8 * (1 - t_) ** 2))
            blobs.append((x, y, 2.2))
        taffy_mass(fs[k], blobs, bands)
    for k, puddle in ((9, [(24, 42.4, 1.7), (30, 41.4, 2.9), (37, 39, 5.0), (45, 40, 4.2), (52, 41.8, 2.4), (57, 42.6, 1.5)]), (10, [(31, 42.8, 1.7), (34, 42.4, 2.2), (38, 42, 2.7), (42, 42, 2.7), (46, 42.6, 2.0), (52, 42.8, 1.5)])):
        taffy_mass(fs[k], puddle, [])
    return fs


# ---------- 깃발 ----------

def pennant(f: Fx, x: float, y: float, ph: float, ghost: int = 0, s: float = 1.0) -> None:
    """앞으로 기운 깃대에 매달려 뒤로 나부끼는 삼각 깃발. (x, y)는 깃대의 위 끝. ghost는 몇 번째 잔상인지"""
    k = Fx(f.w, f.h)
    ln, hi = 28 * s, 17 * s
    lean = 0.34
    hoist = x - (k.Y - y) * lean
    t = (hoist - k.X) / ln
    tc = np.clip(t, 0, 1)
    mid = y + 1.5 + hi / 2 + 3.0 * np.sin(tc * 6.2 - ph) * tc - 1.5 * tc
    half = hi / 2 * (1 - tc) ** 0.86 + 0.4
    cloth = (t >= 0) & (t <= 1) & (np.abs(k.Y - mid) < half)
    fold = np.cos(tc * 6.2 - ph)
    jag = half - 2.0 + 1.0 * (np.floor(k.X / 2) % 2)  # 톱니 술
    fringe = cloth & (np.abs(k.Y - mid) > jag)
    if ghost in (0, 3):  # 3은 바람 결로 찢겨 사라지는 앞 깃발
        k.fill(cloth, P["red"][2])
        k.fill(cloth & (fold > 0.5), P["red"][3])
        k.fill(cloth & (fold < -0.45), P["red"][1])
        k.fill(fringe, P["brass"][3])
        k.fill(fringe & (k.Y > mid), P["brass"][2])
        disc = np.hypot(hoist - k.X - 8.5 * s, k.Y - mid)
        k.fill(cloth & (disc < 3.6 * s), P["brass"][3])
        k.fill(cloth & (disc < 1.8 * s), P["red"][1])
        if ghost == 3:
            k.cut(n2(1503, k.X / 15, k.Y / 1.5) < 0.42)
            k.clean(6)
            over(f, k)
            return
        pole = dense([(x + 0.6, y - 3), (x - 30 * s * lean, y + 30 * s)])
        on, u, _, _ = strip(k, pole, [1.35] * len(pole))
        k.fill(on, P["dirt"][3])
        k.fill(on & (u > 0.1), P["dirt"][5])
        tip = np.hypot(k.X - x - 1, k.Y - y + 3)
        k.fill(tip < 2.3, P["brass"][3])
        lay(f, k)
        return
    # 잔상은 깃대까지 통째로 남겨야 깃발 셋으로 읽힌다. 뒤로 갈수록 밝아지고 바람 결로 더 갈라진다
    tone = ((P["red"][1], P["rose"][1], P["rose"][2]), (P["rose"][1], P["rose"][2], P["glow"][0]))[ghost - 1]
    pole = dense([(x + 0.6, y - 3), (x - 30 * s * lean, y + 30 * s)])
    k.fill(tube(k, pole, [1.35 if ghost == 1 else 1.1] * len(pole)) > 0, tone[1])
    k.fill(cloth, tone[1])
    k.fill(cloth & (fold > 0.3), tone[2])
    k.fill(cloth & (np.abs(k.Y - mid) > half - 1.4), tone[2])
    k.cut(n2(1500 + ghost, (k.X + ph * 3) / 13, k.Y / 1.5) < (0.14 if ghost == 1 else 0.3))
    k.clean(6)
    lay(f, k, tone[0] if ghost == 1 else None)


def outrun() -> list[Fx]:
    n = 10
    fs = frames(88, 40, n)
    # 프레임마다 (깃대의 x, 잔상 번호)
    runs = {0: [(34, 0)], 1: [(34, 1), (58, 0)], 2: [(34, 2), (58, 1), (82, 0)], 3: [(35, 2), (59, 1), (83, 0)], 4: [(37, 2), (60, 1), (83, 0)], 5: [(44, 2), (64, 1), (84, 3)], 6: [(60, 2), (82, 1)], 7: [(82, 2)]}
    wind = {0: [(3, 16, 9, 1.5), (3, 20, 29, 1.7)], 1: [(4, 34, 6, 1.8), (3, 26, 30, 2.0), (12, 40, 35, 1.5)], 2: [(4, 52, 5, 1.9), (3, 42, 30, 2.3), (22, 62, 35, 1.8)],
            3: [(8, 64, 4, 1.8), (4, 58, 30, 2.4), (30, 72, 35, 2.0)], 4: [(20, 72, 4, 1.8), (10, 66, 30, 2.2), (38, 80, 35, 1.9)], 5: [(34, 80, 5, 1.8), (22, 74, 29, 2.1), (46, 84, 35, 1.8)],
            6: [(48, 84, 6, 1.6), (34, 78, 28, 1.9), (56, 84, 34, 1.6)], 7: [(58, 84, 8, 1.5), (46, 82, 27, 1.7), (62, 84, 33, 1.4)], 8: [(56, 84, 13, 1.7), (62, 85, 21, 1.8), (66, 84, 29, 1.4)], 9: [(70, 85, 15, 1.4), (74, 85, 23, 1.4)]}
    for k, f in enumerate(fs):
        streaks(f, wind[k], WIND[1:] if k < 8 else [P["rose"][1], P["rose"][2], P["glow"][0], WHITE])
        for x, g in runs.get(k, ()):
            pennant(f, x, 6, k * 2.1 + g * 1.4, g)
    return fs


# ---------- 악어 턱 ----------

UPPER = [(-2, -8), (3, -14), (10, -15), (17, -12), (30, -9), (43, -8), (48, -12), (55, -13), (61, -9), (62, -3), (59, 1), (46, -1), (34, 1), (20, -1), (8, 2), (-2, 3)]
LOWER = [(-2, -3), (8, -1), (22, 2), (36, 0), (48, 2), (58, 0), (60, 4), (56, 8), (42, 9), (22, 11), (8, 11), (-2, 7)]
TEETH_UP = [(10, 5, 5), (17, 4.6, 7), (24, 4.6, 6), (32, 5, 8), (39, 4.4, 5.5), (46, 5, 7), (53, 5.4, 9), (58.5, 3.6, 5)]
TEETH_DOWN = [(13, 4.4, 5), (20.5, 4.6, 7), (28, 4.6, 6), (35.5, 4.4, 7), (42.5, 4.4, 6), (49.5, 4.6, 8), (55.5, 3.8, 6)]


def jaw(f: Fx, hx: float, hy: float, deg: float, s: float, top: bool) -> None:
    """악어 턱 한 짝. (hx, hy)는 턱관절, deg는 벌어진 각도"""
    at = lambda ps: spin([(hx + x * s, hy + y * s) for x, y in ps], (hx, hy), deg)  # noqa: E731
    k = Fx(f.w, f.h)
    for x, w, h in (TEETH_UP if top else TEETH_DOWN):  # 이는 잇몸 뒤에서 나온다
        y0, y1 = (-2, h) if top else (3, -h)
        tooth = shape(k, at([(x - w / 2, y0), (x + w / 2, y0), (x + 0.4, y1)]))
        k.fill(tooth, P["ivory"][3])
        k.fill(tooth & shape(k, at([(x + 0.6, y0), (x + w / 2, y0), (x + 0.4, y1)])), P["ivory"][1])
    skin = shape(k, at(UPPER if top else LOWER))
    u, v = turn(k, hx, hy, deg)
    u, v = u / s, v / s
    if top:
        scale = 0.18 * np.cos(u * 1.25) * np.cos((v + 5) * 1.35)
        shade(k, skin, -(v + 6) / 7 + scale - 0.1, HIDE, [-0.72, -0.28, 0.32, 0.86])
        gum = skin & (v > -3.2 + 1.2 * np.cos(u * 0.5))
        k.fill(gum & (v > -1.8 + np.cos(u * 0.5)), P["red"][1])
        k.fill(gum & (v > -1.8 + np.cos(u * 0.5)) & (np.floor(u / 3) % 2 == 0), P["red"][2])
        nose = np.hypot((u - 54.5) / 2.2, (v + 9) / 1.3) < 1
        k.fill(skin & nose, INK)
        for i in range(7):  # 콧등의 울퉁불퉁한 비늘
            bx, by = 7 + i * 5.6, (-14.6, -13.4, -11.6, -10.4, -9.4, -8.8, -8.4)[i]
            q = shape(k, at([(bx - 2.6, by + 1.4), (bx + 2.6, by + 1.4), (bx - 0.6, by - 2.6)]))
            k.fill(q, HIDE[3])
            k.fill(q & (u < bx - 0.6), HIDE[4])
    else:
        shade(k, skin, -(v - 5) / 6, BELLY, [-0.6, 0.0, 0.5])
        side = skin & (v < 5.4 - u * 0.02 + 0.8 * np.sin(u * 0.9))
        shade(k, side, -(v - 3) / 4, [HIDE[1], HIDE[2], HIDE[3]], [-0.3, 0.4])
        k.fill(skin & (v < 1.6 + np.cos(u * 0.45)), P["red"][1])
        k.fill(skin & (v < 1.6 + np.cos(u * 0.45)) & (np.floor(u / 3) % 2 == 0), P["red"][2])
    lay(f, k)


def chomp() -> list[Fx]:
    n = 11
    fs = frames(80, 72, n)
    hy = 40
    # (관절 x, 위로 벌린 각도, 아래로 벌린 각도, 크기)
    keys = [(7, 12, 9, 0.66), (8, 23, 18, 1.0), (10, 25, 20, 1.04), (10, 14, 11, 1.04), (11, 0, 0, 1.06), (9, 1, 1, 1.06), (11, 0, 0, 1.06), (9, 10, 8, 1.04), (8, 20, 16, 0.92), (7, 18, 14, 0.66), (6, 12, 9, 0.42)]
    for k, f in enumerate(fs):
        hx, up, dn, s = keys[k]
        if k == 4:  # 딱 하고 다물 때 위아래로 터지는 힘
            fan(f, 42, hy, [(a, r) for a, r in ((-128, 31), (-102, 34), (-76, 34), (-50, 32), (50, 28), (76, 29), (102, 29), (128, 27))], 5.2, FIRE[2:], 0, 0.45)
        jaw(f, hx, hy + 2 * s, dn, s, False)
        jaw(f, hx, hy - 2 * s, -up, s, True)
        if k in (5, 6):  # 이 사이로 튀는 물방울
            t = k - 5
            for a, r in ((-125, 19), (-92, 23), (-58, 22), (58, 20), (92, 21), (122, 19)):
                x, y = polar(44, hy, r + 5 * t, a)
                drop(f, x, y + 2 * t, 2.8 - 0.4 * t, a, WATER[1:], P["water"][0], 2.4)
        if k in (7, 8, 9):  # 벌어지는 턱에서 떨어지는 물
            t = k - 7
            for x, y in ((28, 44), (42, 40), (55, 45)):
                yy = y + 8 * t + t * t
                if yy < 67 and t < 2 + (x == 42):
                    drop(f, x, yy, 2.5, 90, WATER[1:], P["water"][0], 2.2)
    return fs


# ---------- 칫솔질 ----------

def toothbrush(f: Fx, x: float, y: float, deg: float, s: float = 1.0) -> None:
    """큰 칫솔. (x, y)는 솔의 한가운데, 자루는 deg 쪽으로 뻗는다. 솔은 아래를 본다"""
    u, v = (q / s for q in turn(f, x, y, deg))
    k = Fx(f.w, f.h)
    hair = (np.abs(u) < 7.5) & (v > -1.5) & (v < 5.5 + (np.floor(u / 2 + 20) % 2))
    k.fill(hair, WHITE)
    k.fill(hair & (np.floor(u / 2 + 20) % 2 == 0), P["steel"][3])
    k.fill(hair & (np.abs(u) < 2), P["blue"][3])
    neck = 1.6 + 1.0 * np.clip((u - 14) / 8, 0, 1)
    wood = ((np.abs(u) < 9.2) & (v > -5) & (v <= -1.2)) | ((u >= 8) & (u < 32) & (np.abs(v + 3.2) < neck))
    k.fill(wood, P["red"][2])
    k.fill(wood & (v < -3.6), P["red"][3])
    k.fill(wood & (v > -2.1), P["red"][1])
    k.fill(wood & (u > 28.5), P["brass"][3])
    lay(f, k)


def bubble(f: Fx, x: float, y: float, r: float) -> None:
    """속이 비치는 비눗방울"""
    d = np.hypot(f.X - x, f.Y - y)
    ring_ = (d < r + 0.4) & (d > r - 0.9)
    f.fill(ring_, P["foxfire"][3])
    f.fill(ring_ & (f.X + f.Y > x + y + r * 0.3), P["water"][3])
    f.fill((d < r - 1.2) & (d > r - 2.4) & (f.X - x < -r * 0.15) & (f.Y - y < -r * 0.15), WHITE)


def pop(f: Fx, x: float, y: float, r: float) -> None:
    """방울이 터진 자리"""
    fan(f, x, y, [(a + 20, r) for a in range(0, 360, 60)], 1.7, [P["water"][3], P["foxfire"][3], WHITE], 0, 0.62)


def scrub() -> list[Fx]:
    n = 11
    fs = frames(56, 56, n)
    # 솔의 자리. 좌우로 문지른다
    brush_at = [(14, 27, 1), (22, 33, 1), (34, 30, 1), (21, 34, 1), (33, 31, 1), (21, 32, 1), (32, 27, 0.92), (31, 17, 0.7)]
    # 거품 덩이: (x, y, 반지름, 나오는 프레임)
    heap = [(20, 40, 5.0, 1), (28, 42, 6.2, 1), (13, 36, 4.6, 2), (36, 40, 6.0, 2), (43, 34, 5.0, 2), (25, 47, 5.0, 3), (35, 47, 5.2, 3), (11, 43, 4.0, 3), (45, 42, 4.6, 4), (17, 48, 4.4, 4), (44, 26, 3.8, 4), (10, 28, 3.6, 5), (43, 48, 3.6, 5)]
    for k, f in enumerate(fs):
        g = 0.0 if k < 7 else (0.16, 0.42, 0.66, 0.85)[k - 7]
        ps = []
        for i, (x, y, r, born) in enumerate(heap):
            if k < born:
                continue
            q = r * min(1, 0.6 + 0.25 * (k - born)) * (1 + 0.07 * sin(k * 2.1 + i * 1.7))
            if k >= 7:
                q *= 1 - g - 0.12 * (i % 3)
                x, y = x + (x - 28) * g * 0.25, y + 2.2 * (k - 6) * 0.4
            if q > 1.5:
                ps.append((min(max(x, q * 1.4 + 1), 54 - q * 1.4), min(y, 53 - q * 1.2), q))
        if k < len(brush_at) and k >= 6:
            toothbrush(f, brush_at[k][0], brush_at[k][1], -38, brush_at[k][2] * 0.82)
        if ps:
            puff(f, sorted(ps, key=lambda p: p[1]), FOAM, 1601, 1.5)
        if k < 6:
            x, y, s = brush_at[k]
            toothbrush(f, x, y, -38, 0.82 * s)
            if k:  # 솔 앞에 묻은 거품과 문지른 자취
                puff(f, [(x + dx, y + 6 + dy, r) for dx, dy, r in ((-5, -1, 3.0), (0, 2, 3.8), (6, 1, 3.2))], FOAM, 1602, 1)
                side = 1 if k % 2 else -1
                for r, w in ((13, 1.8), (17, 1.5)):
                    c = x + side * 1
                    p = [polar(c, y + 2, r, a, 0.8) for a in (np.linspace(-32, 32, 40) if side > 0 else np.linspace(148, 212, 40))]
                    if all(3 < q[0] < 53 for q in p):
                        f.put(tube(f, p, ws(40, spindle(w, 0.5))), WIND[1:], [0, 0.3, 0.55, 0.8])
    # 떠오르는 비눗방울: (x, y, 나오는 프레임, 빠르기, 반지름, 터지는 프레임)
    for i, (x, y, born, up, r, end) in enumerate(((44, 30, 2, 3.6, 4.0, 7), (10, 30, 3, 3.4, 4.6, 9), (47, 38, 5, 4.4, 5.0, 10), (30, 34, 6, 4.8, 4.2, 9), (18, 42, 6, 4.0, 3.6, 11), (38, 44, 7, 5.2, 3.8, 11))):
        for k in range(born, min(n, end + 1)):
            t = k - born
            px, py = x + 1.8 * sin(t * 1.3 + i), max(y - up * t, 7)
            (pop if k == end else bubble)(fs[k], px, py, r + 2 if k == end else min(r, 2.2 + t))
    for k, spots in {3: [(48, 20, 5)], 5: [(13, 18, 6)], 6: [(41, 15, 8), (13, 46, 5)], 7: [(16, 29, 9)], 8: [(36, 33, 9), (12, 15, 5)], 9: [(24, 24, 7), (44, 40, 5)], 10: [(33, 30, 5)]}.items():
        for x, y, r in spots:
            glint(fs[k], x, y, r)
    return fs


# ---------- 하품 ----------

def steam_ring(f: Fx, x: float, y: float, rx: float, ry: float, r: float, ph: float, gone: float = 0) -> None:
    """입에서 나온 동그란 김. 부드러운 다섯 자락이 꼬리를 물고 돌다가 저마다 가늘어진다. 잔 뭉치를 꿰면 뼈나 튀밥으로 보인다"""
    if ry < 11 and not gone:  # 작을 때 자락을 나누면 꽃으로 보인다
        r = min(r, rx * 0.6) if rx > 3 else r  # 구멍이 트이게
        shake_ring(f, x, y, rx, ry, lambda a: r * (1 + 0.16 * sin(radians(a * 2 + ph * 3))), STEAM[:3], [0, 0.3, 0.56])
        return
    v = np.full(f.X.shape, -9.0)
    half = 50 * (1 - gone)
    for i in range(5):
        b = i * 72 + ph
        ts = np.linspace(-1, 1, 60)
        # 꼬리 쪽이 바깥으로 비껴 나가 자락이 겹친다
        pts = [(x + (rx + 2.6 * t * r / 3.6) * cos(radians(b + half * t)), y + (ry + 2.6 * t * r / 3.6) * sin(radians(b + half * t))) for t in ts]
        v = np.maximum(v, tube(f, pts, [r * (1 - gone * 0.45) * 1.12 * ((t + 1) / 1.45 if t < 0.45 else max(0.0, 1 - ((t - 0.45) / 0.55) ** 2) ** 0.5) ** 0.75 for t in ts]))
    f.put(v, STEAM[:3], [0, 0.3, 0.56])


def doze(f: Fx, x: float, y: float, r: float) -> None:
    """눈을 감고 조는 방울"""
    x, y, r = round(x), round(y), int(r) + 0.5  # 자리와 반지름이 어중간하면 감은 눈과 동그란 윤곽이 프레임마다 달라진다
    d = np.hypot(f.X - x, f.Y - y)
    k = Fx(f.w, f.h)
    k.fill(d < r, SLEEP[2])
    k.fill((d < r) & (np.hypot(f.X - x + r * 0.24, f.Y - y + r * 0.28) < r * 0.74), SLEEP[3])
    k.fill((d < r) & (np.hypot(f.X - x + r * 0.2, f.Y - y + r * 0.24) > r * 1.02), SLEEP[1])
    lay(f, k, SLEEP[0])
    if r > 5:
        for side in (-1, 1):
            ex = x + side * round(r * 0.42) + 0.5
            for dx, dy in ((-1.5, -0.4), (-0.5, 0.5), (0.5, 0.5), (1.5, -0.4)):
                f.px(ex + dx, y + 0.6 + dy, P["blue"][0])
        f.px(x, y + r * 0.52, P["blue"][0])
    for a in (205, 222, 239):
        f.px(*polar(x, y, r * 0.66, a), WHITE)


def yawn() -> list[Fx]:
    n = 12
    fs = frames(80, 64, n)
    cy = 34
    # 김 고리 둘. 프레임마다 (x, 가로 반지름, 세로 반지름, 굵기)
    path = [(10, 1.4, 1.8, 3.2), (18, 6, 7.5, 3.4), (27, 12, 14.5, 3.6), (35, 17, 20, 3.8), (41, 20.5, 23, 3.8), (45, 22, 23, 3.7), (47, 23, 23, 3.5), (48, 24, 23, 3.0)]
    for k, f in enumerate(fs):
        for born in (0, 3):
            t = k - born
            if 0 <= t < len(path):
                x, rx, ry, r = path[t]
                if born:
                    ry, rx = ry * 0.62, rx * 0.62  # 뒤따르는 고리는 앞 고리 안에 든다
                gone = {5: 0.2, 6: 0.42, 7: 0.68}.get(t, 0)
                steam_ring(f, x, cy, rx, ry, r * (0.8 if born else 1), 20 + t * 14, gone)
        if 1 <= k <= 3:  # 뒤따라 새어 나오는 입김
            puff(f, [(6 + (k - 1) * 2, cy + 1, 2.6), (10 + (k - 1) * 3, cy - 2, 2.0)][: 3 - k // 2], STEAM, 1704, 1)
    # 졸음 방울: (x, y, 나오는 프레임, 옆 빠르기, 위 빠르기, 반지름, 터지는 프레임). 첫 방울은 얼굴을 가리지 않게 왼쪽 위로 비켜 오른다
    for i, (x, y, born, vx, up, r, end) in enumerate(((36, 55, 2, -2.0, 4.8, 7.0, 10), (57, 50, 4, 0, 3.4, 6.2, 11), (17, 53, 5, -0.6, 2.0, 5.6, 12))):
        for k in range(born, min(n, end + 1)):
            t = k - born
            px, py = x + vx * t + 2.4 * sin(t * 0.9 + i), max(y - up * t, 11)
            if k == end:
                pop(fs[k], px, py, r + 2)
            else:
                doze(fs[k], px, py, min(r, 2.4 + 1.8 * t) * (1 if k < 11 else 0.8))
    return fs


# ---------- 펄 ----------

def mudslap() -> list[Fx]:
    n = 11
    fs = frames(72, 56, n)
    gy = 51
    # 낮게 날아드는 펄 한 삽. 물결처럼 휜 판으로 온다
    for k, (x, y) in enumerate(((14, 40), (27, 31))):
        f = fs[k]
        ooze(f, [(x, y, 6.4), (x + 5, y - 4, 5.4), (x - 5, y + 4, 4.4), (x + 8, y - 9, 3.4)], [((x + 5, y - 4), (x + 8, y - 9), 4, 2.4), ((x, y), (x - 9, y + 7), 4, 1.4)], SILT, P["ivory"][3])
        for dx, dy, r in ((-2, -10, 2.0), (12, 3, 1.8)):
            drop(f, x + dx, y + dy, r, -35, SILT[1:], INK, 2.0)
    # 부딪혀 위와 앞으로 치솟는 자락: (뿌리 x, 뿌리 y, 끝 x, 끝 y, 뿌리 굵기, 끝 방울)
    # 굵기와 간격이 고르면 손바닥으로 보인다. 넓은 혀 둘에 가는 줄기를 섞고 오른쪽 위로 몰아 준다
    arms = [(28, 28, 13, 22, 4.6, 1.5), (31, 25, 24, 13, 6.0, 1.2), (40, 25, 44, 5, 3.4, 2.4), (44, 24, 55, 12, 7.4, 2.0), (46, 26, 65, 9, 3.0, 2.6), (47, 31, 66, 25, 5.8, 1.4), (44, 36, 61, 38, 3.4, 2.0), (30, 35, 17, 40, 3.8, 1.5)]
    core = [(37, 30, 8.6), (29, 31, 6.2), (46, 29, 7.4), (34, 36, 6.0), (43, 36, 5.6)]
    for k, (q, sl) in {2: (0.5, 0), 3: (0.94, 0), 4: (1.0, 2), 5: (0.7, 6)}.items():
        f = fs[k]
        if k == 2:
            fan(f, 38, 29, [(a, r) for a, r in ((-150, 24), (-112, 25), (-75, 25), (-38, 27), (0, 27), (38, 24))], 4.6, FIRE[3:], 0, 0.5)
        blobs = [(x, y + sl, r * (1 if k < 5 else 0.86)) for x, y, r in core]
        necks = []
        for i, (ax, ay, bx, by, w, e) in enumerate(arms):
            if k == 5 and w < 3.6:
                continue
            tip = (ax + (bx - ax) * q, ay + (by - ay) * q + sl * 2.0)
            necks.append(((ax, ay + sl), tip, w * (0.9 if k < 5 else 0.7), 0.9))
            blobs.append((*tip, e))
        if k >= 4:  # 무거운 자락이 처지기 시작한다
            for x, ln, w in ((25, 5, 2.2), (33, 12, 3.0), (41, 7, 2.2), (49, 10, 2.6)):
                y1 = 35 + sl + ln * (0.5 if k == 4 else 0.86)
                necks.append(((x, 32 + sl), (x, y1), w * 1.3, w * 0.7))
                blobs.append((x, y1, w * 1.1))
        ooze(f, blobs, necks, SILT, None)
        for a, r0, r1, c in ((-152, 5, 13, SILT[3]), (-78, 6, 15, SILT[4]), (-34, 5, 17, SILT[3]), (-8, 7, 16, SILT[1]), (-118, 6, 13, SILT[1]), (60, 3, 9, SILT[1])):  # 튀어 나간 쪽으로 쓸린 결
            p = dense([polar(37, 30 + sl, r0, a), polar(37, 30 + sl, r1 * (0.8 if k == 2 else 1), a)])
            on = (tube(f, p, ws(len(p), spindle(1.2, 0.4))) > 0) & (f.a[..., 3] > 0)
            f.fill(on, c)
        for x, y in ((30, 25), (31, 24), (32, 24), (44, 22), (45, 21), (46, 21)):
            f.px(x, y + sl, WHITE)
        if k in (3, 4):  # 떨어져 나간 덩이
            t = k - 3
            for x, y, a, r in ((29, 6, -110, 2.4), (57, 5, -60, 1.9), (67, 17, -15, 2.3), (66, 32, 10, 1.8), (8, 15, 200, 2.1)):
                x, y = polar(x, y + 2 * t, 2 * t, a)
                drop(f, min(max(x, 5), 66), max(y, 5), r, a, SILT[1:], INK, 1.8)
    # 펄 자락이 흘러내려 바닥에 두툼하게 쌓인다: (위 끝, 아래 끝, 자락 굵기, 쌓인 폭, 쌓인 높이)
    slump = {6: (28, 47, 1.0, 9, 2.6), 7: (36, 50, 0.72, 20, 4.4), 8: (99, 0, 0, 25, 5.4), 9: (99, 0, 0, 22, 4.0), 10: (99, 0, 0, 17, 2.8)}
    for k, (top, low, wd, wide, h) in slump.items():
        f = fs[k]
        blobs, necks = [], []
        if wd:
            # 자락 사이가 비어 몸이 비친다. 메우면 한 덩이 투구로 보인다
            blobs += [(37, top, 5.6 * wd), (29, top + 2, 4.4 * wd), (45, top + 1, 5.0 * wd)]
            if k == 6:
                blobs += [(52, top + 3, 3.2), (23, top + 4, 2.8)]
            for x, w, off in ((20, 1.6, -9), (28, 2.4, 0), (37, 2.8, 0), (46, 2.2, -4), (55, 1.7, -10))[(k - 6) : 5 - (k - 6)]:
                y1 = min(low + off, gy - 2)
                necks.append(((x + (38 - x) * 0.12, top + 2), (x, y1), w * 0.9, w * 0.72))
                blobs.append((x, y1, w * 1.25))
        for x in np.arange(38 - wide, 38 + wide + 1, 5):
            t = (x - 38) / (wide + 4)
            r = h * (1.12 - 0.85 * abs(t + 0.12) ** 1.5) * (1.1 if int(x) % 2 else 0.9)
            blobs.append((float(x), gy - r * 0.72, r))
        ooze(f, blobs, necks, SILT, None)
        for x, y in ((34, top - 2), (35, top - 3), (36, top - 3)) if wd else ((25, gy - h * 1.1), (26, gy - h * 1.15), (27, gy - h * 1.15), (52, gy - h * 0.9), (53, gy - h * 0.9)):
            if k < 10:
                f.px(x, y, WHITE)
        f.cut(f.Y > gy + 1.5)
        on = (f.a[..., 3] > 0)
        base = on & (f.Y > gy + 0.5)
        f.fill(base, INK)
        # 뽀글거리는 펄 구멍
        for x, born, r in ((29, 7, 3.0), (45, 8, 3.4), (37, 9, 2.6)):
            t = k - born
            if t in (0, 1) and k < 10:
                b = Fx(f.w, f.h)
                d = np.hypot(b.X - x, (b.Y - gy + h * 1.2) / 0.9)
                rr = r * (1.05 + 0.2 * t)
                b.fill(d < rr, SILT[2])
                b.fill((d < rr) & (b.X + b.Y < x + gy - h * 1.2), SILT[3])
                b.fill(np.hypot(b.X - x + 1, b.Y - gy + h * 1.2 + 1) < 0.8, WHITE)
                lay(f, b)
    return fs


# ---------- 가위질 ----------

def shears(f: Fx, x: float, y: float, a: float, s: float = 1.0, fade: int = 0) -> None:
    """빛나는 큰 가위. (x, y)는 두 날이 엇갈린 못, a는 벌어진 각의 절반. fade면 날의 빛만 남는다"""
    for side in (1, -1):
        k = Fx(f.w, f.h)
        deg = side * a
        at = lambda ps: spin([(x + p * s, y + side * q * s) for p, q in ps], (x, y), deg)  # noqa: E731,B023
        if not fade:
            c = polar(x, y, 13.4 * s, deg + 180 + side * 7)  # 손가락 고리
            d = np.hypot((k.X - c[0]) / 1.2, k.Y - c[1])
            hoop = (d < 5.2 * s) & (d > 2.6 * s)
            stem = tube(k, dense([(x, y), polar(x, y, 9 * s, deg + 180 + side * 4)]), [2.0 * s] * 40) > 0
            k.fill(hoop | stem, P["red"][2])
            k.fill((hoop | stem) & (k.X + k.Y < c[0] + c[1] - 1.5), P["red"][3])
        # 등은 불룩하고 안쪽 날은 곧다
        blade = shape(k, at([(-3, 1.0), (4, 4.6), (16, 5.2), (27, 3.0), (34, -0.8), (-3, -1.6)]))
        u, v = turn(k, x, y, deg)
        v = v * side / s
        k.fill(blade, SILVER[2 if side > 0 else 3])
        k.fill(blade & (v > 2.6), SILVER[1 if side > 0 else 4])
        k.fill(blade & (v < 0.8), WHITE)
        if fade:
            k.cut(n2(1801 + side, u / 9, v / 1.4) < 0.2 + 0.24 * fade)
            k.clean(5)
            lay(f, k, None)
        else:
            lay(f, k, INK)
    if not fade:
        k = Fx(f.w, f.h)
        r = np.hypot(k.X - x, k.Y - y)
        k.fill(r < 2.4, P["brass"][2])
        k.fill((r < 2.4) & (k.X + k.Y < x + y), P["brass"][3])
        lay(f, k)


def cord(f: Fx, pts: Sequence[Pt], w: float = 2.3) -> None:
    """푸른 끈"""
    on, u, s, lit = strip(f, pts, [w] * len(pts))
    tw = ((s + u * w * 1.1) / 4.2) % 1
    k = Fx(f.w, f.h)
    shade(k, on, lit - (tw < 0.3) * 0.6, CORD, [-0.1, 0.3, 0.72])
    lay(f, k)


def snipsnap() -> list[Fx]:
    n = 11
    fs = frames(64, 56, n)
    cx = 41
    # (가위 못의 x, y, 벌린 각의 절반)
    keys = [(20, 18, 32), (22, 18, 20), (23, 18, 1), (22, 27, 24), (22, 38, 28), (22, 38, 16), (23, 38, 1), (22, 38, 5)]
    for k, f in enumerate(fs):
        # 끈. 첫 번째 가위질에 위가, 두 번째에 아래가 잘린다
        if k < 2:
            cord(f, dense([(cx, 4), (cx, 51)]))
        elif k < 6:
            t = k - 2
            cord(f, bez((cx, 4), (cx, 9), (cx + 1.5 * t, 13 - t * 0.6)))
            cord(f, bez((cx + 2 * sin(t * 1.6) + (t > 0) * 2, 22 + t), (cx - 2 * sin(t * 1.6), 32), (cx, 51)))
        else:
            t = k - 6
            q = (1, 1, 0.92, 0.75, 0.55)[t]
            # (가운데 x, y, 길이의 절반, 기울기, 휜 정도)
            for x, y, h, a, b in ((cx + 2 + t * 1.2, 9 + 1.6 * t * t + 2 * t, 5, 90 + 34 * t, 1 + t), (cx - t * 0.8 + 1, 30 + 1.4 * t * t, 8, 90 - 38 * t, 2.5 * t), (cx + t * 1.6, 46 + (t > 0) * 1.5, 5 + (t > 0), 90 - min(t, 2) * 42, 2)):
                y = min(y, 49)
                h *= q
                p = bez(polar(x, y, h, a), polar(x, y, b * 1.6, a + 90), polar(x, y, h, a + 180))
                p = [(min(max(u, 4), 59), min(max(v, 4), 51)) for u, v in p]
                cord(f, p, 2.3 if t < 3 else 1.8)
        if k in (1, 2, 5, 6):  # 두 날 끝이 그리는 빛
            x, y, a = keys[k]
            hi = 34 if k in (1, 5) else 26
            for side in (-1, 1):
                p = [polar(x, y, 32, side * q) for q in np.linspace(hi, a + 3, 50)]
                f.put(tube(f, p, ws(50, spindle(3.4 if k in (2, 6) else 2.6, 0.78))), [P["blue"][2], P["blue"][4], P["steel"][4], WHITE], [0, 0.24, 0.48, 0.7])
        if k < len(keys):
            x, y, a = keys[k]
            shears(f, x, y, a, 1.0)
        elif k < 10:
            shears(f, 22 + (k - 7), 38, (0, 0, 0, 0, 0, 0, 0, 0, 10, 14)[k], 1.0, k - 7)
        if k in (2, 6):  # 싹둑
            y = keys[k][1]
            fan(f, cx, y, [(a, r) for a, r in ((-90, 14), (-45, 11), (0, 14), (45, 11), (90, 14), (135, 9), (-135, 9))], 3.2, FIRE[3:], 3.4)
    return fs


# ---------- 먹 획 ----------

def bigbrush(f: Fx, x: float, y: float, deg: float, s: float = 1.0) -> None:
    """먹을 듬뿍 머금은 큰 붓. (x, y)는 붓끝, 자루는 deg 쪽"""
    hair = dense([(x, y), polar(x, y, 13 * s, deg)])
    stick = dense([polar(x, y, 12 * s, deg), polar(x, y, 34 * s, deg)])
    g = Fx(f.w, f.h)
    on, _, _, lit = strip(g, stick, [2.4 * s] * len(stick))
    shade(g, on, lit, [P["lacquer"][1], P["lacquer"][3], P["lacquer"][4]], [0.05, 0.6])
    on, u, _, lit = strip(g, hair, ws(len(hair), lambda t: s * (0.6 + 4.4 * sin(min(1.0, t * 1.2) * pi * 0.62))))
    shade(g, on, lit, [P["night"][0], P["night"][1], P["night"][3]], [0.3, 0.8])
    cap = strip(g, dense([polar(x, y, 11.5 * s, deg), polar(x, y, 15 * s, deg)]), [3.4 * s] * 60)[0]
    g.fill(cap, P["brass"][2])
    lay(f, g)


INKRIM = P["night"][4]


def stroke_path() -> list[Pt]:
    """왼쪽에서 눌러 시작해 머리 위로 크게 휘어 넘고 발치로 감아 도는 획. 양 끝이 다 위를 보면 웃는 입으로 보인다"""
    a = bez((9, 42), (13, 13), (46, 12), 110)
    b = bez((46, 12), (84, 11), (80, 36), 120)
    return dense(a[:-1] + b[:-1] + bez((80, 36), (75, 57), (26, 54), 120), 0.6)


def inkmark(f: Fx, lo: float, hi: float, dry: float, runs: Sequence[tuple[float, float, float, float]] = ()) -> None:
    """굵은 붓획. lo~hi는 그어진 몫, dry는 마르며 갈라진 정도. runs는 흘러내리는 먹 줄기의 (x, 위 y, 아래 y, 굵기)"""
    pts = stroke_path()
    m = len(pts)
    # 처음을 꾹 누르고, 가늘게 뽑다가, 도는 자리에서 가장 굵어지고, 끝은 날렵하게 뺀다
    wid = [float(np.interp(t, (0, 0.05, 0.16, 0.5, 0.7, 1), (4.2, 6.4, 5.4, 8.6, 6.4, 1.6))) for t in np.linspace(0, 1, m)]
    i0, i1 = int(lo * m), max(int(lo * m) + 4, int(hi * m))
    on, u, s, _ = strip(f, pts[i0:i1], wid[i0:i1])
    full = m * 0.6
    s = s + i0 / m * full
    q = s / full
    k = Fx(f.w, f.h)
    # 끝으로 갈수록 붓털 자국이 갈라진다(비백). 마르면 앞쪽까지 번진다
    hair = n2(1901, s / 26, u * 4.2 + 9)
    k.fill(on, INKY[1])
    k.fill(on & (n2(1902, s / 18, u * 3.4 + 5) > 0.62), INKY[3])
    k.fill(on & (u < -0.62) & (hair < 0.72), INKY[4])  # 젖은 윗가장자리의 윤기
    k.fill(on & (np.abs(u + 0.36) < 0.1) & (q > 0.1) & (q < 0.62) & (dry < 0.3), P["steel"][3])
    k.cut(hair > 1.02 - 0.62 * np.clip((q - 0.55) / 0.45, 0, 1) - dry)
    k.clean(8)
    for x, y0, y1, w in runs:  # 획과 한 덩이로 붙인 뒤에 테두리를 둘러야 못처럼 박혀 보이지 않는다
        p = dense([(x, y0), (x, y1)])
        v = tube(k, p, ws(len(p), lambda t: w * (0.75 + 0.8 * (1 - min(1, t * 2.5)) ** 2 + 0.6 * (t > 0.86))))
        v[k.a[..., 3] > 0] = -9
        k.put(v, INKY[1:4], [0, 0.4, 0.75])
    lay(f, k, INKRIM)
    for x, _, y1, _ in runs:
        f.px(x - 0.6, y1 - 0.5, WHITE)


def inkdrop(f: Fx, x: float, y: float, r: float, deg: float, tail: float = 2.4) -> None:
    drop(f, x, y, r, deg, [INKY[1], INKY[2], INKY[3], INKY[4]], INKRIM, tail)


def inkstroke() -> list[Fx]:
    n = 11
    fs = frames(96, 64, n)
    pts = stroke_path()
    # (지워진 몫, 그어진 몫, 마른 정도)
    keys = [(0, 0.12, 0), (0, 0.38, 0), (0, 0.7, 0), (0, 0.95, 0), (0, 1, 0), (0, 1, 0.02), (0, 1, 0.12), (0.03, 1, 0.26), (0.12, 1, 0.38), (0.28, 0.97, 0.48), (0.46, 0.92, 0.54)]
    for k, f in enumerate(fs):
        lo, hi, dry = keys[k]
        # 윗획에서 맺혀 흘러내리는 먹: (x, 뿌리 y, 길이, 굵기, 떨어지는 프레임)
        falls = ((27, 19, 9, 1.7, 8), (41, 17, 14, 2.1, 7), (60, 19, 10, 1.8, 8))
        inkmark(f, lo, hi, dry, [(x, y0 - 3, y0 + ln * (0.35, 0.7, 0.9, 1.0)[k - 4], w) for x, y0, ln, w, fall in falls if 4 <= k < fall])
        for x, y0, ln, w, fall in falls:
            if fall <= k < fall + 3:
                q = k - fall
                inkdrop(f, x, y0 + ln + 4 + 5 * q + 1.5 * q * q, w * 1.35, 90)
        if k < 4:
            x, y = pts[min(len(pts) - 1, int(hi * len(pts)))]
            bigbrush(f, x, y, (-28, 32, -152, -52)[k], (0.8, 0.95, 0.95, 0.9)[k])
        elif k == 4:  # 붓은 획을 빼며 멀어진다
            bigbrush(f, 13, 51, -58, 0.62)
    # 휘두른 바깥으로 튀는 먹방울: (x, y, 옆 빠르기, 아래 빠르기, 크기, 나오는 프레임, 끝 프레임)
    for x, y, vx, vy, r, born, end in ((17, 11, -2.2, -0.4, 2.6, 2, 5), (18, 44, 2.4, -2.6, 2.4, 1, 3), (20, 46, -3.0, -1.6, 2.6, 5, 8), (88, 54, 0.4, 0.6, 2.4, 3, 6), (89, 12, 0.0, 0.8, 2.2, 2, 5)):
        for k in range(born, min(n, end + 1)):
            t = k - born
            px, py = x + vx * t, y + vy * t + 0.5 * t * t
            if 6 < px < 90 and 6 < py < 58:
                inkdrop(fs[k], px, py, r * (1 if k < end else 0.7), float(np.degrees(np.arctan2(vy + t, vx))))
    return fs


# ---------- 내보내기 ----------

EFFECTS: list[tuple[str, Callable[[], list[Fx]], int, tuple[int, int]]] = [
    ("redsip", redsip, 12, (56, 56)), ("redcups", redcups, 12, (64, 64)), ("paperfall", paperfall, 13, (88, 72)), ("taffy", taffy, 13, (64, 48)),
    ("outrun", outrun, 15, (88, 40)), ("chomp", chomp, 13, (80, 72)), ("scrub", scrub, 12, (56, 56)), ("yawn", yawn, 11, (80, 64)),
    ("mudslap", mudslap, 13, (72, 56)), ("snipsnap", snipsnap, 13, (64, 56)), ("inkstroke", inkstroke, 14, (96, 64)),
]
