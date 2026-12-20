<?php
declare(strict_types=1);
require __DIR__ . '/bootstrap.php';
require_login();

$action = $_GET['action'] ?? 'list';

// ---------- CREATE ----------
if ($_SERVER['REQUEST_METHOD'] === 'POST' && $action === 'tambah') {
    csrf_check();
    $alat_id  = (int)($_POST['alat_id'] ?? 0);
    $peminjam = trim($_POST['peminjam'] ?? '');
    $nim      = trim($_POST['nim'] ?? '');
    $tgl      = $_POST['tgl_pinjam'] ?? '';
    $d = DateTime::createFromFormat('Y-m-d', $tgl);
    if ($alat_id <= 0 || $peminjam === '' || $nim === '' || !$d || $d->format('Y-m-d') !== $tgl) {
        redirect('/peminjaman.php?action=tambah', 'Lengkapi semua kolom dengan benar.');
    }
    $st = db()->prepare('SELECT id FROM alat WHERE id = ?');
    $st->execute([$alat_id]);
    if (!$st->fetch()) {
        redirect('/peminjaman.php?action=tambah', 'Alat tidak ditemukan.');
    }
    db()->prepare('INSERT INTO peminjaman (alat_id, peminjam, nim, tgl_pinjam) VALUES (?,?,?,?)')
        ->execute([$alat_id, $peminjam, $nim, $tgl]);
    redirect('/peminjaman.php', 'Peminjaman dicatat.');
}

// ---------- UPDATE status ----------
if ($_SERVER['REQUEST_METHOD'] === 'POST' && $action === 'status') {
    csrf_check();
    $id     = (int)($_POST['id'] ?? 0);
    $status = $_POST['status'] ?? '';
    if (!in_array($status, ['dikembalikan', 'ditolak'], true)) {
        redirect('/peminjaman.php', 'Status tidak valid.');
    }
    if ($status === 'dikembalikan') {
        db()->prepare("UPDATE peminjaman SET status='dikembalikan', tgl_kembali=CURDATE() WHERE id=? AND status='diajukan'")
            ->execute([$id]);
    } else {
        db()->prepare("UPDATE peminjaman SET status='ditolak' WHERE id=? AND status='diajukan'")
            ->execute([$id]);
    }
    redirect('/peminjaman.php', 'Status peminjaman diperbarui.');
}

// ---------- DELETE ----------
if ($_SERVER['REQUEST_METHOD'] === 'POST' && $action === 'hapus') {
    csrf_check();
    db()->prepare('DELETE FROM peminjaman WHERE id = ?')->execute([(int)($_POST['id'] ?? 0)]);
    redirect('/peminjaman.php', 'Peminjaman dihapus.');
}

// ---------- FORM ----------
if ($action === 'tambah') {
    $alat_list = db()->query("SELECT id, kode, nama FROM alat WHERE kondisi='baik' ORDER BY kode")->fetchAll();
    render_header('Catat Peminjaman', 'peminjaman');
    ?>
    <div class="page-head">
      <p class="overline">Sirkulasi · Data baru</p>
      <h1>Catat peminjaman</h1>
    </div>
    <div class="card form-card">
      <form method="post" action="/peminjaman.php?action=tambah">
        <?= csrf_field() ?>
        <label for="alat_id">Alat</label>
        <select id="alat_id" name="alat_id" required>
          <option value="">Pilih alat</option>
          <?php foreach ($alat_list as $a): ?>
          <option value="<?= (int)$a['id'] ?>"><?= e($a['kode'] . ' · ' . $a['nama']) ?></option>
          <?php endforeach; ?>
        </select>
        <p class="hint">Hanya alat dengan kondisi baik yang bisa dipinjam.</p>
        <label for="peminjam">Nama peminjam</label>
        <input id="peminjam" name="peminjam" required maxlength="100" placeholder="Budi Santoso" autocomplete="off">
        <label for="nim">NIM peminjam</label>
        <input id="nim" name="nim" required maxlength="20" inputmode="numeric" placeholder="231110099" autocomplete="off">
        <label for="tgl_pinjam">Tanggal pinjam</label>
        <input id="tgl_pinjam" name="tgl_pinjam" type="date" value="<?= date('Y-m-d') ?>" required>
        <div class="form-actions">
          <button class="btn" type="submit">Simpan peminjaman</button>
          <a class="btn btn-ghost" href="/peminjaman.php">Batal</a>
        </div>
      </form>
    </div>
    <?php
    render_footer();
    exit;
}

