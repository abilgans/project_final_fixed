# ============================================
# main_window.py — FINAL NO ERROR VERSION
# ============================================

from core.config import (
    APP_TITLE,
    WINDOW_BG,
    COLOR_PRIMARY,
    COLOR_ACCENT,
    COLOR_TEXT,
    CARD_BG,
    FONT
)

import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime
import os, sys

# Utils
from utils.helpers import to_decimal as _raw_to_decimal, moneyfmt

# Safe to_decimal wrapper — GLOBAL
def to_decimal(x):
    try:
        return _raw_to_decimal(x)
    except:
        try:
            return _raw_to_decimal(str(x))
        except:
            return 0

# Accounting modules
from core.accounting import (
    list_accounts,
    add_account_db,
    edit_account_db,
    delete_account_db,
    list_journal_entries,
    add_journal_db,
    delete_journal_db,
    list_adjusting_entries,
    add_adjusting_db,
    delete_adjusting_db,
    apply_adjustments,
    compute_trial_rows,
    compute_financial_statements,
    prepare_balance_and_ratios,
    export_trial_to_excel,
    export_journal_to_excel,
    export_adjusting_to_excel,
    export_reports_to_excel,
    export_reports_to_pdf
)

# Matplotlib setup
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


# ============================================================
# Dialogs
# ============================================================

class AccountDialog(tk.Toplevel):
    def __init__(self, parent, initial=None, edit_mode=False):
        super().__init__(parent)
        self.title("Akun")
        self.geometry("460x310")
        self.configure(bg=WINDOW_BG)
        self.result = None
        self.edit_mode = edit_mode

        ttk.Label(self, text="No Akun:").pack(anchor='w', padx=12, pady=4)
        self.e_no = ttk.Entry(self)
        self.e_no.pack(fill='x', padx=12)

        ttk.Label(self, text="Nama Akun:").pack(anchor='w', padx=12, pady=4)
        self.e_nama = ttk.Entry(self)
        self.e_nama.pack(fill='x', padx=12)

        ttk.Label(self, text="Tipe (Asset/Liability/Equity/Revenue/Expense):").pack(anchor='w', padx=12, pady=4)
        self.combo = ttk.Combobox(self, values=["Asset", "Liability", "Equity", "Revenue", "Expense"])
        self.combo.pack(fill='x', padx=12)

        ttk.Label(self, text="Saldo Awal:").pack(anchor='w', padx=12, pady=4)
        self.e_sb = ttk.Entry(self)
        self.e_sb.pack(fill='x', padx=12)
        self.e_sb.insert(0, "0")

        ttk.Button(self, text="Simpan", command=self.save).pack(pady=12)

        if initial:
            no, nama, tipe, sb = initial
            self.e_no.insert(0, no)
            self.e_nama.insert(0, nama)
            self.combo.set(tipe)
            self.e_sb.delete(0, 'end')
            self.e_sb.insert(0, str(sb))
            if edit_mode:
                self.e_no.config(state='disabled')

    def save(self):
        no = self.e_no.get().strip()
        nama = self.e_nama.get().strip()
        tipe = self.combo.get().strip()
        sb = self.e_sb.get().strip()

        if not (no and nama and tipe):
            messagebox.showerror("Error", "Semua field wajib diisi")
            return

        try:
            sb_val = float(sb.replace(",", "")) if sb else 0
        except:
            messagebox.showerror("Error", "Saldo awal tidak valid")
            return

        self.result = (no, nama, tipe, sb_val)
        self.destroy()


