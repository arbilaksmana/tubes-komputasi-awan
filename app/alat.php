<?php
declare(strict_types=1);
require __DIR__ . '/bootstrap.php';
require_login();

$action = $_GET['action'] ?? 'list';

// ---------- DELETE (harus dicek sebelum handler POST create/update) ----------
if ($action === 'hapus' && $_SERVER['REQUEST_METHOD'] === 'POST') {
    csrf_check();
    $id = (int)($_POST['id'] ?? 0);
    db()->prepare('DELETE FROM alat WHERE id = ?')->execute([$id]);
    redirect('/alat.php', 'Alat dihapus beserta peminjaman terkait.');
}

// ---------- CREATE / UPDATE ----------
if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    csrf_check();
    $id       = (int)($_POST['id'] ?? 0);
    $kode     = trim($_POST['kode'] ?? '');
    $nama     = trim($_POST['nama'] ?? '');
    $kategori = trim($_POST['kategori'] ?? '');
    $jumlah   = max(0, (int)($_POST['jumlah'] ?? 0));
    $kondisi  = ($_POST['kondisi'] ?? 'baik') === 'rusak' ? 'rusak' : 'baik';
    $lokasi   = trim($_POST['lokasi'] ?? '');

    if ($kode === '' || $nama === '' || $kategori === '' || $lokasi === '') {
        redirect('/alat.php?action=' . ($id ? 'edit&id=' . $id : 'tambah'), 'Semua kolom wajib diisi.');
    }

    try {
        if ($id > 0) {
            db()->prepare('UPDATE alat SET kode=?, nama=?, kategori=?, jumlah=?, kondisi=?, lokasi=? WHERE id=?')
                ->execute([$kode, $nama, $kategori, $jumlah, $kondisi, $lokasi, $id]);
            redirect('/alat.php', "Alat {$kode} diperbarui.");
        }
        db()->prepare('INSERT INTO alat (kode, nama, kategori, jumlah, kondisi, lokasi) VALUES (?,?,?,?,?,?)')
            ->execute([$kode, $nama, $kategori, $jumlah, $kondisi, $lokasi]);
        redirect('/alat.php', "Alat {$kode} ditambahkan.");
    } catch (PDOException $ex) {
        if ($ex->getCode() === '23000') {
            redirect('/alat.php?action=' . ($id ? 'edit&id=' . $id : 'tambah'), "Kode {$kode} sudah dipakai alat lain.");
        }
        throw $ex;
    }
}

// ---------- FORM (tambah / edit) ----------
if ($action === 'tambah' || $action === 'edit') {
    $row = ['id' => 0, 'kode' => '', 'nama' => '', 'kategori' => '', 'jumlah' => 1, 'kondisi' => 'baik', 'lokasi' => 'Lab Komputer'];
    if ($action === 'edit') {
        $st = db()->prepare('SELECT * FROM alat WHERE id = ?');
        $st->execute([(int)($_GET['id'] ?? 0)]);
        $row = $st->fetch();
        if (!$row) {
            redirect('/alat.php', 'Alat tidak ditemukan.');
        }
    }
    $isEdit = $action === 'edit';
    render_header($isEdit ? 'Ubah Alat' : 'Tambah Alat', 'alat');
    ?>
    <div class="page-head">
      <p class="overline">02 / Inventaris · <?= $isEdit ? 'Ubah data' : 'Data baru' ?></p>
      <h1><?= $isEdit ? 'Ubah alat' : 'Tambah alat' ?></h1>
    </div>
    <div class="card form-card">
      <form method="post" action="/alat.php">
        <?= csrf_field() ?>
        <input type="hidden" name="id" value="<?= (int)$row['id'] ?>">
        <label for="kode">Kode alat</label>
        <input id="kode" name="kode" value="<?= e($row['kode']) ?>" required maxlength="20" placeholder="ELK-003" autocomplete="off">
        <p class="hint">Format kode: tiga huruf kategori, tanda hubung, tiga digit.</p>
        <label for="nama">Nama alat</label>
        <input id="nama" name="nama" value="<?= e($row['nama']) ?>" required maxlength="100" placeholder="Multimeter Digital">
        <label for="kategori">Kategori</label>
        <input id="kategori" name="kategori" value="<?= e($row['kategori']) ?>" required maxlength="50" placeholder="Elektronika" autocomplete="off">
        <p class="hint">Contoh: Elektronika, Jaringan &amp; IoT, Komputer.</p>
        <label for="jumlah">Jumlah unit</label>
        <input id="jumlah" name="jumlah" type="number" inputmode="numeric" min="0" value="<?= (int)$row['jumlah'] ?>" required>
        <label for="kondisi">Kondisi</label>
        <select id="kondisi" name="kondisi">
          <option value="baik" <?= $row['kondisi'] === 'baik' ? 'selected' : '' ?>>Baik</option>
          <option value="rusak" <?= $row['kondisi'] === 'rusak' ? 'selected' : '' ?>>Rusak</option>
        </select>
        <label for="lokasi">Lokasi penyimpanan</label>
        <input id="lokasi" name="lokasi" value="<?= e($row['lokasi']) ?>" required maxlength="100" placeholder="Lab Komputer">
        <div class="form-actions">
          <button class="btn" type="submit"><?= $isEdit ? 'Simpan perubahan' : 'Simpan alat' ?></button>
          <a class="btn btn-ghost" href="/alat.php">Batal</a>
        </div>
      </form>
    </div>
    <?php
    render_footer();
    exit;
}

