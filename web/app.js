import {BM25,retrieve} from "./retrieval.js";
const $=id=>document.getElementById(id);
const examples=["How can I register for my classes?","What if a course is full?","Where can I find co-op advising?","How can I get academic advising?"];
const apiMode=new URLSearchParams(location.search).get("mode")==="api";
let index, busy=false, ready=false;
function node(tag,text,cls) {
  const el=document.createElement(tag);
  if(text!==undefined) el.textContent=text;
  if(cls)el.className=cls;
  return el;
}
const fill=q=>{$("question").value=q;$("question").focus();};
for(const q of examples){
  const b=node("button",q,"example");b.type="button";b.addEventListener("click",()=>fill(q));$("examples").append(b);
  const c=node("button",q);c.type="button";c.append(node("span","↗"));c.addEventListener("click",()=>fill(q));$("quick").append(c);
}
function showEvidence(result) {
  $("sources").replaceChildren();
  $("evidence-meta").replaceChildren(node("b",result.sources.length?result.sources.length+" matching passage"+(result.sources.length===1?"":"s"):"No sufficiently relevant passage"),node("small","Retrieval: "+result.retrieval_ms+" ms · Scores rank matches, not confidence."));
  for(const source of result.sources){
    const card=node("article",undefined,"source");
    const label=node("div",undefined,"source-label");
    label.append(node("span",source.id),node("span","Score "+source.score));
    card.append(label,node("h3",source.title),node("p",source.answer),node("small",source.source));
    $("sources").append(card);
  }
}
function message(type,text){
  const box=node("article",undefined,"message "+type);
  if(type==="assistant")box.append(node("div","✳  AskFYEO","message-header"));
  box.append(node("p",text));$("conversation").append(box);
  $("conversation").scrollTop=$("conversation").scrollHeight;
  return box;
}
async function ask(q){
  if(!ready||busy)return;
  busy=true;$("send").disabled=true;$("new-chat").disabled=true;$("welcome").hidden=true;
  message("user",q);$("question").value="";
  const pending=message("assistant","Searching the knowledge base…");
  try{
    let result;
    if(apiMode){
      const response=await fetch("/api/ask",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({question:q})});
      if(!response.ok)throw Error("The local server could not answer.");
      result=await response.json();
    }else result=retrieve(q,index);
    pending.querySelector("p").textContent=result.answer;
    if(result.notice)pending.append(node("p",result.notice,"notice"));
    const meta=node("div",undefined,"answer-meta");
    meta.append(node("span",result.mode==="local_llm"?"Local LLM":"FAQ retrieval"));
    result.sources.forEach(s=>meta.append(node("span",s.id)));
    if(result.model_metrics?.latency_ms!=null)meta.append(node("span","Generation "+result.model_metrics.latency_ms+" ms"));
    pending.append(meta);showEvidence(result);
  }catch(error){
    pending.querySelector("p").textContent="Unable to retrieve an answer. Check the local server or reload and try again.";
  }finally{
    busy=false;$("send").disabled=false;$("new-chat").disabled=false;$("conversation").scrollTop=$("conversation").scrollHeight;
  }
}
$("ask-form").addEventListener("submit",event=>{event.preventDefault();const q=$("question").value.trim();if(q)ask(q);});
$("question").addEventListener("keydown",event=>{if(event.key==="Enter"&&!event.shiftKey&&!event.isComposing){event.preventDefault();$("ask-form").requestSubmit();}});
$("new-chat").addEventListener("click",()=>{if(busy)return;document.querySelectorAll(".message").forEach(el=>el.remove());$("welcome").hidden=false;$("sources").replaceChildren();$("evidence-meta").replaceChildren(node("b","Ready to search"),node("small","Top 3 matching FAQ passages will appear here."));$("question").value="";$("question").focus();});
async function init(){
  try{
    if(apiMode){
      const health=await fetch("/api/health");if(!health.ok)throw Error("Health check failed");
      const status=await health.json();
      $("mode").textContent=status.model_configured?"Local model configured":"Local API retrieval";
      $("system").textContent=status.retriever;
      $("answer-step").textContent=status.model_configured?"Generate an answer from passages":"Return the best matching passage";
      $("explanation").textContent=status.model_configured?"The local API sends retrieved passages to a configured loopback LLM. If unavailable, an extractive fallback is labelled.":"The local API retrieves passages without a language model.";
    }else{
      const response=await fetch("./faq.json");if(!response.ok)throw Error("FAQ not available");
      const docs=await response.json();index=new BM25(docs);
      $("system").textContent=docs.length+" synthetic FAQ passages";
    }
    ready=true;$("send").disabled=false;
  }catch(error){$("system").textContent="Unavailable — reload to retry";$("evidence-meta").textContent="The knowledge base could not be loaded.";}
}
init();
