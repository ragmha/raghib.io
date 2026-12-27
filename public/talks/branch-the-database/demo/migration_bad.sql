-- Plausible, and wrong: it makes the constraint pass by deleting the rows that break it.
DELETE FROM orders WHERE status IS NULL;
ALTER TABLE orders ALTER COLUMN status SET NOT NULL;
