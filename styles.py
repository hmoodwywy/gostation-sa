"""التصميم: ألوان شعار Go Station (كحلي + برتقالي) بوضعين فاتح وداكن، واتجاه RTL/LTR."""

TOKENS = {
    "light": """
    --bg:#F4F5FA; --card:#FFFFFF; --line:#E2E3EE; --ink:#1C1B3F; --muted:#60607F;
    --field:#F7F8FC; --orange:#E86304; --orange-d:#C45200; --orange-t:#FFF1E6; --orange-line:#FFD2AE;
    --ok:#14804A; --ok-t:#E7F6EE; --bad:#C62828; --bad-t:#FDE8E8; --blue-t:#EAEAF8; --blue:#3A3787;
    --hero-a:#252354; --hero-b:#3A3787; --hero-ink:#FFFFFF; --hero-mut:#C9C8EA; --hero-neg:#FFB4AB;
    --btn-bg:#252354; --btn-fg:#FFFFFF; --btn-hover-bg:#C45200; --btn-hover-fg:#FFFFFF;
    --danger-bg:#C62828; --danger-fg:#FFFFFF; --shadow:rgba(37,35,84,.22);
    """,
    "dark": """
    --bg:#0E1022; --card:#171A38; --line:#2B2F5E; --ink:#ECEEFF; --muted:#A5A9D4;
    --field:#10132B; --orange:#FF7A1F; --orange-d:#FF9442; --orange-t:#3A2416; --orange-line:#6B3B17;
    --ok:#4ADE95; --ok-t:#12332A; --bad:#FF7B72; --bad-t:#3B1B20; --blue-t:#232759; --blue:#B9BCFF;
    --hero-a:#2A2870; --hero-b:#3B38A0; --hero-ink:#FFFFFF; --hero-mut:#C9C8EA; --hero-neg:#FFB4AB;
    --btn-bg:#FF7A1F; --btn-fg:#0E1022; --btn-hover-bg:#FF9442; --btn-hover-fg:#0E1022;
    --danger-bg:#FF7B72; --danger-fg:#1A0B0D; --shadow:rgba(0,0,0,.5);
    """,
}

_CSS_TEMPLATE = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800&display=swap');
:root { __TOKENS__ }
html, body { color-scheme: __SCHEME__; }

