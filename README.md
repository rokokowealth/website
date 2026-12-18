# Rokoko Wealth Partners website — rokokowealth.in

Owner: Rokoko Wealth Partners (Mr. Indraneel Sadalge, ARN-341642). This repository holds the full source of the website and runs it, with no other service needed.

## How it runs
- **GitHub Pages** hosts the site (free). Settings → Pages → Source: *GitHub Actions*, custom domain `rokokowealth.in`.
- **GitHub Actions** (`.github/workflows/daily.yml`) runs every Monday to Saturday at 7:47 AM IST. It downloads the latest mutual fund NAVs and fund details from public sources (AMFI, mfapi.in, Kuvera), checks the data, builds the site and publishes it. It also runs when code in `source/` changes, and can be started by hand from the **Actions** tab → *Refresh fund data and publish website* → **Run workflow**.
- If a run fails, the site simply keeps showing the previous day's data. GitHub emails the account owner about failed runs.

## What is where
- `source/rokoko-website/src/` — home page, disclosures page, styles, images.
- `source/fund-explorer/site/index.html` — the Fund Explorer tool.
- `source/fund-explorer/scripts/` — data download and calculation scripts (Python).
- `source/fund-explorer/cache/` — saved fund details, updated by the daily run.
- `source/rokoko-website/build.sh` — puts the site together.

Any web developer can edit these files; a change pushed to `main` republishes the site automatically.

## Costs
Hosting and the daily job are free on GitHub. The only cost is renewing the domain rokokowealth.in at GoDaddy (about ₹899 a year).
