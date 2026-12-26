"""애꾸 늑대의 대화창 얼굴.

실행: python3 tools/art/face_oneeye.py [--preview 폴더]
결과: public/assets/face_oneeye.png(72x72, normal·lonely), sheets/faces_wolfden.json
색과 장식은 몸 그림(den_wolfden.py의 애꾸 늑대)을 따른다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence

from faces_boss import BR, DI, HA, IV, LA, PA, ROSE, ST, TE, WHITE, XX, YY, Bust, Mask, Ramp, area, oval, put, tufts
from pix import INK

Turn = Callable[..., tuple[float, ...]]
GRIZ = ST  # 늙어 희끗한 털
GRIZ_FAR = [ST[0], ST[0], ST[1], ST[2]]
FROST = [IV[1], IV[2], IV[3], WHITE]  # 주둥이와 눈썹과 수염
BEAR = [HA[0], DI[0], DI[1], DI[2], DI[3]]
WOOL = [PA[1], PA[2], PA[3]]
HIDE = [HA[0], LA[0], LA[1], LA[2]]  # 안대
SILVER = [ST[1], ST[2], ST[3], WHITE]


def turn(deg: float, cx: float, cy: float, dy: float = 0) -> Turn:
    """고개를 (cx, cy) 둘레로 기울이는 자리바꿈. 셋째 값은 그대로 넘긴다"""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return lambda x, y, *k: (cx + (x - cx) * c - (y - cy) * s, cy + dy + (x - cx) * s + (y - cy) * c, *k)


def fur(b: Bust, m: Mask, ramp: Ramp, spots: Sequence[tuple[float, float, float, float, int]]) -> None:
    """(x, y, 결의 dx, dy, 밝기 단계) 털결을 짧게 긋는다"""
    for x, y, dx, dy, d in spots:
        b.step(b.strand([(x, y), (x + dx, y + dy)], [0.55, 0.55]), ramp, d, m)


def bell(b: Bust, x: int, y: int, r: float, ramp: Ramp, cow: bool = False) -> None:
    """빼앗은 방울. (x, y)는 몸통 가운데"""
    b.form(b.strand([(x, y - r - 1.6), (x, y - r + 0.6)], [1.4, 1.4]), ramp[1:], 2, 0.1, INK, soft=1)
    if cow:
        m = area((x - r * 0.6, y - r, 1), (x + r * 0.6, y - r, 1), (x + r, y + r, 1), (x - r, y + r, 1))
        b.form(m, ramp, 4, 0.08, INK, soft=1)
        return
    m = b.form(oval(x, y, r, r), ramp, r, 0.1, INK)
    b.line([(x - r, y + 1), (x + r, y + 1)], ramp[0], m)
    b.px(INK, (x, y + 2), (x, y + 3), (x - 1, y + 2))
    b.px(WHITE, (x - 2, y - 3), (x - 3, y - 2), (x - 2, y - 2))


def bear(b: Bust, x: int, y: int) -> None:
    """어깨에 걸친 곰 머리. 눈은 실로 꿰맸다"""
    for s in (-1, 1):
        b.form(oval(x + s * 6, y - 7.4, 3.4, 3.4), BEAR[1:], 4, 0.1, INK, soft=1)
        b.fill(oval(x + s * 6, y - 7.4, 1.6, 1.6), DI[4])
    m = b.form(oval(x, y, 9.6, 8.6), BEAR, 9, 0.2, INK)
    for s in (-1, 1):
        t = b.strand([(x + s * 4, y + 8), (x + s * 4.2, y + 12)], [1.2, 0.5])
        b.sep(t, INK)
        b.fill(t, IV[3])
    fur(b, m, BEAR, [(x - 4, y - 7, -1, 2, 1), (x + 1, y - 7, 0, 2, -1), (x + 5, y - 6, 1, 2, 1), (x - 8, y + 1, 0, 2, -1)])
    b.form(oval(x, y + 5, 5.4, 4.4), WOOL, 5, 0.05, INK)
    b.grid(x - 2, y + 1, ["KhhhK", "KKKKK", ".KKK.", "..K..", "..K.."], {"K": INK, "h": HA[1]})
    for s in (-1, 1):
        b.grid(x + s * 5 - 1, y - 3, ["p.p", ".p.", "p.p"], {"p": PA[3]})


def cloak(b: Bust) -> None:
    """등을 덮은 곰 가죽. 머리 뒤로 산처럼 솟는다"""
    hump = area((34, 74, 1), (38, 50), (44, 26), (53, 16), (61, 17.4), (66.4, 27), (69, 42), (69.6, 58), (69.6, 74, 1))
    # 등줄기의 누운 털
    tufts(b, [(49, 18, 9, -4, 3), (54, 16, 9, 0, 3), (59, 18, 7.6, 4, 3), (62.4, 23, 5.4, 7, 3)], BEAR[1:], INK, 0.08)
    b.form(hump, BEAR, 9, 0.06, INK)
    # 겹겹이 누운 털끝. 갈기 사이로 보이는 자리에만 둔다
    for x, y in ((62, 24), (63, 38)):
        b.line([(x, y), (x + 3, y + 5), (x + 5, y + 2)], DI[0], hump)
        b.line([(x, y - 1), (x + 3, y + 4)], DI[3], hump)


def chest(b: Bust) -> None:
    m = area((9, 74, 1), (13, 62), (20, 52), (34, 48), (46, 54), (50, 74, 1))
    b.form(m, GRIZ[:4], 14, -0.06, INK)


def bells(b: Bust) -> None:
    """가죽끈에 꿴 방울"""
    m = b.form(b.strand([(12.6, 60), (21, 63), (34, 64), (47, 56)], [1.6] * 4), LA[1:4], 2, 0.1, INK, soft=1)
    b.fill(m & ((XX - YY * 0.4) % 5 < 1), LA[1])
    bell(b, 12, 66, 4, SILVER)
    bell(b, 32, 69, 4, TE, True)
    bell(b, 23, 67, 5, BR)
    bell(b, 42, 66, 5.4, BR)


def eye(b: Bust, x: int, y: int, sad: bool) -> None:
    leg = {"K": INK, "y": BR[3], "o": BR[2], "w": WHITE, "f": GRIZ[3], "F": GRIZ[4], "d": GRIZ[2]}
    if sad:  # 먼 데를 올려다보는 눈
        b.grid(x, y, [
            "...KKKKK.....",
            ".KKKKKKKKK...",
            "KKyKKKKyyKKK.",
            "KyKwwKKKyyyKK",
            "KyKwwKKKyyyoK",
            "KyKKKKwKyyoK.",
            ".KyKKKKyyoK..",
            "..KooyyooKd..",
            "...KKKKKKd...",
        ], leg)
    else:  # 느긋하게 반쯤 감고 재는 눈
        b.grid(x, y, [
            ".fFFFFFfff...",
            "FFFFFfffffdd.",
            "KKKKKKKffffdK",
            "KKKKKKKKKKKKK",
            ".KyKwwKyyyyKK",
            ".KyKwKKyyyoK.",
            "..KoKKyyooK..",
            "...KKKKKKK...",
            "....fddd.....",
        ], leg)


def wolf(mood: str) -> Bust:
    b = Bust()
    sad = mood == "lonely"
    h = turn(9, 44, 40, 1) if sad else turn(0, 44, 40)

    def at(*pts: Sequence[float]) -> list[tuple[float, ...]]:
        return [h(*q) for q in pts]

    def dot(x: float, y: float) -> tuple[int, int]:
        p = h(x, y)
        return round(p[0]), round(p[1])

    def hair(items: Sequence[tuple[float, float, float, float, float]], ramp: Ramp, edge: str | None, bias: float = 0, bend: float = 0.1) -> None:
        """머리를 따라 도는 털 뭉치. 쓸쓸하면 끝이 처진다"""
        out = []
        for x, y, dx, dy, w in items:
            p, q = h(x, y), h(x + dx, y + dy)
            out.append((p[0], p[1], (q[0] - p[0]) * (0.8 if sad else 1), q[1] - p[1] + (5 if sad else 0), w))
        tufts(b, out, ramp, edge, bias, bend)

    cloak(b)
    chest(b)
    bear(b, 60, 59)
    # 뒷갈기
    hair([(53, 22, 8.4, -8, 3.8), (55, 28, 9, -3, 4.2), (55, 34, 9, 2, 4.4), (52, 40, 9, 6, 4.4), (46, 44, 6, 10, 4.6), (40, 46, 3, 13, 4.6)], GRIZ[:4], INK, 0.08)

    # 귀
    if sad:
        far = area(*at((31, 13, 1), (21, 9), (8.6, 19, 1), (17, 19.4), (26, 21, 1)))
        fold = area(*at((26, 15, 1), (20, 13), (13, 17.4, 1), (23, 17.6, 1)))
        near = area(*at((46, 13, 1), (55, 9), (62, 12), (68, 20, 1), (61, 20.6, 1), (61, 25, 1), (53, 25, 1)))
        inner = area(*at((51, 15, 1), (56, 12.6), (60, 14.4), (63, 18.4, 1), (57, 18.6, 1), (56, 22, 1)))
    else:
        far = area(*at((22, 22, 1), (19, 12), (18, 2.6, 1), (28, 9), (35, 17, 1)))
        fold = area(*at((23.6, 18, 1), (21, 8, 1), (28.6, 15, 1)))
        near = area(*at((41, 15, 1), (45, 8), (50, 1.2, 1), (53.6, 7), (52, 9.4, 1), (57, 11, 1), (58, 23, 1)))
        inner = area(*at((45.6, 15, 1), (49.4, 5.4, 1), (50.6, 11), (54, 19, 1)))
    b.form(far, GRIZ_FAR, 5, 0, INK, soft=1)
    b.fill(fold, HA[1], far)
    b.form(near, GRIZ, 6, 0.06, INK)
    b.sep(inner, GRIZ[1], near)
    b.form(inner, ROSE[:2], 4, -0.2, clip=near, soft=1)

    # 머리
    skull = area(*at((21, 28), (24, 19), (34, 13.6), (46, 13.4), (55, 19), (58, 30), (55, 41), (46, 48), (34, 50), (24, 45)))
    b.form(skull, GRIZ, 13, 0.12, INK)
    fur(b, skull, GRIZ, [(*h(x, y), 1.6, 3, d) for x, y, d in ((34, 15, -1), (40, 14, 1), (45, 16, -1), (50, 17, 1), (38, 18, 1), (53, 22, -1), (55, 28, 1))])
    # 볼에서 턱으로 흐르는 털
    hair([(51, 33, 8.6, 5, 3.6), (49, 37, 6.4, 9, 3.8), (43, 41, 4, 12, 3.8), (36, 44, 1, 12, 3.6)], GRIZ, INK, 0.12)
    hair([(47, 35, 7, 8, 3), (42, 40, 4, 9, 3)], GRIZ[1:], GRIZ[1], 0.12)
    bells(b)
    # 턱수염
    for x, y, ex, ey, w in ((28, 46, 28, 57, 3), (12, 45, 9.6, 54, 2.6), (22.6, 47, 23, 58, 3.4), (16.6, 47, 16, 63, 3.6)):
        p, q = h(x, y), h(ex, ey)
        m = b.form(b.strand([p, ((p[0] + q[0]) / 2 + 0.8, (p[1] + q[1]) / 2), q], [w, w, 0.5]), FROST, 3, 0.02, INK, soft=1)
        b.line([(p[0] + 0.8, p[1] + 2), (q[0] + 0.6, q[1] - 3)], IV[1], m)

    # 주둥이
    muz = area(*at((38, 31), (26, 30), (14, 32), (5, 34.4), (3.6, 40), (7, 44), (18, 47.6), (31, 49), (42, 45), (46, 37)))
    b.form(muz, FROST, 9, 0.1, INK)
    lip = at((8, 42), (18, 43.4), (28, 44), (36, 48)) if sad else at((8, 42), (18, 44.6), (29, 44.4), (37, 40.6), (42.6, 32.6))
    # 아랫입술 밑의 그늘
    under = area(*[(x, y, 1) for x, y, *_ in lip], h(48, 40, 1), h(44, 54, 1), h(4, 52, 1))
    b.step(under, FROST, -1, muz)
    top = area(*at((40, 25), (30, 26), (20, 30), (8, 33), (10, 35.6), (22, 35), (32, 35), (40, 33)))
    b.form(top, GRIZ[1:], 5, 0.1, clip=muz | skull)
    b.px(IV[0], dot(13, 39.4), dot(17, 41), dot(20, 38.6))
    # 콧잔등의 묵은 흉터
    for p in ([(17, 29.6), (23, 38)], [(23, 29.4), (16, 37)]):
        q = at(*p)
        b.line([(x + 1, y) for x, y in q], ROSE[1], muz)
        b.line(q, ROSE[2], muz)
    # 코
    nx, ny = h(6.8, 34)
    b.form(oval(nx, ny, 4.8, 4.2), [INK, HA[0], HA[1], HA[2]], 5, 0, INK)
    cx, cy = round(nx), round(ny)
    b.px(ST[4], (cx - 2, cy - 2), (cx - 1, cy - 2), (cx - 2, cy - 1))

    # 입
    b.line(lip, INK)
    if sad:
        teeth = ((16, 44, 2.6, 4),)
    else:
        b.line([(x, y + 1) for x, y in lip[1:]], INK)
        b.line(at((40, 32.4), (43, 31.6), (45, 33)), INK)
        teeth = ((15, 45, 3.4, 6), (28, 45.4, 3, 5))
    for x, y, w, n in teeth:
        t = area(*at((x - w / 2, y, 1), (x + w / 2, y, 1), (x, y + n, 1)))
        b.sep(t, INK)
        b.fill(t, WHITE)

    ex, ey = dot(28, 26)
    eye(b, ex - 6, ey - 4, sad)
    # 흰 눈썹. 쓸쓸하면 코 쪽 끝이 들린다
    q, r = (at((19.4, 19.4), (25, 18), (32, 21.4)), [1.2, 2.2, 1]) if sad else (at((17, 24), (22, 18.6), (34, 18.6)), [0.8, 2.6, 1.2])
    b.form(b.strand(q, r), FROST[1:], 3, 0.1, INK, soft=1)

    # 안대
    # 끈은 머리 가장자리에서 갈기 밑으로 들어간다
    strap = b.strand(at((31, 14.6), (38, 20), (52, 32), (60, 39)), [1.5] * 4) & skull
    b.sep(strap, INK, skull)
    b.form(strap, HIDE[:3], 2, 0.05, soft=1)
    patch = area(*at((37, 23), (45, 20), (53, 23), (54, 30), (48, 36), (40, 33)))
    b.form(patch, HIDE, 7, 0.05, INK)
    b.px(LA[3], *(dot(x, y) for x, y in ((40, 24), (45, 22), (50, 24), (51, 29), (47, 33), (41, 30.6))))
    return b


def main() -> None:
    put("oneeye", [(m, lambda m=m: wolf(m)) for m in ("normal", "lonely")], book="faces_wolfden")


if __name__ == "__main__":
    main()
