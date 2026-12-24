"""public/assets의 PNG를 색표 방식으로 다시 저장해 용량을 줄인다. 보이는 픽셀은 바뀌지 않는다.

그림을 새로 만든 뒤 한 번 돌린다: python3 tools/art/squeeze.py
"""

import io
from pathlib import Path

import numpy as np
from PIL import Image

ART = Path(__file__).resolve().parents[2] / "public" / "assets"


def squeeze(raw: np.ndarray) -> bytes:
    """RGBA 배열을 가장 작은 색표 PNG로 만든다. 색이 256가지를 넘으면 ValueError"""
    px = raw.copy()
    # 보이지 않는 픽셀의 색은 하나로 모은다
    px[px[..., 3] == 0] = 0
    flat = px.reshape(-1, 4)
    colors, index, count = np.unique(flat, axis=0, return_inverse=True, return_counts=True)
    if len(colors) > 256:
        raise ValueError(f"색이 {len(colors)}가지라 색표에 담지 못한다")
    # 투명한 색을 앞에 두면 투명도 표가 짧아진다
    order = np.lexsort((-count, colors[:, 3]))
    rank = np.empty(len(order), dtype=np.uint8)
    rank[order] = np.arange(len(order))
    colors = colors[order]
    im = Image.fromarray(rank[index.reshape(-1)].reshape(px.shape[:2]), "P")
    im.putpalette(colors[:, :3].astype(np.uint8).tobytes())
    alpha = colors[:, 3]
    keep = int(np.flatnonzero(alpha < 255).max()) + 1 if (alpha < 255).any() else 0
    bits = next(b for b in (1, 2, 4, 8) if len(colors) <= 1 << b)
    best = b""
    for level in (6, 9):
        buf = io.BytesIO()
        im.save(buf, "PNG", optimize=True, compress_level=level, bits=bits, **({"transparency": bytes(alpha[:keep].tolist())} if keep else {}))
        best = min((x for x in (best, buf.getvalue()) if x), key=len)
    return best


def main() -> None:
    before = after = 0
    for path in sorted(ART.glob("*.png")):
        old = path.read_bytes()
        raw = np.array(Image.open(io.BytesIO(old)).convert("RGBA"))
        new = squeeze(raw)
        back = np.array(Image.open(io.BytesIO(new)).convert("RGBA"))
        seen = raw[..., 3] > 0
        if not (np.array_equal(raw[seen], back[seen]) and np.array_equal(raw[..., 3], back[..., 3])):
            raise RuntimeError(f"그림이 달라졌다: {path.name}")
        before += len(old)
        after += min(len(old), len(new))
        if len(new) < len(old):
            path.write_bytes(new)
    print(f"{before / 1024:.0f}KB -> {after / 1024:.0f}KB")


if __name__ == "__main__":
    main()
