"""거미 숲(spiderwood)의 타일, 소품, 전투 배경을 그린다. 검푸른 전나무 사이를 은빛 거미줄이 잇고 작은 옷들이 널렸다.

실행: python3 tools/art/place_spiderwood.py [미리보기 폴더]
- 출력: public/assets/의 tiles_spiderwood·props_spiderwood(png)와 bg_spiderwood.png, tools/art/sheets/의 json
- 미리보기 폴더를 주면 확대 그림, 예시 지도, 예시 전투를 그곳에 저장
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

from pix import INK, OUT, PAL, SHEETS, Cv, atlas, preview, rgba, save
from place_frogpond import dome
from region_goblin import cell, shade_oval
from region_lake import smooth
from world import BH, BW, T, alpha, check, chest, clean, clipped, fbm, flat_top, ground_uv, ink, lay, mesh, paste_in, rng, tube

ID = "spiderwood"
NIGHT, STEEL, WATER, IVORY, HAIR = PAL["night"], PAL["steel"], PAL["water"], PAL["ivory"], PAL["hair"]
ROCK, DIRT, PAPER, BRASS, RED = PAL["rock"], PAL["dirt"], PAL["paper"], PAL["brass"], PAL["red"]
BLUE, HEAL, FIRE, FOX, ROSE, TEAL, PURPLE = PAL["blue"], PAL["heal"], PAL["fire"], PAL["fox"], PAL["rose"], PAL["teal"], PAL["purple"]
DEW, WHITE = PAL["foxfire"][3], PAL["mono"][2]

# 어두운 색에서 밝은 색 순서
BARK = [NIGHT[0], NIGHT[1], STEEL[0], STEEL[1], STEEL[2]]
FIR = [NIGHT[0], NIGHT[1], WATER[1], WATER[2], WATER[3]]
SILK = [STEEL[2], STEEL[3], STEEL[4], WHITE]
WRAP = [STEEL[1], STEEL[2], STEEL[3], STEEL[4], WHITE]
WOOD = [DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
YARN = [RED[0], RED[1], RED[2], RED[3]]


# ---------------------------------------------------------------- 함께 쓰는 붓

def rim(m: np.ndarray) -> np.ndarray:
    """덩이를 두르는 한 픽셀"""
    out = np.zeros_like(m)
    out[1:] |= m[:-1]
    out[:-1] |= m[1:]
    out[:, 1:] |= m[:, :-1]
    out[:, :-1] |= m[:, 1:]
    return out & ~m


def over(cv: Cv, one: Cv, edge: str = INK, full: bool = False) -> None:
    """앞에 놓이는 것. 뒤와 겹치는 자리에만 테두리를 넣고, full이면 온 둘레에 넣는다"""
    lay(cv, np.zeros((cv.h, cv.w)), [edge], rim(alpha(one)) & (full | alpha(cv)))
    cv.paste(one, 0, 0)


def put(cv: Cv, one: Cv, x: int, y: int, edge: str | None = INK) -> None:
    """작은 그림에 외곽선을 둘러 (x, y)에 얹는다"""
    big = Cv(one.w + 2, one.h + 2).paste(one, 1, 1)
    paste_in(cv, big.outline(edge) if edge else big, x - 1, y - 1)


def limb(cv: Cv, pts: Sequence[tuple[float, float, float]], ramp: list[str], seed: int, bark: float = 0.4, edge: str | None = INK, bend: int = 6, full: bool = False) -> None:
    """굽은 가지 하나. 배경이 넓으므로 가지를 두르는 작은 칸에서만 셈한다"""
    pts = smooth(list(pts), bend)
    x0, y0 = (max(0, math.floor(min(p[i] - p[2] for p in pts)) - 2) for i in (0, 1))
    x1, y1 = (min(n, math.ceil(max(p[i] + p[2] for p in pts)) + 3) for i, n in ((0, cv.w), (1, cv.h)))
    one = Cv(x1 - x0, y1 - y0)
    tube(one, [(a - x0, b - y0, q) for a, b, q in pts], ramp, seed, bark)
    if edge:
        part = Cv(one.w, one.h).paste(cv.im.crop((x0, y0, x1, y1)), 0, 0)
        lay(cv, np.zeros((one.h, one.w)), [edge], rim(alpha(one)) & (full | alpha(part)), x0, y0)
    cv.paste(one, x0, y0)


def within(cv: Cv, x0: int, y0: int, w: int, h: int, draw: Callable[[Cv], None]) -> None:
    """넓은 그림의 한 칸만 떼어 그리고 되붙인다. draw의 좌표는 칸의 왼쪽 위가 0이다"""
    part = Cv(w, h)
    paste_in(part, cv, -x0, -y0)
    draw(part)
    paste_in(cv, part, x0, y0)


Pt = tuple[float, float]


def sagged(a: Pt, b: Pt, sag: float) -> list[tuple[int, int]]:
    """두 점 사이에 늘어진 줄이 지나는 픽셀"""
    n = max(2, round(max(abs(b[0] - a[0]), abs(b[1] - a[1]))))
    return [(round(a[0] + (b[0] - a[0]) * t), round(a[1] + (b[1] - a[1]) * t + sag * 4 * t * (1 - t))) for t in np.linspace(0, 1, n + 1)]


def thread(cv: Cv, a: Pt, b: Pt, sag: float, c: str, shade: str | None = None) -> list[tuple[int, int]]:
    """실 한 가닥. shade를 주면 바로 밑에 어두운 줄을 받쳐 밝은 바닥에서도 보이게 한다"""
    pts = sagged(a, b, sag)
    if shade:
        cv.dots([(x, y + 1) for x, y in pts], shade)
    cv.dots(pts, c)
    return pts


def orb(cv: Cv, hub: Pt, ends: Sequence[Pt], rings: Sequence[float], spoke: str, ring: str, dew: float, seed: int, shade: str | None = None, star: bool = False) -> None:
    """둥근 거미줄. 살은 hub에서 ends로 뻗고, 고리는 살 사이에서 가운데 쪽으로 처진다. dew는 마디에 이슬이 맺힐 확률"""
    g = rng(seed)
    knots = []
    pairs = list(zip(ends, [*ends[1:], ends[0]]))
    lines = []
    for f in rings:
        for a, b in pairs:
            p, q = ((hub[0] + (e[0] - hub[0]) * f, hub[1] + (e[1] - hub[1]) * f) for e in (a, b))
            n = max(2, round(max(abs(p[0] - q[0]), abs(p[1] - q[1])) * 2.0))
            line = []
            for t in np.linspace(0, 1, n + 1):
                pull = 0.52 * t * (1 - t)
                line.append(tuple(round((p[i] * (1 - t) + q[i] * t) * (1 - pull) + hub[i] * pull) for i in (0, 1)))
            lines.append(line)
            knots.append(p)
    spokes = [sagged(hub, e, 0) for e in ends]
    if shade:
        for ln in lines + spokes:
            cv.dots([(x, y + 1) for x, y in ln], shade)
    for ln in lines:
        cv.dots(ln, ring)
    for ln in spokes:
        cv.dots(ln, spoke)
    for a, b in knots:
        if g.random() < dew:
            x, y = round(a), round(b)
            if star and g.random() < 0.5:
                far = 2 if g.random() < 0.4 else 1
                for d in range(1, far + 1):
                    cv.dots([(x - d, y), (x + d, y), (x, y - d), (x, y + d)], DEW if d == 1 else PAL["foxfire"][2])
            cv.px(x, y, WHITE)


def needles(cv: Cv, x: float, y: float, reach: float, drop: float, deep: float, ramp: Sequence[str], seed: int) -> None:
    """아래로 처진 전나무 가지 하나. 줄기를 따라 바늘잎이 빗살처럼 늘어지고 끝으로 갈수록 짧다. ramp는 어두운 색부터 넷"""
    g, n, way = rng(seed), max(2, round(abs(reach))), 1 if reach >= 0 else -1
    cols = []
    for i in range(n + 1):
        t = i / n
        ln = max(1.0, deep * (1 - t**1.6) ** 0.8 * (0.72 if i % 3 == 0 else 1.0 if i % 3 == 1 else 0.5) * g.uniform(0.8, 1.15))
        cols.append((round(x + way * i), y + drop * t**1.7 - (t > 0.86) * 1.0, round(ln), i))
    for a, b, ln, i in cols:
        b0 = round(b)
        for j in range(ln + 1):
            # 바늘잎은 바깥쪽으로 비스듬히 눕는다
            c = ramp[0] if j >= ln else ramp[1] if j > ln * 0.55 or i % 3 == 2 else ramp[2]
            cv.px(a + way * (j // 3), b0 + j, c)
    for a, b, ln, i in cols:
        cv.px(a, round(b), ramp[3] if i % 5 != 4 else ramp[2])


# ---------------------------------------------------------------- 옷. 타일과 소품과 배경이 크기만 바꾸어 함께 쓴다

Cloth = tuple[str, str, str]
CRIMSON, INDIGO, JADE, PINK, GOLD, PLUM, WHITECLOTH = ((RED[1], RED[2], RED[3]), (BLUE[1], BLUE[2], BLUE[3]), (TEAL[1], TEAL[2], TEAL[3]), (ROSE[1], ROSE[2], PAL["glow"][0]),
                                                       (BRASS[1], BRASS[2], BRASS[3]), (PURPLE[2], PURPLE[3], PURPLE[4]), (IVORY[1], IVORY[2], IVORY[3]))
STRIPES = [RED[2], BRASS[3], TEAL[2], IVORY[3], BLUE[3], ROSE[2]]


def jacket(sleeve: int, body: int, h: int, c: Cloth, tie: str, stripes: bool = False, tail: int = 0) -> Cv:
    """팔을 벌려 넌 저고리. tail만큼 길어지면 두루마기다"""
    w, high = sleeve * 2 + body, h + tail
    cv = Cv(w, high + 2)
    cuff = max(3, round(h * 0.42))
    for i in range(sleeve):
        y = 1 + (sleeve - i) // 3
        for x, dark in ((i, i < 1), (w - 1 - i, True)):
            band = STRIPES[(sleeve - 1 - i) // (2 if sleeve > 5 else 1) % 6] if stripes else c[1]
            cv.rect(x, y, 1, cuff, IVORY[3] if i == 0 else band).px(x, y + cuff - 1, IVORY[2] if i == 0 else c[0] if not stripes else band)
            if not dark and not stripes:
                cv.px(x, y, c[2])
    for y in range(high):
        grow = (y * 2) // max(6, h) if tail else 0
        cv.rect(sleeve - grow, y, body + grow * 2, 1, c[1]).rect(sleeve - grow, y, max(1, body // 4), 1, c[2]).rect(sleeve + body + grow - max(1, body // 4), y, max(1, body // 4), 1, c[0])
    cv.rect(sleeve, high - 1, body, 1, c[0])
    mid = sleeve + body // 2
    for j in range(max(3, h // 2)):
        cv.px(mid - 2 + j * 2 // 3, j, IVORY[3]).px(mid + 1, j, IVORY[3] if j < h // 3 else c[1])
    y0 = max(3, h // 2)
    cv.rect(mid, y0, 1, high - y0, tie).rect(mid + 1, y0 - 1, 1, max(3, high - y0 + 1), tie)
    return cv


def trousers(w: int, h: int, c: Cloth) -> Cv:
    cv = Cv(w, h)
    cv.rect(0, 0, w, 2, IVORY[3])
    for y in range(2, h):
        gap = max(0, round((y - h * 0.34) / h * w * 0.42))
        half = (w - gap) // 2
        for x0 in (0, w - half):
            cv.rect(x0, y, half, 1, c[1]).px(x0, y, c[2]).px(x0 + half - 1, y, c[0])
    half = (w - max(0, round(0.62 * w * 0.42))) // 2
    for x0 in (0, w - half):
        cv.rect(x0, h - 2, half, 1, IVORY[3]).rect(x0, h - 1, half, 1, IVORY[2])
    return cv


def skirt(w: int, h: int, c: Cloth) -> Cv:
    cv = Cv(w, h)
    for y in range(h):
        half = w * (0.30 + 0.20 * min(1, y / h * 1.5))
        for x in range(w):
            u = (x + 0.5 - w / 2) / half
            if abs(u) <= 1:
                cv.px(x, y, IVORY[3] if y < 2 else c[[2, 1, 1, 0][int((u + 1) * 5.99) % 4]] if y < h - 1 else c[0])
    return cv


def sock(c: Cloth = WHITECLOTH) -> Cv:
    """코가 들린 버선"""
    return Cv(9, 10).grid(0, 0, ["hhhhh....", "hmhmd....", "hmhmd....", "hmhmd....", "hmhmd...h", "hmmmmd.hm", "hmmmmmhmd", "hmmmmmmmd", "dmmmmmmd.", ".dddddd.."], {"h": c[2], "m": c[1], "d": c[0]})


# 벽의 칸에 들어가는 아기 저고리. jacket을 이만큼 줄이면 소매가 집게발처럼 뭉친다
TINY = Cv(13, 9).grid(0, 0, ["...rrw.wrr...", ".hrrrwwwrrrr.", "whrrhrwyrrrrw", "whr.hrryyr.rw", "....hrryyr...", "....hrryrd...", "....hrryrd...", "....hrrrrd...", "....dddddd..."],
                         {"h": RED[3], "r": RED[2], "d": RED[1], "w": IVORY[3], "y": BRASS[3]})


def hang(cv: Cv, line: list[tuple[int, int]], items: Sequence[tuple[float, Cv]], edge: str = INK) -> None:
    """줄의 t(0~1) 자리마다 옷을 집게로 집어 넌다"""
    for t, one in items:
        x, y = line[round(t * (len(line) - 1))]
        put(cv, one, x - one.w // 2, y + 1, edge)
        for d in (-max(1, one.w // 5), max(1, one.w // 5)):
            cv.rect(x + d, y - 1, 1, 3, PAPER[1])


# ---------------------------------------------------------------- 타일

def scatter(seed: int, n: int, gap: float, squash: float = 0.6) -> list[tuple[int, int]]:
    """이웃 칸까지 셈해 고르게 흩은 자리"""
    r, out = rng(seed), []
    wrap = lambda d: (d + T // 2) % T - T // 2
    for _ in range(900):
        p = (int(r.integers(0, T)), int(r.integers(0, T)))
        if all(math.hypot(wrap(p[0] - q[0]) * squash, wrap(p[1] - q[1])) >= gap for q in out):
            out.append(p)
        if len(out) == n:
            break
    return out


# 떨어진 바늘잎. 두 가닥이 한 뿌리에서 갈라진다
FALLEN = [[(0, 0), (1, 0), (2, 1), (3, 1)], [(0, 1), (1, 1), (2, 0), (3, 0)], [(0, 0), (1, 1), (2, 1)], [(0, 2), (1, 1), (2, 0)], [(0, 0), (1, 0), (2, 0), (3, 1)]]


def floor(var: int, plain: bool = False) -> Cv:
    """밝기가 거의 같은 두 청회색 흙에 바늘잎이 흩어졌다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, STEEL[1])
    r = rng(7100, var)

    def run(x: int, y: int, w: int, c: str) -> None:
        for i in range(w):
            cv.px((x + i) % T, y % T, c)

    for x, y in scatter(7110 + var, 7, 4.8):
        w, s = int(r.integers(6, 12)), int(r.integers(-1, 2))
        run(x + 1 + s, y - 1, w - 3, NIGHT[3])
        run(x, y, w, NIGHT[3])
        run(x + 2 - s, y + 1, w - 4, NIGHT[3])
    for k, (x, y) in enumerate(scatter(7130 + var, 9 if not plain else 5, 4.4)):
        c = (HAIR[2], STEEL[0], HAIR[2], NIGHT[4], HAIR[3], STEEL[0])[(k + var) % 6]
        for a, b in FALLEN[(k * 2 + var) % len(FALLEN)]:
            cv.px((x + a) % T, (y + b) % T, c)
    return cv


