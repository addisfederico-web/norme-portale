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

Codice civile; Testo unico dell'edilizia (D.P.R. 380/2001); locazioni abitative (L. 431/1998) e L. 392/1978; cedolare secca (D.Lgs. 23/2011); TUIR (D.P.R. 917/1986); imposta di registro (D.P.R. 131/1986); IMU (L. 160/2019); prestazione energetica e APE (D.Lgs. 192/2005); superfici catastali (D.P.R. 138/1998); immobili da costruire (D.Lgs. 122/2005); mediatori (L. 39/1989); antiriciclaggio (D.Lgs. 231/2007); bonus edilizi (D.L. 34/2020); codice del consumo (D.Lgs. 206/2005); D.M. 16 gennaio 2017 sul canone concordato.

Per aggiungerne una: una voce in `fonti.json`, con l'URN di Normattiva (lo si legge nel permalink dell'atto) oppure l'indirizzo del PDF ufficiale.

## Come funziona

Per ogni atto lo script apre la pagina dell'URN su Normattiva, ne legge data della Gazzetta e codice redazionale e scarica il testo vigente in formato Akoma Ntoso (XML), che converte in testo semplice. I documenti fuori da Normattiva sono PDF ufficiali convertiti con `pdftotext`. Se il testo è uguale a quello salvato non riscrive niente; se è cambiato riscrive il file e annota gli articoli cambiati in `modifiche.csv`.

Avvertenza di Normattiva: i testi della banca dati non hanno valore ufficiale, fa fede la Gazzetta Ufficiale.

## Aggiornamento

Il workflow gira ogni giovedì, o a mano da Actions → *Aggiorna norme* → *Run workflow*.
