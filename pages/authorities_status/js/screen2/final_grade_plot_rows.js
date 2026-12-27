(root) => {
                  const plain = (value) => (value || '')
                    .replace(/[\u200e\u200f\u202a-\u202c]/g, '')
                    .replace(/\s+/g, ' ')
                    .trim();
                  const dateRe = /\d{1,2}\/\d{1,2}\/\d{4}/;
                  const hostRect = root.getBoundingClientRect();
                  const overlaps = (rect) => rect.width > 0
                    && rect.right > hostRect.left && rect.left < hostRect.right
                    && rect.bottom > hostRect.top && rect.top < hostRect.bottom;
                  const doc = root.ownerDocument;
                  let svg = null;
                  let bestScore = -1;
                  for (const el of doc.querySelectorAll('svg')) {
                    const rect = el.getBoundingClientRect();
                    if (rect.width < 400 || rect.height < 160 || !overlaps(rect)) continue;
                    const text = el.textContent || '';
                    const dated = dateRe.test(text) ? 1 : 0;
                    const score = dated * 1000000000 + rect.width * rect.height;
                    if (score <= bestScore) continue;
                    bestScore = score;
                    svg = el;
                  }
                  const scope = svg || root;
                  const detailed = [];
                  const seen = new Set();
                  const push = (date, score, selected) => {
                    if (!date || !score || seen.has(date)) return;
                    seen.add(date);
                    detailed.push({date, score, selected: !!selected});
                  };
                  for (const el of scope.querySelectorAll('title, [aria-label]')) {
                    const raw = plain(el.getAttribute('aria-label') || el.textContent || '');
                    const date = (raw.match(dateRe) || [])[0] || '';
                    if (!date) continue;
                    let score = '';
                    const named = raw.match(/ציון\s*רשותי\s+([^\s.]+)/);
                    if (named) score = named[1];
                    else if (raw.includes('ללא ציון')) score = 'ללא ציון';
                    const selected = el.getAttribute('aria-selected') === 'true'
                      || !!el.closest('[aria-selected="true"]');
                    if (score) push(date, score, selected);
                  }
                  for (const el of doc.querySelectorAll('[role="option"], [role="tooltip"]')) {
                    const raw = plain(el.getAttribute('aria-label') || el.textContent || '');
                    const date = (raw.match(dateRe) || [])[0] || '';
                    if (!date) continue;
                    let score = '';
                    const named = raw.match(/ציון\s*רשותי\s+([^\s.]+)/);
                    if (named) score = named[1];
                    else if (raw.includes('ללא ציון')) score = 'ללא ציון';
                    if (score) {
                      push(date, score, el.getAttribute('aria-selected') === 'true');
                    }
                  }
                  const labels = [];
                  for (const el of scope.querySelectorAll('text')) {
                    let text = plain(el.textContent || '');
                    if (text.length >= 4 && text.length % 2 === 0) {
                      const half = text.slice(0, text.length / 2);
                      if (half.length >= 2 && half === text.slice(text.length / 2)) text = half;
                    }
                    if (!text || text.length > 24) continue;
                    const rect = el.getBoundingClientRect();
                    if (rect.width < 1 || rect.height < 1) continue;
                    labels.push({
                      text,
                      x: rect.left + rect.width / 2,
                      y: rect.top + rect.height / 2
                    });
                  }
                  const titles = [];
                  for (const el of scope.querySelectorAll('title')) {
                    const text = plain(el.textContent || '');
                    if (!text || titles.includes(text)) continue;
                    titles.push(text.slice(0, 80));
                    if (titles.length >= 12) break;
                  }
                  return {
                    detailed,
                    labels,
                    titles,
                    blob: plain(scope.textContent || '').slice(0, 2500)
                  };
                }