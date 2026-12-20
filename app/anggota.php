<?php
declare(strict_types=1);
require __DIR__ . '/bootstrap.php';
require_login();

// Data anggota kelompok diambil dari Database Server (ketentuan B.1).
$rows = db()->query('SELECT nim, nama, peran FROM anggota ORDER BY id')->fetchAll();

render_header('Anggota Kelompok', 'anggota');
?>
<div class="page-head">
  <p class="overline">04 / Tim penyusun</p>
  <h1>Anggota Kelompok</h1>
  <p class="page-sub">Nama, NIM, dan pembagian tugas berikut dibaca langsung dari tabel
    <span class="mono">anggota</span> di Database Server <span class="mono"><?= e(DB_HOST) ?></span>.</p>
</div>

<?php if (!$rows): ?>
  <div class="card card-plain">
    <p class="muted">Belum ada anggota tercatat. Tambahkan baris pada tabel
      <span class="mono">anggota</span> melalui <span class="mono">sql/seed.sql</span>, lalu jalankan ulang seed.</p>
  </div>
<?php else: ?>
<div class="members">
  <?php foreach ($rows as $i => $a): ?>
  <article class="member-card">
    <span class="member-index" aria-hidden="true"><?= str_pad((string)($i + 1), 2, '0', STR_PAD_LEFT) ?> / Anggota</span>
    <strong><?= e($a['nama']) ?></strong>
    <span class="nim">NIM <?= e($a['nim']) ?></span>
    <span class="peran"><?= e($a['peran']) ?></span>
  </article>
  <?php endforeach; ?>
</div>
<?php endif; ?>
<?php render_footer();
