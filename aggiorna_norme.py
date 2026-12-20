"""Fonti normative per l'assistente tecnico: testo vigente degli atti di Normattiva (formato Akoma Ntoso
convertito in testo con articoli e commi) e documenti ufficiali in PDF fuori da Normattiva.

Ogni settimana riscarica il testo vigente e lo confronta con quello salvato: se una norma è cambiata
riscrive il file e lo segna in dati/modifiche.csv (data e articoli cambiati), così l'assistente sa quali
risposte ricontrollare.

Uso: python aggiorna_norme.py [chiave ...]   (vuoto = tutte quelle di fonti.json)"""

from __future__ import annotations

import csv
import difflib
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import time
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import quote

import requests
from lxml import etree

BASE = Path(__file__).resolve().parent
DATI = BASE / "dati"
TESTI = DATI / "testi"
STATO = DATI / "stato.json"
MODIFICHE = DATI / "modifiche.csv"
OGGI = date.today()
NT = "https://www.normattiva.it"
HEADERS = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
                         "Chrome/126.0 Safari/537.36", "Accept-Language": "it-IT,it;q=0.9"}
S = requests.Session()
S.headers.update(HEADERS)


def get(url: str, timeout: int = 180) -> requests.Response | None:
    for n in range(3):
        try:
            r = S.get(url, timeout=timeout)
            if r.status_code == 200:
                return r
            if r.status_code in (404, 410):
                return None
        except requests.RequestException as e:
            print(f"  errore {str(e)[:100]}")
        time.sleep(5 * (n + 1))
    return None


# ------------------------------------------------------------------ Normattiva
def estremi(urn: str) -> tuple[str, str] | None:
    """Data di pubblicazione in Gazzetta e codice redazionale dell'atto, letti dalla pagina dell'URN."""
    r = get(f"{NT}/uri-res/N2Ls?{urn}")
    if r is None:
        return None
    h = r.text
    data = re.search(r"dataPubblicazioneGazzetta[=\"':\s]+(\d{4}-\d{2}-\d{2}|\d{8})", h)
    cod = re.search(r"codiceRedazionale[=\"':\s]+([0-9A-Z]{6,12})", h)
    if not (data and cod):
        eli = re.search(r"/eli/id/(\d{4})/(\d{2})/(\d{2})/([0-9A-Z]{6,12})/", h)
        if eli:
            return f"{eli.group(1)}-{eli.group(2)}-{eli.group(3)}", eli.group(4)
        return None
    d = data.group(1)
    if len(d) == 8:
        d = f"{d[:4]}-{d[4:6]}-{d[6:]}"
    return d, cod.group(1)


BLOCCHI = {"article", "paragraph", "point", "item", "list", "intro", "wrapUp", "heading", "num", "subheading",
           "chapter", "section", "part", "title", "book", "p", "attachment", "doc", "preface", "preamble",
           "conclusions", "tblock", "tr", "li", "subparagraph"}
SALTA = {"meta", "notes", "authorialNote", "remark"}


def akn_in_testo(xml: bytes) -> str:
    """Testo leggibile da Akoma Ntoso: un blocco per riga, una riga vuota prima di ogni articolo,
    il numero e la rubrica degli articoli in testa ("Art. 3 - Rubrica")."""
    root = etree.fromstring(xml, etree.XMLParser(recover=True, huge_tree=True))
    righe: list[str] = []

    def nome(el):
        return etree.QName(el).localname if isinstance(el.tag, str) else ""

    def visita(el):
        n = nome(el)
        if n in SALTA:
            return
        if n == "article":
            num = el.find("{*}num")
            tit = el.find("{*}heading")
            testa = " ".join("".join(num.itertext()).split()) if num is not None else "Art."
            if tit is not None:
                testa += " - " + " ".join("".join(tit.itertext()).split())
            righe.append("")
            righe.append(testa)
            for f in el:
                if nome(f) not in ("num", "heading"):
                    visita(f)
            return
        if n in BLOCCHI and not any(nome(f) in BLOCCHI for f in el):
            t = " ".join("".join(el.itertext()).split())
            if t:
                righe.append(t)
            return
        if el.text and el.text.strip() and n not in BLOCCHI:
            righe.append(" ".join(el.text.split()))
        for f in el:
            visita(f)

    body = root.find(".//{*}body")
    for parte in ([root.find(".//{*}preface")] if root.find(".//{*}preface") is not None else []) + \
            ([body] if body is not None else [root]):
        visita(parte)
    for att in root.iter("{*}attachments", "{*}components"):
        if body is not None and any(a is body for a in att.iterancestors()):
            continue  # già letto con il corpo
        righe.append("")
        visita(att)
    unite: list[str] = []
    for r in righe:  # "1." o "a)" da soli su una riga si uniscono al testo che segue
        if unite and re.fullmatch(r"[0-9]{1,3}(?:-?[a-z]+)?[.)]|[a-z]{1,2}\)|[a-z]-?[a-z]*\)", unite[-1]) and r:
            unite[-1] = f"{unite[-1]} {r}"
        else:
            unite.append(r)
    testo = "\n".join(unite)
    return re.sub(r"\n{3,}", "\n\n", testo).strip() + "\n"


