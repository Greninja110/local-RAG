"""Run once from the frontend/ directory to generate required Tauri icon files."""
import struct, zlib, os

ICONS_DIR = os.path.join(os.path.dirname(__file__), "src-tauri", "icons")
os.makedirs(ICONS_DIR, exist_ok=True)

# Accent color: indigo #6366f1 -> BGR for BMP
R, G, B = 0x63, 0x66, 0xF1


def make_png(size: int) -> bytes:
    w = h = size

    def chunk(tag: bytes, data: bytes) -> bytes:
        c = tag + data
        return struct.pack(">I", len(data)) + c + struct.pack(">I", zlib.crc32(c) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    raw = b"".join(b"\x00" + bytes([R, G, B]) * w for _ in range(h))
    idat = zlib.compress(raw, 9)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")


def make_ico(size: int) -> bytes:
    # BMP pixel data: size*size BGRA pixels (bottom-up, fully opaque)
    pixel = bytes([B, G, R, 0xFF])
    pixels = pixel * (size * size)

    # AND mask: all zeros = opaque, padded to 4-byte row boundary
    row_bytes = ((size + 31) // 32) * 4
    and_mask = b"\x00" * (row_bytes * size)

    dib_header = struct.pack(
        "<IiiHHIIiiII",
        40,          # header size
        size,        # width
        size * 2,    # height * 2 (XOR + AND stacked)
        1,           # planes
        32,          # bpp
        0,           # compression BI_RGB
        0,           # image size (0 ok for BI_RGB)
        0, 0,        # X/Y pixels per meter
        0, 0,        # colors used / important
    )

    image_data = dib_header + pixels + and_mask
    data_size = len(image_data)
    offset = 6 + 16  # ICO header + one directory entry

    ico_header = struct.pack("<HHH", 0, 1, 1)  # reserved, type=ICO, count=1
    dir_entry = struct.pack(
        "<BBBBHHII",
        size if size < 256 else 0,  # width (0 = 256)
        size if size < 256 else 0,  # height
        0,           # color count
        0,           # reserved
        1,           # planes
        32,          # bpp
        data_size,
        offset,
    )
    return ico_header + dir_entry + image_data


sizes_png = [32, 128, 256]
for s in sizes_png:
    path = os.path.join(ICONS_DIR, f"{s}x{s}.png")
    with open(path, "wb") as f:
        f.write(make_png(s))
    print(f"Created {path}")

# 128x128@2x (just a 256x256 PNG)
path = os.path.join(ICONS_DIR, "128x128@2x.png")
with open(path, "wb") as f:
    f.write(make_png(256))
print(f"Created {path}")

# icon.ico (32x32)
path = os.path.join(ICONS_DIR, "icon.ico")
with open(path, "wb") as f:
    f.write(make_ico(32))
print(f"Created {path}")

print("\nAll icons created. You can now run: cargo tauri dev")
