import re
import csv
from pathlib import Path

ROOT = Path('.')
RAW = ROOT / 'data' / 'test.csv'       
OUT = ROOT / 'data' / 'clean_test.csv'  

if not RAW.exists():
    raise SystemExit(f"Input file not found: {RAW}. Put the original raw CSV at this path.")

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

records = []
buffer = []

for ln in lines:
    stripped = ln.strip()
 
    if stripped and all(ch in '*~-_' or ch.isspace() for ch in stripped):
        if buffer:
            records.append('\n'.join(buffer))
            buffer = []
        continue

    if date_email_re.search(ln):
        buffer.append(ln)
        records.append('\n'.join(buffer))
        buffer = []
        continue

    if loose_date_email_re.search(ln):
        buffer.append(ln)
        records.append('\n'.join(buffer))
        buffer = []
        continue

    buffer.append(ln)

if buffer:
    records.append('\n'.join(buffer))
    buffer = []

print(f"Detected {len(records)} record blocks (best-effort parsing).")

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
        email_idx = next((i for i,v in enumerate(parsed) if email_re.search(v)), None)
        date_idx = next((i for i,v in enumerate(parsed) if date_re.search(v)), None)

        subject = parsed[0].strip()
        if email_idx is not None:
            sender = parsed[email_idx].strip()
        if date_idx is not None:
            date = parsed[date_idx].strip()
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
                body = body.replace(' <NL> ', '\n')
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
for r in out_rows[:6]:
    print(" -", (r['subject'][:80] if r['subject'] else '(No Subject)'), "| date:", r['date'] or '(none)', "| from:", r['from'] or '(none)')
