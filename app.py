import os
import sys
from ui.main_window import MainApp
from core.db import DBHelper
from core.config import DB_FILENAME


def main():
    # Pastikan database dibuat dulu
    try:
        db = DBHelper(DB_FILENAME)
    except Exception as e:
        print("DB init error:", e)
        pass

    # Jalankan aplikasi utama
    app = MainApp('demo@local')
    app.mainloop()


if __name__ == "__main__":
    main()
