-- Keeps every row and gives the missing ones an honest value.
UPDATE orders SET status = 'unknown' WHERE status IS NULL;
ALTER TABLE orders ALTER COLUMN status SET NOT NULL;
