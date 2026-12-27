"""하늘문 둘레 사냥터의 효과 애니메이션. 고철 산과 공룡 골의 아홉 → fx_update.py가 fx11.png로 묶는다

- 형식과 화풍은 fx_foes.py와 같다. 한 줄에 효과 하나, 반투명 없음.
- 방향이 있는 효과는 왼쪽에서 오른쪽으로 친다.
- 물건(종, 용수철, 깡통, 못, 불화살, 톱니, 발톱, 나팔, 꼬리)에만 외곽선을 두른다. 소리, 불, 자석의 힘은 외곽선이 없다.
"""
from __future__ import annotations

import sys
from math import cos, pi, radians, sin
from pathlib import Path
from typing import Callable, Sequence

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fx import FIRE, WHITE, Fx, Pt, bez, dense, flames, noise, polar, spindle, ws  # noqa: E402
from fx_foes import ASH, WIND, frames, lay, n2, puff, rock, shade, strip, tube, turn  # noqa: E402
from fx_pass import over  # noqa: E402
from fx_vale import fan, shape, spin  # noqa: E402
from pix import INK, PAL as P  # noqa: E402

BRASS = [P["brass"][0], P["brass"][1], P["brass"][2], P["brass"][3], P["fire"][4]]
TIN = [P["steel"][0], P["steel"][1], P["steel"][2], P["steel"][3], P["steel"][4]]
ENAMEL = [P["red"][0], P["red"][1], P["red"][2], P["red"][3]]
CHIME = [P["brass"][1], P["brass"][3], P["fire"][4], WHITE]
NORTH = [P["red"][0], P["red"][2], P["red"][3], P["glow"][0]]
SOUTH = [P["blue"][1], P["blue"][3], P["blue"][4], WHITE]
BLAST = [P["lacquer"][2], P["fire"][1], P["fire"][2], P["fire"][3], P["fire"][4], WHITE]
HIDE = [P["leaf"][0], P["leaf"][1], P["leaf"][2], P["leaf"][3], P["leaf"][4]]
SOIL = [P["dirt"][0], P["dirt"][2], P["dirt"][3], P["dirt"][5]]
BONE = [P["ivory"][0], P["ivory"][1], P["ivory"][2], P["ivory"][3], WHITE]


# ---------- 도구 ----------

def put_at(pts: Sequence[Pt], x: float, y: float, deg: float = 0, s: float = 1.0) -> list[Pt]:
    """원점에 맞춰 적은 모양을 (x, y)로 옮기고 돌린다"""
    return spin([(x + u * s, y + v * s) for u, v in pts], (x, y), deg)


def dash(f: Fx, x: float, y: float, deg: float, r0: float, r1: float, w: float, ramp: Sequence[str]) -> None:
    """한 점에서 떨어져 나가는 짧은 줄"""
    if r1 - r0 < 1:
        return
    p = dense([polar(x, y, r0, deg), polar(x, y, r1, deg)])
    f.put(tube(f, p, ws(len(p), spindle(w, 0.6))), ramp, [i / len(ramp) * 0.9 for i in range(len(ramp))])


def rays(f: Fx, x: float, y: float, angs: Sequence[float], r: float, w: float, gap: float = 0, core: float = 0) -> None:
    """부딪힌 자리의 불꽃. 길고 짧은 살이 번갈아 뻗는다"""
    fan(f, x, y, [(a, r * (1 if i % 2 == 0 else 0.72)) for i, a in enumerate(angs)], w, FIRE[2:], core, gap)


# ---------- 자명종 ----------

def gong(f: Fx, x: float, y: float, s: float, deg: float, hit: bool) -> None:
    """반구 모양의 놋쇠 종. (x, y)는 아래 테의 가운데"""
    u, v = (q / s for q in turn(f, x, y, deg))
    k = Fx(f.w, f.h)
    nx, ny = u / 9.6, v / 10.4
    d2 = 1 - nx**2 - ny**2
    body = (v <= 0) & (d2 > 0)
    lit = -0.62 * nx - 0.46 * ny + 0.5 * np.sqrt(np.maximum(d2, 0)) + (0.3 if hit else 0)
    k.fill(np.hypot(u, v + 11.6) < 2.3, BRASS[3])
    shade(k, body, lit, BRASS[:4], [0.12, 0.42, 0.78])
    k.fill(body & (np.hypot(nx + 0.36, ny + 0.5) < 0.17), WHITE)
    lip = (np.abs(u) < 10.8) & (v > -0.8) & (v < 1.8)
    k.fill(lip, BRASS[1])
    k.fill(lip & (u < 4), BRASS[2])
    k.fill(lip & (u < -3), BRASS[4])
    lay(f, k)


def twinbell(f: Fx, x: float, y: float, s: float, lean: float, sway: float) -> None:
    """자명종 위에 마주 선 종 둘과 가운데의 망치. sway는 망치가 기운 쪽(-1 왼쪽, 1 오른쪽)"""
    head = put_at([(sway * 5.4, -9.5)], x, y, lean, s)[0]
    k = Fx(f.w, f.h)
    p = dense([put_at([(0, 6)], x, y, lean, s)[0], head])
    k.fill(tube(k, p, [1.2] * len(p)) > 0, TIN[3])
    for side in (-1, 1):  # 종을 받친 대와 다리
        for pts in ([(side * 12, 2), (side * 8, 8)], [(side * 7, 26), (side * 11, 31)]):
            p = dense(put_at(pts, x, y, lean, s))
            k.fill(tube(k, p, [1.5 * s + 0.4] * len(p)) > 0, TIN[2])
    lay(f, k)
    # 흰 글자판이 없으면 놋쇠 갑옷 위에서 종이 어깨받이로 보인다
    k = Fx(f.w, f.h)
    ox, oy = put_at([(0, 17)], x, y, lean, s)[0]
    d = np.hypot(k.X - ox, k.Y - oy) / s
    k.fill(d < 14, ENAMEL[1])
    k.fill((d < 14) & (k.X + k.Y < ox + oy - 2 * s), ENAMEL[3])
    k.fill(d < 10.4, BONE[2])
    k.fill((d < 10.4) & (np.hypot(k.X - ox - 2 * s, k.Y - oy - 2 * s) < 10.4 * s), BONE[3])
    if s > 0.5:
        for a, r in ((-90, 7.6), (0 if sway else 30, 5.4)):
            p = dense([(ox, oy), polar(ox, oy, r * s, a + lean)])
            k.fill(tube(k, p, [0.9] * len(p)) > 0, INK)
    lay(f, k)
    for side in (-1, 1):
        gx, gy = put_at([(side * 12.6, 1)], x, y, lean, s)[0]
        gong(f, gx, gy, s, side * 20 + lean + (side * 7 if side == sway else 0), side == sway)
    k = Fx(f.w, f.h)
    d = np.hypot(k.X - head[0], k.Y - head[1])
    k.fill(d < 3.4 * s, TIN[1])
    k.fill((d < 3.4 * s) & (k.X + k.Y < sum(head) + 1.4), TIN[3])
    k.fill((d < 3.4 * s) & (k.X + k.Y < sum(head) - 2.2), WHITE)
    lay(f, k)


