() => {
          const plain = (value) => (value || '')
            .replace(/[\u200e\u200f\u202a-\u202c]/g, '')
            .replace(/^\s*</, '')
            .replace(/\s+/g, ' ')
            .trim();
          for (const el of document.querySelectorAll('button, a, span, div')) {
            const text = plain(el.innerText || el.textContent || '');
            if (text.length > 32 || !/חזרה\s*לדוח|Back to report/.test(text)) continue;
            const rect = el.getBoundingClientRect();
            if (rect.width < 8 || rect.height < 8) continue;
            if (rect.width > 360 || rect.height > 48) continue;
            return __AUTHORITIES_FOUND__;
          }
          return __AUTHORITIES_MISSING__;
        }