#!/usr/bin/env python3
"""Build the AllTime blog.

Each post lives in _blog/posts/<NN>-<slug>.html: a JSON meta block inside
<!--meta ... --> followed by the article body HTML. Running this script
writes:
  blog/<slug>/index.html   one page per post (Article, FAQPage, Breadcrumb JSON-LD)
  blog/index.html          the post list
  blog/feed.xml            RSS
and refreshes the blog sections of sitemap.xml and llms.txt between their
BLOG markers. Run from anywhere: python3 _blog/build.py
"""
import html
import json
import re
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
POSTS = ROOT / "_blog" / "posts"
OUT = ROOT / "blog"
SITE = "https://usealltimeapp.com"
APP_STORE = "https://apps.apple.com/us/app/alltime-ai-daily-planner/id6759578102"
AUTHOR = "Daniel Carrera"
AUTHOR_URL = f"{SITE}/press/"
GA = "G-NBB94Y0ELK"


def load_posts():
    posts = []
    for path in sorted(POSTS.glob("*.html")):
        raw = path.read_text()
        m = re.match(r"\s*<!--meta\s*(\{.*?\})\s*-->\s*(.*)\Z", raw, re.S)
        if not m:
            raise SystemExit(f"{path.name}: missing <!--meta {{...}} --> block")
        meta = json.loads(m.group(1))
        meta["body"] = m.group(2).strip()
        meta["slug"] = re.sub(r"^\d+-", "", path.stem)
        meta.setdefault("updated", meta["date"])
        meta.setdefault("image", "screenshots/mockups/01-Timeline.png")
        meta["url"] = f"{SITE}/blog/{meta['slug']}/"
        posts.append(meta)
    return posts


def esc(s):
    return html.escape(s, quote=True)


def nice_date(iso):
    return datetime.strptime(iso, "%Y-%m-%d").strftime("%B %-d, %Y")


HEAD_COMMON = """    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <link rel="icon" type="image/png" href="/logo.png">
    <link rel="stylesheet" href="/blog/blog.css?v={ver}">
    <link rel="alternate" type="application/rss+xml" title="AllTime Blog" href="{site}/blog/feed.xml">
    <script async src="https://www.googletagmanager.com/gtag/js?id={ga}"></script>
    <script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}gtag('js',new Date());gtag('config','{ga}');</script>"""

HEADER = """    <header>
        <a href="/" class="logo"><img src="/logo.png" alt="AllTime logo"><span class="logo-text">AllTime</span></a>
        <nav>
            <a href="/#features" class="hide-sm">Features</a>
            <a href="/blog/"{cur}>Blog</a>
            <a href="{app}" class="btn">Download</a>
        </nav>
    </header>"""

FOOTER = """    <footer>
        <div class="footer-content">
            <div class="footer-links">
                <a href="/blog/">Blog</a>
                <a href="/faq">FAQ</a>
                <a href="/privacy">Privacy</a>
                <a href="/terms">Terms</a>
                <a href="/support">Support</a>
                <a href="/enterprise">Enterprise</a>
            </div>
            <p class="footer-copy">© 2026 AllTime. All rights reserved.</p>
        </div>
    </footer>"""


def head(title, description, canonical, image, og_type, ld, ver):
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
{HEAD_COMMON.format(ver=ver, site=SITE, ga=GA)}
    <title>{esc(title)}</title>
    <meta name="description" content="{esc(description)}">
    <link rel="canonical" href="{canonical}">
    <meta property="og:title" content="{esc(title)}">
    <meta property="og:description" content="{esc(description)}">
    <meta property="og:image" content="{SITE}/{image}">
    <meta property="og:url" content="{canonical}">
    <meta property="og:type" content="{og_type}">
    <meta property="og:site_name" content="AllTime">
    <meta name="twitter:card" content="summary_large_image">
    <meta name="twitter:title" content="{esc(title)}">
    <meta name="twitter:description" content="{esc(description)}">
    <meta name="twitter:image" content="{SITE}/{image}">
    <script type="application/ld+json">
{json.dumps(ld, indent=2, ensure_ascii=False)}
    </script>
