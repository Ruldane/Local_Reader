from reader.domain.page_text import join_lines, remove_running_lines


def test_running_headers_and_page_numbers_disappear():
    pages = [[f"{n} THE LAST FERRY", f"Body of page {n} says hello.", f"{n}"] for n in range(1, 7)]
    assert remove_running_lines(pages)[2] == ["Body of page 3 says hello."]


def test_lines_join_and_cut_words_are_mended():
    lines = [
        "Mara walked along the quay and she remem-",
        "bered the letter that waited on the table.",
        "It was late.",
        "The clerk had already closed the small green",
        "window.",
    ]
    assert join_lines(lines) == [
        "Mara walked along the quay and she remembered the letter that waited on the table. "
        "It was late.",
        "The clerk had already closed the small green window.",
    ]
