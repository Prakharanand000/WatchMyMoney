import calendar
import json
import os
import sqlite3
from datetime import date, datetime

import anthropic
from dotenv import load_dotenv
from flask import Flask, flash, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

from database.db import create_user, get_db, get_user_by_email, init_db, seed_db
from database.queries import (
    add_expense,
    delete_expense_by_id,
    get_all_expenses,
    get_category_breakdown,
    get_expense_by_id,
    get_recent_transactions,
    get_summary_stats,
    get_user_by_id,
    update_expense,
)

load_dotenv()

app = Flask(__name__)
app.secret_key = "dev-secret-key"

client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

with app.app_context():
    init_db()
    seed_db()


def _parse_date(val):
    try:
        datetime.strptime(val, "%Y-%m-%d")
        return val
    except (ValueError, TypeError):
        return None


def _months_ago(today, n):
    m, y = today.month - n, today.year
    while m <= 0:
        m += 12
        y -= 1
    return date(y, m, 1).isoformat()


# ------------------------------------------------------------------ #
# Routes                                                              #
# ------------------------------------------------------------------ #

@app.route("/")
def landing():
    return render_template("landing.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if session.get("user_id"):
        return redirect(url_for("profile"))
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not all([name, email, password, confirm_password]):
            flash("All fields are required.", "error")
            return render_template("register.html")

        if password != confirm_password:
            flash("Passwords do not match.", "error")
            return render_template("register.html")

        try:
            create_user(name, email, password)
        except sqlite3.IntegrityError:
            flash("Email already registered.", "error")
            return render_template("register.html")

        flash("Account created! Please sign in.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("profile"))
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        user = get_user_by_email(email)
        if not user or not check_password_hash(user["password_hash"], password):
            flash("Invalid email or password.", "error")
            return render_template("login.html")

        session["user_id"] = user["id"]
        session["user_name"] = user["name"]
        return redirect(url_for("profile"))

    return render_template("login.html")


# ------------------------------------------------------------------ #
# Placeholder routes — students will implement these                  #
# ------------------------------------------------------------------ #

@app.route("/terms")
def terms():
    return render_template("terms.html")


@app.route("/privacy")
def privacy():
    return render_template("privacy.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("landing"))


@app.route("/profile")
def profile():
    if not session.get("user_id"):
        return redirect(url_for("login"))

    uid = session["user_id"]
    today = date.today()

    date_from = _parse_date(request.args.get("date_from"))
    date_to = _parse_date(request.args.get("date_to"))

    if date_from and date_to and date_from > date_to:
        flash("Start date must be before end date.", "error")
        date_from = date_to = None

    today_str = today.isoformat()
    this_month_from = today.replace(day=1).isoformat()
    this_month_to = today.replace(
        day=calendar.monthrange(today.year, today.month)[1]
    ).isoformat()

    presets = {
        "this_month": {"date_from": this_month_from, "date_to": this_month_to},
        "last_3":     {"date_from": _months_ago(today, 3), "date_to": today_str},
        "last_6":     {"date_from": _months_ago(today, 6), "date_to": today_str},
    }

    return render_template(
        "profile.html",
        user=get_user_by_id(uid),
        stats=get_summary_stats(uid, date_from, date_to),
        expenses=get_recent_transactions(uid, date_from=date_from, date_to=date_to),
        categories=get_category_breakdown(uid, date_from, date_to),
        date_from=date_from,
        date_to=date_to,
        presets=presets,
    )


@app.route("/expenses/add", methods=["GET", "POST"])
def add_expense_route():
    if not session.get("user_id"):
        return redirect(url_for("login"))

    CATEGORIES = ["Food", "Transport", "Bills", "Health", "Entertainment", "Shopping", "Other"]

    if request.method == "POST":
        amount = request.form.get("amount", "").strip()
        category = request.form.get("category", "").strip()
        exp_date = request.form.get("date", "").strip()
        description = request.form.get("description", "").strip()

        if not all([amount, category, exp_date]):
            flash("Amount, category, and date are required.", "error")
            return render_template("add_expense.html", categories=CATEGORIES)

        try:
            amount = float(amount)
        except ValueError:
            flash("Amount must be a number.", "error")
            return render_template("add_expense.html", categories=CATEGORIES)

        add_expense(session["user_id"], amount, category, exp_date, description)
        flash("Expense added successfully.", "success")
        return redirect(url_for("profile"))

    return render_template("add_expense.html", categories=CATEGORIES)


@app.route("/expenses/<int:id>/edit", methods=["GET", "POST"])
def edit_expense(id):
    if not session.get("user_id"):
        return redirect(url_for("login"))

    CATEGORIES = ["Food", "Transport", "Bills", "Health", "Entertainment", "Shopping", "Other"]
    expense = get_expense_by_id(id, session["user_id"])

    if not expense:
        flash("Expense not found.", "error")
        return redirect(url_for("profile"))

    if request.method == "POST":
        amount = request.form.get("amount", "").strip()
        category = request.form.get("category", "").strip()
        exp_date = request.form.get("date", "").strip()
        description = request.form.get("description", "").strip()

        if not all([amount, category, exp_date]):
            flash("Amount, category, and date are required.", "error")
            return render_template("edit_expense.html", expense=expense, categories=CATEGORIES)

        try:
            amount = float(amount)
        except ValueError:
            flash("Amount must be a number.", "error")
            return render_template("edit_expense.html", expense=expense, categories=CATEGORIES)

        update_expense(id, session["user_id"], amount, category, exp_date, description)
        flash("Expense updated.", "success")
        return redirect(url_for("profile"))

    return render_template("edit_expense.html", expense=expense, categories=CATEGORIES)


@app.route("/expenses/<int:id>/delete", methods=["POST"])
def delete_expense(id):
    if not session.get("user_id"):
        return redirect(url_for("login"))
    delete_expense_by_id(id, session["user_id"])
    flash("Expense deleted.", "success")
    return redirect(url_for("profile"))


# ------------------------------------------------------------------ #
# AI Chat                                                             #
# ------------------------------------------------------------------ #

AI_TOOLS = [
    {
        "name": "add_expense",
        "description": "Add a new expense for the user.",
        "input_schema": {
            "type": "object",
            "properties": {
                "amount": {"type": "number", "description": "Amount spent"},
                "category": {"type": "string", "description": "One of: Food, Transport, Bills, Health, Entertainment, Shopping, Other"},
                "date": {"type": "string", "description": "Date in YYYY-MM-DD format. Use today if not specified."},
                "description": {"type": "string", "description": "Short description of the expense"},
            },
            "required": ["amount", "category", "date", "description"],
        },
    },
    {
        "name": "get_expenses_summary",
        "description": "Get a summary of the user's expenses including total, count, and breakdown by category.",
        "input_schema": {
            "type": "object",
            "properties": {
                "date_from": {"type": "string", "description": "Start date YYYY-MM-DD (optional)"},
                "date_to": {"type": "string", "description": "End date YYYY-MM-DD (optional)"},
            },
            "required": [],
        },
    },
    {
        "name": "list_expenses",
        "description": "List recent expenses for the user.",
        "input_schema": {
            "type": "object",
            "properties": {
                "limit": {"type": "integer", "description": "Number of expenses to return (default 10)"},
            },
            "required": [],
        },
    },
    {
        "name": "delete_expense",
        "description": "Delete an expense by its ID.",
        "input_schema": {
            "type": "object",
            "properties": {
                "id": {"type": "integer", "description": "The expense ID to delete"},
            },
            "required": ["id"],
        },
    },
]


def run_tool(tool_name, tool_input, user_id):
    today = date.today().isoformat()
    if tool_name == "add_expense":
        exp_id = add_expense(
            user_id,
            tool_input["amount"],
            tool_input["category"],
            tool_input.get("date", today),
            tool_input.get("description", ""),
        )
        return {"status": "success", "id": exp_id, "message": f"Expense of {tool_input['amount']} added under {tool_input['category']}."}

    elif tool_name == "get_expenses_summary":
        date_from = tool_input.get("date_from")
        date_to = tool_input.get("date_to")
        stats = get_summary_stats(user_id, date_from, date_to)
        categories = get_category_breakdown(user_id, date_from, date_to)
        return {"total": stats["total"], "count": stats["count"], "top_category": stats["top_category"], "by_category": categories}

    elif tool_name == "list_expenses":
        limit = tool_input.get("limit", 10)
        expenses = get_recent_transactions(user_id, limit=limit)
        return {"expenses": expenses}

    elif tool_name == "delete_expense":
        expense = get_expense_by_id(tool_input["id"], user_id)
        if not expense:
            return {"status": "error", "message": "Expense not found or does not belong to you."}
        delete_expense_by_id(tool_input["id"], user_id)
        return {"status": "success", "message": f"Expense ID {tool_input['id']} deleted."}

    return {"error": "Unknown tool"}


@app.route("/mcp")
def mcp_page():
    return render_template("mcp.html")


@app.route("/chat")
def chat():
    if not session.get("user_id"):
        return redirect(url_for("login"))
    return render_template("chat.html")


@app.route("/api/chat", methods=["POST"])
def api_chat():
    if not session.get("user_id"):
        return jsonify({"error": "Not logged in"}), 401

    data = request.get_json()
    messages = data.get("messages", [])
    user_id = session["user_id"]
    today = date.today().isoformat()

    system_prompt = f"""You are a helpful AI expense assistant for WatchMyMoney. Today's date is {today}.
You help users track their spending by adding, viewing, and managing expenses.
When a user mentions spending money, always use the add_expense tool.
When asked about spending, summaries, or totals, use get_expenses_summary or list_expenses.
Always confirm what action you took in a friendly, concise way.
Categories available: Food, Transport, Bills, Health, Entertainment, Shopping, Other."""

    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=1000,
        system=system_prompt,
        tools=AI_TOOLS,
        messages=messages,
    )

    tool_results_messages = []
    tool_actions = []

    for block in response.content:
        if block.type == "tool_use":
            result = run_tool(block.name, block.input, user_id)
            tool_actions.append({"tool": block.name, "input": block.input, "result": result})
            tool_results_messages.append({
                "type": "tool_result",
                "tool_use_id": block.id,
                "content": json.dumps(result),
            })

    if tool_results_messages:
        follow_up = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=1000,
            system=system_prompt,
            tools=AI_TOOLS,
            messages=messages + [
                {"role": "assistant", "content": response.content},
                {"role": "user", "content": tool_results_messages},
            ],
        )
        reply = " ".join(b.text for b in follow_up.content if hasattr(b, "text"))
    else:
        reply = " ".join(b.text for b in response.content if hasattr(b, "text"))

    return jsonify({"reply": reply, "tool_actions": tool_actions})


if __name__ == "__main__":
    app.run(debug=True, port=5001)
