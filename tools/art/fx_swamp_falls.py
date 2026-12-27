"""이무기 늪 둘레 사냥터의 효과 애니메이션. 서당, 잉어 폭포, 갈대밭, 물레방앗간의 열하나 → fx_swamp.py가 fx10.png로 묶는다

- 형식과 화풍은 fx_foes.py와 같다. 한 줄에 효과 하나, 반투명 없음.
- 방향이 있는 효과는 왼쪽에서 오른쪽으로 친다.
- 물건(회초리, 도장, 갈댓잎, 소매, 방아, 눈물, 쌀자루)에만 외곽선을 두른다. 물, 번개, 빛, 가루는 외곽선이 없다.
"""
from __future__ import annotations

import sys
from math import cos, pi, radians, sin
from pathlib import Path
from typing import Callable, Sequence

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fx import FIRE, WHITE, Fx, Pt, bez, dense, holes, noise, polar, spindle, ws  # noqa: E402
from fx_foes import FOAM, WATER, WIND, frames, lay, n2, puff, shade, strip, tube, turn  # noqa: E402
from fx_pass import loop, over, sickle  # noqa: E402
from fx_vale import fan, leaflet, shape, spin  # noqa: E402
from pix import INK, PAL as P  # noqa: E402

CANE = [P["dirt"][1], P["dirt"][3], P["dirt"][5], P["paper"][3]]
WELT = [P["red"][0], P["red"][1], P["red"][2], P["red"][3], P["glow"][0], WHITE]
STAMP = [P["red"][0], P["red"][1], P["red"][2], P["red"][3]]
WOOD = [P["dirt"][0], P["dirt"][1], P["dirt"][2], P["dirt"][3], P["dirt"][4]]
GILT = [P["brass"][0], P["brass"][1], P["brass"][2], P["brass"][3], P["fire"][4]]
GILT_BACK = [P["dirt"][0], P["brass"][0], P["brass"][0], P["brass"][1], P["brass"][2]]
VOLT = [P["blue"][1], P["blue"][2], P["blue"][3], P["foxfire"][2], P["foxfire"][3], WHITE]
VOLT_BACK = [P["blue"][0], P["blue"][1], P["blue"][2], P["blue"][3]]
REED = [P["leaf"][1], P["grass"][3], P["grass"][5], P["paper"][2], P["paper"][3], WHITE]
FLOSS = [P["paper"][0], P["paper"][1], P["paper"][3], WHITE]
CLOTH = [P["steel"][2], P["steel"][3], P["steel"][4], WHITE]
HEM = [P["night"][0], P["night"][1], P["steel"][0]]
TEAR = [P["blue"][2], P["blue"][3], P["foxfire"][2], P["foxfire"][3], WHITE]
EARTH = [P["dirt"][1], P["dirt"][3], P["dirt"][4], P["dirt"][5]]
FLOUR = [P["ivory"][1], P["ivory"][2], P["ivory"][3], WHITE]


# ---------- 도구 ----------

def rim(on: np.ndarray, dx: int, dy: int) -> np.ndarray:
    """(dx, dy) 쪽이 빈 가장자리 한 겹"""
    return on & ~np.roll(on, (-dy, -dx), (0, 1))


def puddle(f: Fx, x: float, y: float, rx: float, ry: float, ramp: Sequence[str]) -> None:
    """바닥에 고인 납작한 물. 윗면의 왼쪽에 윤기가 돈다"""
    if rx < 1.5:
        return
    for c, dx, dy, z in ((ramp[0], 0, 0, 1.0), (ramp[1], 0, -0.5, 0.86), (ramp[2], -rx * 0.12, -0.7, 0.62), (ramp[3], -rx * 0.24, -0.9, 0.34)):
        f.fill(np.hypot((f.X - x - dx) / (rx * z), (f.Y - y - dy) / (ry * z)) < 1, c)


def bead(f: Fx, x: float, y: float, r: float, deg: float, ramp: Sequence[str] = TEAR, edge: str | None = P["blue"][1], tail: float = 2.4) -> None:
    """날아가는 물방울. deg는 나아가는 쪽"""
    p = dense([(x, y), polar(x, y, r * tail, deg + 180)])
    k = Fx(f.w, f.h)
    k.put(tube(k, p, ws(len(p), lambda t: r * (1 - t) ** 0.8 + 0.3)), ramp[:4], [0, 0.2, 0.42, 0.66])
    lay(f, k, edge)
    if r > 1.8:
        f.px(x - r * 0.4, y - r * 0.4, WHITE)


# ---------- 회초리 ----------

def cane(f: Fx, x: float, y: float, ln: float, deg: float, bend: float, z: float = 1.0) -> None:
    """마디가 있는 가는 회초리. (x, y)는 손잡이 끝, bend는 끝이 뒤처져 휘는 정도"""
    tip = polar(x, y, ln, deg)
    mid = polar(*polar(x, y, ln * 0.6, deg), bend, deg + 90)
    p = dense(bez((x, y), mid, tip, 80))
    on, _, s, lit = strip(f, p, ws(len(p), lambda t: (1.9 - 1.0 * t) * z))
    k = Fx(f.w, f.h)
    shade(k, on, lit, CANE, [-0.1, 0.35, 0.8])
    k.fill(on & ((s % 11) < 1.2) & (s > 12), CANE[0])
    k.fill(on & (s < 11 * z), P["red"][1])
    k.fill(on & (s < 11 * z) & (lit > 0.4), P["red"][2])
    lay(f, k)


def welt(f: Fx, x0: float, y0: float, x1: float, y1: float, w: float, hot: int) -> None:
    """맞은 자리에 부푸는 줄. hot이 크면 갓 맞아 희다"""
    p = bez((x0, y0), ((x0 + x1) / 2, (y0 + y1) / 2 + 1.5), (x1, y1), 120)
    f.put(tube(f, p, ws(120, spindle(w, 0.6))), WELT[: 3 + hot], [0, 0.2, 0.4, 0.56, 0.7, 0.82])


