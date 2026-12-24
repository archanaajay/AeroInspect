"""AeroInspect: AI-assisted aircraft surface damage inspection (Streamlit interface)."""
import io, os
import pandas as pd
import streamlit as st
from PIL import Image
import core
import llm
import theme
import time

st.set_page_config(page_title='AeroInspect', page_icon='✈️', layout='wide')
theme.apply()

PRIORITY_ICON = {'High': '🔴', 'Medium': '🟠', 'Low': '🟢'}
BAND_ICON = {'cited': '✅', 'related': '🟡', 'not found': '⚪'}


@st.cache_resource(show_spinner='Loading damage detector…')
def detector():
    return core.load_detector()


@st.cache_resource(show_spinner='Loading FAA handbook search (first time takes about a minute)…')
def handbook():
    return core.Handbook()


@st.cache_resource
def database():
    return core.connect()


con = database()

# ------------------------------------------------------------------ sidebar
theme.brand()
st.sidebar.caption('AI-assisted aircraft surface damage inspection')
user = st.sidebar.text_input('Your name', value=st.session_state.get('user', ''), placeholder='e.g. A. Ajay')
st.session_state['user'] = user
role = st.sidebar.radio('Role', ['Technician', 'Engineer'], horizontal=True)
page = st.sidebar.radio('Go to', ['New inspection', 'Engineer review', 'History & analytics', 'Ask the handbook'])
st.sidebar.divider()
BACKENDS = {'Local model (offline)': 'local', 'Claude API': 'api', 'Off': 'off'}
default = {'local': 0, 'api': 1, 'off': 2}.get(llm.BACKEND, 0)
backend = BACKENDS[st.sidebar.selectbox('AI report writer', list(BACKENDS), index=default,
                                        help='Drafts a short summary of the relevant FAA guidance. Text only: '
                                             'photos are never sent to the AI.')]
ok, msg = llm.status(backend)
if ok:
    st.sidebar.success(msg)
else:
    st.sidebar.error(msg)
st.sidebar.markdown(
    f"**Detector:** {core.MODEL_VERSION}  \n"
    "**Knowledge:** FAA-H-8083-31B Airframe, FAA-H-8083-30B General  \n"
    "**Runs locally:** no images or reports leave this machine")
st.sidebar.warning('Decision support only. Allowable damage limits come from the aircraft SRM; '
                   'a certified engineer makes every airworthiness decision.')


def show_refs(refs):
    if not refs:
        st.write('No passages retrieved.')
    for r in refs:
        st.markdown(f"{BAND_ICON[r['band']]} **{r['source']}, p. {r['page']}** · relevance {r['score']:.2f} "
                    f"· *{r['band']}*")
        st.caption(core._snip(r['text'], 400))


def report_view(key, text):
    """Formatted report card by default; an Edit toggle switches to the raw text."""
    if st.toggle('Edit report text', key=f'edit_{key}'):
        return st.text_area('Report (Markdown)', text, height=380, key=f'ta_{key}')
    with st.container(key='report-card'):
        st.markdown(text)
    return text


def pdf_button(insp, report, label='Download PDF report'):
    try:
        import pdfreport
        _, ann = core.image_paths(insp['id'])
        data = pdfreport.build(insp, report, ann)
        st.download_button(label, data, file_name=f"AeroInspect_report_{insp['id']}.pdf", mime='application/pdf')
    except Exception as e:
        st.caption(f'PDF export unavailable ({type(e).__name__}). Install it with: pip install reportlab')


