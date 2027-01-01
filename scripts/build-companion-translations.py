#!/usr/bin/env python3
"""Generate Qt Linguist sources and compile companion translation catalogues."""

import os
import shutil
import subprocess
import sys
import sysconfig
import xml.etree.ElementTree as ET
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "astra_downloader" / "translations"
# The strings to translate are EXTRACTED from the companion sources, never
# listed by hand.
#
# They used to be a hand-written tuple of 21 entries against a window that
# shows 138, because nothing connected the tuple to the code: every string
# added after the tuple was written simply never reached a translator, and
# the catalogues still reported themselves complete.
try:
    from extract_companion_strings import extract_all
except ImportError:  # Running from the repository root.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from extract_companion_strings import extract_all

SOURCE_STRINGS = tuple(extract_all())

CATALOGS = {
    "ar": {
        "The site would not hand over this video.":
            "الموقع لا يسلّم هذا الفيديو.",
        "The video may be private, subscriber-only, deleted, or still being processed. Check the link plays in a browser, then retry.":
            "قد يكون الفيديو خاصًا أو للمشتركين فقط أو محذوفًا أو لا يزال قيد المعالجة. تأكد من أن الرابط يعمل في المتصفح ثم أعد المحاولة.",
        "check-link-and-retry":
            "check-link-and-retry",
        "Sites":
            "المواقع",
        "Search supported sites":
            "البحث في المواقع المدعومة",
        "Search by site name or domain":
            "البحث بالاسم أو النطاق",
        "Site category":
            "فئة الموقع",
        "All categories":
            "كل الفئات",
        "Sign-in needed":
            "يلزم تسجيل الدخول",
        "Sometimes":
            "أحيانًا",
        "1 matching site.":
            "موقع واحد مطابق.",
        "{total} matching sites.":
            "{total} موقعًا مطابقًا.",
        "Showing {shown} of {total} matching sites. Narrow the search to see the rest.":
            "عرض {shown} من {total} موقع مطابق. ضيّق نطاق البحث لعرض الباقي.",
        "No sites match this search.":
            "لا توجد مواقع مطابقة لهذا البحث.",
        "Live streaming":
            "البث المباشر",
        "Social":
            "التواصل الاجتماعي",
        "Music and audio":
            "الموسيقى والصوت",
        "News and broadcast":
            "الأخبار والبث",
        "Learning":
            "التعلّم",
        "Anime":
            "أنمي",
        "Sports":
            "الرياضة",
        "Adult":
            "للبالغين",
        "Sign-ins": "تسجيلات الدخول",
        "Browser extension": "امتداد المتصفح",
        "Download": "تنزيل",
        "History": "السجل",
        "Settings": "الإعدادات",
    },
    "de": {
        "the filter took too long on this title":
            "der Filter brauchte für diesen Titel zu lange",
        "already captured":
            "bereits erfasst",
        "failed earlier, waiting to retry":
            "zuvor fehlgeschlagen, wartet auf neuen Versuch",
        "stopped retrying after repeated failures":
            "nach wiederholten Fehlern aufgegeben",
        "cancelled earlier":
            "zuvor abgebrochen",
        "Audio language":
            "Audiosprache",
        "Which audio track to download when a video has several. Automatic lets yt-dlp choose.":
            "Welche Tonspur heruntergeladen wird, wenn ein Video mehrere hat. Bei Automatisch wählt yt-dlp.",
        "Automatic audio":
            "Automatische Tonspur",
        "Original audio":
            "Originaltonspur",
        "{code} (original)":
            "{code} (Original)",
        "Automatic, or original, or a code such as es":
            "Automatisch, original oder ein Code wie es",
        "Subscription audio language":
            "Audiosprache des Abonnements",
        "When a video has several audio tracks. A missing one falls back to the default track, and the download says so.":
            "Für Videos mit mehreren Tonspuren. Fehlt die gewünschte, wird die Standardspur geladen, und der Download weist darauf hin.",
        "Use automatic, original or a language code such as en or es-419 for the audio language.":
            "Verwenden Sie für die Audiosprache automatisch, original oder einen Sprachcode wie en oder es-419.",
        "Start at":
            "Starten um",
        "Start this download later":
            "Diesen Download später starten",
        "Scheduled start time":
            "Geplante Startzeit",
        "The download waits in the queue until then. Astra Downloader has to be running at that time, and it can't wake a sleeping or switched-off PC.":
            "Der Download wartet bis dahin in der Warteschlange. Astra Downloader muss zu diesem Zeitpunkt laufen und kann einen PC im Ruhezustand oder einen ausgeschalteten PC nicht aufwecken.",
        "That start time has already passed. Pick a later one.":
            "Diese Startzeit ist bereits vorbei. Wählen Sie eine spätere.",
        "It starts at {time}.":
            "Er startet um {time}.",
        "Starts {time}":
            "Startet {time}",
        "Webhook":
            "Webhook",
        "Webhook address":
            "Webhook-Adresse",
        "Optional. Astra Downloader posts a short JSON message here when a download finishes or fails and when a subscription captures a video. Leave it blank to turn this off. Local and private network addresses are refused, and the address stays out of settings exports.":
            "Optional. Astra Downloader sendet hierher eine kurze JSON-Nachricht, wenn ein Download abgeschlossen ist oder fehlschlägt und wenn ein Abonnement ein Video erfasst. Lassen Sie das Feld leer, um dies auszuschalten. Lokale und private Netzwerkadressen werden abgelehnt, und die Adresse bleibt aus Einstellungsexporten heraus.",
        "Enter a public http or https webhook address with no user name or password, or leave this blank.":
            "Geben Sie eine öffentliche http- oder https-Webhook-Adresse ohne Benutzernamen und Passwort ein oder lassen Sie das Feld leer.",
        "the title does not match the include pattern":
            "der Titel passt nicht zum Einschlussmuster",
        "the title matches the exclude pattern":
            "der Titel passt zum Ausschlussmuster",
        "uploaded before the date":
            "vor dem Datum hochgeladen",
        "a filter could not be read":
            "ein Filter konnte nicht gelesen werden",
        "Only download videos whose title":
            "Nur Videos herunterladen, deren Titel",
        "matches, for example tutorial|review":
            "passt, zum Beispiel tutorial|review",
        "Include titles matching":
            "Passende Titel einschließen",
        "does not match, for example #shorts":
            "nicht passt, zum Beispiel #shorts",
        "Skip titles matching":
            "Passende Titel überspringen",
        "Uploaded on or after":
            "Hochgeladen am oder nach",
        "Any date, or 2026-01-31":
            "Beliebiges Datum oder 2026-01-31",
        "Preview scan":
            "Scan-Vorschau",
        "List what a scan with these filters would download and skip. Nothing is queued or recorded.":
            "Zeigt, was ein Scan mit diesen Filtern herunterladen und überspringen würde. Nichts wird eingereiht oder vermerkt.",
        "Patterns are regular expressions matched anywhere in the title, ignoring case. Videos a filter skips stay unrecorded, so loosening it later lets them through.":
            "Muster sind reguläre Ausdrücke, die irgendwo im Titel gesucht werden, ohne auf Groß- und Kleinschreibung zu achten. Von einem Filter übersprungene Videos werden nicht vermerkt. Lockern Sie ihn später, kommen sie also durch.",
        "Preview scan result":
            "Ergebnis der Scan-Vorschau",
        "Checking the source. This can take a moment.":
            "Die Quelle wird geprüft. Das kann einen Moment dauern.",
        "A scan would download {matched} and skip {skipped}.":
            "Ein Scan würde {matched} herunterladen und {skipped} überspringen.",
        "Would download ({count})":
            "Würde herunterladen ({count})",
        "Would skip ({count})":
            "Würde überspringen ({count})",
        "One JSON object per profile. Match a domain automatically, or choose a profile for one download in the paste box. Supported defaults include download type, format, quality, audio language, proxy, impersonation and request pacing. DownloadFolder puts the site's files in a folder inside the download folder, and MaxConcurrent limits how many of its downloads run at once. A default applies when the request does not set that field itself, so a browser-extension or subscription download for the domain uses it too; do not put cookies or passwords here.":
            "Ein JSON-Objekt pro Profil. Ordnen Sie automatisch eine Domain zu oder wählen Sie ein Profil für einen einzelnen Download im Eingabefeld. Unterstützte Vorgaben umfassen Downloadtyp, Format, Qualität, Audiosprache, Proxy, Impersonation und Anfragepausen. DownloadFolder legt die Dateien der Website in einem Ordner innerhalb des Downloadordners ab, und MaxConcurrent begrenzt, wie viele ihrer Downloads gleichzeitig laufen. Eine Vorgabe greift, wenn die Anfrage das Feld nicht selbst setzt, sodass auch ein Download über die Browsererweiterung oder ein Abonnement sie verwendet; speichern Sie hier keine Cookies oder Passwörter.",
        "Optional yt-dlp output template, relative to the folder above (e.g. %(uploader)s/%(title)s.%(ext)s). Must keep %(ext)s. A field some videos lack can carry a fallback, as in %(playlist_title|Singles)s. Text fields are length-bounded on save so long titles cannot overrun the maximum path length. Blank uses the default.":
            "Optionale yt-dlp-Ausgabevorlage, relativ zum Ordner oben (z. B. %(uploader)s/%(title)s.%(ext)s). %(ext)s muss erhalten bleiben. Ein Feld, das manchen Videos fehlt, kann einen Ersatzwert tragen, etwa %(playlist_title|Singles)s. Textfelder werden beim Speichern in der Länge begrenzt, damit lange Titel die maximale Pfadlänge nicht überschreiten. Leer verwendet den Standard.",
        "The site would not hand over this video.":
            "Die Website gibt dieses Video nicht heraus.",
        "The video may be private, subscriber-only, deleted, or still being processed. Check the link plays in a browser, then retry.":
            "Das Video ist möglicherweise privat, nur für Abonnenten, gelöscht oder wird noch verarbeitet. Prüfen Sie, ob der Link im Browser abspielt, und versuchen Sie es dann erneut.",
        "check-link-and-retry":
            "check-link-and-retry",
        "Sites":
            "Websites",
        "Search supported sites":
            "Unterstützte Websites durchsuchen",
        "Search by site name or domain":
            "Nach Name oder Domain suchen",
        "Site category":
            "Website-Kategorie",
        "All categories":
            "Alle Kategorien",
        "Sign-in needed":
            "Anmeldung erforderlich",
        "Sometimes":
            "Manchmal",
        "1 matching site.":
            "1 passende Website.",
        "{total} matching sites.":
            "{total} passende Websites.",
        "Showing {shown} of {total} matching sites. Narrow the search to see the rest.":
            "{shown} von {total} passenden Websites werden angezeigt. Grenzen Sie die Suche ein, um den Rest zu sehen.",
        "No sites match this search.":
            "Keine Website entspricht dieser Suche.",
        "Live streaming":
            "Livestreaming",
        "Social":
            "Soziale Netzwerke",
        "Music and audio":
            "Musik und Audio",
        "News and broadcast":
            "Nachrichten und Rundfunk",
        "Learning":
            "Lernen",
        "Anime":
            "Anime",
        "Sports":
            "Sport",
        "Adult":
            "Erwachsene",
        "Extension server":
            "Erweiterungsserver",
        "Stopped":
            "Gestoppt",
        "Server offline":
            "Server offline",
        "Local only · token required":
            "Nur lokal · Token erforderlich",
        "Start server":
            "Server starten",
        "Copy endpoint":
            "Endpunkt kopieren",
        "Open folder":
            "Ordner öffnen",
        "Active":
            "Aktiv",
        "In progress":
            "Läuft",
        "Completed":
            "Abgeschlossen",
        "This session":
            "Diese Sitzung",
        "Uptime":
            "Laufzeit",
        "Since launch":
            "Seit dem Start",
        "Port":
            "Port",
        "Local API":
            "Lokale API",
        "Clear":
            "Leeren",
        "Review diagnostics":
            "Diagnose prüfen",
        "Download":
            "Herunterladen",
        "More options":
            "Weitere Optionen",
        "Fewer options":
            "Weniger Optionen",
        "Show checks":
            "Prüfungen anzeigen",
        "Hide checks":
            "Prüfungen ausblenden",
        "Show each download readiness check and its repair action.":
            "Jede Download-Prüfung und ihre Reparaturaktion anzeigen.",
        "Checking the common causes of a failed download...":
            "Die häufigen Ursachen für fehlgeschlagene Downloads werden geprüft...",
        "Download health summary":
            "Zusammenfassung der Download-Bereitschaft",
        "Checking download readiness…":
            "Download-Bereitschaft wird geprüft...",
        "One check needs repair. Open the checks to see the fix.":
            "Eine Prüfung muss repariert werden. Öffnen Sie die Prüfungen für die Lösung.",
        "{count} checks need repair. Open the checks to see the fixes.":
            "{count} Prüfungen müssen repariert werden. Öffnen Sie die Prüfungen für die Lösungen.",
        "One check needs attention. Downloads can still run.":
            "Eine Prüfung braucht Aufmerksamkeit. Downloads können trotzdem verfügbar sein.",
        "{count} checks need attention. Downloads can still run.":
            "{count} Prüfungen brauchen Aufmerksamkeit. Downloads können trotzdem verfügbar sein.",
        "All {count} checks passed. Downloads are ready.":
            "Alle {count} Prüfungen bestanden. Downloads sind bereit.",
        "Save to":
            "Speichern unter",
        "Restore":
            "Wiederherstellen",
        "Dismiss":
            "Ausblenden",
        "0 / 200 jobs":
            "0 / 200 Aufträge",
        "Pause intake":
            "Annahme pausieren",
        "Resume queue":
            "Warteschlange fortsetzen",
        "Clear history":
            "Verlauf löschen",
        "Undo clear":
            "Löschen rückgängig",
        "Undo remove":
            "Entfernen rückgängig",
        "Undo import":
            "Import rückgängig",
        "The sign-in was restored.":
            "Die Anmeldung wurde wiederhergestellt.",
        "The subscription was restored.":
            "Das Abonnement wurde wiederhergestellt.",
        "Restore settings and subscriptions changed by the last import.":
            "Durch den letzten Import geänderte Einstellungen und Abonnements wiederherstellen.",
        "Could not restore the imported settings. The Undo snapshot is still available; check disk space and permissions, then retry.":
            "Die importierten Einstellungen konnten nicht wiederhergestellt werden. Der Rückgängig-Schnappschuss ist weiterhin verfügbar; prüfen Sie Speicherplatz und Berechtigungen und versuchen Sie es erneut.",
        "No sign-in removal is available to undo.":
            "Keine entfernte Anmeldung zum Wiederherstellen verfügbar.",
        "Subscription removed. Downloaded files were not deleted.":
            "Abonnement entfernt. Heruntergeladene Dateien wurden nicht gelöscht.",
        "No subscription removal is available to undo.":
            "Kein entferntes Abonnement zum Wiederherstellen verfügbar.",
        "No settings import is available to undo.":
            "Kein Einstellungen-Import zum Rückgängigmachen verfügbar.",
        "Settings were restored, but some imported subscriptions remain.":
            "Einstellungen wurden wiederhergestellt, aber einige importierte Abonnements sind noch vorhanden.",
        "Settings import undone.":
            "Einstellungen-Import rückgängig gemacht.",
        "Could not restore the stored sign-in.":
            "Die gespeicherte Anmeldung konnte nicht wiederhergestellt werden.",
        "Could not restore the subscription.":
            "Das Abonnement konnte nicht wiederhergestellt werden.",
        "Closing now will cancel {count} active downloads.":
            "Beim Schließen werden {count} aktive Downloads abgebrochen.",
        "Filter settings":
            "Einstellungen filtern",
        "Search settings by name or group":
            "Einstellungen nach Name oder Gruppe durchsuchen",
        "No settings match this search.":
            "Keine Einstellungen entsprechen dieser Suche.",
        "Language":
            "Sprache",
        "Theme":
            "Erscheinungsbild",
        "System default":
            "Systemstandard",
        "Dark":
            "Dunkel",
        "Light":
            "Hell",
        "System default follows the operating system appearance.":
            "Der Systemstandard folgt dem Erscheinungsbild des Betriebssystems.",
        "Language changes apply after restarting Astra Downloader.":
            "Sprachänderungen werden nach einem Neustart von Astra Downloader angewendet.",
        "Import and export":
            "Import und Export",
        "Restore defaults":
            "Standards wiederherstellen",
        "Restore the editable settings to their shipped defaults.":
            "Bearbeitbare Einstellungen auf die mitgelieferten Standards zurücksetzen.",
        "Settings already use their defaults.":
            "Die Einstellungen verwenden bereits ihre Standards.",
        "Could not restore defaults. Nothing changed; check disk permissions and retry.":
            "Standards konnten nicht wiederhergestellt werden. Nichts wurde geändert; prüfen Sie die Berechtigungen und versuchen Sie es erneut.",
        "SponsorBlock categories":
            "SponsorBlock-Kategorien",
        "(Using SponsorBlock)":
            "(Using SponsorBlock)",
        "SponsorBlock data and API are licensed CC BY-NC-SA 4.0; Astra Downloader is MIT.":
            "Daten und API von SponsorBlock stehen unter CC BY-NC-SA 4.0; Astra Downloader steht unter MIT.",
        "Restored defaults for {count} settings: {names}.":
            "Standards für {count} Einstellungen wiederhergestellt: {names}.",
        "Settings restored and server restarted.":
            "Einstellungen wiederhergestellt und Server neu gestartet.",
        "Settings restored. Restart Astra Downloader to apply the language.":
            "Einstellungen wiederhergestellt. Starten Sie Astra Downloader neu, um die Sprache anzuwenden.",
        "Export filtered":
            "Gefilterte exportieren",
        "0 of 0 retained":
            "0 von 0 behalten",
        "Previous":
            "Zurück",
        "Next":
            "Weiter",
        "Add subscription":
            "Abonnement hinzufügen",
        "Subscriptions are ready when the local companion is running.":
            "Abonnements sind verfügbar, sobald die lokale Anwendung läuft.",
        "Read from browser":
            "Aus dem Browser lesen",
        "Import cookies.txt":
            "cookies.txt importieren",
        "Connection":
            "Verbindung",
        "Profile":
            "Profil",
        "Site profiles":
            "Site-Profile",
        "Site profile":
            "Site-Profil",
        "Site profile summary":
            "Zusammenfassung des Site-Profils",
        "Automatic site profile":
            "Automatisches Site-Profil",
        "No profile (one-off)":
            "Kein Profil (einmalig)",
        "No site profile for this download.":
            "Kein Site-Profil für diesen Download.",
        "Named site profiles":
            "Benannte Site-Profile",
        'Example: [{"Name":"YouTube archive","Domain":"youtube.com","VideoFormat":"mp4","Quality":"1080"}]':
            'Beispiel: [{"Name":"YouTube archive","Domain":"youtube.com","VideoFormat":"mp4","Quality":"1080"}]',
        "Automatic matching is on; no profile matches this link.":
            "Die automatische Zuordnung ist aktiv; kein Profil passt zu diesem Link.",
        "Using site profile: {name}.":
            "Site-Profil wird verwendet: {name}.",
        "Reveal":
            "Anzeigen",
        "Copy":
            "Kopieren",
        "Regenerate":
            "Neu erzeugen",
        "Storage":
            "Speicherort",
        "Filename template preview":
            "Vorschau der Dateinamensvorlage",
        "Use Windows-safe filenames":
            "Windows-sichere Dateinamen verwenden",
        "Ask yt-dlp to replace characters and names that Windows cannot store.":
            "yt-dlp soll Zeichen und Namen ersetzen, die Windows nicht speichern kann.",
        "Browse":
            "Durchsuchen",
        "Confirm folder":
            "Ordner bestätigen",
        "Open extension pairing":
            "Erweiterungskopplung öffnen",
        "Post-processing":
            "Nachbearbeitung",
        "Write info JSON sidecar":
            "Info-JSON als Begleitdatei schreiben",
        "Write media-server NFO sidecar":
            "NFO-Begleitdatei für Medienserver schreiben",
        "Write Kodi/Jellyfin-compatible NFO metadata beside downloaded media and create tvshow.nfo and season.nfo for channel folders.":
            "Kodi/Jellyfin-kompatible NFO-Metadaten neben heruntergeladenen Medien schreiben und tvshow.nfo sowie season.nfo für Kanäle erstellen.",
        "Write description sidecar":
            "Beschreibung als Begleitdatei schreiben",
        "Write thumbnail sidecar":
            "Vorschaubild als Begleitdatei schreiben",
        "Split chapters into files":
            "Kapitel in einzelne Dateien aufteilen",
        "Start live streams from the beginning":
            "Livestreams von Anfang an starten",
        "Live-video retry interval":
            "Intervall für Live-Video-Wiederholungen",
        "Archive output":
            "Archiv-Ausgabe",
        "Optional sidecars, chapter splitting and live-event controls. These do not change the existing embed options.":
            "Optionale Begleitdateien, Kapitelaufteilung und Live-Ereignissteuerung. Die bestehenden Einbettungsoptionen bleiben unverändert.",
        "0 disables live-event retries; otherwise yt-dlp retries at this interval within a bounded wait window.":
            "0 deaktiviert Wiederholungen für Live-Ereignisse; andernfalls versucht yt-dlp innerhalb eines begrenzten Wartefensters in diesem Intervall erneut.",
        "Preview unavailable until the template is valid.":
            "Die Vorschau ist verfügbar, sobald die Vorlage gültig ist.",
        "The template preview uses a reserved Windows name.":
            "Die Vorlagenvorschau verwendet einen reservierten Windows-Namen.",
        "The rendered template path is too long for Windows.":
            "Der gerenderte Vorlagenpfad ist für Windows zu lang.",
        "Reserved Windows name in preview: {name}.":
            "Reservierter Windows-Name in der Vorschau: {name}.",
        "Rendered path is {length} characters; Windows maximum is {maximum}.":
            "Der gerenderte Pfad hat {length} Zeichen; das Windows-Maximum ist {maximum}.",
        "Folder or file name is too long: {name}. Windows allows {maximum} bytes per name.":
            "Ordner- oder Dateiname ist zu lang: {name}. Windows erlaubt {maximum} Bytes pro Name.",
        "Preview: {path} ({length} characters).":
            "Vorschau: {path} ({length} Zeichen).",
        "Appearance and language":
            "Darstellung und Sprache",
        "Window and tray":
            "Fenster und Infobereich",
        "Clipboard":
            "Zwischenablage",
        "Format preferences":
            "Formatwünsche",
        "Preferred video codec":
            "Bevorzugter Videocodec",
        "Preferred audio codec":
            "Bevorzugter Audiocodec",
        "Preferred frame rate":
            "Bevorzugte Bildrate",
        "Prefer the original upload over an AI upscale":
            "Original-Upload einer KI-Hochskalierung vorziehen",
        "YouTube serves AI-upscaled copies that look higher-resolution "
        "than the creator's own file and sort above it. Try the genuine "
        "source first, and fall back to an upscale only when nothing "
        "else fits.":
            "YouTube liefert KI-hochskalierte Kopien, die höher aufgelöst "
            "wirken als die Datei des Urhebers und sich davor einsortieren. "
            "Zuerst die echte Quelle versuchen und nur dann auf eine "
            "Hochskalierung zurückfallen, wenn nichts anderes passt.",
        "Playlist limits":
            "Playlist-Grenzen",
        "Maximum items":
            "Maximale Anzahl",
        "Stop after this many items from one playlist. 0 takes all of them.":
            "Nach so vielen Einträgen einer Playlist stoppen. 0 nimmt alle.",
        "Shortest item (seconds)":
            "Kürzester Eintrag (Sekunden)",
        "Skip items shorter than this, which is how a channel's shorts are left behind. 0 takes any length.":
            "Kürzere Einträge überspringen, damit die Shorts eines Kanals außen vor bleiben. 0 nimmt jede Länge.",
        "Longest item (seconds)":
            "Längster Eintrag (Sekunden)",
        "Skip items longer than this, which is how multi-hour streams are left behind. 0 takes any length.":
            "Längere Einträge überspringen, damit mehrstündige Streams außen vor bleiben. 0 nimmt jede Länge.",
        "Performance":
            "Leistung",
        "Maintenance":
            "Wartung",
        "Checking installed tools…":
            "Installierte Werkzeuge werden geprüft…",
        "Check for yt-dlp updates":
            "Nach yt-dlp-Updates suchen",
        "Reinstall ffmpeg":
            "ffmpeg neu installieren",
        "Export settings":
            "Einstellungen exportieren",
        "Import settings":
            "Einstellungen importieren",
        "Save changes":
            "Änderungen speichern",
        "Review the redacted support payload":
            "Bereinigte Supportdaten prüfen",
        "Paths, URLs, tokens, cookie-shaped values, and opaque identifiers are removed. Only copy this payload if you are comfortable sharing what remains.":
            "Pfade, URLs, Token, cookieähnliche Werte und undurchsichtige Kennungen werden entfernt. Kopieren Sie diese Daten nur, wenn Sie mit der Weitergabe des Rests einverstanden sind.",
        "Browser extension":
            "Browser-Erweiterung",
        "Server log":
            "Serverprotokoll",
        "No server events yet":
            "Noch keine Serverereignisse",
        "No events yet":
            "Noch keine Ereignisse",
        "The local API is running. Pair the browser extension or send a download to see activity here.":
            "Die lokale API läuft. Koppeln Sie die Browsererweiterung oder senden Sie einen Download, um hier Aktivitäten zu sehen.",
        "Start the local API or pair the browser extension to see recent activity here.":
            "Starten Sie die lokale API oder koppeln Sie die Browsererweiterung, um hier aktuelle Aktivitäten zu sehen.",
        "Download a video":
            "Video herunterladen",
        "Welcome to Astra Downloader":
            "Willkommen bei Astra Downloader",
        "Confirm where finished videos should go. You can change this later in Settings.":
            "Bestätigen Sie, wohin fertige Videos gespeichert werden. Sie können dies später in den Einstellungen ändern.",
        "This choice is saved once for this install.":
            "Diese Auswahl wird für diese Installation einmalig gespeichert.",
        "First-run download folder":
            "Downloadordner beim ersten Start",
        "First-run setup status":
            "Einrichtungsstatus beim ersten Start",
        "When setup finishes, pair Astra Deck from the local extension page.":
            "Wenn die Einrichtung abgeschlossen ist, koppeln Sie Astra Deck über die lokale Erweiterungsseite.",
        "Paste a video link, or several at once":
            "Videolink einfügen, auch mehrere auf einmal",
        "Video":
            "Video",
        "Audio":
            "Audio",
        "Subtitles":
            "Untertitel",
        "Clip from":
            "Ausschnitt von",
        "to":
            "bis",
    "Clip ranges apply to a single link.":
            "Ausschnitte gelten nur für einen einzelnen Link.",
        "From link":
            "Aus Link",
        "Use the timestamp in the pasted link as the clip start.":
            "Den Zeitstempel des eingefügten Links als Clipstart verwenden.",
        "Last 30 s":
            "Letzte 30 s",
        "Download only the last 30 seconds using yt-dlp.":
            "Nur die letzten 30 Sekunden mit yt-dlp herunterladen.",
        "Clip ranges are unavailable for this SABR-only link.":
            "Clipbereiche sind für diesen SABR-only-Link nicht verfügbar.",
        "History":
            "Verlauf",
        "All statuses":
            "Alle Status",
        "Complete":
            "Abgeschlossen",
        "All formats":
            "Alle Formate",
        "Newest first":
            "Neueste zuerst",
        "Oldest first":
            "Älteste zuerst",
        "Saved from":
            "Gespeichert ab",
        "through":
            "bis",
        "File":
            "Datei",
        "Subscriptions":
            "Abonnements",
        "Scan now":
            "Jetzt prüfen",
        "Remove":
            "Entfernen",
        "Recently connected":
            "Kürzlich verbunden",
        "Extensions that paired since Astra Downloader started. Remove any you don't recognize.":
            "Erweiterungen, die sich seit dem Start von Astra Downloader gekoppelt haben. "
            "Entfernen Sie alle, die Sie nicht kennen.",
        "Remove extension {id}":
            "Erweiterung {id} entfernen",
        "Firefox":
            "Firefox",
        "Chrome or Edge":
            "Chrome oder Edge",
        "Browser extension connected":
            "Browsererweiterung verbunden",
        "{browser} extension {id} can now send downloads. Click to review it on the Browser extension page.":
            "Die {browser}-Erweiterung {id} kann jetzt Downloads senden. Klicken Sie, um sie auf "
            "der Seite Browsererweiterung zu prüfen.",
        "Removed extension {id}. If it already connected, regenerate the token in Settings to cut it off. "
        "While extensions may connect without asking, it can pair again.":
            "Erweiterung {id} entfernt. Falls sie schon verbunden war, erzeugen Sie das Token in den "
            "Einstellungen neu, um sie auszusperren. Solange sich Erweiterungen ohne Nachfrage verbinden "
            "dürfen, kann sie sich erneut koppeln.",
        "Could not remove that extension. Check disk permissions and retry.":
            "Die Erweiterung konnte nicht entfernt werden. Prüfen Sie die Schreibrechte und versuchen "
            "Sie es erneut.",
        "Sign-ins":
            "Anmeldungen",
        "Add a site sign-in":
            "Website-Anmeldung hinzufügen",
        "Reading cookies from the browser…":
            "Cookies werden aus dem Browser gelesen…",
        "Settings":
            "Einstellungen",
        "Local API port":
            "Lokaler API-Port",
        "Default 9751. Change only for custom clients.":
            "Standard 9751. Nur für eigene Clients ändern.",
        "Private token":
            "Privates Token",
        "Authorizes extension requests on this computer.":
            "Autorisiert Anfragen der Erweiterung auf diesem Computer.",
        "Video download folder":
            "Ordner für Videodownloads",
        "Default destination for video downloads.":
            "Standardziel für Videodownloads.",
        "Audio download folder":
            "Ordner für Audiodownloads",
        "Leave blank to use the video folder.":
            "Leer lassen, um den Videoordner zu verwenden.",
        "Filename template":
            "Dateinamenvorlage",
        "Embed metadata":
            "Metadaten einbetten",
        "Embed thumbnail":
            "Vorschaubild einbetten",
        "Embed chapters":
            "Kapitel einbetten",
        "Download subtitles":
            "Untertitel herunterladen",
        "Generate local subtitles when no track exists":
            "Lokale Untertitel erzeugen, wenn keine Spur vorhanden ist",
        "After a video download, use the locally provisioned Whisper model to write an SRT sidecar only when yt-dlp found no subtitle track.":
            "Nach einem Videodownload das lokal bereitgestellte Whisper-Modell verwenden, um nur dann eine SRT-Begleitdatei zu schreiben, wenn yt-dlp keine Untertitelspur gefunden hat.",
        "Ready":
            "Bereit",
        "Repair needed":
            "Reparatur erforderlich",
        "Keep intermediate files":
            "Zwischendateien behalten",
        "Tracks":
            "Spuren",
        "Save as":
            "Speichern als",
        "Subtitle languages":
            "Untertitelsprachen",
        "Use SponsorBlock segments":
            "SponsorBlock-Segmente verwenden",
        "Action":
            "Aktion",
        "Remove segments":
            "Segmente entfernen",
        "Mark segments":
            "Segmente markieren",
        "With nothing ticked, every category is acted on.":
            "Ohne Auswahl werden alle Kategorien berücksichtigt.",
        "Preferences, not requirements: a link that has none of these still downloads. The MP4 container overrides them, because an editor-safe file is the point of choosing MP4.":
            "Wünsche, keine Bedingungen: Ein Link ohne diese Eigenschaften wird trotzdem heruntergeladen. Der MP4-Container hat Vorrang, denn eine schnittsichere Datei ist der Sinn von MP4.",
        "These apply when you paste a playlist or channel. A single video is never filtered by them.":
            "Gilt beim Einfügen einer Playlist oder eines Kanals. Ein einzelnes Video wird dadurch nie gefiltert.",
        "Uploaded after":
            "Hochgeladen nach",
        "A date as YYYYMMDD, or a relative one such as today-30days. Empty takes any date.":
            "Ein Datum als JJJJMMTT oder relativ wie today-30days. Leer bedeutet jedes Datum.",
        "Concurrent fragments":
            "Gleichzeitige Fragmente",
        "More can improve fast connections.":
            "Mehr kann schnelle Verbindungen beschleunigen.",
        "Simultaneous downloads":
            "Gleichzeitige Downloads",
        "How many downloads run at once.":
            "Wie viele Downloads gleichzeitig laufen.",
        "Download retries":
            "Download-Wiederholungen",
        "Retry attempts on transient network errors.":
            "Wiederholungsversuche bei vorübergehenden Netzwerkfehlern.",
        "Rate limit":
            "Geschwindigkeitsbegrenzung",
        "Optional, such as 500K or 2M.":
            "Optional, etwa 500K oder 2M.",
        "Throttle floor":
            "Drosselungsschwelle",
        "Below this rate the server is assumed to be throttling and the video is re-extracted. Empty disables it.":
            "Unterhalb dieser Rate wird eine Drosselung durch den Server angenommen und das Video neu ausgelesen. Leer deaktiviert dies.",
        "Socket timeout":
            "Socket-Zeitlimit",
        "Seconds before a stalled connection is abandoned. 0 uses yt-dlp's own default.":
            "Sekunden, bevor eine hängende Verbindung abgebrochen wird. 0 verwendet den Standard von yt-dlp.",
        "Extractor retries":
            "Extractor-Wiederholungen",
        "Retries while reading the page, before any transfer starts. 0 uses yt-dlp's own default.":
            "Wiederholungen beim Lesen der Seite, bevor eine Übertragung beginnt. 0 verwendet den Standard von yt-dlp.",
        "Verify formats before downloading":
            "Formate vor dem Herunterladen prüfen",
        "Pause between downloads":
            "Pause zwischen Downloads",
        "Seconds to wait before each download. A bandwidth cap does not prevent an HTTP 429; spacing the requests does. 0 disables it.":
            "Wartezeit in Sekunden vor jedem Download. Eine Bandbreitenbegrenzung verhindert keinen HTTP 429, zeitliche Abstände schon. 0 deaktiviert dies.",
        "Longest pause":
            "Längste Pause",
        "Upper bound when the pause is randomised. Ignored below the pause above.":
            "Obergrenze, wenn die Pause zufällig gewählt wird. Wird ignoriert, wenn sie unter der Pause oben liegt.",
        "Pause between requests":
            "Pause zwischen Anfragen",
        "Seconds between the data requests inside one download.":
            "Sekunden zwischen den Datenanfragen innerhalb eines Downloads.",
        "Current pacing has no pause between downloads with concurrency set to {concurrent}, so this setting does not impose an hourly ceiling":
            "Die aktuelle Taktung enthält bei einer Parallelität von {concurrent} keine Pause zwischen Downloads. Diese Einstellung setzt daher keine stündliche Obergrenze.",
        "Current pacing: {minimum} seconds between downloads per worker, about {per_worker} per hour each and {aggregate} total with concurrency set to {concurrent}":
            "Aktuelle Taktung: {minimum} Sekunden zwischen Downloads pro Worker, etwa {per_worker} pro Stunde je Worker und insgesamt {aggregate} bei einer Parallelität von {concurrent}",
        "Current pacing: {minimum} to {maximum} seconds between downloads per worker, about {per_worker} per hour each and {aggregate} total with concurrency set to {concurrent}":
            "Aktuelle Taktung: {minimum} bis {maximum} Sekunden zwischen Downloads pro Worker, etwa {per_worker} pro Stunde je Worker und insgesamt {aggregate} bei einer Parallelität von {concurrent}",
        ", plus {seconds} seconds between requests":
            ", plus {seconds} Sekunden zwischen Anfragen",
        ". yt-dlp reports about 300 videos/hour signed out and 2,000/hour signed in, and recommends 5 to 10 seconds between downloads. <a href=\"https://github.com/yt-dlp/yt-dlp/wiki/Extractors#common-youtube-errors\">Source</a>.":
            ". yt-dlp nennt etwa 300 Videos pro Stunde ohne Anmeldung und 2.000 pro Stunde mit Anmeldung. Empfohlen werden 5 bis 10 Sekunden zwischen Downloads. <a href=\"https://github.com/yt-dlp/yt-dlp/wiki/Extractors#common-youtube-errors\">Quelle</a>.",
        "YouTube pacing guidance":
            "Hinweis zur YouTube-Taktung",
        "Max file size":
            "Maximale Dateigröße",
        "Skip anything larger. 0 means no limit.":
            "Größeres überspringen. 0 bedeutet keine Begrenzung.",
        "Proxy":
            "Proxy",
        "Optional HTTP(S) or SOCKS proxy.":
            "Optionaler HTTP(S)- oder SOCKS-Proxy.",
        "Force IP version":
            "IP-Version erzwingen",
        "Use IPv4 or IPv6 for every request. Off uses the system route.":
            "IPv4 oder IPv6 für jede Anfrage verwenden. Aus nutzt die Systemroute.",
        "IPv4":
            "IPv4",
        "IPv6":
            "IPv6",
        "Source address":
            "Quelladresse",
        "Bind requests to a local IPv4 or IPv6 address. Blank uses the system route.":
            "Anfragen an eine lokale IPv4- oder IPv6-Adresse binden. Leer nutzt die Systemroute.",
        "Geo X-Forwarded-For":
            "Geo-X-Forwarded-For",
        "Country code (US) or CIDR block for geo verification. Blank leaves it off.":
            "Ländercode (US) oder CIDR-Block für die Geoprüfung. Leer lässt die Option aus.",
        "Geo verification proxy":
            "Proxy für Geoprüfung",
        "Optional HTTP(S) or SOCKS proxy used only for region checks.":
            "Optionaler HTTP(S)- oder SOCKS-Proxy nur für Regionsprüfungen.",
        "Enter a local IPv4 or IPv6 address, or leave this blank.":
            "Geben Sie eine lokale IPv4- oder IPv6-Adresse ein oder lassen Sie das Feld leer.",
        "Enter a two-letter country code or CIDR block, or leave this blank.":
            "Geben Sie einen zweistelligen Ländercode oder CIDR-Block ein oder lassen Sie das Feld leer.",
        "Enter an http, https, or socks proxy URL, or leave this blank.":
            "Geben Sie eine http-, https- oder socks-Proxy-URL ein oder lassen Sie das Feld leer.",
        "Imitate a browser":
            "Browser nachahmen",
        "Sends a real browser's TLS fingerprint. The usual fix for a site that returns 403, though it can itself trigger rate limiting.":
            "Sendet den TLS-Fingerabdruck eines echten Browsers. Die übliche Lösung bei einer Website, die 403 zurückgibt, kann aber selbst eine Ratenbegrenzung auslösen.",
        "Off":
            "Aus",
        "JavaScript runtime":
            "JavaScript-Laufzeitumgebung",
        "Auto prefers Deno, then Node 22+, then the QuickJS runtime the app downloads for itself (2 MB).":
            "Automatisch bevorzugt Deno, dann Node 22+, dann die QuickJS-Laufzeitumgebung, die die App selbst herunterlädt (2 MB).",
        "Auto":
            "Automatisch",
        "yt-dlp update channel":
            "yt-dlp-Updatekanal",
        "Nightly ships same-day YouTube fixes; stable lags by weeks.":
            "Nightly liefert YouTube-Korrekturen am selben Tag, Stable hinkt Wochen hinterher.",
        "Nightly (recommended)":
            "Nightly (empfohlen)",
        "Stable":
            "Stabil",
        "Language":
            "Sprache",
        "Companion language":
            "Sprache der Anwendung",
        "Language changes apply the next time Astra Downloader starts.":
            "Sprachänderungen gelten beim nächsten Start von Astra Downloader.",
        "Keep yt-dlp up to date automatically":
            "yt-dlp automatisch aktuell halten",
        "Checks at most once every 12 hours, when the server starts and when the download queue goes idle.":
            "Prüft höchstens alle 12 Stunden, beim Serverstart und wenn die Warteschlange leer läuft.",
        "Close to the system tray":
            "In den Infobereich schließen",
        "Start minimized to the tray":
            "Minimiert im Infobereich starten",
        "Notify when a download finishes (while minimized)":
            "Benachrichtigen, wenn ein Download fertig ist (wenn minimiert)",
        "Notify when a download fails (while minimized)":
            "Bei fehlgeschlagenem Download benachrichtigen (wenn minimiert)",
        "Stage copied video links for review":
            "Kopierte Videolinks zur Prüfung vormerken",
        "Installed tools":
            "Installierte Werkzeuge",
        "Move this install to another machine, or recover from a config you cannot open. The bundle carries settings and subscriptions. Stored sign-ins are listed by site but never exported. Cookies stay on this machine.":
            "Diese Installation auf einen anderen Computer übertragen oder eine nicht mehr lesbare Konfiguration wiederherstellen. Das Paket enthält Einstellungen und Abonnements. Gespeicherte Anmeldungen werden nur nach Website aufgeführt, aber nie exportiert. Cookies bleiben auf diesem Computer.",
        "Cancel":
            "Abbrechen",
        "Play":
            "Abspielen",
        "Show in folder":
            "Im Ordner anzeigen",
        "Open file":
            "Datei öffnen",
        "Already downloaded":
            "Bereits heruntergeladen",
        "Already downloaded.":
            "Bereits heruntergeladen.",
        "Already downloaded on {date}.":
            "Bereits am {date} heruntergeladen.",
        "One of these {total} links is already downloaded.":
            "Einer dieser {total} Links ist bereits heruntergeladen.",
        "{count} of these {total} links are already downloaded.":
            "{count} dieser {total} Links sind bereits heruntergeladen.",
        "When the downloads finish":
            "Wenn die Downloads fertig sind",
        "When done: Do nothing":
            "Danach: Nichts tun",
        "When done: Sleep":
            "Danach: Energie sparen",
        "When done: Shut down":
            "Danach: Herunterfahren",
        "Sleep or shut down the PC once the current downloads and any waiting retries finish, after a one-minute countdown you can cancel. It resets after it runs and when the app restarts.":
            "Den PC in den Energiesparmodus versetzen oder herunterfahren, sobald die laufenden Downloads und alle wartenden Wiederholungen fertig sind, nach einem einminütigen Countdown, den Sie abbrechen können. Die Auswahl wird danach und beim Neustart der App zurückgesetzt.",
        "Downloads finished":
            "Downloads fertig",
        "The PC goes to sleep in one minute. Open Astra Downloader to cancel.":
            "Der PC wechselt in einer Minute in den Energiesparmodus. Öffnen Sie Astra Downloader, um abzubrechen.",
        "The PC shuts down in one minute. Open Astra Downloader to cancel.":
            "Der PC fährt in einer Minute herunter. Öffnen Sie Astra Downloader, um abzubrechen.",
        "The downloads are done. The PC goes to sleep in {time}.":
            "Die Downloads sind fertig. Der PC wechselt in {time} in den Energiesparmodus.",
        "The downloads are done. The PC shuts down in {time}.":
            "Die Downloads sind fertig. Der PC fährt in {time} herunter.",
        "Could not put the PC to sleep: {error} Choose Sleep from the Start menu instead.":
            "Der PC konnte nicht in den Energiesparmodus wechseln: {error} Wählen Sie stattdessen im Startmenü „Energie sparen“.",
        "Could not shut down the PC: {error} Choose Shut down from the Start menu instead.":
            "Der PC konnte nicht heruntergefahren werden: {error} Wählen Sie stattdessen im Startmenü „Herunterfahren“.",
        "Delete file":
            "Datei löschen",
        "Moved to the Recycle Bin.":
            "In den Papierkorb verschoben.",
        "That file could not be moved to the Recycle Bin.":
            "Diese Datei konnte nicht in den Papierkorb verschoben werden.",
        "Copy a video link, then choose Paste and download.":
            "Kopieren Sie einen Videolink und wählen Sie dann Einfügen und herunterladen.",
        "Copy link":
            "Link kopieren",
        "Download again":
            "Erneut herunterladen",
        "Saved":
            "Gespeichert",
        "Best":
            "Beste",
        "One-link video password":
            "Videopasswort für einen Link",
        "Video password (one link only, optional)":
            "Videopasswort (nur ein Link, optional)",
        "For a single protected link. Stored site credentials live under Sign-ins.":
            "Für einen einzelnen geschützten Link. Gespeicherte Zugangsdaten finden Sie unter Anmeldungen.",
        "Video passwords are available for a single link only.":
            "Videopasswörter sind nur für einen einzelnen Link verfügbar.",
        "Status":
            "Status",
        "Subscriptions unavailable":
            "Abonnements nicht verfügbar",
        "Subscriptions are unavailable in this session.":
            "Abonnements sind in dieser Sitzung nicht verfügbar.",
        "Start the Astra Downloader companion to manage scheduled channel scans.":
            "Starten Sie Astra Downloader, um geplante Kanalprüfungen zu verwalten.",
        "No scheduled subscriptions":
            "Keine geplanten Abonnements",
        "Add a YouTube channel or playlist above. New uploads will be queued on its interval.":
            "Fügen Sie oben einen YouTube-Kanal oder eine Playlist hinzu. Neue Uploads werden im eingestellten Intervall eingereiht.",
        "likely unreadable on Chromium 127+":
            "unter Windows 127+ wahrscheinlich nicht lesbar",
        "Site sign-in username":
            "Benutzername der Website-Anmeldung",
        "Site sign-in password":
            "Passwort der Website-Anmeldung",
        "Password":
            "Passwort",
        "Store username/password":
            "Benutzername/Passwort speichern",
        "username/password stored securely.":
            "Benutzername/Passwort sicher gespeichert.",
        "Username and password. Stored securely.":
            "Benutzername und Passwort. Sicher gespeichert.",
        "cookie session expired":
            "Cookie-Sitzung abgelaufen",
        "cookies + username/password":
            "Cookies + Benutzername/Passwort",
        "username/password":
            "Benutzername/Passwort",
        "Import this site's cookies or store its username/password to unblock the download waiting on it.":
            "Importieren Sie die Cookies dieser Website oder speichern Sie Benutzername/Passwort, um den wartenden Download freizugeben.",
        "Expired. Sign in again to refresh it.":
            "Abgelaufen. Melden Sie sich erneut an, um die Anmeldung zu erneuern.",
        "Signed in to":
            "Angemeldet bei",
        "cookies stored":
            "Cookies gespeichert",
        "Site sign-ins are unavailable in this session.":
            "Website-Anmeldungen sind in dieser Sitzung nicht verfügbar.",
        "Up":
            "Hoch",
        "Down":
            "Runter",
        "Resume":
            "Fortsetzen",
        "Add sign-in":
            "Anmeldung hinzufügen",
        "No downloads yet":
            "Noch keine Downloads",
        "Completed downloads will appear here.":
            "Abgeschlossene Downloads erscheinen hier.",
        "View download queue":
            "Download-Warteschlange anzeigen",
        "No matching downloads":
            "Keine passenden Downloads",
        "Adjust the search, status, format, or saved-date filters.":
            "Passen Sie die Filter für Suche, Status, Format oder Speicherdatum an.",
        "Show":
            "Anzeigen",
        "No stored sign-ins":
            "Keine gespeicherten Anmeldungen",
        "YouTube sign-ins are risky. yt-dlp warns that account use can cause temporary or permanent bans, and some signed-in sessions can make public videos unplayable. Use cookies only for account-required videos, keep a 5 to 10 second pause, and retry public videos signed out. <a href=\"https://github.com/yt-dlp/yt-dlp/wiki/Extractors#exporting-youtube-cookies\">Read yt-dlp's YouTube guidance.</a>":
            "YouTube-Anmeldungen sind riskant. yt-dlp warnt, dass die Kontonutzung zu vorübergehenden oder dauerhaften Sperren führen kann. Bei einigen angemeldeten Sitzungen lassen sich öffentliche Videos nicht abspielen. Verwenden Sie Cookies nur für Videos, die ein Konto erfordern, halten Sie 5 bis 10 Sekunden Pause ein und versuchen Sie öffentliche Videos ohne Anmeldung erneut. <a href=\"https://github.com/yt-dlp/yt-dlp/wiki/Extractors#exporting-youtube-cookies\">YouTube-Hinweise von yt-dlp lesen.</a>",
        "YouTube sign-in risk warning":
            "Risikowarnung für YouTube-Anmeldung",
        "Missing on disk. Import it again.":
            "Auf dem Datenträger nicht gefunden. Importieren Sie die Anmeldung erneut.",
        "cookies for other sites were discarded.":
            "Cookies anderer Websites wurden verworfen.",
        "No preference":
            "Keine Bevorzugung",
        "Retry":
            "Wiederholen",
        "Nothing downloading yet":
            "Es lädt noch nichts",
        "Paste a video link above to start. Downloads sent from the Astra Deck browser extension land here too.":
            "Fügen Sie oben einen Videolink ein, um zu beginnen. Downloads aus der Astra-Deck-Browsererweiterung erscheinen ebenfalls hier.",
        "Paste a link":
            "Link einfügen",
        "page":
            "Seite",
        "Open":
            "Öffnen",
        "Session cookies. Valid until the site signs you out.":
            "Sitzungscookies. Gültig, bis die Website Sie abmeldet.",
        "Removed the stored sign-in for":
            "Gespeicherte Anmeldung entfernt für",
        "from":
            "von",
        "unknown":
            "unbekannt",
        "First cookie expires":
            "Erstes Cookie läuft ab",
        "cookie":
            "Cookie",
        "cookies":
            "Cookies",
        "Removed?":
            "Entfernt?",
        "Reveal log file":
            "Protokolldatei anzeigen",
        "Limited":
            "Eingeschränkt",
        "Maximum playlist items":
            "Maximale Playlist-Einträge",
        "Shortest playlist item in seconds":
            "Kürzestes Playlist-Element in Sekunden",
        "Longest playlist item in seconds":
            "Längstes Playlist-Element in Sekunden",
        "Unsaved changes":
            "Ungespeicherte Änderungen",
        "Checking yt-dlp. The verified current copy stays available until the update passes.":
            "yt-dlp wird geprüft. Die verifizierte aktuelle Kopie bleibt erhalten, bis das Update erfolgreich ist.",
        "yt-dlp update failed. The previous working copy was kept; check the log for details.":
            "Das yt-dlp-Update ist fehlgeschlagen. Die vorherige funktionierende Kopie wurde beibehalten; prüfen Sie das Protokoll.",
        "Refreshing ffmpeg. The current verified copy stays available until replacement succeeds.":
            "ffmpeg wird aktualisiert. Die aktuelle verifizierte Kopie bleibt verfügbar, bis der Ersatz erfolgreich ist.",
        "Token copied. It will clear from the clipboard in 60 seconds if unchanged.":
            "Token kopiert. Es wird in 60 Sekunden aus der Zwischenablage gelöscht, falls es unverändert bleibt.",
        "New token ready. Save settings to apply it.":
            "Neues Token bereit. Speichern Sie die Einstellungen, um es anzuwenden.",
        "Server status indicator: Stopped":
            "Indikator für Serverstatus: Gestoppt",
        "Server status: Stopped":
            "Serverstatus: Gestoppt",
        "Companion pages":
            "Companion-Seiten",
        "Missing":
            "Fehlt",
        "Supported":
            "Unterstützt",
        "The installed yt-dlp streams SABR formats through fallback clients. Updates flip this automatically once native support ships.":
            "Das installierte yt-dlp streamt SABR-Formate über Fallback-Clients. Updates schalten dies automatisch um, sobald native Unterstützung verfügbar ist.",
        "Update":
            "Aktualisieren",
        "Proof-of-origin provider is running but out of date. Downloads use the web client with PO tokens.":
            "Der Proof-of-Origin-Anbieter läuft, ist aber veraltet. Downloads verwenden den Webclient mit PO-Tokens.",
        "Extension server status indicator: Offline":
            "Indikator für Erweiterungsserverstatus: Offline",
        "Review the redacted support payload before copying it.":
            "Redigierte Support-Nutzdaten vor dem Kopieren prüfen.",
        "Open the persisted server log in File Explorer.":
            "Gespeichertes Serverprotokoll im Datei-Explorer öffnen.",
        "Recent local companion events. Use Clear to remove visible entries.":
            "Aktuelle lokale Companion-Ereignisse. Mit „Leeren“ sichtbare Einträge entfernen.",
        "Video URL":
            "Video-URL",
        "Download type":
            "Downloadtyp",
        "Download format":
            "Downloadformat",
        "Download quality":
            "Downloadqualität",
        "Send this download somewhere other than the default folder.":
            "Diesen Download in einem anderen Ordner als dem Standardordner speichern.",
        "Clip start timestamp":
            "Startzeit des Clips",
        "Clip end timestamp":
            "Endzeit des Clips",
        "Output file name":
            "Name der Ausgabedatei",
        "Output file name status":
            "Status des Ausgabedateinamens",
        "Leave empty to use the video title":
            "Leer lassen, um den Videotitel zu verwenden",
        "Name the saved file. The extension is added for you. Applies to a single link.":
            "Benennt die gespeicherte Datei. Die Dateiendung wird automatisch "
            "ergänzt. Gilt für einen einzelnen Link.",
        "A saved file name applies to a single link only.":
            "Ein gespeicherter Dateiname gilt nur für einen einzelnen Link.",
        "Saves as {name}.<ext>":
            "Wird als {name}.<ext> gespeichert",
        "Trimmed to {name}.<ext>":
            "Gekürzt auf {name}.<ext>",
        "Use the proxy Windows is configured with":
            "Den von Windows konfigurierten Proxy verwenden",
        "Use the system proxy":
            "Systemproxy verwenden",
        "Detected system proxy":
            "Erkannter Systemproxy",
        "Reads the proxy from Windows Internet Settings. A proxy typed above always wins.":
            "Liest den Proxy aus den Windows-Internetoptionen. Ein oben "
            "eingetragener Proxy hat immer Vorrang.",
        "A proxy is typed above, so it is used and the system proxy is ignored.":
            "Oben ist ein Proxy eingetragen; dieser wird verwendet und der "
            "Systemproxy ignoriert.",
        "Downloads connect directly.":
            "Downloads verbinden sich direkt.",
        "Windows reports no proxy, so downloads connect directly.":
            "Windows meldet keinen Proxy; Downloads verbinden sich direkt.",
        "Windows reports {proxy}.":
            "Windows meldet {proxy}.",
        "That name cannot be used. Remove any folder separators, drive letters, %, or reserved device names such as CON.":
            "Dieser Name kann nicht verwendet werden. Entfernen Sie "
            "Ordnertrennzeichen, Laufwerksbuchstaben, %, oder reservierte "
            "Gerätenamen wie CON.",
        "Subtitle request summary":
            "Zusammenfassung der Untertitelanforderung",
        "Quick download status":
            "Status des Schnell-Downloads",
        "Download tool setup status":
            "Status der Download-Tool-Einrichtung",
        "Download tool setup progress":
            "Fortschritt der Download-Tool-Einrichtung",
        "Storage problem":
            "Speicherproblem",
        "Quarantined state file":
            "In Quarantäne verschobene Zustandsdatei",
        "Running and pending downloads stored in the durable queue.":
            "Laufende und ausstehende Downloads in der dauerhaften Warteschlange.",
        "Pause starting pending downloads. Downloads already running will continue.":
            "Starten ausstehender Downloads pausieren. Bereits laufende Downloads werden fortgesetzt.",
        "Remove saved history entries. Downloaded files are not deleted.":
            "Gespeicherte Verlaufseinträge entfernen. Heruntergeladene Dateien werden nicht gelöscht.",
        "Restore the history entries cleared in this session.":
            "In dieser Sitzung gelöschte Verlaufseinträge wiederherstellen.",
        "Export every row matching the current filters as CSV.":
            "Alle Zeilen, die den aktuellen Filtern entsprechen, als CSV exportieren.",
        "Search download history":
            "Downloadverlauf durchsuchen",
        "History status":
            "Verlaufsstatus",
        "History format":
            "Verlaufsformat",
        "History sort order":
            "Sortierreihenfolge des Verlaufs",
        "History start date":
            "Startdatum des Verlaufs",
        "History end date":
            "Enddatum des Verlaufs",
        "History status message":
            "Statusmeldung des Verlaufs",
        "Subscription channel or playlist URL":
            "URL des Abonnementkanals oder der Playlist",
        "Subscription scan interval in minutes":
            "Scanintervall des Abonnements in Minuten",
        "Search subscriptions":
            "Abonnements durchsuchen",
        "Search title, URL, or error":
            "Titel, URL oder Fehler durchsuchen",
        "Subscription status":
            "Abonnementstatus",
        "Site address for the sign-in":
            "Adresse der Website für die Anmeldung",
        "Browser to read cookies from":
            "Browser zum Lesen von Cookies",
        "Browser profile name or path":
            "Name oder Pfad des Browserprofils",
        "Site sign-in status":
            "Status der Website-Anmeldung",
        "Search stored sign-ins":
            "Gespeicherte Anmeldungen durchsuchen",
        "Search site or source":
            "Website oder Quelle durchsuchen",
        "Stored sign-in status":
            "Status der gespeicherten Anmeldung",
        "Test":
            "Test",
        "Testing the stored sign-in…":
            "Gespeicherte Anmeldung wird getestet…",
        "Private API token":
            "Privates API-Token",
        "Reveal private token":
            "Privates Token anzeigen",
        "Fetch subtitle tracks and embed them in the file. The Subtitles download type fetches them without the video.":
            "Untertitelspuren abrufen und in die Datei einbetten. Der Downloadtyp „Untertitel“ ruft sie ohne das Video ab.",
        "Put .part, .f### and .ytdl files beside the output and keep them for diagnosis. Off by default: they use a private temporary folder and are removed after the download reaches a terminal state.":
            "Die .part-, .f###- und .ytdl-Dateien neben der Ausgabe ablegen und zur Diagnose behalten. Standardmäßig deaktiviert: Sie werden in einem privaten temporären Ordner verwendet und entfernt, sobald der Download einen Endstatus erreicht.",
        "Subtitle tracks":
            "Untertitelspuren",
        "Subtitle format":
            "Untertitelformat",
        "SponsorBlock action":
            "SponsorBlock-Aktion",
        "Playlist uploaded after":
            "Playlist hochgeladen nach",
        "Socket timeout in seconds":
            "Socket-Timeout in Sekunden",
        "Check that a chosen format can actually be downloaded before committing to it. Costs an extra request per candidate format.":
            "Prüfen, ob ein ausgewähltes Format tatsächlich heruntergeladen werden kann, bevor es übernommen wird. Verursacht eine zusätzliche Anfrage pro Kandidatenformat.",
        "Pause between downloads in seconds":
            "Pause zwischen Downloads in Sekunden",
        "Longest pause in seconds":
            "Längste Pause in Sekunden",
        "Pacing jitter":
            "Pacing-Jitter",
        "Randomise host wait times and yt-dlp pacing by ± this percentage. 0 keeps fixed timing.":
            "Host-Wartezeiten und yt-dlp-Pacing um diesen Prozentsatz zufällig variieren. 0 verwendet feste Zeiten.",
        "Pacing jitter percentage":
            "Pacing-Jitter in Prozent",
        "Pause between requests in seconds":
            "Pause zwischen Anfragen in Sekunden",
        "Max file size in megabytes":
            "Maximale Dateigröße in Megabyte",
        "No limit":
            "Keine Begrenzung",
        "Checking installed yt-dlp…":
            "Installierte yt-dlp-Version wird geprüft…",
        "Watch clipboard changes for video links from any supported site. Matching links fill the Quick download field but are never downloaded until you confirm.":
            "Zwischenablage auf Videolinks von unterstützten Websites überwachen. Passende Links füllen das Schnell-Download-Feld, werden aber erst nach Ihrer Bestätigung heruntergeladen.",
        "Off by default. Clipboard content that does not look like a video link is ignored, and a matching link is staged without starting a download.":
            "Standardmäßig deaktiviert. Zwischenablageinhalte, die nicht wie ein Videolink aussehen, werden ignoriert; passende Links werden bereitgestellt, ohne einen Download zu starten.",
        "Installed tools status":
            "Status der installierten Tools",
        "Check for a yt-dlp update. Active downloads must finish first.":
            "Nach einem yt-dlp-Update suchen. Aktive Downloads müssen zuerst abgeschlossen werden.",
        "Download a fresh ffmpeg and verify its checksum. The installed copy stays in place until the replacement verifies.":
            "Frisches ffmpeg herunterladen und Prüfsumme verifizieren. Die installierte Kopie bleibt erhalten, bis der Ersatz verifiziert ist.",
        "Write settings and subscriptions to a JSON bundle.":
            "Einstellungen und Abonnements in ein JSON-Bundle schreiben.",
        "Read a bundle written by Export settings and apply it.":
            "Ein von „Einstellungen exportieren“ geschriebenes Bundle lesen und anwenden.",
        "Settings status":
            "Einstellungsstatus",
        "Starting":
            "Wird gestartet",
        "Could not save the imported settings. Check disk space and permissions, then retry.":
            "Importierte Einstellungen konnten nicht gespeichert werden. Prüfen Sie Speicherplatz und Berechtigungen und versuchen Sie es erneut.",
        "Loading history…":
            "Verlauf wird geladen…",
        "Copy error text":
            "Fehler kopieren",
        "Install yt-dlp before checking for updates.":
            "Installieren Sie yt-dlp, bevor Sie nach Updates suchen.",
        "Setup is already running.":
            "Die Einrichtung läuft bereits.",
        "Wait for active downloads to finish before refreshing ffmpeg.":
            "Warten Sie, bis aktive Downloads abgeschlossen sind, bevor Sie ffmpeg aktualisieren.",
        "Choose a valid local video download folder.":
            "Wählen Sie einen gültigen lokalen Video-Downloadordner.",
        "Choose a valid local audio download folder.":
            "Wählen Sie einen gültigen lokalen Audio-Downloadordner.",
        "Enter one or more language codes, such as en or en,es.":
            "Geben Sie einen oder mehrere Sprachcodes ein, z. B. en oder en,es.",
        "Use a rate such as 500K or 2M, or leave this blank.":
            "Verwenden Sie eine Rate wie 500K oder 2M oder lassen Sie das Feld leer.",
        "Enter an http, https, or socks proxy URL.":
            "Geben Sie eine HTTP-, HTTPS- oder SOCKS-Proxy-URL ein.",
        "The private API token cannot be empty.":
            "Das private API-Token darf nicht leer sein.",
        "Keep %(ext)s and use only safe yt-dlp fields such as %(title)s, %(id)s, or %(uploader)s. Absolute paths and '..' are not allowed.":
            "Behalten Sie %(ext)s bei und verwenden Sie nur sichere yt-dlp-Felder wie %(title)s, %(id)s oder %(uploader)s. Absolute Pfade und '..' sind nicht erlaubt.",
        "Check the highlighted fields before saving.":
            "Prüfen Sie die markierten Felder vor dem Speichern.",
        "Could not save settings. Nothing changed; check disk permissions and retry.":
            "Einstellungen konnten nicht gespeichert werden. Nichts wurde geändert; prüfen Sie die Schreibrechte und versuchen Sie es erneut.",
        "Settings saved and server restarted.":
            "Einstellungen gespeichert und Server neu gestartet.",
        "Looking up available formats…":
            "Verfügbare Formate werden gesucht…",
        "Copied token cleared from the clipboard.":
            "Kopiertes Token wurde aus der Zwischenablage entfernt.",
        "Redacted diagnostics preview":
            "Vorschau der redigierten Diagnosedaten",
        "Installing required download tools…":
            "Erforderliche Download-Tools werden installiert…",
        "Setting up":
            "Einrichtung",
        "Unavailable":
            "Nicht verfügbar",
        "Downloads use the web client with proof-of-origin tokens.":
            "Downloads verwenden den Webclient mit Proof-of-Origin-Tokens.",
        "Fallback":
            "Fallback",
        "Plugin-based proof-of-origin providers are disabled. Downloads use the YouTube clients yt-dlp picks, or a verified token-exempt set when no JavaScript runtime is ready.":
            "Pluginbasierte Proof-of-Origin-Anbieter sind deaktiviert. Downloads verwenden die YouTube-Clients, die yt-dlp auswählt, oder eine verifizierte tokenfreie Auswahl, wenn keine JavaScript-Laufzeit bereit ist.",
        "Run a bounded metadata-only sign-in test.":
            "Begrenzten Metadaten-Test der Anmeldung ausführen.",
        "Test passed":
            "Test bestanden",
        "Subscription scan started. This row will update when it finishes.":
            "Abonnement-Scan gestartet. Diese Zeile wird aktualisiert, sobald er abgeschlossen ist.",
        "Server status indicator: Starting":
            "Indikator für Serverstatus: Wird gestartet",
        "Server status: Starting":
            "Serverstatus: Wird gestartet",
        "Starting server":
            "Server wird gestartet",
        "Checking local ports and preparing the API":
            "Lokale Ports werden geprüft und die API wird vorbereitet",
        "Extension server status indicator: Starting":
            "Indikator für Erweiterungsserverstatus: Wird gestartet",
        "Starting server…":
            "Server wird gestartet…",
        "Running":
            "Läuft",
        "Resume pending downloads explicitly. Items needing sign-in remain paused.":
            "Ausstehende Downloads explizit fortsetzen. Elemente, die eine Anmeldung benötigen, bleiben pausiert.",
        "History unavailable":
            "Verlauf nicht verfügbar",
        "Could not read download history. The unreadable file was set aside; restore it from the state notice or inspect diagnostics.":
            "Downloadverlauf konnte nicht gelesen werden. Die unlesbare Datei wurde beiseitegelegt; stellen Sie sie aus dem Status-Hinweis wieder her oder prüfen Sie die Diagnose.",
        "Settings saved. Restart Astra Downloader to apply the language.":
            "Einstellungen gespeichert. Starten Sie Astra Downloader neu, um die Sprache anzuwenden.",
        "Settings saved.":
            "Einstellungen gespeichert.",
        "Hide":
            "Ausblenden",
        "Hide private token":
            "Privates Token ausblenden",
        "Server error":
            "Serverfehler",
        "Server status: Error":
            "Serverstatus: Fehler",
        "Server status indicator: Error":
            "Indikator für Serverstatus: Fehler",
        "Extension server status indicator: Error":
            "Indikator für Erweiterungsserverstatus: Fehler",
        "Server failed to start. It will be tried again automatically.":
            "Serverstart fehlgeschlagen. Er wird automatisch erneut versucht.",
        "Installing yt-dlp…":
            "yt-dlp wird installiert…",
        "Preparing transcription model…":
            "Transkriptionsmodell wird vorbereitet…",
        "{label} status indicator: {value}":
            "{label} Statusindikator: {value}",
        "{label} status: {value}":
            "{label} Status: {value}",
        "Required":
            "Erforderlich",
        "The local transcription model is missing or damaged.":
            "Das lokale Transkriptionsmodell fehlt oder ist beschädigt.",
        "Run setup with local subtitle generation enabled, then retry subtitle generation on this completed media.":
            "Führen Sie die Einrichtung mit aktivierter lokaler Untertitelerzeugung aus und wiederholen Sie die Untertitelerzeugung für diese abgeschlossenen Medien.",
        "run-setup-and-retry-subtitles":
            "Einrichtung ausführen und Untertitel erneut erzeugen",
        "Local subtitle generation failed after the media downloaded.":
            "Die lokale Untertitelerzeugung ist nach dem Mediendownload fehlgeschlagen.",
        "The local transcription runtime is missing or cannot produce SRT output.":
            "Die lokale Transkriptionslaufzeit fehlt oder kann keine SRT-Ausgabe erzeugen.",
        "Local subtitle generation exceeded its time limit.":
            "Die lokale Untertitelerzeugung hat das Zeitlimit überschritten.",
        "Retry subtitle generation on the completed media. If it times out again, use a shorter recording or a faster machine.":
            "Versuchen Sie die Untertitelerzeugung für die abgeschlossenen Medien erneut. Wenn sie erneut das Zeitlimit überschreitet, verwenden Sie eine kürzere Aufnahme oder einen schnelleren Computer.",
        "Check the local transcription readiness rows, then retry subtitles without downloading the media again.":
            "Prüfen Sie die Bereitschaftszeilen für die lokale Transkription und versuchen Sie die Untertitel erneut, ohne die Medien erneut herunterzuladen.",
        "retry-subtitles":
            "Untertitel erneut erzeugen",
        "Retry subtitles":
            "Untertitel erneut erzeugen",
        "Generate subtitles again without downloading the media.":
            "Untertitel erneut erzeugen, ohne die Medien erneut herunterzuladen.",
        "Optional":
            "Optional",
        "No subscriptions match these filters":
            "Keine Abonnements entsprechen diesen Filtern",
        "Try a different search or choose All subscriptions.":
            "Versuchen Sie es mit einer anderen Suche oder wählen Sie „Alle Abonnements“.",
        "No sign-ins match these filters":
            "Keine Anmeldungen entsprechen diesen Filtern",
        "Try a different search or choose All sign-ins.":
            "Versuchen Sie es mit einer anderen Suche oder wählen Sie „Alle Anmeldungen“.",
        "Stored sign-in test passed.":
            "Test der gespeicherten Anmeldung bestanden.",
        "Server status indicator: Running":
            "Indikator für Serverstatus: Läuft",
        "Server status: Running":
            "Serverstatus: Läuft",
        "Server online":
            "Server online",
        "Local only · ready for Astra Deck":
            "Nur lokal · bereit für Astra Deck",
        "Extension server status indicator: Online":
            "Indikator für Erweiterungsserverstatus: Online",
        "Stop server":
            "Server stoppen",
        "Local only · start before downloading":
            "Nur lokal · vor dem Download starten",
        "{title} status: {status}":
            "{title} Status: {status}",
        "Move this pending download earlier.":
            "Diesen ausstehenden Download nach oben verschieben.",
        "Move this pending download later.":
            "Diesen ausstehenden Download nach unten verschieben.",
        "Resume this download.":
            "Diesen Download fortsetzen.",
        "Store this site's signed-in session so the download can run.":
            "Gespeicherte Anmeldung für diese Website ablegen, damit der Download ausgeführt werden kann.",
        "History could not be read":
            "Verlauf konnte nicht gelesen werden",
        "Astra Downloader kept the unreadable history aside instead of showing an empty list.":
            "Astra Downloader hat den unlesbaren Verlauf beiseitegelegt, statt eine leere Liste anzuzeigen.",
        "Open diagnostics":
            "Diagnose öffnen",
        "Settings status: {message}":
            "Einstellungsstatus: {message}",
        "Installing ffmpeg…":
            "ffmpeg wird installiert…",
        "This download goes to {path}. Click to use the default folder again.":
            "Dieser Download wird in {path} gespeichert. Klicken Sie, um wieder den Standardordner zu verwenden.",
        "{shown} of {total} shown":
            "{shown} von {total} angezeigt",
        "Enable subscription":
            "Abonnement aktivieren",
        "Every {minutes} min · scanning now…":
            "Alle {minutes} Min. · Scan läuft…",
        "Test failed":
            "Test fehlgeschlagen",
        "Subtitle language":
            "Untertitelsprache",
        "{title} progress":
            "{title} Fortschritt",
        "{progress} percent complete":
            "{progress} Prozent abgeschlossen",
        "Could not read download history: {error}":
            "Downloadverlauf konnte nicht gelesen werden: {error}",
        "No current message":
            "Keine aktuelle Meldung",
        "Port {configured} was unavailable at startup; bound to fallback port {port} for this session. Restart to retry {configured}.":
            "Port {configured} war beim Start nicht verfügbar; für diese Sitzung wurde auf Port {port} ausgewichen. Starten Sie neu, um {configured} erneut zu versuchen.",
        "Registering shortcuts and protocols…":
            "Verknüpfungen und Protokolle werden registriert…",
        "Finishing setup…":
            "Einrichtung wird abgeschlossen…",
        "This host is paused. Retry in {duration}.":
            "Dieser Host ist pausiert. Erneuter Versuch in {duration}.",
        "Host paused · retry in {duration}":
            "Host pausiert · erneut versuchen in {duration}",
        "YouTube requires a proof-of-origin token for this video, and the plugin-free client chain cannot supply one.":
            "YouTube benötigt für dieses Video ein Proof-of-Origin-Token, das die pluginfreie Clientkette nicht bereitstellen kann.",
        "Retry with a stored site sign-in, or try again later if YouTube makes a token-exempt format available.":
            "Versuchen Sie es mit einer gespeicherten Website-Anmeldung erneut oder später, falls YouTube ein tokenfreies Format bereitstellt.",
        "The YouTube proof-of-origin token path is unavailable for this video.":
            "Der Proof-of-Origin-Tokenpfad von YouTube ist für dieses Video nicht verfügbar.",
        "The plugin-based provider path is disabled. Retry with a stored site sign-in or later.":
            "Der pluginbasierte Anbieterpfad ist deaktiviert. Versuchen Sie es mit einer gespeicherten Website-Anmeldung oder später erneut.",
        "The site reported this video as encrypted with DRM.":
            "Die Website meldet dieses Video als mit DRM verschlüsselt.",
        "Films, shows and music a service sells stay encrypted, and no downloader can save them. YouTube sometimes reports an ordinary video this way to an older yt-dlp, so Retry opens once Astra Downloader updates yt-dlp. The Sites page marks which services serve DRM-protected media.":
            "Filme, Serien und Musik, die ein Dienst verkauft, bleiben verschlüsselt, und kein Downloader kann sie speichern. YouTube meldet ein normales Video gegenüber einer älteren yt-dlp-Version manchmal so, daher wird „Wiederholen“ verfügbar, sobald Astra Downloader yt-dlp aktualisiert hat. Die Seite „Websites“ kennzeichnet, welche Dienste DRM-geschützte Medien ausliefern.",
        "retry-after-ytdlp-update":
            "retry-after-ytdlp-update",
        "The source no longer has this video. It may have been removed, made private, or the live event may have ended.":
            "Die Quelle hat dieses Video nicht mehr. Es wurde möglicherweise entfernt, auf privat gestellt, oder das Live-Ereignis ist beendet.",
        "Check the link in a browser. If the page is gone, there is nothing left to download.":
            "Prüfen Sie den Link im Browser. Wenn die Seite nicht mehr existiert, gibt es nichts mehr herunterzuladen.",
        "This video only exposes SABR-limited formats that this yt-dlp path cannot download yet.":
            "Dieses Video bietet nur SABR-beschränkte Formate, die dieser yt-dlp-Pfad noch nicht herunterladen kann.",
        "Clip ranges, the bandwidth cap and concurrent fragments do not apply to SABR streams and were ignored. Update yt-dlp when SABR support lands, or retry after YouTube exposes standard formats.":
            "Clipbereiche, Bandbreitenbegrenzung und gleichzeitige Fragmente gelten nicht für SABR-Streams und wurden ignoriert. Aktualisieren Sie yt-dlp, sobald SABR-Unterstützung verfügbar ist, oder versuchen Sie es erneut, nachdem YouTube Standardformate anbietet.",
        "update-ytdlp-or-retry-later":
            "update-ytdlp-or-retry-later",
        "The stored YouTube sign-in made this public video unplayable on the player client this download uses.":
            "Die gespeicherte YouTube-Anmeldung hat dieses öffentliche Video auf dem Player-Client dieses Downloads unspielbar gemacht.",
        "Skip the YouTube sign-in for this public video, or remove the stored YouTube cookies and retry. Members-only and private videos still need a matching sign-in.":
            "Überspringen Sie die YouTube-Anmeldung für dieses öffentliche Video, oder entfernen Sie die gespeicherten YouTube-Cookies und versuchen Sie es erneut. Mitglieder- und private Videos brauchen weiterhin eine passende Anmeldung.",
        "retry-without-cookies":
            "retry-without-cookies",
        "yt-dlp needs the Deno JavaScript runtime to solve recent YouTube signature challenges.":
            "yt-dlp benötigt die Deno-JavaScript-Laufzeit, um aktuelle YouTube-Signatur-Herausforderungen zu lösen.",
        "Install Deno with winget install DenoLand.Deno, then restart Astra Downloader.":
            "Installieren Sie Deno mit winget install DenoLand.Deno und starten Sie Astra Downloader anschließend neu.",
        "install-deno":
            "install-deno",
        "The installed Deno runtime is too old for this yt-dlp build to solve recent YouTube signature challenges.":
            "Die installierte Deno-Laufzeit ist für diesen yt-dlp-Build zu alt, um aktuelle YouTube-Signatur-Herausforderungen zu lösen.",
        "Upgrade Deno to 2.3.0 or newer with winget upgrade DenoLand.Deno, then retry.":
            "Führen Sie ein Upgrade auf Deno 2.3.0 oder neuer mit winget upgrade DenoLand.Deno durch und versuchen Sie es erneut.",
        "upgrade-deno":
            "upgrade-deno",
        "yt-dlp needs a configured JavaScript runtime for YouTube challenges.":
            "yt-dlp benötigt eine konfigurierte JavaScript-Laufzeit für YouTube-Herausforderungen.",
        "Provision Deno, or install Node 22+ and select it in companion settings.":
            "Stellen Sie Deno bereit oder installieren Sie Node 22+ und wählen Sie es in den Companion-Einstellungen aus.",
        "configure-javascript-runtime":
            "configure-javascript-runtime",
        "Astra Downloader could not verify the configured JavaScript runtime.":
            "Astra Downloader konnte die konfigurierte JavaScript-Laufzeit nicht verifizieren.",
        "Repair or replace the selected runtime, then retry.":
            "Reparieren oder ersetzen Sie die ausgewählte Laufzeit und versuchen Sie es erneut.",
        "Repair or replace the selected JavaScript runtime, then retry.":
            "Reparieren oder ersetzen Sie die ausgewählte JavaScript-Laufzeit und versuchen Sie es erneut.",
        "repair-javascript-runtime":
            "repair-javascript-runtime",
        "The configured JavaScript runtime is below yt-dlp's supported floor.":
            "Die konfigurierte JavaScript-Laufzeit liegt unter der von yt-dlp unterstützten Mindestversion.",
        "Upgrade to Deno 2.3+ or Node 22+, then retry.":
            "Führen Sie ein Upgrade auf Deno 2.3+ oder Node 22+ durch und versuchen Sie es erneut.",
        "upgrade-javascript-runtime":
            "upgrade-javascript-runtime",
        "The configured runtime could not execute the yt-dlp EJS capability probe.":
            "Die konfigurierte Laufzeit konnte die EJS-Fähigkeitsprüfung von yt-dlp nicht ausführen.",
        "Sign in to confirm YouTube access. Grant browser cookies or open the video while signed in, then retry.":
            "Melden Sie sich an, um den YouTube-Zugriff zu bestätigen. Gewähren Sie Browser-Cookies oder öffnen Sie das Video während der Anmeldung und versuchen Sie es erneut.",
        "Sign in to YouTube in this browser and allow Astra Deck to attach YouTube cookies.":
            "Melden Sie sich in diesem Browser bei YouTube an und erlauben Sie Astra Deck, YouTube-Cookies anzuhängen.",
        "sign-in-and-retry":
            "sign-in-and-retry",
        "ffmpeg is missing, stale, or failed during merge/extract.":
            "ffmpeg fehlt, ist veraltet oder ist beim Zusammenführen/Extrahieren fehlgeschlagen.",
        "Astra Downloader checked ffmpeg and tried again on its own. If this keeps happening, refresh ffmpeg in Settings, then retry.":
            "Astra Downloader hat ffmpeg geprüft und es selbst erneut versucht. Falls das weiter vorkommt, aktualisieren Sie ffmpeg in den Einstellungen und versuchen Sie es dann erneut.",
        "The site left out part of this video, so the file has a gap.":
            "Die Website hat einen Teil dieses Videos ausgelassen, daher hat die Datei eine Lücke.",
        "Astra Downloader already tried again on its own. The site may send the missing part later, so retry in a few minutes.":
            "Astra Downloader hat es bereits selbst erneut versucht. Möglicherweise liefert die Website den fehlenden Teil später, versuchen Sie es also in einigen Minuten erneut.",
        "retry-later":
            "retry-later",
        "yt-dlp is missing or would not start.":
            "yt-dlp fehlt oder ließ sich nicht starten.",
        "Astra Downloader puts yt-dlp back on its own. If this keeps happening, antivirus software may be removing yt-dlp.exe from the Astra Downloader folder.":
            "Astra Downloader stellt yt-dlp selbst wieder her. Falls das weiter vorkommt, entfernt möglicherweise ein Virenschutzprogramm yt-dlp.exe aus dem Astra-Downloader-Ordner.",
        "repair-ytdlp":
            "repair-ytdlp",
        "Trying again":
            "Neuer Versuch",
        "That attempt didn't work. Next one in {duration}":
            "Dieser Versuch hat nicht geklappt. Der nächste folgt in {duration}",
        "Repairing download tools":
            "Downloadwerkzeuge werden repariert",
        "refresh-ffmpeg":
            "refresh-ffmpeg",
        "Astra Downloader could not reach the site or a required provider.":
            "Astra Downloader konnte die Website oder einen erforderlichen Anbieter nicht erreichen.",
        "Check the network, VPN, firewall, and provider process, then retry.":
            "Prüfen Sie Netzwerk, VPN, Firewall und den Anbieterprozess und versuchen Sie es erneut.",
        "check-network-and-retry":
            "check-network-and-retry",
        "The live video did not start within the allowed wait window.":
            "Das Live-Video hat innerhalb des zulässigen Wartefensters nicht begonnen.",
        "Retry when the scheduled event is expected to start, or choose a shorter retry interval for live-event waiting.":
            "Versuchen Sie es erneut, wenn das geplante Ereignis beginnen soll, oder wählen Sie ein kürzeres Wiederholungsintervall für das Warten auf Live-Ereignisse.",
        "retry-live-video":
            "retry-live-video",
        "Astra Downloader could not create a protected YouTube cookie jar.":
            "Astra Downloader konnte kein geschütztes YouTube-Cookie-Archiv erstellen.",
        "Retry from Astra Deck so fresh cookies can be supplied.":
            "Versuchen Sie es erneut über Astra Deck, damit neue Cookies bereitgestellt werden können.",
        "The site refused the request (HTTP 403).":
            "Die Website hat die Anfrage abgelehnt (HTTP 403).",
        "impersonate-and-retry":
            "impersonate-and-retry",
        "The site says this media is unavailable in your region.":
            "Die Website meldet, dass dieses Medium in Ihrer Region nicht verfügbar ist.",
        "Set `--xff` to a two-letter country code or CIDR block in Settings for geo verification. If that path is still blocked, add a `--geo-verification-proxy` there, then retry.":
            "Setzen Sie `--xff` in den Einstellungen auf einen zweistelligen Ländercode oder CIDR-Block für die Geoprüfung. Wenn dieser Weg weiterhin blockiert ist, fügen Sie dort einen `--geo-verification-proxy` hinzu und versuchen Sie es erneut.",
        "configure-geo-and-retry":
            "configure-geo-and-retry",
        "Set a browser to imitate in Settings. This is usually the fix for a Cloudflare or TLS-fingerprint block. A stored sign-in for the site also helps. If a dual-stack route is returning the 403, try `--force-ipv4` in Settings.":
            "Stellen Sie in den Einstellungen einen Browser zur Nachahmung ein. Dies behebt normalerweise eine Cloudflare- oder TLS-Fingerprint-Sperre. Eine gespeicherte Anmeldung für die Website hilft ebenfalls. Wenn eine Dual-Stack-Route den 403 verursacht, versuchen Sie `--force-ipv4` in den Einstellungen.",
        "The site refused further requests for now (HTTP 429).":
            "Die Website hat weitere Anfragen vorerst abgelehnt (HTTP 429).",
        "This site is paused for the rest of its retry window. Raise the request pacing in Settings. A bandwidth cap won't help here. Then retry. Other sites can continue downloading.":
            "Diese Website ist für den Rest des Wiederholungsfensters pausiert. Erhöhen Sie in den Einstellungen das Anfrage-Pacing. Eine Bandbreitenbegrenzung hilft hier nicht. Versuchen Sie es dann erneut. Andere Websites können weiter herunterladen.",
        "slow-down-and-retry":
            "slow-down-and-retry",
        "There is not enough free disk space for this download.":
            "Nicht genügend freier Speicherplatz für diesen Download.",
        "Free space on the destination drive, then retry the download.":
            "Geben Sie Speicherplatz auf dem Ziellaufwerk frei und versuchen Sie den Download erneut.",
        "Free space on the drive Astra Downloader is installed on, where it stages the audio, then retry subtitles. The media doesn't need to download again.":
            "Geben Sie Speicherplatz auf dem Laufwerk frei, auf dem Astra Downloader installiert ist und den Ton zwischenspeichert, und erzeugen Sie die Untertitel erneut. Die Medien müssen nicht noch einmal heruntergeladen werden.",
        "free-disk-space-and-retry":
            "free-disk-space-and-retry",
        "This link only offers SABR streams. {options} do not apply to them and will be ignored.":
            "Dieser Link bietet nur SABR-Streams. {options} gelten für sie nicht und werden ignoriert.",
        "Antivirus software may have removed or truncated it. Add an exclusion for {path} and let setup fetch it again.":
            "Antivirensoftware hat die Datei möglicherweise entfernt oder gekürzt. Fügen Sie eine Ausnahme für {path} hinzu und lassen Sie die Einrichtung sie erneut abrufen.",
        "Could not prepare the defaults undo snapshot. Nothing changed; check disk permissions and retry.":
            "Der Rückgängig-Schnappschuss für die Standards konnte nicht vorbereitet werden. Nichts wurde geändert; prüfen Sie die Berechtigungen und versuchen Sie es erneut.",
        "Could not prepare the import undo snapshot. Nothing changed; check disk permissions and retry.":
            "Der Rückgängig-Schnappschuss für den Import konnte nicht vorbereitet werden. Nichts wurde geändert; prüfen Sie die Berechtigungen und versuchen Sie es erneut.",
        "Could not restore the previous settings. The Undo snapshot is still available; check disk permissions and retry.":
            "Die vorherigen Einstellungen konnten nicht wiederhergestellt werden. Der Rückgängig-Schnappschuss ist weiterhin verfügbar; prüfen Sie die Berechtigungen und versuchen Sie es erneut.",
        "No Restore defaults action is available to undo.":
            "Keine Aktion zum Wiederherstellen der Standards verfügbar.",
        "Restore the settings from before Restore defaults was used.":
            "Die Einstellungen vor dem Zurücksetzen auf Standards wiederherstellen.",
        "Restore the sign-in removed by the last action.":
            "Die durch die letzte Aktion entfernte Anmeldung wiederherstellen.",
        "Restore the subscription removed by the last action.":
            "Das durch die letzte Aktion entfernte Abonnement wiederherstellen.",
        "Settings from before Restore defaults were restored.":
            "Die Einstellungen vor dem Zurücksetzen auf Standards wurden wiederhergestellt.",
        "Settings were restored, but the Undo record could not be updated on disk.":
            "Die Einstellungen wurden wiederhergestellt, aber der Rückgängig-Eintrag konnte nicht auf der Festplatte aktualisiert werden.",
        "The Undo record is still available; clear it before closing.":
            "Der Rückgängig-Eintrag ist weiterhin verfügbar; löschen Sie ihn vor dem Schließen.",
        "The import stopped before all subscriptions were added.":
            "Der Import wurde beendet, bevor alle Abonnements hinzugefügt wurden.",
        "The import was only partly applied because its Undo snapshot could not be saved.":
            "Der Import wurde nur teilweise angewendet, weil sein Rückgängig-Schnappschuss nicht gespeichert werden konnte.",
        "Undo defaults":
            "Standards rückgängig",
        "Public videos need no sign-in. Age-restricted, members-only and private videos do.":
            "Öffentliche Videos brauchen keine Anmeldung. Altersbeschränkte, Mitglieder- und private Videos schon.",
        "Extractor arguments for YouTube are built separately so the plugin-free token-exempt client chain stays in one place.":
            "Die Extractor-Argumente für YouTube werden separat erstellt, damit die Client-Kette ohne Plugin und ohne Token an einer Stelle bleibt.",
        "Private, password-protected and unlisted videos need a sign-in.":
            "Private, passwortgeschützte und nicht gelistete Videos brauchen eine Anmeldung.",
        "Embed-restricted videos only resolve when the request carries a referer the video is allowed to play under.":
            "Videos mit Einbettungsbeschränkung lassen sich nur abrufen, wenn die Anfrage einen Referer mitsendet, unter dem das Video abgespielt werden darf.",
        "Fronted by a bot check that reads the TLS fingerprint.":
            "Vorgeschaltet ist eine Bot-Prüfung, die den TLS-Fingerabdruck liest.",
        "Community and restricted videos need a sign-in.":
            "Community- und eingeschränkte Videos brauchen eine Anmeldung.",
        "1080p and above are only offered to signed-in accounts.":
            "1080p und mehr werden nur angemeldeten Konten angeboten.",
        "Region-locked titles also need an exit inside mainland China.":
            "Regional gesperrte Titel brauchen zusätzlich einen Ausgangspunkt in Festlandchina.",
        "Niconico serves video only to a signed-in account.":
            "Niconico liefert Videos nur an ein angemeldetes Konto.",
        "Subscriber-only VODs and some channels need a sign-in.":
            "VODs nur für Abonnenten und einige Kanäle brauchen eine Anmeldung.",
        "Live captures start from the current segment; past VODs download whole. Mid-roll ad segments can leave gaps in a live capture.":
            "Live-Aufnahmen beginnen beim aktuellen Segment, frühere VODs werden vollständig heruntergeladen. Werbeunterbrechungen können Lücken in einer Live-Aufnahme hinterlassen.",
        "Behind a bot check that inspects the TLS fingerprint, so a plain request is refused before the extractor is reached.":
            "Hinter einer Bot-Prüfung, die den TLS-Fingerabdruck untersucht. Eine einfache Anfrage wird abgelehnt, bevor sie den Extractor erreicht.",
        "X stopped serving video to signed-out clients, so a sign-in is needed for almost every post.":
            "X liefert keine Videos mehr an abgemeldete Clients, daher ist fast für jeden Beitrag eine Anmeldung nötig.",
        "Reels, stories and most posts are only served to a signed-in session.":
            "Reels, Storys und die meisten Beiträge werden nur an eine angemeldete Sitzung geliefert.",
        "Stories expire, so a stored sign-in goes stale quickly.":
            "Storys laufen ab, daher veraltet eine gespeicherte Anmeldung schnell.",
        "Most videos, and every private or group post, need a sign-in.":
            "Die meisten Videos und jeder private oder Gruppenbeitrag brauchen eine Anmeldung.",
        "Region-limited and age-gated posts need a sign-in.":
            "Regional beschränkte und altersbeschränkte Beiträge brauchen eine Anmeldung.",
        "NSFW and quarantined subreddits need a sign-in.":
            "NSFW- und unter Quarantäne gestellte Subreddits brauchen eine Anmeldung.",
        "Reddit has no username and password path for yt-dlp; sign in with cookies.":
            "Reddit bietet yt-dlp keinen Weg über Benutzername und Passwort. Melden Sie sich mit Cookies an.",
        "Threads serves media to signed-in sessions only.":
            "Threads liefert Medien nur an angemeldete Sitzungen.",
        "LinkedIn video needs a signed-in session.":
            "LinkedIn-Videos brauchen eine angemeldete Sitzung.",
        "Sign in with cookies; LinkedIn has no credential path here.":
            "Melden Sie sich mit Cookies an. Für LinkedIn gibt es hier keinen Weg über Zugangsdaten.",
        "Private and subscriber-only tracks need a sign-in.":
            "Private Titel und Titel nur für Abonnenten brauchen eine Anmeldung.",
        "Only podcast episodes resolve. Spotify music is DRM-protected and cannot be downloaded.":
            "Nur Podcast-Folgen lassen sich abrufen. Musik auf Spotify ist DRM-geschützt und kann nicht heruntergeladen werden.",
        "Course video is served only to enrolled accounts.":
            "Kursvideos werden nur an eingeschriebene Konten geliefert.",
        "Course video needs a signed-in account that owns the course.":
            "Kursvideos brauchen ein angemeldetes Konto, das den Kurs besitzt.",
        "Posts are served only to a signed-in supporting account.":
            "Beiträge werden nur an ein angemeldetes unterstützendes Konto geliefert.",
        "Nebula is subscription-only.":
            "Nebula gibt es nur im Abonnement.",
        "Crunchyroll serves streams only to a signed-in account.":
            "Crunchyroll liefert Streams nur an ein angemeldetes Konto.",
        "Premium titles are DRM-protected and will not produce a file even with a valid sign-in.":
            "Premium-Titel sind DRM-geschützt und ergeben auch mit gültiger Anmeldung keine Datei.",
        "Large items can carry hundreds of files; expect long queues.":
            "Große Einträge können Hunderte Dateien enthalten. Rechnen Sie mit langen Warteschlangen.",
        "Not supported by yt-dlp; listed so the failure is not a mystery.":
            "Wird von yt-dlp nicht unterstützt. Aufgeführt, damit der Fehler kein Rätsel bleibt.",
        "URL is too long to download safely.":
            "Die URL ist zu lang, um sie sicher herunterzuladen.",
        "Enter a valid http or https URL.":
            "Geben Sie eine gültige http- oder https-URL ein.",
        "URLs that embed a username or password are not accepted. Paste the plain video link instead.":
            "URLs mit eingebettetem Benutzernamen oder Passwort werden nicht akzeptiert. Fügen Sie stattdessen den einfachen Videolink ein.",
        "That address is on a private, loopback, or link-local network. Astra Downloader only downloads from public sites.":
            "Diese Adresse liegt in einem privaten, Loopback- oder Link-Local-Netzwerk. Astra Downloader lädt nur von öffentlichen Websites herunter.",
        "That host is not a public internet address. Paste a normal video link such as https://www.reddit.com/r/…":
            "Dieser Host ist keine öffentliche Internetadresse. Fügen Sie einen normalen Videolink ein, etwa https://www.reddit.com/r/…",
        "Select playlist video {index}: {title}":
            "Playlist-Video {index} auswählen: {title}",
        "File name for playlist video {index}":
            "Dateiname für Playlist-Video {index}",
        "Format for playlist video {index}":
            "Format für Playlist-Video {index}",
        "Quality for playlist video {index}":
            "Qualität für Playlist-Video {index}",
        "Scanning playlist videos…":
            "Playlist-Videos werden gelesen…",
        "No playlist videos selected.":
            "Keine Playlist-Videos ausgewählt.",
        "Queued {count} videos from playlist.":
            "{count} Videos aus der Playlist eingereiht.",
        "Queued {count} videos; the rest were refused: {reason}":
            "{count} Videos eingereiht; der Rest wurde abgelehnt: {reason}",
        "The source no longer lists this item.":
            "Die Quelle führt diesen Eintrag nicht mehr.",
        "File missing. The history record is kept.":
            "Datei fehlt. Der Verlaufseintrag bleibt erhalten.",
        "File unavailable. Its drive or folder can't be reached right now.":
            "Datei nicht verfügbar. Ihr Laufwerk oder Ordner ist gerade nicht erreichbar.",
        "Link summary":
            "Link-Übersicht",
        "Length {duration}":
            "Länge {duration}",
        "Up to {height}p":
            "Bis zu {height}p",
        "At most about {size} for this choice":
            "Höchstens etwa {size} für diese Auswahl",
        "Couldn't preview this link. You can still add it to the queue.":
            "Für diesen Link gibt es keine Vorschau. Sie können ihn trotzdem zur Warteschlange hinzufügen.",
        "Reason: {reason}":
            "Grund: {reason}",
        "If downloads fail too, choose Show checks under Download health.":
            "Wenn auch Downloads fehlschlagen, wählen Sie Prüfungen anzeigen unter Download-Bereitschaft.",
        "Uses the chosen multilingual Whisper model and the first language in Subtitle languages. Base is more accurate than tiny and slower on the same computer. Setup downloads a newly chosen model after you save, and the current one stays in use until the new file is verified.":
            "Verwendet das gewählte mehrsprachige Whisper-Modell und die erste Sprache unter Untertitelsprachen. Base ist genauer als Tiny und auf demselben Computer langsamer. Ein neu gewähltes Modell lädt die Einrichtung nach dem Speichern herunter, und das bisherige bleibt in Gebrauch, bis die neue Datei geprüft ist.",
        "Transcription model":
            "Transkriptionsmodell",
        "Model":
            "Modell",
        "{chosen} is chosen but isn't downloaded yet, so {model} stays in use. Run setup to fetch it.":
            "{chosen} ist gewählt, aber noch nicht heruntergeladen, daher bleibt {model} in Gebrauch. Führen Sie die Einrichtung aus, um es abzurufen.",
        "Local transcription is enabled. {model} and the whisper.cpp runtime are ready.":
            "Lokale Transkription ist aktiviert. {model} und die whisper.cpp-Laufzeit sind bereit.",
        "{model} or the whisper.cpp runtime is incomplete or damaged. Run setup to fetch it again.":
            "{model} oder die whisper.cpp-Laufzeit ist unvollständig oder beschädigt. Führen Sie die Einrichtung erneut aus, um sie abzurufen.",
        "Run setup to download {model} and the whisper.cpp runtime before downloading.":
            "Führen Sie die Einrichtung aus, um {model} und die whisper.cpp-Laufzeit vor dem Download herunterzuladen.",
        "SABR":
            "SABR",
        "PO provider":
            "PO-Anbieter",
    },
    "en": {},
    "es": {
        "The site would not hand over this video.":
            "El sitio no entrega este vídeo.",
        "The video may be private, subscriber-only, deleted, or still being processed. Check the link plays in a browser, then retry.":
            "El vídeo puede ser privado, solo para suscriptores, estar eliminado o aún en proceso. Compruebe que el enlace se reproduce en un navegador y vuelva a intentarlo.",
        "check-link-and-retry":
            "check-link-and-retry",
        "Sites":
            "Sitios",
        "Search supported sites":
            "Buscar sitios compatibles",
        "Search by site name or domain":
            "Buscar por nombre o dominio",
        "Site category":
            "Categoría del sitio",
        "All categories":
            "Todas las categorías",
        "Sign-in needed":
            "Requiere iniciar sesión",
        "Sometimes":
            "A veces",
        "1 matching site.":
            "1 sitio coincidente.",
        "{total} matching sites.":
            "{total} sitios coincidentes.",
        "Showing {shown} of {total} matching sites. Narrow the search to see the rest.":
            "Mostrando {shown} de {total} sitios coincidentes. Acote la búsqueda para ver el resto.",
        "No sites match this search.":
            "Ningún sitio coincide con esta búsqueda.",
        "Live streaming":
            "Transmisión en directo",
        "Social":
            "Redes sociales",
        "Music and audio":
            "Música y audio",
        "News and broadcast":
            "Noticias y radiodifusión",
        "Learning":
            "Aprendizaje",
        "Anime":
            "Anime",
        "Sports":
            "Deportes",
        "Adult":
            "Adultos",
        "Sign-ins": "Inicios de sesión",
        "Browser extension": "Extensión del navegador",
        "Download": "Descargar",
        "History": "Historial",
        "Settings": "Configuración",
    },
    "fr": {
        "The site would not hand over this video.":
            "Le site ne fournit pas cette vidéo.",
        "The video may be private, subscriber-only, deleted, or still being processed. Check the link plays in a browser, then retry.":
            "La vidéo est peut-être privée, réservée aux abonnés, supprimée ou encore en cours de traitement. Vérifiez que le lien fonctionne dans un navigateur, puis réessayez.",
        "check-link-and-retry":
            "check-link-and-retry",
        "Sites":
            "Sites",
        "Search supported sites":
            "Rechercher les sites pris en charge",
        "Search by site name or domain":
            "Rechercher par nom ou domaine",
        "Site category":
            "Catégorie de site",
        "All categories":
            "Toutes les catégories",
        "Sign-in needed":
            "Connexion requise",
        "Sometimes":
            "Parfois",
        "1 matching site.":
            "1 site correspondant.",
        "{total} matching sites.":
            "{total} sites correspondants.",
        "Showing {shown} of {total} matching sites. Narrow the search to see the rest.":
            "Affichage de {shown} sites sur {total}. Affinez la recherche pour voir le reste.",
        "No sites match this search.":
            "Aucun site ne correspond à cette recherche.",
        "Live streaming":
            "Diffusion en direct",
        "Social":
            "Réseaux sociaux",
        "Music and audio":
            "Musique et audio",
        "News and broadcast":
            "Actualités et radiodiffusion",
        "Learning":
            "Apprentissage",
        "Anime":
            "Animation",
        "Sports":
            "Sports",
        "Adult":
            "Adulte",
        "Sign-ins": "Connexions",
        "Browser extension": "Extension du navigateur",
        "Download": "Télécharger",
        "History": "Historique",
        "Settings": "Paramètres",
    },
    "it": {
        "The site would not hand over this video.":
            "Il sito non consegna questo video.",
        "The video may be private, subscriber-only, deleted, or still being processed. Check the link plays in a browser, then retry.":
            "Il video potrebbe essere privato, riservato agli abbonati, eliminato o ancora in elaborazione. Verifica che il link si apra nel browser, poi riprova.",
        "check-link-and-retry":
            "check-link-and-retry",
        "Sites":
            "Siti",
        "Search supported sites":
            "Cerca tra i siti supportati",
        "Search by site name or domain":
            "Cerca per nome o dominio",
        "Site category":
            "Categoria del sito",
        "All categories":
            "Tutte le categorie",
        "Sign-in needed":
            "Accesso richiesto",
        "Sometimes":
            "A volte",
        "1 matching site.":
            "1 sito corrispondente.",
        "{total} matching sites.":
            "{total} siti corrispondenti.",
        "Showing {shown} of {total} matching sites. Narrow the search to see the rest.":
            "Vengono mostrati {shown} di {total} siti corrispondenti. Restringi la ricerca per vedere il resto.",
        "No sites match this search.":
            "Nessun sito corrisponde a questa ricerca.",
        "Live streaming":
            "Dirette streaming",
        "Social":
            "Social",
        "Music and audio":
            "Musica e audio",
        "News and broadcast":
            "Notizie e radiotelevisione",
        "Learning":
            "Formazione",
        "Anime":
            "Anime",
        "Sports":
            "Sport",
        "Adult":
            "Adulti",
        "Sign-ins": "Accessi",
        "Browser extension": "Estensione del browser",
        "Download": "Scarica",
        "History": "Cronologia",
        "Settings": "Impostazioni",
    },
    "ja": {
        "The site would not hand over this video.":
            "サイトがこの動画を提供しません。",
        "The video may be private, subscriber-only, deleted, or still being processed. Check the link plays in a browser, then retry.":
            "動画が非公開、サブスクライバー限定、削除済み、または処理中の可能性があります。ブラウザーでリンクが再生できることを確認してから再試行してください。",
        "check-link-and-retry":
            "check-link-and-retry",
        "Sites":
            "サイト",
        "Search supported sites":
            "対応サイトを検索",
        "Search by site name or domain":
            "名前またはドメインで検索",
        "Site category":
            "サイトのカテゴリ",
        "All categories":
            "すべてのカテゴリ",
        "Sign-in needed":
            "サインインが必要",
        "Sometimes":
            "場合による",
        "1 matching site.":
            "一致するサイト: 1 件",
        "{total} matching sites.":
            "一致するサイト: {total} 件",
        "Showing {shown} of {total} matching sites. Narrow the search to see the rest.":
            "一致する {total} 件のうち {shown} 件を表示しています。検索条件を絞り込むと残りを表示できます。",
        "No sites match this search.":
            "この検索に一致するサイトはありません。",
        "Live streaming":
            "ライブ配信",
        "Social":
            "ソーシャル",
        "Music and audio":
            "音楽・オーディオ",
        "News and broadcast":
            "ニュース・放送",
        "Learning":
            "学習",
        "Anime":
            "アニメ",
        "Sports":
            "スポーツ",
        "Adult":
            "アダルト",
        "Sign-ins": "サインイン",
        "Browser extension": "ブラウザー拡張機能",
        "Download": "ダウンロード",
        "History": "履歴",
        "Settings": "設定",
    },
    "ko": {
        "The site would not hand over this video.":
            "사이트가 이 동영상을 제공하지 않습니다.",
        "The video may be private, subscriber-only, deleted, or still being processed. Check the link plays in a browser, then retry.":
            "동영상이 비공개이거나 구독자 전용이거나 삭제되었거나 아직 처리 중일 수 있습니다. 브라우저에서 링크가 재생되는지 확인한 뒤 다시 시도하세요.",
        "check-link-and-retry":
            "check-link-and-retry",
        "Sites":
            "사이트",
        "Search supported sites":
            "지원 사이트 검색",
        "Search by site name or domain":
            "이름 또는 도메인으로 검색",
        "Site category":
            "사이트 분류",
        "All categories":
            "모든 분류",
        "Sign-in needed":
            "로그인 필요",
        "Sometimes":
            "경우에 따라",
        "1 matching site.":
            "일치하는 사이트 1개.",
        "{total} matching sites.":
            "일치하는 사이트 {total}개.",
        "Showing {shown} of {total} matching sites. Narrow the search to see the rest.":
            "일치하는 {total}개 중 {shown}개를 표시하고 있습니다. 검색어를 좁히면 나머지를 볼 수 있습니다.",
        "No sites match this search.":
            "이 검색과 일치하는 사이트가 없습니다.",
        "Live streaming":
            "라이브 스트리밍",
        "Social":
            "소셜",
        "Music and audio":
            "음악 및 오디오",
        "News and broadcast":
            "뉴스 및 방송",
        "Learning":
            "학습",
        "Anime":
            "애니메이션",
        "Sports":
            "스포츠",
        "Adult":
            "성인",
        "Sign-ins": "로그인",
        "Browser extension": "브라우저 확장 프로그램",
        "Download": "다운로드",
        "History": "기록",
        "Settings": "설정",
    },
    "pt_BR": {
        "The site would not hand over this video.":
            "O site não entrega este vídeo.",
        "The video may be private, subscriber-only, deleted, or still being processed. Check the link plays in a browser, then retry.":
            "O vídeo pode ser privado, exclusivo para assinantes, excluído ou ainda em processamento. Verifique se o link abre no navegador e tente novamente.",
        "check-link-and-retry":
            "check-link-and-retry",
        "Sites":
            "Sites",
        "Search supported sites":
            "Pesquisar sites compatíveis",
        "Search by site name or domain":
            "Pesquisar por nome ou domínio",
        "Site category":
            "Categoria do site",
        "All categories":
            "Todas as categorias",
        "Sign-in needed":
            "Requer login",
        "Sometimes":
            "Às vezes",
        "1 matching site.":
            "1 site correspondente.",
        "{total} matching sites.":
            "{total} sites correspondentes.",
        "Showing {shown} of {total} matching sites. Narrow the search to see the rest.":
            "Exibindo {shown} de {total} sites correspondentes. Refine a busca para ver o restante.",
        "No sites match this search.":
            "Nenhum site corresponde a esta busca.",
        "Live streaming":
            "Transmissão ao vivo",
        "Social":
            "Redes sociais",
        "Music and audio":
            "Música e áudio",
        "News and broadcast":
            "Notícias e radiodifusão",
        "Learning":
            "Aprendizagem",
        "Anime":
            "Anime",
        "Sports":
            "Esportes",
        "Adult":
            "Adulto",
        "Sign-ins": "Logins",
        "Browser extension": "Extensão do navegador",
        "Download": "Baixar",
        "History": "Histórico",
        "Settings": "Configurações",
    },
    "ru": {
        "The site would not hand over this video.":
            "Сайт не выдаёт это видео.",
        "The video may be private, subscriber-only, deleted, or still being processed. Check the link plays in a browser, then retry.":
            "Видео может быть приватным, доступным только подписчикам, удалённым или ещё обрабатываться. Проверьте, что ссылка открывается в браузере, и повторите попытку.",
        "check-link-and-retry":
            "check-link-and-retry",
        "Sites":
            "Сайты",
        "Search supported sites":
            "Поиск поддерживаемых сайтов",
        "Search by site name or domain":
            "Поиск по названию или домену",
        "Site category":
            "Категория сайта",
        "All categories":
            "Все категории",
        "Sign-in needed":
            "Требуется вход",
        "Sometimes":
            "Иногда",
        "1 matching site.":
            "1 подходящий сайт.",
        "{total} matching sites.":
            "Подходящих сайтов: {total}.",
        "Showing {shown} of {total} matching sites. Narrow the search to see the rest.":
            "Показано {shown} из {total} подходящих сайтов. Уточните поиск, чтобы увидеть остальные.",
        "No sites match this search.":
            "Нет сайтов, соответствующих этому запросу.",
        "Live streaming":
            "Прямые трансляции",
        "Social":
            "Соцсети",
        "Music and audio":
            "Музыка и аудио",
        "News and broadcast":
            "Новости и вещание",
        "Learning":
            "Обучение",
        "Anime":
            "Аниме",
        "Sports":
            "Спорт",
        "Adult":
            "Для взрослых",
        "Sign-ins": "Входы",
        "Browser extension": "Расширение браузера",
        "Download": "Скачать",
        "History": "История",
        "Settings": "Настройки",
    },
    "zh_CN": {
        "The site would not hand over this video.":
            "站点不提供此视频。",
        "The video may be private, subscriber-only, deleted, or still being processed. Check the link plays in a browser, then retry.":
            "该视频可能为私密、仅限订阅者、已删除或仍在处理中。请先确认链接能在浏览器中播放，然后重试。",
        "check-link-and-retry":
            "check-link-and-retry",
        "Sites":
            "站点",
        "Search supported sites":
            "搜索支持的站点",
        "Search by site name or domain":
            "按名称或域名搜索",
        "Site category":
            "站点分类",
        "All categories":
            "全部分类",
        "Sign-in needed":
            "需要登录",
        "Sometimes":
            "有时需要",
        "1 matching site.":
            "匹配到 1 个站点。",
        "{total} matching sites.":
            "匹配到 {total} 个站点。",
        "Showing {shown} of {total} matching sites. Narrow the search to see the rest.":
            "已显示 {total} 个匹配站点中的 {shown} 个。缩小搜索范围可查看其余站点。",
        "No sites match this search.":
            "没有与此搜索匹配的站点。",
        "Live streaming":
            "直播",
        "Social":
            "社交",
        "Music and audio":
            "音乐与音频",
        "News and broadcast":
            "新闻与广播",
        "Learning":
            "学习",
        "Anime":
            "动画",
        "Sports":
            "体育",
        "Adult":
            "成人",
        "Sign-ins": "登录",
        "Browser extension": "浏览器扩展",
        "Download": "下载",
        "History": "历史记录",
        "Settings": "设置",
    },
}


