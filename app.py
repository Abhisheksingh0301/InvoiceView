from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3
from pathlib import Path
from datetime import datetime, timedelta

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "gst_invoices.db"

app = Flask(__name__)
app.secret_key = "dev-secret-key"  # required for flash messages


@app.template_filter('format_datetime')
def format_datetime(datetime_str):
    """Format datetime string to 'dd-mmm-yyyy hh:mm:ss tt' format."""
    if not datetime_str:
        return datetime_str
    
    try:
        # Try parsing different datetime formats
        formats = [
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%dT%H:%M:%S.%f",
            "%Y-%m-%dT%H:%M:%S",
        ]
        
        dt = None
        for fmt in formats:
            try:
                dt = datetime.strptime(str(datetime_str), fmt)
                break
            except ValueError:
                continue
        
        if dt:
            return dt.strftime("%d-%b-%Y %I:%M:%S %p")
        else:
            return datetime_str
    except (ValueError, TypeError, AttributeError):
        return datetime_str

IST_OFFSET = timedelta(hours=5, minutes=30)

def now_ist_iso() -> str:
    """Return current time in IST as a simple string suitable for invoices."""
    return (datetime.utcnow() + IST_OFFSET).strftime("%Y-%m-%d %H:%M:%S")


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db_connection()
    cur = conn.cursor()

    # Basic schema: suppliers, customers, invoices, invoice_items
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS suppliers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            gstin TEXT,
            address TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            gstin TEXT,
            address TEXT,
            mobile TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS invoices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            supplier_id INTEGER NOT NULL,
            customer_id INTEGER NOT NULL,
            subtotal REAL NOT NULL,
            gst REAL NOT NULL,
            total REAL NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (supplier_id) REFERENCES suppliers (id),
            FOREIGN KEY (customer_id) REFERENCES customers (id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS invoice_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invoice_id INTEGER NOT NULL,
            description TEXT NOT NULL,
            hsn TEXT,
            qty INTEGER NOT NULL,
            rate REAL NOT NULL,
            amount REAL NOT NULL,
            cost_price REAL NOT NULL DEFAULT 0,
            mrp REAL NOT NULL DEFAULT 0,
            discount REAL NOT NULL DEFAULT 0,
            type TEXT NOT NULL CHECK (type IN ('sale', 'purchase')),
            FOREIGN KEY (invoice_id) REFERENCES invoices (id)
        )
        """
    )

    # Inventory Master table to store item definitions
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS inventory_master (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            hsn TEXT,
            unit TEXT DEFAULT 'pc'
        )
        """
    )

    # Inventory table to track stock on hand and pricing from purchases
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS inventory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            master_id INTEGER NOT NULL,
            qty INTEGER NOT NULL DEFAULT 0,
            cost_price REAL NOT NULL DEFAULT 0,
            mrp REAL NOT NULL DEFAULT 0,
            discount REAL NOT NULL DEFAULT 0,
            FOREIGN KEY (master_id) REFERENCES inventory_master (id),
            UNIQUE(master_id)
        )
        """
    )

    # Migration: If inventory table exists but doesn't have master_id column, add it
    # (This handles upgrading from old schema to new master_id schema)
    try:
        cur.execute("PRAGMA table_info(inventory)")
        columns = [row[1] for row in cur.fetchall()]
        if 'master_id' not in columns:
            # Old schema exists, need to migrate
            # For now, drop and recreate (data loss if any old data exists)
            cur.execute("DROP TABLE IF EXISTS inventory")
            cur.execute(
                """
                CREATE TABLE inventory (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    master_id INTEGER NOT NULL,
                    qty INTEGER NOT NULL DEFAULT 0,
                    cost_price REAL NOT NULL DEFAULT 0,
                    mrp REAL NOT NULL DEFAULT 0,
                    discount REAL NOT NULL DEFAULT 0,
                    FOREIGN KEY (master_id) REFERENCES inventory_master (id),
                    UNIQUE(master_id)
                )
                """
            )
    except Exception:
        pass

    # Migration: If customers table exists but doesn't have mobile column, add it
    try:
        cur.execute("PRAGMA table_info(customers)")
        columns = [row[1] for row in cur.fetchall()]
        if 'mobile' not in columns:
            cur.execute("ALTER TABLE customers ADD COLUMN mobile TEXT")
    except Exception:
        pass

    # Company profile used on invoices (single row with id=1)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS company_profile (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            name TEXT,
            address TEXT,
            contact TEXT,
            email TEXT,
            logo_url TEXT
        )
        """
    )

    conn.commit()
    conn.close()


