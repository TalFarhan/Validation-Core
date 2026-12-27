(root, payload) => {
                  const attr = payload.attr;
                  const wanted = payload.wanted;
                  const names = payload.names;
                  const plain = (value) => (value || '')
                    .replace(/[\u200e\u200f\u202a-\u202c]/g, '')
                    .replace(/\s+/g, ' ')
                    .trim();
                  const fold = (value) => {
                    const text = plain(value);
                    if (text.length >= 4 && text.length % 2 === 0) {
                      const half = text.slice(0, text.length / 2);
                      if (half === text.slice(text.length / 2)) return half;
                    }
                    return text;
                  };
                  const stale = root.querySelector('[' + attr + '="1"]');
                  if (stale) stale.removeAttribute(attr);
                  const labels = [];
                  for (const el of root.querySelectorAll('span, div, button, a, p')) {
                    const label = fold(el.innerText || el.textContent || '');
                    if (!names.includes(label)) continue;
                    const rect = el.getBoundingClientRect();
                    if (rect.width < 8 || rect.height < 8 || rect.height > 72) continue;
                    labels.push({el, label, top: rect.top});
                  }
                  const clusters = [];
                  for (const item of labels) {
                    let cluster = null;
                    for (const candidate of clusters) {
                      if (Math.abs(candidate.top - item.top) < 18) {
                        cluster = candidate;
                        break;
                      }
                    }
                    if (!cluster) {
                      cluster = {top: item.top, items: []};
                      clusters.push(cluster);
                    }
                    cluster.items.push(item);
                  }
                  let strip = null;
                  for (const cluster of clusters) {
                    const distinct = new Set(cluster.items.map((item) => item.label));
                    if (distinct.size < 3) continue;
                    if (!strip || distinct.size > strip.size) {
                      strip = {size: distinct.size, items: cluster.items};
                    }
                  }
                  if (!strip) return false;
                  let chosen = null;
                  let chosenArea = Infinity;
                  for (const item of strip.items) {
                    if (item.label !== wanted) continue;
                    const rect = item.el.getBoundingClientRect();
                    const area = rect.width * rect.height;
                    if (area >= chosenArea) continue;
                    chosenArea = area;
                    chosen = item.el;
                  }
                  if (!chosen) return false;
                  chosen.setAttribute(attr, '1');
                  return true;
                }