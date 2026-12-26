"""배추밭(cabbage)의 타일, 소품, 전투 배경을 그린다.

실행: python3 tools/art/place_cabbage.py [미리보기 폴더]
- 출력: public/assets/의 tiles_cabbage·props_cabbage(png, json)와 bg_cabbage.png
- 미리보기 폴더를 주면 확대 그림, 예시 지도, 예시 싸움을 그곳에 저장
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from pix import INK, OUT, PAL, Cv, atlas, preview, save
from region_goblin import shade_oval
from world import (BH, BW, T, alpha, check, clean, clipped, fbm, flat_top, foliage, ground_uv, ink, lay, mesh, paste_in,
                   pebble, rim, rng, rock_field, spots, tile_noise, vnoise, worley)

GRASS, LEAF, DIRT, ROCK, HAIR = PAL["grass"], PAL["leaf"], PAL["dirt"], PAL["rock"], PAL["hair"]
STEEL, IVORY, PAPER, HEAL, TEAL = PAL["steel"], PAL["ivory"], PAL["paper"], PAL["heal"], PAL["teal"]
LACQ, BRASS, RED, NIGHT = PAL["lacquer"], PAL["brass"], PAL["red"], PAL["night"]
FOX, ROSE = PAL["fox"], PAL["rose"]

# 어두운 색에서 밝은 색 순서
OUTER = [LEAF[0], LEAF[1], LEAF[2], LEAF[3], LEAF[4]]
MID = [LEAF[1], LEAF[2], LEAF[3], LEAF[4], HEAL[3]]
HEART = [LEAF[3], LEAF[3], LEAF[4], LEAF[4], HEAL[3]]
SOIL = [ROCK[2], HAIR[2], DIRT[2], ROCK[3]]
RUBBLE = [ROCK[0], ROCK[1], STEEL[1], IVORY[0], IVORY[1], IVORY[2]]
STRAW = [DIRT[1], DIRT[2], PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
# 왕의 누각은 청기와다. 바로 뒤에 서는 문은 잿빛 기와라야 지붕끼리 섞이지 않는다
TILE_R = [STEEL[0], STEEL[0], STEEL[1], STEEL[2], STEEL[3]]
RED_WOOD = [LACQ[0], LACQ[1], LACQ[2], LACQ[3], LACQ[4]]

IDS = ("top", 2), ("face", 3), ("base", 3), ("floor", 6), ("extra", 2), ("path", 4)
SIZES = {"head0": (32, 28), "head1": (32, 28), "scarecrow": (32, 52), "jar": (28, 32), "cart": (44, 32), "radish": (28, 22), "seat": (124, 104)}


# ---------------------------------------------------------------- 타일

TUFTS = [["l..", "ml.", ".md"], ["..l", ".lm", "dm."], ["l.l", "mlm", ".d."], [".l", "lm", "d."], ["l..l", ".lm.", ".md."]]


def weed(cv: Cv, x: int, y: int, k: int, cols: tuple[str, str, str] = (GRASS[4], GRASS[3], GRASS[1])) -> None:
    cv.grid(x, y, TUFTS[k % len(TUFTS)], {"l": cols[0], "m": cols[1], "d": cols[2]})


def furrows(var: int) -> np.ndarray:
    """이랑 12px 간격의 밝기. 타일 끝에서는 모든 변종의 물결이 같아 어떻게 섞어도 이어진다.
    물결이 펴지는 위아래 끝에는 고랑 대신 이랑 등이 오게 해 24px마다 곧은 줄이 생기지 않는다"""
    _, y = mesh(T, T)
    ph = np.mod(y + 6.5 + (tile_noise(4, 3101, var) - 0.5) * 4.5, 12)
    n = tile_noise(8, 3102, var)
    lev = np.where(ph < 3.2, 1.0, 2.0)
    lev = np.where((ph >= 0.6) & (ph < 2.2) & (n > 0.42), 0.0, lev)
    lev = np.where((ph >= 3.2) & (ph < 5.4) & (n > 0.62), 3.0, lev)
    return np.where((ph >= 9.8) & (n < 0.46), 1.0, lev)


def soil(var: int, weeds: bool = True) -> Cv:
    cv = Cv(T, T)
    lay(cv, clean(furrows(var), 2), SOIL)
    for i, (x, y) in enumerate(spots(3130 + var, 1 + (var % 3 == 0), 2, T - 6, 9)):
        pebble(cv, x, y, [ROCK[2], HAIR[2], ROCK[3], DIRT[3]], big=(i + var) % 3 == 0)
    if not weeds:
        return cv
    # 고랑에 난 잡풀. 두세 포기씩 모여 난다
    r = rng(3103, var)
    for i, (x, y) in enumerate(spots(3110 + var, 2 + var % 2, 3, T - 8, 8)):
        for k in range(1 + (i + var) % 3):
            tx, ty = x + k * 3 - 2 * (k == 2), y + int(r.integers(-1, 2)) + 2 * (k == 2)
            weed(cv, min(tx, T - 4), min(ty, T - 3), i + k + var, (GRASS[5], GRASS[4], GRASS[1]) if k == 0 else (GRASS[4], GRASS[3], GRASS[1]))
    for x, y in spots(3115 + var, 1 + var % 2, 0, T - 3, 7):
        weed(cv, x, y, x + y, (GRASS[4], GRASS[3], GRASS[2]))
    return cv


def extra(var: int) -> Cv:
    cv = soil(6 + var, weeds=False)
    if var == 0:
        # 이랑 등을 따라 심은 배추 모종
        for i, (x, y) in enumerate(((1, 0), (9, 1), (17, 0), (4, 11), (13, 12))):
            cv.rect(x + 1, y + 5, 5, 1, ROCK[2])
            cv.grid(x, y, [[".l...l.", "lml.lml", ".mlhlm.", "..mhm..", "...d..."], ["..l.l..", ".lmhml.", "lmlhlml", ".dmhmd.", "...d..."]][i % 2],
                    {"l": LEAF[4], "m": LEAF[3], "h": HEAL[3], "d": LEAF[1]})
        return cv
    # 벌레 먹고 떨어진 잎과 부스러기
    under = Cv(T, T)
    frond(under, (4, 17), (9, 15), (17, 8), 6.6, OUTER, 3150, lit=0.10, rib=0.10, sep=None)
    for x, y, w, h in ((8, 7, 4, 4), (15, 12, 4, 3), (14, 1, 5, 4), (20, 9, 4, 4), (10, 15, 3, 2), (16, 7, 2, 2)):
        under.oval(x, y, w, h, None)
    lay(cv, np.zeros((T, T)), [ROCK[2]], np.roll(alpha(under), 1, 0))
    cv.paste(under, 0, 0)
    cv.dots([(19, 17), (20, 17), (4, 6), (5, 5)], LEAF[4]).dots([(20, 18), (5, 6)], LEAF[2])
    return cv


def lane(var: int, plain: bool = False) -> Cv:
    """밟아 다진 밭길"""
    cv = Cv(T, T)
    # 밝은 결은 타일 끝에 닿지 않게 해 같은 칸이 이어져도 금이 보이지 않는다
    x, y = mesh(T, T)
    n = vnoise(x / 7, y / 2.6, rng(3201, var).random((16, 16))) * np.clip(rim() * 2, 0, 1)
    lay(cv, clean((n > 0.74).astype(float), 2), [DIRT[3], DIRT[4]])
    for i, (x, y) in enumerate(spots(3210 + var, 4, 1, T - 6, 7)):
        if i == 0 and not plain and var % 2 == 0:
            pebble(cv, x, y, [DIRT[2], ROCK[3], ROCK[5], DIRT[5]], big=var == 0)
        else:
            cv.line([(x, y), (x + 2 + i % 3, y)], DIRT[2]).line([(x + 1, y + 1), (x + 2 + i % 2, y + 1)], DIRT[4])
    if var == 2 and not plain:
        weed(cv, 15, 5, 2)
    return cv


def lane_edge(mask: int) -> Cv:
    """밭과 닿는 쪽에 풀이 자란 밭길. mask 1 위, 2 오른쪽, 4 아래, 8 왼쪽"""
    cv, field = lane(mask % 4, plain=True), soil(mask % 6)
    x, y = mesh(T, T)
    # 너무 깊이 파고들면 길 한가운데 풀섬이 뜬다
    wob = np.minimum(2.6 + (tile_noise(6, 3301, mask) - 0.5) * 7, 4.4)
    near = np.full(x.shape, 99.0)
    for bit, d in ((1, y), (2, T - 1 - x), (4, T - 1 - y), (8, x)):
        if mask & bit:
            near = np.minimum(near, d)
    for bits, (cx, cy) in ((3, (16, 7)), (6, (16, 16)), (12, (7, 16)), (9, (7, 7))):
        if mask & bits == bits:
            out = (np.sign(cx - 11) * (x - cx) > 0) & (np.sign(cy - 11) * (y - cy) > 0)
            near = np.where(out, np.minimum(near, 8 - np.hypot(x - cx, y - cy)), near)
    turf = clean((near < wob + 1.6).astype(float), 2) > 0
    over = turf & (near < wob - 1.4)
    n = tile_noise(8, 3302, mask)
    lay(cv, clean(1 + (n > 0.55).astype(float)), GRASS[1:], turf)
    arr, top = np.array(cv.im), np.array(field.im)
    arr[over] = top[over]
    lip = ~turf & (np.roll(turf, 1, 0) | np.roll(turf, 1, 1)) & (x > 0) & (y > 0)
    cv.im = Image.fromarray(arr, "RGBA")
    lay(cv, x * 0, [DIRT[1]], lip)
    # Cv.d는 옛 그림을 가리키므로 풀은 grid(px)로만 찍는다
    for i, (tx, ty) in enumerate(spots(3310 + mask, 40, 1, T - 4, 3.6)):
        if (turf & ~over)[ty + 1, tx + 1]:
            weed(cv, tx, ty, i, (GRASS[4], GRASS[3], GRASS[1]))
    return cv


def terrace_top(var: int) -> Cv:
    """축대 위 풀밭. 걷는 밭보다 어둡고 풀빛이라 헷갈리지 않는다"""
    cv = Cv(T, T).rect(0, 0, T, T, GRASS[0])
    r = rng(3400, var)
    for i, (x, y) in enumerate(spots(3401 + var, 12, 1, T - 6, 4.6)):
        ln, c = int(r.integers(2, 5)), GRASS[1] if i % 3 else LEAF[0]
        cv.rect(x, y, ln, 1, c).rect(x + 1, y + 1, max(1, ln - 2), 1, c)
    for i, (x, y) in enumerate(spots(3410 + var, 6, 0, T - 3, 6)):
        weed(cv, x, y, i, (GRASS[2], GRASS[1], LEAF[0]) if i % 3 == 0 else (GRASS[1], GRASS[1], LEAF[0]))
    return cv


IVY = [["ll..", "lmml", ".mmd", "..d."], [".ll.", "lmmd", "mmd.", ".d.."], ["l.l.", "lmml", ".mm.", ".d.."]]


def ivy(cv: Cv, pts: list[tuple[int, int]], seed: int) -> None:
    """줄기를 따라 좌우로 번갈아 붙은 담쟁이 잎"""
    r = rng(seed)
    cv.line(pts, LEAF[0])
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, round(math.hypot(x1 - x0, y1 - y0) / 2.8))
        for k in range(n):
            t = k / n
            side = -4 if k % 2 else 0
            px, py = round(x0 + (x1 - x0) * t) + side, round(y0 + (y1 - y0) * t) - 1
            if not 0 <= px <= T - 4 or 20 < py < T:
                continue
            cv.grid(px, py, IVY[int(r.integers(3))], {"l": LEAF[4 if k % 3 == 0 else 3], "m": LEAF[2 if k % 3 else 3], "d": LEAF[0]})


# 담쟁이 줄기. 두 칸이 맞닿는 y=22~26에는 두지 않아 아무 번호나 이어 붙는다
VINES = [
    [[(6, 2), (5, 8), (7, 14), (6, 19)], [(17, 2), (18, 7), (16, 11)]],
    [[(13, 2), (12, 7), (14, 12)], [(20, 46), (19, 40), (17, 34), (18, 30)]],
    [[(18, 2), (17, 8), (19, 13), (18, 20)], [(8, 2), (8, 6)], [(5, 46), (6, 41), (4, 36)]],
]


def rubble(var: int) -> tuple[Cv, Cv]:
    """막돌 축대 두 칸(24x48)을 한 번에 그려 위아래 칸으로 나눈다"""
    h = T * 2
    cv = Cv(T, h)
    x, y = mesh(T, h)
    tone, edge, dx, dy = rock_field(T, h, 12, 12, 3502, var, (2,))
    lev = 3.3 + (tone - 0.5) * 1.5 - (dx * 0.9 + dy * 1.15) * 2.5 + np.interp(y, [0, 8, 24, 40, 48], [0.3, 0.2, 0.0, -0.5, -0.9])
    lay(cv, clean(np.where(edge < 0.13, 0.0, np.clip(np.floor(lev), 1, 5))), RUBBLE)
    # 돌 틈의 흙과 이끼
    seam = fbm(x, y, 5, 5, 3510 + var, 1)
    inner = (np.minimum(x, T - 1 - x) > 1) & (np.abs(y - T) > 3)
    lay(cv, x * 0, [LEAF[0]], (edge < 0.18) & (seam > 0.52) & inner)

    r = rng(3520, var)
    lip = [4] + [int(v) for v in r.integers(3, 7, 7)] + [4]
    top = np.round(np.interp(np.arange(T), np.linspace(0, T, 9), lip)).astype(int)
    for i in range(T):
        jag = int(top[i]) + (1 if (i * 7 + var * 3) % 5 < 2 else 0)
        cv.rect(i, 0, 1, jag, GRASS[1]).px(i, 0, GRASS[2]).px(i, 1, GRASS[2 if (i + var) % 3 else 3])
        cv.px(i, jag - 1, GRASS[3 if i % 3 else 4]).rect(i, jag, 1, 2, ROCK[0])
    for k, pts in enumerate(VINES[var]):
        ivy(cv, pts, 3530 + var * 5 + k)

    foot = [43] + [int(v) for v in r.integers(42, 46, 5)] + [43]
    bot = np.round(np.interp(np.arange(T), np.linspace(0, T, 7), foot)).astype(int)
    for i in range(T):
        for j in range(int(bot[i]), h):
            cv.px(i, j, ROCK[0] if j == bot[i] else ROCK[1] if j < 46 else ROCK[2])
    pebble(cv, int(r.integers(1, 9)), 42, [ROCK[0], STEEL[1], IVORY[0], IVORY[1]], big=True)
    pebble(cv, int(r.integers(12, 20)), 44, [ROCK[0], STEEL[1], IVORY[0], IVORY[1]])
    for i, bx in enumerate((1, 6, 11, 16, 20)):
        weed(cv, bx + var % 2, 44 + (i + var) % 2, i + var, (GRASS[4], GRASS[3], GRASS[1]) if i % 2 else (GRASS[3], GRASS[2], GRASS[0]))
    up, dn = Cv(T, T), Cv(T, T)
    up.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    dn.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return up, dn


def tiles() -> dict[str, Cv]:
    out = {f"floor{i}": soil(i) for i in range(6)} | {f"extra{i}": extra(i) for i in range(2)} | {f"top{i}": terrace_top(i) for i in range(2)}
    out |= {f"path{i}": lane(i) for i in range(4)} | {f"edge{i}": lane_edge(i) for i in range(1, 16)}
    for i in range(3):
        out[f"face{i}"], out[f"base{i}"] = rubble(i)
    return {f"cabbage_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 소품 부품

Pt = tuple[float, float]


def frond(cv: Cv, a: Pt, b: Pt, c: Pt, w: float, ramp: list[str], seed: int, lit: float = 0.0, rib: float = 0.16,
          ruffle: float = 0.26, sep: str | None = INK, veins: bool = True, neck: float = 0.42, branch: bool = False) -> np.ndarray:
    """배춧잎 한 장. 밑동 a에서 b 쪽으로 휘어 끝 c에 이르고 w는 가장 넓은 곳의 반폭이다.
    흰 잎맥, 갈라진 결, 쭈글쭈글한 가장자리를 넣고 이미 있는 그림 위에서는 sep 색 선으로 가른다.
    branch는 크게 보이는 잎에 곁맥과 밝은 테두리를 더한다"""
    x, y = mesh(cv.w, cv.h)
    t = np.linspace(0, 1, 61)
    px = (1 - t) ** 2 * a[0] + 2 * t * (1 - t) * b[0] + t**2 * c[0]
    py = (1 - t) ** 2 * a[1] + 2 * t * (1 - t) * b[1] + t**2 * c[1]
    tx, ty = np.gradient(px), np.gradient(py)
    ln = np.maximum(np.hypot(tx, ty), 1e-6)
    d = np.hypot(x[..., None] - px, y[..., None] - py)
    k = d.argmin(-1)
    u = t[k]
    ex, ey = x - px[k], y - py[k]
    side = (ex * -ty[k] + ey * tx[k]) / ln[k]
    dist = d.min(-1)
    length = float(ln.sum())
    frill = vnoise(u * length / 3.2 + (side > 0) * 17, u * 0, rng(seed).random((4, 64)))
    half = np.maximum(w * np.interp(u, [0, 0.25, 0.62, 0.86, 1], [neck, neck * 0.55 + 0.42, 1.0, 0.84, 0.42]) * (1 + (frill - 0.62) * ruffle * 2), 0.5)
    m = dist <= half
    q = side / half
    n = fbm(x, y, 2.6, 2.6, seed + 1, 2)
    lev = 0.55 + lit - (ex * 0.62 + ey * 0.78) / half * 0.27 + (n - 0.5) * 0.30
    if veins:
        lev = lev - (np.mod(u * length / 3.6 - np.abs(q) * 0.8, 1) < 0.24) * (np.abs(q) > 0.2) * 0.20
    if sep:
        lay(cv, x * 0, [sep], alpha(_solid(m).outline()) & alpha(cv))
    lay(cv, clean(np.clip(np.floor(lev * len(ramp)), 0, len(ramp) - 1)), ramp, m)
    if branch:
        hem = m & ~(np.roll(m, 2, 0) & np.roll(m, 2, 1) & np.roll(m, -2, 1))
        lay(cv, x * 0, [ramp[3]], hem & (u > 0.35))
        lay(cv, x * 0, [ramp[4]], m & (np.mod(u * length / 9 - np.abs(q) * 0.55, 1) < 0.15) & (np.abs(q) < 0.72) & (u > 0.2) & (u < 0.93))
    if rib:
        r = np.maximum(w * rib * 1.9 * (1 - u) ** 0.8, 0.5)
        line = m & (np.abs(side) < r) & (u < 0.80)
        lay(cv, np.where((ex * 0.62 + ey * 0.78) > r * 0.35, 0, 1) * 1.0, [IVORY[2], IVORY[3]], line)
    return m


def _solid(m: np.ndarray) -> Cv:
    cv = Cv(m.shape[1], m.shape[0])
    return lay(cv, m * 0.0, [INK], m)


def cabbage(cv: Cv, cx: float, by: float, s: float, seed: int, sep: str = LEAF[0]) -> None:
    """밭에 앉은 배추 한 포기. s=1이면 폭 30, 높이 26쯤"""
    def f(a: Pt, b: Pt, c: Pt, w: float, ramp: list[str], k: int, **kw) -> None:
        at = lambda p: (cx + p[0] * s, by + p[1] * s)
        frond(cv, at(a), at(b), at(c), w * s, ramp, seed + k, sep=sep, **kw)
    # 뒤로 벌어진 겉잎
    f((-2, -6), (-7, -13), (-9.5, -17), 6.4, OUTER, 1, lit=-0.12)
    f((2, -6), (7, -13), (9.5, -17), 6.4, OUTER, 2, lit=-0.24)
    # 땅에 퍼진 겉잎
    f((-2, -4), (-9, -7), (-11.5, -6), 5.2, OUTER, 4, lit=0.06, rib=0.13)
    f((2, -4), (9, -7), (11.5, -6), 5.2, OUTER, 5, lit=-0.08, rib=0.13)
    # 둥글게 찬 속
    f((1, -5), (4, -14), (2.5, -18), 6.6, MID, 6, lit=0.0, rib=0)
    f((-1, -5), (-5, -13), (-2.5, -18.5), 6.4, HEART, 7, lit=0.06, rib=0)
    f((0, -3), (0.6, -10), (0, -14.5), 6.8, HEART, 8, lit=0.02, rib=0.26, neck=0.7)
    # 속을 감싼 앞잎
    f((-2, -2.5), (-8, -4), (-8, -8), 4.8, MID, 9, lit=0.08, rib=0.16)
    f((2, -2.5), (8, -4), (8.5, -7.5), 4.8, MID, 10, lit=-0.08, rib=0.16)


def head(eaten: bool) -> Cv:
    cv = Cv(32, 28)
    cabbage(cv, 15.5, 27, 1.0, 4200 if eaten else 4100)
    if eaten:
        # 갉아 먹은 자리. 가장자리는 투명하게 파내 외곽선이 따라 들어간다
        for x, y, w, h in ((23, 5, 6, 5), (0, 14, 4, 4)):
            cv.oval(x, y, w, h, None)
        for x, y, w, h in ((6, 10, 4, 3), (19, 10, 4, 4), (22, 18, 4, 3), (7, 18, 3, 3), (11, 14, 4, 3), (26, 14, 2, 2)):
            cv.oval(x, y, w, h, LEAF[0])
            cv.line([(x + 1, y + h), (x + w - 1, y + h)], HEAL[3])
        # 구멍으로 내다보는 어린 벌레
        cv.oval(11, 3, 9, 8, INK).oval(12, 4, 7, 6, HEAL[2]).oval(12, 4, 5, 4, HEAL[3])
        cv.rect(13, 6, 1, 2, INK).rect(16, 6, 1, 2, INK).px(12, 8, ROSE[2]).px(17, 8, ROSE[2])
    return ink(cv)


def small_head(cv: Cv, x: float, y: float, w: float, h: float, seed: int, lean: float = 0) -> None:
    """뽑아 다듬은 배추 한 통. (x, y)는 밑동 가운데"""
    frond(cv, (x - 1, y), (x - w * 0.6, y - h * 0.6), (x - w * 0.4 + lean, y - h * 0.95), w * 0.42, OUTER, seed, lit=0.05, rib=0)
    frond(cv, (x + 1, y), (x + w * 0.6, y - h * 0.6), (x + w * 0.4 + lean, y - h * 0.95), w * 0.42, OUTER, seed + 1, lit=-0.1, rib=0)
    frond(cv, (x, y), (x + lean * 0.4, y - h * 0.6), (x + lean, y - h), w * 0.46, HEART, seed + 2, lit=0.08, rib=0.34, neck=0.7, sep=LEAF[0])


# ---------------------------------------------------------------- 소품

def tufts_at(cv: Cv, y: int, xs: tuple[int, ...]) -> None:
    for i, x in enumerate(xs):
        weed(cv, x, y - i % 2, i)


def post(cv: Cv, x: int, y: int, w: int, h: int, ramp: list[str]) -> None:
    cv.rect(x, y, w, h, ramp[2]).rect(x, y, 1, h, ramp[4]).rect(x + 1, y, 1, h, ramp[3]).rect(x + w - 1, y, 1, h, ramp[0])
    for j in range(3, h - 2, 7):
        cv.px(x + 2, y + j, ramp[1]).px(x + 2, y + j + 1, ramp[1])


def beam(cv: Cv, x: int, y: int, w: int, h: int, ramp: list[str]) -> None:
    cv.rect(x, y, w, h, ramp[2]).rect(x, y, w, 1, ramp[4]).rect(x, y + h - 1, w, 1, ramp[0])


def tiled_roof(cv: Cv, cx: float, top: int, eave: int, hr: float, he: float, lift: float, ramp: list[str]) -> None:
    """처마 끝이 들린 기와지붕. 네 칸마다 볼록한 기왓등과 골이 번갈아 온다"""
    x, y = mesh(cv.w, cv.h)
    a = np.abs(x - cx) / he
    edge = np.round(eave - lift * np.clip(a, 0, 1.05) ** 2.4)
    v = (y - top) / np.maximum(edge - top, 1)
    half = hr + (he - hr) * np.clip((v - 0.15) / 0.85, 0, 1) ** 1.3
    body = (np.abs(x - cx) <= half) & (v >= 0) & (y <= edge)
    p = np.mod(np.floor(x - cx) + 400, 4)
    lev = np.choose(p.astype(int), [3.4, 2.6, 1.0, 1.0])
    lev = np.where((p >= 2) & (np.mod(edge - y, 3) == 1), 2.0, lev) - (x > cx + he * 0.35) * 0.6 - (v < 0.2) * 0.8
    lay(cv, np.clip(np.floor(lev), 0, 4), ramp, body)
    d = half - np.abs(x - cx)
    lay(cv, np.where(d < 1, 1, np.where(d < 2.2, 4, 2)) - (x > cx) * (d >= 1) * 1.0, ramp, body & (d < 3.2) & (v > 0.1))
    # 막새와 처마 밑선
    lay(cv, np.where(p < 2, 4 - (x > cx) * 1.0, 1), ramp, (y == edge + 1) & (a <= 1))
    lay(cv, x * 0, [INK], (y == edge + 2) & (a <= 0.97))
    x0, x1 = round(cx - hr - 2), round(cx + hr + 2)
    cv.rect(x0, top - 1, x1 - x0 + 1, 4, ramp[1]).rect(x0, top - 1, x1 - x0 + 1, 1, ramp[4]).rect(x0, top + 1, x1 - x0 + 1, 1, IVORY[1])
    for ex in (x0, x1 - 2):
        cv.rect(ex, top - 3, 3, 6, ramp[2]).rect(ex, top - 3, 2, 1, ramp[4])


def scarecrow() -> Cv:
    cv = Cv(32, 52)
    wood = [DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
    post(cv, 14, 20, 4, 31, wood)
    beam(cv, 1, 22, 30, 3, wood)
    # 소매 끝으로 삐져나온 짚
    for d, x0 in ((-1, 4), (1, 27)):
        for k, (ox, oy) in enumerate(((0, 6), (2, 5), (-2, 6), (1, 7))):
            cv.line([(x0, 26), (x0 + d * ox, 27 + oy)], PAPER[3 if k % 2 else 1])
    cloth = [STEEL[1], NIGHT[4], STEEL[3]]
    coat = Cv(32, 52)
    coat.poly([(11, 20), (20, 20), (29, 21), (30, 28), (25, 28), (21, 26), (21, 33), (10, 33), (10, 26), (6, 28), (1, 28), (2, 21)], cloth[1])
    coat.line([(2, 21), (11, 20), (13, 20)], cloth[2]).line([(2, 22), (9, 21)], cloth[2]).line([(1, 28), (6, 28), (10, 26)], cloth[0])
    coat.line([(21, 26), (21, 33)], cloth[0]).line([(25, 28), (30, 28)], cloth[0]).line([(20, 23), (20, 32)], cloth[0]).line([(10, 25), (10, 31)], cloth[0]).line([(24, 23), (23, 26)], cloth[0])
    coat.line([(12, 20), (16, 27)], IVORY[3], 2).line([(20, 20), (16, 27)], IVORY[2]).line([(16, 28), (16, 32)], cloth[0])
    coat.rect(24, 22, 4, 4, FOX[2]).rect(24, 22, 4, 1, FOX[3]).px(23, 23, INK).px(26, 26, INK)
    lay(cv, np.zeros((52, 32)), [INK], alpha(coat.copy().outline()))
    cv.paste(coat, 0, 0)
    # 배춧잎 치마
    for k, (tx, ty, bias, ramp) in enumerate(((5.5, 40, -0.02, OUTER), (26.5, 40, -0.14, OUTER), (10, 43, 0.06, MID), (22, 43, -0.10, MID), (16, 44, 0.08, MID))):
        frond(cv, (16 + (tx - 16) * 0.4, 32), (16 + (tx - 16) * 0.85, 35), (tx, ty), 4.4, ramp, 4300 + k * 7, lit=bias, rib=0.16, neck=0.6)
    cv.rect(9, 30, 14, 4, INK).rect(9, 31, 14, 2, PAPER[1]).dots([(x, 31) for x in range(9, 23, 3)], PAPER[3]).dots([(x, 32) for x in range(10, 23, 3)], DIRT[2])
    # 자루로 만든 얼굴. 두 모서리를 묶어 귀를 냈다
    sack = Cv(32, 52)
    sack.poly([(4, 2), (8, 3), (12, 9), (8, 13), (5, 9)], PAPER[2]).poly([(27, 2), (23, 3), (19, 9), (23, 13), (26, 9)], PAPER[1])
    sack.line([(4, 2), (6, 9)], PAPER[3]).line([(26, 4), (25, 9)], PAPER[0])
    sack.oval(7, 7, 18, 14, PAPER[1]).oval(7, 7, 16, 12, PAPER[2]).oval(9, 8, 8, 6, PAPER[3])
    sack.line([(7, 8), (10, 6)], RED[2]).line([(24, 8), (21, 6)], RED[1]).line([(10, 19), (13, 20), (19, 20), (22, 18)], PAPER[0])
    lay(cv, np.zeros((52, 32)), [INK], alpha(sack.copy().outline()))
    cv.paste(sack, 0, 0)
    cv.oval(10, 11, 4, 4, INK).px(11, 12, IVORY[3]).dots([(18, 11), (21, 11), (19, 12), (20, 12), (19, 13), (20, 13), (18, 14), (21, 14)], INK)
    cv.line([(12, 16), (14, 18), (18, 18), (20, 16)], INK).dots([(14, 17), (16, 17), (16, 19), (18, 17)], INK)
    cv.rect(9, 16, 2, 1, ROSE[2]).rect(22, 16, 2, 1, ROSE[2])
    # 머리에 얹은 잎
    frond(cv, (20, 7), (16, 2), (9, 5.5), 3.0, MID, 4390, lit=0.10, rib=0.16)
    tufts_at(cv, 48, (8, 11, 18, 21))
    return ink(cv)


def jar() -> Cv:
    """짚 뚜껑을 덮은 김장독"""
    cv = Cv(28, 32)
    clay = [LACQ[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[5]]
    x, y = mesh(28, 32)
    t = (y - 9) / 21
    half = np.interp(t, [0, 0.1, 0.4, 0.75, 1], [8.0, 9.6, 12.0, 10.4, 7.6])
    q = (x - 13.5) / half
    lev = 2.9 - q * 1.6 - np.abs(q + 0.25) ** 3 * 1.4 - np.clip(t - 0.5, 0, 1) * 1.6
    lay(cv, np.clip(np.floor(lev), 0, 4), clay, (np.abs(q) <= 1) & (t >= 0) & (t < 1))
    cv.rect(6, 17, 2, 5, clay[5]).px(8, 16, clay[5]).px(6, 23, clay[4])
    # 손가락으로 그은 물결무늬
    cv.dots([(3 + i, 22 + [0, 1, 1, 0, -1, -1][i % 6]) for i in range(1, 21)], clay[1]).dots([(3 + i, 23 + [0, 1, 1, 0, -1, -1][i % 6]) for i in range(1, 14)], clay[4])
    # 짚 뚜껑
    lid = Cv(28, 32)
    u = (y - 3) / 10
    hw = np.interp(u, [0, 0.3, 1], [2.0, 7.0, 13.0])
    jag = (fbm(x, x * 0, 1.3, 9, 4401, 1) - 0.5) * 3.4
    m = (np.abs(x - 13.5) <= hw) & (y >= 3) & (y < 13 + jag)
    fan = (x - 13.5) / np.maximum(hw, 1)
    straw = vnoise(fan * 7 + 30, y / 16, rng(4402).random((64, 64)))
    lv = 3.5 - fan * 1.1 + (straw - 0.5) * 4.2 - (y > 11 + jag * 0.5) * 1.0
    lay(lid, clean(np.clip(np.floor(lv), 0, 5)), STRAW, m)
    lid.poly([(11, 4), (10, 1), (13, 2), (15, 1), (17, 2), (16, 4)], PAPER[2]).line([(11, 1), (12, 3)], PAPER[3]).line([(16, 2), (15, 4)], PAPER[0])
    lid.rect(11, 4, 6, 1, RED[2]).px(16, 4, RED[1])
    lay(cv, x * 0, [INK], alpha(lid.copy().outline()) & alpha(cv))
    cv.paste(lid, 0, 0)
    tufts_at(cv, 28, (2, 6, 20, 23))
    return ink(cv)


def wheel(cv: Cv, cx: float, cy: float, rad: float) -> None:
    x, y = mesh(cv.w, cv.h)
    wood = [DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
    d, ang = np.hypot(x - cx, y - cy), np.arctan2(y - cy, x - cx)
    lay(cv, x * 0, [INK], d < rad + 1)
    lay(cv, x * 0, [ROCK[1]], d < rad - 2)
    for k in range(4):
        a = k * math.pi / 4 + 0.2
        ex, ey = (rad - 1.5) * math.cos(a), (rad - 1.5) * math.sin(a)
        cv.line([(round(cx - ex), round(cy - ey)), (round(cx + ex), round(cy + ey))], wood[3])
    lit = np.cos(ang + 2.3)
    lay(cv, 2 + (lit > -0.1) * 1.0 + (lit > 0.6) - (lit < -0.75), wood, (d < rad) & (d > rad - 2.2))
    cv.oval(round(cx) - 2, round(cy) - 2, 5, 5, wood[1]).rect(round(cx) - 1, round(cy) - 1, 3, 3, wood[4]).px(round(cx) + 1, round(cy) + 1, wood[2])


def cart() -> Cv:
    """배추를 그득 실은 손수레. 끌채는 왼쪽"""
    cv = Cv(44, 32)
    wood = [DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
    for i, (x, y, w, h, lean) in enumerate(((21, 14, 10, 10, -1), (30, 14, 10, 10, 1), (15.5, 18, 10, 10, -1), (25.5, 18.5, 11, 12, 0), (35.5, 18, 10, 10, 1))):
        small_head(cv, x, y, w, h, 4500 + i * 11, lean)
    # 짐칸
    body = Cv(44, 32)
    body.rect(10, 16, 31, 7, wood[2]).rect(10, 16, 31, 1, wood[4]).rect(10, 19, 31, 1, wood[0]).rect(10, 20, 31, 1, wood[3]).rect(10, 22, 31, 1, wood[1])
    for x in (10, 20, 30, 39):
        body.rect(x, 14, 2, 10, wood[3]).rect(x + 1, 15, 1, 9, wood[1]).px(x, 14, wood[4])
    body.line([(10, 21), (2, 21)], wood[4]).line([(10, 22), (2, 22)], wood[2]).rect(1, 19, 2, 5, wood[3]).px(1, 19, wood[4])
    body.line([(12, 23), (11, 30)], wood[3]).line([(13, 23), (12, 30)], wood[1])
    lay(cv, np.zeros((32, 44)), [INK], alpha(body.copy().outline()))
    cv.paste(body, 0, 0)
    wheel(cv, 27, 23, 7.4)
    return ink(cv)


def mu(cv: Cv, x: float, y: float, ang: float, ln: float, r: float, seed: int) -> None:
    """무 한 개. (x, y)는 푸른 어깨 쪽 끝이고 ang 방향으로 가늘어진다"""
    gx, gy = mesh(cv.w, cv.h)
    dx, dy = math.cos(ang), math.sin(ang)
    for k, a in enumerate((-0.75, 0.75, 0.0)):
        bx, by = -math.cos(ang + a), -math.sin(ang + a)
        frond(cv, (x - bx, y - by), (x + bx * 4, y + by * 4), (x + bx * 7.5, y + by * 7.5), 2.0, MID, seed + k, lit=0.06 - k * 0.07, rib=0, veins=False, neck=0.7, sep=LEAF[0])
    u = ((gx - x) * dx + (gy - y) * dy) / ln
    s = (-(gx - x) * dy + (gy - y) * dx)
    half = r * np.interp(u, [-0.08, 0.0, 0.18, 0.6, 0.85, 1.0, 1.12], [0.0, 0.66, 1.0, 0.92, 0.6, 0.26, 0.1])
    m = (np.abs(s) <= half) & (u >= -0.08) & (u <= 1.12)
    lay(cv, gx * 0, [INK], alpha(_solid(m).outline()) & alpha(cv))
    off = ((gx - x - dx * u * ln) * 0.6 + (gy - y - dy * u * ln) * 0.8) / np.maximum(half, 0.6)
    lev = np.where(off < 0.15, 2, np.where(off < 0.65, 1, 0))
    lay(cv, lev * 1.0, [IVORY[1], IVORY[2], IVORY[3]], m)
    lay(cv, lev * 1.0, [LEAF[2], LEAF[3], LEAF[4]], m & (u < 0.22 + (fbm(gx, gy, 2, 2, seed, 1) - 0.5) * 0.2))


def radish() -> Cv:
    cv = Cv(28, 22)
    for i, (x, y, a, ln, r) in enumerate(((9.5, 7.5, 1.45, 9, 3.6), (18.5, 7.5, 1.7, 9, 3.6), (5.3, 10.5, 1.8, 9, 3.8), (22.7, 10.5, 1.35, 9, 3.8), (14, 10, 1.6, 10, 4.4))):
        mu(cv, x, y, a, ln, r, 4600 + i * 9)
    return ink(cv)


SPIRAL = [
    "..ggggg..",
    ".g.....g.",
    "g..ggg..g",
    "g.g...g.g",
    "g.g.g.g.g",
    "g.g.ggg.g",
    "g.g......",
    "..g....g.",
    "...gggg..",
]


def seat() -> Cv:
    """왕의 자리. 솟을대문 앞 평상에 배춧잎을 겹쳐 깔고, 양옆으로 큰 겉잎을 세웠다.
    왕(128x112) 바로 뒤에 서도 지붕이 누각 위로, 잎이 몸 양옆으로 나오는 크기다"""
    w, h = SIZES["seat"]
    cv = Cv(w, h)
    # 담장 날개와 기와 얹은 담
    for x0 in (13, 88):
        tone, edge, dx, dy = rock_field(24, 48, 9, 7, 4701, x0, ())
        lev = 3.2 + (tone - 0.5) * 2 - (dx * 0.9 + dy) * 1.9
        lay(cv, np.where(edge < 0.16, 0, np.clip(np.floor(lev), 1, 5))[:, :23], RUBBLE, None, x0, 46)
        cv.rect(x0 - 2, 41, 27, 6, INK).rect(x0 - 2, 41, 27, 5, TILE_R[1]).rect(x0 - 2, 41, 27, 1, TILE_R[4])
        for x in range(x0 - 1, x0 + 24, 4):
            cv.rect(x, 42, 2, 4, TILE_R[2]).rect(x, 42, 1, 3, TILE_R[3])
    # 문짝
    cv.rect(35, 27, 54, 62, INK)
    for x in (39, 62):
        cv.rect(x, 30, 23, 58, TEAL[0])
        for k in range(4):
            cv.rect(x + 1 + k * 5 + (x == 62), 30, 4, 58, TEAL[1]).rect(x + 1 + k * 5 + (x == 62), 30, 1, 58, TEAL[2])
        for y in (34, 62):
            cv.rect(x, y, 23, 3, BRASS[0]).rect(x, y, 23, 1, BRASS[1])
            for k in range(4):
                cv.px(x + 3 + k * 5, y + 1, BRASS[3])
    cv.rect(61, 29, 2, 60, INK)
    cv.oval(51, 34, 22, 22, INK).oval(52, 35, 20, 20, BRASS[1]).oval(53, 36, 18, 18, BRASS[0]).oval(54, 37, 16, 16, HAIR[0])
    cv.grid(58, 40, SPIRAL, {"g": BRASS[2]}).dots([(60, 40), (61, 40), (59, 41), (58, 42)], BRASS[3])
    for x in (33, 84):
        post(cv, x, 26, 7, 62, RED_WOOD)
        cv.rect(x - 1, 26, 9, 4, TEAL[1]).rect(x - 1, 26, 9, 1, TEAL[2]).rect(x - 1, 30, 9, 1, INK)
    beam(cv, 27, 23, 70, 5, RED_WOOD)
    for x in range(30, 94, 7):
        cv.rect(x, 24, 4, 3, TEAL[1]).rect(x + 1, 25, 2, 1, BRASS[3])
    tiled_roof(cv, 61.5, 7, 21, 31, 49, 6, TILE_R)
    cv.oval(58, 1, 8, 7, INK).oval(59, 1, 6, 6, BRASS[1]).oval(59, 1, 5, 5, BRASS[2]).px(60, 2, BRASS[3])
    # 양옆에 세운 큰 겉잎
    for k, (a, b, c, ww, ramp, lit) in enumerate((
        ((37, 92), (30, 62), (19, 43), 12.5, OUTER, -0.02), ((86, 92), (93, 62), (104, 43), 12.5, OUTER, -0.12),
        ((36, 96), (20, 82), (10, 62), 9.5, OUTER, 0.08), ((87, 96), (103, 82), (113, 62), 9.5, OUTER, -0.05),
    )):
        frond(cv, a, b, c, ww, ramp, 4720 + k * 5, lit=lit, rib=0.15, ruffle=0.2, neck=0.5, branch=True)
    # 평상
    bed = Cv(w, h)
    wood = [DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
    bed.poly([(10, 82), (113, 82), (120, 94), (3, 94)], wood[3])
    for x in (6, 38, 79, 112):
        bed.rect(x, 96, 6, 7, wood[1]).rect(x, 96, 1, 7, wood[3]).rect(x + 5, 96, 1, 7, wood[0])
    bed.rect(2, 93, 120, 5, wood[2]).rect(2, 93, 120, 1, wood[4]).rect(2, 97, 120, 1, wood[0])
    lay(cv, np.zeros((h, w)), [INK], alpha(bed.copy().outline()))
    cv.rect(6, 98, 112, 4, INK)
    cv.paste(bed, 0, 0)
    # 배춧잎 깔개. 뒤에서 앞으로, 양 끝에서 가운데로 겹친다
    for k, (a, b, c, ww, ramp, lit) in enumerate((
        ((48, 87), (26, 78), (9, 84), 6.0, OUTER, 0.02), ((75, 87), (97, 78), (114, 84), 6.0, OUTER, -0.12),
        ((48, 88), (26, 85), (8, 94), 6.4, OUTER, 0.10), ((75, 88), (97, 85), (115, 94), 6.4, OUTER, -0.05),
        ((54, 88), (36, 80), (25, 82), 6.0, MID, -0.04), ((69, 88), (87, 80), (98, 82), 6.0, MID, -0.14),
        ((54, 89), (36, 87), (25, 97), 6.8, MID, 0.04), ((69, 89), (87, 87), (98, 97), 6.8, MID, -0.10),
        ((59, 88), (48, 90), (43, 98.5), 6.8, MID, 0.06), ((64, 88), (75, 90), (81, 98.5), 6.8, MID, -0.08),
    )):
        frond(cv, a, b, c, ww, ramp, 4750 + k * 5, lit=lit, rib=0.18)
    # 방석이 된 속잎
    for k, (a, b, c, ww, lit) in enumerate((((61, 88), (49, 76), (41, 77), 6.4, 0.02), ((62, 88), (74, 76), (82, 77), 6.4, -0.08),
                                            ((61, 91), (49, 87), (39, 89), 6.0, 0.08), ((62, 91), (74, 87), (84, 89), 6.0, -0.04), ((61.5, 93), (61.5, 82), (61.5, 75), 8.4, 0.08))):
        frond(cv, a, b, c, ww, HEART, 4810 + k * 5, lit=lit, rib=0.22, sep=LEAF[1])
    return ink(cv)


def props() -> dict[str, Cv]:
    out = {"head0": head(False), "head1": head(True), "scarecrow": scarecrow(), "jar": jar(), "cart": cart(), "radish": radish(), "seat": seat()}
    return {f"cabbage_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 전투 배경

SEAM = 101


def smooth_line(pts: list[tuple[float, float]], seed: int, rough: float, wide: float = 14) -> np.ndarray:
    """점을 이은 능선. 모서리를 둥글리고 잔굴곡을 더한다"""
    i = np.arange(BW)
    line = np.interp(i, *zip(*pts))
    k = np.hanning(17) / np.hanning(17).sum()
    line = np.convolve(np.pad(line, 8, mode="edge"), k, "valid")
    x, _ = mesh(BW, 1)
    return line + (fbm(x, x * 0, wide, 9, seed, 3)[0] - 0.5) * rough


def sky(cv: Cv) -> None:
    x, y = mesh(BW, BH)
    n = fbm(x, y, 70, 7, 5000, 3)
    lay(cv, clean(np.clip(np.floor(y / 34 + (n - 0.5) * 2.0), 0, 1), 2), [STEEL[3], STEEL[4]])
    # 뭉게구름. 늦은 햇살을 받은 등은 희고 배는 잿빛이다
    r = rng(5001)
    for cx, by, wide, tall in ((86, 62, 70, 46), (196, 66, 52, 26), (448, 40, 46, 24), (14, 66, 40, 22)):
        blobs = []
        for k in range(17):
            u = r.uniform(-1, 1)
            peak = tall * (1 - abs(u) ** 1.6) * r.uniform(0.45, 1.0)
            rad = tall * r.uniform(0.20, 0.32) * (1.15 - abs(u) * 0.5)
            blobs.append((cx + u * wide * 0.9, by - peak + rad * 0.4, rad * 1.35, rad, r.uniform(-0.05, 0.10)))
        blobs.sort(key=lambda b: b[1])
        blobs += [(cx + u * wide + r.uniform(-5, 5), by - 3 + r.uniform(-3, 1.5), tall * r.uniform(0.2, 0.42), tall * r.uniform(0.12, 0.2), r.uniform(-0.14, -0.02)) for u in np.linspace(-0.95, 0.95, 7)]
        one = Cv(BW, BH)
        foliage(one, blobs, [IVORY[1], STEEL[3], IVORY[2], PAPER[3], IVORY[3], IVORY[3]], 5010 + cx, ragged=0.16, cell=(7, 6), rough=0.24, flat=0.7)
        cv.paste(one, 0, 0)


def range_(cv: Cv, line: np.ndarray, seed: int, cols: list[str], mist: float) -> None:
    x, y = mesh(BW, BH)
    depth = y - np.round(line)[None, :]
    slope = np.gradient(np.convolve(np.pad(line, 6, mode="edge"), np.ones(13) / 13, "valid"))[None, :]
    n = fbm(x + depth * 0.7, y, 8, 12, seed, 3)
    lev = np.where(n - slope * 0.35 > 0.56, 2, np.where(n < 0.36, 0, 1))
    lev = np.where(depth + (n - 0.5) * 12 > mist, 2, lev)
    lay(cv, clean(lev.astype(float), 3), cols, depth >= 0)


class Hill:
    """계단밭 언덕. 단마다 배추가 줄지어 앉은 위쪽 띠와 막돌 축대가 번갈아 온다"""

    def __init__(self, cx: float, tiers: list[tuple[float, float, float, float]], seed: int):
        # (축대 윗선 y, 왼쪽 폭, 오른쪽 폭, 축대 높이). 뒤에서 앞으로. 좌우 폭을 다르게 주어 층층 케이크처럼 보이지 않게 한다
        self.cx, self.tiers, self.seed = cx, tiers, seed

    def rim(self, k: int) -> np.ndarray:
        """k번째 단의 축대 윗선. 언덕이 둥글어 양 끝이 살짝 올라간다"""
        top, lw, rw, _ = self.tiers[k]
        i = np.arange(BW, dtype=float)
        s = np.where(i < self.cx, (i - self.cx) / lw, (i - self.cx) / rw)
        x, _ = mesh(BW, 1)
        wob = (fbm(x, x * 0, 34, 9, self.seed + k, 2)[0] - 0.5) * 7
        return np.where(np.abs(s) <= 1, top - np.abs(s) ** 2.2 * 4.5 + wob, 999.0)

    def draw(self, cv: Cv) -> None:
        x, y = mesh(BW, BH)
        for k, (_, lw, rw, wall) in enumerate(self.tiers):
            near = (k + 1) / len(self.tiers)
            rim = np.round(self.rim(k))[None, :]
            deep = 4 + round(near * 5)
            s = np.where(x < self.cx, (x - self.cx) / lw, (x - self.cx) / rw)
            on = (np.abs(s) <= 1) & (rim < 900)
            # 위쪽 띠의 양 끝은 둥글게 말려 들어간다
            back = rim - deep * np.sqrt(np.clip(1 - np.abs(s) ** 6, 0, 1))
            n = fbm(x, y, 9, 3, self.seed + 40 + k, 2)
            lay(cv, clean((n > 0.5).astype(float)), [LEAF[2], LEAF[2]] if k == 0 else [DIRT[1], DIRT[2]], on & (y >= back) & (y < rim))
            # 배추 줄. 단의 선을 따라 앉고 가까울수록 굵다
            size = 2 + round(near * 2.2)
            rows = 2 if deep >= 6 else 1
            r = rng(self.seed + 60 + k)
            for row in range(rows):
                at = self.cx - lw + 2 + row * size * 0.5
                while at < self.cx + rw - 2:
                    i = int(round(at))
                    if 0 <= i < BW and rim[0, i] < 900:
                        by = int(rim[0, i]) - 1 - (rows - 1 - row) * max(2, size - 1)
                        dark = at > self.cx + rw * 0.25
                        a, b, c = (LEAF[1], LEAF[2], LEAF[3]) if dark else (LEAF[2], LEAF[3], LEAF[4])
                        cv.rect(i, by - size + 2, size, size - 1, b).rect(i, by, size, 1, a).rect(i, by - size + 1, max(1, size - 1), 1, c)
                        cv.px(i + size - 1, by - size + 2, a)
                        if size > 3:
                            cv.px(i + 1, by - size + 2, HEAL[3] if not dark else LEAF[4]).px(i + 1, by - 1, IVORY[3] if not dark else IVORY[2])
                    at += size + (1 if size < 4 or r.random() < 0.4 else 0)
            # 축대. 아래로 갈수록 그늘지고 오른쪽은 어둡다
            cell = 3.2 + near * 3.2
            j = [(rng(self.seed + 80 + k, q).random((64, 256)) - 0.5) * 0.7 for q in range(2)]
            tone = rng(self.seed + 80 + k, 3).random((64, 256))
            ci, cj, f1, f2, dx, dy = worley(x / cell, (y - rim) / (cell * 0.72) + 8.2, *j)
            lev = 3.0 + (tone[cj, ci] - 0.5) * 1.6 - (dx * 0.8 + dy) * 1.5 - np.clip(s, 0, 1) * 1.3 - np.clip((y - rim) / max(wall, 1), 0, 1.4) * 0.8
            lev = np.where(f2 - f1 < 0.15, np.minimum(lev, 1), lev)
            body = on & (y >= rim) & (y < BH)
            lay(cv, clean(np.clip(np.floor(lev), 0, 4)), [ROCK[1], HAIR[2], IVORY[0], IVORY[1], IVORY[2]], body & (y < rim + wall + 14))
            lay(cv, x * 0, [LEAF[1]], body & (y == rim) & (n > 0.42))
            # 축대 밑동의 덤불
            shrub = rim + wall + (fbm(x, x * 0, 5, 9, self.seed + 90 + k, 2) - 0.5) * 5
            lay(cv, clean((n > 0.52).astype(float)), [LEAF[1], LEAF[2]], body & (y >= shrub))
            # 잘린 듯한 양 끝을 덤불로 가린다
            for ex in (self.cx - lw, self.cx + rw):
                if 0 < ex < BW:
                    ey = float(rim[0, int(np.clip(ex + (2 if ex < self.cx else -2), 0, BW - 1))])
                    q = 3.5 + near * 4
                    tall = r.uniform(0.9, 1.7)
                    foliage(cv, [(ex + dx * q, ey + dy * q, q * w, q * w * h, b) for dx, dy, w, h, b in (
                        (0.0, -0.4 * tall, 1.15, tall, -0.05), (-0.8, 0.9, 1.0, 0.9, 0.0), (0.8, 1.0, 1.0, 0.9, -0.12), (0.0, 1.8, 1.3, 0.8, -0.08))],
                        [LEAF[0], LEAF[1], LEAF[2], LEAF[3]], self.seed + 120 + k * 3 + (ex > self.cx))


def trail(cv: Cv, pts: list[tuple[float, float, float]]) -> None:
    """왕이 단을 타고 넘어 내려온 자리에 마른 점액 길. (x, y, 폭)을 잇고 가까울수록 넓다"""
    x, y = mesh(BW, BH)
    at = np.linspace(0, len(pts) - 1, 400)
    k = np.hanning(61) / np.hanning(61).sum()
    px, py, pw = (np.convolve(np.pad(np.interp(at, np.arange(len(pts)), v), 30, mode="edge"), k, "valid") for v in zip(*pts))
    near = np.full(x.shape, 9.0)
    side = np.zeros(x.shape)
    for ax, ay, aw in zip(px, py, pw):
        q = np.hypot(x - ax, (y - ay) * 1.7) / aw
        side = np.where(q < near, (y - ay) / aw, side)
        near = np.minimum(near, q)
    # 군데군데 말라 끊겨야 개울로 보이지 않는다
    n = fbm(x, y, 4, 2, 5190, 2)
    lev = np.where((n > 0.56) & (side < 0.3), 1.0, 0.0)
    lay(cv, clean(lev), [STEEL[3], IVORY[3]], clean(((near < 1) & (n > 0.45)).astype(float)) > 0)


def house_snail(cv: Cv, x: int, y: int) -> None:
    """언덕 꼭대기의 왕달팽이. (x, y)는 발 가운데.
    왕과 싸울 때 같은 왕이 둘로 보이지 않게 먼 그림자로 눌러 그린다"""
    cv.grid(x - 17, y - 33, [
        "......................g...........",
        "......................y...........",
        "....................bbbbb.........",
        "...................lbbbbbn........",
        ".................llbbbbbbbnn......",
        "....................rtttr.........",
        "...................lbbbbbn........",
        ".................llbbbbbbbnn......",
        "...............llbbbbbbbbbbbnn....",
        "...................rttttttr.......",
        "...................rttttttr.......",
        ".................llbbbbbbbbbnn....",
        "...............llbbbbbbbbbbbbbnn..",
        ".............llbbbbbbbbbbbbbbbbbnn",
        ".www..www........rttttttttttr.....",
        ".wkw..wkw........rtttyyyytttr.....",
        ".www..www........rttykkkkyttr.....",
        "..s....s.........rttykyykyttr.....",
        "..s...ss.........rttykkkkyttr.....",
        "..ss..s..........rtttyyyytttr.....",
        "...syyys.......mmmmmmmmmmmmmmmm...",
        "..sssssss......dddddddddddddddd...",
        "..ssssssss....ssssssssssssssssd...",
        "..swwwwsss..ssssssssssssssssssss..",
        "...wwwwssssssssssssssssssssssssss.",
        "....wwsssssssssssssssssssssssssss.",
        ".....sddddddddddddddddddddddddddd.",
    ], {"g": PAPER[3], "y": PAPER[2], "l": NIGHT[4], "b": NIGHT[3], "n": NIGHT[2], "r": NIGHT[3], "t": NIGHT[4], "w": IVORY[3], "k": NIGHT[1],
        "s": STEEL[1], "d": STEEL[0], "m": STEEL[0]})


def lookout(cv: Cv, x: int, y: int) -> None:
    """원두막. (x, y)는 네 기둥 발치의 왼쪽 아래. 폭 58, 높이 62"""
    one = Cv(64, 70)
    wood = [DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
    gx, gy = mesh(64, 70)
    # 뒤쪽 기둥과 안쪽 그늘
    for px in (16, 45):
        one.rect(px, 26, 2, 40, wood[1])
    one.rect(11, 24, 42, 5, HAIR[0])
    # 앞쪽 기둥, 사다리
    for px in (9, 52):
        one.rect(px, 24, 3, 45, wood[2]).rect(px, 24, 1, 45, wood[4]).rect(px + 2, 24, 1, 45, wood[0])
    one.line([(12, 60), (17, 48)], wood[1]).line([(51, 60), (46, 48)], wood[1])
    for px in (28, 35):
        one.line([(px - 3, 69), (px, 45)], wood[3], 1).line([(px - 2, 69), (px + 1, 45)], wood[1], 1)
    for j in range(5):
        one.rect(26 + round((4 - j) * 0.6), 49 + j * 4, 8, 1, wood[4]).rect(26 + round((4 - j) * 0.6), 50 + j * 4, 8, 1, wood[0])
    # 마루와 난간
    one.rect(5, 44, 54, 4, wood[2]).rect(5, 44, 54, 1, wood[4]).rect(5, 47, 54, 1, wood[0])
    for px in range(9, 57, 6):
        one.px(px, 45, wood[1]).px(px, 46, wood[1])
    one.rect(7, 36, 18, 1, wood[4]).rect(7, 37, 18, 1, wood[1]).rect(39, 36, 18, 1, wood[4]).rect(39, 37, 18, 1, wood[1])
    for px in (14, 19, 24, 40, 45):
        one.rect(px, 37, 1, 7, wood[3])
    # 마루에 놓인 배추 바구니
    small_head(one, 44, 43, 6, 6, 5410)
    small_head(one, 49, 43.5, 6, 7, 5420)
    one.rect(40, 41, 13, 3, PAPER[1]).rect(40, 41, 13, 1, PAPER[3]).rect(40, 43, 13, 1, DIRT[1])
    # 초가지붕
    s = (gx - 31) / 30
    a = np.clip(np.abs(s), 0, 1)
    crown = 2 + 22 * (1 - (1 - a**1.9) ** 0.62)
    jag = (fbm(gx, gx * 0, 1.4, 9, 5401, 1) - 0.5) * 4
    bot = 24 + 3 * a**2 + jag
    straw = vnoise(s * 9 / (0.5 + 0.5 * np.clip(gy / 24, 0, 1)) + 20, gy / 9, rng(5402).random((64, 64)))
    lev = 3.7 - s * 1.1 - gy / 24 * 1.0 + (straw - 0.5) * 2.6
    for yy in (10, 17):
        d = gy - yy - 3 * a**2
        lev = np.where((d >= 0) & (d < 1.3), lev - 1.5, lev)
    lev = np.where(gy > bot - 3, lev - 1.0, lev)
    roof = (np.abs(s) < 1) & (gy >= crown) & (gy < bot)
    lay(one, clean(np.clip(np.floor(lev), 0, 5)), STRAW, roof)
    one.poly([(28, 3), (27, 0), (30, 1), (31, 0), (33, 1), (35, 0), (34, 3)], PAPER[2])
    paste_in(cv, one, x, y - 69)


def yard_wear() -> np.ndarray:
    """1에 가까울수록 사람이 다녀 배추 없이 다져진 마당"""
    x, _ = mesh(BW, BH)
    u, v, y = ground_uv()
    n = fbm(u, v, 20, 5, 5201, 3) - 0.5
    return 1.0 - np.abs((x - 240) / 200) ** 3 - np.clip((172 - y) / 60, 0, 9) ** 3 - np.clip((y - 172) / 110, 0, 9) ** 3 + n * 0.35


def ground(cv: Cv) -> np.ndarray:
    """한 점으로 모이는 이랑. 가운데 마당은 다져져 결만 남는다"""
    x, _ = mesh(BW, BH)
    u, v, y = ground_uv()
    wear = yard_wear()
    n = fbm(u, v, 16, 4, 5210, 3)
    row = np.mod((u + (fbm(u, v, 30, 9, 5211, 2) - 0.5) * 6) / 21 + 0.5, 1)
    calm = np.clip(wear * 2.2, 0, 1)
    ridge = np.where(row < 0.26, 0.0, np.where(row < 0.52, 2.0, 1.4))
    lev = ridge * (1 - calm) + 1.5 * calm + (n - 0.5) * (1.6 + calm * 0.3)
    lev = np.where(y < SEAM + 5, lev - 0.6, lev)
    lay(cv, clean(np.clip(np.floor(lev), 0, 2), 3), [HAIR[2], DIRT[2], DIRT[2]], y >= SEAM - 3)
    # 마당의 밝은 흙과 옅은 이랑 자국
    d = fbm(u, v, 22, 3, 5212, 3)
    lay(cv, x * 0, [DIRT[3]], clean(((d > 0.60) & (calm > 0.55) & (y > 108)).astype(float), 3) > 0)
    lay(cv, x * 0, [HAIR[2]], clean(((d < 0.36) & (row < 0.42) & (calm > 0.5)).astype(float), 3) > 0)
    return wear


def crops(cv: Cv, wear: np.ndarray) -> None:
    """이랑마다 앉은 배추. 멀면 작은 포기, 가까우면 큰 포기. 뒤에서 앞으로 그린다"""
    r = rng(5300)
    stock = {}
    d = 51.0
    while d < 215:
        y = 52 + d
        s = d / 188
        half = 240 / d * 100 + 20
        for k in range(-int(half // 21) - 1, int(half // 21) + 2):
            px, py = 240 + (k * 21 + 10 + r.uniform(-1.5, 1.5)) * d / 100, y + r.uniform(-0.8, 0.8)
            ix, iy = int(np.clip(px, 0, BW - 1)), int(np.clip(py, 0, BH - 1))
            if wear[iy, ix] > 0.05 or r.random() < 0.04 or (d > 150 and not 78 < px < 402):
                continue
            size = round(s * 1.1, 2)
            key = (size, int(r.integers(3)))
            if key not in stock:
                one = Cv(math.ceil(36 * size) + 4, math.ceil(30 * size) + 4)
                cabbage(one, one.w / 2 - 0.5, one.h - 3, size, 5310 + key[1] * 40)
                # 멀리 있는 작은 포기에 선을 두르면 단추처럼 도드라진다
                stock[key] = one.outline(LEAF[0]) if size > 0.55 else one
            one = stock[key]
            if -one.w / 2 < px < BW + one.w / 2 and py - one.h + 3 < BH:
                paste_in(cv, one, round(px - one.w / 2), round(py - one.h + 3))
        d += 4.0 + d * 0.125


def scatter(cv: Cv, wear: np.ndarray) -> None:
    """마당의 잡풀, 자갈, 떨어진 잎. 가운데로 갈수록 드물다"""
    r = rng(5350)
    for _ in range(230):
        px, py = int(r.integers(4, BW - 8)), int(r.integers(108, BH - 4))
        w, s = wear[py, px], (py - 60) / 60
        if w < 0.05 or r.random() < w * 1.05:
            continue
        if r.random() < 0.72:
            for k in range(max(1, round(s * 1.6))):
                weed(cv, px + k * 3, py - (k % 2), k + px, (GRASS[4], GRASS[3], GRASS[1]))
        else:
            k = max(1, round(s))
            cv.oval(px, py, k * 2 + 2, k + 1, HAIR[2]).oval(px, py - 1, k * 2 + 1, k + 1, IVORY[0]).rect(px + 1, py - 1, k, 1, IVORY[1])


def bg() -> Cv:
    cv = Cv(BW, BH)
    sky(cv)
    range_(cv, smooth_line([(0, 60), (60, 72), (130, 62), (180, 70), (230, 58), (300, 60), (480, 66)], 5020, 8), 5021, [STEEL[2], NIGHT[4], STEEL[3]], 22)
    range_(cv, smooth_line([(0, 74), (70, 82), (140, 76), (200, 82), (260, 72), (480, 80)], 5030, 6), 5031, [TEAL[0], LEAF[1], LEAF[2]], 60)
    main_hill = Hill(338, [(37, 38, 28, 5), (47, 56, 66, 6), (56, 100, 74, 6), (67, 118, 118, 7), (78, 170, 150, 8), (91, 212, 160, 9)], 5100)
    main_hill.draw(cv)
    trail(cv, [(334, 37, 1.0), (326, 46, 1.1), (340, 56, 1.3), (366, 64, 1.5), (358, 74, 1.8), (322, 82, 2.1), (314, 91, 2.4), (338, 101, 2.8)])
    left = Hill(40, [(80, 74, 74, 7), (93, 104, 112, 8)], 5150)
    left.draw(cv)
    house_snail(cv, 340, 38)
    lookout(cv, 48, 90)
    wear = ground(cv)
    scatter(cv, wear)
    crops(cv, wear)
    # 앞쪽 양 귀퉁이에 걸친 큰 배추와 김장독
    for px, py, size, seed in ((8, 218, 1.35, 5501), (30, 249, 1.9, 5502), (470, 222, 1.35, 5504), (474, 252, 1.8, 5503)):
        big = Cv(76, 64)
        cabbage(big, 38, 58, size, seed)
        paste_in(cv, big.outline(LEAF[0]), px - 38, py - 58)
    paste_in(cv, jar(), 428, 206)
    return cv


# ---------------------------------------------------------------- 예시 지도와 검사

def cell(name: str, i: int, j: int, fw: int, fh: int) -> Image.Image:
    return Image.open(OUT / name).convert("RGBA").crop((i * fw, j * fh, (i + 1) * fw, (j + 1) * fh))


def demo(ts: dict[str, Cv], ps: dict[str, Cv]) -> Cv:
    """20x15칸 예시 지도. FieldScene.paintMap과 같은 순서로 깐다"""
    plan = ["####################", "####################", "#######......#######", "#####..........#####", "####............####", "###..............###", "##...............###",
            "##.......##.......##", "##......####......##", "##................##", "##.................#", "###.......##......##", "####.....####....###", "####################", "####################"]
    ch, cw = len(plan), len(plan[0])
    lane_ = [(9, 5), (9, 6), (8, 6), (7, 7), (6, 7), (6, 8), (6, 9), (7, 10), (7, 11), (7, 12)]
    way = {(i + k, j) for i, j in lane_ for k in (0, 1)} | {(i, 10) for i in range(8, 16)} | {(15, 9), (15, 8), (16, 8), (15, 11), (15, 12)}
    solid = lambda i, j: not (0 <= i < cw and 0 <= j < ch) or plan[j][i] == "#"
    way = {p for p in way if not solid(*p)}
    r = rng(5900)
    cv = Cv(cw * T, ch * T)
    dark = Image.new("RGBA", cv.im.size, (0, 0, 0, 0))
    for j in range(ch):
        for i in range(cw):
            if solid(i, j):
                name = f"base{r.integers(3)}" if not solid(i, j + 1) else f"face{r.integers(3)}" if not solid(i, j + 2) else f"top{r.integers(2)}"
            elif (i, j) in way:
                near = [(i, j - 1), (i + 1, j), (i, j + 1), (i - 1, j)]
                mask = sum(1 << k for k, p in enumerate(near) if p not in way and not solid(*p))
                name = f"edge{mask}" if mask else f"path{r.integers(4)}"
            else:
                name = f"extra{r.integers(2)}" if r.random() < 0.07 else f"floor{r.integers(6)}"
            cv.paste(ts[f"cabbage_{name}"], i * T, j * T)
            if not solid(i, j):
                for hit, box in ((solid(i, j - 1), (T, 5)), (solid(i - 1, j), (2, T))):
                    if hit:
                        dark.paste((24, 16, 16, 82), (i * T, j * T, i * T + box[0], j * T + box[1]))
    cv.im.alpha_composite(dark)
    put = [(ps[f"cabbage_{n}"].im, i, j) for n, i, j in (
        ("seat", 9.5, 4), ("head0", 5, 4), ("head1", 6, 5), ("head0", 4, 6), ("scarecrow", 13, 6), ("jar", 14, 4), ("jar", 15, 5), ("cart", 12, 8), ("radish", 13, 9), ("head0", 3, 9),
        ("head1", 3, 11), ("head0", 4, 10), ("scarecrow", 5, 11), ("jar", 17, 10), ("radish", 16, 12), ("head0", 14, 12), ("head0", 17, 8))]
    field = Image.open(OUT / "heroes_field.png").convert("RGBA")
    put += [(field.crop((0, k * 144, 48, k * 144 + 48)), i, j) for k, (i, j) in enumerate(((9, 9), (7, 9), (6, 11), (10, 11)))]
    put += [(cell("mobs_cabbage.png", 0, k, 48, 48), i, j) for k, (i, j) in enumerate(((5, 8), (12, 10), (15, 7), (16, 11)))]
    for im, i, j in sorted(put, key=lambda q: q[2]):
        px, py = round(i * T + 12), j * T + 21
        if im.size == (48, 48):
            shade_oval(cv, px, py, 18, 6)
            py += 3
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - im.width // 2, py - im.height + 1)
    king = Cv(128, 112).paste(cell("boss_snailking.png", 0, 0, 128, 112), 0, 0)
    paste_in(cv, king, round(9.5 * T + 12) - 64, 5 * T + 21 - 110)
    return cv


def battle(back: Cv, king: bool) -> Cv:
    cv = back.copy()
    who = [("heroes_battle.png", 0, k, 64, px, py) for k, (px, py) in enumerate(((198, 156), (206, 216), (140, 140), (148, 200)))]
    who += [("boss_snailking.png", 0, 0, 128, 320, 206)] if king else [("mobs_cabbage.png", 0, k, 48, px, py) for k, px, py in ((0, 280, 150), (1, 276, 214), (2, 340, 142), (3, 336, 196))]
    for name, i, j, f, px, py in sorted(who, key=lambda q: q[5]):
        shade_oval(cv, px, py, 26 if f < 100 else 90, 8)
        one = cell(name, i, j, f, 112 if f == 128 else f)
        cv.paste(one, px - f // 2, py - {64: 61, 48: 45, 128: 109}[f])
    return cv


def main() -> None:
    ts, ps, back = tiles(), props(), bg()
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(atlas(ts, width=264)[0], out / "tiles.png", 4, bg="#ffffff")
        preview(atlas(ps, width=160)[0], out / "props.png", 6)
        preview(back.im, out / "bg.png", 3)
        preview(battle(back, False).im, out / "battle.png", 3)
        preview(battle(back, True).im, out / "battle_king.png", 3)
        preview(demo(ts, ps).im, out / "map.png", 3)
    want = {f"cabbage_{k}{i}" for k, n in IDS for i in range(n)} | {f"cabbage_edge{i}" for i in range(1, 16)}
    if want != set(ts):
        raise ValueError(f"타일 이름이 규격과 다름 {want ^ set(ts)}")
    for n, c in ts.items():
        if not alpha(c).all() or (c.w, c.h) != (T, T):
            raise ValueError(f"타일 {n}: 빈 픽셀 또는 크기 오류")
    if {n: (c.w, c.h) for n, c in ps.items()} != {f"cabbage_{n}": size for n, size in SIZES.items()}:
        raise ValueError("소품 이름 또는 크기가 규격과 다름")
    for n, c in ps.items():
        ys = np.nonzero(alpha(c).any(1))[0]
        if len(ys) == 0 or c.h - 1 - ys[-1] > 2:
            raise ValueError(f"소품 {n}: 비었거나 아래 여백이 2px 초과")
        if clipped(c):
            raise ValueError(f"소품 {n}: 캔버스 끝에서 잘림")
    if not alpha(back).all() or (back.w, back.h) != (BW, BH):
        raise ValueError("bg_cabbage: 빈 픽셀 또는 크기 오류")
    flat_top(back, "bg_cabbage")
    tim, tpos = atlas(ts, width=264, pad=1)
    pim, ppos = atlas(ps, width=160, pad=1)
    for im, n in ((tim, "tiles_cabbage"), (pim, "props_cabbage"), (back.im, "bg_cabbage")):
        check(im, n)
    save(tim, "tiles_cabbage.png", tpos)
    save(pim, "props_cabbage.png", ppos)
    save(back.im, "bg_cabbage.png")


if __name__ == "__main__":
    main()
