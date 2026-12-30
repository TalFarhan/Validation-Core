(els) => {
                  const found = [];
                  for (const el of els) {
                    const rect = el.getBoundingClientRect();
                    if (rect.width < 4 || rect.height < 4) continue;
                    const cls = String(el.className || '');
                    const checked = el.getAttribute('aria-checked') === 'true'
                      || el.getAttribute('aria-selected') === 'true'
                      || cls.includes('selected')
                      || !!el.querySelector('[aria-checked="true"], [aria-selected="true"]');
                    if (!checked) continue;
                    const titled = el.querySelector('[title]');
                    const label = (titled && titled.getAttribute('title'))
                      || el.getAttribute('title')
                      || (el.innerText || '').trim();
                    if (label) found.push(label);
                  }
                  return found;
                }