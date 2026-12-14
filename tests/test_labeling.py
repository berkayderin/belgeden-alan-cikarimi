from src.donut.model import parse_sequence, target_sequence
from src.layoutlmv3.labeling import LABELS, bio_labels, decode, split_line_words


def _w(text, x=0):
    return {"text": text, "bbox": [x, 0, x + 10, 10]}


def test_bio_labels():
    words = [_w(t) for t in "OJC MARKETING SDN BHD Date 15/01/2019 TOTAL RM 193.00".split()]
    gold = {"company": "OJC MARKETING SDN BHD", "date": "15/01/2019", "address": "", "total": "193.00"}
    labels = bio_labels(words, gold)
    assert labels[:4] == ["B-COMPANY", "I-COMPANY", "I-COMPANY", "I-COMPANY"]
    assert labels[5] == "B-DATE"
    assert labels[8] == "B-TOTAL"
    assert labels[4] == labels[6] == labels[7] == "O"


def test_split_line_words():
    words = split_line_words([{"text": "AB CD", "bbox": [0, 0, 50, 10]}])
    assert [w["text"] for w in words] == ["AB", "CD"]
    assert words[0]["bbox"][0] == 0 and words[1]["bbox"][2] == 50


def test_decode_picks_most_confident_span():
    words = [_w(t) for t in ["9.00", "x", "12.00"]]
    o, bt = LABELS.index("O"), LABELS.index("B-TOTAL")
    probs = []
    for conf in (0.6, None, 0.9):
        p = [0.0] * len(LABELS)
        if conf is None:
            p[o] = 1.0
        else:
            p[bt], p[o] = conf, 1 - conf
        probs.append(p)
    assert decode(words, probs)["total"] == "12.00"


def test_donut_sequence_roundtrip():
    gold = {"company": "A SDN BHD", "date": "01/02/2018", "address": "JALAN 1", "total": "9.00"}
    assert parse_sequence(target_sequence(gold)) == gold
    assert parse_sequence("<s_company>A<s_date>01/02/2018")["company"] == "A"
