'''CSV import/export for leads — the automation that cuts manual re-entry.
Import is forgiving per-row: valid rows import, bad rows are reported.'''
import csv, io
from decimal import Decimal, InvalidOperation
from ..models import LeadSource

EXPORT_FIELDS=["id","title","contact_name","email","phone","source","stage",
               "estimated_value","probability","owner_id","created_at"]
IMPORT_FIELDS=["title","contact_name","email","phone","source","estimated_value","probability"]

def parse_leads_csv(text:str)->tuple[list[dict],list[str]]:
    rows,errors=[],[]
    reader=csv.DictReader(io.StringIO(text))
    if not reader.fieldnames or "title" not in [f.strip().lower() for f in reader.fieldnames]:
        return [],["CSV header must include at least: title"]
    for lineno,raw in enumerate(reader,start=2):
        row={(k or "").strip().lower():(v or "").strip() for k,v in raw.items()}
        if not any(row.values()): continue
        if not row.get("title"): errors.append(f"line {lineno}: title is required"); continue
        try: value=Decimal(row.get("estimated_value") or "0")
        except InvalidOperation: errors.append(f"line {lineno}: estimated_value not a number"); continue
        if value<0: errors.append(f"line {lineno}: estimated_value must be >= 0"); continue
        try: prob=int(row.get("probability") or 10)
        except ValueError: errors.append(f"line {lineno}: probability not an integer"); continue
        if not 0<=prob<=100: errors.append(f"line {lineno}: probability must be 0-100"); continue
        src=row.get("source") or "Web"
        try: source=LeadSource(src)
        except ValueError:
            errors.append(f"line {lineno}: unknown source {src!r}"); continue
        rows.append({"title":row["title"],"contact_name":row.get("contact_name") or None,
                     "email":row.get("email") or None,"phone":row.get("phone") or None,
                     "source":source,"estimated_value":value,"probability":prob})
    return rows,errors

def export_leads_csv(leads)->str:
    out=io.StringIO(); w=csv.DictWriter(out,fieldnames=EXPORT_FIELDS); w.writeheader()
    for l in leads:
        w.writerow({f:(getattr(l,f).value if hasattr(getattr(l,f,None),"value")
                       else getattr(l,f,"")) for f in EXPORT_FIELDS})
    return out.getvalue()
