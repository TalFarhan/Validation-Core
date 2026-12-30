(els) => els.slice(0, 40).map((el) => {
                      const rect = el.getBoundingClientRect();
                      return {
                        visible: rect.width > 4 && rect.height > 4,
                        text: (el.innerText || '').slice(0, 240),
                        title: el.getAttribute('title')
                          || el.getAttribute('aria-label') || ''
                      };
                    })