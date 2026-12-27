(root) => {
                      const plain = (value) => (value || '')
                        .replace(/[\u200e\u200f\u202a-\u202c]/g, '')
                        .replace(/\s+/g, ' ')
                        .trim();
                      const found = [];
                      for (const el of root.querySelectorAll('*')) {
                        const text = plain(
                          el.getAttribute('aria-label')
                          || el.getAttribute('title')
                          || ''
                        );
                        if (text.length > 8) found.push(text);
                      }
                      return found;
                    }