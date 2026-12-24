"""이무기 늪(lake)의 타일, 소품, 전투 배경을 그린다.

실행: python3 tools/art/region_lake.py [미리보기 폴더]
- 출력: public/assets/의 tiles_lake·props_lake(png, json)와 bg_lake.png
- 미리보기 폴더를 주면 확대 그림, 예시 지도, 예시 전투 장면을 그곳에 저장
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Callable

import numpy as np
from PIL import Image

from pix import INK, OUT, PAL, Cv, atlas, preview, rgba, save
from world import (BH, BW, HORIZON, T, alpha, check, chest, clean, clipped, crag, fbm, flat_top, glow_at, ground_uv, ink,
                   lay, mesh, paste_in, pebble, rim, rng, rock_field, rock_levels, shrine, spike, spots, stone, tile_noise, tube,
                   vault, worley)

NIGHT, WATER, TEAL, FOXF = PAL["night"], PAL["water"], PAL["teal"], PAL["foxfire"]
STEEL, ROSE, RED, IVORY = PAL["steel"], PAL["rose"], PAL["red"], PAL["ivory"]
PURPLE, LEAF, HAIR, DIRT, SKIN = PAL["purple"], PAL["leaf"], PAL["hair"], PAL["dirt"], PAL["skin"]
GLOW, WHITE = PAL["glow"][0], PAL["mono"][2]

# 젖은 바위: 어두운 색에서 밝은 색 순서
WALL_R = [NIGHT[0], NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4], STEEL[3]]
WET_R = [WATER[0], WATER[0], WATER[1], WATER[2], TEAL[2], WATER[3]]
TOP_R = [NIGHT[0], NIGHT[0], NIGHT[0], NIGHT[1], NIGHT[1], NIGHT[2]]


# ---------------------------------------------------------------- 타일

def floor(var: int) -> Cv:
    """젖은 바위 바닥. 금과 물 밴 돌은 타일 끝에 닿지 않게 하여 어떻게 섞어 깔아도 이어진다"""
    cv = Cv(T, T)
    x, y = mesh(T, T)
    r = rng(1012, var)
    j = [(r.random((5, 5)) - 0.5) * 0.9 for _ in range(2)]
    wx, wy = x + (fbm(x, y, 6, 6, 1013 + var, 2) - 0.5) * 5, y + (fbm(x, y, 6, 6, 1023 + var, 2) - 0.5) * 5
    ci, cj, f1, f2, _, dy = worley(wx / 9 + 1.2 + r.random() * 0.5, wy / 7.5 + 1.2 + r.random() * 0.5, *j)
    edge, cell = f2 - f1, cj * 5 + ci
    inner = np.minimum(np.minimum(x, T - 1 - x), np.minimum(y, T - 1 - y))
    worn = fbm(x, y, 5, 4, 1033 + var, 2)
    rest = r.random(25)[cell]
    crack = (edge < (0.05 if var == 3 else 0.085)) & (worn > 0.47) & (inner >= 1)
    # 물이 밴 돌은 통째로 안쪽에 든 것 하나만, 넓이를 비슷하게 고른다
    area = np.bincount(cell.ravel(), (edge > 0.16).ravel(), 25)
    area[np.unique(cell[inner < 1])] = 0
    soaked = (cell == np.argmin(np.abs(area - 26 - 4 * (var % 3)))) & (var not in (0, 4))
    lay(cv, clean(np.where(crack, 0, 1.0 + (soaked & (edge > 0.16))), 2), [NIGHT[1], NIGHT[2], WATER[1]])
    # 돌 위쪽 모서리에 걸린 빛
    lit = (dy < -0.18) & (edge > 0.10) & (edge < 0.26) & (rest > 0.3) & (inner >= 1)
    lay(cv, clean(np.where(lit, 1.0, 0), 2), [NIGHT[3]], clean(lit.astype(float), 2) > 0)
    if var % 2 == 0:
        px, py = spots(1040 + var, 1, 3, T - 7, 1)[0]
        pebble(cv, px, py, [NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4]], big=var == 2)
    else:
        px, py = spots(1040 + var, 1, 3, T - 8, 1)[0]
        cv.line([(px, py), (px + 3, py)], WATER[2]).px(px + 1, py, WATER[3])
    return cv


def shared_tones(common: int, p: int, q: int, rows: tuple[int, ...]) -> np.ndarray:
    """rock_field에서 모든 변종이 함께 쓰는 돌들의 밝기 값"""
    a = rng(common, 2).random((q, p))
    return np.concatenate([a[:, 0], *(a[k] for k in rows)])


def extra(var: int) -> Cv:
    cv = floor(var + 1)
    if var == 0:
        # 하늘빛이 비친 웅덩이
        cv.oval(2, 6, 19, 11, NIGHT[1]).oval(9, 12, 12, 8, NIGHT[1])
        cv.oval(3, 7, 18, 9, WATER[1]).oval(10, 12, 11, 7, WATER[1])
        cv.oval(5, 9, 13, 6, WATER[2]).oval(12, 13, 7, 4, WATER[2])
        cv.rect(6, 10, 6, 1, WATER[3]).rect(8, 11, 2, 1, WATER[4]).rect(13, 14, 4, 1, WATER[3]).rect(6, 13, 3, 1, WATER[1])
        cv.line([(6, 17), (9, 17)], NIGHT[3]).line([(12, 20), (17, 20)], NIGHT[3])
        return cv
    # 물이끼와 빛나는 작은 버섯
    n = fbm(*mesh(T, T), 4, 3, 1050, 2)
    x, y = mesh(T, T)
    d = np.hypot((x - 12) / 9.5, (y - 13) / 7) + (n - 0.5) * 1.1
    lay(cv, clean((d < 0.75) + (n > 0.62).astype(float), 1), [TEAL[0], TEAL[0], TEAL[1]], d < 0.95)
    for mx, my, s in ((7, 9, 1), (13, 7, 0), (15, 13, 1), (9, 15, 0)):
        cv.px(mx + 1, my + 2, NIGHT[4]).px(mx + 1, my + 3, NIGHT[1]).px(mx + 2, my + 3, NIGHT[1])
        cv.line([(mx, my + 1), (mx + 2, my + 1)], FOXF[1])
        cv.px(mx + 1, my, FOXF[2])
        if s:
            cv.line([(mx, my), (mx + 2, my)], FOXF[2]).px(mx, my, FOXF[3]).px(mx + 1, my + 3, NIGHT[4])
    return cv


# 물결 한 줄. h 밝은 등, g 반짝임, k 그 아래 그늘
WAVES = [
    ["..hhhh...", "hhkkkkhhh"],
    ["hhh....", "kkkhhhh"],
    [".hhghh.", "hkkkkkh"],
    ["...hhhhh", "hhhkkkkk"],
    ["hhhh", ".kkk"],
    ["hggh", "kkkk"],
]


def water(frame: int) -> Cv:
    """얕은 물. 좌우 끝을 넘는 물결 두 줄은 세 장이 같아 섞어 깔아도, 차례로 넘겨도 이어진다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, WATER[1])
    ink_of = {"h": WATER[2], "g": WATER[3], "k": WATER[0]}
    r = rng(1120)
    rows = [(4, 20, 0, 0), (15, 19, 3, 0)] + [(y, x, k, 1) for y, x, k in ((1, 6, 1), (8, 3, 2), (8, 13, 4), (12, 7, 0), (18, 4, 5), (20, 10, 2), (5, 9, 4))]
    for y, x, k, free in rows:
        x += free * (int(r.integers(-1, 2)) + (0, 2, 1)[frame] * (1 if y % 2 else -1))
        if free and (y + frame) % 5 == 0:
            k = 4
        for ox in (0, -T):
            cv.grid(x + ox, y, WAVES[k], ink_of)
    return cv


