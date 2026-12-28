#!/usr/bin/env python3
"""Hair by Karla Benić · generator weba.

Sav sadržaj (tekstovi, cijene, slike, SEO) nalazi se u mapi content/ i uređuje se
kroz Pages CMS (app.pagescms.org). Ova skripta iz njega slaže gotove HTML stranice
u mapu _site/, koju GitHub Actions objavljuje na GitHub Pages.

Lokalno:  pip install pillow pillow-heif  ·  python3 build.py
"""
import html, json, pathlib, re, shutil, datetime

ROOT = pathlib.Path(__file__).parent
OUT = ROOT / "_site"
C = lambda name: json.loads((ROOT / "content" / f"{name}.json").read_text(encoding="utf-8"))

try:
    from PIL import Image, ImageOps
    try:
        import pillow_heif; pillow_heif.register_heif_opener()
    except ImportError:
        pass
except ImportError:  # bez Pillowa build i dalje radi, samo bez obrade slika
    Image = None

S = C("postavke")
PUBLIC = bool(S.get("vidljivo_na_googleu"))  # dok je False, Google ne prikazuje web

# ---------------------------------------------------------------- pomoćne
def t(s):
    """Običan tekst iz CMS-a -> siguran HTML (novi red = <br>)."""
    return html.escape(str(s or ""), quote=False).replace("\n", "<br>")

def a(s):
    """Vrijednost za HTML atribut."""
    return str(s or "").replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;").replace(">", "&gt;")

def digits(s):
    return re.sub(r"\D", "", str(s or ""))

TEL = "+" + digits(S["telefon"])
TEL_TXT = S["telefon"]
WA = "https://wa.me/" + digits(S["whatsapp"] or S["telefon"])
MAIL = S["email"]
IG = f"https://www.instagram.com/{S['instagram']}/"
TT = f"https://www.tiktok.com/@{S['tiktok']}"
AD = S["adresa"]
ADDR = f"{AD['ulica']}, {AD['postanski_broj']} {AD['grad']}"
BASE = S["web_adresa"].rstrip("/")
BOOK = S.get("rezervacija_link") or "kontakt.html"
BOOK_ATTR = ' target="_blank" rel="noopener"' if S.get("rezervacija_link") else ""
MAPS_DIR = "https://www.google.com/maps/dir/?api=1&amp;destination=Hair+By+Karla+Beni%C4%87+Rijeka"
MAPS_PLACE = "https://www.google.com/maps/place/Hair+By+Karla+Beni%C4%87/@45.3543269,14.3693448,17z/data=!4m8!3m7!1s0x4764a7f9abbe3a27:0x3bedb92742ab3d34!8m2!3d45.3543269!4d14.3693448!9m1!1b1"
MAPS_EMBED = "https://www.google.com/maps?q=Hair+By+Karla+Beni%C4%87,+Ul.+Miroslava+Krle%C5%BEe+3,+51000+Rijeka&amp;z=16&amp;output=embed"
T = S["tvrtka"]
RV = S["radno_vrijeme"]

def hours_lines(short=False):
    def fmt(d): return f"{d['od']} – {d['do']}" if d.get("otvoreno") else "zatvoreno"
    pp, su, ne = RV["pon_pet"], RV["subota"], RV["nedjelja"]
    if short:
        if fmt(pp) == fmt(su):
            first = [f"Pon – Sub {fmt(pp)}"]
        else:
            first = [f"Pon – Pet {fmt(pp)}", f"Subota {fmt(su)}"]
        return first + [f"Nedjelja {fmt(ne)}"]
    return [f"Pon – Pet: {fmt(pp)}", f"Subota: {fmt(su)}", f"Nedjelja: {fmt(ne)}"]

def mins(hhmm):
    h, m = (hhmm or "0:0").split(":"); return int(h) * 60 + int(m)

HOURS_JSON = json.dumps({d: ([mins(v["od"]), mins(v["do"])] if v.get("otvoreno") else None)
    for keys, v in ((("Mon", "Tue", "Wed", "Thu", "Fri"), RV["pon_pet"]), (("Sat",), RV["subota"]), (("Sun",), RV["nedjelja"])) for d in keys},
    separators=(",", ":"))

# ---------------------------------------------------------------- slike
_dims = {}
def img(path, max_edge=2400):
    """Vrati (url, širina, visina). Nove fotke (jpg/png/heic) pretvara u webp."""
    p = str(path or "").strip().lstrip("/")
    if not p:
        return "", 0, 0
    src = ROOT / p
    if p in _dims:
        return _dims[p]
    if Image is None or not src.exists():
        _dims[p] = (p, 0, 0); return _dims[p]
    ext = src.suffix.lower()
    if ext in (".heic", ".heif") or (ext in (".jpg", ".jpeg", ".png") and (p.startswith("img/uploads/") or src.stat().st_size > 900_000)):
        dst_rel = str(pathlib.PurePosixPath(p).with_suffix(".webp"))
        dst = OUT / dst_rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        with Image.open(src) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
            im.thumbnail((max_edge, max_edge), Image.LANCZOS)
            im.save(dst, "WEBP", quality=82, method=6)
            _dims[p] = (dst_rel, im.width, im.height)
    else:
        with Image.open(src) as im:
            w, h = ImageOps.exif_transpose(im).size if src.suffix.lower() in (".jpg", ".jpeg") else im.size
        _dims[p] = (p, w, h)
    return _dims[p]

def src(path):
    return img(path)[0]

