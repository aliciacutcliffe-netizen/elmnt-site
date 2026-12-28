#!/usr/bin/env python3
"""Builds the ELMNT Earth site into ./site from data/ and content/.

Run:  python3 build.py
Netlify runs this automatically on every deploy (see netlify.toml).
To change a price, stock level or description, edit data/products.json.
"""
import html, json, re, shutil
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

ROOT = Path(__file__).parent
OUT = ROOT / "site"
CDN = "https://cdn.shopify.com/s/files/1/0798/6790/4231/"

# Google Analytics (GA4) — counts visitors on every page.
GA_ID = "G-VZL94YFLF2"
GA = f"""<script async src="https://www.googletagmanager.com/gtag/js?id={GA_ID}"></script>
<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments)}}gtag('js',new Date());gtag('config','{GA_ID}');</script>"""

SITE = json.loads((ROOT / "data/site.json").read_text())
PRODUCTS = json.loads((ROOT / "data/products.json").read_text())
CATS = dict(SITE["categories"])

# Sitewide sale (data/site.json → "sale"). The sale price is always worked out from the
# full price before any discount ("c", or "p" if there is no "c"), so it never stacks
# on top of an earlier sale. data/products.json itself is never changed.
# To end the sale, delete the "sale" block from data/site.json.
SALE = SITE.get("sale") or {}
SALE_PCT = int(SALE.get("percent") or 0)
if SALE_PCT:
    for _p in PRODUCTS:
        full = Decimal(str(max(_p.get("c") or 0, _p["p"])))
        _p["c"] = float(full)
        _p["p"] = float((full * (100 - SALE_PCT) / 100).quantize(Decimal("0.01"), ROUND_HALF_UP))
esc = html.escape


def img(path, width=None):
    """Local /images/... paths are used as-is; Shopify paths point at the CDN."""
    if path.startswith("/"):
        # Netlify's image CDN shrinks and converts photos (to WebP/AVIF) on the fly,
        # so phones download ~50-150 KB instead of 2-3 MB PNGs.
        return f"/.netlify/images?url={path}&w={width or 1600}&q=75"
    url = CDN + path
    if width:
        url += ("&" if "?" in url else "?") + f"width={width}"
    return url


def money(v):
    return f"${v:,.2f}"


def price_html(p):
    s = f'<span class="price">{money(p["p"])}'
    if p.get("c") and p["c"] > p["p"]:
        s += f'<s>{money(p["c"])}</s>'
    return s + "</span>"


def stock_label(p):
    n = p.get("stock", 0)
    if n <= 0:
        return '<span class="tag out">Sold out</span>'
    if p.get("x") in ("holder", "shell") or p["cat"] == "inti" and n == 1:
        return '<span class="tag">One of one</span>'
    if n <= 3:
        return f'<span class="tag">Only {n} left</span>'
    return ""


