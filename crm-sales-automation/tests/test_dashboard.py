from app.services.dashboard import compute_kpis
def test_kpi_math():
    k=compute_kpis(total=8,won=1,lost=1,open_value=1535000,won_value=310000,overdue=2,low_stock=1)
    assert k["open_leads"]==6 and k["conversion_rate_pct"]==50.0
    assert k["win_rate_of_total_pct"]==12.5 and k["overdue_follow_ups"]==2
def test_kpi_zero_division_safe():
    k=compute_kpis(0,0,0,0,0,0,0)
    assert k["conversion_rate_pct"]==0.0 and k["win_rate_of_total_pct"]==0.0