@app.route("/")
def index():
    # Home: redirect to create a new sale invoice by default
    return redirect(url_for("new_invoice", mode="sale"))


@app.route("/inventory-master", methods=["GET", "POST"])
def manage_inventory_master():
    """Manage inventory master items (product catalog)."""
    conn = get_db_connection()
    cur = conn.cursor()

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        hsn = request.form.get("hsn", "").strip()
        unit = request.form.get("unit", "pc").strip()
        
        if name:
            try:
                cur.execute(
                    "INSERT INTO inventory_master (name, hsn, unit) VALUES (?, ?, ?)",
                    (name, hsn, unit),
                )
                conn.commit()
                flash(f"Item '{name}' added to inventory master", "success")
            except sqlite3.IntegrityError:
                flash(f"Item '{name}' already exists in inventory master", "error")
        else:
            flash("Item name is required", "error")
        
        conn.close()
        return redirect(url_for("manage_inventory_master"))

    cur.execute("SELECT * FROM inventory_master ORDER BY name")
    items = [dict(r) for r in cur.fetchall()]
    conn.close()
    return render_template("inventory_master.html", items=items)


@app.route("/suppliers", methods=["GET", "POST"])
def manage_suppliers():
    conn = get_db_connection()
    cur = conn.cursor()

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        gstin = request.form.get("gstin", "").strip()
        address = request.form.get("address", "").strip()
        supplier_id = request.form.get("supplier_id", "").strip()
        
        if supplier_id:
            # Update existing supplier
            cur.execute(
                "UPDATE suppliers SET gstin = ?, address = ? WHERE id = ?",
                (gstin, address, supplier_id),
            )
            conn.commit()
            flash("Supplier updated successfully", "success")
        elif name:
            # Add new supplier
            cur.execute(
                "INSERT INTO suppliers (name, gstin, address) VALUES (?, ?, ?)",
                (name, gstin, address),
            )
            conn.commit()
            flash("Supplier added successfully", "success")
        else:
            flash("Supplier name is required", "error")
        return redirect(url_for("manage_suppliers"))

    cur.execute("SELECT * FROM suppliers ORDER BY id DESC")
    suppliers = cur.fetchall()
    conn.close()
    return render_template("suppliers.html", suppliers=suppliers)


@app.route("/customers", methods=["GET", "POST"])
def manage_customers():
    conn = get_db_connection()
    cur = conn.cursor()

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        gstin = request.form.get("gstin", "").strip()
        address = request.form.get("address", "").strip()
        mobile = request.form.get("mobile", "").strip()
        customer_id = request.form.get("customer_id", "").strip()
        
        if customer_id:
            # Update existing customer
            cur.execute(
                "UPDATE customers SET mobile = ?, address = ? WHERE id = ?",
                (mobile, address, customer_id),
            )
            conn.commit()
            flash("Customer updated successfully", "success")
        elif name:
            # Add new customer
            cur.execute(
                "INSERT INTO customers (name, gstin, address, mobile) VALUES (?, ?, ?, ?)",
                (name, gstin, address, mobile),
            )
            conn.commit()
            flash("Customer added successfully", "success")
        else:
            flash("Customer name is required", "error")
        return redirect(url_for("manage_customers"))

    cur.execute("SELECT * FROM customers WHERE name != '__INTERNAL__' ORDER BY id DESC")
    customers = cur.fetchall()
    conn.close()
    return render_template("customers.html", customers=customers)


