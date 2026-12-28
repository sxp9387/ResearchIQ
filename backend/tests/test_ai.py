import ai_services
import main


def test_context_labels_sections_with_their_page():
    context = main._sources_to_context([
        {"text": "We propose the Transformer.", "metadata": {"page_number": 2}},
        {"text": "Indexed before pages were stored.", "metadata": {}},
    ])
    assert "Section 1 (page 2):\nWe propose the Transformer." in context
    assert "Section 2:\nIndexed before pages were stored." in context


def test_ask_sends_page_numbers_to_the_model(client, auth, paper, chroma, monkeypatch, tmp_path):
    monkeypatch.setattr(main, "UPLOAD_DIR", str(tmp_path))
    client.post(
        "/upload", headers=auth, data={"paper_id": paper["id"]},
        files={"file": ("p.pdf", b"%PDF-1.4", "application/pdf")},
    )
    chroma.passages = [{"text": "Attention weights", "metadata": {"page_number": 4}}]
    prompts = []

    def fake_model(system_prompt, user_prompt, max_tokens):
        prompts.append(user_prompt)
        return "An answer (page 4)."

    monkeypatch.setattr(ai_services, "generate_ai_response", fake_model)
    response = client.post("/ai/ask", headers=auth, json={
        "paper_id": paper["id"], "question": "How does attention work?",
    })
    assert response.json()["answer"] == "An answer (page 4)."
    assert "(page 4):\nAttention weights" in prompts[0]


def test_ask_needs_an_uploaded_pdf(client, auth, paper):
    response = client.post("/ai/ask", headers=auth, json={
        "paper_id": paper["id"], "question": "Anything?",
    })
    assert response.status_code == 400
