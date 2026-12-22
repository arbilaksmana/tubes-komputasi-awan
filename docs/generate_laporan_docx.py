"""Generator template laporan Tugas Besar BBK3CAB3 (LabKu) dalam format .docx.

Format mengikuti kebiasaan proposal akademik (Template Metodologi Penelitian
2026): A4, margin 4/3/3/3 cm, Times New Roman 12pt, spasi 1,5, caption
Gambar/Tabel bernomor Bab, TOC otomatis, daftar gambar/tabel/lampiran.

Jalankan:  python docs/generate_laporan_docx.py
Output:    docs/Laporan_Tugas_Besar_LabKu.docx
"""

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

OUT = "docs/Laporan_Tugas_Besar_LabKu.docx"
FONT = "Times New Roman"
MONO = "Courier New"
GREY = RGBColor(0x59, 0x59, 0x59)

GROUP = [
    ("Muhammad Aqeel Jabbar", "102022580052"),
    ("Arbi Laksmana Putra Rosydin", "102022580029"),
]
REPO = "https://github.com/arbilaksmana/tubes-komputasi-awan"


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------

def field_run(paragraph, instr, cached=""):
    """Sisipkan field Word (TOC/PAGE/SEQ) dengan hasil cache opsional."""
    r1 = paragraph.add_run()
    fc = OxmlElement("w:fldChar")
    fc.set(qn("w:fldCharType"), "begin")
    r1._r.append(fc)

    r2 = paragraph.add_run()
    it = OxmlElement("w:instrText")
    it.set(qn("xml:space"), "preserve")
    it.text = instr
    r2._r.append(it)

    r3 = paragraph.add_run()
    sep = OxmlElement("w:fldChar")
    sep.set(qn("w:fldCharType"), "separate")
    r3._r.append(sep)

    if cached:
        r4 = paragraph.add_run(cached)

    r5 = paragraph.add_run()
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    r5._r.append(end)


def set_font(run, name=FONT, size=12, bold=False, italic=False, color=None):
    run.font.name = name
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color is not None:
        run.font.color.rgb = color
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs"):
        rfonts.set(qn(attr), name)


def paragraph(doc, text="", style=None, align=None, size=12, bold=False,
              italic=False, color=None, space_after=None, space_before=None,
              line=None, keep_next=False):
    p = doc.add_paragraph(style=style)
    if text:
        r = p.add_run(text)
        set_font(r, size=size, bold=bold, italic=italic, color=color)
    if align is not None:
        p.alignment = align
    pf = p.paragraph_format
    if space_after is not None:
        pf.space_after = Pt(space_after)
    if space_before is not None:
        pf.space_before = Pt(space_before)
    if line is not None:
        pf.line_spacing = line
    if keep_next:
        pf.keep_with_next = True
    return p


def h1(doc, text):
    p = doc.add_paragraph(style="Heading 1")
    r = p.add_run(text)
    set_font(r, size=12, bold=True, color=RGBColor(0, 0, 0))
    return p


def h2(doc, text):
    p = doc.add_paragraph(style="Heading 2")
    r = p.add_run(text)
    set_font(r, size=12, bold=True, color=RGBColor(0, 0, 0))
    return p


def h3(doc, text):
    p = doc.add_paragraph(style="Heading 3")
    r = p.add_run(text)
    set_font(r, size=12, bold=True, italic=True, color=RGBColor(0, 0, 0))
    return p


def body(doc, text):
    return doc.add_paragraph(text)


def numbered(doc, items):
    for item in items:
        p = doc.add_paragraph(item, style="List Number")
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY


def bullets(doc, items):
    for item in items:
        p = doc.add_paragraph(item, style="List Bullet")
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY


def code(doc, text):
    p = doc.add_paragraph(style="Kode")
    r = p.add_run(text)
    set_font(r, name=MONO, size=9)
    return p


def caption(doc, kind, chapter, text):
    """Caption otomatis: Gambar/Tabel <bab>-<SEQ> judul."""
    p = doc.add_paragraph(style="Caption")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(f"{kind} {chapter}-")
    set_font(r, size=12)
    field_run(p, f" SEQ {kind} \\* ARABIC \\s 1 ", "1")
    r2 = p.add_run(f" {text}")
    set_font(r2, size=12)
    return p


def figure_placeholder(doc, hint, chapter, text, source="Dokumentasi penulis (2026)"):
    t = doc.add_table(rows=1, cols=1)
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    row = t.rows[0]
    row.height = Cm(5)
    cell = row.cells[0]
    cell.width = Cm(14)
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(f"[Tempatkan gambar di sini: {hint}]")
    set_font(r, size=10, italic=True, color=GREY)
    caption(doc, "Gambar", chapter, text)
    src = doc.add_paragraph()
    src.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rs = src.add_run(f"Sumber: {source}")
    set_font(rs, size=10, italic=True)


def make_table(doc, headers, rows, widths, header_bold=True):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False

    def fill(cell, text, bold=False, align=WD_ALIGN_PARAGRAPH.LEFT):
        p = cell.paragraphs[0]
        p.alignment = align
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.0
        r = p.add_run(str(text))
        set_font(r, size=11, bold=bold)

    hdr = t.rows[0]
    trPr = hdr._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    trPr.append(tbl_header)

    for i, h in enumerate(headers):
        fill(hdr.cells[i], h, bold=header_bold, align=WD_ALIGN_PARAGRAPH.CENTER)
        hdr.cells[i].width = Cm(widths[i])

    for row in rows:
        cells = t.add_row().cells
        for i, value in enumerate(row):
            fill(cells[i], value)
            cells[i].width = Cm(widths[i])

    for row in t.rows:
        for cell in row.cells:
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    return t


def toc_field(doc, instr, note):
    p = doc.add_paragraph()
    field_run(p, instr, note)
    return p


# --------------------------------------------------------------------------
# Document setup
# --------------------------------------------------------------------------

doc = Document()
doc.core_properties.title = "Laporan Tugas Besar Komputasi Awan - LabKu"
doc.core_properties.author = "Muhammad Aqeel Jabbar; Arbi Laksmana Putra Rosydin"
doc.core_properties.subject = "Implementasi Webserver Multi-Instance, Load Balancer, dan Database Server pada Amazon EC2"

styles = doc.styles

normal = styles["Normal"]
normal.font.name = FONT
normal.font.size = Pt(12)
normal.paragraph_format.line_spacing = 1.5
normal.paragraph_format.space_after = Pt(8)
normal.paragraph_format.space_before = Pt(0)
normal.paragraph_format.first_line_indent = Cm(0)
normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
normal.paragraph_format.widow_control = True

for name, before, after, line in (("Heading 1", 0, 12, 1.0),
                                  ("Heading 2", 12, 6, 1.15),
                                  ("Heading 3", 10, 4, 1.15)):
    st = styles[name]
    st.font.name = FONT
    st.font.size = Pt(12)
    st.font.bold = name != "Heading 3"
    st.font.italic = name == "Heading 3"
    st.font.color.rgb = RGBColor(0, 0, 0)
    st.paragraph_format.space_before = Pt(before)
    st.paragraph_format.space_after = Pt(after)
    st.paragraph_format.line_spacing = line
    st.paragraph_format.keep_with_next = True
    if name == "Heading 1":
        st.paragraph_format.page_break_before = True
        st.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    else:
        st.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT

