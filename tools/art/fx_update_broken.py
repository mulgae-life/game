"""하늘문 둘레 사냥터의 효과 애니메이션. 덜 그린 들판과 서기의 그림방의 아홉 → fx_update.py가 fx11.png로 묶는다

- 형식과 화풍은 fx_foes.py와 같다. 한 줄에 효과 하나, 반투명 없음.
- 방향이 있는 효과는 왼쪽에서 오른쪽으로 친다.
- 비쳐 보여야 하는 것(깨진 화면, 잔상, 베낀 몸)은 가로줄을 한 줄 걸러 비운다.
- 두루마리와 도장에는 글자 대신 물결줄과 무늬만 있다.
"""
from __future__ import annotations

import sys
from math import cos, radians, sin
from pathlib import Path
from typing import Callable, Sequence

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fx import FIRE, WHITE, Fx, Pt, bez, dense, polar, spindle, ws  # noqa: E402
from fx_foes import WIND, frames, lay, n2, puff, shade, strip, tube, turn  # noqa: E402
from fx_pass import over, sickle  # noqa: E402
from fx_vale import fan, shape, spin  # noqa: E402
from pix import INK, PAL as P  # noqa: E402

CYAN, PINK = P["void"][3], P["void"][4]
EDGE = [P["steel"][2], P["steel"][3], P["steel"][4], WHITE]
FILM = [P["hair"][0], P["hair"][1], P["hair"][2]]
CEL = [P["ivory"][3], P["blue"][3], P["blue"][4]]  # 구멍, 장면, 장면의 빛
GHOST = [P["blue"][2], P["blue"][3], P["blue"][4], P["steel"][4]]
BRONZE = [P["brass"][0], P["brass"][1], P["brass"][2], P["brass"][3], P["fire"][4]]
BLOCKS = [
    [P["teal"][0], P["teal"][1], P["teal"][2], P["teal"][3]],
    [P["foxfire"][0], P["foxfire"][1], P["foxfire"][2], P["foxfire"][3]],
    [P["leaf"][2], P["leaf"][3], P["leaf"][4], P["heal"][3]],
    [P["rose"][0], P["rose"][1], PINK, P["rose"][2]],
]
SHEET = [P["paper"][1], P["paper"][2], P["paper"][3], P["ivory"][3]]
WOOD = [P["dirt"][0], P["dirt"][1], P["dirt"][2], P["dirt"][3], P["dirt"][4]]
SEAL = [P["red"][0], P["red"][1], P["red"][2], P["red"][3]]
JADE = [P["teal"][0], P["teal"][1], P["teal"][2], P["teal"][3], WHITE]
LAMP = [P["fire"][1], P["fire"][2], P["fire"][3], P["fire"][4], WHITE]
LEAD = [P["steel"][4], P["steel"][2], P["steel"][1], P["steel"][0]]
RUBBER = [P["rose"][0], P["rose"][1], P["rose"][2], P["glow"][0]]
GLUE = [P["teal"][2], P["teal"][3], P["heal"][3], WHITE]
DUSTY = [P["rock"][3], P["rock"][4], P["rock"][5], P["ivory"][3]]


# ---------- 도구 ----------

def swish(f: Fx, a: Pt, b: Pt, w: float = 1.6, ramp: Sequence[str] = WIND[1:]) -> None:
    """a에서 b로 지나간 바람 결"""
    p = dense([a, b])
    f.put(tube(f, p, ws(len(p), spindle(w, 0.7))), ramp, [0, 0.3, 0.55, 0.8])


def box(f: Fx, x0: float, y0: float, x1: float, y1: float) -> np.ndarray:
    """양 끝을 품는 네모"""
    return (f.X >= round(x0)) & (f.X <= round(x1)) & (f.Y >= round(y0)) & (f.Y <= round(y1))


# ---------- 깨진 화면 ----------

def glitchcut() -> list[Fx]:
    n = 10
    fs = frames(72, 56, n)
    cx = 36
    # 화면이 갈라진 가로 조각: (위, 아래, 왼쪽 끝, 오른쪽 끝). 처음에는 반듯한 네모 하나라 폭이 같다
    rows = [(4, 10, -23, 23), (11, 18, -23, 23), (19, 24, -23, 23), (25, 34, -23, 23), (35, 41, -23, 23), (42, 51, -23, 23)]
    slip = {
        2: (1, -1, 2, -2, 1, -1), 3: (5, -5, 7, -8, 5, -4), 4: (-7, 9, -8, 11, -10, 7), 5: (4, -7, 5, -5, 8, -6),
        6: (7, -8, 9, -7, 6, -9), 7: (-9, 9, -8, 10, -9, 8), 8: (0, -9, 9, -8, 0, 12), 9: (0, 0, 9, -9, 0, 0),
    }
    # 조각이 닫히는 정도. 꺼지는 화면처럼 줄 하나로 납작해진다
    tall = {6: 0.74, 7: 0.42, 8: 0.0, 9: 0.0}
    long = {6: 0.92, 7: 0.76, 8: 0.6, 9: 0.34}
    blade = Fx(72, 56)
    sickle(blade, (58, 3), (40, 34), (13, 53), 11, 0, 1, EDGE, (0, 0.24, 0.46, 0.66))
    for k, f in enumerate(fs):
        if k == 0:  # 칼끝이 먼저 지나고 화면에 줄이 튄다
            sickle(f, (58, 3), (40, 34), (13, 53), 9, 0, 0.66, EDGE, (0, 0.24, 0.46, 0.66))
            for y, x0, x1, c in ((14, 20, 40, CYAN), (31, 42, 62, PINK)):
                f.fill(box(f, x0, y, x1, y + 1) & (f.a[..., 3] == 0), c)
        elif k == 1:
            over(f, blade)
            for y, x0, x1, c in ((10, 14, 34, PINK), (23, 48, 66, CYAN), (40, 36, 58, PINK), (45, 6, 17, CYAN)):
                f.fill(box(f, x0, y, x1, y + 1) & (f.a[..., 3] == 0), c)
        else:
            for i, (y0, y1, x0, x1) in enumerate(rows):
                dx = slip[k][i]
                if not dx:
                    continue
                q, z = tall.get(k, 1), long.get(k, 1)
                mid, half = (y0 + y1) / 2, (y1 - y0) / 2 * q
                top, bot = round(mid - half), round(mid + half) + (1 if q < 0.3 else 0)
                a, b = cx + dx + x0 * z, cx + dx + x1 * z
                strip_ = box(f, a, top, b, bot)
                if q > 0.3:
                    f.fill(strip_ & (f.Y % 2 == y0 % 2), P["void"][2])
                    f.fill(box(f, a, top, b, top), P["purple"][2])
                    f.fill(box(f, a, top, a + 1, bot), CYAN)
                    f.fill(box(f, b - 1, top, b, bot), PINK)
                else:
                    f.fill(strip_, WHITE)
                    f.fill(box(f, a, top, a + 5, bot), CYAN)
                    f.fill(box(f, b - 5, top, b, bot), PINK)
                    continue
                # 칼자국도 조각마다 따로 밀리고, 붉은빛과 푸른빛이 양옆으로 샌다
                src = blade.a.copy()
                own = np.roll(src, dx, 1)
                for off, c in ((-3, CYAN), (3, PINK)):
                    f.fill((np.roll(src, dx + off, 1)[..., 3] > 0) & strip_, c)
                on = (own[..., 3] > 0) & strip_
                f.a[on] = own[on]
    return fs