@app.route("/invoices/new/<mode>", methods=["GET", "POST"])
def new_invoice(mode: str):
    """Create a new purchase or sale invoice.

    - purchase: choose supplier + items. Inventory is increased. Customer is internal-only.
    - sale: choose customer + items from inventory. Inventory is decreased. Supplier is internal-only.
    """
    if mode not in {"purchase", "sale"}:
        return "Invalid invoice type", 400

    conn = get_db_connection()
    cur = conn.cursor()

    if request.method == "POST":
        if mode == "purchase":
            # Purchase from supplier: only supplier and new items, no customer selection.
            supplier_id = request.form.get("supplier_id")

            master_ids = request.form.getlist("master_id")
            qtys = request.form.getlist("qty")
            cost_prices = request.form.getlist("cost_price")
            mrps = request.form.getlist("mrp")
            discounts = request.form.getlist("discount")

            items = []
            for master_id_str, qty_str, cost_price_str, mrp_str, discount_str in zip(master_ids, qtys, cost_prices, mrps, discounts):
                try:
                    master_id = int(master_id_str)
                    qty = int(qty_str)
                    cost_price = float(cost_price_str) if cost_price_str else 0
                    mrp = float(mrp_str) if mrp_str else 0
                    discount = float(discount_str) if discount_str else 0
                except (TypeError, ValueError):
                    continue
                if qty <= 0 or cost_price < 0 or mrp < 0 or discount < 0:
                    continue
                
                # Get item details from master
                cur.execute(
                    "SELECT id, name, hsn FROM inventory_master WHERE id = ?",
                    (master_id,)
                )
                item_master = cur.fetchone()
                if item_master is None:
                    continue
                
                amount = qty * cost_price
                items.append(
                    {
                        "master_id": master_id,
                        "description": item_master["name"],
                        "hsn": item_master["hsn"] or "",
                        "qty": qty,
                        "cost_price": cost_price,
                        "mrp": mrp,
                        "discount": discount,
                        "amount": amount,
                    }
                )

            if not supplier_id or not items:
                conn.close()
                flash("Please select a supplier and add at least one item", "error")
                return redirect(url_for("new_invoice", mode=mode))

            try:
                supplier_id_int = int(supplier_id)
            except ValueError:
                conn.close()
                flash("Invalid supplier selected", "error")
                return redirect(url_for("new_invoice", mode=mode))

            # Ensure supplier exists
            cur.execute("SELECT id FROM suppliers WHERE id = ?", (supplier_id_int,))
            if cur.fetchone() is None:
                conn.close()
                flash("Selected supplier does not exist", "error")
                return redirect(url_for("new_invoice", mode=mode))

            subtotal = sum(item["amount"] for item in items)
            gst = subtotal * 0.18
            total = subtotal + gst
            # Internal customer row to satisfy invoices table; not exposed in UI.
            cur.execute("SELECT id FROM customers WHERE name = ?", ("__INTERNAL__",))
            row = cur.fetchone()
            if row is None:
                cur.execute(
                    "INSERT INTO customers (name, gstin, address) VALUES (?, ?, ?)",
                    ("__INTERNAL__", "", "Internal auto customer for purchase invoices"),
                )
                internal_customer_id = cur.lastrowid
            else:
                internal_customer_id = row["id"]

            # Insert invoice
            cur.execute(
                "INSERT INTO invoices (supplier_id, customer_id, subtotal, gst, total, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (
                    supplier_id_int,
                    internal_customer_id,
                    subtotal,
                    gst,
                    total,
                    now_ist_iso(),
                ),
            )
            invoice_id = cur.lastrowid

            # Insert items and update inventory (stock increases)
            for item in items:
                cur.execute(
                    """
                    INSERT INTO invoice_items (
                        invoice_id, description, hsn, qty, rate, amount, cost_price, mrp, discount, type
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        invoice_id,
                        item["description"],
                        item["hsn"],
                        item["qty"],
                        item["cost_price"],
                        item["amount"],
                        item["cost_price"],
                        item["mrp"],
                        item["discount"],
                        "purchase",
                    ),
                )

                # Inventory: update or create based on master_id
                cur.execute(
                    "SELECT id, qty, cost_price, mrp, discount FROM inventory WHERE master_id = ?",
                    (item["master_id"],)
                )
                inv_row = cur.fetchone()
                if inv_row is None:
                    cur.execute(
                        "INSERT INTO inventory (master_id, qty, cost_price, mrp, discount) VALUES (?, ?, ?, ?, ?)",
                        (item["master_id"], item["qty"], item["cost_price"], item["mrp"], item["discount"]),
                    )
                else:
                    new_qty = inv_row["qty"] + item["qty"]
                    # Update with latest values
                    cur.execute(
                        "UPDATE inventory SET qty = ?, cost_price = ?, mrp = ?, discount = ? WHERE master_id = ?",
                        (new_qty, item["cost_price"], item["mrp"], item["discount"], item["master_id"]),
                    )

            conn.commit()
            conn.close()
            flash("Purchase invoice created successfully", "success")
            return redirect(url_for("invoice_detail", invoice_id=invoice_id))

        # -------------------- SALE --------------------
        customer_id = request.form.get("customer_id")
        inventory_ids = request.form.getlist("inventory_id")
        qtys = request.form.getlist("qty")
        mrps = request.form.getlist("mrp")
        discounts = request.form.getlist("discount")
        selling_prices = request.form.getlist("selling_price")

        items = []
        oversold = False
        for inv_id_str, qty_str, mrp_str, discount_str, selling_price_str in zip(inventory_ids, qtys, mrps, discounts, selling_prices):
            try:
                inv_id = int(inv_id_str)
                qty = int(qty_str)
                mrp = float(mrp_str) if mrp_str else 0
                discount = float(discount_str) if discount_str else 0
                selling_price = float(selling_price_str) if selling_price_str else 0
            except (TypeError, ValueError):
                continue
            if qty <= 0 or selling_price < 0:
                continue

            # Fetch inventory item with master details
            cur.execute(
                """SELECT i.id, i.master_id, im.name, im.hsn, i.qty AS stock_qty, 
                         i.cost_price, i.mrp AS inv_mrp, i.discount AS inv_discount 
                   FROM inventory i
                   JOIN inventory_master im ON i.master_id = im.id
                   WHERE i.id = ?""",
                (inv_id,),
            )
            inv = cur.fetchone()
            if inv is None:
                continue
            if qty > inv["stock_qty"]:
                # Do not allow selling more than in stock
                oversold = True
                continue

            amount = qty * selling_price
            items.append(
                {
                    "inventory_id": inv["id"],
                    "master_id": inv["master_id"],
                    "description": inv["name"],
                    "hsn": inv["hsn"] or "",
                    "qty": qty,
                    "cost_price": inv["cost_price"],
                    "mrp": mrp,
                    "discount": discount,
                    "selling_price": selling_price,
                    "amount": amount,
                }
            )

        if oversold:
            conn.close()
            flash("Requested quantity exceeds available stock for one or more items", "error")
            return redirect(url_for("new_invoice", mode=mode))

        if not customer_id or not items:
            conn.close()
            flash("Please select a customer and add at least one valid item", "error")
            return redirect(url_for("new_invoice", mode=mode))

        try:
            customer_id_int = int(customer_id)
        except ValueError:
            conn.close()
            flash("Invalid customer selected", "error")
            return redirect(url_for("new_invoice", mode=mode))

        # Ensure customer exists
        cur.execute("SELECT id FROM customers WHERE id = ?", (customer_id_int,))
        if cur.fetchone() is None:
            conn.close()
            flash("Selected customer does not exist", "error")
            return redirect(url_for("new_invoice", mode=mode))

        subtotal = sum(item["amount"] for item in items)
        gst = subtotal * 0.18
        total = subtotal + gst

        # Internal supplier for sales (our own business)
        cur.execute("SELECT id FROM suppliers WHERE name = ?", ("__SELF_SUPPLIER__",))
        row = cur.fetchone()
        if row is None:
            cur.execute(
                "INSERT INTO suppliers (name, gstin, address) VALUES (?, ?, ?)",
                ("__SELF_SUPPLIER__", "", "Internal auto supplier for sale invoices"),
            )
            internal_supplier_id = cur.lastrowid
        else:
            internal_supplier_id = row["id"]

        # Insert invoice
        cur.execute(
            "INSERT INTO invoices (supplier_id, customer_id, subtotal, gst, total, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (
                internal_supplier_id,
                customer_id_int,
                subtotal,
                gst,
                total,
                now_ist_iso(),
            ),
        )
        invoice_id = cur.lastrowid

        # Insert items and decrease inventory
        for item in items:
            cur.execute(
                """
                INSERT INTO invoice_items (
                    invoice_id, description, hsn, qty, rate, amount, cost_price, mrp, discount, type
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    invoice_id,
                    item["description"],
                    item["hsn"],
                    item["qty"],
                    item["selling_price"],
                    item["amount"],
                    item["cost_price"],
                    item["mrp"],
                    item["discount"],
                    "sale",
                ),
            )

            # Decrease inventory stock
            cur.execute(
                "UPDATE inventory SET qty = qty - ? WHERE id = ?",
                (item["qty"], item["inventory_id"]),
            )

        conn.commit()
        conn.close()
        flash("Sale invoice created successfully", "success")
        return redirect(url_for("invoice_detail", invoice_id=invoice_id))

    # GET: render different forms for purchase vs sale
    if mode == "purchase":
        cur.execute("SELECT * FROM suppliers ORDER BY name")
        suppliers = [dict(r) for r in cur.fetchall()]
        cur.execute("SELECT * FROM inventory_master ORDER BY name")
        master_items = [dict(r) for r in cur.fetchall()]
        conn.close()
        return render_template("purchase_invoice.html", suppliers=suppliers, master_items=master_items, mode=mode)

    # sale
    cur.execute("SELECT * FROM customers WHERE name != '__INTERNAL__' ORDER BY name")
    customers = [dict(r) for r in cur.fetchall()]
    cur.execute("""SELECT i.id, i.master_id, im.name, im.hsn, i.qty, i.cost_price, i.mrp, i.discount
                   FROM inventory i
                   JOIN inventory_master im ON i.master_id = im.id
                   WHERE i.qty > 0 ORDER BY im.name""")
    inventory_rows = cur.fetchall()
    # Convert sqlite3.Row objects to plain dicts for JSON serialization in templates
    inventory = [dict(r) for r in inventory_rows]
    conn.close()
    return render_template("sale_invoice.html", customers=customers, inventory=inventory, mode=mode)


