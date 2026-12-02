# -*- coding: utf-8 -*-
"""生成"客户跟进"应用图标（绿底白房子），纯标准库，无需安装任何包。
运行一次即可：python make_icon.py"""
import struct
import zlib


def png_chunk(tag, data):
    return (struct.pack('>I', len(data)) + tag + data
            + struct.pack('>I', zlib.crc32(tag + data) & 0xFFFFFFFF))


def make_icon(size, out, ss=2):
    """size=目标尺寸, ss=超采样倍数(2x 渲染后盒式缩小, 边缘更平滑)"""
    W = H = size * ss
    BG = (14, 122, 94, 255)      # #0E7A5E 品牌绿
    FG = (255, 255, 255, 255)    # 白色房子

    # 房子几何（归一化坐标）
    ROOF = ((0.50, 0.20), (0.22, 0.50), (0.78, 0.50))   # 屋顶三角
    BODY = (0.32, 0.50, 0.68, 0.80)                     # 屋身 x0,y0,x1,y1
    DOOR = (0.44, 0.62, 0.56, 0.80)                     # 门（镂空成底色）

    def in_tri(px, py):
        (x0, y0), (x1, y1), (x2, y2) = ROOF
        denom = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        a = ((y1 - y2) * (px - x2) + (x2 - x1) * (py - y2)) / denom
        b = ((y2 - y0) * (px - x2) + (x0 - x2) * (py - y2)) / denom
        c = 1 - a - b
        return a >= 0 and b >= 0 and c >= 0

    def in_rounded(px, py):
        r = 0.09
        if px < r and py < r:
            return (px - r) ** 2 + (py - r) ** 2 <= r * r
        if px > 1 - r and py < r:
            return (px - (1 - r)) ** 2 + (py - r) ** 2 <= r * r
        if px < r and py > 1 - r:
            return (px - r) ** 2 + (py - (1 - r)) ** 2 <= r * r
        if px > 1 - r and py > 1 - r:
            return (px - (1 - r)) ** 2 + (py - (1 - r)) ** 2 <= r * r
        return True

    raw = bytearray()
    for y in range(H):
        for x in range(W):
            px, py = x / W, y / H
            if not in_rounded(px, py):
                raw += b'\x00\x00\x00\x00'
                continue
            on_body = BODY[0] <= px <= BODY[2] and BODY[1] <= py <= BODY[3]
            on_door = DOOR[0] <= px <= DOOR[2] and DOOR[1] <= py <= DOOR[3]
            if in_tri(px, py) or on_body:
                raw += bytes(BG if on_door else FG)
            else:
                raw += bytes(BG)

    # 盒式缩小到目标尺寸
    small = bytearray()
    n = ss * ss
    for y in range(size):
        for x in range(size):
            r = g = b = a = 0
            base = ((y * ss) * W + x * ss) * 4
            for dy in range(ss):
                row = base + dy * W * 4
                r += raw[row] + raw[row + 4] if ss == 2 else raw[row]
                # 上面这行只为 2x 超采样优化，通用写法见下方注释掉的循环
                g += raw[row + 1] + raw[row + 5] if ss == 2 else raw[row + 1]
                b += raw[row + 2] + raw[row + 6] if ss == 2 else raw[row + 2]
                a += raw[row + 3] + raw[row + 7] if ss == 2 else raw[row + 3]
            small += bytes((r // n, g // n, b // n, a // n))

    ihdr = struct.pack('>IIBBBBB', size, size, 8, 6, 0, 0, 0)
    png = (b'\x89PNG\r\n\x1a\n' + png_chunk(b'IHDR', ihdr)
           + png_chunk(b'IDAT', zlib.compress(bytes(small), 9))
           + png_chunk(b'IEND', b''))
    with open(out, 'wb') as f:
        f.write(png)
    print('written', out)


make_icon(192, 'icon-192.png')
make_icon(512, 'icon-512.png')
make_icon(180, 'apple-touch-icon.png')
