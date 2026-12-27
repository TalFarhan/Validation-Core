(root, attr) => {
                  const stale = root.querySelector('[' + attr + '="active"]');
                  if (stale) stale.removeAttribute(attr);
                  const plotOf = (host) => {
                    for (const child of host.querySelectorAll('svg, canvas')) {
                      const box = child.getBoundingClientRect();
                      if (box.width >= 120 && box.height >= 80) return child;
                    }
                    return null;
                  };
                  let best = null;
                  let bestArea = 0;
                  for (const el of root.querySelectorAll('[class*="visualContainer"]')) {
                    const rect = el.getBoundingClientRect();
                    if (rect.width < 220 || rect.width > 1100) continue;
                    if (rect.height < 140 || rect.height > 720) continue;
                    if (!plotOf(el)) continue;
                    const area = rect.width * rect.height;
                    if (area <= bestArea) continue;
                    bestArea = area;
                    best = el;
                  }
                  if (!best) return false;
                  best.setAttribute(attr, 'active');
                  return true;
                }