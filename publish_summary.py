"""Build the public dashboard from the original Olist archive, without row identifiers."""
import sys
from pathlib import Path
from engine import load, audit

def build(source):
    data, _, held = audit(load(source))
    if len(held):
        raise ValueError("Review held orders before publishing")
    for key, prefix in [(0,"ontime"),(1,"delayed")]:
        data[prefix]=data.review.where(data.late==key)
    data["canceled"]=data.status.eq("canceled")
    summary=data.groupby(["month","region"],as_index=False).agg(
        orders=("order_id","size"),sales=("sales","sum"),priced=("sales","count"),
        timed=("late","count"),late=("late","sum"),canceled=("canceled","sum"),
        good=("ontime","sum"),ngood=("ontime","count"),
        bad=("delayed","sum"),nbad=("delayed","count"))
    summary.to_json(Path(__file__).parent/"docs"/"orders.json",orient="records")

if __name__=="__main__":
    build(Path(sys.argv[1]))
