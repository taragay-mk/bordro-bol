"""Luca Ücret Hesap Pusulası sayfa metni ayrıştırma ve dosya adı temizleme."""

from __future__ import annotations

import re
from dataclasses import dataclass

DEFAULT_TEMPLATE = "{sirket}/{donem}_{ad_soyad}_Bordro.pdf"
MONTH_FOLDER_TEMPLATE = "{sirket}/{donem}/{donem}_{ad_soyad}_Bordro.pdf"

_COMPANY_SUFFIX_SUBS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\bANONİM\s+ŞİRKETİ\b", re.IGNORECASE), "AS"),
    (re.compile(r"\bLİMİTED\s+ŞİRKETİ\b", re.IGNORECASE), "LTD"),
    (re.compile(r"\bSANAYİ\s+VE\s+TİCARET\b", re.IGNORECASE), "SAN_TIC"),
    (re.compile(r"\bTİCARET\s+VE\s+SANAYİ\b", re.IGNORECASE), "TIC_SAN"),
)

_TR_ASCII_MAP = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")


@dataclass(frozen=True, slots=True)
class BordroMeta:
    page_index: int
    ad_soyad: str
    sirket: str
    donem: str  # YYYYMM
    tckn: str

    @property
    def yil(self) -> str:
        return self.donem[:4] if len(self.donem) == 6 else "0000"

    @property
    def ay(self) -> str:
        return self.donem[4:6] if len(self.donem) == 6 else "00"

    @property
    def tckn_son4(self) -> str:
        return self.tckn[-4:] if len(self.tckn) >= 4 else ""


def sanitize_token(text: str, *, ascii_only: bool = False, max_len: int = 60) -> str:
    """Dosya/klasör adı için güvenli, alt çizgili metin üretir."""
    cleaned = re.sub(r'[\\/*?:"<>|]+', " ", (text or "").strip())
    if ascii_only:
        cleaned = cleaned.translate(_TR_ASCII_MAP)
    cleaned = re.sub(r"[\s\-]+", "_", cleaned)
    cleaned = re.sub(r"_+", "_", cleaned).strip("_.")
    return cleaned[:max_len].strip("_.") or "BILINMEYEN"


def format_company_folder(sirket_raw: str, *, ascii_only: bool = False) -> str:
    """Uzun şirket unvanını temiz klasör adına dönüştürür (örn. XYZ_LTD)."""
    text = sirket_raw or ""
    for pattern, repl in _COMPANY_SUFFIX_SUBS:
        text = pattern.sub(repl, text)
    return sanitize_token(text, ascii_only=ascii_only, max_len=50)


def _normalize_override_donem(raw: str) -> str:
    """MM/YYYY, YYYY/MM veya YYYYMM biçimindeki dönem değerini YYYYMM'ye çevirir."""
    text = raw.strip()
    if m := re.fullmatch(r"(\d{2})\D+(\d{4})", text):
        return f"{m.group(2)}{m.group(1)}"
    if m := re.fullmatch(r"(\d{4})\D+(\d{2})", text):
        return f"{m.group(1)}{m.group(2)}"
    return re.sub(r"\D+", "", text)[:6]


def parse_luca_page_text(
    text: str,
    page_index: int,
    *,
    override_sirket: str | None = None,
    override_donem: str | None = None,
) -> BordroMeta:
    """Tek bir Luca Ücret Hesap Pusulası sayfasından Ad Soyad, İşyeri, Dönem ve TCKN çıkarır."""
    ad_soyad = ""
    sirket = ""
    donem = ""
    tckn = ""

    m_ad = re.search(r"Ad\s+Soyad\s*:\s*([^\n\r]+)", text, re.IGNORECASE)
    if m_ad:
        ad_soyad = m_ad.group(1).strip()

    if override_sirket:
        sirket = override_sirket.strip()
    else:
        m_after = re.search(r"İşyeri[ \t]*:[ \t]*([^\n\r]+)", text, re.IGNORECASE)
        if m_after and m_after.group(1).strip():
            sirket = m_after.group(1).strip()
        else:
            m_before = re.search(
                r"([A-ZÇĞİÖŞÜ0-9 .,&()/-]{3,80}?)\s*İşyeri\s*:", text, re.IGNORECASE
            )
            if m_before:
                sirket = m_before.group(1).strip()

    if override_donem:
        donem = _normalize_override_donem(override_donem)
    else:
        m_donem = re.search(r"Dönem\s*:\s*(\d{2})/(\d{4})", text, re.IGNORECASE)
        if m_donem:
            donem = f"{m_donem.group(2)}{m_donem.group(1)}"

    m_tckn = re.search(r"Vatandaş(?:lık)?\s+No\s*:\s*(\d{11})", text, re.IGNORECASE)
    if m_tckn:
        tckn = m_tckn.group(1).strip()

    return BordroMeta(
        page_index=page_index,
        ad_soyad=ad_soyad or f"SAYFA_{page_index + 1:03d}",
        sirket=sirket or "BILINMEYEN_SIRKET",
        donem=donem or "000000",
        tckn=tckn,
    )
