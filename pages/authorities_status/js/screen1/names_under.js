(root, payload) => {
                  const plain = (value) => (value || '')
                    .replace(/[\u200e\u200f\u202a-\u202c]/g, '')
                    .replace(/\s+/g, ' ')
                    .trim();
                  const hebrew = /[\u0590-\u05FF]/;
                  let title = null;
                  let titleLen = Infinity;
                  for (const el of root.querySelectorAll('[role="document"]')) {
                    const name = plain(el.getAttribute('aria-label') || el.textContent || '');
                    if (!name.includes(payload.heading) || name.length >= titleLen) continue;
                    titleLen = name.length;
                    title = el;
                  }
                  if (!title) return [];
                  const titleBox = title.getBoundingClientRect();
                  const tx = titleBox.left + titleBox.width / 2;
                  const ty = titleBox.bottom;
                  let label = null;
                  let labelDist = Infinity;
                  for (const el of root.querySelectorAll('*')) {
                    if (el.childElementCount) continue;
                    if (plain(el.textContent) !== payload.word) continue;
                    const rect = el.getBoundingClientRect();
                    if (rect.width === 0 || rect.height === 0) continue;
                    const dist = Math.hypot(rect.left + rect.width / 2 - tx, rect.top - ty);
                    if (dist < labelDist) {
                      labelDist = dist;
                      label = rect;
                    }
                  }
                  if (!label) return [];
                  const labelX = label.left + label.width / 2;
                  const found = [];
                  const seen = new Set();
                  for (const el of root.querySelectorAll('*')) {
                    if (el.childElementCount) continue;
                    const text = plain(el.textContent);
                    if (!text || !hebrew.test(text) || text === payload.word) continue;
                    if (text === 'פתוחים' || text === 'סגורים' || text === 'רשות') continue;
                    const rect = el.getBoundingClientRect();
                    if (rect.width === 0 || rect.height === 0) continue;
                    const sameCol = Math.abs(rect.left + rect.width / 2 - labelX) < 140;
                    const below = rect.top >= label.top - 4 && rect.top < label.bottom + 260;
                    if (!sameCol || !below || seen.has(text)) continue;
                    seen.add(text);
                    found.push(text);
                  }
                  return found;
                }