.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
    background: var(--bg) !important; color: var(--ink);
    font-family: 'Cairo', 'Segoe UI', Tahoma, sans-serif;
}
[data-testid="stHeader"] { background: transparent !important; }
[data-testid="stToolbar"], [data-testid="stDecoration"], #MainMenu, footer, [data-testid="stStatusWidget"], [class*="viewerBadge"], div[class^="_container_"], div[class*="_profileContainer_"] { display: none !important; visibility: hidden !important; }
[data-testid="stAppViewContainer"] { direction: __DIR__; }
.block-container { max-width: 760px; padding-top: 1.2rem; padding-bottom: 4rem; }
.stApp p, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp li, .stApp button, .stApp input, .stApp textarea { font-family: 'Cairo', 'Segoe UI', Tahoma, sans-serif; }
.stApp [data-testid="stMarkdownContainer"] p, .stApp label, .stApp [data-testid="stWidgetLabel"] p { color: var(--ink); }
.stApp label, [data-testid="stWidgetLabel"] p { font-weight: 700 !important; font-size: 1rem !important; }
.stApp [data-testid="stCaptionContainer"], .stApp small { color: var(--muted); }
::selection { background: var(--orange); color: #0E1022; }
:focus-visible { outline: 3px solid var(--orange) !important; outline-offset: 2px; }

/* ---------- الهيدر ---------- */
.app-header {
    display: flex; align-items: center; justify-content: space-between; gap: 14px; flex-wrap: wrap;
    background: var(--card); border: 1px solid var(--line); border-bottom: 4px solid var(--orange);
    border-radius: 20px; padding: 14px 22px; margin: 6px 0 16px;
    box-shadow: 0 6px 20px -10px var(--shadow);
}
.brand { display: flex; align-items: center; gap: 16px; }
.brand-logo { height: 84px; width: auto; display: block; }
.brand-fallback { font-weight: 800; font-size: 1.5rem; color: var(--ink); }
.brand-text h1 { margin: 0; padding: 0; font-size: 1.4rem; font-weight: 800; color: var(--ink); line-height: 1.3; }
.brand-text p { margin: 2px 0 0; color: var(--muted); font-size: .93rem; font-weight: 600; }
.price-badge {
    background: var(--orange-t); color: var(--orange); border: 1px solid var(--orange-line);
    padding: 8px 18px; border-radius: 999px; font-size: .95rem; font-weight: 700; white-space: nowrap;
}
[data-theme-dark] .price-badge { color: var(--orange); }

/* ---------- شريط الأدوات (لغة / ثيم) ---------- */
[class*="st-key-toolbar"] [data-testid="stHorizontalBlock"] { flex-direction: row !important; flex-wrap: nowrap !important; gap: .5rem; }
[class*="st-key-toolbar"] [data-testid="stColumn"] { min-width: 0 !important; width: auto !important; flex: 0 0 auto !important; }
[class*="st-key-toolbar"] [data-testid="stColumn"]:first-child { flex: 1 1 auto !important; }
.stApp div[class*="st-key-tb_"] button {
    background: var(--card) !important; color: var(--ink) !important; border: 1px solid var(--line) !important;
    border-radius: 999px !important; padding: .25rem 1rem !important; min-height: 2.4rem !important;
    box-shadow: none !important; font-weight: 700 !important; width: auto !important; font-size: .92rem !important;
}
.stApp div[class*="st-key-tb_"] button:hover { border-color: var(--orange) !important; background: var(--card) !important; color: var(--orange) !important; }
.stApp div[class*="st-key-tb_"] button * { color: inherit !important; }

/* ---------- ملخص ---------- */
.kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 12px; margin-bottom: 16px; }
.kpi { background: var(--card); border: 1px solid var(--line); border-radius: 16px; padding: 12px 16px; }
.kpi-label { color: var(--muted); font-size: .82rem; font-weight: 600; }
.kpi-value { color: var(--ink); font-size: 1.5rem; font-weight: 800; line-height: 1.25; font-variant-numeric: tabular-nums; direction: ltr; text-align: __ALIGN__; }
.kpi-unit { color: var(--muted); font-size: .8rem; font-weight: 600; margin: 0 4px; }

/* ---------- البطاقات ---------- */
[data-testid="stVerticalBlockBorderWrapper"] {
    background: var(--card) !important; border: 1px solid var(--line) !important;
    border-radius: 20px !important; padding: 10px 14px; box-shadow: 0 6px 20px -12px var(--shadow);
}
[data-testid="stForm"] { border: none !important; padding: 0 !important; background: transparent !important; }
.section-title { display: flex; align-items: center; gap: 10px; color: var(--ink); font-size: 1.15rem; font-weight: 800; margin: 4px 0 12px; }
.section-icon { display: inline-flex; width: 36px; height: 36px; border-radius: 12px; background: var(--orange-t); align-items: center; justify-content: center; color: var(--orange); }
.section-icon svg { width: 20px; height: 20px; }

