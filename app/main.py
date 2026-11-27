"""web app: uvicorn app.main:app --reload (needs DATABASE_URL). every POST is one transaction."""
import datetime
from pathlib import Path

from fastapi import FastAPI, Form, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, IntegrityError

import checks
from checks import RuleError
from db_utils import make_engine

app = FastAPI(title="Conference and Paper Review System")
engine = make_engine()
templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))

STATUSES = ["submitted", "under review", "accepted", "rejected", "withdrawn"]
AUTHOR_SLOTS = 6


# helpers
def rows(conn, sql, **params):
    return conn.execute(text(sql), params).mappings().all()


def one(conn, sql, **params):
    return conn.execute(text(sql), params).mappings().first()


def page(request, name, **ctx):
    ctx["msg"] = request.query_params.get("msg")
    ctx["err"] = request.query_params.get("err")
    return templates.TemplateResponse(request, name, ctx)


def go(url, msg=None, err=None):
    from urllib.parse import quote
    if msg:
        url += ("&" if "?" in url else "?") + "msg=" + quote(msg)
    if err:
        url += ("&" if "?" in url else "?") + "err=" + quote(err)
    return RedirectResponse(url, status_code=303)


# constraint name -> message
CONSTRAINT_MESSAGES = {
    "app_user_email_key": "This email is already used by another user.",
    "ck_paper_status": "Status must be submitted, under review, accepted, rejected or withdrawn.",
    "ck_review_score": "The overall score must be an integer from 1 to 5.",
    "ck_review_recommendation": "The recommendation must be accept or reject.",
    "uq_review_paper_reviewer": "This reviewer has already reviewed this paper (one review per reviewer and paper).",
    "uq_paper_author_position": "Two authors have the same position in this paper.",
    "uq_one_corresponding_author": "A paper can have only one corresponding author.",
    "ck_session_times": "The session must end after it starts.",
    "reviewer_years_experience_check": "Years of experience cannot be negative.",
    "paper_version_pkey": "This version number already exists for the paper.",
    "paper_version_version_no_check": "The version number must be a positive integer.",
    "paper_author_author_position_check": "Author position must be a positive integer.",
    "conference_session_conference_id_chair_id_fkey":
        "The chair must be a reviewer from this conference's reviewer pool.",
}


def explain(exc):
    orig = getattr(exc, "orig", None)
    diag = getattr(orig, "diag", None)
    name = getattr(diag, "constraint_name", None)
    if name in CONSTRAINT_MESSAGES:
        return CONSTRAINT_MESSAGES[name]
    code = getattr(orig, "pgcode", "")
    detail = getattr(diag, "message_detail", None) or str(orig).splitlines()[0]
    if code == "23503":
        return f"Operation rejected, it conflicts with related records: {detail}"
    if code == "23505":
        return f"Duplicate value rejected: {detail}"
    if code == "23514":
        return f"A check constraint failed: {name}"
    return f"The database rejected the change: {detail}"


def to_int(value, label, minimum=None):
    try:
        n = int(str(value).strip())
    except ValueError:
        raise RuleError(f"{label} must be a whole number.")
    if minimum is not None and n < minimum:
        raise RuleError(f"{label} must be at least {minimum}.")
    return n


def to_date(value, label):
    try:
        return datetime.date.fromisoformat(value.strip())
    except ValueError:
        raise RuleError(f"{label} must be a date like 2026-12-31.")


def to_time(value, label):
    try:
        return datetime.time.fromisoformat(value.strip())
    except ValueError:
        raise RuleError(f"{label} must be a time like 09:30.")


def required(value, label, max_len=None):
    value = (value or "").strip()
    if not value:
        raise RuleError(f"{label} is required.")
    if max_len and len(value) > max_len:
        raise RuleError(f"{label} is too long (max {max_len} characters).")
    return value


def optional(value):
    value = (value or "").strip()
    return value or None


def split_labels(value):
    seen, out = set(), []
    for part in (value or "").split(","):
        part = part.strip()
        if part and part.lower() not in seen:
            seen.add(part.lower())
            out.append(part)
    return out


