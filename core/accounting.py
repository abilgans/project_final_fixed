# core/accounting.py
# Accounting logic: CRUD for accounts, journals, adjustments; reports & exports

from core.db import get_db
from utils.helpers import to_decimal
from datetime import datetime
from typing import List, Tuple

try:
    import openpyxl
    from openpyxl import Workbook
except Exception:
    openpyxl = None

try:
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.pagesizes import letter, landscape
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet
except Exception:
    # PDF export will raise if reportlab missing
    SimpleDocTemplate = None

DB = get_db()

# -------------------------
# Accounts
# -------------------------
def list_accounts() -> List[Tuple]:
    """Return list of (no_akun, nama_akun, tipe, starting_balance) ordered by no_akun."""
    if DB is None:
        return []
    rows = DB.fetchall("SELECT no_akun, nama_akun, tipe, IFNULL(starting_balance,0) FROM akun ORDER BY no_akun")
    return rows

def add_account_db(no_akun: str, nama: str, tipe: str, starting_balance: float):
    if DB is None:
        raise RuntimeError("DB not initialized")
    DB.execute(
        "INSERT INTO akun (no_akun, nama_akun, tipe, starting_balance) VALUES (?, ?, ?, ?)",
        (no_akun, nama, tipe, float(starting_balance)),
        commit=True
    )

def edit_account_db(no_akun: str, nama: str, tipe: str, starting_balance: float):
    if DB is None:
        raise RuntimeError("DB not initialized")
    DB.execute(
        "UPDATE akun SET nama_akun = ?, tipe = ?, starting_balance = ? WHERE no_akun = ?",
        (nama, tipe, float(starting_balance), no_akun),
        commit=True
    )

def delete_account_db(no_akun: str):
    if DB is None:
        raise RuntimeError("DB not initialized")
    DB.execute("DELETE FROM akun WHERE no_akun = ?", (no_akun,), commit=True)


# -------------------------
# Journals
# -------------------------
def list_journal_entries() -> List[Tuple]:
    """Return all journal rows (id, tanggal, akun_debit, akun_kredit, debit, kredit, keterangan)."""
    if DB is None:
        return []
    rows = DB.fetchall("SELECT id, tanggal, akun_debit, akun_kredit, debit, kredit, keterangan FROM jurnal ORDER BY id")
    return rows

def add_journal_db(tanggal: str, akun_debit: str, akun_kredit: str, debit: float, kredit: float, keterangan: str):
    if DB is None:
        raise RuntimeError("DB not initialized")
    # verify date format
    try:
        datetime.strptime(tanggal, "%Y-%m-%d")
    except Exception:
        raise ValueError("Tanggal harus format YYYY-MM-DD")
    DB.execute(
        "INSERT INTO jurnal (tanggal, akun_debit, akun_kredit, debit, kredit, keterangan) VALUES (?, ?, ?, ?, ?, ?)",
        (tanggal, akun_debit, akun_kredit, float(debit), float(kredit), keterangan),
        commit=True
    )

def delete_journal_db(row_id: int):
    if DB is None:
        raise RuntimeError("DB not initialized")
    DB.execute("DELETE FROM jurnal WHERE id = ?", (row_id,), commit=True)


# -------------------------
# Adjusting entries
# -------------------------
def list_adjusting_entries(include_applied: bool = False) -> List[Tuple]:
    if DB is None:
        return []
    if include_applied:
        rows = DB.fetchall("SELECT id, tanggal, akun_debit, akun_kredit, debit, kredit, keterangan, applied FROM adjusting ORDER BY id")
    else:
        rows = DB.fetchall("SELECT id, tanggal, akun_debit, akun_kredit, debit, kredit, keterangan, applied FROM adjusting WHERE applied = 0 ORDER BY id")
    return rows

def add_adjusting_db(tanggal: str, akun_debit: str, akun_kredit: str, debit: float, kredit: float, keterangan: str):
    if DB is None:
        raise RuntimeError("DB not initialized")
    try:
        datetime.strptime(tanggal, "%Y-%m-%d")
    except Exception:
        raise ValueError("Tanggal harus format YYYY-MM-DD")
    DB.execute(
        "INSERT INTO adjusting (tanggal, akun_debit, akun_kredit, debit, kredit, keterangan, applied) VALUES (?, ?, ?, ?, ?, ?, 0)",
        (tanggal, akun_debit, akun_kredit, float(debit), float(kredit), keterangan),
        commit=True
    )

