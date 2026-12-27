"""달 없는 절 둘레 사냥터의 효과 애니메이션. 무덤, 빈집, 누에 집, 연등 마당의 열하나 → fx_haunt.py가 fx9.png로 묶는다

- 형식과 화풍은 fx_foes.py와 같다. 한 줄에 효과 하나, 반투명 없음.
- 방향이 있는 효과는 왼쪽에서 오른쪽으로 친다.
- 물건(입, 봉투, 깃, 먼지 덩이, 잎, 오디, 돌, 뿔)에만 INK 외곽선을 두른다. 빛, 물결, 연기는 외곽선이 없다.
"""
from __future__ import annotations

import sys
from math import cos, pi, radians, sin
from pathlib import Path
from typing import Callable, Sequence

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fx import FIRE, WHITE, Fx, Pt, bez, dense, holes, noise, polar, spindle, ws  # noqa: E402
from fx_foes import WATER, WIND, feather, frames, lay, n2, puff, rock, scatter, shade, strip, tube, turn  # noqa: E402
from fx_pass import loop, over  # noqa: E402
from fx_vale import curl, fan, leaflet, shape, spin  # noqa: E402
from pix import INK, PAL as P  # noqa: E402

LAUGH = [P["brass"][1], P["brass"][3], P["fire"][4], WHITE]
SOUL = [P["blue"][1], P["blue"][2], P["blue"][3], P["foxfire"][2], P["foxfire"][3], WHITE]
TURF = [P["leaf"][0], P["leaf"][1], P["leaf"][2], P["leaf"][3], P["leaf"][4]]
SOIL = [P["dirt"][0], P["dirt"][1], P["dirt"][2], P["dirt"][3]]
MOURN = [P["void"][0], P["night"][0], P["night"][1], P["steel"][0], P["steel"][2]]
GREY = [P["steel"][0], P["steel"][1], P["steel"][2], P["steel"][4]]
LINT = [P["rock"][2], P["ivory"][0], P["ivory"][1], P["ivory"][2]]
BILE = [P["brass"][0], P["grass"][5], P["brass"][2], P["brass"][3], P["fire"][4]]
STINK = [P["grass"][2], P["grass"][4], P["grass"][5], P["brass"][3]]
SILK = [P["steel"][1], P["steel"][3], P["steel"][4], WHITE]
YARN = [P["red"][1], P["red"][2], P["rose"][1], P["rose"][2]]
LOTUS = [P["rose"][1], P["rose"][2], P["glow"][0], WHITE]
CANDLE = [P["fire"][2], P["fire"][3], P["fire"][4], WHITE]
GRANITE = [P["steel"][0], P["ivory"][0], P["ivory"][1], P["ivory"][2], P["ivory"][3]]
HORNFIRE = [P["blue"][0], P["blue"][1], P["blue"][2], P["blue"][3], P["foxfire"][2], P["foxfire"][3], WHITE]
HORN = [P["dirt"][2], P["dirt"][4], P["paper"][3], P["ivory"][3], WHITE]


# ---------- 웃음 ----------

def smile(cx: float, cy: float, w: float, sag: float, deep: float, n: int = 90) -> tuple[list[Pt], list[Pt]]:
    """귀밑까지 올라간 입꼬리. (윗입술, 아랫입술)의 길. cy는 입의 한가운데 높이"""
    s = np.linspace(-1, 1, n)
    y0 = cy - deep / 2
    up = [(cx + w * a, y0 + sag * (1 - a * a)) for a in s]
    down = [(cx + w * a, y0 + deep * (1 - abs(a) ** 2.3) ** 0.62) for a in s]
    return up, down


def mouth(f: Fx, cx: float, cy: float, w: float, deep: float) -> None:
    """껄껄 웃는 입. 윗니가 가지런하고 혀가 떤다"""
    sag = min(deep * 0.42, 6)
    up, down = smile(cx, cy, w, sag, deep)
    k = Fx(f.w, f.h)
    if deep < 5:  # 다문 웃음
        up, _ = smile(cx, cy, w, w * 0.5, deep)
        k.fill(tube(k, up, ws(90, lambda t: 1.1 + 1.0 * sin(pi * t))) > 0, P["red"][2])
        k.fill(tube(k, [(x, y - 0.9) for x, y in up], ws(90, lambda t: 1.0 * sin(pi * t))) > 0, P["red"][3])
    else:
        lips = tube(k, up + down[::-1], [1.9] * 180)
        inside = shape(k, up + down[::-1])
        k.fill(lips > 0, P["red"][2])
        k.fill((lips > 0) & (k.Y < cy - deep / 2 + sag * 0.9), P["red"][3])
        k.fill(inside, P["lacquer"][0])
        y0 = cy - deep / 2
        a = np.clip((k.X - cx) / w, -1, 1)
        rel = k.Y - (y0 + sag * (1 - a * a))
        tongue = inside & (np.hypot((k.X - cx) / (w * 0.56), (k.Y - (y0 + deep * 1.02)) / (deep * 0.36)) < 1)
        k.fill(tongue, P["red"][2])
        k.fill(tongue & (np.abs(k.X - cx) > 0.8) & (k.Y < y0 + deep * 0.86), P["red"][3])
        th = min(4.6, deep * 0.3)
        teeth = inside & (rel < th)
        k.fill(teeth, WHITE)
        k.fill(teeth & (rel > th - 1.4), P["ivory"][2])
        k.fill(teeth & (np.round(k.X - cx + 60) % 5 == 0), P["ivory"][1])
    for side in (-1, 1):  # 입꼬리의 보조개
        x, y = cx + side * w, cy - deep / 2
        p = [polar(x, y, 3, a) for a in np.linspace(-60, 60, 20) + (0 if side > 0 else 180)]
        k.fill(tube(k, [(q - side * 1.6, r) for q, r in p], [1.0] * 20) > 0, P["red"][3])
    lay(f, k)


def tear(f: Fx, x: float, y: float, r: float, deg: float) -> None:
    """날아가는 눈물방울. deg는 나아가는 쪽"""
    p = dense([(x, y), polar(x, y, r * 2.3, deg + 180)])
    k = Fx(f.w, f.h)
    k.put(tube(k, p, ws(len(p), lambda t: r * (1 - t) ** 0.8 + 0.3)), [WATER[2], P["foxfire"][2], P["foxfire"][3]], [0, 0.22, 0.52])
    lay(f, k, P["water"][1])
    f.px(x - r * 0.4, y - r * 0.4, WHITE)


def laughter() -> list[Fx]:
    n = 11
    fs = frames(80, 64, n)
    cx, cy = 40, 32
    # (입 폭, 벌린 깊이). 하, 하, 하 세 번 벌어진다
    jaw = [(8, 3), (11, 11), (15, 19), (13, 11), (16, 20), (14, 11), (15, 18), (12, 10), (10, 6), (8, 3), None]
    for k, f in enumerate(fs):
        for born in (2, 4, 6):  # 입이 벌어질 때마다 웃는 입 모양의 고리가 하나씩 퍼진다
            t = k - born
            if not 0 <= t <= (4 if born == 6 else 3):
                continue
            w = (20, 26.5, 32.5, 37, 38)[t]
            wid = (2.6, 2.5, 2.2, 1.8, 1.4)[t]
            cuts, keep = (1, 1.0) if t < 3 else (5, (0.74, 0.46)[t - 3])  # 멀어지면 좌우가 같은 토막으로 끊긴다
            for lip in smile(cx, cy, w, w * 0.42, w * 1.4):
                road = dense(lip)
                m = len(road)
                for j in range(cuts):
                    mid, half = (j + 0.5) * m / cuts, m / cuts * keep / 2
                    seg = road[max(0, int(mid - half)) : int(mid + half) + 1]
                    f.put(tube(f, seg, [wid] * len(seg)), LAUGH, [0, 0.26, 0.5, 0.72])
        if jaw[k]:
            hop = 0 if k % 2 else -1
            mouth(f, cx, cy + hop, *jaw[k])
    # 찔끔 튀는 눈물: (옆, 나오는 프레임, 빠르기, 크기)
    for side, born, vx, vy, r in ((-1, 2, 3.0, -6.0, 3.0), (1, 2, 3.4, -5.4, 2.6), (-1, 4, 3.7, -4.6, 2.6), (1, 4, 3.0, -6.4, 3.2), (-1, 6, 2.6, -6.2, 3.0), (1, 6, 3.6, -5.2, 2.8)):
        for k in range(born, n):
            t = k - born + 0.4
            x, y = cx + side * (17 + vx * t), 20 + vy * t + 1.15 * t * t
            deg = float(np.degrees(np.arctan2(vy + 2.3 * t, side * vx)))
            if 5 < x < 75 and 5 < y < 57:
                tear(fs[k], x, max(y, 8), r * (1 if k < 9 else 0.8), deg)
    return fs


# ---------- 들썩이는 무덤 ----------

