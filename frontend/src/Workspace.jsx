import React, { useEffect, useRef, useState } from 'react';
import { api } from './api.js';
import AdoptionReview, { applicationLabels } from './AdoptionReview.jsx';
import VaccineCard from './VaccineCard.jsx';
import VaccineNotifications from './VaccineNotifications.jsx';
import ScoreDetails from './ScoreDetails.jsx';
import { PawMark, FeatherMark } from './PawMark.jsx';
import './workspace.css';

const speciesOptions = ['Kedi', 'Köpek', 'Tavşan', 'Kuş', 'Ginepig', 'Diğer'];
const tabs = [
  ['browse', 'Sahiplendirme'], ['mine', 'Hayvanlarım'], ['applications', 'Başvurularım'],
  ['account', 'Hesabım'],
];
const avatars = ['derya', 'kemal', 'elif', 'deniz', 'selin', 'nehir'];
const personalImages = {
  Kedi: 'cat', 'Köpek': 'dog', 'Tavşan': 'rabbit', 'Kuş': 'bird', Ginepig: 'guinea-pig',
};

function localAsset(filename) {
  return import.meta.env.BASE_URL + filename;
}

function ProfileAvatar({ user }) {
  const index = avatars.findIndex((slug) => `${slug}@example.com` === user.email);
  if (index >= 0) {
    return <img className="avatar" src={localAsset(`demo/avatar-0${index + 1}.jpg`)} alt="" width="38" height="38" />;
  }
  return <span className="avatar initials" aria-hidden="true">
    {user.full_name.split(/\s+/).slice(0, 2).map((word) => word[0]).join('')}
  </span>;
}

function PetImage({ pet }) {
  const fallback = personalImages[pet.species];
  const selected = /^demo\/pet-\d{2}\.jpg$|^personal\/(cat|dog|rabbit|bird|guinea-pig)\.jpg$/.test(pet.image_url ?? '')
    ? pet.image_url : pet.is_private && fallback ? `personal/${fallback}.jpg` : null;
  return selected
    ? <img className="pet-photo" src={localAsset(selected)} alt={`${pet.name}, ${pet.breed}`} width="252" height="252" loading="lazy" />
    : <div className="pet-photo empty-photo" aria-hidden="true">{pet.species}</div>;
}

function ageLabel(months) {
  if (months < 12) return `${months} aylık`;
  const years = Math.floor(months / 12);
  const remaining = months % 12;
  return remaining ? `${years} yaş ${remaining} ay` : `${years} yaş`;
}

function PetCard({ pet, open }) {
  return <article className="pet-card">
    <button type="button" className="pet-link" aria-label={`${pet.name} ${pet.is_private ? 'kaydını' : 'ilanını'} aç`} onClick={() => open(pet.id)}>
      <PetImage pet={pet} />
      <span className="pet-card-body">
        <span className="pet-card-title">{pet.name}</span>
        <span className="pet-meta">{pet.breed} · {ageLabel(pet.age_months)}</span>
        <span className={`pet-state ${pet.is_adopted ? 'closed' : ''}`}>
          {pet.is_private ? 'Kişisel kayıt' : pet.is_adopted ? 'Sahiplendirildi' : 'Yuva arıyor'}
        </span>
        <span className="pet-card-action">{pet.is_private ? 'Kaydı aç' : 'İlanı aç'} <span aria-hidden="true">→</span></span>
      </span>
    </button>
  </article>;
}

function SelectField({ name, label, values }) {
  return <label>{label}<select name={name} required>
    <option value="">Seçiniz</option>
    {values.map((value) => <option key={value} value={value}>{value}</option>)}
  </select></label>;
}

