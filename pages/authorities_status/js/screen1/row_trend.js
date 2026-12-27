(node) => {
                  const labels = [];
                  for (const el of node.querySelectorAll('[aria-label], [title]')) {
                    labels.push(
                      el.getAttribute('aria-label') || el.getAttribute('title') || ''
                    );
                  }
                  const paints = [];
                  for (const shape of node.querySelectorAll('path, polygon, circle')) {
                    const style = window.getComputedStyle(shape);
                    paints.push(style.fill || '');
                    paints.push(shape.getAttribute('fill') || '');
                  }
                  return {labels, paints};
                }