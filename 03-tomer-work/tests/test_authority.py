from fundeval.scoring import is_authoritative, source_quality, url_matches

D = ["sec.gov", "law.cornell.edu"]
S = [".gov"]


def test_domain_and_subdomain():
    assert url_matches("https://www.sec.gov/rules/x", "sec.gov")
    assert url_matches("https://efts.sec.gov/LATEST", "sec.gov")
    assert not url_matches("https://fakesec.gov.example.com/x", "sec.gov")
    assert not url_matches("https://notsec.com", "sec.gov")


def test_path_entries_require_prefix():
    e = "github.com/open-webui/open-webui/releases"
    assert url_matches("https://github.com/open-webui/open-webui/releases/tag/v1", e)
    assert not url_matches("https://github.com/someone/else", e)


def test_suffix_and_gold_extra():
    assert is_authoritative("https://www.irs.gov/pub", [], D, S)
    assert not is_authoritative("https://blog.example.com", [], D, S)
    assert is_authoritative("https://docs.openwebui.com/x", ["docs.openwebui.com"], D, S)


def test_source_quality_share_and_dedup():
    urls = ["https://sec.gov/a", "https://sec.gov/a", "https://medium.com/b"]
    assert source_quality(urls, [], D, S) == 0.5
    assert source_quality([], [], D, S) is None
