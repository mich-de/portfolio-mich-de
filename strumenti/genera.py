#!/usr/bin/env python3
"""Genera le pagine statiche del sito (italiano, inglese e 404) in public/.

Il sito è una sessione di terminale: ogni sezione è un comando
(neofetch, bat, tree, ls). Niente JavaScript, niente codice lato server,
niente dipendenze npm. Per modificarlo si cambiano i testi qui sotto e si
rilancia

    python3 strumenti/genera.py
"""
import dataclasses
import datetime
import os
import re
import shutil
import sys
import unicodedata
import urllib.parse
from html import escape
from pathlib import Path

import media  # immagini e audio del diario: controllo dei formati e niente metadati
import nota  # il linguaggio del diario, accanto a questo file

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "public"
SITE = "https://mdeangelis.me"

# (nome file, link, icona Font Awesome in strumenti/icone/, classe colore, profilo, azione)
LINK_MUSICA = [
    ("spotify", "https://open.spotify.com/intl-it/artist/3OucxkLy5uqnpSEHavZbpe", "spotify", "i-spotify", "@MDEANGELIS", "ascolta"),
    ("apple_music", "https://music.apple.com/us/artist/mdeangelis/1796261710", "itunes-note", "i-apple", "@MDEANGELIS", "ascolta"),
    ("youtube_music", "https://music.youtube.com/channel/UCYJ3e3Ho1Jv2o2NhuI3JO7A", "youtube", "i-youtube", "@MDEANGELIS", "ascolta"),
    ("soundcloud", "https://soundcloud.com/mich_de", "soundcloud", "i-soundcloud", "@mich_de", "ascolta"),
    ("instagram", "https://instagram.com/mdeangelis_official", "instagram", "i-instagram", "@mdeangelis_official", "segui"),
]

