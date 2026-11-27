-- seed data, run after schema.sql (everything is made up)

BEGIN;

-- users (13)
INSERT INTO app_user (user_id, given_name, surname, email, affiliation, country, phone_number) VALUES
 (1,  'Arman',   'Armanov',    'arman.armanov@example.com',    'Astana Data Institute', 'Kazakhstan',     '+77001112233'),
 (2,  'Amina',   'Aminova',    'amina.aminova@example.com',    'Steppe University',     'Kazakhstan',     '+77015556677'),
 (3,  'Dana',    'Serikova',   'dana.serikova@example.com',    'Steppe University',     'Kazakhstan',     NULL),
 (4,  'Timur',   'Bekov',      'timur.bekov@example.com',      'Almaty Tech Society',   'Kazakhstan',     '+77024448899'),
 (5,  'John',    'Carter',     'john.carter@example.com',      'Northfield College',    'United Kingdom', NULL),
 (6,  'Nurlan',  'Abenov',     'nurlan.abenov@example.com',    'Astana Data Institute', 'Kazakhstan',     '+77052223344'),
 (7,  'Elena',   'Kim',        'elena.kim@example.com',        'Almaty Tech Society',   'Kazakhstan',     '+77018887766'),
 (8,  'Aigerim', 'Sadykova',   'aigerim.sadykova@example.com', 'Steppe University',     'Kazakhstan',     '+77071239900'),
 (9,  'Laura',   'Nurlanova',  'laura.nurlanova@example.com',  'Astana Data Institute', 'Kazakhstan',     '+77033334455'),
 (10, 'Ruslan',  'Omarov',     'ruslan.omarov@example.com',    'Almaty Tech Society',   'Kazakhstan',     NULL),
 (11, 'Maxim',   'Petrov',     'maxim.petrov@example.com',     'Northfield College',    'United Kingdom', '+447700900123'),
 (12, 'Sofia',   'Rossi',      'sofia.rossi@example.com',      'Rhine Informatics Institute', 'Germany',  '+4915112345678'),
 (13, 'Yerlan',  'Tulegenov',  'yerlan.tulegenov@example.com', 'Steppe University',     'Kazakhstan',     '+77079990011');

-- authors: 1 Arman, 2 Amina, 3 Dana, 4 Timur, 5 John, 6 Nurlan, 7 Elena, 8 Aigerim
INSERT INTO author (author_id, orcid) VALUES
 (1, '0000-0002-1111-0001'),
 (2, '0000-0002-1111-0002'),
 (3, NULL),
 (4, '0000-0002-1111-0004'),
 (5, '0000-0002-1111-0005'),
 (6, NULL),
 (7, '0000-0002-1111-0007'),
 (8, '0000-0002-1111-0008');

INSERT INTO author_research_area (author_id, area_label) VALUES
 (1, 'Data Mining'), (1, 'Machine Learning'),
 (2, 'Machine Learning'), (2, 'Databases'),
 (3, 'Databases'),
 (4, 'Databases'), (4, 'Networks'),
 (5, 'Machine Learning'),
 (6, 'Data Mining'),
 (7, 'Machine Learning'), (7, 'Information Retrieval'),
 (8, 'Databases');

-- reviewers: 1, 7, 8 also authors; 9..13 reviewer-only. Maxim (11) has no reviews.
INSERT INTO reviewer (reviewer_id, years_experience) VALUES
 (1, 6), (7, 7), (8, 5), (9, 8), (10, 2), (11, 4), (12, 12), (13, 3);

INSERT INTO reviewer_expertise (reviewer_id, area_label) VALUES
 (1, 'Data Mining'), (1, 'Machine Learning'),
 (7, 'Machine Learning'), (7, 'Information Retrieval'),
 (8, 'Databases'), (8, 'Machine Learning'),
 (9, 'Databases'), (9, 'Data Mining'),
 (10, 'Databases'),
 (11, 'Databases'), (11, 'Networks'),
 (12, 'Databases'), (12, 'Networks'),
 (13, 'Databases');

