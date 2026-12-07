# Annapurna Infrastructure & Operations

## Reservation Expiry Worker

Run a single pass (suitable for cron or scheduled jobs):

```bash
cd backend
python -m workers.reservation_expiry --once
```

Run continuously as a worker process:

```bash
cd backend
python -m workers.reservation_expiry --interval 60
```

## Owner Account Provisioning

Idempotently create or verify an owner/admin account using environment variables (never hardcode credentials):

```bash
cd backend
OWNER_NAME="Store Owner" OWNER_PHONE="+919999999999" OWNER_EMAIL="owner@example.com" OWNER_PASSWORD="<secret>" python -m scripts.create_owner
```
