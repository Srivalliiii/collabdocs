# CollabDocs — Phase-wise Implementation Plan

**Source:** Airtribe CollabDocs screenshot PDF, page 1, sections 1–6. Companion: [Overview.md](Overview.md). Deadline shown: Dec 12, 11:30 PM IST (2026 assumed). Plan starts Dec 10, 2026. Estimates are proposed focused person-hours, not Airtribe requirements. Team size and current progress unknown; assume greenfield.

## 1. Strategy and schedule

Deliver the required 17 endpoints and 8 models before optional features. Prioritize rubric coverage, a working Postman flow and rollback evidence. Parallelize after schema and API contracts are agreed; merge frequently. Suggested total 23–30 person-hours, excluding substantial learning/debugging delays. For a solo developer this is an aggressive two-and-a-half-day schedule; group parallelism reduces elapsed time, not total effort.

| Phase | Target (IST) | Effort | Depends on | Exit gate |
|---|---|---:|---|---|
| 0 Scope/contracts | Dec 10 morning | 1h | None | Decisions recorded |
| 1 Setup + models | Dec 10 morning/afternoon | 3–4h | 0 | Clean PostgreSQL migrations |
| 2 Users/workspaces | Dec 10 afternoon | 3–4h | 1 | 7 operations pass |
| 3 Documents/version/audit | Dec 10 evening–Dec 11 morning | 4–5h | 1,2 | Atomic write tests pass |
| 4 Comments/tags | Dec 11 morning/afternoon | 3–4h | 1,3 contract | Thread/tag tests pass |
| 5 Queries/permissions/middleware | Dec 11 afternoon/evening | 3–4h | 2–4 | All 17 operations and query checks |
| 6 Integration and submission | Dec 12, finish by 8 PM | 6–8h | 1–5 | Repo, collection, demo ready |

Reserve Dec 12 8–11:30 PM for upload/access or last-minute fixes. Build authorization with each endpoint; phase 5 is verification and hardening, not first implementation.

## Phase 0 — Scope, contracts and ownership

- [ ] Read source sections 1–6; align on Overview.md and exact 17 routes.
- [ ] Confirm auth mechanism, viewer commenting, audit visibility, inactive workspace policy, contributor count definition, PUT payload, and tag attachment contract. Source does not specify these fully.
- [ ] Raise the post_save `_state.adding` conflict: use `created` argument, or pre-save flag capture if mentor insists. Confirm actor = created_by as specified; document difference from actual editor.
- [ ] Set GitHub repository, branches and owners. Proposed roles: A models/workspaces, B documents/versions/audit, C comments/tags/query testing and collection; everyone reviews permissions. If solo, execute phases in order.
- [ ] Agree error shapes and sample data; avoid frontend/deployment scope.

**Gate:** shared schema and API contract; open questions explicitly recorded, conservative defaults if mentor unavailable.

## Phase 1 — Foundation and database

- [ ] Create virtual environment, Django project/apps, install Django/DRF/PostgreSQL driver and environment loading dependency; pin actual installed compatible versions in requirements.txt.
- [ ] Configure PostgreSQL via .env; create .env.example and .gitignore; no real credentials committed. Configure DefaultRouter and app registrations.
- [ ] Implement all eight models from Overview §5, UUID callable defaults, exact field lengths, CASCADE/SET_NULL, TextChoices, unique email/phone/tag, membership Meta constraint, M2M on Tag, self FK on Comment.
- [ ] Add reverse name versions; proposed extra uniqueness on document/version_number. Commit migrations, run `makemigrations`, `migrate`, `check`; verify on empty PostgreSQL database.
- [ ] Test defaults, UUIDs, unique constraints, FK deletion semantics, choices and M2M relation.

**Gate:** clean migration from scratch; no uncommitted migrations; all model constraints verified.

## Phase 2 — Users and workspaces (7 operations)

- [ ] U1/U2: ModelSerializer + ModelViewSet; custom email/phone validation, UUID lookup, meaningful duplicate/invalid responses.
- [ ] W1: override create(), validate owner; atomic workspace + owner admin membership. Inject member creation failure in test and verify neither row remains.
- [ ] W2: annotate member_count using Count; join owner via select_related.
- [ ] W3/W4: @action members GET/POST; nested users, roles, select_related; restrict member add to admin under proposed policy; catch duplicate IntegrityError outside atomic block and return 409. Handle DoesNotExist explicitly.
- [ ] W5: @action summary with document count, member count, total comments; avoid join inflation via distinct Count or separate aggregates.
- [ ] Test membership duplicates, nonexistent owner/user/workspace, invalid roles, nonmember and viewer access, rollback, count accuracy.

**Gate:** U1,U2,W1–W5 pass Postman and automated tests; workspace owner admin guaranteed.

## Phase 3 — Document write path, versions and audit (D1,D2,D4,A1)

