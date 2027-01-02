#!/usr/bin/env python3
"""anaesthesia.ng static site generator.

Stdlib only. Reads content/*.md and writes the static site to docs/.
Each content file starts with front matter (--- ... ---) holding title, type,
path/slug, category, date, excerpt and author; the body is Markdown.
Run: python3 build.py
"""
import html
import json
import os
import posixpath
import re
import shutil
from datetime import date

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "docs")
CONTENT = os.path.join(ROOT, "content")

SITE_NAME = "anaesthesia.ng"
TAGLINE = "Advancing Anaesthesia Through Knowledge."
DESCRIPTION = ("The academic and professional knowledge hub for anaesthesia in "
               "Nigeria and Africa: articles, clinical notes, examination guidance "
               "and research resources.")
SITE_URL = "https://anaesthesia.ng"
TODAY = date.today().isoformat()

# ---- OpportunityBoard v0 config ----
# Web3Forms public access key (public by design; submissions go to the
# mailbox the Web3Forms account was created with). No secret lives here.
W3F_ACCESS_KEY = "ed40ec04-304d-434a-a07d-5eeb0e971488"
W3F_ENDPOINT = "https://api.web3forms.com/submit"
OPPORTUNITIES_JSON = os.path.join(ROOT, "data", "opportunities.json")
OPP_BOARD_PATH = "/opportunities/"
OPP_FORM_PATH = "/post-vacancy/"
OPP_THANKS_PATH = "/post-vacancy/thanks/"
OPP_TYPES = ("permanent", "locum", "training/fellowship")
OPP_NIGERIAN_STATES = [
    "Abia", "Adamawa", "Akwa Ibom", "Anambra", "Bauchi", "Bayelsa", "Benue",
    "Borno", "Cross River", "Delta", "Ebonyi", "Edo", "Ekiti", "Enugu", "FCT",
    "Gombe", "Imo", "Jigawa", "Kaduna", "Kano", "Katsina", "Kebbi", "Kogi",
    "Kwara", "Lagos", "Nasarawa", "Niger", "Ogun", "Ondo", "Osun", "Oyo",
    "Plateau", "Rivers", "Sokoto", "Taraba", "Yobe", "Zamfara",
]
OPP_TRUST_NOTE = ("anaesthesia.ng lists vacancies only. We do not employ, place "
                  "or recommend candidates and charge candidates nothing. "
                  "Apply directly to the hospital.")

CATEGORIES = [
    "General Anaesthesia", "Regional Anaesthesia", "Obstetric Anaesthesia",
    "Paediatric Anaesthesia", "Neuroanaesthesia", "Cardiothoracic Anaesthesia",
    "Critical Care", "Pain Medicine", "Anaesthesia Equipment and Technology",
    "Perioperative Medicine", "Patient Safety",
    "Research and Evidence-Based Practice",
]

NAV = [
    ("/", "Home"), ("/resources/", "Resources"), ("/library/", "Library"),
    ("/study-resources/", "Study Resources"),
    ("/examinations/", "Examinations"), ("/research/", "Research"),
    ("/opportunities/", "Opportunities"), ("/about/", "About"),
]

DEMO_NOTE = ("Demonstration content prepared to show the site structure. "
             "Replace or remove it after editorial review before launch.")

CRUMB_LABELS = {
    "examinations": "Examinations", "research": "Research", "library": "Library",
    "opportunities": "Opportunities", "resources": "Resources",
    "study-resources": "Study Resources", "about": "About", "contact": "Contact",
    "privacy": "Privacy", "disclaimer": "Disclaimer",
    "terms": "Terms of use", "cookies": "Cookies",
}


# ---------- helpers ----------

def slugify(s):
    s = s.lower().strip()
    s = re.sub(r"[^a-z0-9]+", "-", s)
    return s.strip("-")


def link(target, current):
    """Relative href from page at `current` (site-absolute, trailing /) to `target`."""
    r = posixpath.relpath(target, current)
    if r == ".":
        return "./"
    if target.endswith("/") and not r.endswith("/"):
        r += "/"
    return r


def esc(s):
    return html.escape(s or "", quote=True)


def esc_text(s):
    return html.escape(s or "", quote=False)


# ---------- tiny Markdown ----------

def _inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", s)
    s = re.sub(r"\[([^\]]+)\]\(((?:[^()]|\([^()]*\))+)\)", r'<a href="\2">\1</a>', s)
    # autolink bare URLs that are not already inside an href attribute or a link
    def _autolink(m):
        url = m.group(0)
        trail = ""
        while url and url[-1] in ".,;:!?)\"'":
            trail = url[-1] + trail
            url = url[:-1]
        if url.count("(") < url.count(")"):
            trail = ")" + trail
            url = url[:-1]
        return '<a href="%s">%s</a>%s' % (url, url, trail)
    s = re.sub(r'(?<![\w\'"=/(])(https?://[^\s<>"]+)', _autolink, s)
    return s


CALLOUT_LABELS = {
    "pearl": ("Clinical pearl", "pearl"),
    "clinical pearl": ("Clinical pearl", "pearl"),
    "did you know": ("Did you know?", "dyk"),
    "warning": ("Warning", "warning"),
    "caution": ("Warning", "warning"),
    "mistake": ("Common mistake", "mistake"),
    "common mistake": ("Common mistake", "mistake"),
    "myth": ("Myth", "myth"),
    "fact": ("Fact", "fact"),
    "exam tip": ("Exam tip", "tip"),
    "tip": ("Tip", "tip"),
    "mnemonic": ("Mnemonic", "mnemonic"),
    "case": ("Case vignette", "case"),
    "note": ("Note", "note"),
    "remember": ("Worth remembering", "remember"),
}


def parse_learn(lines):
    """Parse a '> Learn:' block into a what-you-will-learn box; None if it is not one."""
    if not lines or not lines[0].lower().startswith("learn:"):
        return None
    rest = lines[0][6:].strip()
    items = []
    for ln in lines[1:]:
        t = re.sub(r"^[-*]\s+", "", ln).strip()
        if t:
            items.append(t)
    if not items and rest:
        items = [rest]
    if not items:
        return None
    lis = "".join("<li>%s</li>" % _inline(i) for i in items)
    return ('<div class="learnbox"><p class="learn-title">What you will learn</p>'
            '<ul>%s</ul></div>' % lis)


def parse_deep(lines):
    """Parse a '> Deep:' block into an expandable deep-dive; None if it is not one."""
    if not lines or not lines[0].lower().startswith("deep:"):
        return None
    summary = lines[0][5:].strip()
    if not summary:
        return None
    paras = [ln.strip() for ln in lines[1:] if ln.strip()]
    if not paras:
        return None
    body = "".join("<p>%s</p>" % _inline(p) for p in paras)
    return ('<details class="deep"><summary>Go deeper: %s</summary>'
            '<div class="deep-body">%s</div></details>' % (_inline(summary), body))


def parse_quiz(lines):
    """Parse a '> Quiz:' block into an interactive MCQ; returns None if it is not one."""
    if not lines or not lines[0].lower().startswith("quiz:"):
        return None
    qtext = lines[0][5:].strip()
    if not qtext:
        return None
    opts, answer, why = [], None, None
    for ln in lines[1:]:
        m = re.match(r"^([A-Da-d])[.\)]\s+(.+)$", ln)
        if m and len(opts) < 6:
            opts.append((m.group(1).upper(), m.group(2).strip()))
            continue
        low = ln.lower()
        if low.startswith("answer:"):
            answer = ln[7:].strip().rstrip(".").strip().upper()
            continue
        if low.startswith("why:"):
            why = ln[4:].strip()
            continue
        if why is not None and answer and not m:
            why = why + " " + ln
            continue
        return None
    keys = [k for k, _ in opts]
    if len(opts) < 2 or not answer or answer not in keys:
        return None
    parts = ['<div class="quiz" data-answer="%s">' % answer,
             '<p class="quiz-q">%s</p>' % _inline(qtext),
             '<div class="quiz-opts">']
    for k, t in opts:
        parts.append('<button type="button" class="quiz-opt" data-key="%s"><span class="quiz-key">%s</span>%s</button>'
                     % (k, k, _inline(t)))
    parts.append('</div>')
    parts.append('<div class="quiz-feedback" hidden><p class="quiz-verdict"></p>')
    if why:
        parts.append('<p class="quiz-why">%s</p>' % _inline(why))
    parts.append('</div></div>')
    return "".join(parts)


def render_callouts(lines):
    """Turn '> Label: text' blockquote lines into styled callout boxes.

    Wrapped continuation lines (no label) join the box of the label above
    them, so a callout may wrap across source lines without splitting.
    """
    def is_label(line):
        key, _, rest = line.partition(":")
        return key.strip().lower() in CALLOUT_LABELS and bool(rest.strip())

    parts, i, n = [], 0, len(lines)
    while i < n:
        if is_label(lines[i]):
            k0 = lines[i].partition(":")[0].strip().lower()
            label, cls = CALLOUT_LABELS[k0]
            if k0 == "myth":
                myth_parts = [lines[i].partition(":")[2].strip()]
                i += 1
                while i < n and not is_label(lines[i]):
                    myth_parts.append(lines[i]); i += 1
                fact = None
                if i < n and lines[i].partition(":")[0].strip().lower() == "fact":
                    fact_parts = [lines[i].partition(":")[2].strip()]
                    i += 1
                    while i < n and not is_label(lines[i]):
                        fact_parts.append(lines[i]); i += 1
                    fact = " ".join(fact_parts)
                if fact:
                    parts.append('<div class="callout mythfact"><p class="myth"><span class="co-label">Myth</span> %s</p>'
                                 '<p class="fact"><span class="co-label">Fact</span> %s</p></div>'
                                 % (_inline(" ".join(myth_parts)), _inline(fact)))
                else:
                    parts.append('<div class="callout %s"><span class="co-label">%s</span><p>%s</p></div>'
                                 % (cls, label, _inline(" ".join(myth_parts))))
                continue
            tparts = [lines[i].partition(":")[2].strip()]
            i += 1
            while i < n and not is_label(lines[i]):
                tparts.append(lines[i]); i += 1
            parts.append('<div class="callout %s"><span class="co-label">%s</span><p>%s</p></div>'
                         % (cls, label, _inline(" ".join(tparts))))
            continue
        block = []
        while i < n and not is_label(lines[i]):
            block.append(lines[i]); i += 1
        parts.append("<blockquote><p>%s</p></blockquote>" % _inline(" ".join(block)))
    return "".join(parts)


def render_table(rows):
    """Minimal pipe-table support: | a | b | rows with a |---| separator."""
    def cells(r):
        return [c.strip() for c in r.strip().strip("|").split("|")]

    body_rows = []
    for r in rows[1:]:
        if re.match(r"^[\s|:\-]+$", r):
            continue
        body_rows.append(cells(r))
    thead = "<thead><tr>" + "".join("<th>%s</th>" % _inline(c) for c in cells(rows[0])) + "</tr></thead>"
    tbody = "<tbody>" + "".join("<tr>" + "".join("<td>%s</td>" % _inline(c) for c in cr) + "</tr>" for cr in body_rows) + "</tbody>"
    return '<div class="table-wrap"><table>%s%s</table></div>' % (thead, tbody)


