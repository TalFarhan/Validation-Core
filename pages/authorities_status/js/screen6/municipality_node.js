(root, payload) => {
                  const plain = (value) => (value || '')
                    .replace(/[\u200e\u200f\u202a-\u202c]/g, '')
                    .replace(/\s+/g, ' ')
                    .trim();
                  const name = plain(payload.name);
                  const extra = plain(payload.extra || '');
                  let best = null;
                  let bestLen = Infinity;
                  for (const el of root.querySelectorAll('*')) {
                    const text = plain(el.innerText || '');
                    if (!text.includes(name)) continue;
                    if (extra && !text.includes(extra)) continue;
                    if (text.length >= bestLen) continue;
                    best = el;
                    bestLen = text.length;
                  }
                  if (!best) return null;
                  let node = best;
                  while (node.parentElement && node.parentElement !== root) {
                    const rect = node.parentElement.getBoundingClientRect();
                    if (rect.height > 52 || rect.width > 480) break;
                    node = node.parentElement;
                  }
                  return node;
                }