def handle(action, back_url, ok_url, ok_msg):
    try:
        with engine.begin() as conn:
            result = action(conn)
        return go(ok_url(result) if callable(ok_url) else ok_url, msg=ok_msg)
    except RuleError as e:
        return go(back_url, err=str(e))
    except (IntegrityError, DBAPIError) as e:
        return go(back_url, err=explain(e))


# home, health
@app.get("/health")
def health():
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return {"status": "ok"}


@app.get("/")
def index(request: Request):
    with engine.connect() as conn:
        counts = {
            t: conn.execute(text(f"SELECT COUNT(*) FROM {t}")).scalar()
            for t in ["app_user", "paper", "review", "conference_session", "conference"]
        }
    return page(request, "index.html", counts=counts)


# users
USER_LIST_SQL = """
    SELECT u.user_id, u.given_name, u.surname, u.email, u.affiliation, u.country, u.phone_number,
           (a.author_id IS NOT NULL)   AS is_author,
           (r.reviewer_id IS NOT NULL) AS is_reviewer,
           r.years_experience
    FROM app_user u
    LEFT JOIN author a   ON a.author_id   = u.user_id
    LEFT JOIN reviewer r ON r.reviewer_id = u.user_id
    ORDER BY u.user_id"""


@app.get("/users")
def users_list(request: Request):
    with engine.connect() as conn:
        return page(request, "users.html", users=rows(conn, USER_LIST_SQL))


@app.get("/users/new")
def user_new(request: Request):
    return page(request, "user_form.html", u=None, areas="", expertise="")


@app.get("/users/{user_id}/edit")
def user_edit(request: Request, user_id: int):
    with engine.connect() as conn:
        u = one(conn, """
            SELECT u.*, a.orcid, (a.author_id IS NOT NULL) AS is_author,
                   (r.reviewer_id IS NOT NULL) AS is_reviewer, r.years_experience
            FROM app_user u
            LEFT JOIN author a ON a.author_id = u.user_id
            LEFT JOIN reviewer r ON r.reviewer_id = u.user_id
            WHERE u.user_id = :id""", id=user_id)
        if not u:
            return go("/users", err="User not found.")
        areas = ", ".join(r.area_label for r in rows(conn,
            "SELECT area_label FROM author_research_area WHERE author_id = :id ORDER BY 1", id=user_id))
        expertise = ", ".join(r.area_label for r in rows(conn,
            "SELECT area_label FROM reviewer_expertise WHERE reviewer_id = :id ORDER BY 1", id=user_id))
    return page(request, "user_form.html", u=u, areas=areas, expertise=expertise)


def save_user(conn, user_id, f):
    given = required(f["given_name"], "Given name", 60)
    surname = required(f["surname"], "Surname", 60)
    email = required(f["email"], "Email", 120)
    if "@" not in email:
        raise RuleError("Email does not look valid.")
    affiliation = required(f["affiliation"], "Affiliation", 120)
    country = required(f["country"], "Country", 60)
    phone = optional(f["phone_number"])
    is_author, is_reviewer = bool(f["is_author"]), bool(f["is_reviewer"])
    if not (is_author or is_reviewer):
        raise RuleError("A user must be an author, a reviewer, or both.")
    years = to_int(f["years_experience"] or "0", "Years of experience", 0) if is_reviewer else None
    params = dict(g=given, s=surname, e=email, a=affiliation, c=country, p=phone)

    if user_id is None:
        user_id = conn.execute(text("""
            INSERT INTO app_user (given_name, surname, email, affiliation, country, phone_number)
            VALUES (:g, :s, :e, :a, :c, :p) RETURNING user_id"""), params).scalar()
    else:
        n = conn.execute(text("""
            UPDATE app_user SET given_name = :g, surname = :s, email = :e,
                   affiliation = :a, country = :c, phone_number = :p
            WHERE user_id = :id"""), dict(params, id=user_id)).rowcount
        if n == 0:
            raise RuleError("User not found.")

    if is_author:
        conn.execute(text("""
            INSERT INTO author (author_id, orcid) VALUES (:id, :o)
            ON CONFLICT (author_id) DO UPDATE SET orcid = EXCLUDED.orcid"""),
            {"id": user_id, "o": optional(f["orcid"])})
        conn.execute(text("DELETE FROM author_research_area WHERE author_id = :id"), {"id": user_id})
        for label in split_labels(f["research_areas"]):
            conn.execute(text("INSERT INTO author_research_area VALUES (:id, :l)"), {"id": user_id, "l": label})
    else:
        # fails if the author still has papers
        conn.execute(text("DELETE FROM author WHERE author_id = :id"), {"id": user_id})

    if is_reviewer:
        conn.execute(text("""
            INSERT INTO reviewer (reviewer_id, years_experience) VALUES (:id, :y)
            ON CONFLICT (reviewer_id) DO UPDATE SET years_experience = EXCLUDED.years_experience"""),
            {"id": user_id, "y": years})
        conn.execute(text("DELETE FROM reviewer_expertise WHERE reviewer_id = :id"), {"id": user_id})
        for label in split_labels(f["expertise"]):
            conn.execute(text("INSERT INTO reviewer_expertise VALUES (:id, :l)"), {"id": user_id, "l": label})
    else:
        conn.execute(text("DELETE FROM reviewer WHERE reviewer_id = :id"), {"id": user_id})
    return user_id


