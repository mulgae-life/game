"""네 주인공의 대화창 얼굴.

실행: python3 tools/art/faces_heroes.py [--preview 폴더]
결과: public/assets/face_{warrior,rogue,mage,taoist}{,2,3,4}.png (72x72 여섯 칸), faces_heroes.json
- 2, 3, 4는 승급한 옷이다. 4는 결말 뒤의 설빔이다. 얼굴은 그대로 두고 쓰개와 옷만 갈아입힌다. 색과 장식은 costumes.py를 따른다
- 몸과 머리는 곡선 도형으로 쌓고, 눈과 입은 글자 지도로 한 점씩 찍는다
- 빛은 왼쪽 위. 모두 오른쪽을 살짝 본다
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Callable

import numpy as np
from PIL import Image

from face_mage import mage
from face_rogue import rogue
from face_taoist import taoist
from face_warrior import warrior
from faces_kit import MOODS, TIERS, Lay, N, drop
from pix import INK, SHEETS, Cv, off_palette, preview, rgba, save, sheet


PAINT: dict[str, Callable[[str, int], Lay]] = {"warrior": warrior, "rogue": rogue, "mage": mage, "taoist": taoist}


# 놀란 얼굴의 땀방울 자리(왼쪽 위 좌표)
DROP = {"warrior": (63, 9), "rogue": (64, 18), "mage": (64, 19), "taoist": (59, 24)}


def portrait(who: str, mood: str, tier: int = 1) -> Cv:
    art = PAINT[who](mood, tier).tidy()
    if mood == "surprise":
        drop(art, *DROP[who])
    return art.cv()


def check(im: Image.Image, who: str) -> None:
    """크기, 공용 색, 반투명, 잘림 검사"""
    assert im.size == (N * len(MOODS), N), f"{who}: 크기 {im.size}"
    bad = off_palette(im)
    assert not bad, f"{who}: 공용 색에 없는 색 {bad}"
    a = np.array(im)
    assert set(np.unique(a[:, :, 3])) <= {0, 255}, f"{who}: 반투명 픽셀"
    ink = np.array(rgba(INK))
    for k, mood in enumerate(MOODS):
        f = a[:, k * N:(k + 1) * N]
        # 아래쪽만 화면 밖으로 이어진다. 나머지 세 변에 색이 닿으면 외곽선이 잘린 것이다
        for side in (f[0], f[:, 0], f[:, -1]):
            cut = (side[:, 3] == 255) & (side != ink).any(axis=1)
            assert not cut.any(), f"{who}/{mood}: 가장자리에서 {int(cut.sum())}점 잘림"


def look(im: Image.Image, folder: Path, who: str) -> None:
    """6배는 세 칸씩 두 줄, 1.5배는 한 줄"""
    two = Image.new("RGBA", (N * 3, N * 2), (0, 0, 0, 0))
    two.paste(im.crop((0, 0, N * 3, N)), (0, 0))
    two.paste(im.crop((N * 3, 0, N * 6, N)), (0, N))
    preview(two, folder / f"{who}_6x.png", 6, "#4c5c2c", (N, N))
    small = Image.new("RGBA", im.size, rgba("#182038"))
    small.alpha_composite(im)
    small.resize((N * 9, N * 3 // 2), Image.Resampling.NEAREST).convert("RGB").save(folder / f"{who}_1x.png")


def main() -> None:
    folder = Path(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[1] == "--preview" else None
    for who in PAINT:
        for tier, tail in TIERS.items():
            im = sheet([[portrait(who, m, tier) for m in MOODS]], N, N)
            check(im, who + tail)
            save(im, f"face_{who}{tail}.png")
            if folder:
                look(im, folder, who + tail)
    names = {who: MOODS for who in PAINT}
    (SHEETS / "faces_heroes.json").write_text(json.dumps(names, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
