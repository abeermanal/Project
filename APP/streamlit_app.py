import json
import streamlit as st
from datetime import datetime

# -------------------- إعدادات البرنامج --------------------
MAX_INDIVIDUALS = 20
MAX_TEAMS = 4
MAX_EVENTS = 5
MAX_EVENTS_PER_PARTICIPANT = 5
REQUIRED_TEAM_MEMBERS = 5
ONE_EVENT_ONLY_MODE = True
MAX_RANK_POINTS = 10
DEFAULT_SCORING = {
    1: 25,
    2: 18,
    3: 15,
    4: 12,
    5: 10,
    6: 8,
    7: 6,
    8: 4,
    9: 2,
    10: 1,
}

# -------------------- حالة التطبيق --------------------

def init_state():
    if "individuals" not in st.session_state:
        st.session_state.individuals = []
    if "teams" not in st.session_state:
        st.session_state.teams = []
    if "events" not in st.session_state:
        st.session_state.events = []
    if "next_individual_id" not in st.session_state:
        st.session_state.next_individual_id = 1
    if "next_team_id" not in st.session_state:
        st.session_state.next_team_id = 1
    if "next_event_id" not in st.session_state:
        st.session_state.next_event_id = 1
    if "one_event_only_mode" not in st.session_state:
        st.session_state.one_event_only_mode = ONE_EVENT_ONLY_MODE
    if "status_message" not in st.session_state:
        st.session_state.status_message = "جاهز"


def norm_event_type(value):
    return value.strip() if isinstance(value, str) else value


def participant_event_limit():
    return 1 if st.session_state.one_event_only_mode else MAX_EVENTS_PER_PARTICIPANT


def recompute_all_points():
    for p in st.session_state.individuals:
        p["points"] = 0
    for t in st.session_state.teams:
        t["points"] = 0
    for e in st.session_state.events:
        scoring_map = e.get("scoring") or DEFAULT_SCORING
        for pid, rank in e.get("results", {}).items():
            pts = scoring_map.get(rank, 0)
            if norm_event_type(e["event_type"]) == "جماعية":
                team = next((x for x in st.session_state.teams if x["id"] == pid), None)
                if team:
                    team["points"] = team.get("points", 0) + pts
            else:
                ind = next((x for x in st.session_state.individuals if x["id"] == pid), None)
                if ind:
                    ind["points"] = ind.get("points", 0) + pts
    clamp_all_points()


def clamp_all_points():
    for p in st.session_state.individuals:
        if p.get("points", 0) < 0:
            p["points"] = 0
    for t in st.session_state.teams:
        if t.get("points", 0) < 0:
            t["points"] = 0


def remove_participant_from_events(participant_id):
    for e in st.session_state.events:
        if participant_id in e.get("participants", []):
            e["participants"] = [pid for pid in e.get("participants", []) if pid != participant_id]
        if participant_id in e.get("results", {}):
            e["results"].pop(participant_id, None)


def to_json_data():
    return {
        "individuals": st.session_state.individuals,
        "teams": st.session_state.teams,
        "events": st.session_state.events,
        "next_ids": {
            "individual": st.session_state.next_individual_id,
            "team": st.session_state.next_team_id,
            "event": st.session_state.next_event_id,
        },
        "one_event_only_mode": st.session_state.one_event_only_mode,
    }


def load_json_data(data):
    st.session_state.individuals = data.get("individuals", [])
    st.session_state.teams = data.get("teams", [])
    st.session_state.events = data.get("events", [])
    ids = data.get("next_ids", {})
    st.session_state.next_individual_id = ids.get("individual", 1)
    st.session_state.next_team_id = ids.get("team", 1)
    st.session_state.next_event_id = ids.get("event", 1)
    st.session_state.one_event_only_mode = data.get("one_event_only_mode", ONE_EVENT_ONLY_MODE)
    recompute_all_points()


def set_status(text):
    st.session_state.status_message = text


def create_event(name, etype, ecat):
    if not name:
        st.warning("أدخل اسم الفعالية")
        return False
    if len(st.session_state.events) >= MAX_EVENTS:
        st.error(f"الحد الأقصى لعدد الفعاليات هو {MAX_EVENTS}")
        return False
    if etype not in ("فردية", "جماعية") or ecat not in ("أكاديمية", "مهارية"):
        st.warning("اختر نوع الفعالية وتصنيفها")
        return False
    if any(e["name"] == name for e in st.session_state.events):
        st.error("يوجد فعالية بنفس الاسم")
        return False
    ev = {
        "id": st.session_state.next_event_id,
        "name": name,
        "event_type": etype,
        "category": ecat,
        "participants": [],
        "results": {},
        "scoring": DEFAULT_SCORING.copy(),
    }
    st.session_state.next_event_id += 1
    st.session_state.events.append(ev)
    set_status(f"أضيفت فعالية: {name}")
    return True


