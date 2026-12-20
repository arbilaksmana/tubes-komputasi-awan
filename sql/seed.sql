-- Data awal LabKu. Login default: admin / admin123 (bcrypt, cost 12).
-- GANTI password setelah deploy dan GANTI data anggota dengan anggota kelompok sebenarnya.
-- Idempoten: aman dijalankan ulang setelah mengedit data anggota/alat.
SET NAMES utf8mb4;
USE labku;

INSERT INTO users (username, password_hash, nama) VALUES
  ('admin', '$2y$12$gf/NcI8nIIlLIt6lOH43a.AGg.lOoIzJOx0y0B/8sDwQxishXsYLq', 'Administrator')
ON DUPLICATE KEY UPDATE password_hash = VALUES(password_hash), nama = VALUES(nama);

INSERT INTO anggota (nim, nama, peran) VALUES
  ('231110001', 'Nama Anggota 1', 'Ketua — Load Balancer & Web Server'),
  ('231110002', 'Nama Anggota 2', 'Database Server & Integrasi'),
  ('231110003', 'Nama Anggota 3', 'Pengembangan Website & Pengujian'),
  ('231110004', 'Nama Anggota 4', 'Dokumentasi & Laporan')
ON DUPLICATE KEY UPDATE nama = VALUES(nama), peran = VALUES(peran);

INSERT INTO alat (kode, nama, kategori, jumlah, kondisi, lokasi) VALUES
  ('ELK-001', 'Multimeter Digital', 'Elektronika', 5, 'baik', 'Lab Elektronika'),
  ('ELK-002', 'Osiloskop 2 Channel', 'Elektronika', 2, 'baik', 'Lab Elektronika'),
  ('JRG-001', 'Kit Arduino Uno R3', 'Jaringan & IoT', 10, 'baik', 'Lab Komputer'),
  ('JRG-002', 'Crimping Tool RJ45', 'Jaringan & IoT', 4, 'baik', 'Lab Jaringan'),
  ('KMP-001', 'Raspberry Pi 4 (4GB)', 'Komputer', 6, 'baik', 'Lab Komputer'),
  ('KMP-002', 'Proyektor Portable', 'Komputer', 3, 'rusak', 'Lab Komputer')
ON DUPLICATE KEY UPDATE nama = VALUES(nama), kategori = VALUES(kategori),
  jumlah = VALUES(jumlah), kondisi = VALUES(kondisi), lokasi = VALUES(lokasi);

-- Contoh transaksi peminjaman (dihapus dulu agar seed tetap idempoten).
DELETE FROM peminjaman WHERE nim IN ('231110099', '231110100');
INSERT INTO peminjaman (alat_id, peminjam, nim, tgl_pinjam, tgl_kembali, status)
SELECT a.id, 'Budi Santoso', '231110099', CURDATE(), NULL, 'diajukan'
FROM alat a WHERE a.kode = 'JRG-001';
INSERT INTO peminjaman (alat_id, peminjam, nim, tgl_pinjam, tgl_kembali, status)
SELECT a.id, 'Siti Aminah', '231110100', CURDATE() - INTERVAL 3 DAY, CURDATE() - INTERVAL 1 DAY, 'dikembalikan'
FROM alat a WHERE a.kode = 'ELK-001';