USER_FIELDS = ("given_name", "surname", "email", "affiliation", "country", "phone_number",
               "is_author", "orcid", "research_areas", "is_reviewer", "years_experience", "expertise")


async def read_form(request, names):
    data = await request.form()
    return {n: data.get(n, "") for n in names}


@app.post("/users")
async def user_create(request: Request):
    f = await read_form(request, USER_FIELDS)
    return handle(lambda c: save_user(c, None, f), "/users/new", "/users", "User created.")


@app.post("/users/{user_id}")
async def user_update(request: Request, user_id: int):
    f = await read_form(request, USER_FIELDS)
    return handle(lambda c: save_user(c, user_id, f), f"/users/{user_id}/edit", "/users", "User updated.")


@app.post("/users/{user_id}/delete")
def user_delete(user_id: int):
    def action(conn):
        n = conn.execute(text("DELETE FROM app_user WHERE user_id = :id"), {"id": user_id}).rowcount
        if n == 0:
            raise RuleError("User not found.")
    return handle(action, "/users", "/users", "User deleted.")


# papers
@app.get("/papers")
def papers_list(request: Request):
    with engine.connect() as conn:
        papers = rows(conn, """
            SELECT p.paper_id, p.title, p.status, p.submission_date, t.name AS track, c.acronym,
                   s.title AS session_title,
                   (SELECT string_agg(u.given_name || ' ' || u.surname, ', ' ORDER BY pa.author_position)
                    FROM paper_author pa JOIN app_user u ON u.user_id = pa.author_id
                    WHERE pa.paper_id = p.paper_id) AS authors,
                   (SELECT MAX(version_no) FROM paper_version v WHERE v.paper_id = p.paper_id) AS current_version
            FROM paper p
            JOIN track t ON t.track_id = p.track_id
            JOIN conference c ON c.conference_id = t.conference_id
            LEFT JOIN conference_session s ON s.session_id = p.session_id
            ORDER BY p.paper_id""")
    return page(request, "papers.html", papers=papers)


def paper_form_data(conn):
    return dict(
        statuses=STATUSES,
        tracks=rows(conn, """SELECT t.track_id, t.name, c.acronym FROM track t
                             JOIN conference c ON c.conference_id = t.conference_id ORDER BY t.track_id"""),
        sessions=rows(conn, """SELECT s.session_id, s.title, s.session_date, c.acronym
                               FROM conference_session s JOIN conference c ON c.conference_id = s.conference_id
                               ORDER BY s.session_id"""),
        authors=rows(conn, """SELECT a.author_id, u.given_name || ' ' || u.surname AS name
                              FROM author a JOIN app_user u ON u.user_id = a.author_id ORDER BY a.author_id"""),
        slots=range(1, AUTHOR_SLOTS + 1),
    )


@app.get("/papers/new")
def paper_new(request: Request):
    with engine.connect() as conn:
        data = paper_form_data(conn)
    return page(request, "paper_form.html", p=None, keywords="", current={}, versions=[],
                today=datetime.date.today().isoformat(), **data)


