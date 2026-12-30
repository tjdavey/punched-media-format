# Punched Media Format

> **Draft.** The format has not been released and may change without notice.

Punched Media Format (PMF) is a file format for preserving the raw data in
punched cards and punched tape. It stores one bit for every hole position and
makes no assumption about what the holes mean, so it works for any character
code or representation.

A `.pmf` file holds one roll of tape or one stack of cards, of any length:

```
header     bits per frame, columns per card, frame count, CRC-32
metadata   key: value text describing the original media
data       one frame per tape row or card column, in whole bytes
```

- [SPEC.md](SPEC.md) is the format specification, draft version 0.1.
- [examples/](examples/) has a sample tape and a sample card stack, each with an
  annotated hex listing.
- [CHANGELOG.md](CHANGELOG.md) will list changes from the first release.

Python tools for checking `.pmf` files are in
[punched-media-format-tooling](https://github.com/tjdavey/punched-media-format-tooling).

## Licence

Copyright 2026 Tristan Davey. The specification, documentation and example files are
licensed under the
[Creative Commons Attribution 4.0 International licence](https://creativecommons.org/licenses/by/4.0/)
(CC BY 4.0). The full text is in [LICENSE](LICENSE).