def delete_adjusting_db(row_id: int):
    if DB is None:
        raise RuntimeError("DB not initialized")
    DB.execute("DELETE FROM adjusting WHERE id = ?", (row_id,), commit=True)

def apply_adjustments() -> int:
    """
    Apply all unapplied adjusting entries: copy them to jurnal with today's date (or keep original date).
    Marks applied=1 in adjusting table.
    Returns number applied.
    """
    if DB is None:
        raise RuntimeError("DB not initialized")
    rows = list_adjusting_entries(include_applied=False)
    count = 0
    today = datetime.now().strftime("%Y-%m-%d")
    for r in rows:
        _id, tanggal, akun_debit, akun_kredit, debit, kredit, keterangan, applied = r
        # copy to jurnal (keep tanggal from adjusting to preserve original)
        DB.execute(
            "INSERT INTO jurnal (tanggal, akun_debit, akun_kredit, debit, kredit, keterangan) VALUES (?, ?, ?, ?, ?, ?)",
            (tanggal or today, akun_debit, akun_kredit, float(debit), float(kredit), keterangan),
            commit=True
        )
        DB.execute("UPDATE adjusting SET applied = 1 WHERE id = ?", (_id,), commit=True)
        count += 1
    return count


# -------------------------
# Trial / financial statements
# -------------------------
def compute_trial_rows(include_adjustments: bool = False):
    """
    Return sequence of (no_akun, nama_akun, tipe, debit_total, kredit_total)
    If include_adjustments = True, include adjusting rows (applied and unapplied? we will include both for "virtual" adjusted trial)
    """
    accounts = list_accounts()
    # initialize totals
    totals = {a[0]: {"debit": to_decimal(0), "kredit": to_decimal(0)} for a in accounts}
    acct_meta = {a[0]: (a[1], a[2], to_decimal(a[3])) for a in accounts}  # name, type, starting_balance

    # starting balances go to debit/credit depending on type
    for no, (name, tipe, sb) in acct_meta.items():
        if tipe.lower() in ("asset", "aset", "expense", "beban"):
            totals[no]["debit"] += to_decimal(sb)
        else:
            totals[no]["kredit"] += to_decimal(sb)

    # add journal entries
    for _id, tanggal, ad, ak, d, k, ket in list_journal_entries():
        if ad in totals:
            totals[ad]["debit"] += to_decimal(d)
        if ak in totals:
            totals[ak]["kredit"] += to_decimal(k)

    # optionally include adjustments (both applied and unapplied)
    if include_adjustments:
        rows = DB.fetchall("SELECT tanggal, akun_debit, akun_kredit, debit, kredit FROM adjusting")
        for tanggal, ad, ak, d, k in rows:
            if ad in totals:
                totals[ad]["debit"] += to_decimal(d)
            if ak in totals:
                totals[ak]["kredit"] += to_decimal(k)

    # build list
    out = []
    for no, (name, tipe, sb) in acct_meta.items():
        d = float(totals[no]["debit"])
        c = float(totals[no]["kredit"])
        out.append((no, name, tipe, d, c))
    return out

