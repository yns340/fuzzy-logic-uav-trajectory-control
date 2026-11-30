from datetime import datetime
import os
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import skfuzzy as fuzz
from skfuzzy import control as ctrl

os.makedirs("plots", exist_ok=True)
os.makedirs("logs", exist_ok=True)
log_dosya_yolu = "logs/03_visualization_log.txt"


def log_yaz(mesaj, dosya):
  print(mesaj)
  dosya.write(mesaj + "\n")


with open(log_dosya_yolu, "w", encoding="utf-8") as log_file:
  log_yaz("==========================================================", log_file)
  log_yaz("ADIM 3: GÖRSELLEŞTİRME VE SUNUM ÇIKTILARI RAPORU", log_file)
  log_yaz(
      f"Tarih/Saat: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", log_file
  )
  log_yaz(
      "==========================================================\n", log_file
  )

  # 1. SİMÜLASYON SONUÇLARINI OKUMA
  sonuc_yolu = "db/fuzzy_results.csv"
  df = pd.read_csv(sonuc_yolu)
  log_yaz(f"[1] SİMÜLASYON VERİSİ YÜKLENDİ ({sonuc_yolu})", log_file)
  log_yaz(f"- Görselleştirilecek Toplam Adım: {len(df)}\n", log_file)

  # 2. ÜYELİK FONKSİYONU GRAFİKLERİNİN ÇİZİLMESİ (SUNUM TEORİ SLAYTLARI İÇİN)
  xte_min, xte_max = -4.5, 4.5
  hdg_min, hdg_max = -60.0, 60.0
  hiz_min, hiz_max = 0.0, 3.2
  komut_min, komut_max = -100, 100

  xte_u = np.arange(xte_min, xte_max + 0.1, 0.05)
  hdg_u = np.arange(hdg_min, hdg_max + 0.5, 0.5)
  hiz_u = np.arange(hiz_min, hiz_max + 0.1, 0.05)
  komut_u = np.arange(komut_min, komut_max + 1, 1)

  fig_mf, axes = plt.subplots(2, 2, figsize=(14, 10))
  fig_mf.suptitle(
      "Bulanık Mantık Karar Motoru Üyelik Fonksiyonları (Membership Functions)",
      fontsize=14,
      fontweight="bold",
  )

  # Panel 1: XTE
  ax = axes[0, 0]
  ax.plot(xte_u, fuzz.trapmf(xte_u, [xte_min, xte_min, -1.8, -0.9]), label="Sol Yüksek")
  ax.plot(xte_u, fuzz.trimf(xte_u, [-1.4, -0.65, -0.1]), label="Sol Düşük")
  ax.plot(xte_u, fuzz.trimf(xte_u, [-0.35, 0.0, 0.35]), label="Rotada", linewidth=2)
  ax.plot(xte_u, fuzz.trimf(xte_u, [0.1, 0.65, 1.4]), label="Sağ Düşük")
  ax.plot(xte_u, fuzz.trapmf(xte_u, [0.9, 1.8, xte_max, xte_max]), label="Sağ Yüksek")
  ax.set_title("Girdi 1: Çapraz İz Hatası - XTE (Metre)")
  ax.set_ylabel("Üyelik Derecesi (μ)")
  ax.legend(loc="upper right", fontsize=8)
  ax.grid(True, alpha=0.3)

  # Panel 2: Heading Error
  ax = axes[0, 1]
  ax.plot(hdg_u, fuzz.trapmf(hdg_u, [hdg_min, hdg_min, -35.0, -10.0]), label="Burun Solda")
  ax.plot(hdg_u, fuzz.trimf(hdg_u, [-15.0, 0.0, 15.0]), label="Burun Hizalı", linewidth=2)
  ax.plot(hdg_u, fuzz.trapmf(hdg_u, [10.0, 35.0, hdg_max, hdg_max]), label="Burun Sağda")
  ax.set_title("Girdi 2: Yönelim Hatası - Heading Error (Derece)")
  ax.legend(loc="upper right", fontsize=8)
  ax.grid(True, alpha=0.3)

  # Panel 3: Hız
  ax = axes[1, 0]
  ax.plot(hiz_u, fuzz.trapmf(hiz_u, [hiz_min, hiz_min, 0.3, 0.8]), label="Yavaş")
  ax.plot(hiz_u, fuzz.trimf(hiz_u, [0.5, 1.2, 1.9]), label="Normal")
  ax.plot(hiz_u, fuzz.trapmf(hiz_u, [1.5, 2.2, hiz_max, hiz_max]), label="Hızlı")
  ax.set_title("Girdi 3: İHA Yatay Hızı (m/s)")
  ax.set_xlabel("Değer")
  ax.set_ylabel("Üyelik Derecesi (μ)")
  ax.legend(loc="upper right", fontsize=8)
  ax.grid(True, alpha=0.3)

  # Panel 4: Çıktı Komutu
  ax = axes[1, 1]
  ax.plot(komut_u, fuzz.trapmf(komut_u, [komut_min, komut_min, -75, -45]), label="Sert Sol")
  ax.plot(komut_u, fuzz.trimf(komut_u, [-60, -30, -5]), label="Yumuşak Sol")
  ax.plot(komut_u, fuzz.trimf(komut_u, [-15, 0, 15]), label="Düz Git", linewidth=2)
  ax.plot(komut_u, fuzz.trimf(komut_u, [5, 30, 60]), label="Yumuşak Sağ")
  ax.plot(komut_u, fuzz.trapmf(komut_u, [45, 75, komut_max, komut_max]), label="Sert Sağ")
  ax.set_title("Çıktı: Otonom Dümen Komutu (% Şiddet)")
  ax.set_xlabel("Komut Değeri [-100 Sol, +100 Sağ]")
  ax.legend(loc="upper right", fontsize=8)
  ax.grid(True, alpha=0.3)

  plt.tight_layout()
  mf_path = "plots/01_membership_functions.png"
  plt.savefig(mf_path, dpi=300)
  plt.close(fig_mf)
  log_yaz(f"[2] ÜYELİK FONKSİYONLARI GRAFİĞİ KAYDEDİLDİ -> {mf_path}", log_file)

  # 3. 2D UÇUŞ ROTASI VE ZAMAN SERİSİ ANALİZİ (SUNUM DEMO SLAYTI İÇİN)
  fig_demo = plt.figure(figsize=(14, 10))
  gs = fig_demo.add_gridspec(3, 2)

  # Sol Büyük Panel: 2D Kuşbakışı Uçuş Haritası (Renk skalası: Fuzzy Komut Şiddeti)
  ax_map = fig_demo.add_subplot(gs[:, 0])
  x_end, y_end = df["x"].iloc[-1], df["y"].iloc[-1]

  ax_map.plot(
      [0, x_end],
      [0, y_end],
      "k--",
      linewidth=2,
      label="Sanal İdeal Rota (WP1 -> WP2)",
  )
  sc = ax_map.scatter(
      df["x"],
      df["y"],
      c=df["fuzzy_komut"],
      cmap="coolwarm",
      vmin=-100,
      vmax=100,
      s=25,
      label="İHA Konumu (Renk: Fuzzy Tepkisi)",
  )
  cbar = plt.colorbar(sc, ax=ax_map)
  cbar.set_label("Otonom Komut (-100 Sert Sol | +100 Sert Sağ)")

  ax_map.scatter([0], [0], color="green", s=120, marker="^", zorder=5, label="Kalkış (WP1)")
  ax_map.scatter([x_end], [y_end], color="red", s=120, marker="s", zorder=5, label="Hedef (WP2)")
  ax_map.set_title("2D Yerel Düzlemde İHA Yörüngesi ve Otonom Tepki Haritası")
  ax_map.set_xlabel("Doğu-Batı Ekseni (Metre)")
  ax_map.set_ylabel("Kuzey-Güney Ekseni (Metre)")
  ax_map.legend(loc="best", fontsize=8)
  ax_map.grid(True, alpha=0.3)

  # Sağ Üst: Zamana Bağlı XTE (Sapma)
  ax_xte = fig_demo.add_subplot(gs[0, 1])
  ax_xte.plot(df["zaman"], df["xte"], color="tab:orange", linewidth=1.5)
  ax_xte.axhline(0, color="black", linestyle="--", linewidth=1)
  ax_xte.fill_between(df["zaman"], -0.35, 0.35, color="green", alpha=0.15, label="İdeal Tolerans Bandı (±0.35m)")
  ax_xte.set_title("1. Girdi: Çapraz İz Hatası (XTE) Değişimi")
  ax_xte.set_ylabel("Sapma (m)")
  ax_xte.legend(loc="upper left", fontsize=8)
  ax_xte.grid(True, alpha=0.3)

  # Sağ Orta: Zamana Bağlı Hız ve Heading Error
  ax_kin = fig_demo.add_subplot(gs[1, 1])
  ax_kin.plot(df["zaman"], df["hiz"], color="tab:blue", label="Yatay Hız (m/s)")
  ax_kin.set_ylabel("Hız (m/s)", color="tab:blue")
  ax_kin.tick_params(axis="y", labelcolor="tab:blue")
  ax_kin.grid(True, alpha=0.3)

  ax_hdg = ax_kin.twinx()
  ax_hdg.plot(df["zaman"], df["heading_error"], color="tab:red", linestyle=":", label="Heading Error (°)")
  ax_hdg.set_ylabel("Yönelim Hatası (°)", color="tab:red")
  ax_hdg.tick_params(axis="y", labelcolor="tab:red")
  ax_kin.set_title("2. & 3. Girdiler: Hız ve Yönelim Hatası (Yaw Sapması)")

  # Sağ Alt: Bulanık Mantık Çıktısı (Dümen Komutu)
  ax_cmd = fig_demo.add_subplot(gs[2, 1])
  ax_cmd.plot(df["zaman"], df["fuzzy_komut"], color="purple", linewidth=1.5)
  ax_cmd.axhline(0, color="black", linestyle="--", linewidth=1)
  ax_cmd.set_title("Çıktı: Bulanık Karar Motoru Otonom Dümen Komutu")
  ax_cmd.set_xlabel("Uçuş Süresi (Saniye)")
  ax_cmd.set_ylabel("Komut (%)")
  ax_cmd.set_ylim(-105, 105)
  ax_cmd.grid(True, alpha=0.3)

  plt.tight_layout()
  demo_path = "plots/02_flight_simulation_demo.png"
  plt.savefig(demo_path, dpi=300)
  plt.close(fig_demo)
  log_yaz(f"[3] SİMÜLASYON VE HARİTA GRAFİĞİ KAYDEDİLDİ -> {demo_path}", log_file)

  # 4. KARAR DAĞILIMI BAR GRAFİĞİ
  fig_bar, ax_bar = plt.subplots(figsize=(8, 5))
  dagilim = df["karar_etiketi"].value_counts()
  renkler = ["#3b82f6", "#1d4ed8", "#10b981", "#f59e0b", "#ef4444"]
  bars = ax_bar.bar(dagilim.index, dagilim.values, color=renkler[: len(dagilim)])

  for bar in bars:
    yval = bar.get_height()
    yuzde = (yval / len(df)) * 100
    ax_bar.text(
        bar.get_x() + bar.get_width() / 2,
        yval + 5,
        f"{int(yval)}\n(%{yuzde:.1f})",
        ha="center",
        va="bottom",
        fontsize=9,
        fontweight="bold",
    )

  ax_bar.set_title("Otonom Karar Motoru Tepki Dağılımı (659 Zaman Adımı)")
  ax_bar.set_ylabel("Adım Sayısı")
  ax_bar.set_ylim(0, max(dagilim.values) * 1.18)
  ax_bar.grid(axis="y", alpha=0.3)

  plt.tight_layout()
  bar_path = "plots/03_decision_distribution.png"
  plt.savefig(bar_path, dpi=300)
  plt.close(fig_bar)
  log_yaz(f"[4] KARAR DAĞILIMI GRAFİĞİ KAYDEDİLDİ -> {bar_path}", log_file)

  log_yaz(
      "\n==========================================================", log_file
  )