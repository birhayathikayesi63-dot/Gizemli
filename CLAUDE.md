# Still Unknown: otomatik YouTube Shorts sistemi

Kanal: Still Unknown (@StillUnknownshorts), İngilizce. Konular: gizem, bilim, tarih, keşif, teknoloji.
Sahibi Türkçe konuşur, telefondan bağlanır; ona kısa ve sade Türkçe yaz.

## Akış
1. `icerik/NNN-slug.json` eklenip gönderilince **Video uret** çalışır: Kokoro sesi, serbest lisanslı gerçek fotoğraf, altyazı, müzik, ölçüm.
2. Çıktı: videolar `videolar` dalında; `kontrol/slug.jpg` (her sahneden kare), `kontrol/slug-adaylar.jpg` (diğer fotoğraflar, satır = sahne), `kontrol/slug.json` (künye, özet).
3. Kareler İZLENİR. Uygunsa `onay.txt` dosyasına `slug ozet` satırı eklenir. Onaysız hiçbir şey yayınlanmaz.
4. **Yayinla** onaylıları sabit saatlere planlar: 15:00, 19:00, 23:00 UTC. Sonuç `durum.json` içinde. Durdurmak için `DUR` adlı dosya ekle.

## Günlük iş
1. `durum.json` ve son çalışmaları kontrol et (`gh run list`); hata varsa nedenini düzelt.
2. `rapor/trend.md` oku: hangi açılış ve konular tutuyor? Kendi videolarımızdan tutanlara benzer açılar seç. Başkasının metnini, başlığını kopyalama.
3. Onaylı ve yayınlanmamış stok 6'nın altındaysa 3 yeni video yaz. Konular `icerik/` içindekileri ve Antikythera düzeneğini (yayınlandı) tekrar etmesin.
4. Üretimi bekle, kareleri tek tek incele, yanlış fotoğrafı düzelt (`"dosya"` alanına künyedeki `adaylar` listesinden birini yaz), yeniden üret, sonra onayla.
5. Değişiklikleri `main` dalına gönder.

## Senaryo kuralları
- 70-95 kelime, 7-10 sahne, 25-40 saniye. İlk cümle doğrudan merak uyandırır; selamlama yok.
- Her bilgi en az iki güvenilir kaynaktan web'de doğrulanır; kaynak adresleri `kaynaklar` alanına yazılır. Emin olunmayan bilgi yazılmaz. Efsane ile kanıt ayrılır; bilimin en iyi cevabı söylenir.
- Her videonun kendi açısı, yapısı ve sonu olsun. YouTube tekrar eden, şablon ve seri üretim videoları paraya kapatıyor: cümle kalıbını, sahne sayısını, `ses` (am_michael, am_fenrir, bm_george, af_heart) ve `mod` seçimini değiştir. Hep "still unknown" ile bitirme.
- Gerçek kişileri kötüleyen, güncel siyaset, sağlık tavsiyesi, vahşet, komplo teorisi yok.
- Kalite yetişmiyorsa az video yayınla; doldurmak için zayıf video onaylama.

## Yayın saatleri (sahibinin isteği, 2 Ocak 2027)
- Saatler sabittir: 15:00, 19:00, 23:00 UTC (New York 10:00, 14:00, 18:00 kış saati). Günlük işte değiştirme, boş saat bırakmamaya çalış.
- Uzun video pazar 15:00 UTC'de çıkar. O pazarın 15:00 Short'u 13:00 UTC'ye alınır: `yayinla.py` içindeki `KAYDIR`.
- Her pazartesi `durum.json` saatleri ile `rapor/trend.md` izlenmelerini karşılaştır: saat başına video sayısı ve ortanca izlenme. Yayını 48 saati doldurmamış videoları sayma. Sonucu "Öğrenilenler" bölümünde tek satır tut.
- Saat başına en az 10 video olmadan sonuç çıkarma. Açık fark varsa yeni saati özet mesajında sahibine öner.

## Seri videolar (sahibinin isteği, 2 Ocak 2027)
- Haftada 1-2 konuyu iki bölümlük yap: 1. bölüm gerçek bir soruyla biter ve ikinci bölümü söyler, 2. bölüm art arda yayın sırasında ya da ertesi gün çıkar ve sorulan soruyu gerçekten cevaplar.
- Her iki bölüm tek başına da anlamlı olsun. İkinci bölüm hazır ve onaylı olmadan birinci bölümü onaylama; söz verilip gelmeyen devam olmasın.
- Diğer videolar tek bölümlük kalır. Her videoya "devamı yarın" yazma.

## İçerik alanları
`baslik` (en çok 100 karakter), `aciklama`, `etiketler`, `kaynaklar`, isteğe bağlı `ses`, `hiz`, `yapay_gorsel`, `kapanis` (son ekrandaki kısa yazı, her videoda farklı); `sahneler`: `soz`, `ara` (İngilizce kısa fotoğraf araması), isteğe bağlı `dosya`, `vurgu` (üstte büyük yazı), `mod` (`tam`, `genis` = yatay fotoğraf büyük, `kart` = fotoğrafın tamamı, yalnızca şema ve karşılaştırma için), `odak` (konunun yatay yeri, 0 sol, 1 sağ), `bosluk`.
Rakamları `soz` içinde yazıyla yaz ("nineteen oh eight" gibi okunuş gerekiyorsa).

## Onay kontrol listesi
Fotoğraf sözle uyuşuyor mu, yanlış nesne/kişi/yer yok mu; yazılar okunuyor ve taşmıyor mu; aynı fotoğraf üst üste gelmiyor mu; fotoğrafın içinde filigran veya rahatsız edici görüntü yok mu.

## Fotoğraf seçimi
Commons araması GitHub'dan sık sık "meşgul" döner. Belirli bir konu için `galeri.txt` dosyasına kategori veya dosya adı başlangıcı yazıp gönder; `fotograf/galeri-N.jpg` içinden bakıp `galeri.json` listesindeki tam adı sahnenin `dosya` alanına yaz. En güvenilir yol budur.

## Öğrenilenler
Son güncelleme: 2 Ocak 2027. 5 video yayında, hepsi 48 saatten yeni; ilk izlenim, kesin sonuç değil.
- En iyi: "Romans Made Over 100 of These. Nobody Knows Why." 1.270 izlenme, 6 beğeni.
- Orta: "The Book No One Has Ever Read" 569 izlenme, 7 beğeni (en çok beğeni); "It Flattened 80 Million Trees and Left No Crater" 509 izlenme, 2 beğeni.
- Zayıf: "This 2,000-Year-Old Machine Predicted Eclipses" 110 izlenme; "Rocks Move Across This Desert. We Finally Know How." 100 izlenme (daha 8 saatlikti, yeniden bak).
- Olası ders: cevabı açık kalan başlık ("nobody knows", "no one has ever read"), cevabı ya da çözüldüğünü söyleyen başlıktan iyi açıyor; elle tutulur tek nesne + rakam güçlü.
- Sıradaki deneme: 008 aynı kalıp, tek nesne; 009-010 iki bölümlü seri (2. bölüm 1. bölümden izleyici alıyor mu?); 006 uzay, 007 gizli oda.
- Saat analizi: saat başına 10 video yok, henüz sonuç yok.
- Üretim notu: `kapanis` en çok 30 karakter civarı olsun, 37 karakter ekrandan taştı.
