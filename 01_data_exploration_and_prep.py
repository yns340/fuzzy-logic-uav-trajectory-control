from datetime import datetime
import os
import numpy as np
import pandas as pd

os.makedirs("logs", exist_ok=True)
log_dosya_yolu = "logs/01_data_prep_log.txt"


def log_yaz(mesaj, dosya):
  print(mesaj)
  dosya.write(mesaj + "\n")


with open(log_dosya_yolu, "w", encoding="utf-8") as log_file:
  log_yaz("==========================================================", log_file)
  log_yaz("ADIM 1: VERİ SETİ ANALİZİ VE ÖN İŞLEME RAPORU", log_file)
  log_yaz(
      f"Tarih/Saat: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", log_file
  )
  log_yaz(
      "==========================================================\n", log_file
  )

  # 1. HAM VERİYİ OKUMA
  ham_veri_yolu = "db/fin.csv"
  df_raw = pd.read_csv(ham_veri_yolu)

  ham_satir_sayisi = df_raw.shape[0]
  ham_sutun_sayisi = df_raw.shape[1]

  log_yaz(f"[1] HAM VERİ SETİ ÖZETİ ({ham_veri_yolu})", log_file)
  log_yaz(f"- Toplam Satır Sayısı: {ham_satir_sayisi}", log_file)
  log_yaz(f"- Toplam Sütun Sayısı: {ham_sutun_sayisi}", log_file)
  log_yaz(f"- Mevcut Sütunlar: {list(df_raw.columns)}\n", log_file)

  # 2. UÇUŞ FAZI FİLTRELEME (GİDİŞ ROTASI İZOLASYONU)
  lat1, lon1 = df_raw.iloc[0]["Latitude"], df_raw.iloc[0]["Longitude"]
  R = 6371000.0  # Dünya yarıçapı (metre)
  lat0_rad = np.radians(lat1)

  x_all = R * np.radians(df_raw["Longitude"] - lon1) * np.cos(lat0_rad)
  y_all = R * np.radians(df_raw["Latitude"] - lat1)
  max_idx = int(np.hypot(x_all, y_all).idxmax())

  df_rota = df_raw.iloc[: max_idx + 1].copy()
  secilen_satir_sayisi = len(df_rota)
  cikarilan_satir_sayisi = ham_satir_sayisi - secilen_satir_sayisi

  log_yaz("[2] UÇUŞ FAZI İZOLASYONU (SANAL ROTA TANIMI)", log_file)
  log_yaz(
      f"- Başlangıç (WP1 - Index 0): Lat={lat1:.6f}, Lon={lon1:.6f}", log_file
  )
  log_yaz(
      f"- Hedef (WP2 - Index {max_idx}):"
      f" Lat={df_rota.iloc[-1]['Latitude']:.6f},"
      f" Lon={df_rota.iloc[-1]['Longitude']:.6f}",
      log_file,
  )
  log_yaz(
      f"- Filtreleme Sonucu: {secilen_satir_sayisi} satır korundu (Dönüş fazı"
      f" olan {cikarilan_satir_sayisi} satır çıkarıldı)\n",
      log_file,
  )

  # 3. KİNEMATİK ÖZNİTELİK MÜHENDİSLİĞİ (XTE VE HEADING ERROR)
  df_rota["x"] = R * np.radians(df_rota["Longitude"] - lon1) * np.cos(lat0_rad)
  df_rota["y"] = R * np.radians(df_rota["Latitude"] - lat1)

  x_end = df_rota.iloc[-1]["x"]
  y_end = df_rota.iloc[-1]["y"]
  rota_uzunlugu = np.hypot(x_end, y_end)

  # İşaretli XTE: (-) Sol sapma, (+) Sağ sapma
  df_rota["xte"] = (df_rota["x"] * y_end - df_rota["y"] * x_end) / rota_uzunlugu

  # Sanal Rota Pusula Açısı (Bearing) ve Yönelim Hatası (Heading Error)
  rota_acisi = np.degrees(np.arctan2(x_end, y_end)) % 360
  df_rota["heading"] = df_rota["Yaw(360)"]
  raw_diff = df_rota["heading"] - rota_acisi
  df_rota["heading_error"] = (raw_diff + 180) % 360 - 180

  log_yaz("[3] KİNEMATİK ÖZNİTELİK MÜHENDİSLİĞİ", log_file)
  log_yaz(
      f"- Sanal İdeal Rota Uzunluğu: {rota_uzunlugu:.2f} metre | Rota Açısı"
      f" (Bearing): {rota_acisi:.2f}°",
      log_file,
  )
  log_yaz(
      "- 'xte' türetildi: (-) Rotanın SOLUNDA, (+) Rotanın SAĞINDA (metre)",
      log_file,
  )
  log_yaz(
      "- 'heading_error' türetildi: İHA yönelimi (heading) ile rota açısı"
      " farkı (-) Sol, (+) Sağ (derece)",
      log_file,
  )
  log_yaz(
      "- Kapsam Dışı Eksenler: 2D yatay düzlem çalışıldığı için Pitch ve Roll"
      " dahil edilmemiştir.\n",
      log_file,
  )

  # 4. BOYUT İNDİRGEME VE ÇIKTI KAYDI
  secilen_sutunlar = [
      "Time(seconds)",
      "x",
      "y",
      "xte",
      "heading",
      "heading_error",
      "HSpeed(m/s)",
  ]
  df_clean = df_rota[secilen_sutunlar].copy()
  df_clean = df_clean.rename(
      columns={"Time(seconds)": "zaman", "HSpeed(m/s)": "hiz"}
  )
  df_clean["zaman"] = df_clean["zaman"] - df_clean["zaman"].iloc[0]

  cikti_yolu = "db/processed_flight.csv"
  df_clean.to_csv(cikti_yolu, index=False)

  yeni_sutun_sayisi = df_clean.shape[1]
  ucus_suresi = df_clean["zaman"].max()

  log_yaz(f"[4] VERİ İNDİRGEME VE SONUÇ DOSYASI ({cikti_yolu})", log_file)
  log_yaz(
      f"- Sütun İndirgeme: {ham_sutun_sayisi} sütundan {yeni_sutun_sayisi}"
      f" sütuna indirgendi.",
      log_file,
  )
  log_yaz(f"- Aktif Sütunlar: {list(df_clean.columns)}", log_file)
  log_yaz(f"- Toplam Uçuş Süresi: {ucus_suresi:.2f} saniye\n", log_file)

  log_yaz(
      "[5] İŞLENMİŞ VERİ İSTATİSTİKLERİ (BULANIK KÜME SINIRLARI İÇİN REFERANS)",
      log_file,
  )
  log_yaz(
      df_clean[["xte", "heading_error", "hiz"]].describe().to_string(), log_file
  )
  log_yaz(
      "\n==========================================================", log_file
  )