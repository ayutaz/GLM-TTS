# Copyright (c) 2025 Zhipu AI Inc (authors: CogAudio Group Members)
#
# Minimal Japanese G2P wrapper using pyopenjtalk.
# - Normalizes text (NFKC, number to kanji, punctuation unification, long sound handling)
# - Converts to phoneme list with mora separators compatible with GLM-TTS (<|PH|> formatting handled in frontend)
# - Keeps punctuation tokens so downstream alignment can preserve pauses.

import re
import unicodedata
from typing import List

import pyopenjtalk
from num2words import num2words

# Punctuation set used in GLM frontend
PUNCTUATION_CHARS = "。？！；：、.?!;:,，'"  # reuse string form to avoid importing cosyvoice.utils to prevent cycles


# --- Normalization helpers ---
_REPLACE_MAP = {
    "：": ",",
    "；": ",",
    "，": ",",
    "。": ".",
    "！": "!",
    "？": "?",
    "…": "...",
    "···": "...",
    "・・・": "...",
    "·": ",",
    "・": ",",
    "、": ",",
    "“": "'",
    "”": "'",
    '"': "'",
    "‘": "'",
    "’": "'",
    "（": "'",
    "）": "'",
    "《": "'",
    "》": "'",
    "【": "'",
    "】": "'",
    "[": "'",
    "]": "'",
    "（": "'",
    "）": "'",
}

_REPLACE_PATTERN = re.compile("|".join(re.escape(p) for p in _REPLACE_MAP))
_CURRENCY_MAP = {"$": "ドル", "¥": "円", "£": "ポンド", "€": "ユーロ"}
_CURRENCY_PATTERN = re.compile(r"([$¥£€])([0-9.]*[0-9])")
_NUMBER_PATTERN = re.compile(r"[0-9]+(\.[0-9]+)?")
_NUMBER_WITH_SEPARATOR_PATTERN = re.compile("[0-9]{1,3}(,[0-9]{3})+")


def _convert_numbers(text: str) -> str:
    text = _NUMBER_WITH_SEPARATOR_PATTERN.sub(lambda m: m[0].replace(",", ""), text)
    text = _CURRENCY_PATTERN.sub(lambda m: m[2] + _CURRENCY_MAP.get(m[1], m[1]), text)
    text = _NUMBER_PATTERN.sub(lambda m: num2words(m[0], lang="ja"), text)
    return text


def normalize_text_ja(text: str) -> str:
    """Lightweight JA text normalization for G2P."""
    if text is None:
        return ""

    res = unicodedata.normalize("NFKC", text)
    res = res.replace("~", "ー").replace("～", "ー").replace("〜", "ー")
    res = _convert_numbers(res)
    res = _REPLACE_PATTERN.sub(lambda m: _REPLACE_MAP[m.group()], res)

    # Keep only kana/kanji/latin/punctuation/long vowel
    allowed = (
        r"\u3040-\u309F"  # hiragana
        r"\u30A0-\u30FF"  # katakana
        r"\uff65-\uff9f"  # half width kana
        r"\u4E00-\u9FFF\u3400-\u4DBF"  # CJK
        r"\u0041-\u005A\u0061-\u007A"  # ascii letters
        r"\.!,\?'\-ー"
    )
    res = re.sub(fr"[^{allowed}]+", "", res)
    return res


# --- Phoneme conversion ---
_VOWELS = {"a", "i", "u", "e", "o", "N"}


def _kata_to_phonemes(kata: str) -> List[str]:
    """Use pyopenjtalk to convert katakana to phoneme tokens."""
    phoneme_str = pyopenjtalk.g2p(kata, kana=False)
    return phoneme_str.split()


def _append_mora(parts: List[str], out: List[str]):
    """Format one mora into GLM phoneme pieces with separators."""
    if not parts:
        return
    if len(parts) == 1:
        out.append(parts[0])
        out.append("-")
        return
    consonant = "".join(parts[:-1])
    vowel = parts[-1]
    if consonant:
        out.extend([consonant, "|", vowel, "-"])
    else:
        out.extend([vowel, "-"])


def _tokens_with_separators(phones: List[str]) -> List[str]:
    res: List[str] = []
    current: List[str] = []

    for ph in phones:
        # Map pauses to punctuation so downstream keeps them
        if ph in {"pau", "sil"}:
            _append_mora(current, res)
            current = []
            res.append("。")
            continue
        if ph in PUNCTUATION_CHARS:
            _append_mora(current, res)
            current = []
            res.append(ph)
            continue
        if ph == "cl":
            ph = "q"  # unify with Style-Bert-VITS2 convention

        # mora boundary when we see a vowel or nasal/促音
        current.append(ph)
        if ph in _VOWELS or ph == "q":
            _append_mora(current, res)
            current = []

    _append_mora(current, res)
    # drop trailing separator
    if res and res[-1] == "-":
        res.pop()
    return res


class G2P_ja:
    """Minimal wrapper to match GLM-TTS G2P interface."""

    def __call__(self, text, strip=True) -> List[List[str]]:
        if isinstance(text, str):
            text_list = [text]
        else:
            text_list = list(text)

        outputs = []
        for raw in text_list:
            norm = normalize_text_ja(raw)
            parts = pyopenjtalk.run_frontend(norm)
            phones_with_punct: List[str] = []
            for p in parts:
                word = p["string"]
                yomi = p["pron"].replace("’", "")
                if yomi == "、":
                    # punctuation block
                    for ch in word:
                        if ch in PUNCTUATION_CHARS:
                            phones_with_punct.append(ch)
                    continue
                if yomi == "？":
                    yomi = "?"
                phones_with_punct.extend(_kata_to_phonemes(yomi))

            outputs.append(_tokens_with_separators(phones_with_punct))

        return outputs


def process_one_ja(text: str, tokenizer: G2P_ja) -> List[str]:
    """Mirror of utils.glm_g2p.process_one for JA."""
    return tokenizer([text.strip()])[0]