# ---------- 되감기 ----------

def film(f: Fx, pts: Sequence[Pt], w: float, phase: float) -> None:
    """구멍이 줄줄이 난 필름 띠. 칸마다 잔상과 같은 푸른 장면이 들었다"""
    on, u, s, _ = strip(f, pts, [w] * len(pts))
    at = s + phase
    d = np.abs(u) * w
    on = on & (s > 0) & (s < s.max())  # 끝은 둥글지 않고 가위로 자른 듯 반듯하다
    k = Fx(f.w, f.h)
    k.fill(on, FILM[0])
    k.fill(on & (d > w - 0.8), FILM[2])
    if w > 4:  # 장면은 넓고 어두운 칸막이는 또렷해야 밧줄로 보이지 않는다
        cell = at % 13
        pic = on & (d < w - 3.2) & (cell > 2.6)
        k.fill(pic, CEL[1])
        k.fill(pic & (cell < 5.4), CEL[2])
        k.fill(on & (d > w - 2.4) & (d < w - 1.1) & (at % 4.333 < 2), CEL[0])
    else:
        k.fill(on & (d < w - 1.2) & (at % 7 > 2.4), CEL[1])
    lay(f, k)


def reel(f: Fx, x: float, y: float, r: float, rot: float) -> None:
    """필름을 감는 둥근 통. 구멍 셋이 돈다"""
    k = Fx(f.w, f.h)
    d = np.hypot(k.X - x, k.Y - y)
    k.fill(d < r, P["steel"][2])
    k.fill((d < r) & (k.X - x + k.Y - y < -r * 0.3), P["steel"][3])
    k.fill((d < r) & (d > r - 1.1) & (k.X - x + k.Y - y < 0), P["steel"][4])
    for i in range(3):
        px, py = polar(x, y, r * 0.56, rot + 120 * i)
        k.fill(np.hypot(k.X - px, k.Y - py) < r * 0.25, INK)
    k.fill(d < max(0.8, r * 0.16), P["brass"][3])
    lay(f, k)


def ghost(f: Fx, x: float, y: float, z: float, ramp: Sequence[str]) -> None:
    """한 걸음 전의 잔상. 줄을 걸러 비워 비쳐 보인다. 팔다리가 벌어져야 열쇠 구멍으로 보이지 않는다"""
    k = Fx(f.w, f.h)
    u, v = (f.X - x) / z, (f.Y - y) / z
    au = np.abs(u)
    on = np.hypot(u / 6.6, (v + 9.5) / 6.4) < 1
    on |= (v > -5) & (v < 9) & (au < 3.8 + np.clip(v, 0, 9) * 0.16)
    on |= (au > 2) & (au < 10) & (np.abs(v + 4.4 - au * 0.75) < 2.1)
    on |= (v >= 6) & (v < 16) & (np.abs(au - 2.4 - (v - 6) * 0.36) < 2.3)
    k.fill(on, ramp[1])
    k.fill(on & (u + v * 0.3 < -3.4), ramp[2])
    edge = on & ~(np.roll(on, 1, 1) & np.roll(on, -1, 1) & np.roll(on, 1, 0) & np.roll(on, -1, 0))
    k.fill(edge, ramp[2])
    f.cut(np.roll(on, -1, 1) | np.roll(on, 1, 1) | on)
    over(f, k)
    f.cut(on & ~edge & (np.round(f.Y) % 2 == 0))


def rewind() -> list[Fx]:
    n = 11
    fs = frames(64, 64, n)
    cx = cy = 32
    # (바깥 반지름, 안쪽 반지름, 감긴 각도, 굵기, 머리의 각도)
    # 두 끝이 만나면 고리로 읽히므로 통에 감기기 전에는 한 바퀴를 채우지 않는다
    keys = [(24.6, 24.6, 95, 5.6, 0), (24.6, 24.6, 190, 5.6, -80), (24.6, 24.6, 280, 5.6, -165), (24.6, 24.6, 326, 5.6, -240), (24.6, 24.6, 334, 5.6, -300), (24.6, 24.6, 334, 5.6, -360),
            (24.6, 21, 338, 5.2, -425), (21, 14, 345, 4.6, -500), (16, 9, 520, 3.4, -590), (10.5, 7, 560, 2.6, -690), (0, 0, 0, 0, 0)]
    # 잔상 둘이 오른쪽에서 제자리로 되돌아와 하나로 겹친다. 셋이면 몸을 다 가린다
    back = {2: (12,), 3: (13, 4), 4: (11, 1), 5: (0,), 6: (0,), 7: (0,)}
    for k, f in enumerate(fs):
        r0, r1, span, w, head = keys[k]
        for i, off in enumerate(back.get(k, ())):
            ghost(f, cx + off, cy + 1, 0.86 if k < 7 else 0.5, GHOST[0:3] if i == 0 and k < 5 else GHOST[1:])
        if span:
            m = int(span * 1.1)
            # 꼬리(바깥)에서 머리(안)로 감아 들어간다. 각도가 줄어드는 쪽이 되감는 쪽이다
            pts = [polar(cx, cy, r0 + (r1 - r0) * t, head + span * (1 - t)) for t in np.linspace(0, 1, m)]
            film(f, pts, w, k * 5)
        if k in (8, 9):
            reel(f, cx, cy, (0, 6.4, 6)[k - 7], -k * 40)
        if k == 10:
            fan(f, cx, cy, [(a, 13) for a in range(0, 360, 90)], 3.4, FIRE[4:], 3, 0)
    return fs


