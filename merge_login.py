import os
import re

index_path = r'c:\ariex.AI\index.html'
login_path = r'c:\ariex.AI\login.html'
main_path = r'c:\ariex.AI\main.py'

with open(index_path, 'r', encoding='utf-8') as f:
    index_content = f.read()

with open(login_path, 'r', encoding='utf-8') as f:
    login_content = f.read()

with open(main_path, 'r', encoding='utf-8') as f:
    main_content = f.read()

# 1. Update main.py routing
import re
main_content = re.sub(
    r'@app\.get\("/"\)\ndef root\(request: Request\):\n\s+# Route Protection.*?\n\s+return FileResponse\("index\.html"\)',
    r'@app.get("/")\ndef root(request: Request):\n    return FileResponse("index.html")',
    main_content,
    flags=re.DOTALL
)
# Modify /login route to return index.html too so it redirects nicely if directly accessed
main_content = re.sub(
    r'@app\.get\("/login"\)\ndef login_page\(\):\n\s+return FileResponse\("login\.html"\)',
    r'@app.get("/login")\ndef login_page():\n    return FileResponse("index.html")',
    main_content,
    flags=re.DOTALL
)

with open(main_path, 'w', encoding='utf-8') as f:
    f.write(main_content)

# 2. Extract HTML block for the login view
# Search for <div class="login-card"> ... </div></div> right before <script> in login.html
login_html_match = re.search(r'(<div class="login-card">.*?)<script>', login_content, re.DOTALL)
login_html = login_html_match.group(1).strip()
# Wrap in <div id="loginPage">
login_html = f'<div id="loginPage">\n{login_html}\n</div>'

# 3. Extract JS block for login
login_js_match = re.search(r'<script>\n(.*?)<\/script>', login_content, re.DOTALL)
login_js = login_js_match.group(1).strip()

# 4. Extract CSS block for email form
login_css_match = re.search(r'/\* Email Auth Form Replacement \*/(.*?)</style>', login_content, re.DOTALL)
if login_css_match:
    login_css = "/* Email Auth Form Replacement */" + login_css_match.group(1).strip()
else:
    login_css = ""

# 5. Insert CSS into index.html
if "/* Email Auth Form Replacement */" not in index_content:
    index_content = index_content.replace('/* ─────────────────────────────────────\n     CHAT PAGE', f'{login_css}\n\n  /* ─────────────────────────────────────\n     CHAT PAGE')

# 6. Insert HTML into index.html
if '<div id="loginPage">' not in index_content:
    index_content = index_content.replace(
        '<div class="app-layout">',
        f'{login_html}\n\n<div class="app-layout" id="appLayout" style="display: none;">'
    )
elif '<div class="app-layout">' in index_content:
    index_content = index_content.replace('<div class="app-layout">', '<div class="app-layout" id="appLayout" style="display: none;">')

# 7. Update JS in index.html
# Replace init()
new_init = """async function init() {
    try {
        const res = await fetch('/api/auth/me');
        if (!res.ok) throw new Error('Unauth');
        const user = await res.json();
        
        document.getElementById('loadingScreen').style.display = 'none';
        showChat(user);
    } catch {
        document.getElementById('loadingScreen').style.display = 'none';
        document.getElementById('loginPage').classList.add('active');
        document.getElementById('appLayout').style.display = 'none';
    }
}"""
index_content = re.sub(r'async function init\(\) \{.*?\n  \}', new_init, index_content, flags=re.DOTALL)

# Replace showChat
new_showchat = """function showChat(user) {
    document.getElementById('loginPage').classList.remove('active');
    document.getElementById('appLayout').style.display = 'flex';

    if (user) {
      const name = user.user_metadata?.full_name || user.email?.split('@')[0] || 'User';
      const initials = name.split(' ').map(n => n[0]).join('').toUpperCase().slice(0, 2);
      document.getElementById('userAvatar').textContent = initials;
      document.getElementById('dropdownName').textContent = name;
      document.getElementById('dropdownEmail').textContent = user.email || '';
    } else {
      document.getElementById('userAvatar').textContent = '👤';
      document.getElementById('dropdownName').textContent = 'Demo User';
      document.getElementById('dropdownEmail').textContent = 'Not signed in';
    }
  }"""
index_content = re.sub(r'function showChat\(user\) \{.*?\n  \}', new_showchat, index_content, flags=re.DOTALL)

# Update signOut
new_signout = """async function signOut() {
    localStorage.removeItem('ariex_token');
    document.cookie = 'access_token=; Max-Age=0; path=/';
    window.location.reload();
  }"""
index_content = re.sub(r'async function signOut\(\) \{.*?\n  \}', new_signout, index_content, flags=re.DOTALL)


# Remove the unused "/* stripped */ (()=>{...});" 
index_content = re.sub(r'/\* stripped \*/ \(\(\)=>\{.*?\}\);\n', '', index_content, flags=re.DOTALL)
# Remove the unused "async function signInWithGoogle() { return; ...}"
index_content = re.sub(r'async function signInWithGoogle\(\) \{ return;.*?\}\n', '', index_content, flags=re.DOTALL)
# Remove the unused "async function sendMagicLink() { return; ...}"
index_content = re.sub(r'async function sendMagicLink\(\) \{ return;.*?\}\n', '', index_content, flags=re.DOTALL)

# Finally, append login_js functions somewhere safe - put them right after new_init
if "function showEmailForm" not in index_content:
    index_content = index_content.replace(new_init, f"{new_init}\n\n{login_js}")

# Wait, `handleAuth` needs to redirect to '/' instead of reloading or just reload. Wait, handleAuth says `window.location.href = '/'`. That is perfectly fine for SPA.

# Replace span inside login_html from AriexAI to AriexOS just to be consistent
index_content = index_content.replace('<h1>Ariex<span>AI</span></h1>', '<h1>Ariex<span>OS</span></h1>')


with open(index_path, 'w', encoding='utf-8') as f:
    f.write(index_content)
print("Merge complete!")
