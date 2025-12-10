import re
import csv
from pathlib import Path

ROOT = Path('.')
RAW = ROOT / 'data' / 'test.csv'
OUT = ROOT / 'data' / 'clean_test.csv'

if not RAW.exists():
    raise SystemExit(f"Input file not found: {RAW}. Put the original raw CSV at this path.")

date_email_re = re.compile(r',\s*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})\s*,\s*([^,\s]+@[^,\s]+)\s*$')
date_email_re2 = re.compile(r'(\d{1,2}[/-]\d{1,2}[/-]\d{2,4}).*?([^@\s,]+@[^@\s,]+)')

def clean_line_artifacts(s: str) -> str:
    # remove common quoted-printable artifacts =20, =01, soft line breaks =\n etc.
    s = s.replace('=20', ' ')
    s = s.replace('=01', '')
    # remove any residual weird ascii representations often seen in mail dumps
    s = s.replace('\r','').rstrip('\n')
    # Normalize weird multiple spaces
    s = re.sub(r'\s+\=', ' =', s)
    s = re.sub(r'\s{2,}', ' ', s)
    return s

# read raw file lines
with RAW.open('r', encoding='utf-8', errors='replace') as f:
    raw_lines = f.readlines()

# Pre-clean each line quickly
lines = [clean_line_artifacts(l) for l in raw_lines]

records = []
buffer = []  

for i, line in enumerate(lines):
    ln = line.strip('\n')
    if set(ln.strip()) <= set('*~- '):
        if buffer:
            records.append('\n'.join(buffer))
            buffer = []
        continue


    if date_email_re.search(ln):
        buffer.append(ln)
        records.append('\n'.join(buffer))
        buffer = []
        continue

    if date_email_re2.search(ln):
      
        buffer.append(ln)
        records.append('\n'.join(buffer))
        buffer = []
        continue
    buffer.append(ln)

if buffer:
    records.append('\n'.join(buffer))
    buffer = []

print(f"Detected {len(records)} record blocks (best-effort).")

out_rows = []
for rec in records:
    single_line = rec.replace('\n', ' <NL> ')  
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
        email_idx = None
        date_idx = None
        for idx, val in enumerate(parsed[::-1], 1):
            v = val.strip()
            if re.search(r'[^@\s]+@[^@\s]+', v):
                email_idx = len(parsed) - idx
                break
        for idx, val in enumerate(parsed):
            if re.search(r'\d{1,2}[/-]\d{1,2}[/-]\d{2,4}', val):
                date_idx = idx
                break

        if email_idx is not None:
            sender = parsed[email_idx].strip()
        if date_idx is not None:
            date = parsed[date_idx].strip()
        subject = parsed[0].strip()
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
        m = date_email_re.search(rec)
        if m:
            date = m.group(1).strip()
            sender = m.group(2).strip()
            prefix = rec[:m.start()].strip()
   
            if ',' in prefix:
                first_comma = prefix.find(',')
                subject = prefix[:first_comma].strip().strip('" ')
                body = prefix[first_comma+1:].strip().strip('" ')
            else:
            
                parts = prefix.split('\n', 1)
                subject = parts[0].strip().strip('" ')
                body = parts[1].strip() if len(parts) > 1 else ''
        else:
           
            subject = ''
            body = rec.replace(' <NL> ', '\n')

 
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

OUT.parent.mkdir(parents=True, exist_ok=True)
with OUT.open('w', encoding='utf-8', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=['subject','body','date','from'])
    writer.writeheader()
    for r in out_rows:
        writer.writerow(r)

print(f"Wrote cleaned file: {OUT}  (rows: {len(out_rows)})")
print("Sample rows written:")
for r in out_rows[:5]:
    print(" -", r['subject'][:80], "| date:", r['date'], "| from:", r['from'])
