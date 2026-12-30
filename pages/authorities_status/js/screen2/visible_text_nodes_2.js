(node) => {
                  const plain = (value) => (value || '')
                    .replace(/[{{bidi:standard}}]/g, '')
                    .replace(/\s+/g, ' ')
                    .trim();
                  const found = [];
                  for (const el of node.querySelectorAll('*')) {
                    if (el.childElementCount && el.tagName.toLowerCase() !== 'text') continue;
                    const text = plain(el.textContent || el.getAttribute('aria-label') || '');
                    if (!text) continue;
                    const rect = el.getBoundingClientRect();
                    if (rect.width === 0 || rect.height === 0) continue;
                    found.push({
                      text,
                      x: rect.left + rect.width / 2,
                      y: rect.top + rect.height / 2,
                    });
                  }
                  return found;
                }