-- conferences (3)
-- 1 is in Astana, 2 in Almaty, 3 in Berlin (conference 3 has no papers)
INSERT INTO conference (conference_id, name, acronym, description, city, country,
                        start_date, end_date, submission_deadline, review_deadline) VALUES
 (1, 'International Conference on Data Systems', 'ICDS 2027',
     'Databases, query processing and data management.',
     'Astana', 'Kazakhstan', '2027-03-15', '2027-03-18', '2026-10-15', '2026-11-30'),
 (2, 'Almaty AI and Statistics Conference', 'AISC 2027',
     'Applied machine learning and statistics.',
     'Almaty', 'Kazakhstan', '2027-02-10', '2027-02-12', '2026-09-20', '2026-11-10'),
 (3, 'European Data Engineering Workshop', 'EDEW 2027',
     'Pipelines, data quality and data platforms.',
     'Berlin', 'Germany', '2027-06-10', '2027-06-11', '2027-01-31', '2027-03-15');

INSERT INTO conference_host (conference_id, host_name) VALUES
 (1, 'Astana Data Institute'), (1, 'Steppe University'),
 (2, 'Almaty Tech Society'),
 (3, 'Rhine Informatics Institute');

INSERT INTO conference_reviewer (conference_id, reviewer_id) VALUES
 (1, 1), (1, 8), (1, 9), (1, 10), (1, 11),
 (2, 1), (2, 7), (2, 8), (2, 12), (2, 13),
 (3, 9), (3, 12);

-- tracks (5)
-- track 5 (conference 3) is empty
INSERT INTO track (track_id, conference_id, name, description, research_area, coordinator_id) VALUES
 (1, 1, 'Database Systems',  'Storage, indexing and query optimization.', 'Databases',        9),
 (2, 1, 'Data Mining',       'Patterns, graphs and entity resolution.',   'Data Mining',      8),
 (3, 2, 'Machine Learning',  'Learning methods and their evaluation.',    'Machine Learning', 7),
 (4, 2, 'Applied AI',        'AI in real applications.',                  'Machine Learning', 8),
 (5, 3, 'Data Engineering',  'Pipelines and data quality.',               'Databases',        12);

-- sessions (5)
-- session 2 (Astana) and session 5 (Almaty) are empty
INSERT INTO conference_session (session_id, conference_id, title, session_date, start_time, end_time, room_label, chair_id) VALUES
 (1, 1, 'Query Processing I',        '2027-03-16', '09:00', '10:30', 'A101',   9),
 (2, 1, 'Poster Session',            '2027-03-17', '09:00', '10:30', 'B201',   10),
 (3, 1, 'Indexing and Workloads',    '2027-03-16', '11:00', '12:30', 'A102',   8),
 (4, 2, 'Learning for Sensors',      '2027-02-11', '10:00', '11:30', 'Hall 1', 7),
 (5, 2, 'Closing Discussion',        '2027-02-12', '14:00', '15:30', 'Hall 2', 13);

-- papers (12)
-- accepted: 1,2,3,7   rejected: 4,8   under review: 5,12   submitted: 6   withdrawn: 9,10,11
-- accepted with session: 1,2,7   accepted without session: 3
INSERT INTO paper (paper_id, track_id, title, abstract, submission_date, status, session_id) VALUES
 (1, 1, 'Learned Cardinality Estimation for Query Optimizers',
        'We use machine learning to predict the number of rows returned by join queries and compare the estimates with histogram-based statistics.',
        '2026-09-30', 'accepted', 1),
 (2, 1, 'Index Selection Under Workload Drift',
        'We study how the best set of indexes changes when the query workload shifts over time and propose a cheap way to re-check the choice.',
        '2026-10-02', 'accepted', 3),
 (3, 1, 'Benchmarking Distributed Transactions',
        'A repeatable benchmark for comparing commit protocols in distributed relational databases.',
        '2026-10-05', 'accepted', NULL),
 (4, 2, 'Frequent Pattern Mining on Data Streams',
        'We revisit frequent itemset mining on unbounded streams with a fixed memory budget.',
        '2026-10-08', 'rejected', NULL),
 (5, 2, 'Graph Embeddings for Entity Resolution',
        'Machine Learning on graph embeddings is used to decide whether two records describe the same person.',
        '2026-10-10', 'under review', NULL),
 (6, 2, 'Schema Matching with Language Models',
        'Can large language models match columns across two schemas without training data?',
        '2026-10-12', 'submitted', NULL),
 (7, 3, 'Transformer Models for Sensor Anomaly Detection',
        'Anomaly detection on industrial sensor streams. MACHINE LEARNING models based on transformers are compared with classical baselines.',
        '2026-09-01', 'accepted', 4),
 (8, 3, 'Naive Bayes Revisited',
        'A short study of when a simple Bayes classifier is still competitive with deep models.',
        '2026-09-03', 'rejected', NULL),
 (9, 4, 'Federated Learning on Edge Devices',
        'Training shared models on phones without moving the raw data to a server.',
        '2026-09-05', 'withdrawn', NULL),
 (10, 4, 'Explainable Recommendation for Small Shops',
        'Explaining product recommendations to shop owners who do not have a data team.',
        '2026-09-06', 'withdrawn', NULL),
 (11, 3, 'Active Learning for Label Cleaning',
        'Choosing which noisy labels a human should check first.',
        '2026-09-07', 'withdrawn', NULL),
 (12, 4, 'Prompt Patterns for Data Cleaning',
        'We collect prompt patterns for cleaning tables and measure them with machine learning evaluation metrics.',
        '2026-09-10', 'under review', NULL);

