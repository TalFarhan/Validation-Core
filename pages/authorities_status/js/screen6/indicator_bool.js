(el) => {
                  const bits = [];
                  const walk = (current, depth) => {
                    if (!current || depth > 4 || bits.length > 60) return;
                    if (current.getAttribute) {
                      bits.push(current.getAttribute('aria-label') || '');
                      bits.push(current.getAttribute('title') || '');
                      bits.push(current.getAttribute('alt') || '');
                      bits.push(current.getAttribute('class') || '');
                    }
                    bits.push((current.innerText || '').slice(0, 120));
                    for (const child of current.children || []) walk(child, depth + 1);
                  };
                  walk(el, 0);
                  const joined = bits.join('\n');
                  if (/[✓✔√☑✗✘✕✖×]/.test(joined)) return joined;
                  const host = el.getBoundingClientRect();
                  const hy = host.top + host.height / 2;
                  const hx = host.left + host.width / 2;
                  let icon = null;
                  let iconDist = Infinity;
                  const scope = el.ownerDocument ? el.ownerDocument.querySelectorAll('svg, img, i, span, div') : [];
                  for (const node of scope) {
                    if (node === el || (el.contains && el.contains(node))) continue;
                    const rect = node.getBoundingClientRect();
                    if (rect.width < 8 || rect.height < 8 || rect.width > 36 || rect.height > 36) continue;
                    const cy = rect.top + rect.height / 2;
                    if (Math.abs(cy - hy) > 16) continue;
                    const cx = rect.left + rect.width / 2;
                    const dist = Math.abs(cx - hx);
                    if (dist < 10 || dist > 80 || dist >= iconDist) continue;
                    icon = node;
                    iconDist = dist;
                  }
                  if (icon) walk(icon, 0);
                  return bits.join('\n');
                }