def grave(f: Fx, cx: float, gy: float, w: float, h: float, gap: float, seed: int = 1101) -> None:
    """떼를 입힌 봉분. gap만큼 가운데가 갈라져 양쪽으로 벌어진다"""
    for side in (-1, 1) if gap else (0,):
        k = Fx(f.w, f.h)
        up = np.clip((gy - k.Y) / max(h, 1), 0, 1.2)
        x = k.X - cx - side * gap * 0.5
        jag = (n2(seed, k.Y * 0 + 3.0 + side, k.Y / 2.4) - 0.5) * 3 * min(1, gap / 3)
        in_ = (side * (x - jag * 1.0) - gap * 0.5 * up > 0) | (side == 0)
        e = np.abs(x / w) ** 2.2 + up**2.0
        on = in_ & (e < 1) & (k.Y <= gy)
        rim = np.sqrt(np.clip(e, 0, 1))
        turf = on & ((1 - rim) * h * 0.95 < 4.6 + 2.2 * (n2(seed + 1, k.X / 2.2, k.Y * 0) - 0.5) * 2)
        lit = 0.42 - x / w * 0.45 + up * 0.34 + (noise(k, seed + 2, 3.4, 2.6) - 0.5) * 0.8
        for c, t in zip(SOIL, (-9, 0.3, 0.62, 0.94)):
            k.fill(on & (lit > t), c)
        for c, t in zip(TURF, (-9, 0.18, 0.42, 0.72, 1.02)):
            k.fill(turf & (lit > t), c)
        lay(f, k)
        for a, tall in ((0.12, 2), (0.24, 4), (0.31, 2), (0.5, 3), (0.62, 2), (0.76, 4), (0.84, 2)):  # 들쭉날쭉 돋은 풀
            for s in (-1, 1) if side == 0 else (side,):
                gx, g_y = cx + s * (gap * 0.75 + a * w), gy - h * (1 - a**2.2) ** 0.5
                if h > 6:
                    for j in range(tall):
                        f.px(gx + (j > 1) * (1 if tall > 3 else -1), g_y - j, TURF[2 if j == 0 else 3 if j < tall - 1 else 4])


def clod(f: Fx, x: float, y: float, s: float, rot: float, seed: int, tuft: bool) -> None:
    """뜯겨 나온 흙덩이. 위에 떼가 붙은 것도 있다"""
    rock(f, x, y, s, rot, seed, [P["dirt"][0], *P["dirt"][:4]])
    if tuft:
        for i in (-2, -1, 0, 1, 2):
            f.px(x + i, y - s * 0.8, TURF[3])
            if i % 2 == 0:
                f.px(x + i, y - s * 0.8 - 1, TURF[4])
                f.px(x + i + 0.4 * i, y - s * 0.8 - 2, TURF[4])


def wisp(f: Fx, x: float, y: float, r: float, ph: float) -> None:
    """꼬리가 흔들리는 푸른 넋"""
    p = [(x + 3.0 * sin(t * 4.2 + ph) * t, y + r * 3.6 * t) for t in np.linspace(0, 1, 50)]
    f.put(tube(f, p, ws(50, lambda t: r * (1 - t) ** 0.75 + 0.3)), SOUL[1:], [0, 0.2, 0.4, 0.58, 0.76])


def gravelift() -> list[Fx]:
    n = 11
    fs = frames(72, 64, n)
    cx, gy = 36, 60
    high = (9, 15, 11, 19, 21, 19, 21, 19, 15, 10, 5)
    gaps = (0, 0, 1, 5, 9, 10, 11, 9, 6, 3, 1)
    beam = (0, 0, 17, 36, 46, 45, 46, 40, 26, 0, 0)
    wide = (0, 0, 0.4, 0.56, 0.72, 0.78, 0.76, 0.64, 0.44, 0, 0)
    for k, f in enumerate(fs):
        if beam[k]:
            # 갈라진 틈에서 부챗살로 새는 빛. 결 사이가 비어 몸이 비친다
            oy = gy - 4
            dx, dy = f.X - cx, oy - f.Y
            ang = np.arctan2(dx, np.maximum(dy, 0.1))
            q = ang / wide[k]
            r = np.hypot(dx, dy)
            # 다섯 갈래의 빛살. 갈래마다 길이가 다르고 조금씩 흔들린다
            s = q * 2.5 + 0.16 * sin(k * 1.7)
            lane = np.clip(np.round(s), -2, 2)
            long_ = np.choose((lane + 2).astype(int), (0.62, 0.86, 1.0, 0.8, 0.68)) * (1 + 0.08 * np.sin(k * 2.1 + lane * 1.9))
            v = 1.16 * (1 - (r / (beam[k] * long_ * 1.08)) ** 1.5) - np.clip(np.abs(s - lane) * 2 - 0.42 * (1 - r / (beam[k] * long_)), 0, 1) ** 1.3 * np.clip(r / 18, 0, 1.0) * 1.6
            v[(dy < 0) | (np.abs(q) > 1)] = -9
            f.put(v, SOUL, [0, 0.12, 0.27, 0.44, 0.62, 0.8])
            f.clean(8)
        grave(f, cx, gy, 26 + (k in (1, 3, 4)) * 1, high[k], gaps[k])
        if gaps[k] > 2:  # 틈 안쪽에 고인 빛
            p = dense([(cx, gy - 1), (cx, gy - high[k] * 0.86)])
            v = tube(f, p, ws(len(p), lambda t: 0.6 + gaps[k] * 0.42 * t))
            v[f.Y > gy] = -9
            f.put(v, SOUL[2:], [0, 0.25, 0.5, 0.75])
        if k in (1, 3):  # 들썩일 때 옆으로 밀리는 흙먼지
            puff(f, [(cx + s * (28 + d), gy - r * 0.6, r) for s in (-1, 1) for d, r in ((0, 2.8), (4, 1.8))], SOIL[1:] + [P["dirt"][5]], 1115, 1)
    # 빛에 떠밀려 오르는 흙덩이: (x, 나오는 프레임, 떠오르는 높이, 크기, 떼가 붙었는지)
    for i, (x, born, top, s, tuft) in enumerate(((22, 3, 26, 3.6, True), (49, 3, 22, 4.0, True), (30, 4, 40, 3.0, False), (43, 4, 44, 3.4, False), (14, 5, 15, 2.8, False), (57, 5, 32, 3.0, True))):
        for k in range(born, n):
            t = k - born
            if k < 8:
                y = gy - 18 - top * (1 - 0.42 ** (t + 0.5)) + 1.2 * sin(k * 1.9 + i)
                yy = y
            else:  # 빛이 꺼지면 떨어진다
                d = k - 7
                y = yy + 3.6 * d * d
            if s + 3 < y < gy - s - 1:
                clod(fs[k], x + (x - cx) * 0.05 * t, y, s, i * 40 + k * 14, 1120 + i, tuft)
    for i, (x, born) in enumerate(((36, 7), (27, 8), (46, 8))):  # 빛이 꺼진 뒤 넋 셋이 떠나간다
        for k in range(born, n):
            t = k - born
            r = (3.4, 3.2, 2.6, 2.0)[t] * (1 if i == 0 else 0.8)
            wisp(fs[k], x + (i - 1.0 if i else 0) * 2 * t + 2 * sin(k * 1.3 + i), (30, 36, 34)[i] - 6.6 * t, r, k * 1.4 + i)
    return fs


# ---------- 검은 봉투 ----------

def envelope(f: Fx, x: float, y: float, s: float, deg: float, lid: float = 1.0) -> None:
    """검은 봉투. lid는 뚜껑이 덮인 정도(1이면 닫힘, -1이면 활짝 열려 위로 젖혀짐)"""
    u, v = (q / s for q in turn(f, x, y, deg))
    W, H = 12.5, 8.0
    if lid < 0:  # 젖혀진 뚜껑은 봉투 뒤에 선다
        k = Fx(f.w, f.h)
        k.fill((v < -H + 1) & (v > -H + 9 * lid * (1 - np.abs(u) / W)) & (np.abs(u) < W), MOURN[1])
        k.fill((v < -H + 1) & (v > -H + (9 * lid + 2) * (1 - np.abs(u) / W)) & (np.abs(u) < W - 2), MOURN[2])
        lay(f, k)
    k = Fx(f.w, f.h)
    on = (np.abs(u) < W) & (np.abs(v) < H)
    k.fill(on, MOURN[2])
    k.fill(on & ((v > H - 1.6) | (u > W - 1.6)), MOURN[1])
    k.fill(on & ((v < -H + 1.3) | (u < -W + 1.3)), MOURN[4])
    fold = np.abs(np.abs(u) - (W - (H - v) * 0.86)) < 0.7  # 아래에서 접어 올린 두 솔기
    k.fill(on & fold & (v > 0), MOURN[1])
    if lid > 0:
        tip = -H + 9.4 * lid
        edge = -H + (tip + H) * (1 - np.abs(u) / W)
        k.fill(on & (v < edge), MOURN[3])
        k.fill(on & (np.abs(v - edge) < 0.75), MOURN[0])
        k.fill(on & (v < edge) & (v < -H + 1.3), MOURN[4])
        seal = np.hypot(u, v - tip + 0.6)
        k.fill(seal < 2.9, P["steel"][1])
        k.fill(seal < 2.2, P["steel"][3])
        k.fill((seal < 2.2) & (u + v - tip < -0.8), WHITE)
    lay(f, k)


def notice(f: Fx, x: float, y: float, w: float, h: float) -> None:
    """검은 테를 두른 잿빛 부고. (x, y)는 아래쪽 가운데. 글 대신 검은 깃 하나만 그려져 있다"""
    k = Fx(f.w, f.h)
    dx, dy = np.abs(k.X - x), y - k.Y
    on = (dx < w / 2) & (dy >= 0) & (dy < h)
    k.fill(on, P["ivory"][2])
    k.fill(on & (k.X < x), P["ivory"][3])
    for q in (0.33, 0.67):  # 접힌 자국
        k.fill(on & (np.abs(dy - h * q) < 0.6), P["ivory"][1])
    k.fill(on & ((dx > w / 2 - 2.2) | (dy > h - 2.2) | (dy < 2)), MOURN[1])
    if h > 16:
        a, b = (x - 4.5, y - h * 0.38), (x + 4.5, y - h * 0.82)
        p = bez(a, (x - 1, y - h * 0.68), b, 50)
        k.fill(tube(k, p, ws(50, lambda t: 0.7 if t < 0.25 else 2.7 * sin(pi * min(1, (t - 0.2) / 0.84)) ** 0.7)) > 0, MOURN[1])
        k.fill(tube(k, p[8:44], [0.6] * 36) > 0, P["steel"][2])
    lay(f, k)


