(root, payload) => {
                  const plain = (value) => (value || '')
                    .replace(/[\u200e\u200f\u202a-\u202c]/g, '')
                    .replace(/\s+/g, ' ')
                    .trim();
                  const fold = (value) => plain(value)
                    .replace(/\u05f4/g, '"')
                    .replace(/״/g, '"');
                  const labels = (payload.labels || []).map(fold).filter(Boolean);
                  let title = null;
                  let titleLen = Infinity;
                  for (const el of root.querySelectorAll('*')) {
                    const aria = fold(el.getAttribute('aria-label') || '');
                    const text = fold(el.textContent || '');
                    for (const label of labels) {
                      const hit = aria.includes(label)
                        || text === label
                        || (text.includes(label) && text.length <= label.length + 40);
                      if (!hit) continue;
                      const len = Math.min(
                        aria.includes(label) ? aria.length : Infinity,
                        text.includes(label) ? text.length : Infinity
                      );
                      if (len >= titleLen) continue;
                      titleLen = len;
                      title = el;
                    }
                  }
                  if (!title) {
                    for (const el of root.querySelectorAll('*')) {
                      const text = fold(el.textContent || '');
                      for (const label of labels) {
                        if (!text.includes(label)) continue;
                        if (text.length >= titleLen) continue;
                        titleLen = text.length;
                        title = el;
                      }
                    }
                  }
                  if (!title) return '';
                  const box = title.getBoundingClientRect();
                  const cx = box.left + box.width / 2;
                  const cy = box.top + box.height / 2;
                  const kind = payload.kind;
                  let best = '';
                  let bestDist = Infinity;
                  const take = (text, rect) => {
                    if (!text || (rect.width === 0 && rect.height === 0)) return;
                    const dist = Math.hypot(
                      rect.left + rect.width / 2 - cx,
                      rect.top + rect.height / 2 - cy
                    );
                    if (dist >= bestDist) return;
                    bestDist = dist;
                    best = text;
                  };
                  for (const el of root.querySelectorAll('*')) {
                    if (el.childElementCount && el.tagName !== 'svg') continue;
                    const rect = el.getBoundingClientRect();
                    const text = plain(el.textContent || el.getAttribute('aria-label') || '');
                    if (kind === 'percent') {
                      const matched = text.match(/-?\d[\d,.   ]*%/);
                      if (matched) take(matched[0], rect);
                      continue;
                    }
                    if (kind === 'text') {
                      if (!/[\u0590-\u05FF]/.test(text)) continue;
                      if (labels.some((label) => fold(text).includes(label))) continue;
                      if (/\d/.test(text)) continue;
                      take(text, rect);
                      continue;
                    }
                    if (/%/.test(text)) continue;
                    const matched = text.match(/-?\d[\d,.   ]+/);
                    if (!matched) continue;
                    take(matched[0], rect);
                  }
                  return best;
                }