def alarmbell() -> list[Fx]:
    n = 11
    fs = frames(56, 56, n)
    cx, cy = 28, 23
    size = (0.6, 0.76, 0.78, 0.78, 0.78, 0.78, 0.78, 0.78, 0.74, 0.6, 0.4)
    sway = (0, -1, 1, -1, 1, -1, 1, -1, 0, 0, 0)
    for k, f in enumerate(fs):
        side = sway[k]
        for born in range(1, 8):  # 때릴 때마다 그쪽으로 소리 줄이 튀어 나간다
            t = k - born
            if not 0 <= t <= 1:
                continue
            s = sway[born]
            for a, near, far in ((-48, 18, 27), (-20, 19, 27), (8, 20, 27), (36, 19, 27), (64, 14, 22)):
                r0, r1, w = ((near - 1.5, far, 2.5), (near + 3, far + 0.2, 1.7))[t]
                dash(f, cx - 0.5, cy - 1, 180 + a if s < 0 else -a, r0, r1, w, CHIME)
        jx, jy = side * 1.0, (-1 if k % 2 and side else 0)
        twinbell(f, cx + jx, cy + jy, size[k], side * 5, side)
    return fs


# ---------- 용수철 깡통 ----------

def spring(f: Fx, a: Pt, b: Pt, r: float, turns: float, sag: float = 0, w: float = 1.5) -> None:
    """a에서 b까지 늘어난 용수철. 앞으로 도는 줄은 밝고 뒤로 도는 줄은 어둡다"""
    m = int(turns * 60)
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + sag)
    axis = bez(a, mid, b, m)
    lean = min(3.0, float(np.hypot(b[0] - a[0], b[1] - a[1])) / turns * 0.4)
    front: list[list[Pt]] = []
    back: list[list[Pt]] = []
    was = None
    for i, (x, y) in enumerate(axis):
        p = 2 * pi * turns * i / m
        now = sin(p) > 0
        run = front if now else back
        if now != was:
            run.append([])
        run[-1].append((x + lean * sin(p), y + r * cos(p)))
        was = now
    for runs, body, hi in ((back, TIN[1], None), (front, TIN[2], WHITE)):
        for seg in runs:
            if len(seg) < 3:
                continue
            k = Fx(f.w, f.h)  # 한 바퀴씩 외곽선을 둘러야 바짝 오므려도 감긴 줄이 갈라져 보인다
            p = dense(seg)
            v = tube(k, p, [w] * len(p)) > 0
            k.fill(v, body)
            if hi:
                k.fill(v & (k.Y < (a[1] + b[1]) / 2 + r * 0.45), TIN[3])
                k.fill(v & (k.Y < (a[1] + b[1]) / 2 - r * 0.2), hi)
            lay(f, k)


def canjaw(f: Fx, x: float, y: float, a: float, s: float) -> None:
    """입을 벌린 깡통. (x, y)는 경첩, a는 위아래로 벌어진 각도"""
    for up in (-1, 1):
        deg = up * a
        at = lambda pts: shape(k, put_at([(u, v * -up) for u, v in pts], x, y, deg, s))  # noqa: E731
        k = Fx(f.w, f.h)
        teeth = np.zeros(f.X.shape, bool)
        # 위아래 이빨이 반 칸 어긋나 맞물린다
        for i in range(4):
            u0 = 3.6 + i * 5 + (2.5 if up > 0 else 0)
            teeth |= at([(u0 - 2.6, -2.6), (u0 + 2.6, -2.6), (u0 + 0.3, 3.4)])
        k.fill(teeth, TIN[4])
        u, v = turn(k, x, y, deg)
        k.fill(teeth & (u / s % 5 < 1.4), TIN[2])
        body = at([(-1, -2), (22, -2), (23.4, -3.4), (23.4, -8.6), (21.6, -11), (1, -11), (-1, -9)])
        h = np.clip(-up * v / s, -11, -2)
        lit = (-h - 2) / 9 if up < 0 else 0.62 - (-h - 2) / 9 * 0.9
        shade(k, body, lit, TIN[1:], [0.16, 0.52, 0.86])
        band = body & (u / s > 5.4) & (u / s < 17.4)
        shade(k, band, lit, ENAMEL, [0.1, 0.4, 0.84])
        for q in (5.4, 17.4):
            k.fill(body & (np.abs(u / s - q) < 0.75), BRASS[2 if up < 0 else 1])
        k.fill(body & (u / s > 21), TIN[4 if up < 0 else 2])
        lay(f, k)
    k = Fx(f.w, f.h)
    lid = np.hypot((k.X - x + 0.5) / (3.4 * s), (k.Y - y) / (8.4 * s)) < 1
    k.fill(lid, TIN[1])
    k.fill(lid & (k.X < x - 0.2), TIN[3])
    k.fill(np.hypot(k.X - x, k.Y - y) < 1.8 * s, BRASS[3])
    lay(f, k)


def springbite() -> list[Fx]:
    n = 11
    fs = frames(72, 48, n)
    cy = 24
    # (경첩 x, 벌린 각도, 위아래 흔들림, 크기, 용수철의 처짐)
    # 닫힌 입의 가운데가 칸의 가운데(맞는 이의 몸)에 가깝게 온다
    keys = [(12, 6, 0, 0.86, 0), (20, 28, -1, 1, -1), (32, 40, 0, 1, 0), (35, 0, 0, 1, 0), (36, 0, -2, 1, -2), (34, 2, 2, 1, 2), (35, 0, -1, 1, -1), (26, 20, 0, 1, 4), (17, 12, 0, 0.94, 2), (11, 6, 0, 0.74, 1), (8, 4, 0, 0.5, 0)]
    for k, f in enumerate(fs):
        hx, a, dy, s, sag = keys[k]
        if k in (7, 8, 9):  # 놓아준 자리에 이빨 자국이 남는다
            t = k - 7
            for i in range(4 - t):
                for up in (-1, 1):
                    x = 41 + i * 5 + (2.5 if up > 0 else 0)
                    p = dense([(x, cy + up * 8), (x - 0.4, cy + up * (3.2 + t))])
                    f.put(tube(f, p, ws(len(p), lambda q: (2.2 - 0.4 * t) * (1 - q) ** 0.7)), [P["red"][1], P["red"][3], P["glow"][0]], [0, 0.34, 0.66])
        if k in (1, 2):
            for x1, y in ((hx - 4, 11), (hx - 9, 37)):
                p = dense([(max(3, x1 - 20), y), (x1, y)])
                f.put(tube(f, p, ws(len(p), spindle(1.6, 0.75))), WIND[1:], [0, 0.3, 0.55, 0.8])
        if k == 3:
            rays(f, 48, cy, (-90, -64, -116, -44, -140, 90, 64, 116, 44, 140), 21, 4.4)
        if k == 4:
            for a_ in (-90, -60, -120, 90, 60, 120):
                dash(f, 48, cy, a_, 16, 21, 2, FIRE[3:])
        if hx > 9:
            spring(f, (5, cy), (hx - 3 * s, cy + dy), 5.6 * min(1, s + 0.1), min(6, (hx - 3 * s - 4) / 3.2), sag, 1.3)
        canjaw(f, hx, cy + dy, a, s)
    return fs


