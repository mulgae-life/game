"""버들골(마을) 타일, 소품, 배경을 그린다.

실행: python3 tools/art/region_town.py [미리보기 폴더]
- 출력: public/assets/의 tiles_town·props_town(png, json)과 bg_town.png
- 미리보기 폴더를 주면 확대 그림과 30x24칸 마을 지도를 그곳에 저장
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import world as W
from pix import INK, OUT, PAL, ROOT, Cv, atlas, preview, rgba, save
from world import T, alpha, clean, fbm, ink, lay, mesh, pebble, rng, rock_field, spots, stone, tube, tuft

GRASS, LEAF, DIRT, ROCK = PAL["grass"], PAL["leaf"], PAL["dirt"], PAL["rock"]
STEEL, LACQ, BRASS, RED = PAL["steel"], PAL["lacquer"], PAL["brass"], PAL["red"]
BLUE, TEAL, IVORY, PURPLE = PAL["blue"], PAL["teal"], PAL["ivory"], PAL["purple"]
FIRE, PAPER, HAIR, NIGHT = PAL["fire"], PAL["paper"], PAL["hair"], PAL["night"]
WATER, ROSE, FOX = PAL["water"], PAL["rose"], PAL["fox"]

BARK = [HAIR[0], ROCK[1], ROCK[2], ROCK[3], ROCK[4]]
WOOD = [DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
WILLOW = LEAF
GRANITE = [ROCK[0], ROCK[1], IVORY[0], IVORY[0], IVORY[1], IVORY[2]]


def vn(x: np.ndarray, y: np.ndarray, cx: float, cy: float, seed: int) -> np.ndarray:
    return W.vnoise(x / cx, y / cy, rng(seed).random((64, 64)))


# ---------------------------------------------------------------- 타일

STONE = [ROCK[1], ROCK[2], ROCK[3], IVORY[0], ROCK[4], IVORY[1]]
N_, E_, S_, W_, NE_, SE_, SW_, NW_ = 1, 2, 4, 8, 16, 32, 64, 128


def t_grass(var: int) -> Cv:
    """사냥터 풀밭보다 성기고 짧은 마당 풀. 눈에 띄는 얼룩이 없어야 되풀이가 보이지 않는다"""
    cv = Cv(T, T).rect(0, 0, T, T, GRASS[2])
    r = rng(1900 + var)
    # 누운 풀결: 짧고 가는 어두운 획과 밝은 획
    for i, (x, y) in enumerate(spots(1905 + var, 9, 1, T - 5, 5)):
        c = GRASS[1] if i % 3 else GRASS[3]
        ln = int(r.integers(2, 5))
        cv.rect(x, y, ln, 1, c)
        if i % 2:
            cv.rect(x + 1, y + 1, max(1, ln - 2), 1, c)
    for i, (tx, ty) in enumerate(spots(1910 + var, 3 + var % 3, 0, T - 3, 7)):
        tuft(cv, tx, ty, i + var, 1, hi=4 if i == 0 and var % 2 else 3)
    if var == 5:
        # 토끼풀 한 무더기
        for x, y in ((9, 9), (12, 11), (8, 12), (13, 8)):
            cv.dots([(x, y), (x + 1, y), (x, y + 1)], GRASS[3]).px(x + 1, y + 1, GRASS[1])
    return cv


def t_flower(var: int) -> Cv:
    cv = t_grass(var + 1)
    pet, core, shade = [(BRASS[3], BRASS[1], BRASS[2]), (IVORY[3], BRASS[2], IVORY[1])][var]
    for i, (x, y) in enumerate(spots(1930 + var, 4, 2, T - 6, 6)):
        cv.dots([(x + 1, y + 3), (x + 1, y + 4), (x + 2, y + 4)], GRASS[0]).px(x, y + 3, LEAF[3])
        if i % 3 < 2:
            cv.dots([(x + 1, y), (x, y + 1), (x + 2, y + 1)], pet).px(x + 1, y + 2, shade).px(x + 1, y + 1, core)
        else:
            cv.dots([(x, y + 1), (x + 1, y + 1)], pet).px(x + 1, y + 2, shade)
    return cv


def t_path(var: int) -> Cv:
    """다져진 마당 흙. 발에 닳은 옅은 자리, 비질 자국, 잔돌"""
    cv = Cv(T, T).rect(0, 0, T, T, DIRT[2])
    r = rng(1940 + var)
    for i, (x, y) in enumerate(spots(1945 + var, 2 + var, 1, T - 8, 6)):
        c, ln = (DIRT[3], HAIR[2])[i % 2], int(r.integers(3, 7))
        cv.rect(x + 1, y, ln - 1, 1, c)
        if i % 3 == 0:
            cv.rect(x, y + 1, ln - 1, 1, c)
    for i, (px, py) in enumerate(spots(1960 + var, 1 + var % 2, 2, T - 6, 9)):
        if var == 1:
            pebble(cv, px, py, [HAIR[2], DIRT[2], DIRT[3], DIRT[4]], big=True)
        else:
            cv.px(px, py, DIRT[4]).px(px + 1, py, DIRT[3]).rect(px, py + 1, 2, 1, HAIR[2])
    if var == 3:
        tuft(cv, 8, 14, 2, 1, 3)
    return cv


def t_stone(var: int) -> Cv:
    """돌 깐 마당. 넓적한 막돌 사이로 풀이 돋는다"""
    cv = Cv(T, T)
    tone, edge, dx, dy = rock_field(T, T, 8, 8, 1970, var, (0,))
    lev = 2.35 + (tone - 0.5) * 1.1 - (dx * 0.8 + dy) * 0.9
    # 칸 경계에 걸친 돌은 모든 변종이 같으므로 밝은 모서리를 주지 않는다
    rimmed = np.isin(tone, np.concatenate([tone[0], tone[-1], tone[:, 0], tone[:, -1]]))
    lev = np.where(edge < 0.11, 0.5, np.clip(lev, 2, np.where(rimmed, 2.9, 3.9)))
    lay(cv, clean(np.floor(lev)), [HAIR[2], HAIR[2], ROCK[3], ROCK[4]])
    for i, (x, y) in enumerate(spots(1980 + var, 14, 1, T - 4, 3)):
        if edge[y + 1, x + 1] < 0.09 and i % 2 == 0:
            cv.dots([(x, y), (x + 1, y + 1)], GRASS[3]).px(x + 1, y, GRASS[2])
    return cv


# 잔잔한 곳, 긴 물결, 짧은 물결, 겹물결. 길이와 자리를 달리해 줄지어 보이지 않게 한다
WAVES = [(), ((2, 6, 13), (12, 18, 6)), ((13, 3, 8),), ((3, 15, 9), (7, 18, 12))]


def t_water(k: int) -> Cv:
    """잔잔한 못. 짝수와 그다음 홀수가 같은 물결의 두 순간이라 번갈아 쓰면 일렁인다"""
    cv = Cv(T, T).rect(0, 0, T, T, WATER[2])
    kind, frame = k // 2, k % 2
    for i, (x, y, ln) in enumerate(WAVES[kind]):
        o = (1 if i % 2 else -1) * frame
        cv.rect(x + o, y + 1, ln, 1, WATER[1]).rect(x + o + 2, y + 2, max(1, ln - 6), 1, WATER[1])
        cv.rect(x + o + 1 + frame, y, ln - 4 - frame, 1, WATER[3])
        if (i + frame) % 2 == 0:
            cv.rect(x + o + 2, y, 2, 1, WATER[4])
    return cv


def edge_dist(mask: int, var: int, amp: float = 5.0, R: int = 13) -> tuple[np.ndarray, np.ndarray]:
    """풀밭 경계까지의 거리(안쪽이 양수)와 경계가 보는 방향(위쪽 경계 1, 아래쪽 -1).
    칸 양 끝에서 풀이 늘 4px 들어오게 해 어느 변종과도 이어진다"""
    x, y = mesh(T, T)
    q, z = np.arange(T), T - 1
    def wob(k: int) -> np.ndarray:
        n = vn(q * 1.0, q * 0.0, 3.2, 9, 1990 + k * 2 + var)
        return 3.6 + (n - 0.42) * amp * np.clip(np.minimum(q, z - q) / 4, 0, 1)
    best, face = np.full(x.shape, 99.0), np.zeros(x.shape)
    def put(d: np.ndarray, f: float, where: np.ndarray | bool = True) -> None:
        nonlocal best, face
        m = (d < best) & where
        best, face = np.where(m, d, best), np.where(m, f, face)
    for bit, d, f in ((N_, y - wob(0)[None, :], 1), (S_, z - y - wob(1)[None, :], -1), (W_, x - wob(2)[:, None], 0), (E_, z - x - wob(3)[:, None], 0)):
        if mask & bit:
            put(d, f)
    for a, b, diag, cx, cy, f in ((N_, W_, NW_, 0, 0, 1), (N_, E_, NE_, z, 0, 1), (S_, W_, SW_, 0, z, -1), (S_, E_, SE_, z, z, -1)):
        ax, ay = np.abs(x - cx), np.abs(y - cy)
        if mask & a and mask & b:
            put(R - 3.6 - np.hypot(R - ax, R - ay), f, (ax < R) & (ay < R))
        elif mask & diag:
            put(np.hypot(ax, ay) - 4.0, f)
    return best, face


def edged(kind: str, base: Cv, mask: int, var: int, dirt: int = 0) -> Cv:
    """흙길·돌마당·못의 가장자리에 풀밭이 밀고 들어온 칸. dirt는 돌마당에서 흙길과 맞닿은 쪽"""
    # 못은 var가 물결의 순간이므로 물가 모양을 같게 둔다
    d, face = edge_dist(mask, 0, 3.2, 19) if kind == "water" else edge_dist(mask, var, 7.0)
    x, y = mesh(T, T)
    cv = base.copy()
    zero = x * 0
    if kind == "path":
        lay(cv, zero, [DIRT[2]], (d < 4))
        lay(cv, zero, [HAIR[2]], (d < 1.6) & (face >= 0))
        lay(cv, zero, [DIRT[3]], (d < 1.2) & (face < 0))
    elif kind == "stone":
        if dirt:
            # 닳아 떨어진 돌 끝으로 흙이 밀려든다
            soil, _ = edge_dist(dirt, 2 + var, 9.0, 9)
            worn = t_path((mask + dirt) % 3)
            for i, j in zip(*np.nonzero(soil < 0)):
                cv.px(int(j), int(i), worn.im.getpixel((int(j), int(i))))
            lay(cv, zero, [HAIR[2]], (soil >= 0) & (soil < 1.1))
            for i, (px, py) in enumerate(spots(1995 + dirt, 9, 0, T - 3, 4)):
                if soil[py:py + 2, px:px + 3].max() < -0.2:
                    cv.rect(px, py, 3, 1, ROCK[4]).rect(px, py + 1, 3, 1, HAIR[2])
        lay(cv, zero, [HAIR[2]], d < 1.2)
    else:
        depth = np.where(face > 0, 5.0, np.where(face < 0, 1.2, 2.4))
        foam = (d >= depth) & (d < depth + 1.2) & (np.mod(x + y * 2 + var * 3, 9) < 6)
        lay(cv, zero, [WATER[3]], foam)
        lay(cv, zero, [WATER[1]], (d >= depth) & (d < depth + 1.2) & ~foam)
        ripple = np.mod(x * 2 + y * 2 + 5 + var * 2, 17) < 8
        lay(cv, zero, [WATER[3]], (d >= depth + 3.6) & (d < depth + 4.5) & ripple & (d < 90))
        lay(cv, zero, [DIRT[1]], d < depth)
        lay(cv, zero, [DIRT[2]], (d < 1.8) & (face >= 0))
        lay(cv, zero, [DIRT[0]], (d >= depth - 1) & (d < depth))
    turf = t_grass(1)
    for (i, j) in zip(*np.nonzero(d < 0)):
        cv.px(int(j), int(i), "#%02x%02x%02x" % turf.im.getpixel((int(j), int(i)))[:3])
    # 삐죽한 풀 끝
    lip = (d >= -1.1) & (d < 0)
    lay(cv, np.mod(x * 3 + y * 5 + (0 if kind == "water" else var), 4) // 2, [GRASS[3], GRASS[4]] if kind != "water" else [GRASS[4], GRASS[3]], lip)
    lay(cv, zero, [GRASS[2]], (d >= 0) & (d < 1.1) & (np.mod(x * 5 + y * 3 + (0 if kind == "water" else var), 7) < 2))
    return cv


def edge_masks() -> list[int]:
    """여덟 이웃 가운데 풀밭인 쪽의 조합. 대각선은 양옆이 모두 이어진 때만 센다"""
    out = []
    for m in range(1, 256):
        ok = all(not (m & diag and m & (a | b)) for diag, a, b in ((NE_, N_, E_), (SE_, S_, E_), (SW_, S_, W_), (NW_, N_, W_)))
        if ok:
            out.append(m)
    return out


def yard_masks() -> list[tuple[int, int]]:
    """돌마당 한 칸의 (풀밭인 쪽, 흙길인 쪽) 조합. 흙길이 하나라도 있는 것만"""
    out = []
    for sides in range(81):
        g = sum(b for k, b in enumerate((N_, E_, S_, W_)) if sides // 3**k % 3 == 1)
        p = sum(b for k, b in enumerate((N_, E_, S_, W_)) if sides // 3**k % 3 == 2)
        free = [c for c, a in ((NE_, N_ | E_), (SE_, S_ | E_), (SW_, S_ | W_), (NW_, N_ | W_)) if not (g | p) & a]
        for t in range(3 ** len(free)):
            gg = g + sum(c for k, c in enumerate(free) if t // 3**k % 3 == 1)
            pp = p + sum(c for k, c in enumerate(free) if t // 3**k % 3 == 2)
            if pp:
                out.append((gg, pp))
    return out


def rampart(var: int) -> tuple[Cv, Cv, Cv]:
    """성벽. 윗면 길, 기와를 얹은 앞면 위 칸, 앞면 아래 칸"""
    st = [ROCK[0], ROCK[1], ROCK[2], IVORY[0], IVORY[1], IVORY[2]]
    x, y = mesh(T, T * 2)
    off, tone = np.array([0, 6, 3, 9, 5, 0]), rng(2900, var).random((6, 3))
    tone[:, 0] = rng(2901).random(6)
    row = np.clip(np.floor((y - 3) / 9), 0, 5).astype(int)
    u = np.mod(x + off[row], T)
    col = np.floor(u / 12).astype(int)
    fx, fy = u - col * 12, np.mod(y - 3, 9)
    n = vn(np.mod(x, T), y, 6, 5, 2910 + var)
    lev = 3.0 + (tone[row, col] - 0.5) * 1.4 + (n - 0.5) * 1.0 * np.clip(np.minimum(x, T - 1 - x) / 3, 0, 1)
    lev = np.where((fx < 1) | (fy >= 8), 1.0, np.where((fy < 1) | (fx < 2), lev + 0.9, np.where((fx >= 11) | (fy >= 7), lev - 0.8, lev)))
    lev = lev - np.interp(y, [12, 14, 34, 48], [1.0, 0.0, 0.0, 0.8])
    col2 = Cv(T, T * 2)
    lay(col2, clean(np.clip(np.floor(lev), 0, 5)), st)
    capstone(col2, 0, T, 1)
    col2.rect(0, 0, T, 1, STEEL[0])
    lay(col2, clean((n > 0.5) * 1.0), [GRASS[0], GRASS[1]], y > 44 + (n - 0.5) * 3 * np.clip(np.minimum(x, T - 1 - x) / 3, 0, 1))
    for i, tx in enumerate((1, 7, 12, 18)):
        tuft(col2, tx, 43 + (i + var) % 2, i + var, 0, 3)
    top = Cv(T, T)
    t2, edge, dx, dy = rock_field(T, T, 12, 8, 2920, var, (0,))
    lay(top, clean(np.where(edge < 0.09, 0.0, np.clip(np.floor(2.3 + (t2 - 0.5) * 1.6 - dy * 0.6), 1, 3))), [ROCK[0], ROCK[1], HAIR[2], ROCK[2]])
    up, dn = Cv(T, T), Cv(T, T)
    up.paste(col2.im.crop((0, 0, T, T)), 0, 0)
    dn.paste(col2.im.crop((0, T, T, T * 2)), 0, 0)
    return top, up, dn


def tiles() -> dict[str, Cv]:
    out = {f"tgrass{i}": t_grass(i) for i in range(6)} | {f"tflower{i}": t_flower(i) for i in range(2)}
    out |= {f"tpath{i}": t_path(i) for i in range(4)} | {f"tstone{i}": t_stone(i) for i in range(4)} | {f"twater{i}": t_water(i) for i in range(8)}
    for i in range(3):
        top, up, dn = rampart(i)
        if i < 2:
            out[f"ttop{i}"] = top
        out[f"tface{i}"], out[f"tbase{i}"] = up, dn
    for kind in ("path", "stone", "water"):
        for m in edge_masks():
            for v in range(2):
                out[f"t{kind}_{m}_{v}"] = edged(kind, out[f"t{kind}{v if kind == 'water' else v * 2}"], m, v)
    for g, p in yard_masks():
        out[f"tyard_{g}_{p}"] = edged("stone", out[f"tstone{(g + p) % 4}"], g, 0, p)
    return out


# ---------------------------------------------------------------- 버드나무

def frond(lev: np.ndarray, full: np.ndarray, pts: list[tuple[float, float]], w: float, tone: float, k: int) -> None:
    """실가지 하나. 왼쪽은 빛, 오른쪽 한 줄은 그늘이라 겹쳐도 가닥이 갈라져 보인다"""
    h, wd = lev.shape
    seg = [math.hypot(q[0] - p[0], q[1] - p[1]) for p, q in zip(pts, pts[1:])]
    total, run = sum(seg), 0.0
    dark, body = {}, {}
    for (x0, y0), (x1, y1), ln in zip(pts, pts[1:], seg):
        for i in range(max(1, math.ceil(ln * 2))):
            t = i / max(1, math.ceil(ln * 2))
            s = (run + ln * t) / total
            px, py = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            ww = max(1, round(w * min(1, 0.6 + s * 3) * min(1, (1.02 - s) * 3.2)))
            left, j = round(px - ww / 2), round(py)
            # 휜 등은 밝고, 늘어질수록 어둡고, 끝잎은 다시 빛을 받는다
            v = tone + 0.75 * math.exp(-((s - 0.13) / 0.17) ** 2) - 0.75 * s + (0.7 if s > 0.86 else 0)
            beat = (j + k * k * 3 + k // 3) % (5 + k % 3)
            for c in range(ww):
                body[(left + c, j)] = v + (0.55 if c == 0 else -0.25 if c == ww - 1 else 0) + (0.3 if beat < 2 else -0.1) * min(1, s * 2.5)
            # 마주난 잎이 삐죽 나온다
            if s > 0.25 and beat == 0:
                body[(left - 1, j + 1)] = v + 0.5
            if s > 0.25 and beat == 3:
                body[(left + ww, j + 1)] = v - 0.4
            dark[(left + ww, j)] = v - 1.7
        run += ln
    for q in (dark, body):
        for (i, j), v in q.items():
            if 0 <= i < wd and 0 <= j < h and (q is body or full[j, i]):
                lev[j, i], full[j, i] = v, True


def silk_lamp(cv: Cv, x: int, y: int, ramp: tuple[str, str, str], tail: str = RED[2], glow: bool = True) -> None:
    """늘어진 가지에 매단 비단 등. (x, y)는 꼭지 자리"""
    a, b, c = ramp
    core = FIRE[4] if glow else IVORY[3]
    cv.rect(x - 1, y, 3, 1, BRASS[1])
    cv.grid(x - 4, y + 1, [
        ".kbbbbbk.",
        "kbccbbbak",
        "kcwccbbak",
        "kcwwcbbak",
        "kcwccbbak",
        "kbccbbaak",
        ".kbbbaak.",
        "..kyyyk..",
    ], {"a": a, "b": b, "c": c, "w": core, "y": BRASS[2], "k": INK})
    cv.dots([(x, y + 9), (x, y + 10)], tail).dots([(x - 1, y + 11), (x, y + 11), (x + 1, y + 11), (x - 1, y + 12), (x + 1, y + 12)], tail)


LAMPS = {"red": (RED[1], RED[2], RED[3]), "blue": (BLUE[2], BLUE[3], BLUE[4]), "gold": (BRASS[1], BRASS[2], BRASS[3]),
         "teal": (TEAL[1], TEAL[2], TEAL[3]), "rose": (ROSE[0], ROSE[1], ROSE[2])}


def slip(cv: Cv, x: int, y: int, c: str, shade: str, k: int = 0) -> None:
    """소원과 안부를 적어 묶은 쪽지. k에 따라 길이와 나부끼는 쪽이 다르다"""
    ln, d = (9, 11, 8, 10)[k % 4], (0, 1, -1, 1, 0)[k % 5]
    one = Cv(cv.w, cv.h)
    for j in range(ln):
        o = d * (j * 3 // ln)
        one.rect(x + o, y + j, 4, 1, c).px(x + o + 3, y + j, shade)
        if 2 <= j < ln - 2 and j != ln // 2:
            one.px(x + o + 1, y + j, IVORY[0])
    one.rect(x, y, 4, 1, shade)
    lay(cv, mesh(cv.w, cv.h)[0] * 0, [INK], alpha(one.copy().outline()))
    cv.paste(one, 0, 0).rect(x + 1, y - 2, 1, 2, RED[2]).px(x + 2, y - 1, RED[2])


def cascade(lev: np.ndarray, full: np.ndarray, cx: float, top: float, hw: float, dome: float, fall: float,
            tone: float, seed: int, notch: float = 0.0, w: float = 3.2) -> None:
    """한 가지에서 분수처럼 퍼져 쏟아지는 잎 폭포. notch만큼 가운데를 짧게 해 안쪽을 보인다"""
    r = rng(seed)
    one, mask = np.zeros(lev.shape), np.zeros(lev.shape, bool)
    n = max(7, round(hw * 1.15))
    order = sorted(range(n), key=lambda k: -abs(-1 + 2 * k / (n - 1)) + r.uniform(-0.3, 0.3))
    for k in order:
        q = -1 + 2 * k / (n - 1)
        # 서너 가닥씩 뭉쳐 길이가 들쭉날쭉하다
        lump = math.sin(k * 1.9 + seed) * 0.13 + r.uniform(-0.1, 0.1)
        ln = max(8.0, fall * (0.80 + 0.2 * abs(q) + lump) - notch * math.exp(-(q / 0.5) ** 2))
        ax, ay, dx = cx + q * hw * 0.25, top + 3 * q * q, q * (hw * 0.78 - 2)
        dy = dome * (0.35 + 0.65 * abs(q))
        pts = [(ax + dx * math.sin(t), ay + dy * (1 - math.cos(t))) for t in np.linspace(0, math.pi / 2, 7)]
        sway = r.uniform(-1.6, 1.6)
        for m in range(1, 9):
            u = m / 8
            pts.append((ax + dx + sway * math.sin(u * 2.6) + q * 1.5 * u, ay + dy + ln * u))
        frond(one, mask, pts, w + r.uniform(-0.5, 0.6), tone - q * 0.7 + math.sin(k * 1.9 + seed) * 0.35 + r.uniform(-0.3, 0.3), seed + k)
    # 앞 폭포가 뒤 폭포에 드리우는 그늘
    sh = np.zeros_like(mask)
    for i, j in ((1, 1), (2, 3), (2, 5)):
        sh[j:, i:] |= mask[:-j, :-i]
    lev[:] = np.where(mask, one, np.where(sh & full, lev - 1.0, lev))
    full |= mask


def willow() -> Cv:
    cv = Cv(148, 152)
    x, y = mesh(148, 152)
    def layer(items: list[tuple], ramp: list[str], lo: float = 0) -> None:
        lev, full = np.zeros(x.shape), np.zeros(x.shape, bool)
        for it in items:
            cascade(lev, full, *it)
        lay(cv, clean(np.clip(np.floor(lev), lo, len(ramp) - 1)), ramp, full)

    # 안쪽 깊은 그늘과 그 속에 늘어진 가지
    cv.oval(26, 16, 96, 62, LEAF[0])
    layer([(74, 16, 42, 18, 46, 1.4, 1101, 14), (30, 40, 20, 14, 46, 1.4, 1102), (118, 40, 20, 14, 46, 1.2, 1103)],
          [LEAF[0], LEAF[0], LEAF[1], LEAF[1]])

    # 굵게 비틀린 줄기와 사방으로 벌린 가지
    tube(cv, [(74, 138, 13), (71, 124, 11), (75, 106, 9.5), (72, 90, 9), (74, 76, 8)], BARK, 1030, 1.7)
    tube(cv, [(72, 86, 6.5), (58, 66, 4.8), (42, 54, 3.4), (28, 50, 2)], BARK, 1031, 1.2)
    tube(cv, [(75, 84, 6.5), (92, 64, 4.8), (108, 54, 3.2), (120, 52, 2)], BARK, 1032, 1.2)
    tube(cv, [(73, 78, 5.6), (68, 56, 4.2), (60, 40, 3)], BARK, 1033, 1.2)
    tube(cv, [(75, 78, 5), (84, 54, 3.6), (90, 40, 2.4)], BARK, 1034, 1.2)
    for a, sd in (([(64, 126, 5.5), (53, 138, 4), (43, 143, 2)], 1035), ([(83, 126, 5.5), (95, 138, 4), (105, 143, 2)], 1036),
                  ([(71, 128, 5.5), (66, 143, 4)], 1037), ([(79, 130, 5), (84, 144, 3.4)], 1038)):
        tube(cv, a, BARK, sd, 1.4)
    # 옹이와 세로로 갈라진 껍질
    cv.oval(67, 98, 8, 10, BARK[1]).oval(68, 99, 6, 8, BARK[0]).line([(66, 100), (67, 98), (70, 97)], BARK[4])
    for pts in ([(78, 92), (79, 102), (77, 114), (80, 126)], [(70, 112), (68, 122), (64, 132)], [(74, 114), (74, 124), (72, 136)], [(82, 114), (84, 126), (88, 134)]):
        cv.line(pts, BARK[0]).line([(px - 1, py) for px, py in pts], BARK[3])

    layer([
        (73, 6, 34, 15, 44, 2.6, 1201, 22), (104, 13, 25, 16, 46, 2.4, 1202, 12), (44, 14, 25, 16, 46, 2.9, 1203, 12),
        (125, 31, 20, 14, 72, 2.5, 1204, 14), (23, 32, 20, 14, 74, 2.9, 1205, 14),
        (106, 38, 15, 11, 42, 2.8, 1206, 8), (42, 39, 15, 11, 42, 3.1, 1207, 8),
        (90, 19, 18, 12, 28, 2.9, 1208, 6), (58, 20, 18, 12, 28, 3.2, 1209, 6), (74, 7, 20, 11, 20, 3.3, 1210, 5),
    ], WILLOW)
    ink(cv)
    # 둥치를 두른 돌단. 사람들이 걸터앉는 자리라 윗면을 넓게 둔다
    ring = Cv(148, 152)
    ring.oval(30, 134, 88, 15, ROCK[1])
    for k in range(13):
        a = math.pi * (0.04 + 0.92 * k / 12)
        one = Cv(148, 152)
        stone(one, 74 + 40 * math.cos(a), 139 + 6.2 * math.sin(a), 5.8, 5.4, 1300 + k, GRANITE, facet=6, bias=0.55 - 0.5 * math.cos(a), flat=0.95)
        lay(ring, np.zeros((152, 148)), [ROCK[0]], alpha(one.copy().outline()))
        ring.paste(one, 0, 0)
    lay(ring, x * 0, [None], y < 137)
    cut = alpha(ring) & (y >= 137)
    lay(cv, x * 0, [INK], cut)
    cv.paste(ring, 0, 0)
    cv.rect(0, 150, 148, 2, None)
    for i, tx in enumerate((40, 52, 63, 86, 97, 106)):
        tuft(cv, tx, 134 + (i % 2), i, 1, 4)
    # 비단 등. 줄은 잎 사이에서 내려온다
    for lx, y0, ly, c in ((34, 60, 72, "red"), (56, 84, 95, "gold"), (92, 82, 97, "blue"), (112, 58, 70, "red"), (128, 86, 97, "teal"),
                          (16, 88, 98, "blue"), (75, 38, 47, "rose"), (52, 40, 50, "teal"), (97, 34, 43, "gold")):
        cv.line([(lx, y0), (lx, ly)], PAPER[1])
        silk_lamp(cv, lx, ly, LAMPS[c], RED[2] if c != "red" else BRASS[2])
    for k, (sx, sy) in enumerate(((25, 100), (44, 92), (64, 72), (82, 74), (103, 98), (118, 92), (138, 104), (7, 78), (21, 56), (39, 32), (124, 58), (84, 24), (62, 24))):
        cc = [(IVORY[3], IVORY[2]), (PAPER[3], PAPER[2]), (ROSE[2], ROSE[1])][(0, 1, 0, 2)[k % 4]]
        slip(cv, sx, sy, *cc, k)
    return cv


# ---------------------------------------------------------------- 집 부품

THATCH = [HAIR[1], HAIR[2], ROCK[3], PAPER[0], PAPER[1], PAPER[2]]
TILE = [INK, STEEL[0], STEEL[1], STEEL[2], STEEL[3]]
CREAM = [IVORY[1], IVORY[2], PAPER[3], IVORY[3]]
CLAY = [DIRT[2], DIRT[3], DIRT[4], DIRT[5]]
FONT = ImageFont.truetype(str(ROOT / "node_modules/galmuri/dist/Galmuri7.ttf"), 8)


FONT9 = ImageFont.truetype(str(ROOT / "node_modules/galmuri/dist/Galmuri9.ttf"), 10)


def text(cv: Cv, x: int, y: int, word: str, c: str, font: ImageFont.FreeTypeFont = FONT) -> None:
    """간판 글씨. 갈무리 도트 글꼴"""
    im = Image.new("1", (len(word) * 12 + 4, 18), 0)
    d = ImageDraw.Draw(im)
    d.fontmode = "1"
    d.text((1, 1), word, font=font, fill=1)
    im = im.crop(im.getbbox())
    cv.dots([(x + i, y + j) for j in range(im.height) for i in range(im.width) if im.getpixel((i, j))], c)


DARKER = {rgba(b): rgba(a) for ramp in reversed(list(PAL.values())) for a, b in zip(ramp, ramp[1:])}


def dim(cv: Cv, mask: np.ndarray) -> None:
    """불투명한 자리를 같은 색 계열에서 한 단계 어둡게"""
    p = cv.im.load()
    for y, x in zip(*np.nonzero(mask & alpha(cv))):
        p[int(x), int(y)] = DARKER.get(p[int(x), int(y)], p[int(x), int(y)])


def overhang(cv: Cv, roof: np.ndarray, deep: int = 4) -> None:
    """지붕 밑선을 긋고 벽에 처마 그늘을 드리운다"""
    under = np.zeros_like(roof)
    for k in range(1, deep + 1):
        under[k:] |= roof[:-k]
    line = np.zeros_like(roof)
    line[1:] = roof[:-1]
    dim(cv, under & ~roof)
    lay(cv, roof * 0.0, [INK], line & ~roof & alpha(cv))


def thatch(cv: Cv, cx: float, top: float, eave: float, hw: float, seed: int, ramp: list[str] = THATCH,
           droop: float = 5, thick: float = 7) -> None:
    """초가지붕. 둥근 등, 짚결, 층층이 덮은 이엉, 눌러 맨 새끼줄, 두툼한 처마"""
    x, y = mesh(cv.w, cv.h)
    s = (x - cx) / hw
    a = np.clip(np.abs(s), 0, 1)
    ht = eave - top
    crown = top + ht * (1 - (1 - a**2.7) ** (1 / 1.75))
    wob = (vn(x, x * 0, 5, 9, seed) - 0.5) * 2.0
    bot = eave + droop * a**2.2
    jag = (vn(x, x * 0, 1.2, 9, seed + 1) - 0.5) * 3.2
    mask = (np.abs(s) < 1) & (y >= crown + wob * 0.5) & (y < bot + thick + jag)
    v = (y - top) / ht
    u = (x - cx) / (0.45 + 0.55 * np.clip(v, 0, 1.2))
    straw = vn(u + 90, y + 40, 1.5, 9, seed + 2) * 0.65 + vn(u + 90, y + 40, 4.5, 14, seed + 3) * 0.35
    lev = 3.75 - s * 1.0 - np.clip(v, 0, 1) * 0.85 + (straw - 0.5) * 2.7
    for k, vv in enumerate((0.40, 0.66, 0.90)):
        ln = top + ht * vv + 4 * a**2 + (vn(x, x * 0, 2.2, 9, seed + 5 + k) - 0.5) * 3.4
        d = y - ln
        lev = np.where((d >= 0) & (d < 1), lev - 1.7, np.where((d >= 1) & (d < 2.4), lev - 0.7, np.where((d >= -2) & (d < 0), lev + 0.45, lev)))
    # 처마 단면
    under = y - bot
    cut = 2.5 - s * 0.6 - under / thick * 1.9 + (vn(x, y, 1.1, 16, seed + 9) - 0.5) * 2.4
    lev = np.where(under >= 0, cut, lev)
    lev = np.where((under >= -1.5) & (under < 0), lev + 0.7, lev)
    lay(cv, clean(np.clip(np.floor(lev), 0, 5)), ramp, mask)
    # 새끼줄
    def rope(m: np.ndarray) -> None:
        m = m & mask & (under < -1)
        dn = np.zeros_like(m)
        dn[1:] = m[:-1]
        lay(cv, x * 0, [ramp[1]], dn & mask & ~m)
        lay(cv, ((x + y) % 3 < 1) * 1.0, [ramp[5], ramp[3]], m)
    for vv in (0.52, 0.80):
        rope(np.abs(y - np.round(top + ht * vv + 4.5 * a**2)) < 0.5)
    for k in (-3, -2, -1, 1, 2, 3):
        rope((np.abs(u - k * hw * 0.34 - 0.2) < 0.6 / (0.45 + 0.55 * np.clip(v, 0.2, 1.2))) & (v > 0.12))
    # 용마름: 등마루를 덮은 땋은 짚
    cap = (a < 0.66) & (y >= crown + wob * 0.5 - 1) & (y < crown + wob * 0.5 + 4)
    braid = ((x + np.abs((y - crown) - 1.5) * 1.6) % 6) < 3.4
    lay(cv, np.where(braid, 5 - (s > 0.2), 3 - (s > 0.35)) - (y > crown + wob * 0.5 + 2.6) * 1.0, ramp, cap)
    overhang(cv, mask)


def giwa(cv: Cv, cx: float, top: float, eave: float, hr: float, he: float, lift: float, ramp: list[str] = TILE, rib: int = 5) -> None:
    """기와지붕. 위로 들린 처마, 세로 기왓골, 용마루와 추녀마루, 막새"""
    x, y = mesh(cv.w, cv.h)
    s = (x - cx) / he
    a = np.abs(s)
    edge = np.round(eave - lift * np.clip(a, 0, 1.1) ** 2.6)
    v = (y - top) / np.maximum(edge - top, 1)
    half = hr + (he - hr) * np.clip((v - 0.22) / 0.78, 0, 1) ** 1.35
    body = (np.abs(x - cx) <= half) & (v >= 0) & (y <= edge)
    p = np.mod(np.floor(x - cx + 0.01) + rib * 40, rib)
    lev = np.array([3.2, 3.9, 2.4, 1.3, 1.3])[np.clip(p, 0, 4).astype(int)] if rib == 5 else np.array([3.4, 3.0, 1.4, 1.4])[np.clip(p, 0, 3).astype(int)]
    row = np.round(y - edge)
    lev = np.where((p >= 3) & (np.mod(row, 3) == 0), 2.3, lev)
    lev = np.where((p < 3) & (np.mod(row, 6) == 1), lev - 1, lev)
    lev = lev - np.where((s > 0.45) & (p < 2), 1.0, 0) - np.where(v < 0.16, 1.0, 0)
    lay(cv, np.clip(np.floor(lev), 0, 4), ramp, body)
    # 추녀마루
    rim_d = half - np.abs(x - cx)
    hip = body & (rim_d < 4)
    lay(cv, np.where(rim_d < 1.2, 2, np.where(rim_d < 2.6, 4, 1)) - np.where((s > 0) & (rim_d >= 1.2), 1, 0) * 1.0, ramp, hip)
    # 막새
    for i in range(cv.w):
        k = math.floor(i - cx + 0.01) + rib * 40
        if abs(i - cx) > he - 2 or k % rib != 1:
            continue
        e = int(edge[0, i])
        cv.rect(i - 1, e - 1, 3, 3, ramp[2]).px(i, e, ramp[4]).px(i - 1, e - 1, ramp[3])
    lay(cv, x * 0, [ramp[0]], (np.abs(x - cx) <= he - 1) & (y == edge + 2))
    low = body | ((np.abs(x - cx) <= he - 1) & (y <= edge + 2) & (y > edge - 2))
    overhang(cv, low)
    # 용마루
    x0, x1, t = round(cx - hr - 2), round(cx + hr + 2), round(top)
    cv.rect(x0, t - 2, x1 - x0 + 1, 5, ramp[1]).rect(x0, t - 2, x1 - x0 + 1, 1, ramp[4]).rect(x0, t, x1 - x0 + 1, 1, IVORY[1])
    for ex, d in ((x0, 1), (x1, -1)):
        cv.rect(min(ex, ex + d * 3), t - 4, 4, 7, ramp[2]).rect(min(ex, ex + d * 2), t - 5, 3, 2, ramp[3]).px(ex + d, t - 2, ramp[4])


def weeds(cv: Cv, y: int, xs: tuple[int, ...]) -> None:
    """발치에 돋은 풀. 집이 땅에 붙어 보이게 한다"""
    for i, x in enumerate(xs):
        tuft(cv, x, y - i % 2, i, 1, 4)


def plaster(cv: Cv, x: int, y: int, w: int, h: int, ramp: list[str], seed: int, shade: int = 5) -> None:
    """흙벽. 위에는 처마 그늘, 아래에는 흙탕물 얼룩"""
    gx, gy = mesh(w, h)
    n = fbm(gx, gy, 6, 5, seed, 2)
    lev = 2 + (n > 0.66) * 1.0 - (n < 0.33) - (gy < shade) * 1.0 - (gy < shade - 2) * 1.0 - (gy > h - 4 + n * 3) * 1.0
    lay(cv, clean(np.clip(lev, 0, 3)), ramp, None, x, y)


def post(cv: Cv, x: int, y: int, w: int, h: int, ramp: list[str] = WOOD) -> None:
    cv.rect(x, y, w, h, ramp[2]).rect(x, y, 1, h, ramp[3]).rect(x + w - 1, y, 1, h, ramp[0])
    if w > 3:
        cv.rect(x + w - 2, y, 1, h, ramp[1])
    for j in range(3, h - 2, 7):
        cv.px(x + 1, y + j, ramp[1]).px(x + 1, y + j + 1, ramp[1])


def beam(cv: Cv, x: int, y: int, w: int, h: int, ramp: list[str] = WOOD) -> None:
    cv.rect(x, y, w, h, ramp[2]).rect(x, y, w, 1, ramp[3]).rect(x, y + h - 1, w, 1, ramp[0])


def lattice(cv: Cv, x: int, y: int, w: int, h: int, lit: bool = False, panel: int = 5, ramp: list[str] = WOOD) -> None:
    """창호지 바른 살문"""
    a, b = (FIRE[3], FIRE[4]) if lit else (PAPER[2], PAPER[3])
    cv.rect(x, y, w, h, ramp[0]).rect(x, y, w, 1, ramp[2]).rect(x, y, 1, h, ramp[2])
    cv.rect(x + 1, y + 1, w - 2, h - 2, b).rect(x + 1, y + 1, w - 2, 2, a)
    for i in range(x + 3, x + w - 2, 3):
        cv.rect(i, y + 1, 1, h - 2, ramp[1])
    for j in (y + 4, y + (h - panel) // 2 + 1, y + h - panel - 3):
        cv.rect(x + 1, j, w - 2, 1, ramp[1])
    if panel:
        cv.rect(x + 1, y + h - panel - 1, w - 2, panel, ramp[1]).rect(x + 2, y + h - panel, w - 4, max(1, panel - 2), ramp[2])


def planks(cv: Cv, x: int, y: int, w: int, h: int, step: int = 4, ramp: list[str] = WOOD) -> None:
    cv.rect(x, y, w, h, ramp[2])
    for i in range(0, w, step):
        cv.rect(x + i, y, 1, h, ramp[0]).rect(x + i + 1, y, 1, h, ramp[3])
        cv.px(x + i + 2, y + (i * 5) % max(1, h - 3), ramp[1]).px(x + i + 2, y + (i * 5) % max(1, h - 3) + 1, ramp[1])


def footing(cv: Cv, x0: int, x1: int, y: int, h: int, seed: int, rows: int = 1, ramp: list[str] = ROCK) -> None:
    """다듬은 댓돌을 쌓은 기단"""
    r = rng(seed)
    cv.rect(x0, y, x1 - x0, h, ramp[0])
    rh = h // rows
    for k in range(rows):
        yy = y + k * rh
        hh = rh if k < rows - 1 else h - k * rh
        x = x0 - (0 if k % 2 == 0 else int(r.integers(2, 6)))
        while x < x1:
            w = int(r.integers(7, 13))
            a, b = max(x, x0), min(x + w - 1, x1)
            if b - a >= 2:
                c = int(r.integers(3, 5))
                cv.rect(a, yy, b - a, hh - 1, ramp[c]).rect(a, yy, b - a, 1, ramp[min(5, c + 1)]).rect(b - 1, yy + 1, 1, hh - 2, ramp[c - 1]).rect(a + 1, yy + hh - 2, b - a - 1, 1, ramp[c - 1])
            x += w


def jar(cv: Cv, x: int, y: int, w: int, h: int, tone: int = 0, line: bool = True) -> None:
    """옹기 하나. (x, y)는 왼쪽 위"""
    one = Cv(cv.w, cv.h)
    ramp = [[LACQ[0], DIRT[0], LACQ[1], DIRT[1], DIRT[2], DIRT[4]], [ROCK[0], ROCK[1], ROCK[2], HAIR[2], ROCK[3], ROCK[5]]][tone]
    gx, gy = mesh(cv.w, cv.h)
    t = (gy - y - 3) / (h - 3)
    half = w / 2 * np.interp(t, [0, 0.12, 0.38, 0.75, 1], [0.62, 0.84, 1.0, 0.86, 0.58])
    cx = x + w / 2 - 0.5
    q = (gx - cx) / np.maximum(half, 1)
    m = (np.abs(q) <= 1) & (t >= 0) & (t <= 1)
    lev = 3.5 - q * 1.9 - np.abs(q + 0.25) ** 3 * 1.2 - np.clip(t - 0.5, 0, 1) * 1.4
    lay(one, np.clip(np.floor(lev), 0, 4), ramp, m)
    one.rect(round(cx - w * 0.22), y + round(h * 0.34), max(1, w // 6), max(2, h // 5), ramp[5])
    by = y + round(h * 0.55)
    one.rect(round(cx - w * 0.36), by, round(w * 0.6), 1, ramp[2])
    lw = round(w * 0.82)
    lx = round(cx - lw / 2 + 0.5)
    one.rect(lx, y + 1, lw, 3, ramp[2]).rect(lx, y + 1, lw, 1, ramp[4]).rect(lx + 1, y, lw - 2, 1, ramp[3]).rect(round(cx) - 1, y - 1, 3, 1, ramp[4]).rect(lx + 1, y + 4, lw - 2, 1, ramp[0])
    if line:
        lay(cv, gx * 0, [INK], alpha(one.copy().outline()))
    cv.paste(one, 0, 0)


def peppers(cv: Cv, x: int, y: int, n: int, colors: tuple[str, str, str] = (RED[1], RED[2], RED[3])) -> None:
    """처마 밑에 엮어 말리는 고추"""
    cv.rect(x + 1, y, 1, 2, PAPER[1])
    h = n * 2
    cv.rect(x - 1, y + 2, 5, h, INK).rect(x, y + 1 + h, 3, 2, INK).rect(x, y + 2, 3, h, colors[1]).rect(x + 2, y + 2, 1, h, colors[0]).px(x + 1, y + 2 + h, colors[0])
    for k in range(n):
        cv.px(x + k % 2, y + 2 + k * 2, colors[2]).px(x + 1 + k % 2, y + 3 + k * 2, colors[0])


def shoes(cv: Cv, x: int, y: int) -> None:
    cv.grid(x, y, ["kk.kk", "wk.wk"], {"w": IVORY[3], "k": HAIR[0]})


# ---------------------------------------------------------------- 집

def house(kind: int, lit: bool = False) -> Cv:
    cv = Cv(96, 84)
    wall_r = [CREAM, CLAY][kind]
    if kind == 0:
        # 굴뚝
        cv.rect(84, 50, 8, 32, ROCK[2])
        for j in range(50, 82, 5):
            cv.rect(84, j, 8, 4, ROCK[3]).rect(84, j, 7, 1, ROCK[4]).rect(90, j, 2, 4, ROCK[1]).rect(84, j + 4, 8, 1, ROCK[0])
        cv.rect(83, 47, 10, 3, STEEL[1]).rect(83, 47, 10, 1, STEEL[2])
    plaster(cv, 12, 40, 70, 34, wall_r, 2000 + kind, 9)
    footing(cv, 9, 86, 73, 9, 2010 + kind)
    if kind == 0:
        lattice(cv, 17, 51, 12, 12, lit, 0)
        lattice(cv, 36, 48, 12, 24, lit)
        lattice(cv, 48, 48, 12, 24, lit)
        cv.rect(46, 60, 1, 2, BRASS[2]).rect(49, 60, 1, 2, BRASS[2])
        planks(cv, 66, 50, 13, 23)
        cv.rect(66, 50, 13, 1, WOOD[1]).rect(66, 56, 13, 1, WOOD[1]).rect(66, 66, 13, 1, WOOD[1]).rect(76, 61, 1, 3, BRASS[1])
        posts = (12, 32, 61, 80)
    else:
        lattice(cv, 17, 48, 12, 24, lit)
        lattice(cv, 29, 48, 12, 24, lit)
        cv.rect(27, 60, 1, 2, BRASS[2]).rect(30, 60, 1, 2, BRASS[2])
        lattice(cv, 51, 51, 13, 12, lit, 0)
        posts = (12, 43, 66, 80)
    beam(cv, 12, 45, 71, 3)
    for px in posts:
        post(cv, px, 41, 3, 33)
    # 툇마루와 댓돌
    m0, m1 = ((30, 66) if kind == 0 else (11, 48))
    cv.rect(m0, 71, m1 - m0, 6, WOOD[2]).rect(m0, 71, m1 - m0, 1, WOOD[4]).rect(m0, 75, m1 - m0, 2, WOOD[0])
    for i in range(m0 + 5, m1, 6):
        cv.rect(i, 72, 1, 3, WOOD[1])
    c = (m0 + m1) // 2
    cv.rect(c - 8, 77, 17, 5, ROCK[3]).rect(c - 8, 77, 17, 1, ROCK[5]).rect(c - 8, 81, 17, 1, ROCK[1]).rect(c + 7, 78, 2, 3, ROCK[2])
    shoes(cv, c - 3, 76)
    if kind == 0:
        thatch(cv, 47.5, 4, 35, 46, 2020)
        peppers(cv, 63, 47, 5)
        peppers(cv, 30, 47, 4)
        # 메주
        for x in (16, 22, 28):
            cv.rect(x + 1, 44, 1, 3, PAPER[1]).rect(x, 46, 4, 4, DIRT[1]).rect(x, 46, 3, 1, DIRT[3]).px(x + 1, 48, DIRT[0])
    else:
        thatch(cv, 47.5, 5, 35, 46, 2030)
        # 지붕에 올린 박넝쿨
        r = rng(2040)
        pts = [(80, 44), (74, 36), (66, 30), (56, 27), (48, 20), (38, 19), (30, 24)]
        cv.line(pts, LEAF[1])
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            for t in (0.0, 0.33, 0.66):
                lx, ly = round(ax + (bx - ax) * t + r.uniform(-2, 2)), round(ay + (by - ay) * t + r.uniform(-3, 2))
                cv.grid(lx - 2, ly - 1, [".ll..", "llmmd", ".mmd.", "..d.."], {"l": LEAF[4], "m": LEAF[3], "d": LEAF[1]})
        for gx, gy, g in ((66, 24, 8), (42, 14, 9), (76, 37, 6)):
            cv.oval(gx - 1, gy - 1, g + 2, g + 1, LEAF[1]).oval(gx, gy, g, g - 1, CREAM[1]).oval(gx, gy, g - 2, g - 3, CREAM[2]).rect(gx + 1, gy + 1, 2, 1, IVORY[3]).px(gx + g // 2, gy - 1, LEAF[3])
        peppers(cv, 47, 47, 5)
        # 장작더미
        for j, (y, n) in enumerate(((78, 5), (74, 5), (70, 4), (66, 3))):
            for k in range(n):
                x = 68 + k * 5 + j % 2 * 2
                cv.oval(x, y, 5, 5, WOOD[0]).oval(x, y, 4, 4, PAPER[1]).px(x + 1, y + 1, PAPER[3]).px(x + 2, y + 2, WOOD[2])
    weeds(cv, 80, (8, 13, 27, 70, 83) if kind == 0 else (8, 12, 45, 52, 62))
    return ink(cv)


def inn(lit: bool = False) -> Cv:
    cv = Cv(116, 98)
    plaster(cv, 9, 40, 84, 36, CREAM, 2100, 9)
    footing(cv, 6, 96, 75, 8, 2101)
    # 부엌: 아궁이 불과 가마솥
    cv.rect(12, 46, 25, 30, ROCK[0]).rect(12, 46, 25, 6, INK)
    cv.rect(14, 62, 22, 14, CLAY[1]).rect(14, 62, 22, 1, CLAY[3]).rect(33, 63, 3, 13, CLAY[0])
    cv.poly([(20, 76), (20, 69), (23, 66), (28, 66), (31, 69), (31, 76)], INK)
    cv.grid(21, 68, ["...o.....", "..oy..o..", ".ooyo.oo.", ".oyyyoyo.", "royywyyor", "royywwyor", "rryyyyyrr", "wwwwwwwww"],
            {"r": FIRE[1], "o": FIRE[2], "y": FIRE[3], "w": DIRT[1]})
    cv.oval(16, 55, 19, 10, INK).oval(17, 55, 17, 9, STEEL[0]).rect(16, 57, 19, 1, STEEL[2]).oval(18, 52, 15, 6, WOOD[2]).oval(18, 52, 13, 4, WOOD[3]).rect(24, 51, 4, 2, WOOD[1])
    # 방문
    for x in (43, 55):
        lattice(cv, x, 50, 12, 25, lit)
    cv.rect(53, 62, 1, 2, BRASS[2]).rect(56, 62, 1, 2, BRASS[2])
    lattice(cv, 74, 52, 14, 12, lit, 0)
    beam(cv, 9, 46, 84, 3)
    for px in (9, 38, 69, 90):
        post(cv, px, 42, 4, 34)
    thatch(cv, 51, 5, 36, 49.5, 2110, thick=8)
    # 처마에 건 고추와 마늘
    peppers(cv, 40, 49, 5)
    peppers(cv, 71, 49, 5, (IVORY[1], IVORY[2], IVORY[3]))
    # 주막 깃발
    post(cv, 105, 4, 3, 91)
    cv.rect(92, 9, 20, 2, WOOD[1]).rect(92, 9, 20, 1, WOOD[3]).oval(103, 1, 7, 6, BRASS[2]).rect(104, 2, 3, 2, BRASS[3])
    cv.rect(93, 11, 12, 27, INK).rect(94, 11, 10, 26, RED[2]).rect(94, 11, 1, 26, RED[3]).rect(102, 11, 2, 26, RED[1]).rect(94, 11, 10, 2, IVORY[3])
    text(cv, 95, 15, "주", IVORY[3])
    text(cv, 95, 25, "막", IVORY[3])
    for i in range(94, 104, 3):
        cv.rect(i, 35, 1, 2, RED[1])
    # 평상과 술상
    flat_bed(cv, 48, 78, 52, 17)
    tray(cv, 60, 74, 26)
    # 술독
    jar(cv, 17, 77, 17, 19)
    jar(cv, 4, 80, 14, 16, 1)
    jar(cv, 31, 82, 12, 14)
    return ink(cv)


def flat_bed(cv: Cv, x: int, y: int, w: int, h: int) -> None:
    """평상. 윗면은 넓은 널, 앞에는 다리와 그늘"""
    one = Cv(cv.w, cv.h)
    top = h - 8
    one.poly([(x + 3, y), (x + w - 4, y), (x + w - 1, y + top), (x, y + top)], WOOD[3])
    for k in range(1, 7):
        a, b = x + 3 + (w - 7) * k / 7, x + (w - 1) * k / 7
        one.line([(round(a), y), (round(b), y + top - 1)], WOOD[2])
    one.line([(x + 3, y), (x + w - 4, y)], WOOD[4])
    one.line([(x + 2, y + 2), (x + w // 2, y + 2)], WOOD[4])
    for lx in (x + 2, x + w // 2 - 2, x + w - 6):
        one.rect(lx, y + top, 4, 8, WOOD[1]).rect(lx, y + top, 1, 8, WOOD[3]).rect(lx + 3, y + top, 1, 8, WOOD[0])
    one.rect(x, y + top, w, 4, WOOD[2]).rect(x, y + top, w, 1, WOOD[4]).rect(x, y + top + 3, w, 1, WOOD[0])
    lay(cv, mesh(cv.w, cv.h)[0] * 0, [INK], alpha(one.copy().outline()))
    cv.rect(x + 3, y + top + 4, w - 6, 3, INK)
    cv.paste(one, 0, 0)


def tray(cv: Cv, x: int, y: int, w: int) -> None:
    """소반 위 주전자, 사발, 안주"""
    one = Cv(cv.w, cv.h)
    one.rect(x + 2, y + 8, w - 4, 1, LACQ[1]).rect(x, y + 5, w, 3, LACQ[2]).rect(x, y + 5, w, 1, LACQ[4]).rect(x + w - 3, y + 6, 3, 2, LACQ[1])
    one.rect(x + 2, y + 9, 2, 3, LACQ[2]).rect(x + w - 4, y + 9, 2, 3, LACQ[1])
    # 놋주전자
    one.oval(x + 2, y - 2, 9, 8, BRASS[1]).oval(x + 2, y - 2, 7, 6, BRASS[2]).px(x + 4, y, BRASS[3]).px(x + 4, y - 1, BRASS[3]).rect(x + 5, y - 4, 2, 2, BRASS[1]).line([(x + 11, y + 2), (x + 13, y - 1)], BRASS[2])
    # 사발과 전
    one.rect(x + 14, y + 2, 5, 3, IVORY[3]).rect(x + 14, y + 2, 5, 1, IVORY[1]).px(x + 18, y + 4, IVORY[1])
    one.rect(x + 20, y + 3, 5, 1, FOX[3]).rect(x + 19, y + 4, 6, 1, IVORY[2]).px(x + 21, y + 2, FOX[2]).px(x + 23, y + 2, LEAF[3])
    lay(cv, mesh(cv.w, cv.h)[0] * 0, [INK], alpha(one.copy().outline()))
    cv.paste(one, 0, 0)


def shingle(cv: Cv, cx: float, top: float, eave: float, hr: float, he: float, seed: int, ramp: list[str]) -> None:
    """너와지붕. 나무판을 비늘처럼 겹치고 돌로 눌렀다"""
    x, y = mesh(cv.w, cv.h)
    v = (y - top) / (eave - top)
    half = hr + (he - hr) * np.clip(v, 0, 1.2)
    rowh = 5
    row = np.floor((y - top) / rowh)
    r = rng(seed)
    off, tone = r.random(40) * 8, r.random((40, 64))
    ri = np.clip(row, 0, 39).astype(int)
    u = (x - cx) / (0.72 + 0.28 * np.clip(v, 0, 1)) + 200 + off[ri]
    col = np.floor(u / 7)
    fu, fy = u - col * 7, (y - top) - row * rowh
    tn = tone[ri, col.astype(int) % 64]
    drop = (tn > 0.62) * 1.0
    lev = 2.9 + (tn - 0.5) * 2.4 - (x - cx) / he * 0.8
    lev = np.where(fy < 1 + drop, lev - 2.0, np.where(fy >= rowh - 1, lev + 0.9, lev))
    lev = np.where(fu < 1, lev - 1.6, lev)
    lev = np.where((np.floor(fu) == 4) & (tn < 0.4), lev - 0.8, lev)
    jag = drop * 1.5
    body = (np.abs(x - cx) <= half) & (y >= top) & (y < eave + jag)
    lay(cv, np.clip(np.floor(lev), 0, 4), ramp, body)
    edge = body & (y >= eave - 3 + jag)
    lay(cv, np.where(fu < 1, 0, np.where(y < eave - 2 + jag, 3, 1)) * 1.0, ramp, edge)
    overhang(cv, body)


def smithy(lit: bool = False) -> Cv:
    cv = Cv(106, 94)
    old = [ROCK[0], ROCK[1], ROCK[2], ROCK[3], ROCK[4]]
    # 안쪽 벽과 바닥
    planks(cv, 11, 40, 84, 36, 6, [ROCK[0], ROCK[0], ROCK[1], ROCK[2], ROCK[2]])
    cv.rect(11, 40, 84, 6, INK)
    footing(cv, 8, 98, 76, 6, 2201)
    # 화덕
    x, y = mesh(106, 94)
    m = (np.hypot((x - 30) / 17, (y - 62) / 18) < 1) & (y < 77) | ((np.abs(x - 30) < 17) & (y >= 62) & (y < 77)) | ((np.abs(x - 30) < 8) & (y < 62) & (y > 34))
    n = fbm(x, y, 6, 5, 2210, 2)
    lay(cv, clean(np.clip(np.floor(2.9 - (x - 30) / 14 + (n - 0.5) * 1.8), 0, 4)), [LACQ[0], LACQ[1], DIRT[1], DIRT[2], DIRT[3]], m)
    for bx, by in ((17, 66), (25, 48), (36, 50), (40, 64), (20, 56), (18, 72), (39, 72)):
        cv.rect(bx, by, 5, 1, DIRT[0]).px(bx + 5, by + 1, DIRT[0]).px(bx, by - 1, DIRT[3])
    cv.poly([(22, 76), (22, 64), (25, 60), (35, 60), (38, 64), (38, 76)], INK).poly([(23, 76), (23, 65), (26, 61), (34, 61), (37, 65), (37, 76)], FIRE[0])
    cv.grid(23, 62, [
        "......o........", ".....oo...o....", "..o..oyo.oo....", "..oo.oyoooo.o..", ".ooyoyyyooyoo..", ".oyyoywyyyyoo..", "royywwwyywyyor.",
        "royywwwwwwwyoor", "ryywwwwwwwwyyor", "ryywwwwwwwwyyyr", "rryywwwwwwyyyrr", "krrkrryrrkrrkrk", "kkrrkkrkkrkkrkk"], {"r": FIRE[1], "o": FIRE[2], "y": FIRE[3], "w": FIRE[4], "k": ROCK[1]})
    # 벽에 걸린 연장과 벼린 날붙이
    cv.rect(50, 50, 40, 2, WOOD[2]).rect(50, 50, 40, 1, WOOD[3])
    cv.rect(54, 52, 2, 9, WOOD[3]).rect(52, 60, 6, 4, STEEL[2]).rect(52, 60, 6, 1, STEEL[4]).rect(57, 61, 1, 3, STEEL[1])
    cv.line([(62, 52), (62, 57), (60, 63)], STEEL[2]).line([(64, 52), (64, 57), (66, 63)], STEEL[1])
    for bx, ln in ((71, 17), (77, 14)):
        cv.rect(bx, 52, 2, 3, LACQ[3]).rect(bx - 1, 55, 4, 1, BRASS[2]).rect(bx, 56, 1, ln, STEEL[4]).rect(bx + 1, 56, 1, ln - 1, STEEL[2])
    cv.oval(82, 53, 8, 10, WOOD[1]).oval(82, 53, 7, 9, WOOD[3]).oval(84, 56, 3, 3, STEEL[3]).rect(82, 58, 7, 1, WOOD[2])
    for px in (9, 46, 93):
        post(cv, px, 40, 4, 37, old)
    beam(cv, 9, 44, 88, 3, old)
    shingle(cv, 52.5, 11, 40, 34, 50.5, 2220, [ROCK[0], ROCK[1], ROCK[2], ROCK[3], ROCK[4]])
    # 연기 구멍
    cv.rect(20, 5, 21, 11, ROCK[1])
    planks(cv, 20, 5, 21, 11, 4, [ROCK[0], ROCK[1], ROCK[2], ROCK[3], ROCK[4]])
    cv.rect(24, 7, 13, 6, INK).rect(26, 11, 9, 2, FIRE[0]).rect(28, 12, 5, 1, FIRE[1])
    cv.poly([(16, 6), (21, 1), (40, 1), (45, 6)], ROCK[2]).line([(21, 1), (40, 1)], ROCK[4]).line([(16, 6), (45, 6)], ROCK[0]).line([(18, 4), (42, 4)], ROCK[3])
    cv.rect(47, 9, 41, 3, ROCK[3]).rect(47, 9, 41, 1, ROCK[4]).rect(47, 11, 41, 1, ROCK[1])
    for k, (sx, sy) in enumerate(((52, 22), (68, 19), (83, 24), (61, 33), (78, 34), (12, 32), (93, 33))):
        stone(cv, sx, sy, 3.6, 2.8, 2230 + k, [ROCK[0], ROCK[1], IVORY[0], IVORY[0], IVORY[1], IVORY[2]], facet=4, flat=0.9)
    # 간판
    cv.rect(50, 36, 38, 13, INK).rect(51, 37, 36, 11, WOOD[1]).rect(51, 37, 36, 1, WOOD[3]).rect(51, 47, 36, 1, WOOD[0])
    text(cv, 56, 39, "대장간", BRASS[3])
    front = Cv(106, 94)
    # 모루와 달군 쇠
    front.rect(56, 80, 16, 11, WOOD[1]).rect(57, 80, 4, 11, WOOD[2]).rect(69, 80, 3, 11, WOOD[0]).rect(56, 84, 16, 2, STEEL[1]).rect(56, 84, 7, 1, STEEL[2])
    front.poly([(50, 71), (55, 70), (75, 70), (77, 72), (72, 75), (69, 77), (71, 80), (57, 80), (59, 77), (56, 75)], STEEL[1])
    front.rect(55, 70, 20, 1, STEEL[4]).rect(54, 71, 21, 2, STEEL[2]).rect(60, 77, 3, 3, STEEL[2]).line([(50, 71), (55, 70)], STEEL[4])
    front.rect(58, 68, 14, 2, FIRE[2]).rect(60, 68, 9, 1, FIRE[4]).rect(72, 68, 6, 2, WOOD[2]).px(56, 67, FIRE[3]).px(54, 64, FIRE[2]).px(63, 64, FIRE[3])
    # 담금질 물통
    front.rect(81, 77, 15, 14, WOOD[2]).oval(80, 73, 17, 7, WOOD[3]).oval(82, 74, 13, 5, WATER[1]).rect(84, 75, 6, 1, WATER[3]).rect(88, 77, 4, 1, WATER[2])
    for i in (84, 88, 92):
        front.rect(i, 80, 1, 11, WOOD[1])
    front.rect(95, 77, 1, 14, WOOD[0]).rect(80, 82, 17, 2, STEEL[2]).rect(80, 82, 6, 1, STEEL[3]).rect(81, 88, 15, 1, STEEL[1])
    # 숯 더미
    for k, (sx, sy) in enumerate(((12, 88), (20, 88), (27, 89), (16, 83), (23, 84))):
        stone(front, sx, sy, 4.6, 3.8, 2240 + k, [INK, INK, HAIR[0], HAIR[1], HAIR[2], STEEL[2]], facet=4, flat=0.8)
    front.dots([(17, 85), (23, 87)], FIRE[2])
    lay(cv, x * 0, [INK], alpha(front.copy().outline()))
    cv.paste(front, 0, 0)
    weeds(cv, 80, (45, 50, 99))
    return ink(cv)


def school(lit: bool = False) -> Cv:
    cv = Cv(106, 94)
    plaster(cv, 13, 38, 80, 32, [IVORY[1], IVORY[2], IVORY[3], IVORY[3]], 2300, 9)
    footing(cv, 8, 98, 71, 17, 2301, 2, [ROCK[0], ROCK[1], ROCK[2], IVORY[0], IVORY[1], IVORY[2]])
    red = [LACQ[0], LACQ[1], LACQ[2], LACQ[3], LACQ[4]]
    # 대청: 열린 마루, 병풍, 서안과 책
    cv.rect(38, 42, 30, 29, LACQ[0]).rect(38, 42, 30, 6, INK)
    for k in range(4):
        cv.rect(41 + k * 6, 48, 6, 15, PAPER[2 + k % 2]).rect(41 + k * 6, 48, 1, 15, PAPER[0])
        cv.line([(43 + k * 6, 51), (44 + k * 6, 55), (43 + k * 6, 59)], HAIR[1]).px(45 + k * 6, 52 + k, TEAL[1])
    cv.rect(38, 65, 30, 6, WOOD[2]).rect(38, 65, 30, 1, WOOD[1]).rect(38, 68, 30, 1, WOOD[3])
    cv.rect(45, 60, 16, 2, WOOD[3]).rect(45, 62, 2, 4, WOOD[1]).rect(59, 62, 2, 4, WOOD[1])
    cv.rect(47, 57, 6, 3, IVORY[3]).rect(50, 57, 1, 3, IVORY[1]).rect(55, 56, 4, 1, BLUE[2]).rect(55, 57, 4, 1, RED[2]).rect(55, 58, 4, 2, IVORY[2])
    for x in (18, 70):
        lattice(cv, x, 49, 10, 21, lit)
        lattice(cv, x + 10, 49, 10, 21, lit)
        cv.rect(x + 8, 60, 1, 2, BRASS[2]).rect(x + 11, 60, 1, 2, BRASS[2])
    beam(cv, 13, 45, 80, 3, red)
    for px in (13, 35, 67, 90):
        post(cv, px, 40, 4, 31, red)
    # 툇마루
    cv.rect(11, 70, 84, 3, WOOD[3]).rect(11, 70, 84, 1, WOOD[4]).rect(11, 73, 84, 1, INK)
    for i in range(16, 94, 7):
        cv.rect(i, 71, 1, 2, WOOD[1])
    # 댓돌 계단
    for k in range(3):
        yy, a = 75 + k * 5, 42 - k * 2
        cv.rect(a, yy, 107 - 2 * a, 6, IVORY[1]).rect(a, yy, 107 - 2 * a, 1, IVORY[2]).rect(a, yy + 5, 107 - 2 * a, 1, ROCK[1]).rect(107 - a - 2, yy + 1, 2, 4, IVORY[0]).rect(a + 12 + k * 3, yy + 1, 1, 4, IVORY[0])
    shoes(cv, 45, 75)
    shoes(cv, 56, 75)
    giwa(cv, 52.5, 10, 40, 33, 51, 6)
    # 서까래
    for i in range(16, 92, 5):
        cv.rect(i, 43, 2, 2, TEAL[1]).px(i, 43, TEAL[2])
    # 현판
    cv.rect(41, 41, 24, 13, INK).rect(42, 42, 22, 11, BRASS[1]).rect(43, 43, 20, 9, STEEL[0])
    text(cv, 45, 44, "서당", IVORY[3])
    # 분매
    cv.rect(12, 81, 10, 7, TEAL[1]).rect(12, 81, 3, 7, TEAL[2]).rect(11, 80, 12, 2, TEAL[2]).rect(20, 82, 2, 6, TEAL[0])
    cv.line([(16, 80), (17, 74), (14, 69), (16, 64)], WOOD[1], 2).line([(17, 74), (22, 70)], WOOD[1])
    for bx, by in ((15, 62), (12, 67), (18, 67), (22, 69), (13, 72), (19, 73)):
        cv.dots([(bx, by - 1), (bx - 1, by), (bx + 1, by), (bx, by + 1)], ROSE[2]).px(bx, by, IVORY[3])
    weeds(cv, 86, (7, 25, 31, 72, 83, 95))
    return ink(cv)


def flag(cv: Cv, x: int, y: int, h: int, ramp: tuple[str, str, str], word: str = "") -> None:
    """세로로 긴 깃발. 끝이 바람에 살짝 밀린다"""
    for j in range(h):
        o = round(math.sin(j * 0.28) * 1.2 * j / h)
        cv.rect(x + o, y + j, 9, 1, ramp[1]).px(x + o, y + j, ramp[2]).rect(x + o + 7, y + j, 2, 1, ramp[0])
        if j % 9 > 5:
            cv.px(x + o + 5, y + j, ramp[0])
    cv.rect(x + round(math.sin((h - 1) * 0.28) * 1.2) + 3, y + h - 2, 3, 2, None)


def gate() -> Cv:
    cv = Cv(122, 112)
    x, y = mesh(122, 112)
    red = LACQ
    st = [ROCK[0], ROCK[1], ROCK[2], IVORY[0], IVORY[1], IVORY[2]]
    # 화강암 기단. 아래로 갈수록 조금 벌어진다
    flare = (y - 56) / 54 * 3
    base = (np.abs(x - 60.5) < 55 + flare) & (y >= 56) & (y < 110)
    r = rng(2400)
    jit, tone = r.random(12) * 14, r.random((12, 20))
    row = np.clip(np.floor((y - 56) / 9), 0, 5).astype(int)
    u = x + jit[row]
    col = np.floor(u / 14).astype(int)
    fx, fy = u - col * 14, (y - 56) - row * 9
    n = fbm(x, y, 5, 4, 2401, 2)
    lev = 3.1 + (tone[row, col] - 0.5) * 1.5 - (x - 60) / 60 * 0.6 + (n - 0.5) * 1.3
    lev = np.where((fx < 1) | (fy >= 8), 1.0, np.where((fy < 1) | (fx < 2), lev + 0.9, np.where((fx >= 13) | (fy >= 7), lev - 0.8, lev)))
    lay(cv, clean(np.clip(np.floor(lev), 0, 5)), st, base)
    # 홍예문
    hole = W.arch_mask(122, 112, 60.5, 66, 110, 17.6)
    ring = W.arch_mask(122, 112, 60.5, 59, 110, 24.6)
    lay(cv, x * 0, [st[0]], W.arch_mask(122, 112, 60.5, 58, 110, 25.6) & base)
    ang = np.degrees(np.arctan2(np.maximum(83.6 - y, 0), x - 60.5))
    seg = np.where(y < 83.6, np.floor(ang / 20), 20 + np.floor((y - 83.6) / 9))
    edge = np.zeros(ring.shape, bool)
    edge[:, 1:] |= seg[:, 1:] != seg[:, :-1]
    edge[1:] |= seg[1:] != seg[:-1]
    rad = np.where(y < 83.6, np.hypot(x - 60.5, y - 83.6), np.abs(x - 60.5))
    lay(cv, np.clip(np.where(edge, 1, 3.6 - (x - 60) / 40 + (rad > 23) * 1.0 + (np.mod(seg, 2) - 0.5) * 0.5), 0, 5), st, ring & ~hole)
    # 문 안쪽: 어두운 천장 아래로 성 밖 풀밭과 길이 보인다
    lay(cv, x * 0, [INK], hole)
    inner = W.arch_mask(122, 112, 60.5, 73, 110, 12.6) & hole
    lay(cv, clean(np.clip(np.floor((n - 0.5) * 3 + 1.8), 0, 2)), [STEEL[2], STEEL[3], IVORY[2]], inner & (y < 88))
    lay(cv, x * 0, [STEEL[1]], inner & (y > 84 - 4 * np.exp(-((x - 55) / 5) ** 2) - 6 * np.exp(-((x - 67) / 4) ** 2)) & (y < 92))
    lay(cv, clean((n > 0.45) * 1.0 + (n > 0.62)), LEAF[1:4], inner & (y > 87 - (n - 0.4) * 5) & (y < 95))
    lay(cv, clean((n > 0.5) * 1.0), GRASS[2:4], inner & (y >= 93))
    way = inner & (y >= 93) & (np.abs(x - 60.5) < 3 + (y - 93) * 0.75)
    lay(cv, clean((n > 0.55) * 1.0), [DIRT[2], DIRT[3]], way)
    lay(cv, clean((n > 0.5) * 1.0), [HAIR[2], DIRT[2]], hole & (y >= 106))
    dim(cv, inner & (y < 77))
    # 안으로 열린 두 문짝
    for sx, d in ((43, 1), (78, -1)):
        xs = [sx + d * k for k in range(7)]
        for k, px in enumerate(xs):
            top = 76 + round(k * 0.8) - (2 if k < 2 else 0)
            cv.rect(px, top, 1, 109 - top - round(k * 0.5), [WOOD[3], WOOD[2], WOOD[2], WOOD[1], WOOD[2], WOOD[2], WOOD[0]][k if d > 0 else 6 - k])
        for by in (80, 88, 96, 104):
            cv.rect(min(xs[1], xs[5]), by, 5, 2, STEEL[1]).px(xs[2], by, STEEL[3]).px(xs[4], by, STEEL[3])
    cv.rect(41, 109, 40, 2, IVORY[1]).rect(41, 110, 40, 1, IVORY[0])
    # 여장: 기단 위 낮은 담
    for k in range(-1, 9):
        ax = 3 + k * 14 + 4
        if ax < 4 or ax + 12 > 118:
            continue
        cv.rect(ax, 47, 12, 10, st[3]).rect(ax, 47, 12, 2, STEEL[1]).rect(ax, 46, 12, 1, STEEL[3]).rect(ax + 1, 49, 1, 7, st[4]).rect(ax + 11, 49, 1, 8, st[1]).rect(ax + 5, 51, 2, 3, INK)
    cv.rect(4, 56, 114, 1, st[5]).rect(4, 57, 114, 1, st[1])
    # 문루
    cv.rect(23, 32, 76, 22, LACQ[0]).rect(23, 32, 76, 6, INK)
    for k, px in enumerate(range(27, 95, 17)):
        lattice(cv, px, 38, 8, 14, False, 3, [TEAL[0], TEAL[0], TEAL[1], TEAL[2], TEAL[2]])
        lattice(cv, px + 8, 38, 8, 14, False, 3, [TEAL[0], TEAL[0], TEAL[1], TEAL[2], TEAL[2]])
    for px in range(23, 99, 17):
        post(cv, px, 32, 4, 22, red)
    post(cv, 95, 32, 4, 22, red)
    cv.rect(20, 51, 82, 2, red[3]).rect(20, 51, 82, 1, red[4]).rect(20, 53, 82, 3, TEAL[1])
    for i in range(22, 101, 6):
        cv.rect(i, 53, 2, 3, BRASS[2]).px(i + 1, 55, BRASS[1])
    # 단청 띠
    cv.rect(23, 33, 76, 3, TEAL[1]).rect(23, 33, 76, 1, TEAL[2])
    for i in range(24, 98, 6):
        cv.rect(i, 33, 2, 3, RED[2]).px(i + 3, 34, BRASS[3])
    giwa(cv, 60.5, 8, 30, 37, 59, 8)
    for i in range(22, 102, 5):
        cv.rect(i, 33, 2, 2, RED[2]).px(i, 33, RED[3])
    # 현판
    cv.rect(39, 32, 44, 17, INK).rect(40, 33, 42, 15, BRASS[1]).rect(40, 33, 42, 1, BRASS[2]).rect(42, 35, 38, 11, STEEL[0])
    text(cv, 45, 36, "버들골", IVORY[3], FONT9)
    # 깃발과 등
    for px, c in ((10, (RED[1], RED[2], RED[3])), (102, (BLUE[1], BLUE[2], BLUE[3]))):
        cv.rect(px - 1, 60, 11, 1, WOOD[3])
        flag(cv, px, 61, 26, c)
        cv.dots([(px + 4, 66), (px + 3, 67), (px + 5, 67), (px + 4, 68), (px + 4, 72), (px + 3, 73), (px + 5, 73), (px + 4, 74)], BRASS[3])
    for px in (32, 89):
        cv.rect(px, 72, 1, 4, INK)
        silk_lamp(cv, px, 75, LAMPS["red"], BRASS[2])
    weeds(cv, 108, (3, 9, 22, 35, 84, 97, 112))
    return ink(cv)


# ---------------------------------------------------------------- 작은 소품



def board() -> Cv:
    cv = Cv(52, 46)
    for px in (6, 42):
        post(cv, px, 10, 4, 34)
        cv.rect(px - 2, 41, 8, 3, ROCK[3]).rect(px - 2, 41, 6, 1, ROCK[4]).rect(px + 4, 42, 2, 2, ROCK[1])
    cv.rect(8, 13, 36, 23, WOOD[1])
    for j in range(13, 36, 6):
        cv.rect(8, j, 36, 5, WOOD[2]).rect(8, j, 36, 1, WOOD[3])
    cv.rect(8, 35, 36, 2, WOOD[0])
    def note(x: int, y: int, w: int, h: int, c: tuple[str, str], lines: int, seal: bool = False) -> None:
        cv.rect(x + 1, y + 1, w, h, WOOD[0]).rect(x, y, w, h, c[1]).rect(x, y + h - 1, w, 1, c[0]).rect(x + w - 1, y, 1, h, c[0])
        for k in range(lines):
            cv.rect(x + 2, y + 2 + k * 2, w - 4 - (k * 3 + w) % 3, 1, HAIR[2])
        cv.px(x + w // 2, y, RED[2])
        if seal:
            cv.rect(x + w - 4, y + h - 4, 2, 2, RED[2])
    note(11, 15, 13, 18, (IVORY[2], IVORY[3]), 6, True)
    note(26, 14, 9, 9, (PAPER[2], PAPER[3]), 3)
    note(36, 17, 7, 11, (IVORY[2], IVORY[3]), 4)
    note(26, 25, 11, 9, (PAPER[1], PAPER[2]), 3, True)
    # 작은 너와 지붕
    shingle(cv, 25.5, 2, 12, 20, 24.5, 2500, [LACQ[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3]])
    cv.rect(4, 1, 44, 2, WOOD[3]).rect(4, 1, 30, 1, WOOD[4]).rect(4, 3, 44, 1, WOOD[0])
    return ink(cv)


def stele() -> Cv:
    """옆을 보는 돌거북 등에 선 비석"""
    cv = Cv(48, 56)
    x, y = mesh(48, 56)
    g = GRANITE
    def part(one: Cv) -> None:
        lay(cv, x * 0, [INK], alpha(one.copy().outline()))
        cv.paste(one, 0, 0)
    # 받침돌
    one = Cv(48, 56)
    one.rect(4, 50, 40, 4, g[3]).rect(4, 50, 40, 1, g[5]).rect(4, 53, 40, 1, g[1]).rect(40, 51, 4, 3, g[2])
    part(one)
    # 꼬리와 발
    one = Cv(48, 56)
    one.poly([(40, 44), (45, 42), (43, 48), (39, 48)], g[2])
    for fx in (12, 33):
        one.oval(fx, 45, 8, 7, g[3]).oval(fx, 45, 6, 5, g[4]).dots([(fx + 1, 51), (fx + 3, 51), (fx + 5, 51)], g[1])
    part(one)
    # 등딱지
    one = Cv(48, 56)
    m = (np.hypot((x - 26) / 16, (y - 48) / 13) < 1) & (y < 48)
    ci, cj, f1, f2, dx, dy = W.worley(x / 7 + 0.3, y / 6 + 0.2, np.zeros((16, 16)) + np.array([0.25, -0.25] * 8)[:, None], np.zeros((16, 16)))
    lev = 3.9 - (x - 26) / 14 - (y - 40) / 8
    lay(one, np.clip(np.floor(np.where(f2 - f1 < 0.16, lev - 2, lev)), 1, 5), g, m)
    one.rect(10, 46, 33, 2, g[2]).rect(10, 46, 20, 1, g[4])
    part(one)
    # 목과 머리
    one = Cv(48, 56)
    one.poly([(12, 47), (10, 41), (7, 38), (3, 40), (2, 43), (4, 46), (8, 47)], g[3])
    one.poly([(9, 40), (7, 38), (3, 40), (2, 42), (7, 42)], g[4]).line([(2, 44), (6, 44)], INK).rect(5, 40, 2, 2, INK).px(5, 40, IVORY[3]).line([(8, 43), (9, 46)], g[1])
    part(one)
    # 비신
    one = Cv(48, 56)
    one.rect(16, 13, 20, 24, g[4]).rect(16, 13, 2, 24, g[5]).rect(33, 13, 3, 24, g[3]).rect(16, 36, 20, 1, g[2])
    n = fbm(x, y, 7, 5, 2510, 2)
    lay(one, x * 0, [g[3]], (n > 0.62) & (x > 18) & (x < 33) & (y > 14) & (y < 36))
    for k in range(4):
        for j in range(17, 35, 3):
            if (k * 5 + j) % 7:
                one.rect(19 + k * 4, j, 2, 2, g[1]).px(19 + k * 4, j, ROCK[2])
    part(one)
    # 구름과 여의주를 새긴 머릿돌
    one = Cv(48, 56)
    one.poly([(14, 14), (13, 9), (16, 4), (21, 2), (31, 2), (36, 4), (39, 9), (38, 14)], g[4])
    one.poly([(33, 14), (35, 4), (36, 4), (39, 9), (38, 14)], g[3]).line([(14, 9), (17, 4), (21, 2), (30, 2)], g[5]).line([(14, 14), (38, 14)], g[2])
    for d, cx in ((1, 18), (-1, 34)):
        one.line([(cx - 2 * d, 12), (cx - 2 * d, 9), (cx, 7), (cx + 2 * d, 8), (cx + 2 * d, 10), (cx, 10)], g[1])
        one.line([(cx + 1 * d, 12), (cx + 4 * d, 12)], g[1])
    one.oval(24, 5, 5, 5, BRASS[0]).oval(24, 5, 4, 4, BRASS[2]).px(25, 6, BRASS[3])
    part(one)
    W.moss(cv, 2512, 7)
    for i, tx in enumerate((1, 9, 42)):
        tuft(cv, tx, 51, i, 1, 4)
    return ink(cv)


def well() -> Cv:
    cv = Cv(42, 44)
    x, y = mesh(42, 44)
    for px in (5, 34):
        post(cv, px, 6, 3, 24)
    cv.rect(2, 5, 38, 3, WOOD[2]).rect(2, 5, 38, 1, WOOD[4]).rect(2, 7, 38, 1, WOOD[0])
    cv.oval(17, 3, 8, 8, WOOD[0]).oval(17, 3, 7, 7, WOOD[2]).oval(19, 5, 3, 3, WOOD[0]).px(18, 4, WOOD[4])
    cv.rect(21, 10, 1, 7, PAPER[2])
    # 우물 돌: 앞 둘레와 위로 보이는 물
    for k in range(9):
        a = math.pi * k / 8
        stone(cv, 20.5 + 15.5 * math.cos(a), 24 - 5 * math.sin(a), 4.2, 3.4, 2520 + k, GRANITE, facet=4, bias=0.3, flat=2)
    cv.oval(8, 19, 26, 11, INK).oval(10, 22, 22, 8, WATER[1]).rect(13, 25, 9, 1, WATER[3]).rect(20, 27, 7, 1, WATER[2]).rect(10, 21, 22, 2, INK)
    for row, (yy, n, rx) in enumerate(((29, 6, 15), (35, 7, 16))):
        for k in range(n):
            a = math.pi * (k + 0.5 * (row % 2) + 0.1) / (n - 0.4)
            one = Cv(42, 44)
            stone(one, 20.5 - rx * math.cos(a), yy + 3.6 * math.sin(a), 4.6, 4.2, 2540 + row * 10 + k, GRANITE, facet=5, bias=0.5 - 0.3 * (row) + 0.35 * math.cos(a), flat=0.95)
            lay(cv, x * 0, [ROCK[0]], alpha(one.copy().outline()))
            cv.paste(one, 0, 0)
    # 두레박
    cv.rect(17, 14, 9, 8, INK).rect(18, 15, 7, 6, WOOD[2]).rect(18, 15, 2, 6, WOOD[3]).rect(24, 15, 1, 6, WOOD[0]).rect(18, 17, 7, 1, STEEL[2]).rect(18, 15, 7, 1, WATER[3])
    for i, tx in enumerate((1, 36)):
        tuft(cv, tx, 39, i, 1, 4)
    return ink(cv)


def jars() -> Cv:
    cv = Cv(56, 36)
    footing(cv, 1, 55, 28, 6, 2560, 1, GRANITE)
    for x, y, w, h, t in ((3, 6, 13, 18, 0), (16, 3, 16, 21, 1), (33, 5, 14, 19, 0), (42, 11, 12, 17, 1), (8, 16, 14, 16, 1), (22, 14, 16, 18, 0), (37, 19, 11, 13, 0)):
        jar(cv, x, y, w, h, t)
    # 뚜껑에 두른 금줄과 고추
    cv.rect(24, 20, 12, 1, PAPER[2]).dots([(26, 21), (30, 21), (34, 21)], RED[2]).dots([(28, 21), (32, 21)], IVORY[3])
    return ink(cv)


def lamp(i: int) -> Cv:
    cv = Cv(20, 48)
    post(cv, 4, 6, 3, 38)
    cv.rect(2, 43, 9, 3, ROCK[3]).rect(2, 43, 7, 1, ROCK[4]).rect(8, 44, 3, 2, ROCK[1])
    cv.line([(6, 12), (10, 8)], WOOD[1]).rect(4, 6, 12, 2, WOOD[2]).rect(4, 6, 12, 1, WOOD[4]).rect(4, 4, 3, 2, WOOD[3])
    cv.rect(13, 8, 1, 3, PAPER[1])
    # 청사초롱: 위는 붉고 아래는 푸르다
    hot = i == 1
    cv.rect(8, 10, 11, 18, INK).rect(9, 11, 9, 2, BRASS[1]).rect(9, 11, 6, 1, BRASS[3])
    cv.rect(9, 13, 9, 7, RED[2]).rect(9, 20, 9, 5, BLUE[2]).rect(17, 13, 1, 7, RED[1]).rect(17, 20, 1, 5, BLUE[1])
    cv.rect(11, 14, 5, 5, RED[3] if not hot else FIRE[3]).rect(12, 15, 3, 4, FIRE[3] if not hot else FIRE[4]).rect(11, 20, 5, 4, BLUE[3] if not hot else BLUE[4]).rect(12, 20, 3, 2, BLUE[4] if not hot else FIRE[4])
    cv.rect(9, 25, 9, 2, BRASS[1]).rect(9, 25, 6, 1, BRASS[2])
    cv.rect(13, 28, 1, 3, RED[2]).rect(12, 31, 3, 3, RED[2]).px(12, 31, RED[3])
    return ink(cv)


def capstone(cv: Cv, x0: int, x1: int, y: int) -> None:
    """돌담 위 기와. 가로로 이어진다"""
    for i in range(x0, x1):
        k = i % 6
        c = [4, 3, 3, 1, 1, 2][k]
        cv.rect(i, y + 2, 1, 6, TILE[c]).px(i, y + 2, TILE[1])
        if k < 3:
            cv.px(i, y + 5, TILE[max(1, c - 1)]).px(i, y + 8, TILE[4 if k == 1 else 2])
        else:
            cv.px(i, y + 8, TILE[1])
        cv.px(i, y + 9, INK)
    cv.rect(x0, y, x1 - x0, 3, TILE[2]).rect(x0, y, x1 - x0, 1, TILE[4]).rect(x0, y + 2, x1 - x0, 1, TILE[1])


def wall_face(w: int, h: int, var: int) -> Cv:
    """돌과 흙을 섞어 쌓은 담. 좌우 끝이 같아 옆으로 이어진다"""
    cv = Cv(w, h)
    tone, edge, dx, dy = rock_field(w, h, 8, h / 3, 2600, var, ())
    lev = 2.9 + (tone - 0.5) * 2.2 - dx * 0.9 - dy * 1.5
    lay(cv, clean(np.where(edge < 0.16, 0.0, np.clip(np.floor(lev), 1, 5))), [DIRT[0], ROCK[2], ROCK[3], ROCK[3], ROCK[4], ROCK[5]])
    return cv


def wall_piece(var: int, left: bool = False, right: bool = False) -> Cv:
    cv = Cv(24, 30)
    cv.paste(wall_face(24, 18, var), 0, 10)
    capstone(cv, 0, 24, 1)
    dim(cv, (mesh(24, 30)[1] >= 11) & (mesh(24, 30)[1] < 13))
    cv.rect(0, 0, 24, 1, INK).rect(0, 28, 24, 1, INK).rect(0, 29, 24, 1, None)
    if var == 1:
        for i, tx in enumerate((3, 9, 17)):
            tuft(cv, tx, 25, i, 1, 4)
        cv.grid(12, 9, ["l.ll.", "mlmml", "dmm.m", ".d.dm", "....d"], {"l": LEAF[4], "m": LEAF[3], "d": LEAF[1]})
    for on, a, b in ((left, 0, 1), (right, 23, 22)):
        if on:
            cv.rect(a, 0, 1, 30, None).rect(b, 1, 1, 27, INK)
    return cv


def wall_vertical() -> Cv:
    """세로로 이어지는 담. 24px마다 겹쳐 놓으면 맨 아래 것만 앞면이 보인다"""
    cv = Cv(24, 44)
    cv.paste(wall_face(24, 18, 0), 0, 24)
    # 위에서 본 기와: 가운데 용마루에서 양옆으로 기왓골이 내려간다. 왼쪽 비탈이 밝다
    for j in range(27):
        k = j % 6
        for x0, x1, tone in ((2, 10, 0), (14, 22, 1)):
            c = max(1, [3, 3, 2, 1, 0, 1][k] - tone) if k != 4 else 0
            cv.rect(x0, j, x1 - x0, 1, TILE[c])
            # 겹친 기와의 턱
            if k < 3:
                cv.px(x0 + 4, j, TILE[max(1, c - 1)])
        # 막새
        if k < 3:
            cv.px(2, j, TILE[4 if k == 1 else 2]).px(21, j, TILE[3 if k == 1 else 1])
        cv.rect(9, j, 6, 1, STEEL[1]).rect(10, j, 3, 1, STEEL[2]).px(10, j, STEEL[3])
        if j % 12 == 5:
            cv.rect(9, j, 6, 1, STEEL[0])
        if j % 12 == 6:
            cv.rect(10, j, 4, 1, STEEL[3])
    cv.rect(2, 26, 20, 1, INK)
    m = mesh(24, 44)
    cv.rect(0, 0, 1, 44, None).rect(23, 0, 1, 44, None).rect(1, 0, 1, 27, INK).rect(22, 0, 1, 27, INK)
    cv.rect(0, 27, 3, 17, None).rect(21, 27, 3, 17, None).rect(3, 27, 1, 16, INK).rect(20, 27, 1, 16, INK).rect(3, 42, 18, 1, INK).rect(0, 43, 24, 1, None)
    dim(cv, (m[1] >= 27) & (m[1] < 30))
    return cv


def lily(k: int) -> Cv:
    """못에 띄우는 연잎과 연꽃"""
    cv = Cv(30, 18)
    pads = [((2, 7, 13, 7), (13, 3, 11, 6), (15, 9, 13, 7)), ((3, 4, 11, 6), (11, 8, 15, 8))][k]
    for i, (x, y, w, h) in enumerate(pads):
        one = Cv(30, 18)
        one.oval(x, y, w, h, LEAF[2]).oval(x, y, w - 1, h - 1, LEAF[3]).rect(x + 3, y + 1, w // 2 - 1, 1, LEAF[4])
        cx, cy = x + w // 2, y + h // 2
        one.line([(cx, cy), (x + 2, cy)], LEAF[2]).line([(cx, cy), (cx + w // 4, y + 1)], LEAF[2]).line([(cx, cy), (cx + 2, y + h - 2)], LEAF[1])
        if i % 2 == 0:
            one.poly([(cx, cy), (x + w - 1, cy - 1), (x + w - 1, cy + 1)], None)
        lay(cv, mesh(30, 18)[0] * 0, [WATER[1]], alpha(one.shift(1, 1)))
        lay(cv, mesh(30, 18)[0] * 0, [INK], alpha(one.copy().outline()))
        cv.paste(one, 0, 0)
    fx, fy = ((16, 2), (4, 1))[k]
    flower = Cv(30, 18)
    flower.grid(fx, fy, ["...w...", ".w.ww..", "wwpwwpw", "pwwwpwp", ".pwpwp.", "..ddd.."], {"w": IVORY[3], "p": ROSE[2], "d": ROSE[1]})
    lay(cv, mesh(30, 18)[0] * 0, [INK], alpha(flower.copy().outline()))
    return cv.paste(flower, 0, 0)


def reeds() -> Cv:
    """물가에 돋은 부들"""
    cv = Cv(30, 36)
    r = rng(2690)
    for i in range(15):
        x0 = 6 + i * 18 / 14
        lean, h = (i - 7) * 0.75 + r.uniform(-1.5, 1.5), 16 + r.uniform(0, 11) - abs(i - 7) * 0.7
        c = (LEAF[1], LEAF[2], LEAF[3], LEAF[4])[(i * 5) % 4]
        pts = [(round(x0 + lean * t * t), round(34 - h * t)) for t in (0, 0.35, 0.7, 1)]
        cv.line(pts, c).line([(a + 1, b) for a, b in pts[:3]], LEAF[1] if c != LEAF[1] else LEAF[0])
    for x, top, d in ((10, 6, -2), (16, 2, 0), (22, 8, 2)):
        cv.line([(x, 33), (x + d, top)], LEAF[3])
        cv.rect(x + d - 1, top + 2, 3, 8, DIRT[1]).rect(x + d - 1, top + 2, 1, 7, DIRT[3]).rect(x + d + 1, top + 2, 1, 8, DIRT[0]).px(x + d, top, PAPER[2])
    return ink(cv)


def sotdae() -> Cv:
    cv = Cv(30, 72)
    tube(cv, [(14, 69, 2.2), (15, 40, 1.8), (14, 12, 1.4)], WOOD, 2700)
    # 나무 오리
    cv.grid(3, 2, [
        "....lll.................",
        "...lmmml................",
        "..mmkmmm................",
        "bbbmmmmm..........ll....",
        ".bbbmmmd........lllm....",
        "....mmmd.....lllmmd.....",
        "....lmmmllllllmmmmd.....",
        "...llmmmmmmmmmmmdd......",
        "...lmmdddmmmmmddd.......",
        "...mmmmmdddddddd........",
        "....ddmmmmmddd..........",
        "......ddddd.............",
    ], {"l": WOOD[4], "m": WOOD[3], "d": WOOD[1], "k": INK, "b": WOOD[2]})
    cv.rect(13, 13, 3, 2, WOOD[1])
    # 몸통에 감은 금줄과 거기 끼운 종이, 색 끈
    for j in (22, 25, 28):
        cv.rect(11, j, 8, 2, PAPER[2]).rect(11, j + 1, 8, 1, PAPER[0]).dots([(12, j), (15, j), (18, j)], PAPER[3])
    for x, y0, ln, c, d in ((9, 26, 10, (RED[2], RED[1]), -1), (19, 24, 12, (BRASS[2], BRASS[1]), 1), (12, 31, 9, (IVORY[3], IVORY[1]), 0), (16, 31, 12, (TEAL[2], TEAL[1]), 0)):
        for j in range(ln):
            o = x + d * (j // 5)
            cv.px(o, y0 + j, c[0]).px(o + 1, y0 + j, c[1])
    for k, (sx, sy) in enumerate(((8, 66), (21, 66), (14, 68))):
        stone(cv, sx, sy, 5, 3.8, 2710 + k, facet=5, bias=0.2, flat=0.8)
    return ink(cv)


def stall(kind: int) -> Cv:
    cv = Cv(60, 56)
    for px in (5, 52):
        post(cv, px, 12, 3, 42)
    cv.rect(8, 20, 44, 16, HAIR[0]).rect(8, 20, 44, 3, INK)
    # 좌판
    cv.rect(3, 35, 54, 8, WOOD[3]).rect(3, 35, 54, 1, WOOD[4]).rect(3, 42, 54, 1, WOOD[1])
    cv.rect(4, 43, 52, 10, WOOD[1])
    for i in range(4, 56, 7):
        cv.rect(i, 43, 6, 10, WOOD[2]).rect(i, 43, 1, 10, WOOD[3]).px(i + 3, 46 + i % 5, WOOD[0])
    cv.rect(3, 43, 54, 1, WOOD[0])
    goods = Cv(60, 56)
    if kind == 0:
        # 과일과 푸성귀
        def heap(x: int, ramp: tuple[str, str, str], leaf: bool) -> None:
            goods.rect(x - 1, 36, 15, 5, WOOD[2]).rect(x - 1, 36, 15, 1, WOOD[4]).rect(x, 38, 13, 1, WOOD[1]).rect(x, 40, 13, 1, WOOD[0])
            for r_, (yy, n) in enumerate(((32, 3), (28, 2), (25, 1))):
                for k in range(n):
                    px = x + r_ * 2 + k * 4 + (r_ == 2)
                    goods.oval(px, yy, 5, 5, ramp[0]).oval(px, yy, 4, 4, ramp[1]).rect(px + 1, yy + 1, 1, 1, ramp[2])
                    if leaf:
                        goods.px(px + 2, yy, LEAF[3])
        heap(6, (RED[1], RED[2], RED[3]), True)
        heap(23, (FOX[1], FOX[2], FOX[3]), True)
        goods.rect(39, 37, 14, 4, WOOD[2]).rect(39, 37, 14, 1, WOOD[4]).rect(39, 40, 14, 1, WOOD[0])
        for k in range(3):
            goods.oval(39 + k * 5, 30, 5, 9, IVORY[2]).oval(39 + k * 5, 30, 4, 8, IVORY[3])
            goods.grid(38 + k * 5, 24, [".l..l.", "lml.ml", ".mlmm.", "..mm..", "..mm..", "..mm.."], {"l": LEAF[4], "m": LEAF[2]})
        aw = (RED[1], RED[2], RED[3])
    elif kind == 1:
        # 비단 두루마리
        for k, c in enumerate(((ROSE), (TEAL[1:]), (PURPLE[1:4]), (BRASS[1:]), (BLUE[1:4]))):
            goods.rect(6 + k * 10, 24, 8, 16, c[1]).rect(6 + k * 10, 24, 2, 16, c[2]).rect(12 + k * 10, 24, 2, 16, c[0]).oval(6 + k * 10, 22, 8, 5, c[2]).oval(8 + k * 10, 23, 4, 3, IVORY[2])
            goods.dots([(9 + k * 10, 29), (10 + k * 10, 33), (9 + k * 10, 37)], c[2])
        goods.poly([(20, 38), (33, 38), (34, 47), (31, 45), (28, 48), (24, 45), (21, 47)], ROSE[1])
        goods.line([(20, 38), (33, 38)], ROSE[2]).line([(24, 40), (24, 45)], ROSE[0]).line([(30, 40), (30, 46)], ROSE[0])
        aw = (BLUE[1], BLUE[2], BLUE[3])
    else:
        # 탈과 사기그릇
        for x, face, hair in ((10, (FOX[2], FOX[3]), INK), (25, (IVORY[2], IVORY[3]), INK), (40, (RED[1], RED[2]), INK)):
            goods.oval(x, 20, 11, 13, face[0]).oval(x, 20, 10, 12, face[1]).rect(x + 2, 24, 3, 1, hair).rect(x + 7, 24, 2, 1, hair).rect(x + 5, 25, 1, 3, face[0]).rect(x + 3, 29, 5, 1, hair).px(x + 2, 28, hair).px(x + 8, 28, hair).px(x + 5, 21, RED[2])
        for x, c in ((8, TEAL), (20, IVORY), (31, STEEL[1:]), (43, TEAL)):
            goods.rect(x, 36, 8, 2, c[3]).rect(x + 1, 38, 6, 2, c[2]).rect(x + 2, 40, 4, 1, c[1]).rect(x + 6, 36, 2, 3, c[1])
        aw = (BRASS[0], BRASS[1], BRASS[2])
    lay(cv, mesh(60, 56)[0] * 0, [INK], alpha(goods.copy().outline()))
    cv.paste(goods, 0, 0)
    # 줄무늬 차양
    x, y = mesh(60, 56)
    v = (y - 3) / 15
    sp = 23 + 6 * np.clip(v, 0, 1)
    k = np.floor((x - 29.5) / sp * 4.5 + 40.5).astype(int)
    drop = 18 + np.where(np.mod((x - 1) / 58 * 9, 1) * (1 - np.mod((x - 1) / 58 * 9, 1)) > 0.12, 3, 1)
    m = (np.abs(x - 29.5) <= sp) & (y >= 3) & (y < drop)
    c = np.where(k % 2 == 0, 1, 4)
    c = np.where(v < 0.2, c + 1, np.where((v > 0.92) | (x > 50), c - 1, c))
    lay(cv, c * 1.0, [aw[0], aw[1], aw[2], IVORY[1], IVORY[2], IVORY[3]], m)
    overhang(cv, m, 3)
    cv.rect(6, 2, 48, 2, WOOD[2]).rect(6, 2, 48, 1, WOOD[4])
    return ink(cv)


def table() -> Cv:
    cv = Cv(52, 34)
    flat_bed(cv, 2, 15, 48, 17)
    tray(cv, 12, 10, 26)
    cv.oval(41, 17, 7, 4, BLUE[1]).oval(41, 16, 7, 4, BLUE[2]).rect(42, 17, 4, 1, BLUE[3])
    return ink(cv)


def haystack() -> Cv:
    cv = Cv(42, 40)
    x, y = mesh(42, 40)
    h = np.clip((y - 3) / 34, 0, 1)
    half = 3 + 15 * np.sin(np.clip(h * 1.25, 0, 1) * math.pi / 2) ** 0.8 + (vn(y, x * 0, 1.5, 9, 2801) - 0.5) * 2
    s = (x - 20.5) / half
    u = (x - 20.5) / (0.25 + h * 0.75)
    n = vn(u + 60, y, 1.4, 8, 2802) * 0.7 + vn(u + 60, y, 4, 9, 2803) * 0.3
    lev = 3.6 - s * 1.3 - h * 0.7 + (n - 0.5) * 3
    lev = np.where(np.abs(h - 0.36) < 0.03, 1, lev)
    m = (np.abs(s) < 1) & (y >= 3) & (y < 37 + (vn(x, y * 0, 1.2, 9, 2804) - 0.5) * 3)
    lay(cv, clean(np.clip(np.floor(lev), 0, 5)), [DIRT[1], DIRT[2], PAPER[0], PAPER[1], PAPER[2], PAPER[3]], m)
    cv.rect(13, 14, 15, 1, DIRT[1]).rect(13, 13, 15, 1, PAPER[3])
    for px, d in ((20, 0), (18, -1), (23, 1), (21, 1)):
        cv.line([(px, 5), (px + d * 2, 1)], PAPER[2])
    cv.line([(31, 36), (37, 14)], WOOD[2]).line([(32, 36), (38, 14)], WOOD[0])
    for k in (-3, 0, 3):
        cv.line([(37, 14), (37 + k, 8)], WOOD[3])
    return ink(cv)


def props() -> dict[str, Cv]:
    out = {"willow": willow(), "inn": inn(), "smithy": smithy(), "school": school(), "gate": gate(), "house0": house(0), "house1": house(1),
           "board": board(), "stele": stele(), "well": well(), "jars": jars(), "sotdae": sotdae(), "table": table(), "haystack": haystack(),
           "wall": wall_piece(0), "wall1": wall_piece(1), "wall2": wall_piece(2), "wallL": wall_piece(0, left=True), "wallR": wall_piece(0, right=True), "wallv": wall_vertical(),
           "lily0": lily(0), "lily1": lily(1), "reeds": reeds()}
    out |= {f"lamp{i}": lamp(i) for i in range(2)} | {f"stall{i}": stall(i) for i in range(3)}
    return out


# ---------------------------------------------------------------- 배경: 밤의 버들골

BW, BH = W.BW, W.BH
# 밤 장면에 쓰는 색. 채도가 튀는 색은 뺀다
NIGHT_SET = NIGHT[:4] + BLUE[:2] + [INK, PURPLE[0]] + HAIR + ROCK + DIRT + LACQ + RED[:3] + LEAF + GRASS + STEEL + IVORY + BRASS + PAPER + WATER[:4] + BLUE[2:4] + TEAL[:3] + ROSE + [FIRE[1], FIRE[2], FIRE[3], FIRE[4], RED[3]]
GREEN_SET = NIGHT[:3] + [INK, WATER[0], WATER[1], TEAL[0]] + LEAF + GRASS
GREENS = {rgba(c)[:3] for c in LEAF + GRASS}
GLOW_KEEP = {rgba(c)[:3] for c in FIRE}


def relight(cv: Cv, lamps: list[tuple[float, float, float, float]], seed: int, steps: int = 6, ban: tuple[str, ...] = ()) -> Cv:
    """낮 그림을 밤으로 바꾼다. 색마다, 빛의 단계마다 공용 색 하나로 옮겨 얼룩이 생기지 않는다.
    lamps는 (x, y, 반지름, 세기)"""
    x, y = mesh(cv.w, cv.h)
    wob = (fbm(x, y, 9, 5, seed, 2) - 0.5) * 0.16
    light = np.zeros(x.shape)
    for lx, ly, rad, amp in lamps:
        light = light + amp * np.clip(1 - np.hypot(x - lx, (y - ly) * 1.25) / rad, 0, 1) ** 1.4
    band = np.clip(np.floor((np.clip(light, 0, 1) + wob * (light > 0.03)) * steps), 0, steps - 1).astype(int)
    # 잎은 등불을 받아도 흙빛이 되지 않게 초록 계열 안에서만 고른다
    full, green = (np.array([rgba(c)[:3] for c in dict.fromkeys(q) if c not in ban], float) for q in (NIGHT_SET, GREEN_SET))
    src = np.array(cv.im)
    out = src.copy()
    cool, warm = np.array([0.30, 0.38, 0.60]), np.array([1.02, 0.84, 0.60])
    for c in np.unique(src[src[:, :, 3] > 0][:, :3], axis=0):
        if tuple(int(v) for v in c) in GLOW_KEEP:
            continue
        here = (src[:, :, :3] == c).all(2) & (src[:, :, 3] > 0)
        pal = green if tuple(int(v) for v in c) in GREENS else full
        for b in np.unique(band[here]):
            t = b / (steps - 1)
            want = c * (cool * (1 - t) + warm * t) + np.array([2, 5, 16]) * (1 - t)
            mean = (pal + want) / 2
            diff = pal - want
            dist = (2 + mean[:, 0] / 256) * diff[:, 0] ** 2 + 4 * diff[:, 1] ** 2 + (3 - mean[:, 0] / 256) * diff[:, 2] ** 2
            out[here & (band == b), :3] = pal[int(dist.argmin())]
    return Cv(cv.w, cv.h).paste(Image.fromarray(out, "RGBA"), 0, 0)


def sky_lamp(cv: Cv, x: int, y: int, size: int) -> None:
    """하늘로 띄운 풍등"""
    if size == 0:
        cv.rect(x, y, 2, 2, FIRE[2]).px(x, y, FIRE[3])
    elif size == 1:
        cv.rect(x, y, 4, 5, FIRE[2]).rect(x, y + 2, 4, 3, FIRE[3]).rect(x + 1, y + 3, 2, 1, FIRE[4]).px(x, y, FIRE[1]).px(x + 3, y, FIRE[1]).rect(x + 1, y + 5, 2, 1, FIRE[1])
    else:
        cv.rect(x + 1, y, 5, 1, FIRE[1]).rect(x, y + 1, 7, 3, FIRE[2]).rect(x, y + 4, 7, 4, FIRE[3]).rect(x + 2, y + 5, 3, 3, FIRE[4]).rect(x + 1, y + 8, 5, 1, FIRE[1]).rect(x + 6, y + 1, 1, 6, FIRE[1])


def night_ground(cv: Cv, lamps: list[tuple[float, float, float, float]]) -> None:
    """등불이 고인 마을 땅. 재질마다 어둠에서 빛까지 한 줄 색을 정해 두어 얼룩이 섞이지 않는다"""
    x, y = mesh(BW, BH)
    land = y >= 113
    u, v, _ = W.ground_uv()
    # 불빛은 땅에 납작한 타원으로 고인다
    light = 0.10 + 0.10 * np.clip((y - 150) / 60, -1, 1)
    for lx, ly, rad, amp in lamps + [(240, 178, 210, 0.55)]:
        gy = max(ly + 36, 134) if ly < 130 else ly + 20
        light = light + amp * 0.75 * np.clip(1 - np.hypot(x - lx, (y - gy) * 2.3) / (rad * 1.35), 0, 1) ** 1.3
    grain = fbm(u, v, 18, 3, 4020, 3) - 0.5
    lit = np.clip(light, 0, 0.98) * 5 + grain * 1.3
    lay(cv, clean(lit, 2), [WATER[0], LEAF[0], GRASS[0], GRASS[0], GRASS[1], GRASS[2]], land)
    # 발길에 닳은 마당과 성문·주막으로 가는 길
    wear = 1.12 - ((x - 240) / 226) ** 2 - ((y - 182) / 56) ** 2
    wear = np.maximum(wear, 1 - np.abs(x - (368 - (y - 118) * 1.1)) / np.maximum(24 + (y - 118) * 0.5, 1) * 0.7 - np.clip(y - 178, 0, 99) / 20)
    wear = wear + (fbm(u, v, 14, 4, 4021, 3) - 0.5) * 0.55
    soil = [HAIR[0], ROCK[0], ROCK[0], ROCK[1], ROCK[1], ROCK[2]]
    lay(cv, clean(lit, 2), soil, land & (wear > 0.35))
    # 나무 둘레의 넓적한 박석
    jr = rng(4023)
    ci, cj, f1, f2, dx, dy = W.worley(u / 26 + 20, v / 11, (jr.random((40, 40)) - 0.5) * 0.8, (jr.random((40, 40)) - 0.5) * 0.8)
    tone = jr.random((40, 40))[cj, ci]
    slab = land & (1 - ((x - 240) / 132) ** 2 - ((y - 160) / 36) ** 2 + (tone - 0.5) * 0.35 > 0.08)
    flag = np.clip(np.floor(np.clip(light, 0, 0.98) * 5 + 0.5 + (tone - 0.5) * 0.9), 1, 5)
    top = (np.roll(f2 - f1 < 0.075, 1, 0)) & (f2 - f1 >= 0.075) & (flag >= 3)
    lay(cv, np.where(f2 - f1 < 0.075, 0, flag + top * 1.0), [ROCK[0], ROCK[0], ROCK[1], ROCK[1], ROCK[2], ROCK[3], ROCK[4]], slab)
    # 박석 아래쪽 두께
    lip = np.roll(slab, 1, 0) & ~slab & land
    lay(cv, x * 0, [HAIR[0]], lip | (np.roll(lip, 1, 0) & ~slab))
    r = rng(4024)
    for _ in range(130):
        px, py = int(r.integers(0, BW)), int(r.integers(118, BH))
        if wear[py, px] < 0.28 and not slab[py, px]:
            c = (LEAF[0], GRASS[0], GRASS[1]) if light[py, px] < 0.35 else (GRASS[0], GRASS[1], GRASS[3])
            W.blade(cv, px, py, max(1, round((py - 60) / 45 * r.uniform(0.7, 1.2))), c, int(r.integers(1 << 30)))
        elif r.random() < 0.3 and not slab[py, px]:
            cv.rect(px, py, 2, 1, HAIR[2]).rect(px, py + 1, 3, 1, HAIR[0])


def bg_town() -> Cv:
    cv = Cv(BW, BH)
    x, y = mesh(BW, BH)
    # 하늘: 위는 짙고 산 가까이는 푸르게 밝다
    n = fbm(x, y, 80, 12, 4000, 3)
    lay(cv, clean(np.clip(np.floor(y / 33 + (n - 0.5) * 1.9), 0, 2), 2), [NIGHT[0], NIGHT[1], NIGHT[2]])
    haze = fbm(x + y * 1.6, y * 1.0, 60, 16, 4001, 3)
    lay(cv, x * 0, [NIGHT[1]], (haze > 0.62) & (y < 44))
    r = rng(4002)
    for _ in range(150):
        sx, sy = int(r.integers(0, BW)), int(r.integers(0, 78))
        c = [NIGHT[3], NIGHT[4], BLUE[4], IVORY[3]][int(r.choice(4, p=[.42, .32, .16, .10]))]
        cv.px(sx, sy, c)
        if c == IVORY[3] and r.random() < 0.5:
            cv.dots([(sx - 1, sy), (sx + 1, sy), (sx, sy - 1), (sx, sy + 1)], NIGHT[3])
    # 달
    mx, my = 455, 24
    moon = np.hypot(x - mx, y - my)
    lay(cv, x * 0, [NIGHT[1]], (moon < 17 + (fbm(x, y, 6, 6, 4004, 2) - 0.5) * 12))
    lay(cv, clean(np.where(np.hypot(x - mx + 4, y - my + 3) < 10, 2, 1) - (fbm(x, y, 4, 4, 4003, 2) > 0.62) * 1.0), [PAPER[2], PAPER[3], IVORY[3]], (moon < 11) & (np.hypot(x - mx - 7, y - my + 2) > 9))
    # 먼 산과 가까운 숲
    W.peaks(cv, [(30, 48, 0.42), (92, 40, 0.5), (150, 52, 0.5), (300, 46, 0.45), (372, 52, 0.5), (440, 38, 0.45)], [NIGHT[1], NIGHT[2], NIGHT[3]], 4010)
    W.peaks(cv, [(0, 68, 0.3), (66, 70, 0.3), (190, 66, 0.3), (270, 70, 0.3), (340, 66, 0.3), (420, 68, 0.3), (480, 62, 0.3)], [NIGHT[0], NIGHT[0], NIGHT[1]], 4012)

    day = Cv(BW, BH)
    # 성벽
    for i in range(BW // T):
        _, up, dn = rampart(i % 3)
        day.paste(up, i * T, 66).paste(dn, i * T, 90)
    # 집과 나무. 창에 불이 들어와 있다
    ground, day = day, Cv(BW, BH)
    put = [("gate", gate(), 368, 121), ("inn", inn(True), 104, 132), ("house", house(0, True), 22, 126), ("house2", house(1, True), 477, 137),
           ("willow", willow(), 240, 152), ("jars", jars(), 34, 160), ("lampR", lamp(1), 424, 172), ("lampF", lamp(0), 70, 178)]
    for _, p, px, py in sorted(put, key=lambda q: q[3]):
        W.paste_in(day, p, px - p.w // 2, py - p.h)
    lamps = [(240 + lx - 74, ly, 40, 0.42) for lx, ly in ((34, 78), (56, 100), (92, 102), (112, 76), (128, 102), (16, 104), (75, 52), (52, 55), (97, 48))]
    lamps += [(228, 30, 90, 0.38), (240, 158, 150, 0.55), (300, 106, 60, 0.7), (430, 144, 72, 0.85), (72, 150, 66, 0.8), (340, 92, 34, 0.7), (397, 92, 34, 0.7), (92, 112, 58, 0.6), (120, 100, 50, 0.4), (30, 104, 46, 0.5), (471, 112, 46, 0.5), (370, 116, 40, 0.3), (368, 40, 60, 0.35), (146, 58, 58, 1.0), (185, 60, 60, 0.3), (292, 64, 60, 0.35)]
    cv.paste(relight(ground, lamps, 4030), 0, 0)
    night_ground(cv, [q for q in lamps if q[1] > 70])
    cv.paste(relight(day, lamps, 4030), 0, 0)
    for sx, sy, z in ((196, 8, 0), (300, 14, 1), (322, 34, 0), (152, 16, 2), (128, 34, 1), (110, 10, 0), (174, 40, 1), (60, 22, 1), (84, 44, 0), (30, 10, 0), (398, 12, 2), (424, 40, 1), (392, 46, 0), (330, 6, 0)):
        sky_lamp(cv, sx, sy, z)
    return cv


# ---------------------------------------------------------------- 예시 마을 지도

# # 성벽, . 풀밭, p 흙길, s 돌마당, w 못
PLAN = [
    "..............................",
    "..............................",
    "##############################",
    "##############################",
    "##############################",
    ".............pppp.............",
    ".............pppp.............",
    "...pppp......pppp.......pppp..",
    "..ppppppppppppppppppppppppppp.",
    "...pppppppppppppppppppppppppp.",
    "...ppp....ssssssssss....ppp...",
    "....pp...ssssssssssss....pp...",
    "....pp..ssssssssssssss...pp...",
    "....pp..ssssssssssssss...pp...",
    "...ppppppsssssssssssssppppppp.",
    "...ppppppssssssssssssspppppp..",
    "..ppp...ssssssssssssss..pp....",
    "...pp...sssssssssssss..ppp....",
    "...ppp....sssssssss....pp.....",
    "..pppppppppppppp......wwwww...",
    "..ppppppppppppp....wwwwwwwww..",
    "...pppp.....ppp...wwwwwwwwww..",
    "............ppp....wwwwwwww...",
    "............ppp...............",
]
PUT = [
    ("gate", 15, 5), ("inn", 5, 8), ("smithy", 25, 8), ("willow", 15, 14), ("school", 5, 14), ("house0", 26, 14), ("house1", 6, 22),
    ("board", 11, 8.6), ("stele", 20, 9), ("well", 22, 17.4), ("jars", 10.4, 21.4), ("lamp0", 12, 6), ("lamp1", 18, 6), ("sotdae", 7, 17.6), ("sotdae", 23, 11.8),
    ("stall0", 10, 12.6), ("stall1", 20, 13.6), ("stall2", 10.4, 17), ("table", 17, 17.6), ("haystack", 28, 17), ("lamp0", 8, 10), ("lamp1", 19, 18.2), ("table", 26, 9.6), ("haystack", 1.4, 21),
    ("lily0", 24, 20.6), ("lily1", 21, 21.4), ("lily1", 25, 21.8), ("reeds", 18.3, 22), ("reeds", 27.8, 20),
]


def pick(at, i: int, j: int, r: np.random.Generator) -> str:
    """지도 글자에서 타일 이름 고르기. 게임 쪽도 이 차례를 따르면 된다"""
    c = at(i, j)
    if c == "#":
        t = "tbase" if at(i, j + 1) != "#" else "tface" if at(i, j + 2) != "#" else "ttop"
        return t + str(r.integers(2 if t == "ttop" else 3))
    if c == ".":
        return f"tflower{r.integers(2)}" if r.random() < 0.06 else f"tgrass{r.integers(6)}"

    def mask(hit) -> int:
        m = sum(b for b, a, q in ((N_, 0, -1), (E_, 1, 0), (S_, 0, 1), (W_, -1, 0)) if hit(at(i + a, j + q)))
        return m

    def corners(hit, sides: int) -> int:
        return sum(b for b, a, q, side in ((NE_, 1, -1, N_ | E_), (SE_, 1, 1, S_ | E_), (SW_, -1, 1, S_ | W_), (NW_, -1, -1, N_ | W_)) if hit(at(i + a, j + q)) and not sides & side)

    turf = (lambda q: q != "w") if c == "w" else (lambda q: q in ".#w")
    g = mask(turf)
    p = mask(lambda q: q == "p") if c == "s" else 0
    side = g | p
    g += corners(turf, side)
    p += corners(lambda q: q == "p", side) if c == "s" else 0
    if p:
        return f"tyard_{g}_{p}"
    name = {"p": "path", "s": "stone", "w": "water"}[c]
    if g:
        return f"t{name}_{g}_{0 if c == 'w' else r.integers(2)}"
    return f"t{name}{r.integers(4) * 2 if c == 'w' else r.integers(4)}"


def demo(ts: dict[str, Cv], ps: dict[str, Cv]) -> Cv:
    """30x24칸 마을. FieldScene.paintMap과 같은 차례로 깐다"""
    h, w = len(PLAN), len(PLAN[0])
    cv = Cv(w * T, h * T)
    r = rng(3000)
    at = lambda i, j: PLAN[min(max(j, 0), h - 1)][min(max(i, 0), w - 1)]
    for j in range(h):
        for i in range(w):
            cv.paste(ts[pick(at, i, j, r)], i * T, j * T)
    old = {n: Image.open(OUT / f"{n}.png").convert("RGBA") for n in ("props", "heroes_field")}
    def crop(k: str, x: int, y: int, ww: int, hh: int) -> Cv:
        c = Cv(ww, hh)
        return c.paste(old[k].crop((x, y, x + ww, y + hh)), 0, 0)
    ps = ps | {"tree0": crop("props", 97, 0, 72, 96), "tree1": crop("props", 170, 0, 72, 96), "bush0": crop("props", 72, 113, 36, 30)}
    ps |= {f"hero{k}": crop("heroes_field", 0, k * 144, 48, 48) for k in range(4)}
    put = [(n, round(x * T + 12), round((y + 1) * T)) for n, x, y in PUT]
    put += [("tree0", x, y) for x, y in ((30, 70), (150, 62), (230, 72), (500, 66), (590, 74), (690, 64))] + [("tree1", 88, 66), ("tree1", 640, 60), ("tree0", 32, 210), ("tree1", 684, 480), ("bush0", 60, 470), ("bush0", 400, 556), ("bush0", 200, 292), ("bush0", 560, 400)]
    put += [(("wall1", "wall", "wall2", "wall", "wall2", "wall2", "wall")[k % 7], 12 + k * 24, 575) for k in range(30) if k not in (12, 13)] + [("wallv", 12, 140 + 24 * k) for k in range(18)] + [("wallv", 708, 140 + 24 * k) for k in range(18)]
    put += [("hero0", 330, 402), ("hero1", 440, 246), ("hero2", 262, 262), ("hero3", 515, 262)]
    shade = Image.new("RGBA", cv.im.size, (0, 0, 0, 0))
    for n, px, py in put:
        if n.startswith("hero"):
            ImageDraw.Draw(shade).ellipse((px - 9, py - 3, px + 9, py + 3), fill=(24, 16, 16, 90))
    cv.im.alpha_composite(shade)
    for n, px, py in sorted(put, key=lambda q: q[2]):
        p = ps[n]
        W.paste_in(cv, p, px - p.w // 2, py - p.h + (3 if n.startswith("hero") else 1))
    return cv


def stage(bg: Cv) -> Cv:
    """배경 앞에 주인공과 몹을 세워 인물이 묻히지 않는지 본다"""
    cv = bg.copy()
    hero, mob = (Image.open(OUT / f"{n}.png").convert("RGBA") for n in ("heroes_battle", "mobs"))
    for k, (px, py) in enumerate(((90, 206), (150, 180), (30, 224), (120, 232))):
        cv.paste(hero.crop((0, k * 64, 64, k * 64 + 64)), px, py - 60)
    for k, (px, py) in enumerate(((300, 190), (350, 206), (400, 226))):
        cv.paste(mob.crop((0, k * 96, 48, k * 96 + 48)), px, py - 46)
    return cv


JOINED = {"wall", "wall1", "wall2", "wallL", "wallR", "wallv"}


def inspect(ts: dict[str, Cv], ps: dict[str, Cv]) -> None:
    """타일은 24x24에 빈 픽셀 없음, 소품은 바닥에 닿고 잘리지 않음. 어긋나면 멈춘다"""
    for n, c in ts.items():
        if (c.w, c.h) != (T, T) or not alpha(c).all():
            raise ValueError(f"타일 {n}: 빈 픽셀 또는 크기 오류")
    for n, c in ps.items():
        ys = np.nonzero(alpha(c).any(1))[0]
        if len(ys) == 0 or c.h - 1 - ys[-1] > 2:
            raise ValueError(f"소품 {n}: 비었거나 아래 여백이 2px 초과")
        # 이어 붙이는 담은 끝까지 차 있어야 정상이다
        if n not in JOINED and W.clipped(c):
            raise ValueError(f"소품 {n}: 캔버스 끝에서 잘림")


def main() -> None:
    ts, ps, bg = tiles(), props(), bg_town()
    inspect(ts, ps)
    if (bg.w, bg.h) != (BW, BH) or not alpha(bg).all():
        raise ValueError("bg_town: 빈 픽셀 또는 크기 오류")
    tim, tpos = atlas(ts, width=512, pad=1)
    pim, ppos = atlas(ps, width=512, pad=1)
    for im, n in ((tim, "tiles_town"), (pim, "props_town"), (bg.im, "bg_town")):
        W.check(im, n)
    save(tim, "tiles_town.png", tpos)
    save(pim, "props_town.png", ppos)
    save(bg.im, "bg_town.png")
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        town = demo(ts, ps).im
        preview(tim, out / "tiles.png", 3, bg="#ffffff")
        preview(pim, out / "props.png", 3)
        preview(town, out / "map.png", 3)
        preview(bg.im, out / "bg.png", 3)
        preview(stage(bg).im, out / "bg_stage.png", 3)
        for k, box in enumerate(((0, 100, 360, 340), (360, 100, 720, 340), (0, 336, 360, 576), (360, 336, 720, 576))):
            preview(town.crop(box), out / f"zoom{k}.png", 4)


if __name__ == "__main__":
    main()
