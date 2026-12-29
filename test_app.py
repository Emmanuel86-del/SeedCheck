import datetime as dt, os
os.environ["DB"] = ":memory:"; os.environ.pop("AT_API_KEY", None)
import core as app
c = app.db(); day = dt.date(2027, 3, 1)
for i, score in enumerate([2, 3, 4]):
    p = f"+25470000000{i}"
    for m in ["hi", "yes", "Demo H1", "AB 12", "Nakuru", "today"]: app.handle(c, p, m, day)
app.remind(c, day + dt.timedelta(days=9))
assert not c.execute("select 1 from msg where way='out'").fetchone()
app.remind(c, day + dt.timedelta(days=10))
for i, score in enumerate([2, 3, 4]):
    p = f"+25470000000{i}"
    app.handle(c, p, str(score)); app.handle(c, p, "yes")
r = app.batches(c)[0]
assert r["batch"] == "AB12" and r["poor"] == 3 and r["flag"]
app.handle(c, "+254700000000", "STOP")
assert not app.batches(c)[0]["flag"]
print("ALL TESTS PASSED")