cap = styles["Caption"]
cap.font.name = FONT
cap.font.size = Pt(12)
cap.font.bold = False
cap.font.italic = False
cap.font.color.rgb = RGBColor(0, 0, 0)
cap.paragraph_format.space_before = Pt(6)
cap.paragraph_format.space_after = Pt(6)
cap.paragraph_format.line_spacing = 1.0
cap.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER

lst = styles.add_style("Kode", WD_STYLE_TYPE.PARAGRAPH)
lst.base_style = styles["Normal"]
lst.font.name = MONO
lst.font.size = Pt(9)
lst.paragraph_format.line_spacing = 1.0
lst.paragraph_format.space_before = Pt(4)
lst.paragraph_format.space_after = Pt(8)
lst.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
lst.paragraph_format.left_indent = Cm(0.3)
lst.paragraph_format.keep_together = True
pPr = lst.element.get_or_add_pPr()
shd = OxmlElement("w:shd")
shd.set(qn("w:val"), "clear")
shd.set(qn("w:color"), "auto")
shd.set(qn("w:fill"), "F2F2F2")
pPr.append(shd)

ref = styles.add_style("Daftar Pustaka", WD_STYLE_TYPE.PARAGRAPH)
ref.base_style = styles["Normal"]
ref.font.name = FONT
ref.font.size = Pt(12)
ref.paragraph_format.line_spacing = 1.0
ref.paragraph_format.space_after = Pt(6)
ref.paragraph_format.left_indent = Cm(1.27)
ref.paragraph_format.first_line_indent = Cm(-1.27)
ref.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT

lamp = styles.add_style("Judul Lampiran", WD_STYLE_TYPE.PARAGRAPH)
lamp.base_style = styles["Heading 1"]
lamp.font.name = FONT
lamp.font.size = Pt(12)
lamp.font.bold = True
lamp.font.color.rgb = RGBColor(0, 0, 0)
lamp.paragraph_format.page_break_before = True
lamp.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER

ph = styles.add_style("Placeholder", WD_STYLE_TYPE.PARAGRAPH)
ph.base_style = styles["Normal"]
ph.font.name = FONT
ph.font.size = Pt(12)
ph.font.italic = True
ph.font.color.rgb = GREY
ph.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT


def page_setup(section):
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.left_margin = Cm(4)
    section.right_margin = Cm(3)
    section.top_margin = Cm(3)
    section.bottom_margin = Cm(3)


def page_numbering(section, fmt, start):
    sectPr = section._sectPr
    for el in sectPr.findall(qn("w:pgNumType")):
        sectPr.remove(el)
    pg = OxmlElement("w:pgNumType")
    pg.set(qn("w:fmt"), fmt)
    pg.set(qn("w:start"), str(start))
    # sisipkan sesuai urutan skema CT_SectPr (sebelum cols/docGrid)
    sectPr.insert_element_before(
        pg, "w:cols", "w:formProt", "w:vAlign", "w:noEndNote", "w:titlePg",
        "w:textDirection", "w:bidi", "w:rtlGutter", "w:docGrid",
        "w:printerSettings", "w:sectPrChange")


def footer_page_field(section):
    section.footer.is_linked_to_previous = False
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    field_run(p, " PAGE \\* MERGEFORMAT ", "1")
    for r in p.runs:
        set_font(r, size=12)


# ==========================================================================
# SECTION 1 - HALAMAN JUDUL (tanpa nomor halaman)
# ==========================================================================

sec1 = doc.sections[0]
page_setup(sec1)

paragraph(doc, "TUGAS BESAR", align=WD_ALIGN_PARAGRAPH.CENTER, size=12,
          bold=True, space_after=0, line=1.0)
paragraph(doc, "MATA KULIAH BBK3CAB3 KOMPUTASI AWAN", align=WD_ALIGN_PARAGRAPH.CENTER,
          size=12, bold=True, space_after=24, line=1.0)

paragraph(doc, "IMPLEMENTASI WEBSERVER MULTI-INSTANCE DENGAN LOAD BALANCER DAN "
               "DATABASE SERVER TERINTEGRASI PADA AMAZON EC2: STUDI KASUS "
               "SISTEM PEMINJAMAN ALAT LABORATORIUM",
          align=WD_ALIGN_PARAGRAPH.CENTER, size=14, bold=True, space_after=24)

paragraph(doc, "[Logo Universitas Telkom]", align=WD_ALIGN_PARAGRAPH.CENTER,
          size=10, italic=True, color=GREY, space_after=24)

paragraph(doc, "Oleh:", align=WD_ALIGN_PARAGRAPH.CENTER, size=12, bold=True,
          space_after=6, line=1.0)
for nama, nim in GROUP:
    paragraph(doc, nama, align=WD_ALIGN_PARAGRAPH.CENTER, size=12, space_after=0, line=1.0)
    paragraph(doc, nim, align=WD_ALIGN_PARAGRAPH.CENTER, size=12, space_after=10, line=1.0)

paragraph(doc, "Dosen Pengampu:", align=WD_ALIGN_PARAGRAPH.CENTER, size=12,
          space_before=10, space_after=2, line=1.0)
paragraph(doc, "MFA, DOT, SNG, TAR, MGY", align=WD_ALIGN_PARAGRAPH.CENTER, size=12,
          space_after=30, line=1.0)

for line_text in ("PROGRAM STUDI STRATA 1 SISTEM INFORMASI",
                  "FAKULTAS REKAYASA INDUSTRI",
                  "UNIVERSITAS TELKOM",
                  "2026"):
    paragraph(doc, line_text, align=WD_ALIGN_PARAGRAPH.CENTER, size=12,
              bold=True, space_after=2, line=1.0)

# ==========================================================================
# SECTION 2 - FRONT MATTER (angka romawi)
# ==========================================================================

sec2 = doc.add_section(WD_SECTION.NEW_PAGE)
page_setup(sec2)
page_numbering(sec2, "lowerRoman", 2)
footer_page_field(sec2)

h1(doc, "ABSTRAK")
body(doc, "Tugas Besar Komputasi Awan ini mengimplementasikan layanan web "
          "peminjaman alat laboratorium (LabKu) pada empat instance Amazon EC2, "
          "terdiri atas satu instance load balancer, dua instance webserver, dan "
          "satu instance database server. Aplikasi dibangun dengan PHP dan MySQL, "
          "menerapkan operasi CRUD, autentikasi, serta penyimpanan session di "
          "basis data agar sesi login tetap konsisten ketika trafik dipindahkan "
          "antar instance. Load balancer Nginx dikonfigurasi dengan algoritme "
          "round-robin dan mekanisme failover sehingga layanan tetap tersedia "
          "ketika salah satu webserver berhenti. Pengujian pada lingkungan "
          "rehearsal lokal menunjukkan pembagian trafik bergantian antara instance "
          "1 dan 2, session bertahan pada sepuluh permintaan berturut-turut, dan "
          "seluruh permintaan tetap dilayani instance kedua saat webserver pertama "
          "dihentikan. [Lengkapi bagian ini dengan hasil pengujian pada instance "
          "AWS setelah deployment.]")
