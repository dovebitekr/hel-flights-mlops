# hel-flight-mlops

Hourly snapshot collector and MLOps pipeline for Helsinki-Vantaa Airport (HEL) flight data via the Finavia Public Flights API.

## Quick Start (Data Collection)

### 1. Local test
```bash
export FINAVIA_API_KEY="YOUR_REGENERATED_API_KEY"
python scripts/collect_flights.py
```

### 2. Free 24/7 automated collection (GitHub Actions)
1. Create a new repository on GitHub (e.g. `hel-flight-mlops`).
2. Push this folder to GitHub:
   ```bash
   git init
   git add .
   git commit -m "chore: initial Finavia HEL hourly collector"
   git branch -M main
   git remote add origin https://github.com/<YOUR_USERNAME>/hel-flight-mlops.git
   git push -u origin main
   ```
3. In GitHub repository settings: **Settings → Secrets and variables → Actions → New repository secret**
   - Name: `FINAVIA_API_KEY`
   - Secret: your Finavia Primary key *(regenerate the key in Finavia Portal first if previously shared)*
4. Go to **Actions → Collect HEL Flight Snapshots → Run workflow** to verify it immediately. After that, it runs automatically every hour at `:05` UTC and stores compressed snapshots under `data/raw/YYYY-MM-DD/flights_HH.jsonl.gz` (~15 KB per hour).
