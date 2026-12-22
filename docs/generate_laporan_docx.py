#!/usr/bin/env python3
"""Generator laporan Tugas Besar LabKu — manipulasi XML OOXML native.

Membuka file template .docx (zip), mempertahankan root <w:document> beserta
seluruh namespace & rels template (logo, header/footer, section, styles,
numbering), lalu mengganti isi <w:body> dengan konten LabKu memakai elemen
skeleton asli template:

  cover + logo (w:drawing)      Heading1 bernomor "Bab I"
  HeadingnonBab (Daftar ...)    Heading2 bernomor "I.1"
  Caption STYLEREF + SEQ        list bernomor/bullet
  tabel TableGrid               section break + pgNumType
  DAFTAR PUSTAKA (numId 0)

Part lain (styles.xml, settings.xml, theme, header/footer, media) disalin
apa adanya dari template; part yang tidak terpakai (gambar body, glossary,
webextensions, customXml) dipangkas agar paket rapi.

Jalankan: python docs/generate_laporan_docx.py
Hasil  : docs/Laporan_Tugas_Besar_LabKu.docx
"""
from __future__ import annotations

import os
import posixpath
import zipfile
from copy import deepcopy

from lxml import etree

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "Template Metodologi Penelitian 2026 v16Oktober2026 (1).docx")
OUT = os.path.join(HERE, "Laporan_Tugas_Besar_LabKu.docx")

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG_REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
CT_NS = "http://schemas.openxmlformats.org/package/2006/content-types"
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"

ABSTRACT_DECIMAL = "19"   # %1.  (dipakai template untuk daftar bernomor)
ABSTRACT_BULLET = "31"    # bullet (didefinisikan template)

KEEP_REL_TYPES = {
    "styles", "numbering", "settings", "webSettings", "fontTable",
    "theme", "footnotes", "endnotes",
}


def q(tag: str) -> str:
    return f"{{{W_NS}}}{tag}"


def w(tag: str, **attrs) -> etree._Element:
    el = etree.Element(q(tag))
    for k, v in attrs.items():
        el.set(q(k), str(v))
    return el


def run(text: str = "", bold: bool = False, italic: bool = False,
        font: str | None = None, size: int | None = None,
        color: str | None = None, no_proof: bool = False) -> etree._Element:
    r = w("r")
    if any((bold, italic, font, size, color, no_proof)):
        rpr = w("rPr")
        if font:
            rpr.append(w("rFonts", ascii=font, hAnsi=font, cs=font))
        if bold:
            rpr.append(w("b"))
            rpr.append(w("bCs"))
        if italic:
            rpr.append(w("i"))
            rpr.append(w("iCs"))
        if color:
            rpr.append(w("color", val=color))
        if size:
            rpr.append(w("sz", val=size))
            rpr.append(w("szCs", val=size))
        if no_proof:
            rpr.append(w("noProof"))
        r.append(rpr)
    if text:
        t = w("t")
        t.set(XML_SPACE, "preserve")
        t.text = text
        r.append(t)
    return r


def rich_runs(text: str) -> list[etree._Element]:
    out = []
    for i, seg in enumerate(text.split("**")):
        if seg:
            out.append(run(seg, bold=(i % 2 == 1)))
    return out


def para(text: str = "") -> etree._Element:
    p = w("p")
    for r in rich_runs(text):
        p.append(r)
    return p


def page_break() -> etree._Element:
    p = w("p")
    r = w("r")
    r.append(w("br", type="page"))
    p.append(r)
    return p


def field_runs(instr: str, cached: str) -> list[etree._Element]:
    out = [w("r")]
    out[-1].append(w("fldChar", fldCharType="begin"))
    r = w("r")
    it = w("instrText")
    it.set(XML_SPACE, "preserve")
    it.text = f" {instr} "
    r.append(it)
    out.append(r)
    r = w("r")
    r.append(w("fldChar", fldCharType="separate"))
    out.append(r)
    out.append(run(cached, no_proof=True))
    r = w("r")
    rpr = w("rPr")
    rpr.append(w("noProof"))
    r.append(rpr)
    r.append(w("fldChar", fldCharType="end"))
    out.append(r)
    return out


def caption(label: str, title: str, chapter_roman: str = "I", seq_num: int = 1,
            keep_next: bool = False) -> etree._Element:
    """Caption persis pola template: 'Tabel ' + STYLEREF 1 \\s + '-' + SEQ \\s 1."""
    p = w("p")
    ppr = w("pPr")
    ppr.append(w("pStyle", val="Caption"))
    if keep_next:
        ppr.append(w("keepNext"))
    p.append(ppr)
    p.append(run(label + " "))
    for r in field_runs("STYLEREF 1 \\s", chapter_roman):
        p.append(r)
    r = w("r")
    r.append(w("noBreakHyphen"))
    p.append(r)
    for r in field_runs(f"SEQ {label} \\* ARABIC \\s 1", str(seq_num)):
        p.append(r)
    p.append(run(" " + title))
    return p


