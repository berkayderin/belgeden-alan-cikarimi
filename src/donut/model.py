"""C yöntemi: Donut (OCR'sız). Görüntüden doğrudan alan dizisi üretir.

Hedef dizi biçimi:
    <s_sroie><s_company>...</s_company><s_date>...</s_date><s_address>...</s_address><s_total>...</s_total></s>
"""
import re

import torch
from transformers import DonutProcessor, VisionEncoderDecoderModel

from src.data import FIELDS

TASK = "<s_sroie>"
FIELD_TOKENS = [t for f in FIELDS for t in (f"<s_{f}>", f"</s_{f}>")]
IMAGE_SIZE = {"height": 1280, "width": 960}
MAX_LEN = 192
DEVICE = "mps" if torch.backends.mps.is_available() else ("cuda" if torch.cuda.is_available() else "cpu")


def target_sequence(gold):
    return "".join(f"<s_{f}>{(gold.get(f) or '').strip()}</s_{f}>" for f in FIELDS)


def parse_sequence(seq):
    """Üretilen diziden alanları çıkarır; kapanmamış etiket olursa sona kadar alır."""
    out = {}
    for f in FIELDS:
        m = re.search(rf"<s_{f}>(.*?)(</s_{f}>|<s_|$)", seq, re.S)
        out[f] = m.group(1).strip() if m else ""
    return out


def setup_processor(processor):
    processor.image_processor.size = dict(IMAGE_SIZE)
    processor.image_processor.do_align_long_axis = False
    return processor


class DonutExtractor:
    """Eğitilmiş Donut ile tek fiş tahmini; demo ve bozulma deneyi bunu kullanır."""

    def __init__(self, model_dir, device=DEVICE):
        self.processor = setup_processor(DonutProcessor.from_pretrained(model_dir))
        self.model = VisionEncoderDecoderModel.from_pretrained(model_dir).to(device).eval()
        self.device = device
        self.task_id = self.processor.tokenizer.convert_tokens_to_ids(TASK)

    @torch.no_grad()
    def __call__(self, image):
        pixel_values = self.processor(image.convert("RGB"), return_tensors="pt").pixel_values.to(self.device)
        tok = self.processor.tokenizer
        out = self.model.generate(
            pixel_values,
            decoder_input_ids=torch.tensor([[self.task_id]], device=self.device),
            max_length=MAX_LEN, num_beams=1,
            pad_token_id=tok.pad_token_id, eos_token_id=tok.eos_token_id,
            bad_words_ids=[[tok.unk_token_id]], use_cache=True,
        )
        seq = tok.batch_decode(out)[0]
        seq = seq.replace(tok.eos_token, "").replace(tok.pad_token, "").replace(TASK, "")
        return parse_sequence(seq)
