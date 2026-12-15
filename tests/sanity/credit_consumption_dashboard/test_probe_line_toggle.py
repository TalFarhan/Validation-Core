"""Temporary DOM probe for the line-chart toggle. Not part of the suite."""

import json

import pytest

_DUMP_JS = """
() => {
  function describe(el) {
    if (!el) return null;
    const rect = el.getBoundingClientRect();
    const style = getComputedStyle(el);
    return {
      tag: el.tagName,
      role: el.getAttribute("role"),
      aria: el.getAttribute("aria-label"),
      title: el.getAttribute("title"),
      alt: el.getAttribute("alt"),
      name: el.getAttribute("name"),
      type: el.getAttribute("type"),
      pressed: el.getAttribute("aria-pressed"),
      selected: el.getAttribute("aria-selected"),
      current: el.getAttribute("aria-current"),
      checked: el.getAttribute("aria-checked"),
      expanded: el.getAttribute("aria-expanded"),
      disabled: el.getAttribute("aria-disabled"),
      className: String(el.className || "").slice(0, 220),
      text: (el.innerText || el.textContent || "").replace(/\\s+/g, " ").trim().slice(0, 140),
      display: style.display,
      visibility: style.visibility,
      opacity: style.opacity,
      pointer: style.pointerEvents,
      w: Math.round(rect.width),
      h: Math.round(rect.height),
      x: Math.round(rect.x),
      y: Math.round(rect.y),
    };
  }

  const titles = [];
  const walker = document.createTreeWalker(document.body || document, NodeFilter.SHOW_TEXT);
  let node;
  while ((node = walker.nextNode())) {
    const raw = node.textContent || "";
    if (raw.includes("סכום") && (raw.includes("בשבוע") || raw.includes("יום"))) {
      titles.push({ text: raw.replace(/\\s+/g, " ").trim().slice(0, 120), parent: describe(node.parentElement) });
    }
  }

  let titleEl = null;
  const walker2 = document.createTreeWalker(document.body || document, NodeFilter.SHOW_TEXT);
  while ((node = walker2.nextNode())) {
    const raw = node.textContent || "";
    if (raw.includes("סכום") && raw.includes("בשבוע")) {
      titleEl = node.parentElement;
      break;
    }
  }

  let host = titleEl;
  const climb = [];
  if (titleEl) {
    let current = titleEl;
    for (let i = 0; i < 14 && current; i++) {
      climb.push(describe(current));
      const cls = String(current.className || "");
      if (cls.includes("visualContainer") || cls.includes("visual-container")) {
        host = current;
        break;
      }
      current = current.parentElement;
      host = current;
    }
  }

  const titleBox = titles.map((item) => item.parent).find((item) => item && item.tag === "H3" && item.w > 0);
  const band = [];
  document.querySelectorAll("[class*='visualContainer'], [class*='visual-container'], button, [role='button'], [role='tab']").forEach((el) => {
    const rect = el.getBoundingClientRect();
    if (!titleBox) return;
    const inHeader = rect.y >= titleBox.y - 20 && rect.y <= titleBox.y + 70;
    const inChartX = rect.x >= titleBox.x - 40 && rect.x <= titleBox.x + titleBox.w + 40;
    const small = rect.width >= 8 && rect.height >= 8 && rect.width <= 160 && rect.height <= 80;
    if (!(inHeader && inChartX && small)) return;
    const kids = [];
    el.querySelectorAll("button, [role='button'], svg, img, [aria-label], [title], span, div").forEach((kid) => {
      if (kids.length >= 8) return;
      kids.push(describe(kid));
    });
    band.push({
      ...describe(el),
      html: (el.outerHTML || "").replace(/\\s+/g, " ").slice(0, 500),
      kids,
    });
  });

  const named = [];
  document.querySelectorAll("button, [role='button'], [role='tab'], [title], [aria-label], svg title").forEach((el) => {
    const blob = [
      el.getAttribute && el.getAttribute("aria-label"),
      el.getAttribute && el.getAttribute("title"),
      el.textContent,
      el.className,
    ].join(" ");
    if (/גרף|Line|line chart|column|עמוד|chart/i.test(blob)) named.push(describe(el));
  });

  return {
    href: location.href,
    titles,
    climb,
    band: band.slice(0, 30),
    sandboxCount: document.querySelectorAll("iframe.visual-sandbox, iframe").length,
  };
}
"""


@pytest.mark.sanity
def test_probe_line_toggle(credit_consumption_dashboard):
    """Dump the line-chart toggle from the report frame and sandbox frames."""
    page = credit_consumption_dashboard
    handle = page._dashboard_iframe().element_handle()
    assert handle is not None
    report = handle.content_frame()
    assert report is not None
    frames = [report, *report.child_frames]
    print("\n[probe] frame-count", len(frames))
    for index, child in enumerate(frames):
        try:
            url = child.url
        except Exception as exc:
            url = f"url-error {exc}"
        print(f"\n[probe] FRAME {index} {url}")
        try:
            data = child.evaluate(_DUMP_JS)
        except Exception as exc:
            print(f"[probe] evaluate failed: {exc}")
            continue
        print(json.dumps(data, ensure_ascii=False, indent=2))