def blackletter() -> list[Fx]:
    n = 11
    fs = frames(64, 56, n)
    # (x, y, 크기, 기울기, 뚜껑)
    keys = [(12, 14, 0.62, -34, 1), (21, 21, 0.8, 16, 1), (32, 36, 1.18, -7, 1), (32, 41, 1.06, 0, 0.5), (32, 43, 1.08, 0, -1), (32, 43, 1.06, 0, -1), (32, 43, 1.06, 0, -1), (32, 44, 0.96, 0, -1)]
    page = (0, 0, 0, 0, 14, 29, 28, 26)
    for k, f in enumerate(fs):
        if k < 2:  # 날아온 자취
            x, y = keys[k][:2]
            for off, w in ((-6, 1.5), (2, 1.7), (9, 1.4)):
                p = dense([polar(*polar(x, y, 8, 216), off, 126), polar(*polar(x, y, 8 + 9 * (k + 0.4), 216), off, 126)])
                p = [q for q in p if q[0] > 3 and q[1] > 3]
                if len(p) > 5:
                    f.put(tube(f, p, ws(len(p), spindle(w, 0.3))), WIND[1:], [0, 0.3, 0.55, 0.8])
        if k == 2:  # 턱 하고 부딪힌다
            fan(f, 32, 34, [(a, r) for a, r in ((-150, 26), (-118, 23), (-90, 26), (-62, 23), (-30, 26), (12, 23), (168, 23))], 3.2, WIND, 0, 0.62)
        if 4 <= k <= 6:  # 펼쳐지는 순간 새는 어둠
            r = (20, 28, 25)[k - 4]
            fan(f, 32, 30, [(a + (k - 5) * 5, r * q) for a, q in ((-172, 0.95), (-146, 1), (-119, 0.86), (-90, 1), (-61, 0.86), (-34, 1), (-8, 0.95))], 4.6, [P["void"][0], P["night"][0], P["night"][1], P["steel"][0], P["steel"][1]], 8)
        if k < len(keys):
            x, y, s, deg, lid = keys[k]
            g = Fx(64, 56)
            if page[k]:
                envelope(g, x, y, s, deg, lid)
                notice(g, x, y + 5, 19 * s, page[k])
                front = Fx(64, 56)
                envelope(front, x, y, s, deg, 0)
                front.cut(front.Y < y - 8 * s + 9 * s * (1 - np.abs(front.X - x) / (12.5 * s)))  # 종이는 봉투의 벌어진 입에서 나온다
                over(g, front)
            else:
                envelope(g, x, y, s, deg, lid)
            if k == 7:  # 위에서부터 깃으로 헤진다
                g.cut((g.Y - 33) / 14 + (holes(g, 1131, 6) - 0.5) * 1.5 < 0)
                g.clean(20)
            over(f, g)
    # 잿빛 깃: (튀어 나간 자리, 내려앉는 자리, 누운 각도, 길이, 나오는 프레임). 겹치면 사슬처럼 보여 자리를 떼어 둔다
    for i, (out, rest, lie, ln, born) in enumerate((((9, 21), (11, 41), -14, 17, 5), ((55, 19), (52, 43), 200, 18, 5), ((18, 9), (19, 24), -4, 17, 5), ((45, 9), (46, 20), 205, 17, 5), ((33, 25), (32, 46), -24, 16, 7))):
        a = float(np.degrees(np.arctan2(out[1] - 30, out[0] - 32)))
        for k in range(born, n):
            t = k - born
            go = 1 - 0.36 ** (t + 0.8)
            q = min(1, max(0, t - 0.6) / (n - 1.6 - born)) ** 1.2
            x, y = 32 + (out[0] - 32) * go, 28 + (out[1] - 28) * go
            x, y = x + (rest[0] - x) * q + 2.5 * sin(t * 1.5 + i), y + (rest[1] - y) * q
            # 튀어 나갈 때는 부챗살로 뻗고, 힘이 다하면 저마다 다른 쪽으로 눕는다
            deg = a + (lie - a) * min(1, t / 3) + 16 * sin(t * 1.3 + i * 2)
            size = ln * (1 if k < 10 else 0.8)
            m = size / 2 + 2
            feather(fs[k], min(max(x, m), 62 - m), min(max(y, m), 54 - m), size, 2.6, deg, GREY, 2.2)
    return fs


# ---------- 먼지 덩이 ----------

def lintball(f: Fx, x: float, y: float, r: float, rot: float, sx: float = 1.0) -> None:
    """실밥이 뒤엉킨 먼지 덩이. sx는 옆으로 눌린 정도"""
    for i in range(9):  # 삐져나온 실밥
        a = rot + i * 40 + (i * 37 % 17)
        p = bez(polar(x, y, r * 0.8, a), polar(x, y, r * 1.14, a + 4), polar(x, y, r * 1.24, a + 26), 24)
        p = [(x + (q - x) * sx, w) for q, w in p]
        f.fill(tube(f, p, [1.0] * 24) > 0, P["rock"][2])
        f.fill(tube(f, p, [0.6] * 24) > 0, LINT[2])
    k = Fx(f.w, f.h)
    dx, dy = (k.X - x) / sx, k.Y - y
    a = np.degrees(np.arctan2(dy, dx)) - rot
    rr = r * (1 + 0.05 * np.sin(np.radians(a * 5)) + 0.05 * np.sin(np.radians(a * 8 + 40)))
    d = np.hypot(dx, dy) / rr
    on = d < 1
    fuzz = n2(1141, d * 4 + 5, a / 26 % (360 / 26)) - 0.5
    shade(k, on, -(0.45 * dx + 0.65 * dy) / r + 0.5 * np.sqrt(np.clip(1 - d * d, 0, 1)) + fuzz * 0.5, LINT, [0.02, 0.38, 0.8])
    for j, (off, c) in enumerate(((0, P["rock"][2]), (120, P["rock"][2]), (240, P["rock"][2]), (60, P["ivory"][3]), (190, P["ivory"][3]))):  # 감긴 결
        p = [polar(x, y, r * (0.86 - 0.62 * t), rot + off + 200 * t) for t in np.linspace(0, 1, 60)]
        k.fill((tube(k, [(x + (q - x) * sx, w) for q, w in p], ws(60, spindle(1.0, 0.5))) > 0) & on, c)
    lay(f, k)


def swirl(f: Fx, x: float, y: float, r: float, side: int) -> None:
    """뭉게구름 위의 돌돌 말린 결"""
    p = [polar(x, y, r * (0.78 - 0.62 * t), (-150 if side > 0 else -30) + side * 420 * t) for t in np.linspace(0, 1, 70)]
    f.fill(tube(f, p, ws(70, lambda t: 1.05 - 0.3 * t)) > 0, LINT[0])


def dustpuff() -> list[Fx]:
    n = 11
    fs = frames(80, 56, n)
    gy = 52
    # (x, 반지름, 도는 각도, 눌림)
    roll = [(13, 8.6, 0, 1.0), (27, 10.4, 110, 1.0), (41, 12.0, 220, 1.0), (47, 13.4, 270, 0.8)]
    # 퍼지는 뭉치: (옆, 높이, 반지름, 말리는 쪽)
    lumps = [(0, 9, 9.0, 0), (-10, 6, 7.4, 0), (10, 6, 7.4, 0), (-20, 7, 8.2, -1), (20, 7, 8.2, 1), (-9, 18, 7.4, -1), (9, 19, 7.8, 1), (0, 26, 6.6, 1), (-29, 4, 4.8, 0), (29, 4, 4.8, 0)]
    keys = {4: (0.62, 0.86), 5: (0.92, 1.0), 6: (1.05, 0.98), 7: (1.12, 0.86)}
    # 흩어질 때의 뭉치: (x, y, 반지름, 말리는 쪽). 고르게 벌어지면 늘어놓은 공으로 보여 두셋씩 뭉쳐 둔다
    thin = {
        8: [(13, 48, 4.4, 0), (23, 45, 6.8, -1), (34, 47, 4.8, 0), (47, 48, 4.2, 0), (59, 44, 7.2, 1), (69, 48, 4.0, 0), (31, 29, 5.6, -1), (39, 32, 4.0, 0), (54, 22, 4.8, 1), (48, 25, 3.2, 0)],
        9: [(11, 49, 3.2, 0), (18, 46, 5.0, 0), (26, 48, 3.4, 0), (58, 48, 3.4, 0), (65, 45, 5.2, 0), (72, 49, 2.8, 0), (27, 23, 4.0, 0), (33, 26, 2.8, 0), (57, 15, 3.4, 0), (52, 18, 2.2, 0)],
        10: [(9, 50, 2.2, 0), (14, 48, 3.2, 0), (68, 48, 3.4, 0), (73, 50, 2.0, 0), (25, 17, 2.6, 0), (30, 19, 1.8, 0), (59, 10, 2.2, 0)],
    }
    for k, f in enumerate(fs):
        if k < 4:
            x, r, rot, sx = roll[k]
            trail = [(x - r - d, gy - q * 0.7 - h, q) for d, h, q in ((-3, 0, 3.4), (3, 1, 3.8), (10, 0, 3.0), (16, 2, 2.4), (22, 0, 1.8)) if x - r - d > q * 1.4 + 2]
            puff(f, trail, LINT, 1142, 1.5)
            for dy, ln in ((-r * 1.5, 10), (-r * 0.7, 14)):  # 굴러오는 바람 결
                a, b = max(3, x - r - ln), x - r - 1
                if k and b - a > 4:
                    p = dense([(a, gy - r + dy + 3), (b, gy - r + dy + 3)])
                    f.put(tube(f, p, ws(len(p), spindle(1.5, 0.7))), WIND[1:], [0, 0.3, 0.55, 0.8])
            if k == 3:  # 부딪혀 납작해진다
                fan(f, 57, gy - 15, [(a, 20) for a in (-84, -52, -18, 18, 50)], 3.2, [P["ivory"][0], P["ivory"][2], P["ivory"][3], WHITE], 0, 0.45)
            lintball(f, x, gy - r, r, rot, sx)
            continue
        cx = 42
        ps = list(thin.get(k, ()))
        if k in keys:
            far, m = keys[k]
            rise = max(0, k - 6) * 1.7
            for dx, h, r, s in lumps:
                q = r * m
                y = gy - max(q * 0.75, h * (0.7 + 0.35 * far)) - rise * (0.4 + h / 26)
                x = cx + dx * far * (0.98 if dx < 0 else 0.92)
                e = q * 1.35 + 2
                ps.append((min(max(x, e), 78 - e), min(max(y, e), gy - q * 0.6), q, s))
        for a in ((-160, -128, -96, -58, -24) if k == 4 else ()):  # 터져 나가는 힘
            p = dense([polar(cx, gy - 12, 24, a), polar(cx, gy - 12, 34, a)])
            p = [(min(max(u, 3), 77), max(v, 3)) for u, v in p]
            f.put(tube(f, p, ws(len(p), spindle(2.0, 0.4))), LINT[1:] + [WHITE], [0, 0.3, 0.55, 0.8])
        ps.sort(key=lambda q: q[1])
        puff(f, [q[:3] for q in ps], LINT, 1143, 2)
        for x, y, q, s in ps:
            if s:
                swirl(f, x, y, q, s)
    return fs