def extra(var: int) -> Cv:
    cv = floor(var * 3 + 1, plain=True)
    if var == 0:
        # 끊어진 실. 흰 가닥이 구불거리고 다홍 가닥이 그 위를 지난다
        for a, b, c, s in (((3, 8), (11, 5), SILK[2], 1.6), ((11, 5), (20, 9), SILK[2], -2.4), ((5, 17), (13, 13), RED[2], 2.0), ((13, 13), (19, 17), RED[2], -1.6)):
            thread(cv, a, b, s, c, STEEL[0])
        cv.dots([(2, 9), (21, 10), (20, 11)], SILK[1]).dots([(4, 16), (4, 15), (5, 14), (6, 14)], RED[3])
        return cv
    # 놋쇠 골무와 끊어진 다홍 실
    thread(cv, (13, 16), (20, 12), 2.2, RED[2], STEEL[0])
    cv.rect(6, 17, 10, 1, STEEL[0])
    cv.grid(5, 7, ["...kkkk...", "..kyhhyk..", ".kyhoyoyk.", ".khyoyoyk.", ".kyoyoyok.", ".khyoyook.", "khhhyyyyok", "kyyyyooodk", ".kkkkkkkk."],
            {"k": NIGHT[1], "h": FIRE[4], "y": BRASS[3], "o": BRASS[2], "d": BRASS[1]})
    return cv


