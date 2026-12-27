() => {
                  const nodes = document.querySelectorAll(
                    "[role='radio'], [role='checkbox'], [class*='slicerText'], [class*='slicerItem']"
                  );
                  for (const node of nodes) {
                    const rect = node.getBoundingClientRect();
                    if (rect.width >= 4 && rect.height >= 4) return true;
                  }
                  return false;
                }