# ---------- 트림 ----------

def syrup(f: Fx, blobs: Sequence[tuple[float, float, float]], floor: float) -> None:
    """누런 물. 가까운 덩이끼리 붙고 윗면에 윤기가 돈다"""
    v = np.zeros(f.X.shape)
    for x, y, r in blobs:
        v += np.clip(1 - ((f.X - x) ** 2 + (f.Y - y) ** 2) / (r * 1.6) ** 2, 0, None) ** 2
    on = (v > 0.4) & (f.Y <= floor)
    h = np.sqrt(np.clip(v - 0.4, 0, 1.3))
    gy, gx = np.gradient(h)
    lit = 0.5 * gx + 0.85 * gy
    lit = sum(np.roll(lit, (j, i), (0, 1)) for j in (-1, 0, 1) for i in (-2, -1, 0, 1, 2)) / 15  # 덩이마다 튀는 반점을 고른다
    k = Fx(f.w, f.h)
    k.fill(on, BILE[2])
    k.fill(on & ((lit < -0.05) | (f.Y > floor - 2)), BILE[1])
    k.fill(on & ((lit < -0.2) | (h < 0.24)), BILE[0])
    k.fill(on & (lit > 0.07), BILE[3])
    k.fill(on & (lit > 0.13) & (h > 0.24) & (h < 0.86), BILE[4])
    over(f, k)


def bubble(f: Fx, x: float, y: float, r: float) -> None:
    d = np.hypot(f.X - x, f.Y - y)
    f.fill(d < r + 0.9, BILE[0])
    f.fill(d < r, BILE[3])
    f.fill((d < r) & (np.hypot(f.X - x + 0.8, f.Y - y + 0.8) > r * 0.86), BILE[2])
    f.fill(np.hypot(f.X - x + r * 0.32, f.Y - y + r * 0.36) < max(0.7, r * 0.34), WHITE)


def belch() -> list[Fx]:
    n = 11
    fs = frames(96, 64, n)
    gy = 59
    # (쏟아지는 물줄기의 위 끝과 아래 끝, 물결 꼬리, 물결 앞머리, 물결 높이)
    keys = [((0.0, 0.42), None), ((0.0, 1.0), (22, 34, 6)), ((0.0, 1.0), (18, 50, 8)), ((0.0, 1.0), (16, 66, 9.4)), ((0.0, 1.0), (15, 78, 9.6)), ((0.45, 1.0), (16, 83, 8.6)), (None, (18, 85, 7.4)),
            (None, (22, 86, 5.6)), (None, (26, 86, 4.4)), (None, (30, 85, 3.6)), (None, (34, 84, 3.0))]
    path = bez((8, 9), (27, 9), (30, 55), 100)
    for k, (pour, flood) in enumerate(keys):
        f = fs[k]
        blobs: list[tuple[float, float, float]] = []
        if pour:
            lo, hi = pour
            for t in np.arange(lo, hi, 0.05):
                x, y = path[min(99, int(t * 99))]
                wob = 1 + 0.16 * sin(t * 15 - k * 2.4)
                thin = min(1, 0.45 + (t - lo) * 1.6) if lo else 1  # 끊긴 물줄기는 위가 가늘다
                blobs.append((x, y, (3.0 + 2.8 * t**1.6) * wob * 0.78 * thin))
            if lo:  # 끊어지며 따로 떨어지는 방울
                blobs += [(24, 21, 2.4), (21, 13, 1.7)]
            if hi < 1:
                blobs.append((*path[int(hi * 99)], 6))
        if flood:
            x0, x1, h = flood
            step = 4.2
            for i, x in enumerate(np.arange(x0, x1, step)):
                t = (x - x0) / max(x1 - x0, 1)
                if k >= 8:
                    break
                hh = h * (0.52 + 0.48 * t**1.2) * (1 + 0.34 * sin(x / 5.6 - k * 1.9)) * min(1, 0.4 + (x - x0) / 14)
                blobs += [(x, gy - hh * 0.35, max(3.0, hh * 0.72))] + ([(x, gy - hh * 1.05, hh * 0.62)] if hh > 5 else [])
            if 1 <= k <= 6:  # 뭉글뭉글 밀려가는 물머리. 비탈을 이루며 아래 덩이가 앞선다
                blobs += [(x1 - h * 0.8, gy - h * 1.35, h * 0.72), (x1 - h * 0.1, gy - h * 0.95, h * 0.66), (min(x1 + h * 0.4, 88), gy - h * 0.42, h * 0.5)]
        if k in (1, 2, 3, 4):  # 떨어진 자리에서 튀는 물방울
            for a, r, z in ((-152, 11, 2.2), (-128, 15, 1.8)) if k % 2 else ((-140, 13, 2.4), (-165, 14, 1.7)):
                blobs.append((*polar(27, gy - 6, r, a), z))
        if flood and 2 <= k <= 6:  # 물머리에서 앞으로 튀는 방울
            for dx, dy, r in ((4, -25, 2.2), (10, -18, 1.8)) if k % 2 else ((-3, -27, 1.8), (8, -22, 2.4)):
                if flood[1] + dx < 91:
                    blobs.append((flood[1] + dx, gy + dy * flood[2] / 9.4, r))
        syrup(f, blobs, gy)
        if k >= 8:  # 웅덩이 셋으로 갈려 오므라든다
            q = (1.0, 0.8, 0.56)[k - 8]
            for x, rx in ((34, 11), (58, 15), (81, 8)):
                for c, dx, dy, z in ((BILE[0], 0, 0, 1.0), (BILE[2], 0, -0.4, 0.86), (BILE[3], -1, -0.8, 0.66), (BILE[4], -2, -1.2, 0.36)):
                    f.fill(np.hypot((f.X - x - dx) / (rx * q * z), (f.Y - gy + 2.2 - dy) / (3.0 * (0.5 + 0.5 * q) * z)) < 1, c)
        if flood and k >= 2:  # 부글거리는 거품
            x0, x1, h = flood
            for i, q in enumerate((0.3, 0.52, 0.76)):
                age = (k + i) % 3
                x = x0 + (x1 - x0) * q + (k % 2) * 3
                hh = h * (0.52 + 0.48 * q**1.2) * (1 + 0.34 * sin(x / 5.6 - k * 1.9))  # 물결의 그 자리 높이. 골에서 거품이 공중에 뜨지 않게 한다
                y = gy - max(3.4, hh * 1.05) - 0.5 * age
                if k < 8:
                    bubble(f, x, y, (1.7, 2.6, 3.4)[age])
                elif i == k - 8:  # 웅덩이에서 마지막으로 부푸는 거품
                    bubble(f, (58, 36, 60)[i], gy - 4, 2.4)
        if k >= 4:  # 스멀스멀 오르는 냄새
            for i, x in enumerate((38, 54, 70)):
                t = k - 4 - i * 0.7
                if t < 0.2:
                    continue
                y0 = gy - 16 - t * 2.4
                ln = min(20, 9 + t * 4)
                p = [(x + 3 * sin(s * 6.0 + k * 0.7 + i) * (0.4 + s), y0 - ln * s) for s in np.linspace(0, 1, 60)]
                f.put(tube(f, p, ws(60, spindle(2.8 if k < 9 else 2.1 if k == 9 else 1.5, 0.35))), STINK, [0, 0.3, 0.55, 0.8])
    return fs


# ---------- 명주실 ----------

