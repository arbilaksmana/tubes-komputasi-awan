#!/usr/bin/env bash
# Smoke test end-to-end terhadap rehearsal Docker (LB :8080).
# Mencakup: round-robin, login, session lintas instance, CRUD alat & peminjaman, failover.
# Jalankan dari root repo: bash tests/smoke.sh
set -euo pipefail

LB="${LB:-http://localhost:8080}"
FAILOVER="${FAILOVER:-1}"   # 1 = uji stop/start web1 (butuh docker compose)
JAR=$(mktemp); OUT=$(mktemp)
trap 'rm -f "$JAR" "$OUT"' EXIT
PASS=0; FAIL=0

ok()   { PASS=$((PASS+1)); echo "  PASS: $1"; }
bad()  { FAIL=$((FAIL+1)); echo "  FAIL: $1"; }
check(){ if eval "$2"; then ok "$1"; else bad "$1"; fi; }

csrf() { curl -s -b "$JAR" -c "$JAR" "$LB$1" | grep -o 'name="_csrf" value="[^"]*"' | head -1 | sed 's/.*value="//;s/"//'; }

# POST ke $1 dengan data $2; cetak kode HTTP (atau CURLEXIT:n saat curl gagal).
postcode() {
  local code
  code=$(curl -s -b "$JAR" -c "$JAR" -o "$OUT" -w '%{http_code}' -d "$2" "$LB$1") \
    || code="CURLEXIT:$?"
  printf '%s' "$code"
}

echo "== T0: tunggu LB siap =="
for i in $(seq 1 60); do
  if curl -fsS "$LB/health.php" >/dev/null 2>&1; then break; fi
  sleep 2
done
curl -fsS "$LB/health.php" >/dev/null || { echo "LB tidak siap"; exit 1; }

echo "== T2: round-robin =="
SEQ=""
for i in 1 2 3 4 5 6; do
  SEQ="$SEQ$(curl -s "$LB/health.php" | grep -o '"instance":"[0-9]"' | grep -o '[0-9]')"
done
echo "  urutan instance: $SEQ"
check "kedua instance melayani (1 dan 2 muncul)" '[[ "$SEQ" == *1* && "$SEQ" == *2* ]]'

echo "== T4: login + session lintas instance =="
TOKEN=$(csrf /login.php)
CODE=$(postcode /login.php "_csrf=$TOKEN&username=admin&password=admin123")
check "login redirect (302) — dapat $CODE" '[ "$CODE" = "302" ]'
LOGGED=0; INST=""
for i in $(seq 1 10); do
  BODY=$(curl -s -b "$JAR" -c "$JAR" "$LB/")
  echo "$BODY" | grep -q "Dashboard" && LOGGED=$((LOGGED+1))
  INST="$INST$(echo "$BODY" | grep -o 'INSTANCE [0-9]' | head -1 | grep -o '[0-9]')"
done
check "10 request berturut tetap login" '[ "$LOGGED" -eq 10 ]'
echo "  instance selama sesi: $INST"
check "sesi melintasi kedua instance" '[[ "$INST" == *1* && "$INST" == *2* ]]'

echo "== T3a: CRUD alat =="
TOKEN=$(csrf /alat.php?action=tambah)
KODE="TST-$(date +%s)"
CODE=$(postcode '/alat.php' "_csrf=$TOKEN&id=0&kode=$KODE&nama=Alat+Uji&kategori=Uji&jumlah=2&kondisi=baik&lokasi=Lab+Uji")
check "create alat (302) — dapat $CODE" '[ "$CODE" = "302" ]'
BODY=$(curl -s -b "$JAR" -c "$JAR" "$LB/alat.php")
check "alat baru tampil di list" 'echo "$BODY" | grep -q "$KODE"'
# Ambil id dari BARIS tabel yang memuat KODE (record terakhir, karena flash
# di bagian atas halaman juga menyebut kode yang sama).
AID=$(echo "$BODY" | awk -v k="$KODE" 'BEGIN{RS="<tr>"} $0 ~ k && /action=edit&id=/ {match($0, /action=edit&id=[0-9]+/); v = substr($0, RSTART+15, RLENGTH-15)} END{print v}')
check "id alat terbaca: $AID" '[ -n "$AID" ]'
curl -s -b "$JAR" -c "$JAR" -o "$OUT" \
  -d "_csrf=$TOKEN&id=$AID&kode=$KODE&nama=Alat+Uji+Edit&kategori=Uji&jumlah=3&kondisi=rusak&lokasi=Lab+Uji" \
  "$LB/alat.php"
