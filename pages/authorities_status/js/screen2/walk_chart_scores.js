(prev) => {
                          const plain = (value) => (value || '')
                            .replace(/[\u200e\u200f\u202a-\u202c]/g, '')
                            .replace(/\s+/g, ' ')
                            .trim();
                          let best = '';
                          const nodes = document.querySelectorAll(
                            '[role="option"], [role="tooltip"]'
                          );
                          for (const el of nodes) {
                            const label = plain(
                              el.getAttribute('aria-label') || el.textContent || ''
                            );
                            if (!/\d{1,2}\/\d{1,2}\/\d{4}/.test(label)) continue;
                            if (!/ציון\s*רשותי|ללא ציון/.test(label)) continue;
                            if (label.length > best.length) best = label;
                          }
                          return !!best && best !== prev;
                        }