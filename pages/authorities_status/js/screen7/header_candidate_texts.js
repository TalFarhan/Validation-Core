(el) => {
                  const plain = (value) => (value || '')
                    .replace(/[\u200e\u200f\u202a-\u202e\u2066-\u2069]/g, '')
                    .replace(/\s+/g, ' ')
                    .trim();
                  const out = [];
                  const push = (value) => {
                    const text = plain(value).split('\n')[0];
                    if (!text || text.length > 80 || out.includes(text)) return;
                    out.push(text);
                  };
                  const box = el.getBoundingClientRect();
                  const host = el.closest("[class*='visualContainer']") || el;
                  for (const node of host.querySelectorAll('*')) {
                    const role = node.getAttribute('role') || '';
                    if (role === 'gridcell' || role === 'cell' || role === 'rowheader') continue;
                    const rect = node.getBoundingClientRect();
                    if (rect.width < 4 || rect.height < 4 || rect.height > 120) continue;
                    const above = rect.bottom >= box.top - 80 && rect.top <= box.top + 64;
                    const overlaps = rect.right >= box.left - 8 && rect.left <= box.right + 8;
                    if (!above || !overlaps) continue;
                    const labelled = node.hasAttribute('aria-label') || node.hasAttribute('title');
                    if (role !== 'columnheader' && !labelled && rect.top > box.top + 64) continue;
                    push(node.getAttribute('aria-label'));
                    push(node.getAttribute('title'));
                    if (role === 'columnheader' || rect.top <= box.top + 64) push(node.innerText);
                  }
                  return out.slice(0, 80);
                }