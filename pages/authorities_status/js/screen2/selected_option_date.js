() => {
                  const plain = (value) => (value || '')
                    .replace(/[\u200e\u200f\u202a-\u202c]/g, '')
                    .replace(/\s+/g, ' ')
                    .trim();
                  const dateIn = (value) => {
                    const matched = plain(value).match(/\d{1,2}\/\d{1,2}\/\d{2,4}/);
                    return matched ? matched[0] : '';
                  };
                  let fallback = '';
                  for (const box of document.querySelectorAll('[role="listbox"]')) {
                    const options = [...box.querySelectorAll('[role="option"]')];
                    let dateCount = 0;
                    for (const el of options) {
                      if (dateIn(el.getAttribute('aria-label') || el.textContent || '')) {
                        dateCount += 1;
                      }
                    }
                    if (dateCount < 8) continue;
                    const selected = options.find(
                      (el) => el.getAttribute('aria-selected') === 'true'
                    );
                    if (!selected) continue;
                    const label = plain(
                      selected.getAttribute('aria-label') || selected.textContent || ''
                    );
                    const date = dateIn(label);
                    if (!date) continue;
                    if (/ציון|ללא ציון/.test(label)) return date;
                    fallback = date;
                  }
                  return fallback;
                }