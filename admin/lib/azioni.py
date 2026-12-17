"""Le azioni dell'editor, separate dal trasporto HTTP (così si possono provare).

Ogni azione riceve già un utente verificato da accesso.py e restituisce
(stato_http, dizionario) oppure, per i file, (stato_http, bytes, tipo).

Prima di ogni commit il testo passa dallo stesso interprete del sito
(nota.py) e i file da media.py: se la build del sito lo rifiuterebbe,
l'editor lo rifiuta prima, con file, riga e messaggio.
"""

from __future__ import annotations

import base64
import binascii
import json
import os
import re
import urllib.parse
import urllib.error
import urllib.request
from collections.abc import Mapping

import github
import media
import nota

SITO = "https://mdeangelis.me"
MAX_TESTO = nota.MAX_FILE
MAX_CARICA = 3_000_000          # byte dopo la decodifica: il limite di Vercel è 4,5 MB a richiesta

TIPI_FILE = {"jpeg": "image/jpeg", "png": "image/png", "webp": "image/webp",
             "gif": "image/gif", "mp3": "audio/mpeg", "ogg": "audio/ogg"}

MODELLO = """titolo: {titolo}
data: {data}
ora: {ora}
tipo: pensiero
tag:
sommario:
bozza: si
---
Scrivi qui.
"""


class _MediaPigri(Mapping):
    """I file di diario/media/ come li vuole nota.leggi, letti solo se servono."""

    def __init__(self, nomi):
        self._nomi = set(nomi)
        self._letti = {}

    def __contains__(self, nome):
        return nome in self._nomi

    def __getitem__(self, nome):
        if nome not in self._nomi:
            raise KeyError(nome)
        if nome not in self._letti:
            m = media.prepara(nome, github.leggi(github.percorso_media(nome)))
            self._letti[nome] = (m.tipo, m.larghezza, m.altezza)
        return self._letti[nome]

    def __iter__(self):
        return iter(self._nomi)

    def __len__(self):
        return len(self._nomi)


def intestazione(testo: str) -> dict:
    """Le chiavi dell'intestazione, senza controllarle (serve solo per l'elenco)."""
    campi = {}
    for riga in testo.replace("\r\n", "\n").split("\n")[:20]:
        if riga.strip() == "---":
            break
        chiave, _, valore = riga.partition(":")
        campi[chiave.strip()] = valore.strip()
    return campi


def _bozza(campi: dict) -> bool:
    return campi.get("bozza", "no") in ("si", "sì")


def _errore_nota(err: nota.ErroreNota) -> dict:
    return {"errore": err.messaggio, "riga": err.riga}


def _leggi_nota(nome: str, testo: str, numeri_riga: bool = False):
    nomi_media = [n for n, _, _ in github.elenco("diario/media")]
    return nota.leggi(nome, testo, _MediaPigri(nomi_media), numeri_riga)


# ---------------------------------------------------------------- azioni

def _usa(testo: str, nome: str) -> bool:
    """Il post usa questo file? (riga ![..](nome) o copertina: nome)"""
    return bool(re.search(r"\]\(" + re.escape(nome) + r"(?:\s|\))", testo)
                or re.search(r"(?m)^copertina:\s*" + re.escape(nome) + r"\s*$", testo))


def elenco_post() -> tuple:
    post, testi = [], {}
    for nome, sha, _ in github.elenco("diario"):
        if not github.RE_POST.match(nome):
            continue
        testo = github.leggi(github.percorso_post(nome)).decode("utf-8", "replace")
        testi[nome] = testo
        campi = intestazione(testo)
        post.append({"nome": nome, "sha": sha, "titolo": campi.get("titolo", nome),
                     "data": campi.get("data", ""), "ora": campi.get("ora", ""),
                     "tipo": campi.get("tipo", ""), "bozza": _bozza(campi),
                     "lingua": "en" if nome.endswith(".en.nota") else "it"})
    post.sort(key=lambda p: (p["data"], p["ora"], p["nome"]), reverse=True)
    media_ = []
    for n, _, d in github.elenco("diario/media"):
        if not github.RE_MEDIA.match(n):
            continue
        usato = sorted(p for p, testo in testi.items() if _usa(testo, n))
        media_.append({"nome": n, "dimensione": d,
                       "tipo": "audio" if n.endswith((".mp3", ".ogg")) else "immagine",
                       "usato_da": usato})
    return 200, {"post": post, "media": media_}


def apri_post(nome: str) -> tuple:
    percorso = github.percorso_post(nome)
    sha = next((s for n, s, _ in github.elenco("diario") if n == nome), None)
    if sha is None:
        return 404, {"errore": "post non trovato"}
    return 200, {"nome": nome, "sha": sha, "testo": github.leggi(percorso).decode("utf-8")}


