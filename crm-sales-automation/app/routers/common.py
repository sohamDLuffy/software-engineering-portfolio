import math
def like_pattern(q:str)->str:
    """Substring LIKE pattern with user wildcards escaped: searching for
    '%' or '_' must match those characters literally, not everything."""
    esc=q.replace("\\","\\\\").replace("%","\\%").replace("_","\\_")
    return f"%{esc}%"
def page_params(page:int,page_size:int)->tuple[int,int]:
    return max(page,1), min(max(page_size,1),100)
def paginate(items:list,total:int,page:int,page_size:int)->dict:
    return {"items":items,"total":total,"page":page,"page_size":page_size,
            "pages":math.ceil(total/page_size) if total else 0}