def page(title, body, desc="", path="/", noindex=False, current=""):
    full_title = title if title.startswith(SITE["name"]) else f"{title} | {SITE['name']}"
    nav = [("/shop/", "Shop"), ("/wholesale/", "Wholesale")]
    nav_html = "".join(
        f'<a href="{h}"{" aria-current=page" if current == h else ""}>{t}</a>' for h, t in nav
    )
    foot_links = [("/shop/", "Shop"), ("/wholesale/", "Wholesale"), ("/pages/palo-santo/", "Our story"), ("/pages/shipping/", "Shipping"), ("/pages/returns/", "Returns"),
                  ("/pages/faq/", "FAQ"), ("/pages/contact/", "Contact")]
    foot_html = "".join(f'<a href="{h}">{t}</a>' for h, t in foot_links)
    robots = '<meta name="robots" content="noindex">' if noindex else ""
    return f"""<!DOCTYPE html>
<html lang="en-AU">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{SITE['url']}{path}">
<meta property="og:title" content="{esc(full_title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{SITE['url']}{path}">
<meta property="og:site_name" content="{SITE['name']}">
<meta name="theme-color" content="#ffffff">
{robots}
<link rel="icon" href="{img(SITE['logo'], 64)}">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@62..125,100..900&display=swap">
<link rel="stylesheet" href="/style.css">
{GA}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
{f'<a class="saleband" href="/shop/">{esc(SALE["banner"])}</a>' if SALE_PCT else ""}
<header class="top"><div class="wrap">
<a class="brand" href="/">ELMNT EARTH</a>
<nav class="nav" aria-label="Main">{nav_html}</nav>
<button class="cartbtn" type="button" data-open-cart aria-label="Open cart">
<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 8h14l-1.2 11.2a2 2 0 0 1-2 1.8H8.2a2 2 0 0 1-2-1.8z"/><path d="M9 8V6a3 3 0 0 1 6 0v2"/></svg>
<span class="count" data-cart-count></span></button>
</div></header>
<main id="main">
{body}
</main>
<footer class="foot"><div class="wrap">
<div class="cols">{foot_html}</div>
<p>© ELMNT Earth · Sydney, Australia · <a href="mailto:{SITE['email']}">{SITE['email']}</a></p>
</div></footer>
<div class="scrim" data-close-cart></div>
<aside class="drawer" aria-label="Your cart" aria-hidden="true">
<header><h2>Your cart</h2><button class="x" type="button" data-close-cart aria-label="Close cart">×</button></header>
<div class="lines" data-cart-lines></div>
<div class="summary" data-cart-summary></div>
</aside>
<div class="toast" role="status" aria-live="polite" data-toast></div>
<script src="/cart.js" defer></script>
</body>
</html>"""


def card(p):
    url = f"/products/{p['h']}/"
    first = p["img"][0]
    sold = p.get("stock", 0) <= 0
    return f"""<article class="card" data-cat="{p['cat']}">
<a class="img" href="{url}"><img src="{img(first[0], 600)}" alt="{esc(first[1])}" loading="lazy" width="600" height="600"></a>
<div class="info">{stock_label(p)}<h3><a href="{url}">{esc(p['t'])}</a></h3>
<div class="row">{price_html(p)}<button class="add-mini" type="button" data-add="{p['h']}" aria-label="Add {esc(p['t'])} to cart"{" disabled" if sold else ""}>+</button></div>
</div></article>"""


INTI_HOLDER = ("<p>Made by a local artist born in Lima, Peru, who now calls Sydney home, each INTI piece carries the bold, "
               "fluorescent spirit of Peruvian chicha art into a form you can live with every day.</p>"
               "<p>Designed to hold incense while standing as an object in its own right.</p>"
               "<p><strong>Size:</strong> {size}<br><strong>Edition:</strong> One of one<br><strong>Made in:</strong> Sydney, Australia</p>"
               "<p>Made by hand. Made to be used. Never made twice.</p>")
INTI_SHELL = ("<p>Painted by a local artist born in Lima, Peru, who now calls Sydney home, each INTI shell carries the bold, "
              "fluorescent spirit of Peruvian chicha art into the natural forms of the ocean.</p>"
              "<p>Each shell is painted individually, so no two share the same markings or character.</p>"
              "<ul><li>Hand-painted decorative shell</li><li>Dimensions: {size}</li>"
              "<li>One of a kind: the piece pictured is the piece you'll receive</li>"
              "<li>For decorative use only. Not suitable for burning incense or holding hot ash</li></ul>")


