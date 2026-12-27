(node, attr) => {
                  const stale = node.ownerDocument.querySelector(
                    '[' + attr + '="active"]'
                  );
                  if (stale) stale.removeAttribute(attr);
                  const plotOf = (host) => {
                    for (const child of host.querySelectorAll('svg, canvas')) {
                      const box = child.getBoundingClientRect();
                      if (box.width >= 120 && box.height >= 80) return child;
                    }
                    return null;
                  };
                  const usable = (host) => {
                    const rect = host.getBoundingClientRect();
                    if (rect.width < 220 || rect.width > 1100) return false;
                    if (rect.height < 140 || rect.height > 720) return false;
                    return !!plotOf(host);
                  };
                  const mark = (host) => {
                    host.setAttribute(attr, 'active');
                  };
                  let current = node;
                  for (let depth = 0; depth < 14 && current; depth += 1) {
                    if (usable(current)) {
                      mark(current);
                      return true;
                    }
                    current = current.parentElement;
                  }
                  const hb = node.getBoundingClientRect();
                  let best = null;
                  let bestArea = 0;
                  for (const el of node.ownerDocument.querySelectorAll('*')) {
                    if (!usable(el)) continue;
                    const rect = el.getBoundingClientRect();
                    const overlapX = Math.min(hb.right, rect.right)
                      - Math.max(hb.left, rect.left);
                    if (overlapX < 40) continue;
                    const area = rect.width * rect.height;
                    if (area <= bestArea) continue;
                    bestArea = area;
                    best = el;
                  }
                  if (!best) return false;
                  mark(best);
                  return true;
                }