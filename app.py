

#  Flask: Imports the Flask framework.
# render_template: Loads an HTML page from the templates folder.
# Create Flask application
# Home page route
# Run application
#app.run(): Starts the development server.



from flask import Flask, render_template, request, redirect, url_for
from config import transactions_collection
from bson import ObjectId

app = Flask(__name__)


@app.route("/")
def home():
    transactions = list(transactions_collection.find())
    return render_template("index.html", transactions=transactions)


# ADD EXPENSE
@app.route("/add-expense", methods=["POST"])
def add_expense():

    name = request.form.get("name")
    amount = request.form.get("amount")
    category = request.form.get("category")

    try:
        amount = float(amount)

        if not name or not category or amount <= 0:
            return "Invalid transaction details", 400

    except (ValueError, TypeError):
        return "Invalid amount", 400

    transaction = {
        "name": name.strip(),
        "amount": amount,
        "category": category.strip(),
        "type": "expense"
    }

    transactions_collection.insert_one(transaction)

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