# ---------------------------------------------------------------- okvir stranice
LOADER = (ROOT / "templates" / "loader.html").read_text(encoding="utf-8")
ARROW = '<svg viewBox="0 0 22 12" fill="none"><path d="M1 1l10 10L21 1" stroke="#fff" stroke-width="1.2"/></svg>'
PLAY = '<span class="about__play" aria-hidden="true"><i><svg viewBox="0 0 24 24" width="22" height="22"><path d="M8 5.5v13l11-6.5z" fill="currentColor"/></svg></i><b>Pogledajte na Instagramu</b></span>'
LIGHTBOX = """<div class="lightbox" aria-hidden="true">
  <button class="lightbox__close" aria-label="Zatvori">×</button>
  <button class="lightbox__prev" aria-label="Prethodna">←</button>
  <figure><img alt=""><figcaption></figcaption></figure>
  <button class="lightbox__next" aria-label="Sljedeća">→</button>
</div>"""

CSP = "; ".join([
    "default-src 'self'",
    "script-src 'self' https://www.googletagmanager.com https://connect.facebook.net",
    "style-src 'self' 'unsafe-inline'",
    "font-src 'self'",
    "img-src 'self' data: https://*.google-analytics.com https://*.googletagmanager.com https://*.google.com https://*.google.hr https://*.gstatic.com https://www.facebook.com",
    "connect-src 'self' https://*.google-analytics.com https://*.analytics.google.com https://*.googletagmanager.com https://www.facebook.com https://connect.facebook.net",
    "frame-src https://www.google.com https://maps.google.com https://www.googletagmanager.com",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "upgrade-insecure-requests",
])

def jsonld_business():
    days = lambda keys: [f"https://schema.org/{d}" for d in keys]
    spec = []
    for keys, v in (((("Monday", "Tuesday", "Wednesday", "Thursday", "Friday")), RV["pon_pet"]), (("Saturday",), RV["subota"]), (("Sunday",), RV["nedjelja"])):
        if v.get("otvoreno"):
            spec.append({"@type": "OpeningHoursSpecification", "dayOfWeek": days(keys), "opens": v["od"], "closes": v["do"]})
    return {
        "@context": "https://schema.org",
        "@type": "HairSalon",
        "@id": BASE + "/#salon",
        "name": S["naziv"],
        "url": BASE + "/",
        "image": [BASE + "/" + src(S["seo_slika"]), BASE + "/img/icon-512.png"],
        "logo": BASE + "/img/icon-512.png",
        "telephone": TEL,
        "email": MAIL,
        "priceRange": "€€",
        "currenciesAccepted": "EUR",
        "address": {"@type": "PostalAddress", "streetAddress": AD["ulica"].replace("ul. ", "Ulica "),
                    "postalCode": AD["postanski_broj"], "addressLocality": AD["grad"], "addressRegion": "Primorsko-goranska županija", "addressCountry": "HR"},
        "geo": {"@type": "GeoCoordinates", "latitude": 45.3543269, "longitude": 14.3693448},
        "hasMap": "https://www.google.com/maps/place/?q=place_id:ChIJJzq-q_mnZEcRND2rQie57Ts",
        "openingHoursSpecification": spec,
        "sameAs": [IG, TT],
        "areaServed": {"@type": "City", "name": "Rijeka"},
        "parentOrganization": {"@type": "Organization", "name": T["naziv"], "taxID": T["oib"]},
    }

def head(title, desc, path, image=None, noindex=False, extra_ld=None):
    url = BASE + "/" + ("" if path == "index.html" else path)
    og = BASE + "/" + src(image or S["seo_slika"])
    lds = [jsonld_business()] + (extra_ld or [])
    ld = "\n".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in lds)
    gsc = S["analitika"].get("google_search_console", "").strip()
    gsc = f'\n<meta name="google-site-verification" content="{a(gsc)}">' if gsc else ""
    robots = '\n<meta name="robots" content="noindex, follow">' if (noindex or not PUBLIC) else '\n<meta name="robots" content="index, follow, max-image-preview:large">'
    return f"""<!doctype html>
<html lang="hr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="{CSP}">
<meta name="referrer" content="strict-origin-when-cross-origin">
<title>{t(title)}</title>
<meta name="description" content="{a(desc)}">
<link rel="canonical" href="{url}">{robots}{gsc}
<meta name="theme-color" content="#232323">
<meta property="og:type" content="website">
<meta property="og:locale" content="hr_HR">
<meta property="og:site_name" content="{a(S['naziv'])}">
<meta property="og:title" content="{a(title)}">
<meta property="og:description" content="{a(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{og}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" type="image/png" sizes="48x48" href="favicon.png">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<link rel="manifest" href="site.webmanifest">
<link rel="preload" href="fonts/montserrat-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" as="image" href="img/logo-white.png">
<link rel="stylesheet" href="css/fonts.css">
<link rel="stylesheet" href="css/style.css">
<script src="js/consent.js"></script>
{ld}
</head>
<body class="is-loading">
"""

def header():
    return f"""<header class="header">
  <div class="header__inner">
    <nav class="nav" aria-label="Glavna navigacija">
      <a href="usluge.html">Usluge</a>
      <a href="bridal.html">Bridal</a>
      <a href="proizvodi.html">Proizvodi</a>
    </nav>
    <a class="logo" href="index.html" aria-label="{a(S['naziv'])}, početna">
      <img class="logo--light" src="img/logo-white.png" alt="{a(S['naziv'])}">
      <img class="logo--dark" src="img/logo-dark.png" alt="">
    </a>
    <nav class="nav nav--right" aria-label="Sporedna navigacija">
      <a href="kontakt.html">Kontakt</a>
      <a class="nav__cta" href="{BOOK}"{BOOK_ATTR}>Rezerviraj</a>
    </nav>
    <button class="burger" aria-label="Izbornik" aria-expanded="false"><span></span><span></span><span></span></button>
  </div>
</header>

<div class="mobile-menu" aria-hidden="true">
  <nav class="mobile-menu__main" aria-label="Izbornik">
    <a href="usluge.html"><span>Usluge</span></a>
    <a href="bridal.html"><span>Bridal</span></a>
    <a href="proizvodi.html"><span>Proizvodi</span></a>
    <a href="kontakt.html"><span>Kontakt</span></a>
    <a href="{BOOK}"{BOOK_ATTR}><span>Rezerviraj</span></a>
  </nav>
  <ul class="mobile-menu__sub">
    <li><a href="o-salonu.html">O salonu</a></li>
    <li><a href="cjenik.html">Cjenik</a></li>
    <li><a href="poklon-bonovi.html">Poklon bonovi</a></li>
    <li><a href="{IG}" target="_blank" rel="noopener">Instagram</a></li>
  </ul>
  <div class="mobile-menu__meta">
    {t(ADDR)}<br>
    <a href="tel:{TEL}">{t(TEL_TXT)}</a>
  </div>
</div>
"""

