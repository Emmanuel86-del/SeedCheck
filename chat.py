"""Try SeedCheck on your computer: python chat.py"""
import datetime as dt, core
c = core.db()
print("Type as a farmer. 'day10' sends the follow-up. Ctrl+C quits.")
while True:
    s = input("> ")
    if s == "day10": core.remind(c, dt.date.today() + dt.timedelta(days=10))
    else: print(core.handle(c, "+254700000000", s))
    c.commit()