INSERT INTO paper_keyword (paper_id, keyword) VALUES
 (1, 'query optimization'), (1, 'cardinality'), (1, 'learned models'),
 (2, 'indexing'), (2, 'workload'),
 (3, 'transactions'), (3, 'benchmark'),
 (4, 'streams'), (4, 'itemsets'),
 (5, 'entity resolution'), (5, 'graphs'),
 (6, 'schema matching'), (6, 'language models'),
 (7, 'anomaly detection'), (7, 'sensors'), (7, 'transformers'),
 (8, 'classification'), (8, 'bayes'),
 (9, 'federated learning'), (9, 'edge'),
 (10, 'recommendation'), (10, 'explainability'),
 (11, 'active learning'), (11, 'noisy labels'),
 (12, 'data cleaning'), (12, 'prompts');

-- (paper, author, position, corresponding)
INSERT INTO paper_author (paper_id, author_id, author_position, is_corresponding) VALUES
 (1, 3, 1, TRUE),  (1, 4, 2, FALSE),
 (2, 5, 1, TRUE),  (2, 1, 2, FALSE),
 (3, 4, 1, TRUE),
 (4, 6, 1, TRUE),  (4, 2, 2, FALSE),
 (5, 3, 1, FALSE), (5, 7, 2, TRUE),
 (6, 2, 1, TRUE),  (6, 8, 2, FALSE),
 (7, 5, 1, TRUE),  (7, 3, 2, FALSE),
 (8, 6, 1, TRUE),
 (9, 2, 1, TRUE),  (9, 4, 2, FALSE),
 (10, 2, 1, TRUE), (10, 5, 2, FALSE),
 (11, 3, 1, TRUE), (11, 2, 2, FALSE),
 (12, 1, 1, TRUE), (12, 5, 2, FALSE);

-- versions: 19 rows, some papers have gaps in the numbering (1, 2, 4 / 1, 3)
INSERT INTO paper_version (paper_id, version_no, file_location, uploaded_at, change_note) VALUES
 (1, 1, 'files/paper01/v1.pdf', '2026-09-30 10:15:00', 'First submission'),
 (1, 2, 'files/paper01/v2.pdf', '2026-10-20 14:40:00', 'Added comparison with histograms'),
 (1, 4, 'files/paper01/v4.pdf', '2026-11-12 09:05:00', 'Camera-ready'),
 (2, 1, 'files/paper02/v1.pdf', '2026-10-02 12:00:00', NULL),
 (2, 2, 'files/paper02/v2.pdf', '2026-11-08 16:20:00', 'Fixed experiment section'),
 (3, 1, 'files/paper03/v1.pdf', '2026-10-05 18:30:00', NULL),
 (4, 1, 'files/paper04/v1.pdf', '2026-10-08 11:11:00', NULL),
 (5, 1, 'files/paper05/v1.pdf', '2026-10-10 20:00:00', NULL),
 (5, 2, 'files/paper05/v2.pdf', '2026-11-05 08:45:00', 'Response to early comments'),
 (6, 1, 'files/paper06/v1.pdf', '2026-10-12 13:25:00', NULL),
 (7, 1, 'files/paper07/v1.pdf', '2026-09-01 09:00:00', NULL),
 (7, 2, 'files/paper07/v2.pdf', '2026-10-15 17:10:00', 'New baselines'),
 (8, 1, 'files/paper08/v1.pdf', '2026-09-03 15:35:00', NULL),
 (9, 1, 'files/paper09/v1.pdf', '2026-09-05 10:00:00', NULL),
 (9, 2, 'files/paper09/v2.pdf', '2026-09-18 19:45:00', 'Shorter related work'),
 (10, 1, 'files/paper10/v1.pdf', '2026-09-06 12:30:00', NULL),
 (10, 3, 'files/paper10/v3.pdf', '2026-09-19 22:05:00', 'Rewritten introduction'),
 (11, 1, 'files/paper11/v1.pdf', '2026-09-07 14:00:00', NULL),
 (12, 1, 'files/paper12/v1.pdf', '2026-09-10 16:50:00', NULL);

