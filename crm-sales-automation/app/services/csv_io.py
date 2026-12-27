'''CSV import/export for leads — the automation that cuts manual re-entry.
Import is forgiving per-row: valid rows import, bad rows are reported.
Export -> import round-trips title/contact/email/phone/source/stage/
estimated_value/probability/customer_id/owner_id/lost_reason (id and
created_at are regenerated on import). Importing a stage is a bulk-load /
migration path, so it does not go through pipeline transition validation,
but a Lost lead still requires a lost_reason.'''
import csv, io
from decimal import Decimal, InvalidOperation
from ..models import LeadSource, LeadStage
from .pipeline import STAGE_PROBABILITY

EXPORT_FIELDS=["id","title","contact_name","email","phone","source","stage",
               "estimated_value","probability","owner_id","created_at",
               "customer_id","lost_reason"]
IMPORT_FIELDS=["title","contact_name","email","phone","source","stage",
               "estimated_value","probability","customer_id","owner_id","lost_reason"]

def _enum_ci(enum_cls, raw:str):
    """Case-insensitive enum lookup ('web'/'WON'/'walkin' all accepted)."""
    want=raw.strip().lower().replace(" ","").replace("_","").replace("-","")
    for m in enum_cls:
        if m.value.lower().replace(" ","")==want or m.name.lower().replace("_","")==want:
            return m
    raise ValueError(raw)

def parse_leads_csv(text:str)->tuple[list[dict],list[str]]:
    rows,errors=[],[]
    reader=csv.DictReader(io.StringIO(text.lstrip("\ufeff")))
    if not reader.fieldnames or "title" not in [f.strip().lower() for f in reader.fieldnames if f]:
        return [],["CSV header must include at least: title"]
    for lineno,raw in enumerate(reader,start=2):
        row={(k or "").strip().lower():(v or "").strip() for k,v in raw.items() if k}
        if not any(row.values()): continue
        if not row.get("title"): errors.append(f"line {lineno}: title is required"); continue
        if len(row["title"])>200:
            errors.append(f"line {lineno}: title exceeds 200 characters"); continue
        try: value=Decimal(row.get("estimated_value") or "0")
        except InvalidOperation:
            errors.append(f"line {lineno}: estimated_value not a number"); continue
        # Decimal('NaN') comparisons raise and Decimal('Infinity') passes
        # >= 0 — both used to poison the DB / 500. Reject non-finite.
        if not value.is_finite():
            errors.append(f"line {lineno}: estimated_value must be a finite number"); continue
        if value<0: errors.append(f"line {lineno}: estimated_value must be >= 0"); continue
        try: stage=_enum_ci(LeadStage,row["stage"]) if row.get("stage") else LeadStage.NEW
        except ValueError:
            errors.append(f"line {lineno}: unknown stage {row.get('stage')!r}"); continue
        lost_reason=row.get("lost_reason") or None
        if stage==LeadStage.LOST and not lost_reason:
            errors.append(f"line {lineno}: lost_reason is required for stage Lost"); continue
        if row.get("probability"):
            try: prob=int(row["probability"])
            except ValueError:
                errors.append(f"line {lineno}: probability not an integer"); continue
            if not 0<=prob<=100:
                errors.append(f"line {lineno}: probability must be 0-100"); continue
        else:
            prob=STAGE_PROBABILITY[stage]  # stage default, not a flat 10
        try: source=_enum_ci(LeadSource,row["source"]) if row.get("source") else LeadSource.WEB
        except ValueError:
            errors.append(f"line {lineno}: unknown source {row.get('source')!r}"); continue
        ids={}; bad_id=False
        for field in ("customer_id","owner_id"):
            if row.get(field):
                try: ids[field]=int(row[field])
                except ValueError:
                    errors.append(f"line {lineno}: {field} not an integer"); bad_id=True
            else: ids[field]=None
        if bad_id: continue
        rows.append({"_line":lineno,"title":row["title"],
                     "contact_name":row.get("contact_name") or None,
                     "email":row.get("email") or None,"phone":row.get("phone") or None,
                     "source":source,"stage":stage,"lost_reason":lost_reason,
                     "estimated_value":value,"probability":prob,**ids})
    return rows,errors

def export_leads_csv(leads)->str:
    out=io.StringIO(); w=csv.DictWriter(out,fieldnames=EXPORT_FIELDS); w.writeheader()
    for l in leads:
        w.writerow({f:(getattr(l,f).value if hasattr(getattr(l,f,None),"value")
                       else getattr(l,f,"")) for f in EXPORT_FIELDS})
    return out.getvalue()
