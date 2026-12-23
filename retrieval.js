// Browser implementation of the same BM25 scoring used by server/retrieval.py.
const STOP = new Set("a an the and or of to for in on at is are am be been being can could would should will do does did i me my you your we our it its that this what where when how who which if with about from by as have has had there so please want need get find tell someone before without left take check reset please".split(" "));
export function tokenize(value) {
  return (value.toLowerCase().replaceAll("co-op", "coop").match(/[a-z0-9]+/g) || []).filter(w=>!STOP.has(w)).map(w=>w==="classes"?"class":w.length>5&&w.endsWith("ies")?w.slice(0,-3)+"y":w.length>4&&w.endsWith("s")&&!w.endsWith("ss")?w.slice(0,-1):w);
}
export class BM25 {
  constructor(docs) {
    this.docs = docs;
    this.index = docs.map(doc => {
      const anchors = new Set(tokenize(doc.title+" "+doc.keywords.join(" ")));
      const words = tokenize(doc.title+" "+doc.keywords.join(" ")+" "+doc.answer);
      const counts = new Map();
      words.forEach(w=>counts.set(w,(counts.get(w)||0)+1));
      return {anchors, counts, length:words.length};
    });
    this.avg=this.index.reduce((s,d)=>s+d.length,0)/Math.max(1,docs.length);
    this.df=new Map();
    this.index.forEach(d=>d.counts.forEach((_,w)=>this.df.set(w,(this.df.get(w)||0)+1)));
  }
  search(query,k=3,minScore=2) {
    const terms=[...new Set(tokenize(query))].sort();
    if (!terms.length) return [];
    const idf=t=>Math.log(1+(this.docs.length-this.df.get(t)+.5)/(this.df.get(t)+.5));
    return this.index.flatMap(({anchors,counts,length},i)=>{
      const hits=terms.filter(t=>counts.has(t));
      const score=hits.reduce((s,t)=>s+idf(t)*counts.get(t)*2.5/(counts.get(t)+1.5*(.25+.75*length/this.avg)),0)+1.25*hits.filter(t=>anchors.has(t)).reduce((s,t)=>s+idf(t),0);
      return score>=minScore&&hits.length/terms.length>=.30?[{...this.docs[i],score:Number(score.toFixed(4)),matched_terms:hits}]:[];
    }).sort((a,b)=>b.score-a.score||a.id.localeCompare(b.id)).slice(0,k);
  }
}
export function retrieve(question,index) {
  const start=performance.now(), sources=index.search(question);
  return {question,sources,retrieval_ms:Number((performance.now()-start).toFixed(2)),mode:"retrieval",answer:sources[0]?.answer||"I couldn't find a sufficiently relevant passage in the fictional FAQ. For real university questions, contact the appropriate university office.",abstained:!sources.length,model_metrics:null,notice:null};
}
