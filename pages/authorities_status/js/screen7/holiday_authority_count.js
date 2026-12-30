() => {
          const clean = (value) => (value || '')
            .replace(/[{{bidi:extended_zero_width}}]/g, '')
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