def nuovo(titolo: str, data: str, ora: str) -> tuple:
    """Solo il testo di partenza: niente viene salvato finché non premi Salva."""
    return 200, {"testo": MODELLO.format(titolo=titolo or "Senza titolo", data=data, ora=ora)}


def _controlla_testo(nome, testo):
    github.percorso_post(nome)
    if not isinstance(testo, str) or len(testo.encode("utf-8")) > MAX_TESTO:
        raise ValueError("testo assente o troppo lungo")


def anteprima(nome: str, testo: str) -> tuple:
    _controlla_testo(nome, testo)
    try:
        n = _leggi_nota(nome, testo, numeri_riga=True)
    except nota.ErroreNota as err:
        return 200, {"ok": False, **_errore_nota(err)}
    except media.ErroreMedia as err:
        return 200, {"ok": False, "errore": str(err), "riga": 0}
    return 200, {"ok": True, "html": n.html, "titolo": n.titolo, "data": n.data.isoformat(),
                 "ora": n.ora, "tipo": n.tipo, "tag": list(n.tag), "sommario": n.sommario,
                 "bozza": n.bozza, "copertina": n.copertina, "minuti": n.minuti}


def salva(nome: str, testo: str, sha, email: str) -> tuple:
    _controlla_testo(nome, testo)
    if sha is not None and (not isinstance(sha, str) or len(sha) != 40):
        raise ValueError("versione non valida")
    try:
        n = _leggi_nota(nome, testo)
    except nota.ErroreNota as err:
        return 422, {"ok": False, **_errore_nota(err)}
    except media.ErroreMedia as err:
        return 422, {"ok": False, "errore": str(err), "riga": 0}

    esistenti = {nm: s for nm, s, _ in github.elenco("diario") if github.RE_POST.match(nm)}
    if sha is None and nome in esistenti:
        return 409, {"ok": False, "errore": "esiste già un post con questo nome", "riga": 1}
    if sha is not None and esistenti.get(nome) != sha:
        return 409, {"ok": False, "errore": "il post è cambiato nel frattempo: ricarica e riprova",
                     "riga": 0}

    # Traduzioni: servono il post italiano, e pubblicato se si pubblica la traduzione.
    # Un post italiano non torna bozza se la sua traduzione è online.
    if n.lingua == "en":
        italiano = n.slug + ".nota"
        if italiano not in esistenti:
            return 422, {"ok": False, "riga": 1, "errore": "manca il post italiano " + italiano
                         + ": la traduzione si crea dal post italiano"}
        if not n.bozza and _bozza(intestazione(github.leggi(github.percorso_post(italiano))
                                               .decode("utf-8", "replace"))):
            return 422, {"ok": False, "riga": 0, "errore": "il post italiano è ancora una bozza: "
                         "pubblica prima quello (o lascia bozza: si)"}
    elif n.bozza and n.slug + ".en.nota" in esistenti:
        inglese = github.leggi(github.percorso_post(n.slug + ".en.nota")).decode("utf-8", "replace")
        if not _bozza(intestazione(inglese)):
            return 422, {"ok": False, "riga": 0, "errore": "la traduzione inglese è online: "
                         "rimettila in bozza prima di questo post"}

    # Le stesse regole della build: i link ad altri post devono portare a post che
    # esistono, e un post pubblicato non può puntare a una bozza (né diventarlo
    # se altri post pubblicati lo citano).
    for altro, riga in n.collegamenti:
        file_altro = altro + ".nota"
        if file_altro not in esistenti and file_altro != nome:
            return 422, {"ok": False, "errore": "il post " + altro + " non esiste", "riga": riga}
        if not n.bozza and file_altro != nome:
            campi = intestazione(github.leggi(github.percorso_post(file_altro)).decode("utf-8", "replace"))
            if _bozza(campi):
                return 422, {"ok": False, "errore": "il post " + altro + " è ancora una bozza",
                             "riga": riga}
    if n.bozza and nome in esistenti:
        citazione = "(/diario/" + n.slug + "/"
        for altro in esistenti:
            if altro == nome or n.lingua == "en":
                continue
            t = github.leggi(github.percorso_post(altro)).decode("utf-8", "replace")
            if citazione in t and not _bozza(intestazione(t)):
                return 422, {"ok": False, "riga": 0, "errore": "il post pubblicato " + altro[:-5]
                             + " ha un link a questo: non può tornare bozza"}

    azione = "aggiorna" if sha else "nuovo post"
    messaggio = ("Diario: " + azione + " «" + n.titolo + "» (dall'editor)\n\n"
                 + ("Bozza: non pubblicato." if n.bozza else "Pubblicato."))
    nuovo_sha = github.scrivi(github.percorso_post(nome), testo.replace("\r\n", "\n").encode("utf-8"),
                              messaggio, sha)
    base = "/en/diario/" if n.lingua == "en" else "/diario/"
    return 200, {"ok": True, "sha": nuovo_sha, "bozza": n.bozza,
                 "indirizzo": SITO + base + (n.slug_url or n.slug) + "/"}


