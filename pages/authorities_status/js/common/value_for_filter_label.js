(el) => {
          const clean = (value) => (value || '')
            .replace(/[\u200e\u200f\u202a-\u202e\u2066-\u2069\u200b\u200c\u200d\ufeff]/g, '')
            .replace(/[×✕✖]/g, '')
            .replace(/\s+/g, ' ')
            .trim();
          const placeholder = clean(
            el.getAttribute('placeholder') || el.getAttribute('aria-label') || ''
          );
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
        }