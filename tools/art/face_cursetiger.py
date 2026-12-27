"""저주에 걸린 호랑이의 대화창 얼굴.

실행: python3 tools/art/face_cursetiger.py [--preview 폴더]
결과: public/assets/face_cursetiger.png(72x72, normal·sane), sheets/faces_shrine.json
색과 장식은 몸 그림(tiger_cursetiger.py의 첫 줄과 제정신이 든 셋째 줄)을 따른다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np
from PIL import Image

from faces_boss import BL, BR, HA, IV, LA, P, RED, RO, ROSE, WHITE, XX, YY, Bust, Mask, area, curve, grow, oval, put
from pix import INK, Cv, rgba

Turn = Callable[..., tuple[float, ...]]
Pts = Sequence[Sequence[float]]
PUR = P["purple"]
FUR = [BR[0], BR[1], BR[2], BR[3]]
PALE = [IV[0], IV[1], IV[2], IV[3]]
JEO = [PUR[0], PUR[1], PUR[2], PUR[3]]
SCARF = P["steel"][1:]
WOOD = [LA[0], LA[1], LA[2], LA[3]]
NOSE = [RED[0], ROSE[0], ROSE[1], ROSE[2]]

# 이마의 줄무늬가 저주에 뒤틀린 꼴과 풀린 꼴
BROW = [
    ".KKKKKKKKK..",
    ".....KK...K.",
    "..KKKKKKKK..",
    "K....KK.....",
    ".K..KK...KKK",
    "..KKKKKKKK..",
    "......K.....",
]
CALM = [
    "KKK......KKK",
    "..KKKKKKKK..",
    "............",
    ".KKK....KKK.",
    "...KKKKKK...",
    "............",
    "....KKKK....",
]

# K 먹선과 눈동자, o O 눈꺼풀, r R 붉은 눈, b B 갈색 눈, w v 흰자, h 반짝임
EYE = {"K": INK, "o": BR[2], "O": BR[1], "r": RED[3], "R": RED[2], "b": LA[4], "B": LA[2], "w": WHITE, "v": IV[2], "h": WHITE}
SLY = [
    "....KKKKKKK...",
    "..KKoooooOOKK.",
    ".KooooooooOOOK",
    "KKKKKKKKKKKKKK",
    "KRRKKKRwwwwwKK",
    "KRKKhKRwwwwvK.",
    "KrRKKKRwwwvvK.",
    ".KrrRRwwwvKK..",
    "..KKKKKKKK....",
]
SLY_FAR = [
    "..KKKKK..",
    ".KooooOK.",
    "KooooooOK",
    "KKKKKKKKK",
    "KRKKRwwKK",
    "KKhKRwwK.",
    "KRKKRwvK.",
    ".KrRwvK..",
    "..KKKK...",
]
LOST = [
    "....KKKKKK....",
    "..KKwwwwwwKK..",
    ".KwwwwwwwwwwK.",
    ".KwwwwwwwwwwK.",
    "KwwwwwwwwwwwwK",
    "KwwwwwwwwwwwwK",
    "KwbbbbwwwwwwvK",
    "KbbKKbbwwwwwvK",
    "KbKKhKbwwwwvvK",
    ".KKKKKbwwwvvK.",
    ".KBKKBBwwvvvK.",
    "..KBBBvvvvKK..",
    "....KKKKKK....",
]
LOST_FAR = [
    "...KKKK...",
    ".KKwwwwKK.",
    ".KwwwwwwK.",
    "KwwwwwwwwK",
    "KwwwwwwwwK",
    "KbbbbwwwwK",
    "KbKKbbwwvK",
    "KKKhKbwwvK",
    ".KKKKbwvK.",
    ".KBBBBvvK.",
    "..KKKKKK..",
]
SWEAT = ["..b..", "..b..", ".bbb.", ".bbb.", "wlbbb", "wlbbb", "blbbb", ".bbb."]


class Whisked(Bust):
    """흰 수염은 외곽선을 두른 뒤에 긋는다. 먼저 그으면 먹선이 붙어 굵어진다"""

    def __init__(self) -> None:
        super().__init__()
        self.hairs: list[Pts] = []

    def dust(self, top: int = 0) -> None:
        """먹선 사이에 갇혀 홀로 남은 점을 먹으로 메운다. top 줄부터 아래만 본다"""
        ink = self.on & (self.a[:, :, :3] == np.array(rgba(INK)[:3], np.uint8)).all(-1)
        p = np.pad(ink, 1)
        self.fill(p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:] & (YY >= top), INK, self.on)

    def done(self) -> Cv:
        over = Bust()
        for h in self.hairs:
            over.line(h, WHITE)
        self.a[:, [0, -1]] = 0  # 칸 끝에 외곽선이 설 자리를 비운다
        cv = super().done()
        cv.im.alpha_composite(Image.fromarray(over.a, "RGBA"))
        return cv


def turn(deg: float, cx: float, cy: float, dx: float = 0, dy: float = 0) -> Turn:
    """(cx, cy) 둘레로 기울이고 옮기는 자리바꿈. 셋째 값은 그대로 넘긴다"""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return lambda x, y, *q: (cx + dx + (x - cx) * c - (y - cy) * s, cy + dy + (x - cx) * s + (y - cy) * c, *q)


def spot(p: Sequence[float]) -> tuple[int, int]:
    return math.floor(p[0] + 0.5), math.floor(p[1] + 0.5)


# ---------------------------------------------------------------- 옷과 장식
def rope(b: Bust, pts: Pts, w: float = 2.4) -> None:
    """검은 밧줄. 꼰 마디마다 밝은 점을 비스듬히 찍는다"""
    m = b.form(b.strand(pts, [w, w]), HA[1:3], w, 0, INK, soft=1)
    s = curve(pts, n=30)
    gone = 0.0
    for p, q in zip(s, s[1:]):
        gone += math.hypot(*(q - p))
        if gone >= 4.4:
            gone = 0
            u = (q - p) / math.hypot(*(q - p))
            for t, ahead, c in (*((k / 2, 0, HA[0]) for k in range(-5, 6)), (-0.8, 2, RO[4]), (0, 2, RO[4])):
                x, y = spot((q[0] - u[1] * t + u[0] * (t * 0.8 + ahead), q[1] + u[0] * t + u[1] * (t * 0.8 + ahead)))
                if 0 <= x < 72 and 0 <= y < 72 and m[y, x]:
                    b.px(c, (x, y))


def talisman(b: Bust, x: float, y: float, rot: float, w: float = 10, ln: float = 18) -> None:
    """붉은 부적. (x, y)는 윗변 가운데. 획은 좌우가 같은 무늬일 뿐 글자가 아니다"""
    h = turn(rot, 0, 0, x, y)
    u = w / 2
    m = area(h(-u, 0, 1), h(u, 0, 1), h(u, ln, 1), h(-u, ln, 1))
    b.sep(m, INK)
    b.fill(m, RED[2])
    b.fill(m & ~np.roll(m, 1, 1), RED[3])
    b.fill(m & (~np.roll(m, -1, 1) | ~np.roll(m, -1, 0)), RED[1])
    for way in ([(-3, 2.4), (0, 4.6), (3, 2.4)], [(0, 6.4, 1), (3, 9, 1), (0, 11.6, 1), (-3, 9, 1), (0, 6.4, 1)], [(-3, 15.4), (0, 13.4), (3, 15.4)]):
        b.line([h(*q) for q in way], INK, m)
    b.px(INK, spot(h(0, 9)))


def bloom(b: Bust, m: Mask, *spots: Sequence[float]) -> None:
    """수건의 자잘한 꽃무늬"""
    for p in spots:
        x, y = spot(p)
        for dx, dy in ((0, -1), (-1, 0), (1, 0), (0, 1)):
            if 0 <= x + dx < 72 and 0 <= y + dy < 72 and m[y + dy, x + dx]:
                b.px(ROSE[1], (x + dx, y + dy))
        b.px(BR[3], (x, y))


def mask(b: Bust, x: float, y: float, rot: float, awake: bool) -> None:
    """옻칠한 나무 탈. 위아래로 두 쌍의 눈이 났다. 저주가 풀리면 눈빛이 꺼진다"""
    h = turn(rot, 0, 0, x, y)
    m = area(*(h(*q) for q in ((-12, -12), (0, -15.4), (12, -12), (13.2, 0), (9, 11.6), (0, 16.4), (-9, 11.6), (-13.2, 0))))
    b.form(m, WOOD, 7, 0.08, INK)
    for way in ([(-10.4, -4), (-9.6, 4), (-7, 9)], [(10.6, -6), (10, 2), (7.6, 9)], [(-2.6, -14), (-2, -10)]):
        b.line([h(*q) for q in way], WOOD[0], m)
    for s in (-1, 1):
        b.form(b.strand([h(s * 1.8, -10), h(s * 6, -12.6), h(s * 10.4, -9.8)], [1, 1.7, 0.8]), IV[1:], 2, 0.2, WOOD[0], clip=m, soft=1)
    b.form(b.strand([h(0, -5.6), h(0, 5.4)], [1.3, 2.6]), WOOD[1:], 2.6, 0.2, WOOD[0], soft=1)
    ring, ball = (BR[2], BR[3]) if awake else (HA[1], HA[2])
    for s in (-1, 1):
        for v, r in ((-5.8, 3.7), (2.2, 3.2)):
            cx, cy = spot(h(s * 6.1, v))
            b.fill(oval(cx, cy, r + 0.9, r + 0.7), INK, m)
            b.fill(oval(cx, cy, r, r - 0.3), ring, m)
            b.fill(oval(cx - 0.5, cy - 0.5, r - 0.8, r - 1.1), ball, m)
            b.px(INK, (cx - 1, cy), (cx, cy), (cx - 1, cy + 1), (cx, cy + 1))
            b.px(WHITE if awake else HA[3], (cx - 1, cy - 1))
    jaw = area(*(h(*q) for q in ((-7, 7.6, 1), (0, 9), (7, 7.6, 1), (4.4, 12), (0, 13.4), (-4.4, 12))))
    b.fill(jaw, INK)
    for i in (-4, -1.4, 1.2, 3.8):
        b.fill(b.strand([h(i, 9.4), h(i, 11.2)], [0.9, 0.8]), IV[3] if i < 1 else IV[2], jaw)


# ---------------------------------------------------------------- 머리
def ear(b: Bust, x: float, y: float, r: float, flat: float = 0.96, rot: float = 0) -> None:
    b.form(oval(x, y, r, r * flat, rot), [HA[0], HA[1], HA[2]], r, 0.06, INK)
    b.form(oval(x - 0.6, y + 1.8, r * 0.62, r * flat * 0.62, rot), ROSE, r * 0.7, -0.05, soft=1)


def tooth(b: Bust, h: Turn, x: float, y: float, w: float, ln: float) -> None:
    """송곳니. ln이 음수면 위로 솟는다"""
    m = area(h(x - w / 2, y, 1), h(x + w / 2, y, 1), h(x + w / 3, y + ln * 0.55), h(x - 0.4, y + ln, 1), h(x - w / 2.2, y + ln * 0.55))
    b.sep(m, INK)
    b.fill(m, WHITE)
    b.fill(m & (XX > h(x, y)[0] + w * 0.16), IV[2])


def grin(b: Bust, h: Turn) -> None:
    """귀밑까지 찢어진 웃음. 윗니와 아랫니를 맞물렸다"""
    m = area(*(h(*q) for q in ((4.4, 47, 1), (11, 51.4), (19, 50), (28, 52), (37, 49.4), (45, 44, 1), (44, 53), (37.6, 59), (26, 62), (16, 61.6), (8.4, 57))))
    b.fill(m, INK)
    teeth = m & ~grow(~m)
    b.fill(teeth, IV[3])
    bite = curve([h(4, 51.6), h(12, 56), h(22, 57), h(33, 56), h(40, 53), h(47, 46)])
    low = YY > np.interp(XX, bite[:, 0], bite[:, 1])
    b.fill(teeth & low, IV[2])
    for x in range(8, 41, 4):
        lean = (x - 22) * 0.06
        b.line([h(x + lean, 44), h(x, 56), h(x - lean, 64)], IV[0], teeth)
    b.line(bite, INK, teeth)
    tooth(b, h, 11, 50.6, 4.6, 9)
    tooth(b, h, 31, 51, 5.4, 10)
    b.line([h(*q) for q in ((45, 44), (46.8, 41.6), (46.6, 39.6))], INK)


def agape(b: Bust, h: Turn) -> None:
    """입꼬리가 처진 채 반쯤 벌어진 입"""
    m = area(*(h(*q) for q in ((13.6, 53), (19.4, 50.4), (26, 53), (26, 58), (20, 61), (14, 58.4))))
    b.fill(m, RED[0])
    b.form(oval(*h(19.6, 59.6), 5, 2.8), ROSE[1:], 3, 0.1, clip=m, soft=1)
    b.sep(m, INK)
    b.line([h(*q) for q in ((5, 54), (9, 51.6), (13, 51.8), (19.4, 49.6), (26, 51.8), (32, 52), (38, 55))], INK)


def head(b: Whisked, h: Turn, cursed: bool) -> None:
    # 볼털
    ruff = np.zeros_like(b.on)
    for way, w, ramp in (
        ([(46, 37), (56, 40), (63, 41)], 6.4, FUR), ([(8, 42), (4, 46), (2, 48)], 4, FUR),
        ([(44, 44), (54, 48), (62, 51)], 5.6, PALE), ([(40, 50), (49, 57), (55, 61)], 5.4, PALE), ([(34, 54), (40, 61), (43, 67)], 5, PALE),
        ([(11, 48), (6, 53), (3, 56)], 4, PALE),
    ):
        ruff |= b.form(b.strand([h(*q) for q in way], [w, w * 0.78, 0.5]), ramp, 5, 0.1, ramp[0], soft=2)
    b.sep(ruff, INK)
    skull = area(*(h(*q) for q in ((5.2, 38), (8, 27), (16, 19), (29, 16), (43, 19), (53, 28), (54.6, 39), (49, 50), (34, 57), (14, 53))))
    b.form(skull, FUR, 15, 0.1, INK)
    b.form(oval(*h(40, 48), 16, 10), PALE, 9, 0.14, clip=skull)
    for way, w in (
        ([(57, 27), (51, 29), (47, 27)], 1.5), ([(60, 38), (54, 37), (49, 34)], 1.4), ([(61, 47), (56, 46), (50, 43)], 1.3),
        ([(3, 26), (10, 25.4), (13, 23)], 1.2), ([(4, 34), (7.6, 36), (10.4, 35)], 1.3), ([(4, 42), (7, 43), (9, 42)], 1.2),
    ):
        b.fill(b.strand([h(*p) for p in way], [w, w * 0.85, 0.4]), INK, skull | ruff)
    # 눈 둘레의 흰 털
    b.form(oval(*h(38, 32), 10.4, 9), PALE[1:], 8, 0.12, clip=skull)
    b.form(oval(*h(12, 33.4), 6.4, 8), PALE[1:], 6, 0.12, clip=skull)
    # 턱과 주둥이
    b.form(oval(*h(21, 56), 15 if cursed else 13, 9.4 if cursed else 8), PALE, 8, 0, INK)
    b.form(oval(*h(13, 46), 9.8, 7.4), PALE, 7, 0.2, IV[0])
    b.form(oval(*h(29.4, 46.6), 12.4, 8), PALE, 8, 0.2, IV[0])
    (grin if cursed else agape)(b, h)
    for x, y in ((8, 45), (10.6, 47.6), (7, 48), (32, 46), (35.4, 48), (37, 45)):
        b.px(HA[2], spot(h(x, y)))
    # 콧등과 코
    b.form(b.strand([h(23, 24), h(20.6, 38)], [4.2, 5.2]), FUR, 5, 0.16, soft=2)
    if cursed:  # 으르렁거려 콧등에 잡힌 주름
        for y in (32.4, 35.4):
            b.line([h(16.6, y), h(20.6, y + 1.4), h(25.4, y - 0.4)], FUR[0])
    nose = area(*(h(*q) for q in ((12.2, 40), (15, 37.2), (20, 36.4), (25.4, 37.2), (28, 40), (24.4, 44), (19.8, 46), (15.2, 44))))
    b.form(nose, NOSE, 6, 0.2, INK)
    for x in (16, 23):
        b.fill(oval(*h(x, 42), 1.8, 0.9), INK, nose)
    b.line([h(19.6, 46), h(19.4, 49)], INK)


def eyes(b: Bust, h: Turn, near: tuple[Sequence[str], float, float], far: tuple[Sequence[str], float, float]) -> None:
    for rows, x, y in (near, far):
        b.grid(*spot(h(x, y)), rows, EYE)


# ---------------------------------------------------------------- 표정
def normal() -> Bust:
    b = Whisked()
    h = turn(0, 5, 64, 2, -1)
    # 굽은 등과 저고리
    b.form(area((1, 76, 1), (4, 67), (14, 62), (30, 62), (34, 76, 1)), JEO[:3], 10, 0, INK)
    hump = area((30, 76, 1), (36, 60), (48, 46), (60, 45), (68, 54), (70, 64), (70, 76, 1))
    b.form(hump, JEO, 14, 0.04, INK)
    # 머리를 싸맨 수건의 뒤쪽
    back = area((12, 40), (18, 22), (32, 14), (48, 16), (59, 28), (61, 44), (54, 60), (40, 67), (20, 66), (8, 56))
    b.form(back, SCARF, 10, -0.05, INK)
    ear(b, *h(12, 13), 7)
    ear(b, *h(36, 10.6), 8)
    head(b, h, True)
    b.grid(*spot(h(17, 22.6)), BROW, {"K": INK})
    eyes(b, h, (SLY, 30, 27), (SLY_FAR, 6, 28))
    # 이마를 덮은 수건
    front = area(*(h(*q) for q in ((3, 37, 1), (5, 26), (14, 14), (30, 9.6), (46, 13), (57, 27), (54, 30), (44, 21.6), (29, 18.6), (15, 22), (8, 30))))
    b.form(front, SCARF, 6, 0.02, INK)
    for x, top, low in ((22, 10, 20), (37, 10, 21)):  # 접힌 주름
        b.line([h(x, top), h(x + 1, low)], SCARF[0], front)
        b.line([h(x + 1, top), h(x + 2, low)], SCARF[3], front)
    bloom(b, front, *(h(*q) for q in ((7, 26), (17, 17), (29, 13.6))))
    mask(b, 57, 21, 10, True)
    rope(b, [(74, 55), (62, 63), (46, 68), (30, 74)])
    talisman(b, 60, 56, -8)
    b.dust(40)
    b.hairs = [[h(*q) for q in w] for w in ([(37, 44), (45, 42.6), (54, 43.6)], [(37, 47), (45, 48), (53, 51)],[(4, 45), (1, 44), (-1, 44.6)])]
    return b


def pad(b: Bust, x: float, y: float) -> None:
    """들여다보는 앞발바닥. (x, y)는 손바닥 가운데"""
    b.form(b.strand([(x + 2, y + 16), (x + 1, y + 2)], [8, 7.6]), FUR, 8, 0, INK)
    toes = ((-7.6, -3.4, 3.8), (-3.4, -9, 4), (3.4, -9.4, 4), (8, -4, 3.8))
    for dx, dy, r in toes:
        b.form(oval(x + dx, y + dy, r, r + 0.4), FUR, r, 0.1, INK, soft=1)
    b.form(oval(x, y + 1, 9, 8), FUR, 8, 0.1)
    for dx, dy, r in toes:
        b.form(oval(x + dx * 0.98, y + dy + 0.2, r * 0.6, r * 0.66), ROSE, 2.4, 0.15, soft=1)
    b.form(area((x - 5.4, y + 4), (x - 3, y - 1), (x, y - 2.6), (x + 3.4, y - 1), (x + 5.8, y + 4), (x + 2.6, y + 6), (x - 2.4, y + 6)), ROSE, 4, 0.1, BR[1], soft=1)


def sane() -> Bust:
    b = Whisked()
    h = turn(-3, 5, 64, 4, 1)
    b.form(area((8, 76, 1), (12, 66), (24, 60), (40, 62), (44, 76, 1)), JEO[:3], 10, -0.05, INK)
    back = area((34, 76, 1), (42, 63), (54, 55), (64, 58), (70, 66), (70, 76, 1))
    b.form(back, JEO, 11, 0.06, INK)
    # 목으로 흘러내린 수건
    fall = area((14, 58), (32, 54), (54, 46), (64, 50), (62, 60), (50, 68), (34, 71), (18, 67))
    b.form(fall, SCARF, 8, -0.04, INK)
    bloom(b, fall, (60, 55), (53, 63), (44, 67))
    mask(b, 58, 19, 38, False)
    ear(b, *h(12, 16), 7)
    ear(b, *h(35.6, 13), 8)
    head(b, h, False)
    b.grid(*spot(h(17, 21)), CALM, {"K": INK})
    eyes(b, h, (LOST, 31, 25), (LOST_FAR, 6, 27))
    pad(b, 11, 63)
    b.grid(2, 7, SWEAT, {"b": BL[3], "l": BL[4], "w": WHITE})
    # 영문을 몰라 치켜 올라간 눈썹
    for way in ([(32, 23), (38, 20), (46, 23)], [(6, 26), (9, 22.6), (14, 22.4)]):
        b.form(b.strand([h(*q) for q in way], [1, 1.8, 1]), IV[1:], 2, 0.1, INK, soft=1)
    b.dust(40)
    b.hairs = [[h(*q) for q in w] for w in ([(37, 44), (45, 42.6), (54, 43.6)], [(37, 47), (45, 48), (53, 51)])]
    return b


def main() -> None:
    put("cursetiger", [("normal", normal), ("sane", sane)], book="faces_shrine")


if __name__ == "__main__":
    main()
