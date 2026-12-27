() => {
                      const plain = (value) => (value || '')
                        .replace(/[\u200e\u200f\u202a-\u202e]/g, '')
                        .replace(/\s+/g, '')
                        .trim();
                      const canon = (value) => {
                        const text = plain(value).replace(/[\u2215\u2044\uff0f.\-]/g, '/');
                        const match = text.match(/^(\d{1,2})\/(\d{1,2})\/(\d{2,4})$/);
                        if (!match) return '';
                        let year = match[3];
                        if (year.length === 2) year = '20' + year;
                        const pad = (part) => String(part).padStart(2, '0');
                        return pad(match[1]) + '/' + pad(match[2]) + '/' + year;
                      };
                      const out = [];
                      const visit = (root) => {
                        const nodes = root.querySelectorAll(
                          'input, textarea, [contenteditable="true"], span, div, p, label'
                        );
                        for (const el of nodes) {
                          const rect = el.getBoundingClientRect();
                          if (rect.width < 24 || rect.height < 10) continue;
                          if (rect.width > 360 || rect.height > 64) continue;
                          let raw = '';
                          if (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA') {
                            raw = el.value || '';
                          } else {
                            for (const child of el.childNodes) {
                              if (child.nodeType === Node.TEXT_NODE) {
                                raw += child.textContent || '';
                              }
                            }
                            if (!raw && rect.height <= 40) raw = el.innerText || '';
                          }
                          const text = canon(raw);
                          if (!text) continue;
                          out.push({
                            text,
                            x: rect.left + rect.width / 2,
                            y: rect.top + rect.height / 2,
                            top: rect.top,
                            area: rect.width * rect.height
                          });
                        }
                        for (const el of root.querySelectorAll('*')) {
                          if (el.shadowRoot) visit(el.shadowRoot);
                        }
                      };
                      visit(document);
                      return out;
                    }