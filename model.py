import os, json, uuid, re, csv, io
from datetime import datetime, date, timedelta
from urllib.parse import quote
import streamlit as st
from streamlit_echarts import st_echarts
from streamlit_sortables import sort_items
from werkzeug.security import generate_password_hash, check_password_hash
from supabase import create_client, Client



# ══════════════════════════════════════════════════════════════════════════════
#  CONFIG / CONSTANTS
# ══════════════════════════════════════════════════════════════════════════════
SUPABASE_URL = "https://mvoxhdbcxmmozulenlvh.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im12b3hoZGJjeG1tb3p1bGVubHZoIiwicm9sZSI6ImFub24iLCJpYXQiOjE3Nzg5MTczNDIsImV4cCI6MjA5NDQ5MzM0Mn0.6Fhrqo6sfMnO3KklN5dwLup0BVbp0_ga8k5hi3LgXQU"

@st.cache_resource
def get_supabase() -> Client:
    try:
        sb = create_client(SUPABASE_URL, SUPABASE_KEY)
        sb.table("users").select("email").limit(1).execute()
        return sb
    except Exception as e:
        st.error(f"❌ Supabase connection failed: {e}")
        st.stop()

STATUSES   = ["New Idea","Assigned","WIP","UAT","Completed","Hold/Park","Rejected"]
PROJECTS   = ["EFS CA-MRO","EFS BA-MRO","EFS BA-LCE","EFS CA-LCE","EFS Controls","EFS Technical Response","Others"]
CATEGORIES = ["Customer Requirement","Internal"]
AUTOMATION_CATS = ["Automation-Personal Productivity","Automation-Process Improvement","Automation-Defined Product and Sales"]
AI_CATS         = ["AI-Personal Productivity","AI-Process Improvement","AI-Defined Product and Sales"]
AUTO_CATS  = AUTOMATION_CATS + AI_CATS   # kept for feasibility dropdown (flat list)
FREQ_MULT  = {"Daily":260,"Weekly":52,"Monthly":12,"Yearly":1}
REJ_REASONS= ["Technical Rejection","Business Rejection"]
ROLES_LIST = ["super user","normal user","automation engineer","automation pl","pl/spl"]
# Manual Type: how a user record was provisioned. Kept as a plain list (not
# an enum) so new types can be appended later without a migration.
MANUAL_TYPES = ["Manual", "Self-Registered", "Bulk Import", "System Default"]
DEFAULT_PW = "admin123"

SUPPORT_NAME  = "Manoj JAGADEESH, Naveen KONNUR"
SUPPORT_EMAIL = "manoj.jagadeesh@alten.com"

ALTEN_LOGO_URL = "https://www.alten.com/wp-content/uploads/2019/01/favicon-alten.png"

CUSTOMERS = ["Rolls-Royce"]
REGIONS   = ["INDIA", "UK", "USA", "Germany"]

BLOCKED_DOMAINS = {
    "gmail.com","yahoo.com","hotmail.com","rediff.com","outlook.com",
    "live.com","icloud.com","aol.com","protonmail.com","yandex.com",
    "mail.com","zoho.com","gmx.com","inbox.com",
}

ROLE_PAGES = {
    "super user":         ["Dashboard","Submit Idea","PL Assignment","Feasibility","Approval","Admin","OTP List","Deployed Tools"],
    "normal user":        ["Submit Idea","Deployed Tools"],
    "automation engineer":["Dashboard","Submit Idea","Feasibility","Deployed Tools"],
    "automation pl":      ["Dashboard","Submit Idea","PL Assignment","Feasibility","Approval","Deployed Tools"],
    "pl/spl":             ["Dashboard","Submit Idea","Approval","Deployed Tools"],
}
PW_ROLES = {"super user","automation engineer","automation pl","pl/spl"}

DEFAULT_USERS = [{"email":"ravi.manoharan@alten-india.com","role":"super user"}]

AUTO_CAT_COLORS = {
    "Automation-Personal Productivity":"#1a4fad",
    "Automation-Process Improvement":"#7c3aed",
    "Automation-Defined Product and Sales":"#059669",
    #"Automation-Quality Enhancement":"#0d9488",
    "AI-Personal Productivity":"#0369a1",
    "AI-Process Improvement":"#9333ea",
    "AI-Defined Product and Sales":"#0891b2",
}
CAT_COLORS = {"Customer Requirement":"#0623E3","Internal":"#0ee95e"}

STATUS_COLORS = {
    "New Idea":"#1a4fad","Assigned":"#7c3aed","WIP":"#0d9488",
    "UAT":"#0ea5e9","Completed":"#059669","Hold/Park":"#b45309","Rejected":"#dc2626"
}

STATUS_ICONS = {
    "New Idea":"💡","Assigned":"📋","WIP":"⚙️",
    "UAT":"🧪","Completed":"✅","Hold/Park":"⏸","Rejected":"❌"
}

THEMES = {
    "ALTEN Red & Blue":   {"primary":"#E30613","secondary":"#00AEEF","bg":"#f5f6fa","sidebar":"#f1f5f9"},
    "Ocean Blue":         {"primary":"#1a4fad","secondary":"#0ea5e9","bg":"#f0f4ff","sidebar":"#f1f5f9"},
    "Forest Green":       {"primary":"#059669","secondary":"#0d9488","bg":"#f0fdf4","sidebar":"#f1f5f9"},
    "Purple Haze":        {"primary":"#7c3aed","secondary":"#a855f7","bg":"#faf5ff","sidebar":"#f1f5f9"},
}

# ══════════════════════════════════════════════════════════════════════════════
#  DATABASE  (Supabase backend)
# ══════════════════════════════════════════════════════════════════════════════
def _run_sql(sb, sql):
    try:
        sb.rpc("pg_query", {"query": sql}).execute()
    except Exception:
        pass

def init_db():
    sb = get_supabase()
    _run_sql(sb, """
        CREATE TABLE IF NOT EXISTS users (
            email         text PRIMARY KEY,
            role          text,
            password_hash text
        );
    """)
    _run_sql(sb, """
        CREATE TABLE IF NOT EXISTS ideas (
            id                   text PRIMARY KEY,
            name                 text,
            submitter_email      text,
            idea_name            text,
            idea                 text,
            project              text,
            category             text,
            automation_category  text,
            pl_name              text,
            status               text,
            roi                  float8,
            assigned_engineer    text,
            feasibility_data     text,
            feasibility_comments text,
            decision             text,
            rejection_reason     text,
            approval_comment     text,
            priority_label       text,
            sprint_start         text,
            sprint_end           text,
            delivery_date        text,
            vsm_meeting_date     text,
            sprint_meeting_date  text,
            hold_reason          text,
            customer             text,
            region               text,
            parent_id            text,
            created_date         text,
            assigned_date        text,
            wip_date             text,
            uat_date             text,
            completion_date      text
        );
    """)
    idea_cols = [
        ("submitter_email","text"),("automation_category","text"),
        ("priority_label","text"),("sprint_start","text"),("sprint_end","text"),
        ("delivery_date","text"),("vsm_meeting_date","text"),
        ("sprint_meeting_date","text"),("hold_reason","text"),
        ("customer","text"),("region","text"),("parent_id","text"),
        ("otp","text"),("business_unit","text"),("pd_name","text"),("spl_pl","text"),
    ]
    for col, dtype in idea_cols:
        _run_sql(sb, f"ALTER TABLE ideas ADD COLUMN IF NOT EXISTS {col} {dtype};")
    _run_sql(sb, "ALTER TABLE users ADD COLUMN IF NOT EXISTS password_hash text;")
    _run_sql(sb, "ALTER TABLE users ADD COLUMN IF NOT EXISTS manual_type text;")

    _run_sql(sb, """
        CREATE TABLE IF NOT EXISTS otp_list (
            otp            text PRIMARY KEY,
            project_name   text,
            business_unit  text,
            pd             text,
            spl_pl         text
        );
    """)

    _run_sql(sb, """
        CREATE TABLE IF NOT EXISTS deployed_tools (
            id            text PRIMARY KEY,
            tool_name     text,
            description   text,
            idea_id       text,
            project       text,
            deployed_by   text,
            created_date  text
        );
    """)
    _run_sql(sb, "ALTER TABLE deployed_tools ADD COLUMN IF NOT EXISTS deployed_by_email text;")

    dh = generate_password_hash(DEFAULT_PW)
    for u in DEFAULT_USERS:
        try:
            existing = sb.table("users").select("email,password_hash").eq("email", u["email"].lower()).execute()
            if not existing.data:
                sb.table("users").insert({"email":u["email"].lower(),"role":u["role"],"password_hash":dh,"manual_type":"System Default"}).execute()
            elif not existing.data[0].get("password_hash"):
                sb.table("users").update({"password_hash":dh}).eq("email",u["email"].lower()).execute()
        except Exception:
            pass

def get_all():
    sb   = get_supabase()
    resp = sb.table("ideas").select("*").order("created_date", desc=True).execute()
    rows = []
    for r in (resp.data or []):
        try: r["feasibility_data"] = json.loads(r.get("feasibility_data") or "{}")
        except: r["feasibility_data"] = {}
        fd = r["feasibility_data"] or {}

        # Normalize legacy feasibility field names and values to the current formula.
        alias_pairs = {
            "baseline_process_time": ("baseline_process_time","baseline","baseline_time","baseline_hours","baseline_hrs"),
            "new_process_time": ("new_process_time","new_process","new_time","new_hours","new_hrs"),
            "eng": ("eng","automation_effort","automation_effort_hours","effort","effort_hours"),
            "freq": ("freq","frequency","annual_frequency"),
            "manual": ("manual","manual_effort","manual_savings","savings_per_occurrence","saving_hours"),
        }
        normalized = False
        for canonical, aliases in alias_pairs.items():
            if canonical not in fd:
                for alias in aliases:
                    if alias in fd:
                        fd[canonical] = fd[alias]
                        normalized = True
                        break

        freq = str(fd.get("freq","")).strip()
        if freq:
            freq_lookup = {x.lower(): x for x in FREQ_MULT}
            if freq.lower() in freq_lookup:
                fd["freq"] = freq_lookup[freq.lower()]
                normalized = True

        try:
            baseline = float(fd.get("baseline_process_time", r.get("baseline_process_time", 0)) or 0)
            newp = float(fd.get("new_process_time", r.get("new_process_time", 0)) or 0)
            effort = float(fd.get("eng", r.get("automation_effort", r.get("eng", 0))) or 0)
            freq = fd.get("freq", r.get("freq", r.get("frequency", "Daily")))
            frequency = FREQ_MULT.get(str(freq).title(), FREQ_MULT.get(str(freq).capitalize(), 1))
            savings_per_occurrence = baseline - newp if baseline > newp else float(fd.get("manual", r.get("manual", 0)) or 0)
            annual_saved = savings_per_occurrence * frequency
            roi = round(((annual_saved - effort) / effort * 100) if effort else 0.0, 2)
            fd["annual_saved_hours"] = round(annual_saved, 2)
            r["feasibility_data"] = fd
            r["roi"] = roi

            sb.table("ideas").update({
                "roi": roi,
                "feasibility_data": json.dumps(fd),
            }).eq("id", r["id"]).execute()
        except Exception:
            pass
        rows.append(r)
    return rows

def add_idea(idea):
    row = {
        "id":idea["id"],"name":idea.get("name",""),"submitter_email":idea.get("submitter_email",""),
        "idea_name":idea.get("idea_name",""),"idea":idea.get("idea",""),"project":idea.get("project",""),
        "category":idea.get("category",""),"automation_category":idea.get("automation_category",""),
        "pl_name":idea.get("pl_name",""),"status":idea.get("status","New Idea"),"roi":idea.get("roi",0),
        "assigned_engineer":idea.get("assigned_engineer",""),
        "feasibility_data":json.dumps(idea.get("feasibility_data",{})),
        "feasibility_comments":idea.get("feasibility_comments",""),"decision":idea.get("decision",""),
        "rejection_reason":idea.get("rejection_reason",""),"approval_comment":idea.get("approval_comment",""),
        "priority_label":idea.get("priority_label",""),"sprint_start":idea.get("sprint_start",""),
        "sprint_end":idea.get("sprint_end",""),"delivery_date":idea.get("delivery_date",""),
        "vsm_meeting_date":idea.get("vsm_meeting_date",""),"sprint_meeting_date":idea.get("sprint_meeting_date",""),
        "hold_reason":idea.get("hold_reason",""),"created_date":datetime.now().strftime("%Y-%m-%d %H:%M"),
        "assigned_date":"","wip_date":"","uat_date":"","completion_date":"",
        "customer":idea.get("customer",""),"region":idea.get("region",""),
        "parent_id":idea.get("parent_id",""),
        "otp":idea.get("otp",""),"business_unit":idea.get("business_unit",""),
        "pd_name":idea.get("pd_name",""),"spl_pl":idea.get("spl_pl",""),
    }
    get_supabase().table("ideas").insert(row).execute()

def update_idea(iid, fields):
    payload = {}
    for k,v in fields.items():
        payload[k] = json.dumps(v) if k=="feasibility_data" else v
    get_supabase().table("ideas").update(payload).eq("id",iid).execute()

def get_users():
    resp = get_supabase().table("users").select("*").order("email").execute()
    return resp.data or []

def add_user(email, role, manual_type="Manual"):
    sb  = get_supabase()
    dh  = generate_password_hash(DEFAULT_PW)
    existing = sb.table("users").select("password_hash").eq("email",email.lower()).execute()
    if existing.data:
        sb.table("users").update({"role":role,"manual_type":manual_type}).eq("email",email.lower()).execute()
    else:
        sb.table("users").insert({"email":email.lower(),"role":role,"password_hash":dh,"manual_type":manual_type}).execute()

def delete_user(email):
    get_supabase().table("users").delete().eq("email",email.lower()).execute()

def update_role(email, role):
    get_supabase().table("users").update({"role":role}).eq("email",email.lower()).execute()

def update_manual_type(email, manual_type):
    get_supabase().table("users").update({"manual_type":manual_type}).eq("email",email.lower()).execute()

def update_user_email(old_email, new_email):
    """Reset a user's registered email (the table's primary key). Postgres
    allows updating a primary-key column via UPDATE, so this is a plain
    update rather than a delete+insert."""
    get_supabase().table("users").update({"email": new_email.lower()}).eq("email", old_email.lower()).execute()

def set_password(email, new_pw):
    get_supabase().table("users").update({"password_hash":generate_password_hash(new_pw)}).eq("email",email.lower()).execute()

def reset_password(email):
    set_password(email, DEFAULT_PW)

# ══════════════════════════════════════════════════════════════════════════════
#  OTP LOOKUP TABLE  (master list feeding Submit Idea autofill)
# ══════════════════════════════════════════════════════════════════════════════
def get_otp_list():
    resp = get_supabase().table("otp_list").select("*").order("otp").execute()
    return resp.data or []

def upsert_otp_row(otp, project_name, business_unit, pd_name, spl_pl):
    sb = get_supabase()
    payload = {
        "otp":str(otp).strip(),
        "project_name":project_name or "",
        "business_unit":business_unit or "",
        "pd":pd_name or "",
        "spl_pl":spl_pl or "",
    }
    existing = sb.table("otp_list").select("otp").eq("otp", payload["otp"]).execute()
    if existing.data:
        sb.table("otp_list").update(payload).eq("otp", payload["otp"]).execute()
    else:
        sb.table("otp_list").insert(payload).execute()

def delete_otp_row(otp):
    get_supabase().table("otp_list").delete().eq("otp", otp).execute()

# ══════════════════════════════════════════════════════════════════════════════
#  DEPLOYED TOOLS  (tracker for tools/automations shipped to production)
# ══════════════════════════════════════════════════════════════════════════════
def get_deployed_tools():
    resp = get_supabase().table("deployed_tools").select("*").order("created_date", desc=True).execute()
    return resp.data or []

def add_deployed_tool(tool_name, description, idea_id="", project="", deployed_by="", deployed_by_email=""):
    row = {
        "id": str(uuid.uuid4()),
        "tool_name": tool_name or "",
        "description": description or "",
        "idea_id": idea_id or "",
        "project": project or "",
        "deployed_by": deployed_by or "",
        "deployed_by_email": deployed_by_email or "",
        "created_date": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }
    get_supabase().table("deployed_tools").insert(row).execute()

def update_deployed_tool(tool_id, fields):
    get_supabase().table("deployed_tools").update(fields).eq("id", tool_id).execute()

def delete_deployed_tool(tool_id):
    get_supabase().table("deployed_tools").delete().eq("id", tool_id).execute()

# ══════════════════════════════════════════════════════════════════════════════
#  DATE / SPRINT ENGINE
# ══════════════════════════════════════════════════════════════════════════════
def next_workday(d):
    while d.weekday() >= 5: d += timedelta(days=1)
    return d

def add_workdays(d, n):
    d = next_workday(d); count=0
    while count < n:
        d += timedelta(days=1)
        if d.weekday() < 5: count+=1
    return d

def sprint_dates(start):
    s = next_workday(start)
    return s, add_workdays(s, 9)

def fmt_d(d): return d.strftime("%Y-%m-%d") if d else ""
def parse_d(s):
    for f in ("%Y-%m-%d %H:%M","%Y-%m-%d"):
        try: return datetime.strptime(str(s).strip(), f).date()
        except: pass
    return None

# ══════════════════════════════════════════════════════════════════════════════
#  PRIORITY ENGINE
# ══════════════════════════════════════════════════════════════════════════════
CAT_RANK = {"Customer Requirement":0,"Internal":1}

def priority_key(i):
    return (CAT_RANK.get(i.get("category",""),2), -idea_roi(i), i.get("created_date",""))

def rank_ideas(ideas):
    ordered = sorted(ideas, key=priority_key)
    for idx,i in enumerate(ordered,1):
        cat = i.get("category","")
        roi = idea_roi(i)
        label = ("🔴 P1-Customer" if cat=="Customer Requirement" else "🟡 P2-Internal")
        if roi: label += f" (ROI {roi:.1f}%)"
        label += f" #{idx}"
        i["priority_rank"] = idx; i["priority_label"] = label
    return ordered

def parse_engineers(value):
    if isinstance(value, (list, tuple, set)):
        values = value
    else:
        values = re.split(r"[,;]", str(value or ""))
    engineers = []
    seen = set()
    for value in values:
        email = str(value).strip()
        if email and email.lower() not in seen:
            engineers.append(email)
            seen.add(email.lower())
    return engineers

def idea_engineers(idea):
    return parse_engineers(idea.get("assigned_engineer", ""))

def engineer_display(email):
    return str(email).split("@")[0].replace(".", " ").title() if email else ""

def engineers_display(idea):
    return ", ".join(engineer_display(email) for email in idea_engineers(idea)) or "—"

def save_engineer_assignments(idea, engineers, key_prefix):
    current = idea_engineers(idea)
    options = sorted(set(engineers) | set(current))
    selected = st.multiselect(
        "Automation Engineers",
        options,
        default=current,
        format_func=engineer_display,
        max_selections=2,
        key=f"{key_prefix}_engineers_{idea['id']}",
    )
    if st.button("Save engineers", key=f"{key_prefix}_save_engineers_{idea['id']}"):
        if not selected:
            st.error("Select at least one automation engineer.")
        else:
            update_idea(idea["id"], {"assigned_engineer": ", ".join(selected)})
            st.success("Engineer assignments updated.")
            st.rerun()

def compute_delivery(all_ideas, eng_email, new_idea):
    engineers = {email.lower() for email in parse_engineers(eng_email)}
    active = [i for i in all_ideas
              if engineers.intersection(email.lower() for email in idea_engineers(i))
              and i.get("status") in {"Assigned","WIP","UAT","Hold/Park"}
              and i.get("id")!=new_idea.get("id")]
    combined = rank_ideas(active + [new_idea])
    today = next_workday(date.today())
    cursor = today; result = None
    for i in combined:
        s,e = sprint_dates(cursor)
        if i.get("id")==new_idea.get("id"):
            result = {"sprint_start":s,"sprint_end":e,
                      "priority_rank":i["priority_rank"],"priority_label":i["priority_label"]}
        cursor = e
    return result

def engineer_queue(all_ideas, eng_email):
    active = rank_ideas([i for i in all_ideas
                         if eng_email.lower() in {
                             email.lower() for email in idea_engineers(i)
                         }
                         and i.get("status") in {"Assigned","WIP","UAT","Hold/Park"}])
    cursor = next_workday(date.today()); out=[]
    for i in active:
        s,e = sprint_dates(cursor)
        out.append({**i,"sprint_start":s,"sprint_end":e}); cursor=e
    return out

# ══════════════════════════════════════════════════════════════════════════════
#  OUTLOOK COMPOSE LINK
# ══════════════════════════════════════════════════════════════════════════════
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
def is_email(e): return bool(e) and bool(EMAIL_RE.match(str(e).strip()))

def outlook_link(to_list, subject, body):
    to = ",".join(e for e in to_list if is_email(e))
    return (f"https://outlook.office.com/mail/deeplink/compose?"
            f"to={quote(to)}&subject={quote(subject)}&body={quote(body)}")

def build_assign_outlook(idea, eng, queue_info):
    body = f"""An idea has been assigned to you for Feasibility Study.

Idea Name   : {idea.get('idea_name','')}
Project     : {idea.get('project','')}
Category    : {idea.get('category','')}
Description : {idea.get('idea','')}
PL / SPL    : {idea.get('pl_name','')}
Priority    : {queue_info.get('priority_label','') if queue_info else ''}"""
    if queue_info:
        body += f"\nSprint Start: {fmt_d(queue_info['sprint_start'])}\nDelivery    : {fmt_d(queue_info['sprint_end'])}"
    body += "\n\nPlease begin Feasibility Study and update status in Turbo Drive."
    return outlook_link([eng], f"[Turbo Drive] New Idea Assigned: {idea.get('idea_name','')}", body)

def build_feasibility_outlook(idea, roi, vsm_date, queue_info):
    body = f"""Feasibility Study is complete — please review and provide GO / NO-GO decision.

Idea ID     : {idea.get('id','')}
Idea Name   : {idea.get('idea_name','')}
Project     : {idea.get('project','')}
Category    : {idea.get('category','')}
Submitter   : {idea.get('name','')}
Engineer(s) : {', '.join(idea_engineers(idea)) or '-'}
PL / SPL    : {idea.get('pl_name','')}
Feasibility Status : Submitted
ROI         : {round(roi,2)}
Priority    : {idea.get('priority_label','')}
Submitted On: {datetime.now().strftime('%Y-%m-%d %H:%M')}
VSM Date    : {fmt_d(vsm_date)} at 11:00 AM"""
    if queue_info:
        body += f"\nDelivery    : {fmt_d(queue_info['sprint_end'])}"
    body += "\n\nPlease log in to Turbo Drive to approve or reject."
    return outlook_link([idea.get("pl_name","")], f"[Turbo Drive] Feasibility Complete — Action Needed: {idea.get('idea_name','')}", body)

def build_meeting_outlook(mtype, idea, mdate, recipients):
    times  = {"vsm":"11:00 AM","sprint":"10:00 AM","delivery":"03:00 PM"}
    titles = {"vsm":"VSM Session","sprint":"Sprint Planning","delivery":"Delivery/Demo Review"}
    descs  = {
        "vsm":      "A Value Stream Mapping session to review current vs future-state process before GO/NO-GO.",
        "sprint":   "Sprint Planning for the 2-week delivery cycle.",
        "delivery": "Delivery / Demo review — please review the output and confirm acceptance.",
    }
    body = f"""{descs.get(mtype,'')}

Idea Name   : {idea.get('idea_name','')}
Project     : {idea.get('project','')}
Category    : {idea.get('category','')}
Date        : {fmt_d(mdate)} at {times.get(mtype,'')}
Engineer(s) : {', '.join(idea_engineers(idea)) or '-'}
PL / SPL    : {idea.get('pl_name','-')}"""
    return outlook_link(recipients, f"[Turbo Drive] {titles.get(mtype,'Meeting')}: {idea.get('idea_name','')} — {fmt_d(mdate)}", body)

def build_calendar_invite_link(subject, body, start_dt, end_dt, attendees):
    """Build an Outlook Web calendar deep-link for a pre-filled invite."""
    to = ",".join(e for e in attendees if is_email(e))
    startdt = start_dt.strftime("%Y-%m-%dT%H:%M:%S")
    enddt   = end_dt.strftime("%Y-%m-%dT%H:%M:%S")
    return (
        "https://outlook.office.com/calendar/0/deeplink/compose?"
        f"subject={quote(subject)}&body={quote(body)}&startdt={quote(startdt)}"
        f"&enddt={quote(enddt)}&to={quote(to)}&path=%2Fcalendar%2Faction%2Fcompose&rru=addevent"
    )

def build_tool_feedback_outlook(tool, from_name):
    body = f"""Feedback on a deployed tool.

Tool Name   : {tool.get('tool_name','')}
Description : {tool.get('description','')}
Project     : {tool.get('project','-')}
Deployed By : {tool.get('deployed_by','-')}

From        : {from_name or '-'}

--- Feedback ---
(Write your feedback here)
"""
    to_email = tool.get("deployed_by_email","")
    return outlook_link([to_email], f"[Turbo Drive] Feedback on Deployed Tool: {tool.get('tool_name','')}", body)

# ══════════════════════════════════════════════════════════════════════════════
#  SHARED UI COMPONENTS
# ══════════════════════════════════════════════════════════════════════════════
def render_support_bar():
    st.markdown(
        f'<p style="font-size:11px;color:#94a3b8;margin-top:-10px;margin-bottom:10px;'
        f'margin-left:57px;padding-left:0;">'
        f'For any queries, reach out to <b>{SUPPORT_NAME}</b> — '
        f'<a href="mailto:{SUPPORT_EMAIL}" style="color:#00AEEF;">{SUPPORT_EMAIL}</a></p>',
        unsafe_allow_html=True
    )

def render_copyright():
    st.markdown("---")
    st.markdown(
        '<p style="text-align:center;font-size:11px;color:#94a3b8;padding:4px 0 8px;">'
        '© 2025 ALTEN Engineering Services. All rights reserved. '
        'Turbo Drive is an internal tool developed and maintained by ALTEN India.'
        '</p>',
        unsafe_allow_html=True
    )

def page_header(title: str):
    st.markdown(f"""
    <div style="display:flex;align-items:center;gap:12px;margin-bottom:4px;">
      <img src="{ALTEN_LOGO_URL}" style="height:45px;object-fit:contain;" alt="ALTEN"/>
      <span style="font-size:24px;font-weight:800;color:#E30613;letter-spacing:0.5px;">
         {title}
      </span>
    </div>""", unsafe_allow_html=True)
    render_support_bar()

