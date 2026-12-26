from src.autofill import extract_meta


def test_extract_meta_basic():
    html = '''<html><head>
    <meta property="og:title" content="หูฟังไร้สาย รุ่น X">
    <meta property="og:image" content="https://cdn.example/x.jpg">
    </head></html>'''
    name, image = extract_meta(html)
    assert name == "หูฟังไร้สาย รุ่น X"
    assert image == "https://cdn.example/x.jpg"


def test_extract_meta_falls_back_to_title_tag():
    html = "<html><head><title>ของดี</title></head></html>"
    name, image = extract_meta(html)
    assert name == "ของดี"
    assert image is None
