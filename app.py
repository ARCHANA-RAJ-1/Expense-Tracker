

#  Flask: Imports the Flask framework.
# render_template: Loads an HTML page from the templates folder.
# Create Flask application
# Home page route
# Run application
#app.run(): Starts the development server.

import os
from datetime import datetime

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    abort,
    flash
)

from flask_login import (
    LoginManager,
    login_required,
    current_user
)

from dotenv import load_dotenv
from bson import ObjectId
from bson.errors import InvalidId

from config import (
    transactions_collection,
    budgets_collection,
    users_collection
)

from models.user import User
from routes.auth import auth


# ==========================================
# APPLICATION CONFIGURATION
# ==========================================

load_dotenv()

app = Flask(__name__)

app.config["SECRET_KEY"] = os.getenv("SECRET_KEY")

if not app.config["SECRET_KEY"]:
    raise RuntimeError("SECRET_KEY is missing from .env")


# ==========================================
# FLASK LOGIN CONFIGURATION
# ==========================================

login_manager = LoginManager()

login_manager.init_app(app)

login_manager.login_view = "auth.login"

login_manager.login_message = "Please log in to continue."

app.register_blueprint(auth)


@login_manager.user_loader
def load_user(user_id):
    return User.get(user_id)


# ==========================================
# HELPER FUNCTION
# ==========================================

def get_user_filter():
    """Return the current user's database filter."""
    return {"user_id": current_user.id}


# ==========================================
# TRANSACTIONS PAGE
# ==========================================

@app.route("/transactions")
@login_required
def transactions():

    all_transactions = list(
        transactions_collection.find(
            get_user_filter()
        ).sort("_id", -1)
    )

    return render_template(
        "transactions.html",
        transactions=all_transactions
    )


# ==========================================
# BUDGETS PAGE
# ==========================================

@app.route("/budgets")
@login_required
def budgets():

    current_month = datetime.now().strftime("%Y-%m")

    budget_data = budgets_collection.find_one({
        **get_user_filter(),
        "month": current_month
    })

    monthly_budget = (
        budget_data["amount"] if budget_data else 0
    )

    all_transactions = list(
        transactions_collection.find(
            get_user_filter()
        )
    )

    monthly_expenses = 0

    for transaction in all_transactions:

        if (
            transaction.get("type") == "expense"
            and transaction.get("date", "").startswith(current_month)
        ):
            monthly_expenses += transaction["amount"]

    remaining_budget = monthly_budget - monthly_expenses

    budget_percentage = (
        (monthly_expenses / monthly_budget) * 100
        if monthly_budget > 0 else 0
    )

    return render_template(
        "budgets.html",
        monthly_budget=monthly_budget,
        monthly_expenses=monthly_expenses,
        remaining_budget=remaining_budget,
        budget_percentage=budget_percentage
    )


# ==========================================
# ANALYTICS PAGE
# ==========================================

@app.route("/analytics")
@login_required
def analytics():

    transactions = list(
        transactions_collection.find(
            get_user_filter()
        )
    )

    total_income = 0
    total_expenses = 0
    category_totals = {}

    for transaction in transactions:

        if transaction.get("type") == "income":

            total_income += transaction["amount"]

        elif transaction.get("type") == "expense":

            total_expenses += transaction["amount"]

            category = transaction.get("category", "Other")

            category_totals[category] = (
                category_totals.get(category, 0)
                + transaction["amount"]
            )

    balance = total_income - total_expenses

    return render_template(
        "analytics.html",
        total_income=total_income,
        total_expenses=total_expenses,
        balance=balance,
        category_labels=list(category_totals.keys()),
        category_values=list(category_totals.values())
    )


# ==========================================
# SETTINGS PAGE
# ==========================================

# @app.route("/settings")
# @login_required
# def settings():

#     return render_template("settings.html")


# ==========================================
# SETTINGS PAGE
# ==========================================

SUPPORTED_CURRENCIES = [
    ("USD", "US Dollar ($)"),
    ("INR", "Indian Rupee (₹)"),
    ("EUR", "Euro (€)"),
    ("GBP", "British Pound (£)"),
    ("JPY", "Japanese Yen (¥)"),
    ("AUD", "Australian Dollar (A$)"),
    ("CAD", "Canadian Dollar (C$)"),
    ("SGD", "Singapore Dollar (S$)"),
    ("AED", "UAE Dirham (د.إ)"),
    ("CHF", "Swiss Franc (CHF)"),
    ("CNY", "Chinese Yuan (¥)"),
    ("NZD", "New Zealand Dollar (NZ$)"),
    ("KRW", "South Korean Won (₩)"),
    ("BRL", "Brazilian Real (R$)"),
    ("ZAR", "South African Rand (R)")
]


@app.route("/settings", methods=["GET", "POST"])
@login_required
def settings():

    if request.method == "POST":

        selected_currency = request.form.get("currency", "").upper()

        allowed_currencies = [
            code for code, name in SUPPORTED_CURRENCIES
        ]

        if selected_currency not in allowed_currencies:
            flash("Please select a valid currency.", "error")
            return redirect(url_for("settings"))

        users_collection.update_one(
            {"_id": ObjectId(current_user.id)},
            {"$set": {"currency": selected_currency}}
        )

        flash("Currency preference updated successfully!", "success")
        return redirect(url_for("settings"))

    return render_template(
        "settings.html",
        currencies=SUPPORTED_CURRENCIES
    )


