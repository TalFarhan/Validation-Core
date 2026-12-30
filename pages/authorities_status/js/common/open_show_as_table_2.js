(el) => {
                  const root = el.closest('[class*="visualContainer"]') || el;
                  root.dispatchEvent(new MouseEvent('mouseover', {bubbles: true}));
                  const box = root.getBoundingClientRect();
                  const wanted = /אפשרויות|More options/i;
                  let best = null;
                  for (const button of document.querySelectorAll('button')) {
                    const label = button.getAttribute('aria-label') || button.innerText || '';
                    if (!wanted.test(label)) continue;
                    const rect = button.getBoundingClientRect();
                    if (rect.width < 4 || rect.height < 4) continue;
                    const dist = Math.abs(rect.left - box.left) + Math.abs(rect.top - box.top);
                    if (best === null || dist < best.dist) {
                      best = {
                        dist,
                        x: rect.left + rect.width / 2,
                        y: rect.top + rect.height / 2
                      };
                    }
                  }
                  return best;
                }