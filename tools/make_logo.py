# -*- coding: utf-8 -*-
"""
make_logo.py —— 把 AI 生成的 logo 原图处理成可上线的素材

原图（assets/picture/*.jpeg）是深藏青底的 JPEG，直接放网页会有两个问题：
  1. 浅色主题下白底上出现一个黑方块；
  2. 深色主题下 logo 的深蓝部分和背景糊在一起。

所以这里做三件事：
  - 抠底：按「与背景色的距离」算 alpha，并反解出前景真实颜色（un-premultiply），
    避免边缘残留一圈深色毛边。
  - 裁切：去掉四周空白，按内容重新居中，留一点安全边距。
  - 出图：透明版（页面用）+ 带底色的图标版（浏览器标签页用，
    因为标签栏深浅色都可能，透明图在深色栏里会看不清）。

用法：
    python tools/make_logo.py
输出：
    assets/logo/logo.png          透明底，512×512，页面侧栏用
    assets/logo/logo-1024.png     透明底原尺寸，留档
    assets/logo/favicon.png       64×64 带浅底圆角，浏览器标签页用
    assets/logo/apple-touch.png   180×180 带浅底圆角，iOS 添加到主屏用
"""
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "assets", "picture", "Gemini_Generated_Image_xtx4moxtx4moxtx4.jpeg")
OUT_DIR = os.path.join(ROOT, "assets", "logo")

# 背景色实测值（四角与四边中点的均值），不是拍脑袋取的
BG = (14, 18, 27)

# alpha 过渡区间：距离小于 T0 认为是纯背景，大于 T1 认为是纯前景
T0 = 10.0
T1 = 42.0

# 图标版的底色（浅蓝白，和站点 --accent-soft 一个调子）
TILE_BG = (231, 240, 246, 255)
TILE_RADIUS_RATIO = 0.22


def distance(c):
    return ((c[0] - BG[0]) ** 2 + (c[1] - BG[1]) ** 2 + (c[2] - BG[2]) ** 2) ** 0.5


def cutout(im):
    """抠底：返回 RGBA。alpha 由与背景的距离线性映射，颜色做反混合。"""
    im = im.convert("RGB")
    w, h = im.size
    src = im.load()
    out = Image.new("RGBA", (w, h))
    dst = out.load()

    for y in range(h):
        for x in range(w):
            r, g, b = src[x, y]
            d = distance((r, g, b))
            if d <= T0:
                dst[x, y] = (0, 0, 0, 0)
                continue
            a = 1.0 if d >= T1 else (d - T0) / (T1 - T0)
            # 观测值 = 前景 * a + 背景 * (1 - a)，反解前景
            fr = (r - BG[0] * (1 - a)) / a
            fg = (g - BG[1] * (1 - a)) / a
            fb = (b - BG[2] * (1 - a)) / a
            dst[x, y] = (
                max(0, min(255, int(round(fr)))),
                max(0, min(255, int(round(fg)))),
                max(0, min(255, int(round(fb)))),
                int(round(a * 255)),
            )
    return out


def trim(im, pad_ratio=0.06):
    """按 alpha 裁掉四周空白，再补一圈等比例安全边距。"""
    bbox = im.split()[3].getbbox()
    if not bbox:
        return im
    im = im.crop(bbox)
    w, h = im.size
    side = max(w, h)
    pad = int(round(side * pad_ratio))
    canvas = Image.new("RGBA", (side + pad * 2, side + pad * 2), (0, 0, 0, 0))
    canvas.paste(im, ((side - w) // 2 + pad, (side - h) // 2 + pad), im)
    return canvas


def rounded_tile(size, radius_ratio=TILE_RADIUS_RATIO):
    """带浅底的圆角方形，用于浏览器标签页图标。"""
    scale = 4
    s = size * scale
    tile = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    mask = Image.new("L", (s, s), 0)
    from PIL import ImageDraw
    d = ImageDraw.Draw(mask)
    d.rounded_rectangle([0, 0, s - 1, s - 1], radius=int(s * radius_ratio), fill=255)
    tile.paste(Image.new("RGBA", (s, s), TILE_BG), (0, 0), mask)
    return tile, mask


def make_icon(mark, size, fill=0.88):
    """把透明 mark 居中压进圆角底，输出 size×size。内部按 4 倍尺寸合成再降采样，边缘才干净。"""
    S = size * 4
    tile, _ = rounded_tile(size)
    inner = int(round(S * fill))
    m = mark.copy()
    m.thumbnail((inner, inner), Image.LANCZOS)
    pos = ((S - m.size[0]) // 2, (S - m.size[1]) // 2)
    tile.alpha_composite(m, pos)
    return tile.resize((size, size), Image.LANCZOS)


def main():
    if not os.path.exists(SRC):
        sys.exit(f"找不到原图：{SRC}")
    os.makedirs(OUT_DIR, exist_ok=True)

    im = Image.open(SRC)
    mark = trim(cutout(im))
    print(f"原图 {im.size[0]}×{im.size[1]} → 裁切后 {mark.size[0]}×{mark.size[1]}")

    big = mark.resize((1024, 1024), Image.LANCZOS)
    big.save(os.path.join(OUT_DIR, "logo-1024.png"), optimize=True)

    page = mark.resize((512, 512), Image.LANCZOS)
    page.save(os.path.join(OUT_DIR, "logo.png"), optimize=True)

    make_icon(mark, 64).save(os.path.join(OUT_DIR, "favicon.png"), optimize=True)
    make_icon(mark, 180).save(os.path.join(OUT_DIR, "apple-touch.png"), optimize=True)
    # 侧栏品牌位：自带浅底的圆角块，深色主题下也不会和背景糊在一起
    make_icon(mark, 96, fill=0.80).save(os.path.join(OUT_DIR, "logo-tile.png"), optimize=True)

    for name in ("logo-1024.png", "logo.png", "logo-tile.png", "favicon.png", "apple-touch.png"):
        p = os.path.join(OUT_DIR, name)
        print(f"  {name:18s} {os.path.getsize(p) / 1024:7.1f} KB")


if __name__ == "__main__":
    main()