def caneswish() -> list[Fx]:
    n = 10
    fs = frames(64, 48, n)
    # 세 자국: (왼쪽 끝, 오른쪽 끝). 나란하되 조금씩 어긋난다
    marks = [((19, 16), (58, 9)), ((15, 28), (56, 21)), ((20, 40), (60, 33))]
    hits = (1, 3, 5)
    for k, f in enumerate(fs):
        for (a, b), h in zip(marks, hits):
            t = k - h
            if t < 0:
                continue
            if k < 7:
                w, hot, q = ((4.6, 3, 0), (3.6, 2, 0), (3.2, 1, 0), (3.0, 1, 0), (2.8, 1, 0), (2.8, 1, 0))[t]
            else:  # 양 끝부터 가라앉는다
                w, hot, q = ((2.6, 1, 0.06), (2.2, 0, 0.18), (1.7, 0, 0.32))[k - 7]
            pa = (a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q)
            pb = (b[0] - (b[0] - a[0]) * q, b[1] - (b[1] - a[1]) * q)
            welt(f, *pa, *pb, w, hot)
        if k in (0, 2, 4):  # 치켜든 회초리와 내려오는 바람 결
            (a, b) = marks[k // 2]
            hx, hy = 5, (27, 31, 43)[k // 2]
            up = (-24, -38, -44)[k // 2]
            for r, w in ((52, 2.6), (43, 1.9), (34, 1.4)):
                arc = [polar(hx, hy, r, d) for d in np.linspace(up - 26, up + 22, 60)]
                arc = [q for q in arc if q[1] > 3 and q[0] < 61]
                if len(arc) > 12:
                    f.put(tube(f, arc, ws(len(arc), spindle(w, 0.75))), WIND[1:], [0, 0.3, 0.55, 0.8])
            cane(f, hx, hy, (44, 42, 46)[k // 2], up, -5)
        if k in hits:
            (a, b) = marks[k // 2]
            deg = float(np.degrees(np.arctan2(b[1] - a[1], b[0] - a[0])))
            cx, cy = (a[0] + b[0]) / 2 + 4, (a[1] + b[1]) / 2
            fan(f, cx, cy, [(d + deg, r) for d, r in ((-90, 9), (90, 9), (-50, 11), (130, 10), (50, 10), (-130, 10))], 2.6, FIRE[4:], 0, 0.35)
            cane(f, 4, a[1] + 2.5, 52, deg, 3)
        if k == 6:  # 거두어들인다
            cane(f, 4, 44, 30, -62, -3, 0.9)
        if k == 7:
            cane(f, 4, 44, 19, -72, -2, 0.66)
    for x, y, s, k in ((57, 28, 3, 6), (18, 19, 3, 6), (38, 12, 3, 7), (48, 37, 3, 7)):
        fs[k].spark(x, y, s, [WELT[2], WELT[4], WHITE])
    return fs


# ---------- 참 잘한 도장 ----------

def bloom_line(cx: float, cy: float, r: float, dent: float, rot: float = -90, lobes: int = 5) -> list[Pt]:
    """꽃잎이 둥글게 부푼 꽃 테두리"""
    out = []
    for a in np.linspace(0, 360, 260):
        q = abs(sin(radians(a * lobes / 2)))
        out.append(polar(cx, cy, r * (1 - dent + dent * q**0.62), a + rot + 180 / lobes))
    return out


def blossom(f: Fx, cx: float, cy: float, r: float, wear: float = 0) -> None:
    """붉은 인주로 찍힌 꽃. wear만큼 인주가 바래 벗겨진다"""
    k = Fx(f.w, f.h)
    outer = bloom_line(cx, cy, r, 0.26)
    k.put(tube(k, outer, [2.3] * len(outer)), STAMP[:3], [0, 0.24, 0.42])
    k.fill((tube(k, outer, [1.0] * len(outer)) > 0) & (k.X + k.Y < cx + cy - r * 0.5), STAMP[3])
    for i in range(5):  # 안쪽의 속이 찬 꽃잎 다섯. 테두리와의 사이는 비워 몸이 비친다
        a = -90 + 72 * i
        x, y = polar(cx, cy, r * 0.36, a)
        d = np.hypot(k.X - x, k.Y - y) / (r * 0.215)
        k.fill(d < 1, STAMP[1])
        k.fill(d < 0.82, STAMP[2])
        k.fill((d < 0.7) & (k.X - x + k.Y - y < -0.8), STAMP[3])
    d = np.hypot(k.X - cx, k.Y - cy)
    k.fill(d < r * 0.13 + 0.6, P["brass"][3])
    if wear:
        k.cut(holes(k, 1311, 4.4) < wear)
        k.clean(6)
    over(f, k)


def stamper(f: Fx, x: float, y: float, z: float, deg: float = 0) -> None:
    """옻칠한 나무 도장. (x, y)는 찍는 면의 가운데"""
    k = Fx(f.w, f.h)
    at = lambda pts: shape(k, spin([(x + u * z, y + v * z) for u, v in pts], (x, y), deg))  # noqa: E731
    u, v = turn(k, x, y, deg)
    u, v = u / z, v / z
    neck = at([(-4, -10), (-3, -17), (3, -17), (4, -10)])
    knob = np.hypot(u / 6.6, (v + 21.5) / 6.2) < 1
    top = at([(-13, -7), (-10, -11), (10, -11), (13, -7)])
    block = at([(-13, -8), (13, -8), (13, -1.5), (-13, -1.5)])
    foot = at([(-12, -2.5), (12, -2.5), (12, 0.8), (-12, 0.8)])
    for on, base in ((neck, 0.1), (knob, 0.25), (block, 0.0), (top, 0.4)):
        shade(k, on, base - u / 16 - (v + 21.5) * 0.06 * (on is knob), WOOD, [-0.42, -0.1, 0.25, 0.62])
    k.fill(block & (np.abs(v + 6) < 0.8), P["brass"][2])
    k.fill(foot, STAMP[1])
    k.fill(foot & (u < -2), STAMP[2])
    lay(f, k)


def goodmark() -> list[Fx]:
    n = 11
    fs = frames(64, 64, n)
    cx, cy = 32, 35
    grow = {2: 20.5, 3: 18.5, 4: 19, 5: 19, 6: 19, 7: 19, 8: 19, 9: 19}
    for k, f in enumerate(fs):
        for born in (2, 4):  # 꽃 모양 그대로 퍼지는 고리
            t = k - born
            if (born == 4) <= t <= 4:
                r = (22, 25.5, 28, 29.4, 30)[t] - (born == 4) * 0.4
                w = (2.6, 2.2, 1.8, 1.4, 1.0)[t]
                p = bloom_line(cx, cy - 4 + (cy - 32), r, 0.14)
                p = [(x, min(y, 61)) for x, y in p]
                if t < 3:
                    f.put(tube(f, p, [w] * len(p)), FIRE[4:], [0, 0.36, 0.66])
                else:  # 꽃잎 마디마다 끊겨 잦아든다
                    m, keep = len(p) // 5, (0.34, 0.2)[t - 3]
                    for i in range(5):
                        c = i * m + m // 2
                        seg = p[int(c - m * keep) : int(c + m * keep)]
                        f.put(tube(f, seg, ws(len(seg), spindle(w + 0.4, 0.5))), FIRE[4:], [0, 0.36, 0.66])
        if k in grow:
            blossom(f, cx, cy, grow[k] * 0.98, {8: 0.36, 9: 0.55}.get(k, 0))
        if k == 0:
            for dx, ln in ((-15, 11), (15, 11), (-9, 7), (9, 7)):
                p = dense([(cx + dx, 3), (cx + dx, 3 + ln)])
                f.put(tube(f, p, ws(len(p), spindle(1.4, 0.7))), WIND[1:], [0, 0.3, 0.55, 0.8])
            stamper(f, cx, 32, 1.05, -8)
        if k == 1:
            fan(f, cx, cy + 6, [(a, r) for a, r in ((0, 29), (180, 29), (-28, 27), (208, 27), (28, 24), (152, 24), (62, 20), (118, 20), (90, 21))], 4.2, FIRE[2:], 0, 0.5)
            stamper(f, cx, cy + 8, 1.16)
        if k == 2:
            stamper(f, cx + 5, 26, 0.92, 12)
        if k == 3:
            stamper(f, cx + 13, 17, 0.58, 24)
        if k == 4:
            stamper(f, cx + 19, 10, 0.3, 32)
    for i in range(5):  # 마지막에는 꽃잎 다섯 장으로 남아 흩어진다
        a = -90 + 72 * i
        x, y = polar(cx, cy, 19, a + 8)
        leaflet(fs[10], *polar(x, y, 5, a + 160), 10, 3.4, a - 20, lambda t: np.sin(pi * np.clip(t, 0, 1) ** 1.3) ** 0.7, STAMP, 1)
    for k, pts in ((3, ((8, 20), (55, 44))), (5, ((54, 14), (9, 45))), (7, ((12, 12), (52, 52)))):
        for x, y in pts:
            fs[k].spark(x, y, 4, FIRE[3:])
    return fs


# ---------- 폭포 ----------

def falls() -> list[Fx]:
    n = 11
    fs = frames(72, 88, n)
    cx, gy = 36, 84
    wide = (11, 14, 16, 18, 18.5, 18, 18.5, 17.5, 15, 0, 0)
    foot = (36, 72, 99, 99, 99, 99, 99, 99, 99, 99, 0)
    top = (4, 4, 4, 4, 4, 4, 4, 4, 18, 44, 0)
    split = (0, 0, 0, 46, 49, 50, 50, 49, 47, 44, 0)
    wing = (0, 0, 0.6, 1.0, 1.08, 1.0, 1.06, 0.95, 0.84, 0.72, 0)
    for k, f in enumerate(fs):
        if wide[k]:
            dx = f.X - cx + (noise(f, 1321, 9, 16, 0, -k * 11) - 0.5) * 3
            hw = wide[k] + 1.4 * np.sin(f.Y / 8.5 - k * 2.1) * np.clip(f.Y / 40, 0, 1) + 5 * np.clip((f.Y - 62) / 22, 0, 1) ** 2
            if split[k]:  # 머리에 부딪힌 물은 우산처럼 바깥으로 벌어져 흘러내린다. 폭이 그대로면 돌문으로 보인다
                r = np.clip((gy - f.Y) / split[k], 0, 1)
                hw = hw + (6 + 5 * (n2(1336, (f.Y - k * 13) / 8, np.sign(dx) * 5.0) - 0.5)) * (1 - r**2) ** 0.6
            q = dx / hw
            on = (np.abs(q) < 1) & (f.Y <= gy)
            if k < 8:  # 물마루에서 둥글게 넘어온다
                on &= f.Y > top[k] + 7 * np.abs(q) ** 2.4
            else:  # 물이 끊겨 꼬리가 가닥으로 떨어진다
                on &= f.Y > top[k] + 20 * n2(1322, dx / 3.4, dx * 0) + 6 * q**2
            if k < 2:
                on &= f.Y < foot[k] - 13 * np.abs(q) ** 1.6 + 9 * (n2(1323, dx / 4 + k, dx * 0) - 0.5)
            # 떨어지는 물결: 가운데가 처진 혀가 층층이 내려온다. 세로 결만 두면 창살로 보인다
            y = f.Y - k * 13
            lane = n2(1324, dx / 2.1, y / 30)
            strand = n2(1326, dx / 1.25, y / 15)
            tongue = ((-y - 9 * np.cos(q * 1.5) - 15 * lane) / 25) % 1  # 앞머리는 희고 뒤로 길게 옅어진다
            v = 0.24 + 0.5 * np.clip(1 - tongue * 1.9, 0, 1) + 0.34 * (lane - 0.5) + 0.3 * (strand - 0.5) - 0.14 * q - 0.12 * np.abs(q) ** 3
            v = v + 0.34 * np.clip((15 - f.Y) / 11, 0, 1)
            k_ = Fx(72, 88)
            shade(k_, on, v, WATER[1:], [0.14, 0.36, 0.56, 0.74])
            k_.fill(rim(on, 1, 0) & (f.Y > 12), WATER[1])
            k_.fill(rim(on, -1, 0) & (f.Y > 9), WATER[4])
            if split[k]:  # 아래에서부터 두 갈래로 갈라져 몸이 드러난다
                h = split[k]
                r = np.clip((gy - f.Y) / h, 0, 1)
                # 안쪽 가장자리는 흘러내리는 가닥으로 들쭉날쭉하다. 매끈한 곡선에 흰 테를 두르면 돌문으로 보인다
                fray = n2(1329, (f.Y - k * 13) / 7, np.sign(dx) * 9.0) - 0.5
                gw = (8 if k == 3 else 11) * np.sqrt(1 - r**2.6) + 6 * fray * np.clip((1 - r) * 5, 0, 1)
                d = np.abs(f.X - cx)
                gap = (d < gw) & (f.Y > gy - h + 9 * n2(1330 + k, f.X / 2.2, f.X * 0) - 2)
                k_.cut(gap)
                k_.clean(24)
                left = k_.a[..., 3] > 0
                k_.fill(left & (rim(left, 1, 0) | rim(left, -1, 0)) & (d < 16) & (fray < 0.12) & (f.Y > gy - h), WATER[4])
            k_.clean(10)
            over(f, k_)
            if split[k]:  # 머리에 부딪혀 부서지는 물. 양옆으로 튀어 갈라지는 까닭이 보인다
                h = split[k]
                m = (0.8, 1, 1.08, 0.98, 1.05, 0.7)[k - 3]
                for s in (-1, 1):
                    far, up = ((21, 1), (25, 6), (27, 2))[(k + (s > 0)) % 3]  # 좌우가 엇갈려 튄다
                    bead(f, cx + s * far, gy - h + 2 - up, 2.0, -40 if s > 0 else 220, WATER[2:], None, 2.2)
                # 거품은 가운데가 높고 양옆이 처진다. 나란하면 들보로 보인다
                puff(f, [(cx + d_ * m, gy - h + v_ + 1.2 * sin(k * 2.4 + d_), r_ * m) for d_, v_, r_ in ((-13, 9, 2.4), (13.5, 8.5, 2.2), (-9, 4.6, 3.0), (9.5, 4.4, 3.2), (-4.5, 0.8, 3.6), (4.5, 0.4, 3.9), (0, -2, 3.7))], FOAM, 1331 + k % 2, 2)
        if k < 8:  # 물마루에서 부서지는 거품. 위가 반듯하면 기둥으로 보인다
            m = (0.8, 1, 1, 1, 1, 1, 1, 0.8)[k]
            w = wide[k] / 18
            puff(f, [(cx + d * w, 8 + h + 0.8 * sin(k * 2 + d), r * m) for d, h, r in ((-15, 3, 3.6), (14, 3, 3.8), (-8, 0, 4.4), (7, 0.4, 4.6), (0, -0.6, 4.4), (-19, 6, 2.2), (18.5, 6.4, 2.4))], FOAM, 1328 + k % 2, 2)
        if k == 0:
            for x, y, r in ((30, 41, 1.8), (43, 38, 1.5), (37, 46, 2.2)):
                bead(f, x, y, r, 90, WATER[2:], None)
        if wing[k]:  # 바닥에서 좌우로 갈라져 솟는 물보라
            m = wing[k]
            for side in (-1, 1):
                for x0, reach, high, end, w in ((7, 32, 46, 20, 9), (12, 31, 24, 7, 6.5)):  # 두 겹의 물날개
                    wob = 1 + 0.08 * sin(k * 2.3 + high + side)
                    q = m**0.4
                    sickle(f, (cx + side * x0, gy), (cx + side * (x0 + 6), gy - high * m * wob), (cx + side * reach * q, gy - end * m * wob), w * m, 0, 1, WATER[1:], (0, 0.2, 0.42, 0.62, 0.8))
                    bead(f, cx + side * (reach * q - 4 - (k % 2) * 3), gy - (end + 9 + (k % 2) * 4) * m * wob, 1.9, -50 if side > 0 else 230, WATER[2:], None, 2)
            ps = [(cx + s * d * (0.72 + 0.28 * m), gy - 3 - h * m, r * (0.7 + 0.3 * m)) for s in (-1, 1) for d, h, r in ((14, 2, 5), (22, 1, 4.4), (29, 0, 3.4), (8, 0, 3.4))]
            puff(f, ps, FOAM, 1325 + k % 2, 2)
    # 끝: 갈라진 두 물이 옆으로 밀려가 납작하게 고인다
    f = fs[10]
    for s in (-1, 1):
        puddle(f, cx + s * 20, gy - 1.5, 12, 2.6, [WATER[2], WATER[3], WATER[4], WHITE])
        puff(f, [(cx + s * 27, gy - 3.4, 2.8), (cx + s * 23, gy - 3, 2.0)], FOAM, 1327, 1)
        bead(f, cx + s * 14, 66, 1.8, 90, WATER[2:], None)
        bead(f, cx + s * 25, 73, 1.6, 90, WATER[2:], None)
    return fs


# ---------- 용오름 ----------

def dragonhead(f: Fx, x: float, y: float, z: float, deg: float, side: int, ramp: Sequence[str]) -> None:
    """금빛 용의 옆얼굴. (x, y)는 목이 붙는 자리, side는 보는 쪽(1 오른쪽)"""
    def go(pts: Sequence[Pt]) -> list[Pt]:
        return spin([(x + side * u * z, y + v * z) for u, v in pts], (x, y), deg * side)

    k = Fx(f.w, f.h)
    for a, b, c, w in (((-1, -1), (-7, -6), (-13, -5), 3.2), ((-2, 1), (-9, 0), (-14, 2.5), 3.4), ((-1, 3), (-7, 5), (-10, 9.5), 3.0)):  # 갈기
        p = go(bez(a, b, c, 40))
        k.put(tube(k, p, ws(40, lambda t: w * z * (1 - t) ** 0.8 + 0.3)), [ramp[0], ramp[1], ramp[2]], [0, 0.25, 0.6])
    lay(f, k, ramp[0])
    k = Fx(f.w, f.h)
    for a, b, c, w in (((1, -5), (-3, -11), (-10, -12.5), 1.7), ((4, -5), (2, -12), (-3, -16.5), 1.8)):  # 사슴뿔
        p = go(bez(a, b, c, 40))
        k.put(tube(k, p, ws(40, lambda t: w * z * (1 - 0.65 * t))), [ramp[2], ramp[3], ramp[4]], [0, 0.35, 0.7])
    lay(f, k, ramp[0])
    k = Fx(f.w, f.h)
    jaw = shape(k, go([(-3, 2), (3, 2), (8, 3.8), (13, 6.2), (15, 5.2), (15.4, 7), (12.6, 9.4), (6, 8.6), (0, 6.5)]))
    maw = shape(k, go([(2, 0), (14, 0), (13, 6.5), (4, 4.5)]))
    skull = shape(k, go([(-4, -4.5), (0, -7), (4.5, -7), (7.5, -4.6), (12, -4.4), (14.6, -6), (17.6, -4.2), (17.2, -0.8), (13, 0.8), (7.5, 1.4), (4, 3.4), (-3, 4.5)]))
    k.fill(maw, P["red"][0])
    k.fill(jaw, ramp[1])
    k.fill(jaw & rim(jaw, 0, -1), ramp[3])
    k.fill(skull, ramp[2])
    v = (f.Y - y) * cos(radians(deg)) - (f.X - x) * sin(radians(deg))
    k.fill(skull & (v < -2.4 * z), ramp[3])
    k.fill(skull & rim(skull, 0, -1), ramp[4])
    k.fill(skull & rim(skull, 0, 1), ramp[1])
    lay(f, k, ramp[0])
    if z > 0.6:
        for u, v_, c in ((5.5, -3.4, INK), (6.4, -3.4, WHITE), (5.2, -4.6, ramp[0]), (6.4, -4.8, ramp[0]), (15.6, -3.0, ramp[0]), (12.6, 1.4, WHITE), (12.4, 2.4, WHITE), (9.4, 2.0, WHITE)):
            f.px(*go([(u, v_)])[0], c)
        for a, b, c in (((16, -1), (21, 2), (20, 8)), ((8, 8), (6, 12), (9, 14))):  # 수염
            p = go(bez(a, b, c, 30))
            f.fill(tube(f, p, [0.75] * 30) > 0, ramp[4])


def dragonbody(f: Fx, pts: Sequence[Pt], wid: Sequence[float], ramp: Sequence[str], phase: float) -> None:
    """비늘이 도는 금빛 몸통. 등줄기를 따라 갈기가 선다"""
    on, u, s, lit = strip(f, pts, wid)
    p = np.array(pts, float)
    d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    g = Fx(f.w, f.h)
    for at in np.arange(3, d[-1] - 2, 6.5):
        i = int(np.searchsorted(d, at))
        if i >= len(p) or wid[i] < 1.8:
            continue
        x, y = p[i][0], p[i][1] - wid[i] * 0.7
        back = -np.sign(p[min(i + 3, len(p) - 1)][0] - p[max(i - 3, 0)][0]) or 1
        seg = dense([(x, y), (x + back * 2.6, y - 4.0)])
        g.put(tube(g, seg, ws(len(seg), lambda t: 1.8 * (1 - t) ** 0.7)), [ramp[1], ramp[3]], [0, 0.4])
    lay(f, g, ramp[0])
    k = Fx(f.w, f.h)
    shade(k, on, lit, ramp[1:], [-0.05, 0.4, 0.82])
    r = np.arcsin(np.clip(u, -1, 1)) * 0.8
    a, b = ((s + phase) / 5.2 + r) % 1, ((s + phase) / 5.2 - r) % 1
    k.fill(on & ((a < 0.18) | (b < 0.18)) & (lit > -0.05), ramp[1])
    lay(f, k, ramp[0])


def goldscale(f: Fx, x: float, y: float, s: float, deg: float) -> None:
    """떨어져 나온 금빛 비늘"""
    u, v = turn(f, x, y, deg)
    half = s * np.where(u < 0, np.clip(1 + u / (s * 1.3), 0, 1) ** 0.8, np.sqrt(np.clip(1 - (u / (s * 0.9)) ** 2, 0, 1)))
    on = (np.abs(v) < half * 0.95) & (half > 0.3)
    k = Fx(f.w, f.h)
    k.fill(on, GILT[3])
    k.fill(on & (np.hypot(u + s * 0.35, v) > s * 0.86), GILT[1])
    k.fill(on & (np.abs(v) < 0.55) & (u < s * 0.3), GILT[4])
    lay(f, k, GILT[0])


def dragonup() -> list[Fx]:
    n = 12
    fs = frames(88, 96, n)
    cx, gy = 44, 88
    # (몸의 꼬리 끝, 머리 끝, 물기둥의 꼭대기, 물기둥 굵기)
    keys = [(0, 0, 74, 0.6), (0, 0.14, 58, 0.8), (0, 0.32, 40, 0.95), (0, 0.52, 26, 1), (0, 0.78, 14, 1), (0.02, 0.89, 8, 1), (0.04, 0.96, 6, 1), (0.08, 1.0, 6, 1), (0.34, 1.0, 14, 0.92), (0.66, 1.0, 36, 0.8), (0.86, 1.0, 66, 0.6), (0, 0, 0, 0)]
    turns, last = 2.0, 72

    def path(t: float) -> tuple[float, float, float]:
        a = radians(last + 360 * turns * (1 - t))
        rx = 27 - 13 * t
        # 앞으로 도는 몸통이 얼굴이 아니라 가슴께를 지나도록 아래에서는 낮게 감는다
        return cx - 5 * t + rx * cos(a), gy - 8 - 60 * t**1.45 + 1.5 * sin(a), sin(a)

    for k, (lo, hi, crest, thick) in enumerate(keys):
        f = fs[k]
        back: list[tuple[list[Pt], list[float]]] = []
        front: list[tuple[list[Pt], list[float]]] = []
        if hi:
            seg: list[Pt] = []
            wid: list[float] = []
            was = None
            for t in np.linspace(lo, hi, max(20, int(520 * (hi - lo)))):
                x, y, s = path(t)
                now = s > 0
                if was is not None and now != was:
                    (front if was else back).append((seg, wid))
                    seg, wid = seg[-6:], wid[-6:]
                seg.append((x, y))
                wid.append(0.6 + 5.0 * min(1, (t - lo) * 3.2 + (0 if lo < 0.3 else 0.25)) ** 0.7)
                was = now
            (front if was else back).append((seg, wid))
        if k < 10:  # 물이 솟는 자리의 고리
            r = (15, 20, 24, 27, 28, 28, 28, 28, 27, 25)[k]
            loop(f, cx, gy, r, r * 0.17, 2.1, [WATER[2], WATER[4]], [0, 0.46], 180, 360)
        for s_, w_ in back:
            if len(s_) > 6:
                dragonbody(f, s_, [q * 0.86 for q in w_], GILT_BACK, k * 3)
        hx, hy, hs = path(hi) if hi else (0, 0, 0)
        if hi and hs <= 0:
            dragonhead(f, hx, hy, 0.86, -8, -1, GILT_BACK)
        if thick:  # 비스듬히 감기며 오르는 물기둥
            hw = thick * (11.5 + 3 * np.clip(1 - (gy - f.Y) / 16, 0, 1) ** 2 + 2.5 * np.clip((f.Y * -1 + crest + 26) / 26, 0, 1)) + 1.2 * np.sin(f.Y / 5 + k * 2)
            q = (f.X - cx - 1.6 * np.sin(f.Y / 13 + k * 0.9)) / hw
            on = (np.abs(q) < 1) & (f.Y <= gy) & (f.Y > crest + 8 * np.abs(q) ** 1.5 + 6 * (n2(1332 + k, f.X / 3, f.X * 0) - 0.4))
            band = ((f.Y / 18 + np.arcsin(np.clip(q, -1, 1)) * 0.36 + k * 0.42 + 0.24 * noise(f, 1333, 8)) % 1)
            # 물띠 사이가 비어 안에 선 몸이 비친다. 밑동과 꼭대기는 물이 모여 메워진다
            wall = np.abs(q) > 0.74 + 0.1 * np.sin(f.Y / 4 + k * 2)  # 양옆의 물벽은 이어져야 기둥으로 읽힌다
            whole = on.copy()
            on &= (band < 0.5) | (f.Y > gy - 9) | (f.Y < crest + 12) | wall
            g = Fx(88, 96)
            shade(g, on, np.where(band < 0.3, 0.92 - band * 1.1, 0.62 - 1.1 * (band - 0.3)) - 0.2 * q, WATER[1:], [0.12, 0.34, 0.56, 0.78])
            g.fill(rim(whole, -1, 0) & on, WATER[4])
            g.clean(8)
            if k >= 8:
                g.cut(holes(g, 1334, 6) < (0.26, 0.42, 0.5)[k - 8])
                g.clean(12)
            over(f, g)
        for s_, w_ in front:
            if len(s_) > 6:
                dragonbody(f, s_, w_, GILT, k * 3)
        if hi and hs > 0:
            z = {9: 0.86, 10: 0.62}.get(k, 1.0)
            up = {9: 5, 10: 9}.get(k, 0)
            if k == 7:  # 꼭대기에서 크게 운다
                fan(f, hx + 10, hy - 3, [(a, r) for a, r in ((-150, 27), (-110, 17), (-60, 17), (-20, 27), (22, 26), (60, 24))], 4, GILT[2:] + [WHITE], 0, 0.62)
            dragonhead(f, min(hx, 88 - 23 * z), max(hy - up, 19 * z), z, -14, 1, GILT)
        if 0 < k < 11:  # 밑동의 물거품과 앞쪽 고리
            m = (0, 0.7, 0.9, 1, 1.05, 1, 1.05, 1, 0.9, 0.7, 0.45)[k]
            puff(f, [(cx + d * (0.7 + 0.3 * m), gy - 2 - h, r * m) for d, h, r in ((-19, 0, 3.4), (18, 0, 3.6), (-11, 2, 4.8), (11, 2, 4.6), (0, 0, 4.6))], FOAM, 1335 + k % 2, 2)
        if k < 10:
            loop(f, cx, gy, r, r * 0.17, 2.1, [WATER[2], WATER[4]], [0, 0.46], 0, 180)
        if k == 0:
            fan(f, cx, gy - 1, [(a, q) for a, q in ((-90, 30), (-62, 22), (-118, 22), (-35, 17), (-145, 17))], 4, GILT[1:] + [WHITE], 5, 0.1)
    # 꼬리부터 비늘로 흩어진다: (나오는 프레임, x, y, 옆으로, 크기)
    for i, (born, x, y, vx, s) in enumerate(((8, 24, 74, -2.4, 3.2), (8, 62, 70, 2.2, 3.0), (8, 36, 62, -1.6, 2.8), (9, 60, 52, 2.6, 3.2), (9, 27, 48, -2.0, 3.0), (9, 45, 40, 1.0, 2.8), (10, 54, 28, 2.4, 3.0), (10, 33, 25, -2.2, 3.0), (11, 44, 13, 0, 3.0))):
        for k in range(born, n):
            t = k - born
            goldscale(fs[k], x + vx * t, y - 3.4 * t, (s + 0.9) * (1 - 0.08 * t), i * 50 + t * 50)
    f = fs[11]
    puddle(f, cx - 12, gy - 0.5, 12, 2.4, [WATER[2], WATER[3], WATER[4], WHITE])
    puddle(f, cx + 16, gy - 0.5, 8, 2.0, [WATER[2], WATER[3], WATER[4], WHITE])
    return fs


# ---------- 전기 고리 ----------

def arc_path(cx: float, cy: float, rx: float, ry: float, tilt: float, a0: float, a1: float, seed: int, amp: float) -> list[Pt]:
    """들쭉날쭉한 번개 고리. 마디 길이와 꺾임이 고르면 톱날로 보여 저마다 다르게 둔다"""
    g = np.random.default_rng(seed)
    pts, a, side = [], a0, 1
    while a < a1:
        j = side * amp * g.uniform(0.35, 1.0)
        x, y = polar(0, 0, 1, a)
        pts.append((cx + (rx + j * 0.5) * x, cy + ry * y + tilt * x + j))
        a += g.choice([15, 22, 34, 46])
        side = -side if g.random() < 0.8 else side
    x, y = polar(0, 0, 1, a1)
    return pts + [(cx + rx * x, cy + ry * y + tilt * x)]


def zap(f: Fx, pts: Sequence[Pt], w: float, ramp: Sequence[str]) -> None:
    p = dense(pts, 0.4)
    if len(p) > 3:
        th = [i / len(ramp) * 0.9 for i in range(len(ramp))]
        f.put(tube(f, p, ws(len(p), lambda t: w * (0.75 + 0.25 * sin(t * 21)))), ramp, th)


def fork(f: Fx, x: float, y: float, deg: float, ln: float, w: float, seed: int, ramp: Sequence[str]) -> None:
    """바깥으로 튀는 짧은 번개"""
    g = np.random.default_rng(seed)
    pts, side = [(x, y)], 1 if g.random() < 0.5 else -1
    for i in range(1, 4):
        q = polar(x, y, ln * i / 3, deg)
        pts.append(polar(*q, side * ln * 0.17 * (i < 3), deg + 90))
        side = -side
    p = dense(pts, 0.4)
    f.put(tube(f, p, ws(len(p), lambda t: w * (1 - t) ** 0.6 + 0.35)), ramp, [i / len(ramp) * 0.9 for i in range(len(ramp))])


def sparkcoil() -> list[Fx]:
    n = 11
    fs = frames(64, 64, n)
    cx = 32
    # 고리마다 (높이, 품, 기울기, 나오는 프레임)
    hoops = [(51, 21, 3, 0), (38, 24, -4, 1), (25, 22, 4, 2), (13, 16, -3, 3)]
    squeeze = (1, 1, 1, 1, 0.78, 0.94, 0.8, 0.94, 1.06, 1.12, 1.16)
    for k, f in enumerate(fs):
        m = squeeze[k]
        live = [(y, rx, tl, b, i) for i, (y, rx, tl, b) in enumerate(hoops) if k >= b]
        if k < 8:
            for half in (0, 1):
                for y, rx, tl, b, i in live:
                    r = min(rx * m, 27)
                    a0, a1 = (180, 360) if half == 0 else (0, 180)
                    if k == b:  # 감기 시작할 때는 앞쪽에서 달려 나간다
                        a0, a1 = (180, 250) if half == 0 else (20, 180)
                    p = arc_path(cx, y, r, 6.2, tl, a0, a1, 1340 + i * 17 + k * 5 + half, 2.6)
                    p = [(min(max(u, 3), 61), min(max(v, 3), 61)) for u, v in p]
                    zap(f, p, 1.5 if half == 0 else 2.5, VOLT_BACK if half == 0 else VOLT)
                    if half and k == b:
                        f.spark(*p[0], 4, VOLT[3:])
        if k in (5, 7):  # 조였다가 튄다
            for i, (x, y, a) in enumerate(((13, 14, -145), (50, 13, -38), (11, 45, 165), (53, 44, 12), (10, 30, 190), (54, 29, -10))):
                if k == 5 or i in (0, 3, 4):
                    fork(f, x, y, a, 9 if i < 2 else 8, 1.9, 1370 + i + k, VOLT[1:])
        if k in (4, 6):  # 조인 자리에서 이는 섬광
            for x, y in ((cx - 18, 38), (cx + 17, 24)) if k == 4 else ((cx + 19, 41), (cx - 15, 23)):
                fan(f, x, y, [(a, 9 if a % 90 == 0 else 5) for a in range(0, 360, 45)], 2.4, VOLT[2:], 1.6)
        if k >= 8:  # 토막으로 끊겨 튀며 잦아든다
            parts = {8: ((0, 20, 100), (0, 200, 260), (1, 60, 150), (1, 300, 350), (2, 10, 70), (2, 120, 200), (3, 40, 130)),
                     9: ((0, 30, 80), (1, 110, 160), (1, 320, 360), (2, 20, 60), (2, 160, 200), (3, 70, 120)),
                     10: ((0, 40, 75), (1, 130, 165), (2, 10, 40), (3, 95, 130))}[k]
            for i, a0, a1 in parts:
                y, rx, tl, _ = hoops[i]
                p = arc_path(cx, y, min(rx * m, 26), 6.6, tl, a0, a1, 1400 + i * 7 + k * 3 + a0, 3.0)
                p = [(min(max(u, 3), 61), min(max(v, 3), 61)) for u, v in p]
                zap(f, p, (2.2, 1.9, 1.5)[k - 8], VOLT if a0 < 180 else VOLT_BACK)
            if k < 10:
                for x, y in ((9, 30), (54, 46)) if k == 8 else ((50, 17), (13, 48)):
                    f.spark(x, y, 4, VOLT[3:])
    return fs


# ---------- 갈댓잎 ----------

def reedleaf(f: Fx, pts: Sequence[Pt], w: float) -> None:
    """길고 가는 갈댓잎. 길의 끝이 잎끝이다"""
    p = dense(pts, 0.5)
    on, u, _, _ = strip(f, p, ws(len(p), lambda t: w * min(1, 0.12 + t * 1.9) * (1 - t) ** 0.7 + 0.35))
    k = Fx(f.w, f.h)
    # 잎맥을 접힌 금으로 삼아 위는 밝고 아래는 어둡다. 둥글게 칠하면 콩깍지로 보인다
    k.fill(on, P["grass"][3])
    k.fill(on & (u < 0.1), P["grass"][5])
    k.fill(on & (u < -0.45), P["paper"][2])
    lay(f, k, P["leaf"][0])


def floss(f: Fx, x: float, y: float, s: float, deg: float) -> None:
    """이삭에서 떨어진 작은 솜털. 크게 그리면 튀밥으로 보인다"""
    u, v = turn(f, x, y, deg)
    d = np.hypot(u / (s * 0.5), (v - 0.9 * np.sin(u / s * 3)) / (s * 0.3))
    g = np.random.default_rng(int(s * 97 + abs(deg) * 13)).random(f.X.shape)
    f.fill((d < 1.6) & (g < 0.3), FLOSS[1])
    f.fill(d < 0.95, FLOSS[2])
    f.fill((d < 0.95) & ((f.X - x) * 0.4 + (f.Y - y) < s * 0.07), FLOSS[3])


def reedear(f: Fx, x: float, y: float, ln: float, deg: float, droop: float) -> None:
    """잘려 나간 갈대 이삭. 긴 줄기 끝에 솜이 처진다. 줄기가 짧으면 깃털로 보인다"""
    a, b = polar(x, y, ln * 0.5, deg + 180), polar(x, y, ln * 0.5, deg)
    p = dense(bez(a, polar(x, y, droop, deg - 90), b, 60), 0.5)
    k = Fx(f.w, f.h)
    k.fill(tube(k, p, [0.8] * len(p)) > 0, P["grass"][5])
    head = p[int(len(p) * 0.44) :]
    on, u, s, lit = strip(k, head, ws(len(head), lambda t: ln * 0.14 * min(1, 0.4 + t * 2.4) * (1 - t) ** 0.45 + 0.4))
    comb = (s - np.abs(u) * 3.4) % 3.2  # 줄기에서 끝 쪽으로 누운 낱낱의 술
    on &= (np.abs(u) < 0.62) | (comb < 2.1)
    shade(k, on, lit - 0.5 * (comb < 0.9), FLOSS, [-0.15, 0.2, 0.62])
    lay(f, k, P["dirt"][1])


def reedcut() -> list[Fx]:
    n = 11
    fs = frames(88, 48, n)
    road = bez((3, 38), (40, 36), (85, 11), 200)
    at = lambda t: road[int(min(max(t, 0), 1) * 199)]  # noqa: E731
    # (잎의 밑, 잎끝)
    leaf = [(0.0, 0.5), (0.02, 0.84), (0.3, 1.0)]
    cut = {1: (0, 0.5, 6), 2: (0, 0.86, 11), 3: (0, 1, 14), 4: (0.02, 1, 10), 5: (0.08, 1, 6.6), 6: (0.2, 1, 4.4), 7: (0.42, 1, 3)}
    for k, f in enumerate(fs):
        if k in cut:
            lo, hi, w = cut[k]
            sickle(f, (3, 41), (42, 40), (85, 9), w, lo, hi, REED if k < 6 else REED[1:5])
            if k >= 6:
                f.cut(holes(f, 1411, 6) < (0.3, 0.44)[k - 6])
                f.clean(6)
        if k == 3:
            f.spark(80, 13, 4, REED[3:])
        if k < 3:
            a, b = leaf[k]
            reedleaf(f, [at(t) for t in np.linspace(a, b, 60)], 3.6)
        elif k < 7:  # 지나간 잎이 휘어 팔랑이며 멀어진다
            t = k - 3
            x, y = ((62, 12), (67, 24), (73, 32), (78, 38))[t]
            ln, deg, sag = ((42, 202, 11), (30, 164, -9), (19, 196, 6), (10, 168, -3))[t]
            p = bez(polar(x, y, ln * 0.5, deg), polar(x, y, sag, deg + 90), polar(x, y, ln * 0.5, deg + 180), 50)
            p = [(min(max(u, 3), 84), min(max(v, 3), 44)) for u, v in p]
            reedleaf(f, p, (3.4, 3.0, 2.4, 1.8)[t])
    # 솜털: (잘린 자리, 나오는 프레임, 옆으로, 위로, 크기)
    for i, (t0, born, vx, vy, s) in enumerate(((0.24, 3, 1.6, -4.4, 6.5), (0.3, 4, 1.6, 1.6, 6), (0.62, 5, 1.8, 1.8, 7), (0.7, 5, 1.8, -3.4, 6), (0.86, 5, 0.6, 2.6, 6.5))):
        x0, y0 = at(t0)
        for k in range(born, n):
            t = k - born + 0.4
            go = (1 - 0.8**t) / 0.2
            x, y = x0 + vx * go + 0.6 * t, y0 + vy * go + 0.16 * t * t + 1.2 * sin(t * 1.2 + i)
            if k == n - 1 and i in (1, 4):
                continue
            r = s * (1 if k < 9 else 0.9 if k == 9 else 0.76)
            m = r * 0.8 + 1.5
            floss(fs[k], min(max(x, m), 87 - m), min(max(y, m), 47 - m), r, -14 + 24 * sin(t * 0.8 + i * 2))
    # 베인 이삭 둘이 돌며 날아간다: 프레임마다 (x, y, 길이, 각도)
    for born, road_ in ((3, ((32, 19, 30, -44), (37, 15, 32, -20), (44, 14, 31, 6), (52, 16, 29, 28), (60, 20, 25, 46), (67, 26, 18, 62))),
                        (4, ((22, 32, 26, 22), (21, 36, 26, 2), (22, 38, 23, -18), (24, 40, 17, -6)))):
        for k, (x, y, ln, deg) in enumerate(road_, born):
            reedear(fs[k], x, y, ln, deg, ln * 0.24)
    return fs


# ---------- 소매 ----------

def sleeve(f: Fx, cx: float, cy: float, tail: float, head: float, z: float) -> None:
    """둥글게 휘두르는 넓은 흰 소매. 밑동은 가늘고 검은 단을 댄 부리 쪽이 활짝 넓다. 폭이 고르면 대롱으로 보인다"""
    span = head - tail
    dx, dy = f.X - cx, (f.Y - cy) / 0.96
    rad = np.hypot(dx, dy)
    a = (np.degrees(np.arctan2(dy, dx)) - tail + 20) % 360 - 20
    arc = pi / 180 * np.maximum(rad, 8)  # 1도가 몇 px인지
    q = np.clip((33 - rad) / 24, 0, 1)
    end = span - 16 * z * q**1.4  # 부리의 아래 귀는 뒤처진다
    t = np.clip(a / span, 0, 1)
    out = 33 - 5 * (1 - t) ** 2
    wide = z * (3 + 21 * t**1.25) - 1.3 * np.sin(a / 11) * (t > 0.25) * z
    u = (out - rad) / np.maximum(wide, 0.5)
    on = (a >= 0) & (a <= end) & (u >= 0) & (u <= 1)
    k = Fx(f.w, f.h)
    # 밑동에서 모여 부리로 갈수록 벌어지는 주름
    w = (u + 0.05 * np.sin(a / 17)) * 3.4
    cell = w % 1
    v = np.where(cell < 0.22 + 0.1 * t, 0.1, np.where(cell < 0.5, 0.95, 0.7)) - 0.32 * np.clip(u - 0.72, 0, 1) / 0.28
    v = np.where(w < 0.4, 0.95, v)
    shade(k, on, v, CLOTH, [0.02, 0.3, 0.8])
    k.fill(on & (t < 0.4) & (u > 0.55), CLOTH[1])
    hem = on & ((end - a) * arc < 5.0 * z**0.5)
    k.fill(hem, HEM[1])
    k.fill(hem & ((end - a) * arc > 5.0 * z**0.5 - 1.4), HEM[2])
    # 벌어진 부리의 속이 얇게 비친다
    gape = (a > end) & ((a - end) * arc < 3.6 * z * np.sin(pi * np.clip(u, 0, 1))) & (u > 0) & (u < 1)
    k.fill(gape, P["steel"][1])
    lay(f, k)


def bolt_(f: Fx, x: float, y: float, deg: float, ln: float, w: float) -> None:
    """날아드는 기운. 머리가 뭉툭하고 꼬리가 길다"""
    p = dense([(x, y), polar(x, y, ln, deg + 180)])
    f.put(tube(f, p, ws(len(p), lambda t: w * (1 - t) ** 0.75 + 0.3)), FIRE[1:], [0, 0.16, 0.32, 0.5, 0.7])


def sleevering() -> list[Fx]:
    n = 11
    fs = frames(80, 72, n)
    cx, cy, r = 40, 36, 25
    # (밑동의 각도, 부리의 각도, 크기). 왼쪽에서 받아 위로 돌려 한 바퀴를 그리고 바람만 남는다
    keys = [(92, 160, 0.62), (92, 208, 0.86), (108, 262, 1), (140, 334, 1), (196, 404, 1), (262, 470, 1), (342, 530, 0.84), (436, 584, 0.6), (524, 622, 0.36)]
    for k, f in enumerate(fs):
        if k >= 2:  # 소매가 지나간 자리에 남는 둥근 바람
            lo, hi = {2: (100, 230), 3: (100, 300), 4: (110, 370), 5: (130, 440), 6: (170, 500), 7: (220, 560), 8: (270, 600), 9: (330, 610), 10: (400, 600)}[k]
            for rr, w, off in ((33, 2.2, 0), (24, 1.8, 24)):
                lag = max(lo + off, hi - 250)
                if k < 8:
                    p = [polar(cx, cy, rr, a, 0.96) for a in np.linspace(lag, hi - 20, 160)]
                    f.put(tube(f, p, ws(160, lambda t: w * min(1, t * 2.2) ** 0.7)), WIND[1:], [0, 0.3, 0.55, 0.8])
                else:
                    for j in range(2 if rr > 30 else 1):
                        c = hi - 60 - 150 * j - off * 3
                        half = (52, 34, 20)[k - 8]
                        p = [polar(cx, cy, rr + (k - 7) * 0.5, a, 0.96) for a in np.linspace(c - half, c + half, 80)]
                        f.put(tube(f, p, ws(80, spindle(w + 0.5, 0.65))), WIND[1:], [0, 0.3, 0.55, 0.8])
        if k < len(keys):
            sleeve(f, cx, cy, *keys[k])
        # 받아넘기는 기운: 왼쪽에서 와서 소매를 타고 돌다 오른쪽으로 빠져나간다
        if k == 0:
            bolt_(f, 15, 25, 12, 11, 3.4)
        if k == 1:
            bolt_(f, 25, 30, 12, 20, 3.8)
            fan(f, 26, 30, [(a, q) for a, q in ((-90, 9), (-40, 11), (0, 12), (45, 9), (90, 8))], 2.6, FIRE[3:], 0, 0.4)
        if k in (2, 3, 4):
            a1 = (236, 306, 372)[k - 2]
            p = [polar(cx, cy, r - 12, a, 0.94) for a in np.linspace(a1, a1 - 62, 60)]
            f.put(tube(f, p, ws(60, lambda t: 3.4 * (1 - t) ** 0.75 + 0.3)), FIRE[1:], [0, 0.16, 0.32, 0.5, 0.7])
        if k in (5, 6, 7):
            x, y = ((58, 27), (69, 17), (75, 11))[k - 5]
            bolt_(f, x, y, -40, (18, 14, 8)[k - 5], (3.6, 2.8, 1.8)[k - 5])
    return fs


# ---------- 소용돌이 고리 ----------

def spinripple() -> list[Fx]:
    n = 11
    fs = frames(72, 48, n)
    cx, cy = 36, 31
    size = (13, 20, 27, 32, 33, 33, 33, 33, 33.5, 34, 34)
    dip = (1, 3, 5, 7, 8, 8, 8, 7, 4, 2, 0)
    for k, f in enumerate(fs):
        R, D, q = size[k], dip[k], 0.36
        dx = f.X - cx
        r = np.hypot(dx / R, (f.Y - cy) / (R * q))
        for _ in range(8):  # 가운데로 갈수록 꺼지는 깔때기를 비스듬히 내려다본다
            r = np.hypot(dx / R, (f.Y - cy - D * np.clip(1 - r, 0, 1) ** 1.4) / (R * q))
        ang = np.arctan2((f.Y - cy - D * np.clip(1 - r, 0, 1) ** 1.4) / q, dx)
        on = r < 1
        # 바깥은 느리고 안은 빨라 고리가 어긋난다. 두 팔이 감겨 겹겹의 고리로 보인다
        s = (r**0.7 * 3.3 - ang / pi - k * 0.44) % 1
        thick = 0.3 + 0.12 * np.sin(ang * 2 - k * 1.9)
        crest = s < thick
        back = f.Y < cy + D * 0.6
        v = np.where(crest, 0.62 + 0.42 * (1 - s / thick), 0.28 * (1 - s) + 0.1 * r)
        v = v + np.where(back, -0.1, 0.06) - 0.2 * np.clip(0.34 - r, 0, 1)
        g = Fx(72, 48)
        if k < 8:
            on &= (s < 0.6) | (r < 0.2)  # 물결 사이를 비워 안에 선 몸이 비친다
            shade(g, on, v, WATER[:5], [0.08, 0.17, 0.6, 0.78])
            g.fill(on & crest & (s < thick * 0.42) & (np.sin(ang - k * 1.3) > -0.2), WHITE)
            g.fill(on & (r < 0.13), WATER[0])
            g.clean(6)
        over(f, g)
        if k >= 8:  # 힘이 풀려 고리가 갈라지며 멀리 번진다
            rings = {8: ((14, 2, 74, 2.0), (24, 2, 76, 2.3), (33, 3, 50, 2.3)), 9: ((20, 2, 52, 1.8), (32.5, 3, 34, 2.0)), 10: ((29, 3, 26, 1.7),)}[k]
            for rr, cnt, half, w in rings:
                for j in range(cnt):
                    c = k * 62 + rr * 5 + j * 360 / cnt
                    p = [(cx + rr * cos(radians(a)), cy + rr * q * sin(radians(a))) for a in np.linspace(c - half, c + half, 90)]
                    f.put(tube(f, p, ws(90, spindle(w, 0.7))), WATER[1:], [0, 0.18, 0.4, 0.62, 0.84])
        if 1 <= k < 8:  # 가장자리를 달리는 물마루. 앞뒤로 도는 것이 보인다
            for j in range(3):
                a0 = k * 62 + j * 120
                big = 0.7 if k == 1 else 1
                far = min(R * 0.97, 32)
                p = [(cx + far * cos(radians(a)), cy + R * q * 0.97 * sin(radians(a)) - 1.2 * (1 + (a - a0) / 62)) for a in np.linspace(a0 - 62, a0, 80)]
                f.put(tube(f, p, ws(80, lambda t: 0.6 + 2.9 * big * t**1.4)), WATER[2:], [0, 0.25, 0.5, 0.75])
                x, y = p[-1]
                puff(f, [(min(max(x, 5), 66), y - 0.6, 3.0 * big)], FOAM, 1430 + j, 1)
    # 원심력으로 튕겨 나가는 물방울: (나오는 프레임, 각도)
    for born, a in ((3, 200), (3, -30), (4, 250), (5, 160), (5, 300), (6, 215), (6, -15), (7, 275)):
        for k in range(born, min(n, born + 4)):
            t = k - born + 0.3
            x0, y0 = polar(cx, cy, 27, a, 0.36)
            sx = cos(radians(a))
            x, y = x0 + 3.0 * t * sx, y0 - 8.4 * t + 2.3 * t * t
            deg = float(np.degrees(np.arctan2(-8.4 + 4.6 * t, 3.0 * sx)))
            if 4 < x < 68 and 4 < y < 44:
                bead(fs[k], x, y, 2.2 - 0.3 * t * 0.5, deg, WATER[2:], None, 2.0)
    return fs


# ---------- 물레방아 방아 ----------

def pestle(f: Fx, x: float, y: float, z: float, lean: float) -> None:
    """방아채에 매인 나무 공이. (x, y)는 내려찍는 면의 가운데, lean은 방아채가 기운 각도"""
    def go(pts: Sequence[Pt]) -> np.ndarray:
        return shape(k, [(x + u * z, y + v * z) for u, v in pts])

    k = Fx(f.w, f.h)  # 왼쪽 물레로 이어지는 방아채
    a, b = (x + 12 * z, y - 38 * z), polar(x + 12 * z, y - 38 * z, 46 * z, 180 + lean)
    deg = float(np.degrees(np.arctan2(b[1] - a[1], b[0] - a[0])))
    u, v = turn(k, *a, deg)
    beam = (u > 0) & (u < 46 * z) & (np.abs(v) < 4.2 * z)
    grain = n2(1441, u / (9 * z), v / (1.5 * z))
    shade(k, beam, 0.5 + v / (8.4 * z) + (grain - 0.5) * 0.6, WOOD, [0.16, 0.4, 0.68, 0.95])
    k.fill(beam & (u > 42.6 * z), P["dirt"][5])
    k.fill(beam & (u > 42.6 * z) & (np.abs(v) < 1.6 * z), P["dirt"][3])
    lay(f, k)
    k = Fx(f.w, f.h)
    post = go([(-8.5, -52), (8.5, -52), (8.5, -7), (-8.5, -7)])
    u, v = (k.X - x) / z, (k.Y - y) / z
    grain = n2(1442, u / 1.6, v / 11)
    shade(k, post, 0.62 - u / 15 + (grain - 0.5) * 0.62, WOOD, [0.2, 0.44, 0.72, 0.98])
    cap = go([(-8.5, -52), (-5, -55), (5, -55), (8.5, -52)])
    k.fill(cap, P["dirt"][5])
    head = go([(-10, -13), (10, -13), (10, -4), (6.5, 0), (-6.5, 0), (-10, -4)])
    shade(k, head, 0.55 - u / 15 - (v > -3) * 0.25, [P["steel"][0], P["steel"][1], P["steel"][2], P["steel"][3], P["steel"][4]], [0.1, 0.36, 0.72, 1.02])
    k.fill(head & (np.abs(v + 11) < 0.9), P["steel"][0])
    for dx in (-6, 0, 6):
        k.fill(np.hypot(u - dx, v + 8) < 1.1, P["steel"][0])
    pin = np.abs(v + 38 - 0) < 5.4
    k.fill(post & pin & (np.abs(np.abs(v + 38) - 5) < 0.8), WOOD[0])
    k.fill(post & (np.hypot(u, v + 38) < 3), WOOD[0])
    k.fill(post & (np.hypot(u + 0.5, v + 38.5) < 2), P["dirt"][5])
    lay(f, k)


def splinterchip(f: Fx, x: float, y: float, s: float, deg: float) -> None:
    pts = spin([(x - s, y - s * 0.35), (x + s * 0.7, y - s * 0.5), (x + s, y + s * 0.1), (x - s * 0.6, y + s * 0.5)], (x, y), deg)
    k = Fx(f.w, f.h)
    on = shape(k, pts)
    k.fill(on, WOOD[3])
    k.fill(on & (k.Y < y), P["dirt"][5])
    lay(f, k)


def millpound() -> list[Fx]:
    n = 12
    fs = frames(72, 80, n)
    cx, gy = 44, 72
    # (공이 바닥의 높이, 크기, 방아채의 기울기). 두 번 찧고 멀어진다
    keys = [(60, 0.94, -4), (72, 1, 6), (72, 1, 6), (66, 1, 2), (60, 0.94, -5), (73, 1, 7), (73, 1, 7), (66, 0.94, 2), (54, 0.74, -4), (40, 0.5, -8), (28, 0.28, -10), None]
    hits = (1, 5)
    for k, f in enumerate(fs):
        for h in hits:  # 바닥을 타고 퍼지는 울림
            t = k - h
            if 0 <= t <= 5:
                for d in (0, 1.6):
                    u = t - d
                    if u < 0 or u > 4.4:
                        continue
                    r = 14 + 5.6 * u
                    r = min(r, 34)
                    x = 36 + (cx - 36) * max(0, 1 - u / 3)
                    w = 2.4 - 0.3 * u
                    if u < 3:
                        rr = min(r, 34 - abs(x - 36))
                        loop(f, x, gy + 1.8, rr, rr * 0.17, w * 0.7, [P["dirt"][2]], [0])  # 아래로만 그늘을 둔다. 양쪽이 어두우면 밧줄로 보인다
                        loop(f, x, gy + 0.8, rr, rr * 0.17, w * 0.62, [P["dirt"][5]], [0])
                    else:  # 끊긴 고리는 끝을 뾰족하게 뺀다. 뭉툭하면 꺾쇠로 보인다
                        for a in (55, 125, 235, 305):
                            p = [(x + r * cos(radians(q)), gy + 1 + r * 0.17 * sin(radians(q))) for q in np.linspace(a - 30, a + 30, 60)]
                            f.put(tube(f, p, ws(60, spindle(w * 1.1, 0.5))), [P["dirt"][5]], [0])
        if keys[k]:
            y, z, lean = keys[k]
            if k in (0, 4):  # 떨어지는 결
                for dx, a, b in ((-14, 28, 6), (14, 30, 8), (19, 22, 9)):
                    p = dense([(cx + dx, y - a), (cx + dx, y - b)])
                    f.put(tube(f, p, ws(len(p), spindle(1.6, 0.7))), WIND[1:], [0, 0.3, 0.55, 0.8])
            if k in hits:
                fan(f, cx, gy, [(a, q) for a, q in ((180, 32), (-162, 29), (-142, 24), (0, 25), (-18, 25), (-38, 24))], 4.6, FIRE[2:], 0, 0.4)
            pestle(f, cx, y, z, lean)
        for h in hits:  # 옆으로 밀려 솟는 흙먼지. 공이보다 앞에 온다
            t = k - h
            if 0 <= t <= 6 and not (h == 1 and t > 3):
                m = (0.8, 1.05, 1.0, 0.8, 0.68, 0.62, 0.56)[t]
                far = (9, 13, 16, 18, 20, 21.5, 22.5)[t]
                lift = (1, 4, 5, 6, 7, 8, 9)[t]
                ps = []
                for s in (-1, 1):
                    xs = cx + s * far
                    for ox, oy, r in ((0, 1, 5.4), (6, 0, 4.4), (3, 5, 4.0), (-4, 0, 4.0)) if t < 4 else ((0, 0.6, 6.0), (-5.4, 0, 4.4), (5.6, 0, 4.6)):
                        q = r * m
                        x = xs + s * ox * (0.8 + t * 0.08 if t < 4 else m * 1.1)
                        if q > 1.2:
                            ps.append((min(max(x, q * 1.4 + 1), 70 - q * 1.4), min(gy + 3 - q * 0.6, gy + 1 - oy * m - lift * (1 < t < 4) * oy / 9), q))
                puff(f, ps, EARTH, 1445 + h, 2)
    for i, (h, vx, vy, s) in enumerate(((1, -4.4, -9.5, 2.8), (1, 3.6, -8, 2.6), (5, -5.0, -11, 3.0), (5, -3.2, -7, 2.6), (5, 4.2, -10, 3.0), (5, 2.6, -13, 2.6))):
        for k in range(h + 1, n):
            t = k - h
            x, y = cx + np.sign(vx) * 9 + vx * t, gy - 4 + vy * t + 1.9 * t * t
            if 4 < x < 68 and 4 < y < gy - 5:
                splinterchip(fs[k], x, y, s, i * 70 + t * 65)
    return fs


# ---------- 눈물 분수 ----------

def crown(f: Fx, x: float, gy: float, m: float, k: int) -> None:
    """눈물이 떨어진 자리에서 양쪽으로 벌어지는 물. 곧은 가닥을 세우면 풀로 보인다"""
    for s in (-1, 1):
        q = m * (1 + 0.16 * sin(k * 2.4 + s))
        sickle(f, (x + s * 1.5, gy + 1), (x + s * 2.5, gy - 11 * q), (x + s * 7 * q**0.5, gy - 4.5 * q), 4.2 * q, 0, 1, TEAR, (0, 0.2, 0.42, 0.62, 0.8))
    f.fill(np.hypot(f.X - x, (f.Y - gy + 8 * m + (k % 2) * 2)) < 1.4, TEAR[3])


def weepsplash() -> list[Fx]:
    n = 11
    fs = frames(88, 72, n)
    cx, gy = 44, 67
    y0 = 37
    # 양쪽으로 넘어가는 눈물: (떨어지는 거리, 솟는 높이, 방울 크기). 가늘게 솟다 꼭대기에서 굵은 방울로 끊긴다
    arcs = [(15, 20, 2.8), (31, 27.5, 3.9)]
    front = (0, 0.7, 1.35, 2.0, 9, 9, 9, 9, 9, 9, 0)  # 앞머리의 때. 1이 꼭대기
    stop = (0, 0, 0, 0, 0, 0, 0, 0, 0.85, 1.6, 9)  # 물이 그친 뒤 꼬리의 때
    pool = (0, 0, 0, 0, 0.5, 0.75, 0.9, 1, 1, 0.9, 0.64)

    for k, f in enumerate(fs):
        for side in (-1, 1):
            puddle(f, cx + side * 28, gy, 14 * pool[k], 2.8 * pool[k] ** 0.5 + 0.2, [P["blue"][2], P["blue"][3], P["foxfire"][2], P["foxfire"][3]])
        if k == 0:  # 그렁그렁 맺힌 눈물 둘
            for side in (-1, 1):
                bead(f, cx + side * 8, 33, 5.4, 90, TEAR, P["blue"][1], 2.1)
                f.fill(np.hypot(f.X - cx - side * 8 + 1.8, f.Y - 31.4) < 1.4, WHITE)
        if k in (0, 10):
            continue
        for far, high, r in arcs:
            t1 = 1 + ((gy - y0 + high) / high) ** 0.5

            def at(t: float, side: int) -> Pt:
                return cx + side * (4 + far * t / t1), y0 - high + high * (t - 1) ** 2

            outer = far > 20
            for side in (-1, 1):
                lo, hi = stop[k], min(front[k], 1.62)
                if outer and hi - lo > 0.1:  # 활처럼 넘어가는 줄기. 흐를수록 굵고 마디가 불룩거린다
                    p = [at(t, side) for t in np.linspace(lo, hi, 140)]
                    on, _, _, lit = strip(f, p, [r * (0.5 + 0.36 * t + 0.15 * sin(t * 9.5 - k * 2.4)) for t in np.linspace(lo, hi, 140)])
                    g = Fx(88, 72)
                    shade(g, on, lit, TEAR, [-0.1, 0.2, 0.55, 0.9])
                    lay(f, g, P["blue"][1])
                beads = [(1.7 if outer else 1.2) + (0.42 if outer else 0.5) * (j + (k * 0.55 + (not outer) * 0.4) % 1) for j in range(4)]
                if front[k] < 3:  # 앞서 달리는 방울
                    beads = [t for t in beads if t < front[k] - 0.3] + ([front[k]] if outer else [])
                for j, t in enumerate(beads):  # 끊겨 떨어지는 굵은 방울
                    if not stop[k] - 0.1 <= t <= min(front[k], t1 - 0.1):
                        continue
                    x, y = at(t, side)
                    deg = float(np.degrees(np.arctan2(2 * high * (t - 1), side * far / t1)))
                    bead(f, x, max(y, r + 2), r * (1.0 + 0.08 * j), deg, TEAR, P["blue"][1], 2.3 if front[k] > 3 else 1.5)
                if 4 <= k <= 9:
                    crown(f, at(t1, side)[0], gy, (0.7, 1, 0.9, 1.05, 0.9, 0.55)[k - 4] * (1 if far > 20 else 0.74), k + int(far))
    f = fs[10]
    for side in (-1, 1):
        bead(f, cx + side * 32, 60, 3.0, 90)
    return fs


# ---------- 쌀가루 ----------

def sack(f: Fx, x: float, y: float, s: float, deg: float) -> None:
    """목을 묶은 무명 쌀자루"""
    k = Fx(f.w, f.h)
    u, v = turn(k, x, y, deg)
    u, v = u / s, v / s
    body = np.hypot(u / (8.6 + 0.12 * v), (v - 1) / 8) < 1
    neck = (np.abs(u) < 3.0 + 0.5 * np.abs(v + 9.4)) & (v > -12.6) & (v < -6)
    lit = 0.5 - (u + v) / 16 + 0.2 * np.sin(u * 1.1 + v * 0.3)
    shade(k, body | neck, lit, [P["paper"][0], P["paper"][2], P["ivory"][3], WHITE], [0.16, 0.44, 0.86])
    k.fill(neck & (np.abs(v + 8) < 1.1), P["red"][2])
    lay(f, k)


def grain(f: Fx, x: float, y: float, deg: float) -> None:
    """쌀알"""
    u, v = turn(f, x, y, deg)
    k = Fx(f.w, f.h)
    on = np.hypot(u / 2.5, v / 1.35) < 1
    k.fill(on, FLOUR[2])
    k.fill(on & (v < 0), WHITE)
    lay(f, k, P["paper"][0])


def rag(f: Fx, x: float, y: float, s: float, deg: float, tied: bool) -> None:
    """찢어진 자루 조각. tied면 붉은 끈이 달려 있다"""
    pts = [(x + u * s, y + v * s) for u, v in ((-1, -0.5), (-0.2, -0.75), (0.9, -0.6), (0.7, 0.1), (1.05, 0.6), (0.1, 0.5), (-0.5, 0.8), (-0.75, 0.1))]
    k = Fx(f.w, f.h)
    on = shape(k, spin(pts, (x, y), deg))
    u, v = turn(k, x, y, deg)
    k.fill(on, P["paper"][2])
    k.fill(on & (u + v < 0), P["ivory"][3])
    k.fill(on & (np.abs(u - v * 0.4 - s * 0.2) < 0.6), P["paper"][1])
    if tied:
        k.fill(on & (np.abs(v + s * 0.2) < 1.0), P["red"][2])
    lay(f, k)


def powder(f: Fx, k: int, ox: float, oy: float, gy: float) -> None:
    """크게 부풀었다가 위는 가로로 흐르는 옅은 띠로 풀리고 아래는 바닥에 자욱하게 깔리는 가루. 동그란 덩이로 쪼개면 튀밥으로 보인다"""
    ps: list[tuple[float, float, float]] = []
    if k == 2:  # 갓 터진 뭉치
        ps = [(ox + dx, oy + dy, r) for dx, dy, r in ((-8, 1, 6), (12, 3, 6.5), (20, -4, 5.5), (-3, -8, 7), (8, -10, 8), (4, -1, 9))]
    elif k == 3:
        ps = [(15, 20, 8), (14, 38, 8), (28, 14, 8.5), (43, 13, 9), (58, 17, 9), (66, 29, 8), (62, 42, 8), (46, 42, 8), (30, 42, 8), (30, 29, 12), (47, 29, 13)]
    elif k == 4:
        ps = [(12, 17, 7), (22, 12, 7), (60, 13, 7.5), (69, 21, 6.5), (50, 9, 5), (69, 33, 5.5), (9, 31, 5.5)]
    elif k == 5:
        ps = [(10, 18, 5), (19, 14, 5.4), (27, 13, 3.6), (59, 13, 5.4), (68, 18, 5.4), (50, 11, 3.4)]
    if k >= 4:  # 바닥에 깔린 자욱한 가루
        h = (7.5, 7.2, 6.4, 5.4, 4.2, 3.0)[k - 4]
        ps += [(40 + d * 32, gy - h * (0.62 + 0.3 * sin(i * 2.3 + 1)), h * (0.86 + 0.16 * sin(i * 1.9)) * (1 - 0.3 * abs(d) ** 3)) for i, d in enumerate(np.linspace(-1, 1, 9))]
    ps = [(min(max(x, r * 1.35 + 1.5), 77.5 - r * 1.35), min(max(y, r * 1.35 + 1.5), gy - r * 0.5), r) for x, y, r in ps]
    ps.sort(key=lambda q: q[2])
    g = Fx(f.w, f.h)
    puff(g, ps, [FLOUR[1], FLOUR[2], WHITE, WHITE], 1461, 2)
    g.cut(g.Y > gy + 2)
    # 떠 있는 옅은 띠: (가운데 x, 밑면 y, 반 길이, 굵기, 흐르는 쪽). 밑이 반듯하고 납작해야 연무로 보인다
    if k >= 5:
        t0 = k - 5
        thin, short = (1.0, 1.0, 0.86, 0.68, 0.5)[t0], (0.8, 1.0, 1.0, 0.84, 0.6)[t0]
        for i, (x0, y0, half, r0, way) in enumerate(((17, 18, 15, 3.5, -0.8), (61, 16, 16, 3.7, 0.8), (67, 31, 10, 3.2, 0.7), (11, 33, 9, 3.0, -0.6))):
            if k == 5 and i < 2:
                continue
            bank = []
            for j, t in enumerate(np.linspace(-1, 1, 9)):
                r = r0 * thin * (1 - 0.72 * t * t) * (0.86 + 0.2 * ((i + j) % 2))
                if r < 1.3:
                    continue
                x = x0 + way * t0 + half * short * t
                bank.append((min(max(x, r + 2), 77 - r), y0 + 1.7 * t0 - r + 0.5 * sin(j * 1.3 + i), r))
            puff(g, bank, [FLOUR[1], FLOUR[2], WHITE, WHITE], 1463, 1)
        g.clean(12)
    over(f, g)


def ricepowder() -> list[Fx]:
    n = 12
    fs = frames(80, 56, n)
    gy = 52
    ox, oy = 27, 40
    for i, (born, x, vx, vy) in enumerate(((2, 34, 3.4, -7.4), (2, 24, -2.8, -6), (3, 44, 3.6, -5), (3, 30, 0.8, -8.6), (4, 56, 2.4, -4.6), (4, 18, -1.4, -5.4))):  # 섞여 튀는 쌀알. 가루 뒤에 깔려 밖으로 나온 것만 보인다
        for k in range(born, n):
            t = k - born + 0.6
            x_, y_ = x + vx * t, 34 + vy * t + 1.1 * t * t
            y_ = min(y_, gy - 3)
            if 4 < x_ < 76 and y_ > 4 and t < 8:
                grain(fs[k], x_, y_, i * 50 + t * 60 if y_ < gy - 3 else i * 13 - 30)
    for k, f in enumerate(fs):
        if k == 0:
            sack(f, 14, 17, 0.86, -28)
            for off, w in ((-7, 1.4), (1, 1.6)):
                p = dense([(3, 9 + off * 0.6 + 3), (7, 11 + off * 0.6 + 3)])
                f.put(tube(f, p, [w] * len(p)), WIND[1:], [0, 0.3, 0.55, 0.8])
        if k == 1:
            sack(f, 25, 38, 1.05, 18)
            fan(f, 25, 42, [(a, r) for a, r in ((-150, 21), (-20, 23), (15, 22), (165, 21), (-60, 22), (-118, 21))], 3.4, FLOUR[1:], 0, 0.55)
        if 2 <= k <= 9:
            powder(f, k, ox, oy, gy)
        if 2 <= k <= 6:  # 터진 자루의 천 조각이 떨어진다
            t = k - 2
            for i, (x, y, vx, vy, s) in enumerate(((20, 36, -3.2, -5, 5.6), (32, 32, 2.0, -7.6, 5.0), (25, 44, -1.0, -1.6, 4.4))):
                rag(f, min(max(x + vx * t, 7), 73), min(max(y + vy * t + 1.9 * t * t, 7), gy - 4), s * (1, 1, 0.94, 0.8, 0.58)[t], i * 70 + t * 38, i == 1)
    for k in range(4, n):  # 바닥에 소복이 내려앉는 가루
        t = k - 4
        f = fs[k]
        h = (1.4, 2.0, 2.8, 3.6, 4.4, 4.8, 4.6, 4.0)[t]
        wd = (20, 26, 30, 33, 34, 34, 33, 31)[t]
        d = (f.X - 40) / wd
        up = h * np.sqrt(np.clip(1 - d * d, 0, 1)) * (0.7 + 0.7 * n2(1465, f.X / 6, f.X * 0))
        if k >= 10:  # 소복한 무더기 셋으로 갈려 잦아든다
            up = up * np.clip(1.4 - (1.35, 1.75)[k - 10] * np.abs(np.sin((f.X - 40) / 7.4)), 0, 1)
        on = (np.abs(d) < 1) & (f.Y > gy - up) & (f.Y <= gy) & (up > 0.9)
        f.fill(on, FLOUR[1])
        f.fill(on & (f.Y < gy - up + 1.6), WHITE)
    return fs


# 이름, 함수, 초당 프레임, 칸 크기
EFFECTS: list[tuple[str, Callable[[], list[Fx]], int, tuple[int, int]]] = [
    ("caneswish", caneswish, 16, (64, 48)),
    ("goodmark", goodmark, 14, (64, 64)),
    ("falls", falls, 14, (72, 88)),
    ("dragonup", dragonup, 13, (88, 96)),
    ("sparkcoil", sparkcoil, 16, (64, 64)),
    ("reedcut", reedcut, 15, (88, 48)),
    ("sleevering", sleevering, 14, (80, 72)),
    ("spinripple", spinripple, 13, (72, 48)),
    ("millpound", millpound, 13, (72, 80)),
    ("weepsplash", weepsplash, 13, (88, 72)),
    ("ricepowder", ricepowder, 13, (80, 56)),
]
