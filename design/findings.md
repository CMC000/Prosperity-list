# Design review: findings

*Phase 1 of the redesign. Pages were rendered and checked at 375, 768, 1280 and 1440 px, with keyboard-only
navigation tested on the home page. Screenshots: `design/before/`. Nothing has been changed yet.*

**What the site is for:** people curious about wealth creation and founders browse a ranking and open an entry
to see how its number was calculated. **The one thing they must be able to do:** scan the ranking and
trust each number by seeing where it came from.

Three lenses were used: `ui-review` (senior-designer audit), `design-critique` (first impression, hierarchy,
consistency) and `ui-compare` (against how ranked lists and detail pages are usually designed). The comparison
skill's library of real product screens (UXKIN) was not connected, so the comparison draws on well-known public
conventions of the products named below, not on screens opened during this review.

## First impression (2 seconds)

A tidy spreadsheet with a serif title. It is credible and calm, but it reads as a report, not a product.
The eye lands on the page title (which repeats the logo), then on three equal stat boxes. The headline finding,
**$28.9T created for others**, carries no more weight than "Dec 11, 2026". Nothing about it says
*prosperity*: there is no warmth, colour field, or sense of the people behind the numbers.

## Findings, most important first

### Must fix
1. **The phone list is broken.** At 375 px, the full table is squeezed into a scrolling box. The name column
   wraps every founder onto 3–6 lines, and the main number ("wealth created for others") sits half off-screen
   behind a sideways scroll. One entry is ~140 px tall; the page is 8,500 px long. *Fix:* on phones, each entry
   becomes a two-line row or card: rank, monogram, lead founder ("+2 co-founders"), company, and the big number
   on the right. Company value, % and 1-day change move into the entry page or a second line.
2. **Entry-page tables collapse on phones.** Share-class and holdings tables run 5 columns at 375 px. Labels wrap
   word by word ("Class B common stock (10 votes…" takes 9 lines), and the Sources column is cut off entirely.
   The founders' stake table for Alphabet is ~2,000 px of mostly empty space. *Fix:* render these as stacked
   rows on small screens (label above, values side by side, source as a link row), and shorten class labels
   ("Class B · 10 votes") with the full description in a tooltip or footnote.
3. **Tap targets are too small.** The nav links (~20 px tall), sort buttons in column headers and the
   "Living founders only" checkbox are well under 44×44 px. *Fix:* 44 px minimum hit areas; filters as pill
   buttons.
4. **The founders' colour fails non-text contrast.** The gold founders' segment (#d08a1c) on white measures
   2.86:1, under the 3:1 that WCAG 1.4.11 asks of graphics. The palette validator flagged this. On the home page
   the bar carries no label, though the "Founders own" column states the same value. *Fix:* a deeper founders'
   colour, plus a 2px gap between segments (already present).

### Should fix
5. **Weak hierarchy in the hero.** The site name appears twice (logo and H1), and the real story, the total, sits
   in a small box. *Fix:* make the finding the headline ("$28.9 trillion created for other people"), with
   the explainer beneath and the date as a quiet line, not a card.
6. **Every row looks the same.** 51 identical table rows give no sense of scale: #1 ($4.9T) and #51 ($7.5B) look
   equally important. *Fix:* feature the top 10 as larger cards; let the bar lengths across rows show relative
   size (bars scaled to #1, not 100% each); keep the full list compact below.
7. **Long founder lists swamp the name column.** "Ali Ghodsi, Ion Stoica, Matei Zaharia, Andy Konwinski…" (7
   names) dominates the row. *Fix:* lead with the best-known founder or company, then "& 6 co-founders"; show all
   names on the entry page.
8. **"Note" badges say nothing.** 30+ rows carry a yellow "Note" that only explains itself on hover (impossible
   on touch). *Fix:* drop the badge from the list; on the entry page, show the notes as clear inline callouts.
   Reserve a list badge for what changes how to read the number: *Estimate* (private) and *Dated* (stale stake).
9. **Generic look.** The serif-on-cream with a green accent matches the "AI default report" look the design
   guidance warns about. Cards are plain bordered boxes; everything left-aligned at the same rhythm. *Fix:* a
   committed palette and type pairing, rounded cards with soft shadows instead of hairline borders, and one
   strong colour field (see direction options in phase 2).
10. **The "How this number is calculated" block is a code box.** Monospace on grey reads like developer output.
    *Fix:* three clean steps with large numbers (Company value − Founders' stake = Wealth for others), like a
    receipt or a price breakdown.

### Nice to have
11. Empty history panel ("a chart appears once there are two days of data") takes a full section. Collapse it
    into one muted line until there are enough points.
12. A 1-day change column of "—" for every row. Hide it until data exists.
13. A "deceased" dagger (†) is unexplained in the list for first-time readers; add it to a small legend near the
    filters (it is there, but below the table).
14. Keyboard focus: the select shows a visible focus ring, but sort buttons and links rely on the browser
    default. Use one consistent focus ring.
15. Dark mode doesn't exist; many readers browse at night. Add it from the same palette.

## Comparison with familiar products

No product screens were opened (UXKIN not connected); this table reflects each product's well-known public
patterns.

| Pattern | Airbnb (listing cards, listing page) | Forbes 400 / Bloomberg Billionaires | Prosperity List today |
|---|---|---|---|
| Unit of browsing | Image-led **card** with 2–3 short lines, the key fact (price) bold | **Row** per person with rank, photo, name, one big number, change | Table row with 6 columns |
| Identity | Large photo | Portrait | None |
| Phone layout | Single column of cards; nothing scrolls sideways | Rank · name · number on one line; detail on tap | Squeezed table with sideways scroll |
| Detail page | Hero, key facts as a scannable list, sticky summary card, details in sections | Profile header, big number, short facts, chart | Hero number, then dense tables |
| Breakdown of a number | Price breakdown as clean line items with a total | Simple facts list | Monospace code box |
| Filters | Rounded pill chips, scrollable row | Simple tabs / dropdowns | Native select + checkbox |
| Feel | Generous white space, soft radius (12–16px), soft shadows, one confident accent | Editorial, data-dense, restrained | Editorial, data-dense, slightly cramped on phones |

**What most do:** one big number per entry, an identity element at the left, very few columns on phones, and
detail on tap. **Where we differ:** no identity element and a desktop table forced onto phones; our sourcing
depth is a genuine strength none of them show this openly. **What to borrow:** Airbnb's card rhythm, pill
filters, price-breakdown style and rounded, soft surfaces; Bloomberg's one-line rank rows for the long list.

## What already works
- Honest, specific copy and a real source link on every number. This is the product's edge; the redesign
  should make it *more* visible, not less.
- Clean number formatting (tabular figures, $T/$B), and the ownership split bar is a strong, simple idea.
- No sideways page scroll at any width; the methodology reads well.

## Decisions for the user (phase 2)
- Pick one of 2–3 visual directions from the mock-ups.
- Whether the list leads with the company or the lead founder (affects card titles).
