"""İki bölünme üretir ve data/splits/ altına yazar.

standard.json : SROIE'nin kendi 626 eğitim / 347 test ayrımı.
template.json : şablon ayrık bölünme (Laatiri ve ark., 2023 fikri). Fişler satıcıya
                (company alanına) göre gruplanır; bir satıcının bütün fişleri ya
                eğitimde ya testte olur. Test payı standart bölünmedekiyle aynı
                tutulur (~%36). Gruplar seed=42 ile karıştırılır.

Kullanım:
    python scripts/make_splits.py
"""
import json
import random
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.data import SEED, SPLITS, SROIE, load_gold  # noqa: E402


def vendor_key(company):
    """Aynı satıcının yazım farklarını birleştirir: büyük harf, yalnızca harf ve rakam."""
    return re.sub(r"[^A-Z0-9]", "", company.upper())


def main():
    train = sorted(p.stem for p in (SROIE / "train" / "key").glob("*.json"))
    test = sorted(p.stem for p in (SROIE / "test" / "key").glob("*.json"))
    SPLITS.mkdir(parents=True, exist_ok=True)
    (SPLITS / "standard.json").write_text(json.dumps({"train": train, "test": test}, indent=1))

    groups = defaultdict(list)
    for doc_id in train + test:
        groups[vendor_key(load_gold(doc_id)["company"])].append(doc_id)
    keys = sorted(groups)
    random.Random(SEED).shuffle(keys)

    target = len(test)
    t_test, t_train = [], []
    for k in keys:
        (t_test if len(t_test) < target else t_train).extend(groups[k])
    (SPLITS / "template.json").write_text(
        json.dumps({"train": sorted(t_train), "test": sorted(t_test)}, indent=1))

    # Standart bölünmede test fişlerinin kaçının satıcısı eğitimde de var?
    train_vendors = {vendor_key(load_gold(d)["company"]) for d in train}
    seen = sum(vendor_key(load_gold(d)["company"]) in train_vendors for d in test)
    print(f"standard: {len(train)} eğitim / {len(test)} test; "
          f"testin %{100 * seen / len(test):.1f}'inin satıcısı eğitimde de var")
    print(f"template: {len(t_train)} eğitim / {len(t_test)} test; "
          f"{len(groups)} farklı satıcı, ortak satıcı yok")


if __name__ == "__main__":
    main()