def md(text):
    out, para, items, quote, table = [], [], None, [], []
    section = [None]
    refs = [False]
    used_ids = set()

    def flush_p():
        if para:
            out.append("<p>" + _inline(" ".join(para)) + "</p>")
            del para[:]

    def flush_l():
        nonlocal items
        if items is not None:
            tag, arr = items
            if tag == "ul" and section[0] and section[0].lower().startswith("reference"):
                tag = "ol"
            out.append("<" + tag + ">" + "".join("<li>" + _inline(i) + "</li>" for i in arr) + "</" + tag + ">")
            items = None

    def flush_q():
        if quote:
            first = quote[0].lower()
            handled = None
            if first.startswith("quiz:"):
                handled = parse_quiz(quote)
            elif first.startswith("deep:"):
                handled = parse_deep(quote)
            elif first.startswith("learn:"):
                handled = parse_learn(quote)
            out.append(handled if handled else render_callouts(quote))
            del quote[:]

    def flush_t():
        if table:
            out.append(render_table(table))
            del table[:]

    def flush_all():
        flush_p(); flush_l(); flush_q(); flush_t()

    def close_refs():
        if refs[0]:
            out.append("</div></details>")
            refs[0] = False

    for line in text.strip().split("\n"):
        s = line.strip()
        if not s:
            flush_all(); continue
        if s.startswith("|"):
            flush_p(); flush_l(); flush_q()
            table.append(s); continue
        flush_t()
        if s.startswith("> "):
            flush_p(); flush_l()
            quote.append(s[2:].strip()); continue
        flush_q()
        m_calc = re.match(r"^\[\[calc:([a-z0-9-]+)\]\]$", s)
        if m_calc:
            flush_all()
            out.append(calc_embed(m_calc.group(1)))
            continue
        m_img = re.match(r"^\[\[img:([A-Za-z0-9._-]+)(?:\|([^\]]+))?\]\]$", s)
        if m_img:
            flush_all()
            fn, cap = m_img.group(1), m_img.group(2)
            alt = esc_text(cap or fn.rsplit(".", 1)[0].replace("-", " "))
            html = ('<figure class="prose-figure"><img src="/assets/%s" alt="%s" '
                    'loading="lazy">' % (esc_text(fn), alt))
            if cap:
                html += '<figcaption>%s</figcaption>' % esc_text(cap)
            out.append(html + "</figure>")
            continue
        if s.startswith("### "):
            flush_all(); out.append("<h3>" + _inline(s[4:]) + "</h3>"); continue
        if s.startswith("## "):
            flush_all()
            heading = s[3:].strip()
            if heading.lower().startswith("reference"):
                close_refs()
                refs[0] = True
                section[0] = heading
                out.append('<details class="refs"><summary>References</summary><div class="refs-body">')
                continue
            close_refs()
            section[0] = heading
            sid = "sec-" + slugify(heading)
            base_sid, n = sid, 2
            while sid in used_ids:
                sid = "%s-%d" % (base_sid, n); n += 1
            used_ids.add(sid)
            out.append('<h2 id="%s">%s</h2>' % (sid, _inline(heading)))
            continue
        if s.startswith("- ") or s.startswith("* "):
            flush_p()
            if items is None or items[0] != "ul":
                flush_l()
                items = ["ul", []]
            items[1].append(s[2:]); continue
        m_num = re.match(r"^(\d+)\.\s+(.*)$", s)
        if m_num:
            flush_p()
            if items is None or items[0] != "ol":
                flush_l()
                items = ["ol", []]
            items[1].append(m_num.group(2)); continue
        if items is not None and items[1] and line[:1] in (" ", "\t"):
            items[1][-1] = (items[1][-1] + " " + s).strip()
            continue
        para.append(s)
    flush_all()
    close_refs()
    return "\n".join(out)


# ---------- content ----------

def load_content():
    items = []
    for fn in sorted(os.listdir(CONTENT)):
        if not fn.endswith(".md"):
            continue
        raw = open(os.path.join(CONTENT, fn), encoding="utf-8").read()
        m = re.match(r"^---\n(.*?)\n---\n?(.*)$", raw, re.S)
        if not m:
            raise SystemExit("front matter missing in content/%s" % fn)
        meta = {}
        for line in m.group(1).split("\n"):
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()
        meta["body_html"] = md(m.group(2))
        meta["file"] = fn
        items.append(meta)
    return items


def jsonld(objs):
    return "".join('<script type="application/ld+json">%s</script>' % json.dumps(o) for o in objs)


def site_jsonld():
    return jsonld([
        {"@context": "https://schema.org", "@type": "WebSite",
         "name": SITE_NAME, "url": SITE_URL + "/"},
        {"@context": "https://schema.org", "@type": "Organization",
         "name": SITE_NAME, "url": SITE_URL + "/"},
    ])


# ---------- page shell ----------

def shell(path, title, desc, body, active=None, demo=False, extra_head=""):
    cur = active or path
    root = "/" if cur == "/" else "/" + cur.strip("/").split("/")[0] + "/"

    def mark(t):
        return ' aria-current="page"' if t == root else ""

    canonical = SITE_URL + ("" if path == "/" else path)
    demo_html = ('<div class="demo-banner" role="note"><strong>Demonstration content.</strong> '
                 + esc_text(DEMO_NOTE) + "</div>") if demo else ""
    favicon = link("/assets/favicon.svg", path)
    css_link = link("/assets/style.css", path) + "?v=12"
    tokens_link = link("/assets/tokens.css", path) + "?v=1"
    base_link = link("/assets/base.css", path) + "?v=1"
    analytics_link = link("/assets/analytics.js", path)
    home_link = link("/", path)
    search_link = link("/search/", path)
    out = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="theme-color" content="#05302F">
<link rel="canonical" href="{canonical}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{SITE_NAME}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canonical}">
<link rel="icon" type="image/svg+xml" href="{favicon}">
<link rel="stylesheet" href="{tokens_link}">
<link rel="stylesheet" href="{base_link}">
<link rel="stylesheet" href="{css_link}">
<script src="{analytics_link}"></script>
<script src="https://analytics.ahrefs.com/analytics.js" data-key="6om6aGyIf+2IB1wG0IwmAA" async></script>
{site_jsonld()}{extra_head}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="site-header">
  <div class="wrap header-grid">
    <a class="wordmark" href="{home_link}" aria-label="anaesthesia.ng home">anaesthesia<span>NG</span></a>

    <form class="search" role="search" action="{search_link}" method="get">
      <label class="sr-only" for="site-search">Search anaesthesia.ng</label>
      <input id="site-search" type="search" name="q" placeholder="Search topics, past questions, syllabus" autocomplete="off" enterkeyhint="search">
      <button type="submit">Search</button>
    </form>
    <button class="nav-menu-btn" id="menu-btn" aria-expanded="false" aria-controls="site-nav" aria-label="Toggle menu">Menu</button>

    <nav class="site-nav" id="site-nav" aria-label="Primary">
      <form class="search search-in-menu" role="search" action="{search_link}" method="get">
        <label class="sr-only" for="site-search-menu">Search anaesthesia.ng</label>
        <input id="site-search-menu" type="search" name="q" placeholder="Search topics, past questions, syllabus" autocomplete="off" enterkeyhint="search">
        <button type="submit">Search</button>
      </form>
      <ul>
        <li class="nav-search"><a href="{search_link}"{mark("/search/")}>Search</a></li>
        <li><a href="{link("/resources/", path)}"{mark("/resources/")}>Resources</a></li>
        <li><a href="{link("/examinations/", path)}"{mark("/examinations/")}>Exams</a></li>
        <li><a href="{link("/research/", path)}"{mark("/research/")}>Research</a></li>
        <li><a href="{link("/opportunities/", path)}"{mark("/opportunities/")}>Opportunities</a></li>
        <li><a href="{link("/about/", path)}"{mark("/about/")}>About</a></li>
        <li class="nav-contact"><a href="{link("/contact/", path)}"{mark("/contact/")}>Contact</a></li>
      </ul>
    </nav>
  </div>
</header>
<main id="main">
{demo_html}<div class="wrap page-wrap">{body}</div>
</main>

<footer class="site-footer">
  <div class="wrap">
    <div class="footer-grid">
      <div>
        <a class="wordmark" href="{home_link}" aria-label="anaesthesia.ng home">anaesthesia<span>NG</span></a>
        <p class="footer-about">An independent academic knowledge hub for anaesthesia in Nigeria and West Africa.</p>
      </div>

      <nav class="footer-links" aria-label="Footer">
        <a href="{link("/about/", path)}">About</a>
        <a href="{link("/editorial-policy/", path)}">Editorial policy</a>
        <a href="{link("/contact/", path)}">Contact</a>
        <a href="{link("/library/", path)}">Library</a>
        <a href="{link("/study-resources/", path)}">Study resources</a>
        <a href="{link("/calculators/", path)}">Calculators</a>
        <a href="{link("/privacy/", path)}">Privacy</a>
        <a href="{link("/disclaimer/", path)}">Disclaimer</a>
        <a href="{link("/terms/", path)}">Terms</a>
        <a href="{link("/cookies/", path)}">Cookies</a>
        <a href="https://whatsapp.com/channel/0029VbEfrqxBPzjZqICMA73c" rel="noopener">WhatsApp channel</a>
      </nav>
    </div>

    <p class="footer-note">&copy; 2026 anaesthesiaNG. Independent and not affiliated with WACS or NPMCN.</p>
  </div>
