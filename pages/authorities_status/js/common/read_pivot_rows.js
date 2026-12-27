(el) => {
                      const plain = (value) => (value || '')
                        .replace(/[\u200e\u200f\u202a-\u202c]/g, '')
                        .trim();
                      let cells = [...el.querySelectorAll("[class*='pivotTableCell']")];
                      if (!cells.length) {
                        cells = [...el.querySelectorAll(
                          "[role='columnheader'], [role='gridcell'], [role='rowheader']"
                        )];
                      }
                      const bands = new Map();
                      for (const node of cells) {
                        const rect = node.getBoundingClientRect();
                        if (rect.width < 8 || rect.height < 8) continue;
                        const top = Math.round(rect.top / 4) * 4;
                        if (!bands.has(top)) bands.set(top, []);
                        const firstLine = (value) => plain(value).split('\n')[0];
                        const candidates = [
                          firstLine(node.getAttribute('title')),
                          firstLine(node.getAttribute('aria-label')),
                          firstLine(node.innerText)
                        ];
                        const text = candidates.reduce(
                          (best, item) => (item.length > best.length ? item : best),
                          ''
                        );
                        bands.get(top).push({ x: rect.left, text });
                      }
                      return [...bands.entries()]
                        .sort((a, b) => a[0] - b[0])
                        .map((entry) => entry[1].sort((a, b) => a.x - b.x).map((cell) => cell.text));
                    }