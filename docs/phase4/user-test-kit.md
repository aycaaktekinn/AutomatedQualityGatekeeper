# Kullanıcı Testi Kiti (Phase 4)

Bu dosya, kullanıcı testini yürüten ekip üyesi içindir. Her katılımcı için bir kopyasını doldurun
ve sonuçları `user-test-results.md` tablosuna aktarın.

## Hazırlık

- Uygulama açık: deploy edilmiş adres ya da `http://127.0.0.1:8000`.
- Ana sayfada en az bir hazır analiz olsun (ör. `pallets/flask`), böylece G5 yapılabilir.
- Katılımcıya yalnızca **Görev Kâğıdı**'nı verin. Uygulamayı anlatmayın, yardım etmeyin.
- Süreyi telefon kronometresiyle tutun. Ekran/ses kaydı sadece izin alınırsa.

**Katılımcıya söylenecek:** "Bir web aracını test ediyoruz, sizi değil. Yaptığınız her şeyi ve
düşündüklerinizi sesli söyleyin. Takılırsanız da sorun değil; bu bize nerenin zor olduğunu gösterir."

## Görev Kâğıdı (katılımcıya verilir)

1. **G1.** `https://github.com/pallets/flask` reposunun kod kalitesini analiz ettirin.
2. **G2.** Projenin genel notu nedir? En zayıf olduğu kalite özelliği hangisi?
3. **G3.** Bir güvenlik sorununu bulun. Hangi dosyada ve kaçıncı satırda?
4. **G4.** `https://github.com/python/mypy` reposunun analizini başlatın, sonra bitmeden durdurun.
5. **G5.** Daha önce yapılmış bir Flask analizini bulun ve iki analizin genel skorunu karşılaştırın.

## Gözlem Formu (gözlemci doldurur)

Katılımcı no: ___  Tarih: ___  Yazılım geçmişi: [ ] Kod yazıyor  [ ] Kod yazmıyor  Gözlemci: ___

| Görev | Başarılı mı? (E / Y / Yardımla) | Süre (sn) | Hata / yanlış tıklama | Gözlem |
| --- | --- | --- | --- | --- |
| G1 analiz başlatma (hedef ≤ 60 sn) | | | | |
| G2 not ve en zayıf özellik | | | | |
| G3 güvenlik sorunu ve yeri | | | | |
| G4 analizi durdurma | | | | |
| G5 geçmiş analizle karşılaştırma | | | | |

**Bulunan sorunlar** (her biri bir GitHub Issue olacak, "Found by: User test"):

| # | Sorun | Hangi görevde | Önem (Kritik / Yüksek / Orta / Düşük) |
| --- | --- | --- | --- |
| 1 | | | |

## SUS Anketi (System Usability Scale, katılımcı doldurur)

1 = Kesinlikle katılmıyorum … 5 = Kesinlikle katılıyorum

| # | İfade | 1 | 2 | 3 | 4 | 5 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Bu aracı sık kullanmak isteyeceğimi düşünüyorum. | | | | | |
| 2 | Aracı gereksiz yere karmaşık buldum. | | | | | |
| 3 | Aracın kullanımı kolaydı. | | | | | |
| 4 | Bu aracı kullanabilmek için teknik birinin desteğine ihtiyaç duyarım. | | | | | |
| 5 | Araçtaki işlevler iyi bütünleşmişti. | | | | | |
| 6 | Araçta çok fazla tutarsızlık vardı. | | | | | |
| 7 | Çoğu insanın bu aracı çok çabuk öğreneceğini düşünüyorum. | | | | | |
| 8 | Aracı kullanmak çok zahmetliydi. | | | | | |
| 9 | Aracı kullanırken kendimden emin hissettim. | | | | | |
| 10 | Bu araçla işe başlamadan önce çok şey öğrenmem gerekti. | | | | | |

**SUS puanı hesabı:** tek numaralı maddelerde (1, 3, 5, 7, 9) puan − 1; çift numaralı maddelerde
(2, 4, 6, 8, 10) 5 − puan. Toplamı 2,5 ile çarpın (0–100). 68 ve üzeri ortalamanın üstü kabul edilir.

**Açık sorular:**

1. En çok ne zorladı?
2. Notun neden o çıktığını anladınız mı? Neyi anlamadınız?
3. Tek bir şeyi değiştirebilseydiniz ne olurdu?
