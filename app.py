from flask import Flask, render_template, request, redirect
import mysql.connector
import requests
import os

app = Flask(__name__)

# -------------------------
# Database Connection (Safe for GitHub / Render)
# -------------------------
port = os.environ.get("DB_PORT")
if port is not None:
    port = int(port)
else:
    port = 3306

db = mysql.connector.connect(
    host=os.environ.get("DB_HOST"),
    port=port,
    user=os.environ.get("DB_USER"),
    password=os.environ.get("DB_PASS"),
    database=os.environ.get("DB_NAME")
)

def get_cursor():
    """Return a buffered cursor for safe use in routes."""
    return db.cursor(buffered=True)

# -------------------------
# Paystack Config
# -------------------------
PAYSTACK_SECRET_KEY = os.environ.get("PAYSTACK_SECRET_KEY")
PAYSTACK_INITIALIZE_URL = "https://api.paystack.co/transaction/initialize"
CALLBACK_URL = os.environ.get("CALLBACK_URL")

# -------------------------
# Routes
# -------------------------

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/input', methods=['GET', 'POST'])
def input_page():
    if request.method == 'POST':
        ingredients = request.form.get("ingredients").lower()
        with get_cursor() as cursor:
            cursor.execute("SELECT name, ingredients, instructions FROM recipes")
            all_recipes = cursor.fetchall()
        matched = [
            {"name": r[0], "ingredients": r[1], "instructions": r[2]}
            for r in all_recipes
            if all(ing.strip() in r[1].lower() for ing in ingredients.split(","))
        ]
        return render_template("results.html", recipes=matched, search=ingredients)
    return render_template('input.html')

@app.route('/add', methods=['GET', 'POST'])
def add_recipe():
    if request.method == 'POST':
        name = request.form.get("name")
        ingredients = request.form.get("ingredients")
        instructions = request.form.get("instructions")
        tags = request.form.get("tags")
        with get_cursor() as cursor:
            cursor.execute(
                "INSERT INTO recipes (name, ingredients, instructions, tags) VALUES (%s,%s,%s,%s)",
                (name, ingredients, instructions, tags)
            )
            db.commit()
        return "✅ Recipe added successfully! <a href='/input'>Go back</a>"
    return render_template('add.html')

@app.route('/pay', methods=['GET', 'POST'])
def pay():
    if request.method == 'POST':
        email = request.form.get("email")
        amount = request.form.get("amount")
        amount_in_kobo = int(amount) * 100
        headers = {"Authorization": f"Bearer {PAYSTACK_SECRET_KEY}", "Content-Type": "application/json"}
        payload = {"email": email, "amount": amount_in_kobo, "currency": "KES", "callback_url": CALLBACK_URL}
        r = requests.post(PAYSTACK_INITIALIZE_URL, json=payload, headers=headers)
        res = r.json()
        if res.get("status"):
            return redirect(res["data"]["authorization_url"])
        return f"❌ Payment failed: {res}"
    return render_template("pay.html")

@app.route('/payment_callback')
def payment_callback():
    return "✅ Payment completed! (check your Paystack dashboard for confirmation)"

@app.route('/about')
def about():
    return render_template('about.html')

# -------------------------
# Run app
# -------------------------
if __name__ == '__main__':
    app.run(debug=True)