# ------------------------------------------------------------------ page: new inspection
if page == 'New inspection':
    theme.hero('Mission control · Inspection', 'New inspection',
               'Upload a photo of the aircraft surface. AeroInspect marks possible cracks, dents and corrosion, '
               'then links each finding to cited FAA handbook guidance.',
               ['YOLO11s detector', 'FAA-H-8083-30B / 31B', 'Runs locally', 'Engineer signs off'])
    c1, c2, c3 = st.columns(3)
    aircraft = c1.text_input('Aircraft registration', placeholder='e.g. A6-XXX')
    zone = c2.selectbox('Zone', core.ZONES)
    conf = c3.slider('Detection threshold', 0.10, 0.80, 0.30, 0.05,
                     help='Lower = fewer missed defects but more false alarms. 0.30 is close to the best F1 '
                          'on validation; the engineer filters false alarms.')
    up = st.file_uploader('Photo (JPG or PNG)', type=['jpg', 'jpeg', 'png'])
    notes = st.text_area('Technician notes (optional)', max_chars=500,
                         placeholder='e.g. Found during walk-around, near lower aft fuselage access panel')

    if st.button('Run inspection', type='primary', disabled=up is None):
        img = Image.open(up).convert('RGB')
        t0 = time.time()
        ph = theme.radar(img, 'Scanning surface')
        findings, annotated = core.detect(detector(), img, conf)
        hb = handbook()
        ph.empty(); ph = theme.radar(img, f'{len(findings)} finding(s) · retrieving FAA guidance')
        for f in findings:
            f['priority'], f['why'] = core.triage(f, zone)
            f['refs'] = hb.guidance_for(f['cls'], zone)
        if findings and backend != 'off':
            ph.empty(); ph = theme.radar(img, 'Drafting cited summaries')
            for f in findings:
                f['llm'] = llm.for_finding(f, zone, f['refs'], notes, backend)
        time.sleep(max(0.0, 2.2 - (time.time() - t0)))   # let the scan animation play at least once
        ph.empty()
        st.session_state.pop('report_text', None)
        meta = dict(aircraft=aircraft.strip() or 'Unspecified', zone=zone, inspector=user or 'Unspecified',
                    conf=conf, created_at=core.now(), notes=notes.strip())
        st.session_state['run'] = dict(meta=meta, findings=findings, original=img, annotated=annotated,
                                       report=core.draft_report(meta, findings))

    run = st.session_state.get('run')
    if run:
        left, right = st.columns([3, 2])
        left.image(run['annotated'], caption='Numbered boxes match the findings list')
        with right:
            fs = run['findings']
            if not fs:
                st.info('No damage detected at this threshold. Try a lower threshold, and still inspect visually.')
            else:
                counts = pd.Series([f['priority'] for f in fs]).value_counts()
                m = st.columns(3)
                for col, p in zip(m, ['High', 'Medium', 'Low']):
                    col.metric(f'{PRIORITY_ICON[p]} {p}', int(counts.get(p, 0)))
                theme.findings_table(fs)
        for f in run['findings']:
            with st.expander(f"{PRIORITY_ICON[f['priority']]} Finding #{f['id']}: {f['cls']} "
                             f"({f['priority']} priority, confidence {f['conf']:.2f})"):
                st.write('**Why this priority:** ' + '; '.join(f['why']) + '.')
                st.write('**Recommended action:** ' + core.ACTIONS[f['priority']])
                ai = f.get('llm')
                if ai:
                    st.write('**AI-drafted guidance summary**')
                    if ai['summary']:
                        st.info(ai['summary'])
                    else:
                        st.warning('No directly applicable FAA guidance. Assess against the aircraft SRM.')
                    st.caption('Safety checks: ' + '; '.join(ai['checks']))
                st.write('**Retrieved FAA handbook passages**')
                show_refs(f['refs'])
        st.subheader('Draft report')
        report = report_view('new', st.session_state.get('report_text', run['report']))
        st.session_state['report_text'] = report
        if st.button('Submit for engineer review', type='primary'):
            iid = core.save_inspection(con, run['meta'], run['findings'], report, run['original'], run['annotated'])
            st.session_state.pop('run'); st.session_state.pop('report_text', None)
            st.success(f'Inspection #{iid} submitted. An engineer can now review it under "Engineer review".')

# ------------------------------------------------------------------ page: engineer review
elif page == 'Engineer review':
    theme.hero('Sign-off console', 'Engineer review',
               'Review detections, the cited guidance and the draft report. Approve, reject or request re-inspection; '
               'every decision is signed and logged.', ['Audit trail', 'Human in the loop'])
    if role != 'Engineer':
        st.info('Switch your role to **Engineer** in the sidebar to approve or reject reports.')
    pend = core.rows(con, "select * from inspections where status='Pending review' order by id desc")
    if not pend:
        st.success('No inspections waiting for review.')
    else:
        labels = {f"#{r['id']} · {r['aircraft']} · {r['zone']} · {r['created_at']}": r['id'] for r in pend}
        iid = labels[st.selectbox('Pending inspections', list(labels))]
        insp = core.rows(con, 'select * from inspections where id=?', (iid,))[0]
        fs = core.rows(con, 'select * from findings where inspection_id=? order by n', (iid,))
        orig, ann = core.image_paths(iid)
        c1, c2 = st.columns(2)
        if os.path.exists(ann):
            c1.image(ann, caption='Detections')
        if os.path.exists(orig):
            c2.image(orig, caption='Original photo')
        if fs:
            theme.findings_table(fs, num_key='n')
        st.subheader('Report')
        report = report_view(f'rev{iid}', insp['report'])
        pdf_button(insp, report, 'Download draft PDF')
        decision = st.radio('Decision', ['Approve', 'Reject', 'Request re-inspection'], horizontal=True)
        notes = st.text_area('Engineer notes', placeholder='e.g. Dent within SRM limits per section …')
        ok = role == 'Engineer' and bool(user.strip())
        if not user.strip():
            st.caption('Enter your name in the sidebar to sign the decision.')
        if st.button('Submit decision', type='primary', disabled=not ok):
            status = core.decide(con, iid, user.strip(), decision, notes, report)
            st.session_state['last_signed'] = iid
            st.rerun()
    last = st.session_state.get('last_signed')
    if last:
        done = core.rows(con, 'select * from inspections where id=?', (last,))
        if done and done[0]['status'] != 'Pending review':
            st.success(f"Inspection #{last}: {done[0]['status']}, signed by {done[0]['engineer']}. Logged in the audit trail.")
            pdf_button(done[0], done[0]['report'], 'Download signed PDF report')

