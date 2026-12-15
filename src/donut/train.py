"""C yöntemi: Donut'ı SROIE'de ince ayarlar ve test eder.

Başlangıç: naver-clova-ix/donut-base-finetuned-cord-v2 (fişlerde önceden ayarlanmış, MIT lisanslı).
Görüntü 1280x960'a küçültülür (bellek için). Batch 1 + gradyan biriktirme.

Kullanım:
    python -m src.donut.train --split standard
    python -m src.donut.train --split standard --predict-only
"""
import argparse
import json
import random
import time

import numpy as np
import torch
from PIL import Image
from transformers import DonutProcessor, VisionEncoderDecoderModel, get_linear_schedule_with_warmup

from src.data import ROOT, SEED, image_path, load_gold, load_split
from src.donut.model import (DEVICE, FIELD_TOKENS, IMAGE_SIZE, MAX_LEN, TASK, DonutExtractor,
                             setup_processor, target_sequence)

BASE = "naver-clova-ix/donut-base-finetuned-cord-v2"


def set_seed(seed=SEED):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def load_base():
    processor = setup_processor(DonutProcessor.from_pretrained(BASE))
    model = VisionEncoderDecoderModel.from_pretrained(BASE)
    tok = processor.tokenizer
    tok.add_special_tokens({"additional_special_tokens": [TASK, *FIELD_TOKENS]})
    model.decoder.resize_token_embeddings(len(tok))
    model.config.encoder.image_size = [IMAGE_SIZE["height"], IMAGE_SIZE["width"]]
    model.config.decoder.max_length = MAX_LEN
    model.config.pad_token_id = tok.pad_token_id
    model.config.decoder_start_token_id = tok.convert_tokens_to_ids(TASK)
    return processor, model


def build_items(processor, ids):
    tok = processor.tokenizer
    items = []
    for doc_id in ids:
        seq = target_sequence(load_gold(doc_id)) + tok.eos_token
        ids_ = tok(seq, add_special_tokens=False, max_length=MAX_LEN, truncation=True,
                   padding="max_length", return_tensors="pt").input_ids[0]
        labels = ids_.clone()
        labels[labels == tok.pad_token_id] = -100
        items.append((doc_id, labels))  # görüntü her adımda yüklenir (bellek için)
    return items


def pixels(processor, doc_id):
    return processor(Image.open(image_path(doc_id)).convert("RGB"), return_tensors="pt").pixel_values


def load_init(model_dir):
    """Daha önce eğitilmiş Donut'tan devam (özel belirteçler zaten ekli)."""
    processor = setup_processor(DonutProcessor.from_pretrained(model_dir))
    return processor, VisionEncoderDecoderModel.from_pretrained(model_dir)


def train(args, out_dir):
    set_seed()
    processor, model = load_init(args.init) if args.init else load_base()
    model.to(DEVICE)
    items = build_items(processor, load_split(args.split, "train"))
    print(f"{len(items)} eğitim fişi, cihaz: {DEVICE}", flush=True)
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.01)
    steps = args.epochs * len(items) // args.accum
    sched = get_linear_schedule_with_warmup(opt, int(0.1 * steps), steps)
    g = torch.Generator().manual_seed(SEED)
    amp = DEVICE == "cuda"  # GPU (T4): fp16 karma duyarlık
    scaler = torch.amp.GradScaler("cuda", enabled=amp)
    model.train()
    t0 = time.time()
    for ep in range(args.epochs):
        order = torch.randperm(len(items), generator=g).tolist()
        total = 0.0
        for n, i in enumerate(order, 1):
            doc_id, labels = items[i]
            with torch.autocast("cuda", dtype=torch.float16, enabled=amp):
                loss = model(pixel_values=pixels(processor, doc_id).to(DEVICE),
                             labels=labels[None].to(DEVICE)).loss
            scaler.scale(loss / args.accum).backward()
            total += loss.item()
            if n % args.accum == 0 or n == len(order):
                scaler.unscale_(opt)
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                scaler.step(opt)
                scaler.update()
                sched.step()
                opt.zero_grad()
            if n % 100 == 0:
                print(f"  epoch {ep + 1} adım {n}/{len(order)} loss {total / n:.4f} "
                      f"{(time.time() - t0) / 60:.1f} dk", flush=True)
        print(f"epoch {ep + 1}/{args.epochs}  loss {total / len(order):.4f}  "
              f"{(time.time() - t0) / 60:.1f} dk", flush=True)
    model.save_pretrained(out_dir)
    processor.save_pretrained(out_dir)


def predict(args, model_dir):
    extractor = DonutExtractor(model_dir)
    split = args.eval_split or args.split
    ft = "_ft" if args.split == "tr_fis" else ""  # Türkçe fişlerle ince ayarlı model
    out = ROOT / "results" / "preds" / f"donut_{split}{ft}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w") as fh:
        for doc_id in load_split(split, "test"):
            image = Image.open(image_path(doc_id))
            t0 = time.perf_counter()
            pred = extractor(image)
            secs = time.perf_counter() - t0
            fh.write(json.dumps({"id": doc_id, "pred": pred, "seconds": secs}, ensure_ascii=False) + "\n")
    print(f"tahminler: {out}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="standard", choices=["standard", "template", "tr_fis"])
    ap.add_argument("--eval-split", choices=["standard", "template", "tr_fis"],
                    help="farklı bir kümede test (ör. tr_fis); verilmezse --split")
    ap.add_argument("--epochs", type=int, default=5)
    ap.add_argument("--accum", type=int, default=4)
    ap.add_argument("--lr", type=float, default=3e-5)
    ap.add_argument("--predict-only", action="store_true")
    ap.add_argument("--init", help="başlangıç modeli (ör. SROIE'de eğitilmiş klasör); verilmezse " + BASE)
    args = ap.parse_args()

    model_dir = ROOT / "models" / f"donut_{args.split}"
    if not args.predict_only:
        train(args, model_dir)
    predict(args, model_dir)


if __name__ == "__main__":
    main()