p = doc.add_paragraph()
r = p.add_run("Kata kunci: ")
set_font(r, bold=True)
r = p.add_run("komputasi awan, load balancer, Amazon EC2, MySQL, sistem peminjaman alat")
set_font(r, italic=True)

h1(doc, "KATA PENGANTAR")
body(doc, "Puji syukur penulis panjatkan kepada Tuhan Yang Maha Esa atas selesainya "
          "laporan Tugas Besar mata kuliah Komputasi Awan dengan judul "
          "“Implementasi Webserver Multi-Instance dengan Load Balancer dan Database "
          "Server Terintegrasi pada Amazon EC2”. Laporan ini disusun sebagai "
          "dokumentasi konfigurasi dan hasil pengujian sistem LabKu yang dibangun "
          "oleh kelompok penulis.")
body(doc, "Penulis mengucapkan terima kasih kepada dosen pengampu mata kuliah "
          "Komputasi Awan atas arahan selama proses pengerjaan, serta kepada seluruh "
          "pihak yang membantu penyelesaian tugas besar ini. Penulis menyadari bahwa "
          "laporan ini masih memiliki kekurangan sehingga kritik dan saran sangat "
          "diharapkan.")
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
r = p.add_run("Bandung, Desember 2026")
set_font(r)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
r = p.add_run("Penulis")
set_font(r)

h1(doc, "DAFTAR ISI")
p = doc.add_paragraph()
r = p.add_run("[Klik kanan pada daftar ini, pilih Update Field, lalu pilih "
              "Update entire table agar daftar isi terisi otomatis.]")
set_font(r, size=10, italic=True, color=GREY)
toc_field(doc, ' TOC \\o "1-3" \\h \\z \\u ', "Daftar isi akan muncul setelah field diperbarui.")

h1(doc, "DAFTAR GAMBAR")
p = doc.add_paragraph()
r = p.add_run("[Klik kanan, pilih Update Field untuk memuat daftar gambar otomatis.]")
set_font(r, size=10, italic=True, color=GREY)
toc_field(doc, ' TOC \\h \\z \\c "Gambar" ', "Daftar gambar akan muncul setelah field diperbarui.")

h1(doc, "DAFTAR TABEL")
p = doc.add_paragraph()
r = p.add_run("[Klik kanan, pilih Update Field untuk memuat daftar tabel otomatis.]")
set_font(r, size=10, italic=True, color=GREY)
toc_field(doc, ' TOC \\h \\z \\c "Tabel" ', "Daftar tabel akan muncul setelah field diperbarui.")

h1(doc, "DAFTAR ISTILAH")
make_table(doc,
           ["Istilah", "Deskripsi", "Halaman"],
           [
               ["Instance", "Mesin virtual yang disediakan penyedia cloud untuk menjalankan layanan.", ""],
               ["Load balancer", "Penyeimbang beban yang membagi permintaan ke beberapa webserver.", ""],
               ["Round-robin", "Algoritme pembagian permintaan secara bergiliran ke setiap server.", ""],
               ["Failover", "Mekanisme pengalihan trafik ke server lain ketika server aktif gagal.", ""],
               ["Session", "Data status login pengguna yang disimpan di sisi server.", ""],
               ["CRUD", "Create, Read, Update, Delete, operasi dasar pengelolaan data.", ""],
               ["Security group", "Aturan firewall virtual yang mengatur trafik masuk dan keluar instance.", ""],
               ["Rehearsal", "Simulasi arsitektur di komputer lokal sebelum deployment ke cloud.", ""],
           ],
           [4.0, 8.0, 2.0])

h1(doc, "DAFTAR SINGKATAN")
make_table(doc,
           ["Singkatan", "Kepanjangan", "Halaman"],
           [
               ["AWS", "Amazon Web Services", ""],
               ["EC2", "Elastic Compute Cloud", ""],
               ["AMI", "Amazon Machine Image", ""],
               ["VPC", "Virtual Private Cloud", ""],
               ["SG", "Security Group", ""],
               ["LB", "Load Balancer", ""],
               ["DB", "Database", ""],
               ["PDO", "PHP Data Objects", ""],
               ["SSH", "Secure Shell", ""],
               ["SCP", "Secure Copy Protocol", ""],
               ["UI", "User Interface", ""],
               ["NIM", "Nomor Induk Mahasiswa", ""],
           ],
           [3.0, 9.0, 2.0])

h1(doc, "DAFTAR LAMPIRAN")
p = doc.add_paragraph()
r = p.add_run("[Klik kanan, pilih Update Field untuk memuat daftar lampiran otomatis.]")
set_font(r, size=10, italic=True, color=GREY)
toc_field(doc, ' TOC \\h \\z \\t "Judul Lampiran,1" ',
          "Daftar lampiran akan muncul setelah field diperbarui.")

# ==========================================================================
# SECTION 3 - ISI (angka arab)
# ==========================================================================

sec3 = doc.add_section(WD_SECTION.NEW_PAGE)
page_setup(sec3)
page_numbering(sec3, "decimal", 1)
footer_page_field(sec3)

# ---------------------------------------------------------------- BAB I
h1(doc, "BAB I PENDAHULUAN DAN PERSIAPAN")

h2(doc, "I.1 Latar Belakang")
body(doc, "Layanan berbasis web telah menjadi antarmuka utama berbagai proses "
          "organisasi, termasuk pengelolaan inventaris laboratorium. Pada mata "
          "kuliah Komputasi Awan, mahasiswa dituntut mengimplementasikan tiga "
          "komponen infrastruktur secara nyata, yaitu webserver yang berjalan pada "
          "instance, database server pada instance terpisah, dan load balancer "
          "dengan minimal dua jalur instance (Tim Pengampu BBK3CAB3, 2026). "
          "Ketiga komponen tersebut harus dibuktikan melalui konfigurasi dan "
          "demonstrasi, bukan sekadar rancangan konseptual.")
body(doc, "Arsitektur yang hanya menggunakan satu webserver memiliki kelemahan "
          "mendasar, yaitu single point of failure. Ketika instance tersebut "
          "berhenti, mengalami gangguan jaringan, atau menerima beban berlebih, "
          "seluruh layanan tidak dapat diakses. Load balancer mengatasi masalah ini "
          "dengan membagi permintaan dari pengguna ke beberapa webserver sehingga "
          "ketersediaan layanan meningkat dan beban kerja terdistribusi (Nginx, "
          "n.d.). Agar pembagian trafik dapat dibuktikan, setiap halaman aplikasi "
          "menampilkan penanda instance yang melayani permintaan tersebut.")
body(doc, "Sistem yang dikembangkan pada tugas besar ini adalah LabKu, aplikasi "
          "peminjaman alat laboratorium yang menyediakan autentikasi pengguna, "
          "pengelolaan inventaris alat, pencatatan peminjaman, serta pendaftaran "
          "akun baru. Seluruh data disimpan pada satu database MySQL yang dipakai "
          "bersama oleh kedua webserver (integrated database). Pendekatan ini "
          "dipilih karena sederhana, konsisten, dan diizinkan oleh ketentuan tugas "
          "besar, sekaligus memungkinkan session login disimpan terpusat di basis "
          "data sehingga pengguna tidak ter-logout ketika trafik berpindah "
          "instance.")
