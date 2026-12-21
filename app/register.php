<?php
declare(strict_types=1);
require __DIR__ . '/bootstrap.php';

if (current_user()) {
    redirect('/');
}

$errors = [];
$username = '';
$nama = '';

if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    csrf_check();
    $username  = trim($_POST['username'] ?? '');
    $nama      = trim($_POST['nama'] ?? '');
    $password  = $_POST['password'] ?? '';
    $password2 = $_POST['password2'] ?? '';

    if (!preg_match('/^[A-Za-z0-9._-]{3,30}$/', $username)) {
        $errors[] = 'Username harus 3-30 karakter dan hanya boleh berisi huruf, angka, titik, garis bawah, atau tanda hubung.';
    }
    if ($nama === '' || strlen($nama) > 100) {
        $errors[] = 'Nama wajib diisi, maksimal 100 karakter.';
    }
    if (strlen($password) < 8) {
        $errors[] = 'Gunakan password minimal 8 karakter.';
    }
    if (strlen($password) > 72) {
        $errors[] = 'Gunakan password maksimal 72 karakter.';
    }
    if ($password !== $password2) {
        $errors[] = 'Ketik ulang password yang sama pada kolom konfirmasi.';
    }

    if (!$errors) {
        $st = db()->prepare('SELECT id FROM users WHERE username = ?');
        $st->execute([$username]);
        if ($st->fetch()) {
            $errors[] = "Username {$username} sudah dipakai. Pilih username lain.";
        } else {
            try {
                db()->prepare('INSERT INTO users (username, password_hash, nama) VALUES (?,?,?)')
                    ->execute([$username, password_hash($password, PASSWORD_DEFAULT), $nama]);
                session_regenerate_id(true);
                $_SESSION['user'] = [
                    'id'       => (int)db()->lastInsertId(),
                    'username' => $username,
                    'nama'     => $nama,
                ];
                redirect('/', "Akun {$username} dibuat. Selamat datang, {$nama}.");
            } catch (PDOException $ex) {
                if ($ex->getCode() === '23000') {
                    $errors[] = "Username {$username} sudah dipakai. Pilih username lain.";
                } else {
                    throw $ex;
                }
            }
        }
    }
}

render_header('Daftar');
?>
<div class="login">
  <section class="login-brand" aria-labelledby="register-title">
    <p class="overline">LabKu</p>
    <h1 id="register-title">Buat akun baru.</h1>
    <p class="lede">Daftar sekali untuk mulai mencatat alat dan peminjaman.
       Akun admin lab tetap tersedia untuk pengelola.</p>
  </section>

  <section class="card login-form" aria-labelledby="form-title">
    <h2 id="form-title">Daftar</h2>
    <?php if ($errors): ?>
    <div class="error" role="alert">
      <?php foreach ($errors as $err): ?><p><?= e($err) ?></p><?php endforeach; ?>
    </div>
    <?php endif; ?>
    <form method="post" aria-describedby="register-hint">
      <?= csrf_field() ?>
      <label for="nama">Nama lengkap</label>
      <input id="nama" name="nama" value="<?= e($nama) ?>" required maxlength="100" autocomplete="name" placeholder="Nama kamu">
      <label for="username">Username</label>
      <input id="username" name="username" value="<?= e($username) ?>" required minlength="3" maxlength="30"
             pattern="[A-Za-z0-9._\-]{3,30}" autocomplete="username" autocapitalize="none" spellcheck="false" placeholder="nama.pengguna">
      <label for="password">Password</label>
      <input id="password" name="password" type="password" required minlength="8" maxlength="72" autocomplete="new-password">
      <label for="password2">Ulangi password</label>
      <input id="password2" name="password2" type="password" required minlength="8" maxlength="72" autocomplete="new-password">
      <p class="hint" id="register-hint">Minimal 8 karakter. Sudah punya akun? <a href="/login.php">Masuk di sini</a>.</p>
      <div class="form-actions">
        <button class="btn" type="submit">Daftar akun</button>
        <a class="btn btn-ghost" href="/login.php">Masuk</a>
      </div>
    </form>
  </section>
</div>
<?php render_footer();
