(roleName) => {
          const clean = (value) => (value || '')
            .replace(/[\u200e\u200f\u202a-\u202e\u2066-\u2069\u200b\u200c\u200d\ufeff]/g, '')
            .replace(/\s+/g, ' ')
            .trim();
          const wanted = clean(roleName);
          const labels = [];
          const brackets = [];
          const visit = (root) => {
            const nodes = root.querySelectorAll ? root.querySelectorAll('*') : [];
            for (const el of nodes) {
              const raw = el.textContent || '';
              const titled = (el.getAttribute && (el.getAttribute('title') || el.getAttribute('aria-label'))) || '';
              const text = clean(raw.length <= 80 ? raw : titled);
              if (!text || text.length > 80) {
                if (el.shadowRoot) visit(el.shadowRoot);
                continue;
              }
              const rect = el.getBoundingClientRect();
              if (rect.width < 2 || rect.height < 2) {
                if (el.shadowRoot) visit(el.shadowRoot);
                continue;
              }
              if (text === wanted) labels.push(rect);
              const bracket = text.match(/\[[^\]]+\]/);
              if (bracket) brackets.push({ text: bracket[0], rect });
              else if (text.includes('פעילות') && text.length <= 40) {
                const phrase = text.match(/פעילות[^\[\]|]{0,24}/);
                if (phrase) brackets.push({ text: '[' + phrase[0].trim() + ']', rect });
              }
              if (el.shadowRoot) visit(el.shadowRoot);
            }
          };
          visit(document);
          let best = '';
          let bestDist = 240;
          for (const rect of labels) {
            const lcx = rect.left + rect.width / 2;
            const lcy = rect.top + rect.height / 2;
            for (const item of brackets) {
              const box = item.rect;
              const dist = Math.hypot(
                (box.left + box.width / 2) - lcx,
                (box.top + box.height / 2) - lcy
              );
              if (dist < bestDist) {
                bestDist = dist;
                best = item.text;
              }
            }
          }
          return best;
        }