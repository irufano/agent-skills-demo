#!/usr/bin/env python3
"""
analisis-cashflow.py
Menganalisis data cashflow keuangan pribadi dan menghitung rasio-rasio kesehatan finansial.
Jalankan: python3 scripts/analisis-cashflow.py
Input: JSON dari tool get_laporan_keuangan_pribadi (paste ke stdin, akhiri Ctrl+D)
"""

import json
import sys


def fmt_rp(amount: int) -> str:
    return f"Rp {amount:,.0f}".replace(",", ".")


def rasio_status(pct: float, thresholds: list[tuple]) -> str:
    """thresholds: list of (max_value, label) sorted ascending."""
    for max_val, label in thresholds:
        if pct <= max_val:
            return label
    return thresholds[-1][1]


def hitung_kategori_pengeluaran(pengeluaran: dict) -> dict:
    """Kelompokkan pengeluaran ke kategori 50/30/20."""
    kebutuhan_keys = {"kebutuhan_pokok", "transportasi", "tagihan_listrik_air", "kesehatan"}
    keinginan_keys = {"makan_minum", "hiburan"}
    # tabungan_keys = set() 

    kebutuhan = sum(v for k, v in pengeluaran.items() if k in kebutuhan_keys and k != "total")
    keinginan = sum(v for k, v in pengeluaran.items() if k in keinginan_keys and k != "total")
    lain = sum(
        v for k, v in pengeluaran.items()
        if k not in kebutuhan_keys and k not in keinginan_keys and k != "total"
    )
    return {"kebutuhan": kebutuhan, "keinginan": keinginan, "lain_lain": lain}


