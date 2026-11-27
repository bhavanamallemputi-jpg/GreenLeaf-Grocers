from datetime import date, timedelta
import random

from app import app
from models import db, Product


products = [
    ("Rice", "Grains", 65),
    ("Wheat Flour", "Grains", 45),
    ("Sugar", "Essentials", 48),
    ("Salt", "Essentials", 20),
    ("Cooking Oil", "Oils", 150),
    ("Milk", "Dairy", 30),
    ("Curd", "Dairy", 40),
    ("Butter", "Dairy", 55),
    ("Cheese", "Dairy", 90),
    ("Bread", "Bakery", 35),
    ("Eggs", "Dairy", 7),
    ("Apples", "Fruits", 160),
    ("Bananas", "Fruits", 50),
    ("Oranges", "Fruits", 80),
    ("Grapes", "Fruits", 100),
    ("Potatoes", "Vegetables", 35),
    ("Tomatoes", "Vegetables", 40),
    ("Onions", "Vegetables", 45),
    ("Carrots", "Vegetables", 50),
    ("Spinach", "Vegetables", 25),
    ("Tea Powder", "Beverages", 120),
    ("Coffee Powder", "Beverages", 180),
    ("Green Tea", "Beverages", 140),
    ("Biscuits", "Snacks", 25),
    ("Chips", "Snacks", 20),
    ("Chocolate", "Snacks", 50),
    ("Oats", "Breakfast", 110),
    ("Corn Flakes", "Breakfast", 130),
    ("Peanut Butter", "Spreads", 160),
    ("Jam", "Spreads", 90),
    ("Tomato Sauce", "Condiments", 75),
    ("Soy Sauce", "Condiments", 65),
    ("Turmeric Powder", "Spices", 40),
    ("Chilli Powder", "Spices", 55),
    ("Cumin Seeds", "Spices", 60),
    ("Black Pepper", "Spices", 85),
    ("Toor Dal", "Pulses", 140),
    ("Moong Dal", "Pulses", 120),
    ("Chana Dal", "Pulses", 100),
    ("Kidney Beans", "Pulses", 130),
    ("Almonds", "Dry Fruits", 250),
    ("Cashews", "Dry Fruits", 300),
    ("Raisins", "Dry Fruits", 150),
    ("Mineral Water", "Beverages", 20),
    ("Orange Juice", "Beverages", 80),
    ("Dishwashing Liquid", "Cleaning", 95),
    ("Laundry Detergent", "Cleaning", 180),
    ("Hand Wash", "Personal Care", 75),
    ("Shampoo", "Personal Care", 120),
    ("Toothpaste", "Personal Care", 65),
]


with app.app_context():
    added_count = 0

    for name, category, price in products:
        existing = Product.query.filter_by(name=name).first()

        if existing:
            continue

        product = Product(
            name=name,
            category=category,
            unit_price=price,
            stock_qty=random.randint(20, 100),
            reorder_level=10,
            expiry_date=date.today() + timedelta(
                days=random.randint(20, 365)
            )
        )

        db.session.add(product)
        added_count += 1

    db.session.commit()

    print(f"Successfully added {added_count} sample products.")
    print(f"Total products in database: {Product.query.count()}")