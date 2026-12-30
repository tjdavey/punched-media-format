# Punched Media Format (PMF) 0.1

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
| Header | 32 bytes |
| Metadata | Given in the header; may be 0 |
| Data | Determined by the header |

All multi-byte integers, including frames, are unsigned and little-endian.

## 4. Header

| Offset | Size | Field |
|---|---|---|
| 0 | 8 | Signature |
| 8 | 1 | Major version: 0 |
| 9 | 1 | Minor version: 1 |
| 10 | 2 | Flags |
| 12 | 2 | Bits per frame, `N` |
| 14 | 2 | Columns per card |
| 16 | 8 | Frame count |
| 24 | 4 | Metadata length in bytes |
| 28 | 4 | CRC-32 |

**Signature.** The bytes `89 50 4D 46 0D 0A 1A 0A` (`\x89PMF\r\n\x1A\n`). A
transfer that alters line endings or strips the high bit will damage it, which
makes such corruption easy to detect.

**Version.** Versions with major version 0 are drafts, and any of them may change the
format incompatibly. From version 1.0, a later minor version may only add things
that earlier readers can safely ignore.

**Flags.** Bit 0 is the least significant bit of this field.

| Bit | Name | 0 | 1 |
|---|---|---|---|
| 0 | Bit order | Position 1 is the least significant bit of the frame | Position 1 is the most significant of the frame's `N` bits |
| 1-15 | Reserved | Required | Not allowed |

**Bits per frame.** The number of positions in every frame, from 1 to 65535. All
frames in a file have the same width.

**Columns per card.** The number of frames in every card, from 1 to 65535, or 0
for continuous media. This field alone determines whether a file has card
boundaries. All cards in a file have the same number of columns.

**Frame count.** The total number of frames in the file, across all cards if
there are cards. It MAY be 0. For cards, it MUST be a
multiple of the columns per card. The number of cards is
`frame count / columns per card`.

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
| `note` | Anything else |

## 6. Data

Each frame takes `B = ceil(N / 8)` bytes and holds an `N`-bit integer. A set bit
is a hole and a clear bit is no hole. The unused high bits MUST be 0.

For position `p`, the bit value is:

- `2^(p - 1)` when position 1 is least significant
- `2^(N - p)` when position 1 is most significant

Frames follow one another with no separators, for both continuous media and
cards. The data section is `frame count * B` bytes long.

For cards, each run of `columns per card` frames is one card. Counting cards from
0, card `c` starts `c * columns per card * B` bytes into the data section.

The file ends at the end of the data section.

## 7. Physical orientation

### Cards

To normalise many different formats, the Punched Media Format defines how the digital representation MUST be
derived from the punches on a card.

The encoding of cards MUST represent the physical punches on the card as a matrix, and MUST NOT represent
the ordinal or encoded representations of the data. A frame MUST represent a column on the card.

Where standards exist for the orientation of a card format, the card MUST be read from its printed side, top to bottom, left to right in
that orientation. Where other ordinal systems are in use on cards, these MUST be disregarded when numbering positions:
e.g. on IBM 80-column cards, positions 1 to 12 of a frame MUST represent rows 12, 11, 0, 1, 2, 3, 4, 5, 6, 7, 8 and 9,
in that order.

Cards without an orientation convention, but with ordinal column or row numbers printed on the card, MUST be oriented
with these facing front and the lowest column number on the left or, if only row numbers are printed, the lowest row
number at the top. Cards with other printing but no ordinal numbers MUST be oriented printing-up, in the correct
orientation for the printed script. For cards with no orientation convention and no printing, the orientation used when
capturing the cards SHOULD be documented in `position-1` and `frame-order` metadata entries.

All cards in a file MUST have the same number of columns and the same number of positions per column, and MUST be
oriented identically.

Every column of the card MUST be stored, including blank ones, so a standard
80-column card always has 80 frames.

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

## 8. Reading and validating

A reader MUST reject a file if:

- it is shorter than 32 bytes, or the signature is wrong
- the major version is not one it supports or, if the major version is 0, the
  minor version is not one it supports
- a reserved flag is not 0
- the number of bits per frame is 0
- the columns per card is not 0 and the frame count is not a multiple of it
- the file size does not equal 32 + metadata length + data section length
- the unused bits of a frame are not 0
- the metadata does not follow section 5

A reader MUST report a CRC-32 mismatch. It MAY then offer to recover what it can.

A reader SHOULD compare the file size with the header before allocating memory
or reading frames, because a corrupt file can claim very large counts. This
calculation MUST NOT be allowed to overflow.

## 9. Examples

A 12-row column with holes in rows 12 and 1 has holes at positions 1 and 4:

| Bit order | Value | Bytes |
|---|---|---|
| Position 1 least significant | `0x009` | `09 00` |
| Position 1 most significant | `0x900` | `00 09` |

Two complete files are provided, each with an annotated listing of every byte.
Their tape and cards are much shorter than real ones, to keep the listings small:

| File | Listing | Contents |
|---|---|---|
| [tape.pmf](examples/tape.pmf) | [tape.hex](examples/tape.hex) | 7 frames of 5-track tape |
| [cards.pmf](examples/cards.pmf) | [cards.hex](examples/cards.hex) | Two 12-row cards of 3 columns each |
