import os
import csv
import io
import json
from datetime import date, datetime, timedelta

from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.security import check_password_hash

from models import db, User, Product, Sale, SaleItem
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY", "greenleaf-development-key"
)

# SQLite database configuration
os.makedirs(app.instance_path, exist_ok=True)

app.config["SQLALCHEMY_DATABASE_URI"] = (
    "sqlite:///" + os.path.join(app.instance_path, "greenleaf.db")
)

app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# Connect SQLAlchemy to Flask
db.init_app(app)
with app.app_context():
    db.create_all()


# --------------------------------------------------
# HOME / LOGIN
# --------------------------------------------------

@app.route("/", methods=["GET", "POST"])
def home():

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password_hash, password):

            session["user_id"] = user.user_id
            session["username"] = user.username
            session["role"] = user.role

            if user.role == "admin":
                return redirect(url_for("dashboard"))

            return redirect(url_for("billing"))

        else:
            flash("Invalid username or password.")

    return render_template("login.html")


# --------------------------------------------------
# LOGOUT
# --------------------------------------------------

@app.route("/logout")
def logout():

    session.clear()

    flash("You have been logged out successfully.")

    return redirect(url_for("home"))


# --------------------------------------------------
# DASHBOARD
# --------------------------------------------------

@app.route("/dashboard")
def dashboard():

    if "user_id" not in session or session.get("role") != "admin":
        flash("You are not authorized to access the dashboard.")
        return redirect(url_for("home"))

    today = date.today()

    sales_filter = request.args.get("period", "all")

    expiry_limit = today + timedelta(days=15)

    # --------------------------------
    # PRODUCT OVERVIEW
    # --------------------------------

    total_products = Product.query.count()

    low_stock_products = Product.query.filter(
        Product.stock_qty <= Product.reorder_level
    ).all()

    near_expiry_products = Product.query.filter(
        Product.expiry_date >= today,
        Product.expiry_date <= expiry_limit
    ).all()

    # --------------------------------
    # DATE-WISE SALES FILTERING
    # --------------------------------

    start_date = None

    if sales_filter == "today":
        start_date = today

    elif sales_filter == "7days":
        start_date = today - timedelta(days=6)

    elif sales_filter == "30days":
        start_date = today - timedelta(days=29)

    elif sales_filter == "year":
        start_date = date(today.year, 1, 1)

    elif sales_filter != "all":
        sales_filter = "all"

    if start_date:

        all_sales = Sale.query.filter(
            Sale.sale_date >= start_date,
            Sale.sale_date <= today
        ).all()

    else:
        all_sales = Sale.query.all()

    # --------------------------------
    # SALES ANALYTICS
    # --------------------------------

    total_revenue = sum(
        float(sale.total_amount) for sale in all_sales
    )

    total_sales = len(all_sales)

    average_bill_value = (
        total_revenue / total_sales
        if total_sales > 0
        else 0
    )

    # Get sale IDs for the selected date range
    sale_ids = [sale.sale_id for sale in all_sales]

    # --------------------------------
    # MONTHLY SALES CHART
    # --------------------------------

    monthly_sales = {}

    for offset in range(5, -1, -1):

        month_index = today.year * 12 + today.month - 1 - offset

        year = month_index // 12
        month = month_index % 12 + 1

        month_key = f"{year}-{month:02d}"

        monthly_sales[month_key] = 0

    for sale in all_sales:

        month_key = sale.sale_date.strftime("%Y-%m")

        if month_key in monthly_sales:
            monthly_sales[month_key] += float(sale.total_amount)

    month_labels = [
        date(int(key[:4]), int(key[5:]), 1).strftime("%b %Y")
        for key in monthly_sales
    ]

    month_values = list(monthly_sales.values())

    # --------------------------------
    # TOP SELLING PRODUCTS CHART
    # --------------------------------

    if sale_ids:

        all_items = SaleItem.query.filter(
            SaleItem.sale_id.in_(sale_ids)
        ).all()

    else:
        all_items = []

    all_products = Product.query.all()

    product_map = {
        product.product_id: product
        for product in all_products
    }

    product_sales = {}

    for item in all_items:

        product = product_map.get(item.product_id)

        if product:

            product_name = product.name

            product_sales[product_name] = (
                product_sales.get(product_name, 0) + item.quantity
            )

    top_products = sorted(
        product_sales.items(),
        key=lambda x: x[1],
        reverse=True
    )[:5]

    top_product_labels = [item[0] for item in top_products]

    top_product_values = [item[1] for item in top_products]

    # --------------------------------
    # CATEGORY-WISE SALES CHART
    # --------------------------------

    category_sales = {}

    for item in all_items:

        product = product_map.get(item.product_id)

        if product:

            category = product.category

            subtotal = float(item.price) * item.quantity

            category_sales[category] = (
                category_sales.get(category, 0) + subtotal
            )

    category_labels = list(category_sales.keys())

    category_values = list(category_sales.values())

    # --------------------------------
    # DISPLAY DASHBOARD
    # --------------------------------

    return render_template(
        "dashboard.html",

        total_products=total_products,
        low_stock_products=low_stock_products,
        near_expiry_products=near_expiry_products,

        total_revenue=total_revenue,
        total_sales=total_sales,
        average_bill_value=average_bill_value,

        sales_filter=sales_filter,

        month_labels=month_labels,
        month_values=month_values,

        top_product_labels=top_product_labels,
        top_product_values=top_product_values,

        category_labels=category_labels,
        category_values=category_values
    )


