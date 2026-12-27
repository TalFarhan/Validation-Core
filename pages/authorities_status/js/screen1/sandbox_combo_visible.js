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
                      if (!wrap && placeholder === 'בחירת מחוז') {
                        const policy = combos.findIndex((combo) => promptOf(combo) === 'מדיניות התגוננות');
                        if (policy >= 0) wrap = combos[policy + 1];
                      }
                      if (!wrap && placeholder === 'בחירת נפה') {
                        const authority = combos.findIndex((combo) => promptOf(combo) === 'בחירת רשות');
                        if (authority > 0) wrap = combos[authority - 1];
                      }
                      if (!wrap) return false;
                      const rect = wrap.getBoundingClientRect();
                      return rect.width > 4 && rect.height > 4;
                    }