# These entries were added when the extractor began following Qt setters and
# constant picker loops. Keep the German catalogue complete so the advertised
# locale remains a genuinely translated build rather than an English fallback.
CATALOGS["de"].update({
    "yt-dlp freshness": "Aktualität von yt-dlp",
    "FFmpeg security and filters": "FFmpeg-Sicherheit und Filter",
    "Stored sign-in expiry": "Ablauf gespeicherter Anmeldungen",
    "Anonymous GitHub API budget": "Anonymes GitHub-API-Budget",
    "Proof-of-origin token provider": "Proof-of-Origin-Token-Anbieter",
    "refresh-ytdlp": "yt-dlp aktualisieren",
    "provision-runtime": "Laufzeit bereitstellen",
    "refresh-sign-in": "Anmeldung aktualisieren",
    "retry-github": "GitHub erneut versuchen",
    "use-sign-in": "Anmeldung verwenden",
    "choose-output-folder": "Ordner wählen",
    "review-state-location": "Einstellungen öffnen",
    "review-site-refusals": "Anmeldungen öffnen",
    "sync-system-clock": "Uhr prüfen",
    "Refresh yt-dlp": "yt-dlp aktualisieren",
    "Provision runtime": "Laufzeit bereitstellen",
    "Refresh ffmpeg": "FFmpeg aktualisieren",
    "Open sign-ins": "Anmeldungen öffnen",
    "Try again later": "Später erneut versuchen",
    "Choose a folder": "Ordner wählen",
    "Open settings": "Einstellungen öffnen",
    "Check the clock": "Uhr prüfen",
    "Fix": "Beheben",
    "Download folder": "Download-Ordner",
    "Settings and queue storage": "Speicherort für Einstellungen und Warteschlange",
    "Site availability": "Verfügbarkeit der Website",
    "System clock": "Systemuhr",
    "Choose a download folder this machine can write to.":
        "Wählen Sie einen Download-Ordner, in den dieser Rechner schreiben kann.",
    "Settings, queue and history live at {path}. Copy that folder before replacing this build.":
        "Einstellungen, Warteschlange und Verlauf liegen unter {path}. "
        "Kopieren Sie diesen Ordner, bevor Sie diese Version ersetzen.",
    "This machine's clock is out of step. Turn on automatic time in Windows Settings, then re-check.":
        "Die Uhr dieses Rechners geht falsch. Aktivieren Sie in den "
        "Windows-Einstellungen die automatische Zeit und prüfen Sie erneut.",
    "Checking": "Wird geprüft",
    "GitHub's anonymous budget is exhausted; retry after its reset.":
        "Das anonyme GitHub-Budget ist erschöpft; versuchen Sie es nach dem Zurücksetzen erneut.",
    "{action} for {label}": "{action} für {label}",
    "Format": "Format",
    "Quality": "Qualität",
    "Duration": "Dauer",
    "{count} {noun} rejected for {reasons} different reasons. First: {first}":
        "{count} {noun} aus {reasons} verschiedenen Gründen abgelehnt. Zuerst: {first}",
    "{label}: {value}": "{label}: {value}",
    "●  {status}": "●  {status}",
    "link": "Link",
    "links": "Links",
    "{count} {noun} rejected: {reason}":
        "{count} {noun} abgelehnt: {reason}",
    "Downloads {kind} in {languages}{format}, without the video. Change this under Settings, Post-processing.":
        "Lädt {kind} in {languages}{format} ohne Video herunter. Ändern Sie das unter Einstellungen, Nachbearbeitung.",
    "{signed_in} {site}. {count} {stored}.":
        "{signed_in} {site}. {count} {stored}.",
    "{label} could not be read and was set aside as {backup}. Restore puts the original back and reloads it.":
        "{label} konnte nicht gelesen werden und wurde als {backup} beiseitegelegt. Die Wiederherstellung legt das Original zurück und lädt es neu.",
    "Exported {settings} settings and {subscriptions} subscriptions.":
        "{settings} Einstellungen und {subscriptions} Abonnements exportiert.",
    "Imported {count} changed settings":
        "{count} geänderte Einstellungen importiert",
    "Download history cleared. Downloaded files were not removed.":
        "Downloadverlauf gelöscht. Heruntergeladene Dateien wurden nicht entfernt.",
    "Restored {count} download history {entry_label}.":
        "{count} Einträge des Downloadverlaufs wiederhergestellt.",
    "entry": "Eintrag",
    "entries": "Einträge",
    "Link copied.": "Link kopiert.",
    "Error copied.": "Fehler kopiert.",
    "Link ready. Check the options, then choose Download.":
        "Link bereit. Prüfen Sie die Optionen und wählen Sie dann Herunterladen.",
    "yt-dlp {yt}    •    ffmpeg {ffmpeg}":
        "yt-dlp {yt}    •    ffmpeg {ffmpeg}",
    "Show Astra Downloader": "Astra Downloader anzeigen",
    "Open downloads folder": "Downloads-Ordner öffnen",
    "Quit Astra Downloader": "Astra Downloader beenden",
    "{app} · {status}": "{app} · {status}",
    "MP3": "MP3",
    "M4A": "M4A",
    "Opus": "Opus",
    "FLAC": "FLAC",
    "WAV": "WAV",
    "MP4": "MP4",
    "MKV": "MKV",
    "WebM": "WebM",
    "Failed": "Fehlgeschlagen",
    "Cancelled": "Abgebrochen",
    "Nothing downloaded": "Nichts heruntergeladen",
    "All subscriptions": "Alle Abonnements",
    "Disabled": "Deaktiviert",
    "Needs attention": "Aufmerksamkeit erforderlich",
    "All sign-ins": "Alle Anmeldungen",
    "Stored and valid": "Gespeichert und gültig",
    "Expired": "Abgelaufen",
    "Missing on disk": "Auf Datenträger nicht vorhanden",
    "Creator, else auto-generated": "Vom Ersteller, sonst automatisch erzeugt",
    "Creator only": "Nur vom Ersteller",
    "Auto-generated only": "Nur automatisch erzeugt",
    "Same as source": "Wie Quelle",
    "SRT": "SRT",
    "WebVTT": "WebVTT",
    "ASS": "ASS",
    "LRC": "LRC",
    "creator subtitles, falling back to auto-generated":
        "Untertitel vom Ersteller, sonst automatisch erzeugte",
    "as {format}": "als {format}",
    "Confirm your download folder before adding a download.":
        "Bestätigen Sie den Downloadordner, bevor Sie einen Download hinzufügen.",
    "Paste a video link first.": "Fügen Sie zuerst einen Videolink ein.",
    "Save this download to": "Diesen Download speichern unter",
    "Search title or filename": "Titel oder Dateiname suchen",
    "{total} configured · {archived} archived · {queued} queued":
        "{total} konfiguriert · {archived} archiviert · {queued} eingereiht",
    "{signed_in} {site}. {stored}": "{signed_in} {site}. {stored}",
    "Select the exported cookies.txt": "Exportierte cookies.txt auswählen",
    "Added {title}. The first scan is scheduled now.":
        "{title} hinzugefügt. Der erste Scan ist jetzt geplant.",
    "Same as video folder": "Wie Videoordner",
    "Deno": "Deno",
    "Node 22+": "Node 22+",
    "QuickJS": "QuickJS",
    "Your server token was regenerated, so the browser extension needs pairing again.":
        "Ihr Servertoken wurde neu erzeugt. Die Browsererweiterung muss erneut gekoppelt werden.",
    "{total} / {limit} jobs": "{total} / {limit} Aufträge",
    "Export settings": "Einstellungen exportieren",
    "Import settings": "Einstellungen importieren",
    "No filtered history rows are available to export.":
        "Keine gefilterten Verlaufseinträge zum Exportieren vorhanden.",
    "Export download history": "Downloadverlauf exportieren",
    "Username": "Benutzername",
    "name@example.com": "name@beispiel.de",
    "Site password": "Passwort der Website",
    "Default, or a profile name": "Standard oder ein Profilname",
    "More": "Mehr",
    "Play, reveal, delete, copy the link or error, or download this again.":
        "Abspielen, im Ordner zeigen, löschen, Link oder Fehler kopieren oder erneut herunterladen.",
    "Right-click, or use More, for play, delete, copy and download again.":
        "Rechtsklick oder „Mehr“ für Abspielen, Löschen, Kopieren und erneutes Herunterladen.",
    "Both dates need to be YYYY-MM-DD, so neither is being used.":
        "Beide Datumsangaben müssen das Format JJJJ-MM-TT haben; keine von beiden wird verwendet.",
    "The saved-from date needs to be YYYY-MM-DD, so it is not being used.":
        "Das Datum „gespeichert ab“ muss das Format JJJJ-MM-TT haben und wird nicht verwendet.",
    "The through date needs to be YYYY-MM-DD, so it is not being used.":
        "Das Datum „bis“ muss das Format JJJJ-MM-TT haben und wird nicht verwendet.",
    "The saved-from date is after the through date, so nothing can match.":
        "Das Datum „gespeichert ab“ liegt nach dem Datum „bis“; damit kann nichts übereinstimmen.",
    "Exported one filtered history row to {path}.":
        "Ein gefilterter Verlaufseintrag nach {path} exportiert.",
    "Exported {count} filtered history rows to {path}.":
        "{count} gefilterte Verlaufseinträge nach {path} exportiert.",
    "Download history is already clear.": "Der Downloadverlauf ist bereits leer.",
    "Could not prepare the history undo snapshot. The existing history was preserved; check disk permissions and retry.":
        "Der Rückgängig-Schnappschuss für den Verlauf konnte nicht vorbereitet werden. Der vorhandene Verlauf blieb erhalten. Prüfen Sie die Berechtigungen und versuchen Sie es erneut.",
    "Could not clear download history. The existing history was preserved; check disk permissions and retry.":
        "Der Downloadverlauf konnte nicht gelöscht werden. Der vorhandene Verlauf blieb erhalten. Prüfen Sie die Berechtigungen und versuchen Sie es erneut.",
    "No cleared history entries to restore.":
        "Keine gelöschten Verlaufseinträge zum Wiederherstellen vorhanden.",
    "Could not restore download history. The Undo snapshot is still available; check disk permissions and retry.":
        "Der Downloadverlauf konnte nicht wiederhergestellt werden. Der Rückgängig-Schnappschuss ist noch verfügbar. Prüfen Sie die Berechtigungen und versuchen Sie es erneut.",
    "Retry queued: {title}": "Erneuter Versuch eingereiht: {title}",
    "Download resumed.": "Download fortgesetzt.",
    "Checking…": "Wird geprüft …",
    "Select folder": "Ordner auswählen",
    "Copied video link staged. Review the options, then choose Add to queue.":
        "Kopierter Videolink vorgemerkt. Prüfen Sie die Optionen und wählen Sie Zur Warteschlange hinzufügen.",
    "Endpoint copied.": "Endpunkt kopiert.",
    "Review diagnostics": "Diagnose prüfen",
    "Review redacted diagnostics": "Geschwärzte Diagnose prüfen",
    "Review the support data before saving or copying it.":
        "Prüfen Sie die Supportdaten vor dem Speichern oder Kopieren.",
    "Read-only support data with private values removed.":
        "Schreibgeschützte Supportdaten, aus denen private Werte entfernt wurden.",
    "Save diagnostics": "Diagnose speichern",
    "Save the redacted diagnostics as a JSON file.":
        "Geschwärzte Diagnose als JSON-Datei speichern.",
    "Copy to clipboard": "In Zwischenablage kopieren",
    "Copy the redacted diagnostics and close this review.":
        "Geschwärzte Diagnose kopieren und diese Prüfung schließen.",
    "Close the diagnostics review without copying anything.":
        "Diagnoseprüfung schließen, ohne etwas zu kopieren.",
    "{name} {page}": "{name} {page}",
    "{open_label} {name}": "{open_label} {name}",
    "Clip ranges apply to a single link. Remove the extra links or clear the clip range.":
        "Clipbereiche gelten für einen einzelnen Link. Entfernen Sie die zusätzlichen Links oder löschen Sie den Clipbereich.",
    "Queued {id}{suffix}.": "{id}{suffix} eingereiht.",
    "Queued {count} downloads.": "{count} Downloads eingereiht.",
    "{label}: {path}": "{label}: {path}",
    "{label} {title}": "{label} {title}",
    "Every {minutes} min · next scan {next_scan}":
        "Alle {minutes} Min. · nächster Scan {next_scan}",
    "{browser}. {warning}": "{browser}. {warning}",
    "{count} {discarded}": "{count} {discarded}",
    "That cookie file is too large to be a browser export.":
        "Diese Cookie-Datei ist zu groß für einen Browserexport.",
    "{label}: {error} Update the stored sign-in for this site, then test again.":
        "{label}: {error} Aktualisieren Sie die gespeicherte Anmeldung für diese Website und testen Sie erneut.",
    "Start the local companion before adding a subscription.":
        "Starten Sie den lokalen Begleiter, bevor Sie ein Abonnement hinzufügen.",
    "{label}: {language}": "{label}: {language}",
    "{label} could not be restored. Its backup is at {backup}.":
        "{label} konnte nicht wiederhergestellt werden. Die Sicherung befindet sich unter {backup}.",
    "Destination confirmed: {folder}. Setup can continue in the background.":
        "Ziel bestätigt: {folder}. Die Einrichtung kann im Hintergrund fortgesetzt werden.",
    "Confirm a folder before your first download.":
        "Bestätigen Sie vor dem ersten Download einen Ordner.",
    "The download folder validator is unavailable. Check the log and retry.":
        "Die Prüfung des Downloadordners ist nicht verfügbar. Prüfen Sie das Protokoll und versuchen Sie es erneut.",
    "Could not save the download folder. Check disk permissions and retry.":
        "Der Downloadordner konnte nicht gespeichert werden. Prüfen Sie die Berechtigungen und versuchen Sie es erneut.",
    "Next: {action}": "Nächster Schritt: {action}",
    "ETA {eta}": "Restzeit {eta}",
    "Preparing download": "Download wird vorbereitet",
    "{count} stored sign-ins are listed by site only. Add them again after importing.":
        "{count} gespeicherte Anmeldungen sind nur nach Website aufgeführt. Fügen Sie sie nach dem Import erneut hinzu.",
    "{added} subscriptions added, {skipped} already present":
        "{added} Abonnements hinzugefügt, {skipped} bereits vorhanden",
    "sign-ins still needed for {sites}": "Anmeldungen weiterhin erforderlich für {sites}",
    "not carried: {settings}": "nicht übernommen: {settings}",
    "{start} to {end} of {filtered} filtered · {total} retained · limit {limit}":
        "{start} bis {end} von {filtered} gefiltert · {total} behalten · Limit {limit}",
    "0 of {filtered} filtered · {total} retained · limit {limit}":
        "0 von {filtered} gefiltert · {total} behalten · Limit {limit}",
    "History retention": "Verlaufsaufbewahrung",
    "Maximum number of download records to keep locally. Files are never deleted.":
        "Maximale Anzahl lokaler Downloadaufzeichnungen. Dateien werden nie gelöscht.",
    " entries": " Einträge",
    "Subscription archive": "Abonnementarchiv",
    "yt-dlp {version} is ready.": "yt-dlp {version} ist bereit.",
    "{quality}p": "{quality}p",
    "Video link staged. Open Downloads to review it before adding it to the queue.":
        "Videolink vorgemerkt. Öffnen Sie Downloads, um ihn vor dem Einreihen zu prüfen.",
    "ffmpeg refresh complete.": "ffmpeg-Aktualisierung abgeschlossen.",
    "Setup complete.": "Einrichtung abgeschlossen.",
    "ffmpeg refresh failed. The previous copy is still installed.":
        "Die ffmpeg-Aktualisierung ist fehlgeschlagen. Die vorherige Version ist weiterhin installiert.",
    "Setup didn't finish. It will be tried again automatically.":
        "Die Einrichtung wurde nicht abgeschlossen. Sie wird automatisch erneut versucht.",
    "mp3": "mp3",
    "m4a": "m4a",
    "opus": "opus",
    "flac": "flac",
    "wav": "wav",
    "mp4": "mp4",
    "mkv": "mkv",
    "webm": "webm",
    "Not set": "Nicht festgelegt",
    "{target} (unavailable)": "{target} (nicht verfügbar)",
    "creator subtitles only": "nur Untertitel vom Ersteller",
    "auto-generated subtitles only": "nur automatisch erzeugte Untertitel",
    "Saving to {path}.": "Speichern unter {path}.",
    "Could not read stored sign-ins: {error} Check that the install folder is readable, then reopen this page.":
        "Gespeicherte Anmeldungen konnten nicht gelesen werden: {error} Prüfen Sie, ob der Installationsordner lesbar ist, und öffnen Sie diese Seite erneut.",
    "{count} {auth} · {from_label} {source} · {state}":
        "{count} {auth} · {from_label} {source} · {state}",
    "Could not read that file: {error} Check the path and its permissions, then choose the file again.":
        "Datei konnte nicht gelesen werden: {error} Prüfen Sie den Pfad und dessen Berechtigungen und wählen Sie die Datei erneut aus.",
    "{removed} {site}.": "{removed} {site}.",
    "Download complete": "Download abgeschlossen",
    "Download failed": "Download fehlgeschlagen",
    "Download failed: {reason}": "Download fehlgeschlagen: {reason}",
    "No failure details were recorded.":
        "Es wurden keine Fehlerdetails aufgezeichnet.",
    "Could not write the bundle: {error} Choose a folder you can write to, then export again.":
        "Das Paket konnte nicht geschrieben werden: {error} Wählen Sie einen beschreibbaren Ordner und exportieren Sie erneut.",
    "Could not read that bundle: {error} Choose a bundle exported by Astra Downloader, then import again.":
        "Das Paket konnte nicht gelesen werden: {error} Wählen Sie ein von Astra Downloader exportiertes Paket und importieren Sie erneut.",
    "Could not export download history: {error} Choose a folder you can write to, then export again.":
        "Downloadverlauf konnte nicht exportiert werden: {error} Wählen Sie einen beschreibbaren Ordner und exportieren Sie erneut.",
    "no reason was reported": "es wurde kein Grund gemeldet",
    "Still running in the tray so Astra Deck can keep sending downloads.":
        "Läuft weiterhin im Infobereich, damit Astra Deck Downloads senden kann.",
    "{label} {date}": "{label} {date}",
    "for an accurate ffmpeg clip": "für einen präzisen ffmpeg-Clip",
    "for a yt-dlp clip": "für einen yt-dlp-Clip",
    "Pause between subtitle requests": "Pause zwischen Untertitelanfragen",
    "Seconds between subtitle-track requests. Helps avoid subtitle rate limits; 0 disables it.":
        "Sekunden zwischen Anfragen für Untertitelspuren. Hilft, Ratenbegrenzungen für Untertitel zu vermeiden; 0 deaktiviert die Pause.",
    # Playlist staging, pipeline steps, command inspector and the Deno
    # security floor (2026-08-14).
    "{count} videos": "{count} Videos",
    "Copy command": "Befehl kopieren",
    "Close": "Schließen",
    "Review playlist": "Playlist überprüfen",
    "Review playlist videos": "Playlist-Videos überprüfen",
    "(untitled playlist)": "(unbenannte Playlist)",
    "Select all": "Alle auswählen",
    "Select every video in this playlist preview.":
        "Alle Videos in dieser Playlist-Vorschau auswählen.",
    "Deselect all": "Alle abwählen",
    "Clear every selection in this playlist preview.":
        "Alle Auswahlen in dieser Playlist-Vorschau aufheben.",
    "Invert": "Umkehren",
    "Select unselected videos and clear selected videos.":
        "Nicht ausgewählte Videos auswählen und ausgewählte Videos abwählen.",
    "Duration {duration}": "Dauer {duration}",
    "No videos found": "Keine Videos gefunden",
    "This playlist did not return any videos. Close this review and try the link again.":
        "Diese Playlist hat keine Videos zurückgegeben. Schließen Sie die Prüfung und versuchen Sie den Link erneut.",
    "Download selected": "Auswahl herunterladen",
    "{selected} of {total} selected": "{selected} von {total} ausgewählt",
    "Download selected ({count})": "Auswahl herunterladen ({count})",
    "Version pins": "Versions-Fixierungen",
    "Subscription delivery": "Abonnement-Zustellung",
    "Subscription delivery settings": "Einstellungen zur Abonnement-Zustellung",
    "Subscription": "Abonnement",
    "Anything left empty follows the settings every other download uses. Fill one in to give this subscription its own.":
        "Alles, was leer bleibt, folgt den Einstellungen jedes anderen Downloads. "
        "F\u00fcllen Sie ein Feld aus, um diesem Abonnement eigene zu geben.",
    "Download audio only": "Nur Audio herunterladen",
    "Fetch again when a better version appears":
        "Erneut holen, wenn eine bessere Fassung erscheint",
    "Re-download a captured video only when the site offers a taller one than the copy on disk. This checks every captured video on every scan, so it costs a lookup per item.":
        "Ein erfasstes Video nur dann erneut laden, wenn die Website eine "
        "höhere Auflösung anbietet als die Kopie auf der Festplatte. "
        "Das prüft bei jedem Scan jedes erfasste Video und kostet daher "
        "eine Abfrage pro Eintrag.",
    "The usual download folder": "Der \u00fcbliche Download-Ordner",
    "Subscription download folder": "Download-Ordner des Abonnements",
    "Subscription format": "Format des Abonnements",
    "Subscription quality": "Qualit\u00e4t des Abonnements",
    "Naming template": "Namensvorlage",
    "The usual naming template": "Die \u00fcbliche Namensvorlage",
    "Subscription naming template": "Namensvorlage des Abonnements",
    "A yt-dlp output template, relative to the folder above. Only the allowed fields are accepted, and it must keep %(ext)s.":
        "Eine yt-dlp-Ausgabevorlage, relativ zum Ordner oben. Es werden nur die "
        "erlaubten Felder akzeptiert, und %(ext)s muss erhalten bleiben.",
    "Choose where this subscription saves":
        "W\u00e4hlen, wohin dieses Abonnement speichert",
    "Save": "Speichern",
    "Delivery": "Zustellung",
    "Where this subscription saves, and in what format, quality and naming.":
        "Wohin dieses Abonnement speichert, und in welchem Format, welcher "
        "Qualit\u00e4t und Benennung.",
    "Delivery settings saved.": "Zustellungseinstellungen gespeichert.",
    "That subscription no longer exists.": "Dieses Abonnement gibt es nicht mehr.",
    "Archive": "Archiv",
    "What this subscription has captured, and which items to let through again.":
        "Was dieses Abonnement erfasst hat und welche Eintr\u00e4ge erneut "
        "durchgelassen werden.",
    "Captured subscription items": "Erfasste Abonnement-Eintr\u00e4ge",
    "Archive action result": "Ergebnis der Archivaktion",
    "{count} captured": "{count} erfasst",
    "Nothing captured yet": "Noch nichts erfasst",
    "The file is no longer on this machine.":
        "Die Datei ist auf diesem Rechner nicht mehr vorhanden.",
    "Items appear here after this subscription's first scan queues something.":
        "Eintr\u00e4ge erscheinen hier, sobald der erste Scan dieses Abonnements "
        "etwas einreiht.",
    "Allow again": "Erneut zulassen",
    "Allowed": "Zugelassen",
    "Forget this item so the next scan can fetch it again. The file already on disk is left alone.":
        "Diesen Eintrag vergessen, damit der n\u00e4chste Scan ihn erneut holen "
        "kann. Die bereits gespeicherte Datei bleibt unber\u00fchrt.",
    "The next scan can fetch that item again.":
        "Der n\u00e4chste Scan kann diesen Eintrag erneut holen.",
    "The archive could not be read.": "Das Archiv konnte nicht gelesen werden.",
    "More than one video is named {name}. Give each a different name, or leave the name empty.":
        "Mehrere Videos heißen {name}. Geben Sie jedem einen anderen Namen "
        "oder lassen Sie das Feld leer.",
    "An update keeps downloads working and can also take away something that was working, such as a hardware encoder. Pin a tool to hold it at the version installed now. Roll back puts the previous copy back and pins there.":
        "Ein Update hält Downloads am Laufen und kann zugleich etwas "
        "wegnehmen, das funktioniert hat, etwa einen Hardware-Encoder. "
        "Fixieren Sie ein Werkzeug auf die jetzt installierte Version. "
        "Zurückrollen stellt die vorherige Kopie wieder her und fixiert sie.",
    "Pin": "Fixieren",
    "Unpin": "Fixierung aufheben",
    "Roll back": "Zurückrollen",
    "Not pinned": "Nicht fixiert",
    "Not pinned. {version} installed": "Nicht fixiert. {version} installiert",
    "Not installed": "Nicht installiert",
    "Installed {version}": "Installiert {version}",
    "Installed {version}, below the {floor} security floor":
        "Installiert {version}, unterhalb der Sicherheitsuntergrenze {floor}",
    "Pinned version for {tool}": "Fixierte Version für {tool}",
    "Put {version} back and pin there.": "{version} wiederherstellen und dort fixieren.",
    "Nothing has been replaced yet, so there is nothing to go back to.":
        "Es wurde noch nichts ersetzt, also gibt es nichts, wohin zurückgerollt werden könnte.",
    "Version pin result": "Ergebnis der Versions-Fixierung",
    "Pinned bytes are SHA-256 {digest}": "Fixierte Bytes haben SHA-256 {digest}",
    "Type the version to hold this tool at, then choose Pin.":
        "Geben Sie die Version ein, auf der dieses Werkzeug bleiben soll, und "
        "wählen Sie dann Fixieren.",
    "Choose which videos should be added to the download queue, and change the format, quality or name of any of them.":
        "Wählen Sie, welche Videos in die Warteschlange kommen, und ändern Sie "
        "Format, Qualität oder Namen einzelner Videos.",
    "Apply to selected": "Auf Auswahl anwenden",
    "Apply": "Anwenden",
    "Applied to {count} videos": "Auf {count} Videos angewendet",
    "Format to apply to the selected videos":
        "Format, das auf die ausgewählten Videos angewendet wird",
    "Quality to apply to the selected videos":
        "Qualität, die auf die ausgewählten Videos angewendet wird",
    "Give every selected video the format and quality chosen here.":
        "Allen ausgewählten Videos das hier gewählte Format und die gewählte Qualität geben.",
    "In archive": "Im Archiv",
    "Already in the subscription archive.": "Bereits im Abonnement-Archiv.",
    "A subscription scan already captured this video. Tick it to download it again.":
        "Ein Abonnement-Scan hat dieses Video bereits erfasst. Ankreuzen, um es erneut zu laden.",
    "Use the naming template": "Namensvorlage verwenden",
    "Leave empty to name this file the way every other download is named. A name here applies to this video only.":
        "Leer lassen, damit diese Datei wie jeder andere Download benannt wird. "
        "Ein Name hier gilt nur für dieses Video.",
    "Close the playlist review without adding anything to the queue.":
        "Playlist-Prüfung schließen, ohne etwas zur Warteschlange hinzuzufügen.",
    "Add the selected playlist videos to the download queue.":
        "Ausgewählte Playlist-Videos zur Download-Warteschlange hinzufügen.",
    "yt-dlp command": "yt-dlp-Befehl",
    "Review redacted yt-dlp command": "Geschwärzten yt-dlp-Befehl prüfen",
    "Review or copy the redacted command used for this download.":
        "Den für diesen Download verwendeten geschwärzten Befehl prüfen oder kopieren.",
    "(untitled)": "(ohne Titel)",
    "View yt-dlp command": "yt-dlp-Befehl anzeigen",
    "Command for {title}": "Befehl für {title}",
    "This is the exact command line used for this job. Credentials, tokens, and cookie paths are redacted.":
        "Dies ist die exakte Befehlszeile dieses Auftrags. Zugangsdaten, Token und Cookie-Pfade sind geschwärzt.",
    "No command recorded.": "Kein Befehl aufgezeichnet.",
    "Redacted yt-dlp command": "Geschwärzter yt-dlp-Befehl",
    "Read-only command text with private values removed.":
        "Schreibgeschützter Befehlstext, aus dem private Werte entfernt wurden.",
    "Copy command status": "Status beim Kopieren des Befehls",
    "Copied to clipboard.": "In die Zwischenablage kopiert.",
    "Paste a playlist link first.": "Zuerst einen Playlist-Link einfügen.",
    "Enter a playlist URL to review.": "Zum Überprüfen eine Playlist-URL eingeben.",
    "Security floor": "Sicherheitsuntergrenze",
    "Fetching metadata": "Metadaten werden abgerufen",
    "Could not preview playlist.": "Playlist-Vorschau nicht möglich.",
    "Runtime floor": "Laufzeituntergrenze",
    "Embedding metadata": "Metadaten werden eingebettet",
    "{runtime} {version} is below the security floor {floor}; update it before downloading.":
        "{runtime} {version} liegt unter der Sicherheitsuntergrenze {floor}; vor dem Herunterladen aktualisieren.",
    "Generating subtitles": "Untertitel werden erzeugt",
    "required": "erforderlich",
    "{runtime} {version} is below the runtime floor {floor}; update it before downloading.":
        "{runtime} {version} liegt unter der Laufzeituntergrenze {floor}; vor dem Herunterladen aktualisieren.",
    "Review playlist": "Playlist überprüfen",
    "Preview and select videos in this playlist before downloading.":
        "Videos dieser Playlist vor dem Herunterladen ansehen und auswählen.",
    "The configured Deno runtime is below Astra Downloader's security floor.":
        "Die konfigurierte Deno-Laufzeit liegt unter der Sicherheitsuntergrenze von Astra Downloader.",
    "Update Deno to the security floor shown in the readiness panel, then retry.":
        "Deno auf die im Bereitschaftsbereich angezeigte Sicherheitsuntergrenze aktualisieren und erneut versuchen.",
    # Chrome/Edge native-host pairing (2026-08-14).
    "That is not a Chrome extension ID. Copy the 32-letter ID shown on chrome://extensions.":
        "Das ist keine Chrome-Erweiterungs-ID. Die 32-Buchstaben-ID von chrome://extensions kopieren.",
    "Could not save the extension IDs. Check disk permissions and retry.":
        "Die Erweiterungs-IDs konnten nicht gespeichert werden. Datenträgerberechtigungen prüfen und erneut versuchen.",
    "Chrome and Edge are paired. Reload the extension once and its download button can hand off.":
        "Chrome und Edge sind gekoppelt. Die Erweiterung einmal neu laden, dann kann ihr Download-Button übergeben.",
    "Saved. This portable copy registers no browser hosts. Pair from an installed copy.":
        "Gespeichert. Diese portable Kopie registriert keine Browser-Hosts. Koppeln Sie über eine installierte Kopie.",
    "Chrome and Edge pairing cleared.": "Kopplung mit Chrome und Edge aufgehoben.",
    "Cleared. This copy registers no browser hosts.":
        "Entfernt. Diese Kopie registriert keine Browser-Hosts.",
    "Register": "Registrieren",
    "32-letter extension ID. Separate multiple IDs with commas.":
        "Erweiterungs-ID aus 32 Buchstaben. Trennen Sie mehrere IDs durch Kommas.",
    "Chrome and Edge extension IDs": "Erweiterungs-IDs für Chrome und Edge",
    "Write the Chrome and Edge native-messaging registration for these IDs.":
        "Die Native-Messaging-Registrierung für Chrome und Edge für diese IDs schreiben.",
    "Chrome pairing status": "Status der Chrome-Kopplung",
    "Pair userscript": "Userscript koppeln",
    "Let the Astra Deck userscript collect the token once in the next two minutes.":
        "Das Astra-Deck-Userscript darf das Token in den nächsten zwei Minuten einmal abholen.",
    "Userscript pairing status": "Status der Userscript-Kopplung",
    "Waiting for the userscript, {time} left. Press a download button on YouTube now.":
        "Warten auf das Userscript, noch {time}. Drücken Sie jetzt auf YouTube einen Download-Button.",
    "The userscript is paired. Its download buttons work now.":
        "Das Userscript ist gekoppelt. Seine Download-Buttons funktionieren jetzt.",
    "Two minutes passed without a request from the userscript. Choose Pair userscript and try again.":
        "Zwei Minuten sind ohne Anfrage vom Userscript vergangen. Wählen Sie „Userscript koppeln“ und versuchen Sie es erneut.",
    "Allow extension pairing": "Erweiterungskopplung erlauben",
    "Let one Chrome or Edge extension pair in the next two minutes.":
        "Eine Chrome- oder Edge-Erweiterung darf sich in den nächsten zwei Minuten koppeln.",
    "Waiting for an extension, {time} left. Press a download button in Astra Deck now.":
        "Warten auf eine Erweiterung, noch {time}. Drücken Sie jetzt in Astra Deck einen Download-Button.",
    "Paired extension {id}. If that isn't the ID chrome://extensions shows for Astra Deck, remove it here and choose Register.":
        "Erweiterung {id} ist gekoppelt. Wenn chrome://extensions für Astra Deck eine andere ID zeigt, entfernen Sie diese hier und wählen Sie „Registrieren“.",
    "Two minutes passed without a request from an extension. Choose Allow extension pairing and try again.":
        "Zwei Minuten sind ohne Anfrage einer Erweiterung vergangen. Wählen Sie „Erweiterungskopplung erlauben“ und versuchen Sie es erneut.",
    "Extension {id} asked to pair, but its ID couldn't be saved. Choose Allow extension pairing and try again.":
        "Die Erweiterung {id} wollte sich koppeln, aber ihre ID konnte nicht gespeichert werden. Wählen Sie „Erweiterungskopplung erlauben“ und versuchen Sie es erneut.",
    "The userscript is paired through {origin}. That should be your userscript manager. If it isn't, choose Regenerate next to the private token in Settings.":
        "Das Userscript ist über {origin} gekoppelt. Das sollte Ihr Userscript-Manager sein. Falls nicht, wählen Sie in den Einstellungen neben dem privaten Token „Neu erzeugen“.",
    "The userscript asked, but Astra had no token to give it. Start the server, then choose Pair userscript again.":
        "Das Userscript hat angefragt, aber Astra hatte kein Token dafür. Starten Sie den Server und wählen Sie dann erneut „Userscript koppeln“.",
    # SponsorBlock category checkboxes on the Settings page.
    "Sponsor": "Sponsor",
    "Intro": "Intro",
    "Outro": "Abspann",
    "Self-promotion": "Eigenwerbung",
    "Recap or preview": "Rückblick oder Vorschau",
    "Filler": "Füllmaterial",
    "Interaction reminder": "Interaktionserinnerung",
    "Non-music section": "Abschnitt ohne Musik",
    "Hook or greeting": "Aufhänger oder Begrüßung",
    "Highlight": "Highlight",
    "Chapter": "Kapitel",
})


