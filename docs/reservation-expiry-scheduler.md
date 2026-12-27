# Staging Reservation-Expiry Scheduler (GitHub Actions)

This repository includes a zero-cost scheduled workflow at `.github/workflows/reservation-expiry.yml` to run the reservation-expiry worker against the **staging** database only.

## How It Works

- **Command:** `python -m workers.reservation_expiry --once` (run from `backend/`).
- **Schedule:** `*/5 * * * *` (approximately every 5 minutes) plus manual `workflow_dispatch`.
- **Database Secret:** Reads `STAGING_DATABASE_URL` from GitHub Actions encrypted repository secrets and sets `APP_ENV=staging`.
- **Concurrency:** Uses `concurrency.group: reservation-expiry-staging` with `cancel-in-progress: false` so overlapping runs do not execute concurrently.

## Important Limitations

1. **Staging only:** Never point `STAGING_DATABASE_URL` (or this workflow) at a production database without explicit approval.
2. **Best-effort timing:** GitHub Actions `schedule` triggers are best-effort and may run several minutes late (or occasionally be skipped under high GitHub Actions queue load). Exact real-time execution is not guaranteed.
3. **Usage limits:** Running every 5 minutes triggers ~8,640 workflow runs per month. Public repositories have free standard-runner minutes, whereas private repositories consume monthly included Actions minutes.
4. **Not a production scheduler:** This is a zero-cost staging solution. For production, use a managed scheduler or always-on worker such as:
   - Render Cron Job (`python -m workers.reservation_expiry --once`)
   - Render Background Worker (`python -m workers.reservation_expiry --interval 60`)
   - Google Cloud Run Jobs + Cloud Scheduler, or an equivalent managed cron runner.
