(root) => {
                  const plain = (value) => (value || '')
                    .replace(/[\u200e\u200f\u202a-\u202c]/g, '')
                    .replace(/\s+/g, ' ')
                    .trim();
                  function side(node) {
                    let current = node;
                    for (let depth = 0; depth < 10 && current; depth += 1) {
                      const text = plain(current.innerText || '');
                      const open = text.includes('פתוחים');
                      const closed = text.includes('סגורים');
                      if (open !== closed) return open ? 'open' : 'closed';
                      if (current === root) break;
                      current = current.parentElement;
                    }
                    return '';
                  }
                  const counts = { open: '', closed: '' };
                  for (const svg of root.querySelectorAll('svg[aria-label]')) {
                    const label = svg.getAttribute('aria-label') || '';
                    if (!label.includes('ספירת רשומות')) continue;
                    const which = side(svg);
                    if (!which || counts[which]) continue;
                    const matched = label.match(/\d+/);
                    counts[which] = matched ? matched[0] : plain(svg.textContent);
                  }
                  return counts;
                }