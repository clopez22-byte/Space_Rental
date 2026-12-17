import streamlit as st
import sqlite3
import pandas as pd
from datetime import date, time, datetime, timedelta
from pathlib import Path
import hashlib
import uuid

st.set_page_config(page_title="SpaceRent | Space Rental", page_icon="🏢", layout="wide")

DB_PATH = "space_rental.db"
UPLOAD_DIR = Path("payment_proofs")
UPLOAD_DIR.mkdir(exist_ok=True)

SPACES = [
    {"name":"Meeting Room","category":"Meeting","capacity":12,"hourly":250,"half":900,"daily":1600,
     "location":"Main Building, 2nd Floor","amenities":"Wi-Fi, TV display, whiteboard, air-conditioning",
     "description":"A comfortable room for meetings, workshops, and group discussions.",
     "image":"https://images.unsplash.com/photo-1497366754035-f200968a6e72?w=1200"},
    {"name":"Function Hall","category":"Events","capacity":80,"hourly":800,"half":2800,"daily":5000,
     "location":"Main Building, Ground Floor","amenities":"Sound system, stage, tables, chairs, air-conditioning",
     "description":"A flexible venue for seminars, celebrations, and community events.",
     "image":"https://images.unsplash.com/photo-1519167758481-83f550bb49b3?w=1200"},
    {"name":"Co-working Space","category":"Workspace","capacity":20,"hourly":100,"half":350,"daily":600,
     "location":"Annex Building, 1st Floor","amenities":"Wi-Fi, power outlets, shared tables, lounge area",
     "description":"A shared workspace for students, freelancers, and independent workers.",
     "image":"https://images.unsplash.com/photo-1497366811353-6870744d04b2?w=1200"},
    {"name":"Private Office","category":"Office","capacity":4,"hourly":180,"half":650,"daily":1100,
     "location":"Annex Building, 2nd Floor","amenities":"Wi-Fi, desk, office chairs, air-conditioning",
     "description":"A quiet private room for focused work and small business discussions.",
     "image":"https://images.unsplash.com/photo-1497366216548-37526070297c?w=1200"},
]

def connect():
    conn=sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory=sqlite3.Row
    return conn

