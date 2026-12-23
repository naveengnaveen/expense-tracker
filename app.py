
from flask import Flask, request, redirect, render_template_string, Response
import sqlite3
import csv
import io
from datetime import date

app = Flask(__name__)

DATABASE = "expenses.db"

CATEGORIES = [
    "Food", "Travel", "Shopping", "Bills",
    "Education", "Health", "Entertainment", "Others"
]


# ---------------- DATABASE ----------------

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def create_table():
    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            amount REAL NOT NULL,
            category TEXT NOT NULL,
            expense_date TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()


# ---------------- DASHBOARD ----------------

@app.route("/")
def home():
    conn = get_db()

    today = date.today()
    current_month = today.strftime("%Y-%m")

    # Total expenses
    total = conn.execute(
        "SELECT COALESCE(SUM(amount), 0) FROM expenses"
    ).fetchone()[0]

    # Current month expenses
    monthly_total = conn.execute("""
        SELECT COALESCE(SUM(amount), 0)
        FROM expenses
        WHERE strftime('%Y-%m', expense_date) = ?
    """, (current_month,)).fetchone()[0]

    # Total transactions
    transaction_count = conn.execute(
        "SELECT COUNT(*) FROM expenses"
    ).fetchone()[0]

    # Highest spending category
    top_category = conn.execute("""
        SELECT category, SUM(amount) AS total
        FROM expenses
        GROUP BY category
        ORDER BY total DESC
        LIMIT 1
    """).fetchone()

    top_category_name = top_category["category"] if top_category else "None"

    # Category-wise summary
    category_summary = conn.execute("""
        SELECT category, SUM(amount) AS total
        FROM expenses
        GROUP BY category
        ORDER BY total DESC
    """).fetchall()

    # Monthly summary
    monthly_summary = conn.execute("""
        SELECT strftime('%Y-%m', expense_date) AS month,
               SUM(amount) AS total
        FROM expenses
        GROUP BY month
        ORDER BY month
    """).fetchall()

    # Search and category filter
    search = request.args.get("search", "").strip()
    selected_category = request.args.get("category", "")

    query = "SELECT * FROM expenses WHERE 1=1"
    params = []

    if search:
        query += " AND title LIKE ?"
        params.append("%" + search + "%")

    if selected_category in CATEGORIES:
        query += " AND category = ?"
        params.append(selected_category)

    query += " ORDER BY expense_date DESC, id DESC"

    expenses = conn.execute(query, params).fetchall()

    conn.close()

    return render_template_string(
        HTML,
        total=total,
        monthly_total=monthly_total,
        transaction_count=transaction_count,
        top_category=top_category_name,
        category_summary=category_summary,
        monthly_summary=monthly_summary,
        expenses=expenses,
        categories=CATEGORIES,
        search=search,
        selected_category=selected_category,
        today=today.isoformat()
    )


# ---------------- ADD EXPENSE ----------------

@app.route("/add", methods=["POST"])
def add_expense():

    title = request.form.get("title", "").strip()
    amount = request.form.get("amount", "")
    category = request.form.get("category", "")
    expense_date = request.form.get("expense_date", "")

    try:
        amount = float(amount)

        if (
            not title
            or amount <= 0
            or category not in CATEGORIES
            or not expense_date
        ):
            return "Invalid expense details", 400

        date.fromisoformat(expense_date)

        conn = get_db()

        conn.execute("""
            INSERT INTO expenses (title, amount, category, expense_date)
            VALUES (?, ?, ?, ?)
        """, (title, amount, category, expense_date))

        conn.commit()
        conn.close()

        return redirect("/")

    except ValueError:
        return "Please enter valid expense details", 400


# ---------------- EDIT EXPENSE ----------------

@app.route("/edit/<int:id>", methods=["GET", "POST"])
def edit_expense(id):

    conn = get_db()

    expense = conn.execute(
        "SELECT * FROM expenses WHERE id = ?", (id,)
    ).fetchone()

    if expense is None:
        conn.close()
        return "Expense not found", 404

    if request.method == "POST":

        title = request.form.get("title", "").strip()
        amount = request.form.get("amount", "")
        category = request.form.get("category", "")
        expense_date = request.form.get("expense_date", "")

        try:
            amount = float(amount)

            if (
                not title
                or amount <= 0
                or category not in CATEGORIES
                or not expense_date
            ):
                raise ValueError

            date.fromisoformat(expense_date)

            conn.execute("""
                UPDATE expenses
                SET title = ?, amount = ?, category = ?, expense_date = ?
                WHERE id = ?
            """, (title, amount, category, expense_date, id))

            conn.commit()
            conn.close()

            return redirect("/")

        except ValueError:
            conn.close()
            return "Please enter valid expense details", 400

    conn.close()

    return render_template_string(
        EDIT_HTML,
        expense=expense,
        categories=CATEGORIES
    )


# ---------------- DELETE EXPENSE ----------------

@app.route("/delete/<int:id>", methods=["POST"])
def delete_expense(id):

    conn = get_db()

    conn.execute(
        "DELETE FROM expenses WHERE id = ?", (id,)
    )

    conn.commit()
    conn.close()

    return redirect("/")