def product_page(p):
    d = p["d"]
    if p.get("x") == "holder":
        d += INTI_HOLDER.format(size=esc(p["size"]))
    elif p.get("x") == "shell":
        d = "<p>A little piece of art, inspired by the sea.</p>" + d + INTI_SHELL.format(size=esc(p["size"]))
    if p["cat"] in ("incense", "mist"):
        d += '<p><strong>New to Palo Santo?</strong> <a href="/pages/palo-santo/">Read where ours comes from and how to burn it.</a></p>'
    imgs = p["img"]
    thumbs = ""
    if len(imgs) > 1:
        thumbs = '<div class="thumbs">' + "".join(
            f'<button type="button" data-thumb="{img(u, 1200)}" data-alt="{esc(a)}" aria-current="{"true" if i == 0 else "false"}" aria-label="View image {i + 1}">'
            f'<img src="{img(u, 160)}" alt="" loading="lazy"></button>' for i, (u, a) in enumerate(imgs)) + "</div>"
    n = p.get("stock", 0)
    sold = n <= 0
    max_q = min(n, 20)
    if sold:
        stock_note = "Sold out"
    elif p["cat"] == "inti" and n == 1:
        stock_note = "One of one. Once it's gone, it's gone."
    elif n <= 3:
        stock_note = f"Only {n} left"
    else:
        stock_note = "In stock · ships from Sydney in 1–3 business days"
    related = [q for q in PRODUCTS if q["cat"] == p["cat"] and q["h"] != p["h"] and q.get("stock", 0) > 0 and not q.get("hide")][:4]
    rel = ""
    if related:
        rel = f'<section class="section"><h2>More {esc(CATS[p["cat"]])}</h2><div class="grid">{"".join(card(q) for q in related)}</div></section>'
    ld = {
        "@context": "https://schema.org", "@type": "Product", "name": p["t"],
        "image": [img(u) for u, _ in imgs], "brand": {"@type": "Brand", "name": SITE["name"]},
        "description": re.sub(r"<[^>]+>", " ", p["d"]).strip()[:500],
        "offers": {"@type": "Offer", "priceCurrency": "AUD", "price": f'{p["p"]:.2f}',
                   "availability": "https://schema.org/" + ("OutOfStock" if sold else "InStock"),
                   "url": f'{SITE["url"]}/products/{p["h"]}/'},
    }
    body = f"""<div class="wrap">
<p class="crumb"><a href="/shop/">Shop</a> / <a href="/shop/#{p['cat']}">{esc(CATS[p['cat']])}</a></p>
<div class="pd">
<div class="gallery"><div class="main"><img data-main src="{img(imgs[0][0], 1200)}" alt="{esc(imgs[0][1])}" width="1200" height="1200"></div>{thumbs}</div>
<div>
<h1>{esc(p['t'])}</h1>
{price_html(p)}
<p class="stock">{stock_note}</p>
<div class="buy">
<div class="qty" data-qty data-max="{max_q}"><button type="button" data-step="-1" aria-label="Decrease quantity">−</button><output>1</output><button type="button" data-step="1" aria-label="Increase quantity">+</button></div>
<button class="btn" type="button" data-add="{p['h']}" data-with-qty{" disabled" if sold else ""}>{"Sold out" if sold else "Add to cart"}</button>
</div>
<p class="note">Secure checkout with Stripe · Cards, Apple Pay &amp; Google Pay</p>
<div class="desc">{d}</div>
</div></div>
{rel}
</div>
<script type="application/ld+json">{json.dumps(ld)}</script>"""
    desc = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", p["d"])).strip()[:155]
    return page(p["t"], body, desc, f"/products/{p['h']}/", current="/shop/")


def shop_page():
    chips = '<button class="chip" type="button" data-filter="" aria-pressed="true">All</button>' + "".join(
        f'<button class="chip" type="button" data-filter="{k}" aria-pressed="false">{esc(v)}</button>' for k, v in SITE["categories"])
    # "hide": true in data/products.json keeps a product's own page but leaves it off the shop page
    in_stock = sorted((p for p in PRODUCTS if not p.get("hide")), key=lambda p: p.get("stock", 0) <= 0)
    body = f"""<div class="wrap section">
<h1>Shop</h1>
{f'<p class="shopnote">{SALE_PCT}% off everything while stocks last. Sale prices are shown below and applied automatically.</p>' if SALE_PCT else ""}
<div class="chips" role="group" aria-label="Filter by category">{chips}</div>
<div class="grid" data-grid>{"".join(card(p) for p in in_stock)}</div>
</div>"""
    return page("Shop Palo Santo, Incense & INTI Art", body,
                "Shop Palo Santo incense hand pressed in Peru, Palo Santo Spray, Palo Santo jewellery and one-of-one INTI art.", "/shop/", current="/shop/")