def scarica_normattiva(urn: str) -> tuple[str, dict] | None:
    est = estremi(urn)
    if est is None:
        print(f"  estremi non trovati per {urn}")
        return None
    data_gu, cod = est
    vig = OGGI.strftime("%Y%m%d")
    gu = data_gu.replace("-", "")
    for url in (f"{NT}/do/atto/caricaAKN?dataGU={gu}&codiceRedaz={cod}&dataVigenza={vig}",
                f"{NT}/do/atto/caricaAKN?dataGU={data_gu}&codiceRedaz={cod}&dataVigenza={OGGI.isoformat()}"):
        r = get(url, timeout=600)
        if r is not None and b"akomaNtoso" in r.content[:3000]:
            testo = akn_in_testo(r.content)
            if len(testo) > 500:
                return testo, {"data_gu": data_gu, "codice_redazionale": cod, "formato": "akn",
                               "eli": f"{NT}/eli/id/{data_gu.replace('-', '/')}/{cod}/CONSOLIDATED"}
    print(f"  XML Akoma Ntoso non disponibile per {urn} ({data_gu}, {cod})")
    return None


# ------------------------------------------------------------------ documenti PDF
def scarica_pdf(url: str, contenuto: bytes | None = None) -> tuple[str, dict] | None:
    if contenuto is None:
        r = get(url, timeout=300)
        if r is None or r.content[:4] != b"%PDF":
            return None
        contenuto = r.content
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(contenuto)
        f.flush()
        t = subprocess.run(["pdftotext", "-layout", f.name, "-"], capture_output=True, timeout=600).stdout \
            .decode("utf-8", "replace")
    t = "\n".join(" ".join(x.split()) for x in t.splitlines())
    t = re.sub(r"\n{3,}", "\n\n", t).strip() + "\n"
    return (t, {"formato": "pdf"}) if len(t) > 300 else None


# ------------------------------------------------------------------ Gazzetta Ufficiale (atti fuori da Normattiva)
GU = "https://www.gazzettaufficiale.it"


def html_in_testo(html: bytes) -> list[str]:
    root = etree.fromstring(html, etree.HTMLParser(recover=True, encoding="utf-8"))
    for el in root.xpath("//script|//style|//noscript|//header|//footer|//nav"):
        el.getparent().remove(el)
    righe = []
    for el in root.iter("p", "h1", "h2", "h3", "h4", "li", "pre", "td", "div"):
        if el.tag == "div" and any(isinstance(f.tag, str) for f in el):
            continue
        t = " ".join("".join(el.itertext()).split())
        if t:
            righe.append(t)
    return righe


