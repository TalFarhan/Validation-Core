(payload) => {
          const attr = payload.attr;
          document.querySelectorAll('[' + attr + ']').forEach((node) => {
            node.removeAttribute(attr);
          });
          const plain = (value) => (value || '')
            .replace(/[\u200e\u200f\u202a-\u202e\u2066-\u2069]/g, '')
            .replace(/[\u200b\u200c\u200d\u2060\ufeff\u00ad]/g, '')
            .replace(/\u00a0/g, ' ')
            .replace(/\u05f4/g, '"')
            .replace(/״/g, '"')
            .replace(/\u05f3/g, "'")
            .replace(/׳/g, "'")
            .replace(/\s+/g, ' ')
            .trim();
          const labels = (payload.labels || []).map(plain).filter((label) => label.length >= 3);
          const scoreOf = (text) => {
            let score = 0;
            for (const label of labels) {
              if (text.includes(label)) score += label.length;
            }
            return score;
          };
          let best = null;
          let bestScore = 0;
          let bestLen = Infinity;
          const nodes = document.querySelectorAll('div, section, article, li');
          for (const el of nodes) {
            const rect = el.getBoundingClientRect();
            if (rect.width < 40 || rect.height < 40) continue;
            const text = plain(el.innerText || el.textContent || '');
            if (!text || text.length > 4000) continue;
            const score = scoreOf(text);
            if (score < 12) continue;
            const len = text.length;
            if (score > bestScore || (score === bestScore && len < bestLen)) {
              best = el;
              bestScore = score;
              bestLen = len;
            }
          }
          if (!best) return false;
          best.setAttribute(attr, 'active');
          return true;
        }