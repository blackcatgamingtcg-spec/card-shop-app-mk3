from flask import Flask, request, jsonify, render_template
import sqlite3
import requests
from bs4 import BeautifulSoup

app = Flask(__name__)

DB = "cards.db"

def init_db():
    conn = sqlite3.connect(DB)
    c = conn.cursor()

    c.execute("""
    CREATE TABLE IF NOT EXISTS cards (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        game TEXT,
        set_name TEXT
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS inventory (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        card_id INTEGER,
        quantity INTEGER,
        condition TEXT,
        market_price REAL,
        buy_price REAL
    )
    """)

    conn.commit()
    conn.close()

init_db()

def get_magic_card(name):
    url = f"https://api.scryfall.com/cards/named?exact={name}"
    r = requests.get(url)
    if r.status_code != 200:
        return None
    d = r.json()
    return {"name": d["name"], "set": d["set_name"], "game": "magic"}

def get_pokemon_card(name):
    url = f"https://api.pokemontcg.io/v2/cards?q=name:{name}"
    r = requests.get(url)
    if r.status_code != 200:
        return None
    d = r.json()
    if not d["data"]:
        return None
    card = d["data"][0]
    return {"name": card["name"], "set": card["set"]["name"], "game": "pokemon"}

def get_ebay_price(name):
    try:
        url = f"https://www.ebay.com/sch/i.html?_nkw={name}&LH_Sold=1&LH_Complete=1"
        html = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}).text
        soup = BeautifulSoup(html, "html.parser")

        prices = []
        for item in soup.select(".s-item__price"):
            text = item.text.replace("$", "").split()[0]
            try:
                prices.append(float(text))
            except:
                pass

        if prices:
            return round(sum(prices[:10]) / len(prices[:10]), 2)
    except:
        pass

    return 0

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/lookup")
def lookup():
    name = request.args.get("name")

    conn = sqlite3.connect(DB)
    c = conn.cursor()

    c.execute("SELECT * FROM cards WHERE name LIKE ?", ('%' + name + '%',))
    row = c.fetchone()

    if row:
        return jsonify({
            "id": row[0],
            "name": row[1],
            "game": row[2],
            "set": row[3],
            "market_price": get_ebay_price(row[1])
        })

    card = get_magic_card(name) or get_pokemon_card(name)

    if not card:
        return jsonify({"error": "Not found"})

    price = get_ebay_price(name)

    c.execute("INSERT INTO cards (name, game, set_name) VALUES (?, ?, ?)",
              (card["name"], card["game"], card["set"]))
    conn.commit()

    card_id = c.lastrowid

    return jsonify({
        "id": card_id,
        **card,
        "market_price": price
    })

@app.route("/add_inventory", methods=["POST"])
def add_inventory():
    data = request.json

    conn = sqlite3.connect(DB)
    c = conn.cursor()

    c.execute("""
        INSERT INTO inventory (card_id, quantity, condition, market_price, buy_price)
        VALUES (?, ?, ?, ?, ?)
    """, (
        data["card_id"],
        data["quantity"],
        data["condition"],
        data["market_price"],
        data["buy_price"]
    ))

    conn.commit()
    return {"status": "ok"}

@app.route("/inventory")
def inventory():
    conn = sqlite3.connect(DB)
    c = conn.cursor()

    c.execute("""
        SELECT cards.name, inventory.quantity, inventory.condition,
               inventory.market_price, inventory.buy_price
        FROM inventory
        JOIN cards ON inventory.card_id = cards.id
    """)

    return jsonify(c.fetchall())

if __name__ == "__main__":
    app.run(debug=True)
