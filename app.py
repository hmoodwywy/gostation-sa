import base64
import html as _html
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components
from PIL import Image

import core
from i18n import STATIONS, STRINGS, fmt, fmt_dt, make_t, station_label
from styles import build_css

ASSETS = Path(__file__).parent / "assets"
LOW_LITERS = 1000  # أقل من هذا الرصيد يظهر "رصيد منخفض"

core.init_db()
_icon = ASSETS / "logo_icon.png"
st.set_page_config(
    page_title="Go Station - رصيد العملاء",
    page_icon=Image.open(_icon) if _icon.exists() else "⛽",
    layout="centered",
)

ss = st.session_state
qp = st.query_params
esc = _html.escape

# ------------------------------------------------------------------ الحالة الأولية
ss.setdefault("lang", qp.get("lang") if qp.get("lang") in ("ar", "en") else "ar")
ss.setdefault("theme", qp.get("theme") if qp.get("theme") in ("light", "dark") else "light")
ss.setdefault("emp", qp.get("emp", ""))
ss.setdefault("rcpt_n", 0)
ss.setdefault("auth", None)        # None | {"role": "station"|"admin", "station": ...}
ss.setdefault("token", None)
ss.setdefault("view_station", None)  # للآدمن: المحطة المفتوحة حاليًا


def T(key, **kw):
    return make_t(ss.lang)(key, **kw)


def html(block: str) -> None:
    st.markdown("\n".join(l.strip() for l in block.splitlines() if l.strip()), unsafe_allow_html=True)


def flash(kind, msg):
    ss.flash = (kind, msg)


def set_qp(**kw):
    for k, v in kw.items():
        if v:
            st.query_params[k] = v
        elif k in st.query_params:
            del st.query_params[k]


def who_text(station, user):
    parts = [p for p in (station_label(station or "", ss.lang), (user or "").strip()) if p]
    return " – ".join(parts)


# ------------------------------------------------------------------ الدخول والصلاحيات
def logout(clear_qp=True):
    core.delete_session(ss.token)
    ss.auth, ss.token, ss.view_station = None, None, None
    reset_inputs()
    if clear_qp:
        set_qp(s=None, v=None)


def login_as(target):
    ss.token = core.create_session(target)
    ss.auth = {"role": "admin", "station": None} if target == core.ADMIN else {"role": "station", "station": target}
    ss.view_station = None
    reset_inputs()
    set_qp(s=ss.token, v=None)


def reset_inputs():
    for k in ("sel_cid", "fill_l", "add_a", "cl_search", "new_name", "new_bal", "dlg", "alert"):
        ss.pop(k, None)


# استعادة الجلسة بعد تحديث الصفحة، وإنهاؤها إذا انتهت أو تغيّر الرمز
if ss.auth is None and qp.get("s"):
    _sess = core.get_session(qp.get("s"))
    if _sess:
        ss.auth, ss.token = _sess, qp.get("s")
        if _sess["role"] == "admin" and qp.get("v") in core.STATION_NAMES:
            ss.view_station = qp.get("v")
    else:
        set_qp(s=None, v=None)
elif ss.auth is not None and not core.get_session(ss.token):
    logout()
if ss.auth and ss.auth["role"] == "station" and ss.auth["station"] not in core.STATION_NAMES:
    logout()


def is_admin():
    return bool(ss.auth) and ss.auth["role"] == "admin"


def cur_station():
    if not ss.auth:
        return None
    return ss.auth["station"] if ss.auth["role"] == "station" else ss.view_station


def actor():
    return cur_station() or "", (ss.emp or "").strip()


def in_scope(cid):
    c = core.get_customer(cid) if cid else None
    return bool(c) and c["station"] == cur_station()


