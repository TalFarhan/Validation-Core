(grid) => {
                      const plain = (value) => (value || '')
                        .replace(/[\u200e\u200f\u202a-\u202c]/g, '')
                        .replace(/\s+/g, ' ')
                        .trim();
                      const lines = (value) => (value || '')
                        .split(/\n+/)
                        .map(plain)
                        .filter(Boolean);
                      const headers = [...grid.querySelectorAll('[role="columnheader"]')]
                        .map((el) => lines(el.textContent).join(' '));
                      const body = [];
                      for (const row of grid.querySelectorAll('[role="row"]')) {
                        if (row.querySelector('[role="columnheader"]')) continue;
                        const head = [...row.querySelectorAll('[role="rowheader"]')]
                          .map((el) => lines(el.textContent).join(' '))
                          .filter(Boolean);
                        const cells = [
                          ...row.querySelectorAll('[role="gridcell"], [role="cell"]')
                        ].map((el) => lines(el.textContent)[0] || '');
                        body.push({head, cells});
                      }
                      return {headers, body};
                    }