# ---------- 넘침 ----------

def block(f: Fx, x: float, y: float, s: int, ramp: Sequence[str], hollow: bool = False) -> None:
    """모서리가 빛나는 네모 조각. (x, y)는 가운데. hollow면 테두리만 남았다"""
    x0, y0 = round(x - s / 2), round(y - s / 2)
    x1, y1 = x0 + s - 1, y0 + s - 1
    if x0 < 1 or y0 < 1 or x1 > f.w - 2 or y1 > f.h - 2:
        return
    if hollow:
        f.fill(box(f, x0, y0, x1, y1) & ~box(f, x0 + 1, y0 + 1, x1 - 1, y1 - 1), ramp[2])
        return
    k = Fx(f.w, f.h)
    k.fill(box(k, x0, y0, x1, y1), ramp[1])
    k.fill(box(k, x0, y0, x1 - 1, y1 - 1), ramp[2])
    k.fill(box(k, x0, y0, x1 - 1, y0) | box(k, x0, y0, x0, y1 - 1), ramp[3])
    if s > 5:
        k.px(x0 + 1, y0 + 1, WHITE)
    lay(f, k)


def bowl(f: Fx, x: float, y: float, z: float, front: bool) -> None:
    """놋그릇. (x, y)는 굽의 바닥 가운데. 담긴 것 뒤와 앞을 따로 그린다"""
    k = Fx(f.w, f.h)
    u, v = (k.X - x) / z, (k.Y - y) / z
    lip = np.hypot(u / 15, (v + 13) / 3.4)
    if not front:
        k.fill(lip < 1, BRONZE[0])
        lay(f, k)
        return
    t = np.clip((v + 13) / 11, 0, 1)
    wall = (v >= -13) & (v < -2) & (np.abs(u) < 15 * np.sqrt(np.clip(1 - t**2.6, 0, 1))) & (lip >= 0.84)
    foot = (v >= -3) & (v <= 0) & (np.abs(u) < 6)
    shade(k, wall | foot, -u / 15 * 0.7 - v / 40 + 0.1, BRONZE[1:], [-0.1, 0.38, 0.72])
    k.fill((lip < 1) & (lip >= 0.8) & (v > -13), BRONZE[3])
    k.fill(wall & (u > 9), BRONZE[0])
    lay(f, k)