def wall_top(var: int) -> Cv:
    """위에서 내려다본 전나무 숲. 처진 가지가 비늘처럼 고르게 겹친다. 도드라진 것이 하나라도 있으면 칸마다 되풀이되어 바둑판이 된다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, NIGHT[1])
    g, own = rng(7200), rng(7201, var)
    for j in range(4):
        for k in range(3):
            # 가지의 자리와 모양은 두 칸이 같아 어느 쪽으로도 이어지고, 달빛을 받은 잎만 칸마다 다르다
            a, b = k * 8 + (j % 2) * 4 + int(g.integers(-1, 2)), j * 6 + (k * 2 + j) % 3 * 2 + int(g.integers(-1, 2))
            cut = g.integers(0, 2, 13)
            moon = own.random(13) < 0.30
            for i in range(-6, 7):
                ln = round(7.5 * math.sqrt(1 - (i / 7) ** 2)) - int(cut[i + 6]) - (i % 2)
                y0 = b + abs(i) // 2
                for d in range(ln + 1):
                    c = NIGHT[0] if d == ln else NIGHT[1] if d > 2 + (i % 2) or abs(i) == 6 else WATER[1] if d == 0 and moon[i + 6] and abs(i) < 5 else WATER[0]
                    cv.px((a + i + (d // 3) * (1 if i > 0 else -1 if i < 0 else 0)) % T, (y0 + d) % T, c)
    return cv


FACE_TRUNK = 6.0


def wall_trunk(cv: Cv, var: int) -> None:
    """검은 전나무 줄기. 껍질이 세로로 터지고 왼쪽만 달빛을 받는다. 두 칸이 만나는 22~27줄은 모든 번호가 같다"""
    x, y = mesh(T, T * 2)
    up, dn = [(-1.4, 1.2), (1.4, -1.0), (0.2, 0.8)][var]
    own = np.clip((np.abs(y - 24.5) - 3) / 3, 0, 1)
    wob = own * (fbm(x * 0, y, 1, 4, 7341 + var, 1) - 0.5) * 1.6
    c = FACE_TRUNK + np.interp(y, [0, 18, 28, T * 2], [up, 0, 0, dn]) + wob
    half = np.interp(y, [0, 20, 28, 38, 43, T * 2], [(3.4, 4.4, 2.8)[var], 4.0, 4.0, 4.8, 6.0, 8.0])
    u = (x - c) / half
    bark = fbm(x - c + 20, y, 1.5, 7, 7349, 2) * (1 - own) + fbm(x - c + 20, y, 1.5, 7, 7350 + var, 2) * own
    lev = 2.3 - u * 2.1 + (bark - 0.5) * 2.6 - (np.abs(bark - 0.5) < 0.04) * 0.9 + (u < -0.72) * 0.5
    lay(cv, x * 0, [INK], np.abs(x - c) <= half + 1)
    lay(cv, clean(np.clip(np.floor(lev + 0.35), 0, 4)), [NIGHT[1], STEEL[0], STEEL[1], STEEL[1], STEEL[2]], np.abs(x - c) <= half)


def wall_column(var: int) -> tuple[Cv, Cv]:
    """벽 두 칸(24x48). 검은 줄기 사이를 거미줄이 잇는다. 칸의 끝을 지나는 실의 높이는 번호와 상관없이 11, 18, 30, 35다"""
    h = T * 2
    cv = Cv(T, h)
    x, y = mesh(T, h)
    r = rng(7310, var)
    cv.rect(0, 0, T, h, NIGHT[0])
    # 어둠 속의 먼 줄기. 가운데 높이(24줄)에서는 모든 번호가 같은 자리를 지난다. 앞줄기보다 밝으면 앞뒤가 뒤집혀 보인다
    for a, q, sway in ((14.0, 1.2, r.uniform(-1.5, 1.5)), (20.0, 0.8, r.uniform(-1, 1))):
        c = a + sway * np.clip((np.abs(y - 24) - 3) / 20, 0, 1)
        lay(cv, x * 0, [NIGHT[1]], (np.abs(x - c) <= q) & (y > 6))
    for yy in (11, 18, 30, 35):
        thread(cv, (0, yy), (2, yy), 0, SILK[0])
    dew: list[tuple[int, int]] = []
    if var == 0:
        orb(cv, (16, 15), [(16, 5), (22, 9), (24, 15), (22, 21), (16, 23), (10, 21), (8, 15), (10, 9)], (0.48, 0.94), SILK[1], SILK[0], 0, 7321)
        dew = [(16, 15), (12, 11), (21, 10), (19, 18)]
    elif var == 1:
        thread(cv, (10, 18), (24, 18), 2.4, SILK[0])
        hang(cv, thread(cv, (10, 9), (24, 11), 1.4, SILK[2]), [(0.50, TINY)])
    else:
        # 실에 감겨 매달린 작은 고치
        thread(cv, (10, 8), (24, 11), 1.6, SILK[1])
        thread(cv, (10, 15), (24, 18), 3.0, SILK[0])
        cv.rect(16, 5, 1, 7, SILK[1])
        put(cv, Cv(5, 8).grid(0, 0, [".wh..", "whhs.", "hssdd", "whhhs", "hhssd", "ssddd", ".hss.", "..s.."], {"w": WHITE, "h": STEEL[4], "s": STEEL[3], "d": STEEL[2]}), 14, 11, NIGHT[0])
        dew = [(12, 10), (21, 11)]
    for a, b, s, c in (((10, 26 + var), (24, 30), 2.4, SILK[1]), ((10, 32), (24, 35), 1.6, SILK[0])):
        thread(cv, a, b, s, c)
    cv.dots([*dew, *[[(14, 30)], [(18, 32)], [(15, 31)]][var]], WHITE)
    wall_trunk(cv, var)
    # 줄기에 감긴 실. 다홍 가닥은 한 번호에만 있다
    for yy, c in (((13, SILK[1]), (34, SILK[1])), ((32, SILK[1]),), ((13, SILK[1]), (15, RED[2]), (33, SILK[1])))[var]:
        thread(cv, (2, yy), (10, yy + 2), 0.8, c, NIGHT[0])
    # 늘어진 가지. 칸의 끝을 넘는 가지는 모든 번호가 같다
    cv.rect(0, 0, T, 3, FIR[1])
    for ox in (0, -T):
        needles(cv, 14 + ox, 1, 19, 7, 7, (FIR[0], FIR[1], FIR[1], FIR[2]), 7359)
        needles(cv, 19 + ox, -1, 11, 5, 8, FIR[:4], 7360)
    needles(cv, (17, 14, 16)[var], -1, (-13, -11, -12)[var], (6, 8, 5)[var], (7, 6, 8)[var], FIR[:4], 7361 + var)
    # 발치의 어린 전나무와 그 위에 덮인 거미줄. 맨 아래 두 줄은 바늘잎 끝이 들쭉날쭉 바닥을 덮는다
    cv.rect(0, 44, T, 4, NIGHT[0])
    for ox in (0, T):
        cone(cv, ox, 35, 47, 6.5, FIR[1:4], 7370)
    for k, (a, top, half) in enumerate((((8, 39, 4.6), (15, 33, 6.4)), ((9, 35, 6.0), (17, 38, 5.0)), ((7, 37, 5.0), (14, 34, 6.0)))[var]):
        cone(cv, a, top, 47, half, FIR[1:4], 7371 + var * 3 + k)
    for i in range(T):
        deep = (i * 5 + var * 3) % 7
        cv.px(i, 46, FIR[2] if deep in (1, 4) else NIGHT[0]).px(i, 47, STEEL[1] if deep in (0, 3, 5) else NIGHT[0] if deep in (1, 4) else STEEL[0])
    a = (12, 5, 11)[var]
    thread(cv, (0, 40), (a, 42), 1.4, SILK[0])
    thread(cv, (a, 42), (T - 1, 40), 1.6, SILK[0])
    cv.dots([(a, 42), (a - 4, 43)], WHITE)
    upper, lower = Cv(T, T), Cv(T, T)
    upper.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    lower.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return upper, lower


def tiles() -> dict[str, Cv]:
    out = {f"{ID}_top{i}": wall_top(i) for i in range(2)}
    for i in range(3):
        out[f"{ID}_face{i}"], out[f"{ID}_base{i}"] = wall_column(i)
    return out | {f"{ID}_floor{i}": floor(i) for i in range(6)} | {f"{ID}_extra{i}": extra(i) for i in range(2)}


# ---------------------------------------------------------------- 소품

def bed(cv: Cv, cx: float, cy: float, rx: float, ry: float, seed: int) -> None:
    """소품의 발치를 덮은 어린 전나무 잎. 가운데에서 양옆으로 누우며 뾰족하게 돋는다"""
    g = rng(seed)
    one = Cv(cv.w, cv.h)
    foot, n = min(cv.h - 2, round(cy + ry)), max(3, round(rx * 0.7))
    # 바깥 잎부터 그려 가운데 잎이 앞에 온다
    for k in sorted(range(-n, n + 1), key=lambda k: -abs(k)):
        t = k / n
        root, high = cx + t * rx * 0.55, (ry * 2 + 2.5) * (1 - abs(t) * 0.55) * g.uniform(0.8, 1.1)
        for s in np.linspace(0, 1, round(high) + 3):
            wide = 2 if s < 0.6 else 1
            c = FIR[2] if s < 0.35 or k % 2 else FIR[3] if s < 0.75 or t > 0.3 else FIR[4]
            one.rect(round(root + t * rx * 0.55 * s), round(foot - high * s), wide, 1, c)
    over(cv, one)


def yarnball(cv: Cv, cx: float, cy: float, r: float, ramp: list[str], seed: int = 0) -> None:
    """감긴 결이 보이는 실뭉치"""
    one = Cv(cv.w, cv.h)
    x, y = mesh(cv.w, cv.h)
    m = dome(one, cx, cy, r, r, ramp)
    u, v = x - cx, y - cy
    a = np.where(u + v < 0, (u * 0.9 - v * 1.4) % 4 < 1, (u * 1.3 + v * 0.7 + seed) % 4 < 1)
    arr = np.array(one.im)
    for lo, hi in zip(ramp, ramp[1:]):
        hit = m & a & (arr[:, :, :3] == rgba(hi)[:3]).all(2)
        lay(one, x * 0, [lo], hit)
    over(cv, one)


def web() -> Cv:
    """두 말뚝 사이의 큰 거미줄. 다홍 실 한 가닥이 걸려 있다. 실에 외곽선을 두르면 뭉치므로 말뚝에만 두른다"""
    cv, posts = Cv(52, 50), Cv(52, 50)
    thread(cv, (6, 5), (46, 5), 1.0, SILK[3], NIGHT[1])
    thread(cv, (8, 40), (43, 40), 3.0, SILK[2], NIGHT[1])
    orb(cv, (26, 23), [(7, 6), (19, 6), (33, 6), (45, 6), (43.5, 23), (42, 40), (32, 43), (20, 43), (9, 40), (7.8, 23)], (0.32, 0.64, 0.96), SILK[2], SILK[1], 0.0, 7401)
    for a, b in ((26, 23), (15, 12), (38, 13), (13, 29), (39, 32), (26, 37), (32, 18)):
        cv.dots([(a - 1, b), (a, b - 1), (a + 1, b), (a, b + 1)], DEW).px(a, b, WHITE)
    for a, b, s in (((8, 14), (22, 29), 2.0), ((22, 29), (31, 44), -1.0)):
        thread(cv, a, b, s, RED[2], RED[0])
    for k, pts in enumerate(([(4, 2, 1.2), (6, 14, 1.8), (8, 30, 2.2), (7, 46, 2.6)], [(48, 2, 1.2), (46, 14, 1.8), (43, 30, 2.2), (45, 46, 2.6)])):
        limb(posts, pts, WOOD[:4], 7410 + k, 0.7)
    for a, b in ((3, 5), (44, 5), (5, 39), (40, 39), (4, 18), (43, 18)):
        posts.rect(a, b, 6, 2, SILK[2]).rect(a + 3, b + 1, 3, 1, SILK[0])
    bed(posts, 8, 46, 6.6, 2.4, 7421)
    bed(posts, 44, 46, 6.6, 2.4, 7422)
    return cv.paste(ink(posts), 0, 0)


def spool() -> Cv:
    """다홍 실을 감은 커다란 실패. 바늘이 꽂혔고 실 끝이 풀렸다"""
    cv = Cv(34, 40)
    x, y = mesh(34, 40)

    def disc(cy: float, thick: int, hole: bool) -> None:
        one = Cv(34, 40)
        for t in range(thick, -1, -1):
            d = np.hypot((x - 15) / 12.6, (y - cy - t) / 4.2)
            lay(one, np.clip(np.floor(2.6 - (x - 15) / 12.6 * 1.6), 0, 3) if t else np.where(d > 0.84, 4, 3 - ((x + y * 2) % 7 < 1)), WOOD, d <= 1)
        if hole:
            lay(one, x * 0, [WOOD[0]], np.hypot((x - 15) / 3.4, (y - cy) / 1.4) <= 1)
            lay(one, x * 0, [INK], np.hypot((x - 15) / 2.6, (y - cy - 0.4) / 0.9) <= 1)
        over(cv, one)

    disc(31, 3, False)
    one = Cv(34, 40)
    half = 9.6 + 1.6 * np.sin(np.clip((y - 9) / 21, 0, 1) * math.pi)
    u = (x - 15) / half
    curve = y - np.sqrt(np.clip(1 - u * u, 0, 1)) * 2.6
    m = (np.abs(u) <= 1) & (curve >= 6) & (curve <= 28.4)
    lev = 2.7 - u * 1.7 - (np.round(curve + u * 1.2) % 3 == 0) * 1.2 + (np.abs(u + 0.45) < 0.16) * 0.8
    lay(one, np.clip(np.floor(lev), 0, 4), [*YARN, FOX[3]], m)
    over(cv, one)
    disc(7, 3, True)
    # 바늘과 풀린 실
    one = Cv(34, 40)
    one.line([(5, 26), (28, 12)], STEEL[4]).line([(6, 26), (28, 13)], STEEL[2]).rect(27, 10, 3, 3, STEEL[4]).px(28, 11, INK)
    over(cv, one)
    one = Cv(34, 40)
    limb(one, [(28, 11, 0.8), (31, 18, 0.8), (28.6, 25, 0.8), (31, 31, 0.8), (27, 36, 0.8), (17, 37, 0.8), (12, 36, 0.8)], [RED[2], RED[3]], 7430, 0.0, None)
    over(cv, one)
    return ink(cv)


def clothes() -> Cv:
    """빨랫줄에 넌 작은 옷들. 색동저고리, 바지, 버선 한 짝"""
    cv = Cv(62, 42)
    for k, pts in enumerate(([(5, 3, 1.4), (6, 20, 1.8), (5, 38, 2.4)], [(57, 3, 1.4), (56, 20, 1.8), (57, 38, 2.4)])):
        limb(cv, pts, WOOD[:4], 7440 + k, 0.7)
    for a, way in ((5, 1), (57, -1)):
        limb(cv, [(a, 14, 1.0), (a + way * 5, 6, 0.8)], WOOD[:4], 7443, 0.4)
    line = thread(cv, (5, 5), (57, 5), 2.2, SILK[3], NIGHT[1])
    hang(cv, line, [(0.27, jacket(6, 9, 14, GOLD, RED[2], True)), (0.61, trousers(12, 17, INDIGO)), (0.86, sock())])
    for a, b in ((3, 4), (55, 4)):
        cv.rect(a, b, 5, 2, SILK[2]).rect(a + 2, b + 1, 3, 1, SILK[0])
    bed(cv, 6, 38.6, 5, 2.2, 7445)
    bed(cv, 56, 38.6, 5, 2.2, 7446)
    return ink(cv)


def cocoon(k: int) -> Cv:
    """굽은 가지에 매단 고치 등. 안에 반딧불이가 들었다. 두 장의 밝기와 반딧불이 자리가 다르다"""
    cv = Cv(26, 44)
    limb(cv, [(5, 41, 2.2), (5, 26, 1.8), (4, 12, 1.6), (8, 4, 1.4), (15, 3, 1.1), (18, 5, 0.8)], BARK, 7450, 0.8)
    limb(cv, [(5, 28, 1.2), (2.4, 22, 0.9)], BARK, 7451, 0.8)
    cv.rect(16, 5, 1, 6, SILK[2])
    one = Cv(26, 44)
    x, y = mesh(26, 44)
    t = np.clip((y - 9) / 23, 0, 1)
    half = 7.4 * np.sin(math.pi * t**0.92) ** 0.72 + 0.4
    u = (x - 16) / half
    m = (np.abs(u) <= 1) & (y >= 9) & (y <= 32)
    d = np.hypot((x - 15.4) / 6.8, (y - 20.4) / 9.6)
    lit = [HEAL[2], HEAL[3], FIRE[4], WHITE] if k else [HEAL[1], HEAL[2], HEAL[3], FIRE[4]]
    lay(one, np.clip(np.floor(3.9 - d * 3.4), 0, 3), lit, m)
    # 고치를 감은 실
    wrap = np.round(y - (x - 16) * 0.45 + np.abs(u) ** 2 * 2) % 5 == 0
    lay(one, (u > 0.2).astype(float), [STEEL[4], STEEL[3]], m & (wrap | (np.abs(u) > 0.80) | (y < 12) | (y > 29)))
    lay(one, x * 0, [STEEL[2]], m & ((u > 0.86) | (y > 30)))
    for a, b in ((13, 18), (18, 23)) if k else ((17, 17), (13, 24)):
        one.rect(a, b, 2, 2, HAIR[0]).rect(a, b + 2, 2, 1, FIRE[3]).px(a + (b % 2) * 3 - 1, b, HAIR[0])
    over(cv, one)
    cv.rect(16, 32, 1, 5, SILK[1]).px(17 - k * 2, 36, SILK[1]).rect(15, 9, 3, 1, RED[2])
    for a, b in ((2, 13), (3, 26)):
        cv.rect(a, b, 5, 1, SILK[2])
    bed(cv, 7, 40.4, 6, 2.4, 7455)
    ink(cv)
    # 빛 부스러기는 외곽선 없이 떠다닌다
    return cv.dots([(23, 9), (8, 15), (24, 28)] if k else [(9, 9), (24, 17)], FIRE[4])


def board(cv: Cv, pts: Sequence[tuple[int, int]], ramp: list[str], seed: int) -> None:
    """모난 나무토막. 왼쪽 위 모서리가 밝고 결이 길이를 따라 흐른다"""
    one = Cv(cv.w, cv.h)
    one.poly(list(pts), ramp[2])
    m = alpha(one)
    x, y = mesh(cv.w, cv.h)
    (x0, y0), (x1, y1) = pts[0], pts[1]
    ln = math.hypot(x1 - x0, y1 - y0)
    along, across = ((x - x0) * (x1 - x0) + (y - y0) * (y1 - y0)) / ln, ((x - x0) * (y1 - y0) - (y - y0) * (x1 - x0)) / ln
    n = fbm(along, np.abs(across), 9, 1.4, seed, 2) - 0.5
    lit = m & (~np.roll(m, 1, 0) | ~np.roll(m, 1, 1))
    low = m & (~np.roll(m, -1, 0) | ~np.roll(m, -1, 1))
    lay(one, clean(np.clip(np.floor(2.5 + n * 2.6 + lit * 1.4 - low * 1.4), 0, 4)), ramp, m)
    over(cv, one)


def loom() -> Cv:
    """부러진 베틀 조각. 기운 틀에 찢긴 베와 끊어진 날실이 남았다"""
    cv = Cv(42, 36)
    x, y = mesh(42, 36)
    board(cv, [(29, 6), (34, 7), (37, 32), (32, 32)], WOOD, 7460)
    # 찢긴 베와 날실
    for k, a in enumerate(range(11, 30, 2)):
        thread(cv, (a, 8), (a + 1, 27 - (k * 7) % 9), 0, SILK[2] if k % 2 else SILK[3], NIGHT[2])
    one = Cv(42, 36)
    edge = 17 + (fbm(x, y * 0, 2, 9, 7461, 2) - 0.5) * 9
    m = (x >= 10) & (x <= 29) & (y >= 8) & (y <= edge)
    lay(one, 1 + (x < 14) - (x > 25) * 1.0 + (y % 3 == 0) * (x % 2 == 0), [BLUE[0], BLUE[1], BLUE[2], BLUE[3]], m)
    lay(one, x * 0, [RED[2]], m & (y >= 9) & (y <= 10))
    one.dots([(14, 13), (20, 14), (26, 12)], BRASS[3]).dots([(17, 12), (23, 15)], WHITE)
    over(cv, one)
    board(cv, [(6, 4), (11, 4), (9, 33), (4, 33)], WOOD, 7462)
    board(cv, [(2, 3), (37, 6), (37, 10), (2, 8)], WOOD, 7463)
    # 부러져 떨어진 가로대와 북
    board(cv, [(12, 29), (30, 26), (33, 30), (13, 33)], WOOD, 7464)
    cv.line([(33, 27), (34, 29), (32, 30)], WOOD[4])
    one = Cv(42, 36)
    one.grid(15, 28, ["..hhhhhhh..", "hhmrrrrmmmh", ".mmmmmmmdd.", "...ddddd..."], {"h": FOX[3], "m": FOX[2], "d": FOX[0], "r": RED[2]})
    over(cv, one)
    one = Cv(42, 36)
    limb(one, [(25, 29, 0.7), (32, 32.4, 0.7), (39, 31, 0.7), (39, 26, 0.7)], [RED[2]], 7466, 0.0, None)
    over(cv, one)
    for a, b in ((3, 5), (31, 8)):
        cv.rect(a, b, 6, 1, SILK[3]).rect(a + 1, b + 2, 6, 1, SILK[1])
    return ink(cv)


def basket() -> Cv:
    """솜이 넘치는 바구니. 다홍 실뭉치와 대바늘을 꽂아 두었다"""
    cv = Cv(34, 34)
    x, y = mesh(34, 34)
    for a, b, c in ((22, 14, 29), (18, 14, 26)):
        one = Cv(34, 34)
        one.line([(a, b + 6), (c, 2)], PAPER[2]).line([(a + 1, b + 6), (c + 1, 2)], PAPER[0]).rect(c, 1, 2, 2, BRASS[2]).px(c, 1, BRASS[3])
        over(cv, one)
    fluff = [IVORY[1], STEEL[3], IVORY[2], STEEL[4], WHITE]
    for a, b, q in ((8, 12, 5), (15, 9, 6), (26, 15, 5)):
        one = Cv(34, 34)
        dome(one, a, b, q, q * 0.92, fluff, 0.06, 7470 + a, 0.5)
        over(cv, one, STEEL[2])
    yarnball(cv, 21, 13, 5.2, YARN)
    for a, b, q in ((11, 16, 5), (18, 17.6, 4.4)):
        one = Cv(34, 34)
        dome(one, a, b, q, q * 0.9, fluff, 0.06, 7480 + a, 0.5)
        over(cv, one, STEEL[2])
    # 대바구니. 엮은 결이 두 칸씩 엇갈린다
    one = Cv(34, 34)
    half = 13.4 - (y - 17) * 0.20
    u = (x - 16.5) / half
    curve = y - np.sqrt(np.clip(1 - u * u, 0, 1)) * 2.4
    m = (np.abs(u) <= 1) & (curve >= 15.6) & (curve <= 29)
    weave = ((np.floor(np.arcsin(np.clip(u, -1, 1)) * 5.4) + np.floor(curve / 2)) % 2) * 1.3
    lay(one, np.clip(np.floor(1.7 - u * 1.2 + weave), 0, 4), WOOD, m)
    lay(one, np.clip(np.floor(3.4 - u * 1.4), 1, 4), WOOD, m & (curve < 18.4))
    lay(one, x * 0, [WOOD[0]], m & (curve >= 18.4) & (curve < 19.4))
    lay(one, np.clip(np.floor(2.6 - u), 0, 3), YARN, m & (curve >= 22.4) & (curve < 24.4))
    over(cv, one)
    one = Cv(34, 34)
    dome(one, 28, 29.4, 3.6, 2.8, fluff, 0.1)
    over(cv, one)
    return ink(cv)


SEAT = (158, 136)


def moon_mark(cv: Cv, cx: float, cy: float, r: float) -> None:
    """베에 짜 넣은 달. 금실의 초승달이 은빛 온달을 안았다"""
    x, y = mesh(cv.w, cv.h)
    full = np.hypot(x - cx, y - cy) <= r
    bite = np.hypot(x - cx - r * 0.42, y - cy - r * 0.10) <= r * 0.80
    lay(cv, x * 0, [BLUE[0]], np.hypot(x - cx, y - cy) <= r + 1.5)
    lay(cv, (x + y) % 2, [BLUE[2], STEEL[1]], full & bite)
    lay(cv, np.clip(np.floor(2.2 - (x - cx + y - cy) / r * 1.2), 0, 3), [BRASS[1], BRASS[2], BRASS[3], FIRE[4]], full & ~bite)


def star_mark(cv: Cv, x: int, y: int, k: int) -> None:
    if k == 0:
        cv.px(x, y, IVORY[3])
    elif k == 1:
        cv.dots([(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)], BRASS[2]).px(x, y, WHITE)
    else:
        cv.dots([(x - 2, y), (x + 2, y), (x, y - 2), (x, y + 2)], BRASS[2]).dots([(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)], BRASS[3]).px(x, y, WHITE)


def night_cloth(w: int, h: int, moon: tuple[float, float, float], stars: Sequence[tuple[int, int, int]], seed: int, fringe: float = 0.0) -> Cv:
    """달과 별을 짜 넣은 쪽빛 베. 아래 끝은 짜다 만 자리라 들쭉날쭉하다"""
    cv = Cv(w, h)
    x, y = mesh(w, h)
    low = h - 1 - (fbm(x, y * 0, 2.2, 9, seed + 1, 2)) * fringe
    m = y <= low
    lay(cv, x * 0, [BLUE[1]], m)
    # 팽팽히 당긴 베라 주름이 없다. 올이 성긴 은하수가 비스듬히 지나고 틀에 닿는 위와 오른쪽만 그늘진다
    drift = np.abs(y - h * 0.80 + x * h / w * 0.62 + (fbm(x, y, 11, 6, seed, 2) - 0.5) * h * 0.34) / h
    lay(cv, x * 0, [BLUE[2]], m & (((drift < 0.15) & ((x + y * 2) % 4 == 0)) | ((drift < 0.075) & ((x + y * 2) % 4 == 2))))
    lay(cv, x * 0, [BLUE[0]], m & ((y < 8) | (x > w - 8)))
    # 가장자리의 다홍 띠와 금실 무늬
    for lo in (0, w - 5):
        lay(cv, np.where((x == lo + 2) & (y % 4 < 2), 2, np.where((x == lo) | (x == lo + 4), 0, 1)), [RED[1], RED[2], BRASS[3]], m & (x >= lo) & (x < lo + 5))
    lay(cv, np.where((y == 3) & (x % 5 < 3), 2, np.where((y == 1) | (y == 5), 0, 1)), [RED[1], RED[2], BRASS[3]], m & (y >= 1) & (y <= 5))
    moon_mark(cv, *moon)
    for a, b, k in stars:
        star_mark(cv, a, b, k)
    return cv


def cloud_mark(cv: Cv, x: int, y: int, flip: bool = False) -> None:
    """베에 짜 넣은 꼬부랑 구름"""
    one = Cv(17, 7).grid(0, 0, ["....sss..........", "...s...s..sss....", "...s.s.s.s...s...", ".ss..ss..s.s.sss.", "s............s..s", ".sssssssssssss.s.", ".....ddddddddd..."], {"s": STEEL[3], "d": BLUE[2]})
    cv.paste(one.flip() if flip else one, x, y)


def seat() -> Cv:
    """길쌈 어멈의 자리. 전나무 두 그루 사이에 커다란 베틀을 짜고 달과 별 무늬 베를 반쯤 짜 두었다"""
    w, h = SEAT
    cv = Cv(w, h)
    # 날실. 베의 아랫단에서 아래 가로대까지 곧게 내려온다
    for k, a in enumerate(range(35, 124, 3)):
        cv.rect(a, 60, 1, 58, SILK[2] if k % 5 else RED[2]).rect(a + 1, 60, 1, 58, NIGHT[2])
    # 잉앗대
    board(cv, [(26, 88), (132, 88), (132, 92), (26, 92)], WOOD, 7500)
    for a in range(34, 126, 3):
        cv.rect(a, 86, 1, 8, SILK[3] if a % 2 else SILK[1])
    cloth = night_cloth(94, 62, (27, 22, 13), ((46, 13, 2), (56, 24, 1), (66, 14, 1), (77, 22, 2), (70, 32, 0), (61, 38, 1), (48, 34, 0), (12, 40, 1), (84, 38, 1), (14, 13, 0), (84, 12, 0), (40, 46, 1), (76, 48, 1), (20, 50, 0)), 7501, 9)
    cloud_mark(cloth, 50, 41)
    cloud_mark(cloth, 12, 32, True)
    one = Cv(w, h)
    one.paste(cloth, 32, 17)
    over(cv, one)
    # 짜던 다홍 씨실이 북에 매달려 늘어진다
    thread(cv, (122, 70), (134, 80), 3, RED[2], RED[0])
    # 두 전나무. 뿌리가 땅을 움켜쥔다
    for k, (cx, way) in enumerate(((17, -1), (141, 1))):
        for i, pts in enumerate(([(cx, 116, 6), (cx + way * 7, 126, 4), (cx + way * 14, 131, 1.6)], [(cx, 116, 6), (cx - way * 9, 126, 4), (cx - way * 20, 131, 1.8)], [(cx, 118, 6), (cx + 1, 128, 4), (cx - 1, 133, 2)])):
            limb(cv, pts, BARK, 7510 + k * 5 + i, 1.2)
        limb(cv, [(cx + way * 2, 4, 5), (cx, 40, 6.6), (cx + way, 80, 7.6), (cx, 112, 9), (cx, 122, 11)], BARK, 7530 + k, 1.8)
        # 줄기에 감긴 실
        for b, c in ((52, SILK[2]), (54, SILK[1]), (74, RED[2]), (76, RED[2]), (77, RED[1]), (101, SILK[2]), (103, SILK[3])):
            thread(cv, (cx - 6.4 - b / 40, b), (cx + 6.4 + b / 40, b + 2), 1.4, c, NIGHT[1])
    # 위아래 가로대. 줄기에 밧줄로 묶었다
    board(cv, [(4, 13), (154, 13), (154, 20), (4, 20)], WOOD, 7540)
    board(cv, [(6, 112), (152, 112), (152, 119), (6, 119)], WOOD, 7541)
    for b in (12, 111):
        for cx in (17, 141):
            for i in range(-8, 9, 2):
                cv.line([(cx + i, b), (cx + i + 1, b + 8)], PAPER[2] if i % 4 else PAPER[0])
            cv.rect(cx - 8, b - 1, 18, 1, INK).rect(cx - 8, b + 9, 18, 1, INK)
    # 가로대와 줄기 사이의 거미줄
    for cx, way in ((25, 1), (133, -1)):
        ends = [(cx, 104), (cx + way * 2, 98)]
        thread(cv, (cx, 40), (cx + way * 8, 21), -1.5, SILK[2], NIGHT[1])
        thread(cv, (cx, 32), (cx + way * 5, 21), -1, SILK[1], NIGHT[1])
        thread(cv, ends[0], (cx + way * 10, 111), 1.4, SILK[2], NIGHT[1])
        thread(cv, ends[1], (cx + way * 16, 111), 1.8, SILK[1], NIGHT[1])
    # 우듬지의 처진 가지
    for k, (cx, cy, reach, drop, deep) in enumerate(((17, 24, -15, 9, 9), (141, 24, 15, 9, 9), (19, 24, 13, 8, 7), (139, 24, -13, 8, 7), (17, 9, -15, 9, 11), (141, 9, 15, 9, 11), (17, 9, 24, 8, 10), (141, 9, -24, 8, 10), (17, 2, -11, 8, 9), (141, 2, 11, 8, 9), (17, 2, 16, 6, 8), (141, 2, -16, 6, 8))):
        one = Cv(w, h)
        needles(one, cx, cy, reach, drop, deep, FIR[1:], 7550 + k)
        over(cv, one)
    # 발치의 실뭉치와 바늘잎
    for a, b, r, ramp in ((30, 126, 6.4, YARN), (41, 129, 4.6, [BLUE[1], BLUE[2], BLUE[3], BLUE[4]]), (126, 126, 6.4, [IVORY[1], IVORY[2], STEEL[4], WHITE]), (115, 129.4, 4.6, [BRASS[0], BRASS[1], BRASS[2], BRASS[3]])):
        yarnball(cv, a, b, r, ramp, round(a))
    for a, q, s in ((8, 7, 7560), (150, 7, 7561), (22, 6, 7562), (136, 6, 7563)):
        bed(cv, a, 132, q, 2.6, s)
    return ink(cv)


def props() -> dict[str, Cv]:
    out = {"web": web(), "spool": spool(), "clothes": clothes(), "loom": loom(), "basket": basket(), "seat": seat()} | {f"cocoon{k}": cocoon(k) for k in range(2)}
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 전투 배경

SEAM = 104
HUB = (240, 50)
HAZE = [NIGHT[0], NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4], STEEL[3]]


def haze(cv: Cv) -> None:
    """빈터에 고인 달빛. 가장자리로 갈수록 숲의 어둠에 잠긴다"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 40, 9, 7601, 3) - 0.5
    d = np.hypot((x - HUB[0]) / 2.1, (y - HUB[1] - 16) * 1.0)
    lay(cv, clean(np.clip(np.floor(5.9 - d / 26 + n * 1.5), 1, 4), 2), HAZE)


