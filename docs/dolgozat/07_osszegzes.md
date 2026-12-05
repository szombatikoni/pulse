# Összegzés és továbbfejlesztés

## Összegzés

A dolgozat célja egy olyan betegkövető rendszer volt, amelyben a beteg
otthoni mérései és kérdőívei alapján az orvos rendezett, magyarázattal
ellátott jelzéseket kap. A PULSE ezt négy paraméterezhető szabálytípussal,
verziózott szabályokkal és kérdőívekkel, követési tervvel és a riasztások
nyomon követhető életútjával valósítja meg, és nyilvános demókörnyezetben
fut.

A hat mesterséges forgatókönyvből a szabálykiértékelés kettőben adott
kevesebb riasztást, mint az egyszerű küszöbfigyelés, kettőben ugyanannyit,
kettőben pedig többet, mert az adathiányt és a határ alatt romló kérdőívet
a küszöbfigyelés nem jelzi. A különbség lényege tehát nem a jelzések száma,
hanem az, hogy a tartós eltérés egyetlen riasztásban, a kiváltó adatokkal
együtt jut az orvos elé. Ennek ára, hogy a lassú romlásnál a riasztás két
nappal később nyílt, és lezáratlan riasztásnál a státusz a javulás után sem
változik vissza.

A teljesítménymérés hibát tárt fel a listák lekérdezéseiben, a javítás után
a beteglista 1000 betegnél is egy másodperc körül válaszol. A felhasználói
kipróbáláson mind az öt résztvevő megoldott minden feladatot (tizenötből
hármat kis segítséggel), de a jelzés oka hármuknak nem volt elég világos,
ezért a felületet javítottam. Az eredmények mesterséges adatokon és nem a
valódi célcsoporttal születtek, a jelzések klinikai hasznosságáról nem
szólnak.

## A tervezés és az ütemezés tapasztalatai

A munkát négy szakaszra bontottam, mindegyikhez határidővel és a
témavezetővel egyeztetett tartalommal. A tervezési anyag szeptember 27-én, a
technikai próba október 18-án készült el, a központi modulok kódja október
30-án indult. Nem rögzített napi beosztás szerint dolgoztam. Amikor az időm
engedte, leültem, és addig haladtam, ameddig tudtam, munkahelyi vagy
tanulmányi teendők mellett kevesebbet, mint szerettem volna. A kód nagyobb
egységekben került a repóba, ezért a commitok jó része három-négy napra esik.

A központi modulok előtt a feladatokat tételekre bontottam, a saját óráimra
becsülve. A becslés 82,5 órát adott, miközben az eredeti heti keretből öt hét
alatt 50 és 60 óra között jött ki. A szűkítés helyett a heti időm megemelése
mellett döntöttem. Az első hét így is kódmunka nélkül telt el, ezért október
28-án újraütemeztem, és a tartalék elfogyott. Egy tervjavaslat például
tényként állította, hogy nem kell új adatbázis-migráció, a megvalósításkor
mégis kellett. Ha újrakezdeném, bővebb becslést adnék, mert jobb, ha a feladat
előbb készül el, mint fordítva. A becslés különösen nehéz, amikor addig nem
használt technológiát kell alkalmazni, és az utólagos ellenőrzésekre is több
időt kellett volna szánnom.

A témavezető első visszajelzése után a működési szabályokat még a kód előtt,
dátumozott példákon rögzítettem (ezek a 3. fejezet példái), és később
egyenként összevetettem őket a tesztekkel. A három eltérésnek egy közös oka
volt. A kódban a státusz csak a pótlási idő lejárta után váltott Adathiányra,
a leírt szabály szerint már a határidő után. A kódot igazítottam a
dolgozathoz, mert a szabályokat a témavezetőmmel egyeztetve építettem fel, és
amit ő elfogadott, azt nem akartam felborítani. Egy szóhasználati eltérés még
nyitott (4.4.4. szakasz).

A kód és a dolgozat közben többször elvált egymástól. Az első
fejezettervezeteket egy független átnézés vetette össze a kóddal, és például
elavult mezőneveket talált az adatmodell-ábrán. Novemberben négy fejezetet
kellett a kód állapotához igazítani. A független kódátnézések kritikus hibát
nem találtak. Leleteik többnyire szélső esetek voltak, amelyeket a meglévő
tesztek addig nem fedtek le (határidő az óraátállítás körül, február 29-én
született beteg életkora, egyidejű műveletek versenyhelyzete, elavuló
gyorsítótár, túl nagy kérés a CQL-szolgáltatás felé).

## Továbbfejlesztési lehetőségek

- **A klinikai irányelv mélyebb beépítése.** A NICE-ajánláson alapuló
  kiértékelés most tájékoztató panel az orvosnál, az eredménye nem
  tárolódik, és nem hat a riasztásra és a státuszra. Önálló szabálytípusként
  a saját szabályok mellett is kiváltó oka lehetne egy jelzésnek.
- **Valódi FHIR-kapcsolat.** A rendszer most FHIR R4 szerinti csomagot ad ki
  (hivatalos validátorral még nem ellenőrizve), de más egészségügyi
  rendszerrel nem cserél adatot. A következő lépés egy külső FHIR-szerverrel
  való kétirányú kapcsolat, és az irányelvek protokoll-leírásainak
  (PlanDefinition, CarePlan) közvetlen átvétele lenne. A leképezési tervet a
  3.6. alfejezet és az E. melléklet írja le.
- **Napi több alkalom előírása.** Most egy előírás időszakonként egy alkalmat
  ad, és ugyanarra a célra egyszerre egy érvényes előírás lehet, ezért például
  a NICE-ajánlás napi kétszeri mérése nem írható elő.
- **Eszközintegráció.** A vérnyomásmérők és vércukormérők adatainak
  automatikus átvétele csökkentené a beteg terhét és az elgépelés esélyét.
- **Erősebb belépés.** Kétlépcsős azonosítás megbízható eszközzel, vagy
  jelszó nélküli belépés, megújító token.
- **Adminisztratív napló.** Az adminisztratív műveletek általános naplója
  (`AuditLog`) nem része a modellnek, mert a két központi modul elsőbbséget
  kapott. A riasztások eseménytörténete a klinikailag fontos lépéseket enélkül
  is rögzíti.
- **A vállalás határán kívül eső funkciók.** Ide tartozik a
  gyógyszerelés, az időpontfoglalás és a kétirányú üzenetküldés
  (2.4. alfejezet).
