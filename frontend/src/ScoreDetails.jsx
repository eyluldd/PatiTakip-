import React from 'react';

const criteria = {
  experience: 'Bakım deneyimi',
  housing: 'Yaşam alanı ve bahçe',
  alone_time: 'Günlük yalnız kalma süresi',
  budget: 'Aylık bakım bütçesi',
};

export default function ScoreDetails({ application }) {
  const parts = application.score_breakdown;
  return <details className="score-details">
    <summary>Puan Nasıl Hesaplandı?</summary>
    {parts && <dl className="score-parts">
      {Object.entries(criteria).map(([key, label]) => <div key={key}>
        <dt>{label}</dt><dd>{parts[key]} / 25</dd>
      </div>)}
    </dl>}
    <p>Dört ölçüt en fazla 25’er puan katkı sağlar. Puan başvuranın beyanına dayanır ve kararı ilan sahibi verir.</p>
    <p>Ağırlıklar ve eşikler PatiTakip’e aittir. Bakım sorumlulukları için <a href="https://www.dogstrust.org.uk/dog-advice/getting-dog/dog-ready" target="_blank" rel="noreferrer">Dogs Trust rehberi</a>.</p>
  </details>;
}
