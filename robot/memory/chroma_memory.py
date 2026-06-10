import chromadb
import os
from robot.core.config import BASE_DIR
from robot.core.event_bus import bus, Events

class MemoryManager:
    def __init__(self):
        db_path = os.path.join(BASE_DIR, "memory_db")
        self.client = chromadb.PersistentClient(path=db_path)
        
        # Collection for long term facts
        self.collection = self.client.get_or_create_collection(name="child_facts")
        
    def add_fact(self, fact_id: str, text: str, metadata: dict = None):
        if metadata is None:
            metadata = {}
        self.collection.add(
            documents=[text],
            metadatas=[metadata],
            ids=[fact_id]
        )
        print(f"Learned new fact: {text}")

    def query_facts(self, query_text: str, n_results=3):
        results = self.collection.query(
            query_texts=[query_text],
            n_results=n_results
        )
        # Flatten documents list
        docs = results.get("documents", [[]])[0]
        return docs

# Memory logic is integrated here, but usually triggered by DialogManager.
memory = MemoryManager()
