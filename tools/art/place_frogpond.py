"""개구리 웅덩이(frogpond)의 타일, 소품, 전투 배경을 그린다.

실행: python3 tools/art/place_frogpond.py [미리보기 폴더]
- 출력: public/assets/의 tiles_frogpond·props_frogpond(png)와 bg_frogpond.png, sheets/의 표 두 개
- 미리보기 폴더를 주면 확대 그림, 예시 지도, 예시 전투를 그곳에 저장
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Callable

import numpy as np
from PIL import Image

from pix import INK, OUT, PAL, SHEETS, Cv, atlas, preview, rgba, save
from world import (BH, BW, T, alpha, blade, check, clean, clipped, fbm, flat_top, foliage, ground_uv, ink, lay, mesh, paste_in, pebble,
                   rim, rng, rock_field, rock_levels, spots, stone, tile_noise, tube)

LEAF, TEAL, WATER = PAL["leaf"], PAL["teal"], PAL["water"]
ROCK, STEEL, IVORY, HAIR, DIRT = PAL["rock"], PAL["steel"], PAL["ivory"], PAL["hair"], PAL["dirt"]
PAPER, BRASS, RED, ROSE, FOX = PAL["paper"], PAL["brass"], PAL["red"], PAL["rose"], PAL["fox"]
LACQ, FIRE, SKIN = PAL["lacquer"], PAL["fire"], PAL["skin"]
GLOW, WHITE = PAL["glow"][0], PAL["mono"][2]

# 어두운 색에서 밝은 색 순서
# 두 번째 단계는 물기가 밴 자리. 바로 위 초록과 밝기가 같고 색조만 달라 바닥이 어지럽지 않다
MOSS = [LEAF[1], TEAL[1], LEAF[2], LEAF[3], LEAF[4]]
POND = [TEAL[1], WATER[2], WATER[3], WATER[4]]
BOULDER = [ROCK[0], STEEL[0], STEEL[1], IVORY[0], ROCK[4], IVORY[1]]
STONE = [ROCK[1], ROCK[2], IVORY[0], ROCK[4], IVORY[1], IVORY[2]]
MOSS_ON = [LEAF[0], LEAF[1], LEAF[2], LEAF[3], LEAF[4]]
PAD_R = [LEAF[1], LEAF[2], LEAF[3], LEAF[4], PAL["heal"][2]]
STRAW = [DIRT[2], PAPER[0], PAPER[1], PAPER[2], PAPER[3]]


# ---------------------------------------------------------------- 함께 쓰는 붓

def over(cv: Cv, one: Cv, line: str = INK) -> None:
    """앞 물건을 얹으며 뒤 물건과 겹치는 자리에만 선을 넣는다"""
    lay(cv, np.zeros((cv.h, cv.w)), [line], alpha(one.copy().outline(line)) & alpha(cv))
    cv.paste(one, 0, 0)


def dome(cv: Cv, cx: float, cy: float, rx: float, ry: float, ramp: list[str], bias: float = 0.0, seed: int = 0, rough: float = 0.0) -> np.ndarray:
    """왼쪽 위에서 빛을 받는 둥근 덩이"""
    x, y = mesh(cv.w, cv.h)
    nx, ny = (x - cx) / rx, (y - cy) / ry
    d = np.hypot(nx, ny)
    nz = np.sqrt(np.clip(1 - d * d, 0, 1))
    v = 0.46 - nx * 0.30 - ny * 0.40 + nz * 0.16 + bias
    if rough:
        v = v + (fbm(x, y, 3, 3, seed, 2) - 0.5) * rough
    m = d <= 1
    lay(cv, clean(np.clip(np.floor(v * len(ramp)), 0, len(ramp) - 1)), ramp, m)
    return m


def frond(cv: Cv, x: float, y: float, reach: float, rise: float, cols: tuple[str, str, str], leafy: float = 3.4) -> None:
    """고사리 한 잎. 활처럼 휜 잎줄기 양쪽으로 갈수록 짧아지는 작은 잎이 돋는다. cols는 어두운 색부터"""
    n = max(6, round(math.hypot(reach, rise) * 1.1))
    pts = [(x + reach * t, y - rise * math.sin(t * 2.2)) for t in np.linspace(0, 1, n)]
    way = 1 if reach >= 0 else -1
    for k, (px, py) in enumerate(pts):
        t = k / (n - 1)
        if k % (2 if leafy < 4 else 3) == 0 and t > 0.10:
            ln = leafy * (1 - t) ** 0.7 + 0.8
            (x0, y0), (x1, y1) = pts[max(k - 1, 0)], pts[min(k + 1, n - 1)]
            a = math.atan2(y1 - y0, x1 - x0)
            for side, c in ((way, cols[0]), (-way, cols[2])):
                q = a + side * 1.05
                cv.line([(round(px), round(py)), (round(px + math.cos(q) * ln), round(py + math.sin(q) * ln))], c)
    for px, py in pts:
        cv.px(round(px), round(py), cols[1])


# ---------------------------------------------------------------- 타일

# 물기가 밴 잔 얼룩
DAMP = [["..ttt.", "ttttt.", "..tt.."], [".tttt", "ttt.."], ["ttt.", ".ttt"], ["..tt", "ttt."], [".ttttt", "tttt..", ".tt..."]]


def floor(var: int) -> Cv:
    """물기 어린 이끼. 밝기가 비슷한 초록을 섞고, 방석처럼 도톰한 이끼 봉오리를 안쪽에만 찍는다"""
    cv = Cv(T, T)
    x, y = mesh(T, T)
    lay(cv, x * 0, [MOSS[2]])
    # 물기는 잔 얼룩으로 고르게 흩는다. 칸 끝을 넘는 것은 모든 칸이 같아 격자가 드러나지 않는다
    edge = [(20, 4, 1), (22, 14, 3), (4, 23, 0), (14, 22, 2)]
    inner = [(x, y, k) for k, (x, y) in enumerate(spots(3011 + var, 9, 2, T - 6, 4.8))]
    for x, y, k in edge + inner:
        for ox, oy in ((0, 0), (-T, 0), (0, -T), (-T, -T)):
            cv.grid(x + ox, y + oy, [row[::-1] if k % 2 else row for row in DAMP[k % len(DAMP)]], {"t": MOSS[1]})
    for i, (x, y) in enumerate(spots(3100 + var, (5, 6, 4, 5, 7, 4)[var % 6], 0, T - 4, 5.6)):
        if i == 0:
            cv.grid(x, y, [".lll.", "lmmmm", ".mmmd", "..dd."], {"l": MOSS[3], "m": MOSS[2], "d": MOSS[0]})
        elif i % 3 == 1:
            cv.grid(x, y, ["l..l", ".ll.", ".dd."], {"l": MOSS[3], "d": MOSS[0]})
        elif i % 3 == 2:
            cv.grid(x, y, [".ll", "ll.", "d.."], {"l": MOSS[3], "d": MOSS[0]})
        else:
            cv.grid(x, y, ["ll..", ".dd."], {"l": MOSS[3], "d": MOSS[0]})
    # 이슬
    x, y = spots(3150 + var, 1, 3, T - 5, 1)[0]
    if var % 2 == 0:
        cv.px(x, y, TEAL[2]).px(x + 1, y, TEAL[3])
    return cv


def extra(var: int) -> Cv:
    cv = floor((7, 10)[var])
    if var == 0:
        # 물 고인 개구리 발자국 둘: 끝이 둥근 긴 발가락 셋이 벌어지고 발바닥에 물이 고였다
        foot = ["....###....", "##..###..##", "###..#..###", ".##..#..##.", "..##.#.##..", "..#######..", "...#####...", "...#####...", "....###...."]
        for ox, oy in ((1, 13), (11, 2)):
            cv.grid(ox + 1, oy + 1, foot, {"#": MOSS[3]}).grid(ox, oy - 1, foot, {"#": LEAF[0]}).grid(ox, oy, foot, {"#": WATER[2]})
            cv.rect(ox + 4, oy + 6, 3, 1, WATER[3]).px(ox + 4, oy + 6, WATER[4])
        return cv
    for x, y, s in ((5, 9, 2), (12, 6, 1), (15, 13, 2), (10, 16, 1)):
        cv.rect(x, y + 4, 6 if s == 2 else 4, 1, LEAF[0])
        if s == 2:
            cv.rect(x + 2, y + 2, 2, 3, IVORY[2]).px(x + 2, y + 2, IVORY[1]).px(x + 3, y + 2, IVORY[1])
            cv.grid(x, y - 1, ["..ll..", ".lwmm.", "lmmmwd", "dddddd"], {"l": FOX[3], "m": FOX[2], "d": FOX[1], "w": IVORY[3]})
        else:
            cv.rect(x + 1, y + 3, 1, 2, IVORY[2]).grid(x, y + 1, [".l.", "lmd"], {"l": FOX[3], "m": FOX[2], "d": FOX[1]})
    return cv


# 물결 한 줄. h 밝은 등, g 반짝임, k 그 아래 그늘
WAVES = [["..hhh...", "hhkkkhh."], ["hhh....", "kkkhh.."], [".hhgh..", "hkkkkh."], ["...hhhh", ".hhkkkk"], ["hhh", ".kk"], ["hggh", ".kk."]]


def water(frame: int) -> Cv:
    """맑은 못물. 좌우 끝을 넘는 물결 두 줄은 세 장이 같아 섞어 깔아도, 차례로 넘겨도 이어진다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, POND[1])
    # 물속에 비치는 물풀 그늘. 안쪽에만 둔다
    n = tile_noise(3, 3111, 0)
    lay(cv, n * 0, [POND[0]], clean(((n > 0.62) & (rim() > 0.9)).astype(float), 2) > 0)
    ink_of = {"h": POND[2], "g": POND[3], "k": POND[0]}
    r = rng(3120)
    rows = [(4, 20, 0, 0), (16, 19, 3, 0)] + [(y, x, k, 1) for y, x, k in ((1, 6, 1), (9, 3, 2), (9, 14, 4), (13, 8, 0), (19, 4, 5), (20, 11, 1))]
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
    r, t = rng(3200, sides, nooks), np.arange(T) / e * np.pi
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
    cv = water((sides + nooks) % 3)
    base = np.array(cv.im)
    dark = (base == np.array(rgba(POND[0]))).all(2)
    calm = dark | (base == np.array(rgba(POND[1]))).all(2)
    # 물가는 얕아 바닥의 이끼가 비친다
    lay(cv, x * 0, [TEAL[2]], (depth < 7.5) & calm)
    lay(cv, x * 0, [POND[2]], (depth >= 7.5) & (depth < 9) & calm & ((x + y * 2) % 5 < 3))
    # 위쪽 물가는 둑의 앞면이 보인다
    face = np.zeros((T, T), bool)
    for k in range(1, 5):
        face[k:] |= land[:-k]
    face &= ~land & (depth < 9)
    foot = np.zeros((T, T), bool)
    foot[1:] = face[:-1]
    foot &= ~land & ~face
    line = ((depth < 5.2) & ~land) | foot
    lay(cv, x * 0, [TEAL[3]], line)
    lay(cv, x * 0, [WATER[4]], line & ((x * 5 + y * 3) % 17 < 5) & (rim(reach=3) > 0.6))
    lay(cv, clean((depth < 5) + 0.0), [HAIR[1], DIRT[0]], face)
    soil = np.array(floor(0).im)
    cv.paste(Image.fromarray(np.where(land[:, :, None], soil, 0).astype(np.uint8), "RGBA"), 0, 0)
    lip = land & ~np.roll(land, -1, 0) & (y < e)
    lay(cv, x * 0, [LEAF[1]], land & (depth >= 3))
    # 둑 끝에 늘어진 풀. 잎 길이를 번갈아 달리해 자로 그은 선이 되지 않게 한다
    ys, xs = np.nonzero(lip)
    for j, i in zip(ys, xs):
        k = (i * 7 + j * 3) % 5
        cv.px(i, j, LEAF[3] if k < 3 else LEAF[4])
        if k in (0, 3) and 0 < i < e:
            cv.px(i, j + 1, LEAF[2]).px(i, j - 1, LEAF[3])
            if k == 0:
                cv.px(i, j + 2, LEAF[1])
    # 옆과 아래 물가에 돋은 풀 끝
    side = land & ~lip & (depth >= 3)
    ys, xs = np.nonzero(side)
    for j, i in zip(ys, xs):
        if (i * 5 + j * 7) % 6 < 2 and 0 < i < e and 1 < j < e:
            cv.px(i, j, LEAF[3]).px(i, j - 1, LEAF[4] if (i + j) % 2 else LEAF[3])
    return cv


