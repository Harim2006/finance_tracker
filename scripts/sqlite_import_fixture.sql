PRAGMA foreign_keys = ON;
CREATE TABLE envelopes (id INTEGER PRIMARY KEY, name TEXT, monthly_allocation REAL, current_balance REAL,
    overspend_rule TEXT, rollover_enabled INTEGER, created_at TEXT, last_rollover_date TEXT);
CREATE TABLE transactions (id INTEGER PRIMARY KEY, envelope_id INTEGER REFERENCES envelopes(id),
    amount REAL, date TEXT, description TEXT, merchant TEXT, category TEXT);
CREATE TABLE envelope_history (id INTEGER PRIMARY KEY, envelope_id INTEGER REFERENCES envelopes(id),
    month TEXT, allocated REAL, spent REAL, rolled_over REAL);
CREATE TABLE category_rules (id INTEGER PRIMARY KEY, merchant_pattern TEXT,
    envelope_id INTEGER REFERENCES envelopes(id), priority INTEGER);
CREATE TABLE bills (id INTEGER PRIMARY KEY, name TEXT, amount REAL, frequency TEXT,
    due_day INTEGER, category TEXT, auto_pay INTEGER, next_due_date TEXT, created_at TEXT, active INTEGER);
CREATE TABLE bill_payments (id INTEGER PRIMARY KEY, bill_id INTEGER REFERENCES bills(id),
    due_date TEXT, paid_date TEXT, amount_paid REAL, status TEXT);

INSERT INTO envelopes VALUES (701, 'Historical synthetic envelope', 60, 52.65, 'stop', 1, '2025-05-01T15:30:00.123456', '2025-05');
INSERT INTO transactions VALUES (711, 701, 7.35, datetime('now','-1 day'), 'Historical expense', 'Synthetic market', NULL);
INSERT INTO envelope_history VALUES (721, 701, '2025-05', 60, 7.35, 52.65);
INSERT INTO category_rules VALUES (731, 'Synthetic market', 701, 10);
INSERT INTO bills VALUES (701, 'Historical synthetic bill', 22.50, 'yearly', 365, 'utilities', 0, '2030-12-31', '2025-01-01T09:15:00.456789', 1);
INSERT INTO bill_payments VALUES (741, 701, '2025-12-31', '2025-12-30', 22.50, 'paid');
