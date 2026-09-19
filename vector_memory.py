import chromadb
from chromadb.utils import embedding_functions
import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional
import logging

logging.getLogger("chromadb").setLevel(logging.ERROR)

_client = chromadb.PersistentClient(path="./chroma_db")
_embedder = embedding_functions.DefaultEmbeddingFunction()


def _get_collection(role: str, collection_type: str = "personal"):
    if collection_type == "team":
        name = "memory_team"
    elif collection_type == "classified":
        name = f"memory_classified_{role}"
    else:
        name = f"memory_{role}"
    return _client.get_or_create_collection(name=name, embedding_function=_embedder)


def add_to_long_term(text: str, role: str = "member", category: str = "general",
                     collection_type: str = "personal", metadata: Optional[Dict] = None) -> str:
    collection = _get_collection(role, collection_type)
    doc_id = str(uuid.uuid4())
    meta = {
        "category": category,
        "timestamp": datetime.now().isoformat(),
        "text": text,
        "collection_type": collection_type,
    }
    if metadata:
        meta.update(metadata)
    collection.add(ids=[doc_id], documents=[text], metadatas=[meta])
    return doc_id


def search_long_term(query: str, role: str = "member", top_k: int = 5,
                     collection_type: str = "personal") -> List[Dict[str, Any]]:
    collection = _get_collection(role, collection_type)
    if collection.count() == 0:
        return []
    results = collection.query(query_texts=[query], n_results=min(top_k, collection.count()))
    output = []
    for i in range(len(results['ids'][0])):
        output.append({
            "id": results['ids'][0][i],
            "text": results['documents'][0][i],
            "metadata": results['metadatas'][0][i],
            "distance": results['distances'][0][i] if results.get('distances') else None
        })
    return output


def get_all_long_term(role: str = "member", limit: int = 20,
                      collection_type: str = "personal") -> List[Dict[str, Any]]:
    collection = _get_collection(role, collection_type)
    if collection.count() == 0:
        return []
    all_data = collection.get(include=["documents", "metadatas"])
    entries = []
    for i in range(len(all_data['ids'])):
        entries.append({
            "id": all_data['ids'][i],
            "text": all_data['documents'][i],
            "metadata": all_data['metadatas'][i]
        })
    entries.sort(key=lambda x: x["metadata"].get("timestamp", ""), reverse=True)
    return entries[:limit]


def count_long_term(role: str = "member", collection_type: str = "personal") -> int:
    return _get_collection(role, collection_type).count()


def delete_all_for_role(role: str, collection_type: str = "personal"):
    try:
        if collection_type == "team":
            name = "memory_team"
        elif collection_type == "classified":
            name = f"memory_classified_{role}"
        else:
            name = f"memory_{role}"
        _client.delete_collection(name)
    except Exception:
        pass
