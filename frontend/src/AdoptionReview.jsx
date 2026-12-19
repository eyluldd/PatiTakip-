import React, { useEffect, useState } from 'react';
import { api } from './api.js';
import ScoreDetails from './ScoreDetails.jsx';

export const applicationLabels = {
  pending: 'Bekliyor', reviewing: 'İnceleniyor', approved: 'Onaylandı', rejected: 'Reddedildi',
};
const budgetFormat = new Intl.NumberFormat('tr-TR', {
  style: 'currency', currency: 'TRY', maximumFractionDigits: 2,
});

export default function AdoptionReview({ pet, token, onApproved }) {
  const [applications, setApplications] = useState(null);
  const [selected, setSelected] = useState(null);
  const [result, setResult] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [revision, setRevision] = useState(0);

  useEffect(() => {
    let active = true;
    api.receivedApplications(pet.id, token).then((items) => {
      if (active) setApplications(items);
    }).catch((exception) => {
      if (active) setError(exception.message);
    });
    return () => { active = false; };
  }, [pet.id, pet.is_adopted, token, revision]);

  function refresh() {
    setApplications(null);
    setError('');
    setResult('');
    setRevision((value) => value + 1);
  }

  async function decide(id, status) {
    setBusy(true);
    setError('');
    setResult('');
    try {
      const updated = await api.decide(id, status, token);
      setSelected(null);
      if (updated.status === 'approved') {
        setApplications(null);
        onApproved(updated);
      } else {
        setApplications((items) => items.map((application) =>
          application.id === id ? { ...application, status: updated.status } : application));
        setResult(updated.status === 'rejected' ? 'Başvuru reddedildi.' : 'Başvuru incelemeye alındı.');
      }
    } catch (exception) {
      setError(exception.message);
    } finally {
      setBusy(false);
    }
  }

  return <section className="management-panel" aria-labelledby="review-title">
    <div className="panel-heading">
      <h2 id="review-title">Gelen Başvurular</h2>
      <button type="button" className="quiet" onClick={refresh} disabled={busy || Boolean(selected)}>Yenile</button>
    </div>
    {error && <p role="alert" className="notice error">{error}</p>}
    {result && <p role="status" className="notice success">{result}</p>}
    {!applications && !error && <p role="status">Başvurular yükleniyor…</p>}
    {applications?.length === 0 && <p className="empty-state">Bu ilana henüz başvuru yapılmadı.</p>}
    {applications?.map((application) => {
      const active = !pet.is_adopted && ['pending', 'reviewing'].includes(application.status);
      const confirming = selected?.id === application.id;
      return <article className="review-item" key={application.id}>
        <div className="panel-heading">
          <div>
            <h3>{application.applicant_name ?? `Başvuru #${application.id}`}</h3>
            <p className="pet-meta">{applicationLabels[application.status]}</p>
          </div>
          <strong className="score-pill">{application.eligibility_score}/100</strong>
        </div>
        <dl className="review-facts">
          <div><dt>Bakım deneyimi</dt><dd>{application.has_previous_pet_experience ? 'Var' : 'Yok'}</dd></div>
          <div><dt>Konut</dt><dd>{application.home_type}</dd></div>
          <div><dt>Bahçe</dt><dd>{application.has_garden ? 'Var' : 'Yok'}</dd></div>
          <div><dt>Yalnız kalma</dt><dd>{application.daily_alone_hours} saat/gün</dd></div>
          <div><dt>Bakım bütçesi</dt><dd>{budgetFormat.format(application.monthly_budget_allocated)}/ay</dd></div>
        </dl>
        <ScoreDetails application={application} />
        {application.additional_notes && <p className="review-note">{application.additional_notes}</p>}
        {active && (confirming ? <div className="decision-confirm" aria-label="Karar onayı">
          <p>{selected.status === 'approved'
            ? 'Sahiplik bu başvurana devredilecek. İlan kapanacak ve diğer açık başvurular reddedilecek.'
            : 'Bu başvuruyu reddetmek istiyor musun?'}</p>
          <div className="actions">
            <button disabled={busy} onClick={() => decide(application.id, selected.status)}>
              {busy ? 'Kaydediliyor…' : selected.status === 'approved' ? 'Sahipliği devret' : 'Reddi onayla'}
            </button>
            <button className="quiet" disabled={busy} onClick={() => setSelected(null)}>Vazgeç</button>
          </div>
        </div> : <div className="actions">
          {application.status === 'pending' && <button className="quiet" disabled={busy || Boolean(selected)}
            onClick={() => decide(application.id, 'reviewing')}>İncelemeye al</button>}
          <button disabled={busy || Boolean(selected)}
            onClick={() => setSelected({ id: application.id, status: 'approved' })}>Onayla</button>
          <button className="quiet reject" disabled={busy || Boolean(selected)}
            onClick={() => setSelected({ id: application.id, status: 'rejected' })}>Reddet</button>
        </div>)}
      </article>;
    })}
  </section>;
}
