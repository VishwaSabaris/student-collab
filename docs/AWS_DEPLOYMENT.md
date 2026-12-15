# HackMate – AWS Deployment Architecture & Readiness

**Status:** Deployment configuration prepared; **no AWS resources have been created**.

## 1. Recommended Architecture
- **Frontend:** Amazon S3 + Amazon CloudFront (serves static `frontend/dist` bundle over HTTPS).
- **Backend API:** Amazon ECS Fargate running `backend/Dockerfile` behind an Application Load Balancer (ALB) with AWS Certificate Manager (ACM) HTTPS termination.
- **Database:** Amazon RDS for PostgreSQL 16 (Multi-AZ for production, Single-AZ `db.t4g.micro` for pilot) in private subnets.
- **Container Registry:** Amazon ECR for backend Docker images.
- **Secrets:** AWS Secrets Manager (`DATABASE_URL`, `JWT_SECRET`, `SMTP_PASSWORD`, `GITHUB_CLIENT_SECRET`).
- **Observability:** Amazon CloudWatch Logs + ALB 5xx / RDS CPU & storage alarms.
- **Scheduled Jobs:** Amazon EventBridge Scheduler running `python -m scripts.send_deadline_reminders` as an ECS Fargate one-off task every 6 hours.

## 2. Safe Production Migration Procedure
1. Take an automated or manual RDS snapshot before deploying.
2. Review the Alembic migration script in `backend/migrations/versions/`.
3. Run `alembic upgrade head` via a controlled one-off ECS task (never auto-run destructive migrations on every container boot).
4. Verify `/health` and `/health/db` before shifting ALB target traffic.

## 3. Cost Categories (Pilot Estimate)
- ECS Fargate (1–2 vCPU / 1–2 GB RAM), RDS PostgreSQL (`db.t4g.micro`), ALB, S3 + CloudFront, CloudWatch Logs, and Secrets Manager.