ICONS = {
    "fuel": '<line x1="3" x2="15" y1="22" y2="22"/><line x1="4" x2="14" y1="9" y2="9"/><path d="M14 22V4a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v18"/><path d="M14 13h2a2 2 0 0 1 2 2v2a2 2 0 0 0 2 2a2 2 0 0 0 2-2V9.83a2 2 0 0 0-.59-1.42L18 5"/>',
    "card": '<rect width="20" height="14" x="2" y="5" rx="2"/><line x1="2" x2="22" y1="10" y2="10"/>',
    "users": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
    "receipt": '<path d="M4 2v20l2-1 2 1 2-1 2 1 2-1 2 1 2-1 2 1V2l-2 1-2-1-2 1-2-1-2 1-2-1-2 1Z"/><path d="M16 8h-6a2 2 0 1 0 0 4h4a2 2 0 1 1 0 4H8"/><path d="M12 17.5v-11"/>',
    "clock": '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>',
    "pin": '<path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/>',
    "chart": '<line x1="18" x2="18" y1="20" y2="10"/><line x1="12" x2="12" y1="20" y2="4"/><line x1="6" x2="6" y1="20" y2="14"/>',
    "lock": '<rect width="18" height="11" x="3" y="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
    "cog": '<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1 7 17M17 7l2.1-2.1"/>',
}


def svg(name, size=20, cls=""):
    return f'<svg class="{cls}" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICONS[name]}</svg>'


CLIP = '<svg class="clip" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m21.44 11.05-9.19 9.19a6 6 0 0 1-8.49-8.49l8.57-8.57A4 4 0 1 1 18 8.84l-8.59 8.57a2 2 0 0 1-2.83-2.83l8.49-8.48"/></svg>'


def section(icon, title):
    html(f'<div class="section-title"><span class="section-icon">{svg(icon)}</span>{esc(title)}</div>')


# ------------------------------------------------------------------ دوال الأزرار (تعمل قبل رسم الصفحة)
def cb_lang():
    ss.lang = "en" if ss.lang == "ar" else "ar"
    set_qp(lang=ss.lang)


def cb_theme():
    ss.theme = "dark" if ss.theme == "light" else "light"
    set_qp(theme=ss.theme)


def cb_emp():
    set_qp(emp=(ss.emp or "").strip())


def cb_exit():
    logout()


def cb_open_station(name):
    if not is_admin():
        return
    reset_inputs()
    ss.view_station = name
    set_qp(v=name)


def cb_back_admin():
    reset_inputs()
    ss.view_station = None
    set_qp(v=None)


def cb_dlg(kind, arg=None):
    ss.dlg = (kind, arg)


def cb_setup():
    mapping = {core.ADMIN: ss.get("setup_admin", "")}
    for i, (name, _en) in enumerate(STATIONS):
        mapping[name] = ss.get(f"setup_{i}", "")
    if not all((v or "").strip() for v in mapping.values()):
        return flash("err", T("m_pin_format"))
    try:
        core.set_pins(mapping)
    except core.PinError as e:
        return flash("err", T("m_pin_format") if e.args[0] == "format" else T("m_pin_dup"))
    for k in [k for k in ss.keys() if k.startswith("setup_")]:
        ss[k] = ""
    login_as(core.ADMIN)


def cb_add_client():
    st_name = cur_station()
    if not st_name:
        return flash("err", T("m_denied"))
    try:
        cid = core.add_customer(ss.get("new_name", ""), ss.get("new_bal") or 0, st_name, (ss.emp or "").strip())
    except core.DuplicateName:
        return flash("err", T("m_dup"))
    except ValueError as e:
        return flash("err", T("m_enter_name") if str(e) == "name" else T("m_bad_opening"))
    ss.sel_cid = cid
    ss.new_name = ""
    ss.new_bal = None
    flash("ok", T("m_client_added"))


def cb_fill():
    cid, v = ss.get("sel_cid"), ss.get("fill_l")
    if not in_scope(cid):
        return flash("err", T("m_denied"))
    if not v or v <= 0:
        return flash("err", T("m_enter_liters"))
    res = core.add_fill(cid, v, *actor())
    ss.fill_l = None
    flash("ok", T("m_fill_ok"))
    if res["finished"]:
        ss.alert = {"name": core.get_customer(cid)["name"], "finished": res["finished"], "balance": res["balance"]}