- [ ] Implement serializers and create/update overrides with authorization and immutable creator/workspace policy.
- [ ] Implement transaction.atomic around document save + version + audit. First version is 1; updates use versions.count()+1, copy full content, preserve old snapshots, use actual saver where actor known. Lock existing document using select_for_update inside transaction; no unversioned writes or deletes.
- [ ] Implement signals.py post_save receiver for Document; import/connect from AppConfig.ready(); synchronous AuditLog(actor=created_by, action created/updated, model_name='Document', object_id=str(pk)). Use created argument due to source technical conflict. No on_commit.
- [ ] D4 @action: ordered ascending version_number, nested saved_by optimized.
- [ ] A1: read-only allowed route, actor/date range filters using gte/lte, valid ISO timestamp parsing, select_related actor, restricted access per confirmed policy.
- [ ] Tests: create then two updates -> versions 1,2,3, unchanged first snapshot, matching audit entries; patch version creation to fail after document save and signal -> document content, versions, audit unchanged; patch audit insert to fail -> rollback; concurrent updates produce distinct sequential version numbers.

**Gate:** atomic rollback proven on PostgreSQL; exactly one snapshot and audit entry per successful document write. Record test evidence for demo.

## Phase 4 — Tags and threaded comments (T1,D6,C1,C2)

- [ ] T1: tag ModelSerializer/ViewSet create, name uniqueness and meaningful errors.
- [ ] D6: @action attach tags; validate tag IDs with values_list or equivalent, all-or-nothing attach, use M2M.add. No duplicate relations; no cross-workspace document access.
- [ ] C1: serializer custom validation for same-document parent, nonblank content, author identity and membership; allow parent null.
- [ ] C2: require document query param; return threaded structure with SerializerMethodField replies; fetch once with select_related author/document as needed and map children in memory; deterministic order.
- [ ] Add second SerializerMethodField (e.g. workspace member display name) if not already present. Verify at least two custom serializer validations (User and Comment).
- [ ] Tests: top-level comment, nested replies, cross-document parent rejection, nonexistent parent, missing document param, duplicate tag name, unknown tag ID, repeat attachment, viewer/nonmember restrictions.

**Gate:** four operations pass; no unauthorized writes or cross-document threads; no N+1 recursive query behavior.

## Phase 5 — Filtering, statistics, query optimization and logging (D3,D5)

- [ ] D3 list: membership-scoped base queryset; workspace/status/tag filters; title search with Q OR (e.g. multiple title terms); icontains and in lookups; distinct for tag joins; validate query params.
- [ ] D5 stats: @action, Count versions/comments/distinct non-null saved_by contributors (proposed definition); avoid fan-out inflation. Verify W2/W5/D5 are three aggregation endpoints.
- [ ] Review all nested endpoints for select_related; use prefetch_related for collections when appropriate; values_list for ID-only use; compare query counts on small and larger datasets using Django CaptureQueriesContext or assertNumQueries. Do not claim optimization without measured evidence.
- [ ] Middleware: class init and call, perf_counter before/after get_response, print method/path/status/elapsed ms; register settings.MIDDLEWARE; verify success and error response logs.
- [ ] Review ModelViewSet/DefaultRouter and @action usage, block unnecessary DELETE/PATCH and unlisted mutations, verify error semantics and DoesNotExist/IntegrityError handling.
- [ ] Security checks: cross-workspace access, spoofed user IDs, viewer mutations, invalid UUIDs, inactive workspace policy, audit exposure, secrets in Git.

**Gate:** all 17 required operations working; three correct aggregation endpoints; query optimization and middleware evidence captured.

## Phase 6 — Verification, Postman and submission

### Endpoint acceptance checklist (source section 3)

| ID | Route | Positive test | Negative / edge test |
|---|---|---|---|
| U1 | POST /api/users/ | 201 user UUID | duplicate email/phone, invalid email 400 |
| U2 | GET /api/users/{id}/ | 200 correct user | unknown UUID 404 |
| W1 | POST /api/workspaces/ | 201 + owner admin | invalid owner; forced membership failure rolls back |
| W2 | GET /api/workspaces/{id}/ | correct member_count | unknown/inaccessible workspace |
| W3 | POST /api/workspaces/{id}/members/ | 201 member role | duplicate 409; invalid role 400; nonadmin denied |
| W4 | GET /api/workspaces/{id}/members/ | nested members + roles | nonmember denied |
| W5 | GET /api/workspaces/{id}/summary/ | exact three counts | empty workspace; multiple joined rows |
| D1 | POST /api/documents/ | 201 + snapshot 1 + audit | invalid status; forced version failure rollback |
| D2 | PUT /api/documents/{id}/ | 200 + next snapshot + audit | forced failure preserves prior state; viewer denied |
| D3 | GET /api/documents/ | workspace/status/tag/title filters | invalid params; no cross-workspace leak; no duplicates |
| D4 | GET /api/documents/{id}/versions/ | ascending snapshots | missing document; immutable history |
| D5 | GET /api/documents/{id}/stats/ | correct three counts | repeat saver counted once; null saver excluded |
| D6 | POST /api/documents/{id}/tags/ | attaches several tags | unknown ID no partial attachment; duplicate idempotent |
| C1 | POST /api/comments/ | top-level and reply | parent from another document 400 |
| C2 | GET /api/comments/?document={id} | threaded response | invalid/missing document; unauthorized access |
| T1 | POST /api/tags/ | 201 unique tag | duplicate name meaningful error |
| A1 | GET /api/audit-logs/ | actor/date filters | invalid range; restricted access |

