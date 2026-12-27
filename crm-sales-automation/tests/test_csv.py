from decimal import Decimal
from app.services.csv_io import export_leads_csv, parse_leads_csv
def test_parse_valid_and_bad_rows():
    text=("title,contact_name,email,source,estimated_value,probability\n"
          "Good lead,Asha,a@example.com,Web,100000,25\n"
          ",No Title,,Web,10,10\n"
          "Bad value,,,Web,not-a-number,10\n"
          "Bad prob,,,Web,10,150\n"
          "Bad source,,,CarrierPigeon,10,10\n")
    rows,errors=parse_leads_csv(text)
    assert len(rows)==1 and rows[0]["estimated_value"]==Decimal("100000")
    assert len(errors)==4
def test_parse_requires_title_header():
    rows,errors=parse_leads_csv("name,email\nX,x@example.com\n")
    assert rows==[] and errors
def test_export_roundtrip_header():
    class L: pass
    lead=L(); lead.id=1; lead.title="T"; lead.contact_name="C"; lead.email="e@example.com"
    lead.phone=None
    from app.models import LeadSource, LeadStage
    lead.source=LeadSource.WEB; lead.stage=LeadStage.NEW
    lead.estimated_value=Decimal("5"); lead.probability=10; lead.owner_id=1
    lead.created_at="2026-01-01"
    out=export_leads_csv([lead])
    assert out.splitlines()[0].startswith("id,title,contact_name")
    assert "Web,New" in out