function NewListing({ token, personal, onCreated, onCancel }) {
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  async function submit(event) {
    event.preventDefault();
    const fields = Object.fromEntries(new FormData(event.currentTarget));
    setBusy(true);
    setError('');
    try {
      onCreated(await api.createPet({
        ...fields, age_months: Number(fields.age_months),
        name: fields.name.trim(), breed: fields.breed.trim(), description: fields.description.trim(),
        is_private: personal,
      }, token));
    } catch (exception) {
      setError(exception.message);
    } finally {
      setBusy(false);
    }
  }

  return <section className="workspace-panel form-panel">
    <button className="quiet" onClick={onCancel}>← Listeye dön</button>
    <h1>{personal ? 'Kendi Hayvanımı Ekle' : 'Yeni İlan Oluştur'}</h1>
    {personal && <p className="support">Bu kayıt yalnızca Hayvanlarım bölümünde ve sana görünür.</p>}
    <form className="adoption-form" onSubmit={submit} aria-busy={busy}>
      <fieldset disabled={busy}>
        <label>Hayvanın adı<input name="name" required minLength="2" maxLength="50" /></label>
        <SelectField name="species" label="Tür" values={speciesOptions} />
        <label>Irk veya görünüm<input name="breed" required minLength="2" maxLength="50" /></label>
        <label>Yaş (ay)<input name="age_months" type="number" required min="0" max="300" step="1" /></label>
        <SelectField name="gender" label="Cinsiyet" values={['Dişi', 'Erkek']} />
        <label className="full-width">{personal ? 'Not (isteğe bağlı)' : 'Açıklama'}<textarea name="description" required={!personal} rows="4" maxLength="1500" /></label>
      </fieldset>
      {error && <p role="alert" className="notice error">{error}</p>}
      <button type="submit" disabled={busy}>{busy ? 'Kaydediliyor…' : personal ? 'Hayvanı kaydet' : 'İlanı yayımla'}</button>
    </form>
  </section>;
}

function ApplyForm({ pet, token, onApplied }) {
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  async function submit(event) {
    event.preventDefault();
    const fields = new FormData(event.currentTarget);
    setBusy(true);
    setError('');
    try {
      onApplied(await api.apply({
        pet_id: pet.id,
        has_previous_pet_experience: fields.has('experience'),
        home_type: fields.get('home_type'),
        has_garden: fields.has('garden'),
        daily_alone_hours: Number(fields.get('daily_alone_hours')),
        monthly_budget_allocated: Number(fields.get('monthly_budget_allocated')),
        additional_notes: fields.get('notes').trim() || null,
      }, token));
    } catch (exception) {
      setError(exception.message);
    } finally {
      setBusy(false);
    }
  }

  return <form className="adoption-form" onSubmit={submit} aria-busy={busy}>
    <fieldset disabled={busy}>
      <legend>Sahiplendirme Başvurusu</legend>
      <SelectField name="home_type" label="Konut tipi" values={['Apartman', 'Müstakil']} />
      <label>Günde yalnız kalacağı süre (saat)<input name="daily_alone_hours" type="number" required min="0" max="24" /></label>
      <label>Aylık bakım bütçesi (₺)<input name="monthly_budget_allocated" type="number" required min="0" step="0.01" /></label>
      <div className="checkboxes">
        <label><input type="checkbox" name="experience" /> Hayvan bakımı deneyimim var</label>
        <label><input type="checkbox" name="garden" /> Kullanabileceği bir bahçem var</label>
      </div>
      <label className="full-width">Ek not (isteğe bağlı)<textarea name="notes" rows="3" maxLength="1000" /></label>
    </fieldset>
    {error && <p role="alert" className="notice error">{error}</p>}
    <button type="submit" disabled={busy}>{busy ? 'Gönderiliyor…' : 'Başvuruyu gönder'}</button>
  </form>;
}

