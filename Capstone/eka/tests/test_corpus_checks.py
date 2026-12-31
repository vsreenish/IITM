"""The Milestone 1 corpus requirements: 10-30 documents, 500-3,000 words each, 5 or more per topic."""
from src.ingest.corpus_checks import check_corpus
from src.ingest.loaders import load_corpus, parse_document
from tests.conftest import FIXTURE_CORPUS, NORTHWIND_CORPUS


def corpus(n, words=800, topics=("hr", "it")):
    """n documents of the given length, shared out across the topics."""
    return [parse_document(f"d{i}", f"---\ncategory: {topics[i % len(topics)]}\n---\n" + "word " * (words - 4))
            for i in range(n)]


def result(docs):
    return {c.key: (c.status, c.found) for c in check_corpus(docs)}


def test_the_capstone_corpus_meets_all_three_and_matches_the_corpus_design():
    found = result(load_corpus(NORTHWIND_CORPUS))
    assert found == {"documents": ("met", "16"), "words": ("met", "638–1,335"),
                     "topics": ("met", "hr 6 · it 5 · ops 5")}, "same figures as corpus-design.md section 6"
    assert sum(d.words for d in load_corpus(NORTHWIND_CORPUS)) == 13599


def test_document_count_bands():
    assert result(corpus(10))["documents"] == ("met", "10") and result(corpus(30))["documents"][0] == "met"
    assert result(corpus(9))["documents"] == ("borderline", "9 (needs instructor sign-off)")
    assert result(corpus(8))["documents"][0] == "borderline"
    assert result(corpus(7))["documents"] == ("not met", "7 (too few)")
    assert result(corpus(31))["documents"] == ("not met", "31 (trim before locking)")


def test_word_range_names_the_documents_outside_it():
    assert result(corpus(10, words=500))["words"] == ("met", "500–500")
    assert result(corpus(10, words=3000))["words"][0] == "met"
    docs = corpus(10) + [parse_document("thin", "---\ncategory: hr\n---\n" + "word " * 396)]
    status, found = result(docs)["words"]
    assert status == "not met" and found == "400–800 (outside: thin 400)"
    assert result(corpus(10, words=3001))["words"][0] == "not met"


def test_topics_need_five_documents_each():
    assert result(corpus(10))["topics"] == ("met", "hr 5 · it 5")
    assert result(corpus(12, topics=("hr", "it", "ops")))["topics"] == ("not met", "hr 4 · it 4 · ops 4")
    untagged = corpus(10) + [parse_document("loose", "word " * 800)]
    assert result(untagged)["topics"] == ("not met", "hr 5 · it 5 · no category 1")
    none = [parse_document(f"d{i}", "word " * 800) for i in range(10)]
    assert result(none)["topics"][0] == "not met" and "no category" in result(none)["topics"][1]


def test_the_fixture_corpus_is_far_too_small_and_says_so():
    assert [c.status for c in check_corpus(load_corpus(FIXTURE_CORPUS))] == ["not met", "not met", "not met"]
