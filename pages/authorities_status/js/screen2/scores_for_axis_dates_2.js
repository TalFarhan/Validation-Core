(date) => {
                      const plain = (value) => (value || '')
                        .replace(/[\u200e\u200f\u202a-\u202c]/g, '')
                        .replace(/\s+/g, ' ')
                        .trim();
                      const nodes = document.querySelectorAll(
                        '[role="option"], [role="tooltip"]'
                      );
                      for (const el of nodes) {
                        const label = plain(
                          el.getAttribute('aria-label') || el.textContent || ''
                        );
                        if (!label.includes(date)) continue;
                        if (/ציון\s*רשותי|ללא ציון/.test(label)) return true;
                      }
                      return false;
                    }