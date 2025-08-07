import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from datetime import datetime

# Database Setup
class Database:
    def __init__(self, db_name="finance_tracker.db"):
        self.conn = sqlite3.connect(db_name)
        self.cursor = self.conn.cursor()
        self.create_tables()

    def create_tables(self):
# Transactions table
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                type TEXT NOT NULL,
                category TEXT NOT NULL,
                amount REAL NOT NULL,
                note TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
# Budget settings table
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS budget_settings (
                month TEXT PRIMARY KEY,
                budget_amount REAL NOT NULL
            )
        ''')
        self.conn.commit()

    def add_transaction(self, date, trans_type, category, amount, note):
        try:
            self.cursor.execute(
                "INSERT INTO transactions (date, type, category, amount, note) VALUES (?, ?, ?, ?, ?)",
                (date, trans_type, category, amount, note)
            )
            self.conn.commit()
            return True
        except sqlite3.Error as e:
            messagebox.showerror("Database Error", f"Failed to add transaction: {e}")
            return False

    def get_transactions(self, month_year=None, category=None):
        query = "SELECT date, type, category, amount, note FROM transactions"
        params, conditions = [], []
        if month_year:
            conditions.append("strftime('%Y-%m', date) = ?")
            params.append(month_year)
        if category and category != "All":
            conditions.append("category = ?")
            params.append(category)
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        query += " ORDER BY date DESC, timestamp DESC"
        self.cursor.execute(query, params)
        return self.cursor.fetchall()

    def set_budget(self, month, amount):
        try:
            self.cursor.execute("INSERT OR REPLACE INTO budget_settings (month, budget_amount) VALUES (?, ?)",
                                (month, amount))
            self.conn.commit()
            return True
        except sqlite3.Error as e:
            messagebox.showerror("Database Error", f"Failed to set budget: {e}")
            return False

    def get_budget(self, month):
        self.cursor.execute("SELECT budget_amount FROM budget_settings WHERE month = ?", (month,))
        res = self.cursor.fetchone()
        return res[0] if res else 0

    def get_monthly_summary(self, month_year):
        self.cursor.execute(
            "SELECT SUM(amount) FROM transactions WHERE strftime('%Y-%m', date)=? AND type='Expense'",
            (month_year,)
        )
        expenses = self.cursor.fetchone()[0] or 0.0

        self.cursor.execute(
            "SELECT SUM(amount) FROM transactions WHERE strftime('%Y-%m', date)=? AND type='Income'",
            (month_year,)
        )
        income = self.cursor.fetchone()[0] or 0.0

        return income, expenses

    def get_all_categories(self):
        self.cursor.execute("SELECT DISTINCT category FROM transactions WHERE type = 'Expense'")
        return [row[0] for row in self.cursor.fetchall()]

    def close(self):
        self.conn.close()


# Main Application Class
class FinanceTrackerApp:
    def __init__(self, master):
        self.master = master
        master.title("Personal Finance Tracker")
        master.geometry("800x600")
        master.resizable(False, False)

        self.db = Database()

        self.frames = {}
        for F in (DashboardFrame, AddTransactionFrame, HistoryFrame, SummaryFrame, BudgetFrame):
            frame = F(master, self)
            self.frames[F.__name__] = frame
            frame.grid(row=0, column=0, sticky="nsew")

        self.show_frame("DashboardFrame")
        master.grid_rowconfigure(0, weight=1)
        master.grid_columnconfigure(0, weight=1)

    def show_frame(self, frame_name):
        frame = self.frames[frame_name]
        frame.tkraise()
        if frame_name == "DashboardFrame":
            frame.refresh_dashboard()
        elif frame_name == "HistoryFrame":
            frame.refresh_history()
        elif frame_name == "SummaryFrame":
            frame.refresh_summary()
        elif frame_name == "BudgetFrame":
            frame.refresh_budget_display()


# Dashboard Frame
class DashboardFrame(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, bg="#e0f2f7")
        self.controller = controller

        nav_frame = tk.Frame(self, bg="#cce0e6")
        nav_frame.pack(side="top", fill="x", pady=10)
        for text, fn in [("Add Transaction", "AddTransactionFrame"),
                         ("View History", "HistoryFrame"),
                         ("Monthly Summary", "SummaryFrame"),
                         ("Set Budget", "BudgetFrame")]:
            ttk.Button(nav_frame, text=text, command=lambda f=fn: controller.show_frame(f)).pack(side="left", padx=10)

        overview = tk.LabelFrame(self, text="Current Month Overview", bg="#ffffff", padx=20, pady=20)
        overview.pack(padx=20, pady=20, fill="both", expand=True)

        self.current_month_label = tk.Label(overview, text="", font=("Arial", 14, "bold"), bg="#ffffff")
        self.current_month_label.pack(pady=5)
        self.total_income_label = tk.Label(overview, text="Total Income: ₹0.00", fg="green", bg="#ffffff")
        self.total_income_label.pack(anchor="w", pady=2)
        self.total_expenses_label = tk.Label(overview, text="Total Expenses: ₹0.00", fg="red", bg="#ffffff")
        self.total_expenses_label.pack(anchor="w", pady=2)
        self.monthly_budget_label = tk.Label(overview, text="Monthly Budget: ₹0.00", bg="#ffffff")
        self.monthly_budget_label.pack(anchor="w", pady=2)
        self.remaining_budget_label = tk.Label(overview, text="Remaining Budget: ₹0.00", font=("Arial", 12, "bold"), bg="#ffffff")
        self.remaining_budget_label.pack(anchor="w", pady=5)
        self.alert_label = tk.Label(overview, text="", font=("Arial", 12, "bold"), bg="#ffffff")
        self.alert_label.pack(pady=10)

    def refresh_dashboard(self):
        m = datetime.now().strftime("%Y-%m")
        self.current_month_label.config(text=f"Month: {datetime.now():%B %Y}")
        income, exp = self.controller.db.get_monthly_summary(m)
        budget = self.controller.db.get_budget(m)

        self.total_income_label.config(text=f"Total Income: ₹{income:,.2f}")
        self.total_expenses_label.config(text=f"Total Expenses: ₹{exp:,.2f}")
        self.monthly_budget_label.config(text=f"Monthly Budget: ₹{budget:,.2f}")

        rem = budget - exp
        self.remaining_budget_label.config(text=f"Remaining Budget: ₹{rem:,.2f}", fg="green" if rem >= 0 else "red")

        if budget == 0:
            self.alert_label.config(text="No budget set for this month.", fg="gray")
        elif rem < 0:
            self.alert_label.config(text=f"Budget OVERSPENT by ₹{-rem:,.2f}!", fg="red")
        elif rem <= budget * 0.20:
            self.alert_label.config(text=f"Warning: Only ₹{rem:,.2f} left!", fg="orange")
        else:
            self.alert_label.config(text="Budget is healthy!", fg="blue")


# Add Transaction Frame
class AddTransactionFrame(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, bg="#f2f2f2")
        self.controller = controller

        frm = tk.LabelFrame(self, text="Add New Transaction", bg="#ffffff", padx=20, pady=20)
        frm.pack(padx=50, pady=50, fill="both", expand=True)

        tk.Label(frm, text="Amount (₹):", bg="#ffffff").grid(row=0, column=0, sticky="w", pady=5)
        self.amount_entry = ttk.Entry(frm); self.amount_entry.grid(row=0, column=1, pady=5, sticky="ew")

        tk.Label(frm, text="Type:", bg="#ffffff").grid(row=1, column=0, sticky="w", pady=5)
        self.trans_type = tk.StringVar(value="Expense")
        ttk.Radiobutton(frm, text="Expense", variable=self.trans_type, value="Expense").grid(row=1, column=1, sticky="w")
        ttk.Radiobutton(frm, text="Income", variable=self.trans_type, value="Income").grid(row=1, column=2, sticky="w")

        tk.Label(frm, text="Category:", bg="#ffffff").grid(row=2, column=0, sticky="w", pady=5)
        cats = ["Food", "Transport", "Bills", "Entertainment", "Shopping", "Health", "Education", "Salary", "Gift", "Other Income", "Others"]
        self.cat_var = tk.StringVar(value=cats[0])
        self.cat_dropdown = ttk.Combobox(frm, textvariable=self.cat_var, values=cats)
        self.cat_dropdown.grid(row=2, column=1, pady=5, sticky="ew")

        tk.Label(frm, text="Date (YYYY-MM-DD):", bg="#ffffff").grid(row=3, column=0, sticky="w", pady=5)
        self.date_entry = ttk.Entry(frm)
        self.date_entry.insert(0, datetime.now().strftime("%Y-%m-%d"))
        self.date_entry.grid(row=3, column=1, pady=5, sticky="ew")

        tk.Label(frm, text="Note:", bg="#ffffff").grid(row=4, column=0, sticky="w", pady=5)
        self.note_entry = ttk.Entry(frm); self.note_entry.grid(row=4, column=1, pady=5, sticky="ew")

        ttk.Button(frm, text="Add Transaction", command=self._add_transaction).grid(row=5, column=0, columnspan=2, pady=10)
        ttk.Button(self, text="Back to Dashboard", command=lambda: controller.show_frame("DashboardFrame")).pack(pady=10)

        frm.grid_columnconfigure(1, weight=1)

    def _add_transaction(self):
        try:
            amt = float(self.amount_entry.get())
            if amt <= 0: raise ValueError
        except:
            messagebox.showwarning("Invalid Amount", "Enter a positive number.")
            return

        dt = self.date_entry.get()
        try:
            datetime.strptime(dt, "%Y-%m-%d")
        except:
            messagebox.showwarning("Invalid Date Format", "Use YYYY‑MM‑DD.")
            return

        if self.controller.db.add_transaction(dt, self.trans_type.get(), self.cat_var.get(), amt, self.note_entry.get()):
            messagebox.showinfo("Success", "Transaction added!")
            self.amount_entry.delete(0, tk.END)
            self.note_entry.delete(0, tk.END)
            self.date_entry.delete(0, tk.END)
            self.date_entry.insert(0, datetime.now().strftime("%Y-%m-%d"))
            self.trans_type.set("Expense")
            self.cat_dropdown.set(self.cat_var.get())
        else:
            messagebox.showerror("Error", "Failed to add transaction.")


# History Frame
class HistoryFrame(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, bg="#f8f8f8")
        self.controller = controller

        frm = tk.Frame(self, bg="#e8e8e8", pady=10, padx=10)
        frm.pack(fill="x", pady=10)
        tk.Label(frm, text="Month:", bg="#e8e8e8").pack(side="left", padx=5)
        self.month_cb = ttk.Combobox(frm, state="readonly"); self.month_cb.pack(side="left", padx=5)
        self.month_cb.bind("<<ComboboxSelected>>", self.refresh_history)

        tk.Label(frm, text="Category:", bg="#e8e8e8").pack(side="left", padx=5)
        self.cat_cb = ttk.Combobox(frm, state="readonly"); self.cat_cb.pack(side="left", padx=5)
        self.cat_cb.bind("<<ComboboxSelected>>", self.refresh_history)

        ttk.Button(frm, text="Reset Filters", command=self.reset_filters).pack(side="left", padx=10)
        ttk.Button(frm, text="Export CSV", command=self.export_csv).pack(side="right", padx=10)

        cols = ("Date", "Type", "Category", "Amount", "Note")
        self.tree = ttk.Treeview(self, columns=cols, show="headings")
        for c in cols:
            self.tree.heading(c, text=c); self.tree.column(c, anchor="center")
        self.tree.pack(fill="both", expand=True, padx=10, pady=10)

        ttk.Button(self, text="Back to Dashboard", command=lambda: controller.show_frame("DashboardFrame")).pack(pady=10)

        self.populate_filter_options()
        self.refresh_history()

    def populate_filter_options(self):
        cur = self.controller.db.cursor
        cur.execute("SELECT DISTINCT strftime('%Y-%m', date) FROM transactions ORDER BY 1 DESC")
        months = ["All"] + [r[0] for r in cur.fetchall()]
        self.month_cb['values'] = months; self.month_cb.set("All")

        cats = ["All"] + self.controller.db.get_all_categories()
        self.cat_cb['values'] = cats; self.cat_cb.set("All")

    def refresh_history(self, event=None):
        for i in self.tree.get_children():
            self.tree.delete(i)
        m = self.month_cb.get(); m = None if m == "All" else m
        c = self.cat_cb.get(); c = None if c == "All" else c
        for row in self.controller.db.get_transactions(m, c):
            self.tree.insert("", "end", values=(row[0], row[1], row[2], f"₹{row[3]:,.2f}", row[4]))

    def reset_filters(self):
        self.month_cb.set("All"); self.cat_cb.set("All")
        self.refresh_history()

    def export_csv(self):
        from tkinter import filedialog
        import csv
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV files", ".csv")])
        if not path: return
        try:
            data = self.controller.db.get_transactions()
            with open(path, 'w', newline='', encoding='utf-8') as f:
                w = csv.writer(f)
                w.writerow(["Date","Type","Category","Amount","Note"])
                w.writerows(data)
            messagebox.showinfo("Export Complete", f"Saved to {path}")
        except Exception as e:
            messagebox.showerror("Export Error", str(e))


# Summary Frame
class SummaryFrame(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, bg="#e6ffe6")
        self.controller = controller

        frm = tk.LabelFrame(self, text="Monthly Summary", bg="#ffffff", padx=20, pady=20)
        frm.pack(pady=50, padx=50, fill="both", expand=True)

        self.month_cb = ttk.Combobox(frm, state="readonly")
        self.month_cb.pack(pady=10)
        self.month_cb.bind("<<ComboboxSelected>>", self.refresh_summary)

        self.income_lbl = tk.Label(frm, text="Total Income: ₹0.00", fg="green", bg="#ffffff")
        self.income_lbl.pack(anchor="w", pady=5)
        self.expense_lbl = tk.Label(frm, text="Total Expenses: ₹0.00", fg="red", bg="#ffffff")
        self.expense_lbl.pack(anchor="w", pady=5)
        self.net_lbl = tk.Label(frm, text="Net Balance: ₹0.00", font=("Arial", 14, "bold"), bg="#ffffff")
        self.net_lbl.pack(anchor="w", pady=10)

        ttk.Button(self, text="Back to Dashboard", command=lambda: controller.show_frame("DashboardFrame")).pack(pady=10)

        self.populate_months()
        self.refresh_summary()

    def populate_months(self):
        cur = self.controller.db.cursor
        cur.execute("SELECT DISTINCT strftime('%Y-%m', date) FROM transactions ORDER BY 1 DESC")
        months = [r[0] for r in cur.fetchall()] or [datetime.now().strftime("%Y-%m")]
        self.month_cb['values'], self.month_cb.set = months, months[0]

    def refresh_summary(self, event=None):
        m = self.month_cb.get()
        income, exp = self.controller.db.get_monthly_summary(m)
        net = income - exp
        self.income_lbl.config(text=f"Total Income: ₹{income:,.2f}")
        self.expense_lbl.config(text=f"Total Expenses: ₹{exp:,.2f}")
        self.net_lbl.config(text=f"Net Balance: ₹{net:,.2f}", fg="green" if net >= 0 else "red")


# Budget Frame
class BudgetFrame(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, bg="#fff5e6")
        self.controller = controller

        frm = tk.LabelFrame(self, text="Set Monthly Budget", bg="#ffffff", padx=20, pady=20)
        frm.pack(pady=50, padx=50, fill="both", expand=True)

        tk.Label(frm, text="Month (YYYY-MM):", bg="#ffffff").grid(row=0, column=0, pady=5, sticky="w")
        self.month_entry = ttk.Entry(frm); self.month_entry.grid(row=0, column=1, pady=5, sticky="ew")
        self.month_entry.insert(0, datetime.now().strftime("%Y-%m"))

        tk.Label(frm, text="Budget Amount (₹):", bg="#ffffff").grid(row=1, column=0, pady=5, sticky="w")
        self.amount_entry = ttk.Entry(frm); self.amount_entry.grid(row=1, column=1, pady=5, sticky="ew")

        ttk.Button(frm, text="Set Budget", command=self.set_budget).grid(row=2, column=0, columnspan=2, pady=10)
        self.current_lbl = tk.Label(frm, text="Current Budget: ₹0.00", bg="#ffffff")
        self.current_lbl.grid(row=3, column=0, columnspan=2, pady=10)

        ttk.Button(self, text="Back to Dashboard", command=lambda: controller.show_frame("DashboardFrame")).pack(pady=10)

        frm.grid_columnconfigure(1, weight=1)
        self.refresh_budget_display()

    def set_budget(self):
        m = self.month_entry.get()
        try:
            datetime.strptime(m, "%Y-%m")
            amt = float(self.amount_entry.get())
            if amt < 0:
                raise ValueError
        except:
            messagebox.showwarning("Invalid Input", "Check month format or negative amount.")
            return

        if self.controller.db.set_budget(m, amt):
            messagebox.showinfo("Success", f"Budget set for {m}.")
            self.refresh_budget_display()
        else:
            messagebox.showerror("Error", "Failed to set budget.")

    def refresh_budget_display(self, event=None):
        m = self.month_entry.get()
        try:
            datetime.strptime(m, "%Y-%m")
            b = self.controller.db.get_budget(m)
            self.current_lbl.config(text=f"Current Budget for {m}: ₹{b:,.2f}")
        except:
            self.current_lbl.config(text="Invalid month format", fg="red")


# Main execution
if __name__ == "__main__":
    root = tk.Tk()
    app = FinanceTrackerApp(root)
    root.mainloop()
