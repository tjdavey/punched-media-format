import struct
import unittest
import zlib
from pathlib import Path

from check import check, listing_bytes


def build(flags=0, n=5, frames=0, cards=0, meta=b"", data=b"", major=1, reserved=0):
    head = b"\x89PMF\r\n\x1a\n" + struct.pack(
        "<BBHHHQQI", major, 0, flags, n, reserved, frames, cards, len(meta))
    crc = zlib.crc32(head + bytes(4) + meta + data)
    return head + struct.pack("<I", crc) + meta + data


class AcceptTest(unittest.TestCase):
    def test_empty_roll(self):
        self.assertEqual(check(build()), [[]])

    def test_continuous_frames(self):
        self.assertEqual(check(build(frames=2, data=b"\x00\x1f")), [[[], [1, 2, 3, 4, 5]]])

    def test_card_position_1_least_significant(self):
        data = build(flags=1, n=12, frames=1, cards=1, data=bytes.fromhex("01000900"))
        self.assertEqual(check(data), [[[1, 4]]])

    def test_card_position_1_most_significant(self):
        data = build(flags=3, n=12, frames=1, cards=1, data=bytes.fromhex("01000009"))
        self.assertEqual(check(data), [[[1, 4]]])

    def test_three_byte_frame(self):
        self.assertEqual(check(build(n=18, frames=1, data=bytes.fromhex("010002"))), [[[1, 18]]])

    def test_metadata_escapes(self):
        self.assertEqual(check(build(meta=b"note: a\\nb\\\\c\n")), [[]])


class RejectTest(unittest.TestCase):
    def rejects(self, data, reason):
        with self.assertRaisesRegex(ValueError, reason):
            check(data)

    def test_truncated_header(self):
        self.rejects(build()[:20], "header")

    def test_signature(self):
        self.rejects(b"\x09" + build()[1:], "signature")

    def test_crc(self):
        good = build()
        self.rejects(good[:39] + bytes([good[39] ^ 1]), "CRC")

    def test_major_version(self):
        self.rejects(build(major=2), "version")

    def test_reserved_flag(self):
        self.rejects(build(flags=4), "flag")

    def test_reserved_field(self):
        self.rejects(build(reserved=1), "reserved")

    def test_zero_bits_per_frame(self):
        self.rejects(build(n=0), "bits per frame")

    def test_huge_frame_count(self):
        self.rejects(build(frames=2**63), "size")

    def test_trailing_bytes(self):
        self.rejects(build(frames=1, data=b"\x00\x00"), "size")

    def test_unused_bits_set(self):
        self.rejects(build(frames=1, data=b"\x20"), "unused")

    def test_card_count_without_card_flag(self):
        self.rejects(build(cards=1), "card count")

    def test_empty_card(self):
        self.rejects(build(flags=1, cards=1, data=b"\x00\x00"), "column count")

    def test_truncated_second_card(self):
        data = bytes.fromhex("0200000001")
        self.rejects(build(flags=1, frames=2, cards=2, data=data), "size")

    def test_column_counts_must_sum_to_frame_count(self):
        # Right total size, but each card's count disagrees with the header.
        for data in ("0100000000", "0400000000"):
            with self.subTest(data=data):
                self.rejects(build(flags=1, frames=3, cards=1, data=bytes.fromhex(data)),
                             "column count")

    def test_bad_metadata(self):
        for meta in (b"note: x", b"Note: x\n", b"note:x\n", b"note: \\t\n",
                     b"note: \xff\n", b"\xef\xbb\xbfnote: x\n"):
            with self.subTest(meta=meta):
                self.rejects(build(meta=meta), "metadata")


class ListingTest(unittest.TestCase):
    def test_comments_are_ignored(self):
        self.assertEqual(listing_bytes("00 1F # two\n# none\n14\n"), b"\x00\x1f\x14")


class ExampleFilesTest(unittest.TestCase):
    def check_example(self, name, holes):
        folder = Path(__file__).parent
        data = (folder / f"{name}.pmf").read_bytes()
        listing = (folder / f"{name}.hex").read_text(encoding="utf-8")
        self.assertEqual(listing_bytes(listing), data)
        self.assertEqual(check(data), holes)

    def test_tape(self):
        self.check_example("tape", [[[], [], [1, 2, 3, 4, 5], [3, 5], [2, 3], [], []]])

    def test_cards(self):
        self.check_example("cards", [[[1, 4], [1, 5], [1, 6]], [[12], []]])


if __name__ == "__main__":
    unittest.main()
