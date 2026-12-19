import React, { useEffect, useState } from 'react';
import { api } from './api.js';
import { healthName } from './healthLabels.js';
import { FeatherMark } from './PawMark.jsx';

const formatDate = new Intl.DateTimeFormat('tr-TR', { dateStyle: 'medium' });

export default function VaccineNotifications({ token, revision, onOpen }) {
  const [open, setOpen] = useState(false);
  const [items, setItems] = useState(null);
  const [error, setError] = useState('');
  const [refresh, setRefresh] = useState(0);

  useEffect(() => {
    let active = true;
    setError('');
    api.vaccineNotifications(token).then((records) => {
      if (active) setItems(records);
    }).catch((exception) => {
      if (active) setError(exception.message);
    });
    return () => { active = false; };
  }, [token, revision, refresh]);

  return <div className="vaccine-notifications">
    <button type="button" className="quiet" aria-expanded={open} aria-controls="notification-list"
      onClick={() => { if (!open) setRefresh((value) => value + 1); setOpen(!open); }}>
      Bildirimler{items?.length > 0 ? ` (${items.length})` : ''}
    </button>
    {open && <section id="notification-list" className="notification-panel" aria-label="Yaklaşan sağlık işlemleri">
      <h2><FeatherMark /> Yaklaşan İşlemler</h2>
      {error ? <p role="alert">{error}</p> : items === null ? <p role="status">Yükleniyor…</p>
        : items.length === 0 ? <p>Önümüzdeki 7 gün içinde planlı işlem yok.</p>
          : <ul>{items.map((item) => <li key={item.id}>
            <button type="button" onClick={() => { onOpen(item.pet_id); setOpen(false); }}>
              <strong>{item.pet_name}</strong>
              <span>{healthName(item.vaccine_name)} · {formatDate.format(new Date(`${item.due_date}T00:00:00`))}</span>
            </button>
          </li>)}</ul>}
    </section>}
  </div>;
}