def footer():
    year = datetime.date.today().year
    return f"""<footer class="footer">
  <div class="footer__grid">
    <div class="footer__brand">
      <img src="img/logo-dark.png" alt="{a(S['naziv'])}">
    </div>
    <div>
      <h5>Usluge</h5>
      <ul>
        <li><a href="hair.html">Hair</a></li>
        <li><a href="bridal.html">Bridal</a></li>
        <li><a href="pletenice.html">Pletenice</a></li>
      </ul>
    </div>
    <div>
      <h5>O salonu</h5>
      <ul>
        <li><a href="o-salonu.html">Salon</a></li>
        <li><a href="proizvodi.html">Proizvodi</a></li>
      </ul>
    </div>
    <div>
      <h5>Info</h5>
      <ul>
        <li><a href="cjenik.html">Cjenik</a></li>
        <li><a href="poklon-bonovi.html">Poklon bonovi</a></li>
      </ul>
    </div>
    <div>
      <h5>Kontakt</h5>
      <ul>
        <li><a href="{MAPS_DIR}" target="_blank" rel="noopener">{t(AD['ulica_kratko'])}, {t(AD['grad'])}</a></li>
        <li><a href="tel:{TEL}">{t(TEL_TXT)}</a></li>
        <li><a href="mailto:{MAIL}">{t(MAIL)}</a></li>
      </ul>
    </div>
    <div>
      <h5>Pratite</h5>
      <div class="footer__socials">
        <a class="footer__social" href="{IG}" target="_blank" rel="noopener" aria-label="Instagram @{a(S['instagram'])}"><svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.4" aria-hidden="true"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4.2"/><circle cx="17.4" cy="6.6" r=".9" fill="currentColor" stroke="none"/></svg></a>
        <a class="footer__social" href="{TT}" target="_blank" rel="noopener" aria-label="TikTok @{a(S['tiktok'])}"><svg viewBox="0 0 24 24" width="19" height="19" fill="currentColor" aria-hidden="true"><path d="M12.525.02c1.31-.02 2.61-.01 3.91-.02.08 1.53.63 3.09 1.75 4.17 1.12 1.11 2.7 1.62 4.24 1.79v4.03c-1.44-.05-2.89-.35-4.2-.97-.57-.26-1.1-.59-1.62-.93-.01 2.92.01 5.84-.02 8.75-.08 1.4-.54 2.79-1.35 3.94-1.31 1.92-3.58 3.17-5.91 3.21-1.43.08-2.86-.31-4.08-1.03-2.02-1.19-3.44-3.37-3.65-5.71-.02-.5-.03-1-.01-1.49.18-1.9 1.12-3.72 2.58-4.96 1.66-1.44 3.98-2.13 6.15-1.72.02 1.48-.04 2.96-.04 4.44-.99-.32-2.15-.23-3.02.37-.63.41-1.11 1.04-1.36 1.75-.21.51-.15 1.07-.14 1.61.24 1.64 1.82 3.02 3.5 2.87 1.12-.01 2.19-.66 2.77-1.61.19-.33.4-.67.41-1.06.1-1.79.06-3.57.07-5.36.01-4.03-.01-8.05.02-12.07z"/></svg></a>
      </div>
    </div>
  </div>
  <div class="footer__legal">
    <p class="footer__company">{t(T['naziv'])}<span>{t(T['adresa'])}</span><span>OIB: {t(T['oib'])}</span><br>{t(T['sud'])}, MBS: {t(T['mbs'])}</p>
    <ul class="footer__links">
      <li><a href="pravila-privatnosti.html">Pravila privatnosti</a></li>
      <li><a href="politika-kolacica.html">Politika kolačića</a></li>
      <li><a href="#" data-cookie-settings>Postavke kolačića</a></li>
    </ul>
  </div>
  <div class="footer__bottom">
    <span>© <span data-year>{year}</span> {t(S['naziv'])} · {t(T['naziv'])}</span>
    <a href="#top" class="to-top" data-cursor="Vrh">Na vrh
      <svg width="10" height="12" viewBox="0 0 10 12" fill="none"><path d="M5 11V1M1 5l4-4 4 4" stroke="currentColor"/></svg>
    </a>
  </div>
</footer>
<script src="js/main.js"></script>
</body>
</html>
"""

def hero(title, image, credit=None, eyebrow=None, target="#sadrzaj"):
    cr = f'<span class="page-hero__credit">Photo: {t(credit)}</span>' if credit else ""
    return f"""<section class="page-hero">
  <img src="{src(image)}" alt="">
  <div class="page-hero__content">
    <p class="eyebrow reveal" data-hero style="color:rgba(255,255,255,.75)">{t(eyebrow or S['naziv'])}</p>
    <h1 data-split data-hero>{t(title)}</h1>
  </div>
  <a class="hero__cta page-hero__cta reveal" data-hero href="{target}" aria-label="Skrolaj dolje">
    <span class="scroll-arrow">{ARROW}{ARROW}</span>
  </a>
  {cr}
</section>"""

