(title) => {
  const plain = (value) => (value || '')
    .replace(/[\u200e\u200f\u202a-\u202e\u2066-\u2069]/g, '')
    .replace(/\s+/g, ' ')
    .trim();
  const fold = (value) => plain(value)
    .replace(/\u05f4/g, '"')
    .replace(/״/g, '"')
    .replace(/\u05f3/g, "'")
    .replace(/׳/g, "'");
  const pagePart = (name) => {
    const folded = fold(name).replace(/\./g, ' ').replace(/\s+/g, ' ').trim();
    for (const prefix of ['ניווט בין עמודים', 'Page navigation']) {
      if (folded.includes(prefix)) return folded.split(prefix).pop().trim();
    }
    return folded;
  };
  const nodes = document.querySelectorAll(
    'button, a, [role="tab"], [role="button"], [role="menuitem"], [role="option"], [role="link"]'
  );
  for (const el of nodes) {
    const selected = el.getAttribute('aria-selected') === 'true'
      || el.getAttribute('aria-current') === 'page'
      || el.getAttribute('aria-current') === 'true';
    if (!selected) continue;
    const rect = el.getBoundingClientRect();
    if (rect.width < 2 || rect.height < 2) continue;
    const name = plain(el.getAttribute('aria-label') || el.innerText || el.getAttribute('title') || '');
    if (name) return pagePart(name);
  }
  const wanted = fold(title);
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let node = walker.nextNode();
  while (node) {
    const text = plain(node.textContent || '');
    const parent = node.parentElement;
    node = walker.nextNode();
    if (!parent || !text) continue;
    const foldedText = fold(text);
    if (foldedText !== wanted && !foldedText.startsWith(wanted + ' ')) continue;
    const rect = parent.getBoundingClientRect();
    if (rect.top > 72 || rect.width < 8 || rect.height < 8 || rect.height > 48) continue;
    return text;
  }
  return '';
}