# --------------------------------------------------
# PRODUCTS: ADD, SEARCH AND DISPLAY
# --------------------------------------------------

@app.route("/products", methods=["GET", "POST"])
def products():

    if "user_id" not in session or session.get("role") != "admin":
        flash("You are not authorized to access products.")
        return redirect(url_for("home"))

    today = date.today()

    expiry_limit = today + timedelta(days=30)

    if request.method == "POST":

        name = request.form.get("name", "").strip()

        category = request.form.get("category", "").strip()

        try:

            unit_price = float(request.form.get("unit_price", ""))

            stock_qty = int(request.form.get("stock_qty", ""))

            reorder_level = int(request.form.get("reorder_level", ""))

        except ValueError:

            flash("Enter valid numbers for price and quantities.")

            return redirect(url_for("products"))

        if not name or not category:

            flash("Product name and category are required.")

            return redirect(url_for("products"))

        if unit_price <= 0 or stock_qty < 0 or reorder_level < 0:

            flash("Price must be positive; quantities cannot be negative.")

            return redirect(url_for("products"))

        expiry_date_text = request.form.get("expiry_date", "").strip()

        if expiry_date_text:

            try:

                expiry_date = date.fromisoformat(expiry_date_text)

            except ValueError:

                flash("Please enter a valid expiry date.")

                return redirect(url_for("products"))

        else:

            expiry_date = None

        existing = Product.query.filter_by(name=name).first()

        if existing:

            flash("A product with this name already exists.")

            return redirect(url_for("products"))

        product = Product(
            name=name,
            category=category,
            unit_price=unit_price,
            stock_qty=stock_qty,
            reorder_level=reorder_level,
            expiry_date=expiry_date
        )

        db.session.add(product)

        db.session.commit()

        flash("Product added successfully!")

        return redirect(url_for("products"))

    search = request.args.get("search", "").strip()

    query = Product.query

    if search:

        query = query.filter(
            db.or_(
                Product.name.ilike(f"%{search}%"),
                Product.category.ilike(f"%{search}%")
            )
        )

    all_products = query.order_by(Product.name).all()

    low_stock_count = sum(
        1 for p in all_products
        if p.stock_qty <= p.reorder_level
    )

    expired_count = sum(
        1 for p in all_products
        if p.expiry_date and p.expiry_date < today
    )

    near_expiry_count = sum(
        1 for p in all_products
        if p.expiry_date
        and today <= p.expiry_date <= expiry_limit
    )

    return render_template(
        "products.html",
        products=all_products,
        search=search,
        today=today,
        low_stock_count=low_stock_count,
        expired_count=expired_count,
        near_expiry_count=near_expiry_count
    )


# --------------------------------------------------
# PRODUCTS: EDIT
# --------------------------------------------------