</head>"""


def strip_tags(s):
    return re.sub(r"<[^>]+>", "", s)


def render_post(p, posts, ver):
    faq = p.get("faq", [])
    graph = [
        {
            "@type": "BlogPosting",
            "headline": p["title"],
            "description": p["description"],
            "image": f"{SITE}/{p['image']}",
            "datePublished": p["date"],
            "dateModified": p["updated"],
            "author": {"@type": "Person", "name": AUTHOR, "url": AUTHOR_URL, "jobTitle": "Founder of AllTime"},
            "publisher": {"@type": "Organization", "name": "AllTime", "url": SITE + "/",
                          "logo": {"@type": "ImageObject", "url": f"{SITE}/assets/brand/AllTime-Icon.png"}},
            "mainEntityOfPage": p["url"],
            "about": p.get("about", []),
        },
        {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "/"},
                {"@type": "ListItem", "position": 2, "name": "Blog", "item": f"{SITE}/blog/"},
                {"@type": "ListItem", "position": 3, "name": p["title"], "item": p["url"]},
            ],
        },
    ]
    if faq:
        graph.append({
            "@type": "FAQPage",
            "mainEntity": [
                {"@type": "Question", "name": q,
                 "acceptedAnswer": {"@type": "Answer", "text": strip_tags(a)}}
                for q, a in faq
            ],
        })
    ld = {"@context": "https://schema.org", "@graph": graph}

    faq_html = ""
    if faq:
        items = "\n".join(f"            <h3>{esc(q)}</h3>\n            <p>{a}</p>" for q, a in faq)
        faq_html = f"""
        <section class="faq">
            <h2>FAQ</h2>
{items}
        </section>"""

    others = [o for o in posts if o["slug"] != p["slug"]]
    same = [o for o in others if o["group"] == p["group"]]
    related = (same + [o for o in others if o not in same])[:3]
    related_html = "\n".join(f'                <li><a href="/blog/{o["slug"]}/">{esc(o["title"])}</a></li>' for o in related)

    updated = ""
    if p["updated"] != p["date"]:
        updated = f" · Updated {nice_date(p['updated'])}"

    return f"""{head(p['title'] + ' | AllTime Blog', p['description'], p['url'], p['image'], 'article', ld, ver)}
<body>
{HEADER.format(cur='', app=APP_STORE)}
    <main>
        <p class="crumbs"><a href="/">Home</a> › <a href="/blog/">Blog</a> › {esc(p['group'])}</p>
        <article>
            <h1>{esc(p['title'])}</h1>
            <p class="meta">By <a href="/press/">{AUTHOR}</a>, founder of AllTime · Published {nice_date(p['date'])}{updated}</p>
            <div class="answer"><strong>Short answer</strong>{p['answer']}</div>
{p['body']}
{faq_html}
            <div class="cta">
                <p><strong>Try AllTime free for 7 days.</strong> Your calendar, workouts, meals and goals on one timeline, on iPhone and Mac. Premium is $0.99 a month or $9.99 a year.</p>
                <a class="btn" href="{APP_STORE}">Download on the App Store</a>
            </div>
            <div class="author">
                <img src="/press/daniel-carrera.jpg" alt="{AUTHOR}">
                <div><strong>{AUTHOR}</strong> is the founder of AllTime and builds it for people who want their health and their schedule in one place. AllTime is our app, so weigh our picks with that in mind; we list where other apps are the better fit.</div>
            </div>
            <section class="related">
                <h2>Keep reading</h2>
                <ul>
{related_html}
                </ul>
            </section>
        </article>
    </main>
{FOOTER}
</body>
</html>
"""


def render_index(posts, ver):
    groups = ["Health planning", "iPhone and Mac", "Alternatives", "Productivity"]
    ordered = sorted(posts, key=lambda p: (groups.index(p["group"]) if p["group"] in groups else 99, p.get("order", 0)))
    ld = {
        "@context": "https://schema.org",
        "@type": "Blog",
        "name": "AllTime Blog",
        "url": f"{SITE}/blog/",
        "description": "Guides and honest app comparisons for planning your day, your health and your goals on iPhone and Mac.",
        "publisher": {"@type": "Organization", "name": "AllTime", "url": SITE + "/"},
        "blogPost": [{"@type": "BlogPosting", "headline": p["title"], "url": p["url"], "datePublished": p["date"]} for p in ordered],
    }
    cards = "\n".join(f"""            <a class="post-card" href="/blog/{p['slug']}/">
                <span class="tag">{esc(p['group'])}</span>
                <h2>{esc(p['title'])}</h2>
                <p>{esc(p['description'])}</p>
            </a>""" for p in ordered)
    return f"""{head('AllTime Blog: Planning, Health and Calendar App Guides', ld['description'], f'{SITE}/blog/', 'screenshots/mockups/01-Timeline.png', 'website', ld, ver)}
