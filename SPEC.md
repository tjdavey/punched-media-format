# Punched Media Format (PMF) 1.0

## 1. Purpose and scope

PMF preserves the raw data in punched cards and punched tape. A PMF file records
which hole positions are punched. It does not record or imply what the holes
mean: character codes, card codes and numeric formats are outside its scope.

One file represents one roll of tape or one stack of cards, of any length.

PMF does not store images of the media, or the size, shape or spacing of holes.
It has no built-in compression; files can be compressed externally.

PMF files use the extension `.pmf`. Other formats use this extension too, so
software MUST identify PMF files by their signature.

MUST, MUST NOT, SHOULD and MAY are used as defined in RFC 2119.

## 2. Terms

- **Frame**: one row of holes across a tape, or one column of a card.
- **Position**: a place in a frame where a hole may be punched. Positions are
  numbered from 1.
- **Continuous media**: media without card boundaries, such as tape.

## 3. File layout

| Section | Size |
|---|---|
| Header | 40 bytes |
| Metadata | Given in the header; may be 0 |
| Data | Determined by the header |

All multi-byte integers, including frames, are unsigned and little-endian.

## 4. Header

| Offset | Size | Field |
|---|---|---|
| 0 | 8 | Signature |
| 8 | 1 | Major version: 1 |
| 9 | 1 | Minor version: 0 |
| 10 | 2 | Flags |
| 12 | 2 | Bits per frame, `N` |
| 14 | 2 | Reserved: 0 |
| 16 | 8 | Frame count |
| 24 | 8 | Card count |
| 32 | 4 | Metadata length in bytes |
| 36 | 4 | CRC-32 |

**Signature.** The bytes `89 50 4D 46 0D 0A 1A 0A` (`\x89PMF\r\n\x1A\n`). A
transfer that alters line endings or strips the high bit will damage it, which
makes such corruption easy to detect.

**Version.** A later minor version may only add things that earlier readers can
safely ignore.

**Flags.** Bit 0 is the least significant bit of this field.

| Bit | Name | 0 | 1 |
|---|---|---|---|
| 0 | Card boundaries | Continuous media | Cards |
| 1 | Bit order | Position 1 is the least significant bit of the frame | Position 1 is the most significant of the frame's `N` bits |
| 2-15 | Reserved | Required | Not allowed |

**Bits per frame.** The number of positions in every frame, from 1 to 65535. All
frames in a file have the same width.

**Frame count.** The total number of frames in the file, across all cards if
there are cards. It MAY be 0.

**Card count.** The number of cards. It MUST be 0 for continuous media.

**CRC-32.** The CRC-32 used by PNG and zlib, computed over the whole file with
these four bytes taken as zero. It detects accidental corruption. It does not
protect against deliberate changes.

## 5. Metadata

Metadata describes the media and how it was captured. It is UTF-8 text without a
byte order mark, holding one entry per line. Each entry has this form and ends
with a line feed (`0A`):

    key: value

- Keys MUST consist of one or more lowercase ASCII letters, digits and hyphens.
- The value starts after the first colon and space. It MAY be empty.
- In a value, a backslash MUST be written `\\` and a line feed `\n`. No other
  escapes are allowed.
- Keys MAY repeat. The order of entries is significant.
- Any key is allowed. Software that rewrites a file SHOULD keep entries it does
  not recognise.
- The metadata section MAY be empty.

Suggested keys:

| Key | Use |
|---|---|
| `title` | Name or label of the item |
| `medium` | Kind of media, such as `5-track paper tape` |
| `source` | Where the item came from |
| `identifier` | Catalogue or accession number |
| `capture-date` | Date of capture, in ISO 8601 form |
| `capture-device` | Equipment or method used |
| `operator` | Who made the capture |
| `position-1` | Which physical edge is position 1 (section 7) |
| `frame-order` | How frames are ordered (section 7) |
| `feed-holes` | Anything notable about the feed holes |
| `damage` | A damaged or doubtful area (section 8) |
| `note` | Anything else |

## 6. Data

Each frame takes `B = ceil(N / 8)` bytes and holds an `N`-bit integer. A set bit
is a hole and a clear bit is no hole. The unused high bits MUST be 0.

For position `p`, the bit value is:

- `2^(p - 1)` when position 1 is least significant
- `2^(N - p)` when position 1 is most significant

