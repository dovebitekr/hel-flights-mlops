# hel-flights-mlops

Hourly snapshot collector and MLOps pipeline for Helsinki-Vantaa Airport (HEL) flight data via the Finavia Public Flights API, stored in Cloudflare R2 (S3-compatible object storage).

## Architecture (Data Collection)
- **Source**: Finavia Public Flights API (`dep` + `arr` for `HEL`)
- **Scheduler**: GitHub Actions (`cron: "5 * * * *"`) — 0 EUR/month
- **Storage**: Cloudflare R2 (`s3://<R2_BUCKET_NAME>/raw/YYYY-MM-DD/flights_HH.jsonl.gz`, ~20 KB/hour)
- **Code/Data Separation**: Raw snapshots are never committed to Git; `data/` is gitignored.

## Required GitHub Actions Secrets
- `FINAVIA_API_KEY`
- `R2_ENDPOINT_URL`
- `R2_ACCESS_KEY_ID`
- `R2_SECRET_ACCESS_KEY`
- `R2_BUCKET_NAME`
