"""SeedCheck: SMS germination reports by seed batch. Standard library only."""
import base64, datetime as dt, html, os, sqlite3, sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlencode
from urllib.request import Request, urlopen

DB = os.getenv("DB", "seedcheck.db")
T = {  # edit or translate the messages here
 "consent": "SeedCheck records your phone number, seed and results to find poor batches. Reply YES to join. Text STOP any time to delete your data.",
 "brand": "Which seed company and variety? e.g. Kenya Seed H614",
 "batch": "Type the batch/lot number on the packet. Keep the packet and receipt.",
 "county": "Which county is the farm in?",
 "date": "When did you plant? Reply TODAY or day/month, e.g. 15/03",
 "done": "Saved. We will ask you about 10 days after planting. Text NEW to add another seed.",
 "score": "SeedCheck: for your {brand} batch {batch}, out of every 10 seeds, how many came up? Reply 0 to 10.",
 "water": "Was there enough rain or water after planting? Reply YES or NO.",
 "thanks": "Thank you. Your report is saved.",
 "idle": "Text NEW to record seed you planted, or STOP to delete your data.",
 "stop": "Your data has been deleted.",
}

def db():
    c = sqlite3.connect(DB); c.row_factory = sqlite3.Row
    c.executescript("""
    create table if not exists farmer(phone text primary key, state text, pid int);
    create table if not exists planting(id integer primary key, phone text, brand text, batch text,
      county text, planted text, asked int default 0, score int, water text, reported text);
    create table if not exists msg(phone text, at text, way text, body text);""")
    return c

def log(c, phone, way, body):
    c.execute("insert into msg values(?,?,?,?)", (phone, dt.datetime.now().isoformat(" ", "seconds"), way, body))

def send(c, phone, text):
    key = os.getenv("AT_API_KEY")
    if key:
        user = os.getenv("AT_USERNAME", "sandbox")
        host = "api.sandbox.africastalking.com" if user == "sandbox" else "api.africastalking.com"
        data = urlencode({"username": user, "to": phone, "message": text}).encode()
        urlopen(Request(f"https://{host}/version1/messaging", data,
                        {"apiKey": key, "Accept": "application/json"}), timeout=20).read()
    else:
        print(f"[SMS to {phone}] {text}")
    log(c, phone, "out", text)

def parse_date(s, today):
    if s.upper() == "TODAY": return today
    try:
        d, m = map(int, s.split("/")[:2])
        x = dt.date(today.year, m, d)
        return x if x <= today else x.replace(year=today.year - 1)
    except ValueError:
        return None

def handle(c, phone, text, today=None):
    today = today or dt.date.today()
    text = " ".join(text.split())[:100]; up = text.upper()
    if up == "STOP":
        for t in ("farmer", "planting", "msg"): c.execute(f"delete from {t} where phone=?", (phone,))
        return T["stop"]
    log(c, phone, "in", text)
    f = c.execute("select * from farmer where phone=?", (phone,)).fetchone()
    if not f:
        c.execute("insert into farmer values(?, 'consent', null)", (phone,)); return T["consent"]
    state, pid = f["state"], f["pid"]
    def go(s, p=pid): c.execute("update farmer set state=?, pid=? where phone=?", (s, p, phone))
    def put(col, v): c.execute(f"update planting set {col}=? where id=?", (v, pid))
    if (state == "consent" and up == "YES") or (state != "consent" and up == "NEW"):
        c.execute("delete from planting where phone=? and planted is null", (phone,))
        go("brand", c.execute("insert into planting(phone) values(?)", (phone,)).lastrowid); return T["brand"]
    if state == "consent": return T["consent"]
    if not text: return T.get(state, T["idle"])
    if state == "brand": put("brand", up); go("batch"); return T["batch"]
    if state == "batch": put("batch", up.replace(" ", "")); go("county"); return T["county"]
    if state == "county": put("county", up); go("date"); return T["date"]
    if state == "date":
        d = parse_date(text, today)
        if not d: return T["date"]
        put("planted", d.isoformat()); go("idle"); return T["done"]
    if state == "score":
        if not (up.isdecimal() and int(up) <= 10):
            p = c.execute("select * from planting where id=?", (pid,)).fetchone()
            return T["score"].format(**dict(p))
        put("score", int(up)); go("water"); return T["water"]
    if state == "water":
        if up not in ("YES", "NO"): return T["water"]
        put("water", up); put("reported", today.isoformat()); go("idle"); return T["thanks"]
    return T["idle"]

