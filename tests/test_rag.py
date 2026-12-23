import io
import json
import unittest
from fastapi.testclient import TestClient
from server.retrieval import BM25, load_documents, tokenize
from server.generation import LocalModel, prompt_messages
from server.service import answer_question
from server.main import create_app
from scripts.evaluate import evaluate

class FakeOpener:
    def __init__(self): self.payload=None
    def open(self,request,timeout):
        self.payload=json.loads(request.data)
        return io.BytesIO(json.dumps({"choices":[{"message":{"content":"Check the fictional portal [F01]."}}],"usage":{"prompt_tokens":72,"completion_tokens":10},"timings":{"predicted_per_second":12.5}}).encode())

class Tests(unittest.TestCase):
    def setUp(self): self.index=BM25(load_documents())
    def test_tokenization(self): self.assertEqual(tokenize("My classes & co-op"),["class","coop"])
    def test_registration(self): self.assertEqual(self.index.search("How can I register for my classes?")[0]["id"],"F01")
    def test_unsupported(self): self.assertEqual(self.index.search("What is the weather on Mars?"),[])
    def test_stable_results(self): self.assertEqual(self.index.search("course registration"),self.index.search("course registration"))
    def test_prompt_contains_retrieved_text(self):
        docs=self.index.search("How can I register for my classes?")
        messages=prompt_messages("How can I register?",docs)
        self.assertIn(docs[0]["answer"],messages[1]["content"])
        self.assertIn("F01",messages[1]["content"])
    def test_local_generation_payload_and_metrics(self):
        opener=FakeOpener()
        model=LocalModel(opener=opener)
        result=answer_question("How can I register for my classes?",self.index,model)
        self.assertEqual(result["mode"],"local_llm")
        self.assertEqual(result["model_metrics"]["completion_tokens"],10)
        self.assertEqual(result["model_metrics"]["generation_tokens_per_second"],12.5)
        self.assertIn(result["sources"][0]["answer"],opener.payload["messages"][1]["content"])
    def test_reject_remote_model(self):
        for url in ["https://example.com/v1","http://example.com/v1","http://127.0.0.1:8080/admin"]:
            with self.assertRaises(ValueError): LocalModel(url)
    def test_no_model_for_unsupported(self):
        class Forbidden:
            def generate(self,*args): raise AssertionError("Unexpected inference")
        self.assertTrue(answer_question("What is the weather on Mars?",self.index,Forbidden())["abstained"])
    def test_fallback(self):
        class Broken:
            def generate(self,*args): raise OSError("offline")
        result=answer_question("How can I register for my classes?",self.index,Broken())
        self.assertEqual(result["mode"],"retrieval")
        self.assertIsNotNone(result["notice"])
        self.assertEqual(result["answer"],result["sources"][0]["answer"])
    def test_api(self):
        client=TestClient(create_app(self.index))
        self.assertEqual(client.get("/api/health").json()["model_configured"],False)
        self.assertEqual(client.post("/api/ask",json={"question":"course registration"}).status_code,200)
        for q in ["","   ","x"*501]:
            self.assertEqual(client.post("/api/ask",json={"question":q}).status_code,422)
        self.assertIn("AskFYEO",client.get("/").text)
        self.assertEqual(len(client.get("/faq.json").json()),16)
    def test_development_evaluation(self):
        r=evaluate()
        self.assertEqual(r["total"],40)
        self.assertGreaterEqual(r["top1_correct"],30)
        self.assertEqual(r["unsupported_abstained"],8)

if __name__=="__main__":unittest.main()