@app.get("/papers/{paper_id}")
def paper_edit(request: Request, paper_id: int):
    with engine.connect() as conn:
        p = one(conn, "SELECT * FROM paper WHERE paper_id = :id", id=paper_id)
        if not p:
            return go("/papers", err="Paper not found.")
        keywords = ", ".join(r.keyword for r in rows(conn,
            "SELECT keyword FROM paper_keyword WHERE paper_id = :id ORDER BY 1", id=paper_id))
        authors = rows(conn, """SELECT author_id, author_position, is_corresponding FROM paper_author
                                WHERE paper_id = :id ORDER BY author_position""", id=paper_id)
        current = {a.author_position: a for a in authors}
        versions = rows(conn, """SELECT * FROM paper_version WHERE paper_id = :id
                                 ORDER BY version_no DESC""", id=paper_id)
        reviews = rows(conn, """SELECT r.review_id, u.given_name || ' ' || u.surname AS reviewer,
                                       r.overall_score, r.recommendation
                                FROM review r JOIN app_user u ON u.user_id = r.reviewer_id
                                WHERE r.paper_id = :id ORDER BY r.review_id""", id=paper_id)
        data = paper_form_data(conn)
    return page(request, "paper_form.html", p=p, keywords=keywords, current=current,
                versions=versions, reviews=reviews, today=None, **data)


def parse_authors(form):
    ids = form.getlist("author_id")
    corr_slot = form.get("corresponding", "")
    result = []
    for slot, raw in enumerate(ids, start=1):
        if raw.strip():
            result.append((int(raw), str(slot) == corr_slot))
    return result


def save_paper_children(conn, paper_id, keywords, authors):
    conn.execute(text("DELETE FROM paper_keyword WHERE paper_id = :id"), {"id": paper_id})
    for k in keywords:
        conn.execute(text("INSERT INTO paper_keyword VALUES (:id, :k)"), {"id": paper_id, "k": k[:60]})
    conn.execute(text("DELETE FROM paper_author WHERE paper_id = :id"), {"id": paper_id})
    for pos, (author_id, is_corr) in enumerate(authors, start=1):
        conn.execute(text("""INSERT INTO paper_author (paper_id, author_id, author_position, is_corresponding)
                             VALUES (:p, :a, :pos, :c)"""),
                     {"p": paper_id, "a": author_id, "pos": pos, "c": is_corr})


def paper_fields(form):
    return dict(
        track_id=to_int(form.get("track_id", ""), "Track"),
        title=required(form.get("title"), "Title", 250),
        abstract=required(form.get("abstract"), "Abstract"),
        submission_date=to_date(form.get("submission_date", ""), "Submission date"),
        status=form.get("status", "submitted"),
        session_id=int(form["session_id"]) if form.get("session_id") else None,
    )


@app.post("/papers")
async def paper_create(request: Request):
    form = await request.form()

    def action(conn):
        f = paper_fields(form)
        authors = parse_authors(form)
        checks.check_one_corresponding_author(authors)
        checks.check_session_assignment(conn, f["status"], f["track_id"], f["session_id"])
        file_location = required(form.get("file_location"), "File location of version 1", 300)
        pid = conn.execute(text("""
            INSERT INTO paper (track_id, title, abstract, submission_date, status, session_id)
            VALUES (:track_id, :title, :abstract, :submission_date, :status, :session_id)
            RETURNING paper_id"""), f).scalar()
        save_paper_children(conn, pid, split_labels(form.get("keywords")), authors)
        conn.execute(text("""INSERT INTO paper_version (paper_id, version_no, file_location, change_note)
                             VALUES (:p, 1, :f, 'First version')"""), {"p": pid, "f": file_location})
        return pid
    return handle(action, "/papers/new", lambda pid: f"/papers/{pid}", "Paper created.")