class JournalDialog(tk.Toplevel):
    def __init__(self, parent, accounts):
        super().__init__(parent)
        self.title("Tambah Jurnal")
        self.geometry("520x450")
        self.configure(bg=WINDOW_BG)
        self.result = None

        ttk.Label(self, text="Tanggal (YYYY-MM-DD):").pack(anchor='w', padx=12, pady=4)
        self.e_date = ttk.Entry(self)
        self.e_date.pack(fill='x', padx=12)
        self.e_date.insert(0, datetime.now().strftime("%Y-%m-%d"))

        ttk.Label(self, text="Akun Debit:").pack(anchor='w', padx=12, pady=4)
        self.combo_debit = ttk.Combobox(self, values=[f"{a[0]} - {a[1]}" for a in accounts])
        self.combo_debit.pack(fill='x', padx=12)

        ttk.Label(self, text="Akun Kredit:").pack(anchor='w', padx=12, pady=4)
        self.combo_credit = ttk.Combobox(self, values=[f"{a[0]} - {a[1]}" for a in accounts])
        self.combo_credit.pack(fill='x', padx=12)

        ttk.Label(self, text="Debit:").pack(anchor='w', padx=12, pady=4)
        self.e_debit = ttk.Entry(self)
        self.e_debit.pack(fill='x', padx=12)
        self.e_debit.insert(0, "0")

        ttk.Label(self, text="Kredit:").pack(anchor='w', padx=12, pady=4)
        self.e_kredit = ttk.Entry(self)
        self.e_kredit.pack(fill='x', padx=12)
        self.e_kredit.insert(0, "0")

        ttk.Label(self, text="Keterangan:").pack(anchor='w', padx=12, pady=4)
        self.e_ket = ttk.Entry(self)
        self.e_ket.pack(fill='x', padx=12)

        ttk.Button(self, text="Simpan", command=self.save).pack(pady=12)

    def save(self):
        tgl = self.e_date.get().strip()
        dsel = self.combo_debit.get().strip()
        csel = self.combo_credit.get().strip()
        debit = self.e_debit.get().strip()
        kredit = self.e_kredit.get().strip()
        ket = self.e_ket.get().strip()

        if not (tgl and dsel and csel):
            messagebox.showerror("Error", "Tanggal & akun wajib diisi")
            return

        try:
            d_val = float(debit.replace(",", "")) if debit else 0
            k_val = float(kredit.replace(",", "")) if kredit else 0
            if d_val == 0 and k_val == 0:
                raise ValueError("Debit atau kredit harus > 0")

            adebit = dsel.split(" - ", 1)[0]
            acredit = csel.split(" - ", 1)[0]
            datetime.strptime(tgl, "%Y-%m-%d")

            self.result = (tgl, adebit, acredit, d_val, k_val, ket)
            self.destroy()

        except Exception as e:
            messagebox.showerror("Error", str(e))


class AdjustDialog(JournalDialog):
    def __init__(self, parent, accounts):
        super().__init__(parent, accounts)
        self.title("Tambah Penyesuaian")


# ============================================================
# MAIN WINDOW
# ============================================================

