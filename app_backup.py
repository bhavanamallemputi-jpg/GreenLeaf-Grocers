import os
from datetime import date, timedelta
import json
from datetime import date, datetime

from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.security import check_password_hash

from models import db, User, Product, Sale, SaleItem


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
# DASHBOARD
# --------------------------------------------------

@app.route("/dashboard")
def dashboard():

    if "user_id" not in session or session.get("role") != "admin":
        flash("You are not authorized to access the dashboard.")
        return redirect(url_for("home"))

    today = date.today()
    expiry_limit = today + timedelta(days=15)

    total_products = Product.query.count()

    low_stock_products = Product.query.filter(
        Product.stock_qty <= Product.reorder_level
    ).all()

    near_expiry_products = Product.query.filter(
        Product.expiry_date >= today,
        Product.expiry_date <= expiry_limit
    ).all()

    # Sales analytics
    total_revenue = db.session.query(
        db.func.coalesce(
            db.func.sum(Sale.total_amount), 0
        )
    ).scalar()

    total_sales = Sale.query.count()

    average_bill_value = (
        total_revenue / total_sales
        if total_sales > 0
        else 0
    )

    return render_template(
        "dashboard.html",
        total_products=total_products,
        low_stock_products=low_stock_products,
        near_expiry_products=near_expiry_products,
        total_revenue=total_revenue,
        total_sales=total_sales,
        average_bill_value=average_bill_value
    )


# --------------------------------------------------
# PRODUCTS: ADD, SEARCH AND DISPLAY
# --------------------------------------------------

@app.route("/products", methods=["GET", "POST"])
def products():

    if "user_id" not in session or session.get("role") != "admin":
        flash("You are not authorized to access products.")
        return redirect(url_for("home"))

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
            expiry_date=None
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

    return render_template(
        "products.html",
        products=all_products,
        search=search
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
# START APPLICATION
# --------------------------------------------------

if __name__ == "__main__":

    with app.app_context():
        db.create_all()

    app.run(debug=True)