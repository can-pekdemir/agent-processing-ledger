# Agent Processing Ledger, eenvoudig uitgelegd

## Het probleem

Steeds meer mensen laten een AI-assistent werken in hun e-mail, bestanden en chat. Daarvoor gebruikt de assistent "connectoren": kleine programma's waarmee hij je inbox kan doorzoeken, documenten kan openen of berichten kan versturen.

Tijdens dat werk leest de assistent gegevens over andere mensen: namen, e-mailadressen, telefoonnummers, rekeningnummers. De Europese privacywet (de AVG) zegt dat een organisatie moet bijhouden welke persoonsgegevens zij gebruikt, waarvoor, en met wie zij die deelt. Ze moet ook kunnen laten zien dat dat overzicht klopt.

Bij een AI-assistent is dat lastig. Niemand weet vooraf precies wat hij gaat lezen. Dat hangt af van wat je vraagt en van wat hij tegenkomt.

## Wat deze tool doet

De Agent Processing Ledger is een soort **logboek dat zichzelf bijhoudt**.

Elke keer dat de assistent een connector gebruikt, schrijft het logboek een korte regel op, bijvoorbeeld:

> *15 december, 20:04: de mailconnector is doorzocht voor het doel "klantaudit". In het resultaat stonden 3 e-mailadressen en 1 rekeningnummer. Het resultaat is doorgegeven aan het bedrijf dat het AI-model levert.*

Het logboek noteert **wat voor soort** gegevens erbij betrokken waren en **hoeveel**. De gegevens zelf schrijft het nooit op: geen namen, geen adressen, geen nummers. Zo wordt het logboek zelf geen nieuw privacyrisico.

Elke regel krijgt een soort digitale vingerafdruk die afhangt van de regel ervoor. Als iemand later een regel weghaalt of verandert, passen de vingerafdrukken niet meer. Een eenvoudige controle laat dat dan zien.

Uit het logboek maakt de tool een eerste versie van de papieren die de privacywet vraagt. Daaronder valt het "register van verwerkingsactiviteiten". Ook maakt de tool een eerste check of er een uitgebreidere privacyrisicoanalyse (een DPIA) nodig is.

## Een voorbeeld uit de praktijk

Stel: een klein adviesbureau laat een assistent klantrapporten maken uit de mailbox. Na een maand opent de privacyfunctionaris het conceptrapport en ziet:

- welke connectoren zijn gebruikt, en voor welke doelen;
- dat er rekeningnummers opdoken bij het doorzoeken van de mailbox;
- dat een deel van het werk zonder opgegeven doel liep, en dat had niet gemogen.

Dat is een startpunt dat gebaseerd is op wat er echt gebeurde, niet op gissingen.

## Wat het niet doet

- Het houdt **niets tegen** en verandert niets aan wat de assistent doet. Het schrijft alleen op. (De zustertool, de Sensitivity Policy Enforcer, kan wél dingen blokkeren of afschermen.)
- Het ziet **niet alles**. E-mailadressen, telefoonnummers en rekeningnummers herkent het goed. Maar het kan dingen missen, en soms telt het iets mee dat geen persoonsgegeven is. Namen worden alleen herkend met een extra onderdeel dat je zelf kunt toevoegen.
- Het vult **niet** in wat je niet kunt waarnemen, zoals hoe lang gegevens bewaard worden of op welke wettelijke grondslag. Die delen blijven leeg, zodat een mens ze invult.
- Het is **geen** juridisch advies en **geen** garantie dat je aan de wet voldoet.
- Het werkt alleen in AI-apps waarin uitbreidingen kunnen meekijken met wat de assistent doet. Op dit moment is dat Claude Code. De web- en telefoonversies van een assistent vallen erbuiten.

## Status

Dit is een **vroege, experimentele versie** (0.1.0). Ze is door haar eigen tests gekomen, maar is nog niet in echte organisaties getest. Probeer het gerust, maar vertrouw er niet alleen op.

## Meer informatie

- Code en handleiding: <https://github.com/can-pekdemir/agent-processing-ledger>
- Wetenschappelijk artikel (Engels): in de map `paper/` van hetzelfde project
- Auteur: Can Pekdemir, Pekventures B.V.

*Deze tekst valt onder de licentie CC BY 4.0.*