def cb_add():
    cid, a = ss.get("sel_cid"), ss.get("add_a")
    if not in_scope(cid):
        return flash("err", T("m_denied"))
    if not a or a <= 0:
        return flash("err", T("m_enter_amount"))
    receipt = None
    f = ss.get(f"rcpt_{ss.rcpt_n}")
    if f is not None:
        try:
            receipt = core.save_receipt(f.getvalue(), f.name)
        except core.BadReceipt:
            return flash("err", T("m_bad_receipt"))
    core.add_invoice(cid, a, core.get_price(cur_station()), *actor(), receipt=receipt)
    ss.add_a = None
    ss.rcpt_n += 1
    flash("ok", T("m_add_ok"))


def cb_pick_client(cid, name):
    if not in_scope(cid):
        return
    ss.sel_cid = cid
    ss.scroll_top = True
    flash("ok", T("m_selected", name=name))


def cb_rename():
    cid = ss.get("sel_cid")
    if not in_scope(cid):
        return flash("err", T("m_denied"))
    try:
        core.rename_customer(cid, ss.get(f"rename_{cid}", ""))
    except core.DuplicateName:
        return flash("err", T("m_dup"))
    except ValueError:
        return flash("err", T("m_enter_name"))
    flash("ok", T("m_renamed"))


def cb_prices():
    if not is_admin():
        return flash("err", T("m_denied"))
    try:
        for i, (name, _en) in enumerate(STATIONS):
            core.set_price(ss.get(f"price_{i}") or 0, name)
    except ValueError:
        return flash("err", T("m_enter_amount"))
    flash("ok", T("m_prices_ok"))


def cb_pins():
    if not is_admin():
        return flash("err", T("m_denied"))
    mapping = {core.ADMIN: ss.get("pin_adm", "")}
    for i, (name, _en) in enumerate(STATIONS):
        mapping[name] = ss.get(f"pin_{i}", "")
    try:
        core.set_pins(mapping)
    except core.PinError as e:
        return flash("err", T("m_pin_format") if e.args[0] == "format" else T("m_pin_dup"))
    for k in [k for k in ss.keys() if k.startswith("pin_") and k != "pin_in"]:
        ss[k] = ""
    # إذا غيّر الآدمن رمزه هو، تنتهي جلسته ويدخل من جديد
    if (mapping[core.ADMIN] or "").strip():
        logout()
        return
    flash("ok", T("m_pins_ok"))


def cb_move_unassigned():
    if not is_admin():
        return flash("err", T("m_denied"))
    n = core.assign_unassigned(ss.get("move_to"))
    flash("ok", T("m_moved", n=n))


# ------------------------------------------------------------------ نوافذ
def open_dialog(title, body):
    st.dialog(title)(body)()


def dialog_login(target):
    label = T("admin_label") if target == core.ADMIN else station_label(target, ss.lang)

    def body():
        if not core.pins_status().get(target):
            st.info(T("pin_not_set"))
            return
        with st.form("pin_form", clear_on_submit=True, border=False):
            pin = st.text_input(T("pin_label"), type="password", max_chars=8, key="pin_in", placeholder="••••")
            go = st.form_submit_button(T("enter"))
        if go:
            ok, wait = core.verify_pin(target, pin)
            if ok:
                login_as(target)
                st.rerun()
            elif wait:
                st.error(T("pin_locked", s=wait))
            else:
                st.error(T("pin_wrong"))

    open_dialog(label, body)


def dialog_delete_client(cid):
    cust = core.get_customer(cid)
    if not cust or cust["station"] != cur_station():
        return
    txs = core.transactions(cid)

    def body():
        st.markdown(T("d_del_client_msg", name=cust["name"], n=len(txs), bal=fmt(core.balance_of(txs))))
        if st.button(T("yes_delete"), key="danger_yes_client"):
            if in_scope(cid):
                core.delete_customer(cid)
                flash("ok", T("m_client_deleted"))
            st.rerun()
        if st.button(T("cancel"), key="ghost_no_client"):
            st.rerun()

    open_dialog(T("d_del_client"), body)


