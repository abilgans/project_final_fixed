import tkinter as tk
from tkinter import ttk, messagebox
from core.auth import register_user_with_otp, verify_activation_otp, verify_password_and_active

class ActivationDialog(tk.Toplevel):
    def __init__(self, parent, email):
        super().__init__(parent)
        self.email = email
        self.title("Aktivasi Akun")
        self.geometry("320x150")
        self.resizable(False, False)
        frm = ttk.Frame(self, padding=12); frm.pack(fill='both', expand=True)
        ttk.Label(frm, text=f"Masukkan OTP untuk {email}").pack(pady=(10,5))
        self.entry_otp = ttk.Entry(frm); self.entry_otp.pack(fill='x', padx=4)
        ttk.Button(frm, text="Aktivasi", command=self.do_activate).pack(pady=8)

    def do_activate(self):
        otp = self.entry_otp.get().strip()
        if not otp:
            messagebox.showwarning("Peringatan", "Masukkan OTP dulu")
            return
        ok, msg = verify_activation_otp(self.email, otp)
        if ok:
            messagebox.showinfo("Sukses", msg)
            self.destroy()
        else:
            messagebox.showerror("Error", msg)

class LoginWindow(tk.Toplevel):
    def __init__(self, parent, on_success):
        super().__init__(parent)
        self.on_success = on_success
        self.title("Login")
        self.geometry("380x260")
        self.resizable(False, False)
        frm = ttk.Frame(self, padding=12); frm.pack(fill='both', expand=True)
        ttk.Label(frm, text="Email:").pack(anchor='w')
        self.e_email = ttk.Entry(frm); self.e_email.pack(fill='x', pady=4)
        ttk.Label(frm, text="Password:").pack(anchor='w')
        self.e_pass = ttk.Entry(frm, show='*'); self.e_pass.pack(fill='x', pady=4)
        ttk.Button(frm, text="Login", command=self.do_login).pack(fill='x', pady=(10,4))
        ttk.Button(frm, text="Register + Kirim OTP", command=self.do_register).pack(fill='x')

    def do_register(self):
        email = self.e_email.get().strip(); password = self.e_pass.get().strip()
        if not email or not password:
            messagebox.showwarning("Peringatan", "Email dan password wajib diisi"); return
        ok, msg = register_user_with_otp(email, password)
        messagebox.showinfo("Info", msg)
        if ok:
            ActivationDialog(self, email)

    def do_login(self):
        email = self.e_email.get().strip(); password = self.e_pass.get().strip()
        ok, msg = verify_password_and_active(email, password)
        if ok:
            self.destroy(); self.on_success(email)
        else:
            messagebox.showerror("Login gagal", msg)
