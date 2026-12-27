import time
from plyer import accelerometer, notification
from plyer import email

# Kontaktperson
kontakt = "Angehöriger"

def sturz_erkennen():
    accelerometer.enable()

    while True:
        x = accelerometer.acceleration[0]
        y = accelerometer.acceleration[1]
        z = accelerometer.acceleration[2]

        bewegung = (x**2 + y**2 + z**2)**0.5

        if bewegung > 25:
            notification.notify(
                title="STURZ ERKANNT!",
                message="Bitte überprüfen Sie die ältere Person!",
                timeout=10
            )

            print("Notfall! Kontaktperson benachrichtigen.")

        time.sleep(0.5)

sturz_erkennen()
