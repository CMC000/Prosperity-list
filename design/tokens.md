# Design directions (phase 2)

**Subject:** a public ranking of founders by the wealth their companies created for *other people*.
**Audience:** curious readers, founders, investors and journalists, mostly on phones.
**Primary job:** feel the scale of shared prosperity in one glance, then browse and trust each number.
**Constraints:** no photos or logos; founder-first titles; Airbnb-level warmth and finish without Airbnb's
brand (no Cereal, no coral, no logo shapes).

The subject's characteristic image is **a whole company with a founders' sliver**: most of the value sits with
everyone else. Each direction makes that picture its one memorable element.

## A · Open house (warm, product-like)
- **Colour:** white #FFFFFF ground · ink #222222 · mist #F4F5F4 (surfaces) · sea #0072B5 (held by others; passes the palette check, teal read as grey) ·
  ochre #A86A06 (held by founders; deep enough for 3:1 on white) · sky #E3F1F2 (soft fills).
- **Type:** Figtree (one friendly geometric family): 800 for the headline number, 600 names, 400 body.
- **Layout:** headline sentence at left, a **mosaic** (treemap) of the top companies at right, each tile with its
  founders' sliver in ochre. Top 10 as rounded cards (16px radius, layered shadow), long list as quiet rows with
  bars scaled to #1. Left-aligned throughout.
```
 Prosperity List                     The list  How it works  Sources
 $28.9 trillion           ┌──────────┬─────┬───┐
 created for              │  Apple   │Alph.│NV │
 other people.            ├──────┬───┼─────┼───┤
 51 founding teams …      │ MSFT │AMZN│Meta │.. │
 (All)(Public)(Private)   └──────┴───┴─────┴───┘
 [card][card][card][card][card]
 11 ○ Name · Company ▬▬▬▬▬▬▬▬▬▬▬     $460B
```

## B · Graphics desk (editorial data)
- **Colour:** blush #FFE3DC ground · ink #1A1817 · ocean #006FA8 (others) · claret #990F3D (founders) ·
  white cards.
- **Type:** Libre Franklin 800 headline / 400 body.
- **Layout:** the finding as a big headline top-left; one wide **annotated bar chart** of the top 10, each bar
  split ocean/claret with labels in place; small-multiple cards beneath.

## C · Monochrome plus one (bold, poster-like)
- **Colour:** white · black #000000 · one field of mint #B8F5D0 · grey #6B6B6B for secondary text.
- **Type:** Space Grotesk 700 display / Inter 400–600 body.
- **Layout:** half the first screen is a mint field holding the number; the other half a **100-dot grid**
  (each dot = 1% of combined value; 92 filled for others, 8 outlined for founders). Cards and rows below in
  strict black and white.

## Review against generic defaults (what I changed)
- Dropped the current cream + serif + green look: it is the most common generated-report style.
- Avoided a dark ground with a neon accent, all-caps eyebrows, monospace labels, middle-dot meta strings and
  "→" links. Meta lines use plain commas and line breaks instead.
- Avoided "identical cards everywhere": only the top 10 are cards; the long list is rows, so hierarchy follows
  rank. Radius varies by role (cards 16px, chips full pill, tiles 6px).
- One bold element per direction (mosaic / annotated chart / dot field); everything else stays quiet.

## Shared rules (whichever direction wins)
- Founder-first titles: lead founder, then "& N co-founders"; company on the line below.
- Monogram: lead founder's initials on a flat tint picked from the palette by slug, so it never changes.
- Badges only where they change how to read a number: *Estimate* (private), *Dated* (stale stake).
- 44px targets, visible focus ring, prefers-reduced-motion respected, light and dark themes.
- Founders' colour must clear 3:1 against its ground; checked with the dataviz palette validator.
