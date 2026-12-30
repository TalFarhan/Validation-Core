(placeholder) => {
                          const combos = Array.from(document.querySelectorAll('div.ssCombo'));
                          const promptOf = (wrap) => {
                            const input = wrap.querySelector('input');
                            return input ? (input.getAttribute('placeholder') || '') : '';
                          };
                          const tokenText = (combo) => Array.from(combo.querySelectorAll('li.Token')).map((token) =>
                            (token.getAttribute('title') || token.getAttribute('data-value') || token.innerText || '').trim()
                          ).filter(Boolean);
                          let wrap = combos.find((combo) => promptOf(combo) === placeholder);
                          if (!wrap && placeholder === 'בחירת מחוז') {
                            wrap = combos.find((combo) => tokenText(combo).some((text) => text.includes('מחוז')));
                          }
                          if (!wrap && placeholder === 'בחירת נפה') {
                            wrap = combos.find((combo) => tokenText(combo).some((text) => text.includes('נפת') || text.includes('נפה')));
                          }
                          if (!wrap) return false;
                          const tokens = Array.from(wrap.querySelectorAll('li.Token'));
                          if (!tokens.length) return false;
                          for (const token of tokens) {
                            const closer = token.querySelector('.TokenClose, a, span, button') || token;
                            closer.dispatchEvent(new MouseEvent('click', { bubbles: true }));
                          }
                          return true;
                        }