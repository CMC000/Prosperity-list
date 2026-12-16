# The Prosperity List

A Forbes-400-style list that ranks founders by the **wealth their companies have created for other people**
(company value minus what the founders still own) instead of by the founders' own net worth.

> Inspired by Jeff Bezos's point that the share of Amazon he *doesn't* own is the more interesting number,
> and by Tobi Lütke's conversation with David Senra.

* **Free and public:** built only from public data: SEC EDGAR filings, daily closing prices and ECB exchange rates.
* **Updated daily:** a GitHub Action rebuilds the list after every NYSE trading day and publishes it to GitHub Pages.
* **Auditable:** every number on the site links to its source document, and every day's results are committed to
  [`data/`](data/).
* **Methodology:** see [METHODOLOGY.md](METHODOLOGY.md) (also published on the site).

## How it works

```
registry/companies/*.yaml   who the founders are, the company's share classes, CIKs, cited baselines
        │
        ▼
pipeline/  (Python)
  providers/sec.py     latest 10-K/10-Q cover-page share counts (XBRL), Forms 3/4/5 holdings
  providers/prices.py  daily closes        providers/fx.py   ECB reference rates
  holdings.py          founders' shares: newest of Forms 4 vs. cited baseline, per class
  compute.py           company value − founders' stake = wealth created for others
  validate.py          accuracy gates (fail / flag)
  build.py             writes data/latest.json, data/history/<date>.json, data/series.json
        │
        ▼
site/  (Astro static site)  ranking table, per-entry breakdowns, methodology, sources, changelog
```

## Running it locally

```bash
pip install -r requirements.txt
export SEC_USER_AGENT="Your Name your-email@example.org"   # required by the SEC for automated access

python -m pytest -q                                   # unit tests (no network)
python -m pipeline.registry                           # validate the registry
python -m pipeline.build --only amazon                # compute one entry, print JSON
python -m pipeline.build --date 2026-12-11 --force    # full run for a given close, writes data/

cd site && npm install && npm run dev                 # http://localhost:4321/Prosperity-list/
```

The first full run downloads every founder's insider filings (several thousand small documents, a few
minutes); they are cached in `.cache/` and later runs only fetch what is new.

## Deploying

1. **Repository → Settings → Secrets and variables → Actions:** add a secret `SEC_USER_AGENT`, e.g.
   `Prosperity List admin@yourdomain.org`. The SEC asks automated clients to identify themselves.
2. **Settings → Pages → Build and deployment → Source:** GitHub Actions.
3. Merge to `main`. The **Daily update** workflow runs at 22:30 UTC on weekdays (skipping exchange holidays);
   run it by hand from the Actions tab at any time. If a run fails validation, it publishes nothing,
   opens an issue, and the previous day's list stays live.

If the deploy job is rejected with "Branch ... is not allowed to deploy to github-pages due to environment protection
rules", add the branch under **Settings → Environments → github-pages → Deployment branches and tags** (GitHub only
allows the default branch at the moment Pages is first enabled), and set `main` as the default branch.

For a custom domain, set `SITE_URL` and `BASE_PATH=""` in the workflow's build step.

## Adding a company

```bash
python tools/inspect_issuer.py TICKER          # CIK, share classes (XBRL members), active insiders, security titles
python tools/find_cik.py "Lastname Firstname"  # a founder's EDGAR CIK
```

Create `registry/companies/<slug>.yaml` (copy a similar entry; [schema](schema/company.schema.json)), then:

```bash
python -m pipeline.registry && python tools/check_registry.py && python -m pipeline.build --only <slug>
```

Then reconcile the founders' holdings to the company's latest proxy statement and record them as a baseline.
The pipeline rolls it forward with every later Form 4 transaction:

```bash
python tools/proxy_table.py <CIK> "Founder Name"     # the founder's ownership row and footnote
python tools/add_baseline.py <slug> "Founder Name" <class> <shares> <as-of date> <proxy URL> "<title>" "<note>"
```

Apply the footnote: drop options, RSUs and charitable holdings; keep family trusts and controlled entities. Private companies use `valuations` and
`founder_stakes` with a source and confidence grade for every number.

## Data sources and licensing

* SEC EDGAR data is U.S. government work and in the public domain.
* Prices come from Yahoo Finance's public chart endpoint (unofficial); see the methodology's limitations.
* ECB reference rates are published for information purposes by the European Central Bank.

Nothing on this site is investment advice.