def water_name(wet: Callable[[int, int], bool], pick: int) -> str:
    """물 칸에 깔 타일 이름. wet(dx, dy)는 그 방향 이웃이 물인지, pick은 water 번호"""
    n, e, s, w = wet(0, -1), wet(1, 0), wet(0, 1), wet(-1, 0)
    sides = sum(1 << k for k, v in enumerate((n, e, s, w)) if not v)
    pairs = ((n and w, -1, -1), (n and e, 1, -1), (s and e, 1, 1), (s and w, -1, 1))
    nooks = sum(1 << k for k, (open_, dx, dy) in enumerate(pairs) if open_ and not wet(dx, dy))
    return f"frogpond_shore{sides}_{nooks}" if sides or nooks else f"frogpond_water{pick}"


def shores() -> dict[str, Cv]:
    out = {}
    for m in range(16):
        free = [k for k in range(4) if not (m >> k & 1) and not (m >> ((k + 3) % 4) & 1)]
        for c in range(16):
            if (m or c) and all(k in free for k in range(4) if c >> k & 1):
                out[f"frogpond_shore{m}_{c}"] = shore(m, c)
    return out


def leaf_pad(cv: Cv, cx: float, cy: float, rx: float, ry: float, notch: float, ramp: list[str], veins: int = 9, square: float = 2.0, rough: int = 0, gap: float = 0.17) -> np.ndarray:
    """물에 뜬 연잎. notch는 갈라진 쪽의 각도, square가 클수록 네모에 가깝게 칸을 채운다"""
    x, y = mesh(cv.w, cv.h)
    nx, ny = (x - cx) / rx, (y - cy) / ry
    d = (np.abs(nx) ** square + np.abs(ny) ** square) ** (1 / square)
    a = np.arctan2(ny, nx)
    turn = (a - notch + np.pi) % (2 * np.pi) - np.pi
    edge = 1 + 0.035 * np.sin(a * 7 + rough)
    m = (d <= edge) & ~((np.abs(turn) < gap * (1 + 0.6 * d)) & (d > 0.16))
    q = (turn / (2 * np.pi) * veins) % 1
    off = np.minimum(q, 1 - q) * 2 * np.pi / veins * d * min(rx, ry)
    vein = (off < 0.55) & (d > 0.12) & (d < 0.86)
    lev = 2.05 - nx * 0.45 - ny * 0.55
    lev = np.where((off >= 0.55) & (off < 1.5) & (d > 0.3) & (q < 0.5), lev + 0.55, lev)
    lev = np.where(vein, lev - 1.0, lev)
    # 살짝 말려 올라온 테두리
    lev = np.where(d > 0.86, np.where(ny + nx * 0.5 < 0.25, 3.4, 1.0), lev)
    lev = np.where(d < 0.13, 3.4, lev)
    lay(cv, clean(np.clip(np.floor(lev), 0, 4)), ramp, m)
    return m


def ford(var: int) -> Cv:
    """밟고 건너는 커다란 연잎. 칸을 거의 채우고 네 귀퉁이에만 물이 보인다"""
    cv = water(var)
    one = Cv(T, T)
    m = leaf_pad(one, 11.5, 10.9, 11.7, 11.1, (2.4, -0.75, 0.85)[var], PAD_R, veins=(9, 8, 9)[var], square=2.9, rough=var * 2, gap=0.13)
    # 물에 잠긴 아래쪽 그늘
    sh = np.zeros_like(m)
    sh[1:] = m[:-1]
    lay(cv, m * 0, [TEAL[0]], sh & ~m)
    # 귀퉁이는 바닥의 젖은 자리와 같은 빛깔에 개구리밥을 띄운다. 땅과 바로 맞닿아도 물빛이 네모나게 잘려 보이지 않는다
    x, y = mesh(T, T)
    a, b = np.minimum(x, T - 1 - x), np.minimum(y, T - 1 - y)
    lay(cv, x * 0, [TEAL[1]], a + b < 7)
    lay(cv, x * 0, [LEAF[2]], (a + b < 7) & ((x * 5 + y * 3 + var) % 7 < 2))
    # 잎 둘레의 그늘이 있어야 이웃한 잎과 나뉘어 보인다
    lay(cv, x * 0, [TEAL[0]], alpha(one.copy().outline(INK)) & ~m)
    cv.paste(one, 0, 0)
    if var == 0:
        # 벌레 먹은 자리와 물방울
        cv.rect(16, 14, 2, 2, POND[1]).px(15, 15, LEAF[1]).px(16, 13, LEAF[1])
        cv.px(7, 7, WHITE).px(8, 8, WATER[4]).px(8, 7, WATER[4])
    elif var == 1:
        cv.px(6, 15, WHITE).px(7, 15, WATER[4]).px(7, 16, WATER[3]).px(13, 5, WATER[4])
    else:
        cv.rect(4, 9, 2, 1, POND[1]).px(4, 8, LEAF[1]).px(15, 8, WHITE).px(16, 8, WATER[4]).px(16, 9, WATER[3])
    return cv


def boulders(h: int, common: int, var: int, shared: tuple[int, ...], cw: float, ch: float):
    """둥근 바위 밭의 단계 값과 바위 위쪽(이끼 자리)의 정도"""
    tone, edge, dx, dy = rock_field(T, h, cw, ch, common, var, shared)
    lev = 2.9 + (tone - 0.5) * 1.1 - dx * 1.7 - dy * 2.6
    # 바위와 바위 사이로 둥글게 꺼진다
    lev = lev - np.clip(0.30 - edge, 0, 0.30) * 4.6
    lev = np.where(edge < 0.07, 0.2, np.clip(lev, 1, 5))
    return lev, edge, -dy - dx * 0.35, tone


def wall_top(var: int) -> Cv:
    """이끼가 두툼한 바위 등과 그 틈의 고사리. 넓게 깔리므로 어둡고 조용하다"""
    cv = Cv(T, T)
    tone, edge, dx, dy = rock_field(T, T, 8, 8, 3305, var, (0,))
    # 오른쪽 아래를 그늘로 넓게 묻어야 모난 벽돌이 아니라 둥근 바위로 보인다
    lev = rock_levels(tone, edge, dx, dy, crack=0.13, spread=0.8, slope=2.2)
    lay(cv, clean(np.floor(lev), 2), [WATER[0], WATER[0], LEAF[0], LEAF[0], LEAF[1], LEAF[1]])
    for i, (x, y) in enumerate(spots(3310 + var, 5, 0, T - 4, 7)):
        c = {"l": LEAF[1] if i % 3 == 0 else TEAL[0], "d": WATER[0]}
        cv.grid(x, y, (["l.l.l", ".lll.", "..l..", ".dd.."], [".l...", "lll.l", ".lll.", "..dd."])[i % 2], c)
    return cv


WALL_SEED = 3340


