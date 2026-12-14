# Methodology

*Version 1.0*

The Prosperity List ranks founders by the wealth their companies have created **for people other than
themselves**. Jeff Bezos has pointed out that the more interesting number is not the share of Amazon he
owns but the much larger share he doesn't: wealth held by employees, pension funds, index investors and
everyone else who bought in. This list measures that number.

## The headline figure

```
Wealth created for others = Company value − Founders' stake
```

* **Company value** is the market value of *all* of a company's equity: every share class, listed or not.
* **Founders' stake** is the market value of the shares the founding team still owns economically.
* Everything else (employees' shares, institutions, retail investors, shares the founders have sold
  or donated, heirs' inherited shares) counts as wealth held by others.

The list ranks **one entry per company**. Co-founders are listed together so no company is counted twice.

## Who counts as a founder

The original founding team, as named by the company itself (company history pages, SEC filings) or, where
the company is silent, by well-documented public records. Each entry links to the source used. Rules:

* People who joined after founding are not founders, however important (e.g. a later CEO).
* Where founders are legally recognized by agreement (e.g. Tesla's 2009 settlement naming five
  co-founders), that agreement is followed.
* Deceased founders are included and marked †. Shares held by heirs or an estate distributed to heirs
  count as held by others; the founders' stake for a deceased founder is zero unless a stake is still
  reported in the founder's own name.

## Public companies

### Company value

For each share class: *shares outstanding × closing price*, summed across classes.

* **Shares outstanding** come from the cover page of the company's most recent 10-K, 10-Q, 20-F or
  40-F, read from the filing's XBRL data (`dei:EntityCommonStockSharesOutstanding`), class by class.
  The pipeline uses the newest filing automatically; a hand-entered figure with a cited source is used
  only when it is more recent.
* **Prices** are the official daily close on the listing exchange.
* **Unlisted classes** (e.g. Alphabet and Meta Class B super-voting shares) are valued at the price of the
  listed class they convert into, times the conversion ratio.
* **Depositary receipts** (ADRs/ADSs) are divided by the number of shares each receipt represents.
* **Other currencies** are converted to U.S. dollars at the European Central Bank's daily reference rates.

Basic shares outstanding are used, not fully diluted counts: unvested employee awards and options are not
yet anyone's wealth. Where the cover-page count includes issued-but-unearned shares (for example restricted
performance shares that are forfeited unless targets are met), they are subtracted from the count, and from
the founder's stake, with the adjustment and its source shown on the entry page.

### Founders' stake

Shares the founders **beneficially own economically**:

* Directly held shares, plus shares in trusts, LLCs and other entities they control.
* **Not** unexercised options, unvested RSUs, or other derivatives.
* **Not** shares already given to charities: foundations, donor-advised funds, charitable remainder trusts
  and similar entities. Those shares were given away and count toward "others".

How holdings are found:

1. **Proxy-statement baseline, rolled forward.** Where available, the starting point is the most recent
   complete count: the beneficial-ownership table in the company's proxy statement (DEF 14A), annual report
   or Schedule 13D/G, recorded with its footnotes applied (options, RSUs and charitable holdings removed;
   family trusts and controlled entities included). Every acquisition, sale, gift or conversion the founder
   reports on Forms 4 **after** that date is then added or subtracted. Transfers between a founder's own
   entities cancel out; gifts to a charity reduce the stake.
2. **Forms 3, 4 and 5 alone**, when no baseline has been recorded yet. For each distinct holding (share
   class × direct/indirect × holder) the pipeline takes the most recently reported "shares owned following
   the transaction". Because filers often relabel the same trust over the years, a holding counts only if
   it was re-reported within 180 days of the founder's newest filing for that class; older entries are
   listed on the entry page but not added up, and a warning appears if they are large.
3. **Estimates**, only when a class of holdings is undisclosed, are shown with an *Estimate* badge and the
   reasoning spelled out on the entry's page.

Super-voting classes reported as convertible securities are included; options and RSUs never are.
A founder's holding of a class is capped at that class's shares outstanding (and flagged).

If no holdings are on record, the founders' stake is treated as zero, and the entry says so.

## Private companies

Private companies are included because some of the largest wealth creators are private, but their numbers
are **estimates** and are always labeled that way.

* **Company value** is the most recent of: a priced funding round (post-money), an employee tender or
  secondary sale, or a mark disclosed by a registered fund in its SEC filings (Form N-PORT). The date and
  type are shown.
* **Founders' stakes** come from filings where they exist, otherwise from credible published reporting,
  cited on the entry page.
* Each private entry gets a **confidence grade**, the weakest of its inputs:
  * **A**: backed by a filing or an official company announcement.
  * **B**: multiple consistent, credible reports.
  * **C**: a single published estimate.
* Valuations older than about 18 months are flagged as stale.

## Accuracy gates

Every daily run checks each entry before publishing:

| Check | Effect |
|---|---|
| Missing price, share count or source for any share class | Entry fails |
| Closing price more than 7 days old | Entry fails |
| Founders' stake outside 0–100% | Entry fails |
| Company value moved more than 25% since the last run | Flagged for review |
| Share count more than 135 days old | Flagged |
| Founder holdings last reported more than ~18 months ago | Flagged |
| Holdings in filings differ from a recorded baseline by more than 25% | Flagged |
| Private valuation more than ~18 months old | Flagged as stale |

A failing entry is carried forward from its last good day, clearly marked. If more than 20% of entries
fail, nothing is published and the previous day's list stays up while a maintainer investigates.

## Timing

The list is rebuilt after the close of every NYSE trading day (22:30 UTC on weekdays, skipping exchange
holidays). Each day's results are committed to the public repository, so every past version of the list
can be audited.

## Known limitations

* **Share counts lag** by up to a quarter between periodic reports. Large buybacks or issuances in
  between are not reflected until the next filing.
* **Forms 4 can be incomplete.** Some insiders report only direct holdings or relabel trusts. Entries
  with a recorded proxy baseline avoid this; entries without one rely on the 180-day rule and are the
  most likely to be off. Baselines are being added entry by entry.
* **Former insiders** (founders who left the board and own under 10%) stop filing. Their last disclosed
  stake is used and flagged as dated.
* **Prices** come from a free, unofficial data feed (Yahoo Finance's public chart endpoint). Big moves are
  flagged for review; a second free source will be added for cross-checks.
* **Private valuations** are points in time, often set in negotiations that include investor protections,
  so they can overstate what common shares are worth.
* "Wealth created for others" is a snapshot of value held by others **today**. It does not count dividends
  paid, buybacks, or wages: value already handed out over the company's history.

## Corrections

Spotted an error? Open an issue on GitHub with a link to the source document. Corrections and
methodology changes are recorded in the public changelog.