def shore(sides: int, nooks: int) -> Cv:
    """물 칸 가운데 땅과 맞닿은 칸.

    sides: 땅이 있는 변의 합(위 1, 오른쪽 2, 아래 4, 왼쪽 8)
    nooks: 양옆 변은 물인데 대각선만 땅인 모서리의 합(왼쪽 위 1, 오른쪽 위 2, 오른쪽 아래 4, 왼쪽 아래 8)
    """
    x, y = mesh(T, T)
    e = T - 1
    # 굽이는 타일 양 끝에서 0이 되어 이웃과 이어진다
    r, t = rng(1200, sides, nooks), np.arange(T) / e * np.pi
    wob = [np.round(np.sin(2 * t) * r.uniform(-1.6, 1.6) + np.sin(3 * t) * r.uniform(-1.2, 1.2) + np.sin(5 * t) * r.uniform(-0.8, 0.8)) for _ in range(4)]
    dist = [y - wob[0][None, :], e - x - wob[1][:, None], e - y - wob[2][None, :], x - wob[3][:, None]]
    depth = np.full((T, T), 99.0)
    for k in range(4):
        if sides >> k & 1:
            # 맞닿은 두 변의 모서리는 크게 둥글린다
            both = 11 - np.hypot(np.maximum(11 - depth, 0), np.maximum(11 - dist[k], 0))
            depth = np.where((depth < 11) & (dist[k] < 11), both, np.minimum(depth, dist[k]))
    for k, (cx, cy) in enumerate(((0, 0), (e, 0), (e, e), (0, e))):
        if nooks >> k & 1:
            depth = np.minimum(depth, np.hypot(x - cx, y - cy))
    land = depth < 4
    # 물가로 갈수록 밝아지는 바닥
    cv = water((sides + nooks) % 3)
    base = np.array(cv.im)
    calm = (base == np.array(rgba(WATER[0]))).all(2) | (base == np.array(rgba(WATER[1]))).all(2)
    lay(cv, x * 0, [WATER[2]], (depth < 10) & calm)
    lay(cv, x * 0, [WATER[3]], (depth < 10) & ~calm)
    lay(cv, x * 0, [WATER[1]], (depth >= 10) & (depth < 11))
    # 위쪽 물가는 턱의 앞면이 보인다
    face = np.zeros((T, T), bool)
    for k in range(1, 4):
        face[k:] |= land[:-k]
    face &= ~land & (depth < 9)
    foot = np.zeros((T, T), bool)
    foot[1:] = face[:-1]
    foot &= ~land & ~face
    lay(cv, x * 0, [WATER[3]], ((depth < 5.2) & ~land) | foot)
    # 물가 선에 군데군데 맺힌 빛
    lay(cv, x * 0, [WATER[4]], (((depth < 5.2) & ~land) | foot) & ((x * 5 + y * 3) % 17 < 5) & (rim(reach=3) > 0.6))
    lay(cv, clean((depth < 5) + 0.0), [NIGHT[0], NIGHT[1]], face)
    soil = np.array(floor(0).im)
    cv.paste(Image.fromarray(np.where(land[:, :, None], soil, 0).astype(np.uint8), "RGBA"), 0, 0)
    lip = land & ~np.roll(land, -1, 0) & (y < e)
    lay(cv, x * 0, [NIGHT[3]], lip)
    lay(cv, x * 0, [NIGHT[1]], land & (depth >= 3) & ~lip)
    return cv


def water_name(wet: Callable[[int, int], bool], pick: int) -> str:
    """물 칸에 깔 타일 이름. wet(dx, dy)는 그 방향 이웃이 물인지, pick은 lwater 번호"""
    n, e, s, w = wet(0, -1), wet(1, 0), wet(0, 1), wet(-1, 0)
    sides = sum(1 << k for k, v in enumerate((n, e, s, w)) if not v)
    pairs = ((n and w, -1, -1), (n and e, 1, -1), (s and e, 1, 1), (s and w, -1, 1))
    nooks = sum(1 << k for k, (open_, dx, dy) in enumerate(pairs) if open_ and not wet(dx, dy))
    return f"lshore{sides}_{nooks}" if sides or nooks else f"lwater{pick}"


def shores() -> dict[str, Cv]:
    out = {}
    for m in range(16):
        free = [k for k in range(4) if not (m >> k & 1) and not (m >> ((k + 3) % 4) & 1)]
        for c in range(16):
            if (m or c) and all(k in free for k in range(4) if c >> k & 1):
                out[f"lshore{m}_{c}"] = shore(m, c)
    return out


def wall_top(var: int) -> Cv:
    cv = Cv(T, T)
    tone, edge, dx, dy = rock_field(T, T, 8, 8, 1301, var, (0,))
    lay(cv, clean(rock_levels(tone, edge, dx, dy, spread=1.8)), TOP_R)
    n = tile_noise(3, 1302, var)
    lay(cv, n * 0, [WATER[0]], (n > 0.80) & (edge > 0.09))
    return cv


