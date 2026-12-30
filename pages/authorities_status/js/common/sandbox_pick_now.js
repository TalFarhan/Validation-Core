({placeholder, value}) => {
                  const input = document.querySelector(
                    "input[placeholder='" + placeholder + "']"
                  );
                  if (!input) return {ok: false, reason: 'no-input'};
                  const parent = input.closest('.ssParent') || input.parentElement;
                  const select = parent ? parent.querySelector('select') : null;
                  const optionCount = select ? select.options.length : 0;
                  const wrap = input.closest('div.ssCombo');
                  if (!wrap) return {ok: false, reason: 'no-wrap', optionCount};
                  const dropdown = wrap.querySelector('ul.Dropdown');
                  const arrow = wrap.querySelector('span.arrow');
                  const open = dropdown
                    && getComputedStyle(dropdown).display !== 'none'
                    && dropdown.children.length > 0;
                  if (!open && arrow && optionCount) arrow.click();
                  let items = dropdown
                    ? Array.from(dropdown.querySelectorAll('li'))
                    : [];
                  let hit = items.find((li) => {
                    const data = (li.getAttribute('data-value') || '').trim();
                    const text = (li.innerText || '').trim();
                    return data === value || text === value || text.includes(value);
                  });
                  if (!hit && dropdown) {
                    // After a date change SmartFilter empties the hidden select,
                    // but the Tokenize click handler still accepts a row.
                    hit = document.createElement('li');
                    hit.setAttribute('data-value', value);
                    hit.setAttribute('data-text', value);
                    hit.textContent = value;
                    dropdown.appendChild(hit);
                    dropdown.style.display = 'block';
                  }
                  if (!hit) {
                    return {
                      ok: false,
                      reason: 'no-row',
                      optionCount,
                      items: items.map((li) => (li.innerText || '').trim()).slice(0, 12),
                    };
                  }
                  hit.click();
                  const tokens = wrap.querySelector('ul.TokensContainer');
                  return {
                    ok: true,
                    optionCount,
                    tokens: tokens ? (tokens.innerText || '') : '',
                  };
                }