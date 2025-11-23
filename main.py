import os
import sqlite3
from flask import Flask, request, jsonify, send_from_directory

app = Flask(__name__)

# Get the directory of the current script
script_dir = os.path.dirname(os.path.abspath(__file__))
# The persistent disk on Render will be mounted at '/data'.
DATABASE_PATH = '/data/bins.db'

def get_db_connection():
    """Establishes a connection to the SQLite database on the persistent disk."""
    if not os.path.exists(DATABASE_PATH):
        raise FileNotFoundError("Database file has not been uploaded to the disk at /data/bins.db yet.")
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/bina')
def bina_lookup():
    """Looks up BIN information in the local SQLite database."""
    bin_param = request.args.get('bin', '')

    if not bin_param or not bin_param.isdigit() or len(bin_param) < 6:
        return jsonify({"error": "A valid BIN with at least 6 digits is required"}), 400

    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        for i in range(6, 2, -1):
            prefix = bin_param[:i]
            cursor.execute("SELECT * FROM bins WHERE bin = ? LIMIT 1", (prefix,))
            row = cursor.fetchone()

            if row:
                row_dict = dict(row)
                matched_bin = {
                    "bin": row_dict.get('bin'),
                    "country": row_dict.get('country'),
                    "scheme": row_dict.get('scheme'),
                    "type": row_dict.get('type'),
                    "brand": row_dict.get('brand'),
                    "emoji": row_dict.get('emoji'),
                    "bank": {"name": row_dict.get('bank_name') or 'UNKNOWN'}
                }
                conn.close()
                return jsonify(matched_bin)
        
        conn.close()
        # If no match, return unknown
        brand = check_card_brand(bin_param) # Need to define this helper function
        unknown_bin = {
            'bin': bin_param[:6], 'country': '', 'scheme': brand,
            'type': '', 'brand': brand, 'emoji': '🏳',
            'bank': {'name': 'UNKNOWN'}
        }
        return jsonify(unknown_bin)

    except FileNotFoundError as e:
        return jsonify({"error": str(e)}), 500
    except Exception as e:
        return jsonify({"error": f"An internal error occurred: {e}"}), 500

def check_card_brand(bin_str):
    """Determines the card brand from the first digit of the BIN."""
    if not bin_str: return 'Unknown'
    first_digit = bin_str[0]
    if first_digit == '3': return 'American Express'
    elif first_digit == '4': return 'Visa'
    elif first_digit == '5': return 'MasterCard'
    elif first_digit == '6': return 'Discover'
    else: return 'Unknown'

@app.route('/')
def index():
    """Serves the index.html file from the root directory."""
    return send_from_directory(script_dir, 'index.html')
