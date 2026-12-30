"""Checks PMF example files against SPEC.md. A test aid, not a reader library."""
import re
import struct
import zlib

SIGNATURE = b"\x89PMF\r\n\x1a\n"
HEADER_SIZE = 40
FLAG_CARDS = 1
FLAG_POSITION_1_MOST_SIGNIFICANT = 2
METADATA_LINE = re.compile(r"[a-z0-9-]+: (?:[^\\]|\\\\|\\n)*")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check(data):
    """Return the punched positions as cards of frames, or raise ValueError.

    Continuous media is returned as a single card.
    """
    require(len(data) >= HEADER_SIZE, "truncated header")
    major, _minor, flags, bits, reserved, frame_count, card_count, meta_size, crc = (
        struct.unpack("<BBHHHQQII", data[8:HEADER_SIZE]))
    has_cards = bool(flags & FLAG_CARDS)
    require(data[:8] == SIGNATURE, "bad signature")
    require(major == 1, "unsupported major version")
    require(flags <= 3, "unknown flag set")
    require(reserved == 0, "reserved field is not 0")
    require(bits >= 1, "bits per frame is 0")
    require(has_cards or card_count == 0, "card count set without card boundaries")

    frame_size = (bits + 7) // 8
    data_start = HEADER_SIZE + meta_size
    expected_size = data_start + frame_count * frame_size + card_count * 2
    require(len(data) == expected_size, "file size does not match header")
    require(zlib.crc32(data[:36] + bytes(4) + data[HEADER_SIZE:]) == crc, "CRC mismatch")
    check_metadata(data[HEADER_SIZE:data_start])

    def read_frames(offset, count):
        frames = []
        for start in range(offset, offset + count * frame_size, frame_size):
            value = int.from_bytes(data[start:start + frame_size], "little")
            require(value >> bits == 0, "unused bits are set")
            holes = [i + 1 for i in range(bits) if value >> i & 1]
            if flags & FLAG_POSITION_1_MOST_SIGNIFICANT:
                holes = [bits + 1 - position for position in reversed(holes)]
            frames.append(holes)
        return frames

    if not has_cards:
        return [read_frames(data_start, frame_count)]

    cards = []
    offset = data_start
    for _ in range(card_count):
        columns = int.from_bytes(data[offset:offset + 2], "little")
        end = offset + 2 + columns * frame_size
        require(columns >= 1 and end <= len(data), "bad column count")
        cards.append(read_frames(offset + 2, columns))
        offset = end
    require(offset == len(data), "column counts do not sum to the frame count")
    return cards


def check_metadata(raw):
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ValueError("metadata is not UTF-8") from error
    require(text == "" or text.endswith("\n"), "metadata does not end with LF")
    for line in text.split("\n")[:-1]:
        require(METADATA_LINE.fullmatch(line), f"bad metadata line: {line!r}")


def listing_bytes(text):
    """Return the bytes in a hex listing, ignoring everything after each '#'."""
    return bytes.fromhex(" ".join(line.split("#")[0] for line in text.splitlines()))
