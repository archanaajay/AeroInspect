"""AeroInspect core: damage detection, triage rules, handbook retrieval and inspection records.

Everything runs locally: YOLO11s detector, bge-small embeddings, bge-reranker,
Chroma vector store and an SQLite database (backed up to Google Drive).
"""
import os, re, json, shutil, sqlite3, datetime
import numpy as np
from PIL import Image, ImageDraw, ImageFont

BASE = os.environ.get('AERO_BASE', '/content/drive/MyDrive/aircraft')
MODEL_PATH = os.environ.get('AERO_MODEL', f'{BASE}/final_640/weights/best.pt')
VDB_DIR = os.environ.get('AERO_VDB', '/content/vectordb')
VDB_ZIP = f'{BASE}/vectordb_backup.zip'
LOCAL_DB = os.environ.get('AERO_DB', '/content/aeroinspect.db')
DRIVE_DB = f'{BASE}/aeroinspect.db'
IMG_DIR = f'{BASE}/inspections'
MODEL_VERSION = 'YOLO11s final_640 (test mAP@50 0.546)'

ZONES = ['Fuselage (ATA 53)', 'Wings (ATA 57)', 'Stabilizers (ATA 55)', 'Doors (ATA 52)',
         'Nacelles / pylons (ATA 54)', 'Windows (ATA 56)', 'Landing gear (ATA 32)', 'Other']
PRIMARY = ('Fuselage', 'Wings', 'Stabilizers')

CLASS_QUERY = {
    'dent': 'inspection and evaluation of dents in aircraft aluminum skin',
    'crack': 'inspection of cracks in aircraft skin and structure, stop-drilling and repair',
    'corrosion': 'corrosion around fasteners and rivets on aircraft skin: inspection, removal and treatment',
}
COLORS = {'corrosion': (245, 158, 11), 'crack': (255, 77, 109), 'dent': (56, 189, 248)}
CITE, RELATED = 0.7, 0.3          # reranker score bands (tuned on the retrieval test)
SOURCE_NAMES = {'FAA-H-8083-31B_Airframe': 'FAA-H-8083-31B (Airframe)',
                'FAA-H-8083-30B_General': 'FAA-H-8083-30B (General)'}


# ------------------------------------------------------------------ detection
def load_detector():
    from ultralytics import YOLO
    return YOLO(MODEL_PATH)


def _font(size):
    try:
        return ImageFont.truetype('DejaVuSans-Bold.ttf', size)
    except Exception:
        try:
            return ImageFont.load_default(size=size)
        except Exception:
            return ImageFont.load_default()