@app.post("/papers/{paper_id}")
async def paper_update(request: Request, paper_id: int):
    form = await request.form()

    def action(conn):
        f = paper_fields(form)
        authors = parse_authors(form)
        checks.check_one_corresponding_author(authors)
        # check 2
        checks.check_session_assignment(conn, f["status"], f["track_id"], f["session_id"])
        # check 1
        checks.check_authors_not_reviewers(conn, paper_id, [a for a, _ in authors])
        n = conn.execute(text("""
            UPDATE paper SET track_id = :track_id, title = :title, abstract = :abstract,
                   submission_date = :submission_date, status = :status, session_id = :session_id
            WHERE paper_id = :id"""), dict(f, id=paper_id)).rowcount
        if n == 0:
            raise RuleError("Paper not found.")
        save_paper_children(conn, paper_id, split_labels(form.get("keywords")), authors)
    return handle(action, f"/papers/{paper_id}", f"/papers/{paper_id}", "Paper saved.")


@app.post("/papers/{paper_id}/delete")
def paper_delete(paper_id: int):
    def action(conn):
        # cascades remove versions, keywords, authors, reviews
        n = conn.execute(text("DELETE FROM paper WHERE paper_id = :id"), {"id": paper_id}).rowcount
        if n == 0:
            raise RuleError("Paper not found.")
    return handle(action, f"/papers/{paper_id}", "/papers", "Paper deleted.")


# versions
@app.post("/papers/{paper_id}/versions")
async def version_add(request: Request, paper_id: int):
    form = await request.form()

    def action(conn):
        file_location = required(form.get("file_location"), "File location", 300)
        raw = (form.get("version_no") or "").strip()
        if raw:
            no = to_int(raw, "Version number", 1)
        else:
            no = conn.execute(text(
                "SELECT COALESCE(MAX(version_no), 0) + 1 FROM paper_version WHERE paper_id = :p"),
                {"p": paper_id}).scalar()
        conn.execute(text("""INSERT INTO paper_version (paper_id, version_no, file_location, change_note)
                             VALUES (:p, :n, :f, :c)"""),
                     {"p": paper_id, "n": no, "f": file_location, "c": optional(form.get("change_note"))})
    return handle(action, f"/papers/{paper_id}", f"/papers/{paper_id}", "Version added.")


@app.post("/papers/{paper_id}/versions/{version_no}")
async def version_update(request: Request, paper_id: int, version_no: int):
    form = await request.form()

    def action(conn):
        n = conn.execute(text("""UPDATE paper_version SET file_location = :f, change_note = :c
                                 WHERE paper_id = :p AND version_no = :n"""),
                         {"f": required(form.get("file_location"), "File location", 300),
                          "c": optional(form.get("change_note")), "p": paper_id, "n": version_no}).rowcount
        if n == 0:
            raise RuleError("Version not found.")
    return handle(action, f"/papers/{paper_id}", f"/papers/{paper_id}", "Version updated.")


@app.post("/papers/{paper_id}/versions/{version_no}/delete")
def version_delete(paper_id: int, version_no: int):
    def action(conn):
        left = conn.execute(text("SELECT COUNT(*) FROM paper_version WHERE paper_id = :p"),
                            {"p": paper_id}).scalar()
        if left <= 1:
            raise RuleError("A paper must keep at least one version.")
        n = conn.execute(text("DELETE FROM paper_version WHERE paper_id = :p AND version_no = :n"),
                         {"p": paper_id, "n": version_no}).rowcount
        if n == 0:
            raise RuleError("Version not found.")
    return handle(action, f"/papers/{paper_id}", f"/papers/{paper_id}", "Version deleted.")


# reviews
@app.get("/reviews")
def reviews_list(request: Request):
    with engine.connect() as conn:
        reviews = rows(conn, """
            SELECT r.review_id, r.paper_id, p.title, r.reviewer_id,
                   u.given_name || ' ' || u.surname AS reviewer,
                   r.overall_score, r.recommendation, r.review_submission_date
            FROM review r
            JOIN paper p ON p.paper_id = r.paper_id
            JOIN app_user u ON u.user_id = r.reviewer_id
            ORDER BY r.review_id""")
    return page(request, "reviews.html", reviews=reviews)


def review_form_data(conn):
    return dict(
        papers=rows(conn, "SELECT paper_id, title, status FROM paper ORDER BY paper_id"),
        reviewers=rows(conn, """SELECT r.reviewer_id, u.given_name || ' ' || u.surname AS name
                                FROM reviewer r JOIN app_user u ON u.user_id = r.reviewer_id
                                ORDER BY r.reviewer_id"""),
    )