# ---------------- EXPORT CSV ----------------

@app.route("/export")
def export_csv():

    conn = get_db()

    expenses = conn.execute("""
        SELECT id, title, amount, category, expense_date
        FROM expenses
        ORDER BY expense_date DESC
    """).fetchall()

    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "ID", "Title", "Amount", "Category", "Date"
    ])

    for expense in expenses:
        writer.writerow([
            expense["id"],
            expense["title"],
            expense["amount"],
            expense["category"],
            expense["expense_date"]
        ])

    return Response(
        "\ufeff" + output.getvalue(),
        mimetype="text/csv",
        headers={
            "Content-Disposition":
            "attachment; filename=expenses.csv"
        }
    )


# ---------------- DASHBOARD HTML ----------------

HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Expense Tracker</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <link rel="stylesheet"
          href="{{ url_for('static', filename='style.css') }}">

    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
</head>

<body>

<div class="layout">

    <aside class="sidebar">
        <h2>Expense<span>Track</span></h2>

        <nav>
            <a href="/" class="active">▦ Dashboard</a>
            <a href="#add-expense">＋ Add Expense</a>
            <a href="#expenses">☷ All Expenses</a>
            <a href="#reports">▤ Reports</a>
            <a href="/export">⇩ Export CSV</a>
        </nav>

        <div class="sidebar-footer">
            Personal Finance Manager
        </div>
    </aside>


    <main class="main-content">

        <header class="topbar">
            <div>
                <h1>Dashboard</h1>
                <p>Welcome! Manage your daily expenses.</p>
            </div>

            <div class="today">
                {{ today }}
            </div>
        </header>


        <!-- SUMMARY CARDS -->

        <section class="summary-cards">

            <div class="stat-card blue">
                <p>Total Expenses</p>
                <h2>₹{{ "%.2f"|format(total) }}</h2>
                <span>All transactions</span>
            </div>

            <div class="stat-card green">
                <p>This Month</p>
                <h2>₹{{ "%.2f"|format(monthly_total) }}</h2>
                <span>Current month spending</span>
            </div>

            <div class="stat-card orange">
                <p>Total Transactions</p>
                <h2>{{ transaction_count }}</h2>
                <span>Recorded expenses</span>
            </div>

            <div class="stat-card purple">
                <p>Top Category</p>
                <h2>{{ top_category }}</h2>
                <span>Highest spending</span>
            </div>

        </section>


        <!-- ADD EXPENSE -->

        <section class="panel" id="add-expense">

            <div class="section-heading">
                <div>
                    <h2>Add New Expense</h2>
                    <p>Enter your expense details below.</p>
                </div>
            </div>

            <form action="/add" method="POST"
                  id="expenseForm" class="expense-form">

                <div class="form-group">
                    <label>Expense Title</label>
                    <input type="text" name="title"
                           placeholder="Example: Grocery Shopping"
                           maxlength="100" required>
                </div>

                <div class="form-group">
                    <label>Amount (₹)</label>
                    <input type="number" name="amount"
                           placeholder="Enter amount"
                           min="0.01" step="0.01" required>
                </div>

                <div class="form-group">
                    <label>Category</label>
                    <select name="category" required>
                        <option value="">Select Category</option>
                        {% for category in categories %}
                        <option value="{{ category }}">
                            {{ category }}
                        </option>
                        {% endfor %}
                    </select>
                </div>

                <div class="form-group">
                    <label>Expense Date</label>
                    <input type="date" name="expense_date"
                           value="{{ today }}" required>
                </div>

                <button type="submit" class="primary-btn">
                    + Add Expense
                </button>

            </form>

        </section>


        <!-- CHARTS -->

        <section class="charts-section" id="reports">

            <div class="panel chart-panel">
                <h2>Category-wise Expenses</h2>
                <p>Spending distribution by category.</p>
                <div class="chart-container">
                    <canvas id="categoryChart"></canvas>
                </div>
            </div>

            <div class="panel chart-panel">
                <h2>Monthly Expenses</h2>
                <p>Monthly spending overview.</p>
                <div class="chart-container">
                    <canvas id="monthlyChart"></canvas>
                </div>
            </div>

        </section>


        <!-- CATEGORY SUMMARY -->

        <section class="panel">

            <h2>Category Summary</h2>

            <div class="table-wrapper">
                <table>
                    <thead>
                        <tr>
                            <th>Category</th>
                            <th>Total Amount</th>
                            <th>Percentage</th>
                        </tr>
                    </thead>

                    <tbody>
                    {% for item in category_summary %}
                        <tr>
                            <td>{{ item.category }}</td>
                            <td>₹{{ "%.2f"|format(item.total) }}</td>
                            <td>
                                {% if total > 0 %}
                                    {{ "%.1f"|format(item.total / total * 100) }}%
                                {% else %}
                                    0%
                                {% endif %}
                            </td>
                        </tr>
                    {% else %}
                        <tr>
                            <td colspan="3">No expenses available.</td>
                        </tr>
                    {% endfor %}
                    </tbody>
                </table>
            </div>

        </section>


        <!-- MONTHLY SUMMARY -->

        <section class="panel">

            <h2>Monthly Summary</h2>

            <div class="table-wrapper">
                <table>
                    <thead>
                        <tr>
                            <th>Month</th>
                            <th>Total Spending</th>
                        </tr>
                    </thead>

                    <tbody>
                    {% for item in monthly_summary %}
                        <tr>
                            <td>{{ item.month }}</td>
                            <td>₹{{ "%.2f"|format(item.total) }}</td>
                        </tr>
                    {% else %}
                        <tr>
                            <td colspan="2">No monthly data available.</td>
                        </tr>
                    {% endfor %}
                    </tbody>
                </table>
            </div>

        </section>


        <!-- ALL EXPENSES -->

        <section class="panel" id="expenses">

            <div class="section-heading">
                <div>
                    <h2>Recent Transactions</h2>
                    <p>View and manage your expenses.</p>
                </div>

                <a href="/export" class="export-btn">
                    Export CSV
                </a>
            </div>


            <form method="GET" action="/" class="filter-form">

                <input type="text" name="search"
                       placeholder="Search expense title..."
                       value="{{ search }}">

                <select name="category">
                    <option value="">All Categories</option>

                    {% for category in categories %}
                    <option value="{{ category }}"
                        {% if selected_category == category %}
                            selected
                        {% endif %}>
                        {{ category }}
                    </option>
                    {% endfor %}
                </select>

                <button type="submit" class="primary-btn">
                    Search / Filter
                </button>

                <a href="/" class="reset-btn">Reset</a>

            </form>


            <div class="table-wrapper">
                <table>
                    <thead>
                        <tr>
                            <th>Date</th>
                            <th>Title</th>
                            <th>Category</th>
                            <th>Amount</th>
                            <th>Actions</th>
                        </tr>
                    </thead>

                    <tbody>
                    {% for expense in expenses %}
                        <tr>
                            <td>{{ expense.expense_date }}</td>
                            <td>{{ expense.title }}</td>
                            <td>
                                <span class="category-tag">
                                    {{ expense.category }}
                                </span>
                            </td>
                            <td class="amount">
                                ₹{{ "%.2f"|format(expense.amount) }}
                            </td>
                            <td>
                                <div class="actions">

                                    <a class="edit-btn"
                                       href="/edit/{{ expense.id }}">
                                        Edit
                                    </a>

                                    <form action="/delete/{{ expense.id }}"
                                          method="POST"
                                          class="delete-form">

                                        <button type="submit"
                                                class="delete-btn">
                                            Delete
                                        </button>

                                    </form>

                                </div>
                            </td>
                        </tr>
                    {% else %}
                        <tr>
                            <td colspan="5" class="empty">
                                No expenses found.
                            </td>
                        </tr>
                    {% endfor %}
                    </tbody>
                </table>
            </div>

        </section>

        <footer>
            Expense Tracker | Personal Finance Management
        </footer>

    </main>

