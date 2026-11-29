"""Entry point for Budget Familial desktop app."""
import sys
import os

# Ensure package importable when run as script
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database import init_db
from ui.app import App


def main():
    init_db()
    # Generate due recurring transactions
    try:
        import database
        database.process_recurring()
    except Exception as e:
        print("Recurring processing error:", e)
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()