# PatiTakip puanlama yöntemi ve sağlık kayıtlarının kaynakları

## Başvuru uygunluk puanı

Puan dört bileşenin toplamıdır. Her bileşenin üst sınırı 25, toplam üst sınır 100 puandır. Hesaplama FastAPI tarafında yapılır ve sonuç başvuruyla birlikte kaydedilir. **Puan Nasıl Hesaplandı?** alanı, adayın her bileşenden aldığı puanı gösterir. İlan sahibi başvuruyu ayrıca değerlendirir.

| Ölçüt | Projede uygulanan kural |
|---|---|
| Bakım deneyimi | Deneyimi olan 25, ilk kez hayvan sahiplenecek aday 10 puan. |
| Yaşam alanı ve bahçe | Bahçeli müstakil ev 25, diğer bahçeli konut 20. Bahçesiz apartmanda kedi veya kuş için 18, diğer türler için 12. Diğer durumlar 10 puan. |
| Günlük yalnız kalma süresi | 0–3 saat 25, 4–6 saat 18, 7–9 saat 10, 10–24 saat 3 puan. |
| Aylık bakım bütçesi | 3.000 TL ve üzeri 25, 1.500–2.999,99 TL 18, 750–1.499,99 TL 10, 750 TL’nin altı 4 puan. |

Örneğin kediye başvuran deneyimli bir aday apartmanda yaşıyor, bahçesi yok, günlük yalnız kalma süresini 2 saat ve bütçesini 4.500 TL olarak bildiriyorsa puanı **25 + 18 + 25 + 25 = 93** olur.

Zaman ayırabilme, bakım masrafları ve ev koşulları için Dogs Trust’ın başvuru öncesi rehberi genel bağlam sağlar. Bu rehber köpeklere yöneliktir. Tablodaki ağırlıklar, saat ve TL eşikleri ile tür katsayıları PatiTakip için belirlenmiş proje varsayımlarıdır. Doğrulanmış bir sahiplendirme ölçeği olarak kullanılmamalıdır. [Dogs Trust, 10 questions to ask yourself](https://www.dogstrust.org.uk/dog-advice/getting-dog/dog-ready/are-you-dog-ready)

## Sağlık karnesindeki örnekler

| Tür | Uygulamadaki örnek kayıtlar | Dayanak |
|---|---|---|
| Kedi ve köpek | Türüne göre karma aşı ve kuduz kaydı, iç ve dış parazit uygulaması, genel muayene. Yavru ve ileri yaş örneklerinde kayıt adları değişir. | [WSAVA aşı rehberi](https://wsava.org/Global-Guidelines/Vaccination-Guidelines/) · [ESCCAP iç parazit](https://www.esccap.org/guidelines/gl1/) · [ESCCAP dış parazit](https://www.esccap.org/guidelines/gl3/) |
| Tavşan | RHDV-2 aşı kaydı, diş ve ağız muayenesi, kilo ve beslenme değerlendirmesi. Aşı uygunluğu bölgeye göre değerlendirilir. | [Merck Veterinary Manual, Routine Health Care of Rabbits](https://www.merckvetmanual.com/all-other-pets/rabbits/routine-health-care-of-rabbits) |
| Kuş | Kuş sağlığı muayenesi, tüy, gaga ve tırnak kontrolü ile dışkı incelemesi. | [Merck Veterinary Manual, Management of Pet Birds](https://www.merckvetmanual.com/exotic-and-laboratory-animals/pet-birds/management-of-pet-birds) |
| Ginepig | Kilo ve beslenme kontrolü ile diş ve cilt muayenesi. | [Merck Veterinary Manual, Preventative Health Care](https://www.merckvetmanual.com/management-and-nutrition/preventative-health-care-and-husbandry-in-small-animals/overview-of-preventative-health-care-and-husbandry-in-small-animals) |

Sunumdaki hayvanlar ve işlem tarihleri kurgusaldır. Tarihler; yaklaşan, gecikmiş ve tamamlanmış durumları göstermek için seçilmiştir. Gerçek uygulamaların zamanlamasını veteriner belirler.