def compute_financial_statements(include_adjustments: bool = True):
    """
    Returns a tuple (income, balance, equity_reconciliation)
    income: dict with revenues list, expenses list, total_revenue, total_expense, net_income
    balance: dict with assets list, liabilities list, equity list, totals
    equity_reconciliation: list of tuples (label, amount)
    This is a simple aggregator based on account types:
      - Revenue accounts type 'Revenue' -> revenue
      - Expense accounts type 'Expense' -> expense
      - Asset/Liability/Equity mapped to balance sheet
    """
    accounts = list_accounts()
    trial = compute_trial_rows(include_adjustments=include_adjustments)

    revenues = []
    expenses = []
    assets = []
    liabilities = []
    equity = []

    total_rev = 0
    total_exp = 0

    # map account no -> name & type
    meta = {a[0]: (a[1], a[2]) for a in accounts}

    for no, name, tipe, d, c in trial:
        tipe_l = (tipe or "").lower()
        # For revenue: credit normally increases revenue, so use credit - debit
        if tipe_l == "revenue":
            amt = c - d
            if abs(amt) > 0:
                revenues.append((no, name, float(amt)))
                total_rev += float(amt)
        elif tipe_l == "expense":
            amt = d - c
            if abs(amt) > 0:
                expenses.append((no, name, float(amt)))
                total_exp += float(amt)
        elif tipe_l in ("asset", "aset"):
            # asset net = debit - credit
            amt = d - c
            assets.append((no, name, float(amt)))
        elif tipe_l in ("liability",):
            amt = c - d
            liabilities.append((no, name, float(amt)))
        elif tipe_l in ("equity",):
            amt = c - d
            equity.append((no, name, float(amt)))
        else:
            # unknown treat as asset by default
            amt = d - c
            assets.append((no, name, float(amt)))

    net_income = total_rev - total_exp

    # equity reconciliation: a simple line "Laba (Rugi) Bersih" and beginning equity sum
    eqrec = [("Laba (Rugi) Bersih", net_income)]
    # optionally could include beginning equity accounts etc.

    balance = {
        "assets": assets,
        "liabilities": liabilities,
        "equity": equity,
        "total_assets": sum(x[2] for x in assets),
        "total_liabilities": sum(x[2] for x in liabilities),
        "total_equity": sum(x[2] for x in equity),
    }

    income = {
        "revenues": revenues,
        "expenses": expenses,
        "total_revenue": total_rev,
        "total_expense": total_exp,
        "net_income": net_income
    }

    return income, balance, eqrec

def prepare_balance_and_ratios(include_adjustments: bool = False):
    """
    Simple helper to compute totals used by dashboard:
    returns dict {'assets': sum, 'liabilities': sum, 'equity': sum, 'current_ratio': maybe, 'debt_to_equity': maybe}
    """
    inc, bal, eqrec = compute_financial_statements(include_adjustments=include_adjustments)
    assets_total = bal["total_assets"]
    liabilities_total = bal["total_liabilities"]
    equity_total = bal["total_equity"]
    # current ratio: (current assets / current liabilities) -> we don't track current vs non-current, so approximate:
    try:
        current_ratio = (assets_total / liabilities_total) if liabilities_total != 0 else None
    except Exception:
        current_ratio = None
    try:
        debt_to_equity = (liabilities_total / equity_total) if equity_total != 0 else None
    except Exception:
        debt_to_equity = None

    return {
        "assets": assets_total,
        "liabilities": liabilities_total,
        "equity": equity_total,
        "current_ratio": current_ratio,
        "debt_to_equity": debt_to_equity
    }

# -------------------------
# Exports (basic implementations)
# -------------------------
def export_trial_to_excel(path: str, include_adjustments: bool = False):
    if openpyxl is None:
        raise RuntimeError("openpyxl not installed")
    rows = compute_trial_rows(include_adjustments=include_adjustments)
    wb = Workbook()
    ws = wb.active
    ws.title = "Neraca Saldo"
    ws.append(["No Akun", "Nama Akun", "Tipe", "Debit", "Kredit"])
    for no, nm, tipe, d, k in rows:
        ws.append([no, nm, tipe, float(d), float(k)])
    wb.save(path)

def export_journal_to_excel(path: str):
    if openpyxl is None:
        raise RuntimeError("openpyxl not installed")
    rows = list_journal_entries()
    wb = Workbook()
    ws = wb.active
    ws.title = "Jurnal"
    ws.append(["ID", "Tanggal", "Akun Debit", "Akun Kredit", "Debit", "Kredit", "Keterangan"])
    for id_, tgl, ad, ak, d, k, ket in rows:
        ws.append([id_, tgl, ad, ak, d, k, ket])
    wb.save(path)

def export_adjusting_to_excel(path: str):
    if openpyxl is None:
        raise RuntimeError("openpyxl not installed")
    rows = list_adjusting_entries(include_applied=True)
    wb = Workbook()
    ws = wb.active
    ws.title = "Penyesuaian"
    ws.append(["ID", "Tanggal", "Akun Debit", "Akun Kredit", "Debit", "Kredit", "Keterangan", "Applied"])
    for id_, tgl, ad, ak, d, k, ket, ap in rows:
        ws.append([id_, tgl, ad, ak, d, k, ket, ap])
    wb.save(path)