# ══════════════════════════════════════════════════════════════════════════════
#  THEME / CSS INJECTION  (no forced page-bg override on any page)
# ══════════════════════════════════════════════════════════════════════════════
def apply_theme(theme_name):
    t = THEMES.get(theme_name, THEMES["ALTEN Red & Blue"])
    text_color = "#020202"
    surface = "#ffffff"
    st.markdown(f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
    /* ══════════════════════════════════════════════════════════════════
       FORCE LIGHT THEME — GLOBALLY, REGARDLESS OF OS/BROWSER APPEARANCE
       `color-scheme:light` stops the browser from auto-darkening native
       form controls (scrollbars, date pickers, etc.) when Windows/Chrome/
       Edge appearance is set to Dark. Applied on :root as well as html/body
       so it wins before any other stylesheet loads.
       ══════════════════════════════════════════════════════════════════ */
    :root, html, body, [data-testid="stApp"]{{color-scheme:light !important;}}
    html,body,[data-testid="stApp"]{{
        font-family:'Inter',sans-serif;
        background:{t['bg']} !important;
        color:{text_color};
        font-size:clamp(12px,1.1vw,15px);
    }}
    [data-testid="stAppViewContainer"],
    [data-testid="stBottomBlockContainer"]{{background:{t['bg']} !important;color:{text_color} !important;}}
    [data-testid="stHeader"]{{background:transparent !important;}}
    [data-testid="stToolbar"], [data-testid="stToolbar"] *{{color:{text_color} !important;}}
    [data-testid="stDecoration"]{{background:linear-gradient(90deg,{t['primary']},{t['secondary']}) !important;}}
    /* Any modal/dialog/popover (BaseWeb-based) stays light no matter what */
    div[data-baseweb="modal"], div[data-baseweb="modal"] *,
    div[data-testid="stDialog"], div[data-testid="stDialog"] *{{
        background-color:#ffffff !important;color:{text_color} !important;
    }}
    ::-webkit-scrollbar{{background:#f1f5f9;}}
    ::-webkit-scrollbar-thumb{{background:#cbd5e1;border-radius:8px;}}
    [data-testid="stSidebar"]{{background:{t['sidebar']} !important;border-right:1px solid #e2e8f0;}}
    [data-testid="stSidebar"] *{{color:#0f172a !important;}}
    [data-testid="stSidebar"] .stRadio label{{
        font-size:clamp(11px,1vw,14px);padding:6px 10px;border-radius:8px;
        transition:background .15s;cursor:pointer;
    }}
    [data-testid="stSidebar"] .stRadio label:hover{{background:rgba(0,0,0,.05);}}
    [data-baseweb="popover"] [data-baseweb="menu"],
    [data-baseweb="popover"] ul[role="listbox"]{{background-color:#ffffff !important;}}
    [data-baseweb="menu"] li,
    ul[role="listbox"] li{{background-color:#ffffff !important;color:#0f172a !important;}}

    /* ── Force readable text for native Streamlit chrome on every theme ──
       Streamlit's own widgets (labels, captions, metrics, alerts, tabs,
       expanders, inputs) render with Streamlit's built-in light-theme text
       color regardless of the custom theme picked above — on dark themes
       (e.g. Midnight Dark) that text goes dark-on-dark and disappears.
       These rules re-point that native chrome at the active theme's colors.
       No !important on the bare "> p"/li rules so any element that already
       sets its own inline color (all the custom cards in this file) keeps
       winning the cascade — only truly unstyled native text is affected. */
    h4,h5,h6{{color:{text_color};}}
    [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] *{{color:{text_color} !important;opacity:.75;}}
    [data-testid="stMetricValue"]{{color:{text_color} !important;}}
    [data-testid="stMetricLabel"]{{color:{text_color} !important;opacity:.75;}}
    [data-testid="stMetricDelta"]{{color:{text_color} !important;}}
    [data-testid="stWidgetLabel"] p{{color:{text_color} !important;}}
    [data-testid="stMarkdownContainer"] > p,
    [data-testid="stMarkdownContainer"] > ul li,
    [data-testid="stMarkdownContainer"] > ol li{{color:{text_color};}}
    [data-testid="stExpander"] summary,
    [data-testid="stExpander"] summary p{{color:{text_color} !important;}}
    [data-testid="stTabs"] button p{{color:{text_color} !important;}}
    [data-testid="stAlertContent"], [data-testid="stAlertContent"] p{{color:{text_color} !important;}}
    [data-testid="stTextInput"] input,
    [data-testid="stTextArea"] textarea,
    [data-testid="stNumberInput"] input,
    [data-testid="stDateInput"] input,
    [data-testid="stTimeInput"] input,
    [data-testid="stSelectbox"] [data-baseweb="select"] > div,
    [data-testid="stMultiSelect"] [data-baseweb="select"] > div{{
        background-color:{surface} !important;color:{text_color} !important;
    }}
    [data-testid="stDataFrame"]{{color:{text_color};}}

    /* ══════════════════════════════════════════════════════════════════
       GLOBAL DESIGN SYSTEM — the Logout button is the single source of
       truth. Every interactive control (buttons, dropdowns, inputs,
       search fields, tabs, radios/segmented/chips) shares these tokens
       for radius, height, border, typography, hover/focus/active/disabled
       state and transition — so nothing in the app looks like it belongs
       to a different product.
       ══════════════════════════════════════════════════════════════════ */
    :root{{
        --ds-radius:8px;
        --ds-height:40px;
        --ds-border:1.5px solid #cbd5e1;
        --ds-border-color:#cbd5e1;
        --ds-font:'Inter',sans-serif;
        --ds-font-size:13px;
        --ds-font-weight:600;
        --ds-transition:all .15s ease;
        --ds-shadow-hover:0 2px 8px rgba(0,0,0,.08);
        --ds-shadow-focus:0 0 0 3px color-mix(in srgb, {t['primary']} 18%, transparent);
    }}
    /* Buttons — Logout button's own look, now the base for every button */
    .stButton>button, .stFormSubmitButton>button, .stDownloadButton>button{{
        background:#ffffff !important;color:#0f172a !important;
        border:var(--ds-border) !important;border-radius:var(--ds-radius) !important;
        min-height:var(--ds-height) !important;
        font-family:var(--ds-font) !important;font-size:var(--ds-font-size) !important;font-weight:var(--ds-font-weight) !important;
        padding:8px 20px !important;transition:var(--ds-transition) !important;
        box-shadow:none !important;
    }}
    .stButton>button:hover, .stFormSubmitButton>button:hover, .stDownloadButton>button:hover{{
        border-color:{t['primary']} !important;box-shadow:var(--ds-shadow-hover) !important;
        background:#ffffff !important;color:#0f172a !important;opacity:1 !important;
    }}
    .stButton>button:focus-visible, .stFormSubmitButton>button:focus-visible, .stDownloadButton>button:focus-visible{{
        outline:none !important;border-color:{t['primary']} !important;box-shadow:var(--ds-shadow-focus) !important;
    }}
    .stButton>button:active, .stFormSubmitButton>button:active, .stDownloadButton>button:active{{
        background:#f8fafc !important;border-color:{t['primary']} !important;
    }}
    .stButton>button:disabled, .stFormSubmitButton>button:disabled, .stDownloadButton>button:disabled{{
        opacity:.5 !important;cursor:not-allowed !important;box-shadow:none !important;
    }}
    /* Dropdowns / selects / multiselects — same radius, height, border, type */
    [data-testid="stSelectbox"] [data-baseweb="select"] > div,
    [data-testid="stMultiSelect"] [data-baseweb="select"] > div{{
        border:var(--ds-border) !important;border-radius:var(--ds-radius) !important;
        min-height:var(--ds-height) !important;
        font-family:var(--ds-font) !important;font-size:var(--ds-font-size) !important;
        transition:var(--ds-transition) !important;
    }}
    [data-testid="stSelectbox"] [data-baseweb="select"]:hover > div,
    [data-testid="stMultiSelect"] [data-baseweb="select"]:hover > div{{border-color:{t['primary']} !important;}}
    [data-testid="stSelectbox"] [data-baseweb="select"]:focus-within > div,
    [data-testid="stMultiSelect"] [data-baseweb="select"]:focus-within > div{{
        border-color:{t['primary']} !important;box-shadow:var(--ds-shadow-focus) !important;
    }}
    /* Text / number / date / time inputs — including all search fields
       (Admin search, Feasibility search, dashboard search, etc.) */
    [data-testid="stTextInput"] input,
    [data-testid="stTextArea"] textarea,
    [data-testid="stNumberInput"] input,
    [data-testid="stDateInput"] input,
    [data-testid="stTimeInput"] input{{
        border:var(--ds-border) !important;border-radius:var(--ds-radius) !important;
        font-family:var(--ds-font) !important;font-size:var(--ds-font-size) !important;
        transition:var(--ds-transition) !important;
    }}
    [data-testid="stTextInput"] input:hover, [data-testid="stTextArea"] textarea:hover,
    [data-testid="stNumberInput"] input:hover, [data-testid="stDateInput"] input:hover,
    [data-testid="stTimeInput"] input:hover{{border-color:{t['primary']} !important;}}
    [data-testid="stTextInput"] input:focus, [data-testid="stTextArea"] textarea:focus,
    [data-testid="stNumberInput"] input:focus, [data-testid="stDateInput"] input:focus,
    [data-testid="stTimeInput"] input:focus{{
        border-color:{t['primary']} !important;box-shadow:var(--ds-shadow-focus) !important;outline:none !important;
    }}
    [data-testid="stTextInput"] input:not([type]),
    [data-testid="stTextInput"] input[type="text"],
    [data-testid="stTextInput"] input[type="password"]{{min-height:calc(var(--ds-height) - 2px) !important;}}
    /* Tabs — pill-style, same radius/border/hover language as buttons */
    [data-testid="stTabs"] [data-baseweb="tab-list"]{{gap:6px !important;border-bottom:1.5px solid #e2e8f0 !important;}}
    [data-testid="stTabs"] [data-baseweb="tab"]{{
        border-radius:var(--ds-radius) var(--ds-radius) 0 0 !important;
        font-family:var(--ds-font) !important;font-weight:var(--ds-font-weight) !important;
        font-size:var(--ds-font-size) !important;transition:var(--ds-transition) !important;
    }}
    [data-testid="stTabs"] [data-baseweb="tab"]:hover{{background:rgba(0,0,0,.03) !important;}}
    [data-testid="stTabs"] [aria-selected="true"]{{border-bottom-color:{t['primary']} !important;}}
    [data-testid="stTabs"] [aria-selected="true"] p{{color:{t['primary']} !important;}}
    /* Radios / segmented controls / chips — same rounded, bordered language */
    [data-testid="stRadio"] label,
    [data-testid="stSegmentedControl"] label{{
        border-radius:var(--ds-radius) !important;
        font-family:var(--ds-font) !important;font-size:var(--ds-font-size) !important;
        transition:var(--ds-transition) !important;
    }}
    [data-testid="stSegmentedControl"] div[role="radiogroup"]{{
        border:var(--ds-border) !important;border-radius:var(--ds-radius) !important;overflow:hidden;
    }}
    [data-testid="stSegmentedControl"] label[aria-checked="true"]{{
        background:{t['primary']} !important;color:#ffffff !important;
    }}
    [data-testid="stSegmentedControl"] label[aria-checked="true"] p{{color:#ffffff !important;}}
    input:disabled, textarea:disabled, [data-baseweb="select"][aria-disabled="true"]{{opacity:.5 !important;}}

    /* ── Uniform page content alignment (every page, sidebar excluded) ──
       One shared block-container padding so headers, filters, tables and
       cards all start from the exact same horizontal position no matter
       which page is open — no page gets its own custom offset. */
    [data-testid="stAppViewContainer"] .main .block-container,
    [data-testid="stMainBlockContainer"]{{
        padding-left:2.2rem !important;
        padding-right:2.2rem !important;
        padding-top:1.6rem !important;
        max-width:100% !important;
    }}

    h1{{
        background:linear-gradient(135deg,{t['primary']},{t['secondary']});
        -webkit-background-clip:text;background-clip:text;color:transparent;
        font-size:clamp(20px,2vw,28px);font-weight:800;margin-bottom:4px;
    }}
    h2{{color:{t['primary']};font-size:clamp(15px,1.5vw,20px);font-weight:700;}}
    h3{{color:{t['secondary']};font-size:clamp(13px,1.2vw,16px);font-weight:600;}}
    .kpi-card{{
        background:{surface};border-radius:14px;padding:14px 16px;
        border-left:5px solid {t['primary']};
        box-shadow:0 2px 12px rgba(0,0,0,.08);margin-bottom:6px;
    }}
    .kpi-val{{font-size:clamp(20px,2vw,28px);font-weight:800;}}
    .kpi-lbl{{font-size:clamp(9px,0.85vw,11px);color:#64748b;font-weight:500;margin-top:2px;}}
    .kpi-sub{{font-size:clamp(8px,0.75vw,10px);color:#94a3b8;margin-top:3px;}}
    .idea-card{{
        background:{surface};border-radius:12px;padding:14px 16px;
        border:1px solid #e2e8f0;box-shadow:0 2px 8px rgba(0,0,0,.06);margin-bottom:10px;
    }}
    .outlook-btn{{
        display:inline-block;background:{t['primary']};color:#fff;
        padding:8px 18px;border-radius:8px;text-decoration:none;
        font-weight:600;font-size:clamp(11px,1vw,13px);margin-top:8px;
    }}
    div[data-testid="stForm"]{{background:{surface};border-radius:12px;padding:12px;}}
    .login-box{{
        max-width:440px;margin:40px auto;background:{surface};border-radius:16px;
        padding:32px 36px;box-shadow:0 8px 32px rgba(0,0,0,.12);
        border:1px solid rgba(255,255,255,.08);
    }}
    /* filter bar */
    .filter-bar{{
        background:{surface};border-radius:10px;padding:10px 14px;
        border:1px solid #e2e8f0;margin-bottom:10px;
        box-shadow:0 1px 4px rgba(0,0,0,.05);
    }}
    [data-testid="stExpander"] summary{{white-space:normal !important;height:auto !important;line-height:1.4 !important;}}
    [data-testid="stExpander"] summary p{{white-space:normal !important;}}
    .dash-toprow{{margin-bottom:6px;}}
    .dash-toprow [data-testid="stMultiSelect"] > div > div{{min-height:40px !important;}}
    .dash-toprow [data-baseweb="select"]{{font-size:11px !important;}}
    /* Pixel-perfect baseline: segmented control + multiselects share one
       row height and vertically center within their column. */
    .dash-toprow [data-testid="stHorizontalBlock"]{{align-items:center !important;}}
    .dash-toprow [data-testid="stSegmentedControl"]{{margin-top:0 !important;}}
    .dash-toprow [data-testid="stSegmentedControl"] div[role="radiogroup"]{{min-height:40px !important;}}
    .dash-toprow [data-testid="stSegmentedControl"] label{{
        min-height:40px !important;display:flex !important;align-items:center !important;
        padding-top:0 !important;padding-bottom:0 !important;
    }}

    /* Reset button in dashboard filter row — match the multiselect filter
       boxes (surface background, border, rounded format) so fc4 blends in */
    [data-testid="stButton"] button#reset_filters{{
        background:{surface} !important;
        color:{t['primary']} !important;
        border:1px solid #e2e8f0 !important;
        border-radius:8px !important;
        font-weight:600 !important;
        height:38px !important;
        padding:0 16px !important;
        box-shadow:0 1px 2px rgba(0,0,0,.04) !important;
    }}
    [data-testid="stButton"] button#reset_filters:hover{{
        background:{surface} !important;
        border-color:{t['primary']} !important;
        color:{t['primary']} !important;
        opacity:1 !important;
    }}

    /* ── Premium Glassmorphism KPI card (single-row horizontal) ─────────── */
    .kpi-card-v2{{
        position:relative;display:flex;align-items:center;gap:12px;
        background:rgba(255,255,255,.55);
        backdrop-filter:blur(14px) saturate(160%);
        -webkit-backdrop-filter:blur(14px) saturate(160%);
        border-radius:20px;padding:14px 16px;min-height:92px;
        border:1px solid rgba(255,255,255,.45);
        box-shadow:0 8px 30px rgba(0,0,0,.10),inset 0 1px 0 rgba(255,255,255,.6);
        transition:transform .3s ease, box-shadow .3s ease, border-color .3s ease;
        margin-bottom:8px;overflow:hidden;
    }}
    /* gradient accent line at top */
    .kpi-card-v2::before{{
        content:"";position:absolute;top:0;left:0;right:0;height:4px;
        background:linear-gradient(90deg,var(--kpi-g1,#F59E0B),var(--kpi-g2,#FBBF24));
        border-radius:20px 20px 0 0;
    }}
    /* light reflection effect */
    .kpi-card-v2::after{{
        content:"";position:absolute;top:0;left:0;right:0;height:45%;
        background:linear-gradient(180deg,rgba(255,255,255,.42),rgba(255,255,255,0));
        border-radius:20px 20px 0 0;pointer-events:none;
    }}
    .kpi-card-v2:hover{{
        transform:translateY(-4px);
        box-shadow:0 16px 40px rgba(0,0,0,.16),inset 0 1px 0 rgba(255,255,255,.6);
        border-color:rgba(255,255,255,.7);
    }}
    .kpi-v2-illust{{
        flex:0 0 auto;width:52px;height:52px;border-radius:16px;
        display:flex;align-items:center;justify-content:center;
        background:color-mix(in srgb,var(--kpi-g2,#FBBF24) 18%,transparent);
        box-shadow:0 4px 14px color-mix(in srgb,var(--kpi-g2,#FBBF24) 35%,transparent);
        color:var(--kpi-g2,#FBBF24);
    }}
    .kpi-v2-content{{flex:1;min-width:0;position:relative;z-index:1;}}
    .kpi-v2-value{{font-size:clamp(24px,2.4vw,32px);font-weight:800;line-height:1.1;}}
    .kpi-v2-label{{font-size:clamp(9px,0.85vw,11px);color:#475569;font-weight:700;margin-top:2px;letter-spacing:.2px;}}
    .kpi-v2-sub{{font-size:clamp(8px,0.7vw,9.5px);color:#7c8aa0;margin-top:3px;line-height:1.4;}}

    /* ── KPI Icon Animations (GPU-friendly, subtle, enterprise) ────────── */
    /* 1. Total Ideas — bulb dim/bright with soft glowing halo */
    @keyframes kpiBulbGlow{{
        0%,100%{{opacity:.55;filter:drop-shadow(0 0 2px rgba(251,191,36,.35));}}
        50%{{opacity:1;filter:drop-shadow(0 0 9px rgba(251,191,36,.8));}}
    }}
    .kpi-anim-bulb{{animation:kpiBulbGlow 2s ease-in-out infinite;}}

    /* 2. Completed — trophy golden glow intensifies/fades */
    @keyframes kpiTrophyGlow{{
        0%,100%{{opacity:.7;filter:drop-shadow(0 0 3px rgba(251,191,36,.35));}}
        50%{{opacity:1;filter:drop-shadow(0 0 11px rgba(251,191,36,.85));}}
    }}
    .kpi-anim-trophy{{animation:kpiTrophyGlow 3s ease-in-out infinite;}}

    /* 2b. Trophy shine sweep — subtle light passing across periodically */
    @keyframes kpiShineSweep{{
        0%{{transform:translateX(-22px);opacity:0;}}
        15%{{opacity:.7;}}
        55%{{transform:translateX(22px);opacity:0;}}
        100%{{transform:translateX(22px);opacity:0;}}
    }}
    .kpi-shine{{animation:kpiShineSweep 3s ease-in-out infinite;}}

    /* 3. Hours Saved — clock minute hand continuous rotation */
    @keyframes kpiClockSpin{{
        from{{transform:rotate(0deg);}}
        to{{transform:rotate(360deg);}}
    }}
    .kpi-clock-hand{{transform-origin:32px 34px;animation:kpiClockSpin 12s linear infinite;}}

    /* 4. ROI — growth arrow gently rises and returns */
    @keyframes kpiGrowthRise{{
        0%,100%{{transform:translateY(0);}}
        50%{{transform:translateY(-3px);}}
    }}
    .kpi-anim-growth{{animation:kpiGrowthRise 1.5s ease-in-out infinite;}}

    /* 4b. ROI — growth line subtly pulses */
    @keyframes kpiGrowthPulse{{
        0%,100%{{opacity:.45;}}
        50%{{opacity:1;}}
    }}
    .kpi-growth-line{{animation:kpiGrowthPulse 1.5s ease-in-out infinite;}}

    /* ── Glassmorphism category panel (Automation / AI breakdown) ──────── */
    .glass-panel{{
        background:rgba(255,255,255,.55);
        backdrop-filter:blur(14px) saturate(160%);
        -webkit-backdrop-filter:blur(14px) saturate(160%);
        border-radius:20px;border:1px solid rgba(255,255,255,.4);
        padding:18px 16px;box-shadow:0 8px 30px rgba(0,0,0,.10);
        position:relative;overflow:hidden;
    }}
    .glass-panel::before{{
        content:"";position:absolute;inset:0;border-radius:20px;padding:1.5px;
        background:linear-gradient(135deg,{t['primary']},{t['secondary']},transparent 70%);
        -webkit-mask:linear-gradient(#fff 0 0) content-box,linear-gradient(#fff 0 0);
        -webkit-mask-composite:xor;mask-composite:exclude;
        opacity:.55;pointer-events:none;
    }}
    .glass-panel-title{{
        font-size:clamp(14px,1.3vw,18px);font-weight:800;margin-bottom:4px;
        display:flex;align-items:center;gap:8px;
    }}
    .cat-pill{{
        display:block;width:100%;text-align:left;
        background:rgba(255,255,255,.5);border:1.5px solid rgba(255,255,255,.6);
        border-radius:12px;padding:9px 12px;margin-bottom:7px;cursor:pointer;
        font-size:clamp(10px,0.95vw,12px);font-weight:600;
        transition:all .2s ease;position:relative;
    }}
    .cat-pill:hover{{
        background:rgba(255,255,255,.8);transform:translateX(3px);
        box-shadow:0 4px 14px rgba(0,0,0,.10);
    }}
    .cat-pill.selected{{
        background:linear-gradient(135deg,var(--cat-color,#1a4fad),transparent);
        color:#fff;border-color:var(--cat-color,#1a4fad);
        box-shadow:0 0 0 3px color-mix(in srgb, var(--cat-color,#1a4fad) 25%, transparent),
                   0 6px 18px color-mix(in srgb, var(--cat-color,#1a4fad) 45%, transparent);
    }}
    .cat-insight-card{{
        background:rgba(255,255,255,.65);border-radius:14px;padding:14px 16px;
        margin-top:8px;box-shadow:inset 0 0 0 1.5px rgba(255,255,255,.6),0 4px 16px rgba(0,0,0,.08);
    }}
    .cat-insight-grid{{
        display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin-top:8px;
    }}
    .cat-insight-stat{{text-align:center;}}
    .cat-insight-stat .v{{font-size:clamp(17px,1.7vw,22px);font-weight:800;}}
    .cat-insight-stat .l{{font-size:clamp(7.5px,0.7vw,9px);color:#64748b;font-weight:600;margin-top:1px;}}
    </style>""", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
#  SESSION / AUTH HELPERS
# ══════════════════════════════════════════════════════════════════════════════
def ss(key, default=None):
    return st.session_state.get(key, default)

# ══════════════════════════════════════════════════════════════════════════════
#  SESSION TIMEOUT  (inactivity = time since last widget interaction / rerun)
#  True idle/mouse detection isn't possible in pure Streamlit — every widget
#  interaction (button, dropdown, form submit, navigation, kanban move, etc.)
#  triggers a rerun, and that rerun is what resets the timer here.
# ══════════════════════════════════════════════════════════════════════════════
SESSION_TIMEOUT_SECONDS = 600   # 5 minutes
SESSION_WARNING_AT      = 340   # show warning after 4 minutes (60s before logout)

def touch_activity():
    st.session_state["_last_activity"] = datetime.now()

def seconds_since_activity():
    last = st.session_state.get("_last_activity")
    if not last:
        return 0
    return (datetime.now() - last).total_seconds()

def enforce_session_timeout():
    """Call once per page render while logged in. Shows a warning dialog at
    4 minutes idle, and force-logs-out + clears session at 5 minutes idle."""
    if "_last_activity" not in st.session_state:
        touch_activity()
        return

    idle = seconds_since_activity()

    if idle >= SESSION_TIMEOUT_SECONDS:
        for k in list(st.session_state.keys()):
            del st.session_state[k]
        st.session_state["_session_expired"] = True
        st.rerun()

    elif idle >= SESSION_WARNING_AT:
        remaining = int(SESSION_TIMEOUT_SECONDS - idle)
        with st.container():
            st.warning(f"⚠️ Your session will expire in **{remaining} seconds** due to inactivity.")
            wc1, wc2 = st.columns(2)
            with wc1:
                if st.button("✅ Continue Session", use_container_width=True, key="_continue_session"):
                    touch_activity()
                    st.rerun()
            with wc2:
                if st.button("🚪 Logout Now", use_container_width=True, key="_logout_now"):
                    for k in list(st.session_state.keys()):
                        del st.session_state[k]
                    st.rerun()

def render_session_countdown():
    """Live countdown shown in the sidebar — re-renders on every interaction
    (covers clicks, dropdowns, form submits, navigation, Kanban moves, etc.)."""
    idle      = seconds_since_activity()
    remaining = max(0, int(SESSION_TIMEOUT_SECONDS - idle))
    mins, secs = divmod(remaining, 60)
    color = "#dc2626" if remaining <= 60 else ("#b45309" if remaining <= 120 else "#94a3b8")
    st.markdown(
        f'<div style="text-align:center;margin-top:6px;">'
        f'<span style="font-size:9px;color:#64748b;letter-spacing:.5px;">SESSION TIMEOUT</span><br>'
        f'<span style="font-size:16px;font-weight:800;color:{color};font-family:monospace;">'
        f'{mins:02d}:{secs:02d}</span></div>',
        unsafe_allow_html=True
    )

def logged_in(): return bool(ss("email"))
def user_role(): return ss("role","")
def user_pages(): return ROLE_PAGES.get(user_role(),[])
def can(page): return page in user_pages()

def is_org_email(email: str) -> bool:
    if "@" not in email: return False
    domain = email.strip().lower().split("@")[-1]
    return domain not in BLOCKED_DOMAINS

def check_login(email, password):
    resp = get_supabase().table("users").select("*").eq("email",email.lower()).execute()
    if not resp.data: return None, "Email not found in system."
    row  = resp.data[0]
    role = row.get("role","")
    if role in PW_ROLES:
        if not password: return None, "Password required for your role."
        if not row.get("password_hash") or not check_password_hash(row["password_hash"], password):
            return None, "Incorrect password."
    return row, None

# ══════════════════════════════════════════════════════════════════════════════
#  DASHBOARD HELPERS
# ══════════════════════════════════════════════════════════════════════════════
def idea_hours(i):
    fd = i.get("feasibility_data",{}) or {}
    draft = fd.get("_draft", {}) or {}
    try:
        legacy_annual_saved = fd.get("annual_saved_hours") or fd.get("annual_saved") or fd.get("saved_hours") or i.get("annual_saved_hours")
        # Prefer explicit baseline/new process times when available: savings per occurrence
        baseline = float(fd.get("baseline_process_time") or fd.get("baseline") or draft.get("baseline_process_time") or i.get("baseline_process_time") or 0)
        newp = float(fd.get("new_process_time") or fd.get("new_process") or draft.get("new_process_time") or i.get("new_process_time") or 0)
        manual_savings = float(fd.get("manual") or fd.get("manual_effort") or fd.get("savings_per_occurrence") or i.get("manual") or 0)
        if legacy_annual_saved not in (None, "") and not (baseline or manual_savings):
            return float(legacy_annual_saved or 0)
        if baseline and baseline > newp:
            per_occurrence_savings = baseline - newp
        else:
            per_occurrence_savings = manual_savings

        freq = fd.get("freq") or fd.get("frequency") or draft.get("freq") or i.get("freq") or i.get("frequency") or "Daily"
        freq_key = str(freq).strip().lower()
        freq_lookup = {key.lower(): value for key, value in FREQ_MULT.items()}
        return per_occurrence_savings * freq_lookup.get(freq_key, 1)
    except: return 0

def idea_roi(i):
    """Return the recalculated Automation ROI percentage."""
    fd = i.get("feasibility_data",{}) or {}
    draft = fd.get("_draft", {}) or {}
    try:
        eng_ef = float(fd.get("eng") or fd.get("automation_effort") or fd.get("effort_hours") or draft.get("eng") or i.get("automation_effort") or i.get("eng") or 0)
    except:
        eng_ef = 0.0
    if not eng_ef:
        return 0.0
    annual_saved = idea_hours(i)
    return round(((annual_saved - eng_ef) / eng_ef) * 100, 2)

def kpi_card(value, label, color, sub="", icon=""):
    """Legacy small KPI card — kept for Automation Category Breakdown mini-cards."""
    st.markdown(f"""
    <div class="kpi-card" style="border-left-color:{color}">
      <div style="font-size:clamp(14px,1.4vw,18px);margin-bottom:2px;">{icon}</div>
      <div class="kpi-val" style="color:{color}">{value}</div>
      <div class="kpi-lbl">{label}</div>
      {"<div class='kpi-sub'>"+sub+"</div>" if sub else ""}
    </div>""", unsafe_allow_html=True)

# ── Premium illustrated KPI card (50/50 split: big illustration | value+trend) ──
KPI_ILLUSTRATIONS = {
    "total_ideas": """<svg class="kpi-anim-bulb" viewBox="0 0 64 64" width="100%" height="100%">
        <circle cx="32" cy="26" r="19" fill="rgba(251,191,36,.18)" opacity=".6"/>
        <circle cx="32" cy="26" r="16" fill="none" stroke="currentColor" stroke-width="3" opacity=".25"/>
        <path d="M32 10a16 16 0 0 1 9 29c-1.5 1-2 2.5-2 4v3H25v-3c0-1.5-.5-3-2-4a16 16 0 0 1 9-29z"
              fill="currentColor" opacity=".95"/>
        <rect x="25" y="48" width="14" height="4" rx="2" fill="currentColor"/>
        <rect x="27" y="54" width="10" height="3" rx="1.5" fill="currentColor" opacity=".7"/>
        <line x1="32" y1="2" x2="32" y2="7" stroke="currentColor" stroke-width="3" stroke-linecap="round"/>
        <line x1="12" y1="10" x2="16" y2="14" stroke="currentColor" stroke-width="3" stroke-linecap="round" opacity=".6"/>
        <line x1="52" y1="10" x2="48" y2="14" stroke="currentColor" stroke-width="3" stroke-linecap="round" opacity=".6"/>
    </svg>""",
    "trophy": """<svg class="kpi-anim-trophy" viewBox="0 0 64 64" width="100%" height="100%">
        <circle cx="32" cy="20" r="20" fill="rgba(251,191,36,.15)" opacity=".6"/>
        <path d="M18 10h28v14a14 14 0 0 1-28 0V10z" fill="currentColor" opacity=".95"/>
        <path d="M18 14h-6a8 8 0 0 0 8 8" fill="none" stroke="currentColor" stroke-width="3"/>
        <path d="M46 14h6a8 8 0 0 1-8 8" fill="none" stroke="currentColor" stroke-width="3"/>
        <rect x="29" y="38" width="6" height="10" fill="currentColor"/>
        <rect x="20" y="48" width="24" height="6" rx="2" fill="currentColor" opacity=".85"/>
        <rect class="kpi-shine" x="18" y="10" width="8" height="4" rx="2" fill="#fff" opacity=".7"/>
        <circle cx="32" cy="20" r="5" fill="#fff" opacity=".5"/>
    </svg>""",
    "clock": """<svg viewBox="0 0 64 64" width="100%" height="100%">
        <circle cx="32" cy="34" r="22" fill="none" stroke="currentColor" stroke-width="3.5" opacity=".9"/>
        <g class="kpi-clock-hand">
            <line x1="32" y1="34" x2="32" y2="20" stroke="currentColor" stroke-width="3.5" stroke-linecap="round"/>
        </g>
        <line x1="32" y1="34" x2="42" y2="38" stroke="currentColor" stroke-width="3.5" stroke-linecap="round"/>
        <rect x="26" y="6" width="12" height="5" rx="2.5" fill="currentColor"/>
        <circle cx="32" cy="34" r="2.5" fill="currentColor"/>
    </svg>""",
    "growth": """<svg class="kpi-anim-growth" viewBox="0 0 64 64" width="100%" height="100%">
        <polyline class="kpi-growth-line" points="8,48 22,34 32,42 56,14" fill="none" stroke="currentColor" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>
        <polygon points="56,14 56,24 46,14" fill="currentColor"/>
        <rect x="8" y="50" width="48" height="3" rx="1.5" fill="currentColor" opacity=".3"/>
        <circle cx="22" cy="34" r="3" fill="currentColor"/>
        <circle cx="32" cy="42" r="3" fill="currentColor"/>
    </svg>""",
    "robot_arm": """<svg viewBox="0 0 64 64" width="100%" height="100%">
        <rect x="10" y="46" width="44" height="8" rx="2" fill="currentColor" opacity=".85"/>
        <rect x="28" y="30" width="8" height="18" rx="2" fill="currentColor"/>
        <circle cx="32" cy="26" r="7" fill="currentColor" opacity=".9"/>
        <rect x="32" y="16" width="18" height="6" rx="3" fill="currentColor" transform="rotate(-25 32 19)"/>
        <circle cx="48" cy="10" r="4" fill="currentColor" opacity=".75"/>
    </svg>""",
    "ai_robot": """<svg viewBox="0 0 64 64" width="100%" height="100%">
        <rect x="18" y="18" width="28" height="24" rx="6" fill="currentColor" opacity=".9"/>
        <circle cx="27" cy="29" r="3" fill="#fff"/>
        <circle cx="37" cy="29" r="3" fill="#fff"/>
        <rect x="26" y="36" width="12" height="2.5" rx="1.25" fill="#fff" opacity=".8"/>
        <line x1="32" y1="18" x2="32" y2="10" stroke="currentColor" stroke-width="3"/>
        <circle cx="32" cy="7" r="3.5" fill="currentColor"/>
        <rect x="10" y="44" width="44" height="6" rx="3" fill="currentColor" opacity=".6"/>
        <rect x="6" y="24" width="5" height="12" rx="2.5" fill="currentColor" opacity=".7"/>
        <rect x="53" y="24" width="5" height="12" rx="2.5" fill="currentColor" opacity=".7"/>
    </svg>""",
    "folder": """<svg viewBox="0 0 64 64" width="100%" height="100%">
        <path d="M8 18a4 4 0 0 1 4-4h12l5 6h23a4 4 0 0 1 4 4v24a4 4 0 0 1-4 4H12a4 4 0 0 1-4-4V18z"
              fill="currentColor" opacity=".9"/>
        <path d="M8 24h48v22a4 4 0 0 1-4 4H12a4 4 0 0 1-4-4V24z" fill="currentColor"/>
    </svg>""",
}

def _premium_kpi_html(value, label, color, color2="", sub="", illustration="total_ideas",
                      trend=None, count=None, count_format="plain", spark="", uid=""):
    """Return the premium KPI card HTML string.

    `color` / `color2` define the gradient accent bar & icon-container glow.
    `count` / `count_format` enable the animated count-up (JS reads data-count).
    `spark` is an SVG path drawn as a mini sparkline in the card's bottom-right.
    Used by `premium_kpi_card` (st.markdown) and `_render_kpi_row` (iframe)."""
    trend_html = ""
    if trend is not None:
        up = trend >= 0
        tcol = "#059669" if up else "#dc2626"
        arrow = "▲" if up else "▼"
        trend_html = f'<div style="font-size:11px;font-weight:700;color:{tcol};margin-top:2px;">{arrow} {abs(trend):.1f}%</div>'
    svg = KPI_ILLUSTRATIONS.get(illustration, KPI_ILLUSTRATIONS["total_ideas"])
    g2 = color2 if color2 else color
    count_attr = f' data-count="{count}" data-format="{count_format}"' if count is not None else ""
    spark_svg = ""
    if spark:
        spark_id = f"spark{uid}"
        spark_svg = f'''
        <svg class="kpi-spark" viewBox="0 0 100 28" preserveAspectRatio="none" aria-hidden="true">
          <defs>
            <linearGradient id="{spark_id}" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stop-color="{g2}" stop-opacity=".32"/>
              <stop offset="100%" stop-color="{g2}" stop-opacity="0"/>
            </linearGradient>
          </defs>
          <path d="{spark}" fill="none" stroke="{g2}" stroke-width="1.5" stroke-linecap="round" opacity=".85"/>
          <path d="{spark} L100,28 L0,28 Z" fill="url(#{spark_id})"/>
        </svg>'''
    return f"""
    <div class="kpi-card-v2" style="--kpi-g1:{color};--kpi-g2:{g2};">
      <div class="kpi-sweep"></div>
      <div class="kpi-v2-illust">{svg}</div>
      <div class="kpi-v2-content">
        <div class="kpi-v2-value" style="color:{g2};"{count_attr}>{value}</div>
        <div class="kpi-v2-label">{label}</div>
        {f'<div class="kpi-v2-sub">{sub}</div>' if sub else ''}
        {trend_html}
      </div>
      {spark_svg}
    </div>"""


def premium_kpi_card(value, label, color, color2="", sub="", illustration="total_ideas", trend=None):
    """Premium glassmorphism KPI card — single-row horizontal layout.
    `color` / `color2` define the gradient accent line & icon container glow."""
    st.markdown(_premium_kpi_html(value, label, color, color2, sub, illustration, trend),
                unsafe_allow_html=True)


def _render_kpi_row(total, completed, completed_pct, cust_hrs, int_hrs, cust_roi, int_roi):
    """Render the 4 KPI cards as a single self-contained HTML iframe component.

    Streamlit's st.markdown does not execute <script>, so the animated counters
    (JS) run inside a st.components.v1.html iframe. The component also carries
    its own CSS so the gradient accent bars, sparklines, glass sweep and hover
    focus effects all apply inside the isolated iframe document. The cards stay
    in ONE horizontal row (flex) and never change card height / layout."""
    cards_html = (
        '<div class="kpi-row">'
        + _premium_kpi_html(total, "Total Ideas", "#f59e0b", "#fbbf24",
                            "All registered ideas", "total_ideas",
                            count=total, count_format="plain", uid="a",
                            spark="M0,22 C12,20 18,14 26,16 C34,18 40,8 50,10 C60,12 66,6 74,8 C82,10 90,4 100,6")
        + _premium_kpi_html(completed, "Completed", "#10b981", "#34d399",
                            f"{completed_pct}% completion", "trophy",
                            count=completed, count_format="plain", uid="b",
                            spark="M0,24 C10,22 16,16 24,18 C32,20 38,12 48,14 C58,16 64,10 74,12 C82,13 90,8 100,9")
        + _premium_kpi_html(f"{cust_hrs+int_hrs:,.0f}", "Saved Hours",
                            "#14b8a6", "#2dd4bf", "Hours saved per year", "clock",
                            count=cust_hrs+int_hrs, count_format="comma", uid="c",
                            spark="M0,20 C10,18 16,22 26,18 C36,14 44,16 54,12 C64,8 72,10 82,7 C90,5 96,6 100,4")
        + _premium_kpi_html(f"{cust_roi+int_roi:,.2f}%", "Saved ROI", "#c2410c", "#f97316",
                            "Return on investment", "growth",
                            count=cust_roi+int_roi, count_format="percent", uid="d",
                            spark="M0,26 C10,24 18,20 28,22 C38,24 46,16 56,18 C66,20 74,12 84,14 C92,15 97,10 100,8")
        + '</div>'
    )
    css = """
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
    *{margin:0;padding:0;box-sizing:border-box;}
    .kpi-wrap{width:100%;font-family:'Inter',sans-serif;}
    .kpi-row{display:flex;gap:14px;width:100%;}

    /* ── Premium Glassmorphism card (Microsoft Fabric / Power BI / Vision Pro) ── */
    .kpi-card-v2{
      position:relative;flex:1;min-width:0;display:flex;align-items:center;gap:12px;
      background:rgba(255,255,255,.15);
      backdrop-filter:blur(16px) saturate(180%);
      -webkit-backdrop-filter:blur(16px) saturate(180%);
      border-radius:22px;padding:14px 16px;min-height:92px;
      border:1px solid rgba(255,255,255,.25);
      box-shadow:0 8px 32px rgba(0,0,0,.15),inset 0 1px 0 rgba(255,255,255,.6);
      transition:transform .3s ease,box-shadow .3s ease,border-color .3s ease,background .3s ease,opacity .3s ease;
      overflow:hidden;
    }
    /* gradient top accent bar (5px, full width, rounded, color-matched glow) */
    .kpi-card-v2::before{
      content:"";position:absolute;top:0;left:0;right:0;height:5px;
      background:linear-gradient(90deg,var(--kpi-g1,#F59E0B),var(--kpi-g2,#FBBF24));
      border-radius:22px 22px 0 0;
      box-shadow:0 0 8px var(--kpi-g2,#FBBF24);
      z-index:3;
    }
    /* top light reflection */
    .kpi-card-v2::after{
      content:"";position:absolute;top:0;left:0;right:0;height:45%;
      background:linear-gradient(180deg,rgba(255,255,255,.42),rgba(255,255,255,0));
      border-radius:22px 22px 0 0;pointer-events:none;
    }

    /* ── 1. Total Ideas — bulb ON/OFF glow (2s, ease-in-out) ─────────────── */
    @keyframes kpiBulbGlow{
      0%,100%{opacity:.55;filter:drop-shadow(0 0 2px rgba(251,191,36,.35));}
      50%{opacity:1;filter:drop-shadow(0 0 9px rgba(251,191,36,.85));}
    }
    .kpi-anim-bulb{animation:kpiBulbGlow 2s ease-in-out infinite;}

    /* ── 2. Completed — trophy golden glow (3s) + shine sweep ────────────── */
    @keyframes kpiTrophyGlow{
      0%,100%{opacity:.7;filter:drop-shadow(0 0 3px rgba(251,191,36,.35));}
      50%{opacity:1;filter:drop-shadow(0 0 11px rgba(251,191,36,.85));}
    }
    .kpi-anim-trophy{animation:kpiTrophyGlow 3s ease-in-out infinite;}
    @keyframes kpiShineSweep{
      0%{transform:translateX(-22px);opacity:0;}
      15%{opacity:.7;}
      55%{transform:translateX(22px);opacity:0;}
      100%{transform:translateX(22px);opacity:0;}
    }
    .kpi-shine{animation:kpiShineSweep 3s ease-in-out infinite;}

    /* ── 3. Hours Saved — clock minute hand continuous rotation ──────────── */
    @keyframes kpiClockSpin{
      from{transform:rotate(0deg);}
      to{transform:rotate(360deg);}
    }
    .kpi-clock-hand{transform-origin:32px 34px;animation:kpiClockSpin 12s linear infinite;}

    /* ── 4. ROI — growth arrow rises + line pulses (1.5s) ────────────────── */
    @keyframes kpiGrowthRise{
      0%,100%{transform:translateY(0);}
      50%{transform:translateY(-3px);}
    }
    .kpi-anim-growth{animation:kpiGrowthRise 1.5s ease-in-out infinite;}
    @keyframes kpiGrowthPulse{
      0%,100%{opacity:.45;}
      50%{opacity:1;}
    }
    .kpi-growth-line{animation:kpiGrowthPulse 1.5s ease-in-out infinite;}

    /* ── glass reflection sweep — every 8s, GPU transform, elegant ──────── */
    .kpi-sweep{
      position:absolute;top:0;left:0;width:38%;height:100%;
      background:linear-gradient(105deg,transparent,rgba(255,255,255,.22),transparent);
      transform:translateX(-160%) skewX(-18deg);
      animation:kpiSweep 8s ease-in-out infinite;
      pointer-events:none;z-index:2;will-change:transform;
    }
    @keyframes kpiSweep{
      0%{transform:translateX(-160%) skewX(-18deg);opacity:0;}
      10%{opacity:1;}
      45%{transform:translateX(340%) skewX(-18deg);opacity:0;}
      100%{transform:translateX(340%) skewX(-18deg);opacity:0;}
    }
    .kpi-v2-illust{
      flex:0 0 auto;width:52px;height:52px;border-radius:16px;
      display:flex;align-items:center;justify-content:center;
      background:color-mix(in srgb,var(--kpi-g2,#FBBF24) 18%,transparent);
      box-shadow:0 4px 14px color-mix(in srgb,var(--kpi-g2,#FBBF24) 35%,transparent);
      color:var(--kpi-g2,#FBBF24);
      transition:transform .3s ease,box-shadow .3s ease;
    }
    .kpi-v2-content{flex:1;min-width:0;position:relative;z-index:1;}
    .kpi-v2-value{font-size:clamp(24px,2.4vw,32px);font-weight:800;line-height:1.1;}
    .kpi-v2-label{font-size:clamp(9px,0.85vw,11px);color:#475569;font-weight:700;margin-top:2px;letter-spacing:.2px;}
    .kpi-v2-sub{font-size:clamp(8px,0.7vw,9.5px);color:#7c8aa0;margin-top:3px;line-height:1.4;}
    /* mini sparkline — bottom-right, low visual weight, no axes/labels */
    .kpi-spark{position:absolute;right:10px;bottom:8px;width:64px;height:24px;pointer-events:none;z-index:1;opacity:.6;transition:opacity .3s ease;}

    /* ── hover focus: dim non-hovered siblings slightly, lift + brighten ── */
    .kpi-row:hover .kpi-card-v2{opacity:.92;}
    .kpi-row:hover .kpi-card-v2:hover{opacity:1;}
    .kpi-card-v2:hover{
      transform:translateY(-4px);
      box-shadow:0 18px 48px rgba(0,0,0,.22),inset 0 1px 0 rgba(255,255,255,.7);
      border-color:rgba(255,255,255,.55);
      background:rgba(255,255,255,.28);
      backdrop-filter:blur(20px) saturate(200%);
    }
    .kpi-card-v2:hover .kpi-v2-illust{
      transform:scale(1.06);
      box-shadow:0 6px 22px color-mix(in srgb,var(--kpi-g2,#FBBF24) 60%,transparent);
    }
    .kpi-card-v2:hover .kpi-spark{opacity:.9;}
    """
    js = """
    (function(){
      function easeOutCubic(t){return 1-Math.pow(1-t,3);}
      function fmt(n,f){
        if(f==='comma')return Math.round(n).toLocaleString('en-US');
        if(f==='decimal')return n.toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2});
        if(f==='percent')return n.toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2})+'%';
        return Math.round(n).toString();
      }
      document.querySelectorAll('.kpi-v2-value[data-count]').forEach(function(el){
        var target=parseFloat(el.getAttribute('data-count'));
        var f=el.getAttribute('data-format')||'plain';
        var dur=1800,start=null;
        function step(ts){
          if(!start)start=ts;
          var p=Math.min((ts-start)/dur,1);
          el.textContent=fmt(target*easeOutCubic(p),f);
          if(p<1)requestAnimationFrame(step);
        }
        requestAnimationFrame(step);
      });
    })();
    """
    st.components.v1.html(
        f"<div class='kpi-wrap'><style>{css}</style>{cards_html}<script>{js}</script></div>",
        height=132, scrolling=False
    )

# ── Robotic arm SVG (Automation panel) — arm rotates/points per category idx
def cnt_cat_status(cat, st_, ideas):
    return len([i for i in ideas if i.get("category")==cat and i.get("status")==st_])

def cnt_cat_wip(ideas, cat):
    return len([i for i in ideas if i.get("category")==cat and i.get("status") in ("WIP","UAT")])

CATEGORY_ICONS = {
    "Automation-Personal Productivity":     "⚙️",
    "Automation-Process Improvement":       "🔧",
    "Automation-Defined Product and Sales": "📦",
    #"Automation-Quality Enhancement":       "✅",
    "AI-Personal Productivity":             "🧠",
    "AI-Process Improvement":               "🔄",
    "AI-Defined Product and Sales":         "📊",
}

def render_category_panel(panel_title, panel_icon, categories, ideas, state_key, accent_color):
    """Simple, easy-to-read panel: small icon top-left, category list with
    counts, and an insight card (Total/Completed/WIP/UAT/Hours/ROI/Success%)
    for whichever category is selected. No animated character — plain and
    clear."""
    if state_key not in st.session_state:
        st.session_state[state_key] = categories[0]
    selected = st.session_state[state_key]
    if selected not in categories:
        selected = categories[0]
        st.session_state[state_key] = selected

    st.markdown(f"""
    <div class="glass-panel">
      <div class="glass-panel-title" style="color:{accent_color};">{panel_icon} {panel_title}</div>
    """, unsafe_allow_html=True)

    for cat in categories:
        is_sel = (cat == selected)
        color  = AUTO_CAT_COLORS.get(cat, accent_color)
        cat_icon  = CATEGORY_ICONS.get(cat, "•")
        cnt_total = len([i for i in ideas if i.get("automation_category")==cat])
        if st.button(
            f"{cat_icon}  {cat.split('-',1)[-1]}   ({cnt_total}) {'●' if is_sel else ''}",
            key=f"{state_key}_btn_{cat}",
            use_container_width=True,
        ):
            st.session_state[state_key] = cat
            touch_activity()
            st.rerun()

    # ── Insight card for selected category — icon left, details right ─────
    cat = selected
    color = AUTO_CAT_COLORS.get(cat, accent_color)
    cat_icon    = CATEGORY_ICONS.get(cat, "•")
    total_c     = len([i for i in ideas if i.get("automation_category")==cat])
    completed_c = len([i for i in ideas if i.get("automation_category")==cat and i.get("status")=="Completed"])
    wip_c       = len([i for i in ideas if i.get("automation_category")==cat and i.get("status")=="WIP"])
    uat_c       = len([i for i in ideas if i.get("automation_category")==cat and i.get("status")=="UAT"])
    hours_c     = round(sum(idea_hours(i) for i in ideas if i.get("automation_category")==cat), 1)
    roi_c       = round(sum(idea_roi(i) for i in ideas if i.get("automation_category")==cat), 1)
    success_pct = round(completed_c/total_c*100, 1) if total_c else 0.0

    st.markdown(f"""
      <div class="cat-insight-card" style="border-left:4px solid {color};display:flex;gap:14px;align-items:flex-start;">
        <div style="flex:0 0 auto;font-size:34px;line-height:1;padding-top:2px;">{cat_icon}</div>
        <div style="flex:1;min-width:0;">
          <div style="font-size:clamp(11px,1vw,13px);font-weight:700;color:{color};margin-bottom:6px;">
            {cat}
          </div>
          <div class="cat-insight-grid">
            <div class="cat-insight-stat"><div class="v" style="color:{color};">{total_c}</div><div class="l">TOTAL</div></div>
            <div class="cat-insight-stat"><div class="v" style="color:#059669;">{completed_c}</div><div class="l">COMPLETED</div></div>
            <div class="cat-insight-stat"><div class="v" style="color:#0d9488;">{wip_c}</div><div class="l">WIP</div></div>
            <div class="cat-insight-stat"><div class="v" style="color:#0ea5e9;">{uat_c}</div><div class="l">UAT</div></div>
          </div>
          <div class="cat-insight-grid" style="margin-top:10px;">
            <div class="cat-insight-stat"><div class="v" style="color:#7c3aed;">{hours_c:,.0f}</div><div class="l">HRS SAVED</div></div>
            <div class="cat-insight-stat"><div class="v" style="color:#b45309;">{roi_c:,.2f}%</div><div class="l">ROI</div></div>
            <div class="cat-insight-stat" style="grid-column:span 2;"><div class="v" style="color:{color};">{success_pct}%</div><div class="l">SUCCESS RATE</div></div>
          </div>
        </div>
      </div>
    </div>""", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
#  KANBAN: NATIVE STREAMLIT COLUMN + EXPANDER BOARD  (with Parent/Child links)
#  Nesting a card inside another (parent/child) is done via real drag-and-drop,
#  powered by the streamlit-sortables component (pip install streamlit-sortables).
#  Dropping a card into another card's box tags it (parent_id) as that card's
#  child. Nesting is one level deep and scoped to a single status lane — a
#  card that already has children becomes a drop target (its box) rather than
#  a draggable item itself, so grandchildren can't be created.
# ══════════════════════════════════════════════════════════════════════════════
def _children_of(parent_id, all_ideas):
    return [i for i in all_ideas if i.get("parent_id") == parent_id]

def _parent_summary(parent, all_ideas):
    kids = _children_of(parent["id"], all_ideas)
    if not kids:
        return None
    n = len(kids)
    done = len([k for k in kids if k.get("status")=="Completed"])
    pct  = round(done/n*100, 1) if n else 0
    roi  = round(sum(idea_roi(k) for k in kids), 1)
    hrs  = round(sum(idea_hours(k) for k in kids), 1)
    return {"children": n, "completion_pct": pct, "roi": roi, "hours": hrs}

def render_kanban_board(ideas):
    engineers = [
        u["email"] for u in get_users()
        if u.get("role") == "automation engineer" and u.get("email")
    ]
    cols = st.columns(len(STATUSES))
    for col, status in zip(cols, STATUSES):
        color = STATUS_COLORS.get(status,"#888")
        icon  = STATUS_ICONS.get(status,"")
        count = len([i for i in ideas if i.get("status")==status])
        col.markdown(
            f'<div style="background:{color};color:#fff;border-radius:8px;'
            f'padding:6px 10px;text-align:center;font-size:clamp(10px,0.9vw,12px);font-weight:700;'
            f'margin-bottom:6px;">{icon} {status} &nbsp;'
            f'<span style="background:rgba(255,255,255,0.25);border-radius:10px;'
            f'padding:1px 7px;">{count}</span></div>',
            unsafe_allow_html=True,
        )

    id_to_idea = {i["id"]: i for i in ideas}

    cols = st.columns(len(STATUSES))
    for col, status in zip(cols, STATUSES):
        color  = STATUS_COLORS.get(status,"#888")
        bucket = [i for i in ideas if i.get("status")==status]
        bucket_ids = {i["id"] for i in bucket}
        with col:
            if not bucket:
                st.caption("_Empty_")
            top_level = [i for i in bucket if not i.get("parent_id") or i.get("parent_id") not in bucket_ids]
            for idea in top_level:
                _render_kanban_card(idea, status, color, ideas, id_to_idea, engineers, depth=0)
                for child in _children_of(idea["id"], bucket):
                    _render_kanban_card(child, status, color, ideas, id_to_idea, engineers, depth=1)

    _render_kanban_nesting_ui(ideas)

def _render_kanban_card(idea, status, color, all_ideas, id_to_idea, engineers, depth=0):
    proj     = idea.get("project") or "-"
    delivery = idea.get("delivery_date") or ""
    hold     = idea.get("hold_reason") or ""
    name     = idea.get("name") or "-"
    eng_name = engineers_display(idea)
    # Simple label: "Child Card" prefix for nested cards, card icon for top-level
    label_prefix = "↳ 📦 Child Card — " if depth > 0 else "📄 "
    label = label_prefix + (idea.get("idea_name") or "No Name")

    with st.expander(label, expanded=False):
        parent_name = ""
        if depth > 0 and idea.get("parent_id") in id_to_idea:
            parent_name = id_to_idea[idea["parent_id"]].get("idea_name","") or "Untitled"
        st.markdown(
            f'<div style="border-left:3px solid {color};padding-left:8px;margin-bottom:6px;">'
            f'<span style="font-size:clamp(9px,0.85vw,11px);color:#64748b;">📌 {proj}</span><br>'
            f'<span style="font-size:clamp(9px,0.85vw,11px);color:#64748b;">👤 {name}</span><br>'
            f'<span style="font-size:clamp(9px,0.85vw,11px);color:#64748b;">👷 {eng_name}</span>'
            +(f'<br><span style="font-size:clamp(9px,0.85vw,11px);color:#7c3aed;">🔗 Child of: {parent_name}</span>' if parent_name else "")
            +(f'<br><span style="font-size:clamp(8px,0.75vw,10px);color:#0369a1;">📅 {delivery}</span>' if delivery else "")
            +(f'<br><span style="font-size:clamp(8px,0.75vw,10px);color:#b45309;">⏸ {hold[:30]}</span>' if hold else "")
            +f'</div>', unsafe_allow_html=True,
        )

        summary = _parent_summary(idea, all_ideas) if depth == 0 else None
        if summary:
            st.markdown(
                f'<div style="font-size:10px;color:#64748b;margin-bottom:6px;">'
                f'🧩 {summary["children"]} child card(s) · {summary["completion_pct"]}% complete · '
                f'ROI {summary["roi"]:,.2f}% · {summary["hours"]:,.0f} hrs saved</div>',
                unsafe_allow_html=True,
            )

        # ── Status move ────────────────────────────────────────────────────
        new_status = st.selectbox("Move to", STATUSES,
                                  index=STATUSES.index(status),
                                  key=f"kanban_sel_{idea['id']}",
                                  label_visibility="collapsed")
        hold_input = ""
        if new_status == "Hold/Park":
            hold_input = st.text_input("Reason *", key=f"kanban_hold_{idea['id']}", placeholder="Hold reason…")
        if st.button("Update", key=f"kanban_btn_{idea['id']}", use_container_width=True):
            if new_status == "Hold/Park" and not hold_input:
                st.error("Enter a hold reason.")
            else:
                upd = {"status": new_status}
                if new_status == "Completed":
                    upd["completion_date"] = datetime.now().strftime("%Y-%m-%d %H:%M")
                upd["hold_reason"] = hold_input if new_status == "Hold/Park" else ""
                update_idea(idea["id"], upd)
                touch_activity()
                st.rerun()

        if depth > 0:
            if st.button("↩ Remove from parent card", key=f"kanban_unnest_{idea['id']}", use_container_width=True):
                update_idea(idea["id"], {"parent_id": ""})
                touch_activity()
                st.rerun()

        st.divider()
        save_engineer_assignments(idea, engineers, "kanban")

def _render_kanban_nesting_ui(ideas):
    """Real drag-and-drop: drag a card into another card's box to tag it as
    that card's child (parent_id). Drag it into "Top-Level" to un-nest it."""
    st.markdown("---")
    with st.expander("🧩 Nest Cards — Drag & Drop", expanded=False):
        st.caption(
            "Pick a status lane, then drag a card into another card's box to "
            "tag it as that card's **child card**. Drag it back into "
            "**Top-Level** to un-nest it."
        )
        status = st.selectbox("Lane", STATUSES, key="kanban_nest_status")
        bucket = [i for i in ideas if i.get("status") == status]
        bucket_ids = {i["id"] for i in bucket}
        id_to_idea = {i["id"]: i for i in bucket}

        if len(bucket) < 2:
            st.caption("_Need at least 2 cards in this lane to nest one inside another._")
            return

        top_level = [i for i in bucket if not i.get("parent_id") or i.get("parent_id") not in bucket_ids]
        parents_with_kids = {p["id"] for p in top_level if _children_of(p["id"], bucket)}
        draggable = [i for i in bucket if i["id"] not in parents_with_kids]

        def _label(i):
            nm = (i.get("idea_name") or "No Name")[:28]
            return f"{nm} · {i['id'][:6]}"

        label_to_id = {_label(i): i["id"] for i in draggable}

        containers = [{
            "header": "🗂️ Top-Level (drag here to un-nest)",
            "items": [_label(i) for i in draggable
                      if not i.get("parent_id") or i.get("parent_id") not in bucket_ids],
        }]
        header_to_parent = {containers[0]["header"]: None}
        for parent in top_level:
            header = f"📦 Inside: {(parent.get('idea_name') or 'No Name')[:24]} · {parent['id'][:6]}"
            header_to_parent[header] = parent["id"]
            containers.append({
                "header": header,
                "items": [_label(k) for k in _children_of(parent["id"], bucket)],
            })

        result = sort_items(containers, multi_containers=True, direction="vertical",
                             key=f"kanban_sort_{status}")

        changed = False
        for c in result:
            new_parent = header_to_parent.get(c["header"])
            for label in c["items"]:
                idea_id = label_to_id.get(label)
                if not idea_id:
                    continue
                target = new_parent or ""
                if idea_id == target:
                    continue  # dropped a card into its own box — ignore
                current = (id_to_idea.get(idea_id) or {}).get("parent_id") or ""
                if current != target:
                    update_idea(idea_id, {"parent_id": target})
                    changed = True
        if changed:
            touch_activity()
            st.rerun()

# ══════════════════════════════════════════════════════════════════════════════
#  PAGE: LOGIN
# ══════════════════════════════════════════════════════════════════════════════
def page_login():
    t = THEMES.get(ss("theme","ALTEN Red & Blue"), THEMES["ALTEN Red & Blue"])
    surface = "#CACDE3"

    if ss("_session_expired"):
        st.warning("⚠️ Session expired due to 5 minutes of inactivity. Please login again.")
        st.session_state.pop("_session_expired", None)

    _, mid, _ = st.columns([1, 1.6, 1])
    with mid:
        st.markdown(f"""
        <div style="background:{surface};border-radius:16px;padding:32px 36px;
             box-shadow:0 8px 32px rgba(0,0,0,.13);border:1px solid rgba(200,200,200,.2);
             margin-top:20px;">
          <div style="display:flex;align-items:center;justify-content:center;gap:10px;margin-bottom:6px;">
              <img src="{ALTEN_LOGO_URL}" style="height:72px;object-fit:contain;" alt="ALTEN"/>
              <span style="font-size:clamp(20px,2vw,26px);font-weight:900; color:#000; letter-spacing:1px;"> TURBO DRIVE</span>
          </div>
          <div style="text-align:center;color:#64748b;font-size:clamp(11px,1vw,13px);margin-bottom:2px;">
            Ideation &amp; Automation Workflow Manager
          </div>
        </div>""", unsafe_allow_html=True)

        with st.form("login_form", clear_on_submit=False):
            email    = st.text_input("📧 Email (Username)", placeholder="you@company.com")
            password = st.text_input("🔒 Password", type="password",
                                     placeholder="Required for Admin / PL / Engineer roles")
            submitted = st.form_submit_button("🚀 Login", use_container_width=True)
            if submitted:
                if not email:
                    st.error("Please enter your email.")
                else:
                    row, err = check_login(email.strip(), password.strip())
                    if err:
                        st.error(f"🚫 {err}")
                    elif not ROLE_PAGES.get(row["role"]):
                        st.error("No pages configured for your role.")
                    else:
                        st.session_state["email"] = row["email"]
                        st.session_state["role"]  = row["role"]
                        st.session_state["name"]  = row["email"].split("@")[0].replace("."," ").title()
                        st.success("Welcome!")
                        st.rerun()

        col1, col2 = st.columns(2, gap="small")
        with col1:
            if st.button("🔑 Reset Credentials", use_container_width=True):
                st.session_state["_page_override"] = "reset_credentials"; st.rerun()
        with col2:
            if st.button("📝 Register", use_container_width=True):
                st.session_state["_page_override"] = "register"; st.rerun()

        st.markdown(
            f'<p style="font-size:clamp(9px,0.8vw,10px);text-align:center;color:#94a3b8;margin-top:6px;">'
            f'For queries: <a href="mailto:{SUPPORT_EMAIL}" style="color:#00AEEF;">'
            f'{SUPPORT_NAME} — {SUPPORT_EMAIL}</a></p>',
            unsafe_allow_html=True
        )
    render_copyright()

# ══════════════════════════════════════════════════════════════════════════════
#  PAGE: REGISTER
# ══════════════════════════════════════════════════════════════════════════════
def page_register():
    page_header("Create Account")
    st.caption("Only **organisational email addresses** are accepted (free providers like Gmail, Yahoo, Hotmail, Rediff are not allowed). Self-registered users get **Submit Idea** access; an Admin can upgrade your role.")
    with st.form("reg_form"):
        name  = st.text_input("Full Name")
        email = st.text_input("Work Email", placeholder="you@company.com")
        pw    = st.text_input("Password", type="password")
        cpw   = st.text_input("Confirm Password", type="password")
        if st.form_submit_button("🚀 Create Account", use_container_width=True):
            if not all([name,email,pw,cpw]):
                st.error("All fields are required.")
            elif not is_org_email(email.strip()):
                st.error("🚫 Free-mail providers (Gmail, Yahoo, Hotmail, Rediff, etc.) are not allowed. Please use your organisational email.")
            elif pw != cpw:
                st.error("Passwords do not match.")
            elif len(pw)< 4:
                st.error("Password must be at least 4 characters.")
            else:
                resp = get_supabase().table("users").select("email").eq("email",email.lower()).execute()
                if resp.data:
                    st.error("This email is already registered — please log in.")
                else:
                    get_supabase().table("users").insert({
                        "email":email.lower(),"role":"normal user","password_hash":generate_password_hash(pw),
                        "manual_type":"Self-Registered"
                    }).execute()
                    st.success("✅ Registered! You can now log in.")
    if st.button("← Back to Login"):
        st.session_state.pop("_page_override",None); st.rerun()
    render_copyright()

# ══════════════════════════════════════════════════════════════════════════════
#  PAGE: RESET CREDENTIALS  (replaces the old single "Change Password" page)
# ══════════════════════════════════════════════════════════════════════════════
def page_reset_credentials():
    page_header("Reset Credentials 🔑")
    choice = ss("_reset_credentials_choice")

    # ── Step 1: choose what to reset ───────────────────────────────────────
    if not choice:
        st.caption("Choose what you'd like to reset.")
        c1, c2 = st.columns(2)
        with c1:
            if st.button("🔒 Reset Password", use_container_width=True):
                st.session_state["_reset_credentials_choice"] = "password"; st.rerun()
        with c2:
            if st.button("📧 Reset Email ID", use_container_width=True):
                st.session_state["_reset_credentials_choice"] = "email"; st.rerun()
        if st.button("← Back to Login"):
            st.session_state.pop("_page_override",None); st.rerun()
        render_copyright(); return

    # ── Step 2a: Reset Password — just the new password ────────────────────
    if choice == "password":
        st.markdown("##### Reset Password")
        prefill = ss("email","")
        with st.form("reset_pw_form"):
            email  = st.text_input("Email", value=prefill, disabled=bool(prefill))
            new_pw = st.text_input("New Password", type="password")
            bcol1, bcol2 = st.columns(2)
            with bcol1:
                submit_clicked = st.form_submit_button("Submit", use_container_width=True)
            with bcol2:
                cancel_clicked = st.form_submit_button("Cancel", use_container_width=True)

        if cancel_clicked:
            st.session_state.pop("_reset_credentials_choice", None); st.rerun()

        if submit_clicked:
            if not email or not new_pw:
                st.error("Email and New Password are required.")
            elif len(new_pw) < 4:
                st.error("Password must be at least 4 characters.")
            else:
                resp = get_supabase().table("users").select("email").eq("email", email.lower()).execute()
                if not resp.data:
                    st.error("Email not found.")
                else:
                    set_password(email.lower(), new_pw)
                    st.success("✅ Password reset successfully.")

    # ── Step 2b: Reset Email ID — old email must match, new must be free ───
    elif choice == "email":
        st.markdown("##### Reset Email ID")
        prefill_old = ss("email","")
        with st.form("reset_email_form"):
            old_email = st.text_input("Old Email ID", value=prefill_old, disabled=bool(prefill_old))
            new_email = st.text_input("New Email ID", placeholder="you@company.com")
            bcol1, bcol2 = st.columns(2)
            with bcol1:
                submit_clicked = st.form_submit_button("Submit", use_container_width=True)
            with bcol2:
                cancel_clicked = st.form_submit_button("Cancel", use_container_width=True)

        if cancel_clicked:
            st.session_state.pop("_reset_credentials_choice", None); st.rerun()

        if submit_clicked:
            if not old_email or not new_email:
                st.error("Both Old and New Email ID are required.")
            elif not is_email(new_email.strip()):
                st.error("Please enter a valid New Email ID.")
            else:
                resp = get_supabase().table("users").select("email").eq("email", old_email.strip().lower()).execute()
                if not resp.data:
                    st.error("🚫 Old Email ID does not match any registered account.")
                else:
                    dup = get_supabase().table("users").select("email").eq("email", new_email.strip().lower()).execute()
                    if dup.data:
                        st.error("This email is already registered.")
                    else:
                        update_user_email(old_email.strip(), new_email.strip())
                        # Keep the current session valid if a logged-in user just
                        # renamed their own account.
                        if ss("email","").lower() == old_email.strip().lower():
                            st.session_state["email"] = new_email.strip().lower()
                            st.session_state["name"]  = new_email.strip().split("@")[0].replace("."," ").title()
                        st.success("✅ Email ID updated successfully.")

    st.write("")
    if st.button("← Back to Reset Options"):
        st.session_state.pop("_reset_credentials_choice", None); st.rerun()
    render_copyright()

# ══════════════════════════════════════════════════════════════════════════════
#  PAGE: SUBMIT IDEA
# ══════════════════════════════════════════════════════════════════════════════
def page_submit():
    page_header("Submit New Idea 💡")
    users     = get_users()
    pl_emails = [u["email"] for u in users if u["role"] in ("pl/spl","automation pl","super user")]

    otp_rows    = get_otp_list()
    otp_lookup  = {r.get("otp",""): r for r in otp_rows if r.get("otp")}
    otp_options = [""] + sorted(otp_lookup.keys())

    if not otp_lookup:
        st.warning("⚠️ No OTP entries configured yet — ask an Admin to add them under **OTP List**.")

    name      = st.text_input("Your Full Name", value=ss("name",""))
    sub_email = st.text_input("Your Email", value=ss("email",""))
    idea_name = st.text_input("Idea Name *", placeholder="Short title for the idea")
    idea_desc = st.text_area("Idea Description *", placeholder="Describe the automation idea in detail")

    SHAREPOINT_ATTACH_URL = ("https://altengroup.sharepoint.com/:f:/r/sites/Rolls-RoyceGlobalEfS/Production/25.%20EFS%20Continuous%20Improvements/Turbo%20Drive?csf=1&web=1&e=a63ybE")
    st.markdown("**Attachments (optional) please rename your file with the idea name**")
    st.markdown(f"""
    <a href="{SHAREPOINT_ATTACH_URL}" target="_blank" rel="noopener noreferrer"
       style="display:inline-flex;align-items:center;gap:8px;border:1px solid #94a3b8;
              border-radius:8px;padding:8px 16px;text-decoration:none;color:#1e293b;
              font-size:13px;font-weight:600;background:rgba(148,163,184,.06);">
        📎 Browse SharePoint Folder
    </a>
    """, unsafe_allow_html=True)

    sel_otp = st.selectbox(
        "OTP *", otp_options, key="submit_otp_select",
        help="Select the OTP to auto-fill Project Name, Business Unit, PD and SPL/PL below.",
    )
    otp_row = otp_lookup.get(sel_otp, {})

    with st.form("submit_form", clear_on_submit=True):
        ac1, ac2 = st.columns(2)
        with ac1:
            project_name  = st.text_input("Project name", value=otp_row.get("project_name",""), disabled=True)
            business_unit = st.text_input("Business unit", value=otp_row.get("business_unit",""), disabled=True)
        with ac2:
            pd_name = st.text_input("PD", value=otp_row.get("pd",""), disabled=True)
            spl_pl  = st.text_input("SPL/PL (from OTP)", value=otp_row.get("spl_pl",""), disabled=True)

        col1, col2 = st.columns(2)
        with col1:
            category = st.selectbox("Idea Category", CATEGORIES)
            customer = st.selectbox("Customer *", CUSTOMERS)
        with col2:
            region  = st.selectbox("Region *", REGIONS)
            pl_name = st.selectbox("Assign PL / SPL", pl_emails) if pl_emails else st.text_input("PL/SPL Email")
        if st.form_submit_button("🚀 Submit Idea", use_container_width=True):
            if not sel_otp:
                st.error("Please select an OTP.")
            elif not idea_name or not idea_desc:
                st.error("Idea Name and Description are required.")
            else:
                new_id = str(uuid.uuid4())
                add_idea({"id":new_id,"name":name,"submitter_email":sub_email,
                          "idea_name":idea_name,"idea":idea_desc,"project":project_name,
                          "otp":sel_otp,"business_unit":business_unit,"pd_name":pd_name,"spl_pl":spl_pl,
                          "category":category,"pl_name":pl_name,"status":"New Idea",
                          "customer":customer,"region":region})
                st.success("✅ Idea Submitted Successfully")
    render_copyright()

# ══════════════════════════════════════════════════════════════════════════════
#  PAGE: PL ASSIGNMENT  (+ engineer load bar chart top-right)
# ══════════════════════════════════════════════════════════════════════════════
def page_pl_assignment():
    page_header("PL Assignment 🧑‍💼")

    all_ideas = get_all()
    users     = get_users()
    engineers = [u["email"] for u in users if u["role"]=="automation engineer"]

    left_col, right_col = st.columns([2, 1])

    with right_col:
        st.markdown("<span style='font-size:13px;font-weight:600;'>📊 Engineer Task Load</span>", unsafe_allow_html=True)
        if engineers:
            load_rows = []
            for eng in engineers:
                active = len([
                    i for i in all_ideas
                    if eng.lower() in {email.lower() for email in idea_engineers(i)}
                    and i.get("status") in {"Assigned", "WIP", "UAT", "Hold/Park"}
                ])
                load_rows.append({
                    "Engineer": eng.split("@")[0].replace(".", " ").title(),
                    "Active Tasks": active,
                })
            if load_rows:
                chart_opt = {
                    "tooltip": {"trigger": "axis"},
                    "grid": {"left": "8%", "right": "6%", "top": "8%", "bottom": "18%", "containLabel": True},
                    "xAxis": {
                        "type": "category",
                        "data": [r["Engineer"] for r in load_rows],
                        "axisLabel": {"rotate": 45, "fontSize": 10},
                    },
                    "yAxis": {
                        "type": "value",
                        "min": 0,
                        "splitLine": {"lineStyle": {"color": "#e5e7eb"}},
                    },
                    "series": [{
                        "type": "bar",
                        "barWidth": "42%",
                        "data": [r["Active Tasks"] for r in load_rows],
                        "itemStyle": {"color": "#2563eb"},
                        "label": {
                            "show": True,
                            "position": "top",
                            "formatter": "{c}",
                            "color": "#111827",
                            "fontSize": 11,
                        },
                    }]
                }
                st_echarts(chart_opt, height="340px", key="engineer_task_load_chart")
            else:
                st.info("No active task counts available.")
        else:
            st.info("No automation engineers configured.")

    with left_col:
        st.caption("⭐ Auto-priority: **Customer Requirement → ROI (high first) → FIFO**")
        new_ideas = rank_ideas([i for i in all_ideas if i.get("status")=="New Idea"])

        if not new_ideas:
            st.info("No new ideas pending assignment.")
        else:
            if ss("_assign_outlook_url"):
                url = ss("_assign_outlook_url"); lbl = ss("_assign_outlook_label","")
                st.markdown(f"""
                <div class="idea-card" style="border-left:4px solid #0ea5e9;">
                  📤 <b>Send assignment notification via Outlook:</b><br>
                  <span style="color:#64748b;font-size:12px;">{lbl}</span><br>
                  <a href="{url}" target="_blank" class="outlook-btn">📤 Open in Outlook</a>
                </div>""", unsafe_allow_html=True)
                st.session_state.pop("_assign_outlook_url",None)
                st.session_state.pop("_assign_outlook_label",None)

            for idea in new_ideas:
                with st.expander(f"💡 {idea.get('idea_name','(no name)')}  —  {idea.get('priority_label','')}"):
                    c1,c2 = st.columns(2)
                    with c1:
                        st.markdown(f"**Submitted by:** {idea.get('name','-')}")
                        st.markdown(f"**Project:** {idea.get('project','-')} | **Category:** {idea.get('category','-')}")
                        st.markdown(f"**Customer:** {idea.get('customer','-')} | **Region:** {idea.get('region','-')}")
                        st.markdown("**Idea Description:**")
                        st.text(idea.get("idea") or "-")
                    with c2:
                        st.markdown(f"**PL/SPL:** {idea.get('pl_name','-')}")
                        st.markdown(f"**Submitted:** {idea.get('created_date','-')[:10]}")

                    if not engineers:
                        st.warning("No automation engineers in the system — add them in Admin first.")
                        continue

                    with st.form(f"assign_{idea['id']}"):
                        eng = st.selectbox("Assign Engineer", engineers, key=f"eng_{idea['id']}")
                        if st.form_submit_button("✅ Assign"):
                            qi = compute_delivery(all_ideas, eng, idea)
                            update_idea(idea["id"],{
                                "assigned_engineer":eng,"status":"Assigned",
                                "assigned_date":datetime.now().strftime("%Y-%m-%d %H:%M"),
                                "priority_label":qi["priority_label"] if qi else "",
                                "sprint_start":fmt_d(qi["sprint_start"]) if qi else "",
                                "sprint_end":fmt_d(qi["sprint_end"]) if qi else "",
                                "delivery_date":fmt_d(qi["sprint_end"]) if qi else "",
                            })
                            fresh = next((i for i in get_all() if i["id"]==idea["id"]),idea)
                            url = build_assign_outlook(fresh, eng, qi)
                            st.session_state["_assign_outlook_url"]   = url
                            st.session_state["_assign_outlook_label"] = f"Notify {eng} — {idea.get('idea_name','')}"
                            st.success(f"Assigned to {eng}. Click 📤 Open in Outlook above to notify them.")
                            st.rerun()

    wip_ideas = rank_ideas([i for i in all_ideas if i.get("status") == "WIP"])
    if wip_ideas:
        import pandas as pd
        st.divider()
        st.markdown("#### ⚙️ Current WIP Task Status")
        st.dataframe(pd.DataFrame([{
            "Idea": i.get("idea_name", ""),
            "Project": i.get("project", ""),
            "Automation Engineers": engineers_display(i),
            "Status": i.get("status", "Unknown"),
            "Delivery": i.get("delivery_date", ""),
        } for i in wip_ideas]), use_container_width=True, hide_index=True)

    # ── Engineer Workload & Sprint Schedule ───────────────────────────────
    st.divider()
    st.markdown("#### 📅 Engineer Workload & Sprint Schedule")
    st.caption("Active tasks per engineer ordered by auto-priority (Customer → ROI → FIFO), with rolling 2-week sprint dates.")

    all_eng = [u["email"] for u in users if u["role"]=="automation engineer"]
    if not all_eng:
        st.info("No automation engineers configured — add them in Admin.")
    else:
        import pandas as pd
        st.markdown("<div style='margin-top:4px; margin-bottom:8px; color:#64748b; font-size:12px;'>Select engineer(s) to view the sprint queue below.</div>", unsafe_allow_html=True)
        sel_engs = st.multiselect("Select Engineer(s) to view", all_eng,
                                  default=all_eng, placeholder="Choose one or more engineers…")

        for eng in (sel_engs or []):
            queue = engineer_queue(all_ideas, eng)
            with st.expander(f"👷 {eng}  —  {len(queue)} active task(s)", expanded=True):
                if not queue:
                    st.caption("No active tasks — fully available.")
                else:
                    df = pd.DataFrame([{
                        "Queue #":i["priority_rank"],"Idea":i.get("idea_name",""),
                        "Status":i.get("status",""),
                        "Category":i.get("category",""),"Priority":i.get("priority_label",""),
                        "Sprint Start":fmt_d(i["sprint_start"]),"Delivery (Sprint End)":fmt_d(i["sprint_end"]),
                    } for i in queue])
                    st.dataframe(df, use_container_width=True, hide_index=True)

    render_copyright()

# ══════════════════════════════════════════════════════════════════════════════
#  PAGE: FEASIBILITY STUDY
# ══════════════════════════════════════════════════════════════════════════════
def page_feasibility():
    page_header("Feasibility Study 🔍")
    all_ideas = get_all()
    assigned  = rank_ideas([i for i in all_ideas if i.get("status")=="Assigned"])
    wip_ideas = rank_ideas([i for i in all_ideas if i.get("status")=="WIP"])
    engineers = [
        u["email"] for u in get_users()
        if u.get("role") == "automation engineer" and u.get("email")
    ]

    # ── Unified search — filters BOTH the engineer-wise line-items table
    #    and the idea cards ("ENG Rows") below from one input, in real time.
    search_query = st.text_input(
        "Search Feasibility",
        key="feasibility_search",
        placeholder="Search by Email ID, Employee Name, Project Name, Request ID, Status…",
        label_visibility="collapsed",
    )
    q = search_query.strip().lower()

    def _feas_search_blob(i):
        fd = i.get("feasibility_data", {}) or {}
        draft = fd.get("_draft", {}) if isinstance(fd, dict) else {}
        return " ".join(str(x) for x in [
            i.get("id",""), i.get("idea_name",""), i.get("name",""), i.get("submitter_email",""),
            i.get("project",""), i.get("category",""), i.get("status",""), i.get("assigned_engineer",""),
            " ".join(engineer_display(email) for email in idea_engineers(i)),
            i.get("pl_name",""), i.get("priority_label",""), i.get("automation_category",""),
            fd.get("freq",""), draft.get("freq",""),
        ]).lower()

    if q:
        assigned = [i for i in assigned if q in _feas_search_blob(i)]
        wip_ideas = [i for i in wip_ideas if q in _feas_search_blob(i)]

    st.markdown("#### 📊 Engineer-wise Feasibility Line Items")
    import pandas as pd
    line_item_ideas = [x for x in all_ideas if x.get("status") in ("Assigned", "WIP")]
    if q:
        line_item_ideas = [i for i in line_item_ideas if q in _feas_search_blob(i)]
    engineer_options = sorted({
        engineer_display(email)
        for i in line_item_ideas
        for email in idea_engineers(i)
    })
    selected_engineers = st.multiselect(
        "Automation Engineer",
        engineer_options,
        placeholder="All automation engineers",
        key="feasibility_engineer_filter",
    )
    eng_rows = []
    for i in line_item_ideas:
        assigned_names = {engineer_display(email) for email in idea_engineers(i)}
        if selected_engineers and not assigned_names.intersection(selected_engineers):
            continue
        fd = i.get("feasibility_data", {}) or {}
        draft = fd.get("_draft", {})
        eng_rows.append({
            "Engineer": engineers_display(i),
            "Idea": i.get("idea_name", ""),
            "Category": i.get("category", ""),
            "Status": (i.get("status", "") or "Unknown") + (" (Draft saved)" if draft else ""),
            "Baseline (hrs)": fd.get("baseline_process_time", draft.get("baseline_process_time", "")),
            "New Process (hrs)": fd.get("new_process_time", draft.get("new_process_time", "")),
            "FTE": fd.get("fte", draft.get("fte", "")),
            "Frequency": fd.get("freq", draft.get("freq", "")),
            "ROI": f"{idea_roi(i):.2f}%",
            "Priority": i.get("priority_label", ""),
        })
    if eng_rows:
        st.dataframe(pd.DataFrame(eng_rows), use_container_width=True, hide_index=True, height=220)
    elif q:
        st.caption("No feasibility line items match your search.")
    else:
        st.caption("No feasibility line items yet.")

    if wip_ideas:
        st.markdown("#### ⚙️ In-progress tasks")
        for idea in wip_ideas:
            with st.expander(f"⚙️ {idea.get('idea_name','(no name)')} — WIP"):
                st.markdown(f"**Status:** {idea.get('status', 'Unknown')}")
                st.markdown(f"**Project:** {idea.get('project', '-')}")
                st.markdown(f"**Assigned engineers:** {engineers_display(idea)}")
                save_engineer_assignments(idea, engineers, "feasibility_wip")

    if not assigned:
        if q and not wip_ideas:
            st.warning("No idea cards match your search.")
        elif not q:
            st.info("No ideas pending feasibility study.")
        render_copyright(); return

    if ss("_feas_outlook_url"):
        url = ss("_feas_outlook_url"); lbl = ss("_feas_outlook_label","")
        st.markdown(f"""
        <div class="idea-card" style="border-left:4px solid #059669;">
          📤 <b>Notify PL/SPL via Outlook:</b><br>
          <span style="color:#64748b;font-size:12px;">{lbl}</span><br>
          <a href="{url}" target="_blank" class="outlook-btn" style="background:#059669;">📤 Open in Outlook</a>
        </div>""", unsafe_allow_html=True)
        st.session_state.pop("_feas_outlook_url",None)
        st.session_state.pop("_feas_outlook_label",None)

    if ss("_feas_invite_url"):
        url = ss("_feas_invite_url"); lbl = ss("_feas_invite_label","")
        st.markdown(f"""
        <div class="idea-card" style="border-left:4px solid #7c3aed;">
          📅 <b>Open the meeting invite in Outlook:</b><br>
          <span style="color:#64748b;font-size:12px;">{lbl}</span><br>
          <a href="{url}" target="_blank" class="outlook-btn" style="background:#7c3aed;">📅 Open Invite in Outlook</a>
        </div>""", unsafe_allow_html=True)
        st.session_state.pop("_feas_invite_url",None)
        st.session_state.pop("_feas_invite_label",None)

    for idea in assigned:
        fd = idea.get("feasibility_data", {}) or {}
        draft = fd.get("_draft", {})
        with st.expander(f"💡 {idea.get('idea_name','(no name)')}  —  {idea.get('priority_label','')}"):
            st.markdown(f"**Status:** {idea.get('status', 'Unknown')}")
            save_engineer_assignments(idea, engineers, "feasibility")
            st.markdown(f"""
            <div style="border-left:3px solid #1a4fad;padding:8px 12px;margin-bottom:10px;background:#f8fafc;border-radius:6px;">
              <b>Idea ID:</b> {idea.get('id','')}<br>
              <b>Submitted by:</b> {idea.get('name','-')} ({idea.get('submitter_email','-') or '-'})<br>
              <b>Assigned Engineers:</b> {engineers_display(idea)}<br>
              <b>PL / SPL:</b> {idea.get('pl_name','-')}<br>
              <b>Category:</b> {idea.get('category','-')}
            </div>""", unsafe_allow_html=True)
            st.markdown("**Idea Description:**")
            st.text(idea.get("idea") or "-")
            if idea.get("delivery_date"):
                st.caption(f"📅 Provisional delivery: {idea['delivery_date']}")
            if draft:
                st.caption("📝 A saved draft was found for this idea — the fields below are pre-filled from it.")

            with st.form(f"feas_{idea['id']}"):
                st.markdown("##### ROI Calculator")
                col1,col2,col3 = st.columns(3)
                with col1:
                    baseline = st.number_input("Baseline Process Time (hrs)", min_value=0.0, step=0.1,
                                                value=float(draft.get("baseline_process_time", 0) or 0), key=f"b_{idea['id']}")
                with col2:
                    newp = st.number_input("New Process Time (hrs)", min_value=0.0, step=0.1,
                                           value=float(draft.get("new_process_time", 0) or 0), key=f"n_{idea['id']}")
                with col3:
                    fte = st.number_input("FTE Count", min_value=0.0, step=0.1,
                                          value=float(draft.get("fte", 0) or 0), key=f"f_{idea['id']}")
                col4,col5 = st.columns(2)
                with col4:
                    eng_ef = st.number_input("Automation Effort (hrs)", min_value=0.01, step=0.5,
                                             value=float(draft.get("eng", 1.0) or 1.0), key=f"e_{idea['id']}")
                    freq_opts = list(FREQ_MULT.keys())
                    freq_idx = freq_opts.index(draft["freq"]) if draft.get("freq") in freq_opts else 0
                    freq = st.selectbox("Frequency", freq_opts, index=freq_idx, key=f"fr_{idea['id']}")
                with col5:
                    ac_idx = AUTO_CATS.index(draft["automation_category"]) if draft.get("automation_category") in AUTO_CATS else 0
                    auto_cat = st.selectbox("Automation Category *", AUTO_CATS, index=ac_idx, key=f"ac_{idea['id']}")
                comments = st.text_area("Comments / Observations", value=draft.get("comments", ""), key=f"co_{idea['id']}")
                # Compute per-occurrence savings: baseline - new process time
                per_occurrence = 0.0
                if baseline and baseline > newp:
                    per_occurrence = baseline - newp
                annual_saved = per_occurrence * FREQ_MULT.get(freq, FREQ_MULT["Daily"])
                roi = round(((annual_saved - eng_ef) / eng_ef * 100) if eng_ef else 0.0, 2)
                st.info(f"📈 Computed ROI: **{roi}%**  —  Savings per occurrence: {per_occurrence} hrs  —  Annual saved hrs: {annual_saved:,.1f}")

                bcol1, bcol2 = st.columns(2)
                with bcol1:
                    save_clicked = st.form_submit_button("💾 Save Draft", use_container_width=True)
                with bcol2:
                    submit_clicked = st.form_submit_button("✅ Submit Feasibility & Notify PL via Outlook", use_container_width=True)

                if save_clicked:
                    fd_next = dict(fd)
                    fd_next["_draft"] = {
                        "baseline_process_time": baseline, "new_process_time": newp, "fte": fte,
                        "eng": eng_ef, "freq": freq, "automation_category": auto_cat, "comments": comments,
                    }
                    update_idea(idea["id"], {"feasibility_data": fd_next})
                    st.success("💾 Draft saved — status stays **Assigned**. Come back anytime to finish and submit.")
                    st.rerun()

                if submit_clicked:
                    vsm_date = next_workday(date.today()+timedelta(days=1))
                    qi = compute_delivery(all_ideas, idea_engineers(idea), {**idea,"roi":roi})
                    update_idea(idea["id"],{
                        "status":"WIP","roi":roi,"automation_category":auto_cat,
                        "feasibility_comments":comments,
                        "feasibility_data":{
                            "baseline_process_time":baseline,
                            "new_process_time":newp,
                            "fte":fte,
                            "eng":eng_ef,
                            "freq":freq
                        },
                        "wip_date":datetime.now().strftime("%Y-%m-%d %H:%M"),
                        "vsm_meeting_date":fmt_d(vsm_date),
                        **({"priority_label":qi["priority_label"],
                            "sprint_start":fmt_d(qi["sprint_start"]),
                            "sprint_end":fmt_d(qi["sprint_end"]),
                            "delivery_date":fmt_d(qi["sprint_end"])} if qi else {}),
                    })
                    fresh = next((i for i in get_all() if i["id"]==idea["id"]),idea)
                    url = build_feasibility_outlook(fresh, roi, vsm_date, qi)
                    st.session_state["_feas_outlook_url"]   = url
                    st.session_state["_feas_outlook_label"] = (
                        f"Notify PL/SPL ({idea.get('pl_name','')}) — Feasibility complete for {idea.get('idea_name','')}")
                    st.success(f"✅ Submitted. ROI: {roi:.2f}% | VSM: {fmt_d(vsm_date)}. Click Outlook above to notify PL/SPL.")
                    st.rerun()

            with st.expander("📅 Schedule a Meeting"):
                participants_map = {
                    "Idea Submitter": idea.get("submitter_email", ""),
                    "Assigned Engineer(s)": idea_engineers(idea),
                    "PL / SPL": idea.get("pl_name", ""),
                }
                valid_participants = {
                    k: parse_engineers(v) for k, v in participants_map.items()
                    if any(is_email(email) for email in parse_engineers(v))
                }
                if not valid_participants:
                    st.caption("No valid participant emails on file for this idea yet.")
                else:
                    mcol1, mcol2, mcol3 = st.columns(3)
                    with mcol1:
                        m_date = st.date_input("Meeting Date", value=date.today()+timedelta(days=1), key=f"md_{idea['id']}")
                    with mcol2:
                        m_time = st.time_input("Meeting Time", key=f"mt_{idea['id']}")
                    with mcol3:
                        m_dur = st.selectbox("Duration (mins)", [15,30,45,60,90], index=1, key=f"mdur_{idea['id']}")
                    m_attendees = st.multiselect("Participants", list(valid_participants.keys()),
                                                  default=list(valid_participants.keys()), key=f"matt_{idea['id']}")
                    m_remarks = st.text_area("Remarks", key=f"mrem_{idea['id']}", placeholder="Agenda / notes for this meeting")
                    if st.button("📅 Schedule Meeting", key=f"msched_{idea['id']}"):
                        if not m_attendees:
                            st.error("Select at least one participant.")
                        else:
                            start_dt = datetime.combine(m_date, m_time)
                            end_dt = start_dt + timedelta(minutes=int(m_dur))
                            emails = [
                                email for participant in m_attendees
                                for email in valid_participants[participant]
                                if is_email(email)
                            ]
                            body = f"""Meeting regarding: {idea.get('idea_name','')}

Idea ID   : {idea.get('id','')}
Category  : {idea.get('category','-')}
Engineer(s): {', '.join(idea_engineers(idea)) or '-'}
PL / SPL  : {idea.get('pl_name','-')}

Remarks:
{m_remarks or '-'}"""
                            invite_url = build_calendar_invite_link(
                                f"[Turbo Drive] Meeting — {idea.get('idea_name','')}", body, start_dt, end_dt, emails)
                            st.session_state["_feas_invite_url"] = invite_url
                            st.session_state["_feas_invite_label"] = (
                                f"{fmt_d(m_date)} {m_time.strftime('%H:%M')} · {', '.join(m_attendees)}")
                            st.success("Meeting invite ready — click 📅 Open Invite in Outlook above.")
                            st.rerun()
    render_copyright()

# ══════════════════════════════════════════════════════════════════════════════
#  PAGE: APPROVAL
# ══════════════════════════════════════════════════════════════════════════════
def page_approval():
    page_header("PL/SPL Approval ✅")
    all_ideas = get_all()
    my_email  = ss("email","")
    wip_ideas = rank_ideas([i for i in all_ideas
                            if i.get("status")=="WIP" and i.get("pl_name","").lower()==my_email.lower()])
    if not wip_ideas:
        other = rank_ideas([i for i in all_ideas if i.get("status")=="WIP"])
        if other and user_role()=="super user":
            st.info("No ideas assigned to your PL/SPL email — showing all WIP ideas (super user view).")
            wip_ideas = other
        else:
            st.info("No ideas pending your approval.")
            render_copyright(); return

    for idea in wip_ideas:
        fd = idea.get("feasibility_data",{}) or {}
        with st.expander(f"💡 {idea.get('idea_name','(no name)')}  —  ROI: {idea_roi(idea):.2f}%  |  {idea.get('priority_label','')}"):
            col1,col2 = st.columns(2)
            with col1:
                st.markdown(f"**Engineer(s):** {engineers_display(idea)}")
                st.markdown(f"**Category:** {idea.get('category','-')} / {idea.get('automation_category','-')}")
                st.markdown(f"**Project:** {idea.get('project','-')}")
            with col2:
                baseline = fd.get('baseline_process_time')
                newp = fd.get('new_process_time')
                if baseline is not None and newp is not None and baseline != "":
                    try:
                        bs = float(baseline)
                        ns = float(newp or 0)
                        savings = max(0.0, bs-ns)
                        st.markdown(f"**Baseline:** {bs} hrs | **New:** {ns} hrs | **Savings/occurrence:** {savings} hrs")
                    except:
                        st.markdown(f"**Baseline:** {baseline} | **New:** {newp}")
                else:
                    st.markdown(f"**Manual Effort:** {fd.get('manual','-')} hrs | **FTE:** {fd.get('fte','-')} | **Freq:** {fd.get('freq','-')}")
                st.markdown(f"**Automation Effort:** {fd.get('eng','-')} hrs")
                st.markdown(f"**ROI:** {idea_roi(idea):.2f}%")
            if idea.get("feasibility_comments"):
                st.caption(f"💬 {idea['feasibility_comments']}")
            if idea.get("delivery_date"):
                st.caption(f"📅 Sprint: {idea.get('sprint_start','-')} → {idea.get('sprint_end','-')}")

            with st.form(f"appr_{idea['id']}"):
                decision = st.radio("Decision", ["GO ✅","NO-GO ❌"], horizontal=True, key=f"dec_{idea['id']}")
                comment  = st.text_area("Comments", key=f"acom_{idea['id']}")
                reason   = ""
                if "NO-GO" in decision:
                    reason = st.selectbox("Rejection Reason", REJ_REASONS, key=f"rej_{idea['id']}")
                if st.form_submit_button("Submit Decision"):
                    is_go = "GO" in decision and "NO-GO" not in decision
                    now   = datetime.now().strftime("%Y-%m-%d %H:%M")
                    if is_go:
                        eng = idea.get("assigned_engineer","")
                        qi  = compute_delivery(get_all(), eng, idea)
                        sprint_start = qi["sprint_start"] if qi else None
                        sprint_end   = qi["sprint_end"]   if qi else None
                        update_idea(idea["id"],{
                            "status":"WIP","decision":"GO","approval_comment":comment,"wip_date":now,
                            **({"sprint_start":fmt_d(sprint_start),"sprint_end":fmt_d(sprint_end),
                                "delivery_date":fmt_d(sprint_end),
                                "sprint_meeting_date":fmt_d(sprint_start)} if sprint_start else {}),
                        })
                        st.success("✅ GO — Idea is now In Progress (WIP).")
                    else:
                        update_idea(idea["id"],{"status":"Rejected","decision":"NO-GO",
                                               "rejection_reason":reason,"approval_comment":comment})
                        st.warning(f"❌ NO-GO — Idea rejected. Reason: {reason}")
                    st.rerun()
    render_copyright()

# ══════════════════════════════════════════════════════════════════════════════
#  PAGE: DASHBOARD  — with interlinked filters
# ══════════════════════════════════════════════════════════════════════════════
def page_dashboard():
    page_header("Dashboard ")

    # ── DATA FIRST (filters need option lists before the row renders) ─────
    all_ideas_raw = get_all()
    if not all_ideas_raw:
        st.info("No ideas yet.")
        render_copyright(); return

    all_otps = sorted({r.get("otp","") for r in get_otp_list() if r.get("otp","")})
    all_pls  = sorted({i.get("pl_name","") for i in all_ideas_raw if i.get("pl_name","")})
    all_regs = sorted({i.get("region","")   for i in all_ideas_raw if i.get("region","")})

    for k in ["f_otp", "f_pl", "f_reg"]:
        if k not in st.session_state:
            st.session_state[k] = []

    # ── VIEW SELECTOR + COMPACT FILTERS — one dense, baseline-aligned row ──
    # Both the segmented control and the multiselects have their own labels
    # collapsed so nothing pushes one control lower than the others; a single
    # shared caption above the row keeps the "Explore Views" context.
    st.caption("Explore Views & Filters")
    st.markdown('<div class="dash-toprow">', unsafe_allow_html=True)
    vc, fc1, fc2, fc3 = st.columns([1.7, 1, 1, 1])
    with vc:
        dashboard_view = st.segmented_control(
            "Explore Views",
            ["Overview", "Analytics", "Idea Management", "Workflow"],
            default="Overview",
            key="dashboard_view",
            label_visibility="collapsed",
        )
    with fc1:
        st.multiselect("OTP", all_otps, key="f_otp", placeholder="All OTPs", label_visibility="collapsed")
    with fc2:
        st.multiselect("PL/SPL", all_pls, key="f_pl", placeholder="All PLs", label_visibility="collapsed")
    with fc3:
        st.multiselect("Region", all_regs, key="f_reg", placeholder="All regions", label_visibility="collapsed")
    st.markdown('</div>', unsafe_allow_html=True)

    # ── LIVE USER BADGE (registered/active counts, used elsewhere on page) ─
    users            = get_users()
    total_registered = len(users)
    active_count     = 1
    try:
        sb       = get_supabase()
        my_email = ss("email","")
        now_ts   = datetime.utcnow().isoformat()
        cutoff   = (datetime.utcnow() - timedelta(minutes=5)).isoformat()
        if my_email:
            sb.table("active_sessions").upsert(
                {"email": my_email, "last_seen": now_ts}, on_conflict="email"
            ).execute()
        resp = sb.table("active_sessions").select("email").gte("last_seen", cutoff).execute()
        active_count = len(resp.data or [])
    except Exception:
        pass

    f_otp = st.session_state.get("f_otp", [])
    f_pl  = st.session_state.get("f_pl", [])
    f_reg = st.session_state.get("f_reg", [])

    # Apply filters — interlinked (all three narrow the same set)
    ideas = all_ideas_raw
    if f_otp: ideas = [i for i in ideas if i.get("otp","") in f_otp]
    if f_pl:  ideas = [i for i in ideas if i.get("pl_name","") in f_pl]
    if f_reg: ideas = [i for i in ideas if i.get("region","") in f_reg]

    active_filters = bool(f_otp or f_pl or f_reg)
    if active_filters:
        st.caption(f"📌 Showing **{len(ideas)}** of **{len(all_ideas_raw)}** ideas after filters.")

    if not ideas:
        st.warning("No ideas match the selected filters.")
        render_copyright(); return

    # ── Local helper lambdas (scoped to filtered set) ─────────────────────
    def cnt(s):        return len([i for i in ideas if i.get("status")==s])
    def cnt_cat(cat):  return len([i for i in ideas if i.get("category")==cat])
    def cnt_cat_ac(cat,ac): return len([i for i in ideas if i.get("category")==cat and i.get("automation_category")==ac])
    def cnt_ac(ac):    return len([i for i in ideas if i.get("automation_category")==ac])
    def hrs_cat(cat):  return round(sum(idea_hours(i) for i in ideas if i.get("category")==cat),1)
    def roi_cat(cat):  return round(sum(idea_roi(i) for i in ideas if i.get("category")==cat),2)
    def roi_ac(ac):    return round(sum(idea_roi(i) for i in ideas if i.get("automation_category")==ac),2)

    total     = len(ideas)
    cust_hrs  = hrs_cat("Customer Requirement")
    int_hrs   = hrs_cat("Internal")
    cust_roi  = roi_cat("Customer Requirement")
    int_roi   = roi_cat("Internal")
    cust_cnt  = cnt_cat("Customer Requirement")
    int_cnt   = cnt_cat("Internal")
    completed = cnt("Completed")
    completed_pct = round(completed / total * 100, 1) if total else 0.0

    # ══════════════════════════════════════════════════════════════════════
    # PAGE 1 — OVERVIEW
    # ══════════════════════════════════════════════════════════════════════
    if dashboard_view == "Overview":
        # ── KPI METRICS (single horizontal row — enhanced: animated counters,
        #    gradient top accent bars, mini sparklines, glass sweep, hover focus) ──
        # No st.container(border=True) here on purpose — that bordered
        # container was the source of the visible black outline around the
        # KPI cards; the cards already carry their own soft glass shadow.
        _render_kpi_row(total, completed, completed_pct, cust_hrs, int_hrs, cust_roi, int_roi)

        # ── AUTOMATION & AI CATEGORY BREAKDOWN (pulled up right under the
        #    KPI row now that the bordered-container gap is gone) ──────────
        st.markdown('<div style="margin-top:-10px;"></div>', unsafe_allow_html=True)
        st.markdown("##### 🤖 Automation & AI Category Breakdown")
        auto_total_ideas = len([i for i in ideas if i.get("automation_category") in AUTOMATION_CATS])
        ai_total_ideas   = len([i for i in ideas if i.get("automation_category") in AI_CATS])
        proj_count       = len({i.get("project","") for i in ideas if i.get("project")})
        auto_roi = round(sum(idea_roi(i) for i in ideas if i.get("automation_category","") in AUTOMATION_CATS),1)
        ai_roi = round(sum(idea_roi(i) for i in ideas if i.get("automation_category","") in AI_CATS),1)

        auto_total = len([i for i in ideas if i.get("automation_category","") in AUTOMATION_CATS])
        ai_total   = len([i for i in ideas if i.get("automation_category","") in AI_CATS])
        auto_done  = len([i for i in ideas if i.get("automation_category","") in AUTOMATION_CATS and i.get("status")=="Completed"])
        ai_done    = len([i for i in ideas if i.get("automation_category","") in AI_CATS and i.get("status")=="Completed"])
        auto_wip   = len([i for i in ideas if i.get("automation_category","") in AUTOMATION_CATS and i.get("status")=="WIP"])
        ai_wip     = len([i for i in ideas if i.get("automation_category","") in AI_CATS and i.get("status")=="WIP"])
        auto_roi   = round(sum(idea_roi(i) for i in ideas if i.get("automation_category","") in AUTOMATION_CATS),1)
        ai_roi     = round(sum(idea_roi(i) for i in ideas if i.get("automation_category","") in AI_CATS),1)

        selected_category = ""
        if hasattr(st, "query_params"):
            qp = st.query_params
            if qp and qp.get("selected_category"):
                selected_category = qp.get("selected_category", [""])[0]
        if selected_category and selected_category not in AUTOMATION_CATS + AI_CATS:
            selected_category = ""

        def _cat_stats(cat):
            subset = [i for i in ideas if i.get("automation_category") == cat]
            total = len(subset)
            completed = len([i for i in subset if i.get("status") == "Completed"])
            wip = len([i for i in subset if i.get("status") == "WIP"])
            uat = len([i for i in subset if i.get("status") == "UAT"])
            roi = round(sum(idea_roi(i) for i in subset),1)
            hrs = round(sum(idea_hours(i) for i in subset),1)
            return total, completed, wip, uat, roi, hrs

        def _category_card(cat):
            count = len([i for i in ideas if i.get("automation_category") == cat])
            label = cat.split("-",1)[-1]
            icon = CATEGORY_ICONS.get(cat, "•")
            active = "selected" if selected_category == cat else ""
            return (
                f'<div class="category-card {active}" onclick="selectCategory(\'{cat}\')">'
                f'<div class="category-icon">{icon}</div>'
                f'<div class="category-count">{count}</div>'
                f'<div class="category-dash">-</div>'
                f'<div class="category-name">{label}</div>'
                '</div>'
            )

        left_category_html = "".join(_category_card(cat) for cat in AUTOMATION_CATS)
        right_category_html = "".join(_category_card(cat) for cat in AI_CATS)

        if selected_category:
            total, completed, wip, uat, roi, hrs = _cat_stats(selected_category)
            selected_label = selected_category.split("-",1)[-1]
            selected_detail_html = f'''
          <div class="detail-overlay">
            <div class="detail-card">
              <div class="detail-title">{selected_label}</div>
              <div class="detail-value">{total}</div>
              <div class="detail-meta">ROI <strong>{roi:,.2f}%</strong> · {hrs:,.0f} hrs saved</div>
              <div class="detail-sub">{completed} Done · {wip} WIP · {uat} UAT</div>
            </div>
          </div>'''
        else:
            selected_detail_html = '''
          <div class="detail-overlay">
            <div class="detail-card detail-card--circle">
              <img class="detail-image" src="https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcRk5gF2yYSpS4q60kNhN4hLGJ2aoRoseCFJAVrTfN8FSA&s=10" alt="Select a category" />
            </div>
          </div>'''

        _canvas_html = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"/>
<script type="module" src="https://unpkg.com/@splinetool/viewer@1.0.77/build/spline-viewer.js"></script>
<style>
*{{margin:0;padding:0;box-sizing:border-box;}}
html,body{{width:100%;height:100%;overflow:hidden;background:#000;font-family:'Inter',sans-serif;}}
#scene{{
  position:relative;width:100%;height:380px;
  background:radial-gradient(ellipse at 20% 70%,#1a0240 0%,#06091a 45%,#030710 100%);
  overflow:hidden;display:flex;align-items:center;justify-content:space-between;padding:0 36px;
}}
#scene::after{{
  content:"";position:absolute;left:0;right:0;bottom:0;height:48%;
  background:linear-gradient(rgba(139,92,246,.10) 1px,transparent 1px),
             linear-gradient(90deg,rgba(56,189,248,.08) 1px,transparent 1px);
  background-size:44px 44px;
  transform:perspective(600px) rotateX(52deg);transform-origin:bottom center;
  pointer-events:none;z-index:0;
}}
.panel{{flex:0 0 27%;position:relative;z-index:5;display:flex;flex-direction:column;align-items:flex-start;gap:0;}}
.panel.right{{align-items:flex-end;text-align:right;}}
.ptitle{{font-size:13px;font-weight:900;letter-spacing:4px;text-transform:uppercase;margin-bottom:5px;}}
.psub{{font-size:10px;margin-bottom:10px;opacity:.7;font-style:italic;}}
.stats{{display:flex;gap:5px;flex-wrap:wrap;margin-bottom:8px;}}
.panel.right .stats{{justify-content:flex-end;}}
.stat{{display:flex;flex-direction:column;align-items:center;
       background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.12);
       border-radius:8px;padding:5px 9px;min-width:50px;}}
.stat-v{{font-size:22px;font-weight:800;color:#fff;line-height:1.1;}}
.stat-l{{font-size:7px;letter-spacing:.8px;color:rgba(255,255,255,.45);margin-top:2px;}}
.centre{{flex:0 0 40%;display:flex;flex-direction:column;align-items:center;
         justify-content:flex-start;padding-top:24px;position:relative;z-index:10;}}
.tagline{{font-size:12px;color:rgba(255,255,255,.7);text-align:center;
          margin-bottom:12px;line-height:1.6;letter-spacing:.2px;}}
.tagline b{{color:rgba(255,255,255,.95);}}
#running-board{{position:absolute;top:18px;left:36px;right:36px;height:86px;overflow:hidden;z-index:6;}}
.board-track{{display:flex;gap:12px;width:max-content;animation:scroll-left 22s linear infinite;}}
.board-copy{{display:flex;gap:12px;}}
.board-chip{{flex:0 0 240px;min-width:240px;padding:14px 18px;border-radius:18px;background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.12);backdrop-filter:blur(14px);box-shadow:0 18px 45px rgba(15,23,42,.2);}}
.board-label{{font-size:10px;letter-spacing:.22em;text-transform:uppercase;color:rgba(255,255,255,.72);margin-bottom:8px;}}
.board-value{{font-size:20px;font-weight:800;color:#fff;line-height:1.05;}}
.board-sub{{font-size:11px;color:rgba(255,255,255,.7);margin-top:6px;}}
@keyframes scroll-left{{0%{{transform:translateX(0);}}100%{{transform:translateX(-50%);}}}}
#nexbot-wrap{{
  width:260px;height:260px;cursor:crosshair;overflow:hidden;
  border-radius:50%;
  box-shadow:0 0 70px #7c3aed55,0 0 130px #7c3aed22,0 0 35px #38bdf833;
  position:relative;z-index:5;
  background:radial-gradient(circle,#0d0525 30%,#030712 100%);
}}
.category-grid{{display:grid;gap:10px;}}
.category-card{{display:flex;align-items:center;gap:10px;padding:12px 14px;border-radius:18px;
  background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.1);cursor:pointer;transition:transform .18s ease,background .18s ease,border-color .18s ease;
}}
.category-card:hover{{transform:translateY(-1px);background:rgba(255,255,255,.1);border-color:rgba(255,255,255,.18);}}
.category-card.selected{{background:linear-gradient(135deg,rgba(56,189,248,.18),rgba(124,58,237,.18));border-color:rgba(56,189,248,.35);}}
.category-icon{{width:38px;height:38px;border-radius:14px;display:grid;place-items:center;
  background:rgba(255,255,255,.08);color:#fff;font-size:18px;}}
.category-count{{font-size:20px;font-weight:800;color:#fff;}}
.category-dash{{font-size:20px;font-weight:800;color:#93c5fd;}}
.category-name{{font-size:12px;font-weight:700;letter-spacing:.4px;text-transform:uppercase;color:#fff;}}
.detail-overlay{{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;pointer-events:none;}}
.detail-card{{width:min(220px,90%);padding:16px 18px;border-radius:22px;background:rgba(8,12,30,.92);border:1px solid rgba(255,255,255,.08);backdrop-filter:blur(8px);box-shadow:0 18px 80px rgba(15,23,42,.35);text-align:center;}}
.detail-card.detail-card--circle{{width:160px;height:160px;padding:0;border-radius:50%;overflow:hidden;display:flex;align-items:center;justify-content:center;}}
.detail-image{{width:100%;height:100%;object-fit:cover;border-radius:50%;display:block;}}
.detail-title{{font-size:15px;font-weight:800;color:#f8fafc;margin-bottom:6px;}}
.detail-value{{font-size:36px;font-weight:900;color:#e0e7ff;margin-bottom:6px;}}
.detail-meta{{font-size:11px;color:rgba(148,163,184,.95);margin-bottom:4px;}}
.detail-sub{{font-size:11px;color:rgba(148,163,184,.75);line-height:1.4;}}
.gring1{{width:200px;height:12px;border-radius:50%;margin-top:-4px;
  background:radial-gradient(ellipse,rgba(124,58,237,.55) 0%,transparent 70%);
  box-shadow:0 0 28px rgba(124,58,237,.4);}}
.gring2{{width:140px;height:8px;border-radius:50%;margin-top:3px;
  background:radial-gradient(ellipse,rgba(56,189,248,.35) 0%,transparent 70%);
  box-shadow:0 0 16px rgba(56,189,248,.3);}}
.wave-wrap{{position:absolute;top:50%;z-index:3;pointer-events:none;}}
.wave-left{{left:28%;transform:translateY(-55%);}}
.wave-right{{right:28%;transform:translateY(-55%);}}
.wave-svg{{width:150px;height:80px;overflow:visible;}}
</style></head>
<body>
<div id="scene">

  <div class="panel">
    <div class="ptitle" style="color:#c084fc;text-shadow:0 0 18px #c084fc88;">-AUTOMATION-</div>
    <div class="category-grid">{left_category_html}</div>
  </div>

  <!-- WAVE LEFT -->
  <div class="wave-wrap wave-left">
    <svg class="wave-svg" viewBox="0 0 150 80">
      <defs><filter id="gp"><feGaussianBlur stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>
      <path d="M0 40 Q37 10,75 40 Q113 70,150 40" stroke="#c084fc" stroke-width="2.5" fill="none" filter="url(#gp)" opacity=".9">
        <animate attributeName="d" values="M0 40 Q37 10,75 40 Q113 70,150 40;M0 40 Q37 70,75 40 Q113 10,150 40;M0 40 Q37 10,75 40 Q113 70,150 40" dur="2.4s" repeatCount="indefinite"/>
      </path>
      <path d="M0 40 Q37 25,75 40 Q113 55,150 40" stroke="#7c3aed" stroke-width="1.5" fill="none" filter="url(#gp)" opacity=".6">
        <animate attributeName="d" values="M0 40 Q37 25,75 40 Q113 55,150 40;M0 40 Q37 55,75 40 Q113 25,150 40;M0 40 Q37 25,75 40 Q113 55,150 40" dur="1.8s" repeatCount="indefinite"/>
      </path>
      <circle r="3.5" fill="#c084fc" opacity=".95"><animateMotion dur="2.4s" repeatCount="indefinite" path="M0 40 Q37 10,75 40 Q113 70,150 40"/></circle>
      <circle r="2.5" fill="#e879f9" opacity=".8"><animateMotion dur="1.6s" repeatCount="indefinite" begin="0.8s" path="M0 40 Q37 25,75 40 Q113 55,150 40"/></circle>
      <circle r="2" fill="#a855f7" opacity=".6"><animateMotion dur="2s" repeatCount="indefinite" begin="0.4s" path="M0 40 Q37 10,75 40 Q113 70,150 40"/></circle>
    </svg>
  </div>

  <!-- CENTRE -->
  <div class="centre">
    <div class="tagline">
      <b></b><br>
      <span style="color:#c084fc;">&#8592;</span>
      <span style="color:rgba(255,255,255,.6);"> </span>
      <span style="color:#38bdf8;">&#8594;</span>
    </div>
    <div id="nexbot-wrap">
      <spline-viewer id="spline-nexbot"
        url="https://prod.spline.design/kZDDjO5HmRHKWMYo/scene.splinecode"
        style="width:260px;height:260px;display:block;" loading-anim="true">
      </spline-viewer>
      {selected_detail_html}
    </div>
    <div class="gring1"></div>
    <div class="gring2"></div>
  </div>

  <!-- WAVE RIGHT -->
  <div class="wave-wrap wave-right">
    <svg class="wave-svg" viewBox="0 0 150 80">
      <defs><filter id="gc"><feGaussianBlur stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>
      <path d="M0 40 Q37 70,75 40 Q113 10,150 40" stroke="#38bdf8" stroke-width="2.5" fill="none" filter="url(#gc)" opacity=".9">
        <animate attributeName="d" values="M0 40 Q37 70,75 40 Q113 10,150 40;M0 40 Q37 10,75 40 Q113 70,150 40;M0 40 Q37 70,75 40 Q113 10,150 40" dur="2.4s" repeatCount="indefinite"/>
      </path>
      <path d="M0 40 Q37 55,75 40 Q113 25,150 40" stroke="#0ea5e9" stroke-width="1.5" fill="none" filter="url(#gc)" opacity=".6">
        <animate attributeName="d" values="M0 40 Q37 55,75 40 Q113 25,150 40;M0 40 Q37 25,75 40 Q113 55,150 40;M0 40 Q37 55,75 40 Q113 25,150 40" dur="1.8s" repeatCount="indefinite"/>
      </path>
      <circle r="3.5" fill="#38bdf8" opacity=".95"><animateMotion dur="2.4s" repeatCount="indefinite" path="M150 40 Q113 10,75 40 Q37 70,0 40"/></circle>
      <circle r="2.5" fill="#7dd3fc" opacity=".8"><animateMotion dur="1.6s" repeatCount="indefinite" begin="0.8s" path="M150 40 Q113 25,75 40 Q37 55,0 40"/></circle>
      <circle r="2" fill="#0ea5e9" opacity=".6"><animateMotion dur="2s" repeatCount="indefinite" begin="0.4s" path="M150 40 Q113 10,75 40 Q37 70,0 40"/></circle>
    </svg>
  </div>

  <!-- RIGHT -->
  <div class="panel right">
    <div class="ptitle" style="color:#38bdf8;text-shadow:0 0 18px #38bdf888;">-Artificial Intelligence-</div>
    <div class="category-grid">{right_category_html}</div>
  </div>

</div>
<script>
(function(){{
  var _last=0;
  document.addEventListener("mousemove",function(e){{
    var now=Date.now();if(now-_last<16)return;_last=now;
    var viewer=document.getElementById("spline-nexbot");
    if(!viewer)return;
    var root=viewer.shadowRoot||viewer;
    var canvas=root.querySelector("canvas");
    if(!canvas)return;
    var cr=canvas.getBoundingClientRect();
    var wr=document.getElementById("nexbot-wrap");
    if(!wr)return;
    var wRect=wr.getBoundingClientRect();
    var nx=(e.clientX-wRect.left)/Math.max(wRect.width,1);
    var ny=(e.clientY-wRect.top)/Math.max(wRect.height,1);
    ["pointermove","mousemove"].forEach(function(t){{
      canvas.dispatchEvent(new MouseEvent(t,{{
        clientX:cr.left+nx*cr.width,clientY:cr.top+ny*cr.height,
        bubbles:true,cancelable:true,view:window
      }}));
    }});
  }});
  window.selectCategory = function(cat) {{
    var params = new URLSearchParams(window.location.search);
    if (params.get('selected_category') === cat) {{
      params.delete('selected_category');
    }} else {{
      params.set('selected_category', cat);
    }}
    window.location.search = params.toString();
  }};
}})();
</script>
</body></html>"""
        st.components.v1.html(_canvas_html, height=380, scrolling=False)

    # ══════════════════════════════════════════════════════════════════════
    # PAGE 2 — ANALYTICS
    # ══════════════════════════════════════════════════════════════════════
    elif dashboard_view == "Analytics":

        st.markdown("##### 📈 Analytics")


        chart1, chart2, chart3 = st.columns([1, 1.2, 1])


        with chart1:
            # ── Status Pie — larger, more legible ──
            st.markdown("<span style='font-size:clamp(12px,1.15vw,15px);font-weight:700;'>Ideas by Status</span>", unsafe_allow_html=True)
            status_labels = [s for s in STATUSES]
            status_vals   = [cnt(s) for s in STATUSES]
            status_cols   = [STATUS_COLORS.get(s, "#888") for s in STATUSES]
            st_echarts({
                "backgroundColor": "transparent",
                "tooltip": {"trigger": "item", "formatter": "{b}: {c} ({d}%)", "textStyle": {"fontSize": 13}},
                "legend": {
                    "show": True, "bottom": 0, "left": "center",
                    "itemWidth": 12, "itemHeight": 12, "itemGap": 14,
                    "textStyle": {"fontSize": 11, "color": "#111827", "fontWeight": 600},
                },
                "series": [{
                    "type": "pie",
                    "radius": ["38%", "78%"],
                    "center": ["50%", "42%"],
                    "data": [{"value": v, "name": l, "itemStyle": {"color": c}} for v, l, c in zip(status_vals, status_labels, status_cols)],
                    "label": {
                        "show": True,
                        "fontSize": 13,
                        "fontWeight": 600,
                        "formatter": "{b}\n{c}",
                        "color": "#111827",
                        "lineHeight": 16,
                    },
                    "labelLine": {"length": 10, "length2": 8},
                    "itemStyle": {"borderColor": "#fff", "borderWidth": 2},
                }]
            }, height="440px")

        with chart2:
            # ── Customer → Project Hierarchy (each customer appears once,
            #    all its projects grouped underneath as the inner ring) ──
            st.markdown("<span style='font-size:clamp(12px,1.15vw,15px);font-weight:700;'>Customer → Project (Hierarchy)</span>", unsafe_allow_html=True)
            customer_project_map = {}
            for i in ideas:
                project = i.get("project", "") or "Others"
                customer = i.get("customer", "") or "Unknown"
                customer_project_map.setdefault(customer, {}).setdefault(project, 0)
                customer_project_map[customer][project] += 1

            CUSTOMER_RING_COLORS = ["#1a4fad","#7c3aed","#059669","#0d9488","#0ea5e9","#b45309","#dc2626","#0891b2"]
            sunburst_data = []
            for idx, (cust, proj_map) in enumerate(customer_project_map.items()):
                children = [{"name": p, "value": v} for p, v in proj_map.items()]
                sunburst_data.append({
                    "name": cust,
                    "itemStyle": {"color": CUSTOMER_RING_COLORS[idx % len(CUSTOMER_RING_COLORS)]},
                    "children": children,
                })

            st_echarts({
                "backgroundColor": "transparent",
                "tooltip": {"trigger": "item", "formatter": "{b}: {c} idea(s)", "textStyle": {"fontSize": 13}},
                "series": [{
                    "type": "sunburst",
                    "radius": ["14%", "90%"],
                    "center": ["50%", "50%"],
                    "data": sunburst_data,
                    "sort": None,
                    "emphasis": {"focus": "ancestor"},
                    "label": {"rotate": "radial", "fontSize": 12, "color": "#fff", "minAngle": 8, "fontWeight": 600},
                    "levels": [
                        {},
                        {"r0": "14%", "r": "50%",
                         "itemStyle": {"borderWidth": 2, "borderColor": "#fff"},
                         "label": {"fontSize": 14, "fontWeight": 800}},
                        {"r0": "50%", "r": "90%",
                         "itemStyle": {"borderWidth": 1, "borderColor": "#fff"},
                         "label": {"fontSize": 12, "fontWeight": 600}},
                    ],
                }]
            }, height="440px")

        with chart3:
            # ── Region World Map — choropleth, with a readable legend and
            #    exact counts labelled directly on the active regions ──────
            st.markdown("<span style='font-size:clamp(12px,1.15vw,15px);font-weight:700;'>Region — World Map</span>", unsafe_allow_html=True)
            region_data = {}
            for i in ideas:
                r = (i.get("region","") or "").strip()
                if not r:
                    continue
                key = r.upper()
                if key not in region_data:
                    region_data[key] = {"count":0,"roi":0.0}
                region_data[key]["count"] += 1
                region_data[key]["roi"] += idea_roi(i)

            no_region_count = len([i for i in ideas if not (i.get("region","") or "").strip()])
            region_counts = {
                "India": region_data.get("INDIA", {"count":0})["count"],
                "USA": region_data.get("USA", {"count":0})["count"],
                "UK": region_data.get("UK", {"count":0})["count"],
                "Germany": region_data.get("GERMANY", {"count":0})["count"],
            }
            region_roi = {
                "India": round(region_data.get("INDIA", {"roi":0.0})["roi"], 1),
                "USA": round(region_data.get("USA", {"roi":0.0})["roi"], 1),
                "UK": round(region_data.get("UK", {"roi":0.0})["roi"], 1),
                "Germany": round(region_data.get("GERMANY", {"roi":0.0})["roi"], 1),
            }
            active_regions = {k: v for k, v in region_counts.items() if v > 0}
            total_region_count = sum(region_counts.values()) or 1

            # Switched from a country-boundary choropleth to a geo + bubble
            # map: India, the USA, the UK and Germany sit at fixed
            # lat/lon pins sized and colour-scaled by idea count. A
            # choropleth colours whole country *shapes*, so a small country
            # like the UK or Germany barely registers next to India/the USA
            # on a world projection — pins fix that by giving every region
            # the same visual weight regardless of its geographic size.
            region_coords = {
                "India": [78.9629, 20.5937],
                "UK": [-3.4360, 55.3781],
                "USA": [-95.7129, 37.0902],
                "Germany": [10.4515, 51.1657],
            }
            scatter_data = [
                {"name": name, "value": [coord[0], coord[1], region_counts.get(name, 0)],
                 "roi": region_roi.get(name, 0)}
                for name, coord in region_coords.items()
            ]

            _region_map_html = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"/>
<script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
<style>
  *{{margin:0;padding:0;box-sizing:border-box;}}
  html,body{{background:transparent;font-family:'Inter',sans-serif;}}
  #wmap{{width:100%;height:420px;border-radius:16px;overflow:hidden;background:#0b1222;}}
  #wmap-msg{{color:#94a3b8;font-size:11px;padding:16px;text-align:center;}}
</style></head>
<body>
<div id="wmap"><div id="wmap-msg">Loading map…</div></div>
<script>
  var scatterData = {json.dumps(scatter_data)};
  var totalCount  = {total_region_count};
  var maxVal = Math.max.apply(null, scatterData.map(function(d){{ return d.value[2]; }}).concat([1]));
  fetch('https://cdn.jsdelivr.net/gh/apache/echarts-www@master/asset/map/json/world.json')
    .then(function(r){{ return r.json(); }})
    .then(function(geoJson){{
      echarts.registerMap('world', geoJson);
      document.getElementById('wmap').innerHTML = '';
      var chart = echarts.init(document.getElementById('wmap'));
      chart.setOption({{
        backgroundColor: 'transparent',
        tooltip: {{
          trigger: 'item',
          textStyle: {{ fontSize: 13 }},
          formatter: function(p){{
            var count = p.value[2];
            if (!count) return '<b>' + p.name + '</b><br/>No ideas yet';
            var pct = totalCount ? ((count / totalCount) * 100).toFixed(1) : 0;
            return '<b>' + p.name + '</b><br/>Ideas: <b>' + count + '</b> (' + pct + '%)<br/>ROI: <b>' + (p.data.roi||0) + '%</b>';
          }}
        }},
        visualMap: {{
          seriesIndex: 0, dimension: 2,
          min: 0, max: maxVal, show: true, calculable: true,
          orient: 'horizontal', left: 'center', bottom: 6,
          text: ['High', 'Low'],
          textStyle: {{ color: '#e2e8f0', fontSize: 11, fontWeight: 600 }},
          inRange: {{ color: ['#334155', '#0891b2', '#22d3ee', '#facc15'] }}
        }},
        geo: {{
          map: 'world', roam: true, zoom: 1.05, center: [-14, 30],
          itemStyle: {{ areaColor: '#111827', borderColor: '#334155', borderWidth: 0.6 }},
          emphasis: {{ itemStyle: {{ areaColor: '#1e293b' }}, label: {{ show: false }} }},
          label: {{ show: false }}
        }},
        series: [{{
          type: 'scatter', coordinateSystem: 'geo',
          symbolSize: function(val){{ return val[2] > 0 ? Math.max(28, Math.min(60, 22 + val[2] * 6)) : 12; }},
          data: scatterData,
          label: {{
            show: true, position: 'top', distance: 8,
            formatter: function(p){{ return p.value[2] > 0 ? (p.name + '\\n' + p.value[2]) : p.name; }},
            fontSize: 12, fontWeight: 700, color: '#fff',
            backgroundColor: 'rgba(15,23,42,.85)', padding: [4, 8], borderRadius: 6, lineHeight: 15,
          }},
          itemStyle: {{ borderColor: '#fff', borderWidth: 1.5, shadowBlur: 8, shadowColor: 'rgba(0,0,0,.4)' }},
        }}]
      }});
      window.addEventListener('resize', function(){{ chart.resize(); }});
    }})
    .catch(function(err){{
      document.getElementById('wmap-msg').textContent = 'Map data unavailable — check network access.';
    }});
</script>
</body></html>"""
            st.components.v1.html(_region_map_html, height=430, scrolling=False)

            if active_regions:
                st.caption("📍 " + "  ·  ".join(
                    f"**{k}**: {v} idea(s) ({round(v/total_region_count*100,1)}%)"
                    for k, v in active_regions.items()
                ))
            else:
                st.caption("No ideas with a region assigned yet.")
            if no_region_count:
                st.caption(f"ℹ️ {no_region_count} idea(s) have no region assigned and are excluded.")

        # ── Second Row: Ideation Workflow Tree (full width, horizontal) ──
        st.markdown("##### 🌳 Ideation Workflow Tree")
        def cs(cat,st_): return len([i for i in ideas if i.get("category")==cat and i.get("status")==st_])
        def rs(r): return len([i for i in ideas if i.get("status")=="Rejected" and i.get("rejection_reason")==r])
        def add_label_boxes(node):
            color = node.get("itemStyle",{}).get("color","#FFFFFF")
            # Larger, cleaner label boxes — bigger font, generous padding,
            # a touch of letter-spacing and a subtle border so each node
            # reads clearly at normal zoom without a jagged edge.
            node["label"] = {"show":True,"backgroundColor":color,"color":"#FFFFFF",
                             "borderRadius":7,"padding":[8,14],"position":"inside",
                             "align":"center","fontSize":14,"fontWeight":"bold",
                             "fontFamily":"Inter, sans-serif","lineHeight":18,
                             "borderColor":"rgba(255,255,255,.35)","borderWidth":1}
            for child in node.get("children",[]): add_label_boxes(child)
        tree_data = {
            "name":f"Ideation ({total})","itemStyle":{"color":"#1a4fad"},
            "children":[
                {"name":f"Triage / Feasibility Study\n(Queued: {cnt('Assigned')})","itemStyle":{"color":"#1a4fad"},
                 "children":[
                     {"name":f"Accepted ({cnt('WIP')+cnt('UAT')+cnt('Completed')})","itemStyle":{"color":"#059669"},
                      "children":[
                          {"name":f"WIP ({cnt('WIP')+cnt('UAT')})","itemStyle":{"color":"#0d9488"}},
                          {"name":f"Deployed ({cnt('Completed')})","itemStyle":{"color":"#059669"}},
                      ]},
                     {"name":f"Rejected ({cnt('Rejected')})","itemStyle":{"color":"#dc2626"},
                      "children":[
                          {"name":f"Technical ({rs('Technical Rejection')})","itemStyle":{"color":"#ef4444"}},
                          {"name":f"Business ({rs('Business Rejection')})","itemStyle":{"color":"#f97316"}},
                      ]},
                 ]},
            ]
        }
        add_label_boxes(tree_data)
        st_echarts({
            "backgroundColor":"transparent",
            "tooltip":{"trigger":"item","triggerOn":"mousemove","textStyle":{"fontSize":13}},
            "series":[{"type":"tree","data":[tree_data],
                       "top":"8%","left":"12%","bottom":"8%","right":"22%",
                       "orient":"LR",   # horizontal flow
                       "symbol":"rect","symbolSize":1,
                       "nodeGap": 32,"layerPadding": 90,
                       "lineStyle":{"color":"#f97316","width":2.5,"curveness":0.35},
                       "label":{"position":"left","verticalAlign":"middle","align":"right","fontSize":14},
                       "leaves":{"label":{"position":"right","verticalAlign":"middle","align":"left","fontSize":13}},
                       "emphasis":{"focus":"descendant"},
                       "expandAndCollapse":True,"animationDuration":550,"initialTreeDepth":2}]
        }, height="420px")



    # ══════════════════════════════════════════════════════════════════════
    # PAGE 3 — IDEA MANAGEMENT
    # ══════════════════════════════════════════════════════════════════════
    elif dashboard_view == "Idea Management":
        # ── All Ideas table + Search + CSV (moved to top, fixed height) ──
        with st.container(border=True):
            st.markdown("##### 📄 All Ideas")
            search = st.text_input("🔎 Search ideas", placeholder="Filter by name, project, status…")
            import pandas as pd
            cols_show = ["idea_name","name","project","category","automation_category","status",
                         "priority_label","assigned_engineer","roi"]
            cols_show_tail = ["sprint_start","delivery_date","customer","region","created_date"]
            rows = []
            for i in ideas:
                row = {c: i.get(c,"") for c in cols_show}
                fd = i.get("feasibility_data", {}) or {}
                draft = fd.get("_draft", {}) or {}
                try:
                    baseline_raw = fd.get("baseline_process_time", draft.get("baseline_process_time"))
                    baseline = float(baseline_raw or 0) if baseline_raw not in (None, "") else None
                except:
                    baseline = None
                try:
                    newp_raw = fd.get("new_process_time", draft.get("new_process_time"))
                    newp = float(newp_raw or 0) if newp_raw not in (None, "") else None
                except:
                    newp = None
                freq_val = fd.get("freq", draft.get("freq","Daily"))
                if baseline is not None and newp is not None and baseline > newp:
                    savings_per_occ = baseline - newp
                else:
                    try:
                        savings_per_occ = float(fd.get("manual", 0) or 0)
                    except:
                        savings_per_occ = 0.0
                annual_saved = idea_hours(i)

                row["Baseline (hrs)"] = baseline if baseline is not None else ""
                row["New (hrs)"] = newp if newp is not None else ""
                row["Savings/occ (hrs)"] = round(savings_per_occ, 2)
                row["Annual Saved Hrs"] = round(annual_saved, 1)
                row["roi"] = f"{idea_roi(i):.2f}%"
                try:
                    auto_eff_raw = fd.get("eng", None)
                    auto_eff = float(auto_eff_raw) if auto_eff_raw not in (None, "") else None
                except:
                    auto_eff = None
                row["Automation Effort (hrs)"] = round(auto_eff, 1) if auto_eff is not None else ""
                row["Saving Hours"] = round(idea_hours(i), 1)
                row.update({c: i.get(c,"") for c in cols_show_tail})
                rows.append(row)
            df = pd.DataFrame(rows)
            if search:
                mask = df.apply(lambda r: r.astype(str).str.contains(search, case=False).any(), axis=1)
                df   = df[mask]
            st.dataframe(df, use_container_width=True, hide_index=True, height=350)
            csv_buf = io.StringIO()
            df.to_csv(csv_buf, index=False)
            st.download_button("⬇️ Download CSV", csv_buf.getvalue(), "turbodrive_ideas.csv", "text/csv")

        # ── Kanban Board ──────────────────────────────────────────────────────
        with st.container(border=True):
            st.markdown("##### 📋 Kanban Board")
            render_kanban_board(ideas)

    # ══════════════════════════════════════════════════════════════════════
    # PAGE 4 — WORKFLOW  (full vertical flow diagram, scrollable — not
    # squeezed into a horizontal layout; this is the same detailed diagram
    # used on the standalone Workflow page, shown here inside the tab.)
    # ══════════════════════════════════════════════════════════════════════
    elif dashboard_view == "Workflow":
        _wf_html = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>EFS Turbo Drive — Automation Workflow</title>
<link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;600;700;800&family=Inter:wght@300;400;500;600&display=swap" rel="stylesheet"/>
<style>
*{margin:0;padding:0;box-sizing:border-box;}
html,body{background:#070b14;color:#e2e8f0;font-family:'Inter',sans-serif;min-height:100vh;overflow-x:hidden;}
#bg{position:fixed;inset:0;z-index:0;opacity:.28;pointer-events:none;}

/* ── Page shell ── */
.page{position:relative;z-index:1;padding:32px 40px 72px;max-width:1120px;margin:0 auto;}

/* ── Header ── */
.hdr{display:flex;align-items:flex-start;justify-content:space-between;
     margin-bottom:36px;padding-bottom:22px;
     border-bottom:1px solid rgba(0,212,255,.13);}
.hdr-left{}
.badge{display:inline-block;padding:5px 13px;border-radius:20px;
       background:rgba(0,212,255,.08);border:1px solid rgba(0,212,255,.28);
       font-family:'Space Grotesk',sans-serif;font-size:10px;font-weight:700;
       letter-spacing:2px;color:#00D4FF;text-transform:uppercase;margin-bottom:10px;}
.hdr-title{font-family:'Space Grotesk',sans-serif;font-size:clamp(20px,2.6vw,30px);
           font-weight:800;background:linear-gradient(100deg,#00D4FF,#8B5CF6 55%,#10B981);
           -webkit-background-clip:text;background-clip:text;color:transparent;line-height:1.2;}
.hdr-sub{font-size:12px;color:#475569;margin-top:5px;}
.legend{display:flex;flex-direction:column;gap:7px;align-items:flex-end;}
.leg{display:flex;align-items:center;gap:7px;font-size:10.5px;color:#64748b;font-weight:500;}
.ld{width:11px;height:11px;border-radius:3px;}

/* ── SVG wrapper ── */
.svg-wrap{background:rgba(255,255,255,.016);border:1px solid rgba(0,212,255,.08);
          border-radius:20px;padding:28px 20px;overflow:hidden;}

/* ── Bottom row cards ── */
.outcome-row{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-top:22px;}
.ocard{background:rgba(255,255,255,.03);border-radius:14px;padding:16px 18px;
       border:1.5px solid rgba(255,255,255,.07);
       display:flex;align-items:center;gap:13px;
       transition:border-color .25s,box-shadow .25s;}
.ocard:hover{border-color:rgba(0,212,255,.35);box-shadow:0 0 22px rgba(0,212,255,.12);}
.ocard.v:hover{border-color:rgba(139,92,246,.35);box-shadow:0 0 22px rgba(139,92,246,.12);}
.ocard.g:hover{border-color:rgba(16,185,129,.35);box-shadow:0 0 22px rgba(16,185,129,.12);}
.ocard-icon{font-size:26px;flex-shrink:0;}
.ocard-title{font-family:'Space Grotesk',sans-serif;font-size:13px;font-weight:700;}
.ocard-sub{font-size:10px;color:#475569;margin-top:3px;line-height:1.5;}

/* ── Step strip ── */
.step-strip{display:flex;margin-top:22px;
            background:rgba(255,255,255,.02);border:1px solid rgba(255,255,255,.05);
            border-radius:14px;overflow:hidden;}
.step{flex:1;text-align:center;padding:12px 6px;
      border-right:1px solid rgba(255,255,255,.05);}
.step:last-child{border-right:none;}
.step-n{font-family:'Space Grotesk',sans-serif;font-size:17px;font-weight:800;}
.step-l{font-size:9px;color:#475569;margin-top:2px;font-weight:500;line-height:1.4;}

/* ── Footer ── */
.foot{display:flex;justify-content:space-between;align-items:center;
      margin-top:40px;padding-top:16px;border-top:1px solid rgba(255,255,255,.04);
      font-size:10.5px;color:#1e293b;flex-wrap:wrap;gap:8px;}

/* ── Animations ── */
@keyframes gPulse{0%,100%{filter:drop-shadow(0 0 4px rgba(0,212,255,.3));}
                  50%{filter:drop-shadow(0 0 12px rgba(0,212,255,.7));}}
@keyframes vPulse{0%,100%{filter:drop-shadow(0 0 4px rgba(139,92,246,.3));}
                  50%{filter:drop-shadow(0 0 12px rgba(139,92,246,.7));}}
@keyframes spin{from{transform-origin:50% 50%;transform:rotate(0deg);}
                to{transform-origin:50% 50%;transform:rotate(360deg);}}
</style>
</head>
<body>
<canvas id="bg"></canvas>
<div class="page">

  <!-- Header -->
  <div class="hdr">
    <div class="hdr-left">
      <div class="badge">EFS · ALTEN Engineering Services</div>
      <div class="hdr-title">Turbo Drive — Automation Workflow</div>
      <div class="hdr-sub">Agile · Sprint-based · Continuous Improvement &nbsp;|&nbsp; Sensitivity: C1-Internal</div>
    </div>
    <div class="legend">
      <div class="leg"><div class="ld" style="background:#00D4FF;box-shadow:0 0 5px #00D4FF;"></div>Process / Action</div>
      <div class="leg"><div class="ld" style="background:#8B5CF6;border-radius:50%;box-shadow:0 0 5px #8B5CF6;"></div>Decision Gate</div>
      <div class="leg"><div class="ld" style="background:#10B981;box-shadow:0 0 5px #10B981;"></div>Outcome</div>
      <div class="leg"><div class="ld" style="background:#ef4444;box-shadow:0 0 5px #ef4444;"></div>Reject / Park</div>
    </div>
  </div>

  <!-- SVG Diagram -->
  <div class="svg-wrap">
  <svg id="wf" viewBox="0 0 1060 2450" xmlns="http://www.w3.org/2000/svg"
       style="width:100%;height:auto;display:block;">
  <defs>
    <!-- Arrow markers -->
    <marker id="ab" markerWidth="7" markerHeight="7" refX="5" refY="3.5" orient="auto">
      <path d="M0,0.5 L0,6.5 L7,3.5z" fill="#00D4FF"/>
    </marker>
    <marker id="av" markerWidth="7" markerHeight="7" refX="5" refY="3.5" orient="auto">
      <path d="M0,0.5 L0,6.5 L7,3.5z" fill="#8B5CF6"/>
    </marker>
    <marker id="ag" markerWidth="7" markerHeight="7" refX="5" refY="3.5" orient="auto">
      <path d="M0,0.5 L0,6.5 L7,3.5z" fill="#10B981"/>
    </marker>
    <marker id="ar" markerWidth="7" markerHeight="7" refX="5" refY="3.5" orient="auto">
      <path d="M0,0.5 L0,6.5 L7,3.5z" fill="#ef4444"/>
    </marker>
    <marker id="ao" markerWidth="7" markerHeight="7" refX="5" refY="3.5" orient="auto">
      <path d="M0,0.5 L0,6.5 L7,3.5z" fill="#fb923c"/>
    </marker>

    <!-- Filters -->
    <filter id="fb" x="-60%" y="-60%" width="220%" height="220%">
      <feGaussianBlur stdDeviation="5" result="b"/>
      <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
    <filter id="fv" x="-60%" y="-60%" width="220%" height="220%">
      <feGaussianBlur stdDeviation="5" result="b"/>
      <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
    <filter id="fg" x="-60%" y="-60%" width="220%" height="220%">
      <feGaussianBlur stdDeviation="5" result="b"/>
      <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
    <filter id="fr" x="-60%" y="-60%" width="220%" height="220%">
      <feGaussianBlur stdDeviation="4" result="b"/>
      <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>

    <!-- Gradients -->
    <linearGradient id="cylg" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#021a30"/>
      <stop offset="45%" stop-color="#0a2d4a"/>
      <stop offset="100%" stop-color="#021a30"/>
    </linearGradient>
    <radialGradient id="globeg" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#1a0a3d"/>
      <stop offset="100%" stop-color="#0a0618"/>
    </radialGradient>
    <linearGradient id="arrowg" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#00D4FF" stop-opacity="0.7"/>
      <stop offset="50%" stop-color="#8B5CF6" stop-opacity="0.9"/>
      <stop offset="100%" stop-color="#10B981" stop-opacity="0.7"/>
    </linearGradient>
  </defs>

  <!-- ================================================================ -->
  <!-- COLUMN GUIDES: main spine x=530, left branch x=200, right x=780 -->
  <!-- ================================================================ -->

  <!-- ─── 1. IDEA INTAKE — TURBO DRIVE CYLINDER (top, cx=530, y=30) ─── -->
  <g filter="url(#fb)" style="animation:gPulse 3s ease-in-out infinite;">
    <!-- Cylinder top ellipse -->
    <ellipse cx="530" cy="58" rx="72" ry="22" fill="#0a2d4a" stroke="#00D4FF" stroke-width="1.8"/>
    <!-- Cylinder body -->
    <rect x="458" y="58" width="144" height="180" fill="url(#cylg)"/>
    <!-- Cylinder bottom ellipse -->
    <ellipse cx="530" cy="238" rx="72" ry="22" fill="#071824" stroke="rgba(0,212,255,.5)" stroke-width="1.5"/>
    <!-- Side lines -->
    <line x1="458" y1="58" x2="458" y2="238" stroke="#00D4FF" stroke-width="1.8"/>
    <line x1="602" y1="58" x2="602" y2="238" stroke="#00D4FF" stroke-width="1.8"/>
    <!-- Shine -->
    <line x1="472" y1="70" x2="472" y2="226" stroke="rgba(0,212,255,.18)" stroke-width="3"/>
    <!-- Labels -->
    <text x="530" y="140" text-anchor="middle" font-family="Space Grotesk"
          font-size="17" font-weight="800" fill="#00D4FF">Turbo Drive</text>
    <text x="530" y="162" text-anchor="middle" font-family="Inter"
          font-size="10" fill="rgba(0,212,255,.6)">IDEA INTAKE</text>
  </g>
  <circle cx="472" cy="70" r="12" fill="#071824" stroke="#00D4FF" stroke-width="1.4"/>
  <text x="472" y="74" text-anchor="middle" font-family="Space Grotesk" font-size="10" font-weight="800" fill="#00D4FF">01</text>
  <text x="618" y="144" font-family="Inter" font-size="9" fill="rgba(255,255,255,.4)">Owner:</text>
  <text x="618" y="157" font-family="Space Grotesk" font-size="9.5" font-weight="700" fill="#00D4FF">User</text>

  <!-- Arrow: Cylinder → Initial Screening -->
  <line x1="530" y1="260" x2="530" y2="302" stroke="#00D4FF" stroke-width="2"
        marker-end="url(#ab)"/>
  <circle r="5" fill="#00D4FF" opacity=".9">
    <animateMotion dur="1.6s" repeatCount="indefinite"
      path="M530,260 V302"/>
    <animate attributeName="opacity" values="0;1;1;0" dur="1.6s" repeatCount="indefinite"/>
  </circle>

  <!-- ─── 2. INITIAL SCREENING — RECTANGLE (y=302) ─── -->
  <g filter="url(#fv)">
    <rect x="390" y="302" width="280" height="68" rx="13"
          fill="#110e28" stroke="#8B5CF6" stroke-width="1.8"/>
    <text x="530" y="330" text-anchor="middle" font-family="Space Grotesk"
          font-size="14" font-weight="700" fill="#c4b5fd">🔍 Initial Screening</text>
    <text x="530" y="349" text-anchor="middle" font-family="Inter"
          font-size="10" fill="#64748b">PL / SPL Review · Relevance check</text>
    <text x="530" y="362" text-anchor="middle" font-family="Inter"
          font-size="10" fill="#64748b">Category · Feasibility signal</text>
  </g>
  <circle cx="404" cy="316" r="12" fill="#110e28" stroke="#8B5CF6" stroke-width="1.4"/>
  <text x="404" y="320" text-anchor="middle" font-family="Space Grotesk" font-size="10" font-weight="800" fill="#c4b5fd">02</text>
  <text x="682" y="332" font-family="Inter" font-size="9" fill="rgba(255,255,255,.4)">Owner:</text>
  <text x="682" y="345" font-family="Space Grotesk" font-size="9.5" font-weight="700" fill="#c4b5fd">PL/SPL</text>

  <!-- Arrow: Screening → Decision diamond -->
  <line x1="530" y1="370" x2="530" y2="412" stroke="#8B5CF6" stroke-width="2"
        marker-end="url(#av)"/>
  <circle r="5" fill="#8B5CF6">
    <animateMotion dur="1.4s" repeatCount="indefinite" begin=".3s"
      path="M530,370 V412"/>
    <animate attributeName="opacity" values="0;1;1;0" dur="1.4s" repeatCount="indefinite" begin=".3s"/>
  </circle>

  <!-- ─── DECISION 1: PL/SPL Approve? (diamond, cx=530, cy=462) ─── -->
  <g filter="url(#fv)" style="animation:vPulse 3.5s ease-in-out infinite 0.5s;">
    <polygon points="530,412 620,462 530,512 440,462"
             fill="#0e0b20" stroke="#8B5CF6" stroke-width="2"/>
    <text x="530" y="457" text-anchor="middle" font-family="Space Grotesk"
          font-size="11" font-weight="700" fill="#e2e8f0">Approved?</text>
    <text x="530" y="472" text-anchor="middle" font-family="Space Grotesk"
          font-size="10" fill="#8B5CF6">PL/SPL Gate</text>
    <!-- YES label -->
    <text x="544" y="504" font-family="Space Grotesk" font-size="10"
          font-weight="700" fill="#10B981">YES</text>
    <!-- NO label -->
    <text x="344" y="466" font-family="Space Grotesk" font-size="10"
          font-weight="700" fill="#ef4444">NO</text>
  </g>

  <!-- NO branch → Reject/Park (left) -->
  <path d="M440,462 H240 V512" stroke="#ef4444" stroke-width="1.6" fill="none"
        stroke-dasharray="5 3" marker-end="url(#ar)" opacity=".75"/>
  <text x="310" y="454" font-family="Space Grotesk" font-size="9.5"
        fill="#ef4444" font-weight="700">NO</text>

  <!-- REJECT/PARK 1 (x=160, y=512) -->
  <g filter="url(#fr)">
    <rect x="160" y="512" width="160" height="52" rx="10"
          fill="#200a0a" stroke="#ef4444" stroke-width="1.6"/>
    <text x="240" y="534" text-anchor="middle" font-family="Space Grotesk"
          font-size="12" font-weight="700" fill="#ef4444">✕ Reject / Park</text>
    <text x="240" y="551" text-anchor="middle" font-family="Inter"
          font-size="9" fill="#64748b">Idea closed or deferred</text>
  </g>

  <!-- YES → Business Impact Assessment -->
  <line x1="530" y1="512" x2="530" y2="558" stroke="#00D4FF" stroke-width="2"
        marker-end="url(#ab)"/>
  <circle r="5" fill="#00D4FF">
    <animateMotion dur="1.3s" repeatCount="indefinite" begin=".6s"
      path="M530,512 V558"/>
    <animate attributeName="opacity" values="0;1;1;0" dur="1.3s" repeatCount="indefinite" begin=".6s"/>
  </circle>

  <!-- ─── 3. BUSINESS IMPACT ASSESSMENT (y=558) ─── -->
  <g filter="url(#fb)">
    <rect x="385" y="558" width="290" height="64" rx="13"
          fill="#061824" stroke="#00D4FF" stroke-width="1.8"/>
    <text x="530" y="582" text-anchor="middle" font-family="Space Grotesk"
          font-size="13" font-weight="700" fill="#00D4FF">📊 Business Impact Assessment</text>
    <text x="530" y="599" text-anchor="middle" font-family="Inter"
          font-size="9.5" fill="#64748b">Value · Complexity · Priority · Alignment</text>
    <text x="530" y="613" text-anchor="middle" font-family="Inter"
          font-size="9.5" fill="#64748b">Sponsor identification · Success criteria</text>
  </g>
  <circle cx="399" cy="572" r="12" fill="#061824" stroke="#00D4FF" stroke-width="1.4"/>
  <text x="399" y="576" text-anchor="middle" font-family="Space Grotesk" font-size="10" font-weight="800" fill="#00D4FF">03</text>
  <text x="686" y="588" font-family="Inter" font-size="9" fill="rgba(255,255,255,.4)">Owner:</text>
  <text x="686" y="601" font-family="Space Grotesk" font-size="9.5" font-weight="700" fill="#00D4FF">PL/SPL</text>

  <!-- Arrow → VSM Required? -->
  <line x1="530" y1="622" x2="530" y2="664" stroke="#8B5CF6" stroke-width="2"
        marker-end="url(#av)"/>
  <circle r="5" fill="#8B5CF6">
    <animateMotion dur="1.2s" repeatCount="indefinite" begin=".9s"
      path="M530,622 V664"/>
    <animate attributeName="opacity" values="0;1;1;0" dur="1.2s" repeatCount="indefinite" begin=".9s"/>
  </circle>

  <!-- ─── DECISION 2: VSM Required? (cx=530, cy=714) ─── -->
  <g filter="url(#fv)" style="animation:vPulse 3.5s ease-in-out infinite 1s;">
    <polygon points="530,664 618,714 530,764 442,714"
             fill="#0e0b20" stroke="#8B5CF6" stroke-width="2"/>
    <text x="530" y="709" text-anchor="middle" font-family="Space Grotesk"
          font-size="11" font-weight="700" fill="#e2e8f0">VSM</text>
    <text x="530" y="724" text-anchor="middle" font-family="Space Grotesk"
          font-size="10" fill="#8B5CF6">Required?</text>
    <!-- Labels -->
    <text x="462" y="706" font-family="Space Grotesk" font-size="9.5"
          font-weight="700" fill="#10B981">NO</text>
    <text x="624" y="706" font-family="Space Grotesk" font-size="9.5"
          font-weight="700" fill="#10B981">YES</text>
  </g>
  <circle cx="452" cy="678" r="12" fill="#0e0b20" stroke="#8B5CF6" stroke-width="1.4"/>
  <text x="452" y="682" text-anchor="middle" font-family="Space Grotesk" font-size="10" font-weight="800" fill="#c4b5fd">04</text>

  <!-- YES → VSM Workshop (right branch) -->
  <path d="M618,714 H760 V788" stroke="#10B981" stroke-width="1.7" fill="none"
        marker-end="url(#ag)" opacity=".85"/>
  <circle r="5" fill="#10B981">
    <animateMotion dur="1.8s" repeatCount="indefinite" begin=".2s"
      path="M618,714 H760 V788"/>
    <animate attributeName="opacity" values="0;1;1;0" dur="1.8s" repeatCount="indefinite" begin=".2s"/>
  </circle>

  <!-- ─── VSM WORKSHOP (right, x=670, y=788) ─── -->
  <g filter="url(#fg)">
    <rect x="670" y="788" width="190" height="80" rx="12"
          fill="#061e14" stroke="#10B981" stroke-width="1.8"/>
    <text x="765" y="814" text-anchor="middle" font-family="Space Grotesk"
          font-size="12" font-weight="700" fill="#10B981">🧠 VSM Workshop</text>
    <text x="765" y="832" text-anchor="middle" font-family="Inter"
          font-size="9" fill="#64748b">Brainstorming · Value stream map</text>
    <text x="765" y="847" text-anchor="middle" font-family="Inter"
          font-size="9" fill="#64748b">Waste identification · Future state</text>
    <text x="765" y="860" text-anchor="middle" font-family="Inter"
          font-size="9" fill="#64748b">Stakeholder alignment</text>
  </g>
  <circle cx="682" cy="800" r="12" fill="#061e14" stroke="#10B981" stroke-width="1.4"/>
  <text x="682" y="804" text-anchor="middle" font-family="Space Grotesk" font-size="10" font-weight="800" fill="#10B981">05</text>
  <text x="765" y="878" text-anchor="middle" font-family="Inter" font-size="8.5" fill="rgba(255,255,255,.4)">Owner: Stakeholders + Engineer</text>

  <!-- VSM → Feasibility (merge back to spine) -->
  <path d="M765,868 V906 H530 V930" stroke="#10B981" stroke-width="1.5" fill="none"
        stroke-dasharray="5 3" marker-end="url(#ab)" opacity=".6"/>

  <!-- NO → direct to Feasibility -->
  <line x1="530" y1="764" x2="530" y2="930" stroke="#00D4FF" stroke-width="2"
        marker-end="url(#ab)"/>
  <circle r="5" fill="#00D4FF">
    <animateMotion dur="2s" repeatCount="indefinite" begin="1.1s"
      path="M530,764 V930"/>
    <animate attributeName="opacity" values="0;1;1;0" dur="2s" repeatCount="indefinite" begin="1.1s"/>
  </circle>

  <!-- ─── 4. FEASIBILITY STUDY (y=930) ─── -->
  <g filter="url(#fb)">
    <rect x="380" y="930" width="300" height="68" rx="13"
          fill="#061824" stroke="#00D4FF" stroke-width="1.8"/>
    <text x="530" y="956" text-anchor="middle" font-family="Space Grotesk"
          font-size="13" font-weight="700" fill="#00D4FF">📋 Feasibility Study</text>
    <text x="530" y="973" text-anchor="middle" font-family="Inter"
          font-size="9.5" fill="#64748b">ROI · Risk · Effort estimation</text>
    <text x="530" y="988" text-anchor="middle" font-family="Inter"
          font-size="9.5" fill="#64748b">Automation category · Tech approach</text>
  </g>
  <circle cx="394" cy="944" r="12" fill="#061824" stroke="#00D4FF" stroke-width="1.4"/>
  <text x="394" y="948" text-anchor="middle" font-family="Space Grotesk" font-size="10" font-weight="800" fill="#00D4FF">06</text>
  <text x="700" y="960" font-family="Inter" font-size="9" fill="rgba(255,255,255,.4)">Owner:</text>
  <text x="700" y="973" font-family="Space Grotesk" font-size="9.5" font-weight="700" fill="#00D4FF">Automation Engineer</text>

  <!-- Arrow → Prioritization Matrix -->
  <line x1="530" y1="998" x2="530" y2="1036" stroke="#00D4FF" stroke-width="2"
        marker-end="url(#ab)"/>
  <circle r="5" fill="#00D4FF">
    <animateMotion dur="1.3s" repeatCount="indefinite" begin="1.4s"
      path="M530,998 V1036"/>
    <animate attributeName="opacity" values="0;1;1;0" dur="1.3s" repeatCount="indefinite" begin="1.4s"/>
  </circle>

  <!-- ─── 5. PRIORITIZATION MATRIX (y=1036) ─── -->
  <g>
    <rect x="370" y="1036" width="320" height="64" rx="13"
          fill="#0f0a1e" stroke="#8B5CF6" stroke-width="1.8"/>
    <text x="530" y="1060" text-anchor="middle" font-family="Space Grotesk"
          font-size="13" font-weight="700" fill="#a78bfa">📌 Prioritization Matrix</text>
    <!-- Three priority chips -->
    <rect x="393" y="1073" width="72" height="18" rx="9"
          fill="rgba(239,68,68,.15)" stroke="rgba(239,68,68,.4)" stroke-width="1"/>
    <text x="429" y="1086" text-anchor="middle" font-family="Space Grotesk"
          font-size="9" font-weight="700" fill="#ef4444">HIGH</text>
    <rect x="481" y="1073" width="72" height="18" rx="9"
          fill="rgba(251,146,60,.12)" stroke="rgba(251,146,60,.4)" stroke-width="1"/>
    <text x="517" y="1086" text-anchor="middle" font-family="Space Grotesk"
          font-size="9" font-weight="700" fill="#fb923c">MEDIUM</text>
    <rect x="569" y="1073" width="72" height="18" rx="9"
          fill="rgba(100,116,139,.15)" stroke="rgba(100,116,139,.4)" stroke-width="1"/>
    <text x="605" y="1086" text-anchor="middle" font-family="Space Grotesk"
          font-size="9" font-weight="700" fill="#94a3b8">LOW</text>
  </g>
  <circle cx="384" cy="1050" r="12" fill="#0f0a1e" stroke="#8B5CF6" stroke-width="1.4"/>
  <text x="384" y="1054" text-anchor="middle" font-family="Space Grotesk" font-size="10" font-weight="800" fill="#a78bfa">07</text>
  <text x="690" y="1058" font-family="Inter" font-size="9" fill="rgba(255,255,255,.4)">Owner:</text>
  <text x="690" y="1071" font-family="Space Grotesk" font-size="9.5" font-weight="700" fill="#a78bfa">PL/SPL</text>

  <!-- Arrow → Management Approval -->
  <line x1="530" y1="1100" x2="530" y2="1136" stroke="#8B5CF6" stroke-width="2"
        marker-end="url(#av)"/>
  <circle r="5" fill="#8B5CF6">
    <animateMotion dur="1.2s" repeatCount="indefinite" begin="1.7s"
      path="M530,1100 V1136"/>
    <animate attributeName="opacity" values="0;1;1;0" dur="1.2s" repeatCount="indefinite" begin="1.7s"/>
  </circle>

  <!-- ─── DECISION 3: Management Approval / PL-SPL Sign-off (cx=530, cy=1186) ─── -->
  <g filter="url(#fv)" style="animation:vPulse 3.5s ease-in-out infinite 1.5s;">
    <polygon points="530,1136 628,1186 530,1236 432,1186"
             fill="#0e0b20" stroke="#8B5CF6" stroke-width="2"/>
    <text x="530" y="1180" text-anchor="middle" font-family="Space Grotesk"
          font-size="11" font-weight="700" fill="#e2e8f0">Management</text>
    <text x="530" y="1196" text-anchor="middle" font-family="Space Grotesk"
          font-size="10" fill="#8B5CF6">Approval</text>
    <text x="544" y="1228" font-family="Space Grotesk" font-size="9.5"
          font-weight="700" fill="#10B981">YES</text>
    <text x="344" y="1190" font-family="Space Grotesk" font-size="9.5"
          font-weight="700" fill="#ef4444">NO</text>
  </g>
  <circle cx="452" cy="1150" r="12" fill="#0e0b20" stroke="#8B5CF6" stroke-width="1.4"/>
  <text x="452" y="1154" text-anchor="middle" font-family="Space Grotesk" font-size="10" font-weight="800" fill="#c4b5fd">08</text>
  <text x="640" y="1150" text-anchor="middle" font-family="Inter" font-size="8.5" fill="rgba(255,255,255,.4)">Owner: Management</text>
  <text x="640" y="1162" text-anchor="middle" font-family="Inter" font-size="8.5" fill="rgba(255,255,255,.4)">&amp; PL/SPL</text>

  <!-- NO → Reject/Park 2 (left) -->
  <path d="M432,1186 H240 V1236" stroke="#ef4444" stroke-width="1.6" fill="none"
        stroke-dasharray="5 3" marker-end="url(#ar)" opacity=".75"/>
  <g filter="url(#fr)">
    <rect x="160" y="1236" width="160" height="50" rx="10"
          fill="#200a0a" stroke="#ef4444" stroke-width="1.6"/>
    <text x="240" y="1258" text-anchor="middle" font-family="Space Grotesk"
          font-size="12" font-weight="700" fill="#ef4444">✕ Reject / Park</text>
    <text x="240" y="1275" text-anchor="middle" font-family="Inter"
          font-size="9" fill="#64748b">Idea not approved</text>
  </g>
  <text x="318" y="1178" font-family="Space Grotesk" font-size="9.5"
        fill="#ef4444" font-weight="700">NO</text>

  <!-- YES → Requirement Gathering -->
  <line x1="530" y1="1236" x2="530" y2="1272" stroke="#00D4FF" stroke-width="2"
        marker-end="url(#ab)"/>
  <circle r="5" fill="#00D4FF">
    <animateMotion dur="1.2s" repeatCount="indefinite" begin="2s"
      path="M530,1236 V1272"/>
    <animate attributeName="opacity" values="0;1;1;0" dur="1.2s" repeatCount="indefinite" begin="2s"/>
  </circle>

  <!-- ─── 6. REQUIREMENT GATHERING (y=1272) ─── -->
  <g filter="url(#fb)">
    <rect x="378" y="1272" width="304" height="64" rx="13"
          fill="#061824" stroke="#00D4FF" stroke-width="1.8"/>
    <text x="530" y="1296" text-anchor="middle" font-family="Space Grotesk"
          font-size="13" font-weight="700" fill="#00D4FF">📝 Requirement Gathering</text>
    <text x="530" y="1313" text-anchor="middle" font-family="Inter"
          font-size="9.5" fill="#64748b">User stories · Acceptance criteria</text>
    <text x="530" y="1327" text-anchor="middle" font-family="Inter"
          font-size="9.5" fill="#64748b">Scope · Integration points · Dependencies</text>
  </g>
  <circle cx="392" cy="1288" r="12" fill="#061824" stroke="#00D4FF" stroke-width="1.4"/>
  <text x="392" y="1292" text-anchor="middle" font-family="Space Grotesk" font-size="10" font-weight="800" fill="#00D4FF">09</text>
  <text x="696" y="1304" font-family="Inter" font-size="8.5" fill="rgba(255,255,255,.4)">Owner: Engineer +</text>
  <text x="696" y="1316" font-family="Inter" font-size="8.5" fill="rgba(255,255,255,.4)">Business User</text>

  <!-- ================================================================ -->
  <!-- ================================================================ -->
  <!-- AGILE SPRINT BLOCK — circular loop style (Image 2 reference)   -->
  <!-- Horizontal arrow bar: Initiation → UAT                          -->
  <!-- Circular arrows above: Develop and test ↔ Plan and design       -->
  <!-- ================================================================ -->

  <!-- Arrow: Req Gathering → Sprint block -->
  <line x1="530" y1="1336" x2="530" y2="1370" stroke="#8B5CF6" stroke-width="2"
        marker-end="url(#av)"/>
  <circle r="4.5" fill="#8B5CF6">
    <animateMotion dur="1.1s" repeatCount="indefinite" path="M530,1336 V1370"/>
    <animate attributeName="opacity" values="0;1;1;0" dur="1.1s" repeatCount="indefinite"/>
  </circle>

  <!-- Sprint outer container -->
  <rect x="220" y="1370" width="620" height="450" rx="18"
        fill="rgba(139,92,246,.035)" stroke="rgba(139,92,246,.18)" stroke-width="1.5"/>
  <text x="530" y="1394" text-anchor="middle" font-family="Space Grotesk"
        font-size="9" font-weight="700" fill="rgba(139,92,246,.5)"
        letter-spacing="3">2-WEEK SPRINT CYCLE</text>

  <!-- ── CIRCULAR LOOP (centre cx=530, cy=1570, r=130) ─────────────── -->
  <!-- Outer glow ring -->
  <circle cx="530" cy="1570" r="132"
          fill="none" stroke="rgba(139,92,246,.1)" stroke-width="20"/>

  <!-- Clockwise arc: top-right quadrant — "Plan and design" side (blue) -->
  <path d="M 530 1438 A 132 132 0 0 1 662 1570"
        fill="none" stroke="#00D4FF" stroke-width="14"
        stroke-linecap="round" opacity=".85">
    <animate attributeName="stroke-opacity" values=".6;1;.6" dur="2.4s" repeatCount="indefinite"/>
  </path>
  <!-- Clockwise arc: bottom-right → bottom-left quadrant — "Develop and test" side (violet) -->
  <path d="M 662 1570 A 132 132 0 1 1 530 1438"
        fill="none" stroke="#8B5CF6" stroke-width="14"
        stroke-linecap="round" opacity=".85">
    <animate attributeName="stroke-opacity" values=".6;1;.6" dur="2.4s" repeatCount="indefinite" begin="1.2s"/>
  </path>

  <!-- Arrow heads on the circle (clockwise direction) -->
  <!-- Top arrowhead (Plan side → going clockwise, pointing right-down) -->
  <polygon points="530,1437 519,1456 541,1456"
           fill="#00D4FF" transform="rotate(30,530,1445)"/>
  <!-- Bottom arrowhead (Develop side → going clockwise, pointing left-up) -->
  <polygon points="530,1703 519,1684 541,1684"
           fill="#8B5CF6" transform="rotate(30,530,1695)"/>

  <!-- Animated dot travelling clockwise around ring -->
  <circle r="7" fill="#00D4FF" filter="url(#fb)" opacity=".9">
    <animateMotion dur="5s" repeatCount="indefinite"
      path="M530,1438 A132,132 0 1,1 529.9,1438"/>
  </circle>
  <circle r="5" fill="#8B5CF6" filter="url(#fv)" opacity=".8">
    <animateMotion dur="5s" repeatCount="indefinite" begin="-2.5s"
      path="M530,1438 A132,132 0 1,1 529.9,1438"/>
  </circle>

  <!-- Centre circle (white inner, like Image 2) -->
  <circle cx="530" cy="1570" r="68" fill="#0a0f1e" stroke="rgba(255,255,255,.06)" stroke-width="1.5"/>

  <!-- ── LABELS around the circle ──────────────────────────────────── -->
  <!-- "Development" — LEFT side -->
  <circle cx="230" cy="1524" r="12" fill="#0a0f1e" stroke="#8B5CF6" stroke-width="1.4"/>
  <text x="230" y="1528" text-anchor="middle" font-family="Space Grotesk" font-size="10" font-weight="800" fill="#a78bfa">11</text>
  <text x="328" y="1558" text-anchor="middle" font-family="Space Grotesk"
        font-size="13" font-weight="700" fill="#a78bfa">Development</text>
  <text x="328" y="1576" text-anchor="middle" font-family="Inter"
        font-size="8.5" fill="rgba(255,255,255,.4)">Owner: Automation Engineer</text>

  <!-- "Plan &amp; Design" — RIGHT side -->
  <circle cx="830" cy="1524" r="12" fill="#0a0f1e" stroke="#00D4FF" stroke-width="1.4"/>
  <text x="830" y="1528" text-anchor="middle" font-family="Space Grotesk" font-size="10" font-weight="800" fill="#00D4FF">10</text>
  <text x="732" y="1558" text-anchor="middle" font-family="Space Grotesk"
        font-size="13" font-weight="700" fill="#00D4FF">Plan &amp; Design</text>
  <text x="732" y="1576" text-anchor="middle" font-family="Inter"
        font-size="8.5" fill="rgba(255,255,255,.4)">Owner: Automation Engineer</text>

  <!-- Centre label: Sprint phases stacked -->
  <text x="530" y="1556" text-anchor="middle" font-family="Space Grotesk"
        font-size="10" font-weight="700" fill="#e2e8f0">Sprint</text>
  <text x="530" y="1572" text-anchor="middle" font-family="Space Grotesk"
        font-size="10" font-weight="700" fill="#e2e8f0">Cycle</text>
  <text x="530" y="1592" text-anchor="middle" font-family="Inter"
        font-size="8.5" fill="#475569">· SIT ↔ UAT ·</text>

  <!-- ── HORIZONTAL ARROW BAR: Initiation → UAT (like Image 2) ────── -->
  <!-- Background arrow shape -->
  <defs>
    <linearGradient id="bargrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="rgba(0,212,255,.35)"/>
      <stop offset="55%" stop-color="rgba(0,212,255,.25)"/>
      <stop offset="100%" stop-color="rgba(16,185,129,.45)"/>
    </linearGradient>
  </defs>
  <!-- Arrow bar body -->
  <path d="M 270 1730 H 760 L 790 1762 L 760 1794 H 270 Z"
        fill="url(#bargrad)" stroke="rgba(0,212,255,.3)" stroke-width="1.2"/>
  <!-- Arrow shimmer -->
  <path d="M 270 1730 H 760 L 790 1762 L 760 1794 H 270 Z"
        fill="url(#bargrad)" opacity=".4">
    <animate attributeName="opacity" values=".2;.5;.2" dur="2.5s" repeatCount="indefinite"/>
  </path>

  <!-- Divider line between Initiation and UAT (at 55% width) -->
  <line x1="554" y1="1732" x2="554" y2="1792" stroke="rgba(255,255,255,.18)" stroke-width="1.2"/>

  <!-- SIT label (left section) -->
  <text x="412" y="1750" text-anchor="middle" font-family="Space Grotesk"
        font-size="13" font-weight="700" fill="#e2e8f0">SIT</text>
  <text x="412" y="1786" text-anchor="middle" font-family="Inter"
        font-size="8" fill="rgba(255,255,255,.45)">Owner: Automation Engineer</text>

  <!-- UAT label (right section) -->
  <text x="672" y="1750" text-anchor="middle" font-family="Space Grotesk"
        font-size="13" font-weight="700" fill="#10B981">UAT</text>
  <text x="672" y="1786" text-anchor="middle" font-family="Inter"
        font-size="8" fill="rgba(255,255,255,.45)">Owner: Business User</text>

  <circle cx="288" cy="1740" r="11" fill="#070b14" stroke="#00D4FF" stroke-width="1.3"/>
  <text x="288" y="1744" text-anchor="middle" font-family="Space Grotesk" font-size="9.5" font-weight="800" fill="#00D4FF">12</text>
  <circle cx="775" cy="1740" r="11" fill="#070b14" stroke="#10B981" stroke-width="1.3"/>
  <text x="775" y="1744" text-anchor="middle" font-family="Space Grotesk" font-size="9.5" font-weight="800" fill="#10B981">13</text>

  <!-- "Two Weeks Sprint" label below bar -->
  <text x="530" y="1814" text-anchor="middle" font-family="Space Grotesk"
        font-size="11" fill="rgba(139,92,246,.65)" font-weight="600"
        letter-spacing="1">Two Weeks Sprint</text>

  <!-- Animated dots moving along the bar (left to right) -->
  <circle r="5" fill="#00D4FF" opacity=".8">
    <animateMotion dur="2.2s" repeatCount="indefinite"
      path="M270,1762 H785"/>
    <animate attributeName="opacity" values="0;1;1;0" dur="2.2s" repeatCount="indefinite"/>
  </circle>
  <circle r="4" fill="#10B981" opacity=".7">
    <animateMotion dur="2.2s" repeatCount="indefinite" begin="-1.1s"
      path="M270,1762 H785"/>
    <animate attributeName="opacity" values="0;.8;.8;0" dur="2.2s" repeatCount="indefinite" begin="-1.1s"/>
  </circle>

  <!-- FAIL branch: from left end of bar → Rework Sprint -->
  <path d="M 270 1762 H 160 V 1850" stroke="#ef4444" stroke-width="1.5" fill="none"
        stroke-dasharray="5 3" marker-end="url(#ar)" opacity=".7"/>
  <text x="185" y="1755" font-family="Space Grotesk" font-size="9"
        fill="#ef4444" font-weight="700">FAIL</text>

  <!-- REWORK SPRINT -->
  <g filter="url(#fr)">
    <rect x="80" y="1850" width="160" height="54" rx="11"
          fill="#1a0a10" stroke="#ef4444" stroke-width="1.5"/>
    <text x="160" y="1873" text-anchor="middle" font-family="Space Grotesk"
          font-size="11.5" font-weight="700" fill="#f87171">🔁 Rework Sprint</text>
    <text x="160" y="1890" text-anchor="middle" font-family="Inter"
          font-size="9" fill="#64748b">Fix defects · Retest</text>
  </g>
  <!-- Rework loop back to circle top -->
  <path d="M 160 1850 V 1570 H 270"
        stroke="#ef4444" stroke-width="1.2" fill="none"
        stroke-dasharray="4 3" marker-end="url(#av)" opacity=".4"/>

  <!-- PASS: from right tip of bar → Go Live -->
  <text x="808" y="1756" font-family="Space Grotesk" font-size="9"
        fill="#10B981" font-weight="700">PASS</text>
  <path d="M 790 1762 H 830 V 1920 H 684"
        stroke="#10B981" stroke-width="2" fill="none"
        marker-end="url(#ag)"/>
  <circle r="5" fill="#10B981">
    <animateMotion dur="2.4s" repeatCount="indefinite" begin=".5s"
      path="M790,1762 H830 V1920 H684"/>
    <animate attributeName="opacity" values="0;1;1;0" dur="2.4s" repeatCount="indefinite" begin=".5s"/>
  </circle>


  <!-- 13. GO LIVE -->
  <g filter="url(#fg)">
    <rect x="376" y="1920" width="308" height="72" rx="14" fill="#061e14" stroke="#10B981" stroke-width="2"/>
    <rect x="376" y="1920" width="308" height="72" rx="14" fill="none" stroke="#10B981" stroke-width="1.2" opacity=".3">
      <animate attributeName="opacity" values=".1;.5;.1" dur="3s" repeatCount="indefinite"/>
    </rect>
    <text x="530" y="1952" text-anchor="middle" font-family="Space Grotesk" font-size="15" font-weight="800" fill="#10B981">🚀 Go Live</text>
    <text x="530" y="1970" text-anchor="middle" font-family="Inter" font-size="9.5" fill="#64748b">Solution deployed to production</text>
    <text x="530" y="1984" text-anchor="middle" font-family="Inter" font-size="9.5" fill="#64748b">Handover to operations · Stakeholder sign-off</text>
  </g>
  <circle cx="394" cy="1936" r="12" fill="#061e14" stroke="#10B981" stroke-width="1.4"/>
  <text x="394" y="1940" text-anchor="middle" font-family="Space Grotesk" font-size="10" font-weight="800" fill="#10B981">14</text>
  <text x="662" y="1948" font-family="Inter" font-size="8.5" fill="rgba(255,255,255,.4)">Owner:</text>
  <text x="662" y="1960" font-family="Space Grotesk" font-size="9.5" font-weight="700" fill="#10B981">Automation Engineer</text>

  <!-- Arrow Go Live → Hypercare -->
  <line x1="530" y1="1992" x2="530" y2="2034" stroke="#00D4FF" stroke-width="2" marker-end="url(#ab)"/>
  <circle r="5" fill="#00D4FF">
    <animateMotion dur="1.4s" repeatCount="indefinite" begin=".4s" path="M530,1992 V2034"/>
    <animate attributeName="opacity" values="0;1;1;0" dur="1.4s" repeatCount="indefinite" begin=".4s"/>
  </circle>

  <!-- 14. HYPERCARE SUPPORT -->
  <g filter="url(#fb)">
    <rect x="376" y="2034" width="308" height="72" rx="14" fill="#051825" stroke="#00D4FF" stroke-width="1.8"/>
    <text x="530" y="2064" text-anchor="middle" font-family="Space Grotesk" font-size="14" font-weight="700" fill="#00D4FF">🛡️ Hypercare Support</text>
    <text x="530" y="2082" text-anchor="middle" font-family="Inter" font-size="9.5" fill="#64748b">Post-go-live monitoring · Hotfixes · User support</text>
    <text x="530" y="2096" text-anchor="middle" font-family="Inter" font-size="9.5" fill="#64748b">Incident resolution · Stabilisation period</text>
  </g>
  <circle cx="394" cy="2050" r="12" fill="#051825" stroke="#00D4FF" stroke-width="1.4"/>
  <text x="394" y="2054" text-anchor="middle" font-family="Space Grotesk" font-size="10" font-weight="800" fill="#00D4FF">15</text>
  <text x="662" y="2062" font-family="Inter" font-size="8.5" fill="rgba(255,255,255,.4)">Owner:</text>
  <text x="662" y="2074" font-family="Space Grotesk" font-size="9.5" font-weight="700" fill="#00D4FF">Automation Engineer</text>

  <!-- Arrow Hypercare → Benefits Tracking -->
  <line x1="530" y1="2106" x2="530" y2="2148" stroke="#00D4FF" stroke-width="2" marker-end="url(#ab)"/>
  <circle r="5" fill="#00D4FF">
    <animateMotion dur="1.4s" repeatCount="indefinite" begin=".8s" path="M530,2106 V2148"/>
    <animate attributeName="opacity" values="0;1;1;0" dur="1.4s" repeatCount="indefinite" begin=".8s"/>
  </circle>

  <!-- 15. BENEFITS TRACKING -->
  <g filter="url(#fb)">
    <rect x="348" y="2148" width="364" height="88" rx="14" fill="#051825" stroke="#00D4FF" stroke-width="1.8"/>
    <text x="530" y="2178" text-anchor="middle" font-family="Space Grotesk" font-size="14" font-weight="700" fill="#00D4FF">📈 Benefits Tracking</text>
    <text x="530" y="2196" text-anchor="middle" font-family="Inter" font-size="9.5" fill="#64748b">KPI measurement · Hours saved · Cost saved</text>
    <text x="530" y="2210" text-anchor="middle" font-family="Inter" font-size="9.5" fill="#64748b">ROI validation · Business value report</text>
    <rect x="366" y="2218" width="58" height="17" rx="8" fill="rgba(0,212,255,.12)" stroke="rgba(0,212,255,.35)" stroke-width="1"/>
    <text x="395" y="2230" text-anchor="middle" font-family="Space Grotesk" font-size="8.5" font-weight="700" fill="#00D4FF">KPI</text>
    <rect x="436" y="2218" width="82" height="17" rx="8" fill="rgba(16,185,129,.1)" stroke="rgba(16,185,129,.35)" stroke-width="1"/>
    <text x="477" y="2230" text-anchor="middle" font-family="Space Grotesk" font-size="8.5" font-weight="700" fill="#10B981">HRS SAVED</text>
    <rect x="530" y="2218" width="84" height="17" rx="8" fill="rgba(251,146,60,.1)" stroke="rgba(251,146,60,.35)" stroke-width="1"/>
    <text x="572" y="2230" text-anchor="middle" font-family="Space Grotesk" font-size="8.5" font-weight="700" fill="#fb923c">COST SAVED</text>
    <rect x="626" y="2218" width="58" height="17" rx="8" fill="rgba(139,92,246,.1)" stroke="rgba(139,92,246,.35)" stroke-width="1"/>
    <text x="655" y="2230" text-anchor="middle" font-family="Space Grotesk" font-size="8.5" font-weight="700" fill="#a78bfa">ROI</text>
  </g>
  <circle cx="366" cy="2166" r="12" fill="#051825" stroke="#00D4FF" stroke-width="1.4"/>
  <text x="366" y="2170" text-anchor="middle" font-family="Space Grotesk" font-size="10" font-weight="800" fill="#00D4FF">16</text>
  <text x="726" y="2178" font-family="Inter" font-size="8.5" fill="rgba(255,255,255,.4)">Owner:</text>
  <text x="726" y="2190" font-family="Space Grotesk" font-size="9.5" font-weight="700" fill="#00D4FF">PL/SPL</text>

  <!-- Arrow Benefits → Continuous Improvement -->
  <line x1="530" y1="2236" x2="530" y2="2278" stroke="#8B5CF6" stroke-width="2" marker-end="url(#av)"/>
  <circle r="5" fill="#8B5CF6">
    <animateMotion dur="1.4s" repeatCount="indefinite" begin="1.2s" path="M530,2236 V2278"/>
    <animate attributeName="opacity" values="0;1;1;0" dur="1.4s" repeatCount="indefinite" begin="1.2s"/>
  </circle>

  <!-- 16. CONTINUOUS IMPROVEMENT -->
  <g filter="url(#fv)">
    <rect x="348" y="2278" width="364" height="76" rx="14" fill="#0f0b22" stroke="#8B5CF6" stroke-width="2"/>
    <rect x="348" y="2278" width="364" height="76" rx="14" fill="none" stroke="#8B5CF6" stroke-width="1.2" opacity=".25">
      <animate attributeName="opacity" values=".1;.4;.1" dur="3.5s" repeatCount="indefinite"/>
    </rect>
    <text x="530" y="2310" text-anchor="middle" font-family="Space Grotesk" font-size="14" font-weight="700" fill="#a78bfa">🔄 Continuous Improvement</text>
    <text x="530" y="2328" text-anchor="middle" font-family="Inter" font-size="9.5" fill="#64748b">Review learnings · Identify next opportunities</text>
    <text x="530" y="2342" text-anchor="middle" font-family="Inter" font-size="9.5" fill="#64748b">Enhancement requests · Process optimisation</text>
  </g>
  <circle cx="394" cy="2296" r="12" fill="#0f0b22" stroke="#8B5CF6" stroke-width="1.4"/>
  <text x="394" y="2300" text-anchor="middle" font-family="Space Grotesk" font-size="10" font-weight="800" fill="#a78bfa">17</text>
  <text x="726" y="2308" font-family="Inter" font-size="8.5" fill="rgba(255,255,255,.4)">Owner:</text>
  <text x="726" y="2320" font-family="Space Grotesk" font-size="8.5" font-weight="700" fill="#a78bfa">All Stakeholders</text>

  <!-- LOOP BACK: CI → Turbo Drive (left-side arc) -->
  <defs>
    <linearGradient id="loopg" x1="0%" y1="100%" x2="0%" y2="0%">
      <stop offset="0%" stop-color="#8B5CF6"/>
      <stop offset="50%" stop-color="#00D4FF"/>
      <stop offset="100%" stop-color="#10B981"/>
    </linearGradient>
  </defs>
  <path d="M 420 2354 H 100 V 148 H 290"
        stroke="url(#loopg)" stroke-width="2.2" fill="none"
        stroke-dasharray="8 5" marker-end="url(#ao)" opacity=".6"/>
  <!-- Loop label rotated along the left rail -->
  <text x="88" y="1280" font-family="Space Grotesk" font-size="10"
        fill="rgba(139,92,246,.55)" font-weight="700" letter-spacing="2"
        transform="rotate(-90,88,1280)">NEW IDEA LOOP ↑</text>
  <!-- Animated dot travelling the loop -->
  <circle r="5.5" fill="#8B5CF6" opacity=".75">
    <animateMotion dur="7s" repeatCount="indefinite"
      path="M420,2354 H100 V148 H290"/>
    <animate attributeName="opacity" values="0;.75;.75;0" dur="7s" repeatCount="indefinite"/>
  </circle>

  </svg><!-- end SVG -->
  </div><!-- end svg-wrap -->


  <div class="foot">
    <span>© 2025 ALTEN Engineering Services · EFS Automation Team · EFS Turbo Drive</span>
    <span style="background:rgba(255,255,255,.03);padding:4px 12px;border-radius:20px;
          border:1px solid rgba(255,255,255,.05);">Sensitivity: C1-Internal</span>
  </div>
</div>

<script>
/* Particle canvas */
(function(){
  var c=document.getElementById('bg'),ctx=c.getContext('2d'),W,H,pts=[];
  function resize(){W=c.width=window.innerWidth;H=c.height=window.innerHeight;}
  resize(); window.addEventListener('resize',resize);
  for(var i=0;i<80;i++) pts.push({
    x:Math.random()*1920,y:Math.random()*1080,
    vx:(Math.random()-.5)*.22,vy:(Math.random()-.5)*.22,
    r:Math.random()*1.5+.3,
    col:Math.random()>.5?'0,212,255':'139,92,246'
  });
  function draw(){
    ctx.clearRect(0,0,W,H);
    pts.forEach(function(p){
      p.x+=p.vx; p.y+=p.vy;
      if(p.x<0)p.x=W; if(p.x>W)p.x=0;
      if(p.y<0)p.y=H; if(p.y>H)p.y=0;
      ctx.beginPath();
      ctx.arc(p.x,p.y,p.r,0,Math.PI*2);
      ctx.fillStyle='rgba('+p.col+',.5)';
      ctx.shadowColor='rgba('+p.col+',.35)';
      ctx.shadowBlur=5;
      ctx.fill();
    });
    for(var i=0;i<pts.length;i++)
      for(var j=i+1;j<pts.length;j++){
        var dx=pts[i].x-pts[j].x,dy=pts[i].y-pts[j].y,d=Math.sqrt(dx*dx+dy*dy);
        if(d<110){
          ctx.beginPath();
          ctx.moveTo(pts[i].x,pts[i].y);
          ctx.lineTo(pts[j].x,pts[j].y);
          ctx.strokeStyle='rgba(0,212,255,'+(1-d/110)*.07+')';
          ctx.lineWidth=.4; ctx.shadowBlur=0;
          ctx.stroke();
        }
      }
    requestAnimationFrame(draw);
  }
  draw();
})();
</script>
</body>
</html>
"""
        st.components.v1.html(_wf_html, height=2900, scrolling=True)

    render_copyright()

# ══════════════════════════════════════════════════════════════════════════════
#  PAGE: OTP LIST  (master lookup table — feeds Submit Idea autofill)
# ══════════════════════════════════════════════════════════════════════════════
def page_otp_list():
    page_header("OTP List 🔑")
    st.caption("Master lookup table. The OTP a user picks on **Submit Idea** auto-fills Project name, Business unit, PD and SPL/PL from this table.")
    otp_rows = get_otp_list()

    tab1, tab2, tab3 = st.tabs(["📋 OTP Table", "⬆️ Upload CSV", "➕ Add / Edit / Delete"])

    with tab1:
        st.markdown(f"**{len(otp_rows)} OTP entries**")
        if otp_rows:
            import pandas as pd
            df = pd.DataFrame([{
                "OTP":r.get("otp",""),
                "Project name":r.get("project_name",""),
                "Business unit":r.get("business_unit",""),
                "PD":r.get("pd",""),
                "SPL/PL":r.get("spl_pl",""),
            } for r in otp_rows])
            search = st.text_input("🔎 Search OTP list", placeholder="Filter by OTP, project, PD…", key="otp_search")
            if search:
                mask = df.apply(lambda r: r.astype(str).str.contains(search, case=False).any(), axis=1)
                df = df[mask]
            st.dataframe(df, use_container_width=True, hide_index=True)
            csv_buf = io.StringIO()
            df.to_csv(csv_buf, index=False)
            st.download_button("⬇️ Download CSV", csv_buf.getvalue(), "otp_list.csv", "text/csv")
        else:
            st.info("No OTP entries yet — add them via **Upload CSV** or **Add / Edit / Delete**.")

    with tab2:
        st.caption("CSV must include columns: **OTP, Project name, Business unit, PD, SPL/PL** (header names matched case-insensitively). Existing OTPs are updated; new OTPs are inserted.")
        upload = st.file_uploader("Upload OTP list CSV", type=["csv"], key="otp_csv_upload")
        if upload is not None:
            try:
                text   = upload.getvalue().decode("utf-8-sig")
                reader = csv.DictReader(io.StringIO(text))
                col_map = {}
                for h in (reader.fieldnames or []):
                    key = h.strip().lower()
                    if key == "otp": col_map[h] = "otp"
                    elif key in ("project name","project"): col_map[h] = "project_name"
                    elif key in ("business unit","businessunit"): col_map[h] = "business_unit"
                    elif key == "pd": col_map[h] = "pd"
                    elif key in ("spl/pl","spl_pl","splpl"): col_map[h] = "spl_pl"
                rows = []
                for raw in reader:
                    mapped = {v:(raw.get(k) or "").strip() for k,v in col_map.items()}
                    if mapped.get("otp"):
                        rows.append(mapped)
                if not rows:
                    st.error("No valid rows found — make sure the CSV has an 'OTP' column.")
                else:
                    st.info(f"Found {len(rows)} valid row(s) ready to import.")
                    if st.button(f"✅ Import {len(rows)} row(s)", key="otp_import_btn"):
                        for r in rows:
                            upsert_otp_row(r.get("otp",""), r.get("project_name",""),
                                          r.get("business_unit",""), r.get("pd",""), r.get("spl_pl",""))
                        st.success(f"Imported/updated {len(rows)} OTP entries.")
                        st.rerun()
            except Exception as e:
                st.error(f"Could not parse CSV: {e}")

    with tab3:
        st.markdown("##### Add or update a single OTP entry")
        with st.form("otp_add_form", clear_on_submit=True):
            otp_val   = st.text_input("OTP *")
            proj_val  = st.text_input("Project name")
            bu_val    = st.text_input("Business unit")
            pd_val    = st.text_input("PD")
            splpl_val = st.text_input("SPL/PL")
            if st.form_submit_button("💾 Save OTP Entry"):
                if not otp_val.strip():
                    st.error("OTP is required.")
                else:
                    upsert_otp_row(otp_val.strip(), proj_val.strip(), bu_val.strip(), pd_val.strip(), splpl_val.strip())
                    st.success(f"Saved OTP entry: {otp_val.strip()}")
                    st.rerun()

        if otp_rows:
            st.markdown("##### Existing entries")
            for r in otp_rows:
                with st.expander(f"🔑 {r.get('otp','')} — {r.get('project_name','-')}"):
                    st.markdown(f"**Business Unit:** {r.get('business_unit','-')}  |  **PD:** {r.get('pd','-')}  |  **SPL/PL:** {r.get('spl_pl','-')}")
                    if st.button("🗑 Delete", key=f"otp_del_{r.get('otp','')}"):
                        delete_otp_row(r.get("otp",""))
                        st.warning(f"Deleted OTP entry: {r.get('otp','')}")
                        st.rerun()

    render_copyright()

# ══════════════════════════════════════════════════════════════════════════════
#  PAGE: WORKFLOW
# ══════════════════════════════════════════════════════════════════════════════
def page_workflow():
    page_header("Workflow 🔀")
    _workflow_html = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>EFS Turbo Drive — Automation Workflow</title>
<link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;600;700;800&family=Inter:wght@300;400;500;600&display=swap" rel="stylesheet"/>
<style>
*{margin:0;padding:0;box-sizing:border-box;}
html,body{background:#070b14;color:#e2e8f0;font-family:'Inter',sans-serif;min-height:100vh;overflow-x:hidden;}
#bg{position:fixed;inset:0;z-index:0;opacity:.28;pointer-events:none;}

/* ── Page shell ── */
.page{position:relative;z-index:1;padding:32px 40px 72px;max-width:1120px;margin:0 auto;}

/* ── Header ── */
.hdr{display:flex;align-items:flex-start;justify-content:space-between;
     margin-bottom:36px;padding-bottom:22px;
     border-bottom:1px solid rgba(0,212,255,.13);}
.hdr-left{}
.badge{display:inline-block;padding:5px 13px;border-radius:20px;
       background:rgba(0,212,255,.08);border:1px solid rgba(0,212,255,.28);
       font-family:'Space Grotesk',sans-serif;font-size:10px;font-weight:700;
       letter-spacing:2px;color:#00D4FF;text-transform:uppercase;margin-bottom:10px;}
.hdr-title{font-family:'Space Grotesk',sans-serif;font-size:clamp(20px,2.6vw,30px);
           font-weight:800;background:linear-gradient(100deg,#00D4FF,#8B5CF6 55%,#10B981);
           -webkit-background-clip:text;background-clip:text;color:transparent;line-height:1.2;}
.hdr-sub{font-size:12px;color:#475569;margin-top:5px;}
.legend{display:flex;flex-direction:column;gap:7px;align-items:flex-end;}
.leg{display:flex;align-items:center;gap:7px;font-size:10.5px;color:#64748b;font-weight:500;}
.ld{width:11px;height:11px;border-radius:3px;}

/* ── SVG wrapper ── */
.svg-wrap{background:rgba(255,255,255,.016);border:1px solid rgba(0,212,255,.08);
          border-radius:20px;padding:28px 20px;overflow:hidden;}

/* ── Bottom row cards ── */
.outcome-row{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-top:22px;}
.ocard{background:rgba(255,255,255,.03);border-radius:14px;padding:16px 18px;
       border:1.5px solid rgba(255,255,255,.07);
       display:flex;align-items:center;gap:13px;
       transition:border-color .25s,box-shadow .25s;}
.ocard:hover{border-color:rgba(0,212,255,.35);box-shadow:0 0 22px rgba(0,212,255,.12);}
.ocard.v:hover{border-color:rgba(139,92,246,.35);box-shadow:0 0 22px rgba(139,92,246,.12);}
.ocard.g:hover{border-color:rgba(16,185,129,.35);box-shadow:0 0 22px rgba(16,185,129,.12);}
.ocard-icon{font-size:26px;flex-shrink:0;}
.ocard-title{font-family:'Space Grotesk',sans-serif;font-size:13px;font-weight:700;}
.ocard-sub{font-size:10px;color:#475569;margin-top:3px;line-height:1.5;}

/* ── Step strip ── */
.step-strip{display:flex;margin-top:22px;
            background:rgba(255,255,255,.02);border:1px solid rgba(255,255,255,.05);
            border-radius:14px;overflow:hidden;}
.step{flex:1;text-align:center;padding:12px 6px;
      border-right:1px solid rgba(255,255,255,.05);}
.step:last-child{border-right:none;}
.step-n{font-family:'Space Grotesk',sans-serif;font-size:17px;font-weight:800;}
.step-l{font-size:9px;color:#475569;margin-top:2px;font-weight:500;line-height:1.4;}

/* ── Footer ── */
.foot{display:flex;justify-content:space-between;align-items:center;
      margin-top:40px;padding-top:16px;border-top:1px solid rgba(255,255,255,.04);
      font-size:10.5px;color:#1e293b;flex-wrap:wrap;gap:8px;}

/* ── Animations ── */
@keyframes gPulse{0%,100%{filter:drop-shadow(0 0 4px rgba(0,212,255,.3));}
                  50%{filter:drop-shadow(0 0 12px rgba(0,212,255,.7));}}
@keyframes vPulse{0%,100%{filter:drop-shadow(0 0 4px rgba(139,92,246,.3));}
                  50%{filter:drop-shadow(0 0 12px rgba(139,92,246,.7));}}
@keyframes spin{from{transform-origin:50% 50%;transform:rotate(0deg);}
                to{transform-origin:50% 50%;transform:rotate(360deg);}}
</style>
</head>
<body>
<canvas id="bg"></canvas>
<div class="page">

  <!-- Header -->
  <div class="hdr">
    <div class="hdr-left">
      <div class="badge">EFS · ALTEN Engineering Services</div>
      <div class="hdr-title">Turbo Drive — Automation Workflow</div>
      <div class="hdr-sub">Agile · Sprint-based · Continuous Improvement &nbsp;|&nbsp; Sensitivity: C1-Internal</div>
    </div>
    <div class="legend">
      <div class="leg"><div class="ld" style="background:#00D4FF;box-shadow:0 0 5px #00D4FF;"></div>Process / Action</div>
      <div class="leg"><div class="ld" style="background:#8B5CF6;border-radius:50%;box-shadow:0 0 5px #8B5CF6;"></div>Decision Gate</div>
      <div class="leg"><div class="ld" style="background:#10B981;box-shadow:0 0 5px #10B981;"></div>Outcome</div>
      <div class="leg"><div class="ld" style="background:#ef4444;box-shadow:0 0 5px #ef4444;"></div>Reject / Park</div>
    </div>
  </div>

  <!-- SVG Diagram -->
  <div class="svg-wrap">
  <svg id="wf" viewBox="0 0 1060 2450" xmlns="http://www.w3.org/2000/svg"
       style="width:100%;height:auto;display:block;">
  <defs>
    <!-- Arrow markers -->
    <marker id="ab" markerWidth="7" markerHeight="7" refX="5" refY="3.5" orient="auto">
      <path d="M0,0.5 L0,6.5 L7,3.5z" fill="#00D4FF"/>
    </marker>
    <marker id="av" markerWidth="7" markerHeight="7" refX="5" refY="3.5" orient="auto">
      <path d="M0,0.5 L0,6.5 L7,3.5z" fill="#8B5CF6"/>
    </marker>
    <marker id="ag" markerWidth="7" markerHeight="7" refX="5" refY="3.5" orient="auto">
      <path d="M0,0.5 L0,6.5 L7,3.5z" fill="#10B981"/>
    </marker>
    <marker id="ar" markerWidth="7" markerHeight="7" refX="5" refY="3.5" orient="auto">
      <path d="M0,0.5 L0,6.5 L7,3.5z" fill="#ef4444"/>
    </marker>
    <marker id="ao" markerWidth="7" markerHeight="7" refX="5" refY="3.5" orient="auto">
      <path d="M0,0.5 L0,6.5 L7,3.5z" fill="#fb923c"/>
    </marker>

    <!-- Filters -->
    <filter id="fb" x="-60%" y="-60%" width="220%" height="220%">
      <feGaussianBlur stdDeviation="5" result="b"/>
      <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
    <filter id="fv" x="-60%" y="-60%" width="220%" height="220%">
      <feGaussianBlur stdDeviation="5" result="b"/>
      <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
    <filter id="fg" x="-60%" y="-60%" width="220%" height="220%">
      <feGaussianBlur stdDeviation="5" result="b"/>
      <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
    <filter id="fr" x="-60%" y="-60%" width="220%" height="220%">
      <feGaussianBlur stdDeviation="4" result="b"/>
      <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>

    <!-- Gradients -->
    <linearGradient id="cylg" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#021a30"/>
      <stop offset="45%" stop-color="#0a2d4a"/>
      <stop offset="100%" stop-color="#021a30"/>
    </linearGradient>
    <radialGradient id="globeg" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#1a0a3d"/>
      <stop offset="100%" stop-color="#0a0618"/>
    </radialGradient>
    <linearGradient id="arrowg" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#00D4FF" stop-opacity="0.7"/>
      <stop offset="50%" stop-color="#8B5CF6" stop-opacity="0.9"/>
      <stop offset="100%" stop-color="#10B981" stop-opacity="0.7"/>
    </linearGradient>
  </defs>

  <!-- ================================================================ -->
  <!-- COLUMN GUIDES: main spine x=530, left branch x=200, right x=780 -->
  <!-- ================================================================ -->

  <!-- ─── 1. IDEA INTAKE — TURBO DRIVE CYLINDER (top, cx=530, y=30) ─── -->
  <g filter="url(#fb)" style="animation:gPulse 3s ease-in-out infinite;">
    <!-- Cylinder top ellipse -->
    <ellipse cx="530" cy="58" rx="72" ry="22" fill="#0a2d4a" stroke="#00D4FF" stroke-width="1.8"/>
    <!-- Cylinder body -->
    <rect x="458" y="58" width="144" height="180" fill="url(#cylg)"/>
    <!-- Cylinder bottom ellipse -->
    <ellipse cx="530" cy="238" rx="72" ry="22" fill="#071824" stroke="rgba(0,212,255,.5)" stroke-width="1.5"/>
    <!-- Side lines -->
    <line x1="458" y1="58" x2="458" y2="238" stroke="#00D4FF" stroke-width="1.8"/>
    <line x1="602" y1="58" x2="602" y2="238" stroke="#00D4FF" stroke-width="1.8"/>
    <!-- Shine -->
    <line x1="472" y1="70" x2="472" y2="226" stroke="rgba(0,212,255,.18)" stroke-width="3"/>
    <!-- Labels -->
    <text x="530" y="140" text-anchor="middle" font-family="Space Grotesk"
          font-size="17" font-weight="800" fill="#00D4FF">Turbo Drive</text>
    <text x="530" y="162" text-anchor="middle" font-family="Inter"
          font-size="10" fill="rgba(0,212,255,.6)">IDEA INTAKE</text>
  </g>

  <!-- Arrow: Cylinder → Initial Screening -->
  <line x1="530" y1="260" x2="530" y2="302" stroke="#00D4FF" stroke-width="2"
        marker-end="url(#ab)"/>
  <circle r="5" fill="#00D4FF" opacity=".9">
    <animateMotion dur="1.6s" repeatCount="indefinite"
      path="M530,260 V302"/>
    <animate attributeName="opacity" values="0;1;1;0" dur="1.6s" repeatCount="indefinite"/>
  </circle>

  <!-- ─── 2. INITIAL SCREENING — RECTANGLE (y=302) ─── -->
  <g filter="url(#fv)">
    <rect x="390" y="302" width="280" height="68" rx="13"
          fill="#110e28" stroke="#8B5CF6" stroke-width="1.8"/>
    <text x="530" y="330" text-anchor="middle" font-family="Space Grotesk"
          font-size="14" font-weight="700" fill="#c4b5fd">🔍 Initial Screening</text>
    <text x="530" y="349" text-anchor="middle" font-family="Inter"
          font-size="10" fill="#64748b">PL / SPL Review · Relevance check</text>
    <text x="530" y="362" text-anchor="middle" font-family="Inter"
          font-size="10" fill="#64748b">Category · Feasibility signal</text>
  </g>

  <!-- Arrow: Screening → Decision diamond -->
  <line x1="530" y1="370" x2="530" y2="412" stroke="#8B5CF6" stroke-width="2"
        marker-end="url(#av)"/>
  <circle r="5" fill="#8B5CF6">
    <animateMotion dur="1.4s" repeatCount="indefinite" begin=".3s"
      path="M530,370 V412"/>
    <animate attributeName="opacity" values="0;1;1;0" dur="1.4s" repeatCount="indefinite" begin=".3s"/>
  </circle>

  <!-- ─── DECISION 1: PL/SPL Approve? (diamond, cx=530, cy=462) ─── -->
  <g filter="url(#fv)" style="animation:vPulse 3.5s ease-in-out infinite 0.5s;">
    <polygon points="530,412 620,462 530,512 440,462"
             fill="#0e0b20" stroke="#8B5CF6" stroke-width="2"/>
    <text x="530" y="457" text-anchor="middle" font-family="Space Grotesk"
          font-size="11" font-weight="700" fill="#e2e8f0">Approved?</text>
    <text x="530" y="472" text-anchor="middle" font-family="Space Grotesk"
          font-size="10" fill="#8B5CF6">PL/SPL Gate</text>
    <!-- YES label -->
    <text x="544" y="504" font-family="Space Grotesk" font-size="10"
          font-weight="700" fill="#10B981">YES</text>
    <!-- NO label -->
    <text x="344" y="466" font-family="Space Grotesk" font-size="10"
          font-weight="700" fill="#ef4444">NO</text>
  </g>

  <!-- NO branch → Reject/Park (left) -->
  <path d="M440,462 H240 V512" stroke="#ef4444" stroke-width="1.6" fill="none"
        stroke-dasharray="5 3" marker-end="url(#ar)" opacity=".75"/>
  <text x="310" y="454" font-family="Space Grotesk" font-size="9.5"
        fill="#ef4444" font-weight="700">NO</text>

  <!-- REJECT/PARK 1 (x=160, y=512) -->
  <g filter="url(#fr)">
    <rect x="160" y="512" width="160" height="52" rx="10"
          fill="#200a0a" stroke="#ef4444" stroke-width="1.6"/>
    <text x="240" y="534" text-anchor="middle" font-family="Space Grotesk"
          font-size="12" font-weight="700" fill="#ef4444">✕ Reject / Park</text>
    <text x="240" y="551" text-anchor="middle" font-family="Inter"
          font-size="9" fill="#64748b">Idea closed or deferred</text>
  </g>

  <!-- YES → Business Impact Assessment -->
  <line x1="530" y1="512" x2="530" y2="558" stroke="#00D4FF" stroke-width="2"
        marker-end="url(#ab)"/>
  <circle r="5" fill="#00D4FF">
    <animateMotion dur="1.3s" repeatCount="indefinite" begin=".6s"
      path="M530,512 V558"/>
    <animate attributeName="opacity" values="0;1;1;0" dur="1.3s" repeatCount="indefinite" begin=".6s"/>
  </circle>

  <!-- ─── 3. BUSINESS IMPACT ASSESSMENT (y=558) ─── -->
  <g filter="url(#fb)">
    <rect x="385" y="558" width="290" height="64" rx="13"
          fill="#061824" stroke="#00D4FF" stroke-width="1.8"/>
    <text x="530" y="582" text-anchor="middle" font-family="Space Grotesk"
          font-size="13" font-weight="700" fill="#00D4FF">📊 Business Impact Assessment</text>
    <text x="530" y="599" text-anchor="middle" font-family="Inter"
          font-size="9.5" fill="#64748b">Value · Complexity · Priority · Alignment</text>
    <text x="530" y="613" text-anchor="middle" font-family="Inter"
          font-size="9.5" fill="#64748b">Sponsor identification · Success criteria</text>
  </g>

  <!-- Arrow → VSM Required? -->
  <line x1="530" y1="622" x2="530" y2="664" stroke="#8B5CF6" stroke-width="2"
        marker-end="url(#av)"/>
  <circle r="5" fill="#8B5CF6">
    <animateMotion dur="1.2s" repeatCount="indefinite" begin=".9s"
      path="M530,622 V664"/>
    <animate attributeName="opacity" values="0;1;1;0" dur="1.2s" repeatCount="indefinite" begin=".9s"/>
  </circle>

  <!-- ─── DECISION 2: VSM Required? (cx=530, cy=714) ─── -->
  <g filter="url(#fv)" style="animation:vPulse 3.5s ease-in-out infinite 1s;">
    <polygon points="530,664 618,714 530,764 442,714"
             fill="#0e0b20" stroke="#8B5CF6" stroke-width="2"/>
    <text x="530" y="709" text-anchor="middle" font-family="Space Grotesk"
          font-size="11" font-weight="700" fill="#e2e8f0">VSM</text>
    <text x="530" y="724" text-anchor="middle" font-family="Space Grotesk"
          font-size="10" fill="#8B5CF6">Required?</text>
    <!-- Labels -->
    <text x="462" y="706" font-family="Space Grotesk" font-size="9.5"
          font-weight="700" fill="#10B981">NO</text>
    <text x="624" y="706" font-family="Space Grotesk" font-size="9.5"
          font-weight="700" fill="#10B981">YES</text>
  </g>

  <!-- YES → VSM Workshop (right branch) -->
  <path d="M618,714 H760 V788" stroke="#10B981" stroke-width="1.7" fill="none"
        marker-end="url(#ag)" opacity=".85"/>
  <circle r="5" fill="#10B981">
    <animateMotion dur="1.8s" repeatCount="indefinite" begin=".2s"
      path="M618,714 H760 V788"/>
    <animate attributeName="opacity" values="0;1;1;0" dur="1.8s" repeatCount="indefinite" begin=".2s"/>
  </circle>

  <!-- ─── VSM WORKSHOP (right, x=670, y=788) ─── -->
  <g filter="url(#fg)">
    <rect x="670" y="788" width="190" height="80" rx="12"
          fill="#061e14" stroke="#10B981" stroke-width="1.8"/>
    <text x="765" y="814" text-anchor="middle" font-family="Space Grotesk"
          font-size="12" font-weight="700" fill="#10B981">🧠 VSM Workshop</text>
    <text x="765" y="832" text-anchor="middle" font-family="Inter"
          font-size="9" fill="#64748b">Brainstorming · Value stream map</text>
    <text x="765" y="847" text-anchor="middle" font-family="Inter"
          font-size="9" fill="#64748b">Waste identification · Future state</text>
    <text x="765" y="860" text-anchor="middle" font-family="Inter"
          font-size="9" fill="#64748b">Stakeholder alignment</text>
  </g>

  <!-- VSM → Feasibility (merge back to spine) -->
  <path d="M765,868 V906 H530 V930" stroke="#10B981" stroke-width="1.5" fill="none"
        stroke-dasharray="5 3" marker-end="url(#ab)" opacity=".6"/>

  <!-- NO → direct to Feasibility -->
  <line x1="530" y1="764" x2="530" y2="930" stroke="#00D4FF" stroke-width="2"
        marker-end="url(#ab)"/>
  <circle r="5" fill="#00D4FF">
    <animateMotion dur="2s" repeatCount="indefinite" begin="1.1s"
      path="M530,764 V930"/>
    <animate attributeName="opacity" values="0;1;1;0" dur="2s" repeatCount="indefinite" begin="1.1s"/>
  </circle>

  <!-- ─── 4. FEASIBILITY STUDY (y=930) ─── -->
  <g filter="url(#fb)">
    <rect x="380" y="930" width="300" height="68" rx="13"
          fill="#061824" stroke="#00D4FF" stroke-width="1.8"/>
    <text x="530" y="956" text-anchor="middle" font-family="Space Grotesk"
          font-size="13" font-weight="700" fill="#00D4FF">📋 Feasibility Study</text>
    <text x="530" y="973" text-anchor="middle" font-family="Inter"
          font-size="9.5" fill="#64748b">ROI · Risk · Effort estimation</text>
    <text x="530" y="988" text-anchor="middle" font-family="Inter"
          font-size="9.5" fill="#64748b">Automation category · Tech approach</text>
  </g>

  <!-- Arrow → Prioritization Matrix -->
  <line x1="530" y1="998" x2="530" y2="1036" stroke="#00D4FF" stroke-width="2"
        marker-end="url(#ab)"/>
  <circle r="5" fill="#00D4FF">
    <animateMotion dur="1.3s" repeatCount="indefinite" begin="1.4s"
      path="M530,998 V1036"/>
    <animate attributeName="opacity" values="0;1;1;0" dur="1.3s" repeatCount="indefinite" begin="1.4s"/>
  </circle>

  <!-- ─── 5. PRIORITIZATION MATRIX (y=1036) ─── -->
  <g>
    <rect x="370" y="1036" width="320" height="64" rx="13"
          fill="#0f0a1e" stroke="#8B5CF6" stroke-width="1.8"/>
    <text x="530" y="1060" text-anchor="middle" font-family="Space Grotesk"
          font-size="13" font-weight="700" fill="#a78bfa">📌 Prioritization Matrix</text>
    <!-- Three priority chips -->
    <rect x="393" y="1073" width="72" height="18" rx="9"
          fill="rgba(239,68,68,.15)" stroke="rgba(239,68,68,.4)" stroke-width="1"/>
    <text x="429" y="1086" text-anchor="middle" font-family="Space Grotesk"
          font-size="9" font-weight="700" fill="#ef4444">HIGH</text>
    <rect x="481" y="1073" width="72" height="18" rx="9"
          fill="rgba(251,146,60,.12)" stroke="rgba(251,146,60,.4)" stroke-width="1"/>
    <text x="517" y="1086" text-anchor="middle" font-family="Space Grotesk"
          font-size="9" font-weight="700" fill="#fb923c">MEDIUM</text>
    <rect x="569" y="1073" width="72" height="18" rx="9"
          fill="rgba(100,116,139,.15)" stroke="rgba(100,116,139,.4)" stroke-width="1"/>
    <text x="605" y="1086" text-anchor="middle" font-family="Space Grotesk"
          font-size="9" font-weight="700" fill="#94a3b8">LOW</text>
  </g>

  <!-- Arrow → Management Approval -->
  <line x1="530" y1="1100" x2="530" y2="1136" stroke="#8B5CF6" stroke-width="2"
        marker-end="url(#av)"/>
  <circle r="5" fill="#8B5CF6">
    <animateMotion dur="1.2s" repeatCount="indefinite" begin="1.7s"
      path="M530,1100 V1136"/>
    <animate attributeName="opacity" values="0;1;1;0" dur="1.2s" repeatCount="indefinite" begin="1.7s"/>
  </circle>

  <!-- ─── DECISION 3: Management Approval / PL-SPL Sign-off (cx=530, cy=1186) ─── -->
  <g filter="url(#fv)" style="animation:vPulse 3.5s ease-in-out infinite 1.5s;">
    <polygon points="530,1136 628,1186 530,1236 432,1186"
             fill="#0e0b20" stroke="#8B5CF6" stroke-width="2"/>
    <text x="530" y="1180" text-anchor="middle" font-family="Space Grotesk"
          font-size="11" font-weight="700" fill="#e2e8f0">Management</text>
    <text x="530" y="1196" text-anchor="middle" font-family="Space Grotesk"
          font-size="10" fill="#8B5CF6">Approval</text>
    <text x="544" y="1228" font-family="Space Grotesk" font-size="9.5"
          font-weight="700" fill="#10B981">YES</text>
    <text x="344" y="1190" font-family="Space Grotesk" font-size="9.5"
          font-weight="700" fill="#ef4444">NO</text>
  </g>

  <!-- NO → Reject/Park 2 (left) -->
  <path d="M432,1186 H240 V1236" stroke="#ef4444" stroke-width="1.6" fill="none"
        stroke-dasharray="5 3" marker-end="url(#ar)" opacity=".75"/>
  <g filter="url(#fr)">
    <rect x="160" y="1236" width="160" height="50" rx="10"
          fill="#200a0a" stroke="#ef4444" stroke-width="1.6"/>
    <text x="240" y="1258" text-anchor="middle" font-family="Space Grotesk"
          font-size="12" font-weight="700" fill="#ef4444">✕ Reject / Park</text>
    <text x="240" y="1275" text-anchor="middle" font-family="Inter"
          font-size="9" fill="#64748b">Idea not approved</text>
  </g>
  <text x="318" y="1178" font-family="Space Grotesk" font-size="9.5"
        fill="#ef4444" font-weight="700">NO</text>

  <!-- YES → Requirement Gathering -->
  <line x1="530" y1="1236" x2="530" y2="1272" stroke="#00D4FF" stroke-width="2"
        marker-end="url(#ab)"/>
  <circle r="5" fill="#00D4FF">
    <animateMotion dur="1.2s" repeatCount="indefinite" begin="2s"
      path="M530,1236 V1272"/>
    <animate attributeName="opacity" values="0;1;1;0" dur="1.2s" repeatCount="indefinite" begin="2s"/>
  </circle>

  <!-- ─── 6. REQUIREMENT GATHERING (y=1272) ─── -->
  <g filter="url(#fb)">
    <rect x="378" y="1272" width="304" height="64" rx="13"
          fill="#061824" stroke="#00D4FF" stroke-width="1.8"/>
    <text x="530" y="1296" text-anchor="middle" font-family="Space Grotesk"
          font-size="13" font-weight="700" fill="#00D4FF">📝 Requirement Gathering</text>
    <text x="530" y="1313" text-anchor="middle" font-family="Inter"
          font-size="9.5" fill="#64748b">User stories · Acceptance criteria</text>
    <text x="530" y="1327" text-anchor="middle" font-family="Inter"
          font-size="9.5" fill="#64748b">Scope · Integration points · Dependencies</text>
  </g>

  <!-- ================================================================ -->
  <!-- ================================================================ -->
  <!-- AGILE SPRINT BLOCK — circular loop style (Image 2 reference)   -->
  <!-- Horizontal arrow bar: Initiation → UAT                          -->
  <!-- Circular arrows above: Develop and test ↔ Plan and design       -->
  <!-- ================================================================ -->

  <!-- Arrow: Req Gathering → Sprint block -->
  <line x1="530" y1="1336" x2="530" y2="1370" stroke="#8B5CF6" stroke-width="2"
        marker-end="url(#av)"/>
  <circle r="4.5" fill="#8B5CF6">
    <animateMotion dur="1.1s" repeatCount="indefinite" path="M530,1336 V1370"/>
    <animate attributeName="opacity" values="0;1;1;0" dur="1.1s" repeatCount="indefinite"/>
  </circle>

  <!-- Sprint outer container -->
  <rect x="220" y="1370" width="620" height="450" rx="18"
        fill="rgba(139,92,246,.035)" stroke="rgba(139,92,246,.18)" stroke-width="1.5"/>
  <text x="530" y="1394" text-anchor="middle" font-family="Space Grotesk"
        font-size="9" font-weight="700" fill="rgba(139,92,246,.5)"
        letter-spacing="3">2-WEEK SPRINT CYCLE</text>

  <!-- ── CIRCULAR LOOP (centre cx=530, cy=1570, r=130) ─────────────── -->
  <!-- Outer glow ring -->
  <circle cx="530" cy="1570" r="132"
          fill="none" stroke="rgba(139,92,246,.1)" stroke-width="20"/>

  <!-- Clockwise arc: top-right quadrant — "Plan and design" side (blue) -->
  <path d="M 530 1438 A 132 132 0 0 1 662 1570"
        fill="none" stroke="#00D4FF" stroke-width="14"
        stroke-linecap="round" opacity=".85">
    <animate attributeName="stroke-opacity" values=".6;1;.6" dur="2.4s" repeatCount="indefinite"/>
  </path>
  <!-- Clockwise arc: bottom-right → bottom-left quadrant — "Develop and test" side (violet) -->
  <path d="M 662 1570 A 132 132 0 1 1 530 1438"
        fill="none" stroke="#8B5CF6" stroke-width="14"
        stroke-linecap="round" opacity=".85">
    <animate attributeName="stroke-opacity" values=".6;1;.6" dur="2.4s" repeatCount="indefinite" begin="1.2s"/>
  </path>

  <!-- Arrow heads on the circle (clockwise direction) -->
  <!-- Top arrowhead (Plan side → going clockwise, pointing right-down) -->
  <polygon points="530,1437 519,1456 541,1456"
           fill="#00D4FF" transform="rotate(30,530,1445)"/>
  <!-- Bottom arrowhead (Develop side → going clockwise, pointing left-up) -->
  <polygon points="530,1703 519,1684 541,1684"
           fill="#8B5CF6" transform="rotate(30,530,1695)"/>

  <!-- Animated dot travelling clockwise around ring -->
  <circle r="7" fill="#00D4FF" filter="url(#fb)" opacity=".9">
    <animateMotion dur="5s" repeatCount="indefinite"
      path="M530,1438 A132,132 0 1,1 529.9,1438"/>
  </circle>
  <circle r="5" fill="#8B5CF6" filter="url(#fv)" opacity=".8">
    <animateMotion dur="5s" repeatCount="indefinite" begin="-2.5s"
      path="M530,1438 A132,132 0 1,1 529.9,1438"/>
  </circle>

  <!-- Centre circle (white inner, like Image 2) -->
  <circle cx="530" cy="1570" r="68" fill="#0a0f1e" stroke="rgba(255,255,255,.06)" stroke-width="1.5"/>

  <!-- ── LABELS around the circle ──────────────────────────────────── -->
  <!-- "Develop and test" — LEFT side -->
  <text x="328" y="1558" text-anchor="middle" font-family="Space Grotesk"
        font-size="13" font-weight="700" fill="#a78bfa">Develop</text>
  <text x="328" y="1576" text-anchor="middle" font-family="Space Grotesk"
        font-size="13" font-weight="700" fill="#a78bfa">and test</text>

  <!-- "Plan and design" — RIGHT side -->
  <text x="732" y="1558" text-anchor="middle" font-family="Space Grotesk"
        font-size="13" font-weight="700" fill="#00D4FF">Plan and</text>
  <text x="732" y="1576" text-anchor="middle" font-family="Space Grotesk"
        font-size="13" font-weight="700" fill="#00D4FF">design</text>

  <!-- Centre label: Sprint phases stacked -->
  <text x="530" y="1556" text-anchor="middle" font-family="Space Grotesk"
        font-size="10" font-weight="700" fill="#e2e8f0">Sprint</text>
  <text x="530" y="1572" text-anchor="middle" font-family="Space Grotesk"
        font-size="10" font-weight="700" fill="#e2e8f0">Planning</text>
  <text x="530" y="1592" text-anchor="middle" font-family="Inter"
        font-size="8.5" fill="#475569">· SIT Testing ·</text>

  <!-- ── HORIZONTAL ARROW BAR: Initiation → UAT (like Image 2) ────── -->
  <!-- Background arrow shape -->
  <defs>
    <linearGradient id="bargrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="rgba(0,212,255,.35)"/>
      <stop offset="55%" stop-color="rgba(0,212,255,.25)"/>
      <stop offset="100%" stop-color="rgba(16,185,129,.45)"/>
    </linearGradient>
  </defs>
  <!-- Arrow bar body -->
  <path d="M 270 1730 H 760 L 790 1762 L 760 1794 H 270 Z"
        fill="url(#bargrad)" stroke="rgba(0,212,255,.3)" stroke-width="1.2"/>
  <!-- Arrow shimmer -->
  <path d="M 270 1730 H 760 L 790 1762 L 760 1794 H 270 Z"
        fill="url(#bargrad)" opacity=".4">
    <animate attributeName="opacity" values=".2;.5;.2" dur="2.5s" repeatCount="indefinite"/>
  </path>

  <!-- Divider line between Initiation and UAT (at 55% width) -->
  <line x1="554" y1="1732" x2="554" y2="1792" stroke="rgba(255,255,255,.18)" stroke-width="1.2"/>

  <!-- Initiation label (left section) -->
  <text x="412" y="1768" text-anchor="middle" font-family="Space Grotesk"
        font-size="13" font-weight="700" fill="#e2e8f0">Initiation</text>

  <!-- UAT label (right section) -->
  <text x="672" y="1768" text-anchor="middle" font-family="Space Grotesk"
        font-size="13" font-weight="700" fill="#10B981">UAT</text>

  <!-- "Two Weeks Sprint" label below bar -->
  <text x="530" y="1814" text-anchor="middle" font-family="Space Grotesk"
        font-size="11" fill="rgba(139,92,246,.65)" font-weight="600"
        letter-spacing="1">Two Weeks Sprint</text>

  <!-- Animated dots moving along the bar (left to right) -->
  <circle r="5" fill="#00D4FF" opacity=".8">
    <animateMotion dur="2.2s" repeatCount="indefinite"
      path="M270,1762 H785"/>
    <animate attributeName="opacity" values="0;1;1;0" dur="2.2s" repeatCount="indefinite"/>
  </circle>
  <circle r="4" fill="#10B981" opacity=".7">
    <animateMotion dur="2.2s" repeatCount="indefinite" begin="-1.1s"
      path="M270,1762 H785"/>
    <animate attributeName="opacity" values="0;.8;.8;0" dur="2.2s" repeatCount="indefinite" begin="-1.1s"/>
  </circle>

  <!-- FAIL branch: from left end of bar → Rework Sprint -->
  <path d="M 270 1762 H 160 V 1850" stroke="#ef4444" stroke-width="1.5" fill="none"
        stroke-dasharray="5 3" marker-end="url(#ar)" opacity=".7"/>
  <text x="185" y="1755" font-family="Space Grotesk" font-size="9"
        fill="#ef4444" font-weight="700">FAIL</text>

  <!-- REWORK SPRINT -->
  <g filter="url(#fr)">
    <rect x="80" y="1850" width="160" height="54" rx="11"
          fill="#1a0a10" stroke="#ef4444" stroke-width="1.5"/>
    <text x="160" y="1873" text-anchor="middle" font-family="Space Grotesk"
          font-size="11.5" font-weight="700" fill="#f87171">🔁 Rework Sprint</text>
    <text x="160" y="1890" text-anchor="middle" font-family="Inter"
          font-size="9" fill="#64748b">Fix defects · Retest</text>
  </g>
  <!-- Rework loop back to circle top -->
  <path d="M 160 1850 V 1570 H 270"
        stroke="#ef4444" stroke-width="1.2" fill="none"
        stroke-dasharray="4 3" marker-end="url(#av)" opacity=".4"/>

  <!-- PASS: from right tip of bar → Go Live -->
  <text x="808" y="1756" font-family="Space Grotesk" font-size="9"
        fill="#10B981" font-weight="700">PASS</text>
  <path d="M 790 1762 H 830 V 1920 H 684"
        stroke="#10B981" stroke-width="2" fill="none"
        marker-end="url(#ag)"/>
  <circle r="5" fill="#10B981">
    <animateMotion dur="2.4s" repeatCount="indefinite" begin=".5s"
      path="M790,1762 H830 V1920 H684"/>
    <animate attributeName="opacity" values="0;1;1;0" dur="2.4s" repeatCount="indefinite" begin=".5s"/>
  </circle>


  <!-- 13. GO LIVE -->
  <g filter="url(#fg)">
    <rect x="376" y="1920" width="308" height="72" rx="14" fill="#061e14" stroke="#10B981" stroke-width="2"/>
    <rect x="376" y="1920" width="308" height="72" rx="14" fill="none" stroke="#10B981" stroke-width="1.2" opacity=".3">
      <animate attributeName="opacity" values=".1;.5;.1" dur="3s" repeatCount="indefinite"/>
    </rect>
    <text x="530" y="1952" text-anchor="middle" font-family="Space Grotesk" font-size="15" font-weight="800" fill="#10B981">🚀 Go Live</text>
    <text x="530" y="1970" text-anchor="middle" font-family="Inter" font-size="9.5" fill="#64748b">Solution deployed to production</text>
    <text x="530" y="1984" text-anchor="middle" font-family="Inter" font-size="9.5" fill="#64748b">Handover to operations · Stakeholder sign-off</text>
  </g>

  <!-- Arrow Go Live → Hypercare -->
  <line x1="530" y1="1992" x2="530" y2="2034" stroke="#00D4FF" stroke-width="2" marker-end="url(#ab)"/>
  <circle r="5" fill="#00D4FF">
    <animateMotion dur="1.4s" repeatCount="indefinite" begin=".4s" path="M530,1992 V2034"/>
    <animate attributeName="opacity" values="0;1;1;0" dur="1.4s" repeatCount="indefinite" begin=".4s"/>
  </circle>

  <!-- 14. HYPERCARE SUPPORT -->
  <g filter="url(#fb)">
    <rect x="376" y="2034" width="308" height="72" rx="14" fill="#051825" stroke="#00D4FF" stroke-width="1.8"/>
    <text x="530" y="2064" text-anchor="middle" font-family="Space Grotesk" font-size="14" font-weight="700" fill="#00D4FF">🛡️ Hypercare Support</text>
    <text x="530" y="2082" text-anchor="middle" font-family="Inter" font-size="9.5" fill="#64748b">Post-go-live monitoring · Hotfixes · User support</text>
    <text x="530" y="2096" text-anchor="middle" font-family="Inter" font-size="9.5" fill="#64748b">Incident resolution · Stabilisation period</text>
  </g>

  <!-- Arrow Hypercare → Benefits Tracking -->
  <line x1="530" y1="2106" x2="530" y2="2148" stroke="#00D4FF" stroke-width="2" marker-end="url(#ab)"/>
  <circle r="5" fill="#00D4FF">
    <animateMotion dur="1.4s" repeatCount="indefinite" begin=".8s" path="M530,2106 V2148"/>
    <animate attributeName="opacity" values="0;1;1;0" dur="1.4s" repeatCount="indefinite" begin=".8s"/>
  </circle>

  <!-- 15. BENEFITS TRACKING -->
  <g filter="url(#fb)">
    <rect x="348" y="2148" width="364" height="88" rx="14" fill="#051825" stroke="#00D4FF" stroke-width="1.8"/>
    <text x="530" y="2178" text-anchor="middle" font-family="Space Grotesk" font-size="14" font-weight="700" fill="#00D4FF">📈 Benefits Tracking</text>
    <text x="530" y="2196" text-anchor="middle" font-family="Inter" font-size="9.5" fill="#64748b">KPI measurement · Hours saved · Cost saved</text>
    <text x="530" y="2210" text-anchor="middle" font-family="Inter" font-size="9.5" fill="#64748b">ROI validation · Business value report</text>
    <rect x="366" y="2218" width="58" height="17" rx="8" fill="rgba(0,212,255,.12)" stroke="rgba(0,212,255,.35)" stroke-width="1"/>
    <text x="395" y="2230" text-anchor="middle" font-family="Space Grotesk" font-size="8.5" font-weight="700" fill="#00D4FF">KPI</text>
    <rect x="436" y="2218" width="82" height="17" rx="8" fill="rgba(16,185,129,.1)" stroke="rgba(16,185,129,.35)" stroke-width="1"/>
    <text x="477" y="2230" text-anchor="middle" font-family="Space Grotesk" font-size="8.5" font-weight="700" fill="#10B981">HRS SAVED</text>
    <rect x="530" y="2218" width="84" height="17" rx="8" fill="rgba(251,146,60,.1)" stroke="rgba(251,146,60,.35)" stroke-width="1"/>
    <text x="572" y="2230" text-anchor="middle" font-family="Space Grotesk" font-size="8.5" font-weight="700" fill="#fb923c">COST SAVED</text>
    <rect x="626" y="2218" width="58" height="17" rx="8" fill="rgba(139,92,246,.1)" stroke="rgba(139,92,246,.35)" stroke-width="1"/>
    <text x="655" y="2230" text-anchor="middle" font-family="Space Grotesk" font-size="8.5" font-weight="700" fill="#a78bfa">ROI</text>
  </g>

  <!-- Arrow Benefits → Continuous Improvement -->
  <line x1="530" y1="2236" x2="530" y2="2278" stroke="#8B5CF6" stroke-width="2" marker-end="url(#av)"/>
  <circle r="5" fill="#8B5CF6">
    <animateMotion dur="1.4s" repeatCount="indefinite" begin="1.2s" path="M530,2236 V2278"/>
    <animate attributeName="opacity" values="0;1;1;0" dur="1.4s" repeatCount="indefinite" begin="1.2s"/>
  </circle>

  <!-- 16. CONTINUOUS IMPROVEMENT -->
  <g filter="url(#fv)">
    <rect x="348" y="2278" width="364" height="76" rx="14" fill="#0f0b22" stroke="#8B5CF6" stroke-width="2"/>
    <rect x="348" y="2278" width="364" height="76" rx="14" fill="none" stroke="#8B5CF6" stroke-width="1.2" opacity=".25">
      <animate attributeName="opacity" values=".1;.4;.1" dur="3.5s" repeatCount="indefinite"/>
    </rect>
    <text x="530" y="2310" text-anchor="middle" font-family="Space Grotesk" font-size="14" font-weight="700" fill="#a78bfa">🔄 Continuous Improvement</text>
    <text x="530" y="2328" text-anchor="middle" font-family="Inter" font-size="9.5" fill="#64748b">Review learnings · Identify next opportunities</text>
    <text x="530" y="2342" text-anchor="middle" font-family="Inter" font-size="9.5" fill="#64748b">Enhancement requests · Process optimisation</text>
  </g>

  <!-- LOOP BACK: CI → Turbo Drive (left-side arc) -->
  <defs>
    <linearGradient id="loopg" x1="0%" y1="100%" x2="0%" y2="0%">
      <stop offset="0%" stop-color="#8B5CF6"/>
      <stop offset="50%" stop-color="#00D4FF"/>
      <stop offset="100%" stop-color="#10B981"/>
    </linearGradient>
  </defs>
  <path d="M 420 2354 H 100 V 148 H 290"
        stroke="url(#loopg)" stroke-width="2.2" fill="none"
        stroke-dasharray="8 5" marker-end="url(#ao)" opacity=".6"/>
  <!-- Loop label rotated along the left rail -->
  <text x="88" y="1280" font-family="Space Grotesk" font-size="10"
        fill="rgba(139,92,246,.55)" font-weight="700" letter-spacing="2"
        transform="rotate(-90,88,1280)">NEW IDEA LOOP ↑</text>
  <!-- Animated dot travelling the loop -->
  <circle r="5.5" fill="#8B5CF6" opacity=".75">
    <animateMotion dur="7s" repeatCount="indefinite"
      path="M420,2354 H100 V148 H290"/>
    <animate attributeName="opacity" values="0;.75;.75;0" dur="7s" repeatCount="indefinite"/>
  </circle>

  </svg><!-- end SVG -->
  </div><!-- end svg-wrap -->


  <div class="foot">
    <span>© 2025 ALTEN Engineering Services · EFS Automation Team · EFS Turbo Drive</span>
    <span style="background:rgba(255,255,255,.03);padding:4px 12px;border-radius:20px;
          border:1px solid rgba(255,255,255,.05);">Sensitivity: C1-Internal</span>
  </div>
</div>

<script>
/* Particle canvas */
(function(){
  var c=document.getElementById('bg'),ctx=c.getContext('2d'),W,H,pts=[];
  function resize(){W=c.width=window.innerWidth;H=c.height=window.innerHeight;}
  resize(); window.addEventListener('resize',resize);
  for(var i=0;i<80;i++) pts.push({
    x:Math.random()*1920,y:Math.random()*1080,
    vx:(Math.random()-.5)*.22,vy:(Math.random()-.5)*.22,
    r:Math.random()*1.5+.3,
    col:Math.random()>.5?'0,212,255':'139,92,246'
  });
  function draw(){
    ctx.clearRect(0,0,W,H);
    pts.forEach(function(p){
      p.x+=p.vx; p.y+=p.vy;
      if(p.x<0)p.x=W; if(p.x>W)p.x=0;
      if(p.y<0)p.y=H; if(p.y>H)p.y=0;
      ctx.beginPath();
      ctx.arc(p.x,p.y,p.r,0,Math.PI*2);
      ctx.fillStyle='rgba('+p.col+',.5)';
      ctx.shadowColor='rgba('+p.col+',.35)';
      ctx.shadowBlur=5;
      ctx.fill();
    });
    for(var i=0;i<pts.length;i++)
      for(var j=i+1;j<pts.length;j++){
        var dx=pts[i].x-pts[j].x,dy=pts[i].y-pts[j].y,d=Math.sqrt(dx*dx+dy*dy);
        if(d<110){
          ctx.beginPath();
          ctx.moveTo(pts[i].x,pts[i].y);
          ctx.lineTo(pts[j].x,pts[j].y);
          ctx.strokeStyle='rgba(0,212,255,'+(1-d/110)*.07+')';
          ctx.lineWidth=.4; ctx.shadowBlur=0;
          ctx.stroke();
        }
      }
    requestAnimationFrame(draw);
  }
  draw();
})();
</script>
</body>
</html>
    """
    st.components.v1.html(_workflow_html, height=2800, scrolling=True)
    render_copyright()

# ══════════════════════════════════════════════════════════════════════════════
#  PAGE: DEPLOYED TOOLS  (tracker for tools/automations shipped to production)
#  Everyone can VIEW and give feedback via email to the developing engineer.
#  Add / Edit / Delete is restricted to the "automation engineer" role.
# ══════════════════════════════════════════════════════════════════════════════
def page_deployed_tools():
    page_header("Deployed Tools 🛠️")
    st.caption("Track every tool / automation that has gone live — with a name and a short description of what it does. Anyone can view and send feedback to the engineer; only Automation Engineers can add, edit, or delete entries.")

    is_engineer = (user_role() == "automation engineer")

    all_ideas   = get_all()
    completed   = [i for i in all_ideas if i.get("status") == "Completed"]
    idea_lookup = {i["id"]: i.get("idea_name","(no name)") for i in completed}

    tools = get_deployed_tools()

    tab_labels = ["📋 Deployed Tools List"]
    if is_engineer:
        tab_labels.append("➕ Add New Tool")
    tabs = st.tabs(tab_labels)

    with tabs[0]:
        st.markdown(f"**{len(tools)} tool(s) deployed**")
        search = st.text_input("🔎 Search tools", placeholder="Filter by tool name, description, project…", key="tool_search")
        filtered = tools
        if search:
            sl = search.lower()
            filtered = [t for t in tools if sl in (t.get("tool_name","")+t.get("description","")+t.get("project","")).lower()]

        if not filtered:
            st.info("No deployed tools recorded yet." + (" Add one under **Add New Tool**." if is_engineer else " Check back later."))
        else:
            import pandas as pd
            df = pd.DataFrame([{
                "Tool Name": t.get("tool_name",""),
                "Description": t.get("description",""),
                "Project": t.get("project",""),
                "Linked Idea": idea_lookup.get(t.get("idea_id",""), "-" if not t.get("idea_id") else "(idea not found)"),
                "Deployed By": t.get("deployed_by",""),
                "Date Added": t.get("created_date",""),
            } for t in filtered])
            st.dataframe(df, use_container_width=True, hide_index=True)
            csv_buf = io.StringIO()
            df.to_csv(csv_buf, index=False)
            st.download_button("⬇️ Download CSV", csv_buf.getvalue(), "deployed_tools.csv", "text/csv")

            st.markdown("##### Tool Details" + (" & Management" if is_engineer else ""))
            for t in filtered:
                with st.expander(f"🛠️ {t.get('tool_name','(no name)')}"):
                    st.markdown(f"**Description:** {t.get('description','-')}")
                    st.markdown(f"**Project:** {t.get('project','-')}  |  **Deployed by:** {t.get('deployed_by','-')}")
                    if t.get("idea_id"):
                        st.markdown(f"**Linked Idea:** {idea_lookup.get(t.get('idea_id'), '(idea not found)')}")
                    st.caption(f"Added: {t.get('created_date','-')}")

                    # ── Feedback via email — available to EVERY user ──────────
                    if t.get("deployed_by_email"):
                        fb_url = build_tool_feedback_outlook(t, ss("name",""))
                        st.markdown(
                            f'<a href="{fb_url}" target="_blank" class="outlook-btn" '
                            f'style="background:#0ea5e9;">📧 Give Feedback to {t.get("deployed_by","the Engineer")}</a>',
                            unsafe_allow_html=True,
                        )
                    else:
                        st.caption("ℹ️ No engineer email on file for this tool — feedback link unavailable.")

                    # ── Edit / Delete — ENGINEER ROLE ONLY ─────────────────────
                    if is_engineer:
                        st.markdown("---")
                        st.caption("✏️ Edit this entry")
                        with st.form(f"edit_tool_{t.get('id')}"):
                            e_name = st.text_input("Tool Name", value=t.get("tool_name",""), key=f"etn_{t.get('id')}")
                            e_desc = st.text_area("Description", value=t.get("description",""), key=f"ed_{t.get('id')}")
                            e_proj = st.selectbox(
                                "Project", [""] + PROJECTS,
                                index=([""] + PROJECTS).index(t.get("project","")) if t.get("project","") in ([""] + PROJECTS) else 0,
                                key=f"ep_{t.get('id')}",
                            )
                            ec1, ec2 = st.columns(2)
                            with ec1:
                                save_clicked = st.form_submit_button("💾 Save Changes", use_container_width=True)
                            with ec2:
                                delete_clicked = st.form_submit_button("🗑 Delete", use_container_width=True)
                            if save_clicked:
                                if not e_name.strip() or not e_desc.strip():
                                    st.error("Tool Name and Description are required.")
                                else:
                                    update_deployed_tool(t.get("id"), {
                                        "tool_name": e_name.strip(),
                                        "description": e_desc.strip(),
                                        "project": e_proj,
                                    })
                                    st.success("✅ Updated.")
                                    st.rerun()
                            if delete_clicked:
                                delete_deployed_tool(t.get("id"))
                                st.warning(f"Deleted: {t.get('tool_name','')}")
                                st.rerun()

    if is_engineer:
        with tabs[1]:
            st.markdown("##### Add a newly deployed tool")
            idea_options = [""] + [i["id"] for i in completed]
            with st.form("add_tool_form", clear_on_submit=True):
                tool_name   = st.text_input("Tool Name *", placeholder="e.g. Invoice Auto-Extractor")
                description = st.text_area("Description *", placeholder="What does this tool do? What problem does it solve?")
                project     = st.selectbox("Project (optional)", [""] + PROJECTS)
                linked_idea = st.selectbox(
                    "Link to a Completed Idea (optional)", idea_options,
                    format_func=lambda x: "— none —" if not x else idea_lookup.get(x, x),
                )
                deployed_by = st.text_input("Deployed By", value=ss("name",""), disabled=True)
                deployed_by_email = st.text_input("Your Email (for feedback)", value=ss("email",""), disabled=True)
                if st.form_submit_button("✅ Save Tool"):
                    if not tool_name.strip() or not description.strip():
                        st.error("Tool Name and Description are required.")
                    else:
                        add_deployed_tool(
                            tool_name.strip(), description.strip(), linked_idea, project,
                            deployed_by.strip(), deployed_by_email.strip(),
                        )
                        st.success(f"✅ Saved: {tool_name.strip()}")
                        st.rerun()

    render_copyright()

# ══════════════════════════════════════════════════════════════════════════════
#  PAGE: ADMIN
# ══════════════════════════════════════════════════════════════════════════════
def page_admin():
    page_header("Admin Panel ⚙️")
    users = get_users()
    tab1,tab2,tab3 = st.tabs(["👥 Users","➕ Add User","🔑 Password Reset"])

    with tab1:
        st.markdown(f"**{len(users)} registered users**")

        # ── Search by Email ID + Manual Type filter (compact row, same
        #    styling/spacing as the rest of the app's filter controls) ──────
        scol1, scol2 = st.columns([2, 1])
        with scol1:
            email_search = st.text_input(
                "Search by Email ID", key="admin_email_search",
                placeholder="Search by Email ID...", label_visibility="collapsed",
            )
        with scol2:
            manual_type_filter = st.selectbox(
                "Manual Type", ["All Manual Types"] + MANUAL_TYPES,
                key="admin_manual_type_filter", label_visibility="collapsed",
            )

        filtered_users = users
        if email_search:
            q = email_search.strip().lower()
            filtered_users = [u for u in filtered_users if q in u["email"].lower()]
        if manual_type_filter != "All Manual Types":
            filtered_users = [u for u in filtered_users if (u.get("manual_type") or "Manual") == manual_type_filter]

        if email_search or manual_type_filter != "All Manual Types":
            st.caption(f"📌 Showing **{len(filtered_users)}** of **{len(users)}** users after filters.")

        if not filtered_users:
            st.info("No users match the current search/filter.")

        for u in filtered_users:
            with st.expander(f"📧 {u['email']}  —  {u['role']}"):
                col1,col2,col3 = st.columns([2,2,1])
                with col1:
                    new_role = st.selectbox("Role", ROLES_LIST,
                                            index=ROLES_LIST.index(u["role"]) if u["role"] in ROLES_LIST else 0,
                                            key=f"role_{u['email']}")
                with col2:
                    if st.button("💾 Update Role", key=f"upd_{u['email']}"):
                        update_role(u["email"], new_role); st.success("Role updated.")
                with col3:
                    if st.button("🗑 Delete", key=f"del_{u['email']}"):
                        delete_user(u["email"]); st.warning("User deleted.")

                mcol1, mcol2 = st.columns([2,1])
                with mcol1:
                    cur_mt = u.get("manual_type") or "Manual"
                    new_manual_type = st.selectbox(
                        "Manual Type", MANUAL_TYPES,
                        index=MANUAL_TYPES.index(cur_mt) if cur_mt in MANUAL_TYPES else 0,
                        key=f"mtype_{u['email']}",
                    )
                with mcol2:
                    st.write("")
                    if st.button("💾 Update Manual Type", key=f"updmt_{u['email']}"):
                        update_manual_type(u["email"], new_manual_type)
                        st.success("Manual Type updated.")

    with tab2:
        with st.form("add_user_form", clear_on_submit=True):
            new_email = st.text_input("Email")
            new_role  = st.selectbox("Role", ROLES_LIST)
            new_manual_type = st.selectbox("Manual Type", MANUAL_TYPES)
            if st.form_submit_button("➕ Add User"):
                if new_email:
                    add_user(new_email.strip().lower(), new_role, new_manual_type)
                    st.success(f"Added {new_email} as {new_role} · {new_manual_type} (default pw: {DEFAULT_PW})")
                    st.rerun()

    with tab3:
        st.caption(f"Reset any user's password back to default: **{DEFAULT_PW}**")
        emails = [u["email"] for u in users]
        with st.form("reset_pw_form"):
            target = st.selectbox("User", emails)
            col1,col2 = st.columns(2)
            with col1: new_pw = st.text_input("Set New Password (optional)", type="password")
            with col2:
                do_reset = st.form_submit_button(f"Reset to '{DEFAULT_PW}'")
                do_set   = st.form_submit_button("Set Specific Password")
            if do_reset:
                reset_password(target); st.success(f"Password reset to '{DEFAULT_PW}' for {target}")
            elif do_set:
                if not new_pw or len(new_pw)<4: st.error("Minimum 4 characters.")
                else: set_password(target, new_pw); st.success(f"Password updated for {target}")
    render_copyright()

# ══════════════════════════════════════════════════════════════════════════════
#  MAIN ROUTER
# ══════════════════════════════════════════════════════════════════════════════
def main():
    st.set_page_config(page_title="Turbo Drive", page_icon="", layout="wide",
                       initial_sidebar_state="expanded")
    init_db()
    if "theme" not in st.session_state:
        st.session_state["theme"] = "ALTEN Red & Blue"
    apply_theme(ss("theme"))

    override = ss("_page_override")
    if override == "register":    page_register(); return
    if override == "reset_credentials": page_reset_credentials(); return
    if not logged_in():           page_login(); return

    # ── Session timeout check (every rerun = activity signal) ─────────────
    touch_activity_flag = True  # any page render past this point counts as activity
    enforce_session_timeout()
    touch_activity()

    t = THEMES.get(ss("theme"), THEMES["ALTEN Red & Blue"])
    with st.sidebar:
        st.markdown(f"""
        <div style="text-align:center;padding:10px 0 6px;">
          <img src="{ALTEN_LOGO_URL}" style="height:36px;object-fit:contain;margin-bottom:4px;" alt="ALTEN"/><br>
          <span style="font-size:clamp(14px,1.5vw,20px);font-weight:900;
               background:linear-gradient(135deg,{t['primary']},{t['secondary']});
               -webkit-background-clip:text;background-clip:text;color:transparent;">
             TURBO DRIVE
          </span>
                    <div style="color:#64748b;font-size:10px;margin-top:2px;">Automation Workflow</div>
                    <div style="margin-top:8px;line-height:1.35;">
                        <div style="font-size:13px;font-weight:700;color:#0f172a;">{ss('name','')}</div>
                        <div style="font-size:11px;color:#64748b;">{ss('role','')}</div>
                    </div>
        </div>""", unsafe_allow_html=True)
        st.divider()

        pages = user_pages()
        icons = {"Dashboard":"📊","Submit Idea":"💡","PL Assignment":"🧑‍💼",
                 "Feasibility":"🔍","Approval":"✅","Admin":"⚙️","OTP List":"🆔","Workflow":"🔀",
                 "Deployed Tools":"🛠️"}
        nav = st.radio("Navigation",
                       [f"{icons.get(p,'')} {p}" for p in pages],
                       label_visibility="collapsed")
        current_page = nav.split(" ",1)[1].strip() if nav else pages[0]

        st.divider()

        # ── Small registered-users count badge (live from Supabase) ────────
        try:
            _reg_count = len(get_users())
        except Exception:
            _reg_count = 0
        st.markdown(
            f'<div style="text-align:center;margin-top:8px;background:rgba(255,255,255,.05);'
            f'border-radius:8px;padding:6px 8px;">'
            f'<span style="font-size:9px;color:#64748b;letter-spacing:.5px;">👥 REGISTERED USERS</span><br>'
            f'<span style="font-size:18px;font-weight:800;color:#00AEEF;">{_reg_count}</span></div>',
            unsafe_allow_html=True
        )

        # Style sidebar buttons + theme dropdown with one constant background
        # (scoped to the sidebar only — ensures both Change Password and Logout match.)
        st.markdown("""
        <style>
        [data-testid="stSidebar"] div.stButton > button {background-color:#ffffff !important; color:#0f172a !important; border:1.5px solid #cbd5e1 !important; border-radius:8px !important; min-height:40px !important; padding:8px 20px !important; font-family:'Inter',sans-serif !important; font-size:13px !important; font-weight:600 !important; transition:all .15s ease !important;}
        [data-testid="stSidebar"] div.stButton > button:hover {border-color:#E30613 !important; box-shadow:0 2px 8px rgba(0,0,0,.08) !important; opacity:1 !important;}
        [data-testid="stSidebar"] div.stButton > button:active {background-color:#f8fafc !important; border-color:#E30613 !important;}
        [data-testid="stSidebar"] [data-testid="stSelectbox"] [data-baseweb="select"] > div {background-color:#ffffff !important; color:#0f172a !important; border:1.5px solid #cbd5e1 !important; border-radius:8px !important; min-height:40px !important;}
        [data-testid="stSidebar"] [data-testid="stSelectbox"] svg {fill:#0f172a !important;}
        /* PW / Logout row: plain, evenly-spaced buttons — no column "block"
           borders or backgrounds, consistent on desktop/tablet/mobile. */
        .sidebar-action-row [data-testid="stHorizontalBlock"]{gap:8px !important;}
        .sidebar-action-row [data-testid="column"]{background:transparent !important;border:none !important;padding:0 !important;}
        .sidebar-action-row div.stButton > button{width:100% !important;margin:0 !important;}
        </style>
        """, unsafe_allow_html=True)

        st.markdown("---")
        st.markdown(
            f'<p style="font-size:10px;color:#64748b;">Queries?<br>'
            f'<a href="mailto:{SUPPORT_EMAIL}" style="color:#00AEEF;">{SUPPORT_NAME}</a></p>',
            unsafe_allow_html=True
        )

        # Reset Credentials & Logout live below "Queries?" as one evenly-spaced
        # horizontal row — plain buttons, not boxed/bordered column blocks.
        st.markdown('<div class="sidebar-action-row">', unsafe_allow_html=True)
        pw_col, logout_col = st.columns(2, gap="small")
        with pw_col:
            if st.button("🔑 Reset", help="Reset Credentials", use_container_width=True):
                st.session_state["_page_override"] = "reset_credentials"; st.rerun()
        with logout_col:
            if st.button("🚪 Logout", use_container_width=True):
                for k in ["email","role","name","theme","_page_override","_reset_credentials_choice"]:
                    st.session_state.pop(k,None)
                st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)

    if   current_page == "Dashboard":     page_dashboard()
    elif current_page == "Submit Idea":   page_submit()
    elif current_page == "PL Assignment": page_pl_assignment()
    elif current_page == "Feasibility":   page_feasibility()
    elif current_page == "Approval":      page_approval()
    elif current_page == "OTP List":      page_otp_list()
    elif current_page == "Workflow":      page_workflow()
    elif current_page == "Deployed Tools":page_deployed_tools()
    elif current_page == "Admin":         page_admin()

if __name__ == "__main__":
    main()