@app.get("/reviews/new")
def review_new(request: Request):
    with engine.connect() as conn:
        data = review_form_data(conn)
    return page(request, "review_form.html", r=None, today=datetime.date.today().isoformat(), **data)


@app.get("/reviews/{review_id}/edit")
def review_edit(request: Request, review_id: int):
    with engine.connect() as conn:
        r = one(conn, "SELECT * FROM review WHERE review_id = :id", id=review_id)
        if not r:
            return go("/reviews", err="Review not found.")
        data = review_form_data(conn)
    return page(request, "review_form.html", r=r, today=None, **data)


def review_values(form):
    score = to_int(form.get("overall_score", ""), "Overall score")
    return dict(
        score=score,
        rec=form.get("recommendation", ""),
        comments=required(form.get("comments_for_authors"), "Comments for authors"),
        conf=optional(form.get("confidential_comments")),
        day=to_date(form.get("review_submission_date", ""), "Submission date"),
    )


@app.post("/reviews")
async def review_create(request: Request):
    form = await request.form()

    def action(conn):
        paper_id = to_int(form.get("paper_id", ""), "Paper")
        reviewer_id = to_int(form.get("reviewer_id", ""), "Reviewer")
        checks.check_not_self_review(conn, paper_id, reviewer_id)
        v = review_values(form)
        return conn.execute(text("""
            INSERT INTO review (paper_id, reviewer_id, overall_score, recommendation,
                                comments_for_authors, confidential_comments, review_submission_date)
            VALUES (:p, :r, :score, :rec, :comments, :conf, :day) RETURNING review_id"""),
            dict(v, p=paper_id, r=reviewer_id)).scalar()
    return handle(action, "/reviews/new", "/reviews", "Review saved.")


@app.post("/reviews/{review_id}")
async def review_update(request: Request, review_id: int):
    form = await request.form()

    def action(conn):
        cur = one(conn, "SELECT paper_id, reviewer_id FROM review WHERE review_id = :id", id=review_id)
        if not cur:
            raise RuleError("Review not found.")
        checks.check_not_self_review(conn, cur.paper_id, cur.reviewer_id)
        conn.execute(text("""
            UPDATE review SET overall_score = :score, recommendation = :rec,
                   comments_for_authors = :comments, confidential_comments = :conf,
                   review_submission_date = :day
            WHERE review_id = :id"""), dict(review_values(form), id=review_id))
    return handle(action, f"/reviews/{review_id}/edit", "/reviews", "Review updated.")


@app.post("/reviews/{review_id}/delete")
def review_delete(review_id: int):
    def action(conn):
        n = conn.execute(text("DELETE FROM review WHERE review_id = :id"), {"id": review_id}).rowcount
        if n == 0:
            raise RuleError("Review not found.")
    return handle(action, "/reviews", "/reviews", "Review deleted.")


# sessions
@app.get("/sessions")
def sessions_list(request: Request):
    with engine.connect() as conn:
        sessions = rows(conn, """
            SELECT s.session_id, s.title, c.acronym, s.session_date, s.start_time, s.end_time, s.room_label,
                   u.given_name || ' ' || u.surname AS chair,
                   (SELECT COUNT(*) FROM paper p WHERE p.session_id = s.session_id) AS papers
            FROM conference_session s
            JOIN conference c ON c.conference_id = s.conference_id
            JOIN app_user u ON u.user_id = s.chair_id
            ORDER BY s.session_id""")
    return page(request, "sessions.html", sessions=sessions)


def session_form_data(conn):
    return dict(
        conferences=rows(conn, "SELECT conference_id, acronym, city FROM conference ORDER BY conference_id"),
        reviewers=rows(conn, """SELECT r.reviewer_id, u.given_name || ' ' || u.surname AS name,
                                       (SELECT string_agg(cr.conference_id::text, ',' ORDER BY cr.conference_id)
                                        FROM conference_reviewer cr WHERE cr.reviewer_id = r.reviewer_id) AS pools
                                FROM reviewer r JOIN app_user u ON u.user_id = r.reviewer_id
                                ORDER BY r.reviewer_id"""),
    )


@app.get("/sessions/new")
def session_new(request: Request):
    with engine.connect() as conn:
        data = session_form_data(conn)
    return page(request, "session_form.html", s=None, **data)


