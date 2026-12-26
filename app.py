

#  Flask: Imports the Flask framework.
# render_template: Loads an HTML page from the templates folder.
# Create Flask application
# Home page route
# Run application
#app.run(): Starts the development server.
import os
import requests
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

def get_exchange_rate(from_currency, to_currency):

    if from_currency == to_currency:
        return 1.0

    url = "https://api.frankfurter.dev/v1/latest"

    response = requests.get(
        url,
        params={
            "base": from_currency,
            "symbols": to_currency
        },
        timeout=10
    )

    response.raise_for_status()

    data = response.json()

    return float(data["rates"][to_currency])

def convert_amount(amount, from_currency, to_currency, rates_cache):

    if from_currency == to_currency:
        return float(amount)

    currency_pair = (from_currency, to_currency)

    if currency_pair not in rates_cache:
        rates_cache[currency_pair] = get_exchange_rate(
            from_currency,
            to_currency
        )

    rate = rates_cache[currency_pair]

    return float(amount) * rate
# ==========================================
# TRANSACTIONS PAGE
# ==========================================


@app.route("/transactions")
@login_required
def transactions():

    target_currency = current_user.currency
    rates_cache = {}

    all_transactions = list(
        transactions_collection.find(
            get_user_filter()
        ).sort("_id", -1)
    )

    try:
        for transaction in all_transactions:

            original_currency = transaction.get("currency", "INR")

            transaction["display_amount"] = convert_amount(
                transaction["amount"],
                original_currency,
                target_currency,
                rates_cache
            )

    except (requests.RequestException, KeyError, ValueError):
        return "Currency conversion is temporarily unavailable. Please try again.", 503

    currency_symbols = {
        "USD": "$",
        "INR": "₹",
        "EUR": "€",
        "GBP": "£",
        "JPY": "¥",
        "AUD": "A$",
        "CAD": "C$",
        "SGD": "S$",
        "AED": "د.إ",
        "CHF": "CHF",
        "CNY": "¥",
        "NZD": "NZ$",
        "KRW": "₩",
        "BRL": "R$",
        "ZAR": "R"
    }

    currency_symbol = currency_symbols.get(
        target_currency, target_currency + " "
    )

    return render_template(
        "transactions.html",
        transactions=all_transactions,
        currency_symbol=currency_symbol,
        currency_code=target_currency
    )

# ==========================================
# BUDGETS PAGE
# ==========================================


@app.route("/budgets")
@login_required
def budgets():

    target_currency = current_user.currency
    rates_cache = {}

    current_month = datetime.now().strftime("%Y-%m")

    budget_data = budgets_collection.find_one({
        **get_user_filter(),
        "month": current_month
    })

    monthly_budget = 0

    try:
        if budget_data:
            budget_currency = budget_data.get("currency", "INR")

            monthly_budget = convert_amount(
                budget_data["amount"],
                budget_currency,
                target_currency,
                rates_cache
            )

        all_transactions = list(
            transactions_collection.find(get_user_filter())
        )

        monthly_expenses = 0

        for transaction in all_transactions:

            if (
                transaction.get("type") == "expense"
                and transaction.get("date", "").startswith(current_month)
            ):
                original_currency = transaction.get("currency", "INR")

                monthly_expenses += convert_amount(
                    transaction["amount"],
                    original_currency,
                    target_currency,
                    rates_cache
                )

    except (requests.RequestException, KeyError, ValueError):
        return "Currency conversion is temporarily unavailable. Please try again.", 503

    remaining_budget = monthly_budget - monthly_expenses

    budget_percentage = (
        (monthly_expenses / monthly_budget) * 100
        if monthly_budget > 0 else 0
    )

    currency_symbols = {
        "USD": "$", "INR": "₹", "EUR": "€",
        "GBP": "£", "JPY": "¥", "AUD": "A$",
        "CAD": "C$", "SGD": "S$", "AED": "د.إ",
        "CHF": "CHF", "CNY": "¥", "NZD": "NZ$",
        "KRW": "₩", "BRL": "R$", "ZAR": "R"
    }

    currency_symbol = currency_symbols.get(
        target_currency, target_currency + " "
    )

    return render_template(
        "budgets.html",
        monthly_budget=monthly_budget,
        monthly_expenses=monthly_expenses,
        remaining_budget=remaining_budget,
        budget_percentage=budget_percentage,
        currency_symbol=currency_symbol,
        currency_code=target_currency
    )


# ==========================================
# SAVE MONTHLY BUDGET
# ==========================================

@app.route("/set-budget", methods=["POST"])
@login_required
def set_budget():

    budget = request.form.get("budget")

    try:
        amount = float(budget)

        if amount <= 0:
            return "Budget must be greater than zero.", 400

    except (ValueError, TypeError):
        return "Please enter a valid budget amount.", 400

    current_month = datetime.now().strftime("%Y-%m")

    budgets_collection.update_one(
        {
            **get_user_filter(),
            "month": current_month
        },
        {
            "$set": {
                "amount": amount,
                "currency": current_user.currency,
                "month": current_month
            }
        },
        upsert=True
    )

    return redirect(url_for("budgets"))

# ==========================================
# ANALYTICS PAGE
# ==========================================


