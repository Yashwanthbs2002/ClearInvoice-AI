-- What changed between one report day and the report day before it.
WITH days AS (
    SELECT max(report_date) AS today,
           (SELECT max(report_date) FROM invoice_daily_status
            WHERE report_date < (SELECT max(report_date) FROM invoice_daily_status)) AS yesterday
    FROM invoice_daily_status
),
today_rows AS (
    SELECT invoice_number, status FROM invoice_daily_status
    WHERE report_date = (SELECT today FROM days)
),
yesterday_open AS (
    SELECT invoice_number FROM invoice_daily_status
    WHERE report_date = (SELECT yesterday FROM days) AND status <> 'Approved'
),
compared AS (
    SELECT invoice_number,
           CASE
               WHEN t.invoice_number IS NULL THEN 'Missing from file'
               WHEN t.status = 'Approved'    THEN 'Approved today'
               WHEN y.invoice_number IS NULL THEN 'New today'
               ELSE 'Still open'
           END AS change
    FROM today_rows AS t
    FULL JOIN yesterday_open AS y USING (invoice_number)
)
SELECT change, count(*) AS invoices, sum(amount) AS amount
FROM compared JOIN invoices USING (invoice_number)
GROUP BY change
ORDER BY change;
