from app.memory import ConversationStore


def test_memory_crud_and_deduplication(tmp_path):
    store = ConversationStore(str(tmp_path / "jarvis.db"))
    first = store.add_memory("Preference", "Prefers concise answers")
    duplicate = store.add_memory("preference", "Prefers concise answers")

    assert first["id"] == duplicate["id"]
    assert len(store.list_memories()) == 1

    updated = store.update_memory(first["id"], "preference", "Prefers direct answers")
    assert updated["content"] == "Prefers direct answers"
    assert store.delete_memory(first["id"]) is True
    assert store.get_memory(first["id"]) is None


def test_memory_search(tmp_path):
    store = ConversationStore(str(tmp_path / "jarvis.db"))
    store.add_memory("project", "Building JARVIS with Nemotron")
    assert store.relevant_memories("How is JARVIS progressing?")
    assert not store.relevant_memories("unrelated subject")


def test_explicit_memory_extraction_and_secret_rejection(tmp_path):
    store = ConversationStore(str(tmp_path / "jarvis.db"))
    saved = store.remember_from_message("I prefer concise answers.")
    assert saved["category"] == "preference"
    assert store.remember_from_message("My API key is sk-123456789012345") is None

    try:
        store.add_memory("secret", "password: hunter2")
        assert False, "credential-like content should be rejected"
    except ValueError:
        pass


def test_memory_retrieval_ranks_best_match_first(tmp_path):
    store = ConversationStore(str(tmp_path / "jarvis.db"))
    store.add_memory("project", "Building JARVIS with Nemotron and Ollama")
    store.add_memory("preference", "Prefers concise answers")
    results = store.relevant_memories("How is my JARVIS Nemotron project going?")

    assert results
    assert results[0]["content"] == "Building JARVIS with Nemotron and Ollama"


def test_explicit_build_and_please_remember_extraction(tmp_path):
    store = ConversationStore(str(tmp_path / "jarvis.db"))
    project = store.remember_from_message("I'm building a local JARVIS assistant.")
    preference = store.remember_from_message("Please remember that I prefer local models.")

    assert project["category"] == "project"
    assert preference["category"] == "user_fact"
    assert len(store.list_memories()) == 2
