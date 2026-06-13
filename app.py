"""Kişisel Blog Sistemi — Flask + SQLite + Markdown.
CRUD yazılar, kategori/etiket, markdown render. Tek dosya MVP.
"""
import sqlite3, os, re
from flask import Flask, request, redirect, url_for, render_template_string, abort
from markupsafe import Markup
import markdown as md

app = Flask(__name__)
DB = os.path.join(os.path.dirname(__file__), "blog.db")


def db():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c


def init():
    with db() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS posts(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL, body TEXT NOT NULL,
            category TEXT DEFAULT 'Genel', tags TEXT DEFAULT '',
            created TEXT DEFAULT (datetime('now')))""")
        if not c.execute("SELECT 1 FROM posts LIMIT 1").fetchone():
            c.execute("INSERT INTO posts(title,body,category,tags) VALUES(?,?,?,?)",
                      ("Merhaba Dünya",
                       "# İlk Yazı\nBu blog **Markdown** destekler.\n\n- Liste\n- Öğeleri\n\n`kod` da olur.",
                       "Genel", "tanıtım,markdown"))


def slugtags(s):
    return [t.strip() for t in s.split(",") if t.strip()]


BASE = """<!doctype html><html lang=tr><head><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1">
<title>{{title}}</title><style>
body{font-family:system-ui,sans-serif;max-width:780px;margin:0 auto;padding:1rem;color:#1a1a1a;line-height:1.6}
header{display:flex;justify-content:space-between;align-items:center;border-bottom:2px solid #eee;padding-bottom:.5rem}
a{color:#2563eb;text-decoration:none}a:hover{text-decoration:underline}
.tag{display:inline-block;background:#eef2ff;color:#4338ca;padding:.1rem .5rem;border-radius:99px;font-size:.8rem;margin:.1rem}
.cat{color:#059669;font-weight:600}.meta{color:#888;font-size:.85rem}
input,textarea,select{width:100%;padding:.5rem;margin:.3rem 0;border:1px solid #ccc;border-radius:6px;font:inherit}
button,.btn{background:#2563eb;color:#fff;border:0;padding:.5rem 1rem;border-radius:6px;cursor:pointer;display:inline-block}
.card{border:1px solid #eee;border-radius:10px;padding:1rem;margin:1rem 0}
pre{background:#f6f8fa;padding:.8rem;border-radius:6px;overflow:auto}code{background:#f0f0f0;padding:.1rem .3rem;border-radius:4px}
</style></head><body>
<header><h1><a href="/">📝 Blog</a></h1><a class=btn href="/new">+ Yeni Yazı</a></header>
{{body|safe}}</body></html>"""


@app.route("/")
def index():
    q = request.args.get("q", "").strip()
    cat = request.args.get("cat", "").strip()
    sql = "SELECT * FROM posts WHERE 1=1"
    args = []
    if q:
        sql += " AND (title LIKE ? OR body LIKE ? OR tags LIKE ?)"
        args += [f"%{q}%"] * 3
    if cat:
        sql += " AND category=?"
        args.append(cat)
    sql += " ORDER BY created DESC"
    with db() as c:
        posts = c.execute(sql, args).fetchall()
        cats = [r["category"] for r in c.execute("SELECT DISTINCT category FROM posts")]
    body = f"""<form method=get><input name=q placeholder="🔍 Ara..." value="{q}"></form>
    <p>Kategori: <a href="/">tümü</a> {' '.join(f'· <a href="/?cat={x}">{x}</a>' for x in cats)}</p>"""
    if not posts:
        body += "<p>Yazı yok.</p>"
    for p in posts:
        tags = " ".join(f'<span class=tag>#{t}</span>' for t in slugtags(p["tags"]))
        body += f"""<div class=card><h2><a href="/post/{p['id']}">{p['title']}</a></h2>
        <p class=meta><span class=cat>{p['category']}</span> · {p['created']}</p>{tags}</div>"""
    return render_template_string(BASE, title="Blog", body=body)


@app.route("/post/<int:pid>")
def post(pid):
    with db() as c:
        p = c.execute("SELECT * FROM posts WHERE id=?", (pid,)).fetchone()
    if not p:
        abort(404)
    html = Markup(md.markdown(p["body"], extensions=["fenced_code", "tables"]))
    tags = " ".join(f'<span class=tag>#{t}</span>' for t in slugtags(p["tags"]))
    body = f"""<article><h1>{p['title']}</h1>
    <p class=meta><span class=cat>{p['category']}</span> · {p['created']}</p>{tags}
    <hr>{html}</article>
    <p><a href="/edit/{pid}">✏️ Düzenle</a> ·
    <a href="/delete/{pid}" onclick="return confirm('Silinsin mi?')">🗑 Sil</a></p>"""
    return render_template_string(BASE, title=p["title"], body=body)


@app.route("/new", methods=["GET", "POST"])
@app.route("/edit/<int:pid>", methods=["GET", "POST"])
def edit(pid=None):
    with db() as c:
        p = c.execute("SELECT * FROM posts WHERE id=?", (pid,)).fetchone() if pid else None
        if request.method == "POST":
            f = request.form
            if pid:
                c.execute("UPDATE posts SET title=?,body=?,category=?,tags=? WHERE id=?",
                          (f["title"], f["body"], f["category"], f["tags"], pid))
            else:
                cur = c.execute("INSERT INTO posts(title,body,category,tags) VALUES(?,?,?,?)",
                                (f["title"], f["body"], f["category"] or "Genel", f["tags"]))
                pid = cur.lastrowid
            return redirect(url_for("post", pid=pid))
    g = (lambda k: p[k] if p else "")
    body = f"""<h1>{'Düzenle' if p else 'Yeni Yazı'}</h1><form method=post>
    <input name=title placeholder=Başlık value="{g('title')}" required>
    <input name=category placeholder=Kategori value="{g('category')}">
    <input name=tags placeholder="etiketler, virgülle" value="{g('tags')}">
    <textarea name=body rows=14 placeholder="Markdown..." required>{g('body')}</textarea>
    <button>Kaydet</button></form>"""
    return render_template_string(BASE, title="Düzenle", body=body)


@app.route("/delete/<int:pid>")
def delete(pid):
    with db() as c:
        c.execute("DELETE FROM posts WHERE id=?", (pid,))
    return redirect(url_for("index"))


if __name__ == "__main__":
    init()
    app.run(debug=True, port=5000)