body(doc, "Berdasarkan kondisi tersebut, laporan ini mendokumentasikan rancangan "
          "arsitektur, konfigurasi dari awal hingga selesai, serta hasil pengujian "
          "webserver multi-instance dengan load balancer dan database server "
          "terintegrasi pada Amazon EC2.")

h2(doc, "I.2 Rumusan Masalah")
numbered(doc, [
    "Bagaimana merancang arsitektur webserver multi-instance dengan load balancer "
    "dan database server terintegrasi pada Amazon EC2?",
    "Bagaimana mengonfigurasi instance webserver, database server, dan load "
    "balancer sehingga aplikasi LabKu dapat diakses melalui satu alamat?",
    "Bagaimana membuktikan bahwa load balancer membagi trafik ke kedua webserver "
    "dan layanan tetap tersedia ketika salah satu webserver berhenti?",
])

h2(doc, "I.3 Tujuan")
numbered(doc, [
    "Mengimplementasikan aplikasi web LabKu yang memiliki operasi CRUD dan "
    "terhubung ke database server pada instance terpisah.",
    "Mengonfigurasi load balancer Nginx dengan dua jalur webserver serta "
    "membuktikan pembagian trafik melalui penanda instance pada antarmuka.",
    "Menguji dan menganalisis perilaku failover, konsistensi session, dan "
    "konektivitas basis data pada arsitektur yang dibangun.",
])

h2(doc, "I.4 Batasan Penelitian")
numbered(doc, [
    "Penelitian ini hanya mencakup aplikasi LabKu dan tidak membahas sistem "
    "informasi laboratorium lain di luar lingkup peminjaman alat.",
    "Infrastruktur dijalankan pada empat instance Amazon EC2 dalam satu VPC, "
    "dengan satu instance load balancer, dua instance webserver, dan satu "
    "instance database server.",
    "Database server menggunakan satu basis data MySQL terintegrasi, bukan "
    "replikasi exact copy antar instance.",
    "Pengujian dilakukan pada skenario fungsional (round-robin, failover, CRUD, "
    "session), tidak mencakup uji beban berskala besar maupun uji penetrasi.",
    "Hasil penelitian hanya berlaku pada konfigurasi dan lingkungan yang "
    "digunakan dalam tugas besar ini.",
])

h2(doc, "I.5 Manfaat Penelitian")
numbered(doc, [
    "Bagi penulis, tugas besar ini menjadi latihan mengonfigurasi layanan cloud "
    "nyata mulai dari instance, jaringan, basis data, hingga load balancer.",
    "Bagi laboratorium, aplikasi LabKu dapat digunakan sebagai contoh pencatatan "
    "peminjaman alat yang terpusat dan dapat diakses melalui satu alamat.",
    "Bagi pembaca, laporan ini menyediakan langkah konfigurasi dan skenario "
    "pengujian yang dapat direplikasi untuk kebutuhan serupa.",
])

h2(doc, "I.6 Persiapan")
body(doc, "Persiapan penelitian mencakup penyediaan akun cloud, instance, dan "
          "perangkat lunak pendukung. Seluruh instance menggunakan sistem operasi "
          "Ubuntu Server 24.04 LTS dan berada dalam satu Virtual Private Cloud "
          "(VPC) agar dapat saling berkomunikasi melalui alamat IP privat. Spesifikasi "
          "instance yang digunakan ditunjukkan pada Tabel I-1, sedangkan perangkat "
          "lunak yang dipasang ditunjukkan pada Tabel I-2.")
caption(doc, "Tabel", "I", "Spesifikasi instance yang digunakan")
make_table(doc,
           ["No", "Peran", "Nama Instance", "Tipe", "Sistem Operasi"],
           [
               ["1", "Load balancer", "labku-lb", "t3.micro", "Ubuntu Server 24.04 LTS"],
               ["2", "Webserver 1", "labku-web-1", "t3.micro", "Ubuntu Server 24.04 LTS"],
               ["3", "Webserver 2", "labku-web-2", "t3.micro", "Ubuntu Server 24.04 LTS"],
               ["4", "Database server", "labku-db", "t3.micro", "Ubuntu Server 24.04 LTS"],
           ],
           [1.0, 3.0, 3.2, 2.0, 4.8])
p = doc.add_paragraph()
r = p.add_run("[Sesuaikan tipe instance dengan kuota akun AWS yang digunakan, "
              "misalnya t2.micro pada AWS Academy.]")
set_font(r, size=10, italic=True, color=GREY)

caption(doc, "Tabel", "I", "Perangkat lunak yang digunakan")
make_table(doc,
           ["No", "Perangkat Lunak", "Versi", "Fungsi"],
           [
               ["1", "Nginx", "1.27", "Load balancer dan reverse proxy"],
               ["2", "Apache HTTP Server", "2.4", "Webserver pada instance web"],
               ["3", "PHP", "8.3", "Menjalankan aplikasi LabKu (ekstensi pdo_mysql)"],
               ["4", "MySQL", "8.0", "Database server terintegrasi"],
               ["5", "Docker dan Docker Compose", "28", "Rehearsal arsitektur di komputer lokal"],
               ["6", "Git", "2.51", "Version control kode dan konfigurasi"],
           ],
           [1.0, 4.2, 2.0, 6.8])
body(doc, "Kode aplikasi, skrip konfigurasi, dan pengujian otomatis disimpan pada "
          "repositori GitHub kelompok dengan alamat " + REPO + ". Akun admin awal "
          "yang disediakan pada data seed adalah admin dengan kata sandi admin123, "
          "sedangkan pengguna lain dapat mendaftar melalui halaman register.")

h2(doc, "I.7 Sistematika Penulisan")
body(doc, "Laporan ini disusun dengan sistematika yang ditunjukkan pada Tabel I-3.")
caption(doc, "Tabel", "I", "Sistematika penulisan laporan")
make_table(doc,
           ["Bab", "Isi"],
           [
               ["Bab I", "Pendahuluan dan persiapan penelitian"],
               ["Bab II", "Alur rencana proses dan rencana pengujian"],
               ["Bab III", "Konfigurasi dari awal hingga selesai"],
               ["Bab IV", "Hasil dan analisis pengujian"],
               ["Bab V", "Kesimpulan dan saran"],
           ],
           [2.0, 12.0])

# ---------------------------------------------------------------- BAB II
h1(doc, "BAB II ALUR RENCANA PROSES DAN PENGUJIAN")

h2(doc, "II.1 Arsitektur Sistem")
body(doc, "Arsitektur sistem terdiri atas empat instance yang saling terhubung "
          "dalam satu VPC. Pengguna mengakses satu alamat publik pada instance "
          "load balancer, kemudian Nginx meneruskan permintaan secara bergiliran ke "
          "webserver 1 atau webserver 2. Kedua webserver menjalankan kode aplikasi "
          "yang sama dan mengakses satu database MySQL pada instance terpisah. "
          "Bentuk arsitektur yang diusulkan ditunjukkan pada Gambar II-1.")
figure_placeholder(doc, "diagram arsitektur 4 instance (pengguna, load balancer, "
                        "web 1, web 2, database)", "II",
                   "Arsitektur sistem LabKu pada Amazon EC2")
