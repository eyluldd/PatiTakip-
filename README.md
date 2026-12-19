# PatiTakip | Version 4.4

11–12. hafta teslimi ilan yayımlama, başvuru, aday değerlendirme, sahiplik devri ve dijital aşı karnesi akışını bir araya getirir.

## Hazır verilerle demo

VS Code'da çıkarttığınız `PatiTakip-Version4.4` klasörünü açın. Önce çalışıyorsa önceki sürümün sunucusunu `Ctrl+C` ile durdurun. Yeni bir **Command Prompt (CMD)** terminalinde çalıştırın:

```cmd
cd backend
"C:\Users\Ms Dogru\Desktop\PatiTakip Projesi\venv\Scripts\python.exe" run_demo.py
```

- Arayüz: http://127.0.0.1:8000/ui/
- İlan sahibi örnek hesabı: `selin@example.com`
- Başvuran örnek hesabı: `kemal@example.com`
- Yönetici örnek hesabı: `derya@example.com`
- Yalnızca demo hesaplarının parolası: `PatiDemo10!`

Bu komut yalnızca bu kopyada bulunan `backend/patitakip_demo.db` veritabanıyla çalışır. İlk açılışta 18 demo ilanı, Selin'e ait bir kişisel hayvan, 6 kullanıcı, 8 başvuru ve 84 kurgusal sağlık kaydı yüklenir. Aynı komutla yeniden açtığınızda veriler korunur. Görseller hazır arayüzün içinde gelir. Örnek hesaplar doğrulanmış durumdadır. Demo sırasında yeni bir hesap kaydedilirse doğrulama iletisi `backend/demo_mail_outbox` klasörüne yazılır.

### Kişisel takip ve yönetici demosu

- **Selin → Hayvanlarım → Yumoş** kişisel takip kaydını açar. Yumoş sahiplendirme listesine çıkmaz. **Kendi hayvanımı ekle** düğmesiyle yeni kişisel kayıt açılabilir.
- **Bildirimler** oturum sahibinin hayvanları için bugün ile yedi gün sonrası arasındaki sağlık planlarını gösterir. Bir bildirime basınca ilgili sağlık karnesi açılır.
- **Derya** aynı giriş ekranından girer. **Yönetim Paneli** genel ilan ve başvuru sayılarını ve ilanlara ait sağlık kayıtlarının kontrolünü sunar. Yönetici açık ilanların başvurularını inceleyebilir. Kişisel hayvan kayıtları ve sağlık karneleri yalnızca sahibine açıktır.
- Örnek aşı tarihleri ve doz adları sunum amaçlıdır. Gerçek takvim için veterinerin belirlediği plan kullanılır.

1. **Selin** ile giriş yapın ve bir ilan yayımlayın. İlanın **Aşı ve Sağlık Karnesi** bölümünden örnek bir plan ekleyebilirsiniz.
2. **Kemal** ile giriş yapıp ilana başvurun. **Başvurularım** ekranında puanı ve başvuru durumunu görün.
3. **Selin** ile tekrar giriş yapın. **Hayvanlarım** üzerinden ilanı açıp **Gelen başvurular** ekranında Kemal’in başvurusunu seçin. **Onayla** ve ardından **Sahipliği devret** seçeneklerini kullanın.
4. **Kemal** ile giriş yapıp **Hayvanlarım** üzerinden aynı hayvanın **Aşı ve Sağlık Karnesi** ekranını açın. Yeni bir plan ekleyin veya mevcut kaydın uygulama tarihini girip tamamlayın. Selin’e döndüğünüzde devredilen hayvan artık onun **Hayvanlarım** listesinde görünmez.

## Boş veritabanıyla normal çalıştırma

PowerShell'i bu klasörde açın. Python 3.12 ile yeni bir sanal ortam oluşturup backend bağımlılıklarını kurabilirsiniz.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
Set-Location backend
..\.venv\Scripts\python.exe init_local.py
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