def silkcoil() -> list[Fx]:
    n = 12
    fs = frames(56, 64, n)
    cx = 28
    # (감긴 높이, 품)
    keys = [(0.16, 1.0), (0.36, 1.0), (0.58, 1.0), (0.8, 1.0), (1.0, 1.0), (1.0, 0.84), (1.0, 0.94), (1.0, 0.84)]
    # 풀린 고리: (높이, 품, 기울기). 헐거워져 발치로 떨어져 내린다
    fallen = {8: [(20, 17, 3), (31, 22, -4), (42, 23, 3), (52, 21, -2), (57, 17, 1)], 9: [(39, 21, 4), (48, 23.5, -3), (55, 22, 2), (58, 16, 0)], 10: [(53, 23.5, 2), (57, 20, -1), (58, 12, 0)], 11: [(56, 23.5, 0), (58, 15, 0)]}
    turns = 3.9
    for k, f in enumerate(fs):
        if k in fallen:
            for half in (0, 1):
                for i, (y, rx, tilt) in enumerate(fallen[k]):
                    a = np.linspace(0, pi, 120) if half else np.linspace(pi, 2 * pi, 120)
                    ry = (4.4, 4.0, 3.2, 2.6)[k - 8]
                    seg = [(cx + rx * cos(q), min(y + tilt * cos(q) + ry * sin(q) + 1.3 * sin(q * 3 + i * 2), 61)) for q in a]
                    if k == 11:  # 토막토막 끊긴다
                        seg = seg[(14, 56)[i] : (54, 98)[i]]
                    ramp = SILK if half else [P["steel"][0], P["steel"][1], P["steel"][2]]
                    f.put(tube(f, seg, [1.6 if half else 1.3] * len(seg)), ramp, [0, 0.22, 0.46, 0.7][: len(ramp)])
            if k < 11:  # 끊겨 말려 떨어지는 실 끝
                for x, y, r, d in ((44, 12, 4.4, 40), (11, 24, 3.6, 200)) if k == 8 else ((47, 26, 4.2, 100), (8, 38, 3.4, 260)) if k == 9 else ((46, 41, 3.6, 160),):
                    p = curl(x, y, r, d, 0.7, 7)
                    f.put(tube(f, p, [1.5] * len(p)), SILK, [0, 0.22, 0.46, 0.7])
            continue
        hi, tight = keys[k]
        back, front, ends = [], [], []
        for way, a0, w in ((1, 0.4, 1.65), (-1, 2.2, 1.45)):  # 엇갈려 감기는 두 가닥. 고치처럼 가운데가 부르다
            seg: list[Pt] = []
            was = None
            for t in np.linspace(0, hi, int(1400 * hi)):
                a = a0 + way * 2 * pi * turns * t
                rx = (9 + 14 * sin(pi * min(1, 0.1 + t * 0.86)) ** 0.8) * tight
                q = (cx + rx * cos(a), 55 - 44 * t + 4.2 * sin(a) + 2.2 * way * cos(a))
                now = sin(a) > 0
                if was is not None and now != was:
                    (front if was else back).append((seg, w))
                    seg = seg[-1:]
                seg.append(q)
                was = now
            (front if was else back).append((seg, w))
            if k < 5:  # 앞서 달리는 실 끝
                x, y = seg[-1]
                ends.append((min(max(x, 5), 50), max(y, 5)))
        for seg, w in back:
            f.put(tube(f, seg, [w * 0.85] * len(seg)), [P["steel"][0], P["steel"][1], P["steel"][2]], [0, 0.3, 0.7])
        for seg, w in front:
            f.put(tube(f, seg, [w] * len(seg)), SILK, [0, 0.22, 0.46, 0.7])
        for x, y in ends:
            f.spark(x, y, 4, [P["foxfire"][2], P["steel"][4], WHITE])
        if k in (5, 7):  # 조이는 순간 팽팽한 실에 도는 윤기
            for x, y in ((8, 26), (47, 38), (13, 49)) if k == 5 else ((48, 24), (7, 38), (43, 50)):
                f.spark(x, y, 4, [P["foxfire"][2], P["steel"][4], WHITE])
    return fs


# ---------- 붉은 실 ----------

def yarn(f: Fx, pts: Sequence[Pt], w: float = 1.9, taper: bool = False) -> None:
    """꼬인 붉은 실 한 가닥"""
    if len(pts) < 3:
        return
    p = dense(pts, 0.5)
    k = Fx(f.w, f.h)
    on, u, s, lit = strip(k, p, ws(len(p), (lambda t: w * min(1, 0.35 + t * 4)) if taper else (lambda t: w)))
    shade(k, on, lit - 0.35 * (((s + u * 2) / 3.4) % 1 < 0.28), YARN, [-0.05, 0.62, 0.86])
    lay(f, k, P["red"][0])


def tassel(f: Fx, x: float, y: float, deg: float, s: float = 1.0) -> None:
    """실 끝의 술"""
    for i, d in enumerate((-20, 20, 0)):
        p = dense([(x, y), polar(x, y, 8.5 * s, deg + d)])
        k = Fx(f.w, f.h)
        k.fill(tube(k, p, ws(len(p), lambda t: 0.9 + 0.8 * t)) > 0, YARN[(1, 0, 2)[i]])
        lay(f, k, P["red"][0])
    k = Fx(f.w, f.h)
    k.fill(np.hypot(k.X - x, k.Y - y) < 2.3 * s, P["brass"][2])
    k.fill(np.hypot(k.X - x + 0.7, k.Y - y + 0.7) < 1.2 * s, P["brass"][3])
    lay(f, k, P["red"][0])


def bow(f: Fx, x: float, y: float, s: float, sway: float, loose: bool = False) -> None:
    """나비매듭. 고 둘과 아래로 늘어진 두 끝. loose면 아직 조이지 않아 가운데가 헐겁다"""
    for side in (-1, 1):  # 늘어진 끝
        p = bez((x, y), (x + side * 7 * s, y + 5 * s), (x + side * (9 * s) + sway, y + 12 * s), 50)
        yarn(f, p)
        tassel(f, *p[-1], 90 - side * 8 + sway * -4, min(1, s))
    for side in (-1, 1):
        p = [(x + side * s * 17 * sin(pi * t) ** 0.9, y - s * 9.5 * sin(2 * pi * t) * (0.62 if t > 0.5 else 1) - s * 2.5 * sin(pi * t)) for t in np.linspace(0, 1, 110)]
        yarn(f, p, 1.7)
    if loose:
        yarn(f, [(x + 4 * cos(a), y + 5 * sin(a)) for a in np.linspace(0.6, 0.6 + 1.9 * pi, 60)], 1.6)
        return
    k = Fx(f.w, f.h)  # 조인 고리
    dx, dy = k.X - x, k.Y - y
    on = (np.abs(dx) < 3.6) & (np.abs(dy) < 4.2) & (np.abs(dx) + np.abs(dy) < 6.4)
    k.fill(on, YARN[1])
    k.fill(on & (dx + dy > 2), YARN[0])
    k.fill(on & (dx + dy < -2.4), YARN[2])
    k.fill(on & (np.abs((dy - dx * 0.5) % 3) < 0.9), YARN[0])
    lay(f, k, P["red"][0])


def redthread() -> list[Fx]:
    n = 11
    fs = frames(88, 48, n)
    cx, cy = 46, 21

    def road(side: int, k: int) -> list[Pt]:
        """왼쪽 끝에서 매듭 자리까지 물결치며 날아오는 길, 이어서 크게 한 바퀴 도는 고"""
        amp = 9 if k < 3 else 6 if k < 5 else 3.5
        a = [(4 + (cx - 4) * t, cy + side * ((13 * (1 - t)) + amp * sin(t * 7.2 - k * 0.7) * sin(pi * t))) for t in np.linspace(0, 1, 120)]
        b = [(cx + 21 * sin(pi * t) * (1 if t < 1 else 0), cy + side * 13 * sin(2 * pi * t)) for t in np.linspace(0, 0.98, 90)]
        return a + b[1:]

    lead = (0.16, 0.34, 0.56, 0.86)
    for k, f in enumerate(fs):
        if k < 4:
            for side in (-1, 1):
                r = road(side, k)
                hi = int(len(r) * lead[k])
                yarn(f, r[:hi], 1.6, True)
                f.spark(*r[hi - 1], 4, FIRE[3:])
            continue
        if k < 9:  # 매듭에 이어진 두 가닥. 팽팽해졌다가 왼쪽부터 삭아 든다
            for side in (-1, 1):
                r = road(side, k)[:119]
                lo = (0, 0, 0, 26, 68)[k - 4]
                yarn(f, r[lo:], 1.6, True)
                if lo:
                    f.spark(*r[lo], 3, FIRE[3:])
        if k == 4:
            bow(f, cx, cy, 1.24, 0, True)
        elif k < 9:
            bow(f, cx, cy, (0.86, 1.0, 1.0, 1.0)[k - 5], (0, 2, -2, 1.5)[k - 5])
        elif k == 9:  # 매듭이 툭 풀려 고가 벌어지고 술이 떨어진다
            # 양쪽이 똑같이 벌어지면 눈썹과 눈으로 보여 엇갈리게 흩는다
            yarn(f, bez((cx - 22, cy - 2), (cx - 12, cy - 16), (cx - 3, cy + 4), 50), 1.6)
            yarn(f, bez((cx + 1, cy - 9), (cx + 13, cy + 7), (cx + 23, cy - 8), 50), 1.6)
            yarn(f, bez((cx - 2, cy + 9), (cx + 6, cy + 3), (cx + 13, cy + 10), 40), 1.4)
            tassel(f, cx - 12, cy + 11, 104)
            tassel(f, cx + 17, cy + 15, 70)
        if k == 5:  # 꽉 조인다. 고의 구멍 안에 빛이 들면 눈처럼 보여 바깥에만 둔다
            fan(f, cx, cy, [(a, 23 if abs(a) != 90 else 18) for a in (-150, -120, -90, -60, -30, 0, 30)], 3.2, FIRE[2:], 0, 0.6)
        if k in (7, 8):
            f.spark(cx + (-13 if k == 7 else 14), cy - 8, 4, FIRE[3:])
    # 삭아 떨어지는 실 토막
    tassel(fs[10], cx - 13, cy + 17, 112, 0.7)
    tassel(fs[10], cx + 19, cy + 18, 62, 0.7)
    for dx, dy, a in ((-18, -2, -30), (17, -4, 30), (5, 13, 20), (-1, 1, 80)):
        x, y = cx + dx * 1.15, cy + dy + 3
        p = [(x + u, y + v) for u, v in spin([(q, 2.2 - 0.14 * q * q) for q in np.linspace(-5, 5, 30)], (0, 0), a)]
        yarn(fs[10], p, 1.2)
    for a, r in ((-150, 22), (-84, 15), (-24, 24), (34, 17)):
        fs[10].spark(*polar(cx, cy, r, a), 3, FIRE[3:])
    return fs