# ---------- 자석 ----------

def flux(f: Fx, cx: float, cy: float, size: float, side: int, pole: int, w: float, lo: float = 0, hi: float = 1) -> None:
    """자석의 힘줄. 옆에서 부풀었다가 위(붉은 쪽)나 아래(푸른 쪽)로 휘어 한 점에 든다"""
    p = []
    for t in np.linspace(lo, hi, 90):
        a = radians(90 - 82 * t)
        p.append((cx + side * size * sin(a) ** 3, cy - pole * size * 1.95 * sin(a) ** 2 * cos(a)))
    ramp = NORTH if pole > 0 else SOUTH
    # 심지가 한 칸이면 점선처럼 끊겨 밧줄로 보인다
    f.put(tube(f, p, ws(len(p), lambda t: w * (0.75 + 0.45 * t))), ramp, [0, 0.2, 0.46, 0.76])


def nail(f: Fx, x: float, y: float, deg: float, s: float) -> None:
    """못. (x, y)는 한가운데, deg는 뾰족한 쪽"""
    k = Fx(f.w, f.h)
    rod = shape(k, put_at([(-6, -1.2), (4.4, -1.2), (8, 0), (4.4, 1.2), (-6, 1.2)], x, y, deg, s))
    head = shape(k, put_at([(-7.6, -3.2), (-5.4, -3.2), (-5.4, 3.2), (-7.6, 3.2)], x, y, deg, s))
    k.fill(rod | head, TIN[2])
    _, v = turn(k, x, y, deg)
    up = 1 if cos(radians(deg)) >= 0 else -1
    k.fill((rod | head) & (v * up < 0.1), TIN[4])
    lay(f, k)


def spoonlet(f: Fx, x: float, y: float, deg: float, s: float) -> None:
    """양철 숟가락. deg는 자루에서 바닥 쪽"""
    u, v = (q / s for q in turn(f, x, y, deg))
    k = Fx(f.w, f.h)
    stem = (u > -10) & (u < 3) & (np.abs(v) < 1.15 + 0.5 * (u < -7))
    bowl = np.hypot((u - 6) / 5.2, v / 3.7)
    k.fill(stem | (bowl < 1), TIN[3])
    k.fill((bowl < 0.68), TIN[2])
    k.fill((bowl < 0.68) & (v + u < 5), TIN[1])
    k.fill((bowl < 1) & (bowl > 0.68) & (k.X + k.Y < x + y + 6 * cos(radians(deg)) * s + 6 * sin(radians(deg)) * s), WHITE)
    lay(f, k)


def keylet(f: Fx, x: float, y: float, deg: float, s: float) -> None:
    """놋쇠 열쇠"""
    u, v = (q / s for q in turn(f, x, y, deg))
    k = Fx(f.w, f.h)
    ring = np.hypot(u + 5, v)
    on = ((ring < 3.9) & (ring > 1.5)) | ((u > -2) & (u < 8) & (np.abs(v) < 1.1)) | ((v > 0) & (v < 3.7) & ((np.abs(u - 6.8) < 1.1) | (np.abs(u - 3.6) < 1.0)))
    k.fill(on, BRASS[2])
    k.fill(on & (u + v < -4), BRASS[4])
    k.fill(on & (v > 1.2), BRASS[1])
    lay(f, k)


def nut(f: Fx, x: float, y: float, deg: float, s: float) -> None:
    """여섯모 너트"""
    k = Fx(f.w, f.h)
    on = shape(k, [polar(x, y, 4.6 * s, deg + 60 * i) for i in range(6)])
    k.fill(on, TIN[2])
    k.fill(on & (k.X + k.Y < x + y - 0.6), TIN[4])
    k.fill(np.hypot(k.X - x, k.Y - y) < 1.9 * s, INK)
    lay(f, k)


def potlid(f: Fx, x: float, y: float, deg: float, s: float) -> None:
    """손잡이 달린 냄비 뚜껑"""
    u, v = (q / s for q in turn(f, x, y, deg))
    k = Fx(f.w, f.h)
    dome = (v < 1) & (np.hypot(u / 8.4, (v - 1) / 4.8) < 1)
    k.fill(np.hypot(u, v + 5.4) < 1.9, ENAMEL[2])
    shade(k, dome, -u / 9 - v / 8, BRASS[:4], [-0.4, 0.1, 0.62])
    k.fill((np.abs(u) < 9.4) & (np.abs(v - 1.4) < 1.0), BRASS[3])
    lay(f, k)