def cone(cv: Cv, cx: float, top: float, foot: float, half: float, ramp: Sequence[str], seed: int) -> None:
    """먼 전나무 한 그루. 층층이 처진 가지의 끝이 들쭉날쭉하다"""
    x0, w = math.floor(cx - half) - 2, math.ceil(half * 2) + 5
    h = round(foot - top)
    one = Cv(w, h + 3)
    x, y = mesh(w, h + 3)
    step = 5.5 + half * 0.28
    tier = (y / step) % 1
    n = fbm(x, y, 1.4, 2.6, seed, 2) - 0.5
    wide = np.clip(np.floor(y / step) * step + tier * step * 1.35 + 1, 0.6, h) / h * half * (0.55 + 0.45 * tier) + n * min(2.6, half * 0.3)
    s = (x + x0 - cx)
    m = (np.abs(s) <= wide) & (y < h)
    lev = 1.5 - s / np.maximum(wide, 1) * 0.9 - (tier < 0.30) * 1.0 + n * 1.1
    lay(one, clean(np.clip(np.floor(lev), 0, 2)), list(ramp), m)
    paste_in(cv, one, x0, round(top))


def far_woods(cv: Cv) -> None:
    """겹겹의 전나무 숲. 뒤쪽일수록 달빛 안개에 잠겨 옅다"""
    g = rng(7610)
    for ramp, gap, top, half, clear in (((NIGHT[3], NIGHT[3], NIGHT[4]), 15, 46, 9, 0), ((NIGHT[2], NIGHT[2], NIGHT[3]), 21, 36, 13, 62), ((NIGHT[1], NIGHT[1], WATER[1]), 27, 22, 17, 104)):
        at = -8.0
        while at < BW + 10:
            off = abs(at - HUB[0])
            if off > clear:
                cone(cv, at, top + g.uniform(-9, 9) - off * 0.05, SEAM + 2, half * g.uniform(0.85, 1.15), ramp, int(g.integers(1, 9000)))
            at += gap * g.uniform(0.7, 1.25)


