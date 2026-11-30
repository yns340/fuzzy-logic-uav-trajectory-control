from datetime import datetime
import os
import numpy as np
import pandas as pd
import skfuzzy as fuzz
from skfuzzy import control as ctrl

os.makedirs("logs", exist_ok=True)
log_dosya_yolu = "logs/02_fuzzy_engine_log.txt"


def log_yaz(mesaj, dosya):
  print(mesaj)
  dosya.write(mesaj + "\n")


with open(log_dosya_yolu, "w", encoding="utf-8") as log_file:
  log_yaz("==========================================================", log_file)
  log_yaz(
      "ADIM 2: 3 GİRDİLİ BULANIK KARAR MOTORU VE SİMÜLASYON RAPORU", log_file
  )
  log_yaz(
      f"Tarih/Saat: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", log_file
  )
  log_yaz(
      "==========================================================\n", log_file
  )

  # 1. İŞLENMİŞ VERİYİ DİNAMİK OKUMA
  girdi_yolu = "db/processed_flight.csv"
  df = pd.read_csv(girdi_yolu)
  satir_sayisi = len(df)

  log_yaz(f"[1] GİRDİ VERİSİ YÜKLENDİ ({girdi_yolu})", log_file)
  log_yaz(f"- İşlenecek Zaman Adımı Sayısı: {satir_sayisi}\n", log_file)

  # 2. EVRENLERİN (UNIVERSE OF DISCOURSE) TANIMLANMASI
  xte_min, xte_max = -4.5, 4.5
  hdg_min, hdg_max = -60.0, 60.0
  hiz_min, hiz_max = 0.0, 3.2
  komut_min, komut_max = -100, 100

  xte = ctrl.Antecedent(np.arange(xte_min, xte_max + 0.1, 0.05), "xte")
  heading_err = ctrl.Antecedent(
      np.arange(hdg_min, hdg_max + 0.5, 0.5), "heading_error"
  )
  hiz = ctrl.Antecedent(np.arange(hiz_min, hiz_max + 0.1, 0.05), "hiz")
  komut = ctrl.Consequent(np.arange(komut_min, komut_max + 1, 1), "komut")

  # 3. ÜYELİK FONKSİYONLARI (MEMBERSHIP FUNCTIONS)
  # Girdi 1: XTE (Metre) -> (-) Sol, (+) Sağ
  xte["sol_yuksek"] = fuzz.trapmf(xte.universe, [xte_min, xte_min, -1.8, -0.9])
  xte["sol_dusuk"] = fuzz.trimf(xte.universe, [-1.4, -0.65, -0.1])
  xte["rotada"] = fuzz.trimf(xte.universe, [-0.35, 0.0, 0.35])
  xte["sag_dusuk"] = fuzz.trimf(xte.universe, [0.1, 0.65, 1.4])
  xte["sag_yuksek"] = fuzz.trapmf(xte.universe, [0.9, 1.8, xte_max, xte_max])

  # Girdi 2: Heading Error (Derece) -> (-) Burun rotanın solunda, (+) Burun rotanın sağında
  heading_err["burun_sol"] = fuzz.trapmf(
      heading_err.universe, [hdg_min, hdg_min, -35.0, -10.0]
  )
  heading_err["burun_hizali"] = fuzz.trimf(
      heading_err.universe, [-15.0, 0.0, 15.0]
  )
  heading_err["burun_sag"] = fuzz.trapmf(
      heading_err.universe, [10.0, 35.0, hdg_max, hdg_max]
  )

  # Girdi 3: Hız (m/s)
  hiz["yavas"] = fuzz.trapmf(hiz.universe, [hiz_min, hiz_min, 0.3, 0.8])
  hiz["normal"] = fuzz.trimf(hiz.universe, [0.5, 1.2, 1.9])
  hiz["hizli"] = fuzz.trapmf(hiz.universe, [1.5, 2.2, hiz_max, hiz_max])

  # Çıktı: Dönüş Komutu (-100 Sert Sol, +100 Sert Sağ)
  komut["sert_sol"] = fuzz.trapmf(
      komut.universe, [komut_min, komut_min, -75, -45]
  )
  komut["yumusak_sol"] = fuzz.trimf(komut.universe, [-60, -30, -5])
  komut["duz_git"] = fuzz.trimf(komut.universe, [-15, 0, 15])
  komut["yumusak_sag"] = fuzz.trimf(komut.universe, [5, 30, 60])
  komut["sert_sag"] = fuzz.trapmf(
      komut.universe, [45, 75, komut_max, komut_max]
  )

  # 4. KURAL TABANI TASARIMI (HAVACILIK GÜDÜM MANTIĞI)
  # Not: Yönelim hatası (heading_error) ile konum hatası (xte) birbirini dengeler.
  kurallar = [
      # --- SOLA YÜKSEK SAPMA (XTE < -0.9m) ---
      # Burun da sola veya hizalı bakıyorsa -> Sert Sağa Kır
      ctrl.Rule(
          xte["sol_yuksek"] & (heading_err["burun_sol"] | heading_err["burun_hizali"]),
          komut["sert_sag"],
      ),
      # Burun zaten sağa (rotaya doğru) çevrilmişse ve yavaşsa -> Yumuşak Sağa Kır (Overshoot önleme)
      ctrl.Rule(
          xte["sol_yuksek"] & heading_err["burun_sag"] & hiz["yavas"],
          komut["yumusak_sag"],
      ),
      # Burun sağa dönük ama hız yüksekse -> Hala dışarı savrulma riski var, Sert Sağa Kır
      ctrl.Rule(
          xte["sol_yuksek"] & heading_err["burun_sag"] & (hiz["normal"] | hiz["hizli"]),
          komut["sert_sag"],
      ),
      # --- SOLA DÜŞÜK SAPMA (-1.4m < XTE < -0.1m) ---
      ctrl.Rule(
          xte["sol_dusuk"] & heading_err["burun_sol"],
          komut["sert_sag"],
      ),
      ctrl.Rule(
          xte["sol_dusuk"] & heading_err["burun_hizali"] & hiz["hizli"],
          komut["sert_sag"],
      ),
      ctrl.Rule(
          xte["sol_dusuk"] & heading_err["burun_hizali"] & (hiz["yavas"] | hiz["normal"]),
          komut["yumusak_sag"],
      ),
      # Burun zaten sağa bakıyorsa -> Rotaya kendiliğinden giriyor, Düz Git veya çok hafif düzelt
      ctrl.Rule(
          xte["sol_dusuk"] & heading_err["burun_sag"],
          komut["duz_git"],
      ),
      # --- TAM ROTADA (-0.35m < XTE < +0.35m) ---
      ctrl.Rule(xte["rotada"] & heading_err["burun_hizali"], komut["duz_git"]),
      # Rotada ama burun sağa dönükse -> Rotadan çıkmamak için Yumuşak Sola düzelt
      ctrl.Rule(xte["rotada"] & heading_err["burun_sag"], komut["yumusak_sol"]),
      # Rotada ama burun sola dönükse -> Rotadan çıkmamak için Yumuşak Sağa düzelt
      ctrl.Rule(xte["rotada"] & heading_err["burun_sol"], komut["yumusak_sag"]),
      # --- SAĞA DÜŞÜK SAPMA (+0.1m < XTE < +1.4m) ---
      # Burun da sağa bakıyorsa (rotadan uzaklaşıyor) -> Sert Sola Kır
      ctrl.Rule(
          xte["sag_dusuk"] & heading_err["burun_sag"],
          komut["sert_sol"],
      ),
      ctrl.Rule(
          xte["sag_dusuk"] & heading_err["burun_hizali"] & hiz["hizli"],
          komut["sert_sol"],
      ),
      ctrl.Rule(
          xte["sag_dusuk"] & heading_err["burun_hizali"] & (hiz["yavas"] | hiz["normal"]),
          komut["yumusak_sol"],
      ),
      # Burun zaten sola (rotaya) dönükse -> Düz Git
      ctrl.Rule(
          xte["sag_dusuk"] & heading_err["burun_sol"],
          komut["duz_git"],
      ),
      # --- SAĞA YÜKSEK SAPMA (XTE > +0.9m) ---
      # Burun sağa veya hizalı bakıyorsa -> Sert Sola Kır
      ctrl.Rule(
          xte["sag_yuksek"] & (heading_err["burun_sag"] | heading_err["burun_hizali"]),
          komut["sert_sol"],
      ),
      # Burun zaten sola (rotaya) çevrilmişse ve yavaşsa -> Yumuşak Sola Kır
      ctrl.Rule(
          xte["sag_yuksek"] & heading_err["burun_sol"] & hiz["yavas"],
          komut["yumusak_sol"],
      ),
      ctrl.Rule(
          xte["sag_yuksek"] & heading_err["burun_sol"] & (hiz["normal"] | hiz["hizli"]),
          komut["sert_sol"],
      ),
  ]

  kural_sayisi = len(kurallar)
  log_yaz("[2] BULANIK MİMARİ VE KURAL TABANI", log_file)
  log_yaz("- Çıkarım Metodu: Mamdani Fuzzy Inference System", log_file)
  log_yaz("- Durulaştırma (Defuzzification): Centroid (Ağırlık Merkezi)", log_file)
  log_yaz(
      f"- Aktif Girdiler: xte [{xte_min}, {xte_max}], heading_error"
      f" [{hdg_min}, {hdg_max}], hiz [{hiz_min}, {hiz_max}]",
      log_file,
  )
  log_yaz(f"- Toplam Aktif Kural Sayısı: {kural_sayisi}\n", log_file)

  log_yaz("[3] TANIMLANAN BULANIK KURALLAR", log_file)
  for idx_r, r in enumerate(kurallar, 1):
    log_yaz(f"  Kural {idx_r:02d}: {r}", log_file)
  log_yaz("", log_file)

  # 5. SİMÜLASYONUN ÇALIŞTIRILMASI
  otopilot_kontrol = ctrl.ControlSystem(kurallar)
  sim = ctrl.ControlSystemSimulation(otopilot_kontrol)

  komut_sonuclari = []
  aksiyon_etiketleri = []

  for _, row in df.iterrows():
    sim.input["xte"] = np.clip(row["xte"], xte_min, xte_max)
    sim.input["heading_error"] = np.clip(row["heading_error"], hdg_min, hdg_max)
    sim.input["hiz"] = np.clip(row["hiz"], hiz_min, hiz_max)

    sim.compute()
    val = sim.output["komut"]
    komut_sonuclari.append(val)

    if val <= -45:
      aksiyon_etiketleri.append("Sert Sol")
    elif val < -10:
      aksiyon_etiketleri.append("Yumusak Sol")
    elif val <= 10:
      aksiyon_etiketleri.append("Duz Git (Rotada)")
    elif val < 45:
      aksiyon_etiketleri.append("Yumusak Sag")
    else:
      aksiyon_etiketleri.append("Sert Sag")

  df["fuzzy_komut"] = komut_sonuclari
  df["karar_etiketi"] = aksiyon_etiketleri

  sonuc_yolu = "db/fuzzy_results.csv"
  df.to_csv(sonuc_yolu, index=False)

  log_yaz(f"[4] SİMÜLASYON ÇIKTI ÖZETİ ({sonuc_yolu})", log_file)
  log_yaz(df["fuzzy_komut"].describe().to_string() + "\n", log_file)

  log_yaz(
      f"[5] OTONOM KARAR DAĞILIMI (TOPLAM {satir_sayisi} ADIM)",
      log_file,
  )
  dagilim = df["karar_etiketi"].value_counts()
  for etiket, adet in dagilim.items():
    yuzde = (adet / satir_sayisi) * 100
    log_yaz(f"- {etiket:<18}: {adet:3d} adım (%{yuzde:.1f})", log_file)

  log_yaz(
      "\n==========================================================", log_file
  )