# ---------- 뽕잎과 오디 ----------

BERRY = [
    "....t....",
    "...kkk...",
    "..khmmk..",
    ".kmmdhmk.",
    "khmdhmmdk",
    "kmmhmmdmk",
    "kdhmmdhdk",
    "kmmmdhmdk",
    ".kdhmmdk.",
    ".kdmmddk.",
    "..kdddk..",
    "...kkk...",
]


def berry(f: Fx, x: float, y: float, deg: float, ripe: bool = True) -> None:
    """오디. 알알이 뭉친 열매라 90도마다 끊어 돌린다"""
    g = np.rot90(np.array([list(r) for r in BERRY]), -round(deg / 90) % 4)
    c = {"k": INK, "h": P["purple"][3], "m": P["purple"][2], "d": P["purple"][0], "t": P["leaf"][4]} if ripe else {"k": INK, "h": P["red"][3], "m": P["red"][2], "d": P["red"][0], "t": P["leaf"][4]}
    h, w = g.shape
    x0, y0 = round(x - w / 2), round(y - h / 2)
    for j in range(h):
        for i in range(w):
            if g[j, i] != ".":
                f.px(x0 + i, y0 + j, c[g[j, i]])


def mulleaf(f: Fx, x: float, y: float, s: float, deg: float, face: float) -> None:
    """뽕잎. 밑이 심장 모양으로 파이고 가장자리가 톱니 같다. face는 보이는 폭 비율"""
    q = max(abs(face), 0.34)
    half = []
    for i, t in enumerate(np.linspace(0, 1, 15)):
        w = 0.47 * sin(pi * min(1, t**0.62)) ** 0.8 * (1.08 if i % 2 else 0.92)
        half.append((-0.5 + t * 1.0 - (0.13 if 0 < i < 4 else 0), w))
    pts = [(x + a * s, y + b * s * q) for a, b in half] + [(x + a * s, y - b * s * q) for a, b in half[::-1]]
    k = Fx(f.w, f.h)
    on = shape(k, spin(pts, (x, y), deg))
    u, v = turn(k, x, y, deg)
    up = 0.55 * sin(radians(deg)) - 0.83 * cos(radians(deg))
    lit = np.sign(v) * up
    ramp = [P["leaf"][1], P["leaf"][2], P["leaf"][3], P["leaf"][4]] if face > 0 else [P["leaf"][2], P["leaf"][3], P["leaf"][4], P["heal"][3]]
    k.fill(on, ramp[1])
    k.fill(on & (lit > 0), ramp[2])
    vein = (np.abs(v) < 0.6) | ((np.abs((u - np.abs(v) * 0.9 / q + s) % (s * 0.27)) < 0.8) & (np.abs(v) < s * 0.36 * q))
    k.fill(on & vein & (u < s * 0.4), ramp[0])
    k.fill(on & (np.abs(v) < 0.6) & (u < s * 0.3), ramp[3])
    lay(f, k)
    stem = dense([polar(x, y, s * 0.42, deg + 180), polar(x, y, s * 0.66, deg + 172)])
    for a, b in stem:
        f.px(a, b, P["leaf"][4])


def juice(f: Fx, x: float, y: float, t: int, seed: int, ripe: bool) -> None:
    """터진 오디의 물"""
    c = [P["purple"][0], P["purple"][1], P["purple"][2], P["purple"][3]] if ripe else [P["red"][0], P["red"][1], P["red"][2], P["red"][3]]
    if t == 0:
        fan(f, x, y - 2, [(a, r) for a, r in ((-172, 9), (-138, 8), (-100, 10), (-58, 8), (-24, 10), (2, 8))], 2.4, c, 4)
    elif t < 4:
        g = np.random.default_rng(seed)
        for i in range(4):
            a, sp = -160 + i * 46 + g.uniform(-8, 8), g.uniform(5, 7)
            px, py = polar(x, y - 2, 5 + sp * t, a)
            py += 1.9 * t * t
            if 4 < px < 67 and py < 58:
                f.put(tube(f, [(px, py)], [(0, 2.4, 2.0, 1.5)[t]]), c, [0, 0.25, 0.5, 0.8])
    if t:  # 바닥에 번진 자국
        w = (0, 5.5, 6.5, 6, 5, 3.6)[min(t, 5)]
        for dx, dy, q in ((0, seed % 3 - 1, 1.0), (w * 0.9, 1.4 - seed % 2 * 2, 0.45), (-w * 0.95, seed % 2 * 1.6, 0.5)):  # 크고 작은 얼룩
            f.fill(np.hypot((f.X - x - dx) / (w * q), (f.Y - 58.5 - dy) / (0.6 + 1.5 * q)) < 1, c[1])
            f.fill(np.hypot((f.X - x - dx + 1) / (w * q), (f.Y - 58 - dy) / (0.6 + 1.5 * q)) < 0.55, c[2])


def mulberries() -> list[Fx]:
    n = 11
    fs = frames(72, 64, n)
    # 오디: (떨어지는 자리, 닿는 시각, 익었는지)
    fruit = [(20, 1.6, True), (44, 2.0, True), (32, 2.9, False), (56, 3.3, True), (14, 4.0, True), (39, 4.5, True), (25, 5.4, True), (52, 5.9, False)]
    # 뽕잎: (자리, 닿는 시각, 크기, 처음 각도, 도는 빠르기)
    green = [(34, 2.0, 18, 20, 30), (15, 2.6, 17, 160, -34), (54, 2.7, 18, -30, 28), (26, 4.0, 19, 80, -26), (45, 4.4, 18, 200, 32), (60, 5.2, 16, 120, -30), (36, 6.0, 18, 10, 26)]
    gy = 59
    slant, drop = 5.0, 14.0
    for i, (x, at, ripe) in enumerate(fruit):  # 자국은 맨 뒤에 깔린다
        for k in range(n):
            t = int(np.ceil(k - at))
            if 0 <= t < 6 and k >= at:
                juice(fs[k], x, gy - 2, int(k - at + 0.001), 1180 + i, ripe)
    for i, (x, at, s, a, sp) in enumerate(green):
        for k in range(n):
            t = k - at
            m = s * 0.72 + 1
            if t < 0:
                px, py = x + slant * t + 3 * sin(k * 1.4 + i), gy - 8 + (drop - 3) * t
                if py < m - 5:
                    continue
                mulleaf(fs[k], min(max(px, m), 70 - m), max(py, m), s, a + sp * k, cos(k * 0.9 + i * 1.3) * 0.5 + 0.62)
            elif k < 7 + (i % 3) * 0.5:  # 쌓인 잎
                mulleaf(fs[k], min(max(x, m), 70 - m), gy - 6 - (i % 3), s, (8, -14, 172, 16, -8, 186, 4)[i], 0.42)
            else:  # 바람에 들려 오른쪽 위로 날아간다
                q = k - 6 - (i % 3) * 0.5
                z = s * (1, 0.86, 0.68, 0.5, 0.4)[min(4, int(q))]
                m = z * 0.72 + 1
                px, py = x + 4.0 * q + 0.8 * q * q, gy - 8 - (5.0 + i % 3 * 1.4) * q - (i % 2) * 2 * q
                if px < 70 - m and py > m:
                    mulleaf(fs[k], max(px, m), py, z, a + 40 * q, cos(q * 1.2 + i) * 0.5 + 0.6)
    for i, (x, at, ripe) in enumerate(fruit):
        for k in range(n):
            t = k - at
            if t < 0:
                px, py = x + slant * t, gy - 7 + drop * t
                if py > 7:
                    berry(fs[k], min(max(px, 7), 64), py, k * 90 + i * 90, ripe)
    return fs


# ---------- 연꽃 빛 ----------

def lotus_tip(t: np.ndarray) -> np.ndarray:
    """배가 부르고 끝이 뾰족한 연꽃잎"""
    return np.sin(pi * np.clip(t, 0, 1) ** 0.86) ** 0.75


# (벌어지는 각도, 길이, 폭). 뒤에서 앞으로
LOTUS_PETALS = [(-34, 0.92, 0.2), (34, 0.92, 0.2), (0, 1.0, 0.23), (-62, 0.9, 0.2), (62, 0.9, 0.2), (-86, 0.8, 0.17), (86, 0.8, 0.17), (-18, 0.82, 0.21), (18, 0.82, 0.21), (-48, 0.72, 0.19), (48, 0.72, 0.19), (0, 0.62, 0.21)]


