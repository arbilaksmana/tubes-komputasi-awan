#!/usr/bin/env python3
"""Generator laporan Tugas Besar LabKu dalam format OOXML (.docx) native.

Menulis langsung part XML WordprocessingML (document, styles, numbering,
settings, footer) tanpa dependensi eksternal, sehingga semua daftar
bernomor/berbutir memakai numbering.xml native (w:numPr) dan bisa diedit
di Microsoft Word seperti dokumen biasa.

Jalankan: python docs/generate_laporan_docx.py
Hasil  : docs/Laporan_Tugas_Besar_LabKu.docx
"""
from __future__ import annotations

import os
import zipfile
from xml.sax.saxutils import escape as _esc

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Laporan_Tugas_Besar_LabKu.docx")

# A4 (11906 x 16838 twip), margin kiri 4 cm, kanan/atas/bawah 3 cm.
PG_W, PG_H = 11906, 16838
MAR_L, MAR_R, MAR_T, MAR_B = 2268, 1701, 1701, 1701
TEXT_W = PG_W - MAR_L - MAR_R  # 7937 twip

BULLET_NUMID = 1
ORDER_NUMID = 2
HEADING_NUMID = 3


# --------------------------------------------------------------------------- #
# Low-level XML helpers
# --------------------------------------------------------------------------- #
def t(text: str) -> str:
    return _esc(text)


def runs(text: str) -> str:
    """Teks dengan markup **tebal** -> beberapa w:r."""
    out = []
    for i, seg in enumerate(text.split("**")):
        if not seg:
            continue
        rpr = "<w:rPr><w:b/><w:bCs/></w:rPr>" if i % 2 else ""
        out.append(f'<w:r>{rpr}<w:t xml:space="preserve">{t(seg)}</w:t></w:r>')
    return "".join(out)


def p(text: str = "", style: str | None = None, numid: int | None = None,
      ilvl: int = 0, keep_next: bool = False, extra_ppr: str = "",
      page_break_before: bool = False) -> str:
    ppr = []
    if style:
        ppr.append(f'<w:pStyle w:val="{style}"/>')
    if page_break_before:
        ppr.append("<w:pageBreakBefore/>")
    if keep_next:
        ppr.append("<w:keepNext/>")
    if numid:
        ppr.append(
            f'<w:numPr><w:ilvl w:val="{ilvl}"/><w:numId w:val="{numid}"/></w:numPr>'
        )
    if extra_ppr:
        ppr.append(extra_ppr)
    ppr_xml = f"<w:pPr>{''.join(ppr)}</w:pPr>" if ppr else ""
    body = runs(text) if text else ""
    return f"<w:p>{ppr_xml}{body}</w:p>"


def bullets(items: list[str], ilvl: int = 0) -> str:
    return "".join(
        p(it, style="ListParagraph", numid=BULLET_NUMID, ilvl=ilvl) for it in items
    )


def numbered(items: list[str], ilvl: int = 0) -> str:
    return "".join(
        p(it, style="ListParagraph", numid=ORDER_NUMID, ilvl=ilvl) for it in items
    )


def caption(text: str, keep_next: bool = False, label: str = "Gambar") -> str:
    """Caption dengan nomor otomatis: <label> <romawi-bab>-<SEQ> <judul>.

    Nomor bab diambil dari STYLEREF (Heading1 bernomor 'Bab I'), urutan dari
    SEQ yang di-reset per bab (\\s 1). Daftar Gambar/Tabel otomatis ikut.
    """
    num = (
        f'<w:r><w:fldChar w:fldCharType="begin"/></w:r>'
        f'<w:r><w:instrText xml:space="preserve"> STYLEREF 1 \\s </w:instrText></w:r>'
        f'<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
        f'<w:r><w:t>I</w:t></w:r>'
        f'<w:r><w:fldChar w:fldCharType="end"/></w:r>'
        f'<w:r><w:t xml:space="preserve">-</w:t></w:r>'
        f'<w:r><w:fldChar w:fldCharType="begin"/></w:r>'
        f'<w:r><w:instrText xml:space="preserve"> SEQ {label} \\* ARABIC \\s 1 </w:instrText></w:r>'
        f'<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
        f'<w:r><w:t>1</w:t></w:r>'
        f'<w:r><w:fldChar w:fldCharType="end"/></w:r>'
    )
    ppr = (
        '<w:pPr><w:pStyle w:val="Caption"/>'
        + ("<w:keepNext/>" if keep_next else "")
        + '<w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr>'
    )
    head = f'<w:r><w:t xml:space="preserve">{label} </w:t></w:r>'
    tail = f'<w:r><w:t xml:space="preserve"> {t(text)}</w:t></w:r>'
    return f"<w:p>{ppr}{head}{num}{tail}</w:p>"


def _placeholder_box(label: str, height_cm: float, keep_next: bool = True,
                     before: str = "120") -> str:
    twips = int(height_cm * 567)
    border = (
        '<w:pBdr>'
        '<w:top w:val="dashed" w:sz="6" w:space="4" w:color="808080"/>'
        '<w:left w:val="dashed" w:sz="6" w:space="4" w:color="808080"/>'
        '<w:bottom w:val="dashed" w:sz="6" w:space="4" w:color="808080"/>'
        '<w:right w:val="dashed" w:sz="6" w:space="4" w:color="808080"/>'
        '</w:pBdr>'
        '<w:shd w:val="clear" w:color="auto" w:fill="F5F5F7"/>'
        f'<w:spacing w:before="{before}" w:after="0" w:line="{twips}" w:lineRule="exact"/>'
        '<w:jc w:val="center"/>'
    )
    return p(label, style="Placeholder", keep_next=keep_next, extra_ppr=border)


def figure(label: str, cap: str, height_cm: float = 5.0) -> str:
    """Kotak placeholder gambar (border putus-putus) + caption di bawahnya."""
    return _placeholder_box(label, height_cm) + caption(cap)


def code(lines_: list[str]) -> str:
    """Blok kode monospace satu paragraf, baris dipisah w:br antar-run."""
    parts = []
    for i, line in enumerate(lines_):
        parts.append(f'<w:r><w:t xml:space="preserve">{t(line)}</w:t></w:r>')
        if i < len(lines_) - 1:
            parts.append("<w:r><w:br/></w:r>")
    return (
        '<w:p><w:pPr><w:pStyle w:val="Kode"/></w:pPr>'
        + "".join(parts)
        + "</w:p>"
    )


def _cell(text: str, bold: bool = False, center: bool = False, width: int = 0) -> str:
    tcpr = f'<w:tcPr><w:tcW w:w="{width}" w:type="dxa"/><w:vAlign w:val="center"/></w:tcPr>'
    jc = '<w:jc w:val="center"/>' if center else ""
    ppr = f'<w:pPr><w:pStyle w:val="TableText"/>{jc}</w:pPr>'
    body = runs(f"**{text}**" if bold else text)
    return f"<w:tc>{tcpr}<w:p>{ppr}{body}</w:p></w:tc>"


