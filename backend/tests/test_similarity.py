from app.services.similarity import similarity, extract_ticker

def test_wording_variation_has_similarity():
    a="XYZ stock will double in 3 days buy immediately"
    b="XYZ shares will give 100 percent returns in 72 hours buy now"
    assert similarity(a,b) > 0.15

def test_ticker_extraction_requires_explicit_marker():
    assert extract_ticker("Ticker: XYZ may rise") == "XYZ"
    assert extract_ticker("This stock is interesting") == ""
