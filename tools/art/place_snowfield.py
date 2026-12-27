"""눈 벌판(snowfield)의 타일, 소품, 전투 배경을 그린다.

실행: python3 tools/art/place_snowfield.py [미리보기 폴더]
- 출력: public/assets/의 tiles_snowfield·props_snowfield(png, json)와 bg_snowfield.png
- 미리보기 폴더를 주면 확대 그림, 예시 지도, 예시 싸움을 그곳에 저장
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Sequence

import numpy as np
from PIL import Image

from pix import INK, OUT, PAL, SHEETS, Cv, atlas, preview, save
from place_lanternyard import like, paint
from place_mudflat import ball
from place_pinepass import braid, over, strewn
from region_goblin import cell, shade_oval
from region_lake import smooth
from world import BH, BW, T, alpha, check, chest, clean, clipped, fbm, flat_top, ink, lay, mesh, paste_in, peaks, rng, rock_field, tile_noise, tube, vnoise, worley

STEEL, IVORY, NIGHT, BLUE = PAL["steel"], PAL["ivory"], PAL["night"], PAL["blue"]
HAIR, DIRT, PAPER, BRASS, RED = PAL["hair"], PAL["dirt"], PAL["paper"], PAL["brass"], PAL["red"]
FIRE, FOX, ROSE, LACQ, SKIN = PAL["fire"], PAL["fox"], PAL["rose"], PAL["lacquer"], PAL["skin"]
TEAL, PURPLE, HEAL, FOXF = PAL["teal"], PAL["purple"], PAL["heal"], PAL["foxfire"]
GLOW, WHITE = PAL["glow"][0], "#ffffff"

ID = "snowfield"
SEAT = (160, 147)

# 어두운 색에서 밝은 색 순서
SNOW = [NIGHT[4], BLUE[4], STEEL[4], WHITE]
ICE = [BLUE[1], BLUE[2], BLUE[3], BLUE[4], FOXF[3], WHITE]
DEEP = [NIGHT[0], BLUE[0], BLUE[1], BLUE[2], BLUE[3]]
# 왕의 털빛과 같다
SHAG = [LACQ[0], DIRT[0], DIRT[1], SKIN[0], SKIN[1]]
TUSK = [PAPER[1], PAPER[3], IVORY[3], WHITE]
IRON = [INK, HAIR[0], HAIR[1], STEEL[0], STEEL[1], STEEL[2]]
TIN = [STEEL[0], STEEL[1], STEEL[2], STEEL[3], STEEL[4]]
# 밑그림이 비치는 종이와 연필
SHEET, LEAD, SOFT = IVORY[3], STEEL[1], STEEL[2]

Pt = tuple[float, float]


# ---------------------------------------------------------------- 붓

def puffs(cv: Cv, items: Sequence[tuple[float, float, float, float]], seed: int, line: str | None = NIGHT[2], ramp: Sequence[str] = SNOW) -> None:
    """뭉친 눈 덩이. 뒤에서 앞으로 쌓는다"""
    for i, (cx, cy, rx, ry) in enumerate(items):
        ball(cv, cx, cy, rx, ry, ramp, seed + i, 0.75, 0.35, line)


def cap(cv: Cv, x0: int, x1: int, thick: float, seed: int, hang: float = 2.5, line: str = NIGHT[2], full: float = 7, wrap: float = 0) -> None:
    """이미 있는 그림의 윗선을 따라 쌓인 눈. 아랫자락이 물결치며 늘어진다. full이 작을수록 가운데가 봉긋하고, wrap만큼 양 끝이 흘러내려 둥글게 감싼다"""
    a = alpha(cv)
    x0, x1 = max(x0, 1), min(x1, cv.w - 2)
    xs = np.arange(cv.w, dtype=float)
    n1, n2 = fbm(xs, xs * 0, 7, 1, seed, 2), fbm(xs, xs * 0, max(3.6, hang * 0.6), 1, seed + 1, 2)
    one = like(cv)
    for i in range(x0, x1 + 1):
        if not a[:, i].any():
            continue
        top = int(np.argmax(a[:, i]))
        q = (i - x0 + 0.5) / (x1 - x0 + 1)
        e = min(1.0, full * q * (1 - q)) ** 0.5
        up_ = max(1, round(thick * e * (0.7 + 0.6 * float(n1[i]))))
        dn = max(1, round(hang * (0.3 + 1.6 * float(n2[i])) + wrap * abs(2 * q - 1) ** 3))
        y0, y1 = top - up_, top + dn
        one.rect(i, y0, 1, y1 - y0 + 1, STEEL[4]).rect(i, y0, 1, max(1, round(up_ * 0.55)), WHITE)
        one.px(i, y1, BLUE[4])
        if q > 0.86:
            one.rect(i, y0 + 1, 1, y1 - y0, BLUE[4])
    over(cv, one, line)


def icicle(cv: Cv, x: float, y: float, ln: float, w: float, line: str | None = NIGHT[2]) -> None:
    """고드름 하나. 왼쪽이 희고 오른쪽이 푸르다"""
    one = like(cv)
    for j in range(round(ln)):
        half = w * (1 - j / ln) ** 0.8
        a, b = round(x - half), round(x + half * 0.8)
        for i in range(a, b + 1):
            one.px(i, round(y) + j, WHITE if i == a and j < ln - 2 else BLUE[3] if i == b and b > a + 1 else FOXF[3] if j < ln * 0.5 else BLUE[4])
    if line:
        over(cv, one, line)
    else:
        cv.paste(one, 0, 0)


def pencil(cv: Cv, pts: Sequence[Pt], c: str = LEAD, seed: int = 0, gap: float = 0.10, clip: np.ndarray | None = None) -> None:
    """손으로 그은 연필 선. 군데군데 옅어진다"""
    r = rng(seed, 91)
    k = 0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, round(max(abs(x1 - x0), abs(y1 - y0))))
        for i in range(n + 1):
            k += 1
            x, y = round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n)
            if not (0 <= x < cv.w and 0 <= y < cv.h) or (clip is not None and not clip[y, x]):
                continue
            cv.px(x, y, STEEL[3] if r.random() < gap else c)


def hatch(cv: Cv, m: np.ndarray, step: int = 4, c: str = STEEL[3], seed: int = 0) -> None:
    """그늘을 어림한 빗금"""
    x, y = mesh(cv.w, cv.h)
    n = fbm(x, y, 5, 5, seed, 1)
    lay(cv, x * 0, [c], m & ((x + y) % step == 0) & (n > 0.30))


def fur(cv: Cv, m: np.ndarray, seed: int, bias: np.ndarray | float = 0.0, lean: float = 0.0, lock: float = 11, line: str | None = INK, ramp: Sequence[str] = SHAG) -> None:
    """길게 늘어진 털. 끝이 뾰족한 뭉치마다 한 빛깔이고 사이에 가는 골이 진다"""
    x, y = mesh(cv.w, cv.h)
    u = x + y * lean + 2 * np.sin(y * 0.09)
    w = 6.0
    tab = rng(seed, 5).random((64, 64))
    col = np.floor(u / w).astype(int)
    at = y + tab[0][col % 64] * lock
    row = np.floor(at / lock).astype(int)
    s, t = np.abs((u / w) % 1 - 0.5) * 2, (at / lock) % 1
    tip = 1.05 - 0.95 * t**2.2
    tone = lambda r: 1.7 + tab[(r * 7 + 3) % 64, col % 64] * 1.5 + bias
    lev = tone(row) + (0.4 - t) * 0.5
    # 끝이 가늘어진 옆으로는 아래 뭉치가 비친다. 제 빛깔을 두면 끝이 뭉툭한 널빤지로 보인다
    lev = np.where(s > tip, tone(row + 1) + 0.2, np.where(s > tip - 0.30, np.minimum(lev - 1.1, 1.4), lev))
    paint(cv, lev, ramp, m, line)


def facets(x: np.ndarray, y: np.ndarray, cw: float, ch: float, seed: int, slope: float = 1.5, spread: float = 1.8) -> tuple[np.ndarray, np.ndarray]:
    """길쭉한 얼음 결정 면. 밝기와 모서리까지의 거리"""
    r = rng(seed)
    j = [(r.random((40, 40)) - 0.5) * 0.85 for _ in range(2)]
    ci, cj, f1, f2, dx, dy = worley(x / cw, y / ch, *j)
    tone = r.random((40, 40))[cj, ci]
    lev = 2.7 + (tone - 0.5) * spread - (dx * 1.0 + dy * 0.6) * slope
    # 결정의 왼쪽 모서리에만 빛이 맺힌다
    lit = (f2 - f1 < 0.16) & (dx < 0)
    return lev + lit * 1.5, f2 - f1


# ---------------------------------------------------------------- 타일

def snow(var: int, plain: bool = False) -> Cv:
    """아무도 밟지 않은 눈. 옅은 푸른 기가 돈다"""
    cv = Cv(T, T).rect(0, 0, T, T, STEEL[4])
    # 봉긋한 등. 푸른 빛깔로 그으면 물결로, 타일 끝을 넘겨 이으면 줄무늬로 보인다
    for x, y, ln in (((14, 3, 6), (2, 15, 8)), ((3, 12, 5), (11, 19, 7)), ((7, 4, 9), (16, 15, 5)), ((2, 8, 7), (12, 16, 9)), ((5, 5, 5), (15, 10, 7)), ((10, 11, 6), (3, 20, 5)))[var]:
        cv.rect(x + 1, y, ln - 2, 1, WHITE).px(x, y + 1, WHITE).px(x + ln - 1, y + 1, WHITE)
    if plain:
        return cv
    # 바람이 쌓아 놓은 작은 턱. 장마다 자리가 달라 줄이 서지 않는다
    dips = {0: [(5, 7, 7)], 1: [(12, 5, 8)], 2: [(4, 17, 6), (14, 8, 5)], 3: [], 4: [(13, 17, 7)], 5: []}[var]
    for x, y, ln in dips:
        cv.rect(x + 1, y, ln - 2, 1, WHITE).rect(x, y + 1, ln, 1, WHITE).rect(x + 1, y + 2, ln - 1, 1, STEEL[3]).rect(x + 3, y + 3, ln - 4, 1, STEEL[3])
    if var == 3:
        cv.dots([(17, 5), (16, 6), (18, 6), (17, 7)], WHITE).px(17, 6, BLUE[4])
    return cv


def swatch(cv: Cv, x: int, y: int, s: int, c: tuple[str, str], seed: int) -> None:
    """색을 맞춰 보느라 칠해 본 네모. 연필로 그은 칸을 조금 벗어난다"""
    r = rng(seed, 17)
    for j in range(s):
        a, b = x + 1 - int(r.integers(0, 2)), x + s - 1 + int(r.integers(-1, 3))
        cv.rect(a, y + j, b - a, 1, c[1]).rect(a + int(r.integers(1, 3)), y + j, int(r.integers(1, max(2, s - 3))), 1, c[0] if j % 3 == 2 else c[1])
    # 칸의 선은 모서리에서 엇갈려 지나친다
    cv.rect(x - 2, y - 1, s + 2, 1, SOFT).rect(x - 1, y + s, s + 3, 1, STEEL[3]).rect(x - 1, y - 2, 1, s + 2, SOFT).rect(x + s, y, 1, s + 2, STEEL[3])


def extra(var: int) -> Cv:
    cv = snow(var * 2, plain=True)
    if var == 0:
        swatch(cv, 3, 5, 6, (TEAL[1], TEAL[2]), 1)
        swatch(cv, 13, 3, 6, (ROSE[1], ROSE[2]), 2)
        swatch(cv, 8, 14, 6, (BRASS[1], BRASS[2]), 3)
        # 마르기 전에 튄 물감
        cv.dots([(18, 15), (19, 18)], BRASS[2]).px(5, 14, TEAL[2])
        return cv
    # 나란히 걷다 만 작은 발자국
    for x, y in ((3, 15), (8, 10), (12, 5), (13, 17), (18, 12)):
        cv.grid(x, y, [".b.b", "bbbb", "bnnb", ".ww."], {"b": STEEL[3], "n": NIGHT[4], "w": WHITE})
    return cv


def trod(var: int, plain: bool = False) -> Cv:
    """밟아 다진 눈길. 눈이 얇아져 밑의 종이 빛깔이 비친다. 푸른 잿빛으로 두면 얼어붙은 개울로 보인다"""
    cv = Cv(T, T).rect(0, 0, T, T, IVORY[2])
    clods = (((1, 0), (2, 0), (0, 1), (1, 1), (2, 1), (3, 1)), ((0, 0), (1, 0), (2, 0), (3, 1)), ((0, 0), (1, 0), (1, 1), (2, 1), (3, 1), (4, 1)))
    for x, y, i in strewn(26201, var, 8.0, 5, 2, 1.2):
        cv.dots([((x + a) % T, (y + b) % T) for a, b in clods[i % 3]], (STEEL[3], IVORY[3])[i % 2])
    if plain:
        return cv
    if var == 1:
        # 설피 자국
        for x, y in ((4, 4), (13, 13)):
            cv.grid(x, y, [".nnn.", "n.n.n", "nnnnn", "n.n.n", ".nnn.", ".www."], {"n": IVORY[1], "w": IVORY[3]})
    elif var == 3:
        # 덜 밟힌 눈
        cv.rect(6, 8, 4, 1, WHITE).rect(5, 9, 6, 1, STEEL[4]).rect(6, 10, 5, 1, IVORY[1])
    else:
        x, y = ((14, 6), (0, 0), (5, 15))[var]
        cv.rect(x, y, 3, 2, IVORY[1]).rect(x, y + 2, 3, 1, IVORY[3])
    return cv


def trod_edge(mask: int) -> Cv:
    """눈길의 가장자리. 양옆으로 밀어 놓은 눈이 턱을 이룬다. mask 1 위, 2 오른쪽, 4 아래, 8 왼쪽이 새 눈과 맞닿는다"""
    cv, g = trod(mask % 3, plain=True), snow(mask % 6, plain=True)
    x, y = mesh(T, T)
    wob = 4.2 + (tile_noise(5, 26301, mask) - 0.5) * 7
    near = np.full(x.shape, 99.0)
    for bit, d in ((1, y), (2, T - 1 - x), (4, T - 1 - y), (8, x)):
        if mask & bit:
            near = np.minimum(near, d)
    for bits, (cx, cy) in ((3, (15, 8)), (6, (15, 15)), (12, (8, 15)), (9, (8, 8))):
        if mask & bits == bits:
            out = (np.sign(cx - 11) * (x - cx) > 0) & (np.sign(cy - 11) * (y - cy) > 0)
            near = np.where(out, np.minimum(near, 9 - np.hypot(x - cx, y - cy)), near)
    bank = clean((near < wob).astype(float), 2) > 0
    arr = np.array(cv.im)
    arr[bank] = np.array(g.im)[bank]
    cv.im = Image.fromarray(arr, "RGBA")
    pad = np.pad(bank, 2, mode="edge")
    at = lambda dx, dy: pad[2 + dy:2 + dy + T, 2 + dx:2 + dx + T]
    # 턱의 등은 희고, 위쪽 턱의 앞면과 왼쪽 턱 밑은 그늘진다
    lay(cv, x * 0, [WHITE], bank & ~(at(0, 1) & at(1, 0) & at(-1, 0) & at(0, -1)))
    lay(cv, x * 0, [NIGHT[4]], ~bank & (at(0, -1) | at(-1, 0)))
    lay(cv, x * 0, [STEEL[3]], ~bank & at(0, -2) & ~at(0, -1))
    return cv


FIR = ["....l....", "...lls...", "...lsd...", "..lllsd..", ".dlssdd..", "..llssd..", ".lllsssd.", "ddlssdddd", ".llllsss.", "llllsssdd", ".dddtddd.", "...ttt..."]


def wall_top(var: int) -> Cv:
    """벼랑 위에 소복이 쌓인 눈. 아침 해가 아직 닿지 않아 그늘졌다"""
    cv = Cv(T, T).rect(0, 0, T, T, STEEL[2])
    for x, y, i in strewn(26402, var, 6.8, 6, 5, 1.0):
        for j, (a, b) in enumerate(((1, 3), (0, 5), (0, 5), (1, 4), (2, 2))[:5 - i % 2]):
            for k in range(b):
                cv.px((x + a + k) % T, (y + j) % T, NIGHT[4])
    # 눈만 깔면 바다에 뜬 섬으로 보인다. 눈을 인 어린 전나무가 여기가 언덕임을 알린다
    legend = {"l": STEEL[3], "s": STEEL[2], "d": NIGHT[3], "t": NIGHT[2]}
    if var == 0:
        cv.grid(3, 11, FIR, legend).grid(14, 2, FIR[:4] + FIR[5:8] + FIR[-1:], legend)
    else:
        cv.grid(10, 1, FIR, legend)
        # 바람에 봉긋해진 눈
        cv.rect(5, 17, 4, 1, STEEL[3]).rect(3, 18, 3, 1, STEEL[3]).rect(5, 20, 7, 1, NIGHT[3])
    return cv


MAPLE = [
    "......r......",
    ".....rRr.....",
    ".r...rRr...r.",
    ".rrr.rRr.rrr.",
    "..rRrrRrrRr..",
    "orrrRrRrRrrrd",
    ".orrrRRRrrrd.",
    "..orrrRrrrd..",
    "...orrRrrd...",
    "..orrrRrrrd..",
    "..oo..R..dd..",
    "......R......",
    ".....R.......",
]


def maple(cv: Cv, x: int, y: int) -> None:
    cv.grid(x, y, MAPLE, {"r": RED[2], "R": RED[0], "o": RED[3], "d": RED[1]})


def wall_column(var: int) -> tuple[Cv, Cv]:
    """푸른 얼음 벼랑 두 칸(24x48). 붓질이 발치까지 못 내려와 밑그림이 드러났다"""
    h = T * 2
    x, y = mesh(T, h)
    tone, edge, dx, dy = rock_field(T, h, 8, 16, 26501, var, (1,))
    lev = 2.5 + (tone - 0.5) * 2.0 - (dx * 1.3 + dy * 0.5) * 1.5 + ((edge < 0.17) & (dx < 0)) * 1.7
    lev += np.interp(y, [0, 8, 26, 48], [-1.0, 0.1, 0.2, -0.3])
    lev = np.where(edge < 0.06, np.minimum(lev, 0.9), lev)
    cv = Cv(T, h)
    lay(cv, clean(np.clip(np.floor(lev), 0, 4)), ICE)
    if var == 1:
        # 맑은 얼음 속의 단풍잎
        d = np.hypot((x - 11.5) / 10, (y - 19) / 11.5)
        lay(cv, np.clip(np.floor(3.6 - d * 1.8 - (x - 11.5 + y - 19) / 26), 0, 3), [BLUE[2], BLUE[3], BLUE[4], FOXF[3]], d < 1)
        lay(cv, x * 0, [FOXF[3]], (np.abs(d - 0.94) < 0.055) & (x + y < 31))
        maple(cv, 5, 13)
        cv.dots([(4, 24), (19, 15), (18, 26), (6, 12)], WHITE).dots([(5, 25), (18, 14)], FOXF[3])
    else:
        for px, py, ln in (((5, 14, 7), (17, 18, 8)), (), ((9, 15, 9), (19, 12, 5)))[var]:
            cv.line([(px, py + ln), (px + ln // 3, py)], WHITE).px(px + 2, py + ln, FOXF[3])
    # 붓질의 끝. 세로로 그은 붓 자국마다 길이가 다르고 0번 칸은 모든 번호가 같다
    r = rng(26510, var)
    ends = [33] + [int(q) for q in r.integers(29, 40, 7)]
    ends[7] = 36
    stop = np.array([ends[i // 3] + (i % 3 == 2) for i in range(T)])[None, :]
    bare = y > stop
    lay(cv, x * 0, [SHEET], bare)
    lay(cv, x * 0, [ICE[3]], ~bare & (y > stop - 2) & (x % 3 == 1))
    # 결정 면을 다 두르면 돌무더기로 보인다. 위의 얼음에서 내려온 세로 선과 빗금만 긋는다
    hatch(cv, bare & (((x + 40 - y * 0.4) // 6 + var) % 3 == 0), 3, STEEL[3], 26520 + var)
    for px, lean, y1 in ((0, 0, 46), (5 + var, -1, 43), (11 - var, 2, 46), (17 + var % 2, -2, 44)):
        pencil(cv, [(px, 30), (px + lean, y1)], SOFT, 26530 + px, 0.12, bare)
    pencil(cv, [(6, 44), (12 + var, 37)], SOFT, 26540 + var, 0.1, bare)
    # 발치의 연필 선과 거기에 쓸려 온 눈
    foot = [45] + [int(q) for q in r.integers(43, 46, 5)] + [45]
    bot = np.round(np.interp(np.arange(T), np.linspace(0, T, 7), foot)).astype(int)
    for i in range(T):
        b = int(bot[i])
        cv.px(i, b, LEAD).rect(i, b + 1, 1, h - b - 1, STEEL[4])
    # 위에서 넘어온 눈과 고드름
    lip = np.interp(np.arange(T), np.linspace(0, T, 7), [6] + [int(q) for q in r.integers(4, 8, 5)] + [6])
    for i in range(T):
        n = round(float(lip[i]))
        cv.rect(i, 0, 1, 2, STEEL[3]).rect(i, 2, 1, n - 2, STEEL[4]).px(i, 2, WHITE).px(i, 3, WHITE).px(i, n, BLUE[4]).px(i, n + 1, BLUE[1])
    for px, ln, w in (((2, 9, 1), (8, 6, 1), (13, 11, 1.4), (20, 7, 1)), ((2, 9, 1), (21, 5, 1)), ((2, 9, 1), (7, 12, 1.4), (12, 5, 1), (17, 8, 1)))[var]:
        icicle(cv, px, float(lip[px]), ln, w, None)
        cv.px(px + 2, round(float(lip[px])) + 1, BLUE[1])
    up_, dn_ = Cv(T, T), Cv(T, T)
    up_.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    dn_.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return up_, dn_


def tiles() -> dict[str, Cv]:
    out = {f"floor{i}": snow(i) for i in range(6)} | {f"extra{i}": extra(i) for i in range(2)} | {f"top{i}": wall_top(i) for i in range(2)}
    out |= {f"path{i}": trod(i) for i in range(4)} | {f"edge{i}": trod_edge(i) for i in range(1, 16)}
    for i in range(3):
        out[f"face{i}"], out[f"base{i}"] = wall_column(i)
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 소품

def snowbed(cv: Cv, cx: float, foot: float, rx: float, tall: float, seed: int) -> None:
    """소품 발치에 쌓인 눈"""
    x, y = mesh(cv.w, cv.h)
    n = fbm(x, y, 5, 3, seed, 2) - 0.5
    d = np.hypot((x - cx) / rx, (y - foot + tall * 0.5) / (tall * 0.56)) + n * 0.35
    lev = 2.6 - (y - foot + tall * 0.5) / tall * 2.2 - (x - cx) / rx * 0.6 + n
    paint(cv, lev, SNOW, (d < 1) & (y <= foot), NIGHT[2])


def scarf(cv: Cv, pts: Sequence[Pt], half: float, step: float = 3.0, line: str = INK, cols: Sequence[str] = (RED[1], RED[2], IVORY[2], IVORY[3])) -> None:
    """줄무늬 목도리"""
    one = like(cv)
    at = 0.0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        ln = math.hypot(x1 - x0, y1 - y0)
        ux, uy = (x1 - x0) / ln, (y1 - y0) / ln
        for k in range(round(ln * 2) + 1):
            for q in range(-round(half * 2), round(half * 2) + 1):
                stripe = int((at + k / 2) / step) % 2
                px, py = round(x0 + ux * k / 2 - uy * q / 2), round(y0 + uy * k / 2 + ux * q / 2)
                one.px(px, py, cols[stripe * 2 + (q < half * 0.6)])
        at += ln
    over(cv, one, line)


def pail(cv: Cv, pts: Sequence[Pt], seed: int, line: str = INK) -> None:
    """양철 양동이. pts는 왼쪽 위부터 시계 방향의 네 귀"""
    one = like(cv)
    one.poly([(round(a), round(b)) for a, b in pts], WHITE)
    x, _ = mesh(cv.w, cv.h)
    m = alpha(one)
    lo, hi = np.nonzero(m.any(0))[0][[0, -1]]
    paint(cv, 4.2 - (x - lo) / (hi - lo) * 3.6, TIN, m, line)


def snowman() -> Cv:
    """양동이를 쓴 눈사람. 한쪽 팔은 아직 연필 선이다"""
    cv = Cv(40, 44)
    body = Cv(34, 44)
    whole, cv = cv, body
    ball(cv, 16.5, 32.5, 12.5, 9.8, SNOW, 26601, 0.8, 0.3)
    ball(cv, 16, 17.5, 9.6, 8.2, SNOW, 26602, 0.9, 0.3)
    scarf(cv, [(7.5, 23), (13, 25.4), (20, 25.4), (25, 23)], 1.6)
    scarf(cv, [(21, 26), (22.5, 30), (22, 35)], 1.8)
    cv.dots([(20, 37), (22, 37), (24, 36)], RED[2])
    # 얼굴
    cv.rect(11, 13, 2, 3, INK).rect(19, 13, 2, 3, INK).px(11, 13, WHITE).px(19, 13, WHITE)
    cv.dots([(10, 20), (11, 21), (12, 22), (14, 22), (16, 22), (18, 22), (19, 21), (20, 20)], INK)
    cv.rect(8, 19, 2, 1, ROSE[2]).rect(21, 19, 2, 1, ROSE[2])
    one = like(cv)
    one.poly([(15, 17), (15, 20), (7, 19)], FIRE[2]).line([(15, 17), (8, 19)], FIRE[3])
    over(cv, one)
    # 단추. 마지막 하나는 색만 맞춰 보았다
    cv.rect(14, 29, 2, 2, INK).rect(14, 33, 2, 2, INK)
    pail(cv, [(9, 2), (21, 1), (24, 9), (8, 11)], 26604)
    one = like(cv)
    one.line([(6, 11), (25, 9)], STEEL[3], 2)
    over(cv, one)
    cv.line([(7, 11), (18, 10)], STEEL[4])
    cap(cv, 10, 20, 2, 26605, 1.2, INK)
    # 왼팔은 진짜 나뭇가지에 벙어리장갑
    arm = like(whole)
    arm.line([(11, 29), (4, 22)], DIRT[2], 2)
    one = like(whole)
    one.oval(1, 15, 6, 7, BRASS[2]).rect(2, 16, 2, 2, BRASS[3]).rect(6, 18, 2, 2, BRASS[1]).rect(2, 21, 5, 2, IVORY[3])
    over(arm, one)
    whole.paste(arm, 0, 0)
    over(whole, like(whole).paste(cv, 4, 0))
    ink(whole)
    # 연필로만 그은 오른팔. 외곽선을 두르면 밑그림으로 보이지 않는다
    for a, b in (((32, 29), (37, 20)), ((33, 30), (38, 21)), ((36, 22), (33, 19)), ((37, 21), (38, 17)), ((37, 21), (35, 17))):
        whole.line([a, b], LEAD)
    return whole


def cloth(cv: Cv, x0: int, y0: int, w: int, h: int, c: Sequence[str], seed: int) -> None:
    """보자기로 싼 짐"""
    x, y = mesh(cv.w, cv.h)
    nx, ny = (x - x0 - w / 2 + 0.5) / (w / 2), (y - y0 - h / 2 + 0.5) / (h / 2)
    d = np.abs(nx) ** 3.2 + np.abs(ny) ** 3.2
    n = fbm(x, y, 4, 4, seed, 2) - 0.5
    crease = np.abs(np.abs(nx) - (ny + 1) * 0.55) < 0.09
    paint(cv, 2.2 - nx * 0.9 - ny * 0.8 + n * 1.2 - crease * 1.0, c, d < 1)
    one = like(cv)
    mx = round(x0 + w / 2)
    one.poly([(mx, y0 + 1), (mx - 6, y0 - 3), (mx - 5, y0 + 2)], c[2]).poly([(mx, y0 + 1), (mx + 5, y0 - 3), (mx + 5, y0 + 2)], c[1]).rect(mx - 1, y0 - 1, 3, 3, c[3])
    over(cv, one)


def sled() -> Cv:
    """짐을 실은 썰매. 스물여섯 해 전에 부치려던 겨울 선물이다"""
    cv = Cv(56, 36)
    # 짐
    one = like(cv)
    one.rect(29, 8, 17, 15, TEAL[1]).rect(29, 8, 17, 2, TEAL[3]).rect(29, 10, 4, 13, TEAL[2]).rect(43, 10, 3, 13, TEAL[0])
    one.rect(36, 8, 3, 15, BRASS[2]).rect(36, 8, 1, 15, BRASS[3]).rect(29, 15, 17, 2, BRASS[1])
    over(cv, one)
    one = like(cv)
    one.oval(32, 3, 6, 5, BRASS[2]).oval(38, 3, 6, 5, BRASS[1]).rect(33, 5, 3, 1, DIRT[0]).rect(40, 5, 2, 1, DIRT[0]).rect(37, 6, 2, 2, BRASS[3])
    over(cv, one)
    cloth(cv, 12, 9, 18, 15, [RED[0], RED[1], RED[2], RED[3]], 26610)
    # 돌돌 만 담요
    ball(cv, 48, 20, 4.5, 4.5, [PURPLE[1], PURPLE[2], PURPLE[3], PURPLE[4]], 26611, 0.3, 0.2)
    cv.dots([(47, 19), (48, 18), (49, 19), (49, 21), (47, 21)], PURPLE[1])
    puffs(cv, [(15.5, 11.5, 3.6, 2.2), (47.5, 16, 4.0, 2.0)], 26612, INK)
    # 널과 기둥, 날
    one = like(cv)
    one.rect(10, 24, 42, 3, DIRT[3]).rect(10, 24, 42, 1, DIRT[5]).rect(10, 26, 42, 1, DIRT[1])
    over(cv, one)
    for px in (17, 31, 45):
        one = like(cv)
        one.rect(px, 27, 3, 5, DIRT[2]).rect(px, 27, 1, 5, DIRT[4])
        over(cv, one)
    one = like(cv)
    tube(one, smooth([(8, 17, 1.4), (4, 18, 1.5), (3, 24, 1.6), (8, 31, 1.7), (18, 32.4, 1.7), (52, 32.4, 1.7)], 6), [LACQ[0], LACQ[1], LACQ[3], LACQ[4]], 26614, 0.2)
    over(cv, one)
    cv.line([(18, 31), (50, 31)], LACQ[4])
    braid(cv, [(6, 19), (12, 22), (14, 25)], 0.8, twist=3)
    for px in (22, 37):
        # 짐을 묶은 끈
        cv.rect(px, 23, 2, 5, PAPER[2]).px(px + 1, 27, PAPER[0])
    return ink(cv)


def icehole() -> Cv:
    """얼음 구멍. 낚싯대를 걸쳐 놓고 자리를 비운 사이 물고기가 내다본다"""
    cv = Cv(50, 42)
    x, y = mesh(cv.w, cv.h)
    # 둘레에 퍼낸 눈과 두꺼운 얼음의 단면
    n = fbm(x, y, 5, 3, 26620, 2) - 0.5
    d = np.hypot((x - 28) / 20.5, (y - 31.5) / 8.8)
    paint(cv, 2.9 - (y - 31) / 9 * 1.2 - (x - 28) / 21 * 0.6 + n * 1.2, SNOW, d + n * 0.18 < 1, NIGHT[2])
    hole = np.hypot((x - 28) / 14.5, (y - 31) / 5.6)
    lay(cv, x * 0, [NIGHT[2]], hole < 1.10)
    lay(cv, np.clip(np.floor((31 - y) / 2.2 + 1.4), 0, 3), [BLUE[4], BLUE[3], BLUE[2], BLUE[1]], hole < 1)
    water = np.hypot((x - 28) / 13.6, (y - 33) / 4.6)
    lay(cv, np.clip(np.floor(fbm(x, y, 5, 1.4, 26621, 2) * 3), 0, 2), [NIGHT[1], BLUE[1], BLUE[2]], (water < 1) & (hole < 1))
    cv.rect(19, 33, 4, 1, BLUE[4]).rect(33, 35, 4, 1, BLUE[4])
    # 물고기
    one = like(cv)
    one.grid(28, 21, [
        "....dd.......",
        "...dtdd......",
        "..dttttdd....",
        ".tttttttdd...",
        "twwwttwwwtd..",
        "tkkwttkkwtdd.",
        "tkkwttkkwtdtd",
        "tttttttttdddt",
        ".iimmmmiitd..",
        ".iimrrmiitd..",
        "..iimmiittd..",
        "..iiiiiittd..",
    ], {"d": TEAL[1], "t": TEAL[2], "w": WHITE, "k": INK, "i": IVORY[3], "m": RED[0], "r": ROSE[2]})
    over(cv, one)
    cv.rect(27, 33, 13, 1, BLUE[4]).rect(29, 34, 9, 1, BLUE[2])
    # 접는 의자. 줄무늬 천
    one = like(cv)
    one.line([(3, 38), (14, 24)], DIRT[2], 2).line([(14, 38), (3, 24)], DIRT[3], 2)
    over(cv, one)
    one = like(cv)
    one.poly([(2, 21), (14, 21), (15, 25), (1, 25)], BLUE[2])
    for px in (4, 9, 14):
        one.rect(px - 1, 21, 2, 4, IVORY[3])
    over(cv, one)
    # 낚싯대와 찌
    one = like(cv)
    one.line([(8, 20), (22, 6)], DIRT[2], 2).line([(22, 6), (27, 3)], DIRT[4])
    one.oval(9, 14, 5, 5, STEEL[2]).px(11, 16, STEEL[4])
    over(cv, one)
    ink(cv)
    cv.line([(27, 4), (25, 27)], SOFT)
    cv.rect(24, 27, 3, 2, RED[2]).rect(24, 29, 3, 2, WHITE).px(24, 27, RED[3])
    for px, py in ((23, 27), (23, 28), (23, 29), (23, 30), (27, 27), (27, 28), (27, 29), (27, 30), (24, 26), (26, 26), (24, 31), (25, 31), (26, 31)):
        cv.px(px, py, INK)
    return cv


def tin(cv: Cv, x0: int, foot: int, w: int, h: int, c: Sequence[str], seed: int) -> None:
    """뚜껑도 안 딴 물감통. 띠와 뚜껑의 점이 속의 빛깔을 알린다"""
    x, y = mesh(cv.w, cv.h)
    cx, hw = x0 + (w - 1) / 2, w / 2
    s = (x - cx) / hw
    bow = np.sqrt(np.clip(1 - s**2, 0, 1)) * 2
    top = foot - h
    m = (np.abs(s) <= 1) & (y >= top) & (y <= foot - 2 + bow)
    lev = 3.6 - s * 1.9 + (np.abs(s + 0.45) < 0.12) * 1.2
    paint(cv, lev, TIN, m)
    band = m & (y >= top + 5 + bow * 0.6) & (y <= foot - 4 + bow)
    lay(cv, np.clip(np.floor(1.9 - s * 1.2), 0, 2), list(c), band)
    # 띠에 그려 둔 물결 무늬
    for px in range(x0 + 2, x0 + w - 2):
        cv.px(px, top + 9 + (px // 2) % 2 + round(float(bow[0, px]) * 0.4), IVORY[3])
    one = like(cv)
    one.oval(x0 - 1, top - 2, w + 2, 6, TIN[1]).oval(x0 - 1, top - 3, w + 2, 6, TIN[3]).oval(x0 + 1, top - 2, w - 2, 4, TIN[2])
    one.oval(round(cx) - 3, top - 2, 7, 3, c[2]).rect(round(cx) - 2, top - 2, 2, 1, WHITE)
    over(cv, one)


def buckets() -> Cv:
    """뚜껑도 안 딴 물감통들과 한 번도 안 쓴 붓"""
    cv = Cv(48, 36)
    snowbed(cv, 24, 34, 22, 8, 26630)
    tin(cv, 7, 24, 14, 14, (HEAL[0], HEAL[1], HEAL[2]), 1)
    tin(cv, 23, 23, 14, 14, (PURPLE[1], PURPLE[2], PURPLE[3]), 2)
    tin(cv, 2, 33, 14, 14, (RED[1], RED[2], RED[3]), 3)
    tin(cv, 17, 34, 14, 14, (BRASS[1], BRASS[2], BRASS[3]), 4)
    tin(cv, 32, 33, 14, 14, (BLUE[1], BLUE[2], BLUE[3]), 5)
    # 넓적붓. 털이 새하얗다
    one = like(cv)
    one.line([(24, 10), (36, 4)], DIRT[3], 3).line([(24, 9), (36, 3)], DIRT[5]).poly([(15, 11), (22, 7), (25, 12), (18, 16)], STEEL[2]).line([(16, 11), (22, 8)], STEEL[4])
    one.poly([(9, 14), (15, 11), (18, 16), (12, 19)], IVORY[3]).line([(12, 19), (18, 16)], IVORY[1]).line([(11, 16), (16, 13)], IVORY[2])
    over(cv, one)
    return ink(cv)


def lamp(k: int) -> Cv:
    """눈덩이를 쌓아 만든 등. 속에 초를 켰다"""
    cv = Cv(28, 34)
    x, y = mesh(cv.w, cv.h)
    warm = [BLUE[4], STEEL[4], GLOW, WHITE]
    puffs(cv, [(5.5, 27, 5, 4.6), (22.5, 27, 5, 4.6), (7.5, 19, 4.6, 4.3), (20.5, 19, 4.6, 4.3), (10.4, 11.5, 4.3, 4.0), (17.8, 11.5, 4.3, 4.0), (14, 5.6, 3.8, 3.6)], 26640, INK)
    # 불빛이 드나드는 틈
    d = np.hypot((x - 14) / 6.6, (y - 23.5) / 9.0)
    n = fbm(x, y, 4, 4, 26641 + k, 2) - 0.5
    lay(cv, x * 0, [LACQ[1]], (d < 1.12) & (y < 32))
    lay(cv, clean(np.clip(np.floor(3.6 - np.hypot((x - 14) / 5.0, (y - 21) / 7.4) * (2.0 if k else 2.7) + n * 0.8), 0, 3), 2), [LACQ[2], LACQ[3], FOX[2], FIRE[3]], (d < 1) & (y < 31))
    # 초와 불꽃
    one = like(cv)
    one.rect(12, 25, 5, 6, IVORY[3]).rect(15, 25, 2, 6, PAPER[1]).px(12, 27, WHITE)
    over(cv, one, LACQ[2])
    cv.grid(12, 17 - k, ["..o..", ".oy..", ".oyo.", "oywyo", "oywyo", ".owo.", "..k.."] if k else ["..o..", "..yo.", ".oyo.", "oywyo", "oywyo", ".owo.", "..k.."], {"o": FIRE[3], "y": FIRE[4], "w": WHITE, "k": INK})
    # 불빛이 닿은 안쪽 눈
    lit = (d < (1.42 if k else 1.30)) & (d >= 1.12) & alpha(cv)
    px = np.array(cv.im)[:, :, :3]
    pale = (px == np.array([220, 232, 236])).all(2) | (px == 255).all(2)
    dim = (px == np.array([144, 180, 232])).all(2)
    lay(cv, x * 0, [GLOW], lit & pale)
    lay(cv, x * 0, [FOX[3]], lit & dim)
    snow_ = like(cv)
    snowbed(snow_, 14, 32, 13, 4, 26645)
    over(cv, snow_, INK)
    return ink(cv)


def kettle(cv: Cv, cx: int, foot: int) -> None:
    """법랑 주전자. 주둥이가 왼쪽이다"""
    one = like(cv)
    tube(one, [(cx - 6, foot - 4, 1.8), (cx - 10, foot - 8, 1.2), (cx - 12, foot - 9, 1.0)], [TEAL[0], TEAL[1], TEAL[2], TEAL[3]], 26651, 0.2)
    over(cv, one)
    ball(cv, cx, foot - 4.6, 7.6, 5.2, [TEAL[0], TEAL[1], TEAL[2], TEAL[3]], 26652, 0.2, 0.2)
    cv.rect(cx - 4, foot - 8, 3, 1, WHITE).rect(cx - 5, foot - 7, 1, 2, WHITE)
    one = like(cv)
    one.rect(cx - 3, foot - 11, 7, 2, TEAL[2]).rect(cx - 3, foot - 11, 4, 1, TEAL[3]).rect(cx - 1, foot - 13, 3, 2, BRASS[2])
    over(cv, one)
    one = like(cv)
    one.line([(cx + 5, foot - 8), (cx + 10, foot - 8), (cx + 9, foot - 3), (cx + 6, foot - 2)], HAIR[2], 2)
    over(cv, one)


def stove(k: int) -> Cv:
    """주전자를 올린 무쇠 난로. 눈밭에서 여기만 따뜻하다"""
    cv = Cv(38, 52)
    x, y = mesh(cv.w, cv.h)
    # 녹아서 드러난 젖은 자리
    d = np.hypot((x - 19) / 17, (y - 47) / 3.6)
    paint(cv, 2 - d * 1.2, [NIGHT[4], BLUE[4], STEEL[4]], (d < 1) & (y < 51), NIGHT[2])
    for px in (9, 26):
        one = like(cv)
        one.poly([(px, 41), (px + 3, 41), (px + 4, 48), (px - 1, 48)], IRON[2]).rect(px, 41, 1, 6, IRON[4])
        over(cv, one)
    # 배가 부른 몸통
    prof = np.interp(y, [21, 24, 30, 36, 41, 43], [9, 11.5, 13.5, 13, 10.5, 10])
    s = (x - 19) / prof
    m = (np.abs(s) <= 1) & (y >= 21) & (y <= 43)
    lev = 3.0 - s * 2.0 - np.abs(s) ** 4 * 1.2 + (fbm(x, y, 3, 3, 26660, 2) - 0.5) * 0.8 + (np.abs(s + 0.55) < 0.09) * 1.5 - (np.abs(y - 25) < 0.6) * 1.2
    paint(cv, lev, IRON, m)
    for yy, hw in ((20, 12), (42, 12)):
        one = like(cv)
        one.rect(19 - hw, yy, hw * 2 + 1, 3, IRON[3]).rect(19 - hw, yy, hw * 2 - 3, 1, IRON[5]).rect(19 - hw, yy + 2, hw * 2 + 1, 1, IRON[1])
        over(cv, one)
    # 아궁이 문. 쇠살 사이로 불이 보인다
    one = like(cv)
    one.rect(11, 27, 17, 12, IRON[2]).rect(11, 27, 17, 1, IRON[5]).rect(11, 27, 1, 12, IRON[4])
    over(cv, one)
    fire = np.hypot((x - 19) / 8, (y - 36.5) / 8.5) + (fbm(x, y + k * 7, 2.6, 3.2, 26661 + k, 2) - 0.5) * 0.7
    lay(cv, clean(np.clip(np.floor(4.6 - fire * 3.6), 0, 4)), [LACQ[2], FIRE[1], FIRE[2], FIRE[3], FIRE[4]], (x >= 13) & (x <= 25) & (y >= 29) & (y <= 36))
    for px in (16, 19, 22):
        cv.rect(px, 29, 1, 8, IRON[1])
    cv.rect(26, 32, 2, 3, BRASS[2]).px(26, 32, BRASS[3])
    # 달아오른 배
    for px, py in ((8, 33), (8, 34), (9, 36), (29, 35), (29, 36)):
        cv.px(px, py, LACQ[3])
    kettle(cv, 20, 19)
    ink(cv)
    # 김. 외곽선 없이 푸른 테만 두른다
    steam = like(cv)
    for i, (px, py, r) in enumerate(((7, 7, 2.6), (4.5, 4.5, 1.9), (10, 4, 2.4)) if k == 0 else ((6, 8, 2.0), (8, 4.6, 2.9), (4, 3.6, 1.6))):
        ball(steam, px, py, r + 0.4, r, [BLUE[4], STEEL[4], WHITE, WHITE], 26670 + i, 0.6, 0.1, None)
    steam.outline(NIGHT[4])
    under = like(cv)
    under.paste(steam, 0, 0)
    return under.paste(cv, 0, 0)


def clock(cv: Cv, cx: float, cy: float, r: float) -> None:
    """꽁꽁 얼어 멎은 자명종. 숫자 자리에는 금만 있다"""
    for s in (-1, 1):
        one = like(cv)
        tube(one, [(cx + s * r * 0.55, cy + r * 0.7, 1.6), (cx + s * r * 0.85, cy + r * 1.18, 2.0)], [BRASS[0], BRASS[1], BRASS[2], BRASS[3]], 1, 0.1)
        over(cv, one)
        ball(cv, cx + s * r * 0.62, cy - r * 0.98, r * 0.46, r * 0.36, [BRASS[0], BRASS[1], BRASS[2], BRASS[3]], 26700 + s, 0.5, 0.2)
    one = like(cv)
    one.rect(round(cx) - 1, round(cy - r * 1.42), 3, round(r * 0.5), STEEL[2]).rect(round(cx) - 2, round(cy - r * 1.5), 5, 3, STEEL[3])
    over(cv, one)
    ball(cv, cx, cy, r, r, [RED[0], RED[1], RED[2], RED[3]], 26703, 0.2, 0.2)
    ball(cv, cx, cy, r * 0.78, r * 0.78, [IVORY[2], IVORY[3], WHITE], 26704, 0.7, 0.1, RED[0])
    for k in range(12):
        a = k * math.pi / 6
        cv.px(round(cx + math.sin(a) * r * 0.62), round(cy - math.cos(a) * r * 0.62), INK if k % 3 == 0 else STEEL[2])
    cv.line([(round(cx), round(cy)), (round(cx - r * 0.30), round(cy - r * 0.28))], INK, 2).line([(round(cx), round(cy)), (round(cx + r * 0.12), round(cy - r * 0.52))], INK)
    cv.px(round(cx), round(cy), RED[2])


def teeter(cv: Cv, cx: float, foot: float, s: float = 1.0) -> None:
    """위가 더 무거운 눈 더미. 기우뚱한 쪽을 나무로 받쳐 놓았다. 위로 갈수록 작아지게 쌓으면 크림으로 보인다"""
    x, y = mesh(cv.w, cv.h)
    puffs(cv, [(cx - 2, foot - 2 * s, 21 * s, 6 * s)], 26820)
    for a, b in (((30, 6), (19, -13)), ((37, 11), (26, -13))):
        one = like(cv)
        tube(one, [(cx + a[0] * s, foot + a[1] * s, 1.8), (cx + b[0] * s, foot + b[1] * s, 1.6)], [DIRT[0], DIRT[2], DIRT[4], DIRT[5]], 26830, 0.5)
        over(cv, one)
    # 넓적하게 튀어나온 처마 눈. 아랫면이 푸르게 그늘진다
    n = fbm(x, y, 7, 5, 26821, 2) - 0.5
    u, v = (x - cx) / s, (y - foot) / s
    crown = np.interp(u, [-15, -11, -2, 10, 24, 33, 38], [-12, -18, -23, -24, -21, -15, -9])
    under = np.interp(u, [-15, -9, 4, 12, 26, 38], [-9, -5, -6, -10, -12, -8])
    m = (v >= crown + n * 3) & (v <= under + n * 3) & (u > -15) & (u < 38)
    paint(cv, 3.9 - (v - crown) / np.maximum(under - crown, 1) * 3.0 - np.clip((u - 26) / 14, 0, 1) * 0.8 + n * 1.0, SNOW, m, NIGHT[2])
    # 금이 가고 부스러기가 떨어진다
    p = lambda a, b: (round(cx + a * s), round(foot + b * s))
    cv.line([p(6, -23), p(9, -18), p(7, -15), p(11, -11)], NIGHT[3]).line([p(9, -18), p(13, -16)], NIGHT[4])
    one = like(cv)
    one.poly([p(12, -9), p(34, -12), p(35, -9), p(13, -6)], DIRT[4]).line([p(13, -6), p(35, -9)], DIRT[1]).px(*p(15, -8), INK).px(*p(32, -11), INK)
    over(cv, one)
    puffs(cv, [(*p(41, -4), 2.0, 1.8), (*p(43, 5), 1.7, 1.5)], 26825)


def seat() -> Cv:
    """매머드가 자던 얼음 굴. 왕이 가운데 아래를 가리므로 시계와 고깔, 위태로운 눈 더미는 높은 데에 둔다"""
    w, h = SEAT[0], 154
    cv = Cv(w, h)
    x, y = mesh(w, h)
    n = fbm(x, y, 9, 9, 26800, 3) - 0.5
    # 얼음 산의 몸. 위는 봉우리 둘, 가운데가 굴이다
    crest = np.interp(x, [0, 4, 14, 24, 40, 56, 80, 104, 122, 138, 150, 159], [150, 110, 78, 62, 46, 33, 28, 34, 46, 64, 92, 150]) + (fbm(x, x * 0, 8, 1, 26801, 2) - 0.5) * 5
    lev, edge = facets(x + n * 5, y, 17, 30, 26802)
    lev = lev - np.clip((x - 96) / 90, 0, 1) * 1.0 + 0.2
    lev = np.where(edge < 0.035, np.minimum(lev, 1), lev)
    body = (y >= crest) & (y <= 146) & (x > 2) & (x < 157)
    paint(cv, lev, ICE, body)
    # 굴. 속으로 갈수록 어둡고 겹겹의 얼음 턱이 빛을 받는다
    mx, my, rx, ry = 80, 104, 57, 60
    d = np.hypot((x - mx) / rx, (y - my) / ry) + n * 0.10
    lay(cv, x * 0, [INK], (d < 1.03) & (y < 128))
    lv = np.full(x.shape, 0.0)
    for k in range(4):
        s = 1 - k * 0.2
        dd = np.hypot((x - mx) / (rx * s), (y - my - k * 3) / (ry * s)) + n * 0.16
        lip = np.clip((dd - 0.86) * 7, 0, 1) * np.clip(1.1 - (y - 50) / 70, 0.2, 1)
        lv = np.where(dd < 1, (3.2, 2.3, 1.4, 0.4)[k] + lip * 1.6, lv)
    paint(cv, lv, DEEP, (d < 1) & (y < 128), None)
    # 굴 속에 매달린 수정 같은 얼음과 반짝임
    for px, py in ((58, 70), (101, 66), (92, 82), (66, 84), (79, 60)):
        cv.px(px, py, WHITE).dots([(px - 1, py), (px + 1, py), (px, py - 1), (px, py + 1)], BLUE[4])
    # 얼음 침상
    top_, low = 101, 131
    bed = (y >= top_) & (y <= low) & (np.abs(x - 80) < np.minimum(62 + (y - top_) * 0.55, 74.5))
    sheen = fbm(x + y * 1.4, y, 15, 9, 26803, 2)
    paint(cv, 2.5 + (sheen > 0.58) * 1.0 + (sheen > 0.68) * 1.0, [BLUE[3], BLUE[3], BLUE[4], FOXF[3], WHITE], bed)
    # 움푹 남은 몸 자국: 등, 머리, 다리 넷, 말린 코
    dent = np.zeros((h, w), bool)
    for a, b, ra, rb in ((90, 111, 30, 7.6), (54, 111, 12, 7.8)):
        dent |= np.hypot((x - a) / ra, (y - b) / rb) < 1
    trunk_ = like(cv)
    tube(trunk_, smooth([(46, 114, 4.2), (36, 119, 3.2), (26, 118, 2.6), (22, 112, 2.0), (28, 109, 1.5)], 6), [INK, INK], 1, 0)
    for a, b, ln in ((72, -5, 9), (82, 1, 10), (101, -4, 9), (111, 2, 10)):
        tube(trunk_, [(a, 114, 4.6), (a + b, 114 + ln, 3.4)], [INK, INK], 1, 0)
    dent |= alpha(trunk_)
    dent &= bed
    lay(cv, clean(np.clip(np.floor(1.0 + (y - 113) / 8 + n * 1.5), 0, 1), 2), [BLUE[1], BLUE[2]], dent)
    up_, dn_ = np.roll(dent, 1, 0), np.roll(dent, -1, 0)
    lay(cv, x * 0, [NIGHT[1]], dent & ~up_)
    lay(cv, x * 0, [WHITE], bed & ~dent & up_)
    lay(cv, x * 0, [FOXF[3]], bed & ~dent & dn_)
    # 침상의 앞면. 붓질이 모자라 아래쪽은 밑그림이다
    front = (y > low) & (y <= 150) & (np.abs(x - 80) < 74.5)
    fl, fe = facets(x, y, 13, 26, 26805)
    paint(cv, np.where(fe < 0.05, 0.5, fl + 0.4), ICE, front)
    stroke = 141 + np.floor(vnoise(np.floor(x / 4) * 0.71, x * 0, rng(26806).random((8, 64))) * 10) - 4
    bare = front & (y > stroke)
    lay(cv, x * 0, [SHEET], bare)
    hatch(cv, bare & (np.floor(x / 9) % 3 == 0), 3, STEEL[3], 26807)
    for i, px in enumerate(range(30, 152, 13)):
        pencil(cv, [(px, 134), (px + (i % 3 - 1) * 4, 149)], LEAD if i % 2 else SOFT, 26808 + i, 0.1, bare)
    pencil(cv, [(10, 148), (150, 148)], SOFT, 26809, 0.3, bare)
    lay(cv, x * 0, [WHITE], front & (y < low + 2))
    # 굴 천장의 고드름
    for px, ln, wd in ((30, 15, 2.2), (38, 24, 2.8), (47, 13, 2.0), (55, 30, 3.0), (64, 16, 2.2), (72, 22, 2.4), (88, 18, 2.2), (96, 27, 2.8), (104, 14, 2.0), (112, 25, 2.8), (121, 16, 2.2), (129, 13, 2.0)):
        py = my - ry * math.sqrt(max(0.0, 1 - ((px - mx) / rx) ** 2)) - 1
        icicle(cv, px, py, ln, wd, BLUE[0])
    # 산등에 쌓인 눈
    cap(cv, 6, 34, 6, 26810, 5)
    cap(cv, 26, 134, 7, 26811, 6)
    cap(cv, 124, 154, 6, 26812, 5)
    # 위태로운 눈 더미와 받쳐 놓은 나무
    teeter(cv, 84, 32)
    # 얼음 턱에 놓인 자명종
    ball(cv, 26, 73, 19, 7, ICE[1:], 26840, 0.6, 1.2)
    clock(cv, 26, 48, 15)
    puffs(cv, [(16, 67, 6, 3.4), (36, 67.5, 6.4, 3.2)], 26841)
    for px, ln, wd in ((12, 10, 1.6), (17, 14, 2.0), (35, 13, 2.0), (40, 8, 1.6)):
        icicle(cv, px, 48 + math.sqrt(max(0, 225 - (px - 26) ** 2)) - 1, ln, wd)
    # 얼음 못에 건 수면 고깔
    one = like(cv)
    tube(one, smooth([(126, 50, 3.4), (133, 58, 6.4), (138, 72, 8.2)], 6), [BLUE[1], BLUE[2], BLUE[3], BLUE[4]], 26850, 0.3)
    over(cv, one)
    for px, py in ((130, 55), (134, 64), (139, 62), (133, 72), (140, 71)):
        cv.rect(px, py, 2, 2, IVORY[3])
    one = like(cv)
    one.poly([(127, 72), (148, 70), (149, 77), (128, 79)], IVORY[3]).line([(128, 78), (149, 76)], IVORY[1], 2)
    over(cv, one)
    ball(cv, 124, 47, 4, 4, [IVORY[1], IVORY[2], IVORY[3], WHITE], 26851, 0.5, 0.6)
    # 걷어찬 털 이불. 침상에서 흘러내렸다
    q = like(cv)
    # 침상 위에서는 비스듬히 눕고 모서리(low)에서 꺾여 앞으로 늘어진다
    left = np.where(y < low, 126 - (y - top_) * 0.42, 113 - (y - low) * 0.1)
    hem = 142 + 2.4 * np.sin(x * 0.42)
    crown = 98 + 1.6 * np.sin(x * 0.30 + 1)
    m = (x > left) & (x < 156) & (y >= crown) & (y <= hem)
    pleat = np.where(y < low, np.sin((x + y * 0.42) * 0.36), np.sin(x * 0.42))
    lev = np.where(y < low, 2.5 + pleat * 0.55, 1.6 + pleat * 0.9) - np.clip((x - 146) / 12, 0, 1) * 0.7 - (np.abs(y - low - 1) < 1) * 0.6
    paint(q, lev, [RED[0], RED[1], RED[2], RED[3]], m, None)
    u = np.where(y < low, x + y * 0.42, x + low * 0.42)
    lay(q, (pleat > 0).astype(float), [BRASS[1], BRASS[2]], m & ((np.round(u) % 11 < 1) | (np.round(y) % 9 == 6)))
    # 걷어찬 귀퉁이가 뒤집혀 복슬복슬한 안감이 보인다
    n2 = fbm(x, y, 2.4, 2.4, 26860, 2)
    turn = m & (x + (y - 98) * 1.05 < 143)
    lay(q, clean(np.clip(np.floor(2.6 - (y - 98) / 16 + (n2 - 0.5) * 3), 0, 3)), [IVORY[1], IVORY[2], IVORY[3], WHITE], turn)
    lay(q, x * 0, [RED[0]], turn & (x + (y - 98) * 1.05 > 141.4))
    over(cv, q)
    # 단에 두른 털
    trim = m & ~turn & ((y > hem - 4 + (n2 - 0.5) * 3) | ((x < left + 3.4 + (n2 - 0.5) * 3) & (y > 114)))
    lay(cv, clean(np.clip(np.floor(1.6 + (n2 - 0.3) * 3), 0, 3)), [IVORY[1], IVORY[2], IVORY[3], WHITE], trim)
    # 발치의 눈
    puffs(cv, [(10, 146, 9, 5.5), (24, 148, 10, 4.2), (150, 147, 8, 4.6)], 26870)
    # 눈 더미 위의 빈 줄을 잘라 낸다
    return Cv(*SEAT).paste(ink(cv), 0, SEAT[1] - h)


def props() -> dict[str, Cv]:
    out = {"snowman": snowman(), "sled": sled(), "icehole": icehole(), "buckets": buckets(), "lamp0": lamp(0), "lamp1": lamp(1), "stove0": stove(0), "stove1": stove(1), "seat": seat()}
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 전투 배경

FIELD = 102  # 눈밭이 시작되는 줄


def sky(cv: Cv) -> None:
    """해 뜰 무렵의 하늘. 아래는 볼그레하고 위에는 옅은 초록 오로라가 남았다"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 80, 6, 27001, 3) - 0.5
    v = y + n * 22
    lay(cv, clean(np.where(y < 4, 0, sum((v > c).astype(float) for c in (26, 52, 74))), 3), [BLUE[3], BLUE[4], PURPLE[4], GLOW], y < FIELD + 8)
    # 오로라. 아랫단이 또렷하고 위로 갈수록 빛살이 되어 흩어진다
    for k, (y0, amp, freq, ph, tall) in enumerate(((46, 10, 0.021, 0.5, 34), (30, 7, 0.030, 2.4, 22))):
        hem = y0 + amp * np.sin(x * freq + ph) + 4 * np.sin(x * freq * 2.7 + ph * 2)
        ray = fbm(x + y * 0.18, x * 0, 3.4, 1, 27010 + k, 3)
        fade = fbm(x, x * 0, 52, 1, 27020 + k, 2)
        up_ = (hem - y) / (tall * (0.35 + ray * 1.1))
        glow = np.where((up_ >= 0) & (up_ < 1), (1 - up_) * (0.55 + fade * 0.9), 0)
        m = (glow > 0.26) & (y > 3)
        lay(cv, clean((glow > 0.52).astype(float) + (glow > 0.84), 2), [FOXF[2], TEAL[3], HEAL[3]] if k == 0 else [BLUE[4], TEAL[3], TEAL[3]], clean(m.astype(float), 2) > 0)
    r = rng(27030)
    for _ in range(26):
        sx, sy = int(r.integers(0, BW)), int(r.integers(4, 26))
        cv.px(sx, sy, STEEL[4])