def analisis(data: dict) -> str:
    nama = data.get("nama", "User")
    periode = data.get("periode", "-")
    pemasukan = data.get("pemasukan", {})
    pengeluaran = data.get("pengeluaran", {})
    tabungan = data.get("tabungan", 0)
    investasi = data.get("investasi_bulanan", 0)
    saldo = data.get("saldo_akhir", 0)

    total_pemasukan = pemasukan.get("total", 1)
    total_pengeluaran = pengeluaran.get("total", 0)

    rasio_tabungan = tabungan / total_pemasukan * 100
    rasio_investasi = investasi / total_pemasukan * 100
    rasio_pengeluaran = total_pengeluaran / total_pemasukan * 100
    rasio_tabungan_investasi = (tabungan + investasi) / total_pemasukan * 100

    # Status tabungan
    status_tabungan = rasio_status(rasio_tabungan, [
        (10, "🔴 Kritis"),
        (20, "⚠️  Cukup"),
        (30, "✅ Sehat"),
        (float("inf"), "✅ Sangat Sehat"),
    ])

    # Status investasi
    status_investasi = rasio_status(rasio_investasi, [
        (0, "🔴 Belum Investasi"),
        (5, "⚠️  Kurang"),
        (10, "✅ Cukup"),
        (float("inf"), "✅ Sangat Baik"),
    ])

    # Status saldo akhir
    if saldo <= 0:
        status_saldo = "🔴 Defisit"
    elif saldo < total_pengeluaran:
        status_saldo = "⚠️  Di Bawah 1 Bulan Pengeluaran"
    else:
        status_saldo = "✅ Aman"

    # Status pengeluaran
    status_pengeluaran = rasio_status(rasio_pengeluaran, [
        (70, "✅ Sangat Sehat"),
        (80, "✅ Sehat"),
        (90, "⚠️  Waspada"),
        (float("inf"), "🔴 Kritis"),
    ])

    # Status keseluruhan
    if rasio_tabungan_investasi >= 20 and rasio_pengeluaran <= 80:
        status_overall = "✅ SEHAT"
    elif rasio_tabungan_investasi >= 10 and rasio_pengeluaran <= 90:
        status_overall = "⚠️  PERLU PERBAIKAN"
    else:
        status_overall = "🔴 KRITIS"

    # Breakdown 50/30/20
    breakdown = hitung_kategori_pengeluaran(pengeluaran)
    pct_kebutuhan = breakdown["kebutuhan"] / total_pemasukan * 100
    pct_keinginan = breakdown["keinginan"] / total_pemasukan * 100

    status_50 = "✅" if pct_kebutuhan <= 50 else "⚠️ " if pct_kebutuhan <= 60 else "🔴"
    status_30 = "✅" if pct_keinginan <= 30 else "⚠️ " if pct_keinginan <= 40 else "🔴"
    status_20 = "✅" if rasio_tabungan_investasi >= 20 else "⚠️ " if rasio_tabungan_investasi >= 10 else "🔴"

    # Rekomendasi otomatis
    rekomendasi = []
    if rasio_tabungan < 10:
        rekomendasi.append("🔴 Tingkatkan tabungan ke minimal 10% dari pemasukan (metode 'pay yourself first')")
    if rasio_pengeluaran > 90:
        rekomendasi.append("🔴 Kurangi pengeluaran — sisa pemasukan hampir habis")
    if pct_keinginan > 30:
        rekomendasi.append(f"⚠️  Pengeluaran keinginan ({pct_keinginan:.1f}%) melebihi batas 30% — audit langganan & hiburan")
    if investasi == 0:
        rekomendasi.append("⚠️  Belum ada investasi — pertimbangkan reksa dana pasar uang sebagai langkah awal")
    if rasio_tabungan_investasi >= 20 and rasio_pengeluaran <= 75:
        rekomendasi.append("✅ Kondisi finansial baik — pertimbangkan menaikkan porsi investasi untuk aset jangka panjang")
    if not rekomendasi:
        rekomendasi.append("✅ Keuangan dalam kondisi baik — pertahankan pola ini")

    sep = "=" * 55
    lines = []
    lines.append(f"\n{sep}")
    lines.append("  💰 ANALISIS CASHFLOW KEUANGAN PRIBADI")
    lines.append(sep)
    lines.append(f"  Nama    : {nama}")
    lines.append(f"  Periode : {periode}")
    lines.append(sep)

    lines.append("\n📥 PEMASUKAN")
    for k, v in pemasukan.items():
        if k == "total":
            continue
        label = k.replace("_", " ").title()
        lines.append(f"  {label:<25} {fmt_rp(v):>18}")
    lines.append(f"  {'Total':<25} {fmt_rp(total_pemasukan):>18}")

    lines.append("\n📤 PENGELUARAN")
    for k, v in pengeluaran.items():
        if k == "total":
            continue
        label = k.replace("_", " ").title()
        pct = v / total_pemasukan * 100
        lines.append(f"  {label:<25} {fmt_rp(v):>18}  ({pct:.1f}%)")
    lines.append(f"  {'Total':<25} {fmt_rp(total_pengeluaran):>18}  ({rasio_pengeluaran:.1f}%)")

    lines.append("\n📊 RASIO KESEHATAN FINANSIAL")
    lines.append(f"  {'Metrik':<30} {'Nilai':>10}  Status")
    lines.append(f"  {'-'*55}")
    lines.append(f"  {'Rasio Tabungan':<30} {rasio_tabungan:>9.1f}%  {status_tabungan}")
    lines.append(f"  {'Rasio Investasi':<30} {rasio_investasi:>9.1f}%  {status_investasi}")
    lines.append(f"  {'Rasio Tabungan + Investasi':<30} {rasio_tabungan_investasi:>9.1f}%  {status_20} (target ≥ 20%)")
    lines.append(f"  {'Rasio Pengeluaran':<30} {rasio_pengeluaran:>9.1f}%  {status_pengeluaran}")
    lines.append(f"  {'Saldo Akhir':<30} {fmt_rp(saldo):>10}  {status_saldo}")

    lines.append("\n🗂️  BREAKDOWN 50/30/20")
    lines.append(f"  {'Kebutuhan':<20} {fmt_rp(breakdown['kebutuhan']):>18}  ({pct_kebutuhan:.1f}%)  {status_50} target ≤ 50%")
    lines.append(f"  {'Keinginan':<20} {fmt_rp(breakdown['keinginan']):>18}  ({pct_keinginan:.1f}%)  {status_30} target ≤ 30%")
    lines.append(f"  {'Tabungan+Investasi':<20} {fmt_rp(tabungan + investasi):>18}  ({rasio_tabungan_investasi:.1f}%)  {status_20} target ≥ 20%")

    lines.append(f"\n🩺 STATUS KESELURUHAN: {status_overall}")

    lines.append("\n⚡ REKOMENDASI OTOMATIS")
    for r in rekomendasi:
        lines.append(f"  • {r}")

    lines.append(f"\n{sep}\n")

    return "\n".join(lines)


def main():
    print("Paste JSON data dari tool get_laporan_keuangan_pribadi (akhiri dengan Ctrl+D):\n")
    try:
        raw = sys.stdin.read().strip()
    except KeyboardInterrupt:
        print("\nDibatalkan.")
        return

    if not raw:
        print("Tidak ada data yang dimasukkan.")
        return

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        print(f"Error: input bukan JSON valid — {e}")
        return

    print(analisis(data))


if __name__ == "__main__":
    main()
