\# 🌿 GreenLeaf Grocers

\### Inventory \& Sales Management System with Analytics Dashboard



\## 📌 Project Overview



GreenLeaf Grocers is a web-based Inventory and Sales Management System developed using Python Flask and SQLite.



The system helps grocery store administrators manage products, monitor stock levels, process customer bills, track sales and analyze business performance through an interactive dashboard.



It provides separate access for administrators and cashiers to make store operations easier and more organized.



\## 🎯 Objectives



\- Manage grocery products and inventory efficiently.

\- Simplify the billing process.

\- Automatically update stock after every sale.

\- Monitor low-stock products.

\- Maintain sales history.

\- Generate sales reports.

\- Analyze business performance using charts and statistics.



\## 🛠️ Technologies Used



| Technology | Purpose |

|---|---|

| Python | Backend programming |

| Flask | Web application framework |

| SQLite | Database management |

| HTML | Web page structure |

| CSS | Styling and design |

| JavaScript | Interactive dashboard |

| Chart.js | Data visualization |



\## ✨ Main Features



\### 1. Admin Login

\- Secure administrator authentication.

\- Access to dashboard and management modules.



\### 2. Cashier Login

\- Separate cashier account.

\- Access to the billing system.

\- Restricted access to administrator pages.



\### 3. Product Management

\- Add new products.

\- Edit product details.

\- Delete products.

\- Search for products.

\- Monitor available stock.



\### 4. Billing Management

\- Select products.

\- Enter product quantities.

\- Generate customer bills.

\- Automatically calculate bill amounts.

\- Automatically deduct sold quantities from inventory.



\### 5. Inventory Management

\- Monitor product quantities.

\- Identify low-stock products.

\- Maintain updated inventory records.



\### 6. Analytics Dashboard

\- Total products.

\- Stock information.

\- Sales and revenue statistics.

\- Visual charts and summaries.



\### 7. Sales Reports

\- Monthly revenue analysis.

\- Last seven days sales chart.

\- Top 10 selling products.

\- Category-wise sales analysis.

\- Slow-moving products.

\- Recent sales records.



\### 8. Report Export

\- Download sales reports in CSV format.

\- Generate PDF sales reports.



\### 9. Sales History

\- View previous sales transactions.

\- Track completed bills.



\## 📂 Project Structure



```text

GreenLeaf-Grocers/

│

├── app.py

├── models.py

├── seed\_data.py

├── create\_admin.py

├── requirements.txt

│

├── templates/

│   ├── base.html

│   ├── login.html

│   ├── dashboard.html

│   ├── products.html

│   ├── edit\_product.html

│   ├── billing.html

│   ├── reports.html

│   └── sales\_history.html

│

├── static/

│   ├── css/

│   │   └── style.css

│   └── js/

│       └── dashboard.js

│

├── tests/

│   └── test\_app.py

│

├── instance/

│

└── .gitignore

```



\## ⚙️ Installation and Setup



\### Step 1: Clone the Repository



```bash

git clone https://github.com/bhavanamallemputi-jpg/GreenLeaf-Grocers.git

```



\### Step 2: Open the Project Folder



```bash

cd GreenLeaf-Grocers

```



\### Step 3: Create a Virtual Environment



```bash

python -m venv venv

```



\### Step 4: Activate the Virtual Environment



For Windows Command Prompt:



```bash

venv\\Scripts\\activate.bat

```



\### Step 5: Install Dependencies



```bash

pip install -r requirements.txt

```



\### Step 6: Run the Application



```bash

python app.py

```



\### Step 7: Open in Browser



```text

http://127.0.0.1:5000

```



Create or configure your administrator account using the project's account setup script.



\## 💾 Database



The application uses SQLite to store information such as:



\- User accounts

\- Product details

\- Inventory quantities

\- Sales transactions

\- Sales items



\## 🔐 Security



\- Password hashing for user authentication.

\- Separate administrator and cashier roles.

\- Role-based access restrictions.

\- Sensitive configuration files excluded through `.gitignore`.



\## 🚀 Future Enhancements



\- Barcode scanning.

\- Online payment integration.

\- Supplier management improvements.

\- Email notifications for low stock.

\- Advanced sales forecasting.

\- Cloud database integration.



\## 👩‍💻 Project Information



\*\*Project Name:\*\* GreenLeaf Grocers – Inventory \& Sales Management System with Analytics Dashboard



\*\*Domain:\*\* Web Development / Database Management



\*\*Backend:\*\* Python Flask



\*\*Database:\*\* SQLite



\*\*Repository:\*\* https://github.com/bhavanamallemputi-jpg/GreenLeaf-Grocers



\## 🏁 Conclusion



GreenLeaf Grocers provides a simple and effective solution for grocery store inventory and sales management. By combining billing, inventory tracking, role-based access and analytics, the system helps improve operational efficiency and supports better business decision-making.