</footer>
<script>
(function(){{
  var b=document.getElementById('menu-btn'),n=document.getElementById('site-nav');
  if(!b||!n)return;
  function set(o){{n.classList.toggle('open',o);b.setAttribute('aria-expanded',String(o));b.textContent=o?'Close':'Menu';}}
  b.addEventListener('click',function(){{set(!n.classList.contains('open'));}});
  n.addEventListener('click',function(e){{var t=e.target;while(t&&t!==n&&t.tagName!=='A')t=t.parentNode;if(t&&t.tagName==='A')set(false);}});
  document.addEventListener('keydown',function(e){{if(e.key==='Escape')set(false);}});
}})();
</script>
</body>
</html>
"""
    return out


def crumbs(path, title):
    parts = [p for p in path.strip("/").split("/") if p]
    nav_set = {t for t, _ in NAV}
    out = ['<nav class="breadcrumb" aria-label="Breadcrumb"><ol>',
           '<li><a href="%s">Home</a></li>' % link("/", path)]
    acc = "/"
    for p in parts[:-1]:
        acc += p + "/"
        label = esc_text(CRUMB_LABELS.get(p, p.replace("-", " ").title()))
        if acc in nav_set:
            out.append('<li><a href="%s">%s</a></li>' % (link(acc, path), label))
        else:
            out.append("<li>%s</li>" % label)
    out.append('<li aria-current="page">%s</li>' % esc_text(title))
    out.append("</ol></nav>")
    return "".join(out)


# ---------- page builders ----------

TYPE_LABEL = {"article": "Article", "clinical-note": "Note", "news": "News"}
TYPE_PARAM = {"article": "article", "clinical-note": "note", "news": "news"}


def read_minutes(item):
    text = re.sub(r"<[^>]+>", " ", item.get("body_html", ""))
    return max(1, round(len(text.split()) / 200.0))


def library_row(it, current):
    """One content row per DESIGN.md 5.5: title link, excerpt, meta line."""
    kind = it["type"]
    topic = it.get("category", "")
    topic_slug = slugify(topic) if topic else ""
    meta = '<a class="tag" href="%s">%s</a>' % (
        link("/library/?type=%s" % TYPE_PARAM[kind], current), esc_text(TYPE_LABEL[kind]))
    if topic:
        meta += ' <a href="%s">%s</a>' % (
            link("/library/?topic=%s" % topic_slug, current), esc_text(topic))
    meta += ' <span>%d min read</span> <span>Reviewed %s</span>' % (
        read_minutes(it), esc_text(it.get("reviewed", it.get("date", TODAY))))
    return ('<li class="library-row" data-type="%s"%s>'
            '<a class="library-title" href="%s">%s</a>'
            '<p class="library-excerpt">%s</p>'
            '<p class="library-meta">%s</p></li>') % (
        TYPE_PARAM[kind],
        (' data-topic="%s"' % topic_slug) if topic_slug else "",
        link(it["path"], current), esc_text(it["title"]),
        esc_text(it.get("excerpt", "")), meta)


def article_page(item, all_items, base_label):
    path = item["path"]
    cat = item.get("category", "")
    related = [a for a in all_items if a.get("category") == cat and a["path"] != path][:2]
    related_html = ""
    if related:
        related_html = ('<section class="related"><h2>Related reading</h2>'
                        '<ul class="library-list">'
                        + "".join(library_row(a, path) for a in related)
                        + "</ul></section>")
    ld = jsonld([{"@context": "https://schema.org", "@type": "Article",
                  "headline": item["title"], "datePublished": item.get("date", TODAY),
                  "author": {"@type": "Person", "name": item.get("author", "anaesthesia.ng editorial")},
                  "publisher": {"@type": "Organization", "name": SITE_NAME},
                  "mainEntityOfPage": SITE_URL + path}])
    if cat:
        tag_href = link("/library/?topic=%s" % slugify(cat), path)
    else:
        tag_href = link("/library/?type=%s" % TYPE_PARAM[item["type"]], path)
    plain = re.sub(r"<[^>]+>", " ", item["body_html"])
    mins = max(1, round(len(plain.split()) / 200.0))
    toc_items = re.findall(r'<h2 id="(sec-[^"]+)">(.*?)</h2>', item["body_html"])
    toc_html = ""
    if len(toc_items) >= 3:
        toc_html = ('<details class="toc"><summary>On this page</summary><ol>'
                    + "".join('<li><a href="#%s">%s</a></li>'
                              % (sid, re.sub(r"<[^>]+>", "", t)) for sid, t in toc_items)
                    + "</ol></details>")
    byline = ('<div class="byline"><span class="byline-item">%s</span>'
              '<span class="byline-item">Published %s</span>'
              '<span class="byline-item">Last reviewed %s</span>'
              '<span class="byline-item">%d min read</span>'
              '<a class="tag" href="%s">%s</a></div>') % (
        esc_text(item.get("author", "Editorial team")), esc_text(item.get("date", TODAY)),
        esc_text(item.get("reviewed", item.get("date", TODAY))), mins,
        tag_href, esc_text(cat or base_label))
    body = (crumbs(path, item["title"]) + '<article class="prose" data-slug="'
            + item["path"].strip("/").split("/")[-1] + '"><h1>'
            + esc_text(item["title"]) + "</h1>" + byline + toc_html + item["body_html"])
    if item["type"] in ("article", "clinical-note"):
        body += ('<p class="endmatter">Educational use only, not clinical advice. '
                 '<a href="%s">Read the full disclaimer</a>.</p>' % link("/disclaimer/", path))
    body += "</article>" + related_html
    body += ('<div class="readbar" id="readbar" aria-hidden="true"></div>'
             '<button class="to-top" id="totop" type="button" hidden>Back to top</button>'
             "<script>" + ARTICLE_JS
             + (CALC_JS if 'data-calc="' in item["body_html"] else "") + "</script>")
    return shell(path, item["title"] + " | " + SITE_NAME, item.get("excerpt", DESCRIPTION),
                 body, active="/library/", demo=item.get("demo") == "true", extra_head=ld)


# ---------- clinical calculators ----------

def calc_box(cid, title, fields, err, rows, note):
    body = "".join(
        '<div class="calc-row%s"><dt>%s</dt><dd>&mdash;</dd></div>' % (" total" if t else "", d)
        for d, t in rows)
    return ('<div class="calc" data-calc="%s"><h3>%s</h3>'
            '<div class="calc-fields">%s</div>'
            '<p class="calc-err" hidden>%s</p>'
            '<dl class="calc-out" hidden>%s</dl>'
            '<p class="calc-note">%s</p></div>') % (cid, title, fields, err, body, note)


CALCULATORS = {
    "fluid-421": {
        "title": "Paediatric maintenance fluids (4-2-1 rule)",
        "html": calc_box(
            "fluid-421", "Paediatric maintenance fluids (4-2-1 rule)",
            '<label class="calc-field">Weight <input type="number" id="c-f421-w" min="2" max="60" step="0.1" inputmode="decimal"> <span class="calc-unit">kg</span></label>',
            "Enter a weight between 2 and 60 kg.",
            [("First 10 kg at 4 mL/kg/h", ""), ("Second 10 kg at 2 mL/kg/h", ""),
             ("Each kg above 20 at 1 mL/kg/h", ""), ("Maintenance rate", "total"),
             ("24-hour maintenance volume", "")],
            "Estimates maintenance needs only; it says nothing about deficits, fever or ongoing losses, and it is not a prescription. Fluid composition follows unit policy."),
    },
    "ett-size": {
        "title": "Paediatric endotracheal tube size and depth",
        "html": calc_box(
            "ett-size", "Paediatric endotracheal tube size and depth",
            '<label class="calc-field">Age <input type="number" id="c-ett-a" min="2" max="10" step="1" inputmode="numeric"> <span class="calc-unit">years</span></label>',
            "Enter an age between 2 and 10 years.",
            [("Cuffed starting size (age / 4 + 3.5)", ""),
             ("Uncuffed starting size (Cole: age / 4 + 4)", ""),
             ("Oral depth estimate (age / 2 + 12)", ""),
             ("Cross-check: three internal diameters", "")],
            "Starting sizes, not decisions: confirm fit with a leak test and position with auscultation, end-tidal CO2 and a chest X-ray where used. Keep the adjacent half-size ready. Below age 2 the age formulas are unreliable; size by weight or length. Recent resuscitation guidance favours cuffed tubes with cuff-pressure monitoring."),
    },
    "apls-weight": {
        "title": "Estimated weight by age (APLS)",
        "html": calc_box(
            "apls-weight", "Estimated weight by age (APLS)",
            '<label class="calc-field">Age <input type="number" id="c-apls-a" min="1" max="10" step="0.5" inputmode="decimal"> <span class="calc-unit">years</span></label>',
            "Enter an age between 1 and 10 years.",
            [("Estimated weight (3 &times; age + 7)", "total")],
            "A rough weight for estimating doses and fluid volumes when a child cannot be weighed. Weigh the child as soon as possible; the formula drifts high in older children, and a length-based tape is the alternative."),
    },
    "adult-metrics": {
        "title": "Adult weight metrics (BMI, IBW, adjusted, lean)",
        "html": calc_box(
            "adult-metrics", "Adult weight metrics (BMI, IBW, adjusted, lean)",
            '<span class="calc-field calc-sex"><label><input type="radio" name="c-wm-sex" value="m"> Male</label> <label><input type="radio" name="c-wm-sex" value="f"> Female</label></span> '
            '<label class="calc-field">Weight <input type="number" id="c-wm-w" min="30" max="250" step="0.1" inputmode="decimal"> <span class="calc-unit">kg</span></label> '
            '<label class="calc-field">Height <input type="number" id="c-wm-h" min="120" max="220" step="0.1" inputmode="decimal"> <span class="calc-unit">cm</span></label>',
            "Enter a weight, a height, and pick a sex.",
            [("BMI (WHO band)", ""), ("Ideal body weight (Devine)", ""),
             ("Adjusted body weight (IBW + 0.4 &times; excess)", ""),
             ("Lean body mass (Janmahasatian)", "total")],
            "The numbers the propofol models disagree about: Marsh scales with total body weight, Schnider with lean body mass. Display only; this is not a dosing instruction."),
    },
    "logbook-pace": {
        "title": "WACS logbook pace planner",
        "html": calc_box(
            "logbook-pace", "WACS logbook pace planner",
            '<label class="calc-field">Programme <select id="c-lp-p">'
            '<option>Membership (1,000 cases)</option>'
            '<option>Diploma (curriculum breakdown)</option>'
            '<option>Diploma (faculty web page)</option>'
            '<option>Fellowship (faculty web page)</option>'
            '</select></label> '
            '<label class="calc-field">Months left <input type="number" id="c-lp-m" min="1" max="60" step="1" inputmode="numeric"></label>'
            '<div class="c-lp-cats" id="c-lp-cats"></div>',
            "Pick a programme and the months you have left.",
            [("Counted towards the targets", ""), ("Still to do", "total"), ("Pace needed", "")],
            "Targets come from the WACS Faculty of Anaesthesia curriculum (Revised August 2019) and the faculty's logbook page; where the two Diploma breakdowns differ, both are offered. A planning aid, not an official logbook: enter case counts only, no patient details, and your figures stay in this browser."),
    },
}



def calc_embed(cid):
    c = CALCULATORS.get(cid)
    if not c:
        return "<!-- unknown calculator: %s -->" % esc_text(cid)
    return c["html"]


CALC_JS = """var LP_DATA = [
  [["General Surgery",300],["Obstetrics",230],["Orthopaedics and Trauma",100],["Paediatric Surgery",60],["Urology",50],["Gynaecology",50],["Otorhinolaryngology",50],["Ophthalmology",50],["Plastics and Dental",50],["Neuroanaesthesia",20],["Cardiothoracic",20],["Intensive Care",20]],
  [["General Surgery / Urology",60],["Gynaecology",60],["Obstetrics",100],["Emergency surgery",100],["Ophthalmology",20],["ENT, Plastics / Dental",20],["Paediatric surgery (not neonates)",40]],
  [["Emergency surgery (not obstetrics)",100],["Obstetrics",100],["General surgery",50],["Gynaecology",40],["Urology",20],["Orthopaedics and trauma",20],["Ophthalmology",20],["ENT",20],["Paediatric surgery (not neonates)",20],["Dental",10]],
  [["General surgery (major and complex)",50],["Major orthopaedics",40],["Obstetric anaesthesia",30],["Gynaecology",30],["Urology",30],["General paediatrics",30],["Otorhinolaryngology",30],["Post-surgical follow-up of complex neuro and cardiothoracic cases",30],["Complex neurosurgery",20],["Complex cardiothoracic",20],["Plastics, maxillofacial and dental",20],["Neonatal anaesthesia",20],["Ophthalmology",20],["Starting and weaning mechanical ventilation",20],["Obstetric analgesia",10],["Nerve blocks",10],["Difficult airway",10],["Arterial lines",5],["Central venous lines",5],["Subspecialty of interest",70]]
];
(function () {
  function fmt(x) {
    var v = Math.round(x * 10) / 10;
    return (v % 1 === 0) ? v.toFixed(0) : v.toFixed(1);
  }
  function init() {
    var CALC = {
      'fluid-421': function (c) {
        var w = parseFloat(document.getElementById('c-f421-w').value);
        if (!(w >= 2 && w <= 60)) return null;
        var a = 4 * Math.min(w, 10);
        var b = 2 * Math.max(0, Math.min(w - 10, 10));
        var d = Math.max(0, w - 20);
        var rate = a + b + d;
        return [fmt(a) + ' mL/h', fmt(b) + ' mL/h', fmt(d) + ' mL/h',
                fmt(rate) + ' mL/h', fmt(rate * 24) + ' mL'];
      },
      'ett-size': function (c) {
        var a = parseFloat(document.getElementById('c-ett-a').value);
        if (!(a >= 2 && a <= 10)) return null;
        var half = function (x) { return (Math.round(x * 2) / 2).toFixed(1); };
        var unc = parseFloat(half(a / 4 + 4));
        var cuf = parseFloat(half(a / 4 + 3.5));
        return [half(a / 4 + 3.5) + ' mm', half(a / 4 + 4) + ' mm',
                (a / 2 + 12).toFixed(1) + ' cm at the lips',
                (3 * unc).toFixed(1) + ' to ' + (3 * cuf).toFixed(1) + ' cm'];
      },
      'apls-weight': function (c) {
        var a = parseFloat(document.getElementById('c-apls-a').value);
        if (!(a >= 1 && a <= 10)) return null;
        return [fmt(3 * a + 7) + ' kg'];
      },
      'adult-metrics': function (c) {
        var w = parseFloat(document.getElementById('c-wm-w').value);
        var h = parseFloat(document.getElementById('c-wm-h').value);
        var sel = c.querySelector('input[name="c-wm-sex"]:checked');
        var sex = sel ? sel.value : '';
        if (!(w >= 30 && w <= 250) || !(h >= 120 && h <= 220) || !sex) return null;
        var bmi = w / Math.pow(h / 100, 2);
        var band = bmi < 18.5 ? 'underweight' : (bmi < 25 ? 'healthy range' : (bmi < 30 ? 'overweight' : 'obese range'));
        var over = Math.max(0, h / 2.54 - 60);
        var ibw = (sex === 'f') ? 45.5 + 2.3 * over : 50 + 2.3 * over;
        var adj = ibw + 0.4 * (w - ibw);
        var lbm = (sex === 'f') ? 9270 * w / (8780 + 244 * bmi) : 9270 * w / (6680 + 216 * bmi);
        return [bmi.toFixed(1) + ' (' + band + ')', fmt(ibw) + ' kg',
                fmt(adj) + ' kg', fmt(lbm) + ' kg'];
      },
      'logbook-pace': function (c) {
        var sel = document.getElementById('c-lp-p');
        var m = parseInt(document.getElementById('c-lp-m').value, 10);
        if (!sel || !(m >= 1 && m <= 60)) return null;
        var data = LP_DATA[sel.selectedIndex];
        var st = lpRead();
        var done = 0, left = 0;
        for (var k = 0; k < data.length; k++) {
          var v = (st[sel.selectedIndex] || [])[k] || 0;
          done += Math.min(v, data[k][1]);
          left += Math.max(0, data[k][1] - v);
        }
        return [lpInt(done) + ' cases', lpInt(left) + ' cases',
                lpInt(Math.ceil(left / m)) + ' a month'];
      },
    };
    function lpInt(x) { return Math.round(x).toLocaleString('en'); }
    function lpRead() { try { return JSON.parse(localStorage.getItem('an-ng-lp-v1')) || {}; } catch (e) { return {}; } }
    function run(c) {
      var fn = CALC[c.getAttribute('data-calc')];
      if (!fn) return;
      var out = c.querySelector('.calc-out');
      var err = c.querySelector('.calc-err');
      var rows = fn(c);
      if (!rows) { if (out) out.hidden = true; if (err) err.hidden = false; return; }
      if (err) err.hidden = true;
      if (out) {
        var dds = out.querySelectorAll('dd');
        for (var i = 0; i < dds.length; i++) dds[i].textContent = rows[i] !== undefined ? rows[i] : '';
        out.hidden = false;
      }
    }
    document.querySelectorAll('.calc').forEach(function (c) {
      c.addEventListener('input', function () { run(c); });
      c.addEventListener('change', function () { run(c); });
    });
  }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();

(function () {
  function init() {
    var box = document.querySelector('.calc[data-calc="logbook-pace"]');
    if (!box || !window.LP_DATA) return;
    var sel = document.getElementById('c-lp-p');
    var cats = document.getElementById('c-lp-cats');
    if (!sel || !cats) return;
    var KEY = 'an-ng-lp-v1';
    function state() { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) { return {}; } }
    function save(s) { try { localStorage.setItem(KEY, JSON.stringify(s)); } catch (e) {} }
    function draw() {
      var i = sel.selectedIndex, data = LP_DATA[i], s = state();
      if (!s[i]) s[i] = [];
      cats.innerHTML = '';
      data.forEach(function (d, k) {
        var l = document.createElement('label');
        l.className = 'calc-field';
        l.appendChild(document.createTextNode(d[0] + ' (of ' + d[1] + ') '));
        var inp = document.createElement('input');
        inp.type = 'number'; inp.min = '0'; inp.max = String(d[1]); inp.step = '1';
        inp.inputMode = 'numeric'; inp.placeholder = '0';
        inp.value = s[i][k] || '';
        inp.addEventListener('input', function () {
          var st = state(); if (!st[i]) st[i] = [];
          st[i][k] = Math.max(0, parseInt(inp.value, 10) || 0);
          save(st);
        });
        l.appendChild(inp);
        cats.appendChild(l);
      });
    }
    sel.addEventListener('change', draw);
    draw();
  }
  if (document.readyState === 'loading') { document.addEventListener('DOMContentLoaded', init); } else { init(); }
})();"""


def calculators_page():
    path = "/calculators/"
    intro = ('<p>Quick clinical numbers for study and teaching, worked out in your browser: '
             'no input leaves the page. Every formula below is a published, widely taught '
             'estimate with real limits; read the note under each one. Nothing here is a '
             'dosing instruction.</p>')
    body = (crumbs(path, "Clinical calculators")
            + '<article class="prose"><h1>Clinical calculators</h1>' + intro)
    for cid in ["fluid-421", "ett-size", "apls-weight", "adult-metrics", "logbook-pace"]:
        body += CALCULATORS[cid]["html"]
    body += ('<h2 id="sec-how-these-are-built">How these are built</h2>'
             '<p>Each calculator is a short offline script inside this page. The formulas are '
             'the standard taught ones: the Holliday-Segar 4-2-1 rule for maintenance fluids; '
             'cuffed tube size (age &divide; 4 + 3.5) and uncuffed size (age &divide; 4 + 4) with '
             'oral depth estimated as age &divide; 2 + 12 cm, cross-checked against three '
             'internal diameters; the APLS weight estimate (3 &times; age + 7); Devine ideal body '
             'weight and the Janmahasatian lean-body-mass equations used in modern propofol '
             'models.</p>'
             '<p>The logbook pace planner takes its targets from the WACS Faculty of '
             'Anaesthesia curriculum (Revised August 2019) and the faculty logbook page; '
             'where the two published Diploma breakdowns differ, both are offered, and the '
             'programme choice decides which set you plan against.</p>'
             '<p>The depth estimates deserve respect: published comparisons show age-based '
             'depth formulas are approximations that sometimes misplace the tube tip, so treat '
             'every number here as a starting point to confirm at the airway, never a target to '
             'trust blindly.</p>'
             '<h2 id="sec-sources">Sources</h2>'
             '<ul>'
             '<li><a href="https://pmc.ncbi.nlm.nih.gov/articles/PMC10423483/">Recommendations for endotracheal tube insertion depths in children</a> (open-access review of depth formula accuracy)</li>'
             '<li>Holliday MA, Segar WE. The maintenance need for water in parenteral fluid therapy. <em>Pediatrics</em> 1957 (the 4-2-1 basis).</li>'
             '<li>Khine HH et al. <em>Anesthesiology</em> 1997, and Duracher C et al. <em>Paediatr Anaesth</em> 2006 (cuffed and uncuffed size formulas).</li>'
             '<li>Janmahasatian S et al. Quantification of lean body weight. <em>Clin Pharmacokinet</em> 2005; Devine BJ (1974) for ideal body weight.</li>'
             '<li>Advanced Paediatric Life Support (APLS), current edition, weight formula.</li>'
             '<li>WACS Faculty of Anaesthesia, Curriculum for Postgraduate Training in Anaesthesia, Revised August 2019, and the faculty logbook page (logbook targets).</li>'
             '</ul>')
    body += ('<p class="endmatter">Educational use only, not clinical advice. '
             '<a href="%s">Read the full disclaimer</a>.</p>' % link("/disclaimer/", path))
    body += '<script>' + CALC_JS + '</script></article>'
    return shell(path, "Clinical calculators | " + SITE_NAME,
                 "Free clinical calculators for anaesthesia trainees: 4-2-1 maintenance fluids, paediatric endotracheal tube size and depth, APLS weight, adult weight metrics, and a WACS logbook pace planner. Runs offline in your browser.",
                 body)


def stub_page(new_url):
    """Meta-refresh stub for a retired URL; GitHub Pages has no server redirects."""
    e = esc(new_url)
    return ('<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
            "<title>Page moved | %s</title>\n"
            '<link rel="canonical" href="%s">\n'
            '<meta http-equiv="refresh" content="0; url=%s">\n'
            "</head>\n<body>\n"
            '<p>This page has moved. <a href="%s">Continue</a>.</p>\n'
            "</body>\n</html>\n") % (SITE_NAME, e, e, e)



ARTICLE_JS = """
(function () {
  var bar = document.getElementById('readbar');
  var top = document.getElementById('totop');
  var art = document.querySelector('article.prose');
  var toc = document.querySelector('details.toc');
  if (toc && window.matchMedia('(min-width: 1200px)').matches) {
    toc.open = true;
    toc.classList.add('toc-fixed');
  }
  function update() {
    if (!art || !bar) return;
    var r = art.getBoundingClientRect();
    var total = r.height - window.innerHeight;
    var done = total > 0 ? Math.min(1, Math.max(0, -r.top / total)) : 1;
    bar.style.transform = 'scaleX(' + done + ')';
    if (top) top.hidden = window.scrollY < 600;
  }
  window.addEventListener('scroll', update, { passive: true });
  window.addEventListener('resize', update);
  if (top) top.addEventListener('click', function () {
    window.scrollTo({ top: 0, behavior: 'smooth' });
  });
  update();
})();

(function () {
  document.querySelectorAll('.quiz').forEach(function (q) {
    var answer = (q.getAttribute('data-answer') || '').trim().toUpperCase();
    var fb = q.querySelector('.quiz-feedback');
    var verdict = q.querySelector('.quiz-verdict');
    if (!answer || !fb) return;
    q.querySelectorAll('.quiz-opt').forEach(function (btn) {
      btn.addEventListener('click', function () {
        if (q.classList.contains('answered')) return;
        q.classList.add('answered');
        var key = (btn.getAttribute('data-key') || '').toUpperCase();
        var ok = key === answer;
        btn.classList.add(ok ? 'correct' : 'wrong');
        if (!ok) {
          var right = q.querySelector('.quiz-opt[data-key="' + answer + '"]');
          if (right) right.classList.add('correct');
        }
        if (verdict) verdict.textContent = ok ? 'Correct.' : 'Not quite. The answer is ' + answer + '.';
        fb.hidden = false;
      });
    });
  });
})();
"""

LIBRARY_JS = """
(function () {
  var input = document.getElementById('lib-q');
  var typeSel = document.getElementById('lib-type');
  var topicSel = document.getElementById('lib-topic');
  var list = document.getElementById('library-list');
  var empty = document.getElementById('library-empty');
  if (!list) { return; }
  var rows = Array.prototype.slice.call(list.querySelectorAll('.library-row'));

  function apply() {
    var q = (input.value || '').trim().toLowerCase();
    var t = typeSel.value;
    var topic = topicSel.value;
    var shown = 0;
    rows.forEach(function (li) {
      var ok = true;
      if (ok && t && li.getAttribute('data-type') !== t) { ok = false; }
      if (ok && topic && li.getAttribute('data-topic') !== topic) { ok = false; }
      if (ok && q && li.textContent.toLowerCase().indexOf(q) === -1) { ok = false; }
      li.hidden = !ok;
      if (ok) { shown++; }
    });
    empty.hidden = shown !== 0;
    if (window.Analytics && (q || t || topic)) {
      window.Analytics.track('library_filter', { results: shown, type: t || 'all', topic: topic || 'all' });
    }
  }

  function clear() {
    input.value = '';
    typeSel.value = '';
    topicSel.value = '';
    if (window.history && history.replaceState) {
      history.replaceState(null, '', location.pathname);
    }
    apply();
  }

  Array.prototype.forEach.call(document.querySelectorAll('.lib-clear'), function (b) {
    b.addEventListener('click', clear);
  });
  input.addEventListener('input', apply);
  typeSel.addEventListener('change', apply);
  topicSel.addEventListener('change', apply);

  var params = new URLSearchParams(location.search);
  var pq = params.get('q') || '';
  var pt = params.get('type') || '';
  var ptopic = params.get('topic') || '';
  if (pq) { input.value = pq; }
  if (pt) { typeSel.value = pt; }
  if (ptopic) { topicSel.value = ptopic; }
  if (pq || pt || ptopic) { apply(); }
})();
"""


def library_page(articles, notes, news):
    """Unified /library/ index per DESIGN.md: server-rendered rows, client-side filters."""
    path = "/library/"
    items = articles + notes + news
    rows = "".join(library_row(it, path) for it in items)
    type_opts = [("article", "Articles", len(articles)), ("note", "Notes", len(notes)),
                 ("deck", "Decks", 0), ("book", "Book", 0), ("news", "News", len(news))]
    type_html = "".join('<option value="%s">%s (%d)</option>' % (v, l, c) for v, l, c in type_opts)
    topic_html = "".join('<option value="%s">%s</option>' % (slugify(c), esc_text(c)) for c in CATEGORIES)
    body = (crumbs(path, "Library")
            + '<section class="section"><h1>Library</h1>'
            + '<p>Every article, clinical note and update on this site, in one place. '
            'Filter by type or topic, or search the titles and summaries.</p>'
            + '<div class="library-filters">'
            + '<input id="lib-q" type="search" placeholder="Search the library" aria-label="Search the library">'
            + '<label>Type<select id="lib-type"><option value="">All types</option>'
            + type_html + '</select></label>'
            + '<label>Topic<select id="lib-topic"><option value="">All topics</option>'
            + topic_html + '</select></label>'
            + '<button id="lib-clear" type="button" class="lib-clear">Clear filters</button>'
            + '</div>'
            + '<ul id="library-list" class="library-list">' + rows + '</ul>'
            + '<div id="library-empty" class="library-empty" hidden>'
            + '<p>No items match. <button type="button" class="lib-clear">Clear filters.</button></p>'
            + '</div></section>'
            + '<script>' + LIBRARY_JS + '</script>')
    return shell(path, "Library | " + SITE_NAME,
                 "Every article, clinical note and update on anaesthesia.ng in one searchable, filterable place.",
                 body, active="/library/")


def home_html(articles, notes, news):
    path = "/"
    featured = articles[:3]
    cards = [
        ("/resources/", "Academic Resources", "A directory of learning materials across twelve anaesthesia categories."),
        ("/examinations/", "Examinations", "Structured starting points for WACS, NPMCN and Diploma preparation."),
        ("/research/", "Research", "Methodology, writing skills, grants and opportunities for African researchers."),
        ("/library/?type=news", "Latest Updates", "Academic and professional updates, announced as they are verified."),
    ]
    cards_html = "".join(
        '<a class="card entry-card" href="%s"><h3>%s</h3><p>%s</p></a>' % (link(t, path), esc_text(h), esc_text(p))
        for t, h, p in cards)
    feat_html = "".join(
        '<a class="card post-card" href="%s"><span class="tag">%s</span><h3>%s</h3>'
        '<p class="post-meta">%s</p><p>%s</p></a>' % (
            link(a["path"], path), esc_text(a.get("category", "")), esc_text(a["title"]),
            esc_text(a.get("date", "")), esc_text(a.get("excerpt", ""))) for a in featured)
    exam_links = "".join('<li><a href="%s">%s</a></li>' % (link(t, path), l)
                         for t, l in [("/examinations/wacs/", "WACS Anaesthesia"),
                                      ("/examinations/npmcn/", "NPMCN Anaesthesia"),
                                      ("/examinations/diploma/", "Diploma in Anaesthesia")])
    body = """
<section class="hero">
  <div class="wrap">
    <h1>""" + esc_text(TAGLINE) + """</h1>
    <p class="hero-sub">""" + esc_text(DESCRIPTION) + """</p>
    <form class="search-form" action="./search/" method="get" role="search">
      <label class="visually-hidden" for="home-q">Search the site</label>
      <input type="search" id="home-q" name="q" placeholder="Search articles, topics and resources" autocomplete="off">
      <button type="submit">Search</button>
    </form>
  </div>
</section>
<section class="section"><div class="wrap">
  <h2>Start here</h2>
  <div class="card-grid">""" + cards_html + """</div>
</div></section>
<section class="section section-alt"><div class="wrap">
  <h2>Featured articles</h2>
  <div class="card-grid">""" + feat_html + """</div>
  <p class="more-link"><a href="./library/">Browse the library</a></p>
</div></section>
<section class="section"><div class="wrap split">
  <div>
    <h2>Examination preparation</h2>
    <p>Orientation pages for the three routes most Nigerian anaesthesia trainees take, each with a study-planning framework and pointers to official sources.</p>
    <ul class="plain-list">""" + exam_links + """</ul>
  </div>
  <div>
    <h2>Research and opportunities</h2>
    <p>Skills pages for methodology, biostatistics and scientific writing, plus a curated view of grants, fellowships and calls for papers relevant to anaesthesia in Africa.</p>
    <p><a class="button" href="./research/methodology/">Research skills</a></p>
  </div>
</div></section>
<section class="section section-alt"><div class="wrap">
  <h2>About this site</h2>
  <p>anaesthesia.ng is an independent academic resource for anaesthesia trainees, practitioners and educators in Nigeria and across Africa. Clinical material is reviewed by a qualified human before publication, and demonstration entries are clearly labelled.</p>
  <p><a class="button" href="./about/">About and editorial policy</a></p>
</div></section>
"""
    return shell(path, SITE_NAME + " | " + TAGLINE, DESCRIPTION, body, active="/")


def search_page(idx_rel, prefix):
    js = SEARCH_JS.replace("__IDX__", idx_rel).replace("__PREFIX__", prefix)
    noscript = ('<noscript><p>Search needs JavaScript. You can also browse the '
                '<a href="%s">library index</a>.</p></noscript>' % link("/library/", "/search/"))
    return ('<section class="section"><div class="wrap search-wrap">'
            '<h1>Search</h1>'
            '<form class="search-form" action="./" method="get" role="search">'
            '<label class="visually-hidden" for="q">Search the site</label>'
            '<input type="search" id="q" name="q" placeholder="Search articles, notes and pages" autocomplete="off">'
            '<button type="submit">Search</button></form>'
            '<div id="results" aria-live="polite"></div>' + noscript + "</div></section>"
            '<script>' + js + "</script>")


SEARCH_JS = """
(function () {
  var input = document.getElementById('q');
  var box = document.getElementById('results');
  var esc = function (s) { var d = document.createElement('span'); d.textContent = s || ''; return d.innerHTML; };
  fetch('__IDX__').then(function (r) { return r.json(); }).then(function (items) {
    var params = new URLSearchParams(location.search);
    var q = (params.get('q') || '').trim();
    if (q) { input.value = q; }
    var ql = q.toLowerCase();
    var hits = items.filter(function (it) {
      if (!ql) { return true; }
      return ((it.title + ' ' + it.category + ' ' + it.excerpt).toLowerCase().indexOf(ql) !== -1);
    });
    if (q && window.Analytics) {
      window.Analytics.track('site_search', { query: q, results_count: hits.length });
    }
    if (hits.length) {
      box.innerHTML = '<ul class="post-list">' + hits.map(function (it) {
        return '<li class="post-row"><a href="__PREFIX__' + it.url + '">' + esc(it.title) + '</a>' +
          '<span class="post-meta">' + esc(it.category) + '</span><p>' + esc(it.excerpt) + '</p></li>';
      }).join('') + '</ul>';
    } else {
      box.innerHTML = '<p>No results' + (q ? ' for &ldquo;' + esc(q) + '&rdquo;' : '') +
        '. Try a shorter word.</p>';
    }
  });
})();
"""


# ---------- opportunity board (OpportunityBoard v0) ----------

def load_opportunities():
    """Read data/opportunities.json. Dev fixtures are included only when the
    OPPORTUNITY_BOARD_DEV env var is set, so production builds never show them.
    Listings whose deadline has passed are hidden (build-time expiry)."""
    try:
        with open(OPPORTUNITIES_JSON, encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        data = {"listings": [], "fixtures": []}
    listings = list(data.get("listings", []))
    if os.environ.get("OPPORTUNITY_BOARD_DEV") == "1":
        listings += list(data.get("fixtures", []))
    live = []
    today = date.today()
    for o in listings:
        deadline = o.get("deadline", "")
        try:
            if deadline and date.fromisoformat(deadline) < today:
                continue
        except ValueError:
            pass  # malformed date: keep, do not silently drop data
        live.append(o)
    return live


def opp_employment_type(t):
    t = (t or "").lower()
    if t == "permanent":
        return "FULL_TIME"
    if t == "locum":
        return "CONTRACTOR"
    return "FELLOWSHIP"


def trust_note_html(path):
    return '<p class="opp-trust">' + esc_text(OPP_TRUST_NOTE) + "</p>"


def opp_apply_html(o, path):
    am = (o.get("apply_method") or "").strip()
    if not am:
        return ""
    if "@" in am and "://" not in am:
        href, label = "mailto:" + esc(am), esc_text(am)
    else:
        href, label = esc(am), esc_text(am)
    return ('<p class="opp-apply"><a class="button" data-apply href="%s" rel="noopener">Apply to the hospital</a>'
            '<span class="post-meta">&nbsp;%s</span></p>' % (href, label))


def opp_card(o, path):
    href = link("/opportunities/%s/" % o["slug"], path)
    desc = (o.get("description") or "").strip()
    excerpt = desc[:160] + ("…" if len(desc) > 160 else "")
    badge = '<span class="opp-badge">Verified</span> ' if o.get("verified") else ""
    meta = " &middot; ".join(x for x in [
        esc_text(o.get("hospital", "")),
        esc_text("%s, %s" % (o.get("city", ""), o.get("state", "")) if o.get("city") else o.get("state", "")),
        esc_text(o.get("type", "")),
        esc_text(o.get("specialty", "")),
    ] if x)
    return ('<li class="card opp-card" data-state="%s" data-type="%s" data-specialty="%s">'
            '%s<a href="%s"><h3>%s</h3></a>'
            '<p class="post-meta">%s</p><p>%s</p>'
            '<p class="post-meta">Apply by %s</p></li>') % (
        esc(o.get("state", "")), esc(o.get("type", "")), esc(o.get("specialty", "")),
        badge, href, esc_text(o.get("title", "")), meta, esc_text(excerpt),
        esc_text(o.get("deadline", "")))


BOARD_JS = """
(function () {
  var cards = Array.prototype.slice.call(document.querySelectorAll('.opp-card'));
  var empty = document.getElementById('opp-empty');
  var A = window.Analytics;
  if (A) { A.track('opportunities_viewed', { listings_count: cards.length }); }
  var sel = {};
  ['state', 'type', 'specialty'].forEach(function (k) {
    sel[k] = document.getElementById('opp-filter-' + k);
    if (!sel[k]) { return; }
    sel[k].addEventListener('change', function () {
      if (A) { A.track('filter_used', { filter: k, value: this.value }); }
      apply();
    });
  });
  document.addEventListener('click', function (e) {
    var el = e.target && e.target.closest ? e.target.closest('[data-cta]') : null;
    if (el && A) { A.track('post_vacancy_cta_clicked', { location: el.getAttribute('data-cta') }); }
  });
  function apply() {
    var visible = 0, any = false;
    cards.forEach(function (c) {
      any = true;
      var show = true;
      for (var k in sel) {
        if (sel[k] && sel[k].value && c.getAttribute('data-' + k) !== sel[k].value) { show = false; }
      }
      c.style.display = show ? '' : 'none';
      if (show) { visible++; }
    });
    if (empty) { empty.hidden = visible > 0; }
  }
  apply();
})();
"""


def opportunities_board(path, listings):
    states = sorted({o.get("state", "") for o in listings if o.get("state")})
    specialties = sorted({o.get("specialty", "") for o in listings if o.get("specialty")})

    def options(values):
        return "".join('<option value="%s">%s</option>' % (esc(v), esc_text(v)) for v in values)

    filters = ""
    if listings:
        filters = ('<div class="opp-filters" role="group" aria-label="Filter vacancies">'
                   '<label>State <select id="opp-filter-state"><option value="">All states</option>%s</select></label>'
                   '<label>Type <select id="opp-filter-type"><option value="">All types</option>%s</select></label>'
                   '<label>Specialty <select id="opp-filter-specialty"><option value="">All specialties</option>%s</select></label>'
                   '</div>') % (options(states), options(OPP_TYPES), options(specialties))
    cards = "".join(opp_card(o, path) for o in listings)
    empty_state = ('<div id="opp-empty" class="opp-empty"%s>'
                   '<p>No open roles yet. Hospitals: post a vacancy.</p>'
                   '<p><a class="button" data-cta="opportunities_empty_state" href="%s">Post a vacancy</a></p>'
                   '</div>') % (" hidden" if listings else "", link(OPP_FORM_PATH, path))
    body = (crumbs(path, "Opportunities")
            + '<article class="prose"><h1>Opportunities</h1>'
            + '<p>Vacancies in anaesthesia and perioperative medicine in Nigeria, listed by hospitals: '
              'permanent, locum and training/fellowship positions. Apply directly to the hospital for every role.</p>'
            + trust_note_html(path)
            + '<p><a class="button" data-cta="opportunities_board" href="%s">Hospitals: post a vacancy</a></p>'
              '</article>' % link(OPP_FORM_PATH, path)
            + filters
            + ('<ul class="card-grid opp-grid">' + cards + "</ul>" if cards else '<ul class="card-grid opp-grid"></ul>')
            + empty_state
            + '<script>' + BOARD_JS + "</script>")
    return shell(path, "Opportunities | " + SITE_NAME,
                 "Anaesthesia and perioperative vacancies in Nigeria: permanent, locum and training/fellowship positions listed by hospitals.",
                 body, active="/opportunities/")


def opportunity_page(o):
    path = OPP_BOARD_PATH + o["slug"] + "/"
    title = o.get("title", "Vacancy")
    hospital = o.get("hospital", "")
    ld = jsonld([{
        "@context": "https://schema.org",
        "@type": "JobPosting",
        "title": title,
        "description": o.get("description", ""),
        "datePosted": o.get("posted_date", TODAY),
        "validThrough": o.get("deadline", ""),
        "hiringOrganization": {"@type": "Organization", "name": hospital},
        "jobLocation": {"@type": "Place", "address": {
            "@type": "PostalAddress",
            "addressLocality": o.get("city", ""),
            "addressRegion": o.get("state", ""),
            "addressCountry": "NG"}},
        "employmentType": opp_employment_type(o.get("type")),
    }])
    badge = '<span class="opp-badge">Verified</span>' if o.get("verified") else ""
    rows = []
    if hospital: rows.append(("Hospital", hospital))
    if o.get("state"): rows.append(("Location", ("%s, %s" % (o.get("city"), o.get("state"))).strip(", ")))
    if o.get("type"): rows.append(("Type", o.get("type")))
    if o.get("specialty"): rows.append(("Specialty", o.get("specialty")))
    if o.get("contract_length"): rows.append(("Contract length", o.get("contract_length")))
    if o.get("remuneration"): rows.append(("Remuneration", o.get("remuneration")))
    if o.get("posted_date"): rows.append(("Posted", o.get("posted_date")))
    if o.get("deadline"): rows.append(("Apply by", o.get("deadline")))
    meta_rows = "".join("<li><strong>%s:</strong> %s</li>" % (esc_text(k), esc_text(v)) for k, v in rows)
    body_parts = [p and "<p>" + esc_text(p.strip()) + "</p>" for p in (o.get("description") or "").split("\n\n")]
    desc_html = "".join(x for x in body_parts if x)
    body = (crumbs(path, title)
            + '<article class="prose"><h1>' + esc_text(title) + "</h1>"
            + ('<p>' + badge + "</p>" if badge else "")
            + '<ul class="plain-list opp-meta">' + meta_rows + "</ul>"
            + desc_html
            + opp_apply_html(o, path)
            + "</article>"
            + trust_note_html(path)
            + '<script>(function(){var A=window.Analytics,s=%s;'
              'if(A){A.track("opportunity_viewed",{slug:s});}'
              'document.addEventListener("click",function(e){'
              'var t=e.target&&e.target.closest?e.target.closest("[data-apply]"):null;'
              'if(t&&A){A.track("opportunity_apply_clicked",{slug:s});}});})();'
              '</script>' % json.dumps(o["slug"]))
    return shell(path, title + " | " + SITE_NAME,
                 "Vacancy: %s at %s. Apply directly to the hospital." % (title, hospital),
                 body, active="/opportunities/", extra_head=ld)


VACANCY_FORM_JS = """
(function () {
  var form = document.getElementById('vacancy-form');
  if (!form) { return; }
  var A = window.Analytics;
  var t0 = Date.now();
  var started = false;
  var MIN_MS = 5000; /* minimum time on page before submission is accepted */
  var params = new URLSearchParams(location.search);
  function set(name) {
    var el = form.querySelector('[name="' + name + '"]');
    var v = name === 'referrer' ? (document.referrer || '') : (params.get(name) || '');
    if (el) { el.value = v; }
  }
  ['referrer', 'utm_source', 'utm_medium', 'utm_campaign'].forEach(set);
  form.addEventListener('focusin', function () {
    if (!started && A) { started = true; A.track('vacancy_form_started'); }
  });
  function showErr(m) {
    var el = document.getElementById('vacancy-error');
    if (el) { el.textContent = m; el.hidden = false; }
    var b = form.querySelector('button[type="submit"]');
    if (b) { b.disabled = false; b.textContent = 'Submit for review'; }
  }
  form.addEventListener('submit', function (e) {
    e.preventDefault();
    if (Date.now() - t0 < MIN_MS) { showErr('Please take a moment to complete the form before submitting.'); return; }
    if (!form.checkValidity()) { form.reportValidity(); return; }
    if (form.querySelector('[name="botcheck"]').value) { window.location.assign('__THANKS__'); return; }
    var b = form.querySelector('button[type="submit"]');
    b.disabled = true; b.textContent = 'Sending...';
    var data = {};
    new FormData(form).forEach(function (v, k) { data[k] = v; });
    data.access_key = '__KEY__';
    data.subject = 'New vacancy submission (anaesthesia.ng)';
    data.from_name = 'anaesthesia.ng vacancy board';
    fetch('__ENDPOINT__', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
      body: JSON.stringify(data)
    }).then(function (r) { return r.json(); }).then(function (res) {
      if (res.success) { window.location.assign('__THANKS__'); }
      else { showErr(res.message || 'Submission failed. Please try again.'); }
    }).catch(function () { showErr('Network error. Please try again.'); });
  });
})();
"""


def post_vacancy_page(path):
    states = "".join('<option value="%s">%s</option>' % (esc(s), esc_text(s)) for s in OPP_NIGERIAN_STATES)
    types = "".join('<option value="%s">%s</option>' % (esc(t), esc_text(t)) for t in OPP_TYPES)
    js = (VACANCY_FORM_JS.replace("__KEY__", W3F_ACCESS_KEY)
          .replace("__ENDPOINT__", W3F_ENDPOINT)
          .replace("__THANKS__", link(OPP_THANKS_PATH, path)))
    body = (crumbs(path, "Post a vacancy")
            + '<article class="prose"><h1>Post a vacancy</h1>'
            + '<p>Hospitals and employers: use this form to submit an anaesthesia or perioperative vacancy. '
              'Submissions are reviewed before anything is published; nothing auto-publishes. '
              'Approved listings appear on the <a href="%s">Opportunities board</a>.</p>' % link(OPP_BOARD_PATH, path)
            + trust_note_html(path)
            + "</article>"
            + '<form id="vacancy-form" class="vacancy-form" novalidate action="' + W3F_ENDPOINT + '" method="POST">'
            + '<div class="form-grid">'
            + '<label>Hospital name<input type="text" name="hospital_name" required></label>'
            + '<label>State<select name="state" required><option value="">Select a state</option>' + states + '</select></label>'
            + '<label>Contact name<input type="text" name="contact_name" required></label>'
            + '<label>Work email<input type="email" name="work_email" required></label>'
            + '<label>Role title<input type="text" name="role_title" required></label>'
            + '<label>Type<select name="type" required><option value="">Select a type</option>' + types + '</select></label>'
            + '<label>Contract length (optional)<input type="text" name="contract_length"></label>'
            + '<label>How to apply (email address or URL)<input type="text" name="how_to_apply" required></label>'
            + '<label>Application deadline<input type="date" name="deadline" required></label>'
            + '</div>'
            + '<label>Role description<textarea name="description" rows="8" required></textarea></label>'
            + '<label class="consent"><input type="checkbox" name="consent" required>'
            + '<span>I confirm I am authorised to post this vacancy on behalf of the hospital, and I have read the <a href="%s">privacy policy</a>.</span></label>' % link("/privacy/", path)
            + '<p class="hp-wrap"><label>Leave this field empty<input class="hp-field" type="text" name="botcheck" tabindex="-1" autocomplete="off"></label></p>'
            + '<input type="hidden" name="referrer" value="">'
            + '<input type="hidden" name="utm_source" value="">'
            + '<input type="hidden" name="utm_medium" value="">'
            + '<input type="hidden" name="utm_campaign" value="">'
            + '<p id="vacancy-error" class="form-error" hidden></p>'
            + '<button type="submit">Submit for review</button>'
            + "</form>"
            + '<script>' + js + "</script>")
    return shell(path, "Post a vacancy | " + SITE_NAME,
                 "Hospitals: submit an anaesthesia or perioperative vacancy to the anaesthesia.ng opportunities board. Submissions are reviewed before publishing.",
                 body, active="/opportunities/")


def post_vacancy_thanks_page(path):
    body = (crumbs(path, "Thank you")
            + '<section class="section"><div class="wrap prose">'
            + '<h1>Thank you</h1>'
            + '<p>Your vacancy submission has been received. Every submission is reviewed before it is published; '
              'nothing auto-publishes. If the listing is approved, it will appear on the '
              '<a href="%s">Opportunities board</a> with a link back to your apply method.</p>' % link(OPP_BOARD_PATH, path)
            + trust_note_html(path)
            + "</div></section>"
            + '<script>if(window.Analytics){window.Analytics.track("vacancy_submitted");}</script>')
    return shell(path, "Thank you | " + SITE_NAME, "Vacancy submission received for review.", body, active="/opportunities/")


def styleguide_html():
    path = "/styleguide/"
    tokens_link = link("/assets/tokens.css", path)
    base_link = link("/assets/base.css", path)
    favicon = link("/assets/favicon.svg", path)

    neutrals = [
        ("--n-0", "#FFFFFF", "Page background, light contrast"),
        ("--n-50", "#F7F8F8", "Alternate section band, subtle background"),
        ("--n-100", "#EEF0F1", "Badge backgrounds, skeleton loaders"),
        ("--n-200", "#DDE1E3", "Dividers, card borders"),
        ("--n-300", "#C3C9CD", "Input borders"),
        ("--n-400", "#9AA3A9", "Decorative elements (25px+ only)"),
        ("--n-500", "#67727A", "Meta text, captions"),
        ("--n-600", "#4F5A62", "Secondary text"),
        ("--n-700", "#353E45", "Neutral badge text"),
        ("--n-800", "#1F262B", "Body text"),
        ("--n-900", "#11161A", "Headings, strong text"),
    ]

    brand = [
        ("--brand-50", "#E8F4F3", "Tinted callout and selected backgrounds"),
        ("--brand-100", "#CFE8E6", "Brand tint light"),
        ("--brand-300", "#7FBFBA", "Feature card hover border"),
        ("--brand-500", "#1F8A85", "Decoration (25px+ only)"),
        ("--brand-700", "#0B5D5B", "Action, links, active nav, focus"),
        ("--brand-800", "#084745", "Action hover"),
        ("--brand-900", "#05302F", "Footer background, action pressed"),
    ]

    accent = [
        ("--accent-50", "#FEF3E2", "New badges, exam tips background"),
        ("--accent-700", "#B45309", "New badges, exam tips text/border"),
    ]

    status = [
        ("--success", "#1B7F3B", "Correct answer, success text"),
        ("--success-bg", "#EAF6EE", "Success background"),
        ("--error", "#B42318", "Incorrect answer, error text"),
        ("--error-bg", "#FDECEA", "Error background"),
    ]

    semantic = [
        ("--bg", "var(--n-0)", "Page background"),
        ("--bg-subtle", "var(--n-50)", "Alternate section band, table header"),
        ("--text-strong", "var(--n-900)", "Headings"),
        ("--text", "var(--n-800)", "Body text"),
        ("--text-secondary", "var(--n-600)", "Secondary text"),
        ("--text-muted", "var(--n-500)", "Meta text"),
        ("--border", "var(--n-200)", "Dividers, card borders"),
        ("--border-input", "var(--n-300)", "Input borders"),
        ("--action", "var(--brand-700)", "Primary buttons, links, active nav"),
        ("--action-hover", "var(--brand-800)", "Hover state for action"),
        ("--action-pressed", "var(--brand-900)", "Pressed state for action"),
        ("--focus", "var(--brand-700)", "Focus ring color"),
    ]

    def swatches_html(items):
        out = []
        for name, val, desc in items:
            border_css = "border: 1px solid var(--border);" if ("#FFF" in val or "n-0" in val or "50" in val or "bg" in name) else ""
            out.append(f"""
            <div class="sg-swatch">
              <div class="sg-swatch-color" style="background-color: var({name}); {border_css}"></div>
              <div class="sg-swatch-info">
                <span class="sg-swatch-name">{esc_text(name)}</span>
                <span class="sg-swatch-val">{esc_text(val)}</span>
                <span class="sg-swatch-desc">{esc_text(desc)}</span>
              </div>
            </div>""")
        return "".join(out)

    spacing = [
        ("--space-1", "0.25rem (4px)"),
        ("--space-2", "0.5rem (8px)"),
        ("--space-3", "0.75rem (12px)"),
        ("--space-4", "1rem (16px)"),
        ("--space-6", "1.5rem (24px)"),
        ("--space-8", "2rem (32px)"),
        ("--space-12", "3rem (48px)"),
        ("--space-16", "4rem (64px)"),
    ]

    spacing_rows = "".join(f"""
    <div class="sg-spacing-row">
      <span class="sg-spacing-label">{s_name} ({s_val})</span>
      <div class="sg-spacing-bar" style="width: var({s_name});"></div>
    </div>""" for s_name, s_val in spacing)

    html_out = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="robots" content="noindex, nofollow">
<title>Styleguide | {SITE_NAME}</title>
<link rel="icon" type="image/svg+xml" href="{favicon}">
<link rel="stylesheet" href="{tokens_link}">
<link rel="stylesheet" href="{base_link}">
<style>
/* Styleguide showcase layout rules: uses tokens exclusively */
.sg-header {{
  border-bottom: 1px solid var(--border);
  padding-block: var(--space-8);
  margin-bottom: var(--space-8);
}}
.sg-section {{
  padding-block: var(--space-8);
  border-bottom: 1px solid var(--border);
}}
.sg-section:last-of-type {{
  border-bottom: 0;
}}
.sg-section-title {{
  margin-bottom: var(--space-2);
}}
.sg-section-desc {{
  color: var(--text-secondary);
  margin-bottom: var(--space-6);
  max-width: 65ch;
}}
.sg-swatch-grid {{
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(140px, 1fr));
  gap: var(--space-4);
}}
.sg-swatch {{
  border: 1px solid var(--border);
  border-radius: var(--radius);
  overflow: hidden;
  background: var(--bg);
}}
.sg-swatch-color {{
  height: 56px;
  width: 100%;
}}
.sg-swatch-info {{
  padding: var(--space-2);
  font-family: var(--font-sans);
  font-size: var(--text-xs);
  line-height: 1.4;
}}
.sg-swatch-name {{
  font-weight: 700;
  color: var(--text-strong);
  display: block;
}}
.sg-swatch-val {{
  color: var(--text-muted);
  display: block;
  font-variant-numeric: tabular-nums;
}}
.sg-swatch-desc {{
  color: var(--text-secondary);
  display: block;
  margin-top: var(--space-1);
}}
.sg-spacing-row {{
  display: flex;
  align-items: center;
  gap: var(--space-4);
  margin-bottom: var(--space-3);
  font-family: var(--font-sans);
  font-size: var(--text-xs);
}}
.sg-spacing-label {{
  width: 150px;
  color: var(--text-strong);
  font-weight: 700;
  flex-shrink: 0;
}}
.sg-spacing-bar {{
  background: var(--action);
  height: 20px;
  border-radius: var(--radius-sm);
}}
.sg-radius-box {{
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: var(--space-4) var(--space-6);
  border: 2px solid var(--border);
  background: var(--bg-subtle);
  font-weight: 700;
  font-size: var(--text-xs);
  margin-right: var(--space-4);
  margin-bottom: var(--space-4);
}}
.sg-type-row {{
  margin-bottom: var(--space-8);
  padding-bottom: var(--space-6);
  border-bottom: 1px dashed var(--border);
}}
.sg-type-row:last-child {{
  border-bottom: 0;
  margin-bottom: 0;
  padding-bottom: 0;
}}
.sg-type-meta {{
  margin-bottom: var(--space-2);
  display: flex;
  gap: var(--space-3);
  align-items: center;
  flex-wrap: wrap;
}}
.sg-badge {{
  display: inline-block;
  padding: 2px var(--space-2);
  border-radius: var(--radius-sm);
  font-size: var(--text-xs);
  font-weight: 700;
  background: var(--n-100);
  color: var(--n-700);
}}
.sg-badge-brand {{
  background: var(--brand-50);
  color: var(--action);
}}
.sg-badge-accent {{
  background: var(--accent-50);
  color: var(--accent-700);
}}
.sg-badge-success {{
  background: var(--success-bg);
  color: var(--success);
}}
.sg-badge-error {{
  background: var(--error-bg);
  color: var(--error);
}}
.sg-grid-cell {{
  background: var(--brand-50);
  border: 1px solid var(--brand-300);
  padding: var(--space-3) var(--space-2);
  text-align: center;
  font-size: var(--text-xs);
  font-weight: 700;
  color: var(--action);
  border-radius: var(--radius-sm);
}}
.sg-card {{
  padding: var(--space-6);
  border-radius: var(--radius-lg);
  border: 1px solid var(--border);
  background: var(--bg);
  margin-top: var(--space-4);
}}
.sg-card.on-dark {{
  background: var(--brand-900);
  color: var(--n-0);
  border-color: var(--brand-800);
}}
.sg-card.on-dark h3,
.sg-card.on-dark p {{
  color: var(--n-0);
}}
.sg-btn-primary {{
  background: var(--action);
  color: var(--n-0);
  border: 1px solid var(--action);
  text-decoration: none;
}}
.sg-btn-primary:hover {{
  background: var(--action-hover);
  color: var(--n-0);
  text-decoration: none;
}}
.sg-btn-dark {{
  background: var(--n-0);
  color: var(--brand-900);
  border: 1px solid var(--n-0);
  text-decoration: none;
}}
.sg-table-container {{
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
  max-width: 100%;
  margin-top: var(--space-4);
}}
.sg-table {{
  width: 100%;
  min-width: 520px;
  font-size: var(--text-base);
}}
.sg-table th, .sg-table td {{
  padding: var(--space-3) var(--space-4);
  text-align: left;
  border-bottom: 1px solid var(--border);
  white-space: nowrap;
}}
.sg-table th {{
  background: var(--bg-subtle);
  font-weight: 700;
  color: var(--text-strong);
}}
.sg-table tr:hover td {{
  background: var(--brand-50);
}}
</style>
</head>
<body>
<a class="skip-link" href="#main">Skip to styleguide content</a>

<header class="container sg-header">
  <div style="display:flex; justify-content:space-between; align-items:baseline; flex-wrap:wrap; gap:var(--space-4);">
    <div>
      <span class="role-h2" style="display:block;">anaesthesia.ng Design System</span>
      <p class="role-meta">Step 1: Tokens, Base Typography, Self-Hosted Fonts &amp; Layout</p>
    </div>
    <span class="sg-badge sg-badge-accent">noindex</span>
  </div>
</header>

<main id="main" class="container">

  <!-- 1. Fonts verification -->
  <section class="sg-section" aria-labelledby="sec-fonts">
    <h2 id="sec-fonts" class="role-h2 sg-section-title">1. Self-Hosted Variable Fonts</h2>
    <p class="sg-section-desc">Loaded from <code>assets/fonts/</code> as variable WOFF2 files (Latin subset, total under 150 KB) with <code>font-display: swap</code> and size-adjusted fallbacks.</p>

    <div class="sg-grid-demo" style="display:grid; grid-template-columns:repeat(auto-fit, minmax(280px, 1fr)); gap:var(--space-4); margin-bottom:var(--space-4);">
      <div style="padding:var(--space-4); border:1px solid var(--border); border-radius:var(--radius); background:var(--bg);">
        <span class="sg-badge sg-badge-brand" style="margin-bottom:var(--space-2);">Sans UI (weights 200–800)</span>
        <p style="font-family:var(--font-sans); font-size:var(--text-lg); font-weight:700; color:var(--text-strong);">Atkinson Hyperlegible Next</p>
        <p class="role-meta">Variable font file: <code>AtkinsonHyperlegibleNext-Variable.woff2</code> (34 KB). Designed for character distinction (0 and O, 1 and l and I).</p>
      </div>
      <div style="padding:var(--space-4); border:1px solid var(--border); border-radius:var(--radius); background:var(--bg);">
        <span class="sg-badge sg-badge-brand" style="margin-bottom:var(--space-2);">Serif Editorial (weights 200–900)</span>
        <p style="font-family:var(--font-serif); font-size:var(--text-lg); font-weight:600; color:var(--text-strong);">Literata &amp; Literata Italic</p>
        <p class="role-meta">Variable font files: <code>Literata-Variable.woff2</code> (52 KB) and <code>Literata-Italic-Variable.woff2</code> (54 KB). Designed for sustained on-screen reading.</p>
      </div>
    </div>
  </section>

  <!-- 2. Typography scale & roles -->
  <section class="sg-section" aria-labelledby="sec-type">
    <h2 id="sec-type" class="role-h2 sg-section-title">2. Typography Modular Scale &amp; Type Roles</h2>
    <p class="sg-section-desc">Modular scale ratio 1.25, base 16 px. Serif for h1, h2, and article body; Sans for navigation, UI body, buttons, cards, and labels.</p>

    <div class="sg-type-row">
      <div class="sg-type-meta">
        <span class="sg-badge sg-badge-brand">Display (Home hero only)</span>
        <span class="role-meta">Serif 600 &middot; Mobile xl (31px), Desktop 3xl (49px) &middot; Line height 1.15 &middot; Tracking -0.01em</span>
      </div>
      <p class="role-display">The anaesthesia reference for Nigeria.</p>
    </div>

    <div class="sg-type-row">
      <div class="sg-type-meta">
        <span class="sg-badge sg-badge-brand">h1</span>
        <span class="role-meta">Serif 600 &middot; Mobile lg (25px), Desktop 2xl (39px) &middot; Line height 1.15 &middot; Tracking -0.01em</span>
      </div>
      <h1 class="role-h1">How to build a study plan for the WACS primary examination</h1>
    </div>

    <div class="sg-type-row">
      <div class="sg-type-meta">
        <span class="sg-badge sg-badge-brand">h2</span>
        <span class="role-meta">Serif 600 &middot; Mobile md (20px), Desktop lg (25px) &middot; Line height 1.2 &middot; Tracking 0</span>
      </div>
      <h2 class="role-h2">Pre-oxygenation before induction: the core physiological idea</h2>
    </div>

    <div class="sg-type-row">
      <div class="sg-type-meta">
        <span class="sg-badge sg-badge-brand">h3</span>
        <span class="role-meta">Sans 700 &middot; Mobile &amp; Desktop md (20px) &middot; Line height 1.3 &middot; Tracking 0</span>
      </div>
      <h3 class="role-h3">Anaesthesia machine safety check: daily verification structure</h3>
    </div>

    <div class="sg-type-row">
      <div class="sg-type-meta">
        <span class="sg-badge sg-badge-brand">Lede</span>
        <span class="role-meta">Sans 400 &middot; Mobile &amp; Desktop md (20px) &middot; Line height 1.5 &middot; Tracking 0</span>
      </div>
      <p class="role-lede">Exam preparation, clinical notes, and verified vacancies for Nigerian anaesthetists and postgraduate trainees across West Africa.</p>
    </div>

    <div class="sg-type-row">
      <div class="sg-type-meta">
        <span class="sg-badge sg-badge-brand">UI body</span>
        <span class="role-meta">Sans 400 &middot; Mobile &amp; Desktop base (16px) &middot; Line height 1.6 &middot; Tracking 0</span>
      </div>
      <p class="role-body">anaesthesia.ng is an independent academic resource. Official dates and regulations remain with WACS and NPMCN. Study frameworks and peer-reviewed clinical notes live here as a durable, searchable reference.</p>
    </div>

    <div class="sg-type-row">
      <div class="sg-type-meta">
        <span class="sg-badge sg-badge-brand">Article body</span>
        <span class="role-meta">Serif 400 &middot; Off-scale read (18px) &middot; Line height 1.7 &middot; Tracking 0</span>
      </div>
      <p class="role-article-body">Arterial blood gas sampling remains the clinical reference for evaluating alveolar ventilation and acid-base disturbance. When interpreting acute hypercapnia, the compensation slope must be calculated from baseline values rather than arbitrary thresholds.</p>
    </div>

    <div class="sg-type-row">
      <div class="sg-type-meta">
        <span class="sg-badge sg-badge-brand">Meta and captions</span>
        <span class="role-meta">Sans 400 &middot; Mobile &amp; Desktop xs (13px) &middot; Line height 1.4 &middot; Tracking 0</span>
      </div>
      <p class="role-meta">By J. R. Decker, Aminu Kano Teaching Hospital &middot; Published 1 November 2026 &middot; Last reviewed 15 November 2026</p>
    </div>

    <div class="sg-type-row">
      <div class="sg-type-meta">
        <span class="sg-badge sg-badge-brand">Button</span>
        <span class="role-meta">Sans 700 &middot; Mobile &amp; Desktop base (16px) &middot; Line height 1 &middot; Tracking 0</span>
      </div>
      <div style="display:flex; gap:var(--space-3); flex-wrap:wrap; align-items:center;">
        <button type="button" class="sg-btn-primary">Start the question bank</button>
        <button type="button" style="background:var(--n-0); color:var(--action); border:1px solid var(--action);">Browse vacancies</button>
      </div>
    </div>

    <div class="sg-type-row">
      <div class="sg-type-meta">
        <span class="sg-badge sg-badge-brand">Tabular figures &amp; Links</span>
        <span class="role-meta">font-variant-numeric: tabular-nums &middot; 1px underline, 0.15em offset</span>
      </div>
      <p>Body links are styled in <code>--action</code>: <a href="#sec-palette">Jump to Palette Swatches</a> or <a href="#sec-grid">inspect the 12-column Grid</a>.</p>
      <div class="sg-table-container" style="overflow-x:auto;">
        <table class="sg-table tabular-nums">
          <thead>
            <tr>
              <th>Topic / Candidate</th>
              <th>Score</th>
              <th>Target</th>
              <th>Date</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>WACS Primary SBA Practice 01</td>
              <td>78.5%</td>
              <td>75.0%</td>
              <td>2026-11-10</td>
              <td><span class="sg-badge sg-badge-success">Pass</span></td>
            </tr>
            <tr>
              <td>Physiology: Oxygen Cascade &amp; DO2</td>
              <td>84.0%</td>
              <td>80.0%</td>
              <td>2026-11-12</td>
              <td><span class="sg-badge sg-badge-success">Pass</span></td>
            </tr>
            <tr>
              <td>Equipment &amp; Physics: Vaporizers</td>
              <td>52.0%</td>
              <td>70.0%</td>
              <td>2026-11-15</td>
              <td><span class="sg-badge sg-badge-error">Review</span></td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </section>

  <!-- 3. Palette -->
  <section class="sg-section" id="sec-palette" aria-labelledby="sec-palette-title">
    <h2 id="sec-palette-title" class="role-h2 sg-section-title">3. Palette &amp; Contrast Ramps</h2>
    <p class="sg-section-desc">One brand hue (deep teal), a cool neutral ramp, one amber accent, and status colors. Components reference semantic tokens only.</p>

    <h3 class="role-h3" style="margin-top:var(--space-6); margin-bottom:var(--space-3);">Semantic Layer</h3>
    <div class="sg-swatch-grid">
      {swatches_html(semantic)}
    </div>

    <h3 class="role-h3" style="margin-top:var(--space-6); margin-bottom:var(--space-3);">Neutrals (Cool Ramp)</h3>
    <div class="sg-swatch-grid">
      {swatches_html(neutrals)}
    </div>

    <h3 class="role-h3" style="margin-top:var(--space-6); margin-bottom:var(--space-3);">Brand (Deep Teal)</h3>
    <div class="sg-swatch-grid">
      {swatches_html(brand)}
    </div>

    <h3 class="role-h3" style="margin-top:var(--space-6); margin-bottom:var(--space-3);">Accent (Amber) &amp; Status</h3>
    <div class="sg-swatch-grid">
      {swatches_html(accent)}
      {swatches_html(status)}
    </div>
  </section>

  <!-- 4. Spacing, shape & elevation -->
  <section class="sg-section" aria-labelledby="sec-space">
    <h2 id="sec-space" class="role-h2 sg-section-title">4. Spacing, Shape &amp; Elevation</h2>
    <p class="sg-section-desc">Base unit 4 px: <code>4k</code> px with <code>k &isin; {{1, 2, 3, 4, 6, 8, 12, 16}}</code>. Radius tokens by hierarchy. Shadow pop for dialogs and menus only.</p>

    <h3 class="role-h3" style="margin-bottom:var(--space-3);">Spacing Scale</h3>
    <div style="background:var(--bg-subtle); padding:var(--space-4); border:1px solid var(--border); border-radius:var(--radius); margin-bottom:var(--space-6);">
      {spacing_rows}
    </div>

    <h3 class="role-h3" style="margin-bottom:var(--space-3);">Border Radius</h3>
    <div>
      <div class="sg-radius-box" style="border-radius:var(--radius-sm);">--radius-sm (4px) &middot; Badges</div>
      <div class="sg-radius-box" style="border-radius:var(--radius);">--radius (6px) &middot; Buttons / Inputs</div>
      <div class="sg-radius-box" style="border-radius:var(--radius-lg);">--radius-lg (10px) &middot; Panels / Dialogs</div>
    </div>

    <h3 class="role-h3" style="margin-top:var(--space-6); margin-bottom:var(--space-3);">Elevation: Shadow Pop</h3>
    <div style="background:var(--bg-subtle); padding:var(--space-6); border:1px solid var(--border); border-radius:var(--radius);">
      <div style="max-width:360px; padding:var(--space-4); background:var(--bg); border:1px solid var(--border); border-radius:var(--radius-lg); box-shadow:var(--shadow-pop);">
        <strong style="color:var(--text-strong); display:block; margin-bottom:var(--space-1);">Menu / Dialog surface</strong>
        <p class="role-meta"><code>--shadow-pop: 0 4px 16px rgba(17, 22, 26, 0.08)</code></p>
      </div>
    </div>
  </section>

  <!-- 5. Layout & grid -->
  <section class="sg-section" id="sec-grid" aria-labelledby="sec-grid-title">
    <h2 id="sec-grid-title" class="role-h2 sg-section-title">5. Layout, Container &amp; Grid</h2>
    <p class="sg-section-desc">Max container width 1120 px. Gutters 16 px mobile, 24 px desktop. 4 columns mobile, 8 at 768 px, 12 at 1120 px.</p>

    <div class="grid" style="margin-bottom:var(--space-4);">
      <div class="sg-grid-cell col-span-1">1</div>
      <div class="sg-grid-cell col-span-1">2</div>
      <div class="sg-grid-cell col-span-1">3</div>
      <div class="sg-grid-cell col-span-1">4</div>
      <div class="sg-grid-cell col-span-1">5</div>
      <div class="sg-grid-cell col-span-1">6</div>
      <div class="sg-grid-cell col-span-1">7</div>
      <div class="sg-grid-cell col-span-1">8</div>
      <div class="sg-grid-cell col-span-1">9</div>
      <div class="sg-grid-cell col-span-1">10</div>
      <div class="sg-grid-cell col-span-1">11</div>
      <div class="sg-grid-cell col-span-1">12</div>
    </div>

    <div class="grid">
      <div class="sg-grid-cell col-span-4 col-md-span-4 col-lg-span-6" style="padding:var(--space-4);">
        <strong>Span 6 of 12 (Desktop)</strong>
        <p class="role-meta">Span 4 (Tablet) &middot; Span 4 (Mobile)</p>
      </div>
      <div class="sg-grid-cell col-span-4 col-md-span-4 col-lg-span-6" style="padding:var(--space-4);">
        <strong>Span 6 of 12 (Desktop)</strong>
        <p class="role-meta">Span 4 (Tablet) &middot; Span 4 (Mobile)</p>
      </div>
    </div>
  </section>

  <!-- 6. Focus & accessibility -->
  <section class="sg-section" aria-labelledby="sec-a11y">
    <h2 id="sec-a11y" class="role-h2 sg-section-title">6. Focus Styles &amp; Accessibility</h2>
    <p class="sg-section-desc">Visible focus ring is 2 px solid <code>--focus</code> with 2 px offset. On dark surfaces (<code>--brand-900</code>), focus ring automatically switches to <code>--n-0</code>.</p>

    <div class="sg-card">
      <h3 class="role-h3" style="margin-bottom:var(--space-2);">Focus on Light Surface</h3>
      <p class="role-meta" style="margin-bottom:var(--space-4);">Press Tab to verify focus ring (2 px solid --brand-700, 2 px offset):</p>
      <div style="display:flex; gap:var(--space-4); align-items:center; flex-wrap:wrap;">
        <button type="button" class="sg-btn-primary">Focus Me (Light)</button>
        <a href="#main" style="padding:var(--space-2);">Focusable Link</a>
      </div>
    </div>

    <div class="sg-card on-dark">
      <h3 class="role-h3" style="margin-bottom:var(--space-2); color:var(--n-0);">Focus on Dark Surface (--brand-900)</h3>
      <p class="role-meta" style="margin-bottom:var(--space-4); color:var(--brand-100);">Press Tab to verify focus ring switches to white (--n-0):</p>
      <div style="display:flex; gap:var(--space-4); align-items:center; flex-wrap:wrap;">
        <button type="button" class="sg-btn-dark">Focus Me (Dark)</button>
        <a href="#main" style="color:var(--n-0); padding:var(--space-2);">Focusable White Link</a>
      </div>
    </div>
  </section>

</main>

<footer class="container" style="border-top:1px solid var(--border); padding-block:var(--space-8); margin-top:var(--space-12);">
  <p class="role-meta">&copy; 2026 {SITE_NAME} &middot; Design System &amp; Tokens &middot; <span class="sg-badge sg-badge-accent">noindex</span></p>
</footer>

</body>
</html>"""
    return html_out


