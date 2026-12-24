from app.search.document import build_document


def test_document() -> None:
    assert build_document("Sky", "Duo", "Rock", ["live", "guitar"]) == (
        "Sky by Duo. Genre: Rock. Tags: live, guitar"
    )


def test_sparse_document() -> None:
    assert build_document("Sky", "Duo", "unknown", []) == "Sky by Duo. Genre: unknown. Tags: "
