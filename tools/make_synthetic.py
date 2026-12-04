"""Make fake bank statements (2 layouts) + ground-truth CSVs. No real data, ever.
Usage: python tools/make_synthetic.py 4   -> data/statement_N_layoutX.pdf and .csv
"""
import csv, random, sys
from datetime import date, timedelta
from decimal import Decimal
from faker import Faker
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

fake = Faker()
NARRATIONS = ["Transfer to {n}", "Transfer from {n}", "POS Purchase", "Airtime", "ATM Withdrawal",
              "Salary", "Data Bundle", "SMS Alert Fee", "Stamp Duty", "USSD Charge"]


def make_rows(seed, n=25):
    random.seed(seed); Faker.seed(seed)
    bal = Decimal(random.randint(20000, 200000)); rows = []; d = date(2026, 10, 1)
    for _ in range(n):
        d += timedelta(days=random.randint(0, 2))
        desc = random.choice(NARRATIONS).format(n=fake.name())
        credit = debit = Decimal("0")
        amt = Decimal(random.randint(50, 60000)) + Decimal(random.choice(["0.00", "0.50", "0.25"]))
        if "from" in desc or desc == "Salary":
            credit = amt
        else:
            debit = min(amt, bal)
        bal = bal + credit - debit
        rows.append([d.isoformat(), desc, str(debit), str(credit), str(bal)])
    return rows


def pdf(rows, path, layout):
    styles = getSampleStyleSheet()
    head = (["Date", "Description", "Debit", "Credit", "Balance"] if layout == "A"
            else ["Txn Date", "Narration", "Withdrawals", "Deposits", "Running Balance"])
    body = [[("{:,.2f}".format(Decimal(c)) if i >= 2 else c) for i, c in enumerate(r)] for r in rows]
    style = ([("GRID", (0, 0), (-1, -1), 0.3, "grey")] if layout == "A" else [("LINEBELOW", (0, 0), (-1, 0), 1, "black")])
    SimpleDocTemplate(path, pagesize=A4).build([
        Paragraph("SAMPLE BANK PLC - SYNTHETIC STATEMENT", styles["Title"]), Spacer(1, 12),
        Table([head] + body, repeatRows=1, style=style)])


if __name__ == "__main__":
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    for i in range(count):
        layout = "AB"[i % 2]
        rows = make_rows(i)
        base = f"data/statement_{i}_layout{layout}"
        pdf(rows, base + ".pdf", layout)
        with open(base + ".csv", "w", newline="") as f:
            w = csv.writer(f); w.writerow(["date", "description", "debit", "credit", "balance"]); w.writerows(rows)
        print("wrote", base)
