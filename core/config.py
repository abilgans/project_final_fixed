# core/config.py
# Centralized configuration and constants

DB_FILENAME = "akuntansi.db"

APP_TITLE = "Project SIA - Kelompok Ngapak"

COLOR_PRIMARY = "#8C1A11"    # Merah tua khas pilar klenteng
COLOR_ACCENT  = "#C62828"    # Merah terang aksen
COLOR_GOLD    = "#D4AF37"    # Emas ornamen
COLOR_TEXT    = "#2B2B2B"    # Hitam lembut
WINDOW_BG     = "#FAF3E0"    # Putih krem tradisional
CARD_BG       = "#FFFFFF"    # Putih bersih
FONT = ("Segoe UI", 10)

# SMTP (untuk OTP) - kosongkan jika tidak dipakai
SMTP_EMAIL = "abilhakam04@gmail.com"
SMTP_PASSWORD = "pwwc mdza lbtu mvtz"
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
OTP_TTL_SECONDS = 600

# DB retry policy for SQLite locked errors
DB_MAX_RETRIES = 5
DB_RETRY_BACKOFF = 0.12  # seconds, multiplied each retry
