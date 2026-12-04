#!/usr/bin/env python3
"""Agent-readiness layer for anaesthesia.ng (run after build.py).

A static generator cannot vary responses by Accept header, so this step adds
what agents need on top of the HTML build:

  - Markdown twins: docs/<path>index.md next to every content page, so an edge
    function can serve text/markdown for the same URL.
  - llms.txt: agent index with when-to-use guidance.
  - JSON-LD: full WebSite + Organization (contactPoint, address) on every page,
    replacing the minimal blocks the shell emits; per-article Article blocks
    are kept.
  - og:image: a generated 1200x630 social image plus meta tags on every page.

Run: python3 agentready.py   (needs pillow, fonttools, brotli for the image)
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # SITE_URL, SITE_NAME, DESCRIPTION, slugify, jsonld, OUT, CONTENT

CONTACT_EMAIL = "contact@anaesthesia.ng"
TYPE_LABELS = {"article": "Article", "clinical-note": "Clinical note", "news": "News"}

OG_LINES = (
    '<meta property="og:image" content="%s/assets/og-default.png">\n'
    '<meta property="og:image:width" content="1200">\n'
    '<meta property="og:image:height" content="630">\n'
    '<meta property="og:image:alt" content="anaesthesia.ng: advancing anaesthesia through knowledge">\n'
) % build.SITE_URL

LD_RE = re.compile(r'<script type="application/ld\+json">.*?</script>', re.S)


# ---------- content ----------

def load_raw():
    items = []
    for fn in sorted(os.listdir(build.CONTENT)):
        if not fn.endswith(".md"):
            continue
        raw = open(os.path.join(build.CONTENT, fn), encoding="utf-8").read()
        m = re.match(r"^---\n(.*?)\n---\n?(.*)$", raw, re.S)
        if not m:
            continue
        meta = {}
        for line in m.group(1).split("\n"):
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()
        meta["body_md"] = m.group(2)
        items.append(meta)
    return items


def item_path(it):
    t = it.get("type", "page")
    slug = build.slugify(it["title"])
    if t in ("article", "clinical-note", "news"):
        return "/library/%s/" % slug
    return it.get("path", "/%s/" % slug)


# ---------- markdown ----------

def home_markdown():
    u = build.SITE_URL
    return (
        "# %s\n\n> %s\n\n"
        "Independent, human-reviewed academic hub for anaesthesia in Nigeria and "
        "West Africa. Static site; every content page is available in HTML and in "
        "Markdown (send `Accept: text/markdown`, or open the same address with "
        "`index.md` appended).\n\n"
        "- Library (every article, clinical note and news item): %s/library/\n"
        "- Examinations hub (WACS, NPMCN, Diploma): %s/examinations/\n"
        "- Study resources: %s/study-resources/\n"
        "- Research guides: %s/research/\n"
        "- Opportunities board: %s/opportunities/\n"
        "- About the site: %s/about/\n"
        "- Editorial policy: %s/editorial-policy/\n"
        "- Disclaimer (educational use only): %s/disclaimer/\n"
        "- Index for agents: %s/llms.txt\n"
        "- Sitemap: %s/sitemap.xml\n"
    ) % (build.SITE_NAME, build.DESCRIPTION, u, u, u, u, u, u, u, u, u, u)


def item_markdown(it):
    path = item_path(it)
    bits = [TYPE_LABELS.get(it.get("type", "page"), it.get("type", "page"))]
    if it.get("category"):
        bits.append(it["category"])
    if it.get("date"):
        bits.append("Published " + it["date"])
    bits.append("Last reviewed " + it.get("reviewed", it.get("date", build.TODAY)))
    lines = ["# " + it["title"], "", " | ".join(bits), "",
             "Source: " + build.SITE_URL + path, "",
             it["body_md"].strip(), ""]
    if it.get("type") in ("article", "clinical-note"):
        lines += ["---", "",
                  "Educational use only, not clinical advice. " + build.SITE_URL + "/disclaimer/"]
    return "\n".join(lines) + "\n"


def page_markdown(p):
    return ("# %s\n\nSource: %s\n\n%s\n"
            % (p["title"], build.SITE_URL + item_path(p), p["body_md"].strip()))


def library_markdown(items):
    lines = ["# Library", "",
             "Every article, clinical note and news item on anaesthesia.ng, in one list.", ""]
    for it in items:
        bits = [TYPE_LABELS.get(it.get("type", "page"), it.get("type", "page"))]
        if it.get("category"):
            bits.append(it["category"])
        if it.get("date"):
            bits.append(it["date"])
        lines.append("- [%s](%s) - %s" % (it["title"], build.SITE_URL + item_path(it), " | ".join(bits)))
    lines.append("")
    return "\n".join(lines)


def llms_text(articles, notes, news, pages):
    u = build.SITE_URL
    lines = [
        "# %s" % build.SITE_NAME, "",
        "> %s" % build.DESCRIPTION, "",
        "Static site. Every content page is available in HTML and in Markdown: request "
        "it with `Accept: text/markdown` (Content-Type: text/markdown), or open the "
        "same address with `index.md` appended. A missing page returns HTTP 404 with a "
        "Markdown error body when you ask for Markdown. Human-reviewed editorial "
        "process; see the editorial policy.", "",
        "## When to use this site", "",
        "Good fit:", "",
        "- Plain-language, referenced explanations of anaesthesia topics (pre-oxygenation, "
        "spinal hypotension, postoperative nausea, evidence hierarchies and more).",
        "- Exam frameworks and viva technique for Nigerian postgraduate anaesthesia "
        "examinations (WACS, NPMCN, Diploma).",
        "- Anaesthesia vacancies in Nigeria (permanent, locum, training/fellowship) on "
        "the Opportunities board.",
        "",
        "Not a fit:", "",
        "- Real-time clinical decision support, drug dosing calculations or emergency "
        "care guidance. Nothing here replaces clinical judgement; see the disclaimer.",
        "",
        "## How to call the site", "",
        "- Any content page: send `Accept: text/markdown`, or append `index.md` to the address.",
        "- Page list: %s/sitemap.xml. Search index: %s/search-index.json." % (u, u),
        "- Contact: %s (email) via %s/contact/." % (CONTACT_EMAIL, u),
        "",
        "## Library (%d items)" % (len(articles) + len(notes) + len(news)), "",
        "- [Library index](%s/library/): every item, filterable by type and topic." % u,
        "",
    ]
    for it in articles + notes + news:
        bits = [TYPE_LABELS.get(it.get("type", "page"), it.get("type", "page"))]
        if it.get("category"):
            bits.append(it["category"])
        lines.append("- [%s](%s) - %s" % (it["title"], u + item_path(it), " | ".join(bits)))
    lines += ["", "## Pages", ""]
    for p in pages:
        if item_path(p) == "/":
            continue
        lines.append("- [%s](%s)" % (p["title"], u + item_path(p)))
    lines += ["", "## Editorial", "",
              "- [About](%s/about/) - [Editorial policy](%s/editorial-policy/) "
              "- [Disclaimer](%s/disclaimer/) - [Contact](%s/contact/)" % (u, u, u, u)]
    return "\n".join(lines) + "\n"


# ---------- html upgrades ----------

def site_org_ld():
    site = {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": build.SITE_NAME,
        "url": build.SITE_URL + "/",
        "description": build.DESCRIPTION,
        "inLanguage": "en-NG",
        "publisher": {"@type": "Organization", "name": build.SITE_NAME,
                      "url": build.SITE_URL + "/"},
        "potentialAction": {
            "@type": "SearchAction",
            "target": {"@type": "EntryPoint",
                       "urlTemplate": build.SITE_URL + "/search/?q={search_term_string}"},
            "query-input": "required name=search_term_string",
        },
    }
    org = {
        "@context": "https://schema.org",
        "@type": "Organization",
        "name": build.SITE_NAME,
        "url": build.SITE_URL + "/",
        "description": build.DESCRIPTION,
        "email": CONTACT_EMAIL,
        "contactPoint": [{
            "@type": "ContactPoint",
            "contactType": "editorial",
            "email": CONTACT_EMAIL,
            "availableLanguage": ["en"],
        }],
        "address": {
            "@type": "PostalAddress",
            "addressLocality": "Kano",
            "addressCountry": "NG",
        },
    }
    return build.jsonld([site, org])


def upgrade_html(html_text):
    blocks = LD_RE.findall(html_text)
    kept = []
    for b in blocks:
        inner = b[b.index(">") + 1:b.rindex("<")]
        try:
            data = json.loads(inner)
        except Exception:
            kept.append(b)
            continue
        t = data.get("@type") if isinstance(data, dict) else None
        if t == "WebSite" or (t == "Organization" and "contactPoint" not in data):
            continue
        kept.append(b)
    html_text = LD_RE.sub("", html_text)
    if 'property="og:image"' not in html_text:
        m = re.search(r'<meta property="og:url"[^>]*>\n?', html_text)
        if m:
            html_text = html_text[:m.end()] + OG_LINES + html_text[m.end():]
        else:
            html_text = html_text.replace("</head>", OG_LINES + "</head>")
    inject = site_org_ld() + "\n" + "\n".join(kept) + ("\n" if kept else "")
    return html_text.replace("</head>", inject + "</head>")


# ---------- social image ----------

def make_og_image(dest):
    try:
        from fontTools.ttLib import TTFont
        from fontTools.varLib.instancer import instantiateVariableFont
        from PIL import Image, ImageDraw, ImageFont
    except ImportError as e:
        print("og image skipped (missing dependency: %s)" % e)
        return False
    woff = os.path.join(build.ROOT, "assets", "fonts", "Literata-Variable.woff2")
    tmp600, tmp400 = "/tmp/og-literata-600.ttf", "/tmp/og-literata-400.ttf"
    for wght, out in ((600, tmp600), (400, tmp400)):
        f = TTFont(woff)
        f.flavor = None
        instantiateVariableFont(f, {"wght": wght})
        f.save(out)

    W, H = 1200, 630
    BG = (5, 48, 47)        # #05302F
    ACCENT = (10, 90, 98)   # #0A5A62
    INK = (235, 239, 242)   # #EBEFF2
    MUTE = (168, 190, 193)
    TEAL = (127, 200, 194)

    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 14, H], fill=ACCENT)
    s, ox, oy = 10, 84, 64
    pts = [(4, 23), (10, 23), (13, 10), (20, 10), (23, 23), (28, 23)]
    d.line([(ox + x * s, oy + y * s) for x, y in pts],
           fill=TEAL, width=max(4, int(s * 0.62)), joint="curve")
    title = ImageFont.truetype(tmp600, 96)
    sub = ImageFont.truetype(tmp400, 40)
    d.text((ox, 310), "anaesthesia", font=title, fill=INK)
    d.text((ox + d.textlength("anaesthesia", font=title), 310), ".ng",
           font=title, fill=TEAL)
    y = 460
    for ln in ("Clinical notes, articles and exam frameworks",
               "for anaesthesia in Nigeria and West Africa."):
        d.text((ox, y), ln, font=sub, fill=MUTE)
        y += 62
    img.save(dest, optimize=True)
    return True


# ---------- main ----------

def main():
    items = load_raw()
    articles = sorted([i for i in items if i.get("type") == "article"],
                      key=lambda x: x.get("date", ""), reverse=True)
    notes = sorted([i for i in items if i.get("type") == "clinical-note"],
                   key=lambda x: x.get("date", ""), reverse=True)
    news = sorted([i for i in items if i.get("type") == "news"],
                  key=lambda x: x.get("date", ""), reverse=True)
    pages = [i for i in items if i.get("type", "page") == "page"]

    def write_md(path, text):
        full = os.path.join(build.OUT, path.lstrip("/"))
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(os.path.join(full, "index.md"), "w", encoding="utf-8") as f:
            f.write(text)

    write_md("/", home_markdown())
    for it in articles + notes + news:
        write_md(item_path(it), item_markdown(it))
    write_md("/library/", library_markdown(articles + notes + news))
    for p in pages:
        write_md(item_path(p), page_markdown(p))
    with open(os.path.join(build.OUT, "llms.txt"), "w", encoding="utf-8") as f:
        f.write(llms_text(articles, notes, news, pages))

    n = 0
    for root, dirs, files in os.walk(build.OUT):
        if os.path.basename(root) == "assets":
            continue
        for fn in files:
            if fn.endswith(".html"):
                p = os.path.join(root, fn)
                with open(p, encoding="utf-8") as f:
                    html_text = f.read()
                with open(p, "w", encoding="utf-8") as f:
                    f.write(upgrade_html(html_text))
                n += 1

    made = make_og_image(os.path.join(build.OUT, "assets", "og-default.png"))
    print("agentready: %d markdown twins, llms.txt, %d html pages upgraded, og image %s"
          % (len(items) + 2, n, "generated" if made else "SKIPPED"))


if __name__ == "__main__":
    main()