def dd(i):
    return f' data-delay="{i}"' if i else ""

def paras(items, start=1):
    return "\n".join(f'  <p class="reveal" data-delay="{i}">{t(p)}</p>' for i, p in enumerate(items, start))

def map_block():
    return f"""<!-- KARTA -->
<div class="map reveal">
  <iframe title="Karta, {a(S['naziv'])}, {a(AD['grad'])}" loading="lazy" referrerpolicy="no-referrer-when-downgrade"
    data-consent-src="{MAPS_EMBED}"></iframe>
  <div class="map__consent">
    <p>Karta se prikazuje putem Google Mapsa, koji može postaviti svoje kolačiće.</p>
    <button type="button" class="btn btn--line" data-map-load>Prikaži kartu</button>
  </div>
  <div class="map__card">
    <h4>{t(S['naziv'])}</h4>
    <p>{t(ADDR)}<br>{t(AD['napomena'])}.</p>
    <a class="link-line" href="{MAPS_DIR}" target="_blank" rel="noopener">Upute do salona</a>
  </div>
</div>"""

def figure(path, alt, cap="", folder_full=True):
    u, w, h = img(path)
    wh = f' width="{w}" height="{h}"' if w else ""
    capel = f"\n        <figcaption>{t(cap)}</figcaption>" if cap else ""
    return f"""      <figure class="album__item reveal" data-full="{u}" data-cap="{a(cap)}">
        <div class="album__img"><img src="{u}" alt="{a(alt)}" loading="lazy"{wh}></div>{capel}
      </figure>"""

def album_row(figs):
    return f'    <div class="album__row r{len(figs)}">\n' + "\n".join(figs) + "\n    </div>"

def crumbs(name, path):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Početna", "item": BASE + "/"},
        {"@type": "ListItem", "position": 2, "name": name, "item": BASE + "/" + path}]}

# ---------------------------------------------------------------- stranice
def index_page():
    P = C("pocetna"); R = C("recenzije")["recenzije"]; G = S["google"]
    H, K, B = P["hero"], P["o_karli"], P["bridal"]
    speeds = ["-0.06", "0.06", "-0.06", "0.06"]
    strip = "\n".join(
        f'  <figure class="img-reveal"{dd(i)}><div class="parallax" data-speed="{speeds[i % 4]}"><img src="{src(x["slika"])}" alt="{a(x["opis"])}" loading="lazy"></div></figure>'
        for i, x in enumerate(P["traka"]))
    cards = "\n".join(f"""    <a class="card reveal"{dd(i)} href="{a(c['link'])}" data-cursor="Otvori">
      <div class="card__img"><img src="{src(c['slika'])}" alt="{a(c['opis_slike'])}" loading="lazy"></div>
      <div class="card__body">
        <h3 class="card__title">{t(c['naslov'])}</h3>
        <p class="card__desc">{t(c['opis'])}</p>
        <span class="card__more">Saznajte više <b>→</b></span>
      </div>
    </a>""" for i, c in enumerate(P["usluge"]))
    reviews = "".join(f"""
      <article class="review">
        <div class="stars" aria-label="5 od 5 zvjezdica">★★★★★</div>
        <blockquote>{t(r['tekst'])}</blockquote>
        <footer><span>{t(r['ime'])}</span><span>{t(r.get('napomena') or 'Google')}</span></footer>
      </article>""" for r in R)
    ocj = float(G["ocjena"]); n = int(G["broj_recenzija"])
    hrs = "<br>".join(t(x) for x in hours_lines())
    main = f"""<main id="top">

<!-- HERO -->
<section class="hero">
  <div class="hero__media parallax" data-speed="0.25">
    <img src="{src(H['slika'])}" alt="{a(H['opis_slike'])}" fetchpriority="high">
  </div>
  <div class="hero__content">
    <h1 class="hero__title" data-split data-hero>{t(H['naslov'])}</h1>
    <p class="hero__sub reveal" data-hero>{t(H['podnaslov'])}</p>
    <a class="hero__cta reveal" data-hero href="#usluge" data-cursor="Usluge">
      Pogledaj usluge
      <span class="scroll-arrow">{ARROW}{ARROW}</span>
    </a>
  </div>
</section>

<!-- SALON -->
<section class="strip" aria-label="Salon">
{strip}
</section>

<!-- UPOZNAJTE KARLU -->
<section class="about" id="o-karli">
  <div class="about__text">
    <p class="eyebrow reveal">O salonu</p>
    <h2 class="h-section" data-split>{t(K['naslov'])}</h2>
{paras(K['odlomci'])}
    <div class="about__counter reveal" data-delay="3">
      <div><strong data-count="{ocj:g}" data-decimals="1">0</strong><small>Google ocjena</small></div>
      <div><strong data-count="{n}">0</strong><small>Recenzija</small></div>
    </div>
    <a class="btn reveal" data-delay="4" href="o-salonu.html">Saznajte više</a>
  </div>
  <a class="about__media about__video img-reveal" href="{a(K['video_link'])}" target="_blank" rel="noopener" aria-label="Pogledajte video o Karli na Instagramu" data-cursor="Pogledaj">
    <div class="parallax" data-speed="0.08"><img src="{src(K['slika'])}" alt="{a(K['opis_slike'])}" loading="lazy"></div>
    {PLAY}
  </a>
</section>

<!-- USLUGE -->
<section class="services" id="usluge">
  <div class="services__head">
    <div>
      <h2 class="h-section" data-split style="margin:0">Usluge</h2>
    </div>
    <a class="link-line reveal" href="usluge.html">Sve usluge</a>
  </div>
  <div class="services__grid">
{cards}
  </div>
</section>

<!-- BRIDAL -->
<section class="bridal" id="bridal">
  <figure class="bridal__media img-reveal" style="margin:0">
    <div class="parallax" data-speed="0.08"><img src="{src(B['slika'])}" alt="{a(B['opis_slike'])}" loading="lazy"></div>
  </figure>
  <div class="bridal__text">
    <p class="eyebrow reveal">{t(B['nadnaslov'])}</p>
    <h2 class="bridal__title" data-split>{t(B['naslov'])}</h2>
    <p class="reveal" data-delay="1">{t(B['tekst'])}</p>
    <p class="reveal" data-delay="2"><em>{t(B['citat'])}</em></p>
    <a class="link-line reveal" data-delay="3" href="bridal.html">Pogledajte bridal album</a>
  </div>
</section>

<!-- RECENZIJE -->
<section class="reviews" id="recenzije">
  <div class="reviews__head">
    <div>
      <p class="eyebrow reveal">Google recenzije</p>
      <h2 class="reviews__title" data-split>Recenzije klijenata</h2>
    </div>
  </div>
  <div class="reviews__rail" data-cursor="Povuci">
    <div class="reviews__track" data-reviews>{reviews}
    </div>
  </div>
  <div class="reviews__foot">
    <div class="rating reveal">
      <span class="rating__num"><span data-count="{ocj:g}" data-decimals="1">0</span></span>
      <div class="rating__meta">
        <div class="stars">★★★★★</div>
        {n} recenzija na Googleu<br>
        <a href="{MAPS_PLACE}" target="_blank" rel="noopener">Pročitajte sve</a>
      </div>
    </div>
  </div>
</section>

<!-- POSJETITE SALON -->
<section class="visit" id="kontakt">
  <div>
    <p class="eyebrow reveal">Lokacija</p>
    <h2 class="h-section" data-split>Posjetite salon</h2>
    <div class="visit__cols">
      <div class="reveal" data-delay="1">
        <h4>Kontakt</h4>
        <address>
          {t(ADDR)}<br>
          <a href="tel:{TEL}">{t(TEL_TXT)}</a><br>
          <a href="mailto:{MAIL}">{t(MAIL)}</a>
        </address>
      </div>
      <div class="reveal" data-delay="2">
        <h4>Radno vrijeme</h4>
        <p>{hrs}</p>
        <span class="open-now" data-open-now data-hours='{HOURS_JSON}'><i></i><span></span></span>
      </div>
    </div>
    <a class="btn reveal" data-delay="3" href="{BOOK}"{BOOK_ATTR}>Rezervirajte termin</a>
  </div>
</section>

{map_block()}

</main>
"""
    seo = P["seo"]
    site = {"@context": "https://schema.org", "@type": "WebSite", "name": S["naziv"], "url": BASE + "/", "inLanguage": "hr"}
    return head(seo["naslov"], seo["opis"], "index.html", H["slika"], extra_ld=[site]) + LOADER + header() + main + footer()

