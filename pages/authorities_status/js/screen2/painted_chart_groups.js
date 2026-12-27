(root) => {
          const plain = (value) => (value || '')
            .replace(/[\u200e\u200f\u202a-\u202c]/g, '')
            .replace(/\s+/g, ' ')
            .trim();
          const hostOf = (el) => {
            let current = el;
            while (current && current !== root) {
              const cls = (current.className && current.className.toString)
                ? current.className.toString() : '';
              if (cls.includes('visualContainer')) return current;
              current = current.parentElement;
            }
            return root;
          };
          const take = (el, text, buckets) => {
            const rect = el.getBoundingClientRect();
            if (rect.width === 0 && rect.height === 0) return;
            if (!text) return;
            const host = hostOf(el);
            if (!buckets.has(host)) buckets.set(host, []);
            buckets.get(host).push({
              text,
              x: rect.left + rect.width / 2,
              y: rect.top + rect.height / 2,
            });
          };
          const buckets = new Map();
          for (const el of root.querySelectorAll('*')) {
            const tag = (el.tagName || '').toLowerCase();
            if (tag === 'text' && el.querySelector('tspan')) {
              take(el, plain(el.textContent || ''), buckets);
              continue;
            }
            if (tag === 'tspan') continue;
            if (el.childElementCount) continue;
            take(
              el,
              plain(el.textContent || el.getAttribute('aria-label') || ''),
              buckets
            );
          }
          return [...buckets.values()];
        }