**Continuous media.** Frames follow one another with no separators. The data
section is `frame count * B` bytes long.

**Cards.** Each card is a 2-byte column count, from 1 to 65535, followed by that
many frames. Cards in a file may have different column counts, which MUST add up
to the frame count. The data section is `frame count * B + card count * 2` bytes
long.

The file ends at the end of the data section.

## 7. Physical orientation

### Cards

View the card with its printed side facing you, in its normal upright
orientation. Position 1 is the top row, and frames run from left to right. On a
standard 12-row card, positions 1 to 12 are rows 12, 11, 0, 1, 2, 3, 4, 5, 6, 7,
8 and 9.

Every column of the card MUST be stored, including blank ones, so a standard
80-column card always has 80 frames. Column counts differ only when the cards
themselves differ.

Cards are stored in the order they were meant to be read, first card first.

A frame is always a full physical column. Cards that arrange characters in tiers
are not split up: a 96-column card with three tiers of 32 columns and 6 rows is
stored as 32 frames of 18 bits.

### Tape

The feed holes are not a position and are not stored. Position 1 is the
outermost track on the side of the feed holes that has fewer data tracks.
Positions count across the tape to the other edge.

There is one frame for each feed hole position, including blank leader and
trailer. Tape without feed holes at either end is not stored, and SHOULD be
described in a `note` entry.

Frames are stored starting from the end of the tape that was meant to be read
first. This is not always the outer end of the roll, because a tape that was not
rewound after reading has its last frame outermost.

### Exceptions

A file MUST include a `position-1` entry, saying which edge was used, if:

- the feed holes do not identify a side, for example because both sides have the
  same number of tracks
- the upright orientation of a card is unknown
- position 1 is not the position this section defines

A file MUST include a `frame-order` entry, saying which order was used and why,
if:

- the end of a tape to be read first, the order of a stack, or the left to right
  direction of a card is unknown
- that order was assumed, for example from how a tape was wound, and not known
  from markings, documentation or the data
- frames or cards are not in the order this section defines

If both lists apply, the file MUST include both entries.

## 8. Damage

Each position holds one bit, so a file cannot mark a position as unreadable in
the data. Doubtful positions MUST be stored as the best available reading, or as
0 if there is none. Each affected area SHOULD be described by a `damage` entry
giving its location and what was done:

    damage: card 3, frames 10-12, positions 1-4: torn, read as unpunched

Cards, frames and positions are counted from 1. On cards, frames are counted
within the card.

If part of a card or tape is missing, such as a torn-off end or a gap in a tape:

- when the number of missing frames is known, they MUST be stored as 0
- when it is not known, no frames are added in their place

In both cases a `damage` entry MUST say where the missing part is and whether
frames were added for it.

## 9. Reading and validating

A reader MUST reject a file if:

- it is shorter than 40 bytes, or the signature is wrong
- the major version is not one it supports
- a reserved flag or the reserved field is not 0
- the number of bits per frame is 0
- the card count is not 0 for continuous media
- the file size does not equal 40 + metadata length + data section length
- a card's column count is 0, or the column counts do not add up to the frame
  count
- the unused bits of a frame are not 0
- the metadata does not follow section 5

A reader MUST report a CRC-32 mismatch. It MAY then offer to recover what it can.

A reader SHOULD compare the file size with the header before allocating memory
or reading frames, because a corrupt file can claim very large counts. This
calculation MUST NOT be allowed to overflow.

## 10. Examples

A 12-row column with holes in rows 12 and 1 has holes at positions 1 and 4:

| Bit order | Value | Bytes |
|---|---|---|
| Position 1 least significant | `0x009` | `09 00` |
| Position 1 most significant | `0x900` | `00 09` |

If that column were the only one on a card, and position 1 were least
significant, the card would be stored as `01 00 09 00`.

Two complete files are provided, each with an annotated listing of every byte.
Their tape and cards are much shorter than real ones, to keep the listings small:

| File | Listing | Contents |
|---|---|---|
| [tape.pmf](examples/tape.pmf) | [tape.hex](examples/tape.hex) | 7 frames of 5-track tape |
| [cards.pmf](examples/cards.pmf) | [cards.hex](examples/cards.hex) | Two 12-row cards of different lengths, with a damage entry |
