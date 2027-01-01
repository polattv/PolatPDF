"""Arayüz testi: gerçek pencerede, taklit fare/klavye olaylarıyla. Çalıştır: python test_arayuz.py"""
import os, sys, tempfile, time

_gecici = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
os.environ["APPDATA"] = K = _gecici.name  # kullanıcının ayarlarına, son açılanlarına dokunma (içe aktarmadan önce)
import pymupdf
import pdf_duzenleyici as m
import pdf_islemleri as pi

sorular, cevap = [], [True]


def _sor(*a, **k):
    sorular.append(a)
    return cevap[0]


for ad in ("askyesno", "showerror", "showinfo", "showwarning"):
    setattr(m.messagebox, ad, _sor)
yol = os.path.join(K, "a.pdf")
d = pymupdf.open()
for _ in range(30):
    d.new_page().insert_text((72, 100), "deneme 123")
d.save(yol)
u = m.Uygulama()
hatalar = []
u.pen.report_callback_exception = lambda *a: hatalar.append(a)
u.pen.update()
u.ac(yol)
u.pen.update()
t, Y, fare = u.tuval, 300, [300]
t.winfo_pointery = lambda: fare[0]  # gerçek imleci oynatma


def bekle(sn):
    son = time.monotonic() + sn
    while time.monotonic() < son:
        u.pen.update()
        time.sleep(0.004)


def tikla(b=2, birak=True):
    t.event_generate(f"<ButtonPress-{b}>", x=300, y=Y, rootx=300, rooty=Y)
    if birak:
        t.event_generate(f"<ButtonRelease-{b}>", x=300, y=Y, rootx=300, rooty=Y)


def basla():
    fare[0] = Y
    tikla()
    assert u.oto and u.oto_isaret.winfo_manager()


# ---------- otomatik kaydırma ----------
u.yakinlik(1.5)
u.git(0)
bekle(0.2)
imlec, y = str(t.cget("cursor")), lambda: t.canvasy(0)
basla()
y0 = y()
bekle(0.2)
assert y() == y0  # işaretin üstünde durur
fare[0] = Y + 60
bekle(0.4)
yavas = y() - y0
fare[0], a = Y + 200, y()
bekle(0.4)
assert 0 < yavas < y() - a  # uzaklaşınca hızlanır
fare[0], a = Y - 150, y()
bekle(0.3)
assert y() < a
tikla(1)
assert not u.oto and not u.bas and str(t.cget("cursor")) == imlec and not t.grab_current()
basla()
tikla()
assert not u.oto  # ikinci orta tık durdurur
basla()
t.event_generate("<MouseWheel>", delta=-120)
assert not u.oto
fare[0] = Y
tikla(birak=False)
fare[0] = Y + 80
bekle(0.1)
t.event_generate("<ButtonRelease-2>", x=300, y=Y)
assert not u.oto  # basılı tutup bırakınca durur
u.surekli = False
u.yakinlik(1.5)
u.git(0)
bekle(0.1)
basla()
fare[0] = Y + 400
bekle(2.5)
assert 1 <= u.sayfa <= 4, u.sayfa  # tek sayfa görünümünde sonraki sayfalara geçer
u.oto_dur()
u.surekli = True
u.ciz()

# ---------- Caps Lock ----------
cagri, asil = [], {ad: getattr(u, ad) for ad in ("kaydet", "geri_al", "farkli_kaydet", "kopyala")}
for ad in asil:
    setattr(u, ad, lambda ad=ad: cagri.append(ad))
t.focus_force()
u.pen.update()
for harf, durum in ("S4", "S6", "Z6", "C6", "S5", "S7"):  # 4: Ctrl, 2: Caps Lock, 1: Shift
    t.event_generate("<Key>", keycode=ord(harf), state=int(durum))
u.pen.update()
assert cagri == ["kaydet", "kaydet", "geri_al", "kopyala", "farkli_kaydet", "farkli_kaydet"], cagri
for ad, f in asil.items():
    setattr(u, ad, f)

# ---------- resimlere: üstüne yazmadan önce sorar ----------
u.git(0)
u.secili_sayfalar = {0}
m.filedialog.askdirectory = lambda **k: K
with open(os.path.join(K, "a_1.png"), "wb") as f:
    f.write(b"ESKI")
cevap[0] = False
sorular.clear()
u.resimlere("png")
with open(os.path.join(K, "a_1.png"), "rb") as f:
    assert sorular and f.read() == b"ESKI"

# ---------- engellenen işlem: belge aynen kalır, hata gösterilir ----------
def engel():
    u.doc[0].insert_text((72, 300), "YARIM")
    raise ValueError("engel")


sorular.clear()
assert not u.degisiklik(engel) and sorular and "YARIM" not in u.doc[0].get_text() and not u.degisti

# ---------- e-imzalı belge: sormadan kaydetmez ----------
u.doc.xref_set_key(u.doc.pdf_catalog(), "AcroForm", "<</SigFlags 3/Fields[]>>")
u.doc.update_object(u.doc.get_new_xref(), "<</Type/Sig/ByteRange[0 1 2 3]>>")
with open(yol, "rb") as f:
    once = f.read()
sorular.clear()
assert not u.kaydet_yola(yol) and len(sorular) == 1
with open(yol, "rb") as f:
    assert f.read() == once
cevap[0] = True
assert u.kaydet_yola(yol) and u.kaydet_yola(yol) and len(sorular) == 2  # onaydan sonra bir daha sormaz

# ---------- kaydedilemeyen dosya: belge sağlam kalır ----------
u.doc.set_xml_metadata("<x>1</x>")
asil_degistir = os.replace


def kilitli(*a):
    raise PermissionError("dosya kilitli")


os.replace = kilitli
assert not u.kaydet_yola(os.path.join(K, "b.pdf"))
os.replace = asil_degistir
assert u.doc.get_xml_metadata() == "<x>1</x>" and "deneme" in u.doc[0].get_text()

# ---------- her yerde karart: yalnız notta geçen yazı da bulunur ----------
pi.not_ekle(u.doc[0], pymupdf.Point(300, 300), "NOTTAKI 555")
m.simpledialog.askstring = lambda *a, **k: " NOTTAKI 555 "
u.bulunanlari_karart()
assert not list(u.doc[0].annots()) and u.degisti

# ---------- beklenmeyen hata: bir kez gösterilir, dosyaya yazılır ----------
sorular.clear()
for _ in range(2):
    try:
        raise RuntimeError("deneme hatası")
    except RuntimeError as e:
        u.beklenmeyen_hata(type(e), e, e.__traceback__)
assert len(sorular) == 1 and os.path.exists(os.path.join(m.AYAR_KLASORU, "son_hata.txt"))

assert not hatalar, hatalar
u.doc.close()
u.pen.destroy()
_gecici.cleanup()
assert not os.path.exists(K)
print("Arayüz testi geçti.")
