from app.index.words import searchable, split_name
from app.retrieve.keyword import or_query


def test_split_name():
    assert split_name("RegistryError") == ["registry", "error"]
    assert split_name("ensure_text_type") == ["ensure", "text", "type"]
    assert split_name("HTTPServer") == ["http", "server"]
    assert split_name("parseJSON2") == ["parse", "json", "2"]


def test_searchable_adds_parts_of_mixed_case_names_once():
    text = "raise RegistryError()\nexcept RegistryError: pass"
    assert searchable(text) == text + "\nregistry error"


def test_searchable_leaves_text_without_mixed_case_names_alone():
    text = "def ensure_text_type(val):\n    return val"
    assert searchable(text) == text


def test_or_query_joins_words_with_or():
    assert or_query("duplicate schema name") == "duplicate | schema | name"


def test_or_query_splits_names_and_drops_repeats():
    assert or_query("RegistryError registry") == "registryerror | registry | error"


def test_or_query_strips_tsquery_syntax():
    assert or_query("a & (b | !c): 'd'") == "a | b | c | d"
    assert or_query("!!! ???") == ""