function ListingDetail({ pet, session, application, initialSection, onBack, onApplied, onApproved, onVaccineChanged }) {
  const [section, setSection] = useState(initialSection);
  const [approved, setApproved] = useState(false);
  const title = useRef(null);

  useEffect(() => {
    title.current?.focus({ preventScroll: true });
    window.scrollTo(0, 0);
  }, []);

  const owner = pet.owner_id === session.user.id;
  const admin = session.user.role === 'admin';
  const canReview = !pet.is_private && (admin || (owner && !pet.is_adopted));
  const canVaccinate = owner || (admin && !pet.is_private);
  const eligible = !pet.is_private && !pet.is_adopted && !owner && !application;
  return <section className="workspace-panel detail-panel">
    <button className="quiet" onClick={onBack}>← Listeye dön</button>
    <div className="detail-layout">
      <PetImage pet={pet} />
      <div>
        <h1 ref={title} tabIndex={-1}>{pet.name}</h1>
        <p className="pet-meta">{pet.species} · {pet.breed} · {ageLabel(pet.age_months)} · {pet.gender}</p>
        <p className="pet-description">{pet.description === 'Selin’in evinde baktığı, ilana kapalı demo kedisi.' ? '' : pet.description}</p>
        {application && <p className="notice success" role="status">
          Başvuru durumun: {applicationLabels[application.status]}. Uygunluk puanın: {application.eligibility_score}/100.
        </p>}
        {application && <ScoreDetails application={application} />}
        {!application && pet.is_adopted && <p className="notice">Bu hayvan sahiplendirildi.</p>}
        {pet.is_private ? <p className="notice">Kişisel kayıt · Yalnızca sen görebilirsin.</p>
          : !pet.is_adopted && owner && <p className="notice">Bu ilan sana ait.</p>}
      </div>
    </div>
    {approved && <p className="notice success" role="status">Başvuru onaylandı, ilan kapandı ve sahiplik devredildi.</p>}
    {(canReview || canVaccinate) && <div className="actions detail-tools">
      {canReview && <button type="button" aria-expanded={section === 'review'}
        onClick={() => setSection(section === 'review' ? '' : 'review')}>Gelen Başvurular</button>}
      {canVaccinate && <button type="button" aria-expanded={section === 'vaccines'}
        onClick={() => setSection(section === 'vaccines' ? '' : 'vaccines')}>Aşı ve Sağlık Karnesi</button>}
    </div>}
    {section === 'review' && canReview && <AdoptionReview pet={pet} token={session.token} onApproved={(decision) => {
      setApproved(true);
      onApproved(decision);
    }} />}
    {section === 'vaccines' && canVaccinate && <VaccineCard pet={pet} token={session.token} onChanged={onVaccineChanged} />}
    {eligible && <ApplyForm pet={pet} token={session.token} onApplied={onApplied} />}
  </section>;
}

function ApplicationList({ applications, pets, onOpen }) {
  if (applications.length === 0) return <p className="empty-state">Henüz başvuru yapmadın.</p>;
  return <ul className="application-list">
    {applications.map((application) => {
      const pet = pets.find((item) => item.id === application.pet_id);
      return <li key={application.id}>
        <div>
          <strong>{pet?.name ?? `İlan #${application.pet_id}`}</strong>
          <span>{applicationLabels[application.status]} · {application.eligibility_score}/100 puan</span>
        </div>
        {pet && <button className="quiet" onClick={() => onOpen(pet.id)}>İlanı aç</button>}
      </li>;
    })}
  </ul>;
}

