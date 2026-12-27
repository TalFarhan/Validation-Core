(roleName) => {
          const clean = (value) => (value || '')
            .replace(/[\u200e\u200f\u202a-\u202e\u2066-\u2069\u200b\u200c\u200d\ufeff]/g, '')
            .replace(/[×✕✖]/g, '')
            .replace(/\s+/g, ' ')
            .trim();
          const wanted = clean(roleName);
          const fromInput = (el) => {
            const placeholder = clean(el.getAttribute('placeholder') || '');
            if (!placeholder || (placeholder !== wanted && !placeholder.includes(wanted))) {
              return '';
            }
            let current = el;
            for (let depth = 0; depth < 10 && current; depth += 1) {
              const rect = current.getBoundingClientRect();
              if (depth > 0 && (rect.width > 480 || rect.height > 160)) break;
              const lines = (current.innerText || '')
                .split(/\n+/)
                .map((line) => clean(line))
                .filter((line) => line && line !== placeholder && !line.startsWith('בחר') && !line.startsWith('בחיר') && !line.startsWith('גלול'));
              if (lines.length) return lines[0];
              current = current.parentElement;
            }
            return '';
          };
          const visit = (root) => {
            const inputs = root.querySelectorAll ? root.querySelectorAll('input, textarea') : [];
            for (const el of inputs) {
              const picked = fromInput(el);
              if (picked) return picked;
            }
            const all = root.querySelectorAll ? root.querySelectorAll('*') : [];
            for (const el of all) {
              if (!el.shadowRoot) continue;
              const picked = visit(el.shadowRoot);
              if (picked) return picked;
            }
            return '';
          };
          return document.body ? visit(document) : '';
        }