'''Conversation opened. 1 unread message.

Skip to content
Using Gmail with screen readers
1 of 232
python code
Inbox

Ashwin <ashwinkumar5406@gmail.com>
Attachments
4:36 PM (0 minutes ago)
to me


 One attachment
  •  Scanned by Gmail
""" goride.py - GoRide Taxi Booking and Management System Requires:
pip install mysql-connector-python Run: python goride.py """
'''
import tkinter as tk
from tkinter import ttk, messagebox
import mysql.connector
from datetime import datetime
import hashlib
import decimal
import traceback

# ---------- CONFIG: change these to match your MySQL setup ----------
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'mysql123',
    'database': 'project2025'
}
# Admin credentials (simple app-level admin)
ADMIN_USERNAME = 'admin'
ADMIN_PASSWORD_HASH = hashlib.sha256('admin123'.encode('utf-8')).hexdigest()
# -------------------------------------------------------------------

# Fare rules from synopsis
FARE_RATES = {
    'Mini': {'base': 50, 'rate': 10},
    'Sedan': {'base': 50, 'rate': 15},
    'SUV': {'base': 50, 'rate': 20}
}


# ---------- Utilities ----------
def hash_password(plain: str) -> str:
    return hashlib.sha256(plain.encode('utf-8')).hexdigest()


def calculate_fare(cab_type: str, distance_km: float) -> float:
    rules = FARE_RATES.get(cab_type, FARE_RATES['Mini'])
    fare = rules['base'] + (distance_km * rules['rate'])
    # round to 2 decimal places
    return float(decimal.Decimal(fare).quantize(decimal.Decimal('0.01')))


