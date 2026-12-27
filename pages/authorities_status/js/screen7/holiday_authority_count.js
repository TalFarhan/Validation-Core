() => {
          const clean = (value) => (value || '')
            .replace(/[\u200e\u200f\u202a-\u202e\u2066-\u2069\u200b\u200c\u200d\ufeff]/g, '')
            .replace(/\s+/g, ' ')
            .trim();
          const hits = [];
          const visit = (root) => {
            const nodes = root.querySelectorAll ? root.querySelectorAll('*') : [];
            for (const el of nodes) {
              const bits = [
                el.getAttribute && el.getAttribute('title'),
                el.getAttribute && el.getAttribute('aria-label'),
                el.childElementCount === 0 ? (el.innerText || el.textContent || '') : '',
              ];
              for (const bit of bits) {
                const text = clean(bit);
                if (!text || text.length > 180) continue;
                if (text.includes('שבת') || text.includes('חג')) hits.push(text);
              }
              if (el.shadowRoot) visit(el.shadowRoot);
            }
          };
          visit(document);
          return hits.slice(0, 30);
        }