def dialog_delete_invoice(tx_id):
    owner = core.tx_customer(tx_id)
    if not owner or owner["station"] != cur_station():
        return
    txs = core.transactions(owner["id"])
    tx = next((t for t in txs if t["id"] == tx_id), None)
    if not tx:
        return
    new_bal = core.r2(core.balance_of(txs) - tx["liters"])

    def body():
        st.markdown(T("d_del_inv_msg", inv=T("invoice_n", n=tx["inv_no"]), l=fmt(tx["liters"]), new=fmt(new_bal)))
        if st.button(T("yes_delete"), key="danger_yes_inv"):
            o = core.tx_customer(tx_id)
            if o and o["station"] == cur_station():
                core.delete_transaction(tx_id)
                flash("ok", T("m_inv_deleted"))
            st.rerun()
        if st.button(T("cancel"), key="ghost_no_inv"):
            st.rerun()

    open_dialog(T("d_del_inv"), body)


def dialog_undo(cid):
    if not in_scope(cid):
        return
    txs = core.transactions(cid, newest_first=True)
    if not txs:
        return
    last = txs[0]
    delta = last["liters"] if last["type"] == "fill" else -last["liters"]
    new_bal = core.r2(core.balance_of(txs) + delta)
    what = f"{T('t_' + last['type'])} {fmt(last['liters'])} {T('liter')}"

    def body():
        st.markdown(T("d_undo_msg", what=what, new=fmt(new_bal)))
        if st.button(T("confirm_undo"), key="danger_yes_undo"):
            if in_scope(cid):
                core.undo_last(cid)
                flash("ok", T("m_undo_ok"))
            st.rerun()
        if st.button(T("cancel"), key="ghost_no_undo"):
            st.rerun()

    open_dialog(T("d_undo"), body)


def dialog_alert(info):
    fin = info["finished"]

    def body():
        lines = [esc(info["name"])]
        for v in fin:
            amt = f" ({T('amount_lbl', a=fmt(v['amount']))})" if v.get("amount") else ""
            lines.append(T("al_line", n=v["inv_no"], amt=amt))
        lines.append(T("al_all") if info["balance"] <= 0 else T("al_rest", n=fmt(info["balance"])))
        st.markdown("  \n".join(lines))
        if st.button(T("ok"), key="alert_ok"):
            st.rerun()

    open_dialog(T("al_many", n=len(fin)) if len(fin) > 1 else T("al_one"), body)


# ------------------------------------------------------------------ مكونات مشتركة
def render_top(title, sub, badge=""):
    st.markdown(build_css(ss.theme, ss.lang), unsafe_allow_html=True)
    with st.container(key="toolbar"):
        spacer, c_lang, c_theme = st.columns([1, 0.4, 0.4])
        c_lang.button(T("lang_btn"), key="tb_lang", on_click=cb_lang)
        c_theme.button(T("to_light") if ss.theme == "dark" else T("to_dark"), key="tb_theme", on_click=cb_theme)

    logo_file = ASSETS / ("logo_dark.png" if ss.theme == "dark" else "logo_light.png")
    logo_html = (
        f'<img class="brand-logo" src="data:image/png;base64,{base64.b64encode(logo_file.read_bytes()).decode()}" alt="Go Station">'
        if logo_file.exists()
        else '<div class="brand-fallback">Go Station</div>'
    )
    html(
        f"""
<div class="app-header">
<div class="brand">{logo_html}
<div class="brand-text"><h1>{esc(title)}</h1><p>{esc(sub)}</p></div></div>
{badge}
</div>
"""
    )
    if "flash" in ss:
        kind, msg = ss.pop("flash")
        html(f'<div class="flash {"ok" if kind == "ok" else "err"}" role="status">{esc(msg)}</div>')


def render_nav(show_back):
    with st.container(key="navrow"):
        cols = st.columns(2 if show_back else 1)
        i = 0
        if show_back:
            cols[0].button(T("back_admin"), key="nav_back", icon=":material/arrow_back:", on_click=cb_back_admin)
            i = 1
        cols[i].button(T("exit"), key="nav_exit", icon=":material/logout:", on_click=cb_exit)