class MainApp(tk.Tk):
    def __init__(self, user_email):
        super().__init__()
        self.user_email = user_email

        # fullscreen
        self.overrideredirect(True)
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"{sw}x{sh}+0+0")
        self._is_fullscreen = True

        self.configure(bg=WINDOW_BG)

        # style
        self.style = ttk.Style(self)
        try:
            self.style.theme_use("clam")
        except:
            pass

        self.style.configure("TFrame", background=WINDOW_BG)
        self.style.configure("TLabel", background=WINDOW_BG, foreground=COLOR_TEXT, font=FONT)
        self.style.configure("Header.TLabel", background=WINDOW_BG, foreground=COLOR_PRIMARY,
                             font=("Segoe UI", 14, "bold"))

        self._refresh_lock = threading.Lock()
        self._debounce_timer = None

        self.build_header()
        self.build_notebook()
        self.after(200, self.refresh_all)

        # Hotkeys
        self.bind("<F11>", lambda e: self.toggle_fullscreen())
        self.bind("<Escape>", lambda e: self.exit_fullscreen_if_any())

    # -----------------------------------------------------------
    # Header
    # -----------------------------------------------------------
    def build_header(self):
        hdr = tk.Frame(self, bg=COLOR_PRIMARY, height=52)
        hdr.pack(fill='x', side='top')

        tk.Label(hdr, text=APP_TITLE, bg=COLOR_PRIMARY, fg="white",
                 font=("Segoe UI", 12, "bold")).pack(side='left', padx=12)

        tk.Label(
            hdr,
            text=f"Selamat datang, {self.user_email.split('@')[0]}",
            bg=COLOR_PRIMARY,
            fg="white",
            font=("Segoe UI", 10)
        ).pack(side='right', padx=12)

        btnf = tk.Frame(hdr, bg=COLOR_PRIMARY)
        btnf.pack(side='right')

        tk.Button(btnf, text="⛶", bg=COLOR_PRIMARY, fg="white", bd=0,
                  command=self.toggle_fullscreen).pack(side='left', padx=6)

        tk.Button(btnf, text="Jalankan Siklus", bg=COLOR_ACCENT, fg="white", bd=0,
                  command=self.run_cycle).pack(side='left', padx=6)

        tk.Button(btnf, text="Logout", bg=COLOR_PRIMARY, fg="white", bd=0,
                  command=self.logout).pack(side='left', padx=6)

        tk.Button(btnf, text="✕", bg=COLOR_PRIMARY, fg="white", bd=0,
                  command=self.quit_app).pack(side='left', padx=6)

    # -----------------------------------------------------------
    # Fullscreen
    # -----------------------------------------------------------
    def toggle_fullscreen(self):
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        if not self._is_fullscreen:
            self.overrideredirect(True)
            self.geometry(f"{sw}x{sh}+0+0")
            self._is_fullscreen = True
        else:
            self.overrideredirect(False)
            w, h = 1000, 650
            x, y = (sw - w) // 2, (sh - h) // 2
            self.geometry(f"{w}x{h}+{x}+{y}")
            self._is_fullscreen = False

    def exit_fullscreen_if_any(self):
        if self._is_fullscreen:
            self.toggle_fullscreen()

    # -----------------------------------------------------------
    # Logout FIXED
    # -----------------------------------------------------------
    def logout(self):
        if messagebox.askyesno("Logout", "Yakin keluar akun?"):
            self.destroy()
            os.execl(sys.executable, sys.executable, *sys.argv)

    def quit_app(self):
        if messagebox.askyesno("Keluar", "Keluar aplikasi?"):
            self.destroy()

    # -----------------------------------------------------------
    # Notebook
    # -----------------------------------------------------------
    def build_notebook(self):
        self.nb = ttk.Notebook(self)
        self.nb.pack(fill='both', expand=True, padx=16, pady=12)

        self.tab_accounts = ttk.Frame(self.nb)
        self.tab_journal = ttk.Frame(self.nb)
        self.tab_ledger = ttk.Frame(self.nb)
        self.tab_trial = ttk.Frame(self.nb)
        self.tab_adjust = ttk.Frame(self.nb)
        self.tab_trial_adj = ttk.Frame(self.nb)
        self.tab_reports = ttk.Frame(self.nb)
        self.tab_dashboard = ttk.Frame(self.nb)

        tabs = [
            ("Akun", self.tab_accounts),
            ("Jurnal", self.tab_journal),
            ("Buku Besar", self.tab_ledger),
            ("Neraca Saldo", self.tab_trial),
            ("Penyesuaian", self.tab_adjust),
            ("Neraca Disesuaikan", self.tab_trial_adj),
            ("Laporan", self.tab_reports),
            ("Dashboard", self.tab_dashboard),
        ]

        for label, tab in tabs:
            self.nb.add(tab, text=label)

        self.build_accounts_tab()
        self.build_journal_tab()
        self.build_ledger_tab()
        self.build_trial_tab()
        self.build_adjust_tab()
        self.build_trial_adj_tab()
        self.build_reports_tab()
        self.build_dashboard_tab()

    # -----------------------------------------------------------
    # Accounts tab
    # -----------------------------------------------------------
    def build_accounts_tab(self):
        top = ttk.Frame(self.tab_accounts)
        top.pack(fill='x', pady=6)

        ttk.Label(top, text="Manajemen Akun", style="Header.TLabel").pack(side='left', padx=8)
        ttk.Button(top, text="Tambah", command=self.ui_add_account).pack(side='right', padx=6)
        ttk.Button(top, text="Edit", command=self.ui_edit_account).pack(side='right', padx=6)
        ttk.Button(top, text="Hapus", command=self.ui_delete_account).pack(side='right', padx=6)

        cols = ("No", "Nama Akun", "Tipe", "Saldo Awal")
        self.tree_accounts = ttk.Treeview(self.tab_accounts, columns=cols, show='headings', height=18)

        widths = {"Nama Akun": 360, "Saldo Awal": 120}
        for c in cols:
            self.tree_accounts.heading(c, text=c)
            self.tree_accounts.column(c, width=widths.get(c, 140))

        self.tree_accounts.pack(fill='both', expand=True, padx=12, pady=8)

    def ui_add_account(self):
        dlg = AccountDialog(self)
        self.wait_window(dlg)
        if dlg.result:
            try:
                add_account_db(*dlg.result)
                messagebox.showinfo("OK", "Akun ditambahkan")
                self.debounce_refresh()
            except Exception as e:
                messagebox.showerror("Error", str(e))

    def ui_edit_account(self):
        sel = self.tree_accounts.selection()
        if not sel:
            messagebox.showinfo("Info", "Pilih akun dulu")
            return

        no = self.tree_accounts.item(sel[0])["values"][0]

        initial = None
        for a in list_accounts():
            if a[0] == no:
                initial = a
                break

        dlg = AccountDialog(self, initial=initial, edit_mode=True)
        self.wait_window(dlg)

        if dlg.result:
            _, nama, tipe, sb = dlg.result
            try:
                edit_account_db(no, nama, tipe, sb)
                messagebox.showinfo("OK", "Akun diperbarui")
                self.debounce_refresh()
            except Exception as e:
                messagebox.showerror("Error", str(e))

    def ui_delete_account(self):
        sel = self.tree_accounts.selection()
        if not sel:
            messagebox.showinfo("Info", "Pilih akun dulu")
            return

        no, nm = self.tree_accounts.item(sel[0])["values"][:2]

        if not messagebox.askyesno("Hapus", f"Hapus akun {no} - {nm}?"):
            return

        try:
            delete_account_db(no)
            messagebox.showinfo("OK", "Akun dihapus")
            self.debounce_refresh()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    # -----------------------------------------------------------
    # Journal tab
    # -----------------------------------------------------------
    def build_journal_tab(self):
        top = ttk.Frame(self.tab_journal)
        top.pack(fill='x', pady=6)

        ttk.Label(top, text="Jurnal Umum", style="Header.TLabel").pack(side='left', padx=8)
        ttk.Button(top, text="Tambah", command=self.ui_add_journal).pack(side='right', padx=6)
        ttk.Button(top, text="Hapus", command=self.ui_delete_journal).pack(side='right', padx=6)
        ttk.Button(top, text="Excel", command=self.export_journal_excel).pack(side='right', padx=6)

        cols = ("ID", "Tanggal", "D", "K", "Debit", "Kredit", "Keterangan")
        self.tree_journal = ttk.Treeview(self.tab_journal, columns=cols, show='headings')

        for c in cols:
            w = 120 if c != "Keterangan" else 360
            self.tree_journal.heading(c, text=c)
            self.tree_journal.column(c, width=w)

        self.tree_journal.pack(fill='both', expand=True, padx=12, pady=8)

    def ui_add_journal(self):
        accs = list_accounts()
        if not accs:
            messagebox.showinfo("Info", "Belum ada akun")
            return

        dlg = JournalDialog(self, accs)
        self.wait_window(dlg)

        if dlg.result:
            try:
                add_journal_db(*dlg.result)
                messagebox.showinfo("OK", "Jurnal ditambahkan")
                self.debounce_refresh()
            except Exception as e:
                messagebox.showerror("Error", str(e))

    def ui_delete_journal(self):
        sel = self.tree_journal.selection()
        if not sel:
            messagebox.showinfo("Info", "Pilih jurnal")
            return

        ids = [self.tree_journal.item(s)["values"][0] for s in sel]

        for jid in ids:
            delete_journal_db(jid)

        messagebox.showinfo("OK", f"{len(ids)} jurnal dihapus")
        self.debounce_refresh()

    # -----------------------------------------------------------
    # Ledger tab
    # -----------------------------------------------------------
    def build_ledger_tab(self):
        top = ttk.Frame(self.tab_ledger)
        top.pack(fill='x', pady=6)

        ttk.Label(top, text="Buku Besar", style="Header.TLabel").pack(side='left', padx=8)

        self.combo_ledger = ttk.Combobox(top, values=[f"{a[0]} - {a[1]}" for a in list_accounts()], width=32)
        self.combo_ledger.pack(side='left', padx=8)

        ttk.Button(top, text="Tampilkan", command=self.refresh_ledger).pack(side='left', padx=6)

        cols = ("Tanggal", "ID", "Memo", "Debit", "Kredit", "Saldo")
        self.tree_ledger = ttk.Treeview(self.tab_ledger, columns=cols, show='headings')

        for c in cols:
            w = 140 if c != "Memo" else 360
            self.tree_ledger.heading(c, text=c)
            self.tree_ledger.column(c, width=w)

        self.tree_ledger.pack(fill='both', expand=True, padx=12, pady=8)

    def refresh_ledger(self):
        sel = self.combo_ledger.get()
        if not sel:
            messagebox.showinfo("Info", "Pilih akun")
            return

        no = sel.split(" - ", 1)[0]

        for r in self.tree_ledger.get_children():
            self.tree_ledger.delete(r)

        bal = to_decimal(0)
        for a in list_accounts():
            if a[0] == no:
                sb = to_decimal(a[3])
                tipe = (a[2] or "").lower()
                bal = sb if tipe in ("asset", "aset", "expense", "beban") else -sb
                break

        for jid, tgl, ad, ak, d, k, ket in list_journal_entries():
            if ad == no:
                bal += to_decimal(d)
                debit = f"{d:,.2f}"
                kredit = ""
            elif ak == no:
                bal -= to_decimal(k)
                debit = ""
                kredit = f"{k:,.2f}"
            else:
                continue

            self.tree_ledger.insert(
                "",
                "end",
                values=(tgl, jid, ket, debit, kredit, f"{bal:,.2f}")
            )

    # -----------------------------------------------------------
    # Trial balance
    # -----------------------------------------------------------
    def build_trial_tab(self):
        top = ttk.Frame(self.tab_trial)
        top.pack(fill='x', pady=6)

        ttk.Label(top, text="Neraca Saldo", style="Header.TLabel").pack(side='left', padx=8)
        ttk.Button(top, text="Excel", command=lambda: self.export_trial_excel(False)).pack(side='right', padx=6)

        cols = ("No", "Nama Akun", "Tipe", "Debit", "Kredit")
        self.tree_trial = ttk.Treeview(self.tab_trial, columns=cols, show='headings')

        for c in cols:
            w = 140 if c != "Nama Akun" else 360
            self.tree_trial.heading(c, text=c)
            self.tree_trial.column(c, width=w)

        self.tree_trial.pack(fill='both', expand=True, padx=12, pady=8)

    # -----------------------------------------------------------
    # Adjustments
    # -----------------------------------------------------------
    def build_adjust_tab(self):
        top = ttk.Frame(self.tab_adjust)
        top.pack(fill='x', pady=6)

        ttk.Label(top, text="Penyesuaian", style="Header.TLabel").pack(side='left', padx=8)
        ttk.Button(top, text="Tambah", command=self.ui_add_adjust).pack(side='right', padx=6)
        ttk.Button(top, text="Hapus", command=self.ui_delete_adjust).pack(side='right', padx=6)
        ttk.Button(top, text="Apply", command=self.ui_apply_adjustments).pack(side='right', padx=6)
        ttk.Button(top, text="Excel", command=self.export_adjust_excel).pack(side='right', padx=6)

        cols = ("ID", "Tanggal", "D", "K", "Debit", "Kredit", "Keterangan", "Applied")
        self.tree_adjust = ttk.Treeview(self.tab_adjust, columns=cols, show='headings')

        for c in cols:
            w = 120 if c not in ("Keterangan", "Applied") else (360 if c == "Keterangan" else 80)
            self.tree_adjust.heading(c, text=c)
            self.tree_adjust.column(c, width=w)

        self.tree_adjust.pack(fill='both', expand=True, padx=12, pady=8)

    def ui_add_adjust(self):
        accs = list_accounts()
        if not accs:
            messagebox.showinfo("Info", "Belum ada akun")
            return
        dlg = AdjustDialog(self, accs)
        self.wait_window(dlg)

        if dlg.result:
            try:
                add_adjusting_db(*dlg.result)
                messagebox.showinfo("OK", "Penyesuaian ditambahkan")
                self.debounce_refresh()
            except Exception as e:
                messagebox.showerror("Error", str(e))

    def ui_delete_adjust(self):
        sel = self.tree_adjust.selection()
        if not sel:
            messagebox.showinfo("Info", "Pilih penyesuaian")
            return

        ids = [self.tree_adjust.item(s)['values'][0] for s in sel]

        for i in ids:
            delete_adjusting_db(i)

        messagebox.showinfo("OK", f"{len(ids)} data dihapus")
        self.debounce_refresh()

    def ui_apply_adjustments(self):
        def work():
            try:
                x = apply_adjustments()
                messagebox.showinfo("OK", f"{x} penyesuaian diterapkan")
                self.debounce_refresh()
            except Exception as e:
                messagebox.showerror("Error", str(e))

        threading.Thread(target=work, daemon=True).start()

    # -----------------------------------------------------------
    # Adjusted trial
    # -----------------------------------------------------------
    def build_trial_adj_tab(self):
        top = ttk.Frame(self.tab_trial_adj)
        top.pack(fill='x', pady=6)

        ttk.Label(top, text="Neraca Setelah Penyesuaian", style="Header.TLabel").pack(side='left', padx=8)
        ttk.Button(top, text="Excel", command=lambda: self.export_trial_excel(True)).pack(side='right', padx=6)

        cols = ("No", "Nama Akun", "Tipe", "Debit", "Kredit")
        self.tree_trial_adj = ttk.Treeview(self.tab_trial_adj, columns=cols, show='headings')

        for c in cols:
            w = 140 if c != "Nama Akun" else 360
            self.tree_trial_adj.heading(c, text=c)
            self.tree_trial_adj.column(c, width=w)

        self.tree_trial_adj.pack(fill='both', expand=True, padx=12, pady=8)

    # -----------------------------------------------------------
    # Reports
    # -----------------------------------------------------------
    def build_reports_tab(self):
        top = ttk.Frame(self.tab_reports)
        top.pack(fill='x', pady=6)

        ttk.Label(top, text="Laporan Keuangan", style="Header.TLabel").pack(side='left', padx=8)
        ttk.Button(top, text="Excel", command=self.export_reports_excel).pack(side='right', padx=6)
        ttk.Button(top, text="PDF", command=self.export_reports_pdf).pack(side='right', padx=6)

        frame = ttk.Frame(self.tab_reports)
        frame.pack(fill='both', expand=True, padx=12, pady=8)

        # Income statement
        left = ttk.Frame(frame)
        left.pack(side='left', fill='both', expand=True)

        ttk.Label(left, text="Laba Rugi", style="Header.TLabel").pack(anchor='nw')
        cols1 = ("Tipe", "No", "Nama Akun", "Jumlah")
        self.tree_income = ttk.Treeview(left, columns=cols1, show='headings')

        widths = {"Nama Akun": 220}
        for c in cols1:
            self.tree_income.heading(c, text=c)
            self.tree_income.column(c, width=widths.get(c, 120))

        self.tree_income.pack(fill='both', expand=True, pady=6)

        # Equity reconciliation
        mid = ttk.Frame(frame)
        mid.pack(side='left', fill='both', expand=True)

        ttk.Label(mid, text="Perubahan Ekuitas", style="Header.TLabel").pack(anchor='nw')
        cols2 = ("Keterangan", "Jumlah")
        self.tree_equity = ttk.Treeview(mid, columns=cols2, show='headings')

        for c in cols2:
            self.tree_equity.heading(c, text=c)
            self.tree_equity.column(c, width=220)

        self.tree_equity.pack(fill='both', expand=True, pady=6)

        # Balance sheet
        right = ttk.Frame(frame)
        right.pack(side='left', fill='both', expand=True)

        ttk.Label(right, text="Neraca", style="Header.TLabel").pack(anchor='nw')
        cols3 = ("Sisi", "No", "Nama Akun", "Jumlah")
        self.tree_balance = ttk.Treeview(right, columns=cols3, show='headings')

        widths = {"Nama Akun": 200}
        for c in cols3:
            self.tree_balance.heading(c, text=c)
            self.tree_balance.column(c, width=widths.get(c, 100))

        self.tree_balance.pack(fill='both', expand=True, pady=6)

    def refresh_reports(self):
        try:
            inc, bal, eq = compute_financial_statements(include_adjustments=True)

            # income
            for r in self.tree_income.get_children():
                self.tree_income.delete(r)

            for no, nm, amt in inc["revenues"]:
                self.tree_income.insert("", "end",
                                        values=("Pendapatan", no, nm, f"{amt:,.2f}"))

            self.tree_income.insert("", "end",
                                    values=("", "", "Total Pendapatan",
                                            f"{inc['total_revenue']:,.2f}"))

            for no, nm, amt in inc["expenses"]:
                self.tree_income.insert("", "end",
                                        values=("Beban", no, nm, f"{amt:,.2f}"))

            self.tree_income.insert("", "end",
                                    values=("", "", "Total Beban",
                                            f"{inc['total_expense']:,.2f}"))

            self.tree_income.insert("", "end",
                                    values=("", "", "Laba Bersih",
                                            f"{inc['net_income']:,.2f}"))

            # equity
            for r in self.tree_equity.get_children():
                self.tree_equity.delete(r)

            for label, amt in eq:
                self.tree_equity.insert("", "end", values=(label, f"{amt:,.2f}"))

            # balance sheet
            for r in self.tree_balance.get_children():
                self.tree_balance.delete(r)

            for no, nm, amt in bal["assets"]:
                self.tree_balance.insert("", "end",
                                         values=("Aset", no, nm, f"{amt:,.2f}"))

            self.tree_balance.insert("", "end",
                                     values=("", "", "Total Aset",
                                             f"{bal['total_assets']:,.2f}"))

            for no, nm, amt in bal["liabilities"]:
                self.tree_balance.insert("", "end",
                                         values=("Kewajiban", no, nm, f"{amt:,.2f}"))

            for no, nm, amt in bal["equity"]:
                self.tree_balance.insert("", "end",
                                         values=("Ekuitas", no, nm, f"{amt:,.2f}"))

            self.tree_balance.insert("", "end",
                                     values=("", "", "Total Kewajiban + Ekuitas",
                                             f"{(bal['total_liabilities'] +
                                                bal['total_equity']):,.2f}"))

        except Exception as e:
            print("Error refresh_reports:", e)

    # -----------------------------------------------------------
    # Dashboard
    # -----------------------------------------------------------
    def build_dashboard_tab(self):
        top = ttk.Frame(self.tab_dashboard)
        top.pack(fill='x', pady=6)

        ttk.Label(top, text="Dashboard", style="Header.TLabel").pack(side='left', padx=8)
        ttk.Button(top, text="Refresh", command=self.debounce_refresh).pack(side='right', padx=8)

        area = ttk.Frame(self.tab_dashboard)
        area.pack(fill='both', expand=True, padx=16, pady=16)

        # 1
        self.card1 = tk.Frame(area, bg=CARD_BG)
        self.card1.pack(side='left', fill='both', expand=True, padx=8)
        tk.Label(self.card1, text="Aset vs Kewajiban", bg=CARD_BG,
                 fg=COLOR_PRIMARY, font=("Segoe UI", 12, "bold")).pack(padx=12, pady=8)
        self.fig1 = plt.Figure(figsize=(4, 2))
        self.ax1 = self.fig1.add_subplot(111)
        self.canvas1 = FigureCanvasTkAgg(self.fig1, master=self.card1)
        self.canvas1.get_tk_widget().pack(fill='both', expand=True)

        # 2
        self.card2 = tk.Frame(area, bg=CARD_BG)
        self.card2.pack(side='left', fill='both', expand=True, padx=8)
        tk.Label(self.card2, text="Current Ratio", bg=CARD_BG,
                 fg=COLOR_PRIMARY, font=("Segoe UI", 12, "bold")).pack(padx=12, pady=8)
        self.fig2 = plt.Figure(figsize=(4, 2))
        self.ax2 = self.fig2.add_subplot(111)
        self.canvas2 = FigureCanvasTkAgg(self.fig2, master=self.card2)
        self.canvas2.get_tk_widget().pack(fill='both', expand=True)

        # 3
        self.card3 = tk.Frame(area, bg=CARD_BG)
        self.card3.pack(side='left', fill='both', expand=True, padx=8)
        tk.Label(self.card3, text="Debt-to-Equity", bg=CARD_BG,
                 fg=COLOR_PRIMARY, font=("Segoe UI", 12, "bold")).pack(padx=12, pady=8)
        self.fig3 = plt.Figure(figsize=(4, 2))
        self.ax3 = self.fig3.add_subplot(111)
        self.canvas3 = FigureCanvasTkAgg(self.fig3, master=self.card3)
        self.canvas3.get_tk_widget().pack(fill='both', expand=True)

    def draw_dashboard(self):
        try:
            stats = prepare_balance_and_ratios(include_adjustments=False)

            aset = to_decimal(stats["assets"])
            liab = to_decimal(stats["liabilities"])

            # 1
            self.ax1.clear()
            self.ax1.bar(["Aset", "Kewajiban"], [aset, liab])
            self.canvas1.draw()

            # 2
            self.ax2.clear()
            cr = stats["current_ratio"]
            if cr is None:
                self.ax2.text(0.5, 0.5, "N/A", ha="center", va="center")
            else:
                val = to_decimal(cr)
                self.ax2.barh(["CR"], [val])
                self.ax2.set_xlim(0, max(1.5, val * 1.2))
            self.canvas2.draw()

            # 3
            self.ax3.clear()
            dte = stats["debt_to_equity"]
            if dte is None:
                self.ax3.text(0.5, 0.5, "N/A", ha="center", va="center")
            else:
                val = to_decimal(dte)
                self.ax3.barh(["D/E"], [val])
                self.ax3.set_xlim(0, max(1.5, val * 1.2))
            self.canvas3.draw()

        except Exception as e:
            print("Error draw_dashboard:", e)

    # -----------------------------------------------------------
    # Refresh All
    # -----------------------------------------------------------
    def debounce_refresh(self, delay=0.2):
        if self._debounce_timer:
            self.after_cancel(self._debounce_timer)
        self._debounce_timer = self.after(int(delay * 1000), self.refresh_all)

    def refresh_all(self):
        with self._refresh_lock:
            try:
                # accounts
                for r in self.tree_accounts.get_children():
                    self.tree_accounts.delete(r)
                for no, nm, tipe, sb in list_accounts():
                    self.tree_accounts.insert("", "end",
                        values=(no, nm, tipe, f"{to_decimal(sb):,.2f}"))

                # journal
                for r in self.tree_journal.get_children():
                    self.tree_journal.delete(r)
                for row in list_journal_entries():
                    jid, tgl, d, k, dv, kv, ket = row
                    self.tree_journal.insert("", "end",
                        values=(jid, tgl, d, k, f"{dv:,.2f}", f"{kv:,.2f}", ket))

                # adjustments
                for r in self.tree_adjust.get_children():
                    self.tree_adjust.delete(r)
                for row in list_adjusting_entries(include_applied=True):
                    jid, tgl, d, k, dv, kv, ket, ap = row
                    self.tree_adjust.insert("", "end",
                        values=(jid, tgl, d, k, f"{dv:,.2f}", f"{kv:,.2f}", ket, ap))

                # trial
                for r in self.tree_trial.get_children():
                    self.tree_trial.delete(r)
                for no, nm, tipe, d, k in compute_trial_rows():
                    self.tree_trial.insert("", "end",
                        values=(no, nm, tipe, f"{d:,.2f}", f"{k:,.2f}"))

                # adjusted trial
                for r in self.tree_trial_adj.get_children():
                    self.tree_trial_adj.delete(r)
                for no, nm, tipe, d, k in compute_trial_rows(include_adjustments=True):
                    self.tree_trial_adj.insert("", "end",
                        values=(no, nm, tipe, f"{d:,.2f}", f"{k:,.2f}"))

                # ledger combo refresh
                self.combo_ledger["values"] = [
                    f"{a[0]} - {a[1]}" for a in list_accounts()
                ]

                # reports
                self.refresh_reports()

                # dashboard
                self.draw_dashboard()

            except Exception as e:
                print("Error refresh_all:", e)

    # -----------------------------------------------------------
    # Export
    # -----------------------------------------------------------
    def export_trial_excel(self, adj=False):
        path = filedialog.asksaveasfilename(defaultextension=".xlsx")
        if path:
            try:
                export_trial_to_excel(path, adj)
                messagebox.showinfo("OK", "Neraca disimpan.")
            except Exception as e:
                messagebox.showerror("Error", str(e))

    def export_journal_excel(self):
        path = filedialog.asksaveasfilename(defaultextension=".xlsx")
        if path:
            try:
                export_journal_to_excel(path)
                messagebox.showinfo("OK", "Jurnal disimpan.")
            except Exception as e:
                messagebox.showerror("Error", str(e))

    def export_adjust_excel(self):
        path = filedialog.asksaveasfilename(defaultextension=".xlsx")
        if path:
            try:
                export_adjusting_to_excel(path)
                messagebox.showinfo("OK", "Penyesuaian disimpan.")
            except Exception as e:
                messagebox.showerror("Error", str(e))

    def export_reports_excel(self):
        path = filedialog.asksaveasfilename(defaultextension=".xlsx")
        if path:
            try:
                export_reports_to_excel(path, include_adjustments=True)
                messagebox.showinfo("OK", "Laporan disimpan.")
            except Exception as e:
                messagebox.showerror("Error", str(e))

    def export_reports_pdf(self):
        path = filedialog.asksaveasfilename(defaultextension=".pdf")
        if path:
            try:
                export_reports_to_pdf(path, include_adjustments=True)
                messagebox.showinfo("OK", "PDF disimpan.")
            except Exception as e:
                messagebox.showerror("Error", str(e))

    # -----------------------------------------------------------
    # Auto Cycle
    # -----------------------------------------------------------
    def run_cycle(self):
        if messagebox.askyesno("Konfirmasi", "Terapkan semua penyesuaian ke jurnal?"):
            self.ui_apply_adjustments()
