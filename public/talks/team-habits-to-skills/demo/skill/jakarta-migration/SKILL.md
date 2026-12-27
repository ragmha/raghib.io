---
name: jakarta-migration
description: Move Java imports from javax to jakarta for a Jakarta EE 9 or later upgrade. Use when upgrading to Spring Boot 3 or Tomcat 10. Not for upgrades that stay on Java EE 8.
---

# Move javax imports to jakarta

Only Java EE packages moved. Packages that belong to the JDK keep their name.

| Import starts with | Do |
|---|---|
| `javax.servlet`, `javax.validation`, `javax.persistence` | Change to `jakarta` |
| `javax.annotation.PostConstruct`, `javax.annotation.PreDestroy` | Change to `jakarta` |
| `javax.sql`, `javax.crypto`, `javax.net`, `javax.naming` | Leave alone |

Good: `import jakarta.servlet.http.HttpServletRequest;`
Bad: `import jakarta.sql.DataSource;` There is no such package.

Not in the table? Stop and ask. Don't guess.

When you finish, run `python3 scripts/check.py <folder>` and fix what it lists.

Owner: name one person here. Remove this skill when the last service has moved.