def add_individual(name):
    if not name:
        st.warning("أدخل اسم المشارك")
        return False
    if any(i["name"] == name for i in st.session_state.individuals) or any(t["name"] == name for t in st.session_state.teams):
        st.error("الاسم مستخدم بالفعل كمشارك أو كفريق")
        return False
    if len(st.session_state.individuals) >= MAX_INDIVIDUALS:
        st.error(f"تم الوصول للحد الأقصى ({MAX_INDIVIDUALS} مشارك فردي)")
        return False
    new = {"id": st.session_state.next_individual_id, "name": name, "events": [], "points": 0}
    st.session_state.next_individual_id += 1
    st.session_state.individuals.append(new)
    set_status(f"أضيف مشارك فردي: {name}")
    return True


def add_team(name, members):
    if not name:
        st.warning("أدخل اسم الفريق")
        return False
    if not name.replace(" ", "").isalpha():
        st.error("اسم الفريق يجب أن يحتوي على أحرف فقط بدون أرقام أو رموز")
        return False
    if any(t["name"] == name for t in st.session_state.teams) or any(i["name"] == name for i in st.session_state.individuals):
        st.error("الاسم مستخدم بالفعل كمشارك أو كفريق")
        return False
    if len(st.session_state.teams) >= MAX_TEAMS:
        st.error(f"الحد الأقصى للفرق هو {MAX_TEAMS}")
        return False
    if members <= 0:
        st.error("أدخل عدد أعضاء أكبر من صفر")
        return False
    new = {"id": st.session_state.next_team_id, "name": name, "members": members, "events": [], "points": 0}
    st.session_state.next_team_id += 1
    st.session_state.teams.append(new)
    set_status(f"أضيف فريق: {name}")
    return True


def register_participant(participant_type, participant_id, event_id):
    if participant_type not in ("فرد", "فريق"):
        st.warning("اختر نوع المشارك")
        return False
    participant = None
    if participant_type == "فرد":
        participant = next((x for x in st.session_state.individuals if x["id"] == participant_id), None)
    else:
        participant = next((x for x in st.session_state.teams if x["id"] == participant_id), None)
    if not participant:
        st.error("المشارك أو الفريق غير موجود")
        return False
    event = next((e for e in st.session_state.events if e["id"] == event_id), None)
    if not event:
        st.error("الفعالية غير موجودة")
        return False
    if participant_type == "فرد" and norm_event_type(event["event_type"]) != "فردية":
        st.error("لا يمكن للفرد المشاركة بفعالية جماعية")
        return False
    if participant_type == "فريق" and norm_event_type(event["event_type"]) != "جماعية":
        st.error("لا يمكن للفريق المشاركة بفعالية فردية")
        return False
    if event_id in participant["events"]:
        st.warning(f"{participant['name']} مسجل بالفعل في {event['name']}")
        return False
    if len(participant["events"]) >= participant_event_limit():
        if st.session_state.one_event_only_mode:
            st.error("سياسة البطولة الحالية تسمح بالمشاركة في فعالية واحدة فقط")
        else:
            st.error(f"تم الوصول للحد الأقصى ({participant_event_limit()} فعاليات)")
        return False
    participant["events"].append(event_id)
    event["participants"].append(participant_id)
    set_status(f"سجل {participant['name']} في {event['name']}")
    return True


def save_data_button():
    data = to_json_data()
    json_text = json.dumps(data, ensure_ascii=False, indent=2)
    st.download_button("تنزيل ملف البيانات JSON", json_text, file_name="projects_fair_data.json", mime="application/json")


def load_data_button():
    uploaded_file = st.file_uploader("رفع ملف بيانات JSON", type=["json"])
    if uploaded_file is not None:
        try:
            data = json.load(uploaded_file)
            load_json_data(data)
            st.success("تم تحميل البيانات بنجاح")
        except Exception as ex:
            st.error(f"خطأ في تحميل الملف: {ex}")


def get_participant_options(participant_type):
    if participant_type == "فرد":
        return [(p["id"], f"{p['id']} - {p['name']}") for p in st.session_state.individuals]
    if participant_type == "فريق":
        return [(t["id"], f"{t['id']} - {t['name']}") for t in st.session_state.teams]
    return []


