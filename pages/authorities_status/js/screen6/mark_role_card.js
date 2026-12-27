(payload) => {
                      const attr = payload.attr;
                      document.querySelectorAll('[' + attr + ']').forEach((node) => {
                        node.removeAttribute(attr);
                      });
                      const norm = (value) => (value || '')
                        .replace(/[\u200e\u200f\u202a-\u202e\u2066-\u2069]/g, '')
                        .replace(/[\u200b\u200c\u200d\u2060\ufeff\u00ad]/g, '')
                        .replace(/\u00a0/g, ' ')
                        .replace(/\u05f4/g, '"')
                        .replace(/״/g, '"')
                        .replace(/\u05f3/g, "'")
                        .replace(/׳/g, "'")
                        .replace(/\s+/g, ' ')
                        .trim();
                      const linesOf = (el) => (el.innerText || el.textContent || '')
                        .split('\n')
                        .map(norm)
                        .filter(Boolean);
                      const ownHeading = (el) => {
                        const bits = [];
                        const push = (value) => {
                          const text = norm(value);
                          if (text) bits.push(text);
                        };
                        if (el.getAttribute) {
                          push(el.getAttribute('aria-label'));
                          push(el.getAttribute('title'));
                        }
                        let direct = '';
                        for (const node of el.childNodes || []) {
                          if (node.nodeType === 3) direct += node.nodeValue || '';
                        }
                        push(direct);
                        const lines = linesOf(el);
                        if (lines.length) bits.push(lines[0]);
                        return bits;
                      };
                      const visible = (el) => {
                        const rect = el.getBoundingClientRect();
                        if (rect.width < 8 || rect.height < 8) return false;
                        const style = window.getComputedStyle(el);
                        return style.visibility !== 'hidden' && style.display !== 'none';
                      };
                      const wanted = norm(payload.role);
                      const anchor = norm(payload.anchor || '');
                      const roles = (payload.roles || []).map(norm).filter(Boolean);
                      const ranked = new Map();
                      const pool = [];
                      for (const el of document.querySelectorAll('*')) {
                        if (!visible(el)) continue;
                        const text = norm(el.innerText || el.textContent || '');
                        if (!text || text.length > 80) continue;
                        const lines = linesOf(el);
                        const bits = ownHeading(el);
                        for (const role of roles) {
                          const exactText = text === role;
                          const lineText = lines.includes(role) || bits.includes(role);
                          if (!exactText && !lineText) continue;
                          let parent = el.parentElement;
                          let blocked = false;
                          while (parent) {
                            const parentText = norm(parent.innerText || parent.textContent || '');
                            if (roles.includes(parentText) && parentText !== role) {
                              blocked = true;
                              break;
                            }
                            for (const label of ownHeading(parent)) {
                              if (label !== role && roles.includes(label) && label.includes(role)) {
                                blocked = true;
                                break;
                              }
                            }
                            if (blocked) break;
                            parent = parent.parentElement;
                          }
                          if (blocked) continue;
                          const rect = el.getBoundingClientRect();
                          const area = rect.width * rect.height;
                          const current = ranked.get(role);
                          const betterExact = exactText && (!current || !current.exact || area < current.area);
                          const betterLine = !exactText && (!current || (!current.exact && text.length < current.len));
                          const firstLine = lines[0] || '';
                          if (
                            exactText
                            || (firstLine === role && rect.height < 52 && rect.width < 320)
                          ) {
                            pool.push({ role, el, area, top: rect.top });
                          }
                          if (betterExact || betterLine) {
                            ranked.set(role, { el, exact: exactText || !!(current && current.exact && !betterLine), area, len: text.length });
                          }
                        }
                      }
                      const headers = [];
                      for (const role of roles) {
                        const options = pool.filter((item) => item.role === role);
                        if (!options.length) {
                          const hit = ranked.get(role);
                          if (hit) headers.push({ role, el: hit.el });
                          continue;
                        }
                        const mates = (item) => pool.filter((other) => (
                          other.role !== role && Math.abs(other.top - item.top) < 36
                        )).length;
                        const score = (item) => mates(item) * 10 + (item.top < 100 ? -100 : 0);
                        options.sort((a, b) => (score(b) - score(a)) || (a.area - b.area));
                        headers.push({ role, el: options[0].el });
                      }
                      const header = headers.find((item) => item.role === wanted);
                      if (!header) {
                        return JSON.stringify({
                          error: 'no-header',
                          wanted,
                          headers: headers.map((item) => item.role),
                        });
                      }
                      const othersInside = (root) => headers.some(
                        (item) => item.el !== header.el && root.contains && root.contains(item.el)
                      );
                      const pointIn = (el, rect) => {
                        const box = el.getBoundingClientRect();
                        const cx = box.left + box.width / 2;
                        const cy = box.top + box.height / 2;
                        return cx >= rect.left && cx <= rect.right && cy >= rect.top && cy <= rect.bottom;
                      };
                      const namesAnotherRole = (value) => roles.some(
                        (role) => role !== wanted && value.includes(role)
                      );
                      let best = header.el;
                      let node = header.el.parentElement;
                      let depth = 0;
                      while (node && depth < 18) {
                        if (othersInside(node)) break;
                        const rect = node.getBoundingClientRect();
                        if (rect.width < 8 || rect.height < 8) break;
                        if (rect.width > 420 || rect.height > 560) break;
                        const text = norm(node.innerText || node.textContent || '');
                        if (namesAnotherRole(text)) break;
                        best = node;
                        node = node.parentElement;
                        depth += 1;
                      }
                      const bestText = norm(best.innerText || best.textContent || '');
                      const boxOf = (el) => {
                        const rect = el.getBoundingClientRect();
                        return {
                          top: rect.top,
                          left: rect.left,
                          right: rect.right,
                          bottom: rect.bottom,
                          width: rect.width,
                          height: rect.height,
                          cx: rect.left + rect.width / 2,
                          cy: rect.top + rect.height / 2,
                        };
                      };
                      const directText = (el) => {
                        let direct = '';
                        for (const child of el.childNodes || []) {
                          if (child.nodeType === 3) direct += child.nodeValue || '';
                        }
                        return norm(direct);
                      };
                      const describe = (el) => {
                        if (!el) return '';
                        const bits = [];
                        const walk = (current, depth) => {
                          if (!current || depth > 3 || bits.length > 40) return;
                          if (current.getAttribute) {
                            bits.push(current.getAttribute('aria-label') || '');
                            bits.push(current.getAttribute('title') || '');
                            bits.push(current.getAttribute('class') || '');
                          }
                          bits.push((current.innerText || '').slice(0, 80));
                          for (const child of current.children || []) walk(child, depth + 1);
                        };
                        walk(el, 0);
                        return bits.join('\n');
                      };
                      const paint = (el) => {
                        if (!el) return '';
                        const bits = [];
                        let current = el;
                        for (let depth = 0; current && depth < 4; depth += 1) {
                          const style = window.getComputedStyle(current);
                          bits.push(style.backgroundColor || '');
                          bits.push(style.color || '');
                          bits.push(style.fill || '');
                          current = current.parentElement;
                        }
                        return bits.join('\n');
                      };
                      const wantedRows = Array.isArray(payload.municipalities)
                        ? payload.municipalities : [];
                      const hints = wantedRows
                        .map((row) => norm(row.extra || ''))
                        .filter(Boolean);
                      const columnOk = (blob) => {
                        const text = norm(blob);
                        if (anchor && !text.includes(anchor)) return false;
                        if (hints.length && !hints.some((item) => text.includes(item))) return false;
                        if (!text.includes('התייצבו')) return false;
                        return true;
                      };
                      const enrich = (leaves) => {
                        if (!leaves.length) return leaves;
                        let top = Infinity;
                        let bottom = -Infinity;
                        let left = Infinity;
                        let right = -Infinity;
                        for (const leaf of leaves) {
                          top = Math.min(top, leaf.b.top);
                          bottom = Math.max(bottom, leaf.b.bottom);
                          left = Math.min(left, leaf.b.left);
                          right = Math.max(right, leaf.b.right);
                        }
                        const extra = [];
                        const nodes = document.querySelectorAll('text, tspan, title, [aria-label], [title]');
                        for (const el of nodes) {
                          const svg = el.namespaceURI && String(el.namespaceURI).includes('svg');
                          const raw = svg
                            ? (el.textContent || '')
                            : ((el.getAttribute && (el.getAttribute('aria-label') || el.getAttribute('title'))) || '');
                          const own = norm(raw);
                          if (!own || own.length > 48 || !/\d/.test(own)) continue;
                          if (!visible(el) && !svg) continue;
                          const box = boxOf(el);
                          if (box.width < 1 || box.height < 1) continue;
                          if (box.cx < left - 80 || box.cx > right + 80) continue;
                          if (box.cy < top - 40 || box.cy > bottom + 24) continue;
                          extra.push({ own, b: box, el });
                        }
                        return leaves.concat(extra);
                      };
                      const summaryOf = (leaves) => {
                        const labels = (payload.summary || []).map(norm).filter(Boolean);
                        const isNumber = (value) => /^-?\d+(?:\.\d+)?$/.test(
                          (value || '').replace(/,/g, '')
                        );
                        const summary = {};
                        const labelNodes = [];
                        for (const label of labels) {
                          let best = null;
                          let bestArea = Infinity;
                          for (const leaf of leaves) {
                            if (leaf.own !== label) continue;
                            const area = leaf.b.width * leaf.b.height;
                            if (!best || area < bestArea) {
                              best = leaf;
                              bestArea = area;
                            }
                          }
                          if (best) labelNodes.push(best);
                        }
                        if (labelNodes.length === labels.length) {
                          labelNodes.sort((a, b) => a.b.cy - b.b.cy);
                          const bandLeft = Math.min.apply(null, labelNodes.map((leaf) => leaf.b.left)) - 180;
                          const bandRight = Math.max.apply(null, labelNodes.map((leaf) => leaf.b.right)) + 48;
                          const top = labelNodes[0].b.cy - 28;
                          const bottom = labelNodes[labelNodes.length - 1].b.cy + 28;
                          const stacked = [];
                          for (const leaf of leaves) {
                            if (!isNumber(leaf.own)) continue;
                            if (leaf.b.height > 32 || leaf.b.width > 72) continue;
                            if (leaf.b.cx < bandLeft || leaf.b.cx > bandRight) continue;
                            if (leaf.b.cy < top || leaf.b.cy > bottom) continue;
                            stacked.push(leaf);
                          }
                          stacked.sort((a, b) => a.b.cy - b.b.cy);
                          const rows = [];
                          for (const leaf of stacked) {
                            const last = rows[rows.length - 1];
                            if (last && Math.abs(last.b.cy - leaf.b.cy) < 10) continue;
                            rows.push(leaf);
                          }
                          if (rows.length === labelNodes.length) {
                            labelNodes.forEach((leaf, index) => {
                              summary[leaf.own] = rows[index].own;
                            });
                            return summary;
                          }
                        }
                        const pairs = [];
                        for (const label of labels) {
                          for (const leaf of leaves) {
                            const own = leaf.own;
                            const inline = own.match(/^(-?\d+(?:\.\d+)?)\s+(.+)$/);
                            if (own.startsWith(label + ' ')) {
                              const rest = own.slice(label.length).trim();
                              if (isNumber(rest)) pairs.push({ label, value: rest, dist: -1, key: own });
                            }
                            if (inline && inline[2] === label) {
                              pairs.push({ label, value: inline[1], dist: -1, key: own });
                            }
                            if (own !== label) continue;
                            for (const other of leaves) {
                              if (!isNumber(other.own)) continue;
                              if (other.b.height > 32 || other.b.width > 72) continue;
                              const dy = Math.abs(other.b.cy - leaf.b.cy);
                              const dx = Math.abs(other.b.cx - leaf.b.cx);
                              if (dy > 22 || dx > 160) continue;
                              pairs.push({
                                label,
                                value: other.own,
                                dist: dy * 20 + dx,
                                key: Math.round(other.b.cx / 6) + ':' + Math.round(other.b.cy / 6),
                              });
                            }
                          }
                        }
                        pairs.sort((a, b) => a.dist - b.dist);
                        const usedLabels = new Set();
                        const usedNumbers = new Set();
                        for (const pair of pairs) {
                          const numberKey = pair.key + ':' + pair.value;
                          if (usedLabels.has(pair.label) || usedNumbers.has(numberKey)) continue;
                          usedLabels.add(pair.label);
                          usedNumbers.add(numberKey);
                          summary[pair.label] = pair.value;
                        }
                        return summary;
                      };
                      const finish = (blob, leaves) => {
                        leaves = enrich(leaves);
                        const rows = wantedRows.map((row) => {
                          const name = norm(row.name || '');
                          const extra = norm(row.extra || '');
                          let hit = null;
                          let hitLen = Infinity;
                          const nameLeaves = leaves.filter((leaf) => name && (
                            leaf.own === name || leaf.own.endsWith(' ' + name) || leaf.own.startsWith(name + ' ')
                          ));
                          const pool = nameLeaves.length ? nameLeaves : leaves.filter((leaf) => name && leaf.own.includes(name));
                          if (!extra) {
                            for (const leaf of pool) {
                              if (leaf.own.length >= hitLen) continue;
                              hit = leaf;
                              hitLen = leaf.own.length;
                            }
                          } else {
                            const foldSofit = (value) => (value || '')
                              .replace(/ץ/g, 'צ')
                              .replace(/ם/g, 'מ')
                              .replace(/ן/g, 'נ')
                              .replace(/ף/g, 'פ')
                              .replace(/ך/g, 'כ');
                            const parts = extra.split(' ').filter((part) => part && part !== name);
                            const markers = parts.slice().sort((a, b) => b.length - a.length);
                            markers.push(extra);
                            let markerLeaf = null;
                            for (const marker of markers) {
                              let markerLen = Infinity;
                              for (const leaf of leaves) {
                                if (!foldSofit(leaf.own).includes(foldSofit(marker))) continue;
                                if (leaf.own.length >= markerLen) continue;
                                markerLeaf = leaf;
                                markerLen = leaf.own.length;
                              }
                              if (markerLeaf) break;
                            }
                            if (markerLeaf) {
                              let bestDy = Infinity;
                              for (const leaf of pool) {
                                const dy = Math.abs(leaf.b.cy - markerLeaf.b.cy);
                                if (dy < bestDy) {
                                  bestDy = dy;
                                  hit = leaf.own.includes(marker) ? markerLeaf : leaf;
                                }
                              }
                              if (bestDy > 80) hit = markerLeaf;
                            }
                          }
                          let indicator = '';
                          if (hit) {
                            let icon = null;
                            let iconDist = Infinity;
                            for (const el of document.querySelectorAll('svg, img, i, span, div')) {
                              if (!visible(el)) continue;
                              const box = boxOf(el);
                              if (box.width < 8 || box.height < 8 || box.width > 40 || box.height > 40) continue;
                              if (Math.abs(box.cy - hit.b.cy) > 16) continue;
                              const dist = Math.abs(box.cx - hit.b.cx);
                              if (dist < 8 || dist > 100 || dist >= iconDist) continue;
                              const label = norm(el.innerText || '');
                              if (label && label.includes(name)) continue;
                              icon = el;
                              iconDist = dist;
                            }
                            indicator = [describe(icon), paint(icon), paint(hit.el)].join('\n');
                          }
                          return { found: !!hit, indicator };
                        });
                        return { ok: true, blob, rows, summary: summaryOf(leaves) };
                      };
                      const leavesUnder = (root) => {
                        const leaves = [];
                        const nodes = root.querySelectorAll ? root.querySelectorAll('*') : [];
                        for (const el of nodes) {
                          const own = directText(el);
                          if (!own) continue;
                          leaves.push({ own, b: boxOf(el), el });
                        }
                        return leaves;
                      };
                      if (best !== header.el && columnOk(best.innerText || '')) {
                        return finish(best.innerText || '', leavesUnder(best));
                      }
                      const headerRect = header.el.getBoundingClientRect();
                      const headerX = headerRect.left + headerRect.width / 2;
                      const headerY = headerRect.top + headerRect.height / 2;
                      const surfaces = [];
                      for (const el of document.querySelectorAll('div, section, article, li')) {
                        if (!visible(el)) continue;
                        const rect = el.getBoundingClientRect();
                        if (rect.width < 120 || rect.width > 500) continue;
                        if (rect.height < 140 || rect.height > 640) continue;
                        if (headerX < rect.left || headerX > rect.right) continue;
                        if (headerY < rect.top || headerY > rect.bottom) continue;
                        if (headers.some((item) => item.el !== header.el && pointIn(item.el, rect))) continue;
                        const style = window.getComputedStyle(el);
                        const bg = style.backgroundColor || '';
                        const opaque = bg && bg !== 'transparent'
                          && !/^rgba\(\s*0\s*,\s*0\s*,\s*0\s*,\s*0/.test(bg);
                        if (!opaque && (!style.boxShadow || style.boxShadow === 'none')) continue;
                        const text = norm(el.innerText || el.textContent || '');
                        if (anchor && !text.includes(anchor)) continue;
                        surfaces.push({ el, area: rect.width * rect.height });
                      }
                      surfaces.sort((a, b) => a.area - b.area);
                      if (surfaces.length && columnOk(surfaces[0].el.innerText || '')) {
                        return finish(surfaces[0].el.innerText || '', leavesUnder(surfaces[0].el));
                      }
                      const headerBoxes = headers.map((item) => ({
                        role: item.role,
                        box: boxOf(item.el),
                      }));
                      const mine = headerBoxes.find((item) => item.role === wanted) || {
                        box: boxOf(header.el),
                      };
                      const seed = boxOf(best);
                      const row = headerBoxes.filter((item) => Math.abs(item.box.top - mine.box.top) < 40);
                      row.sort((a, b) => a.box.left - b.box.left);
                      const gaps = [];
                      for (let index = 1; index < row.length; index += 1) {
                        gaps.push(row[index].box.cx - row[index - 1].box.cx);
                      }
                      gaps.sort((a, b) => a - b);
                      const pitch = gaps.length ? gaps[Math.floor(gaps.length / 2)] : 230;
                      let regionRight = seed.width >= pitch * 0.55 ? seed.right + 6 : seed.right + 8;
                      let regionLeft = seed.width >= pitch * 0.55
                        ? seed.left - 6
                        : regionRight - Math.max(pitch - 16, 80);
                      const lower = headerBoxes
                        .filter((item) => (
                          item.box.top > seed.top + 170
                          && item.box.cx > regionLeft
                          && item.box.cx < regionRight
                        ))
                        .map((item) => item.box.top);
                      const bottom = lower.length
                        ? Math.min.apply(null, lower) - 6
                        : seed.top + Math.max(pitch * 1.6, 360);
                      const anchorBoxes = [];
                      for (const el of document.querySelectorAll('*')) {
                        const own = directText(el);
                        if (!own || !anchor || !own.includes(anchor)) continue;
                        const box = boxOf(el);
                        if (box.cy < seed.top - 8 || box.cy > bottom + 40) continue;
                        if (Math.abs(box.cx - seed.cx) > pitch * 0.85) continue;
                        anchorBoxes.push(box);
                      }
                      if (anchorBoxes.length) {
                        anchorBoxes.sort((a, b) => Math.abs(a.cx - seed.cx) - Math.abs(b.cx - seed.cx));
                        regionLeft = Math.min(regionLeft, anchorBoxes[0].left - 16);
                        regionRight = Math.max(regionRight, anchorBoxes[0].right + 16);
                      }
                      const leaves = [];
                      for (const el of document.querySelectorAll('*')) {
                        const own = directText(el);
                        if (!own || own.length > 48) continue;
                        if (!visible(el)) continue;
                        const box = boxOf(el);
                        if (box.cx < regionLeft || box.cx > regionRight) continue;
                        if (box.cy < seed.top - 8 || box.cy > bottom) continue;
                        leaves.push({ own, b: box, el });
                      }
                      leaves.sort((a, b) => (
                        Math.abs(a.b.top - b.b.top) > 8 ? a.b.top - b.b.top : b.b.right - a.b.right
                      ));
                      const blob = leaves.map((leaf) => leaf.own).join('\n');
                      if (columnOk(blob)) {
                        return finish(blob, leaves);
                      }
                      if (hints.length) {
                        let hintEl = null;
                        let hintLen = Infinity;
                        for (const el of document.querySelectorAll('*')) {
                          const own = directText(el);
                          const full = norm(el.innerText || el.textContent || '');
                          const matched = hints.find((item) => (
                            (own && own.includes(item))
                            || full === item
                            || (full.includes(item) && full.length < item.length + 16)
                          ));
                          if (!matched || full.length >= hintLen) continue;
                          if (!visible(el)) continue;
                          hintEl = el;
                          hintLen = full.length;
                        }
                        if (hintEl) {
                          const hintBox = boxOf(hintEl);
                          const span = Math.max(210, Math.min((pitch || 230) - 8, 320));
                          let hintRight = hintBox.right + 36;
                          let hintLeft = hintRight - span;
                          for (const el of document.querySelectorAll('*')) {
                            const own = directText(el);
                            if (own !== wanted) continue;
                            const box = boxOf(el);
                            if (box.top > hintBox.top || hintBox.top - box.top > 320) continue;
                            if (Math.abs(box.cx - hintBox.cx) > span) continue;
                            hintRight = Math.max(hintRight, box.right + 12);
                            hintLeft = Math.min(hintLeft, box.left - 12, hintRight - span);
                          }
                          const hintTop = hintBox.top - Math.max(320, (pitch || 230) * 1.3);
                          const hintBottom = hintBox.bottom + 100;
                          const hintLeaves = [];
                          for (const el of document.querySelectorAll('*')) {
                            const own = directText(el);
                            if (!own || own.length > 60) continue;
                            if (!visible(el)) continue;
                            const box = boxOf(el);
                            if (box.cx < hintLeft || box.cx > hintRight) continue;
                            if (box.cy < hintTop || box.cy > hintBottom) continue;
                            hintLeaves.push({ own, b: box, el });
                          }
                          hintLeaves.sort((a, b) => (
                            Math.abs(a.b.top - b.b.top) > 8 ? a.b.top - b.b.top : b.b.right - a.b.right
                          ));
                          const hintBlob = hintLeaves.map((leaf) => leaf.own).join('\n');
                          if (columnOk(hintBlob)) return finish(hintBlob, hintLeaves);
                        }
                      }
                      return JSON.stringify({
                        error: 'no-card',
                        wanted,
                        anchor,
                        headers: headers.map((item) => item.role),
                        climbDepth: depth,
                        climbText: bestText.slice(0, 120),
                        seed: { top: seed.top, left: seed.left, width: seed.width, height: seed.height },
                        region: { left: regionLeft, right: regionRight, bottom },
                        pitch,
                      });
                    }