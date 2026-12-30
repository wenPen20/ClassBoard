"""Boards, joining and notes. Each client is a separate browser with its own cookies."""
import pytest

import storage
from app import app


def new_owner(email="owner@example.com", name="Ms Tan"):
    browser = app.test_client()
    browser.post("/register", data={"email": email, "display_name": name, "password": "correct-horse"})
    return browser


def new_board(owner, title="What slowed you down?"):
    """Create a board and return its ID, which is the last part of the page we are sent to."""
    return owner.post("/boards", data={"title": title}).location.split("/")[-1]


def new_student(board_id, name):
    browser = app.test_client()
    browser.post(f"/b/{board_id}/join", data={"display_name": name})
    return browser


def post_note(browser, board_id, text="Merge conflicts"):
    return browser.post(f"/api/boards/{board_id}/notes", json={"text": text})


def get_notes(browser, board_id):
    return browser.get(f"/api/boards/{board_id}/notes").get_json()["notes"]


@pytest.fixture
def owner():
    return new_owner()


@pytest.fixture
def board_id(owner):
    return new_board(owner)


# ---------- Boards ----------


def test_owner_sees_only_their_boards_newest_first(owner):
    new_board(owner, "First question")
    new_board(owner, "Second question")
    other = new_owner("other@example.com")
    new_board(other, "Private question")

    page = owner.get("/boards").get_data(as_text=True)
    assert page.index("Second question") < page.index("First question")
    assert "Private question" not in page


def test_board_page_has_join_link_from_the_request_address():
    # Do everything at this address, because a cookie only works on the address that set it.
    alb = {"base_url": "http://my-alb.example.com"}
    owner = app.test_client()
    owner.post("/register", data={"email": "a@example.com", "display_name": "A", "password": "correct-horse"}, **alb)
    board_id = owner.post("/boards", data={"title": "Question"}, **alb).location.split("/")[-1]

    page = owner.get(f"/boards/{board_id}", **alb).get_data(as_text=True)

    assert f"http://my-alb.example.com/b/{board_id}" in page
    assert "<svg" in page


@pytest.mark.parametrize("title", ["", "   ", "x" * 201])
def test_bad_titles_are_rejected(owner, board_id, title):
    assert owner.post("/boards", data={"title": title}).status_code == 400
    assert owner.post(f"/boards/{board_id}/rename", data={"title": title}).status_code == 400
    assert storage.get_board(board_id)["title"] == "What slowed you down?"


def test_rename_close_and_reopen(owner, board_id):
    owner.post(f"/boards/{board_id}/rename", data={"title": "New question"})
    owner.post(f"/boards/{board_id}/close")
    board = storage.get_board(board_id)
    assert (board["title"], board["is_open"]) == ("New question", False)

    owner.post(f"/boards/{board_id}/reopen")
    assert storage.get_board(board_id)["is_open"] is True


def test_deleting_a_board_deletes_its_notes_only(owner, board_id):
    kept = new_board(owner, "Keep me")
    student = new_student(board_id, "Aina")
    post_note(student, board_id)
    post_note(student, kept)

    owner.post(f"/boards/{board_id}/delete")

    assert storage.get_board(board_id) is None
    assert storage.list_notes(board_id) == []
    assert len(storage.list_notes(kept)) == 1
    assert student.get(f"/api/boards/{board_id}/notes").status_code == 404


def test_updating_a_deleted_board_does_not_bring_it_back(owner, board_id):
    storage.delete_board(board_id)
    storage.update_board(board_id, "title", "Ghost")

    assert storage.get_board(board_id) is None


@pytest.mark.parametrize("action", ["rename", "close", "reopen", "delete"])
def test_only_the_owner_can_change_a_board(owner, board_id, action):
    before = storage.get_board(board_id)
    url = f"/boards/{board_id}/{action}"
    data = {"title": "Hacked"}

    assert new_owner("other@example.com").post(url, data=data).status_code == 403
    assert new_student(board_id, "Aina").post(url, data=data).location == "/login"
    assert owner.get(url).status_code == 405  # changes must not use GET
    assert storage.get_board(board_id) == before


def test_only_the_owner_can_open_the_owner_page(board_id):
    assert new_owner("other@example.com").get(f"/boards/{board_id}").status_code == 403
    assert app.test_client().get(f"/boards/{board_id}").location == "/login"


# ---------- Joining ----------


def test_student_is_asked_for_a_name_first(board_id):
    browser = app.test_client()
    assert b"Your name" in browser.get(f"/b/{board_id}").data

    assert browser.post(f"/b/{board_id}/join", data={"display_name": " Aina "}).location == f"/b/{board_id}"
    assert b'data-name="Aina"' in browser.get(f"/b/{board_id}").data


