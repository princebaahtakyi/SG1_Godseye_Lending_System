-- SG1 initial schema
CREATE TABLE IF NOT EXISTS borrower (
    id SERIAL PRIMARY KEY,
    first_name TEXT,
    last_name TEXT,
    phone TEXT,
    email TEXT,
    created_at TIMESTAMP DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS loan (
    id SERIAL PRIMARY KEY,
    borrower_id INTEGER REFERENCES borrower(id),
    amount NUMERIC,
    term_months INTEGER,
    interest_rate NUMERIC,
    status TEXT,
    created_at TIMESTAMP DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS payment (
    id SERIAL PRIMARY KEY,
    loan_id INTEGER REFERENCES loan(id),
    amount NUMERIC,
    paid_at TIMESTAMP
);