# ==========================================
# DASHBOARD
# ==========================================

@app.route("/")
@login_required
def home():

    transactions = list(
        transactions_collection.find(
            get_user_filter()
        ).sort("_id", -1)
    )

    total_income = 0
    total_expenses = 0

    for transaction in transactions:

        if transaction.get("type") == "income":
            total_income += transaction["amount"]

        elif transaction.get("type") == "expense":
            total_expenses += transaction["amount"]

    balance = total_income - total_expenses

    # CATEGORY-WISE EXPENSES

    category_totals = {}

    for transaction in transactions:

        if transaction.get("type") == "expense":

            category = transaction.get("category", "Other")
            amount = transaction["amount"]

            category_totals[category] = (
                category_totals.get(category, 0) + amount
            )

    # CURRENT MONTH

    current_month = datetime.now().strftime("%Y-%m")

    monthly_expenses = 0

    for transaction in transactions:

        if (
            transaction.get("type") == "expense"
            and transaction.get("date", "").startswith(current_month)
        ):
            monthly_expenses += transaction["amount"]

    # MONTHLY BUDGET

    budget_data = budgets_collection.find_one({
        **get_user_filter(),
        "month": current_month
    })

    monthly_budget = (
        budget_data["amount"] if budget_data else 0
    )

    remaining_budget = monthly_budget - monthly_expenses

    budget_percentage = (
        (monthly_expenses / monthly_budget) * 100
        if monthly_budget > 0 else 0
    )

    return render_template(
        "index.html",
        transactions=transactions,
        total_income=total_income,
        total_expenses=total_expenses,
        balance=balance,
        category_labels=list(category_totals.keys()),
        category_values=list(category_totals.values()),
        monthly_budget=monthly_budget,
        monthly_expenses=monthly_expenses,
        budget_percentage=budget_percentage,
        remaining_budget=remaining_budget
    )


# ==========================================
# ADD TRANSACTION
# ==========================================

@app.route("/add-expense", methods=["POST"])
@login_required
def add_expense():

    name = request.form.get("name", "").strip()
    amount = request.form.get("amount")
    category = request.form.get("category", "").strip()
    transaction_type = request.form.get("type")

    try:

        amount = float(amount)

        if (
            not name
            or not category
            or amount <= 0
            or transaction_type not in ["income", "expense"]
        ):
            return "Invalid transaction details", 400

    except (ValueError, TypeError):
        return "Invalid amount", 400

    transaction = {
        "user_id": current_user.id,
        "name": name,
        "amount": amount,
        "category": category,
        "type": transaction_type,
        "date": datetime.now().strftime("%Y-%m-%d")
    }

    transactions_collection.insert_one(transaction)

    return redirect(url_for("home"))


# ==========================================
# SET MONTHLY BUDGET
# ==========================================

@app.route("/set-budget", methods=["POST"])
@login_required
def set_budget():

    amount = request.form.get("budget")

    try:

        amount = float(amount)

        if amount <= 0:
            return "Budget must be greater than zero", 400

    except (ValueError, TypeError):
        return "Invalid budget amount", 400

    current_month = datetime.now().strftime("%Y-%m")

    budgets_collection.update_one(
        {
            **get_user_filter(),
            "month": current_month
        },
        {
            "$set": {
                "amount": amount
            }
        },
        upsert=True
    )

    return redirect(url_for("home"))


# ==========================================
# DELETE TRANSACTION
# ==========================================

@app.route("/delete-expense/<transaction_id>", methods=["POST"])
@login_required
def delete_expense(transaction_id):

    try:

        result = transactions_collection.delete_one({
            "_id": ObjectId(transaction_id),
            **get_user_filter()
        })

        if result.deleted_count == 0:
            abort(404)

    except InvalidId:
        abort(404)

    return redirect(url_for("home"))


# ==========================================
# EDIT TRANSACTION
# ==========================================

@app.route("/edit-expense/<transaction_id>", methods=["GET", "POST"])
@login_required
def edit_expense(transaction_id):

    try:

        transaction = transactions_collection.find_one({
            "_id": ObjectId(transaction_id),
            **get_user_filter()
        })

    except InvalidId:
        abort(404)

    if transaction is None:
        abort(404)

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        amount = request.form.get("amount")
        category = request.form.get("category", "").strip()

        try:

            amount = float(amount)

            if not name or not category or amount <= 0:
                return "Invalid transaction details", 400

        except (ValueError, TypeError):
            return "Invalid amount", 400

        transactions_collection.update_one(
            {
                "_id": ObjectId(transaction_id),
                **get_user_filter()
            },
            {
                "$set": {
                    "name": name,
                    "amount": amount,
                    "category": category
                }
            }
        )

        return redirect(url_for("home"))

    return render_template(
        "edit.html",
        transaction=transaction
    )


# ==========================================
# RUN APPLICATION
# ==========================================

if __name__ == "__main__":
    app.run(debug=True)
