(root) => {
                  const plain = (value) => (value || '')
                    .replace(/[\u200e\u200f\u202a-\u202c]/g, '')
                    .replace(/\s+/g, ' ')
                    .trim();
                  const found = [];
                  for (const el of [root, ...root.querySelectorAll('*')]) {
                    const text = plain(
                      (el.getAttribute && el.getAttribute('aria-label'))
                      || (el.getAttribute && el.getAttribute('title'))
                      || ''
                    );
                    if (text) found.push(text);
                  }
                  return found.join('\n');
                }