def wall_column(var: int) -> tuple[Cv, Cv]:
    """벽 두 칸을 한 번에 그려 나눈다. 둥근 바위마다 위쪽에 이끼가 덮이고 틈에서 고사리가 자란다"""
    h = T * 2
    cv = Cv(T, h)
    x, y = mesh(T, h)
    lev, edge, up_side, tone = boulders(h, WALL_SEED, var, (2,), 12, 12)
    shade = np.interp(y, [0, 10, 26, 40, 48], [0.5, 0.3, 0.0, -0.5, -0.9])
    lev = np.where(edge < 0.07, lev, np.clip(lev + shade, 1, 4.9))
    lay(cv, clean(np.floor(lev)), BOULDER)
    n = fbm(x, y, 3.2, 2.4, 3345, 2)
    # 칸 끝에서는 이끼 무늬가 어긋나지 않게 바위의 높낮이만 따른다
    w = np.clip(np.minimum(x, T - 1 - x) / 4, 0, 1) * np.clip(np.abs(y - T + 0.5) / 4, 0, 1)
    on = (up_side + (n - 0.5) * 0.55 * w > 0.10) & (edge > 0.05) & (y < 42)
    on = clean(on.astype(float), 2) > 0
    lay(cv, clean(np.clip(np.floor(1.1 + up_side * 3.0 + shade + (n - 0.5) * w * 1.6), 0, 3)), MOSS_ON, on)
    drip = np.zeros_like(on)
    drip[1:] = on[:-1]
    lay(cv, x * 0, [LEAF[0]], drip & ~on & (edge > 0.05))
    r = rng(WALL_SEED, 7, var)
    # 윗입술: 양 끝 높이를 고정해 이웃 칸과 이어진다
    lip = [4] + [int(v) for v in r.integers(2, 7, 7)] + [4]
    top = np.round(np.interp(np.arange(T), np.linspace(0, T, 9), lip)).astype(int)
    for i in range(T):
        jag = int(top[i]) + (2 if (i * 7 + var * 3) % 5 == 0 else (i * 3 + var) % 2)
        cv.rect(i, 0, 1, jag, LEAF[2]).px(i, 0, LEAF[1]).px(i, 1, LEAF[3] if i % 3 else LEAF[4]).px(i, 2, LEAF[3])
        cv.px(i, jag - 1, LEAF[1]).rect(i, jag, 1, 2, ROCK[0])
    # 발치
    foot = [43] + [int(v) for v in r.integers(41, 45, 5)] + [43]
    bot = np.round(np.interp(np.arange(T), np.linspace(0, T, 7), foot)).astype(int)
    for i in range(T):
        for j in range(int(bot[i]), h):
            cv.px(i, j, LEAF[0] if j < bot[i] + 2 else LEAF[1])
    ferns = Cv(T, h)
    dark, lite = (LEAF[1], LEAF[2], LEAF[3]), (LEAF[2], LEAF[3], LEAF[4])
    for fx, fy, items in (((11, 47, ((-8, 9, 0), (8, 8, 0), (-5, 13, 1), (6, 12, 1))),), ((5, 20, ((6, 5, 0), (-4, 5, 0), (7, 1, 1))), (17, 47, ((-7, 7, 0), (5, 8, 1)))),
                          ((7, 47, ((-6, 8, 0), (8, 10, 1), (2, 11, 0))), (18, 19, ((-7, 4, 0), (4, 5, 1)))))[var]:
        for reach, rise, c in items:
            frond(ferns, fx, fy, reach, rise, (dark, lite)[c], 2.6)
    lay(cv, x * 0, [LEAF[0]], alpha(ferns.copy().outline()) & ~alpha(ferns))
    cv.paste(ferns, 0, 0)
    pebble(cv, (2, 1, 18)[var], 43, [ROCK[0], STEEL[1], IVORY[0], IVORY[1]], big=True)
    up, dn = Cv(T, T), Cv(T, T)
    up.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    dn.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return up, dn


def tiles() -> dict[str, Cv]:
    p = "frogpond_"
    out = {f"{p}top{i}": wall_top(i) for i in range(2)}
    for i in range(3):
        out[f"{p}face{i}"], out[f"{p}base{i}"] = wall_column(i)
    out |= {f"{p}floor{i}": floor(i) for i in range(6)} | {f"{p}extra{i}": extra(i) for i in range(2)}
    out |= {f"{p}water{i}": water(i) for i in range(3)} | {f"{p}ford{i}": ford(i) for i in range(3)}
    return out | shores()


# ---------------------------------------------------------------- 소품

def reed_leaf(cv: Cv, x: float, y: float, out: float, ln: float, cols: tuple[str, str], bend: float = 1.7) -> None:
    """밑동은 굵고 끝이 처지는 긴 잎. cols는 어두운 색부터"""
    n = round(ln * 2) + 1
    for i in range(n):
        t = i / (n - 1)
        px, py = x + out * (0.25 * t + 0.75 * t**2), y - ln * math.sin(t * bend) / math.sin(min(bend, math.pi / 2))
        fat = 2 if t < 0.55 else 1
        cv.px(round(px), round(py), cols[1])
        if fat == 2:
            cv.px(round(px) + 1, round(py), cols[0])


def spikelet(cv: Cv, x: int, y: int, ln: int) -> None:
    """부들 이삭. 위로 가는 꼬챙이가 솟는다"""
    cv.rect(x + 1, y - 4, 1, 4, PAPER[1])
    cv.rect(x, y, 4, ln, DIRT[1]).rect(x, y + 1, 1, ln - 2, DIRT[2]).rect(x + 1, y, 1, ln - 1, DIRT[3]).rect(x + 3, y + 1, 1, ln - 1, DIRT[0])
    cv.px(x, y, None).px(x + 3, y, None).px(x, y + ln - 1, None).px(x + 3, y + ln - 1, None).px(x + 1, y + 1, DIRT[4])


CATTAILS = [
    ([(-9, 24, 0), (10, 25, 0), (-5, 30, 0), (7, 31, 0), (-10, 15, 1), (11, 17, 1), (3, 27, 1), (-3, 21, 1), (6, 14, 2), (-6, 12, 2)], [(12, 7, 12), (5, 14, 10), (17, 15, 9)]),
    ([(-10, 27, 0), (8, 29, 0), (11, 20, 0), (-6, 21, 1), (9, 13, 1), (-10, 12, 1), (2, 24, 1), (5, 19, 2), (-4, 13, 2)], [(7, 6, 12), (15, 12, 10)]),
]


def cattail(var: int, line: bool = True) -> Cv:
    cv = Cv(24, 40)
    tone = [(LEAF[1], LEAF[2]), (LEAF[2], LEAF[3]), (LEAF[3], LEAF[4])]
    blades, heads = CATTAILS[var]
    for out, ln, c in blades[:3]:
        reed_leaf(cv, 11.5 + out * 0.2, 38, out, ln, tone[c])
    for x, y, ln in heads:
        cv.line([(round(11.5 + (x - 10) * 0.35), 38), (x + 1, y + ln)], LEAF[3]).line([(round(12.5 + (x - 10) * 0.35), 38), (x + 2, y + ln)], LEAF[1])
        one = Cv(24, 40)
        spikelet(one, x, y, ln)
        over(cv, one, LEAF[0])
    for out, ln, c in blades[3:]:
        one = Cv(24, 40)
        reed_leaf(one, 11.5 + out * 0.2, 38, out, ln, tone[c])
        over(cv, one, LEAF[0])
    return ink(cv) if line else cv


def cover(cv: Cv, seed: int, limit: float, ramp: list[str] = MOSS_ON) -> None:
    """윗면을 두툼하게 덮고 아래로 흘러내린 이끼"""
    m = alpha(cv)
    x, y = mesh(cv.w, cv.h)
    top = np.where(m.any(0), m.argmax(0), 999)
    depth = y - top[None, :]
    n = fbm(x, x * 0, 2.6, 9, seed, 2)
    bumps = fbm(x, y, 2.4, 2.0, seed + 1, 2)
    on = m & (depth < limit * (0.35 + n * 1.1))
    lev = 3.4 - depth / limit * 2.6 + (bumps - 0.5) * 2.2 - (x / cv.w - 0.4) * 1.4
    lay(cv, clean(np.clip(np.floor(lev), 1, 4)), ramp, on)
    drip = np.zeros_like(on)
    drip[1:] = on[:-1]
    lay(cv, x * 0, [ramp[0]], drip & ~on & m)


def mossrock(line: bool = True) -> Cv:
    cv = Cv(36, 28)
    stone(cv, 16, 17, 14.5, 13.5, 3501, STONE, facet=8, bias=0.55, flat=0.72)
    # 이끼가 두꺼우면 풀밭에서 덤불로 보인다. 돌이 절반 넘게 드러나야 한다
    cover(cv, 3503, 4.2)
    one = Cv(36, 28)
    stone(one, 27.5, 21.5, 7.5, 6.5, 3505, STONE, facet=6, bias=0.4, flat=0.75)
    cover(one, 3507, 3)
    over(cv, one)
    ferns = Cv(36, 28)
    for reach, rise, c in ((-4, 4, 0), (-2, 6, 1), (5, 4, 1)):
        frond(ferns, 6, 26, reach, rise, ((LEAF[2], LEAF[2], LEAF[3]), (LEAF[3], LEAF[3], LEAF[4]))[c], 2.4)
    over(cv, ferns, LEAF[0])
    return ink(cv) if line else cv


def toadstone(line: bool = True) -> Cv:
    """받침돌에 앉은 두꺼비 석상"""
    cv = Cv(32, 36)
    st = STONE
    # 받침돌
    cv.rect(2, 28, 28, 7, st[2]).rect(2, 28, 28, 2, st[4]).rect(2, 28, 15, 1, st[5]).rect(25, 30, 5, 5, st[1]).rect(2, 34, 28, 1, st[0])
    cv.line([(11, 30), (11, 33)], st[1]).line([(20, 30), (20, 33)], st[1])
    # 뒷다리와 몸통
    for part in ((7.2, 22.5, 6, 6.2, -0.04), (24.8, 22.5, 6, 6.2, -0.24), (16, 20.5, 10, 9, -0.02)):
        one = Cv(32, 36)
        dome(one, *part[:4], st, part[4], 3520, 0.25)
        over(cv, one)
    # 배에 새긴 동전 무늬
    cv.oval(12, 20, 9, 8, st[1]).oval(12, 20, 8, 7, st[4]).rect(15, 22, 2, 3, st[0]).px(13, 21, st[5])
    # 앞발
    for ax, b in ((8, 0.02), (24, -0.18)):
        one = Cv(32, 36)
        dome(one, ax, 25, 2.6, 5, st, b)
        one.rect(ax - 3, 27, 7, 2, st[3 if ax < 16 else 2]).dots([(ax - 1, 28), (ax + 1, 28)], st[1])
        over(cv, one)
    # 머리: 넓적한 입과 불룩한 두 눈
    one = Cv(32, 36)
    dome(one, 15.8, 13, 13.4, 7.2, st, 0.08, 3522, 0.22)
    over(cv, one)
    for ex, b in ((8, 0.08), (23.4, -0.04)):
        one = Cv(32, 36)
        dome(one, ex, 7, 4.8, 4.9, st, b)
        over(cv, one)
        x0 = round(ex) - 2
        cv.rect(x0, 6, 5, 3, INK).rect(x0 + 1, 7, 2, 1, BRASS[2]).rect(x0 - 1, 5, 7, 1, st[1])
    cv.line([(3, 14), (6, 16), (12, 17), (20, 17), (26, 16), (28, 14)], INK).line([(6, 17), (12, 18), (20, 18), (25, 17)], st[5])
    cv.dots([(14, 12), (17, 12)], INK)
    # 등과 머리의 우둘투둘한 돌기
    for wx, wy in ((15, 8), (11, 11), (19, 9), (22, 13), (6, 12), (26, 11)):
        cv.px(wx, wy, st[5]).px(wx + 1, wy + 1, st[1])
    # 이끼
    for pts, c in ((((13, 6), (14, 6), (15, 6), (16, 6), (17, 6), (18, 6)), LEAF[3]), (((12, 7), (13, 7), (14, 7), (16, 7), (18, 7), (19, 7)), LEAF[2]),
                   (((2, 28), (3, 28), (4, 28), (5, 28), (3, 29), (4, 30), (3, 30), (27, 28), (28, 28), (29, 28), (28, 29), (29, 30)), LEAF[3]),
                   (((2, 29), (4, 29), (3, 31), (4, 31), (29, 29), (28, 30), (29, 31)), LEAF[1])):
        cv.dots(pts, c)
    return ink(cv) if line else cv


