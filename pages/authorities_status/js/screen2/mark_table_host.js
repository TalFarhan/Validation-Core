(node, attr) => {
                  const stale = node.ownerDocument.querySelector(
                    '[' + attr + '="active"]'
                  );
                  if (stale) stale.removeAttribute(attr);
                  let current = node;
                  for (let depth = 0; depth < 14 && current; depth += 1) {
                    const cls = (current.className && current.className.toString)
                      ? current.className.toString() : '';
                    const rect = current.getBoundingClientRect();
                    if (cls.includes('visualContainer') && rect.width >= 180 && rect.height >= 80) {
                      current.setAttribute(attr, 'active');
                      return true;
                    }
                    current = current.parentElement;
                  }
                  return false;
                }