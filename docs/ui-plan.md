# Plan: pravila za interfejs

Opšta lista od 32 pravila, prilagođena ovoj igri. Većina pravila je pisana za veb sajtove, a Atoll je desktop igra
u pygame-u, bez servera, naloga i slika koje se učitavaju. Zato svaka stavka ima jedan od tri statusa:

- **Urađeno**: nešto je promenjeno.
- **Već važi**: provereno, nije trebalo menjati.
- **Ne važi**: igra nema ono na šta se pravilo odnosi.

| # | Pravilo | Status | U igri |
|---:|---|---|---|
| 1 | Manje linija poravnanja | Urađeno | Kamenčići, naslov, status i dugmad u panelu počinju na istoj levoj ivici. Linija iznad dugmadi je uklonjena. |
| 2 | Ista nijansa za sve tonove | Urađeno | Sve sive imaju nijansu oko 204°, a drvo, njegove linije i senke oko 33°. |
| 3 | Tekst dugmeta u jednom redu | Već važi | Najduži natpis zauzima najviše 80% širine dugmeta, i sa širim rezervnim fontom. |
| 4 | Ublaženi gradijenti | Urađeno | Pozadina, okvir, drvo i sjaj kamenčića koriste smoothstep umesto linearnog prelaza. |
| 5 | Preklopljeni delovi blede kao celina | Već važi | Kamenčić i njegova senka su jedna slika. Isto važi i za novu animaciju poteza. |
| 6 | Isticanje izlazi izvan teksta | Urađeno | Kartica igrača na potezu izlazi izvan ivice panela, a njen sadržaj ostaje poravnat. |
| 7 | Prsten za fokus | Urađeno | Meni ranije nije imao fokus. Sada radi sa `Tab`, strelicama i `Space`, uz vidljiv prsten. |
| 8 | Bez vodoravnog pomeranja | Urađeno | Prozor se smanjuje kad ne staje na ekran (vidi 10). |
| 9 | Bez tankih fontova za mali tekst | Urađeno | Avenir Book je zamenjen sa Helvetica Neue Regular. |
| 10 | Pun ekran u `svh` | Urađeno | Isti cilj na desktopu: prozor staje u vidljivi deo ekrana, bez menija i Dock-a. |
| 11 | Obojene senke | Urađeno | Senke na drvetu su braon, a na sivom okviru i pozadini plavosive. |
| 12 | Bez komentara i debug ispisa u build-u | Urađeno | `python -OO main.py` izbacuje ispise i docstring-ove. Komentari nikad ne ulaze u bajtkod. |
| 13 | Copyright u aplikaciji i kodu | Urađeno | Na početnom ekranu, u svakom `.py` fajlu i u `LICENSE` (MIT). |
| 14 | Skeleton umesto spinnera | Ne važi | Nema učitavanja. Prvi ekran se otvara za oko 0,2 s. |
| 15 | Mesto za sliku dok se učitava | Ne važi | Tabla se crta u kodu, nema slika. |
| 16 | Zamućena slika dok se učitava | Ne važi | Isto kao 15. |
| 17 | Dugme reaguje odmah | Urađeno | AI računa u posebnoj niti. Prozor više ne stoji dok računar razmišlja, a `Reset`, `Change` i `Exit` rade odmah. |
| 18 | Osvežava se deo, ne cela strana | Već važi | Crta se samo kad se nešto promeni. Jedan kadar traje oko 2 ms, pa delimično crtanje ne bi donelo ništa. |
| 19 | Dugi pasusi levo poravnati | Već važi | |
| 20 | Tekst je pola visine dugmeta | Već važi | Red teksta zauzima 48–57% visine dugmeta. |
| 21 | Običan tekst nije podebljan | Već važi | |
| 22 | Više malih senki | Urađeno | Tabla ima tri sloja umesto dva, kamenčići dva umesto jednog. |
| 23 | Oznake, ne placeholder-i | Već važi | Svako polje ima oznaku iznad. |
| 24 | Više prostora sa strane nego gore | Već važi | |
| 25 | Brojevi u tabelama desno | Urađeno | U tabelama u README-u. |
| 26 | Bez API ključeva | Već važi | Pregledana je i istorija repozitorijuma. |
| 27 | Bez „oceni nas” prozora | Već važi | |
| 28 | Dugme za brisanje naloga | Ne važi | Nema naloga. |
| 29 | Detalji | Urađeno | Vidi ispod. |
| 30 | Alt tekst | Već važi | Sve slike u README-u ga imaju. |
| 31 | Kontrast | Urađeno | Vidi ispod. |
| 32 | Politike | Urađeno | `PRIVACY.md` i `LICENSE`. Uslovi korišćenja i politika kolačića nisu potrebni. |

## Detalji (29)

| Pojam | Status | U igri |
|---|---|---|
| Kerning | Već važi | Pygame ga uključuje sam. |
| Optical centre | Urađeno | Tekst u dugmadima i oznake na tabli centriraju se po visini velikih slova. |
| Tabular numbers | Ne važi | Nema brojeva koji se menjaju ili stoje u koloni. |
| No layout shift | Već važi | Isključena polja ostaju na svom mestu. |
| Tracking | Ne važi | Pygame ne podržava razmak između slova. |
| Optimistic updates | Već važi | Kamenčić se pojavljuje odmah, pre odgovora računara. |
| Touch target | Urađeno | `Change`, `Reset` i `Exit` su sada dugmad visoka 44 px. Ranije su bili samo tekst. |
| Origin-aware animations | Urađeno | Kamenčić se spušta na svoje polje, a prstenovi pobedničkog lanca kreću od pobedničkog poteza. |
| Widow | Urađeno | Poslednji red pasusa nikad nije samo jedna reč. |
| Safe area | Urađeno | Vidi 10. |
| Stagger | Urađeno | Prstenovi se pojavljuju jedan za drugim, ukupno 0,8 s. |
| Affordance | Urađeno | Kursor postaje ruka iznad svega što može da se klikne. |
| Combo box | Ne važi | Svako polje ima 2–4 opcije, pa je bolje da se sve vide. |
| Interruptible animations | Urađeno | Klik i tasteri rade i dok animacija traje. |

## Kontrast (31)

Granica je 4,5 za mali tekst, a 3 za veliki tekst i grafiku. Prikazana je najniža vrednost na ekranu.

| Element | Granica | Pre | Posle |
|---|---:|---:|---:|
| Sporedni tekst na pozadini | 4,5 | 4,0 | 4,8 |
| Oznake na svetlom okviru | 4,5 | 2,8 | 5,0 |
| Linije na tamnom okviru | 3,0 | 1,4 | 3,0 |
| Linije na svetlom okviru | 3,0 | 2,3 | 3,8 |
| Tačka poslednjeg poteza na crnom kamenčiću | 3,0 | 2,3 | 3,7 |
| Naslov „wins!” | 3,0 | 3,1 | 3,1 |

Isključene opcije su namerno blede, ali su čitljivije nego pre (2,5 umesto 1,7).

## Nije urađeno

- **Igranje tastaturom.** Meni radi bez miša, ali se kamenčić i dalje postavlja klikom.
