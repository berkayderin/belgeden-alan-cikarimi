"""B yöntemi: LayoutLMv3-base'i SROIE'de token sınıflandırma (BIO) için ince ayarlar ve test eder.

--ocr tesseract : B  (Tesseract kelimeleri; A ile aynı OCR)
--ocr gt        : B* (veri setinin hatasız OCR'ı)

Uzun fişler kelime pencerelerine bölünür (WINDOW kelime, STRIDE örtüşme); test sırasında
bir kelimenin olasılığı, içinde geçtiği pencerelerin ortalamasıdır.

Kullanım:
    python -m src.layoutlmv3.train --split standard --ocr tesseract
    python -m src.layoutlmv3.train --split standard --ocr tesseract --predict-only
    python -m src.layoutlmv3.train --split standard --ocr tesseract --predict-only --eval-split tr_fis
"""
import argparse
import json
import random
import time

import numpy as np
import torch
from PIL import Image
from transformers import (LayoutLMv3ForTokenClassification, LayoutLMv3Processor,
                          get_linear_schedule_with_warmup)

from src.data import ROOT, SEED, image_path, load_gold, load_ocr_words, load_split
from src.layoutlmv3.labeling import LABEL2ID, LABELS, bio_labels, decode, prepare_words

BASE = "microsoft/layoutlmv3-base"
WINDOW, STRIDE = 150, 50
DEVICE = "mps" if torch.backends.mps.is_available() else ("cuda" if torch.cuda.is_available() else "cpu")


def set_seed(seed=SEED):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def norm_boxes(words, size):
    w, h = size
    return [[max(0, min(1000, int(1000 * v / s))) for v, s in zip(b["bbox"], (w, h, w, h))] for b in words]


def windows(n):
    """[0, n) aralığını örtüşen pencerelere böler."""
    if n <= WINDOW:
        return [(0, n)]
    out, start = [], 0
    while True:
        end = min(n, start + WINDOW)
        out.append((start, end))
        if end == n:
            return out
        start = end - STRIDE


def encode(processor, image, words, boxes, labels=None):
    enc = processor(
        image, [w["text"] for w in words], boxes=boxes,
        word_labels=[LABEL2ID[l] for l in labels] if labels else None,
        truncation=True, max_length=512, padding="max_length", return_tensors="pt",
    )
    return enc


def build_train(processor, ids, ocr):
    items = []
    for doc_id in ids:
        words = prepare_words(load_ocr_words(doc_id, ocr), ocr)
        if not words:
            continue
        image = Image.open(image_path(doc_id)).convert("RGB")
        labels = bio_labels(words, load_gold(doc_id))
        boxes = norm_boxes(words, image.size)
        for s, e in windows(len(words)):
            enc = encode(processor, image, words[s:e], boxes[s:e], labels[s:e])
            items.append({k: v[0] for k, v in enc.items()})
    return items


