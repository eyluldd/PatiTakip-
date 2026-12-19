export const healthCategories = {
  vaccination: 'Aşı',
  parasite: 'Parazit Uygulaması',
  checkup: 'Muayene ve Kontrol',
};

export function healthName(name) {
  return name.replace(/\s*\(demo\)$/i, '');
}