def great_web(cv: Cv) -> None:
    """빈터를 가로질러 친 거대한 거미줄. 이슬마다 달빛이 맺혀 별자리가 된다"""
    ends = [(150, 0), (190, -6), (225, -8), (262, -8), (300, -6), (340, 2), (364, 24), (366, 50), (352, 78), (322, 98), (286, 104), (244, 106), (200, 105), (160, 98), (128, 80), (114, 54), (118, 26)]
    orb(cv, HUB, ends, (0.44, 0.58, 0.72, 0.86, 0.99), STEEL[4], STEEL[3], 0.55, 7620, None, True)


def weaver_shadow(cv: Cv, cx: int, cy: int) -> None:
    """창에 비친 길쌈 어멈. 비녀를 꽂은 쪽머리와 마디가 꺾인 여섯 팔. 창살 사이의 19칸 안에 든다"""
    rows = ["........###........", ".....#########.....", "........###........", ".#.....#####.....#.", ".#....#######....#.", "..#...#######...#..", "..#...#######...#..", "...#...#####...#...", ".##.#...###...#.##.",
            "#..#.##.###.##.#..#", "#...##.#####.##...#", "#.....#######.....#", "...##.#######.##...", "..#..#########..#..", "..#...#######...#..", "..#...#######...#..", ".......#####......."]
    cv.grid(cx - 9, cy - 11, rows, {"#": LAMP[0]})


