# DESIGN.md — LabKu (Sistem Peminjaman Alat Laboratorium)

Arah: **industrial-utilitarian bergaya kartu inventaris / dokumen teknis lab** — bukan
dashboard SaaS generik. Situs ini alat kerja untuk mengelola barang lab, jadi desainnya
harus terasa seperti aset kampus yang terdokumentasi rapi: nomor berkas, stempel status,
tabel tegas.

Dial: **ENERGY 2 / RHYTHM 2 / MOTION 1** (hover states only, tidak ada animasi loop).

## Keputusan besar + alasan (R-31)

| Keputusan | Alasan satu baris |
|---|---|
| Palet hijau tua `#1a4d2e` + kertas `#f2f0e9` + aksen kuning lab `#eab308` | Hijau = warna lab/teknik kampus, kertas hangat = kartu inventaris; aksen kuning hanya untuk badge instance & status aktif |
| Tipografi: **Space Grotesk** (display) + **IBM Plex Sans** (body) + **IBM Plex Mono** (kode, ID, badge) | Space Grotesk memberi karakter teknis pada judul; IBM Plex dibuat untuk dokumen teknis korporat — cocok dengan "kartu inventaris"; mono untuk kode alat & NIM agar terbaca sebagai data, bukan prose |
| Motif identitas: **label berkas ber-numero + border tegas 2px + sudut 4px** | Mengulang bahasa "berkas inventaris" di header, kartu, tabel, dan form — satu motif yang membuat desain milik LabKu, bukan template |
| Shadow hanya pada elemen sticky header | Elevasi dipakai sebagai penanda satu-satunya elemen yang melayang di atas konten |
| Radius 4px seragam (bukan pill) | Bahasa "formulir & dokumen": sudut kecil tegas, bukan bubble |
| Tanpa grid/background pattern | Kertas polos hangat sudah membawa karakter; grid akan jadi dekorasi kosong |

## Token warna (2 core + 1 aksen; netral tidak dihitung)

| Token | Nilai | Peran |
|---|---|---|
| `--ink` | `#1c1a17` | teks utama di atas kertas (kontras ≥ 12:1) |
| `--paper` | `#f2f0e9` | latar halaman |
| `--surface` | `#fbfaf6` | kartu, tabel, form |
| `--brand` | `#1a4d2e` | header, tombol primer, link aktif |
| `--brand-ink` | `#e9f3ec` | teks di atas brand |
| `--accent` | `#b45309` | satu aksen fungsional: badge INSTANCE & status "diajukan" (amber gelap, kontras ≥ 4.5:1 di atas surface) |
| `--danger` | `#a32121` | tombol/kata hapus & status gagal |
| `--line` | `#d8d3c4` | garis pemisah di atas kertas |

Status memakai label teks + warna (bukan warna saja), dan semua pasangan teks diukur
terhadap permukaan yang benar-benar dirender (lihat Delivery Gate).
