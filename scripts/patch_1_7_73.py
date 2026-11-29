from pathlib import Path
import re, sys

project = Path(sys.argv[1])
html = project / "app/src/main/assets/index.html"
gradle = project / "app/build.gradle"
s = html.read_text(encoding="utf-8")

# Remove only the two explanatory paragraphs explicitly marked for removal.
css = r"""
<style id="cloud-panel-clean-173">
.cloud-panel-169 .cloud-head p,
.cloud-panel-169 .cloud-code-hint { display:none !important; }
</style>
"""
s = re.sub(r'<style id="cloud-panel-clean-173">.*?</style>', '', s, flags=re.S)
s = s.replace("</head>", css + "\n</head>", 1)

# Add a fold control to the operation history. The event list remains expanded by default.
js = r"""
<script id="history-fold-and-modal-scroll-173">
(function(){
  if (window.__kaoqinHistory173Installed) return;
  window.__kaoqinHistory173Installed = true;
  let folded = false;
  const baseRender = window.renderGlobalEventHistory;
  if (typeof baseRender !== 'function') throw new Error('历史记录渲染函数不存在');
  window.renderGlobalEventHistory = function(){
    const result = baseRender.apply(this, arguments);
    const root = document.getElementById('history');
    if (!root) return result;
    const summary = root.querySelector('.history-event-summary');
    if (summary) {
      let btn = summary.querySelector('.history-fold-toggle-173');
      if (!btn) {
        btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'history-fold-toggle-173';
        btn.addEventListener('click', function(){
          folded = !folded;
          window.renderGlobalEventHistory();
        });
        const actions = summary.querySelector('.history-event-summary-actions') || summary;
        actions.appendChild(btn);
      }
      btn.textContent = folded ? '展开' : '收起';
    }
    root.querySelectorAll('.history-event-list,.history-deleted-category').forEach(el => {
      el.style.display = folded ? 'none' : '';
    });
    return result;
  };

  // Export-detail sheet: lock the history page behind it and make the sheet itself scroll.
  const originalDetail = window.openExportHistoryDetail;
  if (typeof originalDetail === 'function') {
    window.openExportHistoryDetail = function(){
      const before = new Set(Array.from(document.body.children));
      const result = originalDetail.apply(this, arguments);
      document.body.style.overflow = 'hidden';
      document.documentElement.style.overscrollBehavior = 'none';
      const candidates = Array.from(document.querySelectorAll('body *')).filter(el => {
        if (!el || !el.textContent || !el.textContent.includes('导出汇总详情')) return false;
        const r = el.getBoundingClientRect();
        const st = getComputedStyle(el);
        return r.width > 0 && r.height > 0 && (st.position === 'fixed' || st.position === 'absolute');
      }).sort((a,b) => (a.getBoundingClientRect().width*a.getBoundingClientRect().height) -
                        (b.getBoundingClientRect().width*b.getBoundingClientRect().height));
      const panel = candidates[0];
      if (panel) {
        panel.style.maxHeight = 'calc(100dvh - 24px)';
        panel.style.overflowY = 'auto';
        panel.style.overscrollBehavior = 'contain';
        panel.style.webkitOverflowScrolling = 'touch';
        panel.style.touchAction = 'pan-y';
        let overlay = panel;
        while (overlay.parentElement && overlay.parentElement !== document.body) {
          const st = getComputedStyle(overlay.parentElement);
          if (st.position === 'fixed') { overlay = overlay.parentElement; break; }
          overlay = overlay.parentElement;
        }
        overlay.style.overscrollBehavior = 'none';
        overlay.style.touchAction = 'pan-y';
        const restore = function(){
          document.body.style.overflow = '';
          document.documentElement.style.overscrollBehavior = '';
          observer.disconnect();
        };
        const observer = new MutationObserver(function(){
          if (!document.body.contains(overlay)) restore();
          else {
            const close = Array.from(overlay.querySelectorAll('button,[role="button"]'))
              .find(b => /关闭|返回|取消/.test((b.innerText||b.textContent||'').trim()));
            if (close && !close.dataset.unlock173) {
              close.dataset.unlock173 = '1';
              close.addEventListener('click', function(){ setTimeout(restore, 80); }, {once:true});
            }
          }
        });
        observer.observe(document.body, {childList:true,subtree:true,attributes:true,attributeFilter:['style','class','hidden']});
      }
      return result;
    };
  }
})();
</script>
"""
if 'id="history-fold-and-modal-scroll-173"' not in s:
    if "</body>" not in s: raise SystemExit("HTML body boundary missing")
    s = s.replace("</body>", js + "\n</body>", 1)

if 'id="cloud-panel-clean-173"' not in s or 'history-fold-toggle-173' not in s or 'openExportHistoryDetail' not in s:
    raise SystemExit("1.7.73 feature markers missing")
html.write_text(s, encoding="utf-8")

g = gradle.read_text(encoding="utf-8")
g, c1 = re.subn(r"versionCode\s+82", "versionCode 83", g, count=1)
g, c2 = re.subn(r"versionName\s+['\"]1\.7\.72['\"]", "versionName '1.7.73'", g, count=1)
if c1 != 1 or c2 != 1:
    raise SystemExit("Expected 1.7.72 / versionCode 82 before 1.7.73")
gradle.write_text(g, encoding="utf-8")
print("Applied 1.7.73: concise cloud panel, collapsible operation history, and isolated export-detail scrolling.")