def magnetpull() -> list[Fx]:
    n = 12
    fs = frames(80, 64, n)
    cx, cy = 40, 32
    # (그리는 함수, 날아오는 쪽, 떠나는 거리, 닿는 프레임, 붙는 거리, 돌려 붙이는 각도, 크기)
    things: list[tuple[Callable[..., None], float, float, int, float, float, float]] = [
        (nail, 188, 28, 3, 9, 180, 1.0), (spoonlet, 334, 28, 3, 9, 0, 1.0), (nail, 40, 29, 4, 9.5, 180, 1.0), (keylet, 142, 30, 4, 9.5, 0, 1.0),
        (nut, 262, 25, 4, 8.5, 0, 1.0), (nail, 296, 23, 5, 9.5, 180, 0.95), (nut, 12, 33, 6, 10, 0, 1.0), (nail, 222, 28, 6, 10, 180, 1.0), (potlid, 84, 24, 5, 8.5, 90, 1.0),
    ]
    # 바깥에서 줄어드는 힘줄: 크기가 줄며 가운데로 빨려 든다
    for k, f in enumerate(fs):
        if k < 9:
            for j in range(3):
                q = (k * 0.12 + j / 3) % 1  # 한 칸에 간격의 반을 넘게 옮기면 거꾸로 퍼지는 것처럼 보인다
                size = 37 * (1 - q) ** 0.75
                if size < 9 or (k == 0 and size < 20):
                    continue
                w = 2.1 * min(1, 0.6 + (1 - q))
                for side in (-1, 1):
                    for pole in (-1, 1):
                        flux(f, cx, cy, size, side, pole, w, 0.0 if k < 7 else 0.25 + 0.2 * (k - 7))
        order = sorted(range(len(things)), key=lambda i: things[i][3])
        for i in order:
            fn, a, far, hit, near, rot, s = things[i]
            born = hit - 3
            if k < born:
                continue
            if k < hit:  # 휘어지며 날아든다
                t = ((k - born + 0.15) / 3) ** 1.5
                r, aa = far + (near - far) * t, a + 26 * (1 - t)
                x, y = polar(cx, cy, r, aa, 0.86)
                fn(f, x, y, a + 180 + (rot - 180) + 26 * (1 - t) * 1.6, s)
                tail = [polar(cx, cy, r + 9 + d, aa + d * 1.3, 0.86) for d in np.linspace(0, 7, 20)]
                tail = [q for q in tail if 2 < q[0] < 77 and 2 < q[1] < 61]
                if t > 0.1 and len(tail) > 8:
                    f.put(tube(f, tail, ws(len(tail), lambda q: 1.3 * (1 - q))), WIND[1:], [0, 0.3, 0.55, 0.8])
            elif k < 9:  # 한 덩이로 다닥다닥 붙어 떤다
                j = ((k * 7 + i * 3) % 3 - 1) * 0.7
                x, y = polar(cx + j, cy, near, a, 0.9)
                fn(f, x, y, a + rot, s)
            else:  # 힘이 풀려 우수수 떨어지며 멀어진다
                t = k - 8
                x, y = polar(cx, cy, near, a, 0.9)
                spot = sorted(range(len(things)), key=lambda j: cos(radians(things[j][1]))).index(i)
                lane, floor = 8 + 8 * spot, 54 - (0, 11, 4)[spot % 3]  # 겹치지 않게 벌어질 자리
                x += (lane - x) * (0.3, 0.8, 1.0)[t - 1]
                y += (floor - y) * (0.08, 0.5, 1.0)[t - 1]
                z = s * (1, 0.82, 0.56)[t - 1]
                fn(f, x, y, a + rot + (31 if i % 2 else -37) * t, z)
        if k in (4, 6):  # 자주 번쩍이면 붙은 쇠붙이가 가려진다
            rays(f, cx, cy, [(20 if k == 4 else 40) + 45 * i for i in range(8)], 17 if k == 4 else 10, 3.4 if k == 4 else 2.8)
    return fs


# ---------- 불화살 ----------

def rocket(f: Fx, tip: Pt, deg: float, jet: float, seed: int) -> None:
    """약통을 묶은 짧은 불화살. 약통 뒤로 불을 뿜는다. tip은 촉의 끝"""
    at = lambda pts: put_at(pts, tip[0], tip[1], deg)  # noqa: E731
    if jet:  # 불은 살대 아래로 뿜는다. 살대를 덮으면 화살이 아니라 포탄으로 보인다
        p = at([(-16 - jet * t, 3.4 + 1.2 * t + 1.5 * sin(t * 7 + seed) * t) for t in np.linspace(0, 1, 40)])
        f.put(tube(f, p, ws(40, lambda t: 4.6 * (1 - t) ** 0.6 + 0.2)), FIRE[1:], [0, 0.16, 0.34, 0.54, 0.74])
    k = Fx(f.w, f.h)
    u, v = turn(k, *tip, deg)
    tube_ = shape(k, at([(-8, 0.4), (-17, 0.4), (-17, 5.4), (-8, 5.4)]))
    k.fill(tube_, ENAMEL[2])
    k.fill(tube_ & (v > 3.6), ENAMEL[1])
    k.fill(tube_ & (v < 2.2), ENAMEL[3])
    k.fill(tube_ & ((np.abs(u + 10) < 0.7) | (np.abs(u + 15) < 0.7)), BRASS[3])
    lay(f, k)
    k = Fx(f.w, f.h)
    shaft = shape(k, at([(-29, -1), (-4, -1), (-4, 1), (-29, 1)]))
    k.fill(shaft, P["dirt"][3])
    k.fill(shaft & (v < 0), P["dirt"][5])
    for side in (-1, 1):  # 깃
        on = shape(k, at([(-28.4, side * 0.8), (-20.6, side * 0.8), (-23.4, side * 4.4), (-30, side * 4.4)]))
        k.fill(on, P["ivory"][3] if side < 0 else P["ivory"][2])
        k.fill(on & (np.abs(u + side * v * 0.5 + 25) < 0.8), P["red"][2])
    head = shape(k, at([(0, 0), (-7, -3.4), (-5.2, 0), (-7, 3.4)]))
    k.fill(head, TIN[2])
    k.fill(head & (v < 0), WHITE)
    lay(f, k)


def rocketfire() -> list[Fx]:
    n = 12
    fs = frames(96, 72, n)
    # (떠나는 촉의 자리, 꽂히는 자리). 넷 다 칸의 가운데에 선 몸에 꽂힌다
    shots = [((35, 18), (49, 25)), ((34, 40), (61, 46)), ((31, 34), (43, 52)), ((36, 15), (62, 24))]
    for i, (a, b) in enumerate(shots):
        deg = float(np.degrees(np.arctan2(b[1] - a[1], b[0] - a[0])))
        born = i * 2
        for k in range(born, min(n, born + 6)):
            f, t = fs[k], k - born
            if t < 2:
                q = (0.0, 0.56)[t]
                tip = (a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q)
                if t == 1:  # 뒤에 남는 연기
                    sx, sy = polar(*tip, 37, deg + 172)
                    if sx > 7 and sy > 5:
                        puff(f, [(sx, sy, 2.8), (*polar(sx, sy, 5, deg + 170), 1.9)], ASH[1:], 1511 + i, 1)
                rocket(f, tip, deg, 17 if t == 0 else 21, i + t)
                continue
            if t == 2:
                rocket(f, polar(*b, 3, deg), deg, 5, i)
                rays(f, *b, [deg + d for d in (0, 40, -40, 78, -78, 118, -118)], 12, 3.2, 0)
            if t == 3:  # 터진다
                g = Fx(f.w, f.h)
                fan(g, *b, [(deg + 24 + d, 16 if j % 2 else 12) for j, d in enumerate(range(0, 360, 36))], 5, FIRE, 9)
                over(f, g)
                fan(f, *b, [(deg + d, 8) for d in range(0, 360, 60)], 2.6, FIRE[4:], 4)
            if t == 4:  # 연기 속에 남은 불덩이. 고리로 벌리면 꽃다발이나 밧줄로 보인다
                puff(f, [(b[0] - 7, b[1] - 5, 4.4), (b[0] + 7.5, b[1] - 6, 4.0), (b[0], b[1] - 10, 5.2), (b[0] - 6, b[1] + 5, 3.2), (b[0] + 7, b[1] + 4, 3.2)], [P["rock"][0], P["rock"][2], P["ivory"][0], P["ivory"][1]], 1521 + i, 3)
                g = Fx(f.w, f.h)
                tongues = [(-90, 10, 4.4), (-38, 9, 3.6), (-142, 9, 3.6), (14, 8.5, 3.4), (166, 8.5, 3.4), (62, 7, 3), (118, 7, 3)]
                g.put(flames(g, b[0], b[1] + 2, tongues, 14 if i % 2 else -14, 5.6), FIRE[1:], [0, 0.16, 0.36, 0.58, 0.78])
                over(f, g)
            if t == 5:  # 연기로 식어 오른다
                puff(f, [(b[0] - 2, b[1] - 14, 4.2), (b[0] + 5.5, b[1] - 10, 3.6), (b[0] - 7, b[1] - 8, 3.0), (b[0] + 1, b[1] - 4, 2.6)], ASH[1:], 1531 + i, 2)
    return fs


