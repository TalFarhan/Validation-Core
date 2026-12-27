(root, payload) => {
                  const attr = payload.attr;
                  const kind = payload.kind;
                  const names = payload.names;
                  const plain = (value) => (value || '')
                    .replace(/[\u200e\u200f\u202a-\u202c]/g, '')
                    .replace(/\s+/g, ' ')
                    .trim();
                  const stale = root.querySelector('[' + attr + '="active"]');
                  if (stale) stale.removeAttribute(attr);
                  const tabHits = (el) => {
                    const text = plain(el.innerText || '');
                    let hits = 0;
                    for (const name of names) {
                      if (text.includes(name)) hits += 1;
                    }
                    return hits;
                  };
                  let best = null;
                  let bestScore = 0;
                  for (const el of root.querySelectorAll('[class*="visualContainer"]')) {
                    const rect = el.getBoundingClientRect();
                    if (rect.width < 280 || rect.height < 140) continue;
                    if (tabHits(el) >= 3) continue;
                    const text = plain(el.innerText || '');
                    let score = rect.width * rect.height;
                    if (kind === 'chart') {
                      if (rect.width < 400 || rect.height < 180) continue;
                      const plot = el.querySelector('svg, canvas');
                      if (!plot) continue;
                      if (/2025/.test(text) || text.includes('ללא ציון')) score += 1000000000;
                    } else if (el.querySelector('[role="grid"], [role="table"], [role="treegrid"]')) {
                      score += 1000000000;
                    }
                    if (score <= bestScore) continue;
                    bestScore = score;
                    best = el;
                  }
                  if (!best) return false;
                  best.setAttribute(attr, 'active');
                  return true;
                }