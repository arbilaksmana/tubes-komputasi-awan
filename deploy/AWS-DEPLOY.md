# Deployment AWS EC2 — LabKu (4 Instance)

Target arsitektur (semua instance dalam **1 VPC yang sama**, region mis. `ap-southeast-1`):

```
Internet ──► [lb-instance :80 publik]
                 │ (private IP VPC)
                 ├──► [web-1 :80]  INSTANCE_ID=1 ──┐
                 └──► [web-2 :80]  INSTANCE_ID=2 ──┴──► [db-instance :3306]
```

| Instance | Tipe | AMI | Peran |
|---|---|---|---|
| `labku-lb` | t3.micro | Ubuntu 24.04 LTS | Nginx reverse proxy / load balancer |
| `labku-web-1` | t3.micro | Ubuntu 24.04 LTS | Apache + PHP, `INSTANCE_ID=1` |
| `labku-web-2` | t3.micro | Ubuntu 24.04 LTS | Apache + PHP, `INSTANCE_ID=2` |
| `labku-db` | t3.micro | Ubuntu 24.04 LTS | MySQL 8 (integrated database) |

> AWS Academy Learner Lab: pakai tipe yang diizinkan (biasanya t2.micro/t3.micro),
> region `us-east-1`/`us-west-2`, dan instance otomatis mati saat sesi lab berakhir —
> **start ulang dan cek IP** setiap kali sesi baru (private IP biasanya tetap, public IP berubah).

## 1. Security Group (buat 3 SG)

**`sg-lb`** — dipakai instance LB:
| Arah | Protokol/Port | Sumber/Tujuan |
|---|---|---|
| Inbound | TCP 80 | `0.0.0.0/0` (publik, untuk demo) |
| Inbound | TCP 22 | IP kamu / `0.0.0.0/0` sementara |
| Outbound | all | default |

**`sg-web`** — dipakai web-1 dan web-2:
| Arah | Protokol/Port | Sumber/Tujuan |
|---|---|---|
| Inbound | TCP 80 | **`sg-lb`** (hanya dari LB, bukan publik) |
| Inbound | TCP 22 | IP kamu / `sg-lb` jika SSH via LB |
| Outbound | all | default |

**`sg-db`** — dipakai instance DB:
| Arah | Protokol/Port | Sumber/Tujuan |
|---|---|---|
| Inbound | TCP 3306 | **`sg-web`** (hanya dari 2 web instance) |
| Inbound | TCP 22 | IP kamu |
| Outbound | all | default |

Referensi SG-ke-SG inilah yang membuktikan segmentasi jaringan saat tanya jawab.

## 2. Launch 4 instance

- Key pair sama untuk semuanya (mis. `labku-key.pem`).
- Catat **private IP** tiap instance (kolom "Private IPv4 addresses" di console).
  Contoh asumsi di bawah: web-1 `172.31.10.11`, web-2 `172.31.10.12`, db `172.31.10.20`.
- Biarkan **auto-assign public IP aktif di semua instance** — dibutuhkan untuk SSH/scp saat setup.
  Eksposur tetap dikendalikan Security Group: hanya `sg-lb` yang membuka port 80 ke `0.0.0.0/0`;
  web dan db hanya bisa diakses dari SG internal. (Alternatif tanpa public IP di web/db:
  upload lewat `scp -J ubuntu@<PUBLIC_IP_LB>` atau instance bastion.)

## 3. Upload kode

Dari laptop (folder repo ini):
```bash
scp -i labku-key.pem -r app sql deploy ubuntu@<PUBLIC_IP_DB>:/home/ubuntu/labku
scp -i labku-key.pem -r app deploy ubuntu@<PUBLIC_IP_WEB1>:/home/ubuntu/labku
scp -i labku-key.pem -r app deploy ubuntu@<PUBLIC_IP_WEB2>:/home/ubuntu/labku
scp -i labku-key.pem -r deploy ubuntu@<PUBLIC_IP_LB>:/home/ubuntu/labku
```
(Windows: bisa pakai WinSCP atau `scp` bawaan OpenSSH.)