def draw_findings(img, findings):
    """Draw numbered boxes so '#2' on the image matches finding #2 in the table."""
    im = img.convert('RGB').copy()
    d = ImageDraw.Draw(im)
    W, H = im.size
    lw = max(3, int(min(W, H) / 250))
    font = _font(max(14, int(min(W, H) / 35)))
    for f in findings:
        x1, y1, x2, y2 = f['box']
        c = COLORS.get(f['cls'], (0, 160, 0))
        d.rectangle([x1, y1, x2, y2], outline=c, width=lw)
        label = f"#{f['id']} {f['cls']} {f['conf']:.2f}"
        tb = d.textbbox((0, 0), label, font=font)
        tw, th = tb[2] - tb[0], tb[3] - tb[1]
        ty = y1 - th - 2 * lw if y1 - th - 2 * lw > 0 else y1
        d.rectangle([x1, ty, x1 + tw + 2 * lw, ty + th + 2 * lw], fill=c)
        d.text((x1 + lw, ty + lw // 2), label, fill=(255, 255, 255), font=font)
    return im


def detect(model, img, conf=0.30):
    img = img.convert('RGB')
    r = model.predict(img, imgsz=640, conf=conf, verbose=False)[0]
    W, H = img.size
    out = []
    for b in r.boxes:
        x1, y1, x2, y2 = [float(v) for v in b.xyxy[0]]
        out.append(dict(cls=r.names[int(b.cls[0])], conf=round(float(b.conf[0]), 3),
                        box=[round(x1), round(y1), round(x2), round(y2)],
                        area_pct=round(100 * (x2 - x1) * (y2 - y1) / (W * H), 2)))
    out.sort(key=lambda f: -f['conf'])
    for i, f in enumerate(out, 1):
        f['id'] = i
    return out, draw_findings(img, out)


# ------------------------------------------------------------------ triage
def triage(f, zone):
    """Transparent, rule-based priority. Not an airworthiness determination."""
    why = []
    if f['cls'] == 'crack':
        p = 'High'; why.append('cracks can grow under repeated load cycles')
    elif f['cls'] == 'corrosion':
        p = 'Medium' if f['area_pct'] >= 1.0 else 'Low'
        why.append(f"corrosion covers {f['area_pct']}% of the image")
    else:
        p = 'Medium' if f['area_pct'] >= 2.0 else 'Low'
        why.append(f"dent covers {f['area_pct']}% of the image")
    if zone.startswith(PRIMARY):
        why.append('located on primary structure')
    if f['conf'] < 0.40:
        why.append('low model confidence: verify visually')
    return p, why


ACTIONS = {
    'High': 'Ground-check before next flight. Engineer to assess against the aircraft SRM.',
    'Medium': 'Engineer to assess against SRM allowable damage limits; schedule repair or monitoring.',
    'Low': 'Record and monitor at next scheduled inspection, subject to engineer review.',
}


# ------------------------------------------------------------------ handbook retrieval
def band(score):
    return 'cited' if score >= CITE else 'related' if score >= RELATED else 'not found'


class Handbook:
    """Hybrid search (dense + BM25) over the FAA handbooks, re-ordered by a cross-encoder."""

    def __init__(self):
        import torch, chromadb
        from sentence_transformers import SentenceTransformer, CrossEncoder
        from rank_bm25 import BM25Okapi
        if not os.path.exists(os.path.join(VDB_DIR, 'chroma.sqlite3')) and os.path.exists(VDB_ZIP):
            shutil.unpack_archive(VDB_ZIP, VDB_DIR)
        dev = 'cuda' if torch.cuda.is_available() else 'cpu'
        self.col = chromadb.PersistentClient(path=VDB_DIR).get_collection('faa_handbooks')
        self.emb = SentenceTransformer('BAAI/bge-small-en-v1.5', device=dev)
        self.rr = CrossEncoder('BAAI/bge-reranker-base', device=dev)
        allc = self.col.get(include=['documents', 'metadatas'])
        self.ids, self.docs, self.meta = allc['ids'], allc['documents'], allc['metadatas']
        self.pos = {i: k for k, i in enumerate(self.ids)}
        self.bm25 = BM25Okapi([self._tok(d) for d in self.docs])

    @staticmethod
    def _tok(t):
        return re.findall(r'[a-z0-9]+', t.lower())

    def search(self, query, k=3, pool=30):
        qp = 'Represent this sentence for searching relevant passages: '
        v = self.emb.encode([qp + query], normalize_embeddings=True)
        dense = [self.pos[i] for i in self.col.query(query_embeddings=v.tolist(), n_results=pool)['ids'][0]]
        sparse = [int(s) for s in np.argsort(self.bm25.get_scores(self._tok(query)))[::-1][:pool]]
        cand = list(dict.fromkeys(dense + sparse))
        sc = self.rr.predict([(query, self.docs[c]) for c in cand])
        out = []
        for t in np.argsort(sc)[::-1][:k]:
            m = self.meta[cand[t]]
            s = float(sc[t])
            out.append(dict(score=round(s, 3), band=band(s),
                            source=SOURCE_NAMES.get(m['source'], m['source']),
                            page=m['page_label'] or f"PDF p.{m['pdf_page']}",
                            text=self.docs[cand[t]]))
        return out

    def guidance_for(self, cls, zone, k=3):
        where = zone.split(' (')[0].lower()
        q = CLASS_QUERY.get(cls, cls) + ('' if where == 'other' else f' on the {where}')
        return self.search(q, k=k)


# ------------------------------------------------------------------ report
def _snip(t, n=220):
    t = re.sub(r'\s+', ' ', t).strip()
    return t if len(t) <= n else t[:n].rsplit(' ', 1)[0] + '…'


def draft_report(meta, findings):
    L = ['# Defect report: DRAFT (requires engineer approval)', '',
         f"- **Aircraft:** {meta['aircraft']}", f"- **Zone:** {meta['zone']}",
         f"- **Inspector:** {meta['inspector']}", f"- **Date (UTC):** {meta['created_at']}",
         f"- **Detector:** {MODEL_VERSION}, confidence threshold {meta['conf']}"]
    if meta.get('notes'):
        L.append(f"- **Technician notes:** {meta['notes']}")
    L.append('')
    if not findings:
        L += ['## Findings', '', 'No damage detected at this threshold. '
              'The detector misses about half of labelled damage, so a visual inspection is still required.', '']
    else:
        L += ['## Summary', '', '| # | Type | Confidence | Size (% of image) | Priority |',
              '|---|---|---|---|---|']
        L += [f"| {f['id']} | {f['cls']} | {f['conf']:.2f} | {f['area_pct']} | {f['priority']} |" for f in findings]
        L.append('')
        for f in findings:
            L += [f"## Finding {f['id']}: {f['cls'].capitalize()} ({f['priority']} priority)", '',
                  f"- **Why:** {'; '.join(f['why'])}.",
                  f"- **Location in photo (pixels):** {f['box']}",
                  f"- **Recommended action:** {ACTIONS[f['priority']]}", '', '**FAA handbook guidance:**', '']
            ai = f.get('llm')
            if ai and ai.get('backend') != 'off':
                if ai['summary']:
                    L += [f"*AI-drafted summary ({ai['backend']} model), checked against the sources below:*", '',
                          ai['summary'], '']
                    L += [f"- [{r['id']}] {r['source']}, p. {r['page']} (relevance {r['score']:.2f}): \"{_snip(r['text'])}\""
                          for r in ai['cited']]
                else:
                    L.append('- No directly applicable guidance found in the FAA handbooks. '
                             'Assess against the aircraft SRM or manufacturer data.')
            else:
                refs = [r for r in f.get('refs', []) if r['band'] != 'not found']
                if not refs:
                    L.append('- No directly applicable passage found in the FAA handbooks.')
                for r in refs:
                    tag = '' if r['band'] == 'cited' else ' *(related, may not answer directly)*'
                    L.append(f"- {r['source']}, p. {r['page']} (relevance {r['score']:.2f}){tag}: \"{_snip(r['text'])}\"")
            L.append('')
    L += ['---', '*Allowable damage limits must be taken from the aircraft Structural Repair Manual (SRM) '
          'or manufacturer data. AeroInspect assists inspection and does not determine airworthiness.*']
    return '\n'.join(L)


# ------------------------------------------------------------------ records
SCHEMA = """
create table if not exists inspections(
  id integer primary key autoincrement, created_at text, aircraft text, zone text, inspector text,
  conf real, status text, report text, engineer text, decided_at text, engineer_notes text);
create table if not exists findings(
  id integer primary key autoincrement, inspection_id integer, n integer, cls text, conf real,
  x1 int, y1 int, x2 int, y2 int, area_pct real, priority text, refs text);
create table if not exists audit(
  id integer primary key autoincrement, ts text, inspection_id integer, actor text, action text, details text);
"""


def now():
    return datetime.datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')


def connect():
    if not os.path.exists(LOCAL_DB) and os.path.exists(DRIVE_DB):
        shutil.copy(DRIVE_DB, LOCAL_DB)
    os.makedirs(os.path.dirname(LOCAL_DB) or '.', exist_ok=True)
    con = sqlite3.connect(LOCAL_DB, check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    return con


def backup():
    try:
        os.makedirs(BASE, exist_ok=True)
        shutil.copy(LOCAL_DB, DRIVE_DB)
    except Exception:
        pass


def log(con, iid, actor, action, details=''):
    con.execute('insert into audit(ts, inspection_id, actor, action, details) values (?,?,?,?,?)',
                (now(), iid, actor, action, details))


def save_inspection(con, meta, findings, report, original, annotated):
    cur = con.execute('insert into inspections(created_at, aircraft, zone, inspector, conf, status, report) '
                      'values (?,?,?,?,?,?,?)', (meta['created_at'], meta['aircraft'], meta['zone'],
                                                 meta['inspector'], meta['conf'], 'Pending review', report))
    iid = cur.lastrowid
    for f in findings:
        con.execute('insert into findings(inspection_id, n, cls, conf, x1, y1, x2, y2, area_pct, priority, refs) '
                    'values (?,?,?,?,?,?,?,?,?,?,?)',
                    (iid, f['id'], f['cls'], f['conf'], *f['box'], f['area_pct'], f['priority'],
                     json.dumps(f.get('refs', []))))
    log(con, iid, meta['inspector'], 'submitted', f'{len(findings)} findings')
    con.commit()
    os.makedirs(IMG_DIR, exist_ok=True)
    original.convert('RGB').save(f'{IMG_DIR}/{iid}_original.jpg', quality=92)
    annotated.convert('RGB').save(f'{IMG_DIR}/{iid}_annotated.jpg', quality=92)
    backup()
    return iid


def decide(con, iid, engineer, decision, notes, report):
    status = {'Approve': 'Approved', 'Reject': 'Rejected', 'Request re-inspection': 'Re-inspection requested'}[decision]
    con.execute('update inspections set status=?, engineer=?, decided_at=?, engineer_notes=?, report=? where id=?',
                (status, engineer, now(), notes, report, iid))
    log(con, iid, engineer, status.lower(), notes[:200])
    con.commit()
    backup()
    return status


def rows(con, sql, args=()):
    return [dict(r) for r in con.execute(sql, args).fetchall()]


def image_paths(iid):
    return f'{IMG_DIR}/{iid}_original.jpg', f'{IMG_DIR}/{iid}_annotated.jpg'