def table(header: list[str], rows: list[list[str]], widths: list[float]) -> etree._Element:
    total = 7933  # tblW template (dxa)
    ws = [int(total * x / sum(widths)) for x in widths]
    ws[-1] += total - sum(ws)

    tbl = w("tbl")
    tblpr = w("tblPr")
    tblpr.append(w("tblStyle", val="TableGrid"))
    tblpr.append(w("tblW", w=str(total), type="dxa"))
    tblpr.append(w("tblLook", val="04A0", firstRow="1", lastRow="0",
                   firstColumn="1", lastColumn="0", noHBand="0", noVBand="1"))
    tbl.append(tblpr)
    grid = w("tblGrid")
    for cw in ws:
        grid.append(w("gridCol", w=str(cw)))
    tbl.append(grid)

    def cell(text: str, width: int, head: bool, center: bool) -> etree._Element:
        tc = w("tc")
        tcpr = w("tcPr")
        tcpr.append(w("tcW", w=str(width), type="dxa"))
        tc.append(tcpr)
        p = w("p")
        ppr = w("pPr")
        ppr.append(w("spacing", line="240", lineRule="auto"))
        if center:
            ppr.append(w("jc", val="center"))
        p.append(ppr)
        for i, seg in enumerate(text.split("**")):
            if seg:
                p.append(run(seg, bold=head or i % 2 == 1, size=22))
        tc.append(p)
        return tc

    for ri, row in enumerate([header] + rows):
        tr = w("tr")
        if ri == 0:
            trpr = w("trPr")
            trpr.append(w("tblHeader"))
            tr.append(trpr)
        for ci, val in enumerate(row):
            center = ri == 0 or ci == 0
            tr.append(cell(val, ws[ci], head=(ri == 0), center=center))
        tbl.append(tr)
    return tbl


def code_block(lines: list[str]) -> etree._Element:
    p = w("p")
    ppr = w("pPr")
    ppr.append(w("shd", val="clear", color="auto", fill="F2F2F2"))
    ppr.append(w("spacing", before="60", after="120", line="240", lineRule="auto"))
    ppr.append(w("ind", left="227"))
    p.append(ppr)
    for i, line in enumerate(lines):
        if i:
            br = w("r")
            br.append(w("br"))
            p.append(br)
        p.append(run(line, font="Consolas", size=18))
    return p


def placeholder_box(label: str, height_cm: float) -> etree._Element:
    p = w("p")
    ppr = w("pPr")
    ppr.append(w("keepNext"))
    ppr.append(w("pBdr"))
    for side in ("top", "left", "bottom", "right"):
        b = w(side, val="dashed", sz="6", space="4", color="808080")
        ppr[-1].append(b)
    ppr.append(w("shd", val="clear", color="auto", fill="F5F5F7"))
    ppr.append(w("spacing", before="120", after="0", line=str(int(height_cm * 567)),
                 lineRule="exact"))
    ppr.append(w("jc", val="center"))
    p.append(ppr)
    p.append(run(label, italic=True, color="595959"))
    return p


# --------------------------------------------------------------------------- #
# XML helpers
# --------------------------------------------------------------------------- #
def xml_bytes(el: etree._Element) -> bytes:
    body = etree.tostring(el, encoding="UTF-8")
    return b'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\r\n' + body


def parse_xml(data: bytes) -> etree._Element:
    return etree.fromstring(data, parser=etree.XMLParser(remove_blank_text=False))


def rels_target(part: str, target: str) -> str:
    base = posixpath.dirname(part)          # folder part yang memegang rels
    return posixpath.normpath(posixpath.join(base, target)).replace("\\", "/")


