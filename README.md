# Google Antigravity Türkçe Yama / Turkish Localization Patch

<div align="center">

[![CI Tests](https://github.com/CayefYasin/antigravity-turkce-yama/actions/workflows/ci.yml/badge.svg)](https://github.com/CayefYasin/antigravity-turkce-yama/actions/workflows/ci.yml)
[![Latest Release](https://img.shields.io/github/v/release/CayefYasin/antigravity-turkce-yama?color=blue&label=Release)](https://github.com/CayefYasin/antigravity-turkce-yama/releases/latest)
[![Desktop 2.42.0](https://img.shields.io/badge/Desktop-2.42.0-38bdf8.svg)](CHANGELOG.md)
[![IDE 2.10.0](https://img.shields.io/badge/IDE-2.10.0-818cf8.svg)](CHANGELOG.md)
[![Zero Dependencies](https://img.shields.io/badge/Zero%20Dependencies-Pure%20Python-22c55e.svg)](#kurulum-adımları)
[![License: MIT](https://img.shields.io/badge/License-MIT-lightgrey.svg)](LICENSE)

[📥 **Son Sürümü İndir (Releases)**](https://github.com/CayefYasin/antigravity-turkce-yama/releases/latest) • [📋 **Değişiklik Günlüğü (Changelog)**](CHANGELOG.md) • [🇹🇷 Türkçe](#-türkçe) • [🇬🇧 English](#-english)

</div>

> **Antigravity Desktop (2.42.0)** & **Antigravity IDE (2.10.0)** için sıfır dış bağımlılıklı, şeffaf, tek tıkla kurulabilen ve tamamen geri alınabilir Türkçe yerelleştirme yaması.
>
> *Zero-dependency, transparent, one-click, and fully reversible Turkish localization patch for **Google Antigravity Desktop (2.42.0)** and **Antigravity IDE (2.10.0)**.*

| Ayarlar / Settings (Genel & Arayüz Düzeni) | Pazar Yeri / Marketplace & Eklentiler |
| :---: | :---: |
| ![Ayarlar - Genel ve Arayüz Düzeni](docs/screenshot-settings.png) | ![Eklentiler - Pazar Yeri](docs/screenshot-marketplace.jpg) |

---

## 🇹🇷 Türkçe

### Özellikler ve Kapsam

| Bileşen | Kapsam | Yöntem |
| :--- | :--- | :--- |
| **Antigravity Desktop (`2.42.0`)** | **%98,24** (`7.182 / 7.311` anahtar) | Google'ın gömülü resmi `i18n/tr.json` kataloğunu etkinleştirir + eksik kalan İngilizce metinleri `tr_overrides.json` (722 kayıt) ile tamamlar |
| **Electron Üst Menüleri & Sistem Tepsisi** | **%100** | Dosya/Düzen/Görünüm/Pencere/Yardım menüleri, WSL menüsü, sistem tepsisi ajan sayacı ve güncelleyici mesajları |
| **Sabit Arayüz Düzeni Kartları** | **%100** | Ayarlar'daki *Knowledge Work* (*Bilgi Çalışması*) / *Software Engineering* (*Yazılım Mühendisliği*) kartları |
| **Pazar Yeri & Beceriler (Yeni)** | **104 çeviri** (Kapsam Kilitli) | Tüm 10 Pazar Yeri kategori rafı, resmi/partner eklentiler ve yerleşik beceriler (`marketplace_tr.json`) |
| **Antigravity IDE (`2.10.0`)** | **%91,9** (`15.214 / 16.558` metin) | VS Code resmi Türkçe dil paketi + 239 Antigravity'ye özel çeviri (`ide_tr_overrides.json`, üst menü dahil) + gömülü Ajan Paneli `i18n/tr.json` yönlendirmesi (`out/main.js`) — `[Unsupported]` uyarısı vermez |

### Öne Çıkan Yenilik: Kapsam Kilitli Pazar Yeri ve Beceri Çeviri Katmanı
Pazar Yeri (Marketplace) ve eklenti/beceri açıklamaları sunucudan canlı olarak geldiği için normal yerel dil dosyasında yer almaz. Bu yama, performansı ve sohbet deneyimini korumak için özel bir **Kapsam Kilitli (Scoped)** çeviri katmanı kullanır:
- **Sıfır Sohbet / Performans Etkisi:** Yalnızca Pazar Yeri, Yüklü Eklentiler ve Eklenti/Paket Detay kapsayıcıları (`customizations-marketplace`, `customizations-installed`, `plugin-detail`, `bundle-detail`, `project-customizations-content`, `workspace-customizations-view`) içinde etkinleşir. Sohbet ederken veya kod yazarken CPU yükü oluşturmaz; sohbet mesajlarına ve kod bloklarına (`<pre>`, `<code>`, `<textarea>`, `<input>`) fiziksel olarak dokunmaz.
- **Fareyle Üzerine Gelince Orijinalini Gör:** Pazar Yeri ve beceri ekranlarında Türkçeleştirilen bir açıklamanın üzerine fareyle geldiğinizde, orijinal İngilizce metni ipucu (`tooltip`) olarak görebilirsiniz.
- **%100 Çevrimdışı ve Anlık:** Çeviriler doğrudan `marketplace_tr.json` üzerinden yerel olarak uygulanır; harici çeviri API'lerine hiçbir istek gönderilmez.

### Kurulum Adımları
1. [**Releases (Son Sürüm)**](https://github.com/CayefYasin/antigravity-turkce-yama/releases/latest) sayfasından hazır yama ZIP dosyasını (`antigravity-turkce-yama-v*.zip`) indirin *(isterseniz `SHA256SUMS.txt` ile bütünlüğünü doğrulayabilirsiniz; alternatif olarak `git clone` da kullanabilirsiniz)* ve **ZIP dosyasını mutlaka bir klasöre çıkarın** *(ZIP içinden doğrudan çalıştırmayın)*.
2. **Node.js veya harici paket gerekmez:** Sisteminizde Python 3 kurulu olmasa bile yama betiği Antigravity'nin kendi içindeki yerleşik Python'ı otomatik olarak kullanır.
3. **Antigravity** (ve kullanıyorsanız **Antigravity IDE**) uygulamasını sağ alttaki sistem tepsisi simgesi dahil tamamen kapatın. *(Program açıkken işlem güvenlik nedeniyle otomatik olarak durdurulur.)*
4. **`Türkçeyama.bat`** dosyasına çift tıklayın.
5. İşlem tamamlandı mesajını gördükten sonra Antigravity'yi yeniden açın.

> **Not (Antigravity IDE için):** Bilgisayarınızda resmi VS Code Türkçe dil paketi (`ms-ceintl.vscode-language-pack-tr-*`) kuruluysa IDE arayüzü **%91,9** oranında Türkçeleşir; kurulu değilse yalnızca Antigravity'ye özel 239 metin uygulanır. Gömülü Ajan Paneli (`out/main.js`) her iki durumda da Türkçe `i18n/tr.json` ve ek çevirilerle açılır.

### Güncelleme Sonrası ve Orijinaline Dönme
- **Yeni Sürüm Güncellemeleri:** Google Antigravity yeni bir sürüme güncellendiğinde uygulama dosyaları (`app.asar` / `nls.messages.json`) doğal olarak orijinal İngilizce hâline sıfırlanır. Güncelleme sonrası uygulamayı kapatıp **`Türkçeyama.bat`** dosyasını yeniden çalıştırmanız yeterlidir; araç yeni sürümün orijinalini otomatik yedekler ve yamayı tekrar uygular. Yeni Antigravity sürümleri çıktıkça bu depo da yeni metinlerle güncellenecektir.
- **Orijinal İngilizceye Dönme:** İstediğiniz zaman uygulamayı kapatıp **`Orijinalinedön.bat`** dosyasına çift tıklayarak yedeklenen orijinal İngilizce dosyalara dönebilirsiniz. *(Uygulama siz geri yüklemeden önce zaten yeni bir sürüme güncellenip sıfırlandıysa, araç eski yedeği yeni sürümün üzerine yazmayı otomatik olarak engeller.)*

### Dosya Yapısı
- `Türkçeyama.bat` — Tek tıkla Türkçe yamayı uygular.
- `Orijinalinedön.bat` — Orijinal İngilizce dosyalara geri döndürür.
- `patcher.py` — Saf Python (standart kütüphane) ile ASAR paketleme, SHA-256 doğrulama, yedekleme ve IDE dil dosyası oluşturucu.
- `tr_overrides.json` — Google'ın yerel `i18n/tr.json` kataloğunda eksik kalan 722 metin için ek Türkçe çeviriler.
- `marketplace_tr.json` — Pazar Yeri kategori rafları, resmi/partner eklentiler ve yerleşik beceriler için 104 kapsam kilitli çeviri.
- `ide_tr_overrides.json` — Antigravity IDE'ye özel 239 arayüz çevirisi (üst menü çubuğu dahil).
- `CHANGELOG.md` — Doğrulanan Antigravity sürümleri ve değişiklik günlüğü.
- `docs/screenshot-settings.png` & `docs/screenshot-marketplace.jpg` — README ekran görüntüleri (Ayarlar ve Pazar Yeri).
- `tests/test_patcher.py` — Standart kütüphane tabanlı otomatik birim test paketi (katalog, placeholder, ASAR, yama/geri yükleme testleri).
- `.github/workflows/ci.yml` — Windows ve Ubuntu üzerinde çalışan GitHub Actions CI iş akışı.
- `backups/` — İlk çalıştırmada yerel olarak oluşturulur (depoya dahil edilmez).

---

## 🇬🇧 English

### Features & Coverage

| Component | Coverage | Method |
| :--- | :--- | :--- |
| **Antigravity Desktop (`2.42.0`)** | **98.24%** (`7,182 / 7,311` keys) | Activates Google's built-in official `i18n/tr.json` catalog + fills untranslated gaps via `tr_overrides.json` (722 entries) |
| **Electron Top Menus & System Tray** | **100%** | File/Edit/View/Window/Help menus, WSL menu, tray agent counter, and updater messages |
| **Hardcoded Interface Layout Cards** | **100%** | *Knowledge Work* / *Software Engineering* mode cards in Settings |
| **Marketplace & Skills (New)** | **104 translations** (Scoped) | All 10 Marketplace shelves, official/partner plugins, and built-in skills (`marketplace_tr.json`) |
| **Antigravity IDE (`2.10.0`)** | **91.9%** (`15,214 / 16,558` strings) | Combines VS Code Turkish Language Pack + 239 Antigravity-specific overrides (`ide_tr_overrides.json`, incl. top menu bar) + embedded Agent Side Panel `i18n/tr.json` redirect (`out/main.js`) — zero `[Unsupported]` checksum warnings |

### Highlight: Scoped Marketplace & Skills Translation Layer
Because Marketplace plugin and skill descriptions are fetched dynamically from the server, they are not part of the local i18n JSON bundle. This patch introduces a lightweight **Scoped DOM Translation Layer**:
- **Zero Impact on Chat & Performance:** Active *only* inside Marketplace, Installed Plugins, and Plugin/Bundle Detail containers (`customizations-marketplace`, `customizations-installed`, `plugin-detail`, `bundle-detail`, `project-customizations-content`, `workspace-customizations-view`). Adds zero overhead while chatting or coding and is physically isolated from chat messages and code blocks (`<pre>`, `<code>`, `<textarea>`, `<input>`).
- **Hover to View Original English:** Hovering over any translated plugin or skill description displays the original English text in a native `title` tooltip.
- **100% Offline & Instant:** Powered locally by `marketplace_tr.json` with zero external API calls.

### Installation Steps
1. Download the ready-to-use patch ZIP (`antigravity-turkce-yama-v*.zip`) from [**Releases (Latest)**](https://github.com/CayefYasin/antigravity-turkce-yama/releases/latest) *(optionally verify its checksum using `SHA256SUMS.txt`, or use `git clone` as an alternative)* and **extract the ZIP to a folder** *(do not run directly from inside a ZIP archive)*.
2. **No Node.js or external dependencies required:** Even if Python 3 is not installed globally, the batch launcher automatically detects and uses Antigravity's bundled Python runtime.
3. Completely close **Antigravity** (and **Antigravity IDE**, if installed), including the system tray icon. *(The patcher safely aborts if either process is running.)*
4. Double-click **`Türkçeyama.bat`**.
5. Once you see the completion message, reopen Antigravity.

> **Note (Antigravity IDE):** If the official VS Code Turkish Language Pack (`ms-ceintl.vscode-language-pack-tr-*`) is installed on your machine, the IDE reaches **91.9%** Turkish coverage; otherwise, the 239 Antigravity-specific strings are still translated. The embedded Agent Side Panel (`out/main.js`) receives Turkish `i18n/tr.json` and overrides in either case.

### After App Updates & Restoring Original Files
- **App Updates:** Whenever Google Antigravity updates to a new version, `app.asar` and `nls.messages.json` are reset to English. Simply close Antigravity and re-run **`Türkçeyama.bat`** — it automatically detects the fresh version, updates your local backup, and re-applies the patch cleanly. This repository will also be updated as new Antigravity releases add new UI strings.
- **Restore Original English:** Close Antigravity and double-click **`Orijinalinedön.bat`** at any time. *(Update safety: if Antigravity has already been updated and reset to English, restore safely refuses to overwrite the newer version with an older backup.)*

### Repository Structure
- `Türkçeyama.bat` — One-click Turkish patch installer.
- `Orijinalinedön.bat` — One-click restore to original English files.
- `patcher.py` — Pure Python (stdlib only) ASAR repacker with SHA-256 integrity recalculation, smart backup manager, and IDE NLS builder.
- `tr_overrides.json` — 722 additional Turkish translations complementing Google's built-in `i18n/tr.json`.
- `marketplace_tr.json` — 104 scoped translations for Marketplace shelves, plugins, and built-in skills.
- `ide_tr_overrides.json` — 239 Antigravity IDE-specific translations (including top menu bar).
- `CHANGELOG.md` — Verified Antigravity versions and release changelog.
- `docs/screenshot-settings.png` & `docs/screenshot-marketplace.jpg` — Real app screenshots shown in the README (Settings and Marketplace).
- `tests/test_patcher.py` — Pure stdlib automated unit test suite (catalogs, placeholders, ASAR round-trip, patch/restore guards).
- `.github/workflows/ci.yml` — GitHub Actions CI workflow running on Windows and Ubuntu.
- `backups/` — Created locally on first run (ignored by Git).

---

## Lisans / License

[MIT](LICENSE) © 2026 CayefYasin
