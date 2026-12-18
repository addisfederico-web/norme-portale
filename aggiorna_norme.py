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
def scarica_pdf(url: str) -> tuple[str, dict] | None:
    r = get(url, timeout=300)
    if r is None or r.content[:4] != b"%PDF":
        return None
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(r.content)
        f.flush()
        t = subprocess.run(["pdftotext", "-layout", f.name, "-"], capture_output=True, timeout=600).stdout \
            .decode("utf-8", "replace")
    t = "\n".join(" ".join(x.split()) for x in t.splitlines())
    t = re.sub(r"\n{3,}", "\n\n", t).strip() + "\n"
    return (t, {"formato": "pdf"}) if len(t) > 300 else None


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
             **{k: {**v, "tipo": "documento"} for k, v in fonti.get("documenti", {}).items()}}
    scelte = sys.argv[1:] or list(tutte)
    stato = json.loads(STATO.read_text(encoding="utf-8")) if STATO.exists() else {}
    TESTI.mkdir(parents=True, exist_ok=True)
    nuove_modifiche = []
    for chiave in scelte:
        f = tutte[chiave]
        print(f"== {f['titolo']}", flush=True)
        try:
            ris = scarica_normattiva(f["urn"]) if f["tipo"] == "normattiva" else scarica_pdf(f["url"])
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
        intestazione = (f"# {f['titolo']}\n# Fonte: {('Normattiva, testo vigente al ' + OGGI.isoformat()) if f['tipo'] == 'normattiva' else f['url']}\n"
                        f"# Il testo di Normattiva non ha valore ufficiale: fa fede la Gazzetta Ufficiale.\n\n")
        path.write_text(intestazione + testo, encoding="utf-8")
        stato[chiave] = {"titolo": f["titolo"], "tema": f.get("tema", ""), "tipo": f["tipo"],
                         "fonte": f.get("urn") or f.get("url"), **meta, "caratteri": len(testo),
                         "sha256": impronta, "aggiornato": str(OGGI), "controllato": str(OGGI)}
        if vecchio:
            righe_diverse = sum(1 for d in difflib.ndiff(vecchio.splitlines(), testo.splitlines())
                                if d[:1] in "+-")
            nuove_modifiche.append([str(OGGI), chiave, f["titolo"], " ".join(cambiati[:60]), righe_diverse])
            print(f"  CAMBIATO: articoli {', '.join(cambiati[:20]) or '(intestazione)'}")
        else:
            print(f"  salvato ({len(testo)} caratteri)")
    if nuove_modifiche:
        nuovo_file = not MODIFICHE.exists()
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