def lotus(f: Fx, x: float, y: float, r: float, go: float) -> None:
    """옆에서 본 연꽃. go는 벌어진 정도"""
    k = Fx(f.w, f.h)
    for a, ln, w in LOTUS_PETALS:
        leaflet(k, x, y, r * ln, r * w, -90 + a * go, lotus_tip, LOTUS, a * go * -0.03 * r / 20)
    over(f, k)


def lotus_ring(f: Fx, x: float, y: float, r: float, w: float, ramp: Sequence[str], broken: float = 0) -> None:
    """연꽃 윤곽만 남은 빛. 속이 비어 몸이 비친다"""
    for j, (a, ln, wd) in enumerate((q for q in LOTUS_PETALS if q[1] > 0.75 and abs(q[0]) != 18)):
        t = np.linspace(0.34, 1, 40)
        half = lotus_tip(t) * r * wd * 0.92
        lift = -a * 0.03 * r / 20 * t**2
        side = [[polar(*polar(x, y, r * ln * tt, -90 + a), h * s + b, a) for tt, h, b in zip(t, half, lift)] for s in (-1, 1)]
        for p in side:
            p = p[int(40 * broken) :]
            p = dense(p)
            f.put(tube(f, p, ws(len(p), lambda q: w * (0.55 + 0.45 * q))), ramp, [0, 0.28, 0.56, 0.8][: len(ramp)])


def lotusglow() -> list[Fx]:
    n = 11
    fs = frames(72, 64, n)
    cx, cy = 36, 54
    keys = [(19, 0.12), (20, 0.32), (21, 0.7), (22, 1.0), (21.5, 1.0), (22, 1.0), (21.5, 1.0), (20, 1.0), (17, 0.8), (14, 0.5), (11, 0.25)]
    for k, f in enumerate(fs):
        if k == 3:  # 활짝 벌어지는 순간 꽃잎 사이로 새는 촛불빛. 연꽃 빛의 선을 끊지 않게 맨 뒤에 깐다
            fan(f, cx, cy, [(-90 + a, keys[k][0] * 1.5) for a in (-48, -17, 17, 48)], 2.0, CANDLE, 0, 0.72)
        for born in (2, 5):  # 꽃이 피며 더 큰 연꽃 빛이 번져 나간다
            t = k - born
            if 0 <= t <= 5:
                r = (27, 33, 37.5, 40, 42, 43)[t]
                lotus_ring(f, cx, cy, r, (2.2, 2.2, 2.0, 1.8, 1.6, 1.4)[t], LOTUS, (0, 0, 0, 0.2, 0.5, 0.74)[t])
        if keys[k]:
            r, go = keys[k]
            lotus(f, cx, cy, r, go)
            h = r * 0.3 * (1.1 if k % 2 else 0.94)
            p = bez((cx, cy - r * 0.36), (cx + (1 if k % 2 else -1), cy - r * 0.5), (cx, cy - r * 0.36 - h * 1.5), 40)
            f.put(tube(f, p, ws(40, lambda q: h * 0.5 * min(1, 0.6 + 2 * q) * (1 - q) ** 0.6)), CANDLE, [0, 0.22, 0.46, 0.7])
    for i, (px, py) in enumerate(scatter(1191, 9)):  # 꽃에서 떠오르는 반짝임
        for k in range(3 + i % 4, n):
            t = k - 3 - i % 4
            x, y = cx + (px - 0.5) * 46, 25 - 8 * py - 3.4 * t + abs(px - 0.5) * 24
            near = fs[k].a[..., 3][(np.abs(fs[k].X - x) < 4) & (np.abs(fs[k].Y - y) < 4)]
            if y > 5 and not near.any():  # 꽃잎의 선이나 다른 반짝임에 얹히면 얼룩으로 보인다
                fs[k].spark(x, y, (3, 4, 3, 2)[t % 4], [P["fire"][2], P["fire"][3], P["fire"][4], WHITE])
    return fs


# ---------- 갈라지는 돌 ----------

