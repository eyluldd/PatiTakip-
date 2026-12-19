import React, { useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { api } from './api.js';
import './styles.css';
import Workspace from './Workspace.jsx';
import { PawMark, FeatherMark } from './PawMark.jsx';
import './pastel.css';

const h = React.createElement;
const activation = new URLSearchParams(window.location.hash.slice(1)).get('dogrula');
if (activation) history.replaceState(null, '', window.location.pathname + window.location.search);

const authFields = {
  full_name: { label: 'Ad soyad', autoComplete: 'name', minLength: 3 },
  email: { label: 'E-posta adresi', type: 'email', autoComplete: 'email' },
  phone: { label: 'Cep telefonu', type: 'tel', autoComplete: 'tel-national', placeholder: '05xxxxxxxxx',
    inputMode: 'numeric', maxLength: 11, pattern: '05[0-9]{9}', 'aria-describedby': 'phone-hint' },
  password: { label: 'Parola', type: 'password' },
};

function field(name, registering, showPassword) {
  const { label, type = 'text', ...attributes } = authFields[name];
  if (name === 'password') {
    attributes.autoComplete = registering ? 'new-password' : 'current-password';
    if (registering) {
      attributes.minLength = 8;
      attributes['aria-describedby'] = 'password-hint';
    }
  }
  return h('label', { key: name, htmlFor: name }, label,
    h('input', {
      id: name, name, type: name === 'password' && showPassword ? 'text' : type,
      required: true, ...attributes,
      ...(name === 'phone' ? { onInput: (event) => {
        event.currentTarget.value = event.currentTarget.value.replace(/[^0-9]/g, '').slice(0, 11);
      } } : {}),
    }),
    name === 'phone' && h('small', { id: 'phone-hint' }, '05 ile başlayan 11 hane gir.'),
    name === 'password' && registering && h('small', { id: 'password-hint' },
      'En az 8 karakter, bir büyük harf, bir küçük harf ve bir özel karakter kullan.'),
  );
}

function statusMessage(message) {
  if (!message) return null;
  return h('p', { className: `notice ${message.type}`, role: message.type === 'error' ? 'alert' : 'status' }, message.text);
}

function Dashboard({ session }) {
  const [data, setData] = useState(null);
  const [notice, setNotice] = useState(null);
  const [busy, setBusy] = useState(false);
  const admin = session.user.role === 'admin';

  useEffect(() => {
    let active = true;
    api.summary(session.token).then((summary) => {
      if (active) setData(summary);
    }).catch((error) => {
      if (active) setNotice({ type: 'error', text: error.message });
    });
    return () => { active = false; };
  }, [session.token]);

  async function scan() {
    setBusy(true);
    setNotice(null);
    try {
      await api.scan(session.token);
      setData(await api.summary(session.token));
      setNotice({ type: 'success', text: 'Sağlık kayıtlarının durumları güncellendi.' });
    } catch (error) {
      setNotice({ type: 'error', text: error.message });
    } finally {
      setBusy(false);
    }
  }

  const stats = data ? [
    ['Hayvanlarım', data.user_stats.my_owned_pets],
    ['Başvurularım', data.user_stats.my_applications],
  ] : [];
  if (data && admin) {
    stats.push(
      ['Açık ilanlar', data.platform_stats.available_pets],
      ['Bekleyen başvurular', data.platform_stats.pending_applications],
      ['İlanlardaki gecikmiş sağlık kayıtları', data.platform_stats.overdue_vaccines],
    );
  }

  return h('section', { className: 'card signed-in' },
    h('h1', null, admin ? 'Yönetim Paneli' : 'Hesabım'),
    h('p', { className: 'support' }, `Merhaba, ${session.user.full_name}.`),
    admin && h('p', { className: 'support' }, 'Burada ilan ve başvuru sayılarını görebilir, ilanlara ait sağlık kayıtlarını tarayabilirsin. Başvuruları Sahiplendirme menüsünden ilgili ilanı açarak inceleyebilirsin.'),
    data
      ? h('dl', { className: 'stats' }, stats.map(([label, value]) =>
        h('div', { key: label }, h('dt', null, label), h('dd', null, value))))
      : !notice && h('p', { role: 'status' }, 'Özet yükleniyor…'),
    statusMessage(notice),
    admin && h('button', { type: 'button', disabled: busy, onClick: scan },
      busy ? 'Kontrol ediliyor…' : 'Sağlık kayıtlarını kontrol et'),
  );
}

function App() {
  const [mode, setMode] = useState(activation ? 'verify' : 'login');
  const [session, setSession] = useState(null);
  const [notice, setNotice] = useState(null);
  const [busy, setBusy] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const registering = mode === 'register';

  function changeMode(next) {
    setMode(next);
    setNotice(null);
    setShowPassword(false);
  }

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setNotice(null);
    const fields = Object.fromEntries(new FormData(event.currentTarget));
    try {
      if (mode === 'verify') {
        await api.verify(activation);
        setMode('login');
        setNotice({ type: 'success', text: 'Üyeliğiniz doğrulandı. Giriş yapabilirsiniz.' });
      } else if (registering) {
        const password = fields.password;
        if ([...password].length < 8 || !/\p{Lu}/u.test(password) || !/\p{Ll}/u.test(password) || !/[\p{P}\p{S}]/u.test(password)) {
          throw new Error('Parola en az 8 karakter, bir büyük harf, bir küçük harf ve bir özel karakter içermelidir.');
        }
        await api.register(fields);
        changeMode('login');
        setNotice({ type: 'success', text: 'Hesap oluşturuldu. Giriş yapmadan önce yerel posta kutusundaki doğrulama bağlantısını açın. Demo başlatıldıysa klasör demo_mail_outbox, normal çalıştırmada mail_outbox.' });
      } else {
        const { access_token: token } = await api.login(fields.email, fields.password);
        setSession({ token, user: await api.me(token) });
        setShowPassword(false);
      }
    } catch (error) {
      setNotice({ type: 'error', text: error.message });
    } finally {
      setBusy(false);
    }
  }

  function logout() {
    setSession(null);
    setMode('login');
    setNotice(null);
    setShowPassword(false);
  }

  const fields = registering ? ['full_name', 'email', 'phone', 'password'] : ['email', 'password'];
  if (session) return h(Workspace, { session, onLogout: logout, account: h(Dashboard, { session }) });
  return h('main', { className: 'layout' },
    h('aside', { className: 'intro' },
      h('p', { className: 'brand' }, h(PawMark), 'PatiTakip'),
      h('p', { className: 'intro-title' }, 'Sahiplendirme ve Aşı Takibi'),
      h('p', { className: 'intro-detail' }, 'Sahiplendirme başvurularını ve evcil hayvanınızın aşı takvimini tek yerden takip edin.'),
      h('div', { className: 'intro-photo' },
        h('img', { src: import.meta.env.BASE_URL + 'personal/companions.jpg', alt: '', width: 360, height: 220 }),
        h(FeatherMark),
      ),
    ),
    h('section', { className: 'card' },
      h('h1', null, mode === 'verify' ? 'E-posta Doğrulama' : registering ? 'Hesap Oluştur' : 'Giriş Yap'),
      mode === 'verify'
        ? h('p', { className: 'support' }, 'PatiTakip hesabınızı etkinleştirmek için e-posta adresinizi doğrulayın.')
        : h('p', { className: 'support' }, registering ? 'Sahiplendirme başvuruları için bir PatiTakip hesabı açın.' : 'Devam etmek için PatiTakip hesabınıza giriş yapın.'),
      h('form', { onSubmit: submit, key: mode, 'aria-busy': busy },
        mode !== 'verify' && fields.map((name) => field(name, registering, showPassword)),
        mode !== 'verify' && h('label', { className: 'show-password' },
          h('input', { type: 'checkbox', checked: showPassword, onChange: (event) => setShowPassword(event.target.checked) }),
          'Parolamı göster',
        ),
        statusMessage(notice),
        h('button', { disabled: busy, type: 'submit' }, busy ? 'Bekleyin…' : mode === 'verify' ? 'E-postamı doğrula' : registering ? 'Hesap oluştur' : 'Giriş yap'),
      ),
      h('button', {
        type: 'button',
        className: 'quiet switch',
        onClick: () => changeMode(mode === 'login' ? 'register' : 'login'),
        disabled: busy,
      }, mode === 'login' ? 'Hesabınız yok mu? Kayıt olun' : 'Giriş ekranına dön'),
    ),
  );
}

createRoot(document.getElementById('root')).render(h(App));