/* ---------- بطاقة الرصيد ---------- */
.balance-card {
    background: linear-gradient(135deg, var(--hero-a) 0%, var(--hero-b) 100%); color: var(--hero-ink);
    border-radius: 22px; padding: 24px 26px; margin: 4px 0 16px; text-align: center;
    border-bottom: 5px solid var(--orange); box-shadow: 0 16px 30px -16px var(--shadow);
}
.balance-title { color: var(--hero-mut); font-size: 1rem; font-weight: 600; }
.balance-liters { font-size: 3.1rem; font-weight: 800; line-height: 1.1; font-variant-numeric: tabular-nums; direction: ltr; }
.balance-liters.neg { color: var(--hero-neg); }
.balance-unit { color: #FFB27A; font-size: 1.05rem; font-weight: 700; margin: 0 0 8px; }
.balance-value { font-size: 1.05rem; font-weight: 700; }
.balance-by { color: var(--hero-mut); font-size: .85rem; margin-top: 4px; }
.chip { display: inline-block; margin-top: 10px; padding: 3px 14px; border-radius: 999px; font-size: .84rem; font-weight: 700; }
.chip-ok { background: var(--ok-t); color: var(--ok); }
.chip-low { background: var(--orange-t); color: var(--orange); }
.chip-bad { background: var(--bad-t); color: var(--bad); }
.empty-card { text-align: center; color: var(--muted); padding: 18px 8px; }

.hint { color: var(--muted); font-size: .95rem; margin: 2px 0 10px; min-height: 1.4em; }
.hint.warn { color: var(--bad); font-weight: 700; }
.hint b { color: var(--ink); }

/* ---------- القوائم ---------- */
.row { display: flex; justify-content: space-between; align-items: center; gap: 10px; padding: 10px 0; border-bottom: 1px solid var(--line); font-size: .95rem; }
.row:last-child { border-bottom: 0; }
.row small { color: var(--muted); display: block; font-size: .8rem; }
.row .end { text-align: __REV__; white-space: nowrap; }
.row b.num { direction: ltr; font-variant-numeric: tabular-nums; }
.tag { font-size: .76rem; padding: 2px 10px; border-radius: 10px; font-weight: 700; display: inline-block; }
.t-fill { background: var(--bad-t); color: var(--bad); }
.t-add { background: var(--ok-t); color: var(--ok); }
.t-open { background: var(--blue-t); color: var(--blue); }
.t-run { background: var(--orange-t); color: var(--orange); }
.pos { color: var(--ok); } .negc { color: var(--bad); }
.clip { display: inline-block; vertical-align: -2px; margin: 0 2px; }
.flash { border-radius: 14px; padding: 11px 16px; margin: 0 0 14px; font-weight: 700; border: 1px solid; }
.flash.ok { background: var(--ok-t); color: var(--ok); border-color: var(--ok); }
.flash.err { background: var(--bad-t); color: var(--bad); border-color: var(--bad); }
.foot-note { color: var(--muted); font-size: .78rem; text-align: center; margin-top: 18px; }

/* ---------- الأزرار ---------- */
div.stButton > button, div[data-testid="stFormSubmitButton"] > button, div.stDownloadButton > button {
    width: 100%; background: var(--btn-bg); color: var(--btn-fg) !important; border: none; border-radius: 14px;
    padding: .8rem 1rem; font-size: 1.05rem; font-weight: 700; font-family: 'Cairo', sans-serif;
    box-shadow: 0 8px 18px -8px var(--shadow); transition: background .2s ease;
}
div.stButton > button *, div[data-testid="stFormSubmitButton"] > button *, div.stDownloadButton > button * { color: inherit !important; }
div.stButton > button:hover, div[data-testid="stFormSubmitButton"] > button:hover, div.stDownloadButton > button:hover {
    background: var(--btn-hover-bg); color: var(--btn-hover-fg) !important;
}
div.stButton > button:disabled { opacity: .5; }
.stApp div[class*="st-key-danger"] button, .stApp div[class*="st-key-danger"] button:hover { background: var(--danger-bg) !important; color: var(--danger-fg) !important; }
.stApp div[class*="st-key-ghost"] button {
    background: var(--field) !important; color: var(--ink) !important; border: 1px solid var(--line) !important; box-shadow: none !important;
}
.stApp div[class*="st-key-ghost"] button:hover, div.stDownloadButton > button:hover { border-color: var(--orange) !important; color: var(--orange) !important; }

/* عرض كامل لكل الأزرار */
.stApp [data-testid="stElementContainer"]:has(> div.stButton), .stApp [data-testid="stElementContainer"]:has(> div.stDownloadButton), .stApp div.stButton, .stApp div.stDownloadButton { width: 100% !important; }
[class*="st-key-tb_"] , [class*="st-key-tb_"] div.stButton { width: auto !important; }

.stApp [data-testid="stFormSubmitButton"], .stApp [data-testid="stFormSubmitButton"] > button, .stApp [data-testid="stElementContainer"]:has(> [data-testid="stFormSubmitButton"]) { width: 100% !important; }

.stApp [data-testid="stElementContainer"]:has([data-testid="stFormSubmitButton"]), .stApp [data-testid="stElementContainer"]:has([data-testid="stFormSubmitButton"]) > div { width: 100% !important; }

[data-testid="stFormSubmitButton"], [data-testid="stFormSubmitButton"] > button, [data-testid="stElementContainer"]:has([data-testid="stFormSubmitButton"]), [data-testid="stElementContainer"]:has([data-testid="stFormSubmitButton"]) > div { width: 100% !important; }

/* المحطات */
[class*="st-key-stnrow"] [data-testid="stHorizontalBlock"] { flex-direction: row !important; flex-wrap: nowrap !important; gap: .6rem; }
[class*="st-key-stnrow"] [data-testid="stColumn"] { min-width: 0 !important; flex: 1 1 0 !important; width: auto !important; }
.stApp div[class*="st-key-stn_"] button { background: var(--field) !important; color: var(--ink) !important; border: 1.5px solid var(--line) !important; box-shadow: none !important; }
.stApp div[class*="st-key-stn_on_"] button { background: var(--btn-bg) !important; color: var(--btn-fg) !important; border-color: var(--btn-bg) !important; }

/* قائمة كل العملاء */
.stApp div[class*="st-key-cl_"] button {
    background: transparent !important; color: var(--ink) !important; box-shadow: none !important; border-radius: 0 !important;
    border-bottom: 1px solid var(--line) !important; justify-content: flex-start !important; text-align: start !important; padding: .7rem .1rem !important;
    font-weight: 600 !important; font-size: 1rem !important;
}
.stApp div[class*="st-key-cl_"] button:hover { background: var(--field) !important; color: var(--orange) !important; }
.stApp div[class*="st-key-clneg_"] button { color: var(--bad) !important; }

/* ---------- الحقول ---------- */
[data-testid="stNumberInputContainer"], [data-testid="stTextInputRootElement"], [data-testid="stSelectbox"] [data-baseweb="select"] > div, [data-testid="stSelectbox"] [data-baseweb="select"] > div > div {
    background: var(--field) !important; border-color: var(--line) !important; border-radius: 12px !important; color: var(--ink) !important;
}
[data-testid="stSelectbox"] > div > div { background: var(--field) !important; border-radius: 12px !important; }
[data-testid="stSelectbox"] [data-baseweb="select"] * { color: var(--ink) !important; }
.stApp [data-testid="stSelectbox"] input { color: var(--ink) !important; -webkit-text-fill-color: var(--ink) !important; }
[data-testid="stSelectboxVirtualDropdown"], [data-testid="stSelectboxVirtualDropdown"] ul, [data-testid="stSelectboxVirtualDropdown"] li, div[data-baseweb="popover"] > div > div, div[data-baseweb="popover"] ul {
    background: var(--card) !important; color: var(--ink) !important;
}
[data-testid="stSelectboxVirtualDropdown"] li *, div[data-baseweb="popover"] li * { color: var(--ink) !important; }
[data-testid="stSelectboxVirtualDropdown"] li:hover, [data-testid="stSelectboxVirtualDropdown"] li[aria-selected="true"], div[data-baseweb="popover"] li:hover { background: var(--field) !important; }
[role="listbox"], [role="listbox"] ul, [role="option"] { background: var(--card) !important; }
[role="option"], [role="option"] *, [role="listbox"] * { color: var(--ink) !important; -webkit-text-fill-color: var(--ink) !important; }
[role="option"]:hover, [role="option"][aria-selected="true"] { background: var(--field) !important; }
.stApp input, .stApp textarea, .stApp [data-testid="stTextInputField"], .stApp [data-testid="stNumberInputField"] {
    color: var(--ink) !important; -webkit-text-fill-color: var(--ink) !important; caret-color: var(--orange) !important; background: transparent !important;
}
.stApp input:-webkit-autofill { -webkit-box-shadow: 0 0 0 100px var(--field) inset !important; -webkit-text-fill-color: var(--ink) !important; }
.stApp input::placeholder, .stApp textarea::placeholder { color: var(--muted) !important; -webkit-text-fill-color: var(--muted) !important; opacity: 1 !important; }
.stApp button p { font-weight: 700 !important; font-family: 'Cairo', sans-serif !important; }
[data-baseweb="input"], [data-baseweb="base-input"], [data-baseweb="select"] > div, [data-baseweb="textarea"] {
    background: var(--field) !important; border-color: var(--line) !important; border-radius: 12px !important; color: var(--ink) !important;
}
[data-baseweb="input"] input, [data-baseweb="base-input"] input, textarea { color: var(--ink) !important; -webkit-text-fill-color: var(--ink) !important; background: transparent !important; }
[data-baseweb="input"] input::placeholder { color: var(--muted) !important; -webkit-text-fill-color: var(--muted) !important; opacity: .85; }
[data-baseweb="input"]:focus-within, [data-baseweb="select"] > div:focus-within { border-color: var(--orange) !important; box-shadow: 0 0 0 1px var(--orange) !important; }
[data-baseweb="select"] svg, [data-testid="stNumberInput"] button svg { fill: var(--muted) !important; color: var(--muted) !important; }
[data-testid="stNumberInput"] button { background: var(--field) !important; color: var(--ink) !important; border-color: var(--line) !important; }
[data-baseweb="popover"], [data-baseweb="menu"], ul[role="listbox"], div[data-baseweb="popover"] > div { background: var(--card) !important; color: var(--ink) !important; }
li[role="option"], [data-baseweb="menu"] li { background: var(--card) !important; color: var(--ink) !important; }
li[role="option"]:hover, li[role="option"][aria-selected="true"] { background: var(--field) !important; color: var(--orange) !important; }
[data-testid="stExpander"] { border: 1px solid var(--line) !important; border-radius: 14px !important; background: var(--field) !important; }
[data-testid="stExpander"] summary, [data-testid="stExpander"] summary p { color: var(--ink) !important; font-weight: 700; }
[data-testid="stExpander"] details, [data-testid="stExpander"] summary, [data-testid="stExpander"] summary:hover, [data-testid="stExpander"] summary:focus { background: var(--field) !important; border-radius: 14px; }
[data-testid="stExpanderDetails"] { background: transparent !important; }
[data-testid="stExpander"] summary svg { color: var(--muted) !important; }
[data-testid="stFileUploaderDropzone"] { background: var(--field) !important; border: 1.5px dashed var(--line) !important; border-radius: 14px !important; }
[data-testid="stFileUploaderDropzone"] * { color: var(--ink) !important; }
[data-testid="stFileUploaderDropzone"] button { background: var(--card) !important; border: 1px solid var(--line) !important; box-shadow: none !important; }
[data-testid="stFileUploader"] small { color: var(--muted) !important; }
div[role="dialog"], [data-testid="stDialog"] div[role="dialog"] { background: var(--card) !important; color: var(--ink) !important; border-radius: 20px !important; direction: __DIR__; }
div[role="dialog"] h2, div[role="dialog"] p, div[role="dialog"] span, div[role="dialog"] label { color: var(--ink) !important; }
div[role="dialog"] button[aria-label="Close"] { color: var(--ink) !important; background: transparent !important; box-shadow: none !important; width: auto !important; }
[data-testid="stAlert"] { border-radius: 14px; }
hr { border-color: var(--line) !important; }
::-webkit-scrollbar { width: 10px; } ::-webkit-scrollbar-thumb { background: var(--line); border-radius: 8px; }


/* ---------- بطاقات المحطات (الصفحة الرئيسية) ---------- */
.landing-title { color: var(--ink); font-size: 1.2rem; font-weight: 800; margin: 6px 0 12px; }
.landing-sub { color: var(--muted); font-size: .95rem; margin: -6px 0 14px; }
.stApp [class*="st-key-stgrid"] { display: grid !important; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: .8rem; }
.stApp [class*="st-key-stgrid"] > [data-testid="stElementContainer"]:last-child { grid-column: 1 / -1; }
.stApp div[class*="st-key-stl_"] button {
    min-height: 96px; border-radius: 20px !important; background: var(--card) !important; color: var(--ink) !important;
    border: 1.5px solid var(--line) !important; font-size: 1.35rem !important; font-weight: 800 !important;
    box-shadow: 0 8px 22px -14px var(--shadow) !important; gap: .5rem;
}
.stApp div[class*="st-key-stl_"] button * { font-size: inherit !important; font-weight: 800 !important; }
.stApp div[class*="st-key-stl_"] button:hover { border-color: var(--orange) !important; color: var(--orange) !important; background: var(--card) !important; transform: translateY(-2px); }
.stApp div[class*="st-key-adm_"] button { min-height: 60px; border-radius: 18px !important; font-size: 1.1rem !important; }
@media (min-width: 640px) {
    .stApp [class*="st-key-stgrid"] { grid-template-columns: repeat(6, minmax(0, 1fr)); }
    .stApp [class*="st-key-stgrid"] > [data-testid="stElementContainer"] { grid-column: span 2; }
    .stApp [class*="st-key-stgrid"] > [data-testid="stElementContainer"]:nth-child(n+4) { grid-column: span 3; }
}

/* ---------- صف التنقل (رجوع / خروج) ---------- */
[class*="st-key-navrow"] [data-testid="stHorizontalBlock"] { flex-direction: row !important; flex-wrap: nowrap !important; gap: .6rem; }
[class*="st-key-navrow"] [data-testid="stColumn"] { min-width: 0 !important; flex: 1 1 0 !important; width: auto !important; }
.stApp div[class*="st-key-nav_"] button { min-height: 2.6rem; padding: .35rem 1rem !important; font-size: .95rem !important; border-radius: 999px !important;
    background: var(--card) !important; color: var(--ink) !important; border: 1px solid var(--line) !important; box-shadow: none !important; }
.stApp div[class*="st-key-nav_"] button:hover { border-color: var(--orange) !important; color: var(--orange) !important; background: var(--card) !important; }

/* ---------- لوحة الآدمن ---------- */
.ov-wrap { overflow-x: auto; margin-top: 4px; }
.ov-table { width: 100%; border-collapse: collapse; font-size: .92rem; min-width: 520px; }
.ov-table th { color: var(--muted); font-weight: 700; font-size: .8rem; text-align: start; padding: 8px 10px; border-bottom: 2px solid var(--line); white-space: nowrap; }
.ov-table td { padding: 11px 10px; border-bottom: 1px solid var(--line); font-variant-numeric: tabular-nums; }
.ov-table td.n, .ov-table th.n { text-align: end; direction: ltr; }
.ov-table td.name { font-weight: 800; color: var(--ink); }
.ov-table tr.total td { border-bottom: 0; font-weight: 800; background: var(--field); }
.ov-table tr.warn td.name { color: var(--orange); }
.setup-note { background: var(--orange-t); color: var(--ink); border: 1px solid var(--orange-line); border-radius: 14px; padding: 12px 16px; margin: 0 0 14px; font-size: .95rem; }

@media (max-width: 560px) {
    .brand-logo { height: 66px; } .brand-text h1 { font-size: 1.15rem; }
    .balance-liters { font-size: 2.6rem; } .app-header { padding: 12px 16px; }
}
</style>
"""


def build_css(theme: str, lang: str) -> str:
    direction = "rtl" if lang == "ar" else "ltr"
    align = "right" if lang == "ar" else "left"
    scheme = "dark" if theme == "dark" else "light"
    rev = "left" if lang == "ar" else "right"
    tokens_str = TOKENS["dark"] if theme == "dark" else TOKENS["light"]

    return (
        _CSS_TEMPLATE.replace("__TOKENS__", tokens_str)
        .replace("__SCHEME__", scheme)
        .replace("__DIR__", direction)
        .replace("__ALIGN__", align)
        .replace("__REV__", rev)
    )