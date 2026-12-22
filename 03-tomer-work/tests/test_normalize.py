from fundeval import normalize as N
from fundeval.schema import Result

LINKUP = {"results": [
    {"type": "text", "name": "SEC adopts", "url": "https://www.sec.gov/x", "content": "A" * 50, "publishedAt": "2026-12-01T10:00:00Z"},
    {"type": "image", "name": "img", "url": "https://img"},
    {"type": "text", "name": "Blog", "url": "https://blog.com/y", "content": "B"},
]}
PPLX = {"id": "r1", "results": [{"title": "T", "url": "https://u", "snippet": "S", "date": "2026-11-30", "last_updated": "2026-12-01"},
                                {"title": "T2", "url": "https://u2", "snippet": "S2"}]}
PARALLEL = {"search_id": "s", "results": [{"url": "https://p", "title": "P", "publish_date": "2026-10-05", "excerpts": ["one", "two"]}]}
SERPER = {"searchParameters": {}, "answerBox": {"answer": "x"},
          "organic": [{"title": "G", "link": "https://g", "snippet": "gs", "date": "3 days ago", "position": 1},
                      {"title": "H", "link": "https://h", "snippet": "hs", "date": "Dec 3, 2026"}]}


def test_linkup():
    r = N.from_linkup(LINKUP, content_chars=10)
    assert [x.url for x in r] == ["https://www.sec.gov/x", "https://blog.com/y"]
    assert r[0].title == "SEC adopts" and r[0].published_date == "2026-12-01"
    assert r[0].content.startswith("AAAAAAAAAA") and r[0].content.endswith("…")
    assert r[1].published_date is None


def test_perplexity():
    r = N.from_perplexity(PPLX)
    assert r[0] == Result("T", "https://u", "S", "2026-11-30")
    assert r[1].published_date is None


def test_parallel():
    r = N.from_parallel(PARALLEL)
    assert r[0].content == "one\ntwo" and r[0].published_date == "2026-10-05"


def test_serper_relative_and_text_dates():
    r = N.from_serper(SERPER, run_date="2026-12-21")
    assert len(r) == 2  # answerBox ignored, organic only
    assert r[0].url == "https://g" and r[0].published_date == "2026-12-18"
    assert r[1].published_date == "2026-12-03"


def test_missing_fields_do_not_crash():
    for fn in N.TRACK_A_NORMALIZERS.values():
        if fn is N.from_mock:
            continue
        assert fn({}) == []
        assert fn({"results": [None, 3], "organic": [None]}) == []


def test_norm_date():
    assert N.norm_date("2026-02-30") is None
    assert N.norm_date("garbage") is None
    assert N.norm_date("1 week ago", "2026-12-21") == "2026-12-14"
    assert N.norm_date(None) is None


def test_track_b():
    src = [{"name": "n", "url": "https://s", "snippet": "x"}, {"name": "m", "url": "https://t", "snippet": "y"}]
    assert N.answer_from_linkup({"answer": "A [2]", "sources": src}) == ("A [2]", ["https://t"])
    assert N.answer_from_linkup({"answer": "A", "sources": src}) == ("A", [])  # returned is not cited
    sonar = {"choices": [{"message": {"content": "hi"}}], "citations": ["https://c"]}
    assert N.answer_from_sonar(sonar) == ("hi", ["https://c"])
    assert N.answer_from_sonar({"choices": [{"message": {"content": "x"}}], "search_results": [{"url": "https://sr"}]})[1] == []
    agent = {"output": [{"type": "search_results", "results": [{"url": "https://s1"}]},
                        {"type": "message", "content": [{"type": "output_text", "text": "ans", "annotations": [{"url": "https://a1"}]}]}]}
    assert N.answer_from_perplexity_agent(agent) == ("ans", ["https://a1"])
    agent2 = {"output": [{"type": "search_results", "results": [{"url": "https://s1"}]},
                         {"type": "message", "content": [{"type": "output_text", "text": "ans"}]}]}
    assert N.answer_from_perplexity_agent(agent2)[1] == []  # searched is not cited
    assert N.answer_from_perplexity_agent(sonar) == ("hi", ["https://c"])  # chat-shaped fallback
    task = {"run": {}, "output": {"type": "text", "content": "T", "basis": [{"field": "output", "citations": [{"url": "https://b"}]}]}}
    assert N.answer_from_parallel_task(task) == ("T", ["https://b"])
    claude = {"turns": [{"content": [
        {"type": "server_tool_use", "id": "x"},
        {"type": "web_search_tool_result", "content": []},
        {"type": "text", "text": "Born 1916", "citations": [{"type": "web_search_result_location", "url": "https://w"}]},
        {"type": "text", "text": "."}]}]}
    assert N.answer_from_claude(claude) == ("Born 1916.", ["https://w"])


