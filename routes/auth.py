
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from config import users_collection
from models.user import User

auth = Blueprint("auth", __name__)




@auth.route("/register", methods=["GET", "POST"])
def register():

    if current_user.is_authenticated:
        return redirect(url_for("home"))

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        account_type = request.form.get("account_type", "Personal")

        allowed_account_types = ["Personal", "Business", "Student"]

        if not name or not email or not password:
            flash("All fields are required.", "error")
            return redirect(url_for("auth.register"))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.", "error")
            return redirect(url_for("auth.register"))

        if password != confirm_password:
            flash("Passwords do not match.", "error")
            return redirect(url_for("auth.register"))

        if account_type not in allowed_account_types:
            flash("Please select a valid account type.", "error")
            return redirect(url_for("auth.register"))

        if users_collection.find_one({"email": email}):
            flash("An account with this email already exists.", "error")
            return redirect(url_for("auth.register"))

        user_data = {
            "name": name,
            "email": email,
            "password": generate_password_hash(password),
            "currency": "INR",
            "account_type": account_type,
            "company_name": "",
            "organization_name": "",
            "department": "",
            "institution_name": "",
            "course": ""
        }

        if account_type == "Business":

            company_name = request.form.get("company_name", "").strip()
            organization_name = request.form.get("organization_name", "").strip()
            department = request.form.get("department", "").strip()

            if not company_name or not organization_name or not department:
                flash("Please complete all business details.", "error")
                return redirect(url_for("auth.register"))

            user_data.update({
                "company_name": company_name,
                "organization_name": organization_name,
                "department": department
            })

        elif account_type == "Student":

            institution_name = request.form.get("institution_name", "").strip()
            course = request.form.get("course", "").strip()

            if not institution_name or not course:
                flash("Please complete your student details.", "error")
                return redirect(url_for("auth.register"))

            user_data.update({
                "institution_name": institution_name,
                "course": course
            })

        result = users_collection.insert_one(user_data)

        new_user = User.get(str(result.inserted_id))
        login_user(new_user)

        flash("Account created successfully!", "success")
        return redirect(url_for("home"))

    return render_template("register.html")

@auth.route("/login", methods=["GET", "POST"])
def login():

    if current_user.is_authenticated:
        return redirect(url_for("home"))

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user_data = users_collection.find_one({"email": email})

        if user_data and check_password_hash(
            user_data["password"], password
        ):

            login_user(User(user_data))
            flash("Welcome back!", "success")
            return redirect(url_for("home"))

        flash("Invalid email or password.", "error")

    return render_template("login.html")


@auth.route("/logout", methods=["POST"])
def logout():

    logout_user()
    flash("You have been logged out.", "success")

    return redirect(url_for("auth.login"))