def sprig(cv: Cv, pts: list[tuple[float, float]], cols: tuple[str, str, str], leaves: float = 1.0) -> None:
    """버들가지. 휜 줄기를 따라 가는 잎이 아래로 처진다"""
    p = np.array(pts, float)
    t = np.linspace(0, len(p) - 1, 60)
    xs, ys = np.interp(t, np.arange(len(p)), p[:, 0]), np.interp(t, np.arange(len(p)), p[:, 1])
    step = 0
    last = None
    for px, py in zip(xs, ys):
        q = (round(px), round(py))
        if q == last:
            continue
        last = q
        cv.px(*q, cols[1])
        step += 1
        if step > 2 and step % 2 == 0:
            s = 1 if step % 4 else -1
            cv.px(q[0] + s, q[1] + 1, cols[2]).px(q[0] + s, q[1] + 2, cols[2 if s < 0 else 1])
            if leaves > 0.5:
                cv.px(q[0] + s, q[1] + 3, cols[0 if s > 0 else 1])


def stump(line: bool = True) -> Cv:
    """새순이 돋은 버드나무 그루터기"""
    cv = Cv(36, 40)
    bark = [HAIR[0], HAIR[1], ROCK[2], ROCK[3], ROCK[4]]
    new, back = (LEAF[3], LEAF[3], LEAF[4]), (LEAF[2], LEAF[2], LEAF[3])
    twigs = Cv(36, 40)
    for pts in ([(14, 20), (12, 9), (7, 4), (3, 8), (3, 15)], [(20, 20), (24, 8), (29, 6), (32, 13), (32, 20)]):
        sprig(twigs, pts, back)
    cv.paste(twigs, 0, 0)
    for k, pts in enumerate(([(5, 35.5, 2), (10, 30, 3.4)], [(31, 35.5, 2), (25, 30, 3.4)], [(18, 36.5, 2.4), (18, 30, 4)], [(18, 30, 10), (18, 21, 9)])):
        one = Cv(36, 40)
        tube(one, pts, bark, 3541 + k, 1.4)
        over(cv, one, HAIR[0])
    cv.oval(8, 14, 20, 11, ROCK[1]).oval(9, 14, 18, 10, PAPER[0]).oval(9, 14, 17, 9, PAPER[2])
    cv.oval(11, 16, 13, 6, PAPER[0]).oval(12, 17, 11, 4, PAPER[1]).oval(15, 18, 5, 2, DIRT[2]).line([(20, 21), (24, 23)], DIRT[1])
    # 옹이와 이끼
    cv.oval(18, 27, 5, 6, HAIR[0]).oval(19, 28, 3, 4, INK).px(18, 28, ROCK[4])
    for i, ln in enumerate((3, 5, 7, 4, 6, 3, 2)):
        cv.rect(9 + i, 23 + i // 3, 1, ln, LEAF[2]).px(9 + i, 23 + i // 3, LEAF[4]).px(9 + i, 23 + i // 3 + ln - 1, LEAF[1])
    one = Cv(36, 40)
    for pts in ([(10, 19), (9, 11), (12, 5), (17, 5), (20, 11)], [(26, 19), (27, 14), (24, 9), (19, 12)], [(8, 23), (5, 20), (3, 24), (3, 29)]):
        sprig(one, pts, new)
    over(cv, one, LEAF[0])
    return ink(cv) if line else cv


# 수련. w 흰 꽃잎, l 그 그늘, p 분홍 끝, y 꽃술
LILY = [".....w.....", "..w..w..w..", ".pw.www.wp.", "pwwwwwwwwwp", ".lwwyyywwl.", "wwlwyyywlww", ".llwwwwwll.", "...lllll..."]


def lily(var: int, line: bool = True) -> Cv:
    cv = Cv(28, 16)
    if var == 0:
        leaf_pad(cv, 19.5, 10.7, 7, 3.2, -0.7, PAD_R, veins=7)
        one = Cv(28, 16)
        leaf_pad(one, 8.5, 10.1, 7.4, 3.8, 2.6, PAD_R, veins=7)
        over(cv, one, LEAF[0])
        one = Cv(28, 16)
        one.grid(10, 2, LILY, {"w": IVORY[3], "l": IVORY[2], "p": ROSE[2], "y": BRASS[2]})
        over(cv, one, LEAF[0])
    else:
        leaf_pad(cv, 14, 9.0, 12.2, 4.9, 0.35, PAD_R, veins=9)
        # 봉오리 하나와 물방울
        one = Cv(28, 16)
        one.grid(4, 1, ["..p..", ".pwp.", ".wwl.", "pwwlr", ".wlr.", "..g.."], {"p": ROSE[2], "w": IVORY[3], "l": GLOW, "r": ROSE[1], "g": LEAF[2]})
        over(cv, one, LEAF[0])
        cv.px(17, 7, WHITE).px(18, 7, WATER[4]).px(18, 8, WATER[3])
    return ink(cv) if line else cv


def ripple(k: int) -> Cv:
    """물방울이 떨어지고, 튀고, 동그라미가 번진다. 물 위에 겹치므로 외곽선을 두르지 않는다"""
    cv = Cv(16, 16)
    x, y = mesh(16, 16)
    def ring(rx: float, ry: float, c: str, cut: int) -> None:
        d = np.hypot((x - 7.5) / rx, (y - 11) / ry)
        m = (d <= 1) & (np.hypot((x - 7.5) / max(rx - 1, 0.1), (y - 11) / max(ry - 1, 0.1)) > 1)
        lay(cv, x * 0, [c], m & ((x * 3 + y * 5) % 7 >= cut))
    if k == 0:
        ring(3.6, 2.4, WATER[4], 0)
        cv.grid(6, 1, [".w.", ".a.", "waa", "aab", ".b."], {"w": WHITE, "a": WATER[4], "b": WATER[3]})
    elif k == 1:
        ring(5.6, 3.4, WATER[4], 0)
        cv.rect(7, 6, 2, 5, WATER[4]).px(7, 5, WHITE).px(7, 7, WHITE).rect(6, 11, 4, 1, WATER[3])
        cv.dots([(3, 6), (12, 5), (5, 3), (10, 2)], WHITE).dots([(3, 7), (12, 6), (5, 4), (10, 3)], WATER[4])
    else:
        ring(7.6, 4.6, WATER[4], 2)
        ring(4.2, 2.6, WATER[4], 0)
        cv.px(7, 11, WHITE).dots([(1, 5), (13, 4)], WATER[4])
    return cv


def petal(cv: Cv, cx: float, cy: float, ang: float, ln: float, wid: float, ramp: list[str], line: str) -> None:
    """밑동 (cx, cy)에서 ang 쪽으로 뻗은 물방울 꼴 꽃잎. ang 0은 위"""
    x, y = mesh(cv.w, cv.h)
    ux, uy = math.sin(ang), -math.cos(ang)
    s, o = (x - cx) * ux + (y - cy) * uy, (x - cx) * -uy + (y - cy) * ux
    t = s / ln
    half = wid * np.sqrt(np.clip(np.sin(np.clip(t, 0, 1) ** 0.8 * np.pi), 0, 1))
    m = (t >= 0) & (t <= 1) & (np.abs(o) <= half)
    one = Cv(cv.w, cv.h)
    lay(one, np.clip(np.floor(3.2 - t * 2.4 - o / max(wid, 1) * 0.8 + (ang < 0) * 0.5), 0, 3), ramp, m)
    over(cv, one, line)


def lotus_bloom(cv: Cv, cx: float, cy: float, s: float) -> None:
    """연꽃 한 송이. 꽃잎을 뒤에서 앞으로 겹친다"""
    pink = [ROSE[1], ROSE[2], SKIN[3], GLOW]
    for ang, ln, w in ((-1.45, 1, .30), (1.45, 1, .30), (-.95, 1.05, .34), (.95, 1.05, .34), (-.5, 1.1, .36), (.5, 1.1, .36), (0, 1.15, .4), (-.75, .75, .34), (.75, .75, .34), (-.28, .8, .36), (.28, .8, .36)):
        petal(cv, cx, cy, ang, s * ln, s * w, pink, ROSE[0])


def parasol(cv: Cv, cx: float, cy: float, rx: float, ry: float, ramp: list[str], under: str) -> None:
    """위에서 비스듬히 본 큰 연잎. 가운데가 오목하고 테두리가 물결치며 앞자락이 처진다"""
    x, y = mesh(cv.w, cv.h)
    nx, ny = (x - cx) / rx, (y - cy) / ry
    a = np.arctan2(ny, nx)
    d = np.hypot(nx, ny)
    wave = 0.035 * np.sin(a * 9 + 0.6) + 0.03 * np.sin(a * 5 + 2)
    # 앞자락의 뒷면
    hang = np.hypot(nx * 1.05, (y - cy - ry * 0.20) / ry) <= 0.96 + 0.04 * np.sin(a * 11)
    lay(cv, np.where(np.sin(a * 11) > 0.3, 1, 0), [LEAF[0], under], hang & (ny > 0))
    m = d <= 0.95 + wave
    k = 15
    # 잎맥은 잎 배꼽에서 뻗는다
    bx, by = nx - 0.03, ny + 0.22
    b = np.arctan2(by, bx)
    q = (b / (2 * np.pi) * k) % 1
    off = np.minimum(q, 1 - q) * 2 * np.pi / k * np.hypot(bx * rx, by * ry * 1.6)
    fold = np.where(q < 0.5, 0.55, -0.35)
    n = fbm(x, y, 7, 4, 3570, 2)
    lev = len(ramp) * (0.50 - nx * 0.20 - ny * 0.26) + fold + (n - 0.5) * 0.9
    r2 = np.hypot(bx, by)
    lev = np.where(r2 < 0.20, lev - 1.1, lev)
    lev = np.where((off < 0.8) & (r2 > 0.10), lev - 1.3, lev)
    rim_ = d > 0.88 + wave
    lev = np.where(rim_, np.where(ny < 0.35, lev + 1.4, lev + 0.8), lev)
    lay(cv, clean(np.clip(np.floor(lev), 0, len(ramp) - 1)), ramp, m)
    lay(cv, x * 0, [ramp[-1]], np.hypot(bx * rx, by * ry * 1.6) < 2.4)


SEAT_W, SEAT_H = 124, 118


def straw_mat(cv: Cv, cx: float, cy: float, rx: float, ry: float) -> None:
    """둥근 멍석. 가운데서 감아 나간 새끼줄 골과 씨줄이 엇갈린다"""
    x, y = mesh(cv.w, cv.h)
    d = np.hypot((x - cx) / rx, (y - cy) / ry)
    lay(cv, x * 0, [DIRT[1]], (np.hypot((x - cx) / rx, (y - cy - 2) / ry) <= 1) | (d <= 1))
    ring = d * 8
    a = np.arctan2((y - cy) / ry, (x - cx) / rx)
    knot = np.floor(a / (2 * np.pi) * (14 + np.floor(ring) * 10) + np.floor(ring) * 0.5)
    lev = 2.5 + (knot % 2) * 0.9 - ((x - cx) / rx * 0.5 + (y - cy) / ry * 0.3) - (ring % 1 < 0.22) * 1.3
    lev = np.where(d > 0.90, 3.3 - ((x + y) % 4 < 2) * 1.6, lev)
    lay(cv, np.clip(np.floor(lev), 0, 4), STRAW, d <= 1)


def seat() -> Cv:
    """황소개구리의 자리: 연잎 일산, 멍석, 술상.

    왕은 폭 110, 키 105쯤이고 자리는 왕보다 한 칸 뒤에 놓인다. 일산은 뿔 위로, 술상과 연꽃은 양옆으로 나와야 보인다
    """
    cv = Cv(SEAT_W, SEAT_H)
    new = lambda: Cv(SEAT_W, SEAT_H)
    straw_mat(cv, 60, 104, 56, 11)
    # 뒤쪽 연 줄기: 왼쪽 봉오리, 오른쪽 연꽃
    green = [LEAF[0], LEAF[1], LEAF[2], LEAF[3], LEAF[4]]
    for k, pts in enumerate(([(20, 102, 1.7), (14, 84, 1.6), (13, 66, 1.5)], [(100, 98, 1.8), (108, 80, 1.7), (108, 60, 1.6)],
                             [(60, 104, 3.6), (63, 82, 3.2), (62, 56, 3.0), (60, 30, 2.8)])):
        one = new()
        tube(one, pts, green, 3580 + k, 0.2)
        over(cv, one)
        if k == 2:
            for j in range(48, 102, 7):
                cv.px(60 + (j // 7) % 2 * 4, j, LEAF[4]).px(61 + (j // 7) % 2 * 3, j + 1, LEAF[0])
    # 줄기에 맨 붉은 띠. 왕의 목줄과 같은 빛깔이다
    one = new()
    one.rect(58, 60, 9, 4, RED[1]).rect(58, 60, 6, 1, RED[2]).rect(58, 63, 9, 1, RED[0]).poly([(59, 64), (62, 64), (60, 75), (57, 75)], RED[1]).line([(59, 65), (57, 74)], RED[2])
    one.poly([(64, 64), (66, 64), (68, 72), (65, 72)], RED[0])
    over(cv, one)
    one = new()
    for ang in (-0.42, 0.42, 0.0):
        petal(one, 13, 68, ang, 17, 4.6, [ROSE[1], ROSE[2], SKIN[3], GLOW], ROSE[0])
    one.rect(11, 67, 5, 2, LEAF[3])
    over(cv, one)
    one = new()
    lotus_bloom(one, 108, 63, 14)
    over(cv, one)
    # 연잎 일산
    one = new()
    parasol(one, 61, 25, 59, 22, [TEAL[0], TEAL[1], TEAL[1], TEAL[2], TEAL[2], TEAL[3]], TEAL[0])
    over(cv, one)
    for px, py in ((38, 14), (84, 30), (28, 30)):
        cv.px(px, py, WHITE).px(px + 1, py, WATER[4]).px(px, py + 1, WATER[4]).px(px + 1, py + 1, WATER[3])
    # 일산 끝에 단 놋방울
    for bx, by in ((18, 44), (103, 44)):
        one = new()
        one.rect(bx, by - 5, 1, 6, RED[2])
        one.grid(bx - 2, by + 1, ["..y..", ".wyo.", ".wyo.", "wyyoo", "..k.."], {"w": BRASS[3], "y": BRASS[2], "o": BRASS[1], "k": BRASS[0]})
        over(cv, one)
    # 술상: 붉은 옻칠 소반에 흰 술병과 잔, 안주 접시
    one = new()
    one.poly([(91, 90), (119, 90), (121, 94), (89, 94)], LACQ[3]).line([(91, 90), (119, 90)], LACQ[4]).rect(89, 94, 33, 3, LACQ[2]).rect(89, 96, 33, 1, LACQ[1]).rect(89, 94, 20, 1, LACQ[4])
    for lx in (91, 104, 117):
        one.poly([(lx, 97), (lx + 3, 97), (lx + 2, 104), (lx + 4, 107), (lx + 1, 107)], LACQ[2] if lx < 110 else LACQ[1]).line([(lx, 97), (lx + 1, 106)], LACQ[3])
    over(cv, one)
    one = new()
    dome(one, 97, 85, 5.6, 6.2, IVORY, 0.12)
    one.rect(95, 73, 4, 7, IVORY[2]).rect(95, 73, 1, 7, IVORY[3]).rect(98, 74, 1, 6, IVORY[1]).rect(94, 72, 6, 2, IVORY[3]).rect(98, 73, 2, 1, IVORY[1])
    one.line([(93, 84), (95, 86), (98, 84), (101, 86)], PAL["blue"][3])
    over(cv, one)
    one = new()
    one.oval(106, 86, 14, 6, IVORY[1]).oval(106, 85, 14, 5, IVORY[3])
    for ex, ey in ((109, 83), (114, 83), (111, 80)):
        dome(one, ex + 1, ey + 1, 3, 2.8, [FOX[0], FOX[1], FOX[2], FOX[3]], 0.1)
    over(cv, one)
    # 술독과 엎어 둔 표주박
    one = new()
    dome(one, 13, 101, 9.5, 10, [LACQ[0], LACQ[1], DIRT[1], DIRT[2], DIRT[3]], 0.05)
    one.rect(7, 89, 13, 4, DIRT[1]).rect(7, 89, 8, 1, DIRT[3]).rect(7, 92, 13, 1, LACQ[0])
    one.rect(6, 110, 14, 6, None)
    over(cv, one)
    one = new()
    one.oval(7, 84, 13, 7, PAPER[1]).oval(8, 84, 9, 4, PAPER[3]).rect(18, 87, 5, 2, PAPER[1]).rect(7, 89, 13, 1, DIRT[2])
    over(cv, one)
    cv.rect(10, 97, 6, 7, RED[1]).rect(10, 97, 6, 1, RED[2]).dots([(12, 99), (13, 99), (12, 101), (13, 101), (11, 100), (14, 100)], PAPER[3])
    # 자리 앞을 두른 이끼와 풀
    r = rng(3590)
    for bx in (*range(24, 88, 9), 31, 77):
        for q in (-3, -1, 2, 4):
            reed_leaf(cv, bx, 116, q, r.uniform(3, 6), (LEAF[1], LEAF[3]) if q > 0 else (LEAF[2], LEAF[4]))
    return ink(cv)


def props() -> dict[str, Cv]:
    out = {"cattail0": cattail(0), "cattail1": cattail(1), "mossrock": mossrock(), "toadstone": toadstone(), "stump": stump(), "lily0": lily(0), "lily1": lily(1)}
    out |= {f"ripple{i}": ripple(i) for i in range(3)} | {"seat": seat()}
    return {f"frogpond_{n}": c for n, c in out.items()}


# ---------------------------------------------------------------- 전투 배경

POND_Y = 82


def hills(cv: Cv, pts: list[tuple[int, int]], seed: int, rough: float, cols: list[str], body: float) -> None:
    """안개에 잠긴 산줄기 한 겹. 등성이의 빛, 몸, 아래쪽 안개 순서"""
    x, y = mesh(BW, BH)
    k = np.hanning(25) / np.hanning(25).sum()
    line = np.convolve(np.pad(np.interp(np.arange(BW), *zip(*pts)), 12, mode="edge"), k, "valid")
    line = np.round(line + (fbm(x, x * 0, 12, 9, seed, 3)[0] - 0.5) * rough)[None, :]
    depth = y - line
    slope = np.gradient(np.convolve(np.pad(line[0], 4, mode="edge"), np.ones(9) / 9, "valid"))[None, :]
    n = fbm(x + depth * 0.7, y, 10, 11, seed + 1, 3)
    lit = n - np.clip(depth, 0, 40) * 0.010 - slope * 0.35 > 0.55
    lev = np.where(lit | (depth < 1), 0, 1)
    lev = np.where(depth + (n - 0.5) * 14 > body, 2, lev)
    lay(cv, clean(lev.astype(float), 3), cols, depth >= 0)


def drape(cv: Cv, clumps: list[tuple[float, float, float, float, float]], ramp: list[str], seed: int) -> None:
    """버드나무 가지 다발 (가운데, 꼭대기, 반폭, 길이, 밝기). 뒤에서 앞으로 겹친다"""
    x, y = mesh(cv.w, cv.h)
    lev, full = np.zeros(x.shape), np.zeros(x.shape, bool)
    for i, (cx, top, half, ln, bias) in enumerate(clumps):
        r = rng(seed, i)
        col = r.random(400)
        col = (col + np.roll(col, 1)) / 2
        t = np.clip((y - top) / ln, 0, 1)
        sway = np.round(np.sin(t * 2.6 + i) * 2.2 * t + (x - cx) * -0.10 * t)
        c = np.clip((x + sway).astype(int) + 60, 0, 399)
        nx = (x - cx) / half
        crown = top + np.abs(nx) ** 2.4 * half * 0.85 + (col[c] - 0.5) * 3
        tip = top + ln * (1.0 - 0.30 * nx**2) * (0.62 + 0.55 * col[c]) - (c % 3 == 0) * ln * 0.10
        m = (np.abs(nx) < 1) & (y >= crown) & (y < tip)
        sh = np.zeros_like(m)
        sh[2:, 3:] = m[:-2, :-3]
        lev = np.where(sh & full & ~m, np.maximum(lev - 1, 0), lev)
        notch = ((y + (col[c] * 40).astype(int)) % 5 < 2) * 0.10
        b = 0.74 - nx * 0.20 - t * 0.42 + (col[c] - 0.5) * 0.62 - notch + bias
        b = np.where(y < crown + 2, b + 0.12, b)
        lev = np.where(m, np.clip(np.floor(b * len(ramp)), 0, len(ramp) - 1), lev)
        full |= m
    lay(cv, lev, ramp, full)


def willow(cv: Cv, flip: bool) -> None:
    """못가의 늙은 버드나무. 왼쪽 것을 그려 두고 오른쪽은 모양을 바꿔 뒤집는다"""
    one = Cv(170, 126)
    bark = [HAIR[0], HAIR[1], ROCK[1], ROCK[2], ROCK[3], ROCK[4]]
    dark, mid, lite = [LEAF[0], LEAF[0], LEAF[1], LEAF[1], LEAF[2]], [LEAF[0], LEAF[1], LEAF[2], LEAF[2], LEAF[3]], [LEAF[1], LEAF[2], LEAF[3], LEAF[3], LEAF[4]]
    s = 3700 + flip * 50
    drape(one, [(18, 14, 26, 70, -.05), (62, 9, 28, 62, 0), (100, 16, 26, 52, 0), (128, 27, 18, 44, 0)], dark, s)
    base = 38 if flip else 34
    tube(one, [(base, 122, 11), (base + 2, 100, 8.5), (base + 8, 76, 7.6), (base + 6, 52, 7), (base + 14, 34, 5), (base + 20, 18, 3)], bark, s + 1, 1.5)
    tube(one, [(base - 13, 124, 3), (base - 5, 114, 5)], bark, s + 2, 1.2)
    tube(one, [(base + 17, 124, 3), (base + 6, 112, 5.5)], bark, s + 3, 1.2)
    tube(one, [(base + 7, 58, 5.5), (base + 32, 38, 3.8), (base + 60, 27, 2.6), (base + 84, 32, 1.6)], bark, s + 4, 1.2)
    tube(one, [(base + 5, 54, 5), (base - 12, 36, 3.6), (base - 28, 28, 2.4)], bark, s + 5, 1.2)
    drape(one, [(8, 22, 20, 66, -.02), (44, 5, 26, 36, -.04), (86, 12, 24, 44, -.02), (112, 21, 19, 46, .0), (138, 33, 13, 40, .0)], mid, s + 6)
    drape(one, [(20, 11, 22, 44, 0), (66, 4, 26, 28, 0), (98, 16, 17, 30, 0), (124, 28, 13, 30, .02), (0, 34, 13, 56, 0), (base + 2, 22, 19, 34, .02), (base + 26, 18, 15, 34, 0)], lite, s + 7)
    paste_in(cv, one.flip() if flip else one, BW - 160 if flip else -14, 0)


def pavilion(line: str = DIRT[0]) -> Cv:
    """물 위의 초가 정자. 멍석과 술상이 차려졌고 등이 켜졌다"""
    cv = Cv(116, 70)
    x, y = mesh(116, 70)
    # 뒤쪽 기둥, 안쪽 그늘
    for px in (34, 80):
        cv.rect(px, 26, 3, 22, DIRT[0])
    cv.rect(20, 24, 76, 5, HAIR[0])
    # 마루와 난간
    cv.poly([(16, 47), (99, 47), (104, 53), (11, 53)], DIRT[2])
    for i in range(16, 104, 9):
        cv.line([(i, 47), (round(57 + (i - 57) * 1.1), 52)], DIRT[1])
    cv.rect(11, 53, 94, 4, DIRT[1]).rect(11, 53, 94, 1, DIRT[4]).rect(11, 56, 94, 1, DIRT[0])
    # 멍석, 술상, 방석
    cv.oval(34, 47, 42, 6, PAPER[0]).oval(35, 47, 40, 5, PAPER[2]).oval(43, 48, 24, 3, PAPER[1])
    cv.rect(66, 45, 13, 2, LACQ[3]).rect(66, 45, 13, 1, LACQ[4]).rect(67, 47, 2, 3, LACQ[1]).rect(76, 47, 2, 3, LACQ[1])
    cv.rect(69, 40, 3, 5, IVORY[2]).rect(69, 39, 2, 1, IVORY[3]).rect(69, 41, 1, 4, IVORY[3]).rect(74, 43, 3, 2, IVORY[3])
    cv.oval(44, 44, 20, 6, RED[0]).oval(44, 43, 19, 5, RED[1]).rect(47, 44, 11, 1, RED[2])
    for px in (17, 95):
        cv.rect(px, 24, 4, 33, DIRT[2]).rect(px, 24, 1, 33, DIRT[4]).rect(px + 3, 24, 1, 33, DIRT[0])
    for a, b in ((21, 38), (78, 95)):
        cv.rect(a, 42, b - a, 2, DIRT[3]).rect(a, 43, b - a, 1, DIRT[1])
        for i in range(a + 3, b - 1, 5):
            cv.rect(i, 44, 1, 9, DIRT[2])
    # 물에 선 다리
    for px in (17, 38, 74, 95):
        cv.rect(px, 57, 4, 13, DIRT[1]).rect(px, 57, 1, 13, DIRT[3]).rect(px + 3, 57, 1, 13, HAIR[0]).rect(px, 57, 4, 2, HAIR[0])
    # 초가지붕: 두툼하고 둥근 이엉, 용마름, 새끼줄 그물
    xs = np.arange(116)
    crest = np.interp(xs, [2, 8, 22, 38, 50, 64, 76, 92, 106, 113], [27, 21, 12, 5, 3, 3, 5, 12, 21, 27])
    hem = np.interp(xs, [2, 8, 57, 106, 113], [29, 30, 27, 30, 29]) + np.round((fbm(x, x * 0, 2, 9, 3801, 1)[0] - 0.5) * 3)
    m = (y >= np.round(crest)[None, :]) & (y <= hem[None, :]) & (x >= 2) & (x <= 113)
    t = (y - crest[None, :]) / np.maximum(hem - crest, 1)[None, :]
    strand = fbm(x - (x - 57) * t * 0.55, y, 1.8, 7, 3802, 2)
    lev = 3.5 - (x - 40) / 116 * 1.7 - t * 1.0 + (strand - 0.5) * 3.0
    lev = np.where(t > 0.86, lev - 1.6, lev)
    lay(cv, clean(np.clip(np.floor(lev), 0, 4)), STRAW, m)
    for k in (0.30, 0.62):
        for i in range(8, 108):
            j = round(crest[i] + (hem[i] - crest[i]) * k)
            if i % 5:
                cv.px(i, j, DIRT[2])
    cv.rect(44, 1, 27, 4, PAPER[1]).rect(44, 1, 27, 1, PAPER[3]).rect(44, 4, 27, 1, DIRT[2])
    for i in range(46, 70, 4):
        cv.line([(i, 2), (i + 2, 4)], DIRT[2])
    lay(cv, x * 0, [HAIR[0]], np.roll(m, 2, 0) & ~m & (y > 24))
    # 처마의 등과 놋방울
    for lx in (27, 86):
        cv.rect(lx + 2, 30, 1, 2, HAIR[0]).oval(lx, 31, 6, 7, FIRE[2]).rect(lx + 1, 32, 3, 4, FIRE[4]).rect(lx + 1, 31, 4, 1, LACQ[1]).rect(lx + 1, 37, 4, 1, LACQ[1])
    cv.rect(57, 29, 1, 3, RED[1]).grid(55, 32, [".wyo.", ".wyo.", "wyyoo", "..k.."], {"w": BRASS[3], "y": BRASS[2], "o": BRASS[1], "k": BRASS[0]})
    return cv


def tall_leaf(cv: Cv, x: float, base: float, h: float, r: float, ramp: list[str], seed: int) -> None:
    """물 위로 솟은 연잎 한 장"""
    k = rng(seed)
    lean = k.uniform(-0.18, 0.18) * h
    cv.line([(round(x), round(base)), (round(x + lean * 0.4), round(base - h * 0.5)), (round(x + lean), round(base - h))], ramp[1])
    one = Cv(64, 40)
    cx, cy = 32, 20
    xx, yy = mesh(64, 40)
    nx, ny = (xx - cx) / r, (yy - cy) / (r * 0.42)
    a = np.arctan2(ny, nx)
    d = np.hypot(nx, ny)
    wob = 0.07 * np.sin(a * 6 + seed)
    under = np.hypot(nx, (yy - cy - r * 0.13) / (r * 0.42)) < 0.97 + wob
    lay(one, xx * 0, [ramp[0]], under)
    by = ny + 0.15
    q = (np.arctan2(by, nx) / (2 * np.pi) * 11) % 1
    off = np.minimum(q, 1 - q) * 2 * np.pi / 11 * np.hypot(nx, by) * r * 0.7
    lev = 2.7 - nx * 0.7 - ny * 0.6 - (off < 0.55) * 1.0 * (r > 7) + (d > 0.80) * 0.8
    lay(one, np.clip(np.floor(lev), 1, len(ramp) - 1), ramp, d < 1 + wob)
    paste_in(cv, one, round(x + lean) - cx, round(base - h) - cy)


def reflect(cv: Cv, wet: np.ndarray) -> None:
    """물낯에 위 풍경을 뒤집어 비춘다. 밝기만 옮겨 물빛으로 바꾸고 가까울수록 크게 흔든다"""
    x, y = mesh(BW, BH)
    src = np.array(cv.im)[:, :, :3].astype(float) @ np.array([0.30, 0.59, 0.11])
    k = np.maximum(y - POND_Y, 0)
    d = np.maximum(y - 70, 1)
    u, v = (x - 240) / d * 40, 1500 / d
    sway = np.round((fbm(u, v, 9, 2.0, 3901, 1) - 0.5) * (2 + k * 0.30)).astype(int)
    # 나무 꼭대기 위의 하늘까지 비추면 나무 밑동 옆의 물이 하얗게 빈다
    lum = src[np.clip(POND_Y - 1 - k * 1.75, 22, BH - 1).astype(int), np.clip(x.astype(int) + sway, 0, BW - 1)]
    lev = np.interp(lum, [30, 60, 90, 130, 175, 215], [0.3, 1.2, 2.1, 3.1, 4.2, 5.4])
    g = fbm(u, v, 14, 1.8, 3902, 2)
    lev = lev + (g > 0.70) * 0.9 - (g < 0.28) * 0.7
    lay(cv, clean(np.clip(np.floor(lev), 0, 5), 2), [WATER[1], TEAL[1], WATER[2], WATER[3], TEAL[3], WATER[4]], wet)


def mist(cv: Cv, seed: int, y0: float, thick: float, cols: tuple[str, str], where: np.ndarray | bool = True) -> None:
    """낮게 깔린 물안개. 가로로 길게 흩어진 조각을 두 빛깔로 겹친다"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 46, 4, seed, 3)
    e = np.abs(y - y0) / thick + (0.5 - n) * 3.2
    lay(cv, x * 0, [cols[0]], (clean((e < 0.62).astype(float), 3) > 0) & where)
    lay(cv, x * 0, [cols[1]], (clean((e < 0.22).astype(float), 3) > 0) & where)


def bank_line() -> np.ndarray:
    """못가의 선. 가운데는 뒤로 물러나고 양옆은 앞으로 파고든다"""
    x, _ = mesh(BW, BH)
    side = np.clip((np.abs(x - 238) - 120) / 110, 0, 1)
    return 106 + side**1.5 * 24 + (fbm(x, x * 0, 17, 9, 3950, 3) - 0.5) * 9


def ground(cv: Cv, bank: np.ndarray) -> None:
    """못가의 이끼 풀밭. 가운데는 두 빛깔만 남기고, 가장자리로 갈수록 그늘과 이끼 방석이 는다"""
    x, _ = mesh(BW, BH)
    u, v, y = ground_uv()
    where = y >= bank
    calm = np.clip(1.3 - ((x - 240) / 200) ** 2 - ((y - 172) / 58) ** 2, 0, 1)
    g, f = fbm(u, v, 28, 3.4, 3960, 3), fbm(u, v, 11, 1.3, 3961, 2)
    # 젖은 자리는 가로로 눕힌다. 둥글고 크면 땅이 아니라 얼룩무늬로 보인다
    lev = 1.0 + (g + (f - 0.5) * 0.6 > 0.40)
    lev = np.where(g < 0.33 - np.maximum(calm, (y > 200) * (np.abs(x - 240) < 190)) * 0.33, 0, lev)
    lev = np.where((g > 0.64 + calm * 0.03) & (f > 0.42), 3, lev)
    lay(cv, clean(lev.astype(float), 3), MOSS, where)
    # 못가를 따라 젖어 짙은 띠
    lay(cv, x * 0, [LEAF[1]], where & (y < bank + 4 + g * 7))
    lay(cv, x * 0, [LEAF[0]], where & (y < bank + 1.5))
    # 고인 물. 싸움터 밖 양옆에만 둔다
    for px, py, rx in ((44, 176, 27), (436, 170, 24), (92, 228, 26), (398, 231, 28)):
        ry = rx * (py - 60) / 640
        d = np.hypot((x - px) / rx, (y - py) / ry) + (fbm(x, y * 3, 9, 8, 3970, 2) - 0.5) * 0.7
        lay(cv, x * 0, [LEAF[0]], (d < 1.14) & (y < py + ry * 0.4))
        lay(cv, x * 0, [MOSS[4]], (d < 1.16) & (y >= py + ry * 0.4))
        lay(cv, clean((d < 0.62) + 0.0, 2), [WATER[2], WATER[3]], d < 1)
        lay(cv, x * 0, [WATER[4]], (d < 0.5) & (y == py - 1) & (np.abs(x - px + 4) < rx * 0.3))
    r = rng(3980)
    yy = 112.0
    while yy < BH + 6:
        s = (yy - 60) / 45
        xx = r.uniform(-10, 0)
        while xx < BW:
            px, py = int(xx), int(yy + r.uniform(-1.6, 1.6) * s)
            ix, iy = min(max(px, 0), BW - 1), min(max(py, 0), BH - 1)
            if py > bank[iy, ix] + 3 and r.random() < 0.75 - calm[iy, ix] * 0.62:
                k = max(2, round(s * r.uniform(1.0, 1.9)))
                quiet = calm[iy, ix] > 0.35
                if r.random() < 0.55:
                    # 이끼 방석
                    cv.oval(px, py + 1, k * 2 + 2, k + 1, MOSS[0]).oval(px, py, k * 2 + 1, k + 1, MOSS[3])
                    if not quiet:
                        cv.oval(px + 1, py, k + 1, max(1, k // 2 + 1), MOSS[4])
                else:
                    blade(cv, px, py, max(1, round(s * 0.9)), (LEAF[1], LEAF[3], LEAF[3] if quiet else LEAF[4]), int(r.integers(1 << 30)))
            xx += (10 + s * 9) * r.uniform(0.6, 1.4)
        yy += 3 + s * 3.4


def bg() -> Cv:
    cv = Cv(BW, BH)
    x, y = mesh(BW, BH)
    # 저물녘 하늘. 산 위로 갈수록 노란 기운이 돈다
    n = fbm(x, y, 80, 6, 3600, 3)
    s = np.hypot((x - 256) / 2.2, y - 66) + (n - 0.5) * 46
    lay(cv, clean(np.interp(s, [0, 24, 46, 80, 90], [3.4, 2.9, 1.9, 0.9, 0]), 2), [TEAL[3], WATER[4], PAPER[3], GLOW])
    lay(cv, x * 0, [TEAL[3]], y < 2)
    hills(cv, [(0, 40), (70, 34), (140, 44), (196, 30), (232, 22), (262, 27), (300, 40), (352, 30), (410, 36), (480, 28)], 3610, 9, [TEAL[3], TEAL[2], TEAL[3]], 26)
    hills(cv, [(0, 52), (90, 56), (160, 52), (210, 60), (270, 56), (320, 48), (380, 56), (480, 50)], 3620, 8, [TEAL[2], WATER[3], TEAL[2]], 22)
    # 건너편 숲. 안개 때문에 두 빛깔뿐이다
    r = rng(3630)
    far = [(bx + r.uniform(-3, 3), 73 + r.uniform(-4, 3), r.uniform(6, 11), r.uniform(6, 10), r.uniform(-.1, .1)) for bx in range(-4, BW + 8, 9)]
    foliage(cv, far, [TEAL[1], TEAL[1], TEAL[1], TEAL[2]], 3640)
    lay(cv, x * 0, [TEAL[1]], (y >= 74) & (y < POND_Y))
    mist(cv, 3650, 76, 5, (TEAL[2], TEAL[3]))
    bank = bank_line()
    wet = (y >= POND_Y) & (y < bank)
    house = pavilion()
    hx, hy = 194, 24
    ghost = cv.copy()
    # 그림자는 물에 비칠 것을 모두 세운 그림에서 뜬다
    paste_in(ghost, house, hx, hy - 6)
    willow(ghost, False)
    willow(ghost, True)
    reflect(ghost, wet)
    cv.paste(Image.fromarray(np.where(wet[:, :, None], np.array(ghost.im), 0).astype(np.uint8), "RGBA"), 0, 0)
    ground(cv, bank)
    mist(cv, 3651, 85, 4, (TEAL[3], WATER[4]), (y >= 79) & (y < 92))
    paste_in(cv, house, hx, hy)
    for px in (17, 38, 74, 95):
        cv.rect(hx + px - 3, hy + 69, 10, 1, WATER[4]).rect(hx + px - 1, hy + 70, 7, 1, TEAL[1])
    # 정자 옆에 일산처럼 솟은 큰 연잎
    big = [LEAF[0], TEAL[0], TEAL[1], TEAL[2], TEAL[3]]
    tall_leaf(cv, 331, 99, 40, 21, big, 3)
    tall_leaf(cv, 316, 99, 17, 11, big, 5)
    tall_leaf(cv, 176, 98, 24, 13, big, 8)
    # 물낯의 연잎과 연꽃
    pad = [TEAL[0], LEAF[2], LEAF[3], LEAF[4], LEAF[4]]
    for px, py, rx, nt in ((158, 101, 9, 1), (206, 102, 7, 3), (228, 98, 5, 0), (282, 101, 8, 2), (300, 97, 5, 5), (352, 104, 10, 2), (136, 106, 11, 4), (372, 109, 9, 0.5), (112, 109, 9, 2)):
        one = Cv(30, 14)
        leaf_pad(one, 14, 6, rx, rx * 0.34, nt, pad, veins=7)
        paste_in(cv, one, px - 14, py - 6)
        lay(cv, x * 0, [TEAL[0]], (np.abs(x - px) < rx * 0.7) & (y == py + round(rx * 0.34) + 1) & wet)
    # 연잎에 앉아 정자를 바라보는 개구리들
    for px, py in ((155, 97), (283, 97), (353, 99)):
        cv.grid(px, py - 2, [".g...g.", "gkgggkg", "lggggmd", ".mlllm.", "gg.d.gg"], {"g": LEAF[3], "k": INK, "l": LEAF[4], "m": LEAF[2], "d": LEAF[1]})
    willow(cv, False)
    willow(cv, True)
    leaves = [LEAF[0], LEAF[1], LEAF[2], LEAF[3], LEAF[4]]
    for k, (px, by, h, rr) in enumerate(((96, 116, 17, 10), (118, 113, 12, 8), (80, 121, 13, 11), (384, 114, 16, 10), (404, 120, 21, 12), (366, 111, 10, 7))):
        tall_leaf(cv, px, by, h, rr, leaves, 20 + k)
    for px, by, h, s in ((107, 116, 25, 8), (128, 110, 14, 6), (376, 112, 23, 8), (420, 122, 20, 9), (168, 100, 10, 5), (346, 104, 13, 5)):
        cv.line([(px, by), (px, by - h)], LEAF[2])
        lotus_bloom(cv, px, by - h + 1, s)
    # 앞쪽 양 귀퉁이의 부들과 고사리
    for seed, xs in ((3991, (4, 18, 33, 47)), (3992, (476, 462, 447, 434))):
        q = rng(seed)
        for k, rx in enumerate(xs):
            h = 52 - k * 11 + q.uniform(-3, 3)
            for j in range(8):
                o = -1 + j / 3.5
                reed_leaf(cv, rx + o * 3, 243, o * h * 0.42, h * (0.95 - abs(o) * 0.35) * q.uniform(0.85, 1.1), ((LEAF[0], LEAF[1]), (LEAF[1], LEAF[2]), (LEAF[1], LEAF[3]))[j % 3])
            if k < 3:
                top = round(243 - h * 0.98)
                cv.line([(rx, 243), (rx, top)], LEAF[3])
                one = Cv(8, 24)
                spikelet(one, 2, 5, 11 - k)
                paste_in(cv, one, rx - 4, top - 6)
        # 고사리는 잎마다 따로 얹어 사이에 그늘을 넣는다. 한꺼번에 그리면 덤불로 뭉친다
        way = 1 if xs[0] < 240 else -1
        for reach, rise, cols in ((26, 17, (LEAF[1], LEAF[2], LEAF[2])), (31, 8, (LEAF[1], LEAF[2], LEAF[3])), (13, 14, (LEAF[2], LEAF[3], LEAF[4]))):
            one = Cv(BW, BH)
            frond(one, xs[3] + 2 * way, 240, reach * way, rise, cols, 5)
            over(cv, one, LEAF[0])
    # 버드나무 밑동을 덮는 풀. 뿌리 끝이 자로 자른 듯 보이지 않게 한다
    r = rng(3995)
    for mid in (3, 12, 25, 36, 436, 447, 458, 468):
        for q in range(7):
            o = (q - 3) / 3
            reed_leaf(cv, mid + o * 3, 128 - abs(o), o * r.uniform(3, 6), r.uniform(4, 8) * (1.2 - abs(o) * 0.6), ((LEAF[0], LEAF[1]), (LEAF[1], LEAF[2]), (LEAF[1], LEAF[3]))[q % 3])
    return cv


# ---------------------------------------------------------------- 예시 화면과 검사

PLAN = ["######################", "######################", "######################", "######################", "######..........######", "####..............####", "###................###", "##......~~~~........##",
        "##....~~~~~~~~......##", "#....~~~~~~~~~~......#", "#....==========......#", "#....~~~~~~~~~~..#...#", "##....~~~=~~~~..###..#", "##......~=~~....###..#",
        "###..............#..##", "####..............####", "######..........######", "######################"]


def cell(name: str, i: int, j: int, fw: int, fh: int) -> Image.Image:
    return Image.open(OUT / name).convert("RGBA").crop((i * fw, j * fh, (i + 1) * fw, (j + 1) * fh))


def shade_oval(cv: Cv, x: int, y: int, w: int, h: int) -> None:
    """게임이 까는 반투명 그림자를 흉내 낸다(미리보기 전용)"""
    cv.im.alpha_composite(Cv(cv.w, cv.h).oval(x - w // 2, y - h // 2, w, h, (24, 16, 16, 100)).im)


def lord() -> tuple[Image.Image, int, int]:
    m = json.loads((SHEETS / "boss_bullfrog.json").read_text())
    return cell("boss_bullfrog.png", 0, 0, m["fw"], m["fh"]), m["ox"], m["oy"]


def demo(ts: dict[str, Cv], ps: dict[str, Cv]) -> Cv:
    """FieldScene.paintMap과 같은 순서로 깐 예시 지도"""
    ch, cw = len(PLAN), len(PLAN[0])
    cv = Cv(cw * T, ch * T)
    dark = Image.new("RGBA", cv.im.size, (0, 0, 0, 0))
    r = rng(3999)
    at = lambda i, j: PLAN[j][i] if 0 <= i < cw and 0 <= j < ch else "#"
    solid = lambda i, j: at(i, j) == "#"
    for j in range(ch):
        for i in range(cw):
            if solid(i, j):
                name = f"base{r.integers(3)}" if not solid(i, j + 1) else f"face{r.integers(3)}" if not solid(i, j + 2) else f"top{r.integers(2)}"
            elif at(i, j) == "~":
                name = water_name(lambda a, b: at(i + a, j + b) in "~=", int(r.integers(3)))[9:]
            elif at(i, j) == "=":
                name = f"ford{r.integers(3)}"
            else:
                name = f"extra{r.integers(2)}" if r.random() < 0.07 else f"floor{r.integers(6)}"
            cv.paste(ts["frogpond_" + name], i * T, j * T)
            if not solid(i, j):
                for hit, box in ((solid(i, j - 1), (T, 5)), (solid(i - 1, j), (2, T))):
                    if hit:
                        dark.paste((24, 16, 16, 82), (i * T, j * T, i * T + box[0], j * T + box[1]))
    cv.im.alpha_composite(dark)
    p = lambda n: ps["frogpond_" + n].im
    put = [(p("cattail0"), 4, 6), (p("cattail1"), 5, 5), (p("cattail0"), 14, 5), (p("cattail1"), 15, 10), (p("mossrock"), 3, 9), (p("mossrock"), 17, 6), (p("toadstone"), 7, 4),
           (p("toadstone"), 6, 13), (p("stump"), 18, 5), (p("stump"), 4, 12), (p("lily0"), 8, 6), (p("lily1"), 11, 7), (p("lily0"), 12, 9), (p("lily1"), 7, 9), (p("ripple0"), 9, 7), (p("ripple1"), 6, 7),
           (p("ripple2"), 11, 10), (p("seat"), 12, 3)]
    # 물 위의 것은 바닥에 붙고 나머지는 칸 아래쪽에 선다
    items = [(im, i * T + 12 - im.width // 2, j * T + 22 - im.height, j * T + 22) for im, i, j in ((im, i, j + 2) for im, i, j in put)]
    im, ox, oy = lord()
    items.append((im, 12 * T + 12 - ox, 6 * T + 22 - oy, 6 * T + 22))
    for k, (i, j) in enumerate(((9, 10), (8, 10), (7, 10), (3, 12))):
        items.append((cell("heroes_field.png", 0, k * 3, 48, 48), i * T + 12 - 24, j * T + 20 - 45, j * T + 20))
    for k, (i, j) in enumerate(((8, 5), (17, 10), (12, 14), (9, 15), (3, 7), (18, 14))):
        items.append((cell("mobs_frogpond.png", 0, k % 4, 48, 48), i * T + 12 - 24, j * T + 20 - 45, j * T + 20))
    for im, px, py, foot in sorted(items, key=lambda q: q[3]):
        if im.width == 48:
            shade_oval(cv, px + 24, foot, 20, 6)
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px, py)
    return cv


def battle(back: Cv, king: bool) -> Cv:
    cv = back.copy()
    units = [(cell("heroes_battle.png", 0, k, 64, 64), hx - 32, hy - 61, hx, hy) for k, (hx, hy) in enumerate(((198, 150), (206, 212), (140, 138), (148, 196)))]
    if king:
        im, ox, oy = lord()
        units.append((im, 316 - ox, 196 - oy, 316, 196))
    else:
        units += [(cell("mobs_frogpond.png", 0, k, 48, 48), hx - 24, hy - 45, hx, hy) for k, hx, hy in ((0, 280, 150), (1, 272, 212), (2, 336, 140), (3, 332, 194), (2, 388, 172))]
    for im, px, py, hx, hy in sorted(units, key=lambda q: q[4]):
        shade_oval(cv, hx, hy, 100 if im.width > 64 else 26, 8)
        cv.paste(im, px, py)
    return cv


def main() -> None:
    ts, ps, back = tiles(), props(), bg()
    tim, tpos = atlas(ts, width=264, pad=1)
    pim, ppos = atlas(ps, width=160, pad=1)
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(tim, out / "tiles.png", 4, bg="#ffffff")
        preview(pim, out / "props.png", 4)
        preview(back.im, out / "bg.png", 3)
        preview(battle(back, False).im, out / "battle.png", 3)
        preview(battle(back, True).im, out / "battle_king.png", 3)
        preview(demo(ts, ps).im, out / "map.png", 3)
    want = {f"frogpond_{k}{i}" for k, n in (("top", 2), ("face", 3), ("base", 3), ("floor", 6), ("extra", 2), ("water", 3), ("ford", 3)) for i in range(n)}
    if want | set(shores()) != set(ts):
        raise ValueError(f"타일 이름이 규격과 다름 {(want | set(shores())) ^ set(ts)}")
    for n, c in ts.items():
        if not alpha(c).all() or (c.w, c.h) != (T, T):
            raise ValueError(f"타일 {n}: 빈 픽셀 또는 크기 오류")
    sizes = {"cattail0": (24, 40), "cattail1": (24, 40), "mossrock": (36, 28), "toadstone": (32, 36), "stump": (36, 40), "lily0": (28, 16), "lily1": (28, 16),
             "ripple0": (16, 16), "ripple1": (16, 16), "ripple2": (16, 16), "seat": (SEAT_W, SEAT_H)}
    if {n: (c.w, c.h) for n, c in ps.items()} != {f"frogpond_{n}": s for n, s in sizes.items()}:
        raise ValueError("소품 이름 또는 크기가 규격과 다름")
    for n, c in ps.items():
        ys = np.nonzero(alpha(c).any(1))[0]
        if len(ys) == 0 or c.h - 1 - ys[-1] > 2:
            raise ValueError(f"소품 {n}: 비었거나 아래 여백이 2px 초과")
        if clipped(c) and "ripple" not in n:
            raise ValueError(f"소품 {n}: 캔버스 끝에서 잘림")
    if not alpha(back).all() or (back.w, back.h) != (BW, BH):
        raise ValueError("bg_frogpond: 빈 픽셀 또는 크기 오류")
    flat_top(back, "bg_frogpond")
    for im, n in ((tim, "tiles_frogpond"), (pim, "props_frogpond"), (back.im, "bg_frogpond")):
        check(im, n)
    save(tim, "tiles_frogpond.png", tpos)
    save(pim, "props_frogpond.png", ppos)
    save(back.im, "bg_frogpond.png")


if __name__ == "__main__":
    main()