LAMP = [FOX[0], FIRE[2], FIRE[3], FIRE[4]]


def silk_house(cv: Cv) -> None:
    """거미줄 한가운데 매달린 고치 집. 초가처럼 이은 비단 지붕을 다홍 실로 얽었고 장지문에 불이 밝다"""
    cx = HUB[0]
    one = Cv(BW, BH)
    x, y = mesh(BW, BH)
    # 아래로 처진 고치
    t = np.clip((y - 62) / 24, 0, 1)
    half = 31 * np.sqrt(np.clip(1 - t**1.7, 0, 1))
    u = (x - cx) / np.maximum(half, 0.1)
    line = np.round(y + (x - cx) * 0.18 - u * u * 3) % 4 == 0
    m = (np.abs(u) <= 1) & (y >= 62) & (y < 86)
    lay(one, np.clip(np.floor(3.3 - u * 1.4 - t * 1.6 - line * 1.0), 0, 4), WRAP, m)
    # 벽
    m = (np.abs(x - cx) <= 28) & (y >= 36) & (y < 64)
    line = np.round(y + (x - cx) * 0.10) % 5 == 0
    lay(one, np.clip(np.floor(3.5 - (x - cx) / 28 * 1.3 - line * 1.0 - (y < 42) * 1.4), 0, 4), WRAP, m)
    over(cv, one, NIGHT[0], True)
    # 장지문
    within(cv, cx - 20, 38, 41, 26, house_door)
    # 툇마루
    one = Cv(BW, BH)
    one.rect(cx - 34, 63, 69, 4, WOOD[2]).rect(cx - 34, 63, 69, 1, WOOD[4]).rect(cx - 34, 66, 69, 1, WOOD[0])
    for a in range(cx - 30, cx + 34, 9):
        one.rect(a, 64, 1, 2, WOOD[1])
    over(cv, one, NIGHT[0], True)
    # 지붕
    one = Cv(BW, BH)
    u = (x - cx) / 41
    top, low = 15 + 19 * np.abs(u) ** 2.1, 38 + 3.0 * np.abs(u) ** 2
    m = (np.abs(u) <= 1) & (y >= top) & (y <= low + (np.round(x * 1.7) % 3 == 0))
    n = fbm(x - (x - cx) * (y / 90), y, 1.6, 9, 7631, 2) - 0.5
    lay(one, clean(np.clip(np.floor(3.7 - u * 1.5 - (y - top) / 17 * 1.5 + n * 2.8), 0, 4)), WRAP, m)
    lay(one, x * 0, [STEEL[1]], m & (y > low - 1.4))
    # 지붕을 얽은 다홍 실
    d1, d2 = (x - cx) * 0.8 + y, (x - cx) * 0.8 - y
    lay(one, (u > 0.2).astype(float), [RED[2], RED[1]], m & (y < low - 1) & ((np.round(d1) % 13 == 0) | (np.round(d2) % 13 == 0)))
    over(cv, one, NIGHT[0], True)
    dome(cv, cx, 14, 5, 3.6, [RED[0], RED[1], RED[2], RED[3]])
    # 매단 실
    for a, b in ((-10, 176), (-4, 212), (4, 268), (10, 304)):
        thread(cv, (cx + a, 14), (b, 0), 0, WHITE)
    cv.rect(cx, 0, 1, 12, WHITE)
    # 처마의 초롱
    for a in (-33, 33):
        put(cv, Cv(7, 9).grid(0, 0, ["...k...", "..rrr..", ".yyyyy.", ".ywwyo.", ".ywwyo.", ".yyyoo.", "..rrr..", "...r...", "...r..."], {"k": WOOD[1], "r": RED[2], "y": FIRE[3], "w": FIRE[4], "o": FIRE[2]}), cx + a - 3, 42, NIGHT[0])
    # 툇마루에서 늘어뜨린 달 무늬 베와 실뭉치
    cloth = night_cloth(23, 40, (11.4, 15, 6), ((7, 26, 1), (15, 29, 0), (14, 34, 1), (8, 33, 0)), 7640, 0)
    put(cv, cloth, cx - 11, 66, NIGHT[0])


def house_door(cv: Cv) -> None:
    """불 밝힌 장지문"""
    x, y = mesh(cv.w, cv.h)
    lay(cv, np.clip(np.floor(4.0 - np.hypot((x - 20) / 20, (y - 13) / 14) * 2.0), 1, 3), LAMP, (x > 1) & (x < 39) & (y > 1))
    weaver_shadow(cv, 20, 15)
    for a in (1, 10, 30, 39):
        cv.rect(a, 1, 1, 25, WOOD[1])
    for a in (4, 7, 33, 36):
        cv.rect(a, 2, 1, 24, FIRE[2])
    for b in (7, 14, 21):
        cv.rect(2, b, 8, 1, FIRE[2]).rect(31, b, 8, 1, FIRE[2])
    cv.rect(0, 0, 41, 2, WOOD[1]).rect(0, 0, 41, 1, WOOD[3]).rect(0, 0, 1, 26, WOOD[3]).rect(40, 0, 1, 26, WOOD[1])


