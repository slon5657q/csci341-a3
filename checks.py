"""application checks (self review, session assignment) + a few extra rules"""
from sqlalchemy import text


class RuleError(Exception):
    pass


def check_not_self_review(conn, paper_id, reviewer_id):
    row = conn.execute(
        text("SELECT 1 FROM paper_author WHERE paper_id = :p AND author_id = :r"),
        {"p": paper_id, "r": reviewer_id},
    ).first()
    if row:
        raise RuleError(
            f"Self-review rejected: user {reviewer_id} is an author of paper {paper_id}."
        )


def check_authors_not_reviewers(conn, paper_id, author_ids):
    if not author_ids:
        return
    row = conn.execute(
        text("SELECT reviewer_id FROM review "
             "WHERE paper_id = :p AND reviewer_id = ANY(:ids) LIMIT 1"),
        {"p": paper_id, "ids": list(author_ids)},
    ).first()
    if row:
        raise RuleError(
            f"Author change rejected: user {row.reviewer_id} already reviewed "
            f"paper {paper_id} and cannot also be its author."
        )


def check_session_assignment(conn, status, track_id, session_id):
    # gets the values the paper will have after the change
    if session_id is None:
        return
    if status != "accepted":
        raise RuleError(
            f"Session assignment rejected: only accepted papers can be scheduled "
            f"(status is '{status}')."
        )
    row = conn.execute(
        text("""SELECT t.conference_id AS track_conf, s.conference_id AS session_conf
                FROM track t, conference_session s
                WHERE t.track_id = :t AND s.session_id = :s"""),
        {"t": track_id, "s": session_id},
    ).first()
    if row is None:
        raise RuleError("Session assignment rejected: unknown track or session.")
    if row.track_conf != row.session_conf:
        raise RuleError(
            f"Session assignment rejected: the paper's track is in conference "
            f"{row.track_conf}, but the session is in conference {row.session_conf}."
        )


def check_session_conference_change(conn, session_id, new_conference_id):
    row = conn.execute(
        text("""SELECT p.paper_id FROM paper p
                JOIN track t ON t.track_id = p.track_id
                WHERE p.session_id = :s AND t.conference_id <> :c LIMIT 1"""),
        {"s": session_id, "c": new_conference_id},
    ).first()
    if row:
        raise RuleError(
            f"Session change rejected: paper {row.paper_id} is scheduled in this "
            f"session and belongs to a different conference."
        )


def check_one_corresponding_author(authors):
    # authors = list of (author_id, is_corresponding)
    if not authors:
        raise RuleError("A paper needs at least one author.")
    ids = [a for a, _ in authors]
    if len(ids) != len(set(ids)):
        raise RuleError("The same author is listed twice.")
    n = sum(1 for _, c in authors if c)
    if n != 1:
        raise RuleError(f"A paper needs exactly one corresponding author (got {n}).")