// ---------- READ (list) ----------
$rows = db()->query(
    'SELECT a.*, (SELECT COUNT(*) FROM peminjaman p WHERE p.alat_id = a.id AND p.status = "diajukan") AS dipinjam
     FROM alat a ORDER BY a.kode'
)->fetchAll();

render_header('Alat Lab', 'alat');
?>
<div class="toolbar">
  <div class="page-head">
    <p class="overline">02 / Inventaris</p>
    <h1>Alat laboratorium</h1>
  </div>
  <a class="btn" href="/alat.php?action=tambah">Tambah alat</a>
</div>
<div class="table-wrap" role="region" aria-label="Daftar alat laboratorium" tabindex="0">
<table>
  <thead>
    <tr>
      <th scope="col">Kode</th><th scope="col">Nama</th><th scope="col">Kategori</th>
      <th scope="col">Jumlah</th><th scope="col">Dipinjam</th><th scope="col">Kondisi</th>
      <th scope="col">Lokasi</th><th scope="col">Aksi</th>
    </tr>
  </thead>
  <tbody>
  <?php foreach ($rows as $r): ?>
    <tr>
      <td class="num"><?= e($r['kode']) ?></td>
      <td><?= e($r['nama']) ?></td>
      <td><?= e($r['kategori']) ?></td>
      <td class="num"><?= (int)$r['jumlah'] ?></td>
      <td class="num"><?= (int)$r['dipinjam'] ?></td>
      <td><span class="pill pill-<?= e($r['kondisi']) ?>"><?= e($r['kondisi']) ?></span></td>
      <td><?= e($r['lokasi']) ?></td>
      <td>
        <div class="actions-cell">
          <a class="btn btn-sm btn-ghost" href="/alat.php?action=edit&id=<?= (int)$r['id'] ?>">Ubah</a>
          <form class="inline-form" method="post" action="/alat.php?action=hapus"
                onsubmit="return confirm('Hapus <?= e($r['kode']) ?>? Peminjaman terkait ikut terhapus dan tidak bisa dikembalikan.')">
            <?= csrf_field() ?>
            <input type="hidden" name="id" value="<?= (int)$r['id'] ?>">
            <button class="btn btn-sm btn-danger" type="submit">Hapus</button>
          </form>
        </div>
      </td>
    </tr>
  <?php endforeach; ?>
  <?php if (!$rows): ?>
    <tr><td colspan="8" class="empty">Belum ada alat tercatat. <a href="/alat.php?action=tambah">Tambah alat pertama</a>.</td></tr>
  <?php endif; ?>
  </tbody>
</table>
</div>
<?php render_footer();
