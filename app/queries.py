"""Questions the app can ask about the newest daily report."""

import sys

from app.database import connect

OPEN = ("Pending", "Rejected")
GROUPS = {"status", "reason", "category", "vendor_name", "brand"}

MATCHING_ROWS = """
    FROM invoice_daily_status
    JOIN invoices USING (invoice_number)
    JOIN vendors USING (vendor_code)
    WHERE report_date = (SELECT max(report_date) FROM invoice_daily_status)
      AND status = ANY(%(statuses)s)
      AND (cardinality(%(names)s::text[]) = 0
           OR vendor_name ILIKE ANY(%(names)s) OR brand ILIKE ANY(%(names)s))
      AND (cardinality(%(reasons)s::text[]) = 0 OR reason = ANY(%(reasons)s))
"""


def make_filters(names=(), statuses=OPEN, reasons=()):
    """Prepare the filter values. A name can be part of a vendor or brand name."""
    patterns = []
    for name in names:
        # In ILIKE, % and _ mean "anything", so make them normal characters here.
        safe = name.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        if safe:
            patterns.append(f"%{safe}%")
    return {"names": patterns, "statuses": list(statuses), "reasons": list(reasons)}


def find_invoices(connection, filters):
    """Return the matching invoices, biggest amount first."""
    query = f"""
        SELECT invoice_number, vendor_name, brand, category, amount, status,
               reason, comment, report_date - invoice_date AS days_waiting
        {MATCHING_ROWS}
        ORDER BY amount DESC, invoice_number
    """
    return connection.execute(query, filters).fetchall()


def totals_by(connection, group, filters):
    """Return the count and amount for each status, reason, category, vendor or brand."""
    if group not in GROUPS:  # only names from our own list may enter the SQL text
        raise ValueError(f"cannot group by {group}")
    query = f"""
        SELECT {group} AS name, count(*) AS invoices, sum(amount) AS amount
        {MATCHING_ROWS}
        GROUP BY {group}
        ORDER BY sum(amount) DESC, {group}
    """
    return connection.execute(query, filters).fetchall()


def main():
    filters = make_filters(names=sys.argv[1:])
    with connect() as connection:
        invoices = find_invoices(connection, filters)
        reasons = totals_by(connection, "reason", filters)

    total = sum(row["amount"] for row in invoices)
    print(f"Open invoices: {len(invoices)}, amount {total:,.2f}")
    for row in reasons:
        print(f"  {row['name']:<22} {row['invoices']:>3} {row['amount']:>14,.2f}")
    print("Biggest three:")
    for row in invoices[:3]:
        print(f"  {row['invoice_number']} {row['vendor_name']}, {row['status']}, "
              f"{row['amount']:,.2f}, {row['comment']}")


if __name__ == "__main__":
    main()
