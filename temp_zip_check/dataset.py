#!/usr/bin/env python3
# dataset.py  (cleaning script)
# Place this file in the project root (same level as the data/ folder).
# Run: python dataset.py
#
# Produces: data/clean_test.csv

import re
import csv
from pathlib import Path

ROOT = Path('.')
RAW = ROOT / 'data' / 'test.csv'        # input - make sure your raw file is named test.csv
OUT = ROOT / 'data' / 'clean_test.csv'  # output cleaned file

if not RAW.exists():
    raise SystemExit(f"Input file not found: {RAW}. Put the original raw CSV at this path.")

# Regexes to detect date and email tokens
date_email_re = re.compile(r',\s*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})\s*,\s*([^,\s]+@[^,\s]+)\s*$')
loose_date_email_re = re.compile(r'(\d{1,2}[/-]\d{1,2}[/-]\d{2,4}).*?([^@\s,]+@[^@\s,]+)')
email_re = re.compile(r'[^@\s,]+@[^@\s,]+\.[^@\s,]+')
date_re = re.compile(r'\d{1,2}[/-]\d{1,2}[/-]\d{2,4}')

def clean_line_artifacts(s: str) -> str:
    """Remove common email-dump artifacts and normalize whitespace."""
    if s is None:
        return ''
    # replace quoted-printable artifacts
    s = s.replace('=20', ' ')
    s = s.replace('=01', '')
    # remove soft line break markers often from quoted-printable
    s = s.replace('=\n', ' ')
    s = s.replace('\r', '')
    # strip BOM if present
    s = s.lstrip('\ufeff')
    # collapse multiple spaces
    s = re.sub(r'[ \t]{2,}', ' ', s)
    return s.rstrip('\n')

# Read raw lines with fallback encodings
raw_lines = None
for enc in ('utf-8', 'latin-1', 'cp1252'):
    try:
        with RAW.open('r', encoding=enc, errors='replace') as f:
            raw_lines = f.readlines()
        break
    except Exception:
        raw_lines = None
if raw_lines is None:
    raise SystemExit("Could not read input file with available encodings.")

lines = [clean_line_artifacts(l) for l in raw_lines]

# Step 1: break into record blocks using heuristics
records = []
buffer = []

for ln in lines:
    stripped = ln.strip()
    # treat obvious separator lines as boundaries
    if stripped and all(ch in '*~-_' or ch.isspace() for ch in stripped):
        if buffer:
            records.append('\n'.join(buffer))
            buffer = []
        continue

    # If the line ends with ",<date>,<email>" it's likely end of a record
    if date_email_re.search(ln):
        buffer.append(ln)
        records.append('\n'.join(buffer))
        buffer = []
        continue

    # Looser: if it contains both a date-like token and an email, consider it an end
    if loose_date_email_re.search(ln):
        buffer.append(ln)
        records.append('\n'.join(buffer))
        buffer = []
        continue

    # Otherwise accumulate
    buffer.append(ln)

# flush last buffer
if buffer:
    records.append('\n'.join(buffer))
    buffer = []

print(f"Detected {len(records)} record blocks (best-effort parsing).")

# Step 2: parse each record block into subject, body, date, from
out_rows = []
for rec in records:
    # Keep a copy where internal newlines are marked so csv parsing doesn't join them mistakenly
    single_line = rec.replace('\n', ' <NL> ')
    # try CSV parse (handles quoted fields) as first attempt
    parsed = None
    try:
        rdr = csv.reader([single_line])
        parsed = next(rdr)
    except Exception:
        parsed = None

    subject = ''
    body = ''
    date = ''
    sender = ''

    if parsed and len(parsed) >= 3:
        # heuristic mapping
        # find index of first email-like field
        email_idx = next((i for i,v in enumerate(parsed) if email_re.search(v)), None)
        date_idx = next((i for i,v in enumerate(parsed) if date_re.search(v)), None)

        # subject: usually first element
        subject = parsed[0].strip()
        # sender and date if found
        if email_idx is not None:
            sender = parsed[email_idx].strip()
        if date_idx is not None:
            date = parsed[date_idx].strip()
        # body: everything between subject and the earliest of (date_idx, email_idx) or the remaining fields
        stop_idx = None
        for idx in (date_idx, email_idx):
            if idx is not None:
                stop_idx = idx
                break
        if stop_idx is None:
            candidate = parsed[1:]
        else:
            candidate = parsed[1:stop_idx]
        body = ' '.join([c.strip() for c in candidate if c.strip()])
        body = body.replace(' <NL> ', '\n')
    else:
        # fallback: extract date+email using regex at end
        m = date_email_re.search(rec)
        if m:
            date = m.group(1).strip()
            sender = m.group(2).strip()
            prefix = rec[:m.start()].strip()
            # try split prefix on first comma
            if ',' in prefix:
                first_comma = prefix.find(',')
                subject = prefix[:first_comma].strip().strip('" ')
                body = prefix[first_comma+1:].strip().strip('" ')
            else:
                parts = prefix.split('\n', 1)
                subject = parts[0].strip().strip('" ')
                body = parts[1].strip() if len(parts) > 1 else ''
                body = body.replace(' <NL> ', '\n')
        else:
            # last resort: whole thing becomes body
            subject = ''
            body = rec.replace(' <NL> ', '\n')

    # Final cleanup
    subject = subject.replace('"', '').strip()
    body = body.strip()
    date = date.strip()
    sender = sender.strip()

    if not subject:
        subject = "(No Subject)"

    out_rows.append({
        'subject': subject,
        'body': body,
        'date': date,
        'from': sender
    })

# Write cleaned CSV
OUT.parent.mkdir(parents=True, exist_ok=True)
with OUT.open('w', encoding='utf-8', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=['subject','body','date','from'])
    writer.writeheader()
    for r in out_rows:
        writer.writerow(r)

print(f"Wrote cleaned file: {OUT}  (rows: {len(out_rows)})")
print("Sample rows written:")
for r in out_rows[:6]:
    print(" -", (r['subject'][:80] if r['subject'] else '(No Subject)'), "| date:", r['date'] or '(none)', "| from:", r['from'] or '(none)')
