
import sqlite3
import re
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import date, timedelta
from pathlib import Path

DB_FILE = Path(__file__).with_name("health_insurance.db")
BASE_PREMIUM = 5000.0


def calculate_risk(age, bmi, smoker, diabetes, blood_pressure):
    """Return risk category, premium loading percentage and eligibility."""
    if age > 65 or bmi > 35:
        return "Hard Decline", 0.0, False

    if diabetes and blood_pressure:
        return "High", 0.75, True
    if smoker or age >= 45 or diabetes or blood_pressure or bmi >= 30:
        return "Medium", 0.35, True
    return "Low", 0.0, True


def calculate_premium(age, bmi, smoker, diabetes, blood_pressure):
    risk, loading, eligible = calculate_risk(
        age, bmi, smoker, diabetes, blood_pressure
    )
    if not eligible:
        return risk, None, False
   
    premium = BASE_PREMIUM * (1 + loading)
    if age >= 45:
        premium += 500
    if bmi >= 30:
        premium += 500
    return risk, round(premium, 2), True


class Database:
    def __init__(self, db_path=DB_FILE):
        self.conn = sqlite3.connect(db_path)
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.create_tables()

    def create_tables(self):
        with self.conn:
            self.conn.executescript("""
                CREATE TABLE IF NOT EXISTS Customers (
                    customer_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    full_name TEXT NOT NULL,
                    age INTEGER NOT NULL,
                    gender TEXT,
                    phone TEXT,
                    email TEXT,
                    address TEXT
                );

                CREATE TABLE IF NOT EXISTS Health_Profile (
                    profile_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    customer_id INTEGER NOT NULL UNIQUE,
                    bmi REAL NOT NULL,
                    smoker INTEGER NOT NULL DEFAULT 0,
                    diabetes INTEGER NOT NULL DEFAULT 0,
                    blood_pressure INTEGER NOT NULL DEFAULT 0,
                    risk_level TEXT NOT NULL,
                    FOREIGN KEY(customer_id) REFERENCES Customers(customer_id)
                        ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS Policies (
                    policy_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    customer_id INTEGER NOT NULL,
                    policy_type TEXT NOT NULL,
                    premium REAL NOT NULL,
                    start_date TEXT NOT NULL,
                    end_date TEXT NOT NULL,
                    status TEXT NOT NULL,
                    FOREIGN KEY(customer_id) REFERENCES Customers(customer_id)
                        ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS Renewals (
                    renewal_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    policy_id INTEGER NOT NULL,
                    renewal_date TEXT NOT NULL,
                    new_end_date TEXT NOT NULL,
                    amount REAL NOT NULL,
                    FOREIGN KEY(policy_id) REFERENCES Policies(policy_id)
                        ON DELETE CASCADE
                );
            """)

    def add_customer(self, customer, health):
        with self.conn:
            cur = self.conn.execute("""
                INSERT INTO Customers(full_name, age, gender, phone, email, address)
                VALUES (?, ?, ?, ?, ?, ?)
            """, customer)
            customer_id = cur.lastrowid
            self.conn.execute("""
                INSERT INTO Health_Profile
                (customer_id, bmi, smoker, diabetes, blood_pressure, risk_level)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (customer_id, *health))
        return customer_id

    def list_customers(self, search=""):
        pattern = f"%{search}%"
        return self.conn.execute("""
            SELECT c.customer_id, c.full_name, c.age, c.phone, h.risk_level
            FROM Customers c
            LEFT JOIN Health_Profile h ON c.customer_id = h.customer_id
            WHERE c.full_name LIKE ? OR CAST(c.customer_id AS TEXT) LIKE ?
            ORDER BY c.customer_id DESC
        """, (pattern, pattern)).fetchall()

    def customer_details(self, customer_id):
        return self.conn.execute("""
            SELECT c.customer_id, c.full_name, c.age, c.gender, c.phone,
                   c.email, c.address, h.bmi, h.smoker, h.diabetes,
                   h.blood_pressure, h.risk_level
            FROM Customers c JOIN Health_Profile h
            ON c.customer_id = h.customer_id
            WHERE c.customer_id = ?
        """, (customer_id,)).fetchone()

    def issue_policy(self, customer_id, policy_type, premium, years=1):
        start = date.today()
        end = start + timedelta(days=365 * years)
        with self.conn:
            cur = self.conn.execute("""
                INSERT INTO Policies
                (customer_id, policy_type, premium, start_date, end_date, status)
                VALUES (?, ?, ?, ?, ?, 'Active')
            """, (customer_id, policy_type, premium, start.isoformat(), end.isoformat()))
        return cur.lastrowid

    def list_policies(self, search=""):
        pattern = f"%{search}%"
        today = date.today().isoformat()
        with self.conn:
            self.conn.execute("""
                UPDATE Policies SET status =
                CASE WHEN end_date < ? THEN 'Expired' ELSE 'Active' END
            """, (today,))
        return self.conn.execute("""
            SELECT p.policy_id, c.full_name, p.policy_type, p.premium,
                   p.start_date, p.end_date, p.status
            FROM Policies p JOIN Customers c ON p.customer_id = c.customer_id
            WHERE c.full_name LIKE ? OR CAST(p.policy_id AS TEXT) LIKE ?
            ORDER BY p.policy_id DESC
        """, (pattern, pattern)).fetchall()

    def renew_policy(self, policy_id):
        row = self.conn.execute("""
            SELECT premium, end_date, status FROM Policies WHERE policy_id = ?
        """, (policy_id,)).fetchone()
        if not row:
            raise ValueError("Policy ID not found.")
        premium, old_end, _ = row
        old_date = date.fromisoformat(old_end)
        start = max(date.today(), old_date)
        new_end = start + timedelta(days=365)
        with self.conn:
            self.conn.execute("""
                UPDATE Policies SET end_date = ?, status = 'Active'
                WHERE policy_id = ?
            """, (new_end.isoformat(), policy_id))
            self.conn.execute("""
                INSERT INTO Renewals(policy_id, renewal_date, new_end_date, amount)
                VALUES (?, ?, ?, ?)
            """, (policy_id, date.today().isoformat(), new_end.isoformat(), premium))
        return new_end.isoformat()

    def close(self):
        self.conn.close()


class HealthInsuranceApp:
    def __init__(self, root):
        self.root = root
        self.root.title("E-Health Insurance Management System")
        self.root.geometry("1050x680")
        self.root.minsize(900, 600)
        self.db = Database()
        self.current_customer_id = None
        self.show_login()

    def clear(self):
        for widget in self.root.winfo_children():
            widget.destroy()

    def show_login(self):
        self.clear()
        frame = ttk.Frame(self.root, padding=35)
        frame.place(relx=0.5, rely=0.5, anchor="center")
        ttk.Label(frame, text="E-Health Insurance Management System",
                  font=("Arial", 18, "bold")).grid(row=0, column=0, columnspan=2, pady=15)
        ttk.Label(frame, text="Admin Login", font=("Arial", 13)).grid(
            row=1, column=0, columnspan=2, pady=8)
        ttk.Label(frame, text="Username").grid(row=2, column=0, sticky="w", pady=6)
        self.username = ttk.Entry(frame, width=28)
        self.username.grid(row=2, column=1, pady=6)
        ttk.Label(frame, text="Password").grid(row=3, column=0, sticky="w", pady=6)
        self.password = ttk.Entry(frame, width=28, show="*")
        self.password.grid(row=3, column=1, pady=6)
        ttk.Button(frame, text="Login", command=self.login).grid(
            row=4, column=0, columnspan=2, pady=15, sticky="ew")
        ttk.Label(frame, text="Demo credentials: admin / admin123",
                  foreground="gray").grid(row=5, column=0, columnspan=2)

    def login(self):
        if self.username.get() == "admin" and self.password.get() == "admin123":
            self.show_dashboard()
        else:
            messagebox.showerror("Login failed", "Invalid username or password.")

    def show_dashboard(self):
        self.clear()
        top = ttk.Frame(self.root, padding=12)
        top.pack(fill="x")
        ttk.Label(top, text="E-Health Insurance Management System",
                  font=("Arial", 18, "bold")).pack(side="left")
        ttk.Button(top, text="Logout", command=self.show_login).pack(side="right")
        tabs = ttk.Notebook(self.root)
        tabs.pack(fill="both", expand=True, padx=12, pady=8)

        self.customer_tab = ttk.Frame(tabs, padding=12)
        self.policy_tab = ttk.Frame(tabs, padding=12)
        tabs.add(self.customer_tab, text="Customer Registration")
        tabs.add(self.policy_tab, text="Policy Management")
        self.build_customer_tab()
        self.build_policy_tab()

    def build_customer_tab(self):
        form = ttk.LabelFrame(self.customer_tab, text="Customer and Health Details", padding=12)
        form.pack(fill="x")
        self.fields = {}
        labels = [
            ("Full name", "name"), ("Age", "age"), ("Gender", "gender"),
            ("Phone", "phone"), ("Email", "email"), ("Address", "address"),
            ("BMI", "bmi")
        ]
        for i, (label, key) in enumerate(labels):
            r, c = divmod(i, 4)
            ttk.Label(form, text=label).grid(row=r*2, column=c, sticky="w", padx=5, pady=3)
            entry = ttk.Entry(form, width=24)
            entry.grid(row=r*2+1, column=c, sticky="ew", padx=5, pady=3)
            self.fields[key] = entry

        self.smoker = tk.BooleanVar()
        self.diabetes = tk.BooleanVar()
        self.bp = tk.BooleanVar()
        checks = ttk.Frame(form)
        checks.grid(row=4, column=0, columnspan=4, sticky="w", pady=8)
        ttk.Checkbutton(checks, text="Smoker", variable=self.smoker).pack(side="left", padx=8)
        ttk.Checkbutton(checks, text="Diabetes", variable=self.diabetes).pack(side="left", padx=8)
        ttk.Checkbutton(checks, text="Blood Pressure", variable=self.bp).pack(side="left", padx=8)
        ttk.Button(form, text="Register Customer", command=self.register_customer).grid(
            row=5, column=0, columnspan=2, sticky="ew", padx=5, pady=8)
        ttk.Button(form, text="Clear Form", command=self.clear_customer_form).grid(
            row=5, column=2, columnspan=2, sticky="ew", padx=5, pady=8)

        search_frame = ttk.Frame(self.customer_tab)
        search_frame.pack(fill="x", pady=(12, 4))
        ttk.Label(search_frame, text="Search name / customer ID:").pack(side="left")
        self.customer_search = ttk.Entry(search_frame, width=30)
        self.customer_search.pack(side="left", padx=6)
        ttk.Button(search_frame, text="Search", command=self.refresh_customers).pack(side="left")
        ttk.Button(search_frame, text="Show All", command=lambda: self.refresh_customers("")).pack(side="left", padx=5)
        self.customer_tree = self.make_tree(
            self.customer_tab, ("ID", "Name", "Age", "Phone", "Risk"),
            ("customer_id", "full_name", "age", "phone", "risk_level"))
        self.refresh_customers()

    def clear_customer_form(self):
        for entry in self.fields.values():
            entry.delete(0, tk.END)
        self.smoker.set(False)
        self.diabetes.set(False)
        self.bp.set(False)

    def register_customer(self):
        try:
            name = self.fields["name"].get().strip()
            age = int(self.fields["age"].get())
            bmi = float(self.fields["bmi"].get())
            if not name:
                raise ValueError("Full name is required.")
            if not 1 <= age <= 120:
                raise ValueError("Age must be between 1 and 120.")
            if not 10 <= bmi <= 80:
                raise ValueError("BMI must be between 10 and 80.")

            gender = self.fields["gender"].get().strip()
            phone = self.fields["phone"].get().strip()
            email = self.fields["email"].get().strip()
            address = self.fields["address"].get().strip()
            if phone and not re.fullmatch(r"[0-9+()\-\s]{7,20}", phone):
                raise ValueError("Enter a valid phone number (7–20 characters).")
            if email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
                raise ValueError("Enter a valid email address.")
            risk, premium, eligible = calculate_premium(
                age, bmi, self.smoker.get(), self.diabetes.get(), self.bp.get())
            if not eligible:
                messagebox.showwarning(
                    "Hard Decline",
                    "This applicant is not eligible under the project's sample rules "
                    "(age > 65 or BMI > 35). Customer was not registered.")
                return
            customer = (
                name, age, gender, phone, email, address
            )
            health = (bmi, int(self.smoker.get()), int(self.diabetes.get()),
                      int(self.bp.get()), risk)
            customer_id = self.db.add_customer(customer, health)
            self.current_customer_id = customer_id
            messagebox.showinfo(
                "Customer Registered",
                f"Customer ID: {customer_id}\nRisk: {risk}\nEstimated annual premium: ₹{premium:,.2f}")
            self.clear_customer_form()
            self.refresh_customers()
            self.refresh_customer_choices()
        except ValueError as exc:
            messagebox.showerror("Invalid input", str(exc))
        except sqlite3.Error as exc:
            messagebox.showerror("Database error", str(exc))

    def build_policy_tab(self):
        issue = ttk.LabelFrame(self.policy_tab, text="Issue Policy", padding=12)
        issue.pack(fill="x")
        ttk.Label(issue, text="Customer").grid(row=0, column=0, padx=5, pady=5)
        self.customer_choice = ttk.Combobox(issue, width=35, state="readonly")
        self.customer_choice.grid(row=0, column=1, padx=5, pady=5)
        ttk.Label(issue, text="Policy type").grid(row=0, column=2, padx=5, pady=5)
        self.policy_type = ttk.Combobox(
            issue, values=["Individual", "Family Floater", "Senior Citizen"],
            state="readonly", width=22)
        self.policy_type.current(0)
        self.policy_type.grid(row=0, column=3, padx=5, pady=5)
        ttk.Button(issue, text="Issue Policy", command=self.issue_policy).grid(
            row=1, column=0, columnspan=2, sticky="ew", padx=5, pady=6)
        ttk.Button(issue, text="Export Excel Report", command=self.export_excel).grid(
            row=1, column=2, columnspan=2, sticky="ew", padx=5, pady=6)

        search = ttk.Frame(self.policy_tab)
        search.pack(fill="x", pady=(12, 4))
        ttk.Label(search, text="Search policy ID / customer name:").pack(side="left")
        self.policy_search = ttk.Entry(search, width=30)
        self.policy_search.pack(side="left", padx=6)
        ttk.Button(search, text="Search", command=self.refresh_policies).pack(side="left")
        ttk.Button(search, text="Show All", command=lambda: self.refresh_policies("")).pack(side="left", padx=5)
        ttk.Button(search, text="Renew Selected", command=self.renew_selected).pack(side="right")
        self.policy_tree = self.make_tree(
            self.policy_tab,
            ("Policy ID", "Customer", "Type", "Premium", "Start", "End", "Status"),
            ("policy_id", "full_name", "policy_type", "premium", "start_date", "end_date", "status"))
        self.refresh_customer_choices()
        self.refresh_policies()

    def refresh_customer_choices(self):
        if not hasattr(self, "customer_choice"):
            return
        rows = self.db.list_customers()
        self.customer_map = {f"{r[0]} - {r[1]}": r[0] for r in rows}
        self.customer_choice["values"] = list(self.customer_map.keys())
        if self.customer_map and not self.customer_choice.get():
            self.customer_choice.current(0)

    def issue_policy(self):
        selected = self.customer_choice.get()
        if not selected:
            messagebox.showwarning("Select customer", "Register or select a customer first.")
            return

        try:
            customer_id = self.customer_map[selected]
            details = self.db.customer_details(customer_id)
            if not details:
                messagebox.showerror("Customer not found", "The selected customer could not be found.")
                self.refresh_customer_choices()
                return

            age, bmi = details[2], details[7]
            smoker, diabetes, bp = bool(details[8]), bool(details[9]), bool(details[10])
            risk, premium, eligible = calculate_premium(age, bmi, smoker, diabetes, bp)
            if not eligible:
                messagebox.showerror("Not eligible", "This customer is not eligible for a policy.")
                return

            policy_type = self.policy_type.get()
            if not policy_type:
                messagebox.showwarning("Select policy type", "Please select a policy type.")
                return

            policy_id = self.db.issue_policy(customer_id, policy_type, premium, years=1)
            messagebox.showinfo(
                "Policy Issued",
                f"Policy ID: {policy_id}\nRisk: {risk}\nAnnual premium: ₹{premium:,.2f}")
            self.refresh_policies()
        except (KeyError, sqlite3.Error, ValueError) as exc:
            messagebox.showerror("Policy issue failed", str(exc))

    def renew_selected(self):
        selected = self.policy_tree.selection()
        if not selected:
            messagebox.showwarning("Select policy", "Select a policy from the table.")
            return
        policy_id = int(self.policy_tree.item(selected[0], "values")[0])
        try:
            end_date = self.db.renew_policy(policy_id)
            messagebox.showinfo("Renewed", f"Policy {policy_id} renewed until {end_date}.")
            self.refresh_policies()
        except (ValueError, sqlite3.Error) as exc:
            messagebox.showerror("Renewal failed", str(exc))

    def make_tree(self, parent, headings, columns):
        wrapper = ttk.Frame(parent)
        wrapper.pack(fill="both", expand=True, pady=5)
        tree = ttk.Treeview(wrapper, columns=columns, show="headings", height=11)
        for heading, column in zip(headings, columns):
            tree.heading(column, text=heading)
            tree.column(column, width=125, anchor="center")
        scrollbar = ttk.Scrollbar(wrapper, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        return tree

    def refresh_customers(self, search=None):
        if search is None:
            search = self.customer_search.get()
        for item in self.customer_tree.get_children():
            self.customer_tree.delete(item)
        for row in self.db.list_customers(search):
            self.customer_tree.insert("", "end", values=row)
        self.refresh_customer_choices()

    def refresh_policies(self, search=None):
        if search is None:
            search = self.policy_search.get()
        for item in self.policy_tree.get_children():
            self.policy_tree.delete(item)
        for row in self.db.list_policies(search):
            self.policy_tree.insert("", "end", values=row)

    def export_excel(self):
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font, PatternFill
        except ImportError:
            messagebox.showerror(
                "Missing package", "Install openpyxl using: pip install openpyxl")
            return

        path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel workbook", "*.xlsx")],
            initialfile="health_insurance_report.xlsx")
        if not path:
            return

        try:
            workbook = Workbook()
            customers_sheet = workbook.active
            customers_sheet.title = "Customers"
            customers_sheet.append([
                "Customer ID", "Name", "Age", "Gender", "Phone", "Email",
                "Address", "BMI", "Smoker", "Diabetes", "Blood Pressure", "Risk"
            ])
            customer_rows = self.db.conn.execute("""
                SELECT c.customer_id, c.full_name, c.age, c.gender, c.phone,
                       c.email, c.address, h.bmi, h.smoker, h.diabetes,
                       h.blood_pressure, h.risk_level
                FROM Customers c JOIN Health_Profile h ON c.customer_id=h.customer_id
            """).fetchall()
            for row in customer_rows:
                customers_sheet.append(row)

            policies_sheet = workbook.create_sheet("Policies")
            policies_sheet.append([
                "Policy ID", "Customer", "Type", "Premium", "Start Date", "End Date", "Status"
            ])
            for row in self.db.list_policies():
                policies_sheet.append(row)

            renewals_sheet = workbook.create_sheet("Renewals")
            renewals_sheet.append([
                "Renewal ID", "Policy ID", "Renewal Date", "New End Date", "Amount"
            ])
            for row in self.db.conn.execute("""
                SELECT renewal_id, policy_id, renewal_date, new_end_date, amount FROM Renewals
            """).fetchall():
                renewals_sheet.append(row)

            for sheet in workbook.worksheets:
                sheet.freeze_panes = "A2"
                sheet.auto_filter.ref = sheet.dimensions
                for cell in sheet[1]:
                    cell.font = Font(bold=True, color="FFFFFF")
                    cell.fill = PatternFill("solid", fgColor="24476B")
                for column_cells in sheet.columns:
                    max_length = max(len(str(cell.value or "")) for cell in column_cells)
                    sheet.column_dimensions[
                        column_cells[0].column_letter
                    ].width = min(max_length + 3, 35)

            workbook.save(path)
            messagebox.showinfo("Export complete", f"Excel report saved to:\n{path}")
        except (OSError, sqlite3.Error, PermissionError) as exc:
            messagebox.showerror("Export failed", f"Could not save the Excel report:\n{exc}")

if __name__ == "__main__":
    root = tk.Tk()
    app = HealthInsuranceApp(root)
    root.protocol("WM_DELETE_WINDOW", lambda: (app.db.close(), root.destroy()))
    root.mainloop()