@app.route("/products/edit/<int:product_id>", methods=["GET", "POST"])
def edit_product(product_id):

    if "user_id" not in session or session.get("role") != "admin":

        flash("You are not authorized to edit products.")

        return redirect(url_for("home"))

    product = Product.query.get_or_404(product_id)

    if request.method == "POST":

        name = request.form.get("name", "").strip()

        category = request.form.get("category", "").strip()

        try:

            unit_price = float(request.form.get("unit_price", ""))

            stock_qty = int(request.form.get("stock_qty", ""))

            reorder_level = int(request.form.get("reorder_level", ""))

        except ValueError:

            flash("Please enter valid numbers.")

            return redirect(
                url_for("edit_product", product_id=product_id)
            )

        if not name or not category:

            flash("Product name and category are required.")

            return redirect(
                url_for("edit_product", product_id=product_id)
            )

        if unit_price <= 0 or stock_qty < 0 or reorder_level < 0:

            flash("Price must be positive; quantities cannot be negative.")

            return redirect(
                url_for("edit_product", product_id=product_id)
            )

        duplicate = Product.query.filter(
            Product.name == name,
            Product.product_id != product_id
        ).first()

        if duplicate:

            flash("Another product already uses this name.")

            return redirect(
                url_for("edit_product", product_id=product_id)
            )

        expiry_date_text = request.form.get("expiry_date", "").strip()

        if expiry_date_text:

            try:

                new_expiry_date = date.fromisoformat(expiry_date_text)

            except ValueError:

                flash("Please enter a valid expiry date.")

                return redirect(
                    url_for("edit_product", product_id=product_id)
                )

        else:

            new_expiry_date = None

        product.name = name

        product.category = category

        product.unit_price = unit_price

        product.stock_qty = stock_qty

        product.reorder_level = reorder_level

        product.expiry_date = new_expiry_date

        db.session.commit()

        flash("Product updated successfully!")

        return redirect(url_for("products"))

    return render_template(
        "edit_product.html",
        product=product
    )


# --------------------------------------------------
# PRODUCTS: DELETE
# --------------------------------------------------

@app.route("/products/delete/<int:product_id>", methods=["POST"])
def delete_product(product_id):

    if "user_id" not in session or session.get("role") != "admin":

        flash("You are not authorized to delete products.")

        return redirect(url_for("home"))

    product = Product.query.get_or_404(product_id)

    if SaleItem.query.filter_by(product_id=product_id).first():

        flash("This product has sales history and cannot be deleted.")

        return redirect(url_for("products"))

    db.session.delete(product)

    db.session.commit()

    flash("Product deleted successfully!")

    return redirect(url_for("products"))


# --------------------------------------------------
# BILLING PAGE
# --------------------------------------------------

@app.route("/billing", methods=["GET", "POST"])
def billing():

    if "user_id" not in session:

        flash("Please log in first.")

        return redirect(url_for("home"))

    if request.method == "POST":

        try:

            cart_data = json.loads(request.form.get("cart_data", "[]"))

            if not isinstance(cart_data, list) or not cart_data:

                raise ValueError("Your bill is empty. Please add products.")

            sale_items = []

            total_amount = 0

            for item in cart_data:

                product_id = int(item["product_id"])

                quantity = int(item["quantity"])

                if quantity < 1:

                    raise ValueError("Invalid product quantity.")

                product = db.session.get(Product, product_id)

                if not product:

                    raise ValueError("A selected product does not exist.")

                if product.expiry_date and product.expiry_date < date.today():

                    raise ValueError(
                        f"{product.name} has expired and cannot be billed."
                    )

                if product.stock_qty < quantity:

                    raise ValueError(
                        f"Insufficient stock for {product.name}."
                    )

                subtotal = product.unit_price * quantity

                total_amount += subtotal

                sale_items.append((product, quantity))

            sale = Sale(
                sale_date=date.today(),
                sale_time=datetime.now().time(),
                user_id=session["user_id"],
                total_amount=total_amount
            )

            db.session.add(sale)

            db.session.flush()

            for product, quantity in sale_items:

                bill_item = SaleItem(
                    sale_id=sale.sale_id,
                    product_id=product.product_id,
                    quantity=quantity,
                    price=product.unit_price
                )

                db.session.add(bill_item)

                product.stock_qty -= quantity

            db.session.commit()

            flash("Bill generated successfully!")

            return redirect(url_for("billing"))

        except (ValueError, KeyError, TypeError, json.JSONDecodeError) as error:

            db.session.rollback()

            flash(str(error))

        except Exception:

            db.session.rollback()

            flash("Something went wrong while generating the bill.")

    all_products = Product.query.order_by(Product.name).all()

    return render_template(
        "billing.html",
        products=all_products
    )