def test_citation_mapping():
    res = [Result("a", "https://a", "x"), Result("b", "https://b", "y")]
    assert N.urls_from_citations("foo [2] bar [1][2] baz [9]", res) == ["https://b", "https://a"]


def test_perplexity_agent_cites_inline_links_not_all_searched():
    # Live 2026-12-21 shape: empty annotations, sources as markdown links in the text.
    text = "3.15 is in bugfix ([devguide](https://devguide.python.org/versions/)). See https://peps.python.org/pep-0790/."
    agent = {"output": [
        {"type": "search_results", "queries": ["q"], "results": [
            {"id": 1, "source": "web", "url": "https://devguide.python.org/versions/"},
            {"id": 2, "source": "web", "url": "https://blog.example.com/x"}]},
        {"type": "message", "content": [{"type": "output_text", "text": text, "annotations": []}]}]}
    assert N.answer_from_perplexity_agent(agent)[1] == ["https://devguide.python.org/versions/"]
    bare = {"output": [{"type": "message", "content": [{"type": "output_text", "text": "See https://peps.python.org/pep-0790/."}]}]}
    assert N.answer_from_perplexity_agent(bare)[1] == ["https://peps.python.org/pep-0790/"]


def test_perplexity_agent_resolves_and_strips_leaked_citation_tokens():
    # Live 2026-12-21 shape (legal-15): private-use tokens instead of links.
    text = "Exempt. \ue200cite\ue202turn1search1\ue202turn1search2\ue201\n\nForeign still file. \ue200cite\ue202turn1search2\ue201"
    agent = {"output": [
        {"type": "search_results", "results": [{"id": i, "url": f"https://s{i}"} for i in (1, 2, 3)]},
        {"type": "message", "content": [{"type": "output_text", "text": text, "annotations": []}]}]}
    assert N.answer_from_perplexity_agent(agent) == ("Exempt.\n\nForeign still file.", ["https://s1", "https://s2"])


def test_perplexity_agent_maps_turn_bracket_tokens_to_result_ids():
    # Smoke 2026-12-22 shape (tax-01): turn[N] names the search result with id N, empty annotations.
    text = "$19,000 per recipient. \ue200cite\ue202turn[1]\ue202turn[3]\ue201"
    agent = {"output": [
        {"type": "search_results", "results": [{"id": i, "url": f"https://s{i}"} for i in (1, 2, 3)]},
        {"type": "message", "content": [{"type": "output_text", "text": text, "annotations": []}]}]}
    assert N.answer_from_perplexity_agent(agent) == ("$19,000 per recipient.", ["https://s1", "https://s3"])


def test_perplexity_agent_strips_any_token_and_never_guesses_a_reference():
    text = "A. \ue200cite\ue202turn[9]\ue201 B. \ue200entity\ue202[\"x\"]\ue201 C. \ue200cite\ue202turn[2]\ue201"
    agent = {"output": [
        {"type": "search_results", "results": [{"id": 1, "url": "https://s1"}, {"id": 2, "url": "https://s2"}]},
        {"type": "search_results", "results": [{"id": 2, "url": "https://other"}]},
        {"type": "message", "content": [{"type": "output_text", "text": text, "annotations": []}]}]}
    assert N.answer_from_perplexity_agent(agent) == ("A. B. C.", [])


def _agent(text):
    return {"output": [
        {"type": "search_results", "results": [{"id": i, "url": f"https://s{i}"} for i in (1, 2, 3)]},
        {"type": "message", "content": [{"type": "output_text", "text": text, "annotations": []}]}]}


def test_perplexity_agent_unclosed_token_never_swallows_answer_text():
    agent = _agent("A. \ue200cite\ue202turn[1] The limit is $19,000. \ue200cite\ue202turn[2]\ue201")
    assert N.answer_from_perplexity_agent(agent) == ("A. The limit is $19,000.", ["https://s1", "https://s2"])
    # Punctuation glued to the unclosed token is answer text too.
    agent = _agent("The limit is $19,000 \ue200cite\ue202turn[1]. It rose.")
    assert N.answer_from_perplexity_agent(agent) == ("The limit is $19,000. It rose.", ["https://s1"])


def test_perplexity_agent_leaves_no_private_use_character():
    # Unclosed token at the very end, whole or cut mid-reference.
    for tail in ("cite\ue202turn[1]", "cite\ue202turn1sea", "cite\ue202turn[", "cite\ue202", "ci"):
        text = N.answer_from_perplexity_agent(_agent("The limit is $19,000. \ue200" + tail))[0]
        assert not any("\ue000" <= ch <= "\uf8ff" for ch in text), tail
        assert text.startswith("The limit is $19,000.") and "turn" not in text, tail
    # Stray span markers outside any token.
    assert N.answer_from_perplexity_agent(_agent("A \ue203quoted\ue204 limit.\ue201")) == ("A quoted limit.", [])