</div>


<script>
    const categoryLabels = {{ category_summary | map(attribute='category') | list | tojson }};
    const categoryValues = {{ category_summary | map(attribute='total') | list | tojson }};

    const monthlyLabels = {{ monthly_summary | map(attribute='month') | list | tojson }};
    const monthlyValues = {{ monthly_summary | map(attribute='total') | list | tojson }};
</script>

<script src="{{ url_for('static', filename='script.js') }}"></script>

</body>
</html>
"""


# ---------------- EDIT PAGE HTML ----------------

EDIT_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Edit Expense</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <link rel="stylesheet"
          href="{{ url_for('static', filename='style.css') }}">
</head>

<body>

<div class="edit-container">

    <div class="panel">
        <h1>Edit Expense</h1>
        <p>Update your expense information.</p>

        <form method="POST" id="editForm">

            <div class="form-group">
                <label>Expense Title</label>
                <input type="text" name="title"
                       value="{{ expense.title }}"
                       maxlength="100" required>
            </div>

            <div class="form-group">
                <label>Amount (₹)</label>
                <input type="number" name="amount"
                       value="{{ expense.amount }}"
                       min="0.01" step="0.01" required>
            </div>

            <div class="form-group">
                <label>Category</label>
                <select name="category" required>
                    {% for category in categories %}
                    <option value="{{ category }}"
                        {% if expense.category == category %}
                            selected
                        {% endif %}>
                        {{ category }}
                    </option>
                    {% endfor %}
                </select>
            </div>

            <div class="form-group">
                <label>Expense Date</label>
                <input type="date" name="expense_date"
                       value="{{ expense.expense_date }}" required>
            </div>

            <button type="submit" class="primary-btn">
                Update Expense
            </button>

            <a href="/" class="reset-btn">Cancel</a>

        </form>
    </div>

</div>

<script src="{{ url_for('static', filename='script.js') }}"></script>

</body>
</html>
"""


# ---------------- START APPLICATION ----------------

if __name__ == "__main__":
    create_table()
    app.run(host="0.0.0.0", port=5000, debug=True)