def usluge_page():
    U = C("usluge")
    blocks = []
    for i, k in enumerate(U["kategorije"], 1):
        li = "".join(f"<li>{t(x)}</li>" for x in k.get("stavke") or [])
        li = f'<ul class="svc__list">{li}</ul>' if li else ""
        lk = f'<a class="link-line" href="{a(k["link"])}">{t(k.get("link_tekst") or "Saznajte više")}</a>' if k.get("link") else ""
        blocks.append(f"""    <article class="svc reveal">
      <span class="svc__no">{i:02d}</span>
      <h3 class="svc__title">{t(k['naziv'])}</h3>
      <p class="svc__desc">{t(k['opis'])}</p>
      {li}
      {lk}
    </article>""")
    main = f"""<main id="top">
{hero("Usluge", U['naslovna_slika'])}
<section class="svcpage" id="sadrzaj">
  <div class="svcpage__intro">
    <p class="eyebrow reveal">{t(U['nadnaslov'])}</p>
    <h2 class="h-section" data-split>{t(U['naslov'])}</h2>
    <p class="reveal" data-delay="1">{t(U['uvod'])}</p>
    <div class="svcpage__actions reveal" data-delay="2">
      <a class="btn" href="cjenik.html">Pogledajte cjenik</a>
      <a class="btn btn--line" href="kontakt.html#upit">Pošaljite upit</a>
    </div>
  </div>
  <div class="svcpage__grid">
{chr(10).join(blocks)}
  </div>
</section>
</main>
"""
    svc = {"@context": "https://schema.org", "@type": "OfferCatalog", "name": "Usluge salona " + S["naziv"],
           "itemListElement": [{"@type": "OfferCatalog", "name": k["naziv"], "itemListElement": [
               {"@type": "Offer", "itemOffered": {"@type": "Service", "name": x, "provider": {"@id": BASE + "/#salon"}}} for x in (k.get("stavke") or [k["naziv"]])]}
               for k in U["kategorije"]]}
    return head(U["seo"]["naslov"], U["seo"]["opis"], "usluge.html", U["naslovna_slika"], extra_ld=[crumbs("Usluge", "usluge.html"), svc]) + LOADER + header() + main + footer()

def price(p):
    p = str(p or "").strip()
    return p if ("€" in p or "/" in p or not re.search(r"\d", p)) else p + " €"