# ------------------------------------------------------------------ page: history
elif page == 'History & analytics':
    theme.hero('Fleet telemetry', 'History & analytics',
               'Every inspection, finding and decision, with repeat-damage tracking by aircraft and zone.',
               ['Repeat damage', 'Audit trail', 'Downloadable reports'])
    ins = pd.DataFrame(core.rows(con, 'select id, created_at, aircraft, zone, inspector, status, engineer, '
                                      'decided_at from inspections order by id desc'))
    if ins.empty:
        st.info('No inspections yet.')
    else:
        fnd = pd.DataFrame(core.rows(con, 'select f.*, i.aircraft, i.zone, i.status from findings f '
                                          'join inspections i on i.id=f.inspection_id'))
        m = st.columns(4)
        m[0].metric('Inspections', len(ins))
        m[1].metric('Findings', len(fnd))
        m[2].metric('Pending review', int((ins.status == 'Pending review').sum()))
        m[3].metric('High priority', int((fnd.priority == 'High').sum()) if not fnd.empty else 0)
        sel = st.multiselect('Filter by aircraft', sorted(ins.aircraft.unique()))
        if sel:
            ins = ins[ins.aircraft.isin(sel)]
            fnd = fnd[fnd.aircraft.isin(sel)] if not fnd.empty else fnd
        st.dataframe(ins, hide_index=True)
        if not fnd.empty:
            c1, c2 = st.columns(2)
            c1.write('**Findings by zone and type**')
            c1.bar_chart(pd.crosstab(fnd.zone, fnd.cls))
            c2.write('**Findings by priority**')
            c2.bar_chart(fnd.priority.value_counts())
            rep = fnd.groupby(['aircraft', 'zone']).inspection_id.nunique().reset_index(name='inspections_with_damage')
            rep = rep[rep.inspections_with_damage > 1]
            st.write('**Repeat damage** (same aircraft and zone in more than one inspection)')
            if rep.empty:
                st.caption('None yet.')
            else:
                st.dataframe(rep, hide_index=True)
        with st.expander('Audit trail'):
            st.dataframe(pd.DataFrame(core.rows(con, 'select * from audit order by id desc')), hide_index=True)
        pick = st.selectbox('Open a report', ins.id.tolist())
        if pick:
            r = core.rows(con, 'select * from inspections where id=?', (int(pick),))[0]
            st.markdown(f"**Status:** {r['status']}" + (f" · signed by {r['engineer']} at {r['decided_at']}"
                                                         if r['engineer'] else ''))
            if r['engineer_notes']:
                st.markdown(f"**Engineer notes:** {r['engineer_notes']}")
            with st.container(key='report-card'):
                st.markdown(r['report'])
            c1, c2 = st.columns([1, 3])
            with c1:
                pdf_button(r, r['report'])
            with c2:
                st.download_button('Download report text (.md)', r['report'], file_name=f'aeroinspect_report_{pick}.md')

# ------------------------------------------------------------------ page: ask the handbook
else:
    theme.hero('Knowledge base', 'Ask the handbook',
               'Search 1,729 pages of FAA maintenance handbooks. Every answer comes with page numbers you can check.',
               ['Hybrid search + reranker', 'Cited answers', 'Says "not found" when unsure'])
    q = st.text_input('Question', placeholder='e.g. How should corrosion around rivets be removed?')
    k = st.slider('Passages to show', 1, 8, 3)
    if q:
        with st.spinner('Searching…'):
            refs = handbook().search(q, k=k)
        if refs and refs[0]['band'] == 'not found':
            st.warning('Not found in the FAA handbooks. For aircraft-specific limits, refer to the SRM or '
                       'manufacturer data.')
        elif backend != 'off':
            with st.spinner('Drafting and checking a summary…'):
                ai = llm.for_question(q, refs, backend)
            if ai['summary']:
                st.info(ai['summary'])
            else:
                st.warning('The passages do not directly answer this. For aircraft-specific limits, refer to the '
                           'SRM or manufacturer data.')
            st.caption('Safety checks: ' + '; '.join(ai['checks']))
        show_refs(refs)
    st.caption(f'✅ cited (score ≥ {core.CITE}) · 🟡 related, may not answer directly ({core.RELATED}–{core.CITE}) '
               f'· ⚪ not found (< {core.RELATED})')