# ---------- Database Manager ----------
class DatabaseManager:
    def __init__(self, config):
        self.config = config
        self.conn = None
        self._connect()
        # ensure tables exist
        self._ensure_tables()

    def _connect(self):
        try:
            self.conn = mysql.connector.connect(**self.config)
        except Exception as e:
            # raise so calling code can handle; messagebox may not be ready at import-time
            raise RuntimeError(f"Could not connect to DB: {e}")

    def execute(self, query, params=None, commit=False):
        """
        Execute a query. Returns a cursor for SELECT/reads (caller should fetch & close).
        For write/commit operations, this will commit and return None.
        """
        cursor = self.conn.cursor(dictionary=True)
        try:
            cursor.execute(query, params or ())
            if commit:
                self.conn.commit()
                cursor.close()
                return None
            return cursor
        except Exception:
            # rollback on error
            try:
                self.conn.rollback()
            except Exception:
                pass
            cursor.close()
            raise

    def _ensure_tables(self):
        """
        Create customers, drivers, bookings tables if they don't exist.
        Uses columns names consistent with the application code.
        """
        # customers table
        cust_sql = """
        CREATE TABLE IF NOT EXISTS customers (
            cust_id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(255) NOT NULL,
            phone VARCHAR(50),
            email VARCHAR(255) UNIQUE,
            password VARCHAR(255),
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        ) ENGINE=InnoDB;
        """
        # drivers table
        drivers_sql = """
        CREATE TABLE IF NOT EXISTS drivers (
            driver_id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(255) NOT NULL,
            phone VARCHAR(50),
            cab_type VARCHAR(50),
            availability VARCHAR(20) DEFAULT 'Available',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        ) ENGINE=InnoDB;
        """
        # bookings table
        bookings_sql = """
        CREATE TABLE IF NOT EXISTS bookings (
            booking_id INT AUTO_INCREMENT PRIMARY KEY,
            cust_id INT,
            driver_id INT,
            pickup_location VARCHAR(255),
            drop_location VARCHAR(255),
            distance_km DOUBLE,
            fare DECIMAL(10,2),
            status VARCHAR(50),
            booking_date DATETIME,
            FOREIGN KEY (cust_id) REFERENCES customers(cust_id) ON DELETE SET NULL,
            FOREIGN KEY (driver_id) REFERENCES drivers(driver_id) ON DELETE SET NULL
        ) ENGINE=InnoDB;
        """
        # execute creation
        try:
            self.execute(cust_sql, commit=True)
            self.execute(drivers_sql, commit=True)
            self.execute(bookings_sql, commit=True)
        except Exception as e:
            # if table creation fails, show traceback for developer
            raise RuntimeError(f"Failed to ensure DB tables: {e}\n{traceback.format_exc()}")

    # Customers
    def create_customer(self, name, phone, email, password_hash):
        q = "INSERT INTO customers (name, phone, email, password) VALUES (%s,%s,%s,%s)"
        self.execute(q, (name, phone, email, password_hash), commit=True)

    def get_customer_by_email(self, email):
        c = self.execute("SELECT * FROM customers WHERE email=%s", (email,))
        row = c.fetchone() if c else None
        if c:
            c.close()
        return row

    def get_customer_by_id(self, cust_id):
        c = self.execute("SELECT * FROM customers WHERE cust_id=%s", (cust_id,))
        row = c.fetchone() if c else None
        if c:
            c.close()
        return row

   # Drivers
    def create_driver(self, name, phone, cab_type):
        q = "INSERT INTO drivers (name, phone_number, cab_type, availability) VALUES (%s,%s,%s,%s)"
        self.execute(q, (name, phone, cab_type, 'Available'), commit=True)

    def update_driver(self, driver_id, name, phone, cab_type, availability):
        q = """UPDATE drivers SET name=%s, phone=%s, cab_type=%s, availability=%s
               WHERE driver_id=%s"""
        self.execute(q, (name, phone, cab_type, availability, driver_id), commit=True)

    def list_drivers(self):
        c = self.execute("SELECT * FROM drivers")
        rows = c.fetchall() if c else []
        if c:
            c.close()
        return rows

    def get_available_drivers_by_type(self, cab_type):
        c = self.execute("SELECT * FROM drivers WHERE cab_type=%s AND availability='Available'", (cab_type,))
        rows = c.fetchall() if c else []
        if c:
            c.close()
        return rows

    def set_driver_availability(self, driver_id, availability):
        self.execute("UPDATE drivers SET availability=%s WHERE driver_id=%s", (availability, driver_id), commit=True)

    # Bookings
    def create_booking(self, cust_id, driver_id, pickup, drop_loc, distance_km, fare, status):
        q = """INSERT INTO bookings
               (cust_id, driver_id, pickup_location, drop_location, distance_km, fare, status, booking_date)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s)"""
        dt = datetime.now()
        self.execute(q, (cust_id, driver_id, pickup, drop_loc, distance_km, fare, status, dt), commit=True)

    def list_bookings_for_customer(self, cust_id):
        q = "SELECT b.*, d.name as driver_name, d.cab_type FROM bookings b LEFT JOIN drivers d ON b.driver_id = d.driver_id WHERE b.cust_id=%s ORDER BY booking_date DESC"
        c = self.execute(q, (cust_id,))
        rows = c.fetchall() if c else []
        if c:
            c.close()
        return rows

    def list_all_bookings(self):
        q = """SELECT b.*, c.name as customer_name, d.name as driver_name, d.cab_type
               FROM bookings b
               LEFT JOIN customers c ON b.cust_id = c.cust_id
               LEFT JOIN drivers d ON b.driver_id = d.driver_id
               ORDER BY b.booking_date DESC"""
        c = self.execute(q)
        rows = c.fetchall() if c else []
        if c:
            c.close()
        return rows

    def list_bookings_for_driver(self, driver_id):
        c = self.execute("SELECT * FROM bookings WHERE driver_id=%s ORDER BY booking_date DESC", (driver_id,))
        rows = c.fetchall() if c else []
        if c:
            c.close()
        return rows

    def update_booking_status(self, booking_id, status):
        self.execute("UPDATE bookings SET status=%s WHERE booking_id=%s", (status, booking_id), commit=True)

    def assign_driver_to_booking(self, booking_id, driver_id):
        self.execute("UPDATE bookings SET driver_id=%s WHERE booking_id=%s", (driver_id, booking_id), commit=True)

    def daily_report(self, date_str):
        # date_str in 'YYYY-MM-DD'
        q = """SELECT COUNT(*) as total_rides, SUM(fare) as total_earnings
               FROM bookings
               WHERE DATE(booking_date) = %s AND status='Completed'"""
        c = self.execute(q, (date_str,))
        row = c.fetchone() if c else {'total_rides': 0, 'total_earnings': 0.0}
        if c:
            c.close()
        return row

    def close(self):
        if self.conn:
            try:
                self.conn.close()
            except Exception:
                pass


