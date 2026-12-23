import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {BM25,tokenize,retrieve} from "../web/retrieval.js";
const docs=JSON.parse(readFileSync(new URL("../web/faq.json",import.meta.url)));
const cases=JSON.parse(readFileSync(new URL("./evaluation.json",import.meta.url)));
const index=new BM25(docs);
test("normalizes common words",()=>assert.deepEqual(tokenize("My classes & co-op"),["class","coop"]));
test("registration retrieves F01",()=>assert.equal(index.search("How can I register for my classes?")[0].id,"F01"));
test("unsupported questions abstain",()=>assert.equal(retrieve("What is the weather on Mars?",index).abstained,true));
test("development set meets regression threshold",()=>{
  const pos=cases.filter(c=>c.expected),neg=cases.filter(c=>!c.expected);
  assert.ok(pos.filter(c=>index.search(c.query)[0]?.id===c.expected).length>=30);
  assert.equal(neg.filter(c=>index.search(c.query).length===0).length,8);
});
test("all browser results match Python reference rankings and scores",()=>{
  const reference=JSON.parse(readFileSync(new URL("./browser-reference.json",import.meta.url)));
  assert.deepEqual(cases.map(c=>index.search(c.query).map(({id,score})=>({id,score}))),reference);
});