@pytest.mark.parametrize("name", ["", "   ", "x" * 41])
def test_bad_names_are_rejected(board_id, name):
    browser = app.test_client()
    assert browser.post(f"/b/{board_id}/join", data={"display_name": name}).status_code == 400
    assert post_note(browser, board_id).status_code == 403


def test_owner_uses_their_account_name(owner, board_id):
    assert b'data-name="Ms Tan"' in owner.get(f"/b/{board_id}").data


def test_unknown_board_is_404(client):
    assert b"No board at this link" in client.get("/b/nothere1").data
    for reply in [
        client.get("/b/nothere1"),
        client.post("/b/nothere1/join", data={"display_name": "Aina"}),
        client.get("/api/boards/nothere1/notes"),
        client.post("/api/boards/nothere1/notes", json={"text": "Hi"}),
        client.delete("/api/boards/nothere1/notes/1"),
    ]:
        assert reply.status_code == 404


# ---------- Notes ----------


def test_two_students_see_each_others_notes_in_order(board_id):
    aina, marcus = new_student(board_id, "Aina"), new_student(board_id, "Marcus")
    reply = post_note(aina, board_id, "  First  ")
    post_note(marcus, board_id, "Second")

    assert reply.status_code == 201
    notes = get_notes(aina, board_id)
    assert [(n["text"], n["author_name"], n["can_delete"]) for n in notes] == [
        ("First", "Aina", True),
        ("Second", "Marcus", False),
    ]
    assert [n["can_delete"] for n in get_notes(marcus, board_id)] == [False, True]


def test_participant_id_is_never_sent(board_id):
    aina = new_student(board_id, "Aina")

    assert "participant_id" not in post_note(aina, board_id).get_json()
    assert "participant_id" not in get_notes(aina, board_id)[0]


def test_nobody_can_delete_another_persons_note(board_id):
    aina, marcus = new_student(board_id, "Aina"), new_student(board_id, "Aina")  # same name on purpose
    url = f"/api/boards/{board_id}/notes/{post_note(aina, board_id).get_json()['note_id']}"

    assert marcus.delete(url).status_code == 403
    assert app.test_client().delete(url).status_code == 403
    assert new_owner("other@example.com").delete(url).status_code == 403
    assert len(storage.list_notes(board_id)) == 1

    assert aina.delete(url).status_code == 204
    assert storage.list_notes(board_id) == []
    assert aina.delete(url).status_code == 404


def test_owner_can_delete_any_note_even_when_closed(owner, board_id):
    note = post_note(new_student(board_id, "Aina"), board_id).get_json()
    owner.post(f"/boards/{board_id}/close")

    assert get_notes(owner, board_id)[0]["can_delete"] is True
    assert owner.delete(f"/api/boards/{board_id}/notes/{note['note_id']}").status_code == 204


def test_closed_board_is_read_only_for_students(owner, board_id):
    aina = new_student(board_id, "Aina")
    note = post_note(aina, board_id).get_json()
    owner.post(f"/boards/{board_id}/close")

    assert post_note(aina, board_id).status_code == 403
    assert aina.delete(f"/api/boards/{board_id}/notes/{note['note_id']}").status_code == 403
    assert [n["can_delete"] for n in get_notes(aina, board_id)] == [False]


def test_joining_again_keeps_your_notes_yours(board_id):
    aina = new_student(board_id, "Aina")
    post_note(aina, board_id)
    aina.post(f"/b/{board_id}/join", data={"display_name": "Aina T"})

    assert get_notes(aina, board_id)[0]["can_delete"] is True


def test_note_length_limits(board_id):
    aina = new_student(board_id, "Aina")

    assert post_note(aina, board_id, "x" * 280).status_code == 201
    for text in ["", "   ", "x" * 281, None, 5]:
        assert post_note(aina, board_id, text).status_code == 400
    assert aina.post(f"/api/boards/{board_id}/notes", data="not json").status_code == 400
    assert aina.post(f"/api/boards/{board_id}/notes", json=["a"]).status_code == 400


def test_more_than_one_megabyte_of_notes(board_id):
    """DynamoDB sends at most 1 MB per reply, so this needs more than one query."""
    for _ in range(12):
        storage.create_note(board_id, "x" * 100_000, "Aina", "someone")

    assert len(storage.list_notes(board_id)) == 12


def test_logout_forgets_the_participant_too(owner, board_id):
    owner.get(f"/b/{board_id}")
    owner.post("/logout")

    assert b"Your name" in owner.get(f"/b/{board_id}").data
