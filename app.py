"""Web entry point for Vercel."""
import hmac, os
from flask import Flask, Response, request
import core

app = Flask(__name__)

def same(a, b): return hmac.compare_digest(a.encode(), b.encode())

@app.get("/")
def dashboard():
    password = os.getenv("ADMIN_PASSWORD")
    if not password or (os.getenv("VERCEL") and not os.getenv("DATABASE_URL")):
        return "SeedCheck is running. Set ADMIN_PASSWORD and DATABASE_URL, then redeploy.", 503
    auth = request.authorization
    if not auth or auth.username != "admin" or not same(auth.password or "", password):
        return Response("Login needed", 401, {"WWW-Authenticate": 'Basic realm="SeedCheck"'})
    c = core.db()
    page = "<h1>SeedCheck</h1><p>A flag means <b>investigate</b>, not proof of bad seed.</p>"
    page += core.table(["Brand", "Batch", "Farms", "Watered", "Poor", "Review?"],
        [[r["brand"], r["batch"], r["farms"], r["watered"], r["poor"], "YES" if r["flag"] else ""] for r in core.batches(c)])
    rows = c.execute("select id,phone,brand,batch,county,planted,score,water,reported from planting where planted is not null order by id desc").fetchall()
    page += "<h2>Evidence records</h2>" + core.table(["ID","Phone","Brand","Batch","County","Planted","Out of 10","Water","Reported"], [list(r) for r in rows])
    log = c.execute("select phone,at,way,body from msg order by at desc limit 500").fetchall()
    page += "<h2>Message log</h2>" + core.table(["Phone","Time","Way","Message"], [list(r) for r in log])
    c.close()
    return page

@app.post("/sms/<secret>")
def sms(secret):
    if not os.getenv("SMS_SECRET") or not same(secret, os.environ["SMS_SECRET"]): return "", 404
    phone, text = request.form.get("from", ""), request.form.get("text", "")
    if not phone: return "", 400
    c = core.db(); answer = core.handle(c, phone, text); c.commit()
    try: core.send(c, phone, answer)
    except OSError as e: print("Send failed:", e)
    c.commit(); c.close()
    return "ok"

@app.get("/cron")
def cron():
    key = os.getenv("CRON_SECRET")
    if not key or not same(request.headers.get("Authorization", ""), "Bearer " + key): return "", 401
    c = core.db(); core.remind(c); c.commit(); c.close()
    return "ok"