# ---------- 톱니 ----------

def cog(f: Fx, x: float, y: float, teeth: int, pitch: float, rot: float, ramp: Sequence[str], s: float = 1.0) -> None:
    """살이 넷인 톱니바퀴. pitch는 맞물리는 자리의 반지름, rot은 이 하나의 가운데가 놓인 각도"""
    k = Fx(f.w, f.h)
    dx, dy = (k.X - x) / s, (k.Y - y) / s
    r, a = np.hypot(dx, dy), np.degrees(np.arctan2(dy, dx))
    tw = 1 - 2 * np.abs((((a - rot) * teeth / 360 + 0.5) % 1) - 0.5)  # 이의 가운데 1, 골 0
    edge = pitch - 2.6 + 5.4 * np.clip((tw - 0.36) / 0.24, 0, 1)
    rim = (r < edge) & (r > pitch * 0.64)
    arm = (r <= pitch * 0.68) & (np.minimum(np.abs(dx * cos(radians(rot)) + dy * sin(radians(rot))), np.abs(dy * cos(radians(rot)) - dx * sin(radians(rot)))) < pitch * 0.09 + 0.4)
    hub = r < pitch * 0.24
    on = rim | arm | hub
    out = -(0.6 * dx + 0.8 * dy) / np.maximum(r, 0.1)
    # 테의 바깥은 왼쪽 위가 밝고, 안쪽 턱은 거꾸로 밝다
    lit = np.where(r > pitch * 0.74, 0.5 + 0.55 * out, 0.36 - 0.4 * out)
    shade(k, on, lit, ramp[:4], [0.12, 0.44, 0.86])
    k.fill(hub, ramp[1])
    k.fill(hub & (dx + dy < 0), ramp[3])
    k.fill(r < max(1.3, pitch * 0.1), P["red"][2])
    lay(f, k)


def gearspin() -> list[Fx]:
    n = 12
    fs = frames(64, 64, n)
    th = -40.0
    big, small = (24.0, 38.0), polar(24, 38, 28.9, th)
    contact = polar(24, 38, 17, th)
    # (벌어진 거리, 크기, 큰 톱니의 각도)
    keys = [(7, 0.72, -30), (3, 0.92, -14), (0, 1, 0), (0, 1, 13), (0, 1, 28), (0, 1, 43), (0, 1, 58), (0, 1, 71), (0, 1, 80), (3.5, 0.86, 92), (6.5, 0.6, 108), (8.5, 0.36, 124)]
    for k, f in enumerate(fs):
        gap, s, phi = keys[k]
        # 이와 골이 맞물리도록 작은 톱니의 각도를 큰 톱니에서 잰다
        p1 = th + phi
        p2 = th + 180 - phi * 10 / 7 + 180 / 7
        a, b = polar(*big, gap, th + 180), polar(*small, gap, th)
        if 2 <= k <= 9:
            hot = (1, 0.8, 1, 0.9, 1.05, 1, 1.1, 0.7)[k - 2]
            for j, (d, ln, bend) in enumerate(((50, 27, 9), (32, 22, 6), (70, 25, 5), (56, 17, 3), (232, 24, -8), (250, 17, -4))):
                if k == 9 and d > 180:  # 떨어진 톱니 사이에 토막으로 떠 보인다
                    continue
                wob = ((k * 5 + j * 3) % 4) * 0.08 + 0.78
                g0 = 0.16 + ((k + j) % 3) * 0.17
                e = polar(*contact, ln * hot * wob, d)
                p = bez(contact, polar(*contact, ln * 0.55, d - bend), (e[0], e[1] + abs(bend) * 0.5), 60)[int(60 * g0):]
                f.put(tube(f, p, ws(len(p), spindle(2.2, 0.65))), FIRE[2:], [0, 0.26, 0.5, 0.74])
        cog(f, *a, 10, 17, p1, BRASS, s)
        cog(f, *b, 7, 11.9, p2, TIN[1:], s)
        if 2 <= k <= 8:
            rays(f, *contact, [50, 230, 95, 5, 185, 275], (10, 7.5, 9, 7.5, 9, 8, 13)[k - 2], 2.8)
    return fs


# ---------- 갈퀴 자국 ----------

RIP = [(41, 5), (-15, 25), (49, 59)]


def rip_path(lo: float, hi: float) -> np.ndarray:
    a, m, b = RIP
    t = np.linspace(lo, hi, 140)[:, None]
    return (1 - t) ** 2 * np.array(a) + 2 * t * (1 - t) * np.array(m) + t * t * np.array(b)


def rip(f: Fx, lo: float, hi: float, w: float, hot: int) -> None:
    """낫처럼 휜 찢긴 자국. 속은 어둡고 바깥 날은 희다. hot이 크면 갓 그어져 밝다"""
    p = rip_path(lo, hi)
    t = np.linspace(0, 1, len(p))
    d = np.gradient(p, axis=0)
    d /= np.hypot(d[:, 0], d[:, 1])[:, None]
    nrm = np.stack([-d[:, 1], d[:, 0]], 1)  # 배(오른쪽 위)를 보는 쪽은 음수
    full = w * np.sin(pi * t**1.55) ** 0.8
    jag = 0.8 * np.sin(np.linspace(lo, hi, len(p)) * 46) + 0.6 * np.sin(np.linspace(lo, hi, len(p)) * 83)
    for c, out, inn in ((P["fire"][0], 0.30, 1.0), (P["fire"][2] if hot else P["fire"][1], 0.24, 0.86), (P["fire"][4] if hot else P["fire"][2], 0.14, 0.72), (P["lacquer"][0], 0.0, 0.56), (INK, -0.12, 0.42)):
        o = p + nrm * (full * out)[:, None]
        i = p - nrm * (full * inn + jag * (full > 3) * (0.9 if inn < 0.6 else 0.5))[:, None]
        f.fill(shape(f, [tuple(q) for q in o] + [tuple(q) for q in i[::-1]]), c)


