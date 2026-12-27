(node, delta) => {
                    const canScroll = (el) =>
                        !!el && el.scrollHeight > el.clientHeight + 1;
                    let target = canScroll(node) ? node : null;
                    if (!target) {
                        for (const el of node.querySelectorAll("*")) {
                            if (canScroll(el)) {
                                target = el;
                                break;
                            }
                        }
                    }
                    if (!target) {
                        let parent = node.parentElement;
                        while (parent) {
                            if (canScroll(parent)) {
                                target = parent;
                                break;
                            }
                            parent = parent.parentElement;
                        }
                    }
                    if (!target) {
                        return null;
                    }
                    const before = target.scrollTop;
                    const next = Math.max(0, before + delta);
                    target.scrollTop = next;
                    return target.scrollTop !== before;
                }