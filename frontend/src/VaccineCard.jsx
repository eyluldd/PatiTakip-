import React, { useEffect, useState } from 'react';
import { api } from './api.js';
import { healthCategories, healthName } from './healthLabels.js';
import { PawMark } from './PawMark.jsx';

const statusLabels = { upcoming: 'Planlandı', overdue: 'Günü geçti', completed: 'Tamamlandı' };
const localDate = new Intl.DateTimeFormat('tr-TR', { dateStyle: 'medium' });

function dateLabel(value) {
  return value ? localDate.format(new Date(`${value}T00:00:00`)) : '';
}

function todayValue() {
  const now = new Date();
  const month = String(now.getMonth() + 1).padStart(2, '0');
  const day = String(now.getDate()).padStart(2, '0');
  return `${now.getFullYear()}-${month}-${day}`;
}

export default function VaccineCard({ pet, token, onChanged }) {
  const [vaccines, setVaccines] = useState(null);
  const [chosen, setChosen] = useState(null);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState('');
  const [revision, setRevision] = useState(0);
  const [category, setCategory] = useState('all');
  const visibleRecords = vaccines?.filter((record) => category === 'all' || record.category === category);

  useEffect(() => {
    let active = true;
    api.vaccinations(pet.id, token).then((records) => {
      if (active) setVaccines(records);
    }).catch((exception) => {
      if (active) setError(exception.message);
    });
    return () => { active = false; };
  }, [pet.id, token, revision]);

  async function save(event, vaccine) {
    event.preventDefault();
    const form = event.currentTarget;
    const fields = new FormData(form);
    setPending(true);
    setError('');
    setResult('');
    try {
      if (vaccine) {
        const updated = await api.completeVaccination(vaccine.id, fields.get('administered_date'), token);
        setVaccines((records) => records.map((record) => record.id === updated.id ? updated : record));
        setChosen(null);
        setResult('Sağlık kaydı tamamlandı olarak kaydedildi.');
      } else {
        await api.addVaccination({
          pet_id: pet.id, vaccine_name: fields.get('vaccine_name').trim(),
          due_date: fields.get('due_date'), category: fields.get('category'),
        }, token);
        form.reset();
        setRevision((value) => value + 1);
        setCategory('all');
        setResult('Sağlık planı kaydedildi.');
      }
      onChanged();
    } catch (exception) {
      setError(exception.message);
    } finally {
      setPending(false);
    }
  }

  return <section className="management-panel" aria-labelledby="vaccine-title">
    <div className="health-heading"><PawMark /><div>
      <h2 id="vaccine-title">Aşı ve Sağlık Karnesi</h2>
      <p className="pet-meta">Aşı, parazit uygulaması ve veteriner kontrolleri.</p>
    </div></div>
    {error && <p role="alert" className="notice error">{error}</p>}
    {result && <p role="status" className="notice success">{result}</p>}
    {!vaccines && !error && <p role="status">Sağlık karnesi yükleniyor…</p>}
    {vaccines?.length > 0 && <div className="health-filters" role="group" aria-label="Kayıt türü">
      <button type="button" aria-pressed={category === 'all'} onClick={() => setCategory('all')}>Hepsi</button>
      {Object.entries(healthCategories).map(([key, label]) => <button type="button" key={key}
        aria-pressed={category === key} onClick={() => setCategory(key)}>{label}</button>)}
    </div>}
    {visibleRecords?.length === 0 && <p className="empty-state">Bu görünümde sağlık kaydı yok.</p>}
    {visibleRecords?.length > 0 && <ul className="vaccine-list">
      {visibleRecords.map((vaccine) => <li className="review-item" key={vaccine.id}>
        <div className="panel-heading">
          <div>
            <h3>{healthName(vaccine.vaccine_name)}</h3>
            <span className={`health-category ${vaccine.category}`}>{healthCategories[vaccine.category]}</span>
            <p className="pet-meta">Planlanan tarih · {dateLabel(vaccine.due_date)}</p>
            {vaccine.administered_date && <p className="pet-meta">Uygulama tarihi · {dateLabel(vaccine.administered_date)}</p>}
          </div>
          <span className={`vaccine-state ${vaccine.status}`}>
            {vaccine.status === 'upcoming' && vaccine.reminder_sent ? '7 gün içinde' : statusLabels[vaccine.status]}
          </span>
        </div>
        {vaccine.status !== 'completed' && (chosen === vaccine.id
          ? <form className="vaccine-form completion-form" onSubmit={(event) => save(event, vaccine)}>
            <label>Uygulama tarihi<input type="date" name="administered_date" defaultValue={todayValue()} max={todayValue()} required /></label>
            <button disabled={pending} type="submit">Tamamlandı olarak kaydet</button>
            <button disabled={pending} type="button" className="quiet" onClick={() => setChosen(null)}>Vazgeç</button>
          </form>
          : <button className="quiet" type="button" disabled={pending || chosen !== null} onClick={() => setChosen(vaccine.id)}>Tamamla</button>)}
      </li>)}
    </ul>}
    {vaccines && <form className="vaccine-form" onSubmit={save}>
      <label>Kayıt türü<select name="category">
        {Object.entries(healthCategories).map(([key, label]) => <option value={key} key={key}>{label}</option>)}
      </select></label>
      <label>Kayıt adı<input name="vaccine_name" minLength="2" maxLength="100" required /></label>
      <label>Planlanan tarih<input type="date" name="due_date" required /></label>
      <button type="submit" disabled={pending || chosen !== null}>{pending && chosen === null ? 'Ekleniyor…' : 'Sağlık planı ekle'}</button>
    </form>}
  </section>;
}