def hookclaw(f: Fx, x: float, y: float, deg: float, s: float) -> None:
    """낫처럼 굽은 큰 발톱과 비늘 덮인 발가락. (x, y)는 끝, deg는 끝이 나아가는 쪽"""
    k = Fx(f.w, f.h)
    toe = put_at(bez((-15, -9), (-22, -17), (-17, -27), 60), x, y, deg, s)
    on, _, d, lit = strip(k, toe, ws(60, lambda t: (5.8 - 1.4 * t) * s))
    shade(k, on, lit, [P["teal"][0], P["teal"][1], P["teal"][2], P["teal"][3]], [-0.1, 0.36, 0.84])
    k.fill(on & (d % 4.6 < 1.1), P["teal"][0])
    lay(f, k)
    k = Fx(f.w, f.h)
    p = put_at(bez((0, 0), (-10, -1), (-16, -11), 60), x, y, deg, s)
    on, _, _, lit = strip(k, p, ws(60, lambda t: (0.5 + 5.4 * t**0.75) * s))
    shade(k, on, lit, BONE, [-0.1, 0.25, 0.6, 0.9])
    lay(f, k)


def clawmark() -> list[Fx]:
    n = 11
    fs = frames(56, 64, n)
    # (자국의 위 끝, 아래 끝, 굵기, 갓 그은 정도)
    keys = [(0, 0.26, 5, 1), (0, 0.64, 11, 1), (0, 1, 15, 1), (0, 1, 16, 1), (0, 1, 15, 0), (0, 1, 13.6, 0), (0.05, 1, 12, 0), (0.16, 0.98, 10, 0), (0.3, 0.96, 7.6, 0), (0.46, 0.93, 5.6, 0), (0.6, 0.88, 3.8, 0)]
    for k, f in enumerate(fs):
        lo, hi, w, hot = keys[k]
        if k:  # 첫 칸의 자국은 발톱에 가려 점 하나만 남는다
            rip(f, 0.1 if k == 1 else lo, hi, w, hot)
        if k < 3:
            p = rip_path(0, hi)
            d = p[-1] - p[-4]
            hookclaw(f, *p[-1], float(np.degrees(np.arctan2(d[1], d[0]))) , (0.9, 1, 0.8)[k])
    return fs


# ---------- 나팔 ----------

def horn(f: Fx, x: float, y: float, s: float, swell: float) -> None:
    """뒤로 말린 볏 나팔. (x, y)는 나팔 주둥이의 가운데이고 오른쪽을 본다"""
    k = Fx(f.w, f.h)
    p = [(x + u * s, y + v * s) for u, v in bez((-2, 0), (-17, 2), (-14, -12), 50)] + [(x + u * s, y + v * s) for u, v in bez((-14, -12), (-12.4, -18), (-7, -16), 30)]
    m = len(p)
    on, u, d, lit = strip(k, p, ws(m, lambda t: (1.6 + 3.6 * (1 - t) ** 0.8 + swell * np.exp(-(((t - 0.42) / 0.16) ** 2))) * s))
    shade(k, on, lit, [P["teal"][0], P["teal"][1], P["teal"][2], P["teal"][3]], [-0.1, 0.36, 0.8])
    k.fill(on & ((d / s % 7) < 1.5) & (d > 5 * s), P["fire"][2])
    lay(f, k)
    k = Fx(f.w, f.h)
    flare = shape(k, [(x + a * s, y + b * s) for a, b in ((-7, -4.4), (-3, -5.6), (1.6, -10), (1.6, 10), (-3, 5.6), (-7, 4.4))])
    shade(k, flare, -(k.Y - y) / (9 * s) - (k.X - x) / (18 * s), BRASS[:4], [-0.5, 0.0, 0.5])
    mouth = np.hypot((k.X - x - 1.8 * s) / (3.4 * s), (k.Y - y) / (10.2 * s))
    k.fill(mouth < 1, BRASS[3])
    k.fill(mouth < 0.74, P["lacquer"][1])
    k.fill((mouth < 0.74) & (k.X > x + 2 * s), P["lacquer"][3])
    lay(f, k)


def hoop(f: Fx, x: float, y: float, ry: float, w: float, front: bool, ramp: Sequence[str], gone: float = 0) -> None:
    """옆에서 본 소리 고리의 반쪽. 앞쪽 반은 굵고 밝다. gone만큼 마디가 끊긴다"""
    rx = ry * 0.36
    parts = 1 if not gone else 3
    for j in range(parts):
        a0, a1 = (-90 + 180 * (j + gone * 0.5) / parts, -90 + 180 * (j + 1 - gone * 0.5) / parts)
        a = np.linspace(a0, a1, max(30, int(ry * 9 / parts)))
        s = 1 if front else -1
        p = [(x + s * rx * cos(radians(q)), y + ry * sin(radians(q))) for q in a]
        if gone:
            wid = ws(len(p), spindle(w * 1.1, 0.5))
        else:
            wid = [w * (0.62 + 0.38 * cos(radians(q))) if front else w * (0.62 - 0.12 * cos(radians(q))) for q in a]
        f.put(tube(f, p, wid), ramp, [i / len(ramp) * 0.92 for i in range(len(ramp))])


def hornblast() -> list[Fx]:
    n = 12
    fs = frames(80, 56, n)
    hx, cy = 21, 29
    puffed = (3.2, 0.8, 2.4, 0.8, 2.4, 0.8, 2.4, 0.6, 0.3, 0, 0, 0)
    size = (0.9, 1.06, 0.98, 1.06, 0.98, 1.06, 0.98, 1.06, 1, 0.88, 0.66, 0.44)
    for k, f in enumerate(fs):
        hoops = []
        for born in (1, 3, 5, 7):  # 네 번 불고, 고리는 나아가며 커진다
            t = k - born
            if 0 <= t < 5:
                x = (28, 39, 50, 60, 68)[t]
                ry = (10.5, 15.5, 20, 23.6, 25.4)[t]
                w = (4.2, 4.4, 3.8, 3.0, 2.2)[t]
                hoops.append((x, ry, w, (0, 0, 0, 0, 0.2)[t]))
        for x, ry, w, gone in hoops:
            if not gone:
                hoop(f, x, cy, ry, w * 0.7, False, BLAST[:4])
        horn(f, hx - (0 if k < 9 else (2, 6, 10)[k - 9]), cy, size[k], puffed[k])
        for x, ry, w, gone in sorted(hoops, reverse=True):
            hoop(f, x, cy, ry, w, True, BLAST, gone)
    return fs


# ---------- 망치 꼬리 ----------