def cjenik_page():
    J = C("cjenik")
    head2 = '<div class="pl__cols" aria-hidden="true"><span></span><span>Kratka kosa</span><span>Duga kosa</span></div>'
    groups = []
    for g in J["grupe"]:
        two = g.get("dvije_cijene")
        if two:
            rows = "\n".join(f'<li><span class="pl__n">{t(s["naziv"])}</span><span class="pl__p">{t(price(s["cijena"]))}</span><span class="pl__p">{t(price(s.get("cijena_duga") or s["cijena"]))}</span></li>' for s in g["stavke"])
        else:
            rows = "\n".join(f'<li><span class="pl__n">{t(s["naziv"])}</span><span class="pl__p">{t(price(s["cijena"]))}</span></li>' for s in g["stavke"])
        groups.append(f"""  <div class="pl reveal">
    <h3 class="pl__title">{t(g['naslov'])}</h3>
    {head2 if two else ""}
    <ul class="pl__list{' pl__list--two' if two else ''}">
{rows}
    </ul>
  </div>""")
    main = f"""<main id="top">
{hero("Cjenik", J['naslovna_slika'])}
<section class="pricelist" id="sadrzaj">
  <div class="pricelist__intro">
    <p class="eyebrow reveal">Cjenik</p>
    <h2 class="h-section" data-split>{t(J['naslov'])}</h2>
    <p class="reveal" data-delay="1">{t(J['uvod'])}</p>
  </div>
{chr(10).join(groups)}
  <p class="pricelist__foot reveal">{t(J['napomena'])}</p>
</section>
</main>
"""
    return head(J["seo"]["naslov"], J["seo"]["opis"], "cjenik.html", J["naslovna_slika"], extra_ld=[crumbs("Cjenik", "cjenik.html")]) + LOADER + header() + main + footer()

def bridal_page():
    J = C("bridal")
    def fig(b):
        cr = (b.get("fotograf") or "").strip()
        return figure(b["slika"], f"Vjenčana frizura, foto {cr}" if cr else "Vjenčana frizura", f"Photo: {cr}" if cr else "")
    album = [b for b in J["album"] if b.get("slika")]
    dims = {b["slika"]: img(b["slika"]) for b in album}
    lands = [b for b in album if dims[b["slika"]][1] > dims[b["slika"]][2]]
    ports = [b for b in album if b not in lands]
    pattern = [2, 3, 2, 4, 2, 3]
    rows, i, k = [], 0, 0
    while i < len(ports):
        n = min(pattern[k % len(pattern)], len(ports) - i)
        if len(ports) - i - n == 1: n += 1
        rows.append(ports[i:i + n]); i += n; k += 1
        if k == 3 and lands:
            rows.append([lands.pop(0)])
    rows += [[l] for l in lands]
    P = J["poziv"]
    main = f"""<main id="top">
{hero("Bridal album", J['naslovna_slika'], J.get('naslovna_fotograf'), "Za vaš dan")}
<section class="album" id="sadrzaj" aria-label="Bridal album">
{chr(10).join(album_row([fig(b) for b in r]) for r in rows)}
</section>
<section class="bridal-cta">
  <p class="eyebrow reveal">Za vaš dan</p>
  <h2 class="h-section" data-split>{t(P['naslov'])}</h2>
  <p class="reveal" data-delay="1">{t(P['tekst'])}</p>
  <a class="btn reveal" data-delay="2" href="kontakt.html#upit">Pošaljite upit</a>
</section>
{LIGHTBOX}
</main>
"""
    return head(J["seo"]["naslov"], J["seo"]["opis"], "bridal.html", J["naslovna_slika"], extra_ld=[crumbs("Bridal", "bridal.html")]) + LOADER + header() + main + footer()

def salon_page():
    J = C("salon"); Q = J["citat"]
    parts = []
    for idx, r in enumerate(J["redovi"]):
        if idx == Q.get("nakon_reda") and Q.get("tekst"):
            parts.append(note(Q))
        figs = [figure(p, "Interijer salona " + S["naziv"]) for p in r.get("slike") or [] if p]
        if figs: parts.append(album_row(figs))
    if (Q.get("nakon_reda") or 0) >= len(J["redovi"]) and Q.get("tekst"):
        parts.append(note(Q))
    main = f"""<main id="top">
{hero("O salonu", J['naslovna_slika'])}
<section class="salon-intro" id="sadrzaj">
  <p class="eyebrow reveal">{t(J['nadnaslov'])}</p>
  <h2 class="h-section" data-split>{t(J['naslov'])}</h2>
{paras(J['odlomci'])}
</section>
<section class="album album--salon" aria-label="Interijer salona">
{chr(10).join(parts)}
</section>
{LIGHTBOX}
</main>
"""
    return head(J["seo"]["naslov"], J["seo"]["opis"], "o-salonu.html", J["naslovna_slika"], extra_ld=[crumbs("O salonu", "o-salonu.html")]) + LOADER + header() + main + footer()

def note(Q):
    return f"""    <div class="salon-note">
      <p class="eyebrow reveal">{t(Q.get('nadnaslov'))}</p>
      <p class="salon-note__quote reveal" data-delay="1">{t(Q['tekst'])}</p>
    </div>"""

def proizvodi_page():
    J = C("proizvodi"); F = J["fht"]
    rows = lambda key: "\n".join(album_row([figure(s["slika"], s.get("opis") or "") for s in r.get("slike") or [] if s.get("slika")]) for r in J.get(key) or [])
    main = f"""<main id="top">
{hero("Proizvodi", J['naslovna_slika'], None, J.get('nadnaslov_slike'))}
<section class="salon-intro" id="sadrzaj">
  <p class="eyebrow reveal">{t(J['nadnaslov'])}</p>
  <h2 class="h-section" data-split>{t(J['naslov'])}</h2>
{paras(J['odlomci'])}
</section>
<section class="album album--salon" aria-label="Proizvodi u salonu">
{rows('galerija_gore')}
</section>
<section class="gift fht">
  <a class="gift__img fht__media about__video img-reveal" href="{a(F['video_link'])}" target="_blank" rel="noopener" aria-label="Pogledajte {a(F['naslov'])} na Instagramu" data-cursor="Pogledaj">
    <img src="{src(F['slika'])}" alt="{a(F['opis_slike'])}" loading="lazy" style="object-position:50% 55%">
    {PLAY}
  </a>
  <div class="gift__text">
    <p class="eyebrow reveal">{t(F['nadnaslov'])}</p>
    <h2 class="h-section" data-split>{t(F['naslov'])}</h2>
{paras(F['odlomci'])}
    <div class="gift__actions reveal" data-delay="3">
      <a class="btn" href="{a(F['video_link'])}" target="_blank" rel="noopener">Pogledajte video</a>
      <a class="btn btn--line" href="{IG}" target="_blank" rel="noopener">Pratite nas</a>
    </div>
  </div>
</section>
<section class="album album--salon album--tail" aria-label="Proizvodi u salonu">
{rows('galerija_dolje')}
</section>
{LIGHTBOX}
</main>
"""
    return head(J["seo"]["naslov"], J["seo"]["opis"], "proizvodi.html", J["naslovna_slika"], extra_ld=[crumbs("Proizvodi", "proizvodi.html")]) + LOADER + header() + main + footer()