# --------------------------------------------------
# SALES HISTORY
# --------------------------------------------------

@app.route("/sales-history")
def sales_history():

    if "user_id" not in session or session.get("role") != "admin":

        flash("Only administrators can access sales history.")

        return redirect(url_for("home"))

    all_sales = Sale.query.order_by(
        Sale.sale_date.desc(),
        Sale.sale_time.desc()
    ).all()

    return render_template(
        "sales_history.html",
        sales=all_sales
    )




# --------------------------------------------------
# REPORTS PAGE
# --------------------------------------------------

@app.route("/reports")
def reports():

    if "user_id" not in session or session.get("role") != "admin":
        flash("Only administrators can access reports.")
        return redirect(url_for("home"))

    all_sales = Sale.query.order_by(
        Sale.sale_date.desc(),
        Sale.sale_time.desc()
    ).all()

    total_revenue = sum(float(s.total_amount) for s in all_sales)
    total_bills = len(all_sales)
    average_bill = total_revenue / total_bills if total_bills else 0

    recent_sales = all_sales[:10]

    today = date.today()

    # Monthly sales
    monthly_labels = [
        "January", "February", "March", "April",
        "May", "June", "July", "August",
        "September", "October", "November", "December"
    ]

    monthly_revenue = [0] * 12

    for sale in all_sales:
        if sale.sale_date.year == today.year:
            monthly_revenue[sale.sale_date.month - 1] += float(
                sale.total_amount
            )

    # Last 7 days sales
    daily_labels = []
    daily_revenue = []

    for i in range(6, -1, -1):
        selected_date = today - timedelta(days=i)
        daily_labels.append(selected_date.strftime("%d %b"))

        revenue = sum(
            float(s.total_amount)
            for s in all_sales
            if s.sale_date == selected_date
        )

        daily_revenue.append(revenue)

    # Product and category analysis
    all_items = SaleItem.query.all()
    all_products = Product.query.all()

    product_map = {
        p.product_id: p for p in all_products
    }

    product_sales = {}
    category_sales = {}

    for item in all_items:
        product = product_map.get(item.product_id)

        if product:
            product_sales[product.product_id] = (
                product_sales.get(product.product_id, 0)
                + item.quantity
            )

            category_sales[product.category] = (
                category_sales.get(product.category, 0)
                + float(item.price) * item.quantity
            )

    # Top 10 selling products
    top_products = sorted(
        [
            (product_map[pid].name, quantity)
            for pid, quantity in product_sales.items()
        ],
        key=lambda x: x[1],
        reverse=True
    )[:10]

    top_product_labels = [p[0] for p in top_products]
    top_product_values = [p[1] for p in top_products]

    # Category-wise sales
    category_labels = list(category_sales.keys())
    category_values = list(category_sales.values())

    # Slow-moving products: lowest quantities sold
    slow_products = []

    for product in all_products:
        quantity_sold = product_sales.get(product.product_id, 0)

        slow_products.append({
            "name": product.name,
            "category": product.category,
            "quantity_sold": quantity_sold,
            "stock_qty": product.stock_qty
        })

    slow_products.sort(key=lambda p: p["quantity_sold"])
    slow_products = slow_products[:10]

    return render_template(
        "reports.html",
        total_revenue=total_revenue,
        total_bills=total_bills,
        average_bill=average_bill,
        recent_sales=recent_sales,
        monthly_labels=monthly_labels,
        monthly_revenue=monthly_revenue,
        daily_labels=daily_labels,
        daily_revenue=daily_revenue,
        top_product_labels=top_product_labels,
        top_product_values=top_product_values,
        category_labels=category_labels,
        category_values=category_values,
        slow_products=slow_products
    )
    # --------------------------------
    # DISPLAY REPORTS PAGE
    # --------------------------------

    return render_template(
        "reports.html",

        total_revenue=total_revenue,
        total_bills=total_bills,
        average_bill=average_bill,

        recent_sales=recent_sales,

        monthly_labels=monthly_labels,
        monthly_revenue=monthly_revenue,

        daily_labels=daily_labels,
        daily_revenue=daily_revenue,

        top_product_labels=top_product_labels,
        top_product_values=top_product_values
    )

