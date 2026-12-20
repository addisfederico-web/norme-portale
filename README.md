# norme-portale

Testo vigente delle norme sulla casa (edilizia, locazioni, compravendita, tasse, catasto, energia, intermediazione) e dei documenti ufficiali collegati, in testo semplice con articoli e commi, aggiornato ogni settimana. Serve come raccolta di fonti da leggere e citare.

## File

| File | Contenuto |
|---|---|
| `dati/testi/<chiave>.txt` | Testo vigente della norma: un articolo dopo l'altro (`Art. 3 - Rubrica`), un comma o una lettera per riga. In testa titolo, fonte e data di vigenza |
| `dati/stato.json` | Per ogni norma: titolo, tema, URN o indirizzo, data della Gazzetta e codice redazionale, link ELI al testo vigente, impronta, data dell'ultimo aggiornamento |
| `dati/modifiche.csv` | Ogni volta che una norma cambia: data, norma, articoli cambiati, righe diverse |
| `fonti.json` | L'elenco delle norme (URN di Normattiva) e dei documenti (PDF ufficiali) |

## Norme comprese

**Casa, contratti e tasse**: codice civile; Testo unico dell'edilizia (D.P.R. 380/2001); locazioni abitative (L. 431/1998) e L. 392/1978; affitti brevi (D.L. 50/2017, art. 4) e CIN (D.L. 145/2023, art. 13-ter); cedolare secca (D.Lgs. 23/2011); TUIR (D.P.R. 917/1986); imposta di registro (D.P.R. 131/1986); IVA (D.P.R. 633/1972) e IVA al 10% sulla manutenzione (L. 488/1999, art. 7); IMU (L. 160/2019); superfici catastali (D.P.R. 138/1998); immobili da costruire (D.Lgs. 122/2005); bonus edilizi (D.L. 34/2020); codice del consumo (D.Lgs. 206/2005); D.M. 16 gennaio 2017 sul canone concordato; condominio (L. 220/2012); barriere architettoniche (L. 13/1989).

**Impianti ed energia**: impianti negli edifici (D.M. 37/2008); F-gas (D.P.R. 146/2018); fonti rinnovabili e installatori FER (D.Lgs. 28/2011); ascensori (D.P.R. 162/1999); impianti termici (D.P.R. 412/1993 e D.P.R. 74/2013); sicurezza del gas (L. 1083/1971); prestazione energetica e APE (D.Lgs. 192/2005, D.P.R. 75/2013); energia (L. 10/1991); efficienza energetica (D.Lgs. 102/2014); prevenzione incendi (D.P.R. 151/2011).

**Cantieri, ambiente e beni culturali**: sicurezza sul lavoro (D.Lgs. 81/2008) e patente a crediti (D.L. 19/2024); amianto (L. 257/1992); codice dell'ambiente e rifiuti (D.Lgs. 152/2006); Albo Gestori Ambientali (D.M. 120/2014); beni culturali e restauratori (D.Lgs. 42/2004); acustica (L. 447/1995, D.Lgs. 42/2017).

**Servizi per la casa**: pulizie e disinfestazioni (L. 82/1994, D.M. 274/1997); manutentore del verde (L. 154/2016); prodotti fitosanitari (D.Lgs. 150/2012); facchinaggio e traslochi (D.M. 221/2003); autotrasporto (L. 298/1974); tintolavanderia (L. 84/2006); artigianato (L. 443/1985).

**Professioni e intermediari**: mediatori (L. 39/1989); antiriciclaggio (D.Lgs. 231/2007); amministratori di condominio (D.M. 140/2014); mediatori creditizi e OAM (D.Lgs. 385/1993); intermediari assicurativi e RUI (D.Lgs. 209/2005); vigilanza privata (R.D. 773/1931, TULPS); notai (L. 89/1913); ordinamenti professionali (D.P.R. 137/2012); avvocati (L. 247/2012); commercialisti (D.Lgs. 139/2005); professioni non organizzate (L. 4/2013).

**Privacy e IA**: codice della privacy (D.Lgs. 196/2003); intelligenza artificiale (L. 132/2025).

**Dalla Gazzetta Ufficiale** (atti fuori da Normattiva, testo originale dal PDF ufficiale): Norme tecniche per le costruzioni (D.M. 17 gennaio 2018); requisiti minimi di prestazione energetica (D.M. 26 giugno 2015); Accordo Stato-Regioni 22 febbraio 2012 sulle attrezzature di lavoro. Da PDF ufficiali di enti pubblici: patente a crediti (D.M. 132/2024, da Normattiva), delibera dell'Albo Gestori Ambientali sull'amianto, D.P.C.M. 5 dicembre 1997 (acustica), D.M. 6 settembre 1994 (amianto).

**Diritto dell'Unione europea** (da EUR-Lex, in italiano): F-gas (Reg. 2024/573 e Reg. 2015/2067); prestazione energetica nell'edilizia (Dir. 2024/1275); efficienza energetica (Dir. 2023/1791); rinnovabili (Dir. 2018/2001 e 2023/2413); prodotti da costruzione (Reg. 2024/3110 e 305/2011); progettazione ecocompatibile (Reg. 2024/1781); etichettatura energetica (Reg. 2017/1369); apparecchi a gas (Reg. 2016/426); ascensori (Dir. 2014/33); bassa tensione (Dir. 2014/35); amianto (Dir. 2009/148); locazioni brevi (Reg. 2024/1028); credito immobiliare (Dir. 2014/17); distribuzione assicurativa (Dir. 2016/97); diritti dei consumatori (Dir. 2011/83); GDPR (Reg. 2016/679); AI Act (Reg. 2024/1689); servizi digitali (Reg. 2022/2065); piattaforme e imprese (Reg. 2019/1150). Il testo è quello pubblicato nella Gazzetta ufficiale dell'UE; le versioni consolidate sono su EUR-Lex.

Le norme tecniche CEI, UNI ed EN non sono comprese: sono protette da diritto d'autore e non si possono ridistribuire.

In `fonti.json`, la sezione `_da_aggiungere_come_documento` elenca gli atti fuori da Normattiva (per esempio le Norme tecniche per le costruzioni e gli Accordi Stato-Regioni) da aggiungere in `documenti` con il PDF ufficiale. I decreti ministeriali presi da Normattiva vanno controllati dopo il primo giro: se in `dati/stato.json` hanno `ultimo_errore`, si spostano in `documenti`.

Per aggiungerne una: una voce in `fonti.json`, con l'URN di Normattiva (lo si legge nel permalink dell'atto) oppure l'indirizzo del PDF ufficiale.

## Come funziona

Per ogni atto lo script apre la pagina dell'URN su Normattiva, ne legge data della Gazzetta e codice redazionale e scarica il testo vigente in formato Akoma Ntoso (XML), che converte in testo semplice. I documenti fuori da Normattiva sono PDF ufficiali convertiti con `pdftotext`. Se il testo è uguale a quello salvato non riscrive niente; se è cambiato riscrive il file e annota gli articoli cambiati in `modifiche.csv`.

Avvertenza di Normattiva: i testi della banca dati non hanno valore ufficiale, fa fede la Gazzetta Ufficiale.

## Aggiornamento

Il workflow gira ogni giovedì, o a mano da Actions → *Aggiorna norme* → *Run workflow*.
