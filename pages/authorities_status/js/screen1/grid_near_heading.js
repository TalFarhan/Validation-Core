(node) => {
                  const stale = node.ownerDocument.querySelector(
                    '[data-authorities-grid="active"]'
                  );
                  if (stale) stale.removeAttribute('data-authorities-grid');
                  const box = node.getBoundingClientRect();
                  const cx = box.left + box.width / 2;
                  const cy = box.bottom;
                  let best = null;
                  let bestDist = Infinity;
                  for (const grid of node.ownerDocument.querySelectorAll('[role="grid"]')) {
                    const rect = grid.getBoundingClientRect();
                    if (rect.width < 20 || rect.height < 20) continue;
                    const dist = Math.hypot(
                      rect.left + rect.width / 2 - cx,
                      rect.top - cy
                    );
                    if (dist < bestDist) {
                      bestDist = dist;
                      best = grid;
                    }
                  }
                  if (!best) return false;
                  best.setAttribute('data-authorities-grid', 'active');
                  return true;
                }