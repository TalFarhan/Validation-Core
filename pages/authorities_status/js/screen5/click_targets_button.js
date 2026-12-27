(wanted) => {
                      const plain = (value) => (value || '')
                        .replace(/[\u200e\u200f\u202a-\u202e\u2066-\u2069]/g, '')
                        .replace(/\s+/g, ' ')
                        .trim();
                      const fold = (value) => plain(value)
                        .replace(/\u05f4/g, '"')
                        .replace(/״/g, '"')
                        .replace(/\u05f3/g, "'")
                        .replace(/׳/g, "'");
                      const needle = fold(wanted);
                      const visible = (el) => {
                        const rect = el.getBoundingClientRect();
                        return rect.width > 8 && rect.height > 8;
                      };
                      let best = null;
                      let bestArea = Infinity;
                      const nodes = document.querySelectorAll(
                        'button, [role="button"], [class*="actionButton"], text, tspan, span'
                      );
                      for (const el of nodes) {
                        if (!visible(el)) continue;
                        const name = fold(
                          el.getAttribute('aria-label') || el.textContent || ''
                        );
                        if (!name || (name !== needle && !name.endsWith(needle))) continue;
                        if (name.length > needle.length + 24) continue;
                        const rect = el.getBoundingClientRect();
                        const area = rect.width * rect.height;
                        if (area < bestArea) {
                          best = el;
                          bestArea = area;
                        }
                      }
                      if (!best) return false;
                      const host = best.closest(
                        'button, [role="button"], [class*="actionButton"], [class*="visualContainer"]'
                      ) || best;
                      host.click();
                      return true;
                    }