-- reviews (16)
-- counts per reviewer: 9 Laura 3, 8 Aigerim 3, 12 Sofia 3, 1 Arman 2, 7 Elena 2, 13 Yerlan 2, 10 Ruslan 1, 11 Maxim 0
-- average 16 / 8 = 2.0
INSERT INTO review (review_id, paper_id, reviewer_id, overall_score, recommendation,
                    comments_for_authors, confidential_comments, review_submission_date) VALUES
 (1,  1, 9,  5, 'accept', 'Strong paper, clear experiments.',               NULL,                          '2026-11-02'),
 (2,  1, 8,  4, 'accept', 'Good idea, please explain the training data.',   'Close to publishable as is.', '2026-11-03'),
 (3,  2, 9,  4, 'accept', 'Nice workload study.',                           NULL,                          '2026-11-03'),
 (4,  2, 10, 3, 'accept', 'Accept, but the plots are hard to read.',        NULL,                          '2026-11-05'),
 (5,  3, 8,  4, 'accept', 'Useful benchmark.',                              NULL,                          '2026-11-04'),
 (6,  4, 9,  2, 'reject', 'Not clear what is new compared to older work.',  NULL,                          '2026-11-06'),
 (7,  4, 1,  2, 'reject', 'Memory budget is not justified.',                'Related work is missing.',    '2026-11-07'),
 (8,  5, 1,  4, 'accept', 'Promising, needs more datasets.',                NULL,                          '2026-11-09'),
 (9,  7, 7,  5, 'accept', 'Excellent evaluation.',                          NULL,                          '2026-10-28'),
 (10, 7, 12, 4, 'accept', 'Solid work.',                                    NULL,                          '2026-10-29'),
 (11, 7, 8,  5, 'accept', 'Very good paper.',                               'Best in my pile.',            '2026-10-30'),
 (12, 8, 7,  1, 'reject', 'Too small contribution.',                        NULL,                          '2026-10-30'),
 (13, 8, 13, 2, 'reject', 'Experiments are too limited.',                   NULL,                          '2026-11-01'),
 (14, 9, 12, 3, 'reject', 'Needs real devices.',                            NULL,                          '2026-10-27'),
 (15, 12, 12, 4, 'accept', 'Interesting patterns.',                         NULL,                          '2026-11-06'),
 (16, 12, 13, 3, 'accept', 'Please add more tasks.',                        NULL,                          '2026-11-08');

-- explicit ids do not move the sequences, so set them here
SELECT setval(pg_get_serial_sequence('app_user', 'user_id'),           (SELECT MAX(user_id)       FROM app_user));
SELECT setval(pg_get_serial_sequence('conference', 'conference_id'),   (SELECT MAX(conference_id) FROM conference));
SELECT setval(pg_get_serial_sequence('track', 'track_id'),             (SELECT MAX(track_id)      FROM track));
SELECT setval(pg_get_serial_sequence('conference_session', 'session_id'), (SELECT MAX(session_id) FROM conference_session));
SELECT setval(pg_get_serial_sequence('paper', 'paper_id'),             (SELECT MAX(paper_id)      FROM paper));
SELECT setval(pg_get_serial_sequence('review', 'review_id'),           (SELECT MAX(review_id)     FROM review));

COMMIT;
