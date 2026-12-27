(el) => {
                  const plain = (value) => (value || '')
                    .replace(/[\u200e\u200f\u202a-\u202e\u2066-\u2069]/g, '')
                    .replace(/\s+/g, ' ')
                    .trim();
                  const textOf = (node) => {
                    const bits = [
                      node.getAttribute('title'),
                      node.getAttribute('aria-label'),
                      node.innerText
                    ];
                    let best = '';
                    for (const bit of bits) {
                      const line = plain(bit).split('\n')[0];
                      if (line.length > best.length && line.length <= 120) best = line;
                    }
                    return best;
                  };
                  const headers = [...el.querySelectorAll("[role='columnheader']")]
                    .filter((node) => {
                      const rect = node.getBoundingClientRect();
                      return rect.width > 4 && rect.height > 4;
                    })
                    .map(textOf);
                  const body = [];
                  for (const row of el.querySelectorAll("[role='row']")) {
                    if (row.querySelector("[role='columnheader']")) continue;
                    const rowHeaders = [...row.querySelectorAll("[role='rowheader']")]
                      .map(textOf)
                      .filter(Boolean);
                    const cells = [...row.querySelectorAll("[role='gridcell'], [role='cell']")]
                      .map(textOf);
                    if (rowHeaders.length || cells.some(Boolean)) {
                      body.push({ rowHeaders, cells, headers });
                    }
                  }
                  if (body.length) return body;
                  const pivot = [...el.querySelectorAll("[class*='pivotTableCell']")];
                  const bands = new Map();
                  for (const node of pivot) {
                    const rect = node.getBoundingClientRect();
                    if (rect.width < 8 || rect.height < 8) continue;
                    const top = Math.round(rect.top / 4) * 4;
                    if (!bands.has(top)) bands.set(top, []);
                    bands.get(top).push({ x: rect.left, text: textOf(node) });
                  }
                  return [...bands.entries()]
                    .sort((a, b) => a[0] - b[0])
                    .map((entry) => entry[1].sort((a, b) => a.x - b.x).map((cell) => cell.text));
                }