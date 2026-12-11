# Änderungen

Was sich in jeder Version geändert hat, das Neueste oben. Das Dashboard zeigt diese Einträge auch: Klick unten im Menü
auf die Versionsnummer.

## 1.3.1 (Beta) · 2026-12-12

### Neu
- Die Leiter unter Gruppen → Rechte hat eine fünfte Spalte: welche Gruppen eine Gruppe an Leute vergeben darf. Das geht
  wie bei Discord: Klick die stärkste Gruppe an, alle darunter sind dabei, an Gruppen darüber kommt sie nie heran. Die
  Karte „Gruppe an Leute vergeben“ fällt bei Servergruppen weg, bei Channel-Gruppen bleibt sie.
- Einzelne Gruppen dürfen nur den Musikbot verschieben. Such seine Gruppe unter Bot → Musikbot → Einstellungen aus, dann
  hat jede Gruppe unter der Leiter den Schalter „Den Musikbot verschieben“. Wer andere verschieben darf, darf es immer.
- „Zahlen nach Rangfolge setzen“: Passen die Zahlen in TeamSpeak nicht zu deiner Rangfolge, zeigt die Seite, was im Weg
  ist und wo. Ein Knopf setzt alle, und du siehst vorher, was jede Gruppe bekommt oder verliert. Kann das Vergeben von
  Gruppen nicht der Rangfolge folgen, sagt sie das und lässt es, wie es ist.

### Verbessert
- Neue Meldungen: Sie kommen von rechts herein, mit Symbol und Farbe für fertig, Fehler, Warnung und Hinweis. Ein Balken
  zeigt, wie lange sie bleiben. Fehler bleiben, bis du sie schließt, und werden nicht mehr abgeschnitten.
- Passt eine Änderung wegen einer anderen Gruppe nicht, hat die Meldung einen Knopf, der zu dieser Gruppe führt.
- Wichtige Updates fallen im Dashboard auf und sagen, worum es geht. Nach „Später“ kommt der Hinweis am nächsten Tag
  wieder.
- „Was ist neu“ zeigt die Änderungen und nicht mehr die Danksagung am Anfang der Veröffentlichung.

### Behoben
- Eine Gruppe konnte eine niedrigere nicht vergeben, wenn eine Gruppe dazwischen andere Zahlen hatte („dürfen jeweils
  Gruppen vergeben, die die andere nicht darf“). Das löst der Bot jetzt selbst und sagt, welche Gruppen sie dann auch
  vergeben dürfen. Eine Gruppe ohne Admin-Rechte darf so nie eine Gruppe für Admins vergeben oder eine, die nur über die
  Webseite vergeben wird.

## 1.3.0 (Beta) · 2026-12-11