def ranges(cv: Cv) -> None:
    """흰 산줄기. 해를 받는 왼쪽 비탈이 볼그레하다"""
    peaks(cv, [(22, 66, 0.55), (70, 58, 0.6), (118, 70, 0.6), (168, 62, 0.55), (222, 72, 0.6), (300, 66, 0.55), (352, 56, 0.6), (404, 66, 0.55), (452, 58, 0.6)], [BLUE[4], PURPLE[4], GLOW], 27101)
    peaks(cv, [(-6, 74, 0.5), (46, 82, 0.45), (100, 78, 0.5), (146, 88, 0.42), (330, 84, 0.45), (378, 76, 0.5), (430, 82, 0.45), (482, 74, 0.5)], [NIGHT[4], BLUE[4], STEEL[4]], 27102)


def tinypine(cv: Cv, x: int, foot: int, h: int) -> None:
    """눈을 인 작은 소나무. 산의 크기를 알려 준다"""
    for j in range(h):
        half = round((j % 4 + 1) * 0.7 + j * 0.24)
        cv.rect(x - half, foot - h + j, half * 2 + 1, 1, TEAL[0])
        if j % 4 < 2:
            cv.rect(x - half, foot - h + j, half + 1, 1, STEEL[4])
    cv.rect(x, foot, 1, 2, HAIR[0])