export default function Workspace({ session, onLogout, account }) {
  const [tab, setTab] = useState('browse');
  const [species, setSpecies] = useState('');
  const [includeClosed, setIncludeClosed] = useState(false);
  const [openedDetail, setOpenedDetail] = useState(null);
  const [creating, setCreating] = useState(null);
  const [pets, setPets] = useState([]);
  const [applications, setApplications] = useState([]);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  const [revision, setRevision] = useState(0);
  const [vaccineRevision, setVaccineRevision] = useState(0);

  useEffect(() => {
    let active = true;
    Promise.all([api.pets(), api.myPets(session.token), api.myApplications(session.token)]).then(([listings, owned, mine]) => {
      if (!active) return;
      setPets([...new Map([...listings, ...owned].map((pet) => [pet.id, pet])).values()]);
      setApplications(mine);
    }).catch((exception) => {
      if (active) setError(exception.message);
    }).finally(() => {
      if (active) setLoading(false);
    });
    return () => { active = false; };
  }, [session.token, revision]);

  function navigate(next) {
    setTab(next);
    setOpenedDetail(null);
    setCreating(null);
  }

  function openPet(id, section = '') {
    setCreating(null);
    setOpenedDetail({ id, section });
  }

  function onCreated(pet) {
    setPets((current) => [pet, ...current]);
    navigate('mine');
    openPet(pet.id, pet.is_private ? 'vaccines' : '');
  }

  function reload() {
    setError('');
    setLoading(true);
    setRevision((current) => current + 1);
  }

  const opened = pets.find((pet) => pet.id === openedDetail?.id);
  const own = pets.filter((pet) => pet.owner_id === session.user.id);
  const listings = pets.filter((pet) => !pet.is_private && (includeClosed || !pet.is_adopted) && (!species || pet.species === species));
  const menu = session.user.role === 'admin'
    ? tabs.map(([key, label]) => [key, key === 'account' ? 'Yönetim Paneli' : label]) : tabs;

  return <main className="workspace">
    <header className="workspace-header">
      <button className="workspace-brand" onClick={() => navigate('browse')}><PawMark /> PatiTakip</button>
      <div className="profile-tools">
        <VaccineNotifications token={session.token} revision={vaccineRevision}
          onOpen={(id) => { setTab('mine'); openPet(id, 'vaccines'); }} />
        <button type="button" className="profile-link" aria-label="Hesabımı aç" onClick={() => navigate('account')}>
          <ProfileAvatar user={session.user} />
          <span className="profile-name">{session.user.full_name}</span>
        </button>
        <button className="quiet" onClick={onLogout}>Çıkış yap</button>
      </div>
    </header>
    <nav className="workspace-nav" aria-label="Ana menü">
      {menu.map(([key, label]) => <button key={key} aria-current={tab === key && !creating ? 'page' : undefined}
        onClick={() => navigate(key)}>{label}</button>)}
      <button className="new-listing" disabled={loading || Boolean(error)} onClick={() => { setOpenedDetail(null); setCreating('listing'); }}>+ İlan oluştur</button>
    </nav>

    {creating ? <NewListing key={creating} personal={creating === 'private'} token={session.token}
      onCreated={onCreated} onCancel={() => navigate(creating === 'private' ? 'mine' : 'browse')} />
      : opened ? <ListingDetail key={`${opened.id}-${openedDetail.section}`} pet={opened} session={session}
        initialSection={openedDetail.section}
        application={applications.find((item) => item.pet_id === opened.id)}
        onBack={() => setOpenedDetail(null)}
        onVaccineChanged={() => setVaccineRevision((value) => value + 1)}
        onApplied={(application) => setApplications((current) => [application, ...current])}
        onApproved={(application) => setPets((current) => current.map((item) =>
          item.id === application.pet_id ? { ...item, is_adopted: true, owner_id: application.user_id } : item))} />
        : tab === 'account' ? account
          : <section className="workspace-panel">
            {tab === 'browse' ? <div className="listing-banner">
              <div><FeatherMark /><h1>Sahiplendirme İlanları</h1></div>
              <img src={localAsset('personal/companions.jpg')} alt="" width="180" height="130" />
            </div> : <h1>{tab === 'mine' ? 'Hayvanlarım' : 'Başvurularım'}</h1>}
            {loading ? <p role="status">Yükleniyor…</p> : error
              ? <div><p role="alert" className="notice error">{error}</p><button onClick={reload}>Tekrar dene</button></div>
              : tab === 'applications' ? <ApplicationList applications={applications} pets={pets} onOpen={openPet} />
                : <>
                  {tab === 'mine' && <button className="add-private-pet" onClick={() => setCreating('private')}>+ Kendi hayvanımı ekle</button>}
                  {tab === 'browse' && <div className="listing-filters">
                    <label>Tür<select value={species} onChange={(event) => setSpecies(event.target.value)}>
                      <option value="">Tüm türler</option>
                      {speciesOptions.map((item) => <option key={item}>{item}</option>)}
                    </select></label>
                    <label className="filter-check"><input type="checkbox" checked={includeClosed}
                      onChange={(event) => setIncludeClosed(event.target.checked)} /> Sahiplendirilenleri de göster</label>
                    <button className="quiet" onClick={reload}>İlanları yenile</button>
                  </div>}
                  {(tab === 'browse' ? listings : own).length > 0
                    ? <div className="pet-grid">{(tab === 'browse' ? listings : own).map((pet) => <PetCard key={pet.id} pet={pet} open={openPet} />)}</div>
                    : <p className="empty-state">{tab === 'mine' ? 'Hayvan kaydın bulunmuyor.' : 'Bu filtreye uygun ilan yok.'}</p>}
                </>}
          </section>}
  </main>;
}