def remind(c, today=None):
    cutoff = ((today or dt.date.today()) - dt.timedelta(days=10)).isoformat()
    for p in c.execute("""select p.* from planting p join farmer f on f.phone=p.phone
            where f.state='idle' and asked=0 and planted<=? order by planted""", (cutoff,)).fetchall():
        # one open question per farmer
        if c.execute("select state from farmer where phone=?", (p["phone"],)).fetchone()[0] != "idle": continue
        send(c, p["phone"], T["score"].format(**dict(p)))
        c.execute("update planting set asked=1 where id=?", (p["id"],))
        c.execute("update farmer set state='score', pid=? where phone=?", (p["id"], p["phone"]))
        c.commit()

def batches(c):
    """Flag for HUMAN REVIEW: 3+ watered farms with 5/10 or less, and at least half of watered farms."""
    rows = c.execute("""select brand, batch, count(distinct phone) farms,
      count(distinct case when water='YES' then phone end) watered,
      count(distinct case when water='YES' and score<=5 then phone end) poor
      from planting where reported is not null group by brand, batch""").fetchall()
    return sorted(({**dict(r), "flag": r["poor"] >= 3 and r["poor"] * 2 >= r["watered"]} for r in rows),
                  key=lambda r: (not r["flag"], -r["poor"]))

def table(head, rows):
    cell = lambda tag, r: "<tr>" + "".join(f"<{tag}>{html.escape(str(v))}</{tag}>" for v in r) + "</tr>"
    return "<table border=1 cellpadding=6>" + cell("th", head) + "".join(cell("td", r) for r in rows) + "</table>"

class Web(BaseHTTPRequestHandler):
    def reply(self, code, body="", headers=()):
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        for h in headers: self.send_header(*h)
        self.end_headers(); self.wfile.write(body.encode())

    def do_POST(self):
        if self.path != "/sms/" + os.environ["SMS_SECRET"]: return self.reply(404)
        form = parse_qs(self.rfile.read(int(self.headers.get("Content-Length", 0))).decode())
        phone, text = form.get("from", [""])[0], form.get("text", [""])[0]
        if not phone: return self.reply(400)
        c = db(); answer = handle(c, phone, text); c.commit()
        try: send(c, phone, answer)
        except OSError as e: print("Send failed:", e)
        c.commit(); c.close(); self.reply(200, "ok")

    def do_GET(self):
        want = "Basic " + base64.b64encode(f"admin:{os.environ['ADMIN_PASSWORD']}".encode()).decode()
        if self.headers.get("Authorization") != want:
            return self.reply(401, "Login needed", [("WWW-Authenticate", 'Basic realm="SeedCheck"')])
        c = db()
        page = "<h1>SeedCheck</h1><p>A flag means <b>investigate</b>, not proof of bad seed.</p>"
        page += table(["Brand", "Batch", "Farms", "Watered", "Poor", "Review?"],
            [[r["brand"], r["batch"], r["farms"], r["watered"], r["poor"], "YES" if r["flag"] else ""] for r in batches(c)])
        rows = c.execute("select id,phone,brand,batch,county,planted,score,water,reported from planting where planted is not null order by id desc").fetchall()
        page += "<h2>Evidence records</h2>" + table(["ID","Phone","Brand","Batch","County","Planted","Out of 10","Water","Reported"], [list(r) for r in rows])
        page += "<h2>Message log</h2>" + table(["Phone","Time","Way","Message"], [list(r) for r in c.execute("select * from msg order by at desc limit 500")])
        c.close(); self.reply(200, page)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "serve"
    if cmd == "serve":
        missing = [k for k in ("SMS_SECRET", "ADMIN_PASSWORD") if not os.getenv(k)]
        if missing: sys.exit("Set " + ", ".join(missing))
        print("Listening on port 8000"); HTTPServer(("", 8000), Web).serve_forever()
    c = db()
    if cmd == "remind": remind(c)
    elif cmd == "chat":
        print("Type as a farmer. Ctrl+C to quit. 'day10' sends due questions.")
        while True:
            s = input("> ")
            if s == "day10": remind(c, dt.date.today() + dt.timedelta(days=10))
            else: print(handle(c, "+254700000000", s))
            c.commit()
    c.commit()
