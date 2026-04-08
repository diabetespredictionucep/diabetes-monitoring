import requests
import sqlite3
import time
import re

URL = "http://www.iotclouddata.com/26log/api/get_logs.php?device=206&page=1"

headers = {
    "User-Agent": "Mozilla/5.0"
}

conn = sqlite3.connect("database.db")
cursor = conn.cursor()

# Create table
cursor.execute("""
CREATE TABLE IF NOT EXISTS readings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    time TEXT UNIQUE,
    temperature TEXT,
    pulse TEXT,
    glucose TEXT
)
""")

conn.commit()

# ✅ Correct pattern (very important fix)
pattern = r"\[(.*?)\]\s*Temp:(\d+\.?\d*)_HB:(\d+)_BG:(\d+)"

while True:

    try:

        response = requests.get(URL, headers=headers)

        data = response.text

        matches = re.findall(pattern, data)

        for match in matches:

            time_val = match[0]
            temp = match[1]
            pulse = match[2]
            glucose = match[3]

            # Debug print (you can remove later)
            print("Row:", time_val, temp, pulse, glucose)

            try:

                cursor.execute("""
                INSERT INTO readings
                (time, temperature, pulse, glucose)
                VALUES (?, ?, ?, ?)
                """,
                (time_val, temp, pulse, glucose))

            except sqlite3.IntegrityError:
                pass

        conn.commit()

        print("Data Updated")

    except Exception as e:

        print("Error:", e)

    time.sleep(10)