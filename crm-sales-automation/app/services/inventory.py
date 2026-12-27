def available(on_hand:int,reserved:int)->int: return on_hand-reserved
def is_low_stock(on_hand:int,reserved:int,reorder_level:int)->bool:
    return available(on_hand,reserved)<=reorder_level
def can_reserve(on_hand:int,reserved:int,qty:int)->bool:
    return qty>0 and available(on_hand,reserved)>=qty
def adjust(on_hand:int,reserved:int,delta:int)->int:
    '''Return new on-hand or raise; stock may not drop below reserved/0.'''
    new=on_hand+delta
    if new<0: raise ValueError("Stock cannot go below zero")
    if new<reserved: raise ValueError("Stock cannot go below reserved quantity")
    return new
def stock_status(on_hand:int,reserved:int,reorder_level:int)->str:
    a=available(on_hand,reserved)
    if a<=0: return "out_of_stock"
    if a<=reorder_level: return "low_stock"
    return "in_stock"
