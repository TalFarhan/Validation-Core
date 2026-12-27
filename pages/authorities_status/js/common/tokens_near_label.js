(roleName) => {
          const clean = (value) => (value || '')
            .replace(/[\u200e\u200f\u202a-\u202e\u2066-\u2069\u200b\u200c\u200d\ufeff]/g, '')
            .replace(/[×✕✖]/g, '')
            .replace(/\s+/g, ' ')
            .trim();
          const wanted = clean(roleName);
          const labels = [];
          for (const el of document.querySelectorAll('span, div, label, p, li')) {
            const direct = clean(
              [...(el.childNodes || [])]
                .filter((node) => node.nodeType === 3)
                .map((node) => node.textContent || '')
                .join(' ')
            );
            const text = direct || (el.childElementCount === 0 ? clean(el.innerText || '') : '');
            if (text !== wanted) continue;
            const rect = el.getBoundingClientRect();
            if (rect.width < 4 || rect.height < 4 || rect.width > 360) continue;
            labels.push(rect);
          }
          const boxes = [...document.querySelectorAll("ul[class*='TokensContainer']")];
          let best = null;
          let bestDist = 320;
          for (const rect of labels) {
            const lcx = rect.left + rect.width / 2;
            const lcy = rect.top + rect.height / 2;
            for (const box of boxes) {
              const boxRect = box.getBoundingClientRect();
              if (boxRect.width < 4 || boxRect.height < 4) continue;
              const dist = Math.hypot(
                (boxRect.left + boxRect.width / 2) - lcx,
                (boxRect.top + boxRect.height / 2) - lcy
              );
              if (dist >= bestDist) continue;
              bestDist = dist;
              const titles = [];
              for (const node of box.querySelectorAll('[title]')) {
                const title = clean(node.getAttribute('title'));
                if (title && !titles.includes(title)) titles.push(title);
              }
              const lines = (box.innerText || '').split(/\n+/).map(clean).filter(Boolean);
              best = { titles, lines };
            }
          }
          return best;
        }