def overflow() -> list[Fx]:
    n = 12
    fs = frames(64, 64, n)
    cx, gy = 32, 61
    g = np.random.default_rng(711)
    pull = 9.0
    # 솟아서 양옆으로 쏟아지는 조각: (나오는 때, 떨어지는 자리, 바닥에서의 높이, 내려앉는 때, 위 빠르기, 크기, 빛깔)
    flow = []
    piles: dict[int, int] = {}
    for i in range(24):  # 더 많으면 조각끼리 겹쳐 가느다란 토막만 보인다
        born = 1.2 + i * 0.13
        side = -1 if i % 2 else 1
        col = side * (3 if i % 4 < 2 else 4)
        s = int(g.integers(6, 9))
        h = piles.get(col, 0)
        stay = h < (16 if abs(col) == 3 else 9)  # 다 찬 자리에 떨어진 조각은 닿자마자 사라진다
        if stay:
            piles[col] = h + s
        up = g.uniform(17, 24)
        fall = 14 - h
        flow.append((born, cx + col * 7.2 - side * 1.5, h + s / 2, born + (up + np.sqrt(up * up + 2 * pull * fall)) / pull, up, s, (0, 1, 2, 1, 3, 0, 1, 2)[i // 2 % 8], stay))
    flow.sort(key=lambda b: b[-1])  # 쌓인 조각이 앞에 놓여야 뒤이어 떨어지는 것이 그 뒤로 숨는다
    for k, f in enumerate(fs):
        z = (0.86, 1, 1, 1, 1, 1, 1, 1, 1, 0.86, 0.62, 0.4)[k]
        by = gy + (0, 0, 1, 0, 1, 0, 1, 0, 0, 0, 0, 0)[k]
        bowl(f, cx, by, z, False)
        # 그릇 안에서 부풀어 오르는 더미. 뒷줄부터 그려 앞줄이 덮는다
        tier = (1, 2, 3, 2, 2, 2, 2, 1, 1, 0, 0, 0)[k]
        for row in range(tier - 1, -1, -1):
            for j in range(-(4 - row), 5 - row, 2):
                y = by - 14 - row * 6 + abs(j) * 0.6 + (j // 2 + k) % 2 - (k in (2, 3, 4)) * row
                block(f, cx + j * 3.1, y, 7, BLOCKS[(1, 0, 2, 1, 3, 0)[(j + row * 2 + 12) % 6]])
        bowl(f, cx, by, z, True)
        for i, (born, rx, rh, land, up, s, c, stay) in enumerate(flow):
            t = k - born
            if t < 0:
                continue
            if k >= land and not stay:
                continue
            if k >= land:  # 내려앉은 조각은 테두리만 남았다가 줄어든다
                late = k - max(land, 8.2 + (i * 7 % 10) / 10)
                if late < 2.7:
                    block(f, rx, gy - rh, s if late < 1.6 else s - 2, BLOCKS[c], late > 0.7)
            else:
                p = t / (land - born)
                # 처음부터 양쪽으로 갈라져야 가운데의 몸이 보인다
                block(f, cx + (rx - cx) * p**0.5, max(by - 16 - up * t + pull / 2 * t * t, 6), s, BLOCKS[c])
    return fs


# ---------- 기다림 ----------

def loading() -> list[Fx]:
    n = 12
    fs = frames(48, 48, n)
    c = 23.5
    for k, f in enumerate(fs):
        for i in range(8):
            # 가운데를 화소의 모서리에 맞춰야 점이 찌그러지지 않는다
            x, y = (round(p - 0.5) + 0.5 for p in polar(c, c, 16.5, -90 + 45 * i))
            behind = (k - i) % 8  # 앞장선 점에서 몇 걸음 뒤인지
            off = k - (4 + i)  # 꺼진 지 얼마나 되었는지
            d = np.hypot(f.X - x, f.Y - y)
            if off < 0:
                r = max(3, (5, 4, 4, 4, 3, 3, 3, 3)[behind] - (k == 0))  # 정수라야 둘레에 혹이 돋지 않는다
                tone = (0, 1, 1, 2, 2, 3, 3, 3)[behind]
                ramp = ([P["blue"][3], P["foxfire"][3], WHITE], [P["blue"][3], P["blue"][4], P["steel"][4]], [P["blue"][2], P["blue"][3], P["blue"][4]], [P["blue"][1], P["blue"][2], P["blue"][3]])[tone]
                f.fill(d < r + 1, P["blue"][0])
                f.fill(d < r, ramp[0])
                f.fill(np.hypot(f.X - x + 0.5, f.Y - y + 0.5) < r - 0.7, ramp[1])
                f.fill(np.hypot(f.X - x + 1, f.Y - y + 1) < r - 2, ramp[2])
            elif off == 0:  # 톡 꺼지며 테만 남는다
                f.fill((d < 5.4) & (d > 3.6), P["blue"][4])
                f.fill((d < 5.4) & (d > 3.6) & (f.X + f.Y < x + y - 2), WHITE)
            elif off == 1:
                f.fill((d < 2.8) & (d > 1.6), P["blue"][3])
    return fs


# ---------- 풀칠벌레 ----------

def dashbox(f: Fx, x0: float, y0: float, w: float, h: float, march: float, knob: int = 4, grow: float = 1) -> None:
    """점선 상자. march만큼 점선이 돌고 knob은 모서리 손잡이의 크기, grow는 그려진 몫"""
    x1, y1 = x0 + w, y0 + h
    loop = dense([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], 0.5)
    k = Fx(f.w, f.h)
    for i, (x, y) in enumerate(loop):
        s = i * 0.5
        if i > len(loop) * grow or ((s - march) % 9) >= 5:
            continue
        for a in (0, 1):
            for b in (0, 1):
                k.px(int(x) + a, int(y) + b, WHITE)
    lay(f, k)
    q = knob / 2
    for i, (x, y) in enumerate(((x0, y0), (x1, y0), (x1, y1), (x0, y1))):
        if grow < 1 and i / 4 > grow:
            continue
        k = Fx(f.w, f.h)
        k.fill(box(k, x - q, y - q, x + q, y + q), P["blue"][3])
        if knob > 2:
            k.fill(box(k, x - q, y - q, x + q - 1, y + q - 1), P["blue"][4])
        lay(f, k)


def doll(f: Fx, x: float, y: float, z: float) -> None:
    """오려 낸 종이 인형. 베낀 몸이라 줄을 걸러 비운다"""
    u, v = (f.X - x) / z, (f.Y - y) / z
    on = np.hypot(u / 6.4, (v + 11) / 6.2) < 1
    on |= (np.abs(v + 1.6) < 2.6) & (np.abs(u) < 11)
    on |= (v > -5) & (v < 9) & (np.abs(u) < 4 + np.clip(v, 0, 9) * 0.42)
    on |= (v >= 7) & (v < 17) & (np.abs(np.abs(u) - 4.4) < 3)
    k = Fx(f.w, f.h)
    k.fill(on, P["paper"][3])
    k.fill(on & (u + v * 0.4 < -1.5), WHITE)
    k.fill(on & (u - 1 > 3), P["paper"][2])
    lay(f, k, P["steel"][1])
    inner = on & np.roll(on, 1, 1) & np.roll(on, -1, 1)
    f.cut(inner & (np.round(f.Y) % 2 == 0))


def pastebox() -> list[Fx]:
    n = 12
    fs = frames(80, 64, n)
    w, h = 32, 50
    ax, ay = 20, 6
    bx, by = 44, 8
    # 끝에는 상자가 저마다 가운데로 오므라들며 닫힌다
    shut = (0, 0, 0, 0, 0, 0, 0, 0, 0.0, 0.3, 0.6, 0.84)
    for k, f in enumerate(fs):
        q = 1 - shut[k]
        knob = 4 if q > 0.5 else 2

        def frame(x: float, y: float) -> None:
            dashbox(f, round(x + w / 2 * (1 - q)), round(y + h / 2 * (1 - q)), round(w * q), round(h * q), k * 2, knob, 0.55 if k == 0 else 1)

        frame(ax, ay)
        if 3 <= k <= 8:  # 뒤에 놓인 상자의 점선과 손잡이가 앞 상자 쪽으로 비치면 두 상자가 엉켜 보인다
            f.cut(f.X >= bx - 5 * (k == 3))
        if k in (1, 2):  # 몸을 위에서 아래로 훑어 베낀다
            y = ay + (0, 14, 36)[k]
            f.fill(box(f, ax + 3, y, ax + w - 3, y + 1), CYAN)
            f.fill(box(f, ax + 3, y + 1, ax + w - 3, y + 1), WHITE)
            f.fill(box(f, ax + 3, y - 3, ax + w - 3, y - 3) | box(f, ax + 3, y - 6, ax + w - 3, y - 6), P["foxfire"][1])
        if k == 3:  # 똑같은 상자가 위에서 옆자리로 내려온다
            doll(f, bx + w / 2 - 5, by + h / 2 - 4, 1.1)
            frame(bx - 5, by - 5)
        if k >= 4:
            if k in (4, 5):  # 철컥 맞물리는 순간 테두리가 빛난다
                for g, c in ((3, FIRE[3]), (2, FIRE[5])) if k == 4 else ((2, FIRE[4]),):  # 안쪽까지 칠하면 점선이 묻힌다
                    f.fill(box(f, bx - g, by - g, bx + w + g, by + h + g) & ~box(f, bx, by, bx + w, by + h), c)
            if k < 11:
                doll(f, bx + w / 2, by + h / 2 + 1, 1.1 * max(0.3, q))
            frame(bx, by)
    return fs


# ---------- 두루마리 ----------

def rod(f: Fx, x: float, y: float, half: float, r: float, z: float = 1) -> None:
    """두루마리의 축. 양 끝에 놋 꼭지가 달렸다"""
    k = Fx(f.w, f.h)
    on = box(k, x - half - 2, y - r, x + half + 2, y + r)
    shade(k, on, -(k.Y - y) / r, WOOD, [-0.6, -0.1, 0.35, 0.8])
    for s in (-1, 1):
        d = np.hypot(k.X - x - s * (half + 3.6 * z), k.Y - y)
        k.fill(d < 2.7 * z, P["brass"][1])
        k.fill((d < 2.7 * z) & (k.X - x - s * (half + 3.6 * z) + k.Y - y < 0.6), P["brass"][3])
    lay(f, k)


def roll(f: Fx, x: float, y: float, half: float, r: float) -> None:
    """아직 말려 있는 종이 뭉치"""
    k = Fx(f.w, f.h)
    on = box(k, x - half, y - r, x + half, y + r)
    shade(k, on, -(k.Y - y) / r, [P["paper"][0], *SHEET], [-0.55, -0.1, 0.3, 0.75])
    for s in (-1, 1):
        side = np.hypot((k.X - x - s * half) / 1.6, (k.Y - y) / r)
        k.fill(side < 1, P["paper"][1])
        k.fill(side < 0.5, P["dirt"][1])
    lay(f, k)


def patchscroll() -> list[Fx]:
    n = 12
    fs = frames(80, 72, n)
    cx, half = 22, 13  # 몸의 왼쪽에 걸어 얼굴과 오른쪽 절반이 늘 보인다
    foot = (15, 30, 47, 62, 64, 64, 64, 64, 50, 34, 18, 0)
    thick = (7, 6.4, 5.4, 4, 3.4, 3.4, 3.4, 3.4, 4.6, 5.8, 6.4, 0)
    for k, f in enumerate(fs):
        top = 6
        if foot[k]:
            low = foot[k]
            k_ = Fx(80, 72)
            sway = np.sin(k_.Y / 11 - k * 1.1) * (1.2 if k in (3, 4, 8, 9) else 0.4)
            u = k_.X - cx - sway
            page = (np.abs(u) < half) & (k_.Y >= top) & (k_.Y <= low)
            k_.fill(page, SHEET[2])
            k_.fill(page & (u < -half + 3), SHEET[3])
            k_.fill(page & (u > half - 3), SHEET[1])
            k_.fill(page & (k_.Y > low - thick[k] - 2), SHEET[1])
            k_.fill(page & (k_.Y < top + 6), SHEET[0])
            for i in range(6):  # 고친 내역: 네모 점과 물결줄
                y = 15 + i * 7
                if y > low - thick[k] - 2:
                    break
                wavy = np.abs(k_.Y - y - np.round(0.8 * np.sin(u * 1.1))) < 0.6
                k_.fill(page & wavy & (u > -5) & (u < (9, 5, 8, 2, 8, 4)[i]), P["night"][3])
                k_.fill(box(k_, cx - 9 + round(sway[y + 24, 0]), y - 1, cx - 7 + round(sway[y + 24, 0]), y + 1), (P["teal"][1], P["red"][2], P["blue"][2])[i % 3])
            lay(f, k_)
            if 5 <= k <= 9:  # 도장 자국은 종이와 함께 말려 올라간다
                g = Fx(80, 72)
                mark(g, 28, 49, 0.95)
                g.cut(g.Y > low - 1)
                over(f, g)
            roll(f, cx, low - 1, half + 1, thick[k] / 2 + 1)
            rod(f, cx, top, half, 2)
        if k in (3, 4, 5, 6, 7):
            x, y, d = ((58, 20, 24), (28, 47, 0), (39, 35, 10), (56, 22, 18), (68, 13, 26))[k - 3]
            if k == 4:
                fan(f, 28, 49, [(a, r) for a, r in ((-22, 25), (12, 26), (42, 23), (138, 23), (168, 25), (202, 24))], 4.8, FIRE[2:], 0, 0.45)
            jade(f, x, y, (0.95, 1.05, 0.95, 0.72, 0.46)[k - 3], d)
        if k == 11:
            roll(f, cx, 9, 8, 3)
            rod(f, cx, 6, 8, 1, 0.6)
    return fs


def mark(f: Fx, x: float, y: float, z: float) -> None:
    """붉은 도장 자국. 네모 안에 다 되었다는 꺾쇠"""
    k = Fx(f.w, f.h)
    u, v = turn(k, x, y, -8)
    u, v = u / z, v / z
    d = np.maximum(np.abs(u), np.abs(v))
    on = (d < 9.5) & (np.abs(u) + np.abs(v) < 17)
    k.fill(on, SEAL[2])
    k.fill(on & (u + v < -8), SEAL[3])
    k.fill(on & (u + v > 9), SEAL[1])
    k.fill(on & (d > 6.6) & (d < 7.8), SHEET[2])
    tick = tube(k, dense([polar(x, y, 5.0 * z, 180 - 8), polar(x, y, 4.2 * z, 100), polar(x, y, 6.4 * z, -46)]), [1.5 * z] * 400)
    k.fill(tick > 0, WHITE)
    lay(f, k, SEAL[0])


def jade(f: Fx, x: float, y: float, z: float, deg: float) -> None:
    """옥으로 깎은 네모 도장. (x, y)는 찍는 면의 가운데"""
    k = Fx(f.w, f.h)
    u, v = turn(k, x, y, deg)
    u, v = u / z, v / z
    block_ = (np.abs(u) < 9) & (v > -13) & (v <= -1)
    knob = np.hypot(u / 5.4, (v + 17) / 5) < 1
    shade(k, knob, 0.2 - u / 8 - (v + 17) / 9, JADE, [-0.5, 0.0, 0.5, 1.0])
    shade(k, block_, 0.15 - u / 11 - (v + 7) / 22, JADE, [-0.55, -0.1, 0.5, 1.2])
    k.fill(block_ & (np.abs(v + 12) < 0.9), JADE[3])
    k.fill((np.abs(u) < 9) & (v > -2) & (v < 1.4), SEAL[2])
    lay(f, k)


# ---------- 가림막 ----------

def fence(f: Fx, x: float, gy: float, z: float, deg: float, side: int) -> None:
    """줄무늬 가림막. (x, gy)는 두 다리 사이의 바닥"""
    k = Fx(f.w, f.h)
    u, v = turn(k, x, gy, deg)
    u, v = side * u / z, v / z
    for s in (-1, 1):  # 벌어진 다리
        leg = np.abs(u - s * (12.5 - v * 0.03)) < 1.8
        k.fill(leg & (v > -34) & (v <= 0), P["steel"][2])
        k.fill(leg & (v > -34) & (v <= 0) & (side * (u - s * 12.5) < -0.2), P["steel"][4])
        k.fill((np.abs(u - s * 12.5) < 4.4) & (v > -2.4) & (v <= 0.4), P["steel"][1])
    lay(f, k)
    for top, bot in ((-33, -22.5), (-18, -7.5)):
        k = Fx(f.w, f.h)
        on = (np.abs(u) < 17) & (v > top) & (v < bot)
        band = ((u + v) % 11) < 5.5
        k.fill(on, P["fire"][3])
        k.fill(on & band, P["hair"][0])
        k.fill(on & (v < top + 1.6), P["fire"][4])
        k.fill(on & band & (v < top + 1.6), P["hair"][2])
        k.fill(on & ~band & (v > bot - 1.8), P["fire"][2])
        lay(f, k)


def beacon(f: Fx, x: float, y: float, z: float, lit: bool) -> None:
    """가림막 위에 얹은 둥근 작업등"""
    k = Fx(f.w, f.h)
    u, v = (k.X - x) / z, (k.Y - y) / z
    dome = (np.hypot(u / 5, (v + 2) / 6) < 1) & (v < 0)
    base = (np.abs(u) < 5.6) & (v >= 0) & (v < 2.6)
    ramp = [LAMP[1], LAMP[2], LAMP[3], WHITE] if lit else [P["lacquer"][1], P["lacquer"][2], P["lacquer"][3], P["fox"][2]]
    shade(k, dome, 0.6 - np.hypot(u + 1, v + 3.4) / 5 + (0.4 if lit else 0), ramp, [0.05, 0.35, 0.65])
    k.fill(base, P["steel"][1])
    k.fill(base & (v < 1), P["steel"][3])
    lay(f, k)


def workfence() -> list[Fx]:
    n = 12
    fs = frames(96, 80, n)
    gy = 76
    spots = ((20, -1), (76, 1))
    # 떨어지는 높이, 기울기, 크기
    left = [(27, -12), (11, -8), (0, 3), (0, 0), (0, 0), (0, 0), (0, 0), (0, 0), (0, 0), (0, -6), (14, -12), (30, -16)]
    size = (1, 1, 1, 1, 1, 1, 1, 1, 1, 0.92, 0.66, 0.36)
    for k, f in enumerate(fs):
        for i, (x, s) in enumerate(spots):
            up, tilt = left[k]
            z = size[k]
            px, py = x + s * (0, 0, -1.5, 0, 0, 0, 0, 0, 0, 0, 0, 0)[k], gy - up
            if k == 1:
                for d in (-13, 13):
                    swish(f, (px + d, py - 58), (px + d, py - 38), 1.7)
            lit = k in (3, 5, 7) if i == 0 else k in (4, 6, 8)
            hx, hy = spin([(px, py - 36 * z)], (px, py), tilt * s)[0]
            if lit:  # 번쩍이는 불빛. 등 둘이 번갈아 켜진다
                fan(f, hx, hy - 2, [(a, r) for a, r in ((180, 18), (0, 18), (-150, 20), (-30, 20), (-118, 22), (-62, 22), (-90, 25))], 4.4, LAMP[1:], 0, 0.42)
            fence(f, px, py, z, tilt * s, -s)
            beacon(f, hx, hy, z, lit)
            if k in (2, 3, 4):  # 내려앉으며 이는 먼지
                q = (1, 1.08, 1.14)[k - 2]
                r = (4, 3.4, 2.2)[k - 2]
                puff(f, [(px + d * q, gy - r * 0.5 + 0.5, r * m) for d, m in ((-13, 1), (13, 1), (-8, 0.7), (8, 0.7))], DUSTY, 721 + k, 1.5)
    return fs


# ---------- 연필 ----------

def pencil(f: Fx, x: float, y: float, deg: float, z: float = 1, ln: float = 34) -> None:
    """굵은 몽당연필. (x, y)는 심의 끝, deg는 심이 겨누는 쪽"""
    k = Fx(f.w, f.h)
    u, v = turn(k, x, y, deg + 180)
    u, v = u / z, v / z
    up = 1 if cos(radians(deg)) >= 0 else -1  # 어느 쪽 면이 위를 보는지
    v = -v * up
    cone = (u >= 0) & (u < 10) & (np.abs(v) < 0.6 + u * 0.47)
    k.fill(cone, P["paper"][2])
    k.fill(cone & (v < -1), P["paper"][3])
    k.fill(cone & (u < 4), P["steel"][0])
    k.fill(cone & (u < 4) & (v < 0), P["steel"][1])
    body = (u >= 10 - np.abs(np.sin(v * 0.95)) * 1.6) & (u < ln - 8) & (np.abs(v) < 5.2)
    k.fill(body, P["fox"][2])
    k.fill(body & (v < -1.7), P["fire"][3])
    k.fill(body & (v < -4), P["fire"][4])
    k.fill(body & (v > 1.9), P["fox"][1])
    tin = (u >= ln - 8) & (u < ln - 5) & (np.abs(v) < 5.4)
    k.fill(tin, P["steel"][3])
    k.fill(tin & (v > 1), P["steel"][2])
    k.fill(tin & (np.abs(u - ln + 6.5) < 0.6), P["steel"][1])
    gum = (u >= ln - 5) & (u < ln) & (np.abs(v) < 5.2 - np.clip(u - ln + 2, 0, 2) * 0.9)
    k.fill(gum, RUBBER[1])
    k.fill(gum & (v < 1), RUBBER[2])
    k.fill(gum & (v < -3), RUBBER[3])
    lay(f, k)


def crumb(f: Fx, x: float, y: float, deg: float, s: float) -> None:
    """비벼 말린 지우개 가루. 가늘고 끝이 뾰족하며 연필 가루가 묻어 거뭇하다"""
    a, b = polar(x, y, s * 1.5, deg), polar(x, y, s * 1.5, deg + 180)
    p = bez(a, polar(x, y, s * 0.7, deg + 90), b, 40)
    on, _, _, lit = strip(f, p, ws(40, lambda t: s * (0.42 + 0.3 * sin(3.14 * t))))
    k = Fx(f.w, f.h)
    shade(k, on, lit, RUBBER[1:], [0.0, 0.6])  # 마디를 넣으면 벌레로 보인다
    lay(f, k, P["steel"][0])


def pencilstab() -> list[Fx]:
    n = 11
    fs = frames(72, 40, n)
    y0 = 21
    # 겹쳐 그은 선: (왼쪽 끝, 오른쪽 끝, 굵기, 처음 나오는 칸)
    strokes = [((5, 25), (36, 20), (66, 20), 4.4, 1), ((9, 17), (38, 21), (64, 17), 1.7, 3), ((12, 29), (40, 24), (61, 25), 1.6, 3)]
    reach = {1: 0.62, 2: 1, 3: 1, 4: 1, 5: 0.86, 6: 0.64, 7: 0.42, 8: 0.2}
    for k, f in enumerate(fs):
        if k in reach:
            for a, m, b, w, born in strokes:
                if k < born:
                    continue
                p = bez(a, m, b, 160)
                p = p[: max(4, int(160 * reach[k]))]
                v = tube(f, p, ws(len(p), lambda t: w * (0.45 + 0.55 * min(1, t * 5)) * (1 if k > 2 else 1 - 0.4 * t)))
                v = v - (n2(731, f.X / 5, f.Y / 1.3) > 0.72) * 0.34  # 종이 결에 걸려 끊긴 자리
                f.put(v, LEAD, [0, 0.22, 0.42, 0.6])
        if k == 0:
            for y in (10, 32):
                swish(f, (4, y), (22, y), 1.5)
            pencil(f, 36, y0 + 1, 0, 0.94)
        if k == 1:
            pencil(f, 50, y0 - 1, -4, 0.94)
        if k in (2, 3):
            x = 64 if k == 2 else 60
            fan(f, 60, y0 - 1, [(a, r) for a, r in ((-90, 17), (90, 17), (-52, 16), (52, 16), (-125, 15), (125, 15), (0, 11))], 4 if k == 2 else 2.6, FIRE[3:], 5 if k == 2 else 0, 0 if k == 2 else 0.5)
            pencil(f, x, y0 - 1, 0, 0.94)
        if k == 4:  # 거꾸로 돌려 쥔다
            pencil(f, 50, 34, 62, 0.86)
        if 5 <= k <= 8:  # 지우개가 오른쪽부터 문질러 지운다
            ex = (60, 45, 30, 17)[k - 5]
            ey = y0 + (-2, 3, -2, 2)[k - 5]
            deg = -38
            z = 0.7
            tip = polar(ex, ey, 34 * z, deg)
            if tip[0] < 69 and tip[1] > 2:
                pencil(f, *tip, deg, z)
            else:
                pencil(f, *polar(ex, ey, 34 * 0.6, -140), -140, 0.6)
        if k == 9:
            pencil(f, *polar(8, 17, 15, -30), -30, 0.44)
    # 문지른 자리에서 튀는 지우개 가루: (나오는 칸, 자리, 빠르기)
    for born, x, y, vx, vy, s in ((5, 63, 27, 0.6, -4.4, 2.3), (5, 54, 29, -1.4, -2.4, 1.6), (6, 50, 27, 2.0, -5.0, 2.5), (6, 38, 30, -1.4, -2.6, 1.7), (7, 35, 27, 2.6, -5.2, 2.4), (7, 24, 30, 0.6, -2.8, 1.6), (8, 22, 26, 3.0, -5.4, 2.5), (8, 13, 29, 0.4, -3.6, 1.8)):
        for k in range(born, n):
            t = k - born
            px, py = x + vx * t, y + vy * t + 1.25 * t * t
            if 5 < px < 67 and py < 35:
                crumb(fs[k], px, max(py, 5), x * 40 + t * 50, s * (0.86 if k < 9 else 0.74 if k == 9 else 0.6))
    return fs


# ---------- 풀비 ----------

def pastebrush(f: Fx, x: float, y: float, deg: float, z: float = 1, sweep: float = 0) -> None:
    """넓적한 풀비. (x, y)는 털 끝의 가운데, deg는 자루가 뻗는 쪽. sweep만큼 털이 뒤로 눕는다"""
    k = Fx(f.w, f.h)
    u, v = turn(k, x, y, deg)
    u, v = u / z, v / z
    lean = v - sweep * np.clip(1 - u / 11, 0, 1) ** 1.6
    hair = (u >= -0.8 * np.abs(np.sin(lean * 1.1))) & (u < 11) & (np.abs(lean) < 10.5 - u * 0.12)
    k.fill(hair, P["dirt"][4])
    k.fill(hair & (np.round(lean) % 3 == 0), P["dirt"][3])
    k.fill(hair & (u < 6 + 1.6 * np.sin(lean * 0.9)), GLUE[2])
    k.fill(hair & (u < 6 + 1.6 * np.sin(lean * 0.9)) & (np.round(lean) % 4 == 0), GLUE[1])
    k.fill(hair & (u < 2.4), WHITE)
    board = (u >= 11) & (u < 17) & (np.abs(v) < 10.5 - np.clip(u - 13, 0, 4) * 1.1)
    k.fill(board, WOOD[3])
    k.fill(board & (u < 13), P["red"][2])
    k.fill(board & (u < 12), P["red"][1])
    k.fill(board & (u > 13) & (v < -2), WOOD[4])
    grip = (u >= 17) & (u < 27) & (np.abs(v) < 2.8)
    k.fill(grip, WOOD[2])
    k.fill(grip & (v < 0), WOOD[4])
    lay(f, k)


def goo(f: Fx, v: np.ndarray, band: np.ndarray | None = None, streak: np.ndarray | None = None) -> None:
    """끈적한 풀. v는 늘어진 가닥의 두께, band는 납작하게 발린 자리, streak는 그 자리에 난 붓 털 자국의 밝기"""
    on = v > 0
    h = np.sqrt(np.clip(v, 0, 0.7))
    gy, gx = np.gradient(h)
    lit = 0.5 + 1.7 * (0.55 * gx + 0.8 * gy)
    if band is not None and streak is not None:
        lit = np.where(band, streak, lit)
        on = on | band
    k = Fx(f.w, f.h)
    shade(k, on, lit, GLUE, [0.16, 0.42, 0.74])
    k.clean(5)
    lay(f, k, P["teal"][0])


def smear(f: Fx, p: Sequence[Pt], wid: Sequence[float], rag: float, bare: float) -> tuple[np.ndarray, np.ndarray]:
    """붓으로 납작하게 바른 자리와 밝기. 두 끝이 털 자국대로 갈라져야 열매처럼 보이지 않는다. bare만큼 털 사이가 비친다"""
    on, u, s, _ = strip(f, p, wid)
    last = float(np.hypot(*np.diff(np.array(p), axis=0).T).sum())
    hair = n2(741, u * 3.4, u * 0)
    on = on & (s > 5 * n2(742, u * 3.4, u * 0)) & (s < last - rag * hair)
    comb = n2(743, u * 3.6, s / 22)
    on = on & ~((comb < bare) & (np.abs(u) < 0.86))
    return on, np.maximum(0.54 - 0.24 * u + 1.0 * (comb - 0.5), np.where(u > 0.8, 0.1, 0.2))


def gluebrush() -> list[Fx]:
    n = 12
    fs = frames(64, 56, n)
    a, m, b = (7, 11), (13, 41), (58, 33)  # 왼쪽 위에서 내려쳐 오른쪽으로 쓸고 나가는 큰 획
    line = bez(a, m, b, 200)
    # 늘어지는 가닥: (획에서의 자리, 끝 길이, 굵기)
    drips = [(0.24, 21, 1.9), (0.47, 16, 2.6), (0.64, 12, 1.8), (0.86, 17, 2.4)]
    for k, f in enumerate(fs):
        lift = {3: (47, 26, -82), 4: (51, 14, -96)}.get(k)  # 떨어지는 풀비. 풀이 실처럼 딸려 올라간다
        if 1 <= k <= 9:
            hi = (0, 0.4, 0.9, 1, 1, 1, 1, 1, 1, 1)[k]
            p = line[: int(hi * 200)]
            thin = (0, 1, 1, 1, 1, 0.95, 0.85, 0.7, 0.6, 0.45)[k]
            sag = (0, 0, 0, 0, 0, 0.5, 1.5, 3, 5, 7)[k]
            p = [(x, y + sag * sin(3.14 * i / len(p)) ** 0.6) for i, (x, y) in enumerate(p)]
            wid = ws(len(p), lambda t: 7.4 * thin * (1 - 0.22 * t))
            if k >= 8:  # 가닥이 매달린 자리로 뭉치고 그 사이가 끊어진다
                gap = lambda t: max(float(np.exp(-(((t - d[0]) / (0.12 if k == 8 else 0.07)) ** 2))) for d in drips)  # noqa: E731
                wid = [w0 * (gap(i / len(p)) if gap(i / len(p)) > 0.34 else 0) for i, w0 in enumerate(wid)]
            band = streak = None
            v = np.full(f.X.shape, -9.0)
            if k < 8:
                band, streak = smear(f, p, wid, (0, 2, 4, 15, 15, 15, 16, 17)[k], (0, 0.14, 0.14, 0.16, 0.2, 0.24, 0.28, 0.33)[k])
            else:
                v = tube(f, p, wid)
            grow = (0, 0, 0, 0.1, 0.34, 0.62, 0.9, 1.05, 1.1, 1.2)[k]
            for t, ln, w in drips:
                if grow:
                    x, y = p[int(t * (len(p) - 1))]
                    q = dense([(x, y), (x, min(y + 3 + ln * grow, 50))])
                    v = np.maximum(v, tube(f, q, ws(len(q), lambda r: w * (0.95 - 0.5 * r) + 0.75 * w * float(np.exp(-(((r - 0.94) / 0.1) ** 2))))))
            if lift:
                bx, by, deg = lift
                for j, t in ((-7, 0.66), (0, 0.8), (7, 0.95)):
                    q0 = p[int(t * (len(p) - 1))]
                    q1 = polar(bx, by, j, deg + 90)
                    q = bez(q0, ((q0[0] + q1[0]) / 2 + 1.5, (q0[1] + q1[1]) / 2 + 2), q1, 50)
                    v = np.maximum(v, tube(f, q, ws(50, lambda r: (2.6 if k == 3 else 1.9) * (0.42 + 2.3 * (r - 0.5) ** 2))))
            if k in (2, 3, 4):  # 철썩 튀는 풀 방울
                go = (0.62, 0.86, 1.0)[k - 2]
                for deg, far, r in ((28, 17, 2.2), (72, 19, 2.8), (118, 18, 2.4), (158, 20, 2.0)):
                    q0 = polar(38, 32, far * go, deg)
                    q = dense([polar(38, 32, far * go - (6, 4, 2)[k - 2], deg), q0])
                    v = np.maximum(v, tube(f, q, ws(len(q), lambda t: r * (0.4 + 0.6 * t))))
            goo(f, v, band, streak)
        if k == 0:
            for d in (0, 1):
                swish(f, (4 + d * 5, 26 - d * 2), (10 + d * 5, 40 - d * 4), 1.5)
            pastebrush(f, 14, 22, -52, 0.96)
        elif k == 1:
            x, y = line[80]
            pastebrush(f, x + 1, y + 1, -58, 1.0, -4)
        elif k == 2:
            x, y = line[180]
            pastebrush(f, x - 5, y + 2, -76, 1.0, -4)
        elif lift:
            pastebrush(f, *lift, 0.9 if k == 3 else 0.44)
        if k >= 10:  # 떨어진 풀이 바닥에서 납작해진다
            v = np.full(f.X.shape, -9.0)
            for t, ln, w in drips:
                x = line[int(t * 199)][0]
                r = w * (2.2 if k == 10 else 2.0)
                v = np.maximum(v, 1 - np.hypot((f.X - x) / r, (f.Y - 51.2) / (3.0 if k == 10 else 2.2)))
                if k == 10 and w > 1.8:  # 뒤늦게 떨어지는 방울
                    q = dense([(x, 26 + ln * 0.4), (x, 32 + ln * 0.4)])
                    v = np.maximum(v, tube(f, q, ws(len(q), lambda t: 0.4 + (w - 0.4) * t)))
            goo(f, v)
    return fs


# ---------- 내보내기 ----------

EFFECTS: list[tuple[str, Callable[[], list[Fx]], int, tuple[int, int]]] = [
    ("glitchcut", glitchcut, 14, (72, 56)), ("rewind", rewind, 12, (64, 64)), ("overflow", overflow, 13, (64, 64)),
    ("loading", loading, 10, (48, 48)), ("pastebox", pastebox, 12, (80, 64)), ("patchscroll", patchscroll, 12, (80, 72)),
    ("workfence", workfence, 12, (96, 80)), ("pencilstab", pencilstab, 13, (72, 40)), ("gluebrush", gluebrush, 13, (64, 56)),
]
