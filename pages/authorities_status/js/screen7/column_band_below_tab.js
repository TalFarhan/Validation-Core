(tabName) => {
                  const plain = (value) => (value || '')
                    .replace(/[\u200e\u200f\u202a-\u202e\u2066-\u2069]/g, '')
                    .replace(/[\u200b\u200c\u200d\u2060\ufeff\u00ad]/g, '')
                    .replace(/\s+/g, ' ')
                    .trim();
                  const wanted = plain(tabName);
                  let tab = null;
                  for (const el of document.querySelectorAll('button, [role="tab"], [role="button"], span, div')) {
                    if (el.childElementCount > 2) continue;
                    const text = plain(el.innerText || el.textContent || '');
                    if (text !== wanted) continue;
                    const rect = el.getBoundingClientRect();
                    if (rect.width < 24 || rect.height < 8 || rect.height > 48) continue;
                    tab = rect;
                    break;
                  }
                  if (!tab) return null;
                  const top = tab.bottom + 4;
                  const bottom = tab.bottom + 360;
                  const left = Math.max(0, tab.left - 520);
                  const right = tab.right + 360;
                  const inside = (rect) => {
                    const x = rect.left + rect.width / 2;
                    const y = rect.top + rect.height / 2;
                    return x >= left && x <= right && y >= top && y <= bottom;
                  };
                  const texts = [];
                  const bars = [];
                  for (const node of document.querySelectorAll('text, tspan, span, div, [aria-label]')) {
                    const rect = node.getBoundingClientRect();
                    if (!inside(rect)) continue;
                    const aria = node.getAttribute && node.getAttribute('aria-label');
                    const text = plain(aria || (node.childElementCount ? '' : node.textContent)).split('\n')[0];
                    if (!text || text.length > 80 || texts.length >= 200) continue;
                    texts.push({ text, x: rect.left + rect.width / 2, y: rect.top, bottom: rect.bottom });
                  }
                  for (const node of document.querySelectorAll('rect, path')) {
                    const rect = node.getBoundingClientRect();
                    if (!inside(rect)) continue;
                    if (rect.width < 6 || rect.width > 160 || rect.height < 1 || rect.height > 320) continue;
                    if (bars.length >= 80) break;
                    bars.push({
                      x: rect.left + rect.width / 2,
                      top: rect.top,
                      bottom: rect.bottom,
                      h: rect.height,
                      aria: plain((node.getAttribute('aria-label') || '') + ' ' + (node.getAttribute('title') || ''))
                    });
                  }
                  return { texts, bars, top, bottom, left, width: right - left, height: bottom - top };
                }