def table(header: list[str], rows: list[list[str]], widths: list[float] | None = None) -> str:
    ncol = len(header)
    if widths is None:
        widths = [1.0] * ncol
    total = sum(widths)
    cols = [int(TEXT_W * w / total) for w in widths]
    cols[-1] += TEXT_W - sum(cols)  # koreksi pembulatan

    grid = "".join(f'<w:gridCol w:w="{c}"/>' for c in cols)

    def make_row(cells: list[str], head: bool = False) -> str:
        trpr = "<w:trPr><w:cantSplit/>" + ("<w:tblHeader/>" if head else "") + "</w:trPr>"
        tcs = "".join(
            _cell(c, bold=head, center=head, width=cols[i])
            for i, c in enumerate(cells)
        )
        return f"<w:tr>{trpr}{tcs}</w:tr>"

    tblpr = (
        '<w:tblPr><w:tblStyle w:val="TableGrid"/><w:tblW w:w="0" w:type="auto"/>'
        '<w:jc w:val="center"/><w:tblLayout w:type="fixed"/>'
        '<w:tblLook w:val="04A0" w:firstRow="1" w:lastRow="0" w:firstColumn="1"'
        ' w:lastColumn="0" w:noHBand="0" w:noVBand="1"/></w:tblPr>'
    )
    body = make_row(header, head=True) + "".join(make_row(r) for r in rows)
    return f"<w:tbl>{tblpr}<w:tblGrid>{grid}</w:tblGrid>{body}</w:tbl>"


def field(instr: str, placeholder: str, dirty: bool = False) -> str:
    dirty_attr = ' w:dirty="true"' if dirty else ""
    return (
        f'<w:r><w:fldChar w:fldCharType="begin"{dirty_attr}/></w:r>'
        f'<w:r><w:instrText xml:space="preserve"> {t(instr)} </w:instrText></w:r>'
        '<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
        f'<w:r><w:t xml:space="preserve">{t(placeholder)}</w:t></w:r>'
        '<w:r><w:fldChar w:fldCharType="end"/></w:r>'
    )


def sect_pr(section: int) -> str:
    page = '<w:pgSz w:w="%d" w:h="%d"/>' % (PG_W, PG_H)
    mar = (
        f'<w:pgMar w:top="{MAR_T}" w:right="{MAR_R}" w:bottom="{MAR_B}" '
        f'w:left="{MAR_L}" w:header="709" w:footer="709" w:gutter="0"/>'
    )
    grid = '<w:docGrid w:linePitch="360"/>'
    if section == 1:  # cover: tanpa nomor halaman
        return f"<w:sectPr>{page}{mar}{grid}</w:sectPr>"
    if section == 2:  # front matter: romawi
        return (
            f'<w:sectPr><w:footerReference w:type="default" r:id="rId4"/>{page}{mar}'
            f'<w:pgNumType w:fmt="lowerRoman" w:start="1"/>{grid}</w:sectPr>'
        )
    # body: arab mulai 1
    return (
        f'<w:sectPr><w:footerReference w:type="default" r:id="rId5"/>{page}{mar}'
        f'<w:pgNumType w:fmt="decimal" w:start="1"/>{grid}</w:sectPr>'
    )


def section_break(section: int) -> str:
    return f"<w:p><w:pPr>{sect_pr(section)}</w:pPr></w:p>"


