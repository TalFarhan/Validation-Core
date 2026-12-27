(el) => {
                      const plain = (value) => (value || '').replace(/\s+/g, ' ').trim();
                      const bits = [];
                      for (const node of el.querySelectorAll('text, tspan, span, div, [aria-label]')) {
                        const aria = node.getAttribute && node.getAttribute('aria-label');
                        const text = plain(aria || (node.childElementCount ? '' : node.textContent)).split('\n')[0];
                        if (!text || text.length > 40 || bits.includes(text)) continue;
                        bits.push(text);
                        if (bits.length >= 8) break;
                      }
                      return bits.join('|') + ' rects=' + el.querySelectorAll('rect').length;
                    }