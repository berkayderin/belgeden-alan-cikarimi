from src.eval.normalize import norm_date, norm_text, norm_total, parse_amount


def test_dates():
    assert norm_date("25/12/2018") == "2018-12-25"
    assert norm_date("15-01-19") == "2019-01-15"
    assert norm_date("2018-01-02") == "2018-01-02"
    assert norm_date("02 JAN 2018") == "2018-01-02"
    assert norm_date("JAN 02, 2018") == "2018-01-02"
    assert norm_date("4/22/2018") == "2018-04-22"
    assert norm_date("20180304") == "2018-03-04"
    assert norm_date("25032018") == "2018-03-25"
    assert norm_date("25.10.2026") == "2026-10-25"
    assert norm_date("25 Eki 2026") == "2026-10-25"


def test_amounts():
    assert norm_total("RM 72.50") == "72.50"
    assert norm_total("1,234.50") == "1234.50"
    assert norm_total("1.234,50") == "1234.50"
    assert norm_total("9") == "9.00"
    assert parse_amount("abc") is None


def test_text():
    assert norm_text("  book ta .k (taman  daya) sdn bhd ") == "BOOK TA.K(TAMAN DAYA)SDN BHD"


def test_turkish_i():
    assert norm_text("Teknosa İç ve Dış Tic. A.Ş.") == norm_text("TEKNOSA IÇ VE DIŞ TİC. A.Ş.")
    assert norm_text("ŞOK") != norm_text("SOK")