BODY=$(curl -s -b "$JAR" -c "$JAR" "$LB/alat.php")
check "update alat terlihat (nama+rusak)" 'echo "$BODY" | awk -v k="$KODE" "BEGIN{RS=\"<tr>\"} \$0 ~ k && /Alat Uji Edit/ && /pill-rusak/ {found=1} END{exit !found}"'
# baca dari kedua instance langsung lewat LB berulang: data konsisten (DB integrated)
for i in 1 2 3 4; do
  curl -s -b "$JAR" -c "$JAR" "$LB/alat.php" | grep -q "Alat Uji Edit" || bad "konsistensi data lintas instance"
done
ok "data konsisten di 4 request (kedua instance)"
curl -s -b "$JAR" -c "$JAR" -o "$OUT" -d "_csrf=$TOKEN&id=$AID" "$LB/alat.php?action=hapus"
BODY=$(curl -s -b "$JAR" -c "$JAR" "$LB/alat.php")
check "delete alat hilang dari list" '! echo "$BODY" | grep -q "$KODE"'

echo "== T3b: CRUD peminjaman =="
TOKEN=$(csrf /peminjaman.php?action=tambah)
AID2=$(curl -s -b "$JAR" -c "$JAR" "$LB/peminjaman.php?action=tambah" | grep -o 'option value="[0-9][0-9]*"' | head -1 | grep -o '[0-9]*')
CODE=$(postcode '/peminjaman.php?action=tambah' "_csrf=$TOKEN&alat_id=$AID2&peminjam=Tester+Smoke&nim=9999999&tgl_pinjam=$(date +%F)")
check "create peminjaman (302) — dapat $CODE" '[ "$CODE" = "302" ]'
BODY=$(curl -s -b "$JAR" -c "$JAR" "$LB/peminjaman.php")
check "peminjaman baru tampil" 'echo "$BODY" | awk "BEGIN{RS=\"<tr>\"} /Tester Smoke/ {found=1} END{exit !found}"'
PID=$(echo "$BODY" | awk 'BEGIN{RS="<tr>"} /Tester Smoke/ && /name="id" value=/ {match($0, /name="id" value="[0-9]+"/); v = substr($0, RSTART+17, RLENGTH-18)} END{print v}')
curl -s -b "$JAR" -c "$JAR" -o "$OUT" -d "_csrf=$TOKEN&id=$PID&status=dikembalikan" "$LB/peminjaman.php?action=status"
BODY=$(curl -s -b "$JAR" -c "$JAR" "$LB/peminjaman.php")
check "status jadi dikembalikan" 'echo "$BODY" | awk "BEGIN{RS=\"<tr>\"} /Tester Smoke/" | grep -q "pill-dikembalikan"'
curl -s -b "$JAR" -c "$JAR" -o "$OUT" -d "_csrf=$TOKEN&id=$PID" "$LB/peminjaman.php?action=hapus"
check "peminjaman terhapus" '! curl -s -b "$JAR" -c "$JAR" "$LB/peminjaman.php" | grep -q "Tester Smoke"'

echo "== T4c: register user baru =="
USER="uji$(date +%s)"
JAR2=$(mktemp)
csrf2() { curl -s -b "$JAR2" -c "$JAR2" "$LB$1" | grep -o 'name="_csrf" value="[^"]*"' | head -1 | sed 's/.*value="//;s/"//'; }
T=$(csrf2 /register.php)
CODE=$(curl -s -b "$JAR2" -c "$JAR2" -o "$OUT" -w '%{http_code}' \
  -d "_csrf=$T&nama=Pengguna+Uji&username=$USER&password=rahasia123&password2=salah12345" "$LB/register.php")
