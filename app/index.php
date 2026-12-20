<?php
declare(strict_types=1);
require __DIR__ . '/bootstrap.php';
require_login();

$total_alat = (int)db()->query('SELECT COALESCE(SUM(jumlah),0) FROM alat')->fetchColumn();
$jenis_alat = (int)db()->query('SELECT COUNT(*) FROM alat')->fetchColumn();
$aktif      = (int)db()->query("SELECT COUNT(*) FROM peminjaman WHERE status = 'diajukan'")->fetchColumn();
$anggota    = (int)db()->query('SELECT COUNT(*) FROM anggota')->fetchColumn();
$terbaru    = db()->query(
    'SELECT p.id, a.kode, a.nama AS alat, p.peminjam, p.tgl_pinjam, p.status
     FROM peminjaman p JOIN alat a ON a.id = p.alat_id
     ORDER BY p.id DESC LIMIT 5'
)->fetchAll();

render_header('Dashboard', 'dashboard');
?>
<div class="page-head">
  <p class="overline">01 / Ringkasan inventaris</p>
  <h1>Dashboard</h1>
  <p class="page-sub">Peminjaman alat laboratorium. Data di bawah dibaca dari Database Server setiap kali halaman dimuat.</p>
</div>

<section class="spec" aria-label="Ringkasan inventaris">
  <div class="spec-item"><span class="spec-label">Unit alat</span><span class="spec-num"><?= $total_alat ?></span></div>
  <div class="spec-item"><span class="spec-label">Jenis alat</span><span class="spec-num"><?= $jenis_alat ?></span></div>
  <div class="spec-item"><span class="spec-label">Peminjaman aktif</span><span class="spec-num"><?= $aktif ?></span></div>
  <div class="spec-item"><span class="spec-label">Anggota kelompok</span><span class="spec-num"><?= $anggota ?></span></div>
</section>

<div class="page-head">
  <p class="overline">02 / Transaksi terbaru</p>
  <h2>Lima peminjaman terakhir</h2>
</div>
<div class="table-wrap" role="region" aria-label="Lima peminjaman terakhir" tabindex="0">
<table>
  <thead>
    <tr><th scope="col">ID</th><th scope="col">Alat</th><th scope="col">Peminjam</th><th scope="col">Tanggal pinjam</th><th scope="col">Status</th></tr>
  </thead>
  <tbody>
  <?php foreach ($terbaru as $t): ?>
    <tr>
      <td class="num"><?= (int)$t['id'] ?></td>
      <td><span class="mono"><?= e($t['kode']) ?></span> <?= e($t['alat']) ?></td>
      <td><?= e($t['peminjam']) ?></td>
      <td class="num"><?= e(fmt_tanggal($t['tgl_pinjam'])) ?></td>
      <td><span class="pill pill-<?= e($t['status']) ?>"><?= e($t['status']) ?></span></td>
    </tr>
  <?php endforeach; ?>
  <?php if (!$terbaru): ?>
    <tr><td colspan="5" class="empty">Belum ada peminjaman tercatat. <a href="/peminjaman.php?action=tambah">Catat peminjaman pertama</a>.</td></tr>
  <?php endif; ?>
  </tbody>
</table>
</div>

<div class="actions">
  <a class="btn" href="/peminjaman.php?action=tambah">Catat peminjaman</a>
  <a class="btn btn-ghost" href="/alat.php">Lihat alat</a>
  <a class="btn btn-ghost" href="/anggota.php">Anggota kelompok</a>
</div>

<p class="muted" style="margin-top:1.4rem">
  Halaman ini dilayani instance <strong>Web-<?= e(INSTANCE_ID) ?></strong>.
  Muat ulang beberapa kali: badge <span class="mono">INSTANCE</span> di kanan atas berganti
  antara 1 dan 2 bila Load Balancer membagi trafik ke kedua webserver.
</p>
<?php render_footer();
