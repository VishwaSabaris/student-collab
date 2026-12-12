# HackMate – Database Backup & Recovery

## 1. Backup Strategy & Retention
- **Production / Pilot (AWS RDS):** Enable automated daily RDS snapshots (7–14 day retention) + transaction logs for Point-in-Time Recovery (PITR).
- **Pre-Migration Snapshots:** Always take a manual snapshot before running `alembic upgrade head`.
- **Local / Self-Hosted PostgreSQL:** Daily `pg_dump` in custom format (`-Fc`).

## 2. Backup & Restore Commands

Create backup:
```bash
pg_dump -h localhost -p 5433 -U student_collab_app -Fc -f hackmate_backup_$(date +%F).dump student_collab
```

Restore into a clean database:
```bash
createdb -h localhost -p 5433 -U student_collab_app student_collab_restored
pg_restore -h localhost -p 5433 -U student_collab_app -d student_collab_restored --no-owner hackmate_backup_YYYY-MM-DD.dump
```

## 3. Verification Status
- **Backup configured:** Documented for RDS and `pg_dump`.
- **Backup created / restored / recovery procedure verified:** **Not yet executed** against a production/pilot RDS snapshot. Run a restore drill into a staging database before pilot launch.