@app.get("/sessions/{session_id}/edit")
def session_edit(request: Request, session_id: int):
    with engine.connect() as conn:
        s = one(conn, "SELECT * FROM conference_session WHERE session_id = :id", id=session_id)
        if not s:
            return go("/sessions", err="Session not found.")
        papers = rows(conn, "SELECT paper_id, title FROM paper WHERE session_id = :id ORDER BY paper_id",
                      id=session_id)
        data = session_form_data(conn)
    return page(request, "session_form.html", s=s, papers=papers, **data)


def session_values(form):
    start, end = to_time(form.get("start_time", ""), "Start time"), to_time(form.get("end_time", ""), "End time")
    if end <= start:
        raise RuleError("The session must end after it starts.")
    return dict(
        conf=to_int(form.get("conference_id", ""), "Conference"),
        title=required(form.get("title"), "Title", 150),
        day=to_date(form.get("session_date", ""), "Date"),
        start=start, end=end,
        room=required(form.get("room_label"), "Room", 40),
        chair=to_int(form.get("chair_id", ""), "Chair"),
    )


@app.post("/sessions")
async def session_create(request: Request):
    form = await request.form()

    def action(conn):
        return conn.execute(text("""
            INSERT INTO conference_session (conference_id, title, session_date, start_time, end_time,
                                            room_label, chair_id)
            VALUES (:conf, :title, :day, :start, :end, :room, :chair) RETURNING session_id"""),
            session_values(form)).scalar()
    return handle(action, "/sessions/new", "/sessions", "Session created.")


@app.post("/sessions/{session_id}")
async def session_update(request: Request, session_id: int):
    form = await request.form()

    def action(conn):
        v = session_values(form)
        checks.check_session_conference_change(conn, session_id, v["conf"])
        n = conn.execute(text("""
            UPDATE conference_session SET conference_id = :conf, title = :title, session_date = :day,
                   start_time = :start, end_time = :end, room_label = :room, chair_id = :chair
            WHERE session_id = :id"""), dict(v, id=session_id)).rowcount
        if n == 0:
            raise RuleError("Session not found.")
    return handle(action, f"/sessions/{session_id}/edit", "/sessions", "Session updated.")


@app.post("/sessions/{session_id}/delete")
def session_delete(session_id: int):
    def action(conn):
        # papers stay, session_id becomes NULL
        n = conn.execute(text("DELETE FROM conference_session WHERE session_id = :id"),
                         {"id": session_id}).rowcount
        if n == 0:
            raise RuleError("Session not found.")
    return handle(action, "/sessions", "/sessions", "Session deleted.")


# read-only pages
@app.get("/conferences")
def conferences(request: Request):
    with engine.connect() as conn:
        confs = rows(conn, "SELECT * FROM conference ORDER BY conference_id")
        data = []
        for c in confs:
            data.append(dict(
                c=c,
                hosts=", ".join(r.host_name for r in rows(conn,
                    "SELECT host_name FROM conference_host WHERE conference_id = :id ORDER BY 1", id=c.conference_id)),
                tracks=rows(conn, """SELECT t.track_id, t.name, t.research_area,
                                            u.given_name || ' ' || u.surname AS coordinator
                                     FROM track t JOIN app_user u ON u.user_id = t.coordinator_id
                                     WHERE t.conference_id = :id ORDER BY t.track_id""", id=c.conference_id),
                pool=rows(conn, """SELECT r.reviewer_id, u.given_name || ' ' || u.surname AS name, r.years_experience
                                   FROM conference_reviewer cr
                                   JOIN reviewer r ON r.reviewer_id = cr.reviewer_id
                                   JOIN app_user u ON u.user_id = r.reviewer_id
                                   WHERE cr.conference_id = :id ORDER BY r.reviewer_id""", id=c.conference_id),
            ))
    return page(request, "conferences.html", data=data)


@app.get("/schedule")
def schedule(request: Request):
    with engine.connect() as conn:
        sched = rows(conn, """SELECT * FROM accepted_paper_schedule
                              ORDER BY conference_id, session_date, start_time, session_id, paper_id""")
    return page(request, "schedule.html", sched=sched)