## 4. Setup DB dulu (web butuh DB untuk session)

SSH ke db-instance:
```bash
cd ~/labku
sudo APP_PASS='ganti-password-kuat' bash deploy/setup-db.sh 172.31.10.11 172.31.10.12
```
Verifikasi: `sudo mysql -e "SHOW TABLES FROM labku;"` → 5 tabel.

## 5. Setup kedua web instance

SSH ke web-1:
```bash
cd ~/labku
sudo APP_PASS='ganti-password-kuat' bash deploy/setup-web.sh 172.31.10.20 1
```
SSH ke web-2 (sama, hanya angka terakhir `2`):
```bash
sudo APP_PASS='ganti-password-kuat' bash deploy/setup-web.sh 172.31.10.20 2
```
Skrip otomatis `curl http://localhost/health.php` → harus `{"status":"ok","instance":"1","db":"up"}`.

## 6. Setup Load Balancer

SSH ke lb-instance:
```bash
cd ~/labku
sudo bash deploy/setup-lb.sh 172.31.10.11 172.31.10.12
```

## 7. Verifikasi end-to-end

Dari laptop:
```bash
# round-robin: instance harus bergantian 1,2,1,2,...
for i in 1 2 3 4 5 6; do curl -s http://<PUBLIC_IP_LB>/health.php; echo; done
```
Browser: buka `http://<PUBLIC_IP_LB>/` → login `admin` / `admin123` → badge INSTANCE
di kanan atas berganti 1↔2 tiap refresh, login tetap valid (session di DB).

## 8. Skenario pengujian untuk laporan (screenshot tiap langkah!)

| # | Uji | Langkah | Hasil yang diharapkan |
|---|---|---|---|
| T1 | Konektivitas DB | `health.php` di kedua web | `"db":"up"` |
| T2 | Round-robin LB | 6× curl `/health.php` via LB | instance bergantian 1,2,1,2,1,2 |
| T3 | CRUD via LB | tambah/edit/hapus alat & peminjaman lewat browser | data tersimpan, terlihat dari kedua instance |
| T4 | Session lintas instance | login, refresh 10× | tidak pernah ter-logout walau badge berganti |
| T5 | Failover | `sudo systemctl stop apache2` di web-1, lalu akses situs | tetap hidup, semua request dilayani instance 2 |
| T6 | Recovery | start lagi apache2 web-1 | traffic kembali bergantian 1↔2 (setelah fail_timeout 5s) |
| T7 | Isolasi DB | dari laptop: `nc -vz <PUBLIC_IP_DB> 3306` (jika ada public IP) | koneksi ditolak (sg-db hanya menerima sg-web) |
| T8 | Isolasi web | akses `http://<PUBLIC_IP_WEB1>/` langsung dari internet | timeout (sg-web hanya menerima sg-lb) |

T5/T6 adalah inti demo "Load Balancer menjaga stabilitas traffic".

## 9. Hemat biaya

- Stop semua instance saat tidak dipakai (EC2 → Instance state → Stop).
- Setelah selesai presentasi & laporan: **terminate** semua instance + hapus SG/key.
- Rehearsal tanpa AWS: `docker compose up -d --build` di laptop (arsitektur identik).

## Troubleshooting

| Gejala | Penyebab umum | Solusi |
|---|---|---|
| `health.php` → `"db":"down"` | SG db belum allow sg-web / bind-address salah / password beda | cek `sudo ss -ltnp | grep 3306`, samakan APP_PASS |
| LB 502 Bad Gateway | apache mati / sg-web tidak allow sg-lb | `systemctl status apache2`, cek SG |
| Login hilang tiap refresh | session handler gagal tulis ke DB | cek tabel `sessions` terisi: `sudo mysql -e "SELECT COUNT(*) FROM labku.sessions;"` |
| Badge tidak pernah berganti | browser cache / hanya 1 upstream sehat | curl `/health.php` berulang; `sudo tail /var/log/nginx/error.log` |
| IP berubah setelah stop/start | public IP AWS dinamis | pakai private IP untuk konfigurasi internal; update alamat akses publik |
