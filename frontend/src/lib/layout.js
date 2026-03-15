export function initFooterYear(doc = document) {
  const y = doc.getElementById('footer-year');
  if (y) y.textContent = String(new Date().getFullYear());
}
