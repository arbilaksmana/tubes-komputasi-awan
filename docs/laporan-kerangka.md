# Kerangka Laporan Tugas Besar Komputasi Awan

Format wajib 7 bagian (ketentuan A.3). Isi tiap bagian di bawah, tambahkan screenshot
bernomor (Gambar 1, 2, ...) dengan caption, lalu export ke PDF.
Referensi teknis: `deploy/AWS-DEPLOY.md`.

---

## 1. Halaman Utama
- Judul: "Implementasi Web Server Multi-Instance dengan Load Balancer dan Database Server
  Terintegrasi pada Amazon EC2 — Studi Kasus: Sistem Peminjaman Alat Laboratorium (LabKu)"
- Nama mata kuliah, kode (BBK3CAB3), dosen pengampu, logo kampus.
- Tabel anggota: NIM, nama, **kontribusi spesifik** (wajib per ketentuan A.3.a).

## 2. Daftar Isi
- Generate otomatis (Word: References → Table of Contents; atau pandoc `--toc`).

## 3. Pendahuluan dan Persiapan
- Latar belakang: single point of failure pada web server tunggal; load balancing
  mendistribusikan traffic ke ≥2 instance (ketentuan A.2).
- Tujuan: (1) web CRUD terhubung DB server terpisah, (2) LB round-robin terbukti via
  badge instance, (3) failover saat satu instance mati.
- Persiapan: akun AWS (Academy/free tier), region, key pair, spesifikasi 4 instance
  (tabel dari AWS-DEPLOY.md), software: Ubuntu 24.04, Apache2, PHP 8.3, MySQL 8, Nginx.
- Alasan pemilihan: DB integrated (satu MySQL untuk kedua web — diizinkan ketentuan B.4),
  session disimpan di DB agar login konsisten lintas instance tanpa sticky session.

## 4. Alur Rencana Proses dan Pengujian
- Diagram arsitektur (gambar ulang diagram ASCII dari AWS-DEPLOY.md jadi diagram rapi).
- Alur proses: provision instance → SG → install DB → deploy 2 web → pasang LB → uji.
- Tabel rencana pengujian T1–T8 (salin dari AWS-DEPLOY.md bagian 8).

## 5. Konfigurasi dari Awal hingga Selesai
Sub-bab berurutan, tiap langkah = perintah + screenshot hasil:
1. Pembuatan VPC/Security Group (sg-lb, sg-web, sg-db; tabel aturan inbound).
2. Launch 4 instance EC2 (screenshot console dengan private IP).
3. Instalasi & konfigurasi MySQL di db-instance (`setup-db.sh`: bind-address private IP,
   user `labapp` dibatasi per-IP web, skema 5 tabel).
4. Deploy Apache+PHP di web-1 & web-2 (`setup-web.sh`: SetEnv DB_HOST/INSTANCE_ID,
   jelaskan mengapa INSTANCE_ID berbeda).
5. Konfigurasi Nginx LB (`setup-lb.sh`: upstream round-robin, `proxy_next_upstream`
   untuk failover, `max_fails`/`fail_timeout`).
6. Penjelasan kode kunci: session handler MySQL (`bootstrap.php`), badge instance
   (`layout.php`), prepared statements PDO (keamanan SQL injection).

## 6. Hasil dan Analisis dari Pengujian
- Tabel hasil T1–T8: langkah, screenshot, hasil aktual, **analisis** (bukan sekadar
  "berhasil" — jelaskan MENGAPA: round-robin karena algoritma default Nginx upstream;
  failover karena proxy_next_upstream + fail_timeout; login bertahan karena session
  tersimpan terpusat di DB, dst).
- Analisis kegagalan yang ditemui selama pengerjaan + solusinya (nilai tambah).
- Opsional nilai tambah: uji beban sederhana `ab -n 200 -c 10 http://<LB>/health.php`
  dan bandingkan distribusi request di access log kedua web
  (`grep -c health.php /var/log/apache2/labku_access.log`).

## 7. Kesimpulan
- Ketiga komponen wajib (web on instance, DB on instance, LB ≥2 jalur) terimplementasi
  dan terbukti lewat pengujian T1–T8.
- Keterbatasan: LB masih single point of failure (satu instance Nginx); solusi produksi:
  AWS ALB / Elastic Load Balancing, autoscaling, RDS — sebut sebagai pengembangan lanjutan.
- Pembagian kontribusi aktual tiap anggota.

---

## Checklist sebelum submit (deadline 28 Des 2026 23:59, LMS, perwakilan saja)
- [ ] Data anggota di `sql/seed.sql` diganti nama/NIM asli (juga tabel di laporan).
- [ ] Password admin default diganti.
- [ ] Semua screenshot T1–T8 masuk laporan, bernomor + caption.
- [ ] Format 7 bagian lengkap, daftar isi otomatis.
- [ ] Latihan demo: buka situs via LB, tunjukkan badge berganti, matikan web-1 live,
      situs tetap hidup, hidupkan lagi.
- [ ] Siap tanya jawab individu: SG-ke-SG, round-robin vs ip_hash, kenapa session di DB,
      integrated vs replicated DB, apa yang terjadi jika DB mati (jawaban jujur: situs
      down — DB masih SPOF, sama seperti LB).
