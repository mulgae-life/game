"""사냥터 타일, 소품, 전투 배경을 그린다.

실행: python3 tools/art/world.py [미리보기 폴더]
- 출력: public/assets/의 tiles·props(png, json)와 bg_field·bg_cave·bg_den(png)
- 미리보기 폴더를 주면 확대 그림과 예시 지도를 그곳에 저장
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Callable

import numpy as np
from PIL import Image

from pix import INK, PAL, Cv, atlas, off_palette, preview, rgba, save

T = 24
GRASS, LEAF, DIRT, ROCK = PAL["grass"], PAL["leaf"], PAL["dirt"], PAL["rock"]
STEEL, LACQ, BRASS, RED = PAL["steel"], PAL["lacquer"], PAL["brass"], PAL["red"]
BLUE, TEAL, IVORY, PURPLE = PAL["blue"], PAL["teal"], PAL["ivory"], PAL["purple"]
FIRE, FOXF, PAPER, HAIR = PAL["fire"], PAL["foxfire"], PAL["paper"], PAL["hair"]
NIGHT = PAL["night"]

# 어두운 색에서 밝은 색 순서로 섞어 만든 지형용 색 단계
CLIFF_R = [ROCK[0], ROCK[1], ROCK[2], ROCK[3], ROCK[4], ROCK[5]]
CAVE_R = [INK, ROCK[0], ROCK[1], ROCK[2], ROCK[3], ROCK[4]]
DEN_R = [INK, PURPLE[0], PURPLE[1], STEEL[1], IVORY[0], IVORY[1]]
DEN_FLOOR = [INK, PURPLE[0], HAIR[1], HAIR[2], IVORY[0], IVORY[1]]
CAVE_TOP = [INK, INK, ROCK[0], ROCK[0], ROCK[1], ROCK[1]]
DEN_TOP = [INK, INK, PURPLE[0], PURPLE[0], PURPLE[0], PURPLE[1]]


# ---------------------------------------------------------------- 공통 계산

def rng(*seed: int) -> np.random.Generator:
    return np.random.default_rng(list(seed))


def mesh(w: int, h: int) -> tuple[np.ndarray, np.ndarray]:
    y, x = np.mgrid[0:h, 0:w]
    return x.astype(float), y.astype(float)


def vnoise(u: np.ndarray, v: np.ndarray, tab: np.ndarray) -> np.ndarray:
    """표 크기를 주기로 반복하는 값 잡음"""
    q, p = tab.shape
    iu, iv = np.floor(u).astype(int), np.floor(v).astype(int)
    fu, fv = u - iu, v - iv
    fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
    a, b = tab[iv % q, iu % p], tab[iv % q, (iu + 1) % p]
    c, d = tab[(iv + 1) % q, iu % p], tab[(iv + 1) % q, (iu + 1) % p]
    return (a * (1 - fu) + b * fu) * (1 - fv) + (c * (1 - fu) + d * fu) * fv


def fbm(x: np.ndarray, y: np.ndarray, cx: float, cy: float, seed: int, octaves: int = 2) -> np.ndarray:
    """0~1 범위의 겹친 잡음. 주기는 64칸이라 배경과 소품에만 쓴다"""
    out, amp, tot = np.zeros_like(x), 1.0, 0.0
    for o in range(octaves):
        out += amp * vnoise(x / cx * 2**o, y / cy * 2**o, rng(seed, o).random((64, 64)))
        tot += amp
        amp *= 0.5
    return out / tot


def worley(u: np.ndarray, v: np.ndarray, jx: np.ndarray, jy: np.ndarray):
    """돌덩이 나누기. 칸 번호, 가장 가까운 두 중심까지의 거리, 중심에서의 변위"""
    q, p = jx.shape
    iu, iv = np.floor(u).astype(int), np.floor(v).astype(int)
    f1, f2 = np.full(u.shape, 9.0), np.full(u.shape, 9.0)
    ci, cj = np.zeros(u.shape, int), np.zeros(u.shape, int)
    dx, dy = np.zeros(u.shape), np.zeros(u.shape)
    for oj in range(-2, 3):
        for oi in range(-2, 3):
            i, j = iu + oi, iv + oj
            ex = u - (i + 0.5 + jx[j % q, i % p])
            ey = v - (j + 0.5 + jy[j % q, i % p])
            d = np.hypot(ex, ey)
            near = d < f1
            f2 = np.where(near, f1, np.minimum(f2, d))
            f1 = np.where(near, d, f1)
            ci, cj = np.where(near, i % p, ci), np.where(near, j % q, cj)
            dx, dy = np.where(near, ex, dx), np.where(near, ey, dy)
    return ci, cj, f1, f2, dx, dy


def clean(lev: np.ndarray, passes: int = 1) -> np.ndarray:
    """상하좌우에 같은 단계가 하나도 없는 외톨이 픽셀을 이웃 값으로 바꾼다"""
    lev = lev.copy()
    h, w = lev.shape
    for _ in range(passes):
        src = lev.copy()
        for y in range(h):
            for x in range(w):
                nb = [src[j, i] for i, j in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)) if 0 <= i < w and 0 <= j < h]
                if src[y, x] not in nb:
                    lev[y, x] = sorted(nb)[len(nb) // 2]
    return lev


def lay(cv: Cv, lev: np.ndarray, ramp: list[str], mask: np.ndarray | None = None, x: int = 0, y: int = 0) -> Cv:
    """단계 배열을 색으로 바꿔 캔버스에 얹는다"""
    idx = np.clip(np.floor(lev).astype(int), 0, len(ramp) - 1)
    arr = np.array([rgba(c) for c in ramp], dtype=np.uint8)[idx]
    if mask is not None:
        arr[~mask] = 0
    return cv.paste(Image.fromarray(arr, "RGBA"), x, y)


def alpha(cv: Cv) -> np.ndarray:
    return np.array(cv.im)[:, :, 3] > 0


# ---------------------------------------------------------------- 타일

def rim(n: int = T, reach: int = 4) -> np.ndarray:
    """타일 가장자리 0, 안쪽 1. 가장자리는 모든 변종이 같은 값을 쓰게 한다"""
    x, y = mesh(n, n)
    d = np.minimum(np.minimum(x, n - 1 - x), np.minimum(y, n - 1 - y))
    return np.clip(d / reach, 0, 1)


def tile_noise(cells: int, common: int, var: int) -> np.ndarray:
    x, y = mesh(T, T)
    u, v = x * cells / T, y * cells / T
    # 공통 무늬는 약하게 눌러 24px마다 같은 얼룩이 되풀이되지 않게 한다
    a = 0.5 + (vnoise(u, v, rng(common).random((cells, cells))) - 0.5) * 0.35
    b = vnoise(u, v, rng(common, var + 1).random((cells, cells)))
    w = rim()
    return a * (1 - w) + b * w


def spots(seed: int, n: int, lo: int, hi: int, gap: float) -> list[tuple[int, int]]:
    """서로 gap 이상 떨어진 자리 고르기"""
    r, out = rng(seed), []
    for _ in range(400):
        p = (int(r.integers(lo, hi)), int(r.integers(lo, hi)))
        if all(math.hypot(p[0] - q[0], p[1] - q[1]) >= gap for q in out):
            out.append(p)
        if len(out) == n:
            break
    return out


# 풀잎 모양. l 밝은 잎, m 중간, d 뿌리 그늘
TUFTS = [
    ["l..", "ml.", ".md"],
    ["..l", ".lm", "dm."],
    ["l.l", "mlm", ".d."],
    [".l", "lm", "d."],
    ["l.", "m.", "dd"],
]


def tuft(cv: Cv, x: int, y: int, k: int, lo: int = 1, hi: int = 4) -> None:
    cv.grid(x, y, TUFTS[k % len(TUFTS)], {"l": GRASS[hi], "m": GRASS[hi - 1], "d": GRASS[lo]})


def grass(var: int) -> Cv:
    cv = Cv(T, T)
    n = tile_noise(4, 11, var)
    bias = [0, 0, 0, 0, -0.10, 0.09][var % 6] * rim()
    lev = 1.0 + (n + bias > 0.30) + (n + bias > 0.70)
    lay(cv, clean(lev, 2), GRASS)
    # 가장자리를 넘지 않는 풀잎만 찍어 어느 변종과 붙어도 잘린 잎이 없다
    for i, (x, y) in enumerate(spots(100 + var, 11, 0, T - 2, 4.6)):
        tuft(cv, x, y, i + var, hi=4 if i % 3 == 0 else 3)
    return cv


def flower(var: int) -> Cv:
    cv = grass(var)
    pet, core, shade = [(IVORY[3], BRASS[2], IVORY[1]), (PURPLE[3], BRASS[3], PURPLE[2])][var]
    for i, (x, y) in enumerate(spots(140 + var, 4, 2, T - 6, 6.5)):
        cv.dots([(x + 1, y + 3), (x + 1, y + 4), (x + 2, y + 4)], GRASS[0])
        if i % 2 == 0:
            cv.dots([(x + 1, y), (x, y + 1), (x + 2, y + 1)], pet).px(x + 1, y + 2, shade).px(x + 1, y + 1, core)
        else:
            cv.dots([(x, y + 1), (x + 1, y + 1)], pet).px(x + 1, y + 2, shade)
    return cv


def pebble(cv: Cv, x: int, y: int, ramp: list[str], big: bool = False) -> None:
    if big:
        cv.grid(x, y, [".ll.", "lmmd", "mmdd", ".kk."], {"l": ramp[3], "m": ramp[2], "d": ramp[1], "k": ramp[0]})
    else:
        cv.grid(x, y, ["lm", "md"], {"l": ramp[3], "m": ramp[2], "d": ramp[0]})


def path(var: int, plain: bool = False) -> Cv:
    cv = Cv(T, T)
    n = tile_noise(3, 23, var)
    lay(cv, clean(1.0 + (n > 0.10) + (n > 0.66), 2), [ROCK[2], HAIR[2], DIRT[2], DIRT[3]])
    r = rng(230 + var)
    for i, (x, y) in enumerate(spots(231 + var, 4, 1, T - 6, 7)):
        if i == 0 and not plain:
            pebble(cv, x, y, [ROCK[1], DIRT[2], DIRT[3], DIRT[4]], big=var % 2 == 1)
        elif i == 1 and not plain:
            pebble(cv, x, y, [HAIR[2], DIRT[2], DIRT[3], DIRT[4]])
        else:
            ln = int(r.integers(3, 6))
            cv.line([(x, y), (x + ln, y)], HAIR[2]).line([(x + 1, y + 1), (x + ln - 1, y + 1)], DIRT[3])
    if var >= 2 and not plain:
        x, y = spots(260 + var, 1, 3, T - 6, 1)[0]
        tuft(cv, x, y, 2, 1, 3)
    return cv


# 모서리에 뾰족한 귀가 남지 않는 시드
EDGE_SEED = 637


def path_edge(mask: int) -> Cv:
    """풀밭과 닿는 쪽이 풀로 덮인 흙길. mask 1 위, 2 오른쪽, 4 아래, 8 왼쪽"""
    cv, g = path(mask % 4, plain=True), grass(mask % 6)
    x, y = mesh(T, T)
    n = tile_noise(6, EDGE_SEED, mask)
    wob = 3.0 + (n - 0.5) * 9
    near = np.full(x.shape, 99.0)
    for bit, d in ((1, y), (2, T - 1 - x), (4, T - 1 - y), (8, x)):
        if mask & bit:
            near = np.minimum(near, d)
    # 두 변이 만나는 모서리는 둥글린다
    for bits, (cx, cy) in ((3, (16, 7)), (6, (16, 16)), (12, (7, 16)), (9, (7, 7))):
        if mask & bits == bits:
            out = (np.sign(cx - 11) * (x - cx) > 0) & (np.sign(cy - 11) * (y - cy) > 0)
            near = np.where(out, np.minimum(near, 8 - np.hypot(x - cx, y - cy)), near)
    over = clean((near < wob).astype(float)) > 0
    arr, top = np.array(cv.im), np.array(g.im)
    arr[over] = top[over]
    lip = ~over & (np.roll(over, 1, 0) | np.roll(over, 1, 1)) & (x > 0) & (y > 0)
    cv.im = Image.fromarray(arr, "RGBA")
    return lay(cv, x * 0, [DIRT[1]], lip)


def rock_field(w: int, h: int, cw: float, ch: float, common: int, var: int, shared_rows: tuple[int, ...]):
    """이어 붙는 돌결. 0번 열과 shared_rows의 돌은 모든 변종이 같다"""
    p, q = round(w / cw), round(h / ch)
    def table(k: int) -> np.ndarray:
        a, b = rng(common, k).random((q, p)), rng(common, k, var + 1).random((q, p))
        keep = np.zeros((q, p), bool)
        keep[:, 0] = True
        for s in shared_rows:
            keep[s % q, :] = True
        return np.where(keep, a, b)
    x, y = mesh(w, h)
    ci, cj, f1, f2, dx, dy = worley(x / cw + 0.5, y / ch + 0.5, (table(0) - 0.5) * 0.9, (table(1) - 0.5) * 0.8)
    return table(2)[cj, ci], f2 - f1, dx, dy


def rock_levels(tone, edge, dx, dy, crack: float = 0.09, spread: float = 2.2, slope: float = 1.5) -> np.ndarray:
    """돌마다 밝기를 달리하고 왼쪽 위 면을 밝게, 오른쪽 아래 면을 어둡게"""
    lev = 2.6 + (tone - 0.5) * spread - (dx * 0.8 + dy * 1.0) * slope
    return np.where(edge < crack, 0.6, np.clip(lev, 1, 5))


def wall_top(var: int, kind: str) -> Cv:
    cv = Cv(T, T)
    tone, edge, dx, dy = rock_field(T, T, 8, 8, {"cliff": 31, "c": 32, "d": 33}[kind], var, (0,))
    if kind != "cliff":
        return lay(cv, clean(rock_levels(tone, edge, dx, dy)), CAVE_TOP if kind == "c" else DEN_TOP)
    # 벽면보다 한 단계 어둡게 하고 돌 틈을 풀로 메운다
    lay(cv, clean(rock_levels(tone, edge, dx, dy, spread=1.6)), [INK, ROCK[0], ROCK[1], ROCK[1], ROCK[2], ROCK[3]])
    n = tile_noise(3, 35, var)
    moss = (edge < 0.10 + tone * 0.22) | (n > 0.66)
    lay(cv, clean((n > 0.34) + (n > 0.74).astype(float)), GRASS, moss)
    for i, (x, y) in enumerate(spots(350 + var, 10, 0, T - 3, 4)):
        if moss[y + 1, x + 1]:
            tuft(cv, x, y, i, 0, 3)
    return cv


def wall_column(var: int, kind: str) -> tuple[Cv, Cv]:
    """벽 두 칸(24x48)을 한 번에 그려 위아래 칸으로 나눈다"""
    h = T * 2
    ramp = {"cliff": CLIFF_R, "c": CAVE_R, "d": DEN_R}[kind]
    base = {"cliff": 41, "c": 42, "d": 43}[kind]
    cv = Cv(T, h)
    tone, edge, dx, dy = rock_field(T, h, 8, 12, base, var, (2,))
    x, y = mesh(T, h)
    lev = rock_levels(tone, edge, dx, dy, slope=1.1 if kind == "d" else 1.5) - (0.35 if kind == "d" else 0)
    lev = lev + np.interp(y, [0, 8, 24, 40, 48], [0.7, 0.45, 0.0, -0.8, -1.2])
    lev = np.where(edge < 0.09, np.minimum(lev, 0.9), np.maximum(lev, 1))
    lay(cv, clean(np.clip(np.floor(lev), 0, 5)), ramp)

    # 윗입술: 양 끝 높이를 고정해 이웃 칸과 이어진다
    r = rng(base, 7, var)
    lip = [3] + [int(v) for v in r.integers(2, 6, 7)] + [3]
    top = np.round(np.interp(np.arange(T), np.linspace(0, T, 9), lip)).astype(int)
    for i in range(T):
        t = int(top[i])
        if kind == "cliff":
            jag = t + (1 if (i * 7 + var * 3) % 5 < 2 else 0)
            cv.rect(i, 0, 1, jag, GRASS[2]).px(i, 0, GRASS[3]).px(i, jag - 1, GRASS[3 if i % 3 else 4])
            cv.rect(i, jag, 1, 2, ROCK[0])
        else:
            hi = ramp[5] if (i + var) % 7 < 5 else ramp[4]
            cv.rect(i, 0, 1, max(1, t - 2), ramp[1]).px(i, max(1, t - 2), hi).px(i, max(1, t - 2) + 1, ramp[4])

    # 발치: 구른 돌과 바닥에 드리운 그늘
    floor = {"cliff": [GRASS[0], GRASS[0], GRASS[1], GRASS[1]], "c": [INK, ROCK[0], ROCK[0], ROCK[1]],
             "d": [INK, PURPLE[0], PURPLE[0], HAIR[1]]}[kind]
    foot = [42] + [int(v) for v in r.integers(40, 45, 5)] + [42]
    bot = np.round(np.interp(np.arange(T), np.linspace(0, T, 7), foot)).astype(int)
    for i in range(T):
        for j in range(int(bot[i]), h):
            k = j - int(bot[i])
            cv.px(i, j, floor[0 if k == 0 else 1 if j < 45 else 2 if j < 47 else 3])
    for bx, big in ((int(r.integers(1, 9)), True), (int(r.integers(12, 20)), False)):
        pebble(cv, bx, 41 if big else 43, [ramp[0], ramp[1], ramp[2], ramp[4]], big=big)
    if kind == "cliff":
        for i, bx in enumerate((1, 6, 11, 16, 20)):
            tuft(cv, bx + var % 2, 44 + (i + var) % 2, i + var, 0, 3)
    up, dn = Cv(T, T), Cv(T, T)
    up.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    dn.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return up, dn


def cave_floor(var: int, kind: str) -> Cv:
    cv = Cv(T, T)
    den = kind == "d"
    ramp = [PURPLE[0], HAIR[1], PURPLE[1], IVORY[0]] if den else [ROCK[0], ROCK[1], ROCK[2], ROCK[3]]
    tone, edge, dx, dy = rock_field(T, T, 8, 8, 54 if den else 53, var, (0,))
    worn = tile_noise(6, 55, var)
    # 낮은 대비의 울퉁불퉁한 바닥. 틈은 군데군데 끊어 판석처럼 보이지 않게 한다
    lev = 1.0 + ((tone > 0.70) if den else ((dx * 0.8 + dy < -0.16) & (tone > 0.45)))
    lev = np.where((edge < 0.10) & (worn > 0.47), 0, lev)
    lay(cv, clean(lev, 2), ramp)
    if den:
        lay(cv, tone * 0, [HAIR[2]], (dx * 0.8 + dy < -0.40) & (tone > 0.5) & (edge > 0.1) & (edge < 0.4))
    for i, (x, y) in enumerate(spots(530 + var + 20 * den, 3, 1, T - 6, 8)):
        if i == 0 or (i == 1 and var % 2):
            pebble(cv, x, y, [ramp[0], ramp[1], ramp[2] if not den else HAIR[2], ramp[3]], big=(i + var) % 3 == 0)
    if var == 5:
        # 고인 물
        water = [STEEL[0], STEEL[1], STEEL[2]] if not den else [BLUE[0], BLUE[1], FOXF[1]]
        cv.oval(2, 6, 18, 10, ramp[0]).oval(9, 11, 12, 8, ramp[0]).oval(3, 7, 17, 9, water[0]).oval(10, 11, 11, 7, water[0])
        cv.rect(5, 9, 7, 1, water[1]).rect(6, 10, 3, 1, water[2]).rect(12, 13, 5, 1, water[1]).rect(8, 14, 3, 1, water[1])
    return cv


def floor_extra(var: int, kind: str) -> Cv:
    """바닥 장식. 0은 웅덩이, 1은 쥐굴이면 흘린 낟알과 쥐 발자국, 여우굴이면 풀린 붉은 실타래"""
    if var == 0:
        return cave_floor(5, kind)
    cv = cave_floor(6, kind)
    if kind == "c":
        # 발자국은 낟알 쪽으로 이어진다
        for x, y in ((1, 19), (5, 20), (7, 16), (11, 16)):
            cv.dots([(x, y), (x + 2, y), (x + 1, y + 1)], ROCK[0])
        for i, (x, y) in enumerate([(14, 7), (17, 8), (15, 10), (12, 9), (18, 11), (20, 6), (13, 12), (11, 5), (16, 4)]):
            cv.rect(x, y + 1, 2, 1, ROCK[0]).px(x, y, DIRT[3 if i % 3 else 4]).px(x + 1, y, DIRT[2])
        return cv
    # 풀려 나간 실
    cv.line([(9, 14), (6, 16), (3, 15), (3, 12), (5, 11)], RED[0]).line([(14, 13), (17, 15), (20, 14), (21, 17), (18, 19), (14, 18)], RED[0])
    cv.dots([(6, 16), (3, 13), (17, 15), (21, 16), (16, 19)], RED[1])
    # 감긴 뭉치
    cv.oval(8, 13, 9, 3, PURPLE[0]).oval(8, 8, 7, 7, RED[0])
    cv.line([(8, 11), (11, 8)], RED[1]).line([(9, 13), (13, 9)], RED[1]).px(9, 9, RED[1]).px(10, 9, RED[2])
    return cv


def tiles() -> dict[str, Cv]:
    out: dict[str, Cv] = {f"grass{i}": grass(i) for i in range(6)}
    out |= {f"flower{i}": flower(i) for i in range(2)} | {f"path{i}": path(i) for i in range(4)}
    out |= {f"medge{i}": path_edge(i) for i in range(1, 16)}
    for kind, names, nb in (("cliff", ("cliffTop", "cliffFace", "cliffBase"), 2),
                            ("c", ("ctop", "cface", "cbase"), 3), ("d", ("dtop", "dface", "dbase"), 3)):
        for i in range(2):
            out[f"{names[0]}{i}"] = wall_top(i, kind)
        for i in range(3):
            up, dn = wall_column(i, kind)
            out[f"{names[1]}{i}"] = up
            if i < nb:
                out[f"{names[2]}{i}"] = dn
    for k in "cd":
        out |= {f"{k}floor{i}": cave_floor(i, k) for i in range(5)} | {f"{k}extra{i}": floor_extra(i, k) for i in range(2)}
    return out


# ---------------------------------------------------------------- 소품 부품

def stone(cv: Cv, cx: float, cy: float, rx: float, ry: float, seed: int, ramp: list[str] = CLIFF_R,
          facet: float = 7, bias: float = 0.0, flat: float = 0.75) -> None:
    """면이 꺾인 돌덩이. 면마다 한 가지 밝기를 써서 둥근 공처럼 보이지 않게 한다"""
    x, y = mesh(cv.w, cv.h)
    nx, ny = (x - cx) / rx, (y - cy) / ry
    ang = np.arctan2(ny, nx)
    r = rng(seed)
    knots = 1 - r.random(9) * 0.24
    knots[-1] = knots[0]
    edge = np.interp(ang, np.linspace(-np.pi, np.pi, 9), knots)
    mask = (np.hypot(nx, ny) < edge) & (ny < flat)
    j = rng(seed, 1)
    k = 16
    ci, cj, f1, f2, dx, dy = worley(x / facet, y / facet, (j.random((k, k)) - 0.5) * 0.8, (j.random((k, k)) - 0.5) * 0.8)
    fx, fy = nx - dx * facet / rx, ny - dy * facet / ry
    lev = 2.55 + bias - fx * 1.15 - fy * 1.55 + (j.random((k, k))[cj, ci] - 0.5) * 0.9
    lev = np.clip(lev, 1, 5)
    # 면이 만나는 모서리의 왼쪽 위 가장자리에 빛을 얹는다
    face = ci * 100 + cj
    ridge = (np.roll(face, 1, 1) != face) | (np.roll(face, 1, 0) != face)
    lev = np.where(ridge & (lev > 2.6), lev + 1, lev)
    lev = np.where(ny > flat - 1.6 / ry, np.minimum(lev, 1), lev)
    lay(cv, clean(np.clip(np.floor(lev), 0, 5)), ramp, mask)


def tube(cv: Cv, pts: list[tuple[float, float, float]], ramp: list[str], seed: int, bark: float = 0.9) -> np.ndarray:
    """굵기가 변하는 줄기. (x, y, 반지름) 점을 잇고 왼쪽에서 빛을 받는다"""
    x, y = mesh(cv.w, cv.h)
    best, side = np.full(x.shape, 9.0), np.zeros(x.shape)
    for (x0, y0, r0), (x1, y1, r1) in zip(pts, pts[1:]):
        vx, vy = x1 - x0, y1 - y0
        ln = max(vx * vx + vy * vy, 1e-6)
        t = np.clip(((x - x0) * vx + (y - y0) * vy) / ln, 0, 1)
        ex, ey = x - (x0 + vx * t), y - (y0 + vy * t)
        rad = r0 + (r1 - r0) * t
        d = np.hypot(ex, ey) / rad
        near = d < best
        best = np.where(near, d, best)
        side = np.where(near, (ex * 0.85 + ey * 0.5) / rad, side)
    n = fbm(x, y, 2.2, 5.5, seed, 1)
    mask = best < 1
    lev = (0.42 - side * 0.62 + (n - 0.5) * bark * 0.55) * len(ramp)
    lay(cv, clean(np.clip(np.floor(lev), 0, len(ramp) - 1)), ramp, mask)
    return mask


def foliage(cv: Cv, blobs: list[tuple[float, float, float, float, float]], ramp: list[str], seed: int,
            ragged: float = 0.3, cell: tuple[float, float] = (3.0, 2.6), rough: float = 0.42, flat: float = 1.0) -> None:
    """잎 덩어리를 뒤에서 앞으로 쌓는다. 앞 덩어리가 뒤 덩어리에 그늘을 드리운다"""
    x, y = mesh(cv.w, cv.h)
    lev = np.zeros(x.shape)
    full = np.zeros(x.shape, bool)
    for i, (cx, cy, rx, ry, bias) in enumerate(blobs):
        nx, ny = (x - cx) / rx, (y - cy) / ry
        n = fbm(x, y, *cell, seed + i, 2)
        d = np.hypot(nx, ny) + (n - 0.5) * ragged
        m = (d < 1) & (ny < flat + (n - 0.5) * 0.5)
        sh = np.zeros_like(m)
        sh[3:, 2:] = m[:-3, :-2]
        lev = np.where(sh & full & ~m, np.maximum(lev - 1, 0), lev)
        b = 0.50 - nx * 0.30 - ny * 0.42 + (n - 0.5) * rough + bias
        lev = np.where(m, np.clip(np.floor(b * len(ramp)), 0, len(ramp) - 1), lev)
        full |= m
    lay(cv, clean(lev, 2), ramp, full)


def ribbon(cv: Cv, x: int, y: int, ln: int, ramp: tuple[str, str, str], sway: int = 0) -> None:
    """매듭에서 늘어진 천 조각. ramp는 어두운 색부터"""
    for j in range(ln):
        o = x + round(math.sin((j + sway) * 0.42) * 1.1 * min(1, j / 5))
        cv.px(o, y + j, ramp[2]).px(o + 1, y + j, ramp[1]).px(o + 2, y + j, ramp[0])
    cv.px(o + 1, y + ln - 1, None)


def ink(cv: Cv) -> Cv:
    """캔버스 끝 1px을 비운 뒤 외곽선을 둘러, 끝에 닿은 그림도 선이 끊기지 않게 한다"""
    for a in ((0, 0, cv.w, 1), (0, cv.h - 1, cv.w, 1), (0, 0, 1, cv.h), (cv.w - 1, 0, 1, cv.h)):
        cv.rect(*a, None)
    return cv.outline()


# ---------------------------------------------------------------- 소품

def tree_leafy() -> Cv:
    cv = Cv(72, 96)
    bark = [HAIR[0], DIRT[0], DIRT[1], DIRT[2], ROCK[4]]
    foliage(cv, [(36, 40, 30, 23, -0.32)], LEAF, 60)
    tube(cv, [(37, 91, 7), (36, 78, 5), (36, 62, 5), (35, 48, 4)], bark, 61)
    tube(cv, [(30, 93, 2.2), (34, 86, 4)], bark, 62)
    tube(cv, [(46, 93, 2), (40, 85, 4)], bark, 63)
    tube(cv, [(36, 66, 3.5), (22, 52, 2)], bark, 64)
    tube(cv, [(37, 64, 3.5), (50, 52, 2)], bark, 65)
    foliage(cv, [
        (53, 48, 15, 11, -0.16), (18, 48, 15, 11, -0.08), (36, 50, 13, 9, -0.14),
        (59, 33, 11, 12, -0.08), (13, 34, 11, 11, 0.02), (45, 36, 15, 12, -0.06), (26, 37, 15, 12, 0.0),
        (50, 20, 14, 12, -0.02), (22, 21, 14, 12, 0.08), (36, 13, 15, 11, 0.08), (35, 26, 13, 10, 0.06),
    ], LEAF, 66)
    return ink(cv)


def pine_pads(cv: Cv, pads: list[tuple[float, float, float, float, float]], seed: int, ramp: list[str]) -> None:
    foliage(cv, pads, ramp, seed, ragged=0.34, cell=(1.8, 3.4), rough=0.5, flat=0.62)


def tree_pine() -> Cv:
    cv = Cv(72, 96)
    bark = [LACQ[0], LACQ[1], DIRT[1], DIRT[2], DIRT[3]]
    needles = [LEAF[0], LEAF[1], LEAF[2], LEAF[3]]
    pine_pads(cv, [(40, 20, 17, 8, -0.25), (24, 37, 13, 6, -0.22)], 71, needles)
    tube(cv, [(29, 92, 7), (28, 82, 5.5), (34, 71, 5), (43, 62, 4.6), (44, 51, 4.2), (36, 42, 3.8), (33, 32, 3.2), (39, 22, 2.6), (42, 14, 2)], bark, 72, 1.3)
    tube(cv, [(21, 93, 1.8), (27, 87, 4)], bark, 73)
    tube(cv, [(39, 93, 1.8), (32, 87, 4)], bark, 74)
    tube(cv, [(44, 57, 3), (54, 54, 2.2), (60, 48, 1.8)], bark, 75)
    tube(cv, [(37, 43, 3), (26, 46, 2.2), (16, 42, 1.8)], bark, 76)
    tube(cv, [(35, 29, 2.4), (52, 30, 1.6)], bark, 77)
    pine_pads(cv, [
        (58, 47, 13, 8, -0.04), (15, 41, 14, 8, 0.0), (55, 29, 14, 8, -0.02),
        (23, 25, 15, 8, 0.04), (43, 11, 18, 9, 0.08),
    ], 78, needles)
    return ink(cv)


def bush() -> Cv:
    cv = Cv(36, 30)
    foliage(cv, [(18, 20, 16, 11, -0.2), (27, 19, 8, 8, -0.1), (9, 20, 8, 8, 0.0), (18, 13, 11, 9, 0.06), (18, 22, 8, 6, -0.04)], LEAF, 80, flat=0.72)
    for x, y in ((9, 18), (20, 21), (27, 16), (16, 11)):
        cv.rect(x, y, 2, 2, RED[1]).px(x, y, RED[3])
    return ink(cv)


def moss(cv: Cv, seed: int, limit: float) -> None:
    """돌 윗면에만 낀 이끼"""
    m = alpha(cv)
    x, y = mesh(cv.w, cv.h)
    top = np.where(m.any(0), m.argmax(0), 999)
    depth = y - top[None, :]
    n = fbm(x, y, 5, 3, seed, 1)
    where = m & (depth < (n - 0.45) * limit)
    lay(cv, clean(1 + (depth < 2) + (depth < 1).astype(float)), GRASS[1:], where)


def facets(cv: Cv, polys: list[tuple[int, list[tuple[int, int]]]], ramp: list[str]) -> None:
    for lev, pts in polys:
        cv.poly(pts, ramp[lev])


def rock_small() -> Cv:
    cv = Cv(24, 22)
    facets(cv, [
        (2, [(4, 20), (1, 17), (1, 13), (5, 6), (11, 2), (17, 4), (21, 11), (22, 17), (19, 20)]),
        (3, [(4, 20), (1, 17), (1, 13), (5, 6), (8, 10), (7, 20)]),
        (4, [(1, 13), (5, 6), (8, 10), (4, 14)]),
        (4, [(5, 6), (11, 2), (17, 4), (14, 9), (8, 10)]),
        (3, [(8, 10), (14, 9), (15, 15), (13, 20), (7, 20)]),
        (1, [(15, 15), (21, 11), (22, 17), (19, 20), (13, 20)]),
    ], CLIFF_R)
    cv.line([(5, 6), (11, 2), (15, 3)], ROCK[5]).line([(8, 10), (13, 9)], ROCK[5]).line([(8, 11), (7, 17)], ROCK[4])
    cv.line([(10, 13), (11, 15), (10, 18)], ROCK[1]).line([(17, 7), (18, 10)], ROCK[1]).line([(4, 20), (19, 20)], ROCK[0])
    cv.dots([(4, 16), (5, 17), (12, 6), (13, 6)], ROCK[2]).dots([(17, 17), (18, 17)], ROCK[2])
    return ink(cv)


def rock_big() -> Cv:
    cv = Cv(46, 38)
    facets(cv, [
        (2, [(5, 36), (2, 33), (1, 27), (5, 17), (11, 8), (19, 2), (28, 4), (35, 10), (41, 18), (44, 28), (43, 33), (40, 36)]),
        (4, [(1, 27), (5, 17), (11, 8), (15, 14), (10, 25), (4, 29)]),
        (3, [(5, 36), (2, 33), (1, 27), (4, 29), (10, 25), (13, 36)]),
        (5, [(11, 8), (19, 2), (28, 4), (25, 11), (15, 14)]),
        (3, [(15, 14), (25, 11), (30, 21), (27, 36), (13, 36), (10, 25)]),
        (4, [(15, 14), (25, 11), (27, 15), (19, 19), (12, 22)]),
        (3, [(25, 11), (28, 4), (35, 10), (33, 17), (30, 21)]),
        (1, [(30, 21), (33, 17), (41, 18), (44, 28), (43, 33), (40, 36), (27, 36)]),
        (2, [(33, 17), (41, 18), (42, 23), (35, 25)]),
    ], CLIFF_R)
    # 갈라진 금과 떨어져 나간 자리
    cv.line([(19, 19), (18, 24), (21, 28), (20, 35)], ROCK[1]).line([(20, 20), (19, 24), (22, 28), (21, 33)], ROCK[4])
    cv.line([(33, 24), (36, 29), (35, 34)], ROCK[0]).line([(20, 5), (18, 9), (19, 11)], ROCK[3])
    cv.line([(5, 21), (8, 19)], ROCK[3]).line([(4, 24), (6, 23)], ROCK[3]).line([(24, 24), (26, 23)], ROCK[2]).line([(23, 26), (26, 25)], ROCK[2])
    cv.line([(12, 30), (15, 29)], ROCK[2]).line([(38, 21), (40, 21)], ROCK[3]).line([(5, 36), (40, 36)], ROCK[0])
    chip = Cv(46, 38)
    facets(chip, [(2, [(30, 36), (29, 32), (33, 28), (39, 29), (42, 33), (40, 36)]), (4, [(29, 32), (33, 28), (39, 29), (36, 32)]), (3, [(30, 36), (29, 32), (36, 32), (35, 36)])], CLIFF_R)
    chip.line([(31, 30), (33, 28), (38, 29)], ROCK[5])
    lay(cv, np.zeros((38, 46)), [ROCK[0]], alpha(chip.copy().outline()) & alpha(cv))
    cv.paste(chip, 0, 0)
    moss(cv, 90, 20)
    return ink(cv)


def stump() -> Cv:
    cv = Cv(28, 24)
    bark = [HAIR[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3]]
    tube(cv, [(4, 20.5, 1.8), (9, 15, 3.5)], bark, 91)
    tube(cv, [(24, 20.5, 1.8), (18, 15, 3.5)], bark, 92)
    tube(cv, [(14, 21, 2.2), (14, 16, 4)], bark, 93)
    tube(cv, [(14, 14, 9), (14, 9, 8.4)], bark, 94, 1.4)
    cv.oval(5, 2, 19, 11, DIRT[1]).oval(6, 2, 17, 10, PAPER[0]).oval(6, 2, 16, 9, PAPER[2])
    cv.oval(8, 4, 12, 6, PAPER[0]).oval(9, 5, 10, 4, PAPER[1]).oval(12, 6, 5, 2, DIRT[2])
    cv.line([(17, 8), (21, 10)], DIRT[1])
    return ink(cv)


def spike(cv: Cv, cx: float, top: int, bot: int, r: float, seed: int, ramp: list[str], down: bool = False) -> None:
    """석순 또는 종유석. 물이 흘러 굳은 가로 마디를 넣는다"""
    x, y = mesh(cv.w, cv.h)
    t = np.clip((y - top) / max(1, bot - top), 0, 1)
    if down:
        t = 1 - t
    n = fbm(x * 0, y, 5, 4, seed, 1)
    rad = r * (0.10 + 0.90 * t**0.85) * (0.86 + 0.28 * n)
    lean = (fbm(x * 0, y, 9, 14, seed + 1, 1) - 0.5) * 3
    s = (x - cx - lean) / np.maximum(rad, 0.6)
    mask = (np.abs(s) < 1) & (y >= top) & (y < bot)
    ring = fbm(x + 40, y - s * s * 2.2, 40, 3.4, seed + 2, 1)
    lev = 2.5 - s * 1.75 + (ring - 0.5) * 2.0
    lay(cv, clean(np.clip(np.floor(lev), 0, 5)), ramp, mask)


def stalag() -> Cv:
    cv = Cv(24, 46)
    ramp = [ROCK[0], ROCK[1], ROCK[2], ROCK[3], ROCK[4], ROCK[5]]
    spike(cv, 18, 24, 43, 5, 101, ramp)
    spike(cv, 10.5, 1, 44, 8.5, 102, ramp)
    spike(cv, 4.5, 31, 45, 3.6, 103, ramp)
    return ink(cv)


def bones() -> Cv:
    cv = Cv(26, 18)
    lg = {"w": IVORY[3], "i": IVORY[2], "g": IVORY[1], "d": IVORY[0], "k": INK}
    cv.grid(1, 1, [
        "...wwwww......",
        "..wwwwwiig....",
        ".wwwwwwiiig...",
        ".wwwwwiiiig...",
        ".wkkwwkkiig...",
        ".wkkwwkkigg...",
        ".iwwkwwiigd...",
        "..iwkwiiggd...",
        "...iiiiggd....",
        "...wkwkwg.....",
        "...iwiwig.....",
    ], lg)
    cv.grid(11, 5, [
        "............ww",
        "...........wwi",
        "..ww......wwgg",
        ".w..iw...wig..",
        ".w...i.wwig...",
        ".i.w..wwg.....",
        "...w.iwg......",
        "..wwwwg.g.....",
        ".wiig..i......",
        "wwig..ig......",
        ".ig...........",
    ], lg)
    return ink(cv)


FLAMES = [[
    "......r.......",
    ".....rr.......",
    ".....ror......",
    "....rroor.....",
    "..r.rooor.r...",
    "..rrroyoorr...",
    "..rooyyoorr...",
    ".rrooyyyoor...",
    ".rooyyyyoorr..",
    ".rooyywyyoor..",
    ".roywwwwyoor..",
    ".rroywwwyorr..",
    "..rooywyoor...",
    "...rroooor....",
], [
    "........r.....",
    ".......rr.....",
    "...r...ror....",
    "...rr.roor....",
    "...rorrooor...",
    "..rroooyoor...",
    "..rooyoyyorr..",
    "..rooyyyyoor..",
    ".rrooyyyyyor..",
    ".rooyywwyyor..",
    ".roywwwwyoor..",
    ".rroywwwyorr..",
    "..rooywyoor...",
    "...rroooor....",
], [
    "....r.........",
    "....rr........",
    "....roor......",
    "...rrooor.....",
    "...rooyor.r...",
    "..rrooyoorrr..",
    "..rooyyyooor..",
    ".rrooyyyyoor..",
    ".rooyyyyyorr..",
    ".rooyywwyoor..",
    ".roywwwwyyor..",
    ".rroywwwyorr..",
    "..rooywyoor...",
    "...rroooor....",
]]


def torch(i: int, line: bool = True) -> Cv:
    cv = Cv(20, 46)
    cv.rect(8, 20, 5, 25, DIRT[1]).rect(8, 20, 2, 25, DIRT[3]).rect(12, 20, 1, 25, DIRT[0])
    cv.dots([(9, 28), (9, 29), (10, 35), (9, 40), (10, 41)], DIRT[0])
    cv.rect(7, 25, 7, 2, STEEL[1]).rect(7, 25, 2, 1, STEEL[3]).rect(12, 26, 2, 1, STEEL[0])
    cv.poly([(5, 15), (15, 15), (13, 21), (7, 21)], LACQ[1])
    cv.line([(5, 15), (15, 15)], PAPER[1]).line([(6, 17), (14, 17)], PAPER[0]).line([(7, 19), (13, 19)], PAPER[0])
    cv.dots([(5, 15), (6, 15), (6, 17), (7, 19)], PAPER[3])
    cv.rect(4, 43, 12, 2, ROCK[2]).rect(5, 42, 8, 1, ROCK[4]).rect(12, 43, 4, 2, ROCK[1])
    cv.grid(3, 1, FLAMES[i], {"r": FIRE[1], "o": FIRE[2], "y": FIRE[3], "w": FIRE[4]})
    return ink(cv) if line else cv


def arch_mask(w: int, h: int, cx: float, top: float, bot: float, rx: float) -> np.ndarray:
    x, y = mesh(w, h)
    cy = top + rx
    return (np.abs(x - cx) <= rx) & (y < bot) & ((y >= cy) | (np.hypot(x - cx, y - cy) <= rx))


def gate() -> Cv:
    cv = Cv(72, 76)
    for a in [(13, 58, 15, 20, 201), (57.5, 59, 13.5, 19, 202), (17, 36, 15, 16, 203), (56, 36, 15, 16, 204),
              (26, 20, 15, 13, 205), (47, 19, 16, 13, 206), (36, 13, 14, 11, 207)]:
        stone(cv, *a, facet=8, bias=-0.35, flat=0.86)
    moss(cv, 208, 22)
    hole = arch_mask(72, 76, 36, 25, 75, 17)
    ring = arch_mask(72, 76, 36, 16, 75, 25)
    cv2 = Cv(72, 76)
    # 구멍을 두른 다듬은 돌
    for k, deg in enumerate(range(180, 361, 30)):
        a = math.radians(deg)
        stone(cv2, 36 + 21.5 * math.cos(a), 42 + 21.5 * math.sin(a), 7.6, 7.2, 220 + k, facet=9, bias=0.5, flat=2)
    for k, (sx, sy) in enumerate([(14.5, 54), (57.5, 54), (14, 66), (58, 66)]):
        stone(cv2, sx, sy, 8, 7.8, 230 + k, facet=9, bias=0.25, flat=2)
    seam = ring & ~hole & ~alpha(cv2)
    lay(cv, np.zeros((76, 72)), [ROCK[0]], seam)
    cv.paste(cv2, 0, 0)
    x, y = mesh(72, 76)
    n = fbm(x, y, 6, 5, 240, 1)
    # 안쪽 바닥만 어렴풋이 보인다
    lay(cv, np.where(y > 68 + n * 4, 2, np.where(y > 63 + n * 5, 1, 0)), [INK, ROCK[0], ROCK[1]], hole)
    cv.rect(18, 72, 37, 2, ROCK[2]).rect(18, 72, 22, 1, ROCK[4]).rect(18, 74, 37, 1, ROCK[0])
    for i, tx in enumerate((3, 8, 60, 65)):
        tuft(cv, tx, 71, i, 1, 4)
    return ink(cv)


def shrine(night: bool = False) -> Cv:
    """서낭당. 밤에는 잎과 줄기, 돌만 어두워지고 천과 금줄은 그대로 눈에 띈다"""
    cv = Cv(96, 112)
    bark = [HAIR[0], HAIR[1], ROCK[1], ROCK[2], ROCK[3]] if night else [HAIR[0], DIRT[0], ROCK[2], ROCK[3], ROCK[4]]
    back = [NIGHT[1], LEAF[0], LEAF[0], TEAL[0], TEAL[1]] if night else LEAF
    front = [LEAF[0], TEAL[0], TEAL[0], TEAL[1], TEAL[2]] if night else LEAF
    pile = [INK, *CLIFF_R[:5]] if night else CLIFF_R
    foliage(cv, [(48, 22, 38, 17, -0.3), (20, 32, 15, 9, -0.25), (77, 32, 15, 9, -0.25)], back, 300)
    tube(cv, [(48, 92, 10), (47, 74, 8), (49, 58, 7.5), (47, 44, 6)], bark, 301, 1.3)
    tube(cv, [(47, 52, 5), (34, 38, 3.6), (20, 33, 2.4), (10, 35, 1.6)], bark, 302)
    tube(cv, [(49, 52, 5), (62, 39, 3.6), (76, 34, 2.4), (87, 36, 1.6)], bark, 303)
    tube(cv, [(47, 46, 4.5), (45, 30, 3), (38, 20, 2)], bark, 304)
    tube(cv, [(49, 44, 3.6), (56, 28, 2.4)], bark, 305)
    foliage(cv, [
        (14, 27, 12, 8, -0.05), (82, 27, 12, 8, -0.12), (68, 24, 14, 9, -0.06), (29, 23, 14, 9, 0.02),
        (56, 14, 15, 10, 0.0), (40, 11, 15, 9, 0.08),
    ], front, 306)
    # 가지 사이에 건 새끼줄과 오색 천
    colors = [(RED[0], RED[1], RED[2]), (BLUE[1], BLUE[2], BLUE[3]), (BRASS[1], BRASS[2], BRASS[3]),
              (IVORY[1], IVORY[2], IVORY[3]), (TEAL[0], TEAL[1], TEAL[2])]
    def rope(x0: int, y0: int, x1: int, y1: int, sag: int, first: int, lens: list[int]) -> None:
        pts = [(x, round(y0 + (y1 - y0) * (x - x0) / (x1 - x0) + sag * math.sin(math.pi * (x - x0) / (x1 - x0)))) for x in range(x0, x1 + 1)]
        cv.dots([(x, y + 1) for x, y in pts], DIRT[1]).dots(pts, PAPER[2]).dots(pts[::3], PAPER[0])
        for k, ln in enumerate(lens):
            x, y = pts[3 + k * 6]
            ribbon(cv, x, y + 1, ln, colors[(first + k) % 5], k * 3)
    rope(11, 38, 42, 58, 6, 0, [15, 19, 14, 18, 13])
    rope(54, 58, 85, 38, 6, 3, [14, 18, 15, 19, 14])
    # 줄기에 감은 금줄과 천
    for y in (59, 63):
        cv.line([(40, y), (47, y + 2), (57, y)], PAPER[2], 1).line([(40, y + 1), (47, y + 3), (57, y + 1)], DIRT[1], 1)
        cv.dots([(42, y), (45, y + 1), (48, y + 2), (51, y + 1), (54, y)], PAPER[0])
    for k, x in enumerate((41, 45, 49, 53)):
        ribbon(cv, x, 64 + (k in (1, 2)), [16, 20, 17, 21][k], colors[[2, 0, 3, 1][k]], k * 5)
    # 돌무더기
    r = rng(310)
    for row, (y, x0, x1, n) in enumerate([(88, 24, 72, 6), (95, 14, 82, 8), (103, 9, 87, 8)]):
        for k in range(n):
            x = x0 + (x1 - x0) * k / (n - 1) + r.uniform(-1.5, 1.5)
            one = Cv(96, 112)
            stone(one, x, y + r.uniform(-1.5, 1.5), r.uniform(6.2, 8.4), r.uniform(5.6, 7.4), 320 + row * 20 + k, pile, facet=6, bias=0.15 + 0.1 * (2 - row), flat=0.9)
            lay(cv, np.zeros((112, 96)), [pile[0]], alpha(one.copy().outline()))
            cv.paste(one, 0, 0)
    return ink(cv)


def sign() -> Cv:
    cv = Cv(24, 34)
    cv.rect(10, 18, 4, 15, DIRT[1]).rect(10, 18, 1, 15, DIRT[3]).rect(13, 18, 1, 15, DIRT[0])
    cv.poly([(2, 5), (20, 3), (22, 5), (21, 17), (3, 19), (1, 17)], DIRT[2])
    cv.line([(2, 5), (20, 3)], DIRT[4]).line([(2, 6), (2, 16)], DIRT[3]).line([(3, 19), (21, 17)], DIRT[0]).line([(21, 6), (21, 16)], DIRT[1])
    cv.line([(3, 12), (20, 10)], DIRT[1]).line([(3, 13), (20, 11)], DIRT[3])
    # 먹으로 쓴 글씨 흔적
    cv.line([(6, 7), (6, 10)], INK).line([(5, 8), (8, 8)], INK).line([(11, 7), (13, 7)], INK).line([(12, 7), (12, 9)], INK).line([(16, 6), (16, 8)], INK).line([(17, 7), (18, 8)], INK)
    cv.line([(6, 15), (8, 15)], INK).line([(7, 14), (7, 16)], INK).line([(12, 14), (14, 14)], INK).line([(12, 15), (14, 16)], INK).line([(17, 13), (18, 15)], INK)
    cv.dots([(4, 7), (19, 5), (4, 17), (19, 15)], BRASS[1])
    cv.grid(6, 30, [".ll....l..", "lmml..lml.", "mmdd..mdd."], {"l": ROCK[4], "m": ROCK[3], "d": ROCK[1]})
    return ink(cv)


def chest(opened: bool) -> Cv:
    cv = Cv(26, 24)
    L = LACQ
    cv.rect(2, 12, 22, 10, L[2]).rect(2, 12, 22, 1, L[4]).rect(2, 13, 1, 9, L[3]).rect(3, 17, 20, 1, L[1]).rect(3, 18, 20, 1, L[3]).rect(2, 21, 22, 1, L[0]).rect(22, 13, 2, 9, L[1])
    for x in (2, 21):
        cv.rect(x, 12, 3, 3, BRASS[2]).rect(x, 19, 3, 3, BRASS[1]).px(x, 12, BRASS[3]).px(x + 2, 14, BRASS[0]).px(x + 2, 21, BRASS[0])
    if opened:
        cv.poly([(4, 1), (21, 1), (23, 9), (2, 9)], L[1]).line([(4, 1), (21, 1)], L[4]).rect(5, 3, 16, 5, L[0]).rect(5, 7, 16, 1, L[2])
        cv.rect(4, 2, 2, 2, BRASS[2]).rect(20, 2, 2, 2, BRASS[1])
        cv.rect(2, 9, 22, 4, INK)
        cv.grid(4, 8, ["...ww.....yy......", ".yywwy.oyyyyy.rr..", "yyoyyoyyoyyoyyrrry", "oyyoyyooyyoyooyrro"],
                {"y": BRASS[2], "w": BRASS[3], "o": BRASS[1], "r": RED[2]})
        cv.rect(2, 12, 22, 1, L[4])
    else:
        cv.poly([(4, 4), (21, 4), (23, 8), (2, 8)], L[3]).line([(4, 4), (21, 4)], L[4]).rect(2, 8, 22, 4, L[2]).rect(2, 8, 22, 1, L[4]).rect(2, 11, 22, 1, L[0]).rect(22, 9, 2, 2, L[1])
        for x in (5, 18):
            cv.rect(x, 4, 3, 7, BRASS[1]).rect(x, 4, 1, 7, BRASS[2])
        cv.rect(10, 9, 6, 7, BRASS[1]).rect(10, 9, 5, 6, BRASS[2]).rect(10, 9, 5, 1, BRASS[3]).rect(12, 12, 2, 2, INK)
    return ink(cv)


def altar(line: bool = True) -> Cv:
    cv = Cv(72, 56)
    st = [PURPLE[0], ROCK[1], HAIR[2], IVORY[0], IVORY[1], IVORY[2]]
    def slab(x: int, y: int, w: int, top: int, front: int, seed: int) -> None:
        """윗면과 앞면이 보이는 돌판"""
        n = fbm(*mesh(w, front), 7, 4, seed, 2)
        cv.poly([(x + 3, y), (x + w - 4, y), (x + w - 1, y + top), (x, y + top)], st[4])
        cv.line([(x + 3, y), (x + w - 4, y)], st[5])
        cv.poly([(x + w - 14, y + 1), (x + w - 4, y + 1), (x + w - 1, y + top), (x + w - 18, y + top)], st[3])
        lay(cv, clean(2 + (n > 0.42) + (n > 0.72).astype(float) - (mesh(w, front)[0] > w * 0.72)), st, None, x, y + top)
        cv.rect(x, y + top, w, 1, st[4]).rect(x, y + top + front - 1, w, 1, st[0]).rect(x + w - 2, y + top + 1, 2, front - 1, st[1])
    slab(1, 43, 70, 4, 8, 401)
    slab(9, 33, 54, 4, 8, 402)
    cv.rect(16, 24, 40, 10, st[1]).rect(18, 24, 5, 10, st[3]).rect(23, 24, 2, 10, st[2]).rect(47, 24, 5, 10, st[2]).rect(52, 24, 2, 10, st[0])
    # 가운데 면에 새긴 여우 얼굴
    cv.grid(29, 25, [
        "f...........f",
        "ff.........ff",
        "fffffffffffff",
        ".fkkfffffkkf.",
        "..fkkfffkkf..",
        "...fffffff...",
        "....ffkff....",
        ".....fff.....",
    ], {"f": IVORY[1], "k": FOXF[2]})
    slab(11, 15, 50, 4, 6, 403)
    # 붉은 천, 놋그릇, 촛불
    cv.poly([(27, 16), (44, 16), (46, 19), (46, 21), (43, 23), (40, 21), (36, 23), (32, 21), (29, 23), (26, 21), (26, 19)], RED[1])
    cv.line([(27, 16), (44, 16)], RED[2]).line([(26, 19), (46, 19)], RED[2]).line([(31, 20), (31, 21)], RED[0]).line([(41, 20), (41, 21)], RED[0]).line([(36, 20), (36, 22)], RED[0])
    cv.grid(30, 8, ["...wyy......", "..yywyyo....", ".yywyyyoo...", "yyyyyyyyyyo.", ".wyyyyyyoo..", "..yyyyooo...", "...yyoo.....", "..yyyyoo...."],
            {"y": BRASS[2], "w": BRASS[3], "o": BRASS[1]})
    for x in (16, 53):
        cv.rect(x, 9, 4, 8, IVORY[2]).rect(x, 9, 1, 8, IVORY[3]).rect(x + 3, 9, 1, 8, IVORY[1])
        cv.grid(x, 2, ["..b.", ".bb.", ".bcb", "bccb", "bwcb", ".wb.", ".k.."], {"b": FOXF[1], "c": FOXF[2], "w": FOXF[3], "k": INK})
    return ink(cv) if line else cv


WISPS = [[
    ".............a......",
    "............a.......",
    "...........aa.......",
    "..a.......aab.......",
    ".........aabb.......",
    "........aabba...a...",
    ".......aabbba.......",
    "......aabbbbaa......",
    ".....aabbbbbba......",
    "....aabbccbbbaa.....",
    "....abbcccbbbba.....",
    "...aabbccccbbbaa....",
    "...abbccccccbbba....",
    "...abbccwwccbbba....",
    "...abbcwwwwccbba....",
    "...abbcwwwwccbba....",
    "...aabccwwwcbbaa....",
    "....abbccccbbba.....",
    "....aabbbbbbbaa.....",
    ".....aaabbbaaa......",
    ".......aaaaa........",
], [
    "......a.............",
    ".......a............",
    ".......aa......a....",
    ".......baa..........",
    ".......bbaa.........",
    "...a...abbaa........",
    ".......abbbaa.......",
    "......aabbbbaa......",
    "......abbbbbbaa.....",
    ".....aabbbccbbaa....",
    ".....abbbcccbbba....",
    "....aabbccccbbbaa...",
    "....abbccccccbbba...",
    "....abbccwwccbbba...",
    "....abbccwwwwcbba...",
    "....abbccwwwwcbba...",
    "....aabbcwwwccbaa...",
    ".....abbbccccbba....",
    ".....aabbbbbbbaa....",
    "......aaabbbaaa.....",
    "........aaaaa.......",
], [
    "..........a.........",
    "..........a.........",
    ".........aa.........",
    "....a....aba........",
    "........aaba........",
    "........abba........",
    ".......aabbaa.......",
    "......aabbbba..a....",
    ".....aabbbbbaa......",
    ".....abbbccbbaa.....",
    "....aabbcccbbba.....",
    "....abbccccbbbaa....",
    "...aabbcccccbbba....",
    "...abbccwwwccbba....",
    "...abbcwwwwccbba....",
    "...abbcwwwwccbba....",
    "...aabccwwwcbbaa....",
    "....abbccccbbba.....",
    "....aabbbbbbbaa.....",
    ".....aaabbbaaa......",
    ".......aaaaa........",
]]


def wisp(i: int) -> Cv:
    return Cv(20, 24).grid(0, 2, WISPS[i], {"a": FOXF[0], "b": FOXF[1], "c": FOXF[2], "w": FOXF[3]})


def web() -> Cv:
    cv = Cv(30, 26)
    c = (15, 12)
    ends = [(1, 2), (15, 1), (28, 2), (28, 13), (27, 24), (15, 24), (2, 24), (1, 13)]
    for k, f in enumerate((0.55, 0.92)):
        ring = [(round(c[0] + (x - c[0]) * f), round(c[1] + (y - c[1]) * f)) for x, y in ends]
        for a, b in zip(ring, ring[1:] + ring[:1]):
            # 줄이 가운데로 살짝 처진 모양
            m = (round((a[0] + b[0]) / 2 * 0.86 + c[0] * 0.14), round((a[1] + b[1]) / 2 * 0.86 + c[1] * 0.14))
            cv.line([a, m, b], IVORY[1 if k else 2])
    for e in ends:
        cv.line([c, e], IVORY[2])
    cv.px(15, 12, IVORY[3])
    return ink(cv)


def props() -> dict[str, Cv]:
    out = {
        "tree0": tree_leafy(), "tree1": tree_pine(), "bush0": bush(), "rock0": rock_small(), "rock1": rock_big(),
        "stump0": stump(), "stalag0": stalag(), "bones0": bones(), "gate0": gate(), "shrine0": shrine(),
        "shrinenight0": shrine(night=True),
        "sign0": sign(), "chest0": chest(False), "chest1": chest(True), "altar0": altar(), "web0": web(),
    }
    out |= {f"torch{i}": torch(i) for i in range(3)} | {f"wisp{i}": wisp(i) for i in range(3)}
    return out


# ---------------------------------------------------------------- 전투 배경

BW, BH, HORIZON = 480, 240, 96


def ground_uv() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """바닥 픽셀의 땅 위 좌표. 멀수록 한 픽셀이 넓은 땅을 덮는다"""
    x, y = mesh(BW, BH)
    d = np.maximum(y - 52, 1)
    return (x - BW / 2) / d * 100, 9000 / d, y





def peaks(cv: Cv, tops: list[tuple[int, int, float]], ramp: list[str], seed: int) -> None:
    """봉우리 (x, y, 기울기)를 겹친 산줄기. 산등을 경계로 왼쪽 비탈은 밝고 오른쪽은 어둡다"""
    x, y = mesh(BW, BH)
    top, own = np.full(x.shape, 999.0), np.zeros(x.shape, int)
    rough = (fbm(x, x * 0, 7, 9, seed, 3) - 0.5) * 9
    for i, (px, py, sl) in enumerate(tops):
        t = py + np.abs(x - px) * sl + rough * np.clip(np.abs(x - px) / 8, 0.2, 1)
        own, top = np.where(t < top, i, own), np.minimum(t, top)
    depth = y - top
    side = x - np.array([t[0] for t in tops])[own]
    zig = (fbm(own * 7.3, y, 1, 8, seed + 1, 2) - 0.5) * np.clip(y - np.array([t[1] for t in tops])[own], 0, 40) * 1.1
    s = side - zig
    n = fbm(s - np.sign(s) * depth * 0.55 + own * 31, y, 6, 18, seed + 2, 2)
    lev = np.where(s < 0, 2 - (n < 0.42), 0 + (n > 0.6))
    lay(cv, clean(lev.astype(float), 3), ramp, depth >= 0)


def crag(cv: Cv, mask: np.ndarray, ramp: list[str], seed: int, cw: float, ch: float, shade: np.ndarray | float = 0.0) -> None:
    """큰 돌덩이 위에 작은 면을 겹친 암벽"""
    x, y = mesh(cv.w, cv.h)
    wx = x + (fbm(x, y, 14, 14, seed + 9, 2) - 0.5) * 10
    out = 0
    for k, (f, amp) in enumerate(((1.0, 1.0), (0.45, 0.45))):
        r = rng(seed, k)
        j = [(r.random((40, 40)) - 0.5) * 0.8 for _ in range(2)]
        ci, cj, f1, f2, dx, dy = worley(wx / (cw * f), y / (ch * f), *j)
        tone = r.random((40, 40))[cj, ci] - 0.5
        out = out + amp * (tone * 1.9 - (dx * 0.8 + dy) * 1.7) - (f2 - f1 < 0.07 / f) * (1.7 if k == 0 else 0.5)
    lev = np.clip(np.floor(2.7 + out + shade), 0, len(ramp) - 1)
    lay(cv, clean(lev, 2), ramp, mask)


def blade(cv: Cv, x: int, y: int, s: int, cols: tuple[str, str, str], seed: int) -> None:
    """크기 s의 풀포기. 가까울수록 크다"""
    r = rng(seed)
    for k in range(-s, s + 1):
        ln = max(1, round(s * 1.7 - abs(k) * 0.9 + r.uniform(-0.6, 0.6)))
        for j in range(ln):
            c = cols[0] if j < ln * 0.35 else cols[1] if j < ln * 0.75 or k > 0 else cols[2]
            cv.px(x + k + round(k * j * 0.16), y - j, c)


def bg_field() -> Cv:
    cv = Cv(BW, BH)
    x, y = mesh(BW, BH)
    n = fbm(x, y, 90, 9, 500, 3)
    lay(cv, clean(np.clip(np.floor(y / 26 + (n - 0.5) * 3.2), 0, 2), 2), [STEEL[3], IVORY[2], PAPER[3]])
    peaks(cv, [(150, 34, 0.7), (196, 26, 0.75), (248, 10, 0.8), (296, 24, 0.7), (340, 32, 0.7)], [STEEL[1], STEEL[2], STEEL[3]], 502)
    peaks(cv, [(168, 50, 0.6), (214, 56, 0.6), (276, 52, 0.6), (322, 44, 0.6)], [STEEL[0], LEAF[1], GRASS[2]], 504)
    # 양옆 절벽. 가운데는 산이 보이게 틔운다
    r = rng(505)
    cuts = [(0, 10), (26, 16), (58, 13), (84, 24), (112, 30), (134, 44), (150, 62), (162, 200), (322, 58), (334, 42), (356, 28), (384, 20), (414, 11), (446, 15), (470, 8)]
    top = np.array([[c[1] for c in cuts if c[0] <= i][-1] for i in range(BW)])
    top = top + np.round((fbm(x, x * 0, 6, 9, 505, 2)[0] - 0.5) * 6)
    m = (y >= top[None, :]) & (y < 100)
    crag(cv, m, CLIFF_R[1:], 506, 27, 40, -0.6 - np.clip((y - 60) / 40, 0, 1))
    thick = 3 + np.round(fbm(x, x * 0, 3, 9, 507, 1)[0] * 3)
    lay(cv, 4 - np.clip(np.floor((y - top[None, :]) / 1.6), 0, 3), GRASS, m & (y < (top + thick)[None, :]))
    # 숲. 뒤쪽 나무숲, 그늘과 줄기, 앞쪽 나무숲 순서
    def woods(y0: float, size: float, ramp: list[str], seed: int, step_x: int) -> None:
        blobs = []
        for bx in range(-6, BW + 10, step_x):
            dip = 12 * math.exp(-(((bx - 240) / 60) ** 2))
            s = size * r.uniform(0.7, 1.35)
            blobs.append((bx + r.uniform(-4, 4), y0 + dip + r.uniform(-6, 4), s, s * r.uniform(0.85, 1.2), r.uniform(-0.16, 0.04)))
        blobs.sort(key=lambda b: b[1])
        foliage(cv, blobs, ramp, seed)
    woods(76, 11, [LEAF[0], LEAF[0], LEAF[1], GRASS[2]], 520, 11)
    lay(cv, x * 0, [LEAF[0]], (y >= 84 + 5 * np.exp(-(((x - 240) / 60) ** 2))) & (y < 104))
    for tx in range(3, BW, 13):
        q = tx + int(r.integers(-4, 5))
        cv.rect(q, 84, 1 + tx % 2, 13, HAIR[1]).rect(q, 86, 1, 11, HAIR[2])
    woods(81, 9, [LEAF[0], LEAF[1], LEAF[2], LEAF[2], LEAF[3]], 620, 12)

    # 바닥: 풀밭 가운데 사람이 다녀 닳은 자리
    u, v, _ = ground_uv()
    g = fbm(u, v, 20, 4, 530, 3)
    lev = 2 + (g > 0.63).astype(float) - (g < 0.36)
    lev = np.where(y < 101 + g * 9, 1, lev)
    seam = HORIZON + np.round(fbm(x, x * 0, 3, 9, 533, 1) * 3)
    lay(cv, clean(lev, 2), GRASS, y >= seam)
    wear = 1 - ((x - 240) / 190) ** 2 - ((y - 172) / 36) ** 2 + (fbm(u, v, 16, 4, 531, 3) - 0.5) * 1.5
    d = fbm(u, v, 20, 3, 532, 3)
    lay(cv, clean((d > 0.33) + (d > 0.66).astype(float), 2), [HAIR[2], DIRT[2], DIRT[3]], (y >= HORIZON) & (wear > 0.35))
    lay(cv, x * 0, [GRASS[3]], (y >= HORIZON) & (wear > 0.2) & (wear <= 0.35))
    scatter_field(cv, wear)
    return cv


def scatter_field(cv: Cv, wear: np.ndarray) -> None:
    """풀포기와 자갈. 가까울수록 크고 가운데 닳은 자리에는 드물다"""
    r = rng(540)
    yy = 99.0
    while yy < BH + 8:
        s = (yy - 60) / 45
        gap = 5 + s * 6
        xx = r.uniform(-gap, 0)
        while xx < BW:
            px, py = int(xx), int(yy + r.uniform(-1.6, 1.6) * s)
            w = wear[min(max(py, 0), BH - 1), min(max(px, 0), BW - 1)]
            if w < 0.3 and r.random() < 0.6:
                near = max(1, round(s * r.uniform(0.7, 1.35)))
                cols = (GRASS[1], GRASS[3], GRASS[4]) if r.random() < 0.7 else (GRASS[0], GRASS[2], GRASS[3])
                blade(cv, px, py, near, cols, int(r.integers(1 << 30)))
            elif w > 0.45 and r.random() < 0.07:
                k = max(1, round(s * 0.8))
                cv.oval(px, py, k * 2 + 2, k + 1, HAIR[2]).oval(px, py - 1, k * 2, k + 1, DIRT[3]).rect(px + 1, py - 1, k, 1, DIRT[4])
            xx += gap * r.uniform(0.6, 1.4)
        yy += 2.0 + s * 2.6


def cave_ground(cv: Cv, ramp: list[str], seed: int, glow: np.ndarray, other: list[str] | None = None) -> None:
    """갈라진 바위 바닥. 가운데는 틈을 줄여 차분하게 둔다. other는 일부 바위에 섞을 색 단계"""
    x, _ = mesh(BW, BH)
    u, v, y = ground_uv()
    r = rng(seed)
    j = [(r.random((40, 40)) - 0.5) * 0.8 for _ in range(2)]
    wu = u + (fbm(u, v, 16, 8, seed + 1, 2) - 0.5) * 16
    ci, cj, f1, f2, dx, dy = worley(wu / 46 + 20, v / 17, *j)
    n = fbm(u, v, 20, 7, seed + 2, 3)
    calm = np.clip(1.25 - ((x - 240) / 190) ** 2 - ((y - 170) / 60) ** 2, 0, 1)
    tone = (r.random((40, 40))[cj, ci] - 0.5) * (1.3 - calm * 0.9)
    lev = 2.5 + tone + (n - 0.5) * (2.6 - calm * 1.0) + glow
    lev = np.where(f2 - f1 < 0.035 + 0.03 * (1 - calm), lev - 1.3 + calm * 0.35, lev)
    lev = np.where(y < 101 + n * 6, lev - 1, lev)
    lay(cv, clean(np.clip(np.floor(lev), 0, len(ramp) - 1), 2), ramp, y >= HORIZON)
    if other:
        pick = rng(seed, 3).random((40, 40))[cj, ci] > 0.35 + calm * 0.55
        lay(cv, clean(np.clip(np.floor(lev), 0, len(ramp) - 1), 2), other, (y >= HORIZON) & pick)
    for _ in range(46):
        px, py = int(r.integers(0, BW)), int(r.integers(100, BH))
        s = (py - 60) / 45
        if calm[py, px] > 0.45 or r.random() < 0.25:
            continue
        one = Cv(40, 30)
        stone(one, 18, 14, 2.5 + s * 2.2, 2 + s * 1.5, int(r.integers(9999)), ramp, facet=3 + s, bias=-0.3, flat=0.7)
        cv.oval(px + 18 - round(2.5 + s * 2), py + 14, round(6 + s * 4.4), max(2, round(s * 1.6)), ramp[0])
        paste_in(cv, one, px, py)


def paste_in(cv: Cv, one: Cv, x: int, y: int) -> None:
    """캔버스 밖으로 나가는 부분을 잘라 얹는다"""
    cv.paste(one.im.crop((max(0, -x), max(0, -y), min(one.w, cv.w - x), min(one.h, cv.h - y))), max(0, x), max(0, y))


def glow_at(pts: list[tuple[int, int, float, float]]) -> np.ndarray:
    x, y = mesh(BW, BH)
    out = np.zeros(x.shape)
    for gx, gy, rad, amp in pts:
        out = np.maximum(out, amp * np.clip(1 - np.hypot(x - gx, (y - gy) * 1.15) / rad, 0, 1))
    return out


def lumps(seed: int, low: float, wide: float, tall: float) -> np.ndarray:
    """아래로 둥글게 처진 바위 덩어리들의 아랫선"""
    r = rng(seed)
    i, line, at = np.arange(BW), np.full(BW, low), -wide
    while at < BW + wide:
        rad = wide * r.uniform(0.5, 1.5)
        u = np.clip(np.abs(i - at) / rad, 0, 1)
        line = np.maximum(line, low + tall * r.uniform(0.1, 1) * np.sqrt(1 - u * u))
        at += rad * r.uniform(0.8, 1.4)
    return np.round(line)[None, :]


def vault(cv: Cv, ramp: list[str], steps: dict[str, str], seed: int, hang: Callable[[Cv], None], where: np.ndarray | bool = True) -> None:
    """천장 덩어리와 거기 매달린 종유석. 위로 갈수록 한 단계씩 그늘에 잠겨 맨 위는 ramp[0] 한 빛깔로 끝난다.
    화면이 높으면 게임이 이 색을 위로 잇는다"""
    _, y = mesh(BW, BH)
    crag(cv, (y < lumps(seed, 9, 22, 13)) & where, ramp, seed + 1, 17, 11, -0.2)
    hang(cv)
    for k, (low, wide, tall) in enumerate(((9, 12, 7), (6, 10, 5))):
        m = (y < lumps(seed + 2 + k, low, wide, tall)) & where
        cv.paste(Image.fromarray(np.where(m[:, :, None], np.array(cv.recolor(steps).im), 0).astype(np.uint8), "RGBA"), 0, 0)
    lay(cv, y * 0, [ramp[0]], (y < lumps(seed + 4, 3, 11, 5)) & where)


def flat_top(cv: Cv, name: str) -> None:
    """위 두 줄은 통째로 한 빛깔이어야 화면 위쪽에 이어 붙여도 세로 줄무늬가 생기지 않는다"""
    assert len(np.unique(np.array(cv.im)[:2].reshape(-1, 4), axis=0)) == 1, f"{name}: 위 두 줄에 여러 색이 있음"


def bg_cave() -> Cv:
    cv = Cv(BW, BH)
    x, y = mesh(BW, BH)
    glow = glow_at([(178, 52, 95, 2.0), (302, 52, 95, 2.0), (30, 50, 70, 1.0), (450, 50, 70, 1.0)])
    crag(cv, y < HORIZON + 4, CAVE_R, 700, 26, 30, -1.7 + glow - np.clip((26 - y) / 26, 0, 1))
    # 안쪽으로 이어지는 굴
    wob = (fbm(x, y, 9, 9, 701, 2) - 0.5) * 9
    r1 = np.hypot((x - 240 + wob) / 36, (y - 74) / 42)
    lay(cv, x * 0 + 1, [INK, ROCK[0]], (r1 < 1.14) & (y < 100))
    lay(cv, x * 0, [INK], (r1 < 1) & (y < 100))
    lay(cv, x * 0, [ROCK[0]], (np.hypot((x - 243 + wob) / 18, (y - 84) / 22) < 1) & (y < 100))
    cave_ground(cv, CAVE_R, 710, glow_at([(178, 100, 120, 0.7), (302, 100, 120, 0.7)]) - 0.15)
    def teeth(to: Cv) -> None:
        hang = rng(720)
        for k in range(34):
            cx = k * 14.5 + hang.uniform(-5, 5)
            ln = 6 + hang.uniform(10, 34) * (0.55 if 190 < cx < 290 else 1)
            lit = 1 if 120 < cx < 360 else 0
            spike(to, cx, -6, int(ln), hang.uniform(4, 8), 730 + k, [INK, ROCK[0], ROCK[1], ROCK[1 + lit], ROCK[2 + lit], ROCK[3 + lit]], down=True)
    vault(cv, [INK, INK, ROCK[0], ROCK[1], ROCK[2]], dict(zip(CAVE_R[1:], CAVE_R)), 775, teeth)
    for k, (cx, tp, bt, rr) in enumerate([(20, 52, 104, 11), (44, 74, 105, 7), (92, 62, 101, 9), (112, 80, 103, 6), (146, 76, 100, 6),
                                          (336, 72, 101, 7), (352, 84, 103, 5), (392, 58, 102, 10), (440, 70, 104, 8), (462, 48, 105, 12)]):
        spike(cv, cx, tp, bt, rr, 780 + k, CAVE_R)
    for tx in (178, 302):
        cv.paste(torch(0 if tx < 240 else 2, line=False), tx - 10, 55)
    return cv


def bg_den() -> Cv:
    cv = Cv(BW, BH)
    x, y = mesh(BW, BH)
    fires = [(172, 48), (308, 44), (96, 62), (392, 58)]
    glow = glow_at([(fx, fy, 62, 1.7) for fx, fy in fires] + [(240, 66, 80, 1.9)])
    crag(cv, y < HORIZON + 4, DEN_R, 800, 24, 34, -1.6 + glow - np.clip((22 - y) / 22, 0, 1))
    cave_ground(cv, DEN_FLOOR, 810, glow_at([(240, 104, 150, 0.8)]) - 0.35, [INK, PURPLE[0], PURPLE[1], STEEL[1], IVORY[0], IVORY[1]])
    def teeth(to: Cv) -> None:
        hang = rng(820)
        for k in range(30):
            cx = k * 16.5 + hang.uniform(-5, 5)
            ln = 6 + hang.uniform(8, 30) * (0.5 if 180 < cx < 300 else 1)
            spike(to, cx, -6, int(ln), hang.uniform(4, 8), 830 + k, [INK, PURPLE[0], PURPLE[1], PURPLE[1], STEEL[1], IVORY[0]], down=True)
    vault(cv, [INK, INK, PURPLE[0], PURPLE[1], PURPLE[1]], dict(zip(DEN_R[1:], DEN_R)) | {HAIR[2]: PURPLE[1]}, 855, teeth)
    for k, (cx, tp, bt, rr) in enumerate([(18, 50, 104, 11), (42, 74, 104, 7), (126, 70, 101, 8), (142, 84, 102, 5),
                                          (344, 74, 101, 7), (360, 62, 102, 9), (430, 72, 104, 8), (458, 46, 105, 12)]):
        spike(cv, cx, tp, bt, rr, 860 + k, DEN_R)
    cv.paste(altar(line=False), 204, 46)
    for k, (fx, fy) in enumerate(fires):
        cv.paste(wisp(k % 3), fx - 10, fy - 14)
    return cv


# ---------------------------------------------------------------- 예시 지도와 검사

def demo(ts: dict[str, Cv], ps: dict[str, Cv], kind: str) -> Cv:
    """16x12칸 예시 지도. 이음매와 벽 높이감 확인용"""
    cw, ch = 16, 12
    cv = Cv(cw * T, ch * T)
    r = rng(900)
    pre = {"field": ("cliffTop", "cliffFace", "cliffBase"), "cave": ("ctop", "cface", "cbase"), "den": ("dtop", "dface", "dbase")}[kind]
    nb = 2 if kind == "field" else 3
    plan = ["################", "################", "####........####", "###..........###", "##............##", "#..............#",
            "#......##......#", "#......##......#", "#..............#", "##............##", "###..........###", "################"]
    road = {(x, y) for x, y in [(7, 2), (8, 2), (7, 3), (8, 3), (6, 4), (7, 4), (6, 5), (5, 5), (5, 6), (4, 6), (5, 7), (4, 7), (4, 8), (5, 8), (5, 9), (6, 9), (6, 10), (7, 10), (7, 9)]}
    solid = lambda i, j: not (0 <= i < cw and 0 <= j < ch) or plan[j][i] == "#"
    for j in range(ch):
        for i in range(cw):
            if solid(i, j):
                name = pre[0] + str(r.integers(2))
                if not solid(i, j + 1):
                    name = pre[2] + str(r.integers(nb))
                elif not solid(i, j + 2):
                    name = pre[1] + str(r.integers(3))
            elif (i, j) in road and kind == "field":
                near = [(i, j - 1), (i + 1, j), (i, j + 1), (i - 1, j)]
                mask = sum(1 << k for k, p in enumerate(near) if p not in road and not solid(*p))
                name = f"medge{mask}" if mask else f"path{r.integers(4)}"
            else:
                floor, more = ("grass6", "flower") if kind == "field" else (f"{pre[0][0]}floor5", f"{pre[0][0]}extra")
                name = f"{more}{r.integers(2)}" if r.random() < 0.07 else f"{floor[:-1]}{r.integers(int(floor[-1]))}"
            cv.paste(ts[name], i * T, j * T)
    put = {
        "field": [("gate0", 192, 70), ("tree0", 100, 112), ("tree1", 300, 128), ("shrine0", 268, 232), ("bush0", 128, 128), ("rock1", 60, 160), ("rock0", 330, 170), ("stump0", 74, 206), ("sign0", 160, 100), ("chest0", 210, 150), ("bush0", 340, 212), ("tree0", 36, 262)],
        "cave": [("torch0", 130, 60), ("torch1", 254, 60), ("stalag0", 60, 130), ("stalag0", 330, 150), ("bones0", 120, 190), ("rock1", 280, 230), ("rock0", 90, 220), ("web0", 100, 72), ("chest1", 210, 110), ("gate0", 192, 58)],
        "den": [("altar0", 192, 96), ("wisp0", 130, 90), ("wisp1", 254, 84), ("wisp2", 70, 150), ("stalag0", 60, 200), ("stalag0", 320, 140), ("bones0", 250, 200), ("rock1", 130, 236), ("chest0", 290, 210)],
    }[kind]
    for name, px, py in sorted(put, key=lambda q: q[2]):
        p = ps[name]
        cv.paste(p, px - p.w // 2, py - p.h)
    return cv


def check(im: Image.Image, name: str) -> None:
    bad = off_palette(im)
    if bad:
        raise ValueError(f"{name}: 공용 색에 없는 색 {bad}")
    if set(np.unique(np.array(im)[:, :, 3])) - {0, 255}:
        raise ValueError(f"{name}: 반투명 픽셀이 있음")


def clipped(cv: Cv) -> bool:
    """외곽선이 아닌 색이 캔버스 끝에 닿으면 그림이 잘린 것으로 본다"""
    a = np.array(cv.im)
    ink = (a[:, :, :3] == rgba(INK)[:3]).all(2)
    bad = (a[:, :, 3] > 0) & ~ink
    return bool(bad[0].any() or bad[-1].any() or bad[:, 0].any() or bad[:, -1].any())


def main() -> None:
    ts, ps = tiles(), props()
    for n, c in ts.items():
        if not alpha(c).all() or (c.w, c.h) != (T, T):
            raise ValueError(f"타일 {n}: 빈 픽셀 또는 크기 오류")
    for n, c in ps.items():
        ys = np.nonzero(alpha(c).any(1))[0]
        if len(ys) == 0 or c.h - 1 - ys[-1] > 2:
            raise ValueError(f"소품 {n}: 비었거나 아래 여백이 2px 초과")
        if clipped(c):
            raise ValueError(f"소품 {n}: 캔버스 끝에서 잘림")
    tim, tpos = atlas(ts, width=264, pad=1)
    pim, ppos = atlas(ps, width=512, pad=1)
    bgs = {"bg_field": bg_field(), "bg_cave": bg_cave(), "bg_den": bg_den()}
    check(tim, "tiles")
    check(pim, "props")
    for n, c in bgs.items():
        check(c.im, n)
        flat_top(c, n)
        if not alpha(c).all() or (c.w, c.h) != (BW, BH):
            raise ValueError(f"{n}: 빈 픽셀 또는 크기 오류")
    save(tim, "tiles.png", tpos)
    save(pim, "props.png", ppos)
    for n, c in bgs.items():
        save(c.im, f"{n}.png")
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(tim, out / "world_tiles.png", 5, bg="#ffffff")
        preview(pim, out / "world_props.png", 3)
        for n, c in bgs.items():
            preview(c.im, out / f"world_{n}.png", 3)
        for k in ("field", "cave", "den"):
            preview(demo(ts, ps, k).im, out / f"world_map_{k}.png", 3)


if __name__ == "__main__":
    main()
