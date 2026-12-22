

#  Flask: Imports the Flask framework.
# render_template: Loads an HTML page from the templates folder.
# Create Flask application
# Home page route
# Run application
#app.run(): Starts the development server.


from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for
from config import transactions_collection, budgets_collection
from bson import ObjectId

app = Flask(__name__)

# TRANSACTIONS PAGE
@app.route("/transactions")
def transactions():

    # Fetch all transactions, newest first
    all_transactions = list(
        transactions_collection.find().sort("_id", -1)
    )

    return render_template(
        "transactions.html",
        transactions=all_transactions
    )
# BUDGETS PAGE
@app.route("/budgets")
def budgets():

    current_month = datetime.now().strftime("%Y-%m")

    # Fetch current month's budget
    budget_data = budgets_collection.find_one({
        "month": current_month
    })

    monthly_budget = budget_data["amount"] if budget_data else 0

    # Calculate current month's expenses
    all_transactions = list(transactions_collection.find())

    monthly_expenses = 0

    for transaction in all_transactions:

        if (
            transaction["type"] == "expense"
            and transaction.get("date", "").startswith(current_month)
        ):
            monthly_expenses += transaction["amount"]

    # Calculate remaining budget
    remaining_budget = monthly_budget - monthly_expenses

    # Calculate budget percentage
    if monthly_budget > 0:
        budget_percentage = (monthly_expenses / monthly_budget) * 100
    else:
        budget_percentage = 0

    return render_template(
        "budgets.html",
        monthly_budget=monthly_budget,
        monthly_expenses=monthly_expenses,
        remaining_budget=remaining_budget,
        budget_percentage=budget_percentage
    )

# ANALYTICS PAGE
@app.route("/analytics")
def analytics():

    # Fetch all transactions
    transactions = list(transactions_collection.find())

    total_income = 0
    total_expenses = 0
    category_totals = {}

    for transaction in transactions:

        if transaction["type"] == "income":
            total_income += transaction["amount"]

        elif transaction["type"] == "expense":

            total_expenses += transaction["amount"]

            category = transaction["category"]

            if category in category_totals:
                category_totals[category] += transaction["amount"]
            else:
                category_totals[category] = transaction["amount"]

    balance = total_income - total_expenses

    return render_template(
        "analytics.html",
        total_income=total_income,
        total_expenses=total_expenses,
        balance=balance,
        category_labels=list(category_totals.keys()),
        category_values=list(category_totals.values())
    )

# SETTINGS PAGE
@app.route("/settings")
def settings():

    return render_template("settings.html")

@app.route("/")
def home():

    # FETCH ALL TRANSACTIONS
    transactions = list(transactions_collection.find())

    # CALCULATE TOTAL INCOME AND EXPENSES
    total_income = 0
    total_expenses = 0

    for transaction in transactions:

        if transaction["type"] == "income":
            total_income += transaction["amount"]

        elif transaction["type"] == "expense":
            total_expenses += transaction["amount"]

    balance = total_income - total_expenses

    # CALCULATE CATEGORY-WISE EXPENSES
    category_totals = {}

    for transaction in transactions:

        if transaction["type"] == "expense":

            category = transaction["category"]
            amount = transaction["amount"]

            if category in category_totals:
                category_totals[category] += amount
            else:
                category_totals[category] = amount

    # GET CURRENT MONTH
    current_month = datetime.now().strftime("%Y-%m")

    # CALCULATE CURRENT MONTH'S EXPENSES
    monthly_expenses = 0

    for transaction in transactions:

        if (
            transaction["type"] == "expense"
            and transaction.get("date", "").startswith(current_month)
        ):
            monthly_expenses += transaction["amount"]

    # FETCH MONTHLY BUDGET
    budget_data = budgets_collection.find_one({
        "month": current_month
    })

    monthly_budget = budget_data["amount"] if budget_data else 0

    # CALCULATE REMAINING BUDGET
    remaining_budget = monthly_budget - monthly_expenses

    # CALCULATE BUDGET PERCENTAGE
    if monthly_budget > 0:
        budget_percentage = (monthly_expenses / monthly_budget) * 100
    else:
        budget_percentage = 0

    # SEND DATA TO HTML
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


# ADD EXPENSE
@app.route("/add-expense", methods=["POST"])
def add_expense():

    name = request.form.get("name")
    amount = request.form.get("amount")
    category = request.form.get("category")
    transaction_type = request.form.get("type")
    try:
        amount = float(amount)

        if (
            not name or
            not category or
            amount <= 0 or
            transaction_type not in ["income", "expense"]
        ):
            return "Invalid transaction details", 400

    except (ValueError, TypeError):
        return "Invalid amount", 400

    transaction = {
        "name": name.strip(),
        "amount": amount,
        "category": category.strip(),
        "type": transaction_type,
        "date": datetime.now().strftime("%Y-%m-%d")
    }
# - "type": transaction_type — saves whichever type the user selects.
    transactions_collection.insert_one(transaction)

    return redirect(url_for("home"))

#MONTHLY BUDGET
@app.route("/set-budget", methods=["POST"])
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
        {"month": current_month},
        {"$set": {"amount": amount}},
        upsert=True
    )

    return redirect(url_for("home"))
# DELETE EXPENSE
@app.route("/delete-expense/<transaction_id>", methods=["POST"])
def delete_expense(transaction_id):

    try:
        transactions_collection.delete_one({
            "_id": ObjectId(transaction_id)
        })

    except Exception:
        return "Invalid transaction ID", 400

    return redirect(url_for("home"))

#EDIT EXPENSE

@app.route("/edit-expense/<transaction_id>", methods=["GET", "POST"])
def edit_expense(transaction_id):

    transaction = transactions_collection.find_one({
        "_id": ObjectId(transaction_id)
    })

    if transaction is None:
        return "Transaction not found", 404

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        amount = request.form.get("amount", "")
        category = request.form.get("category", "").strip()

        try:
            amount = float(amount)

            if not name or not category or amount <= 0:
                return "Invalid transaction details", 400

        except (ValueError, TypeError):
            return "Invalid amount", 400

        transactions_collection.update_one(
            {"_id": ObjectId(transaction_id)},
            {"$set": {
                "name": name,
                "amount": amount,
                "category": category
            }}
        )

        return redirect(url_for("home"))

    return render_template("edit.html", transaction=transaction)

if __name__ == "__main__":
    app.run(debug=True)
