(prev) => {
                  const nodes = document.querySelectorAll(
                    "[role='radio'], [role='checkbox'], [class*='slicerText']"
                  );
                  const dateLike = /היום|\d{1,2}\D+\d{1,2}\D+\d{2,4}/;
                  let last = '';
                  for (const node of nodes) {
                    const rect = node.getBoundingClientRect();
                    if (rect.width < 4 || rect.height < 4) continue;
                    const text = (node.innerText || '').replace(/\s+/g, ' ').trim();
                    if (text && dateLike.test(text)) last = text;
                  }
                  return !!last && last !== prev;
                }