@app.route("/invoice/<int:invoice_id>")
def invoice_detail(invoice_id: int):
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute(
        """
        SELECT i.*, s.name AS supplier_name, s.gstin AS supplier_gstin, s.address AS supplier_address,
               c.name AS customer_name, c.gstin AS customer_gstin, c.address AS customer_address
        FROM invoices i
        JOIN suppliers s ON i.supplier_id = s.id
        JOIN customers c ON i.customer_id = c.id
        WHERE i.id = ?
        """,
        (invoice_id,),
    )
    invoice = cur.fetchone()

    if invoice is None:
        conn.close()
        return "Invoice not found", 404

    cur.execute(
        "SELECT * FROM invoice_items WHERE invoice_id = ? ORDER BY id", (invoice_id,)
    )
    items = cur.fetchall()

    # Determine invoice type from items (all items are either purchase or sale)
    invoice_type = None
    if items:
        first_type = items[0]["type"]
        if first_type in ("purchase", "sale"):
            invoice_type = first_type

    # Company profile for header/logo
    cur.execute("SELECT * FROM company_profile WHERE id = 1")
    company = cur.fetchone()

    conn.close()

    return render_template(
        "invoice_detail.html",
        invoice=invoice,
        items=items,
        invoice_type=invoice_type,
        company=company,
    )