def train(args, processor, out_dir):
    set_seed()
    items = build_train(processor, load_split(args.split, "train"), args.ocr)
    print(f"{len(items)} eğitim penceresi, cihaz: {DEVICE}", flush=True)
    model = LayoutLMv3ForTokenClassification.from_pretrained(
        args.init or BASE, num_labels=len(LABELS), id2label=dict(enumerate(LABELS)),
        label2id=LABEL2ID).to(DEVICE)
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.01)
    steps = args.epochs * ((len(items) + args.bs - 1) // args.bs)
    sched = get_linear_schedule_with_warmup(opt, int(0.1 * steps), steps)
    g = torch.Generator().manual_seed(SEED)
    amp = DEVICE == "cuda"  # GPU (T4): fp16 karma duyarlık
    scaler = torch.amp.GradScaler("cuda", enabled=amp)
    model.train()
    t0 = time.time()
    for ep in range(args.epochs):
        order = torch.randperm(len(items), generator=g).tolist()
        total = 0.0
        for b in range(0, len(order), args.bs):
            batch = [items[i] for i in order[b:b + args.bs]]
            inputs = {k: torch.stack([x[k] for x in batch]).to(DEVICE) for k in batch[0]}
            with torch.autocast("cuda", dtype=torch.float16, enabled=amp):
                loss = model(**inputs).loss
            scaler.scale(loss).backward()
            scaler.unscale_(opt)
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            scaler.step(opt)
            scaler.update()
            sched.step()
            opt.zero_grad()
            total += loss.item() * len(batch)
        print(f"epoch {ep + 1}/{args.epochs}  loss {total / len(items):.4f}  "
              f"{(time.time() - t0) / 60:.1f} dk", flush=True)
    model.save_pretrained(out_dir)
    processor.save_pretrained(out_dir)
    return model


class Predictor:
    """Eğitilmiş modelle tek fiş tahmini; demo da bunu kullanır."""

    def __init__(self, model_dir, device=DEVICE):
        self.processor = LayoutLMv3Processor.from_pretrained(model_dir, apply_ocr=False)
        self.model = LayoutLMv3ForTokenClassification.from_pretrained(model_dir).to(device).eval()
        self.device = device

    @torch.no_grad()
    def __call__(self, image, words):
        """words: prepare_words'ten geçmiş kelimeler. Döndürür: alanlar sözlüğü."""
        if not words:
            return {f: "" for f in ("company", "date", "address", "total")}
        image = image.convert("RGB")
        boxes = norm_boxes(words, image.size)
        probs = np.zeros((len(words), len(LABELS)))
        counts = np.zeros(len(words))
        for s, e in windows(len(words)):
            enc = encode(self.processor, image, words[s:e], boxes[s:e])
            word_ids = enc.word_ids(0)
            out = self.model(**{k: v.to(self.device) for k, v in enc.items()}).logits[0]
            p = torch.softmax(out, -1).cpu().numpy()
            seen = set()
            for t, wid in enumerate(word_ids):
                if wid is None or wid in seen:
                    continue  # her kelimenin ilk alt parçası
                seen.add(wid)
                probs[s + wid] += p[t]
                counts[s + wid] += 1
        keep = counts > 0
        probs[keep] /= counts[keep, None]
        probs[~keep, LABEL2ID["O"]] = 1.0  # kesilen kelimeler: O
        return decode(words, probs.tolist())


def predict(args, model_dir):
    pred_fn = Predictor(model_dir)
    ocr_sec = 0.0
    timing = ROOT / "data" / "ocr" / "tesseract_timing.json"
    if args.ocr == "tesseract" and timing.exists():
        ocr_sec = json.loads(timing.read_text())["seconds_per_doc"]
    name = "layoutlmv3" if args.ocr == "tesseract" else "layoutlmv3star"
    split = args.eval_split or args.split
    ft = "_ft" if args.split == "tr_fis" else ""  # Türkçe fişlerle ince ayarlı model
    out = ROOT / "results" / "preds" / f"{name}_{args.ocr}_{split}{ft}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w") as fh:
        for doc_id in load_split(split, "test"):
            words = prepare_words(load_ocr_words(doc_id, args.ocr), args.ocr)
            image = Image.open(image_path(doc_id))
            t0 = time.perf_counter()
            pred = pred_fn(image, words)
            secs = time.perf_counter() - t0 + ocr_sec
            fh.write(json.dumps({"id": doc_id, "pred": pred, "seconds": secs,
                                 "ocr_text": " ".join(w["text"] for w in words)},
                                ensure_ascii=False) + "\n")
    print(f"tahminler: {out}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="standard", choices=["standard", "template", "tr_fis"])
    ap.add_argument("--ocr", default="tesseract", choices=["tesseract", "gt"])
    ap.add_argument("--eval-split", choices=["standard", "template", "tr_fis"],
                    help="farklı bir kümede test (ör. tr_fis); verilmezse --split")
    ap.add_argument("--epochs", type=int, default=10)
    ap.add_argument("--bs", type=int, default=4)
    ap.add_argument("--lr", type=float, default=3e-5)
    ap.add_argument("--predict-only", action="store_true")
    ap.add_argument("--init", help="başlangıç modeli (ör. SROIE'de eğitilmiş klasör); verilmezse " + BASE)
    args = ap.parse_args()

    model_dir = ROOT / "models" / f"layoutlmv3_{args.ocr}_{args.split}"
    if not args.predict_only:
        processor = LayoutLMv3Processor.from_pretrained(BASE, apply_ocr=False)
        train(args, processor, model_dir)
    predict(args, model_dir)


if __name__ == "__main__":
    main()
