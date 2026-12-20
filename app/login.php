<?php
declare(strict_types=1);
require __DIR__ . '/bootstrap.php';

if (current_user()) {
    redirect('/');
}

$error = null;
if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    csrf_check();
    $username = trim($_POST['username'] ?? '');
    $password = $_POST['password'] ?? '';
    $st = db()->prepare('SELECT id, username, password_hash, nama FROM users WHERE username = ?');
    $st->execute([$username]);
    $user = $st->fetch();
    if ($user && password_verify($password, $user['password_hash'])) {
        session_regenerate_id(true);
        $_SESSION['user'] = [
            'id'       => (int)$user['id'],
            'username' => $user['username'],
            'nama'     => $user['nama'],
        ];
        redirect('/');
    }
    $error = 'Username atau password salah. Periksa keduanya lalu coba lagi.';
}

render_header('Masuk', '', 'page-login');
?>
<div class="login">
  <section class="login-brand" aria-labelledby="login-title">
    <p class="overline">LabKu</p>
    <h1 id="login-title">Peminjaman alat laboratorium.</h1>
    <p class="lede">Catat alat, ajukan peminjaman, dan kembalikan barang dari satu tempat.
       Setiap halaman ditandai instance webserver yang melayaninya.</p>
  </section>

  <section class="card login-form" aria-labelledby="form-title">
    <h2 id="form-title">Masuk</h2>
    <?php if ($error): ?><p class="error" role="alert"><?= e($error) ?></p><?php endif; ?>
    <form method="post" aria-describedby="login-hint">
      <?= csrf_field() ?>
      <label for="username">Username</label>
      <input id="username" name="username" required autofocus autocomplete="username" autocapitalize="none" spellcheck="false">
      <label for="password">Password</label>
      <input id="password" name="password" type="password" required autocomplete="current-password">
      <p class="hint" id="login-hint">Gunakan akun admin yang diberikan pengelola lab.</p>
      <div class="form-actions">
        <button class="btn" type="submit">Masuk</button>
      </div>
    </form>
    <dl class="login-meta">
      <div class="meta-item"><dt>Instance</dt><dd>Web-<?= e(INSTANCE_ID) ?></dd></div>
      <div class="meta-item"><dt>Database</dt><dd><?= e(DB_HOST) ?></dd></div>
      <div class="meta-item"><dt>PHP</dt><dd><?= e(PHP_VERSION) ?></dd></div>
    </dl>
  </section>
</div>
<?php render_footer();