def clubtail(f: Fx, base: Pt, bend: Pt, head: Pt, deg: float, s: float = 1.0) -> None:
    """마디진 꼬리 끝에 달린 쇠망치. head는 망치의 가운데, deg는 자루가 뻗는 쪽(때리는 면은 그 오른쪽 아래)"""
    k = Fx(f.w, f.h)
    neck = polar(*head, 7 * s, deg + 180)
    p = dense(bez(base, bend, neck, 80))
    on, u, d, lit = strip(k, p, ws(len(p), lambda t: (7.6 - 4.2 * t) * s))
    shade(k, on, lit, HIDE, [-0.3, 0.12, 0.5, 0.88])
    k.fill(on & (u > 0.45), P["dirt"][4])  # 배 쪽은 누렇다
    k.fill(on & (d % 7 < 1.3) & (d > 3), HIDE[0])
    g = Fx(f.w, f.h)
    for i in range(6, len(p) - 6, 14):  # 등의 못대가리
        dx, dy = p[i + 4][0] - p[i - 4][0], p[i + 4][1] - p[i - 4][1]
        ln = float(np.hypot(dx, dy)) or 1
        up = (7.4 - 4.0 * i / len(p)) * s
        x, y = p[i][0] + dy / ln * up, p[i][1] - dx / ln * up
        r = np.hypot(g.X - x, g.Y - y)
        g.fill(r < 1.9 * s, TIN[2])
        g.fill((r < 1.9 * s) & (g.X + g.Y < x + y), TIN[4])
    lay(f, g)
    lay(f, k)
    k = Fx(f.w, f.h)
    at = lambda pts: shape(k, put_at(pts, head[0], head[1], deg, s))  # noqa: E731
    u, v = (q / s for q in turn(k, head[0], head[1], deg))
    body = at([(-7, -9), (7, -9), (7, 7), (-7, 7)])
    for face in (at([(-7, -8), (7, -8), (8.6, -9.6), (8.6, -13), (-8.6, -13), (-8.6, -9.6)]), at([(-7, 6), (7, 6), (9.4, 8), (9.4, 12), (-9.4, 12), (-9.4, 8)])):
        shade(k, face, -u / 12 - (k.X - head[0]) / 40 - 0.1, TIN, [-0.62, -0.25, 0.12, 0.42])
    shade(k, body, -(k.X - head[0]) / 12 - (k.Y - head[1]) / 26, TIN, [-0.6, -0.1, 0.35, 0.7])
    band = body & (np.abs(v + 1) < 2.6)
    k.fill(band, BRASS[1])
    k.fill(band & (v < -0.2), BRASS[3])
    k.fill(np.hypot(u, v + 1) < 1.6, ENAMEL[2])
    lay(f, k)


def tailhammer() -> list[Fx]:
    n = 11
    fs = frames(72, 64, n)
    gy, hx = 58, 44
    # (꼬리 뿌리, 휘는 자리, 망치 자리, 자루 각도, 크기)
    keys = [((11, 50), (9, 28), (22, 18), -62, 0.92), ((10, 46), (15, 12), (42, 19), -14, 1), ((9, 40), (23, 32), (hx, 46), 8, 1), ((9, 40), (23, 30), (hx, 46), 8, 1), ((9, 40), (23, 27), (hx, 44), 5, 1),
            ((9, 42), (21, 24), (hx - 2, 38), -8, 1), ((9, 46), (16, 22), (hx - 9, 29), -26, 0.94), ((8, 48), (10, 28), (hx - 21, 27), -44, 0.78), ((6, 50), (7, 36), (hx - 31, 33), -52, 0.52)]
    # (옆으로 가는 거리, 솟는 높이, 크기)
    stones = [(-26, -29, 4.6), (-13, -41, 5.2), (4, -49, 4.4), (15, -39, 5.4), (23, -23, 4.4), (-36, -16, 4.0)]
    for k, f in enumerate(fs):
        t = k - 2
        if t >= 1:  # 패인 땅. 망치가 떠난 뒤에도 남았다가 메워진다
            z = (1, 1, 1, 1, 0.94, 0.84, 0.7, 0.54)[t - 1]
            q = np.hypot((f.X - hx) / (17 * z), (f.Y - gy) / (3.4 * z))
            q = q + 0.24 * (n2(1561, f.X / 3, f.Y / 2) - 0.5)
            f.fill((q < 1) & (f.Y <= gy + 3), P["dirt"][1])
            f.fill((q < 0.72) & (f.Y <= gy + 3), P["dirt"][0])
        if k in (1, 2):  # 휘두른 자리의 바람
            for r, w in ((47, 2.8), (40, 2.0), (33, 1.5)):
                arc = [polar(10, 50, r, d) for d in (np.linspace(-84, -58, 60) if k == 1 else np.linspace(-66, -28, 60))]
                f.put(tube(f, arc, ws(60, spindle(w, 0.7))), WIND[1:], [0, 0.3, 0.55, 0.8])
        if k == 2:
            rays(f, hx, gy - 2, (-90, -18, -162, -40, -140, -4, -176, -62, -118), 27, 5, 0, 7)
        if t >= 1:  # 양옆으로 밀려 나는 흙먼지
            m = (0.7, 1, 1.12, 1.12, 1, 0.86, 0.72, 0.56)[t - 1]
            go = (15, 18, 20, 21.4, 22.4, 23, 23.4, 23.6)[t - 1]
            ps = []
            for s_ in (-1, 1):
                ps += [(hx + s_ * go * 0.98, gy - 2.6 * m, 4.6 * m), (hx + s_ * go * 0.66, gy - 4.4 * m, 5.0 * m if t < 5 else 3.4 * m)]
            puff(f, [(min(max(x, 2 + r * 1.6), 70 - r * 1.6), min(y, gy + 3 - r * 0.7), r) for x, y, r in ps if r > 1], [P["dirt"][2], P["dirt"][3], P["dirt"][4], P["dirt"][5]], 1562 + t % 2, 2)
        if t >= 1:  # 튀는 돌. 꼬리와 망치를 가리지 않게 뒤에서 나온다
            for i, (far, up, s) in enumerate(stones):
                if t == 8 and i % 2:
                    continue
                q = t / 8.6
                x, y = hx + far * (0.45 + 0.55 * q**0.7), gy - 4 + 4 * up * q * (1 - q)
                z = s * (1 if t < 6 else (0.86, 0.72, 0.62)[t - 6])
                rock(f, min(max(x, z + 2), 70 - z), min(y, gy + 1 - z * 0.4), z, i * 40 + t * 33, 1570 + i, P["rock"])
        if k < len(keys):
            base, bend, head, deg, s = keys[k]
            clubtail(f, base, bend, head, deg, s)
    return fs


# ---------- 돌아보는 눈 ----------