body(doc, "Pada Gambar II-1 terlihat bahwa hanya instance load balancer yang "
          "menerima trafik publik melalui port 80. Instance webserver hanya dapat "
          "diakses dari security group load balancer, sedangkan instance database "
          "hanya menerima koneksi port 3306 dari security group webserver. "
          "Pembatasan ini menjaga agar tidak ada jalur akses langsung dari internet "
          "ke lapisan aplikasi maupun basis data.")

h2(doc, "II.2 Alur Rencana Proses")
body(doc, "Pengerjaan tugas besar dilakukan melalui tahapan berikut agar setiap "
          "komponen dapat diuji secara terpisah sebelum diintegrasikan.")
numbered(doc, [
    "Menyiapkan akun AWS, region, key pair, dan VPC.",
    "Membuat tiga security group: sg-lb, sg-web, dan sg-db.",
    "Meluncurkan empat instance sesuai peran pada Tabel I-1.",
    "Mengonfigurasi database server, membuat basis data, tabel, dan akun aplikasi "
    "yang dibatasi per alamat IP webserver.",
    "Men-deploy kode aplikasi pada kedua webserver dengan nilai INSTANCE_ID yang "
    "berbeda, lalu memverifikasi koneksi ke database.",
    "Mengonfigurasi load balancer Nginx dan memverifikasi pembagian trafik melalui "
    "endpoint health.",
    "Menjalankan skenario pengujian T1 sampai T8 dan mendokumentasikan hasilnya.",
])

h2(doc, "II.3 Rencana Pengujian")
body(doc, "Pengujian dirancang untuk membuktikan setiap ketentuan teknis tugas "
          "besar, mulai dari konektivitas basis data hingga perilaku failover. "
          "Rencana pengujian ditunjukkan pada Tabel II-1. Setiap pengujian "
          "menyertakan bukti berupa keluaran perintah atau tangkapan layar.")
caption(doc, "Tabel", "II", "Rencana pengujian sistem")
make_table(doc,
           ["Kode", "Pengujian", "Langkah Singkat", "Hasil yang Diharapkan"],
           [
               ["T1", "Konektivitas basis data", "Akses health.php pada kedua webserver",
                "Kedua instance melaporkan db bernilai up"],
               ["T2", "Round-robin load balancer", "Enam permintaan health.php melalui load balancer",
                "Instance bergantian 1, 2, 1, 2, 1, 2"],
               ["T3", "CRUD melalui load balancer", "Tambah, ubah, dan hapus alat serta peminjaman",
                "Data tersimpan dan konsisten di kedua instance"],
               ["T4", "Session lintas instance", "Login lalu muat ulang halaman sepuluh kali",
                "Tetap login meskipun instance berganti"],
               ["T5", "Failover", "Hentikan Apache pada webserver 1",
                "Layanan tetap hidup, semua permintaan dilayani webserver 2"],
               ["T6", "Recovery", "Nyalakan kembali webserver 1",
                "Trafik kembali bergantian ke kedua instance"],
               ["T7", "Isolasi basis data", "Coba koneksi port 3306 dari luar",
                "Koneksi ditolak karena hanya sg-web yang diizinkan"],
               ["T8", "Isolasi webserver", "Akses port 80 webserver langsung dari internet",
                "Akses ditolak karena hanya sg-lb yang diizinkan"],
           ],
           [1.2, 3.6, 4.8, 4.4])

h2(doc, "II.4 Pembagian Tugas")
body(doc, "Pembagian tugas anggota kelompok ditunjukkan pada Tabel II-2. Setiap "
          "anggota bertanggung jawab pada komponen yang berbeda agar konfigurasi "
          "dapat dijelaskan secara individual saat demonstrasi.")
caption(doc, "Tabel", "II", "Pembagian tugas anggota kelompok")
make_table(doc,
           ["No", "Nama", "NIM", "Kontribusi"],
           [
               ["1", "Muhammad Aqeel Jabbar", "102022580052",
                "Load balancer, webserver, dan penyusunan laporan"],
               ["2", "Arbi Laksmana Putra Rosydin", "102022580029",
                "Database server, pengembangan aplikasi, dan pengujian"],
           ],
           [1.0, 4.6, 3.0, 5.4])

h2(doc, "II.5 Lingkungan Rehearsal Lokal")
body(doc, "Sebelum deployment ke AWS, arsitektur diuji pada lingkungan rehearsal "
          "lokal untuk memastikan konfigurasi load balancer dan aplikasi berfungsi. "
          "Lingkungan ini terdiri atas satu container MySQL, dua proses PHP yang "
          "mewakili dua webserver dengan nilai INSTANCE_ID berbeda, dan satu "
          "container Nginx sebagai load balancer. Berkas docker-compose.yml "
          "menjalankan kedua webserver dari satu image yang sama (labku-web:1.0) "
          "agar konsisten dengan prinsip satu kode aplikasi untuk banyak instance.")

# ---------------------------------------------------------------- BAB III
h1(doc, "BAB III KONFIGURASI DARI AWAL HINGGA SELESAI")

h2(doc, "III.1 Pembuatan Security Group")
body(doc, "Security group dibuat terlebih dahulu agar instance hanya dapat "
          "berkomunikasi sesuai perannya. Tiga security group yang digunakan adalah "
          "sg-lb untuk instance load balancer, sg-web untuk kedua webserver, dan "
          "sg-db untuk instance database. Aturan masuk yang diterapkan ditunjukkan "
          "pada Tabel III-1.")
caption(doc, "Tabel", "III", "Aturan inbound security group")
make_table(doc,
           ["Security Group", "Protokol/Port", "Sumber", "Fungsi"],
           [
               ["sg-lb", "TCP 80", "0.0.0.0/0", "Akses publik ke load balancer"],
               ["sg-lb", "TCP 22", "IP administrator", "SSH ke instance"],
               ["sg-web", "TCP 80", "sg-lb", "Trafik hanya dari load balancer"],
               ["sg-web", "TCP 22", "IP administrator", "SSH ke instance"],
               ["sg-db", "TCP 3306", "sg-web", "Koneksi basis data dari webserver"],
               ["sg-db", "TCP 22", "IP administrator", "SSH ke instance"],
           ],
           [3.0, 2.6, 3.4, 5.0])
figure_placeholder(doc, "tangkapan layar aturan inbound sg-lb, sg-web, sg-db",
                   "III", "Aturan security group pada AWS Management Console")
body(doc, "Aturan pada Tabel III-1 memastikan bahwa port 80 pada webserver tidak "
          "terbuka ke internet dan port 3306 pada database hanya menerima koneksi "
          "dari kedua webserver. Dengan demikian, satu-satunya jalur masuk pengguna "
          "adalah melalui load balancer.")

h2(doc, "III.2 Peluncuran Instance")
body(doc, "Empat instance diluncurkan menggunakan AMI Ubuntu Server 24.04 LTS "
          "dengan key pair yang sama, lalu masing-masing dipasangi security group "
          "sesuai perannya. Alamat IP privat setiap instance dicatat untuk dipakai "
          "pada konfigurasi database, webserver, dan load balancer. Daftar instance "
          "beserta alamat IP ditunjukkan pada Tabel III-2.")
