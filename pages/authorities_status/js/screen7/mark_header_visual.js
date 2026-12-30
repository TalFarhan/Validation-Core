(el) => {
                          document.querySelectorAll('[data-authorities-header-visual]').forEach((node) => {
                            node.removeAttribute('data-authorities-header-visual');
                          });
                          const mark = (target) => {
                            target.setAttribute('data-authorities-header-visual', '1');
                            return true;
                          };
                          const gridsOf = (host) => host.querySelectorAll(
                            "[role='grid'], [role='table'], [role='treegrid']"
                          );
                          let parent = el;
                          while (parent) {
                            const cls = parent.className ? String(parent.className) : '';
                            if (cls.includes('visualContainer')) {
                              const grids = gridsOf(parent);
                              if (grids.length === 1) return mark(grids[0]);
                            }
                            parent = parent.parentElement;
                          }
                          const grid = el.closest(
                            "[role='grid'], [role='table'], [role='treegrid']"
                          );
                          if (grid) return mark(grid);
                          parent = el;
                          while (parent) {
                            const cls = parent.className ? String(parent.className) : '';
                            if (cls.includes('visualContainer')) {
                              if (parent.querySelector("[class*='pivotTableCell'], [role='row']")) {
                                return mark(parent);
                              }
                            }
                            parent = parent.parentElement;
                          }
                          return false;
                        }