def scarica_gu(data_gu: str, cod: str) -> tuple[str, dict] | None:
    """Testo originale dell'atto come pubblicato in Gazzetta: legge la pagina di dettaglio e scarica il PDF
    ufficiale ("Formato Grafico PDF"); se non c'è, usa il testo degli articoli della pagina."""
    url = (f"{GU}/atto/serie_generale/caricaDettaglioAtto/originario?atto.dataPubblicazioneGazzetta={data_gu}"
           f"&atto.codiceRedazionale={cod}&elenco30giorni=false")
    r = get(url)
    if r is None:
        print("  pagina della Gazzetta non raggiungibile")
        return None
    root = etree.fromstring(r.content, etree.HTMLParser(recover=True, encoding="utf-8"))
    meta = {"data_gu": data_gu, "codice_redazionale": cod,
            "eli": f"{GU}/eli/id/{data_gu.replace('-', '/')}/{cod}/sg"}
    link = []
    for el in root.iter("a"):
        h = el.get("href") or ""
        t = " ".join("".join(el.itertext()).split()).lower()
        if "pdf" in h.lower() or "pdf" in t:
            link.append(h if h.startswith("http") else GU + (h if h.startswith("/") else "/" + h))
    for u in dict.fromkeys(link):
        rp = get(u, timeout=300)
        if rp is not None and rp.content[:4] == b"%PDF":
            ris = scarica_pdf(u, rp.content)
            if ris:
                return ris[0], {**meta, "formato": "gu-pdf", "pdf": u}
    pagine = [r.content]
    for h in dict.fromkeys(root.xpath("//a[contains(@href,'caricaArticolo')]/@href")):
        ra = get(h if h.startswith("http") else GU + h)
        if ra is not None:
            pagine.append(ra.content)
    righe: list[str] = []
    for pg in pagine:
        for x in html_in_testo(pg):
            if not righe or righe[-1] != x:
                righe.append(x)
    testo = re.sub(r"\n{3,}", "\n\n", "\n".join(righe)).strip() + "\n"
    if len(testo) < 3000:
        print(f"  testo della Gazzetta troppo corto ({len(testo)} caratteri); link PDF trovati: {len(link)}")
        return None
    return testo, {**meta, "formato": "gu-html"}


# ------------------------------------------------------------------ EUR-Lex (diritto dell'Unione)
EURLEX = "https://eur-lex.europa.eu"


def scarica_eurlex(celex: str) -> tuple[str, dict] | None:
    """Testo in italiano dell'atto UE (versione pubblicata in GUUE) da EUR-Lex."""
    r = None
    for u in (f"{EURLEX}/legal-content/IT/TXT/HTML/?uri=CELEX:{celex}",
              f"{EURLEX}/legal-content/IT/TXT/?uri=CELEX:{celex}"):
        for n in range(3):
            time.sleep(3 + 10 * n)
            try:
                x = S.get(u, timeout=180)
            except requests.RequestException as e:
                print(f"  errore {str(e)[:100]}")
                continue
            if x.status_code == 200 and b"Articolo" in x.content:
                r = x
                break
            print(f"  EUR-Lex risponde {x.status_code} ({len(x.content)} byte)")
        if r is not None:
            break
    if r is None:
        return None
    righe = []
    for x in html_in_testo(r.content):
        m = re.match(r"^Articolo\s+(\d+(?:\s*(?:bis|ter|quater))?)\s*$", x)
        x = f"Art. {m.group(1)}" if m else x
        if righe and re.fullmatch(r"Art\. \S+", righe[-1]) and not x.startswith("Art.") and len(x) < 200:
            righe[-1] = f"{righe[-1]} - {x}"
            continue
        if not righe or righe[-1] != x:
            righe.append(x)
    testo = "\n".join(righe)
    testo = re.sub(r"\n(Art\. )", r"\n\n\1", testo).strip() + "\n"
    if len(testo) < 500:
        return None
    return testo, {"formato": "eurlex-html", "eli": f"{EURLEX}/legal-content/IT/TXT/?uri=CELEX:{celex}"}


# ------------------------------------------------------------------ confronto e salvataggio
RE_ART = re.compile(r"^Art\.?\s*([0-9]+(?:[- ]?(?:bis|ter|quater|quinquies|sexies|septies|octies|novies|decies))?)",
                    re.I)


def articoli(testo: str) -> dict[str, str]:
    out, cur, buf = {}, "_testa", []
    for riga in testo.splitlines():
        m = RE_ART.match(riga)
        if m:
            out[cur] = "\n".join(buf)
            cur, buf = m.group(1).replace(" ", "").lower(), [riga]
        else:
            buf.append(riga)
    out[cur] = "\n".join(buf)
    return out


def articoli_cambiati(vecchio: str, nuovo: str) -> list[str]:
    a, b = articoli(vecchio), articoli(nuovo)
    return sorted({k for k in a.keys() | b.keys() if a.get(k) != b.get(k) and k != "_testa"},
                  key=lambda k: (len(k), k))


