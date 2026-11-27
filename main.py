# "Meme Sprint 3: AI Agent Goes Rogue" (u-steady-ibis-48-6610-meme-sprint-3-ai-agent-goes-d021cde6).
# The meme for this bounty lives in this repository as entry.png; this
# program just writes those exact bytes to the output directory.
# Python 3.13, standard library only, no network, fully deterministic:
# every run produces the same file.
#
# Local check: mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
import os
import struct
import zlib
from pathlib import Path

PNG_MAGIC = bytes([0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A])
MAX_BYTES = 1_048_576  # 1 MiB, the bounty gate
EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024


def read_entry() -> bytes:
    """Read the meme bytes stored next to this file."""
    return Path(__file__).with_name("entry.png").read_bytes()


def _check_chunk(data: bytes, offset: int) -> tuple[bytes, int]:
    """Validate one PNG chunk at offset; return (type, offset of next chunk).

    Chunk layout: length (4, big-endian) + type (4) + payload (length)
    + CRC (4) over type + payload.
    """
    if offset + 8 > len(data):
        raise SystemExit("entry.png is truncated inside a chunk header")
    length = struct.unpack(">I", data[offset : offset + 4])[0]
    ctype = data[offset + 4 : offset + 8]
    end = offset + 8 + length + 4
    if end > len(data):
        raise SystemExit(f"entry.png chunk {ctype.decode('latin-1')} overruns the file")
    stored_crc = struct.unpack(">I", data[end - 4 : end])[0]
    actual_crc = zlib.crc32(data[offset + 4 : end - 4]) & 0xFFFFFFFF
    if stored_crc != actual_crc:
        raise SystemExit(
            f"entry.png has a corrupt {ctype.decode('latin-1')} chunk (bad CRC)"
        )
    return ctype, end


def validate_png(data: bytes) -> tuple[int, int]:
    """Validate the PNG structure end to end; return (width, height)."""
    if len(data) == 0:
        raise SystemExit("entry.png is empty")
    if len(data) > MAX_BYTES:
        raise SystemExit("entry.png exceeds 1 MiB")
    if data[:8] != PNG_MAGIC:
        raise SystemExit("entry.png is not a PNG file")
    # The first chunk must be IHDR: signature (8) + length (4) + type (4)
    # + width (4, big-endian) + height (4) + bit depth / colour / ...
    if len(data) < 33 or data[12:16] != b"IHDR":
        raise SystemExit("entry.png has no IHDR chunk")
    width, height = struct.unpack(">II", data[16:24])
    if (width, height) != (EXPECTED_WIDTH, EXPECTED_HEIGHT):
        raise SystemExit(
            f"entry.png is {width}x{height}, expected "
            f"{EXPECTED_WIDTH}x{EXPECTED_HEIGHT}"
        )
    # Walk every chunk from IHDR to IEND, checking each CRC and that no
    # chunk runs past the end of the file; a PNG without IEND is incomplete.
    offset = 8
    while True:
        ctype, offset = _check_chunk(data, offset)
        if ctype == b"IEND":
            break
        if offset >= len(data):
            raise SystemExit("entry.png is missing its IEND chunk")
    if offset != len(data):
        raise SystemExit("entry.png has trailing bytes after IEND")
    return width, height


def write_entry(data: bytes, out_dir: str) -> Path:
    """Write the bytes to <out_dir>/entry.png and verify them back."""
    os.makedirs(out_dir, exist_ok=True)
    out_path = Path(out_dir, "entry.png")
    out_path.write_bytes(data)
    # Verify the bytes on disk are exactly the source bytes before exiting.
    if out_path.read_bytes() != data:
        raise SystemExit("written entry.png does not match source bytes")
    return out_path


def main() -> None:
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    image = read_entry()
    validate_png(image)
    write_entry(image, out_dir)


if __name__ == "__main__":
    main()