def station_grid(key, prefix, callback, icon):
    with st.container(key=key):
        for i, (name, _en) in enumerate(STATIONS):
            st.button(station_label(name, ss.lang), key=f"{prefix}{i}", icon=icon, on_click=callback, args=(name,))


# ------------------------------------------------------------------ الصفحات
def page_setup():
    render_top(T("app_title"), T("setup_title"))
    html(f'<div class="setup-note">{T("setup_hint")}</div>')
    with st.container(border=True):
        section("lock", T("pins_title"))
        with st.form("setup_form", border=False):
            st.text_input(T("pin_for", name=T("admin_label")), key="setup_admin", max_chars=8)
            for i, (name, _en) in enumerate(STATIONS):
                st.text_input(T("pin_for", name=station_label(name, ss.lang)), key=f"setup_{i}", max_chars=8)
            st.form_submit_button(T("setup_btn"), on_click=cb_setup)


def page_landing():
    render_top(T("app_title"), T("app_sub"))
    html(f'<div class="landing-title">{T("choose_station")}</div><div class="landing-sub">{T("choose_sub")}</div>')
    station_grid("stgrid", "stl_", lambda n: cb_dlg("login", n), ":material/lock:")
    html('<div style="height:14px"></div>')
    st.button(T("admin_label"), key="adm_open", icon=":material/admin_panel_settings:", on_click=cb_dlg, args=("login", core.ADMIN))


def page_admin():
    render_top(T("admin_label"), T("app_title"))
    render_nav(show_back=False)

    # نظرة عامة
    rows = core.overview()
    t_clients = t_liters = t_value = t_today = t_ops = 0.0
    body = []
    for r in rows:
        price = core.get_price(r["station"])
        value = r["liters"] * price
        t_clients += r["clients"]; t_liters += r["liters"]; t_value += value; t_today += r["today_liters"]; t_ops += r["ops_today"]
        body.append(
            f'<tr><td class="name">{esc(station_label(r["station"], ss.lang))}</td><td class="n">{r["clients"]}</td>'
            f'<td class="n">{fmt(r["liters"])}</td><td class="n">{fmt(value)}</td><td class="n">{fmt(r["today_liters"])}</td><td class="n">{r["ops_today"]}</td></tr>'
        )
    un = core.unassigned_count()
    if un:
        body.append(f'<tr class="warn"><td class="name">{T("ov_unassigned")}</td><td class="n">{un}</td><td class="n">–</td><td class="n">–</td><td class="n">–</td><td class="n">–</td></tr>')
    body.append(
        f'<tr class="total"><td class="name">{T("ov_total")}</td><td class="n">{int(t_clients + un)}</td><td class="n">{fmt(t_liters)}</td>'
        f'<td class="n">{fmt(t_value)}</td><td class="n">{fmt(t_today)}</td><td class="n">{int(t_ops)}</td></tr>'
    )
    with st.container(border=True):
        section("chart", T("ov_title"))
        html(
            f'<div class="ov-wrap"><table class="ov-table"><thead><tr><th>{T("ov_station")}</th><th class="n">{T("ov_clients")}</th>'
            f'<th class="n">{T("ov_liters")}</th><th class="n">{T("ov_value")}</th><th class="n">{T("ov_today")}</th><th class="n">{T("ov_ops")}</th></tr></thead>'
            f'<tbody>{"".join(body)}</tbody></table></div>'
        )

    # فتح محطة
    with st.container(border=True):
        section("pin", T("open_station"))
        html(f'<div class="landing-sub">{T("open_station_sub")}</div>')
        station_grid("stgrid_adm", "stl_open_", cb_open_station, ":material/arrow_forward:")

    # الإعدادات
    with st.container(border=True):
        section("cog", T("adm_settings"))

        with st.expander(T("prices_title")):
            with st.form("prices_form", border=False):
                for i, (name, _en) in enumerate(STATIONS):
                    st.number_input(station_label(name, ss.lang), key=f"price_{i}", value=float(core.get_price(name)), min_value=0.01, step=0.01, format="%.2f")
                st.form_submit_button(T("prices_btn"), on_click=cb_prices)

        with st.expander(T("pins_title")):
            st.caption(T("pins_hint"))
            status = core.pins_status()
            with st.form("pins_form", border=False):
                st.text_input(f"{T('pin_for', name=T('admin_label'))} ({T('pin_set') if status.get(core.ADMIN) else T('pin_unset')})", key="pin_adm", type="password", max_chars=8)
                for i, (name, _en) in enumerate(STATIONS):
                    st.text_input(f"{T('pin_for', name=station_label(name, ss.lang))} ({T('pin_set') if status.get(name) else T('pin_unset')})", key=f"pin_{i}", type="password", max_chars=8)
                st.form_submit_button(T("pins_btn"), on_click=cb_pins)

        with st.expander(T("export_title")):
            scope = st.selectbox(T("export_scope"), [None] + core.STATION_NAMES, key="export_scope",
                                 format_func=lambda v: T("all_stations") if v is None else station_label(v, ss.lang))
            st.download_button(T("export_csv"), core.export_csv(scope), file_name="go-station-operations.csv", mime="text/csv", key="dl_csv")
            st.download_button(T("backup"), core.backup_bytes(), file_name="gostation-backup.db", mime="application/octet-stream", key="dl_db")

        if un:
            with st.expander(T("unassigned_title"), expanded=True):
                st.caption(T("unassigned_hint", n=un))
                st.selectbox(T("ov_station"), core.STATION_NAMES, key="move_to", format_func=lambda v: station_label(v, ss.lang))
                st.button(T("move_btn"), key="ghost_move", on_click=cb_move_unassigned)

    html(f'<div class="foot-note">{T("storage_note")}</div>')