<body>
{HEADER.format(cur=' aria-current="page"', app=APP_STORE)}
    <main>
        <h1>AllTime Blog</h1>
        <p class="intro">Guides and honest app comparisons for planning your day, your workouts, your meals and your goals on iPhone and Mac.</p>
        <div class="post-list">
{cards}
        </div>
    </main>
{FOOTER}
</body>
</html>
"""


def render_feed(posts):
    items = "\n".join(f"""    <item>
      <title>{esc(p['title'])}</title>
      <link>{p['url']}</link>
      <guid>{p['url']}</guid>
      <pubDate>{datetime.strptime(p['date'], '%Y-%m-%d').strftime('%a, %d %b %Y 08:00:00 +0000')}</pubDate>
      <description>{esc(p['description'])}</description>
    </item>""" for p in sorted(posts, key=lambda p: p["date"], reverse=True))
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>AllTime Blog</title>
    <link>{SITE}/blog/</link>
    <description>Guides and honest app comparisons for planning your day, health and goals on iPhone and Mac.</description>
    <language>en-us</language>
{items}
  </channel>
</rss>
"""


def replace_between(text, start, end, new):
    pat = re.compile(re.escape(start) + r".*?" + re.escape(end), re.S)
    block = f"{start}\n{new}\n{end}"
    if pat.search(text):
        return pat.sub(lambda _: block, text)
    return None


def update_sitemap(posts):
    path = ROOT / "sitemap.xml"
    s = path.read_text()
    latest = max(p["updated"] for p in posts)
    urls = [f"  <url>\n    <loc>{SITE}/blog/</loc>\n    <lastmod>{latest}</lastmod>\n    <priority>0.8</priority>\n  </url>"]
    urls += [f"  <url>\n    <loc>{p['url']}</loc>\n    <lastmod>{p['updated']}</lastmod>\n    <priority>0.7</priority>\n  </url>" for p in posts]
    new = "\n".join(urls)
    out = replace_between(s, "  <!-- BLOG START -->", "  <!-- BLOG END -->", new)
    if out is None:
        out = s.replace("</urlset>", f"  <!-- BLOG START -->\n{new}\n  <!-- BLOG END -->\n</urlset>")
    path.write_text(out)


def update_llms(posts):
    path = ROOT / "llms.txt"
    s = path.read_text()
    lines = [f"- [{p['title']}]({p['url']}): {p['description']}" for p in posts]
    new = "## Blog\n\n" + "\n".join(lines)
    out = replace_between(s, "<!-- BLOG START -->", "<!-- BLOG END -->", new)
    if out is None:
        out = s.rstrip() + f"\n\n<!-- BLOG START -->\n{new}\n<!-- BLOG END -->\n"
    path.write_text(out)


def main():
    posts = load_posts()
    ver = max(p["updated"] for p in posts).replace("-", "")
    for p in posts:
        d = OUT / p["slug"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(render_post(p, posts, ver))
    (OUT / "index.html").write_text(render_index(posts, ver))
    (OUT / "feed.xml").write_text(render_feed(posts))
    update_sitemap(posts)
    update_llms(posts)
    print(f"built {len(posts)} posts")


if __name__ == "__main__":
    main()
