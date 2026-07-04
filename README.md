Vardiya Yönetim Paneli
Türkçe arayüzlü, soru bazlı otomatik aylık personel vardiya planlama uygulaması.
Kurulum
pip install -r requirements.txt
Çalıştırma
streamlit run app.py
Ana Menü
Uygulama açıldığında dört ana işlem görünür:
Vardiya Yaz: Yeni ay için sorularla otomatik vardiya oluşturur.
Vardiya Düzenle: Oluşturulmuş vardiyalarda manuel düzeltme yapar.
Kim Nerede?: Güncel tarih ve saate göre personel durumunu gösterir.
Çıktılar: Personel metni ve yönetim Excel dosyası üretir.
Vardiya Yaz
Yıl ve ay seçilir.
Bu ay çalışacak personeller seçilir.
Her personelin OFF günleri işaretlenir.
Her personelin çalışabileceği bölümler seçilir.
İsteğe bağlı özel kısıtlamalar girilir.
Öncelik seçilir.
Vardiyayı Otomatik Oluştur düğmesiyle aylık plan üretilir.
Uygulama vardiyaları tek tek elle yazdırmaz; önce otomatik taslak üretir. Taslak kaydedildikten sonra manuel düzenleme yapılabilir.
Vardiya Düzenle
Kayıtlı ay seçildikten sonra vardiyalar tablo olarak düzenlenebilir. Personel, tarih, bölüm, saat, MOLA ve kilit durumu değiştirilebilir. Ayrıca manuel istisna vardiya eklenebilir.
Hard hatalar kaydetmeyi engeller:
Aynı personelin çakışan vardiyaları
OFF gününde vardiya
Yetkisiz bölüm ataması
Bölüm çalışma saatleri dışı vardiya
Danışma, Cinema Gişe veya Cinema Büfe için aynı anda 1 kişiden fazla atama
Soft uyarılar gösterilir ama kaydetmeye engel olmaz.
Kim Nerede?
Bu ekran sistem tarih ve saatini kullanır. Tüm aktif personeller gösterilir:
Çalışıyor
MOLA
İzinli
Boşta
Planlanmadı
Her personel için bugünkü vardiya ve en yakın sonraki vardiya hesaplanır.
Excel Çıktısı
Çıktılar bölümünden yönetim Excel dosyası indirilebilir. Dosyada şu sayfalar bulunur:
Monthly Calendar
Staff Total Hours
Section Total Hours
Daily Coverage
Validation Warnings
Kim Nerede Reference
Raw Data
Excel içinde OFF hücreleri sarı, vardiya hücreleri mavi, uyarı hücreleri açık kırmızı renkle işaretlenir.
Kuralları Değiştirme
Bölüm saatleri, kapasite kuralları, hafta sonu tanımı ve mola kuralları config/rules.json dosyasındadır.
Örnek:
"DANISMA": {
  "name": "Danışma",
  "working_hours": {
    "default": {"start": "10:00", "end": "21:00"}
  }
}
Değişiklikten sonra uygulamayı yeniden başlatmak yeterlidir.