def page_station(station):
    price = core.get_price(station)
    badge = f'<div class="price-badge">{T("price_badge", p=fmt(price))}</div>'
    render_top(station_label(station, ss.lang), T("app_title"), badge)
    render_nav(show_back=is_admin())

    customers = core.list_customers(station)
    ids = [c["id"] for c in customers]
    by_id = {c["id"]: c for c in customers}

    # اسم الموظف (اختياري)
    with st.container(border=True):
        st.text_input(T("employee"), key="emp", placeholder=T("employee_ph"), on_change=cb_emp)

    # العميل
    if ss.get("sel_cid") not in ids:
        ss.sel_cid = ids[0] if ids else None

    with st.container(border=True):
        section("users", T("client"))
        if ids:
            st.selectbox(T("client"), ids, key="sel_cid", format_func=lambda i: by_id[i]["name"], label_visibility="collapsed")
        else:
            html(f'<div class="empty-card">{T("empty_hint")}</div>')

        with st.expander(T("new_client"), expanded=not ids):
            with st.form("new_client_form", border=False):
                st.text_input(T("client_name"), key="new_name")
                st.number_input(T("opening_balance"), key="new_bal", value=None, min_value=0.0, step=100.0, format="%.2f")
                st.form_submit_button(T("save_client"), on_click=cb_add_client)

        if ids:
            cid = ss.sel_cid
            cur = by_id[cid]
            with st.expander(T("manage_client")):
                st.text_input(T("client_name"), value=cur["name"], key=f"rename_{cid}")
                st.button(T("rename_btn"), key=f"ghost_rename_{cid}", on_click=cb_rename)
                st.button(T("delete_client"), key=f"danger_client_{cid}", on_click=cb_dlg, args=("client", cid))

    if ids:
        cid = ss.sel_cid
        cur = by_id[cid]
        txs = core.transactions(cid)
        bal = core.balance_of(txs)
        invs = core.allocate(txs)

        # بطاقة الرصيد
        if bal < 0:
            chip = f'<span class="chip chip-bad">{T("st_neg")}</span>'
        elif bal == 0:
            chip = f'<span class="chip chip-bad">{T("st_zero")}</span>'
        elif bal < LOW_LITERS:
            chip = f'<span class="chip chip-low">{T("st_low")}</span>'
        else:
            chip = f'<span class="chip chip-ok">{T("st_ok")}</span>'
        who = ""
        if who_text(cur["station"], cur["created_by"]):
            who = f'<div class="balance-by">{T("added_by", who=esc(who_text(cur["station"], cur["created_by"])))}</div>'
        html(
            f"""
<div class="balance-card">
<div class="balance-title">{T('remaining')} · {esc(cur['name'])}</div>
<div class="balance-liters{' neg' if bal < 0 else ''}">{fmt(bal)}</div>
<div class="balance-unit">{T('liter')}</div>
<div class="balance-value">{T('balance_value', v=fmt(bal * price))}</div>
{who}{chip}
</div>
"""
        )

        # تعبئة الآن
        with st.container(border=True):
            section("fuel", T("fill_title"))
            st.number_input(T("fill_q"), key="fill_l", value=None, min_value=0.0, step=50.0, placeholder=T("fill_ph"), format="%.2f")
            v = ss.get("fill_l")
            if v and v > 0:
                after = core.r2(bal - v)
                if after < 0:
                    html(f'<div class="hint warn">{T("fill_over", n=fmt(-after))}</div>')
                else:
                    html(f'<div class="hint">{T("fill_after", n=f"<b>{fmt(after)}</b>")}</div>')
            st.button(T("fill_btn"), key="btn_fill", on_click=cb_fill)

        # فاتورة جديدة
        with st.container(border=True):
            section("card", T("add_title"))
            st.number_input(T("add_amount"), key="add_a", value=None, min_value=0.0, step=1000.0, placeholder=T("add_ph"), format="%.2f")
            a = ss.get("add_a")
            if a and a > 0:
                html(f'<div class="hint">{T("add_eq", n=f"<b>{fmt(core.r2(a / price))}</b>")}</div>')
            st.file_uploader(T("attach"), type=["jpg", "jpeg", "png", "webp", "pdf"], key=f"rcpt_{ss.rcpt_n}")
            st.button(T("add_btn"), key="btn_add", on_click=cb_add)

        # الفواتير
        with st.container(border=True):
            section("receipt", T("invoices"))
            shown = list(reversed(invs))[:10]
            if not shown:
                html(f'<div class="hint">{T("no_invoices")}</div>')
            else:
                rows = []
                for v in shown:
                    state = ("t-fill", T("inv_done")) if v["done"] else (("t-run", T("inv_run")) if v["used"] > 0 else ("t-add", T("inv_new")))
                    opening = f' ({T("opening")})' if v["type"] == "open" else ""
                    amt = f'{T("amount_lbl", a=fmt(v["amount"]))} · ' if v["amount"] else ""
                    by_txt = f" · {esc(who_text(v['station'], v['user']))}" if who_text(v["station"], v["user"]) else ""
                    rows.append(
                        f'<div class="row"><div><b>{T("invoice_n", n=v["inv_no"])}</b>{opening}<small>{amt}{fmt(v["liters"])} {T("liter")}{by_txt}</small></div>'
                        f'<div class="end"><span class="tag {state[0]}">{state[1]}</span><small dir="ltr">{T("left", n=fmt(v["left"]))}</small></div></div>'
                    )
                html("".join(rows))
                with st.expander(T("delete_invoice")):
                    inv_ids = [v["id"] for v in reversed(invs)]
                    inv_by = {v["id"]: v for v in invs}
                    pick = st.selectbox(
                        T("pick_invoice"), inv_ids, key=f"delinv_{cid}_{len(inv_ids)}",
                        format_func=lambda i: f"{T('invoice_n', n=inv_by[i]['inv_no'])} · {fmt(inv_by[i]['liters'])} {T('liter')}"
                        + (f" · {fmt(inv_by[i]['amount'])} {T('sar')}" if inv_by[i]["amount"] else ""),
                    )
                    st.button(T("delete_invoice_btn"), key=f"danger_inv_{cid}", on_click=cb_dlg, args=("inv", pick))

        # آخر العمليات
        with st.container(border=True):
            section("clock", T("ops"))
            recent = list(reversed(txs))[:8]
            if not recent:
                html(f'<div class="hint">{T("no_ops")}</div>')
            else:
                kinds = {"fill": ("t_fill", "t-fill", "−", "negc"), "add": ("t_add", "t-add", "+", "pos"), "open": ("t_open", "t-open", "+", "pos")}
                rows = []
                for t in recent:
                    k = kinds[t["type"]]
                    by_txt = f" · {esc(who_text(t['station'], t['user']))}" if who_text(t["station"], t["user"]) else ""
                    amt = f' · {T("amount_lbl", a=fmt(t["amount"]))}' if t["amount"] else ""
                    rec = f" · {CLIP}{T('receipt')}" if t["receipt"] else ""
                    rows.append(
                        f'<div class="row"><div><span class="tag {k[1]}">{T(k[0])}</span><small>{fmt_dt(t["ts"], ss.lang)}{by_txt}{amt}{rec}</small></div>'
                        f'<b class="num {k[3]}">{k[2]}{fmt(t["liters"])} {T("liter")}</b></div>'
                    )
                html("".join(rows))
                st.button(T("undo"), key=f"ghost_undo_{cid}", on_click=cb_dlg, args=("undo", cid))

            with st.expander(T("receipts")):
                with_rec = [t for t in reversed(txs) if t["receipt"]]
                if not with_rec:
                    st.caption(T("no_receipts"))
                else:
                    rec_by = {t["id"]: t for t in with_rec}
                    rid = st.selectbox(
                        T("pick_receipt"), list(rec_by), key=f"recsel_{cid}_{len(rec_by)}",
                        format_func=lambda i: f"{T('invoice_n', n=rec_by[i]['inv_no'])} · {fmt_dt(rec_by[i]['ts'], ss.lang)}",
                    )
                    p = core.receipt_path(rec_by[rid]["receipt"])
                    if p is None:
                        st.caption(T("no_receipts"))
                    elif rec_by[rid]["receipt_type"] == "application/pdf":
                        st.download_button(T("download"), p.read_bytes(), file_name=p.name, mime="application/pdf", key=f"dlrec_{rid}")
                    else:
                        st.image(str(p), use_container_width=True)

    # كل العملاء
    with st.container(border=True):
        section("users", T("all_clients"))
        if ids:
            q = st.text_input(T("search"), key="cl_search", label_visibility="collapsed", placeholder=T("search"))
            match = [c for c in customers if q.strip().casefold() in c["name"].casefold()]
            if not match:
                html(f'<div class="hint">{T("no_match")}</div>')
            for c in match[:60]:
                key = f"clneg_{c['id']}" if c["balance"] < 0 else f"cl_{c['id']}"
                st.button(f"{c['name']}   ·   {fmt(c['balance'])} {T('liter')}", key=key, on_click=cb_pick_client, args=(c["id"], c["name"]))
        else:
            html(f'<div class="hint">{T("no_invoices")}</div>')


# ------------------------------------------------------------------ التوجيه
if not core.is_setup_done():
    page_setup()
elif ss.auth is None:
    page_landing()
elif is_admin() and ss.view_station is None:
    page_admin()
else:
    page_station(cur_station())

# ------------------------------------------------------------------ نافذة واحدة فقط في كل دورة
alert = ss.pop("alert", None)
dlg = ss.pop("dlg", None)
if alert:
    dialog_alert(alert)
elif dlg:
    kind, arg = dlg
    if kind == "login" and ss.auth is None:
        dialog_login(arg)
    elif kind == "client":
        dialog_delete_client(arg)
    elif kind == "inv":
        dialog_delete_invoice(arg)
    elif kind == "undo":
        dialog_undo(arg)

if ss.pop("scroll_top", False):
    components.html(
        "<script>try{const p=window.parent.document;(p.querySelector('[data-testid=\"stMain\"]')||p.querySelector('section.main')).scrollTo({top:0,behavior:'smooth'});}catch(e){}</script>",
        height=0,
    )
