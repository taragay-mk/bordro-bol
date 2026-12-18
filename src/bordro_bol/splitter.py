"""Toplu bordro PDF dosyasını tek sayfalık bireysel PDF'lere bölen motor."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader, PdfWriter

from bordro_bol.parser import (
    DEFAULT_TEMPLATE,
    BordroMeta,
    format_company_folder,
    parse_luca_page_text,
    sanitize_token,
)


@dataclass(frozen=True, slots=True)
class SplitResult:
    page_number: int
    meta: BordroMeta
    output_path: Path
    encrypted: bool


def _unique_path(
    path: Path,
    used: set[Path],
    *,
    force_suffix: str = "",
    overwrite: bool = False,
) -> Path:
    base = path.with_name(f"{path.stem}_{force_suffix}{path.suffix}") if force_suffix else path

    if overwrite and base not in used:
        used.add(base)
        return base

    if base not in used and not base.exists():
        used.add(base)
        return base

    counter = 2
    while True:
        candidate = base.with_name(f"{base.stem}_{counter}{base.suffix}")
        if candidate not in used and (overwrite or not candidate.exists()):
            used.add(candidate)
            return candidate
        counter += 1


def split_bordro_pdf(
    input_pdf: Path,
    output_dir: Path,
    *,
    template: str = DEFAULT_TEMPLATE,
    override_sirket: str | None = None,
    override_donem: str | None = None,
    ascii_names: bool = False,
    encrypt_with_tckn: bool = False,
    overwrite: bool = False,
) -> list[SplitResult]:
    """Toplu bordro PDF dosyasını sayfa bazında böler ve hedef şablona göre kaydeder.

    Aynı PDF içinde birden fazla sayfa aynı dosya adına düşerse (ad-soyad çakışması),
    çakışan her dosyanın sonuna TCKN'nin son 4 hanesi eklenir.
    """
    reader = PdfReader(str(input_pdf))

    # 1. Geçiş: Tüm sayfaları ayrıştır ve ad çakışmalarını önceden tespit et
    prepared: list[tuple[int, BordroMeta, Path]] = []
    for idx, page in enumerate(reader.pages):
        text = page.extract_text() or ""
        meta = parse_luca_page_text(
            text,
            idx,
            override_sirket=override_sirket,
            override_donem=override_donem,
        )
        sirket_token = (
            sanitize_token(override_sirket, ascii_only=ascii_names)
            if override_sirket
            else format_company_folder(meta.sirket, ascii_only=ascii_names)
        )
        ad_token = sanitize_token(meta.ad_soyad, ascii_only=ascii_names)

        rel_str = template.format(
            sirket=sirket_token,
            donem=meta.donem,
            yil=meta.yil,
            ay=meta.ay,
            ad_soyad=ad_token,
            sayfa=f"{idx + 1:03d}",
        )
        prepared.append((idx, meta, output_dir / Path(rel_str)))

    path_counts = Counter(target for _, _, target in prepared)

    # 2. Geçiş: PDF'leri yaz; çakışanlara TCKN son 4 haneyi sonek olarak ekle
    results: list[SplitResult] = []
    used_paths: set[Path] = set()

    for idx, meta, base_target in prepared:
        has_collision = path_counts[base_target] > 1 or (
            not overwrite and (base_target in used_paths or base_target.exists())
        )
        tckn_suffix = meta.tckn_son4 if has_collision else ""
        target_path = _unique_path(
            base_target,
            used_paths,
            force_suffix=tckn_suffix,
            overwrite=overwrite,
        )

        writer = PdfWriter()
        writer.add_page(reader.pages[idx])

        encrypted = False
        if encrypt_with_tckn:
            if not meta.tckn:
                raise ValueError(
                    f"Sayfa {idx + 1} ({meta.ad_soyad}): "
                    "--tckn-sifre istendi ancak TCKN bulunamadı."
                )
            writer.encrypt(meta.tckn)
            encrypted = True

        target_path.parent.mkdir(parents=True, exist_ok=True)
        with target_path.open("wb") as fh:
            writer.write(fh)

        results.append(
            SplitResult(
                page_number=idx + 1,
                meta=meta,
                output_path=target_path,
                encrypted=encrypted,
            )
        )

    return results
