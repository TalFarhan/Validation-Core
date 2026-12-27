(root, heading) => {
                  const plain = (value) => (value || '')
                    .replace(/[\u200e\u200f\u202a-\u202c]/g, '')
                    .replace(/\s+/g, ' ')
                    .trim();
                  let title = null;
                  let titleLen = Infinity;
                  for (const el of root.querySelectorAll('[role="document"]')) {
                    const name = plain(el.getAttribute('aria-label') || el.textContent || '');
                    if (!name.includes(heading) || name.length >= titleLen) continue;
                    titleLen = name.length;
                    title = el;
                  }
                  if (!title) return {open: '', closed: ''};
                  const box = title.getBoundingClientRect();
                  const cx = box.left + box.width / 2;
                  const cy = box.bottom;
                  const svgs = [];
                  for (const svg of root.querySelectorAll('svg[aria-label]')) {
                    const label = svg.getAttribute('aria-label') || '';
                    if (!label.includes('ספירת רשומות')) continue;
                    const rect = svg.getBoundingClientRect();
                    if (rect.width === 0 && rect.height === 0) continue;
                    const matched = label.match(/\d+/);
                    svgs.push({
                      dist: Math.hypot(
                        rect.left + rect.width / 2 - cx,
                        rect.top + rect.height / 2 - cy
                      ),
                      number: matched ? matched[0] : '',
                      x: rect.left + rect.width / 2,
                      y: rect.top + rect.height / 2,
                    });
                  }
                  svgs.sort((a, b) => a.dist - b.dist);
                  const labels = [];
                  for (const el of root.querySelectorAll('*')) {
                    if (el.childElementCount) continue;
                    const text = plain(el.textContent);
                    if (text !== 'פתוחים' && text !== 'סגורים') continue;
                    const rect = el.getBoundingClientRect();
                    if (rect.width === 0 && rect.height === 0) continue;
                    labels.push({
                      side: text === 'פתוחים' ? 'open' : 'closed',
                      x: rect.left + rect.width / 2,
                      y: rect.top + rect.height / 2,
                    });
                  }
                  const counts = {open: '', closed: ''};
                  for (const svg of svgs.slice(0, 2)) {
                    let best = null;
                    let bestDist = Infinity;
                    for (const label of labels) {
                      const dist = Math.hypot(label.x - svg.x, label.y - svg.y);
                      if (dist < bestDist) {
                        bestDist = dist;
                        best = label;
                      }
                    }
                    if (!best || counts[best.side]) continue;
                    counts[best.side] = svg.number;
                    let grid = null;
                    let gridDist = Infinity;
                    for (const candidate of root.querySelectorAll('[role="grid"]')) {
                      if (candidate.getAttribute('data-facility-side')) continue;
                      const rect = candidate.getBoundingClientRect();
                      if (rect.width < 20 || rect.height < 20) continue;
                      const dist = Math.hypot(
                        rect.left + rect.width / 2 - best.x,
                        rect.top - best.y
                      );
                      if (dist < gridDist) {
                        gridDist = dist;
                        grid = candidate;
                      }
                    }
                    if (grid) grid.setAttribute('data-facility-side', best.side);
                  }
                  return counts;
                }