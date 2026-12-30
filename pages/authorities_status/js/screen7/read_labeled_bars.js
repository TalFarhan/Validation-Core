() => {
          const plain = (value) => (value || '')
            .replace(/[{{bidi:extended}}]/g, '')
            .replace(/[{{bidi:format}}]/g, '')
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