def main() -> int:
    fonti = json.loads((BASE / "fonti.json").read_text(encoding="utf-8"))
    tutte = {**{k: {**v, "tipo": "normattiva"} for k, v in fonti["normattiva"].items()},
             **{k: {**v, "tipo": "gazzetta"} for k, v in fonti.get("gazzetta", {}).items()},
             **{k: {**v, "tipo": "eurlex"} for k, v in fonti.get("eurlex", {}).items()},
             **{k: {**v, "tipo": "documento"} for k, v in fonti.get("documenti", {}).items()}}
    scelte = sys.argv[1:] or list(tutte)
    stato = json.loads(STATO.read_text(encoding="utf-8")) if STATO.exists() else {}
    TESTI.mkdir(parents=True, exist_ok=True)
    nuove_modifiche = []
    for chiave in scelte:
        f = tutte[chiave]
        print(f"== {f['titolo']}", flush=True)
        try:
            if f["tipo"] == "normattiva":
                ris = scarica_normattiva(f["urn"])
            elif f["tipo"] == "gazzetta":
                ris = scarica_gu(f["data_gu"], f["codice"])
            elif f["tipo"] == "eurlex":
                ris = scarica_eurlex(f["celex"])
            else:
                ris = scarica_pdf(f["url"])
        except Exception as e:
            print(f"  errore: {e}")
            ris = None
        if ris is None:
            stato.setdefault(chiave, {})["ultimo_errore"] = str(OGGI)
            continue
        testo, meta = ris
        impronta = hashlib.sha256(testo.encode()).hexdigest()
        prec = stato.get(chiave, {})
        path = TESTI / f"{chiave}.txt"
        if prec.get("sha256") == impronta:
            print("  invariato")
            prec.pop("ultimo_errore", None)
            prec["controllato"] = str(OGGI)
            continue
        vecchio = path.read_text(encoding="utf-8") if path.exists() else ""
        cambiati = articoli_cambiati(vecchio, testo) if vecchio else []
        fonte_txt = {"normattiva": "Normattiva, testo vigente al " + OGGI.isoformat(),
                     "gazzetta": "Gazzetta Ufficiale, testo originale pubblicato il " + f.get("data_gu", ""),
                     "eurlex": "EUR-Lex, testo pubblicato nella Gazzetta ufficiale dell'Unione europea (CELEX "
                               + f.get("celex", "") + ")"}.get(f["tipo"], f.get("url", ""))
        avviso = {"normattiva": "Il testo di Normattiva non ha valore ufficiale: fa fede la Gazzetta Ufficiale.",
                  "gazzetta": "Testo originale, senza le modifiche successive: per il testo in vigore controllare gli atti di modifica.",
                  "eurlex": "Testo originale dell'atto UE: fa fede la Gazzetta ufficiale dell'Unione europea; le versioni consolidate sono su EUR-Lex."
                  }.get(f["tipo"], "Documento ufficiale.")
        intestazione = f"# {f['titolo']}\n# Fonte: {fonte_txt}\n# {avviso}\n\n"
        path.write_text(intestazione + testo, encoding="utf-8")
        stato[chiave] = {"titolo": f["titolo"], "tema": f.get("tema", ""), "tipo": f["tipo"],
                         "fonte": f.get("urn") or f.get("url") or f.get("celex") or f"{f.get('data_gu')} {f.get('codice')}", **meta, "caratteri": len(testo),
                         "sha256": impronta, "aggiornato": str(OGGI), "controllato": str(OGGI)}
        if vecchio:
            righe_diverse = sum(1 for d in difflib.ndiff(vecchio.splitlines(), testo.splitlines())
                                if d[:1] in "+-")
            nuove_modifiche.append([str(OGGI), chiave, f["titolo"], " ".join(cambiati[:60]), righe_diverse])
            print(f"  CAMBIATO: articoli {', '.join(cambiati[:20]) or '(intestazione)'}")
        else:
            print(f"  salvato ({len(testo)} caratteri)")
    # modifiche.csv c'è sempre, anche vuoto: chi lo legge (notizie-portale) non riceve un 404
    nuovo_file = not MODIFICHE.exists()
    if nuove_modifiche or nuovo_file:
        with MODIFICHE.open("a", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh, delimiter=";")
            if nuovo_file:
                w.writerow(["data", "chiave", "titolo", "articoli_cambiati", "righe_diverse"])
            w.writerows(nuove_modifiche)
    stato["_ultimo_controllo"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    STATO.write_text(json.dumps(stato, indent=1, ensure_ascii=False, sort_keys=True), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
