# HackMate – Environment Configuration

See `.env.example` in the repository root. Never commit `.env` or real secrets.

| Variable | Required | Description | Example / Placeholder |
| --- | --- | --- | --- |
| `APP_ENV` | Optional | Environment name | `development` / `production` |
| `POSTGRES_DB` | Local | PostgreSQL database name | `student_collab` |
| `POSTGRES_USER` | Local | PostgreSQL username | `student_collab_app` |
| `POSTGRES_PASSWORD` | Local | PostgreSQL password | `replace_with_a_local_password` |
| `POSTGRES_HOST` | Local | PostgreSQL host | `localhost` |
| `POSTGRES_PORT` | Local | PostgreSQL port | `5433` |
| `DATABASE_URL` | Cloud | Full PostgreSQL URL (used when `POSTGRES_*` not set) | `postgresql+psycopg://user:pass@rds-host:5432/hackmate` |
| `JWT_SECRET` | **Yes** | Signing key (≥ 32 characters) | `replace_with_random_32_plus_char_secret` |
| `CORS_ORIGINS` | **Yes** | Comma-separated allowed frontend origins | `https://hackmate.example.edu` |
| `FRONTEND_URL` | **Yes** | Public frontend base URL for email links | `https://hackmate.example.edu` |
| `SMTP_HOST` | For email | SMTP server hostname | `email-smtp.us-east-1.amazonaws.com` |
| `SMTP_PORT` | For email | SMTP port (`587` STARTTLS) | `587` |
| `SMTP_USER` | For email | SMTP username | `smtp_user` |
| `SMTP_PASSWORD` | For email | SMTP password | `smtp_password` |
| `SMTP_FROM` | For email | Verified sender address | `noreply@hackmate.example.edu` |
| `SMTP_USE_TLS` | For email | Enable STARTTLS | `true` |
| `GITHUB_CLIENT_ID` | For GitHub OAuth | GitHub OAuth App Client ID | `replace_with_github_client_id` |
| `GITHUB_CLIENT_SECRET` | For GitHub OAuth | GitHub OAuth App Client Secret | `replace_with_github_client_secret` |
| `GITHUB_REDIRECT_URI` | For GitHub OAuth | OAuth callback URL | `https://hackmate.example.edu/` |
| `VITE_API_BASE_URL` | Frontend | Backend API base URL | `https://api.hackmate.example.edu` |