# Page navigation and progressive disclosure.
CATALOGS["de"].update({
    "Add a sign-in above when a video needs an account.": "Füge oben eine Anmeldung hinzu, wenn ein Video ein Konto erfordert.",
    "Adjust network access and site-specific options.": "Passen Sie den Netzwerkzugriff und die Optionen für einzelne Websites an.",
    "Allow pairing, then use a download button in Astra Deck within two minutes.": "Kopplung erlauben und innerhalb von zwei Minuten eine Download-Schaltfläche in Astra Deck verwenden.",
    "Browser": "Browser",
    "Category": "Kategorie",
    "Changes apply when you save.": "Änderungen werden beim Speichern übernommen.",
    "Channel or playlist link": "Link zum Kanal oder zur Playlist",
    "Check every": "Prüfen alle",
    "Choose a cookies.txt file exported from the browser where you signed in to this site.": "Wähle eine cookies.txt-Datei aus dem Browser, in dem du bei dieser Website angemeldet bist.",
    "Choose how Astra looks and the language you prefer.": "Wählen Sie das Aussehen von Astra und Ihre bevorzugte Sprache.",
    "Choose where your files are saved.": "Wählen Sie, wo Ihre Dateien gespeichert werden.",
    "Chrome and Edge": "Chrome und Edge",
    "Connect your browser": "Browser verbinden",
    "Connection details and activity": "Verbindungsdetails und Aktivität",
    "Control how Astra behaves in the background.": "Legen Sie fest, wie Astra im Hintergrund arbeitet.",
    "Downloading by pasting a link never needs this server.": "Downloads über eingefügte Links benötigen diesen Server nicht.",
    "Downloads": "Downloads",
    "Find a site, then paste its link on the Download page.": "Finde eine Website und füge ihren Link auf der Download-Seite ein.",
    "Find files you downloaded.": "Finde deine heruntergeladenen Dateien.",
    "Firefox can usually be read directly. For Chrome or Edge, import a cookies.txt file.": "Firefox kann meist direkt gelesen werden. Importiere bei Chrome oder Edge eine cookies.txt-Datei.",
    "Firefox is registered automatically.": "Firefox wird automatisch registriert.",
    "Folders": "Ordner",
    "For manual pairing, paste the ID from chrome://extensions. Separate multiple IDs with commas. Only the signed .crx build pairs on its own.": "Für die manuelle Kopplung die ID aus chrome://extensions einfügen. Mehrere IDs durch Kommas trennen. Nur die signierte .crx-Version koppelt sich automatisch.",
    "General": "Allgemein",
    "Hide site profile, audio language, password, clip range, file name and start time controls.": "Website-Profil, Audiosprache, Passwort, Clipbereich, Dateiname und Startzeit ausblenden.",
    "Import method": "Importmethode",
    "Keep your tools current and manage your settings.": "Halten Sie Ihre Werkzeuge aktuell und verwalten Sie Ihre Einstellungen.",
    "Launch Astra in the system tray.": "Astra im Infobereich starten.",
    "Make Astra work your way.": "Passen Sie Astra an Ihre Bedürfnisse an.",
    "Manual extension IDs, local address and server log.": "Manuelle Erweiterungs-IDs, lokale Adresse und Serverprotokoll.",
    "Matching settings from every category.": "Passende Einstellungen aus allen Kategorien.",
    "Minimize to the tray instead of closing the application.": "In den Infobereich minimieren, statt die Anwendung zu schließen.",
    "More filters": "Weitere Filter",
    "More filters ({count})": "Weitere Filter ({count})",
    "New uploads are queued while Astra is running.": "Neue Uploads werden eingereiht, solange Astra läuft.",
    "Open downloads": "Downloads öffnen",
    "Pair the Astra Deck userscript, then use a download button on YouTube.": "Das Astra-Deck-Userscript koppeln und eine Download-Schaltfläche auf YouTube verwenden.",
    "Paste a link. Choose a format. Save it.": "Link einfügen. Format wählen. Speichern.",
    "Profile (optional)": "Profil (optional)",
    "Regenerating the token in Settings unpairs the userscript.": "Ein neues Token in den Einstellungen hebt die Kopplung des Userscripts auf.",
    "Save a site sign-in for private or members-only videos.": "Speichere eine Website-Anmeldung für private Videos oder Videos nur für Mitglieder.",
    "Search results": "Suchergebnisse",
    "Send downloads from your browser with Astra Deck.": "Downloads mit Astra Deck direkt aus dem Browser senden.",
    "Set your preferred formats and download behavior.": "Legen Sie Ihre bevorzugten Formate und das Downloadverhalten fest.",
    "Settings categories": "Einstellungskategorien",
    "Settings category": "Einstellungskategorie",
    "Show a system notification when a download completes.": "Eine Systembenachrichtigung anzeigen, wenn ein Download abgeschlossen ist.",
    "Show a system notification when a download fails.": "Eine Systembenachrichtigung anzeigen, wenn ein Download fehlschlägt.",
    "Show or hide format and saved-date filters.": "Filter für Format und Speicherdatum ein- oder ausblenden.",
    "Show site profile, audio language, password, clip range, file name and start time controls.": "Website-Profil, Audiosprache, Passwort, Clipbereich, Dateiname und Startzeit anzeigen.",
    "Sign-in": "Anmeldung",
    "Sign-in import method": "Importmethode für die Anmeldung",
    "Sign-ins stay on this PC and are sent only to their site.": "Anmeldungen bleiben auf diesem PC und werden nur an ihre jeweilige Website gesendet.",
    "Site": "Website",
    "Site address": "Website-Adresse",
    "Stored sign-ins": "Gespeicherte Anmeldungen",
    "Tools and download health": "Werkzeuge und Downloadbereitschaft",
    "Username and password": "Benutzername und Passwort",
    "Userscript": "Userscript",
    "Watch channels and playlists. Download new uploads automatically.": "Kanälen und Playlists folgen. Neue Uploads automatisch herunterladen.",
    "Your downloads": "Ihre Downloads",
    "Your everyday preferences.": "Ihre alltäglichen Einstellungen.",
    "Your subscriptions": "Ihre Abonnements",
    "example.com": "example.com",
})


