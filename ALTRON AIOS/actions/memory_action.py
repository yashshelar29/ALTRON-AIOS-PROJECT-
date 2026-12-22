from memory.rag_memory import save_memory, recall_memory


def memory_action(*args, **kwargs) -> str:
    """
    Tool dispatcher for saving and querying ALTRON's long-term memory.
    """
    payload = {}
    if args and isinstance(args[0], dict):
        payload.update(args[0])
    payload.update(kwargs)

    if "parameters" in payload and isinstance(payload["parameters"], dict):
        payload.update(payload.pop("parameters"))

    action = str(payload.get("action") or payload.get("mode") or "").lower()
    text = str(payload.get("content") or payload.get("text") or payload.get("query") or "").strip()
    category = str(payload.get("category") or "general").strip()

    if "save" in action or "remember" in action or "store" in action:
        return save_memory(content=text, category=category)

    elif "recall" in action or "search" in action or "fetch" in action or "get" in action:
        retrieved = recall_memory(query=text, top_k=3)
        if retrieved:
            return f"Relevant memories retrieved from ChromaDB:\n{retrieved}"
        return "No matching memories found."

    # Default fallback: perform similarity search
    if text:
        retrieved = recall_memory(query=text, top_k=3)
        if retrieved:
            return f"Retrieved context:\n{retrieved}"

    return "Memory command received."