def init_db():
    with connect() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS customers(
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
        c.execute("""CREATE TABLE IF NOT EXISTS bookings(
            id INTEGER PRIMARY KEY AUTOINCREMENT, booking_code TEXT UNIQUE, customer_email TEXT NOT NULL,
            customer_name TEXT NOT NULL, space_name TEXT NOT NULL, booking_date TEXT NOT NULL,
            start_time TEXT NOT NULL, end_time TEXT NOT NULL, package TEXT NOT NULL,
            hours REAL NOT NULL, total REAL NOT NULL, purpose TEXT, status TEXT DEFAULT 'Pending',
            payment_method TEXT, payment_status TEXT DEFAULT 'Not submitted', proof_file TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
        for s in SPACES:
            c.execute("""CREATE TABLE IF NOT EXISTS space_catalog(
                name TEXT PRIMARY KEY, category TEXT, capacity INTEGER, hourly REAL, half REAL, daily REAL,
                location TEXT, amenities TEXT, description TEXT, image TEXT)""")
            c.execute("""INSERT OR IGNORE INTO space_catalog VALUES(?,?,?,?,?,?,?,?,?,?)""",
                (s["name"],s["category"],s["capacity"],s["hourly"],s["half"],s["daily"],s["location"],s["amenities"],s["description"],s["image"]))
init_db()

def pw_hash(pw): return hashlib.sha256(pw.encode()).hexdigest()
def money(x): return f"₱{float(x):,.2f}"
def get_spaces():
    with connect() as c: return [dict(r) for r in c.execute("SELECT * FROM space_catalog ORDER BY name")]
def get_bookings(email):
    with connect() as c:
        return pd.read_sql_query("SELECT * FROM bookings WHERE customer_email=? ORDER BY booking_date DESC,start_time DESC",(c,email))
def overlaps(space, day, start, end, ignore_id=None):
    q="""SELECT id FROM bookings WHERE space_name=? AND booking_date=?
         AND status NOT IN ('Cancelled','Rejected')
         AND NOT (end_time<=? OR start_time>=?)"""
    args=[space,str(day),start.strftime("%H:%M"),end.strftime("%H:%M")]
    with connect() as c:
        rows=c.execute(q,args).fetchall()
    return any(ignore_id is None or r["id"] != ignore_id for r in rows)
def calc_price(space, package, hours):
    if package=="Hourly": return space["hourly"]*hours
    if package=="Half-day (4 hours)": return space["half"]
    return space["daily"]

if "customer" not in st.session_state: st.session_state.customer=None
if "page" not in st.session_state: st.session_state.page="Browse Spaces"

st.markdown("""
<style>
:root {
  --purple-950:#211331; --purple-900:#2d1944; --purple-800:#43265f;
  --purple-700:#60358a; --purple-600:#7846a8; --purple-500:#9366bd;
  --lavender:#e9ddf5; --lavender-light:#f5effb; --white:#ffffff;
}
.stApp {background:#f5f1fa;color:#281b35}
.block-container {padding-top:1.5rem;max-width:1250px}
[data-testid="stSidebar"] {background:linear-gradient(180deg,#241535 0%,#35204d 100%);border-right:1px solid #51366c}
[data-testid="stSidebar"] * {color:#f7f1fc !important}
[data-testid="stSidebar"] [data-testid="stRadio"] label {background:transparent;border-radius:12px;padding:9px 12px}
[data-testid="stSidebar"] [data-testid="stRadio"] label:hover {background:#51366c}
.hero {padding:30px;border-radius:20px;background:linear-gradient(115deg,#60358a 0%,#8758b2 55%,#b49ad1 100%);color:white;margin-bottom:22px;box-shadow:0 12px 30px rgba(67,38,95,.16)}
.hero h1 {color:white;margin:0;font-size:2.15rem}
.hero p {color:#f5edfc;margin:8px 0 0}
.space-card {background:white;border:1px solid #e4d9ef;border-radius:16px;padding:16px;margin-bottom:12px}
.small-muted {color:#746481;font-size:0.9rem}
div[data-testid="stMetric"] {background:white;padding:12px;border-radius:12px;border:1px solid #e4d9ef}
.stButton > button, [data-testid="stFormSubmitButton"] button {background:linear-gradient(100deg,#60358a,#8758b2);color:white;border:0;border-radius:11px;font-weight:700}
.stButton > button:hover, [data-testid="stFormSubmitButton"] button:hover {background:#43265f;color:white;border:0}
.stTextInput input, .stTextArea textarea, .stSelectbox div[data-baseweb="select"], .stDateInput input, .stTimeInput input {border-radius:10px}
div[data-testid="stTabs"] button[aria-selected="true"] {color:#60358a;border-bottom-color:#8758b2}
div[data-testid="stAlert"] {border-radius:12px}
.auth-panel {background:linear-gradient(145deg,#2d1944,#60358a);padding:34px 28px;border-radius:20px;color:white;min-height:510px;display:flex;flex-direction:column;justify-content:center;text-align:center}
.auth-panel h1 {color:white;font-size:2.1rem}
.auth-panel p {color:#eadff5}
.auth-form-title {color:#43265f;font-size:1.65rem;font-weight:800}
.auth-subtitle {color:#796889}
div[data-testid="stForm"] {background:#ffffff;border:1px solid #e6dcef;border-radius:18px;padding:22px}
</style>
""",unsafe_allow_html=True)

def auth_screen():
    left, right = st.columns([1.15, 1], gap="large")
    with left:
        st.markdown("""
        <div class="auth-panel">
          <div style="font-size:54px;margin-bottom:18px">🏢</div>
          <h1>Find Your Perfect Space</h1>
          <p>Discover comfortable spaces for meetings, events, work, and special occasions.</p>
          <div style="font-size:42px;margin-top:24px">🛋️　🗓️　✨</div>
        </div>
        """, unsafe_allow_html=True)
    with right:
        st.markdown('<div style="height:34px"></div>', unsafe_allow_html=True)
        st.markdown('<div style="text-align:center;font-size:42px">💜</div>', unsafe_allow_html=True)
        st.markdown('<div class="auth-form-title" style="text-align:center">SpaceRent Portal</div>', unsafe_allow_html=True)
        st.markdown('<div class="auth-subtitle" style="text-align:center;margin-bottom:20px">CUSTOMER ACCOUNT</div>', unsafe_allow_html=True)
        login, register = st.tabs(["Sign In", "Create Account"])
        with login:
            st.markdown("### Welcome Back!")
            st.caption("Sign in to browse spaces and manage your reservations.")
            with st.form("login"):
                email=st.text_input("EMAIL ADDRESS").strip().lower()
                password=st.text_input("PASSWORD",type="password")
                submitted=st.form_submit_button("SIGN IN",use_container_width=True)
            if submitted:
                with connect() as c: row=c.execute("SELECT * FROM customers WHERE email=? AND password_hash=?",(email,pw_hash(password))).fetchone()
                if row:
                    st.session_state.customer={"name":row["name"],"email":row["email"]}
                    st.rerun()
                else: st.error("Email or password is incorrect.")
        with register:
            st.markdown("### Create Your Account")
            st.caption("Register to reserve your preferred rental space.")
            with st.form("register"):
                name=st.text_input("FULL NAME")
                email=st.text_input("EMAIL ADDRESS",key="reg_email").strip().lower()
                password=st.text_input("PASSWORD",type="password",key="reg_pw")
                confirm=st.text_input("CONFIRM PASSWORD",type="password")
                submitted=st.form_submit_button("CREATE ACCOUNT",use_container_width=True)
            if submitted:
                if not name or not email or len(password)<6: st.error("Complete all fields. Password must be at least 6 characters.")
                elif password!=confirm: st.error("Passwords do not match.")
                else:
                    try:
                        with connect() as c: c.execute("INSERT INTO customers(name,email,password_hash) VALUES(?,?,?)",(name,email,pw_hash(password)))
                        st.success("Account created. Open the Sign In tab to continue.")
                    except sqlite3.IntegrityError: st.error("That email is already registered.")

if not st.session_state.customer:
    auth_screen()
    st.stop()

customer=st.session_state.customer
with st.sidebar:
    st.markdown("## 💜 SpaceRent")
    st.caption(f"Signed in as **{customer['name']}**")
    pages=["Browse Spaces","Check Availability","Book a Space","My Reservations","Payment Information"]
    selected=st.radio("CUSTOMER MENU",pages,index=pages.index(st.session_state.page) if st.session_state.page in pages else 0)
    st.session_state.page=selected
    st.divider()
    if st.button("Sign out",use_container_width=True):
        st.session_state.customer=None
        st.rerun()

spaces=get_spaces()
st.markdown('<div class="hero"><h1>Space Rental Portal</h1><p>Browse spaces, check schedules, and manage your reservations.</p></div>',unsafe_allow_html=True)

if st.session_state.page=="Browse Spaces":
    st.subheader("Explore available spaces")
    search=st.text_input("Search spaces",placeholder="Search by name, type, or amenity")
    category=st.selectbox("Space type",["All"]+sorted(set(s["category"] for s in spaces)))
    filtered=[s for s in spaces if (category=="All" or s["category"]==category) and (search.lower() in (s["name"]+" "+s["category"]+" "+s["amenities"]).lower())]
    if not filtered: st.info("No spaces match your search.")
    for i in range(0,len(filtered),2):
        cols=st.columns(2)
        for col,s in zip(cols,filtered[i:i+2]):
            with col:
                st.image(s["image"],use_container_width=True)
                st.markdown(f"### {s['name']}")
                st.caption(f"{s['category']} • Up to {s['capacity']} people")
                st.write(s["description"])
                st.write(f"**Location:** {s['location']}")
                st.write(f"**Amenities:** {s['amenities']}")
                st.write(f"**Hourly:** {money(s['hourly'])}  ·  **Half-day:** {money(s['half'])}  ·  **Full-day:** {money(s['daily'])}")
                if st.button(f"Book {s['name']}",key=f"browse_{s['name']}",use_container_width=True):
                    st.session_state.selected_space=s["name"]
                    st.session_state.page="Book a Space"
                    st.rerun()

elif st.session_state.page=="Check Availability":
    st.subheader("Check space availability")
    c1,c2,c3=st.columns(3)
    space_name=c1.selectbox("Select space",[s["name"] for s in spaces])
    check_day=c2.date_input("Rental date",min_value=date.today())
    start=c3.time_input("Start time",value=time(9,0))
    end=st.time_input("End time",value=time(11,0))
    if st.button("Check availability",type="primary"):
        if end<=start: st.error("End time must be later than start time.")
        else:
            s=next(x for x in spaces if x["name"]==space_name)
            if overlaps(space_name,check_day,start,end): st.error("This time slot is already reserved. Please choose another schedule.")
            else: st.success(f"{space_name} is available on {check_day.strftime('%B %d, %Y')} from {start.strftime('%I:%M %p')} to {end.strftime('%I:%M %p')}.")
    st.caption("Availability excludes reservations that are cancelled or rejected. Pending and approved bookings block the selected time.")

elif st.session_state.page=="Book a Space":
    st.subheader("Make a reservation")
    names=[s["name"] for s in spaces]
    default=names.index(st.session_state.selected_space) if st.session_state.get("selected_space") in names else 0
    space_name=st.selectbox("Choose a space",names,index=default)
    s=next(x for x in spaces if x["name"]==space_name)
    a,b=st.columns([1,1])
    with a:
        st.image(s["image"],use_container_width=True)
        st.write(s["description"])
        st.write(f"**Capacity:** {s['capacity']} people")
        st.write(f"**Amenities:** {s['amenities']}")
        st.write(f"**Location:** {s['location']}")
    with b:
        with st.form("booking_form"):
            rental_date=st.date_input("Rental date",min_value=date.today())
            package=st.selectbox("Rental package",["Hourly","Half-day (4 hours)","Full-day"])
            if package=="Hourly":
                start_time=st.time_input("Start time",time(9,0))
                end_time=st.time_input("End time",time(11,0))
                hours=(datetime.combine(date.today(),end_time)-datetime.combine(date.today(),start_time)).total_seconds()/3600
                estimated=calc_price(s,package,max(hours,0))
            elif package=="Half-day (4 hours)":
                start_time=st.time_input("Start time",time(8,0))
                end_time=(datetime.combine(date.today(),start_time)+timedelta(hours=4)).time()
                hours=4
                estimated=s["half"]
                st.caption(f"End time: {end_time.strftime('%I:%M %p')}")
            else:
                start_time=time(8,0); end_time=time(17,0); hours=9; estimated=s["daily"]
                st.caption("Full-day schedule: 8:00 AM – 5:00 PM")
            purpose=st.text_area("Purpose of rental")
            st.info(f"Estimated rental cost: **{money(estimated)}**")
            agree=st.checkbox("I have read and agree to the rental and cancellation policies.")
            submitted=st.form_submit_button("Submit reservation",type="primary",use_container_width=True)
        if submitted:
            if not agree: st.error("Please agree to the rental policies.")
            elif not purpose.strip(): st.error("Please enter the purpose of rental.")
            elif end_time<=start_time: st.error("Please select a valid time range.")
            elif overlaps(space_name,rental_date,start_time,end_time): st.error("This time slot is no longer available. Please choose another schedule.")
            else:
                code="SR-"+uuid.uuid4().hex[:8].upper()
                with connect() as c:
                    c.execute("""INSERT INTO bookings(booking_code,customer_email,customer_name,space_name,booking_date,start_time,end_time,package,hours,total,purpose)
                        VALUES(?,?,?,?,?,?,?,?,?,?,?)""",(code,customer["email"],customer["name"],space_name,str(rental_date),start_time.strftime("%H:%M"),end_time.strftime("%H:%M"),package,hours,estimated,purpose.strip()))
                st.success(f"Reservation submitted! Your booking reference is {code}. Status: Pending.")
                st.session_state.page="My Reservations"
                st.rerun()

elif st.session_state.page=="My Reservations":
    st.subheader("My reservations")
    df=get_bookings(customer["email"])
    if df.empty: st.info("You have not made any reservations yet.")
    else:
        f1,f2=st.columns(2)
        status_filter=f1.selectbox("Filter by status",["All","Pending","Approved","Rejected","Completed","Cancelled"])
        search=f2.text_input("Search booking reference")
        view=df.copy()
        if status_filter!="All": view=view[view.status==status_filter]
        if search: view=view[view.booking_code.str.contains(search,case=False,na=False)]
        st.dataframe(view[["booking_code","space_name","booking_date","start_time","end_time","package","total","status","payment_status"]],use_container_width=True,hide_index=True)
        st.markdown("#### Reservation details")
        for _,r in view.iterrows():
            with st.expander(f"{r['booking_code']} · {r['space_name']} · {r['booking_date']} · {r['status']}"):
                st.write(f"**Schedule:** {r['start_time']} – {r['end_time']}")
                st.write(f"**Package:** {r['package']}  |  **Total:** {money(r['total'])}")
                st.write(f"**Purpose:** {r['purpose']}")
                st.write(f"**Payment:** {r['payment_status']}")
                if r["status"] in ("Pending","Approved"):
                    if st.button("Request cancellation",key=f"cancel_{r['id']}"):
                        with connect() as c: c.execute("UPDATE bookings SET status='Cancelled' WHERE id=? AND customer_email=?",(int(r["id"]),customer["email"]))
                        st.success("Reservation cancelled.")
                        st.rerun()

elif st.session_state.page=="Payment Information":
    st.subheader("Payment information")
    st.info("Demo payment instructions: Please wait for the administrator to confirm your reservation and provide the official payment details. Do not send money to an unverified account.")
    df=get_bookings(customer["email"])
    pending=df[df.status.isin(["Pending","Approved"])] if not df.empty else df
    if pending.empty: st.info("No active reservations need payment information.")
    else:
        options={f"{r.booking_code} · {r.space_name} · {money(r.total)}":int(r.id) for _,r in pending.iterrows()}
        selected=st.selectbox("Select reservation",list(options))
        booking_id=options[selected]
        with st.form("payment_form"):
            method=st.selectbox("Payment method",["Cash at office","Bank transfer","E-wallet","Other"])
            proof=st.file_uploader("Upload proof of payment (JPG, PNG, or PDF)",type=["jpg","jpeg","png","pdf"])
            submitted=st.form_submit_button("Submit payment information",type="primary")
        if submitted:
            filename=None
            if proof:
                safe_name=f"{booking_id}_{uuid.uuid4().hex[:8]}_{Path(proof.name).name}"
                path=UPLOAD_DIR/safe_name
                path.write_bytes(proof.getbuffer())
                filename=str(path)
            with connect() as c:
                c.execute("UPDATE bookings SET payment_method=?,payment_status=?,proof_file=COALESCE(?,proof_file) WHERE id=? AND customer_email=?",
                          (method,"Submitted for verification",filename,booking_id,customer["email"]))
            st.success("Payment information submitted. The administrator must verify it.")
    st.caption("This prototype records payment details and uploaded proof; it does not process online payments.")

st.divider()
st.caption("SpaceRent Customer Portal | Academic Project Prototype")
