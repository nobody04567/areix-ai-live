import re

with open("c:/ariex.AI/index.html", "r", encoding="utf-8") as f:
    html = f.read()

# 1. Remove hardcoded supabase script and initialization
html = re.sub(r'<script src="https://cdn\.jsdelivr\.net/npm/@supabase/supabase-js@2"></script>\n', '', html)
html = re.sub(r'const { createClient.*?\);\n', '', html, flags=re.DOTALL)

# 2. Add Sidebar CSS
css_injection = """
  /* ─────────────────────────────────────
     LAYOUT
  ───────────────────────────────────── */
  .app-layout { display: flex; height: 100vh; width: 100vw; overflow: hidden; }
  .sidebar {
    width: 240px; background: var(--surface); border-right: 1px solid var(--border);
    display: flex; flex-direction: column; padding: 24px 16px; flex-shrink: 0; z-index: 20;
  }
  .sidebar-logo { display: flex; align-items: center; gap: 12px; padding: 0 8px 32px; cursor: pointer; }
  .main-nav { display: flex; flex-direction: column; gap: 6px; }
  .nav-item {
    display: flex; align-items: center; gap: 12px; padding: 12px 14px;
    border-radius: 12px; font-weight: 600; font-size: 14px; color: var(--text2);
    cursor: pointer; transition: all 0.2s; border: none; background: transparent; text-align: left;
    font-family: 'Plus Jakarta Sans', sans-serif;
  }
  .nav-item:hover { background: var(--surface2); color: var(--text); }
  .nav-item.active { background: var(--accent-soft); color: var(--accent); }
  .main-content { flex: 1; display: flex; flex-direction: column; height: 100vh; position: relative; }
  
  .tab-pane { display: none; height: 100%; flex-direction: column; width: 100%; }
  .tab-pane.active { display: flex; }
  .pulse-frame { width: 100%; height: 100%; border: none; }
"""

html = html.replace("</style>", css_injection + "\n</style>")

# 3. Replace body content with new Layout
body_start_idx = html.find("<body>") + 6

# We keep the loader
loader_html = """
<div id="loadingScreen">
  <div class="loader"></div>
</div>
"""

layout_html = """
<div class="app-layout">
  <nav class="sidebar">
    <div class="sidebar-logo">
      <div class="logo-icon">
        <svg viewBox="0 0 24 24"><path d="M12 2l2.4 7.4H22l-6.2 4.5 2.4 7.4L12 17l-6.2 4.3 2.4-7.4L2 9.4h7.6z"/></svg>
      </div>
      <div class="logo-text">Ariex <span>OS</span></div>
    </div>
    
    <div class="main-nav">
      <button class="nav-item active" onclick="switchMainTab('cortex')">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path></svg>
        Cortex Chat
      </button>
      <button class="nav-item" onclick="switchMainTab('pulse')">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="18" height="18" rx="2" ry="2"></rect><line x1="3" y1="9" x2="21" y2="9"></line><line x1="9" y1="21" x2="9" y2="9"></line></svg>
        Site Pulse
      </button>
    </div>
  </nav>

  <main class="main-content">
"""

# Extract the existing header and chatWrapper and inputArea
header_match = re.search(r'<header>.*?</header>', html, flags=re.DOTALL)
wrapper_match = re.search(r'<div class="chat-wrapper".*?</div>\s*</div>', html, flags=re.DOTALL)
input_match = re.search(r'<div class="input-area">.*?</div>\s*</div>\s*</div>', html, flags=re.DOTALL) # the original html ended divs there

# We will just slice the chatPage inner HTML
chat_page_match = re.search(r'<div id="chatPage">(.*?)</div>\s*<script>', html, flags=re.DOTALL)
chat_html = ""
if chat_page_match:
    chat_html = chat_page_match.group(1)

# Now we remove loginPage and chatPage from body
html = html[:body_start_idx] + "\n" + loader_html + layout_html + """
    <div id="cortexTab" class="tab-pane active">
""" + chat_html + """
    </div>
    <div id="pulseTab" class="tab-pane">
      <iframe src="pulse.html" class="pulse-frame" id="pulseIframe"></iframe>
    </div>
  </main>
</div>
<script>
""" + html.split("<script>", 1)[1]

# 4. Modify JavaScript Auth and Tabs
js_replacements = {
    # Replace init logic
    "async function init() {": """
function switchMainTab(tabId) {
    document.querySelectorAll('.nav-item').forEach(el => el.classList.remove('active'));
    document.querySelectorAll('.tab-pane').forEach(el => el.classList.remove('active'));
    
    // Add active to clicked nav item
    event.currentTarget.classList.add('active');
    document.getElementById(tabId + 'Tab').classList.add('active');
}

async function init() {""",
    
    # Replace auth logic since supabase is not initialized here anymore
    "const { data: { session } } = await sbClient.auth.getSession();": "",
    "document.getElementById('loadingScreen').style.display = 'none';\n    if (session) {\n      showChat(session.user);\n    } else {\n      document.getElementById('loginPage').classList.add('active');\n    }": """
    try {
        const res = await fetch('/api/auth/me');
        if (!res.ok) throw new Error('Unauth');
        const user = await res.json();
        
        document.getElementById('loadingScreen').style.display = 'none';
        showChat(user);
    } catch {
        window.location.href = '/login';
    }
""",
    # Strip unnecessary sbClient references
    "sbClient.auth.onAuthStateChange((event, session) => {": "/* stripped */ (()=>{",
    
    "async function signInWithGoogle() {": "async function signInWithGoogle() { return; ",
    "async function sendMagicLink() {": "async function sendMagicLink() { return; ",
    "async function signOut() {": """async function signOut() {
        // We log out by clearing cookie/localStorage and redirecting.
        localStorage.removeItem('ariex_token');
        document.cookie = 'access_token=; Max-Age=0; path=/';
        window.location.href = '/login';
"""
}

# The header logo in the chat was removed, wait, the header itself has a logo that I removed by wrapping it. 
# actually wait, I kept `chat_html` which includes the `<header>`. 
# Let's remove the logo from the internal header since we have a sidebar logo now.
html = re.sub(r'<div class="logo".*?</div>\s*</div>', '', html, flags=re.DOTALL, count=1) 

for k, v in js_replacements.items():
    html = html.replace(k, v)

with open("c:/ariex.AI/index.html", "w", encoding="utf-8") as f:
    f.write(html)

print("index.html rewritten successfully")
