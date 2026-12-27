(els) => {
          const clean = (value) => (value || '')
            .replace(/[\u200e\u200f\u202a-\u202e\u2066-\u2069\u200b\u200c\u200d\ufeff]/g, '')
            .replace(/[×✕✖]/g, '')
            .replace(/\s+/g, ' ')
            .trim();
          const labelled = (node) => {
            const direct = clean(node.getAttribute('aria-label') || '');
            if (direct) return direct;
            const labelledBy = node.getAttribute('aria-labelledby') || '';
            const doc = node.ownerDocument || document;
            const parts = labelledBy.split(/\s+/).filter(Boolean).map((id) => {
              const target = doc.getElementById(id);
              return target ? (target.innerText || target.textContent || '') : '';
            });
            return clean(parts.join(' '));
          };
          const collectTitles = (node, titles) => {
            if (!node || !node.querySelectorAll) return;
            const own = clean(node.getAttribute && node.getAttribute('title') || '');
            const ownTag = ((node.tagName || '') + '').toLowerCase();
            if (own && ownTag !== 'button' && ownTag !== 'input' && !titles.includes(own)) {
              titles.push(own);
            }
            for (const child of node.querySelectorAll('[title]')) {
              const tag = ((child.tagName || '') + '').toLowerCase();
              if (tag === 'button' || tag === 'input' || tag === 'textarea') continue;
              if ((child.getAttribute('role') || '') === 'button') continue;
              if ((child.getAttribute('role') || '') === 'option') continue;
              const cls = typeof child.className === 'string' ? child.className : '';
              if (cls.includes('slicerItem')) continue;
              const rect = child.getBoundingClientRect();
              if (rect.width < 4 || rect.height < 4) continue;
              const text = clean(child.getAttribute('title'));
              if (text && !titles.includes(text)) titles.push(text);
            }
            for (const child of node.querySelectorAll('*')) {
              if (child.shadowRoot) collectTitles(child.shadowRoot, titles);
            }
          };
          return els.map((el) => {
            const input = el.querySelector ? el.querySelector('input, textarea') : null;
            const titles = [];
            collectTitles(el, titles);
            const cls = typeof el.className === 'string' ? el.className : '';
            const kind = ((el.tagName || '') + '').toLowerCase() === 'ul' && cls.includes('TokensContainer')
              ? 'tokens'
              : 'other';
            return {
              placeholder: clean((input && input.getAttribute('placeholder')) || ''),
              label: labelled(el),
              text: clean(el.innerText || el.textContent || '').slice(0, 80),
              titles,
              kind,
            };
          });
        }