def stonecrack() -> list[Fx]:
    n = 11
    fs = frames(64, 56, n)
    cx, cy = 32, 27
    seeds = np.array([(-13, -9), (-3, -13), (8, -10), (16, -3), (-17, 1), (-6, -2), (5, 0), (13, 9), (-11, 10), (1, 12)], float) * 0.86
    g = np.random.default_rng(1201)
    move = [(g.uniform(0.85, 1.2), g.uniform(-26, 26)) for _ in seeds]

    def slab(f: Fx, i: int, x: float, y: float, rot: float, z: float, edge: str | None = INK) -> None:
        """돌판의 한 조각. 깨진 자리끼리 이가 맞는다"""
        k = Fx(f.w, f.h)
        u, v = turn(k, x, y, rot)
        u, v = u / z + seeds[i, 0], v / z + seeds[i, 1]
        wob = (n2(1202, u / 4, v / 4) - 0.5) * 3
        d = np.hypot(u[..., None] + wob[..., None] - seeds[:, 0], v[..., None] - wob[..., None] - seeds[:, 1])
        own = d[..., i]
        d2 = np.delete(d, i, axis=2).min(axis=2)
        rim = 18 - np.hypot(u, v * 1.08) + wob * 0.8
        deep = np.minimum((d2 - own) * 0.5, rim)
        on = deep > 0.35
        a = radians(rot)
        du, dv = u - seeds[i, 0], v - seeds[i, 1]
        sx, sy = du * cos(a) - dv * sin(a), du * sin(a) + dv * cos(a)
        slope = -(0.55 * sx + 0.83 * sy) / np.maximum(np.hypot(sx, sy), 0.1)
        grain = n2(1203, u / 1.6 + 9, v / 1.6) > 0.8
        k.fill(on, GRANITE[2])
        k.fill(on & grain, GRANITE[1])
        k.fill(on & (deep < 2.0) & (slope > 0.2), GRANITE[4])
        k.fill(on & (deep < 2.0) & (slope < -0.2), GRANITE[1])
        k.fill(on & (deep < 1.1) & (slope < -0.5), P["rock"][2])
        lay(f, k, edge)

    main = [(5, 9), (17, 13), (20, 20), (31, 21), (34, 32), (45, 33), (47, 41), (58, 46)]
    limbs = [[(20, 20), (24, 11), (30, 7)], [(31, 21), (22, 29), (20, 37)], [(34, 32), (42, 24), (51, 22)], [(45, 33), (40, 41), (42, 48)]]

    def fissure(f: Fx, grow: float, fat: float) -> None:
        """몸을 가로지르는 금. 가운데서 양 끝으로 번진다"""
        v = np.full(f.X.shape, -9.0)
        p = dense(main)
        m = len(p)
        half = int(m * 0.5 * grow)
        seg = p[m // 2 - half : m // 2 + half + 1]
        v = np.maximum(v, tube(f, seg, ws(len(seg), lambda t: 0.75 + fat * sin(pi * t) ** 0.8)))
        for limb in limbs:
            q = dense(limb)
            q = q[: int(len(q) * max(0, grow * 1.5 - 0.5))]
            if len(q) > 3:
                v = np.maximum(v, tube(f, q, ws(len(q), lambda t: 0.65 + fat * 0.6 * (1 - t))))
        f.fill(np.roll(v > 0, -1, 0) | np.roll(v > 0, -1, 1) | np.roll(v > 0, 1, 1), P["rock"][2])  # 어두운 굴에서도 금이 보이게 두른 테
        f.fill(np.roll(v > 0, (1, 1), (0, 1)) | np.roll(v > 0, 1, 0), P["ivory"][2])  # 패인 자리의 빛 받는 아랫단
        f.fill(v > 0, INK)

    crack = [None, None, None, (0.8, 1.6), (1, 1.8), (1, 1.6), (1, 1.3), (0.92, 0.9), (0.74, 0.6), (0.5, 0.3), None]
    for k, f in enumerate(fs):
        if crack[k]:
            fissure(f, *crack[k])
        if k < 2:  # 아직 한 덩이인 돌판. 둘째 칸에서 실금이 번진다
            z = (0.72, 0.86)[k]  # 처음부터 크면 맞는 사람을 다 가린다. 부풀어 오르다 터진다
            g = Fx(64, 56)
            wob = (n2(1202, (f.X - cx) / z / 4, (f.Y - cy) / z / 4) - 0.5) * 3
            g.fill(18.4 - np.hypot((f.X - cx) / z, (f.Y - cy) / z * 1.08) + wob * 0.8 > 0, P["rock"][1])
            for i, (sx, sy) in enumerate(seeds):
                slab(g, i, cx + sx * z, cy + sy * z, 0, z, None)
            if k == 0:
                v = (cx - f.X) * 0.03 + (cy - f.Y) * 0.045 + n2(1204, f.X / 4, f.Y / 3) * 0.6
                on = g.a[..., 3] > 0
                for c, th in zip((GRANITE[1], GRANITE[2], GRANITE[3]), (-9, -0.1, 0.72)):
                    g.fill(on & (v > th), c)
                g.fill(on & ~np.roll(on, (1, 1), (0, 1)), GRANITE[4])
            lay(f, g)
            if k == 0:
                fan(f, cx - 9, cy - 7, [(a, r) for a, r in ((-90, 13), (0, 13), (90, 13), (180, 13), (-45, 7), (45, 7), (135, 7), (-135, 7))], 2.6, FIRE[3:], 3)
            continue
        for i, (sx, sy) in enumerate(seeds):
            sp, spin_ = move[i]
            t = k - 1.7
            far = (1 - 0.58**t) * 1.4 * sp
            x, y = cx + sx * (1 + far), cy + sy * (1 + far) + 0.95 * t * t - 1.4 * t
            z = (1, 1, 0.94, 0.86, 0.8, 0.74, 0.68, 0.62, 0.56, 0.5, 0.42)[k]
            m = 6 * z + 3
            if y > 52 - m * 0.6:  # 바닥에 떨어져 구른다
                y = 52 - m * 0.6
            if k >= 3 and i in (5, 6) or k >= 9 and i == 3 or k == 10 and i in (0, 9):  # 가운데 두 조각은 금을 가려 터질 때 부서져 없어진다
                continue
            slab(f, i, min(max(x, m + 1), 62 - m), max(y, m), spin_ * t, z)
        if k == 2:
            fan(f, cx + 1, cy - 1, [(a, r) for a, r in ((-128, 26), (-60, 25), (-8, 28), (48, 25), (112, 22), (170, 26))], 3.6, FIRE[3:], 6)
    return fs


# ---------- 외뿔 ----------

def unihorn(f: Fx, x: float, y: float, ln: float, k_: int) -> None:
    """(x, y)가 끝인 외뿔. 살짝 위로 휘고 나사처럼 결이 돈다"""
    p = bez((x - ln, y + 1), (x - ln * 0.5, y + 7), (x, y - 1), 90)
    k = Fx(f.w, f.h)
    on, u, s, lit = strip(k, p, ws(90, lambda t: 5.0 * (1 - t) ** 0.72 * min(1, 0.2 + t * 4) + 0.4))  # 뿌리는 불 속으로 가늘어진다
    shade(k, on, lit, HORN, [-0.1, 0.25, 0.62, 0.92])
    k.fill(on & ((s + u * 2.6 + k_ * 2) % 6.4 < 1.2) & (lit < 0.95), HORN[1])
    lay(f, k)


def horncharge() -> list[Fx]:
    n = 11
    fs = frames(88, 56, n)
    cy = 27
    # (뿔 끝, 불꽃 꼬리 길이, 불꽃 굵기)
    keys = [(34, 14, 7.6), (52, 31, 10), (70, 47, 11.4), (84, 58, 11.4), (85, 62, 10.6), (85, 62, 8.4)]
    th = [0, 0.13, 0.28, 0.44, 0.6, 0.76, 0.9]
    hit = 50
    # 뿔 뿌리에서 뒤로 갈라지는 불꽃 혀: (벌어지는 정도, 굵기, 길이)
    tongues = [(0, 1.0, 0.98), (-7, 0.76, 0.76), (7, 0.76, 0.84), (-13, 0.5, 0.52), (13, 0.5, 0.46)]

    def blaze(f: Fx, v: np.ndarray, k: int, least: float = 0) -> None:
        """겹친 혀를 한 덩이 불로 고르고 뒤로 흐르는 결을 넣는다. 그대로 칠하면 실타래로 보인다.
        least보다 어두운 테두리는 칠하지 않는다. 불 위에 불을 겹칠 때 검은 점이 남지 않게 한다"""
        on = v > 0
        body, cnt = np.zeros(v.shape), np.zeros(v.shape)
        for dy in range(-2, 3):
            for dx in range(-3, 4):
                body += np.roll(np.where(on, v, 0), (dy, dx), (0, 1))
                cnt += np.roll(on, (dy, dx), (0, 1))
        flow = n2(1215, f.X / 13 + k * 1.9, f.Y / 3.4) * 0.7 + n2(1216, f.X / 6 + k * 2.6, f.Y / 2.2) * 0.3
        u = np.minimum(v * 3.0, body / np.maximum(cnt, 1) * 1.05 + (flow - 0.5) * 0.9 + 0.08)
        u = np.where(on, np.maximum(u, np.minimum(v, 0.2)), v)
        u = np.where(cnt > 17, np.maximum(u, 0.3), u)  # 혀 사이의 바늘구멍은 메운다
        f.put(np.where(u > least, u, -9), HORNFIRE, th)
        f.clean(8)
    for k, f in enumerate(fs):
        if k < 6:
            tip, tail, fat = keys[k]
            v = np.full(f.X.shape, -9.0)
            X = f.X + (n2(1211, f.X / 7 + k * 1.6, f.Y / 5) - 0.5) * 3
            Y = f.Y + (n2(1212, f.X / 8 + k * 1.6, f.Y / 5) - 0.5) * 3
            root = tip - (12, 24, 27, 28, 24, 13)[k]
            for i, (dy, w, q) in enumerate(tongues):
                x1 = max(root - tail * q, 6)
                wav = 3.0 * sin(k * 1.9 + i * 2.1)
                p = bez((root + 6, cy + 3 + dy * 0.16), (root - 4, cy + 3 + dy * 1.1), (x1, cy + 2 + dy * 1.15 + wav), 90)
                v = np.maximum(v, tube(f, p, ws(90, lambda t: fat * w * min(1, 0.5 + t * 2.4) * (1 - t) ** 0.72), X, Y))
            blaze(f, v, k)
        if 2 <= k <= 5:  # 꿰뚫린 자리에서 벌어지는 고리. 바닥의 불이 크게 번지기 전에 끊긴다
            t = k - 2
            rx, ry = (4, 6.5, 8.5, 10)[t], (13, 19, 22.5, 24)[t]
            for j in range(1 if t < 3 else 9):
                a0 = j * 40 if t >= 3 else 90
                loop(f, hit - 3 * t, cy, rx, ry, (2.8, 2.7, 2.3, 1.7)[t], HORNFIRE[2:], [0, 0.2, 0.42, 0.62, 0.8], a0, a0 + (24 if t == 3 else 180))
        if k < 6:
            g = Fx(88, 56)
            unihorn(g, keys[k][0], cy, (24, 34, 38, 40, 40, 38)[k], k)
            if k >= 4:  # 뿌리부터 불꽃으로 타 없어진다
                burn = keys[k][0] - (24, 12)[k - 4] + 9 * (n2(1213, g.X / 3, g.Y / 3) - 0.5)
                g.cut(g.X < burn)
                g.clean(6)
            over(f, g)
            # 뿔을 감고 뒤로 핥는 가는 불꽃. 뿌리는 불 속에 묻힌다
            v = np.full(f.X.shape, -9.0)
            ln = (24, 34, 38, 40, 40, 38)[k]
            for x0, dy, w, q in ((0.4, 6, 3.6, 0.5), (0.3, -6, 3.8, 0.5), (0.2, 0, 7.0, 0.6)):
                a = tip - ln + ln * x0
                p = bez((a + 3, cy + 3 + dy * 0.5), (a - 4, cy + 3 + dy * 1.3), (max(a - ln * q, 5), cy + 2 + dy * 1.1 + 2 * sin(k * 2.3 + dy)), 60)
                v = np.maximum(v, tube(f, p, ws(60, lambda t: w * min(1, 0.35 + t * 2) * (1 - t) ** 0.7), X, Y))
            blaze(f, v, k, 0.28)
            if k == 2:
                fan(f, hit + 17, cy, [(a, r) for a, r in ((-72, 21), (-38, 17), (0, 18), (38, 17), (72, 21), (108, 14), (-108, 14))], 3.2, [P["blue"][3], P["foxfire"][2], P["foxfire"][3], WHITE], 5)
        if k >= 4:  # 지나간 길의 바닥에 옮겨붙어 남는 푸른 불
            t = k - 4
            v = np.full(f.X.shape, -9.0)
            X = f.X + (n2(1214, f.X / 5, f.Y / 5 + k * 1.3) - 0.5) * 3
            for i, (x, big) in enumerate(((13, 0.7), (24, 1.0), (36, 0.8), (48, 1.12), (60, 0.86), (72, 0.66))):
                h = (10, 13, 20, 21, 18, 15, 12)[t] * big
                if i in ((3, 4, 5), (5,), (), (), (0,), (0, 5), (0, 2, 5))[t]:
                    continue
                y = 49 + 1.5 * sin(i * 1.9)
                sway = 3 * sin(k * 1.8 + i)
                for d, z in ((0, 1.0), (-0.2, 0.62), (0.22, 0.7)):  # 밑이 넓고 끝이 셋으로 갈라진 불꽃
                    p = bez((x + d * h * 0.7, y), (x + d * h * 1.3 + sway * 0.6, y - h * z * 0.5), (x + d * h * 0.9 - sway * 0.4, y - h * z), 40)
                    v = np.maximum(v, tube(f, p, ws(40, lambda q: h * 0.24 * min(1, 0.75 + q * 2) * (1 - q) ** 0.75), X, None))
            f.put(v, HORNFIRE[1:], [0, 0.16, 0.34, 0.52, 0.68, 0.84])
    return fs


# ---------- 내보내기 ----------

EFFECTS: list[tuple[str, Callable[[], list[Fx]], int, tuple[int, int]]] = [
    ("laughter", laughter, 12, (80, 64)), ("gravelift", gravelift, 11, (72, 64)), ("blackletter", blackletter, 12, (64, 56)), ("dustpuff", dustpuff, 13, (80, 56)),
    ("belch", belch, 13, (96, 64)), ("silkcoil", silkcoil, 13, (56, 64)), ("redthread", redthread, 12, (88, 48)), ("mulberries", mulberries, 13, (72, 64)),
    ("lotusglow", lotusglow, 11, (72, 64)), ("stonecrack", stonecrack, 14, (64, 56)), ("horncharge", horncharge, 14, (88, 56)),
]