# Installation and update progress.
CATALOGS["de"].update({
    "Checking the installed version...": "Installierte Version wird geprüft...",
    "Closing Astra Downloader...": "Astra Downloader wird geschlossen...",
    "Closing the running downloader...": "Laufender Downloader wird geschlossen...",
    "Installing Astra Downloader": "Astra Downloader wird installiert",
    "Installing Astra Downloader...": "Astra Downloader wird installiert...",
    "Installing the update...": "Update wird installiert...",
    "Preparing setup…": "Installation wird vorbereitet…",
    "Restoring the previous version...": "Vorherige Version wird wiederhergestellt...",
    "Setup couldn't finish.": "Die Installation konnte nicht abgeschlossen werden.",
    "Setup error details": "Details zum Installationsfehler",
    "Setup progress": "Installationsfortschritt",
    "Astra Downloader is not responding. Closing it now...": "Astra Downloader reagiert nicht und wird jetzt geschlossen...",
    "This window closes when setup finishes.": "Dieses Fenster schließt sich nach Abschluss der Installation.",
    "Updating Astra Downloader": "Astra Downloader wird aktualisiert",
    "Updating shortcuts and browser connections...": "Verknüpfungen und Browser-Verbindungen werden aktualisiert...",
    "Verifying the new app...": "Neue Anwendung wird überprüft...",
    "Version {version}": "Version {version}",
    "Astra Downloader doesn't collect telemetry or give your PC an ID. Apart from the sites you download from, it contacts GitHub for these two on its own. You can change both later in Settings under Maintenance.":
        "Astra Downloader sammelt keine Telemetrie und vergibt keine Kennung für Ihren PC. Abgesehen von den Seiten, von denen Sie herunterladen, kontaktiert es GitHub von sich aus nur für diese beiden Punkte. Sie können beide später unter Einstellungen > Wartung ändern.",
    "Setup also downloads yt-dlp, FFmpeg and, when YouTube needs one, a JavaScript runtime from GitHub. FFmpeg is replaced when it's a month old unless you pin its version.":
        "Die Installation lädt außerdem yt-dlp, FFmpeg und, falls YouTube eine braucht, eine JavaScript-Laufzeit von GitHub. FFmpeg wird nach einem Monat ersetzt, sofern Sie die Version nicht festlegen.",
    "Read the privacy statement": "Datenschutzerklärung lesen",
    "Install": "Installieren",
})


