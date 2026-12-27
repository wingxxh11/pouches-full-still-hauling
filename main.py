#!/usr/bin/env python3
import hashlib
import os
import sys

SOURCE_NAME = "entry.jpg"
EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024
MIN_SIZE = 1
MAX_SIZE = 1048576


def fail(message):
    print(f"ERROR: {message}", file=sys.stderr)
    sys.exit(1)


def read_source(script_dir):
    source_path = os.path.join(script_dir, SOURCE_NAME)
    if not os.path.isfile(source_path):
        fail(f"source file not found: {source_path}")
    with open(source_path, "rb") as f:
        data = f.read()
    size = len(data)
    if size < MIN_SIZE or size > MAX_SIZE:
        fail(f"file size {size} out of range {MIN_SIZE}..{MAX_SIZE}")
    return data, size


def parse_dimensions(data):
    if len(data) < 2 or data[0:2] != b"\xff\xd8":
        fail("missing JPEG SOI marker")
    if len(data) < 2 or data[-2:] != b"\xff\xd9":
        fail("missing JPEG EOI marker")

    pos = 2
    while pos + 1 < len(data):
        if data[pos] != 0xff:
            fail("invalid JPEG segment structure")
        marker = data[pos + 1]
        if marker == 0xd9:
            break
        if marker in (0xd0, 0xd1, 0xd2, 0xd3, 0xd4, 0xd5, 0xd6, 0xd7, 0x01):
            pos += 2
            continue
        if marker == 0xd8:
            pos += 2
            continue
        if pos + 4 > len(data):
            fail("truncated JPEG segment header")
        length = int.from_bytes(data[pos + 2:pos + 4], "big")
        if marker in (0xc0, 0xc1, 0xc2):
            if length < 8:
                fail("invalid SOF segment length")
            height = int.from_bytes(data[pos + 5:pos + 7], "big")
            width = int.from_bytes(data[pos + 7:pos + 9], "big")
            return width, height
        pos += 2 + length
    fail("no SOF segment found with image dimensions")


def choose_destination(script_dir):
    candidates = [
        "/output/entry.png",
        os.path.join(script_dir, "output", "entry.png"),
    ]
    for candidate in candidates:
        dest_dir = os.path.dirname(candidate)
        try:
            os.makedirs(dest_dir, exist_ok=True)
        except OSError:
            continue
        if os.access(dest_dir, os.W_OK):
            return candidate
    fail("no writable output location found")


def write_copy(source_data, dest_path):
    with open(dest_path, "wb") as f:
        f.write(source_data)


def verify_copy(source_data, dest_path):
    with open(dest_path, "rb") as f:
        written = f.read()
    if len(written) != len(source_data):
        fail(f"written size {len(written)} does not match source size {len(source_data)}")
    source_sha = hashlib.sha256(source_data).hexdigest()
    written_sha = hashlib.sha256(written).hexdigest()
    if source_sha != written_sha:
        fail("sha256 mismatch between source and copy")
    return source_sha


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    source_data, size = read_source(script_dir)
    width, height = parse_dimensions(source_data)
    if width <= 0 or height <= 0:
        fail(f"invalid dimensions {width}x{height}: width and height must be positive")
    if width != EXPECTED_WIDTH or height != EXPECTED_HEIGHT:
        fail(f"dimensions {width}x{height} do not match required {EXPECTED_WIDTH}x{EXPECTED_HEIGHT}")
    dest_path = choose_destination(script_dir)
    write_copy(source_data, dest_path)
    sha = verify_copy(source_data, dest_path)
    short_sha = sha[:16]
    print(f"dimensions {width}x{height}")
    print(f"size {size}")
    print(f"sha256 {short_sha}")
    print(f"written {dest_path}")


if __name__ == "__main__":
    main()
