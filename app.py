
# from flask import Flask, render_template
# #  Flask: Imports the Flask framework.
# # render_template: Loads an HTML page from the templates folder.
# # Create Flask application
# app = Flask(__name__)


# # Home page route
# @app.route("/")
# def home():
#     return render_template("index.html")


# # Run application
# if __name__ == "__main__":
#     app.run(debug=True)
# #app.run(): Starts the development server.


from flask import Flask, render_template, request, redirect, url_for

# Create Flask application
app = Flask(__name__)

# Temporary storage for transactions
transactions = []


# Home page route
@app.route("/")
def home():
    return render_template("index.html", transactions=transactions)


# Add expense route
@app.route("/add-expense", methods=["POST"])
def add_expense():

    name = request.form.get("name", "").strip()
    amount = request.form.get("amount", "").strip()
    category = request.form.get("category", "").strip()

    try:
        amount = float(amount)

        if not name or not category or amount <= 0:
            return "Please enter valid transaction details.", 400

    except ValueError:
        return "Please enter a valid amount.", 400

    # Create transaction dictionary
    transaction = {
        "name": name,
        "amount": amount,
        "category": category
    }

    # Store transaction
    transactions.append(transaction)

    # Return to homepage
    return redirect(url_for("home"))


# Run application
if __name__ == "__main__":
    app.run(debug=True)
