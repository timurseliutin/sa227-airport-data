# sa227-airport-data

Airport and runway database for **SA227 Performance**, rebuilt for every 28-day AIRAC cycle.

- **United States:** FAA NASR 28-day subscription (APT CSV): runway lengths, declared distances (TORA, TODA, ASDA, LDA), displaced thresholds, runway end elevations, true alignment. Official, public domain.
- **Canada and Mexico** (and **Australia** from app 1.1): [OurAirports](https://github.com/davidmegginson/ourairports-data) (Unlicense). Community data, **not an official source**; the app marks it so. Airports with no known elevation are left out (the pilot enters their data).
- **Magnetic variation:** World Magnetic Model 2025 at the cycle date.
- Runways 2,000 ft and longer; no water runways or helipads.

## Files
- `dist/manifest.json` → `dist/airports-<cycle>.json`: US, Canada, Mexico. Read by app 1.0.
- `dist/manifest-v3.json` → `dist/airports-v3-<cycle>.json`: US, Canada, Mexico, Australia. Read by app 1.1 and later.
- A manifest lists the current and next cycle with effective and expiry dates, file size and SHA-256. Database format: `tools/build_db.py`.

FAA posts each cycle 28 days before it becomes effective, so the next cycle is published early. The app downloads it ahead and switches on its effective date, even offline.

## How it updates
GitHub Actions (`.github/workflows/build.yml`) runs daily. When a cycle is missing it downloads NASR and OurAirports, builds, **checks** (counts, control airports and runways, value ranges) and commits. A database that fails its check is not published and the app keeps the data it has; the other series still updates, and the job fails so GitHub sends an email.
Run by hand: Actions › build-airport-data › Run workflow.

Not for navigation. Always check the current chart supplement and NOTAMs.