caption(doc, "Tabel", "III", "Daftar instance dan alamat IP")
make_table(doc,
           ["Instance", "Peran", "Private IP", "Public IP"],
           [
               ["labku-lb", "Load balancer", "[isi]", "[isi]"],
               ["labku-web-1", "Webserver", "[isi]", "[isi]"],
               ["labku-web-2", "Webserver", "[isi]", "[isi]"],
               ["labku-db", "Database", "[isi]", "[isi]"],
           ],
           [3.0, 3.0, 4.0, 4.0])
p = doc.add_paragraph()
r = p.add_run("[Isi tabel dengan alamat IP aktual setelah instance diluncurkan. "
              "Alamat publik AWS dapat berubah setelah instance dihentikan dan "
              "dinyalakan kembali.]")
set_font(r, size=10, italic=True, color=GREY)

h2(doc, "III.3 Konfigurasi Database Server")
body(doc, "Database server dipasangi MySQL 8.0 dan dikonfigurasi agar hanya "
          "mendengarkan pada alamat IP privat instance. Skrip setup-db.sh membuat "
          "basis data labku, menjalankan skema dan data seed, lalu membuat akun "
          "labapp yang hanya boleh terhubung dari dua alamat IP webserver. Perintah "
          "yang dijalankan pada instance database ditunjukkan pada Kode III-1.")
code(doc, "# dijalankan pada instance labku-db\n"
          "sudo APP_PASS='kata-sandi-kuat' bash deploy/setup-db.sh \\\n"
          "     172.31.10.11 172.31.10.12\n\n"
          "# hasil konfigurasi MySQL (ringkas)\n"
          "[mysqld]\n"
          "bind-address = 172.31.10.20\n\n"
          "CREATE USER 'labapp'@'172.31.10.11' IDENTIFIED BY '...';\n"
          "CREATE USER 'labapp'@'172.31.10.12' IDENTIFIED BY '...';\n"
          "GRANT SELECT, INSERT, UPDATE, DELETE ON labku.* TO 'labapp'@'172.31.10.11';")
p = doc.add_paragraph()
r = p.add_run("Kode III-1 Konfigurasi database server")
set_font(r, size=10, italic=True, color=GREY, )
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
body(doc, "Basis data labku terdiri atas lima tabel yang mendukung autentikasi, "
          "data anggota kelompok, inventaris, transaksi peminjaman, dan session. "
          "Struktur tabel tersebut ditunjukkan pada Tabel III-3.")
caption(doc, "Tabel", "III", "Struktur tabel basis data labku")
make_table(doc,
           ["Tabel", "Kolom Utama", "Fungsi"],
           [
               ["users", "id, username, password_hash, nama", "Akun pengguna dan autentikasi"],
               ["anggota", "id, nim, nama, peran", "Data anggota kelompok pada footer"],
               ["alat", "id, kode, nama, kategori, jumlah, kondisi, lokasi", "Inventaris alat laboratorium"],
               ["peminjaman", "id, alat_id, peminjam, nim, tgl_pinjam, tgl_kembali, status", "Transaksi peminjaman"],
               ["sessions", "id, data, updated_at", "Session PHP lintas instance"],
           ],
           [2.6, 6.4, 5.0])

h2(doc, "III.4 Konfigurasi Webserver")
body(doc, "Kedua webserver memasang Apache dan PHP dengan ekstensi pdo_mysql. "
          "Skrip setup-web.sh menyalin kode aplikasi ke direktori web, mengatur "
          "variabel lingkungan koneksi basis data, dan menentukan INSTANCE_ID yang "
          "berbeda untuk setiap instance. Perintah yang dijalankan pada webserver "
          "ditunjukkan pada Kode III-2.")
code(doc, "# webserver 1\n"
          "sudo APP_PASS='kata-sandi-kuat' bash deploy/setup-web.sh 172.31.10.20 1\n\n"
          "# webserver 2\n"
          "sudo APP_PASS='kata-sandi-kuat' bash deploy/setup-web.sh 172.31.10.20 2\n\n"
          "# potongan konfigurasi Apache\n"
          "<VirtualHost *:80>\n"
          "    DocumentRoot /var/www/html\n"
          "    SetEnv DB_HOST 172.31.10.20\n"
          "    SetEnv DB_NAME labku\n"
          "    SetEnv INSTANCE_ID 1\n"
          "</VirtualHost>")
p = doc.add_paragraph()
r = p.add_run("Kode III-2 Konfigurasi webserver")
set_font(r, size=10, italic=True, color=GREY)
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
body(doc, "Nilai INSTANCE_ID dibaca aplikasi dari variabel lingkungan dan "
          "ditampilkan sebagai penanda instance pada header setiap halaman. Kode "
          "aplikasi yang sama digunakan pada kedua instance sehingga pembaruan "
          "cukup dilakukan sekali pada repositori, sedangkan perbedaan perilaku "
          "hanya berasal dari variabel lingkungan tersebut.")

h2(doc, "III.5 Konfigurasi Load Balancer")
body(doc, "Instance load balancer memasang Nginx dan dikonfigurasi sebagai reverse "
          "proxy dengan dua upstream, yaitu kedua alamat IP privat webserver. "
          "Konfigurasi tersebut ditunjukkan pada Kode III-3. Algoritme yang "
          "digunakan adalah round-robin bawaan Nginx, sedangkan mekanisme failover "
          "memanfaatkan parameter max_fails, fail_timeout, dan proxy_next_upstream.")
code(doc, "upstream labku_web {\n"
          "    server 172.31.10.11:80 max_fails=2 fail_timeout=5s;\n"
          "    server 172.31.10.12:80 max_fails=2 fail_timeout=5s;\n"
          "}\n\n"
          "server {\n"
          "    listen 80 default_server;\n"
          "    location / {\n"
          "        proxy_pass http://labku_web;\n"
          "        proxy_set_header Host $host;\n"
          "        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;\n"
          "        proxy_next_upstream error timeout http_502 http_503 http_504;\n"
          "        proxy_connect_timeout 3s;\n"
          "        proxy_read_timeout 15s;\n"
          "    }\n"
          "}")
p = doc.add_paragraph()
r = p.add_run("Kode III-3 Konfigurasi load balancer Nginx")
set_font(r, size=10, italic=True, color=GREY)
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
body(doc, "Nginx dijalankan dengan satu worker process agar pembagian trafik "
          "bergantian terlihat sejak permintaan pertama. Ketika worker process "
          "lebih dari satu, setiap worker memulai round-robin dari upstream "
          "pertama sehingga beberapa permintaan awal dapat terlihat selalu menuju "
          "instance yang sama.")

h2(doc, "III.6 Kode Inti Aplikasi")
body(doc, "Aplikasi LabKu menggunakan PDO dengan prepared statement untuk seluruh "
          "operasi basis data. Salah satu bagian penting adalah session handler "
          "yang menyimpan session di tabel sessions sehingga status login tidak "
          "bergantung pada instance yang melayani permintaan. Potongan kode "
          "tersebut ditunjukkan pada Kode III-4.")
