# Hair by Karla Benić · web

Web salona Hair by Karla Benić, Rijeka.

## Kako urediti sadržaj

1. Otvori **https://app.pagescms.org** i prijavi se GitHub računom `hairbykarlabenic`.
2. Odaberi repozitorij `hairbykarlabenic.github.io`.
3. Uredi tekst, cijene ili fotografije i klikni **Save**.
4. Web se sam osvježi za 1 do 2 minute (kartica **Actions** na GitHubu pokazuje napredak).

Fotografije možeš učitati izravno s mobitela (i HEIC s iPhonea). Pri objavi se same smanje i pretvore u brzi WebP format.

## Struktura

| Mapa / datoteka | Sadržaj |
|---|---|
| `content/` | Svi tekstovi, cijene, recenzije, albumi i SEO (JSON) |
| `img/` | Fotografije; nove idu u `img/uploads/` |
| `css/`, `js/`, `fonts/` | Izgled i animacije |
| `templates/` | Pravni tekstovi i obrazac za upit |
| `build.py` | Iz sadržaja slaže stranice, sitemap.xml i robots.txt |
| `.pages.yml` | Postavke sučelja za uređivanje (Pages CMS) |
| `.github/workflows/objava.yml` | Automatska objava na GitHub Pages |

Lokalno: `pip install -r requirements.txt && python build.py`, rezultat je u `_site/`.
