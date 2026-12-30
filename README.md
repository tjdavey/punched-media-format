# Punched Media Format

Punched Media Format (PMF) is a file format for preserving the raw data in
punched cards and punched tape. It stores one bit for every hole position and
makes no assumption about what the holes mean, so it works for any character
code or representation.

A `.pmf` file holds one roll of tape or one stack of cards, of any length:

```
header     bits per frame, columns per card, bit order, frame count, CRC-32
metadata   key: value text describing the original media
data       one frame per tape row or card column, in whole bytes
```

- [SPEC.md](SPEC.md) is the format specification, draft version 0.1.
- [examples/](examples/) has a sample tape and a sample card stack, each with an
  annotated hex listing.

Python tools for checking `.pmf` files are in
[punched-media-format-tooling](https://github.com/tjdavey/punched-media-format-tooling).
