"""Evaluate deterministic retrieval using the included development question set."""
import json
from server.retrieval import BM25, load_documents, ROOT

def evaluate():
    cases=json.loads((ROOT/"tests/evaluation.json").read_text())
    index=BM25(load_documents())
    rows=[]
    for case in cases:
        ids=[doc["id"] for doc in index.search(case["query"])]
        expected=case["expected"]
        rank=ids.index(expected)+1 if expected in ids else None
        rows.append({**case,"retrieved":ids,"rank":rank})
    positive=[r for r in rows if r["expected"] is not None]
    negative=[r for r in rows if r["expected"] is None]
    return {"total":len(rows),"answerable":len(positive),"unsupported":len(negative),
            "top1_correct":sum(r["rank"]==1 for r in positive),
            "recall_at_3_correct":sum(r["rank"] is not None for r in positive),
            "mrr_at_3":round(sum(1/r["rank"] for r in positive if r["rank"])/len(positive),4),
            "unsupported_abstained":sum(not r["retrieved"] for r in negative),
            "cases":rows}

if __name__=="__main__":
    result=evaluate()
    print(json.dumps({k:v for k,v in result.items() if k!="cases"},indent=2))
    for r in result["cases"]:
        if (r["retrieved"][0] if r["retrieved"] else None)!=r["expected"]:
            print("Miss:",r["query"],"| expected:",r["expected"],"| retrieved:",r["retrieved"])