def palo_santo_range():
    return [p for p in PRODUCTS if p["cat"] in ("incense", "mist")]


STORY = """<section class="band"><div class="wrap">
<h2>Only from trees that have already fallen.</h2>
<p>Our Palo Santo is gathered in the dry forests of Piura and hand pressed in Huanchaco, on Peru's northern coast. No living trees are cut down.</p>
<a href="/pages/palo-santo/">Read our story</a>
</div></section>"""


def home_page():
    hero = PRODUCTS[0]["img"][0]
    featured = [p for p in palo_santo_range() if p.get("stock", 0) > 0][:4]
    body = f"""<section class="lead-in"><div class="wrap">
<div class="words">
<h1>Palo Santo, hand pressed in Peru.</h1>
<p>Incense made only from naturally fallen trees. For your home, or for your shelves.</p>
<div class="ctas"><a class="btn" href="/shop/">Shop</a><a class="btn ghost" href="/wholesale/">Wholesale</a></div>
</div>
<img src="{img(hero[0], 1100)}" alt="{esc(hero[1])}" width="1086" height="1086" fetchpriority="high">
</div></section>
<section class="section"><div class="wrap">
<div class="section-head"><h2>Shop</h2><a href="/shop/">View all</a></div>
<div class="grid">{"".join(card(p) for p in featured)}</div>
</div></section>
{STORY}
<section class="section stock-cta"><div class="wrap">
<h2>Stock ELMNT Earth in your shop</h2>
<p>Tell us about your shop and we'll send you the price list.</p>
<a class="btn" href="/wholesale/#enquire">Request wholesale pricing</a>
</div></section>"""
    return page(f"{SITE['name']} | Palo Santo from Peru", body,
                "Palo Santo incense hand pressed in Huanchaco, Peru, made only from naturally fallen trees. Shop online, or stock ELMNT Earth in your shop.", "/", current="/")


def wholesale_page():
    tiles = "".join(
        f'<div class="tile"><img src="{img(p["img"][0][0], 700)}" alt="{esc(p["img"][0][1])}" loading="lazy" width="700" height="700"><h3>{esc(p["t"].removesuffix(" Incense") if p["t"] != "Palo Santo Incense" else p["t"])}</h3></div>'
        for p in palo_santo_range())
    body = f"""<section class="lead-in centred"><div class="wrap">
<div class="words">
<h1>Palo Santo for your shelves.</h1>
<p>Hand pressed incense from Peru, and a Palo Santo spray to match.</p>
<div class="ctas"><a class="btn" href="#enquire">Request wholesale pricing</a></div>
</div>
</div></section>
<section class="section"><div class="wrap">
<h2 class="plain">The range</h2>
<div class="tiles">{tiles}</div>
</div></section>
{STORY}
<section class="section" id="enquire"><div class="wrap enquire">
<div>
<h2>Become a stockist</h2>
<p>Tell us about your shop and we'll send you the price list and what's in stock.</p>
</div>
<form class="form" name="wholesale" method="POST" action="/pages/thanks/" data-netlify="true" netlify-honeypot="company-url">
<input type="hidden" name="form-name" value="wholesale">
<p class="hp"><label>Leave blank <input name="company-url" tabindex="-1" autocomplete="off"></label></p>
<label>Shop name<input name="shop" required autocomplete="organization"></label>
<label>Your name<input name="name" required autocomplete="name"></label>
<label>Email<input type="email" name="email" required autocomplete="email"></label>
<label>Website or Instagram<input name="link"></label>
<label>Anything else? (optional)<textarea name="message" rows="3"></textarea></label>
<button class="btn" type="submit">Request wholesale pricing</button>
</form>
</div></section>"""
    return page("Wholesale", body,
                "Stock ELMNT Earth: Palo Santo incense hand pressed in Peru, and Palo Santo Spray. Request the wholesale price list.", "/wholesale/", current="/wholesale/")