# ---------- GUI App ----------
class GoRideApp:
    def __init__(self, root, dbm: DatabaseManager):
        self.root = root
        self.db = dbm
        self.root.title("GoRide Taxi Booking System")
        self.root.geometry("900x650")
        self.current_customer = None  # row dict when logged in as customer
        self.current_driver = None  # row dict when logged in as driver

        self.create_home_screen()

    def clear_frame(self):
        for widget in self.root.winfo_children():
            widget.destroy()

    # ---------------- Home / Navigation ----------------
    def create_home_screen(self):
        self.clear_frame()
        frame = tk.Frame(self.root, padx=20, pady=20)
        frame.pack(expand=True)

        title = tk.Label(frame, text="GoRide Taxi Booking System", font=("Helvetica", 22, "bold"))
        title.pack(pady=10)

        btn_frame = tk.Frame(frame)
        btn_frame.pack(pady=20)

        tk.Button(btn_frame, text="Customer Login", width=20, command=self.customer_login_screen).grid(row=0, column=0, padx=10, pady=10)
        tk.Button(btn_frame, text="Customer Register", width=20, command=self.customer_register_screen).grid(row=0, column=1, padx=10, pady=10)
        tk.Button(btn_frame, text="Driver Login", width=20, command=self.driver_login_screen).grid(row=1, column=0, padx=10, pady=10)
        tk.Button(btn_frame, text="Driver Register", width=20, command=self.driver_register_screen).grid(row=1, column=1, padx=10, pady=10)
        tk.Button(btn_frame, text="Admin Login", width=20, command=self.admin_login_screen).grid(row=2, column=0, padx=10, pady=10)
        tk.Button(btn_frame, text="Exit", width=20, command=self.root.quit).grid(row=2, column=1, padx=10, pady=10)

    # ---------------- Customer: Register & Login ----------------
    def customer_register_screen(self):
        self.clear_frame()
        frame = tk.Frame(self.root, padx=10, pady=10)
        frame.pack()

        tk.Label(frame, text="Customer Registration", font=("Helvetica", 16, "bold")).pack(pady=10)

        form = {}
        for label in ("Name", "Phone", "Email", "Password"):
            row = tk.Frame(frame)
            row.pack(fill='x', pady=5)
            tk.Label(row, text=label, width=15, anchor='w').pack(side='left')
            ent = tk.Entry(row)
            ent.pack(side='right', expand=True, fill='x')
            form[label.lower()] = ent

        def do_register():
            name = form['name'].get().strip()
            phone = form['phone'].get().strip()
            email = form['email'].get().strip()
            pwd = form['password'].get().strip()
            if not (name and phone and email and pwd):
                messagebox.showwarning("Input Error", "All fields required.")
                return
            # check if exists
            try:
                if self.db.get_customer_by_email(email):
                    messagebox.showerror("Registration Error", "Email already registered.")
                    return
                phash = hash_password(pwd)
                self.db.create_customer(name, phone, email, phash)
                messagebox.showinfo("Success", "Registration successful. Please login.")
                self.customer_login_screen()
            except Exception as e:
                messagebox.showerror("DB Error", str(e))

        tk.Button(frame, text="Register", command=do_register).pack(pady=10)
        tk.Button(frame, text="Back", command=self.create_home_screen).pack()

    def customer_login_screen(self):
        self.clear_frame()
        frame = tk.Frame(self.root, padx=10, pady=10)
        frame.pack()

        tk.Label(frame, text="Customer Login", font=("Helvetica", 16, "bold")).pack(pady=10)
        email_var = tk.StringVar()
        pwd_var = tk.StringVar()

        tk.Label(frame, text="Email").pack()
        tk.Entry(frame, textvariable=email_var).pack()
        tk.Label(frame, text="Password").pack()
        tk.Entry(frame, show="*", textvariable=pwd_var).pack()

        def do_login():
            email = email_var.get().strip()
            pwd = pwd_var.get().strip()
            if not (email and pwd):
                messagebox.showwarning("Input Error", "Enter email & password.")
                return
            try:
                user = self.db.get_customer_by_email(email)
            except Exception as e:
                messagebox.showerror("DB Error", str(e))
                return
            if not user:
                messagebox.showerror("Login Failed", "No user found.")
                return
            if user['password'] != hash_password(pwd):
                messagebox.showerror("Login Failed", "Incorrect password.")
                return
            self.current_customer = user
            self.customer_dashboard()

        tk.Button(frame, text="Login", command=do_login).pack(pady=8)
        tk.Button(frame, text="Back", command=self.create_home_screen).pack()

    # ---------------- Driver: Register & Login ----------------
    def driver_register_screen(self):
        self.clear_frame()
        frame = tk.Frame(self.root, padx=10, pady=10)
        frame.pack()
        tk.Label(frame, text="Driver Registration", font=("Helvetica", 16, "bold")).pack(pady=10)

        name_var = tk.StringVar()
        phone_var = tk.StringVar()
        cab_var = tk.StringVar(value='Mini')
        tk.Label(frame, text="Name").pack()
        tk.Entry(frame, textvariable=name_var).pack()
        tk.Label(frame, text="Phone").pack()
        tk.Entry(frame, textvariable=phone_var).pack()
        tk.Label(frame, text="Cab Type").pack()
        ttk.Combobox(frame, values=list(FARE_RATES.keys()), textvariable=cab_var, state='readonly').pack()

        def do_register():
            name = name_var.get().strip()
            phone = phone_var.get().strip()
            cab = cab_var.get().strip()
            if not (name and phone and cab):
                messagebox.showwarning("Input Error", "All fields required.")
                return
            try:
                self.db.create_driver(name, phone, cab)
                messagebox.showinfo("Success", "Driver added. Please login.")
                self.driver_login_screen()
            except Exception as e:
                messagebox.showerror("DB Error", str(e))

        tk.Button(frame, text="Register", command=do_register).pack(pady=10)
        tk.Button(frame, text="Back", command=self.create_home_screen).pack()

    def driver_login_screen(self):
        self.clear_frame()
        frame = tk.Frame(self.root, padx=10, pady=10)
        frame.pack()
        tk.Label(frame, text="Driver Login (use phone number)", font=("Helvetica", 14)).pack(pady=10)
        phone_var = tk.StringVar()
        tk.Entry(frame, textvariable=phone_var).pack()

        def do_login():
            phone = phone_var.get().strip()
            if not phone:
                messagebox.showwarning("Input Error", "Enter phone number.")
                return
            try:
                rows = self.db.list_drivers()
            except Exception as e:
                messagebox.showerror("DB Error", str(e))
                return
            found = None
            for d in rows:
                if d and d.get('phone') == phone:
                    found = d
                    break
            if not found:
                messagebox.showerror("Login Failed", "Driver not found. Please register.")
                return
            self.current_driver = found
            self.driver_dashboard()

        tk.Button(frame, text="Login", command=do_login).pack(pady=8)
        tk.Button(frame, text="Back", command=self.create_home_screen).pack()

    # ---------------- Admin Login ----------------
    def admin_login_screen(self):
        self.clear_frame()
        frame = tk.Frame(self.root, padx=10, pady=10)
        frame.pack()
        tk.Label(frame, text="Admin Login", font=("Helvetica", 16, "bold")).pack(pady=10)
        uname_var = tk.StringVar()
        pwd_var = tk.StringVar()
        tk.Label(frame, text="Username").pack()
        tk.Entry(frame, textvariable=uname_var).pack()
        tk.Label(frame, text="Password").pack()
        tk.Entry(frame, textvariable=pwd_var, show='*').pack()

        def do_login():
            u = uname_var.get().strip()
            p = pwd_var.get().strip()
            if not (u and p):
                messagebox.showwarning("Input Error", "Enter username & password.")
                return
            if u == ADMIN_USERNAME and hash_password(p) == ADMIN_PASSWORD_HASH:
                self.admin_dashboard()
            else:
                messagebox.showerror("Login Failed", "Invalid admin credentials.")

        tk.Button(frame, text="Login", command=do_login).pack(pady=8)
        tk.Button(frame, text="Back", command=self.create_home_screen).pack()

    # ---------------- Customer Dashboard ----------------
    def customer_dashboard(self):
        if not self.current_customer:
            self.create_home_screen()
            return
        self.clear_frame()
        frame = tk.Frame(self.root, padx=10, pady=10)
        frame.pack(fill='both', expand=True)

        header = tk.Frame(frame)
        header.pack(fill='x')
        tk.Label(header, text=f"Welcome, {self.current_customer.get('name')}", font=("Helvetica", 14)).pack(side='left')
        tk.Button(header, text="Logout", command=self.logout_to_home).pack(side='right')

        # Buttons
        btns = tk.Frame(frame)
        btns.pack(pady=10)
        tk.Button(btns, text="Book a Ride", width=20, command=self.book_ride_screen).grid(row=0, column=0, padx=5)
        tk.Button(btns, text="View Trip History", width=20, command=self.customer_history_screen).grid(row=0, column=1, padx=5)

    def logout_to_home(self):
        self.current_customer = None
        self.current_driver = None
        self.create_home_screen()

    def book_ride_screen(self):
        if not self.current_customer:
            messagebox.showwarning("Not logged in", "Please login first.")
            self.create_home_screen()
            return
        self.clear_frame()
        frame = tk.Frame(self.root, padx=10, pady=10)
        frame.pack(fill='both', expand=True)

        tk.Label(frame, text="Book a Ride", font=("Helvetica", 16, "bold")).pack(pady=8)
        pickup_var = tk.StringVar()
        drop_var = tk.StringVar()
        distance_var = tk.StringVar()
        cab_var = tk.StringVar(value='Mini')
        fare_var = tk.StringVar(value='0.00')

        form = tk.Frame(frame)
        form.pack()

        tk.Label(form, text="Pickup Location").grid(row=0, column=0, sticky='w')
        tk.Entry(form, textvariable=pickup_var, width=40).grid(row=0, column=1)
        tk.Label(form, text="Drop Location").grid(row=1, column=0, sticky='w')
        tk.Entry(form, textvariable=drop_var, width=40).grid(row=1, column=1)
        tk.Label(form, text="Distance (km)").grid(row=2, column=0, sticky='w')
        tk.Entry(form, textvariable=distance_var, width=20).grid(row=2, column=1, sticky='w')
        tk.Label(form, text="Cab Type").grid(row=3, column=0, sticky='w')
        ttk.Combobox(form, values=list(FARE_RATES.keys()), textvariable=cab_var, state='readonly').grid(row=3, column=1, sticky='w')

        tk.Label(form, text="Fare Estimate (₹)").grid(row=4, column=0, sticky='w')
        tk.Label(form, textvariable=fare_var).grid(row=4, column=1, sticky='w')

        def compute_fare():
            try:
                d = float(distance_var.get())
                if d < 0:
                    raise ValueError
            except Exception:
                messagebox.showwarning("Input Error", "Enter a valid distance.")
                return
            fare_val = calculate_fare(cab_var.get(), d)
            fare_var.set(f"{fare_val:.2f}")

            # show available drivers
            try:
                available = self.db.get_available_drivers_by_type(cab_var.get())
            except Exception as e:
                messagebox.showerror("DB Error", str(e))
                return
            if not available:
                messagebox.showwarning("No Drivers", "No available drivers of selected type. Admin will assign later.")
            else:
                opts = "\n".join([f"{dr['driver_id']}: {dr['name']} ({dr['phone']})" for dr in available])
                messagebox.showinfo("Available Drivers", f"Available:\n{opts}")

        def confirm_booking():
            pickup = pickup_var.get().strip()
            drop_l = drop_var.get().strip()
            try:
                distance = float(distance_var.get())
                if distance <= 0:
                    raise ValueError
            except Exception:
                messagebox.showwarning("Input Error", "Distance must be a positive number.")
                return
            cab = cab_var.get()
            fare = calculate_fare(cab, distance)
            # attempt auto-assign first available driver
            try:
                avail = self.db.get_available_drivers_by_type(cab)
            except Exception as e:
                messagebox.showerror("DB Error", str(e))
                return
            assigned_driver_id = avail[0]['driver_id'] if avail else None
            status = 'Accepted' if assigned_driver_id else 'Pending'
            try:
                self.db.create_booking(self.current_customer['cust_id'], assigned_driver_id, pickup, drop_l, distance, fare, status)
                if assigned_driver_id:
                    # set driver to busy
                    self.db.set_driver_availability(assigned_driver_id, 'Not Available')
                messagebox.showinfo("Booked", f"Booking saved. Fare ₹{fare:.2f}. Status: {status}")
                self.customer_dashboard()
            except Exception as e:
                messagebox.showerror("DB Error", str(e))

        tk.Button(frame, text="Calculate Fare", command=compute_fare).pack(pady=6)
        tk.Button(frame, text="Confirm Booking", command=confirm_booking).pack(pady=6)
        tk.Button(frame, text="Back", command=self.customer_dashboard).pack(pady=6)

    def customer_history_screen(self):
        if not self.current_customer:
            messagebox.showwarning("Not logged in", "Please login first.")
            self.create_home_screen()
            return
        self.clear_frame()
        frame = tk.Frame(self.root, padx=10, pady=10)
        frame.pack(fill='both', expand=True)
        tk.Label(frame, text="Your Trip History", font=("Helvetica", 14)).pack(pady=8)
        cols = ("booking_id", "pickup_location", "drop_location", "distance_km", "fare", "status", "booking_date", "driver_name", "cab_type")
        tree = ttk.Treeview(frame, columns=cols, show='headings')
        for c in cols:
            tree.heading(c, text=c.replace('_', ' ').title())
            tree.column(c, anchor='center')
        tree.pack(fill='both', expand=True)

        try:
            rows = self.db.list_bookings_for_customer(self.current_customer['cust_id'])
        except Exception as e:
            messagebox.showerror("DB Error", str(e))
            rows = []

        for r in rows:
            tree.insert('', 'end', values=(
                r.get('booking_id'), r.get('pickup_location'), r.get('drop_location'),
                r.get('distance_km'), r.get('fare'), r.get('status'), r.get('booking_date'), r.get('driver_name'), r.get('cab_type')
            ))

        tk.Button(frame, text="Back", command=self.customer_dashboard).pack(pady=6)

    # ---------------- Driver Dashboard ----------------
    def driver_dashboard(self):
        if not self.current_driver:
            self.create_home_screen()
            return
        self.clear_frame()
        frame = tk.Frame(self.root, padx=10, pady=10)
        frame.pack(fill='both', expand=True)

        tk.Label(frame, text=f"Driver: {self.current_driver.get('name')} ({self.current_driver.get('cab_type')})", font=("Helvetica", 14)).pack(pady=6)
        tk.Button(frame, text="Logout", command=self.logout_to_home).pack(anchor='ne')

        btn_frame = tk.Frame(frame)
        btn_frame.pack(pady=8)
        tk.Button(btn_frame, text="View Assigned Bookings", command=self.driver_bookings_screen).grid(row=0, column=0, padx=6)
        tk.Button(btn_frame, text="Set Availability", command=self.driver_set_availability).grid(row=0, column=1, padx=6)

    def driver_bookings_screen(self):
        if not self.current_driver:
            self.create_home_screen()
            return
        self.clear_frame()
        frame = tk.Frame(self.root, padx=10, pady=10)
        frame.pack(fill='both', expand=True)
        tk.Label(frame, text="Assigned Bookings", font=("Helvetica", 14)).pack(pady=8)
        cols = ("booking_id", "cust_id", "pickup_location", "drop_location", "distance_km", "fare", "status", "booking_date")
        tree = ttk.Treeview(frame, columns=cols, show='headings')
        for c in cols:
            tree.heading(c, text=c.replace('_', ' ').title())
            tree.column(c, anchor='center')
        tree.pack(fill='both', expand=True)

        try:
            rows = self.db.list_bookings_for_driver(self.current_driver['driver_id'])
        except Exception as e:
            messagebox.showerror("DB Error", str(e))
            rows = []

        for r in rows:
            tree.insert('', 'end', values=(
                r.get('booking_id'), r.get('cust_id'), r.get('pickup_location'), r.get('drop_location'), r.get('distance_km'), r.get('fare'), r.get('status'), r.get('booking_date')
            ))

        def mark_completed():
            sel = tree.focus()
            if not sel:
                messagebox.showwarning("Select", "Select a booking to update.")
                return
            data = tree.item(sel)['values']
            booking_id = data[0]
            try:
                self.db.update_booking_status(booking_id, 'Completed')
                # set driver available
                self.db.set_driver_availability(self.current_driver['driver_id'], 'Available')
                messagebox.showinfo("Updated", "Booking marked as Completed.")
                self.driver_bookings_screen()
            except Exception as e:
                messagebox.showerror("DB Error", str(e))

        def mark_accepted():
            sel = tree.focus()
            if not sel:
                messagebox.showwarning("Select", "Select a booking to accept.")
                return
            data = tree.item(sel)['values']
            booking_id = data[0]
            try:
                self.db.update_booking_status(booking_id, 'Accepted')
                self.db.set_driver_availability(self.current_driver['driver_id'], 'Not Available')
                messagebox.showinfo("Updated", "Booking marked as Accepted.")
                self.driver_bookings_screen()
            except Exception as e:
                messagebox.showerror("DB Error", str(e))

        btn_frame = tk.Frame(frame)
        btn_frame.pack(pady=6)
        tk.Button(btn_frame, text="Mark Accepted", command=mark_accepted).grid(row=0, column=0, padx=6)
        tk.Button(btn_frame, text="Mark Completed", command=mark_completed).grid(row=0, column=1, padx=6)
        tk.Button(frame, text="Back", command=self.driver_dashboard).pack(pady=6)

    def driver_set_availability(self):
        if not self.current_driver:
            self.create_home_screen()
            return
        self.clear_frame()
        frame = tk.Frame(self.root, padx=10, pady=10)
        frame.pack()
        tk.Label(frame, text="Set Availability", font=("Helvetica", 14)).pack(pady=8)
        avail_var = tk.StringVar(value=self.current_driver.get('availability', 'Available'))
        ttk.Combobox(frame, values=['Available', 'Not Available'], textvariable=avail_var, state='readonly').pack(pady=6)

        def save():
            new = avail_var.get()
            try:
                self.db.set_driver_availability(self.current_driver['driver_id'], new)
                # refresh driver info
                all_drivers = self.db.list_drivers()
                for d in all_drivers:
                    if d['driver_id'] == self.current_driver['driver_id']:
                        self.current_driver = d
                        break
                messagebox.showinfo("Saved", "Availability updated.")
                self.driver_dashboard()
            except Exception as e:
                messagebox.showerror("DB Error", str(e))

        tk.Button(frame, text="Save", command=save).pack(pady=6)
        tk.Button(frame, text="Back", command=self.driver_dashboard).pack(pady=6)

    # ---------------- Admin Dashboard ----------------
    def admin_dashboard(self):
        self.clear_frame()
        frame = tk.Frame(self.root, padx=10, pady=10)
        frame.pack(fill='both', expand=True)
        tk.Label(frame, text="Admin Dashboard", font=("Helvetica", 16, "bold")).pack(pady=8)
        tk.Button(frame, text="Logout", command=self.logout_to_home).pack(anchor='ne')

        btn_frame = tk.Frame(frame)
        btn_frame.pack(pady=10)
        tk.Button(btn_frame, text="Manage Drivers", width=20, command=self.admin_manage_drivers).grid(row=0, column=0, padx=8)
        tk.Button(btn_frame, text="View All Bookings", width=20, command=self.admin_view_bookings).grid(row=0, column=1, padx=8)
        tk.Button(btn_frame, text="Assign Driver to Pending Booking", width=25, command=self.admin_assign_driver_screen).grid(row=1, column=0, padx=8, pady=6)
        tk.Button(btn_frame, text="Daily Report", width=20, command=self.admin_daily_report_screen).grid(row=1, column=1, padx=8, pady=6)

    def admin_manage_drivers(self):
        self.clear_frame()
        frame = tk.Frame(self.root, padx=10, pady=10)
        frame.pack(fill='both', expand=True)
        tk.Label(frame, text="Drivers", font=("Helvetica", 14)).pack(pady=8)

        cols = ("driver_id", "name", "phone", "cab_type", "availability")
        tree = ttk.Treeview(frame, columns=cols, show='headings')
        for c in cols:
            tree.heading(c, text=c.title())
            tree.column(c, anchor='center')
        tree.pack(fill='both', expand=True)

        try:
            drivers = self.db.list_drivers()
        except Exception as e:
            messagebox.showerror("DB Error", str(e))
            drivers = []
        for d in drivers:
            tree.insert('', 'end', values=(d.get('driver_id'), d.get('name'), d.get('phone'), d.get('cab_type'), d.get('availability')))

        def add_driver():
            self.admin_add_driver_screen()

        def edit_driver():
            sel = tree.focus()
            if not sel:
                messagebox.showwarning("Select", "Select a driver to edit.")
                return
            vals = tree.item(sel)['values']
            driver_id = vals[0]
            self.admin_edit_driver_screen(driver_id)

        tk.Button(frame, text="Add Driver", command=add_driver).pack(side='left', padx=6, pady=6)
        tk.Button(frame, text="Edit Selected Driver", command=edit_driver).pack(side='left', padx=6)
        tk.Button(frame, text="Back", command=self.admin_dashboard).pack(side='right', padx=6)

    def admin_add_driver_screen(self):
        self.clear_frame()
        frame = tk.Frame(self.root, padx=10, pady=10)
        frame.pack()
        tk.Label(frame, text="Add Driver", font=("Helvetica", 14)).pack(pady=8)
        name_var = tk.StringVar()
        phone_var = tk.StringVar()
        cab_var = tk.StringVar(value='Mini')
        tk.Label(frame, text="Name").pack(); tk.Entry(frame, textvariable=name_var).pack()
        tk.Label(frame, text="Phone").pack(); tk.Entry(frame, textvariable=phone_var).pack()
        tk.Label(frame, text="Cab Type").pack(); ttk.Combobox(frame, values=list(FARE_RATES.keys()), textvariable=cab_var, state='readonly').pack()

        def save():
            try:
                self.db.create_driver(name_var.get().strip(), phone_var.get().strip(), cab_var.get().strip())
                messagebox.showinfo("Saved", "Driver added.")
                self.admin_manage_drivers()
            except Exception as e:
                messagebox.showerror("DB Error", str(e))

        tk.Button(frame, text="Save", command=save).pack(pady=6)
        tk.Button(frame, text="Back", command=self.admin_manage_drivers).pack()

    def admin_edit_driver_screen(self, driver_id):
        driver = None
        try:
            all_drivers = self.db.list_drivers()
        except Exception as e:
            messagebox.showerror("DB Error", str(e))
            all_drivers = []
        for d in all_drivers:
            if d and d.get('driver_id') == driver_id:
                driver = d
                break
        if not driver:
            messagebox.showerror("Error", "Driver not found.")
            return
        self.clear_frame()
        frame = tk.Frame(self.root, padx=10, pady=10)
        frame.pack()
        tk.Label(frame, text="Edit Driver", font=("Helvetica", 14)).pack(pady=8)
        name_var = tk.StringVar(value=driver.get('name'))
        phone_var = tk.StringVar(value=driver.get('phone'))
        cab_var = tk.StringVar(value=driver.get('cab_type'))
        avail_var = tk.StringVar(value=driver.get('availability', 'Available'))
        tk.Label(frame, text="Name").pack(); tk.Entry(frame, textvariable=name_var).pack()
        tk.Label(frame, text="Phone").pack(); tk.Entry(frame, textvariable=phone_var).pack()
        tk.Label(frame, text="Cab Type").pack(); ttk.Combobox(frame, values=list(FARE_RATES.keys()), textvariable=cab_var, state='readonly').pack()
        tk.Label(frame, text="Availability").pack(); ttk.Combobox(frame, values=['Available','Not Available'], textvariable=avail_var, state='readonly').pack()

        def save():
            try:
                self.db.update_driver(driver_id, name_var.get().strip(), phone_var.get().strip(), cab_var.get().strip(), avail_var.get().strip())
                messagebox.showinfo("Saved", "Driver updated.")
                self.admin_manage_drivers()
            except Exception as e:
                messagebox.showerror("DB Error", str(e))

        tk.Button(frame, text="Save", command=save).pack(pady=6)
        tk.Button(frame, text="Back", command=self.admin_manage_drivers).pack()

    def admin_view_bookings(self):
        self.clear_frame()
        frame = tk.Frame(self.root, padx=10, pady=10)
        frame.pack(fill='both', expand=True)
        tk.Label(frame, text="All Bookings", font=("Helvetica", 14)).pack(pady=8)
        cols = ("booking_id", "customer_name", "pickup_location", "drop_location", "distance_km", "cab_type", "driver_name", "fare", "status", "booking_date")
        tree = ttk.Treeview(frame, columns=cols, show='headings')
        for c in cols:
            tree.heading(c, text=c.replace('_', ' ').title())
            tree.column(c, anchor='center')
        tree.pack(fill='both', expand=True)

        try:
            rows = self.db.list_all_bookings()
        except Exception as e:
            messagebox.showerror("DB Error", str(e))
            rows = []

        for r in rows:
            tree.insert('', 'end', values=(
                r.get('booking_id'), r.get('customer_name'), r.get('pickup_location'), r.get('drop_location'), r.get('distance_km'),
                r.get('cab_type'), r.get('driver_name'), r.get('fare'), r.get('status'), r.get('booking_date')
            ))

        tk.Button(frame, text="Back", command=self.admin_dashboard).pack(pady=6)

    def admin_assign_driver_screen(self):
        self.clear_frame()
        frame = tk.Frame(self.root, padx=10, pady=10)
        frame.pack(fill='both', expand=True)
        tk.Label(frame, text="Assign Driver to Pending Booking", font=("Helvetica", 14)).pack(pady=8)

        # list pending bookings (Pending only)
        try:
            pending = [b for b in self.db.list_all_bookings() if b.get('status') in ('Pending', 'Accepted')]
        except Exception as e:
            messagebox.showerror("DB Error", str(e))
            pending = []

        cols = ("booking_id", "customer_name", "pickup_location", "drop_location", "cab_type", "status")
        tree = ttk.Treeview(frame, columns=cols, show='headings', height=7)
        for c in cols:
            tree.heading(c, text=c.title())
            tree.column(c, anchor='center')
        tree.pack(fill='x')
        for b in pending:
            tree.insert('', 'end', values=(b.get('booking_id'), b.get('customer_name'), b.get('pickup_location'), b.get('drop_location'), b.get('cab_type'), b.get('status')))

        tk.Label(frame, text="Available drivers for selected booking's cab type will be shown").pack(pady=4)

        driver_tree = ttk.Treeview(frame, columns=("driver_id", "name", "phone", "cab_type"), show='headings', height=6)
        for c in ("driver_id", "name", "phone", "cab_type"):
            driver_tree.heading(c, text=c.title())
            driver_tree.column(c, anchor='center')
        driver_tree.pack(fill='x')

        def load_drivers_for_booking(event=None):
            driver_tree.delete(*driver_tree.get_children())
            sel = tree.focus()
            if not sel:
                return
            booking = tree.item(sel)['values']
            cab_type = booking[4]
            if not cab_type:
                messagebox.showwarning("No cab type", "This booking has no cab type set.")
                return
            try:
                avail = self.db.get_available_drivers_by_type(cab_type)
            except Exception as e:
                messagebox.showerror("DB Error", str(e))
                return
            for d in avail:
                driver_tree.insert('', 'end', values=(d.get('driver_id'), d.get('name'), d.get('phone'), d.get('cab_type')))

        def assign_selected():
            bsel = tree.focus()
            dsel = driver_tree.focus()
            if not bsel or not dsel:
                messagebox.showwarning("Select", "Select booking and driver.")
                return
            booking = tree.item(bsel)['values']
            drv = driver_tree.item(dsel)['values']
            booking_id = booking[0]
            driver_id = drv[0]
            try:
                self.db.assign_driver_to_booking(booking_id, driver_id)
                self.db.set_driver_availability(driver_id, 'Not Available')
                self.db.update_booking_status(booking_id, 'Accepted')
                messagebox.showinfo("Assigned", f"Driver {driver_id} assigned to booking {booking_id}.")
                self.admin_assign_driver_screen()
            except Exception as e:
                messagebox.showerror("DB Error", str(e))

        tree.bind('<<TreeviewSelect>>', load_drivers_for_booking)
        tk.Button(frame, text="Assign Selected Driver", command=assign_selected).pack(pady=6)
        tk.Button(frame, text="Back", command=self.admin_dashboard).pack(pady=4)

    def admin_daily_report_screen(self):
        self.clear_frame()
        frame = tk.Frame(self.root, padx=10, pady=10)
        frame.pack()
        tk.Label(frame, text="Daily Report (Completed rides)", font=("Helvetica", 14)).pack(pady=8)
        date_var = tk.StringVar(value=datetime.now().strftime('%Y-%m-%d'))
        tk.Label(frame, text="Date (YYYY-MM-DD)").pack(); tk.Entry(frame, textvariable=date_var).pack()

        result_var = tk.StringVar(value="")

        def generate():
            date_str = date_var.get().strip()
            try:
                # rudimentary validation
                datetime.strptime(date_str, '%Y-%m-%d')
            except Exception:
                messagebox.showwarning("Input Error", "Enter date as YYYY-MM-DD")
                return
            try:
                r = self.db.daily_report(date_str)
            except Exception as e:
                messagebox.showerror("DB Error", str(e))
                return
            total_rides = r.get('total_rides') or 0
            total_earnings = float(r.get('total_earnings') or 0.0)
            result_var.set(f"Date: {date_str}  |  Completed Rides: {total_rides}  |  Total Earnings: ₹{total_earnings:.2f}")

        tk.Button(frame, text="Generate", command=generate).pack(pady=6)
        tk.Label(frame, textvariable=result_var, font=("Helvetica", 12)).pack(pady=8)
        tk.Button(frame, text="Back", command=self.admin_dashboard).pack(pady=6)


# ---------- Run App ----------
def main():
    try:
        dbm = DatabaseManager(DB_CONFIG)
    except Exception as e:
        print("Failed to start due to DB connection error:", e)
        # Show a GUI error so user knows
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("Startup Error", f"Failed to connect to DB:\n{e}")
        return

    root = tk.Tk()
    app = GoRideApp(root, dbm)
    root.mainloop()
    dbm.close()


if __name__ == '__main__':
    main()
'''board project.py
Displaying board project.py. 
'''