def get_event_options(for_participant_type=None):
    opts = []
    for e in st.session_state.events:
        if for_participant_type == "فرد" and norm_event_type(e["event_type"]) != "فردية":
            continue
        if for_participant_type == "فريق" and norm_event_type(e["event_type"]) != "جماعية":
            continue
        opts.append((e["id"], f"{e['id']} - {e['name']} ({e['event_type']} / {e['category']})"))
    return opts


def show_home():
    st.subheader("لوحة التحكم الرئيسية")
    all_participants = st.session_state.individuals + st.session_state.teams
    if all_participants:
        best = max(all_participants, key=lambda x: x.get("points", 0))
        top_label = f"الأعلى نقاط: {best['name']} ({best.get('points', 0)})"
    else:
        top_label = "الأعلى نقاط: لا يوجد"
    col1, col2, col3 = st.columns(3)
    col1.metric("عدد الأفراد", len(st.session_state.individuals))
    col2.metric("عدد الفرق", len(st.session_state.teams))
    col3.metric("عدد الفعاليات", len(st.session_state.events))
    st.write(top_label)
    st.markdown("---")
    st.write("### الفعاليات الحالية")
    if st.session_state.events:
        st.table([
            {
                "ID": e["id"],
                "الاسم": e["name"],
                "النوع": e["event_type"],
                "التصنيف": e["category"],
                "المسجلون": len(e["participants"]),
            }
            for e in st.session_state.events
        ])
    else:
        st.info("لا توجد فعاليات مضافة حالياً")


def show_individuals():
    st.subheader("المشاركون الأفراد")
    with st.form("add_individual_form"):
        name = st.text_input("اسم المشارك")
        submit = st.form_submit_button("إضافة ➕")
        if submit:
            if add_individual(name):
                st.success(f"أضيف المشارك {name}")
    query = st.text_input("بحث بالاسم أو بالـ ID", key="search_individual")
    filtered = [p for p in st.session_state.individuals if query.strip().lower() in p["name"].lower() or query.strip() in str(p["id"])]
    st.table([
        {"ID": p["id"], "الاسم": p["name"], "عدد الفعاليات": len(p["events"]), "النقاط": p.get("points", 0)}
        for p in filtered
    ])
    if st.session_state.individuals:
        if st.button("إعادة حساب النقاط للأفراد والفرق"):
            recompute_all_points()
            st.success("تم إعادة حساب النقاط")


def show_teams():
    st.subheader("الفرق")
    with st.form("add_team_form"):
        name = st.text_input("اسم الفريق")
        members = st.number_input("عدد الأعضاء", min_value=1, max_value=100, value=REQUIRED_TEAM_MEMBERS)
        submit = st.form_submit_button("إضافة ➕")
        if submit:
            if add_team(name, members):
                st.success(f"أضيف الفريق {name}")
    query = st.text_input("بحث بالاسم أو بالـ ID", key="search_team")
    filtered = [t for t in st.session_state.teams if query.strip().lower() in t["name"].lower() or query.strip() in str(t["id"])]
    st.table([
        {"ID": t["id"], "الاسم": t["name"], "عدد الأعضاء": t["members"], "عدد الفعاليات": len(t["events"]), "النقاط": t.get("points", 0)}
        for t in filtered
    ])


def show_events():
    st.subheader("الفعاليات")
    with st.form("add_event_form"):
        name = st.text_input("اسم الفعالية")
        etype = st.selectbox("نوع الفعالية", ["", "فردية", "جماعية"])
        ecat = st.selectbox("تصنيف الفعالية", ["", "أكاديمية", "مهارية"])
        submit = st.form_submit_button("إضافة ➕")
        if submit:
            if create_event(name, etype, ecat):
                st.success(f"أضيفت الفعالية {name}")
    query = st.text_input("بحث بالاسم أو الـ ID", key="search_event")
    filtered = [e for e in st.session_state.events if query.strip().lower() in e["name"].lower() or query.strip() in str(e["id"])]
    st.table([
        {"ID": e["id"], "الاسم": e["name"], "النوع": e["event_type"], "التصنيف": e["category"], "المسجلون": len(e["participants"])}
        for e in filtered
    ])


def show_registration():
    st.subheader("التسجيل في الفعاليات")
    participant_type = st.selectbox("نوع المشارك", ["", "فرد", "فريق"], key="reg_type")
    options = get_participant_options(participant_type)
    event_options = get_event_options(participant_type)
    participant_choice = st.selectbox("المشارك / الفريق", [""] + [opt[1] for opt in options])
    event_choice = st.selectbox("الفعالية", [""] + [opt[1] for opt in event_options])
    if st.button("سجل 📝"):
        if participant_choice and event_choice:
            participant_id = int(participant_choice.split(" - ")[0])
            event_id = int(event_choice.split(" - ")[0])
            if register_participant(participant_type, participant_id, event_id):
                st.success("تم التسجيل بنجاح")
        else:
            st.warning("اختر كل الحقول")
    st.info(f"سياسة التسجيل: {'فعالية واحدة فقط لكل مشارك' if st.session_state.one_event_only_mode else f'حتى {MAX_EVENTS_PER_PARTICIPANT} فعاليات لكل مشارك'}")


