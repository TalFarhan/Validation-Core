(attr) => {
                  const plain = (value) => (value || '')
                    .replace(/[\u200e\u200f\u202a-\u202c]/g, '')
                    .replace(/\s+/g, ' ')
                    .trim();
                  document.querySelectorAll('[' + attr + ']').forEach((node) => {
                    node.removeAttribute(attr);
                  });
                  const nodes = [];
                  for (const el of document.querySelectorAll('[class*="visualContainer"]')) {
                    const rect = el.getBoundingClientRect();
                    if (rect.width < 80 || rect.height < 80) continue;
                    const headers = [];
                    for (const header of el.querySelectorAll('[role="columnheader"]')) {
                      headers.push(plain(header.innerText || ''));
                    }
                    nodes.push({
                      el,
                      authority: headers.some((label) => label.includes('רשות')),
                      plot: !!el.querySelector('svg, canvas'),
                      area: rect.width * rect.height
                    });
                  }
                  const maps = nodes.filter((item) => !item.authority && item.plot);
                  const others = nodes.filter((item) => !item.authority);
                  const chosen = (maps.length ? maps : others.length ? others : nodes)
                    .sort((a, b) => a.area - b.area)
                    .slice(0, 4);
                  chosen.forEach((item, index) => {
                    item.el.setAttribute(attr, String(index));
                  });
                  return chosen.length;
                }