def export_reports_to_excel(path: str, include_adjustments: bool = True):
    if openpyxl is None:
        raise RuntimeError("openpyxl not installed")
    inc, bal, eqrec = compute_financial_statements(include_adjustments=include_adjustments)
    wb = Workbook()
    ws1 = wb.active
    ws1.title = "Laba Rugi"
    ws1.append(["Tipe", "No Akun", "Nama Akun", "Jumlah"])
    for no, nm, amt in inc["revenues"]:
        ws1.append(["Pendapatan", no, nm, amt])
    ws1.append([])
    ws1.append(["", "", "Total Pendapatan", inc["total_revenue"]])
    ws1.append([])
    for no, nm, amt in inc["expenses"]:
        ws1.append(["Beban", no, nm, amt])
    ws1.append([])
    ws1.append(["", "", "Total Beban", inc["total_expense"]])
    ws1.append([])
    ws1.append(["", "", "Laba Bersih", inc["net_income"]])

    # simple balance sheet on another sheet
    ws2 = wb.create_sheet("Neraca")
    ws2.append(["Sisi", "No Akun", "Nama Akun", "Jumlah"])
    for no, nm, amt in bal["assets"]:
        ws2.append(["Aset", no, nm, amt])
    ws2.append([])
    ws2.append(["", "", "Total Aset", bal["total_assets"]])
    for no, nm, amt in bal["liabilities"]:
        ws2.append(["Kewajiban", no, nm, amt])
    for no, nm, amt in bal["equity"]:
        ws2.append(["Ekuitas", no, nm, amt])
    ws2.append([])
    ws2.append(["", "", "Total Kewajiban + Ekuitas", bal["total_liabilities"] + bal["total_equity"]])

    wb.save(path)

def export_reports_to_pdf(path: str, include_adjustments: bool = True):
    if SimpleDocTemplate is None:
        raise RuntimeError("reportlab not installed")
    inc, bal, eqrec = compute_financial_statements(include_adjustments=include_adjustments)
    doc = SimpleDocTemplate(path, pagesize=landscape(letter))
    styles = getSampleStyleSheet()
    story = []
    story.append(Paragraph("Laporan Keuangan", styles['Title']))
    story.append(Spacer(1, 12))
    story.append(Paragraph("Laporan Laba Rugi", styles['Heading2']))
    for no, nm, amt in inc["revenues"]:
        story.append(Paragraph(f"Pendapatan - {no} {nm}: {amt:,.2f}", styles['Normal']))
    story.append(Paragraph(f"Total Pendapatan: {inc['total_revenue']:,.2f}", styles['Normal']))
    story.append(Spacer(1, 8))
    for no, nm, amt in inc["expenses"]:
        story.append(Paragraph(f"Beban - {no} {nm}: {amt:,.2f}", styles['Normal']))
    story.append(Paragraph(f"Total Beban: {inc['total_expense']:,.2f}", styles['Normal']))
    story.append(Paragraph(f"Laba Bersih: {inc['net_income']:,.2f}", styles['Normal']))
    story.append(Spacer(1, 12))
    story.append(Paragraph("Neraca", styles['Heading2']))
    for no, nm, amt in bal["assets"]:
        story.append(Paragraph(f"Aset - {no} {nm}: {amt:,.2f}", styles['Normal']))
    story.append(Paragraph(f"Total Aset: {bal['total_assets']:,.2f}", styles['Normal']))
    for no, nm, amt in bal["liabilities"]:
        story.append(Paragraph(f"Kewajiban - {no} {nm}: {amt:,.2f}", styles['Normal']))
    for no, nm, amt in bal["equity"]:
        story.append(Paragraph(f"Ekuitas - {no} {nm}: {amt:,.2f}", styles['Normal']))
    story.append(Paragraph(f"Total Kewajiban + Ekuitas: {(bal['total_liabilities'] + bal['total_equity']):,.2f}", styles['Normal']))
    doc.build(story)
