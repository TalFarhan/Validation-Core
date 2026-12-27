(node) => {
                      const plain = (value) => (value || '')
                        .replace(/[\u200e\u200f\u202a-\u202c]/g, '')
                        .replace(/\s+/g, ' ')
                        .trim();
                      let current = node;
                      for (let depth = 0; depth < 10 && current; depth += 1) {
                        const text = plain(current.innerText || '');
                        const open = text.includes('פתוחים');
                        const closed = text.includes('סגורים');
                        if (open !== closed) return open ? 'open' : 'closed';
                        current = current.parentElement;
                      }
                      return '';
                    }