@app.route("/inventory")
def inventory_view():
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        # Try to fetch inventory with master items joined
        cur.execute("""SELECT i.id, im.name, im.hsn, i.qty, i.cost_price, i.mrp, i.discount
                       FROM inventory i
                       JOIN inventory_master im ON i.master_id = im.id
                       ORDER BY im.name, im.hsn""")
        items = [dict(r) for r in cur.fetchall()]
    except Exception as e:
        # If there's a schema error, return empty list
        items = []
        print(f"Inventory fetch error: {e}")
    conn.close()
    return render_template("inventory.html", items=items)


@app.route("/company", methods=["GET", "POST"])
def company_profile():
    conn = get_db_connection()
    cur = conn.cursor()

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        address = request.form.get("address", "").strip()
        contact = request.form.get("contact", "").strip()
        email = request.form.get("email", "").strip()
        logo_url = request.form.get("logo_url", "").strip()

        cur.execute(
            """
            INSERT INTO company_profile (id, name, address, contact, email, logo_url)
            VALUES (1, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                name = excluded.name,
                address = excluded.address,
                contact = excluded.contact,
                email = excluded.email,
                logo_url = excluded.logo_url
            """,
            (name, address, contact, email, logo_url),
        )
        conn.commit()
        flash("Company profile updated", "success")
        return redirect(url_for("company_profile"))

    cur.execute("SELECT * FROM company_profile WHERE id = 1")
    profile = cur.fetchone()
    conn.close()
    return render_template("company.html", profile=profile)