def stand(cv: Cv, cx: float, foot: float, r: float, seed: int, ramp: list[str], lean: float = 0.0) -> None:
    """배경의 전나무 줄기 한 그루. 껍질이 세로로 갈라지고 뿌리가 땅을 움켜쥔다"""
    half = int(r * 3.4 + abs(lean) + 3)
    one = Cv(half * 2, round(foot + r * 0.8) + 3)
    for k, (a, b) in enumerate(((-1.0, 0.0), (1.0, -0.1))):
        limb(one, [(half + a * r * 0.5, foot - r * 1.7, r * 0.6), (half + a * r * 1.3, foot - r * 0.35, r * 0.46), (half + a * r * 2.8, foot + b * r, r * 0.12)], ramp, seed + k, 1.2, NIGHT[0])
    limb(one, [(half + lean, -4, r * 0.84), (half + lean * 0.4, foot * 0.5, r * 0.94), (half, foot - r * 1.4, r * 1.06), (half, foot - r * 0.7, r * 1.16)], ramp, seed + 7, 1.0, NIGHT[0])
    # 앞으로 뻗은 뿌리가 줄기의 밑동을 가린다
    for k, (a, b, q) in enumerate(((-0.62, 0.30, 0.46), (0.66, 0.34, 0.44), (0.02, 0.62, 0.50))):
        limb(one, [(half + a * r * 0.7, foot - r * 1.7, r * 0.40), (half + a * r, foot - r * 0.5, r * q), (half + a * r * 1.9 + r * 0.1, foot + b * r, r * 0.16)], ramp, seed + 3 + k, 1.2, NIGHT[0])
    x, y = mesh(one.w, one.h)
    crack = fbm(x, y, max(1.2, r * 0.26), max(5, r * 1.5), seed + 9, 2)
    lay(one, x * 0, [ramp[0]], alpha(one) & (np.abs(crack - 0.5) < 0.035) & (y < foot - r * 0.9))
    within(cv, int(cx) - half, 0, one.w, one.h, lambda c: over(c, one, NIGHT[0], True))


def lashings(cv: Cv, cx: float, r: float, marks: Sequence[tuple[int, str]]) -> None:
    for b, c in marks:
        thread(cv, (cx - r * 0.96, b), (cx + r * 0.92, b + r * 0.24), r * 0.16, c, NIGHT[0])


def ladder_web(cv: Cv, a: Pt, b: Pt, sag: float, seed: int) -> None:
    """출렁다리처럼 이은 거미줄. 난간 줄 하나와 발판 줄 둘을 가는 실로 엮었다"""
    rail = thread(cv, (a[0], a[1] - 9), (b[0], b[1] - 9), sag + 2, STEEL[3])
    deck = sagged(a, b, sag)
    low = sagged((a[0], a[1] + 3), (b[0], b[1] + 3), sag)
    for i in range(3, len(deck) - 2, 5):
        cv.line([rail[i], deck[i]], STEEL[2])
        cv.line([deck[i], low[i]], STEEL[3])
        cv.line([deck[i], low[min(i + 5, len(low) - 1)]], STEEL[2])
    cv.dots(low, STEEL[2]).dots(deck, WHITE)
    g = rng(seed)
    cv.dots([rail[int(g.integers(4, len(rail) - 4))] for _ in range(7)], WHITE)


def wash(k: int) -> Cv:
    """배경에 널 작은 옷. 번호마다 모양과 빛깔이 다르다"""
    return [lambda: jacket(4, 7, 11, CRIMSON, BRASS[3]), lambda: trousers(9, 11, WHITECLOTH), lambda: jacket(4, 7, 11, GOLD, RED[2], True), lambda: skirt(12, 12, PINK), lambda: sock(),
            lambda: jacket(4, 7, 11, JADE, IVORY[3], False, 5), lambda: trousers(9, 11, INDIGO), lambda: skirt(12, 12, CRIMSON), lambda: jacket(4, 7, 11, PLUM, BRASS[3]), lambda: jacket(4, 7, 11, WHITECLOTH, RED[2]),
            lambda: skirt(12, 12, JADE), lambda: jacket(4, 7, 11, PINK, BLUE[2])][k % 12]()


def lines(cv: Cv) -> None:
    """나무와 고치 집을 잇는 다리와 빨랫줄"""
    ladder_web(cv, (122, 70), (206, 65), 9, 7650)
    ladder_web(cv, (360, 66), (275, 65), 8, 7651)
    for a, b, sag, items in (((118, 26), (203, 32), 7, ((0.18, 0), (0.42, 1), (0.66, 3), (0.86, 4))), ((364, 22), (277, 32), 7, ((0.16, 10), (0.40, 9), (0.62, 6), (0.84, 2)))):
        hang(cv, thread(cv, a, b, sag, WHITE), [(t, wash(k)) for t, k in items], NIGHT[0])


def boughs(cv: Cv) -> None:
    """머리 위로 늘어진 전나무 가지. 가운데는 짧게 틔우고 맨 위는 한 빛깔로 끝낸다"""
    g = rng(7660)
    for ramp, base, deep, n in (((NIGHT[0], NIGHT[1], NIGHT[1], WATER[1]), 6, 17, 34), (FIR[:4], 0, 14, 40)):
        for k in range(n):
            a = g.uniform(-10, BW + 10)
            out = np.clip((abs(a - HUB[0]) - 66) / 170, 0, 1)
            if out == 0 and g.random() < 0.6:
                continue
            way = 1 if g.random() < 0.5 else -1
            y0 = base + out * 22 * g.random() - 3
            d, reach = deep * (0.5 + out * 0.6), g.uniform(20, 34) * (0.7 + out * 0.5)
            one = Cv(80, 60)
            needles(one, 40, 6, way * reach, 7 + out * 8, d, ramp, 7670 + k)
            within(cv, round(a) - 40, round(y0) - 6, 80, 60, lambda c: over(c, one, NIGHT[0], True))
    x, y = mesh(BW, BH)
    lay(cv, x * 0, [NIGHT[0]], y < 2 + np.round(fbm(x, y * 0, 4, 9, 7665, 2) * 5))


def ground(cv: Cv) -> None:
    """달빛이 고인 바늘잎 땅. 가운데는 밝기가 같은 두 빛깔만 쓴다"""
    x, _ = mesh(BW, BH)
    u, v, y = ground_uv()
    side = np.clip(np.hypot((x - 240) / 250, (y - 168) / 96), 0, 1.4)
    seam = SEAM - 1 + np.round(fbm(x, x * 0, 6, 9, 7701, 2) * 3)
    n = fbm(u, v, 24, 5, 7702, 3) - 0.5
    lev = 2.8 + n * (0.7 + side * 1.6) - np.clip(side - 0.70, 0, 1) * 4.2
    lev = clean(np.clip(np.floor(np.where(y < seam + 2, lev - 1, lev)), 0, 2), 3)
    where = y >= seam
    lay(cv, lev, [NIGHT[2], NIGHT[3], STEEL[1]], where)
    patch = clean((fbm(u, v, 30, 4, 7703, 3) > 0.57).astype(float), 2) > 0
    lay(cv, x * 0, [NIGHT[3]], where & patch & (lev == 2))
    pool = 1 - np.hypot((x - HUB[0]) / 170, (y - 106) / 38)
    lit = clean((fbm(u, v, 14, 1.4, 7704, 2) * 0.9 + pool * 0.55 > 0.84).astype(float), 2) > 0
    lay(cv, x * 0, [NIGHT[4]], where & lit & (pool > 0) & (y > seam + 1))
    warm = clean((fbm(u, v, 9, 1.0, 7705, 2) + pool * 0.5 > 1.10).astype(float), 1) > 0
    lay(cv, x * 0, [STEEL[2]], where & warm & (pool > 0) & (y > seam + 1))
    g = rng(7710)
    for k in range(420):
        px, py = int(g.integers(2, BW - 9)), int(g.integers(109, BH - 5))
        mid = 70 < px < 410 and py > 112
        if mid and g.random() < 0.62:
            continue
        c = (HAIR[2], STEEL[0], HAIR[2], NIGHT[4], HAIR[3])[k % 5] if not mid else (HAIR[2], NIGHT[3], HAIR[2], STEEL[0])[k % 4]
        big = py > 170
        for a, b in FALLEN[k % len(FALLEN)]:
            cv.rect(px + a * (2 if big else 1), py + b, 2 if big else 1, 1, c)


def edge_webs(cv: Cv) -> None:
    """양옆 큰 나무의 겨드랑이에 친 거미줄. 끝은 화면 밖으로 나간다"""
    orb(cv, (74, 60), [(48, 24), (66, 16), (86, 20), (98, 38), (100, 62), (92, 86), (74, 98), (54, 92), (46, 74), (45, 48)], (0.3, 0.5, 0.7, 0.9), STEEL[4], STEEL[3], 0.5, 7720, None, True)
    orb(cv, (408, 64), [(434, 30), (416, 22), (398, 26), (386, 44), (384, 66), (390, 88), (408, 100), (428, 94), (438, 78), (437, 52)], (0.3, 0.5, 0.7, 0.9), STEEL[4], STEEL[3], 0.5, 7721, None, True)


def skirt_firs(cv: Cv) -> None:
    """빈터 가장자리의 어린 전나무. 가운데는 틔운다"""
    g = rng(7730)
    for y0, ramp in ((SEAM + 1, (NIGHT[0], NIGHT[1], WATER[1])), (SEAM + 4, (NIGHT[1], WATER[1], WATER[2]))):
        for a in range(-4, BW + 8, 13):
            if abs(a - HUB[0]) > 84:
                s = g.uniform(6, 10)
                cone(cv, a + g.uniform(-4, 4), y0 - s * 1.9, y0 + g.uniform(0, 3), s, ramp, int(g.integers(1, 9000)))