def lemming(cv: Cv, x: int, foot: int, lead: bool = False) -> None:
    """줄지어 구경 온 나그네쥐"""
    cv.grid(x - 4, foot - 8, [".kkkkk..", "ktttttk.", "kwwwwwk.", "kokokork", "koooorrk", "kopporrk", ".kppook.", "..k.k..."], {"k": INK, "t": TEAL[2], "w": IVORY[3], "o": FOX[2], "p": PAPER[2], "r": RED[2]})
    if lead:
        cv.rect(x - 5, foot - 17, 1, 14, INK).rect(x - 4, foot - 17, 7, 5, INK).rect(x - 4, foot - 16, 6, 3, BRASS[3])


def sleeper() -> Cv:
    """눈에 덮여 산이 되어 버린 매머드. 등에 쌓인 눈이 아슬아슬하다"""
    w, h = 250, 110
    cv = Cv(w, h)
    x, y = mesh(w, h)
    n = fbm(x, y, 9, 7, 27200, 3) - 0.5
    xs = [30, 36, 44, 56, 70, 82, 92, 104, 122, 146, 170, 192, 212, 228, 238]
    crest = np.interp(x, xs, [108, 78, 62, 50, 47, 54, 56, 46, 36, 31, 34, 45, 64, 86, 108]) + (fbm(x, x * 0, 9, 1, 27201, 2) - 0.5) * 4
    # 등과 옆구리의 털
    body = (y >= crest) & (y < 106) & (x > 84)
    fur(cv, body, 27202, 0.2 - np.clip((x - 170) / 60, 0, 1) * 1.0, -0.06, 21)
    # 등에 덮인 눈. 반쯤 산이 되어 털은 아래에만 남았다
    cap(cv, 85, 236, 8, 27211, 26)
    for px in range(108, 226, 11):
        # 눈자락 끝의 고드름
        col = np.nonzero((np.array(cv.im)[:, px, :3] == np.array([144, 180, 232])).all(1))[0]
        if len(col):
            icicle(cv, px, int(col[-1]) + 1, 6 + (px * 5) % 7, 1.5)
    white = (np.array(cv.im)[:, :, :3] == np.array([220, 232, 236])).all(2)
    roll = fbm(x + y * 0.8, y, 20, 7, 27212, 2)
    lay(cv, clean((roll > 0.72).astype(float), 2), [BLUE[4], NIGHT[4]], clean((white & (roll > 0.58)).astype(float), 2) > 0)
    # 귀. 추워서 뺨에 바짝 붙였다
    one = like(cv)
    ear = np.hypot((x - 95 + (y - 80) * 0.15) / 12, (y - 80) / 17) + n * 0.10 < 1
    paint(one, 3.6 - (x - 88) / 11 - (y - 74) / 26 + n * 1.2, SHAG, ear, None)
    over(cv, one)
    cv.line([(98, 70), (100, 80), (96, 90)], SHAG[1], 2)
    # 머리
    head = np.hypot((x - 64) / 32, (y - 79) / 32) < 1
    paint(cv, 3.5 - (x - 56) / 26 - (y - 72) / 34 + n * 1.4, SHAG, head & (y < 108))
    # 코. 긴 코를 베개처럼 말고 잔다
    one = like(cv)
    # 두 눈 사이에서 내려온다. 눈은 밝은 눈꺼풀 위에 감은 선을 긋는다
    for ex, wd in ((37, 14), (66, 18)):
        lid = like(cv)
        lid.oval(ex, 68, wd, 14, SKIN[1]).oval(ex + 1, 68, wd - 4, 9, SKIN[2])
        over(cv, lid, SHAG[0])
        cv.line([(ex + 1, 75), (ex + wd // 3, 78), (ex + wd * 2 // 3, 78), (ex + wd - 2, 75)], INK, 2).dots([(ex + 3, 80), (ex + 2, 81), (ex + wd // 2, 80), (ex + wd // 2, 81), (ex + wd - 4, 80), (ex + wd - 3, 81)], INK)
    tube(one, smooth([(57, 72, 8.4), (53, 84, 10.5), (42, 94, 9.4), (27, 97, 7.6), (13, 94, 6.0), (9, 85, 4.8), (15, 79, 4.0)], 8), SHAG[1:], 27205, 0.4)
    over(cv, one)
    for px, py, ln in ((47, 82, 14), (43, 88, 12), (35, 88, 10), (28, 90, 9), (20, 91, 7)):
        cv.line([(px, py), (px + 1, py + ln // 2), (px - 1, py + ln)], SHAG[1])
    one = like(cv)
    one.oval(14, 75, 7, 7, ROSE[1]).oval(16, 77, 4, 4, LACQ[0])
    over(cv, one)
    # 상아
    one = like(cv)
    tube(one, smooth([(78, 90, 4.6), (68, 96, 4.6), (52, 97, 4.2), (36, 90, 3.4), (30, 74, 2.4), (33, 62, 1.0)], 8), TUSK, 27206, 0.2)
    over(cv, one)
    # 눈썹까지 늘어진 앞머리
    for px, ln in ((38, 17), (86, 27), (44, 17), (80, 19), (51, 18), (71, 18), (64, 20), (57, 24)):
        one = like(cv)
        # 바깥쪽 가닥은 머리의 둥근 선을 따라 낮은 데서 시작한다
        a = 48 + round(((px - 62) / 9) ** 2 * 1.8)
        one.poly([(px - 4, a + 4), (px, a), (px + 5, a + 4), (px + 5, 52 + ln * 0.5), (px + 1, 53 + ln), (px - 3, 52 + ln * 0.5)], SHAG[2 + (px // 6) % 2]).line([(px - 2, a + 5), (px - 1, 52 + ln * 0.7)], SHAG[4])
        over(cv, one, SHAG[0])
    # 머리에 덮인 눈. 등의 눈과 섞이지 않게 따로 만들어 얹는다
    hat = like(cv)
    lay(hat, x * 0, [SHAG[3]], np.hypot((x - 64) / 33, (y - 79) / 33) < 1)
    snowy = like(cv)
    # 왕의 정수리에 쌓인 눈과 같은 모양. 머리를 다 덮으면 앞머리와 눈이 안 보인다
    cap(hat, 42, 87, 7, 27210, 6, full=4, wrap=3)
    arr = np.array(hat.im)
    arr[(arr[:, :, :3] == np.array([int(SHAG[3][i:i + 2], 16) for i in (1, 3, 5)])).all(2)] = 0
    snowy.im = Image.fromarray(arr, "RGBA")
    return over(cv, snowy, NIGHT[2])


def heap(cv: Cv, x0: int, y0: int) -> None:
    """산꼭대기에 층층이 쌓여 기우뚱한 눈 더미. 나무로 받쳐 놓았고 꼭대기에 눈사람이 앉았다"""
    one = Cv(96, 60)
    teeter(one, 34, 46, 1.15)
    # 눈사람. 왕의 등에 탄 바로 그 녀석이다
    p = like(one)
    # 부리와 목도리로 읽히면 펭귄이 된다. 흰 머리를 크게, 몸을 더 크게 둘로 나누고 나뭇가지 팔을 벌린다
    p.grid(35, 1, [
        ".....haaab......",
        ".....haaab......",
        "....haaaabb.....",
        "...haaaaaabb....",
        "...wwkwwkwwss...",
        ".oooowwwwwwss...",
        "...oowwwwwsss...",
        "t...wwwwwwss...t",
        ".t.t.wwwwss..tt.",
        "..tt.wwwwws.t...",
        "...wwwwkwwwss...",
        "..wwwwwwwwwwss..",
        "..wwwwwkwwwwss..",
        "..wwwwwwwwwsss..",
        "...wwwwkwwsss...",
        "....wwwwsss.....",
    ], {"h": STEEL[3], "a": STEEL[2], "b": STEEL[1], "w": WHITE, "s": BLUE[4], "k": INK, "o": FIRE[2], "t": DIRT[2]})
    # 더미의 테는 뒤의 흰 등과 가르고, 눈사람의 테는 bg가 두른다. 두 번 두르면 가는 팔이 검은 덩어리가 된다
    one.outline(NIGHT[1]).paste(p, 0, 0)
    paste_in(cv, one, x0, y0)


def trio(cv: Cv, x: int, foot: int) -> None:
    """목도리 하나를 셋이 두른 펭귄. 올려다보느라 고개를 젖혔다"""
    one = Cv(38, 16)
    for i in range(3):
        one.grid(2 + i * 11, 1 + (i == 1), ["..nnnnn..", ".nnnnnnn.", ".nwwnwwn.", ".nwkwwkn.", ".nwwoown.", ".........", "nbwwwwwbn", "nbwwwwwbn", "nbwwwwwbn", ".nwwwwwn.", "..oo.oo.."], {"n": NIGHT[2], "b": NIGHT[1], "w": WHITE, "k": INK, "o": FOX[2]})
    for i in range(1, 36):
        yy = 6 + round(math.sin(i * 0.28) * 0.6)
        one.rect(i, yy, 1, 2, (RED[2], IVORY[3])[(i // 3) % 2])
    one.outline()
    paste_in(cv, one, x, foot - 14)


def icecliff(cv: Cv, flip: bool) -> None:
    """화면 양 끝의 얼음 벼랑. 오른쪽은 칠하다 말아 연필 밑그림이 남았다"""
    w, h = 112, 150
    one = Cv(w, h)
    x, y = mesh(w, h)
    s = 27400 + flip * 40
    n = fbm(x, y, 12, 14, s, 2) - 0.5
    # 끝에서 높고 안쪽으로 층층이 낮아진다. 단마다 눈을 인다
    steps = [(-2, 34, 16), (22, 58, 40), (50, 80, 74), (72, 101, 104)]
    for k, (a, b, top) in reversed(list(enumerate(steps))):
        wob = (fbm(x, x * 0, 7, 1, s + k, 2) - 0.5) * 7
        m = (x >= a - 6) & (x < b + (fbm(y, y * 0, 10, 1, s + 9 + k, 2) - 0.5) * 9) & (y >= top + wob) & (y < 138 + (fbm(x, x * 0, 9, 1, s + 20, 1) - 0.5) * 5)
        lev, edge = facets(x + n * 8, y, 15, 38, s + 30 + k)
        lev = lev - np.clip((x - b + 9) / 9, 0, 1) * 1.3 + 0.1 - (y > 110) * 0.3
        paint(one, np.where(edge < 0.035, np.minimum(lev, 0.9), lev), ICE, m, BLUE[0])
    if flip:
        # 붓질은 위에서 내려오다 만다
        lane = np.floor((x + y * 0.10) / 6)
        stop = 50 + x * 0.72 + vnoise(lane * 0.61, lane * 0, rng(s + 60).random((4, 64))) * 26
        bare = alpha(one) & (y > stop)
        lay(one, x * 0, [SHEET], bare)
        # 결정 면을 다 두르면 돌담으로 보인다. 위에서 내려온 긴 선과 빗금으로 벼랑의 결만 어림한다
        lay(one, x * 0, [STEEL[4]], bare & (y > stop + 34 + n * 20))
        for i, (a, ya, b, yb) in enumerate(((8, 58, 4, 134), (17, 52, 20, 132), (26, 66, 24, 104), (33, 62, 38, 136), (45, 76, 43, 130), (55, 84, 59, 134), (67, 92, 65, 136), (78, 106, 82, 135), (90, 112, 88, 134))):
            pencil(one, [(a, ya), ((a + b) / 2 + (i % 3 - 1) * 3, (ya + yb) / 2), (b, yb)], LEAD if i % 2 else SOFT, s + 62 + i, 0.12, bare)
        for i, (a, ya, b, yb) in enumerate(((3, 92, 21, 84), (20, 110, 37, 101), (36, 92, 46, 97), (44, 118, 60, 110), (60, 104, 72, 112), (80, 122, 90, 118))):
            pencil(one, [(a, ya), (b, yb)], SOFT, s + 80 + i, 0.12, bare)
        for a, b, c, d_ in ((8, 17, 96, 126), (26, 36, 72, 98), (46, 57, 100, 126), (68, 80, 112, 132)):
            hatch(one, bare & (x > a) & (x < b) & (y > c) & (y < d_), 4, STEEL[3], s + 61)
        up_ = np.roll(bare, -2, 0) & ~bare & alpha(one)
        lay(one, x * 0, [BLUE[4]], up_ & (np.round(x) % 3 > 0))
    else:
        # 얼음 속의 단풍잎. 끝에 가까이 두면 뒤집어 이은 자리에서 붉은 두 눈으로 보인다
        d = np.hypot((x - 64) / 13, (y - 108) / 14) + n * 0.2
        lay(one, np.clip(np.floor(3.8 - d * 2.2 - (x - 64 + y - 108) / 30), 0, 3), [BLUE[2], BLUE[3], BLUE[4], FOXF[3]], d < 1)
        maple(one, 58, 102)
        one.dots([(56, 114), (72, 101), (70, 117), (57, 99)], WHITE)
    for k, (a, b, top) in reversed(list(enumerate(steps))):
        cap(one, max(1, a if k == 0 else a + 6), b + 2, 7, s + 70 + k * 3, 5)
    r = rng(s + 90)
    for a, b, top in steps[:3]:
        for px in range(max(a + (12 if a > 0 else 3), 2), b - 2, 6):
            icicle(one, px + int(r.integers(-1, 2)), top + 7 + int(r.integers(0, 3)), int(r.integers(8, 19)), float(r.uniform(1.2, 2.2)))
    one.outline(BLUE[0])
    paste_in(cv, one.flip() if flip else one, BW - w if flip else 0, 0)


def ground(cv: Cv) -> None:
    """눈밭. 싸우는 가운데는 밟아 다져 한 단계 가라앉았다"""
    x, y = mesh(BW, BH)
    d = np.maximum(y - 62, 1)
    u, v = (x - 240) / d * 100, 9000 / d
    n = fbm(u, v, 30, 4.0, 27501, 3) - 0.5
    fine = fbm(u, v, 15, 1.3, 27502, 3) - 0.5
    # 산 발치에는 바람에 밀린 눈이 봉긋봉긋 쌓였다
    rise = FIELD + 1 - np.abs(np.sin(x * 0.071 + 2.2 * fbm(x, x * 0, 60, 1, 27504, 1))) * 6 + (fbm(x, x * 0, 40, 1, 27503, 2) - 0.5) * 7
    land = y >= rise
    lay(cv, np.clip(np.floor((y - rise) / 2), 0, 1), [WHITE, STEEL[4]], land)
    lay(cv, x * 0, [BLUE[4]], land & (y < FIELD + 9) & (np.roll(rise, -5, 1) < rise - 1.2) & (y - rise > 2) & (y - rise < 6))
    # 비스듬히 든 아침 빛
    dawn = 0.62 - np.abs(y - 112) / 26 + n * 1.5
    lay(cv, x * 0, [GLOW], clean((land & (dawn > 0.5)).astype(float), 3) > 0)
    # 밟아 다진 마당
    # 테가 매끈하면 얼어붙은 못으로 보인다. 가장자리를 여러 조각으로 흩는다
    ring = np.hypot((x - 240) / 192, (y - 180) / 54) + n * 0.5 + fine * 0.30
    yard = clean((land & (ring < 1)).astype(float), 3) > 0
    # 다진 눈에 밑의 종이 빛깔이 비친다. 푸른 결을 눕히면 얼어붙은 못으로, 종이 빛깔을 바탕에 깔면 모래밭으로 보인다
    lay(cv, x * 0, [STEEL[3]], yard)
    core = np.clip(1.2 - np.hypot((x - 240) / 170, (y - 178) / 46), 0, 1)
    thin, lump = fbm(u, v, 34, 5.0, 27505, 2) - 0.5, fbm(u, v, 9, 2.0, 27506, 2) - 0.5
    lay(cv, x * 0, [IVORY[2]], clean((yard & (thin + lump * 0.25 > 0.10)).astype(float), 3) > 0)
    lay(cv, x * 0, [STEEL[4]], clean((yard & (-lump - core * 0.05 > 0.17)).astype(float), 2) > 0)
    # 마당 둘레에 밀려난 눈 턱
    for k, c in ((2, STEEL[3]), (1, STEEL[2])):
        up_ = np.zeros_like(yard)
        up_[k:] = ~yard[:-k]
        lay(cv, x * 0, [c], yard & up_ & (y < 190))
    lip = np.zeros_like(yard)
    lip[:-1] = yard[1:]
    dn = np.zeros_like(yard)
    dn[1:] = yard[:-1]
    lay(cv, x * 0, [WHITE], land & ~yard & (lip | (dn & (n > 0))))
    # 바깥의 고요한 눈. 골마다 푸른 그늘이 눕는다
    out = land & ~yard
    lay(cv, x * 0, [STEEL[3]], clean((out & (fine > 0.15) & (y > 122)).astype(float), 2) > 0)
    side = np.clip(np.abs(x - 240) / 240, 0, 1) ** 3 * 0.75 + np.clip((y - 206) / 34, 0, 1) * 0.35 + n * 0.8
    lay(cv, x * 0, [STEEL[3]], clean((out & (side > 0.70)).astype(float), 3) > 0)
    tracks(cv)


def tracks(cv: Cv) -> None:
    """매머드 앞에서 내려오는 설피 자국과 썰매 자국. 싸우는 가운데는 비켜 간다"""
    for t in np.linspace(0, 1, 90):
        # 썰매의 두 날
        px, py = 142 - 96 * t**1.4 + 10 * math.sin(t * 3), 112 + 122 * t
        gap = 3 + 9 * t
        for q in (0, gap):
            cv.rect(round(px + q), round(py), 2, 2, NIGHT[4] if t > 0.25 else STEEL[3]).px(round(px + q) - 1, round(py), WHITE)
    for i in range(9):
        t = i / 8
        px, py, s = 352 + 46 * t**1.2 + (i % 2) * (5 + 5 * t), 114 + 118 * t, 1 + t
        cv.oval(round(px), round(py), round(5 * s), round(2.4 * s), NIGHT[4]).oval(round(px) + 1, round(py) + 1, round(5 * s) - 2, max(1, round(2.4 * s) - 1), STEEL[2])
        cv.rect(round(px) + 1, round(py) + round(2.4 * s), round(5 * s) - 2, 1, WHITE)


def warmth(cv: Cv, pts: Sequence[tuple[int, int, float]]) -> None:
    """난로와 등 아래 눈에 번진 불빛"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 13, 2.4, 27601, 3) - 0.5
    d = np.full(x.shape, 9.0)
    for gx, gy, r in pts:
        d = np.minimum(d, np.hypot((x - gx) / r, (y - gy) / (r * 0.36)))
    d = d + n * 1.0
    lay(cv, clean((d < 0.55).astype(float) + (d < 0.28), 2), [GLOW, SKIN[3], FOX[3]], clean(((d < 0.98) & (y > 108)).astype(float), 3) > 0)


def bigbrush(cv: Cv, foot: Pt, head: Pt) -> None:
    """놓고 간 큰 붓. 털에 하늘빛 물감이 굳었다"""
    (x0, y0), (x1, y1) = foot, head
    at = lambda t: (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t)
    one = like(cv)
    tube(one, [(*at(0.42), 4.2), (*at(0.72), 5.0), (*at(1.0), 2.2)], [LACQ[0], LACQ[1], LACQ[2], LACQ[3], LACQ[4], FOX[3]], 27701, 0.5)
    over(cv, one)
    one = like(cv)
    tube(one, [(*at(0.27), 6.6), (*at(0.43), 5.0)], [STEEL[0], STEEL[1], STEEL[2], STEEL[3], STEEL[4]], 27702, 0.1)
    over(cv, one)
    one = like(cv)
    tube(one, [(*at(0.0), 1.2), (*at(0.10), 6.4), (*at(0.27), 6.4)], [IVORY[0], IVORY[1], IVORY[2], IVORY[3]], 27703, 1.6)
    over(cv, one)
    m = alpha(one)
    x, y = mesh(cv.w, cv.h)
    t = ((x - x0) * (x1 - x0) + (y - y0) * (y1 - y0)) / ((x1 - x0) ** 2 + (y1 - y0) ** 2)
    lay(cv, np.clip(np.floor(2.4 - (x - x0) / 6), 0, 3), [BLUE[1], BLUE[2], BLUE[3], BLUE[4]], m & (t < 0.13 + (np.round(x) % 3) * 0.02))


def trial(cv: Cv) -> None:
    """빛깔을 맞춰 보느라 벼랑의 빈 자리에 그어 본 붓 자국"""
    for i, (px, py, c) in enumerate(((416, 102, (BLUE[2], BLUE[3])), (421, 112, (TEAL[1], TEAL[2])), (415, 122, (ROSE[1], ROSE[2])))):
        r = rng(27710 + i)
        for j in range(7):
            a, b = int(r.integers(0, 3)), int(r.integers(14, 19))
            cv.rect(px + a, py + j, b - a, 1, c[1]).rect(px + a + 2, py + j, int(r.integers(3, 9)), 1, c[0] if j in (2, 5) else c[1])


def standing(cv: Cv, one: Cv, x: int, foot: int) -> None:
    paste_in(cv, one, x - one.w // 2, foot - one.h + 1)


def bg() -> Cv:
    cv = Cv(BW, BH)
    sky(cv)
    ranges(cv)
    big = Cv(BW, BH)
    big.paste(sleeper(), 116, 0)
    heap(big, 234, 3)
    lay(cv, np.zeros((BH, BW)), [NIGHT[1]], alpha(big.copy().outline()) & ~alpha(big))
    cv.paste(big, 0, 0)
    ground(cv)
    warmth(cv, [(66, 170, 46), (414, 170, 34)])
    icecliff(cv, False)
    icecliff(cv, True)
    trial(cv)
    for px, foot, tall in ((214, 50, 13), (224, 48, 10), (330, 60, 12)):
        tinypine(cv, px, foot, tall)
    trio(cv, 104, 113)
    for i, px in enumerate((340, 350, 359, 369)):
        lemming(cv, px, 107 + i % 2, i == 0)
    bigbrush(cv, (446, 148), (474, 54))
    for one, px, foot in ((stove(0), 66, 172), (snowman(), 22, 184), (sled(), 32, 236), (lamp(0), 414, 172), (icehole(), 452, 190), (buckets(), 450, 236)):
        standing(cv, one, px, foot)
    return cv


# ---------------------------------------------------------------- 예시 지도와 검사

PLAN = ["####################", "####################", "####################", "####################", "####..........######", "###.............####", "##...............###", "##.....###........##",
        "##.....###........##", "###...............##", "###......##......###", "####.....##.....####", "#####..........#####", "####################", "####################"]
WAY = {(5, 6), (5, 7), (5, 8), (6, 8), (6, 9), (5, 9), (6, 6), (6, 7), (6, 10), (6, 11), (6, 12), (5, 10), (5, 11), (5, 12)} | {(i, j) for i in range(7, 15) for j in (6, 9)} | {(13, 7), (13, 8), (14, 7), (14, 8), (14, 10), (14, 11), (14, 12)}


def mob(k: int) -> Image.Image:
    # 이 사냥터의 몹이 아직 없으면 있는 몹을 세운다
    return cell(f"mobs_{ID}.png" if (OUT / f"mobs_{ID}.png").exists() else "mobs_frogpond.png", 0, k % 4, 48, 48)


def lord() -> tuple[Image.Image, int, int]:
    """왕의 한 장과 발이 닿는 자리"""
    who = "mammoth" if (SHEETS / "boss_mammoth.json").exists() and (OUT / "boss_mammoth.png").exists() else "imugi"
    box = json.loads((SHEETS / f"boss_{who}.json").read_text(encoding="utf-8"))
    return cell(f"boss_{who}.png", 0, 0, box["fw"], box["fh"]), box["ox"], box["oy"]


def demo(ts: dict[str, Cv], ps: dict[str, Cv], king: bool = True) -> Cv:
    """FieldScene.paintMap과 같은 순서로 깐 예시 지도"""
    ch, cw = len(PLAN), len(PLAN[0])
    cv = Cv(cw * T, ch * T)
    r = rng(27900)
    solid = lambda i, j: not (0 <= i < cw and 0 <= j < ch) or PLAN[j][i] == "#"
    way = {p for p in WAY if not solid(*p)}
    dark = Image.new("RGBA", cv.im.size, (0, 0, 0, 0))
    for j in range(ch):
        for i in range(cw):
            if solid(i, j):
                name = f"base{r.integers(3)}" if not solid(i, j + 1) else f"face{r.integers(3)}" if not solid(i, j + 2) else f"top{r.integers(2)}"
            else:
                if (i, j) in way:
                    near = [(i, j - 1), (i + 1, j), (i, j + 1), (i - 1, j)]
                    mask = sum(1 << k for k, p in enumerate(near) if p not in way and not solid(*p))
                    name = f"edge{mask}" if mask else f"path{r.integers(4)}"
                else:
                    name = f"extra{r.integers(2)}" if r.random() < 0.07 else f"floor{r.integers(6)}"
                for hit, box in ((solid(i, j - 1), (T, 5)), (solid(i - 1, j), (2, T))):
                    if hit:
                        dark.paste((24, 16, 16, 82), (i * T, j * T, i * T + box[0], j * T + box[1]))
            cv.paste(ts[f"{ID}_{name}"], i * T, j * T)
    cv.im.alpha_composite(dark)
    things = [(ps[f"{ID}_{n}"].im, i, j) for n, i, j in (
        ("seat", 11, 3), ("snowman", 5, 3), ("lamp0", 7, 3), ("stove0", 15, 5), ("lamp1", 16, 7), ("icehole", 4, 6), ("buckets", 15, 9), ("sled", 4, 9), ("sled", 12, 9), ("icehole", 8, 9), ("stove1", 8, 5), ("snowman", 12, 10))]
    things.append((chest(False).im, 11, 7))
    things += [(cell("heroes_field.png", 0, k * 3, 48, 48), i, j) for k, (i, j) in enumerate(((8, 6), (9, 7), (6, 6), (7, 8)))]
    things += [(mob(k), i, j) for k, (i, j) in enumerate(((6, 5), (14, 5), (13, 6), (10, 9), (15, 10), (12, 7), (4, 8)))]
    boss, ox, oy = lord()
    if king:
        things.append((boss, 11, 4))
    for im, i, j in sorted(things, key=lambda q: q[2]):
        px, py = i * T + 12, (j + 2) * T + 21
        if im is boss:
            shade_oval(cv, px, py, 60, 12)
            paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
            continue
        if im.size == (48, 48):
            shade_oval(cv, px, py, 18, 6)
            py += 3
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - im.width // 2, py - im.height + 1)
    return cv


def battle(back: Cv, king: bool) -> Cv:
    """king이면 왕과 몹 셋, 아니면 몹 다섯"""
    cv = back.copy()
    who = [(cell("heroes_battle.png", 0, k, 64, 64), 32, 61, px, py) for k, (px, py) in enumerate(((198, 176), (196, 226), (132, 138), (128, 206)))]
    if king:
        who.append((*lord(), 336, 200))
        who += [(mob(k), 24, 45, px, py) for k, px, py in ((1, 262, 150), (2, 254, 196), (0, 268, 230))]
    else:
        who += [(mob(k), 24, 45, px, py) for k, (px, py) in enumerate(((276, 146), (270, 214), (334, 134), (338, 180), (330, 230)))]
    for im, ox, oy, px, py in sorted(who, key=lambda q: q[4]):
        shade_oval(cv, px, py, 80 if im.width > 64 else 26, 8)
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
    return cv


def plain_field(ts: dict[str, Cv]) -> Cv:
    """바닥, 길, 벽 윗면을 넓게 깔아 되풀이되는 무늬가 보이는지 본다"""
    cv, r = Cv(T * 24, T * 8), rng(27950)
    for j in range(8):
        for i in range(24):
            cv.paste(ts[f"{ID}_floor{r.integers(6)}" if i < 11 else f"{ID}_path{r.integers(4)}" if i < 16 else f"{ID}_top{r.integers(2)}"], i * T, j * T)
    return cv


def wide_bg(back: Cv) -> Cv:
    """넓은 화면에서 좌우로 뒤집어 이어 붙인 모습"""
    cv, half, q = Cv(BW * 2, BH), back.flip(), BW // 2
    cv.paste(half.im.crop((q, 0, BW, BH)), 0, 0).paste(back, q, 0).paste(half.im.crop((0, 0, q, BH)), q + BW, 0)
    return cv


def gather(out: Path) -> None:
    """미리보기를 한 장에 모은다"""
    ims = {n: Image.open(out / f"{n}.png") for n in ("map", "map_seat", "tiles", "battle", "battle_king", "bg", "props")}
    gap = 12
    cols = ("map", "map_seat", "tiles"), ("battle", "battle_king", "bg", "props")
    left = max(ims[n].width for n in cols[0])
    big = Image.new("RGB", (left + gap + max(ims[n].width for n in cols[1]), max(sum(ims[n].height + gap for n in c) for c in cols)), NIGHT[0])
    for names, x0 in zip(cols, (0, left + gap)):
        at = 0
        for n in names:
            big.paste(ims[n], (x0, at))
            at += ims[n].height + gap
    big.save(out / "all.png")


TILE_NAMES = {f"{ID}_{k}{i}" for k, n in (("top", 2), ("face", 3), ("base", 3), ("floor", 6), ("extra", 2), ("path", 4)) for i in range(n)} | {f"{ID}_edge{i}" for i in range(1, 16)}
PROP_SIZES = {"snowman": (40, 44), "sled": (56, 36), "icehole": (50, 42), "buckets": (48, 36), "lamp0": (28, 34), "lamp1": (28, 34), "stove0": (38, 52), "stove1": (38, 52), "seat": SEAT}


def main() -> None:
    ts, ps, back = tiles(), props(), bg()
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(atlas(ts, width=264)[0], out / "tiles.png", 4, bg="#ffffff")
        preview(atlas(ps, width=160)[0], out / "props.png", 5, bg=IVORY[0])
        preview(demo(ts, ps).im, out / "map.png", 3)
        preview(demo(ts, ps, False).im, out / "map_seat.png", 3)
        preview(back.im, out / "bg.png", 3)
        preview(battle(back, False).im, out / "battle.png", 3)
        preview(battle(back, True).im, out / "battle_king.png", 3)
        preview(plain_field(ts).im, out / "field.png", 3)
        preview(wide_bg(back).im, out / "wide.png", 2)
        gather(out)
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
