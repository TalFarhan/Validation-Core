(root) => {
                  const plain = (value) => (value || '')
                    .replace(/[{{bidi:standard}}]/g, '')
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