"""Crop the app screenshots used on the slides. Sources are real screenshots in docs/img/demo/ (synthetic files only).

    python submission/deck/make_assets.py
"""
from pathlib import Path

from PIL import Image

IMG = Path(__file__).resolve().parents[2] / "docs" / "img"
CROPS = {  # name: (source, (left, top, right, bottom))
    "before_button": ("before_1_previous_card", (8, 262, 832, 616)),
    "before_ready": ("before_2_previous_ready_wrong", (78, 196, 920, 552)),
    "card_evidence": ("03_break_card", (8, 12, 832, 700)),
    "record_question": ("04_record_form", (8, 468, 832, 668)),
    "what_changed": ("05_what_changed", (0, 395, 852, 700)),
    "batch_vault": ("02_two_statements", (372, 215, 1208, 735)),
}

if __name__ == "__main__":
    out = IMG / "deck"
    out.mkdir(exist_ok=True)
    for name, (src, box) in CROPS.items():
        Image.open(IMG / "demo" / f"{src}.png").crop(box).save(out / f"{name}.png", optimize=True)
        print("wrote docs/img/deck/" + name + ".png")