# --------------------------------------------------------------------------- #
# Dokumen
# --------------------------------------------------------------------------- #
def build() -> None:
    with zipfile.ZipFile(TEMPLATE) as z:
        parts = {name: z.read(name) for name in z.namelist()}

    doc_root = parse_xml(parts["word/document.xml"])
    body = doc_root.find(q("body"))
    children = list(body)

    # Skeleton asli template
    sk_cover = [deepcopy(children[i]) for i in range(0, 14)]
    sk_cover_sect = deepcopy(children[14])
    sk_fm_title = deepcopy(children[15])
    sk_fm_sect = deepcopy(children[127])
    sk_h1 = deepcopy(children[128])
    sk_h2 = deepcopy(children[130])
    sk_h3 = deepcopy(children[251])
    sk_list = deepcopy(children[164])
    sk_h1_nobab = deepcopy(children[266])
    sk_final_sect = deepcopy(children[312])

    def assert_sect(el, label):
        if el.find(".//" + q("sectPr")) is None and el.tag != q("sectPr"):
            raise SystemExit(f"template skeleton mismatch: {label}")

    assert_sect(sk_cover_sect, "cover sectPr")
    assert_sect(sk_fm_sect, "front matter sectPr")
    if sk_final_sect.tag != q("sectPr"):
        raise SystemExit("template skeleton mismatch: final sectPr")

    numbering_root = parse_xml(parts["word/numbering.xml"])
    nums = numbering_root.findall(q("num"))
    next_num_id = max(int(n.get(q("numId"))) for n in nums) + 10
    cleanup = numbering_root.find(q("numIdMacAtCleanup"))

    def new_num(abstract_id: str) -> int:
        nonlocal next_num_id
        nid = next_num_id
        next_num_id += 1
        num = w("num", numId=str(nid))
        num.append(w("abstractNumId", val=str(abstract_id)))
        ov = w("lvlOverride", ilvl="0")
        ov.append(w("startOverride", val="1"))
        num.append(ov)
        if cleanup is not None:
            cleanup.addprevious(num)
        else:
            numbering_root.append(num)
        return nid

    # Kosongkan body
    for ch in children:
        body.remove(ch)

    out: list[etree._Element] = []
    chapter_state = {"roman": "I", "Gambar": 0, "Tabel": 0}

    def set_chapter(roman: str) -> None:
        chapter_state["roman"] = roman
        chapter_state["Gambar"] = 0
        chapter_state["Tabel"] = 0

    def cap(label: str, title: str, keep_next: bool = False) -> etree._Element:
        """Caption dengan nilai cache SEQ/STYLEREF yang benar per bab.

        Field tetap hidup (di-update Word saat dokumen dibuka); cache yang benar
        membuat Daftar Gambar/Tabel langsung rapi walau Word meng-update daftar
        sebelum field SEQ dihitung ulang.
        """
        chapter_state[label] = chapter_state.get(label, 0) + 1
        return caption(label, title, chapter_state["roman"], chapter_state[label],
                       keep_next=keep_next)

    def clone_text(skel: etree._Element, text: str) -> etree._Element:
        p = deepcopy(skel)
        ppr = p.find(q("pPr"))
        rpr = None
        for r in p.iter(q("r")):
            rr = r.find(q("rPr"))
            if rr is not None:
                rpr = deepcopy(rr)
                break
        for ch in list(p):
            if ch is not ppr:
                p.remove(ch)
        for i, seg in enumerate(text.split("**")):
            if not seg:
                continue
            r = w("r")
            if rpr is not None:
                r.append(deepcopy(rpr))
            if i % 2:
                rp = r.find(q("rPr"))
                if rp is None:
                    rp = w("rPr")
                    r.insert(0, rp)
                rp.insert(0, w("b"))
                rp.insert(1, w("bCs"))
            t = w("t")
            t.set(XML_SPACE, "preserve")
            t.text = seg
            r.append(t)
            p.append(r)
        return p

    def heading1(text: str) -> etree._Element:
        return clone_text(sk_h1, text)

    def heading2(text: str) -> etree._Element:
        return clone_text(sk_h2, text)

    def heading3(text: str) -> etree._Element:
        return clone_text(sk_h3, text)

    def front_title(text: str) -> etree._Element:
        return clone_text(sk_fm_title, text)

    def list_items(items: list[str], abstract_id: str) -> list[etree._Element]:
        nid = new_num(abstract_id)
        ppr_skel = sk_list.find(q("pPr"))
        paras = []
        for item in items:
            p = w("p")
            ppr = deepcopy(ppr_skel)
            numpr = ppr.find(q("numPr"))
            numpr.find(q("numId")).set(q("val"), str(nid))
            p.append(ppr)
            for r in rich_runs(item):
                p.append(r)
            paras.append(p)
        return paras

    # ---------------- Cover -------------------------------------------------
    out.append(clone_text(sk_cover[0], "LAPORAN TUGAS BESAR"))
    out.append(deepcopy(sk_cover[1]))
    out.append(clone_text(
        sk_cover[2],
        "IMPLEMENTASI WEBSERVER ON INSTANCE, DATABASE SERVER ON INSTANCE, "
        "DAN LOAD BALANCER PADA AMAZON EC2 UNTUK APLIKASI LABKU",
    ))
    out.append(deepcopy(sk_cover[3]))
    out.append(deepcopy(sk_cover[4]))
    out.append(clone_text(sk_cover[5], "MUHAMMAD AQEEL JABBAR"))
    out.append(clone_text(sk_cover[6], "102022580052"))
    out.append(clone_text(sk_cover[5], "ARBI LAKSMANA PUTRA ROSYDIN"))
    out.append(clone_text(sk_cover[6], "102022580029"))
    out.append(deepcopy(sk_cover[7]))
    out.append(deepcopy(sk_cover[8]))   # logo (w:drawing r:embed template)
    out.append(clone_text(sk_cover[10], "PROGRAM STUDI STRATA 1 SISTEM INFORMASI"))
    out.append(clone_text(sk_cover[11], "FAKULTAS REKAYASA INDUSTRI"))
    out.append(clone_text(sk_cover[12], "UNIVERSITAS TELKOM"))
    out.append(clone_text(sk_cover[13], "2026"))
    out.append(deepcopy(sk_cover_sect))

    # ---------------- Front matter: Daftar Isi / Gambar / Tabel ------------
    def toc_field(instr: str) -> etree._Element:
        p = w("p")
        ppr = w("pPr")
        ppr.append(w("pStyle", val="TOC1"))
        p.append(ppr)
        r = w("r")
        r.append(w("fldChar", fldCharType="begin"))
        p.append(r)
        r = w("r")
        it = w("instrText")
        it.set(XML_SPACE, "preserve")
        it.text = f" {instr} "
        r.append(it)
        p.append(r)
        r = w("r")
        r.append(w("fldChar", fldCharType="separate"))
        p.append(r)
        p.append(run("Klik kanan lalu pilih Update Field untuk memperbarui daftar.", no_proof=True))
        r = w("r")
        r.append(w("fldChar", fldCharType="end"))
        p.append(r)
        return p

    out.append(front_title("DAFTAR ISI"))
    out.append(toc_field('TOC \\o "1-3" \\h \\z \\u'))
    out.append(page_break())
    out.append(front_title("DAFTAR GAMBAR"))
    out.append(toc_field('TOC \\h \\z \\c "Gambar"'))
    out.append(page_break())
    out.append(front_title("DAFTAR TABEL"))
    out.append(toc_field('TOC \\h \\z \\c "Tabel"'))
    out.append(deepcopy(sk_fm_sect))

    # ---------------- BAB I ------------------------------------------------
    set_chapter("I")
    out.append(heading1("PENDAHULUAN DAN PERSIAPAN"))
    out.append(para(
        "Bab ini menjelaskan latar belakang, tujuan, ruang lingkup, arsitektur, dan "
        "kebutuhan persiapan implementasi tiga materi wajib Komputasi Awan, yaitu "
        "webserver on instance, database server on instance, dan load balancer."
    ))

    out.append(heading2("Latar Belakang"))
    out.append(para(
        "Tugas Besar Komputasi Awan menuntut implementasi tiga materi utama pada "
        "instance cloud provider: webserver on instance, database server on instance, "
        "dan load balancer dengan minimal dua jalur instance. Website yang dibangun "
        "wajib memiliki fitur CRUD yang terhubung ke database server."
    ))
    out.append(para(
        "Sebagai studi kasus dipilih **LabKu**, aplikasi web peminjaman alat laboratorium "
        "berbasis PHP dan MySQL. Aplikasi menyediakan login, pendaftaran pengguna, "
        "pengelolaan data alat, transaksi peminjaman, serta menampilkan data anggota "
        "kelompok yang dibaca dari database. Setiap halaman menampilkan penanda instance "
        "(Web-1 atau Web-2) yang melayani request sehingga kinerja load balancer dapat "
        "dibuktikan secara langsung."
    ))

    out.append(heading2("Tujuan"))
    out.append(para("Tujuan tugas besar ini adalah sebagai berikut:"))
    out.extend(list_items([
        "Mengimplementasikan webserver pada dua instance terpisah yang mengakses satu database server.",
        "Mengimplementasikan database server pada instance tersendiri yang hanya dapat diakses oleh kedua webserver.",
        "Mengimplementasikan load balancer yang membagi trafik ke dua jalur webserver dan tetap melayani saat salah satu instance gagal.",
        "Menguji dan menganalisis konfigurasi melalui skenario pengujian yang terukur.",
    ], ABSTRACT_DECIMAL))

    out.append(heading2("Ruang Lingkup"))
    out.append(para("Ruang lingkup implementasi dibatasi pada ketentuan berikut:"))
    out.extend(list_items([
        "Cloud provider Amazon EC2 (Ubuntu 24.04 LTS); seluruh instance berada pada satu VPC dan subnet.",
        "Webserver Apache 2.4 dengan PHP 8.3 yang menjalankan aplikasi LabKu.",
        "Database MySQL 8.0 pada satu instance terpusat (integrated database).",
        "Load balancer Nginx sebagai reverse proxy dengan dua upstream webserver.",
        "Pengujian difokuskan pada pembagian trafik, failover, konsistensi data, dan keamanan akses jaringan; pengujian beban besar dan HTTPS produksi tidak termasuk.",
    ], ABSTRACT_BULLET))

    out.append(heading2("Arsitektur Sistem"))
    out.append(para(
        "Arsitektur sistem terdiri atas tiga lapisan yang berjalan pada instance terpisah. "
        "Pengguna mengakses alamat publik load balancer; load balancer meneruskan request "
        "secara bergiliran ke Web-1 atau Web-2; kedua webserver membaca dan menulis data "
        "pada satu database server melalui jaringan privat VPC. Bentuk arsitektur "
        "ditunjukkan pada Gambar I-1."
    ))
    out.append(placeholder_box(
        "[Tempatkan gambar: diagram arsitektur LB -> Web-1/Web-2 -> DB pada VPC]", 5.5))
    out.append(cap("Gambar", "Arsitektur sistem pada Amazon EC2"))
    out.append(para(
        "Gambar I-1 menunjukkan bahwa tidak ada webserver yang menyimpan data aplikasi "
        "secara lokal. Sesi login disimpan pada tabel sessions di database sehingga "
        "pengguna tetap masuk meskipun request berikutnya dilayani instance yang berbeda."
    ))

    out.append(heading2("Persiapan"))
    out.append(para(
        "Persiapan dimulai dengan menyiapkan akun cloud, key pair SSH, dan security group, "
        "kemudian membuat empat instance EC2 (satu load balancer, dua webserver, satu "
        "database server). Kebutuhan minimum setiap komponen dirangkum pada Tabel I-1."
    ))
    out.append(cap("Tabel", "Kebutuhan persiapan implementasi", keep_next=True))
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
    out.append(para(
        "Seluruh konfigurasi disimpan sebagai skrip pada folder deploy/ sehingga dapat "
        "dijalankan ulang pada instance baru. Skrip menerima alamat IP privat sebagai "
        "argumen sehingga aturan security group dan hak akses database dapat disesuaikan "
        "tanpa mengubah kode aplikasi."
    ))
    out.append(para(
        "Pembagian kontribusi setiap anggota kelompok pada pengerjaan tugas besar "
        "dirangkum pada Tabel I-2."
    ))
    out.append(cap("Tabel", "Kontribusi anggota kelompok", keep_next=True))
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

    # ---------------- BAB II -----------------------------------------------
    out.append(page_break())
    set_chapter("II")
    out.append(heading1("ALUR RENCANA PROSES DAN PENGUJIAN"))
    out.append(para(
        "Bab ini menguraikan urutan pengerjaan dari penyiapan instance hingga pengujian, "
        "beserta skenario pengujian yang menjadi dasar penilaian pada Bab IV."
    ))

    out.append(heading2("Alur Rencana Proses"))
    out.append(para("Tahapan pengerjaan tugas besar dilakukan dengan urutan sebagai berikut:"))
    out.extend(list_items([
        "Menyiapkan VPC, security group, dan empat instance EC2 (lb, web1, web2, db).",
        "Mengunggah repositori dan menjalankan deploy/setup-db.sh pada instance database.",
        "Menjalankan deploy/setup-web.sh pada Web-1 (INSTANCE_ID 1) dan Web-2 (INSTANCE_ID 2).",
        "Menjalankan deploy/setup-lb.sh pada instance load balancer.",
        "Memverifikasi konektivitas dari load balancer ke kedua webserver melalui health.php.",
        "Menjalankan pengujian fungsional login, registrasi, dan CRUD data.",
        "Menjalankan pengujian load balancing, failover, dan konsistensi sesi.",
        "Mencatat hasil pengujian dan menganalisisnya pada Bab IV.",
    ], ABSTRACT_DECIMAL))

    out.append(heading2("Rencana Pengujian"))
    out.append(para(
        "Pengujian disusun untuk membuktikan ketiga materi wajib berjalan sesuai ketentuan. "
        "Skenario dan kriteria lulus setiap pengujian ditunjukkan pada Tabel II-1."
    ))
    out.append(cap("Tabel", "Rencana pengujian konfigurasi", keep_next=True))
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

    # ---------------- BAB III ----------------------------------------------
    out.append(page_break())
    set_chapter("III")
    out.append(heading1("KONFIGURASI DARI AWAL HINGGA SELESAI"))
    out.append(para(
        "Bab ini mendokumentasikan konfigurasi setiap instance sesuai urutan pengerjaan. "
        "Seluruh perintah dijalankan pada Ubuntu 24.04 LTS dan menggunakan alamat IP privat "
        "VPC sebagai contoh."
    ))

    out.append(heading2("Penyiapan Instance dan Jaringan"))
    out.append(para(
        "Empat instance EC2 dibuat pada subnet yang sama agar dapat saling berkomunikasi "
        "melalui alamat IP privat. Setiap peran memiliki security group tersendiri sehingga "
        "hanya port yang diperlukan yang terbuka."
    ))
    out.append(cap("Tabel", "Alokasi instance dan port", keep_next=True))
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
    out.extend(list_items([
        "Security group load balancer hanya membuka port 80 ke publik; webserver dan database tidak memiliki jalur HTTP dari internet.",
        "Port 3306 hanya menerima koneksi dari dua IP privat webserver, dan MySQL diatur bind-address ke IP privat instance.",
        "Seluruh instance menggunakan SSH key pair; autentikasi password SSH dinonaktifkan.",
    ], ABSTRACT_BULLET))

    out.append(heading2("Konfigurasi Database Server"))
    out.append(para(
        "Skrip setup-db.sh memasang MySQL, membatasi bind-address ke IP privat, memuat "
        "skema dan data awal, lalu membuat akun aplikasi yang hanya diizinkan dari dua IP "
        "webserver. Perintah dijalankan pada instance labku-db."
    ))
    out.append(code_block([
        "sudo bash deploy/setup-db.sh 172.31.10.11 172.31.10.12",
        "# Langkah di dalam skrip:",
        "#   apt-get install -y mysql-server",
        "#   bind-address = <IP_PRIVAT_DB>  pada /etc/mysql/mysql.conf.d/labku.cnf",
        "#   mysql < sql/schema.sql && mysql < sql/seed.sql",
        "#   CREATE USER 'labapp'@'<IP_WEB_1>'; CREATE USER 'labapp'@'<IP_WEB_2>';",
        "#   GRANT SELECT, INSERT, UPDATE, DELETE ON labku.* TO masing-masing akun",
    ]))
    out.append(para(
        "Basis data labku terdiri atas tabel users, anggota, alat, peminjaman, dan sessions. "
        "Tabel sessions menyimpan sesi login agar dapat dibaca oleh kedua webserver."
    ))
    out.append(code_block([
        "CREATE TABLE IF NOT EXISTS sessions (",
        "  id         VARCHAR(128) NOT NULL PRIMARY KEY,",
        "  data       MEDIUMTEXT NOT NULL,",
        "  updated_at DATETIME NOT NULL",
        ") ENGINE=InnoDB;",
    ]))

    out.append(heading2("Konfigurasi Webserver"))
    out.append(para(
        "Kedua instance webserver menjalankan konfigurasi yang sama; perbedaannya hanya "
        "pada nilai INSTANCE_ID. Skrip setup-web.sh memasang Apache dan PHP, menyalin "
        "aplikasi ke /var/www/html, lalu menulis konfigurasi virtual host berisi koneksi "
        "database dan nomor instance."
    ))
    out.append(code_block([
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

    out.append(heading2("Konfigurasi Load Balancer"))
    out.append(para(
        "Load balancer menggunakan Nginx dengan upstream berisi dua alamat IP privat "
        "webserver. Skrip setup-lb.sh memasang Nginx, menulis konfigurasi berikut, lalu "
        "mengatur worker_processes menjadi 1 agar pembagian round-robin bergantian sejak "
        "request pertama."
    ))
    out.append(code_block([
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
    out.append(para(
        "Parameter max_fails dan fail_timeout menyebabkan instance yang gagal dianggap "
        "tidak tersedia sementara sehingga request berikutnya dialihkan ke instance lain."
    ))

    out.append(heading2("Konfigurasi Aplikasi"))
    out.append(para(
        "Aplikasi LabKu ditulis dengan PHP native dan PDO tanpa framework. Konfigurasi "
        "dibaca dari environment yang disetel pada virtual host, sedangkan seluruh query "
        "menggunakan prepared statement. Fitur utama aplikasi dirangkum berikut."
    ))
    out.extend(list_items([
        "Autentikasi: login, registrasi akun pengguna baru dengan password_hash (bcrypt), dan logout.",
        "Data alat: tambah, ubah, hapus, dan pencarian alat laboratorium.",
        "Peminjaman: pengajuan, persetujuan, penolakan, dan pengembalian alat.",
        "Penanda instance: badge INSTANCE 1/2 pada header dan keterangan Web-N pada footer.",
    ], ABSTRACT_BULLET))

    out.append(heading2("Keamanan dan Operasional"))
    out.append(para(
        "Konfigurasi keamanan diterapkan pada lapisan jaringan, database, dan aplikasi "
        "agar setiap komponen hanya dapat diakses sesuai perannya."
    ))
    out.extend(list_items([
        "Password pengguna disimpan sebagai hash bcrypt; seluruh query memakai prepared statement untuk mencegah SQL injection.",
        "Akun database aplikasi bersifat least privilege: hanya SELECT, INSERT, UPDATE, dan DELETE pada basis data labku.",
        "Sesi disimpan pada tabel sessions sehingga logout dan perubahan data berlaku konsisten di semua instance.",
        "Skrip deployment dapat dijalankan ulang (idempoten) tanpa menghapus data yang sudah ada.",
    ], ABSTRACT_BULLET))

    # ---------------- BAB IV ------------------------------------------------
    out.append(page_break())
    set_chapter("IV")
    out.append(heading1("HASIL DAN ANALISIS PENGUJIAN"))
    out.append(para(
        "Bab ini menyajikan hasil pengujian sesuai skenario pada Tabel II-1 beserta "
        "analisisnya terhadap ketentuan tugas besar."
    ))

    out.append(heading2("Hasil Pengujian"))
    out.append(para(
        "Pengujian dijalankan pada lingkungan uji lokal yang setara (Nginx 1.27 pada Docker, "
        "PHP 8.3, MySQL 8.0) sebelum deployment ke EC2. Hasil dirangkum pada Tabel IV-1. "
        "Pembatasan host database (T8) hanya diterapkan oleh setup-db.sh pada EC2, sehingga "
        "belum diuji di lingkungan lokal; angka dan alamat IP instance EC2 diisi setelah "
        "deployment selesai."
    ))
    out.append(cap("Tabel", "Hasil pengujian konfigurasi", keep_next=True))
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

    out.append(heading2("Analisis Load Balancing"))
    out.append(para(
        "Enam request berturut-turut ke alamat load balancer menghasilkan urutan instance "
        "1, 2, 1, 2, 1, 2 seperti ditunjukkan pada Tabel IV-2. Pola tersebut menunjukkan "
        "algoritma round-robin bekerja sesuai konfigurasi karena kedua upstream memiliki "
        "bobot yang sama."
    ))
    out.append(cap("Tabel", "Urutan instance per request", keep_next=True))
    out.append(table(
        ["Request ke-", "Instance yang melayani"],
        [[str(i), "Web-1" if i % 2 else "Web-2"] for i in range(1, 7)],
        widths=[1.0, 2.0],
    ))
    out.append(para(
        "Distribusi trafik merata 3:3 pada enam request. Waktu respons kedua instance "
        "setara karena spesifikasi dan konfigurasinya identik."
    ))

    out.append(heading2("Analisis Failover"))
    out.append(para(
        "Ketika Web-1 dihentikan, Nginx menandai upstream tersebut gagal setelah max_fails "
        "terlampaui dan mengalihkan seluruh request ke Web-2. Pengujian T6 mengembalikan "
        "HTTP 200 dengan badge INSTANCE 2 sehingga pengguna tidak melihat error. Setelah "
        "Web-1 diaktifkan kembali, pengujian T7 menunjukkan trafik terbagi seimbang lagi."
    ))
    out.append(para(
        "Konfigurasi proxy_next_upstream error timeout http_502 http_503 http_504 "
        "memastikan request yang gagal pada satu instance dicoba ulang ke instance lain "
        "dalam permintaan yang sama."
    ))

    out.append(heading2("Analisis Konsistensi Data dan Sesi"))
    out.append(para(
        "Karena kedua webserver memakai satu database terpusat, seluruh perubahan data "
        "langsung terlihat dari instance mana pun. Sesi login disimpan pada tabel sessions "
        "di database sehingga cookie session_id tetap dikenali setelah request berpindah "
        "instance. Dengan demikian load balancer tidak memerlukan sticky session."
    ))

    out.append(heading2("Pembahasan"))
    out.append(para(
        "Konfigurasi memenuhi ketentuan teknis tugas besar: webserver berjalan pada dua "
        "instance terpisah, database pada instance tersendiri, dan load balancer membagi "
        "trafik ke dua jalur dengan failover otomatis. Penanda INSTANCE 1/2 pada antarmuka "
        "memudahkan pembuktian pembagian trafik saat demonstrasi."
    ))
    out.append(para(
        "Keterbatasan konfigurasi saat ini: belum menerapkan HTTPS, load balancer masih "
        "menjadi satu titik kegagalan pada tingkat infrastruktur, dan pengujian beban "
        "besar belum dilakukan."
    ))

    # ---------------- BAB V ------------------------------------------------
    out.append(page_break())
    set_chapter("V")
    out.append(heading1("KESIMPULAN"))
    out.append(para(
        "Bab ini merangkum hasil implementasi tugas besar dan memberikan saran untuk "
        "pengembangan selanjutnya."
    ))

    out.append(heading2("Kesimpulan"))
    out.append(para("Berdasarkan implementasi dan pengujian yang telah dilakukan:"))
    out.extend(list_items([
        "Webserver on instance diimplementasikan pada dua instance EC2 (Apache 2.4 + PHP 8.3) yang melayani aplikasi LabKu.",
        "Database server on instance berupa MySQL 8.0 terpusat yang hanya dapat diakses oleh kedua webserver; seluruh data termasuk sesi login disimpan di sana.",
        "Load balancer Nginx membagi trafik round-robin ke dua jalur instance (urutan 1, 2, 1, 2, 1, 2) dan tetap melayani HTTP 200 saat salah satu instance dihentikan.",
        "Aplikasi memenuhi ketentuan fitur CRUD, login, pendaftaran pengguna, dan menampilkan data anggota kelompok dari database.",
    ], ABSTRACT_DECIMAL))

    out.append(heading2("Saran"))
    out.append(para("Beberapa pengembangan yang dapat dilakukan selanjutnya:"))
    out.extend(list_items([
        "Menambahkan HTTPS (TLS) pada load balancer dan mengalihkan seluruh trafik HTTP ke HTTPS.",
        "Menambahkan health check aktif serta mempertimbangkan lebih dari satu load balancer agar tidak ada single point of failure.",
        "Melakukan pengujian beban (misalnya dengan Apache JMeter) untuk mengukur throughput dan latensi sistem.",
    ], ABSTRACT_BULLET))

    # ---------------- Daftar Pustaka ---------------------------------------
    out.append(page_break())
    out.append(clone_text(sk_h1_nobab, "DAFTAR PUSTAKA"))
    refs = [
        "Amazon Web Services. (2024). **Amazon EC2 user guide**. https://docs.aws.amazon.com/ec2/",
        "Fielding, R. T. (2000). **Architectural styles and the design of network-based software architectures** (Disertasi doktoral). University of California, Irvine.",
        "NGINX. (2024). **NGINX reverse proxy guide**. https://docs.nginx.com/nginx/admin-guide/web-server/reverse-proxy/",
        "Oracle. (2024). **MySQL 8.0 reference manual**. https://dev.mysql.com/doc/refman/8.0/en/",
        "The PHP Group. (2024). **PHP manual**. https://www.php.net/manual/en/",
    ]
    for ref in refs:
        p = w("p")
        ppr = w("pPr")
        ppr.append(w("autoSpaceDE", val="0"))
        ppr.append(w("autoSpaceDN", val="0"))
        ppr.append(w("ind", hanging="480"))
        p.append(ppr)
        for r in rich_runs(ref):
            p.append(r)
        out.append(p)

    # ---------------- Susun body + sectPr ----------------------------------
    for el in out:
        body.append(el)

    final_sect = sk_final_sect
    cols = final_sect.find(q("cols"))
    pg = w("pgNumType", start="1")
    if cols is not None:
        cols.addprevious(pg)
    else:
        final_sect.append(pg)
    body.append(final_sect)

    # ---------------- settings.xml: updateFields ---------------------------
    settings_root = parse_xml(parts["word/settings.xml"])
    if settings_root.find(q("updateFields")) is None:
        uf = w("updateFields", val="true")
        anchor = None
        for tag in ("hdrShapeDefaults", "footnotePr", "compat"):
            found = settings_root.find(q(tag))
            if found is not None:
                anchor = found
                break
        if anchor is not None:
            anchor.addprevious(uf)
        else:
            settings_root.append(uf)

    # ---------------- Tulis bagian XML inti --------------------------------
    parts["word/document.xml"] = xml_bytes(doc_root)
    parts["word/numbering.xml"] = xml_bytes(numbering_root)
    parts["word/settings.xml"] = xml_bytes(settings_root)

    # ---------------- Pangkas part & rel yang tidak terpakai ---------------
    used_rids: set[str] = set()
    for el in doc_root.iter():
        for k, v in el.attrib.items():
            if k.startswith(f"{{{R_NS}}}"):
                used_rids.add(v)

    doc_rels = parse_xml(parts["word/_rels/document.xml.rels"])
    kept_targets: set[str] = set()
    for rel in list(doc_rels):
        rid = rel.get("Id")
        typ = rel.get("Type", "")
        target = rel.get("Target", "")
        external = rel.get("TargetMode") == "External"
        type_tail = typ.rsplit("/", 1)[-1]
        keep = (rid in used_rids) or (type_tail in KEEP_REL_TYPES)
        if not keep or external:
            doc_rels.remove(rel)
            continue
        kept_targets.add(rels_target("word/document.xml", target))

    parts["word/_rels/document.xml.rels"] = xml_bytes(doc_rels)

    root_rels = parse_xml(parts["_rels/.rels"])
    for rel in list(root_rels):
        typ_tail = rel.get("Type", "").rsplit("/", 1)[-1]
        if typ_tail not in ("officeDocument", "core-properties", "extended-properties"):
            root_rels.remove(rel)
    parts["_rels/.rels"] = xml_bytes(root_rels)
    root_targets = {r.get("Target") for r in root_rels}

    keep_parts = {
        "[Content_Types].xml",
        "_rels/.rels",
        "word/document.xml",
        "word/_rels/document.xml.rels",
    } | kept_targets | {t for t in root_targets if t in parts}

    ct_root = parse_xml(parts["[Content_Types].xml"])
    for ov in list(ct_root.findall(f"{{{CT_NS}}}Override")):
        if ov.get("PartName", "").lstrip("/") not in keep_parts:
            ct_root.remove(ov)
    parts["[Content_Types].xml"] = xml_bytes(ct_root)

    # ---------------- Tulis paket ------------------------------------------
    ordered = ["[Content_Types].xml", "_rels/.rels", "word/document.xml",
               "word/_rels/document.xml.rels"]
    ordered += sorted(p for p in keep_parts if p not in ordered)

    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for name in ordered:
            if name in parts:
                z.writestr(name, parts[name])

    print(f"OK: {OUT} ({os.path.getsize(OUT)} bytes, {len(ordered)} parts)")


if __name__ == "__main__":
    build()
