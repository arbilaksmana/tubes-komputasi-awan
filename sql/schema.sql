-- Skema database LabKu — Peminjaman Alat Laboratorium
-- Dijalankan sekali di instance Database Server.

SET NAMES utf8mb4;
CREATE DATABASE IF NOT EXISTS labku CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE labku;

-- Akun login website
CREATE TABLE IF NOT EXISTS users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  username VARCHAR(50) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  nama VARCHAR(100) NOT NULL
) ENGINE=InnoDB;

-- Data anggota kelompok (ditampilkan dari DB, sesuai ketentuan B.1)
CREATE TABLE IF NOT EXISTS anggota (
  id INT AUTO_INCREMENT PRIMARY KEY,
  nim VARCHAR(20) NOT NULL UNIQUE,
  nama VARCHAR(100) NOT NULL,
  peran VARCHAR(100) NOT NULL
) ENGINE=InnoDB;

-- Inventaris alat laboratorium
CREATE TABLE IF NOT EXISTS alat (
  id INT AUTO_INCREMENT PRIMARY KEY,
  kode VARCHAR(20) NOT NULL UNIQUE,
  nama VARCHAR(100) NOT NULL,
  kategori VARCHAR(50) NOT NULL,
  jumlah INT NOT NULL DEFAULT 1,
  kondisi ENUM('baik','rusak') NOT NULL DEFAULT 'baik',
  lokasi VARCHAR(100) NOT NULL DEFAULT 'Lab Komputer'
) ENGINE=InnoDB;

-- Transaksi peminjaman alat
CREATE TABLE IF NOT EXISTS peminjaman (
  id INT AUTO_INCREMENT PRIMARY KEY,
  alat_id INT NOT NULL,
  peminjam VARCHAR(100) NOT NULL,
  nim VARCHAR(20) NOT NULL,
  tgl_pinjam DATE NOT NULL,
  tgl_kembali DATE NULL,
  status ENUM('diajukan','dikembalikan','ditolak') NOT NULL DEFAULT 'diajukan',
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_peminjaman_alat FOREIGN KEY (alat_id) REFERENCES alat(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- Session PHP disimpan di DB agar login konsisten lintas instance web
-- (tanpa sticky session di Load Balancer).
CREATE TABLE IF NOT EXISTS sessions (
  id VARCHAR(128) NOT NULL PRIMARY KEY,
  data MEDIUMTEXT NOT NULL,
  updated_at DATETIME NOT NULL
) ENGINE=InnoDB;
