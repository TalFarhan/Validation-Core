(el) => {
                  const plain = (value) => (value || '')
                    .replace(/[\u200e\u200f\u202a-\u202e\u2066-\u2069]/g, '')
                    .replace(/[\u200b\u200c\u200d\u2060\ufeff\u00ad]/g, '')
                    .replace(/\s+/g, ' ')
                    .trim();
                  const box = el.getBoundingClientRect();
                  if (box.width < 120 || box.height < 80) return null;
                  const texts = [];
                  const pushText = (text, rect) => {
                    if (texts.length >= 200) return;
                    if (!text || text.length > 80) return;
                    if (rect.width < 2 || rect.height < 2) return;
                    if (rect.bottom < box.top || rect.top > box.bottom) return;
                    texts.push({
                      text,
                      x: rect.left + rect.width / 2,
                      y: rect.top,
                      bottom: rect.bottom
                    });
                  };
                  for (const node of el.querySelectorAll('text, tspan, span, div, [aria-label], [title]')) {
                    const rect = node.getBoundingClientRect();
                    const aria = node.getAttribute && (node.getAttribute('aria-label') || node.getAttribute('title'));
                    if (aria) pushText(plain(aria).split('\n')[0], rect);
                    if (node.childElementCount === 0) pushText(plain(node.textContent).split('\n')[0], rect);
                  }
                  const pushBar = (rect, aria) => {
                    if (rect.width < 6 || rect.width > box.width * 0.45) return;
                    if (rect.height < 1 || rect.height > box.height * 0.92) return;
                    if (rect.bottom < box.top + 8 || rect.top > box.bottom - 8) return;
                    bars.push({
                      x: rect.left + rect.width / 2,
                      top: rect.top,
                      bottom: rect.bottom,
                      h: rect.height,
                      aria: plain(aria)
                    });
                  };
                  const bars = [];
                  for (const node of el.querySelectorAll('rect, path')) {
                    pushBar(
                      node.getBoundingClientRect(),
                      (node.getAttribute('aria-label') || '') + ' ' + (node.getAttribute('title') || '')
                    );
                  }
                  if (!bars.length) {
                    for (const node of el.querySelectorAll('div')) {
                      const style = window.getComputedStyle(node);
                      const bg = style.backgroundColor || '';
                      if (!bg || bg === 'transparent' || bg === 'rgba(0, 0, 0, 0)') continue;
                      pushBar(node.getBoundingClientRect(), node.getAttribute('aria-label') || '');
                    }
                  }
                  return {
                    texts,
                    bars,
                    top: box.top,
                    bottom: box.bottom,
                    left: box.left,
                    width: box.width,
                    height: box.height
                  };
                }