# App updates from GitHub and open extension pairing.
CATALOGS["de"].update({
    "Astra Downloader": "Astra Downloader",
    "Check GitHub for new versions": "Auf GitHub nach neuen Versionen suchen",
    "Asks GitHub about 90 seconds after start and every six hours whether a newer Astra Downloader is out. Turned off, Astra never asks unless you choose Check for app updates.":
        "Fragt GitHub etwa 90 Sekunden nach dem Start und danach alle sechs Stunden, ob es eine neuere Version von Astra Downloader gibt. Ausgeschaltet fragt Astra nur, wenn Sie „Nach App-Updates suchen“ wählen.",
    "Keep Astra Downloader up to date automatically": "Astra Downloader automatisch aktuell halten",
    "When the check finds a new release, it installs over this one while no downloads are running. Settings, history and the queue stay as they are.":
        "Findet die Prüfung eine neue Version, wird sie über diese installiert, sobald keine Downloads laufen. Einstellungen, Verlauf und Warteschlange bleiben unverändert.",
    "Check for app updates": "Nach App-Updates suchen",
    "Check GitHub now and install a newer release if there is one.":
        "GitHub jetzt prüfen und eine neuere Version installieren, falls es eine gibt.",
    "App update status": "Status des App-Updates",
    "Checking GitHub for a newer version…": "GitHub wird auf eine neuere Version geprüft…",
    "Couldn't reach GitHub to check for updates. Check your connection and try again.":
        "GitHub war für die Update-Suche nicht erreichbar. Prüfen Sie Ihre Verbindung und versuchen Sie es erneut.",
    "Astra Downloader {version} is the newest version.": "Astra Downloader {version} ist die neueste Version.",
    "Astra Downloader {version} is out. Download it from the GitHub releases page.":
        "Astra Downloader {version} ist erschienen. Laden Sie die Version von der GitHub-Releases-Seite herunter.",
    "Astra Downloader {version} is ready. Choose Check for app updates to install it.":
        "Astra Downloader {version} ist verfügbar. Wählen Sie „Nach App-Updates suchen“, um die Version zu installieren.",
    "Astra Downloader {version} is ready to install from Settings.":
        "Astra Downloader {version} kann in den Einstellungen installiert werden.",
    "Astra Downloader {version} installs as soon as the current downloads finish.":
        "Astra Downloader {version} wird installiert, sobald die laufenden Downloads abgeschlossen sind.",
    "Downloading Astra Downloader {version}. The app restarts when it's ready.":
        "Astra Downloader {version} wird heruntergeladen. Die App startet neu, sobald das Update bereit ist.",
    "Restarting to finish the update…": "Neustart, um das Update abzuschließen…",
    "The new release isn't fully published yet. Astra Downloader will try again later.":
        "Die neue Version ist noch nicht vollständig veröffentlicht. Astra Downloader versucht es später erneut.",
    "The update didn't install. The current version was kept; check the log for details.":
        "Das Update wurde nicht installiert. Die aktuelle Version wurde beibehalten; prüfen Sie das Protokoll.",
    "Update available": "Update verfügbar",
    "Let browser extensions connect without asking": "Browser-Erweiterungen ohne Nachfrage verbinden lassen",
    "Any copy of Astra Deck, in any browser or profile on this computer, connects on its own. Turn this off to approve each new extension from the Browser extension page. Websites can't connect either way.":
        "Jede Kopie von Astra Deck in jedem Browser oder Profil auf diesem Computer verbindet sich von selbst. Schalten Sie dies aus, um jede neue Erweiterung auf der Seite „Browser-Erweiterung“ einzeln freizugeben. Websites können sich in keinem Fall verbinden.",
})


