"""Make daily invoice files with made-up vendors, for learning and testing."""

import csv
import random
from datetime import date, timedelta
from pathlib import Path

OUTPUT_FOLDER = Path("data/sample")
FIRST_DAY = date(2026, 12, 21)
NUMBER_OF_DAYS = 10
NEW_INVOICES_PER_DAY = 30

# vendor code, vendor name, brand, category (all invented)
VENDORS = [
    ("V001", "Bluekite Traders", "Kitewave", "Mobiles"),
    ("V002", "Sundial Supplies", "Sunora", "Home"),
    ("V003", "Mapleroot Goods", "Rootly", "Grocery"),
    ("V004", "Silverfern Retail", "Fernix", "Fashion"),
    ("V005", "Orbit Lane Exports", "Orbino", "Electronics"),
    ("V006", "Pinecrest Wholesale", "Pinora", "Home"),
    ("V007", "Redbrook Agencies", "Brookly", "Fashion"),
    ("V008", "Amberfield Stores", "Ambera", "Electronics"),
]

# reason: comments a checker might write
REASONS = {
    "Packing list error": ["Packing list not uploaded", "Packing list does not match the invoice"],
    "PO mismatch": ["PO number on invoice is wrong", "Invoice does not match the purchase order"],
    "Quantity mismatch": ["Billed quantity is more than received", "Short quantity received"],
    "Price difference": ["Unit price is higher than the PO price", "Rate not as agreed"],
    "Tax details wrong": ["GST number is not valid", "Tax rate is wrong for this item"],
    "Goods receipt missing": ["Goods receipt not created yet", "Waiting for warehouse confirmation"],
}


def new_invoice(rng, number, day):
    """Create one invoice that is either pending or rejected."""
    code, vendor, brand, category = rng.choice(VENDORS)
    reason = rng.choice(list(REASONS))
    return {
        "invoice_number": f"INV-{number:05d}",
        "vendor_code": code,
        "vendor_name": vendor,
        "brand": brand,
        "category": category,
        "invoice_date": day.isoformat(),
        "amount": rng.randrange(5_000, 250_000, 50),
        "status": rng.choice(["Pending", "Pending", "Rejected"]),
        "reason": reason,
        "comment": rng.choice(REASONS[reason]),
    }


def add_mistakes(rows):
    """Add three wrong rows, so the loader has something to catch."""
    duplicate = dict(rows[0])
    no_amount = dict(rows[1], invoice_number="INV-90001", amount="")
    bad_status = dict(rows[2], invoice_number="INV-90002", status="Unknown")
    return rows + [duplicate, no_amount, bad_status]


def write_file(day, rows):
    path = OUTPUT_FOLDER / f"invoices_{day.isoformat()}.csv"
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"{path.name}: {len(rows)} rows")


def main():
    rng = random.Random(42)  # the same seed gives the same files every time
    OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)
    open_invoices = []
    next_number = 1

    for offset in range(NUMBER_OF_DAYS):
        day = FIRST_DAY + timedelta(days=offset)

        # about one in five open invoices is approved today
        for invoice in open_invoices:
            if rng.random() < 0.2:
                invoice.update(status="Approved", reason="", comment="")

        for _ in range(NEW_INVOICES_PER_DAY):
            open_invoices.append(new_invoice(rng, next_number, day))
            next_number += 1

        rows = open_invoices
        if offset == NUMBER_OF_DAYS - 1:
            rows = add_mistakes(open_invoices)
        write_file(day, rows)

        # approved invoices leave the list after the day they are approved
        open_invoices = [i for i in open_invoices if i["status"] != "Approved"]


if __name__ == "__main__":
    main()