// ---------- READ (list) ----------
$rows = db()->query(
    'SELECT p.*, a.kode, a.nama AS alat
     FROM peminjaman p JOIN alat a ON a.id = p.alat_id
     ORDER BY FIELD(p.status, "diajukan", "dikembalikan", "ditolak"), p.id DESC'
)->fetchAll();

render_header('Peminjaman', 'peminjaman');
?>
<div class="toolbar">
  <div class="page-head">
    <p class="overline">Sirkulasi</p>
    <h1>Peminjaman alat</h1>
  </div>
  <a class="btn" href="/peminjaman.php?action=tambah">Catat peminjaman</a>
</div>
<div class="table-wrap" role="region" aria-label="Daftar peminjaman alat" tabindex="0">
<table>
  <thead>
    <tr>
      <th scope="col">ID</th><th scope="col">Alat</th><th scope="col">Peminjam</th><th scope="col">NIM</th>
      <th scope="col">Pinjam</th><th scope="col">Kembali</th><th scope="col">Status</th><th scope="col">Aksi</th>
    </tr>
  </thead>
  <tbody>
  <?php foreach ($rows as $r): ?>
    <tr>
      <td class="num"><?= (int)$r['id'] ?></td>
      <td><span class="mono"><?= e($r['kode']) ?></span> <?= e($r['alat']) ?></td>
      <td><?= e($r['peminjam']) ?></td>
      <td class="num"><?= e($r['nim']) ?></td>
      <td class="num"><?= e(fmt_tanggal($r['tgl_pinjam'])) ?></td>
      <td class="num"><?= e(fmt_tanggal($r['tgl_kembali'])) ?></td>
      <td><span class="pill pill-<?= e($r['status']) ?>"><?= e($r['status']) ?></span></td>
      <td>
        <div class="actions-cell">
          <?php if ($r['status'] === 'diajukan'): ?>
          <form class="inline-form" method="post" action="/peminjaman.php?action=status">
            <?= csrf_field() ?>
            <input type="hidden" name="id" value="<?= (int)$r['id'] ?>">
            <input type="hidden" name="status" value="dikembalikan">
            <button class="btn btn-sm btn-ghost" type="submit">Kembalikan</button>
          </form>
          <form class="inline-form" method="post" action="/peminjaman.php?action=status">
            <?= csrf_field() ?>
            <input type="hidden" name="id" value="<?= (int)$r['id'] ?>">
            <input type="hidden" name="status" value="ditolak">
            <button class="btn btn-sm btn-ghost" type="submit">Tolak</button>
          </form>
          <?php endif; ?>
          <form class="inline-form" method="post" action="/peminjaman.php?action=hapus"
                onsubmit="return confirm('Hapus peminjaman #<?= (int)$r['id'] ?>? Tindakan ini tidak bisa dibatalkan.')">
            <?= csrf_field() ?>
            <input type="hidden" name="id" value="<?= (int)$r['id'] ?>">
            <button class="btn btn-sm btn-danger" type="submit">Hapus</button>
          </form>
        </div>
      </td>
    </tr>
  <?php endforeach; ?>
  <?php if (!$rows): ?>
    <tr><td colspan="8" class="empty">Belum ada peminjaman tercatat. <a href="/peminjaman.php?action=tambah">Catat peminjaman pertama</a>.</td></tr>
  <?php endif; ?>
  </tbody>
</table>
</div>
<?php render_footer();
