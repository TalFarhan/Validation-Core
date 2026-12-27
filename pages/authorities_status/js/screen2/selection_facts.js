(node) => {
                  try {
                    const plain = (value) => (value || '')
                      .replace(/[\u200e\u200f\u202a-\u202c]/g, '')
                      .replace(/\s+/g, ' ')
                      .trim();
                    const dedupe = (text) => {
                      if (text.length >= 2 && text.length % 2 === 0) {
                        const half = text.slice(0, text.length / 2);
                        if (half === text.slice(text.length / 2)) return half;
                      }
                      return text;
                    };
                    const dateIn = (value) => {
                      const matched = dedupe(plain(value)).match(
                        /\d{1,2}\/\d{1,2}\/\d{2,4}/
                      );
                      return matched ? matched[0] : '';
                    };
                    const doc = node.ownerDocument;
                    const hostRect = node.getBoundingClientRect();
                    const axis = [];
                    const seenDates = new Set();
                    for (const el of node.querySelectorAll('text, tspan')) {
                      const date = dateIn(el.textContent || '');
                      if (!date || seenDates.has(date)) continue;
                      const rect = el.getBoundingClientRect();
                      if (rect.width < 2 || rect.height < 2) continue;
                      seenDates.add(date);
                      const style = doc.defaultView.getComputedStyle(el);
                      axis.push({
                        date,
                        x: rect.left + rect.width / 2,
                        weight: style.fontWeight || '',
                        fill: String(el.getAttribute('fill') || style.fill || '').slice(0, 32)
                      });
                    }
                    axis.sort((a, b) => a.x - b.x);
                    const aria = [];
                    for (const el of doc.querySelectorAll(
                      '[aria-selected="true"], [aria-current="true"]'
                    )) {
                      const label = plain(
                        el.getAttribute('aria-label') || el.textContent || ''
                      ).slice(0, 80);
                      const date = dateIn(label);
                      if (!date) continue;
                      aria.push(date);
                      if (aria.length >= 12) break;
                    }
                    const lines = [];
                    for (const el of node.querySelectorAll('line, rect, path')) {
                      const rect = el.getBoundingClientRect();
                      if (rect.height < 36 || rect.width > 8) continue;
                      const x = rect.left + rect.width / 2;
                      if (x < hostRect.left + 24) continue;
                      lines.push({
                        x,
                        h: Math.round(rect.height),
                        w: Math.round(rect.width * 10) / 10
                      });
                      if (lines.length >= 8) break;
                    }
                    const tooltips = [];
                    for (const el of doc.querySelectorAll(
                      '[role="tooltip"], .tooltip, .callout'
                    )) {
                      const rect = el.getBoundingClientRect();
                      if (rect.width < 4 || rect.height < 4) continue;
                      const text = plain(el.innerText || el.textContent || '').slice(0, 120);
                      if (!dateIn(text)) continue;
                      tooltips.push(text);
                      if (tooltips.length >= 4) break;
                    }
                    const markers = [];
                    for (const el of node.querySelectorAll('circle')) {
                      const rect = el.getBoundingClientRect();
                      if (rect.width < 2 || rect.height < 2) continue;
                      const opacity = Number(
                        el.getAttribute('fill-opacity')
                        || el.getAttribute('opacity')
                        || 1
                      );
                      markers.push({
                        x: rect.left + rect.width / 2,
                        r: Number(el.getAttribute('r') || 0),
                        opacity,
                        cls: String(el.getAttribute('class') || '').slice(0, 48)
                      });
                      if (markers.length >= 48) break;
                    }
                    markers.sort((a, b) => a.x - b.x);
                    return {
                      aria,
                      axis: axis.slice(0, 24).map((item) => ({
                        date: item.date,
                        x: Math.round(item.x),
                        weight: item.weight,
                        fill: item.fill
                      })),
                      lines: lines.map((item) => ({
                        x: Math.round(item.x),
                        h: item.h,
                        w: item.w
                      })),
                      tooltips,
                      markers: markers.map((item) => ({
                        x: Math.round(item.x),
                        r: item.r,
                        opacity: item.opacity,
                        cls: item.cls
                      }))
                    };
                  } catch (err) {
                    return { error: String(err) };
                  }
                }