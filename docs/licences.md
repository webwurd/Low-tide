# Third-party licences

## Fonts (bundled in `ui/fonts/` and `assets/fonts/`)
All five families are licensed under the **SIL Open Font License 1.1** (full text below). The copyright lines are read from
each font file's own metadata, or from the OFL text shipped with it (`assets/fonts/*-OFL.txt`).

| File | Family | Copyright |
|---|---|---|
| `Newsreader-SemiBold.woff`, `Newsreader-Italic.woff` | Newsreader | Copyright 2020 The Newsreader Project Authors (http://github.com/productiontype/Newsreader) |
| `IBMPlexMono-Regular.woff` | IBM Plex Mono | Copyright 2017 IBM Corp. All rights reserved. (Reserved Font Name "Plex") |
| `Caveat-Medium.woff` | Caveat | Copyright 2014 The Caveat Project Authors (https://github.com/googlefonts/caveat) |
| `assets/fonts/CormorantGaramond.ttf` (variable) | Cormorant Garamond | Copyright 2015 the Cormorant Project Authors (github.com/CatharsisFonts/Cormorant) |
| `assets/fonts/WorkSans.ttf` (variable) | Work Sans | Copyright 2019 The Work Sans Project Authors (https://github.com/weiweihuanghuang/Work-Sans) |

Since M6.5 the game uses Cormorant Garamond (display, tape) and Work Sans (ui) with Caveat (paper); Newsreader and
IBM Plex Mono stay in the repository but are no longer loaded (see `docs/typography.md`).

The fonts are used unmodified, as obtained from Google Fonts.

### SIL Open Font License, Version 1.1 (26 February 2007)

PREAMBLE
The goals of the Open Font License (OFL) are to stimulate worldwide development of collaborative font projects, to support the font creation efforts of academic and linguistic communities, and to provide a free and open framework in which fonts may be shared and improved in partnership with others.

The OFL allows the licensed fonts to be used, studied, modified and redistributed freely as long as they are not sold by themselves. The fonts, including any derivative works, can be bundled, embedded, redistributed and/or sold with any software provided that any reserved names are not used by derivative works. The fonts and derivatives, however, cannot be released under any other type of license. The requirement for fonts to remain under this license does not apply to any document created using the fonts or their derivatives.

DEFINITIONS
"Font Software" refers to the set of files released by the Copyright Holder(s) under this license and clearly marked as such. This may include source files, build scripts and documentation.

"Reserved Font Name" refers to any names specified as such after the copyright statement(s).

"Original Version" refers to the collection of Font Software components as distributed by the Copyright Holder(s).

"Modified Version" refers to any derivative made by adding to, deleting, or substituting -- in part or in whole -- any of the components of the Original Version, by changing formats or by porting the Font Software to a new environment.

"Author" refers to any designer, engineer, programmer, technical writer or other person who contributed to the Font Software.

PERMISSION & CONDITIONS
Permission is hereby granted, free of charge, to any person obtaining a copy of the Font Software, to use, study, copy, merge, embed, modify, redistribute, and sell modified and unmodified copies of the Font Software, subject to the following conditions:

1) Neither the Font Software nor any of its individual components, in Original or Modified Versions, may be sold by itself.

2) Original or Modified Versions of the Font Software may be bundled, redistributed and/or sold with any software, provided that each copy contains the above copyright notice and this license. These can be included either as stand-alone text files, human-readable headers or in the appropriate machine-readable metadata fields within text or binary files as long as those fields can be easily viewed by the user.

3) No Modified Version of the Font Software may use the Reserved Font Name(s) unless explicit written permission is granted by the corresponding Copyright Holder. This restriction only applies to the primary font name as presented to the users.

4) The name(s) of the Copyright Holder(s) or the Author(s) of the Font Software shall not be used to promote, endorse or advertise any Modified Version, except to acknowledge the contribution(s) of the Copyright Holder(s) and the Author(s) or with their explicit written permission.

5) The Font Software, modified or unmodified, in part or in whole, must be distributed entirely under this license, and must not be distributed under any other license. The requirement for fonts to remain under this license does not apply to any document created using the Font Software.

TERMINATION
This license becomes null and void if any of the above conditions are not met.

DISCLAIMER
THE FONT SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO ANY WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT OF COPYRIGHT, PATENT, TRADEMARK, OR OTHER RIGHT. IN NO EVENT SHALL THE COPYRIGHT HOLDER BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, INCLUDING ANY GENERAL, SPECIAL, INDIRECT, INCIDENTAL, OR CONSEQUENTIAL DAMAGES, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF THE USE OR INABILITY TO USE THE FONT SOFTWARE OR FROM OTHER DEALINGS IN THE FONT SOFTWARE.

## Godot Engine
MIT licence, (c) Godot Engine contributors. https://godotengine.org/license

## Models converted from CC0 packs (hand-added, outside the fetch script)

Converted for the game by `tools/blender/props/spruce_1.py`; the Quaternius packs are CC0 (public domain), credit is a courtesy.

| Asset | Source | Author | Licence |
|---|---|---|---|
| `assets/models/spruce_1.glb` .. `spruce_3.glb` and their `_Pine_Leaves.png` / `_Tree_Bark.jpg` textures (Pine_1 and variants) | [Textured Stylized Trees, OpenGameArt](https://opengameart.org/content/lowpoly-textured-trees) | Quaternius | CC0 1.0 |

<!-- model-library:begin (generated by tools/fetch_models.sh; do not edit by hand) -->
## Models from libraries
Fetched by `tools/fetch_models.sh` from `assets/library/manifest.json` (see `docs/model_library.md`).

| File | Licence | Author | Source | SHA-256 (download) |
|---|---|---|---|---|
| `assets/models/barrel.glb` | CC0 | Kenney | https://opengameart.org/content/pirate-kit | 667ed2caf92954dd |
| `assets/models/bottle.glb` | CC0 | Kenney | https://opengameart.org/content/pirate-kit | 667ed2caf92954dd |
<!-- model-library:end -->
