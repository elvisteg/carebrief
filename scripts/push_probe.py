"""Try to turn on phone notifications on the live site in a real browser and report what OneSignal says."""
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    try:
        b = p.chromium.launch(channel="chromium", args=["--no-sandbox"])  # new headless mode: real notification permissions
    except Exception:
        b = p.chromium.launch(args=["--no-sandbox"])
    ctx = b.new_context(viewport={"width": 1280, "height": 900}, permissions=["notifications"])
    pg = ctx.new_page()
    logs = []
    pg.on("console", lambda m: logs.append(f"console.{m.type}: {m.text[:300]}"))
    pg.on("pageerror", lambda e: logs.append(f"pageerror: {str(e)[:300]}"))
    pg.on("response", lambda r: logs.append(f"HTTP {r.status} {r.request.method} {r.url[:160]}") if "onesignal" in r.url else None)
    pg.on("requestfailed", lambda r: logs.append(f"FAILED {r.url[:160]} {r.failure}") if "onesignal" in r.url or "sw.js" in r.url else None)
    pg.goto("https://sanivius.com/", wait_until="networkidle")
    pg.evaluate("localStorage.setItem('sanivius.state', JSON.stringify('Texas')); localStorage.setItem('sanivius.sizeasked', '1'); localStorage.setItem('sanivius.installhint', JSON.stringify('installed'))"); pg.reload(wait_until="networkidle")
    import re
    m = re.search(r"pushAppId: '([0-9a-f-]{36})'", pg.content())
    print("## appId in page:", (m.group(1)[:8] + "…") if m else "missing")
    if m:
        import json, urllib.request
        try:
            cfg = json.loads(urllib.request.urlopen("https://api.onesignal.com/sync/" + m.group(1) + "/web", timeout=20).read())
            def walk(d, path=""):
                if isinstance(d, dict):
                    for k, v in d.items(): yield from walk(v, path + "." + k)
                elif isinstance(d, (str, int, bool)) or d is None:
                    yield path, d
            for k, v in walk(cfg):
                if any(w in k.lower() for w in ("origin", "siteurl", "site_url", "url", "subdomain", "https", "serviceworker", "path", "safari", "enabled", "integration", "vapid")):
                    print("## config", k, "=", str(v)[:120])
        except Exception as e:
            print("## config fetch failed", e)
    print("## Notification.permission:", pg.evaluate("Notification.permission"))
    pg.click("#bell"); pg.wait_for_timeout(800)
    btn = pg.locator("[data-pushon]")
    print("## turn-on button present:", btn.count())
    if btn.count():
        btn.first.click()
        pg.wait_for_timeout(15000)
    if not btn.count():
        # Start OneSignal the same way the page does, to see whether it accepts this site.
        print("## direct init:", pg.evaluate("""(function(){ return new Promise(function(res){
          var m = document.documentElement.innerHTML.match(/pushAppId: '([0-9a-f-]{36})'/); if (!m) return res('no app id');
          window.OneSignalDeferred = window.OneSignalDeferred || [];
          var sc = document.createElement('script'); sc.src = 'https://cdn.onesignal.com/sdks/web/v16/OneSignalSDK.page.js'; sc.onerror = function(){ res('sdk load failed'); }; document.head.appendChild(sc);
          window.OneSignalDeferred.push(function (OS) {
            return OS.init({ appId: m[1], serviceWorkerPath: 'sw.js', serviceWorkerParam: { scope: '/' }, notifyButton: { enable: false } })
              .then(function(){ res('init ok; permission ' + OS.Notifications.permission + '; supported ' + OS.Notifications.isPushSupported()); }, function(e){ res('init failed: ' + (e && (e.message || e))); });
          });
          setTimeout(function(){ res('init timeout'); }, 20000);
        }); })()"""))
    print("## toast:", pg.evaluate("(document.getElementById('toast')||{}).textContent || ''"))
    print("## saved push flag:", pg.evaluate("localStorage.getItem('sanivius.push')"))
    print("## service workers:", pg.evaluate("navigator.serviceWorker.getRegistrations().then(rs => rs.map(r => r.scope + ' ' + ((r.active||r.installing||r.waiting||{}).scriptURL||'')))"))
    try:
        print("## OneSignal state:", pg.evaluate("""new Promise(res => { if (!window.OneSignal) return res('no OneSignal'); try { res(JSON.stringify({ id: OneSignal.User.PushSubscription.id, optedIn: OneSignal.User.PushSubscription.optedIn, token: !!OneSignal.User.PushSubscription.token, perm: OneSignal.Notifications.permission })); } catch (e) { res('err ' + e); } })"""))
    except Exception as e:
        print("## OneSignal state error", e)
    print("## log:")
    for l in logs[-60:]:
        print("   ", l)
    b.close()
