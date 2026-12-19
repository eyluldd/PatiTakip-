const apiBase = window.location.port === '5173' ? 'http://127.0.0.1:8000' : '';

async function request(path, options) {
  let response;
  try {
    response = await fetch(apiBase + path, options);
  } catch {
    throw new Error('PatiTakip sunucusuna bağlanılamadı.');
  }

  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = data?.detail;
    if (Array.isArray(detail)) {
      throw new Error(detail.map((error) => error.msg.replace(/^Value error, /, '')).join(' '));
    }
    throw new Error(detail || 'İşlem tamamlanamadı.');
  }
  return data;
}

function jsonBody(body) {
  return {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  };
}

function bearer(token) {
  return { Authorization: `Bearer ${token}` };
}

function authenticatedJson(body, token, method = 'POST') {
  return { ...jsonBody(body), method, headers: { 'Content-Type': 'application/json', ...bearer(token) } };
}

export const api = {
  register: (fields) => request('/auth/register', jsonBody(fields)),
  login: (email, password) => request('/auth/login', {
    method: 'POST',
    body: new URLSearchParams({ username: email, password }),
  }),
  verify: (token) => request('/auth/verify-email', jsonBody({ token })),
  me: (token) => request('/auth/me', { headers: bearer(token) }),
  summary: (token) => request('/dashboard/summary', { headers: bearer(token) }),
  pets: () => request('/pets/?only_available=false'),
  myPets: (token) => request('/pets/mine', { headers: bearer(token) }),
  createPet: (fields, token) => request('/pets/', authenticatedJson(fields, token)),
  myApplications: (token) => request('/applications/my-applications', { headers: bearer(token) }),
  apply: (fields, token) => request('/applications/', authenticatedJson(fields, token)),
  receivedApplications: (petId, token) => request(`/applications/pet/${petId}`, { headers: bearer(token) }),
  decide: (id, status, token) => request(`/applications/${id}/status`, authenticatedJson({ status }, token, 'PATCH')),
  vaccinations: (petId, token) => request(`/vaccines/pet/${petId}`, { headers: bearer(token) }),
  vaccineNotifications: (token) => request('/vaccines/notifications', { headers: bearer(token) }),
  addVaccination: (fields, token) => request('/vaccines/', authenticatedJson(fields, token)),
  completeVaccination: (id, administered_date, token) => request(
    `/vaccines/${id}/complete`, authenticatedJson({ administered_date }, token, 'PATCH'),
  ),
  scan: (token) => request('/vaccines/run-reminders', {
    method: 'POST',
    headers: bearer(token),
  }),
};
