# HackMate – Administrator Guide

## 1. Admin Access
- Admin privileges are controlled by `users.is_admin = true` in PostgreSQL and enforced on every `/api/v1/admin/*` and hackathon management route.
- To promote an initial pilot admin:
  ```bash
  docker exec -it student-collab-postgres-1 psql -U "$POSTGRES_USER" -d student_collab -c "UPDATE users SET is_admin = true WHERE email = 'admin@college.edu';"
  ```

## 2. Admin Dashboard Capabilities
1. **Platform Stats:** View total/active users, published hackathons, teams, and community posts.
2. **Identity Verification Queue:** Review student verification requests (`pending` → `approved` / `rejected`) with audit notes.
3. **User Management:** Activate or deactivate user accounts (admins cannot deactivate or demote themselves).
4. **Hackathon Management:** Create drafts, publish, archive, or delete hackathons.
5. **Community Moderation:** Review reported posts and hide/unhide inappropriate content.