Proposed response codes for authorization: 401/403 or scoped 404; keep policy consistent. Actual source explicitly requires correct codes including 400/404/409 as appropriate.

### Integration scenario

Create owner and second user -> workspace -> add editor -> create document -> create tag and attach -> update document -> list/filter -> read versions -> comment and reply -> list threads -> document stats -> workspace detail and summary -> audit logs -> duplicate membership 409 -> rollback demonstration. Postman collection variables: base_url, user_id, editor_id, workspace_id, document_id, tag_id, comment_id, auth credentials/token if applicable. Save IDs from responses via Postman tests; include sample bodies for every POST/PUT and six folders: Users, Workspaces, Documents, Comments, Tags, Audit Logs. Export JSON to repository root; rerun all requests from clean seed state. Automated Django tests supplement (not replace) required Postman tests.

### Rubric traceability (source section 5, total 100)

| Area | Marks | Evidence / phase |
|---|---:|---|
| Models & migrations | 20 | Phase 1: exact fields, UUIDs, TextChoices, unique constraint, M2M, self FK, clean migrations |
| Serializers & validation | 15 | Phases 2–4: ModelSerializer, two method fields, two custom validators, correct errors |
| ViewSets & routing | 15 | Phases 2–5: ModelViewSet, DefaultRouter, @action, create/update overrides |
| QuerySets & filtering | 15 | Phase 5: select_related, lookups, Q OR, values_list, query params |
| Aggregations | 10 | W2/W5/D5 Count with annotate/aggregate and exact-count tests |
| Transactions & integrity | 10 | W1/D1/D2 atomic tests, same-transaction audit, explicit exception handling |
| Middleware & signals | 10 | Phase 3/5: console logging and registered synchronous post_save audit |
| Code quality & setup | 5 | Phase 1/6: clean project, README, env example, pinned dependencies |
| Total | 100 | Do not submit until evidence is available |

### Submission checklist (all three required)

- [ ] Public GitHub repository with complete source, .env.example, pinned requirements.txt, committed migrations and README setup/migrate/run instructions. Check clone into clean environment. Include collection at root; no secrets or actual .env.
- [ ] Export Postman collection JSON with all 17 endpoints, example POST/PUT bodies and six folders. All operations tested and working.
- [ ] Record 5–10 minute screen video with audio and Postman walkthrough; show one atomic transaction rolling back, middleware console logs, stats or summary, audit entry written by signal after document update. Upload Loom/Google Drive, verify link access, include in README and submit video/GitHub links.

Suggested demo (8 minutes): 0:00–0:45 scope/setup; 0:45–2:00 users/workspaces/membership; 2:00–3:30 document create/update/history/audit; 3:30–4:30 tags/filter/comments; 4:30–5:30 aggregation and middleware logs; 5:30–7:00 controlled rollback test and verification; 7:00–8:00 repo/collection recap. For rollback, use a local controlled test that forces version creation failure after save, show no database change; never ship a public fault-injection endpoint. If mentor requires Postman-only rollback, use a local test harness and document it.

## 7. Risks and priorities

| Risk | Mitigation |
|---|---|
| Ambiguous auth/role rules | Confirm immediately, isolate permission policy, disclose any demo-only actor mechanism |
| post_save flag contradiction | Use created or capture pre-save flag; mentor confirmation |
| Concurrent version numbering | Row lock + atomic + proposed DB unique constraint; PostgreSQL concurrency test |
| Audit persists after failed write | Synchronous receiver inside atomic block; rollback test |
| Inflated aggregate counts | distinct Count or separate aggregates; adversarial fixture |
| N+1 threaded/nested serializers | select_related, prefetch/mapping, query-count tests |
| Group merge conflicts | Agree schema early, assign module ownership, merge daily, one migration coordinator |
| Deadline/recording risk | Freeze features Dec 11 evening, reserve Dec 12 for testing/demo and submission buffer |

**Definition of done:** all 8 models and 17 operations, every technical requirement mapped to code/tests, all rubric rows evidenced, clean PostgreSQL setup, three required submission artifacts accessible. No claims of implementation or passing tests are made by this planning document.
