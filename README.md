# 01 — Kişisel Blog Sistemi

Flask + SQLite + Markdown ile çalışan blog. Yazı ekle/düzenle/sil, kategori, etiket, arama.

## Çalıştır
```bash
pip install -r requirements.txt
python app.py
```
http://localhost:5000

## Özellikler
- Markdown gövde (fenced code, tablo)
- Kategori ve etiket filtreleme
- Başlık/gövde/etiket araması
- SQLite (`blog.db` ilk açılışta oluşur, örnek yazı ile)
