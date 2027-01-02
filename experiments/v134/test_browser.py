"""Browser acceptance suite with synthetic users only."""
import json,ssl,urllib.request,urllib.parse,urllib.error
from playwright.sync_api import sync_playwright
from test_staging import A,B,C
D={**A,"address1":"55 Birch Ave"}
E={**C,"address1":"18 Cedar Ave"}
F={**A,"address1":"99 Maple Ave"}
ROWS=[]
def check(name,observed,expected):
    ROWS.append({"case":name,"actual":observed,"expected":expected})
    assert observed==expected,(name,observed,expected)
def login(browser,base,user,password):
    context=browser.new_context();page=context.new_page();page.goto(base)
    page.get_by_role("link",name="Sign in").click()
    page.locator("#username").fill(user);page.locator("#password").fill(password)
    page.locator("#kc-login").click()
    page.get_by_role("heading",name="Submit an address change").wait_for(timeout=30000)
    cookies=context.cookies(base);session=next(c for c in cookies if c["name"]=="__Host-stage")
    check(user+"_secure_session",session["httpOnly"] and session["secure"] and session["sameSite"]=="Lax",True)
    check(user+"_no_browser_oidc_token",page.evaluate("Object.keys(localStorage).length + Object.keys(sessionStorage).length"),0)
    return context,page
def stage(page,order,addr,expected="Review exact address change"):
    page.locator('[name="order_id"]').fill(order)
    for k,v in addr.items():page.locator('[name="'+k+'"]').fill(v)
    page.get_by_role("button",name="Submit for review").click(timeout=180000)
    page.wait_for_load_state("domcontentloaded",timeout=180000)
    title=page.locator("h1").text_content();print("Stage page:",title,flush=True);assert title==expected,(title,expected)
def run(base, passwords, spki, snapshot, ca_path, browser_binary, screenshot=None):
    ROWS.clear()
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=str(browser_binary),headless=True,args=["--no-sandbox","--ignore-certificate-errors-spki-list="+spki])
        ca,alice=login(browser,base,"alice",passwords["alice"])
        cb,bob=login(browser,base,"bob",passwords["bob"])
        stage(alice,"order-a",D)
        alice.get_by_role("heading",name="Review exact address change").wait_for(timeout=180000)
        check("alice_preview_exact",alice.get_by_text(D["address1"],exact=True).count(),1)
        alice.reload();alice.get_by_role("heading",name="Review exact address change").wait_for()
        check("pending_review_reload",alice.get_by_text(D["address1"],exact=True).count(),1)
        if screenshot:alice.screenshot(path=str(screenshot),full_page=True)
        check("no_state_before_customer_review",snapshot()["order-a"]["revision"],1)
        # Missing/modified CSRF and fingerprint never approve. Browser sends same-origin fetch.
        r=alice.evaluate("""async()=>{let f=new URLSearchParams(new FormData(document.querySelector('#decision')));f.set('csrf','wrong');f.set('confirm','yes');return (await fetch('/decide',{method:'POST',body:f})).status}""")
        check("csrf_denied",r,403)
        r=alice.evaluate("""async()=>{let f=new URLSearchParams(new FormData(document.querySelector('#decision')));f.set('fingerprint','wrong');f.set('confirm','yes');return (await fetch('/decide',{method:'POST',body:f})).status}""")
        check("fingerprint_denied",r,403)
        # Preserve exact form for repeated click test after success.
        saved=alice.evaluate("""()=>Array.from(new FormData(document.querySelector('#decision')).entries())""")
        data=dict(saved);data["confirm"]="yes"
        cookie=next(c["value"] for c in ca.cookies(base) if c["name"]=="__Host-stage")
        req=urllib.request.Request(base+"/decide",data=urllib.parse.urlencode(data).encode(),headers={"Origin":"https://untrusted.invalid","Cookie":"__Host-stage="+cookie,"Content-Type":"application/x-www-form-urlencoded"})
        try:
            with urllib.request.urlopen(req,context=ssl.create_default_context(cafile=ca_path),timeout=5) as r:status=r.status
        except urllib.error.HTTPError as e:status=e.code
        check("wrong_origin_denied",status,403)
        data["csrf"]=bob.locator('[name="csrf"]').first.input_value()
        status=bob.evaluate("""async data=>(await fetch('/decide',{method:'POST',body:new URLSearchParams(data)})).status""",data)
        check("cross_session_review_denied",status,403)
        alice.get_by_role("button",name="Approve exact change").click()
        alice.get_by_role("heading",name="Change committed").wait_for()
        check("alice_approved",snapshot()["order-a"]["address"],D)
        r=alice.evaluate("""async (entries)=>{let f=new URLSearchParams(entries);f.set('confirm','yes');return (await fetch('/decide',{method:'POST',body:f})).status}""",saved)
        check("repeated_review_denied",r,403)
        alice.get_by_role("link",name="New address change").click()
        stage(alice,"order-a",F);alice.get_by_role("heading",name="Review exact address change").wait_for(timeout=180000)
        alice.get_by_role("button",name="Decline").click();alice.get_by_role("heading",name="Change declined").wait_for()
        check("alice_declined_state_unchanged",snapshot()["order-a"]["address"],D)
        stage(bob,"order-a",F,"No change made");bob.get_by_role("heading",name="No change made").wait_for(timeout=180000)
        check("bob_cross_account_denied",snapshot()["order-a"]["address"],D)
        bob.get_by_role("link",name="New address change").click()
        stage(bob,"order-b",E);bob.get_by_role("heading",name="Review exact address change").wait_for(timeout=180000)
        check("bob_before_approval",snapshot()["order-b"]["revision"],1)
        bob.get_by_role("button",name="Approve exact change").click();bob.get_by_role("heading",name="Change committed").wait_for()
        check("bob_approved",snapshot()["order-b"]["address"],E)
        check("final_state",snapshot(),{"order-a":{"address":D,"revision":2},"order-b":{"address":E,"revision":2}})
        bob.get_by_role("button",name="Sign out").click();bob.get_by_role("link",name="Sign in").wait_for()
        check("logout_session_cookie_removed",any(x["name"]=="__Host-stage" for x in cb.cookies(base)),False)
        ca.close();cb.close();browser.close()
    return list(ROWS)
if __name__=="__main__":
    from approval_ui import App
