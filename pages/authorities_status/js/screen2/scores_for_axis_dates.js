(date) => {
                      const plain = (value) => (value || '')
                        .replace(/[\u200e\u200f\u202a-\u202c]/g, '')
                        .replace(/\s+/g, ' ')
                        .trim();
                      const dedupe = (text) => {
                        if (text.length >= 2 && text.length % 2 === 0) {
                          const half = text.slice(0, text.length / 2);
                          if (half === text.slice(text.length / 2)) return half;
                        }
                        return text;
                      };
                      const stale = document.querySelector('[data-authorities-s2-date]');
                      if (stale) stale.removeAttribute('data-authorities-s2-date');
                      for (const el of document.querySelectorAll('[role="option"]')) {
                        const text = dedupe(plain(
                          el.getAttribute('aria-label') || el.textContent || ''
                        ));
                        if (text !== date) continue;
                        el.setAttribute('data-authorities-s2-date', '1');
                        return true;
                      }
                      return false;
                    }