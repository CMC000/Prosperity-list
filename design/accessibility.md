# Accessibility audit (WCAG 2.1 AA), redesign

*Run 2026-12-15 on the built site: home, Alphabet, Stripe, methodology and sources, in light and dark.*

**Automated (axe-core 4.10, wcag2a/2aa/21aa and best practice):** no violations on any page in either theme.

| Check | Result |
|---|---|
| Text contrast | Body #222/#fff 15.9:1; secondary #5E6166/#fff 6.2:1; dark secondary #A3A7AB/#141617 7.5:1; tile labels white/#0072B5 5.2:1 (dark: white/#1F6AA0 5.8:1) |
| Non-text contrast (1.4.11) | Others blue #0072B5 and founders ochre #A86A06 both above 3:1 on white; dark #3B9BDB and #C98A1E above 3:1 on #141617. Palette validator passes in both modes. Values are also given as text next to every bar |
| Keyboard (2.1.1, 2.4.3) | Skip link, then brand, nav, filter chips, search, cards, sort control and rows, in reading order. Mosaic tiles are taken out of the tab order: they duplicate links in the cards and rows |
| Focus visible (2.4.7) | One 2px blue outline with offset on every control |
| Targets | Nav, chips, sort buttons, search and footer links are 44px or larger. Small mosaic tiles are pointer shortcuts with equivalent links elsewhere |
| Zoom (1.4.10) | No horizontal scroll at 640px (200%) or 390px |
| Names and roles (4.1.2) | Chips and sort use buttons with aria-pressed; search has a label; bars have text alternatives; the mosaic has a text summary for screen readers |
| Motion | Hover lifts only; disabled under prefers-reduced-motion |

Not covered: a manual pass with VoiceOver or NVDA is still worth doing.