MESI = {"it": "gen feb mar apr mag giu lug ago set ott nov dic".split(),
        "en": "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()}

TESTI = {
    "it": {
        "lang": "it",
        "locale": "it_IT",
        "path": "/",
        "altro": ("/en/", "EN", "en", "English"),
        "title": "MDEANGELIS | Informatica, tecnologia e musica",
        "meta": "Michele De Angelis: professionista IT, appassionato di tecnologia e AI, produttore musicale.",
        "skip": "Vai al contenuto",
        "nav_label": "Sezioni",
        "nav": [("chi-sono", "chi_sono"), ("interessi", "interessi"), ("musica", "ascolta_la_mia_musica"),
                ("/diario/2026-11-12-hello-world/", "hello_world")],
        # comando mostrato nella console quando si apre una sezione dal menu
        "salti": {"chi-sono": ("cd ~/chi_sono", "apro chi_sono.md"),
                  "interessi": ("cd ~/interessi", "apro interessi/"),
                  "musica": ("cd ~/musica", "avvio mdeangelis --play"),
                  "diario": ("cd ~/diario", "git log --oneline -3")},
        "terminale": ("./avvia --sito", ["monogramma caricato", "zero javascript",
                                         "csp: default-src 'none'", "pronto. benvenuto!"]),
        "ruolo": "Professionista IT e produttore musicale",
        "ruoli": ["Professionista IT", "Produttore musicale", "Appassionato di AI"],
        "neofetch": [
            ("Ruolo", None),
            ("Musica", "produttore, alias MDEANGELIS"),
            ("Stack", "informatica, AI, programmazione"),
            ("Lingue", "italiano, inglese"),
            ("Passioni", "viaggi, vino, filosofia"),
            ("Kernel", "curiosità"),
            ("Sito", "statico, 0 JS, 0 cookie"),
        ],
        "intro": "Appassionato di informatica, tecnologia e intelligenza artificiale. "
                 "Esploro il mondo digitale e quello reale con lo stesso entusiasmo: "
                 "musica, viaggi, cultura e conversazioni vere.",
        "cta_musica": "Ascolta la mia musica",
        "cta_chi": "Chi sono",
        "chi_titolo": "Chi sono",
        "chi_file": "chi_sono.md",
        "citazione": "La tecnologia non è solo codice: è il linguaggio con cui scriviamo il futuro.",
        "bio": [
            "Lavoro nell'informatica e vivo all'incrocio tra innovazione e creatività.",
            "Voglio capire il perché dietro ogni bit. Dall'architettura software "
            "all'intelligenza artificiale, affronto ogni problema con la curiosità "
            "di un bambino e il rigore di un ingegnere.",
            "Ma non vivo di solo codice. Trovo ispirazione nelle armonie della musica, "
            "nei colori dei viaggi lontani e in una buona conversazione davanti a un "
            "calice di vino.",
        ],
        "passioni_var": "passioni",
        "passioni": ["Sviluppo software", "AI e machine learning", "Produzione musicale",
                     "Viaggi", "Vino", "Filosofia"],
        "foto_alt": "Una ragazza tiene davanti a sé un disco con il logo MDEANGELIS",
        "badge": "visionario",
        "int_titolo": "Interessi",
        "int_intro": "quello che mi tiene curioso, dentro e fuori dallo schermo",
        "gruppi": [
            ("tecnologia", [
                ("Informatica", "Architetture software, sistemi e soluzioni nuove da esplorare."),
                ("Tecnologia", "Le ultime innovazioni, i gadget e dove sta andando il settore."),
                ("Programmazione", "Codice pulito, coding creativo e sempre un linguaggio nuovo da imparare."),
                ("Intelligenza artificiale", "Modelli linguistici, reti neurali e le domande etiche che portano con sé."),
            ]),
            ("musica_e_cultura", [
                ("Musica", "Ascolto e produzione, tra generi diversi e paesaggi sonori miei."),
                ("Cultura", "Arte, storia, cinema e ogni forma di creatività umana."),
                ("Lettura", "Libri che fanno pensare, dall'informatica alla filosofia."),
                ("Lingue", "Italiano, inglese e oltre, per capire meglio persone e culture."),
            ]),
            ("fuori_dallo_schermo", [
                ("Viaggi", "Culture, luoghi e paesaggi nuovi da collezionare."),
                ("Passeggiate", "Il miglior debugging: camminare e lasciare che le idee si sistemino."),
                ("Amici", "Le relazioni autentiche e i momenti condivisi."),
                ("Buon cibo", "Ricette di tradizione e cucine da scoprire."),
                ("Vini", "Vitigni, territori e degustazioni."),
                ("Conversazioni", "Confronti che fanno crescere e persone con storie da raccontare."),
            ]),
        ],
        "riepilogo_tree": "3 cartelle, 14 file",
        "mus_titolo": "Musica",
        "mus_intro": "produco musica come MDEANGELIS: la trovi su tutte le piattaforme",
        "in_riproduzione": "MDEANGELIS, in riproduzione ovunque",
        "totale": "totale",
        "eza_perm": "Permessi", "eza_size": "Dim", "eza_user": "Utente",
        "eza_data": "Modificato", "eza_nome": "Nome",
        "crediti": "Icone: Font Awesome Free (CC BY 4.0).",
        "caffe": "Offrimi un caffè su Revolut",
        "azioni_link": {"ascolta": "ascolta", "segui": "segui"},
        "footer": "Sito statico: nessun cookie, nessun tracciamento.",
        "nuova_scheda": "(si apre in una nuova scheda)",
        "modo": "NORMALE",
        "nav_diario": "diario",
        "dia_titolo": "Diario",
        "dia_intro": "gli ultimi post: pensieri, storie di adesso, cose del passato spiegate",
        "dia_tutto": "tutto il diario",
        "dia_nota": "",
    },
    "en": {
        "lang": "en",
        "locale": "en_US",
        "path": "/en/",
        "altro": ("/", "IT", "it", "Italiano"),
        "title": "MDEANGELIS | IT, technology and music",
        "meta": "Michele De Angelis: IT professional, technology and AI enthusiast, music producer.",
        "skip": "Skip to content",
        "nav_label": "Sections",
        "nav": [("chi-sono", "about"), ("interessi", "interests"), ("musica", "listen_to_my_music"),
                ("/en/diario/2026-11-12-hello-world/", "hello_world")],
        "salti": {"chi-sono": ("cd ~/about", "opening about_me.md"),
                  "interessi": ("cd ~/interests", "opening interests/"),
                  "musica": ("cd ~/music", "starting mdeangelis --play"),
                  "diario": ("cd ~/journal", "git log --oneline -3")},
        "terminale": ("./boot --site", ["monogram loaded", "zero javascript",
                                        "csp: default-src 'none'", "ready. welcome!"]),
        "ruolo": "IT professional and music producer",
        "ruoli": ["IT professional", "Music producer", "AI enthusiast"],
        "neofetch": [
            ("Role", None),
            ("Music", "producer, alias MDEANGELIS"),
            ("Stack", "IT, AI, programming"),
            ("Languages", "Italian, English"),
            ("Passions", "travel, wine, philosophy"),
            ("Kernel", "curiosity"),
            ("Site", "static, 0 JS, 0 cookies"),
        ],
        "intro": "Passionate about computer science, technology and artificial intelligence. "
                 "I explore the digital world and the real one with the same enthusiasm: "
                 "music, travel, culture and real conversations.",
        "cta_musica": "Listen to my music",
        "cta_chi": "About me",
        "chi_titolo": "About me",
        "chi_file": "about_me.md",
        "citazione": "Technology is not just code: it's the language we write the future with.",
        "bio": [
            "I work in IT and live where innovation meets creativity.",
            "I want to understand the why behind every bit. From software architecture "
            "to artificial intelligence, I approach every problem with a child's "
            "curiosity and an engineer's rigour.",
            "But I don't live by code alone. I find inspiration in the harmonies of music, "
            "in the colours of faraway places and in a good conversation over a glass of wine.",
        ],
        "passioni_var": "passions",
        "passioni": ["Software development", "AI and machine learning", "Music production",
                     "Travel", "Wine", "Philosophy"],
        "foto_alt": "A woman holding a record sleeve with the MDEANGELIS logo",
        "badge": "visionary",
        "int_titolo": "Interests",
        "int_intro": "what keeps me curious, on and off the screen",
        "gruppi": [
            ("technology", [
                ("Computer science", "Software architecture, systems and new solutions to explore."),
                ("Technology", "The latest innovations, gadgets and where the industry is heading."),
                ("Programming", "Clean code, creative coding and always a new language to learn."),
                ("Artificial intelligence", "Language models, neural networks and the ethical questions they raise."),
            ]),
            ("music_and_culture", [
                ("Music", "Listening and producing, across genres and soundscapes of my own."),
                ("Culture", "Art, history, cinema and every form of human creativity."),
                ("Reading", "Books that make you think, from computer science to philosophy."),
                ("Languages", "Italian, English and beyond, to better understand people and cultures."),
            ]),
            ("off_the_screen", [
                ("Travel", "New cultures, places and landscapes to collect."),
                ("Walks", "The best debugging: walking and letting ideas settle."),
                ("Friends", "Real relationships and shared moments."),
                ("Good food", "Traditional recipes and cuisines to discover."),
                ("Wine", "Grapes, terroir and tastings."),
                ("Conversations", "Exchanges that help you grow, and people with stories to tell."),
            ]),
        ],
        "riepilogo_tree": "3 directories, 14 files",
        "mus_titolo": "Music",
        "mus_intro": "I produce music as MDEANGELIS: you can find it on every platform",
        "in_riproduzione": "MDEANGELIS, now playing everywhere",
        "totale": "total",
        "eza_perm": "Permissions", "eza_size": "Size", "eza_user": "User",
        "eza_data": "Date Modified", "eza_nome": "Name",
        "crediti": "Icons: Font Awesome Free (CC BY 4.0).",
        "caffe": "Buy me a coffee on Revolut",
        "azioni_link": {"ascolta": "listen", "segui": "follow"},
        "footer": "Static site: no cookies, no tracking.",
        "nuova_scheda": "(opens in a new tab)",
        "modo": "NORMAL",
        "nav_diario": "journal",
        "dia_titolo": "Journal",
        "dia_intro": "latest posts: thoughts, stories from today, how things used to work",
        "dia_tutto": "the whole journal",
        "dia_nota": " (in Italian)",
    },
}

ESTERNO = 'rel="noopener noreferrer external" target="_blank"'


def e(s: str) -> str:
    return escape(s, quote=True)


def slug(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


# ---------- Monogramma vettoriale (ricalcato dal logo) ----------

_righe = (Path(__file__).with_name("monogramma.txt")).read_text().splitlines()
_W, _H = eval(_righe[0])
_TRATTI = [r.split("\t") for r in _righe[1:]]


def monogramma(classe: str) -> str:
    tratti = "".join(
        f'<path class="t-{nome}" pathLength="1" d="{d}"/>' for nome, d in _TRATTI)
    return (f'<svg class="{classe}" viewBox="0 0 {_W} {_H}" aria-hidden="true" '
            f'focusable="false">{tratti}</svg>')


# ---------- Icone delle piattaforme (Font Awesome Free, CC BY 4.0) ----------

def icona(nome: str, classe: str) -> str:
    svg = (Path(__file__).with_name("icone") / f"{nome}.svg").read_text().strip()
    return svg.replace("<svg ", f'<svg class="ico {classe}" aria-hidden="true" focusable="false" ', 1)


# ---------- Marchio: come nel logo, MDE pieno e ANGELIS sottile ----------

MARCHIO = ('<span class="m-scrive"><span class="m-forte">MDE</span>'
           '<span class="m-leggero">ANGELIS</span></span>'
           '<span class="m-cursore" aria-hidden="true"></span>')


# nomi più corti per il menu su telefono (dove il menu deve stare tutto in una riga)
NAV_CORTI = {
    "it": {"musica": "musica", "/diario/2026-11-12-hello-world/": "hello"},
    "en": {"musica": "music", "/en/diario/2026-11-12-hello-world/": "hello"},
}


def voce_nav(a: str, n: str, lingua: str, href: str) -> str:
    corto = NAV_CORTI.get(lingua, {}).get(a)
    testo = e(n)
    if corto:
        testo = (f'<span class="lungo">{e(n)}</span>'
                 f'<span class="corto" aria-hidden="true">{e(corto)}</span>')
    return (f'        <li><a href="{href}"><span class="n" aria-hidden="true">cd ~/</span>'
            f'{testo}</a></li>')


def salto(t: dict, sezione: str) -> str:
    """Console che 'esegue' il comando quando si arriva alla sezione dal menu (solo CSS, :target)."""
    cmd, log = t["salti"][sezione]
    return (f'<div class="salto" aria-hidden="true"><div class="salto-term">'
            f'<div class="term-barra"><i></i><i></i><i></i><span>mdeangelis — zsh</span></div>'
            f'<div class="salto-corpo">'
            f'<p><span class="term-prompt">m@deangelis:~$</span> <span class="salto-scrive">{e(cmd)}</span></p>'
            f'<p class="salto-log"><span class="term-ok">[ ok ]</span> {e(log)}</p>'
            f'<p class="salto-avanza"><span class="salto-barra"></span><span class="salto-pct"></span></p>'
            f'</div></div></div>')


def prompt(cmd: str, cwd: str = "~") -> str:
    return (f'<p class="cmd" aria-hidden="true"><span class="ps1">m@deangelis</span>'
            f'<span class="ps-sep">:</span><span class="cwd">{e(cwd)}</span>'
            f'<span class="ps-sep">$</span> {cmd}</p>')


# ---------- Pagina ----------

def pagina(t: dict, note=()) -> str:
    p = "../" if t["lang"] == "en" else ""
    altro_href, altro_breve, altro_lang, altro_nome = t["altro"]

    nav = "\n".join(
        voce_nav(a, n, t["lang"], a if a.startswith("/") else "#" + a)
        for a, n in t["nav"])

    righe_term = "\n".join(
        f'        <p class="term-log l{i}"><span class="term-ok">[ ok ]</span> {e(r)}</p>'
        for i, r in enumerate(t["terminale"][1], 1))

    ruoli = "".join(f"<span>{e(r)}</span>" for r in t["ruoli"] + t["ruoli"][:1])
    info = []
    for k, v in t["neofetch"]:
        chiave = f'<span class="k">{e(k)}</span><span class="dp">: </span>'
        if v is None:
            valore = (f'<span class="visivamente-nascosto">{e(t["ruolo"])}</span>'
                      f'<span class="ruota" aria-hidden="true"><span class="ruota-in">{ruoli}</span></span>')
        else:
            valore = f"<span>{e(v)}</span>"
        info.append(f'            <li>{chiave}{valore}</li>')
    info = "\n".join(info)

    # bat chi_sono.md: ogni elemento è una riga numerata
    md = [f'<p class="md-quote"><span class="md-seg" aria-hidden="true">&gt; </span>{e(t["citazione"])}</p>',
          '<p class="md-vuota" aria-hidden="true"></p>']
    md += [f"<p>{e(x)}</p>" for x in t["bio"]]
    md.append('<p class="md-vuota" aria-hidden="true"></p>')
    md.append('<p class="md-code" aria-hidden="true"><span class="sx-k">```</span><span class="sx-c">js</span></p>')
    md.append(f'<p class="md-code"><span class="sx-k">const</span> <span class="sx-v">{e(t["passioni_var"])}</span> <span class="sx-p">= [</span></p>')
    for i, x in enumerate(t["passioni"]):
        virgola = "," if i < len(t["passioni"]) - 1 else ""
        md.append(f'<p class="md-code md-ind"><span class="sx-s">"{e(x)}"</span><span class="sx-p">{virgola}</span></p>')
    md.append('<p class="md-code"><span class="sx-p">];</span></p>')
    md.append('<p class="md-code" aria-hidden="true"><span class="sx-k">```</span></p>')
    md = "\n".join(f"            {x}" for x in md)

    # tree ~/interessi
    tree = [f'<li class="tr-radice"><span class="tr-nome">~/{e(slug(t["int_titolo"]))}</span>'
            f' <span class="tr-com"># {e(t["int_intro"])}</span></li>']
    gruppi = t["gruppi"]
    for gi, (cartella, voci) in enumerate(gruppi):
        ultimo_g = gi == len(gruppi) - 1
        tree.append(f'<li class="tr-dir"><span class="tr-pre" aria-hidden="true">{"└── " if ultimo_g else "├── "}</span>'
                    f'<span class="tr-nome">{e(cartella)}/</span></li>')
        cont_g = "    " if ultimo_g else "│   "
        for ii, (nome, desc) in enumerate(voci):
            ultimo_i = ii == len(voci) - 1
            pre = cont_g + ("└── " if ultimo_i else "├── ")
            cont = cont_g + ("    " if ultimo_i else "│   ")
            tree.append(
                f'<li class="tr-file"><span class="tr-pre" aria-hidden="true">{pre}</span>'
                f'<span class="tr-nome">{e(slug(nome))}</span>'
                f'<span class="tr-cont" aria-hidden="true">{chr(10).join([cont] * 12)}</span>'
                f'<span class="tr-com"><span aria-hidden="true"># </span>{e(desc)}</span></li>')
    tree.append(f'<li class="tr-fine" aria-hidden="true">{e(t["riepilogo_tree"])}</li>')
    tree = "\n".join(f"        {x}" for x in tree)

    # eza -l --icons ~/musica: ogni piattaforma è un link simbolico con la sua icona
    oggi = datetime.date.today()
    data = f"{oggi.day:2d} {MESI[t['lang']][oggi.month - 1]}"
    perm = "".join(
        f'<b class="p-{c if c != "-" else "n"}">{c}</b>' for c in "lrwxrwxrwx")
    ls = []
    for nome, url, file_icona, classe, profilo, azione in LINK_MUSICA:
        ls.append(
            f'        <li><a class="ls-riga" href="{e(url)}" {ESTERNO}>'
            f'<span class="ls-perm" aria-hidden="true">{perm}</span>'
            f'<span class="ls-size" aria-hidden="true">-</span>'
            f'<span class="ls-user" aria-hidden="true">mde</span>'
            f'<span class="ls-data" aria-hidden="true">{e(data)}</span>'
            f'<span class="ls-ico">{icona(file_icona, classe)}</span>'
            f'<span class="ls-nome">{e(nome)}</span>'
            f'<span class="ls-freccia" aria-hidden="true">-&gt;</span>'
            f'<span class="ls-url">{e(profilo)}</span>'
            f'<span class="ls-azione" aria-hidden="true">{e(t["azioni_link"][azione])} ↗</span>'
            f'<span class="visivamente-nascosto"> {e(t["nuova_scheda"])}</span></a></li>')
    ls = "\n".join(ls)
    barre = "".join(f'<i class="b{i}"></i>' for i in range(1, 25))
    sezione_diario = blocco_diario(t, note)

    return f"""<!doctype html>
<html lang="{t["lang"]}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{e(t["title"])}</title>
  <meta name="description" content="{e(t["meta"])}">
  <meta name="referrer" content="no-referrer">
  <meta name="theme-color" content="#14181e">
  <meta name="color-scheme" content="dark">
  <link rel="canonical" href="{SITE}{t["path"]}">
  <link rel="alternate" hreflang="it" href="{SITE}/">
  <link rel="alternate" hreflang="en" href="{SITE}/en/">
  <link rel="alternate" hreflang="x-default" href="{SITE}/">
  <link rel="icon" href="{p}img/icona.png" type="image/png">
  <link rel="apple-touch-icon" href="{p}img/icona.png">
  <link rel="preload" href="{p}fonts/jetbrains-mono.woff2" as="font" type="font/woff2" crossorigin>
  <link rel="stylesheet" href="{p}stile.css">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="MDEANGELIS">
  <meta property="og:locale" content="{t["locale"]}">
  <meta property="og:title" content="{e(t["title"])}">
  <meta property="og:description" content="{e(t["meta"])}">
  <meta property="og:url" content="{SITE}{t["path"]}">
  <meta property="og:image" content="{SITE}/img/og.jpg">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta name="twitter:card" content="summary_large_image">
</head>
<body>
  <div class="sipario" aria-hidden="true" hidden>
    {monogramma("sipario-mono")}
    <div class="term">
      <div class="term-barra"><i></i><i></i><i></i><span>mdeangelis — zsh</span></div>
      <div class="term-corpo">
        <p class="term-cmd"><span class="term-prompt">m@deangelis:~$</span> <span class="term-scrive">{e(t["terminale"][0])}</span></p>
{righe_term}
      </div>
    </div>
  </div>
  <a class="salta" href="#contenuto">{e(t["skip"])}</a>

  <header class="barra">
    <a class="barra-casa" href="{t["path"]}" aria-label="MDEANGELIS">
      <img src="{p}img/icona.png" alt="" width="28" height="28">
      <span class="barra-sessione" aria-hidden="true">[mde] 0:zsh</span>
    </a>
    <nav aria-label="{e(t["nav_label"])}">
      <input type="checkbox" id="menu-barra" class="barra-check" aria-label="{e(t["nav_label"])}">
      <label for="menu-barra" class="barra-etichetta" title="menu"><span class="hamb" aria-hidden="true"></span></label>
      <ul class="barra-voci">
{nav}
        <li><a href="{diario_di(t["lang"])}"><span class="n" aria-hidden="true">cd ~/</span>{e(t["nav_diario"])}</a></li>
      </ul>
    </nav>
    <a class="barra-lingua" href="{altro_href}" hreflang="{altro_lang}" lang="{altro_lang}" aria-label="{e(altro_nome)}">{altro_breve}</a>
  </header>

  <main id="contenuto">
    <section class="eroe" aria-labelledby="t-eroe">
      <h1 id="t-eroe" class="marchio">{MARCHIO}</h1>

      {prompt("neofetch")}
      <div class="neofetch">
        <div class="neo-logo">{monogramma("mono")}</div>
        <div class="neo-info">
          <p class="neo-utente"><span class="k">michele</span>@<span class="k">mdeangelis</span></p>
          <p class="neo-riga" aria-hidden="true">------------------</p>
          <ul>
{info}
          </ul>
          <p class="neo-colori" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i></p>
        </div>
      </div>

      <p class="commento intro"><span aria-hidden="true"># </span>{e(t["intro"])}</p>
      <p class="azioni">
        <a class="bottone" href="#musica"><span aria-hidden="true">▶ </span>{e(t["cta_musica"])}</a>
        <a class="bottone bottone-linea" href="#chi-sono"><span aria-hidden="true">cd </span>{e(t["cta_chi"])}</a>
      </p>
    </section>

    <section class="blocco" id="chi-sono" aria-labelledby="t-chi">
      {salto(t, "chi-sono")}
      <h2 id="t-chi" class="titolo"><span class="hash" aria-hidden="true">## </span>{e(t["chi_titolo"])}</h2>
      {prompt("bat " + e(t["chi_file"]))}
      <div class="chi">
        <div class="bat">
          <p class="bat-testa" aria-hidden="true"><span class="bat-g"></span><span>File: <b>{e(t["chi_file"])}</b></span></p>
          <div class="bat-corpo">
{md}
          </div>
        </div>
        <figure class="finestra ritratto">
          <figcaption class="fin-barra"><i></i><i></i><i></i><span>ritratto.webp</span></figcaption>
          <img src="{p}img/ritratto-880.webp" srcset="{p}img/ritratto-480.webp 480w, {p}img/ritratto-880.webp 880w" sizes="(max-width: 52rem) 92vw, 26rem" alt="{e(t["foto_alt"])}" width="880" height="880" loading="lazy" decoding="async">
          <p class="fin-stato"><span>880x880 webp</span><span class="tag">--{e(t["badge"])}</span></p>
        </figure>
      </div>
    </section>

    <section class="blocco" id="interessi" aria-labelledby="t-int">
      {salto(t, "interessi")}
      <h2 id="t-int" class="titolo"><span class="hash" aria-hidden="true">## </span>{e(t["int_titolo"])}</h2>
      {prompt("tree ~/" + e(slug(t["int_titolo"])))}
      <ul class="tree">
{tree}
      </ul>
    </section>

    <section class="blocco" id="musica" aria-labelledby="t-mus">
      {salto(t, "musica")}
      <h2 id="t-mus" class="titolo"><span class="hash" aria-hidden="true">## </span>{e(t["mus_titolo"])}</h2>
      {prompt("mdeangelis --play")}
      <div class="player" aria-hidden="true">
        <div class="eq">{barre}</div>
        <p class="player-titolo">♪ {e(t["in_riproduzione"])}</p>
      </div>
      <p class="commento"><span aria-hidden="true"># </span>{e(t["mus_intro"])}</p>
      {prompt("eza -l --icons --header ~/" + e(slug(t["mus_titolo"])))}
      <p class="ls-testa" aria-hidden="true"><span>{e(t["eza_perm"])}</span><span>{e(t["eza_size"])}</span><span>{e(t["eza_user"])}</span><span>{e(t["eza_data"])}</span><span></span><span>{e(t["eza_nome"])}</span></p>
      <ul class="ls">
{ls}
      </ul>
    </section>
{sezione_diario}
    {prompt('<span class="cursore"></span>')}
  </main>

  <footer class="stato">
    <p class="stato-riga" aria-hidden="true">
      <span class="stato-modo">{e(t["modo"])}</span>
      <span class="stato-file">~/mdeangelis/index.html</span>
      <span class="stato-info">html+css  0 js  utf-8</span>
      <span class="stato-pos">100%</span>
    </p>
    <p class="stato-note">© 2026 Michele De Angelis. {e(t["footer"])}
      <a href="https://fontawesome.com/license/free" {ESTERNO}>{e(t["crediti"])}<span class="visivamente-nascosto"> {e(t["nuova_scheda"])}</span></a>
      <a href="https://revolut.me/micdeangelis" {ESTERNO}>{e(t["caffe"])}<span class="visivamente-nascosto"> {e(t["nuova_scheda"])}</span></a>
      <a href="{altro_href}" hreflang="{altro_lang}" lang="{altro_lang}">{e(altro_nome)}</a></p>
  </footer>
</body>
</html>
"""


def pagina_404() -> str:
    return f"""<!doctype html>
<html lang="it">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>404 | MDEANGELIS</title>
  <meta name="robots" content="noindex">
  <meta name="referrer" content="no-referrer">
  <meta name="theme-color" content="#14181e">
  <meta name="color-scheme" content="dark">
  <link rel="icon" href="/img/icona.png" type="image/png">
  <link rel="stylesheet" href="/stile.css">
</head>
<body>
  <main class="errore">
    <p class="marchio">{MARCHIO}</p>
    {prompt("cd ./pagina-richiesta")}
    <h1 class="errore-msg">bash: cd: pagina-richiesta: File o directory non esistente</h1>
    <p class="commento" lang="en"><span aria-hidden="true"># </span>404: this page doesn't exist.</p>
    {prompt('cd ~ <span class="cursore"></span>')}
    <p class="azioni">
      <a class="bottone" href="/">Torna alla home</a>
      <a class="bottone bottone-linea" href="/en/" hreflang="en" lang="en">English home</a>
    </p>
  </main>
</body>
</html>
"""


# ---------- Diario: post scritti in Nota (vedi strumenti/nota.py) ----------
#
# diario/AAAA-MM-GG-titolo.nota     ->  /diario/AAAA-MM-GG-titolo/
# diario/AAAA-MM-GG-titolo.en.nota  ->  /en/diario/AAAA-MM-GG-titolo/  (traduzione, facoltativa)
# L'indice è un "git log", ogni post un "git show", i tipi sono rami.

DIARIO = ROOT / "diario"
AUTORE = "Michele De Angelis"
DIARIO_INTRO = "pensieri del giorno, storie di adesso e cose del passato spiegate da un nerd."

# Tutti i testi del diario nelle due lingue. Ramo = tipo di post (stesso ordine nelle due lingue).
DIA = {
    "it": {
        "lingua": "it", "locale": "it_IT", "base": "/diario/", "casa": "/",
        "nome": "Diario", "intro": DIARIO_INTRO,
        "giorni": "lun mar mer gio ven sab dom".split(),
        "giorni_lunghi": "lunedì martedì mercoledì giovedì venerdì sabato domenica".split(),
        "mesi_lunghi": ("gennaio febbraio marzo aprile maggio giugno luglio agosto "
                        "settembre ottobre novembre dicembre").split(),
        "rami": {"pensiero": ("pensieri", "pensieri del giorno"),
                 "cronaca": ("cronache", "storie che stanno succedendo adesso"),
                 "passato": ("passato", "come funzionavano le cose una volta")},
        "tutto": "tutto", "min_lettura": "min di lettura", "leggi": "leggi l'articolo",
        "successivo": "successivo", "precedente": "precedente", "ore": ", ore ",
        "ramo": "Ramo:", "lettura": "Lettura:", "tag": "Tag:",
        "avviso_bozza": "[bozza] questo post non è pubblicato: lo vedi solo nell'anteprima.",
        "ramo_vuoto": "fatal: il ramo '{}' non ha ancora commit",
        "ramo_vuoto2": "niente qui per ora: torna presto.",
        "vuoto": "fatal: il tuo branch corrente 'main' non ha ancora commit",
        "vuoto2": "il diario è appena nato: il primo post è in arrivo.",
        "commit_tag": "{} commit con #{}", "commit_ramo": "{} commit su {}", "commit_main": "{} commit, ramo main",
        "intro_tag": "tutti i post con il tag #{}: {}.",
        "descr": "Il diario di Michele De Angelis: ",
        "descr_tag": "I post con il tag #{} dal diario di Michele De Angelis.",
        "descr_ramo": "{}, dal diario di Michele De Angelis.",
        "tag_titolo": "Tag", "tag_descr": "Tutti gli argomenti del diario di Michele De Angelis.",
        "tag_intro": "gli argomenti del diario: tocca un tag per vedere i post.",
        "tag_nessuno": "ancora nessun tag.", "tag_n": "{} tag",
        "parole": "{} parole, ~{} min",
        "a_tipi": "Tipi di post", "a_argomenti": "Argomenti", "a_tag_post": "Tag di questo post",
        "a_simili": "Post simili", "a_altri": "Altri post",
        "feed": "Diario di MDEANGELIS", "feed_link": "feed atom",
        "altra": "Read in English", "altra_lingua": "en",
        "skip": "Vai al contenuto", "nav_label": "Sezioni", "condividi": "Condividi", "dettagli": "dettagli del commit",
    },
    "en": {
        "lingua": "en", "locale": "en_US", "base": "/en/diario/", "casa": "/en/",
        "nome": "Journal",
        "intro": "thoughts of the day, stories from right now and how things used to work, explained by a nerd.",
        "giorni": "Mon Tue Wed Thu Fri Sat Sun".split(),
        "giorni_lunghi": "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split(),
        "mesi_lunghi": ("January February March April May June July August "
                        "September October November December").split(),
        "rami": {"pensiero": ("thoughts", "thoughts of the day"),
                 "cronaca": ("stories", "stories happening right now"),
                 "passato": ("past", "how things used to work")},
        "tutto": "everything", "min_lettura": "min read", "leggi": "read the article",
        "successivo": "newer", "precedente": "older", "ore": ", ",
        "ramo": "Branch:", "lettura": "Reading:", "tag": "Tags:",
        "avviso_bozza": "[draft] this post is not published: you only see it in the preview.",
        "ramo_vuoto": "fatal: branch '{}' has no commits yet",
        "ramo_vuoto2": "nothing here yet: come back soon.",
        "vuoto": "fatal: your current branch 'main' does not have any commits yet",
        "vuoto2": "no posts translated into English yet: the Italian journal is at /diario/.",
        "commit_tag": "{} commits with #{}", "commit_ramo": "{} commits on {}", "commit_main": "{} commits, branch main",
        "intro_tag": "all posts tagged #{}: {}.",
        "descr": "Michele De Angelis's journal: ",
        "descr_tag": "Posts tagged #{} from Michele De Angelis's journal.",
        "descr_ramo": "{}, from Michele De Angelis's journal.",
        "tag_titolo": "Tags", "tag_descr": "All the topics of Michele De Angelis's journal.",
        "tag_intro": "the topics of the journal: tap a tag to see its posts.",
        "tag_nessuno": "no tags yet.", "tag_n": "{} tags",
        "parole": "{} words, ~{} min",
        "a_tipi": "Post types", "a_argomenti": "Topics", "a_tag_post": "Tags of this post",
        "a_simili": "Similar posts", "a_altri": "More posts",
        "feed": "MDEANGELIS's journal", "feed_link": "atom feed",
        "altra": "Read in Italian", "altra_lingua": "it",
        "skip": "Skip to content", "nav_label": "Sections", "condividi": "Share", "dettagli": "commit details",
    },
}
# compatibilità: i nomi usati altrove e nei test
RAMI = DIA["it"]["rami"]
RAMI_DESCR = {r: d for r, d in RAMI.values()}


def cartella(lingua: str) -> str:
    """La cartella del diario nel menu di quella lingua: ~/diario oppure ~/journal."""
    return "~/" + TESTI[lingua]["nav_diario"]


def data_breve(d: datetime.date, lingua: str = "it") -> str:
    return f"{DIA[lingua]['giorni'][d.weekday()]} {d.day} {MESI[lingua][d.month - 1]} {d.year}"


def data_lunga(d: datetime.date, lingua: str = "it") -> str:
    D = DIA[lingua]
    return f"{D['giorni_lunghi'][d.weekday()]} {d.day} {D['mesi_lunghi'][d.month - 1]} {d.year}"


MEDIA = {}   # nome -> media.Media, riempito da carica_diario
TRADUZIONI = {}   # slug -> traduzione inglese, riempito da main
TAG_LINGUA = {"it": set(), "en": set()}   # tag che hanno una pagina in ciascuna lingua


def diario_di(lingua: str) -> str:
    """Dove porta "diario" da una pagina in questa lingua: l'inglese solo se c'è qualcosa da leggere."""
    return DIA["en"]["base"] if lingua == "en" and TRADUZIONI else DIA["it"]["base"]


def carica_media(errori: list) -> dict:
    cartella = DIARIO / "media"
    trovati = {}
    if not cartella.is_dir():
        return trovati
    for f in sorted(cartella.iterdir()):
        if f.name.startswith("."):
            continue
        if not f.is_file():
            errori.append(f"diario/media/{f.name}: niente sottocartelle in diario/media/")
            continue
        try:
            trovati[f.name] = media.prepara(f.name, f.read_bytes())
        except media.ErroreMedia as err:
            errori.append(str(err))
    return trovati


def controlla_diario(note: list) -> list:
    """Le regole tra post diversi (le stesse le applica l'editor prima di salvare).

    - un link a un altro post deve portare a un post che esiste, e che sia pubblicato
      se è pubblicato chi lo cita;
    - una traduzione .en.nota ha bisogno del post italiano, e può essere pubblicata
      solo se lo è anche lui."""
    errori = []
    it = {n.slug: n for n in note if n.lingua == "it"}
    for n in note:
        if n.lingua == "en":
            if n.slug not in it:
                errori.append(f"diario/{n.file}:1: manca il post italiano {n.slug}.nota di cui questa è la traduzione")
                continue
            if it[n.slug].bozza and not n.bozza:
                errori.append(f"diario/{n.file}:1: il post italiano è ancora una bozza: "
                              "pubblica prima quello (o lascia bozza: si anche qui)")
        for altro, riga in n.collegamenti:
            if altro not in it:
                errori.append(f"diario/{n.file}:{riga}: il post {altro} non esiste")
            elif it[altro].bozza and not n.bozza:
                errori.append(f"diario/{n.file}:{riga}: il post {altro} è ancora una bozza")
    return errori


def completa_traduzione(en, it):
    """Quello che la traduzione non dice lo prende dal post italiano: ora, tag, copertina."""
    cambi = {}
    if not en.ora and it.ora:
        cambi["ora"] = it.ora
    if not en.tag and it.tag:
        cambi["tag"] = it.tag
    if not en.copertina and it.copertina:
        cambi["copertina"] = it.copertina
        cambi["media"] = tuple(dict.fromkeys(en.media + (it.copertina,)))
    return dataclasses.replace(en, **cambi) if cambi else en


def carica_diario(bozze: bool) -> tuple:
    """Legge tutti i post: (italiani, traduzioni inglesi). Un solo errore ferma tutto."""
    if not DIARIO.is_dir():
        return [], []
    errori = []
    MEDIA.clear()
    MEDIA.update(carica_media(errori))
    info = {k: (m.tipo, m.larghezza, m.altezza) for k, m in MEDIA.items()}
    note = []
    for f in sorted(DIARIO.iterdir()):
        if f.name.startswith(".") or f.suffix == ".md" or f.name == "media":
            continue  # appunti, guida e cartella dei media
        if not f.is_file() or f.suffix != ".nota":
            errori.append(f"diario/{f.name}: qui vanno solo file .nota (o .md per gli appunti)")
            continue
        try:
            note.append(nota.leggi(f.name, f.read_text(encoding="utf-8"), info))
        except UnicodeDecodeError:
            errori.append(f"diario/{f.name}: il file deve essere salvato in UTF-8")
        except nota.ErroreNota as err:
            errori.append(f"diario/{err}")
    errori += controlla_diario(note)
    if errori:
        sys.exit("Errori nel diario, non ho pubblicato niente:\n  " + "\n  ".join(errori))
    if not bozze:
        note = [n for n in note if not n.bozza]
    it = {n.slug: n for n in note if n.lingua == "it"}
    en = [completa_traduzione(n, it[n.slug]) for n in note if n.lingua == "en" and n.slug in it]
    return ordina(list(it.values())), ordina(en)


def ordina(note: list) -> list:
    """Dal più nuovo al più vecchio: data, poi ora (chi non ha l'ora va a inizio giornata)."""
    return sorted(note, key=lambda n: (n.data, n.ora, n.slug), reverse=True)


def fuso_roma(d: datetime.date) -> str:
    """+02:00 con l'ora legale (dall'ultima domenica di marzo all'ultima di ottobre), se no +01:00."""
    def ultima_domenica(mese):
        giorno = datetime.date(d.year, mese, 31)
        return giorno - datetime.timedelta(days=(giorno.weekday() + 1) % 7)
    return "+02:00" if ultima_domenica(3) <= d < ultima_domenica(10) else "+01:00"


def istante(n) -> str:
    """Data e ora del post in formato ISO 8601 (per <time> e per il feed)."""
    if not n.ora:
        return n.data.isoformat()
    return f"{n.data.isoformat()}T{n.ora}:00{fuso_roma(n.data)}"


def indirizzo(n) -> str:
    """/diario/<slug>/ per i post italiani, /en/diario/<slug>/ per le traduzioni."""
    return DIA[n.lingua]["base"] + (n.slug_url or n.slug) + "/"


def html_post(n) -> str:
    """Nelle traduzioni i link ad altri post vanno alla loro versione inglese, se c'è."""
    if n.lingua != "en":
        return n.html
    out = n.html
    for altro, _ in n.collegamenti:
        if altro in TRADUZIONI:
            out = out.replace(f'href="/diario/{altro}/',
                              f'href="/en/diario/{TRADUZIONI[altro].slug_url or altro}/')
    return out


def apertura(cmd: str, log: str) -> str:
    """Console che si apre al caricamento della pagina, come quella del menu."""
    return salto({"salti": {"x": (cmd, log)}}, "x").replace('class="salto"', 'class="salto salto-subito"', 1)


def testa(titolo: str, descrizione: str, percorso: str, og_tipo: str = "website",
          noindex: bool = False, extra: str = "", immagine: tuple = ("/img/og.jpg", 1200, 630),
          lingua: str = "it", alternative: dict = None) -> str:
    """alternative: {lingua: percorso} della stessa pagina nelle due lingue (hreflang)."""
    D = DIA[lingua]
    img, img_w, img_h = immagine
    robots = '\n  <meta name="robots" content="noindex">' if noindex else ""
    alt = ""
    if alternative and len(alternative) > 1:
        alt = "".join(f'\n  <link rel="alternate" hreflang="{l}" href="{SITE}{alternative[l]}">'
                      for l in nota.LINGUE if l in alternative)
        alt += f'\n  <link rel="alternate" hreflang="x-default" href="{SITE}{alternative.get("it", percorso)}">'
    return f"""<!doctype html>
<html lang="{lingua}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{e(titolo)}</title>
  <meta name="description" content="{e(descrizione)}">
  <meta name="referrer" content="no-referrer">
  <meta name="theme-color" content="#14181e">
  <meta name="color-scheme" content="dark">{robots}
  <link rel="canonical" href="{SITE}{percorso}">{alt}
  <link rel="alternate" type="application/atom+xml" title="{e(D["feed"])}" href="{D["base"]}feed.xml">
  <link rel="icon" href="/img/icona.png" type="image/png">
  <link rel="apple-touch-icon" href="/img/icona.png">
  <link rel="preload" href="/fonts/jetbrains-mono.woff2" as="font" type="font/woff2" crossorigin>
  <link rel="stylesheet" href="/stile.css">
  <meta property="og:type" content="{og_tipo}">
  <meta property="og:site_name" content="MDEANGELIS">
  <meta property="og:locale" content="{D["locale"]}">
  <meta property="og:title" content="{e(titolo)}">
  <meta property="og:description" content="{e(descrizione)}">
  <meta property="og:url" content="{SITE}{percorso}">
  <meta property="og:image" content="{SITE}{img}">
  <meta property="og:image:width" content="{img_w}">
  <meta property="og:image:height" content="{img_h}">
  <meta name="twitter:card" content="summary_large_image">{extra}
</head>"""


def barra_diario(corrente: str, lingua: str = "it", altra: str = "") -> str:
    """altra: indirizzo della stessa pagina nell'altra lingua (se c'è)."""
    t, D = TESTI[lingua], DIA[lingua]
    voci = "\n".join(
        voce_nav(a, n, lingua, a if a.startswith("/") else D["casa"] + "#" + a)
        for a, n in t["nav"])
    lingua_link = ""
    if altra:
        l2 = D["altra_lingua"]
        nome2 = TESTI[l2]["altro"][3] if l2 == "it" else "English"
        lingua_link = (f'<a class="barra-lingua" href="{altra}" hreflang="{l2}" lang="{l2}" '
                       f'aria-label="{e(nome2)}">{l2.upper()}</a>')
    # "diario" nella pagina dell'indice non porta altrove: torna in cima alla lista
    diario_href = "#contenuto" if corrente == "page" else D["base"]
    return f"""  <a class="salta" href="#contenuto">{e(t["skip"])}</a>

  <header class="barra">
    <a class="barra-casa" href="{D["casa"]}" aria-label="MDEANGELIS, home">
      <img src="/img/icona.png" alt="" width="28" height="28">
      <span class="barra-sessione" aria-hidden="true">[mde] {len(t["nav"]) + 1}:{e(t["nav_diario"])}</span>
    </a>
    <nav aria-label="{e(t["nav_label"])}">
      <input type="checkbox" id="menu-barra" class="barra-check" aria-label="{e(t["nav_label"])}">
      <label for="menu-barra" class="barra-etichetta" title="menu"><span class="hamb" aria-hidden="true"></span></label>
      <ul class="barra-voci">
{voci}
        <li><a class="barra-qui" href="{diario_href}" aria-current="{corrente}"><span class="n" aria-hidden="true">cd ~/</span>{e(t["nav_diario"])}</a></li>
      </ul>
    </nav>
    {lingua_link}
  </header>"""


def piede_diario(file: str, lingua: str = "it") -> str:
    t, D = TESTI[lingua], DIA[lingua]
    return f"""  <footer class="stato">
    <p class="stato-riga" aria-hidden="true">
      <span class="stato-modo">{e(t["modo"])}</span>
      <span class="stato-file">~/mdeangelis/{e(file)}</span>
      <span class="stato-info">nota v{nota.VERSIONE}  0 js  utf-8</span>
      <span class="stato-pos">100%</span>
    </p>
    <p class="stato-note">© 2026 Michele De Angelis. {e(t["footer"])}
      <a href="{D["base"]}feed.xml">{e(D["feed_link"])}</a>
      <a href="https://revolut.me/micdeangelis" {ESTERNO}>{e(t["caffe"])}<span class="visivamente-nascosto"> {e(t["nuova_scheda"])}</span></a>
      <a href="{D["casa"]}">home</a></p>
  </footer>"""


def riferimenti(n, primo: bool) -> str:
    D = DIA[n.lingua]
    ramo = D["rami"][n.tipo][0]
    refs = ['<span class="ref-head">HEAD -&gt; main</span>'] if primo else []
    refs.append(f'<a class="ref-ramo" href="{D["base"]}{ramo}/">{ramo}</a>')
    refs += [f'<a class="ref-tag" href="{D["base"]}tag/{x}/">tag: {e(x)}</a>' for x in n.tag]
    bozza = f' <span class="ref-bozza">[{"bozza" if n.lingua == "it" else "draft"}]</span>' if n.bozza else ""
    return '<span class="log-ref">(' + ", ".join(refs) + ")</span>" + bozza


def voce_log(n, primo: bool) -> str:
    """Un commit del log: intestazione git e, sotto, la scheda cliccabile del post."""
    D = DIA[n.lingua]
    miniatura = ""
    if n.copertina:
        c = MEDIA[n.copertina]
        miniatura = (f'\n            <img class="log-mini" src="{e(nota.PERCORSO_MEDIA + c.nome)}" alt="" '
                     f'width="{c.larghezza}" height="{c.altezza}" loading="lazy" decoding="async">')
    badge = ""
    if n.lingua == "it" and n.slug in TRADUZIONI:
        badge = ' <span class="log-lingue" title="Disponibile anche in inglese">IT · EN</span>'
    elif n.lingua == "en":
        badge = ' <span class="log-lingue" title="Also available in Italian">EN · IT</span>'
    return f"""        <li class="log-voce">
          <p class="log-commit"><span class="log-parola" aria-hidden="true">commit </span><span class="log-hash" aria-hidden="true">{n.hash[:7]}</span> {riferimenti(n, primo)}</p>
          <p class="log-meta"><span class="log-chiave" aria-hidden="true">Date:   </span><time datetime="{istante(n)}">{data_breve(n.data, n.lingua)}{" " + n.ora if n.ora else ""}</time>, {n.minuti} {D["min_lettura"]}{badge}</p>
          <article class="log-scheda{" con-mini" if n.copertina else ""}">
            <div class="log-testo">
              <h2 class="log-titolo"><a href="{indirizzo(n)}">{e(n.titolo)}</a></h2>
              <p class="log-sommario">{e(n.sommario)}</p>
              <p class="log-apri" aria-hidden="true"><span class="log-cmd">$ git show {n.hash[:7]}</span><span class="log-leggi">{e(D["leggi"])} <span class="log-freccia">-&gt;</span></span></p>
            </div>{miniatura}
          </article>
        </li>"""


def conta_tag(note: list) -> list:
    """[(tag, quanti post)] dal più usato; a parità, in ordine alfabetico."""
    conti = {}
    for n in note:
        for x in n.tag:
            conti[x] = conti.get(x, 0) + 1
    return sorted(conti.items(), key=lambda c: (-c[1], c[0]))


def lista_tag(tag_e_conti, corrente: str = "", conta: bool = True, lingua: str = "it") -> str:
    """I tag come etichette cliccabili, in stile `git tag -l`."""
    voci = []
    for x, quanti in tag_e_conti:
        attivo = ' aria-current="page"' if x == corrente else ""
        numero = f' <span class="tag-conta">{quanti}</span>' if conta else ""
        voci.append(f'<li><a href="{DIA[lingua]["base"]}tag/{x}/"{attivo}>#{e(x)}{numero}</a></li>')
    return '<ul class="tag-lista">' + "".join(voci) + "</ul>"


def correlati(n, tutte: list, quanti: int = 3) -> list:
    """Altri post con tag in comune: prima quelli che ne condividono di più, poi i più recenti."""
    tag = set(n.tag)
    candidati = [(len(tag & set(a.tag)), a) for a in tutte if a.slug != n.slug and tag & set(a.tag)]
    candidati.sort(key=lambda c: (c[0], c[1].data, c[1].ora, c[1].slug), reverse=True)
    return [a for _, a in candidati[:quanti]]


def voce_oneline(a) -> str:
    return (f'        <li><a href="{indirizzo(a)}"><span class="log-hash" aria-hidden="true">{a.hash[:7]}</span>'
            f'<span class="vic-titolo">{e(a.titolo)}</span>'
            f'<time class="commento" datetime="{a.data.isoformat()}">{a.data.day} {MESI[a.lingua][a.data.month - 1]}</time></a></li>')


def pagina_tag_indice(tutte: list, lingua: str = "it") -> str:
    """/diario/tag/: tutti i tag, come `git tag -l`."""
    D = DIA[lingua]
    conti = conta_tag(tutte)
    corpo = (f"    {lista_tag(conti, lingua=lingua)}" if conti else
             f'    <p class="commento"><span aria-hidden="true"># </span>{e(D["tag_nessuno"])}</p>')
    altre = {"it": "/diario/tag/", "en": "/en/diario/tag/"}
    return f"""{testa(D["tag_titolo"] + " | " + D["nome"] + " | MDEANGELIS", D["tag_descr"], D["base"] + "tag/",
                 lingua=lingua, alternative=altre)}
<body>
{barra_diario("true", lingua, altre[D["altra_lingua"]])}

  <main id="contenuto" class="diario">
    {apertura("cd " + cartella(lingua) + " && git tag -l", D["tag_n"].format(len(conti)))}
    <h1 class="titolo"><span class="hash" aria-hidden="true">{cartella(lingua)}/</span>tag</h1>
    <p class="commento intro"><span aria-hidden="true"># </span>{e(D["tag_intro"])}</p>

    {prompt("git tag -l --sort=-count", cartella(lingua))}
{corpo}

    {prompt('<span class="cursore"></span>', cartella(lingua))}
  </main>

{piede_diario(D["base"].lstrip("/") + "tag/", lingua)}
</body>
</html>
"""


def pagina_indice(note: list, tutte: list, ramo=None, tag=None, lingua: str = "it") -> str:
    """L'indice del diario, di un solo tipo di post (ramo) o di un tag."""
    D = DIA[lingua]
    base = D["base"]
    percorso = f"{base}tag/{tag}/" if tag else (f"{base}{ramo}/" if ramo else base)
    descr_rami = {r: d for r, d in D["rami"].values()}
    righe_rami = []
    for nome, descr, conta, href in (
            [("main", D["tutto"], len(tutte), base)]
            + [(r, d, sum(1 for n in tutte if n.tipo == tipo), f"{base}{r}/")
               for tipo, (r, d) in D["rami"].items()]):
        qui = not tag and (ramo or "main") == nome
        corrente = ' aria-current="page"' if qui else ""
        segno = "*" if qui else " "
        righe_rami.append(
            f'        <li><a href="{href}"{corrente}><span class="rami-segno" aria-hidden="true">{segno}</span>'
            f'{nome}</a> <span class="commento"><span aria-hidden="true"># </span>{e(descr)} ({conta})</span></li>')
    righe_rami = "\n".join(righe_rami)

    comando = f'git log --grep="#{tag}"' if tag else "git log" + (f" {ramo}" if ramo else "")
    if note:
        corpo = '      <ol class="log">\n' + "\n".join(
            voce_log(n, i == 0 and not ramo and not tag) for i, n in enumerate(note)) + "\n      </ol>"
    elif ramo:
        corpo = (f'      <p class="errore-msg">{e(D["ramo_vuoto"].format(ramo))}</p>\n'
                 f'      <p class="commento"><span aria-hidden="true"># </span>{e(D["ramo_vuoto2"])}</p>')
    else:
        corpo = (f'      <p class="errore-msg">{e(D["vuoto"])}</p>\n'
                 f'      <p class="commento"><span aria-hidden="true"># </span>{e(D["vuoto2"])}</p>')

    if tag:
        titolo_pag = f"#{tag} | {D['nome']} | MDEANGELIS"
        descr_pag = D["descr_tag"].format(tag)
        log = D["commit_tag"].format(len(note), tag)
        h1 = f'<span class="hash" aria-hidden="true">{cartella(lingua)}/tag/</span>#{e(tag)}'
    elif ramo:
        titolo_pag = f"{ramo} | {D['nome']} | MDEANGELIS"
        descr_pag = D["descr_ramo"].format(descr_rami[ramo].capitalize())
        log = D["commit_ramo"].format(len(note), ramo)
        h1 = f'<span class="hash" aria-hidden="true">{cartella(lingua)}/</span>{e(ramo)}'
    else:
        titolo_pag = f"{D['nome']} | MDEANGELIS"
        descr_pag = D["descr"] + D["intro"]
        log = D["commit_main"].format(len(note))
        h1 = '<span class="hash" aria-hidden="true">~/</span>diario'
    intro = (D["intro_tag"].format(tag, len(note)) if tag
             else (descr_rami[ramo] + "." if ramo else D["intro"]))
    conti = conta_tag(tutte)
    blocco_tag = ""
    if conti:
        blocco_tag = (f'\n    {prompt("git tag -l", cartella(lingua))}\n'
                      f'    <nav aria-label="{e(D["a_argomenti"])}">{lista_tag(conti, tag or "", lingua=lingua)}</nav>\n')
    # la stessa pagina nell'altra lingua (i rami hanno nomi diversi: si passa per il tipo)
    l2 = D["altra_lingua"]
    if ramo:
        tipo = next(k for k, (r, _) in D["rami"].items() if r == ramo)
        altra = DIA[l2]["base"] + DIA[l2]["rami"][tipo][0] + "/"
    elif tag:
        altra = DIA[l2]["base"] + f"tag/{tag}/" if tag in TAG_LINGUA[l2] else ""
    else:
        altra = DIA[l2]["base"]
    altre = {lingua: percorso, l2: altra} if altra else {lingua: percorso}
    return f"""{testa(titolo_pag, descr_pag, percorso, lingua=lingua, alternative=altre)}
<body>
{barra_diario("page" if not ramo and not tag else "true", lingua, altra)}

  <main id="contenuto" class="diario">
    {apertura("cd " + cartella(lingua) + " && " + comando, log)}
    <h1 class="titolo">{h1}</h1>
    <p class="commento intro"><span aria-hidden="true"># </span>{e(intro)}</p>

    {prompt("git branch", cartella(lingua))}
    <nav aria-label="{e(D["a_tipi"])}">
      <ul class="rami">
{righe_rami}
      </ul>
    </nav>
{blocco_tag}
    {prompt(e(comando), cartella(lingua))}
{corpo}

    {prompt('<span class="cursore"></span>', cartella(lingua))}
  </main>

{piede_diario(percorso.lstrip("/"), lingua)}
</body>
</html>
"""


def condividi(n, dove: str = "alto") -> str:
    """Tastini di condivisione: solo link, niente JavaScript né traccianti."""
    D = DIA[n.lingua]
    url = SITE + indirizzo(n)
    q = urllib.parse.quote
    testo = q(n.titolo)
    u = q(url, safe="")
    reti = [
        ("WhatsApp", "whatsapp", "https://wa.me/?text=" + q(n.titolo + " " + url)),
        ("Telegram", "telegram", "https://t.me/share/url?url=" + u + "&text=" + testo),
        ("X", "x-twitter", "https://twitter.com/intent/tweet?text=" + testo + "&url=" + u),
        ("Facebook", "facebook-f", "https://www.facebook.com/sharer/sharer.php?u=" + u),
        ("LinkedIn", "linkedin-in", "https://www.linkedin.com/sharing/share-offsite/?url=" + u),
        ("Email", "envelope", "mailto:?subject=" + testo + "&body=" + q(n.sommario + "\n\n" + url)),
    ]
    voci = "".join(
        f'<li><a class="condividi-btn condividi-{ico}" href="{e(href)}" target="_blank" rel="noopener noreferrer" '
        f'aria-label="{e(D["condividi"])}: {nome}">{icona(ico, "ico-condividi")}<span>{nome}</span></a></li>'
        for nome, ico, href in reti)
    return (f'<nav class="condividi condividi-{dove}" aria-label="{e(D["condividi"])}">'
            f'<span class="condividi-titolo" aria-hidden="true">$ {e(D["condividi"].lower())}:</span>'
            f'<ul>{voci}</ul></nav>')


def pagina_post(n, piu_nuovo, piu_vecchio, tutte=(), altra=None) -> str:
    """altra: lo stesso post nell'altra lingua, se esiste (link e hreflang)."""
    D = DIA[n.lingua]
    base = D["base"]
    ramo, descr_ramo = D["rami"][n.tipo]
    tag = " ".join(f'<a class="ref-tag" href="{base}tag/{x}/">#{e(x)}</a>' for x in n.tag)
    conti = dict(conta_tag(tutte or [n]))
    fine_tag = ""
    if n.tag:
        fine_tag = (f'\n    {prompt("git tag --contains " + n.hash[:7], cartella(n.lingua))}\n'
                    f'    <nav aria-label="{e(D["a_tag_post"])}">'
                    f'{lista_tag([(x, conti.get(x, 1)) for x in n.tag], lingua=n.lingua)}</nav>')
        simili = correlati(n, list(tutte))
        if simili:
            griglia = "|".join("#" + x for x in n.tag[:3])
            fine_tag += (f'\n    {prompt(e(f"git log --oneline -E --grep={chr(34)}{griglia}{chr(34)} -3"), cartella(n.lingua))}\n'
                         f'    <nav aria-label="{e(D["a_simili"])}">\n      <ul class="vicini oneline">\n'
                         + "\n".join(voce_oneline(a) for a in simili) + "\n      </ul>\n    </nav>")
    riga_tag = (f'\n        <div><dt>{D["tag"]}</dt><dd>{tag}</dd></div>' if n.tag else "")
    avviso = f'\n    <p class="avviso-bozza">{e(D["avviso_bozza"])}</p>' if n.bozza else ""
    vicini = []
    for etichetta, vicino in ((D["successivo"], piu_nuovo), (D["precedente"], piu_vecchio)):
        if vicino is not None:
            vicini.append(
                f'        <li><a href="{indirizzo(vicino)}"><span class="vic-dove">{etichetta}</span>'
                f'<span class="log-hash" aria-hidden="true">{vicino.hash[:7]}</span>'
                f'<span class="vic-titolo">{e(vicino.titolo)}</span></a></li>')
    vicini_html = ""
    if vicini:
        vicini_html = (f'\n    {prompt("git log --oneline -1 HEAD~1", cartella(n.lingua))}\n'
                       f'    <nav aria-label="{e(D["a_altri"])}">\n      <ul class="vicini">\n'
                       + "\n".join(vicini) + "\n      </ul>\n    </nav>")
    immagine = ("/img/og.jpg", 1200, 630)
    copertina = ""
    if n.copertina:
        c = MEDIA[n.copertina]
        immagine = (nota.PERCORSO_MEDIA + c.nome, c.larghezza, c.altezza)
        copertina = (f'\n      <figure class="nota-copertina"><img src="{e(immagine[0])}" alt="" '
                     f'width="{c.larghezza}" height="{c.altezza}" decoding="async"></figure>')
    extra = (f'\n  <meta property="article:published_time" content="{istante(n)}">'
             f'\n  <meta property="article:author" content="{AUTORE}">')
    altre, lingua_html, altra_url = {n.lingua: indirizzo(n)}, "", ""
    if altra is not None:
        altra_url = indirizzo(altra)
        altre[altra.lingua] = altra_url
        qui = n.lingua.upper()
        la = altra.lingua.upper()
        lingua_html = (f'<p class="lingua-post"><span class="lingua-qui" aria-current="true">{qui}</span>'
                       f'<a href="{altra_url}" hreflang="{altra.lingua}" lang="{altra.lingua}" '
                       f'aria-label="{e(D["altra"])}">{la}</a></p>')
    return f"""{testa(n.titolo + " | " + D["nome"] + " | MDEANGELIS", n.sommario, indirizzo(n),
                 og_tipo="article", noindex=n.bozza, extra=extra, immagine=immagine,
                 lingua=n.lingua, alternative=altre)}
<body>
{barra_diario("true", n.lingua, altra_url)}

  <main id="contenuto" class="diario">
    {apertura("git show " + n.hash[:7], D["parole"].format(n.parole, n.minuti))}{avviso}
    {prompt("git show " + n.hash[:7], cartella(n.lingua))}
    <article class="nota" aria-labelledby="t-nota">
      <header class="post-testa">
        <p class="post-meta"><time datetime="{istante(n)}">{data_breve(n.data, n.lingua)}{D["ore"] + n.ora if n.ora else ""}</time>
          <span aria-hidden="true">·</span> ~{n.minuti} min
          <span aria-hidden="true">·</span> <a class="ref-ramo" href="{base}{ramo}/">{ramo}</a></p>
        <h1 id="t-nota" class="nota-titolo">{e(n.titolo)}</h1>
        <p class="post-sommario">{e(n.sommario)}</p>
        <div class="post-azioni">{lingua_html}{condividi(n)}</div>
      </header>{copertina}
{html_post(n)}
      {condividi(n, "basso")}
    </article>
    <details class="commit-dettagli">
      <summary><span class="log-hash">{n.hash[:7]}</span> {e(D["dettagli"])}</summary>
      <dl class="commit">
        <div><dt>commit</dt><dd class="log-hash">{n.hash}</dd></div>
        <div><dt>Author:</dt><dd>{AUTORE}</dd></div>
        <div><dt>Date:</dt><dd><time datetime="{istante(n)}">{data_lunga(n.data, n.lingua)}{D["ore"] + n.ora if n.ora else ""}</time></dd></div>
        <div><dt>{D["ramo"]}</dt><dd><a class="ref-ramo" href="{base}{ramo}/">{ramo}</a> <span class="commento"># {e(descr_ramo)}</span></dd></div>{riga_tag}
        <div><dt>{D["lettura"]}</dt><dd>~{n.minuti} min</dd></div>
      </dl>
    </details>
{fine_tag}{vicini_html}

    {prompt('cd .. <span class="cursore"></span>', cartella(n.lingua))}
    <p class="azioni"><a class="bottone bottone-linea" href="{base}"><span aria-hidden="true">cd </span>{cartella(n.lingua)}</a></p>
  </main>

{piede_diario("diario/" + n.file, n.lingua)}
</body>
</html>
"""


# post che restano in home anche quando non sono tra gli ultimi (in fondo alla lista)
IN_HOME = ("2026-11-12-hello-world",)


def in_home(note, lingua: str = "it") -> list:
    """Gli ultimi tre post, più quelli in IN_HOME. In inglese solo i post che hanno la traduzione."""
    if lingua == "en":
        note = [n for n in note if n.slug in TRADUZIONI]
    scelti = list(note[:3])
    for n in note:
        if n.slug in IN_HOME and all(n.slug != s.slug for s in scelti):
            scelti.append(n)
    return scelti


def blocco_diario(t: dict, note) -> str:
    """Sezione in home con gli ultimi tre post e quelli in IN_HOME (solo se ce ne sono).
    In inglese compaiono solo i post tradotti, e con il titolo inglese."""
    lingua = t["lang"]
    visti = in_home(note, lingua) if note else []
    if not visti:
        return ""
    scelti = [TRADUZIONI.get(n.slug, n) if lingua == "en" else n for n in visti]
    voci = "\n".join(
        f'        <li><a href="{indirizzo(n)}" lang="{n.lingua}"><span class="log-hash" aria-hidden="true">{n.hash[:7]}</span>'
        f'<span class="vic-titolo">{e(n.titolo)}</span>'
        f'<time class="commento" datetime="{n.data.isoformat()}">{n.data.day} {MESI[lingua][n.data.month - 1]}</time></a></li>'
        for n in scelti)
    nota_lingua = t["dia_nota"] if any(n.lingua != lingua for n in scelti) else ""
    return f"""
    <section class="blocco" id="diario" aria-labelledby="t-dia">
      {salto(t, "diario")}
      <h2 id="t-dia" class="titolo"><span class="hash" aria-hidden="true">## </span>{e(t["dia_titolo"])}</h2>
      <p class="commento"><span aria-hidden="true"># </span>{e(t["dia_intro"] + nota_lingua)}</p>
      {prompt(f"git log --oneline -{len(scelti)}", cartella(lingua))}
      <ul class="vicini oneline">
{voci}
      </ul>
      <p class="azioni"><a class="bottone bottone-linea" href="{diario_di(lingua)}"><span aria-hidden="true">cd </span>{cartella(lingua)}<span class="visivamente-nascosto">: {e(t["dia_tutto"])}</span></a></p>
    </section>"""


def assoluti(html: str, url: str) -> str:
    """Nei lettori RSS i link /... e #... non funzionano: diventano indirizzi completi."""
    return (html.replace('href="/', f'href="{SITE}/').replace('src="/', f'src="{SITE}/')
            .replace('href="#', f'href="{url}#'))


def feed(note: list, lingua: str = "it") -> str:
    """Feed Atom: per chi legge con un lettore RSS."""
    D = DIA[lingua]

    def quando(n):
        return istante(n) if n.ora else f"{n.data.isoformat()}T08:00:00{fuso_roma(n.data)}"
    aggiornato = quando(note[0]) if note else "2026-11-12T08:00:00+01:00"
    voci = []
    for n in note:
        url = SITE + indirizzo(n)
        categorie = "".join(f'\n    <category term="{e(x)}"/>' for x in (n.tipo,) + n.tag)
        voci.append(f"""  <entry>
    <title>{e(n.titolo)}</title>
    <link rel="alternate" type="text/html" href="{url}"/>
    <id>{url}</id>
    <published>{quando(n)}</published>
    <updated>{quando(n)}</updated>{categorie}
    <summary>{e(n.sommario)}</summary>
    <content type="html">{e(assoluti(html_post(n), url))}</content>
  </entry>""")
    return f"""<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom" xml:lang="{lingua}">
  <title>{e(D["feed"])}</title>
  <subtitle>{e(D["intro"])}</subtitle>
  <link rel="alternate" type="text/html" href="{SITE}{D["base"]}"/>
  <link rel="self" type="application/atom+xml" href="{SITE}{D["base"]}feed.xml"/>
  <id>{SITE}{D["base"]}</id>
  <updated>{aggiornato}</updated>
  <author><name>{AUTORE}</name><uri>{SITE}/</uri></author>
  <generator>genera.py + nota v{nota.VERSIONE}</generator>
{chr(10).join(voci)}
</feed>
"""


def sitemap(note: list, inglesi: list = ()) -> str:
    def voce(loc, alternative=None, lastmod=None):
        alt = ""
        if alternative and len(alternative) > 1:
            alt = "".join(f'\n    <xhtml:link rel="alternate" hreflang="{l}" href="{SITE}{p}"/>'
                          for l, p in alternative.items())
        mod = f"\n    <lastmod>{lastmod}</lastmod>" if lastmod else ""
        return f"  <url>\n    <loc>{SITE}{loc}</loc>{mod}{alt}\n  </url>"
    note = [n for n in note if not n.bozza]
    inglesi = [n for n in inglesi if not n.bozza]
    tradotti = {n.slug: n for n in inglesi}
    case = {"it": "/", "en": "/en/"}
    url = [voce("/", case), voce("/en/", case), voce("/diario/")]
    for n in note:
        alt = {"it": indirizzo(n), "en": indirizzo(tradotti[n.slug])} if n.slug in tradotti else None
        url.append(voce(indirizzo(n), alt, n.data.isoformat()))
    url += [voce(f"/diario/tag/{x}/") for x, _ in conta_tag(note)]
    if inglesi:
        url.append(voce("/en/diario/"))
        for n in inglesi:
            url.append(voce(indirizzo(n), {"it": "/diario/" + n.slug + "/", "en": indirizzo(n)},
                            n.data.isoformat()))
        url += [voce(f"/en/diario/tag/{x}/") for x, _ in conta_tag(inglesi)]
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
            'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(url) + "\n</urlset>\n")


def scrivi(percorso: Path, testo: str) -> None:
    percorso.parent.mkdir(parents=True, exist_ok=True)
    percorso.write_text(testo, encoding="utf-8")


def genera_diario(cartella: Path, note: list, lingua: str, altre: dict) -> None:
    """Tutte le pagine del diario in una lingua. altre: slug -> stesso post nell'altra lingua."""
    D = DIA[lingua]
    TAG_LINGUA[lingua] = {x for x, _ in conta_tag(note)}
    scrivi(cartella / "index.html", pagina_indice(note, note, lingua=lingua))
    for tipo, (ramo, _) in D["rami"].items():
        scrivi(cartella / ramo / "index.html",
               pagina_indice([n for n in note if n.tipo == tipo], note, ramo, lingua=lingua))
    for i, n in enumerate(note):
        piu_nuovo = note[i - 1] if i > 0 else None
        piu_vecchio = note[i + 1] if i + 1 < len(note) else None
        scrivi(cartella / (n.slug_url or n.slug) / "index.html",
               pagina_post(n, piu_nuovo, piu_vecchio, note, altre.get(n.slug)))
    scrivi(cartella / "tag" / "index.html", pagina_tag_indice(note, lingua))
    for x, _ in conta_tag(note):
        scrivi(cartella / "tag" / x / "index.html",
               pagina_indice([n for n in note if x in n.tag], note, tag=x, lingua=lingua))
    scrivi(cartella / "feed.xml", feed([n for n in note if not n.bozza], lingua))


def main() -> None:
    # Le bozze si vedono solo nelle anteprime di Vercel (o con DIARIO_BOZZE=1 in locale).
    bozze = os.environ.get("VERCEL_ENV") == "preview" or os.environ.get("DIARIO_BOZZE") == "1"
    note, inglesi = carica_diario(bozze)   # prima di scrivere qualsiasi file
    pubblicate = [n for n in note if not n.bozza]
    TRADUZIONI.clear()
    TRADUZIONI.update({n.slug: n for n in inglesi})
    italiani = {n.slug: n for n in note}
    TAG_LINGUA["it"] = {x for x, _ in conta_tag(note)}
    TAG_LINGUA["en"] = {x for x, _ in conta_tag(inglesi)}

    scrivi(OUT / "index.html", pagina(TESTI["it"], pubblicate))
    scrivi(OUT / "en" / "index.html", pagina(TESTI["en"], pubblicate))
    scrivi(OUT / "404.html", pagina_404())

    for cartella in (OUT / "diario", OUT / "en" / "diario"):
        if cartella.exists():             # via le pagine dei post cancellati o rinominati
            shutil.rmtree(cartella)
    genera_diario(OUT / "diario", note, "it", TRADUZIONI)
    genera_diario(OUT / "en" / "diario", inglesi, "en", italiani)

    for nome in sorted({m for n in note + inglesi for m in n.media}):   # solo i file usati, già ripuliti
        destinazione = OUT / "diario" / "media" / nome
        destinazione.parent.mkdir(parents=True, exist_ok=True)
        destinazione.write_bytes(MEDIA[nome].dati)
    scrivi(OUT / "sitemap.xml", sitemap(note, inglesi))

    bozze_txt = f", {len(note) - len(pubblicate)} bozze" if bozze else ""
    print(f"Pagine generate in {OUT}: {len(pubblicate)} post, "
          f"{sum(1 for n in inglesi if not n.bozza)} traduzioni{bozze_txt}")


if __name__ == "__main__":
    main()