def poklon_page():
    J = C("poklon-bon")
    main = f"""<main id="top">
{hero("Poklon bon", J['naslovna_slika'])}
<section class="gift" id="sadrzaj">
  <div class="gift__text">
    <p class="eyebrow reveal">{t(J['nadnaslov'])}</p>
    <h2 class="h-section" data-split>{t(J['naslov'])}</h2>
{paras(J['odlomci'])}
    <div class="gift__actions reveal" data-delay="3">
      <a class="btn" href="mailto:{MAIL}?subject=Upit%20za%20poklon%20bon">Pošaljite upit</a>
      <a class="btn btn--line" href="tel:{TEL}">Nazovite</a>
    </div>
  </div>
  <figure class="gift__img img-reveal"><img src="{src(J['slika'])}" alt="{a(J['opis_slike'])}" loading="lazy"></figure>
</section>
</main>
"""
    return head(J["seo"]["naslov"], J["seo"]["opis"], "poklon-bonovi.html", J["slika"], extra_ld=[crumbs("Poklon bon", "poklon-bonovi.html")]) + LOADER + header() + main + footer()

def kontakt_page():
    J = C("kontakt")
    hrs = "<br>".join(t(x) for x in hours_lines(short=True))
    main = f"""<main id="top">
{hero("Kontakt", J['naslovna_slika'])}
<section class="reach2" id="sadrzaj">
  <figure class="reach2__img img-reveal"><img src="{src(J['slika'])}" alt="{a(J['opis_slike'])}" loading="lazy"></figure>
  <div class="reach2__body">
    <p class="eyebrow reveal">Kontakt</p>
    <h2 class="h-section" data-split>{t(J['naslov'])}</h2>
    <p class="reach2__lead reveal" data-delay="1">{t(J['uvod'])}</p>
    <dl class="reach2__list reveal" data-delay="2">
      <div><dt>Telefon</dt><dd><a href="tel:{TEL}">{t(TEL_TXT)}</a></dd></div>
      <div><dt>WhatsApp</dt><dd><a href="{WA}" target="_blank" rel="noopener">Pošaljite poruku</a></dd></div>
      <div><dt>Instagram</dt><dd><a href="https://ig.me/m/{a(S['instagram'])}" target="_blank" rel="noopener">@{t(S['instagram'])}</a></dd></div>
      <div><dt>E-mail</dt><dd><a href="mailto:{MAIL}">{t(MAIL)}</a></dd></div>
      <div><dt>Adresa</dt><dd>{t(AD['ulica'])}<br>{t(AD['postanski_broj'])} {t(AD['grad'])}<br><span class="reach2__muted">{t(AD['napomena'])}</span></dd></div>
      <div><dt>Radno vrijeme</dt><dd>{hrs}<br><span class="open-now" data-open-now data-hours='{HOURS_JSON}'><i></i><span></span></span></dd></div>
    </dl>
    <div class="reach2__links reveal" data-delay="3">
      <a class="link-line" href="{MAPS_DIR}" target="_blank" rel="noopener">Upute do salona</a>
      <a class="link-line" href="#upit">Pošaljite upit</a>
    </div>
  </div>
</section>

<section class="cform" id="upit">
  <div class="cform__head">
    <p class="eyebrow reveal">Upit</p>
    <h2 class="h-section" data-split>{t(J['upit_naslov'])}</h2>
    <p class="reveal" data-delay="1">{t(J['upit_uvod'])}</p>
  </div>
{(ROOT / "templates" / "upit-forma.html").read_text(encoding="utf-8")}
</section>

{map_block()}
<script src="js/upit.js" data-mail="{a(MAIL)}" data-wa="{a(digits(S['whatsapp'] or S['telefon']))}"></script>
</main>
"""
    return head(J["seo"]["naslov"], J["seo"]["opis"], "kontakt.html", J["naslovna_slika"], extra_ld=[crumbs("Kontakt", "kontakt.html")]) + LOADER + header() + main + footer()

def placeholder_page(p):
    live = p.get("objavljeno") and (p.get("sadrzaj") or "").strip()
    if live:
        body = f"""<section class="page-body page-body--text" id="sadrzaj">
<article class="legal legal--page">
{p['sadrzaj']}
</article>
</section>"""
    else:
        body = f"""<section class="page-body" id="sadrzaj">
  <p class="eyebrow reveal">Uskoro</p>
  <h2 class="h-section" data-split>Stranica u izradi</h2>
  <p class="reveal" data-delay="1">Ova stranica se upravo uređuje. U međuvremenu nas kontaktirajte za termin ili pogledajte naš rad na Instagramu.</p>
  <a class="btn reveal" data-delay="2" href="tel:{TEL}">Nazovite salon</a>
</section>"""
    main = f"""<main id="top">
{hero(p['naslov'], p['naslovna_slika'], p.get('fotograf') or None)}
{body}
</main>
"""
    title = f"{p['naslov']} · {S['naziv']}, {AD['grad']}"
    desc = p.get("seo_opis") or f"{p['naslov']} u salonu {S['naziv']}, {ADDR}."
    return head(title, desc, p["datoteka"], p["naslovna_slika"], noindex=not live) + LOADER + header() + main + footer(), bool(live)

