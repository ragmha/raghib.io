# Export customers to CSV

Outcome: support can open today's customer list in a spreadsheet.

In scope: name, email, plan. One button, one file.
Out of scope: filters, schedules, other formats, new dependencies.

Acceptance
1. WHEN there are no customers THE SYSTEM SHALL return the header row only.
2. WHEN a value holds a comma, quote or line break THE SYSTEM SHALL keep it in one cell.
3. THE SYSTEM SHALL sort rows by email.
4. WHEN a value starts with = + - or @ THE SYSTEM SHALL put a single quote before it.
5. THE SYSTEM SHALL export only name, email and plan.

Ask before you: add a dependency, change the customer table, or add a setting.
