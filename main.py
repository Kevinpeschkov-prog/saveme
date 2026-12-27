import json
import os
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from plyer import accelerometer, notification, vibrator

SCHWELLE = 25
COUNTDOWN = 20
MESSUNGEN_PRO_SEKUNDE = 50
RUHE_MINUTEN = 60

GRUEN = (0.1, 0.6, 0.3, 1)
ROT = (0.8, 0.1, 0.1, 1)
GRAU = (0.3, 0.3, 0.35, 1)


def staerke(werte):
    if not werte or None in werte[:3]:
        return None
    x, y, z = werte[:3]
    return (x**2 + y**2 + z**2) ** 0.5


class SaveMeApp(App):
    title = "SaveMe"

    def build(self):
        self.zustand = "aus"
        self.rest = 0
        self.ruhe = 0
        self.messung = None
        self.uhr = None
        self.standort = {}
        self.einstellungen = self.laden()

        seite = BoxLayout(orientation="vertical", padding=30, spacing=14)
        self.text = Label(font_size="24sp", halign="center", valign="middle", size_hint_y=0.9)
        self.text.bind(size=lambda feld, groesse: setattr(feld, "text_size", groesse))
        self.knopf = Button(font_size="26sp", background_normal="", size_hint_y=0.9)
        self.knopf.bind(on_release=self.knopf_gedrueckt)
        self.test = Button(text="Sturz testen", font_size="18sp", size_hint_y=0.4)
        self.test.bind(on_release=lambda _: self.sturz())
        self.feld_name = TextInput(text=self.einstellungen.get("name", ""),
                                   hint_text="Name der Kontaktperson",
                                   multiline=False, size_hint_y=0.4, font_size="18sp")
        self.feld_nummer = TextInput(text=self.einstellungen.get("nummer", ""),
                                     hint_text="Handynummer, z.B. +49151...",
                                     multiline=False, size_hint_y=0.4, font_size="18sp")
        speichern = Button(text="Kontakt speichern", font_size="18sp", size_hint_y=0.4)
        speichern.bind(on_release=self.kontakt_speichern)
        for teil in (self.text, self.knopf, self.test,
                     Label(text="Kontaktperson", size_hint_y=0.3, font_size="16sp"),
                     self.feld_name, self.feld_nummer, speichern):
            seite.add_widget(teil)
        self.zeigen("Ueberwachung ist aus", "Starten", GRUEN)
        self.rechte_anfragen()
        self.gps_start()
        return seite

    def pfad(self):
        return os.path.join(self.user_data_dir, "einstellungen.json")

    def laden(self):
        try:
            with open(self.pfad()) as datei:
                return json.load(datei)
        except Exception:
            return {"name": "", "nummer": ""}

    def kontakt_speichern(self, _):
        self.einstellungen = {"name": self.feld_name.text.strip(),
                              "nummer": self.feld_nummer.text.strip()}
        try:
            with open(self.pfad(), "w") as datei:
                json.dump(self.einstellungen, datei)
            self.text.text = "Kontakt gespeichert"
        except Exception as fehler:
            self.text.text = "Speichern ging nicht"
            print("Speichern:", fehler)

    def rechte_anfragen(self):
        try:
            from android.permissions import request_permissions, Permission
            request_permissions([Permission.SEND_SMS,
                                 Permission.ACCESS_FINE_LOCATION,
                                 Permission.POST_NOTIFICATIONS])
        except Exception:
            pass

    def gps_start(self):
        try:
            from plyer import gps
            gps.configure(on_location=self.auf_standort, on_status=lambda *a: None)
            gps.start(minTime=2000, minDistance=5)
        except Exception as fehler:
            print("GPS:", fehler)

    def auf_standort(self, **daten):
        self.standort = daten

    def maps_link(self):
        if self.standort.get("lat") is not None:
            return f"https://maps.google.com/?q={self.standort['lat']},{self.standort['lon']}"
        return "Standort unbekannt"

    def zeigen(self, text, knopf, farbe):
        self.text.text = text
        self.knopf.text = knopf
        self.knopf.background_color = farbe

    def knopf_gedrueckt(self, _):
        if self.zustand == "aus":
            self.starten()
        elif self.zustand == "aktiv":
            self.stoppen()
        else:
            self.entwarnung()

    def starten(self):
        try:
            accelerometer.enable()
        except Exception:
            self.text.text = "Kein Bewegungssensor gefunden"
            return
        Window.allow_screensaver = False
        self.ruhe = 0
        self.messung = Clock.schedule_interval(self.messen, 1 / MESSUNGEN_PRO_SEKUNDE)
        self.zustand = "aktiv"
        self.zeigen("Ueberwachung laeuft", "Stoppen", GRAU)

    def stoppen(self):
        if self.messung:
            self.messung.cancel()
            self.messung = None
            accelerometer.disable()
        Window.allow_screensaver = True
        self.zustand = "aus"
        self.zeigen("Ueberwachung ist aus", "Starten", GRUEN)

    def messen(self, zeit):
        wert = staerke(accelerometer.acceleration)
        if self.zustand != "aktiv" or wert is None:
            return
        if wert > SCHWELLE:
            self.sturz()
            return
        if abs(wert - 9.81) > 1.5:
            self.ruhe = 0
        else:
            self.ruhe += zeit
            if self.ruhe >= RUHE_MINUTEN * 60:
                self.sturz()

    def sturz(self):
        if self.zustand in ("countdown", "alarm"):
            return
        self.zustand = "countdown"
        self.rest = COUNTDOWN
        self.zeigen(f"Sturz erkannt!\nAlarm in {self.rest} Sekunden", "Mir geht's gut", GRUEN)
        self.vibrieren(1)
        self.uhr = Clock.schedule_interval(self.ticken, 1)

    def ticken(self, _):
        self.rest -= 1
        if self.rest > 0:
            self.text.text = f"Sturz erkannt!\nAlarm in {self.rest} Sekunden"
            return
        self.uhr.cancel()
        self.alarm()

    def alarm(self):
        self.zustand = "alarm"
        self.zeigen("ALARM!\nHilfe wird gerufen", "Alarm beenden", ROT)
        self.vibrieren(5)
        name = self.einstellungen.get("name") or "der Person"
        nachricht = f"Notfall bei {name}. Bitte sofort melden. Standort: {self.maps_link()}"
        try:
            notification.notify(title="STURZ ERKANNT!", message=nachricht)
        except Exception as fehler:
            print("Benachrichtigung:", fehler)
        self.sms_senden(nachricht)

    def sms_senden(self, nachricht):
        nummer = self.einstellungen.get("nummer")
        if not nummer:
            print("Keine Nummer gespeichert")
            return
        try:
            from plyer import sms
            sms.send(recipient=nummer, message=nachricht)
        except Exception as fehler:
            print("SMS:", fehler)

    def entwarnung(self):
        self.uhr.cancel()
        self.ruhe = 0
        if self.messung:
            self.zustand = "aktiv"
            self.zeigen("Ueberwachung laeuft", "Stoppen", GRAU)
        else:
            self.stoppen()

    def vibrieren(self, sekunden):
        try:
            vibrator.vibrate(sekunden)
        except Exception as fehler:
            print("Vibration:", fehler)


if __name__ == "__main__":
    SaveMeApp().run()