def legal_page(fn, title, updated="29. listopada 2026."):
    body = (ROOT / "templates" / f"{fn}.html").read_text(encoding="utf-8")
    main = f"""<main id="top">
<article class="legal">
  <h1>{title}</h1>
  <p class="legal__date">Ažurirano: {updated}</p>
{body}
</article>
</main>
"""
    return head(f"{title} · {S['naziv']}", f"{title} weba {S['naziv']}, {T['naziv']}, {AD['grad']}.", fn + ".html") + LOADER + header() + main + footer()

def notfound_page():
    main = f"""<main id="top">
<section class="page-body nf" style="padding-top:clamp(140px,22vh,220px);text-align:center">
  <p class="eyebrow">Greška 404</p>
  <h1 class="h-section">Ova stranica ne postoji</h1>
  <p>Možda je premještena ili je adresa krivo upisana.</p>
  <p><a class="btn" href="index.html">Na početnu</a> <a class="btn btn--line" href="kontakt.html">Kontakt</a></p>
</section>
</main>
"""
    h = head(f"Stranica nije pronađena · {S['naziv']}", "Stranica nije pronađena.", "404.html", noindex=True)
    return h.replace("<head>", '<head>\n<base href="/">', 1) + LOADER + header() + main + footer()

# ---------------------------------------------------------------- izrada
# stranice koje automatski vode na drugu (Rezerviraj = Kontakt)
REDIRECTS = {"cesta-pitanja.html": "index.html", "rezervacija.html": "kontakt.html"}

def build():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    for d in ("css", "js", "img", "fonts"):
        shutil.copytree(ROOT / d, OUT / d, ignore=shutil.ignore_patterns("*.heic", "*.HEIC", ".DS_Store"))
    for f in ("favicon.png", "apple-touch-icon.png"):
        shutil.copy(ROOT / f, OUT / f)

    # analitika u consent.js
    cj = (OUT / "js" / "consent.js").read_text(encoding="utf-8")
    an = S["analitika"]
    cj = cj.replace("const GA_ID = '';", f"const GA_ID = {json.dumps(an.get('google_analytics_id', '').strip())};")
    cj = cj.replace("const META_PIXEL_ID = '';", f"const META_PIXEL_ID = {json.dumps(an.get('meta_pixel_id', '').strip())};")
    (OUT / "js" / "consent.js").write_text(cj, encoding="utf-8")

    pages = {
        "index.html": index_page(), "usluge.html": usluge_page(), "cjenik.html": cjenik_page(),
        "bridal.html": bridal_page(), "o-salonu.html": salon_page(), "proizvodi.html": proizvodi_page(),
        "poklon-bonovi.html": poklon_page(), "kontakt.html": kontakt_page(),
        "pravila-privatnosti.html": legal_page("pravila-privatnosti", "Pravila privatnosti"),
        "politika-kolacica.html": legal_page("politika-kolacica", "Politika kolačića"),
        "404.html": notfound_page(),
    }
    indexable = [k for k in pages if k != "404.html"]
    for p in C("podstranice")["stranice"]:
        if p["datoteka"] in REDIRECTS: continue
        pages[p["datoteka"]], live = placeholder_page(p)
        if live: indexable.append(p["datoteka"])
    # stare adrese: preusmjeravanje
    for old, new in REDIRECTS.items():
        canon = BASE + "/" + ("" if new == "index.html" else new)
        pages[old] = f'<!doctype html><html lang="hr"><head><meta charset="utf-8"><meta name="robots" content="noindex"><link rel="canonical" href="{canon}"><meta http-equiv="refresh" content="0; url={new}"><title>{t(S["naziv"])}</title></head><body><a href="{new}">{t(S["naziv"])}</a></body></html>\n'

    for fn, doc in pages.items():
        (OUT / fn).write_text(doc, encoding="utf-8")

    today = datetime.date.today().isoformat()
    prio = {"index.html": "1.0", "usluge.html": "0.9", "cjenik.html": "0.9", "bridal.html": "0.9", "kontakt.html": "0.8"}
    urls = "\n".join(f"  <url><loc>{BASE}/{'' if f == 'index.html' else f}</loc><lastmod>{today}</lastmod><priority>{prio.get(f, '0.5' if 'pravila' in f or 'politika' in f else '0.7')}</priority></url>" for f in indexable)
    (OUT / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}\n</urlset>\n', encoding="utf-8")
    if PUBLIC:
        (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nDisallow: /cesta-pitanja.html\n\nSitemap: {BASE}/sitemap.xml\n", encoding="utf-8")
    else:
        (OUT / "sitemap.xml").unlink()
        (OUT / "robots.txt").write_text("User-agent: *\nAllow: /\n", encoding="utf-8")
    (OUT / "site.webmanifest").write_text(json.dumps({"name": S["naziv"], "short_name": "Karla Benić", "lang": "hr", "start_url": "/", "display": "browser",
        "background_color": "#ffffff", "theme_color": "#232323", "icons": [{"src": "img/icon-512.png", "sizes": "512x512", "type": "image/png"}, {"src": "apple-touch-icon.png", "sizes": "180x180", "type": "image/png"}]}, ensure_ascii=False), encoding="utf-8")
    (OUT / ".nojekyll").write_text("")
    if (ROOT / "CNAME").exists():
        shutil.copy(ROOT / "CNAME", OUT / "CNAME")
    print(f"Gotovo: {len(pages)} stranica u {OUT.name}/, " + (f"sitemap: {len(indexable)} adresa" if PUBLIC else "SKRIVENO od Googlea (noindex)"))

if __name__ == "__main__":
    build()
