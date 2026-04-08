from flask import Flask, jsonify, render_template_string, send_file
import sqlite3
import io

from openpyxl import Workbook
from reportlab.platypus import SimpleDocTemplate, Table

app = Flask(__name__)

# ----------------------------
# DATABASE FUNCTION
# ----------------------------

def get_db():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    return conn


# ----------------------------
# SIMPLE PREDICTION LOGIC
# ----------------------------

def predict(glucose):

    try:
        g = float(glucose)

        if g > 180:
            return "HIGH RISK"

        elif g > 140:
            return "PRE DIABETIC"

        else:
            return "NORMAL"

    except:
        return "UNKNOWN"


# ----------------------------
# DASHBOARD PAGE
# ----------------------------

@app.route("/")
def dashboard():
    return render_template_string(DASHBOARD_HTML)


# ----------------------------
# API: READINGS
# ----------------------------

@app.route("/api/readings")
def api_readings():

    conn = get_db()

    rows = conn.execute("""
    SELECT * FROM readings
    ORDER BY id DESC
    LIMIT 50
    """).fetchall()

    data = []

    for row in rows:

        pred = predict(row["glucose"])

        data.append({
            "timestamp": row["time"],
            "temperature": row["temperature"],
            "pulse": row["pulse"],
            "glucose": row["glucose"],
            "prediction": pred
        })

    conn.close()

    return jsonify(data)


# ----------------------------
# API: CURRENT VALUES
# ----------------------------

@app.route("/api/stats")
def api_stats():

    conn = get_db()

    latest = conn.execute("""
    SELECT * FROM readings
    ORDER BY id DESC
    LIMIT 1
    """).fetchone()

    total = conn.execute("""
    SELECT COUNT(*) FROM readings
    """).fetchone()[0]

    if latest:

        stats = {

            "total": total,
            "glucose": latest["glucose"],
            "pulse": latest["pulse"],
            "temperature": latest["temperature"]

        }

    else:

        stats = {
            "total": 0,
            "glucose": "--",
            "pulse": "--",
            "temperature": "--"
        }

    conn.close()

    return jsonify(stats)


# ----------------------------
# DOWNLOAD EXCEL
# ----------------------------

