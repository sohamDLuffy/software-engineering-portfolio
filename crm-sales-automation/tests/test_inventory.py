import pytest
from app.services.inventory import adjust, can_reserve, is_low_stock, stock_status
def test_low_stock_uses_available_not_on_hand():
    assert is_low_stock(on_hand=8,reserved=3,reorder_level=10)      # available 5
    assert not is_low_stock(on_hand=40,reserved=5,reorder_level=10) # available 35
    assert is_low_stock(on_hand=15,reserved=5,reorder_level=10)     # available == level
def test_can_reserve():
    assert can_reserve(40,5,35) and not can_reserve(40,5,36) and not can_reserve(40,5,0)
def test_adjust_guards():
    assert adjust(40,5,10)==50 and adjust(40,5,-35)==5
    with pytest.raises(ValueError): adjust(40,5,-36)   # below reserved
    with pytest.raises(ValueError): adjust(3,0,-4)     # below zero
def test_status():
    assert stock_status(5,5,10)=="out_of_stock"
    assert stock_status(8,3,10)=="low_stock"
    assert stock_status(40,5,10)=="in_stock"
