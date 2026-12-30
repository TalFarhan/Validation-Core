(node) => {
                  const prefix = 'count_records';
                  const stale = node.ownerDocument.querySelector(
                    '[data-authorities-count="active"]'
                  );
                  if (stale) stale.removeAttribute('data-authorities-count');
                  const box = node.getBoundingClientRect();
                  const cx = box.left + box.width / 2;
                  const cy = box.top + box.height / 2;
                  let best = null;
                  let bestDist = Infinity;
                  for (const svg of node.ownerDocument.querySelectorAll('svg[aria-label]')) {
                    const name = svg.getAttribute('aria-label') || '';
                    if (!name.startsWith(prefix)) continue;
                    const rect = svg.getBoundingClientRect();
                    if (rect.width === 0 && rect.height === 0) continue;
                    const dist = Math.hypot(
                      rect.left + rect.width / 2 - cx,
                      rect.top + rect.height / 2 - cy
                    );
                    if (dist < bestDist) {
                      bestDist = dist;
                      best = svg;
                    }
                  }
                  if (!best) return false;
                  best.setAttribute('data-authorities-count', 'active');
                  return true;
                }