"""Optional local BGE/Chroma retrieval. Install requirements-semantic.txt first."""
from pathlib import Path

class ChromaIndex:
    def __init__(self, docs, model_path, min_similarity=.55):
        import chromadb
        from sentence_transformers import SentenceTransformer
        path = Path(model_path)
        if not path.is_dir():
            raise ValueError("Set ASKFYEO_EMBEDDING_MODEL to a downloaded local model folder.")
        self.model = SentenceTransformer(str(path.resolve()), local_files_only=True)
        self.docs = {d["id"]: d for d in docs}
        self.min_similarity = min_similarity
        client = chromadb.EphemeralClient()
        self.collection = client.create_collection("synthetic-faq", metadata={"hnsw:space":"cosine"})
        texts = [d["title"] + " " + " ".join(d["keywords"]) + " " + d["answer"] for d in docs]
        vectors = self.model.encode(texts, normalize_embeddings=True).tolist()
        self.collection.add(ids=list(self.docs), embeddings=vectors, documents=texts)

    def search(self, query, k=3):
        vector = self.model.encode(["Represent this sentence for searching relevant passages: " + query],
                                   normalize_embeddings=True).tolist()
        result = self.collection.query(query_embeddings=vector, n_results=min(k, len(self.docs)))
        return [{**self.docs[id_], "score": round(1-distance, 4), "matched_terms": []}
                for id_, distance in zip(result["ids"][0], result["distances"][0])
                if 1-distance >= self.min_similarity]
