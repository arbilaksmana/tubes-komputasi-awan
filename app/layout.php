<?php
declare(strict_types=1);

/**
 * $nav = slug halaman aktif untuk penanda aria-current.
 */
function render_header(string $title, string $nav = '', string $bodyClass = ''): void
{
    $u = current_user();
    ?><!DOCTYPE html>
<html lang="id">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title><?= e($title) ?> · LabKu</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap">
<link rel="stylesheet" href="/assets/style.css">
</head>
<body<?= $bodyClass !== '' ? ' class="' . e($bodyClass) . '"' : '' ?>>
<a class="skip" href="#main">Lewati ke konten utama</a>
<header class="topbar">
  <div class="topbar-inner">
    <a class="brand" href="/">
      <span class="brand-name">Lab<span>Ku</span></span>
    </a>
    <?php if ($u): ?>
    <nav aria-label="Navigasi utama">
      <a href="/"<?= $nav === 'dashboard' ? ' aria-current="page"' : '' ?>>Dashboard</a>
      <a href="/alat.php"<?= $nav === 'alat' ? ' aria-current="page"' : '' ?>>Alat</a>
      <a href="/peminjaman.php"<?= $nav === 'peminjaman' ? ' aria-current="page"' : '' ?>>Peminjaman</a>
    </nav>
    <?php endif; ?>
    <div class="topbar-right">
      <span class="instance-badge" title="Instance web yang melayani request ini">INSTANCE <?= e(INSTANCE_ID) ?></span>
      <?php if ($u): ?>
      <a class="nav-logout" href="/logout.php">Keluar (<?= e($u['username']) ?>)</a>
      <?php endif; ?>
    </div>
  </div>
</header>
<main class="container" id="main" tabindex="-1">
<?php if ($f = flash_take()): ?>
  <div class="flash" role="status"><?= e($f) ?></div>
<?php endif; ?>
<?php
}

function render_footer(): void
{
    // Data anggota kelompok dibaca dari Database Server (ketentuan B.1)
    // dan ditampilkan di footer setiap halaman.
    $members = db()->query('SELECT nim, nama, peran FROM anggota ORDER BY id')->fetchAll();
    ?>
</main>
<footer class="footer">
  <div class="container footer-inner">
    <section class="footer-team" aria-labelledby="team-title">
      <h2 class="overline" id="team-title">Anggota kelompok</h2>
      <ul class="team-list">
        <?php foreach ($members as $m): ?>
        <li class="team-item">
          <strong><?= e($m['nama']) ?></strong>
          <span class="team-nim">NIM <?= e($m['nim']) ?></span>
          <span class="team-role"><?= e($m['peran']) ?></span>
        </li>
        <?php endforeach; ?>
        <?php if (!$members): ?><li class="team-item">Belum ada data anggota di database.</li><?php endif; ?>
      </ul>
    </section>
    <p class="footer-meta">
      <span>Dilayani <strong>Web-<?= e(INSTANCE_ID) ?></strong></span>
      <span class="sep" aria-hidden="true">/</span>
      <span>DB <?= e(DB_HOST) ?></span>
      <span class="sep" aria-hidden="true">/</span>
      <span>Tugas Besar Komputasi Awan</span>
    </p>
  </div>
</footer>
</body>
</html>
<?php
}
