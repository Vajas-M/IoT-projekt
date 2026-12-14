import cv2
import json
import os
import time  # Beillesztve az időméréshez
from pywebostv.connection import WebOSClient
from pywebostv.controls import MediaControl
from ultralytics import YOLO

# =======================================================
# 1. BEÁLLÍTÁSOK
# =======================================================
TV_IP = "192.168.0.116"  # Ide írd be a TV-d IP címét
TOKEN_FILE = "tv_token.json"
MODEL_PATH = "4logo.pt"   # A betanított YOLO modelled fájlja
CONF_THRESHOLD = 0.5    # Minimum konfidencia szint (50%)
DELAY_TIME = 2.0 # 2 másodperces várakozási idő

# =======================================================
# 2. LG TV CSATLAKOZÁS ÉS PÁROSÍTÁS
# =======================================================
print(f"Csatlakozás a TV-hez ({TV_IP})...")
client = WebOSClient(TV_IP)
client.connect()

store = {}
if os.path.exists(TOKEN_FILE):
   with open(TOKEN_FILE, 'r') as f:
        store = json.load(f)

for status in client.register(store):
    if status == WebOSClient.PROMPTED:
        print("KÉRLEK, FOGADD EL A CSATLAKOZÁST A TV KÉPERNYŐJÉN!")
    elif status == WebOSClient.REGISTERED:
        print("Sikeres csatlakozás a TV-hez!")

with open(TOKEN_FILE, 'w') as f:
    json.dump(store, f)

media_control = MediaControl(client)
def set_tv_mute(mute_state):
    try:
        media_control.mute(mute_state)
        if mute_state:
            print("Parancs küldve: NÉMÍTÁS BE (Reklám vagy csatornaváltás)")
        else:
            print("Parancs küldve: HANG VISSZA (Műsor megy)")
    except Exception as e:
        print(f"Hiba a hálózati parancs küldésekor: {e}")

# =======================================================
# 3. YOLO MODELL BETÖLTÉSE
# =======================================================
print("YOLO modell betöltése...")
model = YOLO(MODEL_PATH)

# =======================================================
# 4. VIDEÓ FELDOLGOZÁS ÉS LOGÓ FIGYELÉS
# =======================================================
window_name = 'HDMI Stream - YOLO'
cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
cv2.moveWindow(window_name, 1920, 0)
cv2.setWindowProperty(window_name, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
cap = cv2.VideoCapture(1) 
is_muted = False 

# Beillesztve: Időzítő változók az állapotok követéséhez
logo_lost_time = None
logo_found_time = None

while True:
    ret, frame = cap.read()
    if not ret:
        print("Megszakadt a videójel.")
        break
    # YOLO predikció futtatása a képkockán
    # verbose=False kikapcsolja a YOLO belső konzolos spamelését
    results = model(frame, verbose=False)
    logo_found = False
    best_conf = 0.0
    detected_class = ""
    
    # Eredmények feldolgozása
    for box in results[0].boxes:
        conf = float(box.conf[0])
        class_id = int(box.cls[0])
        class_name = model.names[class_id]
        if conf >= CONF_THRESHOLD:
            logo_found = True
            if conf > best_conf:
                best_conf = conf
                detected_class = class_name
                
    # Konzol kimenet
    if logo_found:
        print(f"[+] LOGÓ MEGVAN | Csatorna: {detected_class} | Bizonyosság: {best_conf:.2f}")
    else:
        print("[-] NINCS LOGÓ (Vagy reklám megy, vagy sötét a kép)")

    # Beillesztve: Aktuális idő lekérése a logikához
    current_time = time.time()

    # --- NÉMÍTÁS LOGIKA (IDŐZÍTÉSSEL) ---
    if logo_found:
        logo_lost_time = None  # Reseteljük a némítási időzítőt, mert van logó
        
        if is_muted:
            # Ha némítva van, elindítjuk az időzítőt a hang visszakapcsolásához
            if logo_found_time is None:
                logo_found_time = current_time
            # Ha eltelt a 2 másodperc, visszahozzuk a hangot
            elif current_time - logo_found_time >= DELAY_TIME:
                set_tv_mute(False)
                is_muted = False
                logo_found_time = None
        else:
            logo_found_time = None
    else:
        logo_found_time = None  # Reseteljük a hangosítási időzítőt, mert nincs logó
        
        if not is_muted:
            # Ha van hang, elindítjuk az időzítőt a némításhoz
            if logo_lost_time is None:
                logo_lost_time = current_time
            # Ha eltelt a 2 másodperc, némítunk
            elif current_time - logo_lost_time >= DELAY_TIME:
                set_tv_mute(True)
                is_muted = True
                logo_lost_time = None
        else:
            logo_lost_time = None

    # A YOLO által rajzolt bounding boxok megjelenítése a képernyőn
    annotated_frame = results[0].plot()
    cv2.imshow(window_name, annotated_frame)

    # Kilépés
    key = cv2.waitKey(1) & 0xFF
    if key == 27 or key == ord('q'):
        if is_muted:
            set_tv_mute(False)
        break

cap.release()
cv2.destroyAllWindows()