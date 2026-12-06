# Developer site

Static, bilingual (EN/TR) developer website for GitHub Pages. No JavaScript, no analytics, no tracking, no external fonts or services. Python 3 standard library only.

## Layout
```
src/site.json            developer name, contact e-mail, base URL, copyright year, app-ads lines, approval flag
src/i18n.json            UI strings (EN/TR)
src/apps/<id>/app.json   one file per app: names, texts (EN/TR), features, FAQ, App Store ID and link switch
src/apps/<id>/privacy.{en,tr}.md   privacy policy sources ({{developer_name}}, {{contact_email}}, {{privacy_effective_date}})
src/static/              style.css, assets/, .nojekyll (copied as-is)
build.py                 generator
tests/site_check.py      local checks (links, placeholders, parity, app-ads, contrast ...)
docs/                    GENERATED site = GitHub Pages source (branch main, folder /docs)
preview/                 generated preview with sample values (git-ignored, never publish)
```
URLs: everything lives under `/chilipir/` (`site.json` → `site_prefix`): `/chilipir/en/`, `/chilipir/tr/`, `/chilipir/{lang}/apps/<id>/`, `.../support/`, `.../privacy/`. The host root holds only `/app-ads.txt` (+ `robots.txt`, `404.html`, `.nojekyll`); there is no root home page.

## Run locally
```bash
python3 build.py --preview            # sample values -> preview/
cd preview && python3 -m http.server 8765   # open http://127.0.0.1:8765/chilipir/en/
python3 tests/site_check.py preview
```

## Publish build
Fill `src/site.json` (`developer_name`, `contact_email`, `base_url`, `privacy_effective_date`) and set `"privacy_approved": true` only after the privacy policy was reviewed. Then:
```bash
python3 build.py && python3 tests/site_check.py docs
```
The publish build **refuses to run** while any required value is empty or a placeholder is left in a policy.

## Add a new game/app
1. Copy `src/apps/chilipir/` to `src/apps/<new-id>/`, edit `app.json` (all texts in `en` and `tr`), add `icon` to `src/static/assets/`, write `privacy.en.md` / `privacy.tr.md`.
2. Rebuild. The app appears on the home page, in `/apps/`, and gets its own page, support and privacy URLs. Do not add apps that are not ready.

## Update a privacy policy
Edit `src/apps/<id>/privacy.<lang>.md` (both languages together), update `privacy_effective_date` in `site.json`, rebuild.

## Add the App Store link
The site says nothing about release status. When the App Store page is live, set `"app_store_link_enabled": true` in `src/apps/<id>/app.json` (the link is built from `app_store_id`) and rebuild.

## app-ads.txt
Lines live in `site.json` → `admob_app_ads_lines` and are written to `/app-ads.txt` (host root). Compare them with the snippet in the AdMob console (Apps → app-ads.txt) before publishing. Google reads it from `https://<host>/app-ads.txt` using the host of the Marketing URL entered in App Store Connect.

## Deploy (GitHub Pages)
Repository `<account>.github.io` (user/organization site), Settings → Pages → Deploy from branch → `main` / `/docs`. After changing sources: `python3 build.py`, commit, push. Free plans need a public repository, so keep only this site in it.

## Dependencies
Python 3 (standard library). No packages. Optional for screenshots: any headless Chromium.
