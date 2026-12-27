(node) => {
                  const hostOf = (el) => {
                    let current = el;
                    while (current) {
                      const cls = (current.className && current.className.toString)
                        ? current.className.toString() : '';
                      if (cls.includes('visualContainer')) return current;
                      current = current.parentElement;
                    }
                    return null;
                  };
                  const other = node.ownerDocument.querySelector(
                    '[data-authorities-s2-svc-ref="1"]'
                  );
                  return !!other && hostOf(node) === hostOf(other);
                }