def carica(nome: str, dati_b64: str) -> tuple:
    percorso = github.percorso_media(nome)
    if not isinstance(dati_b64, str) or len(dati_b64) > MAX_CARICA * 4 // 3 + 8:
        return 413, {"ok": False, "errore": "file troppo grande per il caricamento (massimo 3 MB)"}
    try:
        dati = base64.b64decode(dati_b64, validate=True)
    except (binascii.Error, ValueError):
        return 400, {"ok": False, "errore": "file non leggibile"}
    try:
        m = media.prepara(nome, dati)
    except media.ErroreMedia as err:
        return 422, {"ok": False, "errore": err.messaggio}
    if any(n == nome for n, _, _ in github.elenco("diario/media")):
        return 409, {"ok": False, "errore": "esiste già un file con questo nome: scegline un altro"}
    # nel repository va la copia già ripulita: posizione e dati del telefono non ci arrivano mai
    github.scrivi(percorso, m.dati, "Diario: aggiunge " + nome + " (dall'editor)")
    return 200, {"ok": True, "nome": nome, "tipo": m.tipo, "larghezza": m.larghezza,
                 "altezza": m.altezza, "dimensione": len(m.dati)}


def file_media(nome: str) -> tuple:
    m = media.prepara(nome, github.leggi(github.percorso_media(nome)))
    return 200, m.dati, TIPI_FILE[m.formato]


def stato_pubblicazione(nome: str) -> tuple:
    """Il post è già online? (la build di Vercel richiede circa un minuto)"""
    github.percorso_post(nome)
    if nome.endswith(".en.nota"):
        url = SITO + "/en/diario/" + nome[:-len(".en.nota")] + "/"
    else:
        url = SITO + "/diario/" + nome[:-len(".nota")] + "/"
    richiesta = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "admin-mdeangelis"})
    try:
        with urllib.request.urlopen(richiesta, timeout=5) as r:
            online = r.status == 200
    except (urllib.error.URLError, TimeoutError):
        online = False
    return 200, {"online": online, "indirizzo": url}


MAX_TRADUCI = 5000      # caratteri per richiesta
LINGUE_TRADUZIONE = ("it", "en")


def traduci(testo: str, da: str, a: str) -> tuple:
    """Traduzione con Google Cloud Translation (API ufficiale, chiave GOOGLE_TRANSLATE_KEY).

    Il testo selezionato esce verso Google solo quando premi "traduci".
    Senza chiave risponde 501 e l'editor apre translate.google.com in un'altra scheda."""
    if da not in LINGUE_TRADUZIONE or a not in LINGUE_TRADUZIONE or da == a:
        raise ValueError("lingue non valide")
    if not isinstance(testo, str) or not testo.strip():
        raise ValueError("seleziona prima il testo da tradurre")
    if len(testo) > MAX_TRADUCI:
        return 413, {"ok": False, "errore": "testo troppo lungo: al massimo 5000 caratteri per volta"}
    chiave = os.environ.get("GOOGLE_TRANSLATE_KEY", "")
    if not chiave:
        return 501, {"ok": False, "errore": "traduzione nell'editor non attiva (manca la chiave Google)"}
    corpo = json.dumps({"q": testo, "source": da, "target": a, "format": "text"}).encode("utf-8")
    richiesta = urllib.request.Request(
        "https://translation.googleapis.com/language/translate/v2", data=corpo, method="POST",
        headers={"Content-Type": "application/json", "X-Goog-Api-Key": chiave,
                 "User-Agent": "admin-mdeangelis"})
    try:
        with urllib.request.urlopen(richiesta, timeout=15) as r:
            dati = json.loads(r.read(1_000_000).decode("utf-8"))
        tradotto = dati["data"]["translations"][0]["translatedText"]
    except urllib.error.HTTPError as err:
        return 502, {"ok": False, "errore": "Google Translate ha risposto con un errore (" + str(err.code)
                     + "): controlla la chiave e che l'API sia attiva"}
    except (urllib.error.URLError, TimeoutError, KeyError, IndexError, ValueError):
        return 502, {"ok": False, "errore": "Google Translate non risponde, riprova"}
    return 200, {"ok": True, "testo": tradotto}
