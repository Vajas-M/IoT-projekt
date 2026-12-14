import os
import time
from PIL import ImageGrab

# =======================================================
# BEÁLLÍTÁSOK
# =======================================================
MENTES_MAPPA = "yolo_tanitokepek"  # Ide menti a képeket
MINDEN_X_MASODPERC = 5             # Hány másodpercenként mentsen egy képet

# Mappa létrehozása, ha még nem létezik
if not os.path.exists(MENTES_MAPPA):
    os.makedirs(MENTES_MAPPA)

kep_szamlalo = 1

print(f"Automatikus képernyőmentés a '{MENTES_MAPPA}' mappába {MINDEN_X_MASODPERC} másodpercenként...")
print("A leállításhoz nyomd meg a Ctrl+C gombkombinációt a konzolban!")

try:
    while True and kep_szamlalo <= 150:
        # Teljes képernyő lefotózása
        screenshot = ImageGrab.grab()
        
        # Fájlnév generálása és mentés
        fajlnev = os.path.join(MENTES_MAPPA, f"screenshot_{kep_szamlalo:04d}.jpg")
        screenshot.save(fajlnev, "JPEG")
        
        print(f"[+] Kép elmentve: {fajlnev}")
        kep_szamlalo += 1
        
        # Várakozás a következő mentésig
        time.sleep(MINDEN_X_MASODPERC)

except KeyboardInterrupt:
    print("\nAdatgyűjtés sikeresen leállítva.")