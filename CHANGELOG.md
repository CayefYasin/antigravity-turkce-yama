# Değişiklik Günlüğü / Changelog

Bu projedeki önemli değişiklikler bu dosyada belgelenmektedir. Format [Keep a Changelog](https://keepachangelog.com/tr/1.0.0/) ilkelerini temel alır.

All notable changes to this project are documented in this file. Format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

---

## [1.1.0] - 2026-12-23

### Doğrulanan Sürümler / Verified Versions
- **Google Antigravity Desktop:** `2.43.0`
- **Google Antigravity IDE:** `2.10.0`

### Eklenenler ve Güncellenenler / Added & Updated
- **Antigravity Desktop `2.43.0` Uyumluluğu:** `app.asar` içindeki 6 Electron kabuk dosyasının tamamında (`dist/main.js`, `dist/preload.js`, `dist/updater.js`, `dist/tray.js`, `dist/computer/desktopTrayController.js`, `dist/menu.js`) sıfır uyarıyla doğrulandı.
- **Desktop Ek Çevirileri (`%98,24`):** Google'ın `2.43.0` resmi `i18n/tr.json` kataloğu `7.410 / 7.577` anahtarı çeviriyor; kalan 15 çevrilebilir İngilizce metin `tr_overrides.json` dosyasına eklendi (**`725` → `740` kayıt**, toplam kapsam `7.444 / 7.577` anahtar). Önceki `2.42.0` kayıtları geriye dönük uyumluluk için korundu.
- **Pazar Yeri Eklentileri (`104` → `109`):** `2.43.0` ile eklenen *Stitch Design*, *Deep Review*, *GitHub* ve *Robotics Planning & Control* eklentilerinin açıklamaları ile güncellenen *CAD and Simulation* açıklaması `marketplace_tr.json` dosyasına eklendi.
- **Testler:** `tests/test_patcher.py` içindeki katalog sayıları (`740` / `109`) ve sentetik sürüm beklentileri (`2.43.0` / `2.44.0`) güncellendi.

---

## [1.0.2] - 2026-12-22

### Eklenenler ve Güncellenenler / Added & Updated
- **Desktop Eksik Anahtarları (`%98,28`):** Google'ın `i18n/en.json` kataloğunda İngilizce kalan son 3 çevrilebilir metin (`6177135892584594611`, `7715728223986736515`, `8096655690679978025`) `tr_overrides.json` dosyasına eklendi (**`722` → `725` kayıt**, `7.185 / 7.311` anahtar).
- **Ölçülen IDE Kapsamı Güncellendi (`%91,3`):** Antigravity IDE `2.10.0` ve VS Code Türkçe dil paketi `1.148` üzerinde yeniden ölçüldü: `15.124 / 16.558` metin (`14.858` VS Code + `266` Antigravity özel eşleşmesi, `239` kural).
- **İsteğe Bağlı `rules/GEMINI.md` Kuralı:** Canlı ajan durum açıklamalarının (`focus`, `toolSummary`, `steps`) da Türkçe görünmesi için isteğe bağlı kural dosyası eklendi ve README'ye kurulum yönergeleri yazıldı.
- **Testler:** `tests/test_patcher.py` içinde `tr_overrides.json` beklentisi `725` olarak güncellendi ve `rules/GEMINI.md` varlık/UTF-8 testi eklendi.

---

## [1.0.1] - 2026-12-22

### Düzeltilenler ve Eklenenler / Fixed & Added
- **Antigravity IDE Üst Menü Çubuğu:** `vs/workbench/browser/parts/titlebar/menubarControl` modülü için 9 yeni çeviri eklendi (`Dosya`, `Düzenle`, `Seçim`, `Görünüm`, `Git`, `Terminal`, `Yardım`, `Çalışma Alanı`, `Tercihler`). Toplam IDE özel çeviri sayısı **`230` → `239`**.
- **Antigravity IDE Gömülü Ajan Paneli (`out/main.js`):** Sağ taraftaki Ajan Paneli'nin (karşılama ekranı, *Proje Yok*, istem kutusu ve eklenti/pazar yeri katmanı) Türkçe açılması için `out/main.js` içine güvenli `i18n/en.json` → `i18n/tr.json` yönlendirmesi ve ek çeviri kancası eklendi. `product.json` checksum listesinde yer almadığından `[Unsupported]` uyarısı vermez; otomatik yedeklenir ve güncelleme güvenlik kilidiyle geri alınabilir.
- **Genişletilmiş Testler:** `tests/test_patcher.py` içine IDE `out/main.js` yamalama, idempotency, geri yükleme ve güncelleme güvenliği testleri eklendi.

---

## [1.0.0] - 2026-12-22

### Doğrulanan Sürümler / Verified Versions
- **Google Antigravity Desktop:** `2.42.0`
- **Google Antigravity IDE:** `2.10.0`

### Eklenenler / Added
- **Desktop Yerelleştirme (`%98,24`):** Google'ın gömülü resmi `i18n/tr.json` kataloğu etkinleştirildi ve eksik kalan `722` anahtar `tr_overrides.json` ile tamamlandı (`7.182 / 7.311` anahtar).
- **Electron Kabuk Çevirileri (`%100`):** Üst menüler (*Dosya, Düzen, Görünüm, Pencere, Yardım*), WSL menüsü, sistem tepsisi ajan sayacı, güncelleyici iletişim kutuları ve Ayarlar düzen kartları (*Bilgi Çalışması / Yazılım Mühendisliği*) Türkçeleştirildi.
- **Kapsam Kilitli Pazar Yeri & Beceriler Katmanı (`104` çeviri):** Sunucudan canlı gelen Pazar Yeri rafları, resmi/partner eklentiler ve yerleşik beceriler `marketplace_tr.json` ile çevrildi. Sohbet mesajlarına ve kod bloklarına dokunmaz; çevrilen metnin üzerine fareyle gelindiğinde orijinal İngilizce metni `title` ipucu olarak gösterir.
- **IDE Yerelleştirme (`%91,9`):** Resmi VS Code Türkçe dil paketi (`ms-ceintl.vscode-language-pack-tr-*`) ile `230` Antigravity'ye özel çeviri (`ide_tr_overrides.json`) birleştirilerek `[Unsupported]` uyarısı vermeden uygulandı (`15.214 / 16.558` metin).
- **Sıfır Bağımlılıklı Saf Python Motor (`patcher.py`):** Node.js veya harici paket gerektirmeden ASAR yeniden paketleme, SHA-256 blok bütünlüğü doğrulama, otomatik yedekleme ve güncelleme sonrası eski yedeğin yeni sürümün üzerine yazılmasını engelleyen güvenlik kilidi.
- **Tek Tıkla Kurulum ve Geri Dönüş:** `Türkçeyama.bat` ve `Orijinalinedön.bat` başlatıcıları (Antigravity'nin gömülü Python çalışma zamanını otomatik algılar).
- **Otomatik Testler ve CI:** Python standart kütüphanesiyle yazılmış `unittest` test paketi (`tests/test_patcher.py`) ve Windows / Ubuntu matrisli GitHub Actions iş akışı (`.github/workflows/ci.yml`).
- **Sürüm Paketleme ve Dokümantasyon:** `docs/preview.svg` önce/sonra önizleme görseli, README rozetleri, `CHANGELOG.md` ve `SHA256SUMS.txt` doğrulamalı `v1.0.0` sürüm paketi.