def content_page(f):
    raw = f.read_text()
    m = re.match(r"<!--(.*?)-->\s*", raw, re.S)
    meta = {}
    for part in m.group(1).split("|"):
        if ":" in part:
            k, v = part.split(":", 1)
            meta[k.strip()] = v.strip()
        elif part.strip():
            meta[part.strip()] = True
    body_html = raw[m.end():]
    handle = f.stem
    path = f"/pages/{handle}/"
    extra = f' {meta["class"]}' if isinstance(meta.get("class"), str) else ""
    body = f'<div class="wrap narrow prose{extra}"><h1>{esc(meta["title"])}</h1>{body_html}</div>'
    return path, page(meta["title"], body, meta.get("desc", ""), path, noindex="noindex" in meta, current=path)


def thank_you():
    body = """<div class="wrap narrow prose" style="text-align:center">
<img src="%s" alt="" style="width:80px;margin:24px auto 0">
<h1>Thank you</h1>
<p class="lead">Your order is confirmed. A receipt is on its way to your inbox, and we'll email tracking once it's dispatched from Sydney.</p>
<p><a class="btn" href="/shop/">Keep browsing</a></p>
</div>
<script>try{localStorage.removeItem('elmnt-cart')}catch(e){}</script>""" % img(SITE["logo"], 200)
    return page("Thank you", body, "Order confirmed.", "/thank-you/", noindex=True)


def not_found():
    body = '<div class="wrap narrow prose" style="text-align:center"><h1>Page not found</h1><p>That page has moved or no longer exists.</p><p><a class="btn" href="/shop/">Go to the shop</a></p></div>'
    return page("Page not found", body, "", "/404", noindex=True)


def write(rel, text):
    path = OUT / rel.strip("/")
    if rel.endswith("/"):
        path = path / "index.html"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(ROOT / "static", OUT)
    # ELMNT Studio (studio/) and the pages in archive/ are kept here but are no longer published.
    write("/", home_page())
    write("/shop/", shop_page())
    write("/wholesale/", wholesale_page())
    for p in PRODUCTS:
        write(f"/products/{p['h']}/", product_page(p))
    pages = []
    for f in sorted((ROOT / "content").glob("*.html")):
        path, text = content_page(f)
        write(path, text)
        if 'name="robots" content="noindex"' not in text:
            pages.append(path)
    write("/thank-you/", thank_you())
    (OUT / "404.html").write_text(not_found())

    catalog = {p["h"]: {"t": p["t"], "p": p["p"], "s": p.get("stock", 0), "i": img(p["img"][0][0], 200)} for p in PRODUCTS}
    (OUT / "catalog.json").write_text(json.dumps(catalog, separators=(",", ":")))

    urls = ["/", "/shop/", "/wholesale/"] + [f"/products/{p['h']}/" for p in PRODUCTS] + [u for u in pages if "thanks" not in u]
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + "".join(f"<url><loc>{SITE['url']}{u}</loc></url>" for u in urls) + "</urlset>\n")
    (OUT / "robots.txt").write_text(f"User-agent: *\nDisallow: /thank-you/\nSitemap: {SITE['url']}/sitemap.xml\n")
    # The checkout function reads prices from this generated module (never from the browser)
    (ROOT / "netlify/catalog.mjs").write_text("export default " + json.dumps(PRODUCTS, ensure_ascii=False) + ";\n"
                                              + "export const SALE = " + json.dumps({"percent": SALE_PCT}) + ";\n")
    # Session booking settings for netlify/functions/book.mjs (times, price, notice, blocked dates)
    (ROOT / "netlify/booking.mjs").write_text("export default " + json.dumps(SITE.get("booking", {}), ensure_ascii=False) + ";\n")
    print(f"Built {len(PRODUCTS)} products and {len(pages)} pages into {OUT}")


if __name__ == "__main__":
    main()