def bg() -> Cv:
    cv = Cv(BW, BH)
    haze(cv)
    far_woods(cv)
    great_web(cv)
    ground(cv)
    skirt_firs(cv)
    for cx, foot, r, lean in ((118, 108, 5.4, -4), (364, 107, 5.2, 5)):
        stand(cv, cx, foot, r, 7740 + cx, BARK, lean)
    lines(cv)
    silk_house(cv)
    lashings(cv, 118, 5.4, ((60, SILK[2]), (62, SILK[1]), (70, SILK[2]), (27, SILK[3])))
    lashings(cv, 364, 5.2, ((57, SILK[2]), (66, SILK[2]), (68, SILK[1]), (22, SILK[3])))
    edge_webs(cv)
    for cx, foot, r, lean in ((30, 140, 15, -7), (452, 136, 14, 6)):
        stand(cv, cx, foot, r, 7760 + cx, BARK, lean)
    lashings(cv, 28, 15.4, ((72, SILK[2]), (75, SILK[1]), (92, RED[2]), (94, RED[2]), (95, RED[1])))
    lashings(cv, 454, 14.4, ((66, SILK[2]), (69, SILK[1]), (88, RED[2]), (90, RED[2]), (91, RED[1])))
    boughs(cv)
    # 앞으로 가로지른 빨랫줄. 큰 나무에서 가까운 나무까지
    for a, b, sag, items in (((40, 44), (116, 34), 10, ((0.20, 5), (0.48, 8), (0.76, 7))), ((442, 40), (366, 32), 10, ((0.22, 11), (0.50, 1), (0.76, 0)))):
        hang(cv, thread(cv, a, b, sag, WHITE), [(t, wash(k)) for t, k in items], NIGHT[0])
    # 실패에서 풀려 나와 큰 나무까지 이어진 다홍 실
    trail = smooth([(56, 230, 1), (76, 233, 1), (88, 222, 1), (76, 212, 1), (69, 220, 1), (79, 227, 1), (92, 208, 1), (72, 184, 1), (62, 166, 1), (68, 154, 1), (56, 145, 1)], 14)
    for p, q in zip(trail, trail[1:]):
        thread(cv, p[:2], q[:2], 0, RED[2], NIGHT[2])
    for a, b in ((92, 150), (404, 156), (420, 182), (100, 188), (398, 222), (110, 230)):
        put(cv, Cv(7, 8).grid(0, 0, ["..hm...", ".hmdm..", "hmdmdm.", "mdmdmdd", "hmdmdm.", "mdmdmdd", ".mdmdd.", "..ddd.."], {"h": HAIR[3], "m": HAIR[2], "d": HAIR[1]}), a, b, NIGHT[0])
    # 앞쪽 귀퉁이
    for one, px, py in ((cocoon(1), 4, 152), (cocoon(0), 452, 146), (spool(), 26, 196), (basket(), 440, 200), (loom(), -10, 202)):
        cv.oval(px, py + one.h - 4, one.w, 6, NIGHT[2])
        paste_in(cv, one, px, py)
    return cv


# ---------------------------------------------------------------- 예시 지도와 검사

PLAN = ["####################", "####################", "####################", "####################", "####..........######", "###.............####", "##...............###", "##.....###........##",
        "##.....###........##", "###...............##", "###......##......###", "####.....##.....####", "#####..........#####", "####################", "####################"]


def mob(k: int, col: int = 0) -> Image.Image:
    """이 사냥터의 몹. 아직 그려지지 않았으면 개미 둑의 몹을 세운다"""
    name = f"mobs_{ID}.png" if (OUT / f"mobs_{ID}.png").exists() else "mobs_anthill.png"
    return cell(name, col, k % (Image.open(OUT / name).height // 48), 48, 48)


def lord(col: int = 0) -> tuple[Image.Image, int, int]:
    """왕의 한 장과 발이 닿는 자리"""
    name = "boss_weaver" if (SHEETS / "boss_weaver.json").exists() else "boss_reishi"
    box = json.loads((SHEETS / f"{name}.json").read_text(encoding="utf-8"))
    return cell(f"{name}.png", col, 0, box["fw"], box["fh"]), box["ox"], box["oy"]


def demo(ts: dict[str, Cv], ps: dict[str, Cv], king: bool = True) -> Cv:
    """FieldScene.paintMap과 같은 순서로 깐 예시 지도"""
    ch, cw = len(PLAN), len(PLAN[0])
    cv = Cv(cw * T, ch * T)
    r = rng(7900)
    solid = lambda i, j: not (0 <= i < cw and 0 <= j < ch) or PLAN[j][i] == "#"
    dark = Image.new("RGBA", cv.im.size, (0, 0, 0, 0))
    for j in range(ch):
        for i in range(cw):
            if solid(i, j):
                name = f"base{r.integers(3)}" if not solid(i, j + 1) else f"face{r.integers(3)}" if not solid(i, j + 2) else f"top{r.integers(2)}"
            else:
                name = f"extra{r.integers(2)}" if r.random() < 0.07 else f"floor{r.integers(6)}"
                for hit, box in ((solid(i, j - 1), (T, 5)), (solid(i - 1, j), (2, T))):
                    if hit:
                        dark.paste((24, 16, 16, 82), (i * T, j * T, i * T + box[0], j * T + box[1]))
            cv.paste(ts[f"{ID}_{name}"], i * T, j * T)
    cv.im.alpha_composite(dark)
    things = [(ps[f"{ID}_{n}"].im, i, j) for n, i, j in (
        ("seat", 11, 3), ("cocoon0", 5, 2), ("cocoon1", 15, 5), ("cocoon0", 3, 7), ("spool", 5, 4), ("web", 15, 8), ("clothes", 4, 5), ("basket", 7, 3), ("loom", 16, 6),
        ("spool", 12, 9), ("loom", 13, 10), ("basket", 6, 9), ("web", 4, 8), ("cocoon1", 11, 10), ("clothes", 7, 10))]
    things.append((chest(False).im, 11, 7))
    things += [(cell("heroes_field.png", 0, k * 3, 48, 48), i, j) for k, (i, j) in enumerate(((8, 5), (9, 7), (6, 6), (7, 8)))]
    things += [(mob(k), i, j) for k, (i, j) in enumerate(((6, 5), (14, 5), (13, 6), (10, 9), (15, 9), (12, 8), (4, 7)))]
    boss, ox, oy = lord()
    if king:
        things.append((boss, 11, 4))
    for im, i, j in sorted(things, key=lambda q: q[2]):
        px, py = i * T + 12, (j + 2) * T + 21
        if im.size == (48, 48):
            shade_oval(cv, px, py, 18, 6)
            py += 3
        elif im is boss:
            shade_oval(cv, px, py, 60, 12)
            paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
            continue
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - im.width // 2, py - im.height + 1)
    return cv


def battle(back: Cv, king: bool) -> Cv:
    """king이면 왕과 실뭉치 셋, 아니면 몹 다섯"""
    cv = back.copy()
    who = [(cell("heroes_battle.png", 0, k, 64, 64), 32, 61, px, py) for k, (px, py) in enumerate(((198, 176), (196, 226), (132, 138), (128, 206)))]
    if king:
        who.append((*lord(), 336, 200))
        who += [(mob(4), 24, 45, px, py) for px, py in ((262, 150), (254, 196), (268, 230))]
    else:
        who += [(mob(k), 24, 45, px, py) for k, (px, py) in enumerate(((276, 146), (270, 214), (334, 134), (338, 180), (330, 230)))]
    for im, ox, oy, px, py in sorted(who, key=lambda q: q[4]):
        shade_oval(cv, px, py, 80 if im.width > 64 else 26, 8)
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
    return cv


TILE_NAMES = {f"{ID}_{k}{i}" for k, n in (("top", 2), ("face", 3), ("base", 3), ("floor", 6), ("extra", 2)) for i in range(n)}
PROP_SIZES = {"web": (52, 50), "spool": (34, 40), "clothes": (62, 42), "cocoon0": (26, 44), "cocoon1": (26, 44), "loom": (42, 36), "basket": (34, 34), "seat": SEAT}


def plain_field(ts: dict[str, Cv]) -> Cv:
    """바닥과 벽 윗면을 넓게 깔아 되풀이되는 무늬가 보이는지 본다"""
    cv, r = Cv(T * 24, T * 9), rng(7950)
    for j in range(9):
        for i in range(24):
            cv.paste(ts[f"{ID}_floor{r.integers(6)}" if i < 15 else f"{ID}_top{r.integers(2)}"], i * T, j * T)
    return cv


def gather(out: Path, names: list[str]) -> None:
    """미리보기를 두 줄로 모아 한 장(all.png)에 담는다"""
    ims = [Image.open(out / f"{n}.png") for n in names]
    cols = [ims[:len(ims) // 2], ims[len(ims) // 2:]]
    big = Image.new("RGB", (sum(max(i.width for i in c) + 12 for c in cols), max(sum(i.height + 12 for i in c) for c in cols)), rgba(NIGHT[0])[:3])
    x = 0
    for c in cols:
        y = 0
        for im in c:
            big.paste(im, (x, y))
            y += im.height + 12
        x += max(i.width for i in c) + 12
    big.save(out / "all.png")


def main() -> None:
    ts, ps, back = tiles(), props(), bg()
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(atlas(ts, width=264)[0], out / "tiles.png", 4, bg="#ffffff")
        preview(atlas(ps, width=160)[0], out / "props.png", 5, bg=STEEL[1])
        preview(demo(ts, ps).im, out / "map.png", 3)
        preview(demo(ts, ps, False).im, out / "map_seat.png", 3)
        preview(back.im, out / "bg.png", 3)
        preview(battle(back, False).im, out / "battle.png", 3)
        preview(battle(back, True).im, out / "battle_king.png", 3)
        preview(plain_field(ts).im, out / "field.png", 2)
        gather(out, ["map", "map_seat", "tiles", "battle", "battle_king", "props"])
    if set(ts) != TILE_NAMES:
        raise ValueError(f"타일 이름이 규격과 다름: {set(ts) ^ TILE_NAMES}")
    for n, c in ts.items():
        if not alpha(c).all() or (c.w, c.h) != (T, T):
            raise ValueError(f"타일 {n}: 빈 픽셀 또는 크기 오류")
    if {n: (c.w, c.h) for n, c in ps.items()} != {f"{ID}_{k}": v for k, v in PROP_SIZES.items()}:
        raise ValueError("소품 이름 또는 크기가 규격과 다름")
    for n, c in ps.items():
        ys = np.nonzero(alpha(c).any(1))[0]
        if len(ys) == 0 or c.h - 1 - ys[-1] > 2:
            raise ValueError(f"소품 {n}: 비었거나 아래 여백이 2px 초과")
        if clipped(c):
            raise ValueError(f"소품 {n}: 캔버스 끝에서 잘림")
    if not alpha(back).all() or (back.w, back.h) != (BW, BH):
        raise ValueError(f"bg_{ID}: 빈 픽셀 또는 크기 오류")
    tim, tpos = atlas(ts, width=264, pad=1)
    pim, ppos = atlas(ps, width=160, pad=1)
    for im, n in ((tim, f"tiles_{ID}"), (pim, f"props_{ID}"), (back.im, f"bg_{ID}")):
        check(im, n)
    flat_top(back, f"bg_{ID}")
    save(tim, f"tiles_{ID}.png", tpos)
    save(pim, f"props_{ID}.png", ppos)
    save(back.im, f"bg_{ID}.png")


if __name__ == "__main__":
    main()