def catalogue_coverage():
    """Report how many source strings each catalogue actually declares.

    A missing entry is written out below as its own English source, which is
    what Qt needs to fall back cleanly — but it also makes an untranslated
    catalogue byte-indistinguishable from a finished one, so nothing could
    see that a locale was advertised and empty.

    Coverage counts *declared* keys, not values that differ from English. A
    real translation may coincide with its source — German keeps "Video",
    "Audio" and "Server offline" — and counting differences would report a
    finished catalogue as incomplete.
    """
    known = set(SOURCE_STRINGS)
    report = {}
    for locale, translations in CATALOGS.items():
        declared = sum(1 for source in translations if source in known)
        report[locale] = (declared, len(SOURCE_STRINGS))
    return report


def write_ts(locale, translations):
    root = ET.Element(
        "TS",
        {
            "version": "2.1",
            "language": locale.replace("_", "-"),
            "sourcelanguage": "en",
        },
    )
    context = ET.SubElement(root, "context")
    ET.SubElement(context, "name").text = "AstraDownloader"
    for source in SOURCE_STRINGS:
        message = ET.SubElement(context, "message")
        ET.SubElement(message, "source").text = source
        translation = ET.SubElement(message, "translation")
        translation.text = translations.get(source, source)
    tree = ET.ElementTree(root)
    ET.indent(tree, space="  ")
    target = OUTPUT_DIR / f"astra_downloader_{locale}.ts"
    # Bytes, not tree.write(path): that opens the file in text mode, so on
    # Windows every line came out CRLF against the repository's eol=lf.
    target.write_bytes(ET.tostring(root, encoding="utf-8", xml_declaration=True))
    return target