check "register password tidak cocok ditolak (200 + pesan) — dapat $CODE" '[ "$CODE" = "200" ] && grep -q "Ketik ulang password" "$OUT"'
T=$(csrf2 /register.php)
CODE=$(curl -s -b "$JAR2" -c "$JAR2" -o "$OUT" -w '%{http_code}' \
  -d "_csrf=$T&nama=Pengguna+Uji&username=$USER&password=rahasia123&password2=rahasia123" "$LB/register.php")
check "register akun baru (302) — dapat $CODE" '[ "$CODE" = "302" ]'
BODY=$(curl -s -b "$JAR2" -c "$JAR2" "$LB/")
check "otomatis login sebagai user baru" 'echo "$BODY" | grep -q "Dashboard" && echo "$BODY" | grep -q "Keluar ($USER)"'
curl -s -b "$JAR2" -c "$JAR2" -o "$OUT" "$LB/logout.php"
T=$(csrf2 /login.php)
CODE=$(curl -s -b "$JAR2" -c "$JAR2" -o "$OUT" -w '%{http_code}' \
  -d "_csrf=$T&username=$USER&password=rahasia123" "$LB/login.php")
check "login ulang dengan user baru (302) — dapat $CODE" '[ "$CODE" = "302" ]'
BODY=$(curl -s -b "$JAR2" -c "$JAR2" "$LB/")
check "user baru bisa akses dashboard" 'echo "$BODY" | grep -q "Dashboard"'
rm -f "$JAR2"

echo "== T4b: anggota kelompok dari DB (di footer) =="
HOME_BODY=$(curl -s -b "$JAR" -c "$JAR" "$LB/")
check "footer memuat data anggota dari DB" 'echo "$HOME_BODY" | grep -q "team-item"'
check "tidak ada link ke /anggota.php" '! echo "$HOME_BODY" | grep -q "/anggota.php"'
# php -S fallback ke index.php untuk path .php yang hilang; di Apache 404.
check "tidak ada halaman anggota terpisah" '[ ! -f app/anggota.php ] && ! curl -s -b "$JAR" -c "$JAR" "$LB/anggota.php" | grep -q "Anggota Kelompok"'

echo "== CSRF: POST tanpa token ditolak =="
CODE=$(curl -s -b "$JAR" -c "$JAR" -o "$OUT" -w '%{http_code}' -d "id=1" "$LB/alat.php?action=hapus")
check "403 tanpa CSRF" '[ "$CODE" = "403" ]'

if [ "$FAILOVER" = "1" ]; then
echo "== T5: failover (stop web1) =="
docker compose stop web1 >/dev/null
sleep 1
FSEQ=""
for i in 1 2 3 4; do
  R=$(curl -s --max-time 20 "$LB/health.php")
  echo "$R" | grep -q '"status":"ok"' || bad "situs hidup saat web1 mati"
  FSEQ="$FSEQ$(echo "$R" | grep -o '"instance":"[0-9]"' | grep -o '[0-9]')"
done
echo "  instance saat web1 mati: $FSEQ"
check "semua request dilayani instance 2" '[ "$FSEQ" = "2222" ]'

echo "== T6: recovery (start web1) =="
docker compose start web1 >/dev/null
sleep 8
RSEQ=""
for i in $(seq 1 8); do
  RSEQ="$RSEQ$(curl -s --max-time 20 "$LB/health.php" | grep -o '"instance":"[0-9]"' | grep -o '[0-9]')"
done
echo "  instance setelah recovery: $RSEQ"
check "traffic kembali ke kedua instance" '[[ "$RSEQ" == *1* && "$RSEQ" == *2* ]]'
fi

echo
echo "HASIL: $PASS pass, $FAIL fail"
[ "$FAIL" -eq 0 ]