code(doc, "final class DbSessionHandler implements SessionHandlerInterface {\n"
          "    public function read(string $id): string|false {\n"
          "        $st = db()->prepare('SELECT data FROM sessions WHERE id = ?');\n"
          "        $st->execute([$id]);\n"
          "        return $st->fetch()['data'] ?? '';\n"
          "    }\n"
          "    public function write(string $id, string $data): bool {\n"
          "        db()->prepare('INSERT INTO sessions (id, data, updated_at)\n"
          "            VALUES (?, ?, NOW())\n"
          "            ON DUPLICATE KEY UPDATE data = VALUES(data)')->execute([$id, $data]);\n"
          "        return true;\n"
          "    }\n"
          "}")
p = doc.add_paragraph()
r = p.add_run("Kode III-4 Session handler berbasis basis data")
set_font(r, size=10, italic=True, color=GREY)
p.alignment = WD_ALIGN_PARAGRAPH.CENTER

h2(doc, "III.7 Verifikasi Pasca Konfigurasi")
body(doc, "Setelah seluruh layanan berjalan, verifikasi dilakukan menggunakan "
          "endpoint health.php yang melaporkan status koneksi basis data dan "
          "instance yang melayani permintaan. Perintah verifikasi ditunjukkan pada "
          "Kode III-5.")
code(doc, "# dari komputer pengguna\n"
          "for i in 1 2 3 4 5 6; do\n"
          "  curl -s http://<IP_PUBLIK_LOAD_BALANCER>/health.php\n"
          "  echo\n"
          "done\n\n"
          "# contoh keluaran\n"
          '{"status":"ok","instance":"1","db":"up"}\n'
          '{"status":"ok","instance":"2","db":"up"}')
p = doc.add_paragraph()
r = p.add_run("Kode III-5 Verifikasi konektivitas dan load balancing")
set_font(r, size=10, italic=True, color=GREY)
p.alignment = WD_ALIGN_PARAGRAPH.CENTER

# ---------------------------------------------------------------- BAB IV
h1(doc, "BAB IV HASIL DAN ANALISIS PENGUJIAN")

h2(doc, "IV.1 Hasil Pengujian")
body(doc, "Pengujian dijalankan sesuai rencana pada Tabel II-1. Hasil yang "
          "diperoleh pada lingkungan rehearsal lokal dan hasil pada instance AWS "
          "dirangkum pada Tabel IV-1. Kolom hasil AWS diisi setelah deployment "
          "selesai agar laporan memuat bukti dari lingkungan cloud yang sebenarnya.")
caption(doc, "Tabel", "IV", "Hasil pengujian sistem")
make_table(doc,
           ["Kode", "Pengujian", "Hasil Rehearsal Lokal", "Hasil pada AWS"],
           [
               ["T1", "Konektivitas basis data", "Kedua instance melaporkan db bernilai up", "[isi]"],
               ["T2", "Round-robin", "Urutan instance 1, 2, 1, 2, 1, 2", "[isi]"],
               ["T3", "CRUD melalui load balancer", "Seluruh operasi berhasil, data konsisten", "[isi]"],
               ["T4", "Session lintas instance", "10 dari 10 permintaan tetap login", "[isi]"],
               ["T5", "Failover", "Webserver 1 dihentikan, 4 dari 4 permintaan dilayani webserver 2", "[isi]"],
               ["T6", "Recovery", "Trafik kembali bergantian setelah webserver 1 dinyalakan", "[isi]"],
               ["T7", "Isolasi basis data", "Port 3306 tidak terbuka ke publik sesuai aturan security group", "[isi]"],
               ["T8", "Isolasi webserver", "Port 80 webserver tidak dapat diakses langsung", "[isi]"],
           ],
           [1.2, 3.6, 6.4, 2.8])
figure_placeholder(doc, "tangkapan layar hasil curl health.php melalui load balancer "
                        "yang menunjukkan instance 1 dan 2 bergantian",
                   "IV", "Bukti pembagian trafik round-robin pada load balancer")
figure_placeholder(doc, "tangkapan layar halaman aplikasi saat webserver 1 dihentikan "
                        "dan penanda instance menunjukkan webserver 2",
                   "IV", "Bukti failover ketika salah satu webserver berhenti")
body(doc, "Pengujian otomatis pada lingkungan rehearsal juga dijalankan melalui "
          "skrip tests/smoke.sh. Skrip tersebut mencakup pemeriksaan round-robin, "
          "login, session lintas instance, operasi CRUD alat dan peminjaman, "
          "pendaftaran pengguna baru, serta penolakan permintaan tanpa token CSRF. "
          "Seluruh 23 pemeriksaan dinyatakan lulus.")

h2(doc, "IV.2 Analisis Load Balancing")
body(doc, "Hasil pengujian T2 menunjukkan bahwa permintaan melalui load balancer "
          "dilayani secara bergantian oleh kedua webserver. Perilaku ini sesuai "
          "dengan algoritme round-robin Nginx yang memilih upstream berikutnya "
          "untuk setiap permintaan baru. Penanda instance pada header halaman "
          "mempermudah verifikasi karena pengguna dapat melihat instance yang "
          "melayani permintaan tanpa membuka log server.")
body(doc, "Pembagian trafik juga terlihat pada antarmuka aplikasi ketika halaman "
          "dimuat ulang beberapa kali; badge INSTANCE berganti antara 1 dan 2. "
          "Dengan konfigurasi satu worker process, urutan pergantian konsisten "
          "sejak permintaan pertama sehingga bukti pengujian mudah "
          "didokumentasikan.")

h2(doc, "IV.3 Analisis Failover")
body(doc, "Pada pengujian T5, layanan Apache pada webserver 1 dihentikan. "
          "Load balancer mendeteksi kegagalan koneksi, menandai upstream tersebut "
          "gagal sementara, lalu mengalihkan seluruh permintaan ke webserver 2. "
          "Empat permintaan berturut-turut tetap memperoleh respons dengan status "
          "ok dan penanda instance 2. Perilaku ini menunjukkan bahwa parameter "
          "max_fails dan fail_timeout bekerja sesuai konfigurasi.")
body(doc, "Setelah webserver 1 dinyalakan kembali, load balancer mencoba "
          "menggunakan upstream tersebut pada kesempatan berikutnya. Pengujian T6 "
          "menunjukkan trafik kembali bergantian setelah masa fail_timeout "
          "berakhir. Mekanisme ini membuat layanan tetap tersedia meskipun terjadi "
          "gangguan pada salah satu instance webserver.")

h2(doc, "IV.4 Analisis Session dan Konsistensi Data")
body(doc, "Karena kedua webserver memakai satu basis data, session login disimpan "
          "pada tabel sessions dan dibaca oleh instance mana pun yang melayani "
          "permintaan. Pengujian T4 menunjukkan pengguna tetap login pada sepuluh "
          "permintaan berturut-turut meskipun instance yang melayani berganti. "
          "Tanpa penyimpanan session terpusat, pengguna akan ter-logout setiap kali "
          "trafik berpindah instance.")
body(doc, "Konsistensi data juga terjaga karena seluruh operasi CRUD diarahkan ke "
          "satu database yang sama. Perubahan yang dilakukan melalui webserver 1 "
          "langsung terlihat ketika halaman dimuat melalui webserver 2. Dengan "
          "demikian, integrated database memenuhi kebutuhan konsistensi untuk "
          "skenario tugas besar ini.")

