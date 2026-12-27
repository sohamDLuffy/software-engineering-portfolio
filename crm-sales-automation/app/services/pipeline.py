'''Lead pipeline rules: New -> Contacted -> Qualified -> Proposal ->
Negotiation -> Won/Lost. Forward moves may skip at most... no: exactly one
step forward (keeps funnel data honest), any open stage -> Lost, Won/Lost
are terminal, backward one step allowed for correction (not from terminal).
'''
from ..models import LeadStage
OPEN=[LeadStage.NEW,LeadStage.CONTACTED,LeadStage.QUALIFIED,LeadStage.PROPOSAL,LeadStage.NEGOTIATION]
ALLOWED:dict[LeadStage,set[LeadStage]]={}
for i,s in enumerate(OPEN):
    nxt={LeadStage.LOST}
    if i+1<len(OPEN): nxt.add(OPEN[i+1])
    else: nxt.add(LeadStage.WON)
    if i>0: nxt.add(OPEN[i-1])          # one-step correction backwards
    ALLOWED[s]=nxt
ALLOWED[LeadStage.WON]=set(); ALLOWED[LeadStage.LOST]=set()
# Sensible default win-probability per stage (used when caller omits it)
STAGE_PROBABILITY={LeadStage.NEW:10,LeadStage.CONTACTED:25,LeadStage.QUALIFIED:45,
                   LeadStage.PROPOSAL:65,LeadStage.NEGOTIATION:85,
                   LeadStage.WON:100,LeadStage.LOST:0}

def can_transition(frm:LeadStage,to:LeadStage)->bool: return to in ALLOWED.get(frm,set())
def validate_transition(frm:LeadStage,to:LeadStage,lost_reason:str|None=None)->None:
    if frm==to: raise ValueError(f"Lead is already in stage {frm.value}")
    if not can_transition(frm,to):
        allowed=", ".join(sorted(s.value for s in ALLOWED[frm])) or "none (terminal stage)"
        raise ValueError(f"Invalid transition {frm.value} -> {to.value}. Allowed: {allowed}")
    if to==LeadStage.LOST and not (lost_reason and lost_reason.strip()):
        raise ValueError("lost_reason is required when moving a lead to Lost")
def is_terminal(stage:LeadStage)->bool: return stage in (LeadStage.WON,LeadStage.LOST)
