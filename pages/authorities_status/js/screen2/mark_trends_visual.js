(root, attr) => {
  const plain = (value) => (value || '')
    .replace(/[\u200e\u200f\u202a-\u202c]/g, '')
    .replace(/\s+/g, ' ')
    .trim();
  const stale = root.querySelector('[' + attr + '="active"]');
  if (stale) stale.removeAttribute(attr);
  let best = null;
  let bestArea = 0;
  for (const el of root.querySelectorAll('[class*="visualContainer"], visual-modern')) {
    const rect = el.getBoundingClientRect();
    if (rect.width < 400 || rect.height < 180) continue;
    if (!el.querySelector('svg, canvas')) continue;
    const text = plain(el.innerText || el.textContent || '');
    const trend = text.includes('מגמות ציונים') && (
      text.includes('פגיעה בסביבה')
      || text.includes('סניטצייה')
      || text.includes('סניטציה')
      || /\d{2}\/\d{2}\/2025/.test(text)
    );
    if (!trend) continue;
    const area = rect.width * rect.height;
    if (area <= bestArea) continue;
    bestArea = area;
    best = el;
  }
  if (!best) return false;
  best.setAttribute(attr, 'active');
  return true;
}
