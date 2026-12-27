node => {
                  let current = node;
                  while (current) {
                    const cls = (current.className && current.className.toString)
                      ? current.className.toString() : '';
                    if (cls.includes('visualContainer')) {
                      current.setAttribute('data-authorities-s2-svc-ref', '1');
                      return;
                    }
                    current = current.parentElement;
                  }
                  node.setAttribute('data-authorities-s2-svc-ref', '1');
                }