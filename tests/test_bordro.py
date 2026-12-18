"""Luca bordro metin ayrıştırma ve PDF bölme birim testleri (sentetik verilerle)."""

from __future__ import annotations

from pathlib import Path

import pytest
from pypdf import PdfReader, PdfWriter

from bordro_bol.cli import main
from bordro_bol.parser import format_company_folder, parse_luca_page_text
from bordro_bol.splitter import split_bordro_pdf


def test_parse_luca_company_before_and_after_label() -> None:
    text_before = (
        "XYZ LOJİSTİK LİMİTED ŞİRKETİİşyeri :\n"
        "Ad Soyad : AHMET YILMAZ\n"
        "Dönem : 12/2025\n"
        "Vatandaş No : 11111111110\n"
    )
    meta = parse_luca_page_text(text_before, 0)
    assert meta.sirket == "XYZ LOJİSTİK LİMİTED ŞİRKETİ"
    assert meta.ad_soyad == "AHMET YILMAZ"
    assert meta.donem == "202512"
    assert meta.tckn == "11111111110"
    assert meta.tckn_son4 == "1110"
    assert format_company_folder(meta.sirket, ascii_only=True) == "XYZ_LOJISTIK_LTD"

    text_after = (
        "İşyeri : ORNEK A.S.\n"
        "Ad Soyad : AYSE DEMIR\n"
        "Dönem : 01/2026\n"
        "Vatandaşlık No : 22222222224\n"
    )
    meta2 = parse_luca_page_text(text_after, 1)
    assert meta2.sirket == "ORNEK A.S."
    assert meta2.donem == "202601"
    assert meta2.tckn_son4 == "2224"


def test_cli_splits_pages_and_uses_tckn_last4_on_name_collision(
    tmp_path: Path, monkeypatch
) -> None:
    sample_pdf = tmp_path / "toplu_bordro.pdf"
    writer = PdfWriter()
    for _ in range(3):
        writer.add_blank_page(width=595, height=842)
    with sample_pdf.open("wb") as fh:
        writer.write(fh)

    fake_texts = [
        (
            "XYZ LİMİTED ŞİRKETİİşyeri :\nAd Soyad : ALİ KAYA\n"
            "Dönem : 12/2025\nVatandaş No : 10000001234\n"
        ),
        (
            "XYZ LİMİTED ŞİRKETİİşyeri :\nAd Soyad : ALİ KAYA\n"
            "Dönem : 12/2025\nVatandaş No : 20000005678\n"
        ),
        (
            "XYZ LİMİTED ŞİRKETİİşyeri :\nAd Soyad : VELİ CAN\n"
            "Dönem : 12/2025\nVatandaş No : 30000009999\n"
        ),
    ]
    calls = iter(fake_texts)

    def _fake_extract(self) -> str:
        return next(calls)

    monkeypatch.setattr("pypdf._page.PageObject.extract_text", _fake_extract)

    out_dir = tmp_path / "cikti"
    rc = main([str(sample_pdf), "--output-dir", str(out_dir), "--sirket", "XYZ_LTD", "--ascii"])
    assert rc == 0

    p1 = out_dir / "XYZ_LTD" / "202512_ALI_KAYA_Bordro_1234.pdf"
    p2 = out_dir / "XYZ_LTD" / "202512_ALI_KAYA_Bordro_5678.pdf"
    p3 = out_dir / "XYZ_LTD" / "202512_VELI_CAN_Bordro.pdf"
    assert p1.is_file()
    assert p2.is_file()
    assert p3.is_file()
    assert len(PdfReader(str(p1)).pages) == 1


def test_override_donem_formats_and_missing_tckn_refuses_plaintext(
    tmp_path: Path, monkeypatch
) -> None:
    meta = parse_luca_page_text("Ad Soyad : TEST\n", 0, override_donem="12/2025")
    assert meta.donem == "202512"
    meta_dash = parse_luca_page_text("Ad Soyad : TEST\n", 0, override_donem="2026-03")
    assert meta_dash.donem == "202603"

    sample_pdf = tmp_path / "no_tckn.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=595, height=842)
    with sample_pdf.open("wb") as fh:
        writer.write(fh)

    monkeypatch.setattr(
        "pypdf._page.PageObject.extract_text",
        lambda _self: "İşyeri : ORNEK A.S.\nAd Soyad : ISIMSIZ\nDönem : 12/2025\n",
    )
    out_dir = tmp_path / "out"
    with pytest.raises(ValueError, match="TCKN bulunamadı"):
        split_bordro_pdf(sample_pdf, out_dir, encrypt_with_tckn=True)
    assert list(out_dir.rglob("*.pdf")) == []