@app.route("/download/excel")
def download_excel():

    conn = get_db()

    rows = conn.execute("""
    SELECT * FROM readings
    ORDER BY id DESC
    """).fetchall()

    wb = Workbook()
    ws = wb.active

    ws.append([
        "Time",
        "Glucose",
        "Pulse",
        "Temperature"
    ])

    for row in rows:

        ws.append([
            row["time"],
            row["glucose"],
            row["pulse"],
            row["temperature"]
        ])

    file_stream = io.BytesIO()

    wb.save(file_stream)

    file_stream.seek(0)

    conn.close()

    return send_file(
        file_stream,
        as_attachment=True,
        download_name="health_readings.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )


# ----------------------------
# DOWNLOAD PDF
# ----------------------------

@app.route("/download/pdf")
def download_pdf():

    conn = get_db()

    rows = conn.execute("""
    SELECT * FROM readings
    ORDER BY id DESC
    """).fetchall()

    data = [
        ["Time", "Glucose", "Pulse", "Temperature"]
    ]

    for row in rows:

        data.append([
            row["time"],
            row["glucose"],
            row["pulse"],
            row["temperature"]
        ])

    buffer = io.BytesIO()

    pdf = SimpleDocTemplate(buffer)

    table = Table(data)

    pdf.build([table])

    buffer.seek(0)

    conn.close()

    return send_file(
        buffer,
        as_attachment=True,
        download_name="health_readings.pdf",
        mimetype="application/pdf"
    )


# ----------------------------
# HTML DASHBOARD UI
# ----------------------------

DASHBOARD_HTML = """

<!DOCTYPE html>
<html>

<head>

<title>IoT Diabetes Dashboard</title>

<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>

<style>

body {
font-family: Arial;
background:#0d1b2a;
color:white;
margin:0;
}

header {
background:#1F4E79;
padding:15px;
font-size:20px;
}

/* ADMIN PANEL */

.admin-box {

background:#13293d;
margin:15px;
padding:15px;

border-radius:10px;

border-left:5px solid #64b5f6;

}

.admin-box h3 {

margin-top:0;
color:#64b5f6;

}

.button-area {
padding:15px;
}

button {
padding:10px 15px;
margin-right:10px;
border:none;
border-radius:6px;
cursor:pointer;
font-weight:bold;
}

.card-area {
display:flex;
gap:15px;
padding:15px;
flex-wrap:wrap;
}

.card {
background:#1a2a3a;
padding:15px;
border-radius:10px;
min-width:150px;
}

.card h2 {
margin:0;
color:#64b5f6;
}

.graph-box {
width:95%;
margin:auto;
background:#1a2a3a;
padding:15px;
border-radius:10px;
}

table {
width:95%;
margin:15px;
border-collapse:collapse;
background:#1a2a3a;
}

th {
background:#1F4E79;
padding:10px;
}

td {
padding:8px;
border-top:1px solid #2c3e50;
}

.badge {
padding:4px 10px;
border-radius:20px;
font-size:12px;
}

.NORMAL {
background:green;
}

.DIABETIC {
background:red;
}

.PRE {
background:orange;
}

</style>

</head>

<body>

<header>
IoT Diabetes Monitoring Dashboard
</header>

<!-- ADMIN PANEL -->

<div class="admin-box">

<h3>System Admin Panel</h3>

<p>
<b>Guide:</b> Dr.G.Nivetha
</p>

<p>
<b>Developers:</b><br>
Gokulraj<br>
Rajapandiyan<br>
Gopi<br>
Vigneshwara
</p>

</div>

<div class="button-area">

<button onclick="downloadExcel()">
Download Excel
</button>

<button onclick="downloadPDF()">
Download PDF
</button>

</div>

<div class="card-area">

<div class="card">
Total
<h2 id="sTotal">0</h2>
</div>

<div class="card">
Glucose
<h2 id="sGlucose">0</h2>
</div>

<div class="card">
Pulse
<h2 id="sPulse">0</h2>
</div>

<div class="card">
Temperature
<h2 id="sTemp">0</h2>
</div>

</div>

<div class="graph-box">

<canvas id="healthChart"></canvas>

</div>

<table>

<thead>

<tr>
<th>Time</th>
<th>Glucose</th>
<th>Pulse</th>
<th>Temperature</th>
<th>Prediction</th>
</tr>

</thead>

<tbody id="tbody">

</tbody>

</table>

<script>

let chart;

function downloadExcel(){
window.location.href="/download/excel";
}

function downloadPDF(){
window.location.href="/download/pdf";
}

function badgeClass(pred){

if(pred.includes("HIGH"))
return "DIABETIC";

if(pred.includes("PRE"))
return "PRE";

return "NORMAL";

}

async function refresh(){

const [rRes,sRes] =
await Promise.all([
fetch("/api/readings"),
fetch("/api/stats")
]);

const readings = await rRes.json();
const stats = await sRes.json();

/* Cards */

document.getElementById("sTotal").textContent =
stats.total;

document.getElementById("sGlucose").textContent =
stats.glucose;

document.getElementById("sPulse").textContent =
stats.pulse;

document.getElementById("sTemp").textContent =
stats.temperature;

/* Table */

const tbody =
document.getElementById("tbody");

tbody.innerHTML =
readings.map(r => `

<tr>

<td>${r.timestamp}</td>

<td>${r.glucose}</td>

<td>${r.pulse}</td>

<td>${r.temperature}</td>

<td>
<span class="badge
${badgeClass(r.prediction)}">
${r.prediction}
</span>
</td>

</tr>

`).join("");

/* Graph */

const times =
readings.map(r => r.timestamp.slice(11,19)).reverse();

const glucose =
readings.map(r => r.glucose).reverse();

const pulse =
readings.map(r => r.pulse).reverse();

const temp =
readings.map(r => r.temperature).reverse();

if(chart){
chart.destroy();
}

const ctx =
document.getElementById("healthChart");

chart = new Chart(ctx, {

type:"line",

data:{
labels:times,

datasets:[

{
label:"Glucose",
data:glucose
},

{
label:"Pulse",
data:pulse
},

{
label:"Temperature",
data:temp
}

]

},

options:{
responsive:true
}

});

}

refresh();

setInterval(refresh,5000);

</script>

</body>

</html>

"""

# ----------------------------

if __name__ == "__main__":
    app.run(debug=True)