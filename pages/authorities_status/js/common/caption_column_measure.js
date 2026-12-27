(payload) => {
          const markRe = /[\u200e\u200f\u202a-\u202e\u2066-\u2069\u200b\u200c\u200d\u2060\ufeff\u00ad]/;
          const normalize = (raw) => {
            let out = '';
            const map = [];
            const source = raw || '';
            for (let i = 0; i < source.length; i++) {
              const ch = source[i];
              if (markRe.test(ch)) continue;
              let next = ch;
              if (ch === '\u05f4' || ch === '\u201c' || ch === '\u201d' || ch === '\u201e') next = '"';
              else if (ch === '\u05f3' || ch === '\u2018' || ch === '\u2019') next = "'";
              else if (ch === '\u00a0' || ch === '\u202f') next = ' ';
              map.push(i);
              out += next;
            }
            return { out, map };
          };
          const blocked = (node) => {
            let el = node.parentElement;
            while (el) {
              const role = ((el.getAttribute && el.getAttribute('role')) || '').toLowerCase();
              const tag = (el.tagName || '').toLowerCase();
              if (
                role === 'grid' || role === 'table' || role === 'columnheader' ||
                role === 'rowheader' || tag === 'table' || tag === 'th'
              ) return true;
              el = el.parentElement;
            }
            return false;
          };
          const root = document.body || document.documentElement;
          if (!root) return { ok: false };
          const wanted = normalize(payload.caption || '').out.trim();
          if (!wanted) return { ok: false };
          const rangesFor = (label) => {
            const rects = [];
            if (!label) return rects;
            const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
            let node;
            while ((node = walker.nextNode())) {
              if (blocked(node)) continue;
              const norm = normalize(node.nodeValue || '');
              let from = 0;
              while (from < norm.out.length) {
                const at = norm.out.indexOf(label, from);
                if (at < 0) break;
                const after = at + label.length;
                const beforeOk = at === 0 || !/[\u0590-\u05FF]/.test(norm.out[at - 1]);
                const afterOk = after >= norm.out.length || !/[\u0590-\u05FF]/.test(norm.out[after]);
                if (beforeOk && afterOk) {
                  try {
                    const range = document.createRange();
                    range.setStart(node, norm.map[at]);
                    range.setEnd(node, norm.map[after - 1] + 1);
                    const boxes = range.getClientRects();
                    for (const rect of boxes) {
                      if (rect.width < 2 || rect.height < 2 || rect.width > 96) continue;
                      if (rect.bottom <= 0 || rect.right <= 0) continue;
                      rects.push({
                        left: rect.left, right: rect.right, top: rect.top, bottom: rect.bottom,
                      });
                    }
                  } catch (err) {}
                }
                from = at + label.length;
              }
            }
            return rects;
          };
          const measureText = (value) => {
            const text = value.replace(/[ \u00a0\u202f,]/g, '');
            return /^-?\d+(?:\.\d+)?$/.test(text);
          };
          const measures = [];
          const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
          let node;
          while ((node = walker.nextNode())) {
            if (blocked(node)) continue;
            const raw = node.nodeValue || '';
            if (raw.indexOf('%') >= 0) continue;
            const shown = normalize(raw).out.trim();
            if (!shown || !measureText(shown)) continue;
            try {
              const range = document.createRange();
              range.selectNodeContents(node);
              const rect = range.getBoundingClientRect();
              if (rect.width < 2 || rect.height < 2 || rect.width > 180) continue;
              if (rect.bottom <= 0 || rect.right <= 0) continue;
              measures.push({
                text: shown, left: rect.left, right: rect.right, top: rect.top, bottom: rect.bottom,
              });
            } catch (err) {}
          }
          const captions = rangesFor(wanted);
          if (!captions.length || !measures.length) return { ok: false };
          const neighborRects = [];
          for (const label of payload.neighbors || []) {
            const folded = normalize(label).out.trim();
            for (const rect of rangesFor(folded)) neighborRects.push(rect);
          }
          const mid = (rect) => ({
            x: (rect.left + rect.right) / 2,
            y: (rect.top + rect.bottom) / 2,
          });
          let best = null;
          for (const cap of captions) {
            for (const measure of measures) {
              const verticalOverlap = Math.min(measure.bottom, cap.bottom) - Math.max(measure.top, cap.top);
              const above = measure.bottom <= cap.top + 8 && cap.top - measure.bottom <= 48;
              const beside = verticalOverlap > 0;
              if (!above && !beside) continue;
              if (above) {
                const overlap = Math.min(measure.right, cap.right + 10) - Math.max(measure.left, cap.left - 10);
                if (overlap <= 0) continue;
              }
              const fromCap = Math.hypot(mid(measure).x - mid(cap).x, mid(measure).y - mid(cap).y);
              if (beside && Math.abs(mid(measure).x - mid(cap).x) > 120) continue;
              let closer = true;
              for (const neighbor of neighborRects) {
                if (Math.abs(mid(measure).y - mid(neighbor).y) > 40) continue;
                const fromNeighbor = Math.hypot(
                  mid(measure).x - mid(neighbor).x,
                  mid(measure).y - mid(neighbor).y,
                );
                if (fromNeighbor <= fromCap) {
                  closer = false;
                  break;
                }
              }
              if (!closer) continue;
              if (!best || fromCap < best.fromCap) best = { text: measure.text, fromCap };
            }
          }
          if (!best) return { ok: false };
          return { ok: true, text: best.text };
        }