@app.route("/invoices")
def list_invoices():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT i.id, i.subtotal, i.gst, i.total, i.created_at,
               s.name AS supplier_name,
               c.name AS customer_name
        FROM invoices i
        JOIN suppliers s ON i.supplier_id = s.id
        JOIN customers c ON i.customer_id = c.id
        ORDER BY i.id DESC
        """
    )
    invoices = cur.fetchall()
    conn.close()
    return render_template("invoice_list.html", invoices=invoices, mode="all")


@app.route("/invoices/purchase")
def list_purchase_invoices():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT DISTINCT i.id, i.subtotal, i.gst, i.total, i.created_at,
               s.name AS supplier_name,
               c.name AS customer_name
        FROM invoices i
        JOIN suppliers s ON i.supplier_id = s.id
        JOIN customers c ON i.customer_id = c.id
        JOIN invoice_items it ON it.invoice_id = i.id
        WHERE it.type = 'purchase'
        ORDER BY i.id DESC
        """
    )
    invoices = cur.fetchall()
    conn.close()
    return render_template("invoice_list.html", invoices=invoices, mode="purchase")


@app.route("/invoices/sale")
def list_sale_invoices():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT DISTINCT i.id, i.subtotal, i.gst, i.total, i.created_at,
               s.name AS supplier_name,
               c.name AS customer_name
        FROM invoices i
        JOIN suppliers s ON i.supplier_id = s.id
        JOIN customers c ON i.customer_id = c.id
        JOIN invoice_items it ON it.invoice_id = i.id
        WHERE it.type = 'sale'
        ORDER BY i.id DESC
        """
    )
    invoices = cur.fetchall()
    conn.close()
    return render_template("invoice_list.html", invoices=invoices, mode="sale")


@app.route("/profit-report", methods=["GET"])
def profit_report():
    """Generate a profit report for sales invoices within a date range."""
    conn = get_db_connection()
    cur = conn.cursor()
    
    # Get date filter parameters
    start_date = request.args.get("start_date", "")
    end_date = request.args.get("end_date", "")
    
    # Build date filter clause
    date_filter = ""
    params = []
    if start_date:
        date_filter += " AND DATE(i.created_at) >= ?"
        params.append(start_date)
    if end_date:
        date_filter += " AND DATE(i.created_at) <= ?"
        params.append(end_date)
    
    # Get all sale invoices with their items
    cur.execute(
        f"""
        SELECT i.id, i.created_at, c.name AS customer_name, i.total, i.gst,
               ii.description, ii.qty, ii.cost_price, ii.rate as selling_price, ii.discount, ii.amount
        FROM invoices i
        JOIN customers c ON i.customer_id = c.id
        JOIN invoice_items ii ON ii.invoice_id = i.id
        WHERE ii.type = 'sale' {date_filter}
        ORDER BY i.created_at DESC, i.id, ii.id
        """,
        params
    )
    
    sale_items = cur.fetchall()
    
    # Process data to calculate profit metrics
    invoices_data = {}
    items_summary = {}
    
    total_sales = 0
    total_cost = 0
    total_discount_given = 0
    
    for row in sale_items:
        invoice_id = row["id"]
        item_key = row["description"]
        
        # Calculate item-level metrics
        item_cost = row["qty"] * row["cost_price"]
        item_revenue = row["amount"]
        item_profit = item_revenue - item_cost
        total_discount_qty = row["qty"] * row["discount"]
        
        # Update totals
        total_sales += item_revenue
        total_cost += item_cost
        total_discount_given += total_discount_qty
        
        # Accumulate invoice data
        if invoice_id not in invoices_data:
            invoices_data[invoice_id] = {
                "id": invoice_id,
                "created_at": row["created_at"],
                "customer_name": row["customer_name"],
                "total_sales": 0,
                "total_cost": 0,
                "total_discount": 0,
            }
        invoices_data[invoice_id]["total_sales"] += item_revenue
        invoices_data[invoice_id]["total_cost"] += item_cost
        invoices_data[invoice_id]["total_discount"] += total_discount_qty
        
        # Accumulate item summary
        if item_key not in items_summary:
            items_summary[item_key] = {
                "description": row["description"],
                "total_qty": 0,
                "total_cost": 0,
                "total_revenue": 0,
                "total_discount": 0,
                "cost_price": row["cost_price"],
                "selling_price": row["selling_price"],
                "avg_discount": 0,
            }
        items_summary[item_key]["total_qty"] += row["qty"]
        items_summary[item_key]["total_cost"] += item_cost
        items_summary[item_key]["total_revenue"] += item_revenue
        items_summary[item_key]["total_discount"] += total_discount_qty
    
    # Calculate profit per item and format data
    items_list = []
    for item_key, item_data in items_summary.items():
        profit_per_unit = (item_data["selling_price"] - item_data["cost_price"]) if item_data["selling_price"] and item_data["cost_price"] else 0
        total_profit = item_data["total_revenue"] - item_data["total_cost"]
        avg_discount = item_data["total_discount"] / item_data["total_qty"] if item_data["total_qty"] > 0 else 0
        
        items_list.append({
            "description": item_data["description"],
            "total_qty": item_data["total_qty"],
            "cost_price_formatted": f"₹{item_data['cost_price']:.2f}",
            "selling_price_formatted": f"₹{item_data['selling_price']:.2f}",
            "avg_discount_formatted": f"₹{avg_discount:.2f}",
            "profit_per_unit_formatted": f"₹{profit_per_unit:.2f}",
            "total_cost_formatted": f"₹{item_data['total_cost']:.2f}",
            "total_revenue_formatted": f"₹{item_data['total_revenue']:.2f}",
            "total_discount_formatted": f"₹{item_data['total_discount']:.2f}",
            "total_profit_formatted": f"₹{total_profit:.2f}",
        })
    
    # Calculate invoice-level data
    invoices_list = []
    for invoice_id, inv_data in invoices_data.items():
        profit = inv_data["total_sales"] - inv_data["total_cost"]
        profit_margin = (profit / inv_data["total_sales"] * 100) if inv_data["total_sales"] > 0 else 0
        
        invoices_list.append({
            "id": invoice_id,
            "created_at": inv_data["created_at"],
            "customer_name": inv_data["customer_name"],
            "total_sales_formatted": f"₹{inv_data['total_sales']:.2f}",
            "total_cost_formatted": f"₹{inv_data['total_cost']:.2f}",
            "total_discount_formatted": f"₹{inv_data['total_discount']:.2f}",
            "profit": profit,
            "profit_formatted": f"₹{profit:.2f}",
            "profit_margin": profit_margin,
            "profit_margin_formatted": f"{profit_margin:.2f}",
        })
    
    # Calculate net profit
    net_profit = total_sales - total_cost
    
    # Get company profile
    cur.execute("SELECT * FROM company_profile WHERE id = 1")
    company = cur.fetchone()
    
    conn.close()
    
    return render_template(
        "profit_report.html",
        start_date=start_date,
        end_date=end_date,
        items=items_list,
        invoices=invoices_list,
        total_sales_formatted=f"₹{total_sales:.2f}",
        total_cost_formatted=f"₹{total_cost:.2f}",
        total_discount_given_formatted=f"₹{total_discount_given:.2f}",
        net_profit_formatted=f"₹{net_profit:.2f}",
        company=company,
    )


if __name__ == "__main__":
    init_db()
    app.run(debug=True, host="0.0.0.0", port=5000)
