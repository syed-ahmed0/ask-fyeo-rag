"""Measure an actual, separately running local llama.cpp model. No synthetic timings."""
import argparse
import json
from pathlib import Path
from statistics import median
from server.retrieval import BM25, load_documents
from server.generation import LocalModel

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-label",required=True,help="Record the actual model or quantization used")
    parser.add_argument("--url",default="http://127.0.0.1:8080/v1")
    parser.add_argument("--model",default="local-model")
    parser.add_argument("--runs",type=int,default=3)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    if not 1<=args.runs<=100:parser.error("--runs must be 1–100")
    index=BM25(load_documents())
    llm=LocalModel(args.url,args.model)
    questions=["How can I register for my classes?","What if a course is full?","Where can I find co-op advising?"]
    rows=[]
    for question in questions:
        sources=index.search(question)
        for run in range(args.runs):
            measured=llm.generate(question,sources)
            rows.append({"query":question,"run":run+1,"sources":[s["id"] for s in sources],**measured})
    result={"model_label":args.model_label,"endpoint":args.url,"runs":rows,"median_latency_ms":median(r["latency_ms"] for r in rows)}
    rates=[r["generation_tokens_per_second"] for r in rows if r["generation_tokens_per_second"] is not None]
    result["median_generation_tokens_per_second"]=median(rates) if rates else None
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(f"Recorded {len(rows)} actual responses to {args.out}")
    print("Median request latency (ms):",result["median_latency_ms"])
    print("Median server-reported generation tokens/s:",result["median_generation_tokens_per_second"])

if __name__=="__main__":main()
