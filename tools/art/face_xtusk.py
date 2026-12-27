"""깨진 외엄니의 대화창 얼굴.

실행: python3 tools/art/face_xtusk.py [--preview 폴더]
결과: public/assets/face_xtusk.png(72x72, normal·late), sheets/faces_blankfield.json(표정 순서)
색과 장식은 den_blankfield.py의 몸 그림과 같다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
import random
from collections.abc import Sequence

import numpy as np
from PIL import Image, ImageDraw

from faces_boss import BR, DI, HA, IV, LE, N, NI, PA, RED, RO, ROSE, SK, ST, WHITE, XX, YY, Bust, Mask, Ramp, area, grow, oval, put, tufts
from pix import INK, Cv, rgba

Pt = Sequence[float]

FUR = [DI[0], DI[1], DI[2], DI[3], DI[4]]
FAR = [DI[0], DI[1], DI[2]]
MANE = [HA[0], HA[1], HA[2], HA[3]]
GREY = [RO[2], RO[4], RO[5], IV[2]]
SNOUT = [SK[0], SK[1], SK[2], SK[3]]
MOSS = [LE[0], LE[1], LE[2], LE[3], LE[4]]
SHADE = NI[2]
FADE = [WHITE, WHITE, ST[4], ST[3], ST[3], ST[2], ST[2], ST[1]]  # 앞선 점에서 꼬리 점까지


class Torn(Bust):
    """다 그린 뒤에 가로줄로 갈라 어긋내고, 늦은 그림자와 도는 점을 얹는 초상"""

    def __init__(self, cuts: Sequence[int], moves: Sequence[int], late: int, head: int | None) -> None:
        super().__init__()
        self.cuts, self.moves, self.late, self.head = cuts, moves, late, head
        self.holes: list[tuple[int, int, int, int]] = []

    def done(self) -> Cv:
        ys = [0, *self.cuts, N]
        out = np.zeros_like(self.a)
        for i, dx in enumerate(self.moves):
            band = np.roll(self.a[ys[i] : ys[i + 1]], dx, 1)
            if dx > 0:
                band[:, :dx] = 0
            elif dx < 0:
                band[:, dx:] = 0
            if i and dx != self.moves[i - 1]:
                seam = band[0]
                seam[seam[:, 3] > 0] = rgba(INK)
            out[ys[i] : ys[i + 1]] = band
        # 칸 가장자리에 외곽선이 설 자리를 남긴다
        out[0] = out[:, 0] = out[:, -1] = 0
        self.a = out
        cv = super().done()
        px = np.array(cv.im)
        on = px[:, :, 3] > 0
        lag = np.zeros_like(on)
        lag[:, self.late :] = on[:, : -self.late]
        lag[0] = lag[:, 0] = lag[:, -1] = False
        px[lag & ~on & ((XX + YY) % 2 == 0)] = rgba(SHADE)
        for x, y, w, h in self.holes:
            px[y - 1 : y + h + 1, x - 1 : x + w + 1] = rgba(INK)
            px[y : y + h, x : x + w] = 0
        top = Bust()
        for i in range(8):
            a = math.radians(90 - i * 45)
            k = 0 if self.head is None else (self.head - i) % 8
            c = BR[3] if self.head is None else FADE[k]
            r = 2.3 if self.head is None or k < 3 else 1.6
            top.fill(oval(round(12 + 8.6 * math.cos(a)), round(12 - 8.6 * math.sin(a)), r, r), c)
        cv.im = Image.fromarray(px, "RGBA")
        cv.im.alpha_composite(top.done().im)
        cv.d = ImageDraw.Draw(cv.im)
        return cv


def coat(b: Bust, m: Mask, ramp: Ramp, flow: float, gap: float, seed: int, ln: float = 5) -> None:
    """털결. 명암을 한 단계씩 옮긴 짧은 가닥을 고르게 흩는다"""
    rnd = random.Random(seed)
    c, s = math.cos(math.radians(flow)), math.sin(math.radians(flow))
    for j in range(int(N / gap) + 1):
        for i in range(int(N / gap) + 1):
            x = (i + (j % 2) / 2) * gap + rnd.uniform(-1, 1)
            y = j * gap + rnd.uniform(-1, 1)
            k = ln * rnd.uniform(0.7, 1.2)
            hair = b.strand([(x, y), (x + c * k * 0.5 - s * 0.6, y + s * k * 0.5 + c * 0.6), (x + c * k, y + s * k)], [0.8, 0.7, 0.4])
            b.step(hair, ramp, -1 if (i + j) % 3 else 1, m)


def eye(b: Bust, x: float, y: float, rx: float, ry: float, look: Pt, iris: float, pupil: float, lid: float | None = None, cheek: Pt | None = None) -> None:
    """휘둥그런 눈. look은 눈동자의 자리, lid는 윗눈꺼풀이 내려온 높이, cheek은 웃는 볼이 밀어 올린 자리"""
    ball = oval(x, y, rx, ry)
    b.sep(ball, INK)
    b.fill(ball, WHITE)
    b.fill(ball & ~oval(x - 1, y - 1, rx, ry), IV[2])
    px, py = x + look[0], y + look[1]
    b.fill(oval(px, py, iris, iris), BR[2], ball)
    b.fill(oval(px, py + 0.5, iris - 0.6, iris - 0.6), BR[3], ball)
    b.fill(oval(px, py, pupil, pupil), INK, ball)
    b.fill(oval(px - pupil * 0.36, py - pupil * 0.4, max(0.75, pupil * 0.36), max(0.75, pupil * 0.36)), WHITE, ball)
    if lid is not None:
        up = ball & (YY < y + lid)
        b.form(up, FUR[2:], 5, 0.1, soft=1)
        b.fill(ball & (YY >= y + lid) & (YY < y + lid + 2), INK)
    if cheek is not None:
        low = oval(x + cheek[0], y + cheek[1], rx * 1.4, ry)
        b.fill(ball & grow(grow(low)), INK)
        b.form(ball & low, FUR[2:], 5, 0.1, soft=1)


def arrow(b: Bust) -> None:
    """등에 박힌 화살"""
    shaft = b.strand([(59, 29), (61.6, 10)], [1.2, 1.2])
    b.sep(shaft, INK)
    b.fill(shaft, PA[2])
    b.line([(60, 29), (62.6, 10)], PA[0], shaft)
    for d, c in ((-1, RED[3]), (1, RED[2])):
        b.fill(area((61, 14, 1), (61 + d * 3.8, 11, 1), (62.4 + d * 3.4, 3, 1), (62.4, 5, 1)), c)
    b.line([(61, 14), (62, 5)], PA[2])
    for y in (6, 9):
        b.line([(65, y), (63, y + 2)], RED[1])
        b.line([(58, y), (60, y + 2)], RED[2])


def back(b: Bust) -> None:
    # 부채처럼 곧추선 등갈기
    ridge = [(60 - i * 2.6, 37 - 18 * math.sin(i * 0.16), 7.4 - i * 0.9, -16 + (i % 3) * 2.6, 3) for i in range(12)]
    tufts(b, ridge, MANE, INK, 0.22, 0.05)
    tufts(b, [(x - 1, y + 4, dx * 0.7, dy * 0.7, w) for x, y, dx, dy, w in ridge], MANE, MANE[1], 0.24, 0.05)
    body = area((20, 80, 1), (25, 52), (38, 25), (49, 20), (58, 27), (64, 42), (66, 54), (65, 80, 1))
    b.form(body, FUR, 16, -0.02, INK)
    coat(b, body, FUR, 78, 6, 4, 6)
    pat = area((49, 21), (55, 22), (60, 30), (63, 40), (62.6, 48, 1), (61, 43, 1), (58.6, 46, 1), (57, 39, 1), (54, 41, 1), (53, 33, 1), (49.6, 34, 1), (49, 27, 1))
    b.form(pat, MOSS, 5, 0.02, DI[0], soft=1)
    for x, y in ((52, 25), (56, 29), (59, 35), (56, 36), (60, 41)):
        b.px(LE[4], (x, y), (x + 1, y), (x, y + 1))
        b.px(LE[1], (x + 2, y + 1), (x + 1, y + 2), (x + 2, y + 2))
    arrow(b)


def long_tusk(b: Bust) -> None:
    """먼 쪽의 온전한 엄니. 코앞으로 크게 휘어 오른다"""
    t = b.strand([(25, 62), (13, 65.6), (7, 57), (5.8, 45), (11.4, 28)], [4, 4.8, 4.4, 3.5, 0.6])
    b.form(t, IV, 5, 0.1, INK, soft=2)


def stub(b: Bust, dy: float = 0) -> None:
    """가까운 쪽의 부러진 엄니"""
    keep = area(*((x, y + dy, 1) for x, y in ((24, 57), (27, 52), (29.4, 56), (32.4, 50), (35, 55.4), (38, 53), (46, 56), (46, 76), (22, 76))))
    m = b.strand([(42, 65 + dy), (34.6, 65 + dy), (31, 52 + dy)], [3, 4.6, 5]) & keep
    b.form(m, IV, 4, 0.14, INK, soft=1)
    # 부러진 단면의 누런 속
    b.line([(x, y + dy, 1) for x, y in ((27, 56), (29.4, 59), (32.4, 54.4), (35, 58.4), (37, 57))], PA[1], m)
    b.line([(x, y + dy, 1) for x, y in ((27, 57), (29.4, 60), (32.4, 55.4), (35, 59.4), (37, 58))], PA[3], m)


def ears(b: Bust) -> None:
    fe = area((30, 31, 1), (23.4, 25), (25, 13.4, 1), (32, 17), (38, 26, 1))
    b.form(fe, FAR, 5, 0.04, INK)
    ne = area((44, 32, 1), (45.4, 22), (57, 13.6, 1), (58, 26), (53, 37, 1))
    b.form(ne, FUR, 6, 0.0, INK)
    b.form(area((47, 31, 1), (49, 24), (55.6, 17, 1), (55, 26), (51.4, 34, 1)), SK[:3], 4, -0.06, clip=ne)


def skull(b: Bust) -> None:
    head = area((54, 36), (50, 25), (40, 20), (30, 24), (25, 34), (17, 43), (13, 49), (14, 59), (24, 63), (38, 64), (50, 60), (55, 48))
    b.form(head, FUR, 14, 0.14, INK)
    coat(b, head & (XX > 28), FUR, 24, 6.4, 9)
    # 콧등의 주름
    for x, y in ((21, 45), (24.6, 43.4), (28, 43)):
        b.line([(x, y), (x + 1.4, y + 4), (x + 0.6, y + 8)], DI[1], head)
        b.line([(x - 1, y), (x + 0.4, y + 4), (x - 0.4, y + 8)], DI[4], head)


def nose(b: Bust) -> None:
    disc = oval(15.6, 51.6, 5.8, 7.8, 8)
    b.form(disc, SNOUT, 6, -0.04, INK)
    b.fill(oval(13.4, 50, 1.4, 2.3, 8), INK)
    b.fill(oval(17.6, 51.6, 1.5, 2.5, 8), INK)


def ruff(b: Bust, dx: float = 0) -> None:
    """허옇게 센 볼털"""
    tufts(b, [(x + dx, y, *q) for x, y, *q in ((46, 42, 12, 4, 4), (47, 47, 9, 9, 4.4), (45, 53, 8, 12, 4.6), (41, 60, 6, 11, 4.4))], GREY, RO[0], 0.02)


def brows(b: Bust, dy: float) -> None:
    """가까운 눈 위로 길게 쓸린 센 눈썹"""
    for pts, w in (([(50, 26.6), (44, 24), (36, 25), (29, 28.4)], (1, 2.2, 1.9, 0.5)), ([(51, 27.6), (45, 25.6), (38, 26.6)], (1, 1.4, 0.5))):
        b.form(b.strand([(x, y + dy) for x, y in pts], w), GREY[1:], 2, 0.06, DI[0], soft=1)


def grin(b: Bust) -> None:
    """귀밑까지 벌어진 웃음"""
    maw = area((17, 59, 1), (28, 58), (41, 53), (52, 44, 1), (52, 54), (44, 63.4), (32, 67), (21, 65))
    b.sep(maw, INK)
    b.fill(maw, RED[0])
    b.form(oval(36, 67, 11, 5, -14), ROSE, 4, 0.1, clip=maw & (XX > 36), soft=1)
    # 윗니 한 줄
    lip = area((17, 57, 1), (28, 57), (41, 52), (53, 42, 1), (52, 50), (42, 58.6), (29, 63), (19, 62.4))
    b.fill(maw & grow(lip), INK)
    b.fill(maw & lip, IV[3])
    b.fill(maw & lip & ~np.roll(lip, -1, 0), IV[2])
    for x, top in ((22, 57), (26, 57), (41, 52), (45, 49), (49, 45)):
        b.line([(x, top), (x + 0.6, top + 9)], IV[0], maw & lip)
    b.line([(50, 41), (53.4, 43), (54, 47)], INK)


def forelock(b: Bust) -> None:
    tufts(b, [(44, 18, 4, 7, 2.4), (32, 20, -3, 6, 2.2), (41, 17, 2, 8, 2.4), (35, 18, -2, 8, 2.4), (38, 16.6, 0, 9, 2.4)], MANE, MANE[0], 0.24, 0.04)


def normal() -> Bust:
    b = Torn((13, 24, 43, 60), (4, -3, 1, 4, -2), 6, 1)
    back(b)
    ears(b)
    # 콧등 너머로 솟은 먼 눈
    b.form(oval(22.6, 33.4, 9, 9.6), FAR, 6, 0.06, INK)
    long_tusk(b)
    jaw = area((18, 60, 1), (30, 59), (48, 57, 1), (46, 65), (34, 70.4), (21, 68))
    b.form(jaw, FUR[:4], 6, 0.0, INK)
    skull(b)
    ruff(b)
    nose(b)
    stub(b)
    forelock(b)
    eye(b, 22.6, 32.6, 6.8, 7.4, (2.4, -2.6), 3.2, 1.7)
    eye(b, 39, 34.6, 7.8, 7, (-3.4, 1.8), 3.8, 2.4, -2.4)
    brows(b, 1)
    b.holes = [(59, 49, 8, 8)]
    return b


def late() -> Bust:
    b = Torn((13, 43), (1, 0, 1), 3, None)
    back(b)
    # 뚫렸던 자리에 한 점 어긋나게 돌아와 박힌 조각
    b.fill((abs(XX - 61) <= 4) & (abs(YY - 60) <= 4), INK)
    b.form((abs(XX - 60.5) <= 3.5) & (abs(YY - 59.5) <= 3.5), FUR[1:4], 5, 0.1, soft=1)
    ears(b)
    b.form(oval(22.6, 32.4, 9, 9.6), FAR, 6, 0.06, INK)
    long_tusk(b)
    skull(b)
    ruff(b, 6)
    jaw = area((17, 60, 1), (30, 62), (54, 47, 1), (54, 60), (44, 70), (32, 73), (20, 71))
    b.form(jaw, FUR, 6, 0.0, INK)
    grin(b)
    b.form(oval(48, 41, 4.4, 2.6, -20), ROSE[1:], 3, 0.1, soft=1)
    nose(b)
    stub(b, 4)
    chin = area((20, 67, 1), (31, 68.6), (43, 64.6), (53, 54, 1), (54, 62), (45, 72), (32, 80), (20, 78))
    b.form(chin, FUR, 7, 0.06, INK)
    forelock(b)
    eye(b, 22.6, 31.6, 6.8, 7.4, (-1.6, -0.6), 4.4, 3.2, cheek=(1, 10.6))
    eye(b, 39, 33, 7.8, 7.6, (-2, -0.6), 4.8, 3.6, cheek=(1, 11))
    brows(b, -3)
    return b


if __name__ == "__main__":
    put("xtusk", [("normal", normal), ("late", late)], book="faces_blankfield")
