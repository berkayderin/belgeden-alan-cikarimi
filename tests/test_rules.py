from src.rules.extractor import extract, group_rows


def _row(y, *cells):
    """Aynı satırdaki kelimeler; x konumu sırayla artar."""
    return [{"text": t, "bbox": [i * 200, y, i * 200 + 150, y + 20]} for i, t in enumerate(cells)]


RECEIPT = (
    _row(0, "*** COPY ***")
    + _row(30, "OJC MARKETING SDN BHD (538358-H)")
    + _row(60, "NO 2&4, JALAN BAYU 4,")
    + _row(90, "81750 MASAI, JOHOR Tel:07-388 2218")
    + _row(120, "Date: 15/01/2019")
    + _row(150, "TOTAL SALES (EXCLUDING GST) :", "193.00")
    + _row(180, "ROUNDING", "-0.01")
    + _row(210, "TOTAL ROUNDED", "RM 192.99")
    + _row(240, "CASH", "200.00")
)


def test_group_rows_joins_same_line():
    rows = group_rows(_row(0, "TOTAL", "9.00") + _row(40, "CASH", "10.00"))
    assert [r["text"] for r in rows] == ["TOTAL 9.00", "CASH 10.00"]


def test_extract_fields():
    pred = extract(RECEIPT)
    assert pred["company"] == "OJC MARKETING SDN BHD"
    assert pred["address"] == "NO 2&4, JALAN BAYU 4, 81750 MASAI, JOHOR"
    assert pred["date"] == "15/01/2019"
    assert pred["total"] == "192.99"


def test_split_company_name():
    words = _row(0, "PASARAYA BORONG PINTAR") + _row(30, "SDN BHD") + _row(60, "JALAN 1")
    assert extract(words)["company"] == "PASARAYA BORONG PINTAR SDN BHD"
