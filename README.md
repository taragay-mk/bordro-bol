# bordro-bol

Luca MMP toplu **Ücret Hesap Pusulası (Bordro)** PDF dosyalarını tamamen **çevrimdışı** okuyup, her personelin sayfasını şirket klasörü altında tek sayfalık bireysel PDF olarak kaydeden CLI aracı.

Varsayılan çıktı yapısı:
```text
<output-dir>/<SIRKET_KLASOR>/<YYYYMM>_<Ad_Soyad>_Bordro.pdf
```
Örnek: `XYZ_LTD/202512_Ahmet_Yilmaz_Bordro.pdf`

---

## Kurulum

### Linux (CachyOS / Arch)
```bash
sudo pacman -S git uv
uv tool install git+https://github.com/taragay-mk/bordro-bol.git
```

### Windows 11 (PowerShell)
```powershell
winget install --id=Git.Git -e
winget install --id=astral-sh.uv -e
uv tool install git+https://github.com/taragay-mk/bordro-bol.git
```

---

## Kullanım

```bash
# Temel kullanım (PDF içinden İşyeri, Dönem ve Ad Soyad otomatik okunur)
bordro-bol "ARALIK 2025 BORDRO.pdf"

# Kısa şirket klasör adı ve özel çıktı dizini belirterek
bordro-bol "ARALIK 2025 BORDRO.pdf" --sirket XYZ_LTD --output-dir ./bordrolar

# İleride şirket altında dönem klasörü açmak isterseniz (XYZ_LTD/202512/...)
bordro-bol "ARALIK 2025 BORDRO.pdf" --sirket XYZ_LTD --ay-klasoru

# Özel dosya/klasör şablonu ile (alanlar: {sirket}, {donem}, {yil}, {ay}, {ad_soyad}, {sayfa})
bordro-bol "ARALIK 2025 BORDRO.pdf" --template "{sirket}/{yil}/{donem}_{ad_soyad}_Bordro.pdf"

# KVKK dağıtımı için her PDF'i personelin Vatandaş No (TCKN) ile şifrele
bordro-bol "ARALIK 2025 BORDRO.pdf" --tckn-sifre
```

### Öne Çıkan Özellikler
* **Luca PDF Çizim Sırası Desteği:** Luca'nın PDF çıktısında şirket unvanının `İşyeri :` etiketinden önce veya sonra gelmesi durumlarının ikisini de otomatik yakalar.
* **TCKN Son 4 Hane Çakışma Koruması:** Aynı isimde birden fazla personel varsa, çakışan her dosyanın sonuna PDF'teki `Vatandaş No` / `Vatandaşlık No` (TCKN) bilgisinin son 4 hanesi sonek olarak eklenir (örn. `202512_Ahmet_Yilmaz_Bordro_1234.pdf` ve `202512_Ahmet_Yilmaz_Bordro_5678.pdf`). TCKN okunamazsa veya hâlâ çakışma varsa `_2`, `_3` yedeğine düşer.
* **Esnek Şablon:** Varsayılan olarak alt ay klasörü açmaz (`{sirket}/{donem}_{ad_soyad}_Bordro.pdf`); ihtiyaç değiştiğinde `--ay-klasoru` veya `--template` ile kod değiştirmeden uyarlanır.
* **KVKK Şifreleme (Opsiyonel):** `--tckn-sifre` verildiğinde her bireysel PDF, ilgili personelin `Vatandaş No` (11 haneli TCKN) değeriyle açılış şifreli üretilir.

---

## Geliştirme & Yerel Kontroller

```bash
uv sync --dev
uv run ruff format src tests
uv run ruff check src tests
uv run ruff format --check src tests
uv run pytest -v
```

## Lisans

MIT