def show_results():
    st.subheader("إدخال النتائج ونظام النقاط")
    event_options = [(e["id"], f"{e['id']} - {e['name']}") for e in st.session_state.events]
    selected = st.selectbox("اختر فعالية", [""] + [opt[1] for opt in event_options])
    if selected:
        ev_id = int(selected.split(" - ")[0])
        event = next((e for e in st.session_state.events if e["id"] == ev_id), None)
        if event:
            participants = []
            if norm_event_type(event["event_type"]) == "جماعية":
                participants = [t for t in st.session_state.teams if t["id"] in event["participants"]]
            else:
                participants = [p for p in st.session_state.individuals if p["id"] in event["participants"]]
            if not participants:
                st.warning("لا يوجد مشاركون مسجلون في هذه الفعالية")
                return
            with st.form("results_form"):
                ranks = {}
                for p in participants:
                    key = f"rank_{event['id']}_{p['id']}"
                    ranks[p['id']] = st.number_input(
                        f"{p['name']} (ID {p['id']})",
                        min_value=1,
                        max_value=MAX_RANK_POINTS,
                        value=event.get("results", {}).get(p['id'], 1),
                        key=key,
                    )
                submit = st.form_submit_button("حفظ النتائج")
                if submit:
                    event["results"] = ranks
                    recompute_all_points()
                    st.success("تم حفظ نتائج الفعالية")
            if event.get("results"):
                st.write("### النتائج الحالية")
                sorted_results = sorted(event["results"].items(), key=lambda x: x[1])
                st.table([
                    {"ID": pid, "الاسم": next((x['name'] for x in participants if x['id'] == pid), ''), "المركز": rank}
                    for pid, rank in sorted_results
                ])


def show_report():
    st.subheader("تقرير الأداء")
    query = st.text_input("بحث في التقرير", key="search_report")
    rows = [
        {"النوع": "فرد", "ID": p["id"], "الاسم": p["name"], "النقاط": p.get("points", 0), "عدد الفعاليات": len(p["events"])}
        for p in st.session_state.individuals
    ] + [
        {"النوع": "فريق", "ID": t["id"], "الاسم": t["name"], "النقاط": t.get("points", 0), "عدد الفعاليات": len(t["events"])}
        for t in st.session_state.teams
    ]
    if query.strip():
        q = query.strip().lower()
        rows = [r for r in rows if q in str(r["ID"]).lower() or q in r["الاسم"].lower() or q in r["النوع"].lower()]
    rows = sorted(rows, key=lambda x: -x["النقاط"])
    st.table(rows)
    if rows:
        top = rows[0]
        st.success(f"الأعلى حالياً: {top['الاسم']} ({top['النوع']}) بـ {top['النقاط']} نقطة")


def show_settings():
    st.subheader("الإعدادات")
    st.session_state.one_event_only_mode = st.checkbox(
        "تفعيل وضع فعالية واحدة فقط لكل مشارك",
        value=st.session_state.one_event_only_mode,
        key="mode_checkbox",
    )
    if st.button("حفظ الإعدادات"):
        set_status("تم حفظ إعدادات التسجيل")
        st.success("تم حفظ الإعدادات")


def main():
    init_state()
    st.title("نظام إدارة بطولة الكلية - ويب")
    st.write("### استخدم القائمة الجانبية للتنقل بين صفحات البرنامج")
    with st.sidebar.expander("تحميل / حفظ البيانات", expanded=True):
        save_data_button()
        load_data_button()
    page = st.sidebar.radio(
        "الصفحات",
        ["الرئيسية", "المشاركون الأفراد", "الفرق", "الفعاليات", "التسجيل", "النتائج", "التقرير", "الإعدادات"],
    )
    st.sidebar.markdown("---")
    st.sidebar.write(f"حالة: {st.session_state.status_message}")
    if page == "الرئيسية":
        show_home()
    elif page == "المشاركون الأفراد":
        show_individuals()
    elif page == "الفرق":
        show_teams()
    elif page == "الفعاليات":
        show_events()
    elif page == "التسجيل":
        show_registration()
    elif page == "النتائج":
        show_results()
    elif page == "التقرير":
        show_report()
    elif page == "الإعدادات":
        show_settings()


if __name__ == "__main__":
    main()
