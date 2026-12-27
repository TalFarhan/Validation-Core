() => {
          const plain = (value) => (value || '')
            .replace(/[\u200e\u200f\u202a-\u202e\u2066-\u2069]/g, '')
            .replace(/[\u200b\u200c\u200d\u2060\ufeff\u00ad]/g, '')
            .replace(/\s+/g, ' ')
            .trim();
          const out = [];
          const seen = new Set();
          const push = (raw) => {
            const text = plain(raw);
            if (!text || text.length > 80 || seen.has(text)) return;
            seen.add(text);
            out.push(text);
          };
          for (const el of document.querySelectorAll('[aria-label], [title], text, tspan')) {
            push(el.getAttribute && el.getAttribute('aria-label'));
            push(el.getAttribute && el.getAttribute('title'));
            if (el.namespaceURI && String(el.namespaceURI).includes('svg')) push(el.textContent);
          }
          return out.slice(0, 80);
        }