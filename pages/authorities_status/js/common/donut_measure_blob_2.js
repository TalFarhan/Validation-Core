(attr) => {
                      document.querySelectorAll('[' + attr + ']').forEach((node) => {
                        node.removeAttribute(attr);
                      });
                    }