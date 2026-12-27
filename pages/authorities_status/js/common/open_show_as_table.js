(el) => {
                  const rect = el.getBoundingClientRect();
                  const x = rect.left + rect.width / 2;
                  const y = rect.top + rect.height * 0.7;
                  const node = document.elementFromPoint(x, y);
                  const cls = node && node.className ? String(node.className) : '';
                  return {
                    tag: node ? node.tagName : '',
                    cls: cls.slice(0, 80),
                    w: Math.round(rect.width),
                    h: Math.round(rect.height)
                  };
                }