def find_lrelease():
    # build.py passes the one it found. Run on its own, look beside this
    # interpreter first: an unactivated venv's Scripts folder isn't on PATH.
    named = os.environ.get("ASTRA_LRELEASE", "").strip()
    if named and Path(named).is_file():
        return named
    for folder in dict.fromkeys((sysconfig.get_path("scripts"), str(Path(sys.executable).parent))):
        for name in ("pyside6-lrelease", "lrelease", "lrelease-qt6"):
            candidate = Path(folder) / f"{name}.exe"
            if folder and candidate.is_file():
                return str(candidate)
    for name in ("pyside6-lrelease", "lrelease", "lrelease-qt6"):
        found = shutil.which(name)
        if found:
            return found
    raise SystemExit(
        "Qt lrelease is required to refresh companion .qm files. "
        "Install the Qt/PySide development tools or retain the reviewed compiled catalogues."
    )


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    compiler = find_lrelease()
    for locale, translations in CATALOGS.items():
        ts_path = write_ts(locale, translations)
        qm_path = ts_path.with_suffix(".qm")
        subprocess.run(
            [compiler, str(ts_path), "-qm", str(qm_path)],
            check=True,
        )
        if not qm_path.exists() or qm_path.stat().st_size < 100:
            raise SystemExit(f"Translation compiler did not produce {qm_path}")
    print(f"Compiled {len(CATALOGS)} companion translation catalogues.")
    for locale, (translated, total) in sorted(catalogue_coverage().items()):
        if locale == "en":
            continue
        note = "" if translated == total else "   <- incomplete"
        print(f"  {locale:>5}: {translated}/{total} strings translated{note}")


if __name__ == "__main__":
    main()
