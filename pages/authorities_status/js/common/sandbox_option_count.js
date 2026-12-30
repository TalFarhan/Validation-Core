(placeholder) => {
                  const input = document.querySelector(
                    "input[placeholder='" + placeholder + "']"
                  );
                  if (!input) return 0;
                  const parent = input.closest('.ssParent') || input.parentElement;
                  const select = parent ? parent.querySelector('select') : null;
                  return select ? select.options.length : 0;
                }