def gloomband(f: Fx, cx: float, cy: float, hw: float, hh: float, k: int, fade: float = 0) -> None:
    """옆으로 길게 찢긴 어둠. 양 끝은 가로결로 갈라진다"""
    if hh < 1:
        return
    g = Fx(f.w, f.h)
    row = np.floor(g.Y / 2.2)
    reach = hw * (0.8 + 0.2 * n2(1581 + k % 3, row * 0.9, row * 0 + 3.0))
    x = np.abs(g.X - cx) / reach
    wave = 1 + 0.16 * (noise(g, 1584, 7, 7, k * 5) - 0.5)
    v = 1 - np.maximum(np.abs(g.Y - cy) / (hh * wave * np.sqrt(np.clip(1.04 - x**3.2, 0.0, 1)) + 0.01), x)
    g.put(v, [P["purple"][0], P["night"][1], P["night"][0]], [0, 0.07, 0.17])
    if fade:
        g.cut((noise(g, 1586, 12, 1.6) < fade) & (np.abs(g.Y - cy) > 1.2))
        g.clean(8)
    over(f, g)


def beasteye(f: Fx, cx: float, cy: float, op: float, look: float, slit: float, z: float = 1.0) -> None:
    """커다란 짐승의 눈. op는 뜬 정도, look은 보는 쪽(-1 왼쪽, 1 오른쪽), slit은 눈동자의 폭"""
    R = 27 * z
    x = (f.X - cx) / R
    arch = np.clip(1 - np.abs(x + 0.06) ** 2.1, 0, 1)
    top = cy - 14 * z * op * arch**0.72 + 2.6 * z * x
    low = cy + 10.5 * z * op * arch**0.9 + 2.6 * z * x
    # 비늘 덮인 눈두덩
    k = Fx(f.w, f.h)
    lidarch = np.clip(1 - np.abs(x / 1.17) ** 2.2, 0, 1)
    up = cy - (12.5 + 6 * op) * z * lidarch**0.75 + 2.6 * z * x
    dn = cy + (9 + 5 * op) * z * lidarch**0.8 + 2.6 * z * x
    skin = (f.Y > up) & (f.Y < dn) & (lidarch > 0)
    row = np.floor((f.Y - cy) / (3.4 * z))
    cell_u, cell_v = ((f.X - cx) / (5 * z) + 0.5 * (row % 2)) % 1, ((f.Y - cy) / (3.4 * z)) % 1
    lit = (cy - f.Y) / (17 * z) * 0.9 - x * 0.3
    shade(k, skin, lit, HIDE, [-0.12, 0.42, 0.82, 1.4])
    k.fill(skin & (np.hypot((cell_u - 0.5) * 1.1, cell_v - 0.2) > 0.62), HIDE[0])
    k.fill(skin & (np.abs(f.Y - top + 2.2 * z) < 0.9) & (arch > 0.02), HIDE[3])
    lay(f, k, INK)
    ball = (f.Y > top) & (f.Y < low) & (arch > 0)
    f.fill((f.Y > top - 1.5) & (f.Y < low + 1.2) & (arch > 0), INK)
    f.fill(ball, P["brass"][3])
    f.fill(ball & ((np.abs(x) > 0.72) | (f.Y < top + 2.6 * z)), P["brass"][2])
    ix, iy = cx + look * 8 * z, cy - 1.4 * z + 0.6 * look
    d = np.hypot(f.X - ix, f.Y - iy) / z
    a = np.degrees(np.arctan2(f.Y - iy, f.X - ix))
    grain = n2(1591, a / 9, a * 0)
    f.fill(ball & (d < 12.4), P["lacquer"][0])
    f.fill(ball & (d < 11.4), P["fire"][1])
    f.fill(ball & (d < 9.6 + 1.6 * grain), P["fire"][2])
    f.fill(ball & (d < 5.4 + 3.4 * grain), P["fire"][3])
    f.fill(ball & (np.abs(f.X - ix) < (slit + 1.2) * z * np.sqrt(np.clip(1 - ((f.Y - iy) / (10.8 * z)) ** 2, 0, 1))), P["fire"][4])
    f.fill(ball & (np.abs(f.X - ix) < slit * z * np.sqrt(np.clip(1 - ((f.Y - iy) / (10 * z)) ** 2, 0, 1))), INK)
    f.fill(ball & (f.Y < top + 1.6 * z), P["lacquer"][2])
    f.fill(ball & (np.hypot((f.X - ix + 4.6 * z) / 2.7, (f.Y - iy + 4.2 * z) / 2.1) < z), WHITE)
    f.fill(ball & (np.hypot(f.X - ix - 4.6 * z, f.Y - iy - 4.6 * z) < 1.2 * z), WHITE)


def watchout() -> list[Fx]:
    n = 12
    fs = frames(88, 56, n)
    cx, cy = 44, 28
    # (띠의 반폭, 반높이, 뜬 정도, 보는 쪽, 눈동자 폭, 크기)
    # 다 감은 눈은 풀잎으로 보여 가늘게라도 뜬다
    keys = [(34, 3, None, 0, 0, 1), (42, 10, 0.2, 0, 1.6, 0.7), (43, 15, 0.42, 0, 1.6, 0.82), (43, 18, 1.12, 0, 6.5, 0.9), (43, 18, 1, 0, 2.2, 0.87), (43, 17.5, 0.96, -1, 2.4, 0.86), (43, 17.5, 0.96, -1, 2.0, 0.86),
            (43, 17.5, 1, 0.9, 2.4, 0.86), (43, 17, 0.8, 0.9, 1.8, 0.86), (42, 14, 0.4, 0.4, 1.8, 0.8), (40, 9, 0.18, 0, 1.6, 0.66), (36, 4, None, 0, 0, 1)]
    for k, f in enumerate(fs):
        hw, hh, op, look, slit, z = keys[k]
        gloomband(f, cx, cy, hw, hh, k, 0.44 if k == 11 else 0.24 if k == 10 else 0)
        if op is None:
            continue
        beasteye(f, cx, cy, op, look, slit, z)
        if k == 3:
            for a in (0, 180, 24, 156, -24, -156, 50, 130, -50, -130):
                dash(f, cx, cy, a, 30 - 10 * abs(sin(radians(a))), 43 - 13 * abs(sin(radians(a))), 2.2, FIRE[3:])
    return fs


# 이름, 함수, 초당 프레임, 칸 크기
EFFECTS: list[tuple[str, Callable[[], list[Fx]], int, tuple[int, int]]] = [
    ("alarmbell", alarmbell, 18, (56, 56)),
    ("springbite", springbite, 15, (72, 48)),
    ("magnetpull", magnetpull, 14, (80, 64)),
    ("rocketfire", rocketfire, 14, (96, 72)),
    ("gearspin", gearspin, 16, (64, 64)),
    ("clawmark", clawmark, 15, (56, 64)),
    ("hornblast", hornblast, 14, (80, 56)),
    ("tailhammer", tailhammer, 14, (72, 64)),
    ("watchout", watchout, 12, (88, 56)),
]
