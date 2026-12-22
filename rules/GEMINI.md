# Antigravity Türkçe Dinamik Durum ve İletişim Kuralı (İsteğe Bağlı)

Bu kural dosyası, Antigravity arayüz yamasına ek olarak yapay zeka ajanının ürettiği **dinamik durum ve süreç açıklamalarının** da Türkçe görünmesi için hazırlanmıştır.

## Kurulum (İsteğe Bağlı)
- **Tüm projeler için (Genel):** Bu içeriği `%USERPROFILE%\.gemini\GEMINI.md` dosyasına kopyalayın veya mevcut dosyanın sonuna ekleyin.
- **Tek bir proje için:** İlgili proje klasöründe `.gemini\GEMINI.md` dosyasına ekleyin.

---

## Kural Metni

- Kullanıcıya gösterilen tüm yanıtları, açıklamaları ve planları doğal ve anlaşılır Türkçe ile yaz.
- Araç çağrıları ve canlı ilerleme arayüzünde görünen dinamik metinleri de Türkçe üret:
  - `update_focus` / `focus`: Kısa, şimdiki zamanlı Türkçe durum özeti (ör. `"Yapılandırma dosyaları inceleniyor"`, `"Birim testleri çalıştırılıyor"`).
  - `run_command` / `toolSummary`: 2–5 kelimelik kısa Türkçe işlem başlığı (ör. `"Git durum kontrolü"`, `"Birim test çalıştırma"`, `"Paket derlemesi"`).
  - `update_steps` / `steps` başlıkları: Kısa ve anlaşılır Türkçe emir kipi ifadeler (ör. `"Çeviri sözlüğünü güncelle"`, `"Testleri çalıştır"`).
- Teknik doğruluğu korumak için **kod tanımlayıcılarını, dosya yollarını, CLI komutlarını, bayrakları (`--flag`), JSON anahtarlarını, ortam değişkenlerini ve özel ürün/kütüphane adlarını olduğu gibi koru**; çevirme.
