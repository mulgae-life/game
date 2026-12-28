"""호랑이굴에만 있는 소품을 그린다. 호랑이 얼굴 모양의 문, 동아줄, 무너진 돌무더기, 성문 지도에 얹는 굴.

실행: python3 tools/art/place_cave.py [미리보기 폴더]
- 출력: public/assets/의 props_cave(png, json)
- maw0은 돌계단이 보이는 벌린 입, maw1은 혀가 미끄럼틀인 입, maw2는 다문 입
- mapcave와 mapzodiac은 그곳이 생긴 뒤에만 지도에 얹으므로 worldmap.png에 그려 넣지 않는다
- 미리보기 폴더를 주면 바닥색마다 올린 확대 그림을 그곳에 저장
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from mob_kit import WHITE, Art, paint
from pix import INK, PAL, Cv, atlas, preview, save
from world import alpha, check, clipped, ink, lay, mesh, stone

FOX, DIRT, IVORY, RED = PAL["fox"], PAL["dirt"], PAL["ivory"], PAL["red"]
ROCK, ROSE, BRASS, PAPER, HAIR = PAL["rock"], PAL["rose"], PAL["brass"], PAL["paper"], PAL["hair"]
FUR = [DIRT[0], FOX[0], FOX[1], FOX[2]]
W, H, CX = 72, 54, 35.5
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]])


def both(x: float, y: float) -> list[tuple[float, float]]:
    return [(x, y), (2 * CX - x, y)]


def skull(a: Art) -> np.ndarray:
    """귀와 머리통. 문턱에 닿는 아래쪽은 편평하다"""
    for x, y in both(11, 9):
        a.ell(x, y, 8, 8, FUR[:3])
        a.ell(x, y + 1, 4.4, 4.6, [ROSE[0], ROSE[1]])
    m = a.ell(CX, 30, 34, 27, FUR, sep=INK, bias=0.12, clip=a.yy < H - 1)
    # 이마의 줄무늬와 볼의 줄무늬
    for pts in ([(35.5, 4), (35.5, 13)], [(30, 5), (41, 5)], [(31, 9), (40, 9)], [(29, 13), (42, 13)]):
        a.line(pts, INK, clip=m)
        a.line([(x, y + 1) for x, y in pts], INK, clip=m)
    for side in (1, -1):
        for y, x0, x1 in ((20, 2, 9), (27, 1, 10), (34, 1, 9), (41, 3, 9)):
            p = [(x0, y), ((x0 + x1) / 2, y + 1.6), (x1, y + 1)]
            q = p if side > 0 else [(2 * CX - x, yy) for x, yy in p]
            a.limb(q, [2.0, 1.4, 0.6] if side > 0 else [2.0, 1.4, 0.6], [INK], clip=m)
    return m


EYE = [
    "..kkkkkk..",
    ".kyyyyyyk.",
    "kyyykkyyyk",
    "kyykkkkyyk",
    "kyykwkkyyk",
    "kyyykkyyyk",
    ".kyyyyyyk.",
    "..kkkkkk..",
]
SHUT = [
    "k........k",
    "kk......kk",
    ".kkkkkkkk.",
    "..k.kk.k..",
]


def eyes(a: Art, left: list[str], right: list[str]) -> None:
    """민화의 호랑이처럼 노란 눈을 부릅뜬다"""
    legend = {"k": INK, "y": BRASS[3], "w": WHITE}
    for rows, x in ((left, 14), (right, 47)):
        a.grid(x, 14 + (8 - len(rows)) // 2, rows, legend)
    # 두툼한 눈썹
    for x0, x1, s in ((13, 24, 1), (47, 58, -1)):
        a.limb([(x0, 13 - (s < 0) * 1.5), ((x0 + x1) / 2, 10.5), (x1, 13 - (s > 0) * 1.5)], [1.1, 1.6, 1.1], [IVORY[2], IVORY[3]], sep=INK, full=True)


def snout(a: Art) -> None:
    """콧잔등과 볼록한 윗입술"""
    a.limb([(CX, 15), (CX, 22)], [4, 5.5], [FOX[1], FOX[2], FOX[3]])
    for x, y in both(26, 28.5):
        a.ell(x, y, 10.5, 5.6, [IVORY[1], IVORY[2], IVORY[3]], sep=INK, full=True)
    a.poly([(30.5, 20.5), (40.5, 20.5), (38, 26), (33, 26)], ROSE[1], sep=INK, full=True)
    a.line([(32, 21), (36, 21)], ROSE[2])
    for x, y in ((21, 27), (24, 30), (19, 30)):
        a.px(both(x, y), INK)


def jaws(a: Art, tongue: bool) -> None:
    """벌린 입. 안쪽으로 계단이 내려가거나 혀가 길게 나와 있다"""
    cv = a.cv
    x, y = mesh(W, H)
    lip = (np.abs(x - CX) <= 19 + (y - 30) * 0.12) & (y >= 30) & (y < H - 1)
    gum = lip & ((np.abs(x - CX) > 16 + (y - 30) * 0.12) | (y < 32))
    paint(a, lip, INK)
    paint(a, gum, RED[1])
    paint(a, gum & (x < CX) & (y > 33), RED[2])
    hole = lip & ~gum
    if tongue:
        t = (y - 34) / 19
        half = 5 + 10 * np.clip(t, 0, 1) ** 0.7
        m = hole & (y > 34) & (np.abs(x - CX) < half)
        lay(cv, np.clip(1.2 + (CX - x) / half * 0.9 + t * 1.1, 0, 3), [RED[0], RED[1], RED[2], RED[3]], m)
        paint(a, m & (np.abs(x - CX - 0.5) < 1) & (y > 36), RED[1])
        # 미끄러운 윤기
        paint(a, m & (np.abs(x - CX + half * 0.55) < 0.8) & (y > 39) & (y % 7 < 5), ROSE[2])
    else:
        # 아래로 갈수록 어두워지는 돌계단
        for i, (top, w) in enumerate(((49, 15), (45, 13), (41.5, 11), (38.5, 9), (36, 7))):
            c = [ROCK[4], ROCK[3], ROCK[2], ROCK[1], ROCK[0]][i]
            paint(a, hole & (np.abs(x - CX) < w) & (y >= top) & (y < top + 1.6), c)
            paint(a, hole & (np.abs(x - CX) < w) & (y >= top + 1.6) & (y < top + 3.4), [ROCK[2], ROCK[1], ROCK[0], INK, INK][i])
    # 위아래 엄니와 앞니
    for s in (1, -1):
        def p(dx: float, dy: float) -> tuple[float, float]:
            return (CX - s * dx, dy)
        a.poly([p(16, 31), p(10, 31), p(12.5, 43)], IVORY[3], sep=INK, full=True)
        a.line([p(15, 32), p(13, 41)] if s < 0 else [p(11, 32), p(12, 40)], IVORY[2])
        a.poly([p(17.5, 53), p(12.5, 53), p(16, 45)], IVORY[3], sep=INK, full=True)
        for dx in (7.5, 4.5, 1.5):
            a.poly([p(dx + 1.4, 31), p(dx - 1.2, 31), p(dx, 34.6)], IVORY[3])


def shut(a: Art) -> None:
    """다문 입. 엄니만 삐죽 나왔다"""
    a.ell(CX, 44, 17, 11, [IVORY[0], IVORY[1], IVORY[2]], sep=INK, full=True, clip=a.yy < H - 1)
    for x, y in both(26, 30):
        a.ell(x, y, 11.5, 7, [IVORY[1], IVORY[2], IVORY[3]], sep=INK, full=True)
    a.poly([(30.5, 20.5), (40.5, 20.5), (38, 26), (33, 26)], ROSE[1], sep=INK, full=True)
    a.line([(32, 21), (36, 21)], ROSE[2])
    for x, y in ((21, 28), (24, 32), (18, 32)):
        a.px(both(x, y), INK)
    for x, _ in both(24.5, 0):
        a.poly([(x - 2.4, 36), (x + 2.4, 36), (x, 44)], IVORY[3], sep=INK, full=True)
    for x in (30, 35, 40):
        a.line([(x, 47), (x + 0.5, 50)], IVORY[0])


def maw(kind: int) -> Cv:
    a = Art(W, H)
    skull(a)
    if kind == 2:
        shut(a)
        eyes(a, SHUT, SHUT)
    else:
        eyes(a, EYE, SHUT if kind == 1 else EYE)
        jaws(a, kind == 1)
        snout(a)
    return ink(a.cv)


def rope() -> Cv:
    """하늘에서 내려온 동아줄. 볏짚 두 가닥을 꼬아 끝에 매듭을 지었다. 위쪽은 성기게 비워 어둠 속으로 사라지게 한다"""
    cv = Cv(26, 92)
    x, y = mesh(26, 92)
    mid = 12.5 + np.sin(y / 17) * 1.2
    body = (np.abs(x - mid) < 3.2) & (y < 74)
    twist = (y * 0.9 + (x - mid) * 1.6) % 7
    lay(cv, np.where(twist < 1.2, 0, np.where(twist < 3.4, 2, np.where(twist < 5, 3, 1))), [DIRT[1], PAPER[0], PAPER[1], PAPER[3]], body)
    # 매듭과 풀어진 술
    a = Art(26, 92)
    a.cv = cv
    for dx, dy in ((-6, 88), (-2.5, 90), (1.5, 90), (5.5, 88)):
        a.limb([(12.5, 78), (12.5 + dx * 0.7, 83), (12.5 + dx, dy)], [1.8, 1.3, 0.8], [DIRT[2], PAPER[0], PAPER[2]], sep=DIRT[0])
    a.ell(12.5, 75, 6.4, 5.4, [DIRT[2], PAPER[0], PAPER[1], PAPER[3]], sep=INK, full=True)
    a.line([(8, 73), (12, 77), (17, 76)], DIRT[1])
    a.line([(9, 78), (13, 72), (17, 72)], DIRT[1])
    # 붉은 천 조각이 눈에 띈다
    a.poly([(16, 72), (24, 69), (23, 75), (17, 77)], RED[2], sep=INK, full=True)
    a.line([(17, 73), (23, 70)], RED[3])
    dots = np.array(ink(a.cv).im)
    dots[(BAYER[y.astype(int) % 4, x.astype(int) % 4] + 1) * 24 > (y + 1) * 17] = 0
    return Cv(cv.w, cv.h).paste(Image.fromarray(dots, "RGBA"), 0, 0)


def rubble() -> Cv:
    """길을 막은 돌무더기"""
    cv = Cv(40, 38)
    for i, (cx, cy, rx, ry) in enumerate([(12, 14, 9, 8), (26, 11, 9, 8), (20, 20, 10, 8), (8, 26, 8, 8), (31, 24, 9, 9), (14, 31, 9, 7), (26, 31, 9, 7)]):
        one = Cv(cv.w, cv.h)
        stone(one, cx, cy, rx, ry, 4100 + i, ROCK, facet=6, bias=0.35, flat=0.88)
        lay(cv, np.zeros((cv.h, cv.w)), [INK], alpha(one.copy().outline()) & alpha(cv))
        cv.paste(one, 0, 0)
    return ink(cv)


def mapcave() -> Cv:
    """뒷산에 생긴 굴. 바위산이 웅크린 호랑이의 얼굴이고 벌린 입이 어귀다"""
    a = Art(48, 40)
    low = a.yy < 37
    for x, y, rx, ry in ((8, 34, 9, 10), (40, 34, 9, 9), (24, 26, 18, 20)):
        a.ell(x, y, rx, ry, ROCK[1:5], sep=INK, bias=0.1, clip=low)
    for s in (1, -1):
        def p(dx: float, y: float) -> tuple[float, float]:
            return (23.5 + s * dx, y)
        a.poly([p(8, 9), p(16, 1), p(17, 14)], ROCK[3], sep=INK, full=True)
        a.poly([p(11, 9), p(15, 5), p(15, 12)], ROSE[0])
        # 노란 눈과 볼의 줄무늬
        a.poly([p(4, 16), p(11, 13), p(12, 17), p(6, 19)], BRASS[3], sep=INK, full=True)
        a.line([p(8, 14), p(8, 18)], INK)
        for y in (22, 26, 30):
            a.line([p(17, y), p(13, y + 1)], ROCK[0])
    for y, w in ((5, 0), (8, 4), (11, 2)):
        a.line([(23.5 - w, y), (23.5 + w, y)], ROCK[0])
    a.ell(23.5, 34, 11, 13, [INK, HAIR[0]], sep=INK, clip=low)
    for s in (1, -1):
        a.poly([(23.5 + s * 9, 24), (23.5 + s * 4, 22), (23.5 + s * 6, 31)], IVORY[3], sep=INK, full=True)
    a.poly([(20.5, 17.5), (26.5, 17.5), (23.5, 21)], ROSE[1], sep=INK)
    # 어귀로 이어지는 돌계단
    for y, w, c in ((36, 7, ROCK[3]), (33, 5, ROCK[2]), (31, 3, ROCK[1])):
        a.line([(23.5 - w, y), (23.5 + w, y)], c)
    return ink(a.cv)


def mapzodiac() -> Cv:
    """하늘에 뜬 책력. 해 둘레에 열두 도장이 둥글게 찍혔고, 토끼의 자리만 비었다"""
    a = Art(48, 40)
    for x, y, rx, ry in ((10, 33, 9, 5), (38, 33, 9, 5), (24, 34, 15, 5)):
        a.ell(x, y, rx, ry, [PAPER[1], PAPER[2], WHITE], sep=INK, bias=0.2)
    a.ell(23.5, 18, 21, 16, PAPER[:3], sep=INK, bias=0.15)
    a.ell(23.5, 18, 8, 7, [RED[1], RED[2], FOX[2]], sep=INK, bias=0.2)
    for i in range(12):
        t = math.tau * (i / 12 - 0.25)
        x, y = 23.5 + 15 * math.cos(t), 18 + 11.5 * math.sin(t)
        # 토끼의 자리. 넷째 칸이다
        a.ell(x, y, 2.6, 2.4, [PAPER[0]] if i == 3 else [RED[0], RED[1]], sep=INK if i != 3 else None)
    return ink(a.cv)


def props() -> dict[str, Cv]:
    return {f"maw{i}": maw(i) for i in range(3)} | {"rope0": rope(), "rubble0": rubble(), "mapcave": mapcave(), "mapzodiac": mapzodiac()}


FLOORS = {"grass": "#4c5c2c", "cave": "#443830", "night": "#283858"}


def main() -> None:
    ps = props()
    for n, c in ps.items():
        ys = np.nonzero(alpha(c).any(1))[0]
        if len(ys) == 0 or c.h - 1 - ys[-1] > 3:
            raise ValueError(f"소품 {n}: 비었거나 아래 여백이 3px 초과")
        if clipped(c) and n not in ("rope0", "maw0", "maw1", "maw2", "mapcave", "mapzodiac"):
            raise ValueError(f"소품 {n}: 캔버스 끝에서 잘림")
    im, pos = atlas(ps, width=256, pad=1)
    check(im, "props_cave")
    save(im, "props_cave.png", pos)
    if len(sys.argv) > 1:
        for k, bg in FLOORS.items():
            preview(im, Path(sys.argv[1]) / f"props_cave_{k}.png", 5, bg=bg)


if __name__ == "__main__":
    main()
