import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
CHROMA_PATH = BASE_DIR / "memory" / "chroma_db"

memory_collection = None

try:
    import chromadb
    client = chromadb.PersistentClient(path=str(CHROMA_PATH))
    memory_collection = client.get_or_create_collection(
        name="altron_memory",
        metadata={"hnsw:space": "cosine"}
    )
except Exception as e:
    print(f"[RAG WARNING] ChromaDB initialization bypassed: {e}")


def save_memory(content: str, category: str = "general") -> str:
    """Saves a text memory into the ChromaDB vector database safely."""
    if not content or not content.strip():
        return "No memory content provided."

    if memory_collection is None:
        return "Vector memory storage unavailable."

    try:
        doc_id = f"mem_{int(time.time() * 1000)}"
        memory_collection.add(
            documents=[content.strip()],
            metadatas=[{"category": category, "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")}],
            ids=[doc_id]
        )
        return f"Memory saved successfully (ID: {doc_id})."
    except Exception as e:
        print(f"[RAG WARNING] Failed to save memory: {e}")
        return f"Could not save memory: {e}"


def recall_memory(query: str, top_k: int = 3) -> str:
    """Searches the vector database for memories. Never crashes or halts threads."""
    if not query or not query.strip() or memory_collection is None:
        return ""

    try:
        results = memory_collection.query(
            query_texts=[query.strip()],
            n_results=top_k
        )
        documents = results.get("documents", [[]])[0]
        if not documents:
            return ""
        return "\n".join([f"- {doc}" for doc in documents])
    except Exception as e:
        print(f"[RAG WARNING] Recall bypassed due to runtime exception: {e}")
        return ""