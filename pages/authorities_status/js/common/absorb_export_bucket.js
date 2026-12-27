(el) => {
                  const format = (value) => (value || '')
                    .replace(/[\u200e\u200f\u202a-\u202e\u2066-\u2069]/g, '')
                    .replace(/[\u200b\u200c\u200d\u2060\ufeff\u00ad]/g, '')
                    .replace(/\u00a0/g, ' ')
                    .replace(/\s+/g, ' ')
                    .trim();
                  const longest = (node) => {
                    const bits = [
                      format(node.getAttribute('title')),
                      format(node.getAttribute('aria-label')),
                      format(node.innerText)
                    ];
                    return bits.reduce(
                      (best, item) => (item.length > best.length ? item : best),
                      ''
                    );
                  };
                  const colOf = (node) => {
                    const raw = node.getAttribute('aria-colindex');
                    const col = raw ? Number(raw) : 0;
                    return Number.isFinite(col) && col > 0 ? String(col) : '';
                  };
                  const rowOf = (node) => {
                    const raw = node.getAttribute('aria-rowindex');
                    const row = raw ? Number(raw) : 0;
                    return Number.isFinite(row) && row > 0 ? String(row) : '';
                  };
                  const headers = [];
                  for (const node of el.querySelectorAll('[role="columnheader"]')) {
                    const col = colOf(node);
                    const text = longest(node);
                    if (col && text) headers.push([col, text]);
                  }
                  const body = [];
                  const seen = new Set();
                  for (const node of el.querySelectorAll(
                    '[role="gridcell"], [role="cell"], [role="rowheader"]'
                  )) {
                    const col = colOf(node);
                    const row = rowOf(node);
                    const text = longest(node);
                    if (!col || !row || !text) continue;
                    const key = row + ':' + col;
                    if (seen.has(key)) continue;
                    seen.add(key);
                    body.push([row, col, text]);
                  }
                  return { headers, body };
                }