@app.route("/analytics")
@login_required
def analytics():

    target_currency = current_user.currency
    rates_cache = {}

    transactions = list(
        transactions_collection.find(get_user_filter())
    )

    total_income = 0
    total_expenses = 0
    category_totals = {}

    try:
        for transaction in transactions:

            original_currency = transaction.get("currency", "INR")

            converted_amount = convert_amount(
                transaction["amount"],
                original_currency,
                target_currency,
                rates_cache
            )

            if transaction.get("type") == "income":
                total_income += converted_amount

            elif transaction.get("type") == "expense":

                total_expenses += converted_amount

                category = transaction.get("category", "Other")

                category_totals[category] = (
                    category_totals.get(category, 0)
                    + converted_amount
                )

    except (requests.RequestException, KeyError, ValueError):
        return "Currency conversion is temporarily unavailable. Please try again.", 503

    balance = total_income - total_expenses

    currency_symbols = {
        "USD": "$", "INR": "₹", "EUR": "€",
        "GBP": "£", "JPY": "¥", "AUD": "A$",
        "CAD": "C$", "SGD": "S$", "AED": "د.إ",
        "CHF": "CHF", "CNY": "¥", "NZD": "NZ$",
        "KRW": "₩", "BRL": "R$", "ZAR": "R"
    }

    currency_symbol = currency_symbols.get(
        target_currency, target_currency + " "
    )

    return render_template(
        "analytics.html",
        total_income=total_income,
        total_expenses=total_expenses,
        balance=balance,
        category_labels=list(category_totals.keys()),
        category_values=list(category_totals.values()),
        currency_symbol=currency_symbol,
        currency_code=target_currency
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

        action = request.form.get("action")

        # UPDATE PROFILE
        if action == "profile":

            new_name = request.form.get("name", "").strip()

            if not new_name or len(new_name) > 50:
                flash("Enter a valid display name.", "error")
                return redirect(url_for("settings"))

            profile_data = {
                "name": new_name
            }

            # Department can be edited for Business accounts
            if current_user.account_type == "Business":

                department = request.form.get(
                    "department", ""
                ).strip()

                profile_data["department"] = department

            users_collection.update_one(
                {"_id": ObjectId(current_user.id)},
                {"$set": profile_data}
            )

            flash("Profile updated successfully!", "success")
            return redirect(url_for("settings"))

        # UPDATE CURRENCY
        elif action == "currency":

            selected_currency = request.form.get(
                "currency", ""
            ).upper()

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

        flash("Invalid settings request.", "error")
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

    # User's preferred display currency
    target_currency = current_user.currency

    # Cache exchange rates for this dashboard request
    rates_cache = {}

    transactions = list(
        transactions_collection.find(
            get_user_filter()
        ).sort("_id", -1)
    )

    total_income = 0
    total_expenses = 0
    category_totals = {}

    current_month = datetime.now().strftime("%Y-%m")
    monthly_expenses = 0

    # Convert transactions into the user's preferred currency
    try:
        for transaction in transactions:

            original_currency = transaction.get("currency", "INR")

            converted_amount = convert_amount(
                transaction["amount"],
                original_currency,
                target_currency,
                rates_cache
            )

            # Display-only value; original database amount is unchanged
            transaction["display_amount"] = converted_amount

            if transaction.get("type") == "income":
                total_income += converted_amount

            elif transaction.get("type") == "expense":

                total_expenses += converted_amount

                category = transaction.get("category", "Other")

                category_totals[category] = (
                    category_totals.get(category, 0)
                    + converted_amount
                )

                if transaction.get("date", "").startswith(current_month):
                    monthly_expenses += converted_amount

    except (requests.RequestException, KeyError, ValueError):
        return "Currency conversion is temporarily unavailable. Please try again.", 503

    balance = total_income - total_expenses

    # Monthly budget
    budget_data = budgets_collection.find_one({
        **get_user_filter(),
        "month": current_month
    })

    monthly_budget = 0

    if budget_data:
        budget_currency = budget_data.get("currency", "INR")

        try:
            monthly_budget = convert_amount(
                budget_data["amount"],
                budget_currency,
                target_currency,
                rates_cache
            )
        except (requests.RequestException, KeyError, ValueError):
            return "Currency conversion is temporarily unavailable. Please try again.", 503

    remaining_budget = monthly_budget - monthly_expenses

    budget_percentage = (
        (monthly_expenses / monthly_budget) * 100
        if monthly_budget > 0 else 0
    )

    currency_symbols = {
        "USD": "$",
        "INR": "₹",
        "EUR": "€",
        "GBP": "£",
        "JPY": "¥",
        "AUD": "A$",
        "CAD": "C$",
        "SGD": "S$",
        "AED": "د.إ",
        "CHF": "CHF",
        "CNY": "¥",
        "NZD": "NZ$",
        "KRW": "₩",
        "BRL": "R$",
        "ZAR": "R"
    }

    currency_symbol = currency_symbols.get(
        target_currency, target_currency + " "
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
        remaining_budget=remaining_budget,
        currency_code=target_currency,
        currency_symbol=currency_symbol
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

    # Get transaction currency.
    # If no currency is submitted, use the user's default currency.
    currency = request.form.get(
        "currency",
        current_user.currency
    ).upper()

    # Supported currencies
    supported_currencies = [
        "USD", "INR", "EUR", "GBP", "JPY",
        "AUD", "CAD", "SGD", "AED", "CHF",
        "CNY", "NZD", "KRW", "BRL", "ZAR"
    ]

    try:

        amount = float(amount)

        if (
            not name
            or not category
            or amount <= 0
            or transaction_type not in ["income", "expense"]
            or currency not in supported_currencies
        ):
            return "Invalid transaction details", 400

    except (ValueError, TypeError):
        return "Invalid amount", 400

    transaction = {
        "user_id": current_user.id,
        "name": name,
        "amount": amount,
        "currency": currency,
        "category": category,
        "type": transaction_type,
        "date": datetime.now().strftime("%Y-%m-%d")
    }

    transactions_collection.insert_one(transaction)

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
