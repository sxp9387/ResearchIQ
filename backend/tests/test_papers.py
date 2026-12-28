def test_saving_the_same_paper_twice_reuses_it(client, auth, paper):
    again = client.post("/papers", headers=auth, json={
        "title": paper["title"], "url": paper["url"],
    })
    assert again.json()["id"] == paper["id"]
    assert len(client.get("/papers", headers=auth).json()) == 1


def test_papers_without_a_url_are_not_merged(client, auth):
    for title in ("Draft A", "Draft B"):
        client.post("/papers", headers=auth, json={"title": title})
    assert len(client.get("/papers", headers=auth).json()) == 2


def test_two_users_can_save_the_same_paper(client, paper, sign_up):
    other = sign_up("grace@example.com")
    saved = client.post("/papers", headers=other, json={
        "title": paper["title"], "url": paper["url"],
    })
    assert saved.json()["id"] != paper["id"]


def test_one_paper_can_be_in_two_collections(client, auth, paper):
    for name in ("Thesis", "Reading list"):
        collection = client.post("/collections", headers=auth, json={"name": name}).json()
        url = f"/collections/{collection['id']}/papers"
        client.post(url, headers=auth, json={"paper_id": paper["id"]})
        assert [p["id"] for p in client.get(url, headers=auth).json()] == [paper["id"]]
