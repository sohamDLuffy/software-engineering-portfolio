import pytest
from app.models import LeadStage as S
from app.services.pipeline import can_transition, validate_transition

def test_forward_path():
    path=[S.NEW,S.CONTACTED,S.QUALIFIED,S.PROPOSAL,S.NEGOTIATION,S.WON]
    for a,b in zip(path,path[1:]): assert can_transition(a,b)
def test_cannot_skip_stages():
    assert not can_transition(S.NEW,S.QUALIFIED)
    assert not can_transition(S.NEW,S.WON)
    with pytest.raises(ValueError): validate_transition(S.NEW,S.PROPOSAL)
def test_lost_from_any_open_stage_needs_reason():
    for s in [S.NEW,S.CONTACTED,S.QUALIFIED,S.PROPOSAL,S.NEGOTIATION]:
        assert can_transition(s,S.LOST)
    with pytest.raises(ValueError): validate_transition(S.QUALIFIED,S.LOST)
    validate_transition(S.QUALIFIED,S.LOST,"Budget deferred")  # ok with reason
def test_terminal_stages():
    assert not can_transition(S.WON,S.NEW)
    assert not can_transition(S.LOST,S.CONTACTED)
def test_one_step_back_correction():
    assert can_transition(S.PROPOSAL,S.QUALIFIED)
    assert not can_transition(S.PROPOSAL,S.NEW)
def test_same_stage_rejected():
    with pytest.raises(ValueError): validate_transition(S.NEW,S.NEW)