def write(path, content):
    full = os.path.join(OUT, path.lstrip("/"))
    os.makedirs(os.path.dirname(full), exist_ok=True)
    if path.endswith("/"):
        full = os.path.join(full, "index.html")
    with open(full, "w", encoding="utf-8") as f:
        f.write(content)


def stub(old_path, new_url):
    write(old_path, stub_page(new_url))


def main():
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    shutil.copytree(os.path.join(ROOT, "assets"), os.path.join(OUT, "assets"))

    # copy token and base CSS from src/styles
    src_styles = os.path.join(ROOT, "src", "styles")
    if os.path.exists(src_styles):
        for fn in ("tokens.css", "base.css"):
            src_file = os.path.join(src_styles, fn)
            if os.path.exists(src_file):
                shutil.copyfile(src_file, os.path.join(OUT, "assets", fn))

    items = load_content()
    # fail the build on title-slug collisions inside /library/
    seen_slugs = {}
    for it in items:
        if it.get("type", "page") in ("article", "clinical-note", "news"):
            s = slugify(it["title"])
            if s in seen_slugs:
                raise SystemExit("slug collision: /library/%s/ claimed by %s and %s"
                                 % (s, seen_slugs[s], it["file"]))
            seen_slugs[s] = it["file"]
    for it in items:
        t = it.get("type", "page")
        slug = slugify(it["title"])
        if t in ("article", "clinical-note", "news"):
            it["old_path"] = {"article": "/articles/", "clinical-note": "/clinical-notes/",
                              "news": "/news/"}[t] + slug + "/"
            it["path"] = "/library/%s/" % slug
        elif t == "page":
            it["path"] = it.get("path", "/%s/" % slug)
    articles = sorted([i for i in items if i["type"] == "article"], key=lambda x: x.get("date", ""), reverse=True)
    notes = sorted([i for i in items if i["type"] == "clinical-note"], key=lambda x: x.get("date", ""), reverse=True)
    news = sorted([i for i in items if i["type"] == "news"], key=lambda x: x.get("date", ""), reverse=True)
    pages = [i for i in items if i["type"] == "page"]
    page_by_path = {p["path"]: p for p in pages}

    override_home = os.path.join(ROOT, "overrides", "index.html")
    if os.path.exists(override_home):
        shutil.copyfile(override_home, os.path.join(OUT, "index.html"))
        print("homepage: using overrides/index.html verbatim")
    else:
        write("/", home_html(articles, notes, news))

    # article + note + news pages, all under /library/<slug>/
    for it in articles:
        write(it["path"], article_page(it, articles, "Article"))
    for it in notes:
        write(it["path"], article_page(it, notes, "Note"))
    for it in news:
        write(it["path"], article_page(it, news, "News"))

    # unified library index
    write("/library/", library_page(articles, notes, news))

    # redirect stubs at every retired URL (GitHub Pages has no server redirects)
    stub("/articles/", SITE_URL + "/library/")
    stub("/clinical-notes/", SITE_URL + "/library/?type=note")
    stub("/news/", SITE_URL + "/library/?type=news")
    stub("/whatsapp/", "https://whatsapp.com/channel/0029VbEfrqxBPzjZqICMA73c")
    for cat in CATEGORIES:
        stub("/articles/category/%s/" % slugify(cat),
             SITE_URL + "/library/?topic=%s" % slugify(cat))
    stub("/library/writing-your-first-case-report-a-structure-that-works/",
         SITE_URL + "/library/how-to-write-and-publish-an-anaesthesia-case-report-a-working-guide-for-trainees-in-nigeria-and-west-africa/")
    for it in articles + notes + news:
        write(it["old_path"], stub_page(SITE_URL + it["path"]))

    # md-driven pages
    for p in pages:
        path = p["path"]
        body = crumbs(path, p["title"]) + '<article class="prose"><h1>' + esc_text(p["title"]) + "</h1>" + p["body_html"]
        if p.get("categories_grid") == "true":
            body += '<div class="card-grid cat-grid">' + "".join(
                '<a class="card" href="%s"><h3>%s</h3></a>' % (
                    link("/library/?topic=%s" % slugify(c), path), esc_text(c)) for c in CATEGORIES) + "</div>"
        body += "</article>"
        active = "/" + path.strip("/").split("/")[0] + "/" if path.count("/") > 2 else path
        write(path, shell(path, p["title"] + " | " + SITE_NAME, p.get("excerpt", DESCRIPTION), body, active=active, demo=p.get("demo") == "true"))

    # clinical calculators
    write("/calculators/", calculators_page())

    # opportunity board (OpportunityBoard v0)
    opps = load_opportunities()
    write(OPP_BOARD_PATH, opportunities_board(OPP_BOARD_PATH, opps))
    for o in opps:
        write("/opportunities/%s/" % o["slug"], opportunity_page(o))
    write(OPP_FORM_PATH, post_vacancy_page(OPP_FORM_PATH))
    write(OPP_THANKS_PATH, post_vacancy_thanks_page(OPP_THANKS_PATH))

    # search
    idx_entries = [{"title": a["title"], "url": a["path"].lstrip("/"), "category": a.get("category", "Article"), "excerpt": a.get("excerpt", "")} for a in articles]
    idx_entries += [{"title": n["title"], "url": n["path"].lstrip("/"), "category": "Clinical note", "excerpt": n.get("excerpt", "")} for n in notes]
    idx_entries += [{"title": n["title"], "url": n["path"].lstrip("/"), "category": "News", "excerpt": n.get("excerpt", "")} for n in news]
    idx_entries += [{"title": p["title"], "url": p["path"].lstrip("/"), "category": "Page", "excerpt": p.get("excerpt", "")} for p in pages if p["path"] != "/"]
    idx_entries.append({"title": "Clinical calculators", "url": "calculators/", "category": "Page", "excerpt": "4-2-1 maintenance fluids, paediatric tube size and depth, APLS weight estimates, and adult body-size metrics."})
    write("/search-index.json", json.dumps(idx_entries))
    write("/search/", shell("/search/", "Search | " + SITE_NAME, "Search anaesthesia.ng.", search_page(link("/search-index.json", "/search/"), (link("/", "/search/") or "") + ("" if link("/", "/search/").endswith("/") else "/")), active="/"))

    # 404
    fix404 = ("<script>(function(){var p=location.pathname;"
              "var prefix=p.indexOf('/anaesthesia-ng')===0?'/anaesthesia-ng/':'/';"
              "var links=document.querySelectorAll('[data-target]');"
              "for(var i=0;i<links.length;i++){links[i].setAttribute('href',prefix+links[i].getAttribute('data-target'));}})();</script>")
    nf = shell("/404/", "Page not found | " + SITE_NAME, "Page not found.",
               '<section class="section"><div class="wrap prose"><h1>Page not found</h1>'
               '<p>The page you asked for does not exist. Try the '
               '<a data-target="" href="/">homepage</a> or the '
               '<a data-target="library/" href="/library/">library</a>.</p></div></section>'
               + fix404)
    write("/404/", nf)

    # /styleguide/ (Step 1 tokens and base styleguide; noindex, excluded from sitemap and search)
    write("/styleguide/", styleguide_html())

    # sitemap + robots
    urls = ["/", "/library/"] + [a["path"] for a in articles] + [n["path"] for n in notes] + [n["path"] for n in news] + [p["path"] for p in pages] + ["/search/"] \
          + [OPP_BOARD_PATH, OPP_FORM_PATH, OPP_THANKS_PATH] + ["/opportunities/%s/" % o["slug"] for o in opps]
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in urls:
        sm.append("<url><loc>%s</loc><lastmod>%s</lastmod></url>" % (SITE_URL + ("" if u == "/" else u), TODAY))
    sm.append("</urlset>")
    write("/sitemap.xml", "\n".join(sm))
    write("/robots.txt", "User-agent: *\nAllow: /\nSitemap: %s/sitemap.xml\n" % SITE_URL)

    # custom domain for GitHub Pages (apex): picked up by the Pages deployment
    write("/CNAME", "anaesthesia.ng\n")

    n_html = len(urls) + 1
    print("built %s pages into docs/" % n_html)


if __name__ == "__main__":
    main()
