(el, wanted) => {
          const norm = (value) => (value || '')
            .replace(/[\u200e\u200f\u202a-\u202e\u2066-\u2069\u200b\u200c\u200d\ufeff]/g, '')
            .replace(/\s+/g, ' ')
            .trim();
          const target = norm(wanted);
          let current = el;
          for (let depth = 0; depth < 10 && current; depth += 1) {
            const rect = current.getBoundingClientRect();
            if (depth > 0 && (rect.width > 520 || rect.height > 180)) break;
            const flat = norm(current.innerText || '');
            const at = flat.indexOf(target);
            if (at >= 0) {
              let rest = flat.slice(at + target.length).replace(/^[\s:×✕✖-]+/, '').trim();
              rest = rest.split(/\s+בחיר/)[0].trim();
              if (rest && !rest.startsWith('בחר') && !rest.startsWith('בחיר') && !rest.startsWith('גלול') && rest.length <= 40) {
                return rest.split(/\s+/).slice(0, 2).join(' ');
              }
              if (rect.height <= 80) {
                let before = flat.slice(0, at).replace(/[×✕✖\s]+$/g, '').trim();
                const chunks = before.split(/\s+בחיר/);
                before = (chunks[chunks.length - 1] || '').trim();
                if (before && !before.startsWith('בחר') && !before.startsWith('בחיר') && before.length <= 40) {
                  const words = before.split(/\s+/);
                  return words.slice(-2).join(' ');
                }
              }
            }
            current = current.parentElement;
          }
          return '';
        }