İlk projedeki sanal ortam kuruluysa yeni paket indirmeden çalıştırmak için `..\.venv\Scripts\python.exe` yerine o ortamın `python.exe` yolunu PowerShell'de `& 'tam-yol\python.exe'` biçiminde kullanabilirsiniz.

- Arayüz: http://127.0.0.1:8000/ui/
- Swagger: http://127.0.0.1:8000/docs
- Ek paket indirmeden arayüzü açabilmek için çalıştırılabilir React çıktısı `frontend/dist` içindedir.
- `init_local.py` ilk çalıştırmada rastgele bir JWT anahtarı oluşturur. SQLite veritabanı ilk açılışta oluşturulur. Eski veritabanına ve gizli ayar dosyasına ihtiyaç yoktur.

## Yerel kullanıcı ve yönetici senaryosu

1. Arayüzde **Kayıt olun** seçeneğiyle yeni bir hesap oluşturun.
2. `backend/mail_outbox` içindeki en son `.eml` dosyasını açın. İletideki bağlantıya gidip **E-postamı doğrula** düğmesine basın. Bağlantı 24 saat içinde bir kez kullanılabilir. Yerel demo iletisi gerçek e-posta adresine internet üzerinden gönderilmez.
3. Hesabınızla giriş yapın. **Hesabım** sayfasında kişisel sayılar gösterilir.
4. Yönetici için backend klasöründen `..\.venv\Scripts\python.exe init_local.py --admin-email yonetici@example.com` komutunu çalıştırın. Ad, telefon ve parola etkileşimli olarak alınır. Yöneticinin **Yönetim paneli** ekranında sistem sayıları ve manuel aşı kontrolü bulunur.

Yerel SMTP alıcınız varsa backend `.env` dosyasına `LOCAL_SMTP_PORT=1025` gibi alıcının portunu ekleyebilirsiniz. Gönderim yalnızca `127.0.0.1` adresindeki alıcıya yapılır. Ayar verilmezse dosya tabanlı yerel kutu kullanılır. İletiler tek kullanımlık bağlantı içerdiğinden bu klasör demo çalışmasından sonra temizlenebilir.

`run_demo.py`, kurgusal verileri `seed.py` üzerinden ayrı demo veritabanına ekler. Normal çalıştırmada varsayılan veritabanı `patitakip.db` dosyasıdır.

## React kaynak kodunu Vite ile geliştirme

Node.js 20.19+ veya 22.12+ gereklidir. Backend çalışırken yeni bir PowerShell açın:

```powershell
Set-Location frontend
npm install
npm run dev
```

Vite adresi http://127.0.0.1:5173/ şeklindedir. Aktivasyon bağlantılarının Vite’a gitmesi için backend `.env` dosyasına `FRONTEND_URL=http://127.0.0.1:5173/` ekleyip backend’i yeniden başlatın. `npm run build` derlenmiş çıktıyı `dist` klasörüne yazar. Hazır yerel çıktı aynı React kaynak dosyalarından Vite ile üretilmiştir.

## Teslim içeriği

- `backend`: FastAPI, SQLite modelleri, sahiplendirme, aşı, hesap ve yönetim servisleri.
- `frontend`: React kaynak kodu, Vite yapılandırması ve tarayıcıda çalıştırılabilir yerel demo.
- `Hafta-11-12-Portal-Raporu.md`: Proje Portalı için son iki haftanın ilerleme raporu.
- `Proje-I-Teknik-Kitapcik.md`: Proje I rapor taslağı, yetki matrisi ve test sonuçları.
- `Puanlama-ve-Saglik-Kaynaklari.md`: Puan tablosu, 93 puanlık örnek ve sağlık verisinin kaynakları.
- `Hafta-09-Teknik-Not.md` ve `Hafta-09-10-Ilerleme-Raporu.md`: Önceki dönem notları.
- [Jüri sunumu](https://chatgpt.com/space/page_224af806843081918ad33df0e15418e7): Yedi slaytlık sunum.
