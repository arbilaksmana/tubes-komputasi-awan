<?php
declare(strict_types=1);

/**
 * $nav = slug halaman aktif untuk penanda aria-current.
 */
function render_header(string $title, string $nav = ''): void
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
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&family=Space+Grotesk:wght@600;700&display=swap">
<link rel="stylesheet" href="/assets/style.css">
</head>
<body>
<a class="skip" href="#main">Lewati ke konten utama</a>
<header class="topbar">
  <div class="topbar-inner">
    <a class="brand" href="/">
      <span class="brand-name">Lab<span>Ku</span></span>
      <span class="brand-sub">Inventaris Laboratorium</span>
    </a>
    <?php if ($u): ?>
    <nav aria-label="Navigasi utama">
      <a href="/"<?= $nav === 'dashboard' ? ' aria-current="page"' : '' ?>>Dashboard</a>
      <a href="/alat.php"<?= $nav === 'alat' ? ' aria-current="page"' : '' ?>>Alat</a>
      <a href="/peminjaman.php"<?= $nav === 'peminjaman' ? ' aria-current="page"' : '' ?>>Peminjaman</a>
      <a href="/anggota.php"<?= $nav === 'anggota' ? ' aria-current="page"' : '' ?>>Anggota</a>
      <a class="nav-logout" href="/logout.php">Keluar (<?= e($u['username']) ?>)</a>
    </nav>
    <?php endif; ?>
    <span class="instance-badge" title="Instance web yang melayani request ini">INSTANCE <?= e(INSTANCE_ID) ?></span>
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
    ?>
</main>
<footer class="footer">
  <div class="container footer-inner">
    <span>Dilayani <strong>Web-<?= e(INSTANCE_ID) ?></strong></span>
    <span class="sep" aria-hidden="true">/</span>
    <span>DB <?= e(DB_HOST) ?></span>
    <span class="sep" aria-hidden="true">/</span>
    <span>Tugas Besar Komputasi Awan</span>
  </div>
</footer>
</body>
</html>
<?php
}