### Danke
- TS6Hambot kann jetzt Türkisch, übersetzt von [Kaan Baha Sever](https://github.com/KaanBahaSever). Danke, Kaan! Auswählen
  unter Mein Konto mit `Türkçe`. Ein paar neue Texte sind noch englisch, sie folgen in 1.3.1. Von Kaan ist auch
  [Panda](https://github.com/KaanBahaSever/panda), der Musikbot für TeamSpeak 6, den wir empfehlen.
- [DonLuxa](https://community.teamspeak.com/u/donluxa) aus dem
  [TeamSpeak-Forum](https://community.teamspeak.com/t/hambot-aurora-a-dark-theme-for-teamspeak-6-6-colours/65966)
  wollte mehr vom Theme und den Bot allein zu seinem TeamSpeak in Docker dazustellen. Dank ihm hat das Theme jetzt drei
  Versionen und 13 Farben, und es gibt ein Docker-Setup nur für den Bot (siehe unten).

### Neu
- „Neue Gruppe“ unter Gruppen → Rechte: Name eintippen, aussuchen, mit wessen Rechten sie startet, und ihren Platz in
  der Rangfolge wählen. Die Power rechnet der Bot aus, die anderen Gruppen behalten ihre Rechte. Passen die
  Zahlen auf deinem Server noch nicht zur Rangfolge, sagt die Seite vor dem Speichern, welche Gruppen sich mit ändern.
- Erstellt jemand eine Gruppe im TeamSpeak-Programm, fragt die Seite, wo sie hingehört. Du kannst sie auch so lassen.
- Die Kacheln „Online“ und „Heute da gewesen“ vergleichen mit den letzten 7 Tagen zur gleichen Uhrzeit, z. B. „↑ 2 zum
  7-Tage-Schnitt“. Weniger Leute sind kein Fehler, deshalb wird es nie rot.
- „Jetzt prüfen“ unter Verwaltung → Verbindung fragt GitHub sofort nach einer neuen Version, statt auf die tägliche
  Prüfung zu warten.
- Theme Hambot Aurora 1.9: drei Versionen in einer Zip. Standard wie bisher, Vollbild (Baum und Chat als eine Fläche)
  und Überall (Punkte und Schein auch in Seitenleiste und Kopfleiste). 13 Farben statt 6. Jeder Ordner in der Zip hat
  seine Lizenz dabei.
- Docker, nur der Bot: `install/docker/docker-compose.bot.yml` bringt den Bot zu einem TeamSpeak, der schon in Docker
  läuft. Der Bot kommt in dessen Docker-Netz, legt das Zertifikat für die Web Query an, und dein TS-Server braucht nur
  ein paar Zeilen in seiner Compose-Datei oder ein paar Optionen bei `docker run`. Die Einrichtung im Browser zeigt sie
  und sagt, was zu tun ist, wenn der Bot deinen TS-Container nicht findet.
- Die Einrichtung hat einen eigenen Schritt für die Allowlist, damit der TS-Server den Bot nicht bremst. Du kannst ihn
  überspringen. Bei „Docker, nur der Bot“ trägt sich der Bot selbst ein und bleibt auch nach Updates drin, mit einem
  Schalter unter Verwaltung → Verbindung.

### Verbessert
- Getestet mit dem TeamSpeak-6-Server 6.0.0-beta15 (10. Dezember 2026). beta14 geht auch, wir empfehlen beta15. Mach vor
  dem Update eine Sicherung von deinem TS-Server: Eine ältere Version startet mit der neuen Datenbank nicht mehr.
- Die Rechte der Gruppen sind in Karten nach Thema sortiert, und bei jedem Schalter steht in einer Zeile, was er macht.
- Verschieben, werfen und bannen ist jetzt eine Leiter: Klick die stärkste Gruppe an, bei der es noch erlaubt ist, alle
  darunter sind dabei. Die Power-Zahlen stehen daneben.
- Wer in einen Channel darf, Dateien hochladen oder eine Gruppe vergeben darf, wählst du in einer Liste zum Ankreuzen.
  Sie sagt schon vor dem Klick, welche Gruppen mitkommen, denn TeamSpeak rechnet mit Stufen.
- Beim Speichern der Rechte ändert sich nur, was du bearbeitet hast, auch aus einem älteren Tab. Von Hand gesetzte
  Zahlen in TeamSpeak bleiben. Nur Sprech-Power und wer sieht, wer drin ist, setzt das Speichern eines Channels neu. Das
  sagt die Seite vorher.
- Verschiebst du eine Gruppe in der Rangfolge, können sich Channels für weitere Gruppen öffnen, z. B. der Channel der
  Moderatoren, wenn sie nach unten rutschen. Die Seite zeigt jetzt vor dem Speichern, welche Channels für wen aufgehen,
  und fragt nach. Bisher gingen sie einfach auf.
- Passen die Zahlen in TeamSpeak nicht zur Rangfolge, zeigt die Seite, wer wirklich was darf und wer eine Gruppe sonst
  noch vergeben kann.
- Das Menü schwebt neben der Seite mit Glas-Optik und lässt sich mit dem runden Pfeil am Rand auf Icons einklappen.
  Eingeklappt stehen die Namen als Hinweis neben den Icons. Der Browser merkt es sich.
- Klarere Ebenen: Der Hintergrund ist dunkler, das Menü hebt sich besser ab, und die Karten sind ein tieferes Schwarz
  statt Grau. Das Glas vom Menü behält die Seitenfarbe dahinter.
- Blasse Texte sind besser lesbar, in Hell und Dunkel: leere Channels, die Zeile mit den Rängen in der Gruppenliste und
  die Buchstaben auf den Avataren.
- Auf großen Bildschirmen wird die Seite bis 2400 px breit. Die Übersicht bekommt eine Live-Spalte für „Wer ist da“,
  und alle Kartenkanten liegen in einer Flucht. Bei Bildschirmen bis 1250 px Höhe passt die Übersicht auf einen
  Bildschirm.
- Einstellungsseiten zeigen ihre Karten in Spalten von 480 bis 720 px, so bleiben Text und Schalter nah beieinander.
- Die Seitenschublade gleitet weich herein, und die Karten machen ihr weich Platz, statt zu springen. Der Kopf mit
  Datum und Hell/Dunkel bleibt in seiner Ecke.
- Beim Öffnen einer Seite kommen die Karten kurz nacheinander herein, beim automatischen Neuladen nicht.
- Meldungen erscheinen unten rechts mit einem kleinen Ring, der abläuft. Mit der Maus darauf bleibt die Meldung
  stehen, × schließt sie. Längere Meldungen bleiben länger.
- Geht etwas schief, sagt die Meldung jetzt auch, was als Nächstes zu tun ist.
- Alle Auswahllisten sehen gleich aus und funktionieren gleich, auch im Channel-Baum und im Spieleserver-Assistenten.
  Sie gehen dort auf, wo Platz ist, haben ab 11 Einträgen ein Suchfeld, und Pos1, Ende oder ein Buchstabe springen in
  der Liste.
- Knöpfe nur mit Icon zeigen einen kurzen Hinweis, wo das Icon allein nicht sagt, was passiert.
- Auf Touch-Geräten ist jeder Knopf und jedes Feld mindestens 44 × 44 px groß zum Antippen.
- Die Einrichtung zeigt, wie weit man ist, gegen Ende mit „Fast geschafft: noch 2 Schritte“.
- Ecken und Abstände folgen einer Skala, so passen alle Seiten zusammen. Browser, die Apple-Ecken können, zeigen sie.
- Das Seitenmenü schließt schneller, als es aufgeht.
- Listen, die scrollen, halten etwas Abstand zu ihrem Scrollbalken.
- Screenreader: Jedes Feld hat einen Namen, es gibt einen Link „Zum Inhalt springen“, und Schalter sagen, ob sie an
  sind.
- Die Bausteine-Seite (`/components`, nur Admin) ist jetzt englisch.
- Eine Sprachdatei mit seltsamem Namen (zu lang, Steuerzeichen oder Markup) zeigt stattdessen ihr Kürzel.

### Behoben
- Auf einem neuen TeamSpeak-Server hielt der Bot Guest und Normal für Admin-Gruppen. Konten ohne Admin-Rechte konnten
  deshalb niemandem die Gruppe Normal geben.
- Gruppen, die API-Keys oder Query-Logins für andere anlegen oder den ganzen Server sichern und laden können, zählen
  jetzt als Admin-Gruppen. Konten ohne Admin-Rechte können sie niemandem geben.
- Die Kopie einer Gruppe, die nur die Website vergeben darf, ist jetzt auch geschützt.
- Die Gruppe der Bots („Bot“) kann nur noch das Admin-Konto geben oder wegnehmen. Vorher konnten das auch Konten ohne
  Admin-Rechte, und wer in dieser Gruppe ist, wird von der Falle nicht gekickt.
- Eine kaputte Antwort des TeamSpeak-Servers blockiert das Speichern der Rechte nicht mehr bis zum Neustart.
- Nach dem Wechsel auf einen anderen TeamSpeak-Server liest der Bot dessen Rechte neu, statt die alten zu nehmen.
- Beim Speichern der Rangfolge bleibt jetzt erhalten, dass eine Gruppe ihre eigene Stufe verschieben, werfen oder bannen
  darf.
- Ist im System „Bewegung reduzieren“ an, verschwindet die Meldung nach dem Speichern jetzt wieder.

## 1.2.0 (Beta) · 2026-12-05

### Neu
- Theme für den TeamSpeak-6-Client: [Hambot Aurora](https://github.com/NennMichSchinken/TS6Hambot/tree/main/theme) bringt den Look des Dashboards
  in TeamSpeak, mit dunklen Flächen, dem Punkteraster und einer sanften Aurora in sechs Akzentfarben.
  `hambot-aurora-theme.zip` gibt es in der [Release auf GitHub](https://github.com/NennMichSchinken/TS6Hambot/releases/latest).
- Übersetzen ohne Python: `languages/template.json` enthält alle Texte mit leeren Anführungszeichen und eine kurze
  Anleitung. Herunterladen, nach der Sprache umbenennen (z. B. `fr.json`), in einem einfachen Texteditor ausfüllen
  und als Issue oder Pull Request schicken.

### Verbessert
- Sprachdateien sind nach Seiten in Menü-Reihenfolge gruppiert (Menü, Channels, Gruppen, Spieleserver, …), mit
  einer kurzen Anleitung oben und allen Übersetzungen in derselben Spalte. So sieht man leicht, was noch fehlt.
- `python tools/languages.py <code>` zählt die fehlenden Texte pro Seite und zeigt bei einem fehlenden Komma oder
  Anführungszeichen die Zeile, statt eine kaputte Datei zu überschreiben. Die Datei wird erst geschrieben, wenn sie
  vollständig ist, und jede Übersetzung, die wegfällt, weil der Code ihren englischen Text nicht mehr hat, wird
  aufgelistet.

### Sicherheit
- Übersetzungen kommen jetzt auch von außen, deshalb wird jede vor dem Einsatz geprüft: Sie darf nur die
  `{Platzhalter}` des englischen Texts nutzen, ohne eigene Attribute, Schlüssel oder Formate (damit hätte man
  Einstellungen auslesen oder riesige Texte bauen können), und keine zusätzlichen `<` `>` `"` `'`, die einen Tag
  öffnen oder ein Attribut beenden könnten. Ein gerader Apostroph wird zu ’. Eine Übersetzung, die nicht passt oder
  beim Einsetzen scheitert, erscheint auf Englisch.
- Eine kaputte Sprachdatei wird übersprungen, die Konsole nennt Zeile und Spalte. Ebenso eine, die größer als 2 MB
  oder zu tief verschachtelt ist, statt den Bot anzuhalten.

## 1.1.2 (Beta) · 2026-12-03

### Neu
- Musikbot-Seite: sagt jetzt, dass TS6Hambot keinen eigenen Musikbot mitbringt und nur auf den auf deinem Server
  aufpasst. Ohne Musikbot gibt es eine Einrichtungs-Karte statt leerer Status-Karten.
- Empfohlener Musikbot: [Panda](https://github.com/KaanBahaSever/panda) von Kaan Baha Sever, mit den Schritten zum
  Einrichten. TS6Hambot verlinkt nur auf Panda und steuert ihn nie, die Musik bleibt in Panda.

### Sicherheit
- Panel- und Skript-Keys gehen nur noch an geprüfte Adressen: https mit Hostnamen, kein `user:passwort@`, keine
  Link-Local- oder Cloud-Metadaten-Adressen (`169.254.x`, `fe80::`, Alibaba, Azure, AWS-IPv6), kein `0.x` und kein
  Multicast, auch nicht versteckt in einer IPv6-Adresse. Das eigene Netz und dieser Rechner bleiben erlaubt, dort
  laufen Panels oft.
- Der Bot verbindet sich genau mit der geprüften Adresse, der Name kann also nicht eine Sekunde später woanders
  hinzeigen (DNS-Rebinding). Ein Name, der sich nicht finden lässt, ist jetzt ein Fehler, statt trotzdem versucht zu
  werden.
- Server-IDs von Panels werden geprüft, bevor sie in die Adresse kommen. Solche Fehler in der Einrichtung sagen jetzt,
  was falsch ist, statt „hat nicht geantwortet“.

### Behoben
- Musikbot-Seite: Ein Admin sah „Ein Admin kann ihn hier einrichten.“, solange der Bot nicht mit dem TS-Server
  verbunden war.

### Danke
- An [Kaan Baha Sever](https://github.com/KaanBahaSever) für die Erlaubnis, Panda hier zu empfehlen.

## 1.1.1 (Beta) · 2026-12-03

### Behoben
- Änderungen: die Seite dahinter scrollt nicht mehr mit, solange das Fenster offen ist.
- Änderungen: nach dem Öffnen über einen Link konnte die Seite nach dem Schließen gesperrt bleiben.
- Das Versions-Badge im README zeigte noch 1.0.1. Es wird jetzt aus der Versionsnummer des Bots erzeugt.

## 1.1.0 (Beta) · 2026-12-03

### Neu
- Heller Modus: unter Mein Konto → Darstellung System, Hell oder Dunkel wählen, für jedes Konto einzeln.
- Sonne/Mond-Knopf oben rechts auf jeder Seite: wechselt mit einem Klick zwischen hell und dunkel.
- Versionsnummer unten im Menü, nach einem Update mit dem Chip „Neu“ und diesen Änderungen.

### Verbessert
- Handy-Menü: ein echter Knopf für Screenreader, Esc schließt es, es geht auch ohne JavaScript.
- Die Knöpfe der Schnellauswahl brechen auf kleinen Bildschirmen um, breite Tabellen scrollen in ihrer Karte.
- Diagramm „Heute online“: Platz für die Beschriftung „jetzt“ und eine ruhigere Achse.
- Seitenleisten liegen auf mittelbreiten Bildschirmen über einer dunklen Ebene, statt die Karten zu quetschen.
- Das + zwischen den Rängen bleibt auf Touch-Bildschirmen sichtbar.
- Zahlenfelder mit Pfeilen nehmen 0.5 und 0,5, Felder für ganze Zahlen bleiben ganz.
- Ein kaputter Spieleserver hält nicht mehr den Status aller anderen auf.
- Die letzten deutschen Texte im Code lassen sich jetzt übersetzen.

### Sicherheit
- Passwörter: 12 bis 256 Zeichen, leicht zu erratende werden abgelehnt, gespeichert mit PBKDF2 (600.000 Runden).
  Ältere Passwörter werden bei der nächsten Anmeldung erneuert.
- Fehlversuche beim Anmelden sind pro Adresse und pro Konto begrenzt; Einmal-Codes sind gesalzen und gelten nur einmal.
- Konto löschen oder Passwort ändern meldet es überall ab. Startpasswörter müssen zuerst geändert werden.
- Freundes-Konten können keine Servergruppen vergeben, die den Server verändern dürfen.
- Formulare zählen nur, wenn sie vom Dashboard selbst kommen (Origin und Sec-Fetch-Site geprüft); zu große werden
  abgelehnt.
- manage.json und data.json werden sicher in einem Schritt gespeichert, ein Absturz hinterlässt keine halbe Datei.
- Gespeicherte API-Keys bleiben nur bei derselben Serveradresse.
- Spieleserver: die Suche im internen Netz läuft nur, wenn sie für diesen Server eingeschaltet ist.
- Unverschlüsselte Web-Query-Verbindungen gehen nur ins eigene Netz.
- Falle: ein Nickname kann keinem anderen mehr die Schuld zuschieben, ein Name wie der des Musikbots schützt nicht
  mehr, später angelegte Gruppen sind geschützt, und Ausschalten nimmt das Vergaberecht wieder zurück.
- Antworten von TS-Server, Twitch, GitHub und Spieleservern sind in der Größe begrenzt und werden geprüft.
- Kein Server-Kopf und keine Fehlerdetails für Besucher. HSTS nur, wenn es eingeschaltet ist.
- Pterodactyl-Egg: automatische Updates standardmäßig aus, sichereres Update-Skript.

### Danke
- An [Kaan Baha Sever](https://github.com/KaanBahaSever), der den Musikbot [Panda](https://github.com/KaanBahaSever/panda)
  macht, für das Sicherheits- und UI-Review, auf dem diese Version größtenteils beruht.

## 1.0.1 (Beta) · 2026-11-30

### Verbessert
- Code, Einstellungen und Daten haben jetzt englische Namen; Deutsch ist eine Übersetzung (languages/de.json). Ältere
  Einstellungen werden beim Start automatisch umbenannt, nach einer Sicherung.
- README mit Bildschirmfotos und einer Demo des Dashboards auf GitHub Pages.
- Durchgehend englische Texte im Dashboard, deutsche Reste übersetzt.

### Behoben
- Schriften, Links, die Seitenleisten ohne JavaScript öffnen, und ein paar Texte, die deutsch geblieben waren.

## 1.0.0 (Beta) · 2026-11-29

### Neu
- Erste öffentliche Version: Dashboard mit Übersicht, Statistik, Aktivität, Channels, Gruppen, Spieleservern, Musikbot,
  Funktionen (AFK, Willkommen, eigene Räume), Rängen, Twitch, Falle und Konten für Freunde.
