# Meraklı Sorular: çocuk kanalı günlük sistemi

Kanal: Meraklı Sorular (@meraklisorular-s6l), Türkçe, çocuklara özel. Dal: `cocuk-deneme` (main DEĞİL). Ses: Gemini Puck, canlı ve hafif peltek; sahibi seçti, değiştirme.
Sahibi Türkçe konuşur, telefondan bağlanır; kısa ve sade yaz.

## Akış
1. `cocuk/icerik/NNN-slug.json` gönder → **Cocuk video uret** sesi okutur, videoyu çizer. Yalnızca o gönderide değişen ve `durum.json` içinde olmayan videolar üretilir.
2. Video ve ses `cocuk-videolar` dalında; `cocuk/kontrol/slug.jpg` ve `slug.json` bu dalda.
3. Videoyu indir (`git fetch origin cocuk-videolar`, `git show FETCH_HEAD:AD.mp4 > /tmp/a.mp4`), ffmpeg ile saniyede 1-2 kare çıkarıp Read ile İZLE.
4. Uygunsa `cocuk/onay.txt` sonuna `slug ozet YYYY-MM-DDTHH:MM:SSZ` ekle ve gönder → **Cocuk yayinla** planlar. Sonuç `cocuk/durum.json`.
   Yayın saatleri: 14:00 ve 16:30 UTC (Türkiye 17.00 ve 19.30). Aynı saate iki video konmaz. Planlanmış videonun satırını değiştirme.
5. onay.txt'e yorum satırı (`# kontrol TARİH`) ekleyip göndermek yalnızca önceki yayınların durumunu yeniler.

## Senaryo
- 60-75 kelime, 9 sahne civarı, 30-38 saniye. Cümleler kısa, 5-9 yaş anlar. Selamlama yok; ilk cümle şaşırtır.
- Kurgu: şaşırtan gerçek → üç seçenekli soru → cevap → neden (3-4 sahne) → bir sürpriz daha → tatlı, akılda kalan kapanış.
- Her videonun açısı farklı olsun: açılış kalıbını, sorunun biçimini, sürprizi ve kapanışı değiştir. Aynı cümleleri tekrar kullanma; YouTube seri üretim videoları gelire kapatıyor. Konuları da çeşitlendir: hayvan, vücut, uzay, doğa, günlük eşyalar.
- Her bilgi en az iki güvenilir kaynaktan doğrulanır (`kaynaklar`). "Hep", "asla" gibi abartılardan kaçın.
- Yasak: korkutucu, şiddetli, üzücü görüntü; tehlikeli deney veya taklit edilebilecek riskli hareket; marka, çizgi film karakteri; gerçek çocukların fotoğrafı; "abone ol, beğen" baskısı; kişisel bilgi isteme.
- `siradaki`: sonraki videonun sorusu. Bir önceki videoda söz verilen soru gerçekten sıradaki video olmalı.
- Rakamları `soz` içinde yazıyla yaz.

## İçerik alanları
`baslik` (kısa soru), `aciklama`, `etiketler`, `kaynaklar`, `siradaki`, `sahneler`; isteğe bağlı `ek_kunye` (videoda görünen ama künyede çıkmayan fotoğraf, yani `ikinci`; örnek 001-flamingo).
Sahne: `soz`, `dosya` (Commons adı), `mod` (`tam` dikey tam ekran, `kart` yatay fotoğraf, `soru`), `bosluk` (.06; soru sahnesinde 1.1).
- `soru`: `ust` başlık, `secenek`: [[YAZI, simge]] ×3. YAZI, soz içinde geçen kelimeyle aynı olmalı. simge: `#renk` (damla), `GÜNEŞ`, `YAĞMUR`, `YEMEK` ya da boş.
- `parla`: [YAZI, söylenince çıkacağı kelimenin başı, isteğe bağlı y]. Cevap söylenmeden ekranda görünmesin. Yazı yüzü kapatıyorsa y=200-230.
- `odak` (0-1): `tam` modda konunun yatay yeri; baş ve yüz kadrajda kalmalı. `kirp`: [sol, üst, sağ, alt] oranları.
- `ikinci` + `donus`: o kelimede daire açılarak ikinci fotoğrafa geçer (yazılar GRİ/PEMBE sabittir, yalnızca 001 için).
- `efekt`: `pembe` renk dolar, başka değer (`soluk`) renk gider. `kalp`: 1-3 atan kalp, `dur`: "durur" kelimesinde durur.

## Fotoğraf
`galeri.txt` dosyasına kategori (`kategori:Category:X`) veya ad başlangıcı (`ilk:X`) yazıp gönder; `fotograf/galeri-N.jpg` sayfasından gözünle seç, tam adı `galeri.json` listesinden al.

## Onay listesi
Fotoğraf sözle uyuşuyor; hayvanın başı kesik değil; yazı yüzü kapatmıyor ve taşmıyor; seçenekler söylenince açılıyor; "duyulan" metin senaryoyla aynı (çalışma kaydında eşleşme en az 0.97); süre 28-42 sn; rahatsız edici veya korkutucu görüntü yok. Biri bile olmuyorsa düzelt ya da o gün az video yayınla.
