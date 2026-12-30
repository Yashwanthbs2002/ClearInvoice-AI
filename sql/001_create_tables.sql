-- One row per vendor.
CREATE TABLE vendors (
    vendor_code text PRIMARY KEY,
    vendor_name text NOT NULL
);

-- One row per invoice: the facts that do not change from day to day.
CREATE TABLE invoices (
    invoice_number text PRIMARY KEY,
    vendor_code    text NOT NULL REFERENCES vendors (vendor_code),
    brand          text NOT NULL,
    category       text NOT NULL,
    invoice_date   date NOT NULL,
    amount         numeric(12, 2) NOT NULL CHECK (amount > 0)
);

-- One row per invoice per day: what the daily file said about it.
CREATE TABLE invoice_daily_status (
    report_date    date NOT NULL,
    invoice_number text NOT NULL REFERENCES invoices (invoice_number),
    status         text NOT NULL CHECK (status IN ('Pending', 'Rejected', 'Approved')),
    reason         text,
    comment        text,
    PRIMARY KEY (report_date, invoice_number),
    CHECK (status = 'Approved' OR reason IS NOT NULL)
);

-- One row each time a file is loaded.
CREATE TABLE load_runs (
    load_run_id   bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    file_name     text NOT NULL,
    report_date   date NOT NULL,
    rows_read     integer NOT NULL,
    rows_loaded   integer NOT NULL,
    rows_rejected integer NOT NULL,
    loaded_at     timestamptz NOT NULL DEFAULT now(),
    CHECK (rows_read = rows_loaded + rows_rejected)
);

-- Every row we refused, with the problem and the original text.
CREATE TABLE rejected_rows (
    rejected_row_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    load_run_id     bigint NOT NULL REFERENCES load_runs (load_run_id),
    row_number      integer NOT NULL,
    problem         text NOT NULL,
    original_row    jsonb NOT NULL
);

-- Makes "all invoices of this vendor" fast.
CREATE INDEX invoices_vendor_code_idx ON invoices (vendor_code);
