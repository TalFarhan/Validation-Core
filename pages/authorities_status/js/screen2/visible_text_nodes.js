(node, attr) => {
                  const stale = node.ownerDocument.querySelector(
                    '[' + attr + '="active"]'
                  );
                  if (stale) stale.removeAttribute(attr);
                  let current = node;
                  while (current) {
                    const rect = current.getBoundingClientRect();
                    if (rect.width >= 300 && rect.height >= 160 && rect.height <= 950) {
                      current.setAttribute(attr, 'active');
                      return true;
                    }
                    current = current.parentElement;
                  }
                  return false;
                }