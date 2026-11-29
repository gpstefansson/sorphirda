#!/usr/bin/env python3
"""Fetch Hafnarfjörður garbage pickup dates for a street and write an .ics file."""
import json, sys, urllib.parse, urllib.request, datetime as dt
from dateutil.rrule import rrulestr

STREET = sys.argv[1] if len(sys.argv) > 1 else "virkisás"
OUT = sys.argv[2] if len(sys.argv) > 2 else "sorphirda.ics"
URL = "https://hafnarfjordur.is/wp-json/avista/get-calendar-events/?search_street=" + urllib.parse.quote(STREET)

data = json.load(urllib.request.urlopen(URL, timeout=30))
days = {}  # date -> set of labels
for ev in data.get("events", []):
    if ev.get("type") != "garbage-collection":
        continue
    r = ev["rrule"]
    parts = [f"FREQ={r['freq'].upper()}", f"INTERVAL={r.get('interval', 1)}"]
    if r.get("until"): parts.append("UNTIL=" + r["until"].replace("-", ""))
    if r.get("count"): parts.append(f"COUNT={r['count']}")
    if r.get("byweekday"): parts.append("BYDAY=" + ",".join(d.upper() for d in r["byweekday"]))
    start = dt.datetime.strptime(r["dtstart"], "%Y-%m-%d")
    label = ev["extendedProps"]["trash_types"]["label"]
    for d in rrulestr(";".join(parts), dtstart=start):
        days.setdefault(d.date(), set()).add(label)

today = dt.date.today()
upcoming = sorted(d for d in days if d >= today)
for d in upcoming[:6]:
    print(d, ", ".join(sorted(days[d])))

stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//sorphirda//IS", "X-WR-CALNAME:Sorphirða " + STREET]
for d in sorted(days):
    if d < today - dt.timedelta(days=60):
        continue
    nxt = d + dt.timedelta(days=1)
    lines += ["BEGIN:VEVENT", f"UID:sorp-{STREET}-{d:%Y%m%d}@hafnarfjordur", f"DTSTAMP:{stamp}",
              f"DTSTART;VALUE=DATE:{d:%Y%m%d}", f"DTEND;VALUE=DATE:{nxt:%Y%m%d}",
              "SUMMARY:Sorphirða: " + ", ".join(sorted(days[d])),
              "BEGIN:VALARM", "TRIGGER:-PT12H", "ACTION:DISPLAY", "DESCRIPTION:Sorphirða á morgun", "END:VALARM",
              "END:VEVENT"]
lines.append("END:VCALENDAR")
open(OUT, "w").write("\r\n".join(lines) + "\r\n")
print(f"Wrote {OUT}")