h2(doc, "IV.5 Pembahasan Keterbatasan")
body(doc, "Arsitektur yang dibangun masih memiliki dua titik kegagalan tunggal, "
          "yaitu instance load balancer dan instance database. Jika salah satu "
          "instance tersebut berhenti, layanan akan terganggu meskipun kedua "
          "webserver dalam keadaan sehat. Keterbatasan ini dapat diatasi pada "
          "pengembangan lanjutan dengan layanan load balancer terkelola dan basis "
          "data terkelola yang memiliki replika.")
body(doc, "Selain itu, pengujian belum mencakup beban trafik besar, pengujian "
          "keamanan, dan penggunaan HTTPS. Konfigurasi saat ini difokuskan pada "
          "pembuktian ketentuan tugas besar, yaitu webserver pada instance, "
          "database server pada instance, dan load balancer dengan dua jalur "
          "instance.")

# ---------------------------------------------------------------- BAB V
h1(doc, "BAB V KESIMPULAN DAN SARAN")

h2(doc, "V.1 Kesimpulan")
body(doc, "Berdasarkan perancangan, konfigurasi, dan pengujian yang telah "
          "dilakukan, dapat disimpulkan sebagai berikut.")
numbered(doc, [
    "Aplikasi LabKu berhasil diimplementasikan dengan operasi CRUD, autentikasi, "
    "pendaftaran pengguna, dan koneksi ke database MySQL pada instance terpisah.",
    "Load balancer Nginx dengan dua jalur webserver terbukti membagi trafik secara "
    "bergantian, yang ditunjukkan oleh penanda instance pada antarmuka dan "
    "keluaran endpoint health.",
    "Failover berjalan sesuai rancangan karena layanan tetap dapat diakses ketika "
    "salah satu webserver dihentikan, dan trafik kembali normal setelah instance "
    "tersebut dipulihkan.",
    "Penyimpanan session di basis data menjaga status login pengguna meskipun "
    "permintaan dilayani oleh instance yang berbeda.",
])

h2(doc, "V.2 Saran")
numbered(doc, [
    "Mengganti load balancer pada satu instance dengan layanan terkelola seperti "
    "Application Load Balancer agar tidak menjadi titik kegagalan tunggal.",
    "Menggunakan basis data terkelola dengan replika untuk meningkatkan "
    "ketersediaan dan melakukan pencadangan otomatis.",
    "Menambahkan HTTPS, pembatasan akses administratif yang lebih ketat, dan "
    "penggantian kata sandi bawaan sebelum sistem digunakan secara nyata.",
    "Melakukan pengujian beban dan pemantauan terpusat untuk mengukur kinerja "
    "ketika jumlah pengguna meningkat.",
])

# ---------------------------------------------------------------- DAFTAR PUSTAKA
h1(doc, "DAFTAR PUSTAKA")
for item in [
    "Amazon Web Services. (n.d.). Amazon EC2 user guide for Linux instances. "
    "Retrieved December 20, 2026, from https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/",
    "Docker. (n.d.). Compose file reference. Retrieved December 20, 2026, from "
    "https://docs.docker.com/compose/compose-file/",
    "Nginx. (n.d.). NGINX reverse proxy. Retrieved December 20, 2026, from "
    "https://docs.nginx.com/nginx/admin-guide/web-server/reverse-proxy/",
    "Oracle. (n.d.). MySQL 8.0 reference manual. Retrieved December 20, 2026, from "
    "https://dev.mysql.com/doc/refman/8.0/en/",
    "PHP Group. (n.d.). PDO::__construct. Retrieved December 20, 2026, from "
    "https://www.php.net/manual/en/pdo.construct.php",
    "Tim Pengampu BBK3CAB3. (2026). Panduan Tugas Besar BBK3CAB3 Komputasi Awan. "
    "Program Studi Sistem Informasi, Universitas Telkom.",
]:
    p = doc.add_paragraph(item, style="Daftar Pustaka")

# ---------------------------------------------------------------- LAMPIRAN
p = doc.add_paragraph(style="Judul Lampiran")
r = p.add_run("LAMPIRAN A DOKUMENTASI PENGUJIAN")
set_font(r, size=12, bold=True)
body(doc, "Lampiran ini memuat tangkapan layar pengujian T1 sampai T8 yang "
          "disebutkan pada Bab IV. Setiap gambar diberi keterangan sesuai kode "
          "pengujian agar mudah ditelusuri.")
for i, (kode, judul) in enumerate([
        ("T1", "Konektivitas basis data pada kedua webserver"),
        ("T2", "Round-robin melalui load balancer"),
        ("T3", "Operasi CRUD melalui load balancer"),
        ("T4", "Session lintas instance"),
        ("T5", "Failover saat webserver 1 dihentikan"),
        ("T6", "Recovery setelah webserver 1 dinyalakan"),
        ("T7", "Isolasi basis data"),
        ("T8", "Isolasi webserver")], start=1):
    figure_placeholder(doc, f"tangkapan layar pengujian {kode}", "A",
                       f"Pengujian {kode}: {judul}")

p = doc.add_paragraph(style="Judul Lampiran")
r = p.add_run("LAMPIRAN B KONFIGURASI LENGKAP")
set_font(r, size=12, bold=True)
body(doc, "Berkas konfigurasi lengkap tersedia pada repositori " + REPO +
          ". Berkas utama yang digunakan dalam pengerjaan tugas besar ini adalah "
          "sebagai berikut.")
bullets(doc, [
    "deploy/setup-db.sh untuk konfigurasi database server dan akun aplikasi.",
    "deploy/setup-web.sh untuk konfigurasi Apache, PHP, dan variabel lingkungan.",
    "deploy/setup-lb.sh untuk konfigurasi Nginx sebagai load balancer.",
    "sql/schema.sql dan sql/seed.sql untuk struktur dan data awal basis data.",
    "docker-compose.yml untuk rehearsal arsitektur pada komputer lokal.",
    "tests/smoke.sh untuk pengujian otomatis alur aplikasi.",
])

p = doc.add_paragraph(style="Judul Lampiran")
r = p.add_run("LAMPIRAN C DOKUMENTASI PENGGUNAAN AI")
set_font(r, size=12, bold=True)
body(doc, "Sesuai ketentuan transparansi etika akademik, lampiran ini memuat "
          "tangkapan layar penggunaan alat bantu AI selama pengerjaan, mencakup "
          "instruksi yang diberikan dan keluaran yang dimanfaatkan. [Tempel "
          "tangkapan layar prompt dan output AI di sini, lalu jelaskan bagian mana "
          "yang digunakan dan bagaimana hasilnya disunting.]")
figure_placeholder(doc, "tangkapan layar percakapan dengan alat bantu AI", "C",
                   "Dokumentasi penggunaan alat bantu AI")

# Minta Word memperbarui semua field (TOC, SEQ) saat dokumen dibuka
settings = doc.settings.element
uf = settings.find(qn("w:updateFields"))
if uf is None:
    uf = OxmlElement("w:updateFields")
    settings.insert(0, uf)
uf.set(qn("w:val"), "true")

doc.save(OUT)
print("saved:", OUT)
