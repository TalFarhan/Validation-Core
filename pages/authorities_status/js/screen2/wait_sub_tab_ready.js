(tabName) => {
                  const plain = (value) => (value || '')
                    .replace(/[\u200e\u200f\u202a-\u202c]/g, '')
                    .replace(/\s+/g, ' ')
                    .trim();
                  const shown = (el) => {
                    const style = window.getComputedStyle(el);
                    if (style.display === 'none' || style.visibility === 'hidden') return false;
                    if (Number(style.opacity) === 0) return false;
                    const rect = el.getBoundingClientRect();
                    return rect.width >= 8 && rect.height >= 8;
                  };
                  const trendChart = (text) => (
                    text.includes('מגמות ציונים')
                    && (
                      text.includes('פגיעה בסביבה')
                      || text.includes('סניטצייה')
                      || text.includes('סניטציה')
                      || /\d{2}\/\d{2}\/2025/.test(text)
                    )
                  );
                  if (tabName === 'מגמת ציון סופי') {
                    for (const svg of document.querySelectorAll('svg, canvas')) {
                      if (!shown(svg)) continue;
                      const rect = svg.getBoundingClientRect();
                      if (rect.width < 400 || rect.height < 160) continue;
                      const text = svg.textContent || '';
                      if (!/2025/.test(text) && !text.includes('ללא ציון')) continue;
                      const hit = document.elementFromPoint(
                        rect.left + rect.width / 2,
                        rect.top + rect.height * 0.45
                      );
                      if (!hit || (hit !== svg && !svg.contains(hit) && !hit.contains(svg))) continue;
                      return true;
                    }
                    return false;
                  }
                  if (tabName === 'טבלת ציונים') {
                    for (const el of document.querySelectorAll('[role="columnheader"], [role="grid"]')) {
                      if (!shown(el)) continue;
                      const text = plain(el.innerText || el.textContent || '');
                      if (text.includes('English_Date')) continue;
                      if (
                        text.includes('ציון סופי')
                        || (text.includes('מחוז') && text.includes('ציון'))
                      ) return true;
                    }
                    return false;
                  }
                  if (tabName === 'מגמות ציונים') {
                    for (const el of document.querySelectorAll('[class*="visualContainer"], visual-modern')) {
                      if (!shown(el)) continue;
                      const rect = el.getBoundingClientRect();
                      if (rect.width < 400 || rect.height < 180) continue;
                      if (!el.querySelector('svg, canvas')) continue;
                      const text = plain(el.innerText || el.textContent || '');
                      if (trendChart(text)) return true;
                    }
                    return false;
                  }
                  for (const el of document.querySelectorAll('span, div, p')) {
                    if (!shown(el)) continue;
                    if (plain(el.textContent || '') === 'כוח אדם') return true;
                  }
                  return false;
                }