# --------------------------------------------------------------------------- #
# Dokumen
# --------------------------------------------------------------------------- #
def build_body() -> str:
    out: list[str] = []

    # ---------------- Cover (ukuran & urutan mengikuti template) ----------------
    out.append(_placeholder_box("[Logo Universitas Telkom]", 3.0, before="0"))
    out.append(p("", style="CoverGap"))
    out.append(p("LAPORAN TUGAS BESAR", style="CoverKicker"))
    out.append(p("MATA KULIAH KOMPUTASI AWAN", style="CoverKicker"))
    out.append(p("", style="CoverGap"))
    out.append(p(
        "IMPLEMENTASI WEBSERVER ON INSTANCE, DATABASE SERVER ON INSTANCE, "
        "DAN LOAD BALANCER PADA AMAZON EC2 UNTUK APLIKASI LABKU",
        style="CoverTitle",
    ))
    out.append(p("", style="CoverGap"))
    out.append(p("Oleh:", style="CoverKicker"))
    out.append(p("MUHAMMAD AQEEL JABBAR", style="CoverName"))
    out.append(p("102022580052", style="CoverKicker"))
    out.append(p("", style="CoverGap"))
    out.append(p("ARBI LAKSMANA PUTRA ROSYDIN", style="CoverName"))
    out.append(p("102022580029", style="CoverKicker"))
    out.append(p("", style="CoverGap"))
    out.append(p("", style="CoverGap"))
    out.append(p("Dosen Pengampu: [Nama Dosen Pengampu]", style="CoverKicker"))
    out.append(p("", style="CoverGap"))
    out.append(p("PROGRAM STUDI STRATA 1 SISTEM INFORMASI", style="CoverKicker"))
    out.append(p("FAKULTAS REKAYASA INDUSTRI", style="CoverKicker"))
    out.append(p("UNIVERSITAS TELKOM", style="CoverKicker"))
    out.append(p("2026", style="CoverKicker"))
    out.append(section_break(1))

    # ---------------- Daftar Isi / Gambar / Tabel ----------------
    def toc_page(title: str, instr: str, first: bool = False) -> None:
        out.append(p(title, style="FrontTitle", page_break_before=not first))
        para = p("", style="TOCPlaceholder").replace(
            "</w:p>",
            field(instr, "Daftar diperbarui otomatis (klik kanan > Update Field).", dirty=True)
            + "</w:p>",
        )
        out.append(para)

    toc_page("DAFTAR ISI", 'TOC \\o "1-3" \\h \\z \\u', first=True)
    toc_page("DAFTAR GAMBAR", 'TOC \\h \\z \\c "Gambar"')
    toc_page("DAFTAR TABEL", 'TOC \\h \\z \\c "Tabel"')
    out.append(section_break(2))

    # ---------------- BAB I ----------------
    out.append(p("PENDAHULUAN DAN PERSIAPAN", style="Heading1"))
    out.append(p(
        "Bab ini menjelaskan latar belakang, tujuan, ruang lingkup, arsitektur, dan "
        "kebutuhan persiapan implementasi tiga materi wajib Komputasi Awan, yaitu "
        "webserver on instance, database server on instance, dan load balancer."
    ))

    out.append(p("Latar Belakang", style="Heading2"))
    out.append(p(
        "Tugas Besar Komputasi Awan menuntut implementasi tiga materi utama pada "
        "instance cloud provider: webserver on instance, database server on instance, "
        "dan load balancer dengan minimal dua jalur instance. Website yang dibangun "
        "wajib memiliki fitur CRUD yang terhubung ke database server."
    ))
    out.append(p(
        "Sebagai studi kasus dipilih **LabKu**, aplikasi web peminjaman alat laboratorium "
        "berbasis PHP dan MySQL. Aplikasi menyediakan login, pendaftaran pengguna, "
        "pengelolaan data alat, transaksi peminjaman, serta menampilkan data anggota "
        "kelompok yang dibaca dari database. Setiap halaman menampilkan penanda instance "
        "(Web-1 atau Web-2) yang melayani request sehingga kinerja load balancer dapat "
        "dibuktikan secara langsung."
    ))

    out.append(p("Tujuan", style="Heading2"))
    out.append(p("Tujuan tugas besar ini adalah sebagai berikut:"))
    out.append(numbered([
        "Mengimplementasikan webserver pada dua instance terpisah yang mengakses satu database server.",
        "Mengimplementasikan database server pada instance tersendiri yang hanya dapat diakses oleh kedua webserver.",
        "Mengimplementasikan load balancer yang membagi trafik ke dua jalur webserver dan tetap melayani saat salah satu instance gagal.",
        "Menguji dan menganalisis konfigurasi melalui skenario pengujian yang terukur.",
    ]))

    out.append(p("Ruang Lingkup", style="Heading2"))
    out.append(p("Ruang lingkup implementasi dibatasi pada ketentuan berikut:"))
    out.append(bullets([
        "Cloud provider Amazon EC2 (Ubuntu 24.04 LTS); seluruh instance berada pada satu VPC dan subnet.",
        "Webserver Apache 2.4 dengan PHP 8.3 yang menjalankan aplikasi LabKu.",
        "Database MySQL 8.0 pada satu instance terpusat (integrated database).",
        "Load balancer Nginx sebagai reverse proxy dengan dua upstream webserver.",
        "Pengujian difokuskan pada pembagian trafik, failover, konsistensi data, dan keamanan akses jaringan; pengujian beban besar dan HTTPS produksi tidak termasuk.",
    ]))

    out.append(p("Arsitektur Sistem", style="Heading2"))
    out.append(p(
        "Arsitektur sistem terdiri atas tiga lapisan yang berjalan pada instance terpisah. "
        "Pengguna mengakses alamat publik load balancer; load balancer meneruskan request "
        "secara bergiliran ke Web-1 atau Web-2; kedua webserver membaca dan menulis data "
        "pada satu database server melalui jaringan privat VPC. Bentuk arsitektur "
        "ditunjukkan pada Gambar I-1."
    ))
    out.append(figure(
        "[Tempatkan gambar: diagram arsitektur LB -> Web-1/Web-2 -> DB pada VPC]",
        "Arsitektur sistem pada Amazon EC2",
        height_cm=5.5,
    ))
    out.append(p(
        "Gambar I-1 menunjukkan bahwa tidak ada webserver yang menyimpan data aplikasi "
        "secara lokal. Sesi login disimpan pada tabel sessions di database sehingga "
        "pengguna tetap masuk meskipun request berikutnya dilayani instance yang berbeda."
    ))

    out.append(p("Persiapan", style="Heading2"))
    out.append(p(
        "Persiapan dimulai dengan menyiapkan akun cloud, key pair SSH, dan security group, "
        "kemudian membuat empat instance EC2 (satu load balancer, dua webserver, satu "
        "database server). Kebutuhan minimum setiap komponen dirangkum pada Tabel I-1."
    ))
    out.append(caption("Kebutuhan persiapan implementasi", keep_next=True, label="Tabel"))
    out.append(table(
        ["Komponen", "Jumlah", "Spesifikasi / Peran"],
        [
            ["Instance EC2", "4", "t3.micro, Ubuntu 24.04 LTS: lb, web1, web2, db"],
            ["Webserver", "2", "Apache 2.4 + PHP 8.3 (mod_php), aplikasi LabKu"],
            ["Database server", "1", "MySQL 8.0, basis data labku"],
            ["Load balancer", "1", "Nginx (paket Ubuntu 24.04), reverse proxy round-robin"],
            ["Jaringan", "1", "VPC + subnet, security group per peran instance"],
            ["Repositori kode", "1", "GitHub arbilaksmana/tubes-komputasi-awan"],
        ],
        widths=[1.1, 0.5, 2.6],
    ))
    out.append(p(""))
    out.append(p(
        "Seluruh konfigurasi disimpan sebagai skrip pada folder deploy/ sehingga dapat "
        "dijalankan ulang pada instance baru. Skrip menerima alamat IP privat sebagai "
        "argumen sehingga aturan security group dan hak akses database dapat disesuaikan "
        "tanpa mengubah kode aplikasi."
    ))
    out.append(p(
        "Pembagian kontribusi setiap anggota kelompok pada pengerjaan tugas besar "
        "dirangkum pada Tabel I-2."
    ))
    out.append(caption("Kontribusi anggota kelompok", keep_next=True, label="Tabel"))
    out.append(table(
        ["NIM", "Nama", "Kontribusi"],
        [
            ["102022580052", "Muhammad Aqeel Jabbar",
             "Load balancer, konfigurasi webserver, penyusunan laporan"],
            ["102022580029", "Arbi Laksmana Putra Rosydin",
             "Database server, pengembangan website, pengujian"],
        ],
        widths=[1.0, 1.6, 2.4],
    ))
    out.append(p(""))

    # ---------------- BAB II ----------------
    out.append(p("ALUR RENCANA PROSES DAN PENGUJIAN", style="Heading1"))
    out.append(p(
        "Bab ini menguraikan urutan pengerjaan dari penyiapan instance hingga pengujian, "
        "beserta skenario pengujian yang menjadi dasar penilaian pada Bab IV."
    ))

    out.append(p("Alur Rencana Proses", style="Heading2"))
    out.append(p("Tahapan pengerjaan tugas besar dilakukan dengan urutan sebagai berikut:"))
    out.append(numbered([
        "Menyiapkan VPC, security group, dan empat instance EC2 (lb, web1, web2, db).",
        "Mengunggah repositori dan menjalankan deploy/setup-db.sh pada instance database.",
        "Menjalankan deploy/setup-web.sh pada Web-1 (INSTANCE_ID 1) dan Web-2 (INSTANCE_ID 2).",
        "Menjalankan deploy/setup-lb.sh pada instance load balancer.",
        "Memverifikasi konektivitas dari load balancer ke kedua webserver melalui health.php.",
        "Menjalankan pengujian fungsional login, registrasi, dan CRUD data.",
        "Menjalankan pengujian load balancing, failover, dan konsistensi sesi.",
        "Mencatat hasil pengujian dan menganalisisnya pada Bab IV.",
    ]))

    out.append(p("Rencana Pengujian", style="Heading2"))
    out.append(p(
        "Pengujian disusun untuk membuktikan ketiga materi wajib berjalan sesuai ketentuan. "
        "Skenario dan kriteria lulus setiap pengujian ditunjukkan pada Tabel II-1."
    ))
    out.append(caption("Rencana pengujian konfigurasi", keep_next=True, label="Tabel"))
    out.append(table(
        ["Kode", "Skenario", "Kriteria Lulus"],
        [
            ["T1", "Web-1 dan Web-2 diakses langsung melalui IP privatnya",
             "Kedua instance mengembalikan halaman LabKu dengan badge instance masing-masing"],
            ["T2", "health.php diakses melalui load balancer",
             "Respons memuat db: up dari instance yang melayani"],
            ["T3", "Enam request berurutan ke alamat load balancer",
             "Instance yang melayani bergantian 1, 2, 1, 2, 1, 2 (round-robin)"],
            ["T4", "Login dan CRUD data melalui alamat load balancer",
             "Data tersimpan pada database dan terbaca sama dari kedua instance"],
            ["T5", "Sesi login diuji melewati dua instance berbeda",
             "Pengguna tetap login pada instance mana pun"],
            ["T6", "Web-1 dihentikan, lalu request dikirim ke load balancer",
             "Respons tetap HTTP 200 dari Web-2"],
            ["T7", "Web-1 dinyalakan kembali",
             "Trafik kembali terbagi ke kedua instance"],
            ["T8", "Koneksi MySQL dari host yang tidak terdaftar",
             "Koneksi ditolak; akun aplikasi hanya berlaku untuk dua IP webserver"],
        ],
        widths=[0.45, 2.0, 2.6],
    ))
    out.append(p(""))

    # ---------------- BAB III ----------------
    out.append(p("KONFIGURASI DARI AWAL HINGGA SELESAI", style="Heading1"))
    out.append(p(
        "Bab ini mendokumentasikan konfigurasi setiap instance sesuai urutan pengerjaan. "
        "Seluruh perintah dijalankan pada Ubuntu 24.04 LTS dan menggunakan alamat IP privat "
        "VPC sebagai contoh."
    ))

    out.append(p("Penyiapan Instance dan Jaringan", style="Heading2"))
    out.append(p(
        "Empat instance EC2 dibuat pada subnet yang sama agar dapat saling berkomunikasi "
        "melalui alamat IP privat. Setiap peran memiliki security group tersendiri sehingga "
        "hanya port yang diperlukan yang terbuka."
    ))
    out.append(caption("Alokasi instance dan port", keep_next=True, label="Tabel"))
    out.append(table(
        ["Instance", "Peran", "Port yang dibuka"],
        [
            ["labku-lb", "Load balancer", "80 dari publik; 22 dari IP penguji"],
            ["labku-web1", "Webserver 1", "80 dari sg-lb; 22 dari IP penguji"],
            ["labku-web2", "Webserver 2", "80 dari sg-lb; 22 dari IP penguji"],
            ["labku-db", "Database server", "3306 dari sg-web1 dan sg-web2; 22 dari IP penguji"],
        ],
        widths=[0.9, 1.2, 2.6],
    ))
    out.append(p(""))
    out.append(bullets([
        "Security group load balancer hanya membuka port 80 ke publik; webserver dan database tidak memiliki jalur HTTP dari internet.",
        "Port 3306 hanya menerima koneksi dari dua IP privat webserver, dan MySQL diatur bind-address ke IP privat instance.",
        "Seluruh instance menggunakan SSH key pair; autentikasi password SSH dinonaktifkan.",
    ]))

    out.append(p("Konfigurasi Database Server", style="Heading2"))
    out.append(p(
        "Skrip setup-db.sh memasang MySQL, membatasi bind-address ke IP privat, memuat "
        "skema dan data awal, lalu membuat akun aplikasi yang hanya diizinkan dari dua IP "
        "webserver. Perintah dijalankan pada instance labku-db."
    ))
    out.append(code([
        "sudo bash deploy/setup-db.sh 172.31.10.11 172.31.10.12",
        "# Langkah di dalam skrip:",
        "#   apt-get install -y mysql-server",
        "#   bind-address = <IP_PRIVAT_DB>  pada /etc/mysql/mysql.conf.d/labku.cnf",
        "#   mysql < sql/schema.sql && mysql < sql/seed.sql",
        "#   CREATE USER 'labapp'@'<IP_WEB_1>'; CREATE USER 'labapp'@'<IP_WEB_2>';",
        "#   GRANT SELECT, INSERT, UPDATE, DELETE ON labku.* TO masing-masing akun",
    ]))
    out.append(p(
        "Basis data labku terdiri atas tabel users, anggota, alat, peminjaman, dan sessions. "
        "Tabel sessions menyimpan sesi login agar dapat dibaca oleh kedua webserver."
    ))
    out.append(code([
        "CREATE TABLE IF NOT EXISTS sessions (",
        "  id         VARCHAR(128) NOT NULL PRIMARY KEY,",
        "  data       MEDIUMTEXT NOT NULL,",
        "  updated_at DATETIME NOT NULL",
        ") ENGINE=InnoDB;",
    ]))

    out.append(p("Konfigurasi Webserver", style="Heading2"))
    out.append(p(
        "Kedua instance webserver menjalankan konfigurasi yang sama; perbedaannya hanya "
        "pada nilai INSTANCE_ID. Skrip setup-web.sh memasang Apache dan PHP, menyalin "
        "aplikasi ke /var/www/html, lalu menulis konfigurasi virtual host berisi koneksi "
        "database dan nomor instance."
    ))
    out.append(code([
        "# Web-1",
        "sudo bash deploy/setup-web.sh 172.31.10.20 1",
        "# Web-2",
        "sudo bash deploy/setup-web.sh 172.31.10.20 2",
        "",
        "# /etc/apache2/sites-available/000-default.conf",
        "<VirtualHost *:80>",
        "    DocumentRoot /var/www/html",
        "    SetEnv DB_HOST 172.31.10.20",
        "    SetEnv DB_NAME labku",
        "    SetEnv DB_USER labapp",
        "    SetEnv DB_PASS <password aplikasi>",
        "    SetEnv INSTANCE_ID 1",
        "    <Directory /var/www/html>",
        "        AllowOverride None",
        "        Require all granted",
        "    </Directory>",
        "</VirtualHost>",
    ]))

    out.append(p("Konfigurasi Load Balancer", style="Heading2"))
    out.append(p(
        "Load balancer menggunakan Nginx dengan upstream berisi dua alamat IP privat "
        "webserver. Skrip setup-lb.sh memasang Nginx, menulis konfigurasi berikut, lalu "
        "mengatur worker_processes menjadi 1 agar pembagian round-robin bergantian sejak "
        "request pertama."
    ))
    out.append(code([
        "upstream labku_web {",
        "    server 172.31.10.11:80 max_fails=2 fail_timeout=5s;",
        "    server 172.31.10.12:80 max_fails=2 fail_timeout=5s;",
        "}",
        "",
        "server {",
        "    listen 80 default_server;",
        "    server_name _;",
        "    location / {",
        "        proxy_pass http://labku_web;",
        "        proxy_set_header Host $host;",
        "        proxy_set_header X-Real-IP $remote_addr;",
        "        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;",
        "        proxy_next_upstream error timeout http_502 http_503 http_504;",
        "        proxy_connect_timeout 3s;",
        "        proxy_read_timeout 15s;",
        "    }",
        "}",
    ]))
    out.append(p(
        "Parameter max_fails dan fail_timeout menyebabkan instance yang gagal dianggap "
        "tidak tersedia sementara sehingga request berikutnya dialihkan ke instance lain."
    ))

    out.append(p("Konfigurasi Aplikasi", style="Heading2"))
    out.append(p(
        "Aplikasi LabKu ditulis dengan PHP native dan PDO tanpa framework. Konfigurasi "
        "dibaca dari environment yang disetel pada virtual host, sedangkan seluruh query "
        "menggunakan prepared statement. Fitur utama aplikasi dirangkum berikut."
    ))
    out.append(bullets([
        "Autentikasi: login, registrasi akun pengguna baru dengan password_hash (bcrypt), dan logout.",
        "Data alat: tambah, ubah, hapus, dan pencarian alat laboratorium.",
        "Peminjaman: pengajuan, persetujuan, penolakan, dan pengembalian alat.",
        "Penanda instance: badge INSTANCE 1/2 pada header dan keterangan Web-N pada footer.",
    ]))

    out.append(p("Keamanan dan Operasional", style="Heading2"))
    out.append(p(
        "Konfigurasi keamanan diterapkan pada lapisan jaringan, database, dan aplikasi "
        "agar setiap komponen hanya dapat diakses sesuai perannya."
    ))
    out.append(bullets([
        "Password pengguna disimpan sebagai hash bcrypt; seluruh query memakai prepared statement untuk mencegah SQL injection.",
        "Akun database aplikasi bersifat least privilege: hanya SELECT, INSERT, UPDATE, dan DELETE pada basis data labku.",
        "Sesi disimpan pada tabel sessions sehingga logout dan perubahan data berlaku konsisten di semua instance.",
        "Skrip deployment dapat dijalankan ulang (idempoten) tanpa menghapus data yang sudah ada.",
    ]))

    # ---------------- BAB IV ----------------
    out.append(p("HASIL DAN ANALISIS PENGUJIAN", style="Heading1"))
    out.append(p(
        "Bab ini menyajikan hasil pengujian sesuai skenario pada Tabel II-1 beserta "
        "analisisnya terhadap ketentuan tugas besar."
    ))

    out.append(p("Hasil Pengujian", style="Heading2"))
    out.append(p(
        "Pengujian dijalankan pada lingkungan uji lokal yang setara (Nginx 1.27 pada Docker, "
        "PHP 8.3, MySQL 8.0) sebelum deployment ke EC2. Hasil dirangkum pada Tabel IV-1. "
        "Pembatasan host database (T8) hanya diterapkan oleh setup-db.sh pada EC2, sehingga "
        "belum diuji di lingkungan lokal; angka dan alamat IP instance EC2 diisi setelah "
        "deployment selesai."
    ))
    out.append(caption("Hasil pengujian konfigurasi", keep_next=True, label="Tabel"))
    out.append(table(
        ["Kode", "Hasil", "Status"],
        [
            ["T1", "Web-1 menampilkan badge INSTANCE 1 dan Web-2 INSTANCE 2", "Lulus"],
            ["T2", "health.php mengembalikan instance 1 atau 2 dengan db: up", "Lulus"],
            ["T3", "Enam request berurutan dilayani instance 1, 2, 1, 2, 1, 2", "Lulus"],
            ["T4", "Data yang ditambahkan melalui satu instance terbaca dari instance lain", "Lulus"],
            ["T5", "Pengguna tetap login meskipun request dilayani instance berbeda", "Lulus"],
            ["T6", "HTTP 200 dari Web-2 selama Web-1 dihentikan", "Lulus"],
            ["T7", "Setelah Web-1 aktif kembali, trafik terbagi lagi 1:1", "Lulus"],
            ["T8", "Pembatasan host MySQL diterapkan oleh setup-db.sh di EC2; belum diuji pada lingkungan uji lokal", "Belum diuji"],
        ],
        widths=[0.45, 3.2, 0.7],
    ))
    out.append(p(""))

    out.append(p("Analisis Load Balancing", style="Heading2"))
    out.append(p(
        "Enam request berturut-turut ke alamat load balancer menghasilkan urutan instance "
        "1, 2, 1, 2, 1, 2 seperti ditunjukkan pada Tabel IV-2. Pola tersebut menunjukkan "
        "algoritma round-robin bekerja sesuai konfigurasi karena kedua upstream memiliki "
        "bobot yang sama."
    ))
    out.append(caption("Urutan instance per request", keep_next=True, label="Tabel"))
    out.append(table(
        ["Request ke-", "Instance yang melayani"],
        [[str(i), "Web-1" if i % 2 else "Web-2"] for i in range(1, 7)],
        widths=[1.0, 2.0],
    ))
    out.append(p(""))
    out.append(p(
        "Distribusi trafik merata 3:3 pada enam request. Waktu respons kedua instance "
        "setara karena spesifikasi dan konfigurasinya identik."
    ))

    out.append(p("Analisis Failover", style="Heading2"))
    out.append(p(
        "Ketika Web-1 dihentikan, Nginx menandai upstream tersebut gagal setelah max_fails "
        "terlampaui dan mengalihkan seluruh request ke Web-2. Pengujian T6 mengembalikan "
        "HTTP 200 dengan badge INSTANCE 2 sehingga pengguna tidak melihat error. Setelah "
        "Web-1 diaktifkan kembali, pengujian T7 menunjukkan trafik terbagi seimbang lagi."
    ))
    out.append(p(
        "Konfigurasi proxy_next_upstream error timeout http_502 http_503 http_504 "
        "memastikan request yang gagal pada satu instance dicoba ulang ke instance lain "
        "dalam permintaan yang sama."
    ))

    out.append(p("Analisis Konsistensi Data dan Sesi", style="Heading2"))
    out.append(p(
        "Karena kedua webserver memakai satu database terpusat, seluruh perubahan data "
        "langsung terlihat dari instance mana pun. Sesi login disimpan pada tabel sessions "
        "di database sehingga cookie session_id tetap dikenali setelah request berpindah "
        "instance. Dengan demikian load balancer tidak memerlukan sticky session."
    ))

    out.append(p("Pembahasan", style="Heading2"))
    out.append(p(
        "Konfigurasi memenuhi ketentuan teknis tugas besar: webserver berjalan pada dua "
        "instance terpisah, database pada instance tersendiri, dan load balancer membagi "
        "trafik ke dua jalur dengan failover otomatis. Penanda INSTANCE 1/2 pada antarmuka "
        "memudahkan pembuktian pembagian trafik saat demonstrasi."
    ))
    out.append(p(
        "Keterbatasan konfigurasi saat ini: belum menerapkan HTTPS, load balancer masih "
        "menjadi satu titik kegagalan pada tingkat infrastruktur, dan pengujian beban "
        "besar belum dilakukan."
    ))

    # ---------------- BAB V ----------------
    out.append(p("KESIMPULAN", style="Heading1"))
    out.append(p(
        "Bab ini merangkum hasil implementasi tugas besar dan memberikan saran untuk "
        "pengembangan selanjutnya."
    ))

    out.append(p("Kesimpulan", style="Heading2"))
    out.append(p("Berdasarkan implementasi dan pengujian yang telah dilakukan:"))
    out.append(numbered([
        "Webserver on instance diimplementasikan pada dua instance EC2 (Apache 2.4 + PHP 8.3) yang melayani aplikasi LabKu.",
        "Database server on instance berupa MySQL 8.0 terpusat yang hanya dapat diakses oleh kedua webserver; seluruh data termasuk sesi login disimpan di sana.",
        "Load balancer Nginx membagi trafik round-robin ke dua jalur instance (urutan 1, 2, 1, 2, 1, 2) dan tetap melayani HTTP 200 saat salah satu instance dihentikan.",
        "Aplikasi memenuhi ketentuan fitur CRUD, login, pendaftaran pengguna, dan menampilkan data anggota kelompok dari database.",
    ]))

    out.append(p("Saran", style="Heading2"))
    out.append(p("Beberapa pengembangan yang dapat dilakukan selanjutnya:"))
    out.append(bullets([
        "Menambahkan HTTPS (TLS) pada load balancer dan mengalihkan seluruh trafik HTTP ke HTTPS.",
        "Menambahkan health check aktif serta mempertimbangkan lebih dari satu load balancer agar tidak ada single point of failure.",
        "Melakukan pengujian beban (misalnya dengan Apache JMeter) untuk mengukur throughput dan latensi sistem.",
    ]))

    # ---------------- Daftar Pustaka ----------------
    out.append(p("DAFTAR PUSTAKA", style="HeadingNonBab"))
    refs = [
        "Amazon Web Services. (2024). **Amazon EC2 user guide**. https://docs.aws.amazon.com/ec2/",
        "Fielding, R. T. (2000). **Architectural styles and the design of network-based software architectures** (Disertasi doktoral). University of California, Irvine.",
        "NGINX. (2024). **NGINX reverse proxy guide**. https://docs.nginx.com/nginx/admin-guide/web-server/reverse-proxy/",
        "Oracle. (2024). **MySQL 8.0 reference manual**. https://dev.mysql.com/doc/refman/8.0/en/",
        "The PHP Group. (2024). **PHP manual**. https://www.php.net/manual/en/",
    ]
    for r in refs:
        out.append(p(
            r,
            style="RefEntry",
            extra_ppr='<w:spacing w:before="0" w:after="120" w:line="240" w:lineRule="auto"/><w:ind w:left="720" w:hanging="720"/><w:jc w:val="left"/>',
        ))

    out.append(sect_pr(3))
    return "".join(out)


# --------------------------------------------------------------------------- #
# Part XML statis
# --------------------------------------------------------------------------- #
def styles_xml() -> str:
    return f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="{W}">
<w:docDefaults>
  <w:rPrDefault><w:rPr>
    <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman" w:eastAsia="Times New Roman"/>
    <w:sz w:val="24"/><w:szCs w:val="24"/><w:lang w:val="id-ID" w:eastAsia="en-US" w:bidi="ar-SA"/>
  </w:rPr></w:rPrDefault>
  <w:pPrDefault><w:pPr>
    <w:spacing w:before="0" w:after="160" w:line="360" w:lineRule="auto"/>
  </w:pPr></w:pPrDefault>
</w:docDefaults>

<w:style w:type="paragraph" w:default="1" w:styleId="Normal">
  <w:name w:val="Normal"/><w:qFormat/>
  <w:pPr><w:spacing w:before="0" w:after="160" w:line="360" w:lineRule="auto"/><w:jc w:val="both"/></w:pPr>
  <w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr>
</w:style>

<w:style w:type="paragraph" w:styleId="Heading1">
  <w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:uiPriority w:val="9"/><w:qFormat/>
  <w:pPr>
    <w:keepNext/><w:keepLines/><w:pageBreakBefore/>
    <w:numPr><w:ilvl w:val="0"/><w:numId w:val="{HEADING_NUMID}"/></w:numPr>
    <w:spacing w:before="120" w:after="240" w:line="360" w:lineRule="auto"/>
    <w:jc w:val="center"/><w:outlineLvl w:val="0"/>
  </w:pPr>
  <w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/><w:b/><w:bCs/><w:caps/><w:kern w:val="32"/><w:sz w:val="28"/><w:szCs w:val="32"/></w:rPr>
</w:style>

<w:style w:type="paragraph" w:styleId="Heading2">
  <w:name w:val="heading 2"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:uiPriority w:val="9"/><w:qFormat/>
  <w:pPr>
    <w:keepNext/><w:keepLines/>
    <w:numPr><w:ilvl w:val="1"/><w:numId w:val="{HEADING_NUMID}"/></w:numPr>
    <w:spacing w:before="240" w:after="120" w:line="320" w:lineRule="atLeast"/>
    <w:outlineLvl w:val="1"/>
  </w:pPr>
  <w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/><w:b/><w:bCs/><w:sz w:val="24"/><w:szCs w:val="28"/></w:rPr>
</w:style>

<w:style w:type="paragraph" w:styleId="Heading3">
  <w:name w:val="heading 3"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:uiPriority w:val="9"/><w:qFormat/>
  <w:pPr>
    <w:keepNext/><w:keepLines/>
    <w:numPr><w:ilvl w:val="2"/><w:numId w:val="{HEADING_NUMID}"/></w:numPr>
    <w:spacing w:before="240" w:after="120" w:line="320" w:lineRule="atLeast"/>
    <w:outlineLvl w:val="2"/>
  </w:pPr>
  <w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/><w:b/><w:bCs/><w:sz w:val="24"/><w:szCs w:val="26"/></w:rPr>
</w:style>

<w:style w:type="paragraph" w:styleId="HeadingNonBab">
  <w:name w:val="heading non bab"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/>
  <w:pPr>
    <w:keepNext/><w:keepLines/><w:pageBreakBefore/>
    <w:spacing w:before="0" w:after="240" w:line="360" w:lineRule="auto"/>
    <w:jc w:val="center"/><w:outlineLvl w:val="0"/>
  </w:pPr>
  <w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/><w:b/><w:bCs/><w:sz w:val="28"/><w:szCs w:val="28"/></w:rPr>
</w:style>

<w:style w:type="paragraph" w:styleId="FrontTitle">
  <w:name w:val="Front Title"/><w:basedOn w:val="Normal"/><w:qFormat/>
  <w:pPr>
    <w:keepNext/><w:spacing w:before="0" w:after="240" w:line="360" w:lineRule="auto"/><w:jc w:val="center"/>
  </w:pPr>
  <w:rPr><w:b/><w:bCs/><w:sz w:val="28"/><w:szCs w:val="28"/></w:rPr>
</w:style>

<w:style w:type="paragraph" w:styleId="CoverKicker">
  <w:name w:val="Cover Kicker"/><w:basedOn w:val="Normal"/><w:qFormat/>
  <w:pPr><w:keepNext/><w:spacing w:before="0" w:after="0" w:line="360" w:lineRule="auto"/><w:jc w:val="center"/></w:pPr>
  <w:rPr><w:b/><w:bCs/><w:sz w:val="28"/><w:szCs w:val="28"/></w:rPr>
</w:style>

<w:style w:type="paragraph" w:styleId="CoverTitle">
  <w:name w:val="Cover Title"/><w:basedOn w:val="Normal"/><w:qFormat/>
  <w:pPr><w:keepNext/><w:spacing w:before="0" w:after="0" w:line="360" w:lineRule="auto"/><w:jc w:val="center"/></w:pPr>
  <w:rPr><w:b/><w:bCs/><w:sz w:val="32"/><w:szCs w:val="32"/></w:rPr>
</w:style>

<w:style w:type="paragraph" w:styleId="CoverText">
  <w:name w:val="Cover Text"/><w:basedOn w:val="Normal"/><w:qFormat/>
  <w:pPr><w:spacing w:before="0" w:after="160" w:line="360" w:lineRule="auto"/><w:jc w:val="center"/></w:pPr>
  <w:rPr><w:b/><w:bCs/><w:sz w:val="28"/><w:szCs w:val="28"/></w:rPr>
</w:style>

<w:style w:type="paragraph" w:styleId="CoverName">
  <w:name w:val="Cover Name"/><w:basedOn w:val="Normal"/><w:qFormat/>
  <w:pPr><w:spacing w:before="0" w:after="160" w:line="360" w:lineRule="auto"/><w:jc w:val="center"/></w:pPr>
  <w:rPr><w:b/><w:bCs/><w:sz w:val="36"/><w:szCs w:val="32"/></w:rPr>
</w:style>

<w:style w:type="paragraph" w:styleId="CoverGap">
  <w:name w:val="Cover Gap"/><w:basedOn w:val="Normal"/>
  <w:pPr><w:spacing w:before="0" w:after="0" w:line="360" w:lineRule="auto"/></w:pPr>
</w:style>

<w:style w:type="paragraph" w:styleId="Caption">
  <w:name w:val="caption"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:uiPriority w:val="35"/><w:qFormat/>
  <w:pPr>
    <w:keepLines/><w:spacing w:before="60" w:after="0" w:line="240" w:lineRule="auto"/><w:jc w:val="center"/>
  </w:pPr>
  <w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/><w:sz w:val="24"/><w:szCs w:val="20"/></w:rPr>
</w:style>

<w:style w:type="paragraph" w:styleId="TableText">
  <w:name w:val="Table Text"/><w:basedOn w:val="Normal"/>
  <w:pPr>
    <w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/>
  </w:pPr>
  <w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/><w:sz w:val="20"/><w:szCs w:val="20"/><w:lang w:val="id-ID"/></w:rPr>
</w:style>

<w:style w:type="table" w:styleId="TableGrid">
  <w:name w:val="Table Grid"/><w:basedOn w:val="TableNormal"/><w:uiPriority w:val="39"/>
  <w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr>
  <w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/><w:sz w:val="20"/><w:szCs w:val="20"/></w:rPr>
  <w:tblPr>
    <w:tblBorders>
      <w:top w:val="single" w:sz="4" w:space="0" w:color="auto"/>
      <w:left w:val="single" w:sz="4" w:space="0" w:color="auto"/>
      <w:bottom w:val="single" w:sz="4" w:space="0" w:color="auto"/>
      <w:right w:val="single" w:sz="4" w:space="0" w:color="auto"/>
      <w:insideH w:val="single" w:sz="4" w:space="0" w:color="auto"/>
      <w:insideV w:val="single" w:sz="4" w:space="0" w:color="auto"/>
    </w:tblBorders>
  </w:tblPr>
</w:style>

<w:style w:type="table" w:default="1" w:styleId="TableNormal">
  <w:name w:val="Normal Table"/><w:uiPriority w:val="99"/><w:semiHidden/><w:unhideWhenUsed/>
  <w:tblPr>
    <w:tblInd w:w="0" w:type="dxa"/>
    <w:tblCellMar>
      <w:top w:w="0" w:type="dxa"/><w:left w:w="108" w:type="dxa"/>
      <w:bottom w:w="0" w:type="dxa"/><w:right w:w="108" w:type="dxa"/>
    </w:tblCellMar>
  </w:tblPr>
</w:style>

<w:style w:type="paragraph" w:styleId="TOC1">
  <w:name w:val="toc 1"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:uiPriority w:val="39"/><w:unhideWhenUsed/>
  <w:pPr><w:spacing w:after="100" w:line="240" w:lineRule="auto"/><w:jc w:val="left"/></w:pPr>
</w:style>

<w:style w:type="paragraph" w:styleId="TOC2">
  <w:name w:val="toc 2"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:uiPriority w:val="39"/><w:unhideWhenUsed/>
  <w:pPr><w:spacing w:after="100" w:line="240" w:lineRule="auto"/><w:ind w:left="220"/><w:jc w:val="left"/></w:pPr>
</w:style>

<w:style w:type="paragraph" w:styleId="TOC3">
  <w:name w:val="toc 3"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:uiPriority w:val="39"/><w:unhideWhenUsed/>
  <w:pPr><w:spacing w:after="100" w:line="240" w:lineRule="auto"/><w:ind w:left="440"/><w:jc w:val="left"/></w:pPr>
</w:style>

<w:style w:type="paragraph" w:styleId="TableofFigures">
  <w:name w:val="table of figures"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:uiPriority w:val="99"/><w:unhideWhenUsed/>
  <w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/><w:jc w:val="left"/></w:pPr>
</w:style>

<w:style w:type="paragraph" w:styleId="Placeholder">
  <w:name w:val="Figure Placeholder"/><w:basedOn w:val="Normal"/>
  <w:pPr><w:keepNext/><w:spacing w:before="120" w:after="0"/><w:jc w:val="center"/></w:pPr>
  <w:rPr><w:i/><w:iCs/><w:color w:val="595959"/><w:sz w:val="22"/><w:szCs w:val="22"/></w:rPr>
</w:style>

<w:style w:type="paragraph" w:styleId="Kode">
  <w:name w:val="Kode"/><w:basedOn w:val="Normal"/>
  <w:pPr>
    <w:keepLines/>
    <w:shd w:val="clear" w:color="auto" w:fill="F2F2F2"/>
    <w:spacing w:before="80" w:after="160" w:line="240" w:lineRule="auto"/>
    <w:ind w:left="227" w:right="0"/>
    <w:jc w:val="left"/>
  </w:pPr>
  <w:rPr><w:rFonts w:ascii="Consolas" w:hAnsi="Consolas" w:cs="Consolas"/><w:sz w:val="18"/><w:szCs w:val="18"/></w:rPr>
</w:style>

<w:style w:type="paragraph" w:styleId="ListParagraph">
  <w:name w:val="List Paragraph"/><w:basedOn w:val="Normal"/><w:qFormat/>
  <w:pPr><w:spacing w:before="0" w:after="80" w:line="360" w:lineRule="auto"/><w:jc w:val="both"/></w:pPr>
</w:style>

<w:style w:type="paragraph" w:styleId="RefEntry">
  <w:name w:val="Reference Entry"/><w:basedOn w:val="Normal"/>
  <w:pPr><w:spacing w:before="0" w:after="120" w:line="240" w:lineRule="auto"/><w:ind w:left="720" w:hanging="720"/><w:jc w:val="left"/></w:pPr>
</w:style>

<w:style w:type="paragraph" w:styleId="TOCPlaceholder">
  <w:name w:val="TOC Placeholder"/><w:basedOn w:val="Normal"/>
  <w:pPr><w:spacing w:before="0" w:after="120" w:line="360" w:lineRule="auto"/><w:jc w:val="left"/></w:pPr>
</w:style>

<w:style w:type="paragraph" w:styleId="Footer">
  <w:name w:val="footer"/><w:basedOn w:val="Normal"/>
  <w:pPr><w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/><w:jc w:val="center"/></w:pPr>
  <w:rPr><w:sz w:val="20"/><w:szCs w:val="20"/></w:rPr>