def wall_column(var: int) -> tuple[Cv, Cv]:
    """벽 두 칸을 한 번에 그려 나눈다. 아래 칸에 물때 선이 지난다"""
    h = T * 2
    cv = Cv(T, h)
    tone, edge, dx, dy = rock_field(T, h, 8, 12, 1310, var, (2,))
    # 변종이 함께 쓰는 돌은 밝기를 눌러 24px마다 같은 돌이 도드라지지 않게 한다
    tone = np.where(np.isin(tone, shared_tones(1310, 3, 4, (2,))), 0.42 + tone * 0.16, tone)
    x, y = mesh(T, h)
    lev = rock_levels(tone, edge, dx, dy, slope=1.6, spread=1.8)
    lev = lev + np.interp(y, [0, 8, 24, 40, 48], [0.4, 0.1, -0.35, -0.7, -1.3])
    lev = np.where(edge < 0.09, np.minimum(lev, 0.9), np.maximum(lev, 1))
    lev = clean(np.clip(np.floor(lev), 0, 4))
    lay(cv, lev, WALL_R)
    r = rng(1320, var)
    def curve(knots: int, mid: int, lo: int, hi: int) -> np.ndarray:
        v = [mid] + [int(q) for q in r.integers(lo, hi, knots)] + [mid]
        return np.round(np.interp(np.arange(T), np.linspace(0, T, knots + 2), v)).astype(int)
    # 물에 잠겼던 아래쪽은 푸른 물때가 배었다
    tide = curve(4, 31, 29, 34)
    lay(cv, lev, WET_R, y >= tide[None, :])
    for i in range(T):
        if (i * 5 + var * 3) % 7 < 5 and lev[tide[i], i] > 0:
            cv.px(i, int(tide[i]), WATER[3] if lev[tide[i], i] >= 2 else WATER[2])
    # 윗입술과 늘어진 이끼
    top = curve(7, 3, 2, 6)
    for i in range(T):
        t = int(top[i])
        cv.rect(i, 0, 1, max(1, t - 2), NIGHT[1]).px(i, max(1, t - 2), NIGHT[4] if (i + var) % 7 < 5 else NIGHT[3]).px(i, max(1, t - 2) + 1, NIGHT[3])
    for a, b, ln in ([(2, 7, 5)], [(5, 8, 4), (13, 21, 9)], [])[var]:
        for i in range(a, b):
            m = round(ln * math.sin(math.pi * (i - a + 0.6) / (b - a + 0.2)) * (1 if i % 2 else 0.6)) + 2
            t = max(0, int(top[i]) - 2)
            cv.rect(i, t, 1, m, TEAL[1]).px(i, t, TEAL[2]).px(i, t + m - 1, TEAL[0]).px(i, t + m, NIGHT[1])
    # 스며 흐르는 물줄기
    for sx, a, b in ([], [(3, 9, 26)], [(17, 5, 31), (5, 12, 22)])[var]:
        for j in range(a, b):
            if (j + sx) % 9 < 7:
                cv.px(sx + (j // 8) % 2, j, WATER[3] if j % 9 == 2 else WATER[2])
    if var == 2:
        # 물에 잠겼던 돌에 엉긴 물이끼
        m = fbm(x, y, 5, 3, 1325 + var, 2) - np.hypot((x - 13 - var * 2) / 9, (y - 37) / 6) * 0.45
        lay(cv, clean((m > 0.18) + (m > 0.32).astype(float), 1), [TEAL[0], TEAL[0], TEAL[1]], (m > 0.08) & (edge > 0.07) & (y > 32))
    # 발치: 고인 물과 구른 돌
    bot = curve(5, 43, 41, 46)
    for i in range(T):
        for j in range(int(bot[i]), h):
            k = j - int(bot[i])
            cv.px(i, j, NIGHT[0] if k == 0 else WATER[0] if j < 46 else NIGHT[1])
    for bx, big in ((int(r.integers(2, 9)), True), (int(r.integers(13, 20)), False)):
        pebble(cv, bx, 41 if big else 43, [NIGHT[0], NIGHT[1], NIGHT[2], NIGHT[4]], big=big)
    up, dn = Cv(T, T), Cv(T, T)
    up.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    dn.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return up, dn


def tiles() -> dict[str, Cv]:
    out = {f"ltop{i}": wall_top(i) for i in range(2)}
    for i in range(3):
        out[f"lface{i}"], out[f"lbase{i}"] = wall_column(i)
    out |= {f"lfloor{i}": floor(i) for i in range(6)} | {f"lextra{i}": extra(i) for i in range(2)}
    out |= {f"lwater{i}": water(i) for i in range(3)}
    out |= shores()
    return out


# ---------------------------------------------------------------- 소품

PAD_R = [LEAF[0], TEAL[0], LEAF[1], TEAL[1], TEAL[2]]
PINK_R = [ROSE[0], ROSE[1], ROSE[2], SKIN[3], GLOW]
PALE_R = [FOXF[1], WATER[3], FOXF[2], WATER[4], FOXF[3]]


def pad(cv: Cv, cx: float, cy: float, rx: float, ry: float, notch: float) -> None:
    """물에 뜬 연잎. notch는 갈라진 쪽의 각도"""
    x, y = mesh(cv.w, cv.h)
    nx, ny = (x - cx) / rx, (y - cy) / ry
    d, a = np.hypot(nx, ny), np.arctan2(ny, nx)
    gap = np.abs((a - notch + np.pi) % (2 * np.pi) - np.pi)
    m = (d <= 1) & ~((gap < 0.30) & (d > 0.2))
    vein = (np.abs(np.sin((a - notch) * 3.5)) < 0.22) & (d > 0.25) & (d < 0.85)
    lev = 2.6 - nx * 0.7 - ny * 0.9 - vein * 1.1 + (d > 0.82) * np.where(ny < 0.2, 1.0, -1.0)
    lay(cv, np.clip(lev, 0, 4), PAD_R, m)


# 왼쪽 꽃잎의 가로 범위(첫 줄, 줄마다 왼쪽 끝과 오른쪽 끝). 오른쪽은 뒤집어 쓴다
PETALS = {
    "back": (1, [(6, 6), (6, 7), (6, 9), (6, 9), (7, 9)]),
    "side": (3, [(2, 2), (2, 4), (3, 6), (3, 7), (4, 8), (5, 8), (6, 9)]),
    "low": (6, [(0, 0), (0, 3), (1, 5), (2, 7), (4, 9)]),
    "front": (0, [(10, 10), (9, 11), (9, 11), (8, 12), (8, 12), (7, 13), (7, 13), (8, 12), (8, 12), (9, 11), (9, 11)]),
}


def bloom(cv: Cv, x: int, y: int, names: tuple[str, ...], ramp: list[str]) -> None:
    """연꽃. 꽃잎을 뒤에서 앞으로 얹고 겹치는 자리에만 짙은 선을 넣는다. ramp는 어두운 색부터"""
    for name in names:
        top, rows = PETALS[name]
        for flip in ((False,) if name == "front" else (False, True)):
            one = Cv(cv.w, cv.h)
            for j, (a, b) in enumerate(rows):
                if flip:
                    a, b = 20 - b, 20 - a
                for i in range(a, b + 1):
                    lev = 1 + min(j, 6) // 2 - (i == b and b > a) + (i == a and b - a > 2 and not flip) - flip
                    one.px(x + i, y + top + j, ramp[max(1, min(4, lev))])
            lay(cv, np.zeros((cv.h, cv.w)), [ramp[0]], alpha(one.copy().outline()) & alpha(cv))
            cv.paste(one, 0, 0)


def lotus(i: int, line: bool = True) -> Cv:
    cv = Cv(28, 20)
    if i == 0:
        pad(cv, 8, 15, 7, 3.4, 2.4)
        pad(cv, 20, 15.5, 6.6, 3, 0.5)
        bloom(cv, 3, 3, ("back", "side", "low", "front"), PINK_R)
    else:
        pad(cv, 14, 15, 12, 3.8, 0.2)
        bloom(cv, 0, 4, ("back", "side", "front"), PALE_R)
        # 봉오리
        cv.line([(23, 15), (23, 9)], TEAL[1])
        cv.grid(21, 2, ["..r..", ".prr.", ".ppr.", "gppr.", "lpprr", "lppr.", ".gg.."], {"r": ROSE[1], "p": ROSE[2], "l": GLOW, "g": SKIN[3]})
    return ink(cv) if line else cv


def coral() -> Cv:
    """바위에 붙은 산호. 가는 가지가 부채처럼 갈라지고 끝마다 밝은 촉수가 맺힌다"""
    cv = Cv(28, 36)
    ramp = [ROSE[0], ROSE[1], ROSE[1], ROSE[2], ROSE[2], SKIN[3]]
    back = [RED[0], RED[0], ROSE[0], ROSE[0], ROSE[0]]
    for pts in ([(13, 28, 2), (9, 20, 1.7), (9.5, 13, 1.5)], [(15, 27, 2), (19, 18, 1.7), (18.5, 11, 1.5)]):
        tube(cv, pts, back, 1401, 0.1)
    limbs = (
        [(14, 30, 2.6), (14, 23, 2.2), (13, 15, 1.9), (13.5, 7, 1.6), (13, 3.6, 1.5)],
        [(14, 27, 2.1), (8.5, 23, 1.8), (5.5, 17, 1.6), (5, 11, 1.4), (5.5, 7.6, 1.4)],
        [(14, 25, 2.1), (19.5, 21, 1.8), (22.5, 15, 1.6), (23, 9, 1.4), (22, 5.6, 1.4)],
        [(7, 20, 1.5), (3.4, 18, 1.4), (2.6, 14.4, 1.4)],
        [(21, 18, 1.5), (25, 17, 1.4), (25.4, 13.4, 1.4)],
        [(13.5, 17, 1.5), (9.6, 13, 1.4), (9.4, 8, 1.4)],
        [(13.5, 13, 1.5), (17.5, 9.6, 1.4), (18, 4.6, 1.4)],
    )
    for k, pts in enumerate(limbs):
        one = Cv(28, 36)
        tube(one, pts, ramp, 1410 + k, 0.1)
        lay(cv, np.zeros((36, 28)), [RED[0]], alpha(one.copy().outline()) & alpha(cv))
        cv.paste(one, 0, 0)
        x, y, _ = pts[-1]
        cv.dots([(round(x), round(y) - 1), (round(x) - 1, round(y) - 1), (round(x) - 1, round(y))], GLOW)
    stone(cv, 9, 31, 7, 5, 1420, WALL_R, facet=5, flat=0.7)
    stone(cv, 19.5, 32, 6, 4, 1421, WALL_R, facet=5, flat=0.7)
    # 바위에 앉은 어린 산호
    cv.dots([(20, 28), (22, 27), (24, 29)], ROSE[2]).dots([(20, 29), (22, 28), (22, 29), (24, 30)], ROSE[1])
    return ink(cv)


def shell() -> Cv:
    cv = Cv(28, 22)
    x, y = mesh(28, 22)
    # 들어 올린 윗껍데기의 안쪽. 부챗살 골과 물결 진 가장자리
    nx, ny = (x - 13.5) / 12.6, (y - 14) / 12.6
    a, d = np.arctan2(-ny, nx), np.hypot(nx, ny)
    fan = np.cos(a * 14)
    m = (d < 0.95 + fan * 0.05) & (ny < 0.1)
    lev = np.interp(d, [0, 0.45, 0.66, 0.80, 0.81, 1], [0.6, 1.4, 2.6, 3.4, 4.2, 5]) - (fan < -0.6) * 1.0 - (nx > 0.5) * 0.7
    lay(cv, np.clip(np.floor(lev), 0, 4), [PURPLE[1], PURPLE[2], PURPLE[3], PURPLE[4], IVORY[3]], m)
    # 아래 껍데기: 가로 나이테와 세로 골
    bx, by = (x - 13.5) / 13, (y - 12.5) / 8.2
    lip = 0.02 + 0.09 * np.cos(bx * 15)
    low = (np.hypot(bx, by) < 1) & (by > lip)
    lev = 3.2 - np.clip(bx, -0.2, 1) * 1.3 - by * 1.1
    groove = np.cos(np.arctan2(1.5 - by, bx) * 26) < -0.45
    lev = np.where(groove & (by > lip + 0.2), lev - 1, lev)
    lay(cv, np.clip(np.floor(lev), 0, 3), IVORY, low)
    lay(cv, x * 0, [IVORY[3]], low & ~np.roll(low, 1, 0))
    lay(cv, x * 0, [PURPLE[1]], np.roll(low & ~np.roll(low, 1, 0), -1, 0) & m)
    # 진주
    cv.oval(8, 5, 11, 10, PURPLE[1]).oval(9, 5, 9, 9, PURPLE[0]).oval(10, 6, 7, 7, IVORY[2]).oval(10, 6, 6, 6, IVORY[3])
    cv.dots([(11, 7), (12, 7), (11, 8)], WHITE).dots([(15, 11), (14, 12), (16, 9), (16, 10)], FOXF[2]).dots([(13, 11), (12, 11)], PURPLE[4])
    return ink(cv)


def wreck() -> Cv:
    cv = Cv(56, 36)
    w = [HAIR[0], DIRT[0], HAIR[2], DIRT[2], DIRT[3], DIRT[4]]
    x, y = mesh(56, 36)
    xs = np.arange(56)
    near = np.interp(xs, [0, 3, 10, 24, 40, 50, 55], [6, 9, 15, 19.5, 20, 17, 15])
    far = np.interp(xs, [0, 3, 10, 24, 40, 50, 55], [6, 7, 9, 12, 13, 13.5, 15])
    keel = np.interp(xs, [0, 3, 8, 14, 24, 40, 49, 53, 55], [6, 14, 24, 31, 34, 34, 30, 22, 15])
    span = (xs >= 2) & (xs <= 53)
    # 배 안쪽
    inner = (y >= far) & (y < near) & span
    lay(cv, 1 + ((xs[None] // 3 + (y // 2)) % 5 == 0), [HAIR[0], HAIR[0], DIRT[0]], inner)
    lay(cv, x * 0, [w[3]], inner & (y < far + 1.2))
    for sx in (17, 30, 43):
        cv.line([(sx, int(far[sx]) + 1), (sx - 4, int(near[sx - 4]))], w[2], 2).line([(sx - 1, int(far[sx]) + 1), (sx - 5, int(near[sx - 5]))], w[3])
    # 널판 네 줄로 된 뱃전
    hull = (y >= near) & (y < keel) & span
    t = (y - near) / np.maximum(keel - near, 1) * 4
    k, f = np.floor(t), t - np.floor(t)
    grain = fbm(x + k * 17, y * 2 + k * 9, 7, 2, 1500, 2)
    lev = 3.3 - k * 0.5 - (x - 28) / 56 * 1.6 + (grain - 0.5) * 2.0
    lev = np.where(f < 0.2, lev + 0.9, np.where(f > 0.8, 0.5, lev))
    lay(cv, clean(np.clip(np.floor(lev), 0, 4)), w, hull)
    # 두툼한 뱃전 테두리
    edge = (y >= near - 1) & (y < near + 1.5) & span
    lay(cv, np.where(y < near, 5, 3), w, edge)
    # 터진 옆구리와 드러난 늑골
    cv.poly([(27, 23), (31, 21), (36, 22), (41, 21), (43, 25), (40, 28), (42, 31), (36, 32), (32, 30), (28, 31), (29, 27)], HAIR[0])
    cv.poly([(28, 24), (31, 22), (36, 23), (41, 22), (42, 25), (39, 28), (41, 31), (36, 31), (32, 29), (29, 30), (30, 27)], INK)
    cv.line([(33, 23), (34, 30)], w[2], 1).line([(32, 23), (33, 29)], w[4]).line([(38, 23), (38, 30)], w[1])
    cv.line([(28, 27), (31, 26)], w[4]).line([(41, 27), (38, 29)], w[3])
    # 못, 이물의 기둥
    for px in (9, 16, 23, 47):
        cv.px(px, int(near[px]) + 4, HAIR[0]).px(px + 1, int(near[px + 1]) + 9, HAIR[0])
    cv.poly([(1, 3), (4, 2), (7, 13), (5, 16)], w[3]).line([(1, 3), (5, 15)], w[5]).line([(4, 2), (7, 13)], w[1])
    # 부러진 노
    cv.line([(47, 17), (41, 3)], w[4], 2).line([(48, 17), (42, 3)], w[1]).poly([(40, 6), (38, 1), (42, 1), (43, 5)], w[3]).line([(38, 1), (40, 5)], w[5])
    # 물이끼와 늘어진 물풀
    n = fbm(x, y, 5, 3, 1510, 2)
    lay(cv, clean((n > 0.62) + (n > 0.72).astype(float)), [TEAL[0], TEAL[0], TEAL[1]], hull & (n + (y - near) / 70 > 0.79))
    for sx, ln in ((12, 9), (14, 6), (21, 7), (45, 8), (47, 11), (49, 6)):
        for j in range(ln):
            cv.px(sx + round(math.sin(j * 0.8 + sx) * 0.7), int(near[sx]) + j - 1, TEAL[2] if j < 2 else TEAL[1])
    return ink(cv)


def pillar(line: bool = True) -> Cv:
    cv = Cv(24, 56)
    x, y = mesh(24, 56)
    st = [NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4], STEEL[3], STEEL[4]]
    wet = [WATER[0], WATER[0], WATER[1], WATER[2], WATER[3], WATER[4]]
    # 비스듬히 부러진 몸돌. 세로 홈으로 나뉜 면마다 한 가지 밝기
    crown = np.interp(np.arange(24), [4, 7, 9, 12, 14, 19], [8, 3, 6, 5, 11, 14]).round()
    shaft = (x >= 5) & (x < 19) & (y >= crown) & (y < 46)
    lev = np.array([3, 4, 4, 1, 3, 3, 3, 1, 2, 2, 2, 0, 1, 1])[np.clip(x.astype(int) - 5, 0, 13)].astype(float)
    n = fbm(x, y, 3, 5, 1600, 2)
    lev = np.where(n > 0.70, np.maximum(lev - 1, 0), lev)
    # 비늘을 새긴 띠 두 줄
    for top in (17, 36):
        ring = (y >= top) & (y < top + 7)
        side = np.interp(x, [5, 9, 14, 18], [4, 3.4, 2, 1])
        row = np.floor((y - top - 1) / 2.5)
        arc = np.hypot((x + row * 2) % 4 - 1.5, (y - top - 1) % 2.5 - 0.2)
        lev = np.where(ring, np.where(arc > 1.7, side - 1.6, side), lev)
        lev = np.where(y == top, side + 1, np.where(y == top + 7, 0, lev))
    lev = np.clip(np.floor(lev), 0, 5)
    lay(cv, lev, st, shaft)
    lay(cv, np.where(x < 13, 5, 3), st, shaft & (y < crown + 1))
    # 물에 잠겼던 자리
    tide = 31 + np.round(np.sin(np.arange(24) * 0.9) * 0.9)
    lay(cv, lev, wet, shaft & (y >= tide))
    lay(cv, np.where(x < 13, 5, 4), wet, shaft & (y == tide))
    cv.line([(13, 12), (11, 15), (13, 19), (12, 23), (14, 27)], INK).line([(12, 13), (12, 14)], STEEL[4])
    # 받침돌 두 단
    def step(x0: int, y0: int, w: int, h: int) -> None:
        cv.rect(x0, y0, w, h, WATER[1]).rect(x0, y0 + 1, w * 2 // 5, h - 1, WATER[2]).rect(x0 + w - 4, y0 + 1, 4, h - 1, WATER[0])
        cv.rect(x0, y0 + h - 1, w, 1, WATER[0]).rect(x0, y0, w, 1, WATER[3]).rect(x0, y0, w // 2, 1, WATER[4])
    step(3, 45, 18, 4)
    step(1, 49, 22, 6)
    # 물이끼와 늘어진 물풀
    m = fbm(x, y, 4, 2.5, 1610, 2)
    lay(cv, clean((m > 0.62).astype(float)), [TEAL[0], TEAL[1]], alpha(cv) & (m > 0.54) & (y > 42))
    for sx, a, ln in ((6, 8, 8), (7, 5, 5), (16, 14, 11), (17, 14, 6), (5, 45, 7), (16, 45, 8)):
        for j in range(ln):
            cv.px(sx + round(math.sin(j * 0.9 + sx) * 0.6), a + j, TEAL[2] if j < ln / 2 else TEAL[1])
    return ink(cv) if line else cv


def bubble(k: int) -> Cv:
    """세 방울이 줄지어 오르며 커진다. 마지막 장 다음이 첫 장과 이어진다"""
    cv = Cv(16, 24)
    for i in range(3):
        t = (i + k / 3) / 3
        cx, cy, r = 7.5 + math.sin(t * 7.5) * 2.8, 20 - t * 15.5, 1.5 + t * 2.8
        x0, y0, d = round(cx - r), round(cy - r), round(r * 2)
        if t > 0.85:
            # 터지는 순간
            for deg in range(0, 360, 45):
                a = math.radians(deg)
                cv.px(round(cx + math.cos(a) * 4), round(cy + math.sin(a) * 3.6), FOXF[2 if deg % 90 else 3])
            continue
        if d <= 3:
            cv.oval(x0, y0, d, d, FOXF[1]).px(x0, y0, FOXF[3])
            continue
        cv.oval(x0, y0, d, d, FOXF[1])
        cv.oval(x0 + 1, y0 + 1, d - 2, d - 2, FOXF[0])
        cv.px(x0 + 1, y0 + 1, FOXF[3]).px(x0 + 2, y0 + 1, FOXF[3]).px(x0 + 1, y0 + 2, FOXF[3]).px(x0 + d - 2, y0 + d - 2, FOXF[2])
    # 물낯에 번지는 잔물결
    cv.rect(6 - k, 22, 4 + k * 2, 1, FOXF[1]).rect(7 - k // 2, 22, 2 + k // 2, 1, FOXF[2])
    return cv


def props() -> dict[str, Cv]:
    out = {"lotus0": lotus(0), "lotus1": lotus(1), "coral0": coral(), "shell0": shell(), "wreck0": wreck(), "pillar0": pillar()}
    return out | {f"bubble{i}": bubble(i) for i in range(3)}


# ---------------------------------------------------------------- 전투 배경

# 먼 곳은 이 한 줄의 색만 써서 물안개 속에 잠긴 듯 보이게 한다
DEEP = [NIGHT[0], WATER[0], WATER[1], WATER[2], FOXF[1], WATER[3], WATER[4], FOXF[3]]
LAKE_Y = 86


def path_dist(pts: list[tuple[float, float, float]]) -> np.ndarray:
    """굵기가 변하는 선까지의 거리를 반지름으로 나눈 값. 1보다 작으면 안쪽"""
    x, y = mesh(BW, BH)
    best = np.full(x.shape, 99.0)
    for (x0, y0, r0), (x1, y1, r1) in zip(pts, pts[1:]):
        vx, vy = x1 - x0, y1 - y0
        t = np.clip(((x - x0) * vx + (y - y0) * vy) / max(vx * vx + vy * vy, 1e-6), 0, 1)
        best = np.minimum(best, np.hypot(x - x0 - vx * t, y - y0 - vy * t) / (r0 + (r1 - r0) * t))
    return best


def smooth(pts: list[tuple[float, float, float]], n: int = 8) -> list[tuple[float, float, float]]:
    """점들을 지나는 부드러운 곡선"""
    p = np.array([pts[0], *pts, pts[-1]], float)
    out = []
    for i in range(1, len(p) - 2):
        for t in np.arange(n) / n:
            out.append(tuple(0.5 * (2 * p[i] + (p[i + 1] - p[i - 1]) * t + (2 * p[i - 1] - 5 * p[i] + 4 * p[i + 1] - p[i + 2]) * t**2
                                    + (3 * p[i] - p[i - 1] - 3 * p[i + 1] + p[i + 2]) * t**3)))
    return [*out, tuple(pts[-1])]


def ring_arc(cx: float, cy: float, rx: float, ry: float, r: float, a0: float, a1: float) -> list[tuple[float, float, float]]:
    """누운 고리의 일부. 각도는 도, 0은 오른쪽, 90은 보는 사람 쪽"""
    return [(cx + math.cos(a) * rx, cy + math.sin(a) * ry, r) for a in np.radians(np.linspace(a0, a1, 14))]


def far_scene() -> np.ndarray:
    """빛이 드는 천장 구멍, 빛줄기, 먼 기둥, 똬리 튼 그림자를 단계 값으로 쌓는다"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 34, 9, 2000, 2) - 0.5
    d = np.hypot((x - 240) / 1.75, y + 6)
    lev = np.interp(d, [0, 20, 36, 54, 76, 104, 140], [7.4, 6.5, 5.5, 4.5, 3.4, 2.4, 1.3]) + n * 0.7
    # 먼 돌기둥. 천장과 바닥에서 자라 만난 모양. 빛을 받는 안쪽 모서리만 한 단계 밝다
    for k, (cx, w, top) in enumerate(((146, 13, 0), (180, 7, 48), (338, 13, 0))):
        waist = np.clip(np.abs(y - 46) / 46, 0, 1) ** 1.6 if top == 0 else np.clip((y - top) / 46, 0, 1) ** 1.3
        half = w * (0.35 + 0.95 * waist) + (fbm(x * 0, y, 9, 5, 2010 + k, 2) - 0.5) * 5
        q = (x - cx - (fbm(x * 0, y, 9, 16, 2020 + k, 1) - 0.5) * 9) * (1 if cx < 240 else -1)
        rock = (np.abs(q) < half) & (y > top + np.abs(q) * 0.8)
        lev = np.where(rock, np.clip(lev - 1.5, 1.1, 2.9), lev)
        lev = np.where(rock & (q > half - 2.5), lev + 1, lev)
    # 빛줄기: 위는 좁고 아래로 벌어지며 물낯에 닿을수록 옅어진다
    for x0, w0, x1, w1, amp in ((224, 7, 166, 17, 1.0), (236, 5, 216, 11, 0.9), (252, 6, 276, 14, 0.9), (260, 5, 328, 14, 1.0)):
        t = y / 92
        lev = np.where(np.abs(x - (x0 + (x1 - x0) * t)) < w0 + (w1 - w0) * t, lev + amp * (1.15 - t * 0.5), lev)
    # 똬리: 뒤에서 앞으로 포갠 고리 두 단과 치켜든 목, 물 위로 나온 꼬리
    def body(lev: np.ndarray, part: list[tuple[float, float, float]], span: float = 1e9) -> np.ndarray:
        """몸통 한 도막. 등에는 빛이, 그 아래에는 비늘결이 걸린다. span은 앞도막의 끝을 뒤 몸통에 녹이는 폭"""
        q = path_dist(part)
        mid = np.abs(x - 248) < span
        inside = q < 1
        lev = np.where((q < 1.3) & ~inside & mid & (lev < 2.4), 0.4, lev)
        lev = np.where(inside, 1.15, lev)
        lev = np.where(inside & mid & ~np.roll(inside, 1, 0), 4.2, lev)
        lev = np.where(inside & mid & np.roll(inside, 1, 0) & ~np.roll(inside, 2, 0), 2.2, lev)
        return np.where(inside & mid & np.roll(inside, 4, 0) & ~np.roll(inside, 6, 0) & (x % 5 < 2), 2.2, lev)

    lev = body(lev, smooth([(304, 96, 5.6), (313, 86, 5), (315, 75, 4), (309, 66, 3), (311, 57, 2), (317, 52, 0.9)]))
    lev = body(lev, ring_arc(246, 82, 48, 9, 7, 0, 360))
    lev = body(lev, ring_arc(246, 82, 48, 9, 7.6, 8, 172), 44)
    lev = body(lev, ring_arc(251, 70, 29, 6.5, 5.6, 0, 360))
    lev = body(lev, smooth([(262, 72, 6.6), (277, 66, 6.8), (283, 56, 6.6), (275, 46, 6.2), (260, 40, 5.8), (248, 36, 5.4), (239, 30, 5)]))
    lev = body(lev, ring_arc(251, 70, 29, 6.5, 6, 8, 172), 25)
    im = Cv(BW, BH)
    im.poly([(246, 31), (244, 25), (237, 22), (229, 24), (222, 29), (213, 32), (211, 35), (214, 37), (222, 37), (229, 40), (240, 40), (247, 36)], INK)
    # 돋다 만 뿔, 볏, 긴 수염, 벌어진 턱
    im.poly([(238, 23), (246, 13), (243, 24)], INK).poly([(243, 26), (254, 18), (247, 29)], INK).poly([(247, 31), (257, 28), (249, 36)], INK)
    im.poly([(231, 39), (218, 42), (216, 41), (226, 38)], INK)
    im.line([(213, 34), (206, 38), (204, 46), (199, 51)], INK).line([(217, 36), (211, 43), (212, 51), (209, 56)], INK)
    head = alpha(im)
    lev = np.where(head, 1.15, lev)
    lev = np.where(head & ~np.roll(head, 1, 0) & (y < 34) & (x > 214), 4.2, lev)
    lev[29:31, 224:226] = 7
    return lev


def lake(far: np.ndarray) -> np.ndarray:
    """먼 물낯. 위 풍경을 뒤집어 흔들고 잔물결을 얹는다. 가까울수록 물결이 길고 굵다"""
    x, y = mesh(BW, BH)
    k = np.maximum(y - LAKE_Y, 0)
    d = np.maximum(y - 74, 1)
    u, v = (x - 240) / d * 60, 2600 / d
    sway = np.round((fbm(u, v, 9, 1.6, 2100, 2) - 0.5) * (4 + k * 0.6)).astype(int)
    src = far[np.clip(LAKE_Y - 1 - k * 2.2, 0, BH - 1).astype(int), np.clip(x.astype(int) + sway, 0, BW - 1)]
    glint = fbm(u, v, 17, 1.7, 2101, 2)
    return np.clip(src * 0.75, 1.2, 9) + (glint > 0.66) * 1.0 + (glint > 0.76) * 1.0 - (glint < 0.34) * 0.7


def ground(cv: Cv) -> None:
    """물에 씻긴 바위 바닥. 판 하나는 한 가지 색조만 쓰고, 가운데는 틈과 명암을 줄인다"""
    x, _ = mesh(BW, BH)
    u, v, y = ground_uv()
    r = rng(2300)
    j = [(r.random((40, 40)) - 0.5) * 0.8 for _ in range(2)]
    wu = u + (fbm(u, v, 16, 8, 2301, 2) - 0.5) * 16
    ci, cj, f1, f2, dx, dy = worley(wu / 46 + 20, v / 17, *j)
    n = fbm(u, v, 24, 7, 2302, 3)
    calm = np.clip(1.25 - ((x - 240) / 190) ** 2 - ((y - 170) / 60) ** 2, 0, 1)
    glow = glow_at([(240, 108, 190, 0.75)])
    tone = (r.random((40, 40))[cj, ci] - 0.5) * (1.2 - calm * 0.8)
    lev = 2.25 + tone + (n - 0.5) * (2.3 - calm * 0.9) + glow
    lev = np.where(f2 - f1 < 0.035 + 0.025 * (1 - calm), lev - 1.2 + calm * 0.3, lev)
    lev = clean(np.clip(np.floor(lev), 0, 4), 3)
    where = y >= HORIZON
    lay(cv, lev, [NIGHT[0], NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4]], where)
    # 이끼 물이 밴 판. 판 전체의 평균 자리로 골라 색 경계가 판을 가르지 않는다
    cell = cj * 40 + ci
    seat = np.bincount(cell[where], calm[where], 1600) / np.maximum(np.bincount(cell[where], minlength=1600), 1)
    pick = (rng(2303).random(1600) > 0.45 + seat * 0.6)[cell]
    lay(cv, lev, [NIGHT[0], WATER[0], WATER[1], WATER[1], WATER[2]], where & pick)
    # 고인 물. 하늘빛이 얇게 비친다
    for px, py, rx in ((62, 188, 30), (424, 178, 26), (118, 233, 24), (386, 234, 30), (300, 118, 18), (176, 121, 16)):
        ry = rx * (py - 60) / 700
        d = np.hypot((x - px) / rx, (y - py) / ry) + (fbm(x, y * 3, 9, 8, 2310, 2) - 0.5) * 0.7
        lay(cv, x * 0, [NIGHT[0]], (d < 1.12) & (y < py + ry * 0.4))
        lay(cv, x * 0, [NIGHT[3]], (d < 1.14) & (y >= py + ry * 0.4))
        lay(cv, clean((d < 0.62) + 0.0, 2), [WATER[1], WATER[2]], d < 1)
        lay(cv, x * 0, [WATER[3]], (d < 0.5) & (y == py - 1) & (np.abs(x - px + 4) < rx * 0.3))
    # 물기 어린 돌에 미끄러진 빛
    streak = fbm(x, y * 6, 13, 7, 2311, 2)
    lay(cv, x * 0, [WATER[2]], where & (streak > 0.69 + (y - 104) / 300) & (glow > 0.36) & (lev >= 2) & (y > 104))
    for _ in range(40):
        px, py = int(r.integers(0, BW)), int(r.integers(112, BH - 21))
        s = (py - 46) / 45
        if calm[py, px] > 0.4 or r.random() < 0.25:
            continue
        one = Cv(40, 30)
        stone(one, 18, 14, 2.5 + s * 2.2, 2 + s * 1.5, int(r.integers(9999)), WALL_R, facet=5 + s * 1.6, bias=-0.35, flat=0.7)
        cv.oval(px + 18 - round(2.5 + s * 2), py + 14, round(6 + s * 4.4), max(2, round(s * 1.6)), NIGHT[0])
        paste_in(cv, one, px, py)


def dim(cv: Cv) -> Cv:
    """멀리 있는 물건을 물빛에 잠기게 한 단계 어둡게 바꾼다"""
    m = {STEEL[4]: STEEL[3], STEEL[3]: NIGHT[4], NIGHT[4]: NIGHT[3], NIGHT[3]: NIGHT[2], NIGHT[2]: NIGHT[1], NIGHT[1]: NIGHT[0],
         WATER[4]: WATER[3], WATER[3]: WATER[2], WATER[2]: WATER[1], WATER[1]: WATER[0], TEAL[2]: TEAL[1], TEAL[1]: TEAL[0],
         HAIR[2]: HAIR[1], DIRT[2]: HAIR[2], DIRT[3]: DIRT[2], DIRT[4]: DIRT[3], DIRT[0]: HAIR[0], INK: NIGHT[0]}
    return cv.recolor(m)


def sink(cv: Cv, one: Cv, x: int, y: int, cut: int, wet: np.ndarray) -> None:
    """아래 cut줄을 물에 담그고 물낯에 흔들리는 그림자를 비춘다. y는 물낯의 높이"""
    h = one.h - cut
    keep = cv.copy()
    flipped = dim(dim(one)).im.crop((0, 0, one.w, h)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    for k in range(min(22, h)):
        if k % 5 != 4:
            row = Cv(one.w + 4, 1).paste(flipped.crop((0, k, one.w, k + 1)), 2 + (0, 1, 0, -1)[k // 2 % 4], 0)
            paste_in(cv, row, x - 2, y + k)
    lay(cv, np.zeros((BH, BW)), [NIGHT[0]], ~wet)
    cv.paste(Image.fromarray(np.where(wet[:, :, None], 0, np.array(keep.im)).astype(np.uint8), "RGBA"), 0, 0)
    paste_in(cv, Cv(one.w, h).paste(one.im.crop((0, 0, one.w, h)), 0, 0), x, y - h)
    a = np.nonzero(alpha(one)[h - 1])[0]
    if len(a):
        for i in range(x + int(a[0]) - 3, x + int(a[-1]) + 4):
            k = (i + y) % 15
            if k < 12:
                cv.px(i, y, WATER[4 if 3 < k < 8 else 3])


def bg() -> Cv:
    cv = Cv(BW, BH)
    x, y = mesh(BW, BH)
    far = far_scene()
    lay(cv, clean(np.clip(np.floor(far), 0, 7), 1), DEEP)
    # 양옆 암벽과 천장. 가운데는 큰 굴처럼 틔운다
    wob = (fbm(x, y, 16, 13, 2200, 3) - 0.5) * 34
    r1 = np.hypot((x - 240 + wob) / 132, (y - 74 + wob * 0.4) / 72)
    hole = np.abs(x - 241 + wob * 0.3) < 30 - y * 0.2
    m = (r1 > 1) & (y < 104) & ~(hole & (y < 40))
    # 가운데 천장은 빛줄기마다 하나씩 갈라져 있다. 틈은 위로 갈수록 좁아지다 막힌다
    lid = (y < 15 + (fbm(x, x * 0, 5, 9, 2205, 2) - 0.5) * 11 - np.clip(np.abs(x - 243) - 26, 0, 99) * 0.3) & (np.abs(x - 243) < 62)
    for cx, to, half, top in ((224, 166, 6, 6), (236, 216, 4, 4), (251, 276, 6, 3), (263, 328, 5, 5)):
        lid &= ~((np.abs(x - cx - (to - cx) * y / 92) < half * np.clip((y - top) / 9, 0, 1.4) ** 0.7) & (y >= top))
    m |= lid
    glow = glow_at([(240, 40, 190, 2.4)])
    crag(cv, m, [NIGHT[0], NIGHT[1], WATER[1], NIGHT[3], WATER[3], WATER[4]], 2210, 25, 32, -2.0 + glow - np.clip((24 - y) / 40, 0, 1))
    def teeth(to: Cv) -> None:
        hang = rng(2220)
        for k in range(36):
            cx = k * 13.6 + hang.uniform(-5, 5)
            if 205 < cx < 277:
                continue
            ln = hang.uniform(10, 34) * (0.7 if 150 < cx < 330 else 1)
            lit = 130 < cx < 350
            spike(to, cx, -6, int(ln), hang.uniform(4, 8), 2230 + k, [NIGHT[0], NIGHT[0], NIGHT[1], WATER[1], NIGHT[3] if lit else NIGHT[2], WATER[3] if lit else NIGHT[3]], down=True)
    steps = {NIGHT[1]: NIGHT[0], NIGHT[2]: NIGHT[1], NIGHT[3]: NIGHT[2], WATER[0]: NIGHT[0], WATER[1]: NIGHT[1], WATER[2]: WATER[1], WATER[3]: NIGHT[3], WATER[4]: WATER[3]}
    vault(cv, [NIGHT[0], NIGHT[0], NIGHT[1], NIGHT[2], WATER[1]], steps, 2260, teeth, m)
    ground(cv)
    # 못가: 가운데는 뒤로 물러나고 양옆은 앞으로 파고든다
    side = np.clip((np.abs(x - 240) - 105) / 90, 0, 1)
    bank = 103 + side**1.4 * 40 + (fbm(x, x * 0, 15, 9, 2400, 3) - 0.5) * 12
    line = LAKE_Y + 5 + np.round((fbm(x, x * 0, 11, 9, 2402, 2) - 0.5) * 7)
    wet = (y < bank) & (y >= np.where(m, line, LAKE_Y))
    lay(cv, clean(np.clip(np.floor(lake(far)), 1, 6), 1), DEEP, wet)
    lay(cv, x * 0, [WATER[0]], wet & m & (y < line + 3))
    lay(cv, x * 0, [WATER[2]], wet & m & (y < line + 1) & (fbm(x, y, 7, 9, 2403, 1) > 0.45))
    lay(cv, x * 0, [NIGHT[0]], (y >= bank) & (y < bank + 1.5))
    foam = fbm(x, y, 9, 9, 2401, 1)
    lay(cv, x * 0, [WATER[3]], wet & (y >= bank - 1.2) & (foam > 0.36))
    lay(cv, x * 0, [WATER[2]], wet & (y >= bank - 4) & (y < bank - 2.6) & (foam > 0.52))
    # 물에 잠긴 옛 기둥과 나룻배, 연꽃
    sink(cv, dim(dim(pillar(line=False))), 104, 95, 25, wet)
    sink(cv, dim(pillar(line=False)), 34, 107, 25, wet)
    sink(cv, dim(dim(pillar(line=False))).flip(), 374, 95, 27, wet)
    sink(cv, dim(wreck()), 404, 113, 9, wet)
    for k, px, py, f in ((0, 66, 121, False), (1, 0, 128, False), (1, 452, 129, True), (0, 390, 124, True), (1, 82, 107, True)):
        one = lotus(k, line=False)
        paste_in(cv, one.flip() if f else one, px, py - 16)
    # 암벽에 돋은 빛버섯
    for px, py in ((22, 58), (27, 62), (18, 65), (60, 38), (64, 42), (86, 74), (418, 52), (423, 56), (414, 59), (452, 34), (457, 37), (396, 80)):
        cv.line([(px - 1, py), (px + 1, py)], FOXF[1]).px(px, py - 1, FOXF[2]).px(px, py + 1, WATER[2])
    # 빛줄기 속에 떠다니는 티끌
    r = rng(2500)
    for _ in range(26):
        px = int(r.integers(165, 318))
        py = int(r.integers(12, 82))
        if far[py, px] > 2.6:
            cv.px(px, py, FOXF[3])
    return cv


# ---------------------------------------------------------------- 예시 화면과 검사

PLAN = ["####################", "####################", "#####..........#####", "####............####", "##..............####", "#.....~~~.........##",
        "#....~~~~~...##....#", "#....~~~~....##....#", "#.....~~..........##", "##..............####", "###...........~~####", "####.........~~~~###", "####################", "####################"]


def demo(ts: dict[str, Cv], ps: dict[str, Cv]) -> Cv:
    """FieldScene.paintMap과 같은 순서로 깐 예시 지도"""
    ch, cw = len(PLAN), len(PLAN[0])
    cv = Cv(cw * T, ch * T)
    r = rng(2900)
    at = lambda i, j: PLAN[j][i] if 0 <= i < cw and 0 <= j < ch else "#"
    solid = lambda i, j: at(i, j) == "#"
    for j in range(ch):
        for i in range(cw):
            if solid(i, j):
                name = f"lbase{r.integers(3)}" if not solid(i, j + 1) else f"lface{r.integers(3)}" if not solid(i, j + 2) else f"ltop{r.integers(2)}"
            elif at(i, j) == "~":
                name = water_name(lambda a, b: at(i + a, j + b) == "~", int(r.integers(3)))
            else:
                name = f"lextra{r.integers(2)}" if r.random() < 0.07 else f"lfloor{r.integers(6)}"
            cv.paste(ts[name], i * T, j * T)
            if not solid(i, j):
                a = np.array(cv.im)
                for on, box in ((solid(i, j - 1), (0, 0, T, 5)), (solid(i - 1, j), (0, 0, 2, T))):
                    if on:
                        ys, xs = slice(j * T + box[1], j * T + box[3]), slice(i * T + box[0], i * T + box[2])
                        a[ys, xs, :3] = (a[ys, xs, :3] * 0.68 + np.array([24, 16, 16]) * 0.32).astype(np.uint8)
                cv.paste(Image.fromarray(a, "RGBA"), 0, 0)
    field = Image.open(OUT / "heroes_field.png").convert("RGBA")
    who = lambda col, row: field.crop((col * 48, row * 48, col * 48 + 48, row * 48 + 48))
    old = {"chest0": chest(False), "shrinenight0": shrine(night=True)}
    put = [("pillar0", 130, 94), ("pillar0", 350, 94), ("coral0", 60, 140), ("shell0", 390, 130), ("wreck0", 330, 218), ("lotus0", 160, 160),
           ("lotus1", 192, 186), ("bubble0", 212, 150), ("bubble1", 148, 200), ("bubble2", 372, 262), ("coral0", 250, 278), ("shell0", 90, 240),
           ("lotus0", 360, 280), ("chest0", 300, 120), ("shrinenight0", 410, 218)]
    items = [((ps | old)[n].im, px, py) for n, px, py in put]
    items = [(im, px - im.width // 2, py - im.height, py) for im, px, py in items]
    items += [(who(0, k * 3), hx - 24, hy - 45, hy) for k, (hx, hy) in enumerate(((228, 116), (252, 140), (276, 190), (110, 200)))]
    for im, px, py, _ in sorted(items, key=lambda q: q[3]):
        cv.paste(im, px, py)
    return cv


def battle(back: Cv) -> Cv:
    cv = back.copy()
    heroes, mobs = Image.open(OUT / "heroes_battle.png").convert("RGBA"), Image.open(OUT / "mobs.png").convert("RGBA")
    units = [(heroes.crop((0, k * 64, 64, k * 64 + 64)), hx - 32, hy - 61, hy) for k, (hx, hy) in enumerate(((198, 176), (196, 226), (132, 128), (128, 216)))]
    units += [(mobs.crop((0, k * 48, 48, k * 48 + 48)), hx - 24, hy - 45, hy) for k, hx, hy in ((4, 282, 180), (2, 284, 226), (3, 348, 130), (1, 350, 216))]
    for im, px, py, _ in sorted(units, key=lambda q: q[3]):
        cv.paste(im, px, py)
    return cv


def main() -> None:
    ts, ps, back = tiles(), props(), bg()
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(atlas(ts, width=264)[0], out / "tiles.png", 4, bg="#ffffff")
        preview(atlas(ps, width=160)[0], out / "props.png", 6)
        preview(back.im, out / "bg.png", 3)
        preview(battle(back).im, out / "battle.png", 3)
        preview(demo(ts, ps).im, out / "map.png", 3)
    want = {f"l{k}{i}" for k, n in (("top", 2), ("face", 3), ("base", 3), ("floor", 6), ("extra", 2), ("water", 3)) for i in range(n)}
    if want - set(ts):
        raise ValueError(f"빠진 타일 {want - set(ts)}")
    for n, c in ts.items():
        if not alpha(c).all() or (c.w, c.h) != (T, T):
            raise ValueError(f"타일 {n}: 빈 픽셀 또는 크기 오류")
    sizes = {"lotus0": (28, 20), "lotus1": (28, 20), "coral0": (28, 36), "shell0": (28, 22), "wreck0": (56, 36), "pillar0": (24, 56),
             "bubble0": (16, 24), "bubble1": (16, 24), "bubble2": (16, 24)}
    if {n: (c.w, c.h) for n, c in ps.items()} != sizes:
        raise ValueError("소품 이름 또는 크기가 규격과 다름")
    for n, c in ps.items():
        ys = np.nonzero(alpha(c).any(1))[0]
        if len(ys) == 0 or c.h - 1 - ys[-1] > 2:
            raise ValueError(f"소품 {n}: 비었거나 아래 여백이 2px 초과")
        if clipped(c):
            raise ValueError(f"소품 {n}: 캔버스 끝에서 잘림")
    if not alpha(back).all() or (back.w, back.h) != (BW, BH):
        raise ValueError("bg_lake: 빈 픽셀 또는 크기 오류")
    flat_top(back, "bg_lake")
    tim, tpos = atlas(ts, width=264, pad=1)
    pim, ppos = atlas(ps, width=160, pad=1)
    for im, n in ((tim, "tiles_lake"), (pim, "props_lake"), (back.im, "bg_lake")):
        check(im, n)
    save(tim, "tiles_lake.png", tpos)
    save(pim, "props_lake.png", ppos)
    save(back.im, "bg_lake.png")


if __name__ == "__main__":
    main()
