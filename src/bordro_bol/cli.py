"""CLI giriş noktası."""

from __future__ import annotations

import argparse
from pathlib import Path

from rich import box
from rich.console import Console
from rich.table import Table

from bordro_bol import __version__
from bordro_bol.parser import DEFAULT_TEMPLATE, MONTH_FOLDER_TEMPLATE
from bordro_bol.splitter import split_bordro_pdf


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="bordro-bol",
        description=(
            "Luca toplu ücret hesap pusulası (bordro) PDF dosyalarını şirket klasörü altında "
            "tek sayfalık bireysel PDF'lere böler."
        ),
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("input_pdf", type=Path, help="Toplu Luca bordro PDF dosyası.")
    parser.add_argument(
        "-o",
        "--output-dir",
        type=Path,
        default=Path.cwd(),
        help="Çıktı kök klasörü (varsayılan: mevcut klasör).",
    )
    parser.add_argument(
        "--sirket",
        default=None,
        help="Şirket klasör adını elle belirle (örn. XYZ_LTD). Verilmezse PDF'ten okunur.",
    )
    parser.add_argument(
        "--donem",
        default=None,
        help="Dönemi elle belirle (YYYYMM, örn. 202512). Verilmezse PDF'ten okunur.",
    )
    parser.add_argument(
        "--ay-klasoru",
        action="store_true",
        help="Şirket klasörü altında ek olarak YYYYMM ay klasörü açar.",
    )
    parser.add_argument(
        "--template",
        default=None,
        help=(
            f"Özel çıktı yolu şablonu (varsayılan: '{DEFAULT_TEMPLATE}'). "
            "Değişkenler: {sirket}, {donem}, {yil}, {ay}, {ad_soyad}, {sayfa}."
        ),
    )
    parser.add_argument(
        "--ascii",
        action="store_true",
        help="Dosya ve klasör adlarındaki Türkçe karakterleri ASCII'ye çevirir.",
    )
    parser.add_argument(
        "--tckn-sifre",
        action="store_true",
        help="Her bireysel PDF'i personelin Vatandaş No (TCKN) değeriyle şifreler.",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Aynı dosya adı varsa (TCKN çakışması hariç) üzerine yazar.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    console = Console()

    input_pdf = args.input_pdf.resolve()
    if not input_pdf.is_file():
        console.print(f"[red]PDF dosyası bulunamadı: {input_pdf}[/red]")
        return 1

    if args.template:
        template = args.template
    elif args.ay_klasoru:
        template = MONTH_FOLDER_TEMPLATE
    else:
        template = DEFAULT_TEMPLATE

    output_dir = args.output_dir.resolve()
    try:
        results = split_bordro_pdf(
            input_pdf=input_pdf,
            output_dir=output_dir,
            template=template,
            override_sirket=args.sirket,
            override_donem=args.donem,
            ascii_names=args.ascii,
            encrypt_with_tckn=args.tckn_sifre,
            overwrite=args.overwrite,
        )
    except ValueError as exc:
        console.print(f"[red]{exc}[/red]")
        return 1

    tbl = Table(title=f"Bordro Bölme Özeti ({len(results)} sayfa)", box=box.SIMPLE_HEAVY)
    tbl.add_column("Sayfa", justify="right")
    tbl.add_column("Dönem", justify="center")
    tbl.add_column("Ad Soyad")
    tbl.add_column("Çıktı Dosyası", style="cyan")
    tbl.add_column("Şifre", justify="center")

    for r in results:
        rel = r.output_path.relative_to(output_dir)
        tbl.add_row(
            str(r.page_number),
            r.meta.donem,
            r.meta.ad_soyad,
            str(rel),
            "TCKN" if r.encrypted else "-",
        )

    console.print(tbl)
    console.print(f"[bold green]✓ {len(results)} bireysel bordro üretildi.[/bold green]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