</w:style>
</w:styles>'''


def numbering_xml() -> str:
    bullet_levels = {
        0: ("\uf0b7", "Symbol"),
        1: ("o", "Courier New"),
        2: ("\uf0a7", "Wingdings"),
    }

    def bullet_lvl(ilvl: int) -> str:
        glyph, font = bullet_levels[ilvl]
        left = 720 + ilvl * 720
        return (
            f'<w:lvl w:ilvl="{ilvl}"><w:start w:val="1"/><w:numFmt w:val="bullet"/>'
            f'<w:lvlText w:val="{glyph}"/><w:lvlJc w:val="left"/>'
            f'<w:pPr><w:ind w:left="{left}" w:hanging="360"/></w:pPr>'
            f'<w:rPr><w:rFonts w:ascii="{font}" w:hAnsi="{font}" w:hint="default"/></w:rPr></w:lvl>'
        )

    def decimal_lvl(ilvl: int) -> str:
        fmt, txt, left = [
            ("decimal", "%1.", 720),
            ("lowerLetter", "%2.", 1440),
            ("lowerRoman", "%3.", 2160),
        ][ilvl]
        return (
            f'<w:lvl w:ilvl="{ilvl}"><w:start w:val="1"/><w:numFmt w:val="{fmt}"/>'
            f'<w:lvlText w:val="{txt}"/><w:lvlJc w:val="left"/>'
            f'<w:pPr><w:ind w:left="{left}" w:hanging="360"/></w:pPr></w:lvl>'
        )

    bullets = "".join(bullet_lvl(i) for i in range(3))
    numbers = "".join(decimal_lvl(i) for i in range(3))
    # Penomoran bab/subbab mengikuti template: "Bab I", "I.1", "I.1.1".
    chapter = (
        '<w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="upperRoman"/>'
        '<w:pStyle w:val="Heading1"/><w:lvlText w:val="Bab %1"/><w:lvlJc w:val="center"/>'
        '<w:pPr><w:ind w:left="0" w:firstLine="0"/></w:pPr></w:lvl>'
        '<w:lvl w:ilvl="1"><w:start w:val="1"/><w:numFmt w:val="decimal"/>'
        '<w:pStyle w:val="Heading2"/><w:lvlText w:val="%1.%2"/><w:lvlJc w:val="left"/>'
        '<w:pPr><w:ind w:left="0" w:firstLine="0"/></w:pPr></w:lvl>'
        '<w:lvl w:ilvl="2"><w:start w:val="1"/><w:numFmt w:val="decimal"/>'
        '<w:lvlText w:val="%1.%2.%3"/><w:lvlJc w:val="left"/>'
        '<w:pPr><w:ind w:left="0" w:firstLine="0"/></w:pPr></w:lvl>'
    )
    return f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:numbering xmlns:w="{W}">
  <w:abstractNum w:abstractNumId="0">
    <w:multiLevelType w:val="hybridMultilevel"/>
    {bullets}
  </w:abstractNum>
  <w:abstractNum w:abstractNumId="1">
    <w:multiLevelType w:val="hybridMultilevel"/>
    {numbers}
  </w:abstractNum>
  <w:abstractNum w:abstractNumId="2">
    <w:multiLevelType w:val="multilevel"/>
    {chapter}
  </w:abstractNum>
  <w:num w:numId="{BULLET_NUMID}"><w:abstractNumId w:val="0"/></w:num>
  <w:num w:numId="{ORDER_NUMID}"><w:abstractNumId w:val="1"/></w:num>
  <w:num w:numId="{HEADING_NUMID}"><w:abstractNumId w:val="2"/></w:num>
</w:numbering>'''


def settings_xml() -> str:
    return f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:settings xmlns:w="{W}">
  <w:zoom w:percent="100"/>
  <w:defaultTabStop w:val="708"/>
  <w:characterSpacingControl w:val="doNotCompress"/>
  <w:updateFields w:val="true"/>
  <w:compat>
    <w:compatSetting w:name="compatibilityMode" w:uri="http://schemas.microsoft.com/office/word" w:val="15"/>
  </w:compat>
</w:settings>'''


def footer_xml() -> str:
    page = field("PAGE", "1")
    return (
        f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        f'<w:ftr xmlns:w="{W}"><w:p><w:pPr><w:pStyle w:val="Footer"/></w:pPr>'
        f"{page}</w:p></w:ftr>"
    )


def content_types_xml() -> str:
    ct = "application/vnd.openxmlformats-officedocument.wordprocessingml"
    return f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="{ct}.document.main+xml"/>
  <Override PartName="/word/styles.xml" ContentType="{ct}.styles+xml"/>
  <Override PartName="/word/numbering.xml" ContentType="{ct}.numbering+xml"/>
  <Override PartName="/word/settings.xml" ContentType="{ct}.settings+xml"/>
  <Override PartName="/word/footer1.xml" ContentType="{ct}.footer+xml"/>
  <Override PartName="/word/footer2.xml" ContentType="{ct}.footer+xml"/>
  <Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
  <Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>
</Types>'''


def root_rels_xml() -> str:
    return '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>
  <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>
</Relationships>'''


def document_rels_xml() -> str:
    rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    return f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="{rel}/styles" Target="styles.xml"/>
  <Relationship Id="rId2" Type="{rel}/numbering" Target="numbering.xml"/>
  <Relationship Id="rId3" Type="{rel}/settings" Target="settings.xml"/>
  <Relationship Id="rId4" Type="{rel}/footer" Target="footer1.xml"/>
  <Relationship Id="rId5" Type="{rel}/footer" Target="footer2.xml"/>
</Relationships>'''


def core_xml() -> str:
    return '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties"
 xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/"
 xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <dc:title>Laporan Tugas Besar Komputasi Awan - LabKu</dc:title>
  <dc:creator>Muhammad Aqeel Jabbar; Arbi Laksmana Putra Rosydin</dc:creator>
  <cp:lastModifiedBy>LabKu</cp:lastModifiedBy>
  <dcterms:created xsi:type="dcterms:W3CDTF">2026-12-22T00:00:00Z</dcterms:created>
  <dcterms:modified xsi:type="dcterms:W3CDTF">2026-12-22T00:00:00Z</dcterms:modified>
</cp:coreProperties>'''


def app_xml() -> str:
    return '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">
  <Application>Python OOXML</Application>
</Properties>'''


def document_xml() -> str:
    return (
        f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        f'<w:document xmlns:w="{W}" xmlns:r="{R}"><w:body>{build_body()}</w:body></w:document>'
    )


def main() -> None:
    parts = {
        "[Content_Types].xml": content_types_xml(),
        "_rels/.rels": root_rels_xml(),
        "word/document.xml": document_xml(),
        "word/styles.xml": styles_xml(),
        "word/numbering.xml": numbering_xml(),
        "word/settings.xml": settings_xml(),
        "word/footer1.xml": footer_xml(),
        "word/footer2.xml": footer_xml(),
        "word/_rels/document.xml.rels": document_rels_xml(),
        "docProps/core.xml": core_xml(),
        "docProps/app.xml": app_xml(),
    }
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in parts.items():
            z.writestr(name, data.encode("utf-8"))
    print(f"OK: {OUT} ({os.path.getsize(OUT)} bytes)")


if __name__ == "__main__":
    main()
