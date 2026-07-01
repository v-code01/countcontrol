from cnt import (
    CATEGORIES,
    category_for,
    duplicate_rate,
    frontier,
    parse_items,
    signed_error,
)


def test_category_for_deterministic_and_valid():
    a = category_for(5, 3, seed=1)
    b = category_for(5, 3, seed=1)
    assert a == b and a in CATEGORIES
    # different (K, idx) should not all collapse to one category
    cats = {category_for(5, i, seed=1) for i in range(len(CATEGORIES) * 2)}
    assert len(cats) > 1


def test_parse_items_comma_list():
    assert parse_items("apple, banana, cherry", numbered=False) == ["apple", "banana", "cherry"]
    # a trailing sentence is not counted as an item
    got = parse_items("dog, cat, fish.\nThose are three animals.", numbered=False)
    assert got == ["dog", "cat", "fish"]


def test_parse_items_numbered_list():
    text = "1. red\n2. green\n3. blue"
    assert parse_items(text, numbered=True) == ["red", "green", "blue"]
    # numbered parse ignores a leading preamble line without a number marker
    text2 = "Here you go:\n1. one\n2. two"
    assert parse_items(text2, numbered=True) == ["one", "two"]


def test_parse_items_empty():
    assert parse_items("", numbered=False) == []
    assert parse_items("   \n  ", numbered=True) == []


def test_signed_error():
    assert signed_error(3, 5) == -2      # undercount
    assert signed_error(7, 5) == 2       # overcount
    assert signed_error(5, 5) == 0


def test_duplicate_rate():
    assert duplicate_rate(["a", "b", "c"]) == 0.0
    assert duplicate_rate(["a", "a", "b", "b"]) == 0.5   # 2 distinct of 4
    assert duplicate_rate([]) == 0.0


def test_frontier_contiguous():
    assert frontier({3: 1.0, 5: 0.8, 8: 0.3, 12: 0.1}, 0.5) == 5
    assert frontier({3: 0.4}, 0.5) == 0
    assert frontier({}, 0.5) == 0