# --------------------------------------------------
# DOWNLOAD SALES REPORT
# --------------------------------------------------

@app.route("/download-sales-report")
def download_sales_report():

    if "user_id" not in session or session.get("role") != "admin":

        flash("Only administrators can download sales reports.")

        return redirect(url_for("home"))

    output = io.StringIO()

    writer = csv.writer(output)

    writer.writerow([
        "Sale ID",
        "Sale Date",
        "Sale Time",
        "Cashier",
        "Product Name",
        "Quantity",
        "Unit Price",
        "Subtotal",
        "Total Bill"
    ])

    all_sales = Sale.query.order_by(
        Sale.sale_date.desc(),
        Sale.sale_time.desc()
    ).all()

    for sale in all_sales:

        user = db.session.get(User, sale.user_id)

        sale_items = SaleItem.query.filter_by(
            sale_id=sale.sale_id
        ).all()

        for item in sale_items:

            product = db.session.get(Product, item.product_id)

            product_name = product.name if product else "Deleted Product"

            cashier = user.username if user else "Unknown"

            subtotal = item.price * item.quantity

            writer.writerow([
                sale.sale_id,
                sale.sale_date,
                sale.sale_time,
                cashier,
                product_name,
                item.quantity,
                item.price,
                subtotal,
                sale.total_amount
            ])

    output.seek(0)

    return app.response_class(
        output.getvalue(),
        mimetype="text/csv",
        headers={
            "Content-Disposition": "attachment; filename=greenleaf_sales_report.csv"
        }
    )
# --------------------------------------------------
# DOWNLOAD SALES REPORT AS PDF
# --------------------------------------------------

@app.route("/download-sales-pdf")
def download_sales_pdf():

    if "user_id" not in session or session.get("role") != "admin":
        flash("Only administrators can download reports.")
        return redirect(url_for("home"))

    buffer = io.BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        rightMargin=30,
        leftMargin=30,
        topMargin=30,
        bottomMargin=30
    )

    styles = getSampleStyleSheet()
    elements = []

    elements.append(
        Paragraph("GreenLeaf Grocers - Sales Report", styles["Title"])
    )

    elements.append(Spacer(1, 15))

    all_sales = Sale.query.order_by(
        Sale.sale_date.desc(),
        Sale.sale_time.desc()
    ).all()

    total_revenue = sum(float(s.total_amount) for s in all_sales)

    elements.append(
        Paragraph(f"Total Bills: {len(all_sales)}", styles["Normal"])
    )

    elements.append(
        Paragraph(f"Total Revenue: Rs. {total_revenue:.2f}", styles["Normal"])
    )

    elements.append(Spacer(1, 20))

    data = [[
        "Sale ID", "Date", "Time", "Cashier", "Total Amount"
    ]]

    for sale in all_sales:
        user = db.session.get(User, sale.user_id)

        data.append([
            str(sale.sale_id),
            str(sale.sale_date),
            str(sale.sale_time).split(".")[0],
            user.username if user else "Unknown",
            f"Rs. {sale.total_amount:.2f}"
        ])

    table = Table(data, repeatRows=1)

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.darkgreen),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 8),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, colors.lightgrey])
    ]))

    elements.append(table)

    document.build(elements)

    buffer.seek(0)

    return app.response_class(
        buffer.getvalue(),
        mimetype="application/pdf",
        headers={
            "Content-Disposition":
            "attachment; filename=greenleaf_sales_report.pdf"
        }
    )

# --------------------------------------------------
# START APPLICATION
# --------------------------------------------------

if __name__ == "__main__":

    with app.app_context():

        db.create_all()

    app.run(debug=False)