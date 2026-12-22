# LabKu — Sistem Peminjaman Alat Laboratorium

Tugas Besar BBK3CAB3 Komputasi Awan. Website CRUD (PHP + MySQL) di atas arsitektur
cloud wajib: **Webserver on Instance ×2 + Database Server on Instance + Load Balancer**.

```
Internet ──► [LB Nginx :80] ──► [Web-1 Apache/PHP badge "1"] ──► [MySQL]
                            └─► [Web-2 Apache/PHP badge "2"] ──┘
```

- Session login disimpan di MySQL → login tetap valid saat LB pindah instance.
- Badge `INSTANCE 1/2` di header setiap halaman = bukti visual LB round-robin.
- DB integrated: satu MySQL dipakai kedua web (diizinkan ketentuan B.4).

## Struktur

| Path | Isi |
|---|---|
| `app/` | Kode website PHP (deploy apa adanya ke kedua web instance) |
| `sql/` | `schema.sql` (5 tabel) + `seed.sql` (akun admin, anggota, alat contoh) |
| `deploy/` | Skrip setup EC2 per-peran + `AWS-DEPLOY.md` (langkah lengkap + skenario uji) |
| `docker-compose.yml` | Rehearsal arsitektur identik di laptop (LB + 2 web + DB) |
| `tests/smoke.sh` | Uji end-to-end: round-robin, login, CRUD, session lintas instance, failover |
| `docs/laporan-kerangka.md` | Kerangka laporan PDF sesuai 7 bagian wajib |
| `docs/Laporan_Tugas_Besar_LabKu.docx` | Template laporan Word (native .docx), format akademik, sudah terisi draf dari proyek |
| `docs/generate_laporan_docx.py` | Generator laporan DOCX: memakai file template sebagai basis (styles, numbering, cover+logo, caption STYLEREF+SEQ, TOC); jalankan `python docs/generate_laporan_docx.py` setelah mengubah isi |

## Rehearsal lokal (tanpa AWS)

```bash
docker compose up -d --build
# buka http://localhost:8080 — login: admin / admin123, atau daftar akun baru di /register.php
bash tests/smoke.sh          # uji otomatis termasuk failover
docker compose down          # selesai (tambah -v untuk hapus data DB)
```

## Deploy ke AWS

Ikuti `deploy/AWS-DEPLOY.md` berurutan: Security Group → 4 instance → DB → web-1/web-2 → LB → pengujian T1–T8.

## Sebelum demo/submit

1. Ganti data anggota di `sql/seed.sql` dengan nama & NIM asli kelompok.
2. Ganti password admin (`php -r "echo password_hash('password-baru', PASSWORD_DEFAULT);"`, update tabel `users`). User lain bisa mendaftar sendiri lewat `/register.php`.
3. Samakan `APP_PASS` antara `setup-db.sh` dan `setup-web.sh`.
4. Screenshot semua pengujian untuk laporan (`docs/laporan-kerangka.md`).
