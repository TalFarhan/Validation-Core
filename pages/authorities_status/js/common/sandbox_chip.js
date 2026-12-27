(roleName) => {
          const clean = (value) => (value || '')
            .replace(/[\u200e\u200f\u202a-\u202e\u2066-\u2069\u200b\u200c\u200d\ufeff]/g, '')
            .replace(/[×✕✖]/g, '')
            .replace(/\s+/g, ' ')
            .trim();
          const noise = /^(clear|נקה|הסר|מחק|הסרה)$/i;
          const chipText = (value) => {
            const text = clean(value);
            if (!text || noise.test(text) || text.startsWith('בחר') || text.startsWith('בחיר') || text.startsWith('גלול') || text.length > 40) return '';
            return text;
          };
          const wanted = clean(roleName);
          const inputs = [...document.querySelectorAll('input, textarea')];
          const placeholders = inputs
            .map((input) => clean(input.getAttribute('placeholder') || ''))
            .filter(Boolean);
          const titles = [];
          for (const node of document.querySelectorAll('[title]')) {
            const text = chipText(node.getAttribute('title'));
            if (!text || text === wanted) continue;
            const rect = node.getBoundingClientRect();
            if (rect.width < 4 || rect.height < 4) continue;
            titles.push({ text, node, top: rect.top, left: rect.left });
          }
          const anchor = inputs.find((input) => clean(input.getAttribute('placeholder') || '') === wanted);
          if (anchor) {
            const rect = anchor.getBoundingClientRect();
            const near = [];
            for (const item of titles) {
              const box = item.node.getBoundingClientRect();
              const dy = Math.abs((box.top + box.height / 2) - (rect.top + rect.height / 2));
              const dx = Math.abs((box.left + box.width / 2) - (rect.left + rect.width / 2));
              if (dy <= 120 && dx <= 360 && !near.includes(item.text)) near.push(item.text);
            }
            if (near.length === 1) return near[0];
            let current = anchor;
            for (let depth = 0; depth < 8 && current; depth += 1) {
              const nested = current.querySelectorAll
                ? [...current.querySelectorAll('input, textarea')].filter((el) => el !== anchor)
                : [];
              if (nested.length) break;
              const found = [];
              for (const line of (current.innerText || '').split(/\n+/)) {
                const text = chipText(line);
                if (text && text !== wanted && !found.includes(text)) found.push(text);
              }
              if (found.length === 1) return found[0];
              current = current.parentElement;
            }
          }
          if (!placeholders.includes(wanted) && wanted.startsWith('בחר')) {
            const unique = [];
            for (const item of titles) {
              if (!unique.includes(item.text)) unique.push(item.text);
            }
            if (unique.length === 1) return unique[0];
            const lines = [];
            for (const line of ((document.body && document.body.innerText) || '').split(/\n+/)) {
              const text = chipText(line);
              if (text && text !== wanted && !lines.includes(text)) lines.push(text